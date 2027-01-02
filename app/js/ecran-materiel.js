// Écran « Matériel » : les armes, les lots de munitions et le carnet de tir.
import * as base from './base.js';
import { echeances, REGLE } from './carnet.js';

let o = null;   // outils prêtés par l'appli : page, $, e, icone, etat, rendre, ouvrirFeuille, fermerFeuille, clics, calibres, armeEnClair, definirArme

export function brancherMateriel(outils) { o = outils; }

const jourLong = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' });
export const ecrireJour = (jour) => jourLong.format(new Date(`${jour}T12:00:00`)).replace(/^1 /, '1er ');
const pluriel = (n, mot) => `${Number(n).toLocaleString('fr-FR')} ${mot}${n > 1 ? 's' : ''}`;
const nomCalibre = (mm) => (o.calibres.find(([v]) => v === Number(mm)) || [0, `${String(mm).replace('.', ',')} mm`])[1];
export const stockBas = (lot) => lot.seuil_alerte != null && lot.seuil_alerte !== '' && Number(lot.stock) <= Number(lot.seuil_alerte);
const etiquetteStock = (lot) => (!(Number(lot.stock) > 0) ? '<span class="etiquette">Vide</span>' : stockBas(lot) ? '<span class="etiquette">Stock bas</span>' : '');

// --- Fiches : erreurs de saisie, échec d'enregistrement, suppression en deux temps -------------------------

// Un message d'erreur est relié à son champ, pour les lecteurs d'écran, et le curseur revient sur le champ.
export function erreurChamp(feuille, id, texte) {
  const champ = feuille.querySelector(`#${id}`), boite = champ.closest('.champ'), err = boite.querySelector('.erreur');
  err.id = `${id}-erreur`; err.textContent = texte; err.hidden = false;
  boite.dataset.erreur = '1'; champ.setAttribute('aria-invalid', 'true'); champ.setAttribute('aria-describedby', err.id); champ.focus();
}
// Avant chaque nouvel essai d'enregistrement : les messages des champs corrigés disparaissent.
export function effacerErreurs(feuille) {
  for (const boite of feuille.querySelectorAll('.champ[data-erreur]')) {
    delete boite.dataset.erreur;
    const err = boite.querySelector('.erreur'), champ = boite.querySelector('input, select');
    err.hidden = true; err.textContent = ''; champ.removeAttribute('aria-invalid'); champ.removeAttribute('aria-describedby');
  }
  const echec = feuille.querySelector('.echec'); if (echec) echec.hidden = true;
}
// L'écriture a échoué (téléphone plein, par exemple) : la fiche reste ouverte, avec ce qu'il faut faire.
function direEchec(feuille, err) {
  console.warn(err);
  const p = feuille.querySelector('.echec');
  p.textContent = 'L\'enregistrement n\'a pas marché. Ta saisie est toujours là : libère un peu de place sur le téléphone, puis réessaie.';
  p.hidden = false; p.focus();
}
export const BLOC_ECHEC = '<p class="message erreur echec" role="alert" tabindex="-1" hidden></p>';
export async function tenter(feuille, action) { try { await action(); } catch (err) { direEchec(feuille, err); } }

// Supprimer une fiche demande deux gestes : le premier change le bouton en demande de confirmation.
// Le second toucher ne compte que s'il vient après un tiers de seconde : un doigt qui rebondit ne confirme pas.
export const REBOND_MS = 350;
export function deuxTemps(bouton, texte) {
  if (bouton.dataset.sur) return performance.now() - Number(bouton.dataset.depuis) >= REBOND_MS;
  bouton.dataset.sur = '1'; bouton.dataset.depuis = String(performance.now()); bouton.textContent = texte;
  o.assourdir();
  return false;
}
export const confirmee = (feuille) => deuxTemps(feuille.querySelector('[data-action="supprimer"]'), 'Confirmer la suppression');

// Un formulaire déjà en cours d'envoi n'est pas renvoyé : un toucher double n'enregistre qu'une fois.
export async function envoyer(feuille, action) {
  if (feuille.dataset.envoi) return;
  feuille.dataset.envoi = '1';
  try { await tenter(feuille, action); } finally { delete feuille.dataset.envoi; }
}

