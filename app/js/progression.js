// Progression : ce que les séries gardées disent dans le temps.
// JavaScript pur, sans accès au navigateur : ce fichier tourne aussi dans Node pour les tests.
//
// Vocabulaire : une « séance » est un jour de tir, à la date locale du téléphone. Une série « compte » si elle a été tirée
// pour de vrai : un tir simulé ne dit rien du tireur et ne compte nulle part ici.

export const IMPACTS_MIN = 3;        // un groupement entre dans la courbe à partir de 3 impacts
export const IMPACTS_RECORD = 5;     // un record se juge à partir de 5 impacts
export const SEANCES_TENDANCE = 3;   // une tendance se trace à partir de 3 séances
export const STABLE = 0.05;          // 5 % de la moyenne : en dessous, un écart ne se dit pas

const deux = (n) => String(n).padStart(2, '0');
const fini = (v) => typeof v === 'number' && Number.isFinite(v);

// Jour local d'un instant, « AAAA-MM-JJ ». Rend null si la date est illisible.
export function jourDe(iso) {
  if (!(typeof iso === 'string' && iso.trim()) && !(iso instanceof Date)) return null;   // une date absente (nulle) n'est pas le 1er janvier 1970
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? null : `${d.getFullYear()}-${deux(d.getMonth() + 1)}-${deux(d.getDate())}`;
}

// Rang d'un jour : nombre de jours entiers depuis une origine fixe. Sert à mesurer l'écart entre deux séances sans dépendre
// des heures ni du passage à l'heure d'été.
export function rangDuJour(jour) {
  const [a, m, j] = String(jour).split('-').map(Number);
  return Math.round(Date.UTC(a, m - 1, j) / 86400000);
}
export function jourDuRang(rang) {
  const d = new Date(rang * 86400000);
  return `${d.getUTCFullYear()}-${deux(d.getUTCMonth() + 1)}-${deux(d.getUTCDate())}`;
}

// Une série compte : tirée pour de vrai, datée, avec au moins un impact.
export const compte = (s) => !!s && !s.simule && s.nb_impacts > 0 && jourDe(s.debut_le) !== null;

// Clé de l'arme d'une série : la fiche si elle existe, sinon « sans fiche » (arme indiquée avant les fiches), sinon rien.
// Coups tirés d'une série : le nombre annoncé par le tireur s'il dépasse les impacts retenus (un coup hors du carton ne laisse
// pas d'impact et vaut zéro point), sinon le nombre d'impacts.
export const coupsDe = (s) => Math.max(s.nb_impacts || 0, s.coups_annonces > 0 ? Math.round(s.coups_annonces) : 0);
export const cleArme = (s) => (s.arme ? String(s.arme.id || 'sans-fiche') : '');
export const nomArme = (s) => (s.arme ? String(s.arme.nom || 'Mon arme') : 'Sans arme indiquée');

// Ce que les séries qui comptent permettent de choisir : les cibles (la plus récente d'abord) et, pour une cible, les armes.
export function choix(series, cible = null) {
  const cibles = new Map(), armes = new Map();
  for (const s of series) {
    if (!compte(s)) continue;
    const c = cibles.get(s.cible_id) || { id: s.cible_id, series: 0, dernier: '' };
    c.series++; if (s.debut_le > c.dernier) c.dernier = s.debut_le;
    cibles.set(s.cible_id, c);
    if (cible && s.cible_id !== cible) continue;
    const cle = cleArme(s), a = armes.get(cle) || { id: cle, nom: nomArme(s), series: 0, dernier: '' };
    a.series++; if (s.debut_le > a.dernier) { a.dernier = s.debut_le; a.nom = nomArme(s); }   // le nom le plus récent : une fiche peut avoir été renommée
    armes.set(cle, a);
  }
  const recent = (x, y) => (x.dernier < y.dernier ? 1 : x.dernier > y.dernier ? -1 : 0);
  return { cibles: [...cibles.values()].sort(recent), armes: [...armes.values()].sort(recent) };
}

// Début d'une période qui finit aujourd'hui : « 1m », « 3m » (mois de calendrier : le 31 décembre, « 1m » part du 30 novembre),
// un nombre de jours (« 30 » : aujourd'hui et les 29 jours d'avant), ou tout (aucune borne).
// Pas de borne de fin : une série datée d'après aujourd'hui (horloge du téléphone fausse ce jour-là) est montrée partout,
// dans « tout » comme dans une période.
export function periode(nom, aujourdHui) {
  const mois = /^(\d{1,2})m$/.exec(String(nom)), jours = /^\d{1,4}$/.test(String(nom)) ? Number(nom) : 0;
  if (mois && Number(mois[1]) > 0) {
    const [a, m, j] = String(aujourdHui).split('-').map(Number);
    const premier = new Date(Date.UTC(a, m - 1 - Number(mois[1]), 1)), dernierJour = new Date(Date.UTC(premier.getUTCFullYear(), premier.getUTCMonth() + 1, 0)).getUTCDate();
    return { du: `${premier.getUTCFullYear()}-${deux(premier.getUTCMonth() + 1)}-${deux(Math.min(j, dernierJour))}`, au: null };
  }
  if (!jours) return { du: null, au: null };
  return { du: jourDuRang(rangDuJour(aujourdHui) - jours + 1), au: null };
}

