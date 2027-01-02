// Données de l'appli, gardées sur le téléphone dans IndexedDB. Rien ne sort de l'appareil.
// Les magasins portent les noms et les champs des tables du schéma du cahier des charges.
// Tout changement de format passe par migrer(), avec son essai.

export const NOM_BASE = 'tir';
export const VERSION_BASE = 1;

// Crée ou transforme les magasins pour passer de la version `depuis` à VERSION_BASE.
// `base` est la base ouverte pendant une mise à niveau ; `depuis` vaut 0 pour une base neuve ;
// `transaction` est la transaction de mise à niveau, pour transformer les données déjà gardées.
export function migrer(base, depuis, transaction = null) {
  if (depuis < 1) {
    base.createObjectStore('reglages', { keyPath: 'cle' });
    base.createObjectStore('cible_modeles', { keyPath: 'id' });
    base.createObjectStore('armes', { keyPath: 'id' });
    base.createObjectStore('munitions', { keyPath: 'id' });
    base.createObjectStore('seances', { keyPath: 'id' }).createIndex('date_locale', 'date_locale');
    base.createObjectStore('matchs', { keyPath: 'id' }).createIndex('seance_id', 'seance_id');
    const series = base.createObjectStore('series', { keyPath: 'id' });
    series.createIndex('seance_id', 'seance_id');
    series.createIndex('debut_le', 'debut_le');
    base.createObjectStore('impacts', { keyPath: 'id' }).createIndex('serie_id', 'serie_id');
    base.createObjectStore('carnet_tirs', { keyPath: 'id' });
    base.createObjectStore('minuteur_programmes', { keyPath: 'id' });
  }
  // Version 2 et suivantes : ajouter ici un bloc « if (depuis < 2) { ... } », avec `transaction` pour transformer les données.
  // Ne monter la version que si la STRUCTURE change (magasin ou index nouveau). Une page restée ouverte dans une version
  // précédente ne peut plus lire une base montée de version : ce qu'on y tire alors est perdu (contre-essai de la 1.0 bêta 4).
  // Un changement de CONTENU se fait dans reprendreDonnees(), plus bas, sans toucher à la version.
}

let ouverture = null;

// Page périmée : la base du téléphone est plus récente que cette page (une version plus neuve de l'appli l'a montée de version,
// ici ou dans une autre fenêtre). L'appli ne doit alors ni travailler en mémoire ni se présenter comme neuve : elle le dit et demande de recharger.
const MESSAGE_PERIMEE = 'Cette page vient d\'une version plus ancienne de l\'appli. Recharge-la : tes séries sont gardées et t\'attendent.';
let perimee = false, surPerimee = null;
export function pagePerimee() { return perimee; }
export function quandPerimee(f) { surPerimee = f; if (perimee) f(); }
function signalerPerimee() { perimee = true; if (surPerimee) surPerimee(); }

// Quand le navigateur refuse IndexedDB (navigation privée, page affichée dans un cadre), l'appli marche quand même :
// les données vivent alors en mémoire et sont perdues à la fermeture. L'appli le dit sur l'accueil.
let memoire = null;
export function sansStockage() { return memoire !== null; }

function ouvrirBase() {
  if (ouverture) return ouverture;
  ouverture = new Promise((ok, ko) => {
    if (!globalThis.indexedDB) { ko(new Error('Ce navigateur ne permet pas de garder tes séries. Essaie avec Safari ou Chrome, hors navigation privée.')); return; }
    setTimeout(() => ko(new Error('Les données du téléphone ne répondent pas.')), 4000);
    const demande = indexedDB.open(NOM_BASE, VERSION_BASE);
    demande.onupgradeneeded = (ev) => migrer(demande.result, ev.oldVersion, demande.transaction);
    demande.onsuccess = () => {
      // Une autre fenêtre demande une version plus récente : on libère la base au lieu de la bloquer.
      demande.result.onversionchange = () => { demande.result.close(); ouverture = null; signalerPerimee(); };
      ok(demande.result);
    };
    demande.onerror = () => {
      if (demande.error && demande.error.name === 'VersionError') { signalerPerimee(); ko(new Error(MESSAGE_PERIMEE)); return; }
      ko(new Error('Impossible d\'ouvrir tes données sur ce téléphone. Libère un peu de place, puis recharge la page.'));
    };
    demande.onblocked = () => ko(new Error('L\'appli est ouverte dans un autre onglet avec une version plus ancienne. Ferme l\'autre onglet, puis recharge.'));
  });
  ouverture.catch(() => { ouverture = null; });
  return ouverture;
}

