// Analyse d'une photo : redressement par les anneaux, mise à plat, impacts proposés, aide au pointage.
import test from 'node:test';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { trouver, trouverVisuel } from '../../app/js/vision/cibleur.js';
import { redresser, ajuster, transformation, transformationSimple } from '../../app/js/vision/redresseur.js';
import { planche, proposer, accrocher, analyserPhoto, reconnaitre, grappes } from '../../app/js/vision/photo.js';
import { malVue, PETIT_TROU_MM, COTE_PHOTO } from '../../app/js/ecran-photo.js';
import { COTE_MAX } from '../photos/analyser.mjs';
import { C50, vue, photoSynthetique, versGris } from './outils-photo.mjs';

const REPERES = [[60, 0], [0, -90], [-120, 40], [100, 100], [-150, -150], [0, 230], [200, -60], [-225, 20]];
// Plus grande erreur (mm) sur ce qui compte : la distance de chaque point repère au centre (le score) et les distances
// entre points (le groupement). Une rotation d'ensemble autour du centre ne se lit pas sur des cercles et ne change ni l'un ni l'autre.
function ecartMax(v, T) {
  const lus = REPERES.map(([X, Y]) => { const px = v.T.versPx(X, Y); return T.versMm(px.x, px.y); });
  let max = 0;
  REPERES.forEach(([X, Y], i) => {
    max = Math.max(max, Math.abs(Math.hypot(lus[i].x, lus[i].y) - Math.hypot(X, Y)));
    REPERES.forEach(([X2, Y2], j) => { max = Math.max(max, Math.abs(Math.hypot(lus[i].x - lus[j].x, lus[i].y - lus[j].y) - Math.hypot(X - X2, Y - Y2))); });
  });
  return max;
}
function analyser(v, options, calibreMm) {
  const rgba = photoSynthetique(v, options), g = versGris(rgba), c = trouver(g, v.w, v.h, C50);
  assert.equal(c.trouve, true, `cible non trouvée : ${c.raison}`);
  const R = redresser(g, v.w, v.h, c, C50);
  return { R, c, A: analyserPhoto(rgba, v.w, v.h, R.transformation, C50, calibreMm ? { calibreMm } : {}) };
}
const plusProche = (impacts, q) => Math.min(...impacts.map((i) => Math.hypot(i.x - q.x, i.y - q.y)));

test('ajuster retrouve une transformation connue à partir de points exacts', () => {
  const v = vue({ biais: [0.06, -0.04] }), points = [];
  for (const rho of [100, 125, 150, 200, 250]) for (let k = 0; k < 40; k++) { const th = 2 * Math.PI * k / 40, p = v.T.versPx(rho * Math.cos(th), rho * Math.sin(th)); points.push({ u: (p.x - v.T.cx) / v.T.rayon, v: (p.y - v.T.cy) / v.T.rayon, rho }); }
  const r = ajuster(points, [100, 0, 0, 0, 100, 0, 0, 0]);
  assert.ok(Math.abs(r.p[6] - 0.06) < 1e-3 && Math.abs(r.p[7] + 0.04) < 1e-3, `perspective retrouvée : ${r.p[6]}, ${r.p[7]}`);
});

test('photo de face : redressée, positions justes à moins de 0,6 mm jusqu\'au bord de la cible', () => {
  const v = vue(), rgba = photoSynthetique(v), g = versGris(rgba), c = trouver(g, v.w, v.h, C50), R = redresser(g, v.w, v.h, c, C50);
  assert.equal(R.redresse, true, R.raison);
  assert.ok(ecartMax(v, R.transformation) < 0.6, `écart ${ecartMax(v, R.transformation)}`);
});

test('photo de biais : le redressement ramène l\'écart sous 1 mm, là où le modèle simple se trompe de plus de 4 mm', () => {
  const v = vue({ biais: [0.05, -0.035], cisaille: 1.5 }), rgba = photoSynthetique(v), g = versGris(rgba), c = trouver(g, v.w, v.h, C50, { ovaliteMax: 1.2 });
  assert.equal(c.trouve, true, c.raison);
  const R = redresser(g, v.w, v.h, c, C50), simple = ecartMax(v, transformationSimple(c, C50)), redresse = ecartMax(v, R.transformation);
  assert.equal(R.redresse, true, R.raison);
  assert.ok(simple > 4, `modèle simple : ${simple} mm`);
  assert.ok(redresse < 1, `après redressement : ${redresse} mm`);
});

test('cible sans anneau hors du rond noir : pas de redressement, la transformation simple est rendue', () => {
  const v = vue(), sansAnneaux = { ...C50, zones: C50.zones.filter((z) => z.diametre_mm <= 200) };
  const g = versGris(photoSynthetique(v)), c = trouver(g, v.w, v.h, C50), R = redresser(g, v.w, v.h, c, sansAnneaux);
  assert.equal(R.redresse, false); assert.equal(R.raison, 'sans-anneaux');
  const m = R.transformation.versMm(c.x + c.rayon, c.y);
  assert.ok(Math.abs(m.x - 100) < 0.01 && Math.abs(m.y) < 0.01);
});

test('rond noir qui remplit l\'image : refus, jamais avec la raison « petite » ; une zone intérieure n\'est pas prise pour le rond', () => {
  const v = vue({ w: 480, h: 480, cx: 240, cy: 240, rayonPx: 330 });
  const r = trouverVisuel(versGris(photoSynthetique(v, { impacts: [{ x: -20, y: 30 }, { x: 40, y: 10 }] })), 480, 480);
  assert.equal(r.trouve, false); assert.ok(['coupee', 'taille'].includes(r.raison), r.raison);
});

test('planche : image carrée en millimètres, centre dans le noir, zones hors de la photo signalées', () => {
  const v = vue({ cy: 300 }), rgba = photoSynthetique(v), g = versGris(rgba), c = trouver(g, v.w, v.h, C50), R = redresser(g, v.w, v.h, c, C50);
  const pl = planche(rgba, v.w, v.h, R.transformation, C50), milieu = ((pl.cote / 2 + 20) * pl.cote + pl.cote / 2 + 20) * 4;
  assert.equal(pl.cote, 2 * Math.round((250 + 6) / 0.4));
  assert.ok(pl.rgba[milieu] < 80, 'le centre est dans le noir');
  assert.ok(pl.dehors[5 * pl.cote + pl.cote / 2] === 1, 'le haut de la planche sort de la photo');
  assert.ok(pl.dehors[(pl.cote / 2) * pl.cote + pl.cote / 2] === 0);
});

test('8 trous clairs bien séparés, de biais : 8 impacts, chacun à moins de 1 mm, aucun douteux', () => {
  const impacts = [{ x: -40, y: -30 }, { x: 35, y: -55 }, { x: 60, y: 20 }, { x: -70, y: 45 }, { x: 10, y: 80 }, { x: -20, y: 15 }, { x: 130, y: -40 }, { x: -110, y: 120, teinte: [40, 38, 36] }];
  const { A, R } = analyser(vue({ biais: [0.04, 0.03] }), { impacts }, 9);
  assert.equal(R.redresse, true);
  assert.equal(A.impacts.length, 8, `impacts proposés : ${A.impacts.length}`);
  for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1, `impact ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
  assert.equal(A.impacts.filter((i) => i.doute).length, 0);
});

test('trous à fond brun sombre dans le noir : vus grâce à leur teinte', () => {
  const impacts = [{ x: -30, y: -20 }, { x: 45, y: 30 }, { x: 0, y: 60 }];
  const { A } = analyser(vue(), { impacts, teinteTrou: [86, 60, 44] }, 9);
  assert.equal(A.impacts.length, 3);
  for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1);
});

test('deux trous qui se chevauchent : deux impacts proposés, marqués douteux', () => {
  const impacts = [{ x: 20, y: 20 }, { x: 27, y: 22 }, { x: -60, y: -10 }];
  const { A } = analyser(vue(), { impacts }, 9);
  assert.equal(A.impacts.length, 3, `impacts proposés : ${A.impacts.length}`);
  const amas = A.impacts.filter((i) => Math.hypot(i.x - 23.5, i.y - 21) < 9);
  assert.equal(amas.length, 2); assert.ok(amas.every((i) => i.doute));
  for (const q of impacts.slice(0, 2)) assert.ok(plusProche(A.impacts, q) < 2.5);
  assert.equal(A.impacts.find((i) => Math.hypot(i.x + 60, i.y + 10) < 1).doute, false);
});

test('mesure des trous : deux balles décalées de 30 % du calibre font un trou plus long, compté pour deux', () => {
  const impacts = [{ x: 20, y: 20 }, { x: 22.7, y: 20 }, { x: -60, y: -10 }];
  const { A } = analyser(vue(), { impacts }, 9);
  assert.equal(A.impacts.length, 3, `impacts proposés : ${A.impacts.length}`);
  for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1.2, `impact ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
  assert.ok(A.impacts.filter((i) => Math.hypot(i.x - 21.35, i.y - 20) < 5).every((i) => i.doute), 'le doublé est marqué à vérifier');
});

