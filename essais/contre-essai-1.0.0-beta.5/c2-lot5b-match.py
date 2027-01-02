# SECOND CONTRÔLE, lot 5b (non-régression) : le match. Pause, passer, arrêts, précision, cartouches, carnet, suppression, « ne pas garder ».
# Ce qui tenait au premier passage (lot B), rejoué sur le code corrigé, avec les gestes d'un tireur (un toucher après la garde).
import sys, importlib.util
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c2o', 'c2-outils.py')
from c2o import *
L = '5b'
def boutons(p): return p.evaluate("[...document.querySelectorAll('#min-actions button')].map(b => b.textContent)")
def arreter(s):
    p = s.page; p.wait_for_timeout(420); p.tap('#btn-min-arreter'); p.wait_for_timeout(450); p.tap('#btn-min-arreter')

with sync_playwright() as pw:
    # ---- pause, passer
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('830'); s.jusqua(lambda m: m['mot'] == 'TIREZ'); s.avancer(60000); avant = s.m()['reste_ms']
    p.wait_for_timeout(420); p.tap('#btn-min-pause'); p.wait_for_timeout(60)
    v = p.evaluate("(() => { const v = document.getElementById('minuteur-cours'); return { cl: v.className, fond: getComputedStyle(v).backgroundColor, mot: document.getElementById('min-mot').textContent }; })()")
    s.avancer(45000); pendant = s.m()
    p.wait_for_timeout(420); p.tap('#btn-min-reprendre'); p.wait_for_timeout(60); apres = s.m(); n_tirez = sum(1 for x in s.sons() if x['son'] == 'bip-long')
    note(L, 'pause pendant « tirez » : écran sombre, temps figé 45 s ; reprise au même temps, écran vert, pas de second son', 'pause' in v['cl'] and v['mot'] == 'PAUSE' and tuple(int(x) for x in rgb(v['fond'])[0]) == (13, 27, 46) and abs(pendant['reste_ms'] - avant) < 1200 and pendant['pause'] and abs(apres['reste_ms'] - avant) < 1500 and not apres['pause'] and 'permis' in p.get_attribute('#minuteur-cours', 'class') and n_tirez == 1, f"reste avant {avant:.0f}, en pause {pendant['reste_ms']:.0f}, après {apres['reste_ms']:.0f} ms ; {n_tirez} bip long")
    s.avancer(int(apres['reste_ms']) + 60); m = s.m()
    note(L, 'après la pause, « stop » arrive à la fin du temps restant', m['mot'] == 'STOP' and m['coups'] == 5, f"{m['mot']}, {m['coups']} coups")
    s.fermer()
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); vus = {}
    for _ in range(12):
        m = s.m(); vus.setdefault(m['mot'], p.query_selector('#btn-min-passer') is not None)
        if m['mot'] == 'STOP': break
        if m['mot'] in ('PRÉPARATION', 'CHARGEZ'): p.wait_for_timeout(420); p.tap('#btn-min-passer')
        else: s.avancer(int(m['reste_ms']) + 60)
        p.wait_for_timeout(40)
    note(L, '« Passer cette attente » : préparation et chargement seulement ; sur « stop », ni pause ni passer', vus == {'PRÉPARATION': True, 'CHARGEZ': True, 'ATTENTION': False, 'TIREZ': False, 'STOP': False} and boutons(p) == ['Série suivante', 'Arrêter'], f'{vus} ; {boutons(p)}')
    # ---- arrêts
    arreter(s); p.wait_for_selector('#btn-match-garder'); txt = s.texte('main')
    note(L, 'arrêt après les essais (10 coups, aucune série sur gongs) : résultat « arrêté avant la fin »', 'match arrêté avant la fin' in txt and '0 sur 400' in txt, txt[:200])
    p.wait_for_timeout(300); p.tap('#btn-match-jeter'); p.wait_for_timeout(450); p.tap('#btn-match-jeter'); p.wait_for_selector('#liste-epreuves'); s.sans_voile()
    note(L, '« Ne pas garder » (deux touchers) : aucun match, rien en attente, annonce, adresse du minuteur', not s.bd()['magasins']['matchs'] and s.reglage('match_en_cours') is None and s.texte('#minuteur-annonce') == 'Match non gardé.' and p.evaluate('location.hash') == '#/minuteur', s.texte('#minuteur-annonce'))
    s.demarrer_epreuve('830'); arreter(s); p.wait_for_selector('#liste-epreuves'); p.wait_for_timeout(200)
    note(L, 'arrêt avant le premier coup : retour à la liste, rien de gardé, rien en attente', s.texte('#minuteur-annonce') == 'Minuteur arrêté.' and s.reglage('match_en_cours') is None and p.query_selector('#match-interrompu') is None and p.evaluate('location.hash') == '#/minuteur', s.texte('#minuteur-annonce'))
    s.sans_voile(); s.demarrer_epreuve('830'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.gongs([0, 4]); s.valider(); s.suite(); p.wait_for_timeout(100); m = s.m()
    arreter(s); p.wait_for_selector('#btn-match-garder'); txt = s.texte('main')
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
    note(L, 'arrêt après des séries (20 coups) : résultat « arrêté avant la fin », gardé tel quel, précision à compléter', 'match arrêté avant la fin' in txt and m['coups'] == 20 and mm['complet_tir'] is False and mm['coups'] == 20 and mm['total'] == 10 and 'match arrêté avant la fin' in s.texte('#liste-matchs') and 'précision à compléter' in s.texte('#liste-matchs'), s.texte('#liste-matchs'))
    s.fermer()

    # ---- précision
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('830'); s.finir(tombes=[0, 1, 2]); refus = {}
    for v in ['101', 'abc', '-5', '12.5', '12,5', '1e2', '999']:
        p.fill('#match-precision', v); p.tap('#btn-match-garder'); p.wait_for_timeout(200)
        err = s.texte('#match-precision-erreur'); refus[v] = (p.query_selector('#btn-match-garder') is not None and bool(err), err)
    note(L, 'précision fausse refusée avec un message (101, abc, -5, 12.5, 12,5, 1e2, 999), rien de gardé', all(x[0] for x in refus.values()) and not s.bd()['magasins']['matchs'], list(refus.values())[0][1])
    p.fill('#match-precision', ''); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); ligne = s.texte('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
    note(L, 'précision vide : « 60 sur 200, précision à compléter »', mm['precision'] is None and mm['total'] == 60 and '60 sur 200, précision à compléter' in ligne, ligne)
    def modifier(v):
        s.sans_voile(); p.tap('[data-match]'); p.wait_for_selector('#fiche-match-precision'); p.fill('#fiche-match-precision', v); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(450)
        ferme = not s.feuille_ouverte(); err = None if ferme else s.texte('#fiche-match-precision-erreur')
        if not ferme: p.tap('.feuille [data-action="fermer"]')
        mm = s.bd()['magasins']['matchs'][0]; return ferme, err, mm['precision'], mm['total']
    r0 = modifier('0'); r100 = modifier('100'); r101 = modifier('101'); r50 = modifier(' 50 '); rv = modifier('')
    note(L, 'précision plus tard, dans « Mes matchs » : 0 (60), 100 (160), « 50 » avec espaces (110), vide (60) acceptés ; 101 refusé sans rien changer', r0[0] and r0[2:] == (0, 60) and r100[2:] == (100, 160) and not r101[0] and r101[2:] == (100, 160) and bool(r101[1]) and r50[2:] == (50, 110) and rv[2:] == (None, 60), f'{r0} {r100} {r101} {r50} {rv}')
    s.sans_voile(); p.tap('[data-match]'); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.eval_on_selector('.feuille [data-action="supprimer"]', 'e => e.scrollIntoView({block: "center"})'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(450); t1 = s.texte('.feuille [data-action="supprimer"]'); la = len(s.bd()['magasins']['matchs'])
    p.tap('.feuille [data-action="supprimer"]'); s.sans_voile()
    note(L, 'supprimer un match : deux touchers, annonce, liste vide', t1 == 'Confirmer la suppression' and la == 1 and not s.bd()['magasins']['matchs'] and 'supprimé' in (s.texte('#minuteur-annonce') or ''), s.texte('#minuteur-annonce'))
    note(L, 'précision, suppression : console', not s.logs, s.logs[:4])
    s.fermer()

    # ---- cartouches, carnet
    def prepare(stock, arme=True, lier=True):
        s = S(pw); p = s.ouvrir('#/materiel'); p.wait_for_selector('#btn-arme-ajouter')
        if stock is not None: s.lot('Lot essai', stock=str(stock)); s.sans_voile()
        if arme:
            lots = s.bd()['magasins']['munitions']; s.arme('Arme essai', lot=(lots[0]['id'] if (lier and lots) else None)); s.sans_voile()
        s.aller('#/minuteur', '#liste-epreuves'); return s
    s = prepare(None, arme=False); s.demarrer_epreuve('830'); s.finir(); p = s.page; st = s.texte('#match-stock'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
    note(L, 'match sans arme : gardé, aucune cartouche sortie, aucune phrase de stock', st is None and mm['munition'] is None and mm['arme'] is None, s.texte('#minuteur-annonce')); s.fermer()
    s = prepare(None, arme=True); s.demarrer_epreuve('830'); s.finir(); p = s.page; st = s.texte('#match-stock'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
    note(L, 'match avec une arme sans lot : gardé, arme notée, aucune cartouche sortie', st is None and mm['munition'] is None and mm['arme'] and mm['arme']['nom'] == 'Arme essai', s.texte('#minuteur-annonce')); s.fermer()
    s = prepare(100); p = s.page; s.demarrer_epreuve('830'); s.finir(); st = s.texte('#match-stock'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); bd = s.bd(); mm = bd['magasins']['matchs'][0]
    note(L, 'match 830 avec un lot de 100 : 35 cartouches sorties, il en reste 65', bd['magasins']['munitions'][0]['stock'] == 65 and mm['munition']['sorties'] == 35 and '35 cartouches sortiront' in st and 'il en reste 65' in s.texte('#minuteur-annonce'), f"{st} | {s.texte('#minuteur-annonce')}")
    s.aller('#/materiel', '#carnet-resume'); c1 = s.texte('#carnet-resume')
    note(L, 'carnet : le match gardé compte comme pratique du jour', 'Dernière pratique : 29 décembre 2026' in c1, c1[-80:])
    s.aller('#/minuteur', '#liste-epreuves'); s.sans_voile(); p.tap('[data-match]'); p.wait_for_selector('.feuille [data-action="supprimer"]'); fiche = s.texte('.feuille')
    p.eval_on_selector('.feuille [data-action="supprimer"]', 'e => e.scrollIntoView({block: "center"})'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(450); p.tap('.feuille [data-action="supprimer"]'); s.sans_voile()
    note(L, 'match supprimé : le stock reste à 65, comme la fiche l\'annonce', s.bd()['magasins']['munitions'][0]['stock'] == 65 and 'ne change pas le stock' in fiche and '35 cartouches sorties du lot' in fiche, fiche[-170:])
    s.demarrer_epreuve('821'); s.finir(); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); st1 = s.bd()['magasins']['munitions'][0]['stock']; s.sans_voile()
    s.demarrer_epreuve('830'); s.finir(); st = s.texte('#match-stock'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); bd = s.bd()
    note(L, 'match 821 (50 cartouches, reste 15), puis 830 avec un lot trop petit : 15 sorties pour 35 coups, stock à 0, phrase juste', st1 == 15 and bd['magasins']['munitions'][0]['stock'] == 0 and '15 cartouches sortiront' in st and '35 coups' in st and 'il en reste 0' in s.texte('#minuteur-annonce'), f"{st} | {s.texte('#minuteur-annonce')}")
    # correction des gongs pendant le match (821), noms pour lecteur d'écran
    s.sans_voile(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.gongs([0, 1, 7]); s.valider()
    p.wait_for_timeout(420); p.tap('#btn-gongs-corriger'); p.wait_for_selector('#btn-gongs-valider')
    presses = sorted(p.evaluate("[...document.querySelectorAll('[data-gong]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => Number(b.dataset.gong))"))
    labels = p.evaluate("[...document.querySelectorAll('[data-gong]')].map(b => b.getAttribute('aria-label'))")
    s.gongs([1, 9]); s.valider(); m = s.m()
    note(L, 'corriger les gongs pendant le match : la saisie revient telle quelle, la série est notée une fois ; rangée de 50 m en haut, gongs nommés', presses == [0, 1, 7] and len(m['series']) == 1 and [i for i, v in enumerate(m['series'][0]['tombes']) if v] == [0, 7, 9] and labels[0] == 'Gong 1 à 50 m' and labels[5] == 'Gong 1 à 25 m', f"{presses} → {[i for i, v in enumerate(m['series'][0]['tombes']) if v]}")
    note(L, 'cartouches, carnet, gongs : console', not s.logs, s.logs[:4])
    s.fermer()
sauver('c2-lot5b-resultats.json')
