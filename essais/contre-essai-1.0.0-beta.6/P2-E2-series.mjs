// E2 à E7 : séries construites par le testeur, jouées avec le détecteur de la bêta 6 puis celui de la bêta 5 (témoin).
// Usage : node E2-series.mjs <experience> [graines]
//   aleatoire | cadence125 | durs | groupes | longues | rapides | paires | repos | repos-durs | annuler | recadrer | irregulier
// Résultats de SIMULATION, pas de terrain.
import { writeFileSync } from 'node:fs';
import { CIBLES, B5, jouer, traitsPx, dansZoneUtile, cible } from './outils-tir.mjs';

const exp = process.argv[2], N = Number(process.argv[3]) || 0;
const details = [], lignes = [];
const T = { series: 0, reels: 0, m6: 0, f6: 0, m5: 0, f5: 0, ex6: 0, ex5: 0 };
const dire = (s) => { console.log(s); lignes.push(s); };
dire(`## ${exp}`);
dire('| Cible | Cas | Séries | Tirs | B6 manqués | B6 en trop | B6 séries exactes | B5 manqués | B5 en trop | B5 séries exactes |');
dire('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |');

function comparer(L, m, graine, cas, opts) {
  const a = jouer(m, graine, opts), b = jouer(m, graine, { ...opts, options: { ...(opts.options || {}), ...B5 } });
  L.series++; L.reels += a.reels; L.m6 += a.manques.length; L.f6 += a.faux.length; L.m5 += b.manques.length; L.f5 += b.faux.length;
  if (!a.manques.length && !a.faux.length && a.lance) L.ex6++;
  if (!b.manques.length && !b.faux.length && b.lance) L.ex5++;
  if (a.manques.length || a.faux.length || b.manques.length || b.faux.length || !a.lance) {
    const court = (r) => ({ lance: r.lance, reels: r.reels, comptes: r.comptes, manques: r.manques.map((q) => ({ x: +q.px.x.toFixed(1), y: +q.px.y.toFixed(1), t: Math.round(q.t) })), enTrop: r.faux.map((q) => ({ xMm: +q.x.toFixed(1), yMm: +q.y.toFixed(1), t: Math.round(q.t) })), surTrait: r.surTrait, residus: r.residus, horsCible: r.horsCible });
    details.push({ cible: m.id, cas, graine, b6: court(a), b5: court(b) });
  }
  return [a, b];
}
const vide = () => ({ series: 0, reels: 0, m6: 0, f6: 0, m5: 0, f5: 0, ex6: 0, ex5: 0 });
function clore(m, cas, L) {
  dire(`| ${m.id} | ${cas} | ${L.series} | ${L.reels} | ${L.m6} | ${L.f6} | ${L.ex6} | ${L.m5} | ${L.f5} | ${L.ex5} |`);
  for (const k of Object.keys(T)) T[k] += L[k];
}

// Tirs au hasard sur toute la partie de la cible visible à l'image. chevauche : distance minimale entre deux trous, en rayons.
const planHasard = (n, { dtMin = 700, dtMax = 3000, ecartMin = null } = {}) => (sim, alea) => {
  // Dans la partie visible de l'image, et sur la cible (un impact hors de la cible n'est pas compté, c'est voulu).
  const out = [], r = sim.rayonTrouPx, rCible = Math.max(...sim.o.rayonsAnneauxMm) / sim.o.mmParPixel;
  const rMax = Math.min(rCible - r, ...[sim.cx, sim.cy, sim.w - sim.cx, sim.h - sim.cy].map((v) => v - 36 - r));
  let essais = 0;
  while (out.length < n && essais++ < 5000) {
    const a = alea() * Math.PI * 2, d = Math.sqrt(alea()) * rMax, x = sim.cx + d * Math.cos(a), y = sim.cy + d * Math.sin(a);
    const mini = ecartMin === null ? 2 * r + 3 : ecartMin * r;
    if (out.some((q) => Math.hypot(q.x - x, q.y - y) < mini)) continue;
    out.push({ dt: out.length ? dtMin + alea() * (dtMax - dtMin) : 300 + alea() * 1500, x, y });
  }
  return out;
};

if (exp === 'aleatoire' || exp === 'cadence125' || exp === 'durs' || exp === 'groupes' || exp === 'irregulier') {
  const n = N || 12;
  for (const m of CIBLES) {
    const L = vide();
    for (let g = 1; g <= n; g++) {
      const opts = { plan: planHasard(10, exp === 'groupes' ? { ecartMin: 1.2 } : {}) };
      if (exp === 'cadence125') opts.cadenceMs = 125;
      if (exp === 'durs') opts.simu = { tremblement: 3, derive: 0.15, bruit: 6 };
      if (exp === 'irregulier') opts.pasDe = (alea, c) => { let p = c + (alea() - 0.5) * 60; if (alea() < 0.12) p *= 2; if (alea() < 0.02) p += 500; return p; };
      comparer(L, m, 31000 + g, exp, opts);
    }
    clore(m, exp === 'groupes' ? 'trous qui peuvent se chevaucher (centres à 0,6 calibre au moins)' : exp, L);
  }
}

