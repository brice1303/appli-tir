// Écran « Analyser une photo » : choisir ou prendre la photo d'une cible tirée, vérifier les impacts proposés,
// en ajouter ou en retirer du doigt, puis garder la série avec sa photo redressée.
import { trouver } from './vision/cibleur.js';
import { redresser } from './vision/redresseur.js';
import { planche, proposer, accrocher, tachePorteImpact, reconnaitre } from './vision/photo.js';
import { versGris } from './vision/detecteur.js';

// Plus grand côté de l'image analysée. 1600 jusqu'à la 1.0 bêta 10 ; à 2600, une photo de téléphone garde assez de détail pour les
// petits trous (mesure du 1er janvier 2027 sur de vraies cibles, docs/essai-analyse-photos.md). Le banc d'essai prend la même valeur.
export const COTE_PHOTO = 2600;
const COTE_GARDEE = 900;      // côté de la photo redressée gardée avec la série
const REFUS = {
  illisible: 'Je n\'arrive pas à lire ce fichier. Choisis une photo.',
  coupee: 'Le rond noir n\'est pas en entier sur la photo. Reprends-la d\'un peu plus loin.',
  taille: 'Je ne vois pas le rond noir en entier. Reprends la photo avec toute la cible dans le cadre.',
  petite: 'La cible est trop petite sur la photo. Reprends-la de plus près.',
  'de-travers': 'La cible est prise trop de biais. Reprends la photo bien en face.',
  floue: 'La photo est floue. Reprends-la en tenant le téléphone immobile.',
};
const REFUS_DEFAUT = (nom) => `Je ne trouve pas le rond noir sur cette photo. Vérifie que la cible est bien « ${nom} », entière, bien éclairée et assez grande sur la photo.`;

let o = null;   // outils prêtés par l'appli : page, $, e, icone, etat, aller, remplacer, garderSerie, calibres, cibles, choisirCible, assourdir
let P = null;   // travail en cours sur une photo

export function brancherPhoto(outils) { o = outils; }
export function etatPhoto() {
  return P ? { analyse: P.infos ? { fondSombre: !!P.infos.fondSombre, noyaux: P.infos.noyaux || 0, lambeaux: P.infos.lambeaux || 0 } : null, malVue: !!P.malVue, trouVuMm: P.infos ? P.infos.trouVuMm || 0 : 0, image: { w: P.image.w, h: P.image.h }, quarts: P.quarts || 0, coups: P.coups, candidats: P.candidats.map((c) => ({ ...c })), proposes: P.proposes, impacts: P.impacts.map((m) => ({ xMm: m.xMm, yMm: m.yMm, doute: !!m.doute, origine: m.origine })), vue: { ...P.vue }, redresse: P.redresse, calibreMm: P.calibreMm, trouMm: P.trouMm, infos: P.infos, cible: P.modele.id, autre: P.autre ? P.autre.id : null, refusee: P.refusee ? P.refusee.id : null, venueDe: P.venueDe ? P.venueDe.id : null, reconnue: P.reconnue } : null;
}
export function quitterPhoto() { P = null; }

const pause = () => new Promise((ok) => requestAnimationFrame(() => setTimeout(ok, 0)));

async function decoder(fichier) {
  let source = null;
  if ('createImageBitmap' in window) { try { source = await createImageBitmap(fichier, { imageOrientation: 'from-image' }); } catch { source = null; } }
  if (!source) {
    const adresse = URL.createObjectURL(fichier);
    try { source = await new Promise((ok, ko) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ko(new Error('illisible')); im.src = adresse; }); } finally { setTimeout(() => URL.revokeObjectURL(adresse), 0); }
  }
  const w0 = source.naturalWidth || source.width, h0 = source.naturalHeight || source.height;
  if (!(w0 > 0 && h0 > 0)) throw new Error('illisible');
  const k = Math.min(1, COTE_PHOTO / Math.max(w0, h0)), w = Math.max(1, Math.round(w0 * k)), h = Math.max(1, Math.round(h0 * k));
  const toile = document.createElement('canvas'); toile.width = w; toile.height = h;
  const ctx = toile.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(source, 0, 0, w, h);
  if (source.close) source.close();
  return { rgba: ctx.getImageData(0, 0, w, h).data, w, h };
}

// Vue de près : le rond noir, là où sont presque tous les impacts, pour viser juste du doigt. Vue large : toute la cible.
function vueProche() { return { demi: Math.min(P.planche.demiMm, 1.15 * P.modele.visuel_mm / 2), large: false }; }
// Vue gardée avec la série : le rond noir et tous les impacts retenus, avec un peu de marge.
function vueGardee() {
  const loin = Math.max(P.modele.visuel_mm / 2, ...P.impacts.map((m) => Math.max(Math.abs(m.xMm), Math.abs(m.yMm)) + 12));
  return { demi: Math.min(P.planche.demiMm, loin * 1.1) };
}

