// Déroulement d'une série en direct, sans aucun réglage : chercher la cible, attendre qu'elle soit stable,
// prendre l'image de départ, puis compter les nouveaux impacts.
// JavaScript pur : la même classe sert dans l'appli et au banc d'essai.

import { Detecteur } from './detecteur.js';
import { trouver, geometrie as geometrieDe } from './cibleur.js';

// Cadence d'analyse : le détecteur est réglé et vérifié à 8 images par seconde.
// À 15 images par seconde, le banc montre de faux impacts sur les traits de zone : ne pas accélérer sans refaire le banc.
export const CADENCE_MS = 125;

export const SEANCE_DEFAUT = Object.freeze({
  imagesStables: 5,      // la cible doit être revue au même endroit sur ce nombre d'images de suite
  tolCentre: 0.02,       // déplacement toléré du centre, en part du rayon du visuel (1,5 px au moins)
  tolRayon: 0.025,       // variation tolérée du rayon
  imagesReference: 8,    // nombre d'images moyennées pour l'image de départ (comme au banc du détecteur)
  margeCible: 1.06,      // un impact au-delà de ce multiple du rayon de la cible n'est pas compté
  delaiAideMs: 6000,     // après ce temps sans trouver la cible, l'appli propose de la placer à la main
  delaiInstableMs: 4000, // après ce temps d'image qui bouge pendant le comptage, l'appli propose de recadrer
  impactMinPx: 4,        // diamètre d'impact en dessous duquel le comptage n'est plus fiable
});

export class Seance {
  // modele : cible du catalogue ({ visuel_mm, zones }). calibreMm : facultatif, sert à l'avertissement d'échelle.
  constructor(largeur, hauteur, modele, options = {}) {
    this.w = largeur; this.h = hauteur;
    this.modele = modele;
    this.p = { ...SEANCE_DEFAUT, ...options };
    this.calibreMm = options.calibreMm > 0 ? options.calibreMm : 5.6;
    this.detecteur = new Detecteur(largeur, hauteur, options.detecteur || {});
    this.impacts = [];       // { n, xMm, yMm, t, id, lot } : position en millimètres autour du centre, y vers le bas
    this.horsCible = 0;
    this.lot = 0;            // change à chaque recadrage : les numéros du détecteur repartent de 1
    this._chercherDeNouveau(null);
  }

  _chercherDeNouveau(t) {
    this.etat = 'cherche';
    this.geometrie = null;
    this.suite = [];
    this.vue = null;
    this.raison = null;
    this.debutRecherche = t;
    this.nReference = 0;
    this.instableDepuis = null;
    this.manuel = false;
  }

  // Le détecteur a une règle qui ne vaut que pour des trous assez gros à l'image : la séance lui dit leur largeur attendue.
  _annoncerTrou() {
    this.detecteur.annoncerTrou(this.calibreMm / this.geometrie.mmParPixel);
  }

  get tropPetit() {
    return !!this.geometrie && this.calibreMm / this.geometrie.mmParPixel < this.p.impactMinPx;
  }

  // Position à l'écran (px de l'image analysée) de chaque impact, d'après la géométrie en cours.
  positions() {
    const g = this.geometrie;
    if (!g) return [];
    return this.impacts.map((m) => ({ n: m.n, x: g.x + m.xMm / g.mmParPixel, y: g.y + m.yMm / g.mmParPixel, t: m.t }));
  }

  // Une image de plus. Rend l'état pour l'affichage et les nouveaux impacts comptés.
  traiter(gris, t = 0) {
    if (this.etat === 'cherche') return this._chercher(gris, t);
    if (this.etat === 'reference') return this._referencer(gris, t);
    return this._compter(gris, t);
  }

  _sortie(plus = {}) {
    return { etat: this.etat, geometrie: this.geometrie, vue: this.vue, raison: this.raison, nouveaux: [], aide: false, instable: false, tropPetit: this.tropPetit, ...plus };
  }

  _chercher(gris, t) {
    if (this.debutRecherche === null) this.debutRecherche = t;
    const r = trouver(gris, this.w, this.h, this.modele);
    const aide = t - this.debutRecherche >= this.p.delaiAideMs;
    if (!r.trouve) {
      this.suite = [];
      this.vue = null;
      this.raison = r.raison;
      return this._sortie({ aide });
    }
    this.vue = r;
    this.raison = null;
    this.suite.push(r);
    if (this.suite.length > this.p.imagesStables) this.suite.shift();
    if (this.suite.length < this.p.imagesStables) return this._sortie({ aide: false, progression: this.suite.length / this.p.imagesStables });
    const n = this.suite.length;
    let mx = 0, my = 0, mr = 0;
    for (const s of this.suite) { mx += s.x / n; my += s.y / n; mr += s.rayon / n; }
    const tolC = Math.max(1.5, this.p.tolCentre * mr);
    const stable = this.suite.every((s) => Math.hypot(s.x - mx, s.y - my) <= tolC && Math.abs(s.rayon - mr) <= this.p.tolRayon * mr);
    if (!stable) { this.raison = 'bouge'; return this._sortie({ progression: 0.5 }); }
    this.geometrie = geometrieDe({ x: mx, y: my, rayon: mr }, this.modele);
    this._annoncerTrou();
    this._commencerReference(gris);
    return this._sortie();
  }

