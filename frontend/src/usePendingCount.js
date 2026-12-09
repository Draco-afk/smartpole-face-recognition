import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { useLive } from "./live";

/** How many alerts still wait for someone to press "รับทราบ" (all days), kept live. */
export function usePendingCount() {
  const [pending, setPending] = useState(0);
  const refresh = useCallback(() => {
    api("/api/alerts?acknowledged=false&limit=1").then((r) => setPending(r.total)).catch(() => {});
  }, []);
  useEffect(() => { refresh(); }, [refresh]);
  useLive("alert", refresh);
  useLive("alert_ack", refresh);
  return pending;
}
