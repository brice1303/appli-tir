# QUATRIÈME CONTRÔLE (repris du troisième), rejoué : lot I (2) du premier passage : passage de la bêta 4 réellement utilisée à la bêta 5, à la même adresse (mon serveur 8097), page restée sur la bêta 4,
# ouverture sans réseau, liste du service worker. Puis lot H : correctifs (coups tirés, date d'un tir sur photo, cibles) et tir simulé.
import shutil, subprocess
import sys, importlib.util
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
O = charger('c4b4', 'c4-outils-b4.py')
from c4b4 import *

SITE = '/tmp/ce-b5/site/app'
B7 = 'http://localhost:8097/app/'
APP = '/home/claude/clone-tir/app'
fichiers_b5 = sorted(os.path.relpath(os.path.join(d, f), APP) for d, _, fs in os.walk(APP) for f in fs)
FINIR = """() => new Promise((ok) => { const pas = () => { const m = window.tir.etat().minuteur; if (!m) return ok('fin');
  const c = (s) => { const b = document.querySelector(s); if (b) b.click(); return !!b; };
  if (m.attente) { if (m.attente === 'gongs' && !m.valide) { c('[data-gong="0"]'); c('#btn-gongs-valider'); } c('#btn-min-suite'); } else c('#btn-min-passer');
  setTimeout(pas, 30); }; pas(); })"""

