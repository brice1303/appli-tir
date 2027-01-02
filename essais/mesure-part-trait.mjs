// Mesure, pas essai : part moyenne de pixels posés sur un trait imprimé, pour chaque tache confirmée par le détecteur.
// Vrais tirs d'un côté, impacts en trop de l'autre, la règle des taches sur un trait étant coupée (traitPartMax infini).
// C'est cette mesure qui a servi à placer la limite de la règle. Usage : node essais/mesure-part-trait.mjs
// La règle ne joue que là où le trou attendu fait au moins traitTrouMinPx points d'image : la mesure est donnée à part
// pour ces cibles et pour les autres (contre-essai indépendant de la 1.0 bêta 6, constat I1).
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { Seance, CADENCE_MS } from '../app/js/vision/seance.js';
import { simulateurPour } from '../app/js/vision/scene.js';
import { generateur } from '../app/js/vision/simulateur.js';
import { PARAMS_DEFAUT } from '../app/js/vision/detecteur.js';
const ici = dirname(fileURLToPath(import.meta.url));
const CIBLES = JSON.parse(readFileSync(join(ici, '..', 'app', 'donnees', 'cibles.json'), 'utf8')).cibles.filter((c) => c.zones && c.visuel_mm);
const vrais = [], faux = [], manques = [], largeurs = new Map(), reelles = new Map();
const OPT = { detecteur: { traitPartMax: Infinity } };
function bilan(m, graine, mode, sim, seance) {
  const g = seance.geometrie, mm = sim.o.mmParPixel, libres = sim.verite.map((q) => ({ x: q.x, y: q.y }));
  for (const imp of seance.detecteur.impacts) {
    const x = sim.cx + (imp.x - g.x) * g.mmParPixel / mm, y = sim.cy + (imp.y - g.y) * g.mmParPixel / mm;
    let i = -1, d = Math.max(3, sim.o.calibreMm * 0.4 / mm);
    libres.forEach((q, j) => { const e = Math.hypot(q.x - x, q.y - y); if (e <= d) { d = e; i = j; } });
    const large = seance.detecteur.largeurTrouPx, regle = large === null || large >= PARAMS_DEFAUT.traitTrouMinPx;
    largeurs.set(m.id, large); reelles.set(m.id, sim.o.calibreMm / sim.o.mmParPixel);
    const fiche = { cible: m.id, graine, mode, aire: imp.aire, part: +(imp.trait ?? -1).toFixed(2), regle };
    if (i >= 0) { libres.splice(i, 1); vrais.push(fiche); } else faux.push(fiche);
  }
  if (libres.length) manques.push({ cible: m.id, graine, mode, n: libres.length });
}
function reguliere(m, graine) {
  const cadenceMs = 1000 / 60 * 8;
  const sim = simulateurPour(m, { cote: 480, simu: { centre: { x: 252, y: 232 }, graine } });
  const seance = new Seance(480, 480, m, OPT);
  const alea = generateur(graine * 104729 + 7), v = m.visuel_mm, phase = alea() * cadenceMs;
  let prochain = null, tires = 0, dernierTir = -Infinity;
  for (let k = 0; ; k++) {
    const t = phase + k * cadenceMs;
    seance.traiter(sim.image(t), t);
    if (seance.etat !== 'compte') { if (t > 20000) break; continue; }
    if (prochain === null) prochain = t + 300 + alea() * 1500;
    if (tires < 10 && t + cadenceMs > prochain) { sim.tirsAleatoires(1, { debut: Math.max(prochain, t + 1), intervalle: 0, dispersionMm: v * 0.2, centreMm: { x: v * 0.14, y: v * 0.09 } }); tires++; dernierTir = prochain; prochain += 700 + alea() * 2300; }
    if (tires >= 10 && t > dernierTir + 4000) break;
  }
  bilan(m, graine, 'régulière', sim, seance);
}
function irreguliere(m, graine) {
  const sim = simulateurPour(m, { cote: 480, simu: { centre: { x: 252, y: 232 }, graine } });
  const seance = new Seance(480, 480, m, OPT);
  const alea = generateur(graine * 15485863 + 11), v = m.visuel_mm;
  let t = alea() * 133, prochain = null, tires = 0, dernierTir = -Infinity, fige = false;
  for (;;) {
    seance.traiter(sim.image(t), t);
    let pas = 1000 / 60 * 8 + (alea() - 0.5) * 50;
    if (alea() < 0.1) pas *= 2;
    if (seance.etat !== 'compte') { if (t > 20000) break; t += pas; continue; }
    if (prochain === null) prochain = t + 300 + alea() * 1500;
    if (!fige && tires === 5) { pas += 600; fige = true; }
    if (tires < 10 && t + pas > prochain) { sim.tirsAleatoires(1, { debut: Math.max(prochain, t + 1), intervalle: 0, dispersionMm: v * 0.2, centreMm: { x: v * 0.14, y: v * 0.09 } }); tires++; dernierTir = prochain; prochain += 700 + alea() * 2300; }
    if (tires >= 10 && t > dernierTir + 4000) break;
    t += pas;
  }
  bilan(m, graine, 'irrégulière', sim, seance);
}
function boucle(m, k) {
  const [x, y] = [[240, 240], [214, 262], [268, 222], [252, 250], [226, 228]][k];
  const sim = simulateurPour(m, { simu: { centre: { x, y }, graine: 200 + k } });
  sim.tirsAleatoires(10, { debut: 2500, intervalle: 2000, dispersionMm: Math.min(m.visuel_mm * 0.45, 60 * sim.o.mmParPixel) });
  const seance = new Seance(480, 480, m, OPT);
  for (let t = 0; t <= 23000; t += CADENCE_MS) seance.traiter(sim.image(t), t);
  bilan(m, k, 'boucle', sim, seance);
}
const c = (id) => CIBLES.find((q) => q.id === id);
// Les 10 séries où le détecteur de la 1.0 bêta 5 comptait des impacts en trop, puis des séries de toutes sortes.
const CONNUES = [['c50', 80], ['c50', 88], ['c50', 96], ['c50', 120], ['pistolet-vitesse-25m', 6], ['c50', 234], ['c50', 267], ['c50', 275], ['c50', 232], ['c50', 288]];
for (const [id, g] of CONNUES) reguliere(c(id), g);
for (const m of CIBLES) for (let g = 1; g <= 4; g++) reguliere(m, g);
for (let g = 5; g <= 70; g++) if (g !== 6) reguliere(c('pistolet-vitesse-25m'), g);   // la cible aux plus petits trous
for (const m of CIBLES) for (let g = 1; g <= 10; g++) irreguliere(m, g);
for (let g = 11; g <= 40; g++) irreguliere(c('pistolet-vitesse-25m'), g);
for (const m of CIBLES) for (let k = 0; k < 5; k++) boucle(m, k);
const q = (t, p) => { const s = t.map((f) => f.part).sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(p * s.length))]; };
const limite = PARAMS_DEFAUT.traitPartMax;
console.log(`Vrais tirs confirmés : ${vrais.length}. Part moyenne de pixels de trait : médiane ${q(vrais, 0.5)}, 90 % sous ${q(vrais, 0.9)}, 99 % sous ${q(vrais, 0.99)}, maximum ${q(vrais, 1)}.`);
console.log('Les 6 plus fortes parts parmi les vrais tirs (cible, tirage, cadence, aire, part) : ' + JSON.stringify([...vrais].sort((a, b) => b.part - a.part).slice(0, 6).map((f) => [f.cible, f.graine, f.mode, f.aire, f.part])));
console.log(`Impacts en trop : ${faux.length}. Parts, de la plus faible à la plus forte : ` + faux.map((f) => f.part).sort((a, b) => a - b).join(' ; ') + '.');
console.log(`Limite retenue : ${limite}. Vrais tirs au-dessus : ${vrais.filter((f) => f.part > limite).length}. Impacts en trop au-dessous : ${faux.filter((f) => f.part <= limite).length}.`);
const parts = (t) => t.map((f) => f.part).sort((a, b) => a - b);
const max = (t) => (t.length ? parts(t)[t.length - 1] : 'aucun'), min = (t) => (t.length ? parts(t)[0] : 'aucun');
const noms = (oui) => [...largeurs].filter(([, l]) => (l === null || l >= PARAMS_DEFAUT.traitTrouMinPx) === oui).map(([id, l]) => `${id} (annoncé ${l === null ? '?' : l.toFixed(1)}, trou simulé ${reelles.get(id).toFixed(1)})`).join(', ') || 'aucune';
const avec = (t, oui) => t.filter((f) => f.regle === oui);
console.log(`Largeur d'un trou en points d'image : celle qui est annoncée au comptage (ici le calibre par défaut, 5,6 mm) et celle du trou que le simulateur dessine. Seuil de la règle : ${PARAMS_DEFAUT.traitTrouMinPx}.`);
console.log(`- la règle joue sur : ${noms(true)}. Vrais tirs : ${avec(vrais, true).length}, part la plus forte ${max(avec(vrais, true))}. Impacts en trop : ${avec(faux, true).length}, part la plus faible ${min(avec(faux, true))}. Vrais tirs au-dessus de la limite : ${avec(vrais, true).filter((f) => f.part > limite).length}. Impacts en trop au-dessous : ${avec(faux, true).filter((f) => f.part <= limite).length}.`);
console.log(`- la règle ne joue pas sur : ${noms(false)}. Vrais tirs : ${avec(vrais, false).length}, part la plus forte ${max(avec(vrais, false))}. Impacts en trop, qui restent comptés : ${avec(faux, false).length}${avec(faux, false).length ? `, parts ${parts(avec(faux, false)).join(' ; ')}` : ''}.`);
console.log('Tirs manqués par le détecteur, règle coupée (défaut antérieur à cette règle) : ' + (manques.map((f) => `${f.cible} tirage ${f.graine}, cadence ${f.mode} : ${f.n}`).join(' ; ') || 'aucun') + '.');
