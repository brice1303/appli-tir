# Contre-essai 6 : fonctionnement sans réseau (service worker), ressources, manifeste, textes de cas particuliers.
import asyncio, json, math, os, re, sys
from commun import *
from PIL import Image

APP = "/home/claude/clone-tir/app"

async def f1_hors_ligne():
    async with Nav(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"], permissions=["camera"]) as n:
        p = n.page
        await choisir(n)
        sw = await p.evaluate("""async () => { if (!('serviceWorker' in navigator)) return null; const r = await Promise.race([navigator.serviceWorker.ready, new Promise(ok => setTimeout(() => ok(null), 8000))]); return r ? { scope: r.scope, actif: !!r.active, etat: r.active && r.active.state, controle: !!navigator.serviceWorker.controller } : 'pas prêt après 8 s'; }""")
        note("F1a service worker installé et actif après la première visite", isinstance(sw, dict) and sw["actif"], str(sw))
        await p.wait_for_timeout(800)
        cache = await p.evaluate("""async () => { const out = {}; for (const k of await caches.keys()) { const c = await caches.open(k); out[k] = (await c.keys()).map(r => r.url.replace(location.origin + '/app/', '')); } return out; }""")
        fichiers = sorted(os.path.relpath(os.path.join(d, f), APP) for d, _, fs in os.walk(APP) for f in fs)
        noms = list(cache.keys()); gardes = set(cache[noms[0]]) if noms else set()
        manquants = [f for f in fichiers if f not in gardes and f != "sw.js"]
        note("F1b tous les fichiers de l'appli sont gardés pour le hors-ligne", bool(noms) and not manquants, f"cache {noms} : {len(gardes)} entrées ; fichiers de app/ : {len(fichiers)} ; absents du cache : {manquants}")
        # une série avant de couper le réseau
        await essai(n); await tirer(n, 3); await p.click('#btn-terminer'); await p.wait_for_timeout(900)
        await n.ctx.set_offline(True)
        echecs = []
        p.on("requestfailed", lambda r: echecs.append(r.url))
        n.logs.clear()
        await p.reload(); await p.wait_for_timeout(1200)
        t = await n.texte()
        note("F1c réseau coupé, rechargement sur le résultat : l'écran s'affiche", "Résultat" in t and "Groupement" in t, court(t, 120))
        # nouvelle page (comme une relance de l'appli), avec et sans paramètre d'adresse
        q = await n.nouvelle_page()
        q.on("requestfailed", lambda r: echecs.append(r.url))
        await q.goto(BASE); await q.wait_for_timeout(1200)
        t = await n.texte(q); e = await n.etat(q)
        note("F1d réseau coupé, appli relancée dans une nouvelle page : accueil avec la cible et la dernière série", e is not None and e["route"] == "#/tir" and e["cible"] == "c50" and "Dernière série" in t, court(t, 200))
        await n.cap("e6_f1_hors_ligne_accueil", page=q)
        await q.click('#btn-essai'); d = await attendre_compte(n, q)
        await tirer(n, 4, page=q)
        await q.click('#btn-defaire'); await q.wait_for_timeout(300)
        await q.click('#btn-terminer'); await q.wait_for_timeout(900)
        r = await lire_resultat(q)
        note("F1e réseau coupé : parcours complet (cible trouvée, 4 tirs, annuler, terminer, résultat)", d is not None and r["impacts"] == "3" and r["groupement"] is not None, json.dumps({k: r[k] for k in ("impacts", "groupement", "score", "ecart")}, ensure_ascii=False))
        await q.click('#btn-arme'); await q.wait_for_timeout(300); await q.click('.feuille [data-action="garder"]'); await q.wait_for_timeout(400)
        await q.click('nav a[href="#/progression"]'); await q.wait_for_timeout(500)
        nbs = await q.evaluate("document.querySelectorAll('[data-serie]').length")
        note("F1f réseau coupé : les deux séries sont dans Progression, l'arme s'enregistre", nbs == 2 and (await n.etat(q))["arme"] is not None, f"{nbs} séries")
        await n.cap("e6_f1_hors_ligne_progression", page=q)
        for h in ["#/materiel", "#/minuteur", "#/cible"]:
            await q.goto(BASE + h); await q.wait_for_timeout(300)
        await q.goto(BASE + "?graine=3#/tir"); await q.wait_for_timeout(800)
        note("F1g réseau coupé : adresse avec paramètre (?graine=3) servie depuis le cache", (await n.etat(q)) is not None, court(await n.texte(q), 80))
        await q.click('#btn-direct'); await q.wait_for_timeout(2500)
        e = await n.etat(q)
        note("F1h réseau coupé : « Tirer en direct » ouvre la caméra (mire d'essai)", e["tir"] is not None and e["tir"]["mode"] == "direct" and e["tir"]["images"] > 5, f"images={e['tir'] and e['tir']['images']} consigne=« {await q.inner_text('#consigne')} »")
        await q.go_back(); await q.wait_for_timeout(400)
        erreurs = [l for l in n.logs if l[0] == "pageerror" or (l[0] == "console" and l[1] == "error")]
        note("F1i réseau coupé : aucune requête en échec visible, aucune erreur de console", not erreurs, f"requêtes en échec (mises à jour en arrière-plan du service worker comprises) : {len(echecs)} ; erreurs console : {str(erreurs)[:300]}")
        await n.ctx.set_offline(False)

async def f2_ressources():
    # balayage statique : adresses externes dans les fichiers livrés
    trouves = []
    for d, _, fs in os.walk(APP):
        for f in fs:
            if f.endswith((".js", ".css", ".html", ".json", ".webmanifest", ".svg")):
                txt = open(os.path.join(d, f), encoding="utf-8").read()
                for m in re.finditer(r"""(?:https?:)?//[a-zA-Z0-9.-]+\.[a-z]{2,}[^\s"')]*""", txt):
                    if "www.w3.org" in m.group(0): continue
                    trouves.append(f"{os.path.relpath(os.path.join(d, f), APP)} : {m.group(0)[:60]}")
                for m in re.finditer(r"@import|url\(\s*['\"]?(?!data:)[^)]+\)|fetch\(|XMLHttpRequest|sendBeacon|WebSocket|EventSource", txt):
                    trouves.append(f"{os.path.relpath(os.path.join(d, f), APP)} : {m.group(0)[:60]}")
    note("F2a aucun lien vers un autre site dans les fichiers livrés ; appels réseau du code", all("fetch(" in x or "url(" in x for x in trouves), f"relevé : {trouves}")
    man = json.load(open(APP + "/manifest.webmanifest", encoding="utf-8"))
    tailles = {}
    for ic in man["icons"]:
        chemin = os.path.join(APP, ic["src"])
        if chemin.endswith(".png"): tailles[ic["src"]] = (ic["sizes"], "%dx%d" % Image.open(chemin).size)
        else: tailles[ic["src"]] = (ic["sizes"], "présent" if os.path.exists(chemin) else "ABSENT")
    ok = man.get("display") == "standalone" and man.get("start_url") and man.get("lang") == "fr" and all(v[0] == v[1] or v[1] == "présent" for v in tailles.values())
    note("F2b manifeste : nom, affichage plein écran, icônes présentes aux bonnes tailles", ok, f"name={man.get('name')} display={man.get('display')} start_url={man.get('start_url')} orientation={man.get('orientation')} icônes={tailles} ; icône iPhone 180 : {'%dx%d' % Image.open(APP + '/icones/icone-180.png').size}")
    sw = open(APP + "/sw.js", encoding="utf-8").read()
    liste = re.findall(r"'([^']+)'", sw.split("const FICHIERS = [")[1].split("];")[0])
    absents = [f for f in liste if f != "./" and not os.path.exists(os.path.join(APP, f))]
    fichiers = sorted(os.path.relpath(os.path.join(d, f), APP) for d, _, fs in os.walk(APP) for f in fs)
    oublies = [f for f in fichiers if f not in liste and f != "sw.js"]
    note("F2c liste du service worker = fichiers réellement livrés", not absents and not oublies, f"{len(liste)} entrées ; listés mais absents : {absents} ; livrés mais non listés : {oublies} ; VERSION={re.search(r'VERSION = .([^;]+).;', sw).group(1)}")

async def f3_textes_cas():
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 1)
        await p.click('#btn-quitter'); await p.wait_for_timeout(300)
        ft = await p.inner_text('.feuille'); 
        note("F3a singulier dans la feuille « Quitter » avec 1 impact", "Tu as 1 impact compté." in ft, court(ft, 100))
        await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(900)
        t = await n.texte(); r = await lire_resultat(p)
        aria = await p.evaluate("document.querySelector('#trace svg').getAttribute('aria-label')")
        note("F3b résultat avec 1 impact : groupement non calculé, et l'appli dit pourquoi", "Il faut au moins 2 impacts." in t, court(t, 260))
        note("F3c résultat avec 1 impact : texte de remplacement du tracé au singulier", aria == "Tracé de l'impact sur la cible" or "1 impact " in aria, f"« {aria} »")
        await n.cap("e6_f3_un_impact")
        await p.click('#btn-arme'); await p.wait_for_timeout(300); await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(400)
        r = await lire_resultat(p)
        note("F3d réglage avec 1 impact : donné avec la mise en garde « peu sûr »", "Avec moins de 3 impacts, ce réglage est peu sûr." in r["reglage"], r["reglage"])
        await n.ouvrir("#/progression"); t = await n.texte()
        note("F3e Progression avec 1 série d'1 impact : singulier partout", "1 série gardée sur ce téléphone." in t and "1 impact ·" in t.replace("\n", " ") and "points" in t, court(t, 200))
        # série interrompue d'un seul impact
        await n.ouvrir("#/tir"); await essai(n); await tirer(n, 1); await p.reload(); await p.wait_for_timeout(800)
        t = await n.texte()
        note("F3f série interrompue avec 1 impact : singulier", "Série interrompue : 1 impact gardé." in t, court(t, 160))
        note("F3g série interrompue : la phrase dit « Garde-la », le bouton dit « Voir le résultat »", None, "les deux mots ne se répondent pas ; « Garder et voir le résultat » existe déjà dans la feuille « Quitter »")
    # mots techniques dans tous les textes visibles relevés + dans le code de l'interface
    src = open(APP + "/js/app.js", encoding="utf-8").read() + open(APP + "/js/camera.js", encoding="utf-8").read() + open(APP + "/js/base.js", encoding="utf-8").read() + open(APP + "/js/vision/bilan.js", encoding="utf-8").read() + open(APP + "/js/vision/seance.js", encoding="utf-8").read()
    chaines = re.findall(r"'((?:[^'\\\n]|\\.){12,})'|`((?:[^`\\]|\\.){12,})`", src)
    textes = [re.sub(r"\$\{[^}]*\}|<[^>]+>", " ", (a or b).replace("\\'", "'")) for a, b in chaines]
    textes = [t for t in textes if re.search(r"[a-zéèà]{3,} [a-zéèà]{2,}", t) and not re.search(r"^[a-z-]+( [a-z-]+)*$", t.strip())]
    interdits = r"référence|étalonn|zone surveillée|pixel|calibrage|détect|algorithme|IndexedDB|cache|service worker|seuil|flux|binaris|contraste|géométrie|matrice"
    trouves = [t.strip()[:110] for t in textes if re.search(interdits, t, re.I)]
    note("F3h aucun mot technique dans les textes de l'interface (recherche dans le code des écrans)", not trouves, f"{len(textes)} textes relevés ; suspects : {trouves}")
    longs = [t.strip()[:140] for t in textes for ph in re.split(r"(?<=[.!?])\s+", t.strip()) if len(ph.split()) > 18]
    note("F3i phrases de plus de 18 mots dans l'interface", None, f"{sorted(set(longs))}")

async def main():
    noms = sys.argv[1:] or ["f1_hors_ligne", "f2_ressources", "f3_textes_cas"]
    for nom in noms: await globals()[nom]()
    sauver("e6_resultats.json")
asyncio.run(main())
