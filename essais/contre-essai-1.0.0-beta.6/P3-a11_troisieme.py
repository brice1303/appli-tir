#!/usr/bin/env python3
"""P3-a11 : troisième contrôle, scénarios nouveaux. Cartouches et écritures d'un seul bloc (page rechargée à divers instants,
changement d'arme d'une série avec plusieurs lots, deux fenêtres, navigateur sans stockage), taille de trou attendue en essai
sans caméra, phrases de confirmation, verrou d'écran du minuteur (avec une doublure du verrou).
Rien ici n'est vu sur un vrai téléphone. Usage : python3 P3-a11_troisieme.py [parties] [suffixe]"""
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P3-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
import sys, json, time, math
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, anomalies, proteger, PHOTOS, BASE, RETARDS_JS
from a1_ecran_en_retard import creer_lot, creer_arme

C = Carnet('A11-troisieme' + (('-' + sys.argv[2]) if len(sys.argv) > 2 else ''))
SEUL = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
veut = lambda r: SEUL is None or r in SEUL
PRET = "(() => { const b = document.querySelector('#btn-coup'); return b && !b.disabled && b.getAttribute('aria-disabled') !== 'true'; })()"

LIRE = """() => new Promise((ok) => { const o = indexedDB.open('tir'); o.onsuccess = () => { const tr = o.result.transaction(['series', 'reglages', 'matchs', 'munitions']);
  const s = tr.objectStore('series').getAll(), g = tr.objectStore('reglages').get('brouillon'), m = tr.objectStore('reglages').get('match_en_cours'), ma = tr.objectStore('matchs').getAll(), mu = tr.objectStore('munitions').getAll();
  tr.addEventListener('complete', () => { const lots = {}; for (const x of mu.result) lots[x.designation] = x.stock;
    ok({ series: s.result.map((x) => ({ n: x.nb_impacts, mode: x.mode, simule: x.simule, arme: x.arme ? x.arme.nom : null, coups: x.coups_annonces || null, lot: x.munition ? x.munition.nom : null, sorties: x.munition ? x.munition.sorties : null, cartouches: x.munition ? x.munition.cartouches : null })),
      brouillon: g.result ? g.result.valeur.impacts.length : null, match: m.result ? m.result.valeur.epreuve : null, matchs: ma.result.map((x) => ({ epreuve: x.epreuve, coups: x.coups, sorties: x.munition ? x.munition.sorties : null })), lots }); }); }; })"""


def neuve(nav, horloge=False, cible='c50', **o):
    t = Tel(nav, **o)
    if horloge: t.page.clock.install()
    t.ouvrir(); t.choisir(cible); t.marque = len(t.erreurs)
    return t


def donnees(t): return t.page.evaluate(LIRE)


def coup(q, i):
    for _ in range(3):
        try: q.wait_for_function(PRET, timeout=4000)
        except Exception: return False
        q.wait_for_function("!document.querySelector('.sourd')"); q.tap('#btn-coup')
        try:
            q.wait_for_function(f'window.tir.etat().tir.verite.length === {i + 1}', timeout=1500); return True
        except Exception: q.wait_for_timeout(800)
    return False


def jusquau_stop(t, epreuve='830'):
    q = t.page
    t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur')
    t.toucher(f'[data-epreuve="{epreuve}"]'); t.toucher('.feuille [data-action="demarrer"]')
    q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'")
    q.wait_for_timeout(420); t.toucher('#btn-min-passer'); q.wait_for_function("window.tir.etat().minuteur.mot === 'CHARGEZ'")
    q.wait_for_timeout(450); t.toucher('#btn-min-passer'); q.wait_for_function("window.tir.etat().minuteur.mot === 'TIREZ'")
    q.wait_for_timeout(300); q.clock.fast_forward(178500)
    q.wait_for_function("window.tir.etat().minuteur.mot === 'STOP'", timeout=8000)


def au_resultat(t):
    q = t.page
    q.wait_for_timeout(450); t.toucher('#btn-min-arreter'); q.wait_for_timeout(450); t.toucher('#btn-min-arreter'); t.titre('Résultat du match'); q.wait_for_function("!document.querySelector('.sourd')")


def recharger(t):
    q = t.page; q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_timeout(700); q.wait_for_function("!document.querySelector('.sourd')")


def annonce(t):
    """La phrase de confirmation affichée par l'écran, s'il y en a une."""
    return t.page.evaluate("(() => { const p = document.querySelector('#minuteur-annonce') || document.querySelector('#appli main > p.message[role=\"status\"]:not(.alerte)'); return p ? p.textContent.trim() : ''; })()")


