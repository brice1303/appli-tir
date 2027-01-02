# Lot E : touchers doubles, bouton retour, changement d'adresse, deux onglets, onglet caché et saut d'horloge, navigateur sans stockage.
import sys; sys.path.insert(0, '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5')
from outils import *

L = 'E'


def jusqua(s, cond, maxi=300, tombes=None, page=None):
    p = page or s.page
    for _ in range(maxi):
        if p.query_selector('#minuteur-cours') is None: return None
        m = s.m(p)
        if m is None: return None
        if cond(m): return m
        if m['attente'] is None:
            if p.query_selector('#btn-min-passer'): p.tap('#btn-min-passer')
            else: s.avancer(int(m['reste_ms']) + 60, p)
        else:
            if m['attente'] == 'gongs' and not m['valide']:
                if tombes:
                    for i in tombes: p.tap(f'[data-gong="{i}"]')
                p.tap('#btn-gongs-valider'); p.wait_for_selector('#btn-min-suite')
            p.tap('#btn-min-suite')
        p.wait_for_timeout(25)
    raise RuntimeError('jusqua')


def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
    return b[0], b[1]


def double(p, sel, ecart_ms=0):
    """Deux vrais touchers au même endroit de l'écran, l'un derrière l'autre (ou à ecart_ms d'écart)."""
    x, y = centre(p, sel)
    p.touchscreen.tap(x, y)
    if ecart_ms: p.wait_for_timeout(ecart_ms)
    p.touchscreen.tap(x, y)
    p.wait_for_timeout(350)


def boutons(p): return p.evaluate("[...document.querySelectorAll('#min-actions button')].map(b => b.textContent)")


