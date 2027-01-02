import { test } from 'node:test';
import assert from 'node:assert/strict';
import { bilanComplet, ecrireMm, phraseEcart, consignes } from '../../app/js/vision/bilan.js';
import { cible } from './outils.mjs';

const c50 = cible('c50');
const arme = { clicValeur: 0.25, clicUnite: 'moa', distanceM: 25, calibreMm: 5.6 };   // 1 clic = 1,818 mm à 25 m

test('bilan : groupement à droite et en haut, réglage vers la gauche et le bas', () => {
  // y vers le bas : -10 veut dire 10 mm au-dessus du centre.
  const b = bilanComplet([{ xMm: 10, yMm: -10 }, { xMm: 30, yMm: -10 }, { xMm: 20, yMm: -25 }], c50, arme);
  assert.equal(b.n, 3);
  assert.ok(Math.abs(b.droiteMm - 20) < 1e-9 && Math.abs(b.hautMm - 15) < 1e-9);
  assert.equal(b.groupementMm, 20);
  assert.deepEqual(consignes(b.correction), [{ axe: 'Dérive', clics: 11, sens: 'gauche' }, { axe: 'Hausse', clics: 8, sens: 'bas' }]);   // 20 / 1,818 = 11 ; 15 / 1,818 = 8,25
  // 14,1 mm du centre : bord à 11,3 mm, 10 et mouche ; 31,6 mm et 32,0 mm : bords à 28,8 et 29,2 mm, au-delà des 25 mm du 10, donc 9.
  assert.deepEqual([b.score.total, b.score.max, b.score.mouches], [28, 30, 1]);
});

test('bilan : sans arme, pas de réglage ; un seul impact, pas de groupement ; aucun impact', () => {
  const sans = bilanComplet([{ xMm: 0, yMm: 60 }, { xMm: 0, yMm: 40 }], c50, null);
  assert.equal(sans.correction, null);
  assert.equal(consignes(sans.correction), null);
  assert.equal(sans.score.calibreConnu, false);
  assert.deepEqual([sans.hautMm, sans.groupementMm, sans.score.total], [-50, 20, 17]);   // 60 mm : 8 ; 40 mm : 9
  const un = bilanComplet([{ xMm: 3, yMm: 4 }], c50, arme);
  assert.deepEqual([un.groupementMm, un.ecartMm], [null, 5]);
  const zero = bilanComplet([], c50, arme);
  assert.deepEqual([zero.n, zero.groupementMm, zero.droiteMm, zero.score.total], [0, null, null, 0]);
});

test('bilan : groupement centré, rien à toucher', () => {
  const b = bilanComplet([{ xMm: -0.4, yMm: 0.3 }, { xMm: 0.4, yMm: -0.3 }], c50, arme);
  assert.deepEqual(consignes(b.correction), []);
  assert.equal(phraseEcart(b.droiteMm, b.hautMm), 'au centre');
});

test('écriture : millimètres et écart', () => {
  assert.equal(ecrireMm(4.46), '4,5');
  assert.equal(ecrireMm(12.4), '12');
  assert.equal(ecrireMm(9.96), '10');
  assert.equal(phraseEcart(12.2, 8), '12 mm à droite et 8,0 mm en haut');
  assert.equal(phraseEcart(-3.2, 0.1), '3,2 mm à gauche');
  assert.equal(phraseEcart(0, -40), '40 mm en bas');
});
