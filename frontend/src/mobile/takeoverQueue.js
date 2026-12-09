// Alerts waiting on the phone's takeover: the newest is shown, the rest wait behind it ("+N").

/** A new alert arrived: put it in front, once. */
export const queueAlert = (q, a) => (q.some((x) => x.alert_id === a.alert_id) ? q : [a, ...q]);

/** An alert was acknowledged, opened or timed out: take it off so the next one shows. */
export const dropAlert = (q, id) => (q.some((x) => x.alert_id === id) ? q.filter((x) => x.alert_id !== id) : q);
