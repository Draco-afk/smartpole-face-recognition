import { readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

// The "จอเวรบนโต๊ะ" theme: dark monitor surfaces on a light desk. Every pair the CSS puts together must pass WCAG AA.
const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const tokensCss = read("./styles/tokens.css");
const tokens = Object.fromEntries([...tokensCss.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})\b/g)].map((m) => [m[1], m[2]]));
const hex = (name) => (name.startsWith("#") ? name : tokens[name]);

function luminance(color) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
export function contrast(fg, bg) {
  const [a, b] = [luminance(fg), luminance(bg)].sort((x, y) => y - x);
  return (a + 0.05) / (b + 0.05);
}

// [text, background]: body text and small labels, 4.5:1
const TEXT_PAIRS = [
  ["ink", "desk"], ["ink", "sheet"], ["ink-2", "desk"], ["ink-2", "sheet"], ["ink-2", "wash"], ["ink-3", "field"],
  ["on-mon", "mon"], ["on-mon", "mon-2"], ["on-mon-2", "mon"], ["on-mon-2", "mon-2"],
  ["scan", "mon"], ["scan", "mon-2"], ["amber", "mon"], ["stop-on-mon", "mon"],
  ["mon", "scan"], ["#FFFFFF", "scan-ink"], ["scan-ink", "desk"], ["scan-ink", "sheet"], ["scan-ink", "scan-tint"],
  ["mon", "amber"], ["amber-ink", "sheet"], ["amber-ink", "desk"], ["amber-ink", "amber-tint"],
  ["#FFFFFF", "stop"], ["stop-text", "stop-tint"], ["stop-text", "sheet"], ["go", "sheet"], ["go", "desk"],
];
// [mark, background]: input borders, focus rings, chart bar outlines, 3:1
const GRAPHIC_PAIRS = [
  ["rule-strong", "field"], ["scan-ink", "desk"], ["scan", "mon"], ["scan-ink", "sheet"], ["amber-ink", "sheet"],
];

describe("theme tokens", () => {
  it.each([...TEXT_PAIRS, ...GRAPHIC_PAIRS].flat().filter((n) => !n.startsWith("#")))("defines --%s", (name) => {
    expect(tokens[name]).toMatch(/^#[0-9a-fA-F]{6}$/);
  });
  it.each(TEXT_PAIRS)("text %s on %s is at least 4.5:1", (fg, bg) => {
    expect(contrast(hex(fg), hex(bg))).toBeGreaterThanOrEqual(4.5);
  });
  it.each(GRAPHIC_PAIRS)("mark %s on %s is at least 3:1", (fg, bg) => {
    expect(contrast(hex(fg), hex(bg))).toBeGreaterThanOrEqual(3);
  });
  it("stops animation for people who ask for less motion", () => {
    expect(tokensCss).toMatch(/@media \(prefers-reduced-motion: reduce\)\s*\{[^}]*animation: none !important/);
  });
});

describe("installed app (PWA) uses the monitor colour", () => {
  const manifest = JSON.parse(read("../public/manifest.json"));
  const html = read("../index.html");
  it("paints the phone's status bar and splash screen monitor-dark", () => {
    expect(manifest.theme_color).toBe("#0A1622");
    expect(manifest.background_color).toBe("#0A1622");
    expect(html).toContain('<meta name="theme-color" content="#0A1622" />');
  });
  it("has the new favicon, not the yellow road sign", () => {
    expect(html).not.toMatch(/FFD200/i);
    expect(html).toMatch(/rel="icon" href="data:image\/svg\+xml/);
  });
});

describe("fonts ship with the app (the exam laptop may be offline)", () => {
  const css = readdirSync(new URL("./styles/", import.meta.url)).map((f) => read(`./styles/${f}`)).join("\n");
  it("loads nothing from Google Fonts", () => {
    expect(read("../index.html") + css + read("./mobile/mobile.css")).not.toMatch(/fonts\.googleapis|fonts\.gstatic/);
  });
  it("bundles Chakra Petch and IBM Plex Sans Thai, not the old sign fonts", () => {
    const main = read("./main.jsx");
    expect(main).toContain("@fontsource/chakra-petch");
    expect(main).toContain("@fontsource/ibm-plex-sans-thai");
    expect(main).not.toMatch(/anuphan|doto/);
  });
});
