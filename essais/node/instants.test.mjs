// Le comptage en direct ne doit pas dépendre de l'instant du coup par rapport aux images analysées.
// Défaut D94 : un trou au contact d'un trait de la cible, ou un trait seul, pouvait faire compter un impact de plus
// selon le moment du coup. Vu d'abord dans l'essai navigateur F28 (deux fenêtres), puis rejoué ici sans navigateur.
import test from 'node:test';
import assert from 'node:assert/strict';
import { CIBLES, jouerSerie, jouerPassage, SANS_CONTROLE_TRAITS } from '../banc-instants.mjs';
import { Seance } from '../../app/js/vision/seance.js';
import { simulateurPour } from '../../app/js/vision/scene.js';
import { PARAMS_DEFAUT } from '../../app/js/vision/detecteur.js';

const cible = (id) => CIBLES.find((c) => c.id === id);

test('instant du coup : le passage de l\'essai F28 qui comptait 6 impacts pour 5 tirs en compte 5 (défaut D94)', () => {
  // Tir simulé de l'appli, cible C50, graine 7 : le 4e coup part 120 ms après l'image 34, le 5e après l'image 40.
  const passage = { coups: [11, 17, 23, 34, 40], fin: 48 };
  for (const phase of [13.7, 15.7, 16.7]) {
    const r = jouerPassage(cible('c50'), 7, { ...passage, phase });
    assert.deepEqual([r.reels, r.comptes], [5, 5], `première image à ${phase} ms : ${r.comptes} impacts comptés pour ${r.reels} tirs`);
  }
  // Témoin : sans le contrôle sur les traits, le même passage compte bien un impact de trop. Sinon cet essai ne prouverait rien.
  const temoin = jouerPassage(cible('c50'), 7, { ...passage, phase: 15.7, options: SANS_CONTROLE_TRAITS });
  assert.deepEqual([temoin.reels, temoin.comptes], [5, 6], `témoin : ${temoin.comptes} impacts comptés pour ${temoin.reels} tirs, 6 attendus`);
});

test('instants quelconques : les 4 séries du banc sur la C50 qui comptaient des impacts en trop sont exactes (défaut D94)', () => {
  for (const graine of [80, 88, 96, 120]) {
    const r = jouerSerie(cible('c50'), graine);
    assert.deepEqual([r.reels, r.manques, r.faux], [10, 0, 0], `C50, tirage ${graine} : ${r.manques} manqué(s), ${r.faux} en trop sur ${r.reels}`);
    const temoin = jouerSerie(cible('c50'), graine, { options: SANS_CONTROLE_TRAITS });
    assert.ok(temoin.faux >= 1 && temoin.manques === 0, `témoin C50, tirage ${graine} : ${temoin.faux} en trop, au moins 1 attendu`);
  }
});

test('petits trous : sous 6 points d\'image de large, la règle des taches sur un trait ne joue pas (constat I1 du contre-essai de la 1.0 bêta 6)', () => {
  // Cible pistolet vitesse 25 m à l'échelle du tir simulé : trous de 4,3 points d'image. Graine 9 : le premier tir tombe sur un trait.
  // Appliquée à d'aussi petits trous, la règle manquait ce tir à certains instants, alors que le détecteur d'avant le comptait.
  const m = cible('pistolet-vitesse-25m');
  for (const [k, phase] of [[12, 80], [13, 60], [14, 100]]) {
    const passage = { phase, coups: [k], fin: k + 16 };
    const r = jouerPassage(m, 9, passage), avant = jouerPassage(m, 9, { ...passage, options: SANS_CONTROLE_TRAITS });
    assert.deepEqual([r.reels, r.comptes, avant.comptes], [1, 1, 1], `coup pendant l'image ${k}, première image à ${phase} ms : ${r.comptes} compté, ${avant.comptes} avec le détecteur d'avant`);
    // Témoin : la règle forcée sur ces petits trous manque bien le tir. Sinon cet essai ne prouverait rien.
    const forcee = jouerPassage(m, 9, { ...passage, options: { detecteur: { traitTrouMinPx: 0 } } });
    assert.equal(forcee.comptes, 0, `témoin, coup pendant l'image ${k} : règle forcée, ${forcee.comptes} compté, 0 attendu`);
  }
  // Sur cette cible, tout se passe donc comme avant la règle, y compris l'impact en trop connu du tirage 6.
  const s6 = jouerSerie(m, 6), s6avant = jouerSerie(m, 6, { options: SANS_CONTROLE_TRAITS });
  assert.deepEqual([s6.manques, s6.faux], [s6avant.manques, s6avant.faux], 'pistolet vitesse 25 m, tirage 6 : même résultat qu\'avant la règle');
  assert.deepEqual(s6.impacts.map((i) => [i.x, i.y]), s6avant.impacts.map((i) => [i.x, i.y]), 'pistolet vitesse 25 m, tirage 6 : mêmes impacts qu\'avant la règle');
});

test('largeur attendue d\'un trou : la séance l\'annonce au détecteur une fois la cible trouvée', () => {
  const largeur = (id) => {
    const m = cible(id), sim = simulateurPour(m, { cote: 480, simu: { centre: { x: 252, y: 232 }, graine: 3 } }), seance = new Seance(480, 480, m);
    for (let k = 0; k < 30 && seance.etat !== 'compte'; k++) seance.traiter(sim.image(k * 125), k * 125);
    assert.equal(seance.etat, 'compte', `${id} : le comptage n'a pas démarré`);
    return seance.detecteur.largeurTrouPx;
  };
  const c50 = largeur('c50'), pv = largeur('pistolet-vitesse-25m');
  assert.ok(c50 > 6.5 && c50 < 7.5, `C50 : ${c50} points d'image, 7 attendus (5,6 mm à 0,8 mm par point)`);
  assert.ok(pv > 4 && pv < 4.7, `pistolet vitesse 25 m : ${pv} points d'image, 4,3 attendus`);
});

test('instants quelconques : 12 séries de plus, deux par cible à zones, sans tir manqué ni en trop', () => {
  for (const m of CIBLES) {
    for (const graine of [1001, 1002]) {
      const r = jouerSerie(m, graine);
      assert.ok(r.lance && r.reels > 0, `${m.id}, tirage ${graine} : la série n'a pas démarré`);
      assert.deepEqual([r.manques, r.faux], [0, 0], `${m.id}, tirage ${graine} : ${r.manques} manqué(s), ${r.faux} en trop sur ${r.reels}`);
    }
  }
});

test('seuil de taille : sur les sept cibles du banc, la règle joue ou non de la même façon avec le calibre des trous simulés et avec le calibre par défaut', () => {
  // L'appli annonce au comptage le calibre des trous simulés (essai sans caméra) ; le banc, lui, laisse le calibre par défaut.
  // Tant que les deux tombent du même côté du seuil, les comptes du banc valent pour l'appli.
  const cotes = CIBLES.map((m) => {
    const o = simulateurPour(m, { cote: 480 }).o;
    return [m.id, o.calibreMm / o.mmParPixel >= PARAMS_DEFAUT.traitTrouMinPx, 5.6 / o.mmParPixel >= PARAMS_DEFAUT.traitTrouMinPx];
  });
  assert.equal(cotes.length, 7);
  for (const [id, reel, defaut] of cotes) assert.equal(reel, defaut, `${id} : règle ${reel ? 'active' : 'coupée'} avec les trous simulés, ${defaut ? 'active' : 'coupée'} avec le calibre par défaut`);
  assert.deepEqual(cotes.filter(([, reel]) => !reel).map(([id]) => id).sort(), ['carabine-300m', 'pistolet-vitesse-25m']);
});
