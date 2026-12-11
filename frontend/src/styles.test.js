import { readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const css = [
  ...readdirSync(new URL("./styles/", import.meta.url)).filter((f) => f.endsWith(".css")).map((f) => `styles/${f}`),
  "mobile/mobile.css",
];
const read = (file) => readFileSync(new URL(`./${file}`, import.meta.url), "utf8");
const others = css.filter((f) => f !== "styles/tokens.css");

// The design rule: flat colour only. The one pattern allowed is the hazard stripe (a repeating stripe, not a fade).
describe("no colour fades", () => {
  it.each(css)("%s has no gradient except the hazard stripe", (file) => {
    const text = read(file).replace(/repeating-linear-gradient/g, "");
    expect(text).not.toMatch(/(linear|radial|conic)-gradient\(/);
  });
});

// No glow, no frosted glass: the "generic AI template" look the theme must avoid.
describe("no glow", () => {
  it.each(css)("%s has no text glow, blur or drop shadow", (file) => {
    expect(read(file)).not.toMatch(/text-shadow|backdrop-filter|drop-shadow/);
  });
});

// The old "ป้ายเมือง" tokens are gone; a leftover would paint a corner of the page road-sign yellow.
const RETIRED = ["concrete", "paper", "signal", "signal-tint", "info", "info-tint", "vip-text", "on-ink", "on-ink-2", "led", "led-in", "led-out", "led-inside"];
describe("one theme", () => {
  it.each(others)("%s uses no retired token", (file) => {
    expect(read(file)).not.toMatch(new RegExp(`var\\(--(${RETIRED.join("|")})\\)`));
  });
  it.each(others)("%s keeps colours in tokens.css", (file) => {
    const hexes = read(file).match(/#[0-9a-fA-F]{3,8}\b/g) || [];
    expect(hexes.filter((h) => !/^#(fff|000)$/i.test(h))).toEqual([]);
  });
});
