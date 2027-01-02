// Tests du minuteur : lecture des durées, programmes libres, épreuves du TAR comparées au règlement, score, déroulement.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as M from '../../app/js/minuteur.js';

const lire = (f) => JSON.parse(readFileSync(new URL(`../../app/donnees/${f}`, import.meta.url), 'utf8'));
const cibles = lire('cibles.json').cibles, tar = lire('epreuves-tar.json');
const epreuve = (id) => tar.epreuves.find((e) => e.id === id);
const libre = (plus = {}) => ({ ...M.programmeNeuf(), nom: 'Mon programme', ...plus });

test('durées : « 20 », « 1:30 », « 1m30 » sont comprises ; le reste est refusé', () => {
  assert.equal(M.lireDuree('20'), 20);
  assert.equal(M.lireDuree(' 90 '), 90);
  assert.equal(M.lireDuree('1:30'), 90);
  assert.equal(M.lireDuree('0:45'), 45);
  assert.equal(M.lireDuree('1m30'), 90);
  assert.equal(M.lireDuree('7min00'), 420);
  for (const faux of ['', 'abc', '1:5', '1:75', '-5', '1:30:00', '2,5', '1.30', '1,30']) assert.ok(Number.isNaN(M.lireDuree(faux)), `« ${faux} » doit être refusé`);
  assert.equal(M.lireDuree('60:00'), 3600);
  // Les heures ne se saisissent pas : « 1h30 » ne doit pas devenir une minute trente (contre-essai de la 1.0 bêta 5).
  for (const heure of ['1h30', '1 h 30', '2h', '1h', '0h45']) assert.ok(Number.isNaN(M.lireDuree(heure)), `« ${heure} » doit être refusé`);
});

test('durées écrites : « 20 s », « 1 min », « 1 min 35 s » ; temps restant au dixième sous dix secondes', () => {
  assert.equal(M.ecrireDuree(20), '20 s');
  assert.equal(M.ecrireDuree(60), '1 min');
  assert.equal(M.ecrireDuree(95), '1 min 35 s');
  assert.equal(M.ecrireDuree(420), '7 min');
  assert.equal(M.ecrireReste(300000), '5:00');
  assert.equal(M.ecrireReste(299001), '5:00');
  assert.equal(M.ecrireReste(60000), '1:00');
  assert.equal(M.ecrireReste(10000), '0:10');
  assert.equal(M.ecrireReste(9999), '10,0');
  assert.equal(M.ecrireReste(7400), '7,4');
  assert.equal(M.ecrireReste(0), '0,0');
  assert.equal(M.ecrireReste(-50), '0,0');
});

test('programme libre : celui qui est proposé est bon dès qu\'il a un nom ; chaque champ faux est signalé', () => {
  assert.deepEqual(M.verifierProgramme(libre()), []);
  const champs = (p) => M.verifierProgramme(p).map((x) => x.champ);
  assert.deepEqual(champs(M.programmeNeuf()), ['nom']);
  assert.deepEqual(champs(libre({ nom: 'x'.repeat(41) })), ['nom']);
  assert.deepEqual(champs(libre({ tours: 0 })), ['tours']);
  assert.deepEqual(champs(libre({ tours: 51 })), ['tours']);
  assert.deepEqual(champs(libre({ tours: 2.5 })), ['tours']);
  assert.deepEqual(champs(libre({ depart: { mode: 'fixe', s: 0 } })), ['depart']);
  assert.deepEqual(champs(libre({ depart: { mode: 'hasard', s: 5, max_s: 5 } })), ['depart-max']);
  assert.deepEqual(champs(libre({ depart: { mode: 'hasard', s: 5, max_s: 121 } })), ['depart-max']);
  assert.deepEqual(champs(libre({ depart: { mode: 'aucun' } })), []);
  assert.deepEqual(champs(libre({ phases: [] })), ['phases']);
  assert.deepEqual(champs(libre({ phases: Array.from({ length: 31 }, () => ({ nom: 'a', duree_s: 1, tir: true, son: 'aucun' })) })), ['phases']);
  assert.deepEqual(champs(libre({ phases: [{ nom: ' ', duree_s: 0, tir: true, son: 'sirene' }, { nom: 'Tir', duree_s: 3601, tir: true, son: 'son:abc-123' }] })), ['nom-0', 'duree-0', 'son-0', 'duree-1']);
});

