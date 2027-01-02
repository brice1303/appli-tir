# TROISIÈME CONTRÔLE. Défaut N2 du second passage : tous les ronds retirés, un coup annoncé, l'écran désignait encore un trou « plus grand que les
# autres ». L'équipe annonce : un trou dont le rond a été retiré n'est plus désigné comme doublé. Photos de SYNTHÈSE (verite_photos.json).
#   1. mes 4 cas (H15) : tous les ronds retirés, 1 coup annoncé, sur deux cibles à un doublé, deux réglages de taille ; plus les 2 cas sans doublé ;
#   2. le rond du seul trou allongé retiré, un coup de plus annoncé (cible « propre »), puis la même chose sur une cible qui a d'autres trous agrandis ;
#   3. le cas normal : un coup de plus annoncé sur la cible au doublé : trou désigné, bouton, doublé posé, annulable ;
#   4. ce que la retouche pourrait casser : après « Annuler », la liste des doublés probables revient-elle dans le même ordre ? (toutes mes photos)
import traceback
from p3_outils import *
L = 'D'
V = json.load(open(DOSSIER + 'verite_photos.json'))
LIRE = """() => { const t = (s) => { const el = document.querySelector(s); return el && !el.hidden ? el.innerText.replace(/\\s+/g, ' ').trim() : null; };
  const r = document.querySelector('#photo-repere');
  return { resume: t('#photo-resume'), ecart: t('#photo-ecart'), double: t('#btn-photo-double'), repere: r && !r.hidden ? [parseFloat(r.style.left), parseFloat(r.style.top)] : null }; }"""
AUCUN = "Aucun trou ne me paraît assez grand pour deux balles : touche l'endroit du trou oublié."


def lire(s):
    e, p = s.page.evaluate(LIRE), s.photo()
    e['repere_mm'] = [(e['repere'][0] - 50) / 50 * p['vue']['demi'], (e['repere'][1] - 50) / 50 * p['vue']['demi']] if e['repere'] else None
    e['impacts'] = p['impacts']; e['candidats'] = [(round(c.get('cx', c['x']), 2), round(c.get('cy', c['y']), 2)) for c in p['candidats']]
    return e
def coups(s, n): s.page.fill('#photo-coups', str(n)); s.page.wait_for_timeout(150); return lire(s)
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def ouvrir_photo(s, nom, taille=''):
    s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + nom + '.png')
    if taille: s.page.select_option('#photo-calibre', taille); s.page.wait_for_timeout(250)
def quitter(s): s.page.tap('#btn-photo-autre'); s.page.wait_for_selector('#btn-photo-choisir')
def retirer_tout(s):
    for _ in range(len(s.photo()['impacts'])):
        q = s.photo()['impacts'][0]; s.toucher_mm(q['xMm'], q['yMm'])
def impact_du_trou(s, centre, cal): return min(s.photo()['impacts'], key=lambda m: dist((m['xMm'], m['yMm']), centre))


