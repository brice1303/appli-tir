// P2-E5 : second contrôle. La règle « tache sur un trait » ne joue qu'à partir d'un trou attendu de 6 points d'image.
// (a) Juste au-dessus de ce seuil : trous de 6,1 à 7,4 points posés sur un trait, la séance connaissant le bon calibre.
// (b) Largeur annoncée fausse : l'appli annonce le calibre de l'arme, pas celui des trous. Arme de 9 mm (ou .45) déclarée,
//     trous du tir simulé (5,6 mm, 4,3 points) sur le pistolet vitesse 25 m ; arme .45 sur la carabine 300 m (trous de 5 points).
// Bêta 6 d'aujourd'hui contre bêta 5 (règle coupée), mêmes images. SIMULATION. Usage : node P2-E5-seuil.mjs [graines=2]
import { writeFileSync } from 'node:fs';
import { cible, B5, jouer, traitsPx, dansZoneUtile } from './outils-tir.mjs';
const N = Number(process.argv[2]) || 2, details = [], lignes = [];
const dire = (s) => { console.log(s); lignes.push(s); };
dire('| Cas | Cible | Trou réel (px) | Largeur annoncée (px) | Règle | Séries | Tirs sur un trait | B6 manqués | B6 en trop | B5 manqués | B5 en trop | B6 écartées « sur trait » | Tirs manqués par B6 seule |');
dire('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |');
const cas = [
  ['a', 'pistolet-vitesse-25m', 7.9, 7.9], ['a', 'pistolet-vitesse-25m', 8.5, 8.5], ['a', 'pistolet-vitesse-25m', 9, 9], ['a', 'carabine-300m', 9.5, 9.5], ['a', 'carabine-300m', 11.5, 11.5],
  ['b', 'pistolet-vitesse-25m', 5.6, 9], ['b', 'pistolet-vitesse-25m', 5.6, 11.5], ['b', 'carabine-300m', 7.8, 11.5], ['b', 'pistolet-vitesse-25m', 5.6, 7.8],
];
for (const [type, id, calTrou, calAnnonce] of cas) {
  const m = cible(id), s0 = jouer(m, 1, { plan: () => [], finMs: 0 }).sim, mmpp = s0.o.mmParPixel;
  const scene = { calibreMm: calTrou, mmParPixel: mmpp }, rTrou = calTrou / 2 / mmpp, rayons = traitsPx(m, s0).filter((R) => R > 20 && R < 200);
  const L = { series: 0, reels: 0, m6: 0, f6: 0, m5: 0, f5: 0, st: 0, seul: 0 };
  let annonce = null;
  for (const R of rayons) for (const dec of [0, 0.3, -0.3]) for (let g = 1; g <= N; g++) {
    const plan = (sim, alea) => {
      const out = [], a0 = alea() * Math.PI * 2, rr = R + dec, n = Math.max(3, Math.min(8, Math.floor(2 * Math.PI * rr / (2 * rTrou + 6))));
      for (let k = 0; k < n; k++) { const a = a0 + k * 2 * Math.PI / n, x = sim.cx + rr * Math.cos(a), y = sim.cy + rr * Math.sin(a); if (!dansZoneUtile(sim, x, y, 34 + rTrou)) continue; out.push({ dt: out.length ? 1700 + alea() * 900 : 400 + alea() * 1200, x, y }); }
      return out;
    };
    const a = jouer(m, 9000 + g, { plan, scene, options: { calibreMm: calAnnonce } }), b = jouer(m, 9000 + g, { plan, scene, options: { calibreMm: calAnnonce, ...B5 } });
    annonce = a.seance.detecteur.largeurTrouPx;
    const cle = (q) => `${q.px.x.toFixed(1)};${q.px.y.toFixed(1)}`, seuls = a.manques.filter((q) => !b.manques.some((z) => cle(z) === cle(q)));
    L.series++; L.reels += a.reels; L.m6 += a.manques.length; L.f6 += a.faux.length; L.m5 += b.manques.length; L.f5 += b.faux.length; L.st += a.surTrait; L.seul += seuls.length;
    if (seuls.length) details.push({ cas: type, cible: id, calTrou, calAnnonce, rayonTraitPx: +R.toFixed(2), decalagePx: dec, graine: 9000 + g, manquesB6Seule: seuls.map((q) => ({ x: +q.px.x.toFixed(1), y: +q.px.y.toFixed(1), t: Math.round(q.t) })) });
  }
  dire(`| ${type === 'a' ? 'juste au-dessus du seuil' : 'largeur annoncée ≠ trou réel'} | ${id} | ${(2 * rTrou).toFixed(1)} (${calTrou} mm) | ${annonce.toFixed(1)} (${calAnnonce} mm) | ${annonce >= 6 ? 'joue' : 'coupée'} | ${L.series} | ${L.reels} | ${L.m6} | ${L.f6} | ${L.m5} | ${L.f5} | ${L.st} | ${L.seul} |`);
}
writeFileSync(new URL('./P2-E5-seuil.md', import.meta.url), lignes.join('\n') + '\n');
writeFileSync(new URL('./P2-E5-seuil-details.json', import.meta.url), JSON.stringify(details, null, 1));
