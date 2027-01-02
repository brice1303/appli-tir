# Lot 1 : corrections D22, D23, D24, D25, rejouées sur l'appli en ligne.
import traceback
from outils import *

L = "lot 1"
captures = 0

async def d22():
    """D22 : téléphone couché, « Terminer » et « Tirer un coup » doivent faire 56 px de haut (étaient à 44)."""
    for (w, h) in [(844, 390), (568, 320), (667, 375), (932, 430), (390, 844)]:
        async with Nav(w, h) as n:
            await choisir(n)
            acc = await n.page.evaluate("() => ['#btn-direct', '#btn-essai'].map(s => Math.round(document.querySelector(s).getBoundingClientRect().height))")
            t = await essai(n)
            if t is None:
                note(L, f"D22 {w}×{h}", None, "cible non trouvée en essai sans caméra : boutons non mesurés"); continue
            await tirer(n, 1)
            m = await n.page.evaluate("""() => { const b = (s) => { const el = document.querySelector(s); if (!el || el.hidden) return null; const r = el.getBoundingClientRect(); return { h: Math.round(r.height * 10) / 10, bas: Math.round(r.bottom), droite: Math.round(r.right), dans: r.top >= 0 && r.bottom <= window.innerHeight + 0.5 && r.left >= 0 && r.right <= window.innerWidth + 0.5 }; };
              const c = document.querySelector('#vue').getBoundingClientRect();
              return { coup: b('#btn-coup'), terminer: b('#btn-terminer'), annuler: b('#btn-defaire'), vue: [Math.round(c.width), Math.round(c.height)], vh: window.innerHeight, vw: window.innerWidth, sw: document.documentElement.scrollWidth }; }""")
            ok = m["coup"] and m["terminer"] and m["coup"]["h"] >= 56 and m["terminer"]["h"] >= 56 and m["terminer"]["dans"] and m["coup"]["dans"]
            preuve = ""
            if (w, h) == (844, 390):
                preuve = await n.cap("lot1_D22_844x390_tir")
            note(L, f"D22 {w}×{h} {'(couché)' if w > h else '(debout, repère)'} : « Tirer un coup » et « Terminer » ≥ 56 px et visibles sans défiler", ok,
                 f"Tirer un coup {m['coup']['h']} px ; Terminer {m['terminer']['h']} px (bas à {m['terminer']['bas']} sur {m['vh']}) ; Annuler {m['annuler'] and m['annuler']['h']} px ; image {m['vue']} ; accueil : Tirer en direct {acc[0]} px, Essayer {acc[1]} px ; largeur de page {m['sw']} pour {m['vw']} ; console : {n.erreurs() or 'rien'}", preuve)

GROSSIR = "(() => { const f = () => { if (document.documentElement) document.documentElement.style.fontSize = '200%'; }; f(); document.addEventListener('readystatechange', f); })();"

