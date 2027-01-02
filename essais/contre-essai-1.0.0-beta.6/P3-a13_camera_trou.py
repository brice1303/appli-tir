#!/usr/bin/env python3
"""P3-a13 : troisième contrôle. À la caméra (film de synthèse à la place de la caméra), la taille de trou attendue par le
comptage vient toujours du calibre de l'arme par défaut : l'équipe dit que rien n'a changé là. Rien ici n'est une vraie caméra."""
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P3-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, proteger, PHOTOS

C = Carnet('A13-camera-trou')
with sync_playwright() as jeu:
    nav = jeu.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', f'--use-file-for-fake-video-capture={PHOTOS / "film.y4m"}'])
    def sc():
        lus = {}
        for cal, nom in ((None, 'aucune arme'), ('9', '9 mm'), ('11.5', '.45')):
            t = Tel(nav, permissions=['camera']); q = t.ouvrir(); t.choisir('c50')
            if cal:
                t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel'); t.toucher('#btn-arme-ajouter'); q.fill('#fiche-arme-nom', 'Gros calibre'); q.fill('#fiche-arme-distance', '25'); q.select_option('#fiche-arme-calibre', cal)
                t.toucher('.feuille button[type="submit"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(300)
                t.toucher('nav a[href="#/tir"]'); t.titre('Tir')
            t.toucher('#btn-direct')
            q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000); q.wait_for_timeout(2500)
            e = t.etat()['tir']; lus[nom] = (e.get('trouAttenduPx'), e['geometrie']['mmParPixel'], float(cal) if cal else 5.6)
            t.fermer()
        ok = all(v[0] is not None and abs(v[0] - v[2] / v[1]) < 0.05 for v in lus.values())
        C.note('H1', 'Film à la place de la caméra, C50 : la taille de trou attendue est le calibre de l\'arme par défaut rapporté à l\'échelle (5,6 mm sans arme)', ok,
               obtenu=' ; '.join(f'{k} : {v[0] and round(v[0], 1)} points attendus à {v[1]:.3f} mm par point (calibre {v[2]} mm, soit {v[2] / v[1]:.1f}) ; un trou de 5,6 mm y ferait {5.6 / v[1]:.1f} points' for k, v in lus.items()),
               attendu='calibre de l\'arme par défaut divisé par l\'échelle, comme avant', etapes='film à la place de la caméra, C50 ; sans arme, puis avec une arme de 9 mm, puis de .45 par défaut ; « Tirer en direct » ; lire window.tir.etat().tir.trouAttenduPx')
    proteger(C, 'H1', 'taille de trou attendue à la caméra', sc)
    nav.close()
C.ecrire()
