# Outils du CINQUIÈME CONTRÔLE : c4-outils-b4.py repris tel quel.
# QUATRIÈME CONTRÔLE : c3-outils-b4.py repris tel quel.
# Troisième contrôle : même copie que c2-outils-b4.py, où « feuille fermée » attend aussi la fin du voile sourd.
# Second contrôle : même copie, où « feuille fermée » veut dire « plus de voile actif » (le voile transparent reste un tiers de seconde).
# Copie des outils du contre-essai 1.0.0-beta.4 (autre testeur), pour rejouer ses scénarios sur la bêta 5. Seuls l'adresse et le dossier de sortie changent.
# Outils du contre-essai 1.0.0-beta.4 (testeur indépendant). Les calculs sont refaits ici, sans reprendre ceux de l'appli.
import json, math, os, re, sys, time
from playwright.sync_api import sync_playwright

PORT = 8093
BASE = 'http://localhost:8090/app/'   # serveur de l'équipe, bêta 5
DOSSIER = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
TMP = '/tmp/ce-b4/'
PHOTOS = TMP + 'photos/'
CATALOGUE = json.load(open('/home/claude/clone-tir/app/donnees/cibles.json'))['cibles']
GROS = 'html { font-size: 200% !important; }'

R = []


def note(lot, code, ok, detail='', preuve=''):
    """ok : True = réussi, False = échec, None = non fait, autre chose = constat."""
    res = {True: 'réussi', False: 'échec', None: 'non fait'}.get(ok, 'constat') if isinstance(ok, (bool, type(None))) else 'constat'
    R.append({'lot': lot, 'code': code, 'resultat': res, 'detail': str(detail), 'preuve': preuve})
    print({'réussi': 'OK     ', 'échec': 'ECHEC  ', 'non fait': 'NONFAIT', 'constat': 'INFO   '}[res], code, '|', str(detail)[:1200], flush=True)


def sauver(nom):
    json.dump(R, open(DOSSIER + nom, 'w'), ensure_ascii=False, indent=1)
    c = lambda r: sum(1 for x in R if x['resultat'] == r)
    print(f"\n{c('réussi')} réussis, {c('échec')} échecs, {c('non fait')} non faits, {c('constat')} constats / {len(R)}")


def modele(ident):
    return next(c for c in CATALOGUE if c['id'] == ident)


def nombre(texte):
    m = re.search(r'[-−]?\d+(?:,\d+)?', (texte or '').replace('\u202f', '').replace('\u00a0', ''))
    return float(m.group(0).replace('−', '-').replace(',', '.')) if m else None


def arrondi(x):
    """Arrondi au plus proche, demi vers le haut (comme on arrondit à la main)."""
    return math.floor(x + 0.5)


# --- Mes recalculs ------------------------------------------------------------------
def groupement(imp):
    return max((math.hypot(a['xMm'] - b['xMm'], a['yMm'] - b['yMm']) for a in imp for b in imp), default=0)


def score(imp, mod, calibre=0):
    total = mouches = 0
    for m in imp:
        bord = max(0, math.hypot(m['xMm'], m['yMm']) - calibre / 2)
        total += max([z['valeur'] for z in mod['zones'] if bord <= z['diametre_mm'] / 2], default=0)
        if mod.get('mouche_mm') and bord <= mod['mouche_mm'] / 2:
            mouches += 1
    return total, mouches


def centre(imp):
    n = len(imp)
    return sum(m['xMm'] for m in imp) / n, -sum(m['yMm'] for m in imp) / n   # (droite, haut)


def mm_par_clic(valeur, unite, distance_m):
    if unite == 'mrad':
        return valeur * distance_m                      # 1 milliradian = 1 mm par mètre
    return valeur * 100000 * math.tan(math.radians(1 / 60)) * distance_m / 100   # 1 minute d'angle à 100 m


def clics(imp, valeur, unite, distance_m):
    """Rend (clics dérive, sens, clics hausse, sens) : on ramène le groupement vers le centre."""
    d, h = centre(imp)
    mm = mm_par_clic(valeur, unite, distance_m)
    nd, nh = arrondi(abs(d) / mm), arrondi(abs(h) / mm)
    return nd, ('gauche' if d > 0 else 'droite') if nd else None, nh, ('bas' if h > 0 else 'haut') if nh else None


