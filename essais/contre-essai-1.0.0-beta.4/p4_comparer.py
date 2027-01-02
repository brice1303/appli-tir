# QUATRIÈME CONTRÔLE. Compare le rejeu (p4_*) au second passage (p2_*) et au troisième contrôle (p3_*) :
#  1. lot D : les mesures par trou (66 photos de synthèse, deux conditions) et les relevés par photo, un à un ;
#  2. tous les fichiers rejoués : tout contrôle dont le verdict a changé, apparié par son code et son rang dans le fichier.
import glob, json, os
sortie = {}
m = {p: json.load(open(f'{p}_lot_d_mesures_par_trou.json')) for p in ('p2', 'p3', 'p4')}
for ref in ('p2', 'p3'):
    a, b = m[ref]['trous'], m['p4']['trous']
    dt = [(x['photo'], x['mode'], x['type'], {k: (x[k], y[k]) for k in x if x[k] != y[k]}) for x, y in zip(a, b) if x != y]
    dp = [(x['photo'], x['mode'], {k: (str(x[k])[:170], str(y[k])[:170]) for k in x if k != 'duree' and x[k] != y.get(k)}) for x, y in zip(m[ref]['photos'], m['p4']['photos'])]; dp = [x for x in dp if x[2]]
    sortie[f'mesures par trou, {ref} contre p4'] = dict(trous=len(b), differents=len(dt), details=dt[:10]); sortie[f'relevés par photo (hors durée), {ref} contre p4'] = dict(photos=len(m['p4']['photos']), differents=len(dp), details=dp)
    print(f"Lot D, {ref} contre p4 : {len(a)} et {len(b)} mesures par trou, différentes : {len(dt)} ; relevés par photo différents (hors durée d'analyse) : {len(dp)}")
    for x in dp: print('    ', x)
def cles(liste): return [(r['code'].split(' ')[0], sum(1 for x in liste[:i] if x['code'].split(' ')[0] == r['code'].split(' ')[0])) for i, r in enumerate(liste)]
for ref in ('p2', 'p3'):
    changes, total, sans = [], 0, []
    for f4 in sorted(glob.glob('p4_lot_*_resultats*.json')):
        fr = ref + f4[2:]
        if f4 == 'p4_lot_e_resultats_principal.json': fr = ref + '_lot_e_resultats.json'
        if not os.path.exists(fr): sans.append(f4); continue
        a, b = json.load(open(fr)), json.load(open(f4)); da, db = dict(zip(cles(a), a)), dict(zip(cles(b), b))
        for k in sorted(db):
            if k not in da: continue
            total += 1
            if da[k]['resultat'] != db[k]['resultat']: changes.append(dict(fichier=f4, code=db[k]['code'][:140], avant=da[k]['resultat'], maintenant=db[k]['resultat'], detail=db[k]['detail'][:300]))
    sortie[f'verdicts, {ref} contre p4'] = dict(compares=total, changes=changes, sans_equivalent=sans)
    print(f"\nVerdicts, {ref} contre p4 : {total} contrôles comparés, verdict changé : {len(changes)} ; fichiers p4 sans équivalent {ref} : {sans}")
    for c in changes: print(f"    {c['fichier']} | {c['code']} | {c['avant']} -> {c['maintenant']} | {c['detail'][:200]}")
json.dump(sortie, open('p4_comparaison.json', 'w'), ensure_ascii=False, indent=1)
