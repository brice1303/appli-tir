// Fabrique une « photo » de cible de synthèse, vue de face ou de biais, avec des trous de teinte choisie.
import { transformation } from '../../app/js/vision/redresseur.js';

export const C50 = { id: 'c50', visuel_mm: 200, zones: [10, 9, 8, 7, 6, 5, 4, 3, 2, 1].map((v, i) => ({ valeur: v, diametre_mm: 50 * (i + 1) })) };

// biais : [g, h] termes de perspective ; rayonPx : rayon du rond noir à l'image.
// ecrase : la cible est vue de côté, son rond devient ovale (1,12 = 12 % plus large que haut).
export function vue({ w = 900, h = 1100, cx = 450, cy = 540, rayonPx = 150, biais = [0, 0], cisaille = 0, ecrase = 1 } = {}) {
  return { w, h, T: transformation([100, cisaille, 0, 0, 100 * ecrase, 0, biais[0], biais[1]], cx, cy, rayonPx) };
}

// margeMm : largeur du carton au-delà de la dernière zone ; encre : teinte du rond noir ; ombre : { x, facteur } assombrit tout ce qui est à droite de x (mm), comme une ombre portée ;
// un impact peut porter un liseré ({ mm, teinte }) : le carton déchiré, plus clair, autour d'un trou sombre ; son propre diamètre
// (diametre, en mm, à la place de trouMm) ; des pois ({ pas, mm, teinte }) : un fond perforé vu à travers le trou.
// lambeaux : [{ x, y, mm, teinte }], des ronds de carton déchiré posés sur la cible, sous les trous.
export function photoSynthetique(v, { modele = C50, impacts = [], trouMm = 9, teinteTrou = [235, 235, 230], pastille = null, traitMm = 0.7, bruit = 3, encre = [40, 40, 42], ombre = null, margeMm = 12, lambeaux = [] } = {}) {
  const { w, h, T } = v, rgba = new Uint8ClampedArray(w * h * 4), rv = modele.visuel_mm / 2;
  const rayons = modele.zones.map((z) => z.diametre_mm / 2), max = Math.max(...rayons);
  let graine = 12345; const alea = () => { graine = (graine * 1103515245 + 12345) & 0x7fffffff; return graine / 0x7fffffff - 0.5; };
  const couleur = (X, Y) => {
    const r = Math.hypot(X, Y);
    for (const q of impacts) {
      const d = Math.hypot(X - q.x, Y - q.y), rayon = (q.diametre || trouMm) / 2;
      if (d <= rayon) {
        if (q.pois) { const u = (X - q.x) / q.pois.pas, w = (Y - q.y) / q.pois.pas; if (Math.hypot((u - Math.round(u)) * q.pois.pas, (w - Math.round(w)) * q.pois.pas) <= q.pois.mm / 2) return q.pois.teinte; }
        return q.teinte || teinteTrou;
      }
    }
    for (const q of impacts) { const d = Math.hypot(X - q.x, Y - q.y); if (q.lisere && d <= (q.diametre || trouMm) / 2 + q.lisere.mm) return q.lisere.teinte; }
    for (const l of lambeaux) if (Math.hypot(X - l.x, Y - l.y) <= l.mm / 2) return l.teinte;
    if (pastille) { const d = Math.hypot(X - (pastille.x || 0), Y - (pastille.y || 0)); if (d <= (pastille.point || 4)) return [90, 20, 20]; if (d <= pastille.rayon) return [250, 80, 50]; }
    if (r > max + margeMm) return [120, 110, 100];                                   // au-delà du carton
    for (const a of rayons) if (a !== rv && Math.abs(r - a) <= traitMm / 2) return a < rv ? [225, 225, 220] : [45, 45, 45];
    return r <= rv ? encre : [214, 205, 184];
  };
  const assombrir = ombre ? (X, c) => (X > ombre.x ? [c[0] * ombre.facteur, c[1] * ombre.facteur, c[2] * ombre.facteur] : c) : (X, c) => c;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let R = 0, G = 0, B = 0;
    for (const [dx, dy] of [[0.25, 0.25], [0.75, 0.25], [0.25, 0.75], [0.75, 0.75]]) { const m = T.versMm(x + dx - 0.5, y + dy - 0.5), c = assombrir(m.x, couleur(m.x, m.y)); R += c[0]; G += c[1]; B += c[2]; }
    const o = (y * w + x) * 4, n = bruit * 2 * alea();
    rgba[o] = R / 4 + n; rgba[o + 1] = G / 4 + n; rgba[o + 2] = B / 4 + n; rgba[o + 3] = 255;
  }
  return rgba;
}

export const versGris = (rgba) => { const g = new Uint8ClampedArray(rgba.length >> 2); for (let i = 0, j = 0; i < g.length; i++, j += 4) g[i] = (rgba[j] * 77 + rgba[j + 1] * 150 + rgba[j + 2] * 29) >> 8; return g; };
