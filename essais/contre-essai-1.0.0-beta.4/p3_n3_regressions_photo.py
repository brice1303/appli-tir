# TROISIÈME CONTRÔLE. Ce que la retouche de app/js/ecran-photo.js (21 h 59) change en dehors du défaut N2. Photos de SYNTHÈSE.
# La retouche ne garde, parmi les doublés probables, que ceux qui ont un impact à moins de 0,8 trou de leur centre, et, après « Annuler »,
# remet le doublé annulé dans la liste puis la retrie. Deux questions :
#   1. un trou qui porte encore tous ses ronds peut-il être écarté à tort ? (pour chaque doublé probable de chaque photo, au départ, sans aucun geste :
#      distance de son centre à l'impact le plus proche, en trous ; type du vrai trou) ;
#   2. un doublé posé puis annulé : la liste revient-elle comme avant, et le trou désigné est-il le même ?
# Le point 2 est joué sur le code du troisième contrôle et sur celui du second passage (ma copie dans /tmp), à la même adresse (port 8094).
import traceback
from p3_outils import *
L = 'D'
V = json.load(open(DOSSIER + 'verite_photos.json'))
URL = 'http://127.0.0.1:8094/appli-tir/'
POINTEUR = TMP + 'passage/pointeur.txt'
VB4, VP2 = '/home/claude/clone-tir/app', TMP + 'copie2/app'
def servir(d): open(POINTEUR, 'w').write(d)
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def centre(c): return (c.get('cx', c['x']) if c.get('cx') is not None else c['x'], c.get('cy', c['y']) if c.get('cy') is not None else c['y'])
def ouvrir_photo(s, nom, taille=''):
    s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + nom + '.png')
    if taille: s.page.select_option('#photo-calibre', taille); s.page.wait_for_timeout(250)
def quitter(s): s.page.tap('#btn-photo-autre'); s.page.wait_for_selector('#btn-photo-choisir')
def message(s): return s.page.evaluate("() => { const e = document.querySelector('#photo-ecart'); return e && !e.hidden ? e.innerText.replace(/\\s+/g, ' ').trim() : null; }")


def un_passage(pw, dossier, avec_point_1):
    servir(dossier); s = S(pw, base=URL, jour='2026-12-27T10:00:00'); p = s.ouvrir(); s.choisir('c50')
    code = 'troisième contrôle' if p.evaluate("fetch('js/ecran-photo.js', { cache: 'no-store' }).then((r) => r.text()).then((t) => t.includes('candidatsUtiles'))") else 'second passage'
    ecartes, ordre, cas = [], [], 0
    for nom in sorted(V):
        v = V[nom]
        for taille in ('', '5.6' if v['calibre'] == 5.6 else '9'):
            ouvrir_photo(s, nom, taille); ph = s.photo(); cands = ph['candidats']
            if not cands: quitter(s); continue
            cas += 1
            if avec_point_1:
                for rang, c in enumerate(cands):
                    d = min(dist(centre(c), (i['xMm'], i['yMm'])) for i in ph['impacts']) / ph['trouMm']
                    g = min(v['groupes'], key=lambda x: dist(x['centre'], centre(c)))
                    if d >= 0.8: ecartes.append(dict(photo=nom, taille=taille or 'je ne sais pas', rang=rang, distance_en_trous=round(d, 2), vrai_trou=g['type'], disposition=g.get('disposition'), balles=len(g['balles']), impacts_sur_ce_trou=sum(1 for i in ph['impacts'] if dist((i['xMm'], i['yMm']), g['centre']) < 1.6 * v['calibre'])))
            # un doublé posé, puis « Annuler »
            avant = [tuple(round(x, 2) for x in centre(c)) for c in cands]; n0 = len(ph['impacts'])
            p.fill('#photo-coups', str(n0 + 1)); p.wait_for_timeout(120); m0 = message(s)
            if p.locator('#btn-photo-double').is_hidden(): quitter(s); continue
            p.tap('#btn-photo-double'); p.wait_for_timeout(80); p.tap('#btn-photo-annuler'); p.wait_for_timeout(120)
            ph2 = s.photo(); apres = [tuple(round(x, 2) for x in centre(c)) for c in ph2['candidats']]; m1 = message(s)
            if apres != avant or m1 != m0 or len(ph2['impacts']) != n0:
                ordre.append(dict(photo=nom, taille=taille or 'je ne sais pas', avant=avant, apres=apres, premier_change=apres[:1] != avant[:1], message_change=m1 != m0, exces=[c.get('exces') for c in cands], allonge=[c.get('allonge') for c in cands]))
            quitter(s)
    j = list(s.logs); s.fermer(); servir(VB4)
    return code, cas, ecartes, ordre, j


try:
    with sync_playwright() as pw:
        code, cas, ecartes, ordre, j = un_passage(pw, VB4, True)
        amas = [e for e in ecartes if e['balles'] == 3]; autres = [e for e in ecartes if e['balles'] != 3]
        note(L, 'D82 P3 aucun doublé probable n\'est écarté alors que son trou porte encore tous ses ronds (au départ, sans aucun geste)', code == 'troisième contrôle' and not ecartes, f"code servi : {code} ; {cas} cas (photo et réglage de taille) avec au moins un doublé probable ; doublés probables sans impact à moins de 0,8 trou de leur centre : {len(ecartes)}, dont {len(amas)} sur un amas de trois balles et {len(autres)} ailleurs ; {ecartes[:8]}")
        note(L, 'D83 P3 un doublé posé puis annulé : la liste des doublés probables revient comme avant, et le trou désigné est le même', not ordre, f"code servi : {code} ; {cas} cas ; liste différente après « Annuler » : {len(ordre)}, dont premier trou désigné différent : {sum(1 for o in ordre if o['premier_change'])}, message différent : {sum(1 for o in ordre if o['message_change'])} ; {[(o['photo'], o['taille'], o['exces']) for o in ordre[:6]]}")
        note(L, 'D84 P3 console', not j, str(j[:4]))
        code2, cas2, _, ordre2, _ = un_passage(pw, VP2, False)
        note(L, 'D85 constat P3 : le même contrôle D83 sur le code du second passage', 'info', f"code servi : {code2} ; {cas2} cas ; liste différente après « Annuler » : {len(ordre2)}")
        json.dump(dict(ecartes=ecartes, ordre=ordre, ordre_second_passage=ordre2), open(DOSSIER + 'p3_n3_details.json', 'w'), ensure_ascii=False, indent=1)
except Exception:
    traceback.print_exc(); note(L, 'D8x script interrompu', None, traceback.format_exc()[-700:])
finally:
    servir(VB4)
sauver('lot_d_resultats_n3.json')
