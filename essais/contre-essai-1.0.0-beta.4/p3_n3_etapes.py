# TROISIÈME CONTRÔLE. Les deux régressions N3 et N4, rejouées pas à pas comme elles sont écrites dans le rapport, avec une capture chacune.
import traceback
from p3_outils import *
L = 'D'
V = json.load(open(DOSSIER + 'verite_photos.json'))
LIRE = """() => { const t = (s) => { const el = document.querySelector(s); return el && !el.hidden ? el.innerText.replace(/\\s+/g, ' ').trim() : null; }; const r = document.querySelector('#photo-repere');
  return { ecart: t('#photo-ecart'), double: t('#btn-photo-double'), repere: r && !r.hidden ? [parseFloat(r.style.left), parseFloat(r.style.top)] : null }; }"""
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def lire(s):
    e, p = s.page.evaluate(LIRE), s.photo(); e['mm'] = [(e['repere'][0] - 50) / 50 * p['vue']['demi'], (e['repere'][1] - 50) / 50 * p['vue']['demi']] if e['repere'] else None; e['impacts'] = p['impacts']; return e
def par_trou(e, v): return [sum(1 for i in e['impacts'] if dist((i['xMm'], i['yMm']), g['centre']) < 1.6 * v['calibre']) for g in v['groupes']]
def trou(mm, v): g = min(v['groupes'], key=lambda x: dist(x['centre'], mm)); return f"{g['type']}{' en ' + g['disposition'] if g.get('disposition') else ''}"
try:
    with sync_playwright() as pw:
        s = S(pw, jour='2026-12-27T10:00:00'); p = s.ouvrir(); s.choisir('c50'); suites = {}
        for nom in ('amas_9_noir', 'amas_5.6_noir'):
            v = V[nom]; s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + nom + '.png'); d0 = lire(s); p.fill('#photo-coups', '10'); p.wait_for_timeout(150); etapes = []
            while True:
                e = lire(s); etapes.append(dict(impacts=len(e['impacts']), par_trou=par_trou(e, v), message=e['ecart'], bouton=e['double'], designe=trou(e['mm'], v) if e['mm'] else None))
                if not e['double'] or len(etapes) > 4: break
                p.tap('#btn-photo-double'); p.wait_for_timeout(150)
            suites[nom] = etapes; s.cap(f'D_N3_{nom}'); p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        types = [g['type'] + (' en ' + g['disposition'] if g.get('disposition') else '') for g in V['amas_9_noir']['groupes']]
        fin9, fin56 = suites['amas_9_noir'][-1], suites['amas_5.6_noir'][-1]
        note(L, 'D86 P3 (régression N3) amas_9_noir, « Je ne sais pas », 10 coups annoncés : les doublés proposés mènent à 10 impacts, trois sur chaque amas', fin9['par_trou'][:2] == [3, 3] and fin9['impacts'] == 10, f"trous : {types} ; étapes : {[(x['impacts'], x['par_trou'], x['designe'], x['message'][:95]) for x in suites['amas_9_noir']]}")
        note(L, 'D87 P3 (régression N3) amas_5.6_noir, la même chose', fin56['par_trou'][:2] == [3, 3] and fin56['impacts'] == 10, f"étapes : {[(x['impacts'], x['par_trou'], x['designe'], x['message'][:95]) for x in suites['amas_5.6_noir']]}")
        # N4 : un doublé posé puis annulé
        nom = 'trois_discrets_9_noir'; v = V[nom]; s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + nom + '.png'); p.tap('#btn-photo-vue'); p.wait_for_timeout(200) if p.query_selector('#btn-photo-vue') else None
        p.fill('#photo-coups', '11'); p.wait_for_timeout(150); a = lire(s); p.tap('#btn-photo-double'); p.wait_for_timeout(150); p.tap('#btn-photo-annuler'); p.wait_for_timeout(150); b = lire(s); s.cap('D_N4_apres_annuler')
        note(L, 'D88 P3 (régression N4) trois_discrets_9_noir, 11 coups annoncés : un doublé posé puis « Annuler », le cercle vert revient sur le même trou', a['mm'] is not None and b['mm'] is not None and dist(a['mm'], b['mm']) < 1, f"avant : cercle à ({a['mm'][0]:.1f} ; {a['mm'][1]:.1f}) mm ; après « Annuler » : ({b['mm'][0]:.1f} ; {b['mm'][1]:.1f}) mm, soit {dist(a['mm'], b['mm']):.0f} mm plus loin ; impacts : {len(a['impacts'])} puis {len(b['impacts'])} ; message identique : {a['ecart'] == b['ecart']} ; les deux trous sont de vrais doublés : {trou(a['mm'], v)}, {trou(b['mm'], v)}")
        json.dump(suites, open(DOSSIER + 'p3_n3_etapes.json', 'w'), ensure_ascii=False, indent=1); s.fermer()
except Exception:
    traceback.print_exc(); note(L, 'D8x script interrompu', None, traceback.format_exc()[-700:])
sauver('lot_d_resultats_n3_etapes.json')
