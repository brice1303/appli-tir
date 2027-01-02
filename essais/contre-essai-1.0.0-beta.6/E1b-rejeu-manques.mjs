// E1b : rejoue, tir par tir, les deux séries de E1 où le détecteur de la bêta 6 manque un tir que celui de la bêta 5 compte.
// Pour chaque tir : compté ou non par chacun des deux détecteurs, et la part de pixels « sur un trait » mesurée (détecteur B5).
// Résultat de SIMULATION. Usage : node E1b-rejeu-manques.mjs
import { cible, B5, jouer, traitsPx, dansZoneUtile } from './outils-tir.mjs';
const m = cible('pistolet-vitesse-25m');
const s0 = jouer(m, 1, { plan: () => [], finMs: 0 }).sim, rTrou = s0.rayonTrouPx, rayons = traitsPx(m, s0);
const cas = [{ R: rayons[1], dec: 0.3, graine: 9002 }, { R: rayons[3], dec: 0, graine: 9002 }];
for (const c of cas) {
  const plan = (sim, alea) => {
    const out = [], a0 = alea() * Math.PI * 2, rr = c.R + c.dec, n = Math.max(3, Math.min(8, Math.floor(2 * Math.PI * rr / (2 * rTrou + 6))));
    for (let k = 0; k < n; k++) {
      const a = a0 + k * 2 * Math.PI / n, x = sim.cx + rr * Math.cos(a), y = sim.cy + rr * Math.sin(a);
      if (!dansZoneUtile(sim, x, y, 34 + rTrou)) continue;
      out.push({ dt: out.length ? 1700 + alea() * 900 : 400 + alea() * 1200, x, y });
    }
    return out;
  };
  const a = jouer(m, c.graine, { plan }), b = jouer(m, c.graine, { plan, options: B5 });
  console.log(`\n${m.id}, ${a.sim.o.mmParPixel.toFixed(3)} mm/px, trou de ${(2 * rTrou).toFixed(1)} px ; trait de rayon ${c.R.toFixed(2)} px (zone de ${(2 * c.R * a.sim.o.mmParPixel).toFixed(0)} mm), décalage ${c.dec} px, graine ${c.graine}`);
  console.log(`bêta 6 : ${a.reels} tirs, ${a.comptes} comptés, ${a.manques.length} manqué(s), ${a.faux.length} en trop, taches écartées « sur un trait » : ${a.surTrait}`);
  console.log(`bêta 5 : ${b.reels} tirs, ${b.comptes} comptés, ${b.manques.length} manqué(s), ${b.faux.length} en trop`);
  const mm = a.sim.o.mmParPixel;
  a.sim.verite.forEach((q, i) => {
    const x = (q.x - a.sim.cx) * mm, y = (q.y - a.sim.cy) * mm;
    const dans = (r) => r.seance.impacts.some((p) => Math.hypot(p.xMm - x, p.yMm - y) <= Math.max(3 * mm, 0.4 * 5.6));
    const d5 = b.seance.detecteur.impacts.find((p) => Math.hypot(p.x - q.x, p.y - q.y) <= 3);
    console.log(`  tir ${i + 1} à ${Math.round(q.t)} ms, (${q.x.toFixed(1)} ; ${q.y.toFixed(1)}) px : bêta 6 ${dans(a) ? 'compté' : 'MANQUÉ'}, bêta 5 ${dans(b) ? 'compté' : 'MANQUÉ'}${d5 ? ` ; tache vue par la bêta 5 : ${d5.aire} px, part sur un trait ${d5.trait.toFixed(2)}` : ''}`);
  });
}