// « 12 000 » comme « 12000 » : les espaces sont permises dans un nombre entier.
function lireEntier(texte, max) {
  const t = String(texte).replace(/[\s\u00a0\u202f]/g, '');
  return /^\d{1,6}$/.test(t) && Number(t) <= max ? Number(t) : NaN;
}
// « 25,5 » comme « 25.5 » ; rend NaN hors de 1 à 1000 mètres.
export function lireDistance(texte) {
  const t = String(texte).replace(/[\s\u00a0\u202f]/g, '');
  const v = /^\d{1,4}(?:[.,]\d{1,6})?$/.test(t) ? Math.round(Number(t.replace(',', '.')) * 100) / 100 : NaN;
  return v >= 1 && v <= 1000 ? v : NaN;
}

// --- Carnet : ce que l'écran dit ---------------------------------------------------------------------------

// Phrases du carnet : ce qui compte pour une première demande, et l'état de la pratique régulière.
export function phrasesCarnet(ech, aujourdHui) {
  const lignes = [], n = ech.comptees.length, s = (k) => (k > 1 ? 's' : '');
  if (ech.complet) lignes.push(`Les 3 séances contrôlées y sont (${ech.comptees.map(ecrireJour).join(', ')}). Elles restent dans les douze mois jusqu'au ${ecrireJour(ech.valableJusquAu)}.`);
  else if (!n) lignes.push('Aucune séance contrôlée ne compte sur les douze derniers mois. Il en faut 3, espacées d\'au moins deux mois.');
  else {
    lignes.push(`${n} séance${s(n)} contrôlée${n > 1 ? 's comptent' : ' compte'} sur 3.`);
    lignes.push(ech.prochaineDes <= aujourdHui ? 'Une nouvelle séance contrôlée compterait dès aujourd\'hui.' : `La prochaine comptera à partir du ${ecrireJour(ech.prochaineDes)}.`);
    // Une séance comptée aujourd'hui aura plus de douze mois avant que la troisième puisse compter : il en faudra plus.
    if (ech.seancesAFaire > ech.manquantes && ech.sortantes.length) {
      const [a, b] = ech.sortantes;
      lignes.push(`Attention : ${b ? `les séances du ${ecrireJour(a.date)} et du ${ecrireJour(b.date)} auront plus de douze mois` : `la séance du ${ecrireJour(a.date)} aura plus de douze mois le ${ecrireJour(a.horsLe)},`} avant que la troisième puisse compter. Il te faudra ${ech.seancesAFaire} séances de plus, et non ${ech.manquantes}.`);
    }
  }
  if (ech.nonComptees.length) lignes.push(`${pluriel(ech.nonComptees.length, 'séance')} contrôlée${ech.nonComptees.length > 1 ? 's ne comptent pas' : ' ne compte pas'} : moins de deux mois après la précédente.`);
  if (ech.dernierePratique) {
    const debut = `Dernière pratique : ${ecrireJour(ech.dernierePratique)}.`;
    if (ech.depasseSansPratique) lignes.push(`${debut} Cela fait plus de douze mois : parles-en à ton club avant toute demande.`);
    else lignes.push(ech.alerteSansPratique ? `${debut} Attention : sans pratique d'ici le ${ecrireJour(ech.limiteSansPratique)}, cela fera douze mois.` : debut);
  }
  return lignes;
}

// --- L'écran --------------------------------------------------------------------------------------------------

// Fin d'une action de feuille : la feuille se ferme et l'écran se redessine. Si l'écran a été quitté pendant
// l'enregistrement, la feuille n'est plus là : il n'y a rien à fermer ni à redessiner sur l'écran d'après.
const clore = (feuille) => { if (!feuille.isConnected) return; o.fermerFeuille(); o.rendre(); };

