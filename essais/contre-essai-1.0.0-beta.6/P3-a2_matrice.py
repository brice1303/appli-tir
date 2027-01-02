#!/usr/bin/env python3
# Troisième contrôle : copie du script du premier passage ; la bibliothèque P2-nav.py donne aux sorties un nom en « P3- ».
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P3-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
"""A2 : matrice « écran A demandé, puis écran B » avec un stockage uniformément lent (chaque lecture retardée).
Neuf écrans, tous les couples ordonnés, trois instants pour le second geste. Adresse changée comme par un lien ou une adresse tapée.
Attendu : l'écran B, seul, cohérent avec l'adresse. Usage : python3 a2_matrice.py [retard_ms=350]"""
import sys, json, time
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, anomalies, PHOTOS
from a1_ecran_en_retard import creer_lot, creer_arme, serie_photo, serie_simulee

D = int(sys.argv[1]) if len(sys.argv) > 1 else 350
C = Carnet(f'A2-matrice-{D}ms' + (('-' + sys.argv[2]) if len(sys.argv) > 2 else ''))


def main():
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch()
        s = Tel(nav); p = s.ouvrir(); s.choisir('c50')
        creer_lot(s); creer_arme(s)
        h_photo, _ = serie_photo(s)
        h_simu = serie_simulee(s)
        ecrans = [('Tir', '#/tir'), ('Progression', '#/progression'), ('Matériel', '#/materiel'), ('Minuteur', '#/minuteur'), ('Résultat (série avec munitions)', h_photo),
                  ('Résultat (série simulée)', h_simu), ('Photo', '#/photo'), ('Tir simulé', '#/essai'), ('Choix de la cible', '#/cible')]
        # Le minuteur est ouvert une fois : le règlement est alors en mémoire, seul le stockage compte ensuite.
        s.aller('#/minuteur'); s.titre('Minuteur')
        k = 0
        import os
        seul_a = os.environ.get('CE_A'); paires = os.environ.get('CE_PAIRES')
        for na, a in ecrans:
            for nb, b in ecrans:
                if a == b: continue
                for x in (40, D + 100, 2 * D + 150):
                    k += 1
                    ident = f'M{k:03d}'
                    if seul_a and na != seul_a: continue
                    if paires and f'{na}>{nb}' not in paires.split(';'): continue
                    quoi = f'{na} demandé, puis {nb} {x} ms après (chaque lecture retardée de {D} ms)'
                    try:
                        s.vite(); p.wait_for_timeout(150)
                        depart = next(h for h in ('#/cible', '#/progression', '#/materiel', '#/tir') if h not in (a, b))
                        if p.evaluate('location.hash') != depart:
                            p.evaluate(f"location.hash = {json.dumps(depart)}")
                        else:   # même adresse : on force un nouveau dessin par un détour
                            autre = next(h for h in ('#/cible', '#/progression', '#/materiel', '#/tir') if h not in (a, b, depart))
                            p.evaluate(f"location.hash = {json.dumps(autre)}"); p.wait_for_timeout(250); p.evaluate(f"location.hash = {json.dumps(depart)}")
                        p.wait_for_function(f"window.tir.etat().route === {json.dumps(depart)} && !document.querySelector('.sourd') && !document.querySelector('main.tir')", timeout=8000)
                        p.wait_for_timeout(120)
                        marque = len(s.erreurs); p.evaluate("window.__tl.rejets.length = 0")
                        s.lent(idbTout=D)
                        p.evaluate(f"location.hash = {json.dumps(a)}"); p.wait_for_timeout(x); p.evaluate(f"location.hash = {json.dumps(b)}")
                        p.wait_for_timeout(4 * D + 1500)
                        v = s.vue(); an = anomalies(v, titre_photo=('Photo',))
                        if v['hash'] != b: an.insert(0, f'adresse {v["hash"]} au lieu de {b}')
                        neuves = s.erreurs[marque:]
                        if neuves: an.append(f'{len(neuves)} erreur(s) dans la console, dont : {neuves[0][:140]}')
                        preuve = s.capture(ident) if an else None
                        C.note(ident, quoi, not an, obtenu=f'écran « {v["titre"]} »' if not an else ' ; '.join(an), attendu=f'écran « {nb} », seul', preuve=preuve,
                               etapes=f'départ {depart} ; lectures retardées de {D} ms ; adresse {a} ; {x} ms plus tard : adresse {b} ; attendre {4 * D + 1500} ms')
                    except Exception as e:
                        C.note(ident, quoi, False, obtenu=f'{type(e).__name__} : {(str(e).splitlines() or [""])[0][:200]}')
        s.vite(); s.fermer(); nav.close()
    C.ecrire()


if __name__ == '__main__':
    main()
