# Lot E : passage de la bêta 3 (version en ligne, extraite du dépôt par « git archive », lecture seule) à la bêta 4,
# à la même adresse locale (http://127.0.0.1:8094/appli-tir/), avec les en-têtes du site réel. Mon serveur (serveur.py)
# sert le dossier écrit dans un fichier « pointeur » : changer le pointeur, c'est mettre en ligne.
# Profil de navigateur gardé sur disque, navigateur fermé entre deux ouvertures, comme un téléphone.
import shutil, tempfile, traceback
from outils import *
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
SELECTION = lambda: sys.argv[1:] or ['principal', 'sans_arme', 'deux_onglets', 'retour']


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
        note(L, 'E04 deuxième ouverture : la bêta 4 est à l\'écran, 28 fichiers gardés, base passée en version 2', deux['version'] == '1.0.0-beta.4' and deux['ecrit'] == 'Mouche · version 1.0 bêta 4' and deux['caches'] == {'mouche-1.0.0-beta.4': 28} and deux['base'] == ['tir v2'] and deux['sans_stockage'] is None, str(deux))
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
        note(L, 'E09 trois réouvertures de plus : toujours une seule fiche d\'arme, toujours par défaut', n == 1 and len(li['armes']) == 1 and 'Par défaut' in li['armes'][0]['texte'] and v['base'] == ['tir v2'], f"{n} fiche(s) ; {[a['texte'] for a in li['armes']]}")
        s, p = session(pw, profil); s.ouvrir(); s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTO); calibre = p.input_value('#photo-calibre'); s.valider_photo(); r = s.resultat()
        p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '50'); p.tap('.feuille [data-action="garder"]'); s.feuille_fermee(); p.wait_for_timeout(250)
        bd = s.base_de_donnees(); f = bd['magasins']['armes']
        note(L, 'E10 après le passage : une nouvelle série d\'après photo prend « Mon arme » ; corriger son arme met la fiche à jour sans doublon', len(bd['magasins']['series']) == 3 and 'Mon arme · 1/4 de minute d\'angle, 25 m, 9 mm' in r['calcule'] and calibre == '9' and len(f) == 1 and f[0]['distanceM'] == 50, f"{len(bd['magasins']['series'])} séries ; « {r['calcule']} » ; taille des trous proposée : {calibre} ; fiches : {[(x['nom'], x['distanceM']) for x in f]}")
        journal += s.logs; s.ctx.close()
        note(L, 'E11 console pendant tout le passage', not journal, str(journal[:4]))
        # sans réseau : aucune requête ne peut sortir (mandataire muet), et mon serveur ne sert plus rien
        servir(TMP + 'passage/inexistant'); s, p = session(pw, profil, args=['--proxy-server=http://127.0.0.1:9', '--proxy-bypass-list=<-loopback>'])
        try:
            s.ouvrir(graine=False); p.wait_for_timeout(500); h = p.evaluate(LIRE); avant_temoin = list(s.logs); temoin = p.evaluate("fetch('temoin-hors-cache.txt').then((r) => r.status).catch(() => 'échec')"); p.wait_for_timeout(200); del s.logs[len(avant_temoin):]   # ma propre demande témoin écrit une erreur 503 dans la console : je la retire
            s.aller('#/progression', '[data-serie]'); nb = len(p.query_selector_all('[data-serie]')); s.materiel(); li = s.listes()
            s.aller('#/photo', '#btn-photo-choisir'); r = s.donner(PHOTO); s.valider_photo(); imp = s.serie_simulee(2)
            note(L, 'E12 sans réseau après le passage : la bêta 4 s\'ouvre, séries et matériel là, photo et tir simulé possibles', h['version'] == '1.0.0-beta.4' and temoin in (503, 'échec') and nb == 3 and len(li['armes']) == 1 and r[0] == 'correction' and len(s.base_de_donnees()['magasins']['series']) == 5 and not s.logs, f"{h} ; fichier témoin hors cache : {temoin} ; {nb} séries, {len(li['armes'])} arme ; console : {s.logs[:3]}")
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
        ok = v['version'] == '1.0.0-beta.4' and v['base'] == ['tir v2'] and not bd['magasins']['armes'] and s.etat()['arme'] is None and not any(r['cle'] == 'arme' for r in bd['magasins']['reglages']) and 'Aucune arme' in texte and not ecarts
        note(L, 'E20 téléphone sans arme indiquée : après le passage, aucune fiche créée, aucune arme, séries identiques', ok, f"{v} ; fiches : {len(bd['magasins']['armes'])} ; écarts de séries : {ecarts or 'aucun'}")
        s.aller('#/progression', '[data-serie]'); p.query_selector_all('[data-serie]')[-1].tap(); p.wait_for_selector('#val-impacts'); r = s.resultat()
        note(L, 'E21 sans arme : la série simulée s\'affiche comme avant, et propose d\'indiquer l\'arme', all(r[c] == b3['simulee'][c] for c in ('impacts', 'groupement', 'score', 'ecart')) and 'Indique ton arme' in r['reglage_texte'] and not s.logs, f"{r['impacts']} impacts, {r['groupement']}, {r['score']} ; {r['reglage_texte'][:60]} ; console : {s.logs[:3]}")
        p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '25'); p.tap('.feuille [data-action="garder"]'); s.feuille_fermee(); p.wait_for_timeout(250); f = s.base_de_donnees()['magasins']['armes']
        note(L, 'E22 sans arme : l\'indiquer après le passage crée une seule fiche « Mon arme », par défaut', len(f) == 1 and f[0]['nom'] == 'Mon arme' and s.etat()['arme']['id'] == f[0]['id'], str([(x['nom'], x['distanceM']) for x in f]))
        s.ctx.close()
    finally:
        shutil.rmtree(profil, ignore_errors=True); servir(VB4)


