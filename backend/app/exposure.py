"""Who is asking: the laptop itself, or someone through the public link (Cloudflare tunnel) or another machine.

The laptop (loopback address, no Cloudflare headers) gets the whole app. Everyone else gets a locked-down app:
no admin account, no camera images, no pipeline input. Real face images never leave the laptop (PDPA).
"""
import json
import re
from collections.abc import Callable
from contextvars import ContextVar
from urllib.parse import parse_qs

from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse

LOOPBACK = {"127.0.0.1", "::1", "localhost"}
CLOUDFLARE = (b"cf-connecting-ip", b"cf-ray")    # Cloudflare's edge sets these; a visitor cannot remove them
# camera images, and camera addresses (an rtsp:// address often carries the camera's user name and password).
# Watchlist photos (photo_url) are shown through the link since 10 Dec (user's choice); they need ?token=.
IMAGE_KEYS = {"snapshot_url", "frame_url", "rtsp_url"}
# only a plain file name directly inside faces/: no "..", no "\\", no Windows drive letter ("C:")
FACE_PHOTO = re.compile(r"/media/faces/[A-Za-z0-9_-][A-Za-z0-9_.-]*")
LOCAL_ONLY = "ใช้ได้เฉพาะบนเครื่องที่ติดตั้งระบบ"
BLOCKED_PREFIXES = ("/media/", "/api/ingest/", "/docs", "/redoc", "/openapi.json")

_public: ContextVar[bool] = ContextVar("public_request", default=False)


def public() -> bool:
    """True while handling a request that did not come from the laptop itself."""
    return _public.get()


def is_public(scope) -> bool:
    headers = dict(scope.get("headers") or [])
    if any(h in headers for h in CLOUDFLARE):
        return True
    client = scope.get("client")
    return not client or client[0] not in LOOPBACK


def strip_media(obj):
    """The same data with every camera-image link emptied; the text stays."""
    if isinstance(obj, dict):
        return {k: (None if k in IMAGE_KEYS else strip_media(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [strip_media(v) for v in obj]
    return obj


def blocked(path: str) -> bool:
    return path.startswith(BLOCKED_PREFIXES) or (path.startswith("/api/cameras/") and path.endswith("/latest.jpg"))


class _StripImages:
    """Send wrapper: JSON answers leave without camera-image links. Other answers pass untouched."""

    def __init__(self, send):
        self.send, self.start, self.parts, self.is_json = send, None, [], False

    async def __call__(self, message):
        if message["type"] == "http.response.start":
            self.is_json = MutableHeaders(raw=message["headers"]).get("content-type", "").startswith("application/json")
            if self.is_json:
                self.start = message
                return
        if message["type"] != "http.response.body" or not self.is_json:
            await self.send(message)
            return
        self.parts.append(message.get("body", b""))
        if message.get("more_body"):
            return
        raw = b"".join(self.parts)
        try:
            body = json.dumps(strip_media(json.loads(raw)), ensure_ascii=False).encode()
        except ValueError:
            body = raw
        headers = MutableHeaders(raw=self.start["headers"])
        headers["content-length"] = str(len(body))
        self.start["headers"] = headers.raw
        await self.send(self.start)
        await self.send({"type": "http.response.body", "body": body})


def face_photo(scope, token_ok: Callable[[str], bool] | None) -> bool:
    """A watchlist photo asked for with a valid login token (an <img> cannot send the Authorization header)."""
    path = scope["path"]
    if not token_ok or not FACE_PHOTO.fullmatch(path) or ".." in path:
        return False  # no climbing out of faces/ into the camera images next to it
    token = parse_qs(scope.get("query_string", b"").decode()).get("token", [""])[0]
    return bool(token) and token_ok(token)


class PublicLinkMiddleware:
    """Marks each request as laptop or public; for public ones, blocks camera images, pipeline and API docs."""

    def __init__(self, app, media_token_ok: Callable[[str], bool] | None = None):
        self.app = app
        self.media_token_ok = media_token_ok

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        token = _public.set(is_public(scope))
        try:
            if not public() or scope["type"] == "websocket":   # sockets check public() themselves
                await self.app(scope, receive, send)
            elif face_photo(scope, self.media_token_ok):
                await self.app(scope, receive, send)
            elif blocked(scope["path"]):
                await JSONResponse({"detail": LOCAL_ONLY}, 403)(scope, receive, send)
            else:
                await self.app(scope, receive, _StripImages(send))
        finally:
            _public.reset(token)
