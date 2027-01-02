// Mesure de la règle de tendance de l'onglet Progression, en simulation : combien de fois un sens est annoncé quand il n'y a
// aucune évolution, et combien de fois une vraie évolution est dite. Aucun de ces chiffres n'est un résultat de stand.
// Usage : node essais/mesurer_tendance.mjs > essais/mesure-tendance.json
import * as P from '../app/js/progression.js';

const seances = (ys, pas = 7) => ys.map((y, i) => ({ x: i * pas, y }));   // une séance par semaine
let graine = 20261231;
const hasard = () => { graine = (graine * 1664525 + 1013904223) % 4294967296; return graine / 4294967296; };
const cloche = () => (hasard() + hasard() + hasard() + hasard() - 2) / Math.sqrt(1 / 3);   // en cloche, écart type 1
const franc = (ys) => ['mieux', 'moins-bien'].includes(P.sens(P.tendance(seances(ys)), true));

// 1. Aucune évolution : groupements autour de 50 mm, écart type 7 mm d'une séance à l'autre, 3 à 8 séances.
const sansEvolution = { jeux: 600, moyenne_mm: 50, ecart_type_mm: 7, sens_annonce: 0, avec_l_ancienne_regle_5_pour_cent_seul: 0, par_nombre_de_seances: {} };
for (let k = 0; k < sansEvolution.jeux; k++) {
  const n = 3 + (k % 6), ys = Array.from({ length: n }, () => 50 + 7 * cloche()), t = P.tendance(seances(ys));
  const c = sansEvolution.par_nombre_de_seances[n] || (sansEvolution.par_nombre_de_seances[n] = { jeux: 0, sens_annonce: 0 });
  c.jeux++;
  if (franc(ys)) { sansEvolution.sens_annonce++; c.sens_annonce++; }
  if (Math.abs(t.ecart) >= P.STABLE * Math.abs(t.moyenne)) sansEvolution.avec_l_ancienne_regle_5_pour_cent_seul++;
}

// 2. Une vraie évolution : combien de fois est-elle dite, selon les écarts d'une séance à l'autre.
const cas = [[80, 60, 8, 3.5], [80, 60, 8, 6], [80, 60, 8, 10], [60, 50, 6, 5], [55, 45, 5, 4], [50, 45, 10, 3], [50, 45, 20, 5], [40, 50, 8, 4]];
const evolution = cas.map(([de, a, n, ecart]) => {
  let dite = 0, contraire = 0; const jeux = 300;
  for (let k = 0; k < jeux; k++) {
    const ys = Array.from({ length: n }, (_, i) => de + (a - de) * i / (n - 1) + ecart * cloche()), s = P.sens(P.tendance(seances(ys)), true);
    if (s === (a < de ? 'mieux' : 'moins-bien')) dite++; else if (s === 'mieux' || s === 'moins-bien') contraire++;
  }
  return { de_mm: de, a_mm: a, seances: n, ecart_type_mm: ecart, jeux, evolution_dite: dite, sens_contraire: contraire };
});

console.log(JSON.stringify({ nature: 'simulation : séances fabriquées par tirage au hasard, une par semaine ; aucun résultat de stand', regle: 'sens annoncé si la pente dépasse le seuil de Student à 5 % des deux côtés et si la droite bouge d\'au moins 5 % de la moyenne', sans_evolution: sansEvolution, avec_evolution: evolution }, null, 1));
