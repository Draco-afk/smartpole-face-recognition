"""Web Push: guards' and executives' phones get Blacklist/VIP alerts even with the screen off.

The browser gives us a subscription (an https endpoint at Google/Apple/Mozilla plus two keys);
we sign each message with our VAPID key and POST it there. A subscription lives only as long
as the login that created it, so a phone stops ringing when that login expires.
"""
import base64
import json
import logging
from datetime import datetime
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from . import config
from .db import SessionLocal, get_db
from .models import PushSubscription, User
from .security import bearer_token, require_roles, token_expiry

# The browsers' push services (Chrome/Android, Firefox, Safari/iPhone, Edge). Subscriptions to anything else are refused.
PUSH_HOSTS = {"fcm.googleapis.com", "updates.push.services.mozilla.com", "web.push.apple.com"}
PUSH_HOST_SUFFIXES = (".notify.windows.com",)

try:
    from pywebpush import WebPushException, webpush
    AVAILABLE = True
except ImportError:  # the server still runs; phones just get no Push
    AVAILABLE = False

log = logging.getLogger("smartpole.push")
VIEWERS = require_roles("admin", "executive", "security")
router = APIRouter(prefix="/api/push", tags=["push"])
NOT_READY = "ระบบแจ้งเตือนยังไม่พร้อมใช้งานบนเซิร์ฟเวอร์นี้"


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


@lru_cache(maxsize=1)
def vapid_keys() -> tuple[str, str]:
    """(public, private) as base64url. Env first, then vapid.json; otherwise make a P-256 pair and save it."""
    if config.VAPID_PUBLIC_KEY and config.VAPID_PRIVATE_KEY:
        return config.VAPID_PUBLIC_KEY, config.VAPID_PRIVATE_KEY
    if config.VAPID_FILE.exists():
        saved = json.loads(config.VAPID_FILE.read_text(encoding="utf-8"))
        return saved["public_key"], saved["private_key"]
    key = ec.generate_private_key(ec.SECP256R1())
    public = _b64(key.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint))
    private = _b64(key.private_numbers().private_value.to_bytes(32, "big"))
    config.VAPID_FILE.write_text(json.dumps({"public_key": public, "private_key": private}), encoding="utf-8")
    log.info("generated a new VAPID key pair in %s", config.VAPID_FILE)
    return public, private


def send_one(sub: PushSubscription, payload: dict) -> int:
    """Deliver one message; returns the push service's HTTP status (0 if it never answered)."""
    try:
        r = webpush(
            subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
            data=json.dumps(payload, ensure_ascii=False),
            vapid_private_key=vapid_keys()[1],
            vapid_claims={"sub": config.VAPID_SUBJECT},  # a fresh dict each time: webpush adds aud/exp to it
            ttl=300,
            timeout=10,  # one push service that never answers must not hold up the rest (or a server thread)
            # FCM holds "normal" messages while Android dozes; a Blacklist alert has to wake the phone
            headers={"Urgency": "high" if payload.get("category") == "blacklist" else "normal"},
        )
        return r.status_code
    except WebPushException as e:
        return e.response.status_code if e.response is not None else 0


TITLES = {"blacklist": "พบบุคคลในรายชื่อ Blacklist", "vip": "บุคคลสำคัญ (VIP) มาถึง"}


def build_payload(alert: dict) -> dict:
    """What the lock screen shows. Text only: no /media links, so no face leaves through the push service."""
    at = alert["detected_at"]
    if isinstance(at, str):
        at = datetime.fromisoformat(at)
    cat = alert["person"]["category"]
    aid = alert["alert_id"]
    return {"title": TITLES[cat], "body": f"{alert['person']['full_name']} · {alert['camera']['camera_name']} · {at:%H:%M} น.",
            "url": f"/m/alerts/{aid}", "tag": f"alert-{aid}", "category": cat, "alert_id": aid}


