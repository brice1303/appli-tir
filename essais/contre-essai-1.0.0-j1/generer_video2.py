# Seconde vidéo d'essai du testeur : même cible C50 de synthèse, avec des secousses de l'image.
#   8 s et 12 s : un trou de 9 mm, avec une secousse brève (14 px, amortie en 0,35 s) comme un départ de coup ;
#   18 s à 20,5 s : secousse entretenue (±10 px, sans nouveau trou), comme un pied heurté ou des voisins qui tirent ;
#   30 s : la cible reste décalée de 6 px (téléphone déplacé).
# Attendu : 2 impacts, aucun de plus.
import json, sys
import numpy as np, cv2
from generer_video import fond, trou, L, H, IPS, MM_PAR_PX, CX, CY, CALIBRE

DUREE = 40.0
TIRS = [(8.0, 20.0, -30.0), (12.0, -45.0, 10.0)]

def main(sortie):
    rng = np.random.default_rng(7)
    etats = [fond()]
    for (_, x, y) in TIRS: etats.append(trou(etats[-1], x, y))
    etats = [cv2.GaussianBlur(e, (0, 0), 0.9) for e in etats]
    journal = []
    with open(sortie, "wb") as f:
        for i in range(int(DUREE * IPS)):
            t = i / IPS
            k = sum(1 for (ti, _, _) in TIRS if t >= ti)
            dx = dy = 0.0
            for (ti, _, _) in TIRS:
                dt = t - ti
                if 0 <= dt < 0.35:
                    a = 14 * np.exp(-dt / 0.0875); dx += a * np.cos(dt * 60); dy += a * np.sin(dt * 47)
            if 18.0 <= t < 20.5:
                dx += rng.uniform(-10, 10); dy += rng.uniform(-10, 10)
            if t >= 30.0:
                dx += 6.0; dy += 2.0
            g = etats[k]
            if dx or dy:
                g = cv2.warpAffine(g, np.float32([[1, 0, dx], [0, 1, dy]]), (L, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            g = g.astype(np.float32) + rng.normal(0, 2.0, (H, L)).astype(np.float32)
            bgr = cv2.cvtColor(np.clip(g, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
            ok, jpg = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 88])
            f.write(jpg.tobytes())
    json.dump({"duree_s": DUREE, "mm_par_px": MM_PAR_PX, "centre_px": [CX, CY], "tirs": [{"t_s": t, "xMm": x, "yMm": y} for (t, x, y) in TIRS],
               "secousses": [{"de_s": 18.0, "a_s": 20.5, "amplitude_px": 10}], "decalage_definitif": {"a_partir_de_s": 30.0, "px": [6, 2]}}, open(sortie.replace(".mjpeg", ".json"), "w"), indent=1)
main(sys.argv[1])
