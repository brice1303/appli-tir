# SECOND PASSAGE. Lot D, mesures : les mêmes 66 photos de SYNTHÈSE qu'au premier passage (mêmes fichiers, même vérité),
# données à l'écran « Analyser une photo » dans les deux mêmes conditions. En plus du premier passage, pour chaque photo et
# chaque condition, j'annonce un coup de plus que d'impacts et je relève ce que l'écran dit du trou désigné
# (« plus grand que les autres » ou « sans certitude », dans la vue ou hors de la vue).
import traceback
from p2_outils import *
L = 'D'
VERITE = json.load(open(DOSSIER + 'verite_photos.json'))
seulement = sys.argv[1] if len(sys.argv) > 1 else ''
etats, refus = {}, []
try:
    with sync_playwright() as pw:
        s = S(pw); p = s.ouvrir(); s.choisir('c50')
        for nom, v in VERITE.items():
            if seulement and not nom.startswith(seulement): continue
            s.aller('#/photo', '#btn-photo-choisir'); r = s.donner(PHOTOS + nom + '.png')
            if r[0] != 'correction': refus.append((nom, r[1])); print('REFUS', nom, r[1], flush=True); continue
            etats[nom] = {'duree': round(r[1], 2)}
            for mode, valeur in (('inconnue', None), ('indiquee', f"{v['calibre']:g}")):
                if valeur: p.select_option('#photo-calibre', valeur); p.wait_for_timeout(250)
                e = s.photo()
                d = dict(impacts=e['impacts'], candidats=e['candidats'], redresse=e['redresse'], trouMm=e['trouMm'], infos=e['infos'], resume=p.inner_text('#photo-resume'), alerte_taille=None if p.is_hidden('#photo-taille') else p.inner_text('#photo-taille'))
                p.fill('#photo-coups', str(len(e['impacts']) + 1)); p.wait_for_timeout(120)
                d['un_de_plus'] = p.evaluate("""() => { const m = document.querySelector('#photo-ecart'), r = document.querySelector('#photo-repere'), b = document.querySelector('#btn-photo-double');
                  return { message: m.hidden ? null : m.innerText, bouton: !b.hidden, cercle: r ? [parseFloat(r.style.left), parseFloat(r.style.top)] : null }; }""")
                d['un_de_plus']['demi'] = e['vue']['demi']
                p.fill('#photo-coups', ''); p.wait_for_timeout(80)
                etats[nom][mode] = d
            print(f"{nom:38s} {r[1]:.1f} s  balles {v['balles']:2d}  proposés : inconnue {len(etats[nom]['inconnue']['impacts']):2d}, indiquée {len(etats[nom]['indiquee']['impacts']):2d}  trou vu {etats[nom]['indiquee']['infos'].get('trouVuMm')}", flush=True)
            p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        note(L, 'D00 toutes mes photos de synthèse sont acceptées par l\'écran photo', not refus and len(etats) == len([n for n in VERITE if n.startswith(seulement)]), f"{len(etats)} acceptées ; refusées : {refus}")
        note(L, 'D00b console et requêtes hors de l\'appli pendant les analyses', not s.logs and not s.dehors, f"{s.logs[:3]} {s.dehors[:2]}")
        s.fermer()
except Exception:
    note(L, 'D exception du script de mesure', False, traceback.format_exc()[-900:])
json.dump(etats, open(DOSSIER + 'p2_lot_d_etats_bruts.json', 'w'), ensure_ascii=False)
sauver('lot_d_resultats_mesure.json')
