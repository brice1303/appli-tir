# SECOND PASSAGE. Ma lecture de la règle du carnet, par force brute, complétée pour les nouvelles phrases de l'appli :
# nombre de séances « à faire » pour arriver à trois, séance qui sort des douze mois avant, dépassement des douze mois sans pratique.
# Rien n'est repris du calcul de l'appli : toutes les suites de trois séances sont essayées, jour après jour.
# Mêmes conventions qu'au premier passage (regle_carnet.py) : deux mois après le 31 décembre, c'est le dernier jour de février ;
# une séance est « dans les douze mois » le jour J si elle est postérieure au même quantième un an plus tôt.
import datetime as dt, itertools, re
from regle_carnet import MOIS, jour, plus_mois, dans_les_douze_mois, assez_espacees, chaines, combien, combien_sans_fenetre, dates_ecrites

UN_JOUR = dt.timedelta(days=1)


def trois_comptent(dates, quand):
    ds = sorted(set(d for d in dates if dans_les_douze_mois(d, quand)))
    return any(assez_espacees(a, b) and assez_espacees(b, c) for a, b, c in itertools.combinations(ds, 3))


def a_faire(controlees, aujourdhui):
    """Le plus petit nombre de séances contrôlées à ajouter, à partir d'aujourd'hui, pour que trois comptent un même jour,
    et ce jour au plus tôt. Rend (nombre, jour, séances ajoutées)."""
    if trois_comptent(controlees, aujourdhui): return 0, aujourdhui, []
    jours = [aujourdhui + k * UN_JOUR for k in range(0, 500)]
    for D in jours:                                           # une seule séance de plus
        if trois_comptent(controlees + [D], D): return 1, D, [D]
    for D in jours:                                           # deux séances de plus : elles comptent toutes deux, donc à deux mois au moins
        d1 = aujourdhui
        while plus_mois(d1, 2) <= D:
            if trois_comptent(controlees + [d1, D], D): return 2, D, [d1, D]
            d1 += UN_JOUR
    d2 = plus_mois(aujourdhui, 2); d3 = plus_mois(d2, 2)
    return 3, d3, [aujourdhui, d2, d3]


def premier_jour_hors(d):
    """Premier jour où la séance du jour d a plus de douze mois (cherché jour après jour)."""
    j = d + 300 * UN_JOUR
    while dans_les_douze_mois(d, j): j += UN_JOUR
    return j


def attendu(seances, aujourdhui, pratiques=()):
    """seances : [(date, contrôlée)]. Rend ce que l'écran devrait dire, selon ma lecture."""
    controlees = [d for d, c in seances if c]
    n = combien(controlees, aujourdhui)
    fenetre = sorted(set(d for d in controlees if dans_les_douze_mois(d, aujourdhui)))
    r = dict(nombre=min(n, 3), complet=n >= 3, retenues=None, jusquau=None, prochaine=None, non_comptees=0, derniere=None, alerte=False, depasse=False, limite=None, attention=None)
    if n >= 3:
        r['retenues'] = max(chaines(controlees, aujourdhui, 3), key=lambda c: (c[0], c[1], c[2]))
        d = aujourdhui
        while trois_comptent(controlees, d + UN_JOUR): d += UN_JOUR
        r['jusquau'] = d
    else:
        r['non_comptees'] = len(fenetre) - n
        if n:
            d = fenetre[-1] + UN_JOUR
            while combien_sans_fenetre(fenetre + [d]) <= n: d += UN_JOUR
            r['prochaine'] = 'aujourdhui' if d <= aujourdhui else d
        k, fin, ajout = a_faire(controlees, aujourdhui)
        r['a_faire'], r['fin'] = k, fin
        if n and k > 3 - n:
            # Il en faut plus qu'il n'en manque : une séance comptée aujourd'hui sera sortie des douze mois le jour où trois compteront.
            r['attention'] = dict(n=k, m=3 - n, sortantes=[x for x in fenetre if not dans_les_douze_mois(x, fin)])
    jours = sorted([d for d, _ in seances if d <= aujourdhui] + [d for d in pratiques if d <= aujourdhui])
    if jours:
        r['derniere'] = jours[-1]; r['limite'] = plus_mois(jours[-1], 12)
        r['depasse'] = aujourdhui >= r['limite']
        r['alerte'] = aujourdhui >= plus_mois(jours[-1], 10) and not r['depasse']
    return r


