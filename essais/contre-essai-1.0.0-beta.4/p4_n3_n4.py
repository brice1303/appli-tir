# QUATRIÈME CONTRÔLE. Régressions N3 et N4 du troisième contrôle, avec contrôle négatif. Photos de SYNTHÈSE (verite_photos.json, 66 photos, deux réglages de taille).
# Les mêmes mesures sont prises sur trois codes, servis tour à tour à la même adresse (port 8094) :
#   - le code du quatrième contrôle (app/ d'aujourd'hui, empreintes p4_empreintes_app.txt) ;
#   - le code du troisième contrôle, reconstitué dans /tmp à partir de ma copie du second passage et vérifié par ses 28 empreintes (p3_empreintes_app.txt) ;
#   - le code du second passage (ma copie dans /tmp, empreintes p2_empreintes_app.txt).
# Mesures :
#   N3a. au départ, sans aucun geste : un doublé probable dont le trou porte tous ses ronds est-il écarté ? (règle de l'écran rejouée ici à partir de l'état lu)
#   N3b. sur les deux photos d'amas, « Je ne sais pas », dix coups annoncés : où vont les doublés proposés, et quel est le compte final ?
#   N4a. un doublé posé puis annulé : même liste de doublés probables, même trou désigné ?
#   N4b. tous les doublés probables posés puis autant d'« Annuler » : même liste ?
#   N4c. trois_discrets_9_noir, 11 coups : le cercle vert revient-il sur le même trou après « Annuler » ?
import traceback
from p4_outils import *
L = 'D'
V = json.load(open(DOSSIER + 'verite_photos.json'))
URL = 'http://127.0.0.1:8094/appli-tir/'
POINTEUR = TMP + 'passage/pointeur.txt'
CODES = (('quatrième contrôle', '/home/claude/clone-tir/app'), ('troisième contrôle', TMP + 'copie3/app'), ('second passage', TMP + 'copie2/app'))
LIRE = """() => { const t = (s) => { const el = document.querySelector(s); return el && !el.hidden ? el.innerText.replace(/\\s+/g, ' ').trim() : null; }; const r = document.querySelector('#photo-repere');
  return { ecart: t('#photo-ecart'), double: t('#btn-photo-double'), repere: r && !r.hidden ? [parseFloat(r.style.left), parseFloat(r.style.top)] : null }; }"""
def servir(d): open(POINTEUR, 'w').write(d)
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def centre(c): return (c['cx'] if c.get('cx') is not None else c['x'], c['cy'] if c.get('cy') is not None else c['y'])
def cle(c): return tuple(round(x, 2) for x in centre(c))
def lire(s):
    e, p = s.page.evaluate(LIRE), s.photo(); e['mm'] = [(e['repere'][0] - 50) / 50 * p['vue']['demi'], (e['repere'][1] - 50) / 50 * p['vue']['demi']] if e['repere'] else None; e['impacts'] = p['impacts']; e['candidats'] = [cle(c) for c in p['candidats']]; return e
def ouvrir_photo(s, nom, taille=''):
    s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + nom + '.png')
    if taille: s.page.select_option('#photo-calibre', taille); s.page.wait_for_timeout(250)
def quitter(s): s.page.tap('#btn-photo-autre'); s.page.wait_for_selector('#btn-photo-choisir')
def coups(s, n): s.page.fill('#photo-coups', str(n)); s.page.wait_for_timeout(120); return lire(s)
def par_trou(e, v): return [sum(1 for i in e['impacts'] if dist((i['xMm'], i['yMm']), g['centre']) < 1.6 * v['calibre']) for g in v['groupes']]


