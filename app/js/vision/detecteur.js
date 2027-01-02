// Détection d'impacts par comparaison d'images.
// JavaScript pur : aucune dépendance au navigateur, pour tourner aussi dans le banc d'essai.
//
// Chaîne : image de référence -> recalage de l'image courante -> lissage dans le temps
// -> retrait du fond d'éclairage -> différence tolérante à un pixel de décalage -> seuil
// -> regroupement -> filtre de forme -> confirmation sur plusieurs images.

export const PARAMS_DEFAUT = Object.freeze({
  rayonFond: 32,           // rayon (px) du flou qui estime le fond d'éclairage : bien plus large qu'un trou
  lissage: 0.5,            // part de l'image courante dans la moyenne glissante (1 = pas de lissage)
  seuilMin: 14,            // seuil plancher, en niveaux de gris
  seuilK: 5.5,             // seuil = max(seuilMin, seuilK x bruit mesuré)
  aireMin: 4,              // aire minimale d'une tache (px)
  aireMax: 1600,           // aire maximale d'une tache (px)
  ratioMax: 2.6,           // allongement maximal de la boîte englobante
  remplissageMin: 0.36,    // part minimale de la boîte englobante occupée par la tache
  imagesConfirmation: 4,   // nombre d'images stables où la tache doit être revue
  toleranceSuivi: 3.5,     // distance (px) pour rattacher une tache à une piste
  rechercheGrossiere: 6,   // recherche du décalage : +/- px à l'échelle 1/4
  instableFraction: 0.03,  // part de pixels changés au-delà de laquelle l'image est ignorée
  instableResidu: 24,      // résidu de recalage au-delà duquel l'image est ignorée
  alphaFond: 0.04,         // vitesse d'adaptation lente de la référence
  margeContraste: 0.35,    // élargissement de la plage tolérée, en part du contraste local de la référence
  traitContraste: 2,       // un pixel de l'image de départ est sur un trait imprimé de la cible s'il dépasse de ce multiple
                           // du seuil plancher les pixels situés 2 px de part et d'autre, en largeur ou en hauteur
  traitPartMax: 0.42,      // au-delà de cette part de pixels posés sur un trait imprimé, en moyenne sur les images où elle
                           // a été vue, une tache confirmée n'est pas un trou. Mesuré en simulation (essais/mesure-part-trait.txt) :
                           // 40 % au plus pour 2 116 vrais tirs, 44 % au moins pour 19 impacts en trop
  traitTrouMinPx: 6,       // largeur attendue d'un trou, en px, sous laquelle cette règle ne joue pas : un petit trou posé
                           // sur un trait a trop de ses pixels sur le trait, et la règle le ferait manquer (contre-essai
                           // de la 1.0 bêta 6 : tirs manqués en plus sur des trous de 4,3 px)
  tachesMax: 60,           // au-delà de ce nombre de taches, l'image est jugée instable
  tenueContraste: 0.6,     // part du contraste maximal que la tache doit avoir gardé pour être comptée
  pontage: 2,              // nombre de passes de rattachement des pixels voisins d'une tache
  fusionMarge: 3.5,        // marge (px) pour réunir deux morceaux d'un même trou
  fusionDelaiMs: 400,      // délai pendant lequel un morceau voisin est rattaché à l'impact qui vient d'être compté
  fusionAireMax: 0.6,      // au-delà de cette part de l'aire de l'impact voisin, la tache est un autre tir, pas un morceau
  residuAireMax: 0.25,     // une tache plus petite que cette part de l'aire d'un impact voisin est un reste de bord, pas un tir
  residuAirePx: 12,        // sur de petits trous, un reste de bord fait quelques pixels quelle que soit la taille du trou :
                           // jusqu'à cette aire, et tant qu'elle ne dépasse pas la moitié de l'impact voisin, c'est un reste
  residuPortee: 2.4,       // distance au centre de l'impact voisin, en rayons de cet impact, jusqu'où un reste de bord est écarté
});

