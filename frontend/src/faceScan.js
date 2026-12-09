// Live face scan for the watchlist: camera problems in Thai, and which frames to keep.

export const SCAN_NEED = 5;

const DENIED = "ไม่ได้รับอนุญาตให้ใช้กล้อง กดไอคอนกล้องที่แถบที่อยู่แล้วเลือกอนุญาต";
const NO_CAMERA = "ไม่พบกล้องบนเครื่องนี้ ใช้ปุ่มอัปโหลดไฟล์แทนได้";
const BUSY = "กล้องถูกโปรแกรมอื่นใช้อยู่ (เช่น run_ai_webcam.bat) ปิดก่อนแล้วลองใหม่";
const UNSUPPORTED = "เบราว์เซอร์นี้เปิดกล้องไม่ได้ ใช้ปุ่มอัปโหลดไฟล์แทนได้";

const BY_NAME = {
  NotAllowedError: DENIED, SecurityError: DENIED,
  NotFoundError: NO_CAMERA, OverconstrainedError: NO_CAMERA,
  // Windows lets one program use the webcam at a time: the AI pipeline may be holding it
  NotReadableError: BUSY, AbortError: BUSY,
};

/** What to tell the person when getUserMedia fails (err.name is the browser's DOMException name). */
export function cameraErrorMessage(err) {
  return BY_NAME[err?.name] || UNSUPPORTED;
}

/** Keeps frames that passed the server check, at least gapMs apart, until `need` are collected. */
export function createCollector({ need = SCAN_NEED, gapMs = 250 } = {}) {
  let frames = [];
  let last = -Infinity;
  return {
    offer(frame, ok, now) {
      if (!ok || frames.length >= need || now - last < gapMs) return false;
      frames.push(frame);
      last = now;
      return true;
    },
    get done() { return frames.length >= need; },
    get frames() { return frames; },
    reset() { frames = []; last = -Infinity; },
  };
}

/** Turn the camera off (and its light). */
export function stopStream(stream) {
  stream?.getTracks().forEach((t) => t.stop());
}