test('mesure des trous : deux balles décalées de 12 % seulement ne sont pas séparées, mais le trou est le premier candidat au doublé', () => {
  const impacts = [{ x: 20, y: 20 }, { x: 21.1, y: 20 }, { x: -60, y: -10 }, { x: 40, y: -50 }];
  const { A } = analyser(vue(), { impacts }, 9);
  assert.equal(A.impacts.length, 3, `impacts proposés : ${A.impacts.length}`);
  assert.ok(A.candidats.length >= 1, 'un candidat au doublé est attendu');
  assert.ok(Math.hypot(A.candidats[0].x - 20.5, A.candidats[0].y - 20) < 3, `premier candidat : ${JSON.stringify(A.candidats[0])}`);
});

test('mesure des trous : un trou seul, bien rond, n\'est ni dédoublé ni candidat', () => {
  const { A } = analyser(vue(), { impacts: [{ x: 20, y: 20 }, { x: -60, y: -10 }] }, 9);
  assert.equal(A.impacts.length, 2); assert.equal(A.candidats.length, 0, JSON.stringify(A.candidats));
});

test('mesure des trous : le candidat au doublé donne les deux bouts du trou, de part et d\'autre de l\'impact déjà posé', () => {
  const impacts = [{ x: 20, y: 20 }, { x: 21.1, y: 20 }, { x: -60, y: -10 }, { x: 40, y: -50 }];
  const { A } = analyser(vue(), { impacts }, 9);
  const c = A.candidats[0];
  assert.ok(Math.hypot((c.x + c.x2) / 2 - c.cx, (c.y + c.y2) / 2 - c.cy) < 0.05, 'les deux bouts doivent entourer le milieu du trou');
  assert.ok(plusProche(A.impacts, { x: c.cx, y: c.cy }) < 0.05, 'le milieu du trou doit être l\'impact déjà proposé');
  const ecart = Math.hypot(c.x - c.x2, c.y - c.y2);
  assert.ok(ecart > 0.3 && ecart < 2.2, `écart entre les deux bouts : ${ecart.toFixed(2)} mm pour 1,1 mm vrai`);
  assert.ok(Math.abs(c.y - c.y2) < 0.5, 'les deux bouts doivent suivre le grand axe du trou, ici horizontal');
});

test('mesure des trous : trois trous qui se touchent, taille non indiquée : s\'il en manque un, le candidat est dans l\'amas', () => {
  const amas = [{ x: 30, y: 30 }, { x: 35.2, y: 30 }, { x: 32.6, y: 34.5 }], loin = [{ x: -60, y: -10 }, { x: 40, y: -50 }, { x: -30, y: 55 }, { x: 60, y: 60 }];
  const { A } = analyser(vue(), { impacts: [...amas, ...loin], trouMm: 5.6 });
  const dansAmas = A.impacts.filter((m) => Math.hypot(m.x - 32.6, m.y - 31.5) < 8).length;
  assert.ok(dansAmas >= 2 && dansAmas <= 3, `impacts proposés dans l'amas : ${dansAmas}`);
  if (dansAmas < 3) {
    assert.ok(A.candidats.length >= 1, 'un candidat est attendu quand l\'amas est sous-compté');
    assert.ok(Math.hypot(A.candidats[0].x - 32.6, A.candidats[0].y - 31.5) < 6, `premier candidat hors de l'amas : ${JSON.stringify(A.candidats[0])}`);
  }
});

test('mesure des trous : un trou rond nettement plus grand que les autres reste un seul impact, à vérifier, même avec la taille indiquée', () => {
  // Trois trous de 5,6 mm et deux trous ronds de 8,4 mm (moitié plus larges : carton déchiré), taille « 5,6 mm » indiquée.
  const petits = [{ x: -60, y: -10 }, { x: 40, y: -50 }, { x: -30, y: 55 }], gros = [{ x: 30, y: 30 }, { x: 60, y: -20 }];
  const rgba = photoSynthetique(vue(), { impacts: petits, trouMm: 5.6 }), v = vue();
  // Les gros trous sont peints par-dessus, à la main, dans la même photo.
  const rgba2 = photoSynthetique(v, { impacts: gros, trouMm: 8.4 });
  for (let i = 0; i < rgba.length; i += 4) if (rgba2[i] > 200 && rgba[i] < 200) { rgba[i] = rgba2[i]; rgba[i + 1] = rgba2[i + 1]; rgba[i + 2] = rgba2[i + 2]; }
  const g = versGris(rgba), c = trouver(g, v.w, v.h, C50), R = redresser(g, v.w, v.h, c, C50);
  const A = analyserPhoto(rgba, v.w, v.h, R.transformation, C50, { calibreMm: 5.6 });
  assert.equal(A.impacts.length, 5, `impacts proposés : ${A.impacts.length} pour 5 trous`);
  for (const q of gros) { const m = A.impacts.filter((i) => Math.hypot(i.x - q.x, i.y - q.y) < 3); assert.equal(m.length, 1, `trou agrandi en ${q.x},${q.y} : ${m.length} impact(s)`); }
});

test('mesure des trous : trois trous en triangle, aussi larges que longs, ne sont pas pris pour un seul trou rond', () => {
  // Coût relevé au second passage du contre-essai : la première règle du « trou rond » comptait cet amas pour un seul trou.
  for (const [trouMm, pas] of [[5.6, 5.2], [9, 8.4]]) {
    const h = pas * Math.sqrt(3) / 2, amas = [{ x: 30, y: 30 }, { x: 30 + pas, y: 30 }, { x: 30 + pas / 2, y: 30 + h }];
    const loin = [{ x: -60, y: -10 }, { x: 40, y: -50 }, { x: -30, y: 55 }, { x: 60, y: 60 }];
    const { A } = analyser(vue(), { impacts: [...amas, ...loin], trouMm });
    const dans = A.impacts.filter((m) => Math.hypot(m.x - (30 + pas / 2), m.y - (30 + h / 3)) < 1.6 * trouMm).length;
    assert.ok(dans >= 2, `amas de trois trous de ${trouMm} mm, taille non indiquée : ${dans} impact(s) proposé(s)`);
    if (dans < 3) assert.ok(A.candidats.some((c) => Math.hypot(c.x - (30 + pas / 2), c.y - (30 + h / 3)) < 1.6 * trouMm), `amas de ${trouMm} mm sous-compté : il doit rester candidat à un trou de plus`);
  }
});

