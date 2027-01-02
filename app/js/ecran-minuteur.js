// Écran « Minuteur » : épreuves du TAR, programmes libres, déroulement plein écran en vert et rouge, match sur gongs, sons.
import * as base from './base.js';
import * as M from './minuteur.js';
import * as sons from './sons.js';
import { erreurChamp, effacerErreurs, BLOC_ECHEC, tenter, confirmee, deuxTemps, ecrireJour, REBOND_MS } from './ecran-materiel.js';

let o = null;     // outils prêtés par l'appli : page, $, e, icone, etat, rendre, ouvrirFeuille, fermerFeuille, racine, nom
let tar = null;   // épreuves du TAR, chargées une fois
let C = null;     // déroulement en cours
let garde = false;
let ecriture = Promise.resolve();   // dernier effacement du match en cours : la liste l'attend avant de se dessiner
let lancement = false;              // un minuteur démarre : plus rien ne s'ouvre sur la liste, même sous un toucher double
const occupe = () => lancement || !!C;
const ROUTE_COURS = '#/minuteur/cours';
const GARDE_MS = REBOND_MS; // un bouton qui vient d'apparaître sous le doigt n'obéit pas tout de suite
const ARRET_MS = 4000;     // « Confirmer l'arrêt » se désarme seul
const RETARD_SON_MS = 1000; // une étape découverte plus tard ne sonne pas ; un « tirez » qui n'a pas sonné ne compte pas

export function brancherMinuteur(outils) { o = outils; }

const pluriel = (n, mot) => `${n} ${mot}${n > 1 ? 's' : ''}`;
const ecrirePages = (pages) => (pages.length > 1 ? `pages ${pages.slice(0, -1).join(', ')} et ${pages.at(-1)}` : `page ${pages[0]}`);
const tousLesSons = (importes) => [...M.SONS, ...importes.map((s) => [`son:${s.id}`, s.nom])];
function optionsSons(choisi, importes) {
  const liste = tousLesSons(importes);
  if (!liste.some(([v]) => v === choisi)) liste.push([choisi, 'Son supprimé']);
  return liste.map(([v, n]) => `<option value="${o.e(v)}"${v === choisi ? ' selected' : ''}>${o.e(n)}</option>`).join('');
}
const dureeSaisie = (s) => (s >= 60 ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}` : String(s));
const resumeProgramme = (p) => `${pluriel(p.phases.length, 'étape')} · ${pluriel(p.tours, 'tour')} · ${M.ecrireDuree(M.dureeProgramme(p))}`;
const cibles = () => o.etat.catalogue;
const sonsTar = async () => ({ ...M.SONS_TAR, ...((await base.lireReglage('sons_tar')) || {}) });
const AVIS_SANS_STOCKAGE = '<p class="message alerte" role="status" id="sans-stockage">Ici, rien n\'est gardé après la fermeture : programmes, sons importés et matchs seront perdus. Pour les garder, ouvre l\'appli dans Safari ou Chrome, hors navigation privée.</p>';

async function chargerEpreuves() {
  if (tar) return tar;
  const echec = 'Les épreuves du TAR n\'ont pas pu être chargées. Vérifie ta connexion, puis touche de nouveau l\'onglet Minuteur.';
  let r;
  try { r = await fetch('donnees/epreuves-tar.json'); } catch { throw new Error(echec); }   // réseau coupé : le navigateur donne un message en anglais
  if (!r.ok) throw new Error(echec);
  tar = await r.json();
  return tar;
}

const tombesDe = (s) => s.tombes.filter(Boolean).length;
// « 3 gongs sur 5, 15 points ».
const phraseGongs = (s, points) => `${pluriel(tombesDe(s), 'gong')} sur ${s.tombes.length}, ${pluriel(tombesDe(s) * points, 'point')}`;
const phraseTotal = (sc) => (sc.complet ? `${sc.total} sur ${sc.max}` : `${sc.total} sur ${sc.max}, précision à compléter`);

// Où reprendre un match interrompu : jamais en plein « attention » ou « tirez », on revient au chargement de la série.
function pointDeReprise(etapes, brouillon) {
  let i = Math.min(brouillon.i, etapes.length - 1);
  while (i > 0 && ['ATTENTION', 'TIREZ'].includes(etapes[i].mot)) i -= 1;
  const et = etapes[i], a = et.attente;
  const gongsANoter = !!a && a.type === 'gongs' && !brouillon.series.some((s) => s.phase === a.phase && s.serie === a.serie);
  return { i, et, gongsANoter, memeEtape: i === brouillon.i };
}

// --- Séries d'un match : les gongs tombés se corrigent série par série, avec deux boutons ------------------------

function blocSeries(series, points, id) {
  const { e } = o;
  if (!series.length) return '<p class="muet">Aucune série sur gongs notée.</p>';
  return `<ul class="series" id="${id}">${series.map((s, k) => `<li><span class="nom">${e(s.nom)}</span>
    <span class="pas"><button class="bouton secondaire compact" type="button" data-pas="-1" data-rang="${k}" aria-label="Un gong de moins : ${e(s.nom)}">−</button><output id="${id}-${k}" aria-live="polite">${e(phraseGongs(s, points))}</output><button class="bouton secondaire compact" type="button" data-pas="1" data-rang="${k}" aria-label="Un gong de plus : ${e(s.nom)}">+</button></span></li>`).join('')}</ul>`;
}
// Le nombre de gongs tombés change ; lesquels, on ne le garde plus : les premiers de la série sont cochés.
// depuis : l'heure d'apparition, prise avant de poser le voile, pour que cette garde ne dure jamais plus longtemps que lui.
function brancherSeries(dans, series, points, id, surChange, depuis) {
  dans.addEventListener('click', (ev) => {
    const b = ev.target.closest('[data-pas]');
    if (!b || performance.now() - depuis < GARDE_MS) return;   // apparus sous le doigt : pas tout de suite
    const s = series[Number(b.dataset.rang)], n = Math.max(0, Math.min(s.tombes.length, tombesDe(s) + Number(b.dataset.pas)));
    s.tombes = s.tombes.map((_, i) => i < n);
    dans.querySelector(`#${id}-${b.dataset.rang}`).textContent = phraseGongs(s, points);
    surChange();
  });
}

// Efface le match en attente s'il est bien celui-ci : un autre match a pu commencer pendant un enregistrement lent.
async function oublierMatchEnAttente(id) {
  const attente = await base.lireReglage('match_en_cours');
  if (attente && (!attente.id || attente.id === id)) await base.ecrireReglage('match_en_cours', null);
}

// --- Liste ------------------------------------------------------------------------------------------------------

