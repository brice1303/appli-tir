#!/usr/bin/env python3
# Troisième contrôle : copie du script du premier passage ; la bibliothèque P2-nav.py donne aux sorties un nom en « P3- ».
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P4-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
"""A5 : régression générale, largeur de téléphone (390 × 844), dans Chromium. L'aiguillage de tous les écrans a changé :
un parcours complet de chaque fonction, avec rechargement et retour arrière, console surveillée.
Rien ici n'est vu sur un vrai téléphone. Usage : python3 a5_regression.py [parties]"""
import sys, json, math, time, struct, wave
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, anomalies, proteger, PHOTOS, BASE
from a1_ecran_en_retard import creer_lot, creer_arme

C = Carnet('A5-regression')
SEUL = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
veut = lambda r: SEUL is None or r in SEUL


def large(q):
    return q.evaluate('document.scrollingElement.scrollWidth - window.innerWidth')


def coherent(t, ident, quoi, feuille=None, titre_photo=('Photo', 'Vérifie les impacts')):
    v = t.vue(); a = anomalies(v, titre_photo=titre_photo, feuille_attendue=feuille)
    d = large(t.page)
    if d > 1: a.append(f'la page déborde en largeur de {d} points')
    C.note(ident, quoi, not a, obtenu=f'écran « {v["titre"]} », adresse {v["hash"]}' if not a else ' ; '.join(a), preuve=t.capture(ident) if a else None)
    return v


def minuteur(t): return t.etat()['minuteur']


def jusqua(t, mot, maxi=40):
    """Fait avancer l'horloge du navigateur jusqu'à l'étape voulue, sans jamais sauter par-dessus un changement d'étape."""
    q = t.page
    for _ in range(maxi):
        m = minuteur(t)
        if m and m['mot'] == mot: return m
        if m and m['reste_ms'] and m['reste_ms'] > 2600: q.clock.fast_forward(int(m['reste_ms'] - 1500))
        q.wait_for_timeout(350)
    raise AssertionError(f'étape {mot} jamais atteinte : {minuteur(t)}')


def passer(t, vers):
    q = t.page; q.wait_for_timeout(420); t.toucher('#btn-min-passer'); q.wait_for_function(f"window.tir.etat().minuteur && window.tir.etat().minuteur.mot === {json.dumps(vers)}", timeout=5000)