def un_passage(pw, nom_code, dossier):
    servir(dossier); s = S(pw, base=URL, jour='2026-12-27T10:00:00'); p = s.ouvrir(); s.choisir('c50')
    src = p.evaluate("fetch('js/ecran-photo.js', { cache: 'no-store' }).then((r) => r.text())")
    servi = 'quatrième contrôle' if 'c.portee' in src else 'troisième contrôle' if 'candidatsUtiles' in src else 'second passage'
    assert servi == nom_code, (servi, nom_code)
    r = dict(code=servi, cas=0, ecartes=[], un_annule=[], tous_annules=[], poses_incomplets=[])
    for nom in sorted(V):
        v = V[nom]
        for taille in ('', '5.6' if v['calibre'] == 5.6 else '9'):
            ouvrir_photo(s, nom, taille); d0 = lire(s); ph = s.photo(); n, n0 = len(ph['candidats']), len(ph['impacts'])
            if not n: quitter(s); continue
            r['cas'] += 1
            # N3a : le bouton s'offre-t-il pour chaque doublé probable, alors que tous les ronds sont en place ? On pose tous les doublés probables un à un.
            coups(s, n0 + n + 1); poses, designes = 0, []
            for _ in range(n):
                e = lire(s)
                if not e['double']: break
                designes.append(e['mm']); s.page.tap('#btn-photo-double'); s.page.wait_for_timeout(60); poses += 1
            milieu = lire(s)
            if poses != n:
                reste = [c for c in s.photo()['candidats']]
                r['poses_incomplets'].append(dict(photo=nom, taille=taille or 'je ne sais pas', doubles_probables=n, poses=poses, impacts=(n0, len(milieu['impacts'])), jamais_proposes=[min(v['groupes'], key=lambda g: dist(g['centre'], centre(c)))['type'] + ' ' + str(min(v['groupes'], key=lambda g: dist(g['centre'], centre(c))).get('disposition') or '') for c in reste]))
            for _ in range(poses): s.page.tap('#btn-photo-annuler'); s.page.wait_for_timeout(60)
            fin = lire(s)
            if fin['candidats'] != d0['candidats'] or len(fin['impacts']) != n0: r['tous_annules'].append(dict(photo=nom, taille=taille or 'je ne sais pas', avant=d0['candidats'], apres=fin['candidats']))
            # N4a : un seul doublé posé puis annulé
            a = coups(s, n0 + 1)
            if a['double']:
                s.page.tap('#btn-photo-double'); s.page.wait_for_timeout(60); s.page.tap('#btn-photo-annuler'); s.page.wait_for_timeout(100); b = lire(s)
                if b['candidats'] != a['candidats'] or b['mm'] != a['mm'] or b['ecart'] != a['ecart'] or len(b['impacts']) != n0:
                    r['un_annule'].append(dict(photo=nom, taille=taille or 'je ne sais pas', cercle_avant=a['mm'], cercle_apres=b['mm'], liste_changee=b['candidats'] != a['candidats']))
            quitter(s)
    # N3b : les deux photos d'amas
    r['amas'] = {}
    for nom in ('amas_9_noir', 'amas_5.6_noir'):
        v = V[nom]; ouvrir_photo(s, nom); coups(s, 10); etapes = []
        while True:
            e = lire(s); g = min(v['groupes'], key=lambda x: dist(x['centre'], e['mm'])) if e['mm'] else None
            etapes.append(dict(impacts=len(e['impacts']), par_trou=par_trou(e, v), designe=(g['type'] + (' en ' + g['disposition'] if g.get('disposition') else '')) if g else None, dit='sans certitude' if 'sans certitude' in (e['ecart'] or '') else 'affirmé' if 'deux balles y sont' in (e['ecart'] or '') else (e['ecart'] or '')[:70]))
            if not e['double'] or len(etapes) > 4: break
            s.page.tap('#btn-photo-double'); s.page.wait_for_timeout(150)
        r['amas'][nom] = etapes; quitter(s)
    # N4c
    nom = 'trois_discrets_9_noir'; ouvrir_photo(s, nom); a = coups(s, 11); s.page.tap('#btn-photo-double'); s.page.wait_for_timeout(150); s.page.tap('#btn-photo-annuler'); s.page.wait_for_timeout(150); b = lire(s)
    r['n4c_mm'] = round(dist(a['mm'], b['mm']), 1) if a['mm'] and b['mm'] else None; quitter(s)
    r['console'] = list(s.logs); s.fermer(); servir(CODES[0][1]); return r


