# SECOND CONTRÔLE, rejoué : lot I (1) du premier passage : non-régression de l'analyse d'une photo. Les 80 photos de synthèse du contre-essai précédent sont données à la bêta 4
# (copie exacte, servie par mon serveur 8098) et à la bêta 5 (serveur de l'équipe) : même décision, mêmes impacts proposés ?
import glob
import sys, importlib.util
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
O = charger('c2b4', 'c2-outils-b4.py')
from c2b4 import *
L = 'I'
photos = sorted(glob.glob('/tmp/ce-b4/photos/*.png') + glob.glob('/tmp/ce-b4/photos/*.jpg'))
photos = [f for f in photos if not os.path.basename(f).startswith('apercu')]
res = {}
with sync_playwright() as pw:
    for nom, base in (('b4', 'http://localhost:8098/app/'), ('b5', 'http://localhost:8090/app/')):
        s = S(pw, base=base, jour='2026-12-27T10:00:00', service_workers='block'); p = s.ouvrir(); s.choisir('c50'); res[nom] = {}
        for f in photos:
            s.aller('#/photo', '#btn-photo-choisir')
            try:
                r = s.donner(f)
                if r[0] == 'correction':
                    ph = s.photo(); res[nom][os.path.basename(f)] = ('correction', sorted((round(i['xMm'], 1), round(i['yMm'], 1)) for i in ph['impacts']), ph.get('trouMm'))
                    p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
                else: res[nom][os.path.basename(f)] = ('refus', r[1][:80], None)
            except Exception as ex:
                res[nom][os.path.basename(f)] = ('erreur', str(ex)[:80], None); s.ouvrir(); 
        res[nom + '_console'] = s.logs[:5]; s.fermer()
diff = {k: (res['b4'][k], res['b5'][k]) for k in res['b4'] if res['b4'][k] != res['b5'][k]}
corr = sum(1 for v in res['b5'].values() if v[0] == 'correction'); refus = sum(1 for v in res['b5'].values() if v[0] == 'refus')
note(L, f'{len(photos)} photos de synthèse : la bêta 5 décide et propose comme la bêta 4 (accepte ou refuse, mêmes impacts au dixième de millimètre)', not diff and not any(v[0] == 'erreur' for v in res['b5'].values()), f"{corr} acceptées, {refus} refusées ; différences : {len(diff)} {list(diff.items())[:3]}")
note(L, 'photos : console de la bêta 5', not [x for x in res['b5_console'] if 'blocked by Playwright' not in x], res['b5_console'])
json.dump({'b4': res['b4'], 'b5': res['b5']}, open(DOSSIER + 'c2-rejoue-photos-ab-details.json', 'w'), ensure_ascii=False)
O.sauver('c2-rejoue-photos-ab-resultats.json')
