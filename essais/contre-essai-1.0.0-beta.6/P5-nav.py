#!/usr/bin/env python3
"""Contre-essai 1.0 bêta 6, TROISIÈME CONTRÔLE : outils du testeur indépendant pour piloter l'appli dans Chromium, au format téléphone.
Copie de nav.py du premier passage ; seuls changent les noms des sorties, qui commencent par « P3- ».
Écrit sans reprendre les essais de l'équipe. Rien ici n'est un essai sur un vrai téléphone."""
import json, os, re, sys, time
from pathlib import Path

ICI = Path(__file__).resolve().parent
BASE = os.environ.get('CE_BASE', 'http://localhost:8090/app/')
TEL = dict(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR')
PHOTOS = Path('/tmp/ce6')

# Retards posés par le testeur dans la page. Rien n'est ralenti tant que window.__tl est vide.
#  - idb : { magasin: ms } ou idbTout : chaque lecture d'IndexedDB attend, la transaction restant ouverte
#    (des demandes « count » la tiennent en vie : les lectures à plusieurs temps continuent de marcher) ;
#  - ecritures : la fin de chaque transaction en écriture est annoncée en retard ;
#  - photo : createImageBitmap attend ; camera : getUserMedia attend ; verrou : wakeLock.request attend.
# Le script relève aussi les flux de caméra ouverts, les verrous d'écran, les appels à scrollTo et les poses du voile « sourd ».
RETARDS_JS = r"""
(() => {
  const L = window.__tl = { idb: {}, idbTout: 0, ecritures: 0, photo: 0, camera: 0, cameraRefus: false, verrou: 0, verrouFaux: false, flux: [], verrous: [], defile: [], voiles: [], rejets: [] };
  const attendre = (ms) => new Promise((ok) => setTimeout(ok, ms));
  // Cinquième contrôle : écriture refusée. echecPut = nom d'un magasin : toute écriture « put » dans ce magasin annule le bloc
  // en cours et lève une erreur de place, comme un téléphone plein. echecs compte les refus.
  L.echecPut = null; L.echecs = 0;
  const vraiPut = IDBObjectStore.prototype.put;
  IDBObjectStore.prototype.put = function (...a) {
    if (L.echecPut && L.echecPut === this.name) { L.echecs++; try { this.transaction.abort(); } catch (e) { /* déjà annulé */ } throw new DOMException('Écriture refusée (testeur)', 'QuotaExceededError'); }
    return vraiPut.apply(this, a);
  };
  const prop = Object.getOwnPropertyDescriptor(IDBRequest.prototype, 'onsuccess');
  Object.defineProperty(IDBRequest.prototype, 'onsuccess', { configurable: true, get() { return prop.get.call(this); },
    set(g) {
      if (typeof g !== 'function' || this instanceof IDBOpenDBRequest) { prop.set.call(this, g); return; }
      const req = this;
      prop.set.call(this, function (ev) {
        const src = req.source, magasin = src && (src.objectStore || src), nom = magasin && magasin.name;
        const curseur = req.result && typeof req.result === 'object' && 'primaryKey' in req.result && typeof req.result.continue === 'function';
        const d = curseur ? 0 : ((nom && L.idb[nom]) || L.idbTout || 0);
        if (!d) return g.call(req, ev);
        const fin = performance.now() + d;
        const tourner = () => {
          if (performance.now() >= fin) { g.call(req, ev); return; }
          let r; try { r = magasin.count(); } catch (e) { g.call(req, ev); return; }
          prop.set.call(r, tourner);
        };
        tourner();
      });
    } });
  const propT = Object.getOwnPropertyDescriptor(IDBTransaction.prototype, 'oncomplete');
  Object.defineProperty(IDBTransaction.prototype, 'oncomplete', { configurable: true, get() { return propT.get.call(this); },
    set(g) {
      if (typeof g !== 'function') { propT.set.call(this, g); return; }
      const t = this;
      propT.set.call(this, function (ev) { const d = t.mode === 'readwrite' ? (L.ecritures || 0) : 0; if (d) setTimeout(() => g.call(t, ev), d); else g.call(t, ev); });
    } });
  if (window.createImageBitmap) { const c = window.createImageBitmap.bind(window); window.createImageBitmap = (...a) => (L.photo ? attendre(L.photo).then(() => c(...a)) : c(...a)); }
  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
    const vrai = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = async (c) => {
      if (L.camera) await attendre(L.camera);
      if (L.cameraRefus) throw new DOMException('refus', L.cameraRefus === true ? 'NotAllowedError' : L.cameraRefus);
      const f = await vrai(c); L.flux.push(f); return f;
    };
  }
  if (navigator.wakeLock && navigator.wakeLock.request) {
    const vrai = navigator.wakeLock.request.bind(navigator.wakeLock);
    navigator.wakeLock.request = async (t) => {
      if (L.verrou) await attendre(L.verrou);
      if (L.verrouFaux) { const v = { released: false, type: t, release() { this.released = true; return Promise.resolve(); }, addEventListener() {} }; L.verrous.push(v); return v; }
      const v = await vrai(t); L.verrous.push(v); return v;
    };
  }
  const defiler = window.scrollTo.bind(window);
  window.scrollTo = (...a) => { L.defile.push({ t: Math.round(performance.now()), hash: location.hash }); return defiler(...a); };
  new MutationObserver((ms) => { for (const m of ms) for (const n of m.addedNodes) if (n.classList && n.classList.contains('sourd')) L.voiles.push({ t: Math.round(performance.now()), hash: location.hash }); })
    .observe(document, { childList: true, subtree: true });
  window.addEventListener('unhandledrejection', (ev) => L.rejets.push(String(ev.reason && ev.reason.stack || ev.reason)));
})();
"""

VUE_JS = r"""
(() => {
  const h1 = document.querySelector('#appli h1');
  const feuille = document.querySelector('.voile .feuille h2');
  const courant = document.querySelector('nav.onglets a[aria-current="page"]');
  const E = window.tir ? window.tir.etat() : {};
  const L = window.__tl || { flux: [], verrous: [], defile: [], voiles: [], rejets: [] };
  return {
    hash: location.hash, route: E.route, titre: h1 ? h1.textContent.trim() : null, titreDoc: document.title,
    onglet: courant ? courant.getAttribute('href') : null, onglets: !!document.querySelector('nav.onglets'),
    feuille: feuille ? feuille.textContent.trim() : null, sourd: !!document.querySelector('.sourd'),
    tir: E.tir ? { mode: E.tir.mode, etat: E.tir.etat, n: E.tir.impacts.length, images: E.tir.images } : null,
    minuteur: E.minuteur ? { mot: E.minuteur.mot, type: E.minuteur.type, i: E.minuteur.i } : null,
    coursDom: !!document.getElementById('minuteur-cours'), tirDom: !!document.querySelector('main.tir'),
    vide: document.getElementById('appli').children.length === 0, defilement: Math.round(window.scrollY),
    inerte: !!(document.querySelector('#appli main') && document.querySelector('#appli main').inert),
    flux: L.flux.map((f) => f.getTracks().map((t) => t.readyState).join(',')), verrous: L.verrous.map((v) => v.released),
    nDefile: L.defile.length, nVoiles: L.voiles.length, rejets: L.rejets.slice(),
    message: (document.querySelector('#appli .message') || {}).textContent || null,
    erreur: (document.querySelector('#appli .message.erreur') || {}).textContent || null,
    maintenant: Math.round(performance.now()),
  };
})()
"""

TITRES = {'#/tir': 'Tir', '#/cible': 'Ta cible', '#/progression': 'Progression', '#/materiel': 'Matériel', '#/minuteur': 'Minuteur', '#/photo': 'Photo'}
ONGLETS = {'#/tir': '#/tir', '#/cible': '#/tir', '#/progression': '#/progression', '#/materiel': '#/materiel', '#/minuteur': '#/minuteur', '#/photo': '#/tir'}


def anomalies(v, titre_photo=('Photo', 'Vérifie les impacts'), feuille_attendue=None):
    """Ce que l'écran montre est-il celui que dit l'adresse ? Rend la liste des écarts (vide si tout va)."""
    a, h = [], v['hash'] or '#/tir'
    if v['vide']: a.append('page blanche')
    if v.get('inerte'): a.append('l\'écran affiché est resté inerte : il n\'obéit ni au doigt ni au clavier')
    if h in ('#/essai', '#/direct'):
        if not v['tirDom']: a.append(f'adresse {h} mais pas d\'écran de tir (titre « {v["titre"]} »)')
    elif h == '#/minuteur/cours':
        if not v['coursDom'] and v['titre'] != 'Résultat du match': a.append(f'adresse {h} mais pas de minuteur plein écran (titre « {v["titre"]} »)')
    else:
        if v['tirDom']: a.append(f'écran de tir affiché sous l\'adresse {h}')
        if v['coursDom']: a.append(f'minuteur plein écran affiché sous l\'adresse {h}')
        if v['tir']: a.append(f'une série est restée ouverte derrière l\'écran ({v["tir"]})')
        if v['minuteur']: a.append(f'un minuteur tourne derrière l\'écran ({v["minuteur"]})')
        if h.startswith('#/serie/'):
            if v['titre'] not in ('Résultat', 'Série'): a.append(f'adresse d\'une série mais titre « {v["titre"]} »')
            if v['onglet'] != '#/progression': a.append(f'onglet signalé {v["onglet"]} sous une série')
        elif h == '#/photo':
            if v['titre'] not in titre_photo: a.append(f'adresse #/photo mais titre « {v["titre"]} »')
        elif h in TITRES:
            if v['titre'] != TITRES[h]: a.append(f'adresse {h} mais titre « {v["titre"]} »')
            if v['onglet'] != ONGLETS[h]: a.append(f'adresse {h} mais onglet signalé {v["onglet"]}')
            if not v['titreDoc'].startswith(TITRES[h]): a.append(f'adresse {h} mais titre de page « {v["titreDoc"]} »')
    if v['feuille'] != feuille_attendue: a.append(f'feuille ouverte : « {v["feuille"]} » (attendu : {feuille_attendue})')
    if any('live' in f for f in v['flux']) and h != '#/direct': a.append(f'caméra restée ouverte : {v["flux"]}')
    if any(r is False for r in v['verrous']) and h not in ('#/direct', '#/minuteur/cours'): a.append(f'écran gardé allumé pour rien : {v["verrous"]}')
    if v['rejets']: a.append(f'erreur non rattrapée : {v["rejets"][:2]}')
    return a


class Tel:
    """Une page neuve au format téléphone, avec son propre stockage."""

    def __init__(self, nav, base=None, params='?graine=7', retards=True, **options):
        self.ctx = nav.new_context(**{**TEL, 'service_workers': 'block', **options})
        if retards: self.ctx.add_init_script(RETARDS_JS)
        self.page = self.ctx.new_page()
        self.erreurs = []
        self.page.on('console', lambda m: self.erreurs.append(f'{m.type}: {m.text}') if m.type == 'error' else None)
        self.page.on('pageerror', lambda e: self.erreurs.append(f'exception: {e}'))
        self.base, self.params = base or BASE, params

    def ouvrir(self, route=''):
        self.page.goto(self.base + self.params + route)
        self.page.wait_for_function('window.tir && window.tir.etat().route')
        return self.page

    def etat(self): return self.page.evaluate('window.tir.etat()')
    def vue(self): return self.page.evaluate(VUE_JS)
    def lent(self, **kw): self.page.evaluate('(k) => Object.assign(window.__tl, k)', kw)
    def vite(self): self.page.evaluate("Object.assign(window.__tl, { idb: {}, idbTout: 0, ecritures: 0, photo: 0, camera: 0, cameraRefus: false, verrou: 0 })")

    def toucher(self, sel, attendre_voile=True, **o):
        """Toucher posé : attend que le voile « sourd » soit parti, comme un tireur qui lit avant de toucher."""
        if attendre_voile: self.page.wait_for_function("!document.querySelector('.sourd')")
        self.page.tap(sel, **o)

    def brut(self, sel):
        """Toucher immédiat aux coordonnées de l'élément, sans attendre le voile ni que l'élément soit « prêt »."""
        b = self.page.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
        self.page.touchscreen.tap(b[0], b[1])

    def titre(self, t, delai=15000):
        self.page.wait_for_function(f"(document.querySelector('#appli h1') || {{}}).textContent === {json.dumps(t)}", timeout=delai)

    def aller(self, route):
        self.page.evaluate(f"location.hash = {json.dumps(route)}")

    def choisir(self, identifiant='c50'):
        p = self.page
        if not p.query_selector('[data-cible]'): self.aller('#/cible')
        p.wait_for_selector(f'[data-cible="{identifiant}"]')
        self.toucher(f'[data-cible="{identifiant}"]')
        p.wait_for_selector('#btn-changer-cible')

    def essai_pret(self, delai=20000):
        self.toucher('#btn-essai')
        self.page.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=delai)

    def tirer(self, n=1, attendre=True, delai=9000):
        p = self.page
        for _ in range(n):
            depart = p.evaluate('window.tir.etat().tir.verite.length')
            p.wait_for_function("document.querySelector('#btn-coup') && !document.querySelector('#btn-coup').disabled && document.querySelector('#btn-coup').getAttribute('aria-disabled') !== 'true'", timeout=delai)
            self.toucher('#btn-coup')
            p.wait_for_function(f'window.tir.etat().tir.verite.length === {depart + 1}', timeout=delai)
            if attendre:
                try: p.wait_for_function(f'window.tir.etat().tir.impacts.length >= {depart + 1}', timeout=delai)
                except Exception: pass

    def capture(self, nom, pleine=False):
        chemin = ICI / f'P5-{nom}.png'
        self.page.screenshot(path=str(chemin), full_page=pleine)
        return f'essais/contre-essai-1.0.0-beta.6/P5-{nom}.png'

    def fermer(self): self.ctx.close()