async def d23():
    """D23 : texte à 200 % sur 320 px : le résultat débordait en largeur, un libellé d'onglet dépassait."""
    for (w, h, gros, nom) in [(320, 568, True, "texte à 200 %, 320×568"), (390, 844, True, "texte à 200 %, 390×844"), (195, 422, False, "zoom de page à 200 % (écran équivalent 195×422)")]:
        async with Nav(w, h, scripts=[GROSSIR] if gros else []) as n:
            mes = {}
            await n.ouvrir()
            corps = await n.page.evaluate("getComputedStyle(document.body).fontSize")
            mes["choix"] = await debord(n.page)
            await n.page.click('[data-cible="c50"]'); await n.page.wait_for_timeout(500)
            mes["accueil"] = await debord(n.page)
            t = await essai(n)
            if t is None:
                note(L, f"D23 {nom}", None, "cible non trouvée : écrans suivants non mesurés"); continue
            await tirer(n, 3)
            mes["tir"] = await debord(n.page)
            await n.page.click('#btn-terminer'); await n.page.wait_for_function("location.hash.startsWith('#/serie/')"); await n.page.wait_for_timeout(500)
            mes["résultat sans arme"] = await debord(n.page)
            await regler_arme(n.page, distance="25", calibre="9")
            mes["résultat avec arme"] = await debord(n.page)
            preuve = ""
            if (w, h, gros) == (320, 568, True):
                preuve = await n.cap("lot1_D23_texte200_320x568_resultat", full=True)
            onglets = await n.page.evaluate("""() => [...document.querySelectorAll('nav.onglets a')].map(a => { const r = a.getBoundingClientRect(); const s = a.querySelector('span').getBoundingClientRect(); const li = a.closest('li').getBoundingClientRect(); return { nom: a.innerText.trim(), depasse_lien: Math.round(Math.max(s.right - r.right, r.left - s.left, 0)), depasse_case: Math.round(Math.max(s.right - li.right, li.left - s.left, 0)), depasse_ecran: Math.round(Math.max(s.right - document.documentElement.clientWidth, 0)), coupe: a.querySelector('span').scrollWidth > a.querySelector('span').clientWidth + 1, texte_px: Math.round(s.width), case_px: Math.round(li.width) }; })""")
            await n.page.evaluate("location.hash = '#/progression'"); await n.page.wait_for_timeout(500)
            mes["progression"] = await debord(n.page)
            res = {k: mes[k] for k in ("résultat sans arme", "résultat avec arme")}
            ok_res = all(not v["deborde"] and not v["dehors"] for v in res.values())
            note(L, f"D23 {nom} : l'écran de résultat ne déborde pas en largeur", ok_res,
                 "; ".join(f"{k} : page {v['page']} px pour {v['vw']}" + (f", hors écran : {v['dehors']}" if v['dehors'] else "") for k, v in res.items()) + f" ; texte courant {corps}", preuve)
            ok_ong = all(o["depasse_case"] <= 1 and o["depasse_ecran"] <= 1 for o in onglets)
            note(L, f"D23 {nom} : aucun libellé d'onglet ne dépasse de sa case", ok_ong, json.dumps(onglets, ensure_ascii=False))
            autres = {k: v for k, v in mes.items() if not k.startswith("résultat")}
            pb = {k: v for k, v in autres.items() if v["deborde"] or v["dehors"]}
            note(L, f"D23 {nom} : complément, les autres écrans (choix, accueil, tir, progression) ne débordent pas en largeur", not pb,
                 ("; ".join(f"{k} : page {v['page']} pour {v['vw']}, {v['dehors']}" for k, v in pb.items()) or "aucun débordement") + " ; textes coupés relevés : " + (json.dumps({k: v['coupes'] + v['depasse'] for k, v in mes.items() if v['coupes'] or v['depasse']}, ensure_ascii=False) or "aucun"))
            note(L, f"D23 {nom} : console", not n.erreurs(), str(n.erreurs() or "aucune erreur ni avertissement"))

async def d24():
    """D24 : corriger l'arme d'une série ancienne ne doit plus changer l'arme proposée aux séries suivantes."""
    async with Nav() as n:
        p = n.page
        await choisir(n)
        A, _ = await serie(n, 3)
        await regler_arme(p, clic="0.25|moa", distance="25", calibre="9")
        dA = await lire_resultat(p)
        arme0 = (await n.etat())["arme"]
        B, _ = await serie(n, 3)
        dB = await lire_resultat(p)
        note(L, "D24 préparation : série A avec arme (1/4 de minute, 25 m, 9 mm), série B tirée ensuite et qui la reprend", "25 m" in (dB["calcule"] or "") and "9 mm" in (dB["calcule"] or ""), f"A : {dA['calcule']} ; B : {dB['calcule']} ; arme courante : {json.dumps(arme0, ensure_ascii=False)}")
        # situation d'origine : on corrige l'arme de la série ancienne A
        await p.evaluate(f"location.hash = '{A}'"); await p.wait_for_timeout(600)
        await regler_arme(p, clic="0.1|mrad", distance="50", calibre="11.5")
        dA2 = await lire_resultat(p)
        arme1 = (await n.etat())["arme"]
        note(L, "D24 la série ancienne A prend bien la correction (0,1 milliradian, 50 m, .45)", "50 m" in (dA2["calcule"] or "") and ".45" in (dA2["calcule"] or ""), f"A : {dA2['calcule']} ; réglage : {dA2['reglage'][:90]}")
        note(L, "D24 l'arme courante de l'appli n'a pas changé après la correction de A", arme1 == arme0, f"avant : {json.dumps(arme0, ensure_ascii=False)} ; après : {json.dumps(arme1, ensure_ascii=False)}")
        C, _ = await serie(n, 3)
        dC = await lire_resultat(p)
        ok = "25 m" in (dC["calcule"] or "") and "9 mm" in (dC["calcule"] or "") and "1/4" in (dC["calcule"] or "")
        cap = await n.cap("lot1_D24_serie_C_apres_correction_de_A")
        note(L, "D24 la série C, tirée après la correction de A, garde l'arme d'avant (25 m, 9 mm), pas celle donnée à A", ok, f"C : {dC['calcule']}", cap)
        await p.evaluate(f"location.hash = '{B}'"); await p.wait_for_timeout(600)
        dB2 = await lire_resultat(p)
        note(L, "D24 la série B n'a pas bougé", dB2 == dB, f"B avant : {dB['calcule']}, score {dB['score']} ; après : {dB2['calcule']}, score {dB2['score']}")
        # même chose après rechargement : la série D
        await n.ouvrir()
        D, _ = await serie(n, 2)
        dD = await lire_resultat(p)
        note(L, "D24 après rechargement de la page, la série D prend encore l'arme d'avant (25 m, 9 mm)", "25 m" in (dD["calcule"] or "") and "9 mm" in (dD["calcule"] or ""), f"D : {dD['calcule']}")
        # contrôle inverse : l'arme indiquée sur la série la plus récente devient celle des suivantes
        await regler_arme(p, clic="0.5|moa", distance="100", calibre="5.6")
        dD2 = await lire_resultat(p)
        E, _ = await serie(n, 2)
        dE = await lire_resultat(p)
        note(L, "D24 contrôle inverse : l'arme modifiée sur la série la plus récente (D : 1/2 minute, 100 m, .22) devient celle de la suivante (E)", "100 m" in (dE["calcule"] or "") and ".22" in (dE["calcule"] or ""), f"D : {dD2['calcule']} ; E : {dE['calcule']}")
        # cas voisin : une série ancienne SANS arme ? (séries tirées avant l'arme) non rejoué ici.
        await p.evaluate(f"location.hash = '{A}'"); await p.wait_for_timeout(600)
        dA3 = await lire_resultat(p)
        note(L, "D24 la série A garde sa propre arme jusqu'au bout (50 m, .45)", dA3["calcule"] == dA2["calcule"] and dA3["score"] == dA2["score"], f"A : {dA3['calcule']}, score {dA3['score']}")
        note(L, "D24 console", not n.erreurs(), str(n.erreurs() or "aucune erreur ni avertissement"))

