// Appli de tir, jalon 1 : choisir sa cible, cadrer, tirer, lire le résultat. Aucun réglage avant le premier tir.
import { icone } from './icones.js';
import { dessinCible } from './dessin-cible.js';
import * as base from './base.js';
import { ouvrirCamera, fermerCamera } from './camera.js';
import { versGris } from './vision/detecteur.js';
import { Seance, CADENCE_MS, zoneRapprochee } from './vision/seance.js';
import { simulateurPour } from './vision/scene.js';
import { bilanComplet, ecrireMm, phraseEcart, consignes } from './vision/bilan.js';
import { brancherPhoto, ecranPhoto, etatPhoto } from './ecran-photo.js';
import { brancherMateriel, ecranMateriel, stockBas, lireDistance, REBOND_MS } from './ecran-materiel.js';
import { brancherMinuteur, ecranMinuteur, quitterMinuteur, etatMinuteur, journalSons } from './ecran-minuteur.js';
import { brancherProgression, ecranProgression, etatProgression } from './ecran-progression.js';

export const NOM = 'Mouche';   // nom de travail, à confirmer à l'étape de marque
export const VERSION = '1.0.0-beta.11';
// « 1.0.0-beta.3 » se lit « 1.0 bêta 3 ».
export const VERSION_LISIBLE = VERSION.replace(/^(\d+\.\d+)\.0/, '$1').replace('-beta.', ' bêta ');
const COTE = 480;          // côté de l'image analysée
const VUE = 960;           // côté du dessin affiché
const racine = document.getElementById('appli');
const etat = { catalogue: [], cible: null, arme: null, tir: null, route: '', adressePhoto: null };

// Annonces : la phrase qui confirme une action. Elle est montrée une fois, par l'écran auquel elle est destinée, et par lui seul :
// une action finie en retard n'affiche plus sa phrase sur l'écran d'après (second contrôle de la 1.0 bêta 6, N4).
// Sans écran désigné, c'est le prochain écran dessiné qui la montre (« Minuteur arrêté. » quand on quitte un minuteur en marche).
// La série qu'on vient de garder : son résultat le dira, une fois, et lui seul (un enregistrement fini après qu'on a quitté
// l'écran ne fait pas dire « gardée » au résultat d'une autre série).
let gardee = null;
// Pourquoi une série n'a pas pu être gardée. Les messages écrits par l'appli (en français, dans base.js) sont montrés tels
// quels ; ceux du navigateur, techniques et souvent en anglais, sont remplacés par la cause la plus courante (contre-essai
// indépendant de la 1.0 bêta 10, B10-7).
function raisonRefus(err) {
  const sienne = !!err && err.constructor === Error && !!err.message;
  return sienne ? err.message : 'Le téléphone a refusé de l\'enregistrer, le plus souvent par manque de place.';
}
const annonces = new Map();
function annoncer(texte, ecran = '') { if (texte) annonces.set(ecran, texte); }
function annonceDe(ecran) {
  const cle = annonces.has(ecran) ? ecran : '', texte = annonces.get(cle) || null;
  annonces.delete(cle);
  return texte;
}

const DISTANCES = { 'carabine-10m': 10, 'pistolet-10m': 10, c50: 25, 'pistolet-vitesse-25m': 25, 'carabine-50m': 50, 'c200-50': 100, 'carabine-300m': 300 };
const CLICS = [['0.25|moa', '1/4 de minute d\'angle'], ['0.125|moa', '1/8 de minute d\'angle'], ['0.5|moa', '1/2 minute d\'angle'], ['1|moa', '1 minute d\'angle'], ['0.1|mrad', '0,1 milliradian'], ['0.05|mrad', '0,05 milliradian']];
const CALIBRES = [[4.5, '4,5 mm (plomb)'], [5.6, '.22 LR (5,6 mm)'], [6.7, '6,5 mm'], [7.8, '7,62 mm et .308'], [7.65, '7,65 mm'], [9, '9 mm'], [9.1, '.38 et .357'], [11.5, '.45']];
const CONSIGNES = {
  cherche: 'Cadre le rond noir dans le carré.',
  contraste: 'Je ne vois pas la cible. Cadre le rond noir dans le carré.',
  introuvable: 'Je ne vois pas la cible. Cadre le rond noir dans le carré.',
  coupee: 'Le rond noir sort du cadre. Recule un peu.',
  petite: 'La cible est trop petite à l\'image. Rapproche-toi.',
  taille: 'Je ne vois pas le rond noir en entier. S\'il est tout petit, rapproche-toi. S\'il déborde du cadre, recule.',
  'de-travers': 'Mets-toi bien en face de la cible.',
  floue: 'Image floue. Fais la mise au point sur la cible.',
  bouge: 'Cible vue. Ne bouge plus.',
  reference: 'Cible trouvée. Ne touche plus au téléphone.',
  compte: 'Tire quand tu veux.',
  pleine: 'La cible simulée est pleine : il n\'y a plus de place pour un trou de plus. Termine la série.',
  instable: 'L\'image bouge, j\'attends.',
  petit: 'Tire quand tu veux. Les impacts seront petits à l\'image : rapproche-toi si tu peux.',
  main1: 'Touche le centre du rond noir.',
  main2: 'Touche maintenant le bord du rond noir.',
};

const e = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const $ = (sel, dans = document) => dans.querySelector(sel);
const jeton = (nom) => getComputedStyle(document.documentElement).getPropertyValue(nom).trim();
const dateCourte = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
const jourCourt = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' });
// Date d'une série : avec l'heure, sauf si le tireur a corrigé le jour (l'heure n'est alors pas connue).
// Une date illisible ne doit pas empêcher de voir la série : Intl refuse une date invalide.
const dateSerie = (s) => { const d = new Date(typeof s.debut_le === 'string' && s.debut_le.trim() ? s.debut_le : NaN); return Number.isNaN(d.getTime()) ? 'Date inconnue' : (s.date_corrigee ? jourCourt : dateCourte).format(d).replace(/(^|\s)1 (?=\p{L})/u, '$11er '); };   // « 1er déc. », comme dans les titres des jours
const cibleDe = (id) => etat.catalogue.find((c) => c.id === id) || null;
// Cibles que l'appli sait mesurer : elles servent à reconnaître le carton d'une photo, même celles retirées du choix.
const ciblesConnues = () => etat.catalogue.filter((c) => c.version === 'V1' && c.famille === 'zones');
// Cibles proposées au choix. Une cible retirée du choix (choix : false) n'y reste que pour qui l'a pour cible : il la voit encore,
// cochée, et peut en changer ; ses séries gardées restent lisibles.
const ciblesTir = () => ciblesConnues().filter((c) => c.choix !== false || (etat.cible && etat.cible.id === c.id));
const aller = (route) => { if (location.hash === route) rendre(); else location.hash = route; };
// Numéro de l'écran demandé en dernier. Un écran lit ses données avant de se dessiner : si un autre écran a été demandé
// entre-temps, il ne se dessine plus. Sans cela, l'écran le plus lent à lire s'affichait par-dessus celui qu'on venait d'ouvrir.
let tour = 0;
// Repère pour une action qui attend une lecture ou un enregistrement : `const ici = repere(); await … ; if (!ici()) return;`.
// Faux dès qu'un autre écran a été demandé : l'action ne dessine plus rien, n'ouvre plus de feuille et ne change plus d'écran.
// Ce qu'elle devait enregistrer l'est quand même.
const repere = () => { const moi = tour; return () => moi === tour; };
// Remplace l'écran en cours dans l'historique : après un tir, le bouton retour du téléphone ne doit pas en relancer un.
const remplacer = (route) => {
  try { history.replaceState(null, '', route); } catch { location.hash = route; return; }   // certains cadres interdisent de toucher à l'historique
  rendre();
};
// L'appli peut être affichée dans un aperçu, à l'intérieur d'une autre page : la caméra y est alors souvent interdite.
const dansUnCadre = (() => { try { return window.self !== window.top; } catch { return true; } })();
const armeEnClair = (a) => `${(CLICS.find(([v]) => v === `${a.clicValeur}|${a.clicUnite}`) || ['', `${a.clicValeur} ${a.clicUnite}`])[1]}, ${String(a.distanceM).replace('.', ',')} m, ${(CALIBRES.find(([v]) => v === a.calibreMm) || [0, `${a.calibreMm} mm`])[1]}`;

// --- Feuille du bas -----------------------------------------------------------

// L'arme des prochaines séries : une copie de sa fiche, gardée dans le réglage « arme » et recopiée dans chaque série.
const armeDe = (f) => ({ id: f.id, nom: f.nom, clicValeur: f.clicValeur, clicUnite: f.clicUnite, distanceM: f.distanceM, calibreMm: f.calibreMm, munition_id: f.munition_id || null });
// Sans fiche donnée (l'arme par défaut vient d'être supprimée), la plus ancienne fiche restante prend la place.
async function definirArme(fiche) {
  const choisie = fiche || (await base.listerFiches('armes'))[0] || null;
  etat.arme = choisie ? armeDe(choisie) : null;
  await base.ecrireReglage('arme', etat.arme);
}

// Un tiers de seconde sans toucher : ce qui vient d'apparaître sous le doigt n'obéit pas à un doigt qui rebondit.
// Un voile transparent couvre l'écran pendant ce temps. Le clavier n'est pas concerné.
let sourd = null, finSourd = 0;
function assourdir() {
  if (!sourd) {
    sourd = document.createElement('div'); sourd.className = 'sourd'; sourd.setAttribute('aria-hidden', 'true');
    // Le toucher absorbé ne fait rien du tout : sans cela, il retire le clavier au titre du nouvel écran (le navigateur
    // déplace le clavier vers ce qu'on touche, et le voile ne peut pas le recevoir).
    sourd.addEventListener('mousedown', (ev) => ev.preventDefault());
  }
  if (!sourd.isConnected) document.body.append(sourd);
  clearTimeout(finSourd);
  finSourd = setTimeout(() => sourd.remove(), REBOND_MS);
}

let feuilleOuverte = null;
function fermerFeuille() {
  if (!feuilleOuverte) return;
  const { voile, retour, touche } = feuilleOuverte;
  document.removeEventListener('keydown', touche);
  voile.remove(); assourdir();   // le second toucher d'un doigt qui rebondit ne tombe pas sur l'écran du dessous
  feuilleOuverte = null;
  if (retour && document.contains(retour)) retour.focus();
}