test('programme libre : délai de départ, tours, étape finale', () => {
  const fixe = M.deroulerLibre(libre({ tours: 3 }));
  assert.equal(fixe.length, 1 + 3 * 2 + 1);
  assert.deepEqual(fixe.map((x) => [x.mot, x.duree_s, x.tir]).slice(0, 3), [['PRÊT', 5, false], ['TIR', 20, true], ['REPOS', 40, false]]);
  assert.equal(fixe[1].detail, 'Tour 1 sur 3');
  assert.equal(fixe[5].detail, 'Tour 3 sur 3');
  assert.deepEqual([fixe.at(-1).mot, fixe.at(-1).duree_s, fixe.at(-1).attente.type], ['TERMINÉ', null, 'fin']);
  assert.equal(M.dureeProgramme(libre({ tours: 3 })), 180);
  const sans = M.deroulerLibre(libre({ depart: { mode: 'aucun' }, tours: 1 }));
  assert.equal(sans[0].mot, 'TIR');
  assert.equal(sans[0].detail, '');
  for (const [h, attendu] of [[0, 3], [0.5, 5.5], [0.999999, 8]]) {
    const p = M.deroulerLibre(libre({ depart: { mode: 'hasard', s: 3, max_s: 8 } }), () => h)[0];
    assert.equal(p.duree_s, attendu);
    assert.equal(p.cache, true, 'le temps restant d\'un départ au hasard ne se montre pas');
  }
});

// Ce que dit le règlement du TAR, saison 2025-2026 (pages 10, 14, 18, 57 et 62), écrit ici une seconde fois, à la main.
const REGLEMENT = {
  830: { coups: 35, max: 200, gongs: 20, series: [['TIREZ', 180], ['TIREZ', 420], ['ATTENTION', 7, 'TIREZ', 20], ['ATTENTION', 7, 'TIREZ', 20], ['ATTENTION', 7, 'TIREZ', 10], ['ATTENTION', 7, 'TIREZ', 10]], saisies: [null, null, 5, 5, 5, 5], points: 5, rangs: [[25, 5]] },
  832: { coups: 35, max: 200, gongs: 20, series: [['TIREZ', 180], ['TIREZ', 420], ['ATTENTION', 7, 'TIREZ', 20], ['ATTENTION', 7, 'TIREZ', 20], ['ATTENTION', 7, 'TIREZ', 10], ['ATTENTION', 7, 'TIREZ', 10]], saisies: [null, null, 5, 5, 5, 5], points: 5, rangs: [[25, 5]] },
  821: { coups: 50, max: 400, gongs: 40, series: [['ATTENTION', 7, 'TIREZ', 30], ['ATTENTION', 7, 'TIREZ', 30], ['ATTENTION', 7, 'TIREZ', 30], ['ATTENTION', 7, 'TIREZ', 20], ['ATTENTION', 7, 'TIREZ', 20]], saisies: [null, 10, 10, 10, 10], points: 10, rangs: [[25, 5], [50, 5]] },
};

test('épreuves du TAR : trois épreuves livrées, chacune avec sa source et ses pages', () => {
  assert.deepEqual(tar.epreuves.map((e) => e.id).sort(), ['821', '830', '832']);
  assert.match(tar.source, /Règlement TAR FFTir, saison 2025-2026/);
  for (const e of tar.epreuves) assert.ok(Array.isArray(e.pages) && e.pages.length >= 2, `pages de l'épreuve ${e.id}`);
});

for (const [id, r] of Object.entries(REGLEMENT)) {
  test(`épreuve ${id} : déroulement, temps, coups et score conformes au règlement`, () => {
    const ep = epreuve(id), etapes = M.deroulerEpreuve(ep, cibles), T = M.totauxEpreuve(ep, cibles);
    assert.deepEqual([T.coups, T.max, T.gongs], [r.coups, r.max, r.gongs]);
    assert.deepEqual([ep.coups_reglement, ep.score_max_reglement], [r.coups, r.max], 'totaux écrits dans les données');
    // Cinq minutes de préparation, puis pour chaque série : une minute de chargement, « attention » sept secondes s'il y en a, le tir, « stop ».
    const attendu = [['PRÉPARATION', 300, false]];
    for (const s of r.series) {
      attendu.push(['CHARGEZ', 60, false]);
      for (let k = 0; k < s.length; k += 2) attendu.push([s[k], s[k + 1], s[k] === 'TIREZ']);
      attendu.push(['STOP', null, false]);
    }
    assert.deepEqual(etapes.map((x) => [x.mot, x.duree_s, x.tir]), attendu);
    // Vert pendant « tirez », et seulement là.
    assert.ok(etapes.every((x) => x.tir === (x.mot === 'TIREZ')));
    // Après chaque série comptée sur gongs : la saisie des gongs tombés, avec le bon nombre de gongs et de points.
    const stops = etapes.filter((x) => x.mot === 'STOP');
    assert.deepEqual(stops.map((x) => (x.attente.type === 'gongs' ? x.attente.rangs.reduce((n, g) => n + g.nombre, 0) : null)), r.saisies);
    for (const x of stops.filter((y) => y.attente.type === 'gongs')) {
      assert.equal(x.attente.points, r.points);
      assert.deepEqual(x.attente.rangs.map((g) => [g.distance_m, g.nombre]), r.rangs);
    }
    assert.equal(stops.at(-1).attente.derniere, true);
    assert.ok(stops.slice(0, -1).every((x) => !x.attente.derniere));
    // Seules la préparation et le chargement peuvent être passés ; chaque commandement a son son.
    assert.ok(etapes.every((x) => !!x.passable === ['PRÉPARATION', 'CHARGEZ'].includes(x.mot)));
    assert.ok(etapes.filter((x) => x.mot !== 'PRÉPARATION').every((x) => x.son === M.SONS_TAR[x.mot.toLowerCase()]));
  });
}

