# CINQUIÈME CONTRÔLE (repris du quatrième) (repris du troisième), lot 1 : C2-D1, C2-D2 (a à d), C2-D3. Vrais touchers aux coordonnées de l'écran. Pour chaque geste : le rebond
# (collé, 150 ms, 300 ms) ne doit rien faire, et le toucher voulu (400 ms, 500 ms) doit être pris.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c5o', 'c5-outils.py')
from c5o import *

L = '1'
PARTIE = sys.argv[1] if len(sys.argv) > 1 else 'tout'   # d1, d2-390, d2-320, d3a, d3b : le lot est long, je le lance en plusieurs morceaux
def veux(x): return PARTIE in ('tout', x)
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def touchers(s, sel, ecarts, page=None):
    """Un premier toucher quand l'écran écoute, puis d'autres au même endroit, aux écarts donnés (ms). Rend le point touché."""
    p = page or s.page; s.ecoute(p); p.wait_for_timeout(60); x, y = centre(p, sel); p.touchscreen.tap(x, y)
    for e in ecarts:
        if e: p.wait_for_timeout(e)
        p.touchscreen.tap(x, y)
    return x, y
def boutons(p): return p.evaluate("[...document.querySelectorAll('#min-actions button')].map(b => b.textContent)")
COCHES = "[...document.querySelectorAll('[data-gong]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => Number(b.dataset.gong)).sort((a, b) => a - b)"
NOM = {0: 'collé', 150: 'à 150 ms', 300: 'à 300 ms'}
def ecran(s):
    p = s.page
    if p.query_selector('#minuteur-cours'): return 'plein écran'
    if p.query_selector('#btn-match-garder'): return 'résultat'
    if s.feuille_ouverte(): return 'feuille : ' + (s.texte('#feuille-titre') or '')
    if p.query_selector('#liste-epreuves'): return 'liste'
    return 'autre'
def reste_sourd(s, nom):
    """Une demi-seconde après le dernier geste, l'écran doit écouter de nouveau."""
    s.page.wait_for_timeout(520)
    if s.sourd(): note(L, f'voile encore posé une demi-seconde après : {nom}', False, 'voile sourd présent')

