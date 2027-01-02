# Fabrique le film de SYNTHÈSE injecté à la place de la caméra (lot F, tir en direct). Générateur du testeur :
# une cible C50 dessinée par mon code (le même dessin que mes photos), immobile, vue de face, un peu de bruit d'une image à l'autre ;
# trois trous de 9 mm apparaissent à 9, 12 et 15 secondes. 1280 x 720, 8 images par seconde, 20 secondes.
# Usage : python3 fabriquer_film.py <dossier>  -> <dossier>/cible.y4m, et verite_film.json dans le dossier du script.
import json, os, subprocess, sys
import cv2
import numpy as np

SORTIE = sys.argv[1]
ICI = os.path.dirname(os.path.abspath(__file__)) + '/'
L, H, IPS, DUREE = 1280, 720, 8, 20
PX_PAR_MM = 0.74                         # la cible (500 mm) occupe la moitié de la hauteur : l'appli doit s'en rapprocher seule
CENTRE = (690, 350)
TIRS = [(9.0, 28.0, -17.0, 'noir'), (12.0, -22.0, 31.0, 'noir'), (15.0, 52.0, 12.0, 'noir')]   # instant (s), x et y en mm (y vers le bas), zone
CAL = 9.0
zones = [z['diametre_mm'] / 2 for z in next(c for c in json.load(open(ICI + '../../app/donnees/cibles.json'))['cibles'] if c['id'] == 'c50')['zones']]


def scene(tirs, s=4):
    """Scène à plat, s pixels par mm, 900 x 900 mm : mur, carton, rond noir, anneaux, trous déjà tirés."""
    n = 900 * s; im = np.full((n, n), 118, np.uint8); c = n / 2
    pt = lambda x, y: (int(round((c + x * s) * 16)), int(round((c + y * s) * 16)))
    cv2.rectangle(im, pt(-275, -260), pt(275, 260), 212, -1, cv2.LINE_AA, 4)
    cv2.circle(im, pt(0, 0), int(100 * s * 16), 38, -1, cv2.LINE_AA, 4)
    for r in zones:
        if abs(r - 100) > 0.01: cv2.circle(im, pt(0, 0), int(r * s * 16), 205 if r < 100 else 55, max(1, int(0.8 * s)), cv2.LINE_AA, 4)
    for _, x, y, zone in tirs: cv2.circle(im, pt(x, y), int(CAL / 2 * s * 16), 228 if zone == 'noir' else 48, -1, cv2.LINE_AA, 4)
    return im


def image(tirs):
    s = 4; plat = cv2.GaussianBlur(scene(tirs, s), (0, 0), 0.45 * s / PX_PAR_MM)
    M = np.array([[PX_PAR_MM / s, 0, CENTRE[0] - 450 * PX_PAR_MM], [0, PX_PAR_MM / s, CENTRE[1] - 450 * PX_PAR_MM]])
    return cv2.warpAffine(plat, M, (L, H), flags=cv2.INTER_AREA, borderValue=118).astype(np.float32)


os.makedirs(SORTIE, exist_ok=True)
etats = [image(TIRS[:k]) for k in range(len(TIRS) + 1)]
rng = np.random.default_rng(4)
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{L}x{H}', '-r', str(IPS), '-i', '-', '-pix_fmt', 'yuv420p', SORTIE + '/cible.y4m'], stdin=subprocess.PIPE)
for i in range(IPS * DUREE):
    t = i / IPS; k = sum(1 for tir in TIRS if tir[0] <= t)
    ff.stdin.write(np.clip(etats[k] + rng.normal(0, 1.6, (H, L)), 0, 255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()
json.dump(dict(largeur=L, hauteur=H, ips=IPS, duree_s=DUREE, px_par_mm=PX_PAR_MM, centre=CENTRE, calibre=CAL, tirs=[dict(t=t, x=x, y=y, zone=z) for t, x, y, z in TIRS]), open(ICI + 'verite_film.json', 'w'), indent=1)
print('film :', IPS * DUREE, 'images', L, 'x', H, '->', SORTIE + '/cible.y4m', os.path.getsize(SORTIE + '/cible.y4m') // 1000000, 'Mo')
