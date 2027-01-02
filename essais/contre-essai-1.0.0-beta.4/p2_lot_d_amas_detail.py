# SECOND PASSAGE. Lot D, complément : sur les deux cibles à amas, taille « Je ne sais pas », dix coups annoncés,
# où vont les doublés proposés tour à tour ? (impacts par trou de la vérité, avant et après)
from p2_outils import *
L = 'D'
V = json.load(open(DOSSIER + 'verite_photos.json'))
def par_trou(imp, v): return [sum(1 for m in imp if min(math.hypot(m['xMm'] - b['x'], m['yMm'] - b['y']) for b in g['balles']) <= v['calibre']) for g in v['groupes']]
out = {}
with sync_playwright() as pw:
    s = S(pw); p = s.ouvrir(); s.choisir('c50')
    for nom in ('amas_5.6_noir', 'amas_9_noir'):
        v = V[nom]; s.donner(PHOTOS + nom + '.png'); avant = par_trou(s.photo()['impacts'], v); p.fill('#photo-coups', str(v['balles'])); p.wait_for_timeout(150)
        while not p.is_hidden('#btn-photo-double'): p.tap('#btn-photo-double'); p.wait_for_timeout(150)
        apres = par_trou(s.photo()['impacts'], v); out[nom] = dict(trous=[f"{g['type']} {g.get('disposition') or ''}".strip() for g in v['groupes']], balles=[len(g['balles']) for g in v['groupes']], avant=avant, apres=apres, message=p.inner_text('#photo-ecart'))
        p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    s.fermer()
for nom, x in out.items(): print(nom, x)
justes = {n_: x['apres'] == x['balles'] for n_, x in out.items()}
note(L, 'D55 P2 (coût de la règle du trou rond) : amas de trois en triangle, taille « Je ne sais pas », dix coups annoncés : les doublés proposés mènent à trois impacts sur l\'amas', all(justes.values()), ' ; '.join(f"{n_} : balles par trou {x['balles']}, impacts proposés {x['avant']}, après les doublés proposés {x['apres']}, « {x['message'][:70]} »" for n_, x in out.items()) + ' ; appli du premier passage, même suite : 8 impacts proposés, 2 doublés ajoutés, 10 sur 10 sur les deux cibles (p2_lot_d_amas_suite_premier_passage.json)')
sauver('lot_d_resultats_amas.json')
