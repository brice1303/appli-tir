# SECOND PASSAGE. Complément du lot H : ce que dit l'écran photo quand le tireur a retiré TOUS les ronds et annonce un coup.
# Relevé au contrôle H09 sur une cible à un doublé ; rejoué ici seul, sur trois photos et deux réglages de taille, pour savoir si c'est reproductible.
import traceback
from p2_outils import *
L = 'H'
try:
    with sync_playwright() as pw:
        s = S(pw, jour='2026-12-27T10:00:00'); p = s.ouvrir(); s.choisir('c50'); cas = []
        for nom in ('un_double_20_5.6_noir_propre', 'un_double_10_5.6_noir_propre', 'ronds_9_noir'):
            for taille in ('', '5.6' if '5.6' in nom else '9'):
                s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + nom + '.png')
                if taille: p.select_option('#photo-calibre', taille); p.wait_for_timeout(250)
                depart = len(s.photo()['impacts'])
                for _ in range(depart):
                    q = s.photo()['impacts'][0]; s.toucher_mm(q['xMm'], q['yMm'])
                p.fill('#photo-coups', '1'); p.wait_for_timeout(150)
                c = {'photo': nom, 'taille': taille or 'je ne sais pas', 'impacts au départ': depart, 'impacts après retrait': len(s.photo()['impacts']), 'message': p.inner_text('#photo-ecart'), 'bouton du doublé': p.locator('#btn-photo-double').count() and p.locator('#btn-photo-double').is_visible()}
                if c['bouton du doublé']:
                    p.tap('#btn-photo-double'); p.wait_for_timeout(200); c['impacts après le bouton'] = len(s.photo()['impacts']); c['message après le bouton'] = p.inner_text('#photo-ecart')
                cas.append(c); print(c, flush=True); p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        fautifs = [c for c in cas if 'entouré en vert' in c['message'] or 'hors de cette vue' in c['message']]
        note(L, 'H15 constat P2 : tous les ronds retirés, un coup annoncé, sur une cible qui porte un doublé', 'info', f"l'écran désigne encore un trou « plus grand que les autres » alors qu'il ne compte aucun impact, dans {len(fautifs)} cas sur {len(cas)} : " + ' ; '.join(f"{c['photo']} ({c['taille']}) : « {c['message']} », bouton : {bool(c['bouton du doublé'])}" + (f", après le bouton : {c['impacts après le bouton']} impact(s), « {c['message après le bouton']} »" if c['bouton du doublé'] else '') for c in cas))
        json.dump(cas, open(DOSSIER + 'p2_lot_h_zero_impact.json', 'w'), ensure_ascii=False, indent=1); s.fermer()
except Exception:
    traceback.print_exc(); note(L, 'H15 script interrompu', None, traceback.format_exc()[-300:])
sauver('lot_h_resultats_zero_impact.json')