if (exp === 'longues' || exp === 'rapides') {
  const n = N || 4;
  for (const m of CIBLES) {
    const L = vide();
    for (let g = 1; g <= n; g++) {
      const opts = exp === 'longues' ? { plan: planHasard(30, { dtMin: 700, dtMax: 1600 }) } : { plan: planHasard(15, { dtMin: 700, dtMax: 700 }) };
      comparer(L, m, 32000 + g, exp, opts);
    }
    clore(m, exp === 'longues' ? '30 tirs, un toutes les 0,7 à 1,6 s' : '15 tirs, un toutes les 0,7 s', L);
  }
}

if (exp === 'paires') {
  // Deux trous collés dont l'un est posé sur un trait. 4 paires par série, sur un même trait.
  const n = N || 2;
  for (const id of ['c50', 'pistolet-vitesse-25m', 'carabine-300m', 'pistolet-10m', 'carabine-50m']) {
    const m = cible(id), s0 = jouer(m, 1, { plan: () => [], finMs: 0 }).sim, r = s0.rayonTrouPx;
    const rayons = traitsPx(m, s0).filter((R) => R > 4 * r + 12 && R < 150), R = rayons[Math.floor(rayons.length / 2)];
    for (const sep of [1.0, 0.7]) for (const dir of ['dehors', 'dedans', 'le long']) for (const gap of [700, 3000]) for (const ordre of ['trait d\'abord', 'trait ensuite']) {
      const L = vide();
      for (let g = 1; g <= n; g++) {
        const plan = (sim, alea) => {
          const out = [], a0 = alea() * Math.PI * 2;
          for (let k = 0; k < 4; k++) {
            const a = a0 + k * Math.PI / 2, A = { x: sim.cx + R * Math.cos(a), y: sim.cy + R * Math.sin(a) }, d = sep * 2 * r;
            const B = dir === 'dehors' ? { x: sim.cx + (R + d) * Math.cos(a), y: sim.cy + (R + d) * Math.sin(a) }
              : dir === 'dedans' ? { x: sim.cx + (R - d) * Math.cos(a), y: sim.cy + (R - d) * Math.sin(a) }
                : { x: sim.cx + R * Math.cos(a + d / R), y: sim.cy + R * Math.sin(a + d / R) };
            const [p, q] = ordre === 'trait d\'abord' ? [A, B] : [B, A];
            if (![p, q].every((z) => dansZoneUtile(sim, z.x, z.y, 34 + r))) continue;
            out.push({ dt: out.length ? 2200 + alea() * 600 : 400 + alea() * 1200, ...p }, { dt: gap + alea() * 130, ...q });
          }
          return out;
        };
        comparer(L, m, 33000 + g, `paire ${sep}/${dir}/${gap}/${ordre}`, { plan });
      }
      clore(m, `trait à ${R.toFixed(0)} px ; centres à ${sep} calibre ; second trou ${dir} ; ${gap} ms d'écart ; ${ordre}`, L);
    }
  }
}

if (exp === 'repos' || exp === 'repos-durs') {
  // Trait seul, sans tir, pendant 4 minutes : tout impact compté est en trop.
  const n = N || 2;
  for (const m of CIBLES) {
    const L = vide();
    for (let g = 1; g <= n; g++) {
      const opts = { plan: () => [], finMs: 240000, maxMs: 260000 };
      if (exp === 'repos-durs') opts.simu = { tremblement: 3, derive: 0.15 };
      comparer(L, m, 34000 + g, exp, opts);
    }
    clore(m, exp === 'repos' ? '4 minutes sans tir' : '4 minutes sans tir, cible qui tremble fort (3 px), éclairage qui varie de 15 %', L);
  }
}

if (exp === 'annuler') {
  // 4 tirs, « Annuler » (le dernier impact est retiré), puis 3 tirs : le premier au même endroit que le trou annulé
  // (invisible : limite connue, non compté dans les tirs à trouver), le deuxième collé au trou annulé, le troisième ailleurs.
  const n = N || 3;
  for (const m of CIBLES) {
    const L = vide();
    for (let g = 1; g <= n; g++) {
      for (const variante of ['collé au trou annulé', 'ailleurs']) {
        let fait = false;
        const plan = (sim, alea) => {
          const base = planHasard(6, { dtMin: 1500, dtMax: 2500 })(sim, alea), r = sim.rayonTrouPx;
          const q = base[3];
          const colle = { dt: 2600, x: q.x + 2 * r * 0.9, y: q.y };
          return variante === 'ailleurs' ? [...base.slice(0, 4), { ...base[4], dt: 2600 }, base[5]] : [...base.slice(0, 4), colle, base[5]];
        };
        const chaque = (seance, sim, t, ctx) => {
          // Annule dès que le 4e impact est compté (comme un tireur qui touche « Annuler » tout de suite).
          if (!fait && ctx.tires >= 4 && seance.impacts.length === 4) { seance.annulerDernier(); fait = true; ctx.annuleA = t; }
        };
        // Vérité attendue après annulation : tous les tirs sauf le 4e.
        const jouerUn = (options) => {
          fait = false;
          const r = jouer(m, 35000 + g, { plan, chaque, options });
          const verite = r.sim.verite.filter((_, i) => i !== 3);
          return { r, fait, ...(awaitRapprocher(r, verite)) };
        };
        const a = jouerUn({}), b = jouerUn(B5);
        L.series++; L.reels += a.reels; L.m6 += a.manques.length; L.f6 += a.faux.length; L.m5 += b.manques.length; L.f5 += b.faux.length;
        if (!a.manques.length && !a.faux.length) L.ex6++; if (!b.manques.length && !b.faux.length) L.ex5++;
        if (a.manques.length || a.faux.length || b.manques.length || b.faux.length || !a.fait) details.push({ cible: m.id, cas: variante, graine: 35000 + g, annule: a.fait, b6: { reels: a.reels, comptes: a.comptes, manques: a.manques.length, enTrop: a.faux.length }, b5: { reels: b.reels, comptes: b.comptes, manques: b.manques.length, enTrop: b.faux.length } });
      }
    }
    clore(m, '4 tirs, annulation du 4e, puis 2 tirs (le premier collé au trou annulé, ou ailleurs)', L);
  }
}

