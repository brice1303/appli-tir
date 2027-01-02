// Dessin d'une cible : le tracé du résultat (impacts numérotés) et la vignette d'une série dans une liste (points sans numéro).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dessinCible } from '../../app/js/dessin-cible.js';

const CIBLES = JSON.parse(readFileSync(new URL('../../app/donnees/cibles.json', import.meta.url), 'utf8')).cibles;
const C50 = CIBLES.find((c) => c.id === 'c50');
const IMPACTS = [{ n: 1, xMm: 10, yMm: -5 }, { n: 2, xMm: -20, yMm: 15 }, { n: 3, xMm: 0, yMm: 0 }];
const points = (svg) => [...svg.matchAll(/<circle cx="([-\d.]+)" cy="([-\d.]+)" r="([-\d.]+)" fill="var\(--c-impact\)"/g)].map((m) => m.slice(1).map(Number));
const vue = (svg) => svg.match(/viewBox="([-\d. ]+)"/)[1].split(' ').map(Number);

test('cible neuve : aucun impact, aucun numéro', () => {
  const svg = dessinCible(C50);
  assert.equal(points(svg).length, 0);
  assert.ok(!svg.includes('<text'));
});

test('tracé du résultat : chaque impact à sa place, avec son numéro, et la flèche du réglage', () => {
  const svg = dessinCible(C50, { impacts: IMPACTS, groupe: { xMm: 30, yMm: 20 } });
  assert.deepEqual(points(svg).map((p) => p.slice(0, 2)), IMPACTS.map((m) => [m.xMm, m.yMm]));
  assert.equal((svg.match(/<text/g) || []).length, 3);
  assert.ok(svg.includes('stroke-dasharray'), 'la flèche du réglage manque');
});

test('vignette d\'une série : mêmes places, mêmes cadrage que le tracé, sans numéro ni flèche, points assez gros pour 48 px', () => {
  const trace = dessinCible(C50, { impacts: IMPACTS, groupe: { xMm: 30, yMm: 20 } });
  const svg = dessinCible(C50, { impacts: IMPACTS, groupe: { xMm: 30, yMm: 20 }, vignette: true });
  assert.deepEqual(points(svg).map((p) => p.slice(0, 2)), IMPACTS.map((m) => [m.xMm, m.yMm]));
  assert.ok(!svg.includes('<text'), 'une vignette ne porte pas de numéro');
  assert.ok(!svg.includes('stroke-dasharray'), 'une vignette ne porte pas la flèche du réglage');
  assert.deepEqual(vue(svg), vue(trace), 'la vignette doit cadrer comme le tracé du résultat');
  // Diamètre du point à l'écran, pour une vignette de 48 px de côté : entre 4 et 8 px.
  const large = vue(svg)[2], diametre = 2 * points(svg)[0][2] * 48 / large;
  assert.ok(diametre >= 4 && diametre <= 8, `point de ${diametre.toFixed(1)} px`);
});

test('vignette : un impact loin du centre élargit la vue jusqu\'à lui ; une place illisible est écartée sans casser le dessin', () => {
  const loin = dessinCible(C50, { impacts: [{ n: 1, xMm: 150, yMm: -120 }], vignette: true });
  const [x0, y0, cote] = vue(loin);
  assert.ok(150 > x0 && 150 < x0 + cote && -120 > y0 && -120 < y0 + cote, `impact hors de la vue ${vue(loin)}`);
  const abime = dessinCible(C50, { impacts: [{ n: 1, xMm: NaN, yMm: 3 }, { n: 2, xMm: 5, yMm: null }, { n: 3, xMm: 7, yMm: 8 }], vignette: true });
  assert.deepEqual(points(abime).map((p) => p.slice(0, 2)), [[7, 8]]);
  assert.ok(!/NaN|undefined|Infinity/.test(abime), 'dessin abîmé par une place illisible');
  const tousAbimes = dessinCible(C50, { impacts: [{ n: 1, xMm: NaN, yMm: NaN }], vignette: true });
  assert.ok(!/NaN|undefined|Infinity/.test(tousAbimes) && points(tousAbimes).length === 0);
});

test('cible à plaques (gongs) : la vignette reste celle des plaques, avec ou sans impacts', () => {
  const plaques = CIBLES.find((c) => c.famille === 'plaques');
  if (!plaques) return;
  assert.equal(dessinCible(plaques, { impacts: IMPACTS, vignette: true }), dessinCible(plaques));
});
