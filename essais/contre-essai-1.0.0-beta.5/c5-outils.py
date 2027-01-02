# Outils du CINQUIÈME CONTRÔLE : c4-outils.py repris tel quel.
# Outils du QUATRIÈME CONTRÔLE (c3-outils.py repris tel quel : le voile sourd se pose maintenant aussi à chaque écran affiché).
# Outils du troisième contrôle (repris de c2-outils.py). Ce qui a changé dans l'appli : un voile transparent (« .sourd ») couvre l'écran
# un tiers de seconde après l'apparition d'une feuille, d'une étape, des gongs, du résultat, ou le premier toucher d'une confirmation.
# Outils du second contrôle de la 1.0.0-beta.5 (testeur indépendant). Repris de outils.py, adaptés à ce qui a changé :
# une feuille fermée laisse un voile transparent un tiers de seconde ; les boutons du plein écran n'obéissent pas pendant 350 ms après un changement.
import json, math, os, re, sys, time
from playwright.sync_api import sync_playwright

BASE = 'http://localhost:8090/app/'          # serveur de l'équipe (lecture seule)
DOSSIER = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
TMP = '/tmp/ce-b5/'
CATALOGUE = json.load(open('/home/claude/clone-tir/app/donnees/cibles.json'))['cibles']
GROS = 'html { font-size: 200% !important; }'

R = []


def note(lot, code, ok, detail='', preuve=''):
    """ok : True = réussi, False = échec, None = non fait, autre chose = constat."""
    res = {True: 'réussi', False: 'échec', None: 'non fait'}.get(ok, 'constat') if isinstance(ok, (bool, type(None))) else 'constat'
    R.append({'lot': lot, 'code': code, 'resultat': res, 'detail': str(detail), 'preuve': preuve})
    print({'réussi': 'OK     ', 'échec': 'ECHEC  ', 'non fait': 'NONFAIT', 'constat': 'INFO   '}[res], code, '|', str(detail)[:1500], flush=True)


def sauver(nom):
    json.dump(R, open(DOSSIER + nom, 'w'), ensure_ascii=False, indent=1)
    c = lambda r: sum(1 for x in R if x['resultat'] == r)
    print(f"\n{c('réussi')} réussis, {c('échec')} échecs, {c('non fait')} non faits, {c('constat')} constats / {len(R)}")


# Mon propre relevé, posé dans la page avant l'appli : ce que l'écran montre et quand (horloge de la page),
# et les appels réels à l'audio du navigateur (oscillateurs et tampons lancés). Indépendant du journal de l'appli.
ESPION = r"""
(() => {
  window.__vu = []; window.__audio = [];
  const lire = () => { const v = document.getElementById('minuteur-cours'); if (!v) return null;
    const m = document.getElementById('min-mot'), t = document.getElementById('min-temps');
    return { cl: v.className.replace('minuteur-cours', '').trim(), mot: m ? m.textContent : '', fond: getComputedStyle(v).backgroundColor, temps: t ? t.textContent : '' }; };
  let dernier = '';
  const voir = () => { const x = lire(); const cle = x ? x.cl + '|' + x.mot : 'hors'; if (cle !== dernier) { dernier = cle; window.__vu.push({ t: performance.now(), ...(x || { cl: 'hors', mot: '' }) }); } };
  new MutationObserver(voir).observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
  const AC = window.AudioContext || window.webkitAudioContext;
  if (AC) {
    const o0 = OscillatorNode.prototype.start;
    OscillatorNode.prototype.start = function (q) { window.__audio.push({ t: performance.now(), quoi: 'bip', hz: this.frequency.value, quand: q, ctx: this.context.currentTime, etat: this.context.state }); return o0.apply(this, arguments); };
    const b0 = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function (q, d, dur) { window.__audio.push({ t: performance.now(), quoi: 'fichier', duree: this.buffer ? this.buffer.duration : null, jouee: dur, etat: this.context.state }); return b0.apply(this, arguments); };
  }
})();
"""

