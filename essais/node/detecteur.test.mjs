// Essais du détecteur sur cible simulée, avec vérité terrain.
// Chaque scénario est rejoué sur deux tirages aléatoires. Le banc complet (cinq tirages) est dans essais/banc.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SCENARIOS, jouer } from '../banc.mjs';
import { Detecteur, versGris } from '../../app/js/vision/detecteur.js';
import { Simulateur } from '../../app/js/vision/simulateur.js';

const scenario = (id) => SCENARIOS.find((s) => s.id === id);
const GRAINES = [1, 4];

for (const id of ['nominal', 'tremblement', 'bruit', 'petit', 'petit-noir', 'gros', 'noir', 'rapide', 'colles']) {
  const sc = scenario(id);
  test(`détection : ${sc.nom} — tous les tirs comptés, aucune fausse détection`, () => {
    for (const g of GRAINES) {
      const r = jouer(sc, g);
      assert.equal(r.detectes, r.reels, `graine ${g} : ${r.detectes} détectés sur ${r.reels}`);
      assert.equal(r.faux, 0, `graine ${g} : ${r.faux} fausse(s) détection(s)`);
    }
  });
}

for (const id of ['mouche', 'main']) {
  const sc = scenario(id);
  test(`perturbation : ${sc.nom} — aucune fausse détection, aucun tir perdu`, () => {
    for (const g of GRAINES) {
      const r = jouer(sc, g);
      assert.equal(r.faux, 0, `graine ${g} : ${r.faux} fausse(s) détection(s)`);
      assert.equal(r.detectes, r.reels, `graine ${g} : ${r.detectes} détectés sur ${r.reels}`);
    }
  });
}

test('limite connue : trous peu contrastés dans le noir — des manques, mais aucune fausse détection', () => {
  const r = jouer(scenario('noir-faible'), 1);
  assert.equal(r.faux, 0);
  assert.ok(r.manques > 0, 'cette limite doit rester documentée tant qu\'elle existe');
});

test('limite connue : second tir exactement dans le même trou — invisible, sans fausse détection', () => {
  const r = jouer(scenario('meme-trou'), 1);
  assert.equal(r.detectes, 1);
  assert.equal(r.faux, 0);
});

test('sans référence, le détecteur ne signale rien', () => {
  const d = new Detecteur(128, 128);
  const r = d.traiter(new Uint8ClampedArray(128 * 128), 0);
  assert.equal(r.etat, 'sans-reference');
  assert.equal(r.nouveaux.length, 0);
});

