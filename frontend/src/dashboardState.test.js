import { describe, expect, it } from "vitest";
import { applyAck, applyAlert, applyCount } from "./dashboardState";

const alert = (id, category = "blacklist", acked = false) => ({
  alert_id: id, is_acknowledged: acked, person: { category }, camera: { camera_id: 1 },
});

const dash = (over = {}) => ({
  in: 10, out: 4, inside: 6,
  hourly: [{ hour: 8, in: 1, out: 0 }, { hour: 9, in: 5, out: 2 }],
  cameras: [
    { camera_id: 1, direction: "in", count: 7, status: "offline" },
    { camera_id: 3, direction: "out", count: 4, status: "online" },
  ],
  alerts: { blacklist: 2, vip: 1, pending: 3 },
  latest_alerts: [alert(5), alert(4, "vip"), alert(3, "blacklist", true)],
  ...over,
});

describe("applyCount", () => {
  it("adds one to hour 9 'in' and to camera 1, and takes the totals from the event", () => {
    const d = applyCount(dash(), { camera_id: 1, direction: "in", hour: 9, in: 11, out: 4, inside: 7 });
    expect(d.hourly.find((h) => h.hour === 9)).toMatchObject({ in: 6, out: 2 });
    expect(d.hourly.find((h) => h.hour === 8)).toMatchObject({ in: 1, out: 0 });
    expect(d.cameras[0]).toMatchObject({ count: 8, status: "online" });
    expect(d.cameras[1].count).toBe(4);
    expect([d.in, d.out, d.inside]).toEqual([11, 4, 7]);
  });
});

describe("applyAlert", () => {
  it("keeps the newest 8 alerts and counts the category and pending", () => {
    const eight = Array.from({ length: 8 }, (_, i) => alert(100 - i));
    const d = applyAlert(dash({ latest_alerts: eight }), alert(200));
    expect(d.latest_alerts).toHaveLength(8);
    expect(d.latest_alerts[0].alert_id).toBe(200);
    expect(d.latest_alerts.at(-1).alert_id).toBe(94);
    expect(d.alerts).toEqual({ blacklist: 3, vip: 1, pending: 4 });
  });
});

describe("applyAck", () => {
  it("lowers pending 3 -> 2 for a listed, unacknowledged alert and replaces it", () => {
    const d = applyAck(dash(), alert(4, "vip", true));
    expect(d.alerts.pending).toBe(2);
    expect(d.latest_alerts.find((a) => a.alert_id === 4).is_acknowledged).toBe(true);
  });

  it("keeps pending at 3 for an alert that is not in the list", () => {
    expect(applyAck(dash(), alert(99, "vip", true)).alerts.pending).toBe(3);
  });

  it("keeps pending at 3 for a listed alert that was already acknowledged", () => {
    expect(applyAck(dash(), alert(3, "blacklist", true)).alerts.pending).toBe(3);
  });

  it("never goes below 0", () => {
    const d = applyAck(dash({ alerts: { blacklist: 2, vip: 1, pending: 0 } }), alert(5, "blacklist", true));
    expect(d.alerts.pending).toBe(0);
  });
});
