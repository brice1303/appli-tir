#!/usr/bin/env python3
# Second contrôle : copie du script du premier passage ; la bibliothèque P2-nav.py donne aux sorties un nom en « P2- ».
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P2-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
"""A8 : étalonnage à la main quand la cible n'est pas trouvée (caméra factice du navigateur : une mire, pas de cible),
et sonde du verrou d'écran dans ce navigateur. Rien ici n'est une vraie caméra."""
import json
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, proteger

C = Carnet('A8-placement-main')
with sync_playwright() as jeu:
    nav = jeu.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    def sc():
        t = Tel(nav, permissions=['camera']); q = t.ouvrir(); t.choisir('c50')
        sonde = q.evaluate("(async () => { if (!('wakeLock' in navigator)) return 'absent'; try { const v = await navigator.wakeLock.request('screen'); const r = v.released; await v.release(); return 'accordé (rendu : ' + v.released + ')'; } catch (e) { return 'refusé : ' + e.name; } })()")
        C.note('K20', 'Sonde : ce navigateur accorde-t-il « garder l\'écran allumé » ? (sinon, la restitution du verrou n\'est pas prouvée par K06)', True, obtenu=sonde)
        t.toucher('#btn-direct'); q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.images > 3", timeout=12000)
        tot = q.is_hidden('#btn-main'); desactive = q.is_disabled('#btn-terminer')
        q.wait_for_selector('#btn-main:not([hidden])', timeout=10000)
        consigne = q.inner_text('#consigne')
        t.toucher('#btn-main'); c1 = q.inner_text('#consigne')
        b = q.eval_on_selector('#cadre', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width]; }')
        q.touchscreen.tap(b[0] + b[2] * 0.5, b[1] + b[2] * 0.5); q.wait_for_timeout(200); c2 = q.inner_text('#consigne')
        q.touchscreen.tap(b[0] + b[2] * 0.5, b[1] + b[2] * 0.505); q.wait_for_timeout(200); c3 = q.inner_text('#consigne')
        q.wait_for_timeout(450); q.touchscreen.tap(b[0] + b[2] * 0.5, b[1] + b[2] * 0.75)
        q.wait_for_function("window.tir.etat().tir.etat === 'compte'", timeout=8000)
        g = t.etat()['tir']['geometrie']
        ok = tot and desactive and 'centre' in c1 and 'bord' in c2 and 'pas son centre' in c3 and abs(g['rayon'] - 120) < 3 and abs(g['mmParPixel'] - 100 / g['rayon']) < 1e-6
        C.note('K21', 'Cible introuvable : « Placer à la main » proposé après 6 s, pas avant ; centre puis bord ; bord collé au centre refusé ; échelle = 100 mm sur le rayon posé (C50)', ok,
               obtenu=f'bouton absent au début : {tot} ; « Terminer » inactif : {desactive} ; consigne avant : « {consigne} » ; puis « {c1} », « {c2} », « {c3} » ; rayon posé {g["rayon"]:.1f} px, {g["mmParPixel"]:.4f} mm par px', preuve=t.capture('K21'))
        q.go_back(); q.wait_for_timeout(800); v = t.vue()
        C.note('K22', 'Retour : accueil, caméra refermée, console sans erreur', v['titre'] == 'Tir' and not any('live' in f for f in v['flux']) and not t.erreurs, obtenu=f'écran « {v["titre"]} », flux {v["flux"]}, erreurs {t.erreurs[:2] or "aucune"}')
        t.fermer()
    proteger(C, 'K21', 'placement à la main', sc)
    nav.close()
C.ecrire()
