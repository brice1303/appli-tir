# SECOND PASSAGE. Lot C, complément : 300 carnets tirés au hasard (graine fixe), avec des dates serrées autour des limites
# (deux mois pile, un jour de moins, fins de mois, 29 février, dix et douze mois). Pour chacun, les phrases de l'appli
# (obtenues hors navigateur par p2_phrases_carnet.mjs) sont comparées à ma lecture de la règle, par force brute (p2_regle_carnet.py).
import random, subprocess
from p2_outils import *
from p2_regle_carnet import *
L = 'C'
rng = random.Random(20261227)
JOURS = ['2026-12-27', '2028-02-29', '2025-02-28', '2027-03-31', '2026-08-31', '2027-01-01', '2024-03-01', '2026-06-15']
cas = []
for k in range(300):
    auj = jour(rng.choice(JOURS)); dates = []
    for _ in range(rng.randint(0, 6)):
        t = rng.random()
        if dates and t < 0.30: d = plus_mois(rng.choice(dates), rng.choice([2, 2, -2, 10, 12, -10])) + dt.timedelta(days=rng.choice([-1, 0, 0, 1]))
        elif t < 0.45: d = plus_mois(auj, -rng.choice([2, 4, 10, 12, 14])) + dt.timedelta(days=rng.choice([-1, 0, 1]))
        elif t < 0.55: m = plus_mois(auj.replace(day=1), -rng.randint(0, 14)); d = plus_mois(m, 1) - dt.timedelta(days=1)      # fin de mois
        else: d = auj - dt.timedelta(days=rng.randint(0, 470))
        if d <= auj: dates.append(d)
    cas.append(dict(aujourdhui=auj.isoformat(), seances=[dict(date_locale=d.isoformat(), controlee=rng.random() < 0.85) for d in dates]))
sortie = subprocess.run(['node', DOSSIER + 'p2_phrases_carnet.mjs'], input=json.dumps(cas), capture_output=True, text=True)
assert sortie.returncode == 0, sortie.stderr[-500:]
phrases = json.loads(sortie.stdout)
fautes, vus = [], dict(complet=0, attention=0, depasse=0, alerte=0, aujourdhui=0, non_comptees=0, aucune=0)
for c, ph in zip(cas, phrases):
    a = attendu([(jour(x['date_locale']), x['controlee']) for x in c['seances']], jour(c['aujourdhui'])); v = lu(ph); e = ecarts(a, v)
    vus['complet'] += a['complet']; vus['attention'] += a['attention'] is not None; vus['depasse'] += a['depasse']; vus['alerte'] += a['alerte']; vus['aujourdhui'] += a['prochaine'] == 'aujourdhui'; vus['non_comptees'] += a['non_comptees'] > 0; vus['aucune'] += a['nombre'] == 0
    if e: fautes.append(dict(cas=c, phrases=ph, ecarts=e))
json.dump(fautes, open(DOSSIER + 'p2_lot_c_hasard_ecarts.json', 'w'), ensure_ascii=False, indent=1)
note(L, 'C90 300 carnets tirés au hasard : les phrases de l\'appli disent ce que donne ma lecture de la règle (compte, séances retenues, dernier jour, date utile, séances à faire, séance qui sortira, pratique)', not fautes,
     f"{len(cas) - len(fautes)} carnets sans écart sur {len(cas)} ; situations rencontrées : {vus} ; premiers écarts : {[(f['cas'], f['ecarts']) for f in fautes[:3]]}")
sauver('lot_c_resultats_hasard.json')
