#!/usr/bin/env python3
# Troisième contrôle : copie du script du premier passage ; la bibliothèque P2-nav.py donne aux sorties un nom en « P3- ».
import importlib.util as _iu, os as _os, sys as _sys
_s = _iu.spec_from_file_location('nav', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'P4-nav.py')); _m = _iu.module_from_spec(_s); _sys.modules['nav'] = _m; _s.loader.exec_module(_m)
"""A1 : écran en retard. Le testeur retarde le stockage, le réseau, la photo, la caméra, puis demande un autre écran.
Attendu partout : l'écran demandé en dernier est seul à l'écran, l'adresse et l'onglet disent le même écran,
aucune feuille, aucun minuteur, aucune caméra, aucune série ne reste derrière.
Usage : python3 a1_ecran_en_retard.py [parties, ex. R01,R04]   (CE_BASE pour viser une autre adresse)"""
import sys, time, json
from playwright.sync_api import sync_playwright
from nav import Tel, Carnet, anomalies, proteger, PHOTOS, BASE

SEUL = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
C = Carnet('A1-ecran-en-retard' + ('-' + sys.argv[2] if len(sys.argv) > 2 else ''))
veut = lambda r: SEUL is None or r in SEUL


def materiel(s):
    s.toucher('nav a[href="#/materiel"]'); s.titre('Matériel')


def creer_lot(s, nom='Lot A', stock='200'):
    p = s.page; materiel(s)
    s.toucher('#btn-lot-ajouter'); p.fill('#lot-nom', nom); p.fill('#lot-stock', stock)
    s.toucher('.feuille button[type="submit"]'); p.wait_for_selector('.voile', state='detached')
    p.wait_for_selector(f'[data-lot] >> text={nom}')


def creer_arme(s, nom='Pistolet A', lot='Lot A'):
    p = s.page; materiel(s)
    s.toucher('#btn-arme-ajouter'); p.fill('#fiche-arme-nom', nom); p.fill('#fiche-arme-distance', '25')
    if lot: p.select_option('#fiche-arme-lot', label=p.eval_on_selector('#fiche-arme-lot', f"e => [...e.options].find(o => o.textContent.startsWith({json.dumps(lot)})).textContent"))
    s.toucher('.feuille button[type="submit"]'); p.wait_for_selector('.voile', state='detached')
    p.wait_for_selector(f'[data-arme] >> text={nom}')


def serie_photo(s):
    """Une vraie série (pas un tir simulé), d'après la photo de synthèse du testeur. Rend l'adresse du résultat."""
    p = s.page
    s.aller('#/photo'); p.wait_for_selector('#btn-photo-choisir')
    p.set_input_files('#photo-fichier', str(PHOTOS / 'photo-c50.jpg'))
    p.wait_for_selector('#photo-toile', timeout=60000)
    n = len(s.etat()['photo']['impacts'])
    if n == 0:   # l'appli n'a rien proposé : le testeur pose trois impacts du doigt
        b = p.eval_on_selector('#photo-vue', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width]; }')
        for fx, fy in [(0.4, 0.4), (0.6, 0.45), (0.5, 0.62)]:
            p.wait_for_timeout(450); p.touchscreen.tap(b[0] + b[2] * fx, b[1] + b[2] * fy)
    s.toucher('#btn-photo-valider'); p.wait_for_selector('#val-impacts', timeout=20000)
    return p.evaluate('location.hash'), n


def serie_simulee(s, n=2):
    p = s.page
    s.aller('#/tir'); s.titre('Tir'); s.essai_pret(); s.tirer(n)
    s.toucher('#btn-terminer'); p.wait_for_selector('#val-impacts')
    return p.evaluate('location.hash')


def stable(s, ident, quoi, hash_attendu, attente=2600, feuille=None, etapes=None, capture=None, titre_photo=('Photo',)):
    """Attend que tous les retards soient passés, puis compare l'écran à l'adresse demandée en dernier."""
    p = s.page
    p.wait_for_timeout(attente)
    v = s.vue(); a = anomalies(v, titre_photo=titre_photo, feuille_attendue=feuille)
    if v['hash'] != hash_attendu: a.insert(0, f'adresse {v["hash"]} au lieu de {hash_attendu}')
    preuve = None
    if a and capture: preuve = s.capture(capture)
    neuves = s.erreurs[getattr(s, 'marque', 0):]
    if neuves: a.append(f'{len(neuves)} erreur(s) dans la console, dont : {neuves[0][:160]}')
    C.note(ident, quoi, not a, obtenu=('écran « %s », adresse %s, onglet %s' % (v['titre'], v['hash'], v['onglet'])) if not a else ' ; '.join(a),
           attendu=f'écran de l\'adresse {hash_attendu}, seul', preuve=preuve, etapes=etapes)
    return v, a