test('épreuves du TAR : les sons choisis par le tireur remplacent ceux d\'origine, commandement par commandement', () => {
  const etapes = M.deroulerEpreuve(epreuve('830'), cibles, { tirez: 'son:abc', stop: 'aucun' });
  assert.ok(etapes.filter((x) => x.mot === 'TIREZ').every((x) => x.son === 'son:abc'));
  assert.ok(etapes.filter((x) => x.mot === 'STOP').every((x) => x.son === 'aucun'));
  assert.ok(etapes.filter((x) => x.mot === 'CHARGEZ').every((x) => x.son === M.SONS_TAR.chargez));
});

test('score d\'un match : 5 points par gong en 830, 10 en 821, précision sur 100 ; total partiel tant que la précision manque', () => {
  const tous = (n) => Array(n).fill(true), aucun = (n) => Array(n).fill(false);
  const ep = epreuve('830');
  const plein = [2, 2, 3, 3].map((phase, k) => ({ phase, serie: (k % 2) + 1, tombes: tous(5) }));
  assert.deepEqual(M.scoreMatch(ep, cibles, plein, 100), { tombes: 20, gongs: 20, pointsGongs: 100, precision: 100, precisionMax: 100, total: 200, max: 200, complet: true, coups: 35 });
  const s = M.scoreMatch(ep, cibles, [{ phase: 2, serie: 1, tombes: [true, false, true, false, false] }, { phase: 2, serie: 2, tombes: aucun(5) }]);
  assert.deepEqual([s.tombes, s.pointsGongs, s.precision, s.total, s.complet], [2, 10, null, 10, false]);
  assert.equal(M.scoreMatch(ep, cibles, [], 250).precision, 100, 'la précision ne dépasse pas son maximum');
  assert.equal(M.scoreMatch(ep, cibles, [], -3).precision, 0);
  assert.equal(M.scoreMatch(ep, cibles, [], 87.4).total, 87);
  const c = epreuve('821'), sc = M.scoreMatch(c, cibles, [1, 1, 2, 2].map((phase, k) => ({ phase, serie: (k % 2) + 1, tombes: tous(10) })));
  assert.deepEqual([sc.total, sc.max, sc.complet, sc.precisionMax, sc.coups], [400, 400, true, 0, 50]);
  assert.equal(M.scoreMatch(c, cibles, [{ phase: 1, serie: 1, tombes: [true, true, true, ...aucun(7)] }]).total, 30);
});

test('épreuve recopiée en programme libre : mêmes temps, programme valable', () => {
  for (const id of ['830', '832', '821']) {
    const ep = epreuve(id), p = M.copieLibre(ep, cibles);
    assert.deepEqual(M.verifierProgramme(p), [], `copie de ${id}`);
    const tirs = M.deroulerEpreuve(ep, cibles).filter((x) => x.mot === 'TIREZ').map((x) => x.duree_s);
    assert.deepEqual(p.phases.filter((x) => x.tir).map((x) => x.duree_s), tirs);
    assert.ok(p.phases.filter((x) => !x.tir).every((x) => [60, 7, 10].includes(x.duree_s)));
  }
});

