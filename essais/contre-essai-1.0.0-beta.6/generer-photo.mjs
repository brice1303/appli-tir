// Photo de synthèse du testeur : une C50 dessinée par le simulateur de l'appli, avec des trous. Usage : node generer-photo.mjs <dossier>
// Ce n'est pas une photo de vraie cible.
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { simulateurPour } from '../../app/js/vision/scene.js';
import { cible } from './outils-tir.mjs';
const dossier = process.argv[2], m = cible('c50'), cote = 900;
const sim = simulateurPour(m, { cote, mmParPixel: 0.68, calibreMm: 9, simu: { graine: 5, tremblement: 0, derive: 0, recul: 0, bruit: 1.5, centre: { x: 450, y: 450 } } });
const trous = [[-30, -20], [25, -45], [50, 15], [-60, 40], [8, 70], [-15, 10], [120, -60]];
for (const [x, y] of trous) sim.ajouterTir(0, sim.cx + x / 0.68, sim.cy + y / 0.68);
writeFileSync(join(dossier, 'photo-c50.gray'), Buffer.from(sim.image(10)));
writeFileSync(join(dossier, 'photo-c50.json'), JSON.stringify({ cote, mmParPixel: 0.68, trousMm: trous }));
