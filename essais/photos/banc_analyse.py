"""Analyse complète sur des photos de vraies cibles : repérage, redressement, impacts proposés.

    python3 essais/photos/banc_analyse.py <dossier des photos> [--modele c50]

Contrôle du redressement, fait avec OpenCV et sans le code de l'appli : pour chaque anneau imprimé, l'écart entre l'endroit
où l'appli le prévoit et l'endroit où son trait se trouve vraiment sur la photo, avant et après redressement.
Écrit dans le dossier des photos (privé) : analyse.json, analyse_<nom>.jpg.

Si le dossier contient verite.json ({ "<nom de la photo>": { "coupsAnnonces": n, "trous": [[x, y, sûr], ...] } }, positions en
pixels de la photo, relevées à l'œil), les impacts proposés sont comparés au relevé : trouvés, manqués, en trop.
S'il contient verite-mm.json ({ "<nom>": { "trous": [[x, y], ...], "amas": [{ nom, x0, y0, x1, y1, min, max }] } }, positions en mm
sur la cible redressée), les trous nets sont appariés un à un et les amas comptés : marques dans la zone, contre la fourchette relevée.
--avant <analyse.json d'une version précédente> : le rapport met ses chiffres à côté de ceux d'aujourd'hui.
"""
import json, math, shutil, subprocess, sys, tempfile
from pathlib import Path
import cv2
import numpy as np

ICI = Path(__file__).resolve().parent
DOSSIER = Path(sys.argv[1]).resolve()
MODELE = sys.argv[sys.argv.index('--modele') + 1] if '--modele' in sys.argv else 'c50'
PREFIXES = ('trace_', 'planche', 'zoom_', 'analyse_')
# Calibre de chaque carton, s'il est connu : fichier calibres.json du dossier, { "<nom de la photo>": <mm> }.
CALIBRES = json.loads((DOSSIER / 'calibres.json').read_text()) if (DOSSIER / 'calibres.json').exists() and '--sans-calibre' not in sys.argv else {}
VERITE = json.loads((DOSSIER / 'verite.json').read_text()) if (DOSSIER / 'verite.json').exists() else {}
VERITE_MM = {k: v for k, v in json.loads((DOSSIER / 'verite-mm.json').read_text()).items() if not k.startswith('_')} if (DOSSIER / 'verite-mm.json').exists() else {}
AVANT = {x['nom']: x for x in json.loads(Path(sys.argv[sys.argv.index('--avant') + 1]).read_text())['resultats']} if '--avant' in sys.argv else {}
AVANT_NOM = sys.argv[sys.argv.index('--avant-nom') + 1] if '--avant-nom' in sys.argv else 'version précédente'
TOLERANCE_MM = 6     # un impact proposé à moins de 6 mm d'un trou relevé est ce trou (les trous font 9 mm)


def comparer(impacts, trous, mm_px):
    """Apparie au plus près les impacts proposés et les trous relevés. Rend (trouvés, manqués, en trop)."""
    paires = sorted((math.hypot(t[0] - q['px'][0], t[1] - q['px'][1]) * mm_px, i, j) for i, t in enumerate(trous) for j, q in enumerate(impacts))
    pt, pq = set(), set()
    for d, i, j in paires:
        if d > TOLERANCE_MM:
            break
        if i in pt or j in pq:
            continue
        pt.add(i); pq.add(j)
    return len(pt), len(trous) - len(pt), len(impacts) - len(pq)


def comparer_mm(impacts, releve):
    """Relevé en mm sur la cible redressée : trous nets appariés un à un, amas comptés par zone, marques hors de tout trou."""
    zone = lambda q: next((k for k, a in enumerate(releve['amas']) if a['x0'] <= q['x_mm'] <= a['x1'] and a['y0'] <= q['y_mm'] <= a['y1']), -1)
    libres = [j for j, q in enumerate(impacts) if zone(q) < 0]
    paires = sorted((math.hypot(t[0] - impacts[j]['x_mm'], t[1] - impacts[j]['y_mm']), i, j) for i, t in enumerate(releve['trous']) for j in libres)
    pt, pq = set(), set()
    for d, i, j in paires:
        if d > TOLERANCE_MM:
            break
        if i in pt or j in pq:
            continue
        pt.add(i); pq.add(j)
    amas = [{'nom': a['nom'], 'min': a['min'], 'max': a['max'], 'marques': sum(1 for q in impacts if zone(q) == k)} for k, a in enumerate(releve['amas'])]
    return {'nets': len(releve['trous']), 'nets_trouves': len(pt), 'hors_trou': len(libres) - len(pq), 'amas': amas, 'amas_bons': sum(1 for a in amas if a['min'] <= a['marques'] <= a['max']),
            'total_min': len(releve['trous']) + sum(a['min'] for a in releve['amas']), 'total_max': len(releve['trous']) + sum(a['max'] for a in releve['amas'])}


