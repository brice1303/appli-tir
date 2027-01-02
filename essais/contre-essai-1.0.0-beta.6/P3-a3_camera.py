#!/usr/bin/env python3
# Troisième contrôle : copie du script du premier passage ; la bibliothèque P2-nav.py donne aux sorties un nom en « P3- ».
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P3-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
"""A3 : caméra. Chromium reçoit une caméra factice (mire du navigateur, ou film de cible de synthèse fabriqué par le testeur).
Rien ici n'est une vraie caméra ni un vrai téléphone.
K01 à K09 : la caméra s'ouvre vraiment (chemin « succès », que l'essai F59 de l'équipe ne joue pas), avec retards.
K10 : parcours complet sur le film (cible trouvée, 3 tirs, annuler, terminer, résultat, Progression, rechargement)."""
import sys, json, time
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, anomalies, proteger, PHOTOS

C = Carnet('A3-camera')
SEUL = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
veut = lambda r: SEUL is None or r in SEUL
ARGS = ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream']


def neuve(nav):
    t = Tel(nav, permissions=['camera']); t.ouvrir(); t.choisir('c50'); t.marque = len(t.erreurs)
    return t


def bilan(t, ident, quoi, hash_attendu, attente=2800, tir_attendu=False, vivants=0, etapes=None):
    q = t.page; q.wait_for_timeout(attente)
    v = t.vue(); a = []
    if v['hash'] != hash_attendu: a.append(f'adresse {v["hash"]} au lieu de {hash_attendu}')
    n_vivants = sum(1 for f in v['flux'] if 'live' in f)
    if n_vivants != vivants: a.append(f'{n_vivants} flux de caméra ouvert(s) au lieu de {vivants} : {v["flux"]}')
    if bool(v['tir']) != tir_attendu: a.append(f'série ouverte : {v["tir"]} (attendu : {"oui" if tir_attendu else "non"})')
    libres = sum(1 for r in v['verrous'] if r is False)
    if not tir_attendu and libres: a.append(f'{libres} verrou(x) d\'écran non rendu(s) : {v["verrous"]}')
    if not tir_attendu:
        a += [x for x in anomalies(v) if 'caméra' not in x]
    if v['rejets']: a.append(f'erreur non rattrapée : {v["rejets"][:1]}')
    neuves = t.erreurs[t.marque:]
    if neuves: a.append(f'{len(neuves)} erreur(s) dans la console : {neuves[0][:160]}')
    C.note(ident, quoi, not a, obtenu=f'écran « {v["titre"]} », adresse {v["hash"]}, flux {v["flux"]}, verrous rendus {v["verrous"]}, série {v["tir"]}' if not a else ' ; '.join(a),
           attendu=f'adresse {hash_attendu}, {vivants} caméra ouverte, série ouverte : {"oui" if tir_attendu else "non"}', etapes=etapes, preuve=t.capture(ident) if a else None)
    return v


