// Fabrique la vidéo d'essai que le navigateur de test présente comme une caméra.
// Usage : node essais/navigateur/generer_video.mjs <dossier de sortie>
// Écrit cible.gray (images brutes) et verite.json ; la conversion en .y4m est faite par ffmpeg dans le script de test.
import { writeFileSync, openSync, writeSync, closeSync } from 'node:fs';
import { join } from 'node:path';
import { Simulateur } from '../../js/vision/simulateur.js';

const dossier = process.argv[2] || '/tmp';
const IPS = 10, DUREE_S = 24, LARGEUR = 640, HAUTEUR = 480;
const simu = new Simulateur({ largeur: LARGEUR, hauteur: HAUTEUR, graine: 5 });
simu.tirsAleatoires(4, { debut: 8000, intervalle: 3000, dispersionMm: 35 });
const f = openSync(join(dossier, 'cible.gray'), 'w');
for (let i = 0; i < IPS * DUREE_S; i++) writeSync(f, simu.image(i * 1000 / IPS));
closeSync(f);
writeFileSync(join(dossier, 'verite.json'), JSON.stringify({ ips: IPS, dureeS: DUREE_S, largeur: LARGEUR, hauteur: HAUTEUR, mmParPixel: simu.o.mmParPixel, centre: simu.centre, tirs: simu.verite }));
console.log(`${IPS * DUREE_S} images ${LARGEUR}x${HAUTEUR}, ${simu.verite.length} tirs`);