// contenu : HTML ; surAction(nom, feuille) est appelé pour chaque bouton portant data-action.
function ouvrirFeuille(titre, contenu, surAction) {
  fermerFeuille();
  const voile = document.createElement('div');
  voile.className = 'voile';
  voile.innerHTML = `<div class="feuille" role="dialog" aria-modal="true" aria-labelledby="feuille-titre"><h2 id="feuille-titre">${e(titre)}</h2>${contenu}</div>`;
  const feuille = voile.firstElementChild;
  const touche = (ev) => {
    if (ev.key === 'Escape') { ev.preventDefault(); fermerFeuille(); return; }
    if (ev.key !== 'Tab') return;
    const f = [...feuille.querySelectorAll('button, input, select')].filter((el) => !el.disabled);
    if (!f.length) return;
    if (ev.shiftKey && document.activeElement === f[0]) { ev.preventDefault(); f[f.length - 1].focus(); }
    else if (!ev.shiftKey && document.activeElement === f[f.length - 1]) { ev.preventDefault(); f[0].focus(); }
  };
  voile.addEventListener('click', (ev) => {
    if (ev.target === voile) { fermerFeuille(); return; }
    const bouton = ev.target.closest('[data-action]');
    if (bouton && !(bouton.type === 'submit' && bouton.form)) surAction(bouton.dataset.action, feuille);
  });
  // Au clavier, un champ qui prend le curseur ne reste pas caché sous le bouton collé au bas de la feuille.
  feuille.addEventListener('focusin', (ev) => requestAnimationFrame(() => {
    const pied = feuille.querySelector('.pied');
    if (!pied || pied.contains(ev.target) || !feuille.contains(ev.target)) return;
    const r = ev.target.getBoundingClientRect(), q = pied.getBoundingClientRect();
    if (r.bottom > q.top - 8 && r.top < q.bottom) feuille.scrollTop += r.bottom - q.top + 8;
  }));
  document.addEventListener('keydown', touche);
  feuilleOuverte = { voile, retour: document.activeElement, touche };
  document.body.append(voile); assourdir();   // ni sur un bouton de la feuille qui vient de s'ouvrir
  const premier = feuille.querySelector('input, select, button');
  if (premier) premier.focus();
  return feuille;
}

// --- Morceaux d'écran ------------------------------------------------------------

function onglets(actif) {
  const liste = [['tir', 'Tir', 'cible'], ['progression', 'Progression', 'courbe'], ['materiel', 'Matériel', 'materiel'], ['minuteur', 'Minuteur', 'chrono']];
  return `<nav class="onglets" aria-label="Parties de l'appli"><ul>${liste.map(([id, nom, ic]) =>
    `<li><a href="#/${id}"${id === actif ? ' aria-current="page"' : ''}>${icone(ic)}<span>${nom}</span></a></li>`).join('')}</ul></nav>`;
}

function page(actif, titre, contenu, avant = '', classe = '') {
  racine.className = '';
  racine.innerHTML = `<main class="page ${classe}"><header>${avant}<h1 tabindex="-1">${e(titre)}</h1></header>${contenu}</main>${onglets(actif)}`;
  document.title = `${titre} · ${NOM}`;
}

function resumeSerie(s) {
  const coups = s.coups_annonces > s.nb_impacts ? Math.round(s.coups_annonces) : 0;   // des coups tirés sans impact : la ligne le dit
  const morceaux = [`${coups ? `${coups} coups, ` : ''}${s.nb_impacts} impact${s.nb_impacts > 1 ? 's' : ''}`];
  if (s.dispersion_mm != null) morceaux.push(`groupement ${ecrireMm(s.dispersion_mm)} mm`);
  if (s.score_total != null) morceaux.push(`${s.score_total} points`);
  return morceaux.join(' · ');
}

// impacts : ceux de la série. Sa vignette la montre alors telle qu'elle a été tirée ; une cible neuve sur chaque ligne laissait
// croire que rien n'était gardé (remarque du tireur après la 1.0 bêta 9).
function ligneSerie(s, impacts = null) {
  const m = cibleDe(s.cible_id);
  return `<li><button class="ligne" data-serie="${e(s.id)}"><span class="vignette">${m ? dessinCible(m, impacts && impacts.length ? { impacts, vignette: true } : {}) : ''}</span>
    <span class="texte"><span class="titre">${e(dateSerie(s))}</span><span class="muet">${e(resumeSerie(s))}</span>
    ${s.simule ? '<span class="etiquette">Tir simulé</span>' : ''}${s.mode === 'photo' ? '<span class="etiquette neutre">Photo</span>' : ''}</span><span class="fin">${icone('chevron')}</span></button></li>`;
}

// --- Accueil ---------------------------------------------------------------------

async function ecranTir() {
  if (!etat.cible) { remplacer('#/cible'); return; }
  const moi = tour;
  // Une série en cours d'enregistrement n'apparaît pas ici à moitié : elle s'écrit d'un seul bloc (base.enregistrerSerie), série
  // interrompue comprise, et ces lectures attendent la fin de ce bloc.
  const [series, brouillon, fiches] = await Promise.all([base.listerSeries(), base.lireReglage('brouillon'), base.listerFiches('armes')]);
  if (moi !== tour) return;
  const derniere = series.length ? await base.lireSerie(series[0].id) : null;   // ses impacts, pour sa vignette
  if (moi !== tour) return;
  const annonce = annonceDe('tir');
  const m = etat.cible;
  const enAttente = !!(brouillon && brouillon.impacts && brouillon.impacts.length);
  page('tir', 'Tir', `
    ${annonce ? `<p class="message" role="status">${e(annonce)}</p>` : ''}
    ${base.sansStockage() ? '<p class="message alerte" role="status" id="sans-stockage">Ici, tes séries ne seront pas gardées après la fermeture. Pour les garder, ouvre l\'appli dans Safari ou Chrome, hors navigation privée.</p>' : ''}
    ${brouillon && brouillon.impacts && brouillon.impacts.length ? `<div class="message alerte" role="status" id="brouillon">
      <p>Série interrompue : ${brouillon.impacts.length} impact${brouillon.impacts.length > 1 ? 's' : ''} gardé${brouillon.impacts.length > 1 ? 's' : ''}. Garde-la ou efface-la avant d'en tirer une autre.</p>
      <div class="pile"><button class="bouton compact" id="btn-brouillon-voir">Garder et voir le résultat</button><button class="bouton compact discret" id="btn-brouillon-effacer">Effacer</button></div></div>` : ''}
    <section class="heros" aria-label="Ta cible">
      <div class="grande-cible">${dessinCible(m)}</div>
      <h2 id="nom-cible">${e(m.nom)}</h2>
      <button class="bouton discret compact" id="btn-changer-cible">Changer de cible</button>
      ${etat.arme && etat.arme.nom ? `<p class="muet" id="arme-en-cours">Arme : <strong>${e(etat.arme.nom)}</strong></p>${fiches.length > 1 ? '<button class="bouton discret compact" id="btn-changer-arme">Changer d\'arme</button>' : ''}` : ''}
    </section>
    ${series.length ? `<section class="bloc" aria-label="Dernière série"><h2>Dernière série</h2><ul class="liste">${ligneSerie(series[0], derniere ? derniere.impacts : null)}</ul></section>` : ''}
    ${enAttente ? '' : `<section class="bloc">
      <button class="bouton" id="btn-direct">${icone('camera')}Tirer en direct</button>
      <button class="bouton secondaire" id="btn-photo">${icone('photo')}Analyser une photo</button>
      <button class="bouton secondaire" id="btn-essai">${icone('essai')}Essayer sans caméra</button>
      <p class="muet">L'essai sans caméra simule une cible et des tirs, pour voir comment ça marche.</p>
    </section>`}
    <p class="muet signature" id="version">${e(NOM)} · version ${e(VERSION_LISIBLE)}</p>`, '', 'accueil');
  $('#btn-changer-cible').onclick = () => aller('#/cible');
  if ($('#btn-changer-arme')) $('#btn-changer-arme').onclick = () => feuilleArmeDefaut(fiches);
  if (!enAttente) {
    $('#btn-direct').onclick = () => aller('#/direct');
    $('#btn-essai').onclick = () => aller('#/essai');
    $('#btn-photo').onclick = () => aller('#/photo');
  }
  if ($('#btn-brouillon-voir')) {
    $('#btn-brouillon-voir').onclick = async () => {
      // Un second toucher pendant l'enregistrement ne doit rien refaire.
      const bouton = $('#btn-brouillon-voir');
      if (bouton.getAttribute('aria-busy') === 'true') return;
      bouton.setAttribute('aria-busy', 'true');
      const ici = repere();
      const modele = cibleDe(brouillon.cibleId);
      if (!modele) { await base.ecrireReglage('brouillon', null); annoncer('La cible de cette série n\'existe plus : la série n\'a pas pu être gardée.', 'tir'); if (ici()) rendre(); return; }
      let id;
      try {
        id = await garderSerie(brouillon.impacts, modele, brouillon);
      } catch (err) {
        // Le téléphone refuse de garder la série (plus de place, le plus souvent). Avant la 1.0 bêta 10, rien ne le disait et le
        // bouton restait sans effet. La série interrompue n'a pas bougé : elle est toujours proposée ici.
        bouton.removeAttribute('aria-busy');
        if (ici()) ouvrirFeuille('La série n\'a pas pu être gardée', `<p>${e(raisonRefus(err))}</p><p>Elle t'attend toujours ici, avec ses impacts. Libère un peu de place sur le téléphone, puis touche de nouveau « Garder et voir le résultat ».</p><button class="bouton" data-action="fermer">Compris</button>`, () => fermerFeuille());
        return;
      }
      if (ici()) aller(`#/serie/${encodeURIComponent(id)}`);   // écran quitté pendant l'enregistrement : la série est gardée, on n'y ramène pas
    };
    $('#btn-brouillon-effacer').onclick = async () => { const ici = repere(); await base.ecrireReglage('brouillon', null); annoncer('Série interrompue effacée.', 'tir'); if (ici()) rendre(); };
  }
}

// --- Choix de la cible ------------------------------------------------------------

