// Analyse d'une photo de cible : met la photo à plat (une « planche » en millimètres), puis propose les impacts.
// JavaScript pur : aucune dépendance au navigateur, pour tourner aussi dans les tests.
//
// Ce module PROPOSE. Il voit un trou qui laisse paraître une autre teinte que le carton : fond clair ou brun derrière le noir,
// trou sombre sur le beige, et trou nettement plus sombre que l'encre du rond noir (rien derrière le carton, mousse, ombre).
// Quand le carton laisse voir du sombre derrière ses trous, chaque trou a un « noyau » : l'endroit, plus noir que l'encre, où la
// balle a traversé. Les trous se comptent et se placent alors d'après ces noyaux, et non d'après le carton déchiré autour d'eux.
// Il ne voit pas un trou de la même teinte que l'encre, et sépare mal des trous qui se chevauchent : ceux-là sont marqués
// « douteux » ou laissés au tireur, qui corrige du doigt.
import { diametreCible, geometrie } from './cibleur.js';
import { redresser, REDRESSEUR_DEFAUT } from './redresseur.js';

export const PHOTO_DEFAUT = Object.freeze({
  mmParPixel: 0.4,        // définition de la planche
  margeMm: 6,             // marge autour de la dernière zone
  ecartNoir: 0.2,         // dans le noir : plus clair que le fond de cette part de l'écart sombre / clair
  ecartChaud: 0.1,        // dans le noir : plus « chaud » (rouge moins bleu) que le fond, même unité
  sombrePart: 0.6,        // dans le noir : un trou plus sombre que l'encre, au plus cette part du gris de l'encre autour de lui…
  sombreMin: 14,          // …et d'au moins cet écart, en niveaux de gris : en dessous, c'est le grain de la photo
                          // (photos réelles du 30 décembre 2026 : de 0,45 à 0,62 le compte bouge peu ; à 0,7, une ombre portée fait de faux impacts)
  ecartClairSombre: 0.22, // sur le clair : plus sombre que le fond
  ecartClairClair: 0.16,  // sur le clair : plus clair que le fond
  bandeMm: 1.2,           // bande ignorée de part et d'autre du bord du rond noir
  mailleMm: 8,            // pas de la grille du fond
  fenetreMm: 40,          // fenêtre d'estimation du fond
  trouParDefautMm: 5.6,   // diamètre de trou supposé quand ni le calibre ni les taches ne le disent
  amasMax: 15,            // nombre maximal d'impacts proposés dans une même tache
  partTrou: 0.75,         // part de l'aire d'une tache comptée pour estimer le nombre de trous qu'elle réunit
  tailleEcartMax: 1.4,    // rapport entre la taille des trous mesurée et la taille indiquée au-delà duquel l'écran invite à vérifier
  rondAllonge: 1.15,      // une tache moins de 15 % plus longue que large…
  rondInscrit: 0.85,      // …dont le plus grand cercle inscrit fait au moins 85 % de son diamètre moyen est ronde : un seul trou
  doubleLongueur: 1.27,   // longueur d'un trou, en trous seuls, à partir de laquelle il peut être compté pour deux
  doubleLongueurMax: 2.15, // au-delà de deux trous bout à bout, ce n'est plus un doublé
  doubleLargeurMin: 0.7,  // largeur minimale : plus fin, c'est une trace ou une déchirure, pas deux balles
  doubleLargeur: 1.2,     // largeur maximale : au-delà, c'est un amas
  doubleSurface: [0.8, 1.35], // surface admise, en part de la surface attendue pour deux ronds décalés de cette longueur
  // Noyau d'un trou : la partie plus sombre que l'encre, là où la balle a traversé. Le carton déchiré autour, plus clair, n'en fait pas partie.
  sombreFermeMm: 0.8,     // bouche, dans le sombre, les jours plus étroits que deux fois cela (fond perforé ou tramé vu à travers le trou)
  noyauMoyen: 0.2,        // « ni sombre ni clair » : moins clair que l'encre plus cette part de l'écart sombre / clair (brun, gris moyen)
  noyauPartMasque: 0.12,  // le carton est « à fond sombre » si le sombre fait au moins cette part de ce que l'analyse retient dans le noir…
  noyauPartSombre: 0.7,   // …au moins cette part de ce qui n'y est pas du carton clair, et s'il est au cœur des taches plutôt que sur leur bord
  noyauOuvertureMm: 0.8,  // ce qui est plus fin que deux fois cela n'est pas un noyau (fibre, fente)
  noyauInscritMm: 2.2,    // plus petit cercle admis dans un noyau…
  noyauInscritPart: 0.3,  // …et sa part de la taille du trou
  noyauAirePart: 0.15,    // surface minimale d'un noyau, en part de la surface d'un trou
  noyauTrouMax: 1.5,      // calibre inconnu : pour ces seuils, le trou ne vaut pas plus que cette part du diamètre habituel des noyaux
  noyauMarge: 1.1,        // une seule balle n'étale pas son noyau plus qu'un rond plein de son calibre, à cette marge près…
  noyauEtale: 1.55,       // …ni plus que cette part de l'étalement habituel des noyaux de ce carton
  noyauPointsMax: 1500,   // points gardés par noyau pour le calcul (un point sur n au-delà)
  noyauRondeur: 0.7,      // un noyau seul moins rond que cela (cercle inscrit / diamètre moyen) est à vérifier : croissant d'ombre, déchirure
  noyauRond: 0.78,        // à partir de là, et s'il n'est pas allongé, c'est un rond : un seul trou (un rond parfait est mesuré de 0,84 à 0,95)…
  noyauGroupe: 1.5,       // …sauf s'il dépasse de cette part le diamètre d'un trou seul : c'est alors un groupement serré
  trouMaxMm: 11.5,        // le plus gros trou qu'une balle fasse (.45) : au-delà, un rond n'est pas un trou seul
  lambeauPart: 0.5,       // une tache claire sans noyau, à moins de cette part d'un trou d'un noyau, est du carton déchiré…
  lambeauSombre: 0.05,    // …si elle n'a presque rien de sombre à elle
});

