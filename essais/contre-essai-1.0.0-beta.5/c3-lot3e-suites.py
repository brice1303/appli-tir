# TROISIÈME CONTRÔLE, lot 3e : suites du lot 3. Ce que fait exactement le second toucher sur la photo, sur « Annuler » en tir, sur « Changer de cible » ;
# et si la bêta 4 (mon serveur 8098) faisait déjà de même.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
O = charger('c3b4', 'c3-outils-b4.py')
from c3b4 import *
L = '3e'
def xy(p, sel):
    b = p.eval_on_selector(sel, 'e => { e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def attendre_calme(p): p.wait_for_function("!document.querySelector('.sourd') && !document.querySelector('.voile.parti')"); p.wait_for_timeout(80)
with sync_playwright() as pw:
    vus = {}
    for version, base in (('bêta 5', 'http://localhost:8090/app/'), ('bêta 4', 'http://localhost:8098/app/')):
        v = {}
        # 1. tir simulé : « Annuler » le dernier impact, touché deux fois
        for ecart in (0, 150, 300, 600):
            s = S(pw, base=base, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(4); p.wait_for_timeout(300); attendre_calme(p)
            c = xy(p, '#btn-defaire'); p.touchscreen.tap(*c)
            if ecart: p.wait_for_timeout(ecart)
            p.touchscreen.tap(*c); p.wait_for_timeout(700); v[f'annuler {ecart}'] = len(s.etat()['tir']['impacts']); s.fermer()
        # 2. « Changer de cible » touché deux fois
        for ecart in (0, 150, 300):
            s = S(pw, base=base, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); attendre_calme(p); c = xy(p, '#btn-changer-cible'); p.touchscreen.tap(*c)
            if ecart: p.wait_for_timeout(ecart)
            p.touchscreen.tap(*c); p.wait_for_timeout(600); e = s.etat(); v[f'changer {ecart}'] = (e['route'], e['cible']); s.fermer()
        # 3. premier écran : chaque cible touchée deux fois à 150 ms
        for ident in ('carabine-10m', 'pistolet-10m', 'c50', 'pistolet-vitesse-25m', 'carabine-50m', 'carabine-300m'):
            s = S(pw, base=base, service_workers='block'); p = s.ouvrir(); p.wait_for_selector('[data-cible]'); c = xy(p, f'[data-cible="{ident}"]'); p.touchscreen.tap(*c); p.wait_for_timeout(150); p.touchscreen.tap(*c); p.wait_for_timeout(900)
            v[f'cible {ident}'] = s.etat()['route']; s.fermer()
        # 4. photo : endroit libre touché deux fois
        for ecart in (0, 150, 400):
            s = S(pw, base=base, jour='2026-12-29T10:00:00', service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.donner('/tmp/ce-b4/photos/doubles_5.6_noir_1.png'); p.wait_for_timeout(300); ph = s.photo(); demi = ph['vue']['demi']; n0 = len(ph['impacts'])
            r = p.eval_on_selector('#photo-vue', 'e => { e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }')
            c = (r[0] + (0.5 + 0.8 * demi / (2 * demi)) * r[2], r[1] + (0.5 - 0.8 * demi / (2 * demi)) * r[3]); p.touchscreen.tap(*c)
            if ecart: p.wait_for_timeout(ecart)
            p.touchscreen.tap(*c); p.wait_for_timeout(300); ph2 = s.photo(); nouveaux = ph2['impacts'][n0:]
            v[f'photo {ecart}'] = (len(ph2['impacts']) - n0, [(round(m['xMm'], 1), round(m['yMm'], 1)) for m in nouveaux], p.evaluate("document.querySelectorAll('#photo-marques .marque').length"), (p.inner_text('#photo-ecart') if p.query_selector('#photo-ecart') and not p.evaluate("document.querySelector('#photo-ecart').hidden") else None))
            if version == 'bêta 5' and ecart == 150: s.cap('c3-photo-deux-touchers')
            s.fermer()
        # 5. « Essayer sans caméra » touché deux fois : où en est l'essai 4 s plus tard ?
        for ecart in (None, 0, 150):
            s = S(pw, base=base, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); attendre_calme(p); c = xy(p, '#btn-essai'); p.touchscreen.tap(*c)
            if ecart is not None:
                if ecart: p.wait_for_timeout(ecart)
                p.touchscreen.tap(*c)
            p.wait_for_timeout(4000); e = s.etat(); v[f'essai {ecart}'] = (e['route'], e['tir'] and e['tir']['etat'], e['tir'] and len(e['tir']['impacts'])); s.fermer()
        vus[version] = v; print(version, v, flush=True)
    b5, b4 = vus['bêta 5'], vus['bêta 4']
    note(L, 'tir simulé, 4 impacts, « Annuler » touché deux fois (collé, 150 ms, 300 ms) : un seul impact retiré', all(b5[f'annuler {e}'] == 3 for e in (0, 150, 300)), f"impacts restants : collé {b5['annuler 0']}, 150 ms {b5['annuler 150']}, 300 ms {b5['annuler 300']}, 600 ms (voulu) {b5['annuler 600']} ; bêta 4 : {[b4[f'annuler {e}'] for e in (0, 150, 300, 600)]}")
    note(L, 'accueil, « Changer de cible » touché deux fois (collé, 150 ms, 300 ms) : la liste des cibles s\'ouvre, la cible ne change pas', all(b5[f'changer {e}'] == ('#/cible', 'c50') for e in (0, 150, 300)), f"bêta 5 : {[b5[f'changer {e}'] for e in (0, 150, 300)]} ; bêta 4 : {[b4[f'changer {e}'] for e in (0, 150, 300)]}")
    cibles = {k[6:]: v for k, v in b5.items() if k.startswith('cible ')}
    note(L, 'premier écran, une cible touchée deux fois à 150 ms : on arrive sur l\'accueil du tir, rien ne se lance', all(v == '#/tir' for v in cibles.values()), f"bêta 5 : {cibles} ; bêta 4 : { {k[6:]: v for k, v in b4.items() if k.startswith('cible ')} }")
    note(L, 'photo, endroit libre touché deux fois (collé, 150 ms) : un seul impact ajouté', b5['photo 0'][0] == 1 and b5['photo 150'][0] == 1, f"bêta 5 (impacts ajoutés, positions en mm, ronds à l'écran, message) : collé {b5['photo 0']} ; 150 ms {b5['photo 150']} ; 400 ms {b5['photo 400']} ; bêta 4 : {[b4[f'photo {e}'][:2] for e in (0, 150, 400)]}")
    note(L, '« Essayer sans caméra » touché deux fois : l\'essai est prêt 4 s plus tard, sans tir parti tout seul', all(b5[f'essai {e}'] == b5['essai None'] for e in (0, 150)), f"un toucher : {b5['essai None']} ; deux collés : {b5['essai 0']} ; deux à 150 ms : {b5['essai 150']}")
O.sauver('c3-lot3e-resultats.json')
