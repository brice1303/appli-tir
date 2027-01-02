// Contre-essai 1.0 bêta 6 : outils du testeur pour rejouer la boucle de l'appli (Seance + simulateur) dans Node.
// Écrit par le testeur indépendant. Ne modifie rien sous app/. Résultats de SIMULATION, pas de terrain.
import { readFileSync } from 'node:fs';
import { Seance } from '../../app/js/vision/seance.js';
import { simulateurPour } from '../../app/js/vision/scene.js';
import { generateur } from '../../app/js/vision/simulateur.js';

export const CIBLES = JSON.parse(readFileSync(new URL('../../app/donnees/cibles.json', import.meta.url), 'utf8')).cibles
  .filter((c) => c.version === 'V1' && c.famille === 'zones');
export const cible = (id) => CIBLES.find((c) => c.id === id);
// Détecteur de la bêta 5 : la règle des taches posées sur un trait est coupée.
export const B5 = Object.freeze({ detecteur: { traitPartMax: Infinity } });
export const COTE = 480;
export const CADENCE_NAV = 1000 / 60 * 8;   // 133,3 ms : une image analysée tous les 8 rafraîchissements à 60 Hz
export { generateur };

// Joue une série. plan(sim, alea) rend la liste des tirs [{ dt, x, y }] : dt = délai en ms depuis le tir précédent
// (depuis le début du comptage pour le premier), x et y en px de l'image.
// chaque(seance, sim, t, ctx) est appelé après chaque image traitée en comptage (ctx.tires = nombre de tirs partis).
// transformer(gris, t) permet de modifier l'image avant analyse (cible déplacée, éclairage).
export function jouer(modele, graine, { plan, cadenceMs = CADENCE_NAV, options = {}, simu = {}, scene = {}, finMs = 4000, chaque = null, transformer = null, pasDe = null, maxMs = 600000 } = {}) {
  const sim = simulateurPour(modele, { cote: COTE, ...scene, simu: { centre: { x: 252, y: 232 }, graine, ...simu } });
  const seance = new Seance(COTE, COTE, modele, options);
  const alea = generateur(graine * 104729 + 7);
  const tirs = plan ? plan(sim, alea) : [];
  let t = alea() * cadenceMs, i = 0, prochain = null, dernierTir = -Infinity, tCompte = null, images = 0;
  const ctx = { tires: 0, fin: false, tCompte: null, journal: [] };
  let etaitCompte = false;
  for (;;) {
    let gris = sim.image(t);
    if (transformer) gris = transformer(gris, t, ctx) || gris;
    const r = seance.traiter(gris, t); images++;
    const pas = pasDe ? pasDe(alea, cadenceMs) : cadenceMs;
    if (seance.etat !== 'compte') {
      etaitCompte = false;
      if (t > (tCompte === null ? 20000 : maxMs)) break;
      t += pas; continue;
    }
    // Retour au comptage après un recadrage : le tireur attend un peu avant de tirer de nouveau.
    if (!etaitCompte && tCompte !== null && prochain !== null) prochain = Math.max(prochain, t + 600);
    etaitCompte = true;
    if (tCompte === null) { tCompte = t; ctx.tCompte = t; prochain = t + (tirs.length ? tirs[0].dt : 0); }
    if (r && r.nouveaux && r.nouveaux.length) ctx.journal.push({ t: Math.round(t), n: r.nouveaux.length });
    while (i < tirs.length && t + pas > prochain) {
      const q = tirs[i];
      sim.ajouterTir(Math.max(prochain, t + 1), q.x, q.y);
      dernierTir = prochain; i++; ctx.tires = i;
      if (i < tirs.length) prochain = Math.max(prochain, t + 1) + tirs[i].dt;
    }
    if (chaque) chaque(seance, sim, t, ctx);
    if ((i >= tirs.length && t > Math.max(dernierTir, tCompte) + finMs && !ctx.attendre) || t > maxMs) break;
    t += pas;
  }
  return { seance, sim, lance: tCompte !== null, images, ctx, ...rapprocher(seance, sim) };
}

// Rapprochement avec la vérité : chaque tir vrai est rattaché à l'impact compté le plus proche encore libre.
export function rapprocher(seance, sim, verite = null) {
  const mm = sim.o.mmParPixel, tol = Math.max(3 * mm, sim.o.calibreMm * 0.4);
  const libres = seance.impacts.map((m) => ({ x: m.xMm, y: m.yMm, t: m.t }));
  const vrais = (verite || sim.verite).map((q) => ({ x: (q.x - sim.cx) * mm, y: (q.y - sim.cy) * mm, t: q.t, px: { x: q.x, y: q.y } }));
  const manques = [];
  let trouves = 0;
  for (const q of vrais) {
    let i = -1, dmin = tol;
    libres.forEach((m, j) => { const d = Math.hypot(m.x - q.x, m.y - q.y); if (d <= dmin) { dmin = d; i = j; } });
    if (i >= 0) { trouves++; libres.splice(i, 1); } else manques.push(q);
  }
  return { reels: vrais.length, comptes: seance.impacts.length, trouves, manques, faux: libres, mmParPixel: mm,
    surTrait: seance.detecteur.surTraitEcartees, residus: seance.detecteur.residusEcartes, horsCible: seance.horsCible };
}

// Rayons (px) des traits de zone d'une cible à l'échelle du tir simulé de l'appli.
export function traitsPx(modele, sim) {
  return modele.zones.map((z) => z.diametre_mm / 2 / sim.o.mmParPixel);
}

// Un point est-il dans la zone analysée (hors marge du détecteur) et sur la cible ?
export function dansZoneUtile(sim, x, y, marge = 34) {
  return x >= marge && y >= marge && x < sim.w - marge && y < sim.h - marge;
}

export function ligne(...c) { return c.join(' | '); }
