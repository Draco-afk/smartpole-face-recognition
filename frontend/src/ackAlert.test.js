import { describe, expect, it, vi } from "vitest";
import { ackAlert } from "./ackAlert";

describe("ackAlert", () => {
  it("sends the acknowledgement even when no onAck callback is given", async () => {
    const call = vi.fn().mockResolvedValue({ alert_id: 7, is_acknowledged: true });
    await ackAlert(7, undefined, call);
    expect(call).toHaveBeenCalledWith("/api/alerts/7/ack", { method: "POST" });
  });

  it("hands the updated alert to onAck and returns it", async () => {
    const updated = { alert_id: 7, is_acknowledged: true };
    const onAck = vi.fn();
    const r = await ackAlert(7, onAck, vi.fn().mockResolvedValue(updated));
    expect(onAck).toHaveBeenCalledWith(updated);
    expect(r).toBe(updated);
  });
});
