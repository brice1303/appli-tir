# Lot B : gestes et états de l'écran « Analyser une photo ».
import traceback
from outils import *

L = 'B'
A1 = PHOTOS + 'a1_biais_gauche_56.png'
V1 = VERITE['a1_biais_gauche_56']
OBL = json.load(open(DOSSIER + 'verite_obliques.json'))
cle = lambda imp: sorted((round(m['xMm'], 2), round(m['yMm'], 2)) for m in imp)
proche = lambda imp, x, y: min((math.hypot(m['xMm'] - x, m['yMm'] - y) for m in imp), default=999)

def tenter(code, f):
    try: f()
    except Exception:
        note(L, code, False, 'exception du script : ' + traceback.format_exc()[-600:].replace('\n', ' | '))

def session(pw, cible='c50', **kw):
    s = S(pw, **kw); s.ouvrir(); s.choisir(cible); return s

def gestes(pw):
    s = session(pw); p = s.page
    p.tap('#btn-photo'); p.wait_for_selector('#btn-photo-choisir')
    s.donner(A1); p.select_option('#photo-calibre', '5.6'); p.wait_for_timeout(300)
    e0 = s.photo(); n = len(e0['impacts']); depart = cle(e0['impacts'])
    note(L, 'B01 « Annuler » inactif avant tout geste', p.get_attribute('#btn-photo-annuler', 'aria-disabled') == 'true', f'{n} impacts proposés')
    # retrait
    s.toucher_mm(52, 12); e = s.photo()
    note(L, 'B02 toucher un rond le retire', len(e['impacts']) == n - 1 and proche(e['impacts'], 52, 12) > 4, f"{len(e['impacts'])} impacts, le plus proche de (52 ; 12) à {proche(e['impacts'], 52, 12):.1f} mm ; bouton « {p.inner_text('#btn-photo-valider')} »")
    # trois retraits de suite puis trois annulations
    s.toucher_mm(-30, -22); s.toucher_mm(18, -41); e = s.photo()
    ok3 = len(e['impacts']) == n - 3
    for _ in range(3): p.tap('#btn-photo-annuler'); p.wait_for_timeout(80)
    e = s.photo()
    note(L, 'B03 trois retraits puis trois annulations de suite', ok3 and cle(e['impacts']) == depart and [round(m['xMm'], 2) for m in e['impacts']] == [round(m['xMm'], 2) for m in e0['impacts']] and p.get_attribute('#btn-photo-annuler', 'aria-disabled') == 'true',
         f"après 3 retraits : {n - 3 if ok3 else '?'} ; après 3 annulations : {len(e['impacts'])} impacts, mêmes positions et même ordre qu'au départ : {cle(e['impacts']) == depart} ; « Annuler » de nouveau inactif : {p.get_attribute('#btn-photo-annuler', 'aria-disabled')}")
    # une annulation de trop
    p.tap('#btn-photo-annuler', force=True); p.wait_for_timeout(80)
    note(L, 'B04 annuler quand il n\'y a plus rien à annuler', cle(s.photo()['impacts']) == depart, 'aucun effet')
    # ajout ramené : retirer puis toucher à 2,5 mm du trou
    s.toucher_mm(52, 12); s.toucher_mm(54, 13.5); e = s.photo()
    d = proche(e['impacts'], 52, 12)
    note(L, 'B05 ajout ramené sur le trou voisin', len(e['impacts']) == n and d < 1 and e['impacts'][-1]['origine'] == 'manuel', f'toucher à 2,5 mm du centre du trou : impact posé à {d:.2f} mm du vrai centre, origine {e["impacts"][-1]["origine"]}')
    # ajout libre sur le trou noir sur noir (invisible pour l'appli)
    s.toucher_mm(-45, -60); e = s.photo(); d = proche(e['impacts'], -45, -60)
    note(L, 'B06 ajout libre là où l\'appli ne voit pas de trou', len(e['impacts']) == n + 1 and d < 1.5, f'impact posé à {d:.2f} mm du point touché ; {len(e["impacts"])} impacts')
    # suite mêlée : retrait, ajout libre, retrait de l'ajout, puis tout annuler
    avant = cle(e['impacts']); h0 = len(e['impacts'])
    s.toucher_mm(8, 70); s.toucher_mm(-80, 60); s.toucher_mm(-80, 60); s.toucher_mm(-61, 38)
    e = s.photo(); milieu = len(e['impacts'])
    for _ in range(4): p.tap('#btn-photo-annuler'); p.wait_for_timeout(80)
    e = s.photo()
    note(L, 'B07 suite mêlée (retrait, ajout, retrait de l\'ajout, retrait) puis 4 annulations', cle(e['impacts']) == avant, f'{h0} impacts avant, {milieu} au milieu, {len(e["impacts"])} après ; mêmes positions : {cle(e["impacts"]) == avant}')
    # vue large
    p.tap('#btn-photo-vue'); p.wait_for_timeout(150); e = s.photo()
    marques = len(p.query_selector_all('#photo-marques .marque'))
    okv = e['vue']['large'] and p.inner_text('#btn-photo-vue') == 'Voir de près' and marques == len(e['impacts'])
    s.toucher_mm(-120, 60); e2 = s.photo()      # retrait d'un trou hors du noir, en vue large
    s.toucher_mm(-120, 60); e3 = s.photo()      # remis, ramené
    note(L, 'B08 « Voir toute la cible » : toutes les marques, retrait et ajout en vue large', okv and len(e2['impacts']) == len(e['impacts']) - 1 and len(e3['impacts']) == len(e['impacts']) and proche(e3['impacts'], -120, 60) < 1.5,
         f"demi-vue {e['vue']['demi']:.0f} mm, {marques} marques pour {len(e['impacts'])} impacts ; retrait en vue large : {len(e2['impacts'])} ; remis à {proche(e3['impacts'], -120, 60):.2f} mm")
    p.tap('#btn-photo-vue'); p.wait_for_timeout(100)
    note(L, 'B09 retour à la vue de près', not s.photo()['vue']['large'] and 'hors de cette vue' in p.inner_text('#photo-resume'), f"« {p.inner_text('#photo-resume')[:160]} »")
    # retour arrière du navigateur en cours de correction, puis retour
    avant = cle(s.photo()['impacts']); hist = p.get_attribute('#btn-photo-annuler', 'aria-disabled')
    p.go_back(); p.wait_for_timeout(500); r1 = s.etat()['route']; ph1 = s.photo()
    p.go_forward(); p.wait_for_timeout(500); r2 = s.etat()['route']; ph2 = s.photo()
    garde = ph2 is not None and cle(ph2['impacts']) == avant and p.query_selector('#photo-toile') is not None
    note(L, 'B10 retour arrière du navigateur en cours de correction, puis retour', garde, f"retour arrière : route {r1}, travail {'gardé' if ph1 else 'perdu'} ; retour avant : route {r2}, écran de correction {'présent' if p.query_selector('#photo-toile') else 'absent'}, retouches {'gardées' if garde else 'PERDUES'} ; « Annuler » encore possible : {p.get_attribute('#btn-photo-annuler', 'aria-disabled') != 'true' if p.query_selector('#btn-photo-annuler') else '—'} (avant : {hist != 'true'})")
    # taille des trous
    if not p.query_selector('#photo-toile'): s.donner(A1)
    p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300); e = s.photo()
    note(L, 'B11 changer la taille des trous refait la proposition et efface les retouches', e['calibreMm'] == 9 and all(m['origine'] == 'detecte' for m in e['impacts']) and p.get_attribute('#btn-photo-annuler', 'aria-disabled') == 'true',
         f"calibre 9 : {len(e['impacts'])} impacts proposés (14 trous de 5,6 mm visibles), tous d'origine « detecte » ; « Annuler » inactif ; avertissement à l'écran : « {p.inner_text('.champ .muet')} »")
    p.select_option('#photo-calibre', '0'); p.wait_for_timeout(300); e = s.photo()
    note(L, 'B12 revenir à « Je ne sais pas »', e['calibreMm'] == 0 and len(e['impacts']) >= 13, f"{len(e['impacts'])} impacts, taille estimée {e['trouMm']} mm")
    # rechargement en cours de correction
    s.toucher_mm(52, 12); s.toucher_mm(-45, -60)
    dialogues = []; p.on('dialog', lambda d: (dialogues.append(d.message), d.accept()))
    p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_timeout(600)
    e = s.etat(); texte = p.inner_text('#appli')[:200].replace('\n', ' ')
    note(L, 'B13 rechargement de la page en cours de correction : que devient le travail ?', 'info', f"route {e['route']}, travail en cours : {'gardé' if e['photo'] else 'PERDU, sans avertissement' + ('' if not dialogues else ' (dialogue : ' + str(dialogues) + ')')} ; écran : « {texte[:120]} » ; rien dans Progression (voir B14)")
    p.evaluate("location.hash = '#/progression'"); p.wait_for_timeout(400)
    note(L, 'B14 après ce rechargement, aucune série fantôme', len(p.query_selector_all('[data-serie]')) == 0, f"{len(p.query_selector_all('[data-serie]'))} série(s) dans Progression")
    # autre photo
    s.donner(A1); p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    note(L, 'B15 « Choisir une autre photo » repart de zéro', s.photo() is None, 'écran de choix, plus de travail en cours')
    # valider deux fois très vite
    s.donner(A1); n = len(s.photo()['impacts'])
    p.evaluate("(() => { const b = document.querySelector('#btn-photo-valider'); b.click(); b.click(); b.click(); })()")
    p.wait_for_selector('#val-impacts'); p.wait_for_timeout(500)
    p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]')
    k = len(p.query_selector_all('[data-serie]'))
    note(L, 'B16 valider trois fois dans le même instant', k == 1, f'{k} série(s) gardée(s) pour une validation ({n} impacts)')
    s.donner(A1); r = p.eval_on_selector('#btn-photo-valider', 'e => { e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
    p.touchscreen.tap(*r); p.touchscreen.tap(*r); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(500)
    p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]'); k = len(p.query_selector_all('[data-serie]'))
    note(L, 'B17 double toucher rapide sur « Valider »', k == 2, f'{k} séries après la deuxième photo validée (2 attendues)')
    note(L, 'B18 console pendant les gestes', not s.logs and not s.dehors, f'{s.logs[:4]} ; hors appli : {s.dehors[:2]}')
    s.fermer()