def ecarts_anneau(gris, points, centre, mm_px):
    """Écart (mm) entre chaque point prévu d'un anneau et le trait sombre le plus proche, cherché le long du rayon."""
    h, w = gris.shape
    sortie = []
    for x, y in points:
        dx, dy = x - centre[0], y - centre[1]
        d = math.hypot(dx, dy)
        if d < 1:
            continue
        ux, uy = dx / d, dy / d
        ts = np.arange(-0.035 * d, 0.035 * d, 0.5, dtype=np.float32)
        xs, ys = x + ts * ux, y + ts * uy
        if xs.min() < 2 or ys.min() < 2 or xs.max() > w - 3 or ys.max() > h - 3:
            continue
        profil = cv2.remap(gris, xs.reshape(1, -1), ys.reshape(1, -1), cv2.INTER_LINEAR).ravel()
        j = int(np.argmin(profil))
        if 3 < j < len(ts) - 4 and float(np.median(profil)) - float(profil[j]) > 10:
            sortie.append(abs(float(ts[j])) * mm_px)
    return sortie


photos = sorted(p for p in DOSSIER.glob('*.jpg') if not p.name.startswith(PREFIXES))
tmp = Path(tempfile.mkdtemp(prefix='photos-'))
images, entree = {}, {'modele': MODELE, 'photos': []}
for p in photos:
    bgr = cv2.imread(str(p), cv2.IMREAD_COLOR)
    images[p.stem] = bgr
    brut = tmp / f'{p.stem}.rgba'
    cv2.cvtColor(bgr, cv2.COLOR_BGR2RGBA).tofile(brut)
    entree['photos'].append({'nom': p.stem, 'brut': str(brut), 'w': bgr.shape[1], 'h': bgr.shape[0], 'calibreMm': CALIBRES.get(p.stem)})
(tmp / 'entree.json').write_text(json.dumps(entree))
try:
    sortie = json.loads(subprocess.run(['node', str(ICI / 'analyser.mjs'), str(tmp / 'entree.json')], check=True, capture_output=True, text=True).stdout)
finally:
    shutil.rmtree(tmp, ignore_errors=True)   # copies brutes des photos privées : elles ne restent pas hors du dossier privé (contre-essai de la 1.0 bêta 7, B7-7)

