// Redressement d'une photo de cible : d'après le rond noir et les anneaux imprimés autour, trouve la transformation
// qui ramène la photo à une cible plane vue de face, en millimètres. Sert quand le carton est penché ou pris de biais :
// sans elle, un impact loin du centre est mal placé.
// JavaScript pur : aucune dépendance au navigateur, pour tourner aussi dans les tests.
//
// Chaîne : centre et taille du rond noir (cibleur) -> lecture du bord du rond et des anneaux le long de rayons ->
// ajustement de la transformation (8 nombres) pour que chaque point lu tombe à la distance de son anneau ->
// points aberrants écartés -> lecture refaite avec la transformation trouvée, fenêtre plus serrée.

export const REDRESSEUR_DEFAUT = Object.freeze({
  rayons: 120,                    // directions explorées par anneau
  fenetres: [0.06, 0.05, 0.04, 0.025],  // demi-largeur de recherche à chaque passe, en part du rayon de l'anneau
  proches: [2, 4],                // nombre d'anneaux lus aux premières passes : on avance du rond noir vers le bord
  creuxMin: 0.07,                 // creux minimal d'un trait d'anneau, en part de l'écart sombre / clair
  sautMin: 0.35,                  // saut minimal au bord du rond noir, même unité
  couvertureMin: 0.3,             // part minimale des directions où un anneau doit être lu pour compter
  anneauxMin: 3,                  // nombre minimal de cercles lus (rond noir compris) pour redresser
  residuMaxMm: 1.2,               // au-delà, le redressement n'est pas retenu
});

// Niveau de gris à une position non entière ; -1 hors de l'image.
export function lire(gris, w, h, x, y) {
  if (!(x >= 0 && y >= 0 && x <= w - 1.001 && y <= h - 1.001)) return -1;
  const x0 = x | 0, y0 = y | 0, fx = x - x0, fy = y - y0, i = y0 * w + x0;
  return (gris[i] * (1 - fx) + gris[i + 1] * fx) * (1 - fy) + (gris[i + w] * (1 - fx) + gris[i + w + 1] * fx) * fy;
}

function mediane(valeurs) {
  if (!valeurs.length) return 0;
  const t = Float64Array.from(valeurs).sort();
  return t.length % 2 ? t[(t.length - 1) / 2] : (t[t.length / 2 - 1] + t[t.length / 2]) / 2;
}