// Chaque vignette montre sa cible en entier, à la taille de la vignette : deux vignettes ne se comparent donc pas entre elles
// (la carabine 10 m, presque toute noire, y paraît plus grosse que le pistolet 10 m). Le texte donne les deux tailles vraies.
const enMm = (v) => String(v).replace('.', ',');
function tailleCible(m) {
  const total = Math.max(m.visuel_mm || 0, ...(m.zones || []).map((z) => z.diametre_mm));
  // Espace insécable entre le nombre et « mm » : la ligne ne se coupe pas entre les deux.
  return total > m.visuel_mm ? `Rond noir de ${enMm(m.visuel_mm)}\u00a0mm, cible de ${enMm(total)}\u00a0mm` : `Rond noir de ${enMm(m.visuel_mm)}\u00a0mm : toute la cible`;
}

function ecranCible() {
  const premiere = !etat.cible;
  page('tir', 'Ta cible', `
    ${base.sansStockage() ? '<p class="message alerte" role="status" id="sans-stockage">Ici, tes séries ne seront pas gardées après la fermeture. Pour les garder, ouvre l\'appli dans Safari ou Chrome, hors navigation privée.</p>' : ''}
    <p>${premiere ? 'Choisis ta cible. Tu pourras en changer plus tard.' : 'Choisis la cible sur laquelle tu tires.'}</p>
    <ul class="liste">${ciblesTir().map((m) => `<li><button class="ligne" data-cible="${e(m.id)}" aria-pressed="${!!(etat.cible && etat.cible.id === m.id)}">
      <span class="vignette">${dessinCible(m)}</span>
      <span class="texte"><span class="titre">${e(m.nom)}</span><span class="muet">${e(tailleCible(m))}</span>
      ${m.etat === 'recoupé' ? '<span class="etiquette">Dimensions à confirmer</span>' : ''}</span>
      <span class="fin">${etat.cible && etat.cible.id === m.id ? icone('coche') : ''}</span></button></li>`).join('')}</ul>
    <p class="muet" id="cible-gongs">Les gongs du TAR ne sont pas une cible à filmer : ils se comptent pendant le match, dans le Minuteur (épreuves 830 et 832).</p>
    <button class="bouton secondaire compact" id="btn-cible-minuteur">Ouvrir le Minuteur</button>
    <p class="muet">L'ajout de ta propre cible arrive dans une prochaine version.</p>`,
  premiere ? '' : `<button class="bouton discret compact icone-seule" id="btn-retour" aria-label="Retour">${icone('gauche')}</button>`);
  if ($('#btn-retour')) $('#btn-retour').onclick = () => aller('#/tir');
  $('#btn-cible-minuteur').onclick = () => aller('#/minuteur');
}

// --- Tir en direct et essai sans caméra --------------------------------------------

class SourceCamera {
  constructor(video) { this.video = video; this.zone = null; this.flux = null; }
  async ouvrir() {
    this.flux = await ouvrirCamera(this.video);
    const w = this.video.videoWidth, h = this.video.videoHeight, c = Math.min(w, h);
    if (!(c > 0)) throw new Error('La caméra ne donne pas d\'image. Recharge la page, puis réessaie.');
    this.zone = { x: Math.round((w - c) / 2), y: Math.round((h - c) / 2), c };
  }
  prendre(ctx) {
    if (this.video.readyState < 2) return null;
    const z = this.zone;
    ctx.drawImage(this.video, z.x, z.y, z.c, z.c, 0, 0, COTE, COTE);
    this.gris = versGris(ctx.getImageData(0, 0, COTE, COTE).data, this.gris);
    return this.gris;
  }
  fermer() { fermerCamera(this.flux); this.video.srcObject = null; }
}

class SourceEssai {
  constructor(modele, graine) {
    this.modele = modele;
    this.sim = simulateurPour(modele, { cote: COTE, simu: { centre: { x: 252, y: 232 }, graine } });
    this.image = new ImageData(COTE, COTE);
    this.t = 0;
  }
  async ouvrir() {}
  prendre(ctx, t) {
    this.t = t;
    const g = this.sim.image(t), px = this.image.data;
    for (let i = 0, j = 0; i < g.length; i++, j += 4) { px[j] = px[j + 1] = px[j + 2] = g[i]; px[j + 3] = 255; }
    ctx.putImageData(this.image, 0, 0);
    return g;
  }
  // Un tir de plus, autour d'un point un peu décalé du centre : il y a ainsi un réglage à lire à la fin.
  // Les trous simulés ne se chevauchent pas : quand le groupe est plein, on vise plus large. Rend faux si rien n'a pu partir.
  tirer() {
    const v = this.modele.visuel_mm, avant = this.sim.tirs.length;
    for (const large of [1, 1.6, 2.6]) {
      this.sim.tirsAleatoires(1, { debut: this.t + 120, intervalle: 0, dispersionMm: v * 0.2 * large, centreMm: { x: v * 0.14, y: v * 0.09 } });
      if (this.sim.tirs.length > avant) return true;
    }
    return false;
  }
  fermer() {}
}

function consigneDe(T, r) {
  if (T.pleine && !T.manuel && r && r.etat === 'compte') return CONSIGNES.pleine;
  if (T.manuel) return T.manuel.erreur || CONSIGNES[T.manuel.centre ? 'main2' : 'main1'];
  if (!r) return CONSIGNES.cherche;
  if (r.etat === 'cherche') return CONSIGNES[r.raison] || CONSIGNES.cherche;
  if (r.etat === 'reference') return CONSIGNES.reference;
  if (r.instable) return CONSIGNES.instable;
  return r.tropPetit && T.mode !== 'essai' ? CONSIGNES.petit : CONSIGNES.compte;
}

function dessiner(T, r) {
  const c = T.ctxVue, k = VUE / COTE;
  c.drawImage(T.travail, 0, 0, VUE, VUE);
  const trouve = !!(r && r.etat !== 'cherche');
  // Coins du cadre.
  c.lineWidth = 8; c.lineCap = 'round';
  c.strokeStyle = trouve ? T.couleurs.ok : T.couleurs.attente;
  const a = VUE * 0.05, l = VUE * 0.1;
  c.beginPath();
  for (const [x, y, sx, sy] of [[a, a, 1, 1], [VUE - a, a, -1, 1], [a, VUE - a, 1, -1], [VUE - a, VUE - a, -1, -1]]) {
    c.moveTo(x + sx * l, y); c.lineTo(x, y); c.lineTo(x, y + sy * l);
  }
  c.stroke();
  // Cercle sur le rond noir, dès qu'il est vu.
  const g = T.seance.geometrie || (r && r.vue);
  if (g && !T.manuel) {
    c.lineWidth = 5; c.strokeStyle = trouve ? T.couleurs.ok : T.couleurs.attente;
    c.setLineDash(trouve ? [] : [14, 12]);
    c.beginPath(); c.arc(g.x * k, g.y * k, g.rayon * k, 0, Math.PI * 2); c.stroke();
    c.setLineDash([]);
  }
  if (T.manuel && T.manuel.centre) {
    c.fillStyle = T.couleurs.ok;
    c.beginPath(); c.arc(T.manuel.centre.x * k, T.manuel.centre.y * k, 10, 0, Math.PI * 2); c.fill();
  }
  // Impacts numérotés.
  const rayon = Math.max(20, (T.seance.geometrie ? T.calibreMm / T.seance.geometrie.mmParPixel / 2 : 0) * k);
  c.font = `700 ${Math.round(rayon * 1.25)}px ${T.couleurs.police}`; c.textAlign = 'center'; c.textBaseline = 'middle';
  for (const m of T.seance.positions()) {
    c.fillStyle = T.couleurs.impact; c.strokeStyle = T.couleurs.surImpact; c.lineWidth = 2.5;
    c.beginPath(); c.arc(m.x * k, m.y * k, rayon, 0, Math.PI * 2); c.fill(); c.stroke();
    c.fillStyle = T.couleurs.surImpact; c.fillText(String(m.n), m.x * k, m.y * k + 1);
  }
}

function majAffichage(T, r) {
  const texte = consigneDe(T, r);
  if (texte !== T.consigne) { T.consigne = texte; T.el.consigne.textContent = texte; }
  const n = T.seance.impacts.length;
  if (n !== T.nAffiche) {
    const monte = n > T.nAffiche;
    T.nAffiche = n;
    T.el.nombre.textContent = String(n);
    T.el.mot.textContent = n > 1 ? 'impacts' : 'impact';
    if (monte) { T.el.nombre.classList.remove('saut'); void T.el.nombre.offsetWidth; T.el.nombre.classList.add('saut'); }
    T.el.defaire.hidden = n === 0;
  }
  const compte = T.seance.etat === 'compte' && !T.manuel;
  T.el.terminer.disabled = !compte;
  // Pendant la courte attente entre deux tirs simulés, le bouton garde le focus (clavier) : il est seulement annoncé comme occupé.
  if (T.el.coup) { T.el.coup.disabled = !compte || !!T.pleine; T.el.coup.setAttribute('aria-disabled', String(performance.now() < T.coupJusqua)); }
  T.el.main.hidden = !(r && r.aide) || !!T.manuel || T.seance.etat !== 'cherche';
  T.el.recadrer.hidden = !(r && r.recadrer);
}

async function sauverBrouillon(T) {
  const g = T.seance.geometrie;
  const impacts = T.seance.impacts.map((m) => ({ xMm: m.xMm, yMm: m.yMm, t: m.t }));
  try {
    await base.ecrireReglage('brouillon', impacts.length ? {
      id: T.idSerie, cibleId: T.modele.id, simule: T.mode === 'essai', debut_le: T.debut_le, impacts,
      reperage: T.seance.manuel ? 'manuel' : 'auto', echelle: g ? g.mmParPixel : null, centre: g ? { x: g.x, y: g.y } : null,
    } : null);
  } catch { /* le brouillon est un filet de sécurité : son échec ne doit pas arrêter le tir */ }
}