def lu(phrases):
    """Ce que l'écran dit, lu dans les phrases du carnet (textes du second passage)."""
    r = dict(nombre=None, complet=False, retenues=None, jusquau=None, prochaine=None, non_comptees=0, derniere=None, alerte=False, depasse=False, limite=None, attention=None, inconnues=[])
    for p in phrases:
        if p.startswith('Les 3 séances contrôlées y sont'):
            d = dates_ecrites(p); r.update(nombre=3, complet=True, retenues=tuple(d[:3]), jusquau=d[3] if len(d) > 3 else None)
        elif p.startswith('Aucune séance contrôlée ne compte'): r['nombre'] = 0
        elif re.fullmatch(r'\d séances? contrôlées? compte(nt)? sur 3\.', p): r['nombre'] = int(p[0])
        elif p == "Une nouvelle séance contrôlée compterait dès aujourd'hui.": r['prochaine'] = 'aujourdhui'
        elif p.startswith('La prochaine comptera à partir du'): r['prochaine'] = dates_ecrites(p)[0]
        elif p.startswith('Attention : la séance du') or p.startswith('Attention : les séances du'):
            m = re.search(r'Il te faudra (\d) séances? de plus, et non (\d)\.$', p); d = dates_ecrites(p)
            seule = p.startswith('Attention : la séance du')
            r['attention'] = dict(n=int(m.group(1)), m=int(m.group(2)), sortantes=d[:1] if seule else d[:2], hors_le=d[1] if seule and len(d) > 1 else None) if m else dict(illisible=p)
        elif 'ne compte pas' in p or 'ne comptent pas' in p: r['non_comptees'] = int(re.match(r'(\d+)', p).group(1))
        elif p.startswith('Dernière pratique'):
            d = dates_ecrites(p); r['derniere'] = d[0]; r['depasse'] = 'Cela fait plus de douze mois' in p; r['alerte'] = 'Attention : sans pratique' in p; r['limite'] = d[1] if len(d) > 1 else None
        else: r['inconnues'].append(p)
    return r


def ecarts(a, v):
    """Compare ma lecture (a) à ce que l'écran dit (v). Rend la liste des écarts."""
    e = []
    for k in ('nombre', 'complet', 'retenues', 'jusquau', 'prochaine', 'non_comptees', 'derniere', 'alerte', 'depasse'):
        if a[k] != v[k]: e.append(f"{k} : écran {v[k]}, mon calcul {a[k]}")
    if a['alerte'] and v['limite'] != a['limite']: e.append(f"limite : écran {v['limite']}, mon calcul {a['limite']}")
    if (a['attention'] is None) != (v['attention'] is None): e.append(f"avertissement « il te faudra… » : écran {v['attention']}, mon calcul {a['attention']} (à faire : {a.get('a_faire')}, trois compteront au plus tôt le {a.get('fin')})")
    elif a['attention']:
        x, y = a['attention'], v['attention']
        if y.get('illisible'): e.append('avertissement illisible : ' + y['illisible'])
        else:
            if (x['n'], x['m']) != (y['n'], y['m']): e.append(f"séances à faire : écran {y['n']} et non {y['m']}, mon calcul {x['n']} et non {x['m']}")
            if not set(y['sortantes']) <= set(x['sortantes']) or not y['sortantes']: e.append(f"séances dites sortantes : écran {y['sortantes']}, mon calcul {x['sortantes']}")
            if y['hors_le'] and y['hors_le'] != premier_jour_hors(y['sortantes'][0]): e.append(f"jour de sortie : écran {y['hors_le']}, mon calcul {premier_jour_hors(y['sortantes'][0])}")
    if v['inconnues']: e.append(f"phrases que je ne sais pas lire : {v['inconnues']}")
    return e
