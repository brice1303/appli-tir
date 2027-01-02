# Second passage : contre-essai des corrections D34 à D38 (toujours 1.0.0-beta.3, pas en ligne).
import traceback
from outils import *

L = 'H'
PH = '/tmp/ce-b3b/photos/'
V = json.load(open(DOSSIER + 'verite_d34_d38.json'))
C50 = modele('c50')
proche = lambda imp, x, y: min((math.hypot(m['xMm'] - x, m['yMm'] - y) for m in imp), default=999)
vrai = lambda nom: [{'xMm': q['x'], 'yMm': q['y']} for q in V[nom]['impacts']]

def justesse(e, nom, tol=4.5):
    paires, seuls = apparier(e['impacts'], V[nom]['impacts'], tol); d = [x[1] for x in paires.values()]
    return len(paires), len(V[nom]['impacts']), len(seuls), (max(d) if d else 0)

def tenter(code, f):
    try: f()
    except Exception:
        note(L, code, False, 'exception du script : ' + traceback.format_exc()[-700:].replace('\n', ' | '))

def session(pw, cible='c50'):
    s = S(pw); s.ouvrir(); s.choisir(cible); return s

def autre(s):
    if s.page.query_selector('#btn-photo-autre'): s.page.tap('#btn-photo-autre'); s.page.wait_for_selector('#btn-photo-choisir')

def d34(pw):
    s = session(pw)
    for nom, angle in (('oblique_19deg', 19), ('oblique_22deg', 22), ('oblique_25deg', 25), ('oblique_30deg', 30), ('oblique_37deg', 37), ('oblique_45deg', 45), ('oblique_30deg_autre_axe', 30), ('oblique_cisaille_12', None)):
        r = s.donner(PH + nom + '.png')
        if r[0] == 'refus':
            ok = 'biais' in r[1] and 'floue' not in r[1]
            note(L, f'D34 {nom}', ok if angle != 19 else False, f'refus : « {r[1]} »')
        else:
            e = s.photo(); a, b, c, d = justesse(e, nom)
            note(L, f'D34 {nom}', (a == b and c == 0 and d < 1.5) if angle in (19, 22) else 'info', f"acceptée : redressée {e['redresse']}, {a} trous retrouvés sur {b}, {c} en trop, écart maximal {d:.2f} mm" + ('' if angle in (19, 22) else ' (acceptée au lieu d\'être refusée : à juger sur la justesse)'))
            autre(s)
    floues = []
    for nom in ('face_nette', 'face_floue_sigma2', 'face_floue_sigma4', 'face_floue_sigma8', 'face_floue_sigma16', 'face_floue_sigma30', 'face_bougee_25px'):
        r = s.donner(PH + nom + '.png')
        if r[0] == 'refus':
            floues.append((nom, r[1])); note(L, f'D34 photo de face, {nom}', 'floue' in r[1] and 'biais' not in r[1], f'refus : « {r[1]} »')
        else:
            e = s.photo(); a, b, c, d = justesse(e, 'face_nette')
            note(L, f'D34 photo de face, {nom}', (a == b and c == 0 and d < 1.5) if nom == 'face_nette' else 'info', f"acceptée : redressée {e['redresse']}, {a} trous retrouvés sur {b}, {c} en trop, écart maximal {d:.2f} mm, {sum(1 for m in e['impacts'] if m['doute'])} à vérifier")
            autre(s)
    note(L, 'D34 une photo vraiment floue, de face, donne encore « floue »', any('floue' in m for _, m in floues) and not any('biais' in m for _, m in floues), f"refusées comme floues : {[n for n, m in floues if 'floue' in m]} ; refusées comme « de biais » : {[n for n, m in floues if 'biais' in m]}")
    note(L, 'D34 console', not s.logs, str(s.logs[:3])); s.fermer()

def pixel(s, x, y):
    """Clarté (0 à 255) de la photo affichée à la position (x ; y) en mm, moyenne sur 5 × 5 points."""
    demi = s.photo()['vue']['demi']
    return s.page.evaluate("""([x, y, demi]) => { const t = document.querySelector('#photo-toile'), c = t.getContext('2d'), px = Math.round((0.5 + x / (2 * demi)) * t.width), py = Math.round((0.5 + y / (2 * demi)) * t.height);
      const d = c.getImageData(px - 2, py - 2, 5, 5).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += (d[i] * 77 + d[i + 1] * 150 + d[i + 2] * 29) >> 8; return Math.round(s / 25); }""", [x, y, demi])