function boucle(ts) {
  const T = etat.tir;
  if (!T) return;
  T.raf = requestAnimationFrame(boucle);
  if (T.fin) return;   // série en cours d'enregistrement : plus rien n'est compté, ce qui est à l'écran est ce qui est gardé
  if (ts - T.dernier < CADENCE_MS - 4) return;
  T.dernier = ts;
  const t = ts - T.t0;
  let gris = null;
  try { gris = T.source.prendre(T.ctxTravail, t); } catch { gris = null; }
  if (!gris) return;
  T.images++;
  if (T.manuel) { dessiner(T, null); majAffichage(T, null); return; }
  let r = T.seance.traiter(gris, t);
  // Cible trouvée mais petite à l'image : la caméra a plus de définition que l'image analysée, on s'en rapproche tout seul.
  if (r.etat === 'reference' && T.source.zone && T.rapprochements < 2 && !T.seance.manuel && T.seance.impacts.length === 0) {
    const z = zoneRapprochee(r.geometrie, T.source.zone, COTE, T.source.video.videoWidth, T.source.video.videoHeight);
    if (z) { T.source.zone = z; T.rapprochements++; T.seance = new Seance(COTE, COTE, T.modele, { calibreMm: T.calibreMm }); r = null; }
  }
  if (r && r.etat === 'compte' && !T.debut_le) T.debut_le = new Date().toISOString();
  if (r && r.nouveaux.length) {
    if (navigator.vibrate) { try { navigator.vibrate(40); } catch { /* sans vibreur */ } }
    sauverBrouillon(T);
  }
  T.dernierEtat = r;
  dessiner(T, r);
  majAffichage(T, r);
}

async function quitterTir() {
  const T = etat.tir;
  if (!T) return;
  etat.tir = null;
  cancelAnimationFrame(T.raf);
  try { T.source.fermer(); } catch { /* déjà fermée */ }
  if (T.verrou) { try { await T.verrou.release(); } catch { /* déjà libéré */ } }
}

// Enregistre une série terminée, puis efface le brouillon. Rend l'identifiant de la série.
// Une série en cours d'enregistrement : la garder une seconde fois (deux touchers rapprochés) rend le même travail, sans rien refaire.
const gardes = new Map();
function garderSerie(impacts, modele, infos) {
  const cle = infos.id || null;
  if (cle && gardes.has(cle)) return gardes.get(cle);
  const travail = garderSerieUneFois(impacts, modele, infos).finally(() => { if (cle) gardes.delete(cle); });
  if (cle) gardes.set(cle, travail);
  return travail;
}

async function garderSerieUneFois(impacts, modele, infos) {
  const b = bilanComplet(impacts, modele, etat.arme || (infos.calibre_photo_mm > 0 ? { calibreMm: infos.calibre_photo_mm } : null));
  // Un seul bloc d'écriture : la série, ses impacts, la sortie de ses cartouches et l'effacement de la série interrompue.
  // - Munitions : le lot choisi dans la fiche de l'arme baisse du nombre de coups de la série. Un tir simulé ne consomme rien.
  // - La série interrompue n'est effacée que si c'est celle qu'on garde : une photo validée ne doit pas emporter le filet de
  //   sécurité d'une autre série.
  // Page fermée en plein enregistrement : rien n'est écrit, et une série en direct reste proposée sur l'accueil.
  const id = await base.enregistrerSerie({
    id: infos.id || undefined, arme: etat.arme ? { ...etat.arme } : null,
    mode: infos.mode || 'direct', simule: !!infos.simule, cible_id: modele.id, photo: infos.photo || null, photo_demi_mm: infos.photo_demi_mm || null, calibre_photo_mm: infos.calibre_photo_mm || null, distance_m: etat.arme ? etat.arme.distanceM : null,
    echelle_mm_px: infos.echelle || null, centre_x: infos.centre ? infos.centre.x : null, centre_y: infos.centre ? infos.centre.y : null,
    reperage: infos.reperage || 'auto', dispersion_mm: b.groupementMm, biais_x_mm: b.droiteMm, biais_y_mm: b.hautMm,
    score_total: b.score ? b.score.total : null, debut_le: infos.debut_le || new Date().toISOString(), fin_le: new Date().toISOString(),
    ...(infos.coups > 0 ? { coups_annonces: infos.coups } : {}),
  }, impacts.map((m, i) => ({ ...m, points: b.score ? b.score.details[i].points : null })),
  { stock: !infos.simule, lot: etat.arme ? etat.arme.munition_id || null : null, cartouches: infos.coups > 0 ? infos.coups : impacts.length, brouillon: true });
  gardee = id;
  base.demanderStockageDurable();
  return id;
}

async function terminerTir() {
  const T = etat.tir;
  if (!T) return;
  const impacts = T.seance.impacts.map((m) => ({ xMm: m.xMm, yMm: m.yMm, t: m.t }));
  const ici = repere();
  if (!impacts.length) { await base.ecrireReglage('brouillon', null); annoncer('Aucun impact compté : rien n\'a été gardé.', 'tir'); if (ici()) remplacer('#/tir'); return; }
  if (T.fin) return;   // un second toucher sur « Terminer » pendant l'enregistrement
  T.fin = true;
  T.el.terminer.disabled = true; T.el.terminer.setAttribute('aria-busy', 'true');
  // Pendant l'enregistrement, la série est figée : l'écran de tir n'obéit plus (« Annuler », « Tirer un coup », recadrage), et
  // rien de plus n'est compté. Un impact compté ou annulé à ce moment récrivait la série interrompue après que l'enregistrement
  // l'avait effacée : l'accueil la proposait alors pour une série déjà gardée (quatrième contrôle de la 1.0 bêta 6, N9).
  const ecran = racine.querySelector('main');
  if (ecran) ecran.inert = true;
  const g = T.seance.geometrie;
  try {
    const id = await garderSerie(impacts, T.modele, { id: T.idSerie, simule: T.mode === 'essai', debut_le: T.debut_le, reperage: T.seance.manuel ? 'manuel' : 'auto', echelle: g.mmParPixel, centre: { x: g.x, y: g.y } });
    if (ici()) remplacer(`#/serie/${encodeURIComponent(id)}`);   // écran quitté pendant l'enregistrement : la série est gardée, on n'y ramène pas
  } catch (err) {
    if (!ici()) {
      // Écran quitté : les impacts restent dans la série interrompue, proposée sur l'accueil. L'accueil dira pourquoi elle y est
      // encore (cinquième contrôle de la 1.0 bêta 6, N10). Il ne peut pas être déjà dessiné : ses lectures attendent la fin de
      // cette écriture, qui tient les mêmes magasins.
      annoncer('La série n\'a pas pu être gardée. Elle t\'attend ici : libère un peu de place sur le téléphone, puis garde-la.', 'tir');
      return;
    }
    T.fin = false;
    if (ecran) ecran.inert = false;
    T.el.terminer.disabled = false; T.el.terminer.removeAttribute('aria-busy');
    // Le bouton, désactivé pendant l'enregistrement, a perdu le curseur : il le reprend, pour que la feuille le lui rende en
    // se fermant. Au clavier, Échap puis Entrée relancent alors l'enregistrement (même contrôle, N10).
    T.el.terminer.focus({ preventScroll: true });
    ouvrirFeuille('La série n\'a pas pu être gardée', `<p>${e(raisonRefus(err))}</p><p>Tes impacts sont toujours là. Libère un peu de place sur le téléphone, puis touche de nouveau « Terminer ».</p><button class="bouton" data-action="fermer">Compris</button>`, () => fermerFeuille());
  }
}

function demanderQuitter() {
  const T = etat.tir;
  const n = T ? T.seance.impacts.length : 0;
  if (!n) { remplacer('#/tir'); return; }
  ouvrirFeuille('Quitter la série ?', `<p>Tu as ${n} impact${n > 1 ? 's' : ''} compté${n > 1 ? 's' : ''}.</p>
    <button class="bouton" data-action="garder">Garder et voir le résultat</button>
    <button class="bouton danger" data-action="jeter">Quitter sans garder</button>
    <button class="bouton discret" data-action="continuer">Continuer la série</button>`, async (action) => {
    fermerFeuille();
    const ici = repere();
    if (action === 'garder') await terminerTir();
    if (action === 'jeter') { await base.ecrireReglage('brouillon', null); if (ici()) remplacer('#/tir'); }
  });
}