def remettre(s, route='#/tir', titre='Tir'):
    """Retour à un état propre entre deux scénarios : retards ôtés, feuille fermée, écran connu."""
    p = s.page
    s.vite()
    p.wait_for_timeout(200)
    if p.query_selector('.voile'):
        p.keyboard.press('Escape'); p.wait_for_timeout(100)
    if p.evaluate('location.hash') == '#/minuteur/cours' or p.query_selector('#minuteur-cours'):
        p.evaluate("location.hash = '#/minuteur'"); p.wait_for_timeout(500)
    # Toujours par un autre écran : si l'adresse est déjà la bonne mais l'écran faux, rien ne se redessinerait.
    ici = p.evaluate('location.hash')
    for inter, t_inter in (('#/cible', 'Ta cible'), ('#/progression', 'Progression')):
        if inter not in (ici, route):
            p.evaluate(f"location.hash = {json.dumps(inter)}"); s.titre(t_inter, 6000); break
    p.evaluate(f"location.hash = {json.dumps(route)}")
    s.titre(titre, 6000)
    p.wait_for_function("!document.querySelector('.sourd')")
    p.evaluate("window.__tl.rejets.length = 0")
    s.marque = len(s.erreurs)


def main():
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch()
        s = Tel(nav); p = s.ouvrir(); s.choisir('c50')
        creer_lot(s); creer_arme(s)
        h_photo, n_prop = serie_photo(s)
        mu = p.query_selector('#stock-serie')
        C.note('R00a', 'Préparation : série d\'après photo, gardée avec ses munitions', mu is not None, obtenu=f'{n_prop} impacts proposés ; {p.inner_text("#stock-serie") if mu else "pas de ligne de munitions"}', attendu='ligne « cartouches sorties du lot »')
        h_simu = serie_simulee(s)
        C.note('R00b', 'Préparation : série simulée gardée', h_simu.startswith('#/serie/'), obtenu=h_simu)
        id_photo = h_photo.split('/')[-1]

        # --- R01 : résultat d'une série avec munitions, puis un autre écran pendant la lecture du lot ---------------
        if veut('R01'):
            for k, (cible_b, comment) in enumerate([('#/tir', 'onglet Tir'), ('#/minuteur', 'onglet Minuteur'), ('#/materiel', 'onglet Matériel'), ('retour', 'bouton retour du navigateur'), ('#/cible', 'adresse #/cible tapée')]):
                def sc():
                    remettre(s, '#/progression', 'Progression')
                    s.lent(idb={'munitions': 900})
                    s.toucher(f'[data-serie="{id_photo}"]')
                    p.wait_for_timeout(250)
                    if cible_b == 'retour': p.go_back(); attendu = '#/progression'
                    elif cible_b.startswith('#/') and comment.startswith('onglet'): s.brut(f'nav a[href="{cible_b}"]'); attendu = cible_b
                    else: s.aller(cible_b); attendu = cible_b
                    stable(s, f'R01-{k + 1}', f'Série avec munitions ouverte depuis Progression (lecture du lot lente, 0,9 s), puis {comment} 0,25 s après', attendu,
                           etapes=f'Progression ; toucher la série d\'après photo ; 0,25 s plus tard : {comment} ; attendre 2,6 s', capture=f'R01-{k + 1}')
                proteger(C, f'R01-{k + 1}', 'série avec munitions puis autre écran', sc)
            # Témoin : les mêmes gestes sans aucun retard. Si ce contrôle échouait, les échecs ci-dessus ne prouveraient rien.
            def sc():
                remettre(s, '#/progression', 'Progression')
                s.toucher(f'[data-serie="{id_photo}"]'); p.wait_for_timeout(250); s.toucher('nav a[href="#/tir"]')
                stable(s, 'R01-T', 'Témoin sans retard : même série ouverte, puis onglet Tir dès que l\'écran obéit (le résultat s\'affiche tout de suite et reste sourd un tiers de seconde)', '#/tir', etapes='mêmes gestes que R01-1, aucun retard posé ; le toucher sur l\'onglet attend la fin du tiers de seconde sourd')
            proteger(C, 'R01-T', 'témoin sans retard', sc)
            # Suite de R01-1 : l'onglet Tir, touché de nouveau, ramène-t-il l'accueil ?
            def sc():
                remettre(s, '#/progression', 'Progression')
                s.lent(idb={'munitions': 900})
                s.toucher(f'[data-serie="{id_photo}"]'); p.wait_for_timeout(250); s.brut('nav a[href="#/tir"]')
                p.wait_for_timeout(2000); s.vite()
                avant = s.vue()
                s.toucher('nav a[href="#/tir"]'); p.wait_for_timeout(1200)
                v = s.vue()
                C.note('R01-7', 'Suite de R01-1 : le résultat est affiché sous l\'adresse #/tir ; l\'onglet Tir touché de nouveau doit ramener l\'accueil', v['titre'] == 'Tir',
                       obtenu=f'avant : écran « {avant["titre"]} », adresse {avant["hash"]} ; après le toucher sur l\'onglet Tir : écran « {v["titre"]} », adresse {v["hash"]}', attendu='écran « Tir »',
                       etapes='gestes de R01-1 ; attendre 2 s ; toucher l\'onglet Tir', preuve=s.capture('R01-7') if v['titre'] != 'Tir' else None)
            proteger(C, 'R01-7', 'onglet touché de nouveau', sc)
            # Stockage uniformément lent (0,4 s par lecture) : le toucher tombe entre la 2e et la 3e lecture.
            def sc():
                remettre(s, '#/progression', 'Progression')
                s.lent(idbTout=400)
                s.toucher(f'[data-serie="{id_photo}"]')
                p.wait_for_timeout(950); s.aller('#/cible')
                stable(s, 'R01-6', 'Même scénario, toutes les lectures lentes (0,4 s chacune), adresse #/cible 0,95 s après', '#/cible', attente=3200,
                       etapes='Progression ; toucher la série d\'après photo ; 0,95 s plus tard : adresse #/cible ; attendre 3,2 s', capture='R01-6')
            proteger(C, 'R01-6', 'série avec munitions, stockage uniformément lent', sc)

        # --- R04 : feuilles ouvertes en retard ------------------------------------------------------------------
        if veut('R04'):
            def feuille_tardive(ident, depart, titre_depart, bouton, lent, comment, apres=150, vers='#/tir', prepare=None):
                def sc():
                    remettre(s, depart, titre_depart)
                    if prepare: prepare()
                    s.lent(**lent)
                    s.toucher(bouton)
                    p.wait_for_timeout(apres)
                    if vers == 'retour': p.go_back(); attendu = p.evaluate('location.hash')
                    elif vers == 'aucun':
                        v = s.vue(); C.note(ident, comment, v['feuille'] == 'Sons' and v['hash'] == depart, obtenu=f'feuille « {v["feuille"]} » sur {v["hash"]}', attendu='feuille « Sons » ouverte sur le minuteur'); return
                    else: s.brut(f'nav a[href="{vers}"]'); attendu = vers
                    stable(s, ident, comment, attendu, etapes=f'{depart} ; retard posé : {json.dumps(lent)} ; toucher {bouton} ; {apres} ms plus tard : onglet {vers} ; attendre 2,6 s', capture=ident)
                proteger(C, ident, comment, sc)
            feuille_tardive('R04-T', '#/minuteur', 'Minuteur', '#btn-sons', {}, 'Témoin sans retard : « Régler les sons », puis onglet Tir aussitôt (le voile couvre l\'onglet : la feuille s\'ouvre et reste, c\'est normal)', apres=600, vers='aucun')
            feuille_tardive('R04-1', '#/minuteur', 'Minuteur', '#btn-sons', {'idb': {'reglages': 800}}, '« Régler les sons » touché (lecture des réglages lente, 0,8 s), puis onglet Tir : la feuille « Sons » ne doit pas s\'ouvrir sur l\'accueil')
            feuille_tardive('R04-2', '#/minuteur', 'Minuteur', '#btn-programme-ajouter', {'idb': {'reglages': 800}}, '« Nouveau programme » touché (lecture lente), puis onglet Matériel : pas de feuille sur Matériel', vers='#/materiel')
            feuille_tardive('R04-3', h_photo, 'Résultat', '#btn-arme', {'idb': {'armes': 800}}, 'Résultat : « Changer l\'arme… » touché (lecture des armes lente), puis onglet Tir : pas de feuille sur l\'accueil')
            feuille_tardive('R04-4', h_photo, 'Résultat', '#btn-arme', {'idb': {'armes': 800}}, 'Résultat : « Changer l\'arme… » touché (lecture lente), puis onglet Minuteur : pas de feuille sur le minuteur', vers='#/minuteur')

        # --- R05 : minuteur lancé pendant un retard (une page neuve par scénario) ---------------------------------
        def page_neuve(horloge=False, arme=False):
            t = Tel(nav)
            if horloge: t.page.clock.install()
            t.ouvrir(); t.choisir('c50')
            if arme: creer_lot(t); creer_arme(t)
            t.marque = len(t.erreurs)
            return t

        def match_en_cours(t):
            return t.page.evaluate("""() => new Promise((ok) => { const o = indexedDB.open('tir'); o.onsuccess = () => { const r = o.result.transaction('reglages').objectStore('reglages').get('match_en_cours'); r.addEventListener('success', () => ok(r.result ? r.result.valeur : null)); }; })""")

        if veut('R05'):
            for k, d in enumerate([1200, 500]):
                def sc():
                    t = page_neuve(); q = t.page
                    t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur')
                    t.toucher('[data-epreuve="830"]'); q.wait_for_selector('.feuille [data-action="demarrer"]')
                    t.lent(idb={'reglages': d})
                    t.toucher('.feuille [data-action="demarrer"]')
                    q.wait_for_selector('.voile', state='detached'); q.wait_for_function("!document.querySelector('.sourd')")
                    t.brut('nav a[href="#/tir"]')
                    v, a = stable(t, f'R05-{k + 1}', f'« Démarrer l\'épreuve » touché (lecture des sons lente, {d / 1000:.1f} s), puis onglet Tir dès que l\'écran obéit de nouveau : le minuteur ne doit pas démarrer par-dessus l\'accueil'.replace('.', ',', 1), '#/tir', attente=3000,
                                  etapes=f'page neuve, C50 ; Minuteur ; épreuve 830 ; lecture du magasin « reglages » retardée de {d} ms ; « Démarrer l\'épreuve » ; dès que le voile est parti : onglet Tir ; attendre 3 s', capture=f'R05-{k + 1}')
                    t.vite(); q.wait_for_timeout(600)
                    m = match_en_cours(t); n = len(t.erreurs)
                    q.wait_for_timeout(1000)
                    C.note(f'R05-{k + 1}b', 'Suite : rien ne tourne derrière l\'accueil (ni match en cours gardé, ni erreur répétée)', m is None and len(t.erreurs) == 0,
                           obtenu=f'match en cours gardé : {("épreuve " + str(m.get("epreuve")) + ", étape " + str(m.get("i"))) if m else "aucun"} ; erreurs dans la console : {n}, puis {len(t.erreurs)} une seconde plus tard ; première : {(t.erreurs[0][:200] if t.erreurs else "aucune")}',
                           attendu='aucun match en cours, aucune erreur')
                    t.fermer()
                proteger(C, f'R05-{k + 1}', 'minuteur lancé puis onglet', sc)
            def sc():
                t = page_neuve(); q = t.page
                t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur')
                t.toucher('[data-epreuve="830"]'); q.wait_for_selector('.feuille [data-action="demarrer"]')
                t.lent(idb={'reglages': 1200})
                t.toucher('.feuille [data-action="demarrer"]'); q.wait_for_timeout(200)
                q.go_back()
                stable(t, 'R05-3', '« Démarrer l\'épreuve » touché (lecture lente, 1,2 s), puis bouton retour du navigateur 0,2 s après : pas de minuteur par-dessus l\'accueil', '#/tir', attente=3000,
                       etapes='page neuve, C50 ; onglet Minuteur ; épreuve 830 ; « Démarrer l\'épreuve » ; 0,2 s plus tard : retour ; attendre 3 s', capture='R05-3')
                t.fermer()
            proteger(C, 'R05-3', 'minuteur lancé puis retour', sc)
            # Sens inverse : onglet touché, puis une épreuve ouverte pendant que l'écran suivant se fait attendre.
            def sc():
                t = page_neuve(); q = t.page
                t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur'); q.wait_for_function("!document.querySelector('.sourd')")
                t.lent(idbTout=900)
                t.brut('nav a[href="#/materiel"]'); q.wait_for_timeout(120)
                t.brut('[data-epreuve="830"]')
                v, a = stable(t, 'R05-4', 'Onglet Matériel touché (stockage lent, 0,9 s), puis l\'épreuve 830 touchée sur la liste encore affichée : la feuille de l\'épreuve ne doit pas rester sur Matériel', '#/materiel', attente=3000,
                              etapes='page neuve, C50 ; Minuteur ; toutes les lectures retardées de 900 ms ; onglet Matériel ; 0,12 s plus tard : toucher « 830 » sur la liste encore à l\'écran ; attendre 3 s', capture='R05-4')
                if v['feuille']:
                    t.vite(); t.toucher('.feuille [data-action="demarrer"]'); q.wait_for_timeout(1500)
                    w = t.vue()
                    C.note('R05-4b', 'Suite : « Démarrer l\'épreuve » touché sur cette feuille restée sur Matériel', not w['coursDom'], obtenu=f'adresse {w["hash"]}, minuteur plein écran : {w["coursDom"]}, étape : {w["minuteur"]}', attendu='pas de minuteur lancé depuis un écran quitté', preuve=t.capture('R05-4b') if w['coursDom'] else None)
                t.fermer()
            proteger(C, 'R05-4', 'onglet puis épreuve', sc)

        # --- R06 : résultat d'un match demandé, puis retour pendant l'enregistrement --------------------------------
        if veut('R06'):
            def jusquau_stop(t):
                q = t.page
                t.toucher('nav a[href="#/minuteur"]'); t.titre('Minuteur')
                t.toucher('[data-epreuve="830"]'); t.toucher('.feuille [data-action="demarrer"]')
                q.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot === 'PRÉPARATION'")
                t.toucher('#btn-min-passer'); q.wait_for_function("window.tir.etat().minuteur.mot === 'CHARGEZ'")
                q.wait_for_timeout(450); t.toucher('#btn-min-passer'); q.wait_for_function("window.tir.etat().minuteur.mot === 'TIREZ'")
                q.wait_for_timeout(300); q.clock.fast_forward(178500)
                q.wait_for_function("window.tir.etat().minuteur.mot === 'STOP'", timeout=8000)
                return t.etat()['minuteur']
            def sc():
                t = page_neuve(horloge=True); q = t.page
                m = jusquau_stop(t)
                C.note('R06-0', 'Préparation : épreuve 830 menée jusqu\'au premier « stop », 5 coups comptés', m['coups'] == 5, obtenu=f'{m["mot"]}, {m["coups"]} coups')
                q.wait_for_timeout(450); t.toucher('#btn-min-arreter'); q.wait_for_timeout(450)
                t.lent(ecritures=900)
                t.toucher('#btn-min-arreter'); q.wait_for_timeout(200)
                q.go_back()
                v, a = stable(t, 'R06-1', '« Confirmer l\'arrêt » touché (écriture lente, 0,9 s), puis retour du navigateur 0,2 s après : la liste du minuteur, sans erreur', '#/minuteur', attente=3000,
                              etapes='page neuve, C50, horloge du navigateur avancée ; épreuve 830 jusqu\'au premier « stop » ; « Arrêter » ; écritures retardées de 900 ms ; « Confirmer l\'arrêt » ; 0,2 s plus tard : retour ; attendre 3 s', capture='R06-1')
                t.fermer()
            proteger(C, 'R06-1', 'arrêt puis retour pendant l\'écriture', sc)
            def sc():
                t = page_neuve(horloge=True, arme=True); q = t.page
                jusquau_stop(t)
                q.wait_for_timeout(450); t.toucher('#btn-min-arreter'); q.wait_for_timeout(450)
                t.lent(idb={'munitions': 900})
                t.toucher('#btn-min-arreter'); q.wait_for_timeout(200)
                q.go_back()
                v, a = stable(t, 'R06-2', 'Arme avec un lot de munitions : « Confirmer l\'arrêt » touché (lecture du lot lente, 0,9 s), puis retour 0,2 s après : la liste du minuteur, pas le résultat du match par-dessus', '#/minuteur', attente=3000,
                              etapes='page neuve, C50, un lot et une arme ; épreuve 830 jusqu\'au premier « stop » ; « Arrêter » ; lecture du magasin « munitions » retardée de 900 ms ; « Confirmer l\'arrêt » ; 0,2 s plus tard : retour ; attendre 3 s', capture='R06-2')
                t.fermer()
            proteger(C, 'R06-2', 'résultat du match en retard', sc)

        s.vite()
        C.note('R99', 'Aucune erreur dans la console pendant ces scénarios', not s.erreurs, obtenu='; '.join(s.erreurs[:4]) or 'aucune')
        s.fermer(); nav.close()
    C.ecrire()


if __name__ == '__main__':
    main()