// Les séries d'une sélection : celles qui comptent, sur cette cible, avec cette arme (null : toutes), dans ces jours.
export function selection(series, { cible, arme = null, du = null, au = null } = {}) {
  return series.filter((s) => {
    if (!compte(s) || s.cible_id !== cible) return false;
    if (arme !== null && cleArme(s) !== arme) return false;
    const jour = jourDe(s.debut_le);
    return (!du || jour >= du) && (!au || jour <= au);
  });
}

// Les séances d'une sélection, de la plus ancienne à la plus récente. Pour chaque jour :
// - groupementMm : moyenne des groupements des séries d'au moins 3 impacts (null s'il n'y en a pas) ;
// - pointsParCoup : points du jour divisés par ses coups tirés, sur les séries qui ont un score (null s'il n'y en a pas).
export function seances(series, filtre = {}) {
  const jours = new Map();
  for (const s of selection(series, filtre)) {
    const jour = jourDe(s.debut_le);
    if (!jours.has(jour)) jours.set(jour, []);
    jours.get(jour).push(s);
  }
  return [...jours.entries()].sort((a, b) => (a[0] < b[0] ? -1 : 1)).map(([jour, liste]) => {
    const groupes = liste.filter((s) => s.nb_impacts >= IMPACTS_MIN && fini(s.dispersion_mm)).map((s) => s.dispersion_mm);
    const notees = liste.filter((s) => fini(s.score_total));
    const coups = notees.reduce((n, s) => n + coupsDe(s), 0);
    return {
      jour, rang: rangDuJour(jour), series: liste.length, impacts: liste.reduce((n, s) => n + s.nb_impacts, 0), coups: liste.reduce((n, s) => n + coupsDe(s), 0),
      groupementMm: groupes.length ? groupes.reduce((a, b) => a + b, 0) / groupes.length : null,
      pointsParCoup: coups ? notees.reduce((n, s) => n + s.score_total, 0) / coups : null,
    };
  });
}

// Seuils du test de Student sur la pente, pour 1 à 30 degrés de liberté (nombre de séances moins 2), à 5 % des deux côtés :
// quand il n'y a en vérité aucune évolution, la pente dépasse ce seuil moins d'une fois sur vingt. Au-delà de 30 : 1,960.
const SEUILS_PENTE = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145, 2.131,
  2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042];

// Droite de tendance (moindres carrés) de valeurs datées : [{ x, y }], x en jours. Il faut au moins 3 points sur des jours
// différents. Rend le début et la fin de la droite sur l'étendue des points, et leur écart ; sinon null.
// nette : la pente se détache des écarts d'une séance à l'autre (test de Student ci-dessus). Trois séances en désordre,
// ou cinq séances qui montent puis redescendent, donnent une pente, mais pas une tendance.
// dispersion : écart type des valeurs, pour dire si les séances se ressemblent.
export function tendance(points) {
  const P = points.filter((p) => fini(p.x) && fini(p.y));
  if (P.length < SEANCES_TENDANCE) return null;
  const n = P.length, mx = P.reduce((a, p) => a + p.x, 0) / n, my = P.reduce((a, p) => a + p.y, 0) / n;
  const sxx = P.reduce((a, p) => a + (p.x - mx) ** 2, 0);
  if (!(sxx > 0)) return null;
  const pente = P.reduce((a, p) => a + (p.x - mx) * (p.y - my), 0) / sxx;
  const x0 = Math.min(...P.map((p) => p.x)), x1 = Math.max(...P.map((p) => p.x));
  const debut = my + pente * (x0 - mx), fin = my + pente * (x1 - mx);
  const residus = P.reduce((a, p) => a + (p.y - my - pente * (p.x - mx)) ** 2, 0);
  const erreur = Math.sqrt(residus / (n - 2) / sxx);   // erreur type de la pente
  const nette = pente !== 0 && Math.abs(pente) >= (SEUILS_PENTE[n - 3] || 1.960) * erreur;
  const dispersion = Math.sqrt(P.reduce((a, p) => a + (p.y - my) ** 2, 0) / n);
  return { pente, x0, x1, debut, fin, ecart: fin - debut, moyenne: my, n, nette, dispersion };
}

