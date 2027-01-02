import { test } from 'node:test';
import assert from 'node:assert/strict';
import { trouver, trouverVisuel, ajusterCercle, diametreCible, geometrie } from '../../app/js/vision/cibleur.js';
import { simulateurPour } from '../../app/js/vision/scene.js';
import { CIBLES_V1, cible, ecraser, pente, ombre, flou } from './outils.mjs';

const C = 480;

test('cercle ajusté : retrouve exactement un cercle connu', () => {
  const pts = Array.from({ length: 40 }, (_, i) => ({ x: 210.4 + 77.7 * Math.cos(i * 0.157), y: 190.2 + 77.7 * Math.sin(i * 0.157) }));
  const c = ajusterCercle(pts);
  assert.ok(Math.abs(c.x - 210.4) < 1e-6 && Math.abs(c.y - 190.2) < 1e-6 && Math.abs(c.rayon - 77.7) < 1e-6);
  assert.equal(ajusterCercle(pts.slice(0, 2)), null);
});

test('catalogue : 7 cibles à zones en V1, toutes avec un visuel', () => {
  assert.equal(CIBLES_V1.length, 7);
  for (const m of CIBLES_V1) assert.ok(m.visuel_mm > 0 && m.zones.length >= 6, m.id);
});

for (const m of CIBLES_V1) {
  test(`repérage : ${m.id}, cible décentrée, centre à moins de 1 px et échelle à moins de 1,5 %`, () => {
    const s = simulateurPour(m, { simu: { centre: { x: 254, y: 228 }, graine: 3 } });
    const r = trouver(s.image(0), C, C, m);
    assert.ok(r.trouve, `non trouvée : ${r.raison}`);
    assert.ok(Math.hypot(r.x - 254, r.y - 228) < 1, `centre à ${Math.hypot(r.x - 254, r.y - 228).toFixed(2)} px`);
    assert.ok(Math.abs(r.mmParPixel / s.o.mmParPixel - 1) < 0.015, `échelle ${r.mmParPixel} au lieu de ${s.o.mmParPixel}`);
    assert.ok(Math.abs(r.rayonCible * r.mmParPixel - diametreCible(m) / 2) < 1e-6);
  });
}

test('repérage : plusieurs tailles et positions de la C50', () => {
  const m = cible('c50');
  for (const mm of [0.7, 1.0, 1.4, 2.0, 3.0]) for (const [x, y] of [[240, 240], [200, 270], [290, 215]]) {
    const s = simulateurPour(m, { mmParPixel: mm, simu: { centre: { x, y }, graine: 11 } });
    const r = trouver(s.image(0), C, C, m);
    assert.ok(r.trouve, `échelle ${mm}, centre ${x},${y} : ${r.raison}`);
    assert.ok(Math.hypot(r.x - x, r.y - y) < 1.2, `échelle ${mm} : centre à ${Math.hypot(r.x - x, r.y - y).toFixed(2)} px`);
    assert.ok(Math.abs(r.mmParPixel / mm - 1) < 0.02, `échelle ${mm} : trouvée ${r.mmParPixel.toFixed(3)}`);
  }
});

test('repérage : 12 impacts déjà dans la cible, dont sur le bord du noir', () => {
  const m = cible('c50');
  const s = simulateurPour(m, { simu: { centre: { x: 246, y: 236 }, graine: 5 } });
  const rNoir = 100 / s.o.mmParPixel;
  for (let i = 0; i < 4; i++) s.ajouterTir(0, 246 + rNoir * Math.cos(i * 1.7), 236 + rNoir * Math.sin(i * 1.7));
  s.tirsAleatoires(8, { debut: 0, intervalle: 0, dispersionMm: 60 });
  const r = trouver(s.image(1000), C, C, m);   // une seconde après les tirs : la secousse du départ est retombée
  assert.ok(r.trouve, r.raison);
  assert.ok(Math.hypot(r.x - 246, r.y - 236) < 1.5 && Math.abs(r.mmParPixel / s.o.mmParPixel - 1) < 0.02);
});

test('repérage : fond sombre derrière le carton, éclairage en pente, ombre, flou, bruit fort', () => {
  const m = cible('c50');
  const base = () => simulateurPour(m, { mmParPixel: 1.5, simu: { centre: { x: 236, y: 250 }, graine: 9, fondNiveau: 60 } });
  const cas = {
    'fond sombre': (s) => s.image(0),
    'éclairage en pente': (s) => pente(s.image(0), C, C, 0.55),
    'ombre portée': (s) => ombre(s.image(0), C, C, 0.3),
    'flou': (s) => flou(s.image(0), C, C, 2),
    'bruit fort': () => simulateurPour(m, { mmParPixel: 1.5, simu: { centre: { x: 236, y: 250 }, graine: 9, bruit: 10 } }).image(0),
  };
  for (const [nom, f] of Object.entries(cas)) {
    const r = trouver(f(base()), C, C, m);
    assert.ok(r.trouve, `${nom} : ${r.raison}`);
    assert.ok(Math.hypot(r.x - 236, r.y - 250) < 1.5, `${nom} : centre à ${Math.hypot(r.x - 236, r.y - 250).toFixed(2)} px`);
    assert.ok(Math.abs(r.mmParPixel / 1.5 - 1) < 0.025, `${nom} : échelle ${r.mmParPixel.toFixed(3)}`);
  }
});

test('refus : image unie, bruit seul, cible qui sort du cadre, cible trop petite, cible vue de travers', () => {
  const m = cible('c50');
  assert.equal(trouver(new Uint8ClampedArray(C * C).fill(200), C, C, m).raison, 'contraste');
  let a = 7;
  const bruit = Uint8ClampedArray.from({ length: C * C }, () => { a = (a * 1103515245 + 12345) & 0x7fffffff; return 60 + (a % 140); });
  assert.equal(trouver(bruit, C, C, m).trouve, false);
  const coupee = simulateurPour(m, { simu: { centre: { x: 40, y: 240 } } }).image(0);
  assert.deepEqual([trouver(coupee, C, C, m).trouve, trouver(coupee, C, C, m).raison], [false, 'coupee']);
  const petite = simulateurPour(m, { mmParPixel: 8 }).image(0);
  // Cible minuscule devant un fond sombre : on ne peut pas la distinguer d'un gros plan troué, la raison est « taille ».
  assert.deepEqual([trouver(petite, C, C, m).trouve, trouver(petite, C, C, m).raison], [false, 'taille']);
  const travers = ecraser(simulateurPour(m, {}).image(0), C, C, 0.8);
  assert.deepEqual([trouver(travers, C, C, m).trouve, trouver(travers, C, C, m).raison], [false, 'de-travers']);
  const leger = trouver(ecraser(simulateurPour(m, {}).image(0), C, C, 0.97), C, C, m);
  assert.ok(leger.trouve, `un léger biais (3 %) doit rester accepté : ${leger.raison}`);
});

test('refus : cible sans visuel connu (C200) ; géométrie à la main', () => {
  assert.equal(trouver(new Uint8ClampedArray(C * C), C, C, cible('c200')).raison, 'sans-visuel');
  const g = geometrie({ x: 100, y: 120, rayon: 50 }, cible('c50'));
  assert.deepEqual([g.mmParPixel, g.rayonCible], [2, 125]);
  assert.equal(trouverVisuel(new Uint8ClampedArray(C * C).fill(10), C, C).trouve, false);
});
