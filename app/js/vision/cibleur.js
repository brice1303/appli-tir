// Repérage automatique de la cible : trouve le visuel noir (le rond que l'on vise) dans une image.
// JavaScript pur : aucune dépendance au navigateur, pour tourner aussi dans le banc d'essai.
//
// Chaîne : réduction de l'image -> séparation sombre / clair -> taches sombres -> choix de la tache
// la plus ronde -> recherche fine du bord sur des rayons -> cercle ajusté -> échelle d'après la taille
// réelle du visuel.

export const CIBLEUR_DEFAUT = Object.freeze({
  coteReduit: 120,       // côté visé de l'image réduite, en px
  contrasteMin: 40,      // écart minimal entre le sombre et le clair de l'image, en niveaux de gris
  aireMin: 0.004,        // part minimale de l'image occupée par le visuel
  aireMax: 0.62,         // part maximale
  rondeurMin: 0.8,       // aire de la tache rapportée à celle de l'ellipse inscrite dans sa boîte
  allongementMax: 1.35,  // au-delà, la tache n'est pas un rond, même vu de travers
  rayons: 72,            // nombre de rayons pour la recherche fine du bord
  fenetre: 4,            // largeur (px) des deux moyennes comparées de part et d'autre du bord
  contrasteBord: 0.4,    // saut minimal au bord, en part de l'écart sombre / clair
  couvertureMin: 0.5,    // part minimale des rayons où le bord doit être trouvé
  confianceMin: 0.55,    // en dessous, la cible n'est pas déclarée trouvée
  ovaliteMax: 1.08,      // rapport des axes au-delà duquel la cible est vue trop de travers
  rayonMinPx: 14,        // visuel trop petit pour mesurer quoi que ce soit
  noirMin: 0.8,          // part minimale de pixels vraiment sombres dans le rond trouvé
});

function echec(raison, plus = {}) {
  return { trouve: false, raison, confiance: 0, ...plus };
}

function reduire(gris, w, h, k) {
  const w2 = Math.floor(w / k), h2 = Math.floor(h / k);
  const petit = new Float32Array(w2 * h2);
  const aire = k * k;
  for (let y = 0; y < h2; y++) {
    for (let x = 0; x < w2; x++) {
      let s = 0;
      for (let j = 0; j < k; j++) {
        const o = (y * k + j) * w + x * k;
        for (let i = 0; i < k; i++) s += gris[o + i];
      }
      petit[y * w2 + x] = s / aire;
    }
  }
  return { petit, w2, h2 };
}

function niveaux(petit) {
  const histo = new Uint32Array(256);
  for (let i = 0; i < petit.length; i++) histo[petit[i] > 255 ? 255 : petit[i] < 0 ? 0 : petit[i] | 0]++;
  const n = petit.length;
  let cumul = 0, sombre = 0, clair = 255, vuSombre = false;
  for (let v = 0; v < 256; v++) {
    cumul += histo[v];
    // Niveaux extrêmes, à l'abri de quelques pixels isolés : le visuel peut n'occuper qu'une faible part de l'image.
    if (!vuSombre && cumul >= n * 0.005) { sombre = v; vuSombre = true; }
    if (cumul >= n * 0.99) { clair = v; break; }
  }
  // Seuil d'Otsu : celui qui sépare le mieux deux populations.
  let somme = 0;
  for (let v = 0; v < 256; v++) somme += v * histo[v];
  let n0 = 0, s0 = 0, meilleur = -1, otsu = (sombre + clair) / 2;
  for (let v = 0; v < 255; v++) {
    n0 += histo[v]; s0 += v * histo[v];
    const n1 = n - n0;
    if (!n0 || !n1) continue;
    const ecart = s0 / n0 - (somme - s0) / n1;
    const variance = n0 * n1 * ecart * ecart;
    if (variance > meilleur) { meilleur = variance; otsu = v + 0.5; }
  }
  return { sombre, clair, otsu };
}