// Ce qu'on peut dire d'une tendance. mieuxEnBas : la mesure est meilleure quand elle baisse (groupement).
// - « mieux » ou « moins-bien » : la pente est nette ET la droite bouge d'au moins 5 % de la moyenne ;
// - sinon « stable » si les séances se ressemblent (écart type sous 5 % de la moyenne), « variable » si elles ne se ressemblent pas.
export function sens(t, mieuxEnBas) {
  if (!t) return null;
  const repere = Math.abs(t.moyenne);
  if (!(repere > 0)) return 'stable';
  if (t.nette && Math.abs(t.ecart) >= STABLE * repere) return (t.ecart < 0) === mieuxEnBas ? 'mieux' : 'moins-bien';
  return t.dispersion < STABLE * repere ? 'stable' : 'variable';
}

// Records d'une cible (et d'une arme, si elle est donnée), toutes dates confondues, sur les séries d'au moins 5 impacts :
// le groupement le plus serré et la série aux meilleurs points par coup. À égalité, la plus ancienne garde le record.
export function records(series, { cible, arme = null } = {}) {
  const liste = selection(series, { cible, arme }).filter((s) => s.nb_impacts >= IMPACTS_RECORD).sort((a, b) => (a.debut_le < b.debut_le ? -1 : 1));
  let groupement = null, points = null;
  for (const s of liste) {
    if (fini(s.dispersion_mm) && (!groupement || s.dispersion_mm < groupement.valeur)) groupement = { id: s.id, valeur: s.dispersion_mm, jour: jourDe(s.debut_le), impacts: s.nb_impacts };
    if (fini(s.score_total)) { const v = s.score_total / coupsDe(s); if (!points || v > points.valeur) points = { id: s.id, valeur: v, jour: jourDe(s.debut_le), impacts: s.nb_impacts }; }
  }
  return { groupement, points };
}

// Graduations rondes qui encadrent des valeurs : pas de 1, 2 ou 5 fois une puissance de dix, trois à cinq traits.
// plancher et plafond bornent l'échelle (0 pour un groupement, 10 pour des points par coup).
export function graduations(valeurs, { plancher = -Infinity, plafond = Infinity } = {}) {
  const V = valeurs.filter(fini);
  if (!V.length) return null;
  let min = Math.min(...V), max = Math.max(...V);
  if (max - min < 1e-9) { const marge = Math.abs(max) > 0 ? Math.abs(max) * 0.1 : 1; min -= marge; max += marge; }
  const brut = (max - min) / 3, dix = 10 ** Math.floor(Math.log10(brut)), reste = brut / dix;
  const pas = (reste <= 1 ? 1 : reste <= 2 ? 2 : reste <= 5 ? 5 : 10) * dix;
  const net = (v) => Number(v.toPrecision(12));   // 0,1 + 0,2 ne fait pas 0,3 : on efface la poussière du calcul
  const bas = Math.max(plancher, net(Math.floor(min / pas + 1e-9) * pas)), haut = Math.min(plafond, net(Math.ceil(max / pas - 1e-9) * pas));
  const traits = [];
  for (let v = bas; v < haut - pas * 1e-6 && traits.length < 12; v = net(v + pas)) traits.push(v);
  traits.push(haut);
  return { bas, haut, pas, traits };
}

// Place des séances sur un tracé de 100 sur 100 : x de gauche à droite dans le temps, y de haut en bas.
// domaine : { x0, x1 } en rangs de jour ; echelle : { bas, haut }. Une séance sans valeur n'a pas de point.
export function placer(liste, valeur, domaine, echelle) {
  const large = domaine.x1 - domaine.x0, haut = echelle.haut - echelle.bas;
  return liste.map((s, i) => ({ i, s, v: valeur(s) })).filter((p) => fini(p.v)).map((p) => ({
    i: p.i, jour: p.s.jour, v: p.v,
    x: large > 0 ? 100 * (p.s.rang - domaine.x0) / large : 50,
    y: haut > 0 ? 100 * (echelle.haut - p.v) / haut : 50,
  }));
}

// L'historique : toutes les séries, tirs simulés compris, rangées par jour, le plus récent d'abord.
// Une série dont la date est illisible reste visible : elle va dans un dernier groupe, « sans-date ».
export function parJour(series) {
  const instant = (s) => (jourDe(s.debut_le) === null ? -Infinity : new Date(s.debut_le).getTime());
  const jours = new Map();
  for (const s of [...series].sort((a, b) => instant(b) - instant(a) || 0)) {
    const jour = jourDe(s.debut_le) || 'sans-date';
    if (!jours.has(jour)) jours.set(jour, []);
    jours.get(jour).push(s);
  }
  return [...jours.entries()].map(([jour, liste]) => ({ jour, series: liste, impacts: liste.reduce((n, s) => n + (s.nb_impacts || 0), 0) }));
}
