// Banc d'essai du comptage en direct quand le coup part à un instant quelconque par rapport aux images analysées.
// Le banc du détecteur (essais/banc.mjs) tire toujours à l'instant exact d'une image : il ne voit pas les défauts
// qui dépendent du moment du coup. Celui-ci rejoue la boucle de l'appli (chercher la cible, image de départ, compter)
// sur les cibles du catalogue, avec des coups tirés à des instants tirés au sort.
// Chaque série est jouée deux fois : avec le détecteur tel qu'il est, puis sans son contrôle des taches posées sur un trait
// imprimé (réglage traitPartMax infini, c'est-à-dire le détecteur de la 1.0 bêta 5). La seconde colonne sert de témoin :
// elle montre que le banc voit bien le défaut que ce contrôle corrige.
// Usage : node essais/banc-instants.mjs [--ecrire] [--cible c50] [--graines 30] [--depuis 1] [--cadence 133.33]
// Ce banc ne remplace pas l'essai au stand : la cible est simulée.
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { spawn } from 'node:child_process';
import { cpus } from 'node:os';
import { Seance } from '../app/js/vision/seance.js';
import { simulateurPour } from '../app/js/vision/scene.js';
import { generateur } from '../app/js/vision/simulateur.js';

const ici = dirname(fileURLToPath(import.meta.url));
const catalogue = JSON.parse(readFileSync(join(ici, '..', 'app', 'donnees', 'cibles.json'), 'utf8'));
export const CIBLES = (catalogue.cibles || catalogue).filter((c) => c.zones && c.visuel_mm);
const COTE = 480;

// Une série : nTirs coups, le premier une fois le comptage lancé, les suivants espacés de 0,7 à 3 s (l'appli ne laisse pas
// tirer plus vite en tir simulé), chacun à un instant quelconque entre deux images.
export function jouerSerie(modele, graine, { nTirs = 10, cadenceMs = 1000 / 60 * 8, options = {} } = {}) {
  const sim = simulateurPour(modele, { cote: COTE, simu: { centre: { x: 252, y: 232 }, graine } });
  const seance = new Seance(COTE, COTE, modele, options);
  const alea = generateur(graine * 104729 + 7);
  const v = modele.visuel_mm, phase = alea() * cadenceMs;
  let prochain = null, tires = 0, dernierTir = -Infinity;
  for (let k = 0; ; k++) {
    const t = phase + k * cadenceMs;
    seance.traiter(sim.image(t), t);
    if (seance.etat !== 'compte') { if (t > 20000) break; continue; }
    if (prochain === null) prochain = t + 300 + alea() * 1500;
    if (tires < nTirs && t + cadenceMs > prochain) {
      // Le coup part entre cette image et la suivante.
      sim.tirsAleatoires(1, { debut: Math.max(prochain, t + 1), intervalle: 0, dispersionMm: v * 0.2, centreMm: { x: v * 0.14, y: v * 0.09 } });
      tires++; dernierTir = prochain;
      prochain += 700 + alea() * 2300;
    }
    if (tires >= nTirs && t > dernierTir + 4000) break;
  }
  // Rapprochement avec la vérité : chaque impact compté est rattaché au tir vrai le plus proche encore libre.
  const mm = sim.o.mmParPixel, tol = Math.max(3 * mm, sim.o.calibreMm * 0.4);
  const libres = seance.impacts.map((m) => ({ x: m.xMm, y: m.yMm }));
  let trouves = 0;
  for (const q of sim.verite) {
    const x = (q.x - sim.cx) * mm, y = (q.y - sim.cy) * mm;
    let i = -1, dmin = tol;
    libres.forEach((m, j) => { const d = Math.hypot(m.x - x, m.y - y); if (d <= dmin) { dmin = d; i = j; } });
    if (i >= 0) { trouves++; libres.splice(i, 1); }
  }
  return { lance: seance.etat === 'compte', reels: sim.verite.length, comptes: seance.impacts.length, trouves, manques: sim.verite.length - trouves, faux: libres.length, residus: seance.detecteur.residusEcartes,
    enTrop: libres, impacts: seance.impacts.map((m) => ({ x: m.xMm, y: m.yMm, t: m.t })), verite: sim.verite.map((q) => ({ x: (q.x - sim.cx) * mm, y: (q.y - sim.cy) * mm, t: q.t })), mmParPixel: mm };
}