def deux_onglets(pw):
    profil = tempfile.mkdtemp(prefix='ce-b4-passage-')
    try:
        b3 = installer_b3(pw, profil)
        servir(VB3); s, a = session(pw, profil); s.ouvrir(page=a); b = s.nouvelle(); s.ouvrir(page=b); va, vb = a.evaluate(LIRE), b.evaluate(LIRE)
        servir(VB4)                                    # la mise en ligne, pendant que deux onglets sont ouverts sur la bêta 3
        b.reload(); b.wait_for_function('window.tir && window.tir.etat().route'); b.wait_for_timeout(300); vb1 = b.evaluate(LIRE); t = attendre_cache(b, 'mouche-1.0.0-beta.4')
        b.reload(); b.wait_for_function('window.tir && window.tir.etat().route'); b.wait_for_timeout(800); vb2 = b.evaluate(LIRE)
        note(L, 'E30 deux onglets ouverts sur la bêta 3, mise en ligne, l\'onglet B est rechargé deux fois : il passe en bêta 4 et met la base à niveau sans rester bloqué', vb2['version'] == '1.0.0-beta.4' and vb2['base'] == ['tir v2'] and vb2['sans_stockage'] is None,
             f"départ : A {va['version']}, B {vb['version']} ; B après 1er rechargement : {vb1['version']} ; B après 2e : {vb2['version']}, base {vb2['base']}, avertissement « sans stockage » : {vb2['sans_stockage']}")
        s.page = b; bd = s.base_de_donnees(page=b); ecarts = memes_series(b3['base'], bd); s.materiel(); li = s.listes()
        note(L, 'E31 onglet B (bêta 4) : séries identiques, une seule fiche « Mon arme » par défaut', not ecarts and len(li['armes']) == 1 and 'Par défaut' in li['armes'][0]['texte'], f"écarts : {ecarts or 'aucun'} ; {[x['texte'] for x in li['armes']]}")
        # L'onglet A est resté sur la bêta 3, chargée avant la mise à niveau de la base. Que voit-on si on s'en sert ?
        s.page = a; a.evaluate("location.hash = '#/progression'"); a.wait_for_timeout(1200); nb_a = len(a.query_selector_all('[data-serie]')); texte_a = a.inner_text('main')[:160].replace('\n', ' ')
        a.evaluate("location.hash = '#/tir'"); a.wait_for_timeout(800); va2 = a.evaluate(LIRE)
        note(L, 'E32 constat : onglet A resté en bêta 3 après la mise à niveau faite par l\'onglet B', 'info', f"version {va2['version']} ; Progression y montre {nb_a} série(s) (« {texte_a} ») ; accueil : avertissement = {va2['sans_stockage']}")
        perdu = None
        try:
            a.wait_for_selector('#btn-essai', timeout=4000); imp = s.serie_simulee(2); a.wait_for_timeout(300); gardee_a = a.inner_text('#val-impacts')
            n_base = len(s.base_de_donnees(page=b)['magasins']['series'])
            a.reload(); a.wait_for_function('window.tir && window.tir.etat().route'); a.wait_for_timeout(600); va3 = a.evaluate(LIRE); n_apres = len(s.base_de_donnees(page=a)['magasins']['series'])
            perdu = n_apres == len(b3['base']['magasins']['series'])
            note(L, 'E33 une série tirée dans l\'onglet A (ancienne version, après la mise à niveau) est-elle gardée ?', not perdu, f"série de {gardee_a} impacts affichée dans l'onglet A ; séries dans la base juste après : {n_base} ; onglet A rechargé : version {va3['version']}, {n_apres} séries dans la base (il y en avait {len(b3['base']['magasins']['series'])} avant) : la série tirée dans l'onglet A est {'PERDUE' if perdu else 'gardée'}")
        except Exception as ex: note(L, 'E33 série tirée dans l\'onglet A après la mise à niveau', None, 'non fait : ' + str(ex)[:300])
        bd2 = s.base_de_donnees(page=b); ecarts = memes_series(b3['base'], bd2) if perdu else []
        note(L, 'E34 les séries d\'avant le passage sont intactes après tout cela', not ecarts and len(bd2['magasins']['armes']) == 1, f"écarts : {ecarts or 'aucun'} ; fiches d'arme : {len(bd2['magasins']['armes'])}")
        note(L, 'E35 console des deux onglets', 'info', str(s.logs[:6]))
        s.ctx.close()
    finally:
        shutil.rmtree(profil, ignore_errors=True); servir(VB4)


