#!/usr/bin/env python3
"""P3-a14 : troisième contrôle. Verrou d'écran du tir en direct, avec une doublure du verrou (le navigateur d'essai refuse le vrai) :
tir quitté pendant que le verrou est demandé ; le verrou accordé ensuite est-il rendu ? Film de synthèse à la place de la caméra."""
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P3-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, proteger, PHOTOS

C = Carnet('A14-verrou-tir')
with sync_playwright() as jeu:
    nav = jeu.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', f'--use-file-for-fake-video-capture={PHOTOS / "film.y4m"}'])
    def sc():
        for mode, bouton in (('caméra', '#btn-direct'), ('essai sans caméra', '#btn-essai')):
            t = Tel(nav, permissions=['camera']); q = t.ouvrir(); t.choisir('c50')
            t.lent(verrou=2500, verrouFaux=True)
            t.toucher(bouton)
            # Quitter tôt, pendant que la doublure fait attendre le verrou (elle répond 2,5 s après la demande).
            q.wait_for_function("location.hash === '#/direct' || location.hash === '#/essai'", timeout=8000); q.wait_for_timeout(500)
            avant = t.vue()['verrous']; q.go_back(); t.titre('Tir'); q.wait_for_timeout(3800); apres = t.vue()['verrous']
            if avant or not apres:
                C.non_lance(f'J1-{mode}', f'Tir ({mode}) quitté pendant la demande du verrou d\'écran', f'je n\'ai pas su quitter pendant la demande : verrous avant de quitter {avant}, après {apres}')
            else:
                C.note(f'J1-{mode}', f'Doublure du verrou d\'écran, accordée 2,5 s après la demande ; tir ({mode}) quitté 0,5 s après son ouverture : le verrou accordé ensuite est rendu', apres == [True],
                       obtenu=f'verrous avant de quitter : {avant} ; accordés ensuite, rendus ou non : {apres}', attendu='[True]')
            t.fermer()
    proteger(C, 'J1', 'verrou du tir', sc)
    nav.close()
C.ecrire()
