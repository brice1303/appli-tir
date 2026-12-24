import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Stockage, migrer, REGLAGES_DEFAUT, VERSION_FORMAT } from '../../js/stockage.js';

function faux() {
  const m = new Map();
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k), m };
}

test('série : enregistrée, relue, mise à jour, supprimée', () => {
  const support = faux();
  const s = new Stockage(support);
  assert.deepEqual(s.lireSeries(), []);
  const id = s.enregistrerSerie({ impacts: [{ x: 1, y: 2 }], notes: 'a' });
  assert.ok(id);
  assert.equal(s.lireSeries().length, 1);
  assert.equal(s.lireSeries()[0].notes, 'a');
  assert.ok(s.lireSeries()[0].date);
  assert.equal(s.enregistrerSerie({ id, impacts: [], notes: 'b' }), id);
  assert.equal(s.lireSeries().length, 1);
  assert.equal(s.lireSeries()[0].notes, 'b');
  // Une seconde instance relit la même chose : la donnée survit à un rechargement.
  assert.equal(new Stockage(support).lireSeries()[0].id, id);
  assert.equal(s.supprimerSerie(id), true);
  assert.equal(s.supprimerSerie(id), false);
  assert.deepEqual(s.lireSeries(), []);
});

test('séries : la plus récente en tête', () => {
  const s = new Stockage(faux());
  const a = s.enregistrerSerie({ impacts: [] });
  const b = s.enregistrerSerie({ impacts: [] });
  assert.deepEqual(s.lireSeries().map((x) => x.id), [b, a]);
});

test('réglages : valeurs par défaut puis valeurs enregistrées', () => {
  const s = new Stockage(faux());
  assert.deepEqual(s.lireReglages(), { ...REGLAGES_DEFAUT });
  s.enregistrerReglages({ arme: 'CZ 457', distanceM: 100 });
  assert.equal(s.lireReglages().arme, 'CZ 457');
  assert.equal(s.lireReglages().distanceM, 100);
  assert.equal(s.lireReglages().clicUnite, 'moa');
});

test('stockage plein ou bloqué : l\'écriture échoue sans planter', () => {
  const plein = { getItem: () => null, setItem: () => { throw new Error('quota'); }, removeItem: () => {} };
  const s = new Stockage(plein);
  assert.equal(s.enregistrerSerie({ impacts: [] }), null);
  assert.equal(s.enregistrerReglages({ arme: 'x' }), false);
});

test('contenu illisible : traité comme vide', () => {
  const support = faux();
  support.setItem('appli-tir.series.v1', '{pas du json');
  assert.deepEqual(new Stockage(support).lireSeries(), []);
});

test('migration : un ancien tableau simple devient le format courant', () => {
  assert.deepEqual(migrer([{ id: 'x', impacts: [] }]), { version: VERSION_FORMAT, series: [{ id: 'x', impacts: [], reglages: {} }] });
  assert.deepEqual(migrer(null), { version: VERSION_FORMAT, series: [] });
  assert.deepEqual(migrer({ version: 1, series: 'cassé' }), { version: VERSION_FORMAT, series: [] });
});

test('sans localStorage : repli en mémoire, signalé comme non durable', () => {
  const s = new Stockage();
  assert.equal(s.persistant, false);
  const id = s.enregistrerSerie({ impacts: [] });
  assert.ok(id);
  assert.equal(s.lireSeries().length, 1);
});

// --- Ajouts de la version 0.2.0 ---

test('stockage abîmé : les entrées illisibles sont écartées, les séries valides gardées', () => {
  const support = faux();
  support.setItem('appli-tir.series.v1', JSON.stringify({ version: 1, series: [null, 5, 'x', [], { id: 'sans-impacts' }, { impacts: [{ x: 1, y: 2 }, null, { x: 'a', y: 3 }] }] }));
  const s = new Stockage(support);
  const series = s.lireSeries();
  assert.equal(series.length, 1);
  assert.deepEqual(series[0].impacts, [{ x: 1, y: 2 }]);
  assert.equal(typeof series[0].id, 'string');
  assert.deepEqual(series[0].reglages, {});
  assert.ok(s.enregistrerSerie({ impacts: [{ x: 5, y: 5 }] }));
  assert.equal(s.lireSeries().length, 2);
});

test('réglages illisibles : retour aux valeurs par défaut', () => {
  const support = faux();
  support.setItem('appli-tir.reglages.v1', '[1,2]');
  assert.deepEqual(new Stockage(support).lireReglages(), { ...REGLAGES_DEFAUT });
  support.setItem('appli-tir.reglages.v1', '{pas du json');
  assert.deepEqual(new Stockage(support).lireReglages(), { ...REGLAGES_DEFAUT });
});

test('brouillon : la série en cours est gardée, relue, puis effacée', () => {
  const s = new Stockage(faux());
  assert.equal(s.lireBrouillon(), null);
  assert.ok(s.enregistrerBrouillon({ impacts: [{ x: 1, y: 2, t: 5, manuel: false }], mmParPixel: 0.5, date: '2026-12-22T10:00:00Z' }));
  const b = s.lireBrouillon();
  assert.equal(b.impacts.length, 1);
  assert.equal(b.mmParPixel, 0.5);
  s.enregistrerBrouillon({ impacts: [] });
  assert.equal(s.lireBrouillon(), null, 'un brouillon sans tir ne se reprend pas');
  s.enregistrerBrouillon({ impacts: [{ x: 1, y: 2 }] });
  s.effacerBrouillon();
  assert.equal(s.lireBrouillon(), null);
});

test('stockage plein : la lecture reste possible, l\'écriture échoue sans exception', () => {
  const support = faux();
  support.setItem('appli-tir.series.v1', JSON.stringify({ version: 1, series: [{ id: 'a', impacts: [] }] }));
  support.setItem = () => { throw new Error('QuotaExceededError'); };
  const s = new Stockage(support);
  assert.equal(s.lireSeries().length, 1);
  assert.equal(s.enregistrerSerie({ impacts: [] }), null);
  assert.equal(s.enregistrerBrouillon({ impacts: [{ x: 1, y: 1 }] }), false);
});
