# CINQUIÈME CONTRÔLE, lot 3b : C4-D3. Photo, même endroit touché à un rythme régulier : quels touchers comptent ? Puis une photo corrigée de bout en bout.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
B = charger('c5b4', 'c5-outils-b4.py')
from c5b4 import *
L = '3b'
RECT = 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }'
def point(r, demi, xmm, ymm): return (r[0] + (0.5 + xmm / (2 * demi)) * r[2], r[1] + (0.5 + ymm / (2 * demi)) * r[3])
def ouvrir_photo(pw):
    s = S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.donner('/tmp/ce-b4/photos/doubles_5.6_noir_1.png'); p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(300)
    p.eval_on_selector('#photo-vue', 'e => e.scrollIntoView({block: "center"})'); ph = s.photo(); demi = ph['vue']['demi']; r = p.eval_on_selector('#photo-vue', RECT)
    # un premier retrait ailleurs, pour que l'écran ait fini de bouger
    m0 = ph['impacts'][0]; p.touchscreen.tap(*point(r, demi, m0['xMm'], m0['yMm'])); p.wait_for_timeout(700); p.eval_on_selector('#photo-vue', 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(150)
    return s, p, demi, p.eval_on_selector('#photo-vue', RECT)
with sync_playwright() as pw:
    for pas, nb, attendu in ((300, 4, [1, 3]), (150, 6, [1, 4]), (400, 3, [1, 2, 3])):
        s, p, demi, r = ouvrir_photo(pw); c = point(r, demi, 0.8 * demi, -0.8 * demi); n = len(s.photo()['impacts']); comptes = []; instants = []; t0 = time.time()
        for k in range(nb):
            p.wait_for_timeout(max(0, k * pas - (time.time() - t0) * 1000)); p.touchscreen.tap(*c); instants.append(round((time.time() - t0) * 1000)); p.wait_for_timeout(40); n2 = len(s.photo()['impacts']); comptes.append(n2 != n); n = n2
        pris = [k + 1 for k, x in enumerate(comptes) if x]; r2 = p.eval_on_selector('#photo-vue', RECT)
        note(L, f'C4-D3 photo, même endroit touché {nb} fois, un toucher toutes les {pas} ms : les touchers n° {attendu} comptent, les autres non', pris == attendu, f'touchers qui ont compté : {pris} ; instants mesurés (ms) : {instants} ; vue déplacée de {round(r2[1] - r[1], 1)} points')
        s.fermer()
    # C3-D3 tient : même endroit deux fois (collé, 150, 300 ms) : un seul changement
    vus = {}
    for ecart in (0, 150, 300):
        s, p, demi, r = ouvrir_photo(pw); c = point(r, demi, 0.8 * demi, -0.8 * demi); n = len(s.photo()['impacts']); p.touchscreen.tap(*c)
        if ecart: p.wait_for_timeout(ecart)
        p.touchscreen.tap(*c); p.wait_for_timeout(300); vus[ecart] = len(s.photo()['impacts']) - n; s.fermer()
    note(L, 'C3-D3 tient : photo, endroit libre touché deux fois (collé, 150 ms, 300 ms) : un seul impact ajouté', all(v == 1 for v in vus.values()), vus)
    # une photo corrigée de bout en bout
    s = S(pw, jour='2026-12-30T10:00:00', service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.donner('/tmp/ce-b4/photos/doubles_5.6_noir_1.png'); p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(300); ph = s.photo(); n0 = len(ph['impacts']); demi = ph['vue']['demi']
    s.toucher_mm(ph['impacts'][0]['xMm'], ph['impacts'][0]['yMm']); p.wait_for_timeout(400); n1 = len(s.photo()['impacts']); s.toucher_mm(0.8 * demi, -0.8 * demi); p.wait_for_timeout(400); n2 = len(s.photo()['impacts']); s.toucher_mm(0.7 * demi, 0.7 * demi); p.wait_for_timeout(400); n3 = len(s.photo()['impacts'])
    p.tap('#btn-photo-annuler'); p.wait_for_timeout(450); n4 = len(s.photo()['impacts']); p.fill('#photo-coups', str(n4 + 1)); p.wait_for_timeout(250); dbl = not p.evaluate("document.querySelector('#btn-photo-double').hidden")
    if dbl: p.tap('#btn-photo-double'); p.wait_for_timeout(300)
    n5 = len(s.photo()['impacts']); s.valider_photo(); res = s.resultat(); bd = s.base_de_donnees()['magasins']
    note(L, 'photo corrigée : un rond retiré, deux impacts ajoutés, « Annuler », doublé le plus probable, validation : une série gardée avec le bon nombre d\'impacts', (n1, n2, n3, n4) == (n0 - 1, n0, n0 + 1, n0) and (n5 == n4 + 1 if dbl else True) and nombre(res['impacts']) == n5 and len(bd['series']) == 1 and len(bd['impacts']) == n5, f'{n0} → {n1} → {n2} → {n3} → {n4} → {n5} (doublé proposé : {dbl}) ; résultat {res["impacts"]} impacts, {res["groupement"]}, {res["score"]} ; {len(bd["series"])} série, {len(bd["impacts"])} impacts en base')
    note(L, 'photo : console', not [x for x in s.logs if 'blocked by Playwright' not in x], s.logs[:3]); s.fermer()
    sauver('c5-lot3b-resultats.json')