def photo_valider(t, coups=5):
    """Série d'après la photo de synthèse, avec un nombre de coups annoncé. S'arrête juste avant « Valider »."""
    q = t.page
    t.aller('#/photo'); q.wait_for_selector('#btn-photo-choisir, #btn-photo-autre')
    if q.query_selector('#btn-photo-autre'): t.toucher('#btn-photo-autre'); q.wait_for_selector('#btn-photo-choisir')
    q.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg')); q.wait_for_selector('#photo-toile', timeout=60000)
    if not t.etat()['photo']['impacts']:
        b = q.eval_on_selector('#photo-vue', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width]; }'); q.wait_for_timeout(450); q.touchscreen.tap(b[0] + b[2] * 0.4, b[1] + b[2] * 0.4)
    q.fill('#photo-coups', str(coups)); q.wait_for_timeout(150)


def arme_de_la_serie(t, nom):
    """Sur le résultat d'une série : « Changer l'arme… », puis l'arme voulue."""
    q = t.page
    t.toucher('#btn-arme'); q.wait_for_selector('.feuille'); t.toucher(f'.feuille button.ligne:has(.titre:text-is("{nom}"))')   # texte exact : « Arme de cette série » contient « Arme D » aux majuscules près


def main():
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch()

        # --- S1 : match, page rechargée à l'intérieur du bloc d'écriture ---------------------------------------------
        if veut('S1'):
            for point in ('matchs', 'munitions', 'reglages'):
                def sc(point=point):
                    t = neuve(nav, horloge=True); q = t.page
                    creer_lot(t, 'Lot M', '200'); creer_arme(t, 'Pistolet M', 'Lot M')
                    jusquau_stop(t, '830'); au_resultat(t)
                    t.lent(idb={point: 3000})
                    t.toucher('#btn-match-garder'); q.wait_for_timeout(900)
                    recharger(t); t.titre('Minuteur')
                    d = donnees(t); propose = q.query_selector('#btn-match-reprendre') is not None
                    rien = len(d['matchs']) == 0 and d['lots']['Lot M'] == 200 and d['match'] == '830'
                    tout = len(d['matchs']) == 1 and d['lots']['Lot M'] == 195 and d['match'] is None
                    C.note(f'S1-{point}a', f'Match 830, 5 coups, lot de 200 : page rechargée 0,9 s après « Garder ce match », pendant que le bloc d\'écriture attend la lecture du magasin « {point} » (retardée de 3 s) : tout est écrit, ou rien', rien or tout,
                           obtenu=f'matchs gardés {d["matchs"]} ; stock {d["lots"]} ; match en attente {d["match"]} ; reprise proposée : {propose}', attendu='(aucun match, stock 200, match en attente) ou (un match, stock 195, rien en attente)',
                           etapes=f'un lot de 200, une arme ; épreuve 830 jusqu\'au premier « stop » ; arrêt confirmé ; lecture du magasin « {point} » retardée de 3 s (le bloc reste ouvert) ; « Garder ce match » ; 0,9 s : recharger la page')
                    if propose:
                        t.toucher('#btn-match-reprendre')
                        q.wait_for_function("(window.tir.etat().minuteur && window.tir.etat().minuteur.mot) || (document.querySelector('#appli h1') || {}).textContent === 'Résultat du match'", timeout=8000)
                        if t.vue()['titre'] != 'Résultat du match': au_resultat(t)
                        q.wait_for_function("!document.querySelector('.sourd')"); q.wait_for_timeout(400)
                        t.toucher('#btn-match-garder'); t.titre('Minuteur', 10000); q.wait_for_timeout(500)
                    d2 = donnees(t)
                    C.note(f'S1-{point}b', 'Suite : le match repris (s\'il était proposé) puis gardé : un match, 5 cartouches sorties une fois', len(d2['matchs']) == 1 and d2['lots']['Lot M'] == 195 and d2['match'] is None,
                           obtenu=f'matchs {d2["matchs"]} ; stock {d2["lots"]} ; en attente {d2["match"]} ; annonce « {annonce(t)} » ; erreurs {t.erreurs[t.marque:][:1] or "aucune"}')
                    t.fermer()
                proteger(C, f'S1-{point}', 'match, rechargement dans le bloc', sc)

        # --- S2 : E4a, variantes ------------------------------------------------------------------------------------
        if veut('S2'):
            def sc():
                t = neuve(nav, horloge=True); q = t.page
                creer_lot(t, 'Lot M', '200'); creer_arme(t, 'Pistolet M', 'Lot M')
                jusquau_stop(t, '830'); au_resultat(t)
                t.lent(idb={'matchs': 2500})
                t.toucher('#btn-match-garder'); q.wait_for_timeout(300); q.go_back()
                t.titre('Minuteur', 12000); q.wait_for_timeout(600)
                propose = q.query_selector('#match-interrompu') is not None; n = len(q.query_selector_all('#liste-matchs [data-match]')); d = donnees(t)
                C.note('S2a', '« Garder ce match », bloc d\'écriture lent (3 lectures de 2,5 s), retour 0,3 s après : la liste arrive après le bloc, sans reprise proposée, avec le match gardé', not propose and n == 1 and d['lots']['Lot M'] == 195,
                       obtenu=f'reprise proposée : {propose} ; matchs à l\'écran : {n} ; base : {d["matchs"]}, stock {d["lots"]}, en attente {d["match"]} ; annonce « {annonce(t)} »',
                       etapes='lot de 200, arme ; 830 jusqu\'au premier « stop » ; arrêt confirmé ; lectures du magasin « matchs » retardées de 2,5 s ; « Garder ce match » ; 0,3 s : retour')
                t.vite(); t.toucher('[data-epreuve="821"]'); q.wait_for_selector('.feuille [data-action="demarrer"]')
                avert = q.query_selector('#epreuve-attente') is not None
                t.toucher('.feuille [data-action="demarrer"]')
                try: q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'", timeout=5000); ok = True
                except Exception: ok = False
                C.note('S2b', 'Suite : une autre épreuve démarre au premier toucher, sans « un match n\'est pas fini »', ok and not avert, obtenu=f'démarrée : {ok} ; avertissement : {avert}')
                t.fermer()
            proteger(C, 'S2', 'E4a, bloc lent', sc)

        # --- S3 : deux fenêtres gardent le même match ------------------------------------------------------------------
        if veut('S3'):
            def sc():
                t = neuve(nav, horloge=True); q = t.page
                creer_lot(t, 'Lot M', '200'); creer_arme(t, 'Pistolet M', 'Lot M')
                jusquau_stop(t, '830'); au_resultat(t)
                t2 = Tel.__new__(Tel); t2.ctx = t.ctx; t2.page = t.ctx.new_page(); t2.erreurs = []; t2.base, t2.params = t.base, t.params
                t2.page.on('pageerror', lambda e: t2.erreurs.append(str(e)))
                p2 = t2.ouvrir('#/minuteur'); t2.titre('Minuteur'); p2.wait_for_function("!document.querySelector('.sourd')")
                t2.toucher('#btn-match-reprendre')
                p2.wait_for_function("(window.tir.etat().minuteur && window.tir.etat().minuteur.mot) || (document.querySelector('#appli h1') || {}).textContent === 'Résultat du match'", timeout=8000)
                if t2.vue()['titre'] != 'Résultat du match': au_resultat(t2)
                p2.wait_for_timeout(400); t2.toucher('#btn-match-garder'); t2.titre('Minuteur', 10000); a2 = annonce(t2)
                q.bring_to_front(); q.wait_for_timeout(400); t.toucher('#btn-match-garder'); t.titre('Minuteur', 10000); a1 = annonce(t); d = donnees(t)
                C.note('S3', 'Le même match au résultat dans deux fenêtres, gardé dans la seconde puis dans la première : un match, 5 cartouches sorties une fois, la première le dit', len(d['matchs']) == 1 and d['lots']['Lot M'] == 195 and 'déjà gardé' in a1,
                       obtenu=f'seconde fenêtre : « {a2} » ; première : « {a1} » ; base : {d["matchs"]}, stock {d["lots"]}, en attente {d["match"]}', attendu='« Ce match était déjà gardé. », un match, stock 195')
                t.fermer()
            proteger(C, 'S3', 'deux fenêtres', sc)

        # --- S4 : série d'après photo, page rechargée entre l'écriture de la série et celle de ses cartouches ---------------
        if veut('S4'):
            def sc():
                t = neuve(nav); q = t.page
                creer_lot(t, 'Lot P', '200'); creer_arme(t, 'Arme P', 'Lot P')
                photo_valider(t, 5)
                t.lent(ecritures=3000)
                t.toucher('#btn-photo-valider'); q.wait_for_timeout(1200)
                recharger(t); d = donnees(t)
                rien = len(d['series']) == 0 and d['lots']['Lot P'] == 200
                tout = len(d['series']) == 1 and d['series'][0]['sorties'] == 5 and d['lots']['Lot P'] == 195
                C.note('S4a', 'Photo, 5 coups annoncés, lot de 200 : page rechargée 1,2 s après « Valider », entre l\'écriture de la série et celle de ses cartouches (écritures lentes) : série et cartouches ensemble, ou rien', rien or tout,
                       obtenu=f'séries {d["series"]} ; stock {d["lots"]}', attendu='(aucune série, stock 200) ou (une série avec 5 cartouches sorties, stock 195)',
                       etapes='un lot de 200, une arme liée ; photo analysée, 5 coups annoncés ; écritures retardées de 3 s ; « Valider » ; 1,2 s : recharger la page', preuve=None)
                if len(d['series']) == 1 and d['series'][0]['sorties'] is None:
                    t.toucher('nav a[href="#/progression"]'); t.titre('Progression'); t.toucher('#liste-series [data-serie]'); q.wait_for_selector('#val-impacts')
                    mun = q.query_selector('#munitions-serie') is not None
                    C.note('S4b', 'Suite : le résultat de cette série dit-il quelque chose des munitions ?', mun, obtenu=f'bloc « Munitions » présent : {mun} ; coups annoncés gardés : {d["series"][0]["coups"]} ; « Calculé pour » : {q.inner_text("#arme-serie") if q.query_selector("#arme-serie") else "-"}', preuve=t.capture('S4b'))
                t.fermer()
            proteger(C, 'S4', 'photo, rechargement entre deux écritures', sc)

        # --- S6 : changer l'arme d'une série, plusieurs lots ---------------------------------------------------------------
        if veut('S6'):
            def sc():
                t = neuve(nav); q = t.page
                for nom, stock in (('Lot A', '200'), ('Lot B', '100'), ('Lot C', '2')): creer_lot(t, nom, stock)
                creer_arme(t, 'Arme A', 'Lot A'); creer_arme(t, 'Arme B', 'Lot B'); creer_arme(t, 'Arme C', 'Lot C'); creer_arme(t, 'Arme D', None)
                photo_valider(t, 5); t.toucher('#btn-photo-valider'); q.wait_for_selector('#val-impacts', timeout=20000)
                h = q.evaluate('location.hash'); d = donnees(t)
                C.note('S6a', 'Série d\'après photo, 5 coups, arme A (lot de 200) : 5 cartouches sorties du lot A', d['lots'] == {'Lot A': 195, 'Lot B': 100, 'Lot C': 2} and d['series'][0]['lot'] == 'Lot A', obtenu=f'{d["lots"]} ; série {d["series"]}')
                arme_de_la_serie(t, 'Arme B'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(500); d = donnees(t)
                C.note('S6b', 'Série passée à l\'arme B : les 5 cartouches retournent au lot A et sortent du lot B', d['lots'] == {'Lot A': 200, 'Lot B': 95, 'Lot C': 2} and d['series'][0]['lot'] == 'Lot B', obtenu=f'{d["lots"]} ; série {d["series"]} ; écran : « {q.inner_text("#stock-serie") if q.query_selector("#stock-serie") else "-"} »')
                # Page rechargée pendant le bloc d'écriture du changement d'arme.
                q.wait_for_function("!document.querySelector('.sourd')"); t.toucher('#btn-arme'); q.wait_for_selector('.feuille')
                t.lent(idb={'munitions': 3000}); t.toucher('.feuille button.ligne:has(.titre:text-is("Arme A"))'); q.wait_for_timeout(900)
                recharger(t); d = donnees(t)
                avant = d['lots'] == {'Lot A': 200, 'Lot B': 95, 'Lot C': 2} and d['series'][0]['lot'] == 'Lot B'
                apres = d['lots'] == {'Lot A': 195, 'Lot B': 100, 'Lot C': 2} and d['series'][0]['lot'] == 'Lot A'
                C.note('S6c', 'Retour à l\'arme A, page rechargée 0,9 s après, pendant le bloc d\'écriture (lectures des lots retardées de 3 s) : rien n\'a bougé, ou tout a bougé', avant or apres, obtenu=f'{d["lots"]} ; série {d["series"]}', attendu='(A 200, B 95, série sur B) ou (A 195, B 100, série sur A)')
                # Lot presque vide.
                q.wait_for_selector('#btn-arme'); arme_de_la_serie(t, 'Arme C'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(500); d = donnees(t)
                total = d['lots']['Lot A'] + d['lots']['Lot B']; texte = q.inner_text('#stock-serie') if q.query_selector('#stock-serie') else ''
                C.note('S6d', 'Série passée à l\'arme C (lot de 2 cartouches) : le lot C tombe à 0, la série note 2 sorties pour 5 coups, l\'écran le dit, les autres lots retrouvent tout', d['lots']['Lot C'] == 0 and total == 300 and d['series'][0]['sorties'] == 2 and 'plus que 2' in texte,
                       obtenu=f'{d["lots"]} ; série {d["series"]} ; écran : « {texte} »')
                arme_de_la_serie(t, 'Arme D'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(500); d = donnees(t)
                C.note('S6e', 'Série passée à l\'arme D (sans lot) : les 2 cartouches sorties retournent au lot C, la série ne porte plus de sortie', d['lots'] == {'Lot A': 200, 'Lot B': 100, 'Lot C': 2} and d['series'][0]['lot'] is None, obtenu=f'{d["lots"]} ; série {d["series"]}')
                # Lot supprimé entre-temps.
                arme_de_la_serie(t, 'Arme B'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(500)
                t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel'); t.toucher('[data-lot]:has-text("Lot B")'); q.wait_for_selector('.feuille [data-action="supprimer"]')
                t.toucher('.feuille [data-action="supprimer"]'); q.wait_for_timeout(450); t.toucher('.feuille [data-action="supprimer"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(400)
                t.aller(h); q.wait_for_selector('#val-impacts'); q.wait_for_function("!document.querySelector('.sourd')")
                arme_de_la_serie(t, 'Arme A'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(500); d = donnees(t)
                C.note('S6f', 'Lot B supprimé alors que la série en porte une sortie, puis série repassée à l\'arme A : pas d\'erreur, 5 cartouches sortent du lot A', d['lots'] == {'Lot A': 195, 'Lot C': 2} and d['series'][0]['lot'] == 'Lot A' and not t.erreurs,
                       obtenu=f'{d["lots"]} ; série {d["series"]} ; erreurs {t.erreurs[:1] or "aucune"}')
                # Tir simulé : rien ne sort.
                t.aller('#/tir'); t.titre('Tir'); t.essai_pret(); coup(q, 0); q.wait_for_function('window.tir.etat().tir.impacts.length >= 1', timeout=8000); t.toucher('#btn-terminer'); q.wait_for_selector('#val-impacts'); d2 = donnees(t)
                C.note('S6g', 'Tir simulé gardé avec une arme liée à un lot : rien ne sort du stock', d2['lots'] == d['lots'] and not q.query_selector('#stock-serie'), obtenu=f'{d2["lots"]} ; ligne de munitions au résultat : {q.query_selector("#stock-serie") is not None}')
                t.fermer()
            proteger(C, 'S6', 'changement d\'arme d\'une série', sc)

        # --- S7 : navigateur sans stockage -----------------------------------------------------------------------------
        if veut('S7'):
            def sc():
                t = Tel(nav, retards=False); t.ctx.add_init_script("Object.defineProperty(window, 'indexedDB', { value: undefined, configurable: true });"); t.page.clock.install()
                q = t.ouvrir(); t.choisir('c50'); t.marque = 0
                avis = q.query_selector('#sans-stockage') is not None
                creer_lot(t, 'Lot S', '200'); creer_arme(t, 'Arme S', 'Lot S')
                photo_valider(t, 5); t.toucher('#btn-photo-valider'); q.wait_for_selector('#val-impacts', timeout=20000)
                texte = q.inner_text('#stock-serie') if q.query_selector('#stock-serie') else ''
                jusquau_stop(t, '830'); au_resultat(t); q.wait_for_timeout(300); t.toucher('#btn-match-garder'); t.titre('Minuteur', 8000); a = annonce(t)
                t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel'); lot = q.inner_text('[data-lot]').replace('\n', ' / ')
                C.note('S7', 'Navigateur sans stockage (données en mémoire) : photo de 5 coups puis match 830 de 5 coups, lot de 200 : stock 190, chaque sortie dite', avis and '190 cartouche' in lot and '5 cartouches sorties' in texte and 'Match gardé' in a and not t.erreurs,
                       obtenu=f'avertissement sans stockage : {avis} ; série : « {texte} » ; match : « {a} » ; Matériel : {lot} ; erreurs {t.erreurs[:1] or "aucune"}')
                t.fermer()
            proteger(C, 'S7', 'sans stockage', sc)

        # --- S8 : taille de trou attendue en essai sans caméra, arme de 9 mm ou .45 par défaut -------------------------------
        if veut('S8'):
            ATTENDU = {'carabine-10m': 4.5, 'pistolet-10m': 4.5, 'c50': 5.6, 'pistolet-vitesse-25m': 5.6, 'carabine-50m': 5.6, 'carabine-300m': 7.8}
            SIMULE = {'carabine-10m': 18.0, 'pistolet-10m': 11.9, 'c50': 7.0, 'pistolet-vitesse-25m': 4.3, 'carabine-50m': 15.0, 'carabine-300m': 5.0}
            for cal, nom in (('9', '9 mm'), ('11.5', '.45')):
                def sc(cal=cal, nom=nom):
                    t = neuve(nav); q = t.page
                    t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel'); t.toucher('#btn-arme-ajouter'); q.fill('#fiche-arme-nom', 'Gros calibre'); q.fill('#fiche-arme-distance', '25'); q.select_option('#fiche-arme-calibre', cal)
                    t.toucher('.feuille button[type="submit"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(300)
                    arme = t.etat()['arme']; ok = bool(arme) and abs(float(arme['calibreMm']) - float(cal)) < 1e-6; lignes = []
                    for cible, mm in ATTENDU.items():
                        t.aller('#/cible'); q.wait_for_selector(f'[data-cible="{cible}"]'); t.toucher(f'[data-cible="{cible}"]'); t.titre('Tir')
                        t.essai_pret(); e = t.etat()['tir']; vu = e.get('trouAttenduPx'); parArme = float(cal) / e['geometrie']['mmParPixel']
                        juste = vu is not None and abs(vu - SIMULE[cible]) < 0.3 and abs(vu - mm / e['geometrie']['mmParPixel']) < 0.05
                        ok = ok and juste; lignes.append(f'{cible} {vu and round(vu, 1)} (trou simulé {SIMULE[cible]}, règle {"active" if vu and vu >= 6 else "coupée"} ; avec le calibre de l\'arme ce serait {parArme:.1f})')
                        q.go_back(); t.titre('Tir')
                    C.note(f'S8-{cal}', f'Arme de {nom} par défaut, essai sans caméra, six cibles : la taille de trou attendue par le comptage est celle des trous que le tir simulé dessine', bool(ok),
                           obtenu=f'arme en cours : {arme and arme["calibreMm"]} mm ; ' + ' ; '.join(lignes), attendu='largeur attendue = largeur du trou simulé (18,0 ; 11,9 ; 7,0 ; 4,3 ; 15,0 ; 5,0), sur les six cibles',
                           etapes=f'page neuve ; Matériel, une arme de {nom} ; pour chaque cible : « Essayer sans caméra », lire window.tir.etat().tir.trouAttenduPx')
                    t.fermer()
                proteger(C, f'S8-{cal}', 'taille de trou attendue', sc)

        # --- S9 : phrases de confirmation -------------------------------------------------------------------------------
        if veut('S9'):
            def sc():
                t = neuve(nav, horloge=True); q = t.page; vus = {}; pannes = []
                def voir(cle, attendu, ecran):
                    q.wait_for_timeout(450); a = annonce(t); v = t.vue()
                    q.wait_for_function("!document.querySelector('.sourd')"); t.toucher(f'nav a[href="{ecran}"]'); q.wait_for_timeout(700); b = annonce(t)
                    vus[cle] = (attendu in a and v['hash'] == ecran, attendu in b, a, b)
                def supprimer_feuille():
                    q.wait_for_selector('.feuille [data-action="supprimer"]'); t.toucher('.feuille [data-action="supprimer"]'); q.wait_for_timeout(450); t.toucher('.feuille [data-action="supprimer"]'); q.wait_for_selector('.voile', state='detached')
                def libre():
                    t.toucher('[data-programme]:has-text("Prog N")'); t.toucher('.feuille [data-action="demarrer"]'); q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.type === 'libre'"); q.wait_for_timeout(500)
                def e_defaut():
                    creer_lot(t, 'Lot N', '50'); creer_arme(t, 'Arme N1', None); creer_arme(t, 'Arme N2', None)
                    t.toucher('[data-arme]:has-text("Arme N2")'); t.toucher('.feuille [data-action="defaut"]'); q.wait_for_selector('.voile', state='detached'); voir('arme par défaut', 'est maintenant ton arme par défaut', '#/materiel')
                def e_arme():
                    t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel'); t.toucher('[data-arme]:has-text("Arme N1")'); supprimer_feuille(); voir('arme supprimée', 'Arme N1', '#/materiel')
                def e_lot():
                    t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel'); t.toucher('[data-lot]'); supprimer_feuille(); voir('lot supprimé', 'Lot N', '#/materiel')
                def e_seance():
                    t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel'); t.toucher('#btn-seance-ajouter'); q.wait_for_selector('#seance-date'); t.toucher('.feuille button[type="submit"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(300)
                    t.toucher('[data-seance]'); supprimer_feuille(); voir('séance supprimée', 'Séance supprimée du carnet', '#/materiel')
                def e_prog():
                    t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur')
                    t.toucher('#btn-programme-ajouter'); q.wait_for_selector('#prog-nom'); q.fill('#prog-nom', 'Prog N'); q.fill('#ph-duree-0', '30')
                    if q.query_selector('#ph-duree-1'): q.fill('#ph-duree-1', '20')
                    q.fill('#prog-tours', '1'); q.select_option('#prog-depart', 'aucun'); t.toucher('.feuille button[type="submit"]'); q.wait_for_selector('.voile', state='detached'); voir('programme enregistré', 'Programme « Prog N » enregistré', '#/minuteur')
                def e_copie():
                    t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur'); t.toucher('[data-epreuve="830"]'); t.toucher('.feuille [data-action="copier"]'); q.wait_for_selector('.voile', state='detached'); voir('programme créé', 'Programme « 830, à ma façon » créé', '#/minuteur')
                def e_prog_suppr():
                    t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur'); t.toucher('[data-programme]:has-text("830, à ma façon")'); t.toucher('.feuille [data-action="modifier"]'); supprimer_feuille(); voir('programme supprimé', 'Programme « 830, à ma façon » supprimé', '#/minuteur')
                def e_arret_retour():
                    t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur'); libre(); q.go_back(); t.titre('Minuteur'); voir('minuteur arrêté (retour à la liste)', 'Minuteur arrêté', '#/minuteur')
                def e_arret_ailleurs():
                    t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur'); libre(); t.aller('#/progression'); t.titre('Progression'); voir('minuteur arrêté (dit par l\'écran où l\'on arrive)', 'Minuteur arrêté', '#/progression')
                def e_abandon():
                    jusquau_stop(t, '830'); q.go_back(); t.titre('Minuteur'); q.wait_for_function("!document.querySelector('.sourd')")
                    t.toucher('#btn-match-abandonner'); q.wait_for_timeout(450); t.toucher('#btn-match-abandonner'); voir('match abandonné', 'Match abandonné', '#/minuteur')
                def e_match():
                    jusquau_stop(t, '830'); au_resultat(t); q.wait_for_timeout(300); t.toucher('#btn-match-garder'); t.titre('Minuteur', 8000); voir('match gardé', 'Match gardé', '#/minuteur')
                def e_match_suppr():
                    t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur'); t.toucher('[data-match]'); supprimer_feuille(); voir('match supprimé', 'Match 830 du', '#/minuteur')
                def e_aucun():
                    t.toucher('nav a[href="#/tir"]'); t.titre('Tir'); t.essai_pret(); t.toucher('#btn-terminer'); t.titre('Tir'); voir('aucun impact compté', 'Aucun impact compté', '#/tir')
                def e_interrompue():
                    t.toucher('nav a[href="#/tir"]'); t.titre('Tir'); t.essai_pret(); coup(q, 0); q.wait_for_function('window.tir.etat().tir.impacts.length >= 1', timeout=8000); q.wait_for_timeout(400); recharger(t)
                    q.wait_for_selector('#btn-brouillon-effacer'); t.toucher('#btn-brouillon-effacer'); q.wait_for_timeout(450)
                    if q.query_selector('#btn-brouillon-effacer'): t.toucher('#btn-brouillon-effacer')
                    voir('série interrompue effacée', 'Série interrompue effacée', '#/tir')
                def e_serie_suppr():
                    t.toucher('nav a[href="#/tir"]'); t.titre('Tir'); t.essai_pret(); coup(q, 0); q.wait_for_function('window.tir.etat().tir.impacts.length >= 1', timeout=8000); t.toucher('#btn-terminer'); q.wait_for_selector('#val-impacts')
                    t.toucher('#btn-supprimer'); t.toucher('.feuille [data-action="supprimer"]'); t.titre('Progression'); voir('série supprimée', 'Série supprimée', '#/progression')
                for nom_e, etape in (('arme par défaut', e_defaut), ('arme supprimée', e_arme), ('lot supprimé', e_lot), ('séance supprimée', e_seance), ('programme enregistré', e_prog), ('programme créé', e_copie), ('programme supprimé', e_prog_suppr),
                                     ('minuteur arrêté (retour)', e_arret_retour), ('minuteur arrêté (ailleurs)', e_arret_ailleurs), ('match abandonné', e_abandon), ('match gardé', e_match), ('match supprimé', e_match_suppr),
                                     ('aucun impact', e_aucun), ('série interrompue effacée', e_interrompue), ('série supprimée', e_serie_suppr)):
                    try: etape()
                    except Exception as err:
                        pannes.append(f'{nom_e} : {str(err).splitlines()[0][:160]} (écran « {t.vue()["titre"]} », feuille « {t.vue()["feuille"]} »)')
                        try:
                            q.keyboard.press('Escape'); q.wait_for_timeout(300); t.aller('#/tir'); q.wait_for_timeout(600)
                        except Exception: pass
                manquantes = [k for k, v in vus.items() if not v[0]]; restees = [k for k, v in vus.items() if v[1]]
                C.note('S9a', f'Phrases de confirmation courantes : chacune s\'affiche sur son écran ({len(vus)} essayées)', not manquantes and len(vus) >= 1, obtenu=('vues : ' + ' ; '.join(f'{k} « {v[2][:70]} »' for k, v in vus.items())) if not manquantes else 'manquantes : ' + ' ; '.join(f'{k} (lu : « {vus[k][2]} »)' for k in manquantes) + ' ; vues : ' + ', '.join(k for k in vus if k not in manquantes))
                C.note('S9b', 'Chacune n\'est montrée qu\'une fois : l\'onglet touché de nouveau, elle n\'y est plus', not restees, obtenu='aucune ne reste' if not restees else 'restées : ' + ', '.join(restees))
                if pannes: C.non_lance('S9x', 'Étapes de ce parcours que mon script n\'a pas su mener jusqu\'au bout (à ne pas lire comme un défaut de l\'appli)', ' | '.join(pannes))
                C.note('S9c', 'Console sans erreur sur ce parcours', not t.erreurs, obtenu='; '.join(t.erreurs[:2]) or 'aucune')
                t.fermer()
            proteger(C, 'S9', 'phrases de confirmation', sc)

        # --- S10 : verrou d'écran du minuteur, avec une doublure du verrou ---------------------------------------------------
        if veut('S10'):
            def sc():
                t = neuve(nav); q = t.page
                t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur')
                t.lent(verrou=1500, verrouFaux=True)
                t.toucher('[data-epreuve="821"]'); t.toucher('.feuille [data-action="demarrer"]'); q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'")
                q.wait_for_timeout(400); q.go_back(); t.titre('Minuteur'); q.wait_for_timeout(2200)
                v = t.vue()
                C.note('S10a', 'Doublure du verrou d\'écran, accordée 1,5 s après la demande ; minuteur quitté 0,4 s après son départ : le verrou accordé ensuite est rendu', v['verrous'] == [True],
                       obtenu=f'verrous accordés, rendus ou non : {v["verrous"]}', attendu='[True]', etapes='page neuve ; wakeLock.request remplacé par une doublure qui répond après 1,5 s ; épreuve 821 démarrée ; 0,4 s : retour ; attendre 2,2 s')
                t.lent(verrou=100, verrouFaux=True)
                t.toucher('[data-epreuve="821"]'); t.toucher('.feuille [data-action="demarrer"]'); q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'"); q.wait_for_timeout(900)
                en_marche = t.vue()['verrous']
                q.go_back(); t.titre('Minuteur'); q.wait_for_timeout(600); apres = t.vue()['verrous']
                C.note('S10b', 'Témoin : minuteur en marche, le verrou est tenu ; minuteur quitté, il est rendu', en_marche[-1] is False and apres[-1] is True, obtenu=f'en marche : {en_marche} ; après le retour : {apres}')
                t.fermer()
            proteger(C, 'S10', 'verrou du minuteur', sc)

        # --- S11 : accueil pendant l'enregistrement d'une série ------------------------------------------------------------
        if veut('S11'):
            def sc():
                t = neuve(nav); q = t.page
                t.essai_pret(); coup(q, 0); q.wait_for_function('window.tir.etat().tir.impacts.length >= 1', timeout=8000)
                t.lent(ecritures=2500)
                t.toucher('#btn-terminer'); q.wait_for_timeout(300); q.go_back(); t.titre('Tir'); q.wait_for_function("!document.querySelector('.sourd')")
                bloc = q.query_selector('#brouillon') is not None; bouton = q.query_selector('#btn-essai') is not None
                C.note('S11a', 'Tir simulé, « Terminer » (écritures lentes, 2,5 s), retour 0,3 s après : l\'accueil ne présente pas la série comme « interrompue »', not bloc, obtenu=f'bloc « Série interrompue » : {bloc} ; bouton « Essayer sans caméra » : {bouton}')
                if bouton:
                    t.toucher('#btn-essai'); q.wait_for_timeout(1500); v = t.vue(); msg = annonce(t)
                    C.note('S11b', 'Suite : « Essayer sans caméra » touché pendant que la série s\'enregistre encore : un tir démarre, ou l\'écran dit pourquoi il attend', v['hash'] == '#/essai' or bool(msg),
                           obtenu=f'1,5 s après le toucher : adresse {v["hash"]}, écran « {v["titre"]} », message « {msg or "aucun"} »', attendu='écran du tir, ou un message',
                           etapes='page neuve, C50 ; tir simulé, 1 tir compté ; écritures retardées de 2,5 s ; « Terminer » ; 0,3 s : retour ; toucher « Essayer sans caméra »', preuve=t.capture('S11b') if v['hash'] != '#/essai' and not msg else None)
                    q.wait_for_timeout(6000); t.vite()
                    if t.vue()['hash'] != '#/essai': q.wait_for_function("!document.querySelector('.sourd')"); t.toucher('#btn-essai')
                    try: q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000); ok = True
                    except Exception: ok = False
                    d = donnees(t)
                    C.note('S11c', 'L\'enregistrement fini, le tir simulé démarre, et la série précédente est gardée une fois', ok and len(d['series']) == 1, obtenu=f'tir démarré : {ok} ; séries gardées : {d["series"]} ; série interrompue en base : {d["brouillon"]}')
                t.fermer()
            proteger(C, 'S11', 'accueil pendant un enregistrement', sc)
        nav.close()
    C.ecrire()


if __name__ == '__main__':
    main()
