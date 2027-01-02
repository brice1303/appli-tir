# SECOND PASSAGE. Changement de fond annoncé par l'équipe : la bêta 4 ne monte plus la version de la base (elle reste en version 1) ;
# l'arme des versions précédentes est reprise à chaque ouverture. Mêmes scénarios qu'au premier passage, avec ce qui est maintenant attendu
# (une série tirée dans l'ancienne version restée ouverte, ou revenue, doit être gardée), plus quatre scénarios pour chercher ce que ce choix peut casser.
# Lot E : passage de la bêta 3 (version en ligne, extraite du dépôt par « git archive », lecture seule) à la bêta 4,
# à la même adresse locale (http://127.0.0.1:8094/appli-tir/), avec les en-têtes du site réel. Mon serveur (serveur.py)
# sert le dossier écrit dans un fichier « pointeur » : changer le pointeur, c'est mettre en ligne.
# Profil de navigateur gardé sur disque, navigateur fermé entre deux ouvertures, comme un téléphone.
import shutil, tempfile, traceback
from p2_outils import *
L = 'E'
URL = 'http://127.0.0.1:8094/appli-tir/'
POINTEUR = TMP + 'passage/pointeur.txt'
VB3, VB4 = TMP + 'passage/vb3/app', '/home/claude/clone-tir/app'
KW = dict(headless=True, viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR', timezone_id='Europe/Paris')
PHOTO = PHOTOS + 'ronds_9_noir.png'
LIRE = """async () => { const c = {}; for (const n of await caches.keys()) c[n] = (await (await caches.open(n)).keys()).length;
  const b = (await indexedDB.databases()).map((x) => x.name + ' v' + x.version);
  return { version: window.tir ? window.tir.version : null, ecrit: (document.querySelector('#version') || {}).innerText || null, caches: c, controle: !!navigator.serviceWorker.controller, base: b,
           sans_stockage: (document.querySelector('#sans-stockage') || {}).innerText || null }; }"""
SELECTION = lambda: sys.argv[1:] or ['principal', 'sans_arme', 'deux_onglets', 'retour', 'course', 'plusieurs_fiches', 'deux_onglets_b4', 'base_future']


def servir(d): open(POINTEUR, 'w').write(d)
def ouvrir(pw, profil, **plus): return pw.chromium.launch_persistent_context(profil, **{**KW, **plus})
def session(pw, profil, **plus): s = S(pw, ctx=ouvrir(pw, profil, **plus), base=URL); return s, s.page


def attendre_cache(p, nom, delai=15000):
    t = 0
    while t < delai and list(p.evaluate('caches.keys()')) != [nom]: p.wait_for_timeout(300); t += 300
    p.wait_for_timeout(800); return t


def installer_b3(pw, profil, arme=True, photo=True):
    """Dans la bêta 3 : une série simulée, une série d'après une photo de synthèse, une arme indiquée. Rend ce qui a été lu."""
    servir(VB3); s, p = session(pw, profil); s.ouvrir(); s.choisir('c50'); p.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000)
    imp = s.serie_simulee(3); out = {}
    if arme:
        p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.select_option('#arme-clic', '0.25|moa'); p.fill('#arme-distance', '25'); p.select_option('#arme-calibre', '9'); p.tap('.feuille [data-action="garder"]'); p.wait_for_selector('#arme-serie'); p.wait_for_timeout(300)
    out['simulee'] = s.resultat(); out['impacts_simulee'] = imp
    if photo:
        s.aller('#/photo', '#btn-photo-choisir'); r = s.donner(PHOTO); assert r[0] == 'correction', r
        out['impacts_photo'] = s.photo()['impacts']; s.valider_photo(); out['photo'] = s.resultat()
    s.aller('#/tir', '#btn-essai'); out['lu'] = p.evaluate(LIRE); out['base'] = s.base_de_donnees(); out['etat_arme'] = s.etat()['arme']
    s.ctx.close(); return out


def passer_en_b4(pw, profil):
    """Mise en ligne de la bêta 4, puis deux ouvertures. Rend (ce qui est lu à la 1re ouverture, délai, session de la 2e ouverture)."""
    servir(VB4); s, p = session(pw, profil); s.ouvrir(graine=False); p.wait_for_timeout(300); un = p.evaluate(LIRE); t = attendre_cache(p, 'mouche-1.0.0-beta.4'); un_apres = p.evaluate(LIRE); s.ctx.close()
    s, p = session(pw, profil); s.ouvrir(); p.wait_for_timeout(500)
    return un, un_apres, t, s, p


def memes_series(avant, apres):
    """Compare, champ par champ, les séries et les impacts gardés avant et après le passage."""
    ecarts = []
    for magasin in ('series', 'impacts', 'seances'):
        a = {x['id']: x for x in avant['magasins'][magasin]}; b = {x['id']: x for x in apres['magasins'][magasin]}
        if set(a) != set(b): ecarts.append(f"{magasin} : {len(a)} avant, {len(b)} après")
        for k in set(a) & set(b):
            if a[k] != b[k]: ecarts.append(f"{magasin} {k[:8]} : {[c for c in set(a[k]) | set(b[k]) if a[k].get(c) != b[k].get(c)]}")
    return ecarts


