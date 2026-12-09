import { describe, expect, it } from "vitest";
import { dropAlert, queueAlert } from "./takeoverQueue";

const al = (id, category = "blacklist") => ({ alert_id: id, person: { category } });
const ids = (q) => q.map((a) => a.alert_id);

describe("queueAlert", () => {
  it("shows the newest alert first", () => {
    expect(ids(queueAlert([al(1)], al(2)))).toEqual([2, 1]);
  });

  it("does not queue the same alert twice", () => {
    expect(ids(queueAlert([al(2), al(1)], al(1)))).toEqual([2, 1]);
  });
});

describe("dropAlert", () => {
  it("removes the handled alert so the next one shows", () => {
    expect(ids(dropAlert([al(3), al(2), al(1)], 3))).toEqual([2, 1]);
  });

  it("returns the same queue when the alert is not in it", () => {
    const q = [al(2), al(1)];
    expect(dropAlert(q, 9)).toBe(q);
  });
});
