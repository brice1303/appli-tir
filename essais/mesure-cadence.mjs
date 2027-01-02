// Mesure, pas essai : le comptage en direct quand les images n'arrivent pas à cadence régulière, comme sur un téléphone occupé.
// Par rapport au banc « instants quelconques » : l'écart entre deux images varie de plus ou moins 25 ms, une image sur dix
// est perdue (écart doublé), et l'image se fige une fois 0,6 s au milieu de la série.
// Usage : node essais/mesure-cadence.mjs [graines par cible, 20 par défaut]
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { Seance } from '../app/js/vision/seance.js';
import { simulateurPour } from '../app/js/vision/scene.js';
import { generateur } from '../app/js/vision/simulateur.js';

const ici = dirname(fileURLToPath(import.meta.url));
const CIBLES = JSON.parse(readFileSync(join(ici, '..', 'app', 'donnees', 'cibles.json'), 'utf8')).cibles.filter((c) => c.zones && c.visuel_mm);

function serie(m, graine, options = {}) {
  const sim = simulateurPour(m, { cote: 480, simu: { centre: { x: 252, y: 232 }, graine } });
  const seance = new Seance(480, 480, m, options);
  const alea = generateur(graine * 15485863 + 11), v = m.visuel_mm;
  let t = alea() * 133, prochain = null, tires = 0, dernierTir = -Infinity, fige = false, images = 0, perdues = 0;
  for (;;) {
    seance.traiter(sim.image(t), t); images++;
    let pas = 1000 / 60 * 8 + (alea() - 0.5) * 50;
    if (alea() < 0.1) { pas *= 2; perdues++; }
    if (seance.etat !== 'compte') { if (t > 20000) break; t += pas; continue; }
    if (prochain === null) prochain = t + 300 + alea() * 1500;
    if (!fige && tires === 5) { pas += 600; fige = true; }
    if (tires < 10 && t + pas > prochain) {
      sim.tirsAleatoires(1, { debut: Math.max(prochain, t + 1), intervalle: 0, dispersionMm: v * 0.2, centreMm: { x: v * 0.14, y: v * 0.09 } });
      tires++; dernierTir = prochain; prochain += 700 + alea() * 2300;
    }
    if (tires >= 10 && t > dernierTir + 4000) break;
    t += pas;
  }
  const mm = sim.o.mmParPixel, tol = Math.max(3 * mm, sim.o.calibreMm * 0.4);
  const libres = seance.impacts.map((q) => ({ x: q.xMm, y: q.yMm }));
  let trouves = 0;
  for (const q of sim.verite) {
    const x = (q.x - sim.cx) * mm, y = (q.y - sim.cy) * mm;
    let i = -1, d = tol;
    libres.forEach((p, j) => { const e = Math.hypot(p.x - x, p.y - y); if (e <= d) { d = e; i = j; } });
    if (i >= 0) { trouves++; libres.splice(i, 1); }
  }
  return { reels: sim.verite.length, manques: sim.verite.length - trouves, faux: libres.length, images, perdues };
}

const n = Number(process.argv[2]) || 20;
console.log('| Cible | Séries | Tirs réels | Manqués | En trop | Séries exactes | Témoin (détecteur de la bêta 5) : manqués | en trop |');
console.log('| --- | --- | --- | --- | --- | --- | --- | --- |');
const T = [0, 0, 0, 0, 0, 0, 0];
const defauts = [];
for (const m of CIBLES) {
  const L = [0, 0, 0, 0, 0, 0, 0];
  for (let g = 1; g <= n; g++) {
    const a = serie(m, g), b = serie(m, g, { detecteur: { traitPartMax: Infinity } });
    L[0]++; L[1] += a.reels; L[2] += a.manques; L[3] += a.faux; if (!a.manques && !a.faux) L[4]++; else defauts.push(`${m.id} tirage ${g} (${a.manques} manqué, ${a.faux} en trop)`);
    L[5] += b.manques; L[6] += b.faux;
  }
  console.log(`| ${m.id} | ${L.join(' | ')} |`);
  L.forEach((x, i) => { T[i] += x; });
}
console.log(`| **Total** | ${T.join(' | ')} |`);
console.log('\nSéries à défaut : ' + (defauts.join(' ; ') || 'aucune'));
