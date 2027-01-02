# CINQUIÈME CONTRÔLE (repris du quatrième), lot 7 : photo, deux ronds à moins de 12 points l'un de l'autre (doublé) touchés l'un après l'autre. Que devient le second toucher ?
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
B = charger('c5b4', 'c5-outils-b4.py')
from c5b4 import *
L = '7'
RECT = 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }'
def point(r, demi, xmm, ymm): return (r[0] + (0.5 + xmm / (2 * demi)) * r[2], r[1] + (0.5 + ymm / (2 * demi)) * r[3])
with sync_playwright() as pw:
    lignes = []
    for ecart in (150, 250, 330, 400, 500):
        s = S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.donner('/tmp/ce-b4/photos/doubles_5.6_noir_1.png'); p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(300)
        p.eval_on_selector('#photo-vue', 'e => e.scrollIntoView({block: "center"})'); ph = s.photo(); imp = ph['impacts']; demi = ph['vue']['demi']; r = p.eval_on_selector('#photo-vue', RECT); mm_px = 2 * demi / r[2]
        paires = sorted((math.hypot(a['xMm'] - b['xMm'], a['yMm'] - b['yMm']) / mm_px, i, j) for i, a in enumerate(imp) for j, b in enumerate(imp) if i < j)
        dpx, i, j = paires[0]; a, b = imp[i], imp[j]; loin = max(imp, key=lambda m: min(math.hypot(m['xMm'] - a['xMm'], m['yMm'] - a['yMm']), 1e9))
        # un premier retrait ailleurs, pour que l'écran ait fini de bouger ; puis les deux ronds proches
        p.touchscreen.tap(*point(r, demi, loin['xMm'], loin['yMm'])); p.wait_for_timeout(700); p.eval_on_selector('#photo-vue', 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(100)
        r1 = p.eval_on_selector('#photo-vue', RECT); n0 = len(s.photo()['impacts']); pa = point(r1, demi, a['xMm'], a['yMm']); t0 = time.time(); p.touchscreen.tap(*pa); p.wait_for_timeout(max(0, ecart - 25))
        r2 = p.eval_on_selector('#photo-vue', RECT); pb = point(r2, demi, b['xMm'], b['yMm']); p.touchscreen.tap(*pb); d = (time.time() - t0) * 1000; p.wait_for_timeout(300); n1 = n0 - len(s.photo()['impacts'])
        p.wait_for_timeout(200); p.touchscreen.tap(*pb); p.wait_for_timeout(300); n2 = n0 - len(s.photo()['impacts'])
        lignes.append(dict(ecart_voulu=ecart, ecart_mesure=round(d), ecart_ecran=round(math.hypot(pa[0] - pb[0], pa[1] - pb[1]), 1), vue_deplacee=round(r2[1] - r1[1], 1), retires=n1, retires_apres_un_toucher_de_plus=n2)); s.fermer()
    rapides = [l for l in lignes if l['ecart_mesure'] < 350]; lents = [l for l in lignes if l['ecart_mesure'] >= 380]
    note(L, 'photo, deux ronds d\'un doublé à moins de 12 points l\'un de l\'autre, touchés l\'un puis l\'autre à plus d\'un tiers de seconde d\'écart : les deux sont retirés', all(l['retires'] == 2 for l in lents) and len(lents) >= 2, lents)
    note(L, 'photo, ces deux mêmes ronds touchés à moins d\'un tiers de seconde d\'écart (150, 250, 330 ms) : combien sont retirés ? et après un toucher de plus ?', 'constat', rapides)
    sauver('c5-lot7-resultats.json')
