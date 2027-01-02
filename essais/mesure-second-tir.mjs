// Mesure, pas essai : second tir tout près d'un trou qui était déjà sur la cible quand l'image de départ a été prise,
// avec et sans le contrôle des taches posées sur un trait imprimé. Usage : node essais/mesure-second-tir.mjs
import { Detecteur } from '../app/js/vision/detecteur.js';
import { Simulateur } from '../app/js/vision/simulateur.js';
function jouer(graine, x0, y0, ecartMm, params, simu = {}) {
  const s = new Simulateur({ graine, ...simu }), mm = s.o.mmParPixel;
  s.ajouterTir(-1000, s.cx + x0 / mm, s.cy - y0 / mm);
  s.ajouterTir(3000, s.cx + (x0 + ecartMm) / mm, s.cy - y0 / mm);
  const det = new Detecteur(s.w, s.h, params);
  let t = 0;
  det.commencerReference(s.image(t));
  for (let i = 1; i < 8; i++) { t += 125; det.ajouterReference(s.image(t)); }
  det.terminerReference();
  for (t += 125; t <= 7000; t += 125) det.traiter(s.image(t), t);
  return det.impacts.length;
}
const cas = [];
for (const [nom, simu, pos] of [['papier, .22 à 0,5 mm/px', {}, [[20, 40], [-30, 55], [60, -20]]], ['visuel noir, .22 à 0,5 mm/px', {}, [[8, 6], [-10, 4], [3, -12]]]]) {
  for (const ecart of [1, 1.5, 2, 3, 4, 6]) {
    let avec = 0, sans = 0, n = 0, trop = [0, 0];
    for (const [x0, y0] of pos) for (const g of [1, 2, 3, 4, 5]) {
      const a = jouer(g, x0, y0, ecart, {}, simu), b = jouer(g, x0, y0, ecart, { traitPartMax: Infinity }, simu);
      n++; if (a === 1) avec++; if (b === 1) sans++; if (a > 1) trop[0]++; if (b > 1) trop[1]++;
    }
    cas.push({ nom, ecart, n, avec, sans, tropAvec: trop[0], tropSans: trop[1] });
    console.log(`${nom} | second tir à ${ecart} mm d'un trou déjà là au départ | compté ${avec}/${n} avec le contrôle, ${sans}/${n} sans | en trop : ${trop[0]} avec, ${trop[1]} sans`);
  }
}

