// Dessin d'une cible du catalogue, aux vraies proportions, en SVG. Sert de vignette et de tracé du résultat.
// Les couleurs viennent des jetons (variables CSS) : aucune couleur n'est écrite ici.

const N = (v) => Math.round(v * 100) / 100;
// Dans une vignette, un impact fait le dixième de la demi-largeur du dessin : à 48 px de côté, un point de 5 px environ.
const POINT_VIGNETTE = 10;

function plusGrandDiametre(modele) {
  let max = modele.visuel_mm || 0;
  for (const z of modele.zones || []) if (z.diametre_mm > max) max = z.diametre_mm;
  return max;
}

function dessinPlaques(modele) {
  const p = modele.plaques || {};
  const jeux = p.jeux && p.jeux.length ? p.jeux : [{ nombre: p.nombre || 5 }];
  let formes = '';
  jeux.forEach((jeu, j) => {
    const y = jeux.length === 1 ? 50 : 30 + j * 40;
    for (let i = 0; i < jeu.nombre; i++) {
      const x = 14 + i * 18;
      formes += p.forme === 'rond'
        ? `<circle cx="${x}" cy="${y}" r="6.5" fill="var(--c-surface)" stroke="var(--c-cible-noir)" stroke-width="2"/>`
        : `<rect x="${x - 6.5}" y="${y - 6.5}" width="13" height="13" fill="var(--c-surface)" stroke="var(--c-cible-noir)" stroke-width="2"/>`;
    }
  });
  return `<svg viewBox="0 0 100 100" role="img" aria-label="${modele.nom}"><rect width="100" height="100" fill="var(--c-surface-creux)"/>${formes}</svg>`;
}

// options.impacts : [{ n, xMm, yMm }] (y vers le bas) ; options.calibreMm : taille réelle des trous ;
// options.rayonVueMm : demi-largeur de la vue ; options.groupe : { xMm, yMm } centre du groupement.
// options.vignette : le dessin sera vu en tout petit (ligne d'une liste). Les impacts y sont des points sans numéro, assez gros
// pour se voir, et la flèche du réglage n'est pas tracée. Le cadrage est celui du tracé du résultat : on y reconnaît sa série.
export function dessinCible(modele, options = {}) {
  if (modele.famille === 'plaques') return dessinPlaques(modele);
  const impacts = (options.impacts || []).filter((m) => Number.isFinite(m.xMm) && Number.isFinite(m.yMm));   // une place illisible ne casse pas le dessin des autres
  const total = plusGrandDiametre(modele) / 2;
  let R = options.rayonVueMm || total * 1.06;
  if (impacts.length && !options.rayonVueMm) {
    // Vue serrée sur le visuel et le groupement : c'est le groupement qu'on veut lire.
    const loin = Math.max(...impacts.map((m) => Math.hypot(m.xMm, m.yMm)));
    R = Math.min(total * 1.06, Math.max((modele.visuel_mm || total) / 2 * 1.25, loin * 1.3));
  }
  const rVisuel = (modele.visuel_mm || 0) / 2;
  const trait = R / 160;
  let s = `<svg viewBox="${N(-R)} ${N(-R)} ${N(2 * R)} ${N(2 * R)}" role="img" aria-label="${options.titre || modele.nom}">`;
  s += `<rect x="${N(-R)}" y="${N(-R)}" width="${N(2 * R)}" height="${N(2 * R)}" fill="var(--c-cible-carton)"/>`;
  if (rVisuel) s += `<circle r="${N(rVisuel)}" fill="var(--c-cible-noir)"/>`;
  for (const z of modele.zones || []) {
    const r = z.diametre_mm / 2;
    if (r > R * 1.5 || r < trait * 2) continue;
    s += `<circle r="${N(r)}" fill="none" stroke="${r < rVisuel - 0.01 ? 'var(--c-cible-carton)' : 'var(--c-cible-noir)'}" stroke-width="${N(trait)}"/>`;
  }
  if (impacts.length) {
    const petit = !!options.vignette;
    const rTrou = petit ? R / POINT_VIGNETTE : Math.max((options.calibreMm || 0) / 2, R / 28);
    for (const m of impacts) {
      s += `<circle cx="${N(m.xMm)}" cy="${N(m.yMm)}" r="${N(rTrou)}" fill="var(--c-impact)" stroke="var(--c-on-impact)" stroke-width="${N(petit ? rTrou / 5 : trait)}"/>`;
      if (petit) continue;
      s += `<text x="${N(m.xMm)}" y="${N(m.yMm)}" dy="0.36em" text-anchor="middle" font-size="${N(rTrou * 1.25)}" font-weight="700" fill="var(--c-on-impact)" font-family="var(--police-chiffres)">${m.n}</text>`;
    }
    const g = options.groupe;
    if (!petit && g && impacts.length >= 2 && Math.hypot(g.xMm, g.yMm) > R / 30) {
      // Du centre du groupement vers le centre de la cible : le sens du réglage.
      const b = R / 22;
      s += `<line x1="${N(g.xMm)}" y1="${N(g.yMm)}" x2="0" y2="0" stroke="var(--c-accent)" stroke-width="${N(trait * 3)}" stroke-dasharray="${N(trait * 6)} ${N(trait * 5)}"/>`;
      s += `<path d="M${N(g.xMm - b)} ${N(g.yMm)}H${N(g.xMm + b)}M${N(g.xMm)} ${N(g.yMm - b)}V${N(g.yMm + b)}" stroke="var(--c-accent)" stroke-width="${N(trait * 4)}" stroke-linecap="round"/>`;
      s += `<circle r="${N(b * 0.55)}" fill="var(--c-accent)" stroke="var(--c-on-accent)" stroke-width="${N(trait * 1.5)}"/>`;
    }
  }
  return `${s}</svg>`;
}
