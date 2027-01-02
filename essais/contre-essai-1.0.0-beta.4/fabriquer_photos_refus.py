# Photos de SYNTHÈSE que l'écran photo doit refuser (lot F) : cible vue de côté, gros plan, rond coupé, photo floue,
# cible minuscule, fichiers qui ne sont pas des images. Même dessin que fabriquer_photos.py.
# Usage : python3 fabriquer_photos_refus.py <dossier de sortie>
import os, sys
import cv2
import numpy as np
from fabriquer_photos import dessiner_cible, percer, prise_de_vue, groupe, placer, TEINTES

SORTIE = sys.argv[1]
rng = np.random.default_rng(99); pts = placer(rng, 8, 'noir', 9.0, 34)
plat = dessiner_cible(4); percer(plat, 4, [groupe('rond', q, 'noir', 9.0) for q in pts], 9.0)
face = prise_de_vue(plat, 4, 1500, 1800, 2.45, graine=5)
cv2.imwrite(SORTIE + 'refus_temoin_face.png', face)                                                   # témoin : celle-ci doit être acceptée
for angle in (25, 35):
    cv2.imwrite(SORTIE + f'refus_cote_{angle}.png', prise_de_vue(plat, 4, 1500, 1800, 2.0, lacet=angle, graine=6))
# Gros plans : un carré de la photo de face (centre de la cible en (750, 900), 2,45 points par mm), agrandi à 1200 points.
for nom, x0, y0, cote in (('sans_anneau', 780, 930, 60),    # 24 mm de côté, entre deux anneaux : du noir seulement
                          ('60mm', 677, 827, 147),          # 60 mm de côté autour du centre
                          ('98mm', 630, 780, 240),          # 98 mm : les anneaux de 12,5 et 25 mm de rayon sont entiers
                          ('130mm', 591, 741, 318), ('180mm', 530, 680, 441)):
    cv2.imwrite(SORTIE + f'refus_gros_plan_{nom}.png', cv2.resize(face[y0:y0 + cote, x0:x0 + cote], (1200, 1200), interpolation=cv2.INTER_CUBIC))
cv2.imwrite(SORTIE + 'refus_rond_coupe.png', face[560:1240, 700:1500])                                 # le rond noir sort du cadre à gauche
cv2.imwrite(SORTIE + 'refus_floue.png', cv2.GaussianBlur(face, (0, 0), 16))
petit = np.empty((1800, 1500, 3), np.uint8); petit[:] = TEINTES['table']
mini = cv2.resize(face, (0, 0), fx=0.11, fy=0.11, interpolation=cv2.INTER_AREA); petit[800:800 + mini.shape[0], 660:660 + mini.shape[1]] = mini
cv2.imwrite(SORTIE + 'refus_minuscule.png', petit)
open(SORTIE + 'refus_texte.jpg', 'w').write('ceci est un texte, pas une photo\n' * 50)
open(SORTIE + 'refus_vide.png', 'wb').close()
open(SORTIE + 'refus_tronquee.png', 'wb').write(open(SORTIE + 'refus_temoin_face.png', 'rb').read()[:3000])
print(sorted(f for f in os.listdir(SORTIE) if f.startswith('refus_')))
