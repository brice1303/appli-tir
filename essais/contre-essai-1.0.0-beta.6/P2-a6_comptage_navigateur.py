#!/usr/bin/env python3
# Second contrôle : copie du script du premier passage ; la bibliothèque P2-nav.py donne aux sorties un nom en « P2- ».
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P2-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
"""A6 : comptage en direct dans le navigateur, en tir simulé (« Essayer sans caméra »). Résultats de SIMULATION.
Six cibles, plusieurs graines, coups à des instants variés, tirs rapprochés à 0,7 s, série longue, annulation puis nouveau tir,
série interrompue (page rechargée) puis gardée. Chaque impact compté est rapproché de la vérité du simulateur.
Usage : python3 a6_comptage_navigateur.py [graines, ex. 11,23,37]"""
import sys, json, math, time
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, proteger

C = Carnet('A6-comptage-navigateur')
GRAINES = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else [11, 23, 37]
CIBLES = ['carabine-10m', 'pistolet-10m', 'c50', 'pistolet-vitesse-25m', 'carabine-50m', 'carabine-300m']
CALIBRE = {'carabine-10m': 4.5, 'pistolet-10m': 4.5, 'c50': 5.6, 'pistolet-vitesse-25m': 5.6, 'carabine-50m': 5.6, 'carabine-300m': 7.8}
ATTENTES = [0, 250, 600, 1400, 0, 0, 2300, 400, 0, 900, 150, 0, 1900, 700, 0, 0, 0, 1200, 300, 0, 0, 500, 0, 0, 2600, 0, 100, 0, 0, 0]


def rapprocher(e, calibre):
    """Rend (trouvés, manqués, en trop) : chaque tir vrai est rattaché à l'impact compté le plus proche encore libre."""
    mm = e['geometrie']['mmParPixel']; tol = max(3 * mm, 0.4 * calibre)
    libres = [(m['xMm'], m['yMm']) for m in e['impacts']]; manques = 0
    for v in e['verite']:
        best, d = -1, tol
        for j, (x, y) in enumerate(libres):
            dd = math.hypot(x - v['xMm'], y - v['yMm'])
            if dd <= d: best, d = j, dd
        if best >= 0: libres.pop(best)
        else: manques += 1
    return len(e['verite']) - manques, manques, len(libres)


PRET = "(() => { const b = document.querySelector('#btn-coup'); return b && !b.disabled && b.getAttribute('aria-disabled') !== 'true'; })()"


def coup(q, i):
    """Un toucher sur « Tirer un coup ». Rend True si le tir est parti. L'appli ignore un toucher fait moins de 0,7 s après le
    précédent, et le bouton ne s'annonce occupé qu'à l'image suivante : le testeur attend donc 0,75 s après chaque tir."""
    for _ in range(3):
        q.wait_for_function(PRET, timeout=15000)
        q.wait_for_function("!document.querySelector('.sourd')"); q.tap('#btn-coup')
        try:
            q.wait_for_function(f'window.tir.etat().tir.verite.length === {i + 1}', timeout=1500); return True
        except Exception:
            q.wait_for_timeout(800)
    return False


def tirer_serie(t, n, attentes):
    q = t.page; t.non_partis = 0
    for i in range(n):
        if attentes[i % len(attentes)]: q.wait_for_timeout(attentes[i % len(attentes)])
        if not coup(q, i):
            t.non_partis = n - i; break
        q.wait_for_timeout(750)
    q.wait_for_timeout(3000)   # le dernier tir a le temps d'être confirmé, un impact en trop a le temps d'apparaître
    return t.etat()['tir']