const ECHELLE = 4;

function flouBoite(src, w, h, r, sortie, integrale) {
  // Flou moyen par image intégrale, fenêtre tronquée aux bords.
  const W = w + 1;
  for (let y = 0; y < h; y++) {
    let ligne = 0;
    const o = (y + 1) * W, p = y * W, s = y * w;
    for (let x = 0; x < w; x++) {
      ligne += src[s + x];
      integrale[o + x + 1] = integrale[p + x + 1] + ligne;
    }
  }
  for (let y = 0; y < h; y++) {
    const y0 = y - r < 0 ? 0 : y - r, y1 = y + r + 1 > h ? h : y + r + 1;
    const a = y1 * W, b = y0 * W, s = y * w;
    for (let x = 0; x < w; x++) {
      const x0 = x - r < 0 ? 0 : x - r, x1 = x + r + 1 > w ? w : x + r + 1;
      sortie[s + x] = (integrale[a + x1] - integrale[b + x1] - integrale[a + x0] + integrale[b + x0]) / ((x1 - x0) * (y1 - y0));
    }
  }
  return sortie;
}

function reduire(src, w, sortie, w4, h4) {
  for (let y = 0; y < h4; y++) {
    for (let x = 0; x < w4; x++) {
      let s = 0;
      const by = y * ECHELLE, bx = x * ECHELLE;
      for (let j = 0; j < ECHELLE; j++) {
        const o = (by + j) * w + bx;
        s += src[o] + src[o + 1] + src[o + 2] + src[o + 3];
      }
      sortie[y * w4 + x] = s / (ECHELLE * ECHELLE);
    }
  }
  return sortie;
}

export class Detecteur {
  constructor(largeur, hauteur, params = {}) {
    if (!(largeur >= 64 && hauteur >= 64)) throw new Error('Image trop petite pour la détection (64 px minimum).');
    this.w = largeur | 0;
    this.h = hauteur | 0;
    this.p = { ...PARAMS_DEFAUT, ...params };
    this.n = this.w * this.h;
    this.w4 = Math.floor(this.w / ECHELLE);
    this.h4 = Math.floor(this.h / ECHELLE);
    this.marge = this.p.rechercheGrossiere * ECHELLE + 4;
    const n = this.n, n4 = this.w4 * this.h4;
    this.ref = null;
    this.refHp = new Float32Array(n);
    this.refMin = new Float32Array(n);   // minimum de la référence sur le voisinage 3 x 3
    this.refMax = new Float32Array(n);   // maximum de la référence sur le voisinage 3 x 3
    this.traits = new Uint8Array(n);     // 1 sur les traits fins imprimés de l'image de départ (anneaux, chiffres)
    this.tmp = new Float32Array(n);
    this.refPetit = new Float32Array(n4);
    this.refMoyenne = 0;
    this.cur = new Float32Array(n);
    this.curPetit = new Float32Array(n4);
    this.lisse = new Float32Array(n);      // image courante recalée et lissée, dans le repère de la référence
    this.lisseValide = false;
    this.fond = new Float32Array(n);
    this.diff = new Float32Array(n);
    this.masque = new Uint8Array(n);
    this.pile = new Int32Array(n);
    this.integrale = new Float64Array((this.w + 1) * (this.h + 1));
    this.histo = new Uint32Array(256);
    this.impacts = [];
    this.pistes = [];
    this.prochainId = 1;
    this.residusEcartes = 0;
    this.surTraitEcartees = 0;
    this.largeurTrouPx = null;           // largeur attendue d'un trou, annoncée par la séance ; null : inconnue
    this.accumulation = null;
    this.stablesDepuisMaj = 0;
    this.dernier = { dx: 0, dy: 0, residu: 0 };
    this.signal = { bruit: 0, seuil: this.p.seuilMin, fraction: 0, residu: 0, dx: 0, dy: 0 };
  }

  get aReference() { return this.ref !== null; }

