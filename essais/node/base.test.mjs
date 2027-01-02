// Stockage, dans son mode « en mémoire » (celui d'un navigateur qui refuse de garder les données) : fiches, munitions,
// reprise de l'arme unique des versions précédentes. Le mode IndexedDB est couvert par les essais dans le navigateur.
import test from 'node:test';
import assert from 'node:assert/strict';

// Chaque test reçoit un stockage neuf : le module est rechargé sous une adresse différente.
let numero = 0;
const neuf = () => import(`../../app/js/base.js?cas=${++numero}`);
const ANCIENNE = { clicValeur: 0.5, clicUnite: 'moa', distanceM: 50, calibreMm: 5.6 };

test('la version de la base reste 1 : une page d\'une version précédente doit pouvoir continuer à lire et écrire', async () => {
  const base = await neuf();
  assert.equal(base.VERSION_BASE, 1);
});

test('fiches : créer, lister dans l\'ordre de création, modifier sans doublon, supprimer', async () => {
  const base = await neuf();
  const a = await base.ecrireFiche('armes', { nom: 'A' });
  await new Promise((ok) => setTimeout(ok, 5));
  const b = await base.ecrireFiche('armes', { nom: 'B' });
  assert.ok(a.id && b.id && a.id !== b.id);
  assert.deepEqual((await base.listerFiches('armes')).map((f) => f.nom), ['A', 'B']);
  await base.ecrireFiche('armes', { ...a, nom: 'A bis' });
  assert.deepEqual((await base.listerFiches('armes')).map((f) => f.nom), ['A bis', 'B']);
  await base.supprimerFiche('armes', a.id);
  assert.deepEqual((await base.listerFiches('armes')).map((f) => f.nom), ['B']);
  await assert.rejects(() => base.listerFiches('series'), /Magasin inconnu/);
});

const stock = async (base, id) => (await base.listerFiches('munitions')).find((l) => l.id === id).stock;
const serieDe = async (base, id) => (await base.listerSeries()).find((x) => x.id === id);
const UNE_SERIE = { cible_id: 'c50', mode: 'direct', debut_le: '2026-12-30T09:00:00.000Z' };

test('munitions d\'une série : le stock baisse du nombre de coups, jamais sous zéro, et la série dit ce qui est vraiment sorti', async () => {
  const base = await neuf();
  const lot = await base.ecrireFiche('munitions', { designation: 'Lot', stock: 12 });
  const a = await base.enregistrerSerie({ ...UNE_SERIE, id: 'a' }, [{ xMm: 1, yMm: 2 }]);
  let s = await base.munitionsDeSerie(a, lot.id, 7, { coups_annonces: 7 });
  assert.deepEqual([s.munition.avant, s.munition.sorties, s.munition.reste, s.coups_annonces, await stock(base, lot.id)], [12, 7, 5, 7, 5]);
  const b = await base.enregistrerSerie({ ...UNE_SERIE, id: 'b' }, [{ xMm: 1, yMm: 2 }]);
  s = await base.munitionsDeSerie(b, lot.id, 9);
  assert.deepEqual([s.munition.avant, s.munition.sorties, s.munition.reste, await stock(base, lot.id)], [5, 5, 0, 0]);
  assert.equal(await base.munitionsDeSerie('inconnue', lot.id, 3), null);
  assert.equal(await stock(base, lot.id), 0);
  // Lot supprimé depuis : la série reste, sans sortie notée.
  const c = await base.enregistrerSerie({ ...UNE_SERIE, id: 'c' }, [{ xMm: 1, yMm: 2 }]);
  s = await base.munitionsDeSerie(c, 'lot-disparu', 3);
  assert.ok(s && !s.munition);
});

test('munitions d\'une série : reprise après un enregistrement coupé, les cartouches ne sortent pas une seconde fois', async () => {
  const base = await neuf();
  const lot = await base.ecrireFiche('munitions', { designation: 'Lot', stock: 20 });
  const id = await base.enregistrerSerie({ ...UNE_SERIE, id: 's1' }, [{ xMm: 1, yMm: 2 }, { xMm: 3, yMm: 4 }]);
  await base.munitionsDeSerie(id, lot.id, 5);
  assert.equal(await stock(base, lot.id), 15);
  // La page a été fermée avant que la série interrompue soit effacée : tout est rejoué, sous le même identifiant.
  assert.equal(await base.enregistrerSerie({ ...UNE_SERIE, id: 's1' }, [{ xMm: 1, yMm: 2 }, { xMm: 3, yMm: 4 }]), 's1');
  assert.equal((await serieDe(base, 's1')).munition.sorties, 5, 'la série enregistrée de nouveau garde la sortie déjà notée');
  const s = await base.munitionsDeSerie(id, lot.id, 5);
  assert.deepEqual([s.munition.sorties, await stock(base, lot.id), (await base.listerSeries()).length], [5, 15, 1]);
});

