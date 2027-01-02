// E3 : cherche, pour le tir simulé de l'appli (« Essayer sans caméra », positions des tirs fixées par ?graine=N),
// des graines où l'un des 10 premiers tirs tombe sur un trait de zone, puis rejoue la série avec plusieurs cadences de toucher.
// But : trouver une série que l'on peut rejouer dans le navigateur où la bêta 6 manque un tir que la bêta 5 compte.
// Résultat de SIMULATION. Usage : node E3-recherche-graines.mjs <cible> [graines=300] [seuil px=0.45]
import { writeFileSync } from 'node:fs';
import { cible, B5, COTE, CADENCE_NAV, traitsPx } from './outils-tir.mjs';
import { Seance } from '../../app/js/vision/seance.js';
import { simulateurPour } from '../../app/js/vision/scene.js';

const m = cible(process.argv[2] || 'pistolet-vitesse-25m'), N = Number(process.argv[3]) || 300, seuil = Number(process.argv[4]) || 0.45;
const v = m.visuel_mm, tirerComme = (sim, t) => sim.tirsAleatoires(1, { debut: t, intervalle: 0, dispersionMm: v * 0.2, centreMm: { x: v * 0.14, y: v * 0.09 } });
const creer = (graine) => simulateurPour(m, { cote: COTE, simu: { centre: { x: 252, y: 232 }, graine } });

// Comme l'appli : un coup demandé pendant une image part 120 ms après elle. ecarts : nombre d'images entre deux demandes.
function passage(graine, phase, ecarts, options) {
  const sim = creer(graine), seance = new Seance(COTE, COTE, m, options);
  let prochain = null, i = 0, k = 0, fin = null;
  for (;; k++) {
    const t = phase + k * CADENCE_NAV;
    seance.traiter(sim.image(t), t);
    if (seance.etat !== 'compte') { if (t > 20000) break; continue; }
    if (prochain === null) prochain = k + 4;
    if (i < ecarts.length && k >= prochain) { tirerComme(sim, t + 120); prochain = k + ecarts[i]; i++; if (i === ecarts.length) fin = k + 30; }
    if (fin !== null && k >= fin) break;
  }
  const mm = sim.o.mmParPixel, tol = Math.max(3 * mm, sim.o.calibreMm * 0.4), libres = seance.impacts.map((q) => ({ x: q.xMm, y: q.yMm })), manques = [];
  sim.verite.forEach((q, n) => {
    const x = (q.x - sim.cx) * mm, y = (q.y - sim.cy) * mm; let j = -1, d = tol;
    libres.forEach((p, r) => { const e = Math.hypot(p.x - x, p.y - y); if (e <= d) { d = e; j = r; } });
    if (j >= 0) libres.splice(j, 1); else manques.push(n + 1);
  });
  return { reels: sim.verite.length, comptes: seance.impacts.length, manques, trop: libres.length, surTrait: seance.detecteur.surTraitEcartees };
}

const rayons = traitsPx(m, creer(1)), candidats = [];
for (let g = 1; g <= N; g++) {
  const sim = creer(g);
  for (let k = 0; k < 10; k++) tirerComme(sim, 1000 + k * 1000);
  const pres = sim.verite.map((q, n) => ({ n: n + 1, d: Math.min(...rayons.map((R) => Math.abs(Math.hypot(q.x - sim.cx, q.y - sim.cy) - R))) })).filter((q) => q.d < seuil);
  if (pres.length) candidats.push({ g, pres });
}
console.log(`${m.id} : ${candidats.length} graines sur ${N} ont un des 10 premiers tirs à moins de ${seuil} px d'un trait`);
const rythmes = [[6, 6, 6, 6, 6, 6, 6, 6, 6, 6], [8, 11, 6, 15, 7, 9, 6, 12, 10, 8], [10, 7, 13, 6, 6, 9, 14, 7, 8, 11]];
const trouvailles = [];
for (const c of candidats) {
  const lignes = [];
  let pire = 0;
  for (const [ir, ecarts] of rythmes.entries()) for (const phase of [3.1, 47.7, 91.3]) {
    const a = passage(c.g, phase, ecarts, {}), b = passage(c.g, phase, ecarts, B5);
    const enPlus = a.manques.filter((n) => !b.manques.includes(n));
    if (enPlus.length || a.trop || b.trop || a.manques.length) lignes.push({ rythme: ir, phase, b6: a, b5: b, manquesEnPlus: enPlus });
    if (enPlus.length) pire++;
  }
  if (lignes.length) { trouvailles.push({ graine: c.g, tirsSurTrait: c.pres.map((q) => `tir ${q.n} à ${q.d.toFixed(2)} px`), casAvecManqueEnPlus: pire, sur: rythmes.length * 3, lignes }); console.log(`graine ${c.g} (${c.pres.map((q) => `tir ${q.n} à ${q.d.toFixed(2)} px`).join(', ')}) : ${pire} passage(s) sur 9 où la bêta 6 manque un tir que la bêta 5 compte ; ${lignes.length} passage(s) à défaut en tout`); }
}
writeFileSync(new URL(`./E3-recherche-graines-${m.id}.json`, import.meta.url), JSON.stringify({ cible: m.id, graines: N, seuil, candidats: candidats.length, trouvailles }, null, 1));
console.log(`${trouvailles.length} graine(s) à défaut`);