export async function ecranMateriel() {
  const { page, $, e, icone, etat } = o;
  const moi = o.tour();
  const [armes, lots, seances, series, matchs] = await Promise.all([base.listerFiches('armes'), base.listerFiches('munitions'), base.listerFiches('carnet_tirs'), base.listerSeries(), base.listerFiches('matchs')]);
  if (moi !== o.tour()) return;   // un autre écran a été demandé pendant la lecture
  const defaut = etat.arme && etat.arme.id, annonce = o.annonceDe('materiel');
  // Une série réelle ou un match au minuteur valent une pratique, le jour où ils ont été tirés.
  const pratiques = [...series.filter((s) => !s.simule).map((s) => base.dateLocale(new Date(s.debut_le))), ...matchs.map((m) => m.date_locale)];
  const aujourdHui = base.dateLocale(), ech = echeances(seances, aujourdHui, pratiques);
  const parDate = [...seances].sort((a, b) => (a.date_locale < b.date_locale ? 1 : -1));
  page('materiel', 'Matériel', `
    ${annonce ? `<p class="message" role="status">${e(annonce)}</p>` : ''}
    ${base.sansStockage() ? '<p class="message alerte" role="status" id="sans-stockage">Ici, rien n\'est gardé après la fermeture : armes, munitions et carnet seront perdus. Pour les garder, ouvre l\'appli dans Safari ou Chrome, hors navigation privée.</p>' : ''}
    <section class="bloc" aria-labelledby="titre-armes"><h2 id="titre-armes">Armes</h2>
      ${armes.length ? `<ul class="liste">${armes.map((a) => `<li><button class="ligne" data-arme="${e(a.id)}"><span class="texte"><span class="titre">${e(a.nom)}</span>
        <span class="muet">${e(o.armeEnClair(a))}</span>${a.id === defaut ? '<span class="etiquette neutre">Par défaut</span>' : ''}</span><span class="fin">${icone('chevron')}</span></button></li>`).join('')}</ul>`
    : '<p class="muet">Aucune arme. Ajoute la tienne pour avoir le réglage en clics et le score à ton calibre.</p>'}
      <button class="bouton secondaire" id="btn-arme-ajouter">Ajouter une arme</button></section>
    <section class="bloc" aria-labelledby="titre-munitions"><h2 id="titre-munitions">Munitions</h2>
      ${lots.length ? `<ul class="liste">${lots.map((l) => `<li><button class="ligne" data-lot="${e(l.id)}"><span class="texte"><span class="titre">${e(l.designation)}</span>
        <span class="muet">${e(nomCalibre(l.calibreMm))} · ${pluriel(Number(l.stock) || 0, 'cartouche')}</span>${etiquetteStock(l)}</span><span class="fin">${icone('chevron')}</span></button></li>`).join('')}</ul>`
    : '<p class="muet">Aucun lot. Ajoute tes munitions, puis choisis le lot dans la fiche de ton arme : le stock baissera à chaque vraie série gardée.</p>'}
      <button class="bouton secondaire" id="btn-lot-ajouter">Ajouter un lot</button></section>
    <section class="bloc" aria-labelledby="titre-carnet"><h2 id="titre-carnet">Carnet de tir</h2>
      <div class="message${ech.alerteSansPratique ? ' alerte' : ''}" id="carnet-resume">${phrasesCarnet(ech, aujourdHui).map((l) => `<p>${e(l)}</p>`).join('')}</div>
      <button class="bouton secondaire" id="btn-seance-ajouter">Ajouter une séance</button>
      ${parDate.length ? `<ul class="liste">${parDate.map((s) => `<li><button class="ligne" data-seance="${e(s.id)}"><span class="texte"><span class="titre">${e(ecrireJour(s.date_locale))}</span>
        <span class="muet">${e([s.lieu, s.notes].filter(Boolean).join(' · ') || 'Sans précision')}</span>${s.controlee ? '<span class="etiquette neutre">Contrôlée</span>' : ''}</span><span class="fin">${icone('chevron')}</span></button></li>`).join('')}</ul>` : ''}
      <p class="muet" id="carnet-note">Suivi personnel : depuis 2020, le carnet de tir n'est plus un document officiel. Ton club et la préfecture font foi.</p>
      <details class="replie" id="carnet-regle"><summary>D'où vient cette règle ?</summary>
        <p class="muet" id="carnet-source">Pour une première demande d'autorisation : 3 séances contrôlées en douze mois, espacées d'au moins deux mois. Pour un renouvellement : une pratique régulière, sans douze mois d'arrêt. Règle lue le ${e(ecrireJour(REGLE.lueLe))} dans : ${e(REGLE.sources)}.</p></details></section>`, '', 'materiel');
  $('#btn-arme-ajouter').onclick = () => feuilleFicheArme(null, lots, armes);
  $('#btn-lot-ajouter').onclick = () => feuilleLot(null);
  $('#btn-seance-ajouter').onclick = () => feuilleSeance(null);
  for (const b of document.querySelectorAll('[data-arme]')) b.onclick = () => feuilleFicheArme(armes.find((a) => a.id === b.dataset.arme), lots, armes);
  for (const b of document.querySelectorAll('[data-lot]')) b.onclick = () => feuilleLot(lots.find((l) => l.id === b.dataset.lot));
  for (const b of document.querySelectorAll('[data-seance]')) b.onclick = () => feuilleSeance(seances.find((s) => s.id === b.dataset.seance));
}

