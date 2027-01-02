import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Seance, zoneRapprochee, CADENCE_MS } from '../../app/js/vision/seance.js';
import { simulateurPour } from '../../app/js/vision/scene.js';
import { bilanSerie } from '../../app/js/vision/mesures.js';
import { CIBLES_V1, cible } from './outils.mjs';

const C = 480, PAS = CADENCE_MS;   // 8 images par seconde, la cadence de l'appli

// Joue une scène image par image. Rend le journal des états et la séance.
function jouer(sim, modele, dureeMs, { avant = null, options = {} } = {}) {
  const seance = new Seance(C, C, modele, options);
  const journal = [];
  for (let t = 0; t <= dureeMs; t += PAS) {
    if (avant) avant(seance, t);
    const r = seance.traiter(sim.image(t), t);
    if (!journal.length || journal[journal.length - 1].etat !== r.etat) journal.push({ etat: r.etat, t });
  }
  return { seance, journal };
}

function ecartsMm(seance, sim) {
  // Vérité du simulateur, en millimètres autour du centre de la cible.
  const vrais = sim.verite.map((v) => ({ x: (v.x - sim.cx) * sim.o.mmParPixel, y: (v.y - sim.cy) * sim.o.mmParPixel }));
  return seance.impacts.map((m) => Math.min(...vrais.map((v) => Math.hypot(m.xMm - v.x, m.yMm - v.y))));
}

for (const m of CIBLES_V1) {
  test(`boucle complète sans réglage : ${m.id}, 5 tirs comptés et placés`, () => {
    const sim = simulateurPour(m, { simu: { centre: { x: 252, y: 232 }, graine: 21 } });
    const disp = Math.min(m.visuel_mm * 0.45, 60 * sim.o.mmParPixel);
    sim.tirsAleatoires(5, { debut: 2500, intervalle: 2500, dispersionMm: disp });
    const { seance, journal } = jouer(sim, m, 15500);
    assert.deepEqual(journal.map((j) => j.etat), ['cherche', 'reference', 'compte']);
    assert.ok(journal[2].t < 2000, `comptage prêt en ${journal[2].t} ms`);
    assert.equal(seance.impacts.length, 5);
    assert.equal(seance.horsCible, 0);
    const tol = Math.max(1.5 * sim.o.mmParPixel, 0.02 * disp);
    const e = ecartsMm(seance, sim);
    assert.ok(Math.max(...e) < tol + 0.01 * m.visuel_mm, `écart maximal ${Math.max(...e).toFixed(2)} mm`);
  });
}

test('mesures de bout en bout : groupement décalé retrouvé à 2 mm près sur la C50', () => {
  const m = cible('c50');
  const sim = simulateurPour(m, { simu: { centre: { x: 236, y: 246 }, graine: 4 } });
  sim.tirsAleatoires(8, { debut: 2500, intervalle: 2000, dispersionMm: 22, centreMm: { x: 30, y: 18 } });
  const { seance } = jouer(sim, m, 19000);
  assert.equal(seance.impacts.length, 8);
  const b = bilanSerie(seance.impacts.map((i) => ({ x: i.xMm, y: i.yMm })), { mmParPixel: 1, centreCible: { x: 0, y: 0 }, clic: { valeur: 0.25, unite: 'moa' }, distanceM: 25 });
  const vrais = sim.verite.map((v) => ({ x: (v.x - sim.cx) * sim.o.mmParPixel, y: (v.y - sim.cy) * sim.o.mmParPixel }));
  const v = bilanSerie(vrais, { mmParPixel: 1, centreCible: { x: 0, y: 0 } });
  assert.ok(Math.abs(b.droite - v.droite) < 2 && Math.abs(b.haut - v.haut) < 2, `écart ${b.droite.toFixed(1)} / ${b.haut.toFixed(1)} contre ${v.droite.toFixed(1)} / ${v.haut.toFixed(1)}`);
  assert.ok(Math.abs(b.dispersionMax - v.dispersionMax) < 2, `groupement ${b.dispersionMax.toFixed(1)} contre ${v.dispersionMax.toFixed(1)}`);
  assert.equal(b.correction.horizontal.sens, 'gauche');
  assert.equal(b.correction.vertical.sens, 'bas');
});

test('un impact hors de la cible n\'est pas compté', () => {
  const m = cible('c50');
  const sim = simulateurPour(m, { mmParPixel: 1.5, simu: { centre: { x: 240, y: 240 }, graine: 8, cartonMm: null } });
  sim.ajouterTir(2500, 250, 230).ajouterTir(5000, 425, 425);   // le second est à 392 mm du centre : hors des 250 mm
  const { seance } = jouer(sim, m, 8000);
  assert.equal(seance.impacts.length, 1);
  assert.equal(seance.horsCible, 1);
});

test('annuler le dernier impact, puis continuer', () => {
  const m = cible('c50');
  const sim = simulateurPour(m, { simu: { graine: 2 } });
  sim.ajouterTir(2500, 230, 250).ajouterTir(5000, 260, 225).ajouterTir(9000, 215, 220);
  const { seance } = jouer(sim, m, 12000, { avant: (s, t) => { if (t === PAS * 53) s.annulerDernier(); } });   // à 6,6 s : après le 2e tir
  assert.equal(seance.impacts.length, 2);
  assert.deepEqual(seance.impacts.map((i) => i.n), [1, 2]);
  assert.equal(new Seance(C, C, m).annulerDernier(), null);
});

