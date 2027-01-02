# QUATRIÈME CONTRÔLE, sonde : que se passe-t-il exactement quand un toucher arrive juste après la fin du « tirez » (échecs du lot 1 à expliquer) ?
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c4o', 'c4-outils.py')
from c4o import *
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def court(m): return {k: m[k] for k in ('i', 'mot', 'reste_ms', 'pause', 'attente', 'valide', 'arret')} if m else None
SOUS = "([x, y]) => { const e = document.elementFromPoint(x, y); return e ? (e.id || e.className || e.tagName) : null; }"
with sync_playwright() as pw:
    print('--- A. « Pause » après l\'arrivée seule de « tirez » (821, depuis « attention »)')
    for attente in (400, 500, 400, 500):
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'ATTENTION'); m = s.m()
        s.avancer(int(m['reste_ms']) + 20); t0 = time.time(); m1 = s.m(); p.wait_for_timeout(150); m1b = s.m(); xy = centre(p, '#btn-min-pause'); p.wait_for_timeout(max(0, attente - (time.time() - t0) * 1000)); p.touchscreen.tap(*xy); d = (time.time() - t0) * 1000; p.wait_for_timeout(120); m2 = s.m()
        print(attente, '| avant', court(m), '| juste après le saut', court(m1), '| 150 ms après', court(m1b), f'| toucher à {d:.0f} ms', court(m2)); s.fermer()
    print('--- B. toucher visant « Pause » ou « Arrêter » juste après la fin du « tirez » (821, étape 8)')
    for (w, h) in ((320, 568), (390, 844)):
        for vise in ('#btn-min-pause', '#btn-min-arreter'):
            for retard in (30, 30, 200):
                s = S(pw, w=w, h=h); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'TIREZ' and m['i'] == 7); m = s.m(); xy = centre(p, vise)
                s.avancer(int(m['reste_ms']) + 20); m1 = s.m(); p.wait_for_timeout(retard); sous = p.evaluate(SOUS, list(xy)); sourd = s.sourd(); p.touchscreen.tap(*xy); p.wait_for_timeout(450); m2 = s.m()
                ou = centre(p, vise) if p.query_selector(vise) else None
                print(f'{w}×{h} {vise} retard {retard} | juste après le saut', court(m1), f'| sous le doigt : {sous}, voile {sourd} | 450 ms après le toucher', court(m2), f'| bouton visé avant {tuple(round(v) for v in xy)}, après {ou and tuple(round(v) for v in ou)}'); s.fermer()