  // --- Référence -----------------------------------------------------------

  definirReference(gris) {
    this._verifierTaille(gris);
    this.ref = Float32Array.from(gris);
    this._majDerives();
    this._marquerTraits();
    this.pistes = [];
    this.lisseValide = false;
    this.stablesDepuisMaj = 0;
    this.dernier = { dx: 0, dy: 0, residu: 0 };
  }

  commencerReference(gris) {
    this.definirReference(gris);
    this.accumulation = { somme: Float64Array.from(gris), n: 1 };
  }

  ajouterReference(gris) {
    if (!this.accumulation) return this.commencerReference(gris);
    this._verifierTaille(gris);
    this._preparerCourante(gris);
    const { dx, dy } = this._estimerDecalage();
    const { w, h } = this;
    const s = this.accumulation.somme;
    for (let y = 0; y < h; y++) {
      const ys = Math.min(h - 1, Math.max(0, y + dy));
      for (let x = 0; x < w; x++) {
        const xs = Math.min(w - 1, Math.max(0, x + dx));
        s[y * w + x] += this.cur[ys * w + xs];
      }
    }
    this.accumulation.n++;
  }

  terminerReference() {
    if (!this.accumulation) return;
    const { somme, n } = this.accumulation;
    for (let i = 0; i < this.n; i++) this.ref[i] = somme[i] / n;
    this.accumulation = null;
    this._majDerives();
    this._marquerTraits();
    this.lisseValide = false;
  }

  reinitialiser() {
    this.ref = null;
    this.accumulation = null;
    this.impacts = [];
    this.pistes = [];
    this.prochainId = 1;
    this.residusEcartes = 0;
    this.surTraitEcartees = 0;
    this.lisseValide = false;
  }

  // La séance annonce la largeur attendue d'un trou (calibre rapporté à l'échelle de l'image).
  annoncerTrou(largeurPx) {
    this.largeurTrouPx = largeurPx > 0 ? largeurPx : null;
  }

  // --- Impacts -------------------------------------------------------------

  annuler(id) {
    const i = this.impacts.findIndex((m) => m.id === id);
    if (i < 0) return false;
    this.impacts.splice(i, 1);
    return true;
  }

  annulerDernier() {
    if (!this.impacts.length) return null;
    return this.impacts.pop();
  }

  ajouterManuel(x, y, t = 0) {
    const impact = { id: this.prochainId++, x, y, aire: 0, t, manuel: true };
    this.impacts.push(impact);
    return impact;
  }

  // --- Traitement d'une image ----------------------------------------------

