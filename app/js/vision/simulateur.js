// Simulateur de cible filmée, avec vérité terrain.
// Sert au banc d'essai (Node) et au mode démonstration de l'appli. JavaScript pur.
//
// Ce qu'il imite : cible papier à anneaux, trous qui apparaissent à des instants connus, bruit du capteur,
// tremblement de l'image, secousse au départ du coup, dérive lente de l'éclairage, mouche qui passe, main devant.
// Ce qu'il n'imite pas : une vraie optique, la mise au point, le papier qui bat au vent, les ombres portées.

export function generateur(graine) {
  let a = (graine >>> 0) || 1;
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const SIMU_DEFAUT = Object.freeze({
  largeur: 480,
  hauteur: 480,
  graine: 1,
  mmParPixel: 0.5,     // échelle de la scène : 1 px = 0,5 mm
  calibreMm: 5.6,      // diamètre du trou (.22 LR)
  bruit: 3,            // écart-type du bruit du capteur, en niveaux de gris
  tremblement: 1.2,    // amplitude du tremblement de l'image, en px
  derive: 0.06,        // amplitude de la dérive d'éclairage (part du niveau)
  recul: 14,           // secousse au départ du coup, en px
  dureeRecul: 350,     // durée de la secousse, en ms
  contrasteNoir: 55,   // éclaircissement du bord d'un trou dans le noir
  rayonNoirMm: 30,     // rayon du visuel noir
  pasAnneauMm: 10,     // écart entre deux anneaux
  nbAnneaux: 11,
  rayonsAnneauxMm: null, // rayons des traits de zone ; s'ils sont donnés, ils remplacent pasAnneauMm et nbAnneaux
  centre: null,          // centre de la cible dans l'image, en px ; par défaut le milieu
  cartonMm: null,        // [largeur, hauteur] du carton ; au-delà, on voit le fond
  fondNiveau: 96,        // niveau de gris du fond derrière le carton
  largeurTrait: 1.2,     // demi-largeur (px) des traits de zone
});

export class Simulateur {
  constructor(options = {}) {
    this.o = { ...SIMU_DEFAUT, ...options };
    const { largeur: w, hauteur: h } = this.o;
    this.w = w; this.h = h;
    this.cx = this.o.centre ? this.o.centre.x : w / 2;
    this.cy = this.o.centre ? this.o.centre.y : h / 2;
    this.alea = generateur(this.o.graine);
    // Générateur à part pour la position des tirs : elle ne dépend pas du nombre d'images déjà produites.
    this.aleaTirs = generateur(this.o.graine * 7717 + 101);
    this.phases = Array.from({ length: 6 }, () => this.alea() * Math.PI * 2);
    this.tirs = [];
    this.distractions = [];
    this.base = this._dessinerCible();
    this.scene = Float32Array.from(this.base);
    this.tirsAppliques = 0;
    this.dernierT = -Infinity;
    this.tampon = new Uint8ClampedArray(w * h);
  }

  get verite() { return this.tirs.map(({ t, x, y }) => ({ t, x, y })); }
  get rayonTrouPx() { return this.o.calibreMm / 2 / this.o.mmParPixel; }
  get centre() { return { x: this.cx, y: this.cy }; }

  ajouterTir(t, x, y) {
    this.tirs.push({ t, x, y, angle: this.aleaTirs() * Math.PI * 2 });
    this.tirs.sort((a, b) => a.t - b.t);
    this._reconstruire();
    return this;
  }

  // n tirs dispersés autour d'un point, espacés dans le temps, sans recouvrement entre trous.
  tirsAleatoires(n, { debut = 2000, intervalle = 3000, dispersionMm = 25, centreMm = { x: 0, y: 0 } } = {}) {
    const r = this.rayonTrouPx;
    let essais = 0;
    for (let i = 0; i < n && essais < 5000; essais++) {
      const a = this.aleaTirs() * Math.PI * 2;
      const d = Math.sqrt(this.aleaTirs()) * dispersionMm / this.o.mmParPixel;
      const x = this.cx + centreMm.x / this.o.mmParPixel + Math.cos(a) * d;
      const y = this.cy - centreMm.y / this.o.mmParPixel + Math.sin(a) * d;
      if (this.tirs.some((q) => Math.hypot(q.x - x, q.y - y) < 2 * r + 3)) continue;
      this.tirs.push({ t: debut + i * intervalle, x, y, angle: this.aleaTirs() * Math.PI * 2 });
      i++;
    }
    this.tirs.sort((a, b) => a.t - b.t);
    this._reconstruire();
    return this;
  }

  // type 'mouche' : petite tache sombre qui traverse ; type 'main' : grande zone sombre devant la cible.
  ajouterDistraction(type, t0, t1) {
    this.distractions.push({ type, t0, t1, y: this.cy + (this.aleaTirs() - 0.5) * this.h * 0.4 });
    return this;
  }

  image(t) {
    const { w, h, o } = this;
    if (t < this.dernierT) this._reconstruire();
    while (this.tirsAppliques < this.tirs.length && this.tirs[this.tirsAppliques].t <= t) {
      this._percer(this.tirs[this.tirsAppliques++]);
    }
    this.dernierT = t;

    // Tremblement : somme de sinusoïdes lentes, plus la secousse des coups récents.
    const s = t / 1000, ph = this.phases;
    let jx = o.tremblement * (0.6 * Math.sin(s * 2.1 + ph[0]) + 0.4 * Math.sin(s * 5.3 + ph[1]));
    let jy = o.tremblement * (0.6 * Math.sin(s * 1.7 + ph[2]) + 0.4 * Math.sin(s * 4.6 + ph[3]));
    for (const tir of this.tirs) {
      const dt = t - tir.t;
      if (dt >= 0 && dt < o.dureeRecul) {
        const a = o.recul * Math.exp(-dt / (o.dureeRecul / 4));
        jx += a * Math.cos(tir.angle + dt / 25);
        jy += a * Math.sin(tir.angle + dt / 25);
      }
    }
    const gain0 = 1 + o.derive * Math.sin(s * 0.7 + ph[4]);
    const ix = Math.floor(jx), iy = Math.floor(jy);
    const fx = jx - ix, fy = jy - iy;
    const sc = this.scene, out = this.tampon, alea = this.alea;
    const p00 = (1 - fx) * (1 - fy), p10 = fx * (1 - fy), p01 = (1 - fx) * fy, p11 = fx * fy;
    for (let y = 0; y < h; y++) {
      const y0 = Math.min(h - 1, Math.max(0, y + iy)), y1 = Math.min(h - 1, y0 + 1);
      for (let x = 0; x < w; x++) {
        const x0 = Math.min(w - 1, Math.max(0, x + ix)), x1 = Math.min(w - 1, x0 + 1);
        const v = sc[y0 * w + x0] * p00 + sc[y0 * w + x1] * p10 + sc[y1 * w + x0] * p01 + sc[y1 * w + x1] * p11;
        const gain = gain0 + 0.04 * (x / w - 0.5);
        const bruit = (alea() + alea() + alea() - 1.5) * 2 * o.bruit;
        out[y * w + x] = v * gain + bruit;
      }
    }
    for (const d of this.distractions) {
      if (t < d.t0 || t > d.t1) continue;
      const k = (t - d.t0) / (d.t1 - d.t0);
      if (d.type === 'mouche') this._disque(out, w * (0.15 + 0.7 * k), d.y + 12 * Math.sin(k * 9), 4.5, 30);
      else this._rectangle(out, 0, Math.floor(h * 0.45), w, h, 60);
    }
    return out;
  }

  // --- Interne ---------------------------------------------------------------

  _dessinerCible() {
    const { w, h, o } = this;
    const img = new Float32Array(w * h);
    const texture = generateur(o.graine * 7919 + 13);
    const rNoir = o.rayonNoirMm / o.mmParPixel;
    const pas = o.pasAnneauMm / o.mmParPixel;
    const rayons = o.rayonsAnneauxMm ? o.rayonsAnneauxMm.map((mm) => mm / o.mmParPixel) : null;
    const demiL = o.cartonMm ? o.cartonMm[0] / 2 / o.mmParPixel : Infinity;
    const demiH = o.cartonMm ? o.cartonMm[1] / 2 / o.mmParPixel : Infinity;
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const r = Math.hypot(x - this.cx, y - this.cy);
        const dansNoir = r <= rNoir;
        let v = dansNoir ? 38 : 218;
        // Anneaux : trait fin, clair dans le noir, sombre sur le papier.
        let ecart = Infinity;
        if (rayons) {
          for (const rr of rayons) { const e = Math.abs(r - rr); if (e < ecart) ecart = e; }
        } else {
          const k = Math.round(r / pas);
          if (k >= 1 && k <= o.nbAnneaux) ecart = Math.abs(r - k * pas);
        }
        if (ecart < o.largeurTrait) {
          const trait = dansNoir ? 175 : 70;
          v += (trait - v) * Math.max(0, 1 - ecart / o.largeurTrait);
        }
        // Bord du visuel adouci.
        if (Math.abs(r - rNoir) < 0.8) v = 38 + (218 - 38) * Math.min(1, Math.max(0, (r - rNoir + 0.8) / 1.6));
        if (Math.abs(x - this.cx) > demiL || Math.abs(y - this.cy) > demiH) v = o.fondNiveau;
        img[y * w + x] = v + (texture() - 0.5) * 4;
      }
    }
    return img;
  }

  _reconstruire() {
    this.scene.set(this.base);
    this.tirsAppliques = 0;
    this.dernierT = -Infinity;
  }

  _percer(tir) {
    const { w, h, o } = this;
    const r = this.rayonTrouPx;
    const rNoir = o.rayonNoirMm / o.mmParPixel;
    const b = Math.ceil(r + 3);
    for (let y = Math.max(0, Math.floor(tir.y - b)); y <= Math.min(h - 1, Math.ceil(tir.y + b)); y++) {
      for (let x = Math.max(0, Math.floor(tir.x - b)); x <= Math.min(w - 1, Math.ceil(tir.x + b)); x++) {
        const d = Math.hypot(x - tir.x, y - tir.y);
        const i = y * w + x;
        const dansNoir = Math.hypot(x - this.cx, y - this.cy) <= rNoir;
        if (d <= r) {
          // Intérieur du trou : sombre sur papier, un peu plus clair que le visuel dans le noir.
          const fond = dansNoir ? 38 + o.contrasteNoir * 0.6 : 24;
          const bord = Math.min(1, Math.max(0, r - d));
          this.scene[i] += (fond - this.scene[i]) * bord;
        } else if (d <= r + 1.6) {
          // Lèvre déchirée : claire dans le noir, grisée sur le papier.
          const k = 1 - (d - r) / 1.6;
          this.scene[i] += (dansNoir ? o.contrasteNoir : -30) * k;
        }
      }
    }
  }

  _disque(out, cx, cy, r, valeur) {
    const { w, h } = this;
    for (let y = Math.max(0, Math.floor(cy - r)); y <= Math.min(h - 1, Math.ceil(cy + r)); y++) {
      for (let x = Math.max(0, Math.floor(cx - r)); x <= Math.min(w - 1, Math.ceil(cx + r)); x++) {
        if (Math.hypot(x - cx, y - cy) <= r) out[y * w + x] = valeur;
      }
    }
  }

  _rectangle(out, x0, y0, x1, y1, valeur) {
    const { w } = this;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) out[y * w + x] = valeur;
  }
}