function feuilleFicheArme(arme, lots, armes) {
  const { e, etat } = o, a = arme || {}, clic = `${a.clicValeur || 0.25}|${a.clicUnite || 'moa'}`, estDefaut = !!arme && etat.arme && etat.arme.id === arme.id;
  const feuille = o.ouvrirFeuille(arme ? 'Modifier l\'arme' : 'Nouvelle arme', `<form novalidate class="bloc">${BLOC_ECHEC}
    <div class="champ"><label for="fiche-arme-nom">Nom de l'arme</label><input id="fiche-arme-nom" type="text" maxlength="40" autocomplete="off" value="${e(a.nom || '')}"><p class="erreur" hidden></p></div>
    <div class="champ"><label for="fiche-arme-clic">Un clic de ta visée vaut</label><select id="fiche-arme-clic">${o.clics.map(([v, n]) => `<option value="${v}"${v === clic ? ' selected' : ''}>${n}</option>`).join('')}</select></div>
    <div class="champ"><label for="fiche-arme-distance">Distance de tir habituelle, en mètres</label><input id="fiche-arme-distance" type="text" inputmode="decimal" autocomplete="off" maxlength="9" value="${e(String(a.distanceM || '').replace('.', ','))}"><p class="erreur" hidden></p></div>
    <div class="champ"><label for="fiche-arme-calibre">Calibre</label><select id="fiche-arme-calibre">${o.calibres.map(([v, n]) => `<option value="${v}"${Number(a.calibreMm || 5.6) === v ? ' selected' : ''}>${n}</option>`).join('')}</select></div>
    <div class="champ"><label for="fiche-arme-lot">Munitions utilisées</label><select id="fiche-arme-lot"><option value="">Aucun lot : le stock n'est pas suivi</option>${lots.map((l) => `<option value="${e(l.id)}"${a.munition_id === l.id ? ' selected' : ''}>${e(l.designation)} (${pluriel(Number(l.stock) || 0, 'cartouche')})</option>`).join('')}</select></div>
    <button class="bouton" type="submit" data-action="garder">Enregistrer</button>
    ${arme && !estDefaut ? '<button class="bouton secondaire" type="button" data-action="defaut">Enregistrer et prendre par défaut</button>' : ''}
    ${arme ? '<button class="bouton danger" type="button" data-action="supprimer">Supprimer cette arme</button>' : ''}
    <button class="bouton discret" type="button" data-action="fermer">Annuler</button></form>`, (action) => tenter(feuille, async () => {
    if (action === 'defaut') { await enregistrer(true); return; }
    if (action === 'supprimer') {
      if (!confirmee(feuille)) return;
      await base.supprimerFiche('armes', arme.id);
      if (estDefaut) await o.definirArme(null);
      o.annoncer(`Arme « ${arme.nom} » supprimée.${estDefaut && etat.arme ? ` « ${etat.arme.nom} » devient ton arme par défaut.` : ''} Les séries déjà tirées gardent leur réglage.`, 'materiel');
      clore(feuille); return;
    }
    o.fermerFeuille();
  }));
  // Lit la saisie, la vérifie, l'enregistre. `parDefaut` : l'arme devient aussi celle des prochaines séries.
  async function enregistrer(parDefaut) {
    effacerErreurs(feuille);
    const nom = feuille.querySelector('#fiche-arme-nom').value.trim(), distanceM = lireDistance(feuille.querySelector('#fiche-arme-distance').value);
    if (!nom) { erreurChamp(feuille, 'fiche-arme-nom', 'Donne un nom à cette arme, par exemple « Carabine du club ».'); return; }
    if (armes.some((f) => f.id !== a.id && f.nom.trim().toLowerCase() === nom.toLowerCase())) { erreurChamp(feuille, 'fiche-arme-nom', 'Tu as déjà une arme de ce nom. Choisis-en un autre.'); return; }
    if (!Number.isFinite(distanceM)) { erreurChamp(feuille, 'fiche-arme-distance', 'Indique une distance entre 1 et 1000 mètres.'); return; }
    const [valeur, unite] = feuille.querySelector('#fiche-arme-clic').value.split('|');
    const fiche = await base.ecrireFiche('armes', { ...a, nom, clicValeur: Number(valeur), clicUnite: unite, distanceM, calibreMm: Number(feuille.querySelector('#fiche-arme-calibre').value), munition_id: feuille.querySelector('#fiche-arme-lot').value || null });
    // La première arme, l'arme par défaut modifiée ou l'arme prise par défaut devient celle des prochaines séries.
    if (parDefaut || !etat.arme || !etat.arme.id || estDefaut) await o.definirArme(fiche);
    if (parDefaut) o.annoncer(`« ${fiche.nom} » est maintenant ton arme par défaut.`, 'materiel');
    clore(feuille);
  }
  feuille.querySelector('form').addEventListener('submit', (ev) => { ev.preventDefault(); envoyer(feuille, () => enregistrer(false)); });
}

