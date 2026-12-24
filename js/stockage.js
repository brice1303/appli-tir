// Enregistrement des séries et des réglages sur le téléphone (localStorage).
// Si le navigateur refuse le stockage, tout reste en mémoire et l'appli le signale.

const CLE_SERIES = 'appli-tir.series.v1';
const CLE_REGLAGES = 'appli-tir.reglages.v1';
const CLE_BROUILLON = 'appli-tir.brouillon.v1';
export const VERSION_FORMAT = 1;

export const REGLAGES_DEFAUT = Object.freeze({
  arme: '',
  calibre: '.22 LR',
  diametreMm: 5.6,
  distanceM: 25,
  clicValeur: 0.25,
  clicUnite: 'moa',
});

function memoire() {
  const m = new Map();
  return {
    getItem: (k) => (m.has(k) ? m.get(k) : null),
    setItem: (k, v) => { m.set(k, String(v)); },
    removeItem: (k) => { m.delete(k); },
  };
}

function supportParDefaut() {
  let s;
  try {
    s = globalThis.localStorage;
    s.getItem(CLE_SERIES); // la lecture seule suffit à savoir si le stockage est accessible
  } catch {
    return { support: memoire(), persistant: false, plein: false };
  }
  if (!s) return { support: memoire(), persistant: false, plein: false };
  try {
    const cle = '__appli-tir-essai__';
    s.setItem(cle, '1');
    s.removeItem(cle);
    return { support: s, persistant: true, plein: false };
  } catch {
    // Stockage accessible mais plein : les séries déjà enregistrées restent lisibles.
    return { support: s, persistant: true, plein: true };
  }
}

// Une série lisible a au moins une liste d'impacts. Tout le reste est remis en état ou écarté.
function serieValide(s) {
  return !!s && typeof s === 'object' && !Array.isArray(s) && Array.isArray(s.impacts);
}
function remettreEnEtat(s, i) {
  const impacts = s.impacts.filter((m) => m && Number.isFinite(m.x) && Number.isFinite(m.y));
  return {
    ...s,
    id: typeof s.id === 'string' && s.id ? s.id : `ancienne-${i}`,
    impacts,
    reglages: s.reglages && typeof s.reglages === 'object' ? s.reglages : {},
  };
}

// Remet une série au format courant. Toute évolution du format ajoute ici sa conversion.
export function migrer(donnees) {
  if (!donnees || typeof donnees !== 'object') return { version: VERSION_FORMAT, series: [] };
  // Format 0 : simple tableau. Formats suivants : objet avec la liste dans « series ».
  const brut = Array.isArray(donnees) ? donnees : Array.isArray(donnees.series) ? donnees.series : [];
  return { version: VERSION_FORMAT, series: brut.filter(serieValide).map(remettreEnEtat) };
}

export class Stockage {
  constructor(support) {
    if (support) { this.support = support; this.persistant = true; this.plein = false; }
    else Object.assign(this, supportParDefaut());
  }

  _lire(cle) {
    try {
      const brut = this.support.getItem(cle);
      return brut ? JSON.parse(brut) : null;
    } catch {
      return null;
    }
  }

  _ecrire(cle, valeur) {
    try {
      this.support.setItem(cle, JSON.stringify(valeur));
      return true;
    } catch {
      return false;
    }
  }

  lireSeries() {
    return migrer(this._lire(CLE_SERIES)).series;
  }

  // Renvoie l'identifiant de la série, ou null si l'écriture a échoué.
  enregistrerSerie(serie) {
    const series = this.lireSeries();
    const id = serie.id || `s${Date.now().toString(36)}${Math.floor(Math.random() * 1e6).toString(36)}`;
    const copie = { ...serie, id, date: serie.date || new Date().toISOString() };
    const i = series.findIndex((s) => s.id === id);
    if (i >= 0) series[i] = copie; else series.unshift(copie);
    return this._ecrire(CLE_SERIES, { version: VERSION_FORMAT, series }) ? id : null;
  }

  supprimerSerie(id) {
    const series = this.lireSeries();
    const reste = series.filter((s) => s.id !== id);
    if (reste.length === series.length) return false;
    return this._ecrire(CLE_SERIES, { version: VERSION_FORMAT, series: reste });
  }

  lireReglages() {
    const lus = this._lire(CLE_REGLAGES);
    return { ...REGLAGES_DEFAUT, ...(lus && typeof lus === 'object' && !Array.isArray(lus) ? lus : {}) };
  }

  // Brouillon : la série en cours, gardée à chaque impact pour survivre à un rechargement de la page.
  lireBrouillon() {
    const b = this._lire(CLE_BROUILLON);
    return serieValide(b) && b.impacts.length ? remettreEnEtat(b, 0) : null;
  }

  enregistrerBrouillon(serie) {
    return this._ecrire(CLE_BROUILLON, serie);
  }

  effacerBrouillon() {
    try { this.support.removeItem(CLE_BROUILLON); } catch { /* rien à effacer */ }
  }

  enregistrerReglages(reglages) {
    return this._ecrire(CLE_REGLAGES, { ...REGLAGES_DEFAUT, ...reglages });
  }
}