def main():
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch()

        # --- G1 : première ouverture, cible, tir simulé, résultat, série interrompue, Progression -----------------
        if veut('G1'):
            def sc():
                t = Tel(nav, retards=False); q = t.ouvrir()
                dehors = []; q.on('request', lambda r: dehors.append(r.url) if not r.url.startswith(('http://localhost:8090', 'data:', 'blob:')) else None)
                n = len(q.query_selector_all('[data-cible]'))
                C.note('G101', 'Première ouverture : l\'appli demande la cible, 6 cibles proposées, pas d\'onglet « retour »', t.vue()['titre'] == 'Ta cible' and n == 6 and not q.query_selector('#btn-retour'), obtenu=f'écran « {t.vue()["titre"]} », {n} cibles')
                t.choisir('c50')
                C.note('G102', 'Cible choisie : accueil avec son nom et la version 1.0 bêta 6', 'C50' in q.inner_text('#nom-cible') and '1.0 bêta 6' in q.inner_text('#version'), obtenu=f'{q.inner_text("#nom-cible")} ; {q.inner_text("#version")}')
                q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); t.titre('Tir')
                C.note('G103', 'Rechargement : la cible est gardée, pas de nouvelle question', t.etat()['cible'] == 'c50', obtenu=t.etat()['cible'])
                t.toucher('#btn-changer-cible'); t.titre('Ta cible')
                coche = q.get_attribute('[data-cible="c50"]', 'aria-pressed')
                t.toucher('#btn-retour'); t.titre('Tir')
                t.toucher('#btn-changer-cible'); t.titre('Ta cible'); t.toucher('[data-cible="carabine-50m"]'); t.titre('Tir')
                c1 = t.etat()['cible']
                t.toucher('#btn-changer-cible'); t.titre('Ta cible'); t.toucher('[data-cible="c50"]'); t.titre('Tir')
                C.note('G104', 'Changer de cible : cible en cours cochée, « Retour » ne change rien, changement pris', coche == 'true' and c1 == 'carabine-50m' and t.etat()['cible'] == 'c50', obtenu=f'cochée : {coche} ; puis {c1} ; puis {t.etat()["cible"]}')
                # Tir simulé jusqu'au résultat.
                t0 = time.time(); t.essai_pret(); pret = time.time() - t0
                C.note('G105', '« Essayer sans caméra » : cible trouvée seule, comptage prêt', pret < 10, obtenu=f'prêt en {pret:.1f} s ; consigne « {q.inner_text("#consigne")} »')
                coherent(t, 'G106', 'Écran de tir : cohérent, ne déborde pas')
                t.tirer(5); q.wait_for_timeout(1800)
                e = t.etat()['tir']
                ecarts = [min(math.hypot(m['xMm'] - v['xMm'], m['yMm'] - v['yMm']) for v in e['verite']) for m in e['impacts']]
                C.note('G107', '5 tirs simulés : 5 impacts, chacun à moins de 2 mm de sa place', len(e['impacts']) == 5 and max(ecarts) < 2, obtenu=f'{len(e["impacts"])} impacts, écart maximal {max(ecarts):.2f} mm')
                t.toucher('#btn-defaire'); q.wait_for_timeout(450)
                n4 = len(t.etat()['tir']['impacts'])
                t.tirer(1); q.wait_for_timeout(1500); e = t.etat()['tir']
                C.note('G108', '« Annuler » : 4 impacts ; un tir de plus : 5, numérotés 1 à 5', n4 == 4 and [m['n'] for m in e['impacts']] == [1, 2, 3, 4, 5], obtenu=f'{n4}, puis {[m["n"] for m in e["impacts"]]}')
                imp = e['impacts']
                gr = max(math.hypot(a['xMm'] - b['xMm'], a['yMm'] - b['yMm']) for a in imp for b in imp)
                t.toucher('#btn-terminer'); q.wait_for_selector('#val-impacts')
                aff = q.inner_text('#val-groupement'); val = float(''.join(ch for ch in aff.replace(',', '.') if ch.isdigit() or ch == '.'))
                C.note('G109', '« Terminer » : résultat, 5 impacts, groupement égal au recalcul du testeur à 1 mm près, bandeau « tir simulé »', q.inner_text('#val-impacts') == '5' and abs(val - gr) <= 1 and q.query_selector('#bandeau-simule') is not None,
                       obtenu=f'impacts {q.inner_text("#val-impacts")} ; groupement affiché {aff.strip()} ; recalculé {gr:.1f} mm ; score {q.inner_text("#val-score").strip()}')
                coherent(t, 'G110', 'Écran du résultat : cohérent, ne déborde pas')
                h = q.evaluate('location.hash')
                q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_selector('#val-impacts')
                C.note('G111', 'Rechargement sur le résultat : mêmes valeurs', q.inner_text('#val-impacts') == '5' and q.inner_text('#val-groupement') == aff, obtenu=f'{q.inner_text("#val-impacts")} ; {q.inner_text("#val-groupement").strip()}')
                # Indiquer son arme : réglage en clics.
                t.toucher('#btn-arme'); q.wait_for_selector('#arme-distance'); q.fill('#arme-distance', '0'); t.toucher('.feuille button[type="submit"]')
                refus = q.inner_text('#arme-distance-erreur')
                q.fill('#arme-distance', '25'); t.toucher('.feuille button[type="submit"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_selector('#arme-serie')
                regl = q.inner_text('#reglage').replace('\n', ' / ')
                C.note('G112', '« Indiquer mon arme » : distance 0 refusée avec la consigne, 25 m acceptés, réglage en clics affiché', 'entre 1 et 1000' in refus and 'clic' in regl, obtenu=f'refus : « {refus} » ; réglage : {regl[:200]}')
                q.go_back(); q.wait_for_timeout(900)
                v = coherent(t, 'G113', 'Retour arrière depuis le résultat : accueil, aucun tir relancé')
                C.note('G114', 'Accueil : « Dernière série » et arme rappelée', q.query_selector('[data-serie]') is not None and q.query_selector('#arme-en-cours') is not None, obtenu=(q.inner_text('#arme-en-cours') if q.query_selector('#arme-en-cours') else 'pas d\'arme rappelée'))
                # Quitter une série en cours.
                t.essai_pret(); t.tirer(2)
                t.toucher('#btn-quitter'); q.wait_for_selector('.feuille')
                choix = [b.inner_text() for b in q.query_selector_all('.feuille button')]
                t.toucher('.feuille [data-action="continuer"]'); q.wait_for_selector('.voile', state='detached')
                encore = t.etat()['tir'] is not None and len(t.etat()['tir']['impacts']) == 2
                t.toucher('#btn-quitter'); t.toucher('.feuille [data-action="jeter"]'); t.titre('Tir')
                q.wait_for_timeout(500)
                C.note('G115', 'Quitter avec 2 impacts : trois choix ; « Continuer » garde la série ; « Quitter sans garder » ramène à l\'accueil sans série interrompue', len(choix) == 3 and encore and not q.query_selector('#brouillon'), obtenu=f'choix : {choix} ; série continuée : {encore} ; série interrompue proposée : {q.query_selector("#brouillon") is not None}')
                # Terminer sans impact.
                t.essai_pret(); t.toucher('#btn-terminer'); t.titre('Tir')
                C.note('G116', '« Terminer » sans impact : rien n\'est gardé, l\'appli le dit', 'Aucun impact' in (q.inner_text('.message') if q.query_selector('.message') else ''), obtenu=q.inner_text('.message') if q.query_selector('.message') else 'pas de message')
                # Série interrompue : reprise, puis effacée.
                t.essai_pret(); t.tirer(3); q.wait_for_timeout(500)
                q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_selector('#brouillon')
                txt = q.inner_text('#brouillon'); sans_bouton = not q.query_selector('#btn-essai') and not q.query_selector('#btn-direct')
                t.aller('#/essai'); q.wait_for_timeout(1200)
                bloque = q.evaluate('location.hash') == '#/tir' and t.etat()['tir'] is None
                t.toucher('#btn-brouillon-voir'); q.wait_for_selector('#val-impacts')
                C.note('G117', 'Page rechargée en plein tir : 3 impacts proposés, pas de nouveau tir possible (ni bouton ni adresse), « Garder » ouvre un résultat à 3 impacts', '3 impacts' in txt and sans_bouton and bloque and q.inner_text('#val-impacts') == '3',
                       obtenu=f'« {txt.replace(chr(10), " / ")[:90]} » ; boutons de tir absents : {sans_bouton} ; adresse #/essai bloquée : {bloque} ; résultat : {q.inner_text("#val-impacts")} impacts')
                t.toucher('#btn-nouvelle'); q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000); t.tirer(2); q.wait_for_timeout(500)
                q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_selector('#brouillon')
                t.toucher('#btn-brouillon-effacer'); q.wait_for_selector('#btn-essai')
                t.toucher('nav a[href="#/progression"]'); t.titre('Progression')
                n = len(q.query_selector_all('#liste-series [data-serie]'))
                C.note('G118', 'Série interrompue effacée : elle n\'est pas dans Progression (2 séries gardées jusqu\'ici)', n == 2, obtenu=f'{n} séries dans Progression')
                coherent(t, 'G119', 'Progression : cohérente, ne déborde pas')
                t.toucher('#liste-series [data-serie]'); q.wait_for_selector('#val-impacts')
                t.toucher('#btn-supprimer'); q.wait_for_selector('.feuille'); t.toucher('.feuille [data-action="fermer"]'); q.wait_for_selector('.voile', state='detached')
                reste_la = q.query_selector('#val-impacts') is not None
                t.toucher('#btn-supprimer'); t.toucher('.feuille [data-action="supprimer"]'); t.titre('Progression')
                n = len(q.query_selector_all('#liste-series [data-serie]'))
                q.go_back(); q.wait_for_timeout(900); v = t.vue()
                C.note('G120', 'Supprimer une série : « Garder la série » ne supprime rien, « Supprimer » l\'efface ; le retour arrière ne rouvre pas la série supprimée', reste_la and n == 1 and v['titre'] != 'Résultat', obtenu=f'gardée après refus : {reste_la} ; séries restantes : {n} ; après retour : écran « {v["titre"]} », adresse {v["hash"]}')
                C.note('G121', 'Aucune erreur dans la console, aucune requête hors de l\'appli sur ce parcours', not t.erreurs and not dehors, obtenu=('; '.join(t.erreurs[:3]) or 'aucune erreur') + ' ; ' + (', '.join(dehors[:3]) or 'aucune requête dehors'))
                t.fermer()
            proteger(C, 'G1', 'tir simulé et séries', sc)

        # --- G2 : Matériel (lot, arme, séance), photo jusqu'au résultat, stock -----------------------------------
        if veut('G2'):
            def sc():
                t = Tel(nav, retards=False); q = t.ouvrir(); t.choisir('c50')
                t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel')
                t.toucher('#btn-lot-ajouter'); t.toucher('.feuille button[type="submit"]')
                e1 = q.inner_text('.feuille .champ[data-erreur] .erreur') if q.query_selector('.feuille .champ[data-erreur] .erreur') else (q.inner_text('.feuille .erreur:not([hidden])') if q.query_selector('.feuille .erreur:not([hidden])') else '')
                q.fill('#lot-nom', 'Lot du testeur'); q.fill('#lot-stock', 'beaucoup'); t.toucher('.feuille button[type="submit"]')
                e2 = ' / '.join(x.inner_text() for x in q.query_selector_all('.feuille .erreur:not([hidden])'))
                q.fill('#lot-stock', '12'); q.fill('#lot-seuil', '10'); t.toucher('.feuille button[type="submit"]'); q.wait_for_selector('.voile', state='detached')
                C.note('G201', 'Lot de munitions : nom vide et stock illisible refusés avec la consigne, lot créé', 'nom' in e1.lower() and 'entier' in e2 and q.query_selector('[data-lot]') is not None, obtenu=f'« {e1} » ; « {e2} » ; lot : {q.inner_text("[data-lot]").replace(chr(10), " / ") if q.query_selector("[data-lot]") else "absent"}')
                creer_arme(t, 'Pistolet du testeur', 'Lot du testeur')
                defaut = 'Par défaut' in q.inner_text('[data-arme]')
                t.toucher('#btn-seance-ajouter'); q.wait_for_selector('#seance-date'); q.fill('#seance-lieu', 'Stand'); q.check('#seance-controlee'); t.toucher('.feuille button[type="submit"]'); q.wait_for_selector('.voile', state='detached')
                seance = q.query_selector('[data-seance]') is not None
                resume = q.inner_text('#carnet-resume').replace('\n', ' / ')
                C.note('G202', 'Arme créée (par défaut d\'office), séance contrôlée ajoutée au carnet, résumé mis à jour', defaut and seance and '1 séance' in resume, obtenu=f'arme par défaut : {defaut} ; séance : {seance} ; carnet : {resume[:160]}')
                coherent(t, 'G203', 'Matériel : cohérent, ne déborde pas')
                q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); t.titre('Matériel')
                C.note('G204', 'Rechargement sur Matériel : arme, lot et séance toujours là', bool(q.query_selector('[data-arme]') and q.query_selector('[data-lot]') and q.query_selector('[data-seance]')), obtenu=f'arme {bool(q.query_selector("[data-arme]"))}, lot {bool(q.query_selector("[data-lot]"))}, séance {bool(q.query_selector("[data-seance]"))}')
                t.toucher('nav a[href="#/tir"]'); t.titre('Tir')
                C.note('G205', 'Accueil : l\'arme par défaut est rappelée', 'Pistolet du testeur' in (q.inner_text('#arme-en-cours') if q.query_selector('#arme-en-cours') else ''), obtenu=q.inner_text('#arme-en-cours') if q.query_selector('#arme-en-cours') else 'absent')
                # Tir simulé : le stock ne bouge pas.
                t.essai_pret(); t.tirer(2); t.toucher('#btn-terminer'); q.wait_for_selector('#val-impacts')
                sans_mun = q.query_selector('#stock-serie') is None
                # Photo jusqu'au résultat.
                t.aller('#/photo'); q.wait_for_selector('#btn-photo-choisir')
                q.set_input_files('#photo-fichier', str(PHOTOS / 'pas-une-photo.jpg')); q.wait_for_selector('#photo-etat.erreur', timeout=20000)
                refus = q.inner_text('#photo-etat')
                q.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg')); q.wait_for_selector('#photo-toile', timeout=60000)
                n0 = len(t.etat()['photo']['impacts'])
                b = q.eval_on_selector('#photo-vue', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width]; }')
                for fx, fy in [(0.30, 0.30), (0.70, 0.35), (0.45, 0.72)]:
                    q.wait_for_timeout(450); q.touchscreen.tap(b[0] + b[2] * fx, b[1] + b[2] * fy)
                q.wait_for_timeout(200); n1 = len(t.etat()['photo']['impacts'])
                t.toucher('#btn-photo-annuler'); q.wait_for_timeout(200); n2 = len(t.etat()['photo']['impacts'])
                C.note('G206', 'Photo : fichier illisible refusé avec la consigne ; photo de synthèse analysée ; 3 impacts ajoutés du doigt ; « Annuler » en retire un', bool(refus) and n1 == n0 + 3 and n2 == n1 - 1,
                       obtenu=f'refus : « {refus[:90]} » ; {n0} impacts proposés (7 trous sur la photo de synthèse, 6 dans le noir) ; {n1} après 3 touchers ; {n2} après « Annuler »', preuve=t.capture('G206'))
                coherent(t, 'G207', 'Écran de correction de la photo : cohérent, ne déborde pas')
                for _ in range(2): t.toucher('#btn-coups-plus')
                coups = q.input_value('#photo-coups')
                t.toucher('#btn-photo-valider'); q.wait_for_selector('#val-impacts', timeout=20000)
                stock = q.inner_text('#stock-serie') if q.query_selector('#stock-serie') else ''
                C.note('G208', 'Photo validée : résultat « d\'après une photo », coups annoncés gardés, cartouches sorties du lot (pas pour le tir simulé)', sans_mun and coups in stock and 'photo' in q.inner_text('#date-serie') and q.query_selector('#photo-serie img') is not None,
                       obtenu=f'tir simulé sans ligne de munitions : {sans_mun} ; coups annoncés : {coups} ; « {stock[:120]} » ; date : « {q.inner_text("#date-serie")} »')
                attendu_stock = 12 - int(coups)
                t.toucher('#btn-date'); q.wait_for_selector('#serie-date'); q.fill('#serie-date', '2026-12-20'); t.toucher('.feuille button[type="submit"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(400)
                date = q.inner_text('#date-serie')
                t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel')
                lot = q.inner_text('[data-lot]').replace('\n', ' / ')
                C.note('G209', 'Date du tir corrigée (20 décembre) ; Matériel : stock du lot baissé du nombre de coups, alerte de stock bas', '20 déc' in date and f'{attendu_stock} cartouche' in lot and 'bas' in lot.lower(), obtenu=f'date : « {date} » ; lot : {lot}')
                t.toucher('nav a[href="#/progression"]'); t.titre('Progression')
                lignes = [x.inner_text().replace('\n', ' / ') for x in q.query_selector_all('#liste-series [data-serie]')]
                C.note('G210', 'Progression : 2 séries, étiquettes « Photo » et « Tir simulé »', len(lignes) == 2 and any('Photo' in l for l in lignes) and any('Tir simulé' in l for l in lignes), obtenu=' || '.join(lignes))
                # Arme : modification, seconde arme, changement d'arme par défaut depuis l'accueil, suppression en deux temps.
                creer_arme(t, 'Carabine du testeur', None)
                t.toucher('nav a[href="#/tir"]'); t.titre('Tir')
                t.toucher('#btn-changer-arme'); q.wait_for_selector('.feuille'); t.toucher('.feuille [data-action^="fiche:"]:not([aria-pressed])'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(400)
                arme = q.inner_text('#arme-en-cours')
                t.toucher('nav a[href="#/materiel"]'); t.titre('Matériel')
                t.toucher('[data-seance]'); q.wait_for_selector('.feuille [data-action="supprimer"]'); t.toucher('.feuille [data-action="supprimer"]'); q.wait_for_timeout(100)
                arme_la = q.query_selector('.feuille') is not None
                q.wait_for_timeout(400); t.toucher('.feuille [data-action="supprimer"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_timeout(300)
                C.note('G211', '« Changer d\'arme » depuis l\'accueil ; séance supprimée en deux touchers posés (le premier demande confirmation)', 'Carabine du testeur' in arme and arme_la and q.query_selector('[data-seance]') is None, obtenu=f'{arme} ; confirmation demandée : {arme_la} ; séance restante : {q.query_selector("[data-seance]") is not None}')
                C.note('G212', 'Aucune erreur dans la console sur ce parcours', not t.erreurs, obtenu='; '.join(t.erreurs[:3]) or 'aucune')
                t.fermer()
            proteger(C, 'G2', 'matériel et photo', sc)

        # --- G3 : Minuteur : épreuve 830 jusqu'au match gardé, programme libre, sons -----------------------------
        if veut('G3'):
            def sc():
                t = Tel(nav, retards=False); t.page.clock.install(); q = t.ouvrir(); t.choisir('c50')
                t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur')
                eps = [x.get_attribute('data-epreuve') for x in q.query_selector_all('[data-epreuve]')]
                coherent(t, 'G301', 'Minuteur : liste cohérente, ne déborde pas')
                t.toucher('[data-epreuve="830"]'); q.wait_for_selector('#epreuve-deroule')
                source = q.inner_text('#epreuve-source')
                t.toucher('.feuille [data-action="demarrer"]'); q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'")
                m = minuteur(t); fond0 = q.evaluate("getComputedStyle(document.getElementById('minuteur-cours')).backgroundColor")
                C.note('G302', 'Épreuves 830, 832, 821 proposées ; la 830 démarre par la préparation (5 minutes), tir interdit, à sa propre adresse', eps == ['830', '832', '821'] and m['tir'] is False and 290000 < m['reste_ms'] <= 300000 and q.evaluate('location.hash') == '#/minuteur/cours',
                       obtenu=f'épreuves {eps} ; {m["mot"]}, reste {m["reste_ms"] / 1000:.0f} s ; adresse {q.evaluate("location.hash")} ; source : {source[:110]}')
                vus, verts = [m['mot']], []
                passer(t, 'CHARGEZ'); passer(t, 'TIREZ')
                m = minuteur(t); fond1 = q.evaluate("getComputedStyle(document.getElementById('minuteur-cours')).backgroundColor")
                C.note('G303', '« Passer cette attente » deux fois : « tirez », écran d\'une autre couleur que la préparation, tir permis, 3 minutes', m['tir'] is True and fond1 != fond0 and 170000 < m['reste_ms'] <= 180000, obtenu=f'{m["mot"]}, tir permis : {m["tir"]}, reste {m["reste_ms"] / 1000:.0f} s ; fond {fond0} puis {fond1}')
                t.toucher('#btn-min-pause'); q.wait_for_timeout(300); r1 = minuteur(t)['reste_ms']; q.clock.fast_forward(5000); q.wait_for_timeout(300); r2 = minuteur(t)['reste_ms']
                t.toucher('#btn-min-reprendre'); q.wait_for_timeout(300)
                C.note('G304', 'Pause : le temps ne descend plus (5 s passées), « Reprendre » repart', minuteur(t)['pause'] is False and abs(r1 - r2) < 50, obtenu=f'reste {r1:.0f} ms puis {r2:.0f} ms en pause')
                jusqua(t, 'STOP'); m = minuteur(t)
                C.note('G305', 'Fin des essais : « stop », 5 coups comptés, attente du tireur', m['coups'] == 5 and m['attente'] == 'suite', obtenu=f'{m["mot"]}, {m["coups"]} coups, attente {m["attente"]}')
                q.wait_for_timeout(420); t.toucher('#btn-min-suite'); q.wait_for_function("window.tir.etat().minuteur.mot === 'CHARGEZ'")
                passer(t, 'TIREZ'); jusqua(t, 'STOP'); q.wait_for_timeout(420); t.toucher('#btn-min-suite'); q.wait_for_function("window.tir.etat().minuteur.mot === 'CHARGEZ'")
                gongs_total = 0
                for serie in range(4):
                    passer(t, 'ATTENTION'); jusqua(t, 'TIREZ'); dur = minuteur(t)['reste_ms']; jusqua(t, 'STOP')
                    q.wait_for_selector('#gongs'); q.wait_for_timeout(450)
                    for g in range(serie + 1):
                        t.toucher(f'[data-gong="{g}"]'); gongs_total += 1
                    q.wait_for_timeout(100); lib = q.inner_text('#btn-gongs-valider')
                    t.toucher('#btn-gongs-valider'); q.wait_for_selector('#gongs-notes'); q.wait_for_timeout(450)
                    if serie == 0:
                        C.note('G306', 'Première série sur gongs : « attention » 7 s puis « tirez » 20 s ; 1 gong touché, « Valider : 1 gong, 5 points »', 18000 < dur <= 20000 and '1 gong' in lib and '5 point' in lib, obtenu=f'tirez : {dur / 1000:.1f} s ; bouton « {lib} » ; « {q.inner_text("#gongs-notes")} »')
                    if serie < 3:
                        t.toucher('#btn-min-suite'); q.wait_for_function("window.tir.etat().minuteur.mot === 'CHARGEZ'")
                m = minuteur(t)
                t.toucher('#btn-min-suite'); t.titre('Résultat du match')
                sons = t.etat()['sons']   # relevé avant tout rechargement : le journal des sons ne vit que dans la page
                total = q.inner_text('#match-total'); detail = q.inner_text('#match-detail')
                C.note('G307', 'Épreuve déroulée en entier : 35 coups (5 + 10 + 4 × 5), 4 séries sur gongs ; résultat : 10 gongs, 50 points sur 200', m['coups'] == 35 and total.startswith(f'{gongs_total * 5} sur 200'), obtenu=f'{m["coups"]} coups ; « {total} » ; « {detail} »', preuve=t.capture('G307'))
                coherent(t, 'G308', 'Résultat du match : ne déborde pas, adresse du plein écran', feuille=None)
                q.fill('#match-precision', '87'); q.wait_for_timeout(200)
                t.toucher('#btn-match-garder'); t.titre('Minuteur')
                ann = q.inner_text('#minuteur-annonce') if q.query_selector('#minuteur-annonce') else ''
                lm = [x.inner_text().replace('\n', ' / ') for x in q.query_selector_all('#liste-matchs [data-match]')]
                C.note('G309', '« Garder ce match » avec 87 points de précision : 137 sur 200, match dans « Mes matchs »', '137 sur 200' in ann and len(lm) == 1 and '137' in lm[0], obtenu=f'annonce : « {ann} » ; matchs : {lm}')
                q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); t.titre('Minuteur')
                lm = [x.inner_text().replace('\n', ' / ') for x in q.query_selector_all('#liste-matchs [data-match]')]
                C.note('G310', 'Rechargement : le match est toujours là, aucun match « pas fini »', len(lm) == 1 and not q.query_selector('#match-interrompu'), obtenu=f'{lm}')
                # Programme libre.
                t.toucher('#btn-programme-ajouter'); q.wait_for_selector('#prog-nom'); t.toucher('.feuille button[type="submit"]'); q.wait_for_timeout(300)
                err = ' / '.join(x.inner_text() for x in q.query_selector_all('.feuille .erreur:not([hidden])'))
                q.fill('#prog-nom', 'Programme du testeur'); q.fill('#ph-duree-0', '3'); q.fill('#ph-duree-1', '2'); q.fill('#prog-tours', '2'); q.select_option('#prog-depart', 'aucun')
                t.toucher('.feuille button[type="submit"]'); q.wait_for_selector('.voile', state='detached'); q.wait_for_selector('[data-programme]')
                t.toucher('[data-programme]'); q.wait_for_selector('#programme-deroule'); t.toucher('.feuille [data-action="demarrer"]')
                q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.type === 'libre'")
                mots = []
                for _ in range(60):
                    m = minuteur(t)
                    if not m: break
                    if not mots or mots[-1] != m['mot']: mots.append(m['mot'])
                    if m['mot'] == 'TERMINÉ': break
                    q.wait_for_timeout(250)
                C.note('G311', 'Programme libre : nom vide refusé ; 2 tours de « Tir » 3 s et « Repos » 2 s se déroulent seuls jusqu\'à « terminé »', bool(err) and mots == ['TIR', 'REPOS', 'TIR', 'REPOS', 'TERMINÉ'], obtenu=f'refus : « {err} » ; étapes vues : {mots}')
                q.wait_for_timeout(420); t.toucher('#btn-min-fermer'); t.titre('Minuteur')
                t.toucher('[data-programme]'); t.toucher('.feuille [data-action="demarrer"]'); q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.type === 'libre'")
                q.wait_for_timeout(420); t.toucher('#btn-min-arreter'); q.wait_for_timeout(120); arme = minuteur(t) is not None and minuteur(t)['arret']
                q.wait_for_timeout(400); t.toucher('#btn-min-arreter'); t.titre('Minuteur')
                ann = q.inner_text('#minuteur-annonce') if q.query_selector('#minuteur-annonce') else ''
                C.note('G312', '« Arrêter » en deux touchers posés : le premier arme, le second arrête ; retour à la liste avec « Minuteur arrêté. »', arme and 'arrêté' in ann and q.evaluate('location.hash') == '#/minuteur', obtenu=f'armé : {arme} ; annonce : « {ann} » ; adresse {q.evaluate("location.hash")}')
                # Retour arrière pendant un minuteur : la liste, pas l'écran d'avant.
                t.toucher('[data-programme]'); t.toucher('.feuille [data-action="demarrer"]'); q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.type === 'libre'")
                q.go_back(); q.wait_for_timeout(900); v = coherent(t, 'G313', 'Retour arrière pendant un programme : liste du minuteur, plus rien ne tourne')
                # Sons.
                t.toucher('#btn-sons'); q.wait_for_selector('#son-tirez'); q.select_option('#son-tirez', 'triple-bip'); q.wait_for_timeout(300)
                t.toucher('.feuille [data-action="ecouter:tirez"]'); q.wait_for_timeout(300)
                wav = PHOTOS / 'bip-testeur.wav'
                with wave.open(str(wav), 'w') as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
                    w.writeframes(b''.join(struct.pack('<h', int(12000 * math.sin(2 * math.pi * 660 * i / 8000))) for i in range(2400)))
                q.set_input_files('#son-fichier', str(wav))
                try: q.wait_for_selector('#liste-sons', timeout=8000); importe = q.inner_text('#liste-sons').replace('\n', ' / ')
                except Exception: importe = ''
                q.keyboard.press('Escape'); q.wait_for_selector('.voile', state='detached')
                q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); t.titre('Minuteur'); t.toucher('#btn-sons'); q.wait_for_selector('#son-tirez')
                garde = q.input_value('#son-tirez'); encore = q.query_selector('#liste-sons') is not None
                journal = t.etat()['sons']
                C.note('G314', 'Sons : « Trois bips » choisi pour « tirez » et gardé après rechargement ; un fichier son importé est listé et gardé', garde == 'triple-bip' and 'bip-testeur' in importe and encore, obtenu=f'son de « tirez » après rechargement : {garde} ; importé : « {importe} » ; encore là : {encore}')
                demandes = [(x['son'], x['ok'], x['pourquoi']) for x in sons]
                C.note('G315', 'Pendant l\'épreuve, un son a été demandé à chaque commandement : au moins 23 demandes pour 23 étapes (entendre le son se vérifie sur le téléphone)', len(demandes) >= 23, obtenu=f'{len(demandes)} demandes ; refusées : {sum(1 for d in demandes if not d[1])} ({sorted(set(d[2] for d in demandes if not d[1]))}) ; exemples : {demandes[:4]}')
                C.note('G316', 'Aucune erreur dans la console sur ce parcours', not t.erreurs, obtenu='; '.join(t.erreurs[:3]) or 'aucune')
                t.fermer()
            proteger(C, 'G3', 'minuteur', sc)

        # --- G4 : retour arrière et rechargement à chaque étape, onglets ----------------------------------------
        if veut('G4'):
            def sc():
                t = Tel(nav, retards=False); q = t.ouvrir(); t.choisir('c50')
                chemin = ['#/progression', '#/materiel', '#/minuteur', '#/tir', '#/photo', '#/cible', '#/materiel']
                for h in chemin:
                    if h in ('#/photo', '#/cible'): t.aller(h)
                    else: t.toucher(f'nav a[href="{h}"]')
                    q.wait_for_timeout(700)
                    coherent(t, f'G4a-{h[2:]}', f'Onglet ou adresse {h} : écran cohérent')
                    q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_timeout(700)
                    coherent(t, f'G4b-{h[2:]}', f'Rechargement sur {h} : même écran')
                for k, h in enumerate(reversed(chemin[:-1])):
                    q.go_back(); q.wait_for_timeout(800)
                    v = t.vue()
                    a = anomalies(v)
                    C.note(f'G4c-{k + 1}', f'Retour arrière n° {k + 1} : écran {h}', not a and v['hash'] == h, obtenu=f'écran « {v["titre"]} », adresse {v["hash"]}' + (' ; ' + ' ; '.join(a) if a else ''))
                q.go_forward(); q.wait_for_timeout(800)
                coherent(t, 'G4d', 'Suivant après retour : écran cohérent')
                C.note('G4e', 'Aucune erreur dans la console sur ce parcours', not t.erreurs, obtenu='; '.join(t.erreurs[:3]) or 'aucune')
                t.fermer()
            proteger(C, 'G4', 'retour et rechargement', sc)

        # --- G5 : sans réseau ------------------------------------------------------------------------------------
        if veut('G5'):
            def sc():
                ctx = nav.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR')   # service worker permis
                q = ctx.new_page(); erreurs = []
                q.on('pageerror', lambda e: erreurs.append(str(e)))
                q.goto(BASE + '?graine=7'); q.wait_for_function('window.tir && window.tir.etat().route')
                q.wait_for_function("navigator.serviceWorker.controller !== null || navigator.serviceWorker.ready.then(() => true)", timeout=15000)
                q.wait_for_timeout(4000)
                caches = q.evaluate("caches.keys().then(async (k) => Promise.all(k.map(async (n) => [n, (await (await caches.open(n)).keys()).length])))")
                q.wait_for_selector('[data-cible="c50"]'); q.wait_for_function("!document.querySelector('.sourd')"); q.tap('[data-cible="c50"]'); q.wait_for_selector('#btn-changer-cible')
                ctx.set_offline(True)
                q.reload(); q.wait_for_function('window.tir && window.tir.etat().route', timeout=15000)
                version = q.inner_text('#version')
                q.wait_for_function("!document.querySelector('.sourd')"); q.tap('#btn-essai'); q.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000)
                for i in range(2):
                    q.wait_for_function("(() => { const b = document.querySelector('#btn-coup'); return b && !b.disabled && b.getAttribute('aria-disabled') !== 'true'; })()"); q.wait_for_function("!document.querySelector('.sourd')"); q.tap('#btn-coup')
                    q.wait_for_function(f'window.tir.etat().tir.impacts.length === {i + 1}', timeout=9000)
                q.tap('#btn-terminer'); q.wait_for_selector('#val-impacts')
                n = q.inner_text('#val-impacts')
                q.wait_for_function("!document.querySelector('.sourd')"); q.tap('nav a[href="#/minuteur"]')
                try: q.wait_for_selector('#liste-epreuves', timeout=6000); minut = True
                except Exception: minut = False
                C.note('G501', 'Sans réseau, après une première visite : l\'appli se recharge, une série simulée va jusqu\'au résultat, le minuteur s\'ouvre (règlement gardé)', '1.0 bêta 6' in version and n == '2' and minut and not erreurs,
                       obtenu=f'caches : {caches} ; version affichée hors ligne : « {version} » ; résultat : {n} impacts ; minuteur ouvert : {minut} ; erreurs : {erreurs[:2] or "aucune"}',
                       etapes='contexte neuf, service worker permis ; ouvrir l\'appli ; attendre 4 s ; choisir la C50 ; couper le réseau du navigateur ; recharger ; tir simulé de 2 tirs ; onglet Minuteur')
                ctx.close()
            proteger(C, 'G5', 'sans réseau', sc)
        nav.close()
    C.ecrire()


if __name__ == '__main__':
    main()