async function ecranDirect(mode) {
  if (!etat.cible) { remplacer('#/cible'); return; }
  // Une série interrompue attend sur l'accueil : on ne la laisse pas écraser par une nouvelle.
  const moi = tour;
  const enAttente = await base.lireReglage('brouillon');
  if (moi !== tour) return;
  if (enAttente && enAttente.impacts && enAttente.impacts.length) { remplacer('#/tir'); return; }
  const modele = etat.cible;
  racine.className = 'sombre';
  racine.innerHTML = `<main class="tir">
    <div class="haut"><button class="bouton discret compact icone-seule" id="btn-quitter" aria-label="Quitter">${icone('fermer')}</button>
      <p class="bandeau" id="bandeau">${mode === 'essai' ? 'Tir simulé : pour essayer sans caméra' : e(modele.nom)}</p><span class="icone-seule" aria-hidden="true"></span></div>
    <div class="cadre" id="cadre"><canvas id="vue" width="${VUE}" height="${VUE}" role="img" aria-label="Image de la cible"></canvas></div>
    <div class="cote">
      <h1 class="consigne" id="consigne" role="status" aria-live="polite" tabindex="-1">${mode === 'essai' ? CONSIGNES.cherche : 'J\'ouvre la caméra…'}</h1>
      <p class="compte" aria-live="polite"><span class="nombre chiffres" id="nombre">0</span><span id="mot">impact</span></p>
      <div class="actions">
        <button class="bouton secondaire" id="btn-main" hidden>${icone('main')}Placer à la main</button>
        <button class="bouton secondaire" id="btn-recadrer" hidden>La cible a bougé ? Recadrer</button>
        ${mode === 'essai' ? '<button class="bouton secondaire" id="btn-coup" disabled>Tirer un coup</button>' : ''}
        <div class="rangee"><button class="bouton discret" id="btn-defaire" aria-label="Annuler le dernier impact" hidden>${icone('defaire')}Annuler</button>
        <button class="bouton principal-clair" id="btn-terminer" disabled>Terminer</button></div>
      </div>
    </div>
    <video id="video" playsinline muted style="position:absolute;width:2px;height:2px;opacity:0;pointer-events:none"></video>
  </main>`;
  document.title = `Tir en direct · ${NOM}`;
  const travail = document.createElement('canvas');
  travail.width = travail.height = COTE;
  const graine = Number(new URLSearchParams(location.search).get('graine')) || (Date.now() % 9973) + 1;
  const arme = etat.arme;
  const source = mode === 'essai' ? new SourceEssai(modele, graine) : new SourceCamera($('#video'));
  const T = {
    mode, modele, travail, ctxTravail: travail.getContext('2d', { willReadFrequently: true }), ctxVue: $('#vue').getContext('2d'),
    source,
    // Le calibre sert à dire au comptage quelle taille de trou attendre. À la caméra, c'est celui de l'arme par défaut ;
    // en essai sans caméra, celui des trous que le tir simulé dessine, quelle que soit l'arme (second contrôle de la 1.0 bêta 6, N1).
    calibreMm: mode === 'essai' ? source.sim.o.calibreMm : (arme && arme.calibreMm > 0 ? arme.calibreMm : 5.6),
    idSerie: base.identifiant(), fin: false, coupJusqua: 0,
    seance: null, t0: 0, dernier: -1e9, images: 0, raf: 0, manuel: null, rapprochements: 0, debut_le: null, consigne: '', nAffiche: 0, dernierEtat: null, verrou: null,
    el: { consigne: $('#consigne'), nombre: $('#nombre'), mot: $('#mot'), defaire: $('#btn-defaire'), terminer: $('#btn-terminer'), main: $('#btn-main'), recadrer: $('#btn-recadrer'), coup: $('#btn-coup') },
    couleurs: { ok: jeton('--c-cadre-ok'), attente: jeton('--c-cadre-attente'), impact: jeton('--c-impact'), surImpact: jeton('--c-on-impact'), police: jeton('--police-chiffres') },
  };
  T.seance = new Seance(COTE, COTE, modele, { calibreMm: T.calibreMm });
  $('#btn-quitter').onclick = demanderQuitter;
  T.el.terminer.onclick = terminerTir;
  // Un doigt qui rebondit sur « Annuler » ne retire qu'un impact : pour en retirer deux, deux touchers posés.
  T.el.defaire.onclick = () => {
    const t = performance.now();
    if (t - (T.defaitA || 0) < REBOND_MS) return;
    T.defaitA = t; T.seance.annulerDernier(); sauverBrouillon(T); majAffichage(T, T.dernierEtat);
  };
  T.el.recadrer.onclick = () => { T.seance.recadrer(performance.now() - T.t0); T.el.recadrer.hidden = true; };
  T.el.main.onclick = () => { T.manuel = { centre: null }; majAffichage(T, null); };
  if (T.el.coup) T.el.coup.onclick = () => { if (performance.now() < T.coupJusqua) return; T.coupJusqua = performance.now() + 700; if (!T.source.tirer()) T.pleine = true; };
  $('#cadre').addEventListener('pointerdown', (ev) => {
    if (!T.manuel) return;
    const rect = ev.currentTarget.getBoundingClientRect();
    const p = { x: (ev.clientX - rect.left) / rect.width * COTE, y: (ev.clientY - rect.top) / rect.height * COTE };
    T.manuel.erreur = null;
    if (!T.manuel.centre) { T.manuel.centre = p; majAffichage(T, null); return; }
    try { T.seance.placerALaMain(T.manuel.centre, p); T.manuel = null; } catch (err) { T.manuel.erreur = `${err.message} Touche de nouveau le bord.`; }
    majAffichage(T, null);
  });
  try {
    await T.source.ouvrir();
  } catch (err) {
    if (moi !== tour) return;   // l'utilisateur est parti pendant l'ouverture : pas d'écran d'erreur par-dessus le sien
    racine.className = '';
    const texte = dansUnCadre && err.code === 'refus'
      ? 'La caméra n\'est pas disponible dans cet aperçu. Elle fonctionne quand l\'appli est ouverte à sa propre adresse, dans Safari ou Chrome.'
      : (err.message || 'La caméra n\'a pas pu démarrer.');
    page('tir', 'Caméra', `<div class="message erreur" role="alert"><p>${e(texte)}</p></div>
      <div class="bloc"><button class="bouton" id="btn-reessayer">Réessayer</button><button class="bouton secondaire" id="btn-essai">${icone('essai')}Essayer sans caméra</button>
      <button class="bouton discret" id="btn-retour">Retour</button></div>`);
    $('#btn-reessayer').onclick = () => rendre();
    $('#btn-essai').onclick = () => remplacer('#/essai');
    $('#btn-retour').onclick = () => remplacer('#/tir');
    $('h1').focus();
    return;
  }
  if (moi !== tour) { T.source.fermer(); return; }   // l'utilisateur est parti pendant l'ouverture
  // Garder l'écran allumé pendant la série. Dans un aperçu, le navigateur l'interdit : on ne le demande même pas.
  if (navigator.wakeLock && !dansUnCadre) { try { T.verrou = await navigator.wakeLock.request('screen'); } catch { /* l'écran pourra s'éteindre */ } }
  if (moi !== tour) { if (T.verrou) { try { T.verrou.release(); } catch { /* déjà rendu */ } } T.source.fermer(); return; }
  T.t0 = performance.now();
  etat.tir = T;
  majAffichage(T, null);
  T.raf = requestAnimationFrame(boucle);
}

// --- Résultat ---------------------------------------------------------------------

// Feuille à trois champs (clic, distance, calibre), ouverte depuis le résultat d'une série.
// Sans arme connue : elle crée la fiche « Mon arme », qui devient l'arme des prochaines séries, et la donne aux séries qui n'en ont pas.
// Avec une arme : elle règle cette série seulement ; une case permet de garder aussi ce réglage dans la fiche de l'arme par défaut.
function feuilleArme(idSerie, armeSerie, fiches, estDerniere) {
  const creation = !etat.arme, a = armeSerie || etat.arme || {};
  const clic = `${a.clicValeur || 0.25}|${a.clicUnite || 'moa'}`;
  const distance = a.distanceM || (etat.cible && DISTANCES[etat.cible.id]) || '';
  const saFiche = !creation && armeSerie && armeSerie.id ? fiches.find((f) => f.id === armeSerie.id) : null;
  // La case n'a de sens que pour la dernière série, tirée avec l'arme par défaut. Cochée d'office s'il n'y a qu'une arme.
  const proposerFiche = !!saFiche && estDerniere && etat.arme.id === saFiche.id;
  const feuille = ouvrirFeuille(creation ? 'Ton arme' : 'Réglage de cette série', `<form novalidate class="bloc">
    <p class="muet">${creation ? 'Pour convertir l\'écart en clics et compter les points. Demandé une seule fois.' : 'Pour une série tirée à une autre distance ou avec un autre réglage que d\'habitude.'}</p>
    <p class="message erreur echec" role="alert" tabindex="-1" hidden></p>
    <div class="champ"><label for="arme-clic">Un clic de ta visée vaut</label><select id="arme-clic">${CLICS.map(([v, n]) => `<option value="${v}"${v === clic ? ' selected' : ''}>${n}</option>`).join('')}</select></div>
    <div class="champ" id="champ-distance"><label for="arme-distance">Distance de tir, en mètres</label><input id="arme-distance" type="text" inputmode="decimal" autocomplete="off" maxlength="9" value="${e(String(distance).replace('.', ','))}" aria-describedby="arme-distance-erreur"><p class="erreur" id="arme-distance-erreur" hidden></p></div>
    <div class="champ"><label for="arme-calibre">Calibre</label><select id="arme-calibre">${CALIBRES.map(([v, n]) => `<option value="${v}"${Number(a.calibreMm || 5.6) === v ? ' selected' : ''}>${n}</option>`).join('')}</select></div>
    ${proposerFiche ? `<label class="case" for="arme-garder"><input id="arme-garder" type="checkbox"${fiches.length === 1 ? ' checked' : ''}><span>Garder aussi pour les prochaines séries (fiche « ${e(saFiche.nom)} »)</span></label>` : ''}
    <button class="bouton" type="submit" data-action="garder">Enregistrer</button><button class="bouton discret" type="button" data-action="fermer">Annuler</button></form>`, (action) => { if (action !== 'garder') fermerFeuille(); });
  // « Enregistrer » et la touche Entrée passent tous deux par l'envoi du formulaire.
  feuille.querySelector('form').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    // Saisie lue par l'appli elle-même : « 25,5 » et « 25.5 » sont compris sur tous les téléphones ; tout le reste est refusé.
    const distanceM = lireDistance($('#arme-distance', feuille).value), err = $('#arme-distance-erreur', feuille);
    if (!Number.isFinite(distanceM)) {
      err.textContent = 'Indique une distance entre 1 et 1000 mètres.'; err.hidden = false;
      $('#champ-distance', feuille).dataset.erreur = '1'; $('#arme-distance', feuille).setAttribute('aria-invalid', 'true'); $('#arme-distance', feuille).focus();
      return;
    }
    const [valeur, unite] = $('#arme-clic', feuille).value.split('|');
    const saisie = { clicValeur: Number(valeur), clicUnite: unite, distanceM, calibreMm: Number($('#arme-calibre', feuille).value) };
    const ici = repere();
    try {
      if (creation) {
        const fiche = await base.ecrireFiche('armes', { nom: base.nomLibre('Mon arme', fiches), munition_id: null, ...saisie });
        await definirArme(fiche);
        await appliquerArme(armeDe(fiche), idSerie);
      } else {
        let arme = { ...armeSerie, ...saisie };
        if (proposerFiche && $('#arme-garder', feuille).checked) {
          const fiche = await base.ecrireFiche('armes', { ...saFiche, ...saisie });
          await definirArme(fiche);
          arme = armeDe(fiche);
        }
        await changerArmeSerie(idSerie, arme);
      }
    } catch (erreur) {
      console.warn(erreur);
      const p = $('.echec', feuille); p.textContent = 'L\'enregistrement n\'a pas marché. Libère un peu de place sur le téléphone, puis réessaie.'; p.hidden = false; p.focus();
      return;
    }
    if (!ici()) return;
    fermerFeuille();
    rendre();
  });
}

