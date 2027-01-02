# Contre-essai 2 : chercher à casser l'appli.
import asyncio, json, math, re
from commun import *

async def b1_double_terminer():
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 3)
        await p.evaluate("() => { const b = document.querySelector('#btn-terminer'); b.click(); b.click(); }")
        await p.wait_for_timeout(1200)
        s = await series(n)
        note("B1a deux fois « Terminer » (même instant) : une seule série gardée", len(s.get("series", s.get(list(s.keys())[0]))) == 1, f"magasins={ {k: len(v) for k, v in s.items()} } route={(await n.etat())['route']}")
        print("   magasins :", {k: (v if k != 'impacts' else len(v)) for k, v in s.items()})
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 3)
        await p.dblclick('#btn-terminer', delay=30)
        await p.wait_for_timeout(1500)
        s = await series(n)
        e = await n.etat()
        note("B1b double toucher sur « Terminer » : une seule série, on reste sur le résultat", len(s["series"]) == 1 and e["route"].startswith("#/serie/"), f"séries={len(s['series'])} route={e['route']} feuille ouverte={await p.locator('.feuille').count()} texte={court(await n.texte(), 120)}")
        await n.cap("e2_b1_double_terminer")

async def b2_rafale():
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n)
        await p.evaluate("() => { const b = document.querySelector('#btn-coup'); for (let i = 0; i < 10; i++) b.click(); }")
        await p.wait_for_timeout(6000)
        e = await n.etat(); T = e["tir"]
        note("B2a « Tirer un coup » 10 fois au même instant : 10 impacts comptés", len(T["impacts"]) == len(T["verite"]) == 10, f"vérité={len(T['verite'])} comptés={len(T['impacts'])} hors cible={T['horsCible']} état={T['etat']} consigne=« {await p.inner_text('#consigne')} »")
        await n.cap("e2_b2a_rafale_instant")
        ver = [(v["xMm"], v["yMm"]) for v in T["verite"]]
        proches = sorted(math.hypot(a[0]-b[0], a[1]-b[1]) for i, a in enumerate(ver) for b in ver[i+1:])[:4]
        print("   plus petites distances entre tirs vrais (mm) :", [round(x, 1) for x in proches])
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n)
        for i in range(10):
            await p.click('#btn-coup'); await p.wait_for_timeout(180)
        await p.wait_for_timeout(5000)
        e = await n.etat(); T = e["tir"]
        note("B2b « Tirer un coup » 10 fois, un toucher toutes les 180 ms : 10 impacts comptés", len(T["impacts"]) == len(T["verite"]) == 10, f"vérité={len(T['verite'])} comptés={len(T['impacts'])} hors cible={T['horsCible']} consigne=« {await p.inner_text('#consigne')} »")
        await n.cap("e2_b2b_rafale_180ms")
        ver = [(v["xMm"], v["yMm"]) for v in T["verite"]]
        proches = sorted(math.hypot(a[0]-b[0], a[1]-b[1]) for i, a in enumerate(ver) for b in ver[i+1:])[:4]
        print("   plus petites distances entre tirs vrais (mm) :", [round(x, 1) for x in proches])
        # appariement vérité -> impact le plus proche
        det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]
        manques = [v for v in ver if min((math.hypot(v[0]-d[0], v[1]-d[1]) for d in det), default=99) > 3]
        print("   tirs vrais sans impact à moins de 3 mm :", [(round(a,1), round(b,1)) for a, b in manques])

async def b3_quinze(graine):
    async with Nav(graine=graine) as n:
        p = n.page
        await choisir(n); await essai(n)
        rates = await tirer(n, 15, attente=2500)
        await p.wait_for_timeout(1500)
        e = await n.etat(); T = e["tir"]
        ver = [(v["xMm"], v["yMm"]) for v in T["verite"]]
        det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]
        proches = sorted(math.hypot(a[0]-b[0], a[1]-b[1]) for i, a in enumerate(ver) for b in ver[i+1:])[:3]
        note(f"B3 série de 15 tirs (graine {graine}) : 15 impacts comptés", len(det) == 15, f"comptés={len(det)} sur {len(ver)} tirés ; non comptés à temps={rates} ; hors cible={T['horsCible']} ; plus petites distances entre tirs vrais={[round(x,1) for x in proches]} mm ; consigne=« {await p.inner_text('#consigne')} »")
        await n.cap(f"e2_b3_quinze_g{graine}")
        vis = await p.evaluate("(() => { const r = document.querySelector('#btn-terminer').getBoundingClientRect(); return [r.top, r.bottom, innerHeight]; })()")
        await p.click('#btn-terminer'); await p.wait_for_timeout(900)
        r = await lire_resultat(p)
        if r["groupement"]:
            gaff = float(re.match(r"([\d,]+)", r["groupement"]).group(1).replace(',', '.'))
            note(f"B3 série de 15 (graine {graine}) : groupement affiché proche de la vérité (2 mm)", abs(gaff - groupement(ver)) <= 2, f"affiché {gaff} ; vérité (15 tirs) {groupement(ver):.1f} ; détecté {groupement(det):.1f} ; impacts affichés {r['impacts']} ; score {r['score']}")
        await n.cap(f"e2_b3_quinze_resultat_g{graine}", full=True)
        return len(det)

