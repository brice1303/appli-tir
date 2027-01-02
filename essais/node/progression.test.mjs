// Tests du calcul de la progression : séances par jour, moyennes, tendance, records, graduations.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as P from '../../app/js/progression.js';

let numero = 0;
// Une série gardée, telle que l'appli l'écrit. Par défaut : C50, vraie série de 10 impacts, à midi heure locale.
const serie = (jour, { heure = '12:00', cible = 'c50', impacts = 10, groupement = 80, score = 85, simule = false, arme = { id: 'a1', nom: 'Carabine' } } = {}) => ({
  id: `s${++numero}`, cible_id: cible, simule, nb_impacts: impacts, dispersion_mm: groupement, score_total: score, arme,
  debut_le: new Date(`${jour}T${heure}:00`).toISOString(), mode: 'direct',
});
const proche = (a, b, tol = 1e-9) => Math.abs(a - b) <= tol;

test('jour d\'une série : le jour local du téléphone ; une date illisible ne donne pas de jour', () => {
  assert.equal(P.jourDe(new Date('2026-12-31T23:30:00').toISOString()), '2026-12-31', '23 h 30 heure locale reste le 31');
  assert.equal(P.jourDe(new Date('2026-12-31T00:10:00').toISOString()), '2026-12-31', '0 h 10 heure locale est déjà le 31');
  assert.equal(P.jourDe('pas une date'), null);
  assert.equal(P.jourDe(undefined), null);
  assert.equal(P.jourDe(null), null, 'une date absente n\'est pas le 1er janvier 1970');
  assert.equal(P.jourDe(''), null); assert.equal(P.jourDe('   '), null); assert.equal(P.jourDe(0), null); assert.equal(P.jourDe(12345), null);
  assert.equal(P.jourDe(new Date(2026, 11, 31, 8)), '2026-12-31', 'une vraie date est acceptée telle quelle');
});

test('écart entre deux jours : un jour reste un jour au passage à l\'heure d\'été et au changement d\'année', () => {
  assert.equal(P.rangDuJour('2026-03-29') - P.rangDuJour('2026-03-28'), 1, 'heure d\'été');
  assert.equal(P.rangDuJour('2026-10-25') - P.rangDuJour('2026-10-24'), 1, 'heure d\'hiver');
  assert.equal(P.rangDuJour('2027-01-01') - P.rangDuJour('2026-12-31'), 1, 'changement d\'année');
  assert.equal(P.jourDuRang(P.rangDuJour('2026-02-28') + 1), '2026-03-01', 'février de 28 jours');
  assert.equal(P.jourDuRang(P.rangDuJour('2028-02-28') + 1), '2028-02-29', 'année bissextile');
});

test('une série compte si elle est tirée pour de vrai : ni tir simulé, ni série vide, ni série sans date', () => {
  assert.equal(P.compte(serie('2026-12-01')), true);
  assert.equal(P.compte(serie('2026-12-01', { simule: true })), false, 'un tir simulé ne compte pas');
  assert.equal(P.compte(serie('2026-12-01', { impacts: 0 })), false, 'une série sans impact ne compte pas');
  assert.equal(P.compte({ ...serie('2026-12-01'), debut_le: 'n\'importe quoi' }), false, 'une série sans date lisible ne compte pas');
  assert.equal(P.compte(null), false);
});

