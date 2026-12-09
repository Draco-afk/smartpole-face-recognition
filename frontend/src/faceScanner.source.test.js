import { existsSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

// What a DOM-less test can still pin down: details that break the scan on real phones.
const read = (file) => {
  const url = new URL(`./${file}`, import.meta.url);
  return existsSync(url) ? readFileSync(url, "utf8") : "";
};

describe("face scan dialog", () => {
  const scanner = read("components/FaceScanner.jsx");
  const persons = read("pages/Persons.jsx");

  it("plays the preview inline and muted, or iPhone Safari shows a black box", () => {
    expect(scanner).toMatch(/<video[^>]*\bplaysInline\b/);
    expect(scanner).toMatch(/<video[^>]*\bmuted\b/);
  });
  it("turns the camera off when the scanner goes away", () => {
    expect(scanner).toMatch(/return\s*\(\)\s*=>\s*\{[^}]*stopStream\(/);
  });
  it("lets executives edit the watchlist too", () => {
    expect(persons).toMatch(/canEdit\s*=\s*\["admin",\s*"executive"\]\.includes\(user\.role\)/);
  });
  it("asks for the face owner's consent in these words", () => {
    expect(persons).toContain("ได้รับความยินยอมจากเจ้าของใบหน้าแล้ว");
  });
});