test('munitions d\'une série : changer de lot rend les cartouches à l\'ancien et les sort du nouveau ; sans lot, elles retournent', async () => {
  const base = await neuf();
  const a = await base.ecrireFiche('munitions', { designation: 'A', stock: 3 });
  await new Promise((ok) => setTimeout(ok, 5));
  const b = await base.ecrireFiche('munitions', { designation: 'B', stock: 20 });
  const id = await base.enregistrerSerie({ ...UNE_SERIE, id: 's1' }, [{ xMm: 1, yMm: 2 }]);
  let s = await base.munitionsDeSerie(id, a.id, 5);
  assert.deepEqual([s.munition.sorties, await stock(base, a.id)], [3, 0], 'le lot A ne donne que ce qu\'il a');
  s = await base.munitionsDeSerie(id, b.id, 5, { distance_m: 25 });
  assert.deepEqual([s.munition.nom, s.munition.sorties, s.distance_m, await stock(base, a.id), await stock(base, b.id)], ['B', 5, 25, 3, 15], 'A reprend ce qui en était vraiment sorti');
  s = await base.munitionsDeSerie(id, null, 5);
  assert.deepEqual([s.munition, await stock(base, a.id), await stock(base, b.id)], [null, 3, 20]);
});

test('coups d\'une série : le nombre corrigé est noté, le lot suit l\'écart sans passer sous zéro, une correction rejouée ne change rien', async () => {
  const base = await neuf();
  const lot = await base.ecrireFiche('munitions', { designation: 'Lot', stock: 20 });
  const trois = [{ xMm: 1, yMm: 2 }, { xMm: 3, yMm: 4 }, { xMm: 5, yMm: 6 }];
  const a = await base.enregistrerSerie({ ...UNE_SERIE, id: 'a' }, trois, { stock: true, lot: lot.id, cartouches: 3 });
  assert.deepEqual([(await serieDe(base, a)).munition.sorties, await stock(base, lot.id)], [3, 17]);
  // 5 coups tirés pour 3 impacts : 2 cartouches de plus sortent du lot.
  let s = await base.coupsDeSerie(a, 5);
  assert.deepEqual([s.coups_annonces, s.munition.cartouches, s.munition.sorties, s.munition.avant, s.munition.reste, await stock(base, lot.id)], [5, 5, 5, 20, 15, 15]);
  // Rejouée (bouton touché deux fois) : rien ne sort de nouveau.
  s = await base.coupsDeSerie(a, 5);
  assert.deepEqual([s.munition.sorties, await stock(base, lot.id)], [5, 15]);
  // Corrigé à la baisse : les cartouches en trop retournent dans le lot.
  s = await base.coupsDeSerie(a, 4);
  assert.deepEqual([s.coups_annonces, s.munition.sorties, s.munition.reste, await stock(base, lot.id)], [4, 4, 16, 16]);
  // Le lot n'a plus assez : il descend à zéro, la série dit ce qui est vraiment sorti.
  await base.ecrireFiche('munitions', { ...(await base.listerFiches('munitions'))[0], stock: 1 });
  s = await base.coupsDeSerie(a, 9);
  assert.deepEqual([s.coups_annonces, s.munition.cartouches, s.munition.sorties, s.munition.reste, await stock(base, lot.id)], [9, 9, 5, 0, 0]);
  assert.equal(s.munition.sorties < s.munition.cartouches, true, 'la série doit montrer qu\'il manquait des cartouches');
  // Série sans lot : seul le nombre de coups est noté. Lot supprimé depuis : la série garde ce qui en était sorti.
  const b = await base.enregistrerSerie({ ...UNE_SERIE, id: 'b' }, trois);
  s = await base.coupsDeSerie(b, 6);
  assert.deepEqual([s.coups_annonces, s.munition ?? null], [6, null]);
  await base.supprimerFiche('munitions', lot.id);
  s = await base.coupsDeSerie(a, 7);
  assert.deepEqual([s.coups_annonces, s.munition.cartouches, s.munition.sorties], [7, 7, 5]);
  assert.equal(await base.coupsDeSerie('inconnue', 4), null);
  await assert.rejects(() => base.coupsDeSerie(a, 0), /illisible/);
  await assert.rejects(() => base.coupsDeSerie(a, NaN), /illisible/);
});

