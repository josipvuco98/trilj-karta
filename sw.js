// Karta Trilj – rad bez interneta. Sve datoteke karte poslužuju se iz spremljenog,
// a index.html i podaci prvo s mreže (da stignu novosti), pa iz spremljenog kad nema signala.
const CACHE = 'trilj-karta-v2';
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', 'index.html', 'vendor/leaflet/leaflet.js', 'vendor/leaflet/leaflet.css', 'vendor/geoman/leaflet-geoman.min.js', 'vendor/geoman/leaflet-geoman.css', 'manifest.webmanifest', 'icon-192.png'])).catch(() => {}));
  self.skipWaiting();
});
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return; // vanjske podloge idu ravno na mrežu
  const fresh = req.mode === 'navigate' || /\.(html|json|webmanifest|js|css)$/.test(url.pathname) || url.pathname.endsWith('/');
  e.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const key = req.mode === 'navigate' ? 'index.html' : req;
    if (fresh) {
      try { const r = await fetch(req); if (r.ok) cache.put(key, r.clone()); return r; }
      catch (err) { return (await cache.match(key, { ignoreSearch: true })) || (await cache.match(req, { ignoreSearch: true })) || Response.error(); }
    }
    const hit = await cache.match(req, { ignoreSearch: true });
    if (hit) return hit;
    const r = await fetch(req);
    if (r.ok && /\/tiles\//.test(url.pathname)) cache.put(req, r.clone()); // pregledane pločice ostaju spremljene
    return r;
  })());
});
