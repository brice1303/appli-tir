# QUATRIÈME CONTRÔLE, reprise de B44 : dans c4-rejoue-camera.py le premier toucher partait dans le tiers de seconde qui suit l'affichage (ignoré, voulu).
# QUATRIÈME CONTRÔLE (repris du troisième) : Rejoué sur la bêta 5 : script du contre-essai 1.0.0-beta.4 (autre testeur), film d'essai injecté à la place de la caméra. Seuls les outils et le nom du fichier de sortie changent.
# Lot F (et fin du lot B) : tir à la caméra avec un film de SYNTHÈSE injecté à la place de la caméra (fabriquer_film.py).
# Ce n'est pas un essai de terrain : ni vraie caméra, ni vraie optique. Le film dure 20 s puis recommence : chaque scénario
# relance le navigateur et finit avant la boucle.
import traceback
import sys, importlib.util
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c4b4', 'c4-outils-b4.py')
from c4b4 import *
import datetime, zoneinfo
_j = datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Paris')); JOUR_FR = f"{_j.day if _j.day > 1 else '1er'} {['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'][_j.month - 1]} {_j.year}"
L = 'F'
FILM = TMP + 'film/cible.y4m'
VF = json.load(open(DOSSIER + 'verite_film.json'))
KW = dict(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR', timezone_id='Europe/Paris', permissions=['camera'])
C50 = modele('c50')


def camera(pw):
    nav = pw.chromium.launch(headless=True, args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', f'--use-file-for-fake-video-capture={FILM}'])
    s = S(pw, ctx=nav.new_context(**KW)); s.nav = nav
    return s, s.page


def preparer(s):
    """Une arme de 9 mm par défaut, qui utilise un lot de 50 cartouches."""
    s.ouvrir(); s.choisir('c50'); s.lot('Lot film', '9', '50', ''); lot = s.base_de_donnees()['magasins']['munitions'][0]
    s.arme('Pistolet', '0.25|moa', '25', '9', lot=lot['id']); s.aller('#/tir', '#btn-direct')


def stock(s): return s.base_de_donnees()['magasins']['munitions'][0]['stock']


def attendre_impacts(s, n, delai=19000):
    t0 = time.time(); s.page.wait_for_function(f"window.tir.etat().tir && window.tir.etat().tir.impacts.length >= {n}", timeout=delai); return time.time() - t0


def scenario_complet(pw):
    s, p = camera(pw); preparer(s)
    t0 = time.time(); p.tap('#btn-direct'); p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=12000); pret = time.time() - t0; e = s.etat()['tir']
    note(L, 'F60 caméra (film injecté) : la cible est trouvée seule, l\'appli se rapproche', e['mode'] == 'direct' and e['rapprochements'] >= 1, f"prête en {pret:.1f} s, {e['rapprochements']} rapprochement(s), bandeau « {p.inner_text('#bandeau')} »")
    attendre_impacts(s, 3); p.wait_for_timeout(400); imp = s.etat()['tir']['impacts']; duree = time.time() - t0
    paires, seuls = apparier(imp, [dict(x=t['x'], y=t['y']) for t in VF['tirs']], 6)
    note(L, 'F61 caméra (film injecté) : 3 trous apparus, 3 impacts comptés, au bon endroit', len(imp) == 3 and len(paires) == 3 and not seuls, f"{len(imp)} impacts en {duree:.1f} s ; écart au plus {max((d for _, d in paires.values()), default=float('nan')):.2f} mm de la vérité du film")
    p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(200); r = s.resultat(); g, (sc, mo) = groupement(imp), score(imp, C50, 9); cl = phrase_clics(imp, 0.25, 'moa', 25)
    ok = r['simule'] is None and abs(nombre(r['groupement']) - g) < 0.51 and nombre(r['score']) == sc and r['reglage'] == cl and 'Pistolet · ' in r['calcule']
    note(L, 'F62 caméra (film injecté) : résultat sans bandeau « simulé », groupement, score et réglage égaux à mon recalcul', ok, f"{r['groupement']} (mon calcul {g:.1f}), {r['score']} (mon calcul {sc}), {r['reglage']} (mon calcul {cl}) ; {r['calcule']}")
    note(L, 'B40 série à la caméra (film injecté) : le lot de l\'arme par défaut baisse du nombre d\'impacts', stock(s) == 47 and r['stock'] == '3 cartouches sorties du lot « Lot film ». Il en restait 47 après cette série.', f"stock {stock(s)} ; « {r['stock']} »")
    s.aller('#/progression', '[data-serie]'); t = p.inner_text('[data-serie]').replace('\n', ' ')
    note(L, 'F63 la série à la caméra est dans Progression, sans étiquette « Tir simulé » ni « Photo »', 'Tir simulé' not in t and 'Photo' not in t and '3 impacts' in t, t)
    s.materiel(); v = s.listes()['carnet']
    # date du jour du second contrôle : le script d'origine attendait le 27 décembre
    note(L, 'F64 elle compte comme pratique dans le carnet', any(x.startswith('Dernière pratique : ' + JOUR_FR) for x in v), str(v))
    note(L, 'F65 console et requêtes hors de l\'appli', not s.logs and not s.dehors, f"{s.logs[:3]} {s.dehors[:2]}")
    s.fermer()


def scenario_interrompu(pw, touchers):
    s, p = camera(pw); preparer(s)
    p.tap('#btn-direct'); attendre_impacts(s, 2); p.wait_for_timeout(500); imp = s.etat()['tir']['impacts']
    p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_selector('#brouillon'); texte = p.inner_text('#brouillon p'); n_avant = stock(s)
    if touchers == 1: p.tap('#btn-brouillon-voir')
    else: p.evaluate("() => { const b = document.querySelector('#btn-brouillon-voir'); b.click(); b.click(); }")
    p.wait_for_selector('#val-impacts'); p.wait_for_timeout(500); r = s.resultat(); bd = s.base_de_donnees()['magasins']
    if touchers == 1:
        note(L, 'F66 caméra : page rechargée en pleine série, l\'accueil propose la série interrompue', texte.startswith(f'Série interrompue : {len(imp)} impacts gardés.') and n_avant == 50, f"« {texte} » ; stock avant de la garder : {n_avant}")
        note(L, 'B41 série interrompue (caméra) puis gardée : le stock baisse du nombre d\'impacts, une seule série', len(bd['series']) == 1 and stock(s) == 50 - len(imp) and r['simule'] is None, f"{len(imp)} impacts ; {len(bd['series'])} série ; stock {stock(s)} ; « {r['stock']} »")
    else:
        note(L, 'B42 série interrompue (caméra), « Garder et voir le résultat » touché deux fois dans le même instant : une seule série, cartouches sorties une seule fois', len(bd['series']) == 1 and stock(s) == 50 - len(imp), f"{len(imp)} impacts ; {len(bd['series'])} série(s) ; stock {stock(s)} (attendu {50 - len(imp)}) ; écran : « {r['stock']} »")
    s.fermer()


def scenario_quitter(pw):
    s, p = camera(pw); preparer(s)
    p.tap('#btn-direct'); attendre_impacts(s, 1); p.wait_for_timeout(300)
    p.tap('#btn-quitter'); p.wait_for_selector('.feuille'); texte = p.inner_text('.feuille').replace('\n', ' | '); p.tap('.feuille [data-action="jeter"]'); p.wait_for_selector('#btn-direct'); p.wait_for_timeout(300); bd = s.base_de_donnees()['magasins']
    note(L, 'B43 caméra : « Quitter sans garder » ne garde rien et ne sort aucune cartouche', len(bd['series']) == 0 and stock(s) == 50 and not p.query_selector('#brouillon'), f"feuille : {texte} ; {len(bd['series'])} série ; stock {stock(s)}")
    s.fermer()


def scenario_refus(pw):
    """Trois pannes de caméra. Le refus de l'utilisateur ne peut pas être obtenu dans ce navigateur sans écran (il répond
    « NotSupportedError » ou « NotFoundError ») : je le simule en faisant répondre « NotAllowedError » à la demande de caméra."""
    cas = (('F67 aucune caméra sur l\'appareil', [], None, 'Aucune caméra trouvée sur cet appareil. Ouvre l\'appli sur ton téléphone, ou essaie sans caméra.'),
           ('F68 caméra refusée (refus simulé)', [], "navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('Permission denied', 'NotAllowedError'));", 'Accès à la caméra refusé. Autorise la caméra pour ce site dans les réglages du navigateur, puis réessaie.'),
           ('F69 caméra qui ne démarre pas (erreur inconnue du navigateur)', ['--use-fake-device-for-media-stream'], None, 'La caméra n\'a pas pu démarrer. Ferme les autres applis qui l\'utilisent, recharge la page, puis réessaie.'))
    for code, args, script, attendu in cas:
        nav = pw.chromium.launch(headless=True, args=args)
        ctx = nav.new_context(**{k: v for k, v in KW.items() if k != 'permissions'})
        if script: ctx.add_init_script(script)
        s = S(pw, ctx=ctx); s.nav = nav; p = s.page
        s.ouvrir(); s.choisir('c50'); p.tap('#btn-direct'); p.wait_for_selector('.message.erreur'); t = p.inner_text('.message.erreur'); boutons = [b.inner_text() for b in p.query_selector_all('main .bloc button')]
        p.tap('#btn-essai'); 
        try: p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=12000); essai = True
        except Exception: essai = False
        note(L, f"{code} : message qui dit quoi faire, « Réessayer », « Essayer sans caméra », « Retour » ; l'essai sans caméra démarre", t == attendu and boutons == ['Réessayer', 'Essayer sans caméra', 'Retour'] and essai, f"« {t} » ; {boutons} ; essai sans caméra : {essai}")
        s.fermer()


