# Outils communs du contre-essai (testeur indépendant). N'utilise pas essais/navigateur/test_appli.py.
import asyncio, json, math, re, sys
from playwright.async_api import async_playwright

BASE = "http://localhost:8090/app/"
DOSSIER = "/home/claude/clone-tir/essais/contre-essai-1.0.0-j1/"

class Nav:
    def __init__(self, largeur=390, hauteur=844, args=None, graine=7, mobile=True, **ctxkw):
        self.largeur, self.hauteur, self.args, self.graine, self.mobile, self.ctxkw = largeur, hauteur, args or [], graine, mobile, ctxkw
        self.logs, self.reqs = [], []
    async def __aenter__(self):
        self.pw = await async_playwright().start()
        self.b = await self.pw.chromium.launch(headless=True, args=self.args)
        kw = dict(viewport={"width": self.largeur, "height": self.hauteur}, locale="fr-FR")
        if self.mobile:
            kw.update(has_touch=True, is_mobile=True, device_scale_factor=2)
        kw.update(self.ctxkw)
        self.ctx = await self.b.new_context(**kw)
        self.page = await self.nouvelle_page()
        return self
    async def nouvelle_page(self):
        page = await self.ctx.new_page()
        page.on("console", lambda m: self.logs.append(("console", m.type, m.text)))
        page.on("pageerror", lambda e: self.logs.append(("pageerror", str(e))))
        page.on("request", lambda r: self.reqs.append(r.url))
        return page
    async def __aexit__(self, *a):
        await self.b.close()
        await self.pw.stop()
    def url(self, hash="", graine=True):
        q = f"?graine={self.graine}" if graine and self.graine is not None else ""
        return BASE + q + hash
    async def ouvrir(self, hash="", graine=True, page=None):
        page = page or self.page
        await page.goto(self.url(hash, graine))
        await page.wait_for_timeout(600)
    async def etat(self, page=None):
        return await (page or self.page).evaluate("window.tir ? window.tir.etat() : null")
    async def texte(self, page=None):
        return await (page or self.page).evaluate("document.body.innerText")
    async def html(self, page=None):
        return await (page or self.page).evaluate("document.body.innerHTML")
    async def boutons(self, page=None):
        return await (page or self.page).evaluate("""() => [...document.querySelectorAll('button, a, input, select, [role=button]')].filter(e => e.offsetParent !== null || e.getClientRects().length).map(e => ({tag: e.tagName, t: (e.innerText||e.value||'').trim().slice(0,60), id: e.id, cls: e.className, aria: e.getAttribute('aria-label'), dis: e.disabled, data: Object.assign({}, e.dataset), r: (r => [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)])(e.getBoundingClientRect())}))""")
    async def cap(self, nom, page=None, full=False):
        await (page or self.page).screenshot(path=DOSSIER + nom + ".png", full_page=full)
    async def clic(self, texte, page=None, exact=False, timeout=4000):
        page = page or self.page
        loc = page.get_by_role("button", name=texte, exact=exact)
        if await loc.count() == 0:
            loc = page.get_by_text(texte, exact=exact)
        await loc.first.click(timeout=timeout)
    async def deborde(self, page=None):
        return await (page or self.page).evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, sh: document.documentElement.scrollHeight, ch: document.documentElement.clientHeight})")

def groupement(pts):
    m = 0
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            m = max(m, math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]))
    return m

def centre(pts):
    n = len(pts)
    return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