def clavier(pw):
    s = session(pw); p = s.page
    # Depuis l'accueil, au clavier : aller sur « Analyser une photo »
    def aller_sur(sel, maxi=60):
        for i in range(maxi):
            if p.evaluate(f"document.activeElement && document.activeElement.matches({json.dumps(sel)})"): return i
            p.keyboard.press('Tab')
        return None
    a = aller_sur('#btn-photo'); p.keyboard.press('Enter'); p.wait_for_selector('#btn-photo-choisir')
    b = aller_sur('#btn-photo-choisir')
    choix = []
    try:
        with p.expect_file_chooser(timeout=3000) as fc: p.keyboard.press('Enter')
        fc.value.set_files(A1); choix.append('sélecteur de fichier ouvert par Entrée')
        p.wait_for_selector('#photo-toile', timeout=30000)
    except Exception as ex:
        choix.append('sélecteur NON ouvert au clavier : ' + str(ex)[:80]); s.donner(A1)
    note(L, 'B20 clavier : accueil > Analyser une photo > choisir un fichier', a is not None and b is not None and 'ouvert par' in choix[0], f'« Analyser une photo » atteint en {a} Tab, « Choisir » en {b} Tab ; {choix[0]}')
    n = len(s.photo()['impacts'])
    m = aller_sur('#photo-marques .marque', 80)
    visible = p.evaluate("(() => { const e = document.activeElement, st = getComputedStyle(e); return { contour: st.outlineStyle + ' ' + st.outlineWidth, nom: e.getAttribute('aria-label'), w: Math.round(e.getBoundingClientRect().width) }; })()") if m is not None else None
    p.keyboard.press('Enter'); p.wait_for_timeout(150); n1 = len(s.photo()['impacts'])
    foyer = p.evaluate('document.activeElement && document.activeElement.id')
    p.keyboard.press('Enter'); p.wait_for_timeout(150); n2 = len(s.photo()['impacts'])
    note(L, 'B21 clavier : retirer un impact (Entrée sur un rond) puis annuler', m is not None and n1 == n - 1 and n2 == n, f"rond atteint en {m} Tab ({visible}) ; Entrée : {n} → {n1} ; le focus passe sur « {foyer} » ; Entrée : {n1} → {n2}")
    # Espace sur un rond
    aller_sur('#photo-marques .marque', 80); p.keyboard.press('Space'); p.wait_for_timeout(150)
    note(L, 'B22 clavier : Espace sur un rond le retire aussi', len(s.photo()['impacts']) == n - 1, f"{len(s.photo()['impacts'])} impacts")
    # Ajouter au clavier : la photo elle-même est-elle atteignable ?
    foc = p.evaluate("(() => { const t = document.querySelector('#photo-toile'), v = document.querySelector('#photo-vue'); return { toile: t.tabIndex, vue: v.tabIndex }; })()")
    p.focus('#photo-vue') if foc['vue'] >= 0 else None
    note(L, 'B23 clavier : ajouter un impact', False if foc['toile'] < 0 and foc['vue'] < 0 else 'info', f"la photo n'est pas atteignable au clavier (tabindex toile {foc['toile']}, zone {foc['vue']}) et aucune touche n'ajoute d'impact : AJOUTER un impact est impossible au clavier seul. Retirer, annuler, changer de vue, changer la taille, valider : possibles.")
    v = aller_sur('#btn-photo-vue', 80); p.keyboard.press('Enter'); p.wait_for_timeout(100); large = s.photo()['vue']['large']
    c = aller_sur('#photo-calibre', 80); p.keyboard.press('ArrowDown'); p.wait_for_timeout(300); cal = s.photo()['calibreMm']
    w = aller_sur('#btn-photo-valider', 80); p.keyboard.press('Enter')
    try: p.wait_for_selector('#val-impacts', timeout=5000); fin = True
    except Exception: fin = False
    note(L, 'B24 clavier : vue large, taille des trous, valider', v is not None and large and c is not None and cal > 0 and w is not None and fin, f'vue large : {large} ; taille choisie aux flèches : {cal} mm ; résultat atteint : {fin}')
    note(L, 'B25 console (clavier)', not s.logs, str(s.logs[:3]))
    s.fermer()