test('période : en mois de calendrier ou en jours, aujourd\'hui compris, sans borne de fin ; « tout » n\'a pas de borne', () => {
  assert.deepEqual(P.periode('1m', '2026-12-31'), { du: '2026-11-30', au: null }, 'un mois avant le 31 décembre : le 30 novembre');
  assert.deepEqual(P.periode('1m', '2027-01-15'), { du: '2026-12-15', au: null }, 'à cheval sur deux années');
  assert.deepEqual(P.periode('1m', '2027-03-31'), { du: '2027-02-28', au: null }, 'février de 28 jours');
  assert.deepEqual(P.periode('1m', '2028-03-31'), { du: '2028-02-29', au: null }, 'année bissextile');
  assert.deepEqual(P.periode('3m', '2026-12-31'), { du: '2026-09-30', au: null });
  assert.deepEqual(P.periode('3m', '2027-02-10'), { du: '2026-11-10', au: null });
  assert.deepEqual(P.periode('12m', '2027-02-10'), { du: '2026-02-10', au: null });
  assert.deepEqual(P.periode('0m', '2026-12-31'), { du: null, au: null });
  assert.deepEqual(P.periode('7', '2026-12-31'), { du: '2026-12-25', au: null });
  assert.deepEqual(P.periode('90', '2026-12-31'), { du: '2026-10-03', au: null }, '90 jours, aujourd\'hui compris');
  assert.deepEqual(P.periode('30', '2026-12-31'), { du: '2026-12-02', au: null });
  assert.deepEqual(P.periode('7', '2027-01-03'), { du: '2026-12-28', au: null }, 'à cheval sur deux années');
  assert.deepEqual(P.periode('tout', '2026-12-31'), { du: null, au: null });
  assert.deepEqual(P.periode('autre chose', '2026-12-31'), { du: null, au: null }, 'une période inconnue vaut « tout »');
  assert.deepEqual(P.periode('-5', '2026-12-31'), { du: null, au: null });
  assert.deepEqual(P.periode('0', '2026-12-31'), { du: null, au: null });
});

test('séances : une par jour, de la plus ancienne à la plus récente ; groupement moyen des séries d\'au moins 3 impacts ; points du jour divisés par ses impacts', () => {
  const S = [
    serie('2026-12-10', { heure: '10:00', groupement: 90, score: 80, impacts: 10 }),
    serie('2026-12-10', { heure: '11:00', groupement: 70, score: 45, impacts: 5 }),
    serie('2026-12-10', { heure: '11:30', groupement: 12, score: 18, impacts: 2 }),          // 2 impacts : hors du groupement moyen, mais ses points comptent
    serie('2026-12-03', { groupement: 100, score: 70, impacts: 10 }),
    serie('2026-12-10', { simule: true, groupement: 5, score: 100 }),                         // tir simulé : nulle part
    serie('2026-12-10', { cible: 'pistolet-10m', groupement: 20, score: 90 }),                // autre cible : pas dans cette sélection
  ];
  const L = P.seances(S, { cible: 'c50' });
  assert.deepEqual(L.map((x) => x.jour), ['2026-12-03', '2026-12-10']);
  assert.equal(L[1].series, 3); assert.equal(L[1].impacts, 17);
  assert.ok(proche(L[1].groupementMm, 80), `groupement moyen du 10 : ${L[1].groupementMm} (attendu : (90 + 70) / 2)`);
  assert.ok(proche(L[1].pointsParCoup, 143 / 17), `points par coup du 10 : ${L[1].pointsParCoup} (attendu : 143 / 17)`);
  assert.equal(L[1].rang - L[0].rang, 7);
  // Un jour qui n'a qu'une série de 2 impacts : pas de groupement, mais des points.
  const seul = P.seances([serie('2026-12-20', { impacts: 2, groupement: 9, score: 19 })], { cible: 'c50' });
  assert.equal(seul[0].groupementMm, null); assert.ok(proche(seul[0].pointsParCoup, 9.5));
  // Une série sans score (aucune zone lue) : pas de points, mais un groupement.
  const sansScore = P.seances([serie('2026-12-21', { score: null })], { cible: 'c50' });
  assert.equal(sansScore[0].pointsParCoup, null); assert.equal(sansScore[0].groupementMm, 80);
  assert.deepEqual(P.seances([], { cible: 'c50' }), []);
  assert.deepEqual(P.seances(S, { cible: 'carabine-50m' }), [], 'une cible sans série : aucune séance');
});

