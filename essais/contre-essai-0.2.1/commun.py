# Outils communs du contre-essai 0.2.1 (testeur indépendant). Adresse publiée, jamais de copie locale.
import json, math, os, time, sys
from playwright.sync_api import sync_playwright

BASE = 'https://brice1303.github.io/appli-tir/'
DOS = '/tmp/contre-essai3/'
PROXY = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')

ETAT_JS = """(() => { const e = window.appliTir.etat; const s = e.source;
 return {phase: e.phase, impacts: e.impacts.map(m => ({id: m.id, x: m.x, y: m.y, t: m.t, manuel: m.manuel})), zone: e.zone, mmParPixel: e.mmParPixel,
  centreCible: e.centreCible, mode: e.mode, onglet: e.onglet, selection: e.selection, curseur: e.curseur,
  pointsEchelle: e.pointsEchelle, reglages: e.reglages, enregistree: e.enregistree,
  type: s ? s.type : null, largeur: s ? s.largeur : null, hauteur: s ? s.hauteur : null,
  verite: s && s.simu ? s.simu.verite : null }; })()"""

FOCUS_JS = """(() => { const a = document.activeElement; if (!a) return null;
  return {balise: a.tagName, id: a.id || null, texte: (a.textContent || '').trim().slice(0, 60), aria: a.getAttribute('aria-label'), presse: a.getAttribute('aria-pressed'),
          parent: a.parentElement && a.parentElement.parentElement ? a.parentElement.parentElement.id : null}; })()"""


class Session:
    def __init__(self, largeur=390, hauteur=844, locale='fr-FR', permissions=None, args=None, init=None):
        self.pw = sync_playwright().start()
        opts = {}
        if PROXY:
            opts['proxy'] = {'server': PROXY}
        if args:
            opts['args'] = list(args)
        self.browser = self.pw.chromium.launch(**opts)
        self.ctx = self.browser.new_context(viewport={'width': largeur, 'height': hauteur}, is_mobile=True, has_touch=True,
                                            locale=locale, device_scale_factor=2, permissions=list(permissions or []))
        self.journal = []
        if init:
            self.ctx.add_init_script(init)
        self.ctx.set_default_timeout(12000)
        self.page = self.nouvelle_page()

    def nouvelle_page(self):
        p = self.ctx.new_page()
        p.on('console', lambda m: self.journal.append({'type': 'console.' + m.type, 'texte': m.text}) if m.type in ('error', 'warning') else None)
        p.on('pageerror', lambda e: self.journal.append({'type': 'exception', 'texte': str(e)}))
        p.on('requestfailed', lambda r: self.journal.append({'type': 'requete-ratee', 'texte': r.url + ' ' + str(r.failure)}))
        return p

    def fermer(self):
        try:
            self.ctx.close()
        except Exception:
            pass
        self.browser.close()
        self.pw.stop()


def etat(page):
    return page.evaluate(ETAT_JS)


def focus(page):
    return page.evaluate(FOCUS_JS)


def ouvrir(page, requete=''):
    page.goto(BASE + (('index.html?' + requete) if requete else ''))
    page.wait_for_function('window.appliTir && window.appliTir.etat')
    return page.evaluate('window.appliTir.version')


def boite(page, sel):
    return page.evaluate("""(sel) => { const c = document.querySelector(sel); if (!c) return null; const r = c.getBoundingClientRect();
      const st = getComputedStyle(c);
      return {l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height, cache: c.hidden || st.display === 'none' || st.visibility === 'hidden', texte: (c.textContent||'').trim().slice(0,80)}; }""", sel)


def boite_calque(page):
    return page.evaluate("(() => { const c = document.getElementById('calque'); const r = c.getBoundingClientRect(); return {l: r.left, t: r.top, w: r.width, h: r.height, cw: c.width, ch: c.height}; })()")


def vers_ecran(page, sx, sy):
    b = boite_calque(page)
    return b['l'] + sx / b['cw'] * b['w'], b['t'] + sy / b['ch'] * b['h']


def toucher_source(page, sx, sy):
    x, y = vers_ecran(page, sx, sy)
    page.touchscreen.tap(x, y)


def toucher(page, sel):
    page.locator(sel).tap()


def texte(page, sel):
    return page.evaluate("(sel) => { const e = document.querySelector(sel); return e ? (e.textContent || '').trim() : null; }", sel)


def message(page):
    return page.evaluate("(() => { const m = document.getElementById('message'); return m.hidden ? null : m.textContent; })()")


def attendre_impacts(page, n, delai=30000):
    page.wait_for_function(f'window.appliTir.etat.impacts.length >= {n}', timeout=delai)


def attendre_phase(page, phase, delai=15000):
    page.wait_for_function(f"window.appliTir.etat.phase === '{phase}'", timeout=delai)


def stock(page, cle):
    return page.evaluate("(k) => { const v = localStorage.getItem(k); try { return JSON.parse(v); } catch { return v; } }", cle)


def sortie(nom, donnees, journal):
    donnees = dict(donnees)
    donnees['journal_console'] = journal
    with open(DOS + nom + '.json', 'w') as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(donnees, ensure_ascii=False, indent=1, default=str))