  traiter(gris, t = 0) {
    if (!this.ref) return { etat: 'sans-reference', nouveaux: [], candidats: [], signal: this.signal };
    this._verifierTaille(gris);
    this._preparerCourante(gris);
    const { dx, dy, residu } = this._estimerDecalage();
    const { w, h, p, marge } = this;

    if (residu > p.instableResidu) {
      this.signal = { ...this.signal, residu, dx, dy, fraction: 1 };
      return { etat: 'instable', nouveaux: [], candidats: [], signal: this.signal };
    }

    // Image recalée dans le repère de la référence, lissée dans le temps pour réduire le bruit.
    const a = this.lisseValide ? p.lissage : 1;
    const L = this.lisse;
    for (let y = marge; y < h - marge; y++) {
      const o = y * w, oc = (y + dy) * w + dx;
      for (let x = marge; x < w - marge; x++) L[o + x] += a * (this.cur[oc + x] - L[o + x]);
    }
    if (!this.lisseValide) {
      // Hors de la zone utile, la référence sert de bord neutre pour le flou.
      for (let y = 0; y < h; y++) {
        const dansY = y >= marge && y < h - marge;
        for (let x = 0; x < w; x++) if (!dansY || x < marge || x >= w - marge) L[y * w + x] = this.ref[y * w + x];
      }
      this.lisseValide = true;
    }

    // Écart au fond d'éclairage, puis différence avec la référence.
    flouBoite(L, w, h, p.rayonFond, this.fond, this.integrale);
    const histo = this.histo.fill(0);
    let nHisto = 0;
    const D = this.diff, R = this.refHp;
    for (let y = marge; y < h - marge; y++) {
      const o = y * w;
      for (let x = marge; x < w - marge; x++) {
        const i = o + x;
        const d = Math.abs(L[i] - this.fond[i] - R[i]);
        D[i] = d;
        if (((x + y) & 3) === 0) { histo[d > 255 ? 255 : d | 0]++; nHisto++; }
      }
    }
    // Bruit : médiane robuste des écarts.
    let cumul = 0, mediane = 0;
    for (let v = 0; v < 256; v++) { cumul += histo[v]; if (cumul * 2 >= nHisto) { mediane = v + 0.5; break; } }
    const bruit = mediane / 0.6745;
    const seuil = Math.max(p.seuilMin, p.seuilK * bruit);

    // Masque : un pixel ne compte que s'il sort de la plage des valeurs voisines dans la référence.
    // Un décalage inférieur au pixel donne toujours une valeur comprise dans cette plage : il n'est pas signalé,
    // et un trou posé sur un trait de la cible n'est pas pénalisé.
    let changes = 0;
    const M = this.masque.fill(0);
    const Rmin = this.refMin, Rmax = this.refMax;
    for (let y = marge; y < h - marge; y++) {
      const o = y * w;
      for (let x = marge; x < w - marge; x++) {
        const i = o + x;
        if (D[i] <= seuil) continue;
        const c = L[i] - this.fond[i];
        // La plage est élargie d'une part du contraste local : un trait fin n'a pas la même profondeur
        // d'une image à l'autre selon sa position par rapport aux pixels.
        const tol = p.margeContraste * (Rmax[i] - Rmin[i]);
        const e = c > Rmax[i] + tol ? c - Rmax[i] - tol : c < Rmin[i] - tol ? Rmin[i] - tol - c : 0;
        if (e > seuil) { M[i] = 1; changes++; D[i] = e; }
      }
    }
    // Pontage : un trou à cheval sur un trait est coupé en deux par la tolérance ci-dessus.
    // Les pixels voisins d'un pixel retenu, eux-mêmes nettement différents de la référence, sont rattachés.
    for (let passe = 0; passe < p.pontage && changes > 0; passe++) {
      const ajout = [];
      for (let y = marge; y < h - marge; y++) {
        const o = y * w;
        for (let x = marge; x < w - marge; x++) {
          const i = o + x;
          if (M[i] || D[i] <= seuil) continue;
          if (M[i - 1] || M[i + 1] || M[i - w] || M[i + w] || M[i - w - 1] || M[i - w + 1] || M[i + w - 1] || M[i + w + 1]) ajout.push(i);
        }
      }
      for (const i of ajout) M[i] = 1;
      changes += ajout.length;
      if (!ajout.length) break;
    }
    const fraction = changes / ((w - 2 * marge) * (h - 2 * marge));
    this.signal = { bruit, seuil, fraction, residu, dx, dy };

    if (fraction > p.instableFraction) {
      return { etat: 'instable', nouveaux: [], candidats: [], signal: this.signal };
    }

    const taches = this._taches();
    if (taches.length > p.tachesMax) {
      return { etat: 'instable', nouveaux: [], candidats: [], signal: this.signal };
    }
    const candidats = this._fusionner(taches);
    const nouveaux = this._suivre(candidats, t);

    // Adaptation lente de la référence quand rien ne bouge.
    this.stablesDepuisMaj++;
    if (!nouveaux.length && !this.pistes.length && this.stablesDepuisMaj >= 3) {
      const b = p.alphaFond;
      for (let y = marge; y < h - marge; y++) {
        const o = y * w;
        for (let x = marge; x < w - marge; x++) {
          const i = o + x;
          if (!M[i]) this.ref[i] += b * (L[i] - this.ref[i]);
        }
      }
      this._majDerives();
      this.stablesDepuisMaj = 0;
    }
    return { etat: 'stable', nouveaux, candidats, signal: this.signal };
  }

