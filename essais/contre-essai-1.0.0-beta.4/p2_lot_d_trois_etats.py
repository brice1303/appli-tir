# SECOND PASSAGE. Lot D : le même tableau pour trois états de l'appli, à partir de mes mesures par trou (photos de SYNTHÈSE, 66 photos, deux conditions) :
# premier passage (lot_d_mesures_par_trou.json), état de 20 h 17 (p2_lot_d_mesures_par_trou_20h.json, relevé avant la retouche de 21 h 04),
# appli finale (p2_lot_d_mesures_par_trou.json). Aucun navigateur ici : seulement des comptes.
import json
from collections import defaultdict
ETATS = (('premier passage', 'lot_d_mesures_par_trou.json'), ('20 h 17', 'p2_lot_d_mesures_par_trou_20h.json'), ('appli finale', 'p2_lot_d_mesures_par_trou.json'))
sortie = {}
for nom, fichier in ETATS:
    d = json.load(open(fichier))['trous']; sortie[nom] = {}
    for mode in ('inconnue', 'indiquee'):
        t = [x for x in d if x['mode'] == mode]; seuls = [x for x in t if x['balles'] == 1]; dbl = [x for x in t if x['type'] == 'double']; amas = [x for x in t if x['balles'] == 3]
        par_photo = defaultdict(list)
        for x in t: par_photo[x['photo']].append(x)
        manque = {p: l for p, l in par_photo.items() if sum(x['balles'] for x in l) > sum(x['proposes'] for x in l)}
        bon = [p for p, l in manque.items() if any(x['rang'] == 0 and x['balles'] > x['proposes'] for x in l)]
        sortie[nom][mode] = {
            'trous seuls': len(seuls), 'trous seuls comptés pour deux': sum(1 for x in seuls if x['proposes'] > 1), 'lesquels': sorted((x['photo'], x['type'], x['facteur']) for x in seuls if x['proposes'] > 1), 'trous seuls manqués': sum(1 for x in seuls if x['proposes'] == 0),
            'doublés comptés pour deux, par décalage': {f"{int(dec * 100)} %": f"{sum(1 for x in dbl if x['decalage'] == dec and x['proposes'] == 2)} sur {sum(1 for x in dbl if x['decalage'] == dec)}" for dec in sorted(set(x['decalage'] for x in dbl))},
            'amas de trois : impacts proposés': [(x['photo'], x['disposition'], x['proposes']) for x in amas], 'impacts proposés en tout': sum(x['proposes'] for x in t),
            'photos où il manque une balle': len(manque), 'dont le premier trou désigné cache bien une balle de plus': len(bon)}
        print(nom, '|', mode, '|', json.dumps(sortie[nom][mode], ensure_ascii=False))
json.dump(sortie, open('p2_lot_d_trois_etats.json', 'w'), ensure_ascii=False, indent=1)
