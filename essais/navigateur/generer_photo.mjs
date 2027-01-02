// Fabrique les photos de synthèse des essais du navigateur : fichiers RGBA bruts et vérité (positions des trous en mm).
//     node essais/navigateur/generer_photo.mjs <dossier>
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { vue, photoSynthetique } from '../node/outils-photo.mjs';
import { transformation } from '../../app/js/vision/redresseur.js';

const dossier = process.argv[2], verite = {};
const ecrire = (nom, v, options) => { writeFileSync(join(dossier, `${nom}.rgba`), photoSynthetique(v, options)); verite[nom] = { w: v.w, h: v.h, impacts: options.impacts || [], trouMm: options.trouMm || 9 }; };
// Photo de biais : 6 trous clairs bien séparés, 1 trou noir sur le noir (que l'appli ne peut pas voir), 1 trou sombre sur le clair.
const clairs = [{ x: -40, y: -30 }, { x: 35, y: -55 }, { x: 60, y: 20 }, { x: -70, y: 45 }, { x: 10, y: 80 }, { x: -20, y: 15 }];
ecrire('biais', vue({ biais: [0.04, 0.03] }), { impacts: [...clairs, { x: 45, y: 62, teinte: [40, 40, 42] }, { x: -105, y: 128, teinte: [40, 38, 36] }] });
ecrire('gros_plan', vue({ w: 480, h: 480, cx: 240, cy: 240, rayonPx: 330 }), { impacts: [{ x: -20, y: 30 }] });
ecrire('neuve', vue(), {});
ecrire('de_cote', vue({ ecrase: 1.12 }), { impacts: [{ x: 20, y: 20 }] });
// Neuf coups de 9 mm : cinq trous seuls, deux balles décalées de 2,7 mm (trou nettement allongé) et deux balles presque l'une sur l'autre (1,1 mm).
const seuls = [{ x: -40, y: 30 }, { x: 35, y: -55 }, { x: 60, y: 25 }, { x: -70, y: -45 }, { x: 10, y: 70 }];
const allonge = [{ x: -50, y: -10 }, { x: -47.3, y: -10 }], serre = [{ x: 20, y: 20 }, { x: 21.1, y: 20 }];
ecrire('double', vue(), { impacts: [...seuls, ...allonge, ...serre] });
verite.double.seuls = seuls; verite.double.allonge = allonge; verite.double.serre = serre;
// Même idée, mais les deux balles presque confondues sont sur le clair, hors du rond noir : hors de la vue de près.
const sombre = [40, 40, 42], loin = [{ x: 135, y: -40 }, { x: 136.1, y: -40 }].map((q) => ({ ...q, teinte: sombre }));
const autour = [{ x: -130, y: 30 }, { x: 20, y: 140 }, { x: -40, y: -135 }].map((q) => ({ ...q, teinte: sombre }));
ecrire('double_loin', vue(), { impacts: [...seuls, ...autour, ...loin] });
verite.double_loin.loin = loin; verite.double_loin.seuls = [...seuls, ...autour];
// Dix coups de 5,6 mm : trois trous en triangle, trois en ligne (centres à 0,8 calibre), quatre trous seuls.
const rad = (d) => d * Math.PI / 180, cal = 5.6;
const triangle = [0, 120, 240].map((a) => ({ x: 34 + 0.8 * cal / Math.sqrt(3) * Math.cos(rad(20 + a)), y: 32 + 0.8 * cal / Math.sqrt(3) * Math.sin(rad(20 + a)) }));
const ligne = [-1, 0, 1].map((k) => ({ x: -42 + k * 0.8 * cal * Math.cos(rad(115)), y: -20 + k * 0.8 * cal * Math.sin(rad(115)) }));
const epars = [{ x: -40, y: 50 }, { x: 50, y: -50 }, { x: 60, y: 40 }, { x: -70, y: -60 }];
ecrire('amas', vue(), { impacts: [...triangle, ...ligne, ...epars], trouMm: cal });
verite.amas.triangle = triangle; verite.amas.ligne = ligne; verite.amas.seuls = epars;
// Dix coups de 9 mm : six trous seuls et deux doublés discrets (balles décalées de 1,8 mm), placés en miroir l'un de l'autre :
// leurs trous ont la même forme, donc le même excès mesuré. Sert à vérifier l'ordre des candidats après « Annuler ».
const jumeaux = [[{ x: 24, y: -6 }, { x: 25.8, y: -6 }], [{ x: -25.8, y: 6 }, { x: -24, y: 6 }]];
const autres = [{ x: -40, y: 5 }, { x: 35, y: 55 }, { x: 62, y: 22 }, { x: -72, y: -62 }, { x: 5, y: 75 }, { x: -5, y: -60 }];
ecrire('jumeaux', vue(), { impacts: [...autres, ...jumeaux.flat()] });
verite.jumeaux.doubles = jumeaux; verite.jumeaux.seuls = autres;
// Sept coups de 9 mm : trois trous en ligne, un trou seul sur leur côté, à 1,3 calibre du milieu de la ligne (proche, mais séparé), trois trous au loin.
const enLigne = [-1, 0, 1].map((k) => ({ x: -42 + k * 0.8 * 9 * Math.cos(rad(115)), y: -20 + k * 0.8 * 9 * Math.sin(rad(115)) }));
const voisin = { x: -42 + 1.3 * 9 * Math.cos(rad(25)), y: -20 + 1.3 * 9 * Math.sin(rad(25)) };
const auLoin = [{ x: -40, y: 50 }, { x: 50, y: -50 }, { x: 60, y: 40 }];
ecrire('voisin', vue(), { impacts: [...enLigne, voisin, ...auLoin] });
verite.voisin.ligne = enLigne; verite.voisin.voisin = voisin; verite.voisin.seuls = auLoin;
// Trous plus sombres que l'encre du rond noir, entourés de leur carton déchiré plus clair : ce que montre une cible
// photographiée sans fond clair derrière elle. Six trous de 9 mm dans le noir, un sur le clair.
const lisere = { mm: 1.4, teinte: [150, 158, 120] }, noirs = [14, 13, 12];
const sombres = [{ x: -40, y: -30 }, { x: 35, y: -55 }, { x: 60, y: 20 }, { x: -70, y: 45 }, { x: 10, y: 80 }, { x: -20, y: 15 }].map((q) => ({ ...q, teinte: noirs, lisere }));
ecrire('sombres', vue({ biais: [0.03, 0.02] }), { impacts: [...sombres, { x: -125, y: 60, teinte: noirs }], encre: [62, 62, 64] });
verite.sombres.dansLeNoir = sombres;
// 1.0 bêta 11. Cible « mal vue » : huit petits trous (5,6 mm) plus sombres que l'encre, au bord déchiré plus clair, comme sur un
// carton photographié sans rien de clair derrière. L'écran doit dire qu'il voit mal les trous.
const petitsSombres = [{ x: -40, y: -30 }, { x: 35, y: -55 }, { x: 60, y: 20 }, { x: -70, y: 45 }, { x: 10, y: 80 }, { x: -20, y: 15 }, { x: 75, y: -40 }, { x: -15, y: -75 }].map((q) => ({ ...q, teinte: noirs, lisere }));
ecrire('petits_sombres', vue({ biais: [0.03, 0.02] }), { impacts: petitsSombres, encre: [62, 62, 64], trouMm: 5.6 });
// Deux trous sombres de 9 mm seulement : trop peu pour mesurer une taille. Pas d'alerte tant que le tireur n'indique pas une petite taille.
ecrire('deux_sombres', vue({ biais: [0.03, 0.02] }), { impacts: [{ x: -40, y: -30 }, { x: 35, y: 25 }].map((q) => ({ ...q, teinte: noirs, lisere })), encre: [62, 62, 64] });
// Grande photo, comme en sort un téléphone (2400 x 3200) : huit trous de 5,6 mm. L'appli l'analyse avec 2600 points de grand côté.
const petits = [{ x: -40, y: -30 }, { x: 35, y: -55 }, { x: 60, y: 20 }, { x: -70, y: 45 }, { x: 10, y: 80 }, { x: -20, y: 15 }, { x: 75, y: -40 }, { x: -15, y: -75 }];
ecrire('grande', vue({ w: 2400, h: 3200, cx: 1200, cy: 1560, rayonPx: 430 }), { impacts: petits, trouMm: 5.6 });
// Autres cibles du catalogue, pour la reconnaissance de la cible photographiée : un pistolet 10 m, et un pistolet vitesse 25 m
// (rond noir jusqu'à la dernière zone, aucun anneau autour) avec trois trous clairs de 9 mm.
const catalogue = JSON.parse(readFileSync(new URL('../../app/donnees/cibles.json', import.meta.url), 'utf8')).cibles;
const vuePour = (modele, rayonPx) => ({ w: 900, h: 1100, T: transformation([modele.visuel_mm / 2, 0, 0, 0, modele.visuel_mm / 2, 0, 0, 0], 450, 540, rayonPx) });
const p10 = catalogue.find((c) => c.id === 'pistolet-10m'), vitesse = catalogue.find((c) => c.id === 'pistolet-vitesse-25m');
const trousP10 = [{ x: -12, y: -9 }, { x: 14, y: 6 }, { x: 0, y: 20 }];
ecrire('pistolet10', vuePour(p10, 150), { modele: p10, traitMm: 0.7 * p10.visuel_mm / 200, margeMm: 7, trouMm: 4.5, impacts: trousP10 });
// Carabine 10 m : mêmes proportions que la carabine 300 m sur ses trois premiers anneaux. Seul l'anneau de plus de la 300 m,
// attendu dans le cadre et absent du carton, les départage.
const c10 = catalogue.find((c) => c.id === 'carabine-10m');
ecrire('carabine10', vuePour(c10, 110), { modele: c10, traitMm: 0.7 * c10.visuel_mm / 200, margeMm: 17, trouMm: 4.5, impacts: [] });
// Carabine 300 m cadrée de près (le cadre s'arrête à 1,15 rayon du noir) : elle ne montre plus que 3 cercles. La carabine 10 m,
// mêmes proportions, en lit 4 : elle ne doit pas être proposée à sa place (contre-essai de la 1.0 bêta 7, B7-3).
const c300 = catalogue.find((c) => c.id === 'carabine-300m');
ecrire('carabine300serre', { w: 900, h: 1100, T: transformation([300, 0, 0, 0, 300, 0, 0, 0], 450, 540, 390) }, { modele: c300, traitMm: 0.7 * 3, margeMm: 150, impacts: [] });
// C200 à 50 % (carabine 100 m) : même rond noir de 200 mm que la C50, mais dix zones de 40 à 400 mm. Quatre trous clairs de 7,8 mm.
const c200m = catalogue.find((c) => c.id === 'c200-50'), trousC200 = [{ x: -30, y: -20 }, { x: 45, y: 30 }, { x: 0, y: 60 }, { x: -60, y: 35 }];
ecrire('c200moitie', vuePour(c200m, 150), { modele: c200m, traitMm: 0.7, margeMm: 60, trouMm: 7.8, impacts: trousC200 });
const trousVitesse = [{ x: -60, y: -40 }, { x: 90, y: 50 }, { x: 0, y: 130 }];
ecrire('vitesse', vuePour(vitesse, 330), { modele: vitesse, traitMm: 0.7 * vitesse.visuel_mm / 200, margeMm: 25, trouMm: 9, impacts: trousVitesse });
// Carton à fond sombre (1.0 bêta 8) : chaque trou a un noyau plus noir que l'encre, bordé de carton déchiré plus clair sur 2,4 mm.
// Trois trous en ligne qui se touchent (centres à 9,5 mm), deux trous serrés, quatre trous seuls dont un petit noyau de 4,6 mm,
// et un lambeau de carton clair à 1,2 mm d'un trou seul : dix coups, dix impacts attendus, aucun sur le lambeau.
const bord = { mm: 2.4, teinte: [150, 158, 120] }, dechire = (x, y, diametre = 6.2) => ({ x, y, diametre, teinte: noirs, lisere: bord });
const enFile = [dechire(-40, -30), dechire(-40, -20.5), dechire(-42, -11)], serres = [dechire(40, 30, 6.6), dechire(45.5, 33, 6.6)];
const isoles = [dechire(0, 60), dechire(-60, 40), dechire(55, -40), dechire(10, -60), dechire(-5, 5, 4.6)];
const lambeau = { x: 55 + 11.2 * Math.SQRT1_2, y: -40 + 11.2 * Math.SQRT1_2, mm: 9, teinte: [205, 208, 190] };
const grande = () => vue({ rayonPx: 220, w: 1000, h: 1200, cx: 500, cy: 600 });
ecrire('noyaux', grande(), { impacts: [...enFile, ...serres, ...isoles], lambeaux: [lambeau], encre: [62, 62, 64] });
verite.noyaux.ligne = enFile; verite.noyaux.serres = serres; verite.noyaux.seuls = isoles; verite.noyaux.lambeau = lambeau;
// Fond perforé vu à travers les trous : des pois de la teinte de l'encre criblent le noir des trous.
const aPois = [[-30, -20], [45, 30], [0, 60], [-60, 35], [30, -50]].map(([x, y]) => ({ x, y, diametre: 7, teinte: [6, 6, 6], pois: { pas: 2.2, mm: 1.0, teinte: [52, 52, 54] }, lisere: bord }));
ecrire('pois', vue({ rayonPx: 330, w: 1400, h: 1500, cx: 700, cy: 750 }), { impacts: aPois, encre: [44, 43, 47] });
// Fond clair : six trous qui laissent voir du clair, chacun bordé à gauche d'un croissant d'ombre. Le sombre est au bord du trou, pas en son cœur.
const centres = [[-30, -20], [45, 30], [0, 60], [-60, 35], [30, -50], [-15, 20]].map(([x, y]) => ({ x, y }));
ecrire('ourles', grande(), { impacts: centres.flatMap((q) => [q, { x: q.x - 3.5, y: q.y, diametre: 9, teinte: [12, 12, 12] }]), encre: [62, 62, 64] });
verite.ourles.centres = centres;
// Groupement serré (contre-essai de la 1.0 bêta 8, B8-1) : sept balles de 9 mm, une au centre et six autour à 7 mm, ne font plus
// qu'un gros trou rond de 23 mm ; trois trous seuls à côté. Dix coups.
const coeur = { x: -20, y: -10 }, rosace = [coeur, ...[0, 1, 2, 3, 4, 5].map((k) => ({ x: coeur.x + 7 * Math.cos(k * Math.PI / 3), y: coeur.y + 7 * Math.sin(k * Math.PI / 3) }))];
const aCote = [{ x: 50, y: -50 }, { x: -60, y: 40 }, { x: 20, y: 70 }];
ecrire('rosace', grande(), { impacts: [...rosace, ...aCote], teinteTrou: noirs, encre: [62, 62, 64] });
verite.rosace.coeur = coeur; verite.rosace.seuls = aCote;
// Amas seul sur le carton (B8-6) : trois trous de 9 mm en ligne, centres à 8 mm, rien d'autre pour dire la taille d'un trou.
const troisSeuls = [0, 1, 2].map((k) => ({ x: -30 + 8 * k, y: 20, teinte: noirs, lisere: { mm: 1.5, teinte: [150, 160, 120] } }));
ecrire('amasseul', vue(), { impacts: troisSeuls, encre: [62, 62, 64] });
// Groupement seul sur le carton, sans rien pour dire la taille d'un trou (second contrôle de la 1.0 bêta 8, S2-1) : la rosace de
// sept balles de 9 mm, puis quatre plombs de 5,6 mm en carré serré (côté de 4 mm) qui ne font qu'un trou rond.
const ourle = { mm: 1.5, teinte: [150, 160, 120] };
ecrire('rosaceseule', vue(), { impacts: rosace.map((q) => ({ ...q, teinte: noirs, lisere: ourle })), encre: [62, 62, 64] });
const carre = [0, 1, 2, 3].map((k) => ({ x: -20 + 2.83 * Math.cos(k * Math.PI / 2 + 0.3), y: -10 + 2.83 * Math.sin(k * Math.PI / 2 + 0.3), teinte: noirs, lisere: ourle }));
ecrire('carreseul', vue(), { impacts: carre, trouMm: 5.6, encre: [62, 62, 64] });
verite.biais.clairs = clairs; verite.biais.noirSurNoir = { x: 45, y: 62 }; verite.biais.sombreSurClair = { x: -105, y: 128 };
writeFileSync(join(dossier, 'verite.json'), JSON.stringify(verite));
