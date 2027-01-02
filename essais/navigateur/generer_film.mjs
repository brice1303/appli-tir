// Fabrique un film de cible pour l'essai « caméra » : le navigateur le présente à l'appli comme s'il venait de la caméra.
// Usage : node generer_film.mjs <dossier>   -> <dossier>/cible.gray (images brutes en niveaux de gris) et verite.json
import { writeFileSync, openSync, writeSync, closeSync } from 'node:fs';
import { join } from 'node:path';
import { Simulateur } from '../../app/js/vision/simulateur.js';
import { cible } from '../node/outils.mjs';

const dossier = process.argv[2];
const L = 1280, H = 720, IPS = 8, DUREE_S = 22;
const m = cible('c50');
// La cible n'occupe que la moitié de la hauteur de l'image : l'appli doit s'en rapprocher toute seule.
const mmParPixel = 500 / (H * 0.5);
const centre = { x: 700, y: 340 };
const sim = new Simulateur({
  largeur: L, hauteur: H, mmParPixel, calibreMm: 9, graine: 31, centre,
  rayonNoirMm: m.visuel_mm / 2, rayonsAnneauxMm: m.zones.map((z) => z.diametre_mm / 2), cartonMm: m.carton_mm, fondNiveau: 110,
});
const tirs = [[12000, 30, -22], [15000, -18, 28], [18000, 44, 10]];   // instant (ms), puis position en px du film autour du centre
for (const [t, dx, dy] of tirs) sim.ajouterTir(t, centre.x + dx, centre.y + dy);
const f = openSync(join(dossier, 'cible.gray'), 'w');
for (let i = 0; i < IPS * DUREE_S; i++) writeSync(f, Buffer.from(sim.image(i * 1000 / IPS).buffer.slice(0)));
closeSync(f);
writeFileSync(join(dossier, 'verite.json'), JSON.stringify({
  largeur: L, hauteur: H, ips: IPS, duree_s: DUREE_S, mmParPixel, centre, calibreMm: 9,
  tirs: tirs.map(([t, dx, dy]) => ({ t, xMm: dx * mmParPixel, yMm: dy * mmParPixel })),
}));
console.log(`film : ${IPS * DUREE_S} images de ${L} x ${H}`);
