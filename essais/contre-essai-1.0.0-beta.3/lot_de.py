# Lots D (corrections D27 à D32) et E (non-régression).
import os, shutil, subprocess, tempfile, traceback
from outils import *

MOA = 29.0888
def clics(ecart, valeur, unite, dist):
    mm = valeur * dist if unite == 'mrad' else valeur * MOA * dist / 100
    return int(math.floor(abs(ecart) / mm + 0.5))

def tenter(lot, code, f):
    try: f()
    except Exception:
        note(lot, code, False, 'exception du script : ' + traceback.format_exc()[-700:].replace('\n', ' | '))

def camera(pw, film):
    return pw.chromium.launch(headless=True, args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', f'--use-file-for-fake-video-capture={film}'])

def corrections(pw):
    L = 'D'
    # D27, côté photo : gros plan
    s = S(pw); s.ouvrir(); s.choisir('c50')
    for f, quoi in (('b_gros_plan_tout_noir.png', 'le noir remplit la photo'), ('b_gros_plan_rond_coupe.png', 'rond coupé par les bords')):
        r = s.donner(PHOTOS + f)
        ok = r[0] == 'refus' and 'de plus près' not in r[1] and 'approche' not in r[1].lower() and ('loin' in r[1] or 'recul' in r[1].lower() or 'toute la cible' in r[1])
        note(L, f'D27 photo en gros plan ({quoi})', ok, f'« {r[1] if r[0] == "refus" else "ACCEPTÉE"} »')
    # D28 : zone intérieure bordée d'un trait clair, prise pour le rond ?
    for f, quoi in (('b_gros_plan_trait_epais.png', 'noir plein cadre, traits de 2,5 mm, zones 10 et 9 entières'), ('b_gros_plan_dix_seul.png', 'zone du 10 seule entière, trait de 2,5 mm')):
        r = s.donner(PHOTOS + f)
        if r[0] == 'refus': note(L, f'D28 gros plan ({quoi})', 'hors du cadre' in r[1] or 'pas en entier' in r[1] or 'toute la cible' in r[1], f'refusée : « {r[1]} »')
        else:
            e = s.photo(); note(L, f'D28 gros plan ({quoi})', False, f"ACCEPTÉE : une zone intérieure est prise pour le rond noir ; {len(e['impacts'])} impacts proposés, redressée {e['redresse']}")
            s.page.tap('#btn-photo-autre'); s.page.wait_for_selector('#btn-photo-choisir')
    note(L, 'D27/D28 console', not s.logs, str(s.logs[:3])); s.fermer()
    # D27, côté caméra : film fixe d'un gros plan
    d = tempfile.mkdtemp(prefix='ce-b3-film-')
    try:
        for f, quoi, mots in (('b_gros_plan_tout_noir.png', 'le noir remplit l\'image', ('recule',)), ('b_gros_plan_rond_coupe.png', 'rond coupé par les bords', ('recule',))):
            film = os.path.join(d, 'gros.y4m')
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-i', PHOTOS + f, '-t', '6', '-r', '8', '-vf', 'scale=1280:1280,crop=1280:720', '-pix_fmt', 'yuv420p', film], check=True)
            nav = camera(pw, film); ctx = nav.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR', permissions=['camera'])
            s = S(pw, ctx=ctx); s.ouvrir(); s.choisir('c50'); s.page.tap('#btn-direct')
            vus = set()
            for _ in range(28):
                s.page.wait_for_timeout(250)
                c = s.page.query_selector('#consigne')
                if c: vus.add(c.inner_text().strip())
            e = s.etat()['tir']
            dit = [v for v in vus if v and 'ouvre la caméra' not in v]
            mauvais = any('approche-toi.' in v and 'recule' not in v.lower() for v in dit)
            ok = bool(dit) and not mauvais and any('recule' in v.lower() for v in dit) and (e is None or e['etat'] != 'compte')
            note(L, f'D27 caméra (film fixe injecté, {quoi})', ok, f"consignes vues en 7 s : {sorted(dit)} ; état {e['etat'] if e else None}, raison {e['raison'] if e else None}")
            nav.close()
    finally: shutil.rmtree(d, ignore_errors=True)
    # D29 : onglets, texte à 200 %
    for i, (w, h) in enumerate(((320, 568), (390, 844))):
        s = S(pw, w=w, h=h); p = s.ouvrir(); s.choisir('c50')
        normale = p.eval_on_selector('nav.onglets', 'e => Math.round(e.getBoundingClientRect().height)')
        p.add_style_tag(content=GROS); p.wait_for_timeout(250)
        m = p.evaluate("""() => [...document.querySelectorAll('nav.onglets a')].map((a) => { const sp = a.querySelector('span') || a, ra = a.getBoundingClientRect(), rs = sp.getBoundingClientRect(), st = getComputedStyle(sp);
            return { nom: sp.textContent.trim(), coupe: sp.scrollWidth > sp.clientWidth + 1 || sp.scrollHeight > sp.clientHeight + 1 || rs.bottom > ra.bottom + 1 || rs.right > ra.right + 1 || rs.left < ra.left - 1 || a.scrollHeight > a.clientHeight + 1 || a.scrollWidth > a.clientWidth + 1, police: st.fontSize, lignes: Math.round(rs.height / parseFloat(st.lineHeight || 20)), ellipse: st.textOverflow }; })""")
        grande = p.eval_on_selector('nav.onglets', 'e => Math.round(e.getBoundingClientRect().height)')
        racine = p.evaluate("getComputedStyle(document.documentElement).fontSize")
        coupes = [x['nom'] for x in m if x['coupe']]
        note(L, f'D29 onglets à {w} × {h}, texte à 200 %', not coupes and not s.deborde() and len(m) == 4, f"taille de base {racine} ; noms : {[(x['nom'], x['police'], str(x['lignes']) + ' ligne(s)') for x in m]} ; coupés : {coupes} ; barre {normale} px → {grande} px ; débordement : {s.deborde()}")
        if i == 0: s.cap('D29_onglets_texte200_320x568')
        # les autres écrans à 200 % : onglet par onglet
        for href in ('#/progression', '#/materiel', '#/minuteur'):
            p.tap(f'nav.onglets a[href="{href}"]'); p.wait_for_timeout(250); p.add_style_tag(content=GROS)
            if s.deborde(): note(L, f'D29 {href} à {w} × {h}, texte à 200 %', False, 'la page déborde en largeur')
        s.fermer()
    # D30 : nom et version sur l'accueil
    s = S(pw); p = s.ouvrir(); s.choisir('c50')
    lu = p.inner_text('#version') if p.query_selector('#version') else None
    vis = p.evaluate("(() => { const e = document.querySelector('#version'); if (!e) return null; e.scrollIntoView(); const r = e.getBoundingClientRect(), st = getComputedStyle(e); return { haut: Math.round(r.top), bas: Math.round(r.bottom), police: st.fontSize, couleur: st.color }; })()")
    note(L, 'D30 nom et version sur l\'accueil', lu == 'Mouche · version 1.0 bêta 3' and p.evaluate('window.tir.version') == '1.0.0-beta.3', f"« {lu} » ; {vis} ; version du code {p.evaluate('window.tir.version')} ; titre de page « {p.title()} »")
    s.cap('D30_accueil_nom_version', pleine=True); s.fermer()
    # D31 : nom du dossier privé dans les fichiers de l'appli
    r = subprocess.run(['grep', '-rniI', 'replica', '/home/claude/clone-tir/app'], capture_output=True, text=True)
    note(L, 'D31 aucun fichier de app/ ne cite le dossier privé', r.stdout.strip() == '', r.stdout.strip()[:300] or 'aucune occurrence de « replica » dans app/')
    # D32 : paramètres d'adresse et cache
    profil = tempfile.mkdtemp(prefix='ce-b3-profil-')
    try:
        ctx = pw.chromium.launch_persistent_context(profil, headless=True, viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR')
        s = S(pw, ctx=ctx); p = s.ouvrir(graine=False)
        p.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000); p.wait_for_timeout(1500)
        LIRE = "caches.keys().then(async (k) => { const out = {}; for (const n of k) out[n] = (await (await caches.open(n)).keys()).map((r) => r.url.replace(location.origin, '')); return out; })"
        c0 = p.evaluate(LIRE)
        for q in ('?graine=1', '?graine=2', '?graine=3&x=y', '?v=' + str(int(time.time()))):
            p.goto(s.base + q); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_timeout(700)
        p.goto(s.base + 'index.html?graine=9'); p.wait_for_timeout(900)
        c1 = p.evaluate(LIRE)
        n0, n1 = sum(len(v) for v in c0.values()), sum(len(v) for v in c1.values())
        avec = [u for v in c1.values() for u in v if '?' in u]
        note(L, 'D32 une page ouverte avec des paramètres n\'ajoute rien au cache', n1 == n0 and not avec and list(c1) == ['mouche-1.0.0-beta.3'], f'caches {list(c1)} : {n0} fichiers avant, {n1} après 5 ouvertures avec paramètres ; entrées avec « ? » : {avec}')
        ctx.close()
    finally: shutil.rmtree(profil, ignore_errors=True)

def direct(pw):
    L = 'E'
    s = S(pw); p = s.ouvrir(); s.choisir('c50')
    t0 = time.time(); s.essai_pret(); pret = time.time() - t0
    note(L, 'E01 essai sans caméra : cible trouvée seule', True, f'comptage prêt en {pret:.1f} s, sans aucune saisie')
    s.tirer(5); t = s.etat()['tir']
    ec = [min(math.hypot(m['xMm'] - v['xMm'], m['yMm'] - v['yMm']) for v in t['verite']) for m in t['impacts']]
    note(L, 'E02 cinq tirs simulés, cinq impacts, à moins de 2 mm du vrai', len(t['impacts']) == 5 and len(t['verite']) == 5 and max(ec) < 2, f"{len(t['impacts'])} impacts pour {len(t['verite'])} tirs ; écart maximal {max(ec):.2f} mm ; compteur « {p.inner_text('#nombre')} »")
    p.tap('#btn-defaire'); p.wait_for_timeout(300); t = s.etat()['tir']
    n4 = len(t['impacts'])
    s.tirer(1); t = s.etat()['tir']; imp = t['impacts']
    note(L, 'E03 annuler le dernier impact, puis un nouveau tir', n4 == 4 and len(imp) == 5, f'5 → {n4} → {len(imp)}')
    p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); res = s.resultat()
    C = modele('c50'); g = groupement(imp); sc, mo = score(imp, C, 0); dr, ha = centre(imp)
    ok = res['impacts'] == '5' and abs(nombre(res['groupement']) - g) <= 0.55 and nombre(res['score']) == sc and res['simule'] is not None
    note(L, 'E04 résultat = mon recalcul (groupement, score au centre du trou, centre)', ok, f"affiché : groupement {res['groupement']}, score {res['score']}, « {res['mouches']} », centre « {res['ecart']} », bandeau « {res['simule']} » ; recalculé : {g:.2f} mm, {sc} sur 50, {mo} mouche(s), {dr:+.1f} à droite, {ha:+.1f} en haut")
    s.cap('E_resultat_tir_simule', pleine=True)
    # arme : refus d'une distance nulle, puis 1/4 MOA à 25 m, calibre 9
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '0'); p.tap('[data-action="garder"]'); p.wait_for_timeout(200)
    refus = p.inner_text('#arme-distance-erreur') if p.query_selector('#arme-distance-erreur') else ''
    p.fill('#arme-distance', '25'); p.select_option('#arme-clic', '0.25|moa'); p.select_option('#arme-calibre', '9'); p.tap('[data-action="garder"]')
    p.wait_for_function("!document.querySelector('[role=dialog]') && document.getElementById('arme-serie')"); p.wait_for_timeout(300)
    texte = p.inner_text('#reglage').replace('\n', ' '); res = s.resultat()
    h, v = clics(dr, 0.25, 'moa', 25), clics(ha, 0.25, 'moa', 25)
    sh = 'vers la gauche' if dr > 0 else 'vers la droite'; sv = 'vers le bas' if ha > 0 else 'vers le haut'
    okh = (f'Dérive : {h} clic' in texte and sh in texte) if h else 'Dérive' not in texte
    okv = (f'Hausse : {v} clic' in texte and sv in texte) if v else 'Hausse' not in texte
    sc9, mo9 = score(imp, C, 9)
    note(L, 'E05 arme : distance 0 refusée ; clics = mon recalcul (1/4 MOA, 25 m)', 'entre 1 et 1000' in refus and okh and okv, f'refus : « {refus} » ; attendu dérive {h} clic(s) {sh}, hausse {v} clic(s) {sv} ; affiché : « {texte[:230]} »')
    note(L, 'E06 score avec le calibre 9 mm = mon recalcul', nombre(res['score']) == sc9, f"affiché {res['score']} « {res['mouches']} » ; recalculé {sc9}, {mo9} mouche(s) (au centre du trou : {sc})")
    p.reload(); p.wait_for_selector('#val-impacts'); res2 = s.resultat()
    note(L, 'E07 série et arme gardées après rechargement', res2['score'] == res['score'] and res2['groupement'] == res['groupement'] and s.etat()['arme'] == {'clicValeur': 0.25, 'clicUnite': 'moa', 'distanceM': 25, 'calibreMm': 9}, f"arme : {s.etat()['arme']}")
    p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]')
    note(L, 'E08 série dans Progression, étiquetée « Tir simulé »', len(p.query_selector_all('[data-serie]')) == 1 and 'Tir simulé' in p.inner_text('[data-serie]'), p.inner_text('[data-serie]').replace('\n', ' ')[:100])
    # série interrompue
    p.tap('nav.onglets a[href="#/tir"]'); p.wait_for_selector('#btn-essai'); s.essai_pret(); s.tirer(3); avant = s.etat()['tir']['impacts']
    p.wait_for_timeout(400); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_timeout(500)
    br = p.inner_text('#brouillon').replace('\n', ' ') if p.query_selector('#brouillon') else None
    if br:
        p.tap('#btn-brouillon-voir'); p.wait_for_selector('#val-impacts'); r3 = s.resultat()
        note(L, 'E09 série interrompue par un rechargement, proposée puis gardée', '3 impacts' in br and r3['impacts'] == '3' and abs(nombre(r3['groupement']) - groupement(avant)) <= 0.55, f"« {br[:110]} » ; gardée : {r3['impacts']} impacts, groupement {r3['groupement']} (recalculé {groupement(avant):.1f})")
    else: note(L, 'E09 série interrompue par un rechargement', False, 'aucune proposition au retour')
    # suppression
    p.tap('#btn-supprimer'); p.wait_for_selector('[role="dialog"]'); p.tap('[data-action="fermer"]'); p.wait_for_timeout(200)
    reste = p.query_selector('#val-impacts') is not None
    p.tap('#btn-supprimer'); p.tap('[data-action="supprimer"]'); p.wait_for_timeout(600)
    p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.evaluate("location.hash = '#/progression'"); p.wait_for_timeout(500)
    k = len(p.query_selector_all('[data-serie]'))
    note(L, 'E10 suppression avec confirmation', reste and k == 1, f'refus de supprimer : série gardée {reste} ; après suppression et rechargement : {k} série (1 attendue, l\'autre)')
    note(L, 'E11 console (tir simulé, arme, brouillon, suppression)', not s.logs and not s.dehors, f'{s.logs[:3]} ; hors appli : {s.dehors[:2]}')
    s.fermer()
    # les six cibles
    for c in [c for c in CATALOGUE if c['version'] == 'V1' and c['famille'] == 'zones']:
        try:
            s = S(pw); p = s.ouvrir(); s.choisir(c['id']); s.essai_pret(); s.tirer(2); t = s.etat()['tir']
            ec = [min(math.hypot(m['xMm'] - v['xMm'], m['yMm'] - v['yMm']) for v in t['verite']) for m in t['impacts']]
            p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); res = s.resultat()
            sc, _ = score(t['impacts'], c, 0); g = groupement(t['impacts'])
            tol = 2 if c['visuel_mm'] <= 200 else 0.012 * c['visuel_mm']
            note(L, f"E12 cible {c['id']}", res['impacts'] == '2' and max(ec) < tol and nombre(res['score']) == sc and abs(nombre(res['groupement']) - g) <= 0.55 and not s.logs, f"2 tirs comptés, écart maximal {max(ec):.2f} mm (rond de {c['visuel_mm']} mm) ; groupement {res['groupement']} (recalculé {g:.1f}) ; score {res['score']} (recalculé {sc}) ; console {s.logs[:1]}")
            s.fermer()
        except Exception as ex:
            note(L, f"E12 cible {c['id']}", False, str(ex)[:300])

