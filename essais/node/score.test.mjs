import { test } from 'node:test';
import assert from 'node:assert/strict';
import { pointsImpact, scoreSerie } from '../../app/js/vision/score.js';
import { cible } from './outils.mjs';

const c50 = cible('c50');   // zones : 10 = 50 mm, 9 = 100 mm ... 1 = 500 mm ; mouche 25 mm

test('points : au centre du trou quand le calibre est inconnu', () => {
  assert.deepEqual(pointsImpact(0, c50), { points: 10, mouche: true });
  assert.deepEqual(pointsImpact(12.5, c50), { points: 10, mouche: true });
  assert.deepEqual(pointsImpact(12.6, c50), { points: 10, mouche: false });
  assert.equal(pointsImpact(25, c50).points, 10);
  assert.equal(pointsImpact(25.1, c50).points, 9);
  assert.equal(pointsImpact(249.9, c50).points, 1);
  assert.equal(pointsImpact(250.1, c50).points, 0);
});

test('points : le bord du trou qui touche une zone donne sa valeur', () => {
  // .22 LR : 5,6 mm, donc le bord est à 2,8 mm du centre.
  assert.equal(pointsImpact(27.8, c50, 5.6).points, 10);
  assert.equal(pointsImpact(27.9, c50, 5.6).points, 9);
  assert.equal(pointsImpact(252.8, c50, 5.6).points, 1);
  assert.equal(pointsImpact(252.9, c50, 5.6).points, 0);
  assert.equal(pointsImpact(15.2, c50, 5.6).mouche, true);
  assert.equal(pointsImpact(15.4, c50, 5.6).mouche, false);
});

test('série : total, maximum et mouches', () => {
  const s = scoreSerie([{ xMm: 0, yMm: 0 }, { xMm: 30, yMm: 40 }, { xMm: -120, yMm: 0 }, { xMm: 0, yMm: 400 }], c50, 5.6);
  // 0 mm -> 10 (mouche) ; 50 mm -> bord à 47,2 : 9 ; 120 mm -> bord à 117,2 : zone 6 (125 mm) ; 400 mm -> 0
  assert.deepEqual([s.total, s.max, s.mouches, s.calibreConnu], [25, 40, 1, true]);
  assert.deepEqual(s.details.map((d) => d.points), [10, 9, 6, 0]);
  assert.equal(scoreSerie([], c50).total, 0);
  assert.equal(scoreSerie([{ xMm: 0, yMm: 0 }], { zones: [] }), null);
});

test('cible pistolet vitesse : zones de 5 à 10 seulement', () => {
  const v = cible('pistolet-vitesse-25m');
  assert.equal(pointsImpact(49, v).points, 10);
  assert.equal(pointsImpact(249, v).points, 5);
  assert.equal(pointsImpact(251, v).points, 0);
});

test('carabine 10 m : la mouche compte quand le point blanc du 10 est enlevé en entier', () => {
  // Règle lue page 20 du document FFTir « Règles techniques générales ISSF » de décembre 2020. Point blanc de 0,5 mm, plomb de 4,5 mm :
  // le 10 est touché jusqu'à 2,5 mm du centre (2,25 + 0,25), le point est enlevé en entier jusqu'à 2,0 mm (2,25 − 0,25).
  const c10 = cible('carabine-10m');
  assert.deepEqual([c10.mouche_mm, c10.mouche_regle], [0.5, 'point-emporte']);
  assert.deepEqual(pointsImpact(0, c10, 4.5), { points: 10, mouche: true });
  assert.deepEqual(pointsImpact(2.0, c10, 4.5), { points: 10, mouche: true });
  assert.deepEqual(pointsImpact(2.01, c10, 4.5), { points: 10, mouche: false }, 'un 10 qui laisse un bout du point blanc n\'est pas une mouche');
  assert.deepEqual(pointsImpact(2.5, c10, 4.5), { points: 10, mouche: false });
  assert.deepEqual(pointsImpact(2.51, c10, 4.5), { points: 9, mouche: false });
  // Sans calibre, on ne peut pas savoir si le point est enlevé : pas de mouche annoncée.
  assert.deepEqual(pointsImpact(0, c10), { points: 10, mouche: false });
  // Dix plombs dans le 10, dont trois seulement enlèvent le point : trois mouches, pas dix.
  const serie = scoreSerie([0, 1, 2, 2.1, 2.2, 2.3, 2.4, 2.45, 2.5, 2.5].map((d) => ({ xMm: d, yMm: 0 })), c10, 4.5);
  assert.deepEqual([serie.total, serie.mouches], [100, 3]);
  // Les autres cibles gardent leur règle : le bord du trou touche la zone de mouche.
  for (const id of ['pistolet-10m', 'carabine-50m', 'c50']) assert.equal(cible(id).mouche_regle, undefined, id);
});
