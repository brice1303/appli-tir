// Sons du minuteur : des bips fabriqués par le téléphone, et les sons que le tireur importe de ses fichiers.
// Aucun fichier son n'est livré avec l'appli. Un son importé est gardé sur le téléphone et marche sans réseau.
import * as base from './base.js';

// Chaque bip : [fréquence en hertz, départ en secondes, durée en secondes].
const FORMES = {
  'bip-court': [[880, 0, 0.15]],
  'bip-long': [[880, 0, 0.8]],
  'bip-grave': [[392, 0, 0.3]],
  'bip-grave-long': [[330, 0, 0.9]],
  'double-bip': [[880, 0, 0.14], [880, 0.26, 0.14]],
  'triple-bip': [[988, 0, 0.12], [988, 0.2, 0.12], [988, 0.4, 0.3]],
};
export const TAILLE_MAX = 2 * 1024 * 1024;   // octets
export const DUREE_MAX_S = 8;                 // un son importé plus long est coupé
export const IMPORTES_MAX = 12;

let ctx = null, enCours = [];
const tampons = new Map();
// Ce qui a été demandé, pour les essais automatiques : { son, ok, pourquoi, t }. Entendre vraiment le son se vérifie sur le téléphone.
export const journal = [];
function noter(son, ok, pourquoi = '') {
  journal.push({ son, ok, pourquoi, t: Math.round(performance.now()) });
  if (journal.length > 300) journal.shift();
}

const Classe = () => globalThis.AudioContext || globalThis.webkitAudioContext;
export const sonPossible = () => !!Classe();
export const sonAutorise = () => !!ctx && ctx.state === 'running';

function contexte() {
  if (!ctx && Classe()) { try { ctx = new (Classe())(); } catch { ctx = null; } }
  return ctx;
}

// À appeler pendant un geste du tireur (un toucher) : un téléphone n'autorise le son qu'à ce moment-là.
export async function reveiller() {
  if (!contexte()) return false;
  try { if (ctx.state !== 'running') await ctx.resume(); } catch { /* le navigateur refuse : on continue sans son */ }
  return ctx.state === 'running';
}

function taire() {
  for (const n of enCours) { try { n.stop(); } catch { /* déjà arrêté */ } }
  enCours = [];
}

function bip(forme) {
  const t0 = ctx.currentTime + 0.01;
  for (const [hz, quand, duree] of forme) {
    const osc = ctx.createOscillator(), gain = ctx.createGain(), d = t0 + quand;
    osc.type = 'square'; osc.frequency.value = hz;
    gain.gain.setValueAtTime(0, d); gain.gain.linearRampToValueAtTime(0.5, d + 0.01);
    gain.gain.setValueAtTime(0.5, d + duree - 0.02); gain.gain.linearRampToValueAtTime(0, d + duree);
    osc.connect(gain); gain.connect(ctx.destination);
    osc.start(d); osc.stop(d + duree + 0.02);
    enCours.push(osc);
  }
}

function lire(tampon) {
  const source = ctx.createBufferSource();
  source.buffer = tampon; source.connect(ctx.destination);
  source.start(ctx.currentTime + 0.01, 0, DUREE_MAX_S);
  enCours.push(source);
}

// Les anciens Safari ne rendent pas de promesse : les deux formes sont prises.
const decoder = (octets) => new Promise((ok, ko) => {
  const r = contexte().decodeAudioData(octets, ok, ko);
  if (r && r.catch) r.catch(ko);
});

// Prépare à l'avance les sons importés d'un programme, pour qu'ils partent à l'heure. Rend ceux qui manquent.
export async function preparer(liste) {
  const manquants = [];
  if (!contexte()) return manquants;
  for (const son of new Set(liste)) {
    if (typeof son !== 'string' || !son.startsWith('son:') || tampons.has(son)) continue;
    try {
      const garde = await base.lireReglage(son);
      if (!garde || !garde.octets) { manquants.push(son); continue; }
      tampons.set(son, await decoder(garde.octets.slice(0)));
    } catch { manquants.push(son); }
  }
  return manquants;
}

// Joue un son : « aucun », un bip fourni, ou « son:… » pour un son importé. Le son précédent est coupé.
export function jouer(son) {
  if (!son || son === 'aucun') { noter('aucun', true); return; }
  if (!sonAutorise()) { noter(son, false, 'son non autorisé'); return; }
  taire();
  if (FORMES[son]) { bip(FORMES[son]); noter(son, true); return; }
  const tampon = tampons.get(son);
  if (tampon) { lire(tampon); noter(son, true); return; }
  // Son importé introuvable (supprimé depuis) : un bip court, pour que l'étape ne passe pas en silence.
  bip(FORMES['bip-court']); noter(son, false, 'son introuvable, bip court à la place');
}

export async function listerImportes() { return (await base.lireReglage('sons', [])) || []; }

// Garde dans l'appli un fichier audio choisi par le tireur. Rend { id, nom, duree_s }, ou lève une erreur qui dit quoi faire.
export async function importer(fichier) {
  if (!fichier) throw new Error('Aucun fichier choisi.');
  if (!/^audio\//.test(fichier.type || '') && !/\.(mp3|m4a|aac|wav|ogg|oga|caf|aiff?|flac)$/i.test(fichier.name || '')) throw new Error('Ce fichier n\'est pas un son. Choisis un fichier audio, par exemple un MP3, un M4A ou un WAV.');
  if (fichier.size > TAILLE_MAX) throw new Error(`Ce son est trop gros (plus de 2 Mo). Choisis un son court : seules les ${DUREE_MAX_S} premières secondes sont jouées.`);
  if (!contexte()) throw new Error('Ce navigateur ne sait pas jouer de son ici.');
  const liste = await listerImportes();
  if (liste.length >= IMPORTES_MAX) throw new Error(`Tu as déjà ${IMPORTES_MAX} sons importés. Supprimes-en un pour en ajouter un autre.`);
  const octets = await fichier.arrayBuffer();
  let tampon;
  try { tampon = await decoder(octets.slice(0)); } catch { throw new Error('Ce fichier ne se lit pas sur ce téléphone. Essaie un MP3, un M4A ou un WAV.'); }
  const id = base.identifiant(), brut = String(fichier.name || '').replace(/\.[^.]+$/, '').trim().slice(0, 40);
  const fiche = { id, nom: base.nomLibre(brut || 'Mon son', liste), duree_s: Math.round(tampon.duration * 10) / 10 };
  await base.ecrireReglage(`son:${id}`, { type: fichier.type || '', octets });
  await base.ecrireReglage('sons', [...liste, fiche]);
  tampons.set(`son:${id}`, tampon);
  return fiche;
}

export async function supprimerImporte(id) {
  await base.ecrireReglage('sons', (await listerImportes()).filter((s) => s.id !== id));
  await base.ecrireReglage(`son:${id}`, null);
  tampons.delete(`son:${id}`);
}