test('déroulement : chaque étape part à l\'heure, même si l\'horloge est lue en retard', () => {
  const etapes = M.deroulerLibre(libre({ depart: { mode: 'aucun' }, tours: 2 }));   // TIR 20, REPOS 40, TIR 20, REPOS 40, TERMINÉ
  const D = M.demarrer(etapes, 1000);
  assert.deepEqual(M.avancer(D, 1000), []);
  assert.equal(M.reste(D, 1000), 20000);
  assert.deepEqual(M.avancer(D, 20999), []);
  assert.equal(M.reste(D, 20999), 1);
  assert.deepEqual(M.avancer(D, 21000), [1], 'à vingt secondes pile, on passe à l\'étape suivante');
  assert.equal(M.reste(D, 21030), 39970, 'le retard de lecture ne décale pas l\'étape');
  // L'écran est resté éteint une minute et demie : trois étapes sont passées d'un coup.
  assert.deepEqual(M.avancer(D, 121500), [2, 3, 4]);
  assert.equal(D.etapes[D.i].mot, 'TERMINÉ');
  assert.equal(M.reste(D, 200000), null, 'l\'étape finale attend le tireur');
  assert.deepEqual(M.avancer(D, 999999), []);
  assert.equal(M.suivante(D, 999999), false);
  assert.equal(D.fini, true);
});

test('déroulement : pause, reprise, étape passée, attente du tireur', () => {
  const D = M.demarrer(M.deroulerEpreuve(epreuve('830'), cibles), 0);
  assert.equal(D.etapes[0].mot, 'PRÉPARATION');
  M.mettreEnPause(D, 10000);
  assert.deepEqual(M.avancer(D, 500000), [], 'en pause, rien n\'avance');
  assert.equal(M.reste(D, 500000), 290000);
  M.reprendre(D, 500000);
  assert.equal(M.reste(D, 500000), 290000);
  assert.deepEqual(M.avancer(D, 789999), []);
  assert.deepEqual(M.avancer(D, 790000), [1]);
  assert.equal(D.etapes[D.i].mot, 'CHARGEZ');
  assert.equal(M.suivante(D, 800000), true);   // le chargement est passé par le tireur
  assert.equal(D.etapes[D.i].mot, 'TIREZ');
  assert.deepEqual(M.avancer(D, 800000 + 180000), [3]);
  assert.equal(D.etapes[D.i].mot, 'STOP');
  assert.deepEqual(M.avancer(D, 5000000), [], '« stop » attend le tireur');
  M.mettreEnPause(D, 5000000);
  assert.equal(D.pause, null, 'pas de pause pendant une attente');
  assert.equal(M.suivante(D, 5000000), true);
  assert.equal(D.etapes[D.i].mot, 'CHARGEZ');
  assert.equal(M.reste(D, 5000000), 60000);
  // Reprise d'un match interrompu : on repart d'une étape donnée.
  const R = M.demarrer(D.etapes, 0, 8);
  assert.equal(R.i, 8);
});

test('épreuves du TAR : chaque étape sait à quelle série elle appartient ; la préparation part sur un bip', () => {
  for (const [id, series] of [['830', 6], ['832', 6], ['821', 5]]) {
    const etapes = M.deroulerEpreuve(epreuve(id), cibles);
    assert.deepEqual([etapes[0].mot, etapes[0].rang, etapes[0].son], ['PRÉPARATION', undefined, 'bip-court'], `préparation de ${id}`);
    assert.ok(etapes.slice(1).every((e) => e.nbSeries === series && e.rang >= 1 && e.rang <= series), `rangs de ${id}`);
    // Le rang monte d'un à chaque « chargez », et tout le reste de la série porte le même.
    let rang = 0;
    for (const e of etapes.slice(1)) { if (e.mot === 'CHARGEZ') rang += 1; assert.equal(e.rang, rang, `${id} : ${e.mot}`); }
    assert.equal(rang, series);
  }
});

test('déroulement : après une veille du téléphone, on reprend à une étape donnée, à l\'heure du réveil', () => {
  const etapes = M.deroulerEpreuve(epreuve('830'), cibles);
  const D = M.demarrer(etapes, 0);
  // Une heure de veille pendant la préparation : la préparation, le chargement et le tir des essais sont passés sans que personne les voie.
  assert.deepEqual(M.avancer(D, 3600000), [1, 2, 3]);
  assert.equal(etapes[D.i].mot, 'STOP');
  M.reprendreA(D, 1, 3600000);
  assert.deepEqual([etapes[D.i].mot, D.pause, D.fini, M.reste(D, 3600000)], ['CHARGEZ', null, false, 60000]);
  assert.deepEqual(M.avancer(D, 3600000 + 59999), []);
  assert.deepEqual(M.avancer(D, 3600000 + 60000), [2]);
  // Un rang hors des étapes est ramené dans les bornes.
  M.reprendreA(D, 999, 0); assert.equal(D.i, etapes.length - 1);
  M.reprendreA(D, -3, 0); assert.equal(D.i, 0);
});
