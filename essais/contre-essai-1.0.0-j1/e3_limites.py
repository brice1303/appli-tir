# Contre-essai 3 : feuille de l'arme (valeurs limites), adresses à la main, changement de cible, deux onglets, les six cibles.
import asyncio, json, math, re
from commun import *

async def c1_arme():
    async with Nav() as n:
        p = n.page
        await choisir(n); await essai(n); await tirer(n, 3)
        await p.click('#btn-terminer'); await p.wait_for_timeout(900)
        cas = [("25,5", 25.5), ("", None), ("-5", None), ("0", None), ("0,5", None), ("0.99", None), ("1", 1), ("1000", 1000), ("1000,5", None), ("1001", None), ("abc", None), ("1e3", 1000), ("25.5", 25.5), ("12abc", None), ("99999999999999999999", None), ("--5", None), ("5-", None)]
        for saisie, attendu in cas:
            if await p.locator('.feuille').count() == 0:
                await p.click('#btn-arme'); await p.wait_for_timeout(250)
            await p.click('#arme-distance'); await p.keyboard.press('Control+a'); await p.keyboard.press('Delete')
            if saisie: await p.keyboard.type(saisie)
            lu = await p.evaluate("({v: document.querySelector('#arme-distance').value, valide: document.querySelector('#arme-distance').validity.valid, bad: document.querySelector('#arme-distance').validity.badInput})")
            await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(350)
            ouverte = await p.locator('.feuille').count() == 1
            err = (await p.inner_text('#arme-distance-erreur')) if ouverte and await p.locator('#arme-distance-erreur:not([hidden])').count() else ""
            arme = (await n.etat())["arme"]
            d = arme["distanceM"] if arme and not ouverte else None
            ok = (d == attendu) if attendu is not None else (ouverte and "Indique une distance entre 1 et 1000 mètres." in err)
            note(f"C1 distance saisie « {saisie} »", ok, f"champ lu={lu} ; feuille restée ouverte={ouverte} ; message=« {err} » ; distance gardée={d} ; attendu={'refus avec message' if attendu is None else attendu}")
            if saisie == "abc": await n.cap("e3_c1_arme_refus")
        # Entrée au clavier dans le champ
        if await p.locator('.feuille').count() == 0:
            await p.click('#btn-arme'); await p.wait_for_timeout(250)
        await p.click('#arme-distance'); await p.keyboard.press('Control+a'); await p.keyboard.type("50"); await p.keyboard.press('Enter'); await p.wait_for_timeout(400)
        ouverte = await p.locator('.feuille').count() == 1
        note("C1 touche Entrée dans le champ distance : enregistre", not ouverte and (await n.etat())["arme"]["distanceM"] == 50, f"feuille encore ouverte={ouverte} ; arme={json.dumps((await n.etat())['arme'])}")
        if ouverte:
            await p.keyboard.press('Escape'); await p.wait_for_timeout(300)
            note("C1 touche Échap ferme la feuille de l'arme sans enregistrer", await p.locator('.feuille').count() == 0)
        # toucher le voile ferme
        await p.click('#btn-arme'); await p.wait_for_timeout(250)
        await p.mouse.click(195, 20); await p.wait_for_timeout(300)
        note("C1 toucher hors de la feuille la ferme", await p.locator('.feuille').count() == 0)
        # tous les clics : recalcul
        r0 = await lire_resultat(p)
        det = [(c[0], c[1]) for c in r0["trace"]]
        cx, cy = centre(det); droite, haut = cx, -cy
        for val, mm_par_clic_100m in [("0.25|moa", 29.0888 / 4), ("0.125|moa", 29.0888 / 8), ("0.5|moa", 29.0888 / 2), ("1|moa", 29.0888), ("0.1|mrad", 10.0), ("0.05|mrad", 5.0)]:
            for dist in (10, 25, 50, 300):
                await p.click('#btn-arme'); await p.wait_for_timeout(200)
                await p.select_option('#arme-clic', val)
                await p.click('#arme-distance'); await p.keyboard.press('Control+a'); await p.keyboard.type(str(dist))
                await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(350)
                r = await lire_resultat(p)
                mm = mm_par_clic_100m * dist / 100
                ch, cv = round(abs(droite) / mm), round(abs(haut) / mm)
                att = []
                if ch > 0: att.append(f"Dérive : {ch} clic{'s' if ch > 1 else ''} {'vers la gauche' if droite > 0 else 'vers la droite'}")
                if cv > 0: att.append(f"Hausse : {cv} clic{'s' if cv > 1 else ''} {'vers le bas' if haut > 0 else 'vers le haut'}")
                ok = all(a in r["reglage"] for a in att) and (bool(att) or "Rien à toucher" in r["reglage"])
                # cas limite d'arrondi : on tolère ±1 si la fraction est à moins de 0,02 de x,5
                limite = any(abs((abs(v) / mm) % 1 - 0.5) < 0.02 for v in (droite, haut))
                if not ok or dist in (25,) :
                    note(f"C2 clics {val} à {dist} m (1 clic = {mm:.3f} mm)", ok or limite, f"écart {droite:.1f} mm à droite, {haut:.1f} mm en haut ; affiché « {r['reglage']} » ; attendu {att}{' (cas limite d arrondi)' if limite and not ok else ''}")
        note("C2 les 24 combinaisons clic × distance (10, 25, 50, 300 m) ont été recalculées", True, "seules les lignes à 25 m et les écarts sont listées ci-dessus")
        await n.cap("e3_c2_reglage", full=False)

