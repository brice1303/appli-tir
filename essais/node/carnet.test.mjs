// Carnet de tir : séances contrôlées qui comptent, espacement de deux mois, fenêtre de douze mois, pratique régulière.
import test from 'node:test';
import assert from 'node:assert/strict';
import { ajouterMois, joursEntre, veille, lendemain, dernierJour, echeances, REGLE } from '../../app/js/carnet.js';

const S = (date, controlee = true) => ({ date_locale: date, controlee });

test('ajouterMois : passage d\'année, fin de mois, année bissextile, mois négatifs', () => {
  assert.equal(ajouterMois('2026-11-15', 2), '2027-01-15');
  assert.equal(ajouterMois('2026-12-31', 2), '2027-02-28');
  assert.equal(ajouterMois('2027-12-31', 2), '2028-02-29');
  assert.equal(ajouterMois('2026-12-27', -12), '2025-12-27');
  assert.equal(ajouterMois('2026-03-31', -1), '2026-02-28');
  assert.equal(joursEntre('2026-12-01', '2026-12-27'), 26);
  assert.equal(veille('2027-01-01'), '2026-12-31'); assert.equal(veille('2028-03-01'), '2028-02-29');
});

test('la règle codée est celle qui a été lue : 3 séances, 2 mois d\'écart, 12 mois', () => {
  assert.deepEqual([REGLE.seances, REGLE.espacementMois, REGLE.fenetreMois, REGLE.sansPratiqueMois], [3, 2, 12, 12]);
  assert.match(REGLE.sources, /28 avril 2020/);
});

test('aucune séance : 3 manquantes, pas d\'échéance', () => {
  const e = echeances([], '2026-12-27');
  assert.deepEqual([e.manquantes, e.complet, e.prochaineDes, e.dernierePratique, e.alerteSansPratique], [3, false, null, null, false]);
});

test('trois séances espacées de deux mois : le compte y est, jusqu\'à la veille des douze mois de la plus ancienne', () => {
  const e = echeances([S('2026-06-10'), S('2026-08-10'), S('2026-10-12')], '2026-12-27');
  assert.equal(e.complet, true); assert.equal(e.manquantes, 0);
  assert.deepEqual(e.comptees, ['2026-06-10', '2026-08-10', '2026-10-12']);
  assert.equal(e.valableJusquAu, '2027-06-09');
  // Contrôle par la définition : une demande déposée ce jour-là voit encore trois séances, le lendemain plus que deux.
  assert.equal(echeances([S('2026-06-10'), S('2026-08-10'), S('2026-10-12')], '2027-06-09').complet, true);
  assert.equal(echeances([S('2026-06-10'), S('2026-08-10'), S('2026-10-12')], '2027-06-10').complet, false);
});

test('quatre séances espacées : on retient les trois plus récentes, valables plus longtemps ; aucune n\'est dite « non comptée »', () => {
  const e = echeances([S('2026-02-01'), S('2026-04-05'), S('2026-06-10'), S('2026-08-15')], '2026-12-27');
  assert.equal(e.complet, true);
  assert.deepEqual(e.comptees, ['2026-04-05', '2026-06-10', '2026-08-15']);
  assert.equal(e.valableJusquAu, '2027-04-04'); assert.deepEqual(e.nonComptees, []);
});

test('le compte y est même si la plus récente est trop proche de la précédente', () => {
  const e = echeances([S('2026-03-01'), S('2026-05-02'), S('2026-07-05'), S('2026-08-01')], '2026-12-27');
  assert.equal(e.complet, true); assert.equal(e.comptees.length, 3);
  for (let i = 1; i < 3; i++) assert.ok(e.comptees[i] >= ajouterMois(e.comptees[i - 1], 2), `écart entre ${e.comptees[i - 1]} et ${e.comptees[i]}`);
});

