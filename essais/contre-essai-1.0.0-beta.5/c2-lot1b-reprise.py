# SECOND CONTRÔLE, lot 1b : M1 (page rechargée), M3 (noms en double), M4 (deux onglets, stock) ; la veille (M8) est au lot 1c,
# et les suites du lot 1a (« Passer cette attente » touché deux fois, suppressions en deux touchers, bouton retour après « Garder »).
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c2o', 'c2-outils.py')
from c2o import *

L = '1b'
CACHER = "(v) => { Object.defineProperty(document, 'visibilityState', { value: v, configurable: true }); Object.defineProperty(document, 'hidden', { value: v === 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"


def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
    return b[0], b[1]


def double(p, sel, ecart_ms=0):
    p.wait_for_timeout(450); x, y = centre(p, sel); p.touchscreen.tap(x, y)
    if ecart_ms: p.wait_for_timeout(ecart_ms)
    p.touchscreen.tap(x, y); p.wait_for_timeout(450)


def recharger(s):
    p = s.page
    p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_selector('#liste-epreuves'); p.wait_for_timeout(150)
    return s.texte('#match-interrompu'), s.texte('#btn-match-reprendre'), p.evaluate('location.hash')


with sync_playwright() as pw:
    # ---------- Suite de I1 : « Passer cette attente » touché deux fois ----------
    for ident, ecart in (('830', 0), ('830', 150), ('821', 150)):
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident)
        pos = p.evaluate("[...document.querySelectorAll('#min-actions button')].map(b => [b.textContent, Math.round(b.getBoundingClientRect().top), Math.round(b.getBoundingClientRect().bottom)])")
        double(p, '#btn-min-passer', ecart); m = s.m(); fond = p.evaluate("getComputedStyle(document.getElementById('minuteur-cours')).backgroundColor")
        pos2 = p.evaluate("[...document.querySelectorAll('#min-actions button')].map(b => [b.textContent, Math.round(b.getBoundingClientRect().top), Math.round(b.getBoundingClientRect().bottom)])")
        sons_j = [x['son'] for x in s.sons()]
        if ident == '830' and ecart == 150: s.cap('c2-passer-double-830')
        note(L, f'I1 (suite) épreuve {ident}, toucher double ({"collé" if not ecart else "à 150 ms"}) sur « Passer cette attente » pendant la préparation : on doit être au chargement (1 min)', m['i'] == 1 and m['mot'] == 'CHARGEZ', f"étape {m['i'] + 1} {m['mot']}, reste {m['reste_ms'] / 1000:.1f} s, tir permis : {m['tir']}, fond {fond}, sons demandés : {sons_j} ; boutons avant {pos} ; après {pos2}")
        s.fermer()
    # sur le chargement d'une série sur gongs : le second toucher ne doit rien faire
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); p.tap('#btn-min-passer'); p.wait_for_timeout(100)
    double(p, '#btn-min-passer', 150); m = s.m()
    note(L, 'I1 (suite) toucher double sur « Passer cette attente » pendant le chargement : « attention », ni pause ni arrêt armé', m['mot'] == 'ATTENTION' and not m['pause'] and not m['arret'], f"étape {m['mot']}, pause {m['pause']}, arrêt armé {m['arret']}")
    s.fermer()

    # ---------- M1 : page rechargée ----------
    def cas(nom, cond, att_ban, att_bouton, att_mot, att_i, att_coups, avant=None, valider_avant=False, pause=False, deux_fois=False):
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('830')
        s.jusqua(cond, tombes=[0, 1])
        if avant: s.avancer(avant)
        if valider_avant: s.gongs([2, 3, 4]); s.valider()
        if pause: p.wait_for_timeout(420); p.tap('#btn-min-pause'); p.wait_for_timeout(100)
        m0 = s.m(); p.wait_for_timeout(200)
        ban, bouton, adr = recharger(s)
        if deux_fois: ban, bouton, adr = recharger(s)
        d = f"avant : étape {m0['i'] + 1} {m0['mot']}, {m0['coups']} coups, {len(m0['series'])} série(s) notée(s) ; liste : « {ban} » ; adresse {adr}"
        if ban is None:
            note(L, f'M1 page rechargée {nom}', False, d); s.fermer(); return None
        p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(450); m1 = s.m()
        d += f" ; reprise : étape {m1['i'] + 1} {m1['mot']} ({m1['detail']}), {m1['coups']} coups, {len(m1['series'])} série(s), gongs à noter : {p.query_selector('#btn-gongs-valider') is not None}, reste {m1['reste_ms']}"
        ok = (att_ban in ban) and bouton == att_bouton and m1['mot'] == att_mot and m1['i'] == att_i and m1['coups'] == att_coups and adr == '#/minuteur'
        note(L, f'M1 page rechargée {nom}', ok, d)
        return s

    x = cas('pendant la préparation (20 s écoulées)', lambda m: m['mot'] == 'PRÉPARATION', 'Reprise à la préparation.', 'Reprendre le match', 'PRÉPARATION', 0, 0, avant=20000)
    if x:
        m = x.m(); note(L, 'M1 préparation reprise : elle repart de 5 minutes entières', 'constat', f"reste {m['reste_ms'] / 1000:.0f} s (20 s avaient déjà passé)"); x.fermer()
    x = cas('pendant le premier chargement (essais)', lambda m: m['mot'] == 'CHARGEZ', 'Reprise au chargement : Essais : 5 coups en 3 min.', 'Reprendre le match', 'CHARGEZ', 1, 0, avant=10000)
    if x: x.fermer()
    x = cas('pendant le « tirez » des essais (100 s écoulées)', lambda m: m['mot'] == 'TIREZ', 'Reprise au chargement : Essais : 5 coups en 3 min.', 'Reprendre le match', 'CHARGEZ', 1, 0, avant=100000)
    if x: x.fermer()
    x = cas('sur le « stop » des essais', lambda m: m['mot'] == 'STOP', 'Reprise après « Essais ».', 'Reprendre le match', 'STOP', 3, 5)
    if x: x.fermer()
    x = cas('pendant « attention » (vitesse 20 s, série 1)', lambda m: m['mot'] == 'ATTENTION', 'Reprise au chargement : Vitesse 20 s, série 1 sur 2 : 5 coups en 20 s.', 'Reprendre le match', 'CHARGEZ', 7, 15, avant=3000)
    if x: x.fermer()
    x = cas('pendant « tirez » (vitesse 20 s, série 1)', lambda m: m['mot'] == 'TIREZ' and m['i'] == 9, 'Reprise au chargement : Vitesse 20 s, série 1 sur 2 : 5 coups en 20 s.', 'Reprendre le match', 'CHARGEZ', 7, 15, avant=12000)
    if x:
        m = x.jusqua(lambda m: m['mot'] == 'STOP' and m['i'] == 10)
        note(L, 'M1 série rejouée après un rechargement en plein « tirez » : 20 coups au « stop », comptés une fois', m['coups'] == 20, m['coups']); x.fermer()
    x = cas('pendant « tirez », minuteur en pause', lambda m: m['mot'] == 'TIREZ' and m['i'] == 9, 'Reprise au chargement', 'Reprendre le match', 'CHARGEZ', 7, 15, avant=5000, pause=True)
    if x: x.fermer()
    x = cas('sur un « stop » avant d\'avoir noté les gongs (vitesse 20 s, série 1)', lambda m: m['mot'] == 'STOP' and m['i'] == 10, 'Tu en étais aux gongs de « Vitesse 20 s, série 1 sur 2 ».', 'Reprendre : noter les gongs', 'STOP', 10, 20)
    if x:
        p = x.page; a_noter = p.query_selector('#btn-gongs-valider') is not None
        x.gongs([0, 1, 2, 3]); x.valider(); m = x.m()
        note(L, 'M1 reprise sur ce « stop » : les gongs se notent tout de suite, sans rejouer la série ; 20 coups', a_noter and m['valide'] and len(m['series']) == 1 and sum(m['series'][0]['tombes']) == 4 and m['coups'] == 20, x.texte('#gongs-notes'))
        x.cap('c2-M1-reprise-gongs')
        x.finir(tombes=[0]); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = x.bd()['magasins']['matchs']
        note(L, 'M1 ce match mené au bout après reprise : 1 match, 35 coups, 4 séries, complet', len(mm) == 1 and mm[0]['coups'] == 35 and len(mm[0]['series']) == 4 and mm[0]['complet_tir'] is True and [sum(z['tombes']) for z in mm[0]['series']] == [4, 1, 1, 1], f"{mm[0]['coups']} coups, gongs {[sum(z['tombes']) for z in mm[0]['series']]}")
        x.fermer()
    x = cas('deux fois de suite sur un « stop » avant d\'avoir noté les gongs', lambda m: m['mot'] == 'STOP' and m['i'] == 10, 'Tu en étais aux gongs', 'Reprendre : noter les gongs', 'STOP', 10, 20, deux_fois=True)
    if x: x.fermer()
    x = cas('sur un « stop » après avoir noté les gongs', lambda m: m['mot'] == 'STOP' and m['i'] == 10, 'Reprise après « Vitesse 20 s, série 1 sur 2 ».', 'Reprendre le match', 'STOP', 10, 20, valider_avant=True)
    if x:
        m = x.m(); note(L, 'M1 reprise sur un « stop » déjà noté : gongs gardés (3), pas redemandés', m['valide'] and sum(m['series'][0]['tombes']) == 3 and x.page.query_selector('#btn-gongs-valider') is None, x.texte('#min-saisie'))
        # un autre match démarré alors que celui-ci attend
        p = x.page; p.wait_for_timeout(450); p.go_back(); p.wait_for_selector('#match-interrompu'); x.sans_voile()
        p.tap('[data-epreuve="821"]'); p.wait_for_selector('.feuille'); avert = x.texte('.feuille')
        p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(450)
        p.tap('#btn-min-arreter'); p.wait_for_timeout(500); p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves'); p.wait_for_timeout(200)
        reste = x.reglage('match_en_cours')
        note(L, 'un match 830 attend (1 série notée) ; on démarre une épreuve 821 puis on l\'arrête aussitôt : le match 830 est-il encore proposé ?', reste is not None and reste.get('epreuve') == '830', f"match en attente : {reste and reste.get('epreuve')} ; bannière : {x.texte('#match-interrompu')} ; la feuille de l'épreuve prévenait-elle ? « {'attend' in avert or 'en cours' in avert} »")
        x.fermer()
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('830'); s.finir(tombes=[0, 1]); ban, bouton, adr = recharger(s)
    note(L, 'M1 page rechargée sur le résultat : « Voir le résultat », le tir est dit fini', ban and 'Le tir est fini : il reste à garder le résultat.' in ban and bouton == 'Voir le résultat', ban)
    p.tap('#btn-match-reprendre'); p.wait_for_selector('#btn-match-garder'); t = s.texte('#match-total')
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs']
    note(L, 'M1 résultat retrouvé puis gardé : 40 sur 200, 35 coups, brouillon effacé', t == '40 sur 200' and len(mm) == 1 and mm[0]['coups'] == 35 and s.reglage('match_en_cours') is None and p.evaluate('location.hash') == '#/minuteur', f"{t} ; {s.texte('#minuteur-annonce')}")
    # bouton retour après « Garder », parcours simple : Tir → Minuteur → match → Garder → retour
    s.fermer()
    s = S(pw); p = s.ouvrir('#/cible'); p.wait_for_selector('[data-cible="c50"]'); p.tap('[data-cible="c50"]'); p.wait_for_selector('#btn-essai')
    p.tap('nav.onglets a[href="#/minuteur"]'); p.wait_for_selector('#liste-epreuves'); s.demarrer_epreuve('821'); s.finir(); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    a1 = p.evaluate('location.hash'); p.go_back(); p.wait_for_timeout(500); a2 = s.etat()['route']
    note(L, 'après « Garder » : liste du minuteur ; un seul appui sur le bouton retour ramène à l\'onglet Tir (pas dans le match fini)', a1 == '#/minuteur' and a2 == '#/tir', f'{a1} puis {a2}')
    p.go_forward(); p.wait_for_timeout(500); a3 = s.etat()['route']; p.go_forward(); p.wait_for_timeout(500); a4 = p.evaluate('location.hash')
    note(L, 'bouton « suivant » deux fois ensuite : liste du minuteur, jamais le plein écran d\'un match fini', a3 == '#/minuteur' and a4 == '#/minuteur' and p.query_selector('#minuteur-cours') is None and len(s.bd()['magasins']['matchs']) == 1, f'{a3} puis {a4}')
    note(L, 'M1 et bouton retour : console', not s.logs, s.logs[:4])
    s.fermer()

    # ---------- M9 (suite) : les autres suppressions sous un toucher double ----------
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.finir(); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); s.sans_voile()
    p.tap('[data-match]'); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.eval_on_selector('.feuille [data-action="supprimer"]', 'e => e.scrollIntoView({block: "center"})'); double(p, '.feuille [data-action="supprimer"]', 150)
    n = len(s.bd()['magasins']['matchs'])
    note(L, 'toucher double (150 ms) sur « Supprimer ce match » : le match est-il encore là ?', n == 1, f'{n} match(s) restant(s) (ce comportement existait déjà à la bêta 4 pour les fiches)')
    s.fermer()

    # ---------- M3 : deux programmes du même nom ----------
    s = S(pw); p = s.ouvrir()
    for ecart in (0, 60):
        p.tap('[data-epreuve="830"]'); p.wait_for_selector('.feuille [data-action="copier"]'); double(p, '.feuille [data-action="copier"]', ecart); s.sans_voile()
    noms = sorted(x['nom'] for x in s.bd()['magasins']['minuteur_programmes'])
    note(L, 'M3 toucher double collé, puis à 60 ms, sur « Copier en programme libre » : une copie à chaque fois, deux noms différents', noms == ['830, à ma façon', '830, à ma façon (2)'], noms)
    q = s.nouvelle(); s.ouvrir(page=q)                       # second onglet, ouvert maintenant
    q.tap('#btn-programme-ajouter'); q.wait_for_selector('#prog-nom'); q.fill('#prog-nom', 'Depuis B'); q.tap('.feuille [data-action="garder"]'); q.wait_for_function("!document.querySelector('.voile')")
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'depuis b'); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(450)
    err = s.texte('#prog-nom-erreur'); ouverte = s.feuille_ouverte()
    if ouverte: p.tap('.feuille [data-action="fermer"]'); s.sans_voile()
    q.tap('[data-epreuve="821"]'); q.wait_for_selector('.feuille [data-action="copier"]'); q.tap('.feuille [data-action="copier"]'); q.wait_for_function("!document.querySelector('.voile')")
    p.tap('[data-epreuve="821"]'); p.wait_for_selector('.feuille [data-action="copier"]'); p.tap('.feuille [data-action="copier"]'); s.sans_voile()   # la liste du premier onglet ne connaît pas la copie du second
    noms = sorted(x['nom'] for x in s.bd()['magasins']['minuteur_programmes'])
    note(L, 'M3 deux onglets : le même nom donné dans le second est refusé avec un message ; deux copies du 821 prennent deux noms', ouverte and err and 'déjà' in err and len(noms) == len(set(n.lower() for n in noms)) == 5, f'message : {err} ; programmes : {noms}')
    q.close(); s.fermer()

    # ---------- M4 : même match repris et gardé dans deux onglets ----------
    s = S(pw); p = s.ouvrir('#/materiel'); p.wait_for_selector('#btn-arme-ajouter'); s.lot('Lot c2', stock='100'); s.sans_voile()
    lot_id = s.bd()['magasins']['munitions'][0]['id']; s.arme('Arme c2', lot=lot_id); s.sans_voile()
    s.aller('#/minuteur', '#liste-epreuves'); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.gongs([0]); s.valider()
    q = s.nouvelle(); s.ouvrir(page=q); banq = s.texte('#match-interrompu', q)
    q.tap('#btn-match-reprendre'); q.wait_for_selector('#minuteur-cours'); s.finir(tombes=[0, 1], page=q); stq = s.texte('#match-stock', q)
    q.tap('#btn-match-garder'); q.wait_for_selector('#liste-matchs'); annq = s.texte('#minuteur-annonce', q); stock1 = s.bd()['magasins']['munitions'][0]['stock']
    s.finir(tombes=[0, 1, 2]); stp = s.texte('#match-stock'); totp = s.texte('#match-total')
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-epreuves'); p.wait_for_timeout(300); annp = s.texte('#minuteur-annonce'); bd = s.bd()
    mm = bd['magasins']['matchs']
    note(L, 'M4 même match fini et gardé dans deux onglets : un seul match, 50 cartouches sorties une seule fois (100 → 50), le second onglet le dit', len(mm) == 1 and stock1 == 50 and bd['magasins']['munitions'][0]['stock'] == 50 and annp == 'Ce match était déjà gardé.' and s.reglage('match_en_cours') is None, f"second onglet : « {annq} » ; premier onglet ensuite : « {annp} » ; {len(mm)} match(s), stock {bd['magasins']['munitions'][0]['stock']}")
    note(L, 'M4 le résultat du premier onglet annonçait pourtant une sortie de cartouches et un autre score, perdus sans autre explication', 'constat', f"avant de garder, premier onglet : {totp}, « {stp} » ; match gardé : total {mm[0]['total']}, gongs {[sum(z['tombes']) for z in mm[0]['series']]}")
    note(L, 'M4 : console', not s.logs, s.logs[:4])
    q.close(); s.fermer()

sauver('c2-lot1b-resultats.json')
