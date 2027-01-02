// Mesures d'une série : échelle, groupement, écart au centre, correction de réglage.
// JavaScript pur. Repère image : x vers la droite, y vers le bas, en pixels.

export const MM_PAR_MOA_A_100M = 29.0888; // 100 000 mm x tan(1/60 degré)

// Échelle à partir de deux points pointés et de la distance réelle qui les sépare.
// Bornes d'une échelle plausible : en deçà ou au-delà, la saisie est une erreur de frappe.
export const ECHELLE_MIN = 0.005, ECHELLE_MAX = 20; // millimètres par pixel
export const DISTANCE_REPERES_MAX = 2000;           // millimètres

export function echelleDepuisPoints(a, b, distanceMm) {
  if (!a || !b) throw new Error('Pose d\'abord les deux repères sur l\'image.');
  const px = Math.hypot(b.x - a.x, b.y - a.y);
  if (!(px > 0) || !(distanceMm > 0)) throw new Error('Il faut deux points distincts et une distance réelle positive.');
  if (distanceMm > DISTANCE_REPERES_MAX) throw new Error(`Distance trop grande : ${DISTANCE_REPERES_MAX} mm au plus entre les deux repères.`);
  const echelle = distanceMm / px;
  if (echelle < ECHELLE_MIN || echelle > ECHELLE_MAX) throw new Error('Cette distance donne une échelle impossible. Vérifie la valeur et les deux repères.');
  return echelle;
}

export function centreGroupement(impacts) {
  if (!impacts.length) return null;
  let sx = 0, sy = 0;
  for (const m of impacts) { sx += m.x; sy += m.y; }
  return { x: sx / impacts.length, y: sy / impacts.length };
}

// Plus grande distance entre deux impacts, de centre à centre.
export function dispersionMax(impacts) {
  let max = 0;
  for (let i = 0; i < impacts.length; i++) {
    for (let j = i + 1; j < impacts.length; j++) {
      const d = Math.hypot(impacts[i].x - impacts[j].x, impacts[i].y - impacts[j].y);
      if (d > max) max = d;
    }
  }
  return max;
}

// Distance moyenne des impacts au centre du groupement.
export function rayonMoyen(impacts) {
  const c = centreGroupement(impacts);
  if (!c) return 0;
  let s = 0;
  for (const m of impacts) s += Math.hypot(m.x - c.x, m.y - c.y);
  return s / impacts.length;
}

// Valeur d'un clic en millimètres à la distance de tir.
// unite : 'moa' (clic exprimé en minutes d'angle) ou 'mrad' (clic exprimé en milliradians).
export function mmParClic(valeurClic, unite, distanceM) {
  if (!(valeurClic > 0) || !(distanceM > 0)) return null;
  if (unite === 'mrad') return valeurClic * distanceM; // 1 mrad = 1 mm par mètre
  return valeurClic * MM_PAR_MOA_A_100M * distanceM / 100;
}

// Bilan complet d'une série, en millimètres.
// Convention de sortie : droiteMm > 0 = groupement à droite du centre de la cible ; hautMm > 0 = au-dessus.
export function bilanSerie(impacts, { mmParPixel = null, centreCible = null, clic = null, distanceM = null } = {}) {
  const n = impacts.length;
  const bilan = { tirs: n, echelleConnue: mmParPixel > 0, centreConnu: !!centreCible };
  if (!n) return bilan;
  const k = mmParPixel > 0 ? mmParPixel : 1;
  const c = centreGroupement(impacts);
  bilan.unite = mmParPixel > 0 ? 'mm' : 'px';
  bilan.dispersionMax = dispersionMax(impacts) * k;
  bilan.rayonMoyen = rayonMoyen(impacts) * k;
  bilan.centre = c;
  if (centreCible) {
    bilan.droite = (c.x - centreCible.x) * k;
    bilan.haut = (centreCible.y - c.y) * k;
    bilan.ecart = Math.hypot(bilan.droite, bilan.haut);
    if (mmParPixel > 0 && clic && distanceM > 0) {
      const mm = mmParClic(clic.valeur, clic.unite, distanceM);
      if (mm) {
        // On déplace le point moyen vers le centre : sens opposé à l'écart constaté.
        const h = Math.round(Math.abs(bilan.droite) / mm);
        const v = Math.round(Math.abs(bilan.haut) / mm);
        bilan.correction = {
          mmParClic: mm,
          horizontal: { clics: h, sens: h === 0 ? null : bilan.droite > 0 ? 'gauche' : 'droite' },
          vertical: { clics: v, sens: v === 0 ? null : bilan.haut > 0 ? 'bas' : 'haut' },
        };
      }
    }
  }
  return bilan;
}