async def b4_retour():
    async with Nav() as n:
        p = n.page
        await n.ouvrir(); 
        await p.click('[data-cible="c50"]'); await p.wait_for_timeout(400)
        await p.go_back(); await p.wait_for_timeout(500)
        e = await n.etat()
        note("B4a retour arrière après le premier choix de cible", None, f"route={e['route']} cible={e['cible']} texte={court(await n.texte(), 100)}")
        await n.ouvrir()
        await essai(n)
        await p.go_back(); await p.wait_for_timeout(600)
        e = await n.etat()
        note("B4b retour arrière pendant le tir, 0 impact : accueil, pas de série interrompue", e["route"] == "#/tir" and e["tir"] is None and "interrompue" not in await n.texte(), f"route={e['route']} {court(await n.texte(), 120)}")
        await essai(n); await tirer(n, 3)
        await p.go_back(); await p.wait_for_timeout(700)
        e = await n.etat(); t = await n.texte()
        note("B4c retour arrière pendant le tir, 3 impacts : l'accueil propose de garder ou d'effacer", e["route"] == "#/tir" and "Série interrompue : 3 impacts gardés" in t and await p.locator('#btn-essai').count() == 0, court(t, 300))
        await n.cap("e2_b4c_serie_interrompue")
        # avancer : revient-on dans un tir ?
        await p.go_forward(); await p.wait_for_timeout(700)
        e = await n.etat()
        note("B4d avancer (vers #/essai) avec une série en attente : reste sur l'accueil", e["route"] == "#/tir" and e["tir"] is None, f"route={e['route']} url={p.url}")
        await p.click('#btn-brouillon-voir'); await p.wait_for_timeout(800)
        e = await n.etat(); r = await lire_resultat(p)
        note("B4e « Voir le résultat » garde la série interrompue (3 impacts, simulée)", e["route"].startswith("#/serie/") and r["impacts"] == "3" and r["simule"], json.dumps(r, ensure_ascii=False)[:200])
        # retour arrière depuis le résultat
        await p.go_back(); await p.wait_for_timeout(1500)
        e = await n.etat()
        note("B4f retour arrière depuis le résultat (série interrompue gardée)", None, f"route={e['route']} tir={'oui' if e['tir'] else 'non'} texte={court(await n.texte(), 100)}")
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 3)
        await p.click('#btn-terminer'); await p.wait_for_timeout(900)
        r1 = (await n.etat())["route"]
        await p.go_back(); await p.wait_for_timeout(2000)
        e = await n.etat()
        note("B4g retour arrière depuis le résultat : ne relance pas un tir sans le demander", e["route"] != "#/essai", f"résultat {r1} -> retour arrière -> route={e['route']} tir en cours={'oui, état ' + e['tir']['etat'] if e['tir'] else 'non'} ; texte={court(await n.texte(), 100)}")
        await n.cap("e2_b4g_retour_depuis_resultat")
        if e["tir"]:
            await tirer(n, 2)
            await p.go_forward(); await p.wait_for_timeout(900)
            e2 = await n.etat(); 
            note("B4h puis 2 tirs et « avancer » : que devient la série en cours ?", None, f"route={e2['route']} ; texte={court(await n.texte(), 160)}")
            await n.ouvrir("#/tir")
            note("B4i … et l'accueil", None, court(await n.texte(), 260))
    # feuilles ouvertes + retour arrière
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 2)
        await p.click('#btn-quitter'); await p.wait_for_timeout(300)
        ft = await p.inner_text('.feuille')
        note("B4j la croix avec des impacts : trois choix", all(s in ft for s in ["Continuer la série", "Garder et voir le résultat", "Quitter sans garder"]), court(ft))
        await n.cap("e2_b4j_quitter")
        # le tir continue-t-il derrière la feuille ?
        await p.go_back(); await p.wait_for_timeout(700)
        e = await n.etat(); t = await n.texte()
        note("B4k retour arrière, feuille « Quitter » ouverte : la feuille se ferme, série proposée sur l'accueil", await p.locator('.feuille').count() == 0 and "Série interrompue : 2 impacts" in t, f"route={e['route']} {court(t, 200)}")
        await p.click('#btn-brouillon-effacer'); await p.wait_for_timeout(500)
        t = await n.texte()
        note("B4l « Effacer » retire la série interrompue et rend les boutons de tir", "Série interrompue effacée." in t and await p.locator('#btn-essai').count() == 1, court(t, 200))
        s = await series(n)
        note("B4m rien n'a été gardé après « Effacer »", len(s["series"]) == 0, str({k: len(v) for k, v in s.items()}))