for r in sortie['resultats']:
    if not r['trouve']:
        print(f"{r['nom']} | refusée ({r['raison']})"); continue
    bgr = images[r['nom']].copy()
    gris = cv2.GaussianBlur(cv2.cvtColor(images[r['nom']], cv2.COLOR_BGR2GRAY), (0, 0), 1.2).astype(np.float32)
    mm_px = r['redressement']['mm_par_px_photo']
    bilan = {}
    for cle, couleur in (('anneaux_simple', None), ('anneaux_redresses', (255, 255, 0))):
        tous = {}
        for a in r[cle]:
            if a['diametre_mm'] <= sortie['modele']['visuel_mm']:
                continue
            e = ecarts_anneau(gris, a['points'], r['centre'] if cle == 'anneaux_redresses' else (r['cercle']['x'], r['cercle']['y']), mm_px)
            if len(e) >= 25:
                tous[a['valeur']] = (round(float(np.median(e)), 2), round(float(np.percentile(e, 90)), 2), len(e))
            if couleur:
                cv2.polylines(bgr, [np.array(a['points'], np.float32).round().astype(np.int32)], True, couleur, max(1, bgr.shape[1] // 900), cv2.LINE_AA)
        bilan[cle] = tous
    r['controle_anneaux'] = bilan
    for q in r.get('impacts', []):
        cv2.circle(bgr, (round(q['px'][0]), round(q['px'][1])), max(6, round((r.get('analyse', {}).get('trouHabituelMm') or 6) / 2 / mm_px)), (0, 165, 255) if q['doute'] else (0, 255, 0), max(2, bgr.shape[1] // 600), cv2.LINE_AA)
    c, m = r['cercle'], round(1.45 * r['cercle']['rayon'])
    x0, y0 = max(0, round(c['x']) - m), max(0, round(c['y']) - m)
    zoom = bgr[y0:round(c['y']) + m, x0:round(c['x']) + m]
    cv2.imwrite(str(DOSSIER / f"analyse_{r['nom']}.jpg"), cv2.resize(zoom, (900, round(900 * zoom.shape[0] / zoom.shape[1])), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 86])
    ecrit = lambda t: ' '.join(f"{v}:{m}/{p}" for v, (m, p, n) in sorted(t.items(), reverse=True))
    red = r['redressement']
    print(f"{r['nom']} | redressée : {red['redresse']} ({red['raison']}), résidu {red['residu_mm']} mm, {r['duree_ms']} ms"
          f"\n   anneaux, écart médian/90e centile en mm, avant : {ecrit(bilan['anneaux_simple'])}\n   après : {ecrit(bilan['anneaux_redresses'])}"
          + (f"\n   impacts proposés : {len(r['impacts'])} dont {sum(q['doute'] for q in r['impacts'])} douteux ; {r.get('analyse')}" if 'impacts' in r else ''))
    if r['nom'] in VERITE and 'impacts' in r:
        trous = VERITE[r['nom']]['trous']; trouves, manques, trop = comparer(r['impacts'], trous, mm_px)
        r['releve'] = {'trous': len(trous), 'coups_annonces': VERITE[r['nom']].get('coupsAnnonces'), 'trouves': trouves, 'manques': manques, 'en_trop': trop, 'tolerance_mm': TOLERANCE_MM}
        print(f"   relevé à l'œil : {len(trous)} trous ; trouvés {trouves}, manqués {manques}, en trop {trop} (à {TOLERANCE_MM} mm près)")
    if r['nom'] in VERITE_MM and 'impacts' in r:
        r['releve_mm'] = comparer_mm(r['impacts'], VERITE_MM[r['nom']]); v = r['releve_mm']
        print(f"   relevé en mm : trous nets trouvés {v['nets_trouves']}/{v['nets']}, marques hors de tout trou {v['hors_trou']}, amas dans la fourchette {v['amas_bons']}/{len(v['amas'])} ({', '.join(str(a['marques']) + ' pour ' + str(a['min']) + '-' + str(a['max']) for a in v['amas'])})")
if '--rapport' in sys.argv:
    # Rapport public : des chiffres, aucune photo.
    import time
    res = sortie['resultats']; ok = [r for r in res if r['trouve']]
    L = ["# Analyse d'une photo : essai sur des photos de vraies cibles", '',
         f"Écrit par `python3 essais/photos/banc_analyse.py`, le {time.strftime('%d/%m/%Y')}. Les photos sont privées et ne sont pas dans ce dépôt.", '',
         f"- Photos : {len(res)}, cible {MODELE.upper()} tirée, prises au téléphone, à la main. Cible trouvée : {len(ok)} sur {len(res)}.",
         "- Le nombre réel de trous n'est connu que pour les photos de la section « Photos dont les trous ont été relevés ». Pour les autres, les impacts proposés sont comptés, leur justesse n'est pas mesurée.",
         "- Le calibre de chaque carton est supposé d'après la taille des trous, à l'œil." if CALIBRES else "- Calibre inconnu : la taille des trous est estimée par l'appli.", '',
         '## Redressement : écart entre les anneaux prévus et les anneaux imprimés', '',
         "Mesuré avec OpenCV, sans le code de l'appli. Écart médian en mm, anneau par anneau, avant (cible supposée plane et de face) puis après redressement.", '',
         '| Photo | Redressée | Avant : anneaux 6 / 5 / 4 | Après : anneaux 6 / 5 / 4 | Après : anneau le plus éloigné lu |', '| --- | --- | --- | --- | --- |']
    for r in res:
        if not r['trouve']:
            L.append(f"| {r['nom']} | cible refusée ({r['raison']}) | | | |"); continue
        av, ap = r['controle_anneaux']['anneaux_simple'], r['controle_anneaux']['anneaux_redresses']
        tri = lambda t: ' / '.join(str(t[v][0]) if v in t else '–' for v in (6, 5, 4))
        loin = min(ap) if ap else None
        L.append(f"| {r['nom']} | {'oui' if r['redressement']['redresse'] else 'non'} | {tri(av)} | {tri(ap)} | {('anneau ' + str(loin) + ' : ' + str(ap[loin][0])) if loin else ''} |")
    av = lambda r, f: (f(AVANT[r['nom']]) if r['nom'] in AVANT and 'impacts' in AVANT[r['nom']] else '–')
    L += ['', '## Impacts proposés', '', f'| Photo | Calibre supposé (mm) | Taille des trous mesurée (mm) | Pastille de couleur vue | Fond sombre derrière les trous | Impacts proposés{" (" + AVANT_NOM + ")" if AVANT else ""} | Impacts proposés | dont à vérifier | dont posés d\'après un noyau | Lambeaux de carton écartés | Candidats au doublé | Durée (ms) |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for r in ok:
        vu = r['analyse'].get('trouVuMm'); a = r['analyse']
        L.append(f"| {r['nom']} | {CALIBRES.get(r['nom'], 'inconnu')} | {vu if vu else 'trop peu de trous ronds'} | {'oui' if a['pastille'] else 'non'} | {'oui' if a.get('fondSombre') else 'non'} | {av(r, lambda x: len(x['impacts']))} | {len(r['impacts'])} | {sum(q['doute'] for q in r['impacts'])} | {a.get('noyaux', 0)} | {a.get('lambeaux', 0)} | {len(r.get('candidats', []))} | {r['duree_ms']} |")
    L += ['', "Mesure des trous (depuis la 1.0 bêta 4) : un trou est compté pour deux quand sa longueur, sa largeur et sa surface concordent avec deux ronds décalés. Les candidats sont des trous plus grands que les autres : ils ne servent que si le tireur annonce plus de coups que d'impacts. Ni l'un ni l'autre n'est vérifié ici : le nombre réel de coups de chaque carton n'est pas connu."]
    L += ['', "Depuis la 1.0 bêta 8, sur un carton « à fond sombre » (on voit du sombre derrière les trous), chaque trou est compté et placé d'après son noyau, la partie plus noire que l'encre : le carton déchiré autour, plus clair, ne compte plus, et un fond perforé vu à travers les trous ne les cache plus. Sur les autres cartons (fond clair, fond brun), l'analyse est celle de la 1.0 bêta 7 : mêmes chiffres."]
    L += ['', "Lecture, d'après le contrôle à l'œil des tracés : les trous qui laissent voir un fond clair ou brun sont proposés ; depuis la 1.0 bêta 7, un trou nettement plus sombre que l'encre du rond noir l'est aussi ; un trou de la même teinte que l'encre ne l'est pas, et s'il porte une ombre sur un bord, c'est sur cette ombre que la marque est posée, à 2 ou 3 mm du centre (photo IMG_4235 : ces marques sont « à vérifier ») ; dans un amas de trous qui se touchent, le nombre proposé est approximatif. Sur un carton de 30 à 40 coups, la proposition est une aide, pas un comptage.", '']
    releves = [r for r in ok if r.get('releve')]
    if releves:
        L += ['## Photos dont les trous ont été relevés', '',
              f"Les positions des trous ont été relevées à l'œil sur un agrandissement de la photo, par l'auteur de l'appli et non par le tireur ; le nombre de coups est celui que le tireur annonce. Un impact proposé à moins de {TOLERANCE_MM} mm d'un trou relevé compte pour ce trou. Dans un amas, le partage entre deux trous voisins reste une lecture.", '',
              '| Photo | Coups annoncés | Trous relevés | Calibre indiqué (mm) | Impacts proposés | Trous trouvés | Trous manqués | Impacts en trop |', '| --- | --- | --- | --- | --- | --- | --- | --- |']
        for r in releves:
            v = r['releve']; a = AVANT.get(r['nom'], {}).get('releve')
            if a:
                L.append(f"| {r['nom']}, {AVANT_NOM} | {a['coups_annonces']} | {a['trous']} | {CALIBRES.get(r['nom'], 'inconnu')} | {len(AVANT[r['nom']]['impacts'])} | {a['trouves']} | {a['manques']} | {a['en_trop']} |")
            L.append(f"| {r['nom']} | {v['coups_annonces']} | {v['trous']} | {CALIBRES.get(r['nom'], 'inconnu')} | {len(r['impacts'])} | {v['trouves']} | {v['manques']} | {v['en_trop']} |")
        L.append('')
    controles = [r for r in ok if r.get('releve_mm')]
    if controles:
        L += ['## Photo de contrôle : relevée après la mise au point', '',
              "La règle des noyaux a été mise au point sur la photo du tableau précédent. Pour savoir si elle vaut ailleurs, une autre photo a été relevée ensuite, sans y toucher : même carton C50, autre séance, un fond perforé derrière les trous. Le relevé est fait à l'œil par l'auteur de l'appli, sur des vues sans marques, à 1,5 mm près ; il avait déjà vu les marques de l'appli sur une vue d'ensemble de cette photo, le relevé n'est donc pas tout à fait à l'aveugle. Les trous nets sont appariés un à un (6 mm). Dans un amas, les trous ne se séparent pas à l'œil : le relevé donne une fourchette, et le tableau compte les marques posées dans la zone.", '',
              '| Photo | Version | Calibre indiqué (mm) | Trous relevés (fourchette) | Impacts proposés | Trous nets trouvés | Marques hors de tout trou | Amas dans la fourchette | Marques par amas (fourchette relevée) |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
        ligne = lambda nom, version, x, v: f"| {nom} | {version} | {CALIBRES.get(nom, 'inconnu')} | {v['total_min']} à {v['total_max']} | {len(x['impacts'])} | {v['nets_trouves']} sur {v['nets']} | {v['hors_trou']} | {v['amas_bons']} sur {len(v['amas'])} | {' ; '.join(str(a['marques']) + ' (' + (str(a['min']) if a['min'] == a['max'] else str(a['min']) + ' à ' + str(a['max'])) + ')' for a in v['amas'])} |"
        for r in controles:
            if AVANT.get(r['nom'], {}).get('releve_mm'):
                L.append(ligne(r['nom'], AVANT_NOM, AVANT[r['nom']], AVANT[r['nom']]['releve_mm']))
            L.append(ligne(r['nom'], 'cette version', r, r['releve_mm']))
        L.append('')
    # 1.0 bêta 11 : l'alerte « je vois mal les trous », avec la règle de l'appli elle-même (petits trous vus, rien de clair derrière).
    L += ['## Alerte « je vois mal les trous » (depuis la 1.0 bêta 11)', '',
          "L'appli affiche cette alerte quand les trous vus sont petits (6,9 mm au plus) et que rien de clair ne paraît derrière le carton. "
          "Une seule des photos est dans ce cas, et c'est celle où l'analyse manque le plus de trous : la limite repose sur cette seule cible et reste à confirmer au stand.", '',
          '| Photo | Taille des trous vue (mm) | Fond sombre derrière les trous | Alerte affichée |', '| --- | --- | --- | --- |']
    L += [f"| {r['nom']} | {r['analyse'].get('trouVuMm')} | {'oui' if r['analyse'].get('fondSombre') else 'non'} | {'oui' if r.get('mal_vue') else 'non'} |" for r in ok if 'analyse' in r]
    L += ['', "Ces chiffres viennent du banc, hors du navigateur. Dans l'appli elle-même (Chromium, format téléphone), les six photos ont été rejouées le 1er janvier 2027 : même réponse pour chacune, avec et sans taille de trous indiquée.", '']
    Path(sys.argv[sys.argv.index('--rapport') + 1]).write_text('\n'.join(L))
for r in sortie['resultats']:
    r.pop('anneaux_simple', None); r.pop('anneaux_redresses', None)
(DOSSIER / 'analyse.json').write_text(json.dumps(sortie, ensure_ascii=False, indent=1))
vues = [cv2.resize(cv2.imread(str(DOSSIER / f"analyse_{r['nom']}.jpg")), (640, 640)) for r in sortie['resultats'] if r['trouve']]
while len(vues) % 3:
    vues.append(np.zeros_like(vues[0]))
cv2.imwrite(str(DOSSIER / 'analyse_planche.jpg'), np.vstack([np.hstack(vues[i:i + 3]) for i in range(0, len(vues), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 80])
