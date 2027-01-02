// Sonde : part de pixels « sur un trait » des vrais tirs posés sur un trait ou à côté, selon le décalage.
// Sert à trouver les configurations les plus proches de la limite de 42 %. Usage : node sonde-part-trait.mjs cible [largeurTrait] [calibreMm] [tremblement]
import { cible, jouer, traitsPx, dansZoneUtile } from './outils-tir.mjs';
const m = cible(process.argv[2] || 'pistolet-vitesse-25m');
const simu = {};
if (process.argv[3]) simu.largeurTrait = Number(process.argv[3]);
if (process.argv[5]) simu.tremblement = Number(process.argv[5]);
const scene = process.argv[4] && Number(process.argv[4]) ? { calibreMm: Number(process.argv[4]), mmParPixel: jouer(m, 1, { plan: () => [], finMs: 0 }).sim.o.mmParPixel } : {};
const s0 = jouer(m, 1, { plan: () => [], finMs: 0, scene }).sim, rTrou = s0.rayonTrouPx;
console.log(`${m.id} : ${s0.o.mmParPixel.toFixed(3)} mm/px, trou ${(2 * rTrou).toFixed(1)} px, demi-largeur de trait ${s0.o.largeurTrait} px, tremblement ${s0.o.tremblement}`);
for (const dec of [0, 0.3, -0.3, 0.6, -0.6, 1, -1, 1.5, -1.5, 2, -2]) {
  const parts = []; let reels = 0, manques = 0, faux = 0, st = 0;
  for (const R of traitsPx(m, s0)) {
    if (R < 20 || R > 200) continue;
    for (const g of [1, 2]) {
      const plan = (sim, alea) => {
        const out = [], a0 = alea() * Math.PI * 2, rr = R + dec, n = Math.max(3, Math.min(10, Math.floor(2 * Math.PI * rr / (2 * rTrou + 8))));
        for (let k = 0; k < n; k++) {
          const a = a0 + k * 2 * Math.PI / n, x = sim.cx + rr * Math.cos(a), y = sim.cy + rr * Math.sin(a);
          if (!dansZoneUtile(sim, x, y, 34 + rTrou)) continue;
          out.push({ dt: out.length ? 1500 + alea() * 900 : 400 + alea() * 1200, x, y });
        }
        return out;
      };
      const r = jouer(m, 700 + g, { plan, simu, scene, options: { detecteur: { traitPartMax: Infinity } } });
      const r6 = jouer(m, 700 + g, { plan, simu, scene });
      reels += r.reels; manques += r6.manques.length; faux += r6.faux.length; st += r6.surTrait;
      for (const q of r.seance.detecteur.impacts) parts.push({ p: q.trait, aire: q.aire });
    }
  }
  parts.sort((a, b) => b.p - a.p);
  const au = parts.filter((q) => q.p > 0.42).length;
  console.log(`décalage ${String(dec).padStart(4)} px : ${reels} tirs ; parts (détecteur B5) max ${parts[0] ? parts[0].p.toFixed(2) : '-'} (aire ${parts[0] ? parts[0].aire : '-'}), médiane ${parts.length ? parts[parts.length >> 1].p.toFixed(2) : '-'}, au-dessus de 0,42 : ${au} ; B6 : ${manques} manqués, ${faux} en trop, ${st} écartées sur trait`);
}