def d35(pw):
    s = session(pw); p = s.page
    p.tap('#btn-photo'); p.wait_for_selector('#btn-photo-choisir')
    conseils = p.inner_text('.conseils').replace('\n', ' | ')
    note(L, 'D35 conseil avant la photo', 'Le haut de la cible en haut de la photo' in conseils, f'« {conseils} »')
    nom = 'tournee_haut_a_gauche'; s.donner(PH + nom + '.png'); e0 = s.photo(); n = len(e0['impacts'])
    rappel = p.inner_text('#photo-cible') if p.query_selector('#photo-cible') else None
    note(L, 'D35 rappel sur l\'écran de correction, bouton « Tourner d\'un quart de tour »', bool(rappel) and 'haut' in rappel and p.query_selector('#btn-photo-tourner') is not None, f"« {rappel} » ; bouton « {p.inner_text('#btn-photo-tourner') if p.query_selector('#btn-photo-tourner') else 'ABSENT'} » ; quarts = {e0.get('quarts')}")
    a0 = justesse(e0, nom, 1.5); clair_avant = pixel(s, -48, -52)
    # retouches AVANT de tourner : retirer le trou vrai (45 ; -30), vu en (-30 ; -45) sur la photo ; ajouter un impact libre en (20 ; 50)
    s.toucher_mm(-30, -45); s.toucher_mm(20, 50); e1 = s.photo()
    p.tap('#btn-photo-tourner'); p.wait_for_timeout(250); e2 = s.photo()
    reste = [q for q in V[nom]['impacts'] if not (q['x'] == 45 and q['y'] == -30)]
    paires, seuls = apparier([m for m in e2['impacts'] if m['origine'] == 'detecte'], reste, 1.5); d = [x[1] for x in paires.values()]
    manuel = [m for m in e2['impacts'] if m['origine'] == 'manuel']
    dm = math.hypot(manuel[0]['xMm'] + 50, manuel[0]['yMm'] - 20) if manuel else 999
    note(L, 'D35 un quart de tour remet les impacts à leur vraie place', e2.get('quarts') == 1 and len(paires) == len(reste) and not seuls and max(d) < 1.5, f"avant de tourner : {a0[0]} trous sur {a0[1]} à leur vraie place ; après 1 quart de tour : {len(paires)} sur {len(reste)} (1 retiré exprès), écart maximal {max(d) if d else 0:.2f} mm ; quarts = {e2.get('quarts')}")
    clair_apres = pixel(s, -48, -52); noir = pixel(s, 30, 60)
    note(L, 'D35 l\'image elle-même a tourné avec les ronds', clair_apres > 150 and clair_avant < 110 and noir < 110, f'clarté de la photo à la place du trou vrai (-48 ; -52) : {clair_avant} avant, {clair_apres} après ; point noir sans trou : {noir}')
    note(L, 'D35 les retouches faites avant de tourner suivent', len(e1['impacts']) == n and len(e2['impacts']) == n and dm < 0.5 and proche(e2['impacts'], 45, -30) > 5, f"impact ajouté en (20 ; 50) retrouvé en ({manuel[0]['xMm']:.1f} ; {manuel[0]['yMm']:.1f}), attendu (-50 ; 20) ; trou retiré toujours retiré : {proche(e2['impacts'], 45, -30) > 5}")
    p.tap('#btn-photo-annuler'); p.wait_for_timeout(100); e3 = s.photo()
    p.tap('#btn-photo-annuler'); p.wait_for_timeout(100); e4 = s.photo()
    a4 = justesse(e4, nom, 1.5)
    note(L, 'D35 « Annuler le dernier geste » après un quart de tour', len(e3['impacts']) == n - 1 and not any(m['origine'] == 'manuel' for m in e3['impacts']) and a4[0] == a4[1] and a4[2] == 0 and proche(e4['impacts'], 45, -30) < 1.5 and e4.get('quarts') == 1,
         f"1re annulation : l'ajout disparaît ({len(e3['impacts'])} impacts) ; 2e : l'impact retiré revient à {proche(e4['impacts'], 45, -30):.2f} mm de sa vraie place (45 ; -30) ; {a4[0]} sur {a4[1]} ; la photo reste tournée (quarts = {e4.get('quarts')}) : « Annuler » ne défait pas le quart de tour lui-même")
    # ajout ramené après rotation
    s.toucher_mm(70, 35); s.toucher_mm(72, 36.5); e5 = s.photo()
    note(L, 'D35 après rotation, un toucher près d\'un trou est ramené sur lui', len(e5['impacts']) == n and proche(e5['impacts'], 70, 35) < 1, f"posé à {proche(e5['impacts'], 70, 35):.2f} mm du trou vrai (70 ; 35)")
    # changer la taille après rotation
    p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300); e6 = s.photo(); a6 = justesse(e6, nom, 1.5)
    note(L, 'D35 changer la taille des trous après rotation', a6[0] == a6[1] and a6[2] == 0 and e6.get('quarts') == 1, f"{a6[0]} sur {a6[1]}, {a6[2]} en trop, écart maximal {a6[3]:.2f} mm ; quarts = {e6.get('quarts')}")
    # vue large puis valider
    imp = e6['impacts']; p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); res = s.resultat()
    dr, ha = centre(imp); drv, hav = centre(vrai(nom)); g = groupement(imp)
    sens = p.inner_text('#sens-photo') if p.query_selector('#sens-photo') else None
    note(L, 'D35 résultat dans le sens tourné : centre du groupement = vérité', abs(dr - drv) < 0.6 and abs(ha - hav) < 0.6 and 'droite' in res['ecart'] and 'bas' in res['ecart'] and abs(nombre(res['groupement']) - g) <= 0.55, f"affiché « {res['ecart']} », groupement {res['groupement']} ; mon recalcul {dr:+.1f} à droite, {ha:+.1f} en haut ; vérité {drv:+.1f} à droite, {hav:+.1f} en haut")
    p.wait_for_function("document.querySelector('#photo-serie img') && document.querySelector('#photo-serie img').naturalWidth > 100")
    garde = p.evaluate("""(trous) => { const im = document.querySelector('#photo-serie img'), mq = [...document.querySelectorAll('#photo-serie .marque')].map((m) => [parseFloat(m.style.left), parseFloat(m.style.top)]);
      const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; const x = c.getContext('2d'); x.drawImage(im, 0, 0);
      const clair = (l, t) => { const d = x.getImageData(Math.round(l / 100 * c.width) - 2, Math.round(t / 100 * c.height) - 2, 5, 5).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += (d[i] * 77 + d[i + 1] * 150 + d[i + 2] * 29) >> 8; return Math.round(s / 25); };
      return { marques: mq.length, sous: mq.map(([l, t]) => clair(l, t)) }; }""", None)
    # les 6 trous clairs du noir doivent être clairs sous leur rond
    clairs = sum(1 for v in garde['sous'] if v > 150)
    demi = None
    note(L, 'D35 photo gardée dans le sens tourné', garde['marques'] == len(imp) and clairs >= 5, f"{garde['marques']} ronds ; clarté de la photo gardée sous chaque rond : {garde['sous']} (5 trous clairs attendus au moins au-dessus de 150 ; les 4 trous sombres et le brun restent sombres)")
    note(L, 'D35 mention sous le réglage d\'une série venue d\'une photo', bool(sens) and 'haut' in sens, f'« {sens} »')
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '25'); p.select_option('#arme-clic', '0.25|moa'); p.tap('[data-action="garder"]'); p.wait_for_selector('#arme-serie'); p.wait_for_timeout(300)
    texte = p.inner_text('#reglage').replace('\n', ' ')
    note(L, 'D35 réglage en clics dans le bon sens après rotation', 'vers la gauche' in texte and 'vers le haut' in texte and 'haut de la cible' in texte, f'groupement vrai à droite et en bas : attendu dérive vers la gauche, hausse vers le haut ; affiché « {texte[:260]} »')
    s.cap('H_D35_resultat_apres_quart_de_tour', pleine=True)
    # autres sens : 2 et 3 quarts de tour ; 4 quarts = retour au départ
    for nom2, k in (('tournee_tete_en_bas', 2), ('tournee_haut_a_droite', 3)):
        p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir'); s.donner(PH + nom2 + '.png'); d0 = s.photo()
        for _ in range(k): p.tap('#btn-photo-tourner'); p.wait_for_timeout(200)
        ek = s.photo(); ak = justesse(ek, nom2, 1.5)
        note(L, f'D35 {nom2} : {k} quarts de tour', ak[0] == ak[1] and ak[2] == 0 and ek.get('quarts') == k, f'{ak[0]} sur {ak[1]} à leur vraie place, écart maximal {ak[3]:.2f} mm')
        for _ in range(4 - k): p.tap('#btn-photo-tourner'); p.wait_for_timeout(200)
        e4q = s.photo(); ecart = max(math.hypot(a['xMm'] - b['xMm'], a['yMm'] - b['yMm']) for a, b in zip(d0['impacts'], e4q['impacts']))
        note(L, f'D35 {nom2} : 4 quarts de tour ramènent au départ', e4q.get('quarts') == 0 and len(e4q['impacts']) == len(d0['impacts']) and ecart < 1e-6, f'écart maximal avec le départ {ecart:.6f} mm')
        p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    # un quart de tour seul : « Annuler » reste inactif
    s.donner(PH + 'tournee_haut_a_gauche.png'); p.tap('#btn-photo-tourner'); p.wait_for_timeout(200)
    note(L, 'D35 un quart de tour seul peut-il être annulé ?', 'info', f"« Annuler le dernier geste » inactif : {p.get_attribute('#btn-photo-annuler', 'aria-disabled') == 'true'} ; pour revenir, il faut 3 autres quarts de tour")
    # vue large + rotation, puis retour arrière et retour du navigateur
    p.tap('#btn-photo-vue'); p.tap('#btn-photo-tourner'); p.wait_for_timeout(200); ev = s.photo()
    p.go_back(); p.wait_for_timeout(400); p.go_forward(); p.wait_for_timeout(400); er = s.photo()
    note(L, 'D35 rotation en vue large, puis retour arrière et retour du navigateur', ev['vue']['large'] and ev.get('quarts') == 2 and er is not None and er.get('quarts') == 2 and len(p.query_selector_all('#photo-marques .marque')) == len(er['impacts']), f"quarts = {ev.get('quarts')} puis {er.get('quarts') if er else None} après retour")
    for w, h in ((320, 568),):
        p.set_viewport_size({'width': w, 'height': h}); p.wait_for_timeout(200)
        coupe = p.evaluate("[...document.querySelectorAll('.photo-outils button')].filter((b) => b.scrollWidth > b.clientWidth + 1).map((b) => b.textContent)")
        note(L, f'D35 les trois boutons sous la photo à {w} × {h}', not s.deborde() and not coupe, f'débordement : {s.deborde()} ; libellés coupés : {coupe}')
    note(L, 'D35 console', not s.logs and not s.dehors, str(s.logs[:3])); s.fermer()