  // --- Interne ---------------------------------------------------------------

  _verifierTaille(gris) {
    if (gris.length !== this.n) throw new Error(`Taille d'image inattendue : ${gris.length} au lieu de ${this.n}.`);
  }

  // Traits fins imprimés de la cible, relevés une fois sur l'image de départ : les trous comptés ensuite n'en font pas partie.
  // Un pixel est sur un trait s'il est plus clair, ou plus sombre, que les deux pixels situés à 2 px de part et d'autre,
  // en largeur ou en hauteur. Le bord du visuel et le bord d'un trou n'en sont pas : un seul côté y change.
  _marquerTraits() {
    const { w, h } = this, T = this.traits.fill(0), R = this.ref;
    const s = this.p.traitContraste * this.p.seuilMin;
    for (let y = 2; y < h - 2; y++) {
      for (let x = 2; x < w - 2; x++) {
        const i = y * w + x, v = R[i];
        const g = v - R[i - 2], d = v - R[i + 2], ht = v - R[i - 2 * w], b = v - R[i + 2 * w];
        if ((g > s && d > s) || (g < -s && d < -s) || (ht > s && b > s) || (ht < -s && b < -s)) T[i] = 1;
      }
    }
  }

  _majDerives() {
    const { w, h } = this;
    flouBoite(this.ref, w, h, this.p.rayonFond, this.refHp, this.integrale);
    const hp = this.refHp, tmin = this.tmp, mn = this.refMin, mx = this.refMax;
    for (let i = 0; i < this.n; i++) hp[i] = this.ref[i] - hp[i];
    // Minimum et maximum sur le voisinage 3 x 3, en deux passes (horizontale puis verticale).
    mn.set(hp); mx.set(hp);
    for (let y = 0; y < h; y++) {
      const o = y * w;
      for (let x = 1; x < w - 1; x++) {
        const a = hp[o + x - 1], b = hp[o + x], c = hp[o + x + 1];
        tmin[o + x] = a < b ? (a < c ? a : c) : (b < c ? b : c);
        mx[o + x] = a > b ? (a > c ? a : c) : (b > c ? b : c);
      }
      tmin[o] = hp[o]; tmin[o + w - 1] = hp[o + w - 1];
    }
    for (let y = 1; y < h - 1; y++) {
      const o = y * w;
      for (let x = 0; x < w; x++) {
        const a = tmin[o + x - w], b = tmin[o + x], c = tmin[o + x + w];
        mn[o + x] = a < b ? (a < c ? a : c) : (b < c ? b : c);
      }
    }
    tmin.set(mx);
    for (let y = 1; y < h - 1; y++) {
      const o = y * w;
      for (let x = 0; x < w; x++) {
        const a = tmin[o + x - w], b = tmin[o + x], c = tmin[o + x + w];
        mx[o + x] = a > b ? (a > c ? a : c) : (b > c ? b : c);
      }
    }
    reduire(this.ref, w, this.refPetit, this.w4, this.h4);
    let s = 0;
    for (let i = 0; i < this.refPetit.length; i++) s += this.refPetit[i];
    this.refMoyenne = s / this.refPetit.length;
  }

  _preparerCourante(gris) {
    // Gain global : ramène l'éclairage moyen de l'image courante à celui de la référence.
    let s = 0, c = 0;
    for (let i = 0; i < this.n; i += 7) { s += gris[i]; c++; }
    const moy = s / c;
    const gain = this.ref && moy > 1 ? Math.min(2, Math.max(0.5, this.refMoyenne / moy)) : 1;
    for (let i = 0; i < this.n; i++) this.cur[i] = gris[i] * gain;
    reduire(this.cur, this.w, this.curPetit, this.w4, this.h4);
    return gain;
  }

