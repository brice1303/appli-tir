# TROISIÈME CONTRÔLE. Compare, contrôle par contrôle, les résultats du rejeu (p3_lot_*) à ceux du second passage (p2_lot_*) :
# tout contrôle dont le verdict a changé est listé. Les contrôles sont appariés par leur code et leur rang dans le fichier.
import glob, json, os
changes, total, absents = [], 0, []
for f2 in sorted(glob.glob('p2_lot_*_resultats*.json')):
    f3 = 'p3_' + f2[3:]
    if not os.path.exists(f3): absents.append(f2); continue
    a, b = json.load(open(f2)), json.load(open(f3))
    cle = lambda liste: [(r['code'].split(' ')[0], sum(1 for x in liste[:i] if x['code'].split(' ')[0] == r['code'].split(' ')[0])) for i, r in enumerate(liste)]
    da, db = dict(zip(cle(a), a)), dict(zip(cle(b), b))
    for k in sorted(set(da) | set(db)):
        total += 1; ra, rb = da.get(k), db.get(k)
        if (ra or {}).get('resultat') != (rb or {}).get('resultat'):
            changes.append(dict(fichier=f3, code=(rb or ra)['code'][:150], second_passage=(ra or {}).get('resultat', 'absent'), troisieme_controle=(rb or {}).get('resultat', 'absent'), detail=(rb or ra)['detail'][:400]))
print(f"{total} contrôles comparés ; verdict changé : {len(changes)}")
for c in changes: print(f"  {c['fichier']} | {c['code']} | {c['second_passage']} -> {c['troisieme_controle']} | {c['detail']}")
print('fichiers du second passage non rejoués :', absents or 'aucun')
json.dump(dict(compares=total, changes=changes, non_rejoues=absents), open('p3_comparaison.json', 'w'), ensure_ascii=False, indent=1)