test('image de mauvaise taille ou trop petite : erreur claire', () => {
  assert.throws(() => new Detecteur(32, 32), /trop petite/);
  const d = new Detecteur(128, 128);
  assert.throws(() => d.definirReference(new Uint8ClampedArray(10)), /Taille d'image inattendue/);
});

test('scène immobile : aucune détection sur 60 images', () => {
  const simu = new Simulateur({ graine: 9 });
  const d = new Detecteur(simu.w, simu.h);
  d.definirReference(simu.image(0));
  for (let i = 1; i <= 60; i++) d.traiter(simu.image(i * 125), i * 125);
  assert.equal(d.impacts.length, 0);
});

test('annuler et ajouter à la main', () => {
  const d = new Detecteur(128, 128);
  const a = d.ajouterManuel(10, 20, 1);
  const b = d.ajouterManuel(30, 40, 2);
  assert.equal(d.impacts.length, 2);
  assert.equal(a.manuel, true);
  assert.equal(d.annuler(a.id), true);
  assert.equal(d.annuler(a.id), false);
  assert.equal(d.annulerDernier().id, b.id);
  assert.equal(d.annulerDernier(), null);
});

test('un impact annulé n\'est pas recompté sur les images suivantes', () => {
  const simu = new Simulateur({ graine: 2 });
  simu.ajouterTir(1500, 300, 200);
  const d = new Detecteur(simu.w, simu.h);
  d.definirReference(simu.image(0));
  let t = 0;
  for (t = 125; t <= 4000; t += 125) d.traiter(simu.image(t), t);
  assert.equal(d.impacts.length, 1);
  d.annulerDernier();
  for (; t <= 8000; t += 125) d.traiter(simu.image(t), t);
  assert.equal(d.impacts.length, 0);
});

test('conversion en niveaux de gris', () => {
  const g = versGris(new Uint8ClampedArray([255, 255, 255, 255, 0, 0, 0, 255, 255, 0, 0, 255]));
  assert.equal(g.length, 3);
  assert.equal(g[0], 255);
  assert.equal(g[1], 0);
  assert.equal(g[2], 76);
});

// --- Ajouts de la version 0.2.0 ---

function jouerSerie(graine, n, intervalle, dispersionMm, params = {}) {
  const simu = new Simulateur({ graine });
  simu.tirsAleatoires(n, { debut: 2500, intervalle, dispersionMm, centreMm: { x: 14, y: -9 } });
  const det = new Detecteur(simu.w, simu.h, params);
  let t = 0;
  det.commencerReference(simu.image(t));
  for (let i = 1; i < 8; i++) { t += 125; det.ajouterReference(simu.image(t)); }
  det.terminerReference();
  for (t += 125; t <= simu.verite.at(-1).t + 4000; t += 125) det.traiter(simu.image(t), t);
  const libres = det.impacts.slice();
  let manques = 0;
  for (const v of simu.verite) {
    let k = -1, dmin = 4.5;
    libres.forEach((m, i) => { const d = Math.hypot(m.x - v.x, m.y - v.y); if (d <= dmin) { dmin = d; k = i; } });
    if (k >= 0) libres.splice(k, 1); else manques++;
  }
  return { reels: simu.verite.length, manques, enTrop: libres.length, residus: det.residusEcartes };
}

test('tir rapide : à 2 tirs par seconde, aucun tir manqué ni compté deux fois (défaut D08)', () => {
  for (const g of [1, 2, 3, 4, 5, 6]) {
    const r = jouerSerie(g, 12, 500, 32);
    assert.deepEqual([r.manques, r.enTrop], [0, 0], `graine ${g} : ${r.manques} manqué(s), ${r.enTrop} en trop sur ${r.reels}`);
  }
});

test('tir rapide et serré : à 2 tirs par seconde dans 16 mm, aucun tir manqué', () => {
  for (const g of [1, 2, 3, 4]) {
    const r = jouerSerie(g, 12, 500, 16);
    assert.deepEqual([r.manques, r.enTrop], [0, 0], `graine ${g} : ${r.manques} manqué(s), ${r.enTrop} en trop sur ${r.reels}`);
  }
});

test('reste de bord : un trou à cheval sur un trait ne fait pas compter un tir de plus (défaut D09)', () => {
  // Ces tirages donnaient chacun un impact en trop avant la correction.
  // Deux protections depuis la 1.0 bêta 6 : une tache confirmée faite surtout de pixels d'un trait imprimé n'est pas comptée ;
  // la règle du reste de bord écarte les autres restes. Les deux sont vérifiées : la seconde en coupant la première
  // (traitPartMax infini, le détecteur d'avant).
  let residus = 0, residusSeule = 0;
  for (const [g, n, intervalle, disp] of [[8, 30, 700, 45], [9, 20, 1000, 20], [10, 20, 1000, 20], [8, 10, 3000, 45], [9, 10, 3000, 45], [3, 20, 1500, 12], [8, 20, 1500, 12]]) {
    const r = jouerSerie(g, n, intervalle, disp);
    assert.deepEqual([r.manques, r.enTrop], [0, 0], `graine ${g}, ${n} tirs toutes les ${intervalle} ms : ${r.manques} manqué(s), ${r.enTrop} en trop`);
    const seule = jouerSerie(g, n, intervalle, disp, { traitPartMax: Infinity });
    assert.deepEqual([seule.manques, seule.enTrop], [0, 0], `règle du reste de bord seule, graine ${g}, ${n} tirs toutes les ${intervalle} ms : ${seule.manques} manqué(s), ${seule.enTrop} en trop`);
    residus += r.residus; residusSeule += seule.residus;
  }
  assert.ok(residusSeule >= 5, `seule, la règle du reste de bord doit voir les restes puis les écarter, pas les ignorer : ${residusSeule}`);
  assert.ok(residus <= residusSeule, `avec le contrôle des taches sur un trait, la règle du reste de bord n'a pas à en écarter davantage : ${residus} avec, ${residusSeule} sans`);
});

test('second tir très proche : à 1,5 mm du premier sur le papier, il reste compté', () => {
  for (const [x0, y0] of [[20, 40], [-30, 55], [60, -20]]) {
    const simu = new Simulateur({ graine: 2 });
    simu.ajouterTir(2500, simu.cx + x0 / 0.5, simu.cy - y0 / 0.5);
    simu.ajouterTir(5500, simu.cx + (x0 + 1.5) / 0.5, simu.cy - y0 / 0.5);
    const det = new Detecteur(simu.w, simu.h);
    let t = 0;
    det.commencerReference(simu.image(t));
    for (let i = 1; i < 8; i++) { t += 125; det.ajouterReference(simu.image(t)); }
    det.terminerReference();
    for (t += 125; t <= 9500; t += 125) det.traiter(simu.image(t), t);
    assert.equal(det.impacts.length, 2, `en (${x0} ; ${y0}) mm : ${det.impacts.length} impact(s) compté(s) pour 2 tirs`);
  }
});

test('cible simulée : la position des tirs ne dépend pas du nombre d\'images déjà produites', () => {
  const a = new Simulateur({ graine: 3 }), b = new Simulateur({ graine: 3 });
  for (let i = 0; i < 37; i++) b.image(i * 125);
  a.tirsAleatoires(6, { debut: 1000, intervalle: 500 });
  b.tirsAleatoires(6, { debut: 1000, intervalle: 500 });
  assert.deepEqual(a.verite.map(({ x, y }) => [x, y]), b.verite.map(({ x, y }) => [x, y]));
  const c = new Simulateur({ graine: 4 });
  c.tirsAleatoires(6, { debut: 1000, intervalle: 500 });
  assert.notDeepEqual(a.verite.map(({ x, y }) => [x, y]), c.verite.map(({ x, y }) => [x, y]));
});

test('reste de bord sur de petits trous : aucun tir en trop dans le visuel noir à 1 mm par pixel (défaut D41)', () => {
  // Ce tirage donnait un impact en trop : sur un petit trou, le reste de bord pèse plus du quart de l'aire du trou.
  const r = jouer(scenario('petit-noir'), 2);
  assert.deepEqual([r.detectes, r.faux], [r.reels, 0], `${r.detectes} détectés sur ${r.reels}, ${r.faux} en trop`);
});

test('trous minuscules voisins : la règle des restes de bord ne fait perdre aucun tir', () => {
  for (const g of [2, 3]) {
    const r = jouer(scenario('minuscule'), g);
    assert.deepEqual([r.detectes, r.faux], [r.reels, 0], `graine ${g} : ${r.detectes} détectés sur ${r.reels}, ${r.faux} en trop`);
  }
});
