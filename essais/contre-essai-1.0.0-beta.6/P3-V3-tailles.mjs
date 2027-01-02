// Troisième contrôle : largeur annoncée (calibre par défaut, 5,6 mm) et largeur du trou simulé, par cible. Calcul seul, sans tir.
import { CIBLES, COTE } from './outils-tir.mjs';
import { CALIBRE_ESSAI, echelleEssai } from '../../app/js/vision/scene.js';
for (const id of ['c50', 'carabine-10m', 'pistolet-10m', 'carabine-50m', 'pistolet-vitesse-25m', 'carabine-300m']) {
  const m = CIBLES.find((c) => c.id === id), cal = CALIBRE_ESSAI[id] || 5.6, e = echelleEssai(m, COTE, cal);
  console.log(`${id} : ${e.toFixed(4)} mm par point ; annoncé avec 5,6 mm : ${(5.6 / e).toFixed(1)} ; trou simulé (${cal} mm) : ${(cal / e).toFixed(1)}`);
}
