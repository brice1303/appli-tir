"""Essai de passage : un téléphone qui a déjà l'ancienne appli en cache reçoit-il bien la nouvelle ?

Les deux applis sont servies l'une après l'autre à la même adresse locale, dans le même navigateur,
comme sur le site publié. L'ancienne appli est lue dans l'historique du dépôt.

    python3 essais/navigateur/test_passage.py <dossier de l'ancienne appli> [--port 8091] [--cible carabine-300m]

--cible : la cible que le tireur avait choisie dans l'ancienne version (par défaut la C50). Avec une autre cible, le passage
s'ajoute au rapport sous son propre nom : il dit si une cible retirée du choix depuis reste celle du tireur après la mise à jour.

Écrit essais/rapport-<version>-passage.json, un passage par version de départ.
"""
import json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright

R = Path(__file__).resolve().parents[2]
VERSION = json.loads((R / 'package.json').read_text())['version']
ANCIEN = Path(sys.argv[1]).resolve()
PORT = int(sys.argv[sys.argv.index('--port') + 1]) if '--port' in sys.argv else 8091
CIBLE = sys.argv[sys.argv.index('--cible') + 1] if '--cible' in sys.argv else 'c50'
NOUVEAU_CACHE = re.search(r"const VERSION = '([^']+)'", (R / 'app' / 'sw.js').read_text()).group(1)
ANCIEN_CACHE = re.search(r"const VERSION = '([^']+)'", (ANCIEN / 'sw.js').read_text()).group(1)


def remplacer(site, source):
    for f in site.iterdir():
        shutil.rmtree(f) if f.is_dir() else f.unlink()
    shutil.copytree(source, site, dirs_exist_ok=True)


def caches(page):
    return page.evaluate('() => caches.keys()')


def attendre(condition, delai=20):
    fin = time.time() + delai
    while time.time() < fin:
        if condition():
            return True
        time.sleep(0.25)
    return False