test('candidats au doublé : chacun porte l\'étendue de sa tache et son rang ; dans un amas en ligne, les impacts posés sont dans cette étendue', () => {
  const rad = (d) => d * Math.PI / 180, cal = 5.6;
  const ligne = [-1, 0, 1].map((k) => ({ x: -42 + k * 0.8 * cal * Math.cos(rad(115)), y: -20 + k * 0.8 * cal * Math.sin(rad(115)) }));
  const loin = [{ x: -40, y: 50 }, { x: 50, y: -50 }, { x: 60, y: 40 }, { x: -70, y: -60 }];
  const { A } = analyser(vue(), { impacts: [...ligne, ...loin], trouMm: cal });
  const trou = A.infos.trouHabituelMm, dansLigne = (m) => Math.min(...ligne.map((q) => Math.hypot(q.x - m.x, q.y - m.y))) < cal;
  const poses = A.impacts.filter(dansLigne), k = A.candidats.find((c) => dansLigne({ x: c.bx, y: c.by }));
  assert.equal(poses.length, 2, `impacts proposés dans l'amas en ligne : ${poses.length}`);
  assert.ok(k, 'un candidat est attendu dans l\'amas en ligne');
  A.candidats.forEach((c, i) => {
    assert.equal(c.rang, i, 'le rang suit l\'ordre de la liste');
    assert.ok(Number.isFinite(c.bx) && Number.isFinite(c.by) && c.portee > 0.4 * trou, `étendue du candidat ${i} : ${JSON.stringify(c)}`);
    if (i) assert.ok(c.exces <= A.candidats[i - 1].exces, 'la liste va du plus grand excès au plus petit');
  });
  // Le cas qui a trompé la règle précédente : l'endroit libre de l'amas est à plus de 0,8 trou de l'impact le plus proche.
  const libre = Math.min(...A.impacts.map((m) => Math.hypot(m.x - k.x, m.y - k.y))) / trou;
  assert.ok(libre > 0.8, `témoin : l'endroit libre doit être à plus de 0,8 trou de tout impact (${libre.toFixed(2)})`);
  // L'étendue de la tache couvre les deux impacts posés dans l'amas, et aucun des trous seuls.
  const couverts = A.impacts.filter((m) => Math.hypot(m.x - k.bx, m.y - k.by) <= k.portee + 0.25 * trou);
  assert.equal(couverts.length, 2, `impacts dans l'étendue de l'amas : ${couverts.length}`);
  assert.ok(couverts.every(dansLigne), 'l\'étendue de l\'amas ne doit pas atteindre les trous seuls');
});

test('doublé probable : sa tache porte-t-elle encore un impact ? Un trou voisin qui ne la touche pas ne compte pas', async () => {
  const { tachePorteImpact } = await import('../../app/js/vision/photo.js');
  const rad = (d) => d * Math.PI / 180, cal = 9;
  // Trois trous en ligne, et un trou seul sur le côté, à 1,3 calibre du milieu de la ligne : proche, mais séparé.
  const ligne = [-1, 0, 1].map((k) => ({ x: -42 + k * 0.8 * cal * Math.cos(rad(115)), y: -20 + k * 0.8 * cal * Math.sin(rad(115)) }));
  const voisin = { x: -42 + 1.3 * cal * Math.cos(rad(25)), y: -20 + 1.3 * cal * Math.sin(rad(25)) };
  const loin = [{ x: -40, y: 50 }, { x: 50, y: -50 }, { x: 60, y: 40 }];
  const { A } = analyser(vue(), { impacts: [...ligne, voisin, ...loin], trouMm: cal });
  const trou = A.infos.trouHabituelMm, pres = (m, pts, r) => Math.min(...pts.map((q) => Math.hypot(q.x - m.x, q.y - m.y))) < r;
  const k = A.candidats.find((c) => pres({ x: c.x, y: c.y }, ligne, cal));
  assert.ok(k, `un doublé probable est attendu dans l'amas en ligne : ${JSON.stringify(A.candidats)}`);
  const duVoisin = A.impacts.filter((m) => pres(m, [voisin], 0.4 * cal)), deLaLigne = A.impacts.filter((m) => pres(m, ligne, 0.6 * cal) && !duVoisin.includes(m));
  assert.equal(duVoisin.length, 1, 'le trou voisin est vu à part, avec son impact');
  assert.ok(deLaLigne.length >= 2, `impacts posés dans l'amas : ${deLaLigne.length}`);
  assert.equal(tachePorteImpact(A.aide, k, A.impacts), true, 'tous les ronds en place : la tache porte un impact');
  const sansLigne = A.impacts.filter((m) => !deLaLigne.includes(m));
  assert.equal(tachePorteImpact(A.aide, k, sansLigne), false, 'ronds de l\'amas retirés : le trou voisin, qui ne touche pas la tache, ne compte pas');
  // Témoin : l'ancienne règle, un cercle autour de la tache, se laissait prendre par ce voisin.
  assert.ok(sansLigne.some((m) => Math.hypot(m.x - k.bx, m.y - k.by) <= k.portee + 0.25 * trou), 'témoin : le voisin est bien dans le cercle de l\'ancienne règle');
  assert.equal(tachePorteImpact(A.aide, k, [deLaLigne[0]]), true, 'un seul rond resté sur l\'amas suffit');
  assert.equal(tachePorteImpact(null, k, A.impacts), null, 'sans masque : pas de réponse, l\'écran garde l\'autre règle');
  assert.equal(tachePorteImpact(A.aide, { x: 0, y: -80 }, A.impacts), null, 'un endroit sans tache : pas de réponse');
});

// --- Trous plus sombres que l'encre (photo d'une vraie cible du 30 décembre 2026 : 13 trous trouvés sur 35 avant cette règle) ---

test('trous nettement plus sombres que l\'encre du rond noir : vus, chacun à moins de 1 mm, à la bonne taille', () => {
  const impacts = [{ x: -30, y: -20 }, { x: 45, y: 30 }, { x: 0, y: 60 }, { x: -60, y: 35 }];
  const { A } = analyser(vue(), { impacts, teinteTrou: [14, 13, 12], encre: [62, 62, 64] }, 9);
  assert.equal(A.impacts.length, 4, `impacts proposés : ${A.impacts.length}`);
  for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1, `impact ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
  assert.equal(A.impacts.filter((i) => i.doute).length, 0, 'un trou sombre, seul et rond, n\'est pas douteux');
});

test('trou sombre entouré de son carton déchiré, plus clair : un seul impact par trou, pas deux', () => {
  const lisere = { mm: 1.4, teinte: [150, 158, 120] };
  const impacts = [{ x: -30, y: -20, lisere }, { x: 45, y: 30, lisere }, { x: 0, y: 60, lisere }];
  for (const calibre of [9, 0]) {
    const { A } = analyser(vue(), { impacts, teinteTrou: [14, 13, 12], encre: [62, 62, 64] }, calibre);
    assert.equal(A.impacts.length, 3, `calibre ${calibre || 'inconnu'} : ${A.impacts.length} impacts pour 3 trous`);
    for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1.2, `impact ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
  }
});

test('trous sombres et trous clairs sur le même carton : tous vus', () => {
  const impacts = [{ x: -30, y: -20, teinte: [14, 13, 12] }, { x: 45, y: 30 }, { x: 0, y: 60, teinte: [14, 13, 12] }, { x: -60, y: 35 }];
  const { A } = analyser(vue({ biais: [0.03, 0.02] }), { impacts, encre: [62, 62, 64] }, 9);
  assert.equal(A.impacts.length, 4);
  for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1);
});

test('ombre portée sur le rond noir (un tiers plus sombre) : aucun impact inventé ; les trous des deux côtés restent vus', () => {
  const neuve = analyser(vue(), { encre: [62, 62, 64], ombre: { x: 10, facteur: 0.68 } }, 9);
  assert.equal(neuve.A.impacts.length, 0, `impacts inventés par l'ombre : ${neuve.A.impacts.length}`);
  const impacts = [{ x: -40, y: -20, teinte: [14, 13, 12] }, { x: 50, y: 30, teinte: [9, 9, 8] }];
  const { A } = analyser(vue(), { impacts, encre: [62, 62, 64], ombre: { x: 10, facteur: 0.68 } }, 9);
  assert.equal(A.impacts.length, 2, `impacts proposés : ${A.impacts.length}`);
  for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1);
});

test('trou à peine plus sombre que l\'encre (grain de la photo) : pas pris pour un impact', () => {
  const { A } = analyser(vue(), { impacts: [{ x: 30, y: -40 }, { x: -50, y: 20 }], teinteTrou: [46, 46, 48], encre: [62, 62, 64] }, 9);
  assert.equal(A.impacts.length, 0, `impacts proposés : ${A.impacts.length}`);
});