export async function ecranPhoto() {
  const { page, $, e, icone, etat } = o;
  if (!etat.cible) { o.remplacer('#/cible'); return; }
  if (P && P.modele.id === etat.cible.id) { ecranSuite(); return; }
  P = null;
  page('tir', 'Photo', `
    ${o.sansStockage() ? '<p class="message alerte" role="status" id="sans-stockage">Ici, ta série ne sera pas gardée après la fermeture. Pour la garder, ouvre l\'appli dans Safari ou Chrome, hors navigation privée.</p>' : ''}
    <section class="bloc">
      <p>Prends en photo ta cible tirée, ou choisis une photo déjà prise. Je repère la cible et je te propose les impacts.</p>
      <ul class="conseils"><li>La cible en entier, bien de face.</li><li>Le haut de la cible en haut de la photo.</li><li>Posée sur un fond clair : je vois mieux les trous.</li><li>Sans ombre sur le rond noir : une ombre fine peut passer pour des trous.</li></ul>
      <button class="bouton" id="btn-photo-choisir">${icone('photo')}Choisir ou prendre une photo</button>
      <input type="file" id="photo-fichier" accept="image/*" class="hors-vue" tabindex="-1" aria-hidden="true">
      <p class="message" role="status" id="photo-etat" hidden></p>
    </section>
    <p class="muet">Cible attendue : ${e(etat.cible.nom)}. La photo reste sur ton téléphone.</p>
    <button class="bouton discret" id="btn-photo-retour">Retour</button>`, '', 'photo');
  const champ = $('#photo-fichier'), bouton = $('#btn-photo-choisir'), message = $('#photo-etat');
  const dire = (texte, erreur = false) => { message.hidden = false; message.textContent = texte; message.classList.toggle('erreur', erreur); };
  bouton.onclick = () => champ.click();
  $('#btn-photo-retour').onclick = () => o.aller('#/tir');
  champ.onchange = async () => {
    const fichier = champ.files && champ.files[0];
    champ.value = '';
    if (!fichier) return;
    bouton.setAttribute('aria-disabled', 'true');
    dire('J\'analyse la photo…');
    const moi = o.tour();
    await pause();
    try {
      await analyser(fichier, moi);
    } catch (err) {
      if (moi !== o.tour()) return;
      bouton.removeAttribute('aria-disabled');
      dire(REFUS[err.message] || REFUS_DEFAUT(etat.cible.nom), true);
      bouton.textContent = 'Choisir une autre photo';
      bouton.focus();
    }
  };
}

async function analyser(fichier, moi) {
  let image;
  try { image = await decoder(fichier); } catch { throw new Error('illisible'); }
  if (moi !== o.tour()) return;   // l'écran a été quitté pendant la lecture de la photo : rien ne se dessine par-dessus le suivant
  etudier(image, o.etat.cible);
  ecranSuite();
  o.assourdir();   // l'écran arrive sans changement d'adresse : un toucher fait pendant l'analyse ne tombe pas sur lui
}

// Après l'analyse : la correction des impacts, ou d'abord la question sur la cible si la photo ressemble à une autre.
function ecranSuite() { if (P.autre) ecranDoute(); else ecranCorrection(); }

// La photo ressemble à une autre cible que celle choisie. Rien n'est proposé avant la réponse : avec la mauvaise cible,
// l'échelle est fausse et les marques ne voudraient rien dire.
function ecranDoute() {
  const { page, $, e } = o;
  page('tir', 'Vérifie ta cible', `
    <section class="bloc">
      <p class="message alerte" role="status" id="photo-autre-cible">Cette photo ressemble à la cible « ${e(P.autre.nom)} ». Tu as choisi « ${e(P.modele.nom)} ». Avec la mauvaise cible, les impacts et les mesures sont faux.</p>
      <button class="bouton" id="btn-photo-autre-cible">Analyser avec « ${e(P.autre.nom)} »</button>
      <button class="bouton secondaire" id="btn-photo-garder-cible">Garder « ${e(P.modele.nom)} »</button>
      <button class="bouton discret" id="btn-photo-autre">Choisir une autre photo</button>
    </section>
    <p class="muet">Si tu changes, « ${e(P.autre.nom)} » devient ta cible. La photo reste sur ton téléphone.</p>`, '', 'photo');
  const bCible = $('#btn-photo-autre-cible'), bGarder = $('#btn-photo-garder-cible'), bAutre = $('#btn-photo-autre');
  // La cible proposée est acceptée : elle devient la cible du tireur, et la même photo est analysée de nouveau avec elle.
  // Pendant l'analyse, les trois boutons sont éteints : « Choisir une autre photo », touché à ce moment, laissait la cible
  // changée sans analyse ni annonce (second contrôle de la 1.0 bêta 7, S-1).
  bCible.onclick = async () => {
    for (const b of [bCible, bGarder, bAutre]) { b.setAttribute('aria-disabled', 'true'); b.onclick = null; }
    bCible.textContent = 'J\'analyse la photo…';
    const ici = o.repere(), image = P.image, autre = P.autre, avant = P.modele;
    await o.choisirCible(autre.id);
    await pause();
    if (!ici()) return;   // écran quitté pendant l'enregistrement : la cible est changée, la photo sera reprise à la prochaine visite
    try { etudier(image, autre, avant); } catch { P = null; o.rendre(); return; }
    ecranSuite();
    o.assourdir();   // la photo arrive à la place des boutons : un second toucher, ou un toucher fait pendant l'analyse, n'y ajoute pas d'impact
    const titre = $('h1'); if (titre) titre.focus({ preventScroll: true });
  };
  // Le tireur garde sa cible : la proposition faite avec elle est montrée telle quelle, avec le rappel de la question.
  bGarder.onclick = () => {
    P.refusee = P.autre; P.autre = null;
    ecranCorrection();
    o.assourdir();   // même raison : la photo arrive sous le doigt (contre-essai de la 1.0 bêta 7, B7-2)
    const titre = $('h1'); if (titre) titre.focus({ preventScroll: true });
  };
  bAutre.onclick = () => { P = null; o.rendre(); };
}