function inverser3(m) {
  const [a, b, c, d, e, f, g, h, i] = m;
  const A = e * i - f * h, B = c * h - b * i, C = b * f - c * e, det = a * A + d * B + g * C;
  if (!(Math.abs(det) > 1e-12)) return null;
  return [A / det, B / det, C / det, (f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det, (d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det];
}

// Transformation photo <-> cible. p : 8 nombres, sur des positions ramenées au rond noir (u = (x - cx) / rayon).
export function transformation(p, cx, cy, rayon) {
  const m = [p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7], 1], inv = inverser3(m);
  return {
    params: Array.from(p), inverse: inv, cx, cy, rayon,
    versMm(x, y) {
      const u = (x - cx) / rayon, v = (y - cy) / rayon, d = m[6] * u + m[7] * v + 1;
      return { x: (m[0] * u + m[1] * v + m[2]) / d, y: (m[3] * u + m[4] * v + m[5]) / d };
    },
    versPx(X, Y) {
      const d = inv[6] * X + inv[7] * Y + inv[8];
      return { x: cx + rayon * (inv[0] * X + inv[1] * Y + inv[2]) / d, y: cy + rayon * (inv[3] * X + inv[4] * Y + inv[5]) / d };
    },
  };
}

// Transformation simple : cible plane vue de face, d'après le seul rond noir.
export function transformationSimple(cercle, modele) {
  const r = modele.visuel_mm / 2;
  return transformation([r, 0, 0, 0, r, 0, 0, 0], cercle.x, cercle.y, cercle.rayon);
}

function resoudre(A, b, n) {            // élimination de Gauss avec pivot partiel ; A : n × n à plat
  const M = A.slice(), v = b.slice();
  for (let c = 0; c < n; c++) {
    let pivot = c;
    for (let l = c + 1; l < n; l++) if (Math.abs(M[l * n + c]) > Math.abs(M[pivot * n + c])) pivot = l;
    if (Math.abs(M[pivot * n + c]) < 1e-14) return null;
    if (pivot !== c) { for (let k = 0; k < n; k++) { const t = M[c * n + k]; M[c * n + k] = M[pivot * n + k]; M[pivot * n + k] = t; } const t = v[c]; v[c] = v[pivot]; v[pivot] = t; }
    for (let l = c + 1; l < n; l++) {
      const f = M[l * n + c] / M[c * n + c];
      if (!f) continue;
      for (let k = c; k < n; k++) M[l * n + k] -= f * M[c * n + k];
      v[l] -= f * v[c];
    }
  }
  const x = new Array(n).fill(0);
  for (let l = n - 1; l >= 0; l--) { let s = v[l]; for (let k = l + 1; k < n; k++) s -= M[l * n + k] * x[k]; x[l] = s / M[l * n + l]; }
  return x;
}

// Ajuste les 8 nombres pour que chaque point (u, v) tombe à la distance rho de son anneau. Moindres carrés amortis.
// La rotation autour du centre ne se lit pas sur des cercles : elle est tenue à zéro par un terme de rappel.
export function ajuster(points, depart) {
  const residus = (p) => {
    const r = new Float64Array(points.length + 1);
    for (let i = 0; i < points.length; i++) {
      const q = points[i], d = p[6] * q.u + p[7] * q.v + 1;
      r[i] = Math.hypot((p[0] * q.u + p[1] * q.v + p[2]) / d, (p[3] * q.u + p[4] * q.v + p[5]) / d) - q.rho;
    }
    r[points.length] = (p[1] - p[3]) * Math.sqrt(points.length) * 0.05;
    return r;
  };
  const cout = (r) => { let s = 0; for (const x of r) s += x * x; return s; };
  let p = depart.slice(), r = residus(p), c = cout(r), amorti = 1e-3;
  for (let tour = 0; tour < 40; tour++) {
    const J = [];
    for (let k = 0; k < 8; k++) {
      const pas = 1e-6 * Math.max(1, Math.abs(p[k])), q = p.slice(); q[k] += pas;
      const rk = residus(q), col = new Float64Array(r.length);
      for (let i = 0; i < r.length; i++) col[i] = (rk[i] - r[i]) / pas;
      J.push(col);
    }
    const A = new Array(64).fill(0), g = new Array(8).fill(0);
    for (let a = 0; a < 8; a++) {
      for (let b = a; b < 8; b++) { let s = 0; for (let i = 0; i < r.length; i++) s += J[a][i] * J[b][i]; A[a * 8 + b] = A[b * 8 + a] = s; }
      let s = 0; for (let i = 0; i < r.length; i++) s += J[a][i] * r[i]; g[a] = -s;
    }
    let mieux = false;
    for (let essai = 0; essai < 8 && !mieux; essai++) {
      const B = A.slice();
      for (let k = 0; k < 8; k++) B[k * 8 + k] += amorti * (A[k * 8 + k] + 1e-9);
      const dp = resoudre(B, g, 8);
      if (dp) {
        const q = p.map((x, k) => x + dp[k]), rq = residus(q), cq = cout(rq);
        if (cq < c) { const gain = c - cq; p = q; r = rq; c = cq; amorti = Math.max(1e-9, amorti / 3); mieux = true; if (gain < 1e-10 * (1 + c)) tour = 99; continue; }
      }
      amorti *= 4;
    }
    if (!mieux) break;
  }
  return { p, residus: r.subarray(0, points.length) };
}

// Lit, le long de chaque direction, la position d'un cercle imprimé de rayon rhoMm autour de sa position prévue par T.
// genre 'bord' : passage du sombre au clair (bord du rond noir) ; 'trait' : trait sombre sur fond clair (anneau).
function lireCercle(gris, w, h, T, rhoMm, demi, genre, ecart, p, mmParPx) {
  const points = [], pas = 0.5 * mmParPx, n = Math.max(9, Math.ceil(2 * demi * rhoMm / pas));
  const profil = new Float64Array(n + 1);
  for (let k = 0; k < p.rayons; k++) {
    const th = 2 * Math.PI * k / p.rayons, ca = Math.cos(th), sa = Math.sin(th);
    let dehors = false;
    for (let j = 0; j <= n; j++) {
      const rho = rhoMm * (1 - demi) + j * pas, q = T.versPx(rho * ca, rho * sa), val = lire(gris, w, h, q.x, q.y);
      if (val < 0) { dehors = true; break; }
      profil[j] = val;
    }
    if (dehors) continue;
    let ou = -1, force = 0;
    if (genre === 'bord') {
      for (let j = 3; j <= n - 3; j++) { const s = (profil[j + 1] + profil[j + 2] + profil[j + 3]) / 3 - (profil[j - 1] + profil[j - 2] + profil[j - 3]) / 3; if (s > force) { force = s; ou = j; } }
      if (force < p.sautMin * ecart) continue;
    } else {
      const fond = mediane(profil);
      for (let j = 2; j <= n - 2; j++) { const s = fond - (profil[j - 1] + 2 * profil[j] + profil[j + 1]) / 4; if (s > force) { force = s; ou = j; } }
      if (force < p.creuxMin * ecart || ou <= 2 || ou >= n - 2) continue;
    }
    const q = T.versPx((rhoMm * (1 - demi) + ou * pas) * ca, (rhoMm * (1 - demi) + ou * pas) * sa);
    points.push({ x: q.x, y: q.y, rho: rhoMm });
  }
  return points;
}

// Redresse la photo. cercle : { x, y, rayon } du rond noir (cibleur) ; modele : cible du catalogue.
// Rend { redresse, transformation, residuMm, cercles: [{ diametre_mm, lus }], mmParPixel }.
// Si les anneaux ne se lisent pas assez bien, rend la transformation simple, avec redresse = false.
export function redresser(gris, w, h, cercle, modele, options = {}) {
  const p = { ...REDRESSEUR_DEFAUT, ...options };
  const rv = modele.visuel_mm / 2, simple = transformationSimple(cercle, modele), mmParPx = rv / cercle.rayon;
  const echec = (raison, plus = {}) => ({ redresse: false, raison, transformation: simple, residuMm: null, cercles: [], mmParPixel: mmParPx, ...plus });
  const anneaux = (modele.zones || []).map((z) => z.diametre_mm).filter((d) => d > modele.visuel_mm).sort((a, b) => a - b);
  if (anneaux.length < p.anneauxMin - 1) return echec('sans-anneaux');

  // Écart sombre / clair, mesuré de part et d'autre du bord du rond noir.
  const dedans = [], autour = [];
  for (let k = 0; k < 48; k++) {
    const th = 2 * Math.PI * k / 48, a = simple.versPx(0.88 * rv * Math.cos(th), 0.88 * rv * Math.sin(th)), b = simple.versPx(1.1 * rv * Math.cos(th), 1.1 * rv * Math.sin(th));
    const va = lire(gris, w, h, a.x, a.y), vb = lire(gris, w, h, b.x, b.y);
    if (va >= 0) dedans.push(va);
    if (vb >= 0) autour.push(vb);
  }
  const ecart = mediane(autour) - mediane(dedans);
  if (!(ecart > 20)) return echec('contraste');

  let T = simple, params = simple.params, ajuste = null, cercles = [];
  for (let passe = 0; passe < p.fenetres.length; passe++) {
    const demi = p.fenetres[passe];
    // Premières passes : seulement le rond noir et les anneaux les plus proches, là où la prévision reste bonne.
    const liste = passe < p.proches.length ? anneaux.slice(0, p.proches[passe]) : anneaux;
    let points = lireCercle(gris, w, h, T, rv, Math.max(demi, 0.03), 'bord', ecart, p, mmParPx);
    cercles = [{ diametre_mm: modele.visuel_mm, lus: points.length }];
    for (const d of liste) {
      const lus = lireCercle(gris, w, h, T, d / 2, demi, 'trait', ecart, p, mmParPx);
      cercles.push({ diametre_mm: d, lus: lus.length });
      if (lus.length >= p.couvertureMin * p.rayons) points = points.concat(lus);
    }
    const comptes = cercles.filter((c) => c.lus >= p.couvertureMin * p.rayons).length;
    if (comptes < p.anneauxMin) return passe === 0 ? echec('anneaux-illisibles', { cercles }) : echec('anneaux-illisibles', { cercles });
    let norm = points.map((q) => ({ u: (q.x - cercle.x) / cercle.rayon, v: (q.y - cercle.y) / cercle.rayon, rho: q.rho }));
    ajuste = ajuster(norm, params);
    for (let tour = 0; tour < 3; tour++) {     // points aberrants écartés (impact sur un trait, chiffre imprimé), puis ajustement refait
      const abs = Array.from(ajuste.residus, Math.abs), limite = Math.max(0.5, 2.5 * mediane(abs));
      const gardes = norm.filter((_, i) => abs[i] <= limite);
      if (gardes.length === norm.length || gardes.length < 40) break;
      norm = gardes; ajuste = ajuster(norm, ajuste.p);
    }
    params = ajuste.p;
    T = transformation(params, cercle.x, cercle.y, cercle.rayon);
  }
  let s = 0; for (const r of ajuste.residus) s += r * r;
  const residuMm = Math.sqrt(s / ajuste.residus.length);
  if (!(residuMm <= p.residuMaxMm)) return echec('residu', { cercles, residuMm });
  const o = T.versPx(0, 0), a = T.versPx(1, 0);
  return { redresse: true, raison: null, transformation: T, residuMm, cercles, mmParPixel: 1 / Math.hypot(a.x - o.x, a.y - o.y) };
}
