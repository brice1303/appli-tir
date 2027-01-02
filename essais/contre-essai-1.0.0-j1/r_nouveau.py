# Contre-essai des corrections : vérifications nouvelles, ciblées sur ce qui est annoncé corrigé.
import asyncio, json, math, os, re, sys
from r_commun import *
FAUX = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
VIDEO = DOSSIER + "video/cible_c50.mjpeg"

async def n1_rafale():
    # I1 : 10 touchers (ou 10 appuis clavier) à 180 ms d'écart.
    for graine, mode in [(7, "toucher"), (7, "toucher"), (7, "toucher"), (3, "toucher"), (11, "toucher"), (7, "clavier")]:
        async with Nav(graine=graine) as n:
            p = n.page
            await choisir(n); await essai(n)
            if mode == "clavier": await p.focus('#btn-coup')
            vus = []
            for i in range(10):
                if mode == "toucher": await p.click('#btn-coup')
                else: await p.keyboard.press('Space')
                await p.wait_for_timeout(180)
                vus.append(await p.evaluate("(() => { const b = document.querySelector('#btn-coup'); return [b.disabled, b.getAttribute('aria-disabled'), getComputedStyle(b).opacity, document.activeElement === b]; })()"))
            await p.wait_for_timeout(4000)
            T = (await n.etat())["tir"]
            ver = [(v["xMm"], v["yMm"]) for v in T["verite"]]; det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]
            faux = [(i + 1, round(a[0], 1), round(a[1], 1)) for i, a in enumerate(det) if min(math.hypot(a[0]-v[0], a[1]-v[1]) for v in ver) > 6]
            note(f"N1 I1 rafale ({mode}, graine {graine}) : 10 appuis à 180 ms -> tirs acceptés limités, tous comptés, aucun faux impact", len(det) == len(ver) and not faux and 2 <= len(ver) <= 5, f"tirs acceptés={len(ver)} ; impacts comptés={len(det)} ; faux={faux} ; bouton désactivé (disabled) pendant la rafale : {sorted(set(str(v[0]) for v in vus))} ; aria-disabled vus : {sorted(set(str(v[1]) for v in vus))} ; opacité : {sorted(set(v[2] for v in vus))} ; focus gardé : {all(v[3] for v in vus) if mode == 'clavier' else 'sans objet'}")
            if graine == 7 and mode == "toucher": await n.cap("n1_rafale_g7")
    # rythme juste au-dessus de la limite : 6 touchers à 750 ms -> 6 tirs, 6 impacts
    async with Nav(graine=7) as n:
        p = n.page
        await choisir(n); await essai(n)
        for i in range(6):
            await p.click('#btn-coup'); await p.wait_for_timeout(750)
        await p.wait_for_timeout(3000)
        T = (await n.etat())["tir"]
        note("N1 I1 6 touchers à 750 ms d'écart : 6 tirs acceptés, 6 impacts", len(T["verite"]) == 6 and len(T["impacts"]) == 6, f"acceptés={len(T['verite'])} comptés={len(T['impacts'])}")