// Analyse une photo déjà lue, pour une cible donnée. Sert deux fois : à l'arrivée de la photo, et quand le tireur accepte
// la cible que l'appli lui propose à la place de la sienne (venueDe : la cible qu'il avait choisie).
// L'analyse voit-elle mal les trous de cette photo ? Oui quand ils sont petits et que rien de clair ne paraît derrière le carton.
// « Petits » : la taille indiquée par le tireur (son arme, ou le choix « Taille des trous ») est petite et ce que l'analyse voit ne
// la contredit pas ; ou bien la taille des trous VUS est petite. Sans taille indiquée ni taille vue, pas d'alerte : rien ne dit
// que les trous sont petits (contre-essai de la 1.0 bêta 11, B11-1). L'analyse ne donne pas toujours de taille vue : il lui faut
// assez de trous ronds mesurés, et sur une photo peu détaillée elle peut n'en donner aucune même pour huit trous séparés (S2-1).
// Essai du 1er janvier 2027 sur six photos de vraies cibles : sur la seule cible dans ce cas (trous de 5,8 à 6,1 mm vus, fond sombre),
// l'analyse trouve environ la moitié des trous ; sur les deux cibles à fond sombre aux trous de 7,7 et 8 mm, elle les trouve presque
// tous. Une seule cible « mal vue » a servi à placer la limite (6,9 mm) : elle reste à confirmer au stand.
// Limites connues (contre-essai, B11-2, S2-2, S2-3) : le bord déchiré d'un petit trou peut le faire voir plus gros que 6,9 mm ;
// l'alerte ne s'affiche alors pas si la taille n'est pas indiquée, ni si elle l'est et que la taille vue la dépasse de plus de
// 40 % (l'écran demande alors de vérifier la taille). À l'inverse, une petite taille indiquée à tort, sans taille vue pour la
// contredire, affiche l'alerte sur de gros trous. Sur des photos de synthèse de petits trous sombres, le testeur a vu l'alerte
// 11 fois sur 24 sans taille indiquée et 19 fois sur 24 avec la bonne taille : quand elle se tait, rien n'est prouvé.
// infos : ce que rend l'analyse ; calibreMm : taille indiquée par le tireur, 0 si inconnue.
export const PETIT_TROU_MM = 6.9;
export function malVue(infos, calibreMm = 0) {
  if (!infos || !infos.fondSombre) return false;
  const petit = (mm) => mm > 0 && mm <= PETIT_TROU_MM;
  return (petit(calibreMm) && !infos.tailleDouteuse) || petit(infos.trouVuMm || 0);
}

// La proposition d'impacts sur une photo mise à plat, et ce qu'elle vaut. Un seul chemin pour la première analyse et pour un
// changement de taille des trous.
function proposition(pl, modele, calibreMm) {
  const r = proposer(pl, modele, calibreMm ? { calibreMm } : {});
  return { impacts: r.impacts, candidats: r.candidats, infos: r.infos, aide: r.aide, malVue: malVue(r.infos, calibreMm) };
}

function etudier(image, modele, venueDe = null) {
  const { etat } = o;
  const gris = versGris(image.rgba);
  // Une photo peut être prise un peu de biais : le redressement s'en charge. Au-delà de 20° environ, le repérage la refuse (« de travers »).
  const cercle = trouver(gris, image.w, image.h, modele, { ovaliteMax: 1.3 });
  if (!cercle.trouve) throw new Error(cercle.raison || 'introuvable');
  const R = redresser(gris, image.w, image.h, cercle, modele);
  const calibreMm = etat.arme && etat.arme.calibreMm > 0 ? etat.arme.calibreMm : 0;
  const pl = planche(image.rgba, image.w, image.h, R.transformation, modele), A = { planche: pl, ...proposition(pl, modele, calibreMm) };
  // La cible choisie est-elle celle de la photo ? Une autre cible donne une autre échelle : tailles et positions seraient fausses,
  // ou rien ne serait vu (photo d'une C50 analysée comme « Pistolet vitesse 25 m », 30 décembre 2026). Si une cible du catalogue
  // colle nettement mieux aux anneaux lus, elle est PROPOSÉE en tête d'écran ; le tireur décide.
  const reconnue = reconnaitre(gris, image.w, image.h, cercle, o.cibles());
  const autre = reconnue.meilleur && reconnue.meilleur !== modele.id ? o.cibles().find((c) => c.id === reconnue.meilleur) || null : null;
  const toile = document.createElement('canvas'); toile.width = toile.height = A.planche.cote;
  toile.getContext('2d').putImageData(new ImageData(A.planche.rgba, A.planche.cote, A.planche.cote), 0, 0);
  P = {
    image, autre, venueDe, reconnue,
    modele, planche: A.planche, toile, aide: A.aide, infos: A.infos, redresse: R.redresse, calibreMm, trouMm: A.infos.trouHabituelMm || 5.6,
    impacts: A.impacts.map((m) => ({ xMm: m.x, yMm: m.y, doute: m.doute, origine: 'detecte' })), proposes: A.impacts.length, historique: [], debut: new Date().toISOString(),
    candidats: A.candidats.map((c) => ({ ...c })), coups: null, malVue: A.malVue,
  };
  P.vue = vueProche();
}