// Met la photo à plat. rgba, w, h : la photo ; T : transformation du redresseur. Rend une image carrée centrée sur la cible.
export function planche(rgba, w, h, T, modele, options = {}) {
  const p = { ...PHOTO_DEFAUT, ...options };
  const demiMm = diametreCible(modele) / 2 + p.margeMm, q = p.mmParPixel, cote = 2 * Math.round(demiMm / q);
  const sortie = new Uint8ClampedArray(cote * cote * 4), dehors = new Uint8Array(cote * cote), m = T.inverse;
  for (let j = 0; j < cote; j++) {
    const Y = (j + 0.5 - cote / 2) * q;
    for (let i = 0; i < cote; i++) {
      const X = (i + 0.5 - cote / 2) * q, d = m[6] * X + m[7] * Y + m[8];
      const x = T.cx + T.rayon * (m[0] * X + m[1] * Y + m[2]) / d, y = T.cy + T.rayon * (m[3] * X + m[4] * Y + m[5]) / d, o = (j * cote + i) * 4;
      sortie[o + 3] = 255;
      if (!(x >= 0 && y >= 0 && x <= w - 1.001 && y <= h - 1.001)) { dehors[j * cote + i] = 1; sortie[o] = sortie[o + 1] = sortie[o + 2] = 128; continue; }
      const x0 = x | 0, y0 = y | 0, fx = x - x0, fy = y - y0, a = (y0 * w + x0) * 4, b = a + 4, c = a + w * 4, e = c + 4;
      const k00 = (1 - fx) * (1 - fy), k10 = fx * (1 - fy), k01 = (1 - fx) * fy, k11 = fx * fy;
      sortie[o] = rgba[a] * k00 + rgba[b] * k10 + rgba[c] * k01 + rgba[e] * k11;
      sortie[o + 1] = rgba[a + 1] * k00 + rgba[b + 1] * k10 + rgba[c + 1] * k01 + rgba[e + 1] * k11;
      sortie[o + 2] = rgba[a + 2] * k00 + rgba[b + 2] * k10 + rgba[c + 2] * k01 + rgba[e + 2] * k11;
    }
  }
  return { rgba: sortie, cote, q, demiMm, dehors };
}

function centile(valeurs, n, part) {
  if (!n) return NaN;
  const t = valeurs.subarray(0, n).slice().sort();
  return t[Math.min(n - 1, Math.max(0, Math.round(part * (n - 1))))];
}

// Distance de chanfrein (3 pour un pas droit, 4 pour un pas en biais) de chaque pixel « dedans » au plus proche pixel « dehors ».
function distance(masque, w, h) {
  const d = new Uint16Array(w * h), GRAND = 60000;
  for (let i = 0; i < w * h; i++) d[i] = masque[i] ? GRAND : 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x; if (!d[i]) continue;
    let v = d[i];
    if (x > 0) v = Math.min(v, d[i - 1] + 3); else v = Math.min(v, 3);
    if (y > 0) { v = Math.min(v, d[i - w] + 3); if (x > 0) v = Math.min(v, d[i - w - 1] + 4); if (x < w - 1) v = Math.min(v, d[i - w + 1] + 4); } else v = Math.min(v, 3);
    d[i] = v;
  }
  for (let y = h - 1; y >= 0; y--) for (let x = w - 1; x >= 0; x--) {
    const i = y * w + x; if (!d[i]) continue;
    let v = d[i];
    if (x < w - 1) v = Math.min(v, d[i + 1] + 3); else v = Math.min(v, 3);
    if (y < h - 1) { v = Math.min(v, d[i + w] + 3); if (x < w - 1) v = Math.min(v, d[i + w + 1] + 4); if (x > 0) v = Math.min(v, d[i + w - 1] + 4); } else v = Math.min(v, 3);
    d[i] = v;
  }
  return d;
}

// Ouverture : retire tout ce qui est plus fin que 2 × rayon (traits d'anneaux, chiffres, coups de feutre).
function ouvrir(masque, w, h, rayonPx) {
  const dedans = distance(masque, w, h), noyau = new Uint8Array(w * h), inverse = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) { noyau[i] = dedans[i] > 3 * rayonPx ? 1 : 0; inverse[i] = noyau[i] ? 0 : 1; }
  const vers = distance(inverse, w, h), sortie = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) sortie[i] = masque[i] && vers[i] <= 3 * rayonPx ? 1 : 0;
  return sortie;
}

// Fermeture : bouche les jours plus étroits que 2 × rayon, sans grossir le masque. « permis » borne la zone où l'on peut boucher.
// Rend le masque bouché, ou null s'il n'y avait rien à boucher.
function fermer(masque, permis, w, h, rayonPx) {
  const inverse = new Uint8Array(w * h); let plein = 0;
  for (let i = 0; i < w * h; i++) { inverse[i] = masque[i] ? 0 : 1; plein += masque[i]; }
  if (!plein) return null;
  const loin = distance(inverse, w, h), gros = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) gros[i] = masque[i] || (permis[i] && loin[i] <= 3 * rayonPx) ? 1 : 0;
  const dedans = distance(gros, w, h), sortie = new Uint8Array(w * h); let ajout = 0;
  for (let i = 0; i < w * h; i++) { if (masque[i]) sortie[i] = 1; else if (gros[i] && dedans[i] > 3 * rayonPx) { sortie[i] = 1; ajout++; } }
  return ajout ? sortie : null;
}

// Répartit des points (x0, y0, x1, y1…) en k groupes serrés autour de leur centre. Départ fixe, donc résultat répétable : le point
// le plus loin du centre de gravité, puis chaque fois le point le plus loin des centres déjà pris. Rend les centres et
// l'étalement : la distance quadratique moyenne des points à leur centre (un rond plein de diamètre d s'étale de d / √8).
export function grappes(pts, k) {
  const n = pts.length >> 1; let mx = 0, my = 0;
  if (!n) return { centres: [], etalement: 0 };
  for (let i = 0; i < n; i++) { mx += pts[2 * i]; my += pts[2 * i + 1]; }
  mx /= n; my /= n;
  const C = [];
  if (k <= 1 || n < 2) C.push([mx, my]);
  else {
    const d = new Float64Array(n).fill(Infinity); let ou = 0, max = -1;
    for (let i = 0; i < n; i++) { const v = (pts[2 * i] - mx) ** 2 + (pts[2 * i + 1] - my) ** 2; if (v > max) { max = v; ou = i; } }
    for (let j = 0; j < Math.min(k, n); j++) {
      C.push([pts[2 * ou], pts[2 * ou + 1]]); max = -1;
      for (let i = 0; i < n; i++) { const v = (pts[2 * i] - C[j][0]) ** 2 + (pts[2 * i + 1] - C[j][1]) ** 2; if (v < d[i]) d[i] = v; if (d[i] > max) { max = d[i]; ou = i; } }
    }
  }
  const groupe = new Int32Array(n);
  for (let tour = 0; tour < 40; tour++) {
    let change = 0; const S = C.map(() => [0, 0, 0]);
    for (let i = 0; i < n; i++) {
      let b = 0, bd = Infinity;
      for (let j = 0; j < C.length; j++) { const v = (pts[2 * i] - C[j][0]) ** 2 + (pts[2 * i + 1] - C[j][1]) ** 2; if (v < bd) { bd = v; b = j; } }
      if (groupe[i] !== b) { groupe[i] = b; change++; }
      S[b][0] += pts[2 * i]; S[b][1] += pts[2 * i + 1]; S[b][2]++;
    }
    for (let j = 0; j < C.length; j++) if (S[j][2]) C[j] = [S[j][0] / S[j][2], S[j][1] / S[j][2]];
    if (!change && tour) break;
  }
  let s2 = 0;
  for (let i = 0; i < n; i++) s2 += (pts[2 * i] - C[groupe[i]][0]) ** 2 + (pts[2 * i + 1] - C[groupe[i]][1]) ** 2;
  return { centres: C, etalement: Math.sqrt(s2 / Math.max(1, n)) };
}