test('une séance trop proche de la précédente ne compte pas ; la prochaine date utile est donnée', () => {
  const e = echeances([S('2026-09-01'), S('2026-10-15'), S('2026-11-20')], '2026-12-27');
  assert.deepEqual(e.comptees, ['2026-09-01', '2026-11-20']);
  assert.deepEqual(e.nonComptees, ['2026-10-15']);
  assert.equal(e.manquantes, 1); assert.equal(e.prochaineDes, '2027-01-20');
});

test('exactement deux mois d\'écart compte ; un jour de moins ne compte pas', () => {
  assert.equal(echeances([S('2026-08-10'), S('2026-10-10')], '2026-12-27').comptees.length, 2);
  assert.equal(echeances([S('2026-08-10'), S('2026-10-09')], '2026-12-27').comptees.length, 1);
});

test('une séance de plus de douze mois ne compte plus ; une séance non contrôlée ne compte pas ; une date future non plus', () => {
  const e = echeances([S('2025-12-27'), S('2025-12-28'), S('2026-05-01', false), S('2027-01-05')], '2026-12-27');
  assert.deepEqual(e.comptees, ['2025-12-28']);
  assert.equal(e.dernierePratique, '2026-05-01');
});

test('pratique régulière : dernière pratique d\'après le carnet et les séries, alerte à dix mois, limite à douze', () => {
  const e = echeances([S('2026-01-10', false)], '2026-12-27', ['2026-02-20']);
  assert.equal(e.dernierePratique, '2026-02-20'); assert.equal(e.limiteSansPratique, '2027-02-20');
  assert.equal(e.alerteSansPratique, true);
  assert.equal(echeances([S('2026-11-30', false)], '2026-12-27').alerteSansPratique, false);
});

// --- Ajouts après le contre-essai de la 1.0 bêta 4 ---

// Définition directe, écrite à part du code de l'appli : le compte y est s'il existe trois séances contrôlées,
// toutes de moins de douze mois au jour donné, chacune au moins deux mois après la précédente.
function completParDefinition(dates, jour) {
  const d = [...new Set(dates)].filter((x) => x <= jour && x > ajouterMois(jour, -12)).sort();
  for (let i = 0; i < d.length; i++) for (let j = i + 1; j < d.length; j++) for (let k = j + 1; k < d.length; k++)
    if (d[j] >= ajouterMois(d[i], 2) && d[k] >= ajouterMois(d[j], 2)) return true;
  return false;
}

test('29 février : le dernier jour annoncé est bien le dernier où la séance compte encore', () => {
  assert.equal(dernierJour('2024-02-29'), '2025-02-28');
  assert.equal(dernierJour('2026-06-10'), '2027-06-09');
  assert.equal(lendemain('2024-02-28'), '2024-02-29'); assert.equal(lendemain('2026-12-31'), '2027-01-01');
  const s = [S('2024-02-29'), S('2024-05-02'), S('2024-07-05')];
  assert.equal(echeances(s, '2025-02-20').valableJusquAu, '2025-02-28');
  assert.equal(echeances(s, '2025-02-28').complet, true);
  assert.equal(echeances(s, '2025-03-01').complet, false);
});

test('une séance qui va sortir des douze mois : l\'appli dit qu\'il faudra deux séances de plus, pas une', () => {
  const e = echeances([S('2026-01-10'), S('2026-11-20')], '2026-12-27');
  assert.equal(e.comptees.length, 2); assert.equal(e.manquantes, 1);
  assert.equal(e.prochaineDes, '2027-01-20');
  assert.equal(e.seancesAFaire, 2);
  assert.deepEqual(e.cheminAuPlusTot, ['2027-01-20', '2027-03-20']);
  assert.deepEqual(e.sortantes, [{ date: '2026-01-10', horsLe: '2027-01-10' }]);
  // Contrôle par la définition : une seule séance de plus, quel que soit le jour des quinze mois qui suivent, ne suffit pas.
  let jour = '2026-12-27';
  for (let i = 0; i < 460; i++, jour = lendemain(jour)) assert.equal(completParDefinition(['2026-01-10', '2026-11-20', jour], jour), false, `une seule séance le ${jour} ne devrait pas suffire`);
  assert.equal(completParDefinition(['2026-01-10', '2026-11-20', '2027-01-20', '2027-03-20'], '2027-03-20'), true);
});

