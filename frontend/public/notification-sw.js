// Native notification bridge imported by the generated PWA service worker.
// Native notification bridge imported by the generated PWA service worker.
self.addEventListener('push', (event) => {
  let payload = {};
  try {
    payload = event.data ? event.data.json() : {};
  } catch (e) {
    payload = { title: 'Simply Useful Alert', body: event.data ? event.data.text() : '' };
  }

  const title = payload.title || 'Simply Useful';
  const targetUrl = (payload.data && payload.data.url) || payload.url || '/';

  event.waitUntil(
    self.registration.showNotification(title, {
      body: payload.body || 'You have a new update.',
      icon: payload.icon || '/android-chrome-192x192.png',
      badge: payload.badge || '/android-chrome-192x192.png',
      tag: payload.tag || 'kamla-push-notification',
      renotify: true,
      requireInteraction: false,
      vibrate: [200, 100, 200],
      data: { ...(payload.data || {}), url: targetUrl },
    })
  );
});

self.addEventListener('message', (event) => {
  if (!event.data || event.data.type !== 'SHOW_NOTIFICATION') return;

  const { title, body, icon, tag, data, renotify, silent } = event.data;
  self.registration.showNotification(title, {
    body: body || '',
    icon: icon || '/android-chrome-192x192.png',
    badge: '/android-chrome-192x192.png',
    tag: tag || 'kamla-notification',
    renotify: Boolean(renotify),
    silent: silent !== undefined ? Boolean(silent) : false,
    vibrate: [200, 100, 200],
    data: data || {},
  });
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const targetUrl = (event.notification.data && event.notification.data.url) || '/';

  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clientList) => {
      for (const client of clientList) {
        if (client.url.includes(self.location.origin) && 'focus' in client) {
          if (targetUrl && client.navigate) {
            client.navigate(targetUrl);
          }
          return client.focus();
        }
      }

      if (self.clients.openWindow) {
        return self.clients.openWindow(targetUrl);
      }
    })
  );
});