// L'arme est gardée avec chaque série : le score et le réglage d'une série ne changent pas quand on change d'arme plus tard.
// Les séries tirées avant que l'arme soit connue reçoivent celle qu'on vient d'indiquer.
async function appliquerArme(arme, idSerie) {
  for (const s of await base.listerSeries()) {
    if (s.id !== idSerie && s.arme) continue;
    const donnees = await base.lireSerie(s.id);
    const modele = cibleDe(s.cible_id);
    if (!donnees || !modele) continue;
    const b = bilanComplet(donnees.impacts, modele, arme);
    await base.majSerie(s.id, { arme: { ...arme }, distance_m: arme.distanceM, score_total: b.score ? b.score.total : null });
  }
}

// Donne une autre arme (ou un autre réglage) à une série : score et réglage recalculés ; si le lot de munitions change,
// les cartouches de la série retournent dans l'ancien lot et sortent du nouveau.
async function changerArmeSerie(id, arme) {
  const donnees = await base.lireSerie(id);
  const modele = donnees && cibleDe(donnees.serie.cible_id);
  if (!modele) return;
  const { serie, impacts } = donnees, b = bilanComplet(impacts, modele, arme);
  const champs = { arme: { ...arme }, distance_m: arme.distanceM, score_total: b.score ? b.score.total : null };
  // Retour dans l'ancien lot, sortie du nouveau et fiche de la série : un seul bloc d'écriture.
  const ancien = serie.munition || null;
  const cartouches = ancien ? ancien.cartouches : (serie.coups_annonces > 0 ? serie.coups_annonces : impacts.length);
  if (serie.simule) await base.majSerie(id, champs);
  else await base.munitionsDeSerie(id, arme.munition_id || null, cartouches, champs);
}

// Liste d'armes à toucher, dans une feuille : chaque ligne porte l'action « fiche:<identifiant> ».
const lignesArmes = (fiches, idChoisie, etiquette) => `<ul class="liste">${fiches.map((f) => `<li><button class="ligne" data-action="fiche:${e(f.id)}"${f.id === idChoisie ? ' aria-pressed="true"' : ''}>
  <span class="texte"><span class="titre">${e(f.nom)}</span><span class="muet">${e(armeEnClair(f))}</span>${f.id === idChoisie ? `<span class="etiquette neutre">${etiquette}</span>` : ''}</span></button></li>`).join('')}</ul>`;

// Depuis le résultat : avec quelle arme cette série a-t-elle été tirée ?
async function ouvrirArmeSerie(id, serie) {
  const ici = repere();
  const fiches = await base.listerFiches('armes'), arme = serie.arme || null, derniere = (await base.listerSeries())[0];
  if (!ici()) return;   // écran quitté pendant la lecture : pas de feuille sur l'écran d'après
  const estDerniere = !derniere || derniere.id === id, saFiche = arme && arme.id ? fiches.find((f) => f.id === arme.id) : null;
  // Pas d'arme, ou une seule arme qui est déjà celle de la série : il n'y a rien à choisir, on va droit au réglage.
  if (!arme || !fiches.length || (fiches.length === 1 && saFiche)) { feuilleArme(id, arme, fiches, estDerniere); return; }
  ouvrirFeuille('Arme de cette série', `<p class="muet">Touche l'arme avec laquelle cette série a été tirée. Le réglage, le score et le stock de munitions suivent.</p>
    <p class="message erreur echec" role="alert" tabindex="-1" hidden></p>
    ${lignesArmes(fiches, saFiche ? saFiche.id : null, 'Arme de cette série')}
    <button class="bouton secondaire" data-action="main">Autre distance ou autre réglage, pour cette série</button>
    <button class="bouton discret" data-action="fermer">Annuler</button>`, async (action, feuille) => {
    if (action === 'main') { feuilleArme(id, arme, fiches, estDerniere); return; }
    const la = repere();
    if (action.startsWith('fiche:')) {
      const fiche = fiches.find((f) => f.id === action.slice(6));
      try { if (fiche) await changerArmeSerie(id, armeDe(fiche)); } catch (erreur) {
        console.warn(erreur);
        const p = $('.echec', feuille); p.textContent = 'Le changement n\'a pas marché. Libère un peu de place sur le téléphone, puis réessaie.'; p.hidden = false; p.focus();
        return;
      }
    }
    if (!la()) return;
    fermerFeuille(); rendre();
  });
}

// Depuis l'accueil : avec quelle arme tirer les prochaines séries ?
function feuilleArmeDefaut(fiches) {
  ouvrirFeuille('Ton arme pour les prochaines séries', `${lignesArmes(fiches, etat.arme ? etat.arme.id : null, 'En cours')}
    <button class="bouton discret" data-action="fermer">Annuler</button>`, async (action) => {
    const fiche = action.startsWith('fiche:') ? fiches.find((f) => f.id === action.slice(6)) : null;
    const ici = repere();
    if (fiche) await definirArme(fiche);
    if (!ici()) return;
    fermerFeuille(); rendre();
  });
}

// Une photo peut être analysée un autre jour que celui du tir : le tireur remet la bonne date, qui sert au carnet et aux courbes.
// Depuis le résultat d'une vraie série : combien de coups ont été tirés ? Un coup hors du carton ne laisse pas d'impact ;
// il compte zéro point dans la progression et, si l'arme a un lot, sort du lot comme les autres.
function feuilleCoupsSerie(id, serie, impacts) {
  const actuel = Math.max(impacts, serie.coups_annonces > 0 ? Math.round(serie.coups_annonces) : 0), mini = Math.max(1, impacts);
  const feuille = ouvrirFeuille('Coups tirés', `<form novalidate class="bloc">
    <p>Un coup hors du carton ne laisse pas d'impact. Indique combien de coups tu as tirés : un coup sans impact compte zéro point dans ta progression${serie.munition ? ', et sort du lot comme les autres' : ''}.</p>
    <div class="champ"><label for="serie-coups">Coups tirés pendant cette série</label><div class="pas"><button class="bouton secondaire compact" type="button" id="btn-serie-coups-moins" aria-label="Un coup de moins">−</button><input id="serie-coups" type="text" inputmode="numeric" autocomplete="off" maxlength="4" value="${actuel}" aria-describedby="serie-coups-erreur"><button class="bouton secondaire compact" type="button" id="btn-serie-coups-plus" aria-label="Un coup de plus">+</button></div>
      <p class="erreur" id="serie-coups-erreur" role="alert" hidden></p></div>
    <button class="bouton" type="submit" data-action="garder">Enregistrer</button>
    <button class="bouton discret" type="button" data-action="fermer">Annuler</button></form>`, () => fermerFeuille());
  const champ = feuille.querySelector('#serie-coups'), err = feuille.querySelector('#serie-coups-erreur');
  const lu = () => { const brut = champ.value.trim(); return /^\d{1,3}$/.test(brut) ? Number(brut) : NaN; };
  const pas = (d) => () => { const depart = lu(); champ.value = String(Math.max(mini, Math.min(999, (Number.isNaN(depart) ? actuel : depart) + d))); err.hidden = true; champ.removeAttribute('aria-invalid'); };
  feuille.querySelector('#btn-serie-coups-moins').onclick = pas(-1);
  feuille.querySelector('#btn-serie-coups-plus').onclick = pas(1);
  feuille.querySelector('form').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const n = lu();
    if (!(n >= mini)) {
      err.textContent = Number.isNaN(n) ? 'Indique un nombre de coups, de 1 à 999, en chiffres.' : `Cette série compte ${impacts} impact${impacts > 1 ? 's' : ''} : indique au moins ${mini} coup${mini > 1 ? 's' : ''}.`;
      err.hidden = false; champ.setAttribute('aria-invalid', 'true'); champ.focus(); return;
    }
    const ici = repere();
    try {
      const ligne = n !== actuel ? await base.coupsDeSerie(id, n) : null, mu = ligne && ligne.munition;
      if (mu && mu.sorties < mu.cartouches && mu.reste === 0) { const manque = mu.cartouches - mu.sorties; annoncer(`Lot « ${mu.nom} » vide : il lui manquait ${manque} cartouche${manque > 1 ? 's' : ''} pour ces ${n} coups.`, 'serie'); }
    } catch (erreur) { console.warn(erreur); err.textContent = 'Le nombre de coups n\'a pas pu être enregistré. Libère un peu de place sur le téléphone, puis réessaie.'; err.hidden = false; return; }
    if (!ici()) return;
    fermerFeuille(); rendre();
  });
}

function feuilleDateSerie(id, serie) {
  const aujourdHui = base.dateLocale(), jour = base.dateLocale(new Date(serie.debut_le));
  const feuille = ouvrirFeuille('Date du tir', `<form novalidate class="bloc">
    <div class="champ"><label for="serie-date">Jour où cette cible a été tirée</label><input id="serie-date" type="date" max="${aujourdHui}" value="${e(jour)}"><p class="erreur" id="serie-date-erreur" role="alert" hidden></p></div>
    <button class="bouton" type="submit" data-action="garder">Enregistrer</button>
    <button class="bouton discret" type="button" data-action="fermer">Annuler</button></form>`, () => fermerFeuille());
  feuille.querySelector('form').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const champ = feuille.querySelector('#serie-date'), err = feuille.querySelector('#serie-date-erreur'), choisi = champ.value;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(choisi) || choisi > aujourdHui || choisi < '2000-01-01') {
      err.textContent = 'Indique un jour, aujourd\'hui au plus tard.'; err.hidden = false; champ.setAttribute('aria-invalid', 'true'); champ.setAttribute('aria-describedby', 'serie-date-erreur'); champ.focus(); return;
    }
    const ici = repere();
    try { if (choisi !== jour) await base.daterSerie(id, choisi); } catch (erreur) { console.warn(erreur); err.textContent = 'La date n\'a pas pu être enregistrée. Libère un peu de place sur le téléphone, puis réessaie.'; err.hidden = false; return; }
    if (!ici()) return;
    fermerFeuille(); rendre();
  });
}

