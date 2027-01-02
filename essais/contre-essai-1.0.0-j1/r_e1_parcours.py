# Contre-essai 1 : parcours complet par cible, recalcul indépendant des mesures.
import asyncio, json, math, re, sys
from r_commun import *
from outils import *

ZONES_C50 = [(10, 50), (9, 100), (8, 150), (7, 200), (6, 250), (5, 300), (4, 350), (3, 400), (2, 450), (1, 500)]
MOUCHE_C50 = 25
R = []   # résultats
def note(code, ok, detail=""):
    R.append({"code": code, "ok": bool(ok), "detail": detail})
    print(("OK   " if ok else "ECHEC"), code, "|", detail)

def points(dist, zones, calibre=0.0):
    bord = max(0.0, dist - calibre / 2)
    p = 0
    for v, d in zones:
        if bord <= d / 2 and v > p: p = v
    return p

async def attendre_compte(n, page, maxi=12000):
    t = 0
    while t < maxi:
        e = await n.etat(page)
        if e and e.get("tir") and e["tir"].get("etat") == "compte": return t
        await page.wait_for_timeout(100); t += 100
    return None

async def tirer(n, page, combien, attente=3000):
    """Touche « Tirer un coup » et attend que le compteur monte. Rend le nombre de tirs non comptés."""
    rates = 0
    for i in range(combien):
        avant = len((await n.etat(page))["tir"]["impacts"])
        await page.click('#btn-coup')
        t = 0
        while t < attente:
            await page.wait_for_timeout(100); t += 100
            if len((await n.etat(page))["tir"]["impacts"]) > avant: break
        else:
            rates += 1
        if t < 800: await page.wait_for_timeout(800 - t)
    return rates

async def lire_resultat(page):
    return await page.evaluate("""() => {
      const t = (s) => { const el = document.querySelector(s); return el ? el.innerText.replace(/\\s+/g, ' ').trim() : null; };
      return { titre: t('h1'), simule: t('#bandeau-simule'), groupement: t('#val-groupement'), impacts: t('#val-impacts'), score: t('#val-score'),
               mouches: t('#val-mouches'), ecart: t('#val-ecart'), reglage: t('#reglage'),
               trace: [...document.querySelectorAll('#trace svg circle[cx]')].map(c => [parseFloat(c.getAttribute('cx')), parseFloat(c.getAttribute('cy')), parseFloat(c.getAttribute('r'))]),
               viewBox: document.querySelector('#trace svg') ? document.querySelector('#trace svg').getAttribute('viewBox') : null };
    }""")

def attendu(pts, zones, calibre=0.0, mouche=0.0):
    g = groupement(pts) if len(pts) >= 2 else None
    cx, cy = centre(pts)
    sc = sum(points(math.hypot(x, y), zones, calibre) for x, y in pts)
    mo = sum(1 for x, y in pts if mouche and max(0, math.hypot(x, y) - calibre / 2) <= mouche / 2)
    return {"groupement": g, "droite": cx, "haut": -cy, "score": sc, "mouches": mo}

def phrase_ecart(droite, haut):
    def mm(v):
        v = abs(v)
        return (f"{v:.1f}".replace('.', ',').replace(',0', '') if v < 9.95 else str(int(round(v))))
    m = []
    if abs(droite) >= 0.5: m.append(f"{mm(droite)} mm à {'droite' if droite > 0 else 'gauche'}")
    if abs(haut) >= 0.5: m.append(f"{mm(haut)} mm en {'haut' if haut > 0 else 'bas'}")
    return " et ".join(m) if m else "au centre"