def principal(pw):
    profil = tempfile.mkdtemp(prefix='ce-b4-passage-')
    try:
        b3 = installer_b3(pw, profil)
        note(L, 'E01 bêta 3 installée : une série simulée, une série d\'après une photo de synthèse, une arme indiquée', b3['lu']['version'] == '1.0.0-beta.3' and list(b3['lu']['caches']) == ['mouche-1.0.0-beta.3'] and b3['lu']['base'] == ['tir v1'] and len(b3['base']['magasins']['series']) == 2 and b3['etat_arme'] and 'id' not in b3['etat_arme'],
             f"{b3['lu']} ; simulée : {b3['simulee']['impacts']} impacts, {b3['simulee']['groupement']}, {b3['simulee']['score']}, {b3['simulee']['reglage']}, {b3['simulee']['calcule']} ; photo : {b3['photo']['impacts']} impacts, {b3['photo']['groupement']}, {b3['photo']['score']}, {b3['photo']['reglage']} ; arme : {b3['etat_arme']}")
        # mes recalculs sur la bêta 3, pour être sûr de ce que je compare
        g1, (s1, _) = groupement(b3['impacts_simulee']), score(b3['impacts_simulee'], modele('c50'), 9); c1 = phrase_clics(b3['impacts_simulee'], 0.25, 'moa', 25)
        g2, (s2, _) = groupement(b3['impacts_photo']), score(b3['impacts_photo'], modele('c50'), 9); c2 = phrase_clics(b3['impacts_photo'], 0.25, 'moa', 25)
        note(L, 'E02 les résultats lus dans la bêta 3 sont ceux de mon recalcul', nombre(b3['simulee']['score']) == s1 and b3['simulee']['reglage'] == c1 and nombre(b3['photo']['score']) == s2 and b3['photo']['reglage'] == c2 and abs(nombre(b3['photo']['groupement']) - g2) < 0.51,
             f"simulée : {g1:.1f} mm, {s1} points, {c1} ; photo : {g2:.1f} mm, {s2} points, {c2}")
        un, un_apres, t, s, p = passer_en_b4(pw, profil)
        note(L, 'E03 constat : première ouverture après la mise en ligne', 'info', f"à l'ouverture : version {un['version']}, caches {un['caches']}, base {un['base']} ; {t / 1000:.1f} s plus tard : caches {un_apres['caches']}, version à l'écran toujours {un_apres['version']}, base {un_apres['base']} (la page ouverte ne change pas seule)")
        deux = p.evaluate(LIRE)
        note(L, 'E04 deuxième ouverture : la bêta 4 est à l\'écran, 28 fichiers gardés ; P2 : la base reste en version 1', deux['version'] == '1.0.0-beta.4' and deux['ecrit'] == 'Mouche · version 1.0 bêta 4' and deux['caches'] == {'mouche-1.0.0-beta.4': 28} and deux['base'] == ['tir v1'] and deux['sans_stockage'] is None, str(deux))
        b4 = s.base_de_donnees(); ecarts = memes_series(b3['base'], b4)
        note(L, 'E05 séries, impacts et séances : identiques champ par champ à ce que la bêta 3 avait gardé', not ecarts, f"{len(b4['magasins']['series'])} séries, {len(b4['magasins']['impacts'])} impacts ; écarts : {ecarts or 'aucun'}")
        s.aller('#/progression', '[data-serie]'); lignes = p.query_selector_all('[data-serie]'); nb = len(lignes); res = {}
        for k, cle in enumerate(('photo', 'simulee')):
            s.aller('#/progression', '[data-serie]'); p.query_selector_all('[data-serie]')[k].tap(); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(150); res[cle] = s.resultat()
        diff = {cle: [c for c in ('impacts', 'groupement', 'score', 'mouches', 'ecart', 'reglage', 'calcule', 'simule') if res[cle][c] != b3[cle][c]] for cle in res}
        note(L, 'E06 les deux séries s\'affichent à l\'identique : impacts, groupement, score, centre du groupement, réglage, arme', nb == 2 and not any(diff.values()), f"{nb} séries ; différences : {diff} ; simulée : {res['simulee']['score']}, {res['simulee']['reglage']}, {res['simulee']['calcule']} ; photo : {res['photo']['score']}, {res['photo']['reglage']}")
        b4b = s.base_de_donnees(); ecarts = memes_series(b3['base'], b4b)
        note(L, 'E07 avoir rouvert les séries dans la bêta 4 ne les a pas modifiées', not ecarts, str(ecarts or 'aucun écart'))
        s.materiel(); li = s.listes(); f = b4b['magasins']['armes']; ea = s.etat()['arme']; regl = next(r['valeur'] for r in b4b['magasins']['reglages'] if r['cle'] == 'arme')
        ok = len(f) == 1 and f[0]['nom'] == 'Mon arme' and f[0]['clicValeur'] == 0.25 and f[0]['clicUnite'] == 'moa' and f[0]['distanceM'] == 25 and f[0]['calibreMm'] == 9 and f[0]['munition_id'] is None and ea['id'] == f[0]['id'] == regl['id'] and li['armes'][0]['texte'] == 'Mon arme 1/4 de minute d\'angle, 25 m, 9 mm Par défaut'
        note(L, 'E08 l\'arme de la bêta 3 est devenue une fiche « Mon arme », par défaut, avec les mêmes valeurs', ok, f"liste : {[a['texte'] for a in li['armes']]} ; fiche : {[(x['nom'], x['clicValeur'], x['clicUnite'], x['distanceM'], x['calibreMm']) for x in f]} ; lots : {len(li['lots'])}, séances : {len(li['seances'])} ; carnet : {li['carnet']}")
        s.cap('E_materiel_apres_passage')
        journal = list(s.logs); s.ctx.close()
        for k in range(3):
            s, p = session(pw, profil); s.ouvrir(); p.wait_for_timeout(300); journal += s.logs
            if k == 2: n = len(s.base_de_donnees()['magasins']['armes']); s.materiel(); li = s.listes(); v = p.evaluate(LIRE)
            s.ctx.close()
        note(L, 'E09 trois réouvertures de plus : toujours une seule fiche d\'arme, toujours par défaut', n == 1 and len(li['armes']) == 1 and 'Par défaut' in li['armes'][0]['texte'] and v['base'] == ['tir v1'], f"{n} fiche(s) ; {[a['texte'] for a in li['armes']]}")
        s, p = session(pw, profil); s.ouvrir(); s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTO); calibre = p.input_value('#photo-calibre'); s.valider_photo(); r = s.resultat()
        p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); case = p.is_checked('#arme-garder') if p.query_selector('#arme-garder') else None; p.fill('#arme-distance', '50'); p.tap('.feuille [data-action="garder"]'); s.feuille_fermee(); p.wait_for_timeout(250)
        bd = s.base_de_donnees(); f = bd['magasins']['armes']
        note(L, 'E10 après le passage : une nouvelle série d\'après photo prend « Mon arme » ; régler sa distance (case « Garder aussi » cochée d\'office) met la fiche à jour sans doublon', case is True and len(bd['magasins']['series']) == 3 and 'Mon arme · 1/4 de minute d\'angle, 25 m, 9 mm' in r['calcule'] and calibre == '9' and len(f) == 1 and f[0]['distanceM'] == 50, f"{len(bd['magasins']['series'])} séries ; « {r['calcule']} » ; taille des trous proposée : {calibre} ; fiches : {[(x['nom'], x['distanceM']) for x in f]}")
        journal += s.logs; s.ctx.close()
        note(L, 'E11 console pendant tout le passage', not journal, str(journal[:4]))
        # sans réseau : aucune requête ne peut sortir (mandataire muet), et mon serveur ne sert plus rien
        servir(TMP + 'passage/inexistant'); s, p = session(pw, profil, args=['--proxy-server=http://127.0.0.1:9', '--proxy-bypass-list=<-loopback>'])
        try:
            s.ouvrir(graine=False); p.wait_for_timeout(500); h = p.evaluate(LIRE); avant_temoin = list(s.logs); temoin = p.evaluate("fetch('temoin-hors-cache.txt').then((r) => r.status).catch(() => 'échec')"); p.wait_for_timeout(200); del s.logs[len(avant_temoin):]   # ma propre demande témoin écrit une erreur 503 dans la console : je la retire
            s.aller('#/progression', '[data-serie]'); nb = len(p.query_selector_all('[data-serie]')); s.materiel(); li = s.listes()
            s.aller('#/photo', '#btn-photo-choisir'); r = s.donner(PHOTO); s.valider_photo(); imp = s.serie_simulee(2)
            note(L, 'E12 sans réseau après le passage : la bêta 4 s\'ouvre, séries et matériel là, photo et tir simulé possibles', h['version'] == '1.0.0-beta.4' and h['base'] == ['tir v1'] and temoin in (503, 'échec') and nb == 3 and len(li['armes']) == 1 and r[0] == 'correction' and len(s.base_de_donnees()['magasins']['series']) == 5 and not s.logs, f"{h} ; fichier témoin hors cache : {temoin} ; {nb} séries, {len(li['armes'])} arme ; console : {s.logs[:3]}")
        except Exception as ex: note(L, 'E12 sans réseau après le passage', False, str(ex)[:400])
        s.ctx.close()
    finally:
        shutil.rmtree(profil, ignore_errors=True); servir(VB4)


