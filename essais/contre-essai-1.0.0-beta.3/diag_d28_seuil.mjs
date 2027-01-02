// D28 : à partir de quelle épaisseur de trait (en pixels de l'image analysée) une zone intérieure est-elle prise pour le rond noir ?
import { vue, photoSynthetique, versGris, C50 } from '/home/claude/clone-tir/essais/node/outils-photo.mjs';
import { trouver } from '/home/claude/clone-tir/app/js/vision/cibleur.js';
import { redresser } from '/home/claude/clone-tir/app/js/vision/redresseur.js';
import { analyserPhoto } from '/home/claude/clone-tir/app/js/vision/photo.js';
const trous = [{ x: -8, y: 6 }, { x: 9, y: -4 }, { x: 2, y: 12 }];   // 3 trous de 5,6 mm dans la zone du 10 ; groupement vrai : 19,7 mm
const g = (l) => Math.max(...l.flatMap((a) => l.map((b) => Math.hypot(a.x - b.x, a.y - b.y))));
for (const rayonPx of [700, 1300, 2000]) for (const traitMm of [0.3, 0.5, 0.7, 1.0, 1.5, 2.5]) {
  const v = vue({ w: 900, h: 900, cx: 450, cy: 450, rayonPx }), pxMm = rayonPx / 100;
  const rgba = photoSynthetique(v, { traitMm, trouMm: 5.6, impacts: trous }), gris = versGris(rgba);
  const c = trouver(gris, v.w, v.h, C50, { ovaliteMax: 1.3 });
  let s = `${pxMm} px/mm (champ ${(900 / pxMm).toFixed(0)} mm), trait ${traitMm} mm = ${(traitMm * pxMm).toFixed(1)} px : `;
  if (!c.trouve) s += `refus « ${c.raison} »`;
  else {
    const R = redresser(gris, v.w, v.h, c, C50), A = analyserPhoto(rgba, v.w, v.h, R.transformation, C50, { calibreMm: 5.6 });
    s += `ACCEPTÉE, rond lu de ${(2 * c.rayon).toFixed(0)} px de diamètre = ${(2 * c.rayon / pxMm).toFixed(0)} mm réels pris pour 200 mm ; redressée ${R.redresse} ; ${A.impacts.length} impacts${A.impacts.length > 1 ? `, groupement annoncé ${g(A.impacts).toFixed(0)} mm pour ${g(trous).toFixed(1)} vrai` : ''}`;
  }
  console.log(s);
}