function taches(masque, w, h) {
  const vu = new Uint8Array(w * h), pile = new Int32Array(w * h), sortie = [];
  for (let depart = 0; depart < w * h; depart++) {
    if (!masque[depart] || vu[depart]) continue;
    let n = 0, sx = 0, sy = 0, x0 = w, y0 = h, x1 = 0, y1 = 0, haut = 0;
    const pixels = [];
    pile[haut++] = depart; vu[depart] = 1;
    while (haut) {
      const i = pile[--haut], x = i % w, y = (i - x) / w;
      n++; sx += x; sy += y; pixels.push(i);
      if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      if (x > 0 && masque[i - 1] && !vu[i - 1]) { vu[i - 1] = 1; pile[haut++] = i - 1; }
      if (x < w - 1 && masque[i + 1] && !vu[i + 1]) { vu[i + 1] = 1; pile[haut++] = i + 1; }
      if (y > 0 && masque[i - w] && !vu[i - w]) { vu[i - w] = 1; pile[haut++] = i - w; }
      if (y < h - 1 && masque[i + w] && !vu[i + w]) { vu[i + w] = 1; pile[haut++] = i + w; }
    }
    const bw = x1 - x0 + 1, bh = y1 - y0 + 1;
    // Longueur et largeur de la tache, d'après la dispersion de ses points : pour un rond plein, les deux valent son diamètre.
    let sxx = 0, syy = 0, sxy = 0; const mx = sx / n, my = sy / n;
    for (const i of pixels) { const dx = (i % w) - mx, dy = ((i - (i % w)) / w) - my; sxx += dx * dx; syy += dy * dy; sxy += dx * dy; }
    sxx /= n; syy /= n; sxy /= n;
    const demiSomme = (sxx + syy) / 2, ecart = Math.sqrt(((sxx - syy) / 2) ** 2 + sxy * sxy), angle = 0.5 * Math.atan2(2 * sxy, sxx - syy);
    sortie.push({ aire: n, x: mx, y: my, x0, y0, x1, y1, bw, bh, plein: n / (Math.PI / 4 * bw * bh), allonge: Math.max(bw, bh) / Math.min(bw, bh), pixels,
      longueur: 4 * Math.sqrt(demiSomme + ecart) + 1, largeur: 4 * Math.sqrt(Math.max(0, demiSomme - ecart)) + 1, axe: [Math.cos(angle), Math.sin(angle)] });
  }
  return sortie;
}

// Fond local d'une famille de pixels (le noir, ou le clair), sur une grille : la teinte que le carton devrait avoir là.
function fond(gris, cote, q, famille, laquelle, part, p) {
  const maille = Math.max(4, Math.round(p.mailleMm / q)), n = Math.ceil(cote / maille) + 1, demi = Math.round(p.fenetreMm / q / 2), pas = 3;
  const grille = new Float32Array(n * n).fill(NaN), tampon = new Uint8Array(Math.ceil((2 * demi / pas + 1) ** 2));
  for (let gj = 0; gj < n; gj++) for (let gi = 0; gi < n; gi++) {
    const cx = gi * maille, cy = gj * maille; let k = 0;
    for (let y = Math.max(0, cy - demi); y <= Math.min(cote - 1, cy + demi); y += pas) for (let x = Math.max(0, cx - demi); x <= Math.min(cote - 1, cx + demi); x += pas) {
      if (famille[y * cote + x] === laquelle) tampon[k++] = gris[y * cote + x];
    }
    if (k >= 40) grille[gj * n + gi] = centile(tampon, k, part);
  }
  return (x, y) => {
    const u = x / maille, v = y / maille, i = Math.min(n - 2, u | 0), j = Math.min(n - 2, v | 0), fx = u - i, fy = v - j;
    const a = grille[j * n + i], b = grille[j * n + i + 1], c = grille[(j + 1) * n + i], d = grille[(j + 1) * n + i + 1];
    let s = 0, t = 0;
    if (a === a) { s += a * (1 - fx) * (1 - fy); t += (1 - fx) * (1 - fy); }
    if (b === b) { s += b * fx * (1 - fy); t += fx * (1 - fy); }
    if (c === c) { s += c * (1 - fx) * fy; t += (1 - fx) * fy; }
    if (d === d) { s += d * fx * fy; t += fx * fy; }
    return t > 0.05 ? s / t : NaN;
  };
}