async def n2_retour():
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 3)
        await p.click('#btn-terminer'); await p.wait_for_timeout(900)
        res = (await n.etat())["route"]
        await p.go_back(); await p.wait_for_timeout(1500)
        e = await n.etat(); t = await n.texte()
        note("N2a I2 retour arrière depuis le résultat : accueil, aucun tir relancé, pas de série interrompue", e["route"] == "#/tir" and e["tir"] is None and "interrompue" not in t and "Dernière série" in t, f"résultat {res} -> retour -> route={e['route']} tir={'oui' if e['tir'] else 'non'} ; {court(t, 140)}")
        await p.go_forward(); await p.wait_for_timeout(900)
        e = await n.etat()
        note("N2b puis « avancer » : on revoit le résultat, toujours sans tir", e["route"] == res and e["tir"] is None, e["route"])
        await p.click('#btn-nouvelle'); await attendre_compte(n); await tirer(n, 2)
        await p.click('#btn-terminer'); await p.wait_for_timeout(900)
        res2 = (await n.etat())["route"]
        await p.go_back(); await p.wait_for_timeout(1500)
        e = await n.etat(); t = await n.texte()
        note("N2c résultat -> « Nouvelle série » -> « Terminer » -> retour arrière : aucun tir relancé, pas de série interrompue", e["tir"] is None and "interrompue" not in t and e["route"] != "#/essai", f"route={e['route']} ; {court(t, 110)}")
        # croix puis « Garder et voir le résultat »
        await n.ouvrir("#/tir"); await essai(n); await tirer(n, 2)
        await p.click('#btn-quitter'); await p.wait_for_timeout(300)
        await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(900)
        await p.go_back(); await p.wait_for_timeout(1500)
        e = await n.etat(); t = await n.texte()
        note("N2d croix -> « Garder et voir le résultat » -> retour arrière : aucun tir relancé", e["tir"] is None and "interrompue" not in t and e["route"] != "#/essai", f"route={e['route']}")
        # croix puis « Quitter sans garder », puis retour arrière
        await n.ouvrir("#/tir"); await essai(n); await tirer(n, 1)
        await p.click('#btn-quitter'); await p.wait_for_timeout(300)
        await p.click('.feuille [data-action="jeter"]'); await p.wait_for_timeout(700)
        await p.go_back(); await p.wait_for_timeout(1500)
        e = await n.etat(); t = await n.texte()
        note("N2e croix -> « Quitter sans garder » -> retour arrière : aucun tir relancé", e["tir"] is None and "interrompue" not in t and e["route"] != "#/essai", f"route={e['route']} ; {court(t, 90)}")
        # série interrompue gardée depuis l'accueil, puis retour arrière
        await n.ouvrir("#/tir"); await essai(n); await tirer(n, 2); await p.reload(); await p.wait_for_timeout(900)
        await p.click('#btn-brouillon-voir'); await p.wait_for_timeout(900)
        await p.go_back(); await p.wait_for_timeout(1500)
        e = await n.etat(); t = await n.texte()
        note("N2f série interrompue gardée -> retour arrière : accueil propre", e["tir"] is None and "interrompue" not in t, f"route={e['route']} ; {court(t, 90)}")
        s = await series(n)
        note("N2g au total 4 séries gardées, aucune en double, aucun brouillon restant", len(s["series"]) == 4 and not [x for x in s["reglages"] if x["cle"] == "brouillon"], f"séries={[x['nb_impacts'] for x in s['series']]} réglages={[x['cle'] for x in s['reglages']]}")
        note("N2 aucune erreur de console", not n.logs, str(n.logs)[:300])

async def n2_retour_direct():
    if not os.path.exists(VIDEO):
        note("N2h I2 en direct (vidéo injectée) : retour arrière depuis le résultat ne rouvre pas la caméra", None, "NON LANCÉ : vidéo d'essai absente"); return
    async with Nav(args=FAUX + [f"--use-file-for-fake-video-capture={VIDEO}"], permissions=["camera"]) as n:
        p = n.page
        await choisir(n); await p.click('#btn-direct')
        t = 0
        while t < 20000 and not ((await n.etat())["tir"] and len((await n.etat())["tir"]["impacts"]) >= 1):
            await p.wait_for_timeout(250); t += 250
        nbi = len((await n.etat())["tir"]["impacts"])
        await p.evaluate("window.__flux = document.querySelector('#video').srcObject")
        await p.click('#btn-terminer'); await p.wait_for_timeout(1000)
        res = (await n.etat())["route"]
        await p.go_back(); await p.wait_for_timeout(2000)
        e = await n.etat(); tx = await n.texte()
        pistes = await p.evaluate("window.__flux ? window.__flux.getTracks().map(t => t.readyState) : null")
        note("N2h I2 en direct (vidéo injectée) : retour arrière depuis le résultat ne rouvre pas la caméra", nbi >= 1 and res.startswith("#/serie/") and e["route"] == "#/tir" and e["tir"] is None and pistes == ["ended"] and "interrompue" not in tx, f"impacts={nbi} ; résultat={res} ; après retour : route={e['route']} tir={'oui' if e['tir'] else 'non'} pistes caméra={pistes}")