with sync_playwright() as pw:
    # ---------- Touchers doubles ----------
    for ecart in (0, 150):
        e = f'toucher double ({"collé" if not ecart else "à 150 ms"})'
        s = S(pw); p = s.ouvrir()
        # Démarrer l'épreuve
        p.tap('[data-epreuve="821"]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); double(p, '.feuille [data-action="demarrer"]', ecart)
        m = s.m(); j = s.sons()
        note(L, f'{e} sur « Démarrer l\'épreuve » : un seul déroulement, à l\'étape 1', m is not None and m['i'] == 0 and len(m['entrees']) == 1 and not m['pause'], f"étape {m['i'] + 1 if m else None} {m['mot'] if m else None}, pause : {m['pause'] if m else None}, boutons : {boutons(p) if m else None}, entrées : {len(m['entrees']) if m else None}")
        jusqua(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs')
        for i in (0, 1, 2): p.tap(f'[data-gong="{i}"]')
        # Valider
        i0 = s.m()['i']; double(p, '#btn-gongs-valider', ecart); m = s.m()
        d = f"étape {m['i'] + 1} {m['mot']}, validée : {m['valide']}, séries notées : {len(m['series'])}, pause : {m['pause']}, boutons : {boutons(p)}"
        note(L, f'{e} sur « Valider » les gongs : la série reste à l\'écran, validée, corrigeable', m['i'] == i0 and m['valide'] and len(m['series']) == 1, d)
        if ecart == 0: s.cap('E_double_valider')
        # remise en état : aller à un stop validé
        if m['i'] != i0 or not m['valide']:
            if m['pause']: p.tap('#btn-min-reprendre')
            jusqua(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs' and m['i'] > i0)
            p.tap('#btn-gongs-valider'); p.wait_for_selector('#btn-min-suite')
        i0 = s.m()['i']; double(p, '#btn-min-suite', ecart); m = s.m()
        d = f"étape {m['i'] + 1} {m['mot']}, pause : {m['pause']}, reste {m['reste_ms']}, boutons : {boutons(p)}"
        note(L, f'{e} sur « Série suivante » : chargement de la série suivante, ni en pause ni passé', m['i'] == i0 + 1 and m['mot'] == 'CHARGEZ' and not m['pause'], d)
        if m['pause']: p.tap('#btn-min-reprendre')
        # dernier stop : « Voir le résultat » puis « Garder »
        jusqua(s, lambda m: m['mot'] == 'STOP' and m['i'] == m['n'] - 1)
        if p.query_selector('#btn-gongs-valider'): p.tap('#btn-gongs-valider'); p.wait_for_selector('#btn-min-suite')
        double(p, '#btn-min-suite', ecart); p.wait_for_timeout(200)
        ou = 'résultat' if p.query_selector('#btn-match-garder') else ('liste' if p.query_selector('#liste-epreuves') else 'autre')
        nb = len(s.bd()['magasins']['matchs'])
        note(L, f'{e} sur « Voir le résultat » : on arrive sur le résultat, rien n\'est gardé ni jeté sans le dire', ou == 'résultat' and nb == 0, f"écran : {ou}, matchs gardés : {nb}, annonce : {s.texte('#minuteur-annonce')}")
        if ou != 'résultat':
            if p.query_selector('#btn-match-reprendre'): p.tap('#btn-match-reprendre'); p.wait_for_selector('#btn-match-garder')
        if p.query_selector('#btn-match-garder'):
            double(p, '#btn-match-garder', ecart); p.wait_for_timeout(300)
        nb = len(s.bd()['magasins']['matchs'])
        note(L, f'{e} sur « Garder ce match » : un seul match gardé', nb == 1, f'{nb} match(s) ; écran : {"feuille ouverte : " + s.texte("#feuille-titre") if p.query_selector(".voile") else "liste"}')
        if p.query_selector('.voile'): p.keyboard.press('Escape'); p.wait_for_timeout(100)
        # Enregistrer un programme
        p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Double'); p.eval_on_selector('.feuille [data-action="garder"]', 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(100)
        double(p, '.feuille [data-action="garder"]', ecart); p.wait_for_timeout(300)
        pr = s.bd()['magasins']['minuteur_programmes']
        note(L, f'{e} sur « Enregistrer » un programme : un seul programme créé', len(pr) == 1, f"{len(pr)} programme(s) : {[x['nom'] for x in pr]} ; écran : {'minuteur lancé' if p.query_selector('#minuteur-cours') else ('feuille : ' + s.texte('#feuille-titre') if p.query_selector('.voile') else 'liste')}")
        if p.query_selector('#minuteur-cours'): p.tap('#btn-min-arreter'); p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves')
        if p.query_selector('.voile'): p.keyboard.press('Escape'); p.wait_for_timeout(100)
        # Copier en programme libre
        p.tap('[data-epreuve="830"]'); p.wait_for_selector('.feuille [data-action="copier"]'); double(p, '.feuille [data-action="copier"]', ecart); p.wait_for_timeout(300)
        pr = [x['nom'] for x in s.bd()['magasins']['minuteur_programmes'] if x['nom'].startswith('830')]
        note(L, f'{e} sur « Copier en programme libre » : une seule copie', len(pr) == 1, pr)
        note(L, f'{e} : aucune erreur dans la console', not s.logs, s.logs[:4])
        s.fermer()

    # ---------- Bouton retour, changement d'adresse ----------
    s = S(pw); p = s.ouvrir('#/tir'); p.wait_for_timeout(200)
    p.tap('nav.onglets a[href="#/minuteur"]'); p.wait_for_selector('#liste-epreuves'); s.demarrer_epreuve('821')
    jusqua(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs');
    for i in (0, 5): p.tap(f'[data-gong="{i}"]')
    p.tap('#btn-gongs-valider'); p.wait_for_selector('#btn-min-suite'); p.tap('#btn-min-suite'); p.wait_for_timeout(100)
    s.avancer(20000)   # en plein chargement de la série suivante
    p.go_back(); p.wait_for_timeout(400)
    e1 = s.etat(); visible = p.query_selector('#minuteur-cours') is not None
    n0 = len(s.sons()); s.avancer(120000); n1 = len(s.sons())
    note(L, 'bouton retour en plein match : l\'appli revient à l\'écran précédent, le minuteur se tait', e1['route'] == '#/tir' and not visible and n1 == n0, f"route {e1['route']}, plein écran encore là : {visible}, sons demandés ensuite : {n1 - n0} (aucune demande de confirmation avant de quitter)")
    p.go_forward(); p.wait_for_selector('#liste-epreuves'); b = s.texte('#match-interrompu')
    note(L, 'retour sur le minuteur : le match attend, « 1 série sur gongs notée »', b is not None and '1 série sur gongs notée' in b, b)
    p.tap('#btn-match-reprendre'); p.wait_for_timeout(200); m = s.m()
    note(L, 'reprise après le bouton retour : chargement de la série suivante, 20 coups, gongs gardés', m and m['mot'] == 'CHARGEZ' and m['coups'] == 20 and len(m['series']) == 1 and sum(m['series'][0]['tombes']) == 2, f"étape {m['i'] + 1} {m['mot']} ({m['detail']}), {m['coups']} coups")
    jusqua(s, lambda m: m['mot'] == 'TIREZ'); s.avancer(5000)
    p.evaluate("location.hash = '#/materiel'"); p.wait_for_selector('#btn-arme-ajouter'); n0 = len(s.sons()); s.avancer(60000)
    note(L, 'changement d\'adresse en plein « tirez » : écran Matériel affiché, minuteur arrêté sans bruit', s.etat()['route'] == '#/materiel' and p.query_selector('#minuteur-cours') is None and len(s.sons()) == n0, '')
    p.evaluate("location.hash = '#/minuteur'"); p.wait_for_selector('#match-interrompu'); p.tap('#btn-match-reprendre'); p.wait_for_timeout(200); m = s.m()
    note(L, 'reprise après changement d\'adresse en plein « tirez » : retour au chargement de cette série, coups non doublés', m['mot'] == 'CHARGEZ' and m['coups'] == 20, f"étape {m['i'] + 1} {m['mot']}, {m['coups']} coups")
    # adresse inconnue pendant le déroulement
    p.evaluate("location.hash = '#/nimporte'"); p.wait_for_timeout(400)
    note(L, 'adresse inconnue en plein déroulement : retour à l\'accueil sans erreur', s.etat()['route'] == '#/tir' and not s.logs, f"{s.etat()['route']} {s.logs[:3]}")
    s.fermer()

    # ---------- Deux onglets ----------
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821')
    jusqua(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); p.tap('[data-gong="0"]'); p.tap('#btn-gongs-valider'); p.wait_for_selector('#btn-min-suite')
    q = s.nouvelle(); s.ouvrir(page=q); bq = s.texte('#match-interrompu', q)
    note(L, 'second onglet pendant un match : il propose de reprendre le match du premier', 'constat', bq)
    q.tap('#btn-match-reprendre'); q.wait_for_timeout(200)
    jusqua(s, lambda m: False, page=q); q.wait_for_selector('#btn-match-garder'); q.tap('#btn-match-garder'); q.wait_for_selector('#liste-matchs')
    jusqua(s, lambda m: False); p.wait_for_selector('#btn-match-garder'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    mm = s.bd()['magasins']['matchs']
    note(L, 'même match fini et gardé dans les deux onglets : combien de matchs dans « Mes matchs » ?', len(mm) == 1, f"{len(mm)} matchs, même heure de début : {len(set(x['debut_le'] for x in mm)) == 1} ; totaux {[x['total'] for x in mm]}")
    # programme créé dans un onglet, vu dans l'autre après retour sur l'écran
    q.tap('#btn-programme-ajouter'); q.wait_for_selector('#prog-nom'); q.fill('#prog-nom', 'Depuis B'); q.tap('.feuille [data-action="garder"]'); q.wait_for_timeout(250)
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'depuis b'); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(250)
    noms = [x['nom'] for x in s.bd()['magasins']['minuteur_programmes']]
    note(L, 'deux onglets : le même nom de programme donné dans chacun (liste pas à jour dans le premier)', 'constat', f'programmes gardés : {noms}')
    note(L, 'deux onglets : aucune erreur dans la console', not s.logs, s.logs[:4])
    s.fermer()

    # ---------- Onglet caché, saut d'horloge ----------
    CACHER = "(v) => { Object.defineProperty(document, 'visibilityState', { value: v, configurable: true }); Object.defineProperty(document, 'hidden', { value: v === 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821')
    jusqua(s, lambda m: m['mot'] == 'STOP' and m['attente'] is not None); p.tap('#btn-min-suite'); p.wait_for_timeout(60)   # chargement de la série 1 sur gongs
    m0 = s.m(); p.evaluate(CACHER, 'hidden'); n0 = len(s.sons()); a0 = len(s.audio())
    p.clock.fast_forward(70000)    # 70 s d'un coup : chargement (60) + attention (7) passés, 3 s dans « tirez »
    p.evaluate(CACHER, 'visible'); p.wait_for_timeout(250); m1 = s.m(); j = s.sons()[n0:]; a = s.audio()[a0:]
    note(L, 'onglet caché 70 s pendant le chargement : au retour l\'écran est sur TIREZ avec 27 s, à l\'heure', m1['mot'] == 'TIREZ' and abs(m1['reste_ms'] - 27000) < 600 and 'permis' in p.get_attribute('#minuteur-cours', 'class'), f"{m0['mot']} → {m1['mot']}, reste {m1['reste_ms']:.0f} ms")
    note(L, 'étape découverte en retard : pas de son « tirez » joué après coup', not a and any('retard' in x['pourquoi'] for x in j), f'{j} ; audio : {a}')
    s.avancer(27100); m2 = s.m()
    note(L, 'après le retour : « stop » à l\'heure prévue (pas de décalage)', m2['mot'] == 'STOP', m2['mot'])
    # grand saut pendant un « stop » : rien ne bouge
    p.clock.fast_forward(3600000); p.wait_for_timeout(150); m3 = s.m()
    note(L, 'une heure d\'un coup pendant un « stop » : l\'appli attend toujours', m3['i'] == m2['i'] and m3['mot'] == 'STOP', '')
    s.fermer()
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('830'); s.avancer(10000)
    p.evaluate(CACHER, 'hidden'); p.clock.fast_forward(3600000); p.evaluate(CACHER, 'visible'); p.wait_for_timeout(250); m = s.m()
    note(L, 'une heure d\'un coup pendant la préparation (téléphone verrouillé) : où en est l\'appli ?', 'constat', f"étape {m['i'] + 1} {m['mot']}, {m['coups']} coups comptés comme tirés, écran : {s.texte('#min-detail')} ; boutons : {boutons(p)}")
    s.cap('E_saut_une_heure')
    p.tap('#btn-min-arreter'); p.tap('#btn-min-arreter'); p.wait_for_timeout(300)
    note(L, 'après ce saut, « Arrêter » mène au résultat d\'un match de 5 coups que personne n\'a tirés', 'constat', s.texte('main')[:260] if p.query_selector('#btn-match-garder') else 'liste')
    s.fermer()
    # pause puis saut
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('830'); s.avancer(10000); p.tap('#btn-min-pause'); r0 = s.m()['reste_ms']
    p.evaluate(CACHER, 'hidden'); p.clock.fast_forward(3600000); p.evaluate(CACHER, 'visible'); p.wait_for_timeout(200); m = s.m()
    note(L, 'en pause, une heure d\'un coup : toujours en pause, même temps restant', m['pause'] and abs(m['reste_ms'] - r0) < 300, f"{r0:.0f} → {m['reste_ms']:.0f}")
    note(L, 'sauts d\'horloge : aucune erreur dans la console', not s.logs, s.logs[:4])
    s.fermer()

    # ---------- Navigateur qui refuse IndexedDB ----------
    s = S(pw)
    s.page.add_init_script("Object.defineProperty(window, 'indexedDB', { get() { return undefined; }, configurable: true });")
    p = s.ouvrir('#/tir'); p.wait_for_timeout(300)
    msg = s.texte('#sans-stockage')
    note(L, 'sans stockage : l\'accueil prévient que rien ne sera gardé', bool(msg), msg)
    s.aller('#/minuteur', '#liste-epreuves')
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'En mémoire'); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(250)
    ok_prog = 'En mémoire' in (s.texte('#liste-programmes') or '')
    s.demarrer_epreuve('821'); jusqua(s, lambda m: False, tombes=[0, 1]); p.wait_for_selector('#btn-match-garder'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    ok_match = '80 sur 400' in s.texte('#liste-matchs')
    p.tap('#btn-sons'); p.wait_for_selector('#son-fichier'); p.set_input_files('#son-fichier', TMP + 'sons/sifflet.wav'); p.wait_for_timeout(600); ok_son = 'sifflet' in (s.texte('#liste-sons') or '')
    p.tap('.feuille [data-action="fermer"]')
    note(L, 'sans stockage : programme créé, match 821 déroulé et gardé (80 sur 400), son importé, le temps de la visite', ok_prog and ok_match and ok_son and not [x for x in s.logs if 'exception' in x], f'programme {ok_prog}, match {ok_match}, son {ok_son} ; console : {s.logs[:3]}')
    s.demarrer_epreuve('821'); jusqua(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); p.tap('#btn-gongs-valider'); p.wait_for_selector('#btn-min-suite')
    p.reload(); p.wait_for_selector('#liste-epreuves')
    note(L, 'sans stockage : après rechargement tout est parti (annoncé), l\'écran du minuteur le redit-il ?', 'constat', f"bannière de match : {s.texte('#match-interrompu')} ; programmes : {s.texte('#liste-programmes')} ; avertissement sur l'écran Minuteur : {s.texte('#sans-stockage')}")
    s.fermer()
    sauver('lot_e_resultats.json')
