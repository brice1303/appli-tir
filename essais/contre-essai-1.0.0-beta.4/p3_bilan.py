# TROISIÈME CONTRÔLE. Bilan chiffré : compte, par lot, les contrôles de tous les fichiers p3_lot_*_resultats*.json.
# Le lot est donné par la première lettre du code du contrôle (les contrôles B40 à B44 sont dans le fichier du film).
import glob, json
from collections import Counter, defaultdict
NOMS = {'A': 'A. Matériel, armes', 'B': 'B. Matériel, munitions', 'C': 'C. Carnet de tir', 'D': 'D. Photo, mesure des trous et coups annoncés', 'E': 'E. Mise à jour bêta 3 → bêta 4', 'F': 'F. Non-régression', 'G': 'G. Dossier à publier', 'H': 'H. Mots de l\'interface'}
par, echecs, fichiers = defaultdict(Counter), [], sorted(glob.glob('p3_lot_*_resultats*.json'))
for f in fichiers:
    for r in json.load(open(f)):
        lot = r['code'][0]; par[lot][r['resultat']] += 1
        if r['resultat'] in ('échec', 'non fait'): echecs.append((r['resultat'], r['code'][:170], f))
tot = Counter()
print(f"{'Lot':48s} faits réussis échecs constats non faits")
for lot in sorted(par):
    c = par[lot]; faits = c['réussi'] + c['échec'] + c['constat']; tot.update(c)
    print(f"{NOMS[lot]:48s} {faits:5d} {c['réussi']:7d} {c['échec']:6d} {c['constat']:8d} {c['non fait']:9d}")
print(f"{'Total':48s} {tot['réussi'] + tot['échec'] + tot['constat']:5d} {tot['réussi']:7d} {tot['échec']:6d} {tot['constat']:8d} {tot['non fait']:9d}")
print(len(fichiers), 'fichiers de résultats :', ', '.join(fichiers))
print('\nÉchecs et non faits :')
for res, code, f in echecs: print('  ', res, '|', code, ' [' + f + ']')
