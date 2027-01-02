#!/usr/bin/env python3
"""P2-a9 : second contrôle, scénarios nouveaux. Points « à vérifier » du premier passage et ceux que l'équipe a ajoutés (E),
règlement injoignable, cible simulée pleine, texte de remplacement (D), autres actions en retard (C), ce que les nouvelles
protections auraient pu casser (F). Rien ici n'est vu sur un vrai téléphone. Usage : python3 P2-a9_nouveaux.py [parties]"""
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P5-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
import sys, json, time, math
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, anomalies, proteger, PHOTOS, BASE
from a1_ecran_en_retard import creer_lot, creer_arme

C = Carnet('A9-nouveaux' + (('-' + sys.argv[2]) if len(sys.argv) > 2 else ''))
SEUL = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
veut = lambda r: SEUL is None or r in SEUL
PRET = "(() => { const b = document.querySelector('#btn-coup'); return b && !b.disabled && b.getAttribute('aria-disabled') !== 'true'; })()"

LIRE = """(magasins) => new Promise((ok) => { const o = indexedDB.open('tir'); o.onsuccess = () => { const b = o.result, tr = b.transaction(['series', 'reglages', 'matchs', 'munitions', 'minuteur_programmes', 'armes']);
  const s = tr.objectStore('series').getAll(), g = tr.objectStore('reglages').get('brouillon'), m = tr.objectStore('reglages').get('match_en_cours'), ma = tr.objectStore('matchs').getAll(), mu = tr.objectStore('munitions').getAll(), pr = tr.objectStore('minuteur_programmes').getAll(), ar = tr.objectStore('armes').getAll();
  tr.addEventListener('complete', () => ok({ series: s.result.map((x) => ({ id: x.id, n: x.nb_impacts, mode: x.mode, simule: x.simule, munition: x.munition ? x.munition.sorties : null })), brouillon: g.result ? { id: g.result.valeur.id, n: g.result.valeur.impacts.length } : null,
    match: m.result ? { id: m.result.valeur.id, epreuve: m.result.valeur.epreuve, coups: m.result.valeur.coups } : null, matchs: ma.result.map((x) => ({ id: x.id, epreuve: x.epreuve, coups: x.coups })), lots: mu.result.map((x) => ({ nom: x.designation, stock: x.stock })), programmes: pr.result.map((x) => x.nom), armes: ar.result.map((x) => x.nom) })); }; })"""


def neuve(nav, horloge=False, cible='c50', **o):
    t = Tel(nav, **o)
    if horloge: t.page.clock.install()
    t.ouvrir(); t.choisir(cible); t.marque = len(t.erreurs)
    return t


def donnees(t): return t.page.evaluate(LIRE, [])


def etat_ecran(t, ident, quoi, hash_attendu, attente=0, feuille=None, titre_photo=('Photo', 'Vérifie les impacts'), plus=None, etapes=None):
    q = t.page
    if attente: q.wait_for_timeout(attente)
    v = t.vue(); a = anomalies(v, titre_photo=titre_photo, feuille_attendue=feuille)
    if hash_attendu and v['hash'] != hash_attendu: a.insert(0, f'adresse {v["hash"]} au lieu de {hash_attendu}')
    neuves = t.erreurs[t.marque:]
    if neuves: a.append(f'{len(neuves)} erreur(s) dans la console : {neuves[0][:160]}')
    if plus: a += plus(v) or []
    C.note(ident, quoi, not a, obtenu=f'écran « {v["titre"]} », adresse {v["hash"]}' if not a else ' ; '.join(a), etapes=etapes, preuve=t.capture(ident) if a else None)
    return v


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


