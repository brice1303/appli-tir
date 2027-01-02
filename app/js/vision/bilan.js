// Bilan complet d'une série à partir des impacts en millimètres. JavaScript pur.
import { bilanSerie, ecrireNombre } from './mesures.js';
import { scoreSerie } from './score.js';

// impacts : [{ xMm, yMm }] autour du centre de la cible, y vers le bas.
// arme : { clicValeur, clicUnite ('moa' ou 'mrad'), distanceM, calibreMm } ou null.
export function bilanComplet(impacts, modele, arme = null) {
  const points = impacts.map((m) => ({ x: m.xMm, y: m.yMm }));
  const clic = arme && arme.clicValeur > 0 ? { valeur: arme.clicValeur, unite: arme.clicUnite || 'moa' } : null;
  const b = bilanSerie(points, { mmParPixel: 1, centreCible: { x: 0, y: 0 }, clic, distanceM: arme ? arme.distanceM : null });
  const score = scoreSerie(impacts, modele, arme && arme.calibreMm > 0 ? arme.calibreMm : 0);
  return {
    n: impacts.length,
    groupementMm: impacts.length >= 2 ? b.dispersionMax : null,
    droiteMm: impacts.length ? b.droite : null,
    hautMm: impacts.length ? b.haut : null,
    ecartMm: impacts.length ? b.ecart : null,
    correction: b.correction || null,
    score,
  };
}

// « 12 mm » ou « 4,5 mm » : un chiffre après la virgule seulement sous 10 mm.
export function ecrireMm(v) {
  return ecrireNombre(v, Math.abs(v) < 9.95 ? 1 : 0);
}

// « 12 mm à droite et 8 mm en haut », « au centre ».
export function phraseEcart(droiteMm, hautMm) {
  const morceaux = [];
  if (Math.abs(droiteMm) >= 0.5) morceaux.push(`${ecrireMm(Math.abs(droiteMm))} mm à ${droiteMm > 0 ? 'droite' : 'gauche'}`);
  if (Math.abs(hautMm) >= 0.5) morceaux.push(`${ecrireMm(Math.abs(hautMm))} mm en ${hautMm > 0 ? 'haut' : 'bas'}`);
  return morceaux.length ? morceaux.join(' et ') : 'au centre';
}

// Consignes de réglage : [{ axe: 'Dérive' | 'Hausse', clics, sens }] ; liste vide si rien à toucher.
export function consignes(correction) {
  if (!correction) return null;
  const liste = [];
  if (correction.horizontal.clics > 0) liste.push({ axe: 'Dérive', clics: correction.horizontal.clics, sens: correction.horizontal.sens });
  if (correction.vertical.clics > 0) liste.push({ axe: 'Hausse', clics: correction.vertical.clics, sens: correction.vertical.sens });
  return liste;
}
