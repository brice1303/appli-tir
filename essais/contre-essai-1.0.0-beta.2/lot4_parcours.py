# Lot 4 : parcours complet à l'adresse réelle, écran 390 × 844.
import traceback
from outils import *

L = "lot 4"
ZONES_C50 = [(10, 50), (9, 100), (8, 150), (7, 200), (6, 250), (5, 300), (4, 350), (3, 400), (2, 450), (1, 500)]

def pts(dist, calibre=0.0):
    bord = max(0.0, dist - calibre / 2)
    return max([v for v, d in ZONES_C50 if bord <= d / 2] or [0])

def groupement(P):
    return max(math.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(P) for b in P[i + 1:])

async def main():
    async with Nav(390, 844) as n:
        p = n.page
        debords = {}
        async def mesurer(nom):
            d = await debord(p); debords[nom] = d; return d

        # 1. première ouverture
        await n.ouvrir()
        e = await n.etat()
        cibles = await p.evaluate("[...document.querySelectorAll('[data-cible]')].map(b => b.dataset.cible)")
        onglets_vus = await p.evaluate("!!document.querySelector('nav.onglets')")
        await mesurer("choix de la cible")
        c1 = await n.cap("lot4_01_premiere_ouverture")
        note(L, "1. Première ouverture : l'appli demande de choisir une cible, sans autre question", e["route"] == "#/cible" and len(cibles) == 6, f"route {e['route']} ; titre « {await p.title()} » ; cibles proposées : {cibles}", c1)

        # 2. choisir une cible
        await p.click('[data-cible="c50"]'); await p.wait_for_timeout(500)
        e = await n.etat()
        nomc = await p.evaluate("document.querySelector('#nom-cible') && document.querySelector('#nom-cible').innerText")
        await mesurer("accueil")
        note(L, "2. Choisir une cible (C50) : elle s'affiche sur l'accueil", e["route"] == "#/tir" and e["cible"] == "c50", f"route {e['route']} ; cible « {nomc} » ; boutons : {await p.evaluate('[...document.querySelectorAll(String.fromCharCode(35)+`appli main button`)].map(b => b.innerText.trim())')}")

        # 3. essai sans caméra
        t = await essai(n)
        e = await n.etat()
        if t is None:
            note(L, "3. « Essayer sans caméra » : cible trouvée seule", False, f"état : {e['tir'] and e['tir']['etat']} / {e['tir'] and e['tir']['raison']}"); raise RuntimeError("cible non trouvée")
        note(L, "3. « Essayer sans caméra » : cible trouvée seule, comptage prêt", True, f"prêt en {t / 1000:.1f} s ; consigne « {await p.evaluate('document.querySelector(`#consigne`).innerText')} » ; bandeau « {await p.evaluate('document.querySelector(`#bandeau`).innerText')} »")

        # 4. cinq tirs
        rates = await tirer(n, 5)
        await p.wait_for_timeout(1500)
        e = await n.etat()
        imp, ver = e["tir"]["impacts"], e["tir"]["verite"]
        ecarts = [math.hypot(i["xMm"] - v["xMm"], i["yMm"] - v["yMm"]) for i, v in zip(imp, ver)] if len(imp) == len(ver) else []
        compteur = await p.evaluate("document.querySelector('#nombre').innerText + ' ' + document.querySelector('#mot').innerText")
        await mesurer("tir, 5 impacts")
        c2 = await n.cap("lot4_02_cinq_impacts")
        note(L, "4. Cinq tirs simulés : 5 impacts comptés, chacun à moins de 2 mm du tir simulé", len(imp) == 5 and len(ver) == 5 and max(ecarts) < 2, f"compteur « {compteur} » ; {len(ver)} tirs partis, {len(imp)} impacts ; écart maximal {max(ecarts) if ecarts else float('nan'):.2f} mm ; tirs sans impact vu : {rates}", c2)

        # 5. terminer, résultat
        await p.click('#btn-terminer'); await p.wait_for_function("location.hash.startsWith('#/serie/')"); await p.wait_for_timeout(600)
        serie_h = await p.evaluate("location.hash")
        r = await lire_resultat(p)
        P = [(i["xMm"], i["yMm"]) for i in imp]; V = [(v["xMm"], v["yMm"]) for v in ver]
        g_app, g_vrai = groupement(P), groupement(V)
        s0 = sum(pts(math.hypot(*q)) for q in P)
        g_aff = float(re.search(r"([\d,]+)", r["groupement"]).group(1).replace(",", "."))
        s_aff = re.search(r"(\d+)\s*sur\s*(\d+)", r["score"])
        await mesurer("résultat sans arme")
        c3 = await n.cap("lot4_03_resultat", full=True)
        note(L, "5a. Terminer : résultat affiché, groupement égal à mon calcul (à 2 mm près du tir simulé)", abs(g_aff - g_vrai) <= 2 and abs(g_aff - g_app) <= 0.6 and r["impacts"] == "5", f"affiché : {r['groupement']} ; mon calcul sur les impacts vus : {g_app:.1f} mm ; sur les tirs simulés : {g_vrai:.1f} mm ; impacts : {r['impacts']} ; centre : {r['ecart']} ; bandeau : « {r['simule']} »", c3)
        note(L, "5b. Score estimé égal à mon calcul (sans calibre, au centre du trou)", bool(s_aff) and int(s_aff.group(1)) == s0 and int(s_aff.group(2)) == 50, f"affiché : {r['score']} ({r['mouches']}) ; mon calcul : {s0} sur 50")
        note(L, "5c. Sans arme, pas de clics annoncés : l'appli demande l'arme", "Indique ton arme" in (r["reglage"] or "") and "clic" in r["reglage"], f"« {r['reglage']} »")

        # 6. renseigner l'arme
        await p.click('#btn-arme'); await p.wait_for_selector('.feuille #arme-distance')
        propose = await p.evaluate("({ distance: document.querySelector('#arme-distance').value, clic: document.querySelector('#arme-clic').selectedOptions[0].innerText, calibre: document.querySelector('#arme-calibre').selectedOptions[0].innerText })")
        await mesurer("feuille de l'arme")
        await p.fill('#arme-distance', '0'); await p.click('.feuille button[type=submit]'); await p.wait_for_timeout(300)
        refus = await p.evaluate("document.querySelector('#arme-distance-erreur').hidden ? null : document.querySelector('#arme-distance-erreur').innerText")
        await p.select_option('#arme-clic', '0.25|moa'); await p.fill('#arme-distance', '25'); await p.select_option('#arme-calibre', '9')
        await p.click('.feuille button[type=submit]'); await p.wait_for_timeout(700)
        r2 = await lire_resultat(p)
        mx, my = sum(q[0] for q in P) / 5, sum(q[1] for q in P) / 5
        mmclic = 0.25 * 25 * 1000 * math.tan(math.radians(1 / 60))
        ch, cv = round(abs(mx) / mmclic), round(abs(my) / mmclic)
        attendu_h = f"{ch} clic{'s' if ch > 1 else ''} vers la {'gauche' if mx > 0 else 'droite'}" if ch else None
        attendu_v = f"{cv} clic{'s' if cv > 1 else ''} vers le {'bas' if my < 0 else 'haut'}" if cv else None
        s9 = sum(pts(math.hypot(*q), 9) for q in P)
        s_aff2 = re.search(r"(\d+)\s*sur\s*(\d+)", r2["score"])
        await mesurer("résultat avec arme")
        c4 = await n.cap("lot4_04_reglage_en_clics", full=True)
        ok = (attendu_h is None or attendu_h in r2["reglage"]) and (attendu_v is None or attendu_v in r2["reglage"]) and "25 m" in (r2["calcule"] or "")
        note(L, "6a. Arme renseignée (1/4 de minute, 25 m, 9 mm) : réglage en clics affiché, égal à mon calcul", ok, f"affiché : « {r2['reglage']} » ; mon calcul : dérive {attendu_h}, hausse {attendu_v} (centre à {mx:+.1f} mm à droite, {-my:+.1f} mm en haut ; 1 clic = {mmclic:.2f} mm) ; feuille proposée au départ : {propose} ; distance 0 refusée : « {refus} »", c4)
        note(L, "6b. Score recalculé avec le calibre 9 mm, égal à mon calcul", bool(s_aff2) and int(s_aff2.group(1)) == s9, f"affiché : {r2['score']} ; mon calcul : {s9} sur 50")

        # 7. onglet Progression
        await p.click('nav.onglets a[href="#/progression"]'); await p.wait_for_timeout(600)
        lignes = await p.evaluate("[...document.querySelectorAll('#liste-series [data-serie]')].map(b => ({ id: b.dataset.serie, texte: b.innerText.replace(/\\s+/g, ' ').trim() }))")
        await mesurer("Progression")
        c5 = await n.cap("lot4_05_progression")
        note(L, "7. Onglet Progression : la série y est", len(lignes) == 1 and ("#/serie/" + lignes[0]["id"]) == serie_h or (len(lignes) == 1 and lignes[0]["id"] in serie_h), f"{len(lignes)} série : {lignes} ; titre « {await p.title()} »", c5)

        # 8. recharger la page
        await p.reload(); await p.wait_for_function("window.tir && document.querySelector('#appli').children.length > 0"); await p.wait_for_timeout(800)
        lignes2 = await p.evaluate("[...document.querySelectorAll('#liste-series [data-serie]')].map(b => ({ id: b.dataset.serie, texte: b.innerText.replace(/\\s+/g, ' ').trim() }))")
        await p.click('#liste-series [data-serie]'); await p.wait_for_function("location.hash.startsWith('#/serie/')"); await p.wait_for_timeout(600)
        r3 = await lire_resultat(p)
        note(L, "8. Page rechargée : la série est toujours là, à l'identique (liste et détail)", lignes2 == lignes and r3 == r2, f"liste : {lignes2} ; détail : groupement {r3['groupement']}, score {r3['score']}, {r3['calcule']}")

        # 9. supprimer la série, avec confirmation
        await p.click('#btn-supprimer'); await p.wait_for_selector('.feuille')
        conf = await p.evaluate("document.querySelector('.feuille').innerText.replace(/\\s+/g, ' ').trim()")
        await mesurer("feuille de suppression")
        await p.click('.feuille [data-action="fermer"]'); await p.wait_for_timeout(400)
        encore = await p.evaluate("location.hash") == serie_h and (await lire_resultat(p))["impacts"] == "5"
        await p.click('#btn-supprimer'); await p.wait_for_selector('.feuille')
        await p.click('.feuille [data-action="supprimer"]'); await p.wait_for_timeout(800)
        route_apres = await p.evaluate("location.hash")
        vide = await p.evaluate("document.querySelector('#appli main').innerText.replace(/\\s+/g, ' ').trim()")
        await p.reload(); await p.wait_for_function("window.tir && document.querySelector('#appli').children.length > 0"); await p.wait_for_timeout(800)
        reste = await p.evaluate("document.querySelectorAll('#liste-series [data-serie]').length")
        await p.evaluate(f"location.hash = '{serie_h}'"); await p.wait_for_timeout(600)
        fantome = await p.evaluate("document.querySelector('#appli main').innerText.replace(/\\s+/g, ' ').trim()")
        note(L, "9. Supprimer la série : confirmation demandée ; « Garder la série » ne supprime rien ; « Supprimer » l'efface, même après rechargement", encore and reste == 0 and "n'existe plus" in fantome and "Supprimer" in conf,
             f"feuille : « {conf} » ; après « Garder » : série toujours là = {encore} ; après « Supprimer » : route {route_apres}, écran « {vide[:90]} » ; après rechargement : {reste} série ; son adresse donne « {fantome[:60]} »")

        # 10. rechargement hors ligne après une première visite
        await p.evaluate("location.hash = '#/tir'"); await p.wait_for_timeout(300)
        await p.evaluate("navigator.serviceWorker.ready.then(() => 1)")
        await p.wait_for_timeout(1500)
        caches_ = await p.evaluate("(async () => { const k = await caches.keys(); const out = {}; for (const c of k) out[c] = (await (await caches.open(c)).keys()).length; return out; })()")
        avant_err = len(n.logs)
        await n.ctx.set_offline(True)
        try:
            await p.reload(); await p.wait_for_function("window.tir && document.querySelector('#appli').children.length > 0"); await p.wait_for_timeout(800)
            e = await n.etat()
            v = await p.evaluate("import('./js/app.js').then(m => m.VERSION)")
            en_ligne = await p.evaluate("navigator.onLine")
            h, _ = await serie(n, 2)
            r4 = await lire_resultat(p)
            await p.reload(); await p.wait_for_function("window.tir && document.querySelector('#appli').children.length > 0"); await p.wait_for_timeout(800)
            r5 = await lire_resultat(p)
            await mesurer("résultat hors ligne")
            c6 = await n.cap("lot4_06_hors_ligne", full=True)
            err_hl = [l for l in n.logs[avant_err:] if l[1] in ("error", "warning")]
            note(L, "10. Hors ligne après une première visite : l'appli se recharge, une série complète se tire et se retrouve après un nouveau rechargement", e["route"] == "#/tir" and v == "1.0.0-beta.2" and r4["impacts"] == "2" and r5 == r4 and not en_ligne,
                 f"navigator.onLine={en_ligne} ; cache : {caches_} ; version {v} ; écran {e['route']} ; série hors ligne : {r4['impacts']} impacts, groupement {r4['groupement']}, {r4['calcule']} ; identique après rechargement : {r5 == r4} ; console hors ligne : {err_hl or 'aucune erreur'}", c6)
        finally:
            await n.ctx.set_offline(False)

        # relevés transverses
        err = n.erreurs()
        note(L, "Console sur tout le parcours : aucune erreur ni avertissement", not err, str(err or f"aucun message d'erreur ni d'avertissement ({len(n.logs)} messages en tout : {n.logs[:6]})"))
        echecs = [x for x in n.rates]
        note(L, "Aucune requête en échec ni réponse 4xx/5xx (en ligne)", not [x for x in echecs if not (isinstance(x[1], str) and 'INTERNET_DISCONNECTED' in x[1])], str(echecs or "aucune"))
        note(L, "Aucune requête hors de l'adresse de l'appli", not n.hors_appli(), str(n.hors_appli() or f"{len(n.reqs)} requêtes, toutes vers {EN_LIGNE}"))
        pb = {k: {x: d[x] for x in ("page", "vw", "dehors", "coupes", "depasse") if d[x] and x not in ("vw",)} for k, d in debords.items() if not propre(d)}
        note(L, f"Aucun texte ne déborde ni n'est coupé sur les {len(debords)} écrans mesurés (390 × 844)", not pb, json.dumps(pb, ensure_ascii=False) if pb else "largeur de page = 390 px partout ; aucun élément hors écran, aucun texte coupé, aucun libellé qui dépasse : " + ", ".join(debords))
        json.dump(debords, open(DOSSIER + "lot4_debordements.json", "w"), ensure_ascii=False, indent=1)
    sauver("lot4_resultats.json")

try:
    asyncio.run(main())
except Exception as ex:
    traceback.print_exc()
    note(L, "Lot 4 interrompu : la suite du parcours n'a pas été jouée", None, (str(ex).splitlines() or ['?'])[0][:300]); sauver("lot4_resultats.json")