async def n3_arme_par_serie():
    async with Nav() as n:
        p = n.page
        await choisir(n)
        async def serie(k):
            await n.ouvrir("#/tir"); await essai(n); await tirer(n, k)
            await p.click('#btn-terminer'); await p.wait_for_timeout(900)
            return (await n.etat())["route"]
        async def detail(route):
            await n.ouvrir(route); r = await lire_resultat(p)
            calc = (await p.inner_text('#arme-serie')) if await p.locator('#arme-serie').count() else None
            return {"score": r["score"], "reglage": r["reglage"], "calcule": calc}
        async def liste():
            await n.ouvrir("#/progression")
            return {("#/serie/" + l["id"]): l["t"] for l in await p.evaluate("[...document.querySelectorAll('[data-serie]')].map(b => ({id: b.dataset.serie, t: b.innerText.replace(/\\s+/g, ' ')}))")}
        async def regler(route, clic=None, distance=None, calibre=None):
            await n.ouvrir(route); await p.click('#btn-arme'); await p.wait_for_timeout(250)
            if clic: await p.select_option('#arme-clic', clic)
            if distance is not None:
                await p.click('#arme-distance'); await p.keyboard.press('Control+a'); await p.keyboard.type(str(distance))
            if calibre: await p.select_option('#arme-calibre', calibre)
            await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(500)
        def meme_score(lst, route, d):
            m = re.search(r"(\d+) points", lst.get(route, "")); return bool(m) and d["score"].startswith(m.group(1) + "sur")
        A = await serie(3); B = await serie(4)
        dA0 = await detail(A); dB0 = await detail(B)
        note("N3a deux séries tirées sans arme : aucune ne propose de réglage, l'arme est demandée sur le résultat", "Indique ton arme" in dA0["reglage"] and "Indique ton arme" in dB0["reglage"], f"A : {dA0} ; B : {dB0}")
        await regler(B, calibre="9")
        dB1 = await detail(B); dA1 = await detail(A); l1 = await liste()
        note("N3b arme indiquée sur la série B (1/4 de minute, 25 m, 9 mm) : ligne « Calculé pour : … » sous le réglage", dB1["calcule"] is not None and "Calculé pour" in dB1["calcule"] and "25 m" in dB1["calcule"] and "9 mm" in dB1["calcule"], f"B : {dB1}")
        note("N3c ce que devient la série A, tirée avant que l'arme soit connue", None, f"A avant : {dA0} ; A après l'arme donnée sur B : {dA1}")
        note("N3d M2 score de la liste = score du détail, pour A et pour B", meme_score(l1, A, dA1) and meme_score(l1, B, dB1), f"liste : {l1} ; détail A {dA1['score']} ; détail B {dB1['score']}")
        C = await serie(3)
        dC0 = await detail(C)
        note("N3e série C tirée ensuite : l'arme n'est pas redemandée, le réglage est donné avec « Calculé pour : … »", dC0["calcule"] is not None and "clic" in dC0["reglage"], f"C : {dC0}")
        await regler(B, clic="0.1|mrad", distance=50, calibre="11.5")
        dB2 = await detail(B); dA2 = await detail(A); dC1 = await detail(C); l2 = await liste()
        note("N3f I4 modifier l'arme de B (0,1 milliradian, 50 m, .45) : B change", dB2 != dB1 and "50 m" in (dB2["calcule"] or "") and ".45" in (dB2["calcule"] or ""), f"B avant : {dB1} ; B après : {dB2}")
        note("N3g I4 … et ni A ni C ne changent (réglage, score, ligne « Calculé pour »)", dA2 == dA1 and dC1 == dC0, f"A : {dA1} -> {dA2} ; C : {dC0} -> {dC1}")
        note("N3h M2 score de la liste = score du détail pour A, B et C après la modification", all(meme_score(l2, r, d) for r, d in ((A, dA2), (B, dB2), (C, dC1))), f"liste : {l2} ; détails : A {dA2['score']}, B {dB2['score']}, C {dC1['score']}")
        s = await series(n)
        par_id = {("#/serie/" + x["id"]): x for x in s["series"]}
        champs = {k: {c: v for c, v in par_id[r].items() if "arme" in c or "clic" in c or "calibre" in c or c == "distance_m"} for k, r in (("A", A), ("B", B), ("C", C))}
        note("N3i I4 la distance est écrite dans chaque série qui a une arme (B : 50 m ; C : 25 m)", par_id[B].get("distance_m") == 50 and par_id[C].get("distance_m") == 25, json.dumps(champs, ensure_ascii=False)[:600])
        D = await serie(3); dD = await detail(D)
        note("N3j série D tirée après la modification de B : quelle arme prend-elle ?", None, f"D : {dD} ; arme courante de l'appli : {json.dumps((await n.etat())['arme'], ensure_ascii=False)}")
        await p.reload(); await p.wait_for_timeout(700)
        dB3 = await detail(B); dC2 = await detail(C)
        note("N3k après rechargement : B et C gardent chacune leur arme", dB3 == dB2 and dC2 == dC0, f"B : {dB3['calcule']} ; C : {dC2['calcule']}")
        note("N3 aucune erreur de console", not n.logs, str(n.logs)[:300])

