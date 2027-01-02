// Film d'essai du testeur : une C50 dessinée par le simulateur de l'appli, 3 trous qui apparaissent à des instants connus.
// Présenté au navigateur à la place de la caméra. Ce n'est pas une vraie caméra ni une vraie cible.
// Usage : node generer-film.mjs <dossier>   (écrit film.gray et film.json ; ffmpeg en fait un .y4m)
import { openSync, writeSync, closeSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Simulateur } from '../../app/js/vision/simulateur.js';
import { cible } from './outils-tir.mjs';
const dossier = process.argv[2], m = cible('c50'), W = 640, H = 480, ips = 10, duree = 60, mm = 0.8;
const sim = new Simulateur({ largeur: W, hauteur: H, mmParPixel: mm, calibreMm: 5.6, graine: 11, rayonNoirMm: m.visuel_mm / 2, rayonsAnneauxMm: m.zones.map((z) => z.diametre_mm / 2), cartonMm: m.carton_mm, centre: { x: 322, y: 236 } });
const tirs = [{ t: 14000, xMm: 22, yMm: -31 }, { t: 19000, xMm: -40, yMm: 12 }, { t: 24000, xMm: 61, yMm: 44 }];
for (const q of tirs) sim.ajouterTir(q.t, sim.cx + q.xMm / mm, sim.cy + q.yMm / mm);
const f = openSync(join(dossier, 'film.gray'), 'w');
for (let k = 0; k < ips * duree; k++) writeSync(f, Buffer.from(sim.image(k * 1000 / ips)));
closeSync(f);
writeFileSync(join(dossier, 'film.json'), JSON.stringify({ largeur: W, hauteur: H, ips, duree, mmParPixel: mm, centre: { x: 322, y: 236 }, tirs }));
