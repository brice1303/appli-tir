// Appli Tir : chef d'orchestre de l'interface.
import { Detecteur, versGris } from './vision/detecteur.js';
import { Simulateur } from './vision/simulateur.js';
import { bilanSerie, echelleDepuisPoints, texteSerie, mmParClic, ecrireNombre, lireNombre, phraseCorrection, ecrireReglage, placerEtiquettes } from './vision/mesures.js';
import { Stockage } from './stockage.js';
import { ouvrirCamera, fermerCamera, listerCameras, plageZoom, reglerZoom, infosFlux, cameraPossible } from './camera.js';

export const VERSION = '0.2.2';
const IPS = 8;                 // images analysées par seconde
const LARGEUR_TRAVAIL = 480;   // côté maximal de la zone analysée, en pixels
const IMAGES_REFERENCE = 8;    // images moyennées pour la référence

const $ = (id) => document.getElementById(id);
const appli = $('appli'), viseur = $('viseur'), cadre = $('cadre'), video = $('video'), demo = $('demo'), calque = $('calque');
const stockage = new Stockage();
const options = new URLSearchParams(location.search);
const nombre = ecrireNombre;
const echelleEnClair = (v) => nombre(v, v < 0.1 ? 3 : 2);
const DELAI_CONFIRMATION = 700; // ms : en deçà, un second appui est un double appui, pas une confirmation

const etat = {
  phase: 'accueil',      // accueil | cadrage | reference | serie | resultat
  source: null,          // { type, el, largeur, hauteur, flux, simu, t0 }
  zone: null,            // carré surveillé, en pixels de la source : { x, y, c }
  mode: null,            // pointage en cours : echelle1 | echelle2 | centre | ajout
  detecteur: null,
  cote: 0,               // côté de l'image de travail
  impacts: [],           // en pixels de la source
  mmParPixel: null,
  centreCible: null,
  pointsEchelle: [],
  refCompte: 0,
  signal: null,
  msParImage: 0,
  serieId: null,
  serieDate: null,
  reglages: stockage.lireReglages(),
  onglet: 'tir',
  detailId: null,
  occupe: false,
  verrou: null,
  selection: null,       // identifiant de l'impact choisi dans la bande, pour le retirer
  curseur: null,         // pointage au clavier : position en pixels de la source
  enregistree: false,    // la fiche affichée est-elle enregistrée telle quelle ?
  reglagesSerie: null,   // réglages d'une série reprise après un rechargement
  sourceReprise: null,
  erreurCamera: null,    // détail technique du dernier échec de caméra, pour le diagnostic
  nouvelleReference: false,
};

const travail = document.createElement('canvas');
const ctxTravail = travail.getContext('2d', { willReadFrequently: true });
let gris = null;
let horloge = null;

// --- Messages ----------------------------------------------------------------

let minuterieMessage = null;
function dire(texte) {
  const m = $('message');
  m.textContent = texte;
  m.hidden = false;
  clearTimeout(minuterieMessage);
  minuterieMessage = setTimeout(() => { m.hidden = true; }, 2600);
}

function alerter(texte) {
  $('bandeau-texte').textContent = texte;
  $('bandeau').hidden = false;
}
$('bandeau-fermer').addEventListener('click', () => { $('bandeau').hidden = true; });

// Action à confirmer : le premier appui change le libellé, le second exécute.
// Un second appui trop rapproché (double appui involontaire) est ignoré.
function deuxTemps(bouton, texteConfirmation, action) {
  const maintenant = performance.now();
  const arme = Number(bouton.dataset.arme || 0);
  if (arme) {
    if (maintenant - arme < DELAI_CONFIRMATION) return;
    desarmer(bouton);
    action();
    return;
  }
  bouton.dataset.arme = String(maintenant);
  bouton.dataset.texte = bouton.textContent;
  bouton.textContent = texteConfirmation;
  bouton.minuterie = setTimeout(() => desarmer(bouton), 6000);
}
function desarmer(bouton) {
  if (!bouton.dataset.arme) return;
  clearTimeout(bouton.minuterie);
  bouton.textContent = bouton.dataset.texte;
  delete bouton.dataset.arme;
  delete bouton.dataset.texte;
}
function mettreFocus(element) {
  try { element.focus({ preventScroll: true }); } catch { /* sans conséquence */ }
}

// --- Source d'images -----------------------------------------------------------

function installerSource(source) {
  etat.source = source;
  cadre.style.setProperty('--ratio', `${source.largeur} / ${source.hauteur}`);
  cadre.style.setProperty('--rn', String(source.largeur / source.hauteur));
  calque.width = source.largeur;
  calque.height = source.hauteur;
  const petit = Math.min(source.largeur, source.hauteur);
  const part = source.type === 'demo' ? 100 : 70;
  $('zone-taille').value = part;
  const c = Math.round(petit * part / 100);
  etat.zone = { x: Math.round((source.largeur - c) / 2), y: Math.round((source.hauteur - c) / 2), c };
  etat.phase = 'cadrage';
  etat.impacts = [];
  etat.mmParPixel = null;
  etat.centreCible = null;
  etat.pointsEchelle = [];
  etat.mode = null;
  etat.detecteur = null;
  etat.selection = null;
  etat.curseur = null;
  etat.reglagesSerie = null;
  etat.sourceReprise = null;
  $('form-echelle').hidden = true;
  $('bandeau').hidden = true;
  demarrerHorloge();
  rafraichir();
  mettreFocus($('btn-principal'));
}

// Une série interrompue qui attend à l'accueil n'est jamais écrasée : avant d'en commencer une autre,
// elle est rangée dans les séries enregistrées, avec une note qui le dit.
function rangerBrouillon() {
  const b = stockage.lireBrouillon();
  if (!b) return true;
  const n = b.impacts.length;
  // La note du tireur est close par un point avant d'y ajouter la mention de rangement.
  const note = String(b.notes || '').trim();
  const notes = [note && (/[.!?…]$/.test(note) ? note : `${note}.`), 'Série interrompue, rangée automatiquement.'].filter(Boolean).join(' ');
  const id = stockage.enregistrerSerie({ ...b, id: null, notes });
  if (!id) {
    alerter('Une série interrompue attend et n\'a pas pu être rangée dans les séries : reprends-la ou efface-la avant d\'en commencer une autre.');
    return false;
  }
  stockage.effacerBrouillon();
  dire(`La série interrompue (${n} tir${n > 1 ? 's' : ''}) est rangée dans l'onglet Séries.`);
  return true;
}

async function demarrerCamera(deviceId = null) {
  if (etat.occupe) return;
  const depuisAccueil = etat.phase === 'accueil';
  etat.occupe = true;
  try {
    if (etat.source) arreterSource(false);
    const flux = await ouvrirCamera(video, { deviceId });
    // La série interrompue n'est rangée qu'une fois la caméra ouverte : si la caméra ne s'ouvre pas,
    // aucune série ne commence et la reprise reste proposée. Si le rangement échoue, la caméra est relâchée.
    if (depuisAccueil && !rangerBrouillon()) { fermerCamera(flux); video.srcObject = null; return; }
    video.hidden = false;
    demo.hidden = true;
    installerSource({ type: 'camera', el: video, largeur: video.videoWidth || 1280, hauteur: video.videoHeight || 720, flux });
    preparerReglagesCamera(deviceId);
    etat.erreurCamera = null;
  } catch (e) {
    etat.erreurCamera = e.detail || e.code || String(e.message || e);
    // Dans une page affichée à l'intérieur d'une autre (aperçu), le navigateur bloque la caméra.
    const suite = !$('accueil-note').hidden && (e.code === 'refus' || e.code === 'indisponible' || e.code === 'inconnue')
      ? ' Cette page est affichée dans un cadre qui bloque la caméra : ouvre l\'appli à son adresse https, directement dans le navigateur.'
      : '';
    alerter(`${e.message}${suite} Tu peux essayer l'appli sur une cible simulée en attendant.`);
    rafraichir();
  } finally {
    etat.occupe = false;
  }
}

