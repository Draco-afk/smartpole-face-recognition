import { describe, expect, it } from "vitest";
import { homeFor, isMobileRole, mobileHome } from "./route";

describe("homeFor", () => {
  it("sends a guard on a phone to /m", () => expect(homeFor({ role: "security" }, 390)).toBe("/m"));
  it("keeps an executive on a laptop on the full site", () => expect(homeFor({ role: "executive" }, 1440)).toBe("/"));
  it("keeps an admin on the full site even on a phone", () => expect(homeFor({ role: "admin" }, 390)).toBe("/"));
  it("treats exactly 760px as a phone", () => expect(homeFor({ role: "executive" }, 760)).toBe("/m"));
  it("treats 761px as the full site", () => expect(homeFor({ role: "executive" }, 761)).toBe("/"));
});

describe("mobileHome", () => {
  it("opens alerts first for a guard", () => expect(mobileHome("security")).toBe("/m/alerts"));
  it("opens the overview for an admin", () => expect(mobileHome("admin")).toBe("/m/overview"));
  it("opens the overview for an executive", () => expect(mobileHome("executive")).toBe("/m/overview"));
});

describe("isMobileRole", () => {
  it("is true for guards and executives only", () => {
    expect(["security", "executive", "admin"].map(isMobileRole)).toEqual([true, true, false]);
  });
});