async def main():
    async with Nav() as n:
        p = n.page
        cat = None
        # ---------- 1. Première ouverture ----------
        await n.ouvrir()
        e = await n.etat()
        note("1.1 première ouverture mène au choix de cible", e["route"] == "#/cible" and e["cible"] is None, p.url)
        ids = await p.evaluate("[...document.querySelectorAll('[data-cible]')].map(b => b.dataset.cible)")
        note("1.2 six cibles proposées", ids == ["carabine-10m", "pistolet-10m", "c50", "pistolet-vitesse-25m", "carabine-50m", "carabine-300m"], str(ids))
        cat = await p.evaluate("fetch('donnees/cibles.json').then(r => r.json())")
        c50 = [c for c in cat["cibles"] if c["id"] == "c50"][0]
        zc = sorted([(z["valeur"], z["diametre_mm"]) for z in c50["zones"]], reverse=True)
        note("1.3 C50 du catalogue = cahier des charges (zones 50…500 mm, mouche 25 mm)", zc == ZONES_C50 and c50["mouche_mm"] == MOUCHE_C50, f"zones={zc} mouche={c50['mouche_mm']} visuel={c50['visuel_mm']}")
        # adresses à la main sans cible
        for h in ["#/essai", "#/direct", "#/tir", "#/progression", "#/serie/abc"]:
            await n.ouvrir(h)
            e = await n.etat()
            print("   sans cible,", h, "->", e["route"], "|", (await n.texte()).split("\n")[0])
        await n.ouvrir("#/essai")
        note("1.4 #/essai sans cible choisie renvoie au choix de cible", (await n.etat())["route"] == "#/cible", (await n.etat())["route"])
        await n.ouvrir("#/direct")
        note("1.5 #/direct sans cible choisie renvoie au choix de cible", (await n.etat())["route"] == "#/cible", (await n.etat())["route"])
        await n.ouvrir()
        await p.click('[data-cible="c50"]'); await p.wait_for_timeout(400)
        e = await n.etat()
        note("1.6 choix de la cible mène à l'accueil", e["route"] == "#/tir" and e["cible"] == "c50", json.dumps(e, ensure_ascii=False))
        await p.reload(); await p.wait_for_timeout(600)
        e = await n.etat()
        note("1.7 la cible est gardée après rechargement", e["route"] == "#/tir" and e["cible"] == "c50", json.dumps(e, ensure_ascii=False))
        # ---------- 2. Accueil ----------
        t = await n.texte()
        note("2.1 accueil : cible, Tirer en direct, Essayer sans caméra", all(s in t for s in ["Pistolet précision 25 m et 50 m (C50)", "Tirer en direct", "Essayer sans caméra", "Changer de cible"]), t.replace("\n", " | ")[:200])
        note("2.2 l'essai est annoncé comme simulé dès l'accueil", "simule" in t.lower(), "texte : « L'essai sans caméra simule une cible et des tirs… »")
        note("2.3 pas de « Dernière série » tant qu'il n'y en a pas", "Dernière série" not in t)
        # ---------- 3. Tir simulé C50, graine 7 ----------
        await p.click('#btn-essai')
        await p.wait_for_timeout(150)
        dis0 = await p.evaluate("[document.querySelector('#btn-coup').disabled, document.querySelector('#btn-terminer').disabled]")
        d = await attendre_compte(n, p)
        note("3.1 cible trouvée sans saisie, comptage démarré seul", d is not None, f"« compte » atteint en {d} ms ; boutons désactivés avant : {dis0}")
        note("3.2 consigne « Tire quand tu veux. »", (await p.inner_text('#consigne')) == "Tire quand tu veux.", await p.inner_text('#consigne'))
        e = await n.etat(); g = e["tir"]["geometrie"]
        note("3.3 centre et échelle trouvés (simulateur : centre 252;232)", abs(g["x"] - 252) < 2 and abs(g["y"] - 232) < 2, f"x={g['x']:.1f} y={g['y']:.1f} rayon={g['rayon']:.1f}px mm/px={g['mmParPixel']:.4f} -> rond noir mesuré {2*g['rayon']*g['mmParPixel']:.1f} mm")
        rates = await tirer(n, p, 5)
        e = await n.etat(); T = e["tir"]
        note("3.4 cinq tirs simulés -> cinq impacts comptés", len(T["impacts"]) == 5 and rates == 0, f"impacts={len(T['impacts'])} vérité={len(T['verite'])} non comptés={rates}")
        errs = [math.hypot(a["xMm"] - b["xMm"], a["yMm"] - b["yMm"]) for a, b in zip(T["impacts"], T["verite"])]
        note("3.5 position des impacts à moins de 2 mm de la vérité simulée", max(errs) < 2, "écarts mm : " + ", ".join(f"{x:.2f}" for x in errs))
        note("3.6 compteur et pluriel", (await p.inner_text('#nombre')) == "5" and (await p.inner_text('#mot')) == "impacts")
        await n.cap("e1_03_cinq_impacts")
        # Annuler
        await p.click('#btn-defaire'); await p.wait_for_timeout(300)
        e = await n.etat()
        note("3.7 « Annuler » retire le dernier impact", len(e["tir"]["impacts"]) == 4 and [m["n"] for m in e["tir"]["impacts"]] == [1, 2, 3, 4], f"{len(e['tir']['impacts'])} impacts, compteur {await p.inner_text('#nombre')} {await p.inner_text('#mot')}")
        await p.wait_for_timeout(4000)
        e = await n.etat()
        note("3.8 l'impact annulé n'est pas recompté (le trou reste à l'image)", len(e["tir"]["impacts"]) == 4, f"après 4 s : {len(e['tir']['impacts'])} impacts")
        rates = await tirer(n, p, 1)
        e = await n.etat(); T = e["tir"]
        note("3.9 un tir après annulation est compté et numéroté 5", len(T["impacts"]) == 5 and T["impacts"][-1]["n"] == 5, f"n={[m['n'] for m in T['impacts']]} dernier=({T['impacts'][-1]['xMm']:.1f};{T['impacts'][-1]['yMm']:.1f}) vérité 6e=({T['verite'][-1]['xMm']:.1f};{T['verite'][-1]['yMm']:.1f})")
        # vérité retenue = tous sauf le 5e (annulé)
        ver = [(v["xMm"], v["yMm"]) for i, v in enumerate(T["verite"]) if i != 4]
        det = [(m["xMm"], m["yMm"]) for m in T["impacts"]]
        # image vue pendant le tir : position des pastilles par rapport au cercle vert
        await n.cap("e1_04_avant_terminer")
        await p.click('#btn-terminer'); await p.wait_for_timeout(900)
        e = await n.etat()
        note("3.10 « Terminer » ouvre le résultat", e["route"].startswith("#/serie/") and e["tir"] is None, e["route"])
        serie1 = e["route"]
        r = await lire_resultat(p)
        print("   résultat lu :", json.dumps(r, ensure_ascii=False))
        av, ad = attendu(ver, ZONES_C50, 0, MOUCHE_C50), attendu(det, ZONES_C50, 0, MOUCHE_C50)
        print("   attendu (vérité) :", av); print("   attendu (détecté) :", ad)
        gaff = float(re.match(r"([\d,]+)", r["groupement"]).group(1).replace(',', '.'))
        note("5.1 groupement affiché = plus grand écart recalculé (vérité, à 2 mm près)", abs(gaff - av["groupement"]) <= 2, f"affiché {gaff} mm ; vérité {av['groupement']:.2f} ; détecté {ad['groupement']:.2f}")
        note("5.2 groupement affiché = arrondi du calcul sur les impacts détectés", abs(gaff - ad["groupement"]) <= 0.5, f"affiché {gaff} ; calcul {ad['groupement']:.2f}")
        note("5.3 nombre d'impacts", r["impacts"] == "5", r["impacts"])
        saff = int(re.match(r"(\d+)", r["score"]).group(1))
        note("5.4 score (sans calibre, au centre du trou) recalculé", saff == ad["score"] and "sur 50" in r["score"], f"affiché « {r['score']} » ; calcul détecté {ad['score']} ; calcul vérité {av['score']} ; mention « {r['mouches']} »")
        note("5.5 phrase du centre du groupement", r["ecart"] == phrase_ecart(ad["droite"], ad["haut"]), f"affiché « {r['ecart']} » ; attendu « {phrase_ecart(ad['droite'], ad['haut'])} » ; vérité « {phrase_ecart(av['droite'], av['haut'])} »")
        note("5.6 mention « Tir simulé : ce n'est pas un résultat de stand »", r["simule"] is not None and "Tir simulé : ce n'est pas un résultat de stand" in r["simule"], str(r["simule"]))
        note("5.7 l'arme n'a pas été demandée avant le résultat", (await n.etat())["arme"] is None and "Indique ton arme" in r["reglage"], r["reglage"])
        # tracé : mêmes positions que les impacts (x à droite, y vers le bas)
        tr = r["trace"]
        ok = len(tr) == 5 and all(abs(c[0] - m[0]) < 0.02 and abs(c[1] - m[1]) < 0.02 for c, m in zip(tr, det))
        note("5.8 tracé : chaque pastille est à la position de l'impact (droite/gauche, haut/bas)", ok, f"tracé={[(c[0], c[1]) for c in tr]}")
        await n.cap("e1_05_resultat")
        # ---------- Arme : 1/4 MOA à 25 m, .22 ----------
        await p.click('#btn-arme'); await p.wait_for_timeout(300)
        ft = await p.inner_text('.feuille')
        print("   feuille arme :", ft.replace("\n", " | "))
        champs = await p.evaluate("({clic: document.querySelector('#arme-clic').value, d: document.querySelector('#arme-distance').value, cal: document.querySelector('#arme-calibre').value, opts: [...document.querySelectorAll('#arme-clic option')].map(o => o.value + '=' + o.textContent), cals: [...document.querySelectorAll('#arme-calibre option')].map(o => o.value + '=' + o.textContent)})")
        print("   champs :", json.dumps(champs, ensure_ascii=False))
        note("5.9 feuille de l'arme : valeurs proposées par défaut (1/4 MOA, 25 m pour la C50)", champs["clic"] == "0.25|moa" and champs["d"] == "25", json.dumps({k: champs[k] for k in ("clic", "d", "cal")}))
        await n.cap("e1_06_feuille_arme")
        await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(600)
        r = await lire_resultat(p)
        print("   résultat avec arme :", json.dumps(r, ensure_ascii=False))
        clic_mm = 1.818
        ch, cv = round(abs(ad["droite"]) / clic_mm), round(abs(ad["haut"]) / clic_mm)
        chv, cvv = round(abs(av["droite"]) / clic_mm), round(abs(av["haut"]) / clic_mm)
        sens_h = "vers la gauche" if ad["droite"] > 0 else "vers la droite"
        sens_v = "vers le bas" if ad["haut"] > 0 else "vers le haut"
        att = f"Dérive : {ch} clic{'s' if ch > 1 else ''} {sens_h}"
        att2 = f"Hausse : {cv} clic{'s' if cv > 1 else ''} {sens_v}"
        note("5.10 réglage en clics 1/4 MOA à 25 m (1 clic = 1,818 mm), sens en toutes lettres", att in r["reglage"] and att2 in r["reglage"], f"affiché « {r['reglage']} » ; attendu « {att} » et « {att2} » ; d'après la vérité : {chv} et {cvv} clics")
        ad2 = attendu(det, ZONES_C50, 5.6, MOUCHE_C50)
        saff = int(re.match(r"(\d+)", r["score"]).group(1))
        note("5.11 score avec calibre .22 (bord du trou = centre moins 2,8 mm)", saff == ad2["score"], f"affiché « {r['score']} » « {r['mouches']} » ; calcul {ad2['score']} (mouches {ad2['mouches']})")
        await n.cap("e1_07_resultat_arme")
        e = await n.etat()
        note("5.12 l'arme est gardée", e["arme"] == {"clicValeur": 0.25, "clicUnite": "moa", "distanceM": 25, "calibreMm": 5.6}, json.dumps(e["arme"]))
        # 0,1 mrad
        await p.click('#btn-arme'); await p.wait_for_timeout(300)
        await p.select_option('#arme-clic', '0.1|mrad')
        await p.click('.feuille [data-action="garder"]'); await p.wait_for_timeout(600)
        r = await lire_resultat(p)
        ch, cv = round(abs(ad["droite"]) / 2.5), round(abs(ad["haut"]) / 2.5)
        att = f"Dérive : {ch} clic{'s' if ch > 1 else ''} {sens_h}"; att2 = f"Hausse : {cv} clic{'s' if cv > 1 else ''} {sens_v}"
        note("5.13 réglage en clics 0,1 mrad à 25 m (1 clic = 2,5 mm)", att in r["reglage"] and att2 in r["reglage"], f"affiché « {r['reglage']} » ; attendu « {att} » et « {att2} »")
        # ---------- 6. Progression ----------
        await p.click('nav a[href="#/progression"]'); await p.wait_for_timeout(500)
        t = await n.texte()
        print("   progression :", t.replace("\n", " | "))
        nb = await p.evaluate("document.querySelectorAll('[data-serie]').length")
        note("6.1 la série est listée dans Progression", nb == 1 and "1 série gardée" in t, t.replace("\n", " | ")[:200])
        await n.cap("e1_08_progression")
        await p.click('[data-serie]'); await p.wait_for_timeout(500)
        note("6.2 la série se rouvre depuis la liste", (await n.etat())["route"] == serie1, (await n.etat())["route"])
        # accueil : dernière série
        await p.click('nav a[href="#/tir"]'); await p.wait_for_timeout(500)
        t = await n.texte()
        note("2.4 l'accueil montre la dernière série", "Dernière série" in t and "5 impacts" in t, t.replace("\n", " | ")[:300])
        await n.cap("e1_09_accueil_derniere_serie")
        # rechargement : série toujours là (IndexedDB)
        await p.reload(); await p.wait_for_timeout(600)
        await n.ouvrir("#/progression")
        nb = await p.evaluate("document.querySelectorAll('[data-serie]').length")
        note("6.3 la série est toujours là après rechargement", nb == 1)
        bases = await p.evaluate("indexedDB.databases ? indexedDB.databases() : null")
        ls = await p.evaluate("({ls: Object.keys(localStorage), ss: Object.keys(sessionStorage), cookies: document.cookie})")
        note("6.4 stockage dans IndexedDB", bool(bases) and len(bases) >= 1, f"bases={bases} localStorage={ls}")
        # suppression avec confirmation
        await p.click('[data-serie]'); await p.wait_for_timeout(500)
        await p.click('#btn-supprimer'); await p.wait_for_timeout(300)
        ft = await p.inner_text('.feuille')
        note("6.5 suppression : confirmation demandée", "Supprimer cette série ?" in ft, ft.replace("\n", " | "))
        await n.cap("e1_10_confirmer_suppression")
        await p.click('.feuille [data-action="fermer"]'); await p.wait_for_timeout(300)
        note("6.6 « Garder la série » ne supprime rien", (await n.etat())["route"] == serie1 and await p.locator('.feuille').count() == 0)
        await p.click('#btn-supprimer'); await p.wait_for_timeout(300)
        await p.click('.feuille [data-action="supprimer"]'); await p.wait_for_timeout(600)
        t = await n.texte()
        note("6.7 série supprimée, retour à la liste avec un message", (await n.etat())["route"] == "#/progression" and "Série supprimée." in t and "Aucune série" in t, t.replace("\n", " | ")[:200])
        await p.go_back(); await p.wait_for_timeout(600)
        t = await n.texte()
        note("6.8 retour arrière après suppression : message clair, pas d'erreur", "Cette série n'existe plus." in t and "Voir mes séries" in t, f"{(await n.etat())['route']} : {t.replace(chr(10), ' | ')[:160]}")
        await n.cap("e1_11_retour_apres_suppression")
        # ---------- 9. Onglets ----------
        for h, mot in [("#/materiel", "Matériel"), ("#/minuteur", "Minuteur")]:
            await p.click(f'nav a[href="{h}"]'); await p.wait_for_timeout(300)
            t = await n.texte()
            note(f"9 onglet {mot} : dit qu'il n'est pas construit", "Pas encore construit dans cette version." in t, t.replace("\n", " | ")[:200])
            await n.cap("e1_12_" + mot.lower().replace("é", "e"))
        tabs = await p.evaluate("[...document.querySelectorAll('nav.onglets a')].map(a => a.innerText.trim())")
        note("9 quatre onglets : Tir, Progression, Matériel, Minuteur", tabs == ["Tir", "Progression", "Matériel", "Minuteur"], str(tabs))
        externes = [u for u in n.reqs if not u.startswith("http://localhost:8090/")]
        note("10 aucune requête vers un autre site pendant tout le parcours", not externes, f"{len(n.reqs)} requêtes, externes : {externes}")
        autres = [u for u in set(n.reqs)]
        print("   requêtes distinctes :", sorted(set(u.replace('http://localhost:8090/app/', '') for u in autres)))
        note("0 aucune erreur dans la console pendant le parcours", not n.logs, str(n.logs)[:400])
    json.dump(R, open(DOSSIER + "r_e1_resultats.json", "w"), ensure_ascii=False, indent=1)
    print(f"\n{sum(1 for x in R if x['ok'])} réussis / {len(R)}")
asyncio.run(main())