try:
    with sync_playwright() as pw:
        s = S(pw, jour='2026-12-27T10:00:00'); p = s.ouvrir(); s.choisir('c50')
        # ---------- 1. tous les ronds retirés, un coup annoncé
        cas = []
        for nom in ('un_double_20_5.6_noir_propre', 'un_double_10_5.6_noir_propre', 'ronds_9_noir'):
            for taille in ('', '5.6' if '5.6' in nom else '9'):
                ouvrir_photo(s, nom, taille); depart = len(s.photo()['impacts']); retirer_tout(s); e = coups(s, 1)
                cas.append(dict(photo=nom, taille=taille or 'je ne sais pas', depart=depart, impacts=len(e['impacts']), message=e['ecart'], bouton=e['double'], cercle=e['repere'])); quitter(s)
        doubles = [c for c in cas if 'un_double' in c['photo']]
        bon = lambda c: c['impacts'] == 0 and (c['message'] or '').startswith('Tu annonces 1 coup, je compte 0 impact : il en manque 1.') and AUCUN in c['message'] and c['bouton'] is None and c['cercle'] is None
        note(L, 'D70 P3 (défaut N2) tous les ronds retirés, 1 coup annoncé, sur une cible qui porte un doublé (mes 4 cas) : plus aucun trou désigné, l\'écran invite à toucher le trou oublié', all(bon(c) for c in doubles) and len(doubles) == 4, ' ; '.join(f"{c['photo']} ({c['taille']}) : « {c['message']} », bouton : {c['bouton']}, cercle : {c['cercle']}" for c in doubles))
        note(L, 'D71 P3 les 2 cas sans doublé disent toujours la même chose', all(bon(c) for c in cas if 'ronds' in c['photo']), ' ; '.join(f"{c['photo']} ({c['taille']}) : « {c['message']} »" for c in cas if 'ronds' in c['photo']))
        # ---------- 2. le rond du seul trou allongé retiré, un coup de plus annoncé
        for nom, code in (('un_double_20_5.6_noir_propre', 'D72'), ('un_double_20_9_noir_propre', 'D72'), ('un_double_20_5.6_noir_leurres', 'D73'), ('un_double_20_9_noir_leurres', 'D73')):
            v = V[nom]; g = next(x for x in v['groupes'] if x['type'] == 'double'); centre = g['centre']; cal = v['calibre']
            ouvrir_photo(s, nom); avant = coups(s, 11); m = impact_du_trou(s, centre, cal); s.toucher_mm(m['xMm'], m['yMm']); p.wait_for_timeout(150)
            neuf = lire(s); dix = coups(s, 10); onze = coups(s, 11)
            sur_trou = lambda e: e['repere_mm'] is not None and dist(e['repere_mm'], centre) < cal
            vu = f"avant : cercle à {dist(avant['repere_mm'], centre):.2f} mm du doublé ; rond du doublé retiré : {len(neuf['impacts'])} impacts ; 10 coups annoncés : « {dix['ecart']} », bouton : {dix['double']}, cercle : {None if not dix['repere_mm'] else 'à ' + format(dist(dix['repere_mm'], centre), '.1f') + ' mm du trou sans rond'} ; 11 coups : « {onze['ecart'][:70]}… », bouton : {onze['double']}"
            if code == 'D72':
                note(L, f"D72 P3 (défaut N2) {nom} : rond retiré du seul trou allongé, un coup de plus annoncé : ce trou n'est plus désigné", len(neuf['impacts']) == 9 and not sur_trou(dix) and not sur_trou(onze), vu)
                note(L, f"D72b constat P3 {nom} : ce que l'écran dit alors", 'info', ('aucun trou désigné, l\'écran invite à toucher le trou oublié' if dix['double'] is None and AUCUN in dix['ecart'] else f"un autre trou, rond, est désigné « sans certitude » à {dist(dix['repere_mm'], centre):.0f} mm du trou sans rond ; il porte un impact : {any(dist(dix['repere_mm'], (i['xMm'], i['yMm'])) < cal for i in dix['impacts'])} ; l'écran n'invite pas à toucher le trou oublié") + f" ; « {dix['ecart']} »")
            else:
                note(L, f"D73 P3 (défaut N2) {nom} : la même chose sur une cible qui a d'autres trous agrandis : le trou sans rond n'est pas désigné", len(neuf['impacts']) == 9 and not sur_trou(dix) and not sur_trou(onze), vu)
                note(L, f"D73b constat P3 {nom} : ce qui est désigné à la place", 'info', f"« {dix['ecart']} » ; le trou désigné porte un impact : {dix['repere_mm'] is None or any(dist(dix['repere_mm'], (i['xMm'], i['yMm'])) < cal for i in dix['impacts'])}")
            # le rond revient (par « Annuler »), le trou est de nouveau désigné ; retouché à la main, pareil
            p.tap('#btn-photo-annuler'); p.wait_for_timeout(150); retour = coups(s, 11)
            s.toucher_mm(m['xMm'], m['yMm']); p.wait_for_timeout(120); s.toucher_mm(centre[0], centre[1]); p.wait_for_timeout(150); remis = coups(s, 11)
            if code == 'D72':
                note(L, f"D74 P3 {nom} : le rond revenu par « Annuler », le trou est de nouveau désigné ; le rond retiré puis reposé à la main sur le trou, aussi", sur_trou(retour) and retour['double'] is not None and len(remis['impacts']) == 10 and sur_trou(remis) and remis['double'] is not None, f"après « Annuler » : {len(retour['impacts'])} impacts, cercle à {dist(retour['repere_mm'], centre):.2f} mm ; rond reposé à la main : {len(remis['impacts'])} impacts, cercle {'à ' + format(dist(remis['repere_mm'], centre), '.2f') + ' mm' if remis['repere_mm'] else 'absent'}, « {remis['ecart'][:110]} »")
            quitter(s)
        # ---------- 3. le cas normal
        nom = 'un_double_20_5.6_noir_propre'; v = V[nom]; g = next(x for x in v['groupes'] if x['type'] == 'double'); centre = g['centre']; cal = v['calibre']
        ouvrir_photo(s, nom); depart = lire(s); e = coups(s, 11)
        note(L, 'D75 P3 cas normal : un coup de plus annoncé sur la cible au doublé (11 coups pour 10 impacts) : message, cercle vert sur le vrai doublé, bouton', e['repere_mm'] is not None and dist(e['repere_mm'], centre) < 0.3 * cal and e['double'] == 'Ajouter le doublé le plus probable' and 'il en manque 1' in e['ecart'], f"« {e['ecart']} » ; cercle à {dist(e['repere_mm'], centre):.2f} mm du centre du vrai doublé ; bouton : {e['double']}")
        p.tap('#btn-photo-double'); p.wait_for_timeout(200); f = lire(s); sur = [i for i in f['impacts'] if dist((i['xMm'], i['yMm']), centre) < cal]
        ecart = max(min(dist((i['xMm'], i['yMm']), (b['x'], b['y'])) for i in sur) for b in g['balles']) if sur else 99
        note(L, 'D76 P3 cas normal : le doublé est posé (deux impacts sur le vrai doublé, à moins de 0,3 calibre des vraies balles), « Le compte y est »', len(f['impacts']) == 11 and len(sur) == 2 and ecart < 0.3 * cal and (f['ecart'] or '').startswith('Le compte y est : 11 coups, 11 impacts.'), f"{len(f['impacts'])} impacts, {len(sur)} sur le doublé, écart au plus {ecart:.2f} mm ; « {f['ecart']} »")
        p.tap('#btn-photo-annuler'); p.wait_for_timeout(200); h = lire(s)
        memes = len(h['impacts']) == len(depart['impacts']) and all(abs(x['xMm'] - y['xMm']) < 1e-6 and abs(x['yMm'] - y['yMm']) < 1e-6 and x['origine'] == y['origine'] and x['doute'] == y['doute'] for x, y in zip(h['impacts'], depart['impacts']))
        note(L, 'D77 P3 cas normal : « Annuler » défait le doublé : mêmes impacts qu\'au départ, le cercle et le bouton reviennent, même liste de doublés probables', memes and h['repere_mm'] is not None and dist(h['repere_mm'], centre) < 0.3 * cal and h['double'] is not None and h['candidats'] == depart['candidats'], f"{len(h['impacts'])} impacts, identiques : {memes} ; cercle à {dist(h['repere_mm'], centre):.2f} mm ; liste identique : {h['candidats'] == depart['candidats']}")
        quitter(s)
        # ---------- 4. ordre de la liste des doublés probables après « Annuler », sur toutes mes photos, deux réglages de taille
        vus, ecarts, sans = 0, [], 0
        for nom in sorted(V):
            for taille in ('', '5.6' if V[nom]['calibre'] == 5.6 else '9'):
                ouvrir_photo(s, nom, taille); d0 = lire(s); n = len(d0['candidats'])
                if n == 0: sans += 1; quitter(s); continue
                vus += 1; coups(s, len(d0['impacts']) + n + 1); poses = 0
                for _ in range(n):
                    if p.locator('#btn-photo-double').is_hidden(): break
                    p.tap('#btn-photo-double'); p.wait_for_timeout(60); poses += 1
                milieu = lire(s)
                for _ in range(poses): p.tap('#btn-photo-annuler'); p.wait_for_timeout(60)
                fin = lire(s)
                if fin['candidats'] != d0['candidats'] or len(fin['impacts']) != len(d0['impacts']) or fin['repere_mm'] != coups(s, len(d0['impacts']) + n + 1)['repere_mm']:
                    ecarts.append(dict(photo=nom, taille=taille or 'je ne sais pas', avant=d0['candidats'], apres=fin['candidats'], poses=poses, impacts=(len(d0['impacts']), len(milieu['impacts']), len(fin['impacts']))))
                if poses != n: ecarts.append(dict(photo=nom, taille=taille or 'je ne sais pas', probleme=f"{n} doublés probables dans la liste, {poses} posés par le bouton", impacts=(len(d0['impacts']), len(milieu['impacts']))))
                quitter(s)
        note(L, 'D78 P3 sur toutes mes photos : tous les doublés probables posés par le bouton, puis autant d\'« Annuler » : même liste, dans le même ordre, mêmes impacts', not ecarts and vus > 0, f"{vus} cas avec au moins un doublé probable ({sans} sans) ; écarts : {len(ecarts)} {ecarts[:4]}")
        json.dump(ecarts, open(DOSSIER + 'p3_n2_ordre_ecarts.json', 'w'), ensure_ascii=False, indent=1)
        note(L, 'D79 P3 console et requêtes hors de l\'appli sur tout le script', not s.logs and not s.dehors, f"{s.logs[:5]} {s.dehors[:3]}")
        s.fermer()
except Exception:
    traceback.print_exc(); note(L, 'D7x script interrompu', None, traceback.format_exc()[-700:])
sauver('lot_d_resultats_n2.json')
