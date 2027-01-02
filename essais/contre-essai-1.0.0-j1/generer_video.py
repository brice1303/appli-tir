# Fabrique la vidéo d'essai du testeur : une cible C50 dessinée, 5 trous de 9 mm qui apparaissent à des instants connus.
# Vidéo de synthèse (pas une vraie caméra) : elle sert à faire passer le chemin « caméra » de l'appli dans Chromium
# (--use-file-for-fake-video-capture). Format MJPEG, 30 images par seconde, 960 x 720.
import json, sys
import numpy as np, cv2

L, H, IPS = 960, 720, 30
DUREE = float(sys.argv[2]) if len(sys.argv) > 2 else 50.0
MM_PAR_PX = 200 / 300          # rond noir de 200 mm = 300 px de diamètre
CX, CY = 487.0, 352.0          # centre de la cible, volontairement pas au milieu de l'image
CALIBRE = 9.0
TIRS = [  # instant (s), x mm (droite), y mm (bas)
    (10.0, 20.0, -30.0), (14.0, -45.0, 10.0), (18.0, 60.0, 55.0), (22.0, -8.0, 4.0), (26.0, -112.0, -40.0),
]
PAPIER, NOIR = 222, 28

def fond():
    s = 4  # dessin en grand puis réduction : bords adoucis
    im = np.full((H * s, L * s), PAPIER, np.uint8)
    c = (int(CX * s), int(CY * s))
    px = lambda mm: int(round(mm / MM_PAR_PX * s))
    for r in range(125, 251, 25): cv2.circle(im, c, px(r), NOIR + 20, max(1, int(0.6 / MM_PAR_PX * s)), cv2.LINE_AA)
    cv2.circle(im, c, px(100), NOIR, -1, cv2.LINE_AA)
    for r in (25, 50, 75): cv2.circle(im, c, px(r), 200, max(1, int(0.6 / MM_PAR_PX * s)), cv2.LINE_AA)
    return cv2.resize(im, (L, H), interpolation=cv2.INTER_AREA)

def trou(im, x_mm, y_mm):
    s = 4
    grand = cv2.resize(im, (L * s, H * s), interpolation=cv2.INTER_LINEAR)
    c = (int(round((CX + x_mm / MM_PAR_PX) * s)), int(round((CY + y_mm / MM_PAR_PX) * s)))
    dans_noir = (x_mm ** 2 + y_mm ** 2) ** 0.5 < 100
    cv2.circle(grand, c, int(round(CALIBRE / 2 / MM_PAR_PX * s)), 205 if dans_noir else 45, -1, cv2.LINE_AA)
    return cv2.resize(grand, (L, H), interpolation=cv2.INTER_AREA)

def main(sortie):
    rng = np.random.default_rng(2026)
    etats = [fond()]
    for (_, x, y) in TIRS: etats.append(trou(etats[-1], x, y))
    etats = [cv2.GaussianBlur(e, (0, 0), 0.9) for e in etats]
    with open(sortie, "wb") as f:
        for i in range(int(DUREE * IPS)):
            t = i / IPS
            k = sum(1 for (ti, _, _) in TIRS if t >= ti)
            g = etats[k].astype(np.float32) + rng.normal(0, 2.0, (H, L)).astype(np.float32)
            bgr = cv2.cvtColor(np.clip(g, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
            ok, jpg = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 88])
            f.write(jpg.tobytes())
    cv2.imwrite(sortie.replace(".mjpeg", "_derniere_image.png"), np.clip(etats[-1], 0, 255).astype(np.uint8))
    json.dump({"largeur": L, "hauteur": H, "ips": IPS, "duree_s": DUREE, "mm_par_px": MM_PAR_PX, "centre_px": [CX, CY], "calibre_mm": CALIBRE,
               "tirs": [{"t_s": t, "xMm": x, "yMm": y} for (t, x, y) in TIRS]}, open(sortie.replace(".mjpeg", ".json"), "w"), indent=1)

if __name__ == "__main__": main(sys.argv[1])