// --- Carton à fond sombre : les trous se comptent et se placent d'après leur noyau (1.0 bêta 8) ---------------------------
// Sur un vrai carton tiré au 9 mm, le noyau sombre d'un trou fait 4,5 à 8 mm et le carton déchiré, plus clair, le borde sur 2 à 3 mm.
const NOIR = [14, 13, 12], BORD = { mm: 2.4, teinte: [150, 158, 120] }, ENCRE = [62, 62, 64];
const trouDechire = (x, y, diametre = 6.2) => ({ x, y, diametre, teinte: NOIR, lisere: BORD });
// Combien d'impacts à moins de « rayon » mm d'un point.
const autour = (impacts, q, rayon) => impacts.filter((i) => Math.hypot(i.x - q.x, i.y - q.y) <= rayon).length;

test('grappes : deux ronds éloignés donnent deux centres justes ; un rond plein s\'étale de son diamètre divisé par √8 ; même réponse à chaque appel', () => {
  const pts = [];
  for (let y = -30; y <= 30; y++) for (let x = -30; x <= 60; x++) { if (Math.hypot(x, y) <= 10) pts.push(x, y); else if (Math.hypot(x - 40, y - 6) <= 10) pts.push(x, y); }
  const P = Float64Array.from(pts), un = grappes(P.subarray(0, 2 * pts.filter((v, i) => i % 2 === 0 && Math.hypot(pts[i], pts[i + 1]) <= 10).length), 1);
  const deux = grappes(P, 2), tri = deux.centres.slice().sort((a, b) => a[0] - b[0]);
  assert.ok(Math.hypot(tri[0][0], tri[0][1]) < 0.3 && Math.hypot(tri[1][0] - 40, tri[1][1] - 6) < 0.3, `centres : ${JSON.stringify(tri)}`);
  assert.ok(Math.abs(deux.etalement - 20 / Math.sqrt(8)) < 0.15, `étalement de deux ronds de 20 : ${deux.etalement.toFixed(2)}, attendu ${(20 / Math.sqrt(8)).toFixed(2)}`);
  assert.ok(grappes(P, 1).etalement > 2.5 * deux.etalement, 'un seul centre pour deux ronds éloignés : étalement bien plus grand');
  assert.ok(un.centres.length === 1);
  assert.deepEqual(grappes(P, 3), grappes(P, 3), 'le départ est fixe : deux appels donnent le même résultat');
  assert.equal(grappes(Float64Array.from([5, 5]), 3).centres.length, 1, 'un seul point : un seul centre, pas d\'erreur');
  assert.deepEqual(grappes(new Float64Array(0), 2), { centres: [], etalement: 0 }, 'aucun point : aucun centre, pas d\'erreur');
});

