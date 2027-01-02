# SECOND PASSAGE : même script qu'au premier passage, sorties préfixées p2_. Aucune image : des chiffres seulement.
# Lot D, complément : les six photos de vraies cibles (privées). Aucune capture, aucune copie, aucune image dérivée :
# seulement des chiffres. Je ne connais pas le vrai nombre de trous : je ne juge pas la justesse, je compte ce que l'appli propose.
# Deux conditions : taille « Je ne sais pas », puis le calibre noté dans le dossier privé pour chaque photo.
import glob, traceback
from p2_outils import *
L = 'D'
PRIVE = '/home/claude/clone-tir/replica/cibles-reelles/'
CAL = json.load(open(PRIVE + 'calibres.json'))


def serres(imp, trou):
    """Nombre d'impacts proposés à moins d'un trou d'un autre impact (trous comptés pour plusieurs : doublés et amas)."""
    return sum(1 for i, a in enumerate(imp) if any(j != i and math.hypot(a['xMm'] - b['xMm'], a['yMm'] - b['yMm']) < trou for j, b in enumerate(imp)))


lignes = []
with sync_playwright() as pw:
    for f in sorted(glob.glob(PRIVE + 'IMG_*.jpg')):
        nom = f.split('/')[-1].replace('.jpg', '')
        try:
            s = S(pw); p = s.ouvrir(); s.choisir('c50'); r = s.donner(f, attente=90000)
            if r[0] == 'refus': lignes.append(dict(photo=nom, refus=r[1], duree=round(r[2], 1))); note(L, f"D60 photo réelle {nom}", 'info', f"refusée : « {r[1]} »"); s.fermer(); continue
            d = dict(photo=nom, duree=round(r[1], 1))
            for mode, val in (('inconnue', None), ('indiquee', f"{CAL[nom]:g}")):
                if val: p.select_option('#photo-calibre', val); p.wait_for_timeout(400)
                e = s.photo(); imp = e['impacts']
                d[mode] = dict(impacts=len(imp), a_verifier=sum(1 for m in imp if m['doute']), serres=serres(imp, e['trouMm']), candidats=len(e['candidats']), trou_retenu=e['trouMm'], trou_vu=e['infos'].get('trouVuMm'), taille_douteuse=e['infos'].get('tailleDouteuse'), redresse=e['redresse'],
                               alerte=None if p.is_hidden('#photo-taille') else p.inner_text('#photo-taille'))
            # un coup de plus annoncé : l'appli désigne-t-elle un trou ?
            p.fill('#photo-coups', str(d['indiquee']['impacts'] + 1)); p.wait_for_timeout(150); d['un_de_plus'] = dict(bouton=not p.is_hidden('#btn-photo-double'), cercle=p.query_selector('#photo-repere') is not None, message=p.inner_text('#photo-ecart')[-95:])
            if d['un_de_plus']['bouton']: p.tap('#btn-photo-double'); p.wait_for_timeout(150); d['un_de_plus']['apres'] = len(s.photo()['impacts'])
            p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts', timeout=10000); d['resultat'] = nombre(p.inner_text('#val-impacts')); d['console'] = s.logs[:2]
            lignes.append(d)
            note(L, f"D60 photo réelle {nom} (calibre noté {CAL[nom]:g} mm)", 'info', f"{d['duree']} s ; « Je ne sais pas » : {d['inconnue']['impacts']} impacts dont {d['inconnue']['a_verifier']} à vérifier, {d['inconnue']['serres']} serrés à moins d'un trou, trou estimé {d['inconnue']['trou_retenu']} mm ; taille indiquée : {d['indiquee']['impacts']} impacts dont {d['indiquee']['a_verifier']} à vérifier, {d['indiquee']['serres']} serrés, trous mesurés {d['indiquee']['trou_vu']} mm, alerte de taille : {'oui' if d['indiquee']['alerte'] else 'non'} ; doublés probables en réserve : {d['indiquee']['candidats']} ; un coup de plus annoncé : bouton {d['un_de_plus']['bouton']}, cercle visible {d['un_de_plus']['cercle']} ; validée : {d['resultat']:.0f} impacts ; console : {d['console']}")
            s.fermer()
        except Exception:
            note(L, f"D60 photo réelle {nom}", None, 'non fait, exception du script : ' + traceback.format_exc()[-400:])
json.dump(lignes, open(DOSSIER + 'p2_lot_d_reelles_chiffres.json', 'w'), ensure_ascii=False, indent=1)
sauver('lot_d_resultats_reelles.json')