if (exp === 'recadrer') {
  // 5 tirs, la cible glisse de quelques px dans l'image (téléphone déplacé), recadrage, puis 5 tirs.
  const n = N || 3;
  for (const m of CIBLES) {
    for (const glisse of [0, 6]) {
      const L = vide();
      for (let g = 1; g <= n; g++) {
        const mk = () => {
          let recadre = false, tRecadre = null;
          const chaque = (seance, sim, t, ctx) => {
            if (!recadre && ctx.tires >= 5 && seance.impacts.length >= 5 && t > sim.verite[4].t + 1500) { recadre = true; tRecadre = t; seance.recadrer(t); }
            ctx.attendre = ctx.tires >= 5 && !recadre;
          };
          // Après le recadrage, l'image est décalée de `glisse` px vers la droite et le bas.
          const tampon = new Uint8ClampedArray(480 * 480);
          const transformer = (gris, t) => {
            if (!recadre || !glisse) return gris;
            for (let y = 0; y < 480; y++) for (let x = 0; x < 480; x++) { const xs = Math.min(479, Math.max(0, x - glisse)), ys = Math.min(479, Math.max(0, y - glisse)); tampon[y * 480 + x] = gris[ys * 480 + xs]; }
            return tampon;
          };
          return { chaque, transformer };
        };
        const plan = planHasard(10, { dtMin: 1200, dtMax: 2200 });
        const A = mk(), a = jouer(m, 36000 + g, { plan, ...A });
        const Bq = mk(), b = jouer(m, 36000 + g, { plan, ...Bq, options: B5 });
        L.series++; L.reels += a.reels; L.m6 += a.manques.length; L.f6 += a.faux.length; L.m5 += b.manques.length; L.f5 += b.faux.length;
        if (!a.manques.length && !a.faux.length && a.reels === 10) L.ex6++; if (!b.manques.length && !b.faux.length && b.reels === 10) L.ex5++;
        if (a.manques.length || a.faux.length || b.manques.length || b.faux.length || a.reels !== 10) details.push({ cible: m.id, cas: `glisse ${glisse}`, graine: 36000 + g, etat: a.seance.etat, b6: { reels: a.reels, comptes: a.comptes, manques: a.manques.length, enTrop: a.faux.length }, b5: { reels: b.reels, comptes: b.comptes, manques: b.manques.length, enTrop: b.faux.length } });
      }
      clore(m, `5 tirs, recadrage${glisse ? `, cible déplacée de ${glisse} px` : ' sans déplacement'}, 5 tirs`, L);
    }
  }
}

function awaitRapprocher(r, verite) {
  const mm = r.sim.o.mmParPixel, tol = Math.max(3 * mm, r.sim.o.calibreMm * 0.4);
  const libres = r.seance.impacts.map((q) => ({ x: q.xMm, y: q.yMm }));
  const manques = [];
  for (const v of verite) {
    const x = (v.x - r.sim.cx) * mm, y = (v.y - r.sim.cy) * mm;
    let i = -1, d = tol;
    libres.forEach((p, j) => { const e = Math.hypot(p.x - x, p.y - y); if (e <= d) { d = e; i = j; } });
    if (i >= 0) libres.splice(i, 1); else manques.push(v);
  }
  return { reels: verite.length, comptes: r.seance.impacts.length, manques, faux: libres };
}

dire(`| **Total** | | ${T.series} | ${T.reels} | ${T.m6} | ${T.f6} | ${T.ex6} | ${T.m5} | ${T.f5} | ${T.ex5} |`);
writeFileSync(new URL(`./P2-E2-${exp}.md`, import.meta.url), lignes.join('\n') + '\n');
writeFileSync(new URL(`./P2-E2-${exp}-details.json`, import.meta.url), JSON.stringify({ total: T, details }, null, 1));
