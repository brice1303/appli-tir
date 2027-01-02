// E3b : pour une graine du tir simulé de l'appli, le premier tir (ou les n premiers) rejoué avec des délais variés
// entre « Tire quand tu veux » et le toucher, et plusieurs instants de première image. Bêta 6 contre bêta 5. SIMULATION.
// Usage : node E3b-graine-detail.mjs <cible> <graine> <nTirs>
import { cible, B5, COTE, CADENCE_NAV } from './outils-tir.mjs';
import { Seance } from '../../app/js/vision/seance.js';
import { simulateurPour } from '../../app/js/vision/scene.js';
const m = cible(process.argv[2]), graine = Number(process.argv[3]), nTirs = Number(process.argv[4]) || 1, v = m.visuel_mm;
function passage(phase, attente, ecart, options) {
  const sim = simulateurPour(m, { cote: COTE, simu: { centre: { x: 252, y: 232 }, graine } }), seance = new Seance(COTE, COTE, m, options);
  let prochain = null, i = 0, fin = null;
  for (let k = 0; ; k++) {
    const t = phase + k * CADENCE_NAV;
    seance.traiter(sim.image(t), t);
    if (seance.etat !== 'compte') { if (t > 20000) break; continue; }
    if (prochain === null) prochain = k + attente;
    if (i < nTirs && k >= prochain) { sim.tirsAleatoires(1, { debut: t + 120, intervalle: 0, dispersionMm: v * 0.2, centreMm: { x: v * 0.14, y: v * 0.09 } }); prochain = k + ecart; i++; if (i === nTirs) fin = k + 30; }
    if (fin !== null && k >= fin) break;
  }
  return { comptes: seance.impacts.length, surTrait: seance.detecteur.surTraitEcartees, parts: seance.detecteur.impacts.map((q) => +q.trait.toFixed(2)) };
}
let n = 0, m6 = 0, m5 = 0;
for (const attente of [1, 2, 3, 4, 6, 8, 11, 15, 22]) {
  const ligne = [];
  for (const phase of [3.1, 25.4, 47.7, 69.9, 91.3, 113.5]) {
    const a = passage(phase, attente, 9, {}), b = passage(phase, attente, 9, B5);
    n++; if (a.comptes < nTirs) m6++; if (b.comptes < nTirs) m5++;
    ligne.push(`${a.comptes}/${b.comptes}${a.surTrait ? '*' : ''}(${b.parts.join(',')})`);
  }
  console.log(`toucher ${attente} image(s) après « Tire quand tu veux » : bêta 6 / bêta 5 comptés (parts sur un trait vues par la bêta 5) : ${ligne.join('  ')}`);
}
console.log(`${m.id}, graine ${graine}, ${nTirs} tir(s) : ${n} passages ; séries incomplètes : bêta 6 ${m6}, bêta 5 ${m5}  (* : une tache écartée « sur un trait » par la bêta 6)`);
