#!/usr/bin/env python3
"""Réunit les lots du contrôle négatif rejoués sur des copies du projet (voir controle_negatif.py).

Usage : python3 essais/assembler_controles.py <copie du projet> [<copie>...]
Refuse d'écrire si une copie n'a pas le même code que ce projet (appli et essais), si un défaut manque ou figure deux fois,
ou si un lot n'est pas fini. Écrit essais/controle-negatif-<version>.json, dans l'ordre de la liste des défauts.
"""
import hashlib, json, pathlib, sys

R = pathlib.Path(__file__).resolve().parent.parent
VERSION = json.loads((R / 'package.json').read_text())['version']


def empreinte(racine):
    h = hashlib.sha256()
    for f in sorted([*(racine / 'app').rglob('*'), racine / 'essais' / 'navigateur' / 'test_appli.py', racine / 'essais' / 'controle_negatif.py', racine / 'package.json']):
        if f.is_file():
            h.update(str(f.relative_to(racine)).encode()); h.update(f.read_bytes())
    return h.hexdigest()


ici = empreinte(R)
source = (R / 'essais' / 'controle_negatif.py').read_text()
corps = source.split("\n# Un essai qui échoue")[0]
ns = {}; exec(corps[corps.index('MIN, CSS, MAT'):], ns)
attendus = [d[0] for d in ns['DEFAUTS']]
vus = {}
for chemin in sys.argv[1:]:
    copie = pathlib.Path(chemin).resolve()
    if empreinte(copie) != ici:
        sys.exit(f'REFUSÉ : {copie} n\'a pas le même code (appli ou essais) que ce projet.')
    lots = sorted((copie / 'essais').glob(f'controle-negatif-{VERSION}-lot-*.json'))
    if not lots:
        sys.exit(f'REFUSÉ : aucun lot fini dans {copie}.')
    for lot in lots:
        for x in json.loads(lot.read_text()):
            if x['defaut_remis'] in vus:
                sys.exit(f"REFUSÉ : défaut rejoué deux fois : {x['defaut_remis']}")
            vus[x['defaut_remis']] = x
manquants = [n for n in attendus if n not in vus]
en_trop = [n for n in vus if n not in attendus]
if manquants or en_trop:
    sys.exit(f'REFUSÉ : {len(manquants)} défaut(s) non rejoué(s) ({manquants[:3]}), {len(en_trop)} inconnu(s).')
bilan = [vus[n] for n in attendus]
(R / 'essais' / f'controle-negatif-{VERSION}.json').write_text(json.dumps(bilan, ensure_ascii=False, indent=1) + '\n')
print(sum(x['detecte'] for x in bilan), 'défauts détectés sur', len(bilan), f'— essais/controle-negatif-{VERSION}.json, code d\'empreinte {ici[:12]}')
for x in bilan:
    if not x['detecte']:
        print('NON VU :', x['defaut_remis'])