async def n4_distance_plus():
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 2)
        await p.click('#btn-terminer'); await p.wait_for_timeout(900)
        for saisie, attendu in [(" 25 ", 25), ("25,", None), (",5", None), ("25,555", None), ("25 m", None), ("2 5", None), ("1000,00", 1000), ("0025", 25), ("+25", None), ("25.5.5", None)]:
            if await p.locator('.feuille').count() == 0:
                await p.click('#btn-arme'); await p.wait_for_timeout(250)
            await p.click('#arme-distance'); await p.keyboard.press('Control+a'); await p.keyboard.press('Delete'); await p.keyboard.type(saisie)
            lu = await p.evaluate("document.querySelector('#arme-distance').value")
            await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(350)
            ouverte = await p.locator('.feuille').count() == 1
            err = (await p.inner_text('#arme-distance-erreur')) if ouverte and await p.locator('#arme-distance-erreur:not([hidden])').count() else ""
            calc = (await p.inner_text('#arme-serie')) if (not ouverte and await p.locator('#arme-serie').count()) else None
            m = re.search(r", ([\d,]+) m,", calc or ""); d = float(m.group(1).replace(',', '.')) if m else None
            ok = (d == attendu) if attendu is not None else (ouverte and err != "")
            note(f"N4 M1 distance « {saisie} »", ok, f"champ=« {lu} » ; feuille ouverte={ouverte} ; message=« {err} » ; distance retenue={d} ; attendu={'refus avec message' if attendu is None else attendu}")