async function preparerReglagesCamera(choisie) {
  const flux = etat.source && etat.source.flux;
  const z = plageZoom(flux);
  $('zoom-bloc').hidden = !z;
  if (z) {
    const zoom = $('zoom');
    zoom.min = z.min; zoom.max = z.max; zoom.step = z.pas; zoom.value = z.actuel;
  }
  const cameras = await listerCameras();
  const choix = $('camera-choix');
  choix.replaceChildren(...cameras.map((c) => {
    const o = document.createElement('option');
    o.value = c.id; o.textContent = c.nom;
    return o;
  }));
  const actuelle = flux && flux.getVideoTracks()[0] && flux.getVideoTracks()[0].getSettings ? flux.getVideoTracks()[0].getSettings().deviceId : null;
  if (choisie || actuelle) choix.value = choisie || actuelle;
  $('camera-bloc').hidden = cameras.length < 2;
}

function demarrerDemo() {
  if (etat.phase === 'accueil' && !rangerBrouillon()) return;
  if (etat.source) arreterSource(false);
  const graine = Number(options.get('graine')) || 3;
  // Option d'essai : image en hauteur, comme un téléphone tenu debout.
  if (options.get('forme') === 'portrait') { demo.width = 360; demo.height = 640; }
  const simu = new Simulateur({ largeur: demo.width, hauteur: demo.height, graine });
  video.hidden = true;
  demo.hidden = false;
  const source = { type: 'demo', el: demo, largeur: demo.width, hauteur: demo.height, simu, t0: performance.now(), ctx: demo.getContext('2d'), image: null };
  source.image = source.ctx.createImageData(demo.width, demo.height);
  installerSource(source);
  peindreDemo();
}

function peindreDemo() {
  const s = etat.source;
  if (!s || s.type !== 'demo') return;
  const g = s.simu.image(performance.now() - s.t0);
  const d = s.image.data;
  for (let i = 0, j = 0; i < g.length; i++, j += 4) { d[j] = d[j + 1] = d[j + 2] = g[i]; d[j + 3] = 255; }
  s.ctx.putImageData(s.image, 0, 0);
}

function arreterSource(versAccueil = true) {
  clearInterval(horloge);
  horloge = null;
  if (etat.source && etat.source.flux) fermerCamera(etat.source.flux);
  video.srcObject = null;
  etat.source = null;
  etat.detecteur = null;
  etat.pointsEchelle = [];
  etat.selection = null;
  $('form-echelle').hidden = true;
  libererVeille();
  if (versAccueil) {
    etat.phase = 'accueil';
    etat.impacts = [];
    etat.mode = null;
    rafraichir();
  }
}

video.addEventListener('resize', () => {
  const s = etat.source;
  if (!s || s.type !== 'camera' || !video.videoWidth) return;
  if (video.videoWidth === s.largeur && video.videoHeight === s.hauteur) return;
  const enSerie = etat.phase === 'serie' || etat.phase === 'reference';
  installerSource({ ...s, largeur: video.videoWidth, hauteur: video.videoHeight });
  if (enSerie) alerter('Le format de l\'image a changé (téléphone tourné ?). Recadre la cible et reprends la référence.');
});

// --- Boucle d'analyse ----------------------------------------------------------

function demarrerHorloge() {
  clearInterval(horloge);
  horloge = setInterval(battre, 1000 / IPS);
}

function lireZone() {
  const { zone, source } = etat;
  const cote = Math.max(64, Math.min(LARGEUR_TRAVAIL, Math.round(zone.c)));
  if (travail.width !== cote) { travail.width = cote; travail.height = cote; gris = null; }
  ctxTravail.drawImage(source.el, zone.x, zone.y, zone.c, zone.c, 0, 0, cote, cote);
  const pixels = ctxTravail.getImageData(0, 0, cote, cote).data;
  gris = versGris(pixels, gris);
  return { gris, cote };
}

function battre() {
  const s = etat.source;
  if (!s) return;
  if (s.type === 'demo') peindreDemo();
  if (etat.phase === 'reference' || etat.phase === 'serie') {
    const debut = performance.now();
    let image;
    try {
      image = lireZone();
    } catch (e) {
      alerter('L\'image de la caméra n\'est pas lisible : ' + e.message);
      return;
    }
    if (etat.phase === 'reference') avancerReference(image);
    else analyser(image);
    etat.msParImage = etat.msParImage ? etat.msParImage * 0.8 + (performance.now() - debut) * 0.2 : performance.now() - debut;
  }
  dessiner();
  ecrireEtat();
}

function prendreReference() {
  if (!etat.source) return;
  etat.phase = 'reference';
  etat.refCompte = 0;
  etat.detecteur = null;
  etat.impacts = [];
  etat.serieId = null;
  etat.mode = null;
  etat.selection = null;
  etat.enregistree = false;
  etat.reglagesSerie = null;
  etat.sourceReprise = null;
  if (etat.pointsEchelle.length < 2) etat.pointsEchelle = [];
  $('form-echelle').hidden = true;
  rafraichir();
}

function avancerReference({ gris: g, cote }) {
  if (!etat.detecteur) {
    etat.detecteur = new Detecteur(cote, cote);
    etat.cote = cote;
    etat.detecteur.commencerReference(g);
  } else {
    etat.detecteur.ajouterReference(g);
  }
  etat.refCompte++;
  if (etat.refCompte >= IMAGES_REFERENCE) {
    etat.detecteur.terminerReference();
    etat.phase = 'serie';
    etat.serieDate = new Date().toISOString();
    programmerDemo();
    demanderVeille();
    rafraichir();
    dire(etat.nouvelleReference ? 'Nouvelle référence prise : les trous déjà là ne seront pas comptés.' : 'Référence prise. Tu peux tirer.');
    etat.nouvelleReference = false;
    if (!document.activeElement || document.activeElement === document.body) mettreFocus($('btn-principal'));
  }
}

function programmerDemo() {
  const s = etat.source;
  if (!s || s.type !== 'demo') return;
  const tirs = options.has('tirs') ? Math.max(0, Number(options.get('tirs')) || 0) : 8;
  const intervalle = Number(options.get('intervalle')) || 2500;
  const deja = s.simu.verite.length;
  s.simu.tirsAleatoires(tirs, { debut: performance.now() - s.t0 + 2000, intervalle, dispersionMm: 32, centreMm: { x: 14, y: -9 } });
  s.nouveauxTirs = s.simu.verite.length - deja;
}

function analyser({ gris: g }) {
  const r = etat.detecteur.traiter(g, performance.now());
  etat.signal = { etatImage: r.etat, ...r.signal };
  if (!r.nouveaux.length) return;
  const k = etat.zone.c / etat.cote;
  for (const m of r.nouveaux) {
    etat.impacts.push({ id: m.id, x: etat.zone.x + m.x * k, y: etat.zone.y + m.y * k, t: Date.now(), manuel: false });
  }
  viseur.classList.add('eclair');
  setTimeout(() => viseur.classList.remove('eclair'), 450);
  ecrireSerie();
}

// --- Veille de l'écran -----------------------------------------------------------

async function demanderVeille() {
  try {
    if (navigator.wakeLock) etat.verrou = await navigator.wakeLock.request('screen');
  } catch { /* le téléphone peut refuser : sans conséquence */ }
}
function libererVeille() {
  try { if (etat.verrou) etat.verrou.release(); } catch { /* rien */ }
  etat.verrou = null;
}
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible' && etat.phase === 'serie') demanderVeille();
});

// --- Dessin du calque ----------------------------------------------------------