export async function ecranMinuteur() {
  const { e, etat, icone, $ } = o;
  const moi = o.tour();
  await ecriture;
  await chargerEpreuves();
  // Un match en cours d'enregistrement n'apparaît pas ici à moitié : il s'écrit d'un seul bloc (base.garderMatch), et ces lectures
  // attendent la fin de ce bloc. Il est alors dans la liste des matchs gardés, et plus rien n'est à reprendre.
  const [programmes, matchs, brouillon] = await Promise.all([base.listerFiches('minuteur_programmes'), base.listerFiches('matchs'), base.lireReglage('match_en_cours')]);
  // Le règlement se charge par le réseau à la première ouverture : un autre onglet a pu être touché entre-temps.
  if (moi !== o.tour()) return;
  const annonce = o.annonceDe('minuteur');
  const epBrouillon = brouillon ? tar.epreuves.find((x) => x.id === brouillon.epreuve) : null;
  const reprise = epBrouillon ? pointDeReprise(M.deroulerEpreuve(epBrouillon, cibles()), brouillon) : null;
  const ouReprise = !reprise ? '' : brouillon.termine ? 'Le tir est fini : il reste à garder le résultat.'
    : reprise.gongsANoter ? `Tu en étais aux gongs de « ${reprise.et.attente.nom} ».`
      : reprise.et.mot === 'PRÉPARATION' ? 'Reprise à la préparation.'
        : reprise.et.attente ? `Reprise après « ${reprise.et.attente.nom} ».` : `Reprise au chargement : ${reprise.et.detail}.`;
  const parDate = [...matchs].sort((a, b) => (a.debut_le < b.debut_le ? 1 : -1));
  const ligneMatch = (m) => {
    const ep = tar.epreuves.find((x) => x.id === m.epreuve), sc = ep ? M.scoreMatch(ep, cibles(), m.series, m.precision) : { total: m.total, max: m.max, complet: true };
    return `<li><button class="ligne" data-match="${e(m.id)}"><span class="texte"><span class="titre">${e(m.epreuve)} · ${e(phraseTotal(sc))}</span><span class="muet">${e(ecrireJour(m.date_locale))}${m.complet_tir ? '' : ' · match arrêté avant la fin'}</span></span><span class="fin">${icone('chevron')}</span></button></li>`;
  };
  o.page('minuteur', 'Minuteur', `${annonce ? `<p class="message" role="status" id="minuteur-annonce">${e(annonce)}</p>` : ''}
    ${base.sansStockage() ? AVIS_SANS_STOCKAGE : ''}
    ${epBrouillon ? `<div class="message alerte" id="match-interrompu"><p>Un match ${e(epBrouillon.id)} du ${e(ecrireJour(base.dateLocale(new Date(brouillon.debut_le))))} n'est pas fini : ${brouillon.series.length ? `${pluriel(brouillon.series.length, 'série')} sur gongs notée${brouillon.series.length > 1 ? 's' : ''}` : 'aucune série sur gongs notée'}. ${e(ouReprise)}</p>
      <div class="pile"><button class="bouton" id="btn-match-reprendre">${brouillon.termine ? 'Voir le résultat' : reprise.gongsANoter ? 'Reprendre : noter les gongs' : 'Reprendre le match'}</button><button class="bouton discret" id="btn-match-abandonner">Abandonner ce match</button></div></div>` : ''}
    <section class="bloc" aria-labelledby="titre-epreuves"><h2 id="titre-epreuves">Épreuves du TAR</h2>
      <ul class="liste" id="liste-epreuves">${tar.epreuves.map((ep) => { const T = M.totauxEpreuve(ep, cibles()); return `<li><button class="ligne" data-epreuve="${e(ep.id)}"><span class="texte"><span class="titre">${e(ep.id)} · ${e(ep.nom)}</span><span class="muet">${e(ep.distance)} · ${T.coups} coups · sur ${T.max}</span></span><span class="fin">${icone('chevron')}</span></button></li>`; }).join('')}</ul>
      <p class="muet" id="tar-source">Temps repris du règlement du TAR de la FFTir, saison 2025-2026. Les autres épreuves arriveront une fois vérifiées dans le règlement. En compétition, l'arbitre fait foi.</p></section>
    <section class="bloc" aria-labelledby="titre-programmes"><h2 id="titre-programmes">Mes programmes</h2>
      ${programmes.length ? `<ul class="liste" id="liste-programmes">${programmes.map((p) => `<li><button class="ligne" data-programme="${e(p.id)}"><span class="texte"><span class="titre">${e(p.nom)}</span><span class="muet">${e(resumeProgramme(p))}</span></span><span class="fin">${icone('chevron')}</span></button></li>`).join('')}</ul>`
    : '<p class="muet">Aucun programme. Un exemple est prêt : 20 secondes de tir, 40 secondes de repos, 5 tours.</p>'}
      <button class="bouton secondaire" id="btn-programme-ajouter">Nouveau programme</button></section>
    <section class="bloc" aria-labelledby="titre-matchs"><h2 id="titre-matchs">Mes matchs</h2>
      ${parDate.length ? `<ul class="liste" id="liste-matchs">${parDate.map(ligneMatch).join('')}</ul>` : '<p class="muet">Aucun match gardé. Démarre une épreuve du TAR : après chaque série, tu touches les gongs tombés.</p>'}</section>
    <section class="bloc" aria-labelledby="titre-sons"><h2 id="titre-sons">Sons</h2>
      <p class="muet">Un son au début de chaque étape, au choix. Tu peux aussi importer un son de ton téléphone.</p>
      <button class="bouton secondaire" id="btn-sons">Régler les sons</button></section>`);
  // La liste des sons importés est relue à chaque ouverture : elle a pu changer dans la feuille « Sons ».
  // Pendant qu'un minuteur démarre, la liste est encore à l'écran un instant : un toucher double n'y ouvre plus rien.
  // Si l'écran a été quitté pendant cette lecture, aucune feuille ne s'ouvre sur l'écran d'après.
  const importes = async () => { if (occupe()) return null; const ici = o.repere(); const liste = await sons.listerImportes(); return occupe() || !ici() ? null : liste; };
  $('#btn-programme-ajouter').onclick = async () => { const liste = await importes(); if (liste) feuilleEdition(null, liste); };
  $('#btn-sons').onclick = () => { if (!occupe()) feuilleSons(); };
  for (const b of document.querySelectorAll('[data-epreuve]')) b.onclick = () => { if (!occupe()) feuilleEpreuve(tar.epreuves.find((x) => x.id === b.dataset.epreuve), epBrouillon); };
  for (const b of document.querySelectorAll('[data-programme]')) b.onclick = async () => { const liste = await importes(); if (liste) feuilleProgramme(programmes.find((p) => p.id === b.dataset.programme), liste); };
  for (const b of document.querySelectorAll('[data-match]')) b.onclick = () => { if (!occupe()) feuilleMatch(matchs.find((m) => m.id === b.dataset.match)); };
  if (epBrouillon) {
    $('#btn-match-reprendre').onclick = () => lancerEpreuve(epBrouillon, brouillon);
    $('#btn-match-abandonner').onclick = async (ev) => {
      if (occupe()) return;
      if (!deuxTemps(ev.currentTarget, 'Confirmer l\'abandon')) return;
      const ici = o.repere();
      await base.ecrireReglage('match_en_cours', null); o.annoncer('Match abandonné.', 'minuteur'); if (ici()) o.rendre();
    };
  }
}

// --- Feuilles : épreuve, programme, match, sons -------------------------------------------------------------

// enAttente : l'épreuve d'un match pas fini, s'il y en a un. Démarrer une épreuve l'abandonne : il faut le confirmer.
// Fin d'une action de feuille : la feuille se ferme et la liste se redessine, sauf si l'écran a été quitté pendant
// l'enregistrement (la feuille est alors déjà fermée, et il n'y a rien à redessiner sur l'écran d'après).
const clore = (ici) => { if (!ici()) return; o.fermerFeuille(); o.rendre(); };

