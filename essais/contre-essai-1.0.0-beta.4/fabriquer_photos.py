# Fabrique les photos de SYNTHÈSE du lot D (mesure des trous, doublés, coups annoncés). Générateur du testeur, écrit à part
# de celui de l'équipe : dessin de la cible à plat (numpy + OpenCV), trous = réunion de ronds, puis vue par un appareil
# photo simulé (projection d'un plan incliné), un peu de bruit et un éclairage inégal. Aucune photo réelle n'est utilisée.
# Usage : python3 fabriquer_photos.py <dossier de sortie>   -> des PNG, et verite_photos.json dans le dossier du script.
# Repère de la vérité : millimètres autour du centre de la cible, x vers la droite, y vers le bas.
import json, math, os, sys
import cv2
import numpy as np

SORTIE = sys.argv[1] if len(sys.argv) > 1 else '/tmp/ce-b4/photos/'
ICI = os.path.dirname(os.path.abspath(__file__)) + '/'
C50 = next(c for c in json.load(open(ICI + '../../app/donnees/cibles.json'))['cibles'] if c['id'] == 'c50')
RV = C50['visuel_mm'] / 2                                  # 100 mm
RAYONS = [z['diametre_mm'] / 2 for z in C50['zones']]      # 25 ... 250 mm
CARTON = (550, 520)
DEMI = 350                                                 # la scène à plat couvre 700 x 700 mm
TEINTES = dict(table=(126, 140, 150), carton=(188, 214, 226), noir=(40, 38, 38), trait_clair=(214, 220, 222), trait_sombre=(52, 50, 50),
               trou_noir=(220, 231, 236), trou_clair=(50, 55, 60))   # BGR


def dessiner_cible(s):
    """La cible à plat, à s pixels par millimètre."""
    n = int(2 * DEMI * s)
    im = np.empty((n, n, 3), np.uint8); im[:] = TEINTES['table']
    c = n / 2
    pt = lambda x, y: (int(round((c + x * s) * 16)), int(round((c + y * s) * 16)))
    cv2.rectangle(im, pt(-CARTON[0] / 2, -CARTON[1] / 2), pt(CARTON[0] / 2, CARTON[1] / 2), TEINTES['carton'], -1, cv2.LINE_AA, 4)
    cv2.circle(im, pt(0, 0), int(round(RV * s * 16)), TEINTES['noir'], -1, cv2.LINE_AA, 4)
    ep = max(1, int(round(0.6 * s)))
    for r in RAYONS + [C50['mouche_mm'] / 2]:
        if abs(r - RV) < 0.01: continue
        cv2.circle(im, pt(0, 0), int(round(r * s * 16)), TEINTES['trait_clair'] if r < RV else TEINTES['trait_sombre'], ep, cv2.LINE_AA, 4)
    return im


def forme(groupe, cal):
    """Rend la liste des morceaux du trou : ('rond', x, y, d) | ('ovale', x, y, d1, d2, angle) | ('triangle', [3 points])."""
    t, (x, y), a = groupe['type'], groupe['centre'], math.radians(groupe.get('angle', 0))
    ux, uy = math.cos(a), math.sin(a)
    if t == 'rond': return [('rond', x, y, cal)]
    if t == 'grand': return [('rond', x, y, cal * groupe['facteur'])]
    if t == 'ovale': return [('ovale', x, y, cal * groupe['facteur'], cal, groupe.get('angle', 0))]
    if t == 'dechire':     # un rond, plus une déchirure fine en pointe sur un côté
        b, l = 0.25 * cal, cal * (0.5 + groupe['facteur'])
        return [('rond', x, y, cal), ('triangle', [(x + 0.3 * cal * ux - b * uy, y + 0.3 * cal * uy + b * ux), (x + 0.3 * cal * ux + b * uy, y + 0.3 * cal * uy - b * ux), (x + l * ux, y + l * uy)])]
    if t in ('double', 'amas'): return [('rond', cx, cy, cal) for cx, cy in groupe['centres_xy']]
    raise ValueError(t)


