# Lot B : le match sur gongs. Pause, passer, arrêter, corriger, rechargement à chaque étape, précision, cartouches, carnet, suppression.
import sys; sys.path.insert(0, '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5')
from outils import *

L = 'B'


def jusqua(s, cond, maxi=600, tombes=None):
    """Avance jusqu'à ce que cond(état du minuteur) soit vrai : passe les attentes qu'on peut passer, laisse couler les autres,
    valide les gongs (aucun tombé, sauf indication) et touche « Série suivante » sur un stop."""
    p = s.page
    for _ in range(maxi):
        if p.query_selector('#minuteur-cours') is None: return None
        m = s.m()
        if m is None: return None
        if cond(m): return m
        if m['attente'] is None:
            if p.query_selector('#btn-min-passer'): p.tap('#btn-min-passer')
            else: s.avancer(int(m['reste_ms']) + 60)
        else:
            if m['attente'] == 'gongs' and not m['valide']:
                if tombes: s.gongs(tombes)
                s.valider()
            s.suite()
        p.wait_for_timeout(30)
    raise RuntimeError('jusqua : trop de tours')


def finir(s, tombes=None):
    jusqua(s, lambda m: False, tombes=tombes)
    s.page.wait_for_selector('#btn-match-garder')


def recharger(s):
    p = s.page
    p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_selector('#liste-epreuves')
    return s.texte('#match-interrompu')


