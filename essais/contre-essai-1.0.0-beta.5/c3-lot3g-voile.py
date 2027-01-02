# TROISIÈME CONTRÔLE, lot 3g : derniers contrôles du voile sourd. Toucher voulu après la fermeture d'une feuille (400 ms, 500 ms) ; horloge avancée
# d'un coup pendant que le voile est posé (feuille, étape du minuteur, résultat) ; onglet caché au moment où le voile se pose.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c3o', 'c3-outils.py')
from c3o import *
L = '3g'
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
CACHER = "(v) => { Object.defineProperty(document, 'visibilityState', { value: v, configurable: true }); Object.defineProperty(document, 'hidden', { value: v === 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"
with sync_playwright() as pw:
    # feuille fermée, toucher voulu à 100 (ignoré), 400 et 500 ms (pris) — horloge réelle
    s = S(pw, horloge=False); p = s.ouvrir()
    for attente, pris in ((100, False), (400, True), (500, True)):
        s.sans_voile(); p.tap('#btn-sons'); p.wait_for_selector('.voile #son-fichier'); s.ecoute(); p.wait_for_timeout(80)
        c = centre(p, '.feuille [data-action="fermer"]'); cible = centre(p, '#btn-programme-ajouter') if False else None
        p.evaluate("document.querySelector('.voile .feuille').scrollTop = 99999"); p.wait_for_timeout(60); c = centre(p, '.feuille [data-action="fermer"]')
        # le bouton du dessous qu'on voit alors à l'écran : « Régler les sons », la liste ayant défilé jusqu'à lui
        dessous = p.evaluate("(() => { const b = document.querySelector('#btn-sons'); const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, r.top >= 0 && r.bottom <= innerHeight]; })()"); assert dessous[2], dessous; dessous = dessous[:2]
        p.touchscreen.tap(*c); t0 = time.time(); p.wait_for_timeout(max(0, attente - 15)); p.touchscreen.tap(*dessous); d = (time.time() - t0) * 1000; p.wait_for_timeout(200)
        ouvert = s.texte('.voile #feuille-titre')
        note(L, f'feuille « Sons » fermée, toucher sur « Régler les sons » (dessous) {attente} ms après : {"pris" if pris else "ignoré (voulu)"}', (ouvert == 'Sons') == pris, f'toucher {d:.0f} ms après la fermeture ; feuille ouverte : {ouvert}')
        if ouvert: p.keyboard.press('Escape')
    s.fermer()
    # horloge avancée d'un coup pendant que le voile est posé
    s = S(pw); p = s.ouvrir()
    p.tap('#btn-sons'); p.wait_for_selector('.voile #son-fichier'); p.clock.fast_forward(600000); p.wait_for_timeout(120); a = s.sourd(); p.keyboard.press('Escape'); p.wait_for_function("!document.querySelector('.voile')"); p.clock.fast_forward(600000); p.wait_for_timeout(120); b = s.sourd()
    note(L, 'feuille ouverte puis fermée, horloge avancée de 10 minutes à chaque fois : aucun voile ne reste', not a and not b, f'après ouverture : {a} ; après fermeture : {b}')
    s.demarrer_epreuve('821'); p.wait_for_timeout(450); p.tap('#btn-min-passer'); p.clock.fast_forward(30000); p.wait_for_timeout(150); a = s.sourd(); m = s.m()
    c = centre(p, '#btn-min-pause'); p.touchscreen.tap(*c); p.wait_for_timeout(150); m2 = s.m()
    note(L, 'minuteur : étape passée, horloge avancée de 30 s aussitôt : pas de voile resté, « Pause » obéit', not a and m['mot'] == 'CHARGEZ' and m2['pause'], f"voile : {a} ; étape {m['mot']}, reste {m['reste_ms'] / 1000:.0f} s ; en pause : {m2['pause']}")
    p.wait_for_timeout(450); p.tap('#btn-min-reprendre'); p.wait_for_timeout(100)
    # onglet caché au moment où une étape arrive, puis revenu
    m = s.m(); p.evaluate(CACHER, 'hidden'); p.clock.fast_forward(int(m['reste_ms']) + 500); p.evaluate(CACHER, 'visible'); p.wait_for_timeout(500); a = s.sourd(); m = s.m()
    c = centre(p, '#btn-min-pause'); p.touchscreen.tap(*c); p.wait_for_timeout(150); m2 = s.m()
    note(L, 'minuteur : onglet caché pendant qu\'une étape arrive, revenu : une demi-seconde après, pas de voile, « Pause » obéit', not a and m2['pause'], f"voile : {a} ; étape {m['mot']} ; en pause : {m2['pause']}")
    p.wait_for_timeout(450); p.tap('#btn-min-reprendre')
    s.finir(tombes=[0]); p.clock.fast_forward(600000); p.wait_for_timeout(150); a = s.sourd(); p.tap('#match-series [data-rang="0"][data-pas="1"]', timeout=3000); p.wait_for_timeout(80)
    note(L, 'résultat : horloge avancée de 10 minutes aussitôt affiché : pas de voile resté, « plus » obéit', not a and s.texte('#match-series-0').startswith('2 gongs'), f"voile : {a} ; {s.texte('#match-series-0')}")
    # page rechargée sur le résultat pendant le voile ; bouton retour pendant le voile d'une étape
    p.reload(); p.wait_for_selector('#btn-match-reprendre'); a = s.sourd(); p.tap('#btn-match-reprendre', timeout=3000); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450); b = s.sourd()
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); p.wait_for_timeout(450); c_ = s.sourd()
    note(L, 'page rechargée sur le résultat, « Voir le résultat », « Garder ce match » : à chaque écran le voile part, le match est gardé', not a and not b and not c_ and len(s.bd()['magasins']['matchs']) == 1, f'voile : {a}, {b}, {c_}')
    s.sans_voile(); s.demarrer_epreuve('821'); p.go_back(); p.wait_for_selector('#liste-epreuves'); p.wait_for_timeout(450); a = s.sourd(); p.tap('#btn-sons', timeout=3000); p.wait_for_selector('.voile #son-fichier')
    note(L, 'bouton retour pendant la préparation : liste affichée, pas de voile resté, un toucher ouvre « Sons »', not a, f'voile : {a}')
    note(L, 'voile : console', not s.logs, s.logs[:3])
    s.fermer()
sauver('c3-lot3g-resultats.json')