def percer(im, s, groupes, cal):
    c = im.shape[0] / 2
    pt = lambda x, y: (int(round((c + x * s) * 16)), int(round((c + y * s) * 16)))
    for g in groupes:
        teinte = TEINTES['trou_noir'] if g['zone'] == 'noir' else TEINTES['trou_clair']
        for m in forme(g, cal):
            if m[0] == 'rond': cv2.circle(im, pt(m[1], m[2]), int(round(m[3] / 2 * s * 16)), teinte, -1, cv2.LINE_AA, 4)
            elif m[0] == 'ovale': cv2.ellipse(im, pt(m[1], m[2]), (int(round(m[3] / 2 * s * 16)), int(round(m[4] / 2 * s * 16))), m[5], 0, 360, teinte, -1, cv2.LINE_AA, 4)
            else: cv2.fillPoly(im, [np.array([pt(*q) for q in m[1]], np.int32)], teinte, cv2.LINE_AA, 4)


def prise_de_vue(plat, s, largeur, hauteur, px_par_mm, lacet=0.0, tangage=0.0, roulis=0.0, graine=1):
    """Photographie la scène à plat : plan incliné de `lacet` et `tangage` degrés, projeté sur un capteur largeur x hauteur."""
    D = 1100.0                                              # distance de l'appareil, en mm
    f = px_par_mm * D
    a, b, g = map(math.radians, (lacet, tangage, roulis))
    Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Rz = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]])
    Rot = Rz @ Ry @ Rx
    K = np.array([[f, 0, largeur / 2], [0, f, hauteur / 2], [0, 0, 1]])
    H = K @ np.column_stack([Rot[:, 0], Rot[:, 1], [0, 0, D]])          # (X, Y, 1) en mm -> pixels de la photo
    M = np.array([[1 / s, 0, -DEMI], [0, 1 / s, -DEMI], [0, 0, 1]])      # pixels de la scène à plat -> mm
    flou = cv2.GaussianBlur(plat, (0, 0), max(0.6, 0.45 * s / px_par_mm))
    photo = cv2.warpPerspective(flou, H @ M, (largeur, hauteur), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=TEINTES['table']).astype(np.float32)
    # Éclairage inégal (8 % d'un coin à l'autre) et bruit du capteur.
    yy, xx = np.mgrid[0:hauteur, 0:largeur].astype(np.float32)
    photo *= (0.96 + 0.08 * (0.6 * xx / largeur + 0.4 * yy / hauteur))[..., None]
    photo += np.random.default_rng(graine).normal(0, 2.2, photo.shape).astype(np.float32)
    return np.clip(photo, 0, 255).astype(np.uint8)


def placer(rng, nb, zone, cal, ecart_min):
    """nb centres de trous, au hasard, dans le noir (rayon 14 à 84 mm) ou sur le clair (rayon 116 à 226 mm, dans le carton)."""
    pts, essais = [], 0
    while len(pts) < nb:
        essais += 1
        if essais > 20000: raise RuntimeError('placement impossible')
        r, a = (rng.uniform(14, 84) if zone == 'noir' else rng.uniform(116, 226)), rng.uniform(0, 2 * math.pi)
        x, y = r * math.cos(a), r * math.sin(a)
        if abs(x) > CARTON[0] / 2 - 14 or abs(y) > CARTON[1] / 2 - 14: continue
        if any(math.hypot(x - p[0], y - p[1]) < ecart_min for p in pts): continue
        pts.append((round(x, 2), round(y, 2)))
    return pts


def groupe(type_, centre, zone, cal, **k):
    g = dict(type=type_, centre=centre, zone=zone, **k)
    x, y = centre
    if type_ == 'double':
        a, d = math.radians(k['angle']), k['decalage'] * cal / 2
        g['centres_xy'] = [(round(x - d * math.cos(a), 3), round(y - d * math.sin(a), 3)), (round(x + d * math.cos(a), 3), round(y + d * math.sin(a), 3))]
    elif type_ == 'amas':       # trois trous qui se recouvrent : en triangle ou en ligne, centres à `pas` calibres
        p, a = k['pas'] * cal, math.radians(k['angle'])
        if k['disposition'] == 'ligne': rel = [(-p, 0), (0, 0), (p, 0)]
        else: rel = [(0, -p / math.sqrt(3)), (-p / 2, p / (2 * math.sqrt(3))), (p / 2, p / (2 * math.sqrt(3)))]
        g['centres_xy'] = [(round(x + u * math.cos(a) - v * math.sin(a), 3), round(y + u * math.sin(a) + v * math.cos(a), 3)) for u, v in rel]
    else: g['centres_xy'] = [centre]
    # Le trou touche-t-il un trait d'anneau ? (les traits sont de la même teinte que les trous de leur zone)
    portee = cal * (0.5 + 0.5 * k.get('decalage', 0) + (k.get('facteur', 1) - 1 if type_ in ('grand', 'ovale') else 0)) + 0.5
    g['sur_trait'] = any(abs(math.hypot(x, y) - r) < portee for r in RAYONS + [12.5] if abs(r - RV) > 0.01)
    return g