def scenario_double_toucher(pw, ecart_ms):
    """Deux vrais touchers du doigt sur « Garder et voir le résultat », séparés de ecart_ms millisecondes."""
    s, p = camera(pw); preparer(s)
    p.tap('#btn-direct'); attendre_impacts(s, 2); p.wait_for_timeout(500); imp = s.etat()['tir']['impacts']
    p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_selector('#brouillon')
    r = p.eval_on_selector('#btn-brouillon-voir', 'e => { e.scrollIntoView({ block: "center" }); const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
    p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(60)   # reprise : le premier toucher attend que l'écran obéisse (un tiers de seconde après l'affichage)
    t0 = time.time(); p.touchscreen.tap(r[0], r[1])
    if ecart_ms: time.sleep(ecart_ms / 1000)
    p.touchscreen.tap(r[0], r[1]); mesure = (time.time() - t0) * 1000
    p.wait_for_timeout(900); bd = s.base_de_donnees()['magasins']; ou = p.evaluate('location.hash')[:8]
    s.fermer()
    return dict(ecart_voulu=ecart_ms, ecart_mesure=round(mesure), impacts=len(imp), series=len(bd['series']), stock=bd['munitions'][0]['stock'], ecran=ou)

with sync_playwright() as pw:
    quoi = sys.argv[1:] or ['complet', 'interrompu1', 'interrompu2', 'quitter', 'refus', 'doubles']
    for nom, f in (('complet', lambda: scenario_complet(pw)), ('interrompu1', lambda: scenario_interrompu(pw, 1)), ('interrompu2', lambda: scenario_interrompu(pw, 2)), ('quitter', lambda: scenario_quitter(pw)), ('refus', lambda: scenario_refus(pw))):
        if nom not in quoi: continue
        try: f()
        except Exception: note(L, f'F caméra, scénario « {nom} » : exception du script', False, traceback.format_exc()[-900:])
    if 'doubles' in quoi:
        try:
            mesures = [scenario_double_toucher(pw, e) for e in (0, 60, 150, 300)]
            fautes = [m for m in mesures if m['stock'] != 50 - m['impacts'] or m['series'] != 1]
            note(L, 'reprise B44 série interrompue (caméra) : une fois l\'écran à l\'écoute, deux vrais touchers rapprochés sur « Garder et voir le résultat » (0, 60, 150, 300 ms d\'écart voulu) ne sortent les cartouches qu\'une fois', not fautes, str(mesures))
        except Exception: note(L, 'B44 exception du script', False, traceback.format_exc()[-900:])
sauver('c4-rejoue-camera-b44-resultats.json')
