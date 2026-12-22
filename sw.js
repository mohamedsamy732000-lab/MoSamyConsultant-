const CACHE = 'mosamy-v1';
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.add('/')));
  self.skipWaiting();
});
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
// النت الأول، والنسخة المحفوظة لو مفيش نت
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return;
  e.respondWith(
    fetch(r).then(res => {
      if (res.status === 200) {
        const copy = res.clone();
        e.waitUntil(caches.open(CACHE).then(c => c.put(r, copy)));
      }
      return res;
    }).catch(async () => (await caches.match(r)) ||
      (r.mode === 'navigate' ? caches.match('/') : Response.error()))
  );
});