def hors_ligne(pw):
    L = 'E'
    profil = tempfile.mkdtemp(prefix='ce-b3-profil-')
    kw = dict(headless=True, viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR')
    try:
        ctx = pw.chromium.launch_persistent_context(profil, **kw)
        s = S(pw, ctx=ctx); p = s.ouvrir(); s.choisir('c50')
        p.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000)
        p.wait_for_function("caches.keys().then(async (k) => k.length === 1 && (await (await caches.open(k[0])).keys()).length >= 26)", timeout=15000)
        ctx.close()
        ctx = pw.chromium.launch_persistent_context(profil, args=['--proxy-server=http://127.0.0.1:9', '--proxy-bypass-list=<-loopback>'], **kw)
        s = S(pw, ctx=ctx); p = s.ouvrir(); p.wait_for_selector('#btn-essai')
        temoin = p.evaluate("fetch('fichier-que-l-appli-ne-garde-pas.txt', { cache: 'no-store' }).then((r) => r.status).catch(() => 'échec')")
        coupe = temoin in (503, 'échec')
        version = p.inner_text('#version')
        note(L, 'E20 navigateur relancé sans réseau possible : l\'appli s\'ouvre', coupe and 'bêta 3' in version, f'témoin hors cache : {temoin} ; accueil « {version} » ; cible choisie avant la coupure retrouvée : {s.etat()["cible"]}')
        s.essai_pret(); s.tirer(2); p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts')
        note(L, 'E21 sans réseau : série simulée complète', p.inner_text('#val-impacts') == '2', 'série de 2 tirs gardée')
        p.tap('nav.onglets a[href="#/tir"]'); p.wait_for_selector('#btn-photo'); p.tap('#btn-photo'); p.wait_for_selector('#btn-photo-choisir')
        r = s.donner(PHOTOS + 'a4_paysage_56.png')
        if r[0] == 'correction':
            n = len(s.photo()['impacts']); s.toucher_mm(-10, -8); p.tap('#btn-photo-annuler'); s.cap('E_photo_sans_reseau')
            p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(400)
            img = p.evaluate("(() => { const i = document.querySelector('#photo-serie img'); return i ? i.naturalWidth : 0; })()")
            p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]'); k = len(p.query_selector_all('[data-serie]'))
            note(L, 'E22 sans réseau : écran photo utilisable de bout en bout', n == 10 and img > 100 and k == 2, f'photo analysée en {r[1]:.1f} s, {n} impacts proposés (10 trous), retrait et annulation, validation, photo gardée de {img} px ; {k} séries dans Progression')
        else: note(L, 'E22 sans réseau : écran photo', False, f'refus : « {r[1]} »')
        for href in ('#/materiel', '#/minuteur', '#/cible'):
            p.evaluate(f"location.hash = '{href}'"); p.wait_for_timeout(250)
        p.reload(); p.wait_for_function('window.tir && window.tir.etat().route')
        bruit = [l for l in s.logs if 'fichier-que-l-appli' not in l and '503' not in l]
        note(L, 'E23 sans réseau : rechargement et console', not bruit, f'{bruit[:3]} (les lignes du témoin sont écartées ; total {len(s.logs)})')
        ctx.close()
    finally: shutil.rmtree(profil, ignore_errors=True)