function dessiner() {
  const s = etat.source;
  const ctx = calque.getContext('2d');
  ctx.clearRect(0, 0, calque.width, calque.height);
  if (!s) return;
  const boite = calque.getBoundingClientRect();
  const k = boite.width ? calque.width / boite.width : 1; // pixels de la source par pixel d'écran
  const z = etat.zone;

  // Zone surveillée : l'extérieur est assombri.
  ctx.fillStyle = 'rgba(0,0,0,0.45)';
  ctx.beginPath();
  ctx.rect(0, 0, calque.width, calque.height);
  ctx.rect(z.x, z.y, z.c, z.c);
  ctx.fill('evenodd');
  ctx.lineWidth = 3 * k;
  ctx.strokeStyle = '#1f4fff';
  ctx.strokeRect(z.x, z.y, z.c, z.c);

  // Repères d'échelle.
  if (etat.pointsEchelle.length) {
    ctx.strokeStyle = '#fff'; ctx.fillStyle = '#1f4fff'; ctx.lineWidth = 2 * k;
    if (etat.pointsEchelle.length === 2) {
      ctx.beginPath();
      ctx.moveTo(etat.pointsEchelle[0].x, etat.pointsEchelle[0].y);
      ctx.lineTo(etat.pointsEchelle[1].x, etat.pointsEchelle[1].y);
      ctx.strokeStyle = '#1f4fff'; ctx.lineWidth = 3 * k; ctx.stroke();
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 2 * k;
    }
    for (const p of etat.pointsEchelle) {
      ctx.beginPath(); ctx.arc(p.x, p.y, 7 * k, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    }
  }

  // Centre de la cible.
  if (etat.centreCible) {
    const c = etat.centreCible, r = 14 * k;
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 5 * k;
    for (let passe = 0; passe < 2; passe++) {
      ctx.beginPath();
      ctx.moveTo(c.x - r, c.y); ctx.lineTo(c.x + r, c.y);
      ctx.moveTo(c.x, c.y - r); ctx.lineTo(c.x, c.y + r);
      ctx.stroke();
      ctx.strokeStyle = '#1f4fff'; ctx.lineWidth = 2.5 * k;
    }
  }

  // Impacts numérotés. Chiffre noir sur pastille rose : lisible sur le papier comme sur le visuel noir.
  ctx.font = `700 ${13 * k}px system-ui, sans-serif`;
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  // Les numéros partent vers l'extérieur du groupement et s'écartent entre eux : lisibles même sur un groupement serré.
  const r = 11 * k;
  const bord = 10 * k; // une pastille fait 9 px d'écran de rayon : elle reste entière dans l'image
  const etiquettes = placerEtiquettes(etat.impacts, r * 1.9, 19.5 * k, { x0: bord, y0: bord, x1: calque.width - bord, y1: calque.height - bord });
  etat.etiquettes = etiquettes;
  etat.impacts.forEach((m, i) => {
    const choisi = m.id === etat.selection;
    ctx.lineWidth = (choisi ? 5 : 3) * k;
    ctx.strokeStyle = choisi ? '#1f4fff' : '#ff2e88';
    ctx.setLineDash(m.manuel ? [5 * k, 4 * k] : []);
    ctx.beginPath(); ctx.arc(m.x, m.y, r, 0, Math.PI * 2); ctx.stroke();
    ctx.setLineDash([]);
    // Trait de rappel quand l'étiquette a dû s'éloigner de son impact.
    const e = etiquettes[i], d = Math.hypot(e.x - m.x, e.y - m.y);
    if (d > r * 2.4) {
      ctx.lineWidth = 2 * k;
      ctx.beginPath(); ctx.moveTo(m.x + (e.x - m.x) / d * r, m.y + (e.y - m.y) / d * r); ctx.lineTo(e.x, e.y); ctx.stroke();
    }
  });
  etat.impacts.forEach((m, i) => {
    const choisi = m.id === etat.selection, e = etiquettes[i];
    ctx.fillStyle = choisi ? '#1f4fff' : '#ff2e88';
    ctx.beginPath(); ctx.arc(e.x, e.y, 9 * k, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = choisi ? '#fff' : '#000';
    ctx.fillText(String(i + 1), e.x, e.y + k);
  });

  // Curseur du pointage au clavier.
  if (etat.mode && etat.curseur) {
    const c = etat.curseur, r = 18 * k;
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 6 * k;
    for (let passe = 0; passe < 2; passe++) {
      ctx.beginPath();
      ctx.moveTo(c.x - r, c.y); ctx.lineTo(c.x - 4 * k, c.y); ctx.moveTo(c.x + 4 * k, c.y); ctx.lineTo(c.x + r, c.y);
      ctx.moveTo(c.x, c.y - r); ctx.lineTo(c.x, c.y - 4 * k); ctx.moveTo(c.x, c.y + 4 * k); ctx.lineTo(c.x, c.y + r);
      ctx.stroke();
      ctx.strokeStyle = '#000'; ctx.lineWidth = 2.5 * k;
    }
  }
}

// --- Pointage sur l'image --------------------------------------------------------

function versSource(ev) {
  const boite = calque.getBoundingClientRect();
  return {
    x: (ev.clientX - boite.left) / boite.width * calque.width,
    y: (ev.clientY - boite.top) / boite.height * calque.height,
  };
}

let glisse = null;
calque.addEventListener('click', (ev) => {
  if (!etat.source || !etat.mode) return;
  etat.curseur = null;
  pointer(versSource(ev));
});
calque.addEventListener('keydown', (ev) => {
  if (!etat.source) return;
  const s = etat.source;
  const pas = (ev.shiftKey ? 0.05 : 0.01) * Math.min(s.largeur, s.hauteur);
  if (!etat.mode) {
    // Pas de pointage en cours : au cadrage, les flèches déplacent le cadre de la zone surveillée.
    const sens = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[ev.key];
    if (!sens || etat.phase !== 'cadrage') return;
    ev.preventDefault();
    const z = etat.zone;
    z.x = Math.max(0, Math.min(s.largeur - z.c, z.x + sens[0] * pas));
    z.y = Math.max(0, Math.min(s.hauteur - z.c, z.y + sens[1] * pas));
    dessiner();
    return;
  }
  const c = etat.curseur || { x: etat.zone.x + etat.zone.c / 2, y: etat.zone.y + etat.zone.c / 2 };
  if (ev.key === 'ArrowLeft') c.x -= pas;
  else if (ev.key === 'ArrowRight') c.x += pas;
  else if (ev.key === 'ArrowUp') c.y -= pas;
  else if (ev.key === 'ArrowDown') c.y += pas;
  else if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); etat.curseur = c; pointer({ x: c.x, y: c.y }); return; }
  else return;
  ev.preventDefault();
  c.x = Math.max(0, Math.min(s.largeur, c.x));
  c.y = Math.max(0, Math.min(s.hauteur, c.y));
  etat.curseur = c;
  dessiner();
});
calque.addEventListener('pointerdown', (ev) => {
  if (!etat.source || etat.mode) return;
  const p = versSource(ev);
  if (etat.phase === 'cadrage') {
    glisse = { dx: p.x - etat.zone.x, dy: p.y - etat.zone.y };
    try { calque.setPointerCapture(ev.pointerId); } catch { /* rien */ }
  }
});
calque.addEventListener('pointermove', (ev) => {
  if (!glisse || etat.phase !== 'cadrage') return;
  const p = versSource(ev);
  placerZone(p.x - glisse.dx, p.y - glisse.dy, etat.zone.c);
  dessiner();
});
// Pendant le glissement du cadre, le navigateur ne doit pas y voir un défilement : sinon il avale
// l'appui qui suit de près (par exemple sur « Prendre la référence »).
calque.addEventListener('touchmove', (ev) => { if (ev.cancelable) ev.preventDefault(); }, { passive: false });
const finGlisse = () => { glisse = null; };
calque.addEventListener('pointerup', finGlisse);
calque.addEventListener('pointercancel', finGlisse);

