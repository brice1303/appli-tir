# Compléments : (a) numéros d'un groupement serré près du bord de l'image, capture propre ; (b) 20 tirs à 450 ms, graine 3 : comptés ou non ?
import sys, time
sys.path.insert(0, '/tmp/contre-essai3')
from commun import *
r = {}
s = Session()
p = s.page
ouvrir(p, 'tirs=0&graine=3')
toucher(p, '#btn-demo'); attendre_phase(p, 'cadrage'); toucher(p, '#btn-principal'); attendre_phase(p, 'serie'); time.sleep(0.3)
for dx, dy in [(0, 0), (5, 3), (-4, 6), (3, -5), (-6, -3)]:
    toucher(p, '#btn-ajouter'); time.sleep(0.12); toucher_source(p, 12 + dx, 10 + dy); time.sleep(0.15)
time.sleep(3.2)
b = boite_calque(p)
p.screenshot(path=DOS + 'N_numeros_coupes_au_bord.png', clip={'x': b['l'], 'y': b['t'], 'width': 160, 'height': 160})
r['a_bord'] = p.evaluate("""(() => { const e = window.appliTir.etat, c = document.getElementById('calque'), k = c.width / c.getBoundingClientRect().width;
  return e.etiquettes.map((q, i) => ({n: i + 1, x_ecran: Math.round(q.x / k * 10) / 10, y_ecran: Math.round(q.y / k * 10) / 10})); })()""")
# (b)
ouvrir(p, 'tirs=20&intervalle=450&graine=3')
toucher(p, '#btn-demo'); attendre_phase(p, 'cadrage'); toucher(p, '#btn-principal'); attendre_phase(p, 'serie')
t0 = time.time(); suivi = []
while time.time() - t0 < 16:
    suivi.append((round(time.time() - t0, 1), len(etat(p)['impacts']))); time.sleep(1)
e = etat(p); ver = e['verite']; imp = e['impacts']
manques = []
for i, v in enumerate(ver):
    d = min([math.hypot(m['x'] - v['x'], m['y'] - v['y']) for m in imp] or [999])
    if d > 6: manques.append({'tir': i + 1, 'x': round(v['x'], 1), 'y': round(v['y'], 1), 'plus_proche_impact_px': round(d, 1), 'cles': sorted(v.keys()),
                              'voisin_le_plus_proche_px': round(min(math.hypot(w['x'] - v['x'], w['y'] - v['y']) for j, w in enumerate(ver) if j != i), 1)})
r['b_450ms'] = {'programmes': len(ver), 'comptes': len(imp), 'suivi': suivi, 'non_retrouves': manques, 'exemple_verite': ver[0]}
sortie('t8_complements', r, s.journal)
s.fermer()