function resume() {
  const n = P.impacts.length, doutes = P.impacts.filter((m) => m.doute).length;
  if (!n) return P.proposes ? 'Plus aucun impact. Touche chaque trou sur la photo pour l\'ajouter.'
    : `Je n'ai vu aucun impact. Si ta cible n'est pas « ${P.modele.nom} », change de cible, puis reprends la photo. Sinon, touche chaque trou pour l'ajouter.`;
  const caches = P.impacts.filter((m) => Math.abs(m.xMm) > P.vue.demi || Math.abs(m.yMm) > P.vue.demi).length;
  return `${n} impact${n > 1 ? 's' : ''}. Touche un trou oublié pour l'ajouter, un rond pour le retirer.${doutes ? ` ${doutes > 1 ? `Les ${doutes} ronds en pointillés sont` : 'Le rond en pointillés est'} à vérifier.` : ''}${caches ? ` ${caches} hors de cette vue : touche « Voir toute la cible ».` : ''}${doutes && !P.calibreMm && !P.historique.length ? ' Indique la taille des trous, plus bas : je sépare mieux ceux qui se touchent.' : ''}`;
}

// Nombre de coups annoncé par le tireur, comparé aux impacts retenus.
function ecartCoups() {
  const n = P.impacts.length, c = P.coups;
  if (!(c > 0)) return { texte: '', manque: 0 };
  const s = (k) => (k > 1 ? 's' : '');
  if (c === n) return { texte: `Le compte y est : ${c} coup${s(c)}, ${n} impact${s(n)}.`, manque: 0 };
  if (c < n) return { texte: `Tu annonces ${c} coup${s(c)}, je compte ${n} impacts : ${n - c} de trop. Retire les ronds qui ne sont pas des trous.`, manque: 0 };
  const manque = c - n, debut = `Tu annonces ${c} coup${s(c)}, je compte ${n} impact${s(n)} : il en manque ${manque}.`;
  const [premier, second] = candidatsUtiles();
  // Plus rien à désigner : la balle qui manque peut être dans un groupement déjà marqué (plusieurs balles au même endroit ne se
  // comptent pas à coup sûr) aussi bien que hors du carton. Le message ne doit pas envoyer chercher dehors seulement (contre-essai de la 1.0 bêta 8, B8-1).
  if (!premier) return { texte: `${debut} Aucun trou ne me paraît assez grand pour une balle de plus : touche l'endroit du trou oublié. Plusieurs balles ont pu passer dans le même trou, ou l'une est hors du carton.`, manque };
  // Le trou désigné n'est affirmé que s'il dépasse nettement les autres ET s'il est allongé (ou si c'est un amas avec la place
  // d'un trou de plus) : deux balles presque confondues agrandissent à peine le trou, et un trou rond plus grand que les
  // autres est le plus souvent un carton déchiré.
  const net = premier.exces >= 0.2 && (!second || premier.exces >= 1.5 * second.exces);
  const sur = net && (premier.x2 != null ? premier.allonge >= 0.15 : premier.exces >= 0.5);
  const x = premier.cx ?? premier.x, y = premier.cy ?? premier.y, visible = Math.abs(x) <= P.vue.demi && Math.abs(y) <= P.vue.demi;
  const ou = visible ? 'Le trou entouré en vert' : 'Un trou hors de cette vue (touche « Voir toute la cible » pour le voir entouré en vert)';
  return { texte: `${debut} ${ou} est ${sur ? 'plus grand que les autres : deux balles y sont peut-être passées.' : 'un peu plus grand que les autres, sans certitude : regarde-le avant d\'y ajouter une balle.'}`, manque };
}

// Un trou ne peut être désigné comme doublé que si sa tache porte encore un impact : si le tireur a retiré le rond, c'est un trou oublié.
// On suit la tache elle-même, dans le masque de l'analyse : un trou voisin qui ne la touche pas ne compte pas.
// Sans masque, on cherche dans l'étendue de la tache (centre bx, by et portée, mesurés par l'analyse).
function candidatsUtiles() {
  const marge = 0.25 * P.trouMm, impacts = P.impacts.map((m) => ({ x: m.xMm, y: m.yMm }));
  return P.candidats.filter((c) => {
    const exact = tachePorteImpact(P.aide, c, impacts);
    if (exact !== null) return exact;
    const x = c.bx ?? c.cx ?? c.x, y = c.by ?? c.cy ?? c.y, portee = (c.portee ?? 0.55 * P.trouMm) + marge;
    return P.impacts.some((m) => Math.hypot(m.xMm - x, m.yMm - y) <= portee);
  });
}

