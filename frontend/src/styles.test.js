import { readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

// The design rule: flat colour only. The one pattern allowed is the hazard stripe (a repeating stripe, not a fade).
const css = [
  ...readdirSync(new URL("./styles/", import.meta.url)).filter((f) => f.endsWith(".css")).map((f) => `styles/${f}`),
  "mobile/mobile.css",
];

describe("no colour fades", () => {
  it.each(css)("%s has no gradient except the hazard stripe", (file) => {
    const text = readFileSync(new URL(`./${file}`, import.meta.url), "utf8").replace(/repeating-linear-gradient/g, "");
    expect(text).not.toMatch(/(linear|radial|conic)-gradient\(/);
  });
});