test('série : gardée d\'un seul bloc avec ses cartouches ; la série interrompue n\'est effacée que si c\'est la sienne', async () => {
  const base = await neuf();
  const lot = await base.ecrireFiche('munitions', { designation: 'Lot', stock: 12 });
  const impacts = [{ xMm: 1, yMm: 2 }, { xMm: 3, yMm: 4 }];
  await base.ecrireReglage('brouillon', { id: 's1', cibleId: 'c50', impacts });
  const id = await base.enregistrerSerie({ ...UNE_SERIE, id: 's1', coups_annonces: 5 }, impacts, { stock: true, lot: lot.id, cartouches: 5, brouillon: true });
  let s = await serieDe(base, id);
  assert.deepEqual([s.munition.sorties, s.munition.reste, s.coups_annonces, await stock(base, lot.id), await base.lireReglage('brouillon')], [5, 7, 5, 7, null]);
  // Gardée de nouveau (bloc « Série interrompue » resté à l'écran d'une autre fenêtre) : rien ne ressort.
  await base.ecrireReglage('brouillon', { id: 's1', cibleId: 'c50', impacts });
  await base.enregistrerSerie({ ...UNE_SERIE, id: 's1', coups_annonces: 5 }, impacts, { stock: true, lot: lot.id, cartouches: 5, brouillon: true });
  assert.deepEqual([await stock(base, lot.id), (await base.listerSeries()).length, await base.lireReglage('brouillon')], [7, 1, null]);
  // Une photo validée (nouvel identifiant) pendant qu'une autre série est interrompue : le filet de sécurité de l'autre reste.
  await base.ecrireReglage('brouillon', { id: 'autre', cibleId: 'c50', impacts });
  const photo = await base.enregistrerSerie({ ...UNE_SERIE, mode: 'photo' }, impacts, { stock: true, lot: lot.id, cartouches: 2, brouillon: true });
  s = await serieDe(base, photo);
  assert.deepEqual([s.munition.sorties, await stock(base, lot.id), (await base.lireReglage('brouillon')).id], [2, 5, 'autre']);
  // Tir simulé : rien ne sort du stock.
  const simule = await base.enregistrerSerie({ ...UNE_SERIE, simule: true }, impacts, { stock: false, lot: lot.id, cartouches: 2, brouillon: true });
  assert.deepEqual([(await serieDe(base, simule)).munition, await stock(base, lot.id)], [undefined, 5]);
});

test('match : gardé d\'un seul bloc avec la sortie de ses cartouches, une seule fois, sans effacer le match en attente d\'un autre', async () => {
  const base = await neuf();
  const lot = await base.ecrireFiche('munitions', { designation: 'Lot', stock: 12 });
  const fiche = { id: 'm1', epreuve: '821', nom: 'Épreuve', debut_le: '2026-12-30T09:00:00.000Z', series: [], total: 0, max: 400, coups: 5 };
  await base.ecrireReglage('match_en_cours', { id: 'm1', epreuve: '821' });
  let r = await base.garderMatch(fiche, lot.id, 5);
  assert.deepEqual([r.deja, r.munition.sorties, r.munition.reste, r.fiche.munition.sorties, await stock(base, lot.id)], [undefined, 5, 7, 5, 7]);
  assert.equal(await base.lireReglage('match_en_cours'), null, 'le match gardé n\'est plus en attente');
  assert.equal((await base.listerFiches('matchs')).length, 1);
  // Repris après une page fermée en plein enregistrement, ou gardé dans une autre fenêtre : rien n'est refait.
  await base.ecrireReglage('match_en_cours', { id: 'm1', epreuve: '821' });
  r = await base.garderMatch(fiche, lot.id, 5);
  assert.deepEqual([r.deja, await stock(base, lot.id), (await base.listerFiches('matchs')).length, await base.lireReglage('match_en_cours')], [true, 7, 1, null]);
  // Un autre match a commencé entre-temps : ce qui permet de le reprendre reste.
  await base.ecrireReglage('match_en_cours', { id: 'm3', epreuve: '830' });
  r = await base.garderMatch({ ...fiche, id: 'm2' }, null, 5);
  assert.deepEqual([r.munition, (await base.lireReglage('match_en_cours')).id, await stock(base, lot.id)], [null, 'm3', 7]);
});