function feuilleEpreuve(ep, enAttente) {
  const ici = o.repere();
  const { e, etat } = o, T = M.totauxEpreuve(ep, cibles());
  let copie = false;
  const ligne = (ph) => {
    const cible = cibles().find((c) => c.id === ph.cible), gongs = cible && cible.famille === 'plaques';
    return `<li>${e(ph.nom.charAt(0).toUpperCase() + ph.nom.slice(1))} : ${ph.series > 1 ? `${ph.series} séries de ` : ''}${ph.coups_par_serie} coups en ${e(M.ecrireDuree(ph.duree_s))}${gongs ? ', sur gongs' : ''}${ph.compte ? '' : ', hors match'}</li>`;
  };
  o.ouvrirFeuille(`Épreuve ${ep.id}`, `<div class="bloc"><p>${e(ep.nom)}. ${e(ep.distance)}, ${T.coups} coups, score sur ${T.max}.</p>
    <ol class="deroule" id="epreuve-deroule">${ep.phases.map(ligne).join('')}</ol>
    <p class="muet">${e(M.ecrireDuree(ep.preparation_s))} de préparation, puis ${e(M.ecrireDuree(ep.phases[0].chargement_s))} de chargement avant chaque série. Sur gongs : 7 secondes entre « attention » et « tirez ». Écran vert : tu peux tirer. Écran rouge : tu ne tires pas.</p>
    <p class="muet" id="epreuve-source">Source : ${e(tar.source)}, ${e(ecrirePages(ep.pages))}. Lu le ${e(ecrireJour(tar.lu_le))}. En compétition, l'arbitre fait foi.</p>
    ${enAttente ? `<p class="message alerte" id="epreuve-attente">Un match ${e(enAttente.id)} n'est pas fini. Démarrer cette épreuve l'abandonne.</p>` : ''}
    <button class="bouton" data-action="demarrer">Démarrer l'épreuve</button>
    <button class="bouton discret" data-action="copier">Copier en programme libre</button>
    <button class="bouton discret" data-action="fermer">Fermer</button></div>`, async (action, feuille) => {
    if (action === 'demarrer') {
      if (enAttente && !deuxTemps(feuille.querySelector('[data-action="demarrer"]'), 'Confirmer : abandonner l\'autre match')) return;
      lancerEpreuve(ep, null); return;
    }
    if (action === 'copier') {
      if (copie) return;   // un toucher double ne fait qu'une copie
      copie = true;
      const neuf = M.copieLibre(ep, cibles(), await sonsTar());
      const fiche = await base.ecrireFiche('minuteur_programmes', { ...neuf, nom: base.nomLibre(neuf.nom, await base.listerFiches('minuteur_programmes')) });
      o.annoncer(`Programme « ${fiche.nom} » créé. Tu peux le modifier dans « Mes programmes ».`, 'minuteur');
      clore(ici); return;
    }
    o.fermerFeuille();
  });
}

function feuilleProgramme(p, importes) {
  const ici = o.repere();
  const { e } = o, nomSon = (id) => (tousLesSons(importes).find(([v]) => v === id) || [0, 'son supprimé'])[1];
  const d = p.depart || { mode: 'aucun' };
  o.ouvrirFeuille(p.nom, `<div class="bloc"><p>${e(resumeProgramme(p))}. ${d.mode === 'fixe' ? `Départ après ${pluriel(d.s, 'seconde')}.` : d.mode === 'hasard' ? `Départ au hasard, entre ${d.s} et ${pluriel(d.max_s, 'seconde')}.` : 'Départ tout de suite.'}</p>
    <ol class="deroule" id="programme-deroule">${p.phases.map((ph) => `<li>${e(ph.nom)} : ${e(M.ecrireDuree(ph.duree_s))}, ${ph.tir ? 'tir permis' : 'tir interdit'}, ${e(nomSon(ph.son).toLowerCase())}</li>`).join('')}</ol>
    <button class="bouton" data-action="demarrer">Démarrer</button>
    <button class="bouton secondaire" data-action="modifier">Modifier</button>
    <button class="bouton discret" data-action="fermer">Fermer</button></div>`, (action) => {
    if (action === 'demarrer') lancerLibre(p);
    else if (action === 'modifier') feuilleEdition(p, importes);
    else o.fermerFeuille();
  });
}

