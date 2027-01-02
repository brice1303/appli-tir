"""Premier essai du repérage de la cible sur des photos de vraies cibles.

    python3 essais/photos/banc_photos.py <dossier des photos> [--modele c50]

Pour chaque photo .jpg du dossier :
  1. le repérage de l'appli (essais/photos/reperer.mjs, même chemin que la caméra) ;
  2. une mesure de référence faite autrement, avec OpenCV : contour du rond noir à pleine définition, ellipse ajustée,
     points aberrants écartés ;
  3. un contrôle par les anneaux imprimés 6, 5 et 4 : sont-ils là où le catalogue et le repérage de l'appli les attendent ?
  4. l'écart entre ces mesures, et un tracé posé sur la photo pour le contrôle à l'œil.
Écrit dans le dossier des photos : resultats.json, trace_<nom>.jpg, planche.jpg. Les photos sont privées : rien ne part dans le dépôt.
"""
import json, math, subprocess, sys, tempfile
from pathlib import Path
import cv2
import numpy as np

ICI = Path(__file__).resolve().parent
DOSSIER = Path(sys.argv[1]).resolve()
MODELE = sys.argv[sys.argv.index('--modele') + 1] if '--modele' in sys.argv else 'c50'


def reference(bgr):
    """Rond noir mesuré indépendamment : plus grande tache sombre bien ronde, ellipse ajustée sur son enveloppe."""
    gris = cv2.GaussianBlur(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), (0, 0), 3)
    h, w = gris.shape
    _, sombre = cv2.threshold(gris, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    sombre = cv2.morphologyEx(sombre, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))   # rebouche les trous clairs
    contours, _ = cv2.findContours(sombre, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    meilleur = None
    for c in contours:
        aire = cv2.contourArea(c)
        if aire < 0.01 * w * h:
            continue
        enveloppe = cv2.convexHull(c)
        a_env, p_env = cv2.contourArea(enveloppe), cv2.arcLength(enveloppe, True)
        rondeur = 4 * math.pi * a_env / (p_env * p_env)
        x, y, bw, bh = cv2.boundingRect(c)
        touche = x <= 2 or y <= 2 or x + bw >= w - 2 or y + bh >= h - 2
        note = rondeur * math.sqrt(aire) * (aire / a_env)
        if rondeur > 0.85 and (meilleur is None or note > meilleur['note']):
            meilleur = dict(note=note, contour=c, rondeur=rondeur, touche=touche)
    if meilleur is None:
        return None
    pts = meilleur['contour'].reshape(-1, 2).astype(np.float32)
    pts = pts[(pts[:, 0] > 3) & (pts[:, 1] > 3) & (pts[:, 0] < w - 4) & (pts[:, 1] < h - 4)]   # pas les points collés au bord de la photo
    if len(pts) < 50:
        return None
    gardes = pts
    for _ in range(5):
        (cx, cy), (d1, d2), angle = cv2.fitEllipse(gardes)
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        u = (pts[:, 0] - cx) * ca + (pts[:, 1] - cy) * sa
        v = -(pts[:, 0] - cx) * sa + (pts[:, 1] - cy) * ca
        ecarts = np.abs(np.sqrt((u / (d1 / 2)) ** 2 + (v / (d2 / 2)) ** 2) - 1) * math.sqrt(d1 * d2) / 2
        gardes = pts[ecarts <= max(2.0, 2.5 * float(np.median(ecarts)))]
    a, b = max(d1, d2) / 2, min(d1, d2) / 2
    return dict(x=cx, y=cy, d1=d1, d2=d2, demi_grand=a, demi_petit=b, angle=angle, rayon=math.sqrt(a * b), ovalite=a / b, rondeur=meilleur['rondeur'],
                coupe=meilleur['touche'], points_gardes=round(len(gardes) / len(pts), 2))


def anneaux(bgr, f, modele, valeurs=(6, 5, 4)):
    """Contrôle par les anneaux imprimés : à partir du centre et de l'échelle donnés par l'appli, où devrait être chaque anneau,
    et où est-il vraiment sur la photo ? Recherche du trait sombre le long de 180 rayons."""
    gris = cv2.GaussianBlur(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), (0, 0), 1.2).astype(np.float32)
    h, w = gris.shape
    sortie = {}
    for z in modele['zones']:
        if z['valeur'] not in valeurs:
            continue
        attendu = f['rayon'] * z['diametre_mm'] / modele['visuel_mm']
        rs = np.arange(0.93 * attendu, 1.07 * attendu, 0.5, dtype=np.float32)
        angles, rayons = [], []
        for i in range(180):
            th = 2 * math.pi * i / 180
            xs, ys = f['x'] + rs * math.cos(th), f['y'] + rs * math.sin(th)
            if xs.min() < 2 or ys.min() < 2 or xs.max() > w - 3 or ys.max() > h - 3:
                continue
            profil = cv2.remap(gris, xs.reshape(1, -1), ys.reshape(1, -1), cv2.INTER_LINEAR).ravel()
            j = int(np.argmin(profil))
            if 3 < j < len(rs) - 4 and float(np.median(profil)) - float(profil[j]) > 10:
                angles.append(th); rayons.append(float(rs[j]))
        if len(rayons) < 40:
            sortie[str(z['valeur'])] = {'rayons_lus': len(rayons), 'lisible': False}
            continue
        th, r = np.array(angles), np.array(rayons)
        garde = np.ones(len(r), bool)
        for _ in range(4):   # ajustement robuste : r = r0 + a cos + b sin + c cos2 + d sin2
            A = np.stack([np.ones_like(th), np.cos(th), np.sin(th), np.cos(2 * th), np.sin(2 * th)], axis=1)
            coef, *_ = np.linalg.lstsq(A[garde], r[garde], rcond=None)
            res = np.abs(r - A @ coef)
            garde = res <= max(1.5, 2.5 * float(np.median(res[garde])))
        mm_px = z['diametre_mm'] / 2 / coef[0]
        sortie[str(z['valeur'])] = {'rayons_lus': int(garde.sum()), 'lisible': True, 'echelle_pct': round(100 * (coef[0] / attendu - 1), 2),
                                   'decalage_centre_mm': round(float(math.hypot(coef[1], coef[2])) * mm_px, 1),
                                   'ovale_pct': round(100 * float(math.hypot(coef[3], coef[4])) / float(coef[0]), 2)}
    return sortie