def sans_arme(pw):
    profil = tempfile.mkdtemp(prefix='ce-b4-passage-')
    try:
        b3 = installer_b3(pw, profil, arme=False)
        un, un_apres, t, s, p = passer_en_b4(pw, profil); v = p.evaluate(LIRE); bd = s.base_de_donnees(); ecarts = memes_series(b3['base'], bd)
        s.materiel(); li = s.listes(); texte = p.inner_text('main')
        ok = v['version'] == '1.0.0-beta.4' and v['base'] == ['tir v1'] and not bd['magasins']['armes'] and s.etat()['arme'] is None and not any(r['cle'] == 'arme' for r in bd['magasins']['reglages']) and 'Aucune arme' in texte and not ecarts
        note(L, 'E20 téléphone sans arme indiquée : après le passage, aucune fiche créée, aucune arme, séries identiques', ok, f"{v} ; fiches : {len(bd['magasins']['armes'])} ; écarts de séries : {ecarts or 'aucun'}")
        s.aller('#/progression', '[data-serie]'); p.query_selector_all('[data-serie]')[-1].tap(); p.wait_for_selector('#val-impacts'); r = s.resultat()
        note(L, 'E21 sans arme : la série simulée s\'affiche comme avant, et propose d\'indiquer l\'arme', all(r[c] == b3['simulee'][c] for c in ('impacts', 'groupement', 'score', 'ecart')) and 'Indique ton arme' in r['reglage_texte'] and not s.logs, f"{r['impacts']} impacts, {r['groupement']}, {r['score']} ; {r['reglage_texte'][:60]} ; console : {s.logs[:3]}")
        p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '25'); p.tap('.feuille [data-action="garder"]'); s.feuille_fermee(); p.wait_for_timeout(250); f = s.base_de_donnees()['magasins']['armes']
        note(L, 'E22 sans arme : l\'indiquer après le passage crée une seule fiche « Mon arme », par défaut', len(f) == 1 and f[0]['nom'] == 'Mon arme' and s.etat()['arme']['id'] == f[0]['id'], str([(x['nom'], x['distanceM']) for x in f]))
        s.ctx.close()
    finally:
        shutil.rmtree(profil, ignore_errors=True); servir(VB4)