async def b5_recharger():
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 4)
        await p.reload(); await p.wait_for_timeout(900)
        e = await n.etat(); t = await n.texte()
        note("B5a rechargement en plein tir (4 impacts) : l'accueil propose de garder ou d'effacer", e["route"] == "#/tir" and "Série interrompue : 4 impacts gardés" in t, f"url={p.url} {court(t, 260)}")
        note("B5b pas de bouton de tir tant que la série interrompue attend", await p.locator('#btn-direct').count() == 0 and await p.locator('#btn-essai').count() == 0)
        for h in ["#/essai", "#/direct"]:
            await n.ouvrir(h); e = await n.etat()
            note(f"B5c {h} écrit à la main avec une série en attente : renvoi à l'accueil", e["route"] == "#/tir" and e["tir"] is None, e["route"])
        # autres chemins vers un tir : « Nouvelle série » d'une ancienne série, « Tirer ma première série »
        await n.ouvrir("#/progression"); t = await n.texte()
        note("B5d Progression pendant qu'une série attend", None, court(t, 200))
        # changer de cible alors qu'une série interrompue attend
        await n.ouvrir("#/tir")
        await p.click('#btn-changer-cible'); await p.wait_for_timeout(300)
        await p.click('[data-cible="pistolet-vitesse-25m"]'); await p.wait_for_timeout(500)
        t = await n.texte()
        await p.click('#btn-brouillon-voir'); await p.wait_for_timeout(800)
        r = await lire_resultat(p); t2 = await n.texte()
        note("B5e changer de cible pendant qu'une série attend, puis « Voir le résultat » : la série garde SA cible (C50)", "C50" in t2 and r["impacts"] == "4", court(t2, 200))
        # recharger sur le résultat
        url = p.url
        await p.reload(); await p.wait_for_timeout(700)
        note("B5f rechargement sur le résultat : même écran", p.url == url and (await lire_resultat(p))["impacts"] == "4")
        # recharger feuille arme ouverte
        await p.click('#btn-arme'); await p.wait_for_timeout(300)
        await p.reload(); await p.wait_for_timeout(700)
        note("B5g rechargement, feuille de l'arme ouverte : résultat réaffiché, arme non enregistrée", (await n.etat())["arme"] is None and await p.locator('.feuille').count() == 0)
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 2)
        # annuler jusqu'à zéro puis recharger
        await p.click('#btn-defaire'); await p.wait_for_timeout(200); await p.click('#btn-defaire'); await p.wait_for_timeout(400)
        vis = await p.evaluate("document.querySelector('#btn-defaire').hidden")
        note("B5h tout annuler : compteur à 0, bouton « Annuler » caché", (await nb(n)) == 0 and vis and (await p.inner_text('#mot')) == 'impact', f"{await p.inner_text('#nombre')} {await p.inner_text('#mot')}")
        await p.reload(); await p.wait_for_timeout(1500)
        e = await n.etat()
        note("B5i recharger après avoir tout annulé : pas de série interrompue", "interrompue" not in await n.texte(), f"route={e['route']} {court(await n.texte(), 100)}")
        # terminer avec 0 impact
        await attendre_compte(n)
        await p.click('#btn-terminer'); await p.wait_for_timeout(700)
        t = await n.texte()
        note("B5j « Terminer » sans impact : rien n'est gardé, et l'appli le dit", "Aucun impact compté : rien n'a été gardé." in t and len((await series(n))["series"]) == 0, court(t, 160))

