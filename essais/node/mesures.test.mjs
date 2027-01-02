import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  echelleDepuisPoints, centreGroupement, dispersionMax, rayonMoyen, mmParClic, bilanSerie,
  impactsEnMm, texteSerie, MM_PAR_MOA_A_100M, lireNombre, ecrireNombre, phraseCorrection, ecrireReglage, placerEtiquettes,
  ECHELLE_MIN, ECHELLE_MAX, DISTANCE_REPERES_MAX,
} from '../../app/js/vision/mesures.js';

const proche = (a, b, tol = 1e-6) => assert.ok(Math.abs(a - b) <= tol, `${a} attendu proche de ${b}`);

test('échelle : 200 px pour 100 mm donnent 0,5 mm par pixel', () => {
  proche(echelleDepuisPoints({ x: 10, y: 10 }, { x: 210, y: 10 }, 100), 0.5);
  proche(echelleDepuisPoints({ x: 0, y: 0 }, { x: 30, y: 40 }, 25), 0.5);
});

test('échelle : points confondus ou distance nulle refusés', () => {
  assert.throws(() => echelleDepuisPoints({ x: 5, y: 5 }, { x: 5, y: 5 }, 10));
  assert.throws(() => echelleDepuisPoints({ x: 0, y: 0 }, { x: 10, y: 0 }, 0));
});

test('groupement : centre, dispersion maximale, rayon moyen', () => {
  const carre = [{ x: 0, y: 0 }, { x: 10, y: 0 }, { x: 10, y: 10 }, { x: 0, y: 10 }];
  assert.deepEqual(centreGroupement(carre), { x: 5, y: 5 });
  proche(dispersionMax(carre), Math.hypot(10, 10));
  proche(rayonMoyen(carre), Math.hypot(5, 5));
  assert.equal(centreGroupement([]), null);
  assert.equal(dispersionMax([{ x: 1, y: 1 }]), 0);
});

test('clic : un quart de MOA vaut 7,27 mm à 100 m et 1,82 mm à 25 m', () => {
  proche(MM_PAR_MOA_A_100M, 100000 * Math.tan(Math.PI / 180 / 60), 1e-3);
  proche(mmParClic(0.25, 'moa', 100), 7.2722, 1e-3);
  proche(mmParClic(0.25, 'moa', 25), 1.81805, 1e-3);
});

test('clic : 0,1 MRAD vaut 10 mm à 100 m', () => {
  proche(mmParClic(0.1, 'mrad', 100), 10);
  assert.equal(mmParClic(0, 'moa', 25), null);
  assert.equal(mmParClic(0.25, 'moa', 0), null);
});

test('bilan : groupement à droite et en bas, correction vers la gauche et vers le haut', () => {
  // Centre de la cible en (100, 100). Groupement centré en (120, 110) px, à 0,5 mm/px : 10 mm à droite, 5 mm en bas.
  const impacts = [{ x: 118, y: 108 }, { x: 122, y: 108 }, { x: 122, y: 112 }, { x: 118, y: 112 }];
  const b = bilanSerie(impacts, { mmParPixel: 0.5, centreCible: { x: 100, y: 100 }, clic: { valeur: 0.25, unite: 'moa' }, distanceM: 25 });
  assert.equal(b.tirs, 4);
  assert.equal(b.unite, 'mm');
  proche(b.droite, 10);
  proche(b.haut, -5);
  proche(b.dispersionMax, Math.hypot(4, 4) * 0.5);
  assert.equal(b.correction.horizontal.sens, 'gauche');
  assert.equal(b.correction.horizontal.clics, Math.round(10 / 1.81805)); // 6 clics
  assert.equal(b.correction.vertical.sens, 'haut');
  assert.equal(b.correction.vertical.clics, Math.round(5 / 1.81805)); // 3 clics
});

test('bilan : groupement à gauche et en haut, correction vers la droite et vers le bas', () => {
  const b = bilanSerie([{ x: 80, y: 90 }, { x: 80, y: 90 }], { mmParPixel: 1, centreCible: { x: 100, y: 100 }, clic: { valeur: 0.1, unite: 'mrad' }, distanceM: 100 });
  proche(b.droite, -20);
  proche(b.haut, 10);
  assert.deepEqual(b.correction.horizontal, { clics: 2, sens: 'droite' });
  assert.deepEqual(b.correction.vertical, { clics: 1, sens: 'bas' });
});