def d36(pw):
    for cible, nom, quoi in (('c50', 'autre_pistolet10', 'photo d\'une cible pistolet 10 m, C50 choisie'), ('c50', 'autre_carabine50', 'photo d\'une cible carabine 50 m, C50 choisie'), ('c50', 'autre_carabine300', 'photo d\'une cible carabine 300 m, C50 choisie'),
                             ('pistolet-10m', 'face_nette', 'photo d\'une C50, pistolet 10 m choisie'), ('carabine-50m', 'face_nette', 'photo d\'une C50, carabine 50 m choisie'), ('carabine-300m', 'face_nette', 'photo d\'une C50, carabine 300 m choisie')):
        s = session(pw, cible); p = s.page; r = s.donner(PH + nom + '.png')
        if r[0] == 'refus': note(L, f'D36 {quoi}', True, f'refusée : « {r[1]} »'); s.fermer(); continue
        e = s.photo(); rappel = p.inner_text('#photo-cible') if p.query_selector('#photo-cible') else ''
        trop = p.inner_text('#photo-trop') if p.query_selector('#photo-trop') else None
        colle = 'ne collent pas' in p.inner_text('#appli')
        prevenu = bool(trop) or colle
        note(L, f'D36 {quoi}', prevenu and modele(cible)['nom'] in rappel, f"rappel : « {rappel[:70]}… » ; alerte « beaucoup de marques » : {'oui' if trop else 'non'} ; « les anneaux lus ne collent pas » : {'oui' if colle else 'non'} ; redressée {e['redresse']} ; {len(e['impacts'])} impacts proposés" + ('' if prevenu else ' ; RIEN ne prévient : reste non détecté'))
        if nom == 'autre_pistolet10': s.cap('H_D36_autre_cible')
        s.fermer()