async def n6_textes():
    async with Nav() as n:
        p = n.page
        await n.ouvrir(); t0 = await n.texte()
        note("N6a M10 premier écran : plus de « Tu ne le feras qu'une fois. »", "Tu ne le feras qu'une fois" not in t0, court(t0, 120))
        await p.click('[data-cible="carabine-300m"]'); await p.wait_for_timeout(400)
        await essai(n); await p.wait_for_timeout(600)
        c = await p.inner_text('#consigne')
        note("N6b M5 tir simulé carabine 300 m : la consigne ne parle plus de zoom", "oom" not in c.lower(), f"« {c} »")
        await tirer(n, 2); await p.reload(); await p.wait_for_timeout(900)
        t = await n.texte()
        phrase = (await p.inner_text('#brouillon p')) if await p.locator('#brouillon p').count() else ""
        bouton = (await p.inner_text('#btn-brouillon-voir')) if await p.locator('#btn-brouillon-voir').count() else ""
        note("N6c M9 série interrompue : la phrase et le bouton emploient le même mot (« garder »)", "Garde" in phrase and "Garder" in bouton, f"« {phrase} » ; bouton « {bouton} »")
    src = open("/home/claude/clone-tir/app/js/app.js", encoding="utf-8").read()
    zoom = [l.strip()[:140] for l in src.splitlines() if re.search(r"'[^']*[zZ]oom[^']*'", l) and not l.strip().startswith("//")]
    note("N6d M5 plus aucune consigne avec « zoom » dans les textes de app.js", not zoom, f"lignes : {zoom}")
    sw = open("/home/claude/clone-tir/app/sw.js", encoding="utf-8").read()
    m = re.search(r"new Response\('((?:[^'\\]|\\.)*)'", sw)
    msg = m.group(1).replace("\\'", "'") if m else ""
    note("N6e M13 message de secours du service worker : sans « cache » ni « ressource », et il dit quoi faire (lu dans sw.js, cas non provoqué)", bool(msg) and not re.search(r"cache|ressource", msg, re.I) and bool(re.search(r"[Rr]echarge|[Rr]ouvre|[Rr]etrouve|connexion|réseau", msg)), f"« {msg} »")
    v = re.search(r"const VERSION = '([^']+)'", sw).group(1)
    note("N6f règle du projet : VERSION de sw.js changée à cette livraison corrective", None, f"VERSION = {v} (inchangée depuis la livraison d'avant les corrections)")

async def n7_deux_onglets():
    async with Nav() as n:
        a = n.page
        await choisir(n); await essai(n); await tirer(n, 3)
        b = await n.nouvelle_page()
        await n.ouvrir(page=b); tb = await n.texte(b)
        note("N7a M14 second onglet pendant un tir : ce qu'il affiche", None, court(tb, 220))
        if await b.locator('#btn-brouillon-voir').count():
            await b.click('#btn-brouillon-voir'); await b.wait_for_timeout(900)
            note("N7b … « Garder et voir le résultat » dans l'onglet 2", None, f"route onglet 2 = {(await n.etat(b))['route']} ; {court(await n.texte(b), 140)}")
        await a.bring_to_front(); await a.wait_for_timeout(500)
        ea = await n.etat(a)
        r = None
        if ea["tir"]:
            r = await tirer(n, 2, page=a)
            await a.click('#btn-terminer'); await a.wait_for_timeout(1000)
        ta = await n.texte(a); ea2 = await n.etat(a)
        s = await series(n, a)
        note("N7c M14 série gardée dans l'onglet 2 puis terminée dans l'onglet 1 : une seule série, avec les 5 impacts", len(s["series"]) == 1 and s["series"][0]["nb_impacts"] == 5 and len(s["impacts"]) == 5, f"séries={[x['nb_impacts'] for x in s['series']]} ; impacts en base={len(s['impacts'])} ; onglet 1 : tir encore en cours avant la fin={'oui' if ea['tir'] else 'non'}, tirs non comptés={r}, route finale={ea2['route']} ; {court(ta, 120)}")
        await b.bring_to_front(); await b.reload(); await b.wait_for_timeout(700)
        rb = await lire_resultat(b) if (await n.etat(b))["route"].startswith("#/serie/") else None
        note("N7d l'onglet 2, rechargé sur son résultat, montre la série complète", rb is not None and rb["impacts"] == "5", f"{rb and rb['impacts']} impacts ; {court(await n.texte(b), 100)}")
        await n.ouvrir("#/tir", page=a); t = await n.texte(a)
        note("N7e accueil ensuite : pas de série interrompue fantôme", "interrompue" not in t, court(t, 160))
        note("N7 aucune erreur de console", not n.logs, str(n.logs)[:300])