def arme_en_b3(s, p, distance, calibre='9'):
    """Dans une page de la bêta 3 : la feuille « Ton arme » d'un résultat, avec une autre distance. La bêta 3 réécrit alors l'arme sans identifiant."""
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', distance); p.select_option('#arme-calibre', calibre); p.tap('.feuille [data-action="garder"]'); p.wait_for_function("!document.querySelector('.voile')"); p.wait_for_timeout(300)


def deux_onglets(pw):
    profil = tempfile.mkdtemp(prefix='ce-b4-passage-')
    try:
        b3 = installer_b3(pw, profil)
        servir(VB3); s, a = session(pw, profil); s.ouvrir(page=a); b = s.nouvelle(); s.ouvrir(page=b); va, vb = a.evaluate(LIRE), b.evaluate(LIRE)
        servir(VB4)                                    # la mise en ligne, pendant que deux onglets sont ouverts sur la bêta 3
        b.reload(); b.wait_for_function('window.tir && window.tir.etat().route'); b.wait_for_timeout(300); vb1 = b.evaluate(LIRE); t = attendre_cache(b, 'mouche-1.0.0-beta.4')
        b.reload(); b.wait_for_function('window.tir && window.tir.etat().route'); b.wait_for_timeout(800); vb2 = b.evaluate(LIRE)
        note(L, 'E30 deux onglets ouverts sur la bêta 3, mise en ligne, l\'onglet B est rechargé deux fois : il passe en bêta 4 ; P2 : la base reste en version 1', vb2['version'] == '1.0.0-beta.4' and vb2['base'] == ['tir v1'] and vb2['sans_stockage'] is None,
             f"départ : A {va['version']}, B {vb['version']} ; B après 1er rechargement : {vb1['version']} ; B après 2e : {vb2['version']}, base {vb2['base']}, avertissement « sans stockage » : {vb2['sans_stockage']}")
        s.page = b; bd = s.base_de_donnees(page=b); ecarts = memes_series(b3['base'], bd); s.materiel(); li = s.listes()
        note(L, 'E31 onglet B (bêta 4) : séries identiques, une seule fiche « Mon arme » par défaut', not ecarts and len(li['armes']) == 1 and 'Par défaut' in li['armes'][0]['texte'], f"écarts : {ecarts or 'aucun'} ; {[x['texte'] for x in li['armes']]}")
        # L'onglet A est resté sur la bêta 3. Que voit-on si on s'en sert ?
        s.page = a; a.evaluate("location.hash = '#/progression'"); a.wait_for_timeout(1200); nb_a = len(a.query_selector_all('[data-serie]'))
        a.evaluate("location.hash = '#/tir'"); a.wait_for_timeout(800); va2 = a.evaluate(LIRE)
        note(L, 'E32 P2 : l\'onglet A, resté en bêta 3, montre toujours les séries, sans avertissement', va2['version'] == '1.0.0-beta.3' and nb_a == 2 and va2['sans_stockage'] is None and a.query_selector('#page-perimee') is None, f"version {va2['version']} ; Progression y montre {nb_a} série(s) ; avertissement : {va2['sans_stockage']}")
        a.wait_for_selector('#btn-essai', timeout=4000); imp = s.serie_simulee(2); a.wait_for_timeout(300); gardee_a = a.inner_text('#val-impacts')
        s.page = b; s.aller('#/progression', '[data-serie]'); nb_b = len(b.query_selector_all('[data-serie]')); n_base = len(s.base_de_donnees(page=b)['magasins']['series'])
        note(L, 'E33 (défaut m12) une série tirée dans l\'onglet A (bêta 3) après le passage de l\'onglet B est gardée, et se voit dans la bêta 4', n_base == 3 and nb_b == 3, f"série de {gardee_a} impacts tirée dans l'onglet A ; base : {n_base} séries ; Progression de l'onglet B (bêta 4) : {nb_b} séries")
        # Dans l'onglet A (bêta 3), l'arme est changée : la bêta 3 la réécrit sans identifiant.
        s.page = a; arme_en_b3(s, a, '100'); brut = next(r_['valeur'] for r_ in s.base_de_donnees(page=a)['magasins']['reglages'] if r_['cle'] == 'arme')
        b.reload(); b.wait_for_function('window.tir && window.tir.etat().route'); b.wait_for_timeout(600); s.page = b; bd2 = s.base_de_donnees(page=b); f = bd2['magasins']['armes']; eb = s.etat(page=b)['arme']
        note(L, 'E36 P2 : arme changée depuis l\'onglet resté en bêta 3 (100 m) : au rechargement de la bêta 4, la fiche « Mon arme » a suivi, sans doublon', 'id' not in brut and len(f) == 1 and f[0]['nom'] == 'Mon arme' and f[0]['distanceM'] == 100 and eb['id'] == f[0]['id'] and eb['distanceM'] == 100, f"réglage écrit par la bêta 3 : {brut} ; fiches après rechargement de la bêta 4 : {[(x['nom'], x['distanceM'], x['calibreMm']) for x in f]} ; arme de l'appli : {eb}")
        a.reload(); a.wait_for_function('window.tir && window.tir.etat().route'); a.wait_for_timeout(600); va3 = a.evaluate(LIRE); bd3 = s.base_de_donnees(page=a)
        ecarts = [e_ for e_ in memes_series(b3['base'], bd3) if not e_.startswith(('series : 2 avant, 3', 'impacts', 'seances'))]
        note(L, 'E34 onglet A rechargé : bêta 4, trois séries, les deux d\'avant intactes hors l\'arme que la bêta 3 leur a redonnée', va3['version'] == '1.0.0-beta.4' and len(bd3['magasins']['series']) == 3 and len(bd3['magasins']['armes']) == 1 and all('arme' in e_ or 'distance_m' in e_ or 'modifie_le' in e_ for e_ in ecarts), f"{va3['version']} ; {len(bd3['magasins']['series'])} séries ; fiches : {len(bd3['magasins']['armes'])} ; champs changés dans les séries d'avant : {ecarts or 'aucun'}")
        note(L, 'E35 console des deux onglets', not s.logs, str(s.logs[:6]))
        s.ctx.close()
    finally:
        shutil.rmtree(profil, ignore_errors=True); servir(VB4)


