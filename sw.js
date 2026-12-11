// Service worker: la web abre al instante y funciona con mala cobertura.
// - Página, datos y precios en directo del Ministerio: primero red (siempre lo último);
//   la copia guardada solo se usa si no hay conexión.
// - Precios de días pasados (no cambian), Leaflet e iconos: primero la copia guardada.
// - Rutas (OSRM) y teselas del mapa: solo red.
const CACHE = 'surtidor-v5';  // al cambiar el nombre se borran las copias antiguas
const BASE = ['./', 'index.html', 'manifest.webmanifest', 'icono-192.png',
  'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css',
  'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(BASE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || /project-osrm|tile\.openstreetmap/.test(url.host)) return;
  const guardar = r => {if (r.ok) {const copia = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copia))} return r};
  const primeroCache = /cdnjs\.cloudflare\.com/.test(url.host) || /\.png$|manifest/.test(url.pathname)
    || (/serviciosmin/.test(url.host) && /EstacionesTerrestresHist/.test(url.pathname));
  e.respondWith(primeroCache
    ? caches.match(e.request).then(r => r || fetch(e.request).then(guardar))
    : (/serviciosmin/.test(url.host) ? fetch(url.href, {cache: 'no-store', headers: {Accept: 'application/json'}}) : fetch(e.request))
        .then(guardar).catch(() => caches.match(e.request, {ignoreSearch: true})));
});