// Création et modification d'un programme libre. La saisie est gardée telle quelle tant qu'elle n'est pas enregistrée.
function feuilleEdition(programme, importes) {
  const ici = o.repere();
  const { e, etat } = o, p = programme || M.programmeNeuf();
  const S = { nom: p.nom, tours: String(p.tours), mode: p.depart.mode, s: String(p.depart.s ?? 5), max: String(p.depart.max_s ?? 10), phases: p.phases.map((ph) => ({ nom: ph.nom, duree: dureeSaisie(ph.duree_s), tir: !!ph.tir, son: ph.son })) };
  let occupe = false;
  const corps = () => `<div class="champ"><label for="prog-nom">Nom du programme</label><input id="prog-nom" type="text" maxlength="${M.LIMITES.nom}" autocomplete="off" value="${e(S.nom)}"><p class="erreur" hidden></p></div>
    ${S.phases.map((ph, i) => `<fieldset class="etape" data-etape="${i}"><legend>Étape ${i + 1}</legend>
      <div class="deux"><div class="champ"><label for="ph-nom-${i}">Nom</label><input id="ph-nom-${i}" type="text" maxlength="${M.LIMITES.nom}" autocomplete="off" value="${e(ph.nom)}"><p class="erreur" hidden></p></div>
      <div class="champ court"><label for="ph-duree-${i}">Durée</label><input id="ph-duree-${i}" type="text" inputmode="text" maxlength="7" autocomplete="off" value="${e(ph.duree)}" aria-describedby="prog-aide-duree"><p class="erreur" hidden></p></div></div>
      <label class="case" for="ph-tir-${i}"><input id="ph-tir-${i}" type="checkbox"${ph.tir ? ' checked' : ''}><span>Tir permis : écran vert</span></label>
      <div class="champ"><label for="ph-son-${i}">Son au début</label><div class="avec-bouton"><select id="ph-son-${i}">${optionsSons(ph.son, importes)}</select><button class="bouton discret compact" type="button" data-action="ecouter:${i}" aria-label="Écouter le son de l'étape ${i + 1}">Écouter</button></div><p class="erreur" hidden></p></div>
      ${S.phases.length > 1 ? `<div class="rangee">${i ? `<button class="bouton discret compact" type="button" data-action="monter:${i}" aria-label="Monter l'étape ${i + 1}">Monter</button>` : ''}<button class="bouton discret compact" type="button" data-action="retirer:${i}" aria-label="Retirer l'étape ${i + 1}">Retirer</button></div>` : ''}</fieldset>`).join('')}
    <p class="muet" id="prog-aide-duree">Durée : des secondes (20), ou des minutes et secondes (1:30).</p>
    <p class="erreur" id="prog-phases-erreur" role="alert" hidden></p>
    ${S.phases.length < M.LIMITES.phases ? '<button class="bouton secondaire" type="button" data-action="ajouter">Ajouter une étape</button>' : ''}
    <div class="deux"><div class="champ court"><label for="prog-tours">Tours</label><input id="prog-tours" type="text" inputmode="numeric" maxlength="2" autocomplete="off" value="${e(S.tours)}"><p class="erreur" hidden></p></div>
    <div class="champ"><label for="prog-depart">Départ</label><select id="prog-depart"><option value="aucun"${S.mode === 'aucun' ? ' selected' : ''}>Tout de suite</option><option value="fixe"${S.mode === 'fixe' ? ' selected' : ''}>Après un délai fixe</option><option value="hasard"${S.mode === 'hasard' ? ' selected' : ''}>Après un délai au hasard</option></select></div></div>
    ${S.mode === 'aucun' ? '' : `<div class="champ"><label for="prog-depart-s">${S.mode === 'hasard' ? 'Délai le plus court, en secondes' : 'Délai, en secondes'}</label><input id="prog-depart-s" type="text" inputmode="numeric" maxlength="3" autocomplete="off" value="${e(S.s)}"><p class="erreur" hidden></p></div>`}
    ${S.mode === 'hasard' ? `<div class="champ"><label for="prog-depart-max">Délai le plus long, en secondes</label><input id="prog-depart-max" type="text" inputmode="numeric" maxlength="3" autocomplete="off" value="${e(S.max)}"><p class="erreur" hidden></p></div>` : ''}`;
  let feuille = null;
  const val = (id) => { const c = feuille.querySelector(`#${id}`); return c ? c.value : null; };
  const relire = () => {
    S.nom = val('prog-nom'); S.tours = val('prog-tours'); S.mode = val('prog-depart');
    if (val('prog-depart-s') !== null) S.s = val('prog-depart-s');
    if (val('prog-depart-max') !== null) S.max = val('prog-depart-max');
    S.phases.forEach((ph, i) => { ph.nom = val(`ph-nom-${i}`); ph.duree = val(`ph-duree-${i}`); ph.tir = feuille.querySelector(`#ph-tir-${i}`).checked; ph.son = val(`ph-son-${i}`); });
  };
  const repeindre = (focus) => {
    feuille.querySelector('#prog-corps').innerHTML = corps();
    feuille.querySelector('#prog-depart').onchange = () => { relire(); repeindre('prog-depart'); };
    const c = focus && feuille.querySelector(`#${focus}`); if (c) c.focus();
  };
  const entier = (t) => (/^\d{1,3}$/.test(String(t).trim()) ? Number(String(t).trim()) : NaN);
  feuille = o.ouvrirFeuille(programme ? 'Modifier le programme' : 'Nouveau programme', `<form novalidate class="bloc">${BLOC_ECHEC}<div class="bloc" id="prog-corps"></div>
    <div class="pied"><button class="bouton" type="submit" data-action="garder">Enregistrer</button></div>
    ${programme ? '<button class="bouton danger" type="button" data-action="supprimer">Supprimer ce programme</button>' : ''}
    <button class="bouton discret" type="button" data-action="fermer">Annuler</button></form>`, (action) => tenter(feuille, async () => {
    const [quoi, rang] = action.split(':'), i = Number(rang);
    if (quoi === 'ajouter') { relire(); S.phases.push({ nom: '', duree: '', tir: false, son: 'bip-court' }); repeindre(`ph-nom-${S.phases.length - 1}`); return; }
    if (quoi === 'retirer') { relire(); S.phases.splice(i, 1); repeindre(`ph-nom-${Math.min(i, S.phases.length - 1)}`); return; }
    if (quoi === 'monter') { relire(); S.phases.splice(i - 1, 2, S.phases[i], S.phases[i - 1]); repeindre(`ph-nom-${i - 1}`); return; }
    if (quoi === 'ecouter') { await sons.reveiller(); const son = val(`ph-son-${i}`); await sons.preparer([son]); sons.jouer(son); return; }
    if (quoi === 'supprimer') {
      if (!confirmee(feuille)) return;
      await base.supprimerFiche('minuteur_programmes', programme.id);
      o.annoncer(`Programme « ${programme.nom} » supprimé.`, 'minuteur');
      clore(ici); return;
    }
    o.fermerFeuille();
  }));
  repeindre(null);
  feuille.querySelector('#prog-nom').focus();
  feuille.querySelector('form').addEventListener('submit', (ev) => {
    ev.preventDefault();
    if (occupe) return;   // un toucher double n'enregistre qu'une fois
    occupe = true;
    tenter(feuille, async () => {
      relire(); effacerErreurs(feuille);
      const general = feuille.querySelector('#prog-phases-erreur'); general.hidden = true;
      const neuf = { nom: S.nom.trim(), tours: entier(S.tours), depart: { mode: S.mode, s: entier(S.s), max_s: entier(S.max) },
        phases: S.phases.map((ph) => ({ nom: ph.nom.trim(), duree_s: M.lireDuree(ph.duree), tir: ph.tir, son: ph.son })) };
      if (neuf.depart.mode !== 'hasard' && !Number.isInteger(neuf.depart.max_s)) neuf.depart.max_s = 10;
      if (neuf.depart.mode === 'aucun' && !Number.isInteger(neuf.depart.s)) neuf.depart.s = 5;
      const erreurs = M.verifierProgramme(neuf);
      // Les noms déjà pris sont relus au moment d'enregistrer : un autre onglet a pu en créer un entre-temps.
      const memeNom = (x) => x.id !== p.id && x.nom.trim().toLocaleLowerCase('fr-FR') === neuf.nom.toLocaleLowerCase('fr-FR');
      if (!erreurs.length && (await base.listerFiches('minuteur_programmes')).some(memeNom)) erreurs.push({ champ: 'nom', texte: 'Tu as déjà un programme de ce nom. Choisis-en un autre.' });
      if (erreurs.length) {
        const { champ } = erreurs[0]; let { texte } = erreurs[0];
        if (champ === 'phases') { general.textContent = texte; general.hidden = false; return; }
        // Une durée écrite avec des heures : on dit pourquoi elle est refusée.
        if (champ.startsWith('duree-') && /\dh/i.test(S.phases[Number(champ.slice(6))].duree.replace(/\s/g, ''))) texte = 'Pas d\'heures ici : écris des secondes (20) ou des minutes et secondes (1:30), une heure au plus (60:00).';
        const id = { nom: 'prog-nom', tours: 'prog-tours', depart: 'prog-depart-s', 'depart-max': 'prog-depart-max' }[champ] || `ph-${champ}`;
        erreurChamp(feuille, id, texte); return;
      }
      const fiche = await base.ecrireFiche('minuteur_programmes', { ...(programme || {}), ...neuf });
      o.annoncer(`Programme « ${fiche.nom} » enregistré.`, 'minuteur');
      clore(ici);
    }).finally(() => { occupe = false; });
  });
}

function feuilleMatch(m) {
  const ici = o.repere();
  const { e, etat } = o, ep = tar.epreuves.find((x) => x.id === m.epreuve);
  const series = m.series.map((s) => ({ ...s, tombes: [...s.tombes] }));
  const precisionMax = M.scoreMatch(ep, cibles(), series, m.precision).precisionMax, ouverte = performance.now();
  const feuille = o.ouvrirFeuille(`Match ${m.epreuve} du ${ecrireJour(m.date_locale)}`, `<form novalidate class="bloc">${BLOC_ECHEC}
    <p class="score" id="fiche-match-total"></p>
    ${blocSeries(series, ep.points_par_gong, 'fiche-match-series')}
    ${m.complet_tir ? '' : '<p class="muet">Match arrêté avant la fin.</p>'}
    ${m.munition ? `<p class="muet">${pluriel(m.munition.sorties, 'cartouche')} sortie${m.munition.sorties > 1 ? 's' : ''} du lot « ${e(m.munition.nom)} ».</p>` : ''}
    ${precisionMax ? `<div class="champ"><label for="fiche-match-precision">Points de la précision sur la cible en carton, sur ${precisionMax}</label><input id="fiche-match-precision" type="text" inputmode="numeric" maxlength="3" autocomplete="off" value="${e(m.precision ?? '')}"><p class="erreur" hidden></p></div>` : ''}
    ${precisionMax || series.length ? '<button class="bouton" type="submit" data-action="garder">Enregistrer</button>' : ''}
    <button class="bouton danger" type="button" data-action="supprimer">Supprimer ce match</button>
    <p class="muet">Supprimer un match ne change pas le stock de munitions.</p>
    <button class="bouton discret" type="button" data-action="fermer">Fermer</button></form>`, (action) => tenter(feuille, async () => {
    if (action === 'supprimer') {
      if (!confirmee(feuille)) return;
      await base.supprimerFiche('matchs', m.id);
      o.annoncer(`Match ${m.epreuve} du ${ecrireJour(m.date_locale)} supprimé.`, 'minuteur');
      clore(ici); return;
    }
    o.fermerFeuille();
  }));
  const champ = feuille.querySelector('#fiche-match-precision');
  const total = () => {
    const p = champ ? lirePrecision(champ.value, precisionMax) : null;
    feuille.querySelector('#fiche-match-total').textContent = phraseTotal(M.scoreMatch(ep, cibles(), series, Number.isNaN(p) ? null : p));
  };
  total();
  if (champ) champ.addEventListener('input', total);
  brancherSeries(feuille, series, ep.points_par_gong, 'fiche-match-series', total, ouverte);
  feuille.querySelector('form').addEventListener('submit', (ev) => {
    ev.preventDefault();
    tenter(feuille, async () => {
      effacerErreurs(feuille);
      const precision = champ ? lirePrecision(champ.value, precisionMax) : null;
      if (Number.isNaN(precision)) { erreurChamp(feuille, 'fiche-match-precision', `Indique un nombre entier de points, de 0 à ${precisionMax}, ou laisse vide.`); return; }
      const neuf = M.scoreMatch(ep, cibles(), series, precision);
      await base.ecrireFiche('matchs', { ...m, series, precision: neuf.precision, total: neuf.total });
      o.annoncer(`Match ${m.epreuve} : ${phraseTotal(neuf)}.`, 'minuteur');
      clore(ici);
    });
  });
}

