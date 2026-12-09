// The dashboard's live state: pure reducers for the three WebSocket events,
// plus the hook that loads /api/dashboard and keeps it current.
// Shared by the desktop dashboard and the mobile overview (/m).
import { useCallback, useEffect, useState } from "react";
import { api, todayISO } from "./api";
import { useLive } from "./live";

export function applyCount(d, e) {
  return {
    ...d, in: e.in, out: e.out, inside: e.inside,
    hourly: d.hourly.map((h) => (h.hour === e.hour ? { ...h, [e.direction]: h[e.direction] + 1 } : h)),
    cameras: d.cameras.map((c) => (c.camera_id === e.camera_id ? { ...c, count: c.count + 1, status: "online", last_seen: new Date().toISOString() } : c)),
  };
}

export function applyAlert(d, a) {
  return {
    ...d, latest_alerts: [a, ...d.latest_alerts].slice(0, 8),
    alerts: { ...d.alerts, [a.person.category]: d.alerts[a.person.category] + 1, pending: d.alerts.pending + 1 },
  };
}

export function applyAck(d, a) {
  const wasPending = d.latest_alerts.some((x) => x.alert_id === a.alert_id && !x.is_acknowledged);
  return {
    ...d, latest_alerts: d.latest_alerts.map((x) => (x.alert_id === a.alert_id ? a : x)),
    alerts: { ...d.alerts, pending: Math.max(0, d.alerts.pending - (wasPending ? 1 : 0)) },
  };
}

export function useDashboard(day) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const isToday = day === todayISO();

  const reload = useCallback(() => {
    api(`/api/dashboard?d=${day}`).then((d) => { setData(d); setError(""); }).catch((e) => setError(e.message));
  }, [day]);
  useEffect(() => { reload(); }, [reload]);

  // keep "today" live; camera status refreshes every 30 s
  useEffect(() => {
    if (!isToday) return;
    const t = setInterval(reload, 30000);
    return () => clearInterval(t);
  }, [isToday, reload]);

  useLive("count", (e) => { if (isToday) setData((d) => d && applyCount(d, e)); });
  useLive("alert", (a) => { if (isToday) setData((d) => d && applyAlert(d, a)); });
  useLive("alert_ack", (a) => setData((d) => d && applyAck(d, a)));

  return { data, error, isToday, reload };
}