def fichiers(pw):
    s = session(pw); p = s.page
    attendus = {'pas_une_image.txt': 'lire ce fichier', 'faux.jpg': 'lire ce fichier', 'vide.png': 'lire ce fichier'}
    for f, morceau in attendus.items():
        r = s.donner(PHOTOS + f)
        ok = r[0] == 'refus' and morceau in r[1] and p.inner_text('#btn-photo-choisir') == 'Choisir une autre photo' and p.get_attribute('#btn-photo-choisir', 'aria-disabled') is None
        note(L, f'B30 fichier qui n\'est pas une image : {f}', ok, f'« {r[1] if r[0] == "refus" else "accepté !"} » ; bouton « {p.inner_text("#btn-photo-choisir") if p.query_selector("#btn-photo-choisir") else "?"} »')
    bruit = [l for l in s.logs]; s.logs.clear()
    note(L, 'B31 console après les fichiers refusés', 'info', f'{len(bruit)} ligne(s) : {bruit[:2]}')
    for f, quoi in (('b_gros_plan_rond_coupe.png', 'gros plan, rond noir coupé par les 4 bords'), ('b_gros_plan_tout_noir.png', 'gros plan, le noir remplit l\'image'), ('b_minuscule.png', 'cible minuscule (rond de 44 px sur 1600)')):
        r = s.donner(PHOTOS + f)
        dit = r[1] if r[0] == 'refus' else 'ACCEPTÉE : ' + json.dumps({k: s.photo()[k] for k in ('redresse', 'trouMm')}) + f", {len(s.photo()['impacts'])} impacts"
        if f == 'b_minuscule.png': ok = r[0] == 'refus' and ('près' in r[1] or 'petite' in r[1] or 'toute la cible' in r[1])
        else: ok = r[0] == 'refus' and 'de plus près' not in r[1] and ('loin' in r[1] or 'toute la cible' in r[1] or 'entier' in r[1])
        note(L, f'B32 {quoi}', ok, f'« {dit} » ({r[-1]:.1f} s)')
        if r[0] == 'refus' and f == 'b_gros_plan_tout_noir.png': s.cap('B_refus_gros_plan')
        if r[0] != 'refus': p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    # cible neuve
    r = s.donner(PHOTOS + 'b_neuve_biais.png'); e = s.photo()
    if r[0] == 'correction':
        dis = p.get_attribute('#btn-photo-valider', 'aria-disabled'); p.tap('#btn-photo-valider', force=True); p.wait_for_timeout(300)
        note(L, 'B33 cible neuve : aucun impact inventé, rien à valider', len(e['impacts']) == 0 and dis == 'true' and p.query_selector('#photo-toile') is not None, f"{len(e['impacts'])} impact(s) proposé(s) ; « Valider » inactif : {dis} ; message : « {p.inner_text('#photo-resume')[:120]} »")
        s.toucher_mm(10, 10); e = s.photo()
        note(L, 'B34 cible neuve : un impact ajouté à la main rend « Valider » actif', len(e['impacts']) == 1 and p.get_attribute('#btn-photo-valider', 'aria-disabled') is None, p.inner_text('#btn-photo-valider'))
        p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    else: note(L, 'B33 cible neuve', False, f'refusée : « {r[1]} »')
    # très grande photo
    r = s.donner(PHOTOS + 'b_grande_4000x3000.jpg', attente=90000)
    if r[0] == 'correction':
        e = s.photo(); v = VERITE['b_grande_4000x3000']; vis = [q for q in v['impacts'] if q['genre'] != 'invisible']
        paires, seuls = apparier(e['impacts'], vis, 4.5); d = [x[1] for x in paires.values()]
        note(L, 'B35 très grande photo (4000 × 3000, JPEG)', len(paires) == len(vis) and not seuls and max(d) < 1.5 and r[1] < 15, f"analysée en {r[1]:.1f} s ; redressée : {e['redresse']} ; {len(paires)} trous retrouvés sur {len(vis)}, {len(seuls)} en trop, écart maximal {max(d) if d else 0:.2f} mm")
        p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    else: note(L, 'B35 très grande photo (4000 × 3000, JPEG)', False, f'refusée : « {r[1]} »')
    # photos vraiment obliques (ovale) et tournées
    for f in ('c_oblique_19deg', 'c_oblique_30deg', 'c_tournee_5deg', 'c_tournee_90deg'):
        r = s.donner(PHOTOS + f + '.png'); v = OBL[f]
        if r[0] == 'refus':
            note(L, f'B36 photo {f}', False if 'floue' in r[1] else 'info', f'refusée : « {r[1]} ». La photo est nette (synthèse sans flou) : la cause est l\'angle de prise de vue, la consigne donnée est fausse.')
            continue
        e = s.photo(); paires, seuls = apparier(e['impacts'], v['impacts'], 12); d = [x[1] for x in paires.values()]
        g = groupement(e['impacts']); gv = groupement([{'xMm': q['x'], 'yMm': q['y']} for q in v['impacts']])
        dr, ha = centre(e['impacts']); drv, hav = centre([{'xMm': q['x'], 'yMm': q['y']} for q in v['impacts']])
        if f.startswith('c_tournee'):
            p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); res = s.resultat()
            note(L, f'B37 photo {f} : le haut de la photo est pris pour le haut de la cible', 'info', f"{len(e['impacts'])} impacts pour {len(v['impacts'])} ; groupement {g:.1f} mm (vrai {gv:.1f}) ; centre affiché « {res['ecart']} » ; centre vrai sur la cible : {drv:+.1f} mm à droite, {hav:+.1f} mm en haut. Rien à l'écran ne demande de tenir la cible à l'endroit.")
            p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir')
        else:
            note(L, f'B36 photo {f}', len(paires) == len(v['impacts']) and not seuls and max(d) < 1.5, f"redressée : {e['redresse']} ; {len(paires)} retrouvés sur {len(v['impacts'])}, {len(seuls)} en trop ; écart maximal {max(d):.2f} mm ; groupement {g:.1f} mm (vrai {gv:.1f})")
            p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    note(L, 'B38 console (fichiers et cas limites)', not s.logs and not s.dehors, str(s.logs[:4]))
    s.fermer()
    # photo d'une autre cible que celle choisie
    s = session(pw); r = s.donner(PHOTOS + 'b_autre_cible_pistolet10.png')
    if r[0] == 'refus': note(L, 'B39 photo d\'une cible pistolet 10 m alors que la C50 est choisie', True, f'refusée : « {r[1]} »')
    else:
        e = s.photo(); note(L, 'B39 photo d\'une cible pistolet 10 m alors que la C50 est choisie', False, f"ACCEPTÉE sans avertissement : redressée {e['redresse']}, {len(e['impacts'])} impacts proposés, positions calculées à l'échelle de la C50 (rond de 200 mm) alors que le rond photographié fait 59,5 mm : toutes les mesures seraient fausses d'un facteur 3,4. Texte sous la photo : « {s.page.inner_text('#appli p.muet:last-of-type')[:120]} »")
    s.fermer()
    s = session(pw, cible='pistolet-10m'); r = s.donner(PHOTOS + 'a4_paysage_56.png')
    if r[0] == 'refus': note(L, 'B40 photo d\'une C50 alors que la cible pistolet 10 m est choisie', True, f'refusée : « {r[1]} »')
    else:
        e = s.photo(); note(L, 'B40 photo d\'une C50 alors que la cible pistolet 10 m est choisie', False, f"ACCEPTÉE sans avertissement : redressée {e['redresse']}, {len(e['impacts'])} impacts proposés (10 trous visibles)")
    s.fermer()

