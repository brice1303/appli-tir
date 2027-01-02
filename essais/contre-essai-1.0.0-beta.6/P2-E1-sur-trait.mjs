// E1 : trous posés exactement sur un trait de zone (ou à un décalage donné du trait), sur les six cibles,
// à l'échelle du tir simulé de l'appli. Chaque série : 8 tirs répartis sur un même trait, un toutes les 2 s environ,
// à un instant quelconque entre deux images. Jouée avec le détecteur de la bêta 6, puis celui de la bêta 5 (témoin).
// Usage : node E1-sur-trait.mjs [graines=3] [cible]
import { writeFileSync } from 'node:fs';
import { CIBLES, B5, jouer, traitsPx, dansZoneUtile } from './outils-tir.mjs';

const nGraines = Number(process.argv[2]) || 3, seule = process.argv[3] || null;
const lignes = [], details = [];
const total = { series: 0, reels: 0, m6: 0, f6: 0, m5: 0, f5: 0, pire: 0 };
console.log('| Cible | mm/px | trou (px) | trait (rayon px) | décalage (px) | séries | tirs | B6 manqués | B6 en trop | B5 manqués | B5 en trop | B6 écartées « sur trait » |');
console.log('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |');
for (const m of CIBLES) {
  if (seule && m.id !== seule) continue;
  // Un simulateur pour lire l'échelle.
  const s0 = jouer(m, 1, { plan: () => [], finMs: 0 }).sim;
  const rTrou = s0.rayonTrouPx, rayons = traitsPx(m, s0), rCible = Math.max(...rayons);
  for (const R of rayons) {
    if (R < 6) continue;                              // trait minuscule au centre : pas la place de 8 trous
    for (const dec of (process.env.DECS ? process.env.DECS.split(",").map(Number) : (2 * rTrou < 9 ? [0, 0.3, -0.3, 1, -1, rTrou, -rTrou] : [0, rTrou, -rTrou]))) {
      const L = { series: 0, reels: 0, m6: 0, f6: 0, m5: 0, f5: 0, st: 0 };
      for (let g = 1; g <= nGraines; g++) {
        const plan = (sim, alea) => {
          const out = [], a0 = alea() * Math.PI * 2, rr = R + dec;
          const n = Math.max(3, Math.min(8, Math.floor(2 * Math.PI * rr / (2 * rTrou + 6))));
          for (let k = 0; k < n; k++) {
            const a = a0 + k * 2 * Math.PI / n;
            const x = sim.cx + rr * Math.cos(a), y = sim.cy + rr * Math.sin(a);
            if (!dansZoneUtile(sim, x, y, 34 + rTrou)) continue;
            if (rr > rCible * 1.04) continue;
            out.push({ dt: out.length ? 1700 + alea() * 900 : 400 + alea() * 1200, x, y });
          }
          return out;
        };
        const a = jouer(m, 9000 + g, { plan }), b = jouer(m, 9000 + g, { plan, options: B5 });
        if (!a.reels) continue;
        L.series++; L.reels += a.reels; L.m6 += a.manques.length; L.f6 += a.faux.length; L.m5 += b.manques.length; L.f5 += b.faux.length; L.st += a.surTrait;
        if (a.manques.length || a.faux.length || b.manques.length || b.faux.length) {
          details.push({ cible: m.id, rayonTraitPx: +R.toFixed(2), decalagePx: +dec.toFixed(2), graine: 9000 + g, reels: a.reels,
            b6: { manques: a.manques.map((q) => ({ x: +q.px.x.toFixed(1), y: +q.px.y.toFixed(1), t: Math.round(q.t) })), enTrop: a.faux.length, surTrait: a.surTrait, residus: a.residus },
            b5: { manques: b.manques.map((q) => ({ x: +q.px.x.toFixed(1), y: +q.px.y.toFixed(1), t: Math.round(q.t) })), enTrop: b.faux.length, residus: b.residus } });
        }
      }
      if (!L.series) continue;
      console.log(`| ${m.id} | ${s0.o.mmParPixel.toFixed(3)} | ${(2 * rTrou).toFixed(1)} | ${R.toFixed(1)} | ${dec.toFixed(1)} | ${L.series} | ${L.reels} | ${L.m6} | ${L.f6} | ${L.m5} | ${L.f5} | ${L.st} |`);
      total.series += L.series; total.reels += L.reels; total.m6 += L.m6; total.f6 += L.f6; total.m5 += L.m5; total.f5 += L.f5;
    }
  }
}
console.log(`| **Total** | | | | | ${total.series} | ${total.reels} | ${total.m6} | ${total.f6} | ${total.m5} | ${total.f5} | |`);
writeFileSync(new URL(`./P2-E1-sur-trait-details${seule ? '-' + seule : ''}.json`, import.meta.url), JSON.stringify({ total, details }, null, 1));