// Vide : pas encore de points (null). Sinon un entier de 0 au maximum, ou NaN.
function lirePrecision(texte, max) {
  const t = String(texte).trim();
  if (t === '') return null;
  return /^\d{1,3}$/.test(t) && Number(t) <= max ? Number(t) : NaN;
}

async function feuilleSons() {
  const ici = o.repere();
  const { e } = o, importes = await sons.listerImportes(), choisis = await sonsTar();
  if (!ici()) return;   // écran quitté pendant la lecture : pas de feuille sur l'écran d'après
  const feuille = o.ouvrirFeuille('Sons', `<div class="bloc">
    <p class="muet">Épreuves du TAR : un son au début de chaque commandement. Dans un programme libre, chaque étape a le sien.</p>
    ${M.COMMANDEMENTS.map(([id, nom]) => `<div class="champ"><label for="son-${id}">${nom}</label><div class="avec-bouton"><select id="son-${id}" data-commandement="${id}">${optionsSons(choisis[id], importes)}</select>
      <button class="bouton discret compact" type="button" data-action="ecouter:${id}" aria-label="Écouter le son de « ${nom} »">Écouter</button></div></div>`).join('')}
    <h3 id="titre-importes">Mes sons importés</h3>
    ${importes.length ? `<ul class="liste" id="liste-sons">${importes.map((s) => `<li class="ligne fixe"><span class="texte"><span class="titre">${e(s.nom)}</span><span class="muet">${e(String(s.duree_s).replace('.', ','))} s${s.duree_s > sons.DUREE_MAX_S ? `, joué ${sons.DUREE_MAX_S} s` : ''}</span></span><button class="bouton discret compact" type="button" data-action="oter:${e(s.id)}" aria-label="Supprimer le son ${e(s.nom)}">Supprimer</button></li>`).join('')}</ul>` : '<p class="muet">Aucun son importé.</p>'}
    <label for="son-fichier" class="hors-vue">Fichier audio à importer</label><input type="file" id="son-fichier" accept="audio/*" class="hors-vue" tabindex="-1" aria-hidden="true">
    <button class="bouton secondaire" type="button" data-action="importer">Importer un son de mon téléphone</button>
    <p class="message erreur" id="son-erreur" role="alert" hidden></p>
    <p class="muet">Un fichier audio de 2 Mo au plus ; seules les ${sons.DUREE_MAX_S} premières secondes sont jouées. L'appli ne peut pas lire les sonneries du téléphone : choisis un fichier audio rangé dans tes fichiers.</p>
    <button class="bouton discret" type="button" data-action="fermer">Fermer</button></div>`, async (action) => {
    const [quoi, rang] = action.split(':');
    if (quoi === 'ecouter') { await sons.reveiller(); const son = feuille.querySelector(`#son-${rang}`).value; await sons.preparer([son]); sons.jouer(son); return; }
    if (quoi === 'importer') { feuille.querySelector('#son-fichier').click(); return; }
    if (quoi === 'oter') {
      if (!deuxTemps(feuille.querySelector(`[data-action="oter:${rang}"]`), 'Confirmer')) return;
      await sons.supprimerImporte(rang);
      // Un commandement qui utilisait ce son reprend son bip d'origine.
      const gardes = await sonsTar(); let change = false;
      for (const [id] of M.COMMANDEMENTS) if (gardes[id] === `son:${rang}`) { gardes[id] = M.SONS_TAR[id]; change = true; }
      if (change) await base.ecrireReglage('sons_tar', gardes);
      if (ici()) feuilleSons();
      return;
    }
    o.fermerFeuille();
  });
  for (const s of feuille.querySelectorAll('select[data-commandement]')) {
    s.onchange = async () => { const neuf = await sonsTar(); neuf[s.dataset.commandement] = s.value; await base.ecrireReglage('sons_tar', neuf); };
  }
  feuille.querySelector('#son-fichier').onchange = async (ev) => {
    const fichier = ev.target.files && ev.target.files[0], erreur = feuille.querySelector('#son-erreur');
    if (!fichier) return;
    try { await sons.importer(fichier); if (ici()) feuilleSons(); }
    catch (err) { erreur.textContent = err && err.message ? err.message : 'Ce son n\'a pas pu être importé.'; erreur.hidden = false; ev.target.value = ''; }
  };
}

// --- Déroulement plein écran -----------------------------------------------------------------------------------

async function veiller() {
  const moi = C;
  if (!moi || !navigator.wakeLock || document.visibilityState !== 'visible') return;
  try {
    const verrou = await navigator.wakeLock.request('screen');
    // Le minuteur a pu être quitté pendant la demande : le verrou est alors rendu tout de suite, sinon l'écran resterait allumé.
    if (C === moi) moi.verrou = verrou; else { try { verrou.release(); } catch { /* déjà rendu */ } }
  } catch { /* refusé : l'écran peut s'éteindre */ }
}
function auRetour() { if (C && document.visibilityState === 'visible') { veiller(); battre(); } }

function lacher() {
  clearInterval(C.intervalle);
  document.removeEventListener('visibilitychange', auRetour);
  if (C.verrou) { try { C.verrou.release(); } catch { /* déjà rendu */ } }
}

// Arrête le minuteur sans rien demander : appelé quand on quitte l'écran (bouton retour, autre onglet de l'appli).
// Un match en cours reste gardé : la liste proposera de le reprendre.
export function quitterMinuteur() {
  if (!C) return;
  const enCours = !!C.intervalle && !!document.getElementById('minuteur-cours');
  if (enCours && C.type === 'libre') o.annoncer('Minuteur arrêté.');   // sans écran désigné : l'écran où l'on arrive le dit
  // Un match quitté avant le premier coup n'est pas un match : rien à reprendre, rien à montrer.
  if (enCours && C.type === 'epreuve' && C.coups === 0 && !C.series.length) ecriture = base.ecrireReglage('match_en_cours', null).catch(() => {});
  oublier();
}
function oublier() { if (C) { lacher(); C = null; } }

// Fin du déroulement ou du résultat : retour à la liste. Le plein écran avait sa propre adresse, on la quitte.
// moi : le minuteur de l'action qui finit. S'il n'est plus le minuteur en cours, l'écran a été quitté pendant un
// enregistrement : il n'y a rien à fermer, et un autre minuteur lancé depuis ne doit pas être arrêté.
function finir(annonce, moi = C) {
  if (moi !== C) { o.annoncer(annonce, 'minuteur'); return; }
  C = null;
  o.annoncer(annonce, 'minuteur');
  o.assourdir();   // la liste revient sous le doigt
  if (location.hash === ROUTE_COURS) { try { history.back(); return; } catch { /* certains cadres l'interdisent */ } }
  o.rendre();
}

function lancerLibre(programme) {
  if (lancement) return;
  lancement = true;
  sons.reveiller();   // tout de suite, pendant le toucher : c'est lui qui autorise le son
  o.fermerFeuille();
  commencer({ type: 'libre', titre: programme.nom, programme, etapes: M.deroulerLibre(programme), depuis: 0, series: [], coups: 0, debut_le: new Date().toISOString() }, o.repere());
}

