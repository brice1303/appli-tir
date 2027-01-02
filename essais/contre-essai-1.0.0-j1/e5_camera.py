# Contre-essai 5 : chemin « caméra ». a) mire d'essai de Chromium (aucune cible) ; b) erreurs de caméra ; c) vidéo de synthèse injectée.
import asyncio, json, math, re, sys
from commun import *

FAUX = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
VIDEO = DOSSIER + "video/cible_c50.mjpeg"

async def suivre(n, p, duree_ms, pas=250):
    """Relève la consigne, l'état et les boutons visibles au fil du temps."""
    journal, t = [], 0
    while t <= duree_ms:
        e = await n.etat(p); T = e.get("tir") if e else None
        c = await p.inner_text('#consigne') if await p.locator('#consigne').count() else None
        main = await p.evaluate("(() => { const b = document.querySelector('#btn-main'); return !!b && !b.hidden; })()") if c is not None else False
        ligne = (c, T["etat"] if T else None, T["raison"] if T else None, main, len(T["impacts"]) if T else None)
        if not journal or journal[-1][1:] != ligne: journal.append((t,) + ligne)
        await p.wait_for_timeout(pas); t += pas
    return journal

async def e1_mire():
    async with Nav(args=FAUX, permissions=["camera"]) as n:
        p = n.page
        await choisir(n)
        await p.click('#btn-direct')
        j = await suivre(n, p, 9000)
        for l in j: print("   ", l)
        t_main = next((l[0] for l in j if l[4]), None)
        e = await n.etat(); T = e["tir"]
        note("E1a caméra ouverte (mire d'essai de Chromium), l'image s'affiche", T is not None and T["images"] > 10, f"mode={T and T['mode']} images analysées={T and T['images']} zone={T and T['zone']}")
        note("E1b sans cible à l'image : consigne claire, pas de comptage", T["etat"] == "cherche" and len(T["impacts"]) == 0, f"consignes vues : {sorted(set(l[1] for l in j if l[1]))}")
        note("E1c « Placer à la main » proposé après environ 6 s", t_main is not None and 5000 <= t_main <= 7500, f"bouton apparu à {t_main} ms après le toucher sur « Tirer en direct » (ouverture de la caméra comprise)")
        await n.cap("e5_e1_cible_introuvable")
        dis = await p.evaluate("document.querySelector('#btn-terminer').disabled")
        note("E1d « Terminer » désactivé tant que la cible n'est pas trouvée", dis, "")
        bandeau = await p.inner_text('#bandeau')
        note("E1e en direct, pas de mention « simulé » ; le bandeau donne la cible", "simul" not in bandeau.lower() and "C50" in bandeau, bandeau)
        # Placer à la main
        await p.click('#btn-main'); await p.wait_for_timeout(300)
        c1 = await p.inner_text('#consigne')
        r = await p.evaluate("(() => { const r = document.querySelector('#cadre').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        cx, cy = r[0] + r[2] / 2, r[1] + r[3] / 2
        await p.touchscreen.tap(cx, cy); await p.wait_for_timeout(300)
        c2 = await p.inner_text('#consigne')
        await n.cap("e5_e1_main_centre")
        # même point pour le bord : doit refuser avec un message utile
        await p.touchscreen.tap(cx, cy); await p.wait_for_timeout(300)
        c3 = await p.inner_text('#consigne'); e = await n.etat()
        note("E1f placer à la main : consignes « centre » puis « bord »", c1 == "Touche le centre du rond noir." and c2 == "Touche maintenant le bord du rond noir.", f"« {c1} » puis « {c2} »")
        note("E1g bord touché au même endroit que le centre : refus avec un message qui dit quoi faire", e["tir"]["etat"] == "cherche" and c3 not in (c2, ""), f"consigne après le toucher : « {c3} » ; état={e['tir']['etat']} manuel={e['tir']['manuel']}")
        await p.wait_for_timeout(1200)
        c3b = await p.inner_text('#consigne')
        note("E1g2 … et ce message reste affiché", c3b == c3, f"1,2 s plus tard : « {c3b} »")
        await p.touchscreen.tap(cx + r[2] * 0.25, cy); await p.wait_for_timeout(400)
        e = await n.etat(); T = e["tir"]
        g = T["geometrie"]
        att_r = 0.25 * 480
        note("E1h bord touché à un quart de largeur : cible placée (rayon attendu 120 px d'analyse)", g is not None and abs(g["rayon"] - att_r) < 3 and abs(g["x"] - 240) < 3 and abs(g["y"] - 240) < 3, f"géométrie={g} état={T['etat']}")
        j = await suivre(n, p, 6000)
        for l in j: print("   ", l)
        e = await n.etat(); T = e["tir"]
        note("E1i après placement à la main sur une image qui bouge (mire animée) : ce que fait l'appli", None, f"état={T['etat']} impacts comptés={len(T['impacts'])} hors cible={T['horsCible']} ; consignes : {sorted(set(l[1] for l in j if l[1]))} ; bouton Recadrer visible={await p.evaluate('!document.querySelector(\"#btn-recadrer\").hidden')}")
        await n.cap("e5_e1_apres_placement")
        if T["etat"] == "compte":
            if len(T["impacts"]):
                await p.click('#btn-terminer'); await p.wait_for_timeout(900)
                t = await n.texte()
                note("E1j série placée à la main : le résultat le dit, sans mention « simulé »", "cible placée à la main" in t and "Tir simulé" not in t, court(t, 200))
                await n.cap("e5_e1_resultat_main")
            else:
                await p.click('#btn-quitter'); await p.wait_for_timeout(400)
        note("E1 aucune erreur de console", not n.logs, str(n.logs)[:300])

async def e2_erreurs():
    cas = [("NotAllowedError", "refus"), ("NotFoundError", "aucune caméra"), ("NotReadableError", "caméra occupée"), ("OverconstrainedError", "contraintes"), ("AbortError", "abandon"), ("TypeError", "erreur inconnue"), ("ABSENT", "navigateur sans accès caméra")]
    for nom, libelle in cas:
        async with Nav() as n:
            p = n.page
            if nom == "ABSENT":
                await n.ctx.add_init_script("Object.defineProperty(navigator, 'mediaDevices', { value: undefined, configurable: true });")
            else:
                await n.ctx.add_init_script("navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('Requested device not found (test)', '%s'));" % nom)
            await choisir(n)
            await p.click('#btn-direct'); await p.wait_for_timeout(800)
            t = await n.texte(); e = await n.etat()
            msg = (await p.inner_text('.message.erreur')) if await p.locator('.message.erreur').count() else ""
            boutons = [b["t"] for b in await n.boutons() if b["tag"] == "BUTTON"]
            anglais = bool(re.search(r"Requested|device|Error|undefined|DOMException", msg))
            dit_quoi_faire = bool(re.search(r"Autorise|Ferme|Ouvre|recharge|réessaie|Essaie|Branche|Utilise|Vérifie", msg))
            note(f"E2 caméra : {libelle} ({nom}) -> message en français, sans jargon, boutons de sortie", bool(msg) and not anglais and all(x in boutons for x in ["Réessayer", "Essayer sans caméra", "Retour"]) and e["tir"] is None, f"« {msg} » ; boutons {boutons}")
            note(f"E2 caméra : {libelle} -> le message dit quoi faire", dit_quoi_faire, f"« {msg} »")
            if nom == "NotAllowedError":
                await n.cap("e5_e2_camera_refusee")
                await p.click('#btn-reessayer'); await p.wait_for_timeout(700)
                note("E2 « Réessayer » avec la caméra toujours refusée : même écran, pas de blocage", "Accès à la caméra refusé" in await n.texte())
                await p.click('#btn-essai'); d = await attendre_compte(n)
                note("E2 « Essayer sans caméra » depuis l'écran d'erreur lance le tir simulé", d is not None and (await n.etat())["route"] == "#/essai")
            if nom == "NotFoundError":
                await p.click('#btn-retour'); await p.wait_for_timeout(400)
                note("E2 « Retour » depuis l'écran d'erreur ramène à l'accueil", (await n.etat())["route"] == "#/tir")
            ce = [l for l in n.logs if l[0] == "pageerror"]
            if ce: note(f"E2 {nom} : pas d'erreur non rattrapée", False, str(ce)[:200])

async def e3_video():
    verite = json.load(open(VIDEO.replace(".mjpeg", ".json")))
    async with Nav(args=FAUX + [f"--use-file-for-fake-video-capture={VIDEO}"], permissions=["camera"]) as n:
        p = n.page
        await choisir(n)
        await p.click('#btn-direct')
        j = await suivre(n, p, 8000, pas=200)
        for l in j: print("   ", l)
        e = await n.etat(); T = e["tir"]
        if not T:
            note("E3a vidéo injectée : la caméra s'ouvre", False, court(await n.texte(), 200)); await n.cap("e5_e3_echec"); return
        vid = await p.evaluate("(() => { const v = document.querySelector('#video'); return [v.videoWidth, v.videoHeight]; })()")
        t_compte = next((l[0] for l in j if l[2] == "compte"), None)
        note("E3a vidéo de synthèse injectée à la place de la caméra : cible trouvée sans saisie, comptage démarré seul", T["etat"] == "compte", f"flux {vid} ; « compte » à {t_compte} ms ; consignes : {[l[1] for l in j]} ; rapprochements={T['rapprochements']} zone={T['zone']}")
        g = T["geometrie"]; z = T["zone"]
        # contrôle indépendant de l'échelle et du centre : retour aux pixels de la vidéo
        k = z["c"] / 480
        cx_v, cy_v = z["x"] + g["x"] * k, z["y"] + g["y"] * k
        r_v = g["rayon"] * k
        note("E3b centre et taille du rond noir retrouvés dans la vidéo (vérité : centre 487;352, rayon 150 px)", abs(cx_v - 487) < 3 and abs(cy_v - 352) < 3 and abs(r_v - 150) < 3, f"centre trouvé ({cx_v:.1f};{cy_v:.1f}) rayon {r_v:.1f} px ; échelle {g['mmParPixel'] / k:.4f} mm par pixel vidéo (vérité {verite['mm_par_px']:.4f})")
        await n.cap("e5_e3_video_prete")
        # attendre les 5 trous (le dernier apparaît à 26 s de vidéo)
        j = await suivre(n, p, 26000, pas=250)
        for l in j: print("   ", l)
        e = await n.etat(); T = e["tir"]
        det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]
        ver = [(v["xMm"], v["yMm"]) for v in verite["tirs"]]
        note("E3c cinq trous apparus dans la vidéo -> cinq impacts comptés", len(det) == 5, f"comptés={len(det)} hors cible={T['horsCible']} ; consignes vues : {sorted(set(l[1] for l in j if l[1]))}")
        if det:
            errs = [min(math.hypot(a[0]-v[0], a[1]-v[1]) for v in ver) for a in det]
            ordre = [min(range(len(ver)), key=lambda q: math.hypot(a[0]-ver[q][0], a[1]-ver[q][1])) + 1 for a in det]
            note("E3d positions des impacts à moins de 2 mm de la vérité de la vidéo, dans l'ordre d'apparition", max(errs) < 2 and ordre == sorted(ordre), f"détectés={[(round(a,1), round(b,1)) for a, b in det]} ; vérité={ver} ; écarts mm={[round(x, 2) for x in errs]} ; ordre={ordre}")
            cotes = [(("droite" if a[0] > 0 else "gauche"), ("haut" if a[1] < 0 else "bas")) for a in det]
            cotes_v = [(("droite" if a[0] > 0 else "gauche"), ("haut" if a[1] < 0 else "bas")) for a in ver]
            note("E3e côté de chaque impact (droite/gauche, haut/bas) conforme à la vidéo", cotes == cotes_v[:len(cotes)], f"{cotes}")
        await n.cap("e5_e3_video_cinq_impacts")
        # annuler puis terminer
        await p.click('#btn-defaire'); await p.wait_for_timeout(2500)
        e = await n.etat()
        note("E3f « Annuler » en direct : le 5e impact est retiré et n'est pas recompté (le trou reste visible)", len(e["tir"]["impacts"]) == 4, f"{len(e['tir']['impacts'])} impacts 2,5 s après")
        await p.click('#btn-terminer'); await p.wait_for_timeout(1000)
        r = await lire_resultat(p); t = await n.texte()
        v4 = ver[:4]
        gaff = float(re.match(r"([\d,]+)", r["groupement"]).group(1).replace(',', '.')) if r["groupement"] else None
        zones = [(10, 50), (9, 100), (8, 150), (7, 200), (6, 250), (5, 300), (4, 350), (3, 400), (2, 450), (1, 500)]
        sc = sum(points(math.hypot(x, y), zones, 0) for x, y in v4)
        cxm, cym = centre(v4)
        note("E3g résultat d'un tir en direct : pas de mention « simulé »", r["simule"] is None and "simulé" not in t.lower(), court(t, 120))
        note("E3h résultat = recalcul sur la vérité de la vidéo (4 impacts)", gaff is not None and abs(gaff - groupement(v4)) <= 2 and r["impacts"] == "4" and r["score"].startswith(str(sc)), f"groupement affiché {gaff} mm, vérité {groupement(v4):.1f} ; score affiché « {r['score']} », vérité {sc} ; écart affiché « {r['ecart']} », vérité {cxm:.1f} mm à droite, {-cym:.1f} mm en haut")
        await n.cap("e5_e3_video_resultat")
        s = await series(n)
        note("E3i la série en direct est gardée comme non simulée", len(s["series"]) == 1 and s["series"][0]["simule"] is False and s["series"][0]["reperage"] == "auto", json.dumps({k: s["series"][0][k] for k in ("simule", "reperage", "nb_impacts", "echelle_mm_px", "distance_m")}))
        await n.ouvrir("#/progression"); t = await n.texte()
        note("E3j Progression : la série en direct n'a pas l'étiquette « Tir simulé »", "Tir simulé" not in t and "4 impacts" in t, court(t, 160))
        note("E3 aucune erreur de console", not n.logs, str(n.logs)[:300])

async def main():
    noms = sys.argv[1:] or ["e1_mire", "e2_erreurs", "e3_video"]
    for nom in noms: await globals()[nom]()
    sauver("e5_resultats_" + "_".join(noms) + ".json")
asyncio.run(main())
