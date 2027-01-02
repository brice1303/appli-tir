#!/usr/bin/env python3
"""P4-a16 : quatrième contrôle. Un tir part juste avant « Terminer » et n'est compté que pendant l'enregistrement de la série :
la série interrompue revient-elle après coup, pour une série déjà gardée ? Même scénario que C1 (second contrôle), avec plusieurs
durées d'enregistrement, et avec un bloc d'écriture réellement retenu. Tir simulé : rien ici n'est une vraie caméra."""
import importlib.util as _iu, os as _os, sys as _sys
_ICI = _os.path.dirname(_os.path.abspath(__file__))
_s = _iu.spec_from_file_location('nav', _os.path.join(_ICI, 'P4-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
import sys
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, proteger
_argv = sys.argv; sys.argv = [_argv[0]]
_s2 = _iu.spec_from_file_location('a11', _os.path.join(_ICI, 'P4-a11_troisieme.py')); a11 = _iu.module_from_spec(_s2); _s2.loader.exec_module(a11)
sys.argv = _argv
neuve, donnees, coup, PRET = a11.neuve, a11.donnees, a11.coup, a11.PRET

C = Carnet('A16-tir-pendant-enregistrement' + (('-' + sys.argv[1]) if len(sys.argv) > 1 else ''))
with sync_playwright() as jeu:
    nav = jeu.chromium.launch()
    for genre, ms in (('aucun retard', 0), ('fin d\'écriture annoncée en retard', 300), ('fin d\'écriture annoncée en retard', 600), ('fin d\'écriture annoncée en retard', 1000), ('bloc d\'écriture retenu', 1500)):
        def sc(genre=genre, ms=ms):
            t = neuve(nav); q = t.page
            t.essai_pret(); coup(q, 0); q.wait_for_timeout(760); coup(q, 1); q.wait_for_function('window.tir.etat().tir.impacts.length >= 2', timeout=8000); q.wait_for_timeout(800)
            if ms: t.lent(**({'idb': {'impacts': ms}} if genre.startswith('bloc') else {'ecritures': ms}))
            q.wait_for_function(PRET); q.tap('#btn-coup'); q.wait_for_timeout(150); q.tap('#btn-terminer')
            q.wait_for_selector('#val-impacts', timeout=20000); q.wait_for_timeout(2500)
            n = q.inner_text('#val-impacts'); t.vite(); d = donnees(t)
            t.aller('#/tir'); t.titre('Tir'); q.wait_for_timeout(500)
            txt = q.inner_text('#brouillon').replace('\n', ' / ')[:100] if q.query_selector('#brouillon') else ''; boutons = q.query_selector('#btn-essai') is not None
            ident = f'U-{"bloc" if genre.startswith("bloc") else "fin"}-{ms}'
            C.note(ident, f'Tir simulé, 2 impacts ; « Tirer un coup », « Terminer » 0,15 s après ; {genre}{f" ({ms} ms)" if ms else ""} : l\'accueil ne propose pas de « série interrompue » pour la série qu\'on vient de garder', not txt,
                   obtenu=f'résultat affiché : {n} impacts ; série gardée : {[s["n"] for s in d["series"]]} impacts ; série interrompue en base : {d["brouillon"]} ; accueil : « {txt or "pas de série interrompue"} » ; boutons de tir présents : {boutons}',
                   attendu='pas de série interrompue pour une série déjà gardée', preuve=t.capture(ident) if txt else None,
                   etapes=f'page neuve, C50 ; tir simulé, 2 tirs comptés ; {genre}{f" de {ms} ms" if ms else ""} ; « Tirer un coup » ; 0,15 s : « Terminer » ; attendre le résultat ; onglet Tir')
            t.fermer()
        proteger(C, f'U-{ms}', 'tir compté pendant l\'enregistrement', sc)
    nav.close()
C.ecrire()
