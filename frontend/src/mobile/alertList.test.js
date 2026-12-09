import { describe, expect, it } from "vitest";
import { addAlert, pendingFirst, replaceAlert } from "./alertList";

const al = (id, category = "blacklist", acked = false, at = `2026-12-09T10:${String(id).padStart(2, "0")}:00`) => ({
  alert_id: id, detected_at: at, is_acknowledged: acked, person: { category },
});

describe("pendingFirst", () => {
  it("puts unacknowledged alerts first, newest first inside each group", () => {
    const list = [al(5, "vip", true), al(4), al(3, "blacklist", true), al(2, "vip")];
    expect(pendingFirst(list).map((a) => a.alert_id)).toEqual([4, 2, 5, 3]);
  });

  it("does not change the list it was given", () => {
    const list = [al(5, "vip", true), al(4)];
    pendingFirst(list);
    expect(list.map((a) => a.alert_id)).toEqual([5, 4]);
  });
});

describe("addAlert", () => {
  it("puts a new alert on top when no filter is set", () => {
    expect(addAlert([al(1)], al(2, "vip"), "").map((a) => a.alert_id)).toEqual([2, 1]);
  });

  it("skips an alert of another category than the active filter", () => {
    expect(addAlert([al(1)], al(2, "vip"), "blacklist").map((a) => a.alert_id)).toEqual([1]);
  });

  it("does not add the same alert twice", () => {
    expect(addAlert([al(2), al(1)], al(2), "").map((a) => a.alert_id)).toEqual([2, 1]);
  });

  it("keeps at most 50", () => {
    const fifty = Array.from({ length: 50 }, (_, i) => al(100 + i));
    expect(addAlert(fifty, al(1), "")).toHaveLength(50);
  });
});

describe("replaceAlert", () => {
  it("swaps in the acknowledged copy and moves it below the pending ones", () => {
    const list = [al(3), al(2), al(1, "blacklist", true)];
    const out = replaceAlert(list, al(3, "blacklist", true));
    expect(out.map((a) => [a.alert_id, a.is_acknowledged])).toEqual([[2, false], [3, true], [1, true]]);
  });

  it("leaves the list alone when the alert is not in it", () => {
    const list = [al(2), al(1)];
    expect(replaceAlert(list, al(9, "vip", true))).toBe(list);
  });
});
