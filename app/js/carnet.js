// Carnet de tir : ce que disent les dates des séances. JavaScript pur, sans accès au navigateur.
//
// Règle lue le 27 décembre 2026 (voir REGLE) :
// - première demande d'autorisation (armes de catégorie B, tir sportif) : trois séances contrôlées de pratique du tir,
//   espacées d'au moins deux mois, au cours des douze mois qui précèdent la demande ;
// - renouvellement : pratique régulière ; douze mois consécutifs sans pratique font obstacle à l'attestation.
// Depuis le décret du 28 avril 2020, le carnet de tir n'est plus un document officiel : celui de l'appli est un suivi personnel.
export const REGLE = Object.freeze({
  seances: 3, espacementMois: 2, fenetreMois: 12, sansPratiqueMois: 12, alerteMois: 10,
  lueLe: '2026-12-27',
  sources: 'arrêté du 28 avril 2020 relatif aux avis favorables et aux attestations délivrés par les fédérations de tir, article 3 ; question écrite n° 19003 à l\'Assemblée nationale (Journal officiel du 13 octobre 2026)',
});

// Jour « AAAA-MM-JJ » décalé d'un nombre de mois ; le 31 d'un mois plus court devient son dernier jour.
export function ajouterMois(jour, mois) {
  const [a, m, j] = jour.split('-').map(Number), total = a * 12 + (m - 1) + mois, a2 = Math.floor(total / 12), m2 = total % 12;
  const dernier = new Date(Date.UTC(a2, m2 + 1, 0)).getUTCDate(), deux = (n) => String(n).padStart(2, '0');
  return `${a2}-${deux(m2 + 1)}-${deux(Math.min(j, dernier))}`;
}

export function joursEntre(debut, fin) {
  const t = (s) => { const [a, m, j] = s.split('-').map(Number); return Date.UTC(a, m - 1, j); };
  return Math.round((t(fin) - t(debut)) / 86400000);
}

export function veille(jour) {
  const [a, m, j] = jour.split('-').map(Number), d = new Date(Date.UTC(a, m - 1, j - 1)), deux = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}-${deux(d.getUTCMonth() + 1)}-${deux(d.getUTCDate())}`;
}

export function lendemain(jour) {
  const [a, m, j] = jour.split('-').map(Number), d = new Date(Date.UTC(a, m - 1, j + 1)), deux = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}-${deux(d.getUTCMonth() + 1)}-${deux(d.getUTCDate())}`;
}

// Une séance du jour `d` compte, vue du jour `jour`, si elle a moins de douze mois : d est après (jour − 12 mois).
const dansLaFenetre = (d, jour) => d > ajouterMois(jour, -REGLE.fenetreMois) && d <= jour;

// Dernier jour où une séance du jour `d` compte encore. Cherché par la définition elle-même, pour rester juste un 29 février.
export function dernierJour(d) {
  let j = veille(ajouterMois(d, REGLE.fenetreMois));
  while (dansLaFenetre(d, lendemain(j))) j = lendemain(j);
  while (!dansLaFenetre(d, j)) j = veille(j);
  return j;
}

// Ce qui compte, vu du jour `jour` : les séances contrôlées de la fenêtre, et la plus longue suite espacée d'au moins deux mois
// (on garde la plus ancienne, puis chaque première séance assez éloignée : cette façon de compter donne aussi le premier jour
// où une nouvelle séance comptera).
function compter(seances, jour) {
  const controlees = [...new Set(seances.filter((s) => s.controlee && dansLaFenetre(s.date_locale, jour)).map((s) => s.date_locale))].sort();
  const avant = [];
  for (const d of controlees) if (!avant.length || d >= ajouterMois(avant[avant.length - 1], REGLE.espacementMois)) avant.push(d);
  return { controlees, avant, complet: avant.length >= REGLE.seances };
}

// Le chemin le plus court vers trois séances qui comptent : chaque nouvelle séance est placée au premier jour où elle compte.
// Rend les dates de ces séances. En avançant, les plus anciennes sortent des douze mois : il peut en falloir plus qu'il n'en manque aujourd'hui.
function chemin(seances, aujourdHui) {
  const ajout = []; let jour = aujourdHui;
  for (let k = 0; k <= REGLE.seances; k++) {
    const c = compter([...seances, ...ajout.map((d) => ({ date_locale: d, controlee: true }))], jour);
    if (c.complet) break;
    const dernier = c.avant[c.avant.length - 1], apres = dernier ? ajouterMois(dernier, REGLE.espacementMois) : jour;
    jour = apres > jour ? apres : jour;
    ajout.push(jour);
  }
  return ajout;
}

// seances : [{ date_locale, controlee }] ; pratiques : autres jours de tir connus (séries gardées) ; aujourdHui : « AAAA-MM-JJ ».
// Rend ce qui compte pour une première demande déposée aujourd'hui, et l'état de la pratique régulière.
export function echeances(seances, aujourdHui, pratiques = []) {
  const { controlees, avant, complet } = compter(seances, aujourdHui);
  // Quand le compte y est, on retient les trois plus récentes qui respectent l'écart : ce sont elles qui restent valables le plus longtemps.
  let retenues = avant;
  if (complet) {
    const arriere = [];
    for (const d of [...controlees].reverse()) if (!arriere.length || ajouterMois(d, REGLE.espacementMois) <= arriere[arriere.length - 1]) arriere.push(d);
    retenues = arriere.slice(0, REGLE.seances).reverse();
  }
  const aFaire = complet ? [] : chemin(seances, aujourdHui), fin = aFaire.length ? aFaire[aFaire.length - 1] : aujourdHui;
  const jours = [...seances.map((s) => s.date_locale), ...pratiques].filter((d) => d && d <= aujourdHui).sort();
  const derniere = jours.length ? jours[jours.length - 1] : null, limite = derniere ? ajouterMois(derniere, REGLE.sansPratiqueMois) : null;
  return {
    comptees: retenues, manquantes: Math.max(0, REGLE.seances - retenues.length), complet,
    // Premier jour où une nouvelle séance contrôlée compterait (aujourd'hui si c'est déjà possible).
    prochaineDes: complet || !retenues.length ? null : aFaire[0],
    // Nombre de séances à faire pour arriver à trois, et jour où ce sera possible au plus tôt.
    seancesAFaire: aFaire.length, cheminAuPlusTot: aFaire, completAuPlusTot: complet ? aujourdHui : fin,
    // Séances comptées aujourd'hui qui auront plus de douze mois avant que la troisième puisse compter.
    sortantes: complet ? [] : retenues.filter((d) => !dansLaFenetre(d, fin)).map((d) => ({ date: d, horsLe: lendemain(dernierJour(d)) })),
    // Dernier jour où les trois séances retenues sont encore toutes dans les douze mois.
    valableJusquAu: complet ? dernierJour(retenues[0]) : null,
    // Séances écartées parce que trop proches de la précédente (sans objet quand le compte y est).
    nonComptees: complet ? [] : controlees.filter((d) => !avant.includes(d)),
    dernierePratique: derniere,
    joursSansPratique: derniere ? joursEntre(derniere, aujourdHui) : null,
    limiteSansPratique: limite,
    alerteSansPratique: derniere ? aujourdHui >= ajouterMois(derniere, REGLE.alerteMois) : false,
    depasseSansPratique: derniere ? aujourdHui >= limite : false,
  };
}