async def n9_sans_stockage():
    for nom, script in [("IndexedDB absent", "Object.defineProperty(window, 'indexedDB', { get() { return undefined; }, configurable: true });"),
                        ("IndexedDB qui refuse de s'ouvrir", "indexedDB.open = function () { throw new DOMException('refus (essai)', 'SecurityError'); };")]:
        async with Nav() as n:
            p = n.page
            await n.ctx.add_init_script(script)
            await n.ouvrir(); t0 = await n.texte(); e0 = await n.etat()
            if not e0 or e0["route"] != "#/cible":
                note(f"N9 {nom} : l'appli s'ouvre", False, court(t0, 200)); await n.cap("n9_" + nom.replace(" ", "_")[:20]); continue
            await p.click('[data-cible="c50"]'); await p.wait_for_timeout(400)
            t = await n.texte()
            avert = (await p.inner_text('#sans-stockage')) if await p.locator('#sans-stockage').count() else ""
            note(f"N9a {nom} : l'appli s'ouvre et prévient sur l'accueil, en disant quoi faire", bool(avert) and "Pour les garder" in avert, f"« {avert} »")
            await n.cap("n9_sans_stockage_accueil")
            await essai(n); await tirer(n, 3)
            await p.click('#btn-terminer'); await p.wait_for_timeout(900)
            r = await lire_resultat(p)
            await p.click('#btn-arme'); await p.wait_for_timeout(250); await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(400)
            r2 = await lire_resultat(p)
            await p.click('nav a[href="#/progression"]'); await p.wait_for_timeout(400)
            nbs = await p.evaluate("document.querySelectorAll('[data-serie]').length")
            note(f"N9b {nom} : parcours complet en mémoire (tir, résultat, arme, Progression)", r["impacts"] == "3" and "clic" in r2["reglage"] and nbs == 1, f"impacts={r['impacts']} ; réglage=« {r2['reglage'][:70]} » ; séries listées={nbs}")
            erreurs = [l for l in n.logs if l[0] == "pageerror"]
            note(f"N9c {nom} : aucune erreur non rattrapée", not erreurs, str(n.logs)[:300])

async def n9_cadre():
    async with Nav(args=FAUX) as n:
        p = n.page
        await p.goto("http://127.0.0.1:8090/essais/contre-essai-1.0.0-j1/r_cadre.html"); await p.wait_for_timeout(1200)
        f = p.frames[1]
        await f.click('[data-cible="c50"]'); await f.wait_for_timeout(500)
        await f.click('#btn-direct'); await f.wait_for_timeout(1500)
        msg = (await f.inner_text('.message.erreur')) if await f.locator('.message.erreur').count() else ""
        boutons = await f.evaluate("[...document.querySelectorAll('#appli button')].map(b => b.innerText.trim()).filter(Boolean)")
        note("N9d appli dans un cadre sans droit caméra : message propre à ce cas, qui dit quoi faire", bool(msg) and bool(re.search(r"aperçu|cadre|onglet|fenêtre|autre page", msg, re.I)), f"« {msg} » ; boutons {boutons}")
        await n.cap("n9_cadre_camera")
        await f.click('#btn-essai'); await f.wait_for_timeout(2500)
        e = await f.evaluate("window.tir.etat()")
        note("N9e dans un cadre : le tir simulé marche", e["tir"] is not None and e["tir"]["etat"] == "compte", f"état={e['tir'] and e['tir']['etat']}")
        for i in range(2):
            await f.click('#btn-coup'); await f.wait_for_timeout(1300)
        await f.click('#btn-terminer'); await f.wait_for_timeout(900)
        e = await f.evaluate("window.tir.etat()")
        note("N9f dans un cadre : « Terminer » ouvre le résultat", e["route"].startswith("#/serie/"), e["route"])

async def main():
    noms = sys.argv[1:] or ["n1_rafale", "n2_retour", "n2_retour_direct", "n3_arme_par_serie", "n4_distance_plus", "n6_textes", "n7_deux_onglets", "n9_sans_stockage", "n9_cadre"]
    await derouler([globals()[x] for x in noms], "nouveau_" + "_".join(noms)[:60] + ".json")
asyncio.run(main())
