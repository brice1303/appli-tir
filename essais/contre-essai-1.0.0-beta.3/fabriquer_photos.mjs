// Contre-essai 1.0.0-beta.3 : photos de synthèse du TESTEUR (autres biais, autres trous, autres calibres que ceux de l'équipe).
//     node fabriquer_photos.mjs <dossier de sortie>   (fichiers .rgba bruts + verite.json ; aucune image n'est gardée dans mon dossier)
import { writeFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { vue, photoSynthetique, C50 } from '/home/claude/clone-tir/essais/node/outils-photo.mjs';

const dossier = process.argv[2], verite = {};
const catalogue = JSON.parse(readFileSync('/home/claude/clone-tir/app/donnees/cibles.json', 'utf8')).cibles;
const P10 = catalogue.find((c) => c.id === 'pistolet-10m');
const BRUN = [150, 112, 78], BRUN2 = [125, 90, 60], SOMBRE = [40, 38, 36], SOMBRE2 = [48, 42, 40], NOIR = [40, 40, 42];
// genre : clair (trou clair sur le noir), brun (sur le noir), brunClair (brun sur le carton clair), sombre (sombre sur le clair), amas, invisible (noir sur noir)
const t = (x, y, genre, teinte) => ({ x, y, genre, ...(teinte ? { teinte } : {}) });
const ecrire = (nom, v, options, modele = 'c50') => {
  writeFileSync(join(dossier, `${nom}.rgba`), photoSynthetique(v, options));
  verite[nom] = { w: v.w, h: v.h, modele, trouMm: options.trouMm || 9, impacts: options.impacts || [], pastille: options.pastille || null };
};

// A1 : biais vers la gauche, calibre 5,6 ; amas de 3 trous qui se touchent.
ecrire('a1_biais_gauche_56', vue({ w: 1200, h: 1500, cx: 590, cy: 760, rayonPx: 210, biais: [-0.05, 0.03] }), { trouMm: 5.6, impacts: [
  t(-30, -22, 'clair'), t(18, -41, 'clair'), t(52, 12, 'clair'), t(-61, 38, 'clair'), t(8, 70, 'clair'), t(-12, 9, 'clair'),
  t(33, -70, 'brun', BRUN), t(-75, -20, 'brun', BRUN2),
  t(-120, 60, 'sombre', SOMBRE), t(95, -130, 'sombre', SOMBRE2), t(140, 40, 'brunClair', BRUN2),
  t(20, 30, 'amas'), t(25.5, 31, 'amas'), t(22.5, 35.5, 'amas'),
  t(-45, -60, 'invisible', NOIR),
] });
// A2 : biais vers la droite et le haut, un peu de cisaillement, calibre 9 ; amas de 2 ; pastille au centre.
ecrire('a2_biais_droit_9', vue({ w: 1000, h: 1300, cx: 520, cy: 640, rayonPx: 170, biais: [0.04, -0.05], cisaille: 6 }), { trouMm: 9, pastille: { x: 0, y: 0, rayon: 12 }, impacts: [
  t(-35, -35, 'clair'), t(40, -48, 'clair'), t(62, 25, 'clair'), t(-66, 40, 'clair'), t(5, 75, 'clair'), t(-22, 18, 'clair'),
  t(-50, -70, 'brun', BRUN), t(75, -30, 'brun', BRUN2),
  t(-110, 125, 'sombre', SOMBRE), t(130, -60, 'sombre', SOMBRE2), t(60, 150, 'brunClair', BRUN),
  t(28, -12, 'amas'), t(36.5, -8, 'amas'),
  t(-70, -5, 'invisible', NOIR),
] });
// A3 : biais vers le bas, fort cisaillement, calibre 9, petite image ; amas de 3 ; pastille hors du noir.
ecrire('a3_bas_cisaille_9', vue({ w: 900, h: 1100, cx: 440, cy: 560, rayonPx: 150, biais: [0, 0.06], cisaille: 12 }), { trouMm: 9, pastille: { x: 150, y: -150, rayon: 10 }, impacts: [
  t(45, -30, 'clair'), t(-48, -52, 'clair'), t(70, 35, 'clair'), t(10, 62, 'clair'), t(-70, 10, 'brun', BRUN),
  t(-20, -20, 'amas'), t(-11.5, -18, 'amas'), t(-16, -11.5, 'amas'),
  t(120, 90, 'sombre', SOMBRE), t(-140, -80, 'sombre', SOMBRE2), t(-90, 150, 'brunClair', BRUN2),
  t(30, 20, 'invisible', NOIR),
] });
// A4 : photo en paysage, léger biais double, calibre 5,6, trous tous clairs ou bruns, bien séparés (cas facile).
ecrire('a4_paysage_56', vue({ w: 1600, h: 1100, cx: 820, cy: 560, rayonPx: 200, biais: [0.03, 0.03] }), { trouMm: 5.6, impacts: [
  t(-10, -8, 'clair'), t(12, 5, 'clair'), t(-25, 20, 'clair'), t(30, -28, 'clair'), t(0, 40, 'clair'), t(-44, -15, 'brun', BRUN), t(48, 30, 'brun', BRUN2), t(-5, -60, 'clair'),
  t(-115, -40, 'sombre', SOMBRE), t(20, 118, 'sombre', SOMBRE),
] });
// B : états limites.
ecrire('b_grande_4000x3000', vue({ w: 4000, h: 3000, cx: 2010, cy: 1490, rayonPx: 520, biais: [0.02, -0.02] }), { trouMm: 9, impacts: [
  t(-40, -30, 'clair'), t(35, -55, 'clair'), t(60, 20, 'clair'), t(-70, 45, 'clair'), t(10, 80, 'clair'), t(-20, 15, 'clair'), t(-130, 100, 'sombre', SOMBRE),
] });
ecrire('b_neuve_biais', vue({ w: 1000, h: 1300, cx: 500, cy: 650, rayonPx: 170, biais: [-0.03, 0.04] }), {});
ecrire('b_gros_plan_rond_coupe', vue({ w: 900, h: 900, cx: 450, cy: 450, rayonPx: 520 }), { impacts: [t(-20, 30, 'clair')] });
ecrire('b_gros_plan_tout_noir', vue({ w: 900, h: 900, cx: 450, cy: 450, rayonPx: 700 }), { impacts: [t(-20, 30, 'clair')] });
ecrire('b_gros_plan_trait_epais', vue({ w: 900, h: 900, cx: 450, cy: 450, rayonPx: 700 }), { traitMm: 2.5, impacts: [] });
ecrire('b_gros_plan_dix_seul', vue({ w: 900, h: 900, cx: 450, cy: 450, rayonPx: 1300 }), { traitMm: 2.5, impacts: [] });
ecrire('b_minuscule', vue({ w: 1200, h: 1600, cx: 600, cy: 800, rayonPx: 22 }), { impacts: [] });
ecrire('b_autre_cible_pistolet10', vue({ w: 1000, h: 1300, cx: 500, cy: 650, rayonPx: 150, biais: [0.02, 0.02] }), { modele: P10, trouMm: 4.5, impacts: [t(-10, -8, 'clair'), t(12, 5, 'clair'), t(40, 30, 'sombre', SOMBRE)] }, 'pistolet-10m');
writeFileSync(join(dossier, 'verite.json'), JSON.stringify(verite, null, 1));
console.log(Object.keys(verite).join(' '));