test('nom libre : « Mon arme », puis « Mon arme (2) », sans tenir compte des majuscules', async () => {
  const { nomLibre } = await neuf();
  assert.equal(nomLibre('Mon arme', []), 'Mon arme');
  assert.equal(nomLibre('Mon arme', [{ nom: 'mon ARME' }]), 'Mon arme (2)');
  assert.equal(nomLibre('Mon arme', [{ nom: 'Mon arme' }, { nom: 'Mon arme (2)' }]), 'Mon arme (3)');
});

test('reprise : sans arme, rien n\'est créé', async () => {
  const base = await neuf();
  assert.equal(await base.reprendreDonnees(), null);
  assert.deepEqual(await base.listerFiches('armes'), []);
});

test('reprise : l\'arme sans nom d\'une version précédente devient la fiche « Mon arme », et le réglage pointe vers elle', async () => {
  const base = await neuf();
  await base.ecrireReglage('arme', ANCIENNE);
  const arme = await base.reprendreDonnees(), fiches = await base.listerFiches('armes');
  assert.equal(fiches.length, 1);
  assert.deepEqual({ nom: fiches[0].nom, munition_id: fiches[0].munition_id, clicValeur: fiches[0].clicValeur, clicUnite: fiches[0].clicUnite, distanceM: fiches[0].distanceM, calibreMm: fiches[0].calibreMm }, { nom: 'Mon arme', munition_id: null, ...ANCIENNE });
  assert.equal(arme.id, fiches[0].id); assert.equal(arme.nom, 'Mon arme');
  assert.deepEqual(await base.lireReglage('arme'), arme);
});

test('reprise : rejouée, elle ne crée pas de doublon', async () => {
  const base = await neuf();
  await base.ecrireReglage('arme', ANCIENNE);
  const un = await base.reprendreDonnees(), deux = await base.reprendreDonnees();
  assert.deepEqual(un, deux);
  assert.equal((await base.listerFiches('armes')).length, 1);
});

test('reprise : une ancienne page réécrit le réglage sans identifiant, mêmes valeurs : la fiche existante est reprise', async () => {
  const base = await neuf();
  await base.ecrireReglage('arme', ANCIENNE);
  const un = await base.reprendreDonnees();
  await base.ecrireReglage('arme', { ...ANCIENNE });          // ce que fait une page restée en 1.0 bêta 3
  const deux = await base.reprendreDonnees();
  assert.equal(deux.id, un.id);
  assert.equal((await base.listerFiches('armes')).length, 1);
});

test('reprise : une ancienne page change la distance, une seule fiche : la fiche est mise à jour, pas doublée', async () => {
  const base = await neuf();
  await base.ecrireReglage('arme', ANCIENNE);
  const un = await base.reprendreDonnees();
  await base.ecrireReglage('arme', { ...ANCIENNE, distanceM: 25 });
  const deux = await base.reprendreDonnees(), fiches = await base.listerFiches('armes');
  assert.equal(fiches.length, 1); assert.equal(fiches[0].distanceM, 25);
  assert.equal(deux.id, un.id); assert.equal(deux.distanceM, 25); assert.equal(deux.nom, 'Mon arme');
});

test('reprise : plusieurs fiches et un réglage sans identifiant aux valeurs inconnues : une fiche de plus, au nom libre, sans toucher aux autres', async () => {
  const base = await neuf();
  const a = await base.ecrireFiche('armes', { nom: 'Mon arme', clicValeur: 0.25, clicUnite: 'moa', distanceM: 25, calibreMm: 9, munition_id: 'lot-1' });
  const b = await base.ecrireFiche('armes', { nom: 'Carabine', clicValeur: 0.125, clicUnite: 'moa', distanceM: 50, calibreMm: 5.6, munition_id: null });
  await base.ecrireReglage('arme', { clicValeur: 0.1, clicUnite: 'mrad', distanceM: 100, calibreMm: 7.8 });
  const arme = await base.reprendreDonnees(), fiches = await base.listerFiches('armes');
  assert.equal(fiches.length, 3);
  assert.equal(arme.nom, 'Mon arme (2)'); assert.equal(arme.distanceM, 100);
  assert.deepEqual(fiches.find((f) => f.id === a.id).distanceM, 25); assert.deepEqual(fiches.find((f) => f.id === b.id).distanceM, 50);
});