function placerZone(x, y, c) {
  const s = etat.source;
  c = Math.max(64, Math.min(c, s.largeur, s.hauteur));
  etat.zone = {
    x: Math.round(Math.max(0, Math.min(s.largeur - c, x))),
    y: Math.round(Math.max(0, Math.min(s.hauteur - c, y))),
    c: Math.round(c),
  };
}

$('zone-taille').addEventListener('input', (ev) => {
  const s = etat.source;
  if (!s) return;
  const c = Math.min(s.largeur, s.hauteur) * Number(ev.target.value) / 100;
  const z = etat.zone;
  placerZone(z.x + z.c / 2 - c / 2, z.y + z.c / 2 - c / 2, c);
  dessiner();
  ecrireEtat();
});

function pointer(p) {
  if (etat.mode === 'echelle1') {
    etat.pointsEchelle = [p];
    etat.mode = 'echelle2';
  } else if (etat.mode === 'echelle2') {
    if (Math.hypot(p.x - etat.pointsEchelle[0].x, p.y - etat.pointsEchelle[0].y) < 4) { dire('Les deux repères sont trop proches.'); return; }
    etat.pointsEchelle.push(p);
    etat.mode = null;
    etat.curseur = null;
    $('form-echelle').hidden = false;
    $('echelle-mm').value = '';
    erreurEchelle('');
    rafraichir();
    $('echelle-mm').focus();
    $('form-echelle').scrollIntoView({ block: 'nearest' });
    return;
  } else if (etat.mode === 'centre') {
    etat.centreCible = p;
    etat.mode = null;
    etat.curseur = null;
    garderBrouillon();
    dire('Centre de la cible pointé.');
  } else if (etat.mode === 'ajout') {
    etat.impacts.push({ id: `m${Date.now()}${Math.floor(Math.random() * 1000)}`, x: p.x, y: p.y, t: Date.now(), manuel: true });
    etat.mode = null;
    etat.curseur = null;
    ecrireSerie();
  }
  rafraichir();
}

function basculerMode(mode) {
  etat.mode = etat.mode === mode || (mode === 'echelle1' && etat.mode === 'echelle2') ? null : mode;
  if (mode === 'echelle1') { etat.pointsEchelle = []; $('form-echelle').hidden = true; }
  etat.curseur = null;
  rafraichir();
}

$('btn-echelle').addEventListener('click', () => basculerMode('echelle1'));
$('btn-centre').addEventListener('click', () => basculerMode('centre'));
$('btn-ajouter').addEventListener('click', () => basculerMode('ajout'));
$('btn-annuler').addEventListener('click', () => {
  // Retire le tir choisi dans la bande, ou à défaut le dernier.
  let i = etat.impacts.findIndex((m) => m.id === etat.selection);
  const choisi = i >= 0;
  if (!choisi) i = etat.impacts.length - 1;
  if (i < 0) return;
  const [m] = etat.impacts.splice(i, 1);
  if (!m.manuel && etat.detecteur) etat.detecteur.annuler(m.id);
  etat.selection = null;
  ecrireSerie();
  dessiner();
  dire(choisi ? `Tir n° ${i + 1} retiré. Les suivants sont renumérotés.` : 'Dernier impact retiré.');
  if ($('btn-annuler').disabled) mettreFocus($('btn-ajouter')); // plus rien à retirer : le bouton désactivé perdrait le focus
});

function erreurEchelle(texte) {
  $('echelle-erreur').textContent = texte;
  $('echelle-erreur').hidden = !texte;
  if (texte) $('echelle-mm').setAttribute('aria-invalid', 'true'); else $('echelle-mm').removeAttribute('aria-invalid');
}
$('form-echelle').addEventListener('submit', (ev) => {
  ev.preventDefault();
  if (etat.pointsEchelle.length < 2) {
    $('form-echelle').hidden = true;
    dire('Les repères ont été effacés : recommence l\'étalonnage.');
    rafraichir();
    return;
  }
  const mm = lireNombre($('echelle-mm').value);
  if (!(mm > 0)) { erreurEchelle('Écris la distance en millimètres, par exemple 50 ou 62,5.'); return; }
  try {
    etat.mmParPixel = echelleDepuisPoints(etat.pointsEchelle[0], etat.pointsEchelle[1], mm);
  } catch (e) {
    erreurEchelle(e.message);
    return;
  }
  erreurEchelle('');
  $('form-echelle').hidden = true;
  garderBrouillon();
  dire(`Échelle réglée : 1 pixel = ${echelleEnClair(etat.mmParPixel)} mm.`);
  rafraichir();
  mettreFocus($('btn-echelle'));
});
$('echelle-abandon').addEventListener('click', () => {
  etat.pointsEchelle = [];
  $('form-echelle').hidden = true;
  erreurEchelle('');
  rafraichir();
  mettreFocus($('btn-echelle'));
});

// --- Série en cours ------------------------------------------------------------

function serieCourante() {
  return {
    id: etat.serieId,
    date: etat.serieDate,
    reglages: { ...(etat.reglagesSerie || etat.reglages) },
    mmParPixel: etat.mmParPixel,
    centreCible: etat.centreCible,
    impacts: etat.impacts.map(({ x, y, t, manuel }) => ({ x, y, t, manuel })),
    notes: $('resultat-notes').value.trim(),
    source: etat.source ? etat.source.type : etat.sourceReprise,
  };
}

// Brouillon : la série en cours est gardée à chaque changement. Si la page est rechargée ou fermée
// (geste involontaire, téléphone qui libère la mémoire), l'accueil propose de la reprendre.
function garderBrouillon() {
  if (etat.phase !== 'serie' && etat.phase !== 'resultat') return;
  if (!etat.impacts.length || etat.enregistree) { stockage.effacerBrouillon(); return; }
  stockage.enregistrerBrouillon(serieCourante());
}

function ecrireSerie() {
  const n = etat.impacts.length;
  const bande = $('bande');
  // À lire avant tout changement : le compteur, en s'élargissant, rétrécit la bande.
  const defilement = bande.scrollLeft;
  const aLaFin = bande.scrollLeft + bande.clientWidth >= bande.scrollWidth - 60;
  $('compteur').textContent = `${n} tir${n > 1 ? 's' : ''}`;
  if (!etat.impacts.some((m) => m.id === etat.selection)) etat.selection = null;
  bande.replaceChildren(...etat.impacts.map((m, i) => {
    const bouton = document.createElement('button');
    bouton.type = 'button';
    bouton.textContent = String(i + 1);
    bouton.setAttribute('aria-pressed', m.id === etat.selection ? 'true' : 'false');
    bouton.setAttribute('aria-label', `Tir n° ${i + 1}${m.manuel ? ', ajouté à la main' : ''}`);
    bouton.addEventListener('click', () => {
      etat.selection = etat.selection === m.id ? null : m.id;
      ecrireSerie();
      dessiner();
      // La bande vient d'être redessinée : le focus revient sur la puce du même tir.
      const puce = $('bande').children[i] && $('bande').children[i].querySelector('button');
      if (puce) mettreFocus(puce);
    });
    const li = document.createElement('li');
    if (m.manuel) { li.className = 'manuel'; li.title = 'Ajouté à la main'; }
    li.append(bouton);
    return li;
  }));
  // La bande suit le dernier tir, sauf si le tireur l'a fait défiler ou a choisi un tir.
  bande.scrollLeft = aLaFin && !etat.selection ? bande.scrollWidth : defilement;
  const rang = etat.impacts.findIndex((m) => m.id === etat.selection);
  $('btn-annuler').textContent = rang >= 0 ? `Retirer le tir n° ${rang + 1}` : 'Annuler le dernier';
  $('btn-annuler').disabled = n === 0;
  garderBrouillon();
}