function feuilleLot(lot) {
  const { e, etat } = o, l = lot || {};
  const feuille = o.ouvrirFeuille(lot ? 'Modifier le lot' : 'Nouveau lot de munitions', `<form novalidate class="bloc">${BLOC_ECHEC}
    <div class="champ"><label for="lot-nom">Nom du lot</label><input id="lot-nom" type="text" maxlength="40" autocomplete="off" value="${e(l.designation || '')}"><p class="erreur" hidden></p></div>
    <div class="champ"><label for="lot-calibre">Calibre</label><select id="lot-calibre">${o.calibres.map(([v, n]) => `<option value="${v}"${Number(l.calibreMm || 5.6) === v ? ' selected' : ''}>${n}</option>`).join('')}</select></div>
    <div class="champ"><label for="lot-stock">Cartouches en stock</label><input id="lot-stock" type="text" inputmode="numeric" autocomplete="off" maxlength="7" value="${e(l.stock ?? '')}"><p class="erreur" hidden></p></div>
    <div class="champ"><label for="lot-seuil">Me prévenir quand il en reste (facultatif)</label><input id="lot-seuil" type="text" inputmode="numeric" autocomplete="off" maxlength="7" value="${e(l.seuil_alerte ?? '')}"><p class="erreur" hidden></p></div>
    <button class="bouton" type="submit" data-action="garder">Enregistrer</button>
    ${lot ? '<button class="bouton danger" type="button" data-action="supprimer">Supprimer ce lot</button>' : ''}
    <button class="bouton discret" type="button" data-action="fermer">Annuler</button></form>`, (action) => tenter(feuille, async () => {
    if (action === 'supprimer') {
      if (!confirmee(feuille)) return;
      await base.supprimerFiche('munitions', lot.id);
      // Les armes qui utilisaient ce lot ne suivent plus de stock.
      const detachees = [];
      for (const a of await base.listerFiches('armes')) if (a.munition_id === lot.id) { const f = await base.ecrireFiche('armes', { ...a, munition_id: null }); detachees.push(f.nom); if (etat.arme && etat.arme.id === f.id) await o.definirArme(f); }
      o.annoncer(`Lot « ${lot.designation} » supprimé.${detachees.length ? ` ${detachees.map((n) => `« ${n} »`).join(', ')} ne sui${detachees.length > 1 ? 'vent' : 't'} plus de stock.` : ''}`, 'materiel');
      clore(feuille); return;
    }
    o.fermerFeuille();
  }));
  feuille.querySelector('form').addEventListener('submit', (ev) => {
    ev.preventDefault();
    envoyer(feuille, async () => {
      effacerErreurs(feuille);
      const designation = feuille.querySelector('#lot-nom').value.trim(), stock = lireEntier(feuille.querySelector('#lot-stock').value, 100000), brutSeuil = feuille.querySelector('#lot-seuil').value.trim();
      if (!designation) { erreurChamp(feuille, 'lot-nom', 'Donne un nom à ce lot, par exemple la marque et le type.'); return; }
      if (!Number.isFinite(stock)) { erreurChamp(feuille, 'lot-stock', 'Indique un nombre entier de cartouches, de 0 à 100 000.'); return; }
      const seuil = brutSeuil === '' ? null : lireEntier(brutSeuil, 100000);
      if (seuil !== null && !Number.isFinite(seuil)) { erreurChamp(feuille, 'lot-seuil', 'Indique un nombre entier, ou laisse vide.'); return; }
      await base.ecrireFiche('munitions', { ...l, designation, calibreMm: Number(feuille.querySelector('#lot-calibre').value), stock, seuil_alerte: seuil });
      clore(feuille);
    });
  });
}