etapes, erreurs = [], []
site = Path(tempfile.mkdtemp(prefix='passage-site-'))
profil = tempfile.mkdtemp(prefix='passage-profil-')
remplacer(site, ANCIEN)
serveur = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=site,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(0.8)
    with sync_playwright() as pw:
        contexte = pw.chromium.launch_persistent_context(profil, viewport={'width': 390, 'height': 844})
        page = contexte.new_page()
        page.on('pageerror', lambda e: erreurs.append(str(e)[:200]))
        page.on('console', lambda m: m.type == 'error' and erreurs.append(m.text[:200]))
        base = f'http://127.0.0.1:{PORT}/'

        # 1. Le téléphone ouvre l'ancienne appli : elle se met en cache.
        page.goto(base)
        page.evaluate('() => navigator.serviceWorker.ready.then(() => true)')
        ok = attendre(lambda: ANCIEN_CACHE in caches(page))
        page.evaluate("() => localStorage.setItem('temoin-ancienne-appli', 'présent')")
        etapes.append({'etape': "Ancienne appli ouverte et mise en cache", 'reussi': ok,
                       'constat': f"titre « {page.title()} », caches : {caches(page)}"})

        # 1 bis. Quand l'ancienne appli est déjà « Mouche » : on s'en sert pour de bon. Une série gardée, une arme indiquée.
        #        Ce sont ces données-là que la nouvelle version doit retrouver.
        MEME_APPLI = ANCIEN_CACHE.startswith('mouche-')
        if MEME_APPLI:
            page.wait_for_selector(f'[data-cible="{CIBLE}"]'); page.click(f'[data-cible="{CIBLE}"]')
            page.wait_for_selector('#btn-essai'); page.click('#btn-essai')
            page.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000)
            for k in range(2):
                page.click('#btn-coup'); page.wait_for_function(f"window.tir.etat().tir.impacts.length === {k + 1}", timeout=9000)
            page.click('#btn-terminer'); page.wait_for_selector('#val-impacts')
            page.click('#btn-arme'); page.wait_for_selector('#arme-distance')
            page.fill('#arme-distance', '50'); page.select_option('#arme-clic', '0.5|moa'); page.click('[data-action="garder"]')
            page.wait_for_function("!document.querySelector('[role=dialog]') && window.tir.etat().arme && window.tir.etat().arme.distanceM === 50")
            arme_avant = page.evaluate('() => window.tir.etat().arme')
            resultat_avant = [page.inner_text('#val-impacts'), page.inner_text('#val-groupement'), page.inner_text('#reglage')]
            route_serie = page.evaluate('() => location.hash')
            # Jusqu'à la bêta 3, l'arme est un simple réglage ; à partir de la bêta 4, elle est déjà rangée en fiche.
            ok = arme_avant.get('distanceM') == 50 and resultat_avant[0] == '2'
            etapes.append({'etape': "Ancienne appli utilisée : une série gardée, une arme indiquée", 'reussi': ok,
                           'constat': f"arme {'déjà rangée en fiche' if 'id' in arme_avant else 'sans fiche'} : {arme_avant} ; résultat : {resultat_avant[0]} impacts, groupement {resultat_avant[1]!r}"})
            # Un second onglet reste ouvert sur l'ancienne version pendant tout le passage.
            vieil_onglet = contexte.new_page()
            vieil_onglet.goto(base); vieil_onglet.wait_for_selector('#btn-essai')

        # 2. La nouvelle appli remplace l'ancienne à la même adresse.
        remplacer(site, R / 'app')
        erreurs.clear()

        # 3. Première ouverture après la mise en ligne : l'ancienne peut encore s'afficher une fois.
        page.goto(base)
        titre_1 = page.title()
        ok = attendre(lambda: caches(page) == [NOUVEAU_CACHE])
        etapes.append({'etape': "Première ouverture après la mise en ligne", 'reussi': ok,
                       'constat': f"titre affiché « {titre_1} » ; après quelques secondes, caches : {caches(page)}"})

        # 4. Ouverture suivante : la nouvelle appli, et rien de l'ancienne.
        page.goto(base)
        page.wait_for_selector('main', timeout=10000)
        page.wait_for_timeout(800)
        titre_2 = page.title()
        etat = page.evaluate('() => window.tir && window.tir.etat ? window.tir.etat() : null')
        texte = page.inner_text('body')[:160].replace('\n', ' / ')
        version_vue = page.evaluate("() => import('./js/app.js').then((m) => m.VERSION || null).catch(() => null)")
        ok = titre_2.endswith('Mouche') and caches(page) == [NOUVEAU_CACHE] and etat is not None and version_vue == VERSION
        etapes.append({'etape': "Ouverture suivante : nouvelle appli", 'reussi': ok,
                       'constat': f"titre « {titre_2} », version chargée : {version_vue}, caches : {caches(page)}, écran : « {texte} »"})

        # 4 bis. Les données de l'ancienne version sont là : la série, à l'identique, et l'arme devenue une fiche.
        if MEME_APPLI:
            infos = page.evaluate("""() => new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const b = d.result, t = b.transaction(['series', 'armes']);
                const lire = (n) => new Promise((r) => { const q = t.objectStore(n).getAll(); q.onsuccess = () => r(q.result); });
                Promise.all([lire('series'), lire('armes')]).then(([s, a]) => { const v = b.version; b.close(); ok({ version: v, series: s.length, armes: a }); }); }; })""")
            arme_apres = page.evaluate('() => window.tir.etat().arme')
            cible_apres = page.evaluate('() => window.tir.etat().cible')
            # La cible choisie dans l'ancienne version reste celle du tireur, même si la nouvelle ne la propose plus : elle est
            # alors montrée dans la liste, cochée.
            page.evaluate("location.hash = '#/cible'"); page.wait_for_selector('[data-cible]')
            liste_cibles = page.eval_on_selector_all('[data-cible]', 'els => els.map(e => [e.dataset.cible, e.getAttribute("aria-pressed")])')
            ok = cible_apres == CIBLE and [CIBLE, 'true'] in liste_cibles and sum(1 for _, coche in liste_cibles if coche == 'true') == 1
            etapes.append({'etape': "Cible choisie dans l'ancienne version : gardée", 'reussi': ok,
                           'constat': f"cible avant : {CIBLE} ; après : {cible_apres} ; liste des cibles : {', '.join(i + (' (cochée)' if c == 'true' else '') for i, c in liste_cibles)}"})
            page.evaluate(f"location.hash = '{route_serie}'"); page.wait_for_selector('#val-impacts')
            resultat_apres = [page.inner_text('#val-impacts'), page.inner_text('#val-groupement'), page.inner_text('#reglage')]
            memes_clics = [l for l in resultat_apres[2].splitlines() if 'clic' in l] == [l for l in resultat_avant[2].splitlines() if 'clic' in l]
            page.evaluate("location.hash = '#/materiel'"); page.wait_for_selector('[data-arme]')
            ligne = page.inner_text('[data-arme]').replace('\n', ' / ')
            ok = (infos['version'] == 1 and infos['series'] == 1 and len(infos['armes']) == 1 and infos['armes'][0]['nom'] == 'Mon arme'
                  and arme_apres and arme_apres.get('id') == infos['armes'][0]['id'] and arme_apres.get('distanceM') == 50 and arme_apres.get('clicValeur') == 0.5
                  and ('id' not in arme_avant or arme_apres.get('id') == arme_avant['id'])   # une fiche qui existait déjà reste la même
                  and resultat_apres[:2] == resultat_avant[:2] and memes_clics and 'Mon arme' in ligne and 'Par défaut' in ligne)
            etapes.append({'etape': "Données de l'ancienne version reprises : série à l'identique, arme devenue une fiche", 'reussi': ok,
                           'constat': f"base restée en version {infos['version']}, {infos['series']} série, fiche d'arme : « {ligne} » ; résultat avant {resultat_avant[:2]}, après {resultat_apres[:2]} ; mêmes clics : {memes_clics}"})
            # 4 ter. L'onglet resté dans l'ancienne version tire une série APRÈS la mise à jour : elle doit être gardée,
            #         et la nouvelle version doit la montrer. (Avec une base montée de version, elle serait perdue.)
            version_onglet = vieil_onglet.evaluate('() => window.tir.version')
            vieil_onglet.click('#btn-essai')
            vieil_onglet.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000)
            for k in range(3):
                vieil_onglet.click('#btn-coup'); vieil_onglet.wait_for_function(f"window.tir.etat().tir.impacts.length === {k + 1}", timeout=9000)
            vieil_onglet.click('#btn-terminer'); vieil_onglet.wait_for_selector('#val-impacts')
            sans_stockage = vieil_onglet.evaluate("() => { location.hash = '#/tir'; return new Promise((ok) => setTimeout(() => ok(!!document.getElementById('sans-stockage')), 600)); }")
            vieil_onglet.close()
            page.goto(base + '#/progression'); page.wait_for_selector('[data-serie]', timeout=10000)
            lignes = page.eval_on_selector_all('[data-serie]', 'els => els.map(e => e.innerText.replace(/\\n/g, " / "))')
            fiches = page.evaluate("""() => new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const q = d.result.transaction('armes').objectStore('armes').getAll(); q.onsuccess = () => { d.result.close(); ok(q.result.length); }; }; })""")
            ok = version_onglet != VERSION and len(lignes) == 2 and any('3 impacts' in l for l in lignes) and not sans_stockage and fiches == 1
            etapes.append({'etape': "Série tirée dans un onglet resté sur l'ancienne version, après la mise à jour : gardée", 'reussi': ok,
                           'constat': f"onglet en version {version_onglet} ; avertissement « sans stockage » dans cet onglet : {'oui' if sans_stockage else 'non'} ; séries vues par la nouvelle version : {len(lignes)} ({' ; '.join(l[:60] for l in lignes)}) ; fiches d'arme : {fiches}"})
            # 4 quater. L'écran Progression de la nouvelle version, sur les séries gardées par l'ancienne : historique rangé par
            #           jour, bloc « Évolution » présent, rien d'illisible. (Ces séries sont des tirs simulés : aucune courbe.)
            vu = page.evaluate("""() => ({ evolution: !!document.querySelector('#evolution'), jours: document.querySelectorAll('#liste-series [data-jour]').length,
                series: document.querySelectorAll('#liste-series [data-jour] [data-serie]').length, texte: document.querySelector('main').innerText,
                etat: (window.tir.etat().progression || {}).series }) """)
            ok = vu['evolution'] and vu['jours'] >= 1 and vu['series'] == len(lignes) == vu['etat'] and not re.search(r'NaN|undefined|null|Invalid', vu['texte'])
            etapes.append({'etape': "Écran Progression de la nouvelle version sur les séries de l'ancienne", 'reussi': bool(ok),
                           'constat': f"bloc « Évolution » : {'oui' if vu['evolution'] else 'non'} ; {vu['jours']} jour(s), {vu['series']} série(s) rangée(s) ; texte illisible : {'oui' if re.search(r'NaN|undefined|null|Invalid', vu['texte']) else 'non'}"})
            # 4 quinquies. Ce que la 1.0 bêta 10 ajoute, sur les séries gardées par l'ancienne version : chaque vignette porte les
            #              impacts de sa série ; le résultat d'une série ancienne mène aux courbes et ne dit pas « gardée à l'instant ».
            lue = page.evaluate("""() => new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const t = d.result.transaction(['series', 'impacts']);
                const a = t.objectStore('series').getAll(), b = t.objectStore('impacts').getAll(); t.oncomplete = () => { d.result.close(); ok({ series: a.result, impacts: b.result }); }; }; })""")
            attendus = {x['id']: sum(1 for m in lue['impacts'] if m['serie_id'] == x['id']) for x in lue['series']}
            dessines = dict(page.eval_on_selector_all('#liste-series [data-serie]', "els => els.map(e => [e.dataset.serie, e.querySelectorAll('.vignette svg circle[fill=\"var(--c-impact)\"]').length])"))
            page.wait_for_function("!document.querySelector('.sourd')")
            page.click('#liste-series [data-serie]'); page.wait_for_selector('#val-impacts', timeout=10000)
            resultat = page.evaluate("() => ({ courbes: !!document.getElementById('btn-courbes'), gardee: !!document.querySelector('#serie-gardee, #serie-non-gardee') })")
            revenu = False
            if resultat['courbes']:
                page.wait_for_function("!document.querySelector('.sourd')")
                page.click('#btn-courbes'); page.wait_for_selector('#liste-series', timeout=10000)
                revenu = page.evaluate("() => window.tir.etat().route") == '#/progression'
            ok = attendus == dessines and len(attendus) == len(lignes) and all(n > 0 for n in attendus.values()) and resultat['courbes'] and revenu and not resultat['gardee']
            etapes.append({'etape': "Vignettes et résultat de la nouvelle version sur les séries de l'ancienne", 'reussi': bool(ok),
                           'constat': f"impacts gardés par série : {sorted(attendus.values())} ; dessinés dans les vignettes : {sorted(dessines.values())} ; bouton « Mes courbes » : {'oui' if resultat['courbes'] else 'non'}, il ramène à la progression : {'oui' if revenu else 'non'} ; phrase « gardée » sur une série ancienne : {'oui' if resultat['gardee'] else 'non'}"})
            page.goto(base); page.wait_for_selector('main', timeout=10000)

        # 5. Sans réseau : c'est bien la nouvelle appli qui s'ouvre. Le serveur est arrêté pour de bon :
        #    couper le réseau de la page seule laisserait le service worker joindre le serveur.
        serveur.terminate(); serveur.wait(timeout=10)
        page.goto(base)
        page.wait_for_selector('main', timeout=10000)
        version_hors_ligne = page.evaluate("() => import('./js/app.js').then((m) => m.VERSION || null).catch(() => null)")
        erreurs_avant_temoin = list(erreurs)
        temoin_reseau = page.evaluate("() => fetch('fichier-que-l-appli-ne-garde-pas.txt', { cache: 'no-store' }).then((r) => r.status).catch(() => 'échec')")
        erreurs[:] = erreurs_avant_temoin
        ok = page.title().endswith('Mouche') and version_hors_ligne == VERSION and temoin_reseau in (503, 'échec')
        etapes.append({'etape': "Sans réseau après le passage (serveur arrêté)", 'reussi': ok,
                       'constat': f"titre « {page.title()} », version chargée : {version_hors_ligne}, fichier témoin hors cache : {temoin_reseau}"})

        # 6. Les données de l'ancienne appli ne sont ni reprises ni effacées ; aucune erreur à l'écran.
        temoin = page.evaluate("() => localStorage.getItem('temoin-ancienne-appli')")
        etapes.append({'etape': "Données de l'ancienne appli et erreurs", 'reussi': temoin == 'présent' and not erreurs,
                       'constat': f"donnée témoin de l'ancienne appli : {temoin} ; erreurs relevées : {erreurs or 'aucune'}"})
        page.screenshot(path=str(R / 'essais' / 'captures' / 'passage_nouvelle_appli.png'))
        contexte.close()