async function ecranSerie(id) {
  const moi = tour;
  const donnees = await base.lireSerie(id);
  if (moi !== tour) return;
  if (!donnees) { page('progression', 'Série', '<div class="vide"><p>Cette série n\'existe plus.</p><button class="bouton" id="btn-liste">Voir mes séries</button></div>'); $('#btn-liste').onclick = () => aller('#/progression'); return; }
  const { serie, impacts } = donnees;
  const modele = cibleDe(serie.cible_id);
  if (!modele) { page('progression', 'Série', '<p class="message erreur" role="alert">La cible de cette série n\'est plus dans l\'appli : le résultat ne peut pas être affiché.</p>'); return; }
  if (!serie.arme && etat.arme) { await appliquerArme(etat.arme, id); serie.arme = { ...etat.arme }; if (moi !== tour) return; }
  const arme = serie.arme || null;
  const armeScore = arme || (serie.calibre_photo_mm > 0 ? { calibreMm: serie.calibre_photo_mm } : null);   // photo : la taille des trous choisie sert au score
  const b = bilanComplet(impacts, modele, armeScore);
  const liste = consignes(b.correction);
  const sens = { gauche: 'vers la gauche', droite: 'vers la droite', haut: 'vers le haut', bas: 'vers le bas' };
  const groupe = b.n ? { xMm: b.droiteMm, yMm: -b.hautMm } : null;
  let reglage;
  if (!arme) reglage = `<p>Indique ton arme pour avoir le réglage en clics.</p><button class="bouton secondaire" id="btn-arme">Indiquer mon arme</button>`;
  else if (!liste || b.n < 1) reglage = '<p>Pas de réglage à proposer.</p>';
  else if (!liste.length) reglage = `<p class="consigne">${icone('coche')}Rien à toucher : ton groupement est centré.</p>`;
  else reglage = liste.map((c) => `<p class="consigne">${icone(c.sens)}<span><strong>${c.axe}</strong> : ${c.clics} clic${c.clics > 1 ? 's' : ''} ${sens[c.sens]}</span></p>`).join('')
    + (b.n < 3 ? '<p class="muet">Avec moins de 3 impacts, ce réglage est peu sûr.</p>' : '');
  // Photo gardée avec la série : la cible mise à plat, avec les impacts retenus.
  let photoSerie = '';
  if (serie.photo && serie.photo_demi_mm > 0) {
    etat.adressePhoto = URL.createObjectURL(serie.photo);
    const demi = serie.photo_demi_mm, taille = Math.max(3.2, 100 * (arme && arme.calibreMm ? arme.calibreMm : serie.calibre_photo_mm || 5.6) / (2 * demi));
    photoSerie = `<section class="bloc" aria-label="Photo"><h2>Photo</h2><div class="photo-vue lecture" id="photo-serie"><img src="${etat.adressePhoto}" alt="Photo de la cible, mise à plat, avec ${impacts.length > 1 ? `les ${impacts.length} impacts retenus` : 'l\'impact retenu'}">${impacts.map((m) => (Math.abs(m.xMm) > demi || Math.abs(m.yMm) > demi) ? '' : `<span class="marque" style="left:${(50 + 50 * m.xMm / demi).toFixed(2)}%;top:${(50 + 50 * m.yMm / demi).toFixed(2)}%;width:${taille.toFixed(2)}%"></span>`).join('')}</div></section>`;
  }
  // Munitions sorties du lot pour cette série, et alerte si le lot est bas aujourd'hui.
  let munitions = '';
  if (serie.munition || serie.coups_annonces) {
    const mu = serie.munition, lot = mu ? (await base.listerFiches('munitions')).find((l) => l.id === mu.id) : null;
    if (moi !== tour) return;   // un autre écran a été demandé pendant la lecture du lot
    munitions = `<section class="bloc" aria-label="Munitions" id="munitions-serie"><h2>Munitions</h2>
      ${serie.coups_annonces ? `<p class="muet" id="coups-serie">${serie.coups_annonces} coup${serie.coups_annonces > 1 ? 's' : ''} annoncé${serie.coups_annonces > 1 ? 's' : ''}, ${impacts.length} impact${impacts.length > 1 ? 's' : ''} retenu${impacts.length > 1 ? 's' : ''}.</p>` : ''}
      ${mu ? `<p id="stock-serie">${(mu.sorties ?? mu.cartouches) < mu.cartouches
    ? `${mu.cartouches} coup${mu.cartouches > 1 ? 's' : ''}, mais le lot « ${e(mu.nom)} » n'avait plus que ${mu.avant} cartouche${mu.avant > 1 ? 's' : ''} : il est à 0. Corrige le stock dans l'onglet Matériel s'il est faux.`
    : `${mu.cartouches} cartouche${mu.cartouches > 1 ? 's' : ''} sortie${mu.cartouches > 1 ? 's' : ''} du lot « ${e(mu.nom)} ». Il en restait ${mu.reste} après cette série.`}</p>` : ''}
      ${lot && stockBas(lot) ? `<p class="message alerte" role="status" id="stock-bas">${Number(lot.stock) > 0 ? `Stock bas : il reste aujourd'hui ${Number(lot.stock)} cartouche${Number(lot.stock) > 1 ? 's' : ''} du lot « ${e(lot.designation)} ».` : `Le lot « ${e(lot.designation)} » est vide.`}</p>` : ''}
      ${mu ? '<p class="muet">Un chiffre à corriger ? Onglet Matériel, puis le lot.</p>' : ''}</section>`;
  }
  const annonce = annonceDe('serie');
  // Gardée à l'instant : l'écran le dit, et dit vrai. Sans stockage (navigation privée), la série ne survivra pas à la fermeture.
  const vientDeGarder = gardee === id;
  if (vientDeGarder) gardee = null;
  // Sans stockage, l'avertissement reste à chaque ouverture du résultat : la série n'est toujours pas gardée (contre-essai, B10-2).
  const sansRien = base.sansStockage();
  const garde = sansRien ? '<p class="message alerte" role="status" id="serie-non-gardee">Ici, cette série sera perdue à la fermeture de l\'appli. Pour garder les suivantes, ouvre l\'appli dans Safari ou Chrome, hors navigation privée.</p>'
    : vientDeGarder && !serie.simule ? `<p class="message confirme" role="status" id="serie-gardee">${icone('coche')}<span>Série gardée. Ta progression est à jour.</span></p>` : '';
  // Tir simulé : la phrase rejoint le bandeau « Tir simulé ». Deux messages empilés disaient deux fois que c'était un essai (B10-1).
  const essaiGarde = vientDeGarder && !sansRien && serie.simule ? ' <span role="status" id="serie-gardee">Essai gardé. Il ne compte pas dans ta progression.</span>' : '';
  // D : du résultat aux courbes en un geste. L'onglet Progression est déjà allumé ici : le retoucher ne se devinait pas.
  // N (remarque du 2 janvier 2027) : le même bouton est répété en bas, au-dessus de « Nouvelle série ». L'écran d'une série fait
  // près de deux écrans de haut : arrivé à la cible et au score, celui du haut n'est plus à l'écran.
  const versCourbes = `<div class="fil"><button class="bouton discret compact" id="btn-courbes">${icone('gauche')}Mes courbes</button></div>`;
  page('progression', 'Résultat', `
    ${garde}
    ${annonce ? `<p class="message alerte" role="status" id="annonce-serie">${e(annonce)}</p>` : ''}
    ${serie.simule ? `<p class="message alerte" role="note" id="bandeau-simule">Tir simulé : ce n'est pas un résultat de stand.${essaiGarde}</p>` : ''}
    <p class="muet" id="date-serie">${e(dateSerie(serie))} · ${e(modele.nom)}${serie.reperage === 'manuel' ? ' · cible placée à la main' : ''}${serie.mode === 'photo' ? ' · d\'après une photo' : ''}</p>
    ${serie.mode === 'photo' ? '<button class="bouton discret compact" id="btn-date" style="align-self:flex-start">Ce tir date d\'un autre jour ?</button>' : ''}
    <div class="trace" id="trace">${dessinCible(modele, { impacts, calibreMm: armeScore ? armeScore.calibreMm : 0, groupe, titre: b.n > 1 ? `Tracé des ${b.n} impacts sur la cible` : 'Tracé de l\'impact sur la cible' })}</div>
    ${photoSerie}
    <section class="mesures" aria-label="Mesures">
      <div class="mesure large"><span class="muet">Groupement</span>${b.groupementMm == null
        ? '<span class="valeur moyen">Il faut au moins 2 impacts.</span>'
        : `<span class="valeur chiffres" id="val-groupement">${ecrireMm(b.groupementMm)}<small>mm</small></span><span class="muet">Plus grand écart entre deux impacts, de centre à centre.</span>`}</div>
      <div class="mesure"><span class="muet">Impacts</span><span class="valeur chiffres" id="val-impacts">${b.n}</span></div>
      <div class="mesure"><span class="muet">Score estimé</span><span class="valeur chiffres" id="val-score">${b.score ? b.score.total : '–'}<small>sur ${b.score ? b.score.max : '–'}</small></span>
        <span class="muet" id="val-mouches">${b.score && b.score.mouches ? `${b.score.mouches} mouche${b.score.mouches > 1 ? 's' : ''}. ` : ''}${b.score && !b.score.calibreConnu ? 'Compté au centre du trou.' : ''}</span></div>
      <div class="mesure large"><span class="muet">Centre du groupement</span><span class="valeur moyen" id="val-ecart">${e(phraseEcart(b.droiteMm, b.hautMm))}</span></div>
    </section>
    ${serie.simule ? '' : '<button class="bouton discret compact" id="btn-coups" style="align-self:flex-start">Un coup hors du carton ?</button>'}
    <section class="bloc reglage" aria-label="Réglage" id="reglage"><h2>Réglage</h2>${reglage}
      ${serie.mode === 'photo' ? '<p class="muet" id="sens-photo">Le sens du réglage suppose que le haut de la cible était en haut de la photo.</p>' : ''}
      ${arme ? `<p class="muet" id="arme-serie">Calculé pour : ${e(`${arme.nom ? `${arme.nom} · ` : ''}${armeEnClair(arme)}`)}.</p><button class="bouton discret compact" id="btn-arme" style="align-self:flex-start">Changer l'arme ou la distance de cette série</button>` : ''}</section>
    ${munitions}
    <section class="bloc">
      <button class="bouton secondaire" id="btn-courbes-bas">${icone('gauche')}Mes courbes</button>
      <button class="bouton" id="btn-nouvelle">Nouvelle série</button>
      <button class="bouton danger" id="btn-supprimer">${icone('corbeille')}Supprimer cette série</button>
    </section>
    <p class="muet">Les millimètres viennent de la taille connue du rond noir. Le score est une estimation : en compétition, il se compte à la jauge.</p>`, versCourbes, 'resultat');
  $('#btn-courbes').onclick = () => aller('#/progression');
  $('#btn-courbes-bas').onclick = () => aller('#/progression');
  $('#btn-arme').onclick = () => ouvrirArmeSerie(id, serie);
  if ($('#btn-date')) $('#btn-date').onclick = () => feuilleDateSerie(id, serie);
  if ($('#btn-coups')) $('#btn-coups').onclick = () => feuilleCoupsSerie(id, serie, impacts.length);
  $('#btn-nouvelle').onclick = () => aller(serie.mode === 'photo' ? '#/photo' : serie.simule ? '#/essai' : '#/direct');
  $('#btn-supprimer').onclick = () => ouvrirFeuille('Supprimer cette série ?', `<p>Elle sera effacée de ce téléphone. Ce n'est pas réversible.${serie.munition ? ' Le stock de munitions ne change pas.' : ''}</p>
    <button class="bouton danger" data-action="supprimer">Supprimer</button><button class="bouton discret" data-action="fermer">Garder la série</button>`, async (action) => {
    fermerFeuille();
    if (action !== 'supprimer') return;
    const ici = repere();
    await base.supprimerSerie(id);
    annoncer('Série supprimée.', 'progression');
    if (ici()) remplacer('#/progression');
  });
}

// --- Progression, Matériel, Minuteur ------------------------------------------------

// L'écran Progression est dans ecran-progression.js.

// Une adresse de série abîmée (copiée à moitié, par exemple) est traitée comme une série inconnue.
function identifiantDe(route) {
  try { return decodeURIComponent(route.slice(8)); } catch { return ''; }
}

// --- Aiguillage -----------------------------------------------------------------------

async function rendre() {
  const moi = ++tour;
  // L'écran qu'on quitte reste affiché le temps que le suivant lise ses données : il n'obéit plus (ni doigt, ni clavier).
  // Les onglets, hors de lui, restent utilisables. Le nouvel écran remplace celui-ci en se dessinant.
  const quitte = racine.querySelector('main');
  if (quitte) quitte.inert = true;
  fermerFeuille();
  await quitterTir();
  if (moi !== tour) return;
  quitterMinuteur();
  if (etat.adressePhoto) { URL.revokeObjectURL(etat.adressePhoto); etat.adressePhoto = null; }
  const route = location.hash || '#/tir';
  etat.route = route;
  try {
    if (route === '#/tir') await ecranTir();
    else if (route === '#/cible') ecranCible();
    else if (route === '#/direct') await ecranDirect('direct');
    else if (route === '#/essai') await ecranDirect('essai');
    else if (route === '#/photo') await ecranPhoto();
    else if (route.startsWith('#/serie/')) await ecranSerie(identifiantDe(route));
    else if (route === '#/progression') await ecranProgression();
    else if (route === '#/materiel') await ecranMateriel();
    else if (route === '#/minuteur') await ecranMinuteur();
    else if (route === '#/minuteur/cours') { remplacer('#/minuteur'); return; }   // page rechargée pendant un minuteur : retour à la liste
    else { remplacer('#/tir'); return; }
  } catch (err) {
    if (moi !== tour) return;
    racine.className = '';
    page(['progression', 'materiel', 'minuteur'].find((o) => route.startsWith(`#/${o}`)) || (route.startsWith('#/serie/') ? 'progression' : 'tir'), 'Un souci', `<div class="message erreur" role="alert"><p>${e(err && err.message ? err.message : 'Erreur inattendue.')}</p></div><button class="bouton" id="btn-recharger">Recharger l'appli</button>`);
    $('#btn-recharger').onclick = () => location.reload();
    console.error(err);
  }
  if (moi !== tour) return;   // un autre écran a été demandé : c'est lui qui règle le défilement et le voile
  if (quitte && quitte.isConnected) quitte.inert = false;   // rien n'a été redessiné (cas imprévu) : l'écran resté là obéit de nouveau
  const titre = $('h1', racine);
  if (titre && !etat.tir && document.activeElement === document.body) titre.focus({ preventScroll: true });
  window.scrollTo(0, 0);
  assourdir();   // l'écran qui vient d'apparaître sous le doigt n'obéit pas à un doigt qui rebondit
}