def d37(pw):
    s = session(pw)
    for nom, trou, calibre in (('pastille_seule', None, None), ('pastille_trou_dedans', (6, -4), None), ('pastille_trou_au_centre', (0, 0), None), ('pastille_trou_56_dedans', (-5, 5), None), ('pastille_trou_56_dedans', (-5, 5), '5.6'), ('pastille_10mm_hors_noir', None, None)):
        r = s.donner(PH + nom + '.png')
        if r[0] == 'refus': note(L, f'D37 {nom}', False, f'refus : « {r[1]} »'); continue
        if calibre: s.page.select_option('#photo-calibre', calibre); s.page.wait_for_timeout(300)
        e = s.photo(); pa = V[nom]['pastille']; hors = [q for q in V[nom]['impacts'] if not q.get('dansPastille')]
        paires, seuls = apparier(e['impacts'], hors, 4.5)
        dans = [m for m in e['impacts'] if math.hypot(m['xMm'] - pa['x'], m['yMm'] - pa['y']) <= pa['rayon'] + 2]
        if trou is None:
            note(L, f'D37 {nom} : le point central n\'est plus proposé', len(dans) == 0 and len(paires) == len(hors), f"{len(dans)} impact(s) dans la pastille ; {len(paires)} trous retrouvés sur {len(hors)} autour ; pastille vue par l'appli : {e['infos'].get('pastille')}, {e['infos'].get('pastilleMm')} mm")
        else:
            d = proche(dans, trou[0], trou[1])
            note(L, f"D37 {nom}{' (taille ' + calibre + ' indiquée)' if calibre else ''} : un vrai trou dans la pastille est proposé", len(dans) == 1 and d < 2, f"{len(dans)} impact(s) dans la pastille : {[(round(m['xMm'], 1), round(m['yMm'], 1), 'à vérifier' if m['doute'] else 'sans réserve') for m in dans]} ; trou vrai en {trou}, écart {d if d < 900 else float('nan'):.2f} mm ; {len(paires)} sur {len(hors)} autour")
        autre(s)
    note(L, 'D37 console', not s.logs, str(s.logs[:3])); s.fermer()