async function lancerEpreuve(ep, brouillon) {
  if (lancement) return;
  lancement = true;
  sons.reveiller();
  o.fermerFeuille();
  const ici = o.repere();
  let etapes;
  try { etapes = M.deroulerEpreuve(ep, cibles(), await sonsTar()); } catch (err) { lancement = false; throw err; }
  if (!ici()) { lancement = false; return; }   // un autre écran a été demandé pendant la lecture : rien ne démarre derrière lui
  const depart = { type: 'epreuve', titre: `Épreuve ${ep.id}`, ep, etapes, depuis: 0, series: [], coups: 0, debut_le: new Date().toISOString(), id: base.identifiant() };
  if (brouillon) {
    const r = pointDeReprise(etapes, brouillon);
    Object.assign(depart, { depuis: r.i, series: brouillon.series, coups: brouillon.coups, debut_le: brouillon.debut_le, id: brouillon.id || depart.id, dejaComptee: brouillon.compte && r.memeEtape ? r.i : null });
  }
  if (brouillon && brouillon.termine) { oublier(); lancement = false; C = { ...depart, D: M.demarrer(etapes, performance.now(), etapes.length - 1), termine: true, brouillon }; ecranBilan(); return; }
  commencer(depart, ici);
}

async function commencer(depart, ici) {
  oublier();
  try { await sons.preparer(depart.etapes.map((x) => x.son)); } finally { lancement = false; }
  if (!ici()) return;   // un autre écran a été demandé pendant la préparation des sons : le minuteur ne démarre pas derrière lui
  C = { ...depart, D: M.demarrer(depart.etapes, performance.now(), depart.depuis), verrou: null, saisie: null, valide: false, termine: false, arret: false, arretA: 0, note: '',
    boutons: '', boutonsDepuis: performance.now(), saisieDepuis: 0, vues: new Set(), compte: new Set(Number.isInteger(depart.dejaComptee) ? [depart.dejaComptee] : []), entrees: [] };
  // Le plein écran a sa propre adresse : le bouton retour du téléphone ramène à la liste du minuteur, pas à l'écran d'avant.
  if (location.hash !== ROUTE_COURS) { try { history.pushState(null, '', ROUTE_COURS); } catch { /* certains cadres l'interdisent */ } }
  o.racine.className = '';
  o.racine.innerHTML = `<main class="minuteur-cours" id="minuteur-cours">
    <p class="ou" id="min-ou"></p>
    <h1 class="mot" id="min-mot" tabindex="-1"></h1>
    <p class="temps" id="min-temps" role="timer" aria-live="off"></p>
    <p class="detail" id="min-detail"></p>
    <p class="ensuite" id="min-ensuite"></p>
    <div id="min-saisie"></div>
    <div class="actions" id="min-actions"></div>
    ${'wakeLock' in navigator ? '' : '<p class="ensuite" id="min-veille">Garde l\'écran allumé : s\'il se verrouille, le minuteur s\'arrête.</p>'}
    <p class="hors-vue" role="status" aria-live="assertive" id="min-annonce"></p></main>`;
  document.title = `${C.titre} · ${o.nom}`;
  window.scrollTo(0, 0);   // la liste avait pu défiler : le mot et le temps s'ouvrent toujours en haut de l'écran
  o.fermerFeuille();   // un toucher double a pu rouvrir une feuille pendant la préparation des sons
  document.addEventListener('visibilitychange', auRetour);
  o.$('#min-actions').onclick = surAction;
  o.$('#min-saisie').onclick = surSaisie;
  entrer(true);
  o.$('#min-mot').focus({ preventScroll: true });
  C.intervalle = setInterval(battre, 100);
  veiller();
}

function battre() {
  if (!C) return;
  const t = performance.now(), etapes = C.D.etapes, avant = C.D.i;
  if (C.arret && t - C.arretA > ARRET_MS) { C.arret = false; peindreActions(); }
  const entrees = M.avancer(C.D, t);
  if (!entrees.length) { peindreTemps(); return; }
  C.note = '';
  if (C.type === 'epreuve') {
    // Le téléphone a dormi : un « tirez » est passé, ou a commencé, sans que l'écran le montre. Personne n'a tiré sur un signal
    // qu'il n'a ni vu ni entendu : on reprend au chargement de cette série, au lieu de compter des coups.
    const retard = t - C.D.debut, ici = etapes[C.D.i];
    const tirManque = entrees.some((i) => etapes[i].mot === 'TIREZ' && (i !== C.D.i || retard >= RETARD_SON_MS));
    if (tirManque || (ici.mot === 'ATTENTION' && retard > 3000)) {
      let r = etapes[avant].mot === 'PRÉPARATION' ? avant + 1 : avant;
      while (r > 0 && ['ATTENTION', 'TIREZ'].includes(etapes[r].mot)) r -= 1;
      M.reprendreA(C.D, r, t);
      C.note = 'Le téléphone s\'est mis en veille : le minuteur reprend au chargement.';
    }
  }
  entrer(true);
}

function peindreTemps() {
  const r = M.reste(C.D, performance.now()), et = C.D.etapes[C.D.i], temps = o.$('#min-temps');
  temps.hidden = r === null;
  temps.textContent = r === null ? '' : et.cache ? '…' : M.ecrireReste(r);
}

// Entrée dans une étape : couleur, mot, son, boutons. Si l'étape est une fin de série, les coups tirés sont comptés.
function entrer(avecSon) {
  const D = C.D, et = D.etapes[D.i], vue = o.$('#minuteur-cours'), enPause = D.pause !== null;
  vue.className = `minuteur-cours ${enPause ? 'pause' : et.tir ? 'permis' : 'interdit'}`;
  o.$('#min-ou').textContent = C.type === 'epreuve' ? `${C.titre} · ${et.rang ? `série ${et.rang} sur ${et.nbSeries}` : 'préparation'}` : C.titre;
  o.$('#min-mot').textContent = enPause ? 'PAUSE' : et.mot;
  o.$('#min-detail').textContent = enPause ? 'Minuteur en pause : ne tire pas.' : `${C.note ? `${C.note} ` : ''}${et.detail || ''}`;
  const apres = D.etapes[D.i + 1];
  o.$('#min-ensuite').textContent = apres && et.duree_s !== null ? `Ensuite : ${apres.mot}${apres.duree_s ? `, ${M.ecrireDuree(apres.duree_s)}` : ''}` : '';
  if (avecSon && !enPause) {
    // Le mot et le temps de la nouvelle étape se voient toujours : si l'écran avait défilé (très gros texte), il remonte.
    if (o.$('#min-ou').getBoundingClientRect().top < 0) window.scrollTo(0, 0);
    const quoi = et.attente && et.attente.nom ? `${et.detail} ${et.attente.nom}.` : et.detail ? `${et.detail}.` : '';
    o.$('#min-annonce').textContent = `${et.mot}. ${et.tir ? 'Tir permis' : 'Tir interdit'}${et.duree_s !== null && !et.cache ? `, ${M.ecrireDuree(et.duree_s)}` : ''}. ${quoi}`.trim();
    // Pour les essais : l'heure prévue de l'étape, et l'heure où l'écran l'a montrée.
    C.entrees.push({ i: D.i, mot: et.mot, prevu: Math.round(D.debut), vu: Math.round(performance.now()) });
    // Une étape découverte en retard (écran resté éteint) ne sonne pas : un « tirez » en retard tromperait.
    if (performance.now() - D.debut < RETARD_SON_MS) sons.jouer(et.son); else sons.journal.push({ son: et.son, ok: false, pourquoi: 'étape découverte en retard, son non joué', t: Math.round(performance.now()) });
    if (et.attente && et.attente.type !== 'fin' && !C.vues.has(D.i)) {
      C.vues.add(D.i);
      if (!C.compte.has(D.i)) { C.compte.add(D.i); C.coups += C.ep.phases[et.attente.phase].coups_par_serie; }
      const a = et.attente, gongs = a.type === 'gongs';
      // Reprise d'un match sur une série déjà notée : on ne la redemande pas.
      C.valide = gongs && C.series.some((s) => s.phase === a.phase && s.serie === a.serie);
      C.saisie = gongs ? Array(a.rangs.reduce((n, g) => n + g.nombre, 0)).fill(false) : null;
    }
    noterBrouillon();   // à chaque étape : une page rechargée reprend là où le match en était
  }
  peindreSaisie(); peindreActions(); peindreTemps();
}

