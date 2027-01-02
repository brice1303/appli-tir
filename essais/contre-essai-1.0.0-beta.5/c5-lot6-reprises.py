# CINQUIÈME CONTRÔLE (repris du quatrième), lot 6 : reprises. Les contrôles des lots 1, 3 et 5 dont l'attendu était faux ou périmé sont refaits ici avec le bon attendu,
# et ce que ces échecs ont fait découvrir est mesuré (quand le voile se pose sur l'écran du tir, premier tir simulé, double toucher sur « Tirer en direct »).
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
B = charger('c5b4', 'c5-outils-b4.py')
charger('c5o', 'c5-outils.py')
from c5o import *
L = '6'
PARTIE = sys.argv[1] if len(sys.argv) > 1 else 'tout'
def veux(x): return PARTIE in ('tout', x)
def xy(p, sel):
    b = p.eval_on_selector(sel, 'e => { e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def ecoute(p): p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(60)
SOURD = "!!document.querySelector('.sourd')"
COCHES = "[...document.querySelectorAll('[data-gong]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => Number(b.dataset.gong)).sort((a, b) => a - b)"
FILM = '/tmp/ce-b4/film/cible.y4m'
# Relevé dans la page, toutes les 20 ms : écran affiché, voile posé, état du tir.
RELEVE = """() => { window.__rel = []; const t0 = performance.now(); window.__relId = setInterval(() => { const t = window.tir.etat().tir; window.__rel.push([Math.round(performance.now() - t0), location.hash, !!document.querySelector('.sourd'), t ? t.etat : null, !!document.querySelector('#btn-quitter'), !!document.querySelector('.voile')]); }, 20); }"""
def resume_releve(rel):
    """Rend les instants (ms) : écran du tir affiché, voile posé, voile parti, tir prêt."""
    def premier(f): return next((r[0] for r in rel if f(r)), None)
    affiche = premier(lambda r: r[4]); pose = premier(lambda r: r[2] and r[4]); pret = premier(lambda r: r[3] == 'compte')
    parti = next((r[0] for r in rel if pose is not None and r[0] > pose and not r[2]), None)
    sans = [r[0] for r in rel if r[4] and not r[2] and (pose is None or r[0] < pose)]
    return dict(ecran_affiche=affiche, voile_pose=pose, voile_parti=parti, tir_pret=pret, sans_voile_ms=(sans[-1] - sans[0] + 20) if sans else 0)

with sync_playwright() as pw:
    if veux('a'):
        # ---------- quand le voile se pose-t-il sur l'écran du tir ? ----------
        s = B.S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); ecoute(p); c = xy(p, '#btn-essai'); p.evaluate(RELEVE); p.touchscreen.tap(*c)
        p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000); p.wait_for_timeout(700); rel = p.evaluate('window.__rel'); re_ = resume_releve(rel)
        B.note(L, 'essai sans caméra : à quel moment l\'écran du tir cesse-t-il d\'obéir (ms après le toucher sur « Essayer sans caméra ») ?', 'constat', re_)
        s.fermer()
        # premier tir simulé : touché dès que le bouton s'allume, puis 400 ms et 500 ms après
        for attente, att in ((0, None), (400, 1), (500, 1)):
            s = B.S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); ecoute(p); p.tap('#btn-essai')
            p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte' && !document.querySelector('#btn-coup').disabled", timeout=20000); t0 = time.time(); c = xy(p, '#btn-coup')
            p.wait_for_timeout(max(0, attente - (time.time() - t0) * 1000)); v = p.evaluate(SOURD); p.touchscreen.tap(*c); d = (time.time() - t0) * 1000; p.wait_for_timeout(2500); n = len(s.etat()['tir']['impacts'])
            if att is None: B.note(L, 'tir simulé : « Tirer » touché à l\'instant où l\'essai est prêt : le tir part-il ?', 'constat', f'toucher {d:.0f} ms après ; voile posé à ce moment : {v} ; impacts : {n}')
            else: B.note(L, f'tir simulé : « Tirer » touché {attente} ms après que l\'essai est prêt : le tir part', n == att, f'toucher {d:.0f} ms après ; voile posé à ce moment : {v} ; impacts : {n}')
            if attente == 500:
                # quatre tirs de plus, chacun dès que le bouton le permet, puis « Annuler » et « Terminer » aussitôt
                voiles = []
                for i in range(4):
                    p.wait_for_function("!document.querySelector('#btn-coup').disabled"); p.wait_for_timeout(720); voiles.append(p.evaluate(SOURD)); p.touchscreen.tap(*xy(p, '#btn-coup')); p.wait_for_function(f"window.tir.etat().tir.impacts.length === {i + 2}", timeout=9000)
                t1 = time.time(); va = p.evaluate(SOURD); p.touchscreen.tap(*xy(p, '#btn-defaire')); p.wait_for_timeout(150); n5 = len(s.etat()['tir']['impacts']); vt = p.evaluate(SOURD); p.touchscreen.tap(*xy(p, '#btn-terminer')); p.wait_for_selector('#val-impacts', timeout=5000); r = s.resultat()
                B.note(L, 'tir simulé : quatre tirs de plus (un toutes les 0,7 s, cadence du bouton), « Annuler » dès le cinquième impact, « Terminer » 150 ms après : aucun toucher perdu, 4 impacts au résultat', n5 == 4 and B.nombre(r['impacts']) == 4 and not any(voiles) and not va and not vt, f'voile posé avant un tir : {voiles} ; avant « Annuler » : {va} ; avant « Terminer » : {vt} ; après « Annuler » : {n5} impacts ; résultat {r["impacts"]}')
                B.note(L, 'tir simulé : console', not [x for x in s.logs if 'blocked by Playwright' not in x], s.logs[:3])
            s.fermer()
        # ---------- caméra (film injecté) : quand le voile se pose ; « Tirer en direct » touché deux fois ----------
        def camera():
            nav = pw.chromium.launch(headless=True, args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', f'--use-file-for-fake-video-capture={FILM}'])
            s = B.S(pw, ctx=nav.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR', timezone_id='Europe/Paris', device_scale_factor=2, permissions=['camera'], service_workers='block')); s.nav = nav
            p = s.ouvrir(); s.choisir('c50'); s.aller('#/tir', '#btn-direct'); ecoute(p); return s, p
        vus = {}
        for cle, ecarts in (('un', []), ('deux collés', [0]), ('deux à 150 ms', [150]), ('deux à 300 ms', [300])):
            try:
                s, p = camera(); c = xy(p, '#btn-direct'); p.evaluate(RELEVE); p.touchscreen.tap(*c)
                for e in ecarts:
                    if e: p.wait_for_timeout(e)
                    p.touchscreen.tap(*c)
                p.wait_for_timeout(4500); e_ = s.etat(); rel = p.evaluate('window.__rel')
                vus[cle] = dict(route=e_['route'], tir=e_['tir']['etat'] if e_['tir'] else None, feuille=(p.inner_text('.voile #feuille-titre') if p.query_selector('.voile') else None), console=[x for x in s.logs if 'blocked by Playwright' not in x][:2])
                if cle == 'un': B.note(L, 'caméra (film injecté) : à quel moment l\'écran du direct cesse-t-il d\'obéir (ms après le toucher sur « Tirer en direct ») ?', 'constat', resume_releve(rel))
                s.fermer()
            except Exception as ex: vus[cle] = {'erreur': str(ex)[:200]}
        diff = {k: v for k, v in vus.items() if k != 'un' and v != vus['un']}
        B.note(L, 'caméra (film injecté) : « Tirer en direct » touché deux fois (collé, 150 ms, 300 ms) donne le même état qu\'un seul toucher : direct lancé, aucune feuille', not diff and vus['un'].get('route') == '#/direct' and vus['un'].get('feuille') is None, f"un toucher : {vus['un']} ; différences : {diff}")

    if veux('b'):
        # ---------- reprise du lot 1 : « Pause » voulu après l'arrivée seule de « tirez » ----------
        for attente in (400, 500):
            s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'ATTENTION'); m = s.m(); c = centre(p, '#btn-min-pause')
            s.avancer(int(m['reste_ms']) + 20); p.wait_for_function("window.tir.etat().minuteur.mot === 'TIREZ'"); t0 = time.time(); p.wait_for_timeout(max(0, attente - (time.time() - t0) * 1000)); p.touchscreen.tap(*c); d = (time.time() - t0) * 1000; p.wait_for_timeout(120); m2 = s.m()
            note(L, f'reprise : « Pause » touché {attente} ms après l\'affichage de « tirez » (arrivé seul) : pris', m2['mot'] == 'TIREZ' and m2['pause'], f'toucher {d:.0f} ms après l\'affichage ; en pause : {m2["pause"]}')
            s.fermer()
        # un toucher qui arrive tout de suite après l'arrivée seule de « tirez » est pris lui aussi (règle annoncée : la garde ne repart pas quand l'étape change seule)
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'ATTENTION'); m = s.m(); c = centre(p, '#btn-min-pause')
        s.avancer(int(m['reste_ms']) + 20); p.wait_for_function("window.tir.etat().minuteur.mot === 'TIREZ'"); t0 = time.time(); p.touchscreen.tap(*c); d = (time.time() - t0) * 1000; p.wait_for_timeout(120); m2 = s.m()
        note(L, 'C3-D5 épreuve : « Pause » touché à l\'instant où « tirez » s\'affiche (arrivé seul) : pris', m2['mot'] == 'TIREZ' and m2['pause'], f'toucher {d:.0f} ms après l\'affichage ; en pause : {m2["pause"]}')
        s.fermer()
        # ---------- reprise du lot 1 : C2-D2 (d), le toucher arrive une fois le « stop » affiché ----------
        for (w, h) in ((390, 844), (320, 568)):
            for vise in ('#btn-min-pause', '#btn-min-arreter'):
                for retard in (30, 200, 330):
                    s = S(pw, w=w, h=h); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'TIREZ' and m['i'] == 7); m = s.m(); c = centre(p, vise)
                    s.avancer(int(m['reste_ms']) + 20); p.wait_for_function("window.tir.etat().minuteur.mot === 'STOP'"); t0 = time.time(); p.wait_for_timeout(max(0, retard - (time.time() - t0) * 1000)); p.touchscreen.tap(*c); d = (time.time() - t0) * 1000
                    p.wait_for_timeout(450); m2 = s.m(); apres = p.evaluate(COCHES)
                    note(L, f'reprise C2-D2 (d) {w} × {h} : toucher visant « {"Pause" if "pause" in vise else "Arrêter"} » arrivé {retard} ms après l\'affichage du « stop » : aucun gong coché, rien de validé, ni pause ni arrêt armé', m2['mot'] == 'STOP' and apres == [] and not m2['valide'] and not m2['arret'] and not m2['pause'], f'toucher {d:.0f} ms après ; gongs cochés : {apres}, validé {m2["valide"]}, arrêt armé {m2["arret"]}, pause {m2["pause"]}')
                    s.fermer()
            # le toucher arrive dans le dernier dixième de seconde du « tirez » (l'écran montre encore « tirez », 0 s)
            for vise in ('#btn-min-pause', '#btn-min-arreter'):
                vus = []
                for essai in range(3):
                    s = S(pw, w=w, h=h); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'TIREZ' and m['i'] == 7); m = s.m(); c = centre(p, vise)
                    s.avancer(int(m['reste_ms']) - 30); p.touchscreen.tap(*c); p.wait_for_timeout(600); m2 = s.m(); apres = p.evaluate(COCHES); lib = s.texte('#btn-min-arreter')
                    vus.append(dict(mot=m2['mot'], pause=m2['pause'], arret=m2['arret'], coches=apres, valide=m2['valide'], bouton=lib)); s.fermer()
                if 'pause' in vise: note(L, f'{w} × {h} : « Pause » touché dans les derniers instants du « tirez » : la pause est prise sur « tirez », aucun gong coché, rien de validé', all(v['mot'] == 'TIREZ' and v['pause'] and v['coches'] == [] and not v['valide'] for v in vus), vus)
                else: note(L, f'{w} × {h} : « Arrêter » touché dans les derniers instants du « tirez » : l\'arrêt reste armé sur le « stop » qui suit (« Confirmer l\'arrêt »), aucun gong coché, rien de validé', all(v['mot'] == 'STOP' and v['arret'] and v['bouton'] == "Confirmer l'arrêt" and v['coches'] == [] and not v['valide'] for v in vus), vus)

    if veux('c'):
        # ---------- reprise du lot 3 : « Essayer sans caméra » touché deux fois, états comparés une fois l'essai prêt ----------
        vus = {}
        for cle, ecarts in (('un', []), ('deux collés', [0]), ('deux à 150 ms', [150]), ('deux à 300 ms', [300])):
            s = B.S(pw, jour='2026-12-29T10:00:00', service_workers='block'); p = s.ouvrir(); s.choisir('c50'); ecoute(p); c = xy(p, '#btn-essai'); p.touchscreen.tap(*c)
            for e in ecarts:
                if e: p.wait_for_timeout(e)
                p.touchscreen.tap(*c)
            p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000); p.wait_for_timeout(1200); e_ = s.etat()
            vus[cle] = dict(route=e_['route'], tir=e_['tir']['etat'], impacts=len(e_['tir']['impacts']), titre=p.inner_text('h1'), feuille=(p.inner_text('.voile #feuille-titre') if p.query_selector('.voile') else None), console=[x for x in s.logs if 'blocked by Playwright' not in x][:2]); s.fermer()
        diff = {k: v for k, v in vus.items() if k != 'un' and v != vus['un']}
        B.note(L, 'reprise : accueil, « Essayer sans caméra » touché deux fois (collé, 150 ms, 300 ms) : une fois l\'essai prêt, même état qu\'avec un seul toucher, aucun tir parti', not diff and vus['un']['impacts'] == 0 and vus['un']['route'] == '#/essai', f"un toucher : {vus['un']} ; différences : {diff}")
        # ---------- reprise du lot 3 : page rechargée pendant que le voile est posé ----------
        s = B.S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); ecoute(p); s.aller('#/materiel', '#btn-arme-ajouter'); a0 = p.evaluate(SOURD); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_selector('#btn-arme-ajouter'); t0 = time.time()
        p.wait_for_function("!document.querySelector('.sourd')", timeout=3000); d = (time.time() - t0) * 1000; p.wait_for_timeout(60); p.touchscreen.tap(*xy(p, '#btn-arme-ajouter')); p.wait_for_timeout(200); t = p.inner_text('.voile #feuille-titre') if p.query_selector('.voile') else None
        B.note(L, 'reprise : page rechargée pendant que le voile est posé : au retour le voile part en moins d\'une demi-seconde, puis l\'écran répond', d < 500 and t == 'Nouvelle arme', f'voile posé avant de recharger : {a0} ; parti {d:.0f} ms après l\'affichage ; feuille ouverte ensuite : {t}')
        s.fermer()
import json
R_tous = B.R + R
json.dump(R_tous, open(D + f'c5-lot6-{PARTIE}-resultats.json', 'w'), ensure_ascii=False, indent=1)
c = lambda r: sum(1 for x in R_tous if x['resultat'] == r)
print(f"\n{c('réussi')} réussis, {c('échec')} échecs, {c('non fait')} non faits, {c('constat')} constats / {len(R_tous)}")
