// Outils communs aux tests et au banc : catalogue, transformations d'image.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const ici = dirname(fileURLToPath(import.meta.url));
export const CATALOGUE = JSON.parse(readFileSync(join(ici, '../../app/donnees/cibles.json'), 'utf8')).cibles;
export const CIBLES_V1 = CATALOGUE.filter((c) => c.version === 'V1' && c.famille === 'zones');
export const cible = (id) => CATALOGUE.find((c) => c.id === id);

// Écrase l'image dans sa largeur : une cible vue de travers devient ovale. rapport < 1.
export function ecraser(gris, w, h, rapport) {
  const out = new Uint8ClampedArray(w * h);
  const cx = w / 2;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const xs = cx + (x - cx) / rapport;
    const x0 = Math.floor(xs);
    out[y * w + x] = x0 < 0 || x0 >= w - 1 ? 200 : gris[y * w + x0] * (1 - (xs - x0)) + gris[y * w + x0 + 1] * (xs - x0);
  }
  return out;
}

// Éclairage en pente : de `bas` à gauche à 1 à droite.
export function pente(gris, w, h, bas) {
  const out = new Uint8ClampedArray(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) out[y * w + x] = gris[y * w + x] * (bas + (1 - bas) * x / (w - 1));
  return out;
}

// Ombre portée sur la moitié basse, à bord doux.
export function ombre(gris, w, h, force) {
  const out = new Uint8ClampedArray(w * h);
  for (let y = 0; y < h; y++) {
    const k = 1 - force * Math.min(1, Math.max(0, (y - h * 0.5) / 12 + 0.5));
    for (let x = 0; x < w; x++) out[y * w + x] = gris[y * w + x] * k;
  }
  return out;
}

// Flou moyen de rayon r (mise au point imparfaite).
export function flou(gris, w, h, r) {
  const tmp = new Float32Array(w * h), out = new Uint8ClampedArray(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let s = 0, n = 0;
    for (let i = -r; i <= r; i++) { const xx = x + i; if (xx >= 0 && xx < w) { s += gris[y * w + xx]; n++; } }
    tmp[y * w + x] = s / n;
  }
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let s = 0, n = 0;
    for (let j = -r; j <= r; j++) { const yy = y + j; if (yy >= 0 && yy < h) { s += tmp[yy * w + x]; n++; } }
    out[y * w + x] = s / n;
  }
  return out;
}