def phrase_clics(imp, valeur, unite, distance_m):
    nd, sd, nh, sh = clics(imp, valeur, unite, distance_m)
    mots = {'gauche': 'vers la gauche', 'droite': 'vers la droite', 'haut': 'vers le haut', 'bas': 'vers le bas'}
    m = []
    if nd: m.append(f"Dérive : {nd} clic{'s' if nd > 1 else ''} {mots[sd]}")
    if nh: m.append(f"Hausse : {nh} clic{'s' if nh > 1 else ''} {mots[sh]}")
    return m


def apparier(proposes, verite, tol):
    """Appariement un pour un, du plus proche au plus loin. proposes : [{xMm, yMm}], verite : [{x, y}]."""
    paires, pris = {}, set()
    cand = sorted((math.hypot(p['xMm'] - v['x'], p['yMm'] - v['y']), j, i) for i, p in enumerate(proposes) for j, v in enumerate(verite))
    for d, j, i in cand:
        if d > tol: break
        if j in paires or i in pris: continue
        paires[j] = (i, d); pris.add(i)
    return paires, [i for i in range(len(proposes)) if i not in pris]


VIDER = """async () => { const b = await new Promise((ok, ko) => { const d = indexedDB.open('tir'); d.onsuccess = () => ok(d.result); d.onerror = () => ko(d.error); });
  const s = {}; for (const n of [...b.objectStoreNames]) s[n] = await new Promise((ok) => { const q = b.transaction(n).objectStore(n).getAll(); q.onsuccess = () => ok(q.result.map((l) => { const c = { ...l }; if (c.photo) c.photo = 'photo de ' + c.photo.size + ' octets'; return c; })); });
  const v = b.version; b.close(); return { version: v, magasins: s }; }"""


