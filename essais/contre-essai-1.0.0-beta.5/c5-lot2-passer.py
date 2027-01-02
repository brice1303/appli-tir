# CINQUIÈME CONTRÔLE, lot 2 : C4-D2. « Passer cette attente » touché juste après la fin de la préparation arrivée à son terme.
# Nouvelle règle annoncée : la garde repart à chaque étape qu'on peut passer (préparation, chargement), qu'elle arrive par un toucher ou toute seule.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c5o', 'c5-outils.py')
from c5o import *
L = '2'
PARTIE = sys.argv[1] if len(sys.argv) > 1 else 'tout'
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def court(m): return f"étape {m['i'] + 1} {m['mot']}, reste {round(m['reste_ms'] / 1000, 1) if m['reste_ms'] is not None else '—'} s, pause {m['pause']}, arrêt armé {m['arret']}"
CHARGEZ = "window.tir.etat().minuteur.mot === 'CHARGEZ'"
with sync_playwright() as pw:
    for ident in [x for x in ('830', '821') if PARTIE in ('tout', x)]:
        # (a) le geste du quatrième contrôle, tel quel : l'heure de fin passe, puis le toucher 60 ou 250 ms après
        for retard in (60, 250):
            for essai in (1, 2):
                s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident); m = s.m(); c = centre(p, '#btn-min-passer')
                s.avancer(int(m['reste_ms']) + 20); p.wait_for_timeout(retard); p.touchscreen.tap(*c); p.wait_for_timeout(300); m2 = s.m(); p.wait_for_timeout(300); v = s.sourd()
                note(L, f'C4-D2 épreuve {ident}, « Passer cette attente » touché {retard} ms après la fin de la préparation arrivée à son terme (essai {essai}) : on reste au chargement, la minute entière, et le voile est parti ensuite', m2['i'] == 1 and m2['mot'] == 'CHARGEZ' and m2['reste_ms'] > 58500 and not m2['pause'] and not m2['arret'] and not v, court(m2) + f' ; voile une demi-seconde après : {v}')
                s.fermer()
        # (b) une fois « chargez » affiché : ignoré à 30, 150, 300 ms ; pris à 400 et 500 ms (voulu)
        for retard, pris in ((30, False), (150, False), (300, False), (400, True), (500, True)):
            s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident); m = s.m(); c = centre(p, '#btn-min-passer')
            s.avancer(int(m['reste_ms']) + 20); p.wait_for_function(CHARGEZ); t0 = time.time(); p.wait_for_timeout(max(0, retard - (time.time() - t0) * 1000)); p.touchscreen.tap(*c); d = (time.time() - t0) * 1000; p.wait_for_timeout(250); m2 = s.m()
            if pris: note(L, f'épreuve {ident}, « Passer cette attente » touché {retard} ms après l\'affichage de « chargez » (arrivé seul), voulu : le chargement est passé', m2['i'] == 2, f'toucher {d:.0f} ms après ; ' + court(m2))
            else: note(L, f'C4-D2 épreuve {ident}, « Passer cette attente » touché {retard} ms après l\'affichage de « chargez » (arrivé seul) : ignoré, on reste au chargement', m2['i'] == 1 and m2['mot'] == 'CHARGEZ' and m2['reste_ms'] > 58500, f'toucher {d:.0f} ms après ; ' + court(m2))
            s.fermer()
        # (c) « Pause » et « Arrêter » autour de l'arrivée seule de « chargez »
        for retard in (100, 400):
            s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident); m = s.m(); c = centre(p, '#btn-min-pause')
            s.avancer(int(m['reste_ms']) + 20); p.wait_for_function(CHARGEZ); t0 = time.time(); p.wait_for_timeout(max(0, retard - (time.time() - t0) * 1000)); p.touchscreen.tap(*c); d = (time.time() - t0) * 1000; p.wait_for_timeout(200); m2 = s.m()
            if retard == 400: note(L, f'épreuve {ident}, « Pause » touché 400 ms après l\'affichage de « chargez » (arrivé seul) : pris', m2['pause'] and m2['mot'] == 'CHARGEZ', f'toucher {d:.0f} ms après ; ' + court(m2))
            else: note(L, f'épreuve {ident}, « Pause » touché 100 ms après l\'affichage de « chargez » (arrivé seul) : pris ou ignoré ?', 'constat', f'toucher {d:.0f} ms après ; ' + court(m2))
            s.fermer()
        # arrêt armé 1,2 s avant la fin de la préparation, « Confirmer l'arrêt » 0,6 s après l'arrivée de « chargez » : du premier coup
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident); m = s.m(); s.avancer(int(m['reste_ms']) - 1200); p.wait_for_timeout(420); p.tap('#btn-min-arreter'); m1 = s.m()
        s.avancer(1300); p.wait_for_function(CHARGEZ); p.wait_for_timeout(600); m2 = s.m(); lib = s.texte('#btn-min-arreter'); p.touchscreen.tap(*centre(p, '#btn-min-arreter')); p.wait_for_timeout(600)
        note(L, f'épreuve {ident}, « Arrêter » 1,2 s avant la fin de la préparation, « chargez » arrive seul, « Confirmer l\'arrêt » 0,6 s après : arrêté du premier coup', m1['arret'] and m2['arret'] and lib == "Confirmer l'arrêt" and p.query_selector('#minuteur-cours') is None, f"armé avant : {m1['arret']} ; sur « chargez » : {m2['arret']}, bouton « {lib} » ; plein écran fermé : {p.query_selector('#minuteur-cours') is None}")
        note(L, f'épreuve {ident}, lot 2 : console', not s.logs, s.logs[:3]); s.fermer()
    # (d) retiré : dans l'épreuve 830, après les essais vient un « stop » qui attend le tireur ; aucun autre chargement n'arrive seul (mon attendu était faux).
    sauver(f'c5-lot2-{PARTIE}-resultats.json')
