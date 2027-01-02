# Lot C : les 6 photos de vraies cibles (privées). Aucune capture, aucune copie : seulement des chiffres.
# Suivi d'un complément au lot A : détail de ma photo A2 (rotation d'ensemble, pastille) et effet de la taille des trous sur le score.
import glob, traceback
from outils import *

with sync_playwright() as pw:
    for f in sorted(glob.glob('/home/claude/clone-tir/replica/cibles-reelles/IMG_*.jpg')):
        nom = f.split('/')[-1]
        try:
            s = S(pw); s.ouvrir(); s.choisir('c50')
            r = s.donner(f, attente=90000)
            if r[0] == 'refus':
                note('C', nom, 'info', f'NON trouvée, raison affichée : « {r[1]} » ({r[2]:.1f} s)'); s.fermer(); continue
            e = s.photo(); n = len(e['impacts']); dts = sum(1 for m in e['impacts'] if m['doute'])
            fin = False
            if n:
                s.page.tap('#btn-photo-valider')
                try: s.page.wait_for_selector('#val-impacts', timeout=8000); fin = s.page.inner_text('#val-impacts') == str(n)
                except Exception: fin = False
            note('C', nom, True if fin and not s.logs else ('info' if n == 0 else False), f"trouvée ; redressée : {e['redresse']} ; {n} impacts proposés dont {dts} à vérifier ; taille de trou estimée {e['trouMm']} mm ; durée {r[1]:.1f} s ; parcours jusqu'au résultat : {'oui' if fin else 'non'} ; console : {s.logs[:2]}")
            s.fermer()
        except Exception:
            note('C', nom, False, 'exception du script : ' + traceback.format_exc()[-300:])
    # Complément A : photo A2
    v = VERITE['a2_biais_droit_9']; s = S(pw); s.ouvrir(); s.choisir('c50'); s.donner(PHOTOS + 'a2_biais_droit_9.png'); e = s.photo()
    vis = [q for q in v['impacts'] if q['genre'] != 'invisible']
    paires, seuls = apparier(e['impacts'], vis, 12)
    pq = [(e['impacts'][i], vis[j]) for j, (i, _) in paires.items()]
    th = math.atan2(sum(p['xMm'] * q['y'] - p['yMm'] * q['x'] for p, q in pq), sum(p['xMm'] * q['x'] + p['yMm'] * q['y'] for p, q in pq))
    d1 = [math.hypot(p['xMm'] - q['x'], p['yMm'] - q['y']) for p, q in pq]
    d2 = [math.hypot(p['xMm'] * math.cos(th) - p['yMm'] * math.sin(th) - q['x'], p['xMm'] * math.sin(th) + p['yMm'] * math.cos(th) - q['y']) for p, q in pq]
    past = [m for m in e['impacts'] if math.hypot(m['xMm'], m['yMm']) < 8]
    note('A', 'A2, complément : écart une fois retirée la rotation d\'ensemble', len(pq) == len(vis) and max(d2) < 1.5, f"{len(pq)} trous appariés sur {len(vis)} ; écart brut maximal {max(d1):.2f} mm ; rotation d'ensemble {math.degrees(th):.2f}° (mon cisaillement de 6 % penche l'ovale : les anneaux ne peuvent pas la révéler) ; écart maximal une fois la rotation retirée {max(d2):.2f} mm, moyen {sum(d2) / len(d2):.2f} mm")
    note('A', 'A2, complément : le point central de la pastille (rond rouge de 24 mm, point sombre de 8 mm) n\'est pas un impact', len(past) == 0, f"{len(past)} impact(s) proposé(s) au centre de la pastille : {[(round(m['xMm'], 1), round(m['yMm'], 1), 'à vérifier' if m['doute'] else 'sans réserve') for m in past]} ; infos de l'appli : {e['infos']}")
    # Taille des trous choisie sur l'écran photo : sert-elle au score ?
    s.page.select_option('#photo-calibre', '9'); s.page.wait_for_timeout(300); imp = s.photo()['impacts']
    s.page.tap('#btn-photo-valider'); s.page.wait_for_selector('#val-impacts'); res = s.resultat()
    C = modele('c50'); s0, _ = score(imp, C, 0); s9, _ = score(imp, C, 9)
    note('A', 'A2, complément : taille des trous « 9 mm » choisie sur l\'écran photo, puis score', 'info', f"score affiché {res['score']} « {res['mouches']} » ; mon recalcul : {s0} au centre du trou, {s9} avec des trous de 9 mm. La taille indiquée sur l'écran photo ne sert pas au score ; il faut encore indiquer l'arme.")
    s.fermer()
sauver('lot_c_resultats.json')