def retour(pw):
    """L'ancienne version revient une fois après le passage (retour en arrière du site, que la règle du projet interdit maintenant)."""
    profil = tempfile.mkdtemp(prefix='ce-b4-passage-')
    try:
        b3 = installer_b3(pw, profil)
        un, un_apres, t, s, p = passer_en_b4(pw, profil); bd4 = s.base_de_donnees(); s.ctx.close()
        servir(VB3)                                     # l'ancienne version revient à la même adresse
        s, p = session(pw, profil); s.ouvrir(graine=False); p.wait_for_timeout(300); x1 = p.evaluate(LIRE); attendre_cache(p, 'mouche-1.0.0-beta.3'); s.ctx.close()
        s, p = session(pw, profil); s.ouvrir(); p.wait_for_timeout(1500); x2 = p.evaluate(LIRE); ecran = (p.evaluate('location.hash'), p.inner_text('h1'))
        p.evaluate("location.hash = '#/progression'"); p.wait_for_timeout(800); nb = len(p.query_selector_all('[data-serie]'))
        note(L, 'E40 P2 : la bêta 3 revenue sur les données de la bêta 4 s\'ouvre sur l\'accueil, pas sur un premier lancement', x2['version'] == '1.0.0-beta.3' and ecran[0] in ('#/tir', '') and x2['base'] == ['tir v1'] and x2['sans_stockage'] is None, f"1re ouverture : version {x1['version']} ; 2e : version {x2['version']}, base {x2['base']}, écran {ecran}, avertissement {x2['sans_stockage']}")
        note(L, 'E41 (défaut m12) la bêta 3 revenue montre les séries du tireur', nb == 2, f"{nb} série(s) affichée(s) sur 2")
        p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#btn-essai', timeout=5000); s.serie_simulee(2); gardee = p.inner_text('#val-impacts'); arme_en_b3(s, p, '75', '5.6'); logs3 = list(s.logs)
        s.ctx.close()
        servir(VB4)                                     # la bêta 4 revient
        s, p = session(pw, profil); s.ouvrir(graine=False); attendre_cache(p, 'mouche-1.0.0-beta.4'); s.ctx.close()
        s, p = session(pw, profil); s.ouvrir(); p.wait_for_timeout(600); y = p.evaluate(LIRE); bd = s.base_de_donnees(); ecarts = [e_ for e_ in memes_series(bd4, bd) if not e_.startswith(('series : 2 avant, 3', 'impacts', 'seances'))]; f = bd['magasins']['armes']
        note(L, 'E42 la bêta 4 revenue : les séries d\'avant sont intactes hors l\'arme que la bêta 3 leur a redonnée', y['version'] == '1.0.0-beta.4' and y['base'] == ['tir v1'] and all('arme' in e_ or 'distance_m' in e_ or 'score_total' in e_ for e_ in ecarts), f"{y['version']}, base {y['base']} ; {len(bd['magasins']['series'])} séries ; champs changés : {ecarts or 'aucun'}")
        note(L, 'E43 (défaut m12) une série tirée pendant que la bêta 3 était revenue est gardée et se voit dans la bêta 4', len(bd['magasins']['series']) == 3, f"pendant le retour de la bêta 3 : série de {gardee} impacts ; au retour de la bêta 4 : {len(bd['magasins']['series'])} séries dans la base (2 avant)")
        note(L, 'E44 P2 : l\'arme changée depuis la bêta 3 revenue (75 m, .22) se retrouve dans la fiche « Mon arme », sans doublon', len(f) == 1 and f[0]['nom'] == 'Mon arme' and f[0]['distanceM'] == 75 and f[0]['calibreMm'] == 5.6 and s.etat()['arme']['id'] == f[0]['id'], f"fiches : {[(x['nom'], x['distanceM'], x['calibreMm']) for x in f]} ; arme de l'appli : {s.etat()['arme']}")
        s.materiel(); li = s.listes(); note(L, 'E45 console pendant le retour de la bêta 3 puis de la bêta 4', not logs3 and not s.logs, f"bêta 3 : {logs3[:3]} ; bêta 4 : {s.logs[:3]} ; Matériel : {[x['texte'] for x in li['armes']]}")
        s.ctx.close()
    finally:
        shutil.rmtree(profil, ignore_errors=True); servir(VB4)