test('coups tirés : un coup annoncé sans impact compte zéro point ; un nombre annoncé plus petit que les impacts est ignoré', () => {
  assert.equal(P.coupsDe({ nb_impacts: 8 }), 8);
  assert.equal(P.coupsDe({ nb_impacts: 8, coups_annonces: 10 }), 10);
  assert.equal(P.coupsDe({ nb_impacts: 8, coups_annonces: 5 }), 8, 'on ne peut pas avoir tiré moins de coups qu\'il n\'y a d\'impacts');
  assert.equal(P.coupsDe({ nb_impacts: 8, coups_annonces: null }), 8);
  // 8 impacts pour 80 points, 10 coups annoncés : 8 points par coup, pas 10.
  const S = [{ ...serie('2026-12-01', { impacts: 8, score: 80 }), coups_annonces: 10 }, serie('2026-12-01', { heure: '13:00', impacts: 10, score: 90 })];
  const [jour] = P.seances(S, { cible: 'c50' });
  assert.equal(proche(jour.pointsParCoup, 170 / 20), true, `points par coup du jour : ${jour.pointsParCoup}`);
  assert.deepEqual([jour.impacts, jour.coups], [18, 20]);
  // Record de points : la série de 10 coups à 9 points par coup bat celle de 8 impacts sur 10 coups (8 par coup, et non 10).
  assert.equal(P.records(S, { cible: 'c50' }).points.id, S[1].id);
});

test('séances : filtre par arme et par période, bornes comprises', () => {
  const pistolet = { id: 'a2', nom: 'Pistolet' };
  const S = [serie('2026-12-01'), serie('2026-12-05', { arme: pistolet }), serie('2026-12-25'), serie('2026-12-31', { arme: pistolet }), serie('2026-12-31', { arme: null })];
  assert.deepEqual(P.seances(S, { cible: 'c50', arme: 'a2' }).map((x) => x.jour), ['2026-12-05', '2026-12-31']);
  assert.equal(P.seances(S, { cible: 'c50', arme: 'a2' })[1].series, 1, 'la série sans arme du 31 n\'est pas celle du pistolet');
  assert.deepEqual(P.seances(S, { cible: 'c50', arme: '' }).map((x) => x.jour), ['2026-12-31'], 'la clé vide désigne les séries sans arme');
  assert.deepEqual(P.seances(S, { cible: 'c50', ...P.periode('7', '2026-12-31') }).map((x) => x.jour), ['2026-12-25', '2026-12-31'], '7 jours : du 25 au 31 compris');
  assert.deepEqual(P.seances(S, { cible: 'c50', du: '2026-12-02', au: '2026-12-30' }).map((x) => x.jour), ['2026-12-05', '2026-12-25']);
  assert.equal(P.seances(S, { cible: 'c50' }).length, 4, 'sans filtre d\'arme ni de période : tous les jours');
});

test('choix : les cibles tirées pour de vrai, la plus récente d\'abord ; les armes de la cible, avec leur nom le plus récent', () => {
  const S = [
    serie('2026-12-01', { cible: 'c50' }), serie('2026-12-20', { cible: 'pistolet-10m', arme: { id: 'a2', nom: 'Pistolet' } }),
    serie('2026-12-10', { cible: 'c50', arme: { id: 'a1', nom: 'Carabine de club' } }), serie('2026-12-11', { cible: 'c50', arme: null }),
    serie('2026-12-30', { cible: 'carabine-10m', simule: true }),
  ];
  const tout = P.choix(S);
  assert.deepEqual(tout.cibles.map((c) => c.id), ['pistolet-10m', 'c50'], 'la cible du tir simulé n\'est pas proposée');
  assert.equal(tout.cibles[1].series, 3);
  const c50 = P.choix(S, 'c50');
  assert.deepEqual(c50.armes.map((a) => [a.id, a.nom, a.series]), [['', 'Sans arme indiquée', 1], ['a1', 'Carabine de club', 2]]);
  assert.deepEqual(P.choix([], 'c50'), { cibles: [], armes: [] });
});

test('tendance : droite exacte sur des points alignés ; il faut 3 séances sur des jours différents', () => {
  const t = P.tendance([{ x: 100, y: 90 }, { x: 110, y: 80 }, { x: 120, y: 70 }]);
  assert.ok(proche(t.pente, -1) && proche(t.debut, 90) && proche(t.fin, 70) && proche(t.ecart, -20) && t.n === 3, JSON.stringify(t));
  // Points non alignés : la droite passe par le centre de gravité.
  const u = P.tendance([{ x: 0, y: 10 }, { x: 1, y: 30 }, { x: 2, y: 20 }, { x: 3, y: 40 }]);
  assert.ok(proche(u.pente, 8) && proche(u.debut, 13) && proche(u.fin, 37), JSON.stringify(u));
  assert.equal(P.tendance([{ x: 1, y: 5 }, { x: 2, y: 6 }]), null, 'deux séances : pas de tendance');
  assert.equal(P.tendance([{ x: 1, y: 5 }, { x: 1, y: 6 }, { x: 1, y: 7 }]), null, 'trois points le même jour : pas de tendance');
  assert.equal(P.tendance([{ x: 1, y: 5 }, { x: 2, y: null }, { x: 3, y: NaN }, { x: 4, y: 6 }]), null, 'les valeurs absentes ne comptent pas');
  assert.equal(P.tendance([]), null);
});