def tailles(pw):
    for (w, h, gros) in ((320, 568, False), (390, 844, False), (844, 390, False), (320, 568, True), (390, 844, True)):
        nom = f'{w} × {h}' + (', texte à 200 %' if gros else '')
        s = S(pw, w=w, h=h); p = s.ouvrir()
        if gros: p.add_init_script("addEventListener('DOMContentLoaded', () => { const st = document.createElement('style'); st.textContent = 'html { font-size: 200% !important; }'; document.head.appendChild(st); })"); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route')
        s.choisir('c50'); d0 = s.deborde()
        p.tap('#btn-photo'); p.wait_for_selector('#btn-photo-choisir'); d1 = s.deborde()
        s.donner(A1); p.wait_for_timeout(200); d2 = s.deborde()
        m = p.evaluate("""() => { const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top + scrollY), Math.round(b.width), Math.round(b.height)]; };
          const coupe = [...document.querySelectorAll('#appli button, #appli select, #appli label')].filter((e) => e.scrollWidth > e.clientWidth + 1 && !e.classList.contains('marque')).map((e) => (e.id || e.textContent.slice(0, 20)));
          const mq = document.querySelector('#photo-marques .marque');
          return { vue: r('#photo-vue'), valider: r('#btn-photo-valider'), annuler: r('#btn-photo-annuler'), page: document.documentElement.scrollHeight, large: document.documentElement.scrollWidth, coupe, marque: mq ? Math.round(mq.getBoundingClientRect().width * 10) / 10 : null,
                   onglets: (() => { const n = document.querySelector('nav.onglets'); return n ? Math.round(n.getBoundingClientRect().height) : null; })() }; }""")
        carre = abs(m['vue'][2] - m['vue'][3]) <= 2
        entiere = m['vue'][3] <= h - (m['onglets'] or 0)
        # un geste réel à cette taille : retirer puis remettre un impact
        n = len(s.photo()['impacts']); s.toucher_mm(52, 12); n1 = len(s.photo()['impacts']); p.tap('#btn-photo-annuler'); n2 = len(s.photo()['impacts'])
        p.eval_on_selector('#btn-photo-valider', 'e => e.scrollIntoView({block: "center"})'); bv = p.eval_on_selector('#btn-photo-valider', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom]; }')
        atteint = bv[0] >= 0 and bv[1] <= w + 1 and bv[2] >= 0 and bv[3] <= h + 1
        ok = not (d0 or d1 or d2) and carre and not m['coupe'] and n1 == n - 1 and n2 == n and atteint
        note(L, f'B50 écran de correction à {nom}', ok, f"débordement en largeur : accueil {d0}, choix {d1}, correction {d2} ; photo {m['vue'][2]} × {m['vue'][3]} px (carrée : {carre}) ; visible en entier sans défiler : {entiere} ; rond de {m['marque']} px ; libellés coupés : {m['coupe']} ; retrait puis annulation au doigt : {n} → {n1} → {n2} ; « Valider » atteignable : {atteint}")
        if not entiere: note(L, f'B51 à {nom}, la photo tient-elle à l\'écran ?', 'info', f"photo de {m['vue'][3]} px de haut pour {h} px d'écran ({m['onglets']} px d'onglets) : il faut faire défiler pour voir le bas de la cible")
        if (w, h, gros) == (320, 568, True): s.cap('B_correction_320x568_texte200')
        if (w, h, gros) == (844, 390, False): s.cap('B_correction_844x390')
        p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(300)
        d3 = s.deborde(); ph = p.evaluate("(() => { const e = document.querySelector('#photo-serie'); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; })()")
        note(L, f'B52 résultat avec photo à {nom}', not d3 and ph is not None and abs(ph[0] - ph[1]) <= 2 and not s.logs, f'débordement : {d3} ; photo gardée affichée en {ph} px ; console : {s.logs[:2]}')
        s.fermer()

with sync_playwright() as pw:
    quoi = sys.argv[1:] or ['gestes', 'clavier', 'fichiers', 'tailles']
    for nom in quoi: tenter(f'B partie « {nom} »', lambda: globals()[nom](pw))
sauver('lot_b_resultats' + ('_' + '_'.join(sys.argv[1:]) if sys.argv[1:] else '') + '.json')