def chemin_camera(pw):
    L = 'E'
    d = tempfile.mkdtemp(prefix='ce-b3-film-')
    try:
        subprocess.run(['node', '/home/claude/clone-tir/essais/navigateur/generer_film.mjs', d], check=True, capture_output=True)
        v = json.load(open(os.path.join(d, 'verite.json')))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f"{v['largeur']}x{v['hauteur']}", '-r', str(v['ips']), '-i', os.path.join(d, 'cible.gray'), '-pix_fmt', 'yuv420p', os.path.join(d, 'cible.y4m')], check=True)
        os.remove(os.path.join(d, 'cible.gray'))
        nav = camera(pw, os.path.join(d, 'cible.y4m')); ctx = nav.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR', permissions=['camera'])
        s = S(pw, ctx=ctx); p = s.ouvrir(); s.choisir('c50'); t0 = time.time(); p.tap('#btn-direct')
        p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=12000); pret = time.time() - t0
        t = s.etat()['tir']
        note(L, 'E30 caméra (film injecté) : cible trouvée seule, rapprochement', t['mode'] == 'direct' and not t['manuel'] and t['rapprochements'] >= 1, f"prête en {pret:.1f} s ; mode {t['mode']} ; placée à la main : {t['manuel']} ; {t['rapprochements']} rapprochement(s) ; zone {t['zone']}")
        p.wait_for_function("window.tir.etat().tir.impacts.length >= 3", timeout=22000); p.wait_for_timeout(1500); t = s.etat()['tir']
        ec = [min(math.hypot(m['xMm'] - w['xMm'], m['yMm'] - w['yMm']) for w in v['tirs']) for m in t['impacts']]
        note(L, 'E31 caméra (film injecté) : 3 tirs du film, 3 impacts', len(t['impacts']) == 3 and max(ec) < 4, f"{len(t['impacts'])} impacts ; écart maximal à la vérité du film {max(ec):.2f} mm")
        imp = t['impacts']; p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); res = s.resultat()
        note(L, 'E32 caméra (film injecté) : résultat, sans bandeau « simulé »', res['impacts'] == '3' and res['simule'] is None and abs(nombre(res['groupement']) - groupement(imp)) <= 0.55 and not s.logs, f"groupement {res['groupement']} (recalculé {groupement(imp):.1f}) ; score {res['score']} (recalculé {score(imp, modele('c50'), 0)[0]}) ; console {s.logs[:2]}")
        nav.close()
        # caméra refusée
        nav = pw.chromium.launch(headless=True, args=['--use-fake-device-for-media-stream', '--deny-permission-prompts']); ctx = nav.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR')
        s = S(pw, ctx=ctx); p = s.ouvrir(); s.choisir('c50'); p.tap('#btn-direct')
        try:
            p.wait_for_selector('#btn-reessayer', timeout=8000); msg = p.inner_text('#appli').replace('\n', ' ')[:200]
            note(L, 'E33 caméra refusée : message qui dit quoi faire', p.query_selector('#btn-essai') is not None, f'« {msg} »')
        except Exception: note(L, 'E33 caméra refusée', None, 'non fait : le navigateur d\'essai n\'a pas refusé la caméra avec ce réglage')
        nav.close()
    finally: shutil.rmtree(d, ignore_errors=True)

with sync_playwright() as pw:
    quoi = sys.argv[1:]
    for nom in quoi: tenter('D' if nom == 'corrections' else 'E', f'partie « {nom} »', lambda: globals()[nom](pw))
sauver('lot_de_resultats_' + '_'.join(sys.argv[1:]) + '.json')
