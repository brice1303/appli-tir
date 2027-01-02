# Ma lecture de la règle affichée par l'appli, écrite à part, par force brute (aucune reprise du calcul de l'appli) :
# - première demande : 3 séances contrôlées dans les douze mois qui précèdent, espacées d'au moins deux mois ;
# - renouvellement : pas douze mois sans pratique ; alerte à partir de dix mois.
# Conventions que je prends (elles ne sont écrites nulle part dans l'appli, je les signale dans le rapport) :
# - « deux mois après le J » = même quantième deux mois plus tard ; si ce quantième n'existe pas, le dernier jour du mois ;
# - une séance est « dans les douze mois » le jour J si elle est postérieure au même quantième un an plus tôt, et pas après J.
import calendar, datetime as dt, itertools, re

MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']


def jour(texte): return dt.date.fromisoformat(texte)


def plus_mois(d, n):
    m = d.month - 1 + n
    a, m = d.year + m // 12, m % 12 + 1
    return dt.date(a, m, min(d.day, calendar.monthrange(a, m)[1]))


def dans_les_douze_mois(d, quand): return plus_mois(quand, -12) < d <= quand
def assez_espacees(a, b): return b >= plus_mois(a, 2)


def chaines(dates, quand, taille):
    """Toutes les suites de `taille` séances contrôlées, dans les douze mois avant `quand`, espacées d'au moins deux mois."""
    ds = sorted(set(d for d in dates if dans_les_douze_mois(d, quand)))
    return [c for c in itertools.combinations(ds, taille) if all(assez_espacees(c[i], c[i + 1]) for i in range(taille - 1))]


def combien(dates, quand):
    """Le plus grand nombre de séances qui comptent ensemble le jour `quand`."""
    n = len(set(d for d in dates if dans_les_douze_mois(d, quand)))
    for k in range(min(n, 6), 0, -1):
        if chaines(dates, quand, k): return k
    return 0


def attendu(seances, aujourdhui, pratiques=()):
    """seances : [(date, contrôlée)]. Rend ce que l'écran devrait dire, selon ma lecture."""
    controlees = [d for d, c in seances if c]
    n = combien(controlees, aujourdhui)
    r = dict(nombre=min(n, 3), complet=n >= 3, retenues=None, jusquau=None, prochaine=None, non_comptees=0, derniere=None, alerte=False, limite=None)
    fenetre = sorted(set(d for d in controlees if dans_les_douze_mois(d, aujourdhui)))
    if n >= 3:
        # Les trois qui restent valables le plus longtemps : celles dont la plus ancienne est la plus récente possible.
        r['retenues'] = max(chaines(controlees, aujourdhui, 3), key=lambda c: (c[0], c[1], c[2]))
        # Dernier jour où trois séances comptent encore : on avance jour après jour.
        d = aujourdhui
        while combien(controlees, d + dt.timedelta(days=1)) >= 3: d += dt.timedelta(days=1)
        r['jusquau'] = d
    else:
        r['non_comptees'] = len(fenetre) - n
        if n:
            # Premier jour, après la dernière séance de la fenêtre, où une séance de plus ferait monter le compte (fenêtre d'aujourd'hui).
            d = fenetre[-1] + dt.timedelta(days=1)
            while combien_sans_fenetre(fenetre + [d]) <= n: d += dt.timedelta(days=1)
            r['prochaine'] = d
            # Le jour utile venu (au plus tôt aujourd'hui), combien de séances compteraient vraiment, fenêtre glissée ?
            utile = max(d, aujourdhui)
            r['compte_le_jour_utile'] = combien(controlees + [utile], utile)
            r['jour_utile'] = utile
    jours = sorted([d for d, _ in seances if d <= aujourdhui] + [d for d in pratiques if d <= aujourdhui])
    if jours:
        r['derniere'] = jours[-1]
        r['alerte'] = aujourdhui >= plus_mois(jours[-1], 10)
        r['limite'] = plus_mois(jours[-1], 12)
    return r


def combien_sans_fenetre(ds):
    ds = sorted(set(ds))
    for k in range(len(ds), 0, -1):
        if any(all(assez_espacees(c[i], c[i + 1]) for i in range(k - 1)) for c in itertools.combinations(ds, k)): return k
    return 0


def dates_ecrites(texte):
    """Les dates écrites en toutes lettres dans une phrase de l'appli (« 15 mars 2026 »)."""
    return [dt.date(int(a), MOIS.index(m) + 1, int(j)) for j, m, a in re.findall(r'(\d{1,2})(?:er)? (' + '|'.join(MOIS) + r') (\d{4})', texte)]


def lu(phrases):
    """Ce que l'écran dit, lu dans les phrases du carnet."""
    r = dict(nombre=None, complet=False, retenues=None, jusquau=None, prochaine=None, non_comptees=0, derniere=None, alerte=False, limite=None)
    for p in phrases:
        if p.startswith('Les 3 séances contrôlées y sont'):
            d = dates_ecrites(p); r.update(nombre=3, complet=True, retenues=tuple(d[:3]), jusquau=d[3] if len(d) > 3 else None)
        elif p.startswith('Aucune séance contrôlée ne compte'): r['nombre'] = 0
        elif re.match(r'\d séances? contrôlées? compte(nt)? sur 3', p):
            d = dates_ecrites(p); r.update(nombre=int(p[0]), prochaine=d[0] if d else None)
        elif 'ne compte pas' in p or 'ne comptent pas' in p: r['non_comptees'] = int(re.match(r'(\d+)', p).group(1))
        elif p.startswith('Dernière pratique'):
            d = dates_ecrites(p); r['derniere'] = d[0]; r['alerte'] = 'Attention' in p; r['limite'] = d[1] if len(d) > 1 else None
    return r