with sync_playwright() as pw:
    nav = pw.chromium.launch(headless=True)

    # ---------- B1 Pause ----------
    s = S(pw, nav=nav); p = s.ouvrir(); s.demarrer_epreuve('830')
    jusqua(s, lambda m: m['mot'] == 'TIREZ')
    s.avancer(60000); avant = s.m()['reste_ms']
    p.tap('#btn-min-pause'); p.wait_for_timeout(50)
    v = p.evaluate("(() => { const v = document.getElementById('minuteur-cours'); return { cl: v.className, fond: getComputedStyle(v).backgroundColor, mot: document.getElementById('min-mot').textContent, temps: document.getElementById('min-temps').textContent, boutons: [...document.querySelectorAll('#min-actions button')].map(b => b.textContent) }; })()")
    s.cap('B_pause')
    s.avancer(45000); pendant = s.m()
    note(L, 'pause pendant TIREZ : écran sombre, mot PAUSE, temps figé 45 s', 'pause' in v['cl'] and v['mot'] == 'PAUSE' and tuple(int(x) for x in rgb(v['fond'])[0]) == (13, 27, 46) and abs(pendant['reste_ms'] - avant) < 400 and pendant['pause'], f"{v} ; reste avant {avant:.0f} ms, après 45 s de pause {pendant['reste_ms']:.0f} ms")
    note(L, 'en pause : l\'écran n\'est ni vert ni rouge, et le mot « TIREZ » a disparu (le tireur ne sait plus si le tir est permis)', 'constat', f"mot affiché : {v['mot']} ; détail : {s.texte('#min-detail')} ; boutons : {v['boutons']}")
    p.tap('#btn-min-reprendre'); p.wait_for_timeout(50); apres = s.m()
    note(L, 'reprise : même temps restant, écran vert de nouveau', abs(apres['reste_ms'] - avant) < 500 and not apres['pause'] and 'permis' in p.get_attribute('#minuteur-cours', 'class'), f"reste {apres['reste_ms']:.0f} ms")
    journal = s.sons(); n_tirez = sum(1 for x in journal if x['son'] == 'bip-long')
    note(L, 'reprise après pause : pas de second son « tirez »', n_tirez == 1, f'{n_tirez} bip long au journal')
    # ---------- B2 Passer : seulement préparation et chargement ----------
    s.fermer()
    s = S(pw, nav=nav); p = s.ouvrir(); s.demarrer_epreuve('821')
    vus = {}
    for _ in range(12):
        m = s.m(); vus.setdefault(m['mot'], p.query_selector('#btn-min-passer') is not None)
        if m['mot'] == 'STOP': break
        if vus[m['mot']] and m['mot'] == 'PRÉPARATION': p.tap('#btn-min-passer')
        elif m['mot'] == 'CHARGEZ': p.tap('#btn-min-passer')
        else: s.avancer(int(m['reste_ms']) + 60)
        p.wait_for_timeout(30)
    note(L, '« Passer cette attente » : préparation et chargement seulement', vus == {'PRÉPARATION': True, 'CHARGEZ': True, 'ATTENTION': False, 'TIREZ': False, 'STOP': False}, vus)
    pauses = p.query_selector('#btn-min-pause') is not None
    note(L, 'sur « stop » : ni pause ni passer, la suite attend le tireur', not pauses and p.query_selector('#btn-min-suite') is not None, s.texte('#min-actions'))
    # ---------- B3 Arrêter en deux touchers ----------
    s.fermer()
    s = S(pw, nav=nav); p = s.ouvrir(); s.demarrer_epreuve('830')
    p.tap('#btn-min-arreter'); p.wait_for_timeout(40)
    t1 = s.texte('#btn-min-arreter'); encore = p.query_selector('#minuteur-cours') is not None
    p.tap('#btn-min-pause'); p.wait_for_timeout(40); p.tap('#btn-min-reprendre'); p.wait_for_timeout(40)
    t2 = s.texte('#btn-min-arreter')
    note(L, 'Arrêter : premier toucher = demande de confirmation, une autre action l\'annule', t1 == "Confirmer l'arrêt" and encore and t2 == 'Arrêter', f'{t1} / {t2}')
    p.tap('#btn-min-arreter'); p.wait_for_timeout(40)
    s.avancer(400000)   # la préparation finit, le chargement commence : la demande de confirmation reste-t-elle armée ?
    t3 = s.texte('#btn-min-arreter'); mot3 = s.m()['mot']
    note(L, 'demande d\'arrêt restée armée après un changement d\'étape (6 min 40 plus tard)', 'constat', f'bouton : « {t3} » à l\'étape {mot3}')
    if t3 != "Confirmer l'arrêt": p.tap('#btn-min-arreter')
    p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves')
    note(L, 'arrêt avant le premier coup : retour à la liste, rien de gardé', s.texte('#minuteur-annonce') == 'Minuteur arrêté.' and s.reglage('match_en_cours') is None and p.query_selector('#match-interrompu') is None, s.texte('#minuteur-annonce'))
    # arrêt après des séries tirées
    s.demarrer_epreuve('830')
    jusqua(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs', tombes=None)
    s.gongs([0, 4]); s.valider(); s.suite(); p.wait_for_timeout(50)
    m = s.m()
    p.tap('#btn-min-arreter'); p.tap('#btn-min-arreter'); p.wait_for_selector('#btn-match-garder')
    txt = s.texte('main')
    s.cap('B_arret_avant_la_fin', pleine=True)
    note(L, 'arrêt après des séries tirées : résultat « match arrêté avant la fin », 20 coups comptés (5 + 10 + 5)', 'match arrêté avant la fin' in txt and '10 points sur gongs' in txt and m['coups'] == 20, f"coups {m['coups']} | {txt[:400]}")
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    mm = s.bd()['magasins']['matchs'][0]
    note(L, 'match arrêté gardé : complet_tir faux, précision à compléter, 20 coups', mm['complet_tir'] is False and mm['coups'] == 20 and mm['total'] == 10 and 'match arrêté avant la fin' in s.texte('#liste-matchs') and 'précision à compléter' in s.texte('#liste-matchs'), s.texte('#liste-matchs'))
    s.fermer()

    # ---------- B4 Correction des gongs ----------
    s = S(pw, nav=nav); p = s.ouvrir(); s.demarrer_epreuve('821')
    jusqua(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs')
    s.gongs([0, 1, 7]); s.valider()
    t_note = s.texte('#gongs-notes')
    p.tap('#btn-gongs-corriger'); p.wait_for_selector('#btn-gongs-valider')
    presses = p.evaluate("[...document.querySelectorAll('[data-gong]')].map(b => b.getAttribute('aria-pressed') === 'true')")
    s.gongs([1, 9]); lib = s.texte('#btn-gongs-valider'); s.valider()
    m = s.m()
    note(L, 'corriger les gongs : la saisie revient telle quelle, la série n\'est notée qu\'une fois', presses == [True, True, False, False, False, False, False, True, False, False] and len(m['series']) == 1 and m['series'][0]['tombes'] == [True, False, False, False, False, False, False, True, False, True] and '3 gongs' in lib and '30 points' in lib, f"{t_note} → {lib} → {s.texte('#gongs-notes')}")
    labels = p.evaluate("(() => { document.querySelector('#btn-gongs-corriger').click(); return [...document.querySelectorAll('[data-gong]')].map(b => b.getAttribute('aria-label')); })()")
    note(L, '821 : gongs nommés avec leur distance pour un lecteur d\'écran, rangée de 50 m en haut', labels[:5] == [f'Gong {k} à 50 m' for k in range(1, 6)] and labels[5:] == [f'Gong {k} à 25 m' for k in range(1, 6)], labels)
    ordre = p.evaluate("[...document.querySelectorAll('[data-gong]')].map(b => Number(b.dataset.gong))")
    note(L, '821 : rang des gongs dans la fiche (les cinq premiers = 25 m ?)', 'constat', f"ordre à l'écran des numéros internes : {ordre} ; série notée : rangs {m['series'][0].get('rangs')}")
    s.fermer()

    # ---------- B5 Rechargement de la page à chaque étape ----------
    def cas(nom, condition, attendu_banniere, attendu_mot=None, attendu_i=None, attendu_coups=None, avant=None, valider_avant=False):
        s = S(pw, nav=nav); p = s.ouvrir(); s.demarrer_epreuve('830')
        m0 = jusqua(s, condition, tombes=[0, 1])
        if avant: s.avancer(avant)
        if valider_avant: s.gongs([2, 3, 4]); s.valider()
        m0 = s.m()
        b = recharger(s)
        d = f"avant : étape {m0['i'] + 1} {m0['mot']}, {m0['coups']} coups, {len(m0['series'])} série(s) notée(s) ; après rechargement : {b or 'aucune bannière'}"
        if not attendu_banniere:
            note(L, f'rechargement pendant {nom}', b is None, d); s.fermer(); return
        if b is None: note(L, f'rechargement pendant {nom}', False, d); s.fermer(); return
        p.tap('#btn-match-reprendre'); p.wait_for_timeout(200)
        m1 = s.m()
        if m1 is None: note(L, f'rechargement pendant {nom}', False, d + ' ; reprise : pas de minuteur'); s.fermer(); return
        d += f" ; reprise : étape {m1['i'] + 1} {m1['mot']} ({m1['detail']}), {m1['coups']} coups, {len(m1['series'])} série(s), validée : {m1['valide']}"
        ok = m1['mot'] == attendu_mot and (attendu_i is None or m1['i'] == attendu_i) and (attendu_coups is None or m1['coups'] == attendu_coups)
        note(L, f'rechargement pendant {nom}', ok, d)
        return s

    cas('la préparation', lambda m: m['mot'] == 'PRÉPARATION', False, avant=20000)
    cas('le premier chargement (essais)', lambda m: m['mot'] == 'CHARGEZ', False, avant=10000)
    cas('le « tirez » des essais (5 coups peut-être déjà tirés)', lambda m: m['mot'] == 'TIREZ', False, avant=100000)
    cas('le « stop » des essais (5 coups tirés, aucune trace gardée)', lambda m: m['mot'] == 'STOP', False)
    x = cas('le chargement de la précision', lambda m: m['i'] == 4, True, 'CHARGEZ', 4, 5, avant=5000)
    if x: x.fermer()
    x = cas('« attention » (vitesse 20 s, série 1)', lambda m: m['mot'] == 'ATTENTION', True, 'CHARGEZ', 7, 15, avant=3000)
    if x: x.fermer()
    x = cas('« tirez » (vitesse 20 s, série 1)', lambda m: m['mot'] == 'TIREZ' and m['i'] == 9, True, 'CHARGEZ', 7, 15, avant=12000)
    if x:
        # la série rejouée : le compte des coups ne double pas
        m = jusqua(x, lambda m: m['mot'] == 'STOP' and m['i'] == 10)
        note(L, 'série rejouée après rechargement en plein « tirez » : coups comptés une seule fois (20)', m['coups'] == 20, m['coups'])
        x.fermer()
    x = cas('« stop » avant validation des gongs (vitesse 20 s, série 1)', lambda m: m['mot'] == 'STOP' and m['i'] == 10, True, 'STOP', 10, 20)
    if x: x.fermer()
    x = cas('« stop » après validation des gongs (vitesse 20 s, série 1)', lambda m: m['mot'] == 'STOP' and m['i'] == 10, True, 'STOP', 10, 20, valider_avant=True)
    if x:
        p = x.page; m = x.m()
        note(L, 'reprise sur un « stop » déjà validé : série non redemandée, gongs gardés (3)', m['valide'] and len(m['series']) == 1 and sum(m['series'][0]['tombes']) == 3 and p.query_selector('#btn-gongs-valider') is None, x.texte('#min-saisie'))
        # second rechargement au même endroit, puis correction
        recharger(x); p.tap('#btn-match-reprendre'); p.wait_for_selector('#btn-gongs-corriger')
        p.tap('#btn-gongs-corriger'); p.wait_for_selector('#btn-gongs-valider'); x.gongs([0]); x.valider(); m = x.m()
        note(L, 'après deux rechargements : correction possible, une seule série notée, 20 coups', len(m['series']) == 1 and sum(m['series'][0]['tombes']) == 1 and m['coups'] == 20, f"{len(m['series'])} série(s), {m['coups']} coups, {x.texte('#gongs-notes')}")
        finir(x)
        b = recharger(x)
        note(L, 'rechargement sur le résultat : bannière « Voir le résultat »', b is not None and x.texte('#btn-match-reprendre') == 'Voir le résultat', b)
        p.tap('#btn-match-reprendre'); p.wait_for_selector('#btn-match-garder')
        txt = x.texte('main')
        p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
        mm = x.bd()['magasins']['matchs']
        note(L, 'résultat retrouvé après rechargement puis gardé : 35 coups, 4 séries, match complet', len(mm) == 1 and mm[0]['coups'] == 35 and len(mm[0]['series']) == 4 and mm[0]['complet_tir'] is True and 'arrêté' not in txt, f"{mm[0]['coups']} coups, {len(mm[0]['series'])} séries, total {mm[0]['total']} | {txt[:200]}")
        x.fermer()
    # Abandonner
    s = S(pw, nav=nav); p = s.ouvrir(); s.demarrer_epreuve('830')
    jusqua(s, lambda m: m['i'] == 4); recharger(s)
    s.cap('B_match_interrompu')
    p.tap('#btn-match-abandonner'); p.wait_for_timeout(200)
    note(L, '« Abandonner ce match » : un seul toucher, brouillon effacé, annonce', s.reglage('match_en_cours') is None and s.texte('#minuteur-annonce') == 'Match abandonné.' and p.query_selector('#match-interrompu') is None, f"{s.texte('#minuteur-annonce')} (pas de confirmation demandée)")
    s.fermer()

    # ---------- B6 Ne pas garder ; B7 précision ----------
    s = S(pw, nav=nav); p = s.ouvrir(); s.demarrer_epreuve('830'); finir(s, tombes=[0, 1, 2])
    p.tap('#btn-match-jeter'); p.wait_for_selector('#liste-epreuves')
    bd = s.bd()
    note(L, '« Ne pas garder » : aucun match, brouillon effacé, annonce', not bd['magasins']['matchs'] and s.reglage('match_en_cours') is None and s.texte('#minuteur-annonce') == 'Match non gardé.', s.texte('#minuteur-annonce'))
    s.demarrer_epreuve('830'); finir(s, tombes=[0, 1, 2])   # 4 séries × 3 gongs × 5 = 60
    refus = {}
    for v in ['101', 'abc', '-5', '12.5', '12,5', '1e2', '٣', '999', '0x10']:
        p.fill('#match-precision', v); p.tap('#btn-match-garder'); p.wait_for_timeout(120)
        err = s.texte('#match-precision-erreur'); refus[v] = (p.query_selector('#btn-match-garder') is not None and bool(err), err)
    note(L, 'précision fausse refusée avec un message (101, abc, -5, 12.5, 12,5, 1e2, chiffre arabe, 999, 0x10)', all(x[0] for x in refus.values()) and not s.bd()['magasins']['matchs'], f"message : {list(refus.values())[0][1]} ; {[k for k, x in refus.items() if not x[0]]}")
    p.fill('#match-precision', ''); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    ligne = s.texte('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
    note(L, 'précision vide : match gardé « 60 sur 200, précision à compléter »', mm['precision'] is None and mm['total'] == 60 and '60 sur 200, précision à compléter' in ligne, ligne)
    # plus tard, dans « Mes matchs »
    def modifier(v):
        p.tap('[data-match]'); p.wait_for_selector('#fiche-match-precision')
        p.fill('#fiche-match-precision', v); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(200)
        ferme = p.query_selector('.voile') is None
        err = None if ferme else s.texte('#fiche-match-precision-erreur')
        if not ferme: p.tap('.feuille [data-action="fermer"]'); p.wait_for_timeout(80)
        mm = s.bd()['magasins']['matchs'][0]
        return ferme, err, mm['precision'], mm['total'], s.texte('#liste-matchs')
    r0 = modifier('0'); r100 = modifier('100'); r101 = modifier('101'); r50 = modifier(' 50 '); rvide = modifier('')
    note(L, 'précision plus tard : 0 accepté (60 sur 200)', r0[0] and r0[2] == 0 and r0[3] == 60 and '60 sur 200' in r0[4] and 'à compléter' not in r0[4], r0)
    note(L, 'précision plus tard : 100 accepté (160 sur 200)', r100[0] and r100[2] == 100 and r100[3] == 160, r100)
    note(L, 'précision plus tard : 101 refusé, rien de changé', not r101[0] and r101[2] == 100 and bool(r101[1]), r101)
    note(L, 'précision plus tard : « 50 » avec espaces accepté (110)', r50[0] and r50[2] == 50 and r50[3] == 110, r50)
    note(L, 'précision plus tard : vidée, le match redevient « à compléter » (60)', rvide[0] and rvide[2] is None and rvide[3] == 60 and 'à compléter' in rvide[4], rvide)
    p.tap('[data-match]'); p.wait_for_selector('.feuille'); s.cap('B_fiche_match', pleine=False)
    fiche = s.texte('.feuille')
    note(L, 'fiche d\'un match : les gongs d\'une série ne se corrigent plus après coup', 'constat', fiche[:500])
    # ---------- B10 suppression ----------
    p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(80)
    t1 = s.texte('.feuille [data-action="supprimer"]'); la = len(s.bd()['magasins']['matchs'])
    p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(250)
    note(L, 'supprimer un match : deux touchers, annonce, liste vide', t1 == 'Confirmer la suppression' and la == 1 and not s.bd()['magasins']['matchs'] and 'supprimé' in (s.texte('#minuteur-annonce') or ''), s.texte('#minuteur-annonce'))
    note(L, 'console du lot (pause, arrêt, précision, suppression)', not s.logs and not s.dehors, s.logs[:5])
    s.fermer()

    # ---------- B8 Cartouches ----------
    def match_avec(stock, arme=True, lier=True, epreuve='830', supprimer_lot=False, changer_arme=False):
        s = S(pw, nav=nav); p = s.ouvrir('#/materiel', params='?graine=7'); p.wait_for_selector('#btn-arme-ajouter')
        if stock is not None: s.lot('Lot essai', stock=str(stock))
        if arme:
            lots = s.bd()['magasins']['munitions']
            s.arme('Arme essai', lot=(lots[0]['id'] if (lier and lots) else None))
        s.aller('#/minuteur', '#liste-epreuves'); s.demarrer_epreuve(epreuve)
        if supprimer_lot:
            jusqua(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs')
        return s

    s = match_avec(None, arme=False); finir(s); p = s.page
    stock_txt = s.texte('#match-stock'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
    note(L, 'match sans arme : gardé, aucune cartouche sortie, aucune phrase de stock', stock_txt is None and mm['munition'] is None and mm['arme'] is None, s.texte('#minuteur-annonce')); s.fermer()
    s = match_avec(None, arme=True); finir(s); p = s.page
    stock_txt = s.texte('#match-stock'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
    note(L, 'match avec arme sans lot : gardé, arme notée, aucune cartouche sortie', stock_txt is None and mm['munition'] is None and mm['arme'] and mm['arme']['nom'] == 'Arme essai', f"{mm['arme']} | {s.texte('#minuteur-annonce')}"); s.fermer()
    s = match_avec(100); finir(s); p = s.page
    stock_txt = s.texte('#match-stock'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); bd = s.bd(); mm = bd['magasins']['matchs'][0]
    note(L, 'match 830 avec un lot de 100 : 35 cartouches sorties, il en reste 65', bd['magasins']['munitions'][0]['stock'] == 65 and mm['munition']['sorties'] == 35 and '35 cartouches sortiront' in stock_txt and 'il en reste 65' in s.texte('#minuteur-annonce'), f"{stock_txt} | {s.texte('#minuteur-annonce')}")
    # supprimer le match ne rend pas les cartouches (annoncé)
    p.tap('[data-match]'); p.wait_for_selector('.feuille'); p.tap('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(250)
    note(L, 'match supprimé : le stock reste à 65, comme annoncé sur la fiche', s.bd()['magasins']['munitions'][0]['stock'] == 65, 'les 35 cartouches ne reviennent pas')
    # carnet : un match compte comme pratique
    s.aller('#/materiel', '#carnet-resume'); c0 = s.texte('#carnet-resume')
    s.aller('#/minuteur', '#liste-epreuves'); s.demarrer_epreuve('821'); finir(s); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    bd = s.bd()
    note(L, 'match 821 avec le même lot : 50 cartouches sorties, il en reste 15', bd['magasins']['munitions'][0]['stock'] == 15, s.texte('#minuteur-annonce'))
    s.aller('#/materiel', '#carnet-resume'); c1 = s.texte('#carnet-resume')
    note(L, 'carnet : la phrase change quand un match est gardé (compte comme pratique)', c0 != c1, f'sans match : {c0} || avec un match : {c1}')
    s.cap('B_carnet_avec_match', pleine=True)
    s.aller('#/minuteur', '#liste-epreuves'); s.demarrer_epreuve('830'); finir(s)
    stock_txt = s.texte('#match-stock'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); bd = s.bd()
    mm = sorted(bd['magasins']['matchs'], key=lambda x: x['cree_le'] if 'cree_le' in x else x['debut_le'])[-1]
    note(L, 'lot plus petit que le match (15 pour 35 coups) : 15 sorties, stock à 0, phrase juste', bd['magasins']['munitions'][0]['stock'] == 0 and mm['munition']['sorties'] == 15 and '15 cartouches sortiront' in stock_txt and '35 coups' in stock_txt, f"{stock_txt} | {s.texte('#minuteur-annonce')}")
    s.fermer()
    # lot supprimé pendant le match (dans un second onglet du même téléphone)
    s = match_avec(100, supprimer_lot=True); p = s.page
    q = s.nouvelle(); s.ouvrir('#/materiel', page=q); q.wait_for_selector('[data-lot]'); q.tap('[data-lot]'); q.wait_for_selector('.feuille [data-action="supprimer"]')
    q.tap('.feuille [data-action="supprimer"]'); q.tap('.feuille [data-action="supprimer"]'); q.wait_for_timeout(300)
    reste_lots = len(s.bd(q)['magasins']['munitions']); q.close()
    finir(s); stock_txt = s.texte('#match-stock'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
    note(L, 'lot supprimé pendant le match (autre onglet) : match gardé sans erreur, aucune cartouche sortie', reste_lots == 0 and mm['munition'] is None and stock_txt is None and not [x for x in s.logs if 'exception' in x], f"{s.texte('#minuteur-annonce')} | {s.logs[:3]}")
    s.fermer()
    nav.close()
    sauver('lot_b_resultats.json')
