// E4 : rejoue les deux séries « 15 tirs, un toutes les 0,7 s » (graine 32001) où la bêta 6 compte encore un impact en trop.
// Pour l'impact en trop : sa place, le trait le plus proche, le tir vrai le plus proche, la part de pixels sur un trait. SIMULATION.
import { cible, B5, jouer, traitsPx } from './outils-tir.mjs';
const planHasard = (n, dt) => (sim, alea) => {
  const out = [], r = sim.rayonTrouPx, rCible = Math.max(...sim.o.rayonsAnneauxMm) / sim.o.mmParPixel;
  const rMax = Math.min(rCible - r, ...[sim.cx, sim.cy, sim.w - sim.cx, sim.h - sim.cy].map((v) => v - 36 - r));
  let essais = 0;
  while (out.length < n && essais++ < 5000) {
    const a = alea() * Math.PI * 2, d = Math.sqrt(alea()) * rMax, x = sim.cx + d * Math.cos(a), y = sim.cy + d * Math.sin(a);
    if (out.some((q) => Math.hypot(q.x - x, q.y - y) < 2 * r + 3)) continue;
    out.push({ dt: out.length ? dt + alea() * 0 : 300 + alea() * 1500, x, y });
  }
  return out;
};
for (const id of ['c50', 'carabine-10m']) {
  const m = cible(id);
  const a = jouer(m, 32001, { plan: planHasard(15, 700) }), b = jouer(m, 32001, { plan: planHasard(15, 700), options: B5 });
  const mm = a.sim.o.mmParPixel, rayons = traitsPx(m, a.sim);
  console.log(`\n${id}, graine 32001, 15 tirs espacés de 0,7 s, ${mm.toFixed(3)} mm/px, trou de ${(2 * a.sim.rayonTrouPx).toFixed(1)} px`);
  console.log(`bêta 6 : ${a.comptes} impacts pour ${a.reels} tirs (${a.manques.length} manqué, ${a.faux.length} en trop) ; taches écartées « sur un trait » : ${a.surTrait}`);
  console.log(`bêta 5 : ${b.comptes} impacts pour ${b.reels} tirs (${b.manques.length} manqué, ${b.faux.length} en trop)`);
  for (const f of a.faux) {
    const px = { x: a.sim.cx + f.x / mm, y: a.sim.cy + f.y / mm }, r = Math.hypot(px.x - a.sim.cx, px.y - a.sim.cy);
    const dTrait = Math.min(...rayons.map((R) => Math.abs(r - R)));
    const proches = a.sim.verite.map((q, i) => ({ i: i + 1, d: Math.hypot(q.x - px.x, q.y - px.y), t: q.t })).sort((u, v) => u.d - v.d)[0];
    const det = a.seance.detecteur.impacts.find((q) => Math.hypot(q.x - px.x, q.y - px.y) < 2);
    const tirsAvant = a.sim.verite.filter((q) => q.t <= f.t).map((q) => Math.round(q.t));
    console.log(`  impact en trop compté à ${Math.round(f.t)} ms en (${px.x.toFixed(1)} ; ${px.y.toFixed(1)}) px : à ${dTrait.toFixed(2)} px d'un trait de zone ; tir vrai le plus proche : n° ${proches.i}, à ${proches.d.toFixed(1)} px (${(proches.d / (2 * a.sim.rayonTrouPx)).toFixed(1)} calibre) ; tache : ${det ? `${det.aire} px, part sur un trait ${det.trait.toFixed(2)}` : 'non retrouvée'} ; derniers tirs partis : ${tirsAvant.slice(-3).join(', ')} ms`);
  }
}
