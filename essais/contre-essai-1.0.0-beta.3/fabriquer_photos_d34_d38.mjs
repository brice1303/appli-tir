// Contre-essai des corrections D34 à D38 : photos de synthèse du testeur. node fabriquer_photos_d34_d38.mjs <dossier> (fichiers .rgba + verite_d34_d38.json)
import { writeFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { vue, photoSynthetique } from '/home/claude/clone-tir/essais/node/outils-photo.mjs';
import { transformation } from '/home/claude/clone-tir/app/js/vision/redresseur.js';
const dossier = process.argv[2], verite = {};
const cat = JSON.parse(readFileSync('/home/claude/clone-tir/app/donnees/cibles.json', 'utf8')).cibles, M = (id) => cat.find((c) => c.id === id);
const S = [40, 38, 36], BRUN = [150, 112, 78], NOIR = [40, 40, 42];
const dix = [{ x: 45, y: -30 }, { x: -48, y: -52 }, { x: 70, y: 35 }, { x: 10, y: 62 }, { x: -20, y: -20 }, { x: -70, y: 10, teinte: BRUN }, { x: 120, y: 90, teinte: S }, { x: -140, y: -80, teinte: S }, { x: 0, y: 160, teinte: S }, { x: 150, y: 0, teinte: S }];
const ecrire = (nom, v, options, modele = 'c50') => { writeFileSync(join(dossier, `${nom}.rgba`), photoSynthetique(v, options)); verite[nom] = { w: v.w, h: v.h, modele, trouMm: options.trouMm || 9, impacts: options.impacts || [], pastille: options.pastille || null }; };
const T = (p, w = 1000, h = 1300, cx = 500, cy = 640, r = 170) => ({ w, h, T: transformation(p, cx, cy, r) });
// D34 : photos vues de côté (rond en ovale), autour de l'axe horizontal puis vertical
for (const [nom, k] of [['19', 1.06], ['22', 1.08], ['25', 1.10], ['30', 1.15], ['37', 1.25], ['45', 1.41]]) ecrire(`oblique_${nom}deg`, T([100, 0, 0, 0, 100 * k, 0, 0, 0]), { trouMm: 9, impacts: dix });
ecrire('oblique_30deg_autre_axe', T([115, 0, 0, 0, 100, 0, 0, 0]), { trouMm: 9, impacts: dix });
ecrire('oblique_cisaille_12', vue({ w: 900, h: 1100, cx: 440, cy: 560, rayonPx: 150, biais: [0, 0.06], cisaille: 12 }), { trouMm: 9, impacts: dix });
ecrire('face_nette', T([100, 0, 0, 0, 100, 0, 0, 0]), { trouMm: 9, impacts: dix });          // floutée ensuite par ffmpeg
// D35 : cible tournée
ecrire('tournee_haut_a_gauche', T([0, -100, 0, 100, 0, 0, 0, 0]), { trouMm: 9, impacts: dix });     // 1 quart de tour attendu
ecrire('tournee_tete_en_bas', T([-100, 0, 0, 0, -100, 0, 0, 0]), { trouMm: 9, impacts: dix });      // 2
ecrire('tournee_haut_a_droite', T([0, 100, 0, -100, 0, 0, 0, 0]), { trouMm: 9, impacts: dix });     // 3
// D36 : autre cible
ecrire('autre_pistolet10', vue({ w: 1000, h: 1300, cx: 500, cy: 650, rayonPx: 150, biais: [0.02, 0.02] }), { modele: M('pistolet-10m'), trouMm: 4.5, impacts: [{ x: -10, y: -8 }, { x: 12, y: 5 }, { x: 40, y: 30, teinte: S }] }, 'pistolet-10m');
ecrire('autre_carabine50', vue({ w: 1000, h: 1300, cx: 500, cy: 650, rayonPx: 190, biais: [0.02, 0.02] }), { modele: M('carabine-50m'), trouMm: 5.6, impacts: [{ x: -10, y: -8 }, { x: 12, y: 5 }, { x: 60, y: 30, teinte: S }] }, 'carabine-50m');
ecrire('autre_carabine300', vue({ w: 1000, h: 1300, cx: 500, cy: 650, rayonPx: 190, biais: [0.02, 0.02] }), { modele: M('carabine-300m'), trouMm: 7.8, impacts: [{ x: -40, y: -60 }, { x: 80, y: 20 }, { x: 320, y: 120, teinte: S }] }, 'carabine-300m');
// D37 : pastille de 24 mm au centre
const autour = [{ x: -35, y: -35 }, { x: 40, y: -48 }, { x: 62, y: 25 }, { x: -66, y: 40 }, { x: 5, y: 75 }, { x: -110, y: 125, teinte: S }];
const vp = () => vue({ w: 1000, h: 1300, cx: 520, cy: 640, rayonPx: 170, biais: [0.04, -0.05] });
ecrire('pastille_seule', vp(), { trouMm: 9, pastille: { x: 0, y: 0, rayon: 12 }, impacts: autour });
ecrire('pastille_trou_dedans', vp(), { trouMm: 9, pastille: { x: 0, y: 0, rayon: 12 }, impacts: [...autour, { x: 6, y: -4, dansPastille: true }] });
ecrire('pastille_trou_au_centre', vp(), { trouMm: 9, pastille: { x: 0, y: 0, rayon: 12 }, impacts: [...autour, { x: 0, y: 0, dansPastille: true }] });
ecrire('pastille_trou_56_dedans', vp(), { trouMm: 5.6, pastille: { x: 0, y: 0, rayon: 12 }, impacts: [...autour, { x: -5, y: 5, dansPastille: true }] });
ecrire('pastille_10mm_hors_noir', vue({ w: 1000, h: 1300, cx: 500, cy: 640, rayonPx: 170, biais: [0.03, 0.02] }), { trouMm: 9, pastille: { x: 150, y: -150, rayon: 10 }, impacts: autour });
// D38 et non-régression
ecrire('minuscule', vue({ w: 1200, h: 1600, cx: 600, cy: 800, rayonPx: 22 }), { impacts: [] });
ecrire('petite_60px', vue({ w: 1200, h: 1600, cx: 600, cy: 800, rayonPx: 60 }), { impacts: [] });
ecrire('biais_normal_56', vue({ w: 1200, h: 1500, cx: 590, cy: 760, rayonPx: 210, biais: [-0.05, 0.03] }), { trouMm: 5.6, impacts: [{ x: -30, y: -22 }, { x: 18, y: -41 }, { x: 52, y: 12 }, { x: -61, y: 38 }, { x: 8, y: 70 }, { x: -12, y: 9 }, { x: 33, y: -70, teinte: BRUN }, { x: -120, y: 60, teinte: S }, { x: 95, y: -130, teinte: S }] });
writeFileSync(join(dossier, 'verite_d34_d38.json'), JSON.stringify(verite, null, 1));
console.log(Object.keys(verite).length, 'photos');
