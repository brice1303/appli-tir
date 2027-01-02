// P2-E3 : second contrôle. Rejoue les 18 graines du tir simulé (pistolet vitesse 25 m) où le premier passage avait vu un défaut,
// avec les mêmes 9 rythmes de toucher, bêta 6 d'aujourd'hui contre bêta 5 (règle coupée). SIMULATION.
// Usage : node P2-E3-graines.mjs [calibreMm annoncé à la séance, 5.6 par défaut]
import { readFileSync, writeFileSync } from 'node:fs';
import { cible, B5, COTE, CADENCE_NAV } from './outils-tir.mjs';
import { Seance } from '../../app/js/vision/seance.js';
import { simulateurPour } from '../../app/js/vision/scene.js';
const avant = JSON.parse(readFileSync(new URL('./E3-recherche-graines-pistolet-vitesse-25m.json', import.meta.url), 'utf8'));
const cal = Number(process.argv[2]) || null;
const m = cible('pistolet-vitesse-25m'), v = m.visuel_mm;
function passage(graine, phase, ecarts, options) {
  const sim = simulateurPour(m, { cote: COTE, simu: { centre: { x: 252, y: 232 }, graine } }), seance = new Seance(COTE, COTE, m, { ...(cal ? { calibreMm: cal } : {}), ...options });
  let prochain = null, i = 0, fin = null;
  for (let k = 0; ; k++) {
    const t = phase + k * CADENCE_NAV;
    seance.traiter(sim.image(t), t);
    if (seance.etat !== 'compte') { if (t > 20000) break; continue; }
    if (prochain === null) prochain = k + 4;
    if (i < ecarts.length && k >= prochain) { sim.tirsAleatoires(1, { debut: t + 120, intervalle: 0, dispersionMm: v * 0.2, centreMm: { x: v * 0.14, y: v * 0.09 } }); prochain = k + ecarts[i]; i++; if (i === ecarts.length) fin = k + 30; }
    if (fin !== null && k >= fin) break;
  }
  const mm = sim.o.mmParPixel, tol = Math.max(3 * mm, sim.o.calibreMm * 0.4), libres = seance.impacts.map((q) => ({ x: q.xMm, y: q.yMm })), manques = [];
  sim.verite.forEach((q, n) => { const x = (q.x - sim.cx) * mm, y = (q.y - sim.cy) * mm; let j = -1, d = tol; libres.forEach((p, r) => { const e = Math.hypot(p.x - x, p.y - y); if (e <= d) { d = e; j = r; } }); if (j >= 0) libres.splice(j, 1); else manques.push(n + 1); });
  return { reels: sim.verite.length, comptes: seance.impacts.length, manques, trop: libres.length, surTrait: seance.detecteur.surTraitEcartees, largeurAnnoncee: seance.detecteur.largeurTrouPx };
}
const rythmes = [[6, 6, 6, 6, 6, 6, 6, 6, 6, 6], [8, 11, 6, 15, 7, 9, 6, 12, 10, 8], [10, 7, 13, 6, 6, 9, 14, 7, 8, 11]];
let n = 0, m6 = 0, m5 = 0, t6 = 0, t5 = 0, enPlus = 0, differents = 0, st = 0, largeur = null; const lignes = [];
for (const g of avant.trouvailles.map((t) => t.graine)) {
  for (const [ir, ecarts] of rythmes.entries()) for (const phase of [3.1, 47.7, 91.3]) {
    const a = passage(g, phase, ecarts, {}), b = passage(g, phase, ecarts, B5);
    n++; m6 += a.manques.length; m5 += b.manques.length; t6 += a.trop; t5 += b.trop; st += a.surTrait; largeur = a.largeurAnnoncee;
    const plus = a.manques.filter((x) => !b.manques.includes(x));
    if (plus.length) enPlus++;
    if (JSON.stringify([a.comptes, a.manques, a.trop]) !== JSON.stringify([b.comptes, b.manques, b.trop])) { differents++; lignes.push({ graine: g, rythme: ir, phase, b6: a, b5: b }); }
  }
}
const sortie = { calibreAnnonceMm: cal || 5.6, largeurAnnonceePx: largeur, graines: avant.trouvailles.length, passages: n, tirs: n * 10, b6: { manques: m6, enTrop: t6, ecarteesSurTrait: st }, b5: { manques: m5, enTrop: t5 }, passagesAvecManqueEnPlus: enPlus, passagesDifferents: differents, lignes };
console.log(JSON.stringify({ ...sortie, lignes: undefined }));
for (const l of lignes) console.log(`  différent : graine ${l.graine}, rythme ${l.rythme}, phase ${l.phase} : bêta 6 ${l.b6.comptes} comptés, manqués ${JSON.stringify(l.b6.manques)}, en trop ${l.b6.trop} ; bêta 5 ${l.b5.comptes}, manqués ${JSON.stringify(l.b5.manques)}, en trop ${l.b5.trop}`);
writeFileSync(new URL(`./P2-E3-graines${cal ? '-cal' + cal : ''}.json`, import.meta.url), JSON.stringify(sortie, null, 1));
