# SECOND CONTRÔLE : photos analysées avec une arme dont le calibre est connu, bêta 4 (mon serveur 8098) contre bêta 5 : mêmes impacts proposés ?
import sys, importlib.util, glob
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
O = charger('c2b4', 'c2-outils-b4.py')
from c2b4 import *
L = 'rejoué'
photos = [f for f in sorted(glob.glob('/tmp/ce-b4/photos/*.png')) if os.path.basename(f).startswith(('doubles_', 'amas_', 'seuls_')) and 'biais' not in f and 'tel' not in f][:16]
res = {}
with sync_playwright() as pw:
    for nom, base in (('b4', 'http://localhost:8098/app/'), ('b5', 'http://localhost:8090/app/')):
        res[nom] = {}
        for cal in ('5.6', '9'):
            s = S(pw, base=base, jour='2026-12-29T10:00:00', service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.arme('Arme ' + cal, calibre=cal); p.wait_for_function("!document.querySelector('.voile')")
            for f in [x for x in photos if f'_{cal}_' in x]:
                s.aller('#/photo', '#btn-photo-choisir'); r = s.donner(f)
                if r[0] == 'correction':
                    ph = s.photo(); res[nom][os.path.basename(f)] = sorted((round(i['xMm'], 1), round(i['yMm'], 1)) for i in ph['impacts']); p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
                else: res[nom][os.path.basename(f)] = 'refus'
            s.fermer()
diff = {k: (len(res['b4'][k]), len(res['b5'][k])) for k in res['b4'] if res['b4'][k] != res['b5'][k]}
note(L, f'{len(res["b5"])} photos avec le calibre de l\'arme connu : la bêta 5 propose les mêmes impacts que la bêta 4, au dixième de millimètre', not diff, f"nombres d'impacts proposés : { {k: len(v) for k, v in res['b5'].items()} } ; différences : {diff}")
O.sauver('c2-rejoue-photos-ab-calibre-resultats.json')