test('bilan : sans échelle les valeurs restent en pixels, sans centre il n\'y a pas de correction', () => {
  const b = bilanSerie([{ x: 0, y: 0 }, { x: 3, y: 4 }], {});
  assert.equal(b.unite, 'px');
  proche(b.dispersionMax, 5);
  assert.equal(b.echelleConnue, false);
  assert.equal(b.centreConnu, false);
  assert.equal(b.correction, undefined);
});

test('bilan : série vide', () => {
  const b = bilanSerie([], { mmParPixel: 0.5 });
  assert.equal(b.tirs, 0);
  assert.equal(b.dispersionMax, undefined);
});

test('bilan : groupement centré, aucune correction demandée', () => {
  const b = bilanSerie([{ x: 100.5, y: 100 }], { mmParPixel: 0.5, centreCible: { x: 100, y: 100 }, clic: { valeur: 0.25, unite: 'moa' }, distanceM: 25 });
  assert.deepEqual(b.correction.horizontal, { clics: 0, sens: null });
  assert.deepEqual(b.correction.vertical, { clics: 0, sens: null });
});

test('impacts en millimètres : x vers la droite, y vers le haut', () => {
  const mm = impactsEnMm([{ x: 110, y: 90, manuel: true }], 0.5, { x: 100, y: 100 });
  assert.deepEqual(mm, [{ ordre: 1, x: 5, y: 5, manuel: true }]);
  assert.equal(impactsEnMm([{ x: 1, y: 1 }], null, { x: 0, y: 0 }), null);
});

test('texte pour le coach : contient les mesures et signale ce qui manque', () => {
  const serie = {
    date: '2026-12-22T10:00:00.000Z',
    reglages: { arme: 'Carabine A', calibre: '.22 LR', distanceM: 25, clicValeur: 0.25, clicUnite: 'moa' },
    mmParPixel: 0.5, centreCible: { x: 100, y: 100 },
    impacts: [{ x: 118, y: 108 }, { x: 122, y: 112, manuel: true }],
    notes: 'vent de droite',
  };
  const t = texteSerie(serie);
  assert.match(t, /Carabine A, \.22 LR, 25 m/);
  assert.match(t, /Tirs : 2/);
  assert.match(t, /Dispersion maximale : 2,8 mm/);
  assert.match(t, /Écart au centre : 11,2 mm/);
  assert.match(t, /10,0 mm à droite, 5,0 mm en bas/);
  assert.match(t, /Correction de lunette : 6 clics vers la gauche, 3 clics vers le haut\. Un clic vaut 1,82 mm à 25 m\./);
  assert.match(t, /1:\(9,0 ; −4,0\) 2:\(11,0 ; −6,0\)\*/);
  assert.doesNotMatch(t, /\d\.\d/, 'aucun point décimal dans le texte');
  assert.match(t, /impact ajouté à la main/);
  assert.match(t, /vent de droite/);
  const sans = texteSerie({ impacts: [{ x: 0, y: 0 }], reglages: {} });
  assert.match(sans, /Échelle non étalonnée/);
  assert.match(sans, /Centre de la cible non pointé/);
});

// --- Ajouts de la version 0.2.0 ---

test('saisie : la virgule et le point sont compris, le reste est refusé', () => {
  assert.equal(lireNombre('12,5'), 12.5);
  assert.equal(lireNombre('12.5'), 12.5);
  assert.equal(lireNombre(' 0,25 '), 0.25);
  assert.equal(lireNombre('62,25'), 62.25);
  assert.equal(lireNombre('100'), 100);
  for (const refus of ['', 'abc', '12,5,3', '1e3', '12 mm', '--5', null, undefined]) assert.ok(Number.isNaN(lireNombre(refus)), `« ${refus} » devrait être refusé`);
});

