# Lot A : justesse de l'analyse d'une photo, sur MES photos de synthèse à vérité connue.
import traceback
from outils import *

L = 'A'
C50 = modele('c50')
GENRES = ('clair', 'brun', 'brunClair', 'sombre', 'amas')

def mesurer(e, v):
    trou = v['trouMm']; tol = max(3.0, trou / 2)
    visibles = [q for q in v['impacts'] if q['genre'] != 'invisible']
    invisibles = [q for q in v['impacts'] if q['genre'] == 'invisible']
    paires, seuls = apparier(e['impacts'], visibles, tol)
    d = [x[1] for x in paires.values()]
    par_genre = {g: f"{sum(1 for j in paires if visibles[j]['genre'] == g)}/{sum(1 for q in visibles if q['genre'] == g)}" for g in GENRES if any(q['genre'] == g for q in visibles)}
    sur_invisible = [i for i in seuls if any(math.hypot(e['impacts'][i]['xMm'] - q['x'], e['impacts'][i]['yMm'] - q['y']) <= tol for q in invisibles)]
    pa = v.get('pastille')
    sur_pastille = [i for i in seuls if pa and math.hypot(e['impacts'][i]['xMm'] - pa.get('x', 0), e['impacts'][i]['yMm'] - pa.get('y', 0)) <= pa['rayon'] + trou / 2]
    inventes = [i for i in seuls if i not in sur_invisible and i not in sur_pastille]
    return dict(proposes=len(e['impacts']), doutes=sum(1 for m in e['impacts'] if m['doute']), visibles=len(visibles), retrouves=len(paires), par_genre=par_genre,
                ecart_max=round(max(d), 2) if d else None, ecart_moyen=round(sum(d) / len(d), 2) if d else None,
                inventes=len(inventes), inventes_ou=[(round(e['impacts'][i]['xMm'], 1), round(e['impacts'][i]['yMm'], 1), e['impacts'][i]['doute']) for i in inventes],
                sur_pastille=len(sur_pastille), sur_invisible=len(sur_invisible), trouMm_appli=e['trouMm'], redresse=e['redresse'],
                manques=[(q['x'], q['y'], q['genre']) for j, q in enumerate(visibles) if j not in paires],
                doutes_justes=sum(1 for j, (i, _) in paires.items() if e['impacts'][i]['doute']))

