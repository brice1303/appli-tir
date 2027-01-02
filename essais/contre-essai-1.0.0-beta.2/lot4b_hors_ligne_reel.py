# Lot 4, complément : « hors ligne » réel à l'adresse réelle, et annulation d'un impact.
# Pourquoi : vu au lot 3, set_offline() de Playwright ne coupe pas les requêtes du service worker.
# Ici le navigateur est relancé sur le même profil avec un relais (proxy) qui n'existe pas : plus aucune requête ne peut sortir,
# ni de la page ni du service worker. Une sonde le vérifie.
import hashlib, os, shutil, socket, tempfile, traceback
from outils import *

L = "lot 4"
RELAIS_MORT = "http://127.0.0.1:8099"   # rien n'écoute sur ce port (vérifié avant) : aucune connexion ne peut aboutir
APP = "/home/claude/clone-tir/app/"      # identique, fichier par fichier, à l'appli en ligne (lot 0)

class S:
    async def etat(self, page): return await page.evaluate("window.tir ? window.tir.etat() : null")

async def main():
    libre = True
    try: socket.create_connection(("127.0.0.1", 8099), timeout=0.3).close(); libre = False
    except OSError: pass
    if not libre:
        note(L, "10 bis. Hors ligne réel", None, "le port 8099 est occupé : relais mort impossible"); return
    attendu = {}
    for d, _, fs in os.walk(APP):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), APP)
            if rel != "sw.js": attendu[rel] = hashlib.sha256(open(os.path.join(d, f), "rb").read()).hexdigest()
    attendu["./"] = attendu["index.html"]
    profil = tempfile.mkdtemp(prefix="testeur-horsligne-")
    s = S(); logs = []
    kw = dict(headless=True, viewport={"width": 390, "height": 844}, locale="fr-FR", has_touch=True, is_mobile=True, device_scale_factor=2)
    try:
        async with async_playwright() as pw:
            # première visite, avec réseau
            ctx = await pw.chromium.launch_persistent_context(profil, **kw)
            p = await ctx.new_page(); p.set_default_timeout(10000)
            p.on("console", lambda m: logs.append(("en ligne", m.type, m.text[:160])) if m.type in ("error", "warning") else None)
            p.on("pageerror", lambda e: logs.append(("en ligne", "pageerror", str(e)[:160])))
            await p.goto(EN_LIGNE + "?graine=7"); await p.wait_for_function("window.tir && document.querySelector('#appli').children.length > 0"); await p.wait_for_timeout(600)
            await p.click('[data-cible="c50"]'); await p.wait_for_timeout(500)
            t = await essai(s, p)
            await tirer(s, 3, p)
            n3 = len((await s.etat(p))["tir"]["impacts"])
            visible = await p.evaluate("!document.querySelector('#btn-defaire').hidden")
            await p.click('#btn-defaire'); await p.wait_for_timeout(400)
            e = await s.etat(p); n2 = len(e["tir"]["impacts"]); cpt2 = await p.evaluate("document.querySelector('#nombre').innerText")
            await p.wait_for_timeout(700)
            await tirer(s, 1, p)
            e = await s.etat(p); n3b = len(e["tir"]["impacts"]); nums = [i["n"] for i in e["tir"]["impacts"]]
            await p.wait_for_timeout(1500)
            n_fin = len((await s.etat(p))["tir"]["impacts"])
            note(L, "4 bis. Annuler le dernier impact : 3 impacts, puis 2 ; le tir suivant est compté ; aucun impact en trop ensuite", n3 == 3 and visible and n2 == 2 and cpt2 == "2" and n3b == 3 and n_fin == 3 and nums == [1, 2, 3],
                 f"après 3 tirs : {n3} ; après « Annuler » : {n2} (compteur « {cpt2} ») ; après un tir de plus : {n3b}, numéros {nums} ; 1,5 s plus tard : {n_fin}")
            await p.click('#btn-terminer'); await p.wait_for_function("location.hash.startsWith('#/serie/')"); await p.wait_for_timeout(600)
            r_avant = await lire_resultat(p)
            await p.evaluate("navigator.serviceWorker.ready.then(() => 1)"); await p.wait_for_timeout(2500)
            nb_cache = await p.evaluate("caches.open('mouche-1.0.0-beta.2').then(c => c.keys()).then(k => k.length)")
            await ctx.close()

            # navigateur relancé, sans aucun réseau possible
            ctx = await pw.chromium.launch_persistent_context(profil, proxy={"server": RELAIS_MORT}, **kw)
            p = await ctx.new_page(); p.set_default_timeout(10000)
            p.on("console", lambda m: logs.append(("hors ligne", m.type, m.text[:160])) if m.type in ("error", "warning") else None)
            p.on("pageerror", lambda e: logs.append(("hors ligne", "pageerror", str(e)[:160])))
            await p.goto(EN_LIGNE); await p.wait_for_function("window.tir && document.querySelector('#appli').children.length > 0"); await p.wait_for_timeout(800)
            sonde = await p.evaluate("fetch('sonde-' + Date.now() + '.txt').then(r => r.status + ' ' + r.headers.get('content-type'), e => 'échec : ' + e.message)")
            sonde_txt = await p.evaluate("fetch('sonde-' + Date.now() + '.txt').then(r => r.text(), e => 'échec : ' + e.message)")
            titre = await p.title(); version = await p.evaluate("import('./js/app.js').then(m => m.VERSION)"); route = (await s.etat(p))["route"]
            servis = await p.evaluate("""async (noms) => { const hex = async (buf) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', buf))].map(b => b.toString(16).padStart(2, '0')).join(''); const out = {}; for (const n of noms) { try { const r = await fetch(n); out[n] = r.ok ? await hex(await r.arrayBuffer()) : 'statut ' + r.status; } catch (e) { out[n] = 'échec'; } } return out; }""", sorted(attendu))
            faux = [k for k in attendu if servis.get(k) != attendu[k]]
            await p.evaluate("location.hash = '#/progression'"); await p.wait_for_timeout(600)
            lignes = await p.evaluate("[...document.querySelectorAll('#liste-series [data-serie]')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())")
            await p.evaluate("location.hash = '#/tir'"); await p.wait_for_timeout(500)
            await serie(s, 2, p)
            r = await lire_resultat(p)
            await p.reload(); await p.wait_for_function("window.tir && document.querySelector('#appli').children.length > 0"); await p.wait_for_timeout(800)
            r2 = await lire_resultat(p)
            await p.screenshot(path=DOSSIER + "lot4_07_hors_ligne_reel.png", full_page=True)
            hl = [l for l in logs if l[0] == "hors ligne" and "sonde-" not in l[2]]
            ok = sonde.startswith("503") and version == "1.0.0-beta.2" and "Mouche" in titre and not faux and len(lignes) == 1 and r["impacts"] == "2" and r2 == r
            note(L, "10 bis. Hors ligne RÉEL à l'adresse réelle (navigateur relancé, aucun réseau possible) : l'appli s'ouvre, les 23 fichiers viennent du téléphone, la série d'avant est là, une nouvelle série va au résultat et survit au rechargement", ok,
                 f"sonde d'un fichier hors cache : {sonde} (« {sonde_txt[:70]} ») ; titre « {titre} », version {version}, écran {route} ; fichiers servis identiques à la bêta 2 : {len(attendu) - len(faux)} sur {len(attendu)}{' ; faux : ' + str(faux) if faux else ''} ; cache avant coupure : {nb_cache} entrées ; Progression : {lignes} ; nouvelle série : {r['impacts']} impacts, groupement {r['groupement']} ; identique après rechargement : {r2 == r} ; console hors ligne (hors sonde) : {hl or 'aucune erreur'}",
                 "lot4_07_hors_ligne_reel.png")
            note(L, "Console du complément (première visite en ligne)", not [l for l in logs if l[0] == "en ligne"], str([l for l in logs if l[0] == "en ligne"] or "aucune erreur ni avertissement"))
            await ctx.close()
    finally:
        shutil.rmtree(profil, ignore_errors=True)

try:
    asyncio.run(main())
except Exception as ex:
    traceback.print_exc()
    note(L, "Complément du lot 4 interrompu par une panne de mon script", None, (str(ex).splitlines() or ['?'])[0][:300])
sauver("lot4b_resultats.json")
