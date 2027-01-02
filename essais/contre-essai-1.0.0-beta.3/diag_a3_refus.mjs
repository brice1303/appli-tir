// Diagnostic du refus « floue » sur ma photo A3 (lecture seule des modules de vision, pour comprendre ; le constat lui-même est fait dans le navigateur).
import { vue, photoSynthetique, versGris, C50 } from '/home/claude/clone-tir/essais/node/outils-photo.mjs';
import { trouver } from '/home/claude/clone-tir/app/js/vision/cibleur.js';
import { redresser } from '/home/claude/clone-tir/app/js/vision/redresseur.js';
import { analyserPhoto } from '/home/claude/clone-tir/app/js/vision/photo.js';
const base = { w: 900, h: 1100, cx: 440, cy: 560, rayonPx: 150 };
const trous = [{ x: 45, y: -30 }, { x: -48, y: -52 }, { x: 70, y: 35 }, { x: 120, y: 90, teinte: [40, 38, 36] }, { x: -140, y: -80, teinte: [48, 42, 40] }];
const cas = {
  'A3 tel quel (biais bas 0,06 ; cisaille 12 ; pastille hors du noir)': [{ ...base, biais: [0, 0.06], cisaille: 12 }, { pastille: { x: 150, y: -150, rayon: 10 } }],
  'sans pastille': [{ ...base, biais: [0, 0.06], cisaille: 12 }, {}],
  'sans cisaille': [{ ...base, biais: [0, 0.06] }, {}],
  'cisaille 12 seule': [{ ...base, cisaille: 12 }, {}],
  'cisaille 6 seule': [{ ...base, cisaille: 6 }, {}],
  'cisaille 9 seule': [{ ...base, cisaille: 9 }, {}],
  'biais 0,06 + cisaille 6': [{ ...base, biais: [0, 0.06], cisaille: 6 }, {}],
  'biais 0,08 seul': [{ ...base, biais: [0, 0.08] }, {}],
  'biais 0,10 seul': [{ ...base, biais: [0, 0.10] }, {}],
  'biais 0,06/0,06': [{ ...base, biais: [0.06, 0.06] }, {}],
  'de face, sans rien': [{ ...base }, {}],
};
for (const [nom, [v0, opt]] of Object.entries(cas)) {
  const v = vue(v0), rgba = photoSynthetique(v, { trouMm: 9, impacts: trous, ...opt }), gris = versGris(rgba);
  const c = trouver(gris, v.w, v.h, C50, { ovaliteMax: 1.3 });
  let suite = '';
  if (c.trouve) {
    const R = redresser(gris, v.w, v.h, c, C50), A = analyserPhoto(rgba, v.w, v.h, R.transformation, C50, {});
    const d = trous.map((q) => Math.min(...A.impacts.map((m) => Math.hypot(m.x - q.x, m.y - q.y)), 999));
    suite = ` ; redressée : ${R.redresse} ; ${A.impacts.length} impacts proposés pour ${trous.length} ; écart max ${Math.max(...d).toFixed(2)} mm`;
  }
  console.log(`${nom} : ${c.trouve ? 'trouvée' : 'REFUS « ' + c.raison + ' »'}${c.ovalite ? ' ovalité ' + c.ovalite.toFixed(2) : ''}${suite}`);
}