def main():
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch(args=ARGS)
        if veut('K01'):
            def sc():
                t = neuve(nav); q = t.page
                t.toucher('#btn-direct'); q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.images > 3", timeout=12000)
                v = bilan(t, 'K01', 'Témoin : « Tirer en direct » ouvre la caméra factice, une série tourne', '#/direct', attente=600, tir_attendu=True, vivants=1, etapes='page neuve, C50 ; « Tirer en direct » ; attendre 4 images')
                q.go_back()
                bilan(t, 'K02', 'Retour pendant le tir en direct : caméra fermée, série fermée, écran rendu au repos', '#/tir', attente=1200, etapes='suite de K01 : bouton retour')
                t.fermer()
            proteger(C, 'K01', 'caméra, témoin', sc)
        if veut('K03'):
            for ident, geste, comment in (('K03', 'retour', 'bouton retour du navigateur'), ('K04', 'croix', 'croix « Quitter »'), ('K05', 'adresse', 'adresse #/materiel tapée')):
                def sc():
                    t = neuve(nav); q = t.page
                    t.lent(camera=1000)
                    t.toucher('#btn-direct'); q.wait_for_selector('#consigne'); q.wait_for_timeout(200)
                    if geste == 'retour': q.go_back(); attendu = '#/tir'
                    elif geste == 'croix': t.brut('#btn-quitter'); attendu = '#/tir'
                    else: t.aller('#/materiel'); attendu = '#/materiel'
                    bilan(t, ident, f'La caméra met 1 s à s\'ouvrir (et s\'ouvre) ; {comment} 0,2 s après « Tirer en direct » : caméra refermée, rien derrière', attendu,
                          etapes=f'page neuve, C50 ; getUserMedia retardé de 1 s (puis réussi) ; « Tirer en direct » ; 0,2 s plus tard : {comment} ; attendre 2,8 s')
                    t.fermer()
                proteger(C, ident, f'caméra lente puis {comment}', sc)
        if veut('K06'):
            def sc():
                t = neuve(nav); q = t.page
                if not q.evaluate("'wakeLock' in navigator"):
                    C.non_lance('K06', 'Écran gardé allumé demandé en retard, puis retour', 'ce navigateur n\'a pas navigator.wakeLock'); t.fermer(); return
                t.lent(verrou=1200)
                t.toucher('#btn-direct'); q.wait_for_function("window.__tl.flux.length === 1", timeout=8000); q.wait_for_timeout(300)
                q.go_back()
                v = bilan(t, 'K06', 'La demande « garder l\'écran allumé » met 1,2 s ; retour pendant cette attente : caméra refermée, verrou rendu, pas de série', '#/tir',
                          etapes='page neuve, C50 ; wakeLock.request retardé de 1,2 s ; « Tirer en direct » ; dès que la caméra est ouverte, 0,3 s plus tard : retour ; attendre 2,8 s')
                t.fermer()
            proteger(C, 'K06', 'verrou d\'écran lent puis retour', sc)
        if veut('K07'):
            def sc():
                t = neuve(nav); q = t.page
                t.lent(camera=800)
                t.toucher('#btn-direct'); q.wait_for_selector('#consigne'); q.wait_for_timeout(200)
                q.go_back(); q.wait_for_selector('#btn-direct')
                q.wait_for_function("!document.querySelector('.sourd')"); t.toucher('#btn-direct')
                q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.images > 3", timeout=12000)
                v = bilan(t, 'K07', 'Caméra lente (0,8 s) : « Tirer en direct », retour, puis « Tirer en direct » de nouveau : une seule caméra ouverte, une série qui tourne', '#/direct', attente=1500, tir_attendu=True, vivants=1,
                          etapes='page neuve, C50 ; getUserMedia retardé de 0,8 s ; « Tirer en direct » ; 0,2 s : retour ; dès l\'accueil : « Tirer en direct » ; attendre')
                i0 = t.etat()['tir']['images']; q.wait_for_timeout(700); i1 = t.etat()['tir']['images']
                C.note('K07b', 'Suite : l\'image continue d\'être analysée (la série n\'est pas figée)', i1 > i0, obtenu=f'{i0} images, puis {i1} après 0,7 s')
                t.fermer()
            proteger(C, 'K07', 'caméra lente, aller, retour, aller', sc)
        if veut('K08'):
            def sc():
                t = neuve(nav); q = t.page
                t.lent(camera=1000, cameraRefus=True)
                t.toucher('#btn-direct'); q.wait_for_selector('#consigne'); q.wait_for_timeout(200)
                t.aller('#/progression')
                bilan(t, 'K08', 'La caméra répond par un refus après 1 s ; adresse #/progression tapée 0,2 s après : pas d\'erreur « Caméra » sur Progression', '#/progression',
                      etapes='page neuve, C50 ; getUserMedia : refus après 1 s ; « Tirer en direct » ; 0,2 s : adresse #/progression ; attendre 2,8 s')
                # Puis, sans retard : le refus s'affiche bien quand on reste, et « Réessayer » obéit.
                t.lent(camera=0, cameraRefus=True)
                t.aller('#/tir'); t.titre('Tir'); t.toucher('#btn-direct'); t.titre('Caméra')
                msg = q.inner_text('.message.erreur')
                t.vite(); t.toucher('#btn-reessayer')
                q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.images > 2", timeout=12000)
                C.note('K09', 'Refus affiché quand on reste sur l\'écran ; caméra de nouveau permise : « Réessayer » rouvre le tir en direct', True, obtenu=f'message : « {msg} » ; après « Réessayer » : série ouverte, {t.etat()["tir"]["images"]} images')
                t.fermer()
            proteger(C, 'K08', 'refus en retard', sc)
        nav.close()

        # --- K10 : parcours complet sur le film de synthèse --------------------------------------------------------
        if veut('K10'):
            film = PHOTOS / 'film.y4m'
            if not film.exists():
                C.non_lance('K10', 'Parcours complet à la caméra (film de synthèse)', 'film /tmp/ce6/film.y4m absent')
            else:
                nav = jeu.chromium.launch(args=ARGS + [f'--use-file-for-fake-video-capture={film}'])
                def sc():
                    v0 = json.loads((PHOTOS / 'film.json').read_text())
                    t = neuve(nav); q = t.page
                    t0 = time.time(); t.toucher('#btn-direct')
                    q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=12000)
                    pret = time.time() - t0
                    C.note('K10a', 'Film à la place de la caméra : cible trouvée seule, comptage prêt avant le premier tir du film (14 s)', pret < 12, obtenu=f'prêt en {pret:.1f} s ; géométrie {json.dumps({k: round(x, 2) for k, x in t.etat()["tir"]["geometrie"].items() if isinstance(x, (int, float))})}')
                    q.wait_for_function("window.tir.etat().tir.impacts.length >= 3", timeout=30000); q.wait_for_timeout(2500)
                    e = t.etat()['tir']; imp = e['impacts']
                    import math
                    ecarts = [min(math.hypot(m['xMm'] - w['xMm'], m['yMm'] - w['yMm']) for w in v0['tirs']) for m in imp]
                    C.note('K10b', 'Les 3 tirs du film sont comptés, ni plus ni moins, chacun à moins de 3 mm de sa place', len(imp) == 3 and max(ecarts) < 3, obtenu=f'{len(imp)} impacts, écarts {[round(x, 2) for x in ecarts]} mm', preuve=t.capture('K10b'))
                    t.toucher('#btn-defaire'); q.wait_for_timeout(500)
                    C.note('K10c', '« Annuler » retire le dernier impact', len(t.etat()['tir']['impacts']) == 2, obtenu=f'{len(t.etat()["tir"]["impacts"])} impacts')
                    t.toucher('#btn-terminer'); q.wait_for_selector('#val-impacts')
                    C.note('K10d', '« Terminer » : résultat à 2 impacts, sans bandeau « tir simulé », caméra refermée', q.inner_text('#val-impacts') == '2' and not q.query_selector('#bandeau-simule') and not any('live' in f for f in t.vue()['flux']),
                           obtenu=f'impacts affichés : {q.inner_text("#val-impacts")} ; groupement : {q.inner_text("#val-groupement") if q.query_selector("#val-groupement") else "-"} ; flux {t.vue()["flux"]}')
                    h = q.evaluate('location.hash')
                    t.toucher('nav a[href="#/progression"]'); t.titre('Progression')
                    n = len(q.query_selector_all('#liste-series [data-serie]'))
                    q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); t.titre('Progression')
                    n2 = len(q.query_selector_all('#liste-series [data-serie]'))
                    C.note('K10e', 'La série est dans Progression, encore là après rechargement', n == 1 and n2 == 1, obtenu=f'{n} série, puis {n2} après rechargement ; ligne : « {q.inner_text("#liste-series [data-serie]").replace(chr(10), " / ")} »')
                    C.note('K10f', 'Aucune erreur dans la console pendant ce parcours', not t.erreurs, obtenu='; '.join(t.erreurs[:3]) or 'aucune')
                    t.fermer()
                proteger(C, 'K10', 'parcours complet à la caméra', sc)
                nav.close()
    C.ecrire()


if __name__ == '__main__':
    main()
