# QUATRIÈME CONTRÔLE. Photos de SYNTHÈSE pour le cas limite demandé : une tache à plusieurs balles (amas de trois en ligne, amas de trois en
# triangle, doublé à 30 %) avec un trou seul tout proche, NON relié à elle. Même générateur qu'aux autres passages (fabriquer_photos.py) :
# cible dessinée, trous = ronds nets, prise de vue de face. Aucune photo réelle.
# Usage : python3 p4_fabriquer_photos_voisin.py /tmp/ce-b4/photos_p4/   -> des PNG, et p4_verite_photos_voisin.json dans ce dossier.
import json, math, os, sys
import cv2
SORTIE = sys.argv[1]
from fabriquer_photos import dessiner_cible, percer, prise_de_vue, groupe, ICI

R, A = 62.5, math.radians(200)                      # la tache est au milieu d'une zone du noir, entre deux traits d'anneau (50 et 75 mm)
CENTRE = (round(R * math.cos(A), 2), round(R * math.sin(A), 2)); RADIAL, TANGENT = (math.cos(A), math.sin(A)), (-math.sin(A), math.cos(A))
LOIN = [(round(r * math.cos(math.radians(a)), 2), round(r * math.sin(math.radians(a)), 2)) for r, a in ((37.5, 20), (87.5, 80), (62.5, 320), (37.5, 120))]
plans = []
for cal in (5.6, 9.0):
    for genre, distances in (('ligne', (1.15, 1.3, 1.45, 1.7)), ('triangle', (1.25, 1.4, 1.7)), ('double', (1.12, 1.3))):
        for d in distances:
            if genre == 'ligne':        # trois balles en ligne le long du rayon ; le voisin est sur le côté, à d calibres du centre de la ligne
                tache = groupe('amas', CENTRE, 'noir', cal, pas=0.7, disposition='ligne', angle=200); sens = TANGENT
            elif genre == 'triangle':   # le voisin est du côté plat du triangle (direction locale +y, tournée de l'angle du triangle)
                tache = groupe('amas', CENTRE, 'noir', cal, pas=0.8, disposition='triangle', angle=200); sens = TANGENT   # tourné de 200° : son côté plat regarde le long de la tangente
            else:
                tache = groupe('double', CENTRE, 'noir', cal, decalage=0.3, angle=200); sens = TANGENT
            voisin = groupe('rond', (round(CENTRE[0] + d * cal * sens[0], 2), round(CENTRE[1] + d * cal * sens[1], 2)), 'noir', cal); voisin['role'] = 'voisin'; tache['role'] = 'tache'
            plans.append(dict(nom=f"voisin_{genre}_{cal:g}_{int(round(d * 100))}", serie='voisin', cal=cal, zone='noir', genre=genre, distance_cal=d, groupes=[tache, voisin] + [groupe('rond', q, 'noir', cal) for q in LOIN]))
os.makedirs(SORTIE, exist_ok=True); verite = {}
for k, p in enumerate(plans):
    plat = dessiner_cible(4); percer(plat, 4, p['groupes'], p['cal'])
    cv2.imwrite(SORTIE + p['nom'] + '.png', prise_de_vue(plat, 4, graine=900 + k, largeur=1500, hauteur=1800, px_par_mm=2.45))
    verite[p['nom']] = dict(serie='voisin', vue='face', calibre=p['cal'], zone='noir', px_par_mm=2.45, taille=[1500, 1800], genre=p['genre'], distance_cal=p['distance_cal'], balles=sum(len(g['centres_xy']) for g in p['groupes']),
                            groupes=[dict(type=g['type'], role=g.get('role'), centre=list(g['centre']), decalage=g.get('decalage'), pas=g.get('pas'), disposition=g.get('disposition'), sur_trait=g['sur_trait'], balles=[dict(x=c[0], y=c[1]) for c in g['centres_xy']]) for g in p['groupes']])
    print(p['nom'], verite[p['nom']]['balles'], 'balles', 'sur un trait :', [g['sur_trait'] for g in p['groupes'][:2]], flush=True)
json.dump(verite, open(ICI + 'p4_verite_photos_voisin.json', 'w'), ensure_ascii=False, indent=1)
print(len(verite), 'photos de synthèse')