// Pose le doublé le plus probable : l'impact déjà placé au milieu du trou glisse vers un bout, le nouveau prend l'autre.
function ajouterDouble() {
  const c = candidatsUtiles()[0];
  if (!c) return;
  P.candidats.splice(P.candidats.indexOf(c), 1);
  let i = -1, avant = null;
  if (c.x2 != null) {
    let dmin = 0.35 * P.trouMm;
    P.impacts.forEach((m, k) => { const d = Math.hypot(m.xMm - c.cx, m.yMm - c.cy); if (m.origine === 'detecte' && d < dmin) { dmin = d; i = k; } });
    if (i >= 0) { const m = P.impacts[i]; avant = { xMm: m.xMm, yMm: m.yMm, doute: m.doute }; m.xMm = c.x2; m.yMm = c.y2; m.doute = true; }
  }
  P.impacts.push({ xMm: c.x, yMm: c.y, doute: true, origine: 'double' });
  P.historique.push({ geste: 'double', c, i, avant });
}

function dessinerCorrection() {
  const { $ } = o, toile = $('#photo-toile'), marques = $('#photo-marques');
  if (!toile) return;
  const pl = P.planche, v = P.vue, c = pl.cote / 2, demiPx = v.demi / pl.q, ctx = toile.getContext('2d');
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(P.toile, c - demiPx, c - demiPx, 2 * demiPx, 2 * demiPx, 0, 0, toile.width, toile.height);
  const taille = Math.max(3.2, 100 * P.trouMm / (2 * v.demi));
  marques.innerHTML = P.impacts.map((m, i) => (Math.abs(m.xMm) > v.demi || Math.abs(m.yMm) > v.demi) ? '' :
    `<button class="marque${m.doute ? ' doute' : ''}${m.origine === 'manuel' ? ' main' : ''}${m.origine === 'double' ? ' double' : ''}" data-impact="${i}" style="left:${(50 + 50 * m.xMm / v.demi).toFixed(2)}%;top:${(50 + 50 * m.yMm / v.demi).toFixed(2)}%;width:${taille.toFixed(2)}%" aria-label="Impact ${i + 1}${m.origine === 'double' ? ', doublé ajouté' : m.doute ? ', à vérifier' : ''}. Entrée pour le retirer."></button>`).join('');
  $('#photo-resume').textContent = resume();
  $('#photo-mal-vue').hidden = !P.malVue;
  const ecart = ecartCoups(), boite = $('#photo-ecart'), double = $('#btn-photo-double');
  // Le trou désigné comme doublé probable est entouré sur la photo, avant que le tireur décide.
  const cand = ecart.manque > 0 ? candidatsUtiles()[0] || null : null, cx = cand ? (cand.cx ?? cand.x) : 0, cy = cand ? (cand.cy ?? cand.y) : 0;
  if (cand && Math.abs(cx) <= v.demi && Math.abs(cy) <= v.demi) marques.insertAdjacentHTML('beforeend', `<span class="repere" id="photo-repere" style="left:${(50 + 50 * cx / v.demi).toFixed(2)}%;top:${(50 + 50 * cy / v.demi).toFixed(2)}%;width:${(2.4 * taille).toFixed(2)}%"></span>`);
  boite.hidden = !ecart.texte; boite.textContent = ecart.texte;
  boite.classList.toggle('alerte', !!ecart.texte && P.coups !== P.impacts.length);
  double.hidden = !(ecart.manque > 0 && candidatsUtiles().length);
  // La taille indiquée ne colle pas aux trous mesurés : le compte des trous qui se touchent en dépend, on le dit.
  const alerteTaille = $('#photo-taille'), choix = (o.calibres.find(([val]) => val === Number(P.calibreMm)) || [0, `${String(P.calibreMm).replace('.', ',')} mm`])[1];
  alerteTaille.hidden = !(P.infos && P.infos.tailleDouteuse);
  if (!alerteTaille.hidden) alerteTaille.textContent = `Les trous de cette photo font environ ${Math.round(P.infos.trouVuMm)} mm : cela ne colle pas à la taille choisie, « ${choix} ». Vérifie la taille des trous, juste en dessous : le compte en dépend.`;
  const n = P.impacts.length, valider = $('#btn-photo-valider');
  valider.textContent = n ? `Valider ${n} impact${n > 1 ? 's' : ''}` : 'Valider';
  if (n) valider.removeAttribute('aria-disabled'); else valider.setAttribute('aria-disabled', 'true');
  const annuler = $('#btn-photo-annuler');
  if (P.historique.length) annuler.removeAttribute('aria-disabled'); else annuler.setAttribute('aria-disabled', 'true');
  // « Voir toute la cible » n'a de sens que si la vue de près montre moins que toute la cible : sur une cible dont le rond noir
  // va jusqu'au bord, les deux vues sont les mêmes et le bouton ne changeait rien (30 décembre 2026).
  const bVue = $('#btn-photo-vue');
  bVue.hidden = !v.large && vueProche().demi >= P.planche.demiMm;
  bVue.textContent = v.large ? 'Voir de près' : 'Voir toute la cible';
}