try:
    with sync_playwright() as pw:
        R = {nom: un_passage(pw, nom, dossier) for nom, dossier in CODES}
        json.dump(R, open(DOSSIER + 'p4_n3_n4_details.json', 'w'), ensure_ascii=False, indent=1)
        q, t, d = R['quatrième contrôle'], R['troisième contrôle'], R['second passage']
        bon_amas = lambda r: all(e[-1]['impacts'] == 10 and e[-1]['par_trou'][:2] == [3, 3] for e in r['amas'].values())
        res = lambda r: ' ; '.join(f"{nom} : " + ' -> '.join(f"{x['impacts']} impacts {x['par_trou']}" + (f" (désigné : {x['designe']}, {x['dit']})" if x['designe'] else '') for x in e) for nom, e in r['amas'].items())
        note(L, 'D100 P4 (N3) tous les doublés probables de mes photos se posent par le bouton quand tous les ronds sont en place : aucun n\'est écarté', not q['poses_incomplets'], f"{q['cas']} cas avec au moins un doublé probable ; cas où un doublé probable n'est jamais proposé : {len(q['poses_incomplets'])} {q['poses_incomplets'][:3]}")
        note(L, 'D101 P4 (N3) les deux photos d\'amas, « Je ne sais pas », dix coups annoncés : trois impacts sur chaque amas, 10 sur 10', bon_amas(q), res(q))
        note(L, 'D102 P4 (N4) un doublé posé puis annulé : même liste, même trou désigné, même message', not q['un_annule'], f"{q['cas']} cas ; écarts : {len(q['un_annule'])} {q['un_annule'][:3]}")
        note(L, 'D103 P4 (N4) tous les doublés probables posés puis autant d\'« Annuler » : même liste, dans le même ordre', not q['tous_annules'], f"{q['cas']} cas ; écarts : {len(q['tous_annules'])} {[(x['photo'], x['taille']) for x in q['tous_annules'][:6]]}")
        note(L, 'D104 P4 (N4) trois_discrets_9_noir, 11 coups annoncés, un doublé posé puis « Annuler » : le cercle vert revient sur le même trou', q['n4c_mm'] is not None and q['n4c_mm'] < 1, f"déplacement du cercle : {q['n4c_mm']} mm")
        note(L, 'D105 P4 console sur le code du quatrième contrôle', not q['console'], str(q['console'][:4]))
        # Contrôles négatifs : les mêmes mesures voient-elles les deux défauts sur le code du troisième contrôle ?
        note(L, 'D106 P4 contrôle négatif (N3) : sur le code du troisième contrôle, les mêmes mesures voient le défaut', len(t['poses_incomplets']) > 0 and not bon_amas(t), f"doublés probables jamais proposés : {len(t['poses_incomplets'])} cas {[(x['photo'], x['taille'], x['jamais_proposes']) for x in t['poses_incomplets']]} ; amas : {res(t)}")
        note(L, 'D107 P4 contrôle négatif (N4) : sur le code du troisième contrôle, les mêmes mesures voient le défaut', len(t['un_annule']) > 0 and len(t['tous_annules']) > 0 and (t['n4c_mm'] or 0) > 10, f"un doublé posé puis annulé : {len(t['un_annule'])} écarts sur {t['cas']} cas ; tous posés puis annulés : {len(t['tous_annules'])} écarts ; cercle déplacé de {t['n4c_mm']} mm sur trois_discrets_9_noir")
        note(L, 'D108 constat P4 : les mêmes mesures sur le code du second passage', 'info', f"doublés probables jamais proposés : {len(d['poses_incomplets'])} ; un doublé posé puis annulé : {len(d['un_annule'])} écarts sur {d['cas']} cas ; tous posés puis annulés : {len(d['tous_annules'])} ; cercle déplacé de {d['n4c_mm']} mm ; amas : {res(d)}")
except Exception:
    traceback.print_exc(); note(L, 'D10x script interrompu', None, traceback.format_exc()[-800:])
finally:
    servir(CODES[0][1])
sauver('lot_d_resultats_n3_n4.json')