// Rejoue un passage précis de l'appli en tir simulé : un coup est demandé pendant chacune des images de la liste,
// et l'appli le fait partir 120 ms après cette image. phase : instant de la première image.
export function jouerPassage(modele, graine, { phase = 0, coups = [], fin = 48, cadenceMs = 1000 / 60 * 8, options = {} } = {}) {
  const sim = simulateurPour(modele, { cote: COTE, simu: { centre: { x: 252, y: 232 }, graine } });
  const seance = new Seance(COTE, COTE, modele, options);
  const v = modele.visuel_mm;
  for (let k = 0; k <= fin; k++) {
    const t = phase + k * cadenceMs;
    seance.traiter(sim.image(t), t);
    if (coups.includes(k)) sim.tirsAleatoires(1, { debut: t + 120, intervalle: 0, dispersionMm: v * 0.2, centreMm: { x: v * 0.14, y: v * 0.09 } });
  }
  return { reels: sim.verite.length, comptes: seance.impacts.length };
}

// Le détecteur d'avant la 1.0 bêta 6 : sans le contrôle des taches posées sur un trait imprimé.
export const SANS_CONTROLE_TRAITS = Object.freeze({ detecteur: { traitPartMax: Infinity } });

// Campagne de référence : 180 tirages sur la C50 (la cible où le défaut a été vu), 30 sur chacune des autres cibles à zones.
export function plan({ cible = null, graines = null, depuis = 1 } = {}) {
  const liste = [];
  for (const m of CIBLES) {
    if (cible && m.id !== cible) continue;
    const n = graines || (m.id === 'c50' ? 180 : 30);
    for (let g = depuis; g < depuis + n; g++) liste.push([m.id, g]);
  }
  return liste;
}

function jouerTranche(liste, cadenceMs) {
  return liste.map(([id, g]) => {
    const m = CIBLES.find((c) => c.id === id);
    const avec = jouerSerie(m, g, { cadenceMs }), sans = jouerSerie(m, g, { cadenceMs, options: SANS_CONTROLE_TRAITS });
    const court = (r) => ({ reels: r.reels, trouves: r.trouves, manques: r.manques, faux: r.faux, lance: r.lance });
    return { id, g, avec: court(avec), sans: court(sans) };
  });
}