ANGLES = [0, 30, 45, 60, 90, 120, 135, 150]
DECALAGES = [0.1, 0.2, 0.3, 0.5, 0.8]
SEULS = [('rond', {}), ('ovale', dict(facteur=1.10)), ('ovale', dict(facteur=1.20)), ('ovale', dict(facteur=1.30)), ('grand', dict(facteur=1.15)), ('grand', dict(facteur=1.30)),
         ('dechire', dict(facteur=0.35)), ('dechire', dict(facteur=0.6))]


def plan_des_photos():
    plans = []
    for cal in (5.6, 9.0):
        for zone in ('noir', 'clair'):
            ecart = 2.6 * cal + 10
            # 1. Doublés aux cinq décalages + cinq trous ronds seuls, quatre tirages de directions.
            for j in range(4):
                rng = np.random.default_rng(1000 + int(cal * 10) * 7 + (0 if zone == 'noir' else 500) + j)
                pts = placer(rng, 10, zone, cal, ecart)
                gr = [groupe('double', pts[i], zone, cal, decalage=d, angle=ANGLES[(2 * i + 3 * j + (1 if zone == 'clair' else 0)) % 8]) for i, d in enumerate(DECALAGES)]
                gr += [groupe('rond', p, zone, cal) for p in pts[5:]]
                plans.append(dict(nom=f"doubles_{cal:g}_{zone}_{j + 1}", serie='doubles', cal=cal, zone=zone, groupes=gr))
            # 2. Trous seuls : ronds, un peu ovales, agrandis, déchirés. Aucun doublé.
            rng = np.random.default_rng(2000 + int(cal * 10) * 7 + (0 if zone == 'noir' else 500))
            types = [SEULS[0]] * 4 + SEULS[1:] + SEULS[1:4]
            pts = placer(rng, len(types), zone, cal, ecart)
            gr = [groupe(t, pts[i], zone, cal, angle=ANGLES[(3 * i + 1) % 8], **k) for i, (t, k) in enumerate(types)]
            plans.append(dict(nom=f"seuls_{cal:g}_{zone}", serie='seuls', cal=cal, zone=zone, groupes=gr))
            # 3. Un seul doublé (10, 20, 30 %) parmi neuf trous seuls : « propre » (ronds) et « avec leurres » (ovale 10 %, agrandi 15 %, déchiré).
            for d in (0.1, 0.2, 0.3):
                for variante in ('propre', 'leurres'):
                    rng = np.random.default_rng(3000 + int(cal * 10) * 7 + (0 if zone == 'noir' else 500) + int(d * 100) + (0 if variante == 'propre' else 50))
                    pts = placer(rng, 10, zone, cal, ecart)
                    gr = [groupe('double', pts[0], zone, cal, decalage=d, angle=ANGLES[int(rng.integers(0, 8))])]
                    autres = [SEULS[0]] * 9 if variante == 'propre' else [SEULS[0]] * 6 + [SEULS[1], SEULS[4], SEULS[6]]
                    gr += [groupe(t, pts[i + 1], zone, cal, angle=ANGLES[(5 * i + 2) % 8], **k) for i, (t, k) in enumerate(autres)]
                    plans.append(dict(nom=f"un_double_{int(d * 100)}_{cal:g}_{zone}_{variante}", serie='un_double', cal=cal, zone=zone, groupes=gr))
        # 4. Amas de trois trous (triangle, ligne) + quatre trous seuls, dans le noir.
        rng = np.random.default_rng(4000 + int(cal * 10))
        pts = placer(rng, 6, 'noir', cal, 4.5 * cal + 12)
        gr = [groupe('amas', pts[0], 'noir', cal, pas=0.8, disposition='triangle', angle=20), groupe('amas', pts[1], 'noir', cal, pas=0.7, disposition='ligne', angle=115)]
        gr += [groupe('rond', p, 'noir', cal) for p in pts[2:]]
        plans.append(dict(nom=f"amas_{cal:g}_noir", serie='amas', cal=cal, zone='noir', groupes=gr))
        # 5. Trois doublés à 50 % et sept trous seuls : plusieurs doublés sur la même cible.
        rng = np.random.default_rng(5000 + int(cal * 10))
        pts = placer(rng, 10, "noir", cal, 2.6 * cal + 10)
        gr = [groupe('double', pts[i], 'noir', cal, decalage=0.5, angle=ANGLES[(3 * i + 2) % 8]) for i in range(3)] + [groupe('rond', p, 'noir', cal) for p in pts[3:]]
        plans.append(dict(nom=f"trois_doubles_{cal:g}_noir", serie='trois_doubles', cal=cal, zone='noir', groupes=gr))
        # 6. Trois doublés « discrets » (20 %) et sept trous seuls : pour annoncer trois coups de plus.
        rng = np.random.default_rng(6000 + int(cal * 10))
        pts = placer(rng, 10, "noir", cal, 2.6 * cal + 10)
        gr = [groupe('double', pts[i], 'noir', cal, decalage=0.2, angle=ANGLES[(3 * i + 1) % 8]) for i in range(3)] + [groupe('rond', p, 'noir', cal) for p in pts[3:]]
        plans.append(dict(nom=f"trois_discrets_{cal:g}_noir", serie='trois_discrets', cal=cal, zone='noir', groupes=gr))
    # 7. Dix trous ronds seuls, sans rien d'autre : photo témoin (ajoutée en fin de liste pour ne pas changer les autres tirages).
    for cal in (5.6, 9.0):
        for zone in ('noir', 'clair'):
            rng = np.random.default_rng(7000 + int(cal * 10) * 7 + (0 if zone == 'noir' else 500))
            pts = placer(rng, 10, zone, cal, 2.6 * cal + 10)
            plans.append(dict(nom=f"ronds_{cal:g}_{zone}", serie='ronds', cal=cal, zone=zone, groupes=[groupe('rond', q, zone, cal) for q in pts]))
    return plans