test('fond sombre : un petit noyau entouré de carton déchiré est un impact, placé sur le noyau (défaut du 30 décembre 2026, trou n° 7)', () => {
  // Noyau de 4,6 mm pour une balle de 9 mm : la tache est trop fine pour l'ancienne règle (cercle inscrit sous 45 % du trou).
  const impacts = [trouDechire(-30, -20), trouDechire(45, 30), trouDechire(0, 60), trouDechire(-60, 35), trouDechire(20, -55, 4.6)];
  for (const calibre of [9, 0]) {
    const { A } = analyser(vue({ rayonPx: 220, w: 1000, h: 1200, cx: 500, cy: 600 }), { impacts, encre: ENCRE }, calibre);
    assert.equal(A.infos.fondSombre, true, 'le carton doit être reconnu « à fond sombre »');
    assert.equal(A.impacts.length, 5, `calibre ${calibre || 'inconnu'} : ${A.impacts.length} impacts pour 5 trous`);
    assert.equal(A.infos.noyaux, 5, `impacts posés d'après un noyau : ${A.infos.noyaux}`);
    for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1, `impact ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
  }
});

test('fond sombre : trois trous qui se touchent en ligne sont comptés trois, deux trous serrés sont comptés deux (défauts n° 9, 19, 20 et 27)', () => {
  // Centres à 9,5 mm : les noyaux ne se touchent pas, mais le carton déchiré les relie en une seule tache. L'ancienne règle, à la surface, en comptait 2.
  const ligne = [trouDechire(-40, -30), trouDechire(-40, -20.5), trouDechire(-42, -11)], paire = [trouDechire(40, 30, 6.6), trouDechire(45.5, 33, 6.6)], seuls = [trouDechire(0, 60), trouDechire(-60, 40), trouDechire(55, -40), trouDechire(10, -60)];
  for (const calibre of [9, 0]) {
    const { A } = analyser(vue({ rayonPx: 220, w: 1000, h: 1200, cx: 500, cy: 600 }), { impacts: [...ligne, ...paire, ...seuls], encre: ENCRE }, calibre);
    assert.equal(A.impacts.length, 9, `calibre ${calibre || 'inconnu'} : ${A.impacts.length} impacts pour 9 trous`);
    for (const q of ligne) assert.ok(plusProche(A.impacts, q) < 2, `trou de la ligne ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
    assert.equal(autour(A.impacts, { x: 42.75, y: 31.5 }, 8), 2, 'deux impacts sur les deux trous serrés');
    for (const q of paire) assert.ok(plusProche(A.impacts, q) < 2.5, `trou serré ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
    assert.ok(A.impacts.filter((i) => Math.hypot(i.x - 42.75, i.y - 31.5) <= 8).every((i) => i.doute), 'les impacts d\'un noyau partagé sont à vérifier');
    assert.equal(A.impacts.filter((i) => autour(seuls, i, 1.5) === 1 && i.doute).length, 0, 'un trou seul n\'est pas à vérifier');
  }
});

test('fond sombre : un lambeau de carton clair, collé à un trou ou tout près, n\'est pas un impact ; le même, loin de tout trou, reste proposé', () => {
  const impacts = [trouDechire(-30, -20), trouDechire(45, 30), trouDechire(0, 60), trouDechire(-60, 35), trouDechire(30, -50)], clair = [205, 208, 190];
  const avec = (x, y) => analyser(vue({ rayonPx: 220, w: 1000, h: 1200, cx: 500, cy: 600 }), { impacts, lambeaux: [{ x, y, mm: 9, teinte: clair }], encre: ENCRE }, 9).A;
  // Collé : le lambeau touche le carton déchiré du trou, les deux font une seule tache. Seul le noyau compte.
  const colle = avec(52.5, 36.5);
  assert.equal(colle.impacts.length, 5, `lambeau collé : ${colle.impacts.length} impacts pour 5 trous`);
  assert.ok(plusProche(colle.impacts, { x: 45, y: 30 }) < 1.2, 'le trou voisin du lambeau garde son impact, sur son noyau');
  // Tout près : 1,2 mm d'encre le sépare du trou, c'est une tache à part. Sans noyau à elle, à moins d'un demi-trou d'un noyau : du carton déchiré.
  const pres = avec(45 + 11.2 * Math.SQRT1_2, 30 + 11.2 * Math.SQRT1_2);
  assert.equal(pres.impacts.length, 5, `lambeau tout près : ${pres.impacts.length} impacts pour 5 trous`);
  assert.equal(pres.infos.lambeaux, 1, 'le lambeau doit être reconnu');
  const loin = avec(-10, -65);
  assert.equal(loin.impacts.length, 6, `tache claire isolée : ${loin.impacts.length} impacts, 6 attendus (ce peut être un trou qui laisse voir du clair)`);
  assert.equal(loin.infos.lambeaux, 0);
});

test('fond sombre : un fond perforé vu à travers les trous (pois de la teinte de l\'encre) ne les cache plus', () => {
  const pois = { pas: 2.2, mm: 1.0, teinte: [52, 52, 54] };
  const impacts = [[-30, -20], [45, 30], [0, 60], [-60, 35], [30, -50]].map(([x, y]) => ({ x, y, diametre: 7, teinte: [6, 6, 6], pois, lisere: BORD }));
  const { A } = analyser(vue({ rayonPx: 330, w: 1400, h: 1500, cx: 700, cy: 750 }), { impacts, encre: [44, 43, 47] }, 9);
  assert.equal(A.impacts.length, 5, `impacts proposés : ${A.impacts.length} pour 5 trous à pois`);
  for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1.2, `impact ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
});

test('fond clair : des trous qui laissent voir du clair, bordés d\'un croissant d\'ombre, ne passent pas pour un carton à fond sombre', () => {
  // Le sombre est sur le bord des taches, pas en leur cœur : l'analyse reste celle d'avant et pose l'impact sur le trou clair.
  // Sans ce contrôle, le croissant serait pris pour un noyau et l'impact posé dessus, à 6 mm du centre du trou.
  const ou = [[-30, -20], [45, 30], [0, 60], [-60, 35], [30, -50], [-15, 20]];
  const impacts = ou.flatMap(([x, y]) => [{ x, y }, { x: x - 3.5, y, diametre: 9, teinte: [12, 12, 12] }]);
  const { A } = analyser(vue({ rayonPx: 220, w: 1000, h: 1200, cx: 500, cy: 600 }), { impacts, encre: ENCRE }, 9);
  assert.equal(A.infos.fondSombre, false, 'un trou clair bordé de sombre n\'est pas un noyau');
  assert.equal(A.infos.noyaux, 0);
  assert.equal(A.impacts.length, 6, `impacts proposés : ${A.impacts.length} pour 6 trous`);
  for (const [x, y] of ou) assert.ok(plusProche(A.impacts, { x, y }) < 2.5, `trou ${x},${y} : impact à ${plusProche(A.impacts, { x, y }).toFixed(1)} mm du centre`);
});

test('fond brun : quelques trous plus sombres au milieu de trous bruns ne changent pas la règle de tout le carton', () => {
  const brun = [96, 52, 24], ou = [[-30, -20], [45, 30], [0, 60], [-60, 35], [30, -50], [-15, 20], [60, -10], [-45, -55]];
  const impacts = ou.map(([x, y], i) => ({ x, y, teinte: i < 2 ? NOIR : brun }));
  const { A } = analyser(vue({ rayonPx: 220, w: 1000, h: 1200, cx: 500, cy: 600 }), { impacts, encre: ENCRE }, 9);
  assert.equal(A.infos.fondSombre, false, 'le brun l\'emporte : le carton n\'est pas « à fond sombre »');
  assert.equal(A.impacts.length, 8, `impacts proposés : ${A.impacts.length}`);
  for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1);
});

test('fond sombre : un noyau bien rond, plus grand que le calibre indiqué, reste un seul impact, à vérifier', () => {
  // Calibre indiqué 5,6 mm, trous nets de 9 mm : sans la règle du rond, chaque trou serait compté deux ou trois fois.
  const impacts = [{ x: -30, y: -20 }, { x: 45, y: 30 }, { x: 0, y: 60 }, { x: -60, y: 35 }, { x: 30, y: -50 }];
  const { A } = analyser(vue({ rayonPx: 220, w: 1000, h: 1200, cx: 500, cy: 600 }), { impacts, teinteTrou: NOIR, encre: ENCRE }, 5.6);
  assert.equal(A.infos.fondSombre, true);
  assert.equal(A.impacts.length, 5, `impacts proposés : ${A.impacts.length} pour 5 trous ronds`);
  assert.equal(A.impacts.filter((i) => i.doute).length, 5, 'un noyau plus grand que prévu est à vérifier');
  assert.equal(A.infos.tailleDouteuse, true, 'et l\'écran invite à vérifier le calibre');
});

test('fond sombre : un groupement serré, qui ne fait plus qu\'un gros trou rond, est compté comme un amas et non comme un seul trou (contre-essai de la 1.0 bêta 8, B8-1)', () => {
  // Sept balles de 9 mm, une au centre et six autour à 7 mm : un seul trou rond de 23 mm. La règle du rond en faisait un impact.
  const centre = { x: -20, y: -10 }, rosace = [centre, ...[0, 1, 2, 3, 4, 5].map((k) => ({ x: centre.x + 7 * Math.cos(k * Math.PI / 3), y: centre.y + 7 * Math.sin(k * Math.PI / 3) }))];
  const seuls = [{ x: 50, y: -50 }, { x: -60, y: 40 }, { x: 20, y: 70 }], v = () => vue({ rayonPx: 220, w: 1000, h: 1200, cx: 500, cy: 600 });
  for (const calibre of [9, 0]) {
    const { A } = analyser(v(), { impacts: [...rosace, ...seuls], teinteTrou: NOIR, encre: ENCRE }, calibre), dedans = A.impacts.filter((i) => Math.hypot(i.x - centre.x, i.y - centre.y) <= 14);
    assert.ok(dedans.length >= 5 && dedans.length <= 8, `calibre ${calibre || 'inconnu'} : ${dedans.length} impacts dans le groupement de 7 balles`);
    assert.ok(dedans.every((i) => i.doute), 'les impacts d\'un groupement sont à vérifier');
    for (const q of seuls) assert.ok(plusProche(A.impacts, q) < 1, `trou seul ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
    assert.equal(A.impacts.length, dedans.length + 3, 'rien d\'autre n\'est proposé');
  }
  // Seul sur le carton, sans trou rond pour comparer : la taille indiquée sert de repère.
  const seul = analyser(v(), { impacts: rosace, teinteTrou: NOIR, encre: ENCRE }, 9).A;
  assert.ok(seul.impacts.length >= 5 && seul.impacts.length <= 8, `groupement seul sur le carton, « 9 mm » : ${seul.impacts.length} impacts pour 7 balles`);
  // Un trou rond à peine plus grand que les autres (13 mm pour 9) reste un seul impact, à vérifier.
  const gros = analyser(v(), { impacts: [{ ...centre, diametre: 13 }, ...seuls], teinteTrou: NOIR, encre: ENCRE }, 9).A;
  assert.equal(gros.impacts.length, 4, `trou rond de 13 mm et trois trous de 9 mm : ${gros.impacts.length} impacts`);
  assert.ok(gros.impacts.find((i) => Math.hypot(i.x - centre.x, i.y - centre.y) < 1).doute, 'le trou plus grand que les autres est à vérifier');
});

test('fond sombre, taille non indiquée : un amas seul sur le carton donne un impact par trou (contre-essai de la 1.0 bêta 8, B8-6)', () => {
  // Rien d'autre sur le carton pour mesurer un trou : la largeur de l'amas le dit. Avant, la taille par défaut (5,6 mm) comptait chaque trou deux fois.
  for (const n of [1, 2, 3, 4]) {
    const impacts = Array.from({ length: n }, (_, k) => ({ x: -30 + 8 * k, y: 20, teinte: NOIR, lisere: { mm: 1.5, teinte: [150, 160, 120] } }));
    const { A } = analyser(vue({ rayonPx: 150 }), { impacts, encre: ENCRE }, 0);
    assert.equal(A.impacts.length, n, `${n} trou(s) de 9 mm en ligne, centres à 8 mm, sans taille : ${A.impacts.length} impacts`);
    for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1.5, `trou ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
    assert.ok(A.impacts.every((i) => i.doute), 'sans aucune taille connue, tout impact est à vérifier : l\'écran demande alors la taille des trous');
  }
});

test('fond sombre, taille non indiquée : un groupement seul sur le carton n\'est jamais compté pour un seul impact sans le dire (second contrôle de la 1.0 bêta 8, S2-1)', () => {
  const ourle = { mm: 1.5, teinte: [150, 160, 120] }, c = { x: -20, y: -10 }, sombre = (q, diametre) => ({ ...q, teinte: NOIR, lisere: ourle, ...(diametre ? { diametre } : {}) });
  // Sept balles de 9 mm en rosace : un trou rond de 23 mm, plus gros qu'aucune balle. Rien ne dit la taille d'un trou : la taille
  // par défaut sert, et le compte est trop haut plutôt que trop bas. Tout est à vérifier.
  const rosace = [c, ...[0, 1, 2, 3, 4, 5].map((k) => ({ x: c.x + 7 * Math.cos(k * Math.PI / 3), y: c.y + 7 * Math.sin(k * Math.PI / 3) }))].map((q) => sombre(q));
  const R = analyser(vue({ rayonPx: 150 }), { impacts: rosace, encre: ENCRE }, 0).A;
  assert.ok(R.impacts.length >= 7 && R.impacts.length <= 15, `rosace de 7 balles seule, sans taille : ${R.impacts.length} impacts (attendu : 7 à 15, surtout pas 1)`);
  assert.ok(R.impacts.every((i) => i.doute), 'tous à vérifier');
  // Avec un trou seul à côté, la taille se lit sur lui : le compte redevient serré.
  const avecUn = analyser(vue({ rayonPx: 150 }), { impacts: [...rosace, sombre({ x: 50, y: -50 })], encre: ENCRE }, 0).A;
  assert.ok(avecUn.impacts.length >= 6 && avecUn.impacts.length <= 9, `rosace et un trou seul, sans taille : ${avecUn.impacts.length} impacts pour 8 balles`);
  // Trois plombs de 5,6 mm en triangle, seuls : la taille par défaut est la leur, le compte est juste.
  const trois = [0, 1, 2].map((k) => sombre({ x: c.x + 2.9 * Math.cos(k * 2 * Math.PI / 3 + 0.3), y: c.y + 2.9 * Math.sin(k * 2 * Math.PI / 3 + 0.3) }, 5.6));
  const T = analyser(vue({ rayonPx: 150 }), { impacts: trois, encre: ENCRE }, 0).A;
  assert.equal(T.impacts.length, 3, `trois plombs de 5,6 mm en triangle (côté de 5 mm), seuls, sans taille : ${T.impacts.length} impacts`);
  // Quatre plombs en carré serré ne font qu'un trou rond, de la taille d'une grosse balle : un impact, mais à vérifier.
  const quatre = [0, 1, 2, 3].map((k) => sombre({ x: c.x + 2.83 * Math.cos(k * Math.PI / 2 + 0.3), y: c.y + 2.83 * Math.sin(k * Math.PI / 2 + 0.3) }, 5.6));
  const Q = analyser(vue({ rayonPx: 150 }), { impacts: quatre, encre: ENCRE }, 0).A;
  assert.ok(Q.impacts.length >= 1 && Q.impacts.every((i) => i.doute), `quatre plombs en carré serré, seuls, sans taille : ${Q.impacts.length} impact(s), à vérifier attendu`);
  const avecTaille = analyser(vue({ rayonPx: 150 }), { impacts: quatre, encre: ENCRE }, 5.6).A.impacts.length;
  assert.ok(avecTaille >= 3 && avecTaille <= 4, `avec « 5,6 mm » indiqué, le même carré : ${avecTaille} impacts pour 4 plombs`);
});

test('fond sombre : un noyau plus grand que les autres est le candidat au doublé, avec les deux bouts où poser les balles', () => {
  const impacts = [trouDechire(-30, -20), trouDechire(45, 30), trouDechire(0, 60), trouDechire(-60, 35), trouDechire(30, -50), trouDechire(-20, 30, 8.6)];
  const { A } = analyser(vue({ rayonPx: 220, w: 1000, h: 1200, cx: 500, cy: 600 }), { impacts, encre: ENCRE }, 9);
  assert.equal(A.impacts.length, 6);
  const c = A.candidats[0];
  assert.ok(c && Math.hypot(c.cx + 20, c.cy - 30) < 1.2, `premier candidat : ${JSON.stringify(c)}`);
  assert.ok(c.x2 != null && Math.hypot(c.x - c.x2, c.y - c.y2) > 2 && Math.hypot((c.x + c.x2) / 2 - c.cx, (c.y + c.y2) / 2 - c.cy) < 1, 'les deux bouts sont de part et d\'autre de l\'impact posé');
  assert.ok(c.exces > 0.3 && c.portee > 0 && Number.isFinite(c.bx) && c.rang === 0);
});

// --- Cible dont le rond noir va jusqu'à la dernière zone, et reconnaissance de la cible photographiée ---------------------

const CATALOGUE = JSON.parse(readFileSync(new URL('../../app/donnees/cibles.json', import.meta.url), 'utf8')).cibles.filter((c) => c.version === 'V1' && c.famille === 'zones');
const cible = (id) => CATALOGUE.find((c) => c.id === id);
// Carton au-delà de la dernière zone, en mm : ordre de grandeur des cartons réels (non mesuré sur de vrais cartons).
const MARGE = { 'carabine-10m': 17, 'pistolet-10m': 7, c50: 12, 'pistolet-vitesse-25m': 25, 'carabine-50m': 22, 'carabine-300m': 150, 'c200-50': 60 };
// Photo de synthèse d'une cible du catalogue : rond noir de rayonPx à l'image quel que soit le carton, traits d'anneaux à l'échelle.
function photoDe(id, options = {}, { rayonPx = 150, biais = [0, 0], w = 900, h = 1100 } = {}) {
  const modele = cible(id), rv = modele.visuel_mm / 2;
  const v = { w, h, T: transformation([rv, 0, 0, 0, rv, 0, biais[0], biais[1]], w / 2, h === 1100 ? 540 : h / 2, rayonPx) };
  const rgba = photoSynthetique(v, { modele, traitMm: 0.7 * modele.visuel_mm / 200, margeMm: MARGE[id], ...options });
  return { v, modele, rgba, g: versGris(rgba) };
}

test('cible toute noire (pistolet vitesse 25 m) : l\'écart sombre / clair se lit sur la marge du carton, les trous sont proposés', () => {
  const impacts = [{ x: -60, y: -40 }, { x: 90, y: 50 }, { x: 0, y: 130 }];
  const { v, modele, rgba, g } = photoDe('pistolet-vitesse-25m', { impacts, trouMm: 9 }, { rayonPx: 330 });
  const c = trouver(g, v.w, v.h, modele);
  assert.equal(c.trouve, true, `cible non trouvée : ${c.raison}`);
  const R = redresser(g, v.w, v.h, c, modele), A = analyserPhoto(rgba, v.w, v.h, R.transformation, modele, { calibreMm: 9 });
  assert.equal(R.redresse, false, 'aucun anneau hors du rond noir : pas de redressement');
  assert.ok(A.infos.contraste > 30, `écart sombre / clair : ${A.infos.contraste}`);
  assert.equal(A.impacts.length, 3, `impacts proposés : ${A.impacts.length}`);
  for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 2.5, `impact ${q.x},${q.y} à ${plusProche(A.impacts, q).toFixed(2)} mm`);
});

test('reconnaître la cible : chaque cible à anneaux du catalogue est reconnue sur sa propre photo', () => {
  for (const id of ['carabine-10m', 'pistolet-10m', 'c50', 'carabine-50m', 'carabine-300m', 'c200-50']) {
    for (const rayonPx of id === 'carabine-300m' ? [150, 250] : [110, 220]) for (const biais of [[0, 0], [0.03, 0.02]]) {
      const { v, g } = photoDe(id, {}, { rayonPx, biais }), visuel = trouverVisuel(g, v.w, v.h, { ovaliteMax: 1.3 });
      assert.equal(visuel.trouve, true, `${id} : rond noir non trouvé (${visuel.raison})`);
      const r = reconnaitre(g, v.w, v.h, visuel, CATALOGUE);
      assert.equal(r.meilleur, id, `${id}, rond de ${rayonPx} px, biais ${biais} : reconnue comme ${r.meilleur} — ${JSON.stringify(r.essais)}`);
    }
  }
});

test('reconnaître la cible : un modèle dont un anneau attendu dans le cadre manque est écarté, même si le reste colle', () => {
  // La carabine 300 m a les mêmes proportions que la carabine 10 m sur ses trois premiers anneaux, et un quatrième en plus :
  // sur la photo d'une carabine 10 m, ce quatrième anneau tombe sur le carton nu.
  const { v, g } = photoDe('carabine-10m', {}, { rayonPx: 110 }), visuel = trouverVisuel(g, v.w, v.h);
  const r = reconnaitre(g, v.w, v.h, visuel, CATALOGUE), grande = r.essais.find((e) => e.id === 'carabine-300m');
  assert.equal(grande.redresse, true, 'le cas n\'est intéressant que si la photo se redresse aussi avec ce modèle');
  assert.ok(grande.cercles < grande.attendus && !grande.colle, JSON.stringify(grande));
  assert.equal(r.meilleur, 'carabine-10m');
});

test('reconnaître la cible : cadrée de près, une cible qui ne montre plus que 3 cercles n\'est pas écartée au profit d\'un carton voisin', () => {
  // Contre-essai de la 1.0 bêta 7 (B7-3) : carabine 300 m, cadre arrêté à 1,09 rayon du noir. Le modèle 300 m colle cinq fois
  // mieux mais ne lit que 3 cercles ; la carabine 10 m, mêmes proportions, en lit 4 et était désignée.
  // (Le cadre 900 x 1200 du contre-essai, rond de 413, est à la limite du repérage du rond noir : il n'est pas repris ici.)
  for (const [w, h, rayonPx] of [[900, 1100, 390], [1200, 900, 414]]) {
    const { v, g } = photoDe('carabine-300m', {}, { rayonPx, w, h }), visuel = trouverVisuel(g, v.w, v.h, { ovaliteMax: 1.3 });
    assert.equal(visuel.trouve, true, `rond noir non trouvé (${visuel.raison})`);
    const r = reconnaitre(g, v.w, v.h, visuel, CATALOGUE), vraie = r.essais.find((e) => e.id === 'carabine-300m'), voisine = r.essais.find((e) => e.id === 'carabine-10m');
    assert.ok(vraie.colle && vraie.cercles === 3 && voisine.colle && voisine.ecartPx > 3 * vraie.ecartPx, `le cas doit rester celui du contre-essai : ${JSON.stringify(r.essais)}`);
    assert.equal(r.meilleur, null, `${w} x ${h}, rond de ${rayonPx} : ${r.meilleur} désignée`);
  }
});

test('reconnaître la cible : sur toutes les cibles du catalogue et 24 cadrages, jamais une autre cible que la vraie n\'est désignée', () => {
  let justes = 0, rien = 0;
  for (const m of CATALOGUE) for (const [w, h] of [[900, 1200], [1200, 900]]) for (const part of [0.5, 0.7, 0.87, 0.92]) {
    if (m.id === 'pistolet-vitesse-25m' && part > 0.8) continue;
    const { v, g } = photoDe(m.id, {}, { rayonPx: Math.round(part * 450), w, h }), visuel = trouverVisuel(g, v.w, v.h, { ovaliteMax: 1.3 });
    if (!visuel.trouve) continue;
    const r = reconnaitre(g, v.w, v.h, visuel, CATALOGUE);
    assert.ok(r.meilleur === null || r.meilleur === m.id, `${m.id}, ${w} x ${h}, part ${part} : ${r.meilleur} désignée — ${JSON.stringify(r.essais)}`);
    if (r.meilleur) justes++; else rien++;
  }
  assert.ok(justes >= 20, `la reconnaissance doit encore désigner la vraie cible dans la plupart des cadrages : ${justes} fois, rien ${rien} fois`);
});

test('reconnaître la cible : une cible sans anneau hors du rond noir, ou des anneaux illisibles, ne désigne rien', () => {
  const a = photoDe('pistolet-vitesse-25m', {}, { rayonPx: 250 }), va = trouverVisuel(a.g, a.v.w, a.v.h);
  assert.equal(va.trouve, true);
  assert.equal(reconnaitre(a.g, a.v.w, a.v.h, va, CATALOGUE).meilleur, null, 'cible toute noire : aucune autre cible ne doit être désignée');
  const b = photoDe('c50', { traitMm: 0 }), vb = trouverVisuel(b.g, b.v.w, b.v.h);     // anneaux non imprimés
  assert.equal(reconnaitre(b.g, b.v.w, b.v.h, vb, CATALOGUE).meilleur, null, 'sans anneaux lisibles, rien ne doit être désigné');
});

test('reconnaître la cible : la réponse ne dépend pas de la cible choisie, et donne l\'écart de chaque modèle en pixels', () => {
  const { v, g } = photoDe('c50', { impacts: [{ x: -40, y: -30 }, { x: 35, y: -55 }] }), visuel = trouverVisuel(g, v.w, v.h);
  const r = reconnaitre(g, v.w, v.h, { ...visuel, ...trouver(g, v.w, v.h, cible('pistolet-10m')) }, CATALOGUE);
  assert.equal(r.meilleur, 'c50');
  const c50 = r.essais.find((e) => e.id === 'c50'), vitesse = r.essais.find((e) => e.id === 'pistolet-vitesse-25m');
  assert.ok(c50.redresse && c50.colle && c50.ecartPx < 1 && c50.cercles === 7 && c50.attendus === 7, JSON.stringify(c50));
  assert.ok(!vitesse.redresse && vitesse.ecartPx === null, JSON.stringify(vitesse));
});

// --- Catalogue : la carabine 100 m est la C200 à 50 % du TAR (1.0 bêta 8) -------------------------------------------------
const FICHIER = JSON.parse(readFileSync(new URL('../../app/donnees/cibles.json', import.meta.url), 'utf8'));

test('catalogue : la carabine 100 m est la C200 à 50 %, avec le rond noir sur les zones 6 à 10 ; la carabine 300 m reste décrite mais sort du choix', () => {
  const c100 = FICHIER.cibles.find((c) => c.id === 'c200-50'), c200 = FICHIER.cibles.find((c) => c.id === 'c200'), c300 = FICHIER.cibles.find((c) => c.id === 'carabine-300m');
  assert.match(c100.nom, /Carabine 100 m/); assert.match(c100.nom, /C200/);
  assert.equal(c100.version, 'V1'); assert.equal(c100.famille, 'zones'); assert.equal(c100.choix === false, false, 'la carabine 100 m est proposée');
  // Le règlement donne dix zones de 40 à 400 mm ; la C200 entière a les mêmes, en double.
  assert.deepEqual(c100.zones.map((z) => z.diametre_mm), [40, 80, 120, 160, 200, 240, 280, 320, 360, 400]);
  assert.deepEqual(c100.zones.map((z) => z.valeur), [10, 9, 8, 7, 6, 5, 4, 3, 2, 1]);
  assert.deepEqual(c200.zones.map((z) => z.diametre_mm), c100.zones.map((z) => 2 * z.diametre_mm));
  // Le rond noir est celui de la zone 6 : la moitié du dernier anneau.
  assert.equal(c100.visuel_mm, c100.zones.find((z) => z.valeur === 6).diametre_mm); assert.equal(c100.visuel_mm, 200);
  assert.equal(c100.officielle, false, 'des dimensions, pas une homologation');
  assert.equal(c300.choix, false, 'la carabine 300 m n\'est plus proposée');
  assert.equal(c300.version === 'V1' && c300.visuel_mm === 600 && c300.zones.length === 10, true, 'ses dimensions restent là pour les séries déjà gardées');
  const proposees = FICHIER.cibles.filter((c) => c.version === 'V1' && c.famille === 'zones' && c.choix !== false).map((c) => c.id);
  assert.deepEqual(proposees, ['carabine-10m', 'pistolet-10m', 'c50', 'pistolet-vitesse-25m', 'carabine-50m', 'c200-50']);
});

test('reconnaître la cible : la C200 à 50 % et la C50 ont le même rond noir de 200 mm, leurs anneaux les départagent', () => {
  for (const [vraie, autre] of [['c200-50', 'c50'], ['c50', 'c200-50']]) {
    for (const biais of [[0, 0], [0.03, 0.02]]) {
      const { v, g } = photoDe(vraie, {}, { biais }), visuel = trouverVisuel(g, v.w, v.h, { ovaliteMax: 1.3 });
      const r = reconnaitre(g, v.w, v.h, visuel, CATALOGUE);
      assert.equal(r.meilleur, vraie, `photo de ${vraie}, biais ${biais} : ${r.meilleur} reconnue — ${JSON.stringify(r.essais.filter((e) => e.id === vraie || e.id === autre))}`);
    }
  }
});

test('limite connue : un trou de la même teinte que l\'encre n\'est pas vu ; rien n\'est inventé', () => {
  const { A } = analyser(vue(), { impacts: [{ x: 30, y: -40 }, { x: -50, y: 20 }], teinteTrou: [40, 40, 42] }, 9);
  assert.equal(A.impacts.length, 0);
});

test('cible neuve : aucun impact proposé (anneaux et traits ne comptent pas)', () => {
  const { A } = analyser(vue({ biais: [0.03, -0.02] }), {}, 9);
  assert.equal(A.impacts.length, 0, `impacts proposés sur une cible neuve : ${A.impacts.length}`);
});

test('pastille de couleur au centre : reconnue, son point central n\'est pas un impact, un trou dedans est vu', () => {
  const impacts = [{ x: 9, y: -8 }, { x: -45, y: 30 }];
  const { A } = analyser(vue(), { impacts, pastille: { rayon: 20 } }, 9);
  assert.equal(A.infos.pastille, true);
  assert.equal(A.impacts.length, 2, `impacts proposés : ${A.impacts.length}`);
  for (const q of impacts) assert.ok(plusProche(A.impacts, q) < 1.2);
});

test('photo prise de côté (rond ovale de 12 %) : refusée comme « de travers », pas comme « floue »', () => {
  const v = vue({ ecrase: 1.12 }), g = versGris(photoSynthetique(v, { impacts: [{ x: 20, y: 20 }] })), c = trouver(g, v.w, v.h, C50, { ovaliteMax: 1.3 });
  assert.equal(c.trouve, false); assert.equal(c.raison, 'de-travers');
});

test('petite pastille (24 mm) avec un gros point central (8 mm) : le point n\'est pas proposé comme impact', () => {
  const { A } = analyser(vue(), { impacts: [{ x: -45, y: 30 }], pastille: { rayon: 12, point: 4 } }, 9);
  assert.equal(A.infos.pastille, true);
  assert.equal(A.impacts.length, 1, `impacts proposés : ${JSON.stringify(A.impacts)}`);
  assert.ok(plusProche(A.impacts, { x: -45, y: 30 }) < 1.2);
});

test('calibre inconnu : la taille des trous est estimée et les trous séparés sont trouvés', () => {
  const impacts = [{ x: -40, y: -30 }, { x: 35, y: -55 }, { x: 60, y: 20 }, { x: -70, y: 45 }, { x: 10, y: 80 }];
  const { A } = analyser(vue(), { impacts, trouMm: 5.6 });
  assert.equal(A.infos.calibreConnu, false);
  assert.ok(Math.abs(A.infos.trouHabituelMm - 5.6) < 1, `taille estimée : ${A.infos.trouHabituelMm}`);
  assert.equal(A.impacts.length, 5);
});

test('aide au pointage : un toucher à 3 mm d\'un trou est ramené sur son centre ; loin de tout trou, rien', () => {
  const { A } = analyser(vue(), { impacts: [{ x: 30, y: -40 }] }, 9);
  const a = accrocher(A.aide, 32.5, -38.5);
  assert.ok(a && Math.hypot(a.x - 30, a.y + 40) < 0.8, JSON.stringify(a));
  assert.equal(accrocher(A.aide, -80, 80), null);
});


// --- 1.0 bêta 11 : l'appli dit quand elle voit mal les trous ; grande photo analysée en grand
test('photo mal vue : petits trous vus ET rien de clair derrière, sinon non', () => {
  assert.equal(malVue({ fondSombre: true, trouVuMm: 6.1 }), true, 'la cible réelle du 1er janvier 2027, dans l\'appli');
  assert.equal(malVue({ fondSombre: true, trouVuMm: 7.7 }), false, 'fond sombre, trous de 9 mm : bien vus');
  assert.equal(malVue({ fondSombre: false, trouVuMm: 5.8 }), false, 'petits trous, du clair derrière : pas d\'alerte');
  assert.equal(malVue({ fondSombre: false, trouVuMm: 5.8 }, 5.6), false, 'même avec une petite taille indiquée');
  assert.equal(malVue({ fondSombre: true, trouVuMm: PETIT_TROU_MM }), true, 'la limite est comprise');
  assert.equal(malVue({ fondSombre: true, trouVuMm: PETIT_TROU_MM + 0.1 }), false);
  assert.equal(PETIT_TROU_MM, 6.9, 'limite écrite dans la preuve de test');
});

test('photo mal vue : sans taille indiquée ni taille vue, pas d\'alerte (contre-essai B11-1)', () => {
  assert.equal(malVue({ fondSombre: true, trouVuMm: null, trouHabituelMm: 5.6 }), false, 'un ou deux trous : la taille par défaut de l\'analyse ne compte pas');
  assert.equal(malVue({ fondSombre: true, trouVuMm: 0 }), false);
  assert.equal(malVue(null), false); assert.equal(malVue(undefined, 5.6), false); assert.equal(malVue({}), false);
});

test('photo mal vue : la taille indiquée par le tireur compte, sauf si ce que l\'analyse voit la contredit', () => {
  assert.equal(malVue({ fondSombre: true, trouVuMm: null }, 5.6), true, 'deux trous, .22 indiqué : petits');
  assert.equal(malVue({ fondSombre: true, trouVuMm: null }, 4.5), true);
  assert.equal(malVue({ fondSombre: true, trouVuMm: null }, 9), false, 'deux trous, 9 mm indiqué : pas petits');
  assert.equal(malVue({ fondSombre: true, trouVuMm: null }, 7.65), false);
  assert.equal(malVue({ fondSombre: true, trouVuMm: 7.5 }, 5.6), true, 'bord déchiré compté dans la taille vue, .22 indiqué (contre-essai B11-2)');
  assert.equal(malVue({ fondSombre: true, trouVuMm: 7.5 }), false, 'la même sans taille indiquée : limite connue');
  assert.equal(malVue({ fondSombre: true, trouVuMm: 9.2, tailleDouteuse: true }, 5.6), false, 'gros trous vus, .22 indiqué à tort : pas d\'alerte');
  assert.equal(malVue({ fondSombre: true, trouVuMm: 5.4, tailleDouteuse: true }, 9), true, 'petits trous vus, 9 mm indiqué à tort : alerte');
  assert.equal(malVue({ fondSombre: true, trouVuMm: 5.4 }, 9), true);
});

test('photo mal vue : une vraie analyse de petits trous sombres la déclenche, la même en 9 mm non', () => {
  const lisere = { mm: 1.4, teinte: [150, 158, 120] }, ou = [{ x: -40, y: -30 }, { x: 35, y: -55 }, { x: 60, y: 20 }, { x: -70, y: 45 }, { x: 10, y: 80 }, { x: -20, y: 15 }];
  const analyse = (trouMm) => { const v = vue(), rgba = photoSynthetique(v, { impacts: ou.map((q) => ({ ...q, teinte: [14, 13, 12], lisere })), encre: [62, 62, 64], trouMm }), gris = versGris(rgba);
    return analyserPhoto(rgba, v.w, v.h, redresser(gris, v.w, v.h, trouver(gris, v.w, v.h, C50), C50).transformation, C50); };
  const petits = analyse(5.6), gros = analyse(9);
  assert.equal(petits.infos.fondSombre, true); assert.ok(petits.infos.trouVuMm <= PETIT_TROU_MM, `trous vus de ${petits.infos.trouVuMm} mm`);
  assert.equal(malVue(petits.infos), true);
  assert.equal(gros.infos.fondSombre, true); assert.ok(gros.infos.trouVuMm > PETIT_TROU_MM, `trous vus de ${gros.infos.trouVuMm} mm`);
  assert.equal(malVue(gros.infos), false);
});

test('taille de la photo analysée : 2600 points de grand côté, et le banc d\'essai des vraies photos prend la même', () => {
  assert.equal(COTE_PHOTO, 2600);
  assert.equal(COTE_MAX, COTE_PHOTO);
});