test('sens d\'une tendance : mieux, moins bien ou stable, selon que la mesure est meilleure en bas ou en haut', () => {
  const baisse = P.tendance([{ x: 0, y: 100 }, { x: 5, y: 90 }, { x: 10, y: 80 }]), hausse = P.tendance([{ x: 0, y: 8 }, { x: 5, y: 8.5 }, { x: 10, y: 9 }]);
  assert.equal(P.sens(baisse, true), 'mieux', 'un groupement qui baisse se resserre');
  assert.equal(P.sens(baisse, false), 'moins-bien', 'des points qui baissent');
  assert.equal(P.sens(hausse, false), 'mieux'); assert.equal(P.sens(hausse, true), 'moins-bien');
  const plat = P.tendance([{ x: 0, y: 100 }, { x: 5, y: 101 }, { x: 10, y: 103 }]);
  assert.equal(P.sens(plat, true), 'stable', '3 % d\'écart : stable');
  assert.equal(P.sens(P.tendance([{ x: 0, y: 100 }, { x: 5, y: 103 }, { x: 10, y: 106 }]), true), 'moins-bien', '6 % d\'écart : ce n\'est plus stable');
  assert.equal(P.sens(null, true), null);
});

test('tendance nette : une pente ne fait une tendance que si elle se détache des écarts d\'une séance à l\'autre', () => {
  const pts = (ys, pas = 7) => ys.map((y, i) => ({ x: i * pas, y }));
  // Les exemples du contrôle indépendant (B9-1) : des séances en désordre, sans évolution.
  for (const ys of [[53, 50, 43], [56, 52, 52], [51, 60, 56, 58], [60, 51, 51, 56, 48], [57, 49, 42, 48, 55], [43, 46, 61, 47, 48, 53, 59, 35]]) {
    const t = P.tendance(pts(ys));
    assert.equal(t.nette, false, `${ys} : pas de tendance nette`);
    assert.ok(['stable', 'variable'].includes(P.sens(t, true)), `${ys} : ${P.sens(t, true)}`);
  }
  assert.equal(P.sens(P.tendance(pts([57, 49, 42, 48, 55])), true), 'variable', 'une cuvette : les séances ne se ressemblent pas');
  assert.equal(P.sens(P.tendance(pts([56, 52, 52])), true), 'stable', 'trois séances à 4 % près : stable');
  // Une vraie évolution, sur cinq séances.
  assert.equal(P.sens(P.tendance(pts([80, 74, 69, 66, 60])), true), 'mieux');
  assert.equal(P.sens(P.tendance(pts([50, 55, 61, 64, 70])), true), 'moins-bien');
  assert.equal(P.tendance(pts([80, 74, 69, 66, 60])).nette, true);
  // Trois points parfaitement alignés : nette. Valeurs toutes égales : pas de pente, donc pas de tendance.
  assert.equal(P.tendance(pts([90, 80, 70])).nette, true);
  assert.equal(P.tendance(pts([40, 40, 40, 40])).nette, false);
  assert.equal(P.sens(P.tendance(pts([0, 0, 0, 0])), false), 'stable', 'quatre séances à zéro point');
  // Sur du hasard pur (aucune évolution), un sens n'est annoncé que rarement. Le test vise une fois sur vingt au plus ; on vérifie
  // moins de 8 % sur 600 jeux de 3 à 8 séances, pour laisser sa part au tirage.
  let graine = 20261231; const hasard = () => { graine = (graine * 1664525 + 1013904223) % 4294967296; return graine / 4294967296; };
  const bruit = () => (hasard() + hasard() + hasard() + hasard() - 2) * 12;   // en cloche, écart type d'environ 7
  let annonces = 0;
  for (let k = 0; k < 600; k++) { const n = 3 + (k % 6), ys = Array.from({ length: n }, () => 50 + bruit()); if (['mieux', 'moins-bien'].includes(P.sens(P.tendance(pts(ys)), true))) annonces++; }
  assert.ok(annonces / 600 < 0.08, `sens annoncé à tort ${annonces} fois sur 600`);
  // Une vraie évolution (de 80 à 60 mm en 8 séances, mêmes écarts) est dite presque toujours.
  let vues = 0;
  for (let k = 0; k < 300; k++) { const ys = Array.from({ length: 8 }, (_, i) => 80 - 20 * i / 7 + bruit() * 0.5); if (P.sens(P.tendance(pts(ys)), true) === 'mieux') vues++; }
  assert.ok(vues / 300 > 0.9, `évolution réelle vue ${vues} fois sur 300`);
});

