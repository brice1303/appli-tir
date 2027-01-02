// Scène d'essai : une cible du catalogue dessinée par le simulateur.
// Sert au tir simulé de l'appli (« Essayer sans caméra ») et au banc d'essai. JavaScript pur.
// Un résultat obtenu ici n'est pas un résultat de terrain.

import { Simulateur } from './simulateur.js';
import { diametreCible } from './cibleur.js';

// Calibre utilisé pour les trous simulés, par cible.
export const CALIBRE_ESSAI = Object.freeze({
  'carabine-10m': 4.5, 'pistolet-10m': 4.5, c50: 5.6, 'pistolet-vitesse-25m': 5.6, 'carabine-50m': 5.6, 'carabine-300m': 7.8, 'c200-50': 5.6,
});

// Échelle de la scène : toute la cible à l'image si les trous restent assez gros, sinon un plan plus serré.
// Dans tous les cas le rond noir tient en entier dans l'image : c'est lui que l'appli cherche.
export function echelleEssai(modele, cote, calibreMm) {
  // Trous de 7 à 18 px de large : la plage où le détecteur a été vérifié au banc.
  const serre = Math.min(Math.max(diametreCible(modele) / (0.86 * cote), calibreMm / 18), calibreMm / 7);
  return Math.max(serre, modele.visuel_mm / (0.8 * cote));
}

export function simulateurPour(modele, options = {}) {
  const cote = options.cote || 480;
  const calibreMm = options.calibreMm || CALIBRE_ESSAI[modele.id] || 5.6;
  const mmParPixel = options.mmParPixel || echelleEssai(modele, cote, calibreMm);
  return new Simulateur({
    largeur: cote, hauteur: cote, mmParPixel, calibreMm,
    rayonNoirMm: modele.visuel_mm / 2,
    rayonsAnneauxMm: modele.zones.map((z) => z.diametre_mm / 2),
    cartonMm: modele.carton_mm || null,
    ...(options.simu || {}),
  });
}
