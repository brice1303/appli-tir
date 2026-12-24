# Contre-essai 0.2.0 : comptage (défauts 1 et 2, soupçon 3).
import sys, json
sys.path.insert(0, '/tmp/testeur')
from lib import *
R = {'d1': [], 'd2': {}}
verites = []
for q in ['tirs=12&intervalle=500&graine=3'] * 5 + ['tirs=10&intervalle=150&graine=5']:
    s = Session(); p = s.page
    try:
        ouvrir(p, q); demarrer_demo(p); prendre_reference(p); attendre_fin_tirs(p, 4500)
        e = etat(p); pa, ma, su = apparier(e['impacts'], e['verite'])
        x = {'requete': q, 'comptes': len(e['impacts']), 'verite': len(e['verite']), 'manques': len(ma), 'en_trop': len(su), 'journal': s.journal}
        if 'graine=3' in q: verites.append([(round(v['x'], 2), round(v['y'], 2)) for v in e['verite']])
    except Exception as ex:
        x = {'requete': q, 'ERREUR_ESSAI': str(ex)[:200]}
    R['d1'].append(x); print('D1', json.dumps(x, ensure_ascii=False), flush=True); s.fermer()
R['s3_memes_positions_a_graine_egale'] = all(v == verites[0] for v in verites) if verites else None
R['s3_premieres_positions'] = [v[:3] for v in verites]
print('S3', R['s3_memes_positions_a_graine_egale'], R['s3_premieres_positions'], flush=True)
for g in (3, 1, 7):
    s = Session(); p = s.page
    try:
        ouvrir(p, f'tirs=30&intervalle=700&graine={g}'); demarrer_demo(p); prendre_reference(p); attendre_fin_tirs(p, 5000)
        e = etat(p); pa, ma, su = apparier(e['impacts'], e['verite'])
        x = {'comptes': len(e['impacts']), 'verite': len(e['verite']), 'manques': len(ma), 'en_trop': len(su), 'journal': s.journal}
        if g == 3:
            # retirer le tir n° 15 par la bande
            cible = e['impacts'][14]
            puces = p.locator('#bande button'); x['puces'] = puces.count()
            puces.nth(14).scroll_into_view_if_needed(); puces.nth(14).tap(); p.wait_for_timeout(200)
            x['bouton_retrait'] = p.inner_text('#btn-annuler'); x['puce_pressee'] = puces.nth(14).get_attribute('aria-pressed')
            p.screenshot(path=DOS + 'R2_tir15_choisi.png')
            p.locator('#btn-annuler').scroll_into_view_if_needed(); p.tap('#btn-annuler'); p.wait_for_timeout(300)
            e2 = etat(p)
            x['apres_retrait'] = {'n': len(e2['impacts']), 'tir15_encore_la': any(abs(m['x'] - cible['x']) < 1 and abs(m['y'] - cible['y']) < 1 for m in e2['impacts']), 'message': p.inner_text('#message') if p.is_visible('#message') else '', 'derniere_puce': p.locator('#bande button').last.inner_text(), 'bouton': p.inner_text('#btn-annuler')}
            p.wait_for_timeout(4500)
            e3 = etat(p); x['4s5_apres_retrait'] = {'n': len(e3['impacts']), 'trou_recompte': any(abs(m['x'] - cible['x']) < 6 and abs(m['y'] - cible['y']) < 6 for m in e3['impacts'])}
            p.tap('#btn-principal'); attendre_phase(p, 'resultat'); p.wait_for_timeout(200)
            x['fiche_tirs'] = p.locator('#resultat-corps dl.chiffres dd').first.inner_text()
            p.screenshot(path=DOS + 'R2_fiche_30_tirs.png', full_page=True)
    except Exception as ex:
        x = {'ERREUR_ESSAI': str(ex)[:300], 'journal': s.journal}
    R['d2'][g] = x; print('D2 graine', g, json.dumps(x, ensure_ascii=False), flush=True); s.fermer()
ecrire('r2_comptage.json', R)
