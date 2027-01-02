# Lot D, bilan : compare à la vérité ce que l'appli a proposé sur mes photos de SYNTHÈSE (lot_d_etats_bruts.json).
# Hors navigateur. Pour chaque trou de la vérité : combien d'impacts proposés dessus, à quel écart des vraies balles,
# et son rang dans la liste des « doublés probables » de l'appli.
# Une photo de biais arrive un peu tournée (l'appli prend le haut de l'image pour le haut de la cible et le dit) :
# je retire d'abord cette rotation d'ensemble, estimée sur tous les trous, et je la note.
import itertools
from collections import defaultdict
from outils import *
L = 'D'
V = json.load(open(DOSSIER + 'verite_photos.json'))
E = json.load(open(DOSSIER + 'lot_d_etats_bruts.json'))


def tourner(pts, deg):
    a = math.radians(deg); c, s_ = math.cos(a), math.sin(a)
    return [dict(m, xMm=m['xMm'] * c - m['yMm'] * s_, yMm=m['xMm'] * s_ + m['yMm'] * c) for m in pts]


def rotation_d_ensemble(impacts, v):
    balles = [b for g in v['groupes'] for b in g['balles']]; borne = (1.5 * v['calibre']) ** 2
    def cout(deg): return sum(min(min((m['xMm'] - b['x']) ** 2 + (m['yMm'] - b['y']) ** 2 for b in balles), borne) for m in tourner(impacts, deg))
    return min((cout(k / 50), k / 50) for k in range(-300, 301))[1]


def rattacher(impacts, v):
    cal, par_trou, ailleurs = v['calibre'], [[] for _ in v['groupes']], []
    for i, m in enumerate(impacts):
        d, gi = min((min(math.hypot(m['xMm'] - b['x'], m['yMm'] - b['y']) for b in g['balles']), gi) for gi, g in enumerate(v['groupes']))
        (par_trou[gi] if d <= cal else ailleurs).append(i)
    return par_trou, ailleurs


def ecart_balles(impacts, indices, balles):
    if len(indices) != len(balles): return None
    return min(max(math.hypot(impacts[i]['xMm'] - b['x'], impacts[i]['yMm'] - b['y']) for i, b in zip(perm, balles)) for perm in itertools.permutations(indices))


def rang_candidat(candidats, g, cal):
    for k, c in enumerate(candidats):
        if math.hypot(c['xMm'] - g['centre'][0], c['yMm'] - g['centre'][1]) <= cal: return k
    return None


trous, photos = [], []
for nom, v in V.items():
    for mode in ('inconnue', 'indiquee'):
        e = E[nom][mode]
        angle = rotation_d_ensemble(e['impacts'], v) if e['impacts'] else 0
        imp = tourner(e['impacts'], angle)
        cand = tourner([dict(xMm=c['cx'] if c.get('cx') is not None else c['x'], yMm=c['cy'] if c.get('cy') is not None else c['y'], exces=c['exces']) for c in e['candidats']], angle)
        par_trou, ailleurs = rattacher(imp, v)
        for gi, g in enumerate(v['groupes']):
            idx = par_trou[gi]
            trous.append(dict(photo=nom, serie=v['serie'], vue=v['vue'], cal=v['calibre'], zone=v['zone'], mode=mode, type=g['type'], decalage=g['decalage'], facteur=g['facteur'], disposition=g.get('disposition'), sur_trait=g['sur_trait'],
                              balles=len(g['balles']), proposes=len(idx), doutes=sum(1 for i in idx if imp[i]['doute']), ecart=ecart_balles(imp, idx, g['balles']), rang=rang_candidat(cand, g, v['calibre'])))
        photos.append(dict(photo=nom, mode=mode, serie=v['serie'], vue=v['vue'], cal=v['calibre'], zone=v['zone'], balles=v['balles'], proposes=len(imp), ailleurs=len(ailleurs), rotation=angle, redresse=e['redresse'],
                           trou_vu=e['infos'].get('trouVuMm'), trou_habituel=e['trouMm'], candidats=len(cand), alerte_taille=e['alerte_taille'], duree=E[nom]['duree']))
