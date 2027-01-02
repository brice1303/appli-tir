// Minuteur : du programme (libre, ou épreuve du TAR) à la suite des étapes à dérouler, puis au score d'un match.
// JavaScript pur, sans accès au navigateur : tourne aussi dans Node pour les tests.

// Sons fournis. Le tireur peut aussi importer les siens : leur nom commence alors par « son: ».
export const SONS = [['aucun', 'Aucun son'], ['bip-court', 'Bip court'], ['bip-long', 'Bip long'], ['bip-grave', 'Bip grave'], ['bip-grave-long', 'Bip grave long'], ['double-bip', 'Deux bips'], ['triple-bip', 'Trois bips']];
// Son de chaque commandement du TAR, tant que le tireur n'a rien choisi.
export const SONS_TAR = { chargez: 'bip-grave', attention: 'bip-court', tirez: 'bip-long', stop: 'double-bip' };
export const COMMANDEMENTS = [['chargez', 'Chargez'], ['attention', 'Attention'], ['tirez', 'Tirez'], ['stop', 'Stop']];
export const LIMITES = { phases: 30, duree_s: 3600, tours: 50, nom: 40, depart_s: 120 };

const estSon = (s) => typeof s === 'string' && (SONS.some(([id]) => id === s) || /^son:[\w-]{1,40}$/.test(s));

// « 90 » comme « 1:30 » : rend des secondes entières, ou NaN. Les heures ne se saisissent pas : « 1h30 » est refusé,
// au lieu d'être pris pour une minute trente. « 1.30 » et « 1,30 » aussi : on ne sait pas s'il s'agit d'une minute trente
// ou d'une minute et demie.
export function lireDuree(texte) {
  const t = String(texte ?? '').replace(/[\s\u00a0\u202f]/g, '');
  let m = /^(\d{1,4})$/.exec(t);
  if (m) return Number(m[1]);
  m = /^(\d{1,3})[:m](\d{2})$/.exec(t.replace('min', 'm'));
  if (m && Number(m[2]) < 60) return Number(m[1]) * 60 + Number(m[2]);
  return NaN;
}

// 95 → « 1 min 35 s » ; 60 → « 1 min » ; 20 → « 20 s ».
export function ecrireDuree(s) {
  const t = Math.round(s), min = Math.floor(t / 60), sec = t % 60;
  if (!min) return `${sec} s`;
  return sec ? `${min} min ${sec} s` : `${min} min`;
}