class S:
    """Un navigateur, un contexte neuf, une page ; relève console, erreurs, requêtes hors de l'appli."""
    def __init__(self, pw, w=390, h=844, graine=7, args=None, ctx=None, base=BASE, jour=None, **kw):
        self.base, self.graine = base, graine
        self.nav = None
        if ctx is None:
            self.nav = pw.chromium.launch(headless=True, args=args or [])
            ctx = self.nav.new_context(**{**dict(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True, locale='fr-FR', timezone_id='Europe/Paris', device_scale_factor=2), **kw})
        self.ctx = ctx
        self.logs, self.dehors = [], []
        self.jour = jour
        self.page = self.nouvelle()

    def nouvelle(self):
        p = self.ctx.new_page(); p.set_default_timeout(12000)
        p.on('console', lambda m: self.logs.append(f'{m.type}: {m.text[:200]}') if m.type in ('error', 'warning') else None)
        p.on('pageerror', lambda e: self.logs.append(f'exception: {str(e)[:200]}'))
        origine = re.match(r'https?://[^/]+', self.base).group(0)
        p.on('request', lambda q: self.dehors.append(q.url) if not q.url.startswith((origine, 'data:', 'blob:')) else None)
        if self.jour:
            p.clock.set_fixed_time(self.jour)     # « AAAA-MM-JJTHH:MM:SS » : la date du jour vue par l'appli
        return p

    def ouvrir(self, route='', graine=True, page=None):
        p = page or self.page
        p.goto(self.base + (f'?graine={self.graine}' if graine else '') + route)
        p.wait_for_function('window.tir && window.tir.etat().route')
        return p

    def etat(self, page=None): return (page or self.page).evaluate('window.tir.etat()')
    def photo(self): return self.page.evaluate('window.tir.etat().photo')
    def base_de_donnees(self, page=None): return (page or self.page).evaluate(VIDER)

    def choisir(self, ident='c50'):
        p = self.page
        if not p.query_selector('[data-cible]'):
            p.evaluate("location.hash = '#/cible'")
        p.wait_for_selector(f'[data-cible="{ident}"]'); p.tap(f'[data-cible="{ident}"]'); p.wait_for_selector('#btn-changer-cible')

    def aller(self, route, attendre=None):
        p = self.page
        p.evaluate(f"location.hash = '{route}'")
        p.wait_for_function(f"window.tir.etat().route === '{route}'")
        if attendre: p.wait_for_selector(attendre)
        p.wait_for_timeout(80)

    # --- Matériel ---
    def materiel(self):
        p = self.page
        if p.evaluate('location.hash') != '#/materiel':
            p.tap('nav.onglets a[href="#/materiel"]')
        p.wait_for_selector('#btn-arme-ajouter'); p.wait_for_timeout(60)

    def feuille_fermee(self):
        self.page.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')")
        self.page.wait_for_timeout(80)

    def arme(self, nom, clic='0.25|moa', distance='25', calibre='5.6', lot=None, ouvrir=True):
        """Ajoute une arme par l'écran. Rend True si la feuille s'est fermée (fiche gardée)."""
        p = self.page
        if ouvrir:
            self.materiel(); p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom')
        p.fill('#fiche-arme-nom', nom); p.select_option('#fiche-arme-clic', clic); p.fill('#fiche-arme-distance', distance); p.select_option('#fiche-arme-calibre', calibre)
        if lot is not None: p.select_option('#fiche-arme-lot', lot)
        p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(450)
        return p.query_selector('.voile:not(.parti)') is None

    def lot(self, nom, calibre='5.6', stock='100', seuil='', ouvrir=True):
        p = self.page
        if ouvrir:
            self.materiel(); p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom')
        p.fill('#lot-nom', nom); p.select_option('#lot-calibre', calibre); p.fill('#lot-stock', stock); p.fill('#lot-seuil', seuil)
        p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(450)
        return p.query_selector('.voile:not(.parti)') is None

    def seance(self, date, controlee=True, lieu='', notes='', ouvrir=True):
        p = self.page
        if ouvrir:
            self.materiel(); p.tap('#btn-seance-ajouter'); p.wait_for_selector('#seance-date')
        p.fill('#seance-date', date); p.fill('#seance-lieu', lieu); p.fill('#seance-notes', notes)
        if p.is_checked('#seance-controlee') != controlee: p.tap('label[for="seance-controlee"]')
        p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(450)
        return p.query_selector('.voile:not(.parti)') is None

    def listes(self):
        """Ce que l'écran Matériel affiche : armes, lots, séances, phrases du carnet."""
        return self.page.evaluate("""() => { const t = (el) => el.innerText.replace(/\\s+/g, ' ').trim();
          return { armes: [...document.querySelectorAll('[data-arme]')].map((b) => ({ id: b.dataset.arme, texte: t(b) })),
                   lots: [...document.querySelectorAll('[data-lot]')].map((b) => ({ id: b.dataset.lot, texte: t(b) })),
                   seances: [...document.querySelectorAll('[data-seance]')].map((b) => ({ id: b.dataset.seance, texte: t(b) })),
                   carnet: [...document.querySelectorAll('#carnet-resume p')].map(t), alerte: document.querySelector('#carnet-resume').classList.contains('alerte'),
                   annonce: (document.querySelector('main > .message') || {}).innerText || null }; }""")

    # --- Photo ---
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

    def valider_photo(self):
        p = self.page
        p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(150)

    # --- Résultat, tir simulé ---
    def resultat(self):
        return self.page.evaluate("""() => { const t = (s) => { const el = document.querySelector(s); return el ? el.innerText.replace(/\\s+/g, ' ').trim() : null; };
          return { titre: t('h1'), simule: t('#bandeau-simule'), groupement: t('#val-groupement'), impacts: t('#val-impacts'), score: t('#val-score'), mouches: t('#val-mouches'), ecart: t('#val-ecart'),
                   reglage: [...document.querySelectorAll('#reglage p.consigne')].map((e) => e.innerText.replace(/\\s+/g, ' ').trim()), reglage_texte: t('#reglage'), calcule: t('#arme-serie'),
                   coups: t('#coups-serie'), stock: t('#stock-serie'), bas: t('#stock-bas'), munitions: t('#munitions-serie'), adresse: location.hash }; }""")

    def essai_pret(self, delai=15000):
        self.page.tap('#btn-essai')
        self.page.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=delai)

    def tirer(self, n):
        p = self.page; depart = len(self.etat()['tir']['impacts'])
        for i in range(n):
            p.tap('#btn-coup'); p.wait_for_function(f"window.tir.etat().tir.impacts.length === {depart + i + 1}", timeout=9000); p.wait_for_timeout(750)

    def serie_simulee(self, n=3):
        """Depuis l'accueil : essai sans caméra, n tirs, Terminer. Rend les impacts lus juste avant de terminer."""
        p = self.page
        if p.evaluate('location.hash') not in ('#/tir', ''): self.aller('#/tir', '#btn-essai')
        self.essai_pret(); self.tirer(n)
        imp = self.etat()['tir']['impacts']
        p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(150)
        return imp

    def deborde(self):
        return self.page.evaluate('document.documentElement.scrollWidth > window.innerWidth + 1')

    def cap(self, nom, pleine=False):
        self.page.screenshot(path=DOSSIER + nom + '.png', full_page=pleine); return nom + '.png'

    def fermer(self):
        (self.nav or self.ctx).close()