function peindreSaisie() {
  const { e } = o, et = C.D.etapes[C.D.i], zone = o.$('#min-saisie'), a = et.attente;
  if (!a || a.type !== 'gongs') { zone.innerHTML = ''; return; }
  if (C.valide) { const s = C.series.find((x) => x.phase === a.phase && x.serie === a.serie); zone.innerHTML = `<p class="note" id="gongs-notes">Gongs notés : ${e(phraseGongs(s, a.points))}.</p>`; return; }
  // La rangée la plus lointaine en haut, comme on la voit du pas de tir.
  let rang0 = 0; const rangs = a.rangs.map((g) => { const r = { ...g, debut: rang0 }; rang0 += g.nombre; return r; }).sort((x, y) => y.distance_m - x.distance_m);
  C.saisieDepuis = performance.now();
  zone.innerHTML = `<div class="gongs" id="gongs" role="group" aria-labelledby="gongs-question"><p class="question" id="gongs-question">${e(a.nom)} : touche les gongs tombés.</p>
    ${rangs.map((g) => `<div class="rang">${a.rangs.length > 1 ? `<span class="distance">${g.distance_m} m</span>` : ''}${Array.from({ length: g.nombre }, (_, k) => { const i = g.debut + k; return `<button class="gong" type="button" data-gong="${i}" aria-pressed="${C.saisie[i]}" aria-label="Gong ${k + 1}${a.rangs.length > 1 ? ` à ${g.distance_m} m` : ''}">${k + 1}</button>`; }).join('')}</div>`).join('')}</div>`;
}

function surSaisie(ev) {
  const b = ev.target.closest('[data-gong]');
  if (!b || !C || C.valide || performance.now() - C.saisieDepuis < GARDE_MS) return;   // gongs apparus sous le doigt : pas tout de suite
  const i = Number(b.dataset.gong);
  C.saisie[i] = !C.saisie[i];
  b.setAttribute('aria-pressed', String(C.saisie[i]));
  peindreActions();
}

