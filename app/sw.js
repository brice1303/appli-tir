// Service worker : garde l'appli en cache pour qu'elle s'ouvre sans réseau au stand.
// À chaque livraison, changer VERSION : l'ancien cache est alors supprimé. Toute nouvelle ressource s'ajoute à FICHIERS.
// Les fichiers sont toujours demandés au serveur, jamais repris de la mémoire du navigateur : sinon une nouvelle
// version peut se remplir avec des fichiers de l'ancienne.
const VERSION = 'mouche-1.0.0-beta.11';
const FICHIERS = [
  './',
  'index.html',
  'manifest.webmanifest',
  'css/jetons.css',
  'css/appli.css',
  'donnees/cibles.json',
  'donnees/epreuves-tar.json',
  'js/app.js',
  'js/base.js',
  'js/camera.js',
  'js/carnet.js',
  'js/dessin-cible.js',
  'js/ecran-materiel.js',
  'js/ecran-minuteur.js',
  'js/ecran-photo.js',
  'js/ecran-progression.js',
  'js/icones.js',
  'js/minuteur.js',
  'js/progression.js',
  'js/sons.js',
  'js/vision/bilan.js',
  'js/vision/cibleur.js',
  'js/vision/detecteur.js',
  'js/vision/mesures.js',
  'js/vision/photo.js',
  'js/vision/redresseur.js',
  'js/vision/scene.js',
  'js/vision/score.js',
  'js/vision/seance.js',
  'js/vision/simulateur.js',
  'icones/icone.svg',
  'icones/icone-180.png',
  'icones/icone-192.png',
  'icones/icone-512.png',
];

self.addEventListener('install', (ev) => {
  ev.waitUntil(caches.open(VERSION)
    .then((cache) => cache.addAll(FICHIERS.map((f) => new Request(f, { cache: 'reload' }))))
    .then(() => self.skipWaiting()));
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
    const reseau = fetch(requete.url, { cache: 'no-cache' })
      .then((reponse) => {
        // Rangé sans les paramètres de l'adresse : une même page ne s'empile pas sous plusieurs noms.
        if (reponse && reponse.ok) cache.put(requete.url.split('?')[0], reponse.clone());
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
    return new Response('Hors ligne : cette page n\'est pas disponible sans réseau. Reconnecte-toi, puis recharge l\'appli.', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
  })());
});