test('écriture : virgule décimale et nombre de décimales fixe', () => {
  assert.equal(ecrireNombre(61.55), '61,6');
  assert.equal(ecrireNombre(5, 2), '5,00');
  assert.equal(ecrireNombre(-3.24), '−3,2');
  assert.equal(ecrireNombre(0.0625, 3), '0,063');
});

test('échelle : une distance absurde ou des repères absents sont refusés', () => {
  const a = { x: 0, y: 0 }, b = { x: 200, y: 0 };
  assert.throws(() => echelleDepuisPoints(a, b, 999999999999), /trop grande/);
  assert.throws(() => echelleDepuisPoints(a, b, DISTANCE_REPERES_MAX + 1), /trop grande/);
  assert.throws(() => echelleDepuisPoints(a, { x: 10, y: 0 }, 1000), /impossible/);
  assert.throws(() => echelleDepuisPoints(a, { x: 2000, y: 0 }, 1), /impossible/);
  assert.throws(() => echelleDepuisPoints(undefined, undefined, 50), /deux repères/);
  assert.ok(ECHELLE_MIN < echelleDepuisPoints(a, b, 62.25) && echelleDepuisPoints(a, b, 62.25) < ECHELLE_MAX);
});

test('correction : même phrase pour la fiche et le texte, y compris sans correction à faire', () => {
  const b = bilanSerie([{ x: 100, y: 100 }, { x: 101, y: 100 }], { mmParPixel: 0.5, centreCible: { x: 100, y: 100 }, clic: { valeur: 0.25, unite: 'moa' }, distanceM: 25 });
  assert.match(phraseCorrection(b.correction, 25), /Pas de correction : le groupement est centré à moins d'un demi-clic \(1,82 mm par clic\)\./);
  assert.equal(phraseCorrection(null, 25), null);
});

// --- Ajouts de la version 0.2.1 ---

test('distance décimale : écrite avec une virgule dans la correction et dans le texte', () => {
  assert.equal(ecrireReglage(25), '25');
  assert.equal(ecrireReglage(12.5), '12,5');
  const serie = { reglages: { calibre: '.22 LR', distanceM: 12.5, clicValeur: 0.25, clicUnite: 'moa' }, mmParPixel: 0.5, centreCible: { x: 100, y: 100 }, impacts: [{ x: 130, y: 100 }, { x: 134, y: 104 }] };
  const t = texteSerie(serie);
  assert.match(t, /\.22 LR, 12,5 m/);
  assert.match(t, /Un clic vaut 0,91 mm à 12,5 m\./);
  assert.doesNotMatch(t, /12\.5/);
});

test('étiquettes : aucune ne recouvre une autre, même sur des impacts confondus', () => {
  const ecart = 24;
  for (const impacts of [
    [{ x: 240, y: 240 }, { x: 245, y: 243 }, { x: 237, y: 247 }, { x: 247, y: 235 }, { x: 241, y: 244 }, { x: 233, y: 238 }],
    [{ x: 100, y: 100 }, { x: 100, y: 100 }, { x: 100, y: 100 }],
    Array.from({ length: 12 }, (_, i) => ({ x: 200 + (i % 4) * 3, y: 200 + Math.floor(i / 4) * 3 })),
  ]) {
    const e = placerEtiquettes(impacts, 21, ecart);
    assert.equal(e.length, impacts.length);
    for (let i = 0; i < e.length; i++) for (let j = i + 1; j < e.length; j++) {
      const d = Math.hypot(e[i].x - e[j].x, e[i].y - e[j].y);
      assert.ok(d >= ecart - 0.5, `étiquettes ${i + 1} et ${j + 1} à ${d.toFixed(1)} px pour ${ecart} voulus`);
    }
    for (let i = 0; i < e.length; i++) assert.ok(Math.hypot(e[i].x - impacts[i].x, e[i].y - impacts[i].y) < 110, 'étiquette partie trop loin de son impact');
  }
});

test('étiquettes : un impact seul garde la sienne tout près, deux impacts éloignés ne bougent pas', () => {
  const [seule] = placerEtiquettes([{ x: 50, y: 50 }], 21, 24);
  assert.ok(Math.abs(Math.hypot(seule.x - 50, seule.y - 50) - 21) < 0.01);
  const deux = placerEtiquettes([{ x: 0, y: 0 }, { x: 200, y: 0 }], 21, 24);
  assert.deepEqual(deux.map((p) => [Math.round(p.x), Math.round(p.y)]), [[-21, 0], [221, 0]]);
  assert.deepEqual(placerEtiquettes([], 21, 24), []);
});

// --- Ajouts de la version 0.2.2 ---

test('étiquettes : avec un cadre, aucune ne sort de l\'image, même dans un coin ou contre un bord', () => {
  const cadre = { x0: 10, y0: 10, x1: 470, y1: 470 }, ecart = 19.5;
  for (const impacts of [
    [{ x: 12, y: 10 }, { x: 15, y: 13 }, { x: 10, y: 15 }, { x: 17, y: 9 }, { x: 13, y: 12 }],
    [{ x: 478, y: 478 }, { x: 478, y: 478 }, { x: 478, y: 478 }, { x: 476, y: 479 }],
    Array.from({ length: 8 }, (_, i) => ({ x: 2 + (i % 2) * 3, y: 236 + i * 2 })),
    Array.from({ length: 10 }, (_, i) => ({ x: 240 + (i % 5) * 2, y: 468 + Math.floor(i / 5) * 4 })),
  ]) {
    const e = placerEtiquettes(impacts, 21, ecart, cadre);
    assert.equal(e.length, impacts.length);
    for (const p of e) assert.ok(p.x >= cadre.x0 && p.x <= cadre.x1 && p.y >= cadre.y0 && p.y <= cadre.y1, `étiquette hors du cadre : ${p.x.toFixed(1)} ; ${p.y.toFixed(1)}`);
    for (let i = 0; i < e.length; i++) for (let j = i + 1; j < e.length; j++) {
      const d = Math.hypot(e[i].x - e[j].x, e[i].y - e[j].y);
      assert.ok(d >= ecart - 0.5, `étiquettes ${i + 1} et ${j + 1} à ${d.toFixed(1)} px pour ${ecart} voulus`);
    }
  }
});

test('étiquettes : loin des bords, le cadre ne change rien au placement', () => {
  const impacts = [{ x: 240, y: 240 }, { x: 245, y: 243 }, { x: 237, y: 247 }, { x: 247, y: 235 }];
  assert.deepEqual(placerEtiquettes(impacts, 21, 19.5, { x0: 10, y0: 10, x1: 470, y1: 470 }), placerEtiquettes(impacts, 21, 19.5));
});

test('étiquettes : avec un dégagement, aucune ne cache un impact, et aucune n\'en recouvre une autre', () => {
  const cadre = { x0: 11, y0: 11, x1: 289, y1: 289 }, ecart = 19, degagement = 15;
  for (const impacts of [
    [{ x: 150, y: 150 }, { x: 153, y: 152 }, { x: 148, y: 154 }, { x: 155, y: 147 }, { x: 151, y: 153 }, { x: 146, y: 149 }, { x: 150, y: 150 }, { x: 152, y: 148 }, { x: 40, y: 260 }],
    [{ x: 100, y: 100 }, { x: 100, y: 100 }, { x: 100, y: 100 }],
    Array.from({ length: 12 }, (_, i) => ({ x: 200 + (i % 4) * 3, y: 200 + Math.floor(i / 4) * 3 })),
  ]) {
    const e = placerEtiquettes(impacts, 15, ecart, cadre, degagement);
    for (let i = 0; i < e.length; i++) {
      for (const m of impacts) assert.ok(Math.hypot(e[i].x - m.x, e[i].y - m.y) >= degagement - 0.5, `étiquette ${i + 1} sur un impact`);
      for (let j = i + 1; j < e.length; j++) assert.ok(Math.hypot(e[i].x - e[j].x, e[i].y - e[j].y) >= ecart - 0.5, `étiquettes ${i + 1} et ${j + 1} trop proches`);
      assert.ok(Math.hypot(e[i].x - impacts[i].x, e[i].y - impacts[i].y) < 80, 'étiquette partie trop loin de son impact');
    }
  }
});