// Propose les impacts sur une planche. Rend { impacts: [{ x, y, doute }] en mm depuis le centre (y vers le bas), infos, aide }.
export function proposer(pl, modele, options = {}) {
  const p = { ...PHOTO_DEFAUT, ...options }, { rgba, cote, q, dehors } = pl, N = cote * cote;
  const rv = modele.visuel_mm / 2, rc = diametreCible(modele) / 2 - 1, c0 = cote / 2;
  const gris = new Uint8Array(N), vif = new Uint8Array(N), chaud = new Uint8Array(N), orange = new Uint8Array(N), rayon = new Float32Array(N);
  for (let i = 0, o = 0; i < N; i++, o += 4) {
    gris[i] = (rgba[o] * 77 + rgba[o + 1] * 150 + rgba[o + 2] * 29) >> 8;
    vif[i] = Math.max(rgba[o], rgba[o + 1], rgba[o + 2]);
    chaud[i] = Math.max(0, Math.min(255, rgba[o] - rgba[o + 2] + 128));   // rouge moins bleu : un fond brun ou du bois derrière le trou
    orange[i] = rgba[o] > 140 && rgba[o] - rgba[o + 1] > 80 && rgba[o] - rgba[o + 2] > 80 ? 1 : 0;
    const x = (i % cote) + 0.5 - c0, y = ((i / cote) | 0) + 0.5 - c0;
    rayon[i] = Math.hypot(x, y) * q;
  }
  // Pastille de couleur vive collée au centre : repérée par sa couleur, puis traitée comme un fond à part.
  let pastille = null;
  {
    const m = new Uint8Array(N); let aire = 0;
    for (let i = 0; i < N; i++) if (orange[i] && rayon[i] < 0.75 * rv) { m[i] = 1; aire++; }
    if (aire * q * q > 150) {
      const net = ouvrir(m, cote, cote, 2); let x0 = cote, y0 = cote, x1 = 0, y1 = 0, n = 0;
      for (let i = 0; i < N; i++) if (net[i]) { const x = i % cote, y = (i / cote) | 0; n++; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
      if (n * q * q > 150) {
        const cx = (x0 + x1 + 1) / 2, cy = (y0 + y1 + 1) / 2, d = new Float32Array(n); let k = 0;
        for (let i = 0; i < N; i++) if (net[i]) d[k++] = Math.hypot((i % cote) + 0.5 - cx, ((i / cote) | 0) + 0.5 - cy);
        d.sort();
        const r = d[Math.round(0.97 * (n - 1))];
        // Une vraie pastille est à peu près pleine : sinon ce sont des traces de feutre, pas une pastille.
        if (n > 0.45 * Math.PI * r * r && Math.max(x1 - x0, y1 - y0) < 1.5 * Math.min(x1 - x0, y1 - y0)) pastille = { x: cx, y: cy, r };
      }
    }
  }
  // Familles : 1 = noir, 2 = clair, 3 = pastille, 0 = ignoré (bord du rond, bord de la pastille, hors photo, hors cible).
  const famille = new Uint8Array(N), bande = p.bandeMm;
  for (let i = 0; i < N; i++) {
    if (dehors[i] || rayon[i] > rc) continue;
    if (pastille) {
      const d = Math.hypot((i % cote) + 0.5 - pastille.x, ((i / cote) | 0) + 0.5 - pastille.y) - pastille.r;
      if (d < -1 / q) { famille[i] = 3; continue; }
      if (d < 1.2 / q) continue;
    }
    if (rayon[i] < rv - bande) famille[i] = 1; else if (rayon[i] > rv + bande) famille[i] = 2;
  }
  const echN = new Uint8Array(4000), echC = new Uint8Array(4000); let kn = 0, kc = 0;
  for (let i = 0; i < N; i += 97) { if (famille[i] === 1 && kn < 4000) echN[kn++] = gris[i]; else if (famille[i] === 2 && kc < 4000 && rayon[i] < 1.7 * rv) echC[kc++] = gris[i]; }
  // Cible dont le rond noir va jusqu'à la dernière zone (pistolet vitesse) : aucune zone claire dedans. Le clair se lit alors
  // sur le carton, dans la marge juste autour du rond. Sans cela, l'écart sombre / clair n'existe pas et rien n'est proposé.
  if (!kc) for (let i = 0; i < N && kc < 4000; i += 7) if (!dehors[i] && rayon[i] > rv + bande && rayon[i] <= rv + p.margeMm) echC[kc++] = gris[i];
  const noir = centile(echN, kn, 0.25), clair = centile(echC, kc, 0.5), ecart = clair - noir;
  const infos = { contraste: Math.round(ecart), pastille: !!pastille, pastilleMm: pastille ? Math.round(2 * pastille.r * q) : null, trouHabituelMm: null, taches: 0 };
  if (!(ecart > 30)) return { impacts: [], candidats: [], infos: { ...infos, raison: 'contraste' }, aide: null };

  const fondNoir = fond(vif, cote, q, famille, 1, 0.2, p), fondClair = fond(gris, cote, q, famille, 2, 0.5, p), fondChaud = fond(chaud, cote, q, famille, 1, 0.5, p);
  const seuilChaud = Math.max(12, p.ecartChaud * ecart);
  const fondEncre = p.sombrePart > 0 ? fond(gris, cote, q, famille, 1, 0.5, p) : null;
  const brut = new Uint8Array(N); let sombre = fondEncre ? new Uint8Array(N) : null;
  for (let y = 0; y < cote; y++) for (let x = 0; x < cote; x++) {
    const i = y * cote + x, f = famille[i];
    if (f === 1) {
      const b = fondNoir(x, y), c = fondChaud(x, y);
      // Trou plus sombre que l'encre : il ne laisse rien voir de clair, mais il est plus noir que le noir imprimé autour de lui.
      // Le bord déchiré du carton, plus clair, est pris par la règle d'en dessous : les deux forment une seule tache, de la taille du trou.
      if (fondEncre) { const en = fondEncre(x, y); if (en === en && gris[i] <= p.sombrePart * en && en - gris[i] >= p.sombreMin) { sombre[i] = 1; brut[i] = 1; } }
      if (!brut[i] && (vif[i] - (b === b ? b : noir) >= p.ecartNoir * ecart || (c === c && chaud[i] - c >= seuilChaud))) brut[i] = 1;
    }
    else if (f === 2) { const b = fondClair(x, y), v = gris[i] - (b === b ? b : clair); if (-v >= p.ecartClairSombre * ecart || v >= p.ecartClairClair * ecart) brut[i] = 1; }
    else if (f === 3) { if (!orange[i]) brut[i] = 1; }
  }

  // Ouverture fixe : retire ce qui est plus fin que 2,4 mm (traits d'anneaux, chiffres, coups de feutre).
  const rayonOuverture = Math.max(2, Math.round(1.2 / q));
  let masque = ouvrir(brut, cote, cote, rayonOuverture), dist = distance(masque, cote, cote);
  // Ce carton laisse-t-il voir du sombre derrière ses trous ? On bouche d'abord les petits jours du sombre : un fond perforé ou
  // tramé, vu à travers le trou, le crible de points de la teinte de l'encre. Puis on regarde ce que l'analyse retient dans le noir :
  // le carton est « à fond sombre » si le sombre en fait une bonne part, s'il l'emporte sur le brun et le gris moyen (bois, liège
  // derrière le carton), et s'il est au cœur des taches (le trou) plutôt que sur leur bord (l'ombre d'un trou qui laisse voir du clair).
  // Sinon rien ne change : le sombre bouché n'est pas retenu.
  infos.fondSombre = false;
  if (sombre && p.sombreFermeMm > 0) {
    const noirs = new Uint8Array(N); for (let i = 0; i < N; i++) noirs[i] = famille[i] === 1 ? 1 : 0;
    const bouche = fermer(sombre, noirs, cote, cote, Math.max(1, Math.round(p.sombreFermeMm / q)));
    let masque2 = masque, dist2 = dist;
    if (bouche) {
      const brut2 = new Uint8Array(N); for (let i = 0; i < N; i++) brut2[i] = brut[i] || bouche[i] ? 1 : 0;
      masque2 = ouvrir(brut2, cote, cote, rayonOuverture); dist2 = distance(masque2, cote, cote);
    }
    const s2 = bouche || sombre; let nm = 0, ns = 0, nb = 0, nc = 0, ps = 0, pc = 0;
    for (let i = 0; i < N; i++) {
      if (!masque2[i] || famille[i] !== 1) continue;
      nm++;
      if (s2[i]) { ns++; ps += dist2[i]; }
      else { const en = fondEncre(i % cote, (i / cote) | 0); if (gris[i] < (en === en ? en : noir) + p.noyauMoyen * ecart) nb++; else { nc++; pc += dist2[i]; } }
    }
    infos.fondSombre = ns > 0 && ns >= p.noyauPartMasque * nm && ns >= p.noyauPartSombre * (ns + nb) && (!nc || ps / ns >= pc / nc);
    if (infos.fondSombre) { masque = masque2; dist = dist2; sombre = s2; }
  }
  let liste = taches(masque, cote, cote);
  const toutes = liste;
  for (const t of liste) { let max = 0; for (const i of t.pixels) if (dist[i] > max) max = dist[i]; t.inscritMm = (2 * max / 3 - 1) * q; }
  liste = liste.filter((t) => t.inscritMm >= 3.2);
  // Taille habituelle d'un trou : le calibre s'il est connu. Sinon une estimation d'après les taches bien rondes,
  // peu sûre sur de vrais cartons (trous déchirés, amas) : l'écran de correction laisse alors choisir le calibre.
  let trou = options.calibreMm > 0 ? 0.95 * options.calibreMm : null;
  infos.calibreConnu = !!trou;
  const ronds = liste.filter((t) => t.plein > 0.6 && t.allonge < 1.5).map((t) => 2 * Math.sqrt(t.aire / Math.PI) * q).filter((v) => v >= 4 && v <= 13).sort((a, b) => a - b);
  const vu = ronds.length >= 3 ? ronds[(ronds.length - 1) >> 1] : null;
  if (!trou) trou = vu || p.trouParDefautMm;
  infos.trouHabituelMm = Math.round(trou * 10) / 10;
  // Taille mesurée sur les trous bien ronds, à côté de la taille indiquée : un grand écart veut dire que le calibre indiqué n'est pas celui de ce carton.
  infos.trouVuMm = vu ? Math.round(vu * 10) / 10 : null;
  infos.tailleDouteuse = infos.calibreConnu && vu !== null && (vu > p.tailleEcartMax * trou || vu < trou / p.tailleEcartMax);
  const passe = { masque, liste };

  const impacts = [], candidats = [], rpx = trou / q / 2, unite = Math.PI * rpx * rpx;
  // Repère de ce carton : la surface et la longueur habituelles d'un trou seul, mesurées sur les taches d'un seul trou.
  // Un trou se juge par rapport à ses voisins, pas par rapport à une taille théorique : le carton se déchire plus ou moins.
  const seuls = passe.liste.filter((t) => t.inscritMm >= Math.max(3.2, 0.45 * trou) && Math.round(p.partTrou * t.aire / unite) <= 1);
  const milieu = (v) => { const s = v.slice().sort((a, b) => a - b); return s[(s.length - 1) >> 1]; };
  const aireSeul = seuls.length >= 3 ? milieu(seuls.map((t) => t.aire)) : unite, longueurSeul = seuls.length >= 3 ? milieu(seuls.map((t) => t.longueur)) : 2 * rpx;
  const horsCible = (t) => t.pixels.some((i) => { const x = i % cote, y = (i / cote) | 0; return x < 2 || y < 2 || x > cote - 3 || y > cote - 3 || dehors[i - 1] || dehors[i + 1] || dehors[i - cote] || dehors[i + cote] || rayon[i] > rc - 0.5; });
  const enMm = (x, y, doute) => ({ x: (x + 0.5 - c0) * q, y: (y + 0.5 - c0) * q, doute });
  // Étendue d'une tache : son centre (bx, by) et la distance de ce centre à son point le plus éloigné. L'écran s'en sert pour savoir
  // si la tache d'un candidat porte encore un impact, y compris dans un amas, où les ronds déjà posés sont à près d'un trou de l'endroit libre.
  const zoneDe = (t) => {
    let max = 0;
    for (const i of t.pixels) { const dx = (i % cote) - t.x, dy = ((i / cote) | 0) - t.y, d2 = dx * dx + dy * dy; if (d2 > max) max = d2; }
    const m = enMm(t.x, t.y);
    return { bx: m.x, by: m.y, portee: Math.round(100 * (Math.sqrt(max) + 0.5) * q) / 100 };
  };
  // --- Carton à fond sombre : chaque trou se compte et se place d'après son noyau, la partie plus sombre que l'encre.
  // Le carton déchiré autour (plus clair) grossit la tache et déplace son centre : il ne sert plus qu'à relier les noyaux.
  infos.noyaux = 0; infos.lambeaux = 0;
  let presNoyau = null;
  if (infos.fondSombre) {
    const sm = new Uint8Array(N); for (let i = 0; i < N; i++) sm[i] = sombre[i] && masque[i] && famille[i] === 1 ? 1 : 0;
    const nets = ouvrir(sm, cote, cote, Math.max(1, Math.round(p.noyauOuvertureMm / q))), dn = distance(nets, cote, cote);
    const etiquette = new Int32Array(N).fill(-1); toutes.forEach((t, k) => { for (const i of t.pixels) etiquette[i] = k; });
    const noyaux = [], vus = taches(nets, cote, cote);
    for (const n of vus) { let max = 0; for (const i of n.pixels) if (dn[i] > max) max = dn[i]; n.inscritMm = (2 * max / 3 - 1) * q; }
    // Taille de trou qui sert de seuil aux noyaux. Calibre inconnu : la taille estimée vient des taches entières, carton déchiré
    // compris, et peut dépasser de beaucoup celle des noyaux ; on la borne par le diamètre habituel des noyaux eux-mêmes.
    let trouN = trou;
    if (!infos.calibreConnu) {
      const d = vus.filter((n) => n.inscritMm >= p.noyauInscritMm).map((n) => 2 * Math.sqrt(n.aire / Math.PI) * q).sort((a, b) => a - b);
      if (d.length >= 3) trouN = Math.min(trou, p.noyauTrouMax * d[(d.length - 1) >> 1]);
    }
    const uniteN = Math.PI * (trouN / q / 2) ** 2;
    for (const n of vus) {
      // Trop petit : une fibre, un grain. Trop grand pour un amas de trous : une ombre, un cache. Ceux-là restent à l'ancienne règle.
      if (n.inscritMm < Math.max(p.noyauInscritMm, p.noyauInscritPart * trouN) || n.aire < p.noyauAirePart * uniteN || n.aire > 1.5 * p.amasMax * unite) continue;
      n.tache = toutes[etiquette[n.pixels[0]]];
      if (!n.tache || horsCible(n.tache)) continue;
      const pas = Math.max(1, Math.ceil(n.pixels.length / p.noyauPointsMax)), pts = new Float64Array(2 * Math.ceil(n.pixels.length / pas));
      for (let j = 0, k = 0; j < n.pixels.length; j += pas, k++) { const i = n.pixels[j]; pts[2 * k] = i % cote; pts[2 * k + 1] = (i / cote) | 0; }
      n.pts = pts; n.un = grappes(pts, 1); n.etalementMm = n.un.etalement * q;
      n.rondeur = n.inscritMm / (2 * Math.sqrt(n.aire / Math.PI) * q);
      noyaux.push(n);
    }
    if (noyaux.length) {
      const milieuDe = (v) => { const s = v.slice().sort((a, b) => a - b); return s[(s.length - 1) >> 1]; };
      // Jusqu'où le noyau d'une seule balle peut s'étaler : pas plus qu'un rond plein de son calibre, et pas beaucoup plus que
      // les noyaux de ce carton, qui se déchire plus ou moins. Au-delà, plusieurs balles sont passées là.
      const estRond = (n) => n.longueur < p.rondAllonge * n.largeur && n.rondeur >= p.noyauRond;
      const diametre = (n) => 2 * Math.sqrt(n.aire / Math.PI) * q;
      // Ni taille indiquée ni taille mesurée (trop peu de trous sur le carton) : la taille d'un trou se lit sur ce qui la montre,
      // la largeur d'une file de trous et le diamètre d'un trou rond pas plus gros qu'une balle. Sans cela, la taille par défaut
      // reste : un paquet de gros trous est alors compté trop haut plutôt que trop bas. Tout ce qui est compté ainsi est à
      // vérifier, et l'écran demande la taille des trous.
      const sansTaille = !infos.calibreConnu && !vu;
      const indices = sansTaille ? [...noyaux.filter((n) => n.longueur >= 1.6 * n.largeur).map((n) => n.largeur * q), ...noyaux.filter(estRond).map(diametre).filter((d) => d <= p.trouMaxMm)] : [];
      const trouEtale = indices.length ? Math.min(p.trouMaxMm, Math.max(trou, milieuDe(indices))) : trou;
      const limCal = p.noyauMarge * (trouEtale / 0.95) / Math.sqrt(8);
      const surs = (infos.calibreConnu ? noyaux.filter((n) => n.etalementMm <= limCal) : noyaux.filter((n) => n.longueur <= 1.6 * n.largeur)).map((n) => n.etalementMm);
      const limite = surs.length >= 4 ? Math.min(limCal, p.noyauEtale * milieuDe(surs)) : limCal;
      infos.noyauLimiteMm = Math.round(limite * 100) / 100;
      // Diamètre d'un trou seul sur ce carton : celui de ses noyaux ronds, s'il y en a au moins trois ; sinon la taille indiquée
      // ou mesurée ; sinon le repère ci-dessus.
      const ronds = noyaux.filter(estRond).map(diametre);
      const plafond = p.noyauGroupe * (ronds.length >= 3 ? milieuDe(ronds) : trouEtale / 0.95);
      for (const n of noyaux) {
        let k = 1, r = n.un;
        // Deux ronds qui se recouvrent ne font jamais un rond : un noyau bien rond est un seul trou, même plus grand que prévu
        // (calibre indiqué trop petit, carton très déchiré). Il est alors à vérifier. Mais nettement plus grand que les trous
        // seuls du carton, ce n'est plus un trou : plusieurs balles sont passées au même endroit, et il se compte comme un amas.
        n.rond = estRond(n) && diametre(n) <= plafond;
        if (!n.rond) while (r.etalement * q > limite && k < p.amasMax) r = grappes(n.pts, ++k);
        n.k = k; n.r = r;
      }
      const seulsN = noyaux.filter((n) => n.k === 1), aireN = seulsN.length >= 3 ? milieuDe(seulsN.map((n) => n.aire)) : 0.45 * unite, longN = seulsN.length >= 3 ? milieuDe(seulsN.map((n) => n.longueur)) : 1.4 * rpx;
      const pris = new Set(), sansNoyau = new Uint8Array(N).fill(1);
      for (const n of noyaux) {
        for (const i of n.pixels) sansNoyau[i] = 0;
        n.tache.noyau = true;
        if (!pris.has(n.tache)) { pris.add(n.tache); infos.taches++; }
        for (const c of n.r.centres) impacts.push(enMm(c[0], c[1], sansTaille || n.k > 1 || n.etalementMm > 0.9 * limite || n.rondeur < p.noyauRondeur));
        infos.noyaux += n.k;
        // Noyau plus grand que ne le veut son compte : candidat si le tireur annonce plus de coups que d'impacts vus.
        const exces = n.aire / (n.k * aireN) - 1;
        if (exces > 0.3) {
          const plus = grappes(n.pts, n.k + 1).centres;
          if (n.k === 1 && plus.length === 2) {
            // Si le tireur retient ce doublé, l'impact posé au milieu (cx, cy) glisse vers un bout du noyau (x2, y2) et le nouveau prend l'autre (x, y).
            const a = enMm(plus[0][0], plus[0][1]), b = enMm(plus[1][0], plus[1][1]), m = enMm(n.r.centres[0][0], n.r.centres[0][1]);
            candidats.push({ x: a.x, y: a.y, x2: b.x, y2: b.y, cx: m.x, cy: m.y, exces: Math.round(exces * 100) / 100, allonge: Math.round(100 * Math.max(0, n.longueur - longN) * q / trou) / 100, ...zoneDe(n.tache) });
          } else if (n.k > 1) {
            // Amas : la place d'un trou de plus est le centre, parmi k + 1, le plus loin des k déjà posés.
            let loin = plus[0], dmax = -1;
            for (const c of plus) { const d = Math.min(...n.r.centres.map((o) => Math.hypot(o[0] - c[0], o[1] - c[1]))); if (d > dmax) { dmax = d; loin = c; } }
            const m = enMm(loin[0], loin[1]);
            candidats.push({ x: m.x, y: m.y, exces: Math.round(exces * 100) / 100, ...zoneDe(n.tache) });
          }
        }
      }
      presNoyau = distance(sansNoyau, cote, cote);
    }
  }
  for (const t of passe.liste) {
    const diam = 2 * Math.sqrt(t.aire / Math.PI);
    if (t.noyau) continue;
    if (t.inscritMm < Math.max(3.2, 0.45 * trou)) continue;
    if (horsCible(t)) continue;
    // Carton déchiré : une tache claire, sans rien de sombre à elle, collée à un trou dont on voit le noyau. Ce n'est pas un impact.
    if (presNoyau && famille[t.pixels[0]] === 1 && t.pixels.some((i) => presNoyau[i] <= 3 * p.lambeauPart * trou / q) && t.pixels.reduce((k, i) => k + sombre[i], 0) < p.lambeauSombre * t.aire) { infos.lambeaux++; continue; }
    // Le point sombre imprimé au centre de la pastille n'est pas un impact.
    if (pastille && Math.hypot(t.x - pastille.x, t.y - pastille.y) < 0.3 * pastille.r && diam < 0.8 * pastille.r) continue;
    infos.taches++;
    // Un trou déchire le carton un peu plus large que la balle : on compte prudemment.
    const n = Math.max(1, Math.min(p.amasMax, Math.round(p.partTrou * t.aire / unite)));
    const zone = () => zoneDe(t);
    // Mesure du trou : longueur, largeur et surface, en « trous seuls » de ce carton.
    // Deux balles décalées de s diamètres font un trou long de 1 + s, large de 1, et d'une surface connue (deux ronds qui se recouvrent).
    // Le trou n'est compté pour deux que si les trois mesures racontent la même histoire : une déchirure ou une trace fine n'y arrive pas.
    const longueur = t.longueur / longueurSeul, largeur = t.largeur / longueurSeul, surface = t.aire / aireSeul;
    const s = longueur - 1, surfaceDouble = 1 + 1.27 * s - 0.27 * s * s;
    if (n <= 2 && longueur >= p.doubleLongueur && longueur <= p.doubleLongueurMax && largeur >= p.doubleLargeurMin && largeur <= p.doubleLargeur
      && surface >= p.doubleSurface[0] * surfaceDouble && surface <= p.doubleSurface[1] * surfaceDouble) {
      const d = (t.longueur - longueurSeul) / 2;
      impacts.push(enMm(t.x - d * t.axe[0], t.y - d * t.axe[1], true), enMm(t.x + d * t.axe[0], t.y + d * t.axe[1], true));
      // Pour le banc sur photos réelles : les mesures de chaque trou compté pour deux.
      if (options.journal) options.journal.push({ ...enMm(t.x, t.y), longueur: +longueur.toFixed(2), largeur: +largeur.toFixed(2), surface: +surface.toFixed(2), n });
      continue;
    }
    // Deux ronds qui se recouvrent ne font jamais un rond : une tache « de deux » par sa surface, mais ronde, est un seul trou
    // plus grand que les autres (carton déchiré, autre calibre). Un impact, à vérifier. « Ronde » : le plus grand cercle qui
    // tient dedans la remplit presque. Trois trous en triangle sont aussi larges que longs, mais ce cercle n'en couvre qu'un :
    // ils restent un amas.
    const rond = n === 2 && t.longueur < p.rondAllonge * t.largeur && t.inscritMm >= p.rondInscrit * diam * q;
    if (n === 1 || rond) {
      impacts.push(enMm(t.x, t.y, rond || t.plein < 0.6 || diam > 1.3 * 2 * rpx));
      // Trou un peu plus grand ou plus long qu'une balle : candidat si le tireur annonce plus de coups que d'impacts vus.
      // L'excès retenu est le plus petit des deux indices (surface et longueur) : un vrai doublé dépasse sur les deux.
      const exces = Math.min(surface - 1, 1.27 * s);
      if (exces > (seuls.length >= 3 ? 0.07 : 0.2)) {
        // Si le tireur retient ce doublé, l'impact posé au milieu (cx, cy) glisse vers un bout du trou (x2, y2) et le nouveau prend l'autre (x, y).
        const d = Math.max(0, t.longueur - longueurSeul) / 2, a = enMm(t.x + d * t.axe[0], t.y + d * t.axe[1]), b = enMm(t.x - d * t.axe[0], t.y - d * t.axe[1]), m = enMm(t.x, t.y);
        candidats.push({ x: a.x, y: a.y, x2: b.x, y2: b.y, cx: m.x, cy: m.y, exces: Math.round(exces * 100) / 100, allonge: Math.round(200 * d * q / trou) / 100, ...zone() });
      }
      continue;
    }
    // Tache de plusieurs trous : on place un impact au point le plus « dedans », on le retire, et on recommence.
    const bw = t.bw + 2, bh = t.bh + 2, local = new Uint8Array(bw * bh);
    for (const i of t.pixels) local[((((i / cote) | 0) - t.y0 + 1) * bw) + (i % cote) - t.x0 + 1] = 1;
    let poses = 0;
    for (let k = 0; k < n; k++) {
      const d = distance(local, bw, bh); let max = 0, ou = -1;
      for (let i = 0; i < d.length; i++) if (d[i] > max) { max = d[i]; ou = i; }
      if (ou < 0 || (k > 0 && max < 3 * 0.33 * rpx)) break;
      const x = ou % bw, y = (ou - x) / bw;
      impacts.push(enMm(x + t.x0 - 1, y + t.y0 - 1, true)); poses++;
      const r2 = (1.04 * rpx) ** 2;
      for (let yy = Math.max(0, Math.floor(y - 1.1 * rpx)); yy <= Math.min(bh - 1, Math.ceil(y + 1.1 * rpx)); yy++) for (let xx = Math.max(0, Math.floor(x - 1.1 * rpx)); xx <= Math.min(bw - 1, Math.ceil(x + 1.1 * rpx)); xx++) if ((xx - x) ** 2 + (yy - y) ** 2 <= r2) local[yy * bw + xx] = 0;
    }
    // Amas dont la surface dépasse celle des trous posés : candidat à un trou de plus, à l'endroit le plus « dedans » de ce qui reste.
    const reste = t.aire / aireSeul - poses;
    if (reste > 0.3) {
      const d = distance(local, bw, bh); let max = 0, ou = -1;
      for (let i = 0; i < d.length; i++) if (d[i] > max) { max = d[i]; ou = i; }
      const x = ou < 0 ? t.x : (ou % bw) + t.x0 - 1, y = ou < 0 ? t.y : ((ou - (ou % bw)) / bw) + t.y0 - 1, m = enMm(x, y);
      candidats.push({ x: m.x, y: m.y, exces: Math.round(reste * 100) / 100, ...zone() });
    }
  }
  candidats.sort((a, b) => b.exces - a.exces);
  // Le rang fixe l'ordre une fois pour toutes : un candidat retiré puis remis reprend sa place, même à excès égal.
  candidats.forEach((c, i) => { c.rang = i; });
  return { impacts, candidats, infos, aide: { masque: passe.masque, cote, q, trouMm: trou } };
}

// Dit si la tache d'un doublé probable porte encore un impact. On part de l'endroit du candidat, on suit sa tache dans le masque,
// de proche en proche, puis on regarde si un impact tombe dessus, à un quart de trou près. Un trou voisin qui ne touche pas la
// tache ne compte donc pas. Rend null s'il n'y a pas de masque ou si le candidat n'est sur aucune tache : à l'appelant de décider.
export function tachePorteImpact(aide, candidat, impacts) {
  if (!aide || !aide.masque) return null;
  const { masque, cote, q, trouMm } = aide, c0 = cote / 2, px = (mm) => Math.round(mm / q + c0 - 0.5);
  const gx = px(candidat.cx ?? candidat.x), gy = px(candidat.cy ?? candidat.y);
  // Graine : le point du masque le plus proche de l'endroit du candidat, à deux points près (un quart de tour arrondit les positions).
  let graine = -1, mieux = 9;
  for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
    const x = gx + dx, y = gy + dy, d = dx * dx + dy * dy;
    if (x >= 0 && y >= 0 && x < cote && y < cote && masque[y * cote + x] && d < mieux) { mieux = d; graine = y * cote + x; }
  }
  if (graine < 0) return null;
  const vu = new Uint8Array(cote * cote), pile = [graine];
  vu[graine] = 1;
  while (pile.length) {
    const i = pile.pop(), x = i % cote, y = (i - x) / cote;
    if (x > 0 && masque[i - 1] && !vu[i - 1]) { vu[i - 1] = 1; pile.push(i - 1); }
    if (x < cote - 1 && masque[i + 1] && !vu[i + 1]) { vu[i + 1] = 1; pile.push(i + 1); }
    if (y > 0 && masque[i - cote] && !vu[i - cote]) { vu[i - cote] = 1; pile.push(i - cote); }
    if (y < cote - 1 && masque[i + cote] && !vu[i + cote]) { vu[i + cote] = 1; pile.push(i + cote); }
  }
  const r = Math.max(1, 0.25 * trouMm / q), r2 = r * r;
  return impacts.some((m) => {
    const mx = m.x / q + c0 - 0.5, my = m.y / q + c0 - 0.5;
    for (let y = Math.max(0, Math.floor(my - r)); y <= Math.min(cote - 1, Math.ceil(my + r)); y++) for (let x = Math.max(0, Math.floor(mx - r)); x <= Math.min(cote - 1, Math.ceil(mx + r)); x++) {
      if (vu[y * cote + x] && (x - mx) ** 2 + (y - my) ** 2 <= r2) return true;
    }
    return false;
  });
}