// Clics délégués : choix d'une cible, ouverture d'une série.
racine.addEventListener('click', async (ev) => {
  const cible = ev.target.closest('[data-cible]');
  if (cible) {
    etat.cible = cibleDe(cible.dataset.cible);
    const ici = repere();
    await base.ecrireReglage('cible_defaut', etat.cible.id);
    if (ici()) aller('#/tir');   // un onglet touché pendant l'enregistrement : la cible est choisie, on reste où le tireur est allé
    return;
  }
  const serie = ev.target.closest('[data-serie]');
  if (serie) { aller(`#/serie/${encodeURIComponent(serie.dataset.serie)}`); return; }
  // Onglet de l'adresse en cours touché de nouveau : l'adresse ne change pas, l'écran se redessine quand même.
  // C'est le moyen de réessayer après un écran « Un souci » (règlement du TAR pas arrivé, par exemple).
  const onglet = ev.target.closest('nav.onglets a');
  if (onglet && onglet.getAttribute('href') === location.hash) { ev.preventDefault(); rendre(); }
});

// Page d'une version plus ancienne que les données du téléphone : on ne montre pas une appli vide, on demande de recharger.
function ecranPerimee() {
  window.removeEventListener('hashchange', rendre);
  fermerFeuille();
  quitterTir();
  quitterMinuteur();
  racine.className = '';
  racine.innerHTML = `<main class="page"><header><h1 tabindex="-1">Mise à jour</h1></header>
    <div class="message alerte" role="alert" id="page-perimee"><p>L'appli a été mise à jour. Cette page vient d'une version plus ancienne : recharge-la pour continuer.</p><p>Tes séries sont gardées et t'attendent.</p></div>
    <button class="bouton" id="btn-recharger">Recharger l'appli</button></main>`;
  document.title = `Mise à jour · ${NOM}`;
  $('#btn-recharger').onclick = () => location.reload();
}

async function demarrer() {
  try {
    const reponse = await fetch('donnees/cibles.json');
    if (!reponse.ok) throw new Error('catalogue');
    etat.catalogue = (await reponse.json()).cibles;
  } catch {
    racine.innerHTML = '<main class="page"><div class="message erreur" role="alert"><p>Le catalogue des cibles n\'a pas pu être chargé. Vérifie ta connexion pour ce premier lancement, puis recharge la page.</p></div></main>';
    return;
  }
  try {
    etat.cible = cibleDe(await base.lireReglage('cible_defaut'));
    etat.arme = await base.reprendreDonnees();
  } catch (err) {
    if (base.pagePerimee()) { ecranPerimee(); return; }
    racine.innerHTML = `<main class="page"><div class="message erreur" role="alert"><p>${e(err.message)}</p></div></main>`;
    return;
  }
  // Une version plus récente de l'appli vient de s'ouvrir dans une autre fenêtre : cette page ne doit plus rien enregistrer.
  base.quandPerimee(ecranPerimee);
  brancherProgression({ page, $, e, icone, etat, aller, tour: () => tour, listerSeries: base.listerSeries, listerImpacts: base.listerImpacts, cibleDe, ligneSerie, annonceDe, sansStockage: base.sansStockage });
  brancherPhoto({ page, $, e, icone, etat, aller, remplacer, rendre, tour: () => tour, repere, garderSerie, annoncer, ouvrirFeuille, fermerFeuille, raisonRefus, calibres: CALIBRES, rebondMs: REBOND_MS, sansStockage: base.sansStockage,
    assourdir, cibles: ciblesConnues, choisirCible: async (id) => { const m = cibleDe(id); if (!m) return; etat.cible = m; await base.ecrireReglage('cible_defaut', m.id); } });
  // Une touche Entrée maintenue ne répète rien (sauf sur moins et plus) : elle passerait plusieurs étapes d'un coup, ou validerait
  // le formulaire de la feuille qu'elle vient d'ouvrir.
  document.addEventListener('keydown', (ev) => {
    if (ev.repeat && ev.key === 'Enter' && ev.target instanceof Element && !ev.target.closest('.pas')) ev.preventDefault();
  });
  brancherMateriel({ page, $, e, icone, etat, annoncer, annonceDe, rendre, tour: () => tour, repere, ouvrirFeuille, fermerFeuille, assourdir, clics: CLICS, calibres: CALIBRES, armeEnClair, definirArme });
  brancherMinuteur({ page, $, e, icone, etat, annoncer, annonceDe, rendre, tour: () => tour, repere, ouvrirFeuille, fermerFeuille, assourdir, racine, nom: NOM });
  window.addEventListener('hashchange', rendre);
  await rendre();
  // Le service worker garde l'appli pour qu'elle s'ouvre sans réseau au stand. Il exige https, sauf en local.
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || ['localhost', '127.0.0.1'].includes(location.hostname))) {
    navigator.serviceWorker.register('sw.js').catch(() => {});
  }
}

// Lecture de l'état pour les essais automatiques. Aucune commande cachée : lecture seule.
window.tir = {
  version: VERSION,
  etat: () => {
    const T = etat.tir;
    return {
      route: etat.route, cible: etat.cible ? etat.cible.id : null, arme: etat.arme, photo: etatPhoto(), minuteur: etatMinuteur(), sons: journalSons(), progression: etatProgression(),
      tir: T ? {
        mode: T.mode, etat: T.seance.etat, raison: T.seance.raison, images: T.images, manuel: !!T.manuel, rapprochements: T.rapprochements,
        zone: T.source.zone || null, geometrie: T.seance.geometrie, impacts: T.seance.impacts.map((m) => ({ n: m.n, xMm: m.xMm, yMm: m.yMm })),
        horsCible: T.seance.horsCible, trouAttenduPx: T.seance.detecteur.largeurTrouPx,
        verite: T.source.sim ? T.source.sim.verite.map((v) => ({ xMm: (v.x - T.source.sim.cx) * T.source.sim.o.mmParPixel, yMm: (v.y - T.source.sim.cy) * T.source.sim.o.mmParPixel, t: v.t })) : null,
      } : null,
    };
  },
};

demarrer();
