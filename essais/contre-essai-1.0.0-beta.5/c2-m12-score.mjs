// SECOND CONTRÔLE, M12 : la mouche de la carabine 10 m. Je lis le module de score de l'appli (sans le modifier) et je compare à la règle
// lue sur la capture de la page 20 : la mouche compte quand le point blanc du 10 (0,5 mm) est enlevé en entier par le plomb.
// Avec un plomb de 4,5 mm : le point est couvert en entier si le centre de l'impact est à 2,25 - 0,25 = 2,0 mm du centre au plus.
// Le 10 : le point est touché, soit le centre de l'impact à 2,25 + 0,25 = 2,5 mm au plus.
import { readFileSync, writeFileSync } from 'node:fs';
const APP = '/home/claude/clone-tir/app/';
const neuf = await import(APP + 'js/vision/score.js');
const ancien = await import('/tmp/beta4/app/js/vision/score.js');
const cibles = JSON.parse(readFileSync(APP + 'donnees/cibles.json', 'utf8')).cibles;
const cibles4 = JSON.parse(readFileSync('/tmp/beta4/app/donnees/cibles.json', 'utf8')).cibles;
const R = [];
const note = (code, ok, detail) => { R.push({ lot: '3', code, resultat: ok === true ? 'réussi' : ok === false ? 'échec' : 'constat', detail: String(detail) }); console.log((ok === true ? 'OK      ' : ok === false ? 'ECHEC   ' : 'INFO    ') + code + ' | ' + String(detail).slice(0, 900)); };

