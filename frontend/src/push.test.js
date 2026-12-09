import { describe, expect, it } from "vitest";
import { pushSupport, urlBase64ToUint8Array } from "./push";

const ok = { hasSW: true, hasPush: true, inIframe: false, isIOS: false, standalone: false, secure: true };

describe("pushSupport", () => {
  it("says iframe first, even when everything else would work", () => {
    expect(pushSupport({ ...ok, inIframe: true })).toBe("iframe");
  });

  it("asks iPhone users to add the site to the home screen first", () => {
    expect(pushSupport({ ...ok, isIOS: true, standalone: false })).toBe("ios-install");
  });

  it("allows an iPhone that opened the site from its home-screen icon", () => {
    expect(pushSupport({ ...ok, isIOS: true, standalone: true })).toBe("ok");
  });

  it("needs https", () => {
    expect(pushSupport({ ...ok, secure: false })).toBe("insecure");
  });

  it("reports unsupported without a service worker or Push", () => {
    expect(pushSupport({ ...ok, hasPush: false })).toBe("unsupported");
    expect(pushSupport({ ...ok, hasSW: false })).toBe("unsupported");
  });

  it("is ok when everything is there and it is not iOS", () => {
    expect(pushSupport(ok)).toBe("ok");
  });
});

describe("urlBase64ToUint8Array", () => {
  it("decodes base64url without padding", () => {
    expect([...urlBase64ToUint8Array("AQID")]).toEqual([1, 2, 3]);
  });

  it("handles the url-safe characters - and _", () => {
    expect([...urlBase64ToUint8Array("-_8")]).toEqual([251, 255]);
  });
});
