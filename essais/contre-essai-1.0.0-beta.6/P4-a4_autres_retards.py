#!/usr/bin/env python3
# Troisième contrôle : copie du script du premier passage ; la bibliothèque P2-nav.py donne aux sorties un nom en « P3- ».
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P4-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
"""A4 : autres retards. Photo lente, actions qui enregistrent lentement puis changent d'écran, défilement et tiers de seconde
« sourd » d'un écran périmé, rechargement et adresse tapée, réseau lent ou coupé pour le règlement du TAR.
Usage : python3 a4_autres_retards.py [parties]"""
import sys, json, time
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, anomalies, proteger, PHOTOS, BASE
from a1_ecran_en_retard import creer_lot, creer_arme, serie_photo, serie_simulee

C = Carnet('A4-autres-retards')
SEUL = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
veut = lambda r: SEUL is None or r in SEUL


def neuve(nav, cible='c50', **o):
    t = Tel(nav, **o); t.ouvrir()
    if cible: t.choisir(cible)
    t.marque = len(t.erreurs)
    return t


def bilan(t, ident, quoi, hash_attendu, attente=2600, feuille=None, titre_photo=('Photo',), etapes=None, plus=None):
    q = t.page; q.wait_for_timeout(attente)
    v = t.vue(); a = anomalies(v, titre_photo=titre_photo, feuille_attendue=feuille)
    if v['hash'] != hash_attendu: a.insert(0, f'adresse {v["hash"]} au lieu de {hash_attendu}')
    neuves = [x for x in t.erreurs[t.marque:] if not (getattr(t, 'coupure', False) and 'Failed to load resource' in x)]
    if neuves: a.append(f'{len(neuves)} erreur(s) dans la console : {neuves[0][:160]}')
    if plus: a += plus(v) or []
    C.note(ident, quoi, not a, obtenu=f'écran « {v["titre"]} », adresse {v["hash"]}' if not a else ' ; '.join(a), attendu=f'écran de l\'adresse {hash_attendu}, seul', etapes=etapes, preuve=t.capture(ident) if a else None)
    return v


def retenir(q, motif='**/donnees/epreuves-tar.json'):
    """Retient les réponses du réseau pour ce fichier : le testeur les relâche (ou les coupe) quand il le décide."""
    retenues = []
    q.route(motif, lambda r: retenues.append(r))
    return retenues


def relacher(retenues, couper=False):
    for r in list(retenues):
        try: r.abort() if couper else r.continue_()
        except Exception: pass
    retenues.clear()


def series(t):
    return t.page.evaluate("""() => new Promise((ok) => { const o = indexedDB.open('tir'); o.onsuccess = () => { const b = o.result, tr = b.transaction(['series', 'reglages']); const r = tr.objectStore('series').getAll(), g = tr.objectStore('reglages').get('brouillon');
      tr.addEventListener('complete', () => ok({ series: r.result.map((s) => ({ id: s.id, n: s.nb_impacts, mode: s.mode, simule: s.simule })), brouillon: g.result ? g.result.valeur.impacts.length : null })); }; })""")