function terminerSerie() {
  etat.phase = 'resultat';
  etat.mode = null;
  etat.selection = null;
  etat.enregistree = false;
  libererVeille();
  $('resultat-notes').value = '';
  $('form-echelle').hidden = true;
  if (etat.pointsEchelle.length < 2 || !etat.mmParPixel) etat.pointsEchelle = [];
  rafraichir();
  ecrireResultat();
  garderBrouillon();
  window.scrollTo(0, 0);
  mettreFocus($('resultat-titre'));
}

function ecrireResultat() {
  const serie = serieCourante();
  rendreBilan($('resultat-corps'), serie);
  $('resultat-texte').value = texteSerie(serie);
  $('btn-enregistrer').disabled = etat.enregistree;
  $('btn-enregistrer').textContent = etat.enregistree ? 'Série enregistrée' : etat.serieId ? 'Enregistrer les changements' : 'Enregistrer la série';
  // Fiche reprise après un rechargement : il n'y a plus de cible à l'image.
  $('btn-meme-cible').hidden = !etat.source;
  $('btn-autre-cible').hidden = !etat.source;
  $('btn-accueil').hidden = !!etat.source;
  for (const id of ['btn-meme-cible', 'btn-autre-cible', 'btn-accueil']) desarmer($(id));
}
$('resultat-notes').addEventListener('input', () => {
  $('resultat-texte').value = texteSerie(serieCourante());
  // Des notes écrites après l'enregistrement rouvrent l'enregistrement.
  if (etat.enregistree) {
    etat.enregistree = false;
    $('btn-enregistrer').disabled = false;
    $('btn-enregistrer').textContent = 'Enregistrer les changements';
  }
  garderBrouillon();
});

$('btn-enregistrer').addEventListener('click', () => {
  const id = stockage.enregistrerSerie(serieCourante());
  if (!id) { alerter('La série n\'a pas pu être enregistrée : le stockage du navigateur est plein ou bloqué. Copie le texte pour le coach afin de ne pas la perdre.'); return; }
  etat.serieId = id;
  etat.enregistree = true;
  stockage.effacerBrouillon();
  $('btn-enregistrer').textContent = 'Série enregistrée';
  $('btn-enregistrer').disabled = true;
  mettreFocus($('btn-copier')); // le bouton désactivé perdrait le focus
  for (const b of ['btn-meme-cible', 'btn-autre-cible', 'btn-accueil']) desarmer($(b));
  dire(stockage.persistant ? 'Série enregistrée sur ce téléphone.' : 'Série gardée jusqu\'à la fermeture : ce navigateur bloque le stockage.');
});

async function copier(texte, zoneTexte) {
  try {
    await navigator.clipboard.writeText(texte);
    dire('Texte copié. Colle-le dans ta conversation avec le coach.');
  } catch {
    if (zoneTexte) {
      const d = zoneTexte.closest('details');
      if (d) d.open = true;
      zoneTexte.focus();
      zoneTexte.select();
    }
    dire('Copie automatique refusée : le texte est sélectionné, copie-le à la main.');
  }
}
$('btn-copier').addEventListener('click', () => copier($('resultat-texte').value, $('resultat-texte')));

// Quitter la fiche : si la série n'est pas enregistrée et contient des tirs, il faut confirmer.
const CONFIRMATIONS = {
  'btn-meme-cible': 'Abandonner cette série et en refaire une ?',
  'btn-autre-cible': 'Abandonner cette série et changer de cible ?',
  'btn-accueil': 'Abandonner cette série et revenir à l\'accueil ?',
};
function quitterFiche(bouton, action) {
  const aPerdre = etat.impacts.length > 0 && !etat.enregistree;
  if (!aPerdre) { action(); return; }
  // Un seul bouton armé à la fois, et chacun dit ce qu'il fera.
  for (const id of Object.keys(CONFIRMATIONS)) if (id !== bouton.id) desarmer($(id));
  deuxTemps(bouton, CONFIRMATIONS[bouton.id], () => { stockage.effacerBrouillon(); action(); });
}
$('btn-meme-cible').addEventListener('click', (ev) => quitterFiche(ev.currentTarget, () => {
  if (!etat.source) { versAccueil(); return; }
  // Une nouvelle référence est prise : les trous apparus depuis la série précédente ne seront pas comptés.
  etat.nouvelleReference = true;
  prendreReference();
}));
$('btn-autre-cible').addEventListener('click', (ev) => quitterFiche(ev.currentTarget, () => {
  if (!etat.source) { versAccueil(); return; }
  if (etat.source.type === 'demo') { demarrerDemo(); return; }
  etat.impacts = [];
  etat.serieId = null;
  etat.detecteur = null;
  etat.mmParPixel = null;
  etat.centreCible = null;
  etat.pointsEchelle = [];
  etat.enregistree = false;
  etat.phase = 'cadrage';
  rafraichir();
  dire('Nouvelle cible : l\'échelle et le centre sont à refaire.');
}));
$('btn-accueil').addEventListener('click', (ev) => quitterFiche(ev.currentTarget, versAccueil));
function versAccueil() {
  etat.phase = 'accueil';
  etat.impacts = [];
  etat.serieId = null;
  etat.enregistree = false;
  etat.reglagesSerie = null;
  etat.sourceReprise = null;
  rafraichir();
}

// Reprise d'une série interrompue par un rechargement de la page.
function ecrireReprise() {
  const b = etat.phase === 'accueil' ? stockage.lireBrouillon() : null;
  $('reprise').hidden = !b;
  if (!b) return;
  const n = b.impacts.length;
  const d = new Date(b.date);
  const quand = isNaN(d) ? '' : ` du ${d.toLocaleString('fr-FR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })}`;
  $('reprise-texte').textContent = `Une série${quand} n'a pas été enregistrée : ${n} tir${n > 1 ? 's' : ''}.`;
}
$('btn-reprendre').addEventListener('click', () => {
  desarmer($('btn-oublier')); // « Effacer cette série » ne reste pas armé une fois la série reprise
  const b = stockage.lireBrouillon();
  if (!b) { rafraichir(); return; }
  etat.impacts = b.impacts.map((m, i) => ({ id: `r${i}`, x: m.x, y: m.y, t: m.t, manuel: !!m.manuel }));
  etat.mmParPixel = b.mmParPixel > 0 ? b.mmParPixel : null;
  etat.centreCible = b.centreCible && Number.isFinite(b.centreCible.x) ? b.centreCible : null;
  etat.serieDate = b.date || new Date().toISOString();
  etat.serieId = null;
  etat.reglagesSerie = b.reglages;
  etat.sourceReprise = b.source || null;
  etat.enregistree = false;
  etat.phase = 'resultat';
  etat.onglet = 'tir';
  $('resultat-notes').value = b.notes || '';
  rafraichir();
  ecrireResultat();
  window.scrollTo(0, 0);
  mettreFocus($('resultat-titre'));
});
$('btn-oublier').addEventListener('click', (ev) => deuxTemps(ev.currentTarget, 'Confirmer : effacer cette série', () => {
  stockage.effacerBrouillon();
  rafraichir();
  dire('Série effacée.');
}));

// --- Fiche de résultat -----------------------------------------------------------

function el(nom, attributs = {}, ...enfants) {
  const e = document.createElement(nom);
  for (const [k, v] of Object.entries(attributs)) {
    if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v; else e.setAttribute(k, v);
  }
  e.append(...enfants);
  return e;
}

function bilanDe(serie) {
  const r = serie.reglages || {};
  return bilanSerie(serie.impacts, {
    mmParPixel: serie.mmParPixel,
    centreCible: serie.centreCible,
    clic: r.clicValeur > 0 ? { valeur: r.clicValeur, unite: r.clicUnite || 'moa' } : null,
    distanceM: r.distanceM,
  });
}

