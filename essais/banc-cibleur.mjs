// Banc d'essai du repérage automatique de la cible et de la boucle complète, sur des scènes simulées.
// Usage : node essais/banc-cibleur.mjs [--ecrire]   (--ecrire met à jour essais/resultats-cibleur.md)
// Ce banc ne remplace pas l'essai au stand : il ne dit rien d'une vraie optique.
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { trouver } from '../app/js/vision/cibleur.js';
import { Seance, CADENCE_MS } from '../app/js/vision/seance.js';
import { simulateurPour, echelleEssai, CALIBRE_ESSAI } from '../app/js/vision/scene.js';
import { CIBLES_V1, ecraser, pente, ombre, flou } from './node/outils.mjs';

const C = 480;
const CONDITIONS = [
  ['nominal', {}, null],
  ['cible à moitié taille', { demi: true }, null],
  ['bruit fort du capteur', { simu: { bruit: 10 } }, null],
  ['fond sombre derrière le carton', { simu: { fondNiveau: 55 }, demi: true }, null],
  ['éclairage en pente (de 55 % à 100 %)', {}, (g) => pente(g, C, C, 0.55)],
  ['ombre portée sur la moitié basse (30 %)', {}, (g) => ombre(g, C, C, 0.3)],
  ['mise au point imparfaite (flou de 2 px)', {}, (g) => flou(g, C, C, 2)],
  ['10 impacts déjà présents', { tirs: 10 }, null],
  ['vue légèrement de travers (3 %)', {}, (g) => ecraser(g, C, C, 0.97)],
];
const POSITIONS = [[240, 240], [214, 262], [268, 222], [252, 250], [226, 228]];

function med(v) { const t = [...v].sort((a, b) => a - b); return t.length ? t[t.length >> 1] : NaN; }
const f = (v, d = 2) => Number.isFinite(v) ? v.toFixed(d).replace('.', ',') : 'sans objet';

const lignes = [], nonTrouvees = [];
let total = 0, trouvees = 0, tempsMs = 0, nTemps = 0;
for (const [nom, opt, transfo] of CONDITIONS) {
  const eC = [], eE = [];
  let n = 0, ok = 0;
  for (const m of CIBLES_V1) {
    const cal = CALIBRE_ESSAI[m.id];
    const base = echelleEssai(m, C, cal);
    for (let k = 0; k < POSITIONS.length; k++) {
      const [x, y] = POSITIONS[k];
      const mmParPixel = opt.demi ? base * 2 : base;
      // Sans tremblement ni dérive d'éclairage : la position vraie de la cible dans l'image est alors connue exactement.
      const s = simulateurPour(m, { mmParPixel, simu: { centre: { x, y }, graine: 100 + k, tremblement: 0, derive: 0, ...(opt.simu || {}) } });
      if (opt.tirs) s.tirsAleatoires(opt.tirs, { debut: 0, intervalle: 0, dispersionMm: m.visuel_mm * 0.55 });
      let g = s.image(1500);
      if (transfo) g = transfo(g);
      const t0 = performance.now();
      const r = trouver(g, C, C, m);
      tempsMs += performance.now() - t0; nTemps++;
      n++; total++;
      if (!r.trouve) { nonTrouvees.push(`${nom} : ${m.id}, position ${k + 1} (${r.raison})`); continue; }
      ok++; trouvees++;
      // Sous écrasement horizontal, la taille vraie du rond n'est plus définie : seule l'erreur de centre est gardée.
      eC.push(Math.hypot(r.x - x, r.y - y));
      if (!nom.startsWith('vue')) eE.push(Math.abs(r.mmParPixel / mmParPixel - 1) * 100);
    }
  }
  lignes.push(`| ${nom} | ${ok} sur ${n} | ${f(med(eC))} | ${f(Math.max(...eC))} | ${f(med(eE))} | ${f(Math.max(...eE))} |`);
}