function feuilleSeance(seance) {
  const { e, etat } = o, s = seance || {}, aujourdHui = base.dateLocale();
  const feuille = o.ouvrirFeuille(seance ? 'Modifier la séance' : 'Nouvelle séance', `<form novalidate class="bloc">${BLOC_ECHEC}
    <div class="champ"><label for="seance-date">Date</label><input id="seance-date" type="date" max="${aujourdHui}" value="${e(s.date_locale || aujourdHui)}"><p class="erreur" hidden></p></div>
    <div class="champ"><label for="seance-lieu">Lieu (facultatif)</label><input id="seance-lieu" type="text" maxlength="60" autocomplete="off" value="${e(s.lieu || '')}"></div>
    <label class="case" for="seance-controlee"><input id="seance-controlee" type="checkbox"${s.controlee ? ' checked' : ''}><span>Séance contrôlée par le club</span></label>
    <div class="champ"><label for="seance-notes">Note (facultatif)</label><input id="seance-notes" type="text" maxlength="120" autocomplete="off" value="${e(s.notes || '')}"></div>
    <button class="bouton" type="submit" data-action="garder">Enregistrer</button>
    ${seance ? '<button class="bouton danger" type="button" data-action="supprimer">Supprimer cette séance</button>' : ''}
    <button class="bouton discret" type="button" data-action="fermer">Annuler</button></form>`, (action) => tenter(feuille, async () => {
    if (action === 'supprimer') { if (!confirmee(feuille)) return; await base.supprimerFiche('carnet_tirs', seance.id); o.annoncer('Séance supprimée du carnet.', 'materiel'); clore(feuille); return; }
    o.fermerFeuille();
  }));
  feuille.querySelector('form').addEventListener('submit', (ev) => {
    ev.preventDefault();
    envoyer(feuille, async () => {
      effacerErreurs(feuille);
      const date = feuille.querySelector('#seance-date').value;
      if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || Number.isNaN(new Date(`${date}T12:00:00`).getTime())) { erreurChamp(feuille, 'seance-date', 'Indique la date de la séance.'); return; }
      if (date > aujourdHui) { erreurChamp(feuille, 'seance-date', 'Cette date est dans le futur. Indique une séance déjà faite.'); return; }
      await base.ecrireFiche('carnet_tirs', { ...s, date_locale: date, lieu: feuille.querySelector('#seance-lieu').value.trim() || null, controlee: feuille.querySelector('#seance-controlee').checked, notes: feuille.querySelector('#seance-notes').value.trim() || null });
      clore(feuille);
    });
  });
}
