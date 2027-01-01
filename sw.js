// Superanalisi: prima la rete, senza rete l'ultima copia. Cambiare VER a ogni versione.
const VER = 'superanalisi-1.0.6';
const FILE = ['./', 'index.html', 'fonts.css', 'dati.csv', 'stato.json', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png'];
self.addEventListener('install', e => e.waitUntil(caches.open(VER).then(c => c.addAll(FILE)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys()
  .then(k => Promise.all(k.filter(x => x.startsWith('superanalisi-') && x !== VER).map(x => caches.delete(x))))
  .then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  e.respondWith((async () => {
    const c = await caches.open(VER), copia = () => c.match(e.request, { ignoreSearch: true });
    const rete = fetch(e.request).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; });
    rete.catch(() => {});
    const lenta = new Promise(ok => setTimeout(async () => { const x = await copia(); if (x) ok(x); }, 3000));
    try { return await Promise.race([rete, lenta]); }
    catch { return (await copia()) || (e.request.mode === 'navigate' && await c.match('index.html')) || Response.error(); }
  })());
});