finally:
    serveur.terminate()
    serveur.wait(timeout=10)
    shutil.rmtree(site, ignore_errors=True)
    shutil.rmtree(profil, ignore_errors=True)

DEPUIS = ANCIEN_CACHE if CIBLE == 'c50' else f'{ANCIEN_CACHE}, cible {CIBLE}'
ce_passage = {'depuis': DEPUIS, 'vers': NOUVEAU_CACHE, 'date': time.strftime('%Y-%m-%dT%H:%M:%S'),
              'reussis': sum(e['reussi'] for e in etapes), 'total': len(etapes), 'etapes': etapes}
fichier = R / 'essais' / f'rapport-{VERSION}-passage.json'
rapport = json.loads(fichier.read_text()) if fichier.exists() else {'version': VERSION, 'passages': []}
rapport['passages'] = [p for p in rapport.get('passages', []) if p['depuis'] != DEPUIS] + [ce_passage]
fichier.write_text(json.dumps(rapport, ensure_ascii=False, indent=2) + '\n')
for e in etapes:
    print(('RÉUSSI ' if e['reussi'] else 'ÉCHEC  ') + e['etape'] + ' — ' + e['constat'][:260])
print(f"Depuis {DEPUIS} : {ce_passage['reussis']} réussis sur {ce_passage['total']} — essais/{fichier.name}")
sys.exit(0 if ce_passage['reussis'] == ce_passage['total'] else 1)