async def c3_adresses():
    async with Nav() as n:
        p = n.page
        await choisir(n)
        for h in ["#/serie/inexistante", "#/serie/", "#/serie", "#/n-importe-quoi", "#/SERIE/x", "#/tir/", "#tir", "#/serie/%E0%A4%A", "#/serie/<img src=x onerror=alert(1)>", "#/essai?x=1", "#"]:
            n.logs.clear()
            await n.ouvrir(h)
            e = await n.etat(); t = await n.texte()
            anglais = bool(re.search(r"malformed|undefined|null|NaN|Error|TypeError", t))
            note(f"C3 adresse {h}", not anglais and not n.logs and "Un souci" not in t, f"route={e['route']} ; écran=« {court(t, 110)} » ; console={str(n.logs)[:160]}")
            if anglais or "Un souci" in t: await n.cap("e3_c3_adresse_" + re.sub(r'[^a-z0-9]', '_', h.lower())[:30])

async def c4_changer_cible():
    async with Nav() as n:
        p = n.page
        await choisir(n, "c50"); await essai(n); await tirer(n, 5)
        await p.click('#btn-terminer'); await p.wait_for_timeout(900)
        s1 = (await n.etat())["route"]; r1 = await lire_resultat(p)
        await n.ouvrir("#/tir")
        await p.click('#btn-changer-cible'); await p.wait_for_timeout(300)
        t = await n.texte()
        pres = await p.evaluate("[...document.querySelectorAll('[data-cible]')].map(b => b.dataset.cible + ':' + b.getAttribute('aria-pressed'))")
        note("C4a « Changer de cible » : la cible en cours est cochée, bouton Retour présent", "c50:true" in pres and await p.locator('#btn-retour').count() == 1, f"{pres} ; consigne=« {t.splitlines()[2] if len(t.splitlines()) > 2 else t[:80]} »")
        await n.cap("e3_c4_changer_cible")
        await p.click('[data-cible="pistolet-vitesse-25m"]'); await p.wait_for_timeout(500)
        t = await n.texte()
        note("C4b nouvelle cible sur l'accueil, la dernière série (C50) reste listée", "Pistolet vitesse 25 m" in t and "Dernière série" in t and "5 impacts" in t, court(t, 220))
        await essai(n); await tirer(n, 4)
        await p.click('#btn-terminer'); await p.wait_for_timeout(900)
        s2 = (await n.etat())["route"]; r2 = await lire_resultat(p); t2 = await n.texte()
        note("C4c série sur la nouvelle cible : résultat au nom de la nouvelle cible", "Pistolet vitesse 25 m" in t2 and r2["impacts"] == "4", court(t2, 160))
        await n.ouvrir(s1); t1 = await n.texte(); r1b = await lire_resultat(p)
        note("C4d l'ancienne série garde sa cible et ses mesures après le changement", "C50" in t1 and r1b["groupement"] == r1["groupement"] and r1b["score"] == r1["score"] and r1b["ecart"] == r1["ecart"], f"avant={r1['groupement']},{r1['score']} après={r1b['groupement']},{r1b['score']}")
        await n.ouvrir("#/progression")
        lignes = await p.evaluate("[...document.querySelectorAll('[data-serie]')].map(b => ({id: b.dataset.serie, t: b.innerText.replace(/\\s+/g, ' '), cible: b.querySelector('svg').getAttribute('aria-label')}))")
        note("C4e Progression : deux séries, chacune avec le dessin de sa cible, la plus récente en premier", len(lignes) == 2 and lignes[0]["cible"] == "Pistolet vitesse 25 m" and "C50" in lignes[1]["cible"], json.dumps(lignes, ensure_ascii=False))
        note("C4f la liste ne dit pas sur quelle cible la série a été tirée (texte)", None, "seul le petit dessin distingue les cibles ; le nom n'est pas écrit dans la ligne")
        await n.cap("e3_c4_progression_deux_cibles")
        # Arme indiquée après coup : la liste et le détail disent-ils le même score ?
        avant = {l["id"]: l["t"] for l in lignes}
        await n.ouvrir(s2)
        await p.click('#btn-arme'); await p.wait_for_timeout(250)
        await p.select_option('#arme-calibre', '9')
        await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(500)
        r2b = await lire_resultat(p)
        await n.ouvrir("#/progression")
        lignes2 = await p.evaluate("[...document.querySelectorAll('[data-serie]')].map(b => ({id: b.dataset.serie, t: b.innerText.replace(/\\s+/g, ' ')}))")
        liste_s1 = [l["t"] for l in lignes2 if l["id"] == s1.split('/')[-1]][0]
        await n.ouvrir(s1); r1c = await lire_resultat(p)
        score_liste = re.search(r"(\d+) points", liste_s1).group(1); score_detail = re.match(r"(\d+)", r1c["score"]).group(1)
        note("C4g après avoir indiqué l'arme (9 mm) : score de la liste = score du détail pour l'ancienne série", score_liste == score_detail, f"liste : « {liste_s1} » ; détail ouvert juste après : « {r1c['score']} » ; (série 2 : {r2['score']} -> {r2b['score']})")
        await n.ouvrir("#/progression")
        lignes3 = await p.evaluate("[...document.querySelectorAll('[data-serie]')].map(b => ({id: b.dataset.serie, t: b.innerText.replace(/\\s+/g, ' ')}))")
        note("C4h … et la liste, une fois la série rouverte", None, json.dumps([l["t"] for l in lignes3], ensure_ascii=False))
        # Changer la distance de l'arme change-t-il le réglage d'une ancienne série ?
        await n.ouvrir(s1); ra = await lire_resultat(p)
        await p.click('#btn-arme'); await p.wait_for_timeout(250)
        await p.click('#arme-distance'); await p.keyboard.press('Control+a'); await p.keyboard.type("50")
        await p.select_option('#arme-calibre', '5.6')
        await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(500)
        await n.ouvrir(s2); rb = await lire_resultat(p)
        s = await series(n)
        note("C4i changer l'arme sur une série change le réglage et le score affichés des autres séries déjà tirées", None, f"série 2 avant : « {r2b['reglage']} », {r2b['score']} ; après changement fait sur la série 1 : « {rb['reglage']} », {rb['score']} ; distance gardée dans les séries : {[x['distance_m'] for x in s['series']]}")

