// Web Push on the phone: alerts reach the lock screen even when the page is closed.
// The service worker (/sw.js) shows them; the server sends them (backend/app/push.py).
import { api } from "./api";

const CATS_KEY = "sp_push_cats";

/** What this browser can do about Push, in the order the fixes have to happen. */
export function pushSupport({ hasSW, hasPush, inIframe, isIOS, standalone, secure }) {
  if (inIframe) return "iframe";              // permission prompts are blocked inside a frame
  if (!secure) return "insecure";             // Push needs https (localhost counts as secure)
  if (isIOS && !standalone) return "ios-install"; // iPhone: only a home-screen web app gets Push
  if (!hasSW || !hasPush) return "unsupported";
  return "ok";
}

export function detectEnv() {
  let inIframe;
  try { inIframe = window.self !== window.top; } catch { inIframe = true; }
  const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  return {
    hasSW: "serviceWorker" in navigator,
    hasPush: "PushManager" in window && "Notification" in window,
    inIframe,
    isIOS,
    standalone: window.matchMedia?.("(display-mode: standalone)").matches || navigator.standalone === true,
    secure: window.isSecureContext,
  };
}

/** The server's VAPID public key (base64url) as the bytes pushManager.subscribe wants. */
export function urlBase64ToUint8Array(s) {
  const b64 = (s + "=".repeat((4 - (s.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/");
  return Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
}

export const savedCategories = () => {
  try { return localStorage.getItem(CATS_KEY) === "blacklist,vip" ? "blacklist,vip" : "blacklist"; } catch { return "blacklist"; }
};

async function currentSubscription() {
  const reg = await navigator.serviceWorker?.getRegistration("/");
  return (await reg?.pushManager.getSubscription()) ?? null;
}

const sameKey = (buf, b64) => {
  if (!buf) return false;
  const a = new Uint8Array(buf);
  const b = urlBase64ToUint8Array(b64);
  return a.length === b.length && a.every((x, i) => x === b[i]);
};

export async function pushState() {
  if (pushSupport(detectEnv()) !== "ok") return "unsupported";
  if (Notification.permission === "denied") return "denied";
  try { return (await currentSubscription()) ? "on" : "off"; } catch { return "off"; }
}

/** Ask permission, subscribe this browser and tell the server. Call it from a tap. */
export async function enablePush(categories = "blacklist") {
  // Safari only shows the permission prompt while still inside the tap, so ask before any fetch
  const perm = await Notification.requestPermission();
  if (perm !== "granted") {
    throw new Error(perm === "denied" ? "เบราว์เซอร์บล็อกการแจ้งเตือนของเว็บนี้ไว้" : "ยังไม่ได้อนุญาตการแจ้งเตือน");
  }
  const reg = await navigator.serviceWorker.register("/sw.js");
  await navigator.serviceWorker.ready;
  const { available, public_key: key } = await api("/api/push/key");
  if (!available) throw new Error("ระบบแจ้งเตือนยังไม่พร้อมใช้งานบนเซิร์ฟเวอร์นี้");
  let sub = await reg.pushManager.getSubscription();
  if (sub && !sameKey(sub.options.applicationServerKey, key)) {
    await sub.unsubscribe(); // made for an older server key: messages signed now would be refused
    sub = null;
  }
  sub ??= await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: urlBase64ToUint8Array(key) });
  await api("/api/push/subscribe", { method: "POST", body: { subscription: sub.toJSON(), categories } });
  try { localStorage.setItem(CATS_KEY, categories); } catch { /* private mode */ }
}

/** Stop Push on this browser and remove it on the server. Best effort: never throws. */
export async function disablePush() {
  try {
    const sub = await currentSubscription();
    if (!sub) return;
    const { endpoint } = sub;
    await sub.unsubscribe().catch(() => {});
    await api("/api/push/subscribe", { method: "DELETE", body: { endpoint } }).catch(() => {});
  } catch { /* nothing to undo */ }
}

/** After a new login the server row may have expired with the old token; renew it quietly. */
export async function refreshPush() {
  try {
    if (pushSupport(detectEnv()) !== "ok" || Notification.permission !== "granted") return;
    const sub = await currentSubscription();
    if (sub) await api("/api/push/subscribe", { method: "POST", body: { subscription: sub.toJSON(), categories: savedCategories() } });
  } catch { /* the Me page shows the real state */ }
}

export async function sendTestPush() {
  return (await api("/api/push/test", { method: "POST" })).sent;
}