// Impacts exprimés en millimètres autour du centre de la cible (x vers la droite, y vers le haut).
export function impactsEnMm(impacts, mmParPixel, centreCible) {
  if (!(mmParPixel > 0) || !centreCible) return null;
  return impacts.map((m, i) => ({
    ordre: i + 1,
    x: (m.x - centreCible.x) * mmParPixel,
    y: (centreCible.y - m.y) * mmParPixel,
    manuel: !!m.manuel,
  }));
}

export function arrondi(v, decimales = 1) {
  const p = 10 ** decimales;
  return Math.round(v * p) / p;
}

// Nombre écrit à la française (virgule décimale), sans dépendre des réglages du navigateur.
export function ecrireNombre(v, decimales = 1) {
  return arrondi(v, decimales).toFixed(decimales).replace('.', ',').replace('-', '−');
}

// Nombre tel que le tireur l'a réglé : « 25 », ou « 12,5 » s'il a des décimales.
export function ecrireReglage(v) {
  return String(v).replace('.', ',');
}

// Place une étiquette numérotée près de chaque impact sans que deux étiquettes se recouvrent :
// chacune part vers l'extérieur du groupement, puis celles qui se gênent s'écartent.
// rayon : distance voulue entre l'impact et son étiquette ; ecart : distance minimale entre deux étiquettes.
// cadre (facultatif) : { x0, y0, x1, y1 }, limites que le centre d'une étiquette ne franchit pas,
// pour qu'un numéro ne sorte jamais de l'image quand l'impact est près du bord.
// degagement (facultatif) : distance minimale entre une étiquette et n'importe quel impact, pour que les numéros
// se rangent autour d'un groupement serré sans cacher les impacts eux-mêmes.
export function placerEtiquettes(impacts, rayon, ecart, cadre = null, degagement = 0) {
  const n = impacts.length;
  if (!n) return [];
  const borner = cadre
    ? (p) => { p.x = Math.min(cadre.x1, Math.max(cadre.x0, p.x)); p.y = Math.min(cadre.y1, Math.max(cadre.y0, p.y)); }
    : () => {};
  const cx = impacts.reduce((a, m) => a + m.x, 0) / n, cy = impacts.reduce((a, m) => a + m.y, 0) / n;
  const pos = impacts.map((m, i) => {
    let dx = m.x - cx, dy = m.y - cy;
    const d = Math.hypot(dx, dy);
    if (d < 0.5) { const a = -Math.PI / 4 + i * 2.4; dx = Math.cos(a); dy = Math.sin(a); } else { dx /= d; dy /= d; }
    return { x: m.x + dx * rayon, y: m.y + dy * rayon };
  });
  pos.forEach(borner);
  // Contre un bord, une étiquette ne peut plus reculer : l'autre fait tout le chemin, d'où davantage de tours.
  for (let tour = 0; tour < (cadre || degagement ? 240 : 40); tour++) {
    let bouge = false;
    if (degagement) for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      let dx = pos[i].x - impacts[j].x, dy = pos[i].y - impacts[j].y;
      let d = Math.hypot(dx, dy);
      if (d >= degagement) continue;
      if (d < 0.01) { dx = pos[i].x - cx || 1; dy = pos[i].y - cy; d = Math.hypot(dx, dy); }
      const pousse = degagement - d + 0.01;
      pos[i].x += dx / d * pousse; pos[i].y += dy / d * pousse;
      borner(pos[i]);
      bouge = true;
    }
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      let dx = pos[i].x - pos[j].x, dy = pos[i].y - pos[j].y;
      let d = Math.hypot(dx, dy);
      if (d >= ecart) continue;
      if (d < 0.01) { const a = (i * 7 + j * 3) % 6; dx = Math.cos(a); dy = Math.sin(a); d = 1; }
      const pousse = (ecart - d) / 2 + 0.01;
      pos[i].x += dx / d * pousse; pos[i].y += dy / d * pousse;
      pos[j].x -= dx / d * pousse; pos[j].y -= dy / d * pousse;
      borner(pos[i]); borner(pos[j]);
      bouge = true;
    }
    if (!bouge) break;
  }
  return pos;
}