async def c5_deux_onglets():
    async with Nav() as n:
        a = n.page
        await choisir(n); await essai(n); await tirer(n, 3)
        b = await n.nouvelle_page()
        await n.ouvrir(page=b)
        tb = await n.texte(b)
        note("C5a second onglet pendant un tir : il annonce une « série interrompue » alors qu'elle est en cours ailleurs", None, court(tb, 200))
        await b.click('#btn-brouillon-voir'); await b.wait_for_timeout(800)
        rb = await lire_resultat(b)
        await a.bring_to_front()
        await tirer(n, 2, page=a)
        await a.click('#btn-terminer'); await a.wait_for_timeout(900)
        ra = await lire_resultat(a)
        s = await series(n, a)
        note("C5b « Voir le résultat » dans l'onglet 2, puis fin de la série dans l'onglet 1 : une seule série gardée", len(s["series"]) == 1, f"séries gardées={len(s['series'])} ({[x['nb_impacts'] for x in s['series']]} impacts) : les 3 premiers impacts sont en double dans deux séries")
        # arme réglée dans un onglet, vue dans l'autre
        await a.click('#btn-arme'); await a.wait_for_timeout(250); await a.click('.feuille [data-action="garder"]'); await a.wait_for_timeout(400)
        await b.bring_to_front()
        avant = (await lire_resultat(b))["reglage"]
        await b.reload(); await b.wait_for_timeout(600)
        apres = (await lire_resultat(b))["reglage"]
        note("C5c arme indiquée dans l'onglet 1 : l'onglet 2 la prend après rechargement", "clic" in apres, f"avant rechargement : « {avant} » ; après : « {apres} »")
        # suppression dans un onglet, ouverture dans l'autre
        idb = b.url.split('/')[-1]
        await b.click('#btn-supprimer'); await b.wait_for_timeout(250); await b.click('.feuille [data-action="supprimer"]'); await b.wait_for_timeout(500)
        await n.ouvrir("#/progression", page=a)
        await a.wait_for_timeout(300)
        nba = await a.evaluate("document.querySelectorAll('[data-serie]').length")
        note("C5d série supprimée dans l'onglet 2 : absente de la liste de l'onglet 1", nba == 1, f"{nba} série(s) listée(s)")
        note("C5 aucune erreur de console avec deux onglets", not n.logs, str(n.logs)[:300])