def main():
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch()

        # --- E1 : une photo validée en retard n'efface pas la série interrompue d'un autre tir -------------------
        if veut('E1'):
            def sc():
                t = neuve(nav); q = t.page
                t.aller('#/photo'); q.wait_for_selector('#btn-photo-choisir')
                q.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg')); q.wait_for_selector('#photo-toile', timeout=60000)
                if not t.etat()['photo']['impacts']:
                    b = q.eval_on_selector('#photo-vue', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width]; }'); q.wait_for_timeout(450); q.touchscreen.tap(b[0] + b[2] * 0.4, b[1] + b[2] * 0.4)
                t.lent(ecritures=9000)
                t.toucher('#btn-photo-valider'); q.wait_for_timeout(300)
                t.aller('#/essai'); q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000)
                ok1 = coup(q, 0); q.wait_for_timeout(750); ok2 = coup(q, 1)
                q.wait_for_function('window.tir.etat().tir.impacts.length >= 2', timeout=8000)
                d0 = donnees(t)
                q.wait_for_timeout(9500)   # l'enregistrement de la photo finit pendant que la série en direct continue
                d1 = donnees(t); v = t.vue()
                photo_gardee = [s for s in d1['series'] if s['mode'] == 'photo']
                C.note('E1a', 'Photo validée (écriture lente, 9 s), puis tir simulé commencé et 2 impacts comptés : quand l\'enregistrement de la photo finit, la série interrompue du tir en cours est toujours gardée, et le tir continue',
                       len(photo_gardee) == 1 and d1['brouillon'] is not None and d1['brouillon']['n'] == 2 and v['hash'] == '#/essai' and v['tir'] is not None and v['tir']['n'] == 2,
                       obtenu=f'avant la fin de l\'enregistrement : série interrompue {d0["brouillon"]}, séries {len(d0["series"])} ; après : série interrompue {d1["brouillon"]}, photo gardée {len(photo_gardee)} fois ; écran {v["hash"]}, série en cours {v["tir"]}',
                       attendu='série interrompue de 2 impacts toujours là, photo gardée une fois, écran du tir inchangé',
                       etapes='page neuve, C50 ; photo analysée ; écritures retardées de 9 s ; « Valider » ; 0,3 s : adresse #/essai ; 2 tirs simulés ; attendre la fin de l\'enregistrement de la photo')
                t.vite(); q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_timeout(800)
                txt = q.inner_text('#brouillon') if q.query_selector('#brouillon') else ''
                C.note('E1b', 'Suite : page rechargée, l\'accueil propose la série interrompue de 2 impacts', '2 impacts' in txt, obtenu=txt.replace('\n', ' / ')[:120] or 'aucune série interrompue proposée')
                t.fermer()
            proteger(C, 'E1', 'photo validée en retard', sc)

        # --- E2 à E4 : match gardé en retard ---------------------------------------------------------------------
        if veut('E2'):
            def sc():
                t = neuve(nav, horloge=True); q = t.page
                creer_lot(t, 'Lot M', '200'); creer_arme(t, 'Pistolet M', 'Lot M')
                jusquau_stop(t, '830'); au_resultat(t)
                t.marque = len(t.erreurs)
                t.lent(ecritures=4000)
                t.toucher('#btn-match-garder'); q.wait_for_timeout(300)
                q.go_back(); t.titre('Minuteur'); q.wait_for_function("!document.querySelector('.sourd')")
                propose = q.query_selector('#match-interrompu') is not None
                C.note('E4a', '« Garder ce match » (écritures lentes, 4 s chacune), puis retour : pendant l\'enregistrement, la liste ne propose pas de reprendre ce match', not propose,
                       obtenu=f'reprise proposée : {propose} ; écran « {t.vue()["titre"]} »', etapes='un lot, une arme ; épreuve 830 jusqu\'au premier « stop » ; arrêt confirmé ; écritures retardées de 4 s ; « Garder ce match » ; 0,3 s : retour')
                t.toucher('[data-epreuve="821"]'); q.wait_for_selector('.feuille [data-action="demarrer"]')
                avert = q.query_selector('#epreuve-attente') is not None
                t.toucher('.feuille [data-action="demarrer"]')
                q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'", timeout=6000)
                q.wait_for_timeout(14000)   # l'enregistrement du premier match finit (munitions, match, effacement) pendant que le second tourne
                v = t.vue(); d = donnees(t); m = t.etat()['minuteur']
                ok = v['hash'] == '#/minuteur/cours' and m is not None and m['mot'] == 'PRÉPARATION' and d['match'] is not None and d['match']['epreuve'] == '821' and len([x for x in d['matchs'] if x['epreuve'] == '830']) == 1 and d['lots'][0]['stock'] == 195
                C.note('E2a', 'Épreuve 821 lancée pendant l\'enregistrement du match 830 : quand il finit, le minuteur 821 tourne toujours, son match en cours est gardé, le 830 est gardé une fois, 5 cartouches sorties une fois', ok,
                       obtenu=f'adresse {v["hash"]} ; minuteur {m and m["mot"]} (reste {m and round(m["reste_ms"] / 1000)} s) ; match en cours {d["match"]} ; matchs gardés {d["matchs"]} ; stock {d["lots"]} ; avertissement « un match n\'est pas fini » à l\'ouverture de la 821 : {avert} ; erreurs {t.erreurs[t.marque:][:1] or "aucune"}',
                       attendu='minuteur 821 en préparation, match en cours = 821, un match 830 gardé, stock 195',
                       etapes='suite de E4a : épreuve 821, « Démarrer l\'épreuve » ; attendre 14 s')
                t.vite(); q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); t.titre('Minuteur'); q.wait_for_timeout(500)
                txt = q.inner_text('#match-interrompu') if q.query_selector('#match-interrompu') else ''
                C.note('E3a', 'Suite : page rechargée pendant la préparation du 821 : la liste le dit quitté avant le premier coup (rien à reprendre) ou le propose, mais ne propose pas le 830 déjà gardé', '830' not in txt,
                       obtenu=(txt.replace('\n', ' / ')[:140] or 'aucun match proposé à la reprise') + f' ; matchs gardés : {[x["epreuve"] for x in donnees(t)["matchs"]]}')
                t.fermer()
            proteger(C, 'E2', 'match gardé en retard', sc)
            # Variante : la page est rechargée pendant l'enregistrement (au lieu du bouton retour).
            def sc():
                t = neuve(nav, horloge=True); q = t.page
                creer_lot(t, 'Lot M', '200'); creer_arme(t, 'Pistolet M', 'Lot M')
                jusquau_stop(t, '830'); au_resultat(t)
                t.lent(ecritures=4000)
                t.toucher('#btn-match-garder'); q.wait_for_timeout(1500)
                d0 = donnees(t)
                q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); t.titre('Minuteur'); q.wait_for_function("!document.querySelector('.sourd')")
                propose = q.query_selector('#btn-match-reprendre') is not None
                libelle = q.inner_text('#btn-match-reprendre') if propose else ''
                if propose:
                    t.toucher('#btn-match-reprendre')
                    q.wait_for_function("(window.tir.etat().minuteur && window.tir.etat().minuteur.mot) || (document.querySelector('#appli h1') || {}).textContent === 'Résultat du match'", timeout=8000)
                    if t.vue()['titre'] != 'Résultat du match': au_resultat(t)   # le match repris est arrêté de nouveau, pour arriver à son résultat
                    q.wait_for_function("!document.querySelector('.sourd')"); q.wait_for_timeout(400)
                    t.toucher('#btn-match-garder'); t.titre('Minuteur', 10000); q.wait_for_timeout(500)
                d = donnees(t)
                C.note('E4b', 'Page rechargée 1,5 s après « Garder ce match » (écritures lentes) : le match repris et gardé ne sort pas ses cartouches deux fois', len(d['matchs']) == 1 and d['lots'][0]['stock'] == 195,
                       obtenu=f'au moment du rechargement : stock {d0["lots"]}, matchs gardés {len(d0["matchs"])}, match en cours {d0["match"]} ; reprise proposée après rechargement : {propose} (« {libelle} ») ; à la fin : matchs gardés {len(d["matchs"])}, stock {d["lots"]} (départ 200, 5 coups)',
                       attendu='un match gardé, stock 195',
                       etapes='un lot de 200, une arme ; épreuve 830 jusqu\'au premier « stop » ; arrêt confirmé ; écritures retardées de 4 s ; « Garder ce match » ; 1,5 s : recharger la page ; « Reprendre le match » ; « Arrêter », « Confirmer l\'arrêt » ; « Garder ce match »')
                t.fermer()
            proteger(C, 'E4b', 'rechargement pendant l\'enregistrement d\'un match', sc)
        if veut('E4') and not veut('E2'):
            pass

        # --- E5 : la liste du minuteur dessinée pendant l'enregistrement d'un match, puis laissée telle quelle ------------
        if veut('E5'):
            def sc():
                t = neuve(nav, horloge=True); q = t.page
                jusquau_stop(t, '830'); au_resultat(t)
                t.lent(ecritures=2500)
                t.toucher('#btn-match-garder'); q.wait_for_timeout(300)
                q.go_back(); t.titre('Minuteur'); q.wait_for_timeout(9000); t.vite()
                d = donnees(t); n_ecran = len(q.query_selector_all('#liste-matchs [data-match]')); ann = q.inner_text('#minuteur-annonce') if q.query_selector('#minuteur-annonce') else ''
                C.note('E5a', '« Garder ce match » (écritures lentes, 2,5 s), puis retour : une fois l\'enregistrement fini, la liste affichée montre le match gardé (ou le dit)', n_ecran == len(d['matchs']) == 1,
                       obtenu=f'en base : {len(d["matchs"])} match gardé, match en cours {d["match"]} ; à l\'écran : {n_ecran} match dans « Mes matchs », annonce « {ann or "aucune"} »', attendu='le match gardé visible dans « Mes matchs »',
                       etapes='page neuve, C50 ; épreuve 830 jusqu\'au premier « stop » ; arrêt confirmé ; écritures retardées de 2,5 s ; « Garder ce match » ; 0,3 s : retour ; attendre 9 s', preuve=t.capture('E5a') if n_ecran != 1 else None)
                q.wait_for_function("!document.querySelector('.sourd')"); t.toucher('nav a[href="#/minuteur"]'); q.wait_for_timeout(900)
                n2 = len(q.query_selector_all('#liste-matchs [data-match]')); ann2 = q.inner_text('#minuteur-annonce') if q.query_selector('#minuteur-annonce') else ''
                C.note('E5b', 'Suite : l\'onglet Minuteur touché de nouveau montre le match et son annonce', n2 == 1, obtenu=f'{n2} match dans « Mes matchs » ; annonce « {ann2 or "aucune"} »')
                t.fermer()
            proteger(C, 'E5', 'liste du minuteur après un enregistrement lent', sc)

        # --- D : règlement injoignable, cible pleine, texte de remplacement ---------------------------------------
        if veut('D'):
            def sc():
                t = neuve(nav); q = t.page
                q.route('**/donnees/epreuves-tar.json', lambda r: r.abort())
                t.toucher('nav a[href="#/minuteur"]'); q.wait_for_timeout(1500)
                v = t.vue()
                C.note('D1a', 'Règlement injoignable : message en français qui dit quoi faire, onglet Minuteur signalé', v['titre'] == 'Un souci' and 'connexion' in (v['erreur'] or '') and 'Failed' not in (v['erreur'] or '') and v['onglet'] == '#/minuteur',
                       obtenu=f'écran « {v["titre"]} » ; message : « {v["erreur"]} » ; onglet signalé {v["onglet"]} ; adresse {v["hash"]}', preuve=t.capture('D1a'))
                q.wait_for_function("!document.querySelector('.sourd')"); t.toucher('nav a[href="#/minuteur"]'); q.wait_for_timeout(1200)
                v2 = t.vue()
                q.unroute('**/donnees/epreuves-tar.json')
                q.wait_for_function("!document.querySelector('.sourd')"); t.toucher('nav a[href="#/minuteur"]')
                try: t.titre('Minuteur', 6000); ok = q.query_selector('#liste-epreuves') is not None
                except Exception: ok = False
                C.note('D1b', 'L\'onglet Minuteur touché de nouveau recharge : encore l\'erreur tant que le réseau manque, la liste dès qu\'il revient, sans passer par un autre onglet', v2['titre'] == 'Un souci' and ok and not t.vue().get('inerte'),
                       obtenu=f'réseau coupé, second toucher : écran « {v2["titre"]} » ; réseau revenu, troisième toucher : écran « {t.vue()["titre"]} », liste des épreuves : {ok}')
                t.toucher('[data-epreuve="821"]'); t.toucher('.feuille [data-action="demarrer"]')
                try: q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'", timeout=5000); ok = True
                except Exception: ok = False
                C.note('D1c', 'Suite : une épreuve démarre sur cette liste', ok, obtenu=str(t.etat()['minuteur'] and t.etat()['minuteur']['mot']))
                t.fermer()
            proteger(C, 'D1', 'règlement injoignable', sc)
            for ident, cible, maxi in (('D2', 'carabine-10m', 45), ('D3', 'carabine-50m', 45), ('D4', 'pistolet-10m', 45)):
                def sc():
                    t = neuve(nav, cible=cible, params='?graine=11'); q = t.page
                    t.essai_pret()
                    n = 0
                    for i in range(maxi):
                        if not coup(q, i): break
                        n += 1; q.wait_for_timeout(760)
                    q.wait_for_timeout(3000)
                    e = t.etat()['tir']; consigne = q.inner_text('#consigne'); eteint = q.is_disabled('#btn-coup')
                    mm = e['geometrie']['mmParPixel']; cal = 4.5 if '10m' in cible else 5.6; tol = max(3 * mm, 0.4 * cal)
                    libres = [(m['xMm'], m['yMm']) for m in e['impacts']]; manques = []
                    for j, v in enumerate(e['verite']):
                        b, d = -1, tol
                        for r, (x, y) in enumerate(libres):
                            dd = math.hypot(x - v['xMm'], y - v['yMm'])
                            if dd <= d: b, d = r, dd
                        if b >= 0: libres.pop(b)
                        else: manques.append((j + 1, round(math.hypot(v['xMm'], v['yMm']) / mm)))
                    pleine = 'pleine' in consigne
                    ok = len(manques) == 0 and len(libres) == 0 and (n == maxi or (pleine and eteint))
                    C.note(ident + 'a', f'{cible}, tir simulé jusqu\'à {maxi} tirs : chaque tir parti est compté ; si « Tirer un coup » cesse de répondre, le bouton est éteint et un message le dit', ok,
                           obtenu=f'{n} tirs partis, {len(e["impacts"])} impacts comptés, tirs non comptés (n°, distance au centre en points d\'image) : {manques}, en trop : {len(libres)} ; consigne : « {consigne} » ; bouton éteint : {eteint}',
                           etapes=f'?graine=11 ; cible {cible} ; « Essayer sans caméra » ; « Tirer un coup » toutes les 0,8 s, jusqu\'à {maxi} fois ou jusqu\'à ce qu\'il ne réponde plus', preuve=t.capture(ident + 'a'))
                    t.toucher('#btn-terminer'); q.wait_for_selector('#val-impacts', timeout=8000)
                    C.note(ident + 'b', 'Suite : « Terminer » garde la série, le résultat porte le même nombre d\'impacts', q.inner_text('#val-impacts') == str(len(e['impacts'])), obtenu=f'{q.inner_text("#val-impacts")} impacts au résultat ; erreurs {t.erreurs[:1] or "aucune"}')
                    t.fermer()
                proteger(C, ident, f'{cible} jusqu\'à la cible pleine', sc)
            def sc():
                t = neuve(nav); q = t.page
                t.aller('#/photo'); q.wait_for_selector('#btn-photo-choisir')
                q.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg')); q.wait_for_selector('#photo-toile', timeout=60000)
                n0 = len(t.etat()['photo']['impacts'])
                t.toucher('#btn-photo-valider'); q.wait_for_selector('#photo-serie img', timeout=20000)
                alt1 = q.get_attribute('#photo-serie img', 'alt'); n1 = q.inner_text('#val-impacts')
                t.aller('#/photo'); q.wait_for_selector('#btn-photo-choisir')
                q.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg')); q.wait_for_selector('#photo-toile', timeout=60000)
                b = q.eval_on_selector('#photo-vue', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width]; }')
                for fx, fy in [(0.30, 0.30), (0.70, 0.35)]:
                    q.wait_for_timeout(450); q.touchscreen.tap(b[0] + b[2] * fx, b[1] + b[2] * fy)
                t.toucher('#btn-photo-valider'); q.wait_for_selector('#photo-serie img', timeout=20000)
                alt3 = q.get_attribute('#photo-serie img', 'alt'); n3 = q.inner_text('#val-impacts')
                C.note('D5', 'Texte de remplacement de la photo gardée : singulier pour 1 impact, pluriel au-delà', n1 == '1' and 'l\'impact retenu' in alt1 and 'les 1' not in alt1 and f'les {n3} impacts retenus' in alt3,
                       obtenu=f'{n1} impact : « {alt1} » ; {n3} impacts : « {alt3} »')
                t.fermer()
            proteger(C, 'D5', 'texte de remplacement', sc)

        # --- C : autres actions en retard ------------------------------------------------------------------------
        if veut('C'):
            def sc():   # un tir part juste avant « Terminer », l'enregistrement est lent : l'impact arrive pendant qu'on garde la série
                t = neuve(nav); q = t.page
                t.essai_pret(); coup(q, 0); q.wait_for_timeout(760); coup(q, 1); q.wait_for_function('window.tir.etat().tir.impacts.length >= 2', timeout=8000); q.wait_for_timeout(800)
                t.lent(ecritures=1500)
                q.wait_for_function(PRET); q.tap('#btn-coup'); q.wait_for_timeout(150); q.tap('#btn-terminer')
                q.wait_for_selector('#val-impacts', timeout=15000); q.wait_for_timeout(2500)
                n = q.inner_text('#val-impacts'); t.vite(); d = donnees(t)
                t.aller('#/tir'); t.titre('Tir'); q.wait_for_timeout(400)
                txt = q.inner_text('#brouillon') if q.query_selector('#brouillon') else ''
                C.note('C1', 'Tir simulé, 2 impacts ; « Tirer un coup » puis « Terminer » 0,15 s après, écritures lentes (1,5 s) : la série est gardée, et l\'accueil ne propose pas une « série interrompue » pour une série déjà gardée', not txt,
                       obtenu=f'résultat : {n} impacts ; séries gardées {d["series"]} ; série interrompue en base {d["brouillon"]} ; accueil : « {txt.replace(chr(10), " / ")[:110] or "pas de série interrompue"} »',
                       attendu='pas de série interrompue proposée (ou alors pas pour une série déjà gardée)',
                       etapes='page neuve, C50 ; tir simulé, 2 tirs comptés ; écritures retardées de 1,5 s ; « Tirer un coup » ; 0,15 s : « Terminer » ; attendre le résultat ; onglet Tir', preuve=t.capture('C1') if txt else None)
                if txt:
                    t.toucher('#btn-brouillon-voir'); q.wait_for_selector('#val-impacts'); d2 = donnees(t)
                    C.note('C1b', 'Suite : « Garder et voir le résultat » sur cette série interrompue ne crée pas une seconde série', len(d2['series']) == 1, obtenu=f'résultat : {q.inner_text("#val-impacts")} impacts ; séries gardées {d2["series"]}')
                t.fermer()
            proteger(C, 'C1', 'tir compté pendant l\'enregistrement', sc)
            def sc():   # annonce d'une action finie en retard, affichée plus tard sur un autre écran
                t = neuve(nav); q = t.page
                t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur')
                t.toucher('[data-epreuve="830"]'); q.wait_for_selector('.feuille [data-action="copier"]')
                t.lent(ecritures=900)
                t.toucher('.feuille [data-action="copier"]'); q.wait_for_timeout(200); q.go_back()
                etat_ecran(t, 'C2a', '« Copier en programme libre » (écriture lente), puis retour 0,2 s après : l\'accueil, sans feuille', '#/tir', attente=2600,
                           etapes='page neuve, C50 ; Minuteur ; épreuve 830 ; écritures retardées de 0,9 s ; « Copier en programme libre » ; 0,2 s : retour ; attendre 2,6 s')
                t.vite(); d = donnees(t)
                t.toucher('nav a[href="#/progression"]'); t.titre('Progression'); q.wait_for_timeout(300)
                msg = q.inner_text('#appli .message') if q.query_selector('#appli .message') else ''
                C.note('C2b', 'Suite : le programme est bien créé ; l\'onglet Progression, ouvert ensuite, n\'affiche pas l\'annonce d\'un programme du minuteur', len(d['programmes']) == 1 and 'rogramme' not in msg,
                       obtenu=f'programmes créés : {d["programmes"]} ; message sur Progression : « {msg or "aucun"} »', attendu='un programme créé ; pas de message de minuteur sur Progression', preuve=t.capture('C2b') if 'rogramme' in msg else None)
                t.fermer()
            proteger(C, 'C2', 'annonce en retard', sc)
            def sc():   # arme enregistrée lentement, onglet Tir entre-temps
                t = neuve(nav); q = t.page
                t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel')
                t.toucher('#btn-arme-ajouter'); q.fill('#fiche-arme-nom', 'Arme lente'); q.fill('#fiche-arme-distance', '25')
                t.lent(ecritures=900)
                t.toucher('.feuille button[type="submit"]'); q.wait_for_timeout(200); q.go_back()
                v = etat_ecran(t, 'C3a', 'Nouvelle arme « Enregistrer » (écriture lente), puis retour 0,2 s après : l\'écran d\'avant, sans feuille', None, attente=2600,
                               etapes='page neuve, C50 ; Matériel ; « Ajouter une arme », nom et distance ; écritures retardées de 0,9 s ; « Enregistrer » ; 0,2 s : retour ; attendre 2,6 s')
                t.vite(); d = donnees(t); arme = t.etat()['arme']
                q.wait_for_function("!document.querySelector('.sourd')"); t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel'); q.wait_for_timeout(300)
                C.note('C3b', 'Suite : l\'arme est enregistrée une fois, elle est l\'arme en cours, et Matériel la montre', d['armes'] == ['Arme lente'] and arme and arme.get('nom') == 'Arme lente' and q.query_selector('[data-arme]') is not None,
                       obtenu=f'armes en base : {d["armes"]} ; arme en cours : {arme and arme.get("nom")} ; listée sur Matériel : {q.query_selector("[data-arme]") is not None}')
                t.fermer()
            proteger(C, 'C3', 'arme enregistrée en retard', sc)
            def sc():   # suppression d'une série, lente, puis onglet
                t = neuve(nav); q = t.page
                t.essai_pret(); coup(q, 0); q.wait_for_function('window.tir.etat().tir.impacts.length >= 1', timeout=8000); t.toucher('#btn-terminer'); q.wait_for_selector('#val-impacts')
                t.lent(ecritures=900)
                t.toucher('#btn-supprimer'); t.toucher('.feuille [data-action="supprimer"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_function("!document.querySelector('.sourd')")
                t.brut('nav a[href="#/materiel"]')
                etat_ecran(t, 'C4a', '« Supprimer cette série » confirmé (écriture lente), puis onglet Matériel : Matériel reste', '#/materiel', attente=2600,
                           etapes='tir simulé d\'un impact gardé ; écritures retardées de 0,9 s ; « Supprimer cette série », « Supprimer » ; dès que l\'écran obéit : onglet Matériel ; attendre 2,6 s')
                t.vite(); d = donnees(t)
                C.note('C4b', 'Suite : la série est bien supprimée', len(d['series']) == 0, obtenu=f'séries en base : {d["series"]}')
                t.fermer()
            proteger(C, 'C4', 'suppression en retard', sc)

        # --- F : ce que les protections auraient pu casser --------------------------------------------------------
        if veut('F'):
            def sc():
                t = neuve(nav); q = t.page
                creer_lot(t, 'Lot F', '50'); creer_arme(t, 'Arme F', 'Lot F')
                # Onglet de l'écran en cours touché de nouveau, sur chaque onglet : l'écran se redessine et obéit.
                for h, titre, bouton, feuille in (('#/tir', 'Tir', '#btn-changer-cible', None), ('#/progression', 'Progression', None, None), ('#/materiel', 'Matériel', '#btn-lot-ajouter', 'Nouveau lot de munitions'), ('#/minuteur', 'Minuteur', '#btn-sons', 'Sons')):
                    t.toucher(f'nav a[href="{h}"]'); t.titre(titre); q.wait_for_function("!document.querySelector('.sourd')")
                    if h == '#/materiel': q.evaluate('window.scrollTo(0, 200)')
                    t.toucher(f'nav a[href="{h}"]'); q.wait_for_timeout(700)
                    v = t.vue(); a = anomalies(v)
                    suite = ''
                    if bouton and feuille:
                        t.toucher(bouton); q.wait_for_timeout(500); f = t.vue()['feuille']
                        if f != feuille: a.append(f'« {bouton} » n\'ouvre pas sa feuille après le second toucher sur l\'onglet (feuille : {f})')
                        q.keyboard.press('Escape'); q.wait_for_timeout(450); suite = f' ; {bouton} ouvre « {f} »'
                    C.note(f'F1-{h[2:]}', f'Onglet {titre} touché alors qu\'on y est déjà : même écran, redessiné, qui obéit', not a and v['titre'] == titre, obtenu=f'écran « {v["titre"]} », défilement {v["defilement"]}{suite}' if not a else ' ; '.join(a))
                # Double toucher collé sur l'onglet en cours.
                t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel'); q.wait_for_function("!document.querySelector('.sourd')")
                t.brut('nav a[href="#/materiel"]'); t.brut('nav a[href="#/materiel"]'); q.wait_for_timeout(900)
                etat_ecran(t, 'F2', 'Onglet Matériel touché deux fois de suite, collé : Matériel, entier', '#/materiel', plus=lambda v: [] if q.query_selector('#btn-arme-ajouter') else ['écran incomplet'])
                # Stockage lent : onglet touché, puis de nouveau le même onglet pendant l'attente, puis un bouton de l'écran arrivé.
                t.lent(idbTout=500); t.brut('nav a[href="#/minuteur"]'); q.wait_for_timeout(200); t.brut('nav a[href="#/minuteur"]'); q.wait_for_timeout(200); t.brut('nav a[href="#/materiel"]'); q.wait_for_timeout(150); t.brut('nav a[href="#/minuteur"]')
                t.titre('Minuteur', 8000); t.vite(); q.wait_for_function("!document.querySelector('.sourd')")
                t.toucher('[data-epreuve="821"]'); q.wait_for_selector('.feuille [data-action="demarrer"]'); t.toucher('.feuille [data-action="demarrer"]')
                try: q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'", timeout=5000); ok = True
                except Exception: ok = False
                C.note('F3', 'Stockage lent, onglets touchés en rafale (Minuteur, Minuteur, Matériel, Minuteur) : la liste du minuteur arrive, une épreuve s\'ouvre et démarre', ok, obtenu=f'minuteur : {t.etat()["minuteur"] and t.etat()["minuteur"]["mot"]} ; adresse {q.evaluate("location.hash")}')
                q.go_back(); t.titre('Minuteur'); q.wait_for_timeout(500)
                # Après un démarrage abandonné (onglet touché pendant la lecture), le minuteur démarre encore.
                t.toucher('[data-epreuve="830"]'); q.wait_for_selector('.feuille [data-action="demarrer"]')
                t.lent(idb={'reglages': 900}); t.toucher('.feuille [data-action="demarrer"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_function("!document.querySelector('.sourd')"); t.brut('nav a[href="#/tir"]')
                q.wait_for_timeout(2500); t.vite()
                t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur'); t.toucher('[data-epreuve="830"]'); q.wait_for_selector('.feuille [data-action="demarrer"]')
                attente = q.query_selector('#epreuve-attente') is not None
                t.toucher('.feuille [data-action="demarrer"]')
                try: q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'", timeout=5000); ok = True
                except Exception: ok = False
                C.note('F4', 'Un démarrage d\'épreuve abandonné (onglet touché pendant une lecture lente) ne bloque pas le suivant : l\'épreuve démarre au premier toucher, sans match fantôme à abandonner', ok and not attente,
                       obtenu=f'minuteur : {t.etat()["minuteur"] and t.etat()["minuteur"]["mot"]} ; avertissement « un match n\'est pas fini » : {attente}')
                q.go_back(); t.titre('Minuteur'); q.wait_for_timeout(500)
                # Après un « Terminer » quitté en route (enregistrement lent), que montre l'accueil, et peut-on tirer de nouveau ?
                t.toucher('nav a[href="#/tir"]'); t.titre('Tir'); t.essai_pret(); coup(q, 0); q.wait_for_function('window.tir.etat().tir.impacts.length >= 1', timeout=8000)
                t.lent(ecritures=900); t.toucher('#btn-terminer'); q.wait_for_timeout(200); q.go_back(); q.wait_for_timeout(3500); t.vite()
                v = t.vue(); d = donnees(t)
                bloc = q.inner_text('#brouillon').replace('\n', ' / ')[:110] if q.query_selector('#brouillon') else ''
                C.note('F5', 'Tir simulé d\'un impact ; « Terminer » (écritures lentes, 0,9 s), puis retour 0,2 s après ; l\'enregistrement fini, l\'accueil ne présente pas comme « interrompue » une série déjà gardée, et les boutons pour tirer sont là',
                       not bloc and q.query_selector('#btn-essai') is not None,
                       obtenu=f'écran « {v["titre"]} » ; en base : séries gardées {[x["n"] for x in d["series"]]}, série interrompue {d["brouillon"]} ; à l\'écran : « {bloc or "pas de série interrompue"} » ; bouton « Essayer sans caméra » présent : {q.query_selector("#btn-essai") is not None}',
                       attendu='série gardée, accueil sans bloc « Série interrompue », boutons de tir présents', preuve=t.capture('F5') if bloc else None,
                       etapes='page neuve, C50 ; tir simulé, 1 tir compté ; écritures retardées de 0,9 s ; « Terminer » ; 0,2 s : retour du navigateur ; attendre 3,5 s')
                if bloc:
                    t.toucher('#btn-brouillon-effacer'); q.wait_for_timeout(900); d2 = donnees(t); msg = q.inner_text('#appli .message') if q.query_selector('#appli .message') else ''
                    C.note('F5b', 'Suite : « Effacer » touché sur ce bloc : la série déjà gardée reste gardée', len(d2['series']) == len(d['series']), obtenu=f'message : « {msg} » ; séries gardées : {[x["n"] for x in d2["series"]]}')
                q.wait_for_function("!document.querySelector('.sourd')"); t.toucher('nav a[href="#/tir"]'); q.wait_for_timeout(800)
                t.essai_pret(); coup(q, 0); q.wait_for_timeout(760); coup(q, 1); q.wait_for_function('window.tir.etat().tir.impacts.length >= 2', timeout=8000)
                t.toucher('#btn-terminer'); q.wait_for_selector('#val-impacts', timeout=8000)
                d = donnees(t)
                C.note('F5c', 'Puis un nouveau tir simulé se tire, se termine et se garde', q.inner_text('#val-impacts') == '2' and sorted(s_['n'] for s_ in d['series']) == [1, 2],
                       obtenu=f'nouvelle série : {q.inner_text("#val-impacts")} impacts ; séries gardées : {[s_["n"] for s_ in d["series"]]}')
                C.note('F6', 'Aucune erreur dans la console sur ce parcours', not t.erreurs, obtenu='; '.join(t.erreurs[:3]) or 'aucune')
                t.fermer()
            proteger(C, 'F', 'protections et gestes voulus', sc)
        nav.close()
    C.ecrire()


if __name__ == '__main__':
    main()