  _ecartGrossier(dx, dy, plafond) {
    const { w4, h4 } = this;
    const R = this.p.rechercheGrossiere;
    let s = 0;
    for (let y = R; y < h4 - R && s < plafond; y++) {
      const o = y * w4, oc = (y + dy) * w4 + dx;
      for (let x = R; x < w4 - R; x++) s += Math.abs(this.curPetit[oc + x] - this.refPetit[o + x]);
    }
    return s;
  }

  _estimerDecalage() {
    const { w, h, w4, h4, p } = this;
    const R = p.rechercheGrossiere;
    const aire4 = (w4 - 2 * R) * (h4 - 2 * R);
    // Recherche d'abord autour du dernier décalage connu ; recherche complète seulement si le résultat est mauvais.
    let meilleur = Infinity, bx = 0, by = 0;
    const cx = Math.max(-R, Math.min(R, Math.round(this.dernier.dx / ECHELLE)));
    const cy = Math.max(-R, Math.min(R, Math.round(this.dernier.dy / ECHELLE)));
    for (let dy = Math.max(-R, cy - 1); dy <= Math.min(R, cy + 1); dy++) {
      for (let dx = Math.max(-R, cx - 1); dx <= Math.min(R, cx + 1); dx++) {
        const s = this._ecartGrossier(dx, dy, meilleur);
        if (s < meilleur) { meilleur = s; bx = dx; by = dy; }
      }
    }
    const auBord = Math.abs(bx - cx) === 1 || Math.abs(by - cy) === 1;
    if (auBord || meilleur / aire4 > this.dernier.residu * 0.6 + 3) {
      for (let dy = -R; dy <= R; dy++) {
        for (let dx = -R; dx <= R; dx++) {
          if (Math.abs(dx - cx) <= 1 && Math.abs(dy - cy) <= 1) continue;
          const s = this._ecartGrossier(dx, dy, meilleur);
          if (s < meilleur) { meilleur = s; bx = dx; by = dy; }
        }
      }
    }
    // Affinage à pleine résolution autour du décalage grossier, un pixel sur trois.
    const m = this.marge;
    let fin = Infinity, fx = bx * ECHELLE, fy = by * ECHELLE, compte = 1;
    for (let ey = -3; ey <= 3; ey++) {
      for (let ex = -3; ex <= 3; ex++) {
        const dx = bx * ECHELLE + ex, dy = by * ECHELLE + ey;
        if (Math.abs(dx) > m - 2 || Math.abs(dy) > m - 2) continue;
        let s = 0, n = 0;
        for (let y = m; y < h - m && s < fin; y += 3) {
          const o = y * w, oc = (y + dy) * w + dx;
          for (let x = m; x < w - m; x += 3) { s += Math.abs(this.cur[oc + x] - this.ref[o + x]); n++; }
        }
        if (s < fin) { fin = s; fx = dx; fy = dy; compte = n || 1; }
      }
    }
    this.dernier = { dx: fx, dy: fy, residu: fin / compte };
    return this.dernier;
  }

  _taches() {
    const { w, h, p, marge } = this;
    const taches = [];
    const m = this.masque;
    for (let y0 = marge; y0 < h - marge; y0++) {
      for (let x0 = marge; x0 < w - marge; x0++) {
        const i0 = y0 * w + x0;
        if (m[i0] !== 1) continue;
        let sommet = 0;
        this.pile[sommet++] = i0;
        m[i0] = 2;
        let aire = 0, trait = 0, sx = 0, sy = 0, sd = 0, minx = x0, maxx = x0, miny = y0, maxy = y0;
        while (sommet > 0) {
          const i = this.pile[--sommet];
          const x = i % w, y = (i - x) / w;
          const d = this.diff[i];
          aire++; trait += this.traits[i]; sx += x * d; sy += y * d; sd += d;
          if (x < minx) minx = x; if (x > maxx) maxx = x;
          if (y < miny) miny = y; if (y > maxy) maxy = y;
          for (let j = -w; j <= w; j += w) {
            for (let k = -1; k <= 1; k++) {
              const v = i + j + k;
              if (m[v] === 1) { m[v] = 2; this.pile[sommet++] = v; }
            }
          }
        }
        taches.push({ x: sx / sd, y: sy / sd, aire, trait, sd, minx, maxx, miny, maxy });
      }
    }
    return taches;
  }