VIDER = """async () => { const b = await new Promise((ok, ko) => { const d = indexedDB.open('tir'); d.onsuccess = () => ok(d.result); d.onerror = () => ko(d.error); });
  const s = {}; for (const n of [...b.objectStoreNames]) s[n] = await new Promise((ok) => { const q = b.transaction(n).objectStore(n).getAll(); q.onsuccess = () => ok(q.result.map((l) => { const c = { ...l }; if (c.photo) c.photo = 'photo de ' + c.photo.size + ' octets'; if (c.valeur && c.valeur.octets) c.valeur = { type: c.valeur.type, octets: c.valeur.octets.byteLength }; return c; })); });
  const v = b.version; b.close(); return { version: v, magasins: s }; }"""


class S:
    """Un navigateur, un contexte neuf, une page ; relève console, erreurs, requêtes hors de l'appli."""
    def __init__(self, pw, w=390, h=844, args=None, ctx=None, base=BASE, horloge=True, sw='block', nav=None, **kw):
        self.base = base
        self.nav = None
        self.horloge = horloge
        if ctx is None:
            self.nav = nav or pw.chromium.launch(headless=True, args=args or [])
            self.propre = nav is None
            ctx = self.nav.new_context(**{**dict(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True, locale='fr-FR', timezone_id='Europe/Paris', device_scale_factor=2, service_workers=sw), **kw})
        self.ctx = ctx
        self.logs, self.dehors, self.requetes = [], [], []
        self.page = self.nouvelle()

    def nouvelle(self, horloge=None):
        p = self.ctx.new_page(); p.set_default_timeout(12000)
        p.on('console', lambda m: self.logs.append(f'{m.type}: {m.text[:300]}') if m.type in ('error', 'warning') and 'blocked by Playwright' not in m.text else None)
        p.on('pageerror', lambda e: self.logs.append(f'exception: {str(e)[:300]}'))
        origine = re.match(r'https?://[^/]+', self.base).group(0)
        p.on('request', lambda q: (self.requetes.append(q.url), self.dehors.append(q.url) if not q.url.startswith((origine, 'data:', 'blob:')) else None))
        p.add_init_script(ESPION)
        if self.horloge if horloge is None else horloge:
            p.clock.install()
        return p

    def ouvrir(self, route='#/minuteur', page=None, params='?graine=7'):
        p = page or self.page
        p.goto(self.base + params + route)
        p.wait_for_function('window.tir && window.tir.etat().route')
        if route == '#/minuteur': p.wait_for_selector('#liste-epreuves')
        return p

    def etat(self, page=None): return (page or self.page).evaluate('window.tir.etat()')
    def m(self, page=None): return (page or self.page).evaluate('window.tir.etat().minuteur')
    def sons(self, page=None): return (page or self.page).evaluate('window.tir.etat().sons')
    def vu(self, page=None): return (page or self.page).evaluate('window.__vu')
    def audio(self, page=None): return (page or self.page).evaluate('window.__audio')
    def bd(self, page=None): return (page or self.page).evaluate(VIDER)
    def reglage(self, cle, page=None):
        r = [x for x in self.bd(page)['magasins']['reglages'] if x['cle'] == cle]
        return r[0]['valeur'] if r else None

    def avancer(self, ms, page=None):
        (page or self.page).clock.run_for(ms)

    def aller(self, route, attendre=None, page=None):
        p = page or self.page
        p.evaluate(f"location.hash = '{route}'")
        p.wait_for_function(f"window.tir.etat().route === '{route}'")
        if attendre: p.wait_for_selector(attendre)
        p.wait_for_timeout(60)

    def texte(self, sel, page=None):
        p = page or self.page
        el = p.query_selector(sel)
        return re.sub(r'\s+', ' ', el.inner_text()).strip() if el else None

    # --- Minuteur ---
    def demarrer_epreuve(self, ident, page=None):
        p = page or self.page
        p.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')")
        p.tap(f'[data-epreuve="{ident}"]'); p.wait_for_selector('.feuille [data-action="demarrer"]')
        p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours')
        p.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot")
        p.wait_for_timeout(420)   # garde de 350 ms après l'apparition des boutons

    def feuille_ouverte(self, page=None):
        return (page or self.page).query_selector('.voile:not(.parti)') is not None

    def sans_voile(self, page=None):
        (page or self.page).wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')")

    def ecoute(self, page=None):
        """Attend que l'écran obéisse de nouveau (plus de voile sourd)."""
        (page or self.page).wait_for_function("!document.querySelector('.sourd')")

    def sourd(self, page=None):
        return (page or self.page).evaluate("!!document.querySelector('.sourd')")

    def geste(self, sel, page=None, attendre=420):
        """Un toucher de tireur : après avoir laissé passer la garde (temps réel), sur le bouton visible."""
        p = page or self.page
        p.wait_for_timeout(attendre); p.tap(sel)

    def gongs(self, indices, page=None):
        p = page or self.page
        for i in indices:
            p.tap(f'[data-gong="{i}"]')

    def valider(self, page=None):
        p = page or self.page
        p.wait_for_timeout(420); p.tap('#btn-gongs-valider'); p.wait_for_selector('#btn-min-suite')

    def suite(self, page=None):
        p = page or self.page
        p.wait_for_timeout(420); p.tap('#btn-min-suite')

    def jusqua(self, cond, maxi=400, tombes=None, page=None):
        """Avance jusqu'à ce que cond(état du minuteur) soit vrai : passe les attentes passables, laisse couler les autres,
        note les gongs (aucun tombé, sauf indication) et touche « Série suivante » sur un stop. Chaque toucher attend la garde."""
        p = page or self.page
        for _ in range(maxi):
            if p.query_selector('#minuteur-cours') is None: return None
            m = self.m(p)
            if m is None: return None
            if cond(m): return m
            if m['attente'] is None:
                if p.query_selector('#btn-min-passer'): p.wait_for_timeout(400); p.tap('#btn-min-passer')
                else: self.avancer(int(m['reste_ms']) + 60, p)
            else:
                if m['attente'] == 'gongs' and not m['valide']:
                    for i in (tombes or []): p.tap(f'[data-gong="{i}"]')
                    self.valider(p)
                self.suite(p)
            p.wait_for_timeout(30)
        raise RuntimeError('jusqua : trop de tours')

    def finir(self, tombes=None, page=None):
        p = page or self.page
        self.jusqua(lambda m: False, tombes=tombes, page=p); p.wait_for_selector('#btn-match-garder')

    # --- Matériel (repris des outils du contre-essai précédent) ---
    def materiel(self):
        p = self.page
        if p.evaluate('location.hash') != '#/materiel':
            self.aller('#/materiel')
        p.wait_for_selector('#btn-arme-ajouter'); p.wait_for_timeout(60)

    def arme(self, nom, clic='0.25|moa', distance='25', calibre='5.6', lot=None):
        p = self.page
        self.materiel(); p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom')
        p.fill('#fiche-arme-nom', nom); p.select_option('#fiche-arme-clic', clic); p.fill('#fiche-arme-distance', distance); p.select_option('#fiche-arme-calibre', calibre)
        if lot is not None: p.select_option('#fiche-arme-lot', lot)
        p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(420)
        return p.query_selector('.voile:not(.parti)') is None

    def lot(self, nom, calibre='5.6', stock='100', seuil=''):
        p = self.page
        self.materiel(); p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom')
        p.fill('#lot-nom', nom); p.select_option('#lot-calibre', calibre); p.fill('#lot-stock', stock); p.fill('#lot-seuil', seuil)
        p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(420)
        return p.query_selector('.voile:not(.parti)') is None

    def deborde(self, page=None):
        return (page or self.page).evaluate('document.documentElement.scrollWidth > window.innerWidth + 1')

    def cap(self, nom, pleine=False, page=None):
        (page or self.page).screenshot(path=DOSSIER + nom + '.png', full_page=pleine); return nom + '.png'

    def fermer(self):
        if self.nav and getattr(self, 'propre', True): self.nav.close()
        else: self.ctx.close()


def luminance(rgb):
    def c(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b)


def contraste(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def rgb(texte):
    m = re.findall(r'[\d.]+', texte or '')
    return tuple(float(x) for x in m[:3]), (float(m[3]) if len(m) > 3 else 1.0)