json.dump(dict(trous=trous, photos=photos), open(DOSSIER + 'lot_d_mesures_par_trou.json', 'w'), ensure_ascii=False, indent=0)

T = lambda **k: [t for t in trous if all((t[a] in b if isinstance(b, (list, tuple, set)) else t[a] == b) for a, b in k.items())]
MODES = (('inconnue', 'taille « Je ne sais pas »'), ('indiquee', 'taille indiquée'))
pct = lambda a, b: f"{a} sur {b}" + (f" ({100 * a / b:.0f} %)" if b else '')


def ligne(titre, sel):
    n = len(sel); c = defaultdict(int)
    for t in sel: c[t['proposes']] += 1
    e = [t['ecart'] for t in sel if t['ecart'] is not None]
    return f"{titre:46s} {n:3d} trous | comptés 0 : {c[0]:2d} | 1 : {c[1]:3d} | 2 : {c[2]:3d} | 3 et plus : {sum(v for k, v in c.items() if k >= 3):2d} | écart quand le compte est juste : moyen {sum(e) / len(e) if e else float('nan'):.2f} mm, au plus {max(e) if e else float('nan'):.2f} mm"


print('=== Photos : généralités ===')
ph = lambda **k: [p for p in photos if all(p[a] == b for a, b in k.items())]
print('durée d\'analyse : de', min(p['duree'] for p in photos), 'à', max(p['duree'] for p in photos), 's ; redressées :', sum(1 for p in photos if p['redresse']) // 2, 'sur', len(photos) // 2)
for vue in ('face', 'biais', 'telephone'):
    r = [abs(p['rotation']) for p in ph(vue=vue, mode='indiquee')]
    print(f"  vue {vue:9s} : {len(r)} photos, rotation d'ensemble retirée : {min(r):.2f}° à {max(r):.2f}°")
for cal in (5.6, 9.0):
    for mode, _ in MODES:
        tv = [p['trou_vu'] for p in ph(cal=cal, mode=mode) if p['trou_vu']]; th = [p['trou_habituel'] for p in ph(cal=cal, mode=mode)]
        print(f"  trous de {cal:g} mm, {mode} : taille mesurée par l'appli sur les trous ronds {min(tv):.1f} à {max(tv):.1f} mm (moyenne {sum(tv) / len(tv):.2f}) ; taille retenue pour compter {min(th):.1f} à {max(th):.1f} mm")
inventes = sum(p['ailleurs'] for p in photos)
note(L, 'D01 aucun impact proposé hors d\'un trou (rotation d\'ensemble retirée), sur les 66 photos et les deux conditions', inventes == 0, f"{inventes} impact(s) proposé(s) à plus d'un calibre de toute balle, sur {sum(p['proposes'] for p in photos)} proposés")

print('\n=== Trous seuls : faux doublés ===')
for mode, nm in MODES:
    print('--', nm)
    for titre, sel in (('rond', T(mode=mode, type='rond')), ('ovale 10 %', T(mode=mode, type='ovale', facteur=1.1)), ('ovale 20 %', T(mode=mode, type='ovale', facteur=1.2)), ('ovale 30 %', T(mode=mode, type='ovale', facteur=1.3)),
                       ('agrandi 15 %', T(mode=mode, type='grand', facteur=1.15)), ('agrandi 30 %', T(mode=mode, type='grand', facteur=1.3)), ('déchiré court', T(mode=mode, type='dechire', facteur=0.35)), ('déchiré long', T(mode=mode, type='dechire', facteur=0.6))):
        print('  ', ligne(titre, sel))
for mode, nm in MODES:
    r = T(mode=mode, type='rond'); f = [t for t in r if t['proposes'] != 1]
    note(L, f"D02 trous ronds seuls, {nm} : un impact proposé par trou", not f, f"{pct(len(r) - len(f), len(r))} ; fautes : {[(t['photo'], t['proposes']) for t in f]}")
    for titre, sel, verdict in (('un peu ovales (10 % et 20 %)', T(mode=mode, type='ovale', facteur=[1.1, 1.2]), True), ('agrandis (15 % et 30 %)', T(mode=mode, type='grand'), True), ('déchirés', T(mode=mode, type='dechire'), True), ('ovales à 30 %', T(mode=mode, type='ovale', facteur=1.3), False)):
        f = [t for t in sel if t['proposes'] >= 2]; m = [t for t in sel if t['proposes'] == 0]
        detail = f"faux doublés : {pct(len(f), len(sel))} ; trous manqués : {len(m)} ; où : {sorted(set((t['photo'], t['type'], t['facteur']) for t in f))}"
        if verdict: note(L, f"D03 trous seuls {titre}, {nm} : jamais comptés pour deux", not f and not m, detail)
        else: note(L, f"D03 constat : trous seuls {titre}, {nm}", 'info', detail + ' (un ovale de 30 % a la forme d\'un doublé décalé de 30 % : je ne le compte pas en échec)')

print('\n=== Doublés : comptés pour deux ? ===')
for mode, nm in MODES:
    print('--', nm)
    for d in (0.1, 0.2, 0.3, 0.5, 0.8):
        print('  ', ligne(f"doublé décalé de {int(d * 100)} % du calibre", T(mode=mode, type='double', decalage=d)))
    for cal in (5.6, 9.0):
        for zone in ('noir', 'clair'):
            print('    ', f"{cal:g} mm sur le {zone} : " + ' ; '.join(f"{int(d * 100)} % : {sum(1 for t in T(mode=mode, type='double', decalage=d, cal=cal, zone=zone) if t['proposes'] == 2)} sur {len(T(mode=mode, type='double', decalage=d, cal=cal, zone=zone))}" for d in (0.1, 0.2, 0.3, 0.5, 0.8)))
    for vue in ('face', 'biais', 'telephone'):
        print('    ', f"vue {vue} : " + ' ; '.join(f"{int(d * 100)} % : {sum(1 for t in T(mode=mode, type='double', decalage=d, vue=vue) if t['proposes'] == 2)} sur {len(T(mode=mode, type='double', decalage=d, vue=vue))}" for d in (0.1, 0.2, 0.3, 0.5, 0.8)))
for mode, nm in MODES:
    for d, verdict in ((0.8, True), (0.5, True), (0.3, False), (0.2, False), (0.1, False)):
        sel = T(mode=mode, type='double', decalage=d); deux = [t for t in sel if t['proposes'] == 2]; autres = [t for t in sel if t['proposes'] not in (1, 2)]
        e = [t['ecart'] for t in deux]; cal_max = max((t['ecart'] / t['cal'] for t in deux), default=0)
        detail = f"comptés pour deux : {pct(len(deux), len(sel))} ; comptés pour un : {sum(1 for t in sel if t['proposes'] == 1)} ; autre compte : {[(t['photo'], t['proposes']) for t in autres]}" + (f" ; écart des deux impacts posés aux vraies balles : {sum(e) / len(e):.2f} mm en moyenne, {max(e):.2f} mm au plus ({cal_max:.2f} calibre)" if e else '')
        manques = sorted(set(t['photo'] for t in sel if t['proposes'] != 2))
        if verdict: note(L, f"D04 doublés décalés de {int(d * 100)} % (nettement décalés), {nm} : comptés pour deux", len(deux) == len(sel), detail + (f" ; manqués sur : {manques}" if manques else ''))
        else: note(L, f"D04 constat : doublés décalés de {int(d * 100)} %, {nm}", 'info', detail)
    deux = [t for t in T(mode=mode, type='double') if t['proposes'] == 2]
    pire = max(deux, key=lambda t: t['ecart'] / t['cal'])
    note(L, f"D05 position des deux impacts d'un doublé compté pour deux, {nm} : à moins de 0,3 calibre des vraies balles", pire['ecart'] <= 0.3 * pire['cal'], f"{len(deux)} doublés ; pire cas {pire['ecart']:.2f} mm pour un calibre de {pire['cal']:g} mm ({pire['photo']}, décalage {int(pire['decalage'] * 100)} %) ; tous marqués « à vérifier » : {all(t['doutes'] == 2 for t in deux)}")
    note(L, f"D05b les doublés comptés pour deux sont marqués « à vérifier », {nm}", all(t['doutes'] == 2 for t in deux), f"{sum(1 for t in deux if t['doutes'] == 2)} sur {len(deux)}")

print('\n=== Doublés comptés pour un : sont-ils dans la liste des doublés probables ? ===')
for mode, nm in MODES:
    for d in (0.1, 0.2, 0.3, 0.5, 0.8):
        sel = [t for t in T(mode=mode, type='double', decalage=d) if t['proposes'] == 1]
        if sel: print(f"  {nm}, {int(d * 100)} % : {len(sel)} comptés pour un ; dans la liste : {sum(1 for t in sel if t['rang'] is not None)} ; premier de la liste : {sum(1 for t in sel if t['rang'] == 0)}")
    leurres = [t for t in T(mode=mode, type=['rond', 'ovale', 'grand', 'dechire']) if t['proposes'] == 1 and t['rang'] is not None]
    tous = [t for t in T(mode=mode, type=['rond', 'ovale', 'grand', 'dechire']) if t['proposes'] == 1]
    par = defaultdict(lambda: [0, 0])
    for t in tous: k = (t['type'], t['facteur']); par[k][1] += 1; par[k][0] += t['rang'] is not None
    print(f"  {nm} : trous seuls présents dans la liste des doublés probables : {len(leurres)} sur {len(tous)} ; par forme : " + ' ; '.join(f"{k[0]} {k[1] or ''} : {a} sur {b}" for k, (a, b) in sorted(par.items(), key=str)))

print('\n=== Un seul doublé sur la cible, un coup de plus annoncé : le premier trou désigné est-il le bon ? ===')
for mode, nm in MODES:
    bilan = defaultdict(lambda: [0, 0, 0]); fautes = []
    for nom, v in V.items():
        if v['serie'] != 'un_double': continue
        t = next(t for t in T(photo=nom, mode=mode, type='double')); p = next(p for p in photos if p['photo'] == nom and p['mode'] == mode)
        variante = nom.rsplit('_', 1)[1]; k = (int(t['decalage'] * 100), variante)
        bilan[k][2] += 1
        if t['proposes'] == 2 and p['proposes'] == v['balles']: bilan[k][0] += 1                 # déjà compté pour deux : le compte y est
        elif t['proposes'] == 1 and t['rang'] == 0 and p['proposes'] == v['balles'] - 1: bilan[k][1] += 1   # désigné en premier
        else: fautes.append((nom, f"proposés sur le doublé : {t['proposes']}, rang {t['rang']}, impacts {p['proposes']} pour {v['balles']} balles"))
    print('--', nm)
    for k in sorted(bilan): print(f"   décalage {k[0]} %, cible {k[1]:8s} : {bilan[k][2]} photos | déjà compté pour deux : {bilan[k][0]} | désigné en premier : {bilan[k][1]} | raté : {bilan[k][2] - bilan[k][0] - bilan[k][1]}")
    for variante, verdict in (('propre', True), ('leurres', True)):
        tot = sum(b[2] for k, b in bilan.items() if k[1] == variante); bons = sum(b[0] + b[1] for k, b in bilan.items() if k[1] == variante)
        note(L, f"D06 un doublé parmi neuf trous seuls ({'tous ronds' if variante == 'propre' else 'dont un ovale de 10 %, un agrandi de 15 %, un déchiré'}), {nm} : compté pour deux, ou désigné en premier quand on annonce un coup de plus", bons == tot, f"{pct(bons, tot)} ; ratés : {[f for f in fautes if f[0].endswith(variante)]}")

print('\n=== Amas de trois trous ===')
for mode, nm in MODES:
    sel = T(mode=mode, type='amas')
    for t in sel: print(f"  {nm} : {t['photo']}, en {t['disposition']} : {t['proposes']} proposés pour 3 balles" + (f", écart au plus {t['ecart']:.2f} mm" if t['ecart'] is not None else '') + f", rang parmi les doublés probables : {t['rang']}")
    bons = [t for t in sel if t['proposes'] == 3]
    if mode == 'indiquee': note(L, f"D07 amas de trois trous, {nm} : trois impacts proposés", len(bons) == len(sel), f"{pct(len(bons), len(sel))} ; {[(t['photo'], t['disposition'], t['proposes']) for t in sel]}")
    else: note(L, f"D07 constat : amas de trois trous, {nm}", 'info', f"trois impacts proposés : {pct(len(bons), len(sel))} ; {[(t['photo'], t['disposition'], t['proposes'], 'dans la liste des doublés probables' if t['rang'] is not None else 'absent de la liste') for t in sel]}")

print('\n=== Plusieurs doublés sur la même cible ===')
for mode, nm in MODES:
    for serie, d in (('trois_doubles', 50), ('trois_discrets', 20)):
        for p in [p for p in photos if p['serie'] == serie and p['mode'] == mode]:
            dd = T(photo=p['photo'], mode=mode, type='double'); rr = T(photo=p['photo'], mode=mode, type='rond')
            print(f"  {nm} : {p['photo']} (3 doublés à {d} %, 7 trous seuls) : {p['proposes']} impacts pour {p['balles']} balles ; doublés comptés pour deux : {sum(1 for t in dd if t['proposes'] == 2)} sur 3 ; rangs des doublés dans la liste : {[t['rang'] for t in dd]} ; trous seuls dans la liste : {sum(1 for t in rr if t['rang'] is not None)} ; candidats : {p['candidats']}")
    sel = [t for t in T(mode=mode, serie='trois_doubles', type='double')]
    note(L, f"D08 trois doublés à 50 % sur la même cible, {nm} : tous comptés pour deux, aucun trou seul compté pour deux", all(t['proposes'] == 2 for t in sel) and all(t['proposes'] == 1 for t in T(mode=mode, serie='trois_doubles', type='rond')), f"{sum(1 for t in sel if t['proposes'] == 2)} sur {len(sel)}")
    sel = T(mode=mode, serie='trois_discrets', type='double')
    ok = all((t['proposes'] == 2) or (t['proposes'] == 1 and t['rang'] is not None and t['rang'] < 3) for t in sel)
    note(L, f"D09 trois doublés à 20 % sur la même cible, {nm} : les trois premiers trous désignés sont les trois doublés", ok, f"rangs : {[(t['photo'], t['proposes'], t['rang']) for t in sel]}")

print('\n=== Vues : de face, de biais, cadrage téléphone (doublés du 1er tirage, taille indiquée) ===')
for vue in ('face', 'biais', 'telephone'):
    sel = [t for t in T(mode='indiquee', vue=vue) if t['ecart'] is not None]
    if sel: print(f"  vue {vue:9s} : {len(sel)} trous au compte juste, écart moyen {sum(t['ecart'] for t in sel) / len(sel):.2f} mm, au plus {max(t['ecart'] for t in sel):.2f} mm")
for vue in ('biais', 'telephone'):
    noms = sorted(set(t['photo'] for t in T(vue=vue)))
    diff = []
    for nom in noms:
        ref = nom.replace('_biais', '').replace('_tel', '')
        for mode, _ in MODES:
            a = [t['proposes'] for t in T(photo=nom, mode=mode)]; b = [t['proposes'] for t in T(photo=ref, mode=mode)]
            if a != b: diff.append((nom, mode, f"comptes par trou {a} contre {b} de face"))
    sel = [t for t in T(vue=vue) if t['ecart'] is not None]; pire = max(sel, key=lambda t: t['ecart'])
    note(L, f"D10 constat : mêmes cibles vues {'de biais (12° et 7°)' if vue == 'biais' else 'au cadrage téléphone (3024 x 4032, ramenée à 1600 par l’appli)'} : mêmes comptes que de face ?", 'info', f"{len(noms)} photos ; comptes différents : {diff or 'aucun'} ; écart au plus {pire['ecart']:.2f} mm ({pire['photo']}) une fois la rotation d'ensemble retirée")
r = [p for p in photos if p['vue'] == 'biais' and p['mode'] == 'indiquee']
note(L, 'D11 constat : rotation d\'ensemble des photos de biais', 'info', f"{min(abs(p['rotation']) for p in r):.2f}° à {max(abs(p['rotation']) for p in r):.2f}° : à 200 mm du centre, cela déplace un impact de {200 * math.radians(max(abs(p['rotation']) for p in r)):.1f} mm. Le groupement et le score n'en dépendent pas ; le sens du réglage, un peu")
sauver('lot_d_resultats_bilan.json')