def d38(pw):
    s = session(pw); p = s.page
    # taille non indiquée : score au centre du trou
    s.donner(PH + 'pastille_seule.png'); imp = s.photo()['impacts']; p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); r0 = s.resultat(); s0 = score(imp, C50, 0)
    note(L, 'D38 taille « Je ne sais pas », aucune arme : score au centre du trou', nombre(r0['score']) == s0[0] and 'centre du trou' in (r0['mouches'] or ''), f"affiché {r0['score']} « {r0['mouches']} » ; recalculé {s0[0]}")
    # taille 9 mm choisie : sert au score
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir'); s.donner(PH + 'pastille_seule.png'); p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300); imp = s.photo()['impacts']
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); r9 = s.resultat(); s9 = score(imp, C50, 9); s0 = score(imp, C50, 0)
    note(L, 'D38 taille 9 mm choisie sur l\'écran photo, aucune arme : le score compte au bord du trou', nombre(r9['score']) == s9[0] and s9[0] != s0[0] and 'centre du trou' not in (r9['mouches'] or ''), f"affiché {r9['score']} « {r9['mouches']} » ; recalculé {s9[0]} avec 9 mm, {s0[0]} au centre du trou")
    p.reload(); p.wait_for_selector('#val-impacts'); rr = s.resultat()
    p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]'); lignes = [x.inner_text().replace('\n', ' ') for x in p.query_selector_all('[data-serie]')]
    note(L, 'D38 même score après rechargement et dans la liste', rr['score'] == r9['score'] and any(f'{s9[0]} points' in l for l in lignes), f"détail {rr['score']} ; liste : {lignes}")
    # puis l'arme est indiquée avec un autre calibre : elle l'emporte
    p.query_selector_all('[data-serie]')[0].tap(); p.wait_for_selector('#val-impacts')
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '25'); p.select_option('#arme-calibre', '5.6'); p.tap('[data-action="garder"]'); p.wait_for_selector('#arme-serie'); p.wait_for_timeout(300)
    ra = s.resultat(); s56 = score(imp, C50, 5.6)
    note(L, 'D38 arme indiquée ensuite (5,6 mm) : son calibre l\'emporte', nombre(ra['score']) == s56[0], f"affiché {ra['score']} ; recalculé {s56[0]} avec 5,6 mm ({s9[0]} avec 9 mm) ; « {ra['calcule']} »")
    # cible minuscule
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir')
    for nom in ('minuscule', 'petite_60px'):
        r = s.donner(PH + nom + '.png')
        if r[0] == 'refus': note(L, f'D38 cible {nom} : le message parle de la taille', 'grande' in r[1] or 'près' in r[1] or 'petite' in r[1], f'« {r[1]} »')
        else:
            e = s.photo(); note(L, f'D38 cible {nom}', 'info', f"acceptée : redressée {e['redresse']}, {len(e['impacts'])} impacts (cible neuve)"); autre(s)
    note(L, 'D38 console', not s.logs, str(s.logs[:3])); s.fermer()