// Lit un nombre saisi au clavier, avec une virgule ou un point. Renvoie NaN si la saisie n'est pas un nombre.
export function lireNombre(texte) {
  const t = String(texte ?? '').trim().replace(/\s+/g, '').replace(',', '.');
  if (!/^[+-]?(\d+\.?\d*|\.\d+)$/.test(t)) return NaN;
  return Number(t);
}

// Phrase de correction de lunette, commune à la fiche et au texte pour le coach.
export function phraseCorrection(correction, distanceM) {
  if (!correction) return null;
  const part = (axe) => (axe.clics ? `${axe.clics} clic${axe.clics > 1 ? 's' : ''} vers ${axe.sens === 'haut' || axe.sens === 'bas' ? 'le ' + axe.sens : 'la ' + axe.sens}` : null);
  const parts = [part(correction.horizontal), part(correction.vertical)].filter(Boolean);
  const clic = ecrireNombre(correction.mmParClic, 2);
  return parts.length
    ? `Correction de lunette : ${parts.join(', ')}. Un clic vaut ${clic} mm à ${ecrireReglage(distanceM)} m.`
    : `Pas de correction : le groupement est centré à moins d'un demi-clic (${clic} mm par clic).`;
}

// Résumé en clair d'une série, prêt à être collé dans une conversation avec le coach.
export function texteSerie(serie) {
  const { impacts, reglages = {}, mmParPixel, centreCible } = serie;
  const b = bilanSerie(impacts, {
    mmParPixel, centreCible,
    clic: reglages.clicValeur > 0 ? { valeur: reglages.clicValeur, unite: reglages.clicUnite || 'moa' } : null,
    distanceM: reglages.distanceM,
  });
  const n = ecrireNombre;
  const lignes = [];
  const date = serie.date ? new Date(serie.date).toLocaleDateString('fr-FR') : '';
  lignes.push(`Série de tir${date ? ' du ' + date : ''}`);
  const contexte = [reglages.arme, reglages.calibre, reglages.distanceM ? ecrireReglage(reglages.distanceM) + ' m' : null].filter(Boolean);
  if (contexte.length) lignes.push(contexte.join(', '));
  lignes.push(`Tirs : ${b.tirs}`);
  if (b.tirs) {
    lignes.push(`Dispersion maximale : ${n(b.dispersionMax)} ${b.unite}`);
    lignes.push(`Rayon moyen : ${n(b.rayonMoyen)} ${b.unite}`);
    if (b.centreConnu) {
      const h = b.droite >= 0 ? 'à droite' : 'à gauche';
      const v = b.haut >= 0 ? 'en haut' : 'en bas';
      lignes.push(`Écart au centre : ${n(b.ecart)} ${b.unite}`);
      lignes.push(`Centre du groupement : ${n(Math.abs(b.droite))} ${b.unite} ${h}, ${n(Math.abs(b.haut))} ${b.unite} ${v}`);
    } else {
      lignes.push('Centre de la cible non pointé : écart au centre inconnu.');
    }
    if (!b.echelleConnue) lignes.push('Échelle non étalonnée : valeurs en pixels, pas en millimètres.');
    const correction = phraseCorrection(b.correction, reglages.distanceM);
    if (correction) lignes.push(correction);
    const mm = impactsEnMm(impacts, mmParPixel, centreCible);
    if (mm) {
      lignes.push('Impacts en mm depuis le centre (x vers la droite, y vers le haut), dans l\'ordre des tirs :');
      lignes.push(mm.map((p) => `${p.ordre}:(${n(p.x)} ; ${n(p.y)})${p.manuel ? '*' : ''}`).join(' '));
      if (mm.some((p) => p.manuel)) lignes.push('* impact ajouté à la main');
    }
  }
  if (serie.notes) lignes.push('Notes : ' + serie.notes);
  return lignes.join('\n');
}