test('reprise : plusieurs fiches et un réglage sans identifiant aux valeurs d\'une fiche : c\'est elle qui est reprise, avec son lot', async () => {
  const base = await neuf();
  await base.ecrireFiche('armes', { nom: 'Pistolet', clicValeur: 0.25, clicUnite: 'moa', distanceM: 25, calibreMm: 9, munition_id: 'lot-1' });
  const b = await base.ecrireFiche('armes', { nom: 'Carabine', munition_id: 'lot-2', ...ANCIENNE });
  await base.ecrireReglage('arme', { ...ANCIENNE });
  const arme = await base.reprendreDonnees();
  assert.equal(arme.id, b.id); assert.equal(arme.nom, 'Carabine'); assert.equal(arme.munition_id, 'lot-2');
  assert.equal((await base.listerFiches('armes')).length, 2);
});

test('matchs et programmes du minuteur : gardés comme des fiches, dans leur propre magasin', async () => {
  const base = await neuf();
  const p = await base.ecrireFiche('minuteur_programmes', { nom: 'Vitesse', tours: 2, phases: [] });
  const m = await base.ecrireFiche('matchs', { epreuve: '830', total: 65 });
  assert.deepEqual((await base.listerFiches('minuteur_programmes')).map((f) => f.nom), ['Vitesse']);
  assert.deepEqual((await base.listerFiches('matchs')).map((f) => [f.epreuve, f.total]), [['830', 65]]);
  await base.supprimerFiche('matchs', m.id);
  assert.equal((await base.listerFiches('matchs')).length, 0);
  assert.equal((await base.listerFiches('minuteur_programmes'))[0].id, p.id);
  assert.deepEqual(await base.listerFiches('armes'), [], 'les autres magasins ne sont pas touchés');
});

test('date d\'une série : le jour corrigé remplace celui de l\'analyse, à midi, et la série le dit', async () => {
  const base = await neuf();
  const id = await base.enregistrerSerie({ cible_id: 'c50', mode: 'photo', debut_le: '2026-12-27T18:30:00.000Z' }, [{ xMm: 1, yMm: 2 }]);
  await base.daterSerie(id, '2026-12-20');
  const { serie, impacts } = await base.lireSerie(id);
  assert.equal(base.dateLocale(new Date(serie.debut_le)), '2026-12-20');
  assert.equal(new Date(serie.debut_le).getHours(), 12);
  assert.equal(serie.date_corrigee, true);
  assert.equal(impacts.length, 1, 'les impacts ne bougent pas');
  await assert.rejects(() => base.daterSerie(id, '20/12/2026'), /Date illisible/);
  await assert.rejects(() => base.daterSerie(id, '2026-13-45'), /Date illisible/);
  await base.daterSerie('inconnue', '2026-12-20');   // une série qui n'existe plus : rien ne casse
});

test('impacts de toutes les séries, lus d\'un coup : chaque série retrouve les siens, dans l\'ordre du tir', async () => {
  const base = await neuf();
  assert.equal((await base.listerImpacts()).size, 0);
  const a = await base.enregistrerSerie({ ...UNE_SERIE, id: 'a' }, [{ xMm: 1, yMm: 2 }, { xMm: -3, yMm: 4.5 }, { xMm: 0, yMm: 0 }]);
  const b = await base.enregistrerSerie({ ...UNE_SERIE, id: 'b' }, [{ xMm: 10, yMm: -20 }]);
  const par = await base.listerImpacts();
  assert.deepEqual([...par.keys()].sort(), ['a', 'b']);
  assert.deepEqual(par.get(a), [{ n: 1, xMm: 1, yMm: 2 }, { n: 2, xMm: -3, yMm: 4.5 }, { n: 3, xMm: 0, yMm: 0 }]);
  assert.deepEqual(par.get(b), [{ n: 1, xMm: 10, yMm: -20 }]);
  // Mêmes places que celles du résultat de la série.
  assert.deepEqual((await base.lireSerie(a)).impacts.map((m) => [m.n, m.xMm, m.yMm]), par.get(a).map((m) => [m.n, m.xMm, m.yMm]));
  // Une série supprimée ne laisse pas ses impacts dans les vignettes des autres.
  await base.supprimerSerie(a);
  assert.deepEqual([...(await base.listerImpacts()).keys()], ['b']);
  // La liste rendue est une copie : la modifier ne change pas ce qui est gardé.
  par.get(b)[0].xMm = 999;
  assert.equal((await base.listerImpacts()).get(b)[0].xMm, 10);
});
