#!/usr/bin/env python3
# Second contrôle : copie du script du premier passage ; la bibliothèque P2-nav.py donne aux sorties un nom en « P2- ».
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P2-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
"""A7 : un tir posé sur un trait, rejoué dans le navigateur, en tir simulé, avec la bêta 6 puis avec la bêta 5 en ligne
(copie de l'aperçu de la bêta 5 servie sur un autre port). La position des tirs simulés ne dépend que de ?graine=N.
Graines trouvées par E3-recherche-graines.mjs. Résultat de SIMULATION. Usage : python3 a7_graine_navigateur.py <cible> <graine> <nb tirs> [essais=8]"""
import sys, json, math
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet

cible, graine, n_tirs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
essais = int(sys.argv[4]) if len(sys.argv) > 4 else 8
D0 = int(sys.argv[5]) if len(sys.argv) > 5 else 300   # attente entre « Tire quand tu veux » et le premier toucher, en ms (plus 41 ms par essai)
import os
CPU = int(os.environ.get('CE_CPU', '1'))
C = Carnet(f'A7-graine-{cible}-{graine}-{D0}ms' + (f'-cpu{CPU}' if CPU > 1 else ''))
VERSIONS = [('bêta 6', 'http://localhost:8090/app/'), ('bêta 5', 'http://localhost:8095/app/')]
CAL = {'pistolet-vitesse-25m': 5.6, 'carabine-300m': 7.8, 'c50': 5.6}

with sync_playwright() as jeu:
    nav = jeu.chromium.launch()
    bilan = {}
    for nom, base in VERSIONS:
        res = []
        for k in range(essais):
            t = Tel(nav, base=base, params=f'?graine={graine}', retards=False); q = t.ouvrir()
            if CPU > 1: t.ctx.new_cdp_session(q).send('Emulation.setCPUThrottlingRate', {'rate': CPU})   # processeur ralenti, comme un téléphone plus lent
            version = q.evaluate('window.tir.version')
            t.choisir(cible); t.essai_pret()
            q.wait_for_timeout(D0 + 41 * k)   # l'instant du coup par rapport aux images analysées change d'un essai à l'autre
            for i in range(n_tirs):
                q.wait_for_function("(() => { const b = document.querySelector('#btn-coup'); return b && !b.disabled && b.getAttribute('aria-disabled') !== 'true'; })()")
                q.wait_for_function("!document.querySelector('.sourd')"); q.tap('#btn-coup'); q.wait_for_function(f'window.tir.etat().tir.verite.length === {i + 1}', timeout=5000)
                q.wait_for_timeout(1300 + 53 * k)
            q.wait_for_timeout(3000)
            e = t.etat()['tir']; mm = e['geometrie']['mmParPixel']; tol = max(3 * mm, 0.4 * CAL.get(cible, 5.6))
            libres = [(m['xMm'], m['yMm']) for m in e['impacts']]; manques = []
            for j, v in enumerate(e['verite']):
                b, d = -1, tol
                for r, (x, y) in enumerate(libres):
                    dd = math.hypot(x - v['xMm'], y - v['yMm'])
                    if dd <= d: b, d = r, dd
                if b >= 0: libres.pop(b)
                else: manques.append(j + 1)
            res.append({'essai': k + 1, 'version': version, 'tirs': len(e['verite']), 'comptes': len(e['impacts']), 'manques': manques, 'trop': len(libres)})
            if manques and nom == 'bêta 6' and not any(r.get('capture') for r in res): res[-1]['capture'] = t.capture(f'A7-{cible}-{graine}-{D0}ms-cpu{CPU}-b6-essai{k + 1}')
            t.fermer()
        bilan[nom] = res
        nb = sum(1 for r in res if r['manques']); trop = sum(r['trop'] for r in res)
        print(nom, version, [(r['comptes'], r['manques'], r['trop']) for r in res], flush=True)
    b6 = sum(1 for r in bilan['bêta 6'] if r['manques']); b5 = sum(1 for r in bilan['bêta 5'] if r['manques'])
    C.note(f'T{graine}', f'{cible}, ?graine={graine}, {n_tirs} tir(s) simulé(s), {essais} essais par version' + (f', processeur du navigateur ralenti {CPU} fois' if CPU > 1 else '') + ' : la bêta 6 ne manque pas plus de tirs que la bêta 5', b6 <= b5,
           obtenu=f'bêta 6 ({bilan["bêta 6"][0]["version"]}) : un tir manqué dans {b6} essai(s) sur {essais} ; bêta 5 ({bilan["bêta 5"][0]["version"]}) : dans {b5} essai(s) sur {essais} ; détail (impacts comptés, tirs manqués, en trop) bêta 6 : {[(r["comptes"], r["manques"], r["trop"]) for r in bilan["bêta 6"]]} ; bêta 5 : {[(r["comptes"], r["manques"], r["trop"]) for r in bilan["bêta 5"]]}',
           attendu=f'{n_tirs} impact(s) compté(s) à chaque essai, ou pas plus de manques qu\'avec la bêta 5',
           etapes=f'ouvrir l\'appli avec ?graine={graine} ; choisir la cible {cible} ; « Essayer sans caméra » ; attendre « Tire quand tu veux » ; {D0} ms plus tard (plus 41 ms par essai) : {n_tirs} × « Tirer un coup » ; attendre 3 s ; lire le nombre d\'impacts',
           preuve=next((r['capture'] for r in bilan['bêta 6'] if r.get('capture')), None))
    nav.close()
r = C.ecrire()
json.dump(bilan, open(f'A7-graine-{cible}-{graine}-{D0}ms' + (f'-cpu{CPU}' if CPU > 1 else '') + '-detail.json', 'w'), ensure_ascii=False, indent=1)
