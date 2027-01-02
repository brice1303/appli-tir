// Banc d'essai du détecteur sur cible simulée, avec vérité terrain.
// Usage : node essais/banc.mjs            (affiche le tableau)
//         node essais/banc.mjs --ecrire   (écrit aussi essais/resultats.md)
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { Detecteur } from '../app/js/vision/detecteur.js';
import { Simulateur } from '../app/js/vision/simulateur.js';

export const IPS = 8; // images traitées par seconde, comme dans l'appli

export const SCENARIOS = [
  { id: 'nominal', nom: 'Conditions normales, .22 à 0,5 mm/px', tirs: 10, simu: {}, attendu: 'tout détecter' },
  { id: 'tremblement', nom: 'Fort tremblement (3 px) et éclairage qui varie de 15 %', tirs: 10, simu: { tremblement: 3, derive: 0.15 }, attendu: 'tout détecter' },
  { id: 'bruit', nom: 'Capteur bruité (écart-type 6)', tirs: 10, simu: { bruit: 6 }, attendu: 'tout détecter' },
  { id: 'mouche', nom: 'Mouche qui traverse la cible', tirs: 6, simu: {}, distractions: [['mouche', 5000, 6200], ['mouche', 14000, 15500]], attendu: 'aucune fausse détection' },
  { id: 'main', nom: 'Main devant la cible pendant 2 s', tirs: 6, simu: {}, distractions: [['main', 7000, 9000]], attendu: 'aucune fausse détection' },
  { id: 'petit', nom: 'Petits trous sur le papier : .22 à 1 mm/px (rayon 2,8 px)', tirs: 10, simu: { mmParPixel: 1 }, groupe: { dispersionMm: 40, centreMm: { x: 0, y: 85 } }, attendu: 'tout détecter' },
  { id: 'petit-noir', nom: 'Petits trous dans le visuel noir : .22 à 1 mm/px', tirs: 8, simu: { mmParPixel: 1 }, groupe: { dispersionMm: 22 }, attendu: 'tout détecter' },
  { id: 'gros', nom: 'Gros trous : 9 mm à 0,5 mm/px (rayon 9 px)', tirs: 8, simu: { calibreMm: 9 }, attendu: 'tout détecter' },
  { id: 'noir', nom: 'Tirs groupés dans le visuel noir', tirs: 8, simu: {}, groupe: { dispersionMm: 24 }, attendu: 'tout détecter' },
  { id: 'noir-faible', nom: 'Visuel noir, trous peu contrastés', tirs: 8, simu: { contrasteNoir: 14 }, groupe: { dispersionMm: 24 }, attendu: 'limite connue : des manques sont possibles' },
  { id: 'rapide', nom: 'Tirs rapprochés dans le temps (1 s)', tirs: 10, simu: {}, groupe: { intervalle: 1000 }, attendu: 'tout détecter' },
  { id: 'rafale', nom: 'Deux tirs par seconde (0,5 s entre deux tirs)', tirs: 12, simu: {}, groupe: { intervalle: 500, dispersionMm: 32, centreMm: { x: 14, y: -9 } }, attendu: 'tout détecter' },
  { id: 'longue', nom: 'Longue série : 30 tirs, un toutes les 0,7 s', tirs: 30, simu: {}, groupe: { intervalle: 700, dispersionMm: 45, centreMm: { x: 14, y: -9 } }, attendu: 'tout détecter, aucun tir en trop' },
  { id: 'tres-rapide', nom: 'Trois tirs par seconde (0,3 s entre deux tirs)', tirs: 10, simu: {}, groupe: { intervalle: 300, dispersionMm: 32, centreMm: { x: 14, y: -9 } }, attendu: 'limite connue : deux trous qui se touchent, tirés à moins de 0,4 s d\'écart, peuvent être comptés comme un seul' },
  { id: 'colles', nom: 'Deux trous qui se touchent, tirés à 3 s d\'écart', tirs: 0, simu: {}, fixes: [[2500, 20, 40], [5500, 25.4, 40], [8500, -30, 55], [11500, -30, 60.4]], attendu: 'tout détecter' },
  { id: 'presque-confondus', nom: 'Second tir à 1 mm du premier', tirs: 0, simu: {}, fixes: [[2500, 20, 40], [5500, 21, 40]], attendu: 'limite connue : second tir compté, position approximative' },
  { id: 'meme-trou', nom: 'Second tir exactement dans le même trou', tirs: 0, simu: {}, fixes: [[2500, 20, 40], [5500, 20, 40]], attendu: 'limite connue : le second tir est invisible' },
  { id: 'minuscule', nom: 'Trous minuscules : .22 à 2,5 mm/px (rayon 1,1 px)', tirs: 10, simu: { mmParPixel: 2.5, pasAnneauMm: 50, rayonNoirMm: 150 }, attendu: 'détecté en simulation ; à confirmer sur une vraie optique' },
];