async def b12_course():
    # « Tirer un coup » puis « Terminer » très vite : l'impact arrive pendant l'enregistrement.
    for delai in [0, 60, 110, 160, 220]:
        async with Nav() as n:
            p = n.page
            await choisir(n); await essai(n); await tirer(n, 2)
            await p.click('#btn-coup')
            if delai: await p.wait_for_timeout(delai)
            await p.click('#btn-terminer')
            await p.wait_for_timeout(1200)
            e = await n.etat(); s = await series(n)
            regl = {x.get("cle", x.get("id", "?")): x for x in s.get("reglages", [])}
            await n.ouvrir("#/tir"); t = await n.texte()
            note(f"B12 « Tirer un coup » puis « Terminer » {delai} ms après : pas de série fantôme", "interrompue" not in t and len(s["series"]) == 1, f"séries={len(s['series'])} impacts gardés={len(s['impacts'])} accueil : {court(t, 170)}")

async def b13_quitter_choix():
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 2)
        await p.click('#btn-quitter'); await p.wait_for_timeout(300)
        await p.click('.feuille [data-action="continuer"]'); await p.wait_for_timeout(300)
        e = await n.etat()
        note("B13a croix puis « Continuer la série » : le tir continue avec ses impacts", e["route"] == "#/essai" and len(e["tir"]["impacts"]) == 2)
        await tirer(n, 1)
        await p.click('#btn-quitter'); await p.wait_for_timeout(300)
        await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(900)
        e = await n.etat(); r = await lire_resultat(p)
        note("B13b croix puis « Garder et voir le résultat »", e["route"].startswith("#/serie/") and r["impacts"] == "3", e["route"])
        await p.click('#btn-nouvelle'); d = await attendre_compte(n)
        note("B13c « Nouvelle série » depuis un résultat simulé relance un tir simulé", (await n.etat())["route"] == "#/essai" and d is not None)
        await tirer(n, 2)
        await p.click('#btn-quitter'); await p.wait_for_timeout(300)
        await p.click('.feuille [data-action="jeter"]'); await p.wait_for_timeout(700)
        e = await n.etat(); t = await n.texte(); s = await series(n)
        note("B13d croix puis « Quitter sans garder » : accueil, rien de plus gardé, pas de série interrompue", e["route"] == "#/tir" and len(s["series"]) == 1 and "interrompue" not in t, court(t, 200))
        # croix sans impact
        await essai(n)
        await p.click('#btn-quitter'); await p.wait_for_timeout(500)
        note("B13e croix sans impact : quitte tout de suite", (await n.etat())["route"] == "#/tir" and await p.locator('.feuille').count() == 0)
        # double toucher sur « Garder et voir le résultat »
        await essai(n); await tirer(n, 2)
        await p.click('#btn-quitter'); await p.wait_for_timeout(300)
        await p.dblclick('.feuille [data-action="garder"]', delay=40)
        await p.wait_for_timeout(1200)
        s = await series(n); e = await n.etat()
        note("B13f double toucher sur « Garder et voir le résultat » : une seule série de plus", len(s["series"]) == 2, f"séries={len(s['series'])} route={e['route']} feuille={await p.locator('.feuille').count()}")
        # Annuler en rafale
        await n.ouvrir("#/tir"); await essai(n); await tirer(n, 2)
        await p.evaluate("() => { const b = document.querySelector('#btn-defaire'); for (let i = 0; i < 6; i++) b.click(); }")
        await p.wait_for_timeout(500)
        note("B13g « Annuler » 6 fois pour 2 impacts : 0 impact, pas d'erreur", (await nb(n)) == 0 and not [l for l in n.logs if l[0] == 'pageerror'], f"{await p.inner_text('#nombre')} {await p.inner_text('#mot')} ; erreurs={n.logs}")
        note("B13 aucune erreur de console", not n.logs, str(n.logs)[:300])

async def main():
    await b1_double_terminer()
    await b2_rafale()
    for g in (7, 3, 11): await b3_quinze(g)
    await b4_retour()
    await b5_recharger()
    await b12_course()
    await b13_quitter_choix()
    sauver("e2_resultats.json")
asyncio.run(main())