// Taches sombres de l'image réduite, par remplissage de proche en proche.
function taches(petit, w2, h2, seuil) {
  const vu = new Uint8Array(w2 * h2);
  const pile = new Int32Array(w2 * h2);
  const liste = [];
  for (let depart = 0; depart < petit.length; depart++) {
    if (vu[depart] || petit[depart] > seuil) continue;
    let haut = 0, aire = 0, sx = 0, sy = 0, x0 = w2, x1 = -1, y0 = h2, y1 = -1;
    pile[haut++] = depart; vu[depart] = 1;
    while (haut) {
      const i = pile[--haut];
      const x = i % w2, y = (i - x) / w2;
      aire++; sx += x; sy += y;
      if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      if (x > 0 && !vu[i - 1] && petit[i - 1] <= seuil) { vu[i - 1] = 1; pile[haut++] = i - 1; }
      if (x < w2 - 1 && !vu[i + 1] && petit[i + 1] <= seuil) { vu[i + 1] = 1; pile[haut++] = i + 1; }
      if (y > 0 && !vu[i - w2] && petit[i - w2] <= seuil) { vu[i - w2] = 1; pile[haut++] = i - w2; }
      if (y < h2 - 1 && !vu[i + w2] && petit[i + w2] <= seuil) { vu[i + w2] = 1; pile[haut++] = i + w2; }
    }
    liste.push({ aire, x: sx / aire, y: sy / aire, x0, x1, y0, y1 });
  }
  return liste;
}

// Cercle passant au plus près d'un nuage de points (moindres carrés algébriques).
export function ajusterCercle(points) {
  const n = points.length;
  if (n < 3) return null;
  let mx = 0, my = 0;
  for (const p of points) { mx += p.x; my += p.y; }
  mx /= n; my /= n;
  let suu = 0, svv = 0, suv = 0, suuu = 0, svvv = 0, suvv = 0, svuu = 0;
  for (const p of points) {
    const u = p.x - mx, v = p.y - my;
    suu += u * u; svv += v * v; suv += u * v;
    suuu += u * u * u; svvv += v * v * v; suvv += u * v * v; svuu += v * u * u;
  }
  const det = suu * svv - suv * suv;
  if (Math.abs(det) < 1e-9) return null;
  const a = (suuu + suvv) / 2, b = (svvv + svuu) / 2;
  const uc = (a * svv - b * suv) / det, vc = (b * suu - a * suv) / det;
  return { x: mx + uc, y: my + vc, rayon: Math.sqrt(uc * uc + vc * vc + (suu + svv) / n) };
}

function mediane(valeurs) {
  const t = Float64Array.from(valeurs).sort();
  return t.length ? t[t.length >> 1] : 0;
}

// Recherche fine : sur chaque rayon, l'endroit où l'image passe le plus nettement du sombre au clair.
function bordSurRayons(gris, w, h, cx, cy, r, saut, p) {
  const points = [];
  const F = p.fenetre;
  const debut = Math.max(F + 1, r * 0.75 - 4), fin = r * 1.3 + 4;
  for (let i = 0; i < p.rayons; i++) {
    const angle = (i / p.rayons) * Math.PI * 2;
    const ca = Math.cos(angle), sa = Math.sin(angle);
    let meilleur = 0, ou = -1;
    for (let s = debut; s <= fin; s += 0.5) {
      const xe = cx + ca * (s + F), ye = cy + sa * (s + F);
      if (xe < 0 || ye < 0 || xe > w - 1 || ye > h - 1) break;
      let ext = 0, int = 0;
      for (let j = 1; j <= F; j++) {
        ext += gris[Math.round(cy + sa * (s + j)) * w + Math.round(cx + ca * (s + j))];
        int += gris[Math.round(cy + sa * (s - j)) * w + Math.round(cx + ca * (s - j))];
      }
      const g = (ext - int) / F;
      if (g > meilleur) { meilleur = g; ou = s; }
    }
    if (ou > 0 && meilleur >= saut) points.push({ x: cx + ca * ou, y: cy + sa * ou });
  }
  return points;
}

