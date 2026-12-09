import { describe, expect, it } from "vitest";
import { demoLine } from "./publicConfig";

const login = (role, password) => ({ role, username: role, password });

describe("demoLine", () => {
  it("reads like the old hard-coded line on localhost", () => {
    const logins = [login("admin", "admin123"), login("executive", "exec123"), login("security", "security123")];
    expect(demoLine(logins)).toBe("บัญชีทดลอง: admin / admin123, executive / exec123, security / security123");
  });

  it("lists only what the server sends (the demo site has no admin)", () => {
    expect(demoLine([login("executive", "x1"), login("security", "x2")])).toBe("บัญชีทดลอง: executive / x1, security / x2");
  });

  it("is empty when there is nothing to show, so the line is hidden", () => {
    expect(demoLine([])).toBe("");
    expect(demoLine(undefined)).toBe("");
  });
});
