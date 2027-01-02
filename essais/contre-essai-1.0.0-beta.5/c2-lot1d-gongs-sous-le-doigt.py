# SECOND CONTRÔLE, lot 1d : un second toucher (rebond) peut-il cocher ou décocher un gong ? La zone des gongs n'a pas de garde.
import sys, importlib.util
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c2o', 'c2-outils.py')
from c2o import *
L = '1d'
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def double(p, sel, ecart_ms=0):
    p.wait_for_timeout(450); x, y = centre(p, sel); p.touchscreen.tap(x, y)
    if ecart_ms: p.wait_for_timeout(ecart_ms)
    p.touchscreen.tap(x, y); p.wait_for_timeout(450); return x, y
COCHES = "[...document.querySelectorAll('[data-gong]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => Number(b.dataset.gong)).sort((a, b) => a - b)"
SOUS = "([x, y]) => { const e = document.elementFromPoint(x, y); return e ? (e.id || e.className || e.tagName) + ' « ' + e.textContent.trim().slice(0, 18) + ' »' : null; }"
with sync_playwright() as pw:
    for (w, h) in [(390, 844), (320, 568)]:
        for ident, coches in (('821', [0, 1, 2]), ('830', [0, 1, 2])):
            for ecart in (0, 150):
                s = S(pw, w=w, h=h); p = s.ouvrir(); s.demarrer_epreuve(ident); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs')
                s.gongs(coches); s.valider(); note_avant = s.texte('#gongs-notes')
                xy = double(p, '#btn-gongs-corriger', ecart); apres = p.evaluate(COCHES); sous = p.evaluate(SOUS, list(xy)); lib = s.texte('#btn-gongs-valider')
                if apres != coches and ecart == 150: s.cap(f'c2-gong-change-{ident}-{w}')
                note(L, f'{w} × {h}, épreuve {ident} : toucher double ({"collé" if not ecart else "à 150 ms"}) sur « Corriger les gongs » : les trois gongs notés reviennent cochés, aucun autre ne change', apres == coches, f"notés : {note_avant} ; après le toucher double : gongs cochés {apres}, bouton « {lib} » ; sous le doigt après coup : {sous}")
                s.fermer()
        # depuis la liste : « Reprendre : noter les gongs », « Voir le résultat »
        for ecart in (0, 150):
            s = S(pw, w=w, h=h); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); p.wait_for_timeout(300)
            p.reload(); p.wait_for_selector('#btn-match-reprendre'); lib = s.texte('#btn-match-reprendre')
            xy = double(p, '#btn-match-reprendre', ecart); p.wait_for_selector('#minuteur-cours'); apres = p.evaluate(COCHES); m = s.m(); sous = p.evaluate(SOUS, list(xy))
            note(L, f'{w} × {h} : toucher double ({"collé" if not ecart else "à 150 ms"}) sur « {lib} » (liste) : on arrive sur le « stop », aucun gong coché, rien de validé', apres == [] and not m['valide'] and not m['arret'], f'gongs cochés : {apres}, validé : {m["valide"]} ; sous le doigt : {sous}')
            s.finir(tombes=[0, 1]); p.wait_for_timeout(300); p.reload(); p.wait_for_selector('#btn-match-reprendre'); lib = s.texte('#btn-match-reprendre')
            xy = double(p, '#btn-match-reprendre', ecart); p.wait_for_selector('#btn-match-garder'); series = [s.texte(f'#match-series-{k}') for k in range(4)]; sous = p.evaluate(SOUS, list(xy))
            note(L, f'{w} × {h} : toucher double ({"collé" if not ecart else "à 150 ms"}) sur « {lib} » (liste) : résultat affiché, aucune série changée, rien de gardé ni de jeté', all(x and x.startswith('2 gongs') for x in series) and not s.bd()['magasins']['matchs'] and s.texte('#btn-match-jeter') == 'Ne pas garder', f'{series} ; sous le doigt : {sous}')
            s.fermer()
        # un toucher destiné à « Pause » qui arrive juste après la fin du « tirez »
        s = S(pw, w=w, h=h); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'TIREZ' and m['i'] == 7); m = s.m(); xy = centre(p, '#btn-min-pause')
        s.avancer(int(m['reste_ms']) + 30); p.touchscreen.tap(*xy); p.wait_for_timeout(300); m = s.m(); apres = p.evaluate(COCHES); sous = p.evaluate(SOUS, list(xy))
        note(L, f'{w} × {h} : toucher visant « Pause » qui tombe juste après la fin du « tirez » (le « stop » et ses gongs viennent d\'apparaître) : rien n\'est coché ni validé', apres == [] and not m['valide'] and not m['arret'], f'gongs cochés : {apres}, validé : {m["valide"]} ; sous le doigt : {sous}')
        s.fermer()
sauver('c2-lot1d-resultats.json')
