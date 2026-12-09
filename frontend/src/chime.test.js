import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// A stand-in AudioContext that starts muted, the way a phone browser hands it out.
class FakeAudio {
  constructor() {
    this.state = "suspended";
    this.resumed = 0;
    this.currentTime = 0;
    this.destination = {};
    FakeAudio.last = this;
  }
  resume() { this.resumed += 1; this.state = "running"; return Promise.resolve(); }
  createOscillator() { return { frequency: {}, connect: (g) => g, start() {}, stop() {} }; }
  createGain() {
    const g = { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} }, connect: () => g };
    return g;
  }
}

let chime;
beforeEach(async () => {
  vi.resetModules();               // chime.js keeps one AudioContext per page: start each test fresh
  globalThis.window = { AudioContext: FakeAudio };
  FakeAudio.last = null;
  chime = await import("./chime");
});
afterEach(() => { delete globalThis.window; });

describe("audio unlock on phones", () => {
  // a touch only counts as "the person used the page" when the finger lifts, not on pointerdown
  it.each(["touchend", "pointerup", "click", "keydown"])("%s unlocks the sound", (type) => {
    const page = new EventTarget();
    chime.installAudioUnlock(page);
    page.dispatchEvent(new Event(type));
    expect(FakeAudio.last.resumed).toBe(1);
  });

  it("stops listening when the page goes away", () => {
    const page = new EventTarget();
    const remove = chime.installAudioUnlock(page);
    remove();
    page.dispatchEvent(new Event("touchend"));
    expect(FakeAudio.last).toBeNull();
  });

  it("an alert sound wakes a context the phone muted again", () => {
    chime.chime("blacklist");
    expect(FakeAudio.last.resumed).toBe(1);
  });
});
