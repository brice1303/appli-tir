# Outils du contre-essai 1.0.0-beta.2 (testeur indépendant). N'utilise aucun script de l'équipe.
import asyncio, json, math, re, sys, time
from playwright.async_api import async_playwright

EN_LIGNE = "https://brice1303.github.io/appli-tir/"
DOSSIER = "/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.2/"

R = []
def note(lot, code, ok, detail="", preuve=""):
    """ok : True = réussi, False = échec, None = non fait, 'info' = constat."""
    R.append({"lot": lot, "code": code, "resultat": {True: "réussi", False: "échec", None: "non fait"}.get(ok, "constat"), "detail": detail, "preuve": preuve})
    print({True: "OK    ", False: "ECHEC ", None: "NONFAIT"}.get(ok, "INFO  "), code, "|", str(detail)[:600], flush=True)

def sauver(nom):
    json.dump(R, open(DOSSIER + nom, "w"), ensure_ascii=False, indent=1)
    c = lambda r: sum(1 for x in R if x["resultat"] == r)
    print(f"\n{c('réussi')} réussis, {c('échec')} échecs, {c('non fait')} non faits, {c('constat')} constats / {len(R)}")

class Nav:
    def __init__(self, largeur=390, hauteur=844, base=EN_LIGNE, graine=7, mobile=True, scripts=None, **ctxkw):
        self.largeur, self.hauteur, self.base, self.graine, self.mobile, self.scripts, self.ctxkw = largeur, hauteur, base, graine, mobile, scripts or [], ctxkw
        self.logs, self.reqs, self.rates = [], [], []
    async def __aenter__(self):
        self.pw = await async_playwright().start()
        self.b = await self.pw.chromium.launch(headless=True)
        kw = dict(viewport={"width": self.largeur, "height": self.hauteur}, locale="fr-FR")
        if self.mobile:
            kw.update(has_touch=True, is_mobile=True, device_scale_factor=2)
        kw.update(self.ctxkw)
        self.ctx = await self.b.new_context(**kw)
        for s in self.scripts:
            await self.ctx.add_init_script(s)
        self.page = await self.nouvelle_page()
        return self
    async def nouvelle_page(self):
        page = await self.ctx.new_page()
        page.set_default_timeout(10000)
        page.on("console", lambda m: self.logs.append(("console", m.type, m.text)))
        page.on("pageerror", lambda e: self.logs.append(("pageerror", "error", str(e))))
        page.on("request", lambda r: self.reqs.append(r.url))
        page.on("requestfailed", lambda r: self.rates.append((r.url, r.failure)))
        page.on("response", lambda r: self.rates.append((r.url, r.status)) if r.status >= 400 else None)
        return page
    async def __aexit__(self, *a):
        await self.b.close()
        await self.pw.stop()
    def url(self, hash="", graine=True):
        q = f"?graine={self.graine}" if graine and self.graine is not None else ""
        return self.base + q + hash
    async def ouvrir(self, hash="", graine=True, page=None, attente=700):
        page = page or self.page
        await page.goto(self.url(hash, graine))
        await page.wait_for_function("window.tir && document.querySelector('#appli') && document.querySelector('#appli').children.length > 0")
        await page.wait_for_timeout(attente)
    async def etat(self, page=None):
        return await (page or self.page).evaluate("window.tir ? window.tir.etat() : null")
    async def texte(self, page=None):
        return await (page or self.page).evaluate("document.body.innerText")
    async def cap(self, nom, page=None, full=False):
        await (page or self.page).screenshot(path=DOSSIER + nom + ".png", full_page=full)
        return nom + ".png"
    def erreurs(self):
        """Erreurs et avertissements de console, erreurs de page."""
        return [l for l in self.logs if l[1] in ("error", "warning")]
    def hors_appli(self):
        return sorted({u for u in self.reqs if not u.startswith(self.base) and not u.startswith("data:") and not u.startswith("blob:")})

async def attendre_compte(n, page=None, maxi=15000):
    page = page or n.page
    t = 0
    while t < maxi:
        e = await n.etat(page)
        if e and e.get("tir") and e["tir"].get("etat") == "compte": return t
        await page.wait_for_timeout(100); t += 100
    return None

async def nb(n, page=None):
    e = await n.etat(page)
    return len(e["tir"]["impacts"]) if e and e.get("tir") else None

async def tirer(n, combien, page=None, attente=4000):
    """Un tir, puis au moins 1 s avant le suivant (le bouton accepte un coup toutes les 0,7 s)."""
    page = page or n.page
    rates = 0
    for i in range(combien):
        avant = await nb(n, page)
        await page.click('#btn-coup')
        t = 0
        while t < attente:
            await page.wait_for_timeout(100); t += 100
            if (await nb(n, page)) > avant: break
        else:
            rates += 1
        if t < 1100: await page.wait_for_timeout(1100 - t)
    return rates