def main():
    os.makedirs(SORTIE, exist_ok=True)
    verite = {}
    plans = plan_des_photos()
    vues = []
    seulement = sys.argv[2] if len(sys.argv) > 2 else None     # ne refaire que les photos dont le nom commence ainsi
    for p in plans:
        vues.append((p, p['nom'], dict(largeur=1500, hauteur=1800, px_par_mm=2.45), 'face'))
        # Photo de biais (plan tourné de 12° et penché de 7°) pour les doublés et les trous seuls, 1er tirage.
        if p['serie'] == 'seuls' or (p['serie'] == 'doubles' and p['nom'].endswith('_1')):
            vues.append((p, p['nom'] + '_biais', dict(largeur=1500, hauteur=1800, px_par_mm=2.3, lacet=12, tangage=-7, roulis=1.5), 'biais'))
        # Cadrage « téléphone » : 3024 x 4032 points, la cible sur 80 % de la largeur. L'appli la ramène à 1600 points de haut.
        if p['serie'] == 'doubles' and p['zone'] == 'noir' and p['nom'].endswith(('_1', '_2')):
            vues.append((p, p['nom'] + '_tel', dict(largeur=3024, hauteur=4032, px_par_mm=4.4), 'telephone'))
    if seulement: verite = json.load(open(ICI + 'verite_photos.json'))
    for k, (p, nom, vue, genre) in enumerate(vues):
        if seulement and not nom.startswith(seulement): continue
        s = 4 if vue['px_par_mm'] < 3 else 7
        plat = dessiner_cible(s)
        percer(plat, s, p['groupes'], p['cal'])
        photo = prise_de_vue(plat, s, graine=100 + k, **vue)
        cv2.imwrite(SORTIE + nom + '.png', photo)
        verite[nom] = dict(serie=p['serie'], vue=genre, calibre=p['cal'], zone=p['zone'], px_par_mm=vue['px_par_mm'], taille=[vue['largeur'], vue['hauteur']],
                           balles=sum(len(g['centres_xy']) for g in p['groupes']),
                           groupes=[dict(type=g['type'], centre=g['centre'], decalage=g.get('decalage'), facteur=g.get('facteur'), angle=g.get('angle'), pas=g.get('pas'), disposition=g.get('disposition'),
                                         sur_trait=g['sur_trait'], balles=[dict(x=c[0], y=c[1]) for c in g['centres_xy']]) for g in p['groupes']])
        print(nom, verite[nom]['balles'], 'balles', flush=True)
    json.dump(verite, open(ICI + 'verite_photos.json', 'w'), ensure_ascii=False, indent=1)
    print(len(verite), 'photos de synthèse')


if __name__ == '__main__':
    main()