test('séances datées d\'après aujourd\'hui ou sans date : montrées dans toutes les vues pour les premières, hors des courbes pour les secondes', () => {
  const S = [serie('2026-12-20'), serie('2026-12-28'), serie('2027-01-10'), { ...serie('2026-12-29'), debut_le: null }, { ...serie('2026-12-29'), debut_le: '' }];
  const tout = P.seances(S, { cible: 'c50' }).map((x) => x.jour), mois = P.seances(S, { cible: 'c50', ...P.periode('1m', '2026-12-31') }).map((x) => x.jour);
  assert.deepEqual(tout, ['2026-12-20', '2026-12-28', '2027-01-10']);
  assert.deepEqual(mois, tout, 'la vue sur un mois suit la même règle que « tout » pour une série datée d\'après aujourd\'hui');
  assert.deepEqual(P.parJour(S).map((j) => [j.jour, j.series.length]), [['2027-01-10', 1], ['2026-12-28', 1], ['2026-12-20', 1], ['sans-date', 2]]);
});

test('records : sur les séries d\'au moins 5 impacts, le groupement le plus serré et les meilleurs points par coup ; à égalité, le plus ancien', () => {
  const S = [
    serie('2026-12-01', { groupement: 60, score: 80, impacts: 10 }),
    serie('2026-12-05', { groupement: 25, score: 38, impacts: 4 }),                 // 4 impacts : trop peu pour un record
    serie('2026-12-10', { groupement: 48, score: 44, impacts: 5 }),                 // record de groupement
    serie('2026-12-12', { groupement: 48, score: 47, impacts: 5 }),                 // même groupement, plus tard : le record reste au 10 ; 9,4 points par coup : record de points
    serie('2026-12-15', { groupement: 10, score: 100, impacts: 10, simule: true }), // tir simulé
    serie('2026-12-16', { groupement: 30, score: 99, impacts: 10, cible: 'pistolet-10m' }),
    serie('2026-12-18', { groupement: 55, score: 47, impacts: 5, arme: { id: 'a2', nom: 'Pistolet' } }),
  ];
  const R = P.records(S, { cible: 'c50' });
  assert.equal(R.groupement.valeur, 48); assert.equal(R.groupement.jour, '2026-12-10'); assert.equal(R.groupement.impacts, 5);
  assert.ok(proche(R.points.valeur, 9.4)); assert.equal(R.points.jour, '2026-12-12');
  assert.equal(R.groupement.id, S[2].id); assert.equal(R.points.id, S[3].id);
  const pistolet = P.records(S, { cible: 'c50', arme: 'a2' });
  assert.equal(pistolet.groupement.valeur, 55); assert.ok(proche(pistolet.points.valeur, 9.4));
  assert.deepEqual(P.records([serie('2026-12-01', { impacts: 4 })], { cible: 'c50' }), { groupement: null, points: null }, 'aucune série de 5 impacts : aucun record');
  assert.deepEqual(P.records([], { cible: 'c50' }), { groupement: null, points: null });
});