async def choisir(n, cible="c50", page=None):
    page = page or n.page
    await n.ouvrir(page=page)
    if (await n.etat(page))["route"] != "#/cible":
        await n.ouvrir("#/cible", page=page)
    await page.click(f'[data-cible="{cible}"]'); await page.wait_for_timeout(500)

async def essai(n, page=None):
    page = page or n.page
    await page.click('#btn-essai')
    return await attendre_compte(n, page)

async def serie(n, tirs, page=None):
    """Depuis l'accueil : essai sans caméra, n tirs, terminer. Rend l'identifiant de la série (adresse)."""
    page = page or n.page
    if (await n.etat(page))["route"] != "#/tir":
        await page.evaluate("location.hash = '#/tir'"); await page.wait_for_timeout(500)
    t = await essai(n, page)
    if t is None: raise RuntimeError("cible non trouvée en essai sans caméra")
    r = await tirer(n, tirs, page)
    await page.click('#btn-terminer')
    await page.wait_for_function("location.hash.startsWith('#/serie/')")
    await page.wait_for_timeout(500)
    return (await page.evaluate("location.hash")), r

async def regler_arme(page, clic=None, distance=None, calibre=None, entree=False):
    """Ouvre la feuille de l'arme depuis le résultat, remplit, enregistre."""
    await page.click('#btn-arme'); await page.wait_for_selector('.feuille #arme-distance')
    if clic is not None: await page.select_option('#arme-clic', clic)
    if distance is not None: await page.fill('#arme-distance', str(distance))
    if calibre is not None: await page.select_option('#arme-calibre', str(calibre))
    if entree:
        await page.focus('#arme-distance'); await page.keyboard.press('Enter')
    else:
        await page.click('.feuille button[type=submit]')
    await page.wait_for_timeout(600)

async def lire_resultat(page):
    return await page.evaluate("""() => {
      const t = (s) => { const el = document.querySelector(s); return el ? el.innerText.replace(/\\s+/g, ' ').trim() : null; };
      return { titre: t('h1'), simule: t('#bandeau-simule'), groupement: t('#val-groupement'), impacts: t('#val-impacts'), score: t('#val-score'),
               mouches: t('#val-mouches'), ecart: t('#val-ecart'), reglage: t('#reglage'), calcule: t('#arme-serie') };
    }""")

MESURE_DEBORD = """() => {
  const vw = document.documentElement.clientWidth, vh = window.innerHeight;
  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const nom = (el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.className && typeof el.className === 'string' ? '.' + el.className.split(' ').join('.') : '') + ' « ' + (el.innerText || '').replace(/\\s+/g, ' ').slice(0, 32) + ' »';
  const tous = [...document.querySelectorAll('#appli *, .voile *')].filter(vis).filter(el => !el.closest('svg') && el.id !== 'video');
  // 1. éléments qui sortent de l'écran en largeur
  const dehors = tous.filter(el => { const r = el.getBoundingClientRect(); return r.right > vw + 1 || r.left < -1; }).slice(0, 6).map(el => nom(el) + ' [' + Math.round(el.getBoundingClientRect().left) + '→' + Math.round(el.getBoundingClientRect().right) + ' px pour ' + vw + ']');
  // 2. texte coupé : contenu plus large que la boîte, sans défilement prévu
  const coupes = tous.filter(el => el.children.length === 0 || ['BUTTON', 'A', 'P', 'H1', 'H2', 'LABEL', 'SPAN'].includes(el.tagName)).filter(el => el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0 && getComputedStyle(el).display !== 'inline').slice(0, 6).map(el => nom(el) + ' [contenu ' + el.scrollWidth + ' px, boîte ' + el.clientWidth + ' px]');
  // 3. texte d'un enfant qui dépasse de son parent direct (libellés d'onglet, de bouton)
  const depasse = [...document.querySelectorAll('#appli nav.onglets a, #appli button, .voile button')].filter(vis).map(el => { const r = el.getBoundingClientRect(); let pire = 0; el.querySelectorAll('span, small').forEach(c => { if (!vis(c)) return; const cr = c.getBoundingClientRect(); pire = Math.max(pire, cr.right - r.right, r.left - cr.left); }); return pire > 1 ? nom(el) + ' [dépasse de ' + Math.round(pire) + ' px]' : null; }).filter(Boolean).slice(0, 6);
  return { vw, vh, page: document.documentElement.scrollWidth, deborde: document.documentElement.scrollWidth > vw + 1, dehors, coupes, depasse };
}"""

async def debord(page):
    return await page.evaluate(MESURE_DEBORD)

def propre(d):
    return not d["deborde"] and not d["dehors"] and not d["coupes"] and not d["depasse"]
