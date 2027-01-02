// Fait tourner le repérage de l'appli (js/vision/cibleur.js) sur des photos déjà décodées.
// Entrée : un fichier JSON { modele: 'c50', photos: [{ nom, brut, w, h }] }, « brut » = fichier RGBA, 4 octets par pixel.
// Même chemin que l'appli : carré central de l'image -> 480 × 480 -> gris -> trouver(), puis rapprochement automatique
// (zoneRapprochee) et second repérage. Sortie : JSON sur la sortie standard, positions en px de la photo d'origine.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { trouver } from '../../app/js/vision/cibleur.js';
import { zoneRapprochee } from '../../app/js/vision/seance.js';
import { versGris } from '../../app/js/vision/detecteur.js';

const ICI = dirname(fileURLToPath(import.meta.url));
const COTE = 480;                       // côté de l'image analysée par l'appli
const entree = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const catalogue = JSON.parse(readFileSync(join(ICI, '../../app/donnees/cibles.json'), 'utf8')).cibles;
const modele = catalogue.find((c) => c.id === entree.modele);

// Réduction d'une zone carrée de la photo vers COTE × COTE, par moyenne des pixels couverts (proche de ce que fait le navigateur).
function prendre(rgba, w, h, zone) {
  const sortie = new Uint8ClampedArray(COTE * COTE * 4), pas = zone.c / COTE;
  for (let j = 0; j < COTE; j++) {
    const y0 = Math.floor(zone.y + j * pas), y1 = Math.max(y0 + 1, Math.floor(zone.y + (j + 1) * pas));
    for (let i = 0; i < COTE; i++) {
      const x0 = Math.floor(zone.x + i * pas), x1 = Math.max(x0 + 1, Math.floor(zone.x + (i + 1) * pas));
      let r = 0, g = 0, b = 0, n = 0;
      for (let y = y0; y < y1 && y < h; y++) for (let x = x0; x < x1 && x < w; x++) { const p = (y * w + x) * 4; r += rgba[p]; g += rgba[p + 1]; b += rgba[p + 2]; n++; }
      const q = (j * COTE + i) * 4;
      if (n) { sortie[q] = r / n; sortie[q + 1] = g / n; sortie[q + 2] = b / n; }
      sortie[q + 3] = 255;
    }
  }
  return versGris(sortie);
}

function passe(rgba, w, h, zone) {
  const r = trouver(prendre(rgba, w, h, zone), COTE, COTE, modele);
  const k = zone.c / COTE, arr = (v, d = 2) => (Number.isFinite(v) ? +v.toFixed(d) : null);
  const dans = (r.x != null) ? { x: arr(zone.x + r.x * k), y: arr(zone.y + r.y * k), rayon: arr(r.rayon * k) } : {};
  return { brut: r, vue: { zone, trouve: r.trouve, raison: r.raison || null, ...dans, rayon_analyse_px: arr(r.rayon), confiance: arr(r.confiance, 3), ovalite: arr(r.ovalite, 3), couverture: arr(r.couverture, 3), residu_px: arr(r.residu) } };
}

const resultats = [];
for (const ph of entree.photos) {
  const rgba = readFileSync(ph.brut), c = Math.min(ph.w, ph.h);
  const zone0 = { x: Math.round((ph.w - c) / 2), y: Math.round((ph.h - c) / 2), c };
  const p1 = passe(rgba, ph.w, ph.h, zone0);
  const ligne = { nom: ph.nom, w: ph.w, h: ph.h, vue_ensemble: p1.vue, rapprochee: null };
  if (p1.brut.trouve) {
    const z = zoneRapprochee(p1.brut, zone0, COTE, ph.w, ph.h);
    if (z) ligne.rapprochee = passe(rgba, ph.w, ph.h, z).vue;
  }
  const fin = ligne.rapprochee || ligne.vue_ensemble;
  ligne.final = { trouve: fin.trouve, raison: fin.raison, x: fin.x ?? null, y: fin.y ?? null, rayon: fin.rayon ?? null, etape: ligne.rapprochee ? 'après rapprochement' : 'vue d\'ensemble' };
  resultats.push(ligne);
}
process.stdout.write(JSON.stringify({ modele: { id: modele.id, visuel_mm: modele.visuel_mm, zones: modele.zones }, resultats }, null, 1));
