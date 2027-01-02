// Écran « Progression » : l'évolution dans le temps (deux courbes, la tendance en mots, les records) et l'historique par séance.
// Le calcul est dans progression.js (JavaScript pur, testé à part) ; ici, seulement le dessin et les gestes.
//
// Choix de dessin : une courbe par mesure, jamais deux échelles sur un même tracé. Les traits sont en SVG étiré à la largeur de
// l'écran ; les points, les nombres et les dates sont du texte ordinaire posé par-dessus, pour suivre la taille de texte du
// téléphone. Tout ce qu'un point dit quand on le touche est aussi écrit plus bas, dans la liste des séances.
import * as G from './progression.js';
import { ecrireMm } from './vision/bilan.js';

let o = null;   // outils prêtés par l'appli : page, $, e, icone, etat, aller, tour, listerSeries, listerImpacts, cibleDe, ligneSerie, annonceDe, sansStockage
const F = { periode: 'tout', cible: null, arme: null, jour: null, vu: '' };   // filtres et séance choisie, gardés tant que l'appli reste ouverte
let E = null;   // ce que l'écran montre, pour les essais

export function brancherProgression(outils) { o = outils; }
export const etatProgression = () => E;

const dateDe = (jour) => { const [a, m, j] = jour.split('-').map(Number); return new Date(a, m - 1, j, 12); };
// Les dates s'écrivent comme en français : « 1er janvier », pas « 1 janvier ».
const ecrireDate = (options) => { const f = new Intl.DateTimeFormat('fr-FR', options); return { format: (d) => f.format(d).replace(/(^|\s)1 (?=\p{L})/u, '$11er ') }; };
const jourLong = ecrireDate({ weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
const jourCourt = ecrireDate({ day: 'numeric', month: 'short' });
const jourAn = ecrireDate({ day: 'numeric', month: 'short', year: 'numeric' });
const ecrirePoints = (v) => v.toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const ecrireTrait = (v) => v.toLocaleString('fr-FR', { maximumFractionDigits: 2 });
const pluriel = (n, mot) => `${n} ${mot}${n > 1 ? 's' : ''}`;
// Un tireur vient au stand une fois par semaine, souvent moins : une semaine ne ferait pas une courbe. Un mois, trois mois, tout.
const PERIODES = [['1m', '1 mois', 'depuis un mois'], ['3m', '3 mois', 'depuis trois mois'], ['tout', 'Tout', '']];
const NOMBRES = ['', 'Une', 'Deux'];
const POINTS_MAX = 40;   // au-delà, les points se touchent : seule la ligne reste, avec le point de la séance choisie

// Les deux mesures suivies. mieuxEnBas : la mesure est meilleure quand elle baisse.
const MESURES = {
  groupement: {
    titre: 'Groupement, en millimètres', aide: 'Plus c\'est bas, plus c\'est serré.', valeur: (s) => s.groupementMm, mieuxEnBas: true,
    ecrire: (v) => `${ecrireMm(v)} mm`, court: (v) => ecrireMm(v),
    phrase: { mieux: 'Ton groupement se resserre', 'moins-bien': 'Ton groupement s\'élargit', stable: 'Ton groupement est stable', variable: 'Ton groupement varie d\'une séance à l\'autre' },
  },
  points: {
    titre: 'Points par coup', aide: 'Plus c\'est haut, mieux c\'est.', valeur: (s) => s.pointsParCoup, mieuxEnBas: false,
    ecrire: (v) => `${ecrirePoints(v)} ${v >= 2 ? 'points' : 'point'} par coup`, court: (v) => ecrirePoints(v),
    phrase: { mieux: 'Tes points montent', 'moins-bien': 'Tes points baissent', stable: 'Tes points sont stables', variable: 'Tes points varient d\'une séance à l\'autre' },
  },
};

export async function ecranProgression() {
  const moi = o.tour();
  const [series, impacts] = await Promise.all([o.listerSeries(), o.listerImpacts()]);
  if (moi !== o.tour()) return;
  const { page, $, e } = o;
  const annonce = o.annonceDe('progression');
  const tete = `${annonce ? `<p class="message" role="status">${e(annonce)}</p>` : ''}${o.sansStockage() ? '<p class="message alerte" role="status" id="sans-stockage">Ici, tes séries ne seront pas gardées après la fermeture. Pour les garder, ouvre l\'appli dans Safari ou Chrome, hors navigation privée.</p>' : ''}`;
  if (!series.length) {
    // Pas de bouton ici : « Tirer ma première série » se lisait comme une seconde étape, à faire en plus de l'onglet Tir.
    page('progression', 'Progression', `${tete}<div class="vide"><p>Aucune série pour l'instant.</p><p>Tes courbes apparaîtront ici toutes seules, après ta première série.</p><p>Pour tirer, va dans l'onglet Tir.</p></div>`);
    E = { series: 0, cibles: [], seances: [] };
    return;
  }
  page('progression', 'Progression', `${tete}
    <section class="bloc" id="evolution" aria-labelledby="evo-titre"><h2 id="evo-titre">Évolution</h2><div class="bloc" id="evo-corps"></div></section>
    <section class="bloc" aria-labelledby="seances-titre"><h2 id="seances-titre">Séances</h2>
      <p class="muet">${pluriel(series.length, 'série')} gardée${series.length > 1 ? 's' : ''} sur ce téléphone.</p>
      <div class="bloc" id="liste-series">${G.parJour(series).map((j) => jourHtml(j, impacts)).join('')}</div></section>`);
  evolution(series);
}

// Un jour de l'historique : son titre, puis ses séries, la plus récente d'abord.
function jourHtml(j, impacts) {
  const { e } = o;
  const titre = j.jour === 'sans-date' ? 'Date inconnue' : jourLong.format(dateDe(j.jour));
  return `<section class="jour" data-jour="${e(j.jour)}"><h3 tabindex="-1" id="jour-${e(j.jour)}">${e(titre)}<span class="muet">${pluriel(j.series.length, 'série')} · ${pluriel(j.impacts, 'impact')}</span></h3>
    <ul class="liste">${j.series.map((s) => o.ligneSerie(s, impacts.get(s.id))).join('')}</ul></section>`;
}

// Le bloc « Évolution », redessiné à chaque changement de filtre. garder : l'élément qui doit retrouver le clavier après le dessin.
function evolution(series, garder = null) {
  const { $, e } = o, corps = $('#evo-corps');
  const C = G.choix(series);
  if (!C.cibles.length) {
    corps.innerHTML = '<p class="message" id="evo-vide">Tes tirs simulés ne comptent pas ici. Tire une vraie série : ta courbe commencera avec elle.</p>';
    E = { series: series.length, cibles: [], seances: [] };
    return;
  }
  // Cible montrée : celle déjà choisie ici ; sinon la cible du tireur, si elle a des séries ; sinon la dernière tirée.
  if (!C.cibles.some((c) => c.id === F.cible)) F.cible = o.etat.cible && C.cibles.some((c) => c.id === o.etat.cible.id) ? o.etat.cible.id : C.cibles[0].id;
  const armes = G.choix(series, F.cible).armes;
  if (F.arme !== null && !armes.some((a) => a.id === F.arme)) F.arme = null;
  const aujourdHui = G.jourDe(new Date()), rangJour = G.rangDuJour(aujourdHui), bornes = G.periode(F.periode, aujourdHui);
  // La séance choisie est gardée au retour d'un autre écran, sauf si une série est arrivée ou partie entre-temps.
  const vu = `${series.length}:${series[0] ? series[0].id : ''}`;
  if (F.vu !== vu) { F.vu = vu; F.jour = null; }
  const L = G.seances(series, { cible: F.cible, arme: F.arme, ...bornes });
  const R = G.records(series, { cible: F.cible, arme: F.arme });
  const modele = o.cibleDe(F.cible), nomCible = (id) => { const m = o.cibleDe(id); return m ? m.nom : 'Cible retirée de l\'appli'; };
  const domaine = bornes.du ? { x0: G.rangDuJour(bornes.du), x1: Math.max(rangJour, L.length ? L[L.length - 1].rang : rangJour) } : L.length ? { x0: L[0].rang, x1: L[L.length - 1].rang } : { x0: 0, x1: 0 };
  const aVenir = L.filter((q) => q.rang > rangJour).length;
  const plafond = modele && modele.zones && modele.zones.length ? Math.max(...modele.zones.map((z) => z.valeur)) : Infinity;

  const filtres = `<div class="filtres">
      <div class="segments" role="group" aria-label="Période">${PERIODES.map(([v, nom]) => `<button class="bouton compact" data-periode="${v}" aria-pressed="${F.periode === v}">${nom}</button>`).join('')}</div>
      ${C.cibles.length > 1 ? `<div class="champ"><label for="evo-cible">Cible</label><select id="evo-cible">${C.cibles.map((c) => `<option value="${e(c.id)}"${c.id === F.cible ? ' selected' : ''}>${e(nomCible(c.id))}</option>`).join('')}</select></div>`
    : `<p class="muet" id="evo-cible-seule">Cible : ${e(nomCible(F.cible))}</p>`}
      ${armes.length > 1 ? `<div class="champ"><label for="evo-arme">Arme</label><select id="evo-arme"><option value="*"${F.arme === null ? ' selected' : ''}>Toutes les armes</option>${armes.map((a) => `<option value="${e(a.id)}"${a.id === F.arme ? ' selected' : ''}>${e(a.nom)}</option>`).join('')}</select></div>` : ''}
    </div>`;

  // Chaque mesure : ses points, son échelle, sa tendance.
  const traces = {};
  for (const [nom, M] of Object.entries(MESURES)) {
    const datees = L.map((s) => ({ x: s.rang, y: M.valeur(s) })).filter((p) => p.y !== null);
    const t = G.tendance(datees), sens = G.sens(t, M.mieuxEnBas), franche = sens === 'mieux' || sens === 'moins-bien';
    // La droite tracée : penchée seulement quand la tendance est franche, sinon à plat, au niveau moyen. Elle ne sort pas du
    // possible (pas de groupement négatif, pas plus de points par coup que le centre de la cible n'en donne).
    const borner = (v) => Math.max(0, Math.min(nom === 'points' ? plafond : Infinity, v));
    const droite = t ? (franche ? { debut: borner(t.debut), fin: borner(t.fin) } : { debut: t.moyenne, fin: t.moyenne }) : null;
    const echelle = G.graduations([...datees.map((p) => p.y), ...(droite ? [droite.debut, droite.fin] : [])], { plancher: 0, plafond: nom === 'points' ? plafond : Infinity });
    traces[nom] = { M, datees, t, sens, franche, droite, echelle, points: echelle ? G.placer(L, M.valeur, domaine, echelle) : [] };
  }

  let milieu;
  if (!L.length) milieu = `<p class="message" id="evo-vide">Aucune séance ${(PERIODES.find((x) => x[0] === F.periode) || PERIODES[0])[2]}. Touche « Tout » pour voir les plus anciennes.</p>`;
  else if (L.length === 1) {
    const s = L[0];
    milieu = `<p class="message" id="evo-une">Une séance pour l'instant${F.periode === 'tout' ? '' : ' sur cette période'}, le ${e(jourAn.format(dateDe(s.jour)))} : ${[s.groupementMm !== null ? `groupement moyen de ${MESURES.groupement.ecrire(s.groupementMm)}` : '', s.pointsParCoup !== null ? MESURES.points.ecrire(s.pointsParCoup) : '', s.coups > s.impacts ? `${pluriel(s.coups, 'coup')} pour ${pluriel(s.impacts, 'impact')}` : ''].filter(Boolean).join(', ') || pluriel(s.impacts, 'impact')}. La courbe apparaît à la deuxième séance.</p>`;
  } else {
    // La lecture d'une séance et son bouton n'ont de sens que si une courbe au moins a des points à toucher.
    const dessinee = Object.values(traces).some((T) => T.points.length > 0);
    milieu = Object.entries(traces).map(([nom, T]) => courbeHtml(nom, T, L, domaine, bornes, rangJour)).join('')
      + (dessinee ? '<p class="message" role="status" id="evo-lecture"></p><button class="bouton secondaire compact" id="btn-evo-seance">Voir cette séance</button>' : '');
  }

  const ligneRecord = (r, titre) => (r ? `<li><button class="ligne" data-record="${e(r.id)}"><span class="texte"><span class="titre">${e(titre)}</span><span class="muet">le ${e(jourAn.format(dateDe(r.jour)))}, série de ${r.impacts} impacts</span></span><span class="fin">${o.icone('chevron')}</span></button></li>` : '');
  const records = R.groupement || R.points ? `<div class="bloc" id="evo-records"><h3>Tes records sur cette cible</h3><ul class="liste">${ligneRecord(R.groupement, R.groupement ? `Groupement le plus serré : ${MESURES.groupement.ecrire(R.groupement.valeur)}` : '')}${ligneRecord(R.points, R.points ? `Meilleure série : ${MESURES.points.ecrire(R.points.valeur)}` : '')}</ul>
      <p class="muet">Sur les séries d'au moins ${G.IMPACTS_RECORD} impacts${F.arme !== null ? ', avec cette arme' : ''}, toutes dates confondues.</p></div>` : '';

  corps.innerHTML = `${filtres}${milieu}${records}<p class="muet" id="evo-regles">Les tirs simulés ne comptent pas. Un groupement entre dans la courbe à partir de ${G.IMPACTS_MIN} impacts. Plus une série est longue, plus son groupement s'élargit : compare des séries du même nombre de coups. Une tendance n'est annoncée que si elle dépasse nettement les écarts d'une séance à l'autre.${aVenir ? ` <span id="evo-a-venir">${aVenir > 1 ? `${aVenir} séances sont datées` : 'Une séance est datée'} d'après aujourd'hui : la date du téléphone était peut-être fausse ce jour-là.</span>` : ''}${L.some((q) => q.coups > q.impacts) ? ' <span id="evo-regle-coups">Un coup tiré sans impact sur le carton compte zéro point.</span>' : ''}</p>`;

  E = {
    series: series.length, periode: F.periode, cible: F.cible, arme: F.arme, cibles: C.cibles.map((c) => c.id), armes: armes.map((a) => a.id),
    seances: L.map((s) => ({ jour: s.jour, series: s.series, impacts: s.impacts, coups: s.coups, groupementMm: s.groupementMm, pointsParCoup: s.pointsParCoup })),
    tendances: Object.fromEntries(Object.entries(traces).map(([nom, T]) => [nom, T.t ? { debut: T.t.debut, fin: T.t.fin, sens: T.sens, nette: T.t.nette, droite: T.droite } : null])),
    traces: Object.fromEntries(Object.entries(traces).map(([nom, T]) => [nom, T.points.map((p) => ({ jour: p.jour, x: p.x, y: p.y, v: p.v }))])),
    echelles: Object.fromEntries(Object.entries(traces).map(([nom, T]) => [nom, T.echelle ? T.echelle.traits : null])),
    records: R, choisie: null,
  };

  // --- Gestes
  for (const b of corps.querySelectorAll('[data-periode]')) b.onclick = () => { F.periode = b.dataset.periode; evolution(series, `[data-periode="${F.periode}"]`); };
  if ($('#evo-cible')) $('#evo-cible').onchange = (ev) => { F.cible = ev.target.value; F.arme = null; evolution(series, '#evo-cible'); };
  if ($('#evo-arme')) $('#evo-arme').onchange = (ev) => { F.arme = ev.target.value === '*' ? null : ev.target.value; evolution(series, '#evo-arme'); };
  for (const b of corps.querySelectorAll('[data-record]')) b.onclick = () => o.aller(`#/serie/${encodeURIComponent(b.dataset.record)}`);
  if ($('#evo-lecture')) brancherCourbes(corps, L);
  if (garder && $(garder)) $(garder).focus({ preventScroll: true });
}

// Une courbe : son titre, sa phrase, sa légende, puis le tracé entre son échelle (à gauche) et ses dates (dessous).
// À droite du tracé, une marge de la largeur de la dernière valeur (copie invisible) : le nombre écrit au bout de la ligne
// reste dans la carte, quelle que soit la taille du texte.
function courbeHtml(nom, T, L, domaine, bornes, rangJour) {
  const { e } = o, { M, t, sens, franche, droite, echelle, points } = T;
  if (!points.length) return `<div class="courbe" id="courbe-${nom}"><h3>${M.titre}</h3><p class="muet">${nom === 'groupement' ? `Aucune série d'au moins ${G.IMPACTS_MIN} impacts sur ces séances.` : 'Aucun score sur ces séances.'}</p></div>`;
  const y = (v) => 100 * (echelle.haut - v) / (echelle.haut - echelle.bas), x = (rang) => (domaine.x1 > domaine.x0 ? 100 * (rang - domaine.x0) / (domaine.x1 - domaine.x0) : 50);
  const n = points.length;
  let phrase;
  if (franche) phrase = `${M.phrase[sens]} : la tendance passe de ${M.court(droite.debut)} à ${M.ecrire(droite.fin)} sur ces ${n} séances.`;
  else if (sens === 'stable') phrase = `${M.phrase.stable}, autour de ${M.ecrire(t.moyenne)}, sur ces ${n} séances.`;
  else if (sens === 'variable') phrase = `${M.phrase.variable}, autour de ${M.ecrire(t.moyenne)} : pas de tendance nette sur ces ${n} séances.`;
  else phrase = `${n <= 2 ? NOMBRES[n] : n} séance${n > 1 ? 's' : ''} ici : la tendance se trace à partir de ${G.SEANCES_TENDANCE}.`;
  const jusquAujourdHui = !!bornes.du && domaine.x1 === rangJour, sansPoint = (texte) => texte.replace(/\.$/, '');
  // Sous l'axe : le jour et le mois ; l'année aussi dès que le tracé sort de l'année en cours (à cheval sur deux années, ou tout entier dans une autre).
  const jour0 = dateDe(G.jourDuRang(domaine.x0)), jour1 = dateDe(G.jourDuRang(domaine.x1)), cetteAnnee = dateDe(G.jourDuRang(rangJour)).getFullYear();
  const ecrireJour = jour0.getFullYear() === cetteAnnee && jour1.getFullYear() === cetteAnnee ? jourCourt : jourAn;
  const debut = ecrireJour.format(jour0), fin = jusquAujourdHui ? 'aujourd\'hui' : ecrireJour.format(jour1);
  const dernier = points[n - 1];
  return `<div class="courbe" id="courbe-${nom}">
    <h3>${M.titre}</h3>
    <p class="muet" id="courbe-${nom}-phrase">${e(M.aide)} ${e(phrase)}</p>
    <p class="legende" aria-hidden="true"><span><span class="cle"></span>Chaque séance</span>${t ? `<span><span class="cle tirets"></span>${franche ? 'Tendance' : 'Niveau moyen'}</span>` : ''}</p>
    <div class="cadre-courbe">
      <div class="echelle" aria-hidden="true"><span class="gabarit">${e(echelle.traits.map(ecrireTrait).sort((a, b) => b.length - a.length)[0])}</span>${echelle.traits.map((v) => `<span style="top:${y(v).toFixed(2)}%">${e(ecrireTrait(v))}</span>`).join('')}</div>
      <div class="trace-courbe${n > POINTS_MAX ? ' dense' : ''}" tabindex="0" role="group" data-courbe="${nom}" aria-describedby="evo-lecture" aria-label="${e(`${M.titre}, ${pluriel(n, 'séance')}, du ${debut} ${jusquAujourdHui ? 'à aujourd\'hui' : `au ${sansPoint(fin)}`}. Flèches gauche et droite : d'une séance à l'autre.`)}">
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" focusable="false">
          ${echelle.traits.map((v) => `<line class="grille" x1="0" x2="100" y1="${y(v).toFixed(2)}" y2="${y(v).toFixed(2)}"/>`).join('')}
          ${t ? `<line class="tendance" x1="${x(t.x0).toFixed(2)}" y1="${y(droite.debut).toFixed(2)}" x2="${x(t.x1).toFixed(2)}" y2="${y(droite.fin).toFixed(2)}"/>` : ''}
          ${n > 1 ? `<polyline class="trait" points="${points.map((p) => `${p.x.toFixed(2)},${p.y.toFixed(2)}`).join(' ')}"/>` : ''}
        </svg>
        <span class="curseur" hidden></span>
        ${points.map((p) => `<span class="point" data-i="${p.i}" style="left:${p.x.toFixed(2)}%;top:${p.y.toFixed(2)}%"></span>`).join('')}
        <span class="valeur-fin" aria-hidden="true" style="left:${dernier.x.toFixed(2)}%;top:${dernier.y.toFixed(2)}%">${e(M.court(dernier.v))}</span>
      </div>
      <span class="marge-fin" aria-hidden="true">${e(M.court(dernier.v))}</span>
      <p class="dates" aria-hidden="true"><span>${e(debut)}</span><span>${e(fin)}</span></p>
    </div>
  </div>`;
}

// Les gestes sur les courbes. Une séance est choisie à la fois, la même sur les deux tracés : un toucher prend la plus proche
// en largeur (on vise une date, pas un trait de deux points), les flèches passent de l'une à l'autre.
function brancherCourbes(corps, L) {
  const { $ } = o, traces = [...corps.querySelectorAll('.trace-courbe')], lecture = $('#evo-lecture');
  let choisie = -1;
  const xDe = new Map();   // place en largeur de chaque séance, lue sur les points dessinés
  for (const p of corps.querySelectorAll('.point')) xDe.set(Number(p.dataset.i), parseFloat(p.style.left));
  const rangs = [...xDe.keys()].sort((a, b) => a - b);
  const choisir = (i) => {
    if (!xDe.has(i)) return;
    choisie = i;
    const s = L[i];
    for (const t of traces) {
      for (const p of t.querySelectorAll('.point')) p.classList.toggle('choisi', Number(p.dataset.i) === i);
      const r = t.querySelector('.curseur'); r.hidden = false; r.style.left = `${xDe.get(i)}%`;
    }
    const morceaux = [s.groupementMm !== null ? `groupement moyen ${MESURES.groupement.ecrire(s.groupementMm)}` : '', s.pointsParCoup !== null ? MESURES.points.ecrire(s.pointsParCoup) : '', `${pluriel(s.series, 'série')}, ${s.coups > s.impacts ? `${pluriel(s.coups, 'coup')} pour ${pluriel(s.impacts, 'impact')}` : pluriel(s.impacts, 'impact')}`].filter(Boolean);
    lecture.textContent = `${jourAn.format(dateDe(s.jour))} : ${morceaux.join(' · ')}.`;
    E.choisie = s.jour; F.jour = s.jour;
  };
  const voisin = (pas) => { const k = rangs.indexOf(choisie); return rangs[Math.max(0, Math.min(rangs.length - 1, (k < 0 ? rangs.length - 1 : k) + pas))]; };
  for (const t of traces) {
    const viser = (ev) => {
      const b = t.getBoundingClientRect(), pc = b.width > 0 ? 100 * (ev.clientX - b.left) / b.width : 0;
      let mieux = rangs[0], ecart = Infinity;
      for (const i of rangs) { const d = Math.abs(xDe.get(i) - pc); if (d < ecart) { ecart = d; mieux = i; } }
      choisir(mieux);
    };
    t.addEventListener('pointerdown', viser);
    t.addEventListener('pointermove', (ev) => { if (ev.pointerType === 'mouse' || ev.buttons) viser(ev); });
    t.addEventListener('keydown', (ev) => {
      const vers = { ArrowLeft: voisin(-1), ArrowRight: voisin(1), Home: rangs[0], End: rangs[rangs.length - 1] }[ev.key];
      if (vers === undefined) return;
      ev.preventDefault(); choisir(vers);
    });
  }
  // « Voir cette séance » : le titre du jour, dans la liste du dessous, reçoit le clavier.
  $('#btn-evo-seance').onclick = () => {
    const titre = choisie >= 0 ? document.getElementById(`jour-${L[choisie].jour}`) : null;
    if (titre) { titre.scrollIntoView({ block: 'start' }); titre.focus({ preventScroll: true }); }
  };
  // La dernière séance est choisie d'entrée (la lecture n'est jamais vide), ou celle qu'on regardait avant d'ouvrir une série.
  const gardee = rangs.find((i) => L[i].jour === F.jour);
  choisir(gardee !== undefined ? gardee : rangs[rangs.length - 1]);
}