def une(pw, nom, fichier, capture=False):
    v = VERITE[nom]
    s = S(pw); s.ouvrir(); s.choisir('c50')
    s.page.tap('#btn-photo'); s.page.wait_for_selector('#btn-photo-choisir')
    r = s.donner(PHOTOS + fichier)
    if r[0] != 'correction':
        note(L, f'{fichier} : cible trouvée', False, f'refus après {r[2]:.1f} s : « {r[1]} »'); s.fermer(); return
    note(L, f'{fichier} : cible trouvée', True, f'écran de correction en {r[1]:.1f} s')
    e = s.photo()
    note(L, f'{fichier} : photo redressée', e['redresse'] is True, f"redresse = {e['redresse']}")
    m0 = mesurer(e, v)
    ok0 = m0['retrouves'] == m0['visibles'] and m0['inventes'] == 0 and m0['sur_pastille'] == 0
    note(L, f'{fichier} : proposition, taille des trous non indiquée', ok0, json.dumps(m0, ensure_ascii=False))
    note(L, f'{fichier} : écart à la vérité < 1,5 mm (taille non indiquée)', (m0['ecart_max'] or 99) < 1.5, f"écart maximal {m0['ecart_max']} mm, moyen {m0['ecart_moyen']} mm sur {m0['retrouves']} trous retrouvés")
    # Taille réelle des trous indiquée
    s.page.select_option('#photo-calibre', str(v['trouMm'])); s.page.wait_for_timeout(400)
    e1 = s.photo(); m1 = mesurer(e1, v)
    ok1 = m1['retrouves'] == m1['visibles'] and m1['inventes'] == 0 and m1['sur_pastille'] == 0
    note(L, f"{fichier} : proposition, taille indiquée ({v['trouMm']} mm)", ok1, json.dumps(m1, ensure_ascii=False))
    note(L, f"{fichier} : écart à la vérité < 1,5 mm (taille indiquée)", (m1['ecart_max'] or 99) < 1.5, f"écart maximal {m1['ecart_max']} mm, moyen {m1['ecart_moyen']} mm")
    if capture: s.cap('A1_correction_photo_de_synthese')
    # Valider tel quel, puis comparer le résultat à MON recalcul sur les impacts validés
    imp = e1['impacts']; n = len(imp)
    s.page.tap('#btn-photo-valider'); s.page.wait_for_selector('#val-impacts')
    res = s.resultat()
    g = groupement(imp); sc, mo = score(imp, C50, 0); dr, ha = centre(imp)
    lu_g = nombre(res['groupement']) if res['groupement'] else None
    lu_s = nombre(res['score']) if res['score'] else None
    ok = res['impacts'] == str(n) and lu_g is not None and abs(lu_g - g) <= 0.55 and lu_s == sc
    mouches_lues = nombre(res['mouches']) if res['mouches'] and 'mouche' in res['mouches'] else 0
    ok = ok and mouches_lues == mo
    note(L, f'{fichier} : résultat = mon recalcul', ok, f"affiché : {res['impacts']} impacts, groupement {res['groupement']}, score {res['score']}, « {res['mouches']} », centre « {res['ecart']} » ; recalculé : {n} impacts, groupement {g:.2f} mm, score {sc} sur {10 * n}, {mo} mouche(s), centre {dr:+.1f} mm à droite, {ha:+.1f} mm en haut")
    # Écart du résultat à la vérité (trous visibles)
    vis = [{'xMm': q['x'], 'yMm': q['y']} for q in v['impacts'] if q['genre'] != 'invisible']
    gv = groupement(vis); sv, mv = score(vis, C50, 0)
    note(L, f'{fichier} : résultat comparé à la vérité (sans retouche)', 'info', f"groupement vrai des {len(vis)} trous visibles {gv:.1f} mm, affiché {res['groupement']} ; score vrai au centre du trou {sv}, affiché {res['score']}")
    # Photo gardée, montrée dans le résultat et dans Progression
    try:
        s.page.wait_for_function("document.querySelector('#photo-serie img') && document.querySelector('#photo-serie img').naturalWidth > 100", timeout=6000)
        marques = len(s.page.query_selector_all('#photo-serie .marque'))
        texte = s.page.inner_text('main') if s.page.query_selector('main') else s.page.inner_text('body')
        note(L, f'{fichier} : photo gardée et montrée dans le résultat', marques == n and "d'après une photo" in texte and not res['simule'], f"{marques} marques pour {n} impacts ; mention « d'après une photo » : {'oui' if chr(39) + 'après une photo' in texte else 'non'} ; bandeau tir simulé : {res['simule']}")
    except Exception as ex:
        note(L, f'{fichier} : photo gardée et montrée dans le résultat', False, str(ex)[:200])
    if capture: s.cap('A2_resultat_photo_de_synthese', pleine=True)
    s.page.reload(); s.page.wait_for_selector('#val-impacts')
    res2 = s.resultat()
    s.page.evaluate("location.hash = '#/progression'"); s.page.wait_for_selector('[data-serie]')
    ligne = s.page.inner_text('[data-serie]').replace('\n', ' ')
    s.page.tap('[data-serie]'); s.page.wait_for_selector('#val-impacts')
    res3 = s.resultat()
    img = s.page.evaluate("(() => { const i = document.querySelector('#photo-serie img'); return i ? new Promise(ok => { if (i.complete) ok(i.naturalWidth); else { i.onload = () => ok(i.naturalWidth); i.onerror = () => ok(0); } }) : 0; })()")
    memes = all(res[k] == res2[k] == res3[k] for k in ('groupement', 'impacts', 'score', 'ecart'))
    note(L, f'{fichier} : série retrouvée dans Progression après rechargement', memes and 'Photo' in ligne and img > 100, f"ligne « {ligne[:90]} » ; mêmes valeurs : {memes} ; photo de {img} px de large")
    note(L, f'{fichier} : console', not s.logs and not s.dehors, f'console : {s.logs[:3]} ; requêtes hors appli : {s.dehors[:3]}')
    s.fermer()

with sync_playwright() as pw:
    for nom, fichier, cap in (('a1_biais_gauche_56', 'a1_biais_gauche_56.png', True), ('a2_biais_droit_9', 'a2_biais_droit_9.png', False), ('a2_biais_droit_9', 'a2_biais_droit_9_jpeg.jpg', False),
                              ('a3_bas_cisaille_9', 'a3_bas_cisaille_9.png', False), ('a4_paysage_56', 'a4_paysage_56.png', False)):
        try: une(pw, nom, fichier, cap)
        except Exception as ex:
            note(L, f'{fichier} : parcours', False, 'exception du script : ' + traceback.format_exc()[-500:])
sauver('lot_a_resultats.json')