photos = sorted(p for p in DOSSIER.glob('*.jpg') if not p.name.startswith(('trace_', 'planche', 'zoom_')))
tmp = Path(tempfile.mkdtemp(prefix='photos-'))
images, entree = {}, {'modele': MODELE, 'photos': []}
for p in photos:
    bgr = cv2.imread(str(p), cv2.IMREAD_COLOR)
    images[p.stem] = bgr
    brut = tmp / f'{p.stem}.rgba'
    cv2.cvtColor(bgr, cv2.COLOR_BGR2RGBA).tofile(brut)
    entree['photos'].append({'nom': p.stem, 'brut': str(brut), 'w': bgr.shape[1], 'h': bgr.shape[0]})
(tmp / 'entree.json').write_text(json.dumps(entree))
sortie = json.loads(subprocess.run(['node', str(ICI / 'reperer.mjs'), str(tmp / 'entree.json')], check=True, capture_output=True, text=True).stdout)
modele = sortie['modele']

vignettes = []
for r in sortie['resultats']:
    bgr = images[r['nom']].copy()
    ref = reference(images[r['nom']])
    r['reference'] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in ref.items()} if ref else None
    f = r['final']
    if ref and f['trouve']:
        mm_px = modele['visuel_mm'] / 2 / ref['rayon']
        ecart = math.hypot(f['x'] - ref['x'], f['y'] - ref['y'])
        r['ecart'] = {'centre_px': round(ecart, 1), 'centre_mm': round(ecart * mm_px, 1), 'rayon_pct': round(100 * (f['rayon'] - ref['rayon']) / ref['rayon'], 1),
                      'mm_par_px_photo': round(mm_px, 3)}
    # Tracé : référence en magenta, repérage de l'appli en cyan avec les zones 6 à 1 calculées d'après le catalogue.
    ep = max(2, bgr.shape[1] // 500)
    if ref:
        cv2.ellipse(bgr, ((ref['x'], ref['y']), (ref['d1'], ref['d2']), ref['angle']), (255, 0, 255), ep)
    if f['trouve']:
        k = f['rayon'] / (modele['visuel_mm'] / 2)
        for z in modele['zones']:
            cv2.circle(bgr, (round(f['x']), round(f['y'])), round(z['diametre_mm'] / 2 * k), (255, 255, 0), ep if z['diametre_mm'] == modele['visuel_mm'] else max(1, ep // 2))
        cv2.drawMarker(bgr, (round(f['x']), round(f['y'])), (255, 255, 0), cv2.MARKER_CROSS, 12 * ep, ep)
    if f['trouve']:
        r['anneaux'] = anneaux(images[r['nom']], f, modele)
        m = round(2.7 * f['rayon'])
        x0, y0 = max(0, round(f['x']) - m), max(0, round(f['y']) - m)
        zoom = bgr[y0:round(f['y']) + m, x0:round(f['x']) + m]
        cv2.imwrite(str(DOSSIER / f"zoom_{r['nom']}.jpg"), cv2.resize(zoom, (round(760 * zoom.shape[1] / zoom.shape[0]), 760), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 85])
    etiquette = f"{r['nom']} : " + ('trouvee' if f['trouve'] else f"refusee ({f['raison']})")
    cv2.putText(bgr, etiquette, (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 0, 0), 9, cv2.LINE_AA)
    cv2.putText(bgr, etiquette, (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (255, 255, 255), 3, cv2.LINE_AA)
    cv2.imwrite(str(DOSSIER / f"trace_{r['nom']}.jpg"), bgr, [cv2.IMWRITE_JPEG_QUALITY, 88])
    vignettes.append(cv2.resize(bgr, (480, 640), interpolation=cv2.INTER_AREA))
while len(vignettes) % 3:
    vignettes.append(np.zeros_like(vignettes[0]))
planche = np.vstack([np.hstack(vignettes[i:i + 3]) for i in range(0, len(vignettes), 3)])
cv2.imwrite(str(DOSSIER / 'planche.jpg'), planche, [cv2.IMWRITE_JPEG_QUALITY, 85])
(DOSSIER / 'resultats.json').write_text(json.dumps(sortie, ensure_ascii=False, indent=1))

if '--rapport' in sys.argv:
    # Rapport public : des chiffres, aucune photo.
    res = sortie['resultats']
    trouvees = [r for r in res if r['final']['trouve']]
    lignes = ['# Premier essai du repérage sur des photos de vraies cibles', '',
              f"Écrit par `python3 essais/photos/banc_photos.py`, le {__import__('time').strftime('%d/%m/%Y')}. Les photos sont privées et ne sont pas dans ce dépôt.", '',
              f"- Photos : {len(res)}, cible {modele['id'].upper()} tirée, prises au téléphone, à la main, de près.",
              f"- Cible trouvée seule : {len(trouvees)} sur {len(res)}.",
              "- Ce que cet essai couvre : trouver le rond noir, son centre et sa taille, sur une photo fixe.",
              "- Ce qu'il ne couvre pas : le comptage des impacts (il compare des images avant et après chaque tir), la vidéo, la distance de tir réelle, une longue-vue, Safari.", '',
              '## Résultat par photo', '',
              "| Photo | Repérage de l'appli | Écart de centre avec la mesure de référence (mm) | Écart de taille du rond (%) | Anneau 6 : échelle (%) / décalage (mm) | Anneau 5 | Anneau 4 |",
              '| --- | --- | --- | --- | --- | --- | --- |']
    def an(r, k):
        a = r.get('anneaux', {}).get(k)
        return '' if not a else (f"{a['echelle_pct']:+} / {a['decalage_centre_mm']}" if a['lisible'] else 'illisible')
    for r in res:
        f = r['final']
        etat = 'trouvée' if f['trouve'] else f"refusée, raison « {f['raison']} »" + (' ; le rond noir sort du cadre' if r['reference'] and r['reference']['coupe'] else '')
        e = r.get('ecart')
        lignes.append(f"| {r['nom']} | {etat} | {e['centre_mm'] if e else ''} | {e['rayon_pct'] if e else ''} | {an(r, '6')} | {an(r, '5')} | {an(r, '4')} |")
    lignes += ['', '## Comment lire ce tableau', '',
               "- Mesure de référence : contour du rond noir relevé à pleine définition avec OpenCV, ellipse ajustée, points aberrants écartés. Elle ne passe pas par le code de l'appli.",
               "- Anneaux : à partir du centre et de l'échelle donnés par l'appli, et des diamètres du catalogue, où devrait être chaque anneau imprimé ; puis où il est vraiment sur la photo, le long de 180 rayons. Échelle : écart de rayon. Décalage : écart de centre.",
               "- Un écart qui grandit de l'anneau 6 à l'anneau 4 vient du carton penché ou bombé : l'appli suppose une cible plane et vue de face.", '']
    Path(sys.argv[sys.argv.index('--rapport') + 1]).write_text('\n'.join(lignes))

for r in sortie['resultats']:
    f, v, z, ref = r['final'], r['vue_ensemble'], r['rapprochee'], r['reference']
    print(f"{r['nom']} | vue d'ensemble : {'trouvée' if v['trouve'] else 'refusée (' + str(v['raison']) + ')'} rayon {v['rayon_analyse_px']} px, ovalité {v['ovalite']}, confiance {v['confiance']}"
          + (f" | rapprochée : {'trouvée' if z['trouve'] else 'refusée (' + str(z['raison']) + ')'} rayon {z['rayon_analyse_px']} px, ovalité {z['ovalite']}, confiance {z['confiance']}" if z else ' | pas de rapprochement')
          + (f" | référence : ovalité {ref['ovalite']:.3f}, coupé : {ref['coupe']}" if ref else ' | référence : introuvable')
          + (f" | écart centre {r['ecart']['centre_mm']} mm, rayon {r['ecart']['rayon_pct']} %" if 'ecart' in r else '')
          + (' | anneaux : ' + ' ; '.join(f"{k} -> échelle {a['echelle_pct']:+} %, centre {a['decalage_centre_mm']} mm, ovale {a['ovale_pct']} % ({a['rayons_lus']} rayons)" if a['lisible'] else f"{k} illisible" for k, a in r['anneaux'].items()) if 'anneaux' in r else ''))