test('graduations : des nombres ronds qui encadrent les valeurs, bornés par le plancher et le plafond', () => {
  assert.deepEqual(P.graduations([62, 95], { plancher: 0 }).traits, [60, 80, 100]);
  assert.deepEqual(P.graduations([3, 118], { plancher: 0 }).traits, [0, 50, 100, 150]);
  assert.deepEqual(P.graduations([8.2, 9.4], { plancher: 0, plafond: 10 }).traits, [8, 8.5, 9, 9.5]);
  assert.deepEqual(P.graduations([9.9, 10], { plafond: 10 }).traits.slice(-1), [10], 'jamais au-dessus du plafond');
  assert.deepEqual(P.graduations([2, 3], { plancher: 0 }).traits[0] >= 0, true, 'jamais sous le plancher');
  const une = P.graduations([70, 70], { plancher: 0 });
  assert.ok(une.bas < 70 && une.haut > 70 && une.traits.length >= 3, 'une seule valeur : une échelle autour d\'elle');
  const zero = P.graduations([0, 0], { plancher: 0 });
  assert.ok(zero.bas === 0 && zero.haut > 0, 'que des zéros : une échelle quand même');
  assert.equal(P.graduations([]), null); assert.equal(P.graduations([null, NaN]), null);
  for (const v of [[0.1, 0.3], [12, 13], [450, 1200], [7.25, 7.3]]) {
    const g = P.graduations(v);
    assert.ok(g.bas <= v[0] && g.haut >= v[1] && g.traits.length >= 3 && g.traits.length <= 7, `${v} : ${JSON.stringify(g)}`);
    assert.ok(g.traits.every((t, i) => i === 0 || t > g.traits[i - 1]), 'traits croissants');
    assert.ok(g.traits.every((t) => String(t).length <= 6), `pas de poussière de calcul dans les traits : ${g.traits}`);
  }
});

test('placement sur le tracé : le temps de gauche à droite, la valeur de bas en haut ; une séance sans valeur n\'a pas de point', () => {
  const L = P.seances([serie('2026-12-01', { groupement: 100 }), serie('2026-12-06', { impacts: 2 }), serie('2026-12-11', { groupement: 60 })], { cible: 'c50' });
  const pts = P.placer(L, (s) => s.groupementMm, { x0: L[0].rang, x1: L[2].rang }, { bas: 50, haut: 100 });
  assert.deepEqual(pts.map((p) => [p.i, p.x, p.y, p.v]), [[0, 0, 0, 100], [2, 100, 80, 60]], 'la séance du 6 (2 impacts) n\'a pas de point de groupement');
  const semaine = P.placer(L, (s) => s.pointsParCoup, { x0: P.rangDuJour('2026-12-01'), x1: P.rangDuJour('2026-12-21') }, { bas: 8, haut: 9 });
  assert.deepEqual(semaine.map((p) => p.x), [0, 25, 50], 'le 1er, le 6 et le 11 sur vingt jours');
  assert.deepEqual(P.placer(L.slice(0, 1), (s) => s.groupementMm, { x0: 5, x1: 5 }, { bas: 0, haut: 0 }).map((p) => [p.x, p.y]), [[50, 50]], 'domaine réduit à un point : au milieu, sans division par zéro');
});

test('historique : toutes les séries, tirs simulés compris, rangées par jour, le plus récent d\'abord', () => {
  const S = [serie('2026-12-01', { impacts: 5 }), serie('2026-12-10', { heure: '09:00', impacts: 3 }), serie('2026-12-10', { heure: '15:00', simule: true, impacts: 4 }), serie('2026-12-10', { heure: '11:00', cible: 'pistolet-10m' })];
  const H = P.parJour(S);
  assert.deepEqual(H.map((j) => [j.jour, j.series.length, j.impacts]), [['2026-12-10', 3, 17], ['2026-12-01', 1, 5]]);
  assert.deepEqual(H[0].series.map((s) => s.id), [S[2].id, S[3].id, S[1].id], 'dans un jour, la série la plus récente d\'abord');
  assert.deepEqual(P.parJour([]), []);
  assert.equal(P.parJour([{ ...serie('2026-12-01'), debut_le: 'illisible' }])[0].jour, 'sans-date', 'une série sans date lisible reste dans l\'historique');
  assert.deepEqual(P.parJour([{ ...serie('2026-12-01'), debut_le: 'illisible' }, serie('2026-11-02'), { ...serie('2026-12-01'), debut_le: undefined }, serie('2026-12-05')]).map((j) => [j.jour, j.series.length]),
    [['2026-12-05', 1], ['2026-11-02', 1], ['sans-date', 2]], 'les séries sans date lisible vont à la fin, ensemble');
});
