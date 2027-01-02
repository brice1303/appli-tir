# Lot G : compléments et contrôles refaits (ceux où mon premier attendu était faux ou mon geste mal fait).
import sys; sys.path.insert(0, '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5')
from outils import *
L = 'G'
CLIC = lambda p, sel: p.evaluate(f"document.querySelector('{sel}').click()")
def jusqua(s, cond):
    p = s.page
    for _ in range(300):
        m = s.m()
        if m is None or cond(m): return m
        if m['attente'] is None:
            if p.query_selector('#btn-min-passer'): CLIC(p, '#btn-min-passer')
            else: s.avancer(int(m['reste_ms']) + 60)
        else:
            if m['attente'] == 'gongs' and not m['valide']: CLIC(p, '#btn-gongs-valider')
            CLIC(p, '#btn-min-suite')
        p.wait_for_timeout(25)
with sync_playwright() as pw:
    # (d) correction des gongs, refaite avec le bon ordre
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); jusqua(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs')
    s.gongs([0, 1, 7]); s.valider(); CLIC(p, '#btn-gongs-corriger'); p.wait_for_selector('#btn-gongs-valider')
    presses = p.evaluate("Object.fromEntries([...document.querySelectorAll('[data-gong]')].map(b => [b.dataset.gong, b.getAttribute('aria-pressed') === 'true']))")
    s.gongs([1, 9]); lib = s.texte('#btn-gongs-valider'); s.valider(); m = s.m()
    note(L, 'corriger les gongs (refait) : la saisie revient telle quelle (gongs 1, 2 et 8), la correction remplace la série, notée une seule fois', [k for k, v in presses.items() if v] == ['7', '0', '1'] or sorted(k for k, v in presses.items() if v) == ['0', '1', '7'] and len(m['series']) == 1 and [i for i, v in enumerate(m['series'][0]['tombes']) if v] == [0, 7, 9] and '3 gongs' in lib, f"cochés au retour : {sorted(k for k, v in presses.items() if v)} ; après correction : {[i for i, v in enumerate(m['series'][0]['tombes']) if v]} ; {lib}")
    # positions des boutons : pourquoi le second toucher tombe sur « Pause »
    pos1 = p.eval_on_selector('#btn-min-suite', 'e => { const r = e.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom)]; }'); CLIC(p, '#btn-min-suite'); p.wait_for_timeout(60)
    pos2 = p.eval_on_selector('#btn-min-pause', 'e => { const r = e.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom)]; }')
    note(L, 'où sont « Série suivante » puis « Pause » à l\'écran (hauteur, en points)', 'constat', f'« Série suivante » : {pos1} ; « Pause », qui la remplace : {pos2}')
    s.fermer()
    # (a) résultat : « Ne pas garder » au-dessus de la barre d'onglets
    for (w, h, gros) in [(320, 568, False), (320, 568, True), (390, 844, True)]:
        s = S(pw, w=w, h=h); p = s.ouvrir()
        if gros: p.add_style_tag(content=GROS)
        s.demarrer_epreuve('821'); jusqua(s, lambda m: False); p.wait_for_selector('#btn-match-garder')
        if gros: p.add_style_tag(content=GROS)
        r = p.evaluate("""() => { window.scrollTo(0, document.documentElement.scrollHeight); const out = {};
          for (const id of ['btn-match-garder', 'btn-match-jeter']) { const b = document.getElementById(id); b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect(); const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); out[id] = !!el && (el === b || b.contains(el)); }
          return out; }""")
        note(L, f"{w} × {h}{', texte à 200 %' if gros else ''} : sur le résultat, « Garder ce match » et « Ne pas garder » se touchent sans être sous la barre d'onglets (refait)", r['btn-match-garder'] and r['btn-match-jeter'], r)
        s.fermer()
    # (b) le temps le plus long : « 60:00 »
    for (w, h) in [(320, 568), (390, 844)]:
        s = S(pw, w=w, h=h); p = s.ouvrir(); CLIC(p, '#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Une heure'); p.fill('#ph-duree-0', '60:00'); p.select_option('#prog-depart', 'aucun'); CLIC(p, '.feuille [data-action="garder"]'); p.wait_for_timeout(250)
        CLIC(p, '[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); CLIC(p, '.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); p.wait_for_timeout(80)
        r = p.evaluate("(() => { const t = document.querySelector('#min-temps'); const g = document.createRange(); g.selectNodeContents(t); return { texte: t.textContent, largeurTexte: Math.round(g.getBoundingClientRect().width), page: document.documentElement.scrollWidth, fenetre: innerWidth }; })()")
        s.cap(f'G_une_heure_{w}')
        note(L, f'{w} × {h} : « 60:00 » (étape d\'une heure) tient dans la largeur de l\'écran', r['page'] <= w + 1 and r['largeurTexte'] <= w, r)
        s.fermer()
    # (c) repère de focus au clavier sur fond rouge ; (h) « 1h30 »
    s = S(pw, has_touch=False, is_mobile=False); p = s.ouvrir(); p.focus('[data-epreuve="821"]'); p.keyboard.press('Enter'); p.wait_for_selector('.feuille'); p.keyboard.press('Enter'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(100)
    p.keyboard.press('Tab'); foc = p.evaluate("(() => { const c = getComputedStyle(document.activeElement); return [document.activeElement.id, c.outlineStyle, c.outlineWidth, c.outlineColor, c.backgroundColor]; })()")
    p.keyboard.press('Tab'); p.keyboard.press('Tab'); foc2 = p.evaluate("(() => { const c = getComputedStyle(document.activeElement); return [document.activeElement.id, c.outlineStyle, c.outlineWidth, c.outlineColor]; })()")
    s.cap('G_focus_clavier')
    note(L, 'clavier : repère de focus visible sur « Pause » (bouton blanc) et sur « Arrêter » (texte sur rouge) (refait avec la touche Tab)', foc[1] != 'none' and foc2[1] != 'none' and contraste(rgb(foc2[3])[0], (179, 32, 44)) >= 3, f'{foc} ; {foc2}')
    s.fermer()
    # (g) bouton retour, téléphone qui a déjà choisi sa cible
    s = S(pw); p = s.ouvrir('#/cible'); p.wait_for_selector('[data-cible="c50"]'); p.tap('[data-cible="c50"]'); p.wait_for_selector('#btn-essai')
    p.tap('nav.onglets a[href="#/minuteur"]'); p.wait_for_selector('#liste-epreuves'); s.demarrer_epreuve('821'); s.avancer(5000)
    p.go_back(); p.wait_for_timeout(400); r1 = s.etat()['route']; visible = p.query_selector('#minuteur-cours') is not None; n0 = len(s.sons()); s.avancer(400000); n1 = len(s.sons())
    note(L, 'bouton retour en plein déroulement (refait, cible déjà choisie) : retour à l\'onglet Tir, minuteur arrêté et muet, sans question', r1 == '#/tir' and not visible and n1 == n0, f'route {r1}, sons demandés ensuite : {n1 - n0}')
    p.go_forward(); p.wait_for_selector('#liste-epreuves'); s.demarrer_epreuve('821'); p.evaluate("location.hash = '#/nimporte'"); p.wait_for_timeout(400)
    note(L, 'adresse inconnue en plein déroulement (refait) : retour à l\'accueil, aucune erreur', s.etat()['route'] == '#/tir' and not s.logs and p.query_selector('#minuteur-cours') is None, s.etat()['route'])
    # (h) « 1h30 »
    s.aller('#/minuteur', '#liste-epreuves'); CLIC(p, '#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Heure'); p.fill('#ph-duree-0', '1h30'); CLIC(p, '.feuille [data-action="garder"]'); p.wait_for_timeout(250)
    note(L, 'durée écrite « 1h30 » : acceptée sans message et comprise comme 1 min 30 s', 'constat', s.texte('#liste-programmes'))
    s.fermer()
    # (f) sans stockage : où est l'avertissement ?
    s = S(pw); s.page.add_init_script("Object.defineProperty(window, 'indexedDB', { get() { return undefined; }, configurable: true });")
    p = s.ouvrir('#/cible'); a0 = s.texte('#sans-stockage'); p.wait_for_selector('[data-cible="c50"]'); p.tap('[data-cible="c50"]'); p.wait_for_selector('#btn-essai'); a1 = s.texte('#sans-stockage')
    s.aller('#/minuteur', '#liste-epreuves'); a2 = s.texte('#sans-stockage'); s.aller('#/materiel', '#btn-arme-ajouter'); a3 = s.texte('#sans-stockage')
    note(L, 'sans stockage : l\'avertissement est sur l\'accueil du tir, une fois la cible choisie', bool(a1), a1)
    note(L, 'sans stockage : ni le choix de la cible (premier écran), ni le Minuteur, ni le Matériel ne le disent', 'constat', f'choix de la cible : {a0} ; minuteur : {a2} ; matériel : {a3}')
    s.fermer()
sauver('lot_g_resultats.json')
