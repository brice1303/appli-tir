#!/usr/bin/env python3
"""P2-a10 : second contrôle. Vraie série (film de synthèse à la place de la caméra), arme liée à un lot de munitions.
« Terminer » avec un enregistrement lent, puis retour : l'accueil propose-t-il encore la série comme « interrompue » ?
Si oui, la garder de nouveau sort-elle les cartouches une seconde fois ? Rien ici n'est une vraie caméra."""
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P3-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
import json, time
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, proteger, PHOTOS
from a1_ecran_en_retard import creer_lot, creer_arme

C = Carnet('A10-camera-stock' + _os.environ.get('CE_VARIANTE', ''))
LIRE = """() => new Promise((ok) => { const o = indexedDB.open('tir'); o.onsuccess = () => { const tr = o.result.transaction(['series', 'reglages', 'munitions']);
  const s = tr.objectStore('series').getAll(), g = tr.objectStore('reglages').get('brouillon'), mu = tr.objectStore('munitions').getAll();
  tr.addEventListener('complete', () => ok({ series: s.result.map((x) => ({ id: x.id, n: x.nb_impacts, simule: x.simule, sorties: x.munition ? x.munition.sorties : null, reste: x.munition ? x.munition.reste : null })), brouillon: g.result ? { id: g.result.valeur.id, n: g.result.valeur.impacts.length } : null, stock: mu.result.map((x) => x.stock) })); }; })"""
VARIANTE = _os.environ.get('CE_VARIANTE', '')   # '' : retour du navigateur ; '-onglet' : série interrompue gardée, puis onglet Tir touché de nouveau

with sync_playwright() as jeu:
    nav = jeu.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', f'--use-file-for-fake-video-capture={PHOTOS / "film.y4m"}'])
    def sc():
        t = Tel(nav, permissions=['camera']); q = t.ouvrir(); t.choisir('c50')
        creer_lot(t, 'Lot K', '200'); creer_arme(t, 'Arme K', 'Lot K')
        t.toucher('nav a[href="#/tir"]'); t.titre('Tir'); t.toucher('#btn-direct')
        q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000)
        q.wait_for_function("window.tir.etat().tir.impacts.length >= 3", timeout=32000); q.wait_for_timeout(1200)
        n = len(t.etat()['tir']['impacts'])
        if VARIANTE.startswith('-onglet'):
            q.wait_for_timeout(500); q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_selector('#btn-brouillon-voir'); q.wait_for_function("!document.querySelector('.sourd')")
            t.lent(ecritures=2500)
            t.toucher('#btn-brouillon-voir'); q.wait_for_timeout(400); t.brut('nav a[href="#/tir"]')
            geste = 'page rechargée en pleine série ; « Garder et voir le résultat » ; 0,4 s : onglet Tir touché de nouveau'
        else:
            t.lent(ecritures=2500)
            t.toucher('#btn-terminer'); q.wait_for_timeout(300); q.go_back()
            geste = '« Terminer » ; 0,3 s : retour du navigateur'
        t.titre('Tir', 8000); q.wait_for_timeout(600)
        bloc = q.inner_text('#brouillon').replace('\n', ' / ')[:90] if q.query_selector('#brouillon') else ''
        d0 = q.evaluate(LIRE)
        # Attendre la fin du premier enregistrement (série gardée avec ses munitions, série interrompue effacée en base).
        fin = time.time() + 30
        while time.time() < fin:
            d = q.evaluate(LIRE)
            if d['series'] and d['series'][0]['sorties'] is not None and d['brouillon'] is None: break
            q.wait_for_timeout(500)
        # La base est à jour, mais l'appli n'en est prévenue qu'après le retard posé sur la dernière écriture : on l'attend aussi,
        # sinon le second « Garder » retombe sur l'enregistrement encore en cours et ne prouve rien.
        q.wait_for_timeout(3500 if 'tard' in VARIANTE else 600)
        d1 = q.evaluate(LIRE); encore = q.query_selector('#btn-brouillon-voir') is not None
        C.note('G1a', f'Vraie série de {n} impacts, lot de 200 ; écritures lentes (2,5 s) ; {geste} : la série est gardée une fois, {n} cartouches sorties',
               len(d1['series']) == 1 and d1['stock'] == [200 - n], obtenu=f'pendant l\'enregistrement : accueil « {bloc or "sans série interrompue"} », base {d0} ; après : {d1}', attendu=f'une série, stock {200 - n}')
        C.note('G1b', 'Une fois l\'enregistrement fini, l\'accueil ne propose plus cette série comme « interrompue »', not encore,
               obtenu=f'bloc « série interrompue » encore à l\'écran : {encore} ; en base : série interrompue {d1["brouillon"]}', attendu='plus de bloc « Série interrompue » pour une série déjà gardée', preuve=t.capture('G1b') if encore else None,
               etapes=f'film à la place de la caméra, C50, lot de 200 et arme liée ; tir en direct, {n} impacts ; écritures retardées de 2,5 s ; {geste} ; attendre la fin de l\'enregistrement')
        if encore:
            t.vite(); q.wait_for_function("!document.querySelector('.sourd')"); t.toucher('#btn-brouillon-voir')
            try: q.wait_for_selector('#val-impacts', timeout=10000)
            except Exception: pass
            q.wait_for_timeout(800); d2 = q.evaluate(LIRE)
            C.note('G1c', f'Suite : « Garder et voir le résultat » touché sur ce bloc resté à l\'écran : les cartouches ne sortent pas une seconde fois', d2['stock'] == [200 - n] and len(d2['series']) == 1,
                   obtenu=f'séries {d2["series"]} ; stock {d2["stock"]} (départ 200, {n} coups) ; écran « {t.vue()["titre"]} »', attendu=f'stock {200 - n}', preuve=t.capture('G1c') if d2['stock'] != [200 - n] else None)
        C.note('G1d', 'Console sans erreur', not t.erreurs, obtenu='; '.join(t.erreurs[:2]) or 'aucune')
        t.fermer()
    proteger(C, 'G1', 'vraie série gardée en retard', sc)
    nav.close()
C.ecrire()
