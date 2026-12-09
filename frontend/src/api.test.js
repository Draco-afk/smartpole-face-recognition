import { describe, expect, it } from "vitest";
import { withToken } from "./api";

describe("watchlist photos through the public link", () => {
  it("adds the login token to face photo links", () => {
    expect(withToken("/media/faces/a.jpg", "t k")).toBe("/media/faces/a.jpg?token=t%20k");
  });
  it("leaves empty links empty", () => {
    expect(withToken(null, "t")).toBe(null);
  });
  it("leaves local blobs and other links alone", () => {
    expect(withToken("blob:http://x/1", "t")).toBe("blob:http://x/1");
  });
  it("leaves the link alone when nobody is logged in", () => {
    expect(withToken("/media/faces/a.jpg", null)).toBe("/media/faces/a.jpg");
  });
});