REGLER_B3 = """(arme) => new Promise((ok, ko) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const b = d.result, t = b.transaction(['reglages', 'armes'], 'readwrite');
  t.objectStore('armes').clear(); t.objectStore('reglages').put({ cle: 'arme', valeur: arme, modifie_le: new Date().toISOString() }); t.oncomplete = () => { b.close(); ok(true); }; t.onerror = () => ko(t.error); }; d.onerror = () => ko(d.error); })"""


def course(pw):
    """Deux onglets de la bêta 4 s'ouvrent au même instant sur des données laissées par la bêta 3 (une arme sans fiche)."""
    mesures = []
    # Trois fois le vrai parcours : bêta 3 installée et utilisée, mise en ligne, première ouverture (encore la bêta 3), puis deux onglets ouverts à la suite sans attendre.
    for essai in range(3):
        profil = tempfile.mkdtemp(prefix='ce-b4-passage-')
        try:
            b3 = installer_b3(pw, profil, photo=False)
            servir(VB4); s, p = session(pw, profil); s.ouvrir(graine=False); attendre_cache(p, 'mouche-1.0.0-beta.4'); s.ctx.close()
            s, a = session(pw, profil); b = s.nouvelle()
            a.goto(URL, wait_until='commit'); b.goto(URL, wait_until='commit')
            for q in (a, b): q.wait_for_function('window.tir && window.tir.etat().route')
            a.wait_for_timeout(800); f = s.base_de_donnees(page=a)['magasins']['armes']; ea, eb = s.etat(page=a)['arme'], s.etat(page=b)['arme']
            mesures.append(dict(cas=f'vraies données de la bêta 3, essai {essai + 1}', fiches=[x['nom'] for x in f], meme_arme=bool(ea and eb and ea['id'] == eb['id'])))
            if essai == 2:
                # Six essais de plus dans ce même navigateur : l'état laissé par la bêta 3 (arme sans identifiant, aucune fiche) est remis à la main
                # dans la base, puis les deux onglets sont rechargés au même instant par un signal commun.
                c = s.nouvelle(); c.goto(URL + 'manifest.webmanifest')
                for k in range(6):
                    for q in (a, b): q.evaluate("() => { window.__signal = new BroadcastChannel('contre-essai'); window.__signal.onmessage = () => location.reload(); }")
                    c.evaluate(REGLER_B3, dict(clicValeur=0.25, clicUnite='moa', distanceM=25, calibreMm=9)); c.evaluate("new BroadcastChannel('contre-essai').postMessage('recharger')")
                    for q in (a, b): q.wait_for_timeout(250); q.wait_for_function('window.tir && window.tir.etat().route && !window.__signal')
                    a.wait_for_timeout(700); f = s.base_de_donnees(page=c)['magasins']['armes']; ea, eb = s.etat(page=a)['arme'], s.etat(page=b)['arme']
                    mesures.append(dict(cas=f'état remis à la main, rechargement au même instant, essai {k + 1}', fiches=[x['nom'] for x in f], meme_arme=bool(ea and eb and ea['id'] == eb['id'])))
            s.ctx.close()
        finally:
            shutil.rmtree(profil, ignore_errors=True); servir(VB4)
    doubles = [m for m in mesures if len(m['fiches']) != 1 or not m['meme_arme']]
    note(L, 'E50 P2 : deux onglets de la bêta 4 ouverts au même instant sur une arme laissée par la bêta 3 : une seule fiche « Mon arme », la même pour les deux onglets', not doubles, f"{len(doubles)} essai(s) sur {len(mesures)} avec deux fiches ou deux armes différentes : {mesures}")


