# CINQUIÈME CONTRÔLE (repris du quatrième) (repris du troisième), lot 3f : l'écran reste-t-il sourd ? Programme libre aux étapes d'une seconde (le voile se pose un tiers de seconde à chaque étape) :
# peut-on le mettre en pause, l'arrêter ? Horloge réelle, vrais touchers.
import sys, importlib.util, time, random
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c5o', 'c5-outils.py')
from c5o import *
L = '3f'
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
random.seed(3)
with sync_playwright() as pw:
    for duree in (1, 2, 3):
        s = S(pw, horloge=False); p = s.ouvrir()
        p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', f'Cadence {duree} s'); p.fill('#ph-duree-0', str(duree)); p.fill('#ph-duree-1', str(duree)); p.fill('#prog-tours', '50'); p.select_option('#prog-depart', 'aucun'); p.wait_for_timeout(80)
        p.tap('.feuille [data-action="garder"]'); s.sans_voile()
        def lancer():
            s.sans_voile(); p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(700)
        # (a) « Pause » : dix touchers à des instants quelconques
        lancer(); pris = 0
        for k in range(10):
            p.wait_for_timeout(random.randint(150, 1900)); c = centre(p, '#btn-min-pause'); p.touchscreen.tap(*c); p.wait_for_timeout(120)
            if s.m()['pause']:
                pris += 1; p.wait_for_timeout(450); p.tap('#btn-min-reprendre'); p.wait_for_function("!window.tir.etat().minuteur.pause")
        note(L, f'C3-D5 étapes de {duree} s : « Pause » touché dix fois à des instants quelconques : les dix sont pris', pris == 10, f'{pris} sur 10')
        # (b) « Arrêter », puis « Confirmer l'arrêt » une demi-seconde plus tard : huit tentatives
        arrets = 0; essais = 0
        for k in range(8):
            if p.query_selector('#minuteur-cours') is None: break
            essais += 1; p.wait_for_timeout(random.randint(150, 1900)); c = centre(p, '#btn-min-arreter'); p.touchscreen.tap(*c); p.wait_for_timeout(500); c = centre(p, '#btn-min-arreter') if p.query_selector('#btn-min-arreter') else c; p.touchscreen.tap(*c); p.wait_for_timeout(500)
            if p.query_selector('#minuteur-cours') is None: arrets += 1
        note(L, f'étapes de {duree} s : « Arrêter » puis « Confirmer l\'arrêt » une demi-seconde après : arrêté à la {essais}e tentative ?' if arrets else f'étapes de {duree} s : « Arrêter » puis « Confirmer l\'arrêt » une demi-seconde après : huit tentatives sans arrêt', bool(arrets) and essais == 1, f'{essais} tentative(s), arrêté : {bool(arrets)}')
        # (c) le chemin qui marche à coup sûr : « Pause », puis « Arrêter » et sa confirmation
        if p.query_selector('#minuteur-cours') is None: lancer()
        t0 = time.time()
        for k in range(20):
            c = centre(p, '#btn-min-pause'); p.touchscreen.tap(*c); p.wait_for_timeout(150)
            if s.m()['pause']: break
            p.wait_for_timeout(250)
        en_pause = s.m()['pause']; p.wait_for_timeout(450); p.tap('#btn-min-arreter'); p.wait_for_timeout(500); p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves'); d = time.time() - t0
        note(L, f'étapes de {duree} s : par « Pause », puis « Arrêter » et « Confirmer l\'arrêt » : le programme s\'arrête', en_pause and s.texte('#minuteur-annonce') == 'Minuteur arrêté.', f'pause obtenue au {k + 1}e toucher ; arrêté en {d:.1f} s')
        # (d) le bouton retour du navigateur arrête toujours
        lancer(); p.go_back(); p.wait_for_selector('#liste-epreuves'); p.wait_for_timeout(500)
        note(L, f'étapes de {duree} s : le bouton retour arrête le programme, l\'écran écoute de nouveau', s.texte('#minuteur-annonce') == 'Minuteur arrêté.' and not s.sourd(), s.texte('#minuteur-annonce'))
        note(L, f'étapes de {duree} s : console', not s.logs, s.logs[:3])
        s.fermer()
sauver('c5-lot3f-resultats.json')