test('la prochaine date utile n\'est jamais dans le passé : si une séance compterait déjà, c\'est aujourd\'hui', () => {
  const e = echeances([S('2026-01-15')], '2026-04-01');
  assert.equal(e.prochaineDes, '2026-04-01'); assert.equal(e.seancesAFaire, 2); assert.deepEqual(e.sortantes, []);
  assert.equal(echeances([S('2026-03-10')], '2026-04-01').prochaineDes, '2026-05-10');
});

test('plus de douze mois sans pratique : dit comme un dépassement, pas comme une échéance à venir', () => {
  const e = echeances([S('2025-10-01', false)], '2026-12-27');
  assert.equal(e.depasseSansPratique, true); assert.equal(e.limiteSansPratique, '2026-10-01');
  assert.equal(echeances([S('2026-01-10', false)], '2026-12-27').depasseSansPratique, false);
  assert.equal(echeances([S('2025-12-27', false)], '2026-12-27').depasseSansPratique, true);
});

test('le chemin annoncé mène bien à trois séances, et aucun chemin plus court n\'existe (300 carnets tirés au hasard, contrôlés par la définition)', () => {
  let graine = 20261227; const alea = (n) => { graine = (graine * 1103515245 + 12345) & 0x7fffffff; return graine % n; };
  const decale = (jour, n) => { let j = jour; for (let i = 0; i < Math.abs(n); i++) j = n > 0 ? lendemain(j) : veille(j); return j; };
  let avecSortante = 0, verifies = 0;
  for (let cas = 0; cas < 300; cas++) {
    const auj = decale('2026-01-01', alea(1500)), dates = Array.from({ length: alea(5) }, () => decale(auj, -alea(420)));
    const e = echeances(dates.map((d) => S(d)), auj);
    assert.equal(e.complet, completParDefinition(dates, auj), `compte du ${auj} pour ${dates}`);
    if (e.complet) { assert.equal(e.seancesAFaire, 0); continue; }
    const chemin = e.cheminAuPlusTot, fin = chemin[chemin.length - 1];
    assert.ok(chemin.length >= e.manquantes && chemin.length <= 3 && chemin[0] >= auj, `chemin ${chemin} pour ${dates} vu le ${auj}`);
    assert.equal(completParDefinition([...dates, ...chemin], fin), true, `le chemin ${chemin} doit mener à trois séances (${dates}, vu le ${auj})`);
    if (e.sortantes.length) avecSortante++;
    // Aucun chemin plus court : avec une séance de moins, aucun choix de jours sur les 400 jours qui suivent n'y arrive.
    if (chemin.length === 2) { let j = auj; for (let i = 0; i < 400; i++, j = lendemain(j)) assert.equal(completParDefinition([...dates, j], j), false, `une seule séance le ${j} suffirait (${dates}, vu le ${auj})`); verifies++; }
    if (chemin.length === 3 && dates.length && verifies < 60) {
      let a = auj;
      for (let i = 0; i < 300; i += 2, a = lendemain(lendemain(a))) { let b = ajouterMois(a, 2); for (let k = 0; k < 150; k += 3, b = lendemain(lendemain(lendemain(b)))) assert.equal(completParDefinition([...dates, a, b], b), false, `deux séances les ${a} et ${b} suffiraient (${dates}, vu le ${auj})`); }
      verifies++;
    }
  }
  assert.ok(avecSortante >= 5, `cas avec une séance qui sort des douze mois : ${avecSortante}`);
});