  // Réunit les morceaux voisins d'un même trou, puis applique le filtre de forme.
  _fusionner(taches) {
    const { p } = this;
    const n = taches.length;
    const parent = Array.from({ length: n }, (_, i) => i);
    const racine = (i) => { while (parent[i] !== i) { parent[i] = parent[parent[i]]; i = parent[i]; } return i; };
    const rayons = taches.map((t) => Math.sqrt(t.aire / Math.PI));
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        const a = taches[i], b = taches[j];
        if (Math.hypot(a.x - b.x, a.y - b.y) <= rayons[i] + rayons[j] + p.fusionMarge) parent[racine(j)] = racine(i);
      }
    }
    const groupes = new Map();
    for (let i = 0; i < n; i++) {
      const r = racine(i), t = taches[i];
      const g = groupes.get(r);
      if (!g) { groupes.set(r, { sx: t.x * t.aire, sy: t.y * t.aire, aire: t.aire, trait: t.trait, sd: t.sd, minx: t.minx, maxx: t.maxx, miny: t.miny, maxy: t.maxy }); continue; }
      g.sx += t.x * t.aire; g.sy += t.y * t.aire; g.aire += t.aire; g.trait += t.trait; g.sd += t.sd;
      g.minx = Math.min(g.minx, t.minx); g.maxx = Math.max(g.maxx, t.maxx);
      g.miny = Math.min(g.miny, t.miny); g.maxy = Math.max(g.maxy, t.maxy);
    }
    const sortie = [];
    for (const g of groupes.values()) {
      const lx = g.maxx - g.minx + 1, ly = g.maxy - g.miny + 1;
      const ratio = lx > ly ? lx / ly : ly / lx;
      if (g.aire < p.aireMin || g.aire > p.aireMax || ratio > p.ratioMax || g.aire / (lx * ly) < p.remplissageMin) continue;
      sortie.push({ x: g.sx / g.aire, y: g.sy / g.aire, aire: g.aire, contraste: g.sd / g.aire, trait: g.trait / g.aire });
    }
    return sortie;
  }

  _suivre(candidats, t) {
    const { p } = this;
    const nouveaux = [];
    for (const piste of this.pistes) piste.revue = false;
    for (const c of candidats) {
      let proche = null, dmin = p.toleranceSuivi;
      for (const piste of this.pistes) {
        const d = Math.hypot(piste.x - c.x, piste.y - c.y);
        if (d <= dmin) { dmin = d; proche = piste; }
      }
      if (proche) {
        proche.x = (proche.x * proche.vu + c.x) / (proche.vu + 1);
        proche.y = (proche.y * proche.vu + c.y) / (proche.vu + 1);
        proche.aire = Math.max(proche.aire, c.aire);
        proche.contraste = c.contraste; proche.trait += c.trait;
        proche.contrasteMax = Math.max(proche.contrasteMax, c.contraste);
        proche.vu++; proche.manque = 0; proche.revue = true;
      } else {
        this.pistes.push({ x: c.x, y: c.y, aire: c.aire, contraste: c.contraste, contrasteMax: c.contraste, trait: c.trait, vu: 1, manque: 0, revue: true });
      }
    }
    const gardees = [];
    for (const piste of this.pistes) {
      if (!piste.revue) { piste.manque++; if (piste.manque > 1) continue; }
      // Un vrai trou garde son contraste d'une image à l'autre ; la trace d'un objet passé s'efface.
      if (piste.vu >= p.imagesConfirmation && piste.revue && piste.contraste >= p.tenueContraste * piste.contrasteMax) {
        this._integrer(piste);
        // Trois cas où la tache confirmée n'est pas un nouveau tir :
        // - trait imprimé : la tache est faite surtout de pixels d'un trait de la cible (anneau, chiffre). C'est le trait,
        //   qui a bougé d'une fraction de pixel par rapport à l'image de départ. Un trou assez gros posé sur un trait le
        //   déborde largement ; un petit trou, non : la règle ne joue donc qu'à partir d'une largeur de trou attendue.
        //   La tache entre dans la référence sans être comptée ;
        // - morceau tardif d'un impact tout juste compté : on le rattache, la position de l'impact est corrigée ;
        // - reste de bord : petite tache au contact d'un impact déjà compté, née du bord du trou qui ne retombe pas
        //   exactement au même endroit d'une image à l'autre (surtout là où le trou coupe un trait de la cible).
        //   Elle entre dans la référence sans être comptée.
        const rp = Math.sqrt(piste.aire / Math.PI);
        let morceau = null, residu = false;
        for (const m of this.impacts) {
          if (m.manuel || !m.aire) continue;
          const rm = Math.sqrt(m.aire / Math.PI);
          const d = Math.hypot(m.x - piste.x, m.y - piste.y);
          if (t - m.t <= p.fusionDelaiMs && piste.aire <= p.fusionAireMax * m.aire && d <= rm + rp + p.fusionMarge) { morceau = m; break; }
          const plafond = Math.max(p.residuAireMax * m.aire, Math.min(p.residuAirePx, 0.5 * m.aire));
          if (piste.aire <= plafond && d <= rm * p.residuPortee + rp) residu = true;
        }
        const regleTrait = this.largeurTrouPx === null || this.largeurTrouPx >= p.traitTrouMinPx;
        if (regleTrait && piste.trait / piste.vu > p.traitPartMax) {
          this.surTraitEcartees++;
        } else if (morceau) {
          const aire = morceau.aire + piste.aire;
          morceau.x = (morceau.x * morceau.aire + piste.x * piste.aire) / aire;
          morceau.y = (morceau.y * morceau.aire + piste.y * piste.aire) / aire;
          morceau.aire = aire;
        } else if (residu) {
          this.residusEcartes++;
        } else {
          const impact = { id: this.prochainId++, x: piste.x, y: piste.y, aire: piste.aire, contraste: piste.contrasteMax, trait: piste.trait / piste.vu, t, manuel: false };
          this.impacts.push(impact);
          nouveaux.push(impact);
        }
        continue;
      }
      gardees.push(piste);
    }
    this.pistes = gardees;
    if (nouveaux.length) this.stablesDepuisMaj = 0;
    return nouveaux;
  }

  _integrer(piste) {
    // Le nouvel impact entre dans la référence : il ne sera plus signalé.
    const { w, h, marge } = this;
    const r = Math.ceil(Math.sqrt(piste.aire / Math.PI) * 1.7 + 4);
    const cx = Math.round(piste.x), cy = Math.round(piste.y);
    for (let y = Math.max(marge, cy - r); y <= Math.min(h - marge - 1, cy + r); y++) {
      for (let x = Math.max(marge, cx - r); x <= Math.min(w - marge - 1, cx + r); x++) {
        if ((x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r) this.ref[y * w + x] = this.lisse[y * w + x];
      }
    }
    this._majDerives();
  }
}

// Conversion RGBA -> niveaux de gris (luma), utilisable avec ImageData.data.
export function versGris(rgba, sortie) {
  const n = rgba.length >> 2;
  const g = sortie && sortie.length === n ? sortie : new Uint8ClampedArray(n);
  for (let i = 0, j = 0; i < n; i++, j += 4) g[i] = (rgba[j] * 77 + rgba[j + 1] * 150 + rgba[j + 2] * 29) >> 8;
  return g;
}