def retour(pw):
    """L'ancienne version se rouvre une fois après que la base a été mise à niveau (retour en arrière du site, ou vieux fichier servi)."""
    profil = tempfile.mkdtemp(prefix='ce-b4-passage-')
    try:
        b3 = installer_b3(pw, profil)
        un, un_apres, t, s, p = passer_en_b4(pw, profil); bd4 = s.base_de_donnees(); s.ctx.close()
        servir(VB3)                                     # l'ancienne version revient à la même adresse
        s, p = session(pw, profil); s.ouvrir(graine=False); p.wait_for_timeout(300); x1 = p.evaluate(LIRE); attendre_cache(p, 'mouche-1.0.0-beta.3'); s.ctx.close()
        s, p = session(pw, profil); s.ouvrir(); p.wait_for_timeout(1500); x2 = p.evaluate(LIRE); ecran = (p.evaluate('location.hash'), p.inner_text('h1'), p.inner_text('main p'))
        s.cap('E_beta3_sur_base_v2')
        note(L, 'E40 constat : la bêta 3 rouverte sur une base déjà mise à niveau, premier écran', 'info', f"1re ouverture : version {x1['version']} ; 2e ouverture : version {x2['version']}, base {x2['base']} ; écran affiché : {ecran} : l'appli se présente comme à un premier lancement, sans un mot sur les séries ; console : {s.logs[:3]}")
        s.choisir('c50'); p.wait_for_timeout(400); x3 = p.evaluate(LIRE)
        p.evaluate("location.hash = '#/progression'"); p.wait_for_timeout(800); nb = len(p.query_selector_all('[data-serie]')); texte = p.inner_text('main')[:120].replace('\n', ' ')
        note(L, 'E41 la bêta 3 rouverte sur la base mise à niveau montre les séries du tireur, ou dit clairement pourquoi elle ne peut pas', nb == 2 or (x3['sans_stockage'] is not None and 'version' in x3['sans_stockage'].lower()), f"une fois la cible rechoisie : {nb} série(s) affichée(s) sur 2 (« {texte} ») ; message de l'accueil : « {x3['sans_stockage']} »")
        gardee = None
        try:
            p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#btn-essai', timeout=5000); s.serie_simulee(2); gardee = p.inner_text('#val-impacts')
        except Exception as ex: gardee = 'tir impossible : ' + str(ex)[:120]
        s.ctx.close()
        servir(VB4)                                     # la bêta 4 revient
        s, p = session(pw, profil); s.ouvrir(graine=False); attendre_cache(p, 'mouche-1.0.0-beta.4'); s.ctx.close()
        s, p = session(pw, profil); s.ouvrir(); p.wait_for_timeout(600); y = p.evaluate(LIRE); bd = s.base_de_donnees(); ecarts = memes_series(bd4, bd)
        note(L, 'E42 la bêta 4 revenue : les séries et la fiche d\'avant sont intactes', y['version'] == '1.0.0-beta.4' and not [e for e in ecarts if not e.startswith(('series : 2 avant, 3', 'impacts', 'seances'))] and len(bd['magasins']['armes']) == 1 and len(bd['magasins']['series']) >= 2, f"{y['version']}, base {y['base']} ; {len(bd['magasins']['series'])} séries ; fiches : {len(bd['magasins']['armes'])} ; écarts : {ecarts or 'aucun'}")
        note(L, 'E43 une série tirée pendant que la bêta 3 était revenue est-elle gardée ?', len(bd['magasins']['series']) == 3, f"pendant le retour de la bêta 3 : série de {gardee} impacts tirée et affichée ; au retour de la bêta 4 : {len(bd['magasins']['series'])} séries dans la base (2 avant) : {'gardée' if len(bd['magasins']['series']) == 3 else 'PERDUE'}")
        s.ctx.close()
    finally:
        shutil.rmtree(profil, ignore_errors=True); servir(VB4)


with sync_playwright() as pw:
    for nom in SELECTION():
        try: {'principal': principal, 'sans_arme': sans_arme, 'deux_onglets': deux_onglets, 'retour': retour}[nom](pw)
        except Exception: note(L, f'E exception du script ({nom})', False, traceback.format_exc()[-1100:])
sauver('lot_e_resultats' + ('_' + '_'.join(sys.argv[1:]) if sys.argv[1:] else '') + '.json')