def regression(pw):
    s = session(pw); p = s.page; nom = 'biais_normal_56'
    r = s.donner(PH + nom + '.png'); e = s.photo(); a = justesse(e, nom, 3)
    imp = e['impacts']; p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); res = s.resultat(); g = groupement(imp); sc = score(imp, C50, 0)
    note(L, 'NR1 photo de biais normale jusqu\'au résultat', a[0] == a[1] and a[2] == 0 and a[3] < 1.5 and e['redresse'] and res['impacts'] == str(len(imp)) and abs(nombre(res['groupement']) - g) <= 0.55 and nombre(res['score']) == sc[0], f"{a[0]} trous sur {a[1]}, {a[2]} en trop, écart maximal {a[3]:.2f} mm, en {r[1]:.1f} s ; résultat {res['groupement']} (recalculé {g:.1f}), {res['score']} (recalculé {sc[0]})")
    p.tap('nav.onglets a[href="#/tir"]'); p.wait_for_selector('#btn-essai'); s.essai_pret(); s.tirer(3); t = s.etat()['tir']
    ec = [min(math.hypot(m['xMm'] - v['xMm'], m['yMm'] - v['yMm']) for v in t['verite']) for m in t['impacts']]
    p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); res = s.resultat(); g = groupement(t['impacts']); sc = score(t['impacts'], C50, 0)
    note(L, 'NR2 tir en direct sans caméra, 3 tirs, résultat', res['impacts'] == '3' and max(ec) < 2 and abs(nombre(res['groupement']) - g) <= 0.55 and nombre(res['score']) == sc[0] and res['simule'] is not None and p.query_selector('#sens-photo') is None, f"écart maximal {max(ec):.2f} mm ; {res['groupement']} (recalculé {g:.1f}), {res['score']} (recalculé {sc[0]}) ; bandeau simulé présent ; pas de mention « photo » sous le réglage")
    p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]')
    note(L, 'NR3 les deux séries dans Progression, console sans erreur', len(p.query_selector_all('[data-serie]')) == 2 and not s.logs and not s.dehors, f"{len(p.query_selector_all('[data-serie]'))} séries ; console {s.logs[:3]} ; hors appli {s.dehors[:2]}")
    s.fermer()

with sync_playwright() as pw:
    for nom in sys.argv[1:]: tenter(f'partie « {nom} »', lambda: globals()[nom](pw))
sauver('lot_h_resultats_' + '_'.join(sys.argv[1:]) + '.json')