def _deliver(db: Session, subs: list[PushSubscription], payload: dict) -> int:
    """Send to each subscription; drop the ones the browser has thrown away. Returns how many were accepted."""
    sent = 0
    for s in subs:
        try:
            code = send_one(s, payload)
        except Exception:
            log.exception("push to %s… failed", s.endpoint[:60])
            continue
        if code in (404, 410):  # the browser dropped this subscription
            db.delete(s)
        elif 200 <= code < 300:
            sent += 1
        else:
            log.warning("push service answered %s for %s…", code, s.endpoint[:60])
    db.commit()
    return sent


def notify_alert(alert: dict) -> int:
    """Background task after a new alert: Push it to every live subscription that wants this category. Never raises."""
    try:
        payload = build_payload(alert)
        with SessionLocal() as db:
            live = db.query(PushSubscription).filter(PushSubscription.expires_at > datetime.now()).all()
            return _deliver(db, [s for s in live if payload["category"] in s.categories.split(",")], payload)
    except Exception:
        log.exception("notify_alert failed for alert %s", alert.get("alert_id"))
        return 0


# ---------------------------------------------------------------- API
class Keys(BaseModel):
    p256dh: str = Field(min_length=1, max_length=200)
    auth: str = Field(min_length=1, max_length=100)


class SubscriptionIn(BaseModel):
    endpoint: str = Field(max_length=500)
    keys: Keys

    @field_validator("endpoint")
    @classmethod
    def push_service_only(cls, v: str) -> str:
        # the server POSTs to this address later: only the browsers' own push services, never an internal URL
        u = urlsplit(v)
        host = u.hostname or ""
        if u.scheme != "https" or u.port not in (None, 443) or u.username or not (host in PUSH_HOSTS or host.endswith(PUSH_HOST_SUFFIXES)):
            raise ValueError("endpoint ต้องเป็นที่อยู่ https ของบริการ Push ของเบราว์เซอร์")
        return v


class SubscribeIn(BaseModel):
    subscription: SubscriptionIn
    categories: Literal["blacklist", "blacklist,vip"] = "blacklist"


class UnsubscribeIn(BaseModel):
    endpoint: str = Field(max_length=500)


@router.get("/key")
def public_key(_: User = Depends(VIEWERS)):
    return {"available": AVAILABLE, "public_key": vapid_keys()[0]}


@router.post("/subscribe")
def subscribe(body: SubscribeIn, request: Request, user: User = Depends(VIEWERS),
              token: str = Depends(bearer_token), db: Session = Depends(get_db)):
    s = body.subscription
    row = db.query(PushSubscription).filter_by(endpoint=s.endpoint).one_or_none()
    if row is None:
        row = PushSubscription(endpoint=s.endpoint)
        db.add(row)
    # one browser = one endpoint: whoever signs in on it last owns it
    row.user_id = user.user_id
    row.p256dh = s.keys.p256dh
    row.auth = s.keys.auth
    row.categories = body.categories
    row.user_agent = request.headers.get("user-agent", "")[:200]
    row.expires_at = token_expiry(token)
    db.commit()
    return {"ok": True, "expires_at": row.expires_at.isoformat()}


@router.delete("/subscribe")
def unsubscribe(body: UnsubscribeIn, user: User = Depends(VIEWERS), db: Session = Depends(get_db)):
    db.query(PushSubscription).filter_by(endpoint=body.endpoint, user_id=user.user_id).delete()
    db.commit()
    return {"ok": True}


@router.post("/test")
def send_test(user: User = Depends(VIEWERS), db: Session = Depends(get_db)):
    if not AVAILABLE:
        raise HTTPException(503, NOT_READY)
    subs = db.query(PushSubscription).filter(PushSubscription.user_id == user.user_id,
                                             PushSubscription.expires_at > datetime.now()).all()
    payload = {"title": "ทดสอบการแจ้งเตือน", "body": "โทรศัพท์เครื่องนี้จะได้รับการแจ้งเตือนแม้ปิดหน้าจอ",
               "url": "/m/me", "tag": "push-test", "category": "test"}
    return {"sent": _deliver(db, subs, payload)}
