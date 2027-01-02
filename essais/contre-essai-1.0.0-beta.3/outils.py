# Outils du contre-essai 1.0.0-beta.3 (testeur indépendant). Calculs refaits ici, sans reprendre ceux de l'appli.
import json, math, re, sys, time
from playwright.sync_api import sync_playwright

PORT = 8093
BASE = f'http://127.0.0.1:{PORT}/app/'
DOSSIER = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.3/'
PHOTOS = '/tmp/ce-b3/photos/'
CATALOGUE = json.load(open('/home/claude/clone-tir/app/donnees/cibles.json'))['cibles']
VERITE = json.load(open(DOSSIER + 'verite_photos_testeur.json'))
GROS = 'html { font-size: 200% !important; }'

R = []
def note(lot, code, ok, detail='', preuve=''):
    """ok : True = réussi, False = échec, None = non fait, autre = constat."""
    res = {True: 'réussi', False: 'échec', None: 'non fait'}.get(ok, 'constat') if isinstance(ok, (bool, type(None))) else 'constat'
    R.append({'lot': lot, 'code': code, 'resultat': res, 'detail': detail, 'preuve': preuve})
    print({'réussi': 'OK     ', 'échec': 'ECHEC  ', 'non fait': 'NONFAIT', 'constat': 'INFO   '}[res], code, '|', str(detail)[:900], flush=True)

def sauver(nom):
    json.dump(R, open(DOSSIER + nom, 'w'), ensure_ascii=False, indent=1)
    c = lambda r: sum(1 for x in R if x['resultat'] == r)
    print(f"\n{c('réussi')} réussis, {c('échec')} échecs, {c('non fait')} non faits, {c('constat')} constats / {len(R)}")

def modele(ident): return next(c for c in CATALOGUE if c['id'] == ident)

def nombre(texte):
    m = re.search(r'[-−]?\d+(?:,\d+)?', texte.replace('\u202f', '').replace('\u00a0', ''))
    return float(m.group(0).replace('−', '-').replace(',', '.')) if m else None

def groupement(imp):
    return max((math.hypot(a['xMm'] - b['xMm'], a['yMm'] - b['yMm']) for a in imp for b in imp), default=0)

def score(imp, mod, calibre=0):
    total = mouches = 0
    for m in imp:
        bord = max(0, math.hypot(m['xMm'], m['yMm']) - calibre / 2)
        total += max([z['valeur'] for z in mod['zones'] if bord <= z['diametre_mm'] / 2], default=0)
        if mod.get('mouche_mm') and bord <= mod['mouche_mm'] / 2: mouches += 1
    return total, mouches

def centre(imp):
    n = len(imp); return sum(m['xMm'] for m in imp) / n, -sum(m['yMm'] for m in imp) / n   # (droite, haut)

def apparier(proposes, verite, tol):
    """Appariement un pour un, du plus proche au plus loin. Rend (paires {indice vérité: (indice proposé, distance)}, indices proposés restés seuls)."""
    paires, pris = {}, set()
    cand = sorted((math.hypot(p['xMm'] - v['x'], p['yMm'] - v['y']), j, i) for i, p in enumerate(proposes) for j, v in enumerate(verite))
    for d, j, i in cand:
        if d > tol: break
        if j in paires or i in pris: continue
        paires[j] = (i, d); pris.add(i)
    return paires, [i for i in range(len(proposes)) if i not in pris]

class S:
    """Un navigateur, un contexte neuf, une page ; relève console, erreurs, requêtes hors de l'appli."""
    def __init__(self, pw, w=390, h=844, graine=7, args=None, ctx=None, base=BASE, **kw):
        self.base, self.graine = base, graine
        self.nav = None
        if ctx is None:
            self.nav = pw.chromium.launch(headless=True, args=args or [])
            ctx = self.nav.new_context(**{**dict(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True, locale='fr-FR', device_scale_factor=2), **kw})
        self.ctx = ctx
        self.logs, self.dehors = [], []
        self.page = self.nouvelle()
    def nouvelle(self):
        p = self.ctx.new_page(); p.set_default_timeout(12000)
        p.on('console', lambda m: self.logs.append(f'{m.type}: {m.text[:200]}') if m.type in ('error', 'warning') else None)
        p.on('pageerror', lambda e: self.logs.append(f'exception: {str(e)[:200]}'))
        origine = re.match(r'https?://[^/]+', self.base).group(0)
        p.on('request', lambda q: self.dehors.append(q.url) if not q.url.startswith((origine, 'data:', 'blob:')) else None)
        return p
    def ouvrir(self, route='', graine=True, page=None):
        p = page or self.page
        p.goto(self.base + (f'?graine={self.graine}' if graine else '') + route)
        p.wait_for_function('window.tir && window.tir.etat().route')
        return p
    def etat(self, page=None): return (page or self.page).evaluate('window.tir.etat()')
    def photo(self): return self.page.evaluate('window.tir.etat().photo')
    def choisir(self, ident='c50'):
        p = self.page
        if not p.query_selector('[data-cible]'):
            p.evaluate("location.hash = '#/cible'")
        p.wait_for_selector(f'[data-cible="{ident}"]'); p.tap(f'[data-cible="{ident}"]'); p.wait_for_selector('#btn-changer-cible')
    def donner(self, fichier, attente=60000):
        """Donne un fichier à l'écran photo. Rend ('correction', durée) ou ('refus', message, durée)."""
        p = self.page
        if not p.query_selector('#btn-photo-choisir'):
            p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir')
        t0 = time.time()
        p.set_input_files('#photo-fichier', fichier)
        p.wait_for_function("""() => document.querySelector('#photo-toile') || (() => { const m = document.querySelector('#photo-etat'); return m && !m.hidden && m.classList.contains('erreur'); })()""", timeout=attente)
        d = time.time() - t0
        if p.query_selector('#photo-toile'): return ('correction', d)
        return ('refus', p.inner_text('#photo-etat'), d)
    def toucher_mm(self, x, y):
        p = self.page
        demi = self.photo()['vue']['demi']
        r = p.eval_on_selector('#photo-vue', 'e => { e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }')
        p.touchscreen.tap(r[0] + (0.5 + x / (2 * demi)) * r[2], r[1] + (0.5 + y / (2 * demi)) * r[3])
        p.wait_for_timeout(120)
    def resultat(self):
        return self.page.evaluate("""() => { const t = (s) => { const el = document.querySelector(s); return el ? el.innerText.replace(/\\s+/g, ' ').trim() : null; };
          return { titre: t('h1'), simule: t('#bandeau-simule'), groupement: t('#val-groupement'), impacts: t('#val-impacts'), score: t('#val-score'), mouches: t('#val-mouches'), ecart: t('#val-ecart'), reglage: t('#reglage'), calcule: t('#arme-serie'), adresse: location.hash }; }""")
    def essai_pret(self, delai=15000):
        self.page.tap('#btn-essai')
        self.page.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=delai)
    def tirer(self, n):
        p = self.page; depart = len(self.etat()['tir']['impacts'])
        for i in range(n):
            p.tap('#btn-coup'); p.wait_for_function(f"window.tir.etat().tir.impacts.length === {depart + i + 1}", timeout=9000); p.wait_for_timeout(750)
    def deborde(self):
        return self.page.evaluate('document.documentElement.scrollWidth > window.innerWidth + 1')
    def cap(self, nom, pleine=False):
        self.page.screenshot(path=DOSSIER + nom + '.png', full_page=pleine); return nom + '.png'
    def fermer(self):
        (self.nav or self.ctx).close()
