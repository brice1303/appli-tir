# Lot 2 : renommage « Mouche » et version 1.0.0-beta.2, sur l'appli en ligne.
import traceback
from outils import *

L = "lot 2"
ANCIEN = re.compile(r"appli[\s\-_]*tir", re.I)
TITRE_ANCIEN = re.compile(r"·\s*Tir\s*$")
FICHIERS = ['', 'index.html', 'manifest.webmanifest', 'sw.js', 'css/jetons.css', 'css/appli.css', 'donnees/cibles.json', 'js/app.js', 'js/base.js', 'js/camera.js', 'js/dessin-cible.js', 'js/icones.js',
            'js/vision/bilan.js', 'js/vision/cibleur.js', 'js/vision/detecteur.js', 'js/vision/mesures.js', 'js/vision/scene.js', 'js/vision/score.js', 'js/vision/seance.js', 'js/vision/simulateur.js', 'icones/icone.svg']

async def main():
    async with Nav() as n:
        p = n.page
        ecrans = []
        async def releve(nom):
            await p.wait_for_timeout(350)
            ecrans.append({"ecran": nom, "titre": await p.title(), "route": await p.evaluate("location.hash"), "texte": await n.texte()})
        # titre avant que l'appli ne s'affiche : celui du fichier index.html
        brut = await (await n.ctx.request.get(EN_LIGNE + "index.html")).text()
        t_html = re.search(r"<title>(.*?)</title>", brut).group(1)
        t_apple = re.search(r'apple-mobile-web-app-title" content="(.*?)"', brut)
        note(L, "Titre écrit dans index.html (avant l'affichage) : « Mouche »", t_html == "Mouche", f"<title>{t_html}</title>")
        note(L, "Nom pour l'écran d'accueil de l'iPhone (apple-mobile-web-app-title) : « Mouche »", bool(t_apple) and t_apple.group(1) == "Mouche", f"{t_apple.group(1) if t_apple else 'absent'}")
        man = json.loads(await (await n.ctx.request.get(EN_LIGNE + "manifest.webmanifest")).text())
        note(L, "Manifeste : name et short_name = « Mouche »", man.get("name") == "Mouche" and man.get("short_name") == "Mouche", f"name={man.get('name')!r}, short_name={man.get('short_name')!r}, description={man.get('description')!r}, start_url={man.get('start_url')!r}")
        lien = await (await n.ctx.request.get(EN_LIGNE + "manifest.webmanifest")).headers_array() if False else None

        await n.ouvrir(); await releve("première ouverture : choix de la cible")
        await p.click('[data-cible="c50"]'); await releve("accueil")
        await p.click('#btn-changer-cible'); await releve("changer de cible")
        await p.click('#btn-retour'); await p.wait_for_timeout(300)
        t = await essai(n); await releve("tir (essai sans caméra)")
        await tirer(n, 2)
        await p.click('#btn-quitter'); await p.wait_for_selector('.feuille'); await releve("feuille « Quitter »")
        await p.click('.feuille [data-action="continuer"]'); await p.wait_for_timeout(300)
        await p.click('#btn-terminer'); await p.wait_for_function("location.hash.startsWith('#/serie/')"); await releve("résultat")
        await p.click('#btn-arme'); await p.wait_for_selector('.feuille'); await releve("feuille de l'arme")
        await p.click('.feuille [data-action="fermer"]'); await p.wait_for_timeout(300)
        await p.click('#btn-supprimer'); await p.wait_for_selector('.feuille'); await releve("feuille de suppression")
        await p.click('.feuille [data-action="fermer"]'); await p.wait_for_timeout(300)
        for h, nom in [("#/progression", "Progression"), ("#/materiel", "Matériel"), ("#/minuteur", "Minuteur"), ("#/serie/inexistante", "série inexistante"), ("#/direct", "tir en direct (aucune caméra ici)"), ("#/n-importe-quoi", "adresse inconnue")]:
            await p.evaluate(f"location.hash = '{h}'"); await p.wait_for_timeout(1500 if h == "#/direct" else 400); await releve(nom)
        titres = {e["ecran"]: e["titre"] for e in ecrans}
        mauvais = {k: v for k, v in titres.items() if "Mouche" not in v or ANCIEN.search(v) or TITRE_ANCIEN.search(v)}
        note(L, f"Titre de page sur chacun des {len(ecrans)} écrans : contient « Mouche », jamais « Appli Tir » ni « … · Tir »", not mauvais, json.dumps(titres, ensure_ascii=False))
        vus = {e["ecran"]: ANCIEN.findall(e["texte"]) for e in ecrans if ANCIEN.search(e["texte"])}
        note(L, f"Texte affiché sur les {len(ecrans)} écrans : aucune trace de « Appli Tir »", not vus, json.dumps(vus, ensure_ascii=False) if vus else "aucune occurrence")
        mouche_txt = {e["ecran"]: len(re.findall(r"Mouche", e["texte"])) for e in ecrans}
        note(L, "Constat : où le mot « Mouche » apparaît dans le texte affiché", "info", json.dumps(mouche_txt, ensure_ascii=False))

        version = await p.evaluate("import('./js/app.js').then(m => m.VERSION)")
        nom_code = await p.evaluate("import('./js/app.js').then(m => m.NOM)")
        vcrochet = await p.evaluate("window.tir.version")
        note(L, "Version chargée : 1.0.0-beta.2 (import de js/app.js) ; nom porté par le code : « Mouche »", version == "1.0.0-beta.2" and nom_code == "Mouche", f"VERSION={version!r}, NOM={nom_code!r}, window.tir.version={vcrochet!r}")
        await p.evaluate("navigator.serviceWorker.ready.then(() => 1)")
        await p.wait_for_timeout(2500)
        caches_ = await p.evaluate("(async () => { const k = await caches.keys(); const out = {}; for (const c of k) out[c] = (await (await caches.open(c)).keys()).length; return out; })()")
        sw = await p.evaluate("navigator.serviceWorker.getRegistration().then(r => r && r.active ? r.active.scriptURL : null)")
        note(L, "Cache du service worker : un seul, nommé « mouche-1.0.0-beta.2 »", list(caches_.keys()) == ["mouche-1.0.0-beta.2"], f"caches : {caches_} ; service worker actif : {sw}")

        # fichiers servis : toute trace de l'ancien nom, visible ou non
        traces = {}
        for f in FICHIERS:
            r = await n.ctx.request.get(EN_LIGNE + f)
            corps = await r.text()
            for i, ligne in enumerate(corps.splitlines(), 1):
                if ANCIEN.search(ligne) or re.search(r"·\s*Tir['\"`<]", ligne):
                    traces.setdefault(f or "./", []).append(f"l.{i} : {ligne.strip()[:160]}")
        note(L, "Fichiers servis (21 fichiers texte) : aucune chaîne « Appli Tir », « appli-tir » ni titre « · Tir »", not traces, json.dumps(traces, ensure_ascii=False) if traces else "aucune occurrence")
        note(L, "Constat : l'adresse de l'appli contient encore l'ancien nom", "info", f"{EN_LIGNE} : « appli-tir » est visible dans la barre d'adresse du navigateur (nom du dépôt), pas une fois l'appli installée sur l'écran d'accueil")
        note(L, "Console sur tout le parcours des écrans", not [l for l in n.erreurs() if "camera" not in l[2].lower() and "caméra" not in l[2].lower()], str(n.erreurs() or "aucune erreur ni avertissement"))
        note(L, "Aucune requête hors de l'adresse de l'appli", not n.hors_appli(), str(n.hors_appli() or f"{len(n.reqs)} requêtes, toutes vers l'appli"))
        json.dump(ecrans, open(DOSSIER + "lot2_ecrans.json", "w"), ensure_ascii=False, indent=1)
    sauver("lot2_resultats.json")

try:
    asyncio.run(main())
except Exception as ex:
    traceback.print_exc()
    note(L, "Lot 2 interrompu par une panne de mon script", None, str(ex)[:300]); sauver("lot2_resultats.json")
