// Fait tourner toute l'analyse d'une photo (repérage, redressement, puis impacts quand le module existe) hors du navigateur.
// Entrée : JSON { modele, photos: [{ nom, brut, w, h }] }, « brut » = RGBA. Sortie : JSON, positions en px de la photo d'origine.
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { trouver } from '../../app/js/vision/cibleur.js';
import { redresser, transformationSimple } from '../../app/js/vision/redresseur.js';

const ICI = dirname(fileURLToPath(import.meta.url));
const PRINCIPAL = process.argv[1] && process.argv[1].endsWith("analyser.mjs");
const entree = PRINCIPAL ? JSON.parse(readFileSync(process.argv[2], "utf8")) : { modele: "c50", photos: [] };
const modele = JSON.parse(readFileSync(join(ICI, '../../app/donnees/cibles.json'), 'utf8')).cibles.find((c) => c.id === entree.modele);
const photo = existsSync(join(ICI, '../../app/js/vision/photo.js')) ? await import('../../app/js/vision/photo.js') : null;
const ecran = existsSync(join(ICI, '../../app/js/ecran-photo.js')) ? await import('../../app/js/ecran-photo.js').catch(() => null) : null;
// Plus grand côté de l'image analysée, comme dans l'appli (COTE_PHOTO de app/js/ecran-photo.js). COTE_MAX=<n> dans l'environnement
// permet de mesurer une autre taille sans toucher à l'appli.
// SEUILS=<k> dans l'environnement : mesurer l'analyse avec des seuils de détection multipliés par k, sans toucher à l'appli.
const seuils = (k) => (k > 0 && k !== 1 ? Object.fromEntries(['ecartNoir', 'ecartChaud', 'ecartClairSombre', 'ecartClairClair', 'sombreMin'].map((c) => [c, photo.PHOTO_DEFAUT[c] * k])) : {});
export const COTE_MAX = Number(process.env.COTE_MAX) || 2600;

export function reduire(rgba, w, h, coteMax = COTE_MAX) {
  const k = Math.max(1, Math.max(w, h) / coteMax), w2 = Math.round(w / k), h2 = Math.round(h / k), sortie = new Uint8ClampedArray(w2 * h2 * 4);
  for (let j = 0; j < h2; j++) {
    const y0 = Math.floor(j * k), y1 = Math.max(y0 + 1, Math.min(h, Math.floor((j + 1) * k)));
    for (let i = 0; i < w2; i++) {
      const x0 = Math.floor(i * k), x1 = Math.max(x0 + 1, Math.min(w, Math.floor((i + 1) * k)));
      let r = 0, g = 0, b = 0, n = 0;
      for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const p = (y * w + x) * 4; r += rgba[p]; g += rgba[p + 1]; b += rgba[p + 2]; n++; }
      const q = (j * w2 + i) * 4; sortie[q] = r / n; sortie[q + 1] = g / n; sortie[q + 2] = b / n; sortie[q + 3] = 255;
    }
  }
  return { rgba: sortie, w: w2, h: h2, k };
}

const gris = (rgba) => { const g = new Uint8ClampedArray(rgba.length >> 2); for (let i = 0, j = 0; i < g.length; i++, j += 4) g[i] = (rgba[j] * 77 + rgba[j + 1] * 150 + rgba[j + 2] * 29) >> 8; return g; };
const arr = (v, d = 2) => (Number.isFinite(v) ? +v.toFixed(d) : null);

const resultats = [];
for (const ph of entree.photos) {
  const t0 = performance.now();
  const im = reduire(readFileSync(ph.brut), ph.w, ph.h), g = gris(im.rgba);
  const c = trouver(g, im.w, im.h, modele);
  const ligne = { nom: ph.nom, echelle: arr(im.k, 4), trouve: c.trouve, raison: c.raison || null };
  if (c.trouve) {
    const R = redresser(g, im.w, im.h, c, modele), S = transformationSimple(c, modele);
    ligne.cercle = { x: arr(c.x * im.k), y: arr(c.y * im.k), rayon: arr(c.rayon * im.k) };
    ligne.redressement = { redresse: R.redresse, raison: R.raison, residu_mm: arr(R.residuMm, 3), cercles: R.cercles, mm_par_px_photo: arr(R.mmParPixel / im.k, 4) };
    const trace = (T) => modele.zones.map((z) => ({ valeur: z.valeur, diametre_mm: z.diametre_mm, points: Array.from({ length: 90 }, (_, i) => { const th = 2 * Math.PI * i / 90, q = T.versPx(z.diametre_mm / 2 * Math.cos(th), z.diametre_mm / 2 * Math.sin(th)); return [arr(q.x * im.k, 1), arr(q.y * im.k, 1)]; }) }));
    ligne.anneaux_simple = trace(S); ligne.anneaux_redresses = trace(R.transformation);
    const o = R.transformation.versPx(0, 0); ligne.centre = [arr(o.x * im.k, 1), arr(o.y * im.k, 1)];
    if (photo) {
      const journal = [];
      // MM_PAR_PIXEL=<n> dans l'environnement : mesurer une autre définition de la planche sans toucher à l'appli.
      const A = photo.analyserPhoto(im.rgba, im.w, im.h, R.transformation, modele, { ...(ph.calibreMm ? { calibreMm: ph.calibreMm } : {}), ...(Number(process.env.MM_PAR_PIXEL) ? { mmParPixel: Number(process.env.MM_PAR_PIXEL) } : {}), ...seuils(Number(process.env.SEUILS)), journal });
      ligne.doubles = journal.map((d) => { const px = R.transformation.versPx(d.x, d.y); return { ...d, px: [arr(px.x * im.k, 1), arr(px.y * im.k, 1)] }; });
      ligne.impacts = A.impacts.map((q) => { const px = R.transformation.versPx(q.x, q.y); return { x_mm: arr(q.x, 1), y_mm: arr(q.y, 1), doute: q.doute, px: [arr(px.x * im.k, 1), arr(px.y * im.k, 1)] }; });
      ligne.analyse = A.infos;
      ligne.mal_vue = ecran ? ecran.malVue(A.infos, ph.calibreMm || 0) : null;   // l'alerte « je vois mal les trous » de l'appli, avec sa propre règle
      ligne.candidats = A.candidats.map((q) => ({ x_mm: arr(q.x, 1), y_mm: arr(q.y, 1), exces: q.exces }));
    }
  }
  ligne.duree_ms = Math.round(performance.now() - t0);
  resultats.push(ligne);
}
if (PRINCIPAL) process.stdout.write(JSON.stringify({ modele: { id: modele.id, visuel_mm: modele.visuel_mm }, resultats }));