// Aide au pointage : si le doigt tombe près d'un trou vu par l'analyse, rend le centre de ce trou ; sinon null.
export function accrocher(aide, X, Y) {
  if (!aide) return null;
  const { masque, cote, q, trouMm } = aide, c0 = cote / 2, r = 0.75 * trouMm / q;
  let x = X / q + c0 - 0.5, y = Y / q + c0 - 0.5, trouve = false;
  for (let tour = 0; tour < 4; tour++) {
    let n = 0, sx = 0, sy = 0;
    for (let yy = Math.max(0, Math.floor(y - r)); yy <= Math.min(cote - 1, Math.ceil(y + r)); yy++) for (let xx = Math.max(0, Math.floor(x - r)); xx <= Math.min(cote - 1, Math.ceil(x + r)); xx++) {
      if (masque[yy * cote + xx] && (xx - x) ** 2 + (yy - y) ** 2 <= r * r) { n++; sx += xx; sy += yy; }
    }
    if (n < 0.2 * Math.PI * (trouMm / q / 2) ** 2) return trouve ? { x: (x + 0.5 - c0) * q, y: (y + 0.5 - c0) * q } : null;
    x = sx / n; y = sy / n; trouve = true;
  }
  return { x: (x + 0.5 - c0) * q, y: (y + 0.5 - c0) * q };
}