async def d25():
    """D25 : plus d'avertissement du navigateur à l'enregistrement de l'arme quand les données ne sont pas gardées."""
    cas = [("stockage absent", "Object.defineProperty(window, 'indexedDB', { get() { return undefined; }, configurable: true });"),
           ("stockage qui refuse de s'ouvrir", "indexedDB.open = function () { throw new DOMException('refus (essai)', 'SecurityError'); };"),
           ("stockage normal (repère)", None)]
    for nom, script in cas:
        for entree in (False, True):
            geste = "touche Entrée" if entree else "bouton « Enregistrer »"
            async with Nav(scripts=[script] if script else []) as n:
                p = n.page
                await choisir(n)
                avert = await p.evaluate("document.querySelector('#sans-stockage') ? document.querySelector('#sans-stockage').innerText : null")
                await serie(n, 2)
                avant = len(n.logs)
                await regler_arme(p, clic="0.25|moa", distance="25", calibre="9", entree=entree)
                d = await lire_resultat(p)
                feuille = await p.evaluate("!!document.querySelector('.feuille')")
                nouveaux = n.logs[avant:]
                tous = [l for l in n.logs if l[1] in ("error", "warning")]
                form = [l for l in n.logs if "form" in l[2].lower()]
                ok = not form and not [l for l in nouveaux if l[1] in ("error", "warning")] and "clic" in (d["reglage"] or "") and not feuille
                if script and not avert: ok = False
                note(L, f"D25 {nom}, {geste} : arme enregistrée, réglage affiché, aucun avertissement du navigateur", ok,
                     f"bandeau sans stockage : {'oui' if avert else 'non'} ; réglage : « {(d['reglage'] or '')[:80]} » ; feuille refermée : {not feuille} ; messages de console pendant l'enregistrement : {nouveaux or 'aucun'} ; erreurs et avertissements sur tout le parcours : {tous or 'aucun'}")

async def main():
    for f in [d22, d23, d24, d25]:
        if len(sys.argv) > 1 and f.__name__ not in sys.argv[1:]: continue
        try:
            await f()
        except Exception as ex:
            note(L, f"{f.__name__.upper()} : essai interrompu par une panne de mon script", None, (str(ex).splitlines() or ['?'])[0][:300])
            traceback.print_exc()
    sauver("lot1_resultats" + ("_" + "_".join(sys.argv[1:]) if len(sys.argv) > 1 else "") + ".json")

asyncio.run(main())