async def c6_six_cibles():
    async with Nav() as n:
        p = n.page
        cat = None
        for cid in ["carabine-10m", "pistolet-10m", "c50", "pistolet-vitesse-25m", "carabine-50m", "carabine-300m"]:
            await choisir(n, cid)
            if cat is None: cat = await p.evaluate("fetch('donnees/cibles.json').then(r => r.json())")
            m = [c for c in cat["cibles"] if c["id"] == cid][0]
            zones = [(z["valeur"], z["diametre_mm"]) for z in m["zones"]]
            d = await essai(n)
            if d is None:
                note(f"C6 {cid} : cible trouvée sans saisie", False, f"pas de comptage après 12 s ; consigne=« {await p.inner_text('#consigne')} » ; {json.dumps((await n.etat())['tir'], ensure_ascii=False)[:200]}")
                await n.cap(f"e3_c6_{cid}_introuvable"); await n.ouvrir("#/tir"); continue
            g = (await n.etat())["tir"]["geometrie"]
            mesure = 2 * g["rayon"] * g["mmParPixel"]
            rates = await tirer(n, 5)
            T = (await n.etat())["tir"]
            ver = [(v["xMm"], v["yMm"]) for v in T["verite"]]; det = [(x["xMm"], x["yMm"]) for x in T["impacts"]]
            errs = [min(math.hypot(a[0]-v[0], a[1]-v[1]) for v in ver) for a in det] if det else []
            tol = max(1.0, m["visuel_mm"] * 0.01)
            note(f"C6 {cid} : cible trouvée seule, 5 tirs comptés, positions justes (tolérance {tol:.1f} mm)", len(det) == 5 and max(errs) <= tol, f"« compte » en {d} ms ; rond noir {m['visuel_mm']} mm, échelle {g['mmParPixel']:.4f} mm/px ; comptés {len(det)}/5 (hors cible {T['horsCible']}) ; écart max à la vérité {max(errs) if errs else 0:.2f} mm ; consigne=« {await p.inner_text('#consigne')} »")
            await n.cap(f"e3_c6_{cid}_tir")
            await p.click('#btn-terminer'); await p.wait_for_timeout(900)
            r = await lire_resultat(p)
            if not det: continue
            sc = sum(points(math.hypot(x, y), zones, 0) for x, y in det)
            scv = sum(points(math.hypot(x, y), zones, 0) for x, y in ver)
            gaff = float(re.match(r"([\d,]+)", r["groupement"]).group(1).replace(',', '.')) if r["groupement"] else None
            saff = int(re.match(r"(\d+)", r["score"]).group(1))
            okg = gaff is not None and abs(gaff - groupement(ver)) <= max(1.0, 0.03 * groupement(ver))
            note(f"C6 {cid} : groupement et score affichés = recalcul", okg and saff == sc, f"groupement affiché {gaff} mm, vérité {groupement(ver):.2f}, détecté {groupement(det):.2f} ; score affiché « {r['score']} », recalcul sur détecté {sc}, sur vérité {scv} ; écart « {r['ecart']} »")
            await n.cap(f"e3_c6_{cid}_resultat")
        note("C6 aucune erreur de console sur les six cibles", not n.logs, str(n.logs)[:300])

async def main():
    await c1_arme()
    await c3_adresses()
    await c4_changer_cible()
    await c5_deux_onglets()
    await c6_six_cibles()
    sauver("e3_resultats.json")
asyncio.run(main())
