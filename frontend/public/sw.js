// Smart Pole service worker. It only shows Push alerts and opens the right page when one is tapped.
// No fetch handler on purpose: nothing is cached, so the site never serves a stale screen.

self.addEventListener("push", (event) => {
  let d = {};
  try {
    d = event.data ? event.data.json() : {};
  } catch {
    d = { body: event.data ? event.data.text() : "" };
  }
  event.waitUntil(
    self.registration.showNotification(d.title || "Smart Pole", {
      body: d.body || "",
      tag: d.tag,
      data: { url: d.url || "/m/alerts" },
      icon: "/icons/icon-192.png",
      badge: "/icons/icon-192.png",
      requireInteraction: d.category === "blacklist", // a Blacklist alert stays until someone taps it
    })
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = new URL(event.notification.data?.url || "/m/alerts", self.location.origin).href;
  event.waitUntil(
    (async () => {
      const wins = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
      const open = wins.find((w) => new URL(w.url).pathname.startsWith("/m"));
      if (open) {
        try {
          await open.focus();
          await open.navigate(url); // fails on a page opened before this worker took over
          return;
        } catch { /* fall through to a new window */ }
      }
      await self.clients.openWindow(url);
    })()
  );
});