def plusieurs_fiches(pw):
    """Bêta 3 et bêta 4 ouvertes ensemble alors que la bêta 4 a déjà plusieurs fiches d'arme."""
    profil = tempfile.mkdtemp(prefix='ce-b4-passage-')
    try:
        b3 = installer_b3(pw, profil)
        servir(VB3); s, a = session(pw, profil); s.ouvrir(page=a)                      # onglet A : bêta 3, gardé ouvert
        servir(VB4); b = s.nouvelle(); s.ouvrir(page=b); attendre_cache(b, 'mouche-1.0.0-beta.4'); b.reload(); b.wait_for_function('window.tir && window.tir.etat().route'); b.wait_for_timeout(500)
        s.page = b; vb = b.evaluate(LIRE); s.arme('Carabine 22', '0.125|moa', '50', '5.6'); f0 = [(x['nom'], x['distanceM'], x['calibreMm']) for x in sorted(s.base_de_donnees(page=b)['magasins']['armes'], key=lambda x: x['cree_le'])]; defaut0 = s.etat(page=b)['arme']['nom']
        # Onglet A (bêta 3) : une série, puis « Ton arme » avec des valeurs qui ne sont celles d'aucune fiche.
        s.page = a; a.evaluate("location.hash = '#/tir'"); a.wait_for_selector('#btn-essai'); s.serie_simulee(2); arme_en_b3(s, a, '200', '11.5')
        b.reload(); b.wait_for_function('window.tir && window.tir.etat().route'); b.wait_for_timeout(600); s.page = b
        f1 = [(x['nom'], x['distanceM'], x['calibreMm']) for x in sorted(s.base_de_donnees(page=b)['magasins']['armes'], key=lambda x: x['cree_le'])]; defaut1 = s.etat(page=b)['arme']; s.materiel(); li = s.listes()
        note(L, 'E51 constat P2 : bêta 4 avec deux fiches, arme changée depuis un onglet resté en bêta 3 (200 m, .45)', 'info', f"bêta 4 : {vb['version']} ; avant : fiches {f0}, par défaut « {defaut0} » ; après rechargement de la bêta 4 : fiches {f1}, par défaut « {defaut1['nom']} » ; liste : {[x['texte'] for x in li['armes']]}")
        note(L, 'E52 P2 : dans ce cas, aucune fiche existante n\'est réécrite et l\'arme par défaut a un identifiant', f1[:2] == f0 and defaut1.get('id') is not None and len(f1) <= 3, f"fiches d'avant intactes : {f1[:2] == f0} ; {len(f1)} fiches")
        # La même chose, mais la bêta 3 réécrit des valeurs égales à celles d'une fiche qui n'est pas l'arme par défaut.
        s.page = a; arme_en_b3(s, a, '50', '5.6'); a.wait_for_timeout(200)
        s.page = a; p3 = a; p3.tap('#btn-arme'); p3.wait_for_selector('#arme-distance'); p3.select_option('#arme-clic', '0.125|moa'); p3.tap('.feuille [data-action="garder"]'); p3.wait_for_function("!document.querySelector('.voile')"); p3.wait_for_timeout(300)
        b.reload(); b.wait_for_function('window.tir && window.tir.etat().route'); b.wait_for_timeout(600)
        f2 = [(x['nom'], x['distanceM'], x['calibreMm']) for x in sorted(s.base_de_donnees(page=b)['magasins']['armes'], key=lambda x: x['cree_le'])]; defaut2 = s.etat(page=b)['arme']
        note(L, 'E53 P2 : la bêta 3 réécrit des valeurs égales à celles de la fiche « Carabine 22 » : cette fiche devient l\'arme par défaut, aucune fiche n\'est créée', f2 == f1 and defaut2['nom'] == 'Carabine 22', f"fiches {f2} ; par défaut « {defaut2['nom']} »")
        note(L, 'E54 console', not s.logs, str(s.logs[:4]))
        s.ctx.close()
    finally:
        shutil.rmtree(profil, ignore_errors=True); servir(VB4)


def deux_onglets_b4(pw):
    """Deux onglets de la bêta 4, deux armes ; l'arme est changée dans l'un."""
    s = S(pw, base=URL); a = s.ouvrir(); s.choisir('c50'); s.lot('Lot A', '9', '100', ''); s.lot('Lot B', '5.6', '100', ''); lots = {l['designation']: l['id'] for l in s.base_de_donnees()['magasins']['munitions']}
    s.arme('Arme A', '0.25|moa', '25', '9', lot=lots['Lot A']); s.arme('Arme B', '0.125|moa', '50', '5.6', lot=lots['Lot B'])
    b = s.nouvelle(); s.ouvrir(page=b); b.wait_for_selector('#arme-en-cours'); avant = (a.evaluate("window.tir.etat().arme.nom"), b.inner_text('#arme-en-cours'))
    s.aller('#/tir', '#btn-changer-arme'); a.tap('#btn-changer-arme'); a.wait_for_selector('.feuille'); idB = next(x['id'] for x in s.base_de_donnees()['magasins']['armes'] if x['nom'] == 'Arme B'); a.tap(f'.feuille [data-action="fiche:{idB}"]'); s.feuille_fermee()
    # onglet B, sans le recharger : il affiche toujours l'ancienne arme ; une série d'après photo y est gardée
    b.evaluate("location.hash = '#/progression'"); b.wait_for_timeout(200); b.evaluate("location.hash = '#/tir'"); b.wait_for_selector('#arme-en-cours'); vu_b = b.inner_text('#arme-en-cours')
    s.page = b; s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTO); nom_photo = b.inner_text('#photo-arme'); n = len(s.photo()['impacts']); s.valider_photo(); r = s.resultat(); st = {l['designation']: l['stock'] for l in s.base_de_donnees(page=b)['magasins']['munitions']}
    note(L, 'E55 constat P2 : deux onglets en bêta 4, arme changée dans l\'onglet A (« Arme B »)', 'info', f"avant : A « {avant[0]} », B « {avant[1]} » ; l'onglet B, non rechargé, affiche encore « {vu_b} », l'écran photo y dit « {nom_photo} », et la série y est comptée pour : « {r['calcule']} » ; stocks : {st}")
    note(L, 'E56 P2 : dans l\'onglet B, la série est comptée pour l\'arme que cet onglet affiche, et c\'est le lot de cette arme qui baisse (rien n\'est mêlé)', 'Arme A' in vu_b and 'Arme A' in nom_photo and 'Arme A · ' in r['calcule'] and st == {'Lot A': 100 - n, 'Lot B': 100}, f"{r['calcule']} ; {st}")
    b.goto(URL); b.wait_for_function('window.tir && window.tir.etat().route'); b.wait_for_selector('#arme-en-cours'); apres = b.inner_text('#arme-en-cours')
    note(L, 'E57 P2 : une fois rechargé, l\'onglet B prend l\'arme choisie dans l\'onglet A', apres == 'Arme : Arme B' and len(s.base_de_donnees(page=b)['magasins']['armes']) == 2, apres)
    note(L, 'E58 console des deux onglets', not s.logs, str(s.logs[:4]))
    s.fermer()


