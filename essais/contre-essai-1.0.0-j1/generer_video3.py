# Troisième vidéo d'essai du testeur : rafale. 10 trous de 5,6 mm, un toutes les 180 ms à partir de 8 s,
# chacun avec une secousse de départ de coup (21 px vidéo = 14 px à l'analyse, amortie en 0,35 s), comme le fait le tir simulé de l'appli.
# Attendu : 10 impacts, aucun de plus.
import json, sys
import numpy as np, cv2
import generer_video as gv
from generer_video import fond, L, H, IPS, MM_PAR_PX, CX, CY

DUREE = 24.0
POS = [(12, -24), (40, -36), (36, -51), (28, 2), (52, -14), (8, -48), (60, -40), (22, -66), (-6, -12), (46, 14)]
TIRS = [(8.0 + 0.18 * i, float(x), float(y)) for i, (x, y) in enumerate(POS)]

def main(sortie):
    gv.CALIBRE = 5.6
    rng = np.random.default_rng(11)
    etats = [fond()]
    for (_, x, y) in TIRS: etats.append(gv.trou(etats[-1], x, y))
    etats = [cv2.GaussianBlur(e, (0, 0), 0.9) for e in etats]
    phases = rng.uniform(0, 6.28, (len(TIRS), 2))
    with open(sortie, "wb") as f:
        for i in range(int(DUREE * IPS)):
            t = i / IPS
            k = sum(1 for (ti, _, _) in TIRS if t >= ti)
            dx = dy = 0.0
            for j, (ti, _, _) in enumerate(TIRS):
                dt = t - ti
                if 0 <= dt < 0.35:
                    a = 21 * np.exp(-dt / 0.0875); dx += a * np.cos(phases[j][0]); dy += a * np.sin(phases[j][0])
            g = etats[k]
            if dx or dy:
                g = cv2.warpAffine(g, np.float32([[1, 0, dx], [0, 1, dy]]), (L, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            g = g.astype(np.float32) + rng.normal(0, 2.0, (H, L)).astype(np.float32)
            ok, jpg = cv2.imencode(".jpg", cv2.cvtColor(np.clip(g, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
            f.write(jpg.tobytes())
    json.dump({"duree_s": DUREE, "mm_par_px": MM_PAR_PX, "centre_px": [CX, CY], "calibre_mm": 5.6, "tirs": [{"t_s": t, "xMm": x, "yMm": y} for (t, x, y) in TIRS]}, open(sortie.replace(".mjpeg", ".json"), "w"), indent=1)
main(sys.argv[1])