// Tourne la photo mise à plat d'un quart de tour, avec ses impacts : pour une cible photographiée de travers.
// sens 1 : vers la droite ; sens -1 : vers la gauche (c'est ainsi que « Annuler » défait un quart de tour).
function tournerQuart(sens = 1) {
  const pl = P.planche, n = pl.cote, rgba = new Uint8ClampedArray(pl.rgba.length), dehors = new Uint8Array(n * n), masque = P.aide ? new Uint8Array(n * n) : null;
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    // vers la droite, le point (x, y) de la nouvelle image vient de (y, n - 1 - x) ; vers la gauche, de (n - 1 - y, x)
    const de = sens > 0 ? (n - 1 - x) * n + y : x * n + (n - 1 - y), vers = y * n + x;
    rgba[vers * 4] = pl.rgba[de * 4]; rgba[vers * 4 + 1] = pl.rgba[de * 4 + 1]; rgba[vers * 4 + 2] = pl.rgba[de * 4 + 2]; rgba[vers * 4 + 3] = 255;
    dehors[vers] = pl.dehors[de];
    if (masque) masque[vers] = P.aide.masque[de];
  }
  P.planche = { ...pl, rgba, dehors };
  if (masque) P.aide = { ...P.aide, masque };
  P.toile.getContext('2d').putImageData(new ImageData(rgba, n, n), 0, 0);
  const point = (o2, cx, cy) => { if (o2 && o2[cx] != null) { const x = o2[cx]; o2[cx] = -sens * o2[cy]; o2[cy] = sens * x; } };
  const candidat = (c) => { point(c, 'x', 'y'); point(c, 'x2', 'y2'); point(c, 'cx', 'cy'); point(c, 'bx', 'by'); };
  P.impacts.forEach((m) => point(m, 'xMm', 'yMm'));
  P.candidats.forEach(candidat);
  P.historique.forEach((h) => { point(h.m, 'xMm', 'yMm'); point(h.avant, 'xMm', 'yMm'); if (h.c) candidat(h.c); });
  P.quarts = ((P.quarts || 0) + (sens > 0 ? 1 : 3)) % 4;
}

function retirer(i) { const [m] = P.impacts.splice(i, 1); P.historique.push({ geste: 'retrait', i, m }); dessinerCorrection(); }

