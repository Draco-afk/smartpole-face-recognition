import { describe, expect, it, vi } from "vitest";
import { SCAN_NEED, cameraErrorMessage, createCollector, stopStream } from "./faceScan";

const DENIED = "ไม่ได้รับอนุญาตให้ใช้กล้อง กดไอคอนกล้องที่แถบที่อยู่แล้วเลือกอนุญาต";
const NO_CAMERA = "ไม่พบกล้องบนเครื่องนี้ ใช้ปุ่มอัปโหลดไฟล์แทนได้";
const BUSY = "กล้องถูกโปรแกรมอื่นใช้อยู่ (เช่น run_ai_webcam.bat) ปิดก่อนแล้วลองใหม่";
const UNSUPPORTED = "เบราว์เซอร์นี้เปิดกล้องไม่ได้ ใช้ปุ่มอัปโหลดไฟล์แทนได้";

describe("camera problems in Thai", () => {
  it.each([
    ["NotAllowedError", DENIED], ["SecurityError", DENIED],
    ["NotFoundError", NO_CAMERA], ["OverconstrainedError", NO_CAMERA],
    ["NotReadableError", BUSY], ["AbortError", BUSY],
    ["NoMediaDevices", UNSUPPORTED], ["SomethingElse", UNSUPPORTED],
  ])("%s", (name, text) => {
    expect(cameraErrorMessage({ name })).toBe(text);
  });
  it("copes with no error object", () => {
    expect(cameraErrorMessage(undefined)).toBe(UNSUPPORTED);
  });
});

describe("collecting the scan's frames", () => {
  it("needs 5 frames", () => {
    expect(SCAN_NEED).toBe(5);
  });
  it("skips frames that failed the check", () => {
    const c = createCollector();
    expect(c.offer("a", false, 0)).toBe(false);
    expect(c.frames).toEqual([]);
  });
  it("keeps frames at least 250 ms apart", () => {
    const c = createCollector();
    expect(c.offer("a", true, 1000)).toBe(true);
    expect(c.offer("b", true, 1200)).toBe(false);
    expect(c.offer("c", true, 1250)).toBe(true);
    expect(c.frames).toEqual(["a", "c"]);
  });
  it("stops at 5 and refuses more", () => {
    const c = createCollector();
    for (let k = 0; k < 5; k++) c.offer(k, true, k * 300);
    expect(c.done).toBe(true);
    expect(c.offer("late", true, 9999)).toBe(false);
    expect(c.frames).toEqual([0, 1, 2, 3, 4]);
  });
  it("starts over after reset", () => {
    const c = createCollector({ need: 2 });
    c.offer("a", true, 0);
    c.offer("b", true, 300);
    c.reset();
    expect([c.done, c.frames]).toEqual([false, []]);
    expect(c.offer("c", true, 310)).toBe(true);
  });
});

describe("turning the camera off", () => {
  it("stops every track", () => {
    const tracks = [{ stop: vi.fn() }, { stop: vi.fn() }];
    stopStream({ getTracks: () => tracks });
    tracks.forEach((t) => expect(t.stop).toHaveBeenCalledOnce());
  });
  it("is fine with no stream", () => {
    expect(() => stopStream(null)).not.toThrow();
  });
});
