#!/usr/bin/env python3
"""P4-a17 : quatrième contrôle. Une série interrompue attend déjà ; une photo est validée : la série interrompue de l'autre tir
reste-t-elle ? (Mon scénario E1 ne le dit plus : depuis que la série s'écrit d'un seul bloc, ce bloc finit avant que le tir commence.)
Puis C1 avec un retard de 100 ms seulement. Tir simulé et photo de synthèse."""
import importlib.util as _iu, os as _os, sys as _sys
_ICI = _os.path.dirname(_os.path.abspath(__file__))
_s = _iu.spec_from_file_location('nav', _os.path.join(_ICI, 'P5-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
import sys
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, proteger
_argv = sys.argv; sys.argv = [_argv[0]]
_s2 = _iu.spec_from_file_location('a11', _os.path.join(_ICI, 'P5-a11_troisieme.py')); a11 = _iu.module_from_spec(_s2); _s2.loader.exec_module(a11)
sys.argv = _argv
neuve, donnees, coup, recharger, photo_valider, PRET = a11.neuve, a11.donnees, a11.coup, a11.recharger, a11.photo_valider, a11.PRET

C = Carnet('A17-photo-et-serie-interrompue')
SEUL = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
with sync_playwright() as jeu:
    nav = jeu.chromium.launch()
    if SEUL is None or 'W1' in SEUL:
        def sc():
            t = neuve(nav); q = t.page
            t.essai_pret(); coup(q, 0); q.wait_for_timeout(760); coup(q, 1); q.wait_for_function('window.tir.etat().tir.impacts.length >= 2', timeout=8000); q.wait_for_timeout(600)
            recharger(t); q.wait_for_selector('#btn-brouillon-voir'); d0 = donnees(t)
            photo_valider(t, 5); t.toucher('#btn-photo-valider'); q.wait_for_selector('#val-impacts', timeout=20000); q.wait_for_timeout(400); d = donnees(t)
            t.aller('#/tir'); t.titre('Tir'); q.wait_for_timeout(400); propose = q.query_selector('#btn-brouillon-voir') is not None
            C.note('W1', 'Une série interrompue de 2 impacts attend ; une photo est validée : la photo est gardée, et la série interrompue de l\'autre tir reste proposée', d['brouillon'] == 2 and len(d['series']) == 1 and d['series'][0]['mode'] == 'photo' and propose,
                   obtenu=f'avant la photo : série interrompue {d0["brouillon"]} impacts ; après : séries {[(s["mode"], s["n"]) for s in d["series"]]}, série interrompue {d["brouillon"]} ; proposée sur l\'accueil : {propose}',
                   attendu='une série d\'après photo, la série interrompue de 2 impacts toujours là', etapes='page neuve, C50 ; tir simulé, 2 tirs comptés ; recharger la page ; adresse #/photo, photo analysée, « Valider » ; onglet Tir')
            t.fermer()
        proteger(C, 'W1', 'photo validée, série interrompue d\'un autre tir', sc)
    if SEUL is None or 'W2' in SEUL:
        def sc():
            t = neuve(nav); q = t.page
            t.essai_pret(); coup(q, 0); q.wait_for_timeout(760); coup(q, 1); q.wait_for_function('window.tir.etat().tir.impacts.length >= 2', timeout=8000); q.wait_for_timeout(800)
            t.lent(ecritures=100)
            q.wait_for_function(PRET); q.tap('#btn-coup'); q.wait_for_timeout(150); q.tap('#btn-terminer')
            q.wait_for_selector('#val-impacts', timeout=20000); q.wait_for_timeout(2500); t.vite(); d = donnees(t)
            t.aller('#/tir'); t.titre('Tir'); q.wait_for_timeout(500); txt = q.query_selector('#brouillon') is not None
            C.note('W2', 'Même scénario que C1, fin d\'écriture annoncée 100 ms en retard seulement : pas de « série interrompue » pour la série gardée', not txt, obtenu=f'série gardée : {[s["n"] for s in d["series"]]} impacts ; série interrompue en base : {d["brouillon"]} ; bloc sur l\'accueil : {txt}')
            t.fermer()
        proteger(C, 'W2', 'tir compté pendant un enregistrement de 100 ms', sc)
    nav.close()
C.ecrire()