function ecranCorrection() {
  const { page, $, e } = o, connu = P.calibreMm > 0;
  page('tir', 'Vérifie les impacts', `
    ${P.refusee ? `<div class="message alerte" role="status" id="photo-cible-gardee"><p>Tu as gardé « ${e(P.modele.nom)} ». La photo ressemble à « ${e(P.refusee.nom)} » : si les ronds ne tombent pas sur les trous, change de cible.</p><div class="pile"><button class="bouton compact secondaire" id="btn-photo-revoir-cible">Changer de cible</button></div></div>` : ''}
    ${P.venueDe ? `<p class="message" role="status" id="photo-cible-changee">Photo analysée avec « ${e(P.modele.nom)} ». C'est maintenant ta cible.</p>` : ''}
    <p class="message" role="status" id="photo-resume"></p>
    <p class="message alerte" role="status" id="photo-mal-vue" hidden>Petits trous et rien de clair derrière : je les vois mal, il peut en manquer beaucoup. La prochaine fois, glisse une feuille claire et unie derrière la cible.</p>
    <div class="photo-vue" id="photo-vue"><canvas id="photo-toile" width="800" height="800" role="img" aria-label="Photo de la cible, mise à plat. Touche un trou pour ajouter un impact."></canvas><div id="photo-marques"></div></div>
    <div class="photo-outils">
      <button class="bouton compact secondaire" id="btn-photo-vue">Voir toute la cible</button>
      <button class="bouton compact secondaire" id="btn-photo-tourner" aria-label="Tourner la photo d'un quart de tour">Tourner</button>
      <button class="bouton compact discret" id="btn-photo-annuler" aria-label="Annuler le dernier geste" aria-disabled="true">Annuler</button>
    </div>
    <div class="champ"><label for="photo-coups">Coups tirés sur cette cible (facultatif)</label><div class="pas"><button class="bouton secondaire compact" type="button" id="btn-coups-moins" aria-label="Un coup de moins">−</button><input id="photo-coups" type="text" inputmode="numeric" autocomplete="off" maxlength="4" value="${P.coups > 0 ? P.coups : ''}" aria-describedby="photo-coups-aide photo-coups-erreur"><button class="bouton secondaire compact" type="button" id="btn-coups-plus" aria-label="Un coup de plus">+</button></div>
      <p class="muet" id="photo-coups-aide">Si tu l'indiques, je te dis s'il manque un impact ou s'il y en a de trop.</p>
      <p class="erreur" id="photo-coups-erreur" hidden>Indique un nombre de coups, de 1 à 999, en chiffres.</p></div>
    <p class="message" role="status" id="photo-ecart" hidden></p>
    <button class="bouton secondaire" id="btn-photo-double" hidden>Ajouter le doublé le plus probable</button>
    <p class="message alerte" role="status" id="photo-taille" hidden></p>
    <div class="champ"><label for="photo-calibre">Taille des trous</label><select id="photo-calibre">
      <option value="0"${connu ? '' : ' selected'}>Je ne sais pas : estime-la</option>${o.calibres.map(([val, nom]) => `<option value="${val}"${connu && Number(P.calibreMm) === val ? ' selected' : ''}>${e(nom)}</option>`).join('')}</select>
      <p class="muet">Changer la taille refait la proposition et efface tes retouches.</p>
      ${o.etat.arme && o.etat.arme.nom ? `<p class="muet" id="photo-arme">${connu ? 'Taille reprise de ton arme' : 'Série comptée pour ton arme'} « ${e(o.etat.arme.nom)} ». Une autre arme ? Tu la choisiras sur le résultat.</p>` : ''}</div>
    <section class="bloc">
      <button class="bouton" id="btn-photo-valider">Valider</button>
      <button class="bouton discret" id="btn-photo-autre">Choisir une autre photo</button>
    </section>
    <p class="muet" id="photo-cible">Cible : ${e(P.modele.nom)}. Le haut de l'image est pris pour le haut de la cible : si elle est de travers, tourne-la.</p>
    ${P.proposes > 60 ? '<p class="message alerte" role="status" id="photo-trop">Beaucoup de marques. Vérifie que la cible choisie est la bonne et que la taille des trous est juste.</p>' : ''}
    <p class="muet">${P.redresse ? 'Photo redressée d\'après les anneaux de la cible.' : `Je n'ai pas lu les anneaux assez nettement pour redresser la photo : les positions loin du centre sont moins sûres. Si la photo est nette, vérifie que la cible choisie est la bonne (« ${e(P.modele.nom)} »).`} Je propose, tu décides : un trou de la même teinte que le noir m'échappe, et des trous qui se touchent sont durs à séparer. Pour viser juste, agrandis l'image en écartant deux doigts.</p>`, '', 'photo');
  dessinerCorrection();
  const zone = $('#photo-vue');
  let dernier = { t: -1e9, x: 0, y: 0 };
  zone.addEventListener('click', (ev) => {
    if (ev.target.closest('.marque')) return;      // clavier : la marque retire elle-même
    // Un doigt qui rebondit : second toucher au même endroit de l'écran, dans l'instant. La photo a pu glisser dessous : il ne compte pas.
    const t = performance.now(), rebond = t - dernier.t < o.rebondMs && Math.hypot(ev.clientX - dernier.x, ev.clientY - dernier.y) < 12;
    if (rebond) return;   // un toucher ignoré ne relance pas le tiers de seconde : le suivant, posé, sera pris
    dernier = { t, x: ev.clientX, y: ev.clientY };
    const r = zone.getBoundingClientRect(), v = P.vue;
    const X = ((ev.clientX - r.left) / r.width - 0.5) * 2 * v.demi, Y = ((ev.clientY - r.top) / r.height - 0.5) * 2 * v.demi;
    // Un toucher sur un rond le retire ; ailleurs, il ajoute un impact, ramené sur le trou le plus proche si j'en vois un.
    const portee = Math.max(0.5 * P.trouMm, 9 * 2 * v.demi / r.width);
    let proche = -1, dmin = portee;
    P.impacts.forEach((m, i) => { const d = Math.hypot(m.xMm - X, m.yMm - Y); if (d < dmin) { dmin = d; proche = i; } });
    if (proche >= 0) { retirer(proche); return; }
    const a = accrocher(P.aide, X, Y), q = a && !P.impacts.some((m) => Math.hypot(m.xMm - a.x, m.yMm - a.y) < 0.5 * P.trouMm) ? a : { x: X, y: Y };
    P.impacts.push({ xMm: q.x, yMm: q.y, doute: false, origine: 'manuel' });
    P.historique.push({ geste: 'ajout' });
    dessinerCorrection();
  });
  // Au clavier : chaque rond est un bouton, Entrée le retire. Au doigt, c'est la photo qui reçoit le toucher.
  $('#photo-marques').addEventListener('click', (ev) => { const b = ev.target.closest('.marque'); if (b) { retirer(Number(b.dataset.impact)); $('#btn-photo-annuler').focus(); } });
  $('#btn-photo-vue').onclick = () => { P.vue = P.vue.large ? vueProche() : { demi: P.planche.demiMm, large: true }; dessinerCorrection(); };
  $('#btn-photo-tourner').onclick = () => { tournerQuart(1); P.historique.push({ geste: 'quart' }); dessinerCorrection(); };
  $('#photo-coups').oninput = (ev) => {
    const brut = ev.target.value.trim(), bon = /^\d{1,3}$/.test(brut) && Number(brut) > 0, err = $('#photo-coups-erreur');
    P.coups = bon ? Number(brut) : null;
    err.hidden = bon || brut === '';
    if (err.hidden) ev.target.removeAttribute('aria-invalid'); else ev.target.setAttribute('aria-invalid', 'true');
    dessinerCorrection();
  };
  // Boutons « moins » et « plus » : d'une main, sans clavier. Champ vide : on part du nombre d'impacts comptés.
  const pas = (d) => () => {
    const champ = $('#photo-coups'), brut = champ.value.trim(), depart = /^\d{1,3}$/.test(brut) ? Number(brut) : P.impacts.length;
    champ.value = String(Math.max(1, Math.min(999, depart + d)));
    champ.dispatchEvent(new Event('input', { bubbles: true }));
  };
  $('#btn-coups-moins').onclick = pas(-1);
  $('#btn-coups-plus').onclick = pas(1);
  $('#btn-photo-double').onclick = () => { ajouterDouble(); dessinerCorrection(); };
  $('#btn-photo-annuler').onclick = () => {
    const h = P.historique.pop();
    if (!h) return;
    if (h.geste === 'ajout') P.impacts.pop();
    else if (h.geste === 'quart') tournerQuart(-1);
    else if (h.geste === 'double') { P.impacts.pop(); if (h.i >= 0) Object.assign(P.impacts[h.i], h.avant); P.candidats.push(h.c); P.candidats.sort((a, b) => (a.rang ?? 0) - (b.rang ?? 0)); }
    else P.impacts.splice(h.i, 0, h.m);
    dessinerCorrection();
  };
  $('#photo-calibre').onchange = (ev) => {
    P.calibreMm = Number(ev.target.value) || 0;
    const r = proposition(P.planche, P.modele, P.calibreMm);
    P.malVue = r.malVue;
    P.aide = r.aide; P.infos = r.infos; P.trouMm = r.infos.trouHabituelMm || 5.6; P.proposes = r.impacts.length; P.historique = []; P.candidats = r.candidats.map((c) => ({ ...c }));
    P.impacts = r.impacts.map((m) => ({ xMm: m.x, yMm: m.y, doute: m.doute, origine: 'detecte' }));
    if (!P.vue.large) P.vue = vueProche();
    dessinerCorrection();
  };
  $('#btn-photo-autre').onclick = () => { P = null; o.rendre(); };
  // Changement d'avis après « Garder » : la question revient, avec ses deux réponses.
  if ($('#btn-photo-revoir-cible')) $('#btn-photo-revoir-cible').onclick = () => { P.autre = P.refusee; P.refusee = null; ecranDoute(); o.assourdir(); const titre = $('h1'); if (titre) titre.focus({ preventScroll: true }); };
  const valider = async () => {
    if (!P || !P.impacts.length) return;
    const bouton = $('#btn-photo-valider'); bouton.setAttribute('aria-disabled', 'true'); bouton.onclick = null;
    const ici = o.repere();
    // Photo gardée : la vue de près, redressée, sans les marques.
    const v = vueGardee(), pl = P.planche, c = pl.cote / 2, demiPx = v.demi / pl.q, cote = Math.min(COTE_GARDEE, Math.round(2 * demiPx));
    const toile = document.createElement('canvas'); toile.width = toile.height = cote;
    toile.getContext('2d').drawImage(P.toile, c - demiPx, c - demiPx, 2 * demiPx, 2 * demiPx, 0, 0, cote, cote);
    const photo = await new Promise((ok) => toile.toBlob((b) => ok(b), 'image/jpeg', 0.82));
    const impacts = P.impacts.map((m) => ({ xMm: m.xMm, yMm: m.yMm, t: null, origine: m.origine }));
    const calibreChoisi = P.calibreMm, modele = P.modele, debut = P.debut, redresse = P.redresse, coups = P.coups;
    let id;
    try {
      id = await o.garderSerie(impacts, modele, { mode: 'photo', photo, photo_demi_mm: v.demi, debut_le: debut, reperage: redresse ? 'auto' : 'auto-sans-redressement', calibre_photo_mm: calibreChoisi || null, coups });
    } catch (err) {
      // Le téléphone refuse de garder la série (plus de place, le plus souvent). Avant la 1.0 bêta 10, rien ne le disait :
      // « Valider » restait éteint, sans suite (vu par le contre-essai indépendant de cette version, puis reproduit).
      // Écran déjà quitté : le prochain écran dessiné le dit, quel qu'il soit (B10-8). La photo et ses impacts attendent ici.
      if (!ici()) { o.annoncer('La série d\'après photo n\'a pas pu être gardée. Libère un peu de place sur le téléphone, puis rouvre « Analyser une photo » pour la valider.'); return; }
      bouton.removeAttribute('aria-disabled'); bouton.onclick = valider;
      bouton.focus({ preventScroll: true });   // la feuille lui rendra le curseur en se fermant
      o.ouvrirFeuille('La série n\'a pas pu être gardée', `<p>${o.e(o.raisonRefus(err))}</p><p>Ta photo et tes impacts sont toujours là. Libère un peu de place sur le téléphone, puis touche de nouveau « Valider ».</p><button class="bouton" data-action="fermer">Compris</button>`, () => o.fermerFeuille());
      return;
    }
    P = null;
    if (ici()) o.remplacer(`#/serie/${encodeURIComponent(id)}`);   // écran quitté pendant l'enregistrement : la série est gardée, on n'y ramène pas
  };
  $('#btn-photo-valider').onclick = valider;
}
