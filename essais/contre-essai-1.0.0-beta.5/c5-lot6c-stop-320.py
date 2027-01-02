# CINQUIÈME CONTRÔLE, lot 6c : reprise de C2-D2 (d) à 320 × 568. Dans le lot 6, mon toucher « à 330 ms » est parti 349 ms après que j'ai vu le « stop »,
# donc après le tiers de seconde. Ici : 250, 280, 310 ms (attendu : ignoré), puis 420 ms (constat : que touche-t-on à l'ancienne place de « Pause » ?).
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c5o', 'c5-outils.py')
from c5o import *
L = '6c'
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
COCHES = "[...document.querySelectorAll('[data-gong]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => Number(b.dataset.gong)).sort((a, b) => a - b)"
# l'instant où le « stop » s'affiche est relevé dans la page, pour mesurer le délai du toucher sans mon temps de réaction
SUIVI = "() => { window.__stop = null; const id = setInterval(() => { const m = window.tir.etat().minuteur; if (m && m.mot === 'STOP' && window.__stop === null) { window.__stop = performance.now(); clearInterval(id); } }, 4); document.addEventListener('touchstart', () => { if (window.__stop !== null && window.__touche === undefined) window.__touche = Math.round(performance.now() - window.__stop); }, true); }"
with sync_playwright() as pw:
    for retard in (250, 280, 310, 250, 280, 310, 420):
        s = S(pw, w=320, h=568); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'TIREZ' and m['i'] == 7); m = s.m(); c = centre(p, '#btn-min-pause'); p.evaluate(SUIVI)
        s.avancer(int(m['reste_ms']) + 20); p.wait_for_function("window.__stop !== null"); t0 = time.time(); p.wait_for_timeout(max(0, retard - 15 - (time.time() - t0) * 1000)); p.touchscreen.tap(*c); p.wait_for_timeout(450); m2 = s.m(); apres = p.evaluate(COCHES); d = p.evaluate('window.__touche')
        if retard < 350: note(L, f'reprise C2-D2 (d) 320 × 568 : toucher visant « Pause » arrivé {retard} ms environ après l\'affichage du « stop » : aucun gong coché, rien de validé, ni pause ni arrêt armé', m2['mot'] == 'STOP' and apres == [] and not m2['valide'] and not m2['arret'] and not m2['pause'] and d is not None and d < 350, f'toucher {d} ms après l\'affichage (mesuré dans la page, horloge de l\'appli) ; gongs cochés : {apres}, validé {m2["valide"]}')
        else: note(L, 'constat 320 × 568 : toucher à l\'ancienne place de « Pause », passé le tiers de seconde après l\'affichage du « stop » : que touche-t-on ?', 'constat', f'toucher {d} ms après l\'affichage ; gongs cochés : {apres}, validé {m2["valide"]}, arrêt armé {m2["arret"]}')
        s.fermer()
    sauver('c5-lot6c-resultats.json')
