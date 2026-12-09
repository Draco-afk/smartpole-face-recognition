// The guard's alert list: what still needs a "รับทราบ" stays on top.
export const LIST_MAX = 50;

const newestFirst = (a, b) => (a.detected_at < b.detected_at ? 1 : a.detected_at > b.detected_at ? -1 : b.alert_id - a.alert_id);

/** Unacknowledged first, newest first inside each group. Returns a new array. */
export function pendingFirst(list) {
  return [...list].sort((a, b) => Number(a.is_acknowledged) - Number(b.is_acknowledged) || newestFirst(a, b));
}

/** A live alert arrived: show it on top unless the active filter hides its category. */
export function addAlert(list, alert, category) {
  if (category && alert.person.category !== category) return list;
  if (list.some((x) => x.alert_id === alert.alert_id)) return list;
  return pendingFirst([alert, ...list]).slice(0, LIST_MAX);
}

/** Someone acknowledged an alert (here or on another device): swap in the new copy. */
export function replaceAlert(list, alert) {
  if (!list.some((x) => x.alert_id === alert.alert_id)) return list;
  return pendingFirst(list.map((x) => (x.alert_id === alert.alert_id ? alert : x)));
}
