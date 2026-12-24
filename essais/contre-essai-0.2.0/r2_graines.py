# Contre-essai 0.2.0 : balayage de graines à 2 tirs par seconde (défauts 1 et 2).
import sys, json
sys.path.insert(0, '/tmp/testeur')
from lib import *
R = []
for g in (2, 4, 5, 6, 8, 9, 10, 11):
    s = Session(); p = s.page
    try:
        ouvrir(p, f'tirs=12&intervalle=500&graine={g}'); demarrer_demo(p); prendre_reference(p); attendre_fin_tirs(p, 4500)
        e = etat(p); pa, ma, su = apparier(e['impacts'], e['verite'])
        x = {'graine': g, 'comptes': len(e['impacts']), 'verite': len(e['verite']), 'manques': [[round(e['verite'][i]['x']), round(e['verite'][i]['y'])] for i in ma], 'en_trop': [[round(e['impacts'][j]['x']), round(e['impacts'][j]['y'])] for j in su], 'journal': s.journal}
        if ma or su: p.screenshot(path=DOS + f'R2_graine{g}.png')
    except Exception as ex:
        x = {'graine': g, 'ERREUR_ESSAI': str(ex)[:200]}
    R.append(x); print(json.dumps(x, ensure_ascii=False), flush=True); s.fermer()
ecrire('r2_graines.json', R)