def base_future(pw):
    """Le jour où une version suivante montera la base en version 2 : que fait une page de la bêta 4 ?"""
    MONTER = "() => new Promise((ok, ko) => { const d = indexedDB.open('tir', 2); d.onupgradeneeded = () => {}; d.onsuccess = () => { d.result.close(); ok(true); }; d.onerror = () => ko(d.error); d.onblocked = () => ok('bloquée'); })"
    # 1. page ouverte APRÈS la montée de version
    s = S(pw, base=URL); p = s.ouvrir(); s.choisir('c50'); s.serie_simulee(2)
    s.aller('#/tir', '#btn-essai'); p.evaluate(MONTER); p.wait_for_timeout(600); pendant = p.inner_text('main').replace('\n', ' ')[:200]; titre = p.title()
    note(L, 'E60 P2 (défaut m12, F36) : la base monte en version 2 pendant que la page est ouverte : la page dit que l\'appli a été mise à jour et demande de recharger', p.query_selector('#page-perimee') is not None and 'L\'appli a été mise à jour. Cette page vient d\'une version plus ancienne : recharge-la pour continuer.' in pendant and 'Tes séries sont gardées et t\'attendent.' in pendant and p.query_selector('#btn-recharger') is not None, f"titre « {titre} » ; écran : « {pendant} »")
    s.cap('E_page_perimee')
    p.tap('#btn-recharger'); p.wait_for_timeout(1500); apres = p.inner_text('#appli').replace('\n', ' ')[:260]; memoire = p.evaluate("window.tir ? window.tir.etat().route : null")
    note(L, 'E61 P2 : page de la bêta 4 ouverte sur une base déjà en version 2 : elle ne travaille pas en mémoire et ne se présente pas comme un premier lancement ; elle dit quoi faire', 'Choisis ta cible' not in apres and 'ne seront pas gardées' not in apres and ('recharge' in apres.lower() or 'mise à jour' in apres.lower() or 'version plus ancienne' in apres.lower()), f"écran après « Recharger l'appli » : « {apres} » ; console : {s.logs[:2]}")
    note(L, 'E61b constat : dans ce cas simulé, recharger redonne la même page, puisqu\'aucune version plus récente de l\'appli n\'existe ; le jour venu, le rechargement amènera la nouvelle version', 'info', apres[:120])
    s.fermer()
    # 2. montée de version en plein tir : la série en cours est-elle gardée pour plus tard ?
    s = S(pw, base=URL); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2); p.evaluate(MONTER); p.wait_for_timeout(600); ecran = p.inner_text('#appli').replace('\n', ' ')[:120]
    brouillon = p.evaluate("() => new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const q = d.result.transaction('reglages').objectStore('reglages').get('brouillon'); q.onsuccess = () => { d.result.close(); ok(q.result ? q.result.valeur.impacts.length : 0); }; }; })")
    note(L, 'E62 P2 : montée de version en plein tir (2 impacts comptés) : la page s\'arrête sur le message de mise à jour, et les 2 impacts sont dans la série interrompue gardée', p.query_selector('#page-perimee') is not None and brouillon == 2, f"écran : « {ecran} » ; impacts gardés dans la série interrompue : {brouillon}")
    s.fermer()


with sync_playwright() as pw:
    for nom in SELECTION():
        try: {'principal': principal, 'sans_arme': sans_arme, 'deux_onglets': deux_onglets, 'retour': retour, 'course': course, 'plusieurs_fiches': plusieurs_fiches, 'deux_onglets_b4': deux_onglets_b4, 'base_future': base_future}[nom](pw)
        except Exception: note(L, f'E exception du script ({nom})', False, traceback.format_exc()[-1100:])
sauver('lot_e_resultats' + ('_' + '_'.join(sys.argv[1:]) if sys.argv[1:] else '') + '.json')