function rendreBilan(conteneur, serie) {
  const b = bilanDe(serie);
  const chiffre = (titre, valeur, unite) => el('div', {}, el('dt', { text: titre }), el('dd', {}, valeur, unite ? el('small', { text: ' ' + unite }) : ''));
  const blocs = [chiffre('Tirs', String(b.tirs))];
  if (b.tirs) {
    blocs.push(chiffre('Dispersion maximale', nombre(b.dispersionMax), b.unite));
    blocs.push(chiffre('Rayon moyen', nombre(b.rayonMoyen), b.unite));
    if (b.centreConnu) blocs.push(chiffre('Écart au centre', nombre(b.ecart), b.unite));
  }
  const enfants = [el('dl', { class: 'chiffres' }, ...blocs)];
  if (b.tirs) {
    enfants.push(tracer(serie, b));
    if (b.centreConnu) {
      const h = b.droite >= 0 ? 'à droite' : 'à gauche', v = b.haut >= 0 ? 'en haut' : 'en bas';
      enfants.push(el('p', { text: `Centre du groupement : ${nombre(Math.abs(b.droite))} ${b.unite} ${h}, ${nombre(Math.abs(b.haut))} ${b.unite} ${v}.` }));
    } else {
      enfants.push(el('p', { class: 'avis', text: 'Centre de la cible non pointé : l\'écart au centre et la correction ne sont pas calculés.' }));
    }
    if (!b.echelleConnue) enfants.push(el('p', { class: 'avis', text: 'Échelle non étalonnée : les valeurs sont en pixels. Étalonne l\'échelle pour les obtenir en millimètres.' }));
    const correction = phraseCorrection(b.correction, serie.reglages && serie.reglages.distanceM);
    if (correction) enfants.push(el('p', { class: 'correction', text: correction }));
    if (b.tirs < 3) enfants.push(el('p', { class: 'avis', text: 'Moins de trois tirs : ces mesures ne disent presque rien du réglage ni du tireur.' }));
  } else {
    enfants.push(el('p', { class: 'avis', text: 'Aucun impact dans cette série.' }));
  }
  conteneur.replaceChildren(...enfants);
}

// Tracé des impacts autour du centre de la cible (ou du groupement si le centre n'est pas pointé).
function tracer(serie, b) {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  const T = 300;
  svg.setAttribute('viewBox', `0 0 ${T} ${T}`);
  svg.setAttribute('class', 'trace');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', `Tracé des ${b.tirs} impacts de la série`);
  const k = serie.mmParPixel > 0 ? serie.mmParPixel : 1;
  const o = serie.centreCible || b.centre;
  const pts = serie.impacts.map((m) => ({ x: (m.x - o.x) * k, y: (m.y - o.y) * k, manuel: m.manuel }));
  const g = { x: (b.centre.x - o.x) * k, y: (b.centre.y - o.y) * k };
  let etendue = 1;
  for (const p of pts) etendue = Math.max(etendue, Math.abs(p.x), Math.abs(p.y));
  // Pas des anneaux : 1, 2 ou 5 fois une puissance de dix, pour quatre anneaux au plus quelle que soit l'étendue.
  const brut = etendue * 1.25 / 4;
  const decade = 10 ** Math.floor(Math.log10(brut));
  const pas = [1, 2, 5, 10].map((v) => v * decade).find((v) => v >= brut);
  const demi = Math.ceil(etendue * 1.25 / pas) * pas;
  const e = (T / 2 - 14) / demi;
  const X = (v) => T / 2 + v * e, Y = (v) => T / 2 + v * e;
  const trait = (attrs) => { const n = document.createElementNS(NS, attrs.t); delete attrs.t; for (const [a, v] of Object.entries(attrs)) n.setAttribute(a, v); svg.append(n); return n; };
  for (let n = 1; n <= Math.round(demi / pas) && n <= 8; n++) {
    const r = n * pas;
    trait({ t: 'circle', cx: T / 2, cy: T / 2, r: r * e, fill: 'none', stroke: '#d5d9dd', 'stroke-width': 1.5 });
  }
  trait({ t: 'line', x1: 8, y1: T / 2, x2: T - 8, y2: T / 2, stroke: '#000', 'stroke-width': 1 });
  trait({ t: 'line', x1: T / 2, y1: 8, x2: T / 2, y2: T - 8, stroke: '#000', 'stroke-width': 1 });
  const legende = trait({ t: 'text', x: T - 10, y: T - 10, 'text-anchor': 'end', 'font-size': 12, fill: '#555b62' });
  legende.textContent = `anneaux tous les ${pas >= 1 ? pas : nombre(pas, Math.max(0, -Math.floor(Math.log10(pas))))} ${b.unite}`;
  // Chaque impact : un point à sa vraie place, et son numéro à côté. Sur un groupement serré, les numéros
  // s'écartent comme sur l'image, au lieu de s'empiler ; un trait relie ceux qui ont dû s'éloigner.
  const places = pts.map((p) => ({ x: X(p.x), y: Y(p.y) }));
  // Dégagement de 15 : pastille de 9 de rayon, point de 5, 1 de jour. Les numéros entourent le groupement sans le cacher.
  const numeros = placerEtiquettes(places, 15, 19, { x0: 11, y0: 11, x1: T - 11, y1: T - 11 }, 15);
  places.forEach((p, i) => {
    const q = numeros[i];
    if (Math.hypot(q.x - p.x, q.y - p.y) > 15.5) trait({ t: 'line', class: 'rappel', x1: p.x, y1: p.y, x2: q.x, y2: q.y, stroke: '#ff2e88', 'stroke-width': 1.5 });
  });
  places.forEach((p, i) => {
    trait({ t: 'circle', class: 'impact', cx: p.x, cy: p.y, r: 5, fill: '#ff2e88', stroke: '#000', 'stroke-width': 1.5, 'stroke-dasharray': pts[i].manuel ? '3 2' : '' });
  });
  numeros.forEach((q, i) => {
    trait({ t: 'circle', class: 'numero', cx: q.x, cy: q.y, r: 9, fill: '#ff2e88', stroke: '#fff', 'stroke-width': 1.5 });
    const n = trait({ t: 'text', x: q.x, y: q.y + 4, 'text-anchor': 'middle', 'font-size': 11, 'font-weight': 700, fill: '#000' });
    n.textContent = String(i + 1);
  });
  trait({ t: 'path', d: `M${X(g.x) - 9} ${Y(g.y)}H${X(g.x) + 9}M${X(g.x)} ${Y(g.y) - 9}V${Y(g.y) + 9}`, stroke: '#1f4fff', 'stroke-width': 3, fill: 'none' });
  return svg;
}

// --- Séries enregistrées ---------------------------------------------------------

function titreSerie(s) {
  const d = new Date(s.date);
  const quand = isNaN(d) ? '' : d.toLocaleString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  return quand || 'Série';
}

