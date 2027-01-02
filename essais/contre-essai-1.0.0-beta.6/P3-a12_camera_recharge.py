#!/usr/bin/env python3
"""P3-a12 : troisième contrôle. Vraie série (film de synthèse à la place de la caméra), arme liée à un lot de 200.
Page rechargée entre les écritures de l'enregistrement : (1) la série est écrite, pas encore ses cartouches ;
(2) la série et ses cartouches sont écrites, la série interrompue n'est pas encore effacée. Puis « Garder et voir le résultat ».
Rien ici n'est une vraie caméra. CE_POINT=1 ou 2."""
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P3-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
import json, time
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, proteger, PHOTOS
from a1_ecran_en_retard import creer_lot, creer_arme

POINT = _os.environ.get('CE_POINT', '1')
C = Carnet('A12-camera-recharge-' + POINT)
LIRE = """() => new Promise((ok) => { const o = indexedDB.open('tir'); o.onsuccess = () => { const tr = o.result.transaction(['series', 'reglages', 'munitions']);
  const s = tr.objectStore('series').getAll(), g = tr.objectStore('reglages').get('brouillon'), mu = tr.objectStore('munitions').getAll();
  tr.addEventListener('complete', () => ok({ series: s.result.map((x) => ({ n: x.nb_impacts, sorties: x.munition ? x.munition.sorties : null, reste: x.munition ? x.munition.reste : null })), brouillon: g.result ? g.result.valeur.impacts.length : null, stock: mu.result.map((x) => x.stock) })); }; })"""

with sync_playwright() as jeu:
    nav = jeu.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', f'--use-file-for-fake-video-capture={PHOTOS / "film.y4m"}'])
    def sc():
        t = Tel(nav, permissions=['camera']); q = t.ouvrir(); t.choisir('c50')
        creer_lot(t, 'Lot K', '200'); creer_arme(t, 'Arme K', 'Lot K')
        t.toucher('nav a[href="#/tir"]'); t.titre('Tir'); t.toucher('#btn-direct')
        q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000)
        q.wait_for_function("window.tir.etat().tir.impacts.length >= 3", timeout=32000); q.wait_for_timeout(1200)
        n = len(t.etat()['tir']['impacts'])
        t.lent(ecritures=3000)
        t.toucher('#btn-terminer')
        # Avec ce retard, la base reçoit chaque écriture tout de suite ; c'est la suite de l'appli qui attend 3 s après chacune.
        fin = time.time() + 20; d0 = None
        while time.time() < fin:
            d0 = q.evaluate(LIRE)
            if POINT == '1' and d0['series']: break
            if POINT == '2' and d0['series'] and d0['series'][0]['sorties'] is not None: break
            q.wait_for_timeout(100)
        q.wait_for_timeout(300); d0 = q.evaluate(LIRE)
        q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_timeout(800); q.wait_for_function("!document.querySelector('.sourd')")
        d1 = q.evaluate(LIRE); propose = q.query_selector('#btn-brouillon-voir') is not None
        quand = 'la série est écrite, pas encore ses cartouches' if POINT == '1' else 'la série et ses cartouches sont écrites, la série interrompue pas encore effacée'
        C.note(f'G2-{POINT}a', f'Vraie série de {n} impacts, lot de 200 ; écritures lentes (3 s) ; « Terminer » ; page rechargée quand {quand} : l\'accueil propose la série interrompue',
               propose and d1['brouillon'] == n, obtenu=f'juste avant de recharger : {d0} ; après : {d1} ; « Série interrompue » proposée : {propose}',
               etapes=f'film à la place de la caméra, C50, lot de 200 et arme liée ; tir en direct, {n} impacts ; écritures retardées de 3 s ; « Terminer » ; recharger la page quand {quand}')
        if propose:
            t.toucher('#btn-brouillon-voir')
            try: q.wait_for_selector('#val-impacts', timeout=12000)
            except Exception: pass
            q.wait_for_timeout(800); d2 = q.evaluate(LIRE); texte = q.inner_text('#stock-serie') if q.query_selector('#stock-serie') else ''
            C.note(f'G2-{POINT}b', f'« Garder et voir le résultat » : une série, {n} cartouches sorties une fois, la série interrompue effacée', len(d2['series']) == 1 and d2['stock'] == [200 - n] and d2['series'][0]['sorties'] == n and d2['brouillon'] is None,
                   obtenu=f'{d2} ; écran « {t.vue()["titre"]} » : « {texte} »', attendu=f'une série, {n} sorties, stock {200 - n}')
            recharge = q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_timeout(600)
            t.aller('#/tir'); t.titre('Tir'); q.wait_for_timeout(500)
            C.note(f'G2-{POINT}c', 'Page rechargée encore, accueil : plus de série interrompue', q.query_selector('#brouillon') is None, obtenu=f'bloc « Série interrompue » : {q.query_selector("#brouillon") is not None}')
        C.note(f'G2-{POINT}d', 'Console sans erreur', not t.erreurs, obtenu='; '.join(t.erreurs[:2]) or 'aucune')
        t.fermer()
    proteger(C, f'G2-{POINT}', 'vraie série, page rechargée entre deux écritures', sc)
    nav.close()
C.ecrire()
