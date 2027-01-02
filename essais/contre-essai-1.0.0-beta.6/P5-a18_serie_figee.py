#!/usr/bin/env python3
"""P5-a18 : cinquième contrôle. Dès « Terminer », la série est-elle figée jusqu'à la fin de l'enregistrement ?
V1 : « Annuler », « Tirer un coup » et la croix touchés pendant l'enregistrement. V3 : enregistrement refusé (écriture refusée
posée par moi) : l'écran obéit-il de nouveau, compte-t-il de nouveau, « Terminer » marche-t-il au second essai ? V4 : refus alors
que l'écran a été quitté. V5 : caméra (film de synthèse) : rien n'est analysé pendant l'enregistrement, caméra et verrou d'écran
rendus après. Rien ici n'est un vrai téléphone. Usage : python3 P5-a18_serie_figee.py [parties] [suffixe]"""
import importlib.util as _iu, os as _os, sys as _sys
_ICI = _os.path.dirname(_os.path.abspath(__file__))
_s = _iu.spec_from_file_location('nav', _os.path.join(_ICI, 'P5-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
import sys, time
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, proteger, PHOTOS, anomalies
_argv = sys.argv; sys.argv = [_argv[0]]
_s2 = _iu.spec_from_file_location('a11', _os.path.join(_ICI, 'P5-a11_troisieme.py')); a11 = _iu.module_from_spec(_s2); _s2.loader.exec_module(a11)
sys.argv = _argv
neuve, donnees, coup, recharger, PRET = a11.neuve, a11.donnees, a11.coup, a11.recharger, a11.PRET

C = Carnet('A18-serie-figee' + (('-' + sys.argv[2]) if len(sys.argv) > 2 else ''))
SEUL = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
veut = lambda r: SEUL is None or r in SEUL
N_ET_V = "(() => { const t = window.tir.etat().tir; return t ? [t.impacts.length, t.verite ? t.verite.length : null, t.images] : null; })()"


def deux_tirs(t):
    q = t.page
    t.essai_pret(); coup(q, 0); q.wait_for_timeout(760); coup(q, 1); q.wait_for_function('window.tir.etat().tir.impacts.length >= 2', timeout=8000); q.wait_for_timeout(900)


def main():
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', f'--use-file-for-fake-video-capture={PHOTOS / "film.y4m"}'])

        # --- V1 : touchers pendant l'enregistrement ----------------------------------------------------------------------
        if veut('V1'):
            for genre, retard in (('bloc d\'écriture retenu 2,5 s', {'idb': {'impacts': 2500}}), ('fin d\'écriture annoncée 3 s en retard', {'ecritures': 3000})):
                def sc(genre=genre, retard=retard):
                    t = neuve(nav); q = t.page; deux_tirs(t)
                    t.lent(**retard)
                    q.tap('#btn-terminer'); q.wait_for_timeout(250)
                    avant = q.evaluate(N_ET_V)
                    t.brut('#btn-defaire'); q.wait_for_timeout(450); t.brut('#btn-defaire'); q.wait_for_timeout(200)
                    t.brut('#btn-coup'); q.wait_for_timeout(200); t.brut('#btn-quitter'); q.wait_for_timeout(300)
                    q.keyboard.press('Tab'); q.keyboard.press('Enter'); q.wait_for_timeout(200)
                    pendant = q.evaluate(N_ET_V); v = t.vue()
                    ident = 'bloc' if 'bloc' in genre else 'fin'
                    C.note(f'V1-{ident}a', f'Tir simulé, 2 impacts ; « Terminer » ({genre}) ; pendant l\'enregistrement : « Annuler » deux fois, « Tirer un coup », la croix, puis Tab et Entrée au clavier : rien ne bouge',
                           pendant is not None and pendant[0] == 2 and pendant[1] == avant[1] and v['feuille'] is None and v['tirDom'],
                           obtenu=f'avant les touchers : {avant[0]} impacts, {avant[1]} tirs partis, {avant[2]} images analysées ; après : {pendant and pendant[0]} impacts, {pendant and pendant[1]} tirs partis, {pendant and pendant[2]} images ; feuille ouverte : {v["feuille"]} ; écran inerte : {v["inerte"]}',
                           attendu='2 impacts, aucun tir de plus, aucune feuille', etapes=f'page neuve, C50 ; tir simulé, 2 tirs comptés ; {genre} ; « Terminer » ; 0,25 s après : « Annuler », « Annuler », « Tirer un coup », la croix, Tab, Entrée')
                    C.note(f'V1-{ident}b', 'Pendant l\'enregistrement, plus aucune image n\'est analysée', pendant is not None and pendant[2] == avant[2], obtenu=f'{avant[2]} images avant, {pendant and pendant[2]} après 1,8 s')
                    q.wait_for_selector('#val-impacts', timeout=20000); q.wait_for_timeout(600); n = q.inner_text('#val-impacts'); vr = t.vue(); t.vite(); d = donnees(t)
                    C.note(f'V1-{ident}c', 'Ensuite : le résultat montre 2 impacts, la série est gardée une fois avec 2 impacts, rien n\'attend, et l\'écran du résultat n\'est pas inerte',
                           n == '2' and [s['n'] for s in d['series']] == [2] and d['brouillon'] is None and not vr['inerte'] and not anomalies(vr), obtenu=f'résultat : {n} impacts ; séries {[s["n"] for s in d["series"]]} ; série interrompue : {d["brouillon"]} ; inerte : {vr["inerte"]} ; écarts : {anomalies(vr) or "aucun"}')
                    t.toucher('nav a[href="#/tir"]'); t.titre('Tir'); q.wait_for_timeout(400); bloc = q.query_selector('#brouillon') is not None
                    t.essai_pret(); ok = coup(q, 0)
                    C.note(f'V1-{ident}d', 'L\'onglet Tir obéit ; l\'accueil est sans « Série interrompue » ; un nouveau tir simulé démarre et compte', not bloc and ok and not t.erreurs, obtenu=f'bloc « Série interrompue » : {bloc} ; nouveau tir parti : {ok} ; erreurs {t.erreurs[:1] or "aucune"}')
                    t.fermer()
                proteger(C, f'V1-{"bloc" if "bloc" in genre else "fin"}', 'touchers pendant l\'enregistrement', sc)

        # --- V3 : enregistrement refusé, on reste sur l'écran de tir -----------------------------------------------------------
        if veut('V3'):
            def sc():
                t = neuve(nav); q = t.page; deux_tirs(t)
                t.lent(idb={'seances': 1200}, echecPut='series')
                q.tap('#btn-terminer'); q.wait_for_timeout(300); t.brut('#btn-defaire'); q.wait_for_timeout(200)
                q.wait_for_selector('.feuille', timeout=10000); v = t.vue(); texte = q.inner_text('.feuille').replace('\n', ' / ')[:220]; d = donnees(t); pendant = q.evaluate(N_ET_V)
                C.note('V3a', 'Tir simulé, 2 impacts ; l\'écriture de la série est refusée (après 1,2 s d\'attente) : l\'appli le dit, rien n\'est écrit à moitié, les 2 impacts restent, et « Annuler » touché pendant l\'attente n\'a rien retiré',
                       v['feuille'] == 'La série n\'a pas pu être gardée' and len(d['series']) == 0 and d['brouillon'] == 2 and pendant[0] == 2,
                       obtenu=f'feuille « {v["feuille"]} » : {texte} ; séries {d["series"]} ; série interrompue : {d["brouillon"]} impacts ; à l\'écran : {pendant[0]} impacts',
                       attendu='message qui dit quoi faire, aucune série, série interrompue de 2 impacts', etapes='page neuve, C50 ; tir simulé, 2 tirs comptés ; toute écriture dans le magasin des séries refusée (bloc annulé, erreur de place) après une lecture retenue 1,2 s ; « Terminer » ; 0,3 s : « Annuler »')
                t.toucher('.feuille [data-action="fermer"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(450)
                v = t.vue(); bouton = q.evaluate("(() => { const b = document.querySelector('#btn-terminer'); return [b.disabled, b.getAttribute('aria-busy')]; })()")
                i0 = q.evaluate(N_ET_V); q.wait_for_timeout(700); i1 = q.evaluate(N_ET_V)
                part = coup(q, 2)
                try: q.wait_for_function('window.tir.etat().tir.impacts.length >= 3', timeout=8000); compte = True
                except Exception: compte = False
                q.wait_for_timeout(500); q.wait_for_function("!document.querySelector('.sourd')"); q.tap('#btn-defaire'); q.wait_for_timeout(500); apres_annuler = q.evaluate(N_ET_V)[0]
                C.note('V3b', 'La feuille fermée, l\'écran de tir obéit et compte de nouveau : images analysées, « Tirer un coup » compté, « Annuler » retire un impact, « Terminer » redevenu libre',
                       not v['inerte'] and bouton == [False, None] and i1[2] > i0[2] and part and compte and apres_annuler == 2,
                       obtenu=f'inerte : {v["inerte"]} ; « Terminer » désactivé, occupé : {bouton} ; images analysées : {i0[2]} puis {i1[2]} en 0,7 s ; tir parti : {part}, compté : {compte} ; après « Annuler » : {apres_annuler} impacts')
                q.tap('#btn-quitter'); q.wait_for_selector('.feuille', timeout=5000); f = t.vue()['feuille']; t.toucher('.feuille [data-action="continuer"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(450)
                # Second refus, puis l'écriture est de nouveau permise.
                q.tap('#btn-terminer'); q.wait_for_selector('.feuille', timeout=10000); f2 = t.vue()['feuille']; t.toucher('.feuille [data-action="fermer"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(450)
                refus = q.evaluate('window.__tl.echecs'); t.lent(echecPut=None, idb={})
                q.tap('#btn-terminer'); q.wait_for_selector('#val-impacts', timeout=15000); q.wait_for_timeout(500); n = q.inner_text('#val-impacts'); vr = t.vue(); d = donnees(t)
                C.note('V3c', 'La croix ouvre « Quitter la série ? » ; un second « Terminer » refusé redit le message ; l\'écriture de nouveau permise, « Terminer » garde la série : 2 impacts, une fois, rien en attente',
                       f == 'Quitter la série ?' and f2 == 'La série n\'a pas pu être gardée' and n == '2' and [s['n'] for s in d['series']] == [2] and d['brouillon'] is None and not vr['inerte'],
                       obtenu=f'croix : « {f} » ; second refus : « {f2} » ({refus} écritures refusées en tout) ; résultat : {n} impacts ; séries {[s["n"] for s in d["series"]]} ; série interrompue : {d["brouillon"]} ; résultat inerte : {vr["inerte"]}')
                t.fermer()
            proteger(C, 'V3', 'enregistrement refusé', sc)

        # --- V4 : enregistrement refusé alors que l'écran a été quitté ---------------------------------------------------------
        if veut('V4'):
            def sc():
                t = neuve(nav); q = t.page; deux_tirs(t)
                t.lent(idb={'seances': 1500}, echecPut='series')
                q.tap('#btn-terminer'); q.wait_for_timeout(300); q.go_back()
                t.titre('Tir', 12000); q.wait_for_timeout(600); v = t.vue(); d = donnees(t); bloc = q.inner_text('#brouillon').replace('\n', ' / ')[:90] if q.query_selector('#brouillon') else ''
                C.note('V4a', 'Tir simulé, 2 impacts ; « Terminer », retour 0,3 s après, puis l\'écriture est refusée : l\'accueil, qui obéit, propose la série interrompue de 2 impacts ; aucune série écrite',
                       v['titre'] == 'Tir' and not v['inerte'] and not v['tirDom'] and v['feuille'] is None and len(d['series']) == 0 and d['brouillon'] == 2 and bool(bloc) and not anomalies(v),
                       obtenu=f'écran « {v["titre"]} » ({v["hash"]}), inerte : {v["inerte"]}, feuille : {v["feuille"]} ; accueil : « {bloc or "pas de série interrompue"} » ; séries {d["series"]} ; série interrompue : {d["brouillon"]} ; écarts : {anomalies(v) or "aucun"}')
                t.lent(echecPut=None, idb={})
                if bloc:
                    t.toucher('#btn-brouillon-voir'); q.wait_for_selector('#val-impacts', timeout=12000); q.wait_for_timeout(400); d2 = donnees(t)
                    C.note('V4b', 'L\'écriture de nouveau permise, « Garder et voir le résultat » garde la série', [s['n'] for s in d2['series']] == [2] and d2['brouillon'] is None, obtenu=f'séries {[s["n"] for s in d2["series"]]} ; série interrompue : {d2["brouillon"]} ; erreurs {t.erreurs[:1] or "aucune"}')
                t.fermer()
            proteger(C, 'V4', 'refus après avoir quitté l\'écran', sc)

        # --- V5 : caméra (film) ------------------------------------------------------------------------------------------------
        if veut('V5'):
            def tir_au_film(t):
                q = t.ouvrir(); t.choisir('c50'); t.lent(verrouFaux=True)
                t.toucher('#btn-direct')
                q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000)
                q.wait_for_function("window.tir.etat().tir.impacts.length >= 3", timeout=32000); q.wait_for_timeout(1200)
                return q
            def sc():
                t = Tel(nav, permissions=['camera']); q = tir_au_film(t)
                t.lent(ecritures=1800)
                i0 = q.evaluate(N_ET_V); q.tap('#btn-terminer'); q.wait_for_timeout(1200); i1 = q.evaluate(N_ET_V); v = t.vue()
                C.note('V5a', 'Film à la place de la caméra, 3 impacts ; « Terminer » (fin d\'écriture annoncée 1,8 s en retard) : pendant l\'enregistrement, plus aucune image n\'est analysée et le compte ne bouge pas',
                       i1 is not None and i1[2] - i0[2] <= 2 and i1[0] == i0[0], obtenu=f'{i0[2]} images analysées au toucher, {i1 and i1[2]} après 1,2 s ; impacts {i0[0]} puis {i1 and i1[0]} ; caméra : {v["flux"]} ; verrou d\'écran rendu : {v["verrous"]}')
                q.wait_for_selector('#val-impacts', timeout=20000); q.wait_for_timeout(700); vr = t.vue(); n = q.inner_text('#val-impacts'); t.vite(); d = donnees(t)
                C.note('V5b', 'Ensuite : résultat de 3 impacts, caméra refermée, verrou d\'écran rendu, écran du résultat non inerte, rien en attente',
                       n == str(i0[0]) and all('live' not in f for f in vr['flux']) and len(vr['flux']) >= 1 and all(vr['verrous']) and len(vr['verrous']) >= 1 and not vr['inerte'] and d['brouillon'] is None and len(d['series']) == 1 and not anomalies(vr),
                       obtenu=f'résultat : {n} impacts ; caméra : {vr["flux"]} ; verrous rendus : {vr["verrous"]} ; inerte : {vr["inerte"]} ; séries {[s["n"] for s in d["series"]]} ; série interrompue : {d["brouillon"]} ; écarts : {anomalies(vr) or "aucun"} ; erreurs {t.erreurs[:1] or "aucune"}')
                t.fermer()
                # Retour du téléphone pendant l'enregistrement.
                t = Tel(nav, permissions=['camera']); q = tir_au_film(t)
                t.lent(idb={'impacts': 2000})
                q.tap('#btn-terminer'); q.wait_for_timeout(300); q.go_back(); q.wait_for_timeout(700); vp = t.vue()
                t.titre('Tir', 12000); q.wait_for_timeout(700); v = t.vue(); t.vite(); d = donnees(t); bloc = q.query_selector('#brouillon') is not None
                C.note('V5c', 'Même film ; « Terminer » (bloc retenu 2 s), retour du téléphone 0,3 s après : l\'accueil arrive, caméra refermée, verrou rendu, pas de « Série interrompue », série gardée une fois',
                       v['titre'] == 'Tir' and not v['tirDom'] and not v['inerte'] and all('live' not in f for f in v['flux']) and all(v['verrous']) and not bloc and len(d['series']) == 1 and d['brouillon'] is None and not anomalies(v),
                       obtenu=f'pendant le bloc : adresse {vp["hash"]}, écran de tir affiché : {vp["tirDom"]}, caméra {vp["flux"]} ; ensuite : « {v["titre"]} », caméra {v["flux"]}, verrous rendus {v["verrous"]}, inerte {v["inerte"]}, bloc « Série interrompue » : {bloc} ; séries {[s["n"] for s in d["series"]]} ; écarts : {anomalies(v) or "aucun"}')
                t.fermer()
                # Refus à la caméra : le comptage reprend, puis « Terminer » marche.
                t = Tel(nav, permissions=['camera']); q = tir_au_film(t)
                t.lent(echecPut='series')
                q.tap('#btn-terminer'); q.wait_for_selector('.feuille', timeout=10000); t.toucher('.feuille [data-action="fermer"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(300)
                i0 = q.evaluate(N_ET_V); q.wait_for_timeout(900); i1 = q.evaluate(N_ET_V); v = t.vue()
                t.lent(echecPut=None); q.tap('#btn-terminer'); q.wait_for_selector('#val-impacts', timeout=15000); q.wait_for_timeout(700); vr = t.vue(); d = donnees(t)
                C.note('V5d', 'Même film ; écriture refusée : la feuille fermée, la caméra est toujours ouverte et les images sont de nouveau analysées ; « Terminer » au second essai garde la série, caméra refermée',
                       i1[2] > i0[2] and any('live' in f for f in v['flux']) and not v['inerte'] and len(d['series']) == 1 and d['brouillon'] is None and all('live' not in f for f in vr['flux']) and all(vr['verrous']),
                       obtenu=f'après le refus : images {i0[2]} puis {i1[2]} en 0,9 s, caméra {v["flux"]}, inerte {v["inerte"]} ; après le second « Terminer » : séries {[s["n"] for s in d["series"]]}, série interrompue {d["brouillon"]}, caméra {vr["flux"]}, verrous rendus {vr["verrous"]}')
                t.fermer()
            proteger(C, 'V5', 'caméra', sc)
        # --- V6 : au clavier, après un refus : où est le curseur ? -------------------------------------------------------------
        if veut('V6'):
            def sc():
                t = neuve(nav); q = t.page; deux_tirs(t)
                t.lent(echecPut='series')
                q.focus('#btn-terminer'); q.keyboard.press('Enter'); q.wait_for_selector('.feuille', timeout=10000); q.wait_for_timeout(450)
                dans = q.evaluate("(() => { const a = document.activeElement; return a ? (a.id || a.getAttribute('data-action') || a.tagName) : null; })()")
                q.keyboard.press('Escape'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(300)
                apres = q.evaluate("(() => { const a = document.activeElement; return a ? (a.id || a.tagName) : null; })()")
                t.lent(echecPut=None); q.keyboard.press('Enter')
                try: q.wait_for_selector('#val-impacts', timeout=6000); garde = True
                except Exception: garde = False
                C.note('V6', 'Au clavier : « Terminer » par Entrée, écriture refusée, feuille fermée par Échap : le curseur revient sur « Terminer », et Entrée garde la série une fois l\'écriture permise',
                       apres == 'btn-terminer' and garde, obtenu=f'curseur dans la feuille : {dans} ; après Échap : {apres} ; Entrée garde la série : {garde}',
                       attendu='curseur sur « Terminer »', etapes='page neuve, C50 ; tir simulé, 2 tirs comptés ; écriture des séries refusée ; curseur sur « Terminer », Entrée ; Échap ; écriture permise ; Entrée')
                t.fermer()
            proteger(C, 'V6', 'clavier après un refus', sc)
        nav.close()
    C.ecrire()


if __name__ == '__main__':
    main()