const direct = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (direct) {
  const arg = (nom, d) => { const i = process.argv.indexOf(nom); return i > 0 ? process.argv[i + 1] : d; };
  const cadenceMs = Number(arg('--cadence', 1000 / 60 * 8));
  const liste = plan({ cible: arg('--cible', null), graines: arg('--graines', null) ? Number(arg('--graines')) : null, depuis: Number(arg('--depuis', 1)) });
  const tranche = arg('--tranche', null);
  if (tranche) {
    // Processus fils : une part de la liste, résultat en JSON sur la sortie.
    const [k, n] = tranche.split('/').map(Number);
    process.stdout.write(JSON.stringify(jouerTranche(liste.filter((_, i) => i % n === k), cadenceMs)));
  } else {
    const debut = Date.now(), n = Math.max(1, Math.min(cpus().length, 4));
    const parts = await Promise.all(Array.from({ length: n }, (_, k) => new Promise((ok, ko) => {
      const fils = spawn(process.execPath, [fileURLToPath(import.meta.url), ...process.argv.slice(2).filter((a) => a !== '--ecrire'), '--tranche', `${k}/${n}`], { stdio: ['ignore', 'pipe', 'inherit'] });
      let sortie = '';
      fils.stdout.on('data', (d) => { sortie += d; });
      fils.on('close', (code) => (code === 0 ? ok(JSON.parse(sortie)) : ko(new Error(`tranche ${k} : code ${code}`))));
    })));
    const series = parts.flat();
    const vide = () => ({ series: 0, reels: 0, trouves: 0, manques: 0, faux: 0, justes: 0, defauts: [] });
    const par = new Map(), total = { avec: vide(), sans: vide() };
    for (const s of series) {
      if (!par.has(s.id)) par.set(s.id, { avec: vide(), sans: vide() });
      for (const v of ['avec', 'sans']) {
        for (const T of [par.get(s.id)[v], total[v]]) {
          T.series++; T.reels += s[v].reels; T.trouves += s[v].trouves; T.manques += s[v].manques; T.faux += s[v].faux;
          if (!s[v].manques && !s[v].faux && s[v].reels) T.justes++; else T.defauts.push(`${s.id} tirage ${s.g} (${s[v].manques} manqué, ${s[v].faux} en trop)`);
        }
      }
    }
    const ligne = (nom, T) => `| ${nom} | ${T.avec.series} | ${T.avec.reels} | ${T.avec.trouves} | ${T.avec.manques} | ${T.avec.faux} | ${T.avec.justes} | ${T.sans.manques} | ${T.sans.faux} | ${T.sans.justes} |`;
    const out = ['| Cible | Séries | Tirs réels | Comptés à leur place | Manqués | En trop | Séries exactes | Témoin : manqués | Témoin : en trop | Témoin : séries exactes |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |'];
    for (const m of CIBLES) if (par.has(m.id)) out.push(ligne(m.id, par.get(m.id)));
    out.push(ligne('**Total**', total));
    const duree = ((Date.now() - debut) / 1000).toFixed(0);
    console.log(out.join('\n'));
    if (total.avec.defauts.length) console.log('\nSéries à défaut : ' + total.avec.defauts.join(' ; '));
    console.log('\nTémoin, séries à défaut : ' + (total.sans.defauts.join(' ; ') || 'aucune'));
    console.log(`\n${series.length} séries, une image toutes les ${cadenceMs.toFixed(1)} ms, ${n} processus, durée : ${duree} s`);
    if (process.argv.includes('--ecrire')) {
      const texte = `# Résultats du banc « coups tirés à des instants quelconques »

Cible **simulée**, avec vérité terrain : ces chiffres mesurent le comptage en direct, pas une vraie optique. Ils ne remplacent pas l'essai au stand.

Chaque série rejoue la boucle de l'appli (chercher la cible, image de départ, compter) : 10 coups espacés de 0,7 à 3 s, chacun tiré à un instant tiré au sort entre deux images, une image analysée toutes les ${cadenceMs.toFixed(1).replace('.', ',')} ms comme dans le navigateur. ${series.length} séries : 180 tirages sur la C50, 30 sur chacune des autres cibles à zones.

Les trois colonnes « témoin » rejouent les mêmes séries sans le contrôle des taches posées sur un trait imprimé, c'est-à-dire avec le détecteur de la 1.0 bêta 5. Elles montrent que le banc voit le défaut corrigé. Sur les cibles dont les trous font moins de 6 points d'image de large à cette échelle (pistolet vitesse 25 m, carabine 300 m), ce contrôle ne joue pas : les deux résultats y sont les mêmes.

${out.join('\n')}

Témoin, séries à défaut : ${total.sans.defauts.join(' ; ') || 'aucune'}.

Séries à défaut avec le détecteur actuel : ${total.avec.defauts.join(' ; ') || 'aucune'}.

Commande : \`npm run banc:instants\`. Durée de ce passage : ${duree} s sur ${n} processus.
`;
      writeFileSync(join(ici, 'resultats-instants.md'), texte);
      console.log('essais/resultats-instants.md écrit.');
    }
  }
}