class Carnet:
    """Relevé des contrôles : chaque contrôle a un numéro, ce qui est attendu, ce qui est obtenu."""

    def __init__(self, nom):
        self.nom, self.lignes, self.debut = 'P5-' + nom + os.environ.get('CE_SUFFIXE', ''), [], time.time()

    def note(self, ident, quoi, ok, obtenu='', attendu='', preuve=None, etapes=None):
        l = {'id': ident, 'quoi': quoi, 'resultat': 'réussi' if ok else 'échec', 'attendu': attendu, 'obtenu': obtenu, 'preuve': preuve, 'etapes': etapes}
        self.lignes.append(l)
        print(f"{ident} {'RÉUSSI' if ok else 'ÉCHEC '} {quoi} — {str(obtenu)[:400]}", flush=True)
        return ok

    def non_lance(self, ident, quoi, raison):
        self.lignes.append({'id': ident, 'quoi': quoi, 'resultat': 'non lancé', 'obtenu': raison})
        print(f'{ident} NON LANCÉ {quoi} — {raison}', flush=True)

    def ecrire(self):
        r = {'nom': self.nom, 'date': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'base': BASE, 'duree_s': round(time.time() - self.debut, 1),
             'faits': len(self.lignes), 'reussis': sum(1 for l in self.lignes if l['resultat'] == 'réussi'),
             'echecs': sum(1 for l in self.lignes if l['resultat'] == 'échec'), 'non_lances': sum(1 for l in self.lignes if l['resultat'] == 'non lancé'), 'controles': self.lignes}
        (ICI / f'{self.nom}.json').write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n')
        print(f"\n{self.nom} : {r['faits']} contrôles, {r['reussis']} réussis, {r['echecs']} échecs, {r['non_lances']} non lancés — {self.nom}.json", flush=True)
        return r


def proteger(carnet, ident, quoi, f):
    """Lance un scénario ; une exception du pilote est un échec du contrôle, pas un arrêt du script."""
    try:
        return f()
    except Exception as e:
        carnet.note(ident, quoi, False, obtenu=f'{type(e).__name__} : {str(e).splitlines()[0][:300]}')
        return None