  _commencerReference(gris) {
    this.lot++;
    this.detecteur.reinitialiser();
    this.detecteur.commencerReference(gris);
    this.nReference = 1;
    this.etat = 'reference';
  }

  _referencer(gris, t) {
    if (this.nReference === 0) { this._commencerReference(gris); return this._sortie(); }
    this.detecteur.ajouterReference(gris);
    this.nReference++;
    if (this.nReference >= this.p.imagesReference) {
      this.detecteur.terminerReference();
      // L'image de départ est la moyenne de plusieurs images : moins de bruit, et c'est dans son repère que les impacts
      // seront placés. La cible y est donc cherchée une dernière fois, pour que centre et impacts parlent du même repère.
      if (!this.manuel) {
        const g = this.geometrie, r = trouver(this.detecteur.ref, this.w, this.h, this.modele);
        if (r.trouve && Math.hypot(r.x - g.x, r.y - g.y) <= Math.max(3, 0.04 * g.rayon) && Math.abs(r.rayon / g.rayon - 1) <= 0.04) {
          this.geometrie = geometrieDe(r, this.modele);
          this._annoncerTrou();
          this.vue = r;
        }
      }
      this.etat = 'compte';
      this.debutCompte = t;
      this.instableDepuis = null;
    }
    return this._sortie();
  }

  _compter(gris, t) {
    const res = this.detecteur.traiter(gris, t);
    const g = this.geometrie;
    const nouveaux = [];
    for (const m of res.nouveaux) {
      if (Math.hypot(m.x - g.x, m.y - g.y) > g.rayonCible * this.p.margeCible) {
        this.detecteur.annuler(m.id);
        this.horsCible++;
        continue;
      }
      const impact = { n: this.impacts.length + 1, xMm: (m.x - g.x) * g.mmParPixel, yMm: (m.y - g.y) * g.mmParPixel, t, id: m.id, lot: this.lot };
      this.impacts.push(impact);
      nouveaux.push(impact);
    }
    const instable = res.etat === 'instable';
    if (instable) { if (this.instableDepuis === null) this.instableDepuis = t; } else this.instableDepuis = null;
    const recadrer = this.instableDepuis !== null && t - this.instableDepuis >= this.p.delaiInstableMs;
    return this._sortie({ nouveaux, instable, recadrer, signal: res.signal });
  }

  // Placement à la main : le centre du rond noir, puis un point de son bord (px de l'image analysée).
  placerALaMain(centre, bord) {
    const rayon = Math.hypot(bord.x - centre.x, bord.y - centre.y);
    if (!(rayon >= 8)) throw new Error('Touche le bord du rond noir, pas son centre.');
    this.geometrie = geometrieDe({ x: centre.x, y: centre.y, rayon }, this.modele);
    this._annoncerTrou();
    this.vue = { ...this.geometrie, trouve: true, confiance: 1 };
    this.manuel = true;
    this.raison = null;
    this.nReference = 0;
    this.etat = 'reference';
  }

  // La cible a bougé dans l'image : on la cherche de nouveau. Les impacts déjà comptés sont gardés.
  recadrer(t = null) {
    this._chercherDeNouveau(t);
  }

  annulerDernier() {
    const dernier = this.impacts.pop();
    if (!dernier) return null;
    if (dernier.lot === this.lot) this.detecteur.annuler(dernier.id);
    return dernier;
  }
}

// Zone carrée de l'image d'origine à analyser de plus près, une fois la cible trouvée dans la vue d'ensemble.
// Sert à gagner en définition quand la cible est petite à l'image : aucun réglage n'est demandé au tireur.
// vue : { x, y, c } zone carrée de la vidéo qui a donné l'image analysée (px de la vidéo), cote : côté de l'image analysée.
// Rend null si la cible occupe déjà assez de place.
export function zoneRapprochee(geometrie, vue, cote, largeurVideo, hauteurVideo, { occupation = 0.8, marge = 1.12, coteMin = 96 } = {}) {
  const diametre = 2 * geometrie.rayonCible;
  if (diametre >= occupation * cote) return null;
  const k = vue.c / cote;                       // px de la vidéo par px analysé
  let c = Math.max(coteMin, Math.max(diametre * marge, 2 * geometrie.rayon * 1.6) * k);
  c = Math.min(c, largeurVideo, hauteurVideo);
  if (c >= vue.c * 0.9) return null;            // gain trop faible pour changer de cadrage
  const cx = vue.x + geometrie.x * k, cy = vue.y + geometrie.y * k;
  const x = Math.min(Math.max(0, cx - c / 2), largeurVideo - c);
  const y = Math.min(Math.max(0, cy - c / 2), hauteurVideo - c);
  return { x: Math.round(x), y: Math.round(y), c: Math.round(c) };
}