function ecrireSeries() {
  const series = stockage.lireSeries();
  $('series-vide').hidden = series.length > 0;
  const liste = $('series-liste');
  liste.hidden = !!etat.detailId;
  liste.replaceChildren(...series.map((s) => {
    const b = bilanDe(s);
    const r = s.reglages || {};
    const contexte = [r.arme, r.calibre, r.distanceM ? ecrireReglage(r.distanceM) + ' m' : null].filter(Boolean).join(', ');
    const mesure = b.tirs ? `${b.tirs} tir${b.tirs > 1 ? 's' : ''}, dispersion ${nombre(b.dispersionMax)} ${b.unite}` : 'aucun tir';
    const bouton = el('button', { type: 'button', 'data-serie': s.id }, el('strong', { text: titreSerie(s) }), el('span', { text: [contexte, mesure].filter(Boolean).join(' — ') }));
    bouton.addEventListener('click', () => { etat.detailId = s.id; ecrireSeries(); window.scrollTo(0, 0); mettreFocus($('detail-titre')); });
    return el('li', {}, bouton);
  }));
  const detail = $('serie-detail');
  const s = series.find((x) => x.id === etat.detailId);
  detail.hidden = !s;
  if (!s) { etat.detailId = null; liste.hidden = false; return; }
  $('series-vide').hidden = true;
  $('detail-titre').textContent = titreSerie(s);
  rendreBilan($('detail-corps'), s);
  $('detail-texte').value = texteSerie(s);
  $('detail-notes').hidden = !s.notes;
  $('detail-notes').textContent = s.notes ? `Notes : ${s.notes}` : '';
  desarmer($('detail-supprimer'));
}
$('detail-retour').addEventListener('click', () => { etat.detailId = null; ecrireSeries(); window.scrollTo(0, 0); mettreFocus($('series-titre')); });
$('detail-copier').addEventListener('click', () => copier($('detail-texte').value, $('detail-texte')));
$('detail-supprimer').addEventListener('click', (ev) => deuxTemps(ev.currentTarget, 'Confirmer la suppression définitive', () => {
  stockage.supprimerSerie(etat.detailId);
  etat.detailId = null;
  ecrireSeries();
  window.scrollTo(0, 0);
  mettreFocus($('series-titre'));
  dire('Série supprimée.');
}));

// --- Réglages ----------------------------------------------------------------

function ecrireReglages() {
  const r = etat.reglages;
  $('reg-arme').value = r.arme || '';
  const connu = [...$('reg-calibre').options].some((o) => o.value === r.calibre);
  $('reg-calibre').value = connu ? r.calibre : 'Autre';
  const champ = (v) => (v ? String(v).replace('.', ',') : '');
  $('reg-diametre').value = champ(r.diametreMm);
  $('reg-distance').value = champ(r.distanceM);
  $('reg-clic').value = champ(r.clicValeur);
  $('reg-unite').value = r.clicUnite || 'moa';
  ecrireClic();
}
function ecrireClic() {
  const r = etat.reglages;
  const mm = mmParClic(r.clicValeur, r.clicUnite, r.distanceM);
  $('reg-clic-mm').textContent = mm ? `Un clic déplace l'impact de ${nombre(mm, 2)} mm à ${ecrireReglage(r.distanceM)} m.` : 'Renseigne le clic et la distance pour obtenir la correction en clics.';
}
$('form-reglages').addEventListener('submit', (ev) => ev.preventDefault());
// Bornes des réglages chiffrés. Une valeur hors bornes est refusée et l'ancienne est rétablie.
const BORNES = {
  'reg-diametre': { cle: 'diametreMm', min: 1, max: 20, nom: 'Le diamètre du projectile', accord: '', unite: 'mm' },
  'reg-distance': { cle: 'distanceM', min: 1, max: 1000, nom: 'La distance de tir', accord: 'e', unite: 'm' },
  'reg-clic': { cle: 'clicValeur', min: 0.01, max: 10, nom: 'La valeur d\'un clic', accord: 'e', unite: '' },
};
$('form-reglages').addEventListener('change', (ev) => {
  const erreur = $('reg-erreur');
  erreur.hidden = true;
  for (const id of Object.keys(BORNES)) $(id).removeAttribute('aria-invalid');
  if (ev.target.id === 'reg-calibre') {
    const mm = $('reg-calibre').selectedOptions[0].dataset.mm;
    if (mm) $('reg-diametre').value = nombre(Number(mm), 1);
  }
  const suivant = { ...etat.reglages, arme: $('reg-arme').value.trim(), calibre: $('reg-calibre').value, clicUnite: $('reg-unite').value };
  let vide = null;
  for (const [id, b] of Object.entries(BORNES)) {
    const saisie = $(id).value.trim();
    if (saisie === '') { suivant[b.cle] = null; if (ev.target.id === id) vide = b; continue; }
    const v = lireNombre(saisie);
    if (!(v >= b.min && v <= b.max)) {
      // Valeur refusée : on le dit, on rétablit l'ancienne, on n'enregistre rien.
      erreur.textContent = `${b.nom} doit être un nombre entre ${nombre(b.min, b.min < 1 ? 2 : 0)} et ${b.max}${b.unite ? ' ' + b.unite : ''}. Valeur refusée : « ${saisie.slice(0, 20)} ».`;
      erreur.hidden = false;
      $(id).setAttribute('aria-invalid', 'true');
      $(id).value = etat.reglages[b.cle] ? String(etat.reglages[b.cle]).replace('.', ',') : '';
      return;
    }
    suivant[b.cle] = v;
  }
  etat.reglages = suivant;
  const ok = stockage.enregistrerReglages(etat.reglages);
  ecrireClic();
  if (vide) dire(`${vide.nom} n'est plus renseigné${vide.accord}${vide.cle === 'diametreMm' ? '' : ' : la correction en clics ne sera pas calculée'}.`);
  else dire(ok ? 'Réglages enregistrés.' : 'Réglages gardés jusqu\'à la fermeture seulement.');
});

// --- Diagnostic ----------------------------------------------------------------

function lignesDiagnostic() {
  const s = etat.source;
  const flux = s && s.flux ? infosFlux(s.flux) : {};
  let sw = false;
  try { sw = !!(navigator.serviceWorker && navigator.serviceWorker.controller); } catch { /* accès refusé dans certains cadres */ }
  return [
    ['Version', VERSION],
    ['Adresse sécurisée (https)', window.isSecureContext ? 'oui' : 'non'],
    ['Caméra accessible au navigateur', cameraPossible() ? 'oui' : 'non'],
    ['Source', s ? (s.type === 'demo' ? 'cible simulée' : 'caméra') : 'aucune'],
    ['Caméra', flux.nom || 'sans objet'],
    ['Image reçue', s ? `${s.largeur} × ${s.hauteur} px` : 'sans objet'],
    ['Cadence annoncée', flux.cadence ? `${Math.round(flux.cadence)} images par seconde` : 'sans objet'],
    ['Zone surveillée', etat.zone ? `${etat.zone.c} px de côté, analysée en ${Math.min(LARGEUR_TRAVAIL, etat.zone.c)} px` : 'sans objet'],
    ['Temps d\'analyse', etat.msParImage ? `${nombre(etat.msParImage, 0)} ms par image` : 'pas encore mesuré'],
    ['Échelle', etat.mmParPixel ? `1 px = ${nombre(etat.mmParPixel, 3)} mm` : 'non étalonnée'],
    ['Restes de bord écartés', etat.detecteur ? String(etat.detecteur.residusEcartes) : 'sans objet'],
    ['Dernière erreur de caméra', etat.erreurCamera || 'aucune'],
    ['Bruit mesuré', etat.signal ? `${nombre(etat.signal.bruit, 1)} (seuil ${nombre(etat.signal.seuil, 0)})` : 'sans objet'],
    ['Stockage durable', stockage.persistant ? (stockage.plein ? 'oui, mais plein' : 'oui') : 'non'],
    ['Utilisable hors ligne', sw ? 'oui' : 'pas encore (première visite ou navigateur sans prise en charge)'],
    ['Écran', `${window.innerWidth} × ${window.innerHeight} px, densité ${window.devicePixelRatio}`],
    ['Navigateur', navigator.userAgent],
  ];
}
function ecrireDiagnostic() {
  const lignes = lignesDiagnostic();
  $('diagnostic').replaceChildren(...lignes.flatMap(([t, v]) => [el('dt', { text: t }), el('dd', { text: v })]));
  $('diagnostic-texte').value = lignes.map(([t, v]) => `${t} : ${v}`).join('\n');
}
$('btn-diagnostic').addEventListener('click', () => { ecrireDiagnostic(); copier($('diagnostic-texte').value, $('diagnostic-texte')); });