function peindreActions() {
  const D = C.D, et = D.etapes[D.i], a = et.attente, zone = o.$('#min-actions');
  const arreter = `<button class="bouton discret" id="btn-min-arreter" data-action="arreter">${C.arret ? 'Confirmer l\'arrêt' : 'Arrêter'}</button>`;
  let h = '';
  if (D.pause !== null) h = `<button class="bouton secondaire" id="btn-min-reprendre" data-action="reprendre">Reprendre</button>${arreter}`;
  else if (!a) h = `<button class="bouton secondaire" id="btn-min-pause" data-action="pause">Pause</button>${et.passable ? '<button class="bouton secondaire" id="btn-min-passer" data-action="passer">Passer cette attente</button>' : ''}${arreter}`;
  else if (a.type === 'fin') h = '<button class="bouton secondaire" id="btn-min-recommencer" data-action="recommencer">Recommencer</button><button class="bouton secondaire" id="btn-min-fermer" data-action="fermer">Fermer</button>';
  else if (a.type === 'gongs' && !C.valide) { const n = C.saisie.filter(Boolean).length; h = `<button class="bouton secondaire" id="btn-gongs-valider" data-action="valider">Valider : ${pluriel(n, 'gong')}, ${pluriel(n * a.points, 'point')}</button>${arreter}`; }
  else h = `<button class="bouton secondaire" id="btn-min-suite" data-action="suite">${a.derniere ? 'Voir le résultat' : 'Série suivante'}</button>${a.type === 'gongs' ? '<button class="bouton discret" id="btn-gongs-corriger" data-action="corriger">Corriger les gongs</button>' : ''}${arreter}`;
  // Quand les boutons changent sous le doigt, un toucher qui arrive dans l'instant est ignoré : sinon un toucher double
  // sur « Série suivante » tomberait sur « Pause », qui a pris sa place.
  // La garde repart aussi à chaque étape qu'on peut passer : préparation et chargement ont les mêmes boutons, et « Passer cette
  // attente » touché deux fois, ou touché à l'instant où le chargement arrive tout seul, ne doit pas passer les deux.
  // Les autres étapes qui changent toutes seules avec les mêmes boutons ne rendent pas l'écran sourd : dans un programme aux
  // étapes d'une seconde, « Pause » et « Arrêter » doivent répondre à tout moment.
  // Le voile couvre tout l'écran : les gongs qui apparaissent sous le doigt aussi.
  const ids = `${et.passable ? D.i : ''}:` + (h.match(/id="[^"]+"/g) || []).join(',') + (C.arret ? '!' : '') + (C.valide ? 'v' : '');
  if (ids !== C.boutons) { C.boutons = ids; C.boutonsDepuis = performance.now(); o.assourdir(); }
  // Au clavier, le focus ne doit pas se perdre quand les boutons sont refaits.
  const avait = zone.contains(document.activeElement) ? document.activeElement.id : null;
  zone.innerHTML = h;
  if (avait) (zone.querySelector(`#${avait}`) || zone.querySelector('button')).focus({ preventScroll: true });
}

async function noterBrouillon(termine = false) {
  if (!C || C.type !== 'epreuve') return;
  C.brouillon = { id: C.id, epreuve: C.ep.id, i: C.D.i, series: C.series, coups: C.coups, compte: C.compte.has(C.D.i), debut_le: C.debut_le, termine };
  try { await base.ecrireReglage('match_en_cours', C.brouillon); } catch (err) { console.warn(err); }
}

async function surAction(ev) {
  const b = ev.target.closest('[data-action]');
  if (!b || !C) return;
  const action = b.dataset.action, D = C.D, t = performance.now(), et = D.etapes[D.i];
  if (t - C.boutonsDepuis < GARDE_MS) return;
  if (action !== 'arreter' && C.arret) C.arret = false;
  if (action === 'pause') { M.mettreEnPause(D, t); entrer(false); }
  else if (action === 'reprendre') { M.reprendre(D, t); entrer(false); }
  else if (action === 'passer') { if (et.passable && M.suivante(D, t)) { C.note = ''; entrer(true); } }
  else if (action === 'valider') {
    C.series.push({ phase: et.attente.phase, serie: et.attente.serie, nom: et.attente.nom, rangs: et.attente.rangs, tombes: [...C.saisie] });
    C.valide = true; peindreSaisie(); peindreActions();
    noterBrouillon();   // une série notée est gardée tout de suite : un rechargement de la page ne la perd pas
  } else if (action === 'corriger') {
    const k = C.series.findIndex((s) => s.phase === et.attente.phase && s.serie === et.attente.serie);
    if (k >= 0) { C.saisie = [...C.series[k].tombes]; C.series.splice(k, 1); }
    C.valide = false; peindreSaisie(); peindreActions(); noterBrouillon();
  } else if (action === 'suite') {
    if (et.attente.derniere) { const moi = C; C.termine = true; await noterBrouillon(true); if (C === moi) ecranBilan(); return; }
    // L'écran et le son d'abord : l'enregistrement ne doit pas retarder le commandement.
    C.note = ''; M.suivante(D, t); entrer(true);
  } else if (action === 'recommencer') { const p = C.programme; lancerLibre(p); }
  else if (action === 'fermer') { lacher(); finir(null); }
  else if (action === 'arreter') {
    if (!C.arret) { C.arret = true; C.arretA = t; peindreActions(); return; }
    // Un match où des séries sont déjà tirées garde ce qui est noté : le tireur décide sur l'écran du résultat.
    const moi = C;
    if (C.type === 'epreuve' && C.coups > 0) { await noterBrouillon(false); if (C === moi) ecranBilan(); return; }
    const etait = C.type;
    lacher();
    if (etait === 'epreuve') await base.ecrireReglage('match_en_cours', null);
    finir('Minuteur arrêté.', moi);
  }
}

// --- Résultat d'un match ---------------------------------------------------------------------------------------

async function ecranBilan() {
  const { e, etat, $ } = o, M0 = C, ep = M0.ep;
  if (M0.auBilan) return;   // « Voir le résultat » touché deux fois : un seul écran du résultat
  M0.auBilan = true;
  lacher(); M0.intervalle = null;
  const lot = etat.arme && etat.arme.munition_id ? (await base.listerFiches('munitions')).find((l) => l.id === etat.arme.munition_id) : null;
  if (C !== M0) return;   // le minuteur a été quitté pendant la lecture du lot : pas de résultat par-dessus l'écran d'après
  const precisionMax = M.scoreMatch(ep, cibles(), M0.series, null).precisionMax, sorties = lot ? Math.min(M0.coups, Number(lot.stock) || 0) : 0;
  garde = false;
  o.page('minuteur', 'Résultat du match', `<p class="muet">Épreuve ${e(ep.id)} · ${e(ep.nom)}${M0.termine ? '' : ' · match arrêté avant la fin'}</p>
    <p class="score" id="match-total"></p>
    <p id="match-detail"></p>
    <form novalidate class="bloc" id="form-match">
    ${blocSeries(M0.series, ep.points_par_gong, 'match-series')}
    ${precisionMax ? `<div class="champ"><label for="match-precision">Points de la précision sur la cible en carton, sur ${precisionMax} (facultatif)</label><input id="match-precision" type="text" inputmode="numeric" maxlength="3" autocomplete="off"><p class="erreur" hidden></p></div>
      <p class="muet">Tu peux les ajouter plus tard, dans « Mes matchs ». Pour compter tes points : onglet Tir, « Analyser une photo ».</p>` : ''}
    ${lot && M0.coups > 0 ? `<p class="muet" id="match-stock">${pluriel(sorties, 'cartouche')} sortir${sorties > 1 ? 'ont' : 'a'} du lot « ${e(lot.designation)} » pour ${pluriel(M0.coups, 'coup')} tiré${M0.coups > 1 ? 's' : ''}.</p>` : ''}
    <p class="message erreur echec" role="alert" tabindex="-1" hidden></p>
    <button class="bouton" type="submit" id="btn-match-garder">Garder ce match</button>
    <button class="bouton discret" type="button" id="btn-match-jeter">Ne pas garder</button></form>`);
  const affiche = performance.now(), tropTot = () => performance.now() - affiche < GARDE_MS;
  o.assourdir();   // « Voir le résultat » ou « Confirmer l'arrêt » touché deux fois : le second toucher ne change rien ici
  const form = $('#form-match'), champ = $('#match-precision');
  // Le total se lit avant de garder, et suit ce que le tireur corrige.
  const total = () => {
    const p = champ ? lirePrecision(champ.value, precisionMax) : null, sc = M.scoreMatch(ep, cibles(), M0.series, Number.isNaN(p) ? null : p);
    const notes = M0.series.reduce((n, s) => n + s.tombes.length, 0);
    $('#match-total').textContent = `${sc.total} sur ${sc.max}`;
    $('#match-detail').textContent = `Gongs : ${sc.tombes} tombé${sc.tombes > 1 ? 's' : ''} sur ${notes}${notes < sc.gongs ? ` noté${notes > 1 ? 's' : ''} (l'épreuve en compte ${sc.gongs})` : ''}, soit ${pluriel(sc.pointsGongs, 'point')}.${precisionMax ? ` Précision : ${sc.precision === null ? `à saisir, sur ${precisionMax}` : `${sc.precision} sur ${precisionMax}`}.` : ''}`;
  };
  // Ce qui est saisi ou corrigé ici est gardé tout de suite avec le match en cours : une page rechargée ne le perd pas.
  const noter = (quoi) => { if (M0.brouillon) { M0.brouillon = { ...M0.brouillon, ...quoi }; base.ecrireReglage('match_en_cours', M0.brouillon).catch((err) => console.warn(err)); } };
  if (champ && M0.brouillon && Number.isInteger(M0.brouillon.precision)) champ.value = String(M0.brouillon.precision);
  total();
  if (champ) champ.addEventListener('input', () => { total(); const p = lirePrecision(champ.value, precisionMax); if (!Number.isNaN(p)) noter({ precision: p }); });
  brancherSeries(form, M0.series, ep.points_par_gong, 'match-series', () => { total(); noter({ series: M0.series }); }, affiche);
  $('#btn-match-jeter').onclick = async (ev) => {
    if (tropTot() || !deuxTemps(ev.currentTarget, 'Confirmer : ne pas garder')) return;
    await oublierMatchEnAttente(M0.id); finir('Match non gardé.', M0);
  };
  form.addEventListener('submit', (ev) => {
    ev.preventDefault();
    if (garde || tropTot()) return;
    tenter(form, async () => {
      effacerErreurs(form);
      const precision = champ ? lirePrecision(champ.value, precisionMax) : null;
      if (Number.isNaN(precision)) { erreurChamp(form, 'match-precision', `Indique un nombre entier de points, de 0 à ${precisionMax}, ou laisse vide.`); return; }
      garde = true; $('#btn-match-garder').setAttribute('aria-busy', 'true');
      try {
        // Le match, la sortie de ses cartouches et l'effacement du match en attente s'écrivent d'un seul bloc. Gardé dans une
        // autre fenêtre, ou repris après une page fermée en plein enregistrement, il n'est gardé qu'une fois et ne sort ses cartouches qu'une fois.
        const fin = M.scoreMatch(ep, cibles(), M0.series, precision);
        const r = await base.garderMatch({ id: M0.id, epreuve: ep.id, nom: ep.nom, debut_le: M0.debut_le, date_locale: base.dateLocale(new Date(M0.debut_le)), series: M0.series, precision: fin.precision, total: fin.total, max: fin.max, complet_tir: !!M0.termine, coups: M0.coups, arme: etat.arme ? { id: etat.arme.id, nom: etat.arme.nom } : null }, lot ? lot.id : null, M0.coups);
        if (r.deja) { finir('Ce match était déjà gardé.', M0); return; }
        const munition = r.munition;
        finir(`Match gardé : ${phraseTotal(fin)}.${munition ? ` ${pluriel(munition.sorties, 'cartouche')} sortie${munition.sorties > 1 ? 's' : ''} du lot « ${munition.nom} », il en reste ${munition.reste}.` : ''}`, M0);
      } catch (err) { garde = false; const b = $('#btn-match-garder'); if (b) b.removeAttribute('aria-busy'); throw err; }
    });
  });
  const titre = $('h1'); if (titre) titre.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

// Lecture de l'état pour les essais automatiques.
export function etatMinuteur() {
  if (!C || !C.D || !document.getElementById('minuteur-cours')) return null;
  const D = C.D, et = D.etapes[D.i];
  return { type: C.type, titre: C.titre, i: D.i, n: D.etapes.length, mot: et.mot, tir: et.tir, detail: et.detail, reste_ms: M.reste(D, performance.now()), pause: D.pause !== null, attente: et.attente ? et.attente.type : null, series: C.series.map((s) => ({ ...s })), coups: C.coups, valide: C.valide, gestes: performance.now() - C.boutonsDepuis >= GARDE_MS, arret: C.arret, etapes: D.etapes.map((x) => [x.mot, x.duree_s]), entrees: C.entrees.map((x) => ({ ...x })) };
}
export const journalSons = () => sons.journal.map((x) => ({ ...x }));
