# SECOND CONTRÔLE, lot 1c : M8, téléphone en veille (onglet caché, horloge avancée d'un coup, onglet revenu).
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c2o', 'c2-outils.py')
from c2o import *

L = '1c'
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
    # ---------- M8 : téléphone en veille ----------
    def veille(ident, cond, avant_ms, saut_ms, nom, att_mot, att_coups, att_note, att_son=None, att_reste=None, apres=None):
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident)
        s.jusqua(cond)
        if avant_ms: s.avancer(avant_ms)
        m0 = s.m(); n0 = len(s.sons()); a0 = len(s.audio())
        p.evaluate(CACHER, 'hidden'); p.clock.fast_forward(saut_ms); p.evaluate(CACHER, 'visible'); p.wait_for_timeout(300)
        m1 = s.m(); j = s.sons()[n0:]; a = s.audio()[a0:]; det = s.texte('#min-detail'); fond = p.evaluate("document.getElementById('minuteur-cours').className")
        d = f"avant : étape {m0['i'] + 1} {m0['mot']} ({'attente du tireur' if m0['reste_ms'] is None else str(round(m0['reste_ms'] / 1000)) + ' s restantes'}), {m0['coups']} coups ; veille de {saut_ms / 1000:.0f} s ; au réveil : étape {m1['i'] + 1} {m1['mot']}, reste {None if m1['reste_ms'] is None else round(m1['reste_ms'] / 1000, 1)} s, {m1['coups']} coups, {fond.replace('minuteur-cours ', '')} ; « {det} » ; sons : {[(x['son'], x['ok'], x['pourquoi'][:22]) for x in j]} ; audio : {[round(x.get('hz', 0)) for x in a]}"
        ok = m1['mot'] == att_mot and m1['coups'] == att_coups and (('veille' in det) == att_note)
        if att_son is not None: ok = ok and (len(a) > 0) == att_son
        if att_reste is not None: ok = ok and m1['reste_ms'] is not None and abs(m1['reste_ms'] / 1000 - att_reste) < 1.2
        note(L, f'M8 {ident} veille {nom}', ok, d)
        if apres: apres(s, m1)
        s.fermer()

    def suite_normale(s, m1):
        # après le retour au chargement : la série se déroule normalement et se compte une fois
        m = s.jusqua(lambda m: m['mot'] == 'STOP'); note(L, 'M8 après le réveil au chargement, la série reprend son cours : « stop », coups comptés une fois', m['coups'] == (5 if m['i'] == 3 else m['coups']) and 'veille' not in (s.texte('#min-detail') or ''), f"étape {m['i'] + 1} {m['mot']}, {m['coups']} coups")

    veille('830', lambda m: m['mot'] == 'PRÉPARATION', 10000, 3600000, 'd\'une heure pendant la préparation : retour au chargement des essais, 0 coup', 'CHARGEZ', 0, True, att_son=True, att_reste=60, apres=suite_normale)
    veille('830', lambda m: m['mot'] == 'PRÉPARATION', 10000, 320000, 'de 5 min 20 pendant la préparation (réveil en plein chargement) : chargement, à l\'heure', 'CHARGEZ', 0, False, att_reste=30)
    veille('821', lambda m: m['mot'] == 'CHARGEZ' and m['i'] == 5, 2000, 59500, 'de 59,5 s pendant le chargement (réveil 1,5 s après « attention ») : « attention » montré, à l\'heure', 'ATTENTION', 10, False, att_reste=5.5)
    veille('821', lambda m: m['mot'] == 'CHARGEZ' and m['i'] == 5, 2000, 63000, 'de 63 s pendant le chargement (réveil 5 s après « attention ») : retour au chargement', 'CHARGEZ', 10, True, att_son=True, att_reste=60)
    veille('821', lambda m: m['mot'] == 'CHARGEZ' and m['i'] == 5, 2000, 66500, 'de 66,5 s pendant le chargement (réveil 1,5 s après « tirez ») : « tirez » montré sans son', 'TIREZ', 10, False, att_son=False, att_reste=28.5)
    veille('821', lambda m: m['mot'] == 'CHARGEZ' and m['i'] == 5, 2000, 75000, 'de 75 s pendant le chargement (réveil 10 s après « tirez ») : retour au chargement, aucun coup compté', 'CHARGEZ', 10, True, att_son=True, att_reste=60)
    veille('821', lambda m: m['mot'] == 'CHARGEZ' and m['i'] == 5, 2000, 600000, 'de 10 min pendant le chargement (« tirez » passé en entier) : retour au chargement, aucun coup compté', 'CHARGEZ', 10, True, att_son=True, att_reste=60, apres=suite_normale)
    veille('821', lambda m: m['mot'] == 'ATTENTION' and m['i'] == 6, 2000, 60000, 'de 60 s pendant « attention » (« tirez » passé sans être vu) : retour au chargement, aucun coup compté', 'CHARGEZ', 10, True, att_son=True, att_reste=60)
    veille('821', lambda m: m['mot'] == 'ATTENTION' and m['i'] == 6, 2000, 6500, 'de 6,5 s pendant « attention » (réveil 1,5 s après « tirez ») : « tirez » montré sans son', 'TIREZ', 10, False, att_son=False, att_reste=28.5)
    veille('821', lambda m: m['mot'] == 'TIREZ' and m['i'] == 7, 5000, 10000, 'de 10 s pendant « tirez » : toujours « tirez », à l\'heure', 'TIREZ', 10, False, att_reste=15)
    veille('821', lambda m: m['mot'] == 'TIREZ' and m['i'] == 7, 5000, 600000, 'de 10 min pendant « tirez » (le tireur a tiré) : « stop », 20 coups comptés, pas de son en retard', 'STOP', 20, False, att_son=False)
    veille('830', lambda m: m['mot'] == 'TIREZ' and m['i'] == 2, 5000, 600000, 'de 10 min pendant le « tirez » des essais : « stop », 5 coups', 'STOP', 5, False, att_son=False)
    veille('830', lambda m: m['mot'] == 'CHARGEZ' and m['i'] == 1, 2000, 100000, 'de 100 s pendant le chargement des essais (réveil 42 s après « tirez », sans « attention » dans cette série) : retour au chargement', 'CHARGEZ', 0, True, att_son=True, att_reste=60)
    veille('821', lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs', 0, 3600000, 'd\'une heure sur un « stop » : rien ne bouge', 'STOP', 20, False)
    # programme libre : pas de retour en arrière, il va au bout
    s = S(pw); p = s.ouvrir(); p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Veille'); p.tap('.feuille [data-action="garder"]'); s.sans_voile()
    p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); s.avancer(8000)
    p.evaluate(CACHER, 'hidden'); p.clock.fast_forward(3600000); p.evaluate(CACHER, 'visible'); p.wait_for_timeout(300); m = s.m()
    note(L, 'M8 programme libre, veille d\'une heure : « terminé », sans erreur', m['mot'] == 'TERMINÉ' and not s.logs, f"{m['mot']} {s.logs[:2]}")
    s.fermer()
sauver('c2-lot1c-resultats.json')
