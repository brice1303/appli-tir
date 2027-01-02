#!/usr/bin/env python3
"""P4-a15 : quatrième contrôle. Une série s'écrit-elle d'un seul bloc ? Page rechargée à l'intérieur du bloc (photo, vraie série
au film), série déjà gardée gardée de nouveau depuis une autre fenêtre, et ce que montre l'écran pendant que le bloc dure.
Le bloc est ralenti de l'intérieur : une de ses lectures attend 3 s, le bloc restant ouvert. Rien ici n'est un vrai téléphone.
Usage : python3 P4-a15_un_seul_bloc.py [parties] [suffixe] ; parties Q3 et Q4 : film de synthèse à la place de la caméra."""
import importlib.util as _iu, os as _os, sys as _sys
_ICI = _os.path.dirname(_os.path.abspath(__file__))
_s = _iu.spec_from_file_location('nav', _os.path.join(_ICI, 'P4-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
import sys, json, time
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, proteger, PHOTOS
from a1_ecran_en_retard import creer_lot, creer_arme
_argv = sys.argv; sys.argv = [_argv[0]]
_s2 = _iu.spec_from_file_location('a11', _os.path.join(_ICI, 'P4-a11_troisieme.py')); a11 = _iu.module_from_spec(_s2); _s2.loader.exec_module(a11)
sys.argv = _argv
neuve, donnees, coup, recharger, annonce, photo_valider, LIRE = a11.neuve, a11.donnees, a11.coup, a11.recharger, a11.annonce, a11.photo_valider, a11.LIRE

C = Carnet('A15-un-seul-bloc' + (('-' + sys.argv[2]) if len(sys.argv) > 2 else ''))
SEUL = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
veut = lambda r: SEUL is None or r in SEUL
OU = {'seances': 'avant toute écriture (lecture de la séance du jour)', 'impacts': 'après que la série et le stock ont été demandés à la base, avant la fin du bloc (lecture des anciens impacts)'}


def main():
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', f'--use-file-for-fake-video-capture={PHOTOS / "film.y4m"}'])

        # --- Q1 : photo, page rechargée à l'intérieur du bloc ---------------------------------------------------------------
        if veut('Q1'):
            for point in ('seances', 'impacts'):
                def sc(point=point):
                    t = neuve(nav); q = t.page
                    creer_lot(t, 'Lot P', '200'); creer_arme(t, 'Arme P', 'Lot P')
                    photo_valider(t, 5)
                    t.lent(idb={point: 3000})
                    t.toucher('#btn-photo-valider'); q.wait_for_timeout(900); v0 = t.vue()
                    recharger(t); d = donnees(t); v = t.vue()
                    C.note(f'Q1-{point}a', f'Photo, 5 coups annoncés, lot de 200 : page rechargée 0,9 s après « Valider », le bloc d\'écriture étant retenu {OU[point]} : rien n\'est écrit',
                           len(d['series']) == 0 and d['lots']['Lot P'] == 200, obtenu=f'séries {d["series"]} ; stock {d["lots"]} ; à l\'écran pendant le bloc : « {v0["titre"]} » ({v0["hash"]}) ; après rechargement : « {v["titre"]} » ({v["hash"]})',
                           attendu='aucune série, stock 200', etapes=f'un lot de 200, une arme liée ; photo analysée, 5 coups annoncés ; lecture du magasin « {point} » retardée de 3 s (le bloc reste ouvert) ; « Valider » ; 0,9 s : recharger la page')
                    photo_valider(t, 5); t.toucher('#btn-photo-valider'); q.wait_for_selector('#val-impacts', timeout=20000); q.wait_for_timeout(300); d2 = donnees(t)
                    texte = q.inner_text('#stock-serie') if q.query_selector('#stock-serie') else ''
                    C.note(f'Q1-{point}b', 'Suite : la photo validée de nouveau : une série, ses 5 coups annoncés, 5 cartouches sorties', len(d2['series']) == 1 and d2['series'][0]['coups'] == 5 and d2['series'][0]['sorties'] == 5 and d2['lots']['Lot P'] == 195,
                           obtenu=f'séries {d2["series"]} ; stock {d2["lots"]} ; écran : « {texte} » ; erreurs {t.erreurs[t.marque:][:1] or "aucune"}')
                    t.fermer()
                proteger(C, f'Q1-{point}', 'photo, rechargement dans le bloc', sc)

        # --- Q3 : vraie série (film), page rechargée à l'intérieur du bloc ---------------------------------------------------
        if veut('Q3'):
            def sc():
                t = Tel(nav, permissions=['camera']); q = t.ouvrir(); t.choisir('c50')
                creer_lot(t, 'Lot K', '200'); creer_arme(t, 'Arme K', 'Lot K')
                t.toucher('nav a[href="#/tir"]'); t.titre('Tir'); t.toucher('#btn-direct')
                q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000)
                q.wait_for_function("window.tir.etat().tir.impacts.length >= 3", timeout=32000); q.wait_for_timeout(1200)
                n = len(t.etat()['tir']['impacts'])
                t.lent(idb={'impacts': 3000})
                t.toucher('#btn-terminer'); q.wait_for_timeout(900)
                recharger(t); d = donnees(t); propose = q.query_selector('#btn-brouillon-voir') is not None
                C.note('Q3a', f'Vraie série de {n} impacts (film), lot de 200 : page rechargée 0,9 s après « Terminer », le bloc étant retenu {OU["impacts"]} : rien n\'est écrit, la série interrompue reste proposée',
                       len(d['series']) == 0 and d['lots']['Lot K'] == 200 and d['brouillon'] == n and propose, obtenu=f'séries {d["series"]} ; stock {d["lots"]} ; série interrompue en base : {d["brouillon"]} impacts ; proposée sur l\'accueil : {propose}',
                       attendu=f'aucune série, stock 200, série interrompue de {n} impacts proposée', etapes=f'film à la place de la caméra, C50, lot de 200 et arme liée ; tir en direct, {n} impacts ; lecture du magasin « impacts » retardée de 3 s ; « Terminer » ; 0,9 s : recharger la page')
                if propose:
                    t.toucher('#btn-brouillon-voir'); q.wait_for_selector('#val-impacts', timeout=12000); q.wait_for_timeout(500); d2 = donnees(t)
                    C.note('Q3b', f'« Garder et voir le résultat » : une série, {n} cartouches sorties une fois, plus de série interrompue', len(d2['series']) == 1 and d2['series'][0]['sorties'] == n and d2['lots']['Lot K'] == 200 - n and d2['brouillon'] is None,
                           obtenu=f'séries {d2["series"]} ; stock {d2["lots"]} ; série interrompue : {d2["brouillon"]}')
                C.note('Q3c', 'Console sans erreur', not t.erreurs, obtenu='; '.join(t.erreurs[:2]) or 'aucune')
                t.fermer()
            proteger(C, 'Q3', 'vraie série, rechargement dans le bloc', sc)

        # --- Q4 : une série déjà gardée, gardée de nouveau depuis une autre fenêtre ---------------------------------------------
        if veut('Q4'):
            def sc():
                t = Tel(nav, permissions=['camera']); q = t.ouvrir(); t.choisir('c50')
                creer_lot(t, 'Lot K', '200'); creer_arme(t, 'Arme K', 'Lot K')
                t.toucher('nav a[href="#/tir"]'); t.titre('Tir'); t.toucher('#btn-direct')
                q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000)
                q.wait_for_function("window.tir.etat().tir.impacts.length >= 3", timeout=32000); q.wait_for_timeout(1200)
                n = len(t.etat()['tir']['impacts'])
                recharger(t); q.wait_for_selector('#btn-brouillon-voir')
                p2 = t.ctx.new_page(); p2.goto(t.base + t.params + '#/tir'); p2.wait_for_function('window.tir && window.tir.etat().route'); p2.wait_for_selector('#btn-brouillon-voir'); p2.wait_for_function("!document.querySelector('.sourd')")
                p2.tap('#btn-brouillon-voir'); p2.wait_for_selector('#val-impacts', timeout=12000); p2.wait_for_timeout(400)
                d1 = donnees(t)
                q.bring_to_front(); q.wait_for_timeout(300); encore = q.query_selector('#btn-brouillon-voir') is not None
                if encore:
                    t.toucher('#btn-brouillon-voir')
                    try: q.wait_for_selector('#val-impacts', timeout=12000)
                    except Exception: pass
                    q.wait_for_timeout(500)
                d2 = donnees(t); texte = q.inner_text('#stock-serie') if q.query_selector('#stock-serie') else ''
                C.note('Q4', f'Série interrompue de {n} impacts affichée dans deux fenêtres, gardée dans la seconde, puis gardée de nouveau dans la première (bloc resté à l\'écran) : une série, {n} cartouches sorties une seule fois',
                       encore and len(d2['series']) == 1 and d2['lots']['Lot K'] == 200 - n and d2['series'][0]['sorties'] == n,
                       obtenu=f'après la seconde fenêtre : {d1["series"]}, stock {d1["lots"]} ; bloc encore affiché dans la première : {encore} ; après elle : {d2["series"]}, stock {d2["lots"]} ; écran « {t.vue()["titre"]} » : « {texte} » ; erreurs {t.erreurs[:1] or "aucune"}',
                       attendu=f'une série, stock {200 - n}', etapes='film, C50, lot de 200 et arme liée ; tir en direct, 3 impacts ; recharger la page ; ouvrir la même adresse dans une seconde fenêtre ; « Garder et voir le résultat » dans la seconde, puis dans la première')
                t.fermer()
            proteger(C, 'Q4', 'série gardée deux fois', sc)

        # --- Q5 : ce que montre l'écran pendant que le bloc dure ---------------------------------------------------------------
        if veut('Q5'):
            def sc():
                t = neuve(nav); q = t.page
                t.essai_pret(); coup(q, 0); q.wait_for_function('window.tir.etat().tir.impacts.length >= 1', timeout=8000)
                t.lent(idb={'impacts': 3000})
                t0 = time.time(); t.toucher('#btn-terminer'); q.wait_for_timeout(300); q.go_back()
                releve, capture = [], None
                while time.time() - t0 < 6.5:
                    v = t.vue(); bloc = q.query_selector('#brouillon') is not None; essai = q.query_selector('#btn-essai') is not None
                    releve.append((round(time.time() - t0, 1), v['hash'], v['titre'], v['tirDom'], v['inerte'], bloc, essai))
                    if capture is None and time.time() - t0 > 1.2: capture = t.capture('Q5-pendant-le-bloc')
                    q.wait_for_timeout(200)
                pendant = [r for r in releve if not r[6]]; arrive = next((r[0] for r in releve if r[6]), None)
                jamais = not any(r[5] for r in releve)
                C.note('Q5a', 'Tir simulé, « Terminer » puis retour 0,3 s après, le bloc d\'écriture étant retenu 3 s : à aucun moment l\'accueil ne présente la série comme « interrompue »', jamais and arrive is not None,
                       obtenu=f'accueil dessiné {arrive} s après « Terminer » ; avant : ' + ' | '.join(f'{r[0]} s : adresse {r[1]}, titre « {r[2]} », écran de tir encore affiché : {r[3]}, inerte : {r[4]}' for r in pendant[::4][:5]),
                       attendu='pas de bloc « Série interrompue », l\'accueil arrive quand le bloc finit', preuve=capture,
                       etapes='page neuve, C50 ; tir simulé, 1 tir compté ; lecture du magasin « impacts » retardée de 3 s (le bloc reste ouvert) ; « Terminer » ; 0,3 s : retour ; relever l\'écran toutes les 0,2 s')
                q.wait_for_function("!document.querySelector('.sourd')"); t.vite(); q.tap('#btn-essai')
                try: q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000); ok = True
                except Exception: ok = False
                d = None
                try:
                    q.go_back(); t.titre('Tir'); d = donnees(t)
                except Exception: pass
                C.note('Q5b', 'Dès que l\'accueil est là, « Essayer sans caméra » lance un tir ; la série précédente est gardée une fois', ok and d is not None and len(d['series']) == 1 and d['brouillon'] is None, obtenu=f'tir démarré : {ok} ; base : {d and d["series"]} ; série interrompue : {d and d["brouillon"]}')
                t.fermer()
                # Variante : un autre onglet touché pendant le bloc.
                t = neuve(nav); q = t.page
                t.essai_pret(); coup(q, 0); q.wait_for_function('window.tir.etat().tir.impacts.length >= 1', timeout=8000)
                t.lent(idb={'impacts': 3000})
                t0 = time.time(); t.toucher('#btn-terminer'); q.wait_for_timeout(300); q.go_back(); q.wait_for_timeout(300)
                t.brut('nav a[href="#/materiel"]') if q.query_selector('nav a[href="#/materiel"]') else t.aller('#/materiel')
                releve = []
                while time.time() - t0 < 6.5:
                    v = t.vue(); releve.append((round(time.time() - t0, 1), v['hash'], v['titre'], v['tirDom'])); q.wait_for_timeout(200)
                arrive = next((r[0] for r in releve if r[2] == 'Matériel'), None); fin = t.vue(); d = donnees(t)
                C.note('Q5c', 'Variante : pendant le bloc, on demande Matériel : Matériel s\'affiche quand le bloc finit, seul à l\'écran, et la série est gardée une fois', fin['titre'] == 'Matériel' and fin['hash'] == '#/materiel' and not fin['tirDom'] and len(d['series']) == 1,
                       obtenu=f'Matériel dessiné {arrive} s après « Terminer » ; avant : ' + ' | '.join(f'{r[0]} s : {r[1]}, « {r[2]} », écran de tir : {r[3]}' for r in [x for x in releve if x[2] != 'Matériel'][::4][:4]) + f' ; à la fin : « {fin["titre"]} » ({fin["hash"]}) ; séries {d["series"]} ; erreurs {t.erreurs[:1] or "aucune"}')
                t.fermer()
            proteger(C, 'Q5', 'écran pendant le bloc', sc)
        nav.close()
    C.ecrire()


if __name__ == '__main__':
    main()