with sync_playwright() as pw:
    L = 'I'
    # remettre la bêta 4 à l'adresse (au cas où le script est relancé)
    shutil.rmtree(SITE); shutil.copytree('/tmp/beta4/app', SITE)
    s = S(pw, base=B7); A = s.page; A.clock.install() if False else None
    p = s.ouvrir(); v4 = p.evaluate('window.tir.version'); s.choisir('c50')
    s.lot('Lot passage', stock='200'); lot_id = s.base_de_donnees()['magasins']['munitions'][0]['id']
    s.arme('Arme passage', lot=lot_id); s.seance('2026-11-02', controlee=True, lieu='Stand')
    s.aller('#/tir', '#btn-essai'); imp = s.serie_simulee(3)
    p.wait_for_timeout(1500)
    sw4 = p.evaluate("navigator.serviceWorker.getRegistration().then(r => r && r.active ? r.active.state : null)"); caches4 = p.evaluate('caches.keys()')
    avant = s.base_de_donnees()
    compte = lambda b: {k: len(v) for k, v in b['magasins'].items()}
    note(L, 'bêta 4 utilisée pour de vrai : cible, lot, arme, séance, série simulée de 3 impacts ; service worker actif', v4 == '1.0.0-beta.4' and sw4 == 'activated' and caches4 == ['mouche-1.0.0-beta.4'] and compte(avant)['series'] == 1 and compte(avant)['impacts'] == 3 and compte(avant)['armes'] == 1 and compte(avant)['munitions'] == 1 and compte(avant)['carnet_tirs'] == 1, f"version {v4}, base v{avant['version']}, {compte(avant)}, caches {caches4}")
    s.aller('#/tir', '#btn-essai')   # la page A reste ouverte sur la bêta 4
    # --- la bêta 5 arrive à la même adresse
    shutil.copytree(APP, SITE, dirs_exist_ok=True)
    B = s.nouvelle(); B.clock.install(); versions = []   # horloge pilotée posée avant toute ouverture de la page B
    for k in range(4):
        s.ouvrir(page=B); B.wait_for_timeout(1800); versions.append(B.evaluate('window.tir.version'))
        if versions[-1] == '1.0.0-beta.5': break
    cachesB = B.evaluate('caches.keys()')
    note(L, 'la bêta 5 servie à la même adresse : reçue en deux ouvertures au plus, ancien cache supprimé', versions[-1] == '1.0.0-beta.5' and len(versions) <= 2 and cachesB == ['mouche-1.0.0-beta.5'], f'versions vues à chaque ouverture : {versions} ; caches : {cachesB}')
    apres = s.base_de_donnees(B)
    memes = all(sorted(json.dumps(x, sort_keys=True) for x in avant['magasins'][k]) == sorted(json.dumps(x, sort_keys=True) for x in apres['magasins'][k]) for k in ('series', 'impacts', 'armes', 'munitions', 'carnet_tirs', 'seances'))
    note(L, 'après le passage : base restée en version 1, séries, impacts, armes, lots, séances identiques ligne pour ligne', apres['version'] == 1 and memes, f"base v{apres['version']}, {compte(apres)} ; magasins : {sorted(apres['magasins'])}")
    s.page = B
    s.materiel(); li = s.listes()
    note(L, 'après le passage : l\'écran Matériel montre l\'arme, le lot (200 cartouches : un tir simulé n\'en sort pas) et la séance', len(li['armes']) == 1 and 'Arme passage' in li['armes'][0]['texte'] and len(li['lots']) == 1 and '200' in li['lots'][0]['texte'] and len(li['seances']) == 1, f"{[x['texte'] for x in li['armes'] + li['lots'] + li['seances']]}")
    s.aller('#/progression'); B.wait_for_timeout(200); nb_series = len(B.query_selector_all('[data-serie]'))
    note(L, 'après le passage : la série tirée en bêta 4 est dans la progression', nb_series == 1, nb_series)
    # la page A, restée sur la bêta 4, continue de marcher
    s.page = A
    vA = A.evaluate('window.tir.version'); perimee = A.query_selector('#page-perimee') is not None
    try:
        imp2 = s.serie_simulee(2); okA = True
    except Exception as ex:
        okA = False; imp2 = str(ex)[:200]
    bd = s.base_de_donnees(A)
    note(L, 'page restée ouverte sur la bêta 4 : elle tire et garde une série de 2 impacts après l\'arrivée de la bêta 5', vA == '1.0.0-beta.4' and not perimee and okA and compte(bd)['series'] == 2 and compte(bd)['impacts'] == 5 and bd['version'] == 1, f"version de la page {vA}, périmée : {perimee}, {compte(bd)} ; {'' if okA else imp2}")
    A.reload(); A.wait_for_function('window.tir && window.tir.etat().route'); A.wait_for_timeout(500)
    note(L, 'cette page rechargée passe en bêta 5', A.evaluate('window.tir.version') == '1.0.0-beta.5', A.evaluate('window.tir.version'))
    # le minuteur sur ces données : un match, cartouches sorties du lot de l'arme venue de la bêta 4
    s.page = B; s.aller('#/minuteur', '#liste-epreuves'); B.tap('[data-epreuve="821"]'); B.wait_for_selector('.feuille [data-action="demarrer"]'); B.tap('.feuille [data-action="demarrer"]'); B.wait_for_selector('#minuteur-cours')
    for _ in range(400):
        if B.query_selector('#btn-match-garder'): break
        m = B.evaluate('window.tir.etat().minuteur')
        if m is None: B.wait_for_timeout(50); continue
        if m['attente'] is None:
            if B.query_selector('#btn-min-passer'): B.wait_for_timeout(400); B.tap('#btn-min-passer')
            else: B.clock.run_for(int(m['reste_ms']) + 60)
        else:
            B.wait_for_timeout(400)
            if m['attente'] == 'gongs' and not m['valide']: B.tap('[data-gong="0"]'); B.tap('#btn-gongs-valider'); B.wait_for_selector('#btn-min-suite'); B.wait_for_timeout(400)
            B.tap('#btn-min-suite')
        B.wait_for_timeout(25)
    B.wait_for_function("!document.querySelector('.sourd')"); B.wait_for_timeout(450); B.tap('#btn-match-garder'); B.wait_for_selector('#liste-matchs'); bd = s.base_de_donnees(B)
    note(L, 'après le passage : match 821 gardé, 50 cartouches sorties du lot venu de la bêta 4 (200 → 150), base toujours en version 1', len(bd['magasins']['matchs']) == 1 and bd['magasins']['munitions'][0]['stock'] == 150 and bd['version'] == 1, f"stock {bd['magasins']['munitions'][0]['stock']} ; {B.inner_text('#minuteur-annonce')}")
    # --- liste du service worker et ouverture sans réseau
    B.wait_for_timeout(800)
    cache = sorted(u.split('/app/')[1] for u in B.evaluate("caches.open('mouche-1.0.0-beta.5').then(c => c.keys()).then(k => k.map(r => r.url))"))
    attendus = sorted(set(f for f in fichiers_b5 if f != 'sw.js') | {''})
    note(L, 'service worker : tous les fichiers de app/ (31, plus la page) sont gardés pour l\'usage sans réseau, rien d\'autre', set(attendus) <= set(cache) and not [c for c in cache if c not in attendus], f"{len(cache)} entrées ; manquants : {sorted(set(attendus) - set(cache))} ; en trop : {[c for c in cache if c not in attendus]}")
    # un son importé avant de couper le réseau
    B.tap('#btn-sons'); B.wait_for_selector('#son-fichier'); B.set_input_files('#son-fichier', '/tmp/ce-b5/sons/sifflet.wav'); B.wait_for_timeout(600)
    idson = [x for x in s.base_de_donnees(B)['magasins']['reglages'] if x['cle'] == 'sons'][0]['valeur'][0]['id']
    B.select_option('#son-chargez', f'son:{idson}'); B.wait_for_timeout(200); B.tap('.feuille [data-action="fermer"]'); B.wait_for_function("!document.querySelector('.voile')")
    s.ctx.set_offline(True)
    echecs = []; B.on('requestfailed', lambda r: echecs.append(r.url))
    B.reload(); B.wait_for_function('window.tir && window.tir.etat().route', timeout=8000); B.wait_for_selector('#liste-epreuves')
    hors = dict(version=B.evaluate('window.tir.version'), epreuves=len(B.query_selector_all('[data-epreuve]')), matchs=len(B.query_selector_all('[data-match]')))
    B.add_init_script(open('/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/outils.py').read().split('ESPION = r"""')[1].split('"""')[0])
    B.reload(); B.wait_for_selector('#liste-epreuves')
    B.tap('[data-epreuve="830"]'); B.wait_for_selector('.feuille [data-action="demarrer"]'); B.tap('.feuille [data-action="demarrer"]'); B.wait_for_selector('#minuteur-cours'); B.wait_for_function("window.tir.etat().minuteur")
    B.wait_for_timeout(450); B.tap('#btn-min-passer'); B.wait_for_timeout(300); m = B.evaluate('window.tir.etat().minuteur'); j = B.evaluate('window.tir.etat().sons'); au = B.evaluate('window.__audio')
    note(L, 'sans réseau, après rechargement : l\'appli s\'ouvre sur le minuteur, les trois épreuves et le match gardé sont là', hors['version'] == '1.0.0-beta.5' and hors['epreuves'] == 3 and hors['matchs'] == 1, hors)
    note(L, 'sans réseau : une épreuve démarre, « chargez » joue le son importé (relu du téléphone)', m['mot'] == 'CHARGEZ' and j[-1]['ok'] and j[-1]['son'].startswith('son:') and any(x['quoi'] == 'fichier' for x in au), f"{j[-1]} ; audio : {au[-1:]}")
    B.evaluate("location.hash = '#/tir'"); B.wait_for_selector('#btn-essai'); B.evaluate("location.hash = '#/materiel'"); B.wait_for_selector('#btn-arme-ajouter'); B.evaluate("location.hash = '#/progression'"); B.wait_for_timeout(300)
    note(L, 'sans réseau : Tir, Matériel, Progression s\'ouvrent ; aucune requête vers l\'extérieur de l\'appli pendant tout le lot', not s.dehors and B.query_selector('[data-serie]') is not None, f"hors appli : {s.dehors[:3]} ; requêtes échouées hors ligne : {len(echecs)} {sorted(set(e.split('/app/')[-1] for e in echecs))[:6]}")
    note(L, 'passage et hors ligne : console', not [x for x in s.logs if 'Failed to load resource' not in x and 'ERR_INTERNET' not in x and 'blocked by Playwright' not in x], s.logs[:5])
    s.ctx.set_offline(False); s.fermer()

    # ================= Lot H : correctifs et tir simulé, sur la bêta 5 du serveur de l'équipe =================
    L = 'H'
    s = S(pw, jour='2026-12-29T10:00:00', service_workers='block'); p = s.ouvrir(); p.wait_for_selector('[data-cible]')
    txt = p.inner_text('main'); nb = len(p.query_selector_all('[data-cible]'))
    note(L, 'choix de la cible : plus aucune mention « Dimensions à confirmer »', 'confirmer' not in txt.lower() and nb >= 6, f'{nb} cibles proposées')
    s.choisir('c50')
    # tir simulé : 5 coups, un impact défait, terminer, résultat recalculé par moi, série retrouvée
    s.essai_pret(); s.tirer(4)
    p.tap('#btn-defaire'); p.wait_for_function("window.tir.etat().tir.impacts.length === 3"); p.wait_for_timeout(300)
    s.tirer(2); imp = s.etat()['tir']['impacts']
    p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(150); r = s.resultat()
    g = groupement(imp); sc, mo = score(imp, modele('c50'))
    note(L, 'tir simulé : 6 coups dont 1 défait = 5 impacts ; groupement et score affichés = mon recalcul', nombre(r['impacts']) == 5 and abs(nombre(r['groupement']) - g) < 0.6 and nombre(r['score']) == sc and r['simule'], f"affiché : {r['impacts']}, {r['groupement']}, {r['score']} ; recalculé : {g:.1f} mm, {sc} points ; bandeau : {r['simule']}")
    note(L, 'tir simulé : pas de bouton « Ce tir date d\'un autre jour ? » (réservé aux photos)', p.query_selector('#btn-date') is None, '')
    s.aller('#/progression'); p.wait_for_timeout(200); n1 = len(p.query_selector_all('[data-serie]'))
    p.tap('[data-serie]'); p.wait_for_selector('#val-impacts'); r2 = s.resultat()
    note(L, 'la série se retrouve dans la progression et se rouvre avec les mêmes chiffres', n1 == 1 and r2['impacts'] == r['impacts'] and r2['groupement'] == r['groupement'] and r2['score'] == r['score'], f"{r2['impacts']} {r2['groupement']} {r2['score']}")
    # photo : boutons moins et plus, Annuler
    photo = '/tmp/ce-b4/photos/doubles_5.6_noir_1.png'
    res = s.donner(photo); ph = s.photo(); n = len(ph['impacts'])
    lab = p.evaluate("[document.querySelector('#btn-coups-moins').getAttribute('aria-label'), document.querySelector('#btn-coups-plus').getAttribute('aria-label'), document.querySelector('#photo-coups').value]")
    p.tap('#btn-coups-plus'); p.wait_for_timeout(120); v1 = p.input_value('#photo-coups'); e1 = p.inner_text('#photo-ecart') if p.query_selector('#photo-ecart') else ''
    p.tap('#btn-coups-plus'); p.wait_for_timeout(80); v2 = p.input_value('#photo-coups')
    p.tap('#btn-coups-moins'); p.tap('#btn-coups-moins'); p.tap('#btn-coups-moins'); p.wait_for_timeout(120); v3 = p.input_value('#photo-coups'); e3 = p.inner_text('#photo-ecart')
    note(L, 'photo : « plus » et « moins » changent les coups tirés d\'un en un, en partant du nombre d\'impacts trouvés, et l\'écart suit', res[0] == 'correction' and lab[2] == '' and [v1, v2, v3] == [str(n + 1), str(n + 2), str(n - 1)] and 'il en manque 1' in e1 and 'trop' in e3, f"{n} impacts trouvés ; champ : vide → {v1} → {v2} → {v3} ; noms : {lab[:2]} ; « {e1[:70]} » ; « {e3[:70]} »")
    p.fill('#photo-coups', '1'); p.tap('#btn-coups-moins'); p.wait_for_timeout(80); bas = p.input_value('#photo-coups')
    p.fill('#photo-coups', '999'); p.tap('#btn-coups-plus'); p.wait_for_timeout(80); haut = p.input_value('#photo-coups')
    p.fill('#photo-coups', 'abc'); p.tap('#btn-coups-plus'); p.wait_for_timeout(80); lettres = p.input_value('#photo-coups'); errv = p.evaluate("document.querySelector('#photo-coups-erreur').hidden")
    tailles = p.evaluate("[...document.querySelectorAll('#btn-coups-moins, #btn-coups-plus')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })")
    note(L, 'photo : bornes des boutons (1 au moins, 999 au plus), saisie fausse remplacée, boutons de 44 px au moins', bas == '1' and haut == '999' and lettres.isdigit() and errv and all(min(t) >= 44 for t in tailles), f'à 1, moins → {bas} ; à 999, plus → {haut} ; « abc », plus → {lettres} ; tailles {tailles}')
    p.fill('#photo-coups', ''); p.wait_for_timeout(80)
    m0 = ph['impacts'][0]; s.toucher_mm(m0['xMm'], m0['yMm']); n_retire = len(s.photo()['impacts']); p.tap('#btn-photo-annuler'); p.wait_for_timeout(150); n_annule = len(s.photo()['impacts'])
    note(L, 'photo : un rond retiré puis « Annuler » : l\'impact revient', n_retire == n - 1 and n_annule == n, f'{n} → {n_retire} → {n_annule}')
    s.valider_photo(); r = s.resultat(); ident = r['adresse'].split('/')[-1]
    # date du tir
    p.tap('#btn-date'); p.wait_for_selector('#serie-date'); d0 = p.input_value('#serie-date'); dmax = p.get_attribute('#serie-date', 'max')
    def dater(v):
        p.fill('#serie-date', v) if v else p.evaluate("document.querySelector('#serie-date').value = ''")
        p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(450)
        return p.query_selector('.voile:not(.parti)') is None, (p.inner_text('#serie-date-erreur') if p.query_selector('#serie-date-erreur') and not p.evaluate("document.querySelector('#serie-date-erreur').hidden") else None)
    futur = dater('2027-01-05'); vide = dater('')
    ok = dater('2026-11-15'); bd = s.base_de_donnees(); se = [x for x in bd['magasins']['series'] if x['mode'] == 'photo'][0]
    note(L, 'date d\'un tir sur photo : proposée = aujourd\'hui, demain refusé, vide refusé, avec un message', d0 == '2026-12-29' and dmax == '2026-12-29' and not futur[0] and futur[1] and not vide[0] and vide[1], f'{futur} {vide}')
    note(L, 'date corrigée au 15 novembre : gardée sur la série (jour et séance), affichée sur le résultat', ok[0] and se['debut_le'][:10] in ('2026-11-15', '2026-11-14') and se.get('date_corrigee') is True and [x.get('date_locale') for x in bd['magasins']['seances'] if x['id'] == se['seance_id']] == ['2026-11-15'] and '15 nov' in p.inner_text('main'), f"debut_le {se['debut_le']}, séance du {[x.get('date_locale') for x in bd['magasins']['seances'] if x['id'] == se['seance_id']]}, corrigée {se.get('date_corrigee')}")
    s.aller('#/progression'); p.wait_for_timeout(200); prog = p.inner_text('main')
    s.materiel(); carnet = ' '.join(s.listes()['carnet'])
    note(L, 'la date corrigée suit dans la progression et dans le carnet (dernière pratique)', '15 nov' in prog and '15 novembre 2026' in carnet, f"carnet : {carnet[-120:]}")
    note(L, 'correctifs et tir simulé : console et requêtes extérieures', not [x for x in s.logs if 'blocked by Playwright' not in x] and not s.dehors, f'{s.logs[:4]} {s.dehors[:2]}')
    s.fermer()
O.R[:] = O.R
O.sauver('c4-rejoue-passage-resultats.json')