def main():
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch()

        # --- Photo ------------------------------------------------------------------------------------------
        if veut('P'):
            def sc():
                t = neuve(nav); q = t.page
                t.toucher('#btn-photo'); q.wait_for_selector('#btn-photo-choisir')
                q.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg')); q.wait_for_selector('#photo-toile', timeout=60000)
                bilan(t, 'P01', 'Témoin sans retard : photo choisie, l\'écran de correction s\'ouvre', '#/photo', attente=500, titre_photo=('Vérifie les impacts',))
                t.toucher('#btn-photo-autre'); q.wait_for_selector('#btn-photo-choisir')
                for ident, geste, attendu in (('P02', 'onglet Progression', '#/progression'), ('P03', 'bouton retour du navigateur', '#/tir'), ('P04', 'adresse #/materiel tapée', '#/materiel')):
                    t.vite(); t.aller('#/tir'); t.titre('Tir'); t.toucher('#btn-photo'); q.wait_for_selector('#btn-photo-choisir'); t.marque = len(t.erreurs)
                    t.lent(photo=1500); q.wait_for_function("!document.querySelector('.sourd')")
                    q.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg')); q.wait_for_timeout(200)
                    if geste.startswith('onglet'): t.brut('nav a[href="#/progression"]')
                    elif geste.startswith('bouton'): q.go_back()
                    else: t.aller('#/materiel')
                    bilan(t, ident, f'La photo met 1,5 s à se lire ; {geste} 0,2 s après le choix : pas d\'écran de correction par-dessus', attendu,
                          etapes=f'accueil ; « Analyser une photo » ; attendre la fin du tiers de seconde sourd ; lecture de la photo retardée de 1,5 s ; choisir la photo ; 0,2 s : {geste} ; attendre 2,6 s')
                # Aller, retour, aller : l'écran Photo neuf doit obéir.
                t.vite(); t.aller('#/tir'); t.titre('Tir'); t.toucher('#btn-photo'); q.wait_for_selector('#btn-photo-choisir'); t.marque = len(t.erreurs)
                t.lent(photo=1500); q.wait_for_function("!document.querySelector('.sourd')")
                q.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg')); q.wait_for_timeout(150)
                t.brut('#btn-photo-retour'); q.wait_for_selector('#btn-photo'); t.toucher('#btn-photo'); q.wait_for_selector('#btn-photo-choisir')
                v = bilan(t, 'P05', 'Photo lente : choisie, « Retour », puis « Analyser une photo » de nouveau : l\'écran Photo neuf, sans analyse fantôme', '#/photo',
                          etapes='photo lente ; choisir ; 0,15 s : « Retour » ; dès l\'accueil : « Analyser une photo » ; attendre 2,6 s',
                          plus=lambda v: ([] if not q.query_selector('#photo-toile') else ['l\'écran de correction de la photo abandonnée est apparu']) + ([] if q.get_attribute('#btn-photo-choisir', 'aria-disabled') != 'true' else ['bouton « Choisir » resté occupé']))
                t.vite(); q.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg'))
                try: q.wait_for_selector('#photo-toile', timeout=30000); ok = True
                except Exception: ok = False
                C.note('P06', 'Suite : sur cet écran Photo, choisir une photo marche (bouton avec effet après un retard)', ok, obtenu='écran de correction ouvert' if ok else 'rien ne se passe')
                # Fichier illisible, lent, puis départ : pas de message d'erreur sur l'écran suivant.
                t.aller('#/tir'); t.titre('Tir'); t.toucher('#btn-photo')
                q.wait_for_selector('#btn-photo-autre, #btn-photo-choisir')
                if q.query_selector('#btn-photo-autre'): t.toucher('#btn-photo-autre')
                q.wait_for_selector('#btn-photo-choisir'); t.marque = len(t.erreurs)
                t.lent(photo=1000); q.wait_for_function("!document.querySelector('.sourd')")
                q.set_input_files('#photo-fichier', str(PHOTOS / 'pas-une-photo.jpg')); q.wait_for_timeout(150); t.brut('nav a[href="#/minuteur"]')
                bilan(t, 'P07', 'Fichier illisible, lecture lente (1 s), puis onglet Minuteur : pas de message d\'erreur de photo sur le minuteur', '#/minuteur',
                      etapes='« Analyser une photo » ; lecture retardée de 1 s ; choisir un fichier qui n\'est pas une image ; 0,15 s : onglet Minuteur ; attendre 2,6 s',
                      plus=lambda v: [f'message affiché : « {v["erreur"]} »'] if v['erreur'] else [])
                t.fermer()
            proteger(C, 'P', 'photo lente', sc)

        # --- Actions qui enregistrent lentement, puis changent d'écran ------------------------------------------
        if veut('X'):
            def sc():
                t = neuve(nav); q = t.page
                t.essai_pret(); t.tirer(2)
                t.lent(ecritures=900)
                t.toucher('#btn-terminer'); q.wait_for_timeout(200); q.go_back()
                v = bilan(t, 'X01', 'Tir simulé, 2 impacts : « Terminer » (écriture lente, 0,9 s), puis retour 0,2 s après : l\'écran demandé en dernier (celui d\'avant le tir) reste', '#/tir',
                          etapes='page neuve, C50 ; « Essayer sans caméra » ; 2 tirs ; écritures retardées de 0,9 s ; « Terminer » ; 0,2 s : retour ; attendre 2,6 s')
                t.vite(); d = series(t)
                C.note('X01b', 'Suite : la série n\'est ni perdue ni gardée deux fois', (len(d['series']) == 1 and d['series'][0]['n'] == 2 and d['brouillon'] is None) or (len(d['series']) == 0 and d['brouillon'] == 2),
                       obtenu=f'séries gardées : {d["series"]} ; série interrompue en attente : {d["brouillon"]}', attendu='une série de 2 impacts gardée, ou une série interrompue de 2 impacts proposée')
                t.fermer()
            proteger(C, 'X01', 'terminer puis retour', sc)
            def sc():
                t = neuve(nav); q = t.page
                t.essai_pret(); t.tirer(2); q.wait_for_timeout(400)
                q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_selector('#btn-brouillon-voir'); t.marque = len(t.erreurs)
                t.lent(ecritures=900)
                t.toucher('#btn-brouillon-voir'); q.wait_for_timeout(200); t.brut('nav a[href="#/materiel"]')
                v = bilan(t, 'X02', 'Série interrompue : « Garder et voir le résultat » (écriture lente), puis onglet Matériel 0,2 s après : Matériel reste', '#/materiel',
                          etapes='tir simulé, 2 tirs, page rechargée ; écritures retardées de 0,9 s ; « Garder et voir le résultat » ; 0,2 s : onglet Matériel ; attendre 2,6 s')
                t.vite(); d = series(t)
                C.note('X02b', 'Suite : la série interrompue est gardée une fois, plus rien en attente', len(d['series']) == 1 and d['series'][0]['n'] == 2 and d['brouillon'] is None, obtenu=f'séries : {d["series"]} ; en attente : {d["brouillon"]}')
                t.fermer()
            proteger(C, 'X02', 'garder la série interrompue puis onglet', sc)
            def sc():
                t = neuve(nav); q = t.page
                t.toucher('#btn-changer-cible'); t.titre('Ta cible'); q.wait_for_function("!document.querySelector('.sourd')")
                t.lent(ecritures=900)
                t.brut('[data-cible="carabine-50m"]'); q.wait_for_timeout(200); t.brut('nav a[href="#/minuteur"]')
                bilan(t, 'X03', 'Choix d\'une cible (écriture lente), puis onglet Minuteur 0,2 s après : le minuteur reste', '#/minuteur',
                      etapes='accueil ; « Changer de cible » ; écritures retardées de 0,9 s ; toucher « Carabine 50 m » ; 0,2 s : onglet Minuteur ; attendre 2,6 s')
                C.note('X03b', 'Suite : la cible touchée est bien devenue la cible en cours', t.etat()['cible'] == 'carabine-50m', obtenu=f'cible : {t.etat()["cible"]}')
                t.fermer()
            proteger(C, 'X03', 'choix de cible puis onglet', sc)
            def sc():
                t = neuve(nav); q = t.page
                creer_lot(t); creer_arme(t)
                t.aller('#/photo'); q.wait_for_selector('#btn-photo-choisir')
                q.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg')); q.wait_for_selector('#photo-toile', timeout=60000); t.marque = len(t.erreurs)
                if not t.etat()['photo']['impacts']:
                    b = q.eval_on_selector('#photo-vue', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width]; }'); q.wait_for_timeout(450); q.touchscreen.tap(b[0] + b[2] * 0.4, b[1] + b[2] * 0.4)
                t.lent(ecritures=900)
                t.toucher('#btn-photo-valider'); q.wait_for_timeout(250); t.brut('nav a[href="#/materiel"]')
                v = bilan(t, 'X04', 'Photo : « Valider » (écriture lente), puis onglet Matériel 0,25 s après : Matériel reste', '#/materiel', attente=6000,
                          etapes='un lot, une arme ; photo analysée ; écritures retardées de 0,9 s (quatre écritures de suite) ; « Valider » ; 0,25 s : onglet Matériel ; attendre 6 s')
                t.vite(); d = series(t)
                C.note('X04b', 'Suite : la série d\'après photo est gardée une fois', len(d['series']) == 1, obtenu=f'séries : {d["series"]}')
                t.fermer()
            proteger(C, 'X04', 'valider la photo puis onglet', sc)

        # --- Défilement et tiers de seconde sourd déclenchés par un écran périmé --------------------------------
        if veut('S'):
            def sc():
                t = neuve(nav); q = t.page
                creer_lot(t); creer_arme(t); creer_arme(t, 'Carabine B', None)
                for i in range(4):   # de quoi faire défiler Matériel
                    creer_lot(t, f'Lot {i}', '50')
                t.aller('#/tir'); t.titre('Tir')
                retenues = retenir(q)
                t.marque = len(t.erreurs)
                t.toucher('nav a[href="#/minuteur"]'); q.wait_for_timeout(150); t.brut('nav a[href="#/materiel"]')
                t.titre('Matériel'); q.wait_for_timeout(450)
                q.evaluate('window.scrollTo(0, 320)'); q.wait_for_timeout(100)
                avant = t.vue()
                relacher(retenues)   # le règlement arrive maintenant : l'écran du minuteur, périmé, finit ses lectures
                q.wait_for_timeout(2000)
                v = t.vue()
                ok = abs(v['defilement'] - avant['defilement']) < 3 and v['nDefile'] == avant['nDefile'] and v['nVoiles'] == avant['nVoiles'] and v['titre'] == 'Matériel' and avant['defilement'] > 100
                C.note('S01', 'Règlement du TAR retenu par le réseau : Minuteur, puis Matériel ; Matériel affiché et défilé ; le règlement arrive alors : l\'écran périmé ne remonte pas la page et ne la rend pas sourde', ok,
                       obtenu=f'écran « {v["titre"]} » ; défilement {avant["defilement"]} puis {v["defilement"]} ; appels à scrollTo {avant["nDefile"]} puis {v["nDefile"]} ; voiles posés {avant["nVoiles"]} puis {v["nVoiles"]}',
                       attendu='défilement inchangé, aucun voile de plus', etapes='réponse du règlement retenue au niveau du réseau ; onglet Minuteur ; 0,15 s : onglet Matériel ; Matériel affiché : faire défiler de 320 points ; relâcher la réponse ; attendre 2 s')
                q.unroute('**/donnees/epreuves-tar.json')
                # Même chose avec le stockage : Progression lente, puis Matériel.
                t.vite(); t.aller('#/tir'); t.titre('Tir'); q.wait_for_function("!document.querySelector('.sourd')")
                t.lent(idb={'series': 1500})
                t.brut('nav a[href="#/progression"]'); q.wait_for_timeout(100); t.vite(); t.lent(idb={'series': 0}); t.brut('nav a[href="#/materiel"]')
                t.titre('Matériel', 8000); q.wait_for_timeout(450); q.evaluate('window.scrollTo(0, 320)'); q.wait_for_timeout(100)
                avant = t.vue(); q.wait_for_timeout(2600); v = t.vue()
                ok = abs(v['defilement'] - avant['defilement']) < 3 and v['nDefile'] == avant['nDefile'] and v['nVoiles'] == avant['nVoiles'] and v['titre'] == 'Matériel'
                C.note('S02', 'Même contrôle avec une lecture du stockage lente (Progression, 1,5 s), puis Matériel', ok,
                       obtenu=f'écran « {v["titre"]} » ; défilement {avant["defilement"]} puis {v["defilement"]} ; scrollTo {avant["nDefile"]} puis {v["nDefile"]} ; voiles {avant["nVoiles"]} puis {v["nVoiles"]}')
                t.fermer()
            proteger(C, 'S', 'défilement et voile', sc)

        # --- Adresse tapée, rechargement ---------------------------------------------------------------------
        if veut('L'):
            def sc():
                t = neuve(nav); q = t.page
                h_simu = serie_simulee(t)
                attendus = [('#/tir', '#/tir'), ('#/cible', '#/cible'), ('#/progression', '#/progression'), ('#/materiel', '#/materiel'), ('#/minuteur', '#/minuteur'), ('#/photo', '#/photo'), (h_simu, h_simu),
                            ('#/essai', '#/essai'), ('#/minuteur/cours', '#/minuteur'), ('#/nimporte/quoi', '#/tir'), ('#/serie/%E0%A4%A', '#/serie/%E0%A4%A'), ('#/serie/inconnue', '#/serie/inconnue')]
                for k, (route, attendu) in enumerate(attendus):
                    q.goto('about:blank'); q.goto(t.base + t.params + route); q.wait_for_function('window.tir && window.tir.etat().route')
                    t.marque = len(t.erreurs)
                    bilan(t, f'L{k + 1:02d}', f'Adresse {route} tapée dans une page neuve (appli rechargée)', attendu, attente=1500, etapes=f'ouvrir {route} dans une page vide')
                # Rechargement pendant une lecture lente, sur chaque écran.
                for k, route in enumerate(['#/tir', '#/progression', '#/materiel', '#/minuteur', h_simu, '#/essai']):
                    q.goto('about:blank'); q.goto(t.base + t.params + '#/cible'); q.wait_for_function('window.tir && window.tir.etat().route'); q.wait_for_timeout(400)
                    t.lent(idbTout=700); t.aller(route); q.wait_for_timeout(150)
                    q.reload(); q.wait_for_function('window.tir && window.tir.etat().route'); t.marque = len(t.erreurs)
                    bilan(t, f'L{k + 21}', f'Page rechargée 0,15 s après avoir demandé {route}, lectures lentes (0,7 s)', route, attente=1500, etapes=f'#/cible ; lectures retardées de 0,7 s ; adresse {route} ; 0,15 s : recharger la page')
                t.fermer()
            proteger(C, 'L', 'adresse tapée et rechargement', sc)

        # --- Réseau : règlement du TAR lent, coupé --------------------------------------------------------------
        if veut('N'):
            def sc():
                t = neuve(nav); q = t.page
                retenues = retenir(q)
                t.toucher('nav a[href="#/minuteur"]'); q.wait_for_timeout(150); t.brut('nav a[href="#/materiel"]')
                t.titre('Matériel'); q.wait_for_timeout(500); relacher(retenues)
                bilan(t, 'N01', 'Défaut D95 rejoué par les moyens du testeur (réponse du règlement retenue au niveau du réseau, relâchée une fois Matériel affiché) : Minuteur, puis Matériel', '#/materiel', attente=2500,
                      etapes='page neuve, C50 ; réseau : epreuves-tar.json retenu ; onglet Minuteur ; 0,15 s : onglet Matériel ; Matériel affiché ; 0,5 s : relâcher la réponse ; attendre 2,5 s')
                t.fermer()
                t = neuve(nav); q = t.page
                retenues = retenir(q)
                t.toucher('nav a[href="#/minuteur"]'); q.wait_for_timeout(150); t.brut('nav a[href="#/tir"]'); t.titre('Tir'); q.wait_for_function("!document.querySelector('.sourd')"); t.brut('nav a[href="#/minuteur"]')
                q.wait_for_timeout(600); n_req = len(retenues); relacher(retenues)
                v = bilan(t, 'N02', 'Règlement retenu : Minuteur, Tir, puis Minuteur de nouveau ; le règlement arrive : la liste du minuteur, complète', '#/minuteur', attente=3000,
                          etapes='réseau retenu ; onglet Minuteur ; 0,15 s : onglet Tir ; accueil affiché : onglet Minuteur ; 0,6 s : relâcher les réponses ; attendre 3 s', plus=lambda v: [] if q.query_selector('#liste-epreuves') else ['liste des épreuves absente'])
                q.unroute('**/donnees/epreuves-tar.json')
                t.toucher('[data-epreuve="821"]'); t.toucher('.feuille [data-action="demarrer"]')
                try: q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'", timeout=5000); ok = True
                except Exception: ok = False
                C.note('N03', f'Suite : sur cette liste, une épreuve démarre (bouton avec effet après un retard ; {n_req} demandes du règlement étaient en attente)', ok, obtenu=str(t.etat()['minuteur'] and t.etat()['minuteur']['mot']))
                t.fermer()
                t = neuve(nav); q = t.page
                retenues = retenir(q)
                t.toucher('nav a[href="#/minuteur"]'); q.wait_for_timeout(150); t.brut('nav a[href="#/progression"]')
                t.titre('Progression'); q.wait_for_timeout(500); t.marque = len(t.erreurs); t.coupure = True; relacher(retenues, couper=True)
                bilan(t, 'N04', 'Règlement qui échoue (réseau coupé) après que Progression a été ouvert : pas d\'écran d\'erreur par-dessus Progression', '#/progression', attente=2500,
                      etapes='réseau : epreuves-tar.json retenu ; onglet Minuteur ; 0,15 s : onglet Progression ; Progression affichée ; 0,5 s : couper la réponse ; attendre 2,5 s',
                      plus=lambda v: [f'erreur affichée : « {v["erreur"]} »'] if v['erreur'] else [])
                q.unroute('**/donnees/epreuves-tar.json'); q.route('**/donnees/epreuves-tar.json', lambda r: r.abort())
                # On reste cette fois : l'erreur doit s'afficher, dire quoi faire, et laisser repartir.
                t.toucher('nav a[href="#/minuteur"]'); q.wait_for_timeout(2500)
                v = t.vue()
                C.note('N05', 'Règlement injoignable et on reste sur le minuteur : un message en français qui dit quoi faire', bool(v['erreur']) and 'connexion' in (v['erreur'] or ''), obtenu=f'écran « {v["titre"]} » ; message : « {v["erreur"]} » ; onglet signalé : {v["onglet"]} ; adresse {v["hash"]}',
                       attendu='« Les épreuves du TAR n\'ont pas pu être chargées. Vérifie ta connexion, puis recharge la page. »', preuve=t.capture('N05'), etapes='page neuve, C50 ; réseau : epreuves-tar.json coupé ; onglet Minuteur')
                q.unroute('**/donnees/epreuves-tar.json')
                if v['onglets']:
                    t.toucher('nav a[href="#/tir"]'); t.titre('Tir'); t.toucher('nav a[href="#/minuteur"]')
                    try: t.titre('Minuteur', 5000); ok = True
                    except Exception: ok = False
                    C.note('N06', 'Suite : le réseau revenu, l\'onglet Minuteur s\'ouvre sans recharger la page', ok, obtenu=f'écran « {t.vue()["titre"]} »')
                else:
                    C.note('N06', 'Suite : le réseau revenu, sortir de l\'écran d\'erreur sans recharger', False, obtenu='pas d\'onglets sur l\'écran d\'erreur : seul « Recharger l\'appli » est proposé')
                t.fermer()
            proteger(C, 'N', 'réseau', sc)

        nav.close()
    C.ecrire()


if __name__ == '__main__':
    main()