// Trouve le visuel noir. gris : niveaux de gris, une valeur par pixel, ligne par ligne.
// Sortie : { trouve, x, y, rayon, confiance, ovalite, couverture, residu } ou { trouve: false, raison }.
// Raisons : 'contraste' (image trop terne), 'introuvable', 'coupee' (le rond sort de l'image), 'taille' (trop petit ou trop gros, indécidable),
// 'petite' (rond trop petit), 'de-travers' (rond vu en ovale), 'floue' (bord trop incertain).
export function trouverVisuel(gris, w, h, options = {}) {
  const p = { ...CIBLEUR_DEFAUT, ...options };
  const k = Math.max(1, Math.floor(Math.min(w, h) / p.coteReduit));
  const { petit, w2, h2 } = reduire(gris, w, h, k);
  const { sombre, clair, otsu } = niveaux(petit);
  const ecart = clair - sombre;
  if (ecart < p.contrasteMin) return echec('contraste');

  // Plusieurs seuils : si le fond derrière le carton est sombre lui aussi, un seuil plus bas détache le visuel.
  const seuils = [otsu, sombre + 0.35 * ecart, sombre + 0.2 * ecart];
  let choix = null, coupee = false, petite = false, grande = false;
  for (const seuil of seuils) {
    for (const t of taches(petit, w2, h2, seuil)) {
      const part = t.aire / (w2 * h2);
      if (part > p.aireMax) { grande = true; continue; }   // une tache sombre qui remplit l'image : cible trop près, ou scène sombre
      const bw = t.x1 - t.x0 + 1, bh = t.y1 - t.y0 + 1;
      const allongement = Math.max(bw, bh) / Math.min(bw, bh);
      const rondeur = t.aire / (Math.PI / 4 * bw * bh);
      const auBord = t.x0 <= 0 || t.y0 <= 0 || t.x1 >= w2 - 1 || t.y1 >= h2 - 1;
      if (auBord) {
        // Un grand rond coupé par le bord : la cible sort du cadre.
        if (part >= p.aireMin * 3 && rondeur > 0.55 && allongement < 2.2) coupee = true;
        continue;
      }
      if (rondeur < p.rondeurMin || allongement > p.allongementMax) continue;
      if (part < p.aireMin) { if (t.aire >= 6) petite = true; continue; }
      const note = Math.min(1.05, rondeur) * Math.sqrt(part) / allongement;
      if (!choix || note > choix.note) choix = { ...t, note, bw, bh };
    }
    if (choix) break;
  }
  // Une grande tache sombre et de petits ronds : soit la cible est toute petite devant un fond sombre, soit elle est
  // trop près et ce sont des impacts. On ne tranche pas : la raison « taille » donne une consigne qui couvre les deux.
  if (!choix) return echec(coupee ? 'coupee' : grande && petite ? 'taille' : grande ? 'coupee' : petite ? 'petite' : 'introuvable');

  // Affinage en pleine définition, en deux passes.
  let cx = (choix.x + 0.5) * k, cy = (choix.y + 0.5) * k, r = Math.sqrt(choix.bw * choix.bh) / 2 * k;
  let points = [], residu = Infinity;
  for (let passe = 0; passe < 2; passe++) {
    points = bordSurRayons(gris, w, h, cx, cy, r, p.contrasteBord * ecart, p);
    if (points.length < p.rayons * p.couvertureMin) {
      return echec(cx - r < 2 || cy - r < 2 || cx + r > w - 3 || cy + r > h - 3 ? 'coupee' : 'floue');
    }
    let cercle = ajusterCercle(points);
    if (!cercle) return echec('floue');
    // Les points aberrants (un impact à cheval sur le bord, un reflet) sont écartés, puis le cercle est refait.
    const ecarts = points.map((q) => Math.abs(Math.hypot(q.x - cercle.x, q.y - cercle.y) - cercle.rayon));
    const limite = Math.max(1.5, 2.5 * mediane(ecarts));
    const gardes = points.filter((_, i) => ecarts[i] <= limite);
    if (gardes.length >= 8 && gardes.length < points.length) {
      const refait = ajusterCercle(gardes);
      if (refait) { cercle = refait; points = gardes; }
    }
    let s = 0;
    for (const q of points) { const e = Math.hypot(q.x - cercle.x, q.y - cercle.y) - cercle.rayon; s += e * e; }
    residu = Math.sqrt(s / points.length);
    cx = cercle.x; cy = cercle.y; r = cercle.rayon;
  }
  if (!(r >= p.rayonMinPx)) return echec('petite');

  // Le rond doit être plein : de très fins traits de zone serrés, vus de loin, font une tache grise
  // qui ressemble à un visuel. Dans un vrai visuel, presque tous les pixels sont sombres.
  const milieu = (sombre + clair) / 2, rInt = r * 0.88, x0 = Math.max(0, Math.ceil(cx - rInt)), x1 = Math.min(w - 1, Math.floor(cx + rInt));
  let dedans = 0, noirs = 0;
  for (let y = Math.max(0, Math.ceil(cy - rInt)); y <= Math.min(h - 1, Math.floor(cy + rInt)); y++) {
    for (let x = x0; x <= x1; x++) {
      if ((x - cx) * (x - cx) + (y - cy) * (y - cy) > rInt * rInt) continue;
      dedans++;
      if (gris[y * w + x] <= milieu) noirs++;
    }
  }
  if (!dedans || noirs / dedans < p.noirMin) return echec('introuvable');

  // Ovalité : amplitude de la déformation en ovale du bord (deux bosses par tour), ajustée sur les points trouvés.
  // Cette mesure ne dépend pas des rayons manquants, à la différence d'une simple dispersion des points.
  let scc = 0, sss = 0, scs = 0, scd = 0, ssd = 0;
  for (const q of points) {
    const u = q.x - cx, v = q.y - cy, d = Math.hypot(u, v);
    const c2 = (u * u - v * v) / (d * d), s2 = 2 * u * v / (d * d);
    scc += c2 * c2; sss += s2 * s2; scs += c2 * s2; scd += c2 * (d - r); ssd += s2 * (d - r);
  }
  const det2 = scc * sss - scs * scs;
  const amplitude = det2 > 1e-9 ? Math.hypot((scd * sss - ssd * scs) / det2, (ssd * scc - scd * scs) / det2) : r;
  const ovalite = amplitude < r ? (r + amplitude) / (r - amplitude) : Infinity;
  // Le rond noir est entouré de carton clair. Si c'est encore sombre juste au-delà du cercle trouvé, ce cercle n'est
  // qu'une zone intérieure bordée d'un trait clair : la cible est trop près, le vrai rond sort du cadre.
  {
    let vus = 0, clairs = 0;
    const debut = Math.max(3, 0.04 * r), fin = Math.max(8, 0.12 * r), bande = new Float64Array(6);
    for (let k = 0; k < 36; k++) {
      const th = 2 * Math.PI * k / 36; let n = 0;
      for (let j = 0; j < 6; j++) {       // six points sur une bande juste au-delà du bord ; un trait d'anneau fin n'y pèse pas
        const d = debut + (fin - debut) * j / 5, x = Math.round(cx + (r + d) * Math.cos(th)), y = Math.round(cy + (r + d) * Math.sin(th));
        if (x >= 0 && y >= 0 && x < w && y < h) bande[n++] = gris[y * w + x];
      }
      if (n === 6) { vus++; if (mediane(Array.from(bande)) >= sombre + 0.45 * ecart) clairs++; }
    }
    if (vus >= 12 && clairs < 0.5 * vus) return echec('coupee');
  }
  const couverture = points.length / p.rayons;
  const confiance = couverture * Math.max(0, 1 - residu / (0.06 * r));
  const sortie = { x: cx, y: cy, rayon: r, confiance, ovalite, couverture, residu };
  if (ovalite > p.ovaliteMax) return echec('de-travers', sortie);
  // Un bord qui colle mal à un cercle alors que le rond est nettement ovale : la cible est vue de biais, la photo n'est pas floue.
  if (confiance < p.confianceMin) return echec(ovalite > 1.05 ? 'de-travers' : 'floue', sortie);
  return { trouve: true, ...sortie };
}

// Plus grand diamètre de zone d'un modèle de cible, en millimètres.
export function diametreCible(modele) {
  let max = modele.visuel_mm || 0;
  for (const z of modele.zones || []) if (z.diametre_mm > max) max = z.diametre_mm;
  return max;
}

// Géométrie complète à partir d'un cercle (trouvé ou placé à la main) et du modèle de cible.
export function geometrie(cercle, modele) {
  const mmParPixel = modele.visuel_mm / 2 / cercle.rayon;
  return { x: cercle.x, y: cercle.y, rayon: cercle.rayon, mmParPixel, rayonCible: diametreCible(modele) / 2 / mmParPixel };
}

// Trouve la cible et donne son centre, son échelle et son rayon utile.
// modele : { visuel_mm, zones: [{ valeur, diametre_mm }] } tel que dans le catalogue.
export function trouver(gris, w, h, modele, options = {}) {
  if (!modele || !(modele.visuel_mm > 0)) return echec('sans-visuel');
  const v = trouverVisuel(gris, w, h, options);
  if (!v.trouve) return v;
  return { ...v, ...geometrie(v, modele) };
}
