# Gestes communs aux contre-essais.
import json, math, re
from outils import *

R = []
def note(code, ok, detail=""):
    R.append({"code": code, "ok": (None if ok is None else bool(ok)), "detail": detail})
    print(("INFO " if ok is None else "OK   " if ok else "ECHEC"), code, "|", detail)

async def attendre_compte(n, page=None, maxi=12000):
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

async def tirer(n, combien, page=None, attente=3000):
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
    return rates

async def choisir(n, cible="c50", page=None):
    page = page or n.page
    await n.ouvrir(page=page)
    if (await n.etat(page))["route"] != "#/cible":
        await n.ouvrir("#/cible", page=page)
    await page.click(f'[data-cible="{cible}"]'); await page.wait_for_timeout(400)

async def essai(n, page=None):
    page = page or n.page
    await page.click('#btn-essai')
    return await attendre_compte(n, page)

async def series(n, page=None):
    """Lit les séries directement dans IndexedDB (lecture seule)."""
    page = page or n.page
    return await page.evaluate("""() => new Promise((ok, ko) => {
      const o = indexedDB.open('tir');
      o.onerror = () => ko(o.error);
      o.onsuccess = () => { const db = o.result; const noms = [...db.objectStoreNames]; const out = {};
        if (!noms.length) { db.close(); ok(out); return; }
        const tx = db.transaction(noms, 'readonly'); let reste = noms.length;
        noms.forEach(nm => { const r = tx.objectStore(nm).getAll(); r.onsuccess = () => { out[nm] = r.result; if (--reste === 0) { db.close(); ok(out); } }; });
      };
    })""")

async def lire_resultat(page):
    return await page.evaluate("""() => {
      const t = (s) => { const el = document.querySelector(s); return el ? el.innerText.replace(/\\s+/g, ' ').trim() : null; };
      return { titre: t('h1'), simule: t('#bandeau-simule'), groupement: t('#val-groupement'), impacts: t('#val-impacts'), score: t('#val-score'),
               mouches: t('#val-mouches'), ecart: t('#val-ecart'), reglage: t('#reglage'),
               trace: [...document.querySelectorAll('#trace svg circle[cx]')].map(c => [parseFloat(c.getAttribute('cx')), parseFloat(c.getAttribute('cy')), parseFloat(c.getAttribute('r'))]),
               viewBox: document.querySelector('#trace svg') ? document.querySelector('#trace svg').getAttribute('viewBox') : null };
    }""")

def points(dist, zones, calibre=0.0):
    bord = max(0.0, dist - calibre / 2)
    p = 0
    for v, d in zones:
        if bord <= d / 2 and v > p: p = v
    return p

def court(t, n=220):
    return t.replace("\n", " | ")[:n]

def sauver(nom):
    json.dump(R, open(DOSSIER + nom, "w"), ensure_ascii=False, indent=1)
    print(f"\n{sum(1 for x in R if x['ok'])} réussis, {sum(1 for x in R if x['ok'] is False)} échecs, {sum(1 for x in R if x['ok'] is None)} constats / {len(R)}")