const c10 = cibles.find((c) => c.id === 'carabine-10m');
// 1. Avec un plomb de 4,5 mm
const cas = [0, 0.5, 1.5, 1.99, 2.0, 2.001, 2.01, 2.25, 2.49, 2.5, 2.501, 2.51, 3.0, 4.99, 5.0, 5.01];
const vus = cas.map((d) => { const r = neuf.pointsImpact(d, c10, 4.5); return [d, r.points, r.mouche]; });
const att = cas.map((d) => [d, d <= 2.5 + 1e-9 ? 10 : d <= 5.0 + 1e-9 ? 9 : 8, d <= 2.0 + 1e-9]);
note('M12 carabine 10 m, plomb de 4,5 mm : mouche jusqu\'à 2,0 mm du centre, 10 sans mouche de 2,0 à 2,5 mm, 9 au-delà', JSON.stringify(vus) === JSON.stringify(att), 'distance, points, mouche : ' + JSON.stringify(vus));
// 2. Sans calibre connu
const sans = [0, 0.1, 0.25, 0.26, 1.0, 2.0].map((d) => { const r = neuf.pointsImpact(d, c10, 0); return [d, r.points, r.mouche]; });
note('M12 carabine 10 m, calibre inconnu : jamais de mouche (le 10 se compte au centre du trou)', sans.every((x) => x[2] === false) && sans[2][1] === 10 && sans[3][1] === 9, JSON.stringify(sans));
// 3. Une série entière : nombre de mouches
const serie = [[0, 0], [1.2, 1.2], [1.5, 1.4], [2.3, 0], [0, 2.6], [10, 0]].map(([xMm, yMm]) => ({ xMm, yMm }));
const s45 = neuf.scoreSerie(serie, c10, 4.5), s0 = neuf.scoreSerie(serie, c10, 0), s45b4 = ancien.scoreSerie(serie, c10, 4.5);
note('M12 série de 6 plombs (centres à 0 ; 1,70 ; 2,05 ; 2,30 ; 2,60 ; 10 mm) : 2 mouches avec 4,5 mm, 0 sans calibre ; la bêta 4 en comptait 4', s45.mouches === 2 && s0.mouches === 0 && s45.total === 10 + 10 + 10 + 10 + 9 + 7, `bêta 5 : total ${s45.total}, mouches ${s45.mouches} ; sans calibre : total ${s0.total}, mouches ${s0.mouches} ; règle de la bêta 4 : mouches ${s45b4.mouches}`);
// 4. Les autres cibles : même règle qu'à la bêta 4, sur une grille de distances et de calibres
let ecarts = [], n = 0;
for (const c of cibles) {
  if (c.id === 'carabine-10m' || !(c.zones || []).length) continue;
  const dmax = Math.max(...c.zones.map((z) => z.diametre_mm)) / 2 + 10;
  for (const cal of [0, 4.5, 5.6, 9, 11.43]) for (let k = 0; k <= 400; k++) {
    const d = (dmax * k) / 400, a = neuf.pointsImpact(d, c, cal), b = ancien.pointsImpact(d, c, cal); n++;
    if (a.points !== b.points || a.mouche !== b.mouche) ecarts.push([c.id, cal, d, a, b]);
  }
}
note('M12 les autres cibles à zones : points et mouche identiques à la bêta 4 sur ' + n + ' impacts (5 calibres, 401 distances par cible)', ecarts.length === 0, ecarts.length + ' écart(s) ' + JSON.stringify(ecarts.slice(0, 3)));
// 5. Le catalogue : seules la règle de mouche de la carabine 10 m et les mentions ont changé depuis la bêta 4
const champs = (c) => JSON.stringify({ zones: c.zones, mouche_mm: c.mouche_mm, visuel: c.visuel_mm ?? c.noir_mm ?? null, plaques: c.plaques ?? null, famille: c.famille });
const diff = cibles.filter((c) => { const o = cibles4.find((x) => x.id === c.id); return !o || champs(o) !== champs(c); }).map((c) => c.id);
const regles = cibles.filter((c) => c.mouche_regle).map((c) => [c.id, c.mouche_regle]);
note('M12 catalogue : dimensions (zones, mouche, visuel, plaques) inchangées depuis la bêta 4 pour les 10 cibles ; une seule cible porte une règle de mouche à part', diff.length === 0 && JSON.stringify(regles) === JSON.stringify([['carabine-10m', 'point-emporte']]), 'dimensions changées : ' + JSON.stringify(diff) + ' ; règles : ' + JSON.stringify(regles));
const memes = readFileSync(APP + 'donnees/cibles.json').equals(readFileSync('/home/claude/clone-tir/replica/cibles.json'));
note('M12 app/donnees/cibles.json et replica/cibles.json identiques octet pour octet', memes, memes);
note('M12 la note de vérification de la carabine 10 m ne dit plus « mouche identique »', !/zones, mouche et visuel identiques/.test(c10.verification) && /point blanc du 10 enlevé en entier/.test(c10.verification), c10.verification);
const autres = cibles.filter((c) => /ISSF/.test(c.verification || '') && c.id !== 'carabine-10m').map((c) => [c.id, /zones, mouche et visuel identiques/.test(c.verification)]);
note('M12 les trois autres cibles relues gardent leur mention (leur mouche était conforme)', autres.length === 3 && autres.every((x) => x[1]), JSON.stringify(autres));
// 6. Plomb plus petit que le point (cas absurde) et calibre égal au point : pas de mouche, pas d'erreur
const bord = [[0, 0.4], [0, 0.5], [0, 0.6]].map(([d, cal]) => [cal, neuf.pointsImpact(d, c10, cal).mouche]);
note('M12 calibre plus petit ou égal au point blanc : pas de mouche ; juste au-dessus : mouche au centre exact', JSON.stringify(bord) === JSON.stringify([[0.4, false], [0.5, false], [0.6, true]]), JSON.stringify(bord));
writeFileSync('/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/c2-m12-resultats.json', JSON.stringify(R, null, 1));
console.log(`\n${R.filter((x) => x.resultat === 'réussi').length} réussis, ${R.filter((x) => x.resultat === 'échec').length} échecs / ${R.length}`);