export function jouer(scenario, graine, params = {}) {
  const simu = new Simulateur({ graine, ...scenario.simu });
  if (scenario.tirs) simu.tirsAleatoires(scenario.tirs, { debut: 2500, intervalle: 3000, dispersionMm: 45, ...(scenario.groupe || {}) });
  for (const [tt, xMm, yMm] of scenario.fixes || []) simu.ajouterTir(tt, simu.cx + xMm / simu.o.mmParPixel, simu.cy - yMm / simu.o.mmParPixel);
  for (const [type, t0, t1] of scenario.distractions || []) simu.ajouterDistraction(type, t0, t1);
  const det = new Detecteur(simu.w, simu.h, params);
  const pas = 1000 / IPS;
  let t = 0;
  det.commencerReference(simu.image(t));
  for (let i = 1; i < 8; i++) { t += pas; det.ajouterReference(simu.image(t)); }
  det.terminerReference();
  const fin = simu.verite.at(-1).t + 4000;
  let instables = 0, images = 0;
  const retards = [];
  for (t += pas; t <= fin; t += pas) {
    const r = det.traiter(simu.image(t), t);
    images++;
    if (r.etat === 'instable') instables++;
    for (const m of r.nouveaux) m.tDetection = t;
  }
  // Rapprochement avec la vérité terrain.
  const tol = Math.max(3, simu.rayonTrouPx * 0.8);
  const libres = det.impacts.slice();
  let trouves = 0, erreurPx = 0;
  for (const v of simu.verite) {
    let k = -1, dmin = tol;
    libres.forEach((m, i) => { const d = Math.hypot(m.x - v.x, m.y - v.y); if (d <= dmin) { dmin = d; k = i; } });
    if (k >= 0) {
      trouves++; erreurPx += dmin;
      retards.push(libres[k].tDetection - v.t);
      libres.splice(k, 1);
    }
  }
  return {
    reels: simu.verite.length, detectes: trouves, manques: simu.verite.length - trouves, faux: libres.length,
    erreurMm: trouves ? (erreurPx / trouves) * simu.o.mmParPixel : null,
    retardMs: retards.length ? retards.reduce((a, b) => a + b, 0) / retards.length : null,
    instables, images,
  };
}

export function campagne(graines = [1, 2, 3, 4, 5], params = {}) {
  return SCENARIOS.map((sc) => {
    const total = { reels: 0, detectes: 0, manques: 0, faux: 0, erreur: 0, nErreur: 0, retard: 0, nRetard: 0 };
    for (const g of graines) {
      const r = jouer(sc, g, params);
      total.reels += r.reels; total.detectes += r.detectes; total.manques += r.manques; total.faux += r.faux;
      if (r.erreurMm !== null) { total.erreur += r.erreurMm * r.detectes; total.nErreur += r.detectes; }
      if (r.retardMs !== null) { total.retard += r.retardMs * r.detectes; total.nRetard += r.detectes; }
    }
    return {
      ...sc, ...total,
      erreurMm: total.nErreur ? total.erreur / total.nErreur : null,
      retardMs: total.nRetard ? total.retard / total.nRetard : null,
    };
  });
}

function tableau(lignes, graines) {
  const f = (v, d = 2) => (v === null ? 'sans objet' : v.toFixed(d).replace('.', ','));
  const out = [];
  out.push('| Scénario | Tirs réels | Détectés | Manqués | Fausses détections | Erreur de position (mm) | Délai moyen (s) | Attendu |');
  out.push('| --- | --- | --- | --- | --- | --- | --- | --- |');
  for (const l of lignes) {
    out.push(`| ${l.nom} | ${l.reels} | ${l.detectes} | ${l.manques} | ${l.faux} | ${f(l.erreurMm)} | ${l.retardMs === null ? 'sans objet' : f(l.retardMs / 1000, 1)} | ${l.attendu} |`);
  }
  return out.join('\n');
}

const direct = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (direct) {
  const graines = [1, 2, 3, 4, 5];
  const debut = Date.now();
  const lignes = campagne(graines);
  const t = tableau(lignes, graines);
  console.log(t);
  console.log(`\n${graines.length} tirages par scénario, ${IPS} images par seconde, durée du banc : ${((Date.now() - debut) / 1000).toFixed(1)} s`);
  if (process.argv.includes('--ecrire')) {
    const ici = dirname(fileURLToPath(import.meta.url));
    const texte = `# Résultats du banc d'essai du détecteur\n\nCible **simulée**, avec vérité terrain. ${graines.length} tirages aléatoires par scénario, ${IPS} images traitées par seconde.\nCes chiffres mesurent l'algorithme, pas une vraie caméra ni une vraie optique : seuls des essais au stand le feront.\n\n${t}\n\nGénéré par \`node essais/banc.mjs --ecrire\`.\n`;
    writeFileSync(join(ici, 'resultats.md'), texte);
    console.log('essais/resultats.md écrit.');
  }
}