// Toute l'analyse d'une photo déjà repérée et redressée.
export function analyserPhoto(rgba, w, h, T, modele, options = {}) {
  const pl = planche(rgba, w, h, T, modele, options), r = proposer(pl, modele, options);
  return { planche: pl, impacts: r.impacts, candidats: r.candidats, infos: r.infos, aide: r.aide };
}

// À quelle cible du catalogue la photo ressemble-t-elle ? Pour chaque modèle, on lit le rond noir et les anneaux imprimés
// autour de lui, puis on mesure de combien ces traits s'écartent du tracé du modèle. L'écart se compare en pixels de la photo :
// une photo ne dit pas la taille du carton, les millimètres d'un modèle ne valent pas ceux d'un autre.
// visuel : le rond noir déjà trouvé par le cibleur ({ x, y, rayon }) ; modeles : cibles du catalogue.
// Rend { essais: [{ id, redresse, ecartPx, cercles, attendus, colle }], meilleur }.
// Un modèle « colle » si la photo se redresse avec lui et si aucun de ses cercles attendus dans le cadre ne manque : un anneau
// attendu dans le cadre et introuvable écarte le modèle, c'est lui qui distingue deux cartons qui se ressemblent près du centre.
// « meilleur » est un modèle qui colle, avec au moins 4 cercles lus (rond noir compris), et qui l'emporte sur CHACUN des autres
// modèles qui collent, même ceux qui n'ont que 3 cercles : un écart nettement plus petit, ou plus de cercles lus pour un écart
// voisin. « Nettement » : 30 % de moins quand il a 5 cercles lus ou plus, la moitié quand il n'en a que 4, car peu d'anneaux
// départagent mal deux cartons voisins. Sinon null : deux cartons de mêmes proportions ne se distinguent pas, une cible cadrée
// de près ne montre pas assez d'anneaux, et une cible sans anneau hors du rond noir ne se reconnaît pas.
// Le résultat sert à PROPOSER une autre cible au tireur, jamais à la changer d'office.
export function reconnaitre(gris, w, h, visuel, modeles, options = {}) {
  const net = options.net ?? 0.7, netPeu = options.netPeu ?? 0.5, voisin = options.voisin ?? 1.3, cerclesMin = options.cerclesMin ?? 4;
  const tours = REDRESSEUR_DEFAUT.rayons, lusMin = REDRESSEUR_DEFAUT.couvertureMin * tours;
  const essais = [];
  for (const m of modeles) {
    if (!m || !(m.visuel_mm > 0)) continue;
    const R = redresser(gris, w, h, { ...visuel, ...geometrie(visuel, m) }, m);
    let attendus = 0, cercles = 0;
    for (const c of R.cercles) {
      let dans = 0;
      for (let k = 0; k < tours; k++) {
        const th = 2 * Math.PI * k / tours, q = R.transformation.versPx(c.diametre_mm / 2 * Math.cos(th), c.diametre_mm / 2 * Math.sin(th));
        if (q.x >= 2 && q.y >= 2 && q.x <= w - 3 && q.y <= h - 3) dans++;
      }
      if (c.lus >= lusMin) cercles++;
      if (dans >= 0.5 * tours) attendus++;
    }
    essais.push({ id: m.id, redresse: R.redresse, ecartPx: R.redresse ? Math.round(1000 * R.residuMm / R.mmParPixel) / 1000 : null, cercles, attendus, colle: R.redresse && cercles >= attendus });
  }
  const bons = essais.filter((e) => e.colle);
  const bat = (a, b) => a.ecartPx <= (a.cercles >= 5 ? net : netPeu) * b.ecartPx || (a.cercles > b.cercles && a.ecartPx <= voisin * b.ecartPx);
  const gagnant = bons.find((a) => a.cercles >= cerclesMin && bons.every((b) => b === a || bat(a, b)));
  return { essais, meilleur: gagnant ? gagnant.id : null };
}