// --- Affichage général -----------------------------------------------------------

const CONSIGNES = {
  echelle1: 'Touche le premier repère sur l\'image.',
  echelle2: 'Touche le second repère.',
  centre: 'Touche le centre de la cible.',
  ajout: 'Touche l\'endroit de l\'impact à ajouter.',
};

function ecrireEtat() {
  const s = etat.source;
  if (!s) return;
  const quoi = s.type === 'demo' ? 'Cible simulée' : 'Caméra';
  $('etat-source').textContent = `${quoi}, image de ${s.largeur} × ${s.hauteur} px.`;
  const signal = $('etat-signal');
  signal.classList.remove('attente');
  if (etat.phase === 'cadrage') signal.textContent = 'Cadre la cible, puis prends la référence avant le premier tir.';
  else if (etat.phase === 'reference') signal.textContent = `Référence en cours : ${etat.refCompte} image${etat.refCompte > 1 ? 's' : ''} sur ${IMAGES_REFERENCE}. Ne touche pas le téléphone.`;
  else if (etat.phase === 'serie') {
    if (etat.signal && etat.signal.etatImage === 'instable') {
      signal.textContent = 'Image instable : analyse en attente.';
      signal.classList.add('attente');
    } else {
      signal.textContent = `Image stable, analyse en ${nombre(etat.msParImage, 0)} ms.`;
    }
  }
}

function rafraichir() {
  const p = etat.phase;
  appli.dataset.phase = p;
  if (etat.mode && etat.onglet === 'tir') appli.dataset.mode = etat.mode; else delete appli.dataset.mode;
  const surTir = etat.onglet === 'tir';
  $('onglet-tir').hidden = !surTir || p === 'resultat';
  $('resultat').hidden = !surTir || p !== 'resultat';
  $('onglet-series').hidden = etat.onglet !== 'series';
  $('onglet-reglages').hidden = etat.onglet !== 'reglages';
  for (const b of document.querySelectorAll('.onglets button')) {
    if (b.dataset.onglet === etat.onglet) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
  }
  $('accueil').hidden = p !== 'accueil';
  $('panneau').hidden = p === 'accueil' || p === 'resultat';
  calque.hidden = p === 'accueil';
  if (p === 'accueil') { video.hidden = true; demo.hidden = true; }
  $('cadrage-outils').hidden = p !== 'cadrage';
  $('serie-entete').hidden = p !== 'serie';
  $('outils').hidden = !(p === 'cadrage' || p === 'serie');
  $('btn-ajouter').hidden = p !== 'serie';
  $('btn-annuler').hidden = p !== 'serie';
  for (const [id, mode] of [['btn-echelle', 'echelle'], ['btn-centre', 'centre'], ['btn-ajouter', 'ajout']]) {
    $(id).setAttribute('aria-pressed', etat.mode && etat.mode.startsWith(mode) ? 'true' : 'false');
  }
  const consigne = $('consigne');
  consigne.hidden = !etat.mode || !surTir;
  consigne.textContent = etat.mode ? CONSIGNES[etat.mode] : '';
  // Les deux repères se lisent sur leurs boutons ; le détail n'est donné qu'au cadrage, où la place ne manque pas.
  $('btn-echelle').textContent = etat.mmParPixel ? `Échelle : ${echelleEnClair(etat.mmParPixel)} mm par pixel` : 'Étalonner l\'échelle';
  $('btn-centre').textContent = etat.centreCible ? 'Centre pointé' : 'Pointer le centre';
  const reperes = [];
  reperes.push(etat.mmParPixel ? `Échelle : 1 pixel = ${echelleEnClair(etat.mmParPixel)} mm.` : 'Échelle non étalonnée : les mesures seront en pixels.');
  reperes.push(etat.centreCible ? 'Centre de la cible pointé.' : 'Centre de la cible non pointé.');
  if (etat.source && etat.source.type === 'demo') reperes.push('Sur la cible simulée, deux anneaux voisins sont espacés de 10 mm.');
  $('reperes').textContent = p === 'cadrage' ? reperes.join(' ') : '';
  $('reperes').hidden = p !== 'cadrage';
  if (p !== 'cadrage' && p !== 'serie') $('form-echelle').hidden = true;
  // Pendant la saisie de l'échelle, le bouton principal, collé en bas de l'écran, s'efface : il recouvrirait le champ sur un petit écran.
  $('btn-principal').hidden = !$('form-echelle').hidden;
  if (p !== 'serie') desarmer($('btn-arreter'));
  ecrireReprise();
  const principal = $('btn-principal');
  principal.disabled = p === 'reference';
  principal.textContent = p === 'serie' ? 'Terminer la série' : p === 'reference' ? 'Référence en cours…' : 'Prendre la référence';
  if (p === 'serie') ecrireSerie();
  if (etat.onglet === 'series') ecrireSeries();
  if (etat.onglet === 'reglages') { ecrireReglages(); ecrireDiagnostic(); }
  ecrireEtat();
  dessiner();
}

$('btn-camera').addEventListener('click', () => demarrerCamera());
$('btn-demo').addEventListener('click', demarrerDemo);
$('btn-arreter').addEventListener('click', (ev) => {
  // Arrêter en pleine série abandonne les tirs comptés : il faut confirmer.
  if (etat.phase === 'serie' && etat.impacts.length) {
    deuxTemps(ev.currentTarget, 'Abandonner la série ?', () => { stockage.effacerBrouillon(); arreterSource(true); });
    return;
  }
  arreterSource(true);
});
$('btn-principal').addEventListener('click', () => {
  if (etat.phase === 'cadrage') prendreReference();
  else if (etat.phase === 'serie') terminerSerie();
});
$('zoom').addEventListener('input', (ev) => { if (etat.source) reglerZoom(etat.source.flux, Number(ev.target.value)); });
$('camera-choix').addEventListener('change', (ev) => demarrerCamera(ev.target.value));
for (const b of document.querySelectorAll('.onglets button')) {
  b.addEventListener('click', () => { etat.onglet = b.dataset.onglet; etat.detailId = null; rafraichir(); window.scrollTo(0, 0); });
}
window.addEventListener('resize', dessiner);

// --- Hors ligne ----------------------------------------------------------------

try {
  if ('serviceWorker' in navigator && window.isSecureContext) {
    navigator.serviceWorker.register('sw.js').catch(() => { /* hors ligne indisponible : l'appli marche quand même en ligne */ });
  }
} catch { /* certains cadres interdisent jusqu'à la lecture de navigator.serviceWorker : l'appli marche en ligne */ }

// Accès pour les essais automatiques.
window.appliTir = { etat, version: VERSION, stockage };

// Page hébergée comme aperçu : une nouvelle version recharge la page. La série en cours est confiée à
// l'hébergeur, puis rendue ici comme une série à reprendre. Sans effet ailleurs.
try {
  const relais = window.claude && window.claude.hot;
  if (relais) {
    relais.snapshot(() => ({ brouillon: (etat.phase === 'serie' || etat.phase === 'resultat') && etat.impacts.length && !etat.enregistree ? serieCourante() : null }));
    const rendre = (donnees) => {
      if (donnees && donnees.brouillon && !stockage.lireBrouillon()) { stockage.enregistrerBrouillon(donnees.brouillon); rafraichir(); }
    };
    if (relais.ready) relais.ready(rendre); else rendre(relais.data);
  }
} catch { /* sans conséquence : la série reste gardée dans le stockage du navigateur */ }

// Page affichée à l'intérieur d'une autre (aperçu) : la caméra y est bloquée, autant le dire d'emblée.
let dansUnCadre = false;
try { dansUnCadre = window.self !== window.top; } catch { dansUnCadre = true; }
$('accueil-note').hidden = !dansUnCadre;

rafraichir();
if (options.get('demo') === '1') demarrerDemo();
