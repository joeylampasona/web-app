/* The Tape's service worker: shows a notification and opens what it is about.
 * It has no fetch handler on purpose. Every page still comes from the network,
 * so nobody is ever shown yesterday's prices out of a cache. */

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("push", (event) => {
  let said = {};
  try { said = event.data ? event.data.json() : {}; } catch { /* shown as the plain one below */ }
  // Always shows something: a phone that gets a push and shows nothing for it
  // takes the permission away.
  event.waitUntil(self.registration.showNotification(said.title || "The Tape", {
    body: said.body || "Something moved on your watchlist.",
    icon: "/icon-192.png?v=3",
    data: { url: typeof said.url === "string" ? said.url : "/watchlist" },
  }));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  // This site's own pages and nowhere else.
  let to = new URL("/watchlist", self.location.origin);
  try {
    const asked = new URL((event.notification.data || {}).url || "/watchlist", self.location.origin);
    if (asked.origin === self.location.origin) to = asked;
  } catch { /* the watchlist will do */ }
  event.waitUntil((async () => {
    const open = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const page of open) {
      try {
        await page.focus();
        if ("navigate" in page) { await page.navigate(to.href); return; }
      } catch { /* not ours to move: open a new one */ }
    }
    await self.clients.openWindow(to.href);
  })());
});