// Rend la base, ou null si l'appli travaille en mémoire.
export async function ouvrir() {
  if (perimee) throw new Error(MESSAGE_PERIMEE);
  if (memoire) return null;
  try {
    return await ouvrirBase();
  } catch (err) {
    if (perimee) throw err;
    memoire = { reglages: new Map(), seances: new Map(), series: new Map(), impacts: new Map(), armes: new Map(), munitions: new Map(), carnet_tirs: new Map(), matchs: new Map(), minuteur_programmes: new Map() };
    return null;
  }
}

function fini(transaction) {
  return new Promise((ok, ko) => {
    transaction.oncomplete = () => ok();
    transaction.onerror = () => ko(transaction.error || new Error('Écriture refusée.'));
    transaction.onabort = () => ko(transaction.error || new Error('Écriture annulée : il n\'y a peut-être plus de place sur le téléphone.'));
  });
}

function reponse(demande) {
  return new Promise((ok, ko) => { demande.onsuccess = () => ok(demande.result); demande.onerror = () => ko(demande.error); });
}

export function identifiant() {
  if (globalThis.crypto && crypto.randomUUID) return crypto.randomUUID();
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
}

// Jour du tir tel que vécu par le tireur : AAAA-MM-JJ à l'heure du téléphone.
export function dateLocale(d = new Date()) {
  const deux = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${deux(d.getMonth() + 1)}-${deux(d.getDate())}`;
}

export async function lireReglage(cle, defaut = null) {
  const base = await ouvrir();
  if (!base) return memoire.reglages.has(cle) ? memoire.reglages.get(cle) : defaut;
  const ligne = await reponse(base.transaction('reglages').objectStore('reglages').get(cle));
  return ligne ? ligne.valeur : defaut;
}

export async function ecrireReglage(cle, valeur) {
  const base = await ouvrir();
  if (!base) { if (valeur === null || valeur === undefined) memoire.reglages.delete(cle); else memoire.reglages.set(cle, valeur); return; }
  const t = base.transaction('reglages', 'readwrite');
  if (valeur === null || valeur === undefined) t.objectStore('reglages').delete(cle);
  else t.objectStore('reglages').put({ cle, valeur, modifie_le: new Date().toISOString() });
  await fini(t);
}

// Une série enregistrée de nouveau sous le même identifiant (série interrompue reprise après une page fermée en plein
// enregistrement) garde la sortie de cartouches déjà notée : sans cela, ses cartouches sortiraient une seconde fois.
const dejaSorti = (ancienne) => (ancienne && ancienne.munition ? { munition: ancienne.munition } : {});

// Enregistre une série terminée et ses impacts, d'un seul bloc. Crée la séance du jour si elle n'existe pas.
// impacts : [{ xMm, yMm, t, origine, points }] ; rend l'identifiant de la série.
// suite, facultatif, fait entrer dans le même bloc ce qui va avec la série : tout est écrit, ou rien.
//   stock : la série sort ses cartouches du lot « lot » (ou d'aucun), pour « cartouches » coups ;
//   brouillon : la série interrompue gardée en filet de sécurité est effacée, si c'est bien celle-ci.
// Avec des écritures séparées, une page fermée entre deux laissait une série sans ses cartouches (troisième contrôle
// indépendant de la 1.0 bêta 6), et l'accueil pouvait la présenter comme « interrompue » alors qu'elle était gardée.
export async function enregistrerSerie(serie, impacts, suite = {}) {
  const base = await ouvrir();
  const maintenant = new Date().toISOString();
  const jour = dateLocale(new Date(serie.debut_le));
  const laSienne = (attente, id) => !!attente && (!attente.id || attente.id === id);
  if (!base) {
    const id = serie.id || identifiant(), ancienne = memoire.series.get(id);
    let ligne = { ...serie, id, seance_id: jour, nb_impacts: impacts.length, etat: 'terminee', cree_le: maintenant, modifie_le: maintenant, ...dejaSorti(ancienne) };
    if (suite.stock) ligne = await reglerMunitions(ligne, suite.lot || null, suite.cartouches, {}, async (i) => memoire.munitions.get(i), (l) => memoire.munitions.set(l.id, l));
    memoire.series.set(id, ligne);
    memoire.impacts.set(id, impacts.map((m, i) => ({ n: i + 1, xMm: m.xMm, yMm: m.yMm, t: Number.isFinite(m.t) ? Math.round(m.t) : null, origine: m.origine || 'detecte', points: m.points ?? null })));
    if (suite.brouillon && laSienne(memoire.reglages.get('brouillon'), id)) memoire.reglages.delete('brouillon');
    return id;
  }
  const t = base.transaction(['seances', 'series', 'impacts', 'munitions', 'reglages'], 'readwrite');
  const seances = t.objectStore('seances'), series = t.objectStore('series'), lots = t.objectStore('munitions'), reglages = t.objectStore('reglages');
  const duJour = await reponse(seances.index('date_locale').getAll(jour));
  let seance = duJour[0];
  if (!seance) {
    seance = { id: identifiant(), debut_le: serie.debut_le, date_locale: jour, lieu: null, notes: null, cree_le: maintenant, modifie_le: maintenant };
    seances.put(seance);
  }
  const id = serie.id || identifiant();
  const ancienne = serie.id ? await reponse(series.get(id)) : null;
  let ligne = { ...serie, id, seance_id: seance.id, nb_impacts: impacts.length, etat: 'terminee', cree_le: serie.cree_le || maintenant, modifie_le: maintenant, ...dejaSorti(ancienne) };
  if (suite.stock) ligne = await reglerMunitions(ligne, suite.lot || null, suite.cartouches, {}, (i) => reponse(lots.get(i)), (l) => lots.put(l));
  series.put(ligne);
  const magasin = t.objectStore('impacts');
  for (const cle of await reponse(magasin.index('serie_id').getAllKeys(id))) magasin.delete(cle);
  impacts.forEach((m, i) => magasin.put({
    id: `${id}:${i + 1}`, serie_id: id, ordre: i + 1, x: m.xMm, y: m.yMm,   // millimètres autour du centre de la cible, y vers le bas
    origine: m.origine || 'detecte', instant_ms: Number.isFinite(m.t) ? Math.round(m.t) : null, points: m.points ?? null,
  }));
  if (suite.brouillon) {
    const attente = await reponse(reglages.get('brouillon'));
    if (attente && laSienne(attente.valeur, id)) reglages.delete('brouillon');
  }
  await fini(t);
  return id;
}

export async function majSerie(id, champs) {
  const base = await ouvrir();
  if (!base) { if (memoire.series.has(id)) memoire.series.set(id, { ...memoire.series.get(id), ...champs }); return; }
  const t = base.transaction('series', 'readwrite');
  const magasin = t.objectStore('series');
  const serie = await reponse(magasin.get(id));
  if (serie) magasin.put({ ...serie, ...champs, modifie_le: new Date().toISOString() });
  await fini(t);
}

// Change le jour d'une série (une photo analysée un autre jour que celui du tir). jour : « 2026-12-24 ».
// La série passe dans la séance de ce jour-là, créée au besoin ; l'heure n'est plus connue, elle est mise à midi.
export async function daterSerie(id, jour) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(jour) || Number.isNaN(new Date(`${jour}T12:00:00`).getTime())) throw new Error('Date illisible.');
  const base = await ouvrir(), maintenant = new Date().toISOString(), debut = new Date(`${jour}T12:00:00`).toISOString();
  if (!base) { if (memoire.series.has(id)) memoire.series.set(id, { ...memoire.series.get(id), debut_le: debut, seance_id: jour, date_corrigee: true, modifie_le: maintenant }); return; }
  const t = base.transaction(['seances', 'series'], 'readwrite');
  const seances = t.objectStore('seances'), series = t.objectStore('series');
  const serie = await reponse(series.get(id));
  if (serie) {
    let seance = (await reponse(seances.index('date_locale').getAll(jour)))[0];
    if (!seance) { seance = { id: identifiant(), debut_le: debut, date_locale: jour, lieu: null, notes: null, cree_le: maintenant, modifie_le: maintenant }; seances.put(seance); }
    series.put({ ...serie, debut_le: debut, seance_id: seance.id, date_corrigee: true, modifie_le: maintenant });
  }
  await fini(t);
}

// Séries de la plus récente à la plus ancienne.
export async function listerSeries() {
  const base = await ouvrir();
  const toutes = base ? await reponse(base.transaction('series').objectStore('series').getAll()) : [...memoire.series.values()];
  return toutes.sort((a, b) => (a.debut_le < b.debut_le ? 1 : -1));
}

// Les impacts de toutes les séries, lus d'un seul coup : série → [{ n, xMm, yMm }], dans l'ordre du tir. Sert aux vignettes
// des listes : une lecture par série ferait attendre l'historique d'un tireur assidu.
export async function listerImpacts() {
  const base = await ouvrir();
  const par = new Map();
  if (!base) {
    for (const [id, impacts] of memoire.impacts) par.set(id, impacts.map((m) => ({ n: m.n, xMm: m.xMm, yMm: m.yMm })));
    return par;
  }
  for (const m of await reponse(base.transaction('impacts').objectStore('impacts').getAll())) {
    if (!par.has(m.serie_id)) par.set(m.serie_id, []);
    par.get(m.serie_id).push({ n: m.ordre, xMm: m.x, yMm: m.y });
  }
  for (const impacts of par.values()) impacts.sort((a, b) => a.n - b.n);
  return par;
}

export async function lireSerie(id) {
  const base = await ouvrir();
  if (!base) return memoire.series.has(id) ? { serie: memoire.series.get(id), impacts: memoire.impacts.get(id) || [] } : null;
  const t = base.transaction(['series', 'impacts']);
  const serie = await reponse(t.objectStore('series').get(id));
  if (!serie) return null;
  const impacts = await reponse(t.objectStore('impacts').index('serie_id').getAll(id));
  impacts.sort((a, b) => a.ordre - b.ordre);
  return { serie, impacts: impacts.map((m) => ({ n: m.ordre, xMm: m.x, yMm: m.y, t: m.instant_ms, origine: m.origine, points: m.points })) };
}

export async function supprimerSerie(id) {
  const base = await ouvrir();
  if (!base) { memoire.series.delete(id); memoire.impacts.delete(id); return; }
  const t = base.transaction(['series', 'impacts'], 'readwrite');
  t.objectStore('series').delete(id);
  const curseur = t.objectStore('impacts').index('serie_id').openKeyCursor(IDBKeyRange.only(id));
  curseur.onsuccess = () => { const c = curseur.result; if (c) { t.objectStore('impacts').delete(c.primaryKey); c.continue(); } };
  await fini(t);
}

// --- Fiches simples : armes, munitions, carnet de tir, matchs, programmes du minuteur. Une ligne par objet, identifiée par `id`. ---
const FICHES = ['armes', 'munitions', 'carnet_tirs', 'matchs', 'minuteur_programmes'];
function magasinFiches(nom) { if (!FICHES.includes(nom)) throw new Error(`Magasin inconnu : ${nom}`); return nom; }

export async function listerFiches(magasin) {
  const base = await ouvrir(), nom = magasinFiches(magasin);
  const lignes = base ? await reponse(base.transaction(nom).objectStore(nom).getAll()) : [...memoire[nom].values()];
  return lignes.sort((a, b) => (a.cree_le < b.cree_le ? -1 : 1));
}

// Crée la fiche si elle n'a pas d'identifiant, la remplace sinon. Rend la fiche enregistrée.
export async function ecrireFiche(magasin, fiche) {
  const base = await ouvrir(), nom = magasinFiches(magasin), maintenant = new Date().toISOString();
  const ligne = { ...fiche, id: fiche.id || identifiant(), cree_le: fiche.cree_le || maintenant, modifie_le: maintenant };
  if (!base) { memoire[nom].set(ligne.id, ligne); return ligne; }
  const t = base.transaction(nom, 'readwrite');
  t.objectStore(nom).put(ligne);
  await fini(t);
  return ligne;
}

export async function supprimerFiche(magasin, id) {
  const base = await ouvrir(), nom = magasinFiches(magasin);
  if (!base) { memoire[nom].delete(id); return; }
  const t = base.transaction(nom, 'readwrite');
  t.objectStore(nom).delete(id);
  await fini(t);
}

// --- Munitions : ce qui sort d'un lot est écrit dans le même bloc que la série ou le match qui le consomme. ---
// Avec des écritures séparées, une page fermée entre deux laissait un stock baissé sans trace dans la série ou le match :
// à la reprise, les cartouches sortaient une seconde fois (second contrôle indépendant de la 1.0 bêta 6).

// Ce qu'un lot donne pour un nombre de coups, sans jamais passer sous zéro.
// Rend { lot, note } : le lot mis à jour (le même objet si rien ne sort) et ce que la série ou le match en retient.
function sortie(lot, cartouches) {
  const avant = Math.max(0, Number(lot.stock) || 0), sorties = cartouches > 0 ? Math.min(avant, Math.round(cartouches)) : 0;
  return { lot: sorties ? { ...lot, stock: avant - sorties, modifie_le: new Date().toISOString() } : lot,
    note: { id: lot.id, nom: lot.designation, cartouches, sorties, avant, reste: avant - sorties } };
}

// La série telle qu'elle doit être écrite pour porter la sortie de ses cartouches du lot voulu, avec « champs » en plus.
// lireLot et ecrireLot donnent accès aux lots, dans le bloc d'écriture en cours.
async function reglerMunitions(serie, idLot, cartouches, champs, lireLot, ecrireLot) {
  const ancien = serie.munition || null, ligne = { ...serie, ...champs, modifie_le: new Date().toISOString() };
  if ((ancien ? ancien.id : null) === (idLot || null)) return ligne;   // déjà sorti de ce lot, ou rien à sortir : le stock ne bouge pas
  if (ancien) {
    const lot = await lireLot(ancien.id), nombre = Math.round(ancien.sorties ?? ancien.cartouches) || 0;
    if (lot && nombre > 0) ecrireLot({ ...lot, stock: Math.max(0, Number(lot.stock) || 0) + nombre, modifie_le: new Date().toISOString() });
    ligne.munition = null;
  }
  const lot = idLot ? await lireLot(idLot) : null;
  if (lot) { const r = sortie(lot, cartouches); if (r.lot !== lot) ecrireLot(r.lot); ligne.munition = r.note; }
  return ligne;
}

// Fait porter à une série la sortie de ses cartouches du lot voulu, et note « champs » dans la série, d'un seul bloc.
// - la série porte déjà une sortie de ce lot : le stock ne bouge pas ;
// - elle en porte une d'un autre lot : ces cartouches y retournent, puis sortent du nouveau ;
// - idLot nul : ce qui était sorti retourne dans son lot.
// Rend la série mise à jour, ou null si elle n'existe plus.
export async function munitionsDeSerie(idSerie, idLot, cartouches, champs = {}) {
  const base = await ouvrir();
  if (!base) {
    const serie = memoire.series.get(idSerie);
    if (!serie) return null;
    const ligne = await reglerMunitions(serie, idLot, cartouches, champs, async (id) => memoire.munitions.get(id), (l) => memoire.munitions.set(l.id, l));
    memoire.series.set(idSerie, ligne);
    return ligne;
  }
  const t = base.transaction(['series', 'munitions'], 'readwrite');
  const series = t.objectStore('series'), lots = t.objectStore('munitions');
  const serie = await reponse(series.get(idSerie));
  let ligne = null;
  if (serie) { ligne = await reglerMunitions(serie, idLot, cartouches, champs, (id) => reponse(lots.get(id)), (l) => lots.put(l)); series.put(ligne); }
  await fini(t);
  return ligne;
}

// Corrige le nombre de coups tirés d'une série (un coup hors du carton ne laisse pas d'impact), d'un seul bloc avec le lot :
// si la série a sorti ses cartouches d'un lot, le lot suit l'écart, sans passer sous zéro. Rejouée avec le même nombre,
// la correction ne change plus rien. Rend la série mise à jour, ou null si elle n'existe plus.
function corrigerCoups(serie, coups, lot) {
  const n = Math.round(coups), ligne = { ...serie, coups_annonces: n, modifie_le: new Date().toISOString() }, mu = serie.munition || null;
  if (!mu) return { ligne, lot: null };
  const avant = Math.round(mu.sorties ?? mu.cartouches) || 0;
  if (!lot) return { ligne: { ...ligne, munition: { ...mu, cartouches: n } }, lot: null };   // lot supprimé depuis : la série garde ce qui en était sorti
  const stock = Math.max(0, Number(lot.stock) || 0), sorties = n >= avant ? avant + Math.min(n - avant, stock) : n;
  ligne.munition = { ...mu, cartouches: n, sorties, reste: mu.avant - sorties, ...(sorties < n ? { avant: sorties, reste: 0 } : {}) };
  return { ligne, lot: sorties === avant ? null : { ...lot, stock: stock - (sorties - avant), modifie_le: new Date().toISOString() } };
}
export async function coupsDeSerie(idSerie, coups) {
  if (!Number.isFinite(coups) || coups < 1) throw new Error('Nombre de coups illisible.');
  const base = await ouvrir();
  if (!base) {
    const serie = memoire.series.get(idSerie);
    if (!serie) return null;
    const r = corrigerCoups(serie, coups, serie.munition ? memoire.munitions.get(serie.munition.id) : null);
    if (r.lot) memoire.munitions.set(r.lot.id, r.lot);
    memoire.series.set(idSerie, r.ligne);
    return r.ligne;
  }
  const t = base.transaction(['series', 'munitions'], 'readwrite');
  const series = t.objectStore('series'), lots = t.objectStore('munitions');
  const serie = await reponse(series.get(idSerie));
  let ligne = null;
  if (serie) {
    const r = corrigerCoups(serie, coups, serie.munition ? await reponse(lots.get(serie.munition.id)) : null);
    if (r.lot) lots.put(r.lot);
    series.put(r.ligne); ligne = r.ligne;
  }
  await fini(t);
  return ligne;
}

// Garde un match, sort ses cartouches du lot et efface le match en attente si c'est bien lui : tout est fait, ou rien.
// fiche : le match, avec son identifiant, sans le champ « munition ». idLot, coups : le lot de l'arme et les coups tirés.
// Rend { deja: true } si ce match était déjà gardé (autre fenêtre, ou reprise après une page fermée), sinon { fiche, munition }.
export async function garderMatch(fiche, idLot, coups) {
  const base = await ouvrir(), maintenant = new Date().toISOString();
  const leSien = (attente) => !!attente && (!attente.id || attente.id === fiche.id);
  if (!base) {
    const deja = memoire.matchs.has(fiche.id), lot = !deja && idLot && coups > 0 ? memoire.munitions.get(idLot) : null;
    const r = lot ? sortie(lot, coups) : null, ligne = deja ? null : { ...fiche, munition: r ? r.note : null, cree_le: maintenant, modifie_le: maintenant };
    if (r && r.lot !== lot) memoire.munitions.set(lot.id, r.lot);
    if (ligne) memoire.matchs.set(ligne.id, ligne);
    if (leSien(memoire.reglages.get('match_en_cours'))) memoire.reglages.delete('match_en_cours');
    return deja ? { deja: true } : { fiche: ligne, munition: ligne.munition };
  }
  const t = base.transaction(['matchs', 'munitions', 'reglages'], 'readwrite');
  const matchs = t.objectStore('matchs'), lots = t.objectStore('munitions'), reglages = t.objectStore('reglages');
  const deja = !!(await reponse(matchs.get(fiche.id)));
  let ligne = null;
  if (!deja) {
    const lot = idLot && coups > 0 ? await reponse(lots.get(idLot)) : null, r = lot ? sortie(lot, coups) : null;
    if (r && r.lot !== lot) lots.put(r.lot);
    ligne = { ...fiche, munition: r ? r.note : null, cree_le: maintenant, modifie_le: maintenant };
    matchs.put(ligne);
  }
  const attente = await reponse(reglages.get('match_en_cours'));
  if (attente && leSien(attente.valeur)) reglages.delete('match_en_cours');
  await fini(t);
  return deja ? { deja: true } : { fiche: ligne, munition: ligne.munition };
}

// Nom libre pour une fiche : « Mon arme », puis « Mon arme (2) »… si le nom est déjà pris.
export function nomLibre(voulu, fiches, cle = 'nom') {
  const pris = new Set(fiches.map((f) => String(f[cle] || '').trim().toLowerCase()));
  if (!pris.has(voulu.toLowerCase())) return voulu;
  for (let n = 2; ; n++) if (!pris.has(`${voulu} (${n})`.toLowerCase())) return `${voulu} (${n})`;
}

// Reprise du contenu gardé par les versions précédentes, à chaque ouverture, sans monter la version de la base.
// Jusqu'à la 1.0 bêta 3, l'appli ne connaissait qu'une arme, sans nom, gardée dans le réglage « arme ». Elle devient une fiche,
// et le réglage pointe vers elle. Une page restée ouverte dans une ancienne version peut réécrire ce réglage sans identifiant :
// on le reprend alors de nouveau, sans créer de doublon. Rend l'arme en cours, ou null.
export async function reprendreDonnees() {
  const base = await ouvrir();
  // Décision, sans rien écrire : la fiche à garder pour cette arme, et s'il faut l'écrire. `fiches` : les fiches existantes.
  const decider = (arme, fiches) => {
    const valeurs = { clicValeur: arme.clicValeur, clicUnite: arme.clicUnite, distanceM: arme.distanceM, calibreMm: arme.calibreMm };
    const meme = fiches.find((f) => f.clicValeur === arme.clicValeur && f.clicUnite === arme.clicUnite && f.distanceM === arme.distanceM && f.calibreMm === arme.calibreMm);
    if (meme) return { fiche: meme, ecrire: false };
    // Une seule fiche et des valeurs différentes : c'est la même arme, modifiée depuis l'ancienne version.
    const maintenant = new Date().toISOString();
    if (fiches.length === 1) return { fiche: { ...fiches[0], ...valeurs, modifie_le: maintenant }, ecrire: true };
    return { fiche: { nom: nomLibre('Mon arme', fiches), munition_id: null, ...valeurs, id: identifiant(), cree_le: maintenant, modifie_le: maintenant }, ecrire: true };
  };
  const enCours = (f) => ({ id: f.id, nom: f.nom, clicValeur: f.clicValeur, clicUnite: f.clicUnite, distanceM: f.distanceM, calibreMm: f.calibreMm, munition_id: f.munition_id || null });
  const parDate = (lignes) => lignes.sort((x, y) => (x.cree_le < y.cree_le ? -1 : 1));
  if (!base) {
    const arme = memoire.reglages.has('arme') ? memoire.reglages.get('arme') : null;
    if (!arme || arme.id) return arme;
    const { fiche, ecrire } = decider(arme, parDate([...memoire.armes.values()]));
    if (ecrire) memoire.armes.set(fiche.id, fiche);
    memoire.reglages.set('arme', enCours(fiche));
    return enCours(fiche);
  }
  // Lecture, décision et écriture dans UNE seule transaction sur les deux magasins : deux pages ouvertes au même instant
  // passent l'une après l'autre, et la seconde trouve le travail déjà fait (contre-essai de la 1.0 bêta 4, défaut N1).
  return new Promise((ok, ko) => {
    const t = base.transaction(['reglages', 'armes'], 'readwrite'), reglages = t.objectStore('reglages'), armes = t.objectStore('armes');
    let rendu = null;
    const lecture = reglages.get('arme');
    lecture.onsuccess = () => {
      const ligne = lecture.result, arme = ligne ? ligne.valeur : null;
      if (!arme || arme.id) { rendu = arme || null; return; }
      const toutes = armes.getAll();
      toutes.onsuccess = () => {
        const { fiche, ecrire } = decider(arme, parDate(toutes.result));
        if (ecrire) armes.put(fiche);
        rendu = enCours(fiche);
        reglages.put({ cle: 'arme', valeur: rendu, modifie_le: new Date().toISOString() });
      };
    };
    t.oncomplete = () => ok(rendu);
    t.onerror = () => ko(t.error || new Error('Lecture des données impossible.'));
    t.onabort = () => ko(t.error || new Error('Écriture annulée : il n\'y a peut-être plus de place sur le téléphone.'));
  });
}

// Demande au navigateur de ne pas effacer les données de l'appli quand la place manque.
export async function demanderStockageDurable() {
  try { return !!(navigator.storage && navigator.storage.persist && await navigator.storage.persist()); } catch { return false; }
}