// Refus attendus : aucune cible ne doit être annoncée.
const refus = [];
{
  let faux = 0, n = 0;
  for (const m of CIBLES_V1) {
    const cas = [
      new Uint8ClampedArray(C * C).fill(180),
      ecraser(simulateurPour(m, {}).image(0), C, C, 0.8),
      simulateurPour(m, { simu: { centre: { x: 30, y: 240 } } }).image(0),
      // Rond noir de 8 px de rayon. À cette distance les traits de zone sont bien plus fins qu'un pixel.
      simulateurPour(m, { mmParPixel: m.visuel_mm / 2 / 8, simu: { largeurTrait: 0.3 } }).image(0),
    ];
    for (const g of cas) { n++; if (trouver(g, C, C, m).trouve) faux++; }
  }
  refus.push(n, faux);
}

// Boucle complète : chercher, verrouiller, compter 10 tirs, sans aucun réglage.
const boucle = [];
for (const m of CIBLES_V1) {
  let comptes = 0, attendus = 0, faux = 0, pret = [], ecart = [];
  for (let k = 0; k < POSITIONS.length; k++) {
    const [x, y] = POSITIONS[k];
    const sim = simulateurPour(m, { simu: { centre: { x, y }, graine: 200 + k } });
    const disp = Math.min(m.visuel_mm * 0.45, 60 * sim.o.mmParPixel);
    sim.tirsAleatoires(10, { debut: 2500, intervalle: 2000, dispersionMm: disp });
    const seance = new Seance(C, C, m);
    let tPret = null;
    for (let t = 0; t <= 23000; t += CADENCE_MS) { const r = seance.traiter(sim.image(t), t); if (r.etat === 'compte' && tPret === null) tPret = t; }
    const vrais = sim.verite.map((v) => ({ x: (v.x - sim.cx) * sim.o.mmParPixel, y: (v.y - sim.cy) * sim.o.mmParPixel }));
    attendus += 10; pret.push(tPret);
    const pris = new Set();
    for (const i of seance.impacts) {
      let meilleur = -1, d = Infinity;
      vrais.forEach((v, j) => { const e = Math.hypot(i.xMm - v.x, i.yMm - v.y); if (e < d && !pris.has(j)) { d = e; meilleur = j; } });
      if (meilleur >= 0 && d < 3 * sim.o.mmParPixel + 0.5) { pris.add(meilleur); comptes++; ecart.push(d / sim.o.mmParPixel); } else faux++;
    }
  }
  boucle.push(`| ${m.id} | ${comptes} sur ${attendus} | ${faux} | ${f(med(pret) / 1000, 1)} | ${f(med(ecart))} | ${f(Math.max(...ecart))} |`);
}

const texte = `# Banc d'essai du repérage automatique

Résultats de simulation, produits par \`node essais/banc-cibleur.mjs --ecrire\`. Ce ne sont pas des résultats de terrain : le simulateur n'imite ni une vraie optique, ni la mise au point, ni le papier qui bat au vent.

Image analysée : ${C} × ${C} px. ${CIBLES_V1.length} cibles du catalogue, ${POSITIONS.length} positions par cible et par condition.

## Repérage de la cible

| Condition | Cibles trouvées | Erreur de centre médiane (px) | maximale (px) | Erreur d'échelle médiane (%) | maximale (%) |
| --- | --- | --- | --- | --- | --- |
${lignes.join('\n')}

${nonTrouvees.length ? 'Non trouvées :\n\n' + nonTrouvees.map((l) => '- ' + l).join('\n') + '\n\n' : ''}Total : ${trouvees} cibles trouvées sur ${total}. Temps moyen du repérage : ${f(tempsMs / nTemps, 1)} ms par image sur cette machine.

Refus attendus (image unie, cible très de travers, cible qui sort du cadre, cible minuscule) : ${refus[0]} cas, ${refus[1]} cible annoncée à tort.

## Boucle complète, sans aucun réglage

Pour chaque cible : ${POSITIONS.length} scènes, 10 tirs par scène, analyse à ${Math.round(1000 / CADENCE_MS)} images par seconde. L'appli cherche la cible, la verrouille, prend son image de départ et compte.

| Cible | Tirs comptés et bien placés | Impacts inventés ou mal placés | Prête à compter après (s) | Écart de position médian (px) | maximal (px) |
| --- | --- | --- | --- | --- | --- |
${boucle.join('\n')}
`;
console.log(texte);
if (process.argv.includes('--ecrire')) {
  writeFileSync(join(dirname(fileURLToPath(import.meta.url)), 'resultats-cibleur.md'), texte);
  console.log('essais/resultats-cibleur.md écrit');
}