// Temps restant affiché : « 4:59 », et les dixièmes sous dix secondes (« 7,4 »).
export function ecrireReste(ms) {
  const v = Math.max(0, ms);
  if (v < 10000) return (Math.ceil(v / 100) / 10).toFixed(1).replace('.', ',');
  const s = Math.ceil(v / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

// --- Programme libre ------------------------------------------------------------------------------------------

// Le programme proposé pour commencer : il suffit de l'enregistrer.
export function programmeNeuf() {
  return { nom: '', depart: { mode: 'fixe', s: 5, max_s: 10 }, tours: 5, phases: [{ nom: 'Tir', duree_s: 20, tir: true, son: 'bip-long' }, { nom: 'Repos', duree_s: 40, tir: false, son: 'double-bip' }] };
}

// Rend la liste des erreurs d'un programme libre : [{ champ, texte }]. Liste vide : le programme est bon.
// champ vaut « nom », « tours », « depart », « depart-max », « phases », ou « nom-3 » et « duree-3 » pour la quatrième étape.
export function verifierProgramme(p) {
  const err = [], entier = (v, min, max) => Number.isInteger(v) && v >= min && v <= max;
  if (!p || typeof p !== 'object') return [{ champ: 'nom', texte: 'Programme illisible.' }];
  const nom = String(p.nom ?? '').trim();
  if (!nom) err.push({ champ: 'nom', texte: 'Donne un nom à ce programme.' });
  else if (nom.length > LIMITES.nom) err.push({ champ: 'nom', texte: `Le nom fait ${LIMITES.nom} caractères au plus.` });
  if (!entier(p.tours, 1, LIMITES.tours)) err.push({ champ: 'tours', texte: `Indique un nombre de tours, de 1 à ${LIMITES.tours}.` });
  const d = p.depart || {};
  if (!['aucun', 'fixe', 'hasard'].includes(d.mode)) err.push({ champ: 'depart', texte: 'Choisis comment le programme démarre.' });
  else if (d.mode !== 'aucun') {
    if (!entier(d.s, 1, LIMITES.depart_s)) err.push({ champ: 'depart', texte: `Indique un délai en secondes, de 1 à ${LIMITES.depart_s}.` });
    else if (d.mode === 'hasard' && !(entier(d.max_s, 1, LIMITES.depart_s) && d.max_s > d.s)) err.push({ champ: 'depart-max', texte: `Le délai le plus long doit dépasser le plus court, sans passer ${LIMITES.depart_s} secondes.` });
  }
  if (!Array.isArray(p.phases) || !p.phases.length) err.push({ champ: 'phases', texte: 'Ajoute au moins une étape.' });
  else if (p.phases.length > LIMITES.phases) err.push({ champ: 'phases', texte: `Un programme a ${LIMITES.phases} étapes au plus.` });
  else p.phases.forEach((ph, i) => {
    const n = String(ph.nom ?? '').trim();
    if (!n) err.push({ champ: `nom-${i}`, texte: 'Donne un nom à cette étape, par exemple « Tir ».' });
    else if (n.length > LIMITES.nom) err.push({ champ: `nom-${i}`, texte: `Le nom fait ${LIMITES.nom} caractères au plus.` });
    if (!entier(ph.duree_s, 1, LIMITES.duree_s)) err.push({ champ: `duree-${i}`, texte: 'Indique une durée : des secondes (20) ou des minutes et secondes (1:30), une heure au plus.' });
    if (!estSon(ph.son)) err.push({ champ: `son-${i}`, texte: 'Choisis un son dans la liste.' });
  });
  return err;
}

// Durée d'un programme libre, sans le délai de départ.
export const dureeProgramme = (p) => p.tours * p.phases.reduce((s, ph) => s + ph.duree_s, 0);

// Étapes d'un programme libre. hasard() rend un nombre de 0 à 1 : il fixe le délai de départ « au hasard ».
// Une étape : { mot, detail, duree_s (null : on attend le tireur), tir, son, passable, cache, attente }.
export function deroulerLibre(p, hasard = Math.random) {
  const etapes = [], d = p.depart || { mode: 'aucun' };
  if (d.mode === 'fixe') etapes.push({ mot: 'PRÊT', detail: 'Départ dans un instant', duree_s: d.s, tir: false, son: 'aucun' });
  // Délai au hasard, au dixième de seconde : le temps restant n'est pas montré, sinon il n'y a plus de surprise.
  if (d.mode === 'hasard') etapes.push({ mot: 'PRÊT', detail: 'Départ à tout moment', duree_s: Math.round((d.s + hasard() * (d.max_s - d.s)) * 10) / 10, tir: false, son: 'aucun', cache: true });
  for (let tour = 1; tour <= p.tours; tour += 1) {
    for (const ph of p.phases) etapes.push({ mot: String(ph.nom).trim().toLocaleUpperCase('fr-FR'), detail: p.tours > 1 ? `Tour ${tour} sur ${p.tours}` : '', duree_s: ph.duree_s, tir: !!ph.tir, son: ph.son });
  }
  etapes.push({ mot: 'TERMINÉ', detail: p.nom, duree_s: null, tir: false, son: 'triple-bip', attente: { type: 'fin' } });
  return etapes;
}

// --- Épreuves du TAR --------------------------------------------------------------------------------------------

const majuscule = (t) => t.charAt(0).toLocaleUpperCase('fr-FR') + t.slice(1);
const libelleSerie = (ph, s) => `${majuscule(ph.nom)}${ph.series > 1 ? `, série ${s} sur ${ph.series}` : ''}`;

// Étapes d'une épreuve du TAR, telles que le règlement les donne. cibles : le catalogue, pour savoir quelles séries se tirent sur gongs.
// Chaque série : chargement, « attention » s'il y en a un, tir, puis « stop », où l'appli attend le tireur (gongs tombés, puis série suivante).
export function deroulerEpreuve(ep, cibles, sons = SONS_TAR) {
  const son = { ...SONS_TAR, ...sons };
  // La préparation commence par un bip court : le tireur sait que le minuteur est parti, et que le son marche.
  const etapes = [{ mot: 'PRÉPARATION', detail: `${ecrireDuree(ep.preparation_s)} avant la première série`, duree_s: ep.preparation_s, tir: false, son: 'bip-court', passable: true }];
  const nbSeries = ep.phases.reduce((n, ph) => n + ph.series, 0);
  let rang = 0;   // rang de la série dans l'épreuve, essais compris : « série 3 sur 6 »
  ep.phases.forEach((ph, k) => {
    const cible = cibles.find((c) => c.id === ph.cible), gongs = !!cible && cible.famille === 'plaques';
    for (let s = 1; s <= ph.series; s += 1) {
      rang += 1;
      const nom = libelleSerie(ph, s), quoi = `${ph.coups_par_serie} coups en ${ecrireDuree(ph.duree_s)}`, ou = { rang, nbSeries };
      etapes.push({ mot: 'CHARGEZ', detail: `${nom} : ${quoi}`, duree_s: ph.chargement_s, tir: false, son: son.chargez, passable: true, ...ou });
      if (ph.attention_s) etapes.push({ mot: 'ATTENTION', detail: nom, duree_s: ph.attention_s, tir: false, son: son.attention, ...ou });
      etapes.push({ mot: 'TIREZ', detail: `${nom} : ${quoi}`, duree_s: ph.duree_s, tir: true, son: son.tirez, ...ou });
      const attente = gongs && ph.compte
        ? { type: 'gongs', phase: k, serie: s, nom, points: ep.points_par_gong, rangs: cible.plaques.jeux.map((j) => ({ distance_m: j.distance_m, nombre: j.nombre })) }
        : { type: 'suite', phase: k, serie: s, nom };
      etapes.push({ mot: 'STOP', detail: 'Déchargez.', duree_s: null, tir: false, son: son.stop, attente, ...ou });
    }
  });
  etapes[etapes.length - 1].attente.derniere = true;
  return etapes;
}

// Une épreuve recopiée en programme libre, pour la travailler autrement : mêmes temps, « stop » de dix secondes entre les séries.
export function copieLibre(ep, cibles, sons = SONS_TAR) {
  const phases = [];
  for (const et of deroulerEpreuve(ep, cibles, sons).slice(1)) {
    const nom = et.mot === 'STOP' ? 'Stop' : `${majuscule(et.mot.toLocaleLowerCase('fr-FR'))}${et.mot === 'TIREZ' ? ` ${ecrireDuree(et.duree_s)}` : ''}`;
    phases.push({ nom, duree_s: et.duree_s ?? 10, tir: et.tir, son: et.son });
  }
  return { nom: `${ep.id}, à ma façon`, depart: { mode: 'aucun', s: 5, max_s: 10 }, tours: 1, phases };
}

// Coups et score maximal d'une épreuve, recalculés d'après son déroulement.
export function totauxEpreuve(ep, cibles) {
  let coups = 0, max = 0, gongs = 0, precision = 0;
  for (const ph of ep.phases) {
    const cible = cibles.find((c) => c.id === ph.cible), n = ph.series * ph.coups_par_serie;
    coups += n;
    if (!ph.compte) continue;
    if (cible && cible.famille === 'plaques') { gongs += n; max += n * ep.points_par_gong; }
    else { const p = n * Math.max(...cible.zones.map((z) => z.valeur)); precision += p; max += p; }
  }
  return { coups, max, gongs, precision };
}

// Score d'un match : series = [{ phase, serie, tombes: [vrai ou faux par gong] }] ; precision : points sur la cible en carton, ou null s'ils ne sont pas encore saisis.
export function scoreMatch(ep, cibles, series, precision = null) {
  const T = totauxEpreuve(ep, cibles);
  const tombes = series.reduce((s, x) => s + x.tombes.filter(Boolean).length, 0), pointsGongs = tombes * ep.points_par_gong;
  const aPrecision = T.precision > 0, pr = aPrecision && Number.isFinite(precision) ? Math.max(0, Math.min(T.precision, Math.round(precision))) : null;
  return { tombes, gongs: T.gongs, pointsGongs, precision: pr, precisionMax: T.precision, total: pointsGongs + (pr ?? 0), max: T.max, complet: !aPrecision || pr !== null, coups: T.coups };
}

// --- Déroulement : où en est-on à l'instant t ? -----------------------------------------------------------------

// t : une horloge en millisecondes qui ne recule jamais (performance.now).
export function demarrer(etapes, t, depuis = 0) {
  return { etapes, i: depuis, debut: t, pause: null, fini: false };
}

// Fait avancer le déroulement jusqu'à l'instant t. Rend les numéros des étapes où l'on vient d'entrer (le plus souvent zéro ou un).
// Une étape qui finit en retard ne décale pas les suivantes : chacune part à l'heure prévue.
export function avancer(D, t) {
  const entrees = [];
  if (D.fini || D.pause !== null) return entrees;
  for (;;) {
    const et = D.etapes[D.i];
    if (et.duree_s === null || t - D.debut < et.duree_s * 1000) break;
    if (D.i >= D.etapes.length - 1) { D.fini = true; break; }
    D.debut += et.duree_s * 1000; D.i += 1; entrees.push(D.i);
  }
  return entrees;
}

// Temps restant de l'étape en cours, en millisecondes ; null si l'étape attend le tireur.
export function reste(D, t) {
  const et = D.etapes[D.i];
  if (et.duree_s === null) return null;
  return Math.max(0, et.duree_s * 1000 - ((D.pause ?? t) - D.debut));
}

// Passe à l'étape suivante tout de suite : fin d'une attente, ou étape que le tireur a le droit de passer.
export function suivante(D, t) {
  if (D.fini) return false;
  if (D.i >= D.etapes.length - 1) { D.fini = true; return false; }
  D.i += 1; D.debut = t; D.pause = null;
  return true;
}

// Reprend à l'étape i, comme si elle commençait à l'instant t : le téléphone a dormi, on revient au chargement de la série.
export function reprendreA(D, i, t) {
  D.i = Math.max(0, Math.min(D.etapes.length - 1, i)); D.debut = t; D.pause = null; D.fini = false;
}

export function mettreEnPause(D, t) { if (D.pause === null && !D.fini && D.etapes[D.i].duree_s !== null) D.pause = t; }
export function reprendre(D, t) { if (D.pause !== null) { D.debut += t - D.pause; D.pause = null; } }
