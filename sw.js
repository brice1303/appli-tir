// Service worker : garde l'appli en cache pour qu'elle s'ouvre sans réseau au stand.
// À chaque nouvelle version de l'appli, changer VERSION : l'ancien cache est alors supprimé.
const VERSION = 'appli-tir-0.2.0';
const FICHIERS = [
  './',
  'index.html',
  'css/app.css',
  'js/app.js',
  'js/camera.js',
  'js/stockage.js',
  'js/vision/detecteur.js',
  'js/vision/simulateur.js',
  'js/vision/mesures.js',
  'manifest.webmanifest',
  'icons/icone.svg',
  'icons/icone-180.png',
  'icons/icone-192.png',
  'icons/icone-512.png',
];

self.addEventListener('install', (ev) => {
  ev.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(FICHIERS)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (ev) => {
  ev.waitUntil(
    caches.keys()
      .then((cles) => Promise.all(cles.filter((c) => c !== VERSION).map((c) => caches.delete(c))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('fetch', (ev) => {
  const requete = ev.request;
  if (requete.method !== 'GET' || new URL(requete.url).origin !== self.location.origin) return;
  ev.respondWith((async () => {
    const cache = await caches.open(VERSION);
    const garde = await cache.match(requete, { ignoreSearch: true });
    const reseau = fetch(requete)
      .then((reponse) => {
        if (reponse && reponse.ok) cache.put(requete, reponse.clone());
        return reponse;
      })
      .catch(() => null);
    if (garde) { ev.waitUntil(reseau); return garde; }
    const reponse = await reseau;
    if (reponse) return reponse;
    if (requete.mode === 'navigate') {
      const accueil = await cache.match('index.html');
      if (accueil) return accueil;
    }
    return new Response('Hors ligne : cette ressource n\'est pas en cache.', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
  })());
});