test('recadrer en cours de série : les impacts déjà comptés sont gardés, pas recomptés', () => {
  const m = cible('c50');
  const sim = simulateurPour(m, { simu: { graine: 6 } });
  sim.ajouterTir(2500, 230, 250).ajouterTir(5000, 262, 228).ajouterTir(10000, 248, 262);
  const { seance, journal } = jouer(sim, m, 13000, { avant: (s, t) => { if (t === PAS * 56) s.recadrer(t); } });   // à 7 s
  assert.deepEqual(journal.map((j) => j.etat), ['cherche', 'reference', 'compte', 'cherche', 'reference', 'compte']);
  assert.equal(seance.impacts.length, 3);
  assert.ok(Math.max(...ecartsMm(seance, sim)) < 2, `écart maximal ${Math.max(...ecartsMm(seance, sim)).toFixed(2)} mm`);
  assert.equal(seance.positions().length, 3);
});

test('cible introuvable : l\'aide est proposée après 6 secondes, pas avant', () => {
  const m = cible('c50');
  const vide = new Uint8ClampedArray(C * C).fill(190);
  const seance = new Seance(C, C, m);
  let premiere = null;
  for (let t = 0; t <= 8000; t += PAS) { const r = seance.traiter(vide, t); if (r.aide && premiere === null) premiere = t; assert.equal(r.etat, 'cherche'); }
  assert.ok(premiere >= 6000 && premiere < 6200, `aide proposée à ${premiere} ms`);
  assert.equal(seance.raison, 'contraste');
});

test('placement à la main : centre puis bord du rond noir, et le comptage part', () => {
  const m = cible('c50');
  const sim = simulateurPour(m, { simu: { centre: { x: 250, y: 236 }, graine: 12 } });
  sim.ajouterTir(2500, 262, 240);
  const seance = new Seance(C, C, m);
  const rNoir = 100 / sim.o.mmParPixel;
  assert.throws(() => seance.placerALaMain({ x: 250, y: 236 }, { x: 252, y: 236 }), /bord du rond noir/);
  seance.placerALaMain({ x: 250, y: 236 }, { x: 250 + rNoir, y: 236 });
  for (let t = 0; t <= 5000; t += PAS) seance.traiter(sim.image(t), t);
  assert.equal(seance.etat, 'compte');
  assert.ok(seance.manuel);
  assert.equal(seance.impacts.length, 1);
  assert.ok(Math.hypot(seance.impacts[0].xMm - 12 * sim.o.mmParPixel, seance.impacts[0].yMm - 4 * sim.o.mmParPixel) < 1.5);
});

test('image qui saute d\'une image à l\'autre : la cible n\'est pas verrouillée', () => {
  const m = cible('c50');
  // Deux scènes décalées de 8 px, présentées en alternance : la cible est vue, mais jamais au même endroit.
  const a = simulateurPour(m, { simu: { centre: { x: 236, y: 240 }, graine: 3 } });
  const b = simulateurPour(m, { simu: { centre: { x: 244, y: 240 }, graine: 3 } });
  const seance = new Seance(C, C, m);
  let i = 0;
  for (let t = 0; t <= 3000; t += PAS) seance.traiter((i++ % 2 ? a : b).image(t), t);
  assert.equal(seance.etat, 'cherche');
  assert.equal(seance.raison, 'bouge');
  // Un balancement lent, lui, est toléré : le détecteur recale chaque image sur l'image de départ.
  const lent = jouer(simulateurPour(m, { simu: { tremblement: 9, graine: 3 } }), m, 8000);
  assert.equal(lent.seance.etat, 'compte');
});

test('avertissement : cible trop petite à l\'image pour le calibre', () => {
  const m = cible('c50');
  const { seance } = jouer(simulateurPour(m, { mmParPixel: 2.2 }), m, 2500);
  assert.equal(seance.etat, 'compte');
  assert.equal(seance.tropPetit, true);                                   // 5,6 mm à 2,2 mm par px : 2,5 px
  assert.equal(jouer(simulateurPour(m, {}), m, 2500).seance.tropPetit, false);
});

test('zone rapprochée : calculée quand la cible est petite, absente sinon', () => {
  // Vidéo 1920 x 1080, vue d'ensemble = carré central de 1080 px, analysé en 480 px.
  const vue = { x: 420, y: 0, c: 1080 };
  const petite = { x: 300, y: 200, rayon: 30, rayonCible: 75, mmParPixel: 3.33 };
  const z = zoneRapprochee(petite, vue, C, 1920, 1080);
  // Diamètre 150 px analysés x 1,12 x (1080 / 480) = 378 px de vidéo, centré sur (420 + 675, 450).
  assert.deepEqual(z, { x: 906, y: 261, c: 378 });
  assert.equal(zoneRapprochee({ x: 240, y: 240, rayon: 80, rayonCible: 200, mmParPixel: 1.25 }, vue, C, 1920, 1080), null);
  // Cible près du bord : la zone reste dans la vidéo.
  const coin = zoneRapprochee({ x: 470, y: 10, rayon: 20, rayonCible: 50, mmParPixel: 5 }, vue, C, 1920, 1080);
  assert.ok(coin.x >= 0 && coin.y === 0 && coin.x + coin.c <= 1920 && coin.y + coin.c <= 1080);
  // Déjà rapproché : pas de second rapprochement pour un gain négligeable.
  // Cible dont le rond noir fait toute la largeur (pistolet vitesse) : la zone utile est presque toute la vue, on ne change rien.
  assert.equal(zoneRapprochee({ x: 240, y: 240, rayon: 144, rayonCible: 144, mmParPixel: 1.74 }, vue, C, 1920, 1080), null);
});
