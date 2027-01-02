// Photos prises VRAIMENT de côté : le rond noir devient un ovale (écrasement), ce que les photos de l'équipe (termes de perspective seuls, ovalité 1,00) ne couvrent pas.
// ecrase k : la cible est vue sous un angle acos(1/k) autour de l'axe horizontal. Aucune rotation d'ensemble : tout écart est un vrai écart.
//     node fabriquer_photos_obliques.mjs <dossier>
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { photoSynthetique, versGris, C50 } from '/home/claude/clone-tir/essais/node/outils-photo.mjs';
import { transformation, redresser } from '/home/claude/clone-tir/app/js/vision/redresseur.js';
import { trouver } from '/home/claude/clone-tir/app/js/vision/cibleur.js';
import { analyserPhoto } from '/home/claude/clone-tir/app/js/vision/photo.js';
const dossier = process.argv[2], verite = {};
const S = [40, 38, 36];
const trous = [{ x: 45, y: -30 }, { x: -48, y: -52 }, { x: 70, y: 35 }, { x: 10, y: 62 }, { x: -20, y: -20 }, { x: -70, y: 10, teinte: [150, 112, 78] }, { x: 120, y: 90, teinte: S }, { x: -140, y: -80, teinte: S }, { x: 0, y: 160, teinte: S }, { x: 150, y: 0, teinte: S }];
const rot = (pairs) => Math.atan2(pairs.reduce((s, [p, q]) => s + p.x * q.y - p.y * q.x, 0), pairs.reduce((s, [p, q]) => s + p.x * q.x + p.y * q.y, 0));
function cas(nom, p, garder) {
  const w = 1000, h = 1300, v = { w, h, T: transformation(p, 500, 640, 170) };
  const rgba = photoSynthetique(v, { trouMm: 9, impacts: trous }), gris = versGris(rgba);
  const c = trouver(gris, w, h, C50, { ovaliteMax: 1.3 });
  let ligne = `${nom} : ${c.trouve ? 'trouvée' : 'REFUS « ' + c.raison + ' »'}${c.ovalite ? ', ovalité lue ' + c.ovalite.toFixed(2) : ''}`;
  if (c.trouve) {
    const R = redresser(gris, w, h, c, C50), A = analyserPhoto(rgba, w, h, R.transformation, C50, {});
    const pairs = trous.map((q) => [A.impacts.reduce((a, m) => (Math.hypot(m.x - q.x, m.y - q.y) < Math.hypot(a.x - q.x, a.y - q.y) ? m : a), { x: 9999, y: 9999 }), q]).filter(([m, q]) => Math.hypot(m.x - q.x, m.y - q.y) < 12);
    const d = pairs.map(([m, q]) => Math.hypot(m.x - q.x, m.y - q.y)), th = rot(pairs);
    const d2 = pairs.map(([m, q]) => Math.hypot(m.x * Math.cos(th) - m.y * Math.sin(th) - q.x, m.x * Math.sin(th) + m.y * Math.cos(th) - q.y));
    const g = (l) => Math.max(...l.flatMap((a) => l.map((b) => Math.hypot(a.x - b.x, a.y - b.y))));
    ligne += ` ; redressée : ${R.redresse} ; ${A.impacts.length} proposés pour ${trous.length} ; écart max ${Math.max(...d).toFixed(2)} mm ; rotation d'ensemble ${(th * 180 / Math.PI).toFixed(2)}° ; écart max une fois la rotation retirée ${Math.max(...d2).toFixed(2)} mm ; groupement ${g(A.impacts).toFixed(1)} mm pour ${g(trous).toFixed(1)} vrai`;
  }
  console.log(ligne);
  if (garder) { writeFileSync(join(dossier, `${garder}.rgba`), rgba); verite[garder] = { w, h, modele: 'c50', trouMm: 9, impacts: trous.map((q) => ({ ...q, genre: q.teinte ? 'sombre' : 'clair' })), pastille: null, params: p }; }
}
const deg = (k) => (Math.acos(1 / k) * 180 / Math.PI).toFixed(0);
for (const k of [1.03, 1.06, 1.08, 1.10, 1.15, 1.25]) cas(`écrasée ${k} (vue à ${deg(k)}° de côté)`, [100, 0, 0, 0, 100 * k, 0, 0, 0], { 1.06: 'c_oblique_19deg', 1.15: 'c_oblique_30deg' }[k]);
cas('écrasée 1,06 + perspective 0,04', [100, 0, 0, 0, 106, 0, 0, 0.04], null);
cas('cisaille 6 (ovale penché, ovalité 1,06)', [100, 6, 0, 0, 100, 0, 0, 0], null);
cas('tournée de 5° (photo penchée, rond parfait)', [100 * Math.cos(0.0873), -100 * Math.sin(0.0873), 0, 100 * Math.sin(0.0873), 100 * Math.cos(0.0873), 0, 0, 0], 'c_tournee_5deg');
cas('tournée de 90° (cible ou téléphone couché)', [0, -100, 0, 100, 0, 0, 0, 0], 'c_tournee_90deg');
writeFileSync(join(dossier, 'verite_obliques.json'), JSON.stringify(verite, null, 1));