with sync_playwright() as pw:
    # ---------- C2-D1 : « Passer cette attente » ----------
    for ident in (('830', '821') if veux('d1') else ()):
        for ecart in (0, 150, 300):
            s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident)
            touchers(s, '#btn-min-passer', [ecart]); p.wait_for_timeout(200); m = s.m()
            note(L, f'C2-D1 épreuve {ident}, « Passer cette attente » touché deux fois ({NOM[ecart]}) pendant la préparation : chargement, une minute entière', m['i'] == 1 and m['mot'] == 'CHARGEZ' and m['reste_ms'] > 58500 and not m['pause'] and not m['arret'], f"étape {m['i'] + 1} {m['mot']}, reste {m['reste_ms'] / 1000:.1f} s")
            reste_sourd(s, 'après « Passer »')
            if ecart == 0:
                # le second toucher voulu : 400 ms puis 500 ms après un passage
                s.fermer(); s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident)
                touchers(s, '#btn-min-passer', [400]); p.wait_for_timeout(150); m4 = s.m()
                note(L, f'C2-D1 épreuve {ident}, second toucher voulu 400 ms après le premier sur « Passer cette attente » : le chargement est passé à son tour', m4['i'] == 2, f"étape {m4['i'] + 1} {m4['mot']}")
            s.fermer()
    # Pause demandée 400 ms et 500 ms après un changement d'étape arrivé seul
    for attente in ((400, 500) if veux('d1') else ()):
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'ATTENTION'); m = s.m(); xy = centre(p, '#btn-min-pause')
        s.avancer(int(m['reste_ms']) + 20); p.wait_for_function("window.tir.etat().minuteur.mot === 'TIREZ'"); t0 = time.time(); m1 = s.m(); xy = centre(p, '#btn-min-pause'); p.wait_for_timeout(max(0, attente - (time.time() - t0) * 1000)); p.touchscreen.tap(*xy); d = (time.time() - t0) * 1000; p.wait_for_timeout(120); m2 = s.m()
        note(L, f'« Pause » touché {attente} ms après l\'arrivée de « tirez » : pris', m1['mot'] == 'TIREZ' and m2['pause'], f'toucher {d:.0f} ms après l\'étape ; en pause : {m2["pause"]}')
        s.fermer()

    # ---------- C2-D2 ----------
    for (w, h) in [x for x in [(390, 844), (320, 568)] if veux(f'd2-{x[0]}')]:
        for ident in ('821', '830'):
            for ecart in (0, 150, 300):
                s = S(pw, w=w, h=h); p = s.ouvrir(); s.demarrer_epreuve(ident); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs')
                s.gongs([0, 1, 2]); s.valider()
                touchers(s, '#btn-gongs-corriger', [ecart]); p.wait_for_timeout(450); apres = p.evaluate(COCHES); lib = s.texte('#btn-gongs-valider'); m = s.m()
                note(L, f'C2-D2 (a) {w} × {h}, épreuve {ident}, « Corriger les gongs » touché deux fois ({NOM[ecart]}) : les trois gongs notés reviennent cochés, rien d\'autre ne change', apres == [0, 1, 2] and not m['valide'] and not m['arret'] and lib is not None and '3 gongs' in lib, f'gongs cochés {apres}, bouton « {lib} »')
                s.fermer()
        for ecart in (0, 150, 300):
            s = S(pw, w=w, h=h); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); p.wait_for_timeout(300)
            p.reload(); p.wait_for_selector('#btn-match-reprendre'); lib = s.texte('#btn-match-reprendre')
            touchers(s, '#btn-match-reprendre', [ecart]); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(450); apres = p.evaluate(COCHES); m = s.m()
            note(L, f'C2-D2 (b) {w} × {h}, « {lib} » touché deux fois ({NOM[ecart]}) : sur le « stop », aucun gong coché, rien de validé', apres == [] and not m['valide'] and not m['arret'], f'gongs cochés : {apres}')
            s.finir(tombes=[0, 1]); p.wait_for_timeout(300); p.reload(); p.wait_for_selector('#btn-match-reprendre'); lib = s.texte('#btn-match-reprendre')
            touchers(s, '#btn-match-reprendre', [ecart]); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450); series = [s.texte(f'#match-series-{k}') for k in range(4)]
            note(L, f'C2-D2 (c) {w} × {h}, « {lib} » touché deux fois ({NOM[ecart]}) : résultat affiché, aucune série changée, rien de gardé ni de jeté', all(x and x.startswith('2 gongs') for x in series) and not s.bd()['magasins']['matchs'] and s.texte('#btn-match-jeter') == 'Ne pas garder' and s.texte('#match-total') == '80 sur 400', f'{series} ; total {s.texte("#match-total")}')
            s.fermer()
        # (d) un toucher visant « Pause » (et un visant « Arrêter ») qui arrive juste après la fin du « tirez »
        for vise in ('#btn-min-pause', '#btn-min-arreter'):
            for retard in (30, 200):
                s = S(pw, w=w, h=h); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'TIREZ' and m['i'] == 7); m = s.m(); xy = centre(p, vise)
                s.avancer(int(m['reste_ms']) + 20); p.wait_for_timeout(retard); p.touchscreen.tap(*xy); p.wait_for_timeout(450); m = s.m(); apres = p.evaluate(COCHES)
                note(L, f'C2-D2 (d) {w} × {h}, toucher visant « {"Pause" if "pause" in vise else "Arrêter"} » arrivé {retard} ms après la fin du « tirez » : aucun gong coché, rien de validé, arrêt non armé', m['mot'] == 'STOP' and apres == [] and not m['valide'] and not m['arret'], f'gongs cochés : {apres}, validé {m["valide"]}, arrêt armé {m["arret"]}')
                s.fermer()
        # touchers voulus : un gong 400 ms et 500 ms après l'arrivée du « stop » ; dix gongs d'affilée ; « plus » sur le résultat
        s = S(pw, w=w, h=h); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'TIREZ' and m['i'] == 7); m = s.m()
        s.avancer(int(m['reste_ms']) + 20); t0 = time.time(); p.wait_for_selector('[data-gong="3"]'); xy = centre(p, '[data-gong="3"]'); p.wait_for_timeout(max(0, 400 - (time.time() - t0) * 1000)); p.touchscreen.tap(*xy); d1 = (time.time() - t0) * 1000
        p.wait_for_timeout(100); a1 = p.evaluate(COCHES); p.touchscreen.tap(*xy); p.wait_for_timeout(100); a2 = p.evaluate(COCHES)
        note(L, f'{w} × {h}, gong touché {d1:.0f} ms après l\'arrivée du « stop » : coché ; retouché 100 ms plus tard : décoché (voulu)', a1 == [3] and a2 == [], f'{a1} puis {a2}')
        pts = [centre(p, f'[data-gong="{i}"]') for i in range(10)]
        for (x, y) in pts: p.touchscreen.tap(x, y); p.wait_for_timeout(70)
        p.wait_for_timeout(120); a3 = p.evaluate(COCHES)
        note(L, f'{w} × {h}, dix gongs touchés d\'affilée (un tous les 80 ms environ) : les dix sont cochés, aucun toucher perdu', a3 == list(range(10)), f'cochés : {a3} ; bouton « {s.texte("#btn-gongs-valider")} »')
        s.valider(); s.finir(tombes=[0]); t0 = time.time(); plus = '#match-series [data-rang="1"][data-pas="1"]'; xy = centre(p, plus)
        p.eval_on_selector(plus, 'e => e.scrollIntoView({block: "center"})'); xy = centre(p, plus); p.wait_for_timeout(max(0, 450 - (time.time() - t0) * 1000))
        for _ in range(3): p.touchscreen.tap(*xy); p.wait_for_timeout(120)
        l1 = s.texte('#match-series-1'); tot = s.texte('#match-total')
        note(L, f'{w} × {h}, résultat : « plus » touché trois fois de suite (un toucher tous les 120 ms), une demi-seconde après l\'affichage : trois gongs de plus, total à jour', l1.startswith('4 gongs') and tot == '160 sur 400', f'{l1} ; {tot}')
        note(L, f'{w} × {h}, gongs et résultat : console', not s.logs, s.logs[:3])
        s.fermer()

    # ---------- C2-D3 : confirmations ----------
    GROUPE = {'n': 0}
    def confirmation(nom, preparer, sel, fait, apres_ok=None, w=390, h=844):
        GROUPE['n'] += 1
        if not veux('d3a' if GROUPE['n'] <= 4 else 'd3b'): return
        """Pour chaque écart : deux touchers rapprochés ne confirment pas ; un toucher voulu une demi-seconde après le premier confirme."""
        for ecart in (0, 150, 300):
            s = S(pw, w=w, h=h); preparer(s); p = s.page
            if p.query_selector(sel) is None: note(L, f'C2-D3 {nom} : bouton introuvable', None, sel); s.fermer(); continue
            p.eval_on_selector(sel, 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(80)
            xy = touchers(s, sel, [ecart]); p.wait_for_timeout(250); f1 = fait(s); lib = s.texte(sel)
            note(L, f'C2-D3 {nom} touché deux fois ({NOM[ecart]}) : rien n\'est effacé, la confirmation reste demandée', not f1 and lib is not None and 'onfirmer' in lib, f'effacé : {f1} ; bouton : « {lib} »')
            if not f1:
                # le troisième toucher, voulu, vient 500 ms après le premier (ou un peu plus tard si l'écart était de 300 ms)
                p.wait_for_timeout(max(120, 500 - ecart - 250)); xy = centre(p, sel); p.touchscreen.tap(*xy); p.wait_for_timeout(600); f2 = fait(s)
                note(L, f'C2-D3 {nom} : le toucher voulu qui suit (une demi-seconde après le premier) confirme bien', f2, f'effacé : {f2}')
            reste_sourd(s, nom); s.fermer()
        # et le cas simple : un toucher, puis un second 500 ms après
        s = S(pw, w=w, h=h); preparer(s); p = s.page; p.eval_on_selector(sel, 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(80)
        touchers(s, sel, [500]); p.wait_for_timeout(600); f = fait(s)
        note(L, f'C2-D3 {nom} : un toucher, puis un second 500 ms après : confirmé', f, f'effacé : {f}')
        s.fermer()
        s = S(pw, w=w, h=h); preparer(s); p = s.page; p.eval_on_selector(sel, 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(80)
        touchers(s, sel, [400]); p.wait_for_timeout(600); f = fait(s)
        note(L, f'C2-D3 {nom} : un toucher, puis un second 400 ms après : confirmé', f, f'effacé : {f}')
        s.fermer()

    def prep_resultat(s):
        s.ouvrir(); s.demarrer_epreuve('821'); s.finir(tombes=[0, 1, 2]); s.ecoute(); s.page.wait_for_timeout(450)
    confirmation('« Ne pas garder » (résultat de 4 séries)', prep_resultat, '#btn-match-jeter', lambda s: s.page.query_selector('#btn-match-garder') is None)
    def prep_attente(s):
        p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.gongs([0]); s.valider(); p.wait_for_timeout(200); p.reload(); p.wait_for_selector('#match-interrompu'); p.wait_for_timeout(450)
    confirmation('« Abandonner ce match » (1 série notée)', prep_attente, '#btn-match-abandonner', lambda s: s.reglage('match_en_cours') is None)
    def prep_son(s):
        p = s.ouvrir(); p.tap('#btn-sons'); p.wait_for_selector('#son-fichier'); p.set_input_files('#son-fichier', TMP + 'sons/sifflet.wav'); p.wait_for_selector('[data-action^="oter:"]'); p.wait_for_timeout(450)
    confirmation('« Supprimer » un son importé', prep_son, '[data-action^="oter:"]', lambda s: not (s.reglage('sons') or []))
    def prep_match(s):
        p = s.ouvrir(); s.demarrer_epreuve('821'); s.finir(); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); s.sans_voile(); p.tap('[data-match]'); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.wait_for_timeout(450)
    confirmation('« Supprimer ce match »', prep_match, '.feuille [data-action="supprimer"]', lambda s: not s.bd()['magasins']['matchs'])
    def prep_programme(s):
        p = s.ouvrir(); p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'À supprimer'); p.tap('.feuille [data-action="garder"]'); s.sans_voile(); p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="modifier"]'); p.tap('.feuille [data-action="modifier"]'); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.wait_for_timeout(450)
    confirmation('« Supprimer ce programme »', prep_programme, '.feuille [data-action="supprimer"]', lambda s: not s.bd()['magasins']['minuteur_programmes'])
    def prep_materiel(quoi):
        def f(s):
            p = s.ouvrir('#/materiel'); p.wait_for_selector('#btn-arme-ajouter')
            s.lot('Lot à supprimer', stock='40'); s.sans_voile(); s.arme('Arme à supprimer'); s.sans_voile()
            p.tap('#btn-seance-ajouter'); p.wait_for_selector('#seance-date'); p.fill('#seance-date', '2026-12-01'); p.tap('.feuille [data-action="garder"]'); s.sans_voile()
            p.tap({'arme': '[data-arme]', 'lot': '[data-lot]', 'seance': '[data-seance]'}[quoi]); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.wait_for_timeout(450)
        return f
    confirmation('Matériel, « Supprimer » une arme', prep_materiel('arme'), '.feuille [data-action="supprimer"]', lambda s: not s.bd()['magasins']['armes'])
    confirmation('Matériel, « Supprimer » un lot', prep_materiel('lot'), '.feuille [data-action="supprimer"]', lambda s: not s.bd()['magasins']['munitions'])
    confirmation('Matériel, « Supprimer » une séance', prep_materiel('seance'), '.feuille [data-action="supprimer"]', lambda s: not s.bd()['magasins']['carnet_tirs'])
    confirmation('« Ne pas garder », écran de 320 × 568', prep_resultat, '#btn-match-jeter', lambda s: s.page.query_selector('#btn-match-garder') is None, w=320, h=568)
sauver(f'c5-lot1-{PARTIE}-resultats.json')