def main():
    total = {'tirs': 0, 'manques': 0, 'trop': 0, 'series': 0}
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch()
        k = 0
        for cible in CIBLES:
            for g in GRAINES:
                k += 1
                def sc():
                    t = Tel(nav, params=f'?graine={g}', retards=False); q = t.ouvrir(); t.choisir(cible); t.essai_pret()
                    e = tirer_serie(t, 10, ATTENTES[k % 7:] + ATTENTES)
                    tr, ma, trop = rapprocher(e, CALIBRE[cible])
                    total['tirs'] += len(e['verite']); total['manques'] += ma; total['trop'] += trop; total['series'] += 1
                    C.note(f'D{k:02d}', f'{cible}, graine {g} : 10 tirs à des instants variés', ma == 0 and trop == 0 and len(e['verite']) == 10,
                           obtenu=f'{len(e["verite"])} tirs partis, {len(e["impacts"])} impacts comptés, {ma} manqué(s), {trop} en trop' + (f' ; « Tirer un coup » sans effet après le tir n° {len(e["verite"])} (3 touchers posés à 0,8 s d\'écart)' if t.non_partis else ''), attendu='10 impacts, chacun à sa place',
                           preuve=t.capture(f'D{k:02d}') if (ma or trop) else None, etapes=f'?graine={g} ; cible {cible} ; « Essayer sans caméra » ; 10 × « Tirer un coup » avec des attentes variées ; attendre 3 s')
                    if t.erreurs: C.note(f'D{k:02d}e', f'{cible}, graine {g} : console', False, obtenu='; '.join(t.erreurs[:2]))
                    t.fermer()
                proteger(C, f'D{k:02d}', f'{cible}, graine {g}', sc)

        # Série longue, tirs au plus serré que l'appli permet (0,7 s), sur les deux cibles aux plus petits trous et la C50.
        for j, cible in enumerate(['c50', 'pistolet-vitesse-25m', 'carabine-300m']):
            def sc():
                t = Tel(nav, params='?graine=53', retards=False); q = t.ouvrir(); t.choisir(cible); t.essai_pret()
                e = tirer_serie(t, 30, [0])
                tr, ma, trop = rapprocher(e, CALIBRE[cible])
                total['tirs'] += len(e['verite']); total['manques'] += ma; total['trop'] += trop; total['series'] += 1
                tps = [v['t'] for v in e['verite']]; ecarts = [round(b - a) for a, b in zip(tps, tps[1:])]
                C.note(f'D3{j}', f'{cible}, graine 53 : 30 tirs au plus serré (un toutes les 0,7 s environ)', ma == 0 and trop == 0 and len(e['verite']) == 30,
                       obtenu=f'{len(e["verite"])} tirs, {len(e["impacts"])} impacts, {ma} manqué(s), {trop} en trop ; écart entre deux tirs : {min(ecarts)} à {max(ecarts)} ms', preuve=t.capture(f'D3{j}') if (ma or trop) else None)
                t.fermer()
            proteger(C, f'D3{j}', f'{cible} série longue', sc)

        # Annuler puis tirer de nouveau ; série interrompue (page rechargée) puis gardée.
        def sc():
            t = Tel(nav, params='?graine=29', retards=False); q = t.ouvrir(); t.choisir('c50'); t.essai_pret()
            e = tirer_serie(t, 4, [0, 500, 0, 900])
            t.toucher('#btn-defaire'); q.wait_for_timeout(500)
            n1 = len(t.etat()['tir']['impacts'])
            q.wait_for_timeout(2500); n2 = len(t.etat()['tir']['impacts'])
            C.note('D40', 'C50 : 4 tirs, « Annuler » : 3 impacts, et le trou annulé n\'est pas recompté dans les 2,5 s qui suivent', n1 == 3 and n2 == 3, obtenu=f'{len(e["impacts"])} impacts, puis {n1}, puis {n2} après 2,5 s')
            for i in range(3):
                q.wait_for_timeout(750 + [300, 0, 1100][i]); coup(q, 4 + i)
            q.wait_for_timeout(3000); e = t.etat()['tir']
            C.note('D41', 'Puis 3 tirs : 6 impacts (7 tirs, un annulé), numérotés de 1 à 6', len(e['impacts']) == 6 and [m['n'] for m in e['impacts']] == [1, 2, 3, 4, 5, 6], obtenu=f'{len(e["verite"])} tirs, impacts {[m["n"] for m in e["impacts"]]}')
            # Page rechargée en pleine série.
            q.wait_for_timeout(400); q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_selector('#brouillon')
            txt = q.inner_text('#brouillon')
            C.note('D42', 'Page rechargée en pleine série : les 6 impacts sont proposés, pas de bouton pour tirer une autre série par-dessus', '6 impacts' in txt and not q.query_selector('#btn-essai'), obtenu=txt.replace('\n', ' / ')[:160])
            t.toucher('#btn-brouillon-voir'); q.wait_for_selector('#val-impacts')
            C.note('D43', '« Garder et voir le résultat » : 6 impacts au résultat', q.inner_text('#val-impacts') == '6', obtenu=q.inner_text('#val-impacts'))
            t.toucher('#btn-nouvelle'); q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000)
            e = tirer_serie(t, 3, [0, 400, 0]); tr, ma, trop = rapprocher(e, 5.6)
            C.note('D44', '« Nouvelle série » ensuite : 3 tirs, 3 impacts', ma == 0 and trop == 0 and len(e['impacts']) == 3, obtenu=f'{len(e["impacts"])} impacts, {ma} manqué(s), {trop} en trop')
            C.note('D45', 'Console sans erreur sur ce parcours', not t.erreurs, obtenu='; '.join(t.erreurs[:2]) or 'aucune')
            t.fermer()
        proteger(C, 'D40', 'annuler, recharger, garder', sc)
        nav.close()
    C.note('D99', 'Bilan du comptage en tir simulé dans le navigateur', total['manques'] == 0 and total['trop'] == 0, obtenu=f'{total["series"]} séries, {total["tirs"]} tirs, {total["manques"]} manqué(s), {total["trop"]} en trop')
    C.ecrire()


if __name__ == '__main__':
    main()
