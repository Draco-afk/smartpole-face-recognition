import { api } from "./api";

/**
 * POST the acknowledgement, then hand the updated alert to onAck if one was given.
 * The request must not sit inside `onAck?.(...)`: optional chaining skips the
 * arguments too, so a ticket without onAck would never send anything.
 */
export async function ackAlert(alertId, onAck, call = api) {
  const updated = await call(`/api/alerts/${alertId}/ack`, { method: "POST" });
  onAck?.(updated);
  return updated;
}
