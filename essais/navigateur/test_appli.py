#!/usr/bin/env python3
"""Essais de l'appli dans un vrai navigateur (Chromium, au format téléphone). Un essai par fonction.

Usage : python3 essais/navigateur/test_appli.py [--base URL] [--seulement F05,F07] [--suffixe nom]
Le serveur local doit tourner : npm run servir (http://localhost:8090/app/).
Écrit essais/rapport-<version>[-suffixe].json et les captures dans essais/captures/.
Un essai qui ne peut pas tourner est noté « non lancé », jamais « réussi ».
"""
import argparse, atexit, datetime, json, math, random, re, shutil, statistics, subprocess, sys, tempfile, time, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright

RACINE = Path(__file__).resolve().parents[2]
VERSION = json.loads((RACINE / 'package.json').read_text())['version']
ARGS = argparse.ArgumentParser()
ARGS.add_argument('--base', default='http://localhost:8090/app/')
ARGS.add_argument('--seulement', default='')
ARGS.add_argument('--suffixe', default='')
OPT = ARGS.parse_args()
BASE = OPT.base if OPT.base.endswith('/') else OPT.base + '/'
CAPTURES = RACINE / 'essais' / 'captures'
CAPTURES.mkdir(parents=True, exist_ok=True)
TEL = dict(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR')
CATALOGUE = json.loads((RACINE / 'app' / 'donnees' / 'cibles.json').read_text())['cibles']
CIBLES_V1 = [c for c in CATALOGUE if c['version'] == 'V1' and c['famille'] == 'zones']
# Celles que la page « Ta cible » propose. Une cible retirée du choix (« choix » à faux) reste mesurable pour qui l'avait choisie.
CIBLES_CHOIX = [c for c in CIBLES_V1 if c.get('choix') is not False]
MM_PAR_MOA_A_100M = 29.0888


class Echec(Exception):
    pass


class NonLance(Exception):
    pass


def verifier(condition, message):
    if not condition:
        raise Echec(message)


def nombre(texte):
    """Lit un nombre écrit à la française : '1 234,5' -> 1234.5"""
    m = re.search(r'[-−]?\d+(?:,\d+)?', texte.replace('\u202f', '').replace('\u00a0', ''))
    verifier(m, f'aucun nombre dans « {texte} »')
    return float(m.group(0).replace('−', '-').replace(',', '.'))


def cible(identifiant):
    return next(c for c in CATALOGUE if c['id'] == identifiant)


# --- Calculs indépendants de ceux de l'appli, refaits ici pour comparer ---

def bilan_attendu(impacts):
    n = len(impacts)
    cx = sum(m['xMm'] for m in impacts) / n
    cy = sum(m['yMm'] for m in impacts) / n
    groupe = max((math.hypot(a['xMm'] - b['xMm'], a['yMm'] - b['yMm']) for a in impacts for b in impacts), default=0)
    return {'droite': cx, 'haut': -cy, 'groupement': groupe}


def score_attendu(impacts, modele, calibre=0):
    total = mouches = 0
    for m in impacts:
        bord = max(0, math.hypot(m['xMm'], m['yMm']) - calibre / 2)
        total += max([z['valeur'] for z in modele['zones'] if bord <= z['diametre_mm'] / 2], default=0)
        if modele.get('mouche_mm') and bord <= modele['mouche_mm'] / 2:
            mouches += 1
    return total, mouches


def clics_attendus(ecart_mm, valeur, unite, distance_m):
    mm = valeur * distance_m if unite == 'mrad' else valeur * MM_PAR_MOA_A_100M * distance_m / 100
    return int(math.floor(abs(ecart_mm) / mm + 0.5))


def depasse(page):
    """De combien de points la page est plus large que l'écran (0 : elle tient). Sur un téléphone, une page trop large ne déborde
    pas : elle s'élargit, window.innerWidth grandit avec elle et tout rapetisse. Comparer scrollWidth à innerWidth ne voit donc
    rien (trouvé à la 1.0 bêta 9, en remettant exprès un débordement) : on compare à la largeur d'écran demandée."""
    return page.evaluate('Math.max(document.documentElement.scrollWidth, document.body.scrollWidth, window.innerWidth)') - page.viewport_size['width']


def attendre_toucher(page):
    """L'appli ignore exprès les touchers pendant un tiers de seconde après l'apparition d'une feuille, d'un écran ou d'un bouton
    (voile « sourd »), pour absorber un doigt qui rebondit. Un toucher « au sélecteur » attend donc que ce voile soit parti,
    comme un tireur qui lit avant de toucher. Les touchers bruts (page.touchscreen.tap) n'attendent pas : ils servent à imiter le rebond."""
    toucher = page.tap
    def tap(selecteur, **options):
        page.wait_for_function("!document.querySelector('.sourd')")
        return toucher(selecteur, **options)
    page.tap = tap


class Session:
    """Une page neuve, avec son propre stockage."""

    def __init__(self, navigateur, params='?graine=7', ctx=None, **options):
        # ctx : un contexte déjà ouvert (profil gardé sur disque), au lieu d'un contexte neuf.
        self.ctx = ctx or navigateur.new_context(**{**TEL, 'service_workers': 'block', **options})
        self.page = self.ctx.new_page()
        attendre_toucher(self.page)
        self.erreurs, self.dehors = [], []
        self.page.on('console', lambda m: self.erreurs.append(f'{m.type}: {m.text}') if m.type == 'error' or 'Form submission canceled' in m.text else None)
        self.page.on('pageerror', lambda e: self.erreurs.append(f'exception: {e}'))
        origine = re.match(r'https?://[^/]+', BASE).group(0)
        self.page.on('request', lambda q: self.dehors.append(q.url) if not q.url.startswith((origine, 'data:', 'blob:')) else None)
        self.params = params

    def ouvrir(self, route='', params=None):
        self.page.goto(BASE + (self.params if params is None else params) + route)
        self.page.wait_for_function('window.tir && window.tir.etat().route')
        return self.page

    def etat(self):
        return self.page.evaluate('window.tir.etat()')

    def choisir(self, identifiant='c50'):
        p = self.page
        if not p.query_selector('[data-cible]'):
            p.evaluate("location.hash = '#/cible'")
        p.wait_for_selector(f'[data-cible="{identifiant}"]')
        p.tap(f'[data-cible="{identifiant}"]')
        p.wait_for_selector('#btn-changer-cible')

    def essai_pret(self, delai=15000):
        p = self.page
        p.tap('#btn-essai')
        p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=delai)

    def tirer(self, n):
        p = self.page
        depart = len(self.etat()['tir']['impacts'])
        for i in range(n):
            p.tap('#btn-coup')
            p.wait_for_function(f"window.tir.etat().tir.impacts.length === {depart + i + 1}", timeout=9000)

    def terminer(self):
        self.page.tap('#btn-terminer')
        self.page.wait_for_selector('#val-impacts')

    def capture(self, nom, pleine=False):
        chemin = CAPTURES / f'{nom}.png'
        self.page.screenshot(path=str(chemin), full_page=pleine)
        return f'essais/captures/{nom}.png'

    def sans_erreur(self):
        verifier(not self.erreurs, f'erreurs dans la console : {self.erreurs[:3]}')
        verifier(not self.dehors, f'requêtes vers l\'extérieur : {self.dehors[:3]}')

    def fermer(self):
        self.ctx.close()


ESSAIS = []


def essai(identifiant, fonction, attendu, special=False):
    def decorateur(f):
        f.meta = (identifiant, fonction, attendu, special)
        ESSAIS.append(f)
        return f
    return decorateur


@essai('F01', 'Première ouverture', 'L\'appli demande de choisir une cible ; les 6 cibles à zones du catalogue sont proposées')
def f01(nav):
    s = Session(nav); p = s.ouvrir()
    p.wait_for_selector('[data-cible]')
    ids = p.eval_on_selector_all('[data-cible]', 'els => els.map(e => e.dataset.cible)')
    verifier(ids == [c['id'] for c in CIBLES_CHOIX] and len(ids) == 6, f'cibles proposées : {ids}')
    verifier(s.etat()['route'] == '#/cible', f"route {s.etat()['route']}")
    texte = p.inner_text('main')
    verifier('Tu pourras en changer plus tard' in texte, 'la consigne de première ouverture manque')
    verifier(p.eval_on_selector_all('[data-cible]', 'els => els.every(e => e.getAttribute("aria-pressed") === "false")'), 'état « choisie » mal annoncé à la première ouverture')
    preuve = s.capture('F01_choix_cible'); s.sans_erreur(); s.fermer()
    return f'{len(ids)} cibles proposées dès l\'ouverture, sans autre question', preuve


@essai('F02', 'Choisir sa cible', 'La cible choisie s\'affiche sur l\'accueil et reste choisie après rechargement')
def f02(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    verifier(cible('c50')['nom'] in p.inner_text('#nom-cible'), 'nom de la cible absent de l\'accueil')
    p.reload(); p.wait_for_selector('#btn-changer-cible')
    verifier(s.etat()['cible'] == 'c50' and s.etat()['route'] == '#/tir', f'après rechargement : {s.etat()["cible"]}, {s.etat()["route"]}')
    preuve = s.capture('F02_accueil'); s.sans_erreur(); s.fermer()
    return 'C50 choisie, retrouvée après rechargement, sans repasser par le choix', preuve


@essai('F03', 'Changer de cible', 'Depuis l\'accueil, on change de cible ; la cible en cours est cochée ; le retour ne change rien')
def f03(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    p.tap('#btn-changer-cible'); p.wait_for_selector('[data-cible="c50"][aria-pressed="true"]')
    p.tap('#btn-retour'); p.wait_for_selector('#btn-changer-cible')
    verifier(s.etat()['cible'] == 'c50', 'le retour a changé la cible')
    p.tap('#btn-changer-cible'); p.wait_for_selector('[data-cible]'); p.tap('[data-cible="carabine-50m"]'); p.wait_for_selector('#btn-changer-cible')
    verifier(s.etat()['cible'] == 'carabine-50m' and cible('carabine-50m')['nom'] in p.inner_text('#nom-cible'), 'changement non pris en compte')
    s.sans_erreur(); s.fermer()
    return 'cible en cours cochée, retour sans effet, passage de la C50 à la carabine 50 m', None


@essai('F04', 'Mise en route sans réglage', 'En essai sans caméra, la cible est trouvée seule et le comptage démarre, sans aucune saisie ni aucun pointage')
def f04(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    debut = time.time()
    s.essai_pret()
    duree = time.time() - debut
    t = s.etat()['tir']
    g = t['geometrie']
    # La scène d'essai place la cible en (252, 232) à 0,8 mm par px : la vérité est connue.
    verifier(math.hypot(g['x'] - 252, g['y'] - 232) < 2.5, f'centre trouvé en ({g["x"]:.1f}, {g["y"]:.1f}) au lieu de (252, 232)')
    verifier(abs(g['mmParPixel'] / 0.8 - 1) < 0.02, f'échelle {g["mmParPixel"]:.3f} mm/px au lieu de 0,8')
    verifier(not t['manuel'] and t['impacts'] == [], 'état de départ inattendu')
    verifier(p.inner_text('#consigne').startswith('Tire quand tu veux'), f'consigne : « {p.inner_text("#consigne")} »')
    verifier('simulé' in p.inner_text('#bandeau'), 'le bandeau « Tir simulé » manque')
    verifier(p.is_enabled('#btn-terminer') and p.is_hidden('#btn-main'), 'boutons dans un état inattendu')
    preuve = s.capture('F04_cible_trouvee'); s.sans_erreur(); s.fermer()
    return f'cible trouvée et comptage prêt en {duree:.1f} s, deux touchers en tout (cible déjà choisie, puis « Essayer »), centre à {math.hypot(g["x"] - 252, g["y"] - 232):.1f} px, échelle à {abs(g["mmParPixel"] / 0.8 - 1) * 100:.1f} %', preuve


@essai('F05', 'Comptage des impacts en direct', '5 tirs simulés donnent 5 impacts, chacun à moins de 2 mm de sa position vraie')
def f05(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(5)
    p.wait_for_timeout(1500)   # rien ne doit s'ajouter après coup
    t = s.etat()['tir']
    verifier(len(t['impacts']) == 5 and len(t['verite']) == 5, f'{len(t["impacts"])} impacts pour {len(t["verite"])} tirs')
    ecarts = [min(math.hypot(m['xMm'] - v['xMm'], m['yMm'] - v['yMm']) for v in t['verite']) for m in t['impacts']]
    verifier(max(ecarts) < 2, f'écart maximal {max(ecarts):.2f} mm')
    verifier(p.inner_text('#nombre') == '5' and p.inner_text('#mot') == 'impacts', f'compteur : {p.inner_text("#nombre")} {p.inner_text("#mot")}')
    preuve = s.capture('F05_cinq_impacts'); s.sans_erreur(); s.fermer()
    return f'5 impacts pour 5 tirs, écart maximal {max(ecarts):.2f} mm, aucun impact en trop après 1,5 s', preuve


@essai('F06', 'Annuler le dernier impact', 'Le dernier impact est retiré ; le bouton disparaît quand il n\'y en a plus ; un nouveau tir est compté ensuite')
def f06(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret()
    verifier(p.is_hidden('#btn-defaire'), 'bouton d\'annulation visible sans impact')
    s.tirer(2); p.tap('#btn-defaire')
    verifier(len(s.etat()['tir']['impacts']) == 1 and p.inner_text('#nombre') == '1' and p.inner_text('#mot') == 'impact', 'annulation non prise en compte')
    p.wait_for_timeout(400)   # deux touchers posés : un doigt qui rebondit, lui, ne retire qu'un impact (F58)
    p.tap('#btn-defaire')
    verifier(len(s.etat()['tir']['impacts']) == 0 and p.is_hidden('#btn-defaire'), 'second retrait non pris en compte')
    s.tirer(1)
    verifier([m['n'] for m in s.etat()['tir']['impacts']] == [1], 'numérotation après annulation')
    s.sans_erreur(); s.fermer()
    return '2 impacts, puis 1, puis 0 ; bouton masqué à 0 ; le tir suivant porte le numéro 1', None


@essai('F07', 'Résultat : groupement et centre du groupement', 'Les valeurs affichées égalent, à 2 mm près, celles calculées à part sur les positions vraies des tirs')
def f07(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(5)
    t = s.etat()['tir']
    vrai = bilan_attendu(t['verite'])
    s.terminer()
    groupement = nombre(p.inner_text('#val-groupement'))
    verifier(abs(groupement - vrai['groupement']) < 2, f'groupement affiché {groupement} mm, attendu {vrai["groupement"]:.1f}')
    ecart = p.inner_text('#val-ecart')
    m = re.match(r'([\d,]+) mm à (droite|gauche) et ([\d,]+) mm en (haut|bas)', ecart)
    verifier(m, f'centre du groupement : « {ecart} »')
    droite = nombre(m.group(1)) * (1 if m.group(2) == 'droite' else -1)
    haut = nombre(m.group(3)) * (1 if m.group(4) == 'haut' else -1)
    verifier(abs(droite - vrai['droite']) < 2 and abs(haut - vrai['haut']) < 2, f'affiché {droite} / {haut}, attendu {vrai["droite"]:.1f} / {vrai["haut"]:.1f}')
    verifier(p.inner_text('#val-impacts') == '5', 'nombre d\'impacts')
    verifier(p.query_selector_all('#trace svg circle[fill="var(--c-impact)"]').__len__() == 5, 'le tracé ne montre pas 5 impacts')
    verifier('simulé' in p.inner_text('#bandeau-simule'), 'bandeau « Tir simulé » absent du résultat')
    preuve = s.capture('F07_resultat', pleine=True); s.sans_erreur(); s.fermer()
    return f'groupement {groupement:g} mm (vrai {vrai["groupement"]:.1f}), centre à {droite:g} mm à droite et {haut:g} mm en haut (vrai {vrai["droite"]:.1f} et {vrai["haut"]:.1f})', preuve


@essai('F08', 'Score estimé', 'Le score affiché égale celui recalculé à part, sans calibre puis avec le calibre indiqué')
def f08(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(5)
    impacts = s.etat()['tir']['impacts']
    s.terminer()
    total, mouches = score_attendu(impacts, cible('c50'), 0)
    affiche = p.inner_text('#val-score').replace('\n', ' ')
    verifier(nombre(affiche) == total and 'sur 50' in affiche, f'score « {affiche} », attendu {total} sur 50')
    verifier('centre du trou' in p.inner_text('#val-mouches'), 'la mention « compté au centre du trou » manque')
    p.tap('#btn-arme'); p.wait_for_selector('#arme-calibre'); p.select_option('#arme-calibre', '9'); p.tap('[data-action="garder"]')
    p.wait_for_selector('#reglage .consigne')
    total9, mouches9 = score_attendu(impacts, cible('c50'), 9)
    p.wait_for_function("!document.querySelector('[role=dialog]') && !document.getElementById('val-mouches').innerText.includes('centre du trou')", timeout=3000)
    affiche9 = p.inner_text('#val-score').replace('\n', ' ')
    verifier(nombre(affiche9) == total9, f'score avec le calibre 9 mm « {affiche9} », attendu {total9}')
    verifier('centre du trou' not in p.inner_text('#val-mouches'), 'la mention « centre du trou » reste alors que le calibre est connu')
    s.sans_erreur(); s.fermer()
    return f'{total} sur 50 sans calibre, {total9} sur 50 avec un calibre de 9 mm : égaux au recalcul', None


@essai('F09', 'Réglage en clics', 'Après avoir indiqué son arme une fois, l\'appli donne les clics et leur sens ; ils égalent le recalcul ; une distance nulle est refusée avec un message')
def f09(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(5)
    b = bilan_attendu(s.etat()['tir']['impacts'])
    s.terminer()
    verifier('Indique ton arme' in p.inner_text('#reglage'), 'sans arme, l\'appli doit demander l\'arme')
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance')
    verifier(p.input_value('#arme-distance') == '25', f'distance proposée : {p.input_value("#arme-distance")} (25 m attendus pour la C50)')
    p.fill('#arme-distance', '0'); p.tap('[data-action="garder"]')
    erreur = p.inner_text('#arme-distance-erreur')
    verifier('entre 1 et 1000' in erreur and p.get_attribute('#arme-distance', 'aria-invalid') == 'true', f'message d\'erreur : « {erreur} »')
    preuve = s.capture('F09_arme_refus')
    for saisie in ('12abc', '0,5', '1001', '', '1e3', '-5'):
        p.fill('#arme-distance', saisie); p.tap('[data-action="garder"]')
        verifier(p.query_selector('[role="dialog"]') and 'entre 1 et 1000' in p.inner_text('#arme-distance-erreur'), f'la saisie « {saisie} » aurait dû être refusée')
    p.fill('#arme-distance', '25,5'); p.press('#arme-distance', 'Enter')
    p.wait_for_function("!document.querySelector('[role=dialog]')")
    verifier(s.etat()['arme']['distanceM'] == 25.5, f'« 25,5 » lu comme {s.etat()["arme"]["distanceM"]} : la virgule doit être comprise, et Entrée doit enregistrer')
    verifier('25,5 m' in p.inner_text('#arme-serie'), f'arme affichée : « {p.inner_text("#arme-serie")} »')
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance')
    p.fill('#arme-distance', '25'); p.select_option('#arme-clic', '0.25|moa'); p.select_option('#arme-calibre', '5.6'); p.tap('[data-action="garder"]')
    p.wait_for_function("!document.querySelector('[role=dialog]') && document.getElementById('arme-serie').innerText.includes(', 25 m,')")
    texte = p.inner_text('#reglage')
    h = clics_attendus(b['droite'], 0.25, 'moa', 25); v = clics_attendus(b['haut'], 0.25, 'moa', 25)
    sens_h = 'vers la gauche' if b['droite'] > 0 else 'vers la droite'
    sens_v = 'vers le bas' if b['haut'] > 0 else 'vers le haut'
    verifier(f'Dérive : {h} clic' in texte and sens_h in texte, f'dérive attendue {h} clics {sens_h} : « {texte} »')
    verifier(f'Hausse : {v} clic' in texte and sens_v in texte, f'hausse attendue {v} clics {sens_v} : « {texte} »')
    p.reload(); p.wait_for_selector('#reglage .consigne')
    a = s.etat()['arme']
    verifier({k: a.get(k) for k in ('clicValeur', 'clicUnite', 'distanceM', 'calibreMm')} == {'clicValeur': 0.25, 'clicUnite': 'moa', 'distanceM': 25, 'calibreMm': 5.6} and a.get('nom') == 'Mon arme' and a.get('id'), f'arme après rechargement : {a}')
    fiches = lire_fiches(s, 'armes')
    verifier(len(fiches) == 1 and fiches[0]['id'] == a['id'] and fiches[0]['distanceM'] == 25, f'deux enregistrements de la même arme doivent donner une seule fiche : {fiches}')
    verifier('Mon arme' in p.inner_text('#arme-serie'), f'le résultat doit nommer l\'arme : « {p.inner_text("#arme-serie")} »')
    h2 = clics_attendus(b['droite'], 0.1, 'mrad', 25)
    p.tap('#btn-arme'); p.select_option('#arme-clic', '0.1|mrad'); p.tap('[data-action="garder"]')
    p.wait_for_function("window.tir.etat().arme.clicUnite === 'mrad' && !document.querySelector('[role=dialog]')")
    try: p.wait_for_function(f"document.getElementById('reglage').innerText.includes('Dérive : {h2} clic')", timeout=3000)
    except Exception: pass
    verifier(f'Dérive : {h2} clic' in p.inner_text('#reglage'), f'en milliradians : {h2} clics attendus : « {p.inner_text("#reglage")} »')
    # Une seule arme, dernière série : la feuille règle la série, et une case, cochée, garde aussi le réglage dans la fiche.
    p.tap('#btn-arme'); p.wait_for_selector('#arme-garder')
    verifier(p.is_checked('#arme-garder') and 'Mon arme' in p.inner_text('label[for="arme-garder"]') and 'Réglage de cette série' in p.inner_text('[role=dialog]'), 'avec une seule arme, la case « garder aussi » doit être cochée et nommer la fiche')
    p.tap('#arme-garder'); p.fill('#arme-distance', '12,345'); p.tap('[data-action="garder"]')
    p.wait_for_function("!document.querySelector('[role=dialog]') && document.getElementById('arme-serie').innerText.includes('12,35 m')")
    verifier(s.etat()['arme']['distanceM'] == 25 and lire_fiches(s, 'armes')[0]['distanceM'] == 25, f'case décochée : seule la série doit changer ; arme en cours : {s.etat()["arme"]}')
    s.sans_erreur(); s.fermer()
    return f'distance 0, « 12abc », « 0,5 », 1001, vide, « 1e3 » et −5 refusées (« {erreur} ») ; « 25,5 » comprise et Entrée enregistre ; 1/4 MOA à 25 m : dérive {h} clics {sens_h}, hausse {v} clics {sens_v} ; 0,1 mrad : dérive {h2} clics ; arme gardée après rechargement, avec une seule fiche « Mon arme » ; case « garder aussi » décochée : la série passe à 12,35 m (« 12,345 » arrondi), la fiche reste à 25 m', preuve


@essai('F10', 'Série gardée', 'La série terminée est gardée toute seule : on la retrouve sur l\'accueil, dans Progression, et identique après rechargement')
def f10(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(3); s.terminer()
    route = s.etat()['route']
    avant = [p.inner_text('#val-groupement'), p.inner_text('#val-ecart'), p.inner_text('#val-score')]
    p.reload(); p.wait_for_selector('#val-impacts')
    apres = [p.inner_text('#val-groupement'), p.inner_text('#val-ecart'), p.inner_text('#val-score')]
    verifier(avant == apres and s.etat()['route'] == route, f'avant {avant}, après {apres}')
    p.tap('nav a[href="#/progression"]'); p.wait_for_selector('#liste-series [data-serie]')
    ligne = p.inner_text('#liste-series')
    verifier('3 impacts' in ligne and 'groupement' in ligne and 'Tir simulé' in ligne, f'ligne de série : « {ligne} »')
    preuve = s.capture('F10_progression')
    p.tap('nav a[href="#/tir"]'); p.wait_for_selector('#btn-direct')
    verifier('Dernière série' in p.inner_text('main') and p.query_selector('[data-serie]'), 'dernière série absente de l\'accueil')
    p.tap('[data-serie]'); p.wait_for_selector('#val-impacts')
    verifier(s.etat()['route'] == route, 'la ligne n\'ouvre pas la bonne série')
    s.sans_erreur(); s.fermer()
    return 'série retrouvée à l\'identique après rechargement, listée dans Progression avec l\'étiquette « Tir simulé », et rappelée sur l\'accueil', preuve


@essai('F11', 'Supprimer une série', 'La suppression demande confirmation ; « Garder la série » ne supprime rien ; « Supprimer » l\'efface pour de bon')
def f11(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2); s.terminer()
    p.tap('#btn-supprimer'); p.wait_for_selector('[role="dialog"]')
    p.tap('[data-action="fermer"]')
    verifier(not p.query_selector('[role="dialog"]') and p.query_selector('#val-impacts'), 'refuser la suppression doit garder la série')
    p.tap('#btn-supprimer'); p.tap('[data-action="supprimer"]'); p.wait_for_selector('.vide')
    verifier(s.etat()['route'] == '#/progression' and 'Série supprimée' in p.inner_text('main'), 'message de suppression absent')
    p.reload(); p.wait_for_selector('.vide')
    verifier(not p.query_selector('[data-serie]'), 'la série est revenue après rechargement')
    s.sans_erreur(); s.fermer()
    return 'confirmation demandée ; refus sans effet ; suppression définitive, confirmée après rechargement', None


@essai('F12', 'Quitter une série en cours', 'Avec des impacts, quitter propose trois choix : continuer, garder et voir le résultat, quitter sans garder')
def f12(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2)
    p.tap('#btn-quitter'); p.wait_for_selector('[role="dialog"]')
    verifier('2 impacts' in p.inner_text('[role="dialog"]'), 'la feuille ne rappelle pas le nombre d\'impacts')
    preuve = s.capture('F12_quitter')
    p.tap('[data-action="continuer"]')
    verifier(s.etat()['tir'] and len(s.etat()['tir']['impacts']) == 2, '« Continuer » a perdu la série')
    s.tirer(1)
    p.tap('#btn-quitter'); p.tap('[data-action="jeter"]'); p.wait_for_selector('#btn-direct')
    verifier(not p.query_selector('[data-serie]') and not p.query_selector('#brouillon'), '« Quitter sans garder » a gardé quelque chose')
    s.essai_pret(); s.tirer(2); p.tap('#btn-quitter'); p.tap('[data-action="garder"]'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#val-impacts') == '2', '« Garder » n\'a pas gardé les 2 impacts')
    # Sans impact : on quitte sans question.
    p.tap('#btn-nouvelle'); p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'")
    p.tap('#btn-quitter'); p.wait_for_selector('#btn-direct')
    verifier(not p.query_selector('[role="dialog"]'), 'question posée alors qu\'il n\'y a aucun impact')
    s.sans_erreur(); s.fermer()
    return 'les trois choix font ce qu\'ils disent ; sans impact, on quitte sans question', preuve


@essai('F13', 'Terminer sans impact', 'Rien n\'est gardé et l\'appli le dit')
def f13(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret()
    p.tap('#btn-terminer'); p.wait_for_selector('#btn-direct')
    message = p.inner_text('.message')
    verifier('rien n\'a été gardé' in message and not p.query_selector('[data-serie]'), f'message : « {message} »')
    s.sans_erreur(); s.fermer()
    return f'retour à l\'accueil avec « {message} », aucune série créée', None


@essai('F14', 'Série interrompue', 'Si l\'appli est rechargée en plein tir, les impacts comptés sont proposés au retour ; on peut les garder ou les effacer ; une nouvelle série ne les écrase pas')
def f14(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(3)
    impacts = s.etat()['tir']['impacts']
    p.wait_for_timeout(300)
    p.reload(); p.wait_for_selector('#brouillon')
    verifier(s.etat()['route'] == '#/tir' and '3 impacts gardés' in p.inner_text('#brouillon'), f'au retour : {s.etat()["route"]}, « {p.inner_text("#brouillon")} »')
    verifier(not p.query_selector('#btn-direct') and not p.query_selector('#btn-essai'), 'une nouvelle série est proposée avant d\'avoir traité la série interrompue')
    preuve = s.capture('F14_serie_interrompue')
    p.evaluate("location.hash = '#/essai'"); p.wait_for_timeout(600)
    verifier(s.etat()['route'] == '#/tir' and p.query_selector('#brouillon'), 'l\'adresse directe de l\'essai a contourné la série interrompue')
    p.tap('#btn-brouillon-voir'); p.wait_for_selector('#val-impacts')
    b = bilan_attendu(impacts)
    verifier(p.inner_text('#val-impacts') == '3' and abs(nombre(p.inner_text('#val-groupement')) - b['groupement']) < 0.6, 'la série gardée ne correspond pas aux impacts comptés')
    p.tap('nav a[href="#/tir"]'); p.wait_for_selector('#btn-direct')
    verifier(not p.query_selector('#brouillon'), 'le brouillon reste après avoir été gardé')
    s.essai_pret(); s.tirer(1); p.wait_for_timeout(300)   # le temps que l'impact soit rangé, comme plus haut
    p.reload(); p.wait_for_selector('#brouillon'); p.tap('#btn-brouillon-effacer'); p.wait_for_selector('#btn-direct')
    verifier('effacée' in p.inner_text('.message') and not p.query_selector('#brouillon'), 'effacement du brouillon')
    verifier(len(p.query_selector_all('[data-serie]')) == 1, 'l\'effacement a touché une série gardée')
    s.sans_erreur(); s.fermer()
    return 'rechargement en plein tir : 3 impacts proposés, gardés à l\'identique ; second brouillon effacé sans toucher à la série gardée ; adresse directe bloquée tant que le brouillon attend', preuve


@essai('F15', 'Les cibles du catalogue', 'Pour chacune des six cibles proposées, et pour la carabine 300 m gardée par qui l\'avait choisie : cible trouvée seule, 2 tirs comptés et placés, résultat affiché')
def f15(nav):
    lignes = []
    verifier(len(CIBLES_V1) == 7 and [c['id'] for c in CIBLES_V1 if c not in CIBLES_CHOIX] == ['carabine-300m'], f'catalogue inattendu : {[c["id"] for c in CIBLES_V1]}')
    for c in CIBLES_V1:
        s = Session(nav); p = s.ouvrir()
        if c in CIBLES_CHOIX: s.choisir(c['id'])
        else: choisir_ancienne(s, c['id'])
        s.essai_pret(); s.tirer(2)
        t = s.etat()['tir']
        g = t['geometrie']
        vrai_mm = c['visuel_mm'] / 2 / g['rayon']
        verifier(abs(g['mmParPixel'] - vrai_mm) < 1e-9, f'{c["id"]} : échelle incohérente')
        ecarts = [min(math.hypot(m['xMm'] - v['xMm'], m['yMm'] - v['yMm']) for v in t['verite']) for m in t['impacts']]
        tol = max(2 * g['mmParPixel'], 0.5)
        verifier(len(t['impacts']) == 2 and max(ecarts) < tol, f'{c["id"]} : {len(t["impacts"])} impacts, écart {max(ecarts):.2f} mm (tolérance {tol:.2f})')
        s.terminer()
        verifier(p.inner_text('#val-impacts') == '2' and nombre(p.inner_text('#val-score')) == score_attendu(t['impacts'], c)[0], f'{c["id"]} : résultat')
        if c['id'] == 'pistolet-vitesse-25m': s.capture('F15_pistolet_vitesse', pleine=True)
        s.sans_erreur(); s.fermer()
        lignes.append(f'{c["id"]} ({max(ecarts) / g["mmParPixel"]:.1f} px)')
    return '2 tirs comptés sur chacune, écart maximal : ' + ', '.join(lignes), 'essais/captures/F15_pistolet_vitesse.png'


def lancer_camera(jeu, film=None):
    args = ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream']
    if film:
        args.append(f'--use-file-for-fake-video-capture={film}')
    return jeu.chromium.launch(args=args)


@essai('F16', 'Caméra : cible trouvée, rapprochement automatique, tirs comptés', 'Un film de cible est présenté à l\'appli comme venant de la caméra : elle trouve la cible, se rapproche seule, et compte les 3 tirs du film', special=True)
def f16(jeu):
    dossier = Path(tempfile.mkdtemp(prefix='tir-film-'))
    subprocess.run(['node', str(RACINE / 'essais' / 'navigateur' / 'generer_film.mjs'), str(dossier)], check=True, capture_output=True)
    v = json.loads((dossier / 'verite.json').read_text())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{v["largeur"]}x{v["hauteur"]}', '-r', str(v['ips']),
                    '-i', str(dossier / 'cible.gray'), '-pix_fmt', 'yuv420p', str(dossier / 'cible.y4m')], check=True)
    (dossier / 'cible.gray').unlink()
    nav = lancer_camera(jeu, dossier / 'cible.y4m')
    try:
        s = Session(nav, permissions=['camera']); p = s.ouvrir(); s.choisir('c50')
        debut = time.time()
        p.tap('#btn-direct')
        p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=11000)
        pret = time.time() - debut
        t = s.etat()['tir']
        verifier(t['mode'] == 'direct' and not t['manuel'], f'mode {t["mode"]}, manuel {t["manuel"]}')
        verifier(p.evaluate("document.getElementById('video').hasAttribute('playsinline')"), 'attribut playsinline absent')
        zone = t['zone']
        verifier(t['rapprochements'] >= 1 and zone['c'] < 720 * 0.9, f'pas de rapprochement : zone {zone}, {t["rapprochements"]} rapprochement(s)')
        # Centre de la cible dans le film, d'après la zone analysée et la géométrie trouvée.
        k = zone['c'] / 480
        cx, cy = zone['x'] + t['geometrie']['x'] * k, zone['y'] + t['geometrie']['y'] * k
        verifier(math.hypot(cx - v['centre']['x'], cy - v['centre']['y']) < 3, f'centre trouvé en ({cx:.1f}, {cy:.1f}) du film, vrai ({v["centre"]["x"]}, {v["centre"]["y"]})')
        echelle_film = t['geometrie']['mmParPixel'] / k
        verifier(abs(echelle_film / v['mmParPixel'] - 1) < 0.03, f'échelle {echelle_film:.3f} mm par px du film, vraie {v["mmParPixel"]:.3f}')
        verifier(pret < 9, f'comptage prêt après {pret:.1f} s : trop tard pour le premier tir du film')
        s.capture('F16_camera_prete')
        p.wait_for_function("window.tir.etat().tir.impacts.length >= 3", timeout=20000)
        p.wait_for_timeout(1200)
        t = s.etat()['tir']
        verifier(len(t['impacts']) == 3, f'{len(t["impacts"])} impacts comptés pour 3 tirs')
        ecarts = [min(math.hypot(m['xMm'] - w['xMm'], m['yMm'] - w['yMm']) for w in v['tirs']) for m in t['impacts']]
        verifier(max(ecarts) < 4, f'écart maximal {max(ecarts):.2f} mm')
        preuve = s.capture('F16_camera_trois_tirs')
        p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts')
        verifier(p.inner_text('#val-impacts') == '3' and not p.query_selector('#bandeau-simule'), 'résultat de la série caméra')
        verifier(p.inner_text('#serie-gardee').strip() == 'Série gardée. Ta progression est à jour.' and p.query_selector('#btn-courbes'), 'après un tir à la caméra, le résultat doit dire que la série est gardée et mener aux courbes')
        s.sans_erreur(); s.fermer()
        return (f'film {v["largeur"]} × {v["hauteur"]}, cible sur la moitié de la hauteur : prête en {pret:.1f} s, zone analysée ramenée de 720 à {zone["c"]} px, '
                f'centre à {math.hypot(cx - v["centre"]["x"], cy - v["centre"]["y"]):.1f} px, 3 tirs sur 3, écart maximal {max(ecarts):.1f} mm'), preuve
    finally:
        nav.close()
        for f in dossier.iterdir(): f.unlink()
        dossier.rmdir()


@essai('F17', 'Caméra sans cible : placement à la main', 'Si la cible n\'est pas trouvée, « Placer à la main » apparaît après 6 secondes ; deux touchers suffisent ; un toucher trop près du centre est refusé avec une consigne', special=True)
def f17(jeu):
    nav = lancer_camera(jeu)   # mire d'essai du navigateur : aucune cible dedans
    try:
        s = Session(nav, permissions=['camera']); p = s.ouvrir(); s.choisir('c50')
        p.tap('#btn-direct'); p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.images > 3", timeout=10000)
        verifier(p.is_hidden('#btn-main'), '« Placer à la main » proposé trop tôt')
        verifier(p.is_disabled('#btn-terminer'), '« Terminer » actif avant que la cible soit trouvée')
        p.wait_for_selector('#btn-main:not([hidden])', timeout=9000)
        t = s.etat()['tir']
        verifier(t['etat'] == 'cherche', f'état {t["etat"]}')
        consigne = p.inner_text('#consigne')
        preuve = s.capture('F17_cible_introuvable')
        p.tap('#btn-main')
        verifier('centre du rond noir' in p.inner_text('#consigne'), f'consigne : « {p.inner_text("#consigne")} »')
        boite = p.eval_on_selector('#cadre', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width]; }')
        toucher = lambda fx, fy: p.touchscreen.tap(boite[0] + boite[2] * fx, boite[1] + boite[2] * fy)
        toucher(0.5, 0.5)
        verifier('bord du rond noir' in p.inner_text('#consigne'), f'consigne : « {p.inner_text("#consigne")} »')
        toucher(0.505, 0.5)
        refus = p.inner_text('#consigne')
        verifier('pas son centre' in refus and s.etat()['tir']['manuel'], f'un bord collé au centre doit être refusé : « {refus} »')
        p.wait_for_timeout(700)
        verifier('pas son centre' in p.inner_text('#consigne'), 'le message de refus disparaît avant qu\'on ait pu le lire')
        toucher(0.75, 0.5)
        p.wait_for_function("window.tir.etat().tir.etat === 'compte'", timeout=6000)
        g = s.etat()['tir']['geometrie']
        verifier(abs(g['x'] - 240) < 3 and abs(g['rayon'] - 120) < 3 and abs(g['mmParPixel'] - 100 / g['rayon']) < 1e-9, f'géométrie posée : {g}')
        s.sans_erreur(); s.fermer()
        return f'bouton absent au début, proposé après 6 s (consigne : « {consigne} ») ; centre puis bord ; bord collé au centre refusé (« {refus} ») ; comptage démarré', preuve
    finally:
        nav.close()


@essai('F18', 'Caméra refusée, absente ou occupée', 'Chaque cas donne un message qui dit quoi faire, avec « Réessayer » et « Essayer sans caméra »')
def f18(nav):
    cas = [('NotAllowedError', 'Autorise la caméra'), ('NotFoundError', 'essaie sans caméra'), ('NotReadableError', 'Ferme-la, puis réessaie')]
    vus, preuve = [], None
    for nom, attendu in cas:
        s = Session(nav)
        s.page.add_init_script(f"navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('essai', '{nom}'));")
        p = s.ouvrir(); s.choisir('c50'); p.tap('#btn-direct'); p.wait_for_selector('[role="alert"]')
        message = p.inner_text('[role="alert"]')
        verifier(attendu in message, f'{nom} : « {message} »')
        verifier(p.query_selector('#btn-reessayer') and p.query_selector('#btn-essai') and p.query_selector('#btn-retour'), f'{nom} : boutons manquants')
        if nom == 'NotAllowedError':
            preuve = s.capture('F18_camera_refusee')
            p.tap('#btn-essai'); p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000)
        verifier(not [e for e in s.erreurs if 'essai' not in e], f'erreurs : {s.erreurs}')
        vus.append(f'{nom} : « {message.strip()} »'); s.fermer()
    # L'appli affichée dans une autre page (aperçu) : le refus de la caméra y est expliqué autrement.
    if '/app/' not in BASE:
        return ' ; '.join(vus) + ' ; « Essayer sans caméra » fonctionne depuis ce message ; cas « dans un aperçu » non lancé à cette adresse (la page d\'essai qui encadre l\'appli n\'y est pas servie)', preuve
    s = Session(nav)
    s.page.add_init_script("navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('essai', 'NotAllowedError'));")
    s.page.goto(BASE.replace('/app/', '/essais/cadre.html'))
    cadre = s.page.frame_locator('#cadre')
    cadre.locator('[data-cible="c50"]').click(); cadre.locator('#btn-direct').click()
    message = cadre.locator('[role="alert"]').inner_text()
    verifier('pas disponible dans cet aperçu' in message and 'propre adresse' in message, f'dans un cadre : « {message} »')
    cadre.locator('#btn-essai').click(); cadre.locator('#btn-coup:not([disabled])').wait_for(timeout=15000)
    vus.append(f'dans un aperçu : « {message.strip()} »'); s.fermer()
    return ' ; '.join(vus) + ' ; « Essayer sans caméra » fonctionne depuis ce message', preuve


@essai('F19', 'Sans réseau', 'Une fois ouverte une première fois, l\'appli s\'ouvre sans aucun réseau (navigateur relancé, toute connexion impossible) et permet une série complète', special=True)
def f19(jeu):
    # Couper le réseau de la page ne suffit pas : le service worker peut encore joindre le serveur.
    # Le navigateur est donc relancé sur le même profil, toutes ses connexions envoyées vers un relais qui n'existe pas.
    profil = tempfile.mkdtemp(prefix='tir-profil-')
    ctx = jeu.chromium.launch_persistent_context(profil, **TEL)
    try:
        s = Session(None, ctx=ctx); p = s.ouvrir(); s.choisir('c50')
        p.evaluate("navigator.serviceWorker.ready.then(() => true)")
        p.wait_for_function("navigator.serviceWorker.controller !== null", timeout=10000)
        p.wait_for_function("caches.keys().then(async (k) => k.length === 1 && (await (await caches.open(k[0])).keys()).length >= 23)", timeout=15000)
    finally:
        ctx.close()
    ctx = jeu.chromium.launch_persistent_context(profil, args=['--proxy-server=http://127.0.0.1:9', '--proxy-bypass-list=<-loopback>'], **TEL)
    try:
        s = Session(None, ctx=ctx); p = s.ouvrir()
        p.wait_for_selector('#btn-essai')
        version = p.evaluate("import('./js/app.js').then((m) => m.VERSION)")
        fichiers = p.evaluate("caches.keys().then(async (k) => (await (await caches.open(k[0])).keys()).length)")
        s.essai_pret(); s.tirer(2); s.terminer()
        verifier(p.inner_text('#val-impacts') == '2', 'série sans réseau')
        preuve = s.capture('F19_hors_ligne')
        verifier(not s.erreurs, f'erreurs : {s.erreurs[:3]}')
        # Témoin : un fichier que l'appli ne garde pas doit être introuvable, sinon le réseau n'est pas vraiment coupé.
        temoin = p.evaluate("fetch('fichier-que-l-appli-ne-garde-pas.txt', { cache: 'no-store' }).then((r) => r.status).catch(() => 'échec')")
        verifier(temoin in (503, 'échec'), f'le réseau n\'est pas coupé : le témoin répond {temoin}')
    finally:
        ctx.close()
        shutil.rmtree(profil, ignore_errors=True)
    return f'navigateur relancé sans aucun réseau (témoin hors cache : {temoin}) ; l\'appli s\'ouvre en {version} depuis ses {fichiers} fichiers gardés ; série de 2 tirs comptée et gardée', preuve


@essai('F20', 'Tailles d\'écran', 'À 320 × 568, 390 × 844, 844 × 390 (couché) et 1440 × 900 : rien ne déborde en largeur ; pendant le tir, « Terminer » est visible sans faire défiler')
def f20(nav):
    vus, preuve = [], None
    for l, h in ((320, 568), (390, 844), (568, 320), (844, 390), (1024, 768), (1280, 720), (1440, 900)):
        s = Session(nav, viewport={'width': l, 'height': h}); p = s.ouvrir()
        deborde = lambda: depasse(p) > 1
        verifier(not deborde(), f'{l} × {h} : le choix de cible déborde')
        s.choisir('c50'); verifier(not deborde(), f'{l} × {h} : l\'accueil déborde')
        s.essai_pret(); s.tirer(2)
        boite = p.eval_on_selector('#btn-terminer', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }')
        verifier(boite[0] >= 0 and boite[1] >= 0 and boite[2] <= l + 1 and boite[3] <= h + 1, f'{l} × {h} : « Terminer » hors de l\'écran {boite}')
        hauteurs = p.eval_on_selector_all('#btn-terminer, #btn-coup', 'els => els.map(e => Math.round(e.getBoundingClientRect().height))')
        verifier(min(hauteurs) >= 56, f'{l} × {h} : bouton d\'action de {min(hauteurs)} px de haut, 56 attendus')
        cadre = p.eval_on_selector('#cadre', 'e => { const r = e.getBoundingClientRect(); return [r.width, r.height, r.top, r.bottom]; }')
        verifier(abs(cadre[0] - cadre[1]) < 2 and cadre[3] <= h + 1, f'{l} × {h} : image de la cible déformée ou coupée {cadre}')
        verifier(not deborde(), f'{l} × {h} : l\'écran de tir déborde')
        if (l, h) in ((320, 568), (568, 320), (1024, 768)): s.capture(f'F20_tir_{l}x{h}')
        s.terminer(); verifier(not deborde(), f'{l} × {h} : le résultat déborde')
        p.tap('#btn-arme'); p.wait_for_selector('#arme-distance')
        b = p.eval_on_selector('[role="dialog"] [data-action="garder"]', 'e => e.getBoundingClientRect().bottom')
        verifier(b <= h + 1 or p.evaluate("(() => { const f = document.querySelector('.feuille'); return f.scrollHeight > f.clientHeight; })()"), f'{l} × {h} : bouton de la feuille inaccessible')
        s.sans_erreur(); s.fermer(); vus.append(f'{l} × {h}')
    # Texte deux fois plus gros : rien ne sort en largeur, et chaque bouton reste atteignable en faisant défiler.
    s = Session(nav); p = s.ouvrir(); p.add_style_tag(content='html { font-size: 200% !important; }')
    s.choisir('c50'); p.add_style_tag(content='html { font-size: 200% !important; }')
    s.essai_pret(); s.tirer(1)
    verifier(depasse(p) <= 1, f'texte à 200 % : l\'écran de tir déborde en largeur de {depasse(p)} points')
    p.eval_on_selector('#btn-terminer', 'e => e.scrollIntoView()')
    b = p.eval_on_selector('#btn-terminer', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom]; }')
    verifier(b[0] >= 0 and b[1] <= 391 and b[3] <= 845, f'texte à 200 % : « Terminer » inatteignable {b}')
    p.tap('#btn-quitter'); p.wait_for_selector('[role="dialog"]')
    for action in ('garder', 'jeter', 'continuer'):
        p.eval_on_selector(f'[data-action="{action}"]', 'e => e.scrollIntoView({ block: "nearest" })')
        b = p.eval_on_selector(f'[data-action="{action}"]', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom]; }')
        verifier(b[0] >= 0 and b[1] <= 391 and b[2] >= 0 and b[3] <= 845, f'texte à 200 % : bouton « {action} » de la feuille inatteignable {b}')
    s.capture('F20_texte_200'); p.tap('[data-action="continuer"]')
    verifier(len(s.etat()['tir']['impacts']) == 1, 'texte à 200 % : « Continuer la série » sans effet')
    s.sans_erreur(); s.fermer()
    # Même contrôle sur le plus petit écran, jusqu'au résultat, la feuille de l'arme et les onglets.
    s = Session(nav, viewport={'width': 320, 'height': 568}); p = s.ouvrir(); gros = 'html { font-size: 200% !important; }'
    p.add_style_tag(content=gros); s.choisir('c50'); p.add_style_tag(content=gros); s.essai_pret(); s.tirer(2); s.terminer(); p.add_style_tag(content=gros)
    large = lambda: p.evaluate('document.documentElement.scrollWidth')
    verifier(large() <= 321, f'texte à 200 %, 320 px : le résultat fait {large()} px de large')
    onglets = p.eval_on_selector_all('nav.onglets a span', 'els => Math.max(...els.map(e => e.getBoundingClientRect().right))')
    verifier(onglets <= 321, f'texte à 200 %, 320 px : un libellé d\'onglet va jusqu\'à {onglets:.0f} px')
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.tap('[data-action="garder"]'); p.wait_for_selector('#arme-serie')
    verifier(large() <= 321, f'texte à 200 %, 320 px : le résultat avec réglage fait {large()} px de large')
    s.capture('F20_texte_200_resultat', pleine=True); s.sans_erreur(); s.fermer()
    return 'vérifié à ' + ', '.join(vus) + ' ; texte à 200 % : rien ne déborde, tous les boutons atteignables', 'essais/captures/F20_tir_320x568.png'


@essai('F21', 'Au clavier seul', 'Choisir la cible, lancer l\'essai, tirer, terminer et régler l\'arme se font avec Tab, Entrée et Échap, le focus restant visible')
def f21(nav):
    s = Session(nav, viewport={'width': 1024, 'height': 800}, has_touch=False, is_mobile=False); p = s.ouvrir()

    def aller_sur(selecteur, maxi=40):
        for _ in range(maxi):
            p.keyboard.press('Tab')
            if p.evaluate(f"document.activeElement && document.activeElement.matches('{selecteur}')"):
                contour = p.evaluate("getComputedStyle(document.activeElement).outlineStyle")
                verifier(contour != 'none', f'focus invisible sur {selecteur}')
                return
        raise Echec(f'{selecteur} inatteignable au clavier')

    p.wait_for_selector('[data-cible]')
    aller_sur('[data-cible="c50"]'); p.keyboard.press('Enter'); p.wait_for_selector('#btn-essai')
    aller_sur('#btn-essai'); p.keyboard.press('Enter')
    p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000)
    for i in range(2):
        aller_sur('#btn-coup')
        p.wait_for_function("document.getElementById('btn-coup').getAttribute('aria-disabled') !== 'true'")   # un coup à la fois
        verifier(p.evaluate("document.activeElement.id") == 'btn-coup', 'le bouton de tir a perdu le focus entre deux coups')
        p.keyboard.press('Enter'); p.wait_for_function(f"window.tir.etat().tir.impacts.length === {i + 1}", timeout=9000)
    aller_sur('#btn-terminer'); p.keyboard.press('Enter'); p.wait_for_selector('#val-impacts')
    aller_sur('#btn-arme'); p.keyboard.press('Enter'); p.wait_for_selector('[role="dialog"]')
    verifier(p.evaluate("document.activeElement.id") == 'arme-clic', 'le focus n\'entre pas dans la feuille')
    for _ in range(12):
        p.keyboard.press('Tab')
        verifier(p.evaluate("!!document.activeElement.closest('[role=\"dialog\"]')"), 'le focus sort de la feuille ouverte')
    p.keyboard.press('Escape')
    verifier(not p.query_selector('[role="dialog"]') and p.evaluate("document.activeElement.id") == 'btn-arme', 'Échap doit fermer la feuille et rendre le focus au bouton')
    s.sans_erreur(); s.fermer()
    return 'parcours complet au clavier ; focus visible ; focus gardé dans la feuille ; Échap la ferme et rend le focus', None


@essai('F22', 'Onglets', 'Quatre onglets ; l\'onglet en cours est signalé ; chacun ouvre son écran')
def f22(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    noms = p.eval_on_selector_all('nav.onglets a', 'els => els.map(e => e.textContent.trim())')
    verifier(noms == ['Tir', 'Progression', 'Matériel', 'Minuteur'], f'onglets : {noms}')
    for cible_onglet, mot in (('materiel', 'Carnet de tir'), ('minuteur', 'Épreuves du TAR'), ('progression', 'Aucune série')):
        toucher_onglet(p, cible_onglet)
        verifier(mot in p.inner_text('main'), f'{cible_onglet} : texte attendu absent')
        verifier(p.get_attribute(f'nav a[href="#/{cible_onglet}"]', 'aria-current') == 'page', f'{cible_onglet} : onglet en cours non signalé')
    p.evaluate("location.hash = '#/nimporte'"); p.wait_for_function("window.tir.etat().route === '#/tir'")
    s.sans_erreur(); s.fermer()
    return 'quatre onglets, onglet en cours signalé, Matériel et Minuteur construits, adresse inconnue ramenée à l\'accueil', None


@essai('F23', 'Données sur le téléphone', 'La base est créée en version 1 avec ses 10 magasins ; aucune requête ne part ailleurs que vers l\'appli')
def f23(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2); s.terminer()
    infos = p.evaluate("""() => new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => {
        const b = d.result, noms = [...b.objectStoreNames]; const t = b.transaction(['series', 'impacts', 'seances']);
        const lire = (n) => new Promise((r) => { const q = t.objectStore(n).getAll(); q.onsuccess = () => r(q.result); });
        Promise.all([lire('series'), lire('impacts'), lire('seances')]).then(([s, i, se]) => ok({ version: b.version, noms, series: s, impacts: i, seances: se })); }; })""")
    attendus = sorted(['reglages', 'cible_modeles', 'armes', 'munitions', 'seances', 'matchs', 'series', 'impacts', 'carnet_tirs', 'minuteur_programmes'])
    verifier(infos['version'] == 1 and sorted(infos['noms']) == attendus, f'base : version {infos["version"]}, magasins {infos["noms"]}')
    serie = infos['series'][0]
    verifier(len(infos['series']) == 1 and len(infos['impacts']) == 2 and len(infos['seances']) == 1, 'nombre de lignes')
    verifier(serie['mode'] == 'direct' and serie['simule'] is True and serie['cible_id'] == 'c50' and serie['nb_impacts'] == 2 and serie['etat'] == 'terminee'
             and serie['reperage'] == 'auto' and serie['seance_id'] == infos['seances'][0]['id'] and abs(serie['echelle_mm_px'] - 0.8) < 0.02, f'série enregistrée : {serie}')
    verifier([i['ordre'] for i in sorted(infos['impacts'], key=lambda i: i['ordre'])] == [1, 2] and all(i['serie_id'] == serie['id'] and i['origine'] == 'detecte' for i in infos['impacts']), 'impacts enregistrés')
    s.sans_erreur(); s.fermer()
    return 'version 1, 10 magasins ; 1 séance, 1 série et 2 impacts écrits avec les champs prévus ; aucune requête hors de l\'appli', None


@essai('F25', 'Navigateur qui refuse de garder les données', 'L\'appli reste utilisable et prévient que les séries seront perdues à la fermeture')
def f25(nav):
    s = Session(nav)
    s.page.add_init_script("Object.defineProperty(window, 'indexedDB', { get: () => undefined });")
    p = s.ouvrir(); s.choisir('c50')
    message = p.inner_text('#sans-stockage')
    verifier('ne seront pas gardées' in message and 'navigation privée' in message, f'message : « {message} »')
    s.essai_pret(); s.tirer(2); s.terminer()
    verifier(p.inner_text('#val-impacts') == '2', 'résultat sans stockage')
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.tap('[data-action="garder"]'); p.wait_for_selector('#reglage .consigne')
    p.tap('nav a[href="#/progression"]'); p.wait_for_selector('#liste-series [data-serie]')
    preuve = s.capture('F25_sans_stockage')
    # Le Matériel marche aussi sans stockage : l'arme indiquée y est, on ajoute un lot et une séance.
    aller_materiel(s)
    verifier('Mon arme' in p.inner_text('[data-arme]'), 'sans stockage, l\'arme indiquée doit apparaître dans Matériel')
    creer_lot(s, 'Lot A', 20, 5)
    import datetime
    creer_seance(s, datetime.date.fromisoformat(p.evaluate("new Date(Date.now() - 86400000 - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10)")))
    verifier('20 cartouches' in p.inner_text('[data-lot]') and len(p.query_selector_all('[data-seance]')) == 1 and 'Dernière pratique' in p.inner_text('#carnet-resume'), 'sans stockage, lot et séance doivent s\'afficher')
    s.sans_erreur(); s.fermer()
    return f'série complète, arme, liste des séries, lot de munitions et séance du carnet sans stockage ; message : « {message.strip()} »', preuve


@essai('F26', 'Bouton retour du téléphone', 'Après un résultat, le retour ramène à l\'accueil sans relancer de tir ; après une suppression, il ne rouvre pas la série supprimée')
def f26(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2); s.terminer()
    p.go_back(); p.wait_for_timeout(600)
    e = s.etat()
    verifier(e['route'] == '#/tir' and e['tir'] is None, f'après retour depuis le résultat : {e["route"]}, tir en cours {e["tir"] is not None}')
    p.go_forward(); p.wait_for_selector('#val-impacts')
    verifier(not p.query_selector('#brouillon'), 'aller puis revenir a créé une série interrompue')
    p.tap('#btn-supprimer'); p.tap('[data-action="supprimer"]'); p.wait_for_selector('.vide')
    p.go_back(); p.wait_for_timeout(600)
    verifier(s.etat()['route'] == '#/tir' and not p.query_selector('#val-impacts'), f'après suppression puis retour : {s.etat()["route"]}')
    # Quitter un tir sans impact, puis retour : pas de tir relancé.
    s.essai_pret(); p.tap('#btn-quitter'); p.wait_for_selector('#btn-direct'); p.go_back(); p.wait_for_timeout(600)
    verifier(s.etat()['tir'] is None, 'le retour a relancé un tir après « Quitter »')
    s.sans_erreur(); s.fermer()
    return 'retour depuis le résultat : accueil, aucun tir relancé, aucune série interrompue créée ; retour après suppression : pas de série fantôme', None


@essai('F27', 'L\'arme est gardée avec chaque série', 'Changer l\'arme sur une série ne change ni le réglage ni le score des autres ; la liste et le détail donnent le même score')
def f27(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(4); s.terminer()
    serie_a = s.etat()['route']
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.select_option('#arme-calibre', '9'); p.tap('[data-action="garder"]')
    p.wait_for_selector('#arme-serie')
    reglage_a, score_a = p.inner_text('#reglage'), nombre(p.inner_text('#val-score'))
    p.tap('#btn-nouvelle'); p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'"); s.tirer(3); s.terminer()
    verifier('25 m' in p.inner_text('#arme-serie') and '9 mm' in p.inner_text('#arme-serie'), 'la nouvelle série ne reprend pas l\'arme en cours')
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '50'); p.select_option('#arme-calibre', '5.6'); p.tap('[data-action="garder"]')
    p.wait_for_function("document.getElementById('arme-serie') && document.getElementById('arme-serie').innerText.includes('50 m')")
    p.evaluate(f"location.hash = '{serie_a}'"); p.wait_for_function("document.getElementById('arme-serie') && document.getElementById('arme-serie').innerText.includes('25 m')")
    verifier(p.inner_text('#reglage') == reglage_a and nombre(p.inner_text('#val-score')) == score_a, 'la première série a changé quand l\'arme de la seconde a été modifiée')
    p.tap('nav a[href="#/progression"]'); p.wait_for_selector('#liste-series [data-serie]')
    lignes = p.eval_on_selector_all('#liste-series [data-serie]', 'els => els.map(e => [e.dataset.serie, e.innerText])')
    for identifiant, texte in lignes:
        dans_liste = nombre(re.search(r'(\d+) points', texte).group(0))
        p.evaluate(f"location.hash = '#/serie/{identifiant}'"); p.wait_for_function(f"window.tir.etat().route === '#/serie/{identifiant}' && document.getElementById('val-score')")
        verifier(nombre(p.inner_text('#val-score')) == dans_liste, f'score de la liste {dans_liste}, du détail {p.inner_text("#val-score")}')
    verifier(s.etat()['arme']['distanceM'] == 50, f'arme en cours après la série B : {s.etat()["arme"]}')
    # Corriger l'arme d'une série ancienne ne change pas l'arme des prochaines séries.
    p.evaluate(f"location.hash = '{serie_a}'"); p.wait_for_function("document.getElementById('arme-serie') && document.getElementById('arme-serie').innerText.includes('25 m')")
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '10'); p.tap('[data-action="garder"]')
    p.wait_for_function("document.getElementById('arme-serie') && document.getElementById('arme-serie').innerText.includes(', 10 m,')")
    verifier(s.etat()['arme']['distanceM'] == 50, f'corriger une série ancienne a changé l\'arme en cours : {s.etat()["arme"]}')
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '25'); p.tap('[data-action="garder"]')
    p.wait_for_function("document.getElementById('arme-serie') && document.getElementById('arme-serie').innerText.includes(', 25 m,')")
    distances = p.evaluate("new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const q = d.result.transaction('series').objectStore('series').getAll(); q.onsuccess = () => ok(q.result.map((x) => x.distance_m).sort()); }; })")
    verifier(distances == [25, 50], f'distances gardées avec les séries : {distances}')
    s.sans_erreur(); s.fermer()
    return 'série A (25 m, 9 mm) inchangée après passage de la série B à 50 m et .22 ; scores identiques dans la liste et le détail ; distances 25 et 50 m gardées', None


@essai('F28', 'Adresse abîmée et deux onglets', 'Une adresse de série illisible affiche « Cette série n\'existe plus » ; une série finie dans un onglet après avoir été gardée dans un autre n\'existe qu\'une fois')
def f28(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    for adresse in ('#/serie/%E0%A4%A', '#/serie/inconnue', '#/serie/'):
        p.evaluate(f"location.hash = '{adresse}'"); p.wait_for_selector('.vide')
        verifier('n\'existe plus' in p.inner_text('main'), f'{adresse} : « {p.inner_text("main")[:80]} »')
    p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#btn-essai')
    s.essai_pret(); s.tirer(3); p.wait_for_timeout(300)
    p2 = s.ctx.new_page(); p2.goto(BASE + '?graine=7'); p2.wait_for_selector('#btn-brouillon-voir'); p2.tap('#btn-brouillon-voir'); p2.wait_for_selector('#val-impacts')
    s.tirer(2); s.terminer()
    p.tap('nav a[href="#/progression"]'); p.wait_for_selector('#liste-series [data-serie]')
    lignes = p.eval_on_selector_all('#liste-series [data-serie]', 'els => els.map(e => e.innerText)')
    verifier(len(lignes) == 1 and '5 impacts' in lignes[0], f'séries gardées : {lignes}')
    s.sans_erreur(); s.fermer()
    return 'trois adresses illisibles ou inconnues : « Cette série n\'existe plus » ; série gardée dans un second onglet puis finie dans le premier : une seule série, de 5 impacts', None


@essai('F29', 'Tir simulé : un coup à la fois', 'Des touchers en rafale sur « Tirer un coup » ne créent ni tir en trop ni impact inventé')
def f29(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret()
    for _ in range(12):
        p.evaluate("document.getElementById('btn-coup').click()"); p.wait_for_timeout(150)
    p.wait_for_timeout(2500)
    t = s.etat()['tir']
    verifier(len(t['impacts']) == len(t['verite']) and 2 <= len(t['verite']) <= 4, f'{len(t["verite"])} tirs partis pour 12 touchers en 1,8 s, {len(t["impacts"])} impacts comptés')
    ecarts = [min(math.hypot(m['xMm'] - v['xMm'], m['yMm'] - v['yMm']) for v in t['verite']) for m in t['impacts']]
    verifier(max(ecarts) < 2, f'impact à {max(ecarts):.1f} mm de tout tir vrai')
    s.sans_erreur(); s.fermer()
    return f'12 touchers en 1,8 s : {len(t["verite"])} tirs partis (un toutes les 0,7 s au plus), {len(t["impacts"])} impacts comptés, tous à leur place', None


# --- Analyse d'une photo (jalon 2) -------------------------------------------------------

PHOTOS = {}


def photos():
    """Photos de synthèse, fabriquées une fois par passage : de biais avec des trous, gros plan, cible neuve, et un faux fichier."""
    if not PHOTOS:
        d = Path(tempfile.mkdtemp(prefix='tir-photos-'))
        atexit.register(shutil.rmtree, d, ignore_errors=True)   # ces photos de synthèse ne servent qu'à ce passage : 321 dossiers laissés avant la 1.0 bêta 8
        subprocess.run(['node', str(RACINE / 'essais' / 'navigateur' / 'generer_photo.mjs'), str(d)], check=True, capture_output=True)
        v = json.loads((d / 'verite.json').read_text())
        for nom, info in v.items():
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{info["w"]}x{info["h"]}', '-i', str(d / f'{nom}.rgba'), str(d / f'{nom}.png')], check=True)
            (d / f'{nom}.rgba').unlink()
        (d / 'pas_une_photo.txt').write_text('ceci n\'est pas une image')
        PHOTOS.update(dossier=d, verite=v)
    return PHOTOS


def donner_photo(s, fichier, attendre=True):
    p = s.page
    if p.query_selector('#btn-photo-autre'):      # déjà sur l'écran de correction : « Choisir une autre photo »
        p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    if not p.query_selector('#btn-photo-choisir'):
        p.evaluate("location.hash = '#/photo'")
        p.wait_for_selector('#btn-photo-choisir')
    p.set_input_files('#photo-fichier', str(fichier))
    if attendre:
        p.wait_for_selector('#photo-toile', timeout=40000)


def etat_photo(s):
    return s.page.evaluate('window.tir.etat().photo')


def toucher_mm(s, x, y):
    """Touche la photo à une position donnée en millimètres depuis le centre de la cible."""
    p = s.page
    demi = etat_photo(s)['vue']['demi']
    # La photo est ramenée à l'écran avant le toucher : un toucher hors de l'écran ne touche rien.
    r = p.eval_on_selector('#photo-vue', 'e => { e.scrollIntoView({ block: "center" }); const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }')
    X, Y = r[0] + (0.5 + x / (2 * demi)) * r[2], r[1] + (0.5 + y / (2 * demi)) * r[3]
    # Deux touchers posés au même endroit de l'écran sont séparés d'au moins un tiers de seconde : plus rapprochés, l'appli y voit
    # un doigt qui rebondit et ignore le second (F58).
    avant = getattr(s, 'dernier_toucher', None)
    if avant and time.time() - avant[0] < 0.4 and math.hypot(X - avant[1], Y - avant[2]) < 14:
        p.wait_for_timeout(int(1000 * (0.4 - (time.time() - avant[0]))) + 20)
    # Depuis la 1.0 bêta 7, l'écran de correction est sourd un tiers de seconde à son arrivée, comme les autres : ce toucher
    # est celui d'un tireur qui vise un trou, il attend donc que le voile soit parti (un toucher brut, lui, n'attend pas).
    p.wait_for_function("!document.querySelector('.sourd')")
    p.touchscreen.tap(X, Y); s.dernier_toucher = (time.time(), X, Y)
    p.wait_for_timeout(120)


def plus_proche(impacts, q):
    return min((math.hypot(m['xMm'] - q['x'], m['yMm'] - q['y']) for m in impacts), default=999)


def repere_mm(s):
    """Position, en millimètres depuis le centre de la cible, du cercle vert qui désigne un trou ; None s'il n'y en a pas."""
    p = s.page
    if not p.query_selector('#photo-repere'):
        return None
    r = p.eval_on_selector('#photo-repere', "e => { const r = e.getBoundingClientRect(), z = document.getElementById('photo-vue').getBoundingClientRect(); return [(r.left + r.width / 2 - z.left) / z.width, (r.top + r.height / 2 - z.top) / z.height]; }")
    demi = etat_photo(s)['vue']['demi']
    return (round((r[0] - 0.5) * 2 * demi, 2), round((r[1] - 0.5) * 2 * demi, 2))


@essai('F30', 'Photo : de la photo au résultat', 'Une photo prise de biais est redressée ; les trous visibles sont proposés à moins de 1,5 mm ; le résultat égale le recalcul ; la série et sa photo sont gardées')
def f30(nav):
    ph = photos(); v = ph['verite']['biais']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    p.tap('#btn-photo'); p.wait_for_selector('#btn-photo-choisir')
    donner_photo(s, ph['dossier'] / 'biais.png')
    e = etat_photo(s)
    verifier(e['redresse'] is True, 'la photo doit être redressée')
    visibles = v['clairs'] + [v['sombreSurClair']]
    verifier(len(e['impacts']) == len(visibles), f'{len(e["impacts"])} impacts proposés pour {len(visibles)} trous visibles')
    ecart = max(plus_proche(e['impacts'], q) for q in visibles)
    verifier(ecart < 1.5, f'impact proposé à {ecart:.2f} mm de la vérité')
    verifier(plus_proche(e['impacts'], v['noirSurNoir']) > 5, 'le trou noir sur noir ne doit pas être inventé')
    verifier('hors de cette vue' in p.inner_text('#photo-resume'), 'l\'impact hors de la vue de près doit être annoncé')
    preuve = s.capture('F30_photo_correction')
    p.select_option('#photo-calibre', '9')     # la taille des trous choisie ici doit servir au score
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#val-impacts') == str(len(visibles)), 'nombre d\'impacts du résultat')
    attendu = max(math.hypot(a['x'] - b['x'], a['y'] - b['y']) for a in visibles for b in visibles)
    lu = nombre(p.inner_text('#val-groupement'))
    verifier(abs(lu - attendu) <= 2, f'groupement affiché {lu} mm, recalculé {attendu:.1f} mm')
    verifier('d\'après une photo' in p.inner_text('main'), 'le résultat doit dire qu\'il vient d\'une photo')
    verifier(not p.query_selector('#bandeau-simule'), 'une photo n\'est pas un tir simulé')
    verifier('Compté au centre du trou' not in p.inner_text('#val-mouches'), 'le score doit tenir compte de la taille des trous choisie')
    verifier(p.query_selector('#sens-photo') is not None, 'le réglage doit rappeler qu\'il suppose la photo à l\'endroit')
    p.wait_for_function("document.querySelector('#photo-serie img') && document.querySelector('#photo-serie img').naturalWidth > 100")
    verifier(len(p.query_selector_all('#photo-serie .marque')) == len(visibles), 'marques sur la photo gardée')
    s.capture('F30_photo_resultat', pleine=True)
    p.reload(); p.wait_for_selector('#val-impacts')
    p.wait_for_function("document.querySelector('#photo-serie img') && document.querySelector('#photo-serie img').naturalWidth > 100")
    p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]')
    verifier('Photo' in p.inner_text('[data-serie]'), 'étiquette « Photo » dans la liste')
    s.sans_erreur(); s.fermer()
    return f'{len(visibles)} impacts proposés pour {len(visibles)} trous visibles, écart maximal {ecart:.2f} mm ; groupement {lu} mm pour {attendu:.1f} recalculé ; photo gardée et retrouvée après rechargement', preuve


@essai('F31', 'Photo : corriger du doigt', 'Toucher un rond le retire ; « Annuler » le remet ; toucher près d\'un trou ajoute un impact ramené sur son centre ; toucher ailleurs l\'ajoute là ; au clavier, Entrée retire')
def f31(nav):
    ph = photos(); v = ph['verite']['biais']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    donner_photo(s, ph['dossier'] / 'biais.png')
    n = len(etat_photo(s)['impacts']); cible = {'x': 60, 'y': 20}
    verifier(p.get_attribute('#btn-photo-annuler', 'aria-disabled') == 'true', '« Annuler » inactif avant tout geste')
    toucher_mm(s, 60, 20)
    e = etat_photo(s)
    verifier(len(e['impacts']) == n - 1 and plus_proche(e['impacts'], cible) > 5, 'toucher un rond doit le retirer')
    p.tap('#btn-photo-annuler')
    e = etat_photo(s)
    verifier(len(e['impacts']) == n and plus_proche(e['impacts'], cible) < 1.5, '« Annuler » doit remettre l\'impact')
    toucher_mm(s, 60, 20); toucher_mm(s, 62.5, 21.5)
    e = etat_photo(s)
    ramene = plus_proche(e['impacts'], cible)
    verifier(len(e['impacts']) == n and ramene < 1 and e['impacts'][-1]['origine'] == 'manuel', f'un toucher à 3 mm du trou doit être ramené sur son centre (écart {ramene:.2f} mm)')
    toucher_mm(s, v['noirSurNoir']['x'], v['noirSurNoir']['y'])
    e = etat_photo(s)
    libre = plus_proche(e['impacts'], v['noirSurNoir'])
    verifier(len(e['impacts']) == n + 1 and libre < 1.5, f'un toucher loin de tout trou vu doit ajouter l\'impact là (écart {libre:.2f} mm)')
    verifier(p.inner_text('#btn-photo-valider') == f'Valider {n + 1} impacts', 'le bouton doit annoncer le nombre d\'impacts')
    p.tap('#btn-photo-vue')
    verifier(etat_photo(s)['vue']['large'] and p.inner_text('#btn-photo-vue') == 'Voir de près' and len(p.query_selector_all('#photo-marques .marque')) == n + 1, 'vue large : toutes les marques visibles')
    p.tap('#btn-photo-vue')
    # Cible photographiée de travers : un quart de tour vers la droite déplace chaque impact de (x, y) à (-y, x) ; quatre quarts ramènent tout.
    avant = etat_photo(s)['impacts']
    p.tap('#btn-photo-tourner'); apres = etat_photo(s)
    verifier(apres['quarts'] == 1 and all(abs(a['xMm'] + b['yMm']) < 0.01 and abs(a['yMm'] - b['xMm']) < 0.01 for a, b in zip(apres['impacts'], avant)), 'le quart de tour doit tourner les impacts avec la photo')
    for _ in range(3):
        p.tap('#btn-photo-tourner')
    verifier(all(abs(a['xMm'] - b['xMm']) < 0.01 and abs(a['yMm'] - b['yMm']) < 0.01 for a, b in zip(etat_photo(s)['impacts'], avant)), 'quatre quarts de tour doivent tout ramener')
    for _ in range(4):
        p.tap('#btn-photo-annuler')
    e = etat_photo(s)
    verifier(e['quarts'] == 0 and all(abs(a['xMm'] - b['xMm']) < 0.01 and abs(a['yMm'] - b['yMm']) < 0.01 for a, b in zip(e['impacts'], avant)), '« Annuler » doit défaire chaque quart de tour')
    p.tap('#btn-photo-tourner'); p.tap('#btn-photo-annuler')
    e = etat_photo(s)
    verifier(e['quarts'] == 0 and len(e['impacts']) == n + 1 and all(abs(a['xMm'] - b['xMm']) < 0.01 and abs(a['yMm'] - b['yMm']) < 0.01 for a, b in zip(e['impacts'], avant)), 'un quart de tour puis « Annuler » doit ramener la photo et les impacts')
    verifier('C50' in p.inner_text('#photo-cible') and 'haut' in p.inner_text('#photo-cible'), 'l\'écran doit rappeler la cible choisie et le sens')
    p.focus('#photo-marques .marque'); p.keyboard.press('Enter')
    verifier(len(etat_photo(s)['impacts']) == n, 'au clavier, Entrée sur un rond doit le retirer')
    p.select_option('#photo-calibre', '9')
    e = etat_photo(s)
    verifier(e['calibreMm'] == 9 and len(e['impacts']) == n and all(m['origine'] == 'detecte' for m in e['impacts']), 'changer la taille des trous doit refaire la proposition')
    preuve = s.capture('F31_photo_retouches')
    p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    verifier(etat_photo(s) is None, '« Choisir une autre photo » doit repartir de zéro')
    s.sans_erreur(); s.fermer()
    return f'retrait, annulation, ajout ramené sur le trou ({ramene:.2f} mm), ajout libre ({libre:.2f} mm), vue large, quart de tour (4 fois : retour au départ ; annulé par « Annuler »), rappel de la cible et du sens, retrait au clavier, changement de taille des trous', preuve


@essai('F32', 'Photo : refus et cas limites', 'Un fichier qui n\'est pas une image, un gros plan où le rond sort du cadre, une photo prise de côté : message qui dit quoi faire ; une cible neuve : aucun impact inventé, rien à valider')
def f32(nav):
    ph = photos(); d = ph['dossier']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir')
    conseils = p.inner_text('.conseils')
    verifier('fond clair' in conseils and 'Sans ombre sur le rond noir' in conseils, f'les conseils de prise de vue doivent parler du fond clair et de l\'ombre : « {conseils} »')
    vus = []
    for fichier, morceau in (('pas_une_photo.txt', 'lire ce fichier'), ('gros_plan.png', 'pas en entier'), ('de_cote.png', 'trop de biais')):
        donner_photo(s, d / fichier, attendre=False)
        p.wait_for_function(f"(() => {{ const m = document.querySelector('#photo-etat'); return m && !m.hidden && m.textContent.includes({json.dumps(morceau)}); }})()", timeout=30000)
        verifier(p.inner_text('#btn-photo-choisir') == 'Choisir une autre photo' and p.get_attribute('#btn-photo-choisir', 'aria-disabled') is None, 'après un refus, on doit pouvoir choisir une autre photo')
        vus.append(f'{fichier} : « {p.inner_text("#photo-etat")} »')
    s.erreurs.clear()
    donner_photo(s, d / 'neuve.png')
    e = etat_photo(s)
    verifier(len(e['impacts']) == 0, f'{len(e["impacts"])} impacts inventés sur une cible neuve')
    verifier('aucun impact' in p.inner_text('#photo-resume') and p.get_attribute('#btn-photo-valider', 'aria-disabled') == 'true', 'cible neuve : rien à valider, et l\'appli le dit')
    verifier('C50' in p.inner_text('#photo-resume') and 'change de cible' in p.inner_text('#photo-resume'), f'sans impact, l\'appli doit rappeler la cible choisie et dire quoi faire si ce n\'est pas elle : « {p.inner_text("#photo-resume")} »')
    p.tap('#btn-photo-valider', force=True); p.wait_for_timeout(300)   # bouton annoncé inactif : le toucher est forcé pour vérifier qu'il ne fait rien
    verifier(p.query_selector('#photo-toile') is not None, 'valider sans impact ne doit rien faire')
    preuve = s.capture('F32_photo_cible_neuve')
    verifier(not s.erreurs, f'erreurs : {s.erreurs[:3]}'); s.fermer()
    return ' ; '.join(vus) + ' ; cible neuve : aucun impact proposé, « Valider » inactif', preuve


@essai('F33', 'Photo d\'une vraie cible', 'Sur une photo de vraie cible tirée (trous à fond clair) : cible trouvée, photo redressée, impacts proposés, série gardée')
def f33(nav):
    fichier = RACINE / 'replica' / 'cibles-reelles' / 'IMG_4331.jpg'
    if not fichier.exists():
        raise NonLance('les photos de vraies cibles sont privées : elles ne sont pas sur cette machine')
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    t0 = time.time(); donner_photo(s, fichier); duree = time.time() - t0
    e = etat_photo(s)
    verifier(e['redresse'] is True, 'photo réelle redressée')
    n = len(e['impacts'])
    verifier(n >= 15, f'{n} impacts proposés seulement')
    preuve = None   # la photo est privée : aucune capture gardée
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#val-impacts') == str(n), 'résultat de la photo réelle')
    s.sans_erreur(); s.fermer()
    return f'photo réelle analysée en {duree:.1f} s : redressée, {n} impacts proposés dont {sum(1 for m in e["impacts"] if m["doute"])} à vérifier, série gardée. Le nombre réel de trous n\'est pas connu : ce n\'est pas une mesure de justesse', preuve


@essai('F34', 'Nom et version à l\'écran', 'L\'accueil affiche le nom de l\'appli et sa version, pour savoir sur le téléphone quelle version est installée')
def f34(nav):
    version = json.loads((RACINE / 'package.json').read_text())['version']
    attendu = 'Mouche · version ' + re.sub(r'^(\d+\.\d+)\.0', r'\1', version).replace('-beta.', ' bêta ')
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    lu = p.inner_text('#version')
    verifier(lu == attendu, f'« {lu} » au lieu de « {attendu} »')
    verifier(p.evaluate('window.tir.version') == version, 'version du code')
    s.sans_erreur(); s.fermer()
    return f'accueil : « {lu} »', None


@essai('F35', 'Onglets en très gros texte', 'Texte à 200 %, à 320 × 568 et 390 × 844 : chaque nom d\'onglet se lit en entier, rien ne déborde ; à taille normale la barre garde sa hauteur')
def f35(nav):
    constats = []
    for w, h in ((320, 568), (390, 844)):
        s = Session(nav, viewport={'width': w, 'height': h}); p = s.ouvrir(); s.choisir('c50')
        normale = p.eval_on_selector('.onglets a', 'e => e.getBoundingClientRect().height')
        verifier(normale <= 68, f'barre de {normale} px à taille normale')
        p.evaluate("document.documentElement.style.fontSize = '200%'"); p.wait_for_timeout(200)
        mesures = p.evaluate("""() => [...document.querySelectorAll('.onglets a')].map((a) => { const s = a.querySelector('span'), ra = a.getBoundingClientRect(), rs = s.getBoundingClientRect();
            return { nom: s.textContent, coupe: s.scrollWidth > s.clientWidth + 1 || rs.bottom > ra.bottom + 1 || rs.right > ra.right + 1 || rs.left < ra.left - 1 || a.scrollHeight > a.clientHeight + 1 }; })""")
        coupes = [m['nom'] for m in mesures if m['coupe']]
        verifier(not coupes, f'{w} × {h} : noms d\'onglet coupés : {coupes}')
        verifier(depasse(p) <= 0, f'{w} × {h} : la page déborde en largeur de {depasse(p)} points')
        constats.append(f'{w} × {h} : 4 noms lisibles en entier')
        s.fermer()
    return ' ; '.join(constats), None


# --- Matériel : armes, munitions, carnet de tir ------------------------------------------------

MOIS_FR = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']


def lire_fiches(s, magasin):
    return s.page.evaluate("""(nom) => new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => {
        const q = d.result.transaction(nom).objectStore(nom).getAll(); q.onsuccess = () => { d.result.close(); ok(q.result); }; }; })""", magasin)


TITRES = {'tir': 'Tir', 'progression': 'Progression', 'materiel': 'Matériel', 'minuteur': 'Minuteur'}


def titre_ecran(p):
    return p.evaluate("(document.querySelector('main h1') || {}).textContent || ''")


def toucher_onglet(p, onglet):
    """Touche un onglet et attend que son écran soit dessiné. L'adresse change dès le toucher, l'écran un peu après :
    à l'adresse réelle, relire la page aussitôt donnait le texte de l'écran d'avant."""
    p.tap(f'nav a[href="#/{onglet}"]')
    p.wait_for_function(f"window.tir.etat().route === '#/{onglet}' && (document.querySelector('main h1') || {{}}).textContent === {json.dumps(TITRES[onglet])}")


def aller_materiel(s):
    p = s.page
    p.evaluate("location.hash = '#/materiel'")
    p.wait_for_function("window.tir.etat().route === '#/materiel'"); p.wait_for_selector('#btn-arme-ajouter')


def aller_minuteur(s):
    p = s.page
    p.evaluate("location.hash = '#/minuteur'")
    p.wait_for_function("window.tir.etat().route === '#/minuteur'"); p.wait_for_selector('#liste-epreuves')


def fermee(p):
    p.wait_for_function("!document.querySelector('[role=dialog]')")


def supprimer_fiche(p):
    """Supprime la fiche ouverte : deux touchers, le premier demande confirmation."""
    p.wait_for_selector('[role=dialog] [data-action="supprimer"]')
    p.tap('[role=dialog] [data-action="supprimer"]'); p.wait_for_function("document.querySelector('[role=dialog] [data-action=supprimer]').dataset.sur === '1'")
    p.tap('[role=dialog] [data-action="supprimer"]'); fermee(p)


def creer_arme(s, nom, distance='25', calibre='5.6', clic='0.25|moa', lot=None):
    p = s.page
    p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom')
    p.fill('#fiche-arme-nom', nom); p.fill('#fiche-arme-distance', distance)
    p.select_option('#fiche-arme-clic', clic); p.select_option('#fiche-arme-calibre', calibre)
    if lot:
        p.select_option('#fiche-arme-lot', lot)
    p.tap('[role=dialog] [data-action="garder"]'); fermee(p)


def creer_lot(s, nom, stock, seuil='', calibre='5.6'):
    p = s.page
    p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom')
    p.fill('#lot-nom', nom); p.fill('#lot-stock', str(stock)); p.fill('#lot-seuil', str(seuil)); p.select_option('#lot-calibre', calibre)
    p.tap('[role=dialog] [data-action="garder"]'); fermee(p)


def serie_photo(s, fichier, coups=None):
    """Garde une série d'après une photo ; rend le nombre d'impacts retenus."""
    p = s.page
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir')
    donner_photo(s, fichier)
    if coups is not None:
        p.fill('#photo-coups', str(coups))
    n = len(etat_photo(s)['impacts'])
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    return n


@essai('F36', 'Matériel : armes', 'On ajoute plusieurs armes ; la première devient l\'arme par défaut ; on en change, on la modifie, on la supprime ; le résultat d\'une série nomme son arme et la garde')
def f36(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); aller_materiel(s)
    verifier('Aucune arme' in p.inner_text('main') and s.etat()['arme'] is None, 'au départ : aucune arme')
    p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom')
    p.tap('[role=dialog] [data-action="garder"]')
    verifier('Donne un nom' in p.inner_text('[role=dialog]') and p.get_attribute('#fiche-arme-nom', 'aria-invalid') == 'true', 'une arme sans nom doit être refusée, avec la marche à suivre')
    p.fill('#fiche-arme-nom', 'Carabine A'); p.fill('#fiche-arme-distance', 'loin'); p.tap('[role=dialog] [data-action="garder"]')
    verifier('entre 1 et 1000' in p.inner_text('[role=dialog]'), 'une distance illisible doit être refusée')
    p.fill('#fiche-arme-distance', '50'); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    a = s.etat()['arme']
    verifier(a and a['nom'] == 'Carabine A' and a['distanceM'] == 50, f'la première arme doit devenir l\'arme par défaut : {a}')
    verifier('Par défaut' in p.inner_text('[data-arme]'), 'la liste doit marquer l\'arme par défaut')
    creer_arme(s, 'Pistolet B', distance='1 000', calibre='9')
    verifier(next(f for f in lire_fiches(s, 'armes') if f['nom'] == 'Pistolet B')['distanceM'] == 1000, 'une distance écrite « 1 000 », avec une espace, doit être comprise')
    verifier(s.etat()['arme']['nom'] == 'Carabine A' and len(p.query_selector_all('[data-arme]')) == 2, 'une deuxième arme ne doit pas prendre la place de la première')
    # Un nom fait de signes de balisage s'affiche tel quel, sans rien ajouter à la page.
    piege = 'Arme <b>"x"</b> & <img src=x>'
    creer_arme(s, piege)
    verifier(piege in p.inner_text('main') and not p.query_selector('main b, main img') and len(p.query_selector_all('[data-arme]')) == 3, 'un nom contenant des signes de balisage doit s\'afficher tel quel')
    p.tap('[data-arme] >> text=Arme <b>'); p.wait_for_selector('#fiche-arme-nom')
    verifier(p.input_value('#fiche-arme-nom') == piege, f'nom relu dans la fiche : {p.input_value("#fiche-arme-nom")}')
    supprimer_fiche(p)
    verifier(len(p.query_selector_all('[data-arme]')) == 2, 'l\'arme au nom piège doit se supprimer comme une autre')
    # « Enregistrer et prendre par défaut » garde aussi ce qui vient d'être saisi dans la fiche.
    p.tap('[data-arme] >> text=Pistolet B'); p.wait_for_selector('[role=dialog] [data-action="defaut"]')
    p.fill('#fiche-arme-distance', '20'); p.tap('[role=dialog] [data-action="defaut"]'); fermee(p)
    verifier(s.etat()['arme']['nom'] == 'Pistolet B' and s.etat()['arme']['calibreMm'] == 9 and s.etat()['arme']['distanceM'] == 20 and 'arme par défaut' in p.inner_text('main'), f'changement d\'arme par défaut, saisie en cours gardée : {s.etat()["arme"]}')
    p.tap('[data-arme] >> text=Pistolet B'); p.wait_for_selector('#fiche-arme-distance')
    verifier(not p.query_selector('[role=dialog] [data-action="defaut"]'), 'l\'arme par défaut ne doit pas proposer de le devenir')
    # Deux armes ne peuvent pas porter le même nom ; le message du nom disparaît quand le nom est corrigé.
    p.fill('#fiche-arme-nom', 'carabine a'); p.tap('[role=dialog] [data-action="garder"]')
    verifier('déjà une arme de ce nom' in p.inner_text('[role=dialog]') and p.get_attribute('#fiche-arme-nom', 'aria-describedby') == 'fiche-arme-nom-erreur', 'un nom déjà pris doit être refusé, le message relié à son champ')
    p.fill('#fiche-arme-nom', 'Pistolet B'); p.fill('#fiche-arme-distance', '0'); p.tap('[role=dialog] [data-action="garder"]')
    visibles = p.eval_on_selector_all('[role=dialog] .erreur', 'els => els.filter(e => !e.hidden).map(e => e.textContent)')
    verifier(len(visibles) == 1 and 'entre 1 et 1000' in visibles[0] and p.get_attribute('#fiche-arme-nom', 'aria-invalid') is None, f'une fois le nom corrigé, seul le message de la distance doit rester : {visibles}')
    p.fill('#fiche-arme-distance', '15'); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    verifier(s.etat()['arme']['distanceM'] == 15, 'modifier l\'arme par défaut doit valoir pour les prochaines séries')
    preuve = s.capture('F36_armes', pleine=True)
    p.reload(); p.wait_for_selector('[data-arme]')
    lignes = p.eval_on_selector_all('[data-arme]', 'els => els.map(e => e.innerText)')
    verifier(len(lignes) == 2 and any('Pistolet B' in l and 'Par défaut' in l and '15 m' in l for l in lignes) and s.etat()['arme']['nom'] == 'Pistolet B', f'après rechargement : {lignes}')
    p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#btn-essai'); s.essai_pret(); s.tirer(3); s.terminer()
    route = s.etat()['route']
    texte = p.inner_text('#arme-serie')
    verifier('Pistolet B' in texte and '15 m' in texte and '9 mm' in texte, f'le résultat doit nommer l\'arme de la série : « {texte} »')
    aller_materiel(s)
    p.tap('[data-arme] >> text=Pistolet B'); p.wait_for_selector('[role=dialog] [data-action="supprimer"]')
    p.tap('[role=dialog] [data-action="supprimer"]')
    verifier(p.query_selector('[role=dialog]') and 'Confirmer la suppression' in p.inner_text('[role=dialog] [data-action="supprimer"]') and len(lire_fiches(s, 'armes')) == 2, 'un seul toucher ne doit pas supprimer : l\'appli demande confirmation')
    p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    verifier(len(p.query_selector_all('[data-arme]')) == 2, 'renoncer à la suppression doit garder l\'arme')
    p.tap('[data-arme] >> text=Pistolet B'); supprimer_fiche(p)
    verifier(s.etat()['arme']['nom'] == 'Carabine A' and len(p.query_selector_all('[data-arme]')) == 1, 'supprimer l\'arme par défaut doit rendre la main à l\'arme restante')
    verifier('« Carabine A » devient ton arme par défaut' in p.inner_text('main'), 'l\'annonce de suppression doit dire quelle arme devient l\'arme par défaut')
    p.evaluate(f"location.hash = '{route}'"); p.wait_for_selector('#arme-serie')
    verifier('Pistolet B' in p.inner_text('#arme-serie') and '15 m' in p.inner_text('#arme-serie'), 'une série déjà tirée doit garder son arme, même supprimée')
    aller_materiel(s)
    p.tap('[data-arme]'); supprimer_fiche(p)
    verifier(s.etat()['arme'] is None and 'Aucune arme' in p.inner_text('main') and lire_fiches(s, 'armes') == [], 'plus aucune arme après la dernière suppression')
    s.sans_erreur(); s.fermer()
    return 'nom vide et distance illisible refusés ; nom fait de signes de balisage affiché tel quel ; première arme par défaut ; deuxième arme ajoutée, prise par défaut, modifiée (15 m) ; retrouvées après rechargement ; résultat « ' + texte + ' » ; nom déjà pris refusé, message effacé une fois le champ corrigé ; suppression en deux touchers, annulable, qui annonce la nouvelle arme par défaut ; série inchangée après suppression de son arme ; plus d\'arme après la dernière suppression', preuve


@essai('F37', 'Matériel : munitions et stock', 'Le lot choisi dans la fiche de l\'arme baisse du nombre de coups à chaque série gardée, jamais sous zéro ; un tir simulé ne consomme rien ; l\'alerte de stock bas s\'affiche ; supprimer une série ne change pas le stock')
def f37(nav):
    ph = photos()
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); aller_materiel(s)
    p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom'); p.tap('[role=dialog] [data-action="garder"]')
    verifier('Donne un nom' in p.inner_text('[role=dialog]'), 'un lot sans nom doit être refusé')
    p.fill('#lot-nom', 'Lot A'); p.fill('#lot-stock', 'beaucoup'); p.tap('[role=dialog] [data-action="garder"]')
    verifier('nombre entier' in p.inner_text('[role=dialog]'), 'un stock illisible doit être refusé')
    p.fill('#lot-stock', '12'); p.fill('#lot-seuil', '-3'); p.tap('[role=dialog] [data-action="garder"]')
    verifier(p.query_selector('[role=dialog]') and 'nombre entier' in p.inner_text('[role=dialog]'), 'un seuil illisible doit être refusé')
    p.fill('#lot-seuil', '5'); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    lot = lire_fiches(s, 'munitions')[0]
    verifier(lot['stock'] == 12 and lot['seuil_alerte'] == 5 and '12 cartouches' in p.inner_text('[data-lot]') and 'Stock bas' not in p.inner_text('[data-lot]'), f'lot créé : {lot}')
    creer_arme(s, 'Carabine A', calibre='9', lot=lot['id'])
    verifier(s.etat()['arme']['munition_id'] == lot['id'], 'le lot choisi doit être celui de l\'arme par défaut')
    # Un tir simulé ne consomme rien.
    p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#btn-essai'); s.essai_pret(); s.tirer(3); s.terminer()
    verifier(lire_fiches(s, 'munitions')[0]['stock'] == 12 and not p.query_selector('#stock-serie'), 'un tir simulé ne doit pas toucher au stock')
    # Une série réelle (ici d'après une photo) : le stock baisse du nombre d'impacts retenus.
    n = serie_photo(s, ph['dossier'] / 'biais.png')
    texte = p.inner_text('#stock-serie')
    verifier(n == 7 and f'{n} cartouches sorties du lot « Lot A »' in texte and f'Il en restait {12 - n}' in texte, f'résultat : « {texte} »')
    verifier(lire_fiches(s, 'munitions')[0]['stock'] == 12 - n, f'stock après la série : {lire_fiches(s, "munitions")[0]["stock"]}')
    verifier(p.query_selector('#stock-bas') and f'il reste aujourd\'hui {12 - n} cartouches' in p.inner_text('#stock-bas'), 'à 5 cartouches pour un seuil de 5, l\'alerte de stock bas doit s\'afficher')
    preuve = s.capture('F37_stock_bas', pleine=True)
    aller_materiel(s)
    verifier('Stock bas' in p.inner_text('[data-lot]') and '5 cartouches' in p.inner_text('[data-lot]'), 'la liste des lots doit signaler le stock bas')
    # Le stock ne passe jamais sous zéro ; le nombre de coups annoncé, s'il est donné, est celui qui sort du stock.
    serie_photo(s, ph['dossier'] / 'biais.png', coups=9)
    verifier(lire_fiches(s, 'munitions')[0]['stock'] == 0 and '9 coups, mais le lot « Lot A » n\'avait plus que 5 cartouches' in p.inner_text('#stock-serie') and 'est vide' in p.inner_text('#stock-bas'), f'stock après la deuxième série : « {p.inner_text("#stock-serie")} »')
    verifier('9 coups annoncés, 7 impacts retenus' in p.inner_text('#coups-serie'), f'coups annoncés : « {p.inner_text("#coups-serie")} »')
    p.tap('#btn-supprimer'); p.wait_for_selector('[role=dialog]')
    verifier('Le stock de munitions ne change pas' in p.inner_text('[role=dialog]'), 'la suppression doit dire que le stock ne change pas')
    p.tap('[role=dialog] [data-action="supprimer"]'); p.wait_for_function("window.tir.etat().route === '#/progression'")
    verifier(lire_fiches(s, 'munitions')[0]['stock'] == 0, 'supprimer une série ne doit pas rendre de cartouches')
    aller_materiel(s)
    verifier('Vide' in p.inner_text('[data-lot]'), 'un lot à zéro doit être marqué « Vide »')
    p.tap('[data-lot]'); p.wait_for_selector('#lot-stock'); p.fill('#lot-stock', '1 050'); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    verifier(lire_fiches(s, 'munitions')[0]['stock'] == 1050, 'un stock écrit « 1 050 », avec une espace, doit être compris')
    p.tap('[data-lot]'); p.wait_for_selector('#lot-stock'); p.fill('#lot-stock', '50'); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    verifier('50 cartouches' in p.inner_text('[data-lot]') and 'Stock bas' not in p.inner_text('[data-lot]'), 'un stock corrigé à la main doit lever l\'alerte')
    p.tap('[data-lot]'); supprimer_fiche(p)
    verifier(s.etat()['arme']['munition_id'] is None and lire_fiches(s, 'armes')[0]['munition_id'] is None and 'Aucun lot' in p.inner_text('main'), 'supprimer un lot doit le détacher de l\'arme')
    verifier('« Carabine A » ne suit plus de stock' in p.inner_text('main'), 'l\'annonce doit dire quelle arme ne suit plus de stock')
    serie_photo(s, ph['dossier'] / 'biais.png')
    verifier(not p.query_selector('#stock-serie'), 'sans lot, aucune sortie de stock ne doit être annoncée')
    s.sans_erreur(); s.fermer()
    return f'saisies illisibles refusées ; tir simulé : stock inchangé (12) ; série réelle de {n} impacts : stock {12 - n}, alerte de stock bas ; 9 coups annoncés pour 5 cartouches : stock 0, jamais négatif, et l\'écran le dit ; lot à zéro marqué « Vide » ; « 1 050 » compris ; suppression de la série : stock inchangé ; stock corrigé à 50 : alerte levée ; lot supprimé : arme détachée', preuve


def plus_mois(jour, n):
    """Même jour n mois plus tard (ou plus tôt) ; le 31 d'un mois plus court devient son dernier jour."""
    import calendar, datetime
    total = jour.year * 12 + jour.month - 1 + n
    a, m = divmod(total, 12)
    return datetime.date(a, m + 1, min(jour.day, calendar.monthrange(a, m + 1)[1]))


def jour_fr(jour):
    return f'{"1er" if jour.day == 1 else jour.day} {MOIS_FR[jour.month - 1]} {jour.year}'


def creer_seance(s, jour, controlee=True, lieu='', attendre=True):
    p = s.page
    p.tap('#btn-seance-ajouter'); p.wait_for_selector('#seance-date')
    p.fill('#seance-date', jour.isoformat()); p.fill('#seance-lieu', lieu)
    if p.is_checked('#seance-controlee') != controlee:
        p.tap('#seance-controlee')
    p.tap('[role=dialog] [data-action="garder"]')
    if attendre:
        fermee(p)


@essai('F38', 'Carnet de tir', 'Le carnet compte les séances contrôlées qui valent pour une première demande (3 en douze mois, espacées de deux mois), donne la prochaine date utile et la date limite, suit la dernière pratique, et dit d\'où vient la règle')
def f38(nav):
    import datetime
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); aller_materiel(s)
    auj = datetime.date.fromisoformat(p.evaluate("(() => { const d = new Date(), z = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}`; })()"))
    note = p.inner_text('#carnet-note')
    verifier('Ton club et la préfecture font foi' in note and 'n\'est plus un document officiel' in note, f'note du carnet : « {note} »')
    verifier(not p.is_visible('#carnet-source'), 'la règle détaillée doit être repliée au départ')
    p.tap('#carnet-regle summary')
    source = p.inner_text('#carnet-source')
    verifier('28 avril 2020' in source and 'article 3' in source and 'Règle lue le' in source and '3 séances contrôlées en douze mois' in source, f'origine de la règle : « {source} »')
    verifier('Aucune séance contrôlée' in p.inner_text('#carnet-resume') and 'Il en faut 3' in p.inner_text('#carnet-resume'), 'carnet vide')
    creer_seance(s, auj + datetime.timedelta(days=3), attendre=False)
    verifier(p.query_selector('[role=dialog]') and 'dans le futur' in p.inner_text('[role=dialog]'), 'une date future doit être refusée')
    p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    j7, j4, j1 = plus_mois(auj, -7), plus_mois(auj, -4), plus_mois(auj, -1)
    creer_seance(s, j7, lieu='Stand du club'); creer_seance(s, j1)
    texte = p.inner_text('#carnet-resume')
    verifier('2 séances contrôlées comptent sur 3' in texte and jour_fr(plus_mois(j1, 2)) in texte, f'deux séances : « {texte} »')
    creer_seance(s, j4)
    texte3 = p.inner_text('#carnet-resume')
    limite = plus_mois(j7, 12) - datetime.timedelta(days=1)
    verifier('Les 3 séances contrôlées y sont' in texte3 and jour_fr(limite) in texte3, f'trois séances, limite attendue le {jour_fr(limite)} : « {texte3} »')
    preuve = s.capture('F38_carnet', pleine=True)
    proche = j1 + datetime.timedelta(days=10)
    creer_seance(s, proche)
    verifier('Les 3 séances contrôlées y sont' in p.inner_text('#carnet-resume') and jour_fr(limite) in p.inner_text('#carnet-resume'), 'une séance de plus, trop proche, ne doit rien changer au compte')
    # On retire la séance du milieu : il n'en reste que deux qui comptent, la plus récente étant trop proche de la précédente.
    p.tap(f'[data-seance] >> text={jour_fr(j4)}'); supprimer_fiche(p)
    texte2 = p.inner_text('#carnet-resume')
    verifier('2 séances contrôlées comptent sur 3' in texte2 and '1 séance contrôlée ne compte pas' in texte2 and jour_fr(plus_mois(j1, 2)) in texte2, f'séance trop proche : « {texte2} »')
    # Une séance non contrôlée ne compte pas, mais c'est une pratique ; une séance de plus de douze mois ne compte plus.
    hier = auj - datetime.timedelta(days=1)
    creer_seance(s, hier, controlee=False); creer_seance(s, plus_mois(auj, -13))
    texte4 = p.inner_text('#carnet-resume')
    verifier('2 séances contrôlées comptent sur 3' in texte4 and f'Dernière pratique : {jour_fr(hier)}' in texte4, f'non contrôlée et trop ancienne : « {texte4} »')
    p.reload(); p.wait_for_selector('[data-seance]')
    verifier(len(p.query_selector_all('[data-seance]')) == 5 and p.inner_text('#carnet-resume') == texte4 and 'Stand du club' in p.inner_text('main'), 'le carnet doit être retrouvé à l\'identique après rechargement')
    # Pratique régulière : avec une seule séance vieille de onze mois, l'appli prévient avant les douze mois.
    for _ in range(5):
        p.tap('[data-seance]'); supprimer_fiche(p)
    j11 = plus_mois(auj, -11)
    creer_seance(s, j11, controlee=False)
    texte5 = p.inner_text('#carnet-resume')
    verifier('Attention' in texte5 and jour_fr(plus_mois(j11, 12)) in texte5 and 'alerte' in p.get_attribute('#carnet-resume', 'class'), f'alerte de pratique : « {texte5} »')
    s.sans_erreur(); s.fermer()
    # Cas à date fixée, avec l'horloge du navigateur réglée : ceux que le contre-essai de la bêta 4 a trouvés.
    def carnet_le(jour, seances):
        s2 = Session(nav); s2.page.clock.set_fixed_time(f'{jour}T10:00:00'); p2 = s2.ouvrir(); s2.choisir('c50'); aller_materiel(s2)
        for d, controlee in seances:
            creer_seance(s2, datetime.date.fromisoformat(d), controlee=controlee)
        texte = p2.inner_text('#carnet-resume'); s2.sans_erreur(); s2.fermer()
        return texte
    sortante = carnet_le('2026-12-27', [('2026-01-10', True), ('2026-11-20', True)])
    verifier('2 séances contrôlées comptent sur 3' in sortante and 'à partir du 20 janvier 2027' in sortante and 'la séance du 10 janvier 2026 aura plus de douze mois le 10 janvier 2027' in sortante and 'Il te faudra 2 séances de plus, et non 1' in sortante, f'séance qui va sortir des douze mois : « {sortante} »')
    bissextile = carnet_le('2025-02-28', [('2024-02-29', True), ('2024-05-02', True), ('2024-07-05', True)])
    verifier('Les 3 séances contrôlées y sont' in bissextile and 'jusqu\'au 28 février 2025' in bissextile, f'séance un 29 février, vue le 28 février de l\'année suivante : « {bissextile} »')
    lendemain = carnet_le('2025-03-01', [('2024-02-29', True), ('2024-05-02', True), ('2024-07-05', True)])
    verifier('2 séances contrôlées comptent sur 3' in lendemain and 'dès aujourd\'hui' in lendemain, f'le lendemain du dernier jour annoncé : « {lendemain} »')
    depasse = carnet_le('2026-12-27', [('2025-10-01', False)])
    verifier('Dernière pratique : 1er octobre 2025' in depasse and 'plus de douze mois' in depasse and 'd\'ici le' not in depasse, f'plus de douze mois sans pratique : « {depasse} »')
    return f'date future refusée ; 2 séances : prochaine utile le {jour_fr(plus_mois(j1, 2))} ; 3 séances espacées : valables jusqu\'au {jour_fr(limite)} (recalculé à part) ; séance trop proche non comptée ; non contrôlée = pratique ; plus de douze mois = ne compte plus ; retrouvé après rechargement ; alerte à onze mois sans pratique ; note visible, règle et sources repliées ; à date fixée : séance qui sortira des douze mois (« 2 séances de plus, et non 1 »), 29 février (dernier jour le 28 février 2025, puis « dès aujourd\'hui » le 1er mars), plus de douze mois sans pratique dit comme tel', preuve


V1_MAGASINS = """(b) => { b.createObjectStore('reglages', { keyPath: 'cle' }); b.createObjectStore('cible_modeles', { keyPath: 'id' }); b.createObjectStore('armes', { keyPath: 'id' });
    b.createObjectStore('munitions', { keyPath: 'id' }); b.createObjectStore('seances', { keyPath: 'id' }).createIndex('date_locale', 'date_locale');
    b.createObjectStore('matchs', { keyPath: 'id' }).createIndex('seance_id', 'seance_id'); const s = b.createObjectStore('series', { keyPath: 'id' });
    s.createIndex('seance_id', 'seance_id'); s.createIndex('debut_le', 'debut_le'); b.createObjectStore('impacts', { keyPath: 'id' }).createIndex('serie_id', 'serie_id');
    b.createObjectStore('carnet_tirs', { keyPath: 'id' }); b.createObjectStore('minuteur_programmes', { keyPath: 'id' }); }"""


def base_v1(s, reglages):
    """Fabrique, avant d'ouvrir l'appli, une base au format de la version 1 avec les réglages donnés."""
    p = s.page
    p.goto(BASE + 'css/jetons.css')     # même adresse que l'appli, sans la lancer
    p.evaluate("""([magasins, reglages]) => new Promise((ok, ko) => { const d = indexedDB.open('tir', 1);
        d.onupgradeneeded = () => (0, eval)('(' + magasins + ')')(d.result);
        d.onsuccess = () => { const b = d.result, t = b.transaction('reglages', 'readwrite');
            for (const [cle, valeur] of Object.entries(reglages)) t.objectStore('reglages').put({ cle, valeur, modifie_le: '2026-12-20T10:00:00.000Z' });
            t.oncomplete = () => { b.close(); ok(true); }; t.onerror = () => ko(t.error); };
        d.onerror = () => ko(d.error); })""", [V1_MAGASINS, reglages])


def ecrire_reglage(s, cle, valeur):
    """Écrit un réglage directement dans la base, comme le ferait une page d'une version précédente."""
    s.page.evaluate("""([cle, valeur]) => new Promise((ok, ko) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const b = d.result, t = b.transaction('reglages', 'readwrite');
        t.objectStore('reglages').put({ cle, valeur, modifie_le: new Date().toISOString() }); t.oncomplete = () => { b.close(); ok(true); }; t.onerror = () => ko(t.error); }; })""", [cle, valeur])


def deux_pages_ensemble(nav, base_url, ancienne, essais):
    """Ouvre deux pages au même instant sur une base qui porte l'arme sans nom d'une version précédente.
    Rend la liste des essais où il y a plus d'une fiche, ou deux armes en cours différentes."""
    rates = []
    for k in range(essais):
        ctx = nav.new_context(**{**TEL, 'service_workers': 'block'})
        a, b = ctx.new_page(), ctx.new_page()
        a.goto(base_url + 'css/jetons.css'); b.goto(base_url + 'css/jetons.css')
        a.evaluate("""([magasins, arme]) => new Promise((ok, ko) => { const d = indexedDB.open('tir', 1);
            d.onupgradeneeded = () => (0, eval)('(' + magasins + ')')(d.result);
            d.onsuccess = () => { const x = d.result, t = x.transaction('reglages', 'readwrite'); t.objectStore('reglages').put({ cle: 'arme', valeur: arme }); t.objectStore('reglages').put({ cle: 'cible_defaut', valeur: 'c50' });
                t.oncomplete = () => { x.close(); ok(true); }; t.onerror = () => ko(t.error); }; d.onerror = () => ko(d.error); })""", [V1_MAGASINS, ancienne])
        adresse = base_url + f'?graine={k}'
        for page in (a, b):      # le départ est donné aux deux pages sans attendre la première
            page.evaluate("(u) => { setTimeout(() => { location.href = u; }, 30); }", adresse)
        for page in (a, b):
            page.wait_for_function('window.tir && window.tir.etat && window.tir.etat().route', timeout=20000)
        fiches = a.evaluate("""() => new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const q = d.result.transaction('armes').objectStore('armes').getAll(); q.onsuccess = () => { d.result.close(); ok(q.result.map((f) => f.id)); }; }; })""")
        ids = [page.evaluate('window.tir.etat().arme && window.tir.etat().arme.id') for page in (a, b)]
        if len(fiches) != 1 or ids[0] != ids[1] or ids[0] != fiches[0]:
            rates.append({'essai': k + 1, 'fiches': len(fiches), 'armes': ids})
        ctx.close()
    return rates


def version_base(s):
    return s.page.evaluate("() => new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const v = d.result.version; d.result.close(); ok(v); }; })")


@essai('F39', 'Reprise de l\'arme des versions précédentes', 'Un téléphone qui a l\'arme unique, sans nom, des versions précédentes la retrouve en fiche « Mon arme », par défaut, sans doublon ; la version de la base ne change pas, pour qu\'une page restée dans l\'ancienne version continue de marcher')
def f39(nav):
    ancienne = {'clicValeur': 0.5, 'clicUnite': 'moa', 'distanceM': 50, 'calibreMm': 5.6}
    s = Session(nav); base_v1(s, {'arme': ancienne, 'cible_defaut': 'c50'}); p = s.ouvrir()
    fiches = lire_fiches(s, 'armes'); a = s.etat()['arme']
    verifier(version_base(s) == 1, f'la base doit rester en version 1 : {version_base(s)}')
    verifier(len(fiches) == 1 and fiches[0]['nom'] == 'Mon arme' and all(fiches[0][k] == v for k, v in ancienne.items()) and fiches[0]['munition_id'] is None, f'fiche créée : {fiches}')
    verifier(a and a['id'] == fiches[0]['id'] and a['nom'] == 'Mon arme' and all(a[k] == v for k, v in ancienne.items()), f'arme en cours : {a}')
    verifier(s.etat()['cible'] == 'c50', 'la cible choisie doit être gardée')
    verifier('Mon arme' in p.inner_text('#arme-en-cours') and not p.query_selector('#btn-changer-arme'), 'l\'accueil doit rappeler l\'arme en cours ; avec une seule arme, rien à changer')
    aller_materiel(s)
    ligne = p.inner_text('[data-arme]')
    verifier('Mon arme' in ligne and 'Par défaut' in ligne and '50 m' in ligne, f'Matériel : « {ligne} »')
    preuve = s.capture('F39_arme_reprise')
    p.reload(); p.wait_for_selector('[data-arme]')
    verifier(len(lire_fiches(s, 'armes')) == 1 and len(p.query_selector_all('[data-arme]')) == 1, 'une réouverture ne doit pas créer de doublon')
    # Une page restée dans une ancienne version réécrit l'arme sans identifiant : mêmes valeurs, puis une autre distance.
    ecrire_reglage(s, 'arme', ancienne); p.reload(); p.wait_for_selector('[data-arme]')
    verifier(len(lire_fiches(s, 'armes')) == 1 and s.etat()['arme']['id'] == a['id'], 'réglage réécrit sans identifiant, mêmes valeurs : la fiche doit être reprise, pas doublée')
    ecrire_reglage(s, 'arme', {**ancienne, 'distanceM': 25}); p.reload(); p.wait_for_selector('[data-arme]')
    fiches = lire_fiches(s, 'armes')
    verifier(len(fiches) == 1 and fiches[0]['distanceM'] == 25 and s.etat()['arme']['id'] == a['id'] and s.etat()['arme']['distanceM'] == 25, f'distance changée depuis une ancienne page : la fiche doit suivre, sans doublon : {fiches}')
    s.sans_erreur(); s.fermer()
    s = Session(nav); base_v1(s, {'cible_defaut': 'c50'}); p = s.ouvrir()
    verifier(lire_fiches(s, 'armes') == [] and s.etat()['arme'] is None and s.etat()['cible'] == 'c50' and not p.query_selector('#arme-en-cours'), 'sans arme dans l\'ancienne base, aucune fiche ne doit être créée')
    s.sans_erreur(); s.fermer()
    # Deux pages ouvertes au même instant sur l'arme d'une version précédente : une seule fiche, la même arme dans les deux.
    doublons = deux_pages_ensemble(nav, BASE, ancienne, 8)
    verifier(not doublons, f'deux pages ouvertes ensemble : {len(doublons)} essai(s) sur 8 avec deux fiches ou deux armes différentes : {doublons[:2]}')
    return 'base d\'une version précédente avec une arme sans nom : une fiche « Mon arme » (1/2 MOA, 50 m, .22 LR) par défaut, rappelée sur l\'accueil, cible gardée, base restée en version 1, pas de doublon à la réouverture ; réglage réécrit par une ancienne page : fiche reprise, puis mise à jour (25 m), sans doublon ; sans arme : aucune fiche ; deux pages ouvertes au même instant, 8 essais : une seule fiche à chaque fois', preuve


@essai('F40', 'Photo : coups annoncés et doublé probable', 'Deux balles nettement décalées sont comptées pour deux ; si le tireur annonce plus de coups que d\'impacts vus, l\'appli désigne le trou le plus grand et y pose le doublé ; « Annuler » le retire ; trop d\'impacts ou compte juste : l\'écran le dit')
def f40(nav):
    ph = photos(); v = ph['verite']['double']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    donner_photo(s, ph['dossier'] / 'double.png')
    e = etat_photo(s); n = len(e['impacts'])
    verifier(n == 8, f'{n} impacts proposés : 5 trous seuls + 2 pour le trou allongé + 1 pour les deux balles presque confondues')
    allonge = max(plus_proche(e['impacts'], q) for q in v['allonge'])
    verifier(allonge < 1.2 and sum(1 for m in e['impacts'] if abs(m['yMm'] + 10) < 3 and abs(m['xMm'] + 48.6) < 6) == 2, f'le trou allongé doit donner deux impacts, à moins de 1,2 mm des deux balles (écart {allonge:.2f} mm)')
    verifier(p.is_hidden('#photo-ecart') and p.is_hidden('#btn-photo-double'), 'sans nombre de coups annoncé, rien ne doit être dit')
    # Une taille de trous indiquée qui ne colle pas aux trous de la photo (9 mm) : l'écran le dit ; il se tait quand elle colle.
    verifier(p.is_hidden('#photo-taille'), 'taille non indiquée : aucun avertissement')
    p.select_option('#photo-calibre', '4.5')
    avert = p.inner_text('#photo-taille') if p.is_visible('#photo-taille') else ''
    verifier('environ 9 mm' in avert and '4,5 mm' in avert, f'trous de 9 mm annoncés à 4,5 mm : « {avert} »')
    p.select_option('#photo-calibre', '9')
    verifier(p.is_hidden('#photo-taille') and len(etat_photo(s)['impacts']) == 8, 'à la bonne taille, plus d\'avertissement et le même compte')
    p.select_option('#photo-calibre', '0')
    p.fill('#photo-coups', '8')
    verifier('Le compte y est' in p.inner_text('#photo-ecart') and p.is_hidden('#btn-photo-double'), f'compte juste : « {p.inner_text("#photo-ecart")} »')
    p.fill('#photo-coups', '6')
    verifier('2 de trop' in p.inner_text('#photo-ecart') and p.is_hidden('#btn-photo-double'), f'trop d\'impacts : « {p.inner_text("#photo-ecart")} »')
    p.fill('#photo-coups', '1')
    verifier('Tu annonces 1 coup,' in p.inner_text('#photo-ecart'), f'accord du nombre : « {p.inner_text("#photo-ecart")} »')
    for saisie in ('abc', '0', '-3', '1,5'):
        p.fill('#photo-coups', saisie)
        verifier(p.is_visible('#photo-coups-erreur') and 'de 1 à 999' in p.inner_text('#photo-coups-erreur') and p.is_hidden('#photo-ecart') and p.get_attribute('#photo-coups', 'aria-invalid') == 'true', f'la saisie « {saisie} » doit être signalée')
    p.fill('#photo-coups', '')
    verifier(p.is_hidden('#photo-coups-erreur') and p.get_attribute('#photo-coups', 'aria-invalid') is None, 'champ vidé : plus de message')
    p.fill('#photo-coups', '9')
    texte = p.inner_text('#photo-ecart')
    verifier('il en manque 1' in texte and 'entouré en vert' in texte and 'plus grand que les autres' in texte and p.is_visible('#btn-photo-double'), f'un coup de plus que d\'impacts : « {texte} »')
    # Deux balles presque confondues agrandissent à peine le trou : l'écran dit que ce n'est pas sûr.
    verifier('sans certitude' in texte, f'un trou à peine plus grand que les autres doit être désigné sans certitude : « {texte} »')
    # Le trou désigné est entouré sur la photo, au bon endroit : sur les deux balles presque confondues.
    repere = p.eval_on_selector('#photo-repere', "e => { const r = e.getBoundingClientRect(), z = document.getElementById('photo-vue').getBoundingClientRect(); return [(r.left + r.width / 2 - z.left) / z.width, (r.top + r.height / 2 - z.top) / z.height]; }")
    demi = etat_photo(s)['vue']['demi']
    rx, ry = (repere[0] - 0.5) * 2 * demi, (repere[1] - 0.5) * 2 * demi
    verifier(math.hypot(rx - 20.55, ry - 20) < 2, f'le repère doit entourer le trou des deux balles presque confondues : il est à ({rx:.1f} ; {ry:.1f}) mm')
    preuve = s.capture('F40_coups_annonces', pleine=True)
    p.tap('#btn-photo-double')
    e = etat_photo(s)
    paire = sorted((m for m in e['impacts'] if math.hypot(m['xMm'] - 20.55, m['yMm'] - 20) < 4), key=lambda m: m['xMm'])
    verifier(len(e['impacts']) == 9 and len(paire) == 2, f'le doublé doit être posé sur le trou des deux balles presque confondues : {[(round(m["xMm"], 1), round(m["yMm"], 1)) for m in e["impacts"]]}')
    ecart = max(plus_proche(paire, q) for q in v['serre'])
    verifier(ecart < 1 and paire[0]['xMm'] < 20.55 < paire[1]['xMm'] and e['impacts'][-1]['origine'] == 'double' and all(m['doute'] for m in paire), f'les deux impacts doivent entourer le milieu du trou, à moins de 1 mm des balles (écart {ecart:.2f} mm)')
    verifier('Le compte y est' in p.inner_text('#photo-ecart') and p.is_hidden('#btn-photo-double') and p.inner_text('#btn-photo-valider') == 'Valider 9 impacts' and not p.query_selector('#photo-repere'), 'après le doublé, le compte doit y être et le repère disparaître')
    s.capture('F40_double_pose', pleine=True)
    p.tap('#btn-photo-annuler')
    e2 = etat_photo(s)
    verifier(len(e2['impacts']) == 8 and plus_proche(e2['impacts'], {'x': 20.55, 'y': 20}) < 0.7 and len(e2['candidats']) == len(e['candidats']) + 1 and p.is_visible('#btn-photo-double'), '« Annuler » doit retirer le doublé et remettre l\'impact à sa place')
    # Le doublé suit la photo quand on la tourne.
    p.tap('#btn-photo-tourner'); p.tap('#btn-photo-double')
    e3 = etat_photo(s)
    verifier(len(e3['impacts']) == 9 and sum(1 for m in e3['impacts'] if math.hypot(m['xMm'] + 20, m['yMm'] - 20.55) < 4) == 2, 'après un quart de tour, le doublé doit rester sur le même trou')
    p.tap('#btn-photo-annuler'); p.tap('#btn-photo-annuler')
    p.fill('#photo-coups', '9'); p.tap('#btn-photo-double'); p.fill('#photo-coups', '10')
    texte10 = p.inner_text('#photo-ecart')
    verifier('il en manque 1' in texte10 and 'touche l\'endroit du trou oublié' in texte10 and 'dans le même trou' in texte10 and 'hors du carton' in texte10 and p.is_hidden('#btn-photo-double'), f'sans autre trou assez grand : « {texte10} »')
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#val-impacts') == '9' and '10 coups annoncés, 9 impacts retenus' in p.inner_text('#coups-serie'), 'le résultat doit rappeler les coups annoncés')
    # Si le tireur a retiré le rond du trou qui serait désigné, ce n'est plus un doublé : l'écran invite à toucher le trou oublié.
    donner_photo(s, ph['dossier'] / 'double.png')
    toucher_mm(s, 20.55, 20)
    e4 = etat_photo(s)
    verifier(len(e4['impacts']) == 7 and plus_proche(e4['impacts'], {'x': 20.55, 'y': 20}) > 5, 'le rond du trou des deux balles doit être retiré')
    p.fill('#photo-coups', '8')
    texte_retire = p.inner_text('#photo-ecart')
    verifier('il en manque 1' in texte_retire and 'touche l\'endroit du trou oublié' in texte_retire and 'deux balles y sont' not in texte_retire and p.is_hidden('#btn-photo-double') and not p.query_selector('#photo-repere'), f'rond retiré du trou désigné : « {texte_retire} »')
    # Le trou à désigner est hors du rond noir, donc hors de la vue de près : l'écran le dit, et le montre en vue large.
    vl = ph['verite']['double_loin']
    donner_photo(s, ph['dossier'] / 'double_loin.png')
    n2 = len(etat_photo(s)['impacts'])
    verifier(n2 == len(vl['seuls']) + 1, f'{n2} impacts proposés pour {len(vl["seuls"])} trous seuls et un trou de deux balles presque confondues')
    p.fill('#photo-coups', str(n2 + 1))
    texte_loin = p.inner_text('#photo-ecart')
    verifier('hors de cette vue' in texte_loin and 'Voir toute la cible' in texte_loin and not p.query_selector('#photo-repere') and p.is_visible('#btn-photo-double'), f'trou désigné hors de la vue : « {texte_loin} »')
    p.tap('#btn-photo-vue')
    repere = p.eval_on_selector('#photo-repere', "e => { const r = e.getBoundingClientRect(), z = document.getElementById('photo-vue').getBoundingClientRect(); return [(r.left + r.width / 2 - z.left) / z.width, (r.top + r.height / 2 - z.top) / z.height]; }")
    demi = etat_photo(s)['vue']['demi']
    rx, ry = (repere[0] - 0.5) * 2 * demi, (repere[1] - 0.5) * 2 * demi
    verifier(math.hypot(rx - 135.55, ry + 40) < 3 and 'entouré en vert' in p.inner_text('#photo-ecart'), f'en vue large, le repère doit entourer le bon trou : ({rx:.1f} ; {ry:.1f}) mm')
    s.sans_erreur(); s.fermer()
    return f'9 coups sur la photo : 8 impacts proposés, dont 2 pour le trou allongé (écart {allonge:.2f} mm) ; taille de 4,5 mm indiquée pour des trous de 9 mm : « {avert[:38]}… » ; 8 annoncés : compte juste ; 6 : « 2 de trop » ; 9 : le trou le plus grand est désigné, le doublé posé à {ecart:.2f} mm des deux balles ; annulé ; suit le quart de tour ; 10 annoncés : plus de candidat, l\'écran dit de toucher le trou oublié ; résultat « 10 coups annoncés, 9 impacts retenus » ; rond retiré du trou à désigner : l\'écran invite à toucher le trou oublié ; « 1 coup » au singulier ; « abc », « 0 », « −3 », « 1,5 » signalées ; trou désigné hors de la vue de près : dit à l\'écran, entouré en vue large', preuve



@essai('F41', 'Matériel : petit écran, gros texte, clavier', 'Sur le plus petit écran avec un texte deux fois plus gros, rien ne déborde et chaque bouton reste atteignable ; ajouter une arme, l\'ouvrir et fermer sa fiche se font au clavier')
def f41(nav):
    import datetime
    s = Session(nav, viewport={'width': 320, 'height': 568}); p = s.ouvrir(); s.choisir('c50'); aller_materiel(s)
    creer_lot(s, 'Lot de cartouches au nom très long pour voir', 1200, 100)
    creer_arme(s, 'Carabine au nom vraiment très long, de club', distance='300', calibre='7.8', clic='0.125|moa')
    creer_seance(s, datetime.date.fromisoformat(p.evaluate("new Date(Date.now() - 86400000 - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10)")), lieu='Stand de tir municipal, pas de tir numéro 2')
    gros = 'html { font-size: 200% !important; }'
    p.add_style_tag(content=gros)
    large = lambda: p.evaluate('document.documentElement.scrollWidth')
    verifier(large() <= 321, f'texte à 200 %, 320 px : le Matériel fait {large()} px de large')
    preuve = s.capture('F41_materiel_gros_texte', pleine=True)
    for ligne, boutons in (('[data-arme]', ('garder', 'supprimer', 'fermer')), ('[data-lot]', ('garder', 'supprimer', 'fermer')), ('[data-seance]', ('garder', 'supprimer', 'fermer'))):
        p.tap(ligne); p.wait_for_selector('[role=dialog]')
        verifier(large() <= 321, f'texte à 200 %, 320 px : la feuille de {ligne} fait {large()} px de large')
        for action in boutons:
            p.eval_on_selector(f'[role=dialog] [data-action="{action}"]', 'e => e.scrollIntoView({ block: "nearest" })')
            b = p.eval_on_selector(f'[role=dialog] [data-action="{action}"]', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom]; }')
            verifier(b[0] >= 0 and b[1] <= 321 and b[2] >= 0 and b[3] <= 569, f'texte à 200 %, 320 px : bouton « {action} » de la feuille de {ligne} inatteignable {b}')
        p.eval_on_selector('[role=dialog] [data-action="fermer"]', 'e => e.click()'); fermee(p)
    s.sans_erreur(); s.fermer()
    # Au clavier seul.
    s = Session(nav, viewport={'width': 1024, 'height': 800}, has_touch=False, is_mobile=False); p = s.ouvrir(); s.page.click('[data-cible="c50"]'); p.wait_for_selector('#btn-changer-cible')
    p.evaluate("location.hash = '#/materiel'"); p.wait_for_selector('#btn-arme-ajouter')

    def aller_sur(selecteur, maxi=40):
        for _ in range(maxi):
            p.keyboard.press('Tab')
            if p.evaluate(f"document.activeElement && document.activeElement.matches('{selecteur}')"):
                verifier(p.evaluate("getComputedStyle(document.activeElement).outlineStyle") != 'none', f'focus invisible sur {selecteur}')
                return
        raise Echec(f'{selecteur} inatteignable au clavier')

    aller_sur('#btn-arme-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('[role=dialog]')
    verifier(p.evaluate('document.activeElement.id') == 'fiche-arme-nom', 'le focus doit entrer dans la feuille, sur le nom')
    p.keyboard.type('Carabine A'); aller_sur('#fiche-arme-distance'); p.keyboard.type('50'); p.keyboard.press('Enter'); fermee(p)
    verifier(s.etat()['arme'] and s.etat()['arme']['nom'] == 'Carabine A' and s.etat()['arme']['distanceM'] == 50, 'Entrée doit enregistrer la fiche')
    aller_sur('[data-arme]'); p.keyboard.press('Enter'); p.wait_for_selector('[role=dialog]')
    for _ in range(14):
        p.keyboard.press('Tab')
        verifier(p.evaluate("!!document.activeElement.closest('[role=\"dialog\"]')"), 'le focus sort de la fiche ouverte')
    p.keyboard.press('Escape')
    verifier(not p.query_selector('[role=dialog]') and p.evaluate("document.activeElement.matches('[data-arme]')"), 'Échap doit fermer la fiche et rendre le focus à sa ligne')
    aller_sur('#btn-seance-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#seance-date')
    aller_sur('#seance-controlee'); p.keyboard.press('Space')
    verifier(p.is_checked('#seance-controlee'), 'la case « contrôlée » doit se cocher à la barre d\'espace')
    aller_sur('[role=dialog] [data-action="garder"]'); p.keyboard.press('Enter'); fermee(p)
    verifier(len(p.query_selector_all('[data-seance]')) == 1 and 'Contrôlée' in p.inner_text('[data-seance]'), 'la séance doit être enregistrée au clavier')
    s.sans_erreur(); s.fermer()
    return '320 × 568, texte à 200 %, noms longs : rien ne déborde, « Enregistrer », « Supprimer » et « Annuler » atteignables dans les trois fiches ; au clavier : arme ajoutée (Entrée), fiche rouverte, focus gardé dedans, Échap la ferme et rend le focus, séance contrôlée cochée et enregistrée', preuve



@essai('F42', 'Deux armes : laquelle sert, et corriger l\'arme d\'une série', 'L\'accueil dit quelle arme servira et permet d\'en changer ; sur le résultat, on choisit l\'arme avec laquelle la série a été tirée : réglage, score et stock suivent, et aucune fiche n\'est réécrite')
def f42(nav):
    ph = photos(); v = ph['verite']['biais']
    visibles = [{'xMm': q['x'], 'yMm': q['y']} for q in v['clairs'] + [v['sombreSurClair']]]
    b = bilan_attendu(visibles)
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); aller_materiel(s)
    creer_lot(s, 'Lot 9', 100, calibre='9'); creer_lot(s, 'Lot 22', 100, calibre='5.6')
    lots = {l['designation']: l['id'] for l in lire_fiches(s, 'munitions')}
    creer_arme(s, 'Pistolet 9', distance='25', calibre='9', clic='0.25|moa', lot=lots['Lot 9'])
    creer_arme(s, 'Carabine 22', distance='50', calibre='5.6', clic='0.125|moa', lot=lots['Lot 22'])
    stocks = lambda: {l['designation']: l['stock'] for l in lire_fiches(s, 'munitions')}
    fiche = lambda nom: next(f for f in lire_fiches(s, 'armes') if f['nom'] == nom)
    # L'accueil dit quelle arme servira, et permet d'en changer en deux touchers.
    p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#arme-en-cours')
    verifier('Pistolet 9' in p.inner_text('#arme-en-cours'), f'arme annoncée sur l\'accueil : « {p.inner_text("#arme-en-cours")} »')
    p.tap('#btn-changer-arme'); p.wait_for_selector('[role=dialog] [data-action^="fiche:"]')
    verifier(len(p.query_selector_all('[role=dialog] [data-action^="fiche:"]')) == 2 and 'En cours' in p.inner_text('[role=dialog] [aria-pressed="true"]') and 'Pistolet 9' in p.inner_text('[role=dialog] [aria-pressed="true"]'), 'la feuille doit lister les deux armes et marquer celle en cours')
    p.tap('[role=dialog] [data-action^="fiche:"] >> text=Carabine 22'); fermee(p)
    p.wait_for_function("document.getElementById('arme-en-cours').innerText.includes('Carabine 22')")
    verifier(s.etat()['arme']['nom'] == 'Carabine 22' and s.etat()['arme']['munition_id'] == lots['Lot 22'], 'changer d\'arme depuis l\'accueil')
    p.tap('#btn-changer-arme'); p.wait_for_selector('[role=dialog]'); p.tap('[role=dialog] [data-action^="fiche:"] >> text=Pistolet 9'); fermee(p)
    # Une série d'après photo, comptée pour l'arme par défaut ; l'écran photo dit laquelle.
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir')
    donner_photo(s, ph['dossier'] / 'biais.png')
    verifier('Pistolet 9' in p.inner_text('#photo-arme') and 'sur le résultat' in p.inner_text('#photo-arme'), f'l\'écran photo doit nommer l\'arme : « {p.inner_text("#photo-arme")} »')
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    verifier('Pistolet 9' in p.inner_text('#arme-serie') and stocks() == {'Lot 9': 93, 'Lot 22': 100}, f'série comptée pour l\'arme par défaut : {p.inner_text("#arme-serie")} ; stocks {stocks()}')
    # Sur le résultat : la série a en fait été tirée avec l'autre arme. On la choisit ; rien n'est réécrit dans les fiches.
    p.tap('#btn-arme'); p.wait_for_selector('[role=dialog] [data-action^="fiche:"]')
    verifier('Arme de cette série' in p.inner_text('[role=dialog]') and 'Pistolet 9' in p.inner_text('[role=dialog] [aria-pressed="true"]') and not p.query_selector('#arme-distance'), 'avec deux armes, le résultat doit d\'abord proposer de choisir l\'arme')
    preuve = s.capture('F42_arme_de_la_serie')
    p.tap('[role=dialog] [data-action^="fiche:"] >> text=Carabine 22'); fermee(p)
    p.wait_for_function("document.getElementById('arme-serie').innerText.includes('Carabine 22')")
    texte = p.inner_text('#reglage')
    h = clics_attendus(b['droite'], 0.125, 'moa', 50); vv = clics_attendus(b['haut'], 0.125, 'moa', 50)
    verifier('1/8 de minute d\'angle, 50 m' in texte and f'Dérive : {h} clic' in texte and f'Hausse : {vv} clic' in texte, f'réglage recalculé pour la carabine (dérive {h}, hausse {vv} attendus) : « {texte} »')
    f9, f22 = fiche('Pistolet 9'), fiche('Carabine 22')
    verifier((f9['clicValeur'], f9['distanceM'], f9['calibreMm'], f9['munition_id']) == (0.25, 25, 9, lots['Lot 9']) and (f22['clicValeur'], f22['distanceM'], f22['calibreMm']) == (0.125, 50, 5.6) and s.etat()['arme']['nom'] == 'Pistolet 9', f'aucune fiche ne doit être réécrite : {f9} ; {f22}')
    verifier(stocks() == {'Lot 9': 100, 'Lot 22': 93} and '7 cartouches sorties du lot « Lot 22 »' in p.inner_text('#stock-serie'), f'le stock doit suivre l\'arme de la série : {stocks()} ; « {p.inner_text("#stock-serie")} »')
    # Autre distance pour cette série seulement : ni la fiche ni le stock ne bougent, et aucune case ne propose de toucher à la fiche.
    p.tap('#btn-arme'); p.wait_for_selector('[role=dialog] [data-action="main"]'); p.tap('[role=dialog] [data-action="main"]'); p.wait_for_selector('#arme-distance')
    verifier(not p.query_selector('#arme-garder') and p.input_value('#arme-distance') == '50', 'réglage à la main d\'une série tirée avec une autre arme que l\'arme par défaut : pas de case « garder aussi »')
    p.fill('#arme-distance', '100'); p.tap('[data-action="garder"]')
    p.wait_for_function("!document.querySelector('[role=dialog]') && document.getElementById('arme-serie').innerText.includes('100 m')")
    h100 = clics_attendus(b['droite'], 0.125, 'moa', 100)
    verifier(f'Dérive : {h100} clic' in p.inner_text('#reglage') and fiche('Carabine 22')['distanceM'] == 50 and stocks() == {'Lot 9': 100, 'Lot 22': 93}, f'série à 100 m : dérive {h100} clics attendue, fiche et stocks inchangés : « {p.inner_text("#reglage")} », {stocks()}')
    # Retour à la première arme : les cartouches reviennent dans leur lot.
    p.tap('#btn-arme'); p.wait_for_selector('[role=dialog] [data-action^="fiche:"]'); p.tap('[role=dialog] [data-action^="fiche:"] >> text=Pistolet 9'); fermee(p)
    p.wait_for_function("document.getElementById('arme-serie').innerText.includes('Pistolet 9')")
    verifier(stocks() == {'Lot 9': 93, 'Lot 22': 100} and '25 m' in p.inner_text('#arme-serie'), f'retour à la première arme : {stocks()} ; {p.inner_text("#arme-serie")}')
    # Dernière série, tirée avec l'arme par défaut, deux armes : la case existe mais n'est pas cochée d'office.
    p.tap('#btn-arme'); p.wait_for_selector('[role=dialog] [data-action="main"]'); p.tap('[role=dialog] [data-action="main"]'); p.wait_for_selector('#arme-garder')
    verifier(not p.is_checked('#arme-garder') and 'Pistolet 9' in p.inner_text('label[for="arme-garder"]'), 'avec deux armes, la case « garder aussi » ne doit pas être cochée d\'office')
    p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    s.sans_erreur(); s.fermer()
    return f'accueil : « Arme : Pistolet 9 », changée puis remise en deux touchers ; écran photo : arme nommée ; résultat : choix de l\'arme de la série, réglage recalculé (dérive {h}, hausse {vv} clics à 1/8 MOA et 50 m), fiches intactes, stock passé du Lot 9 au Lot 22 (100 et 93) ; autre distance pour la série seule (100 m : dérive {h100}) ; retour à la première arme : stocks 93 et 100 ; case « garder aussi » non cochée avec deux armes', preuve


@essai('F43', 'Page d\'une version plus ancienne que les données', 'Si une version plus récente de l\'appli a monté la version de la base, une page plus ancienne ne se présente pas comme neuve et ne travaille pas « en mémoire » : elle demande de recharger ; les séries restent intactes')
def f43(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2); s.terminer()
    p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#btn-essai')
    # Une autre fenêtre (une version future de l'appli) monte la version de la base pendant que cette page est ouverte.
    autre = s.ctx.new_page(); autre.goto(BASE + 'css/jetons.css')
    autre.evaluate("() => new Promise((ok, ko) => { const d = indexedDB.open('tir', 2); d.onupgradeneeded = () => {}; d.onsuccess = () => { d.result.close(); ok(true); }; d.onerror = () => ko(d.error); d.onblocked = () => ko(new Error('bloquée')); })")
    p.wait_for_selector('#page-perimee', timeout=5000)
    texte = p.inner_text('main')
    verifier('mise à jour' in texte and 'recharge' in texte.lower() and 'Tes séries sont gardées' in texte and p.query_selector('#btn-recharger') and not p.query_selector('#btn-essai'), f'page ouverte pendant la montée de version : « {texte} »')
    preuve = s.capture('F43_page_perimee')
    # Rechargée, la page (toujours l'ancienne version) trouve une base plus récente qu'elle : même message, pas d'écran de premier lancement.
    p.tap('#btn-recharger'); p.wait_for_selector('#page-perimee', timeout=10000)
    verifier(not p.query_selector('[data-cible]') and not p.query_selector('#sans-stockage') and 'Tes séries sont gardées' in p.inner_text('main'), 'devant une base plus récente, la page ne doit ni se présenter comme neuve ni travailler en mémoire')
    series = autre.evaluate("() => new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const q = d.result.transaction('series').objectStore('series').getAll(); q.onsuccess = () => { d.result.close(); ok(q.result.length); }; }; })")
    verifier(series == 1, f'la série gardée avant doit être intacte : {series}')
    autre.close(); s.fermer()
    return 'base montée de version par une autre fenêtre : la page ouverte affiche « L\'appli a été mise à jour… recharge-la », sans bouton de tir ; rechargée devant la base plus récente : même message, ni premier lancement ni mode « sans stockage » ; la série d\'avant est intacte', preuve


@essai('F44', 'Garde unique d\'une série interrompue, et échec d\'enregistrement d\'une fiche', 'Deux touchers dans le même instant sur « Garder et voir le résultat » ne gardent la série et ne sortent les cartouches qu\'une fois ; si le téléphone refuse d\'écrire une fiche, elle reste ouverte avec un message qui dit quoi faire')
def f44(nav):
    import datetime
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); aller_materiel(s)
    creer_lot(s, 'Lot A', 50)
    creer_arme(s, 'Carabine A', lot=lire_fiches(s, 'munitions')[0]['id'])
    # Une série réelle interrompue, telle que l'appli la garde pendant un tir à la caméra.
    ecrire_reglage(s, 'brouillon', {'id': 'serie-interrompue-1', 'cibleId': 'c50', 'simule': False, 'debut_le': '2026-12-27T09:00:00.000Z', 'reperage': 'auto', 'echelle': 0.8, 'centre': {'x': 240, 'y': 240},
                                    'impacts': [{'xMm': 5, 'yMm': 3, 't': 1000}, {'xMm': -8, 'yMm': 10, 't': 4000}]})
    p.evaluate("location.hash = '#/tir'"); p.reload(); p.wait_for_selector('#btn-brouillon-voir')
    p.evaluate("(() => { const b = document.getElementById('btn-brouillon-voir'); b.click(); b.click(); b.click(); })()")
    p.wait_for_selector('#val-impacts')
    p.wait_for_timeout(400)
    series = p.evaluate("new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const q = d.result.transaction('series').objectStore('series').getAll(); q.onsuccess = () => { d.result.close(); ok(q.result.length); }; }; })")
    stock = lire_fiches(s, 'munitions')[0]['stock']
    verifier(series == 1 and stock == 48 and '2 cartouches sorties' in p.inner_text('#stock-serie') and 'Il en restait 48' in p.inner_text('#stock-serie'), f'trois touchers dans le même instant : {series} série, stock {stock}, « {p.inner_text("#stock-serie")} »')
    # Le téléphone refuse d'écrire (plus de place) : chaque fiche reste ouverte et le dit.
    p.add_init_script("(() => { const ecrire = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) { if (window.__plein && ['armes', 'munitions', 'carnet_tirs'].includes(this.name)) throw new DOMException('plus de place', 'QuotaExceededError'); return ecrire.apply(this, a); }; })()")
    aller_materiel(s); p.reload(); p.wait_for_selector('#btn-arme-ajouter')
    vus = []
    for bouton, remplir, liste in (('#btn-arme-ajouter', lambda: (p.fill('#fiche-arme-nom', 'Pistolet B'), p.fill('#fiche-arme-distance', '25')), '[data-arme]'),
                                   ('#btn-lot-ajouter', lambda: (p.fill('#lot-nom', 'Lot B'), p.fill('#lot-stock', '30')), '[data-lot]'),
                                   ('#btn-seance-ajouter', lambda: None, '[data-seance]')):
        avant = len(p.query_selector_all(liste))
        p.evaluate('window.__plein = true')
        p.tap(bouton); p.wait_for_selector('[role=dialog] form'); remplir(); p.tap('[role=dialog] [data-action="garder"]')
        p.wait_for_selector('[role=dialog] .echec:not([hidden])')
        message = p.inner_text('[role=dialog] .echec')
        verifier('n\'a pas marché' in message and 'libère un peu de place' in message.lower() and p.query_selector('[role=dialog] form'), f'{bouton} : message d\'échec « {message} »')
        p.evaluate('window.__plein = false')
        p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
        verifier(len(p.query_selector_all(liste)) == avant + 1, f'{bouton} : une fois la place revenue, la fiche doit s\'enregistrer avec la saisie restée en place')
        vus.append(message)
    preuve = s.capture('F44_fiches_apres_echec', pleine=True)
    s.sans_erreur(); s.fermer()
    return f'série interrompue gardée par trois touchers dans le même instant : 1 série, stock 50 → 48 ; écriture refusée pour une arme, un lot et une séance : fiche restée ouverte, « {vus[0]} », puis enregistrée au second essai', preuve



@essai('F24', 'Mots de l\'interface', 'Aucun des mots techniques bannis n\'apparaît ; chaque bouton a un nom ; la consigne de tir est annoncée aux lecteurs d\'écran')
def f24(nav):
    bannis = ['référence', 'étalonn', 'zone surveillée', 'calibrage', 'seuil', 'pixel', 'zoom', 'undefined', 'NaN', 'null', 'des 1 ']
    s = Session(nav); p = s.ouvrir()
    textes = []

    def releve(nom):
        textes.append((nom, p.inner_text('body')))
        sans_nom = p.evaluate("[...document.querySelectorAll('button, a')].filter(e => !(e.textContent.trim() || e.getAttribute('aria-label'))).length")
        verifier(sans_nom == 0, f'{nom} : {sans_nom} bouton(s) sans nom')

    p.wait_for_selector('[data-cible]'); releve('choix de cible'); s.choisir('c50'); releve('accueil')
    s.essai_pret(); s.tirer(2); releve('tir')
    verifier(p.get_attribute('#consigne', 'aria-live') == 'polite', 'la consigne n\'est pas annoncée')
    p.tap('#btn-quitter'); p.wait_for_selector('[role="dialog"]'); releve('feuille quitter'); p.tap('[data-action="continuer"]')
    s.terminer(); releve('résultat'); p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); releve('feuille arme'); p.tap('[data-action="fermer"]')
    for onglet in ('progression', 'materiel', 'minuteur'):
        toucher_onglet(p, onglet); releve(onglet)
    aller_materiel(s)
    for bouton, champ, nom in (('#btn-arme-ajouter', '#fiche-arme-nom', 'feuille nouvelle arme'), ('#btn-lot-ajouter', '#lot-nom', 'feuille nouveau lot'), ('#btn-seance-ajouter', '#seance-date', 'feuille nouvelle séance')):
        p.tap(bouton); p.wait_for_selector(champ); releve(nom)
        sans_etiquette = p.evaluate("[...document.querySelectorAll('[role=dialog] input, [role=dialog] select')].filter(e => !document.querySelector(`label[for='${e.id}']`)).length")
        verifier(sans_etiquette == 0, f'{nom} : {sans_etiquette} champ(s) sans étiquette')
        p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    aller_minuteur(s)
    for bouton, champ, nom in (('[data-epreuve="830"]', '#epreuve-deroule', 'feuille épreuve'), ('#btn-programme-ajouter', '#prog-nom', 'feuille nouveau programme'), ('#btn-sons', '#son-tirez', 'feuille sons')):
        p.tap(bouton); p.wait_for_selector(champ); releve(nom)
        sans_etiquette = p.evaluate("[...document.querySelectorAll('[role=dialog] input, [role=dialog] select')].filter(e => !document.querySelector(`label[for='${e.id}']`)).length")
        verifier(sans_etiquette == 0, f'{nom} : {sans_etiquette} champ(s) sans étiquette')
        p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    p.tap('[data-epreuve="830"]'); p.wait_for_selector('#epreuve-deroule'); p.tap('[role=dialog] [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); releve('minuteur en cours')
    verifier(p.get_attribute('#min-annonce', 'aria-live') == 'assertive' and 'Tir interdit' in p.inner_text('#min-annonce'), 'l\'étape du minuteur n\'est pas annoncée')
    trouves = [(nom, mot) for nom, texte in textes for mot in bannis if mot.lower() in texte.lower()]
    verifier(not trouves, f'mots bannis trouvés : {trouves}')
    verifier(p.evaluate("document.documentElement.lang") == 'fr', 'langue de la page')
    s.sans_erreur(); s.fermer()
    return f'{len(textes)} écrans relus : aucun mot banni ({", ".join(bannis[:5])}…), tous les boutons nommés, consigne annoncée', None


@essai('F45', 'Photo : amas de trous, rond retiré, « Annuler » exact', 'Trois trous en ligne dont deux sont vus : le troisième est proposé dans l\'amas ; une tache dont tous les ronds ont été retirés n\'est plus désignée ; « Annuler » rend exactement l\'état d\'avant, cercle vert compris, même quand deux trous ont le même excès')
def f45(nav):
    ph = photos(); v = ph['verite']['amas']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    donner_photo(s, ph['dossier'] / 'amas.png')
    p.select_option('#photo-calibre', '0')
    pres = lambda impacts, pts: [m for m in impacts if min(math.hypot(m['xMm'] - q['x'], m['yMm'] - q['y']) for q in pts) < 5.6]
    loin_de = lambda point, pts: min(math.hypot(point[0] - q['x'], point[1] - q['y']) for q in pts)
    e0 = etat_photo(s)
    nt, nl = len(pres(e0['impacts'], v['triangle'])), len(pres(e0['impacts'], v['ligne']))
    verifier(len(e0['impacts']) == 8 and nt == 2 and nl == 2, f'taille non indiquée : 8 impacts attendus, 2 dans chaque amas de trois ({len(e0["impacts"])} impacts, triangle {nt}, ligne {nl})')
    p.fill('#photo-coups', '10')
    texte = p.inner_text('#photo-ecart'); r0 = repere_mm(s)
    verifier('il en manque 2' in texte and p.is_visible('#btn-photo-double') and r0 is not None and min(loin_de(r0, v['ligne']), loin_de(r0, v['triangle'])) < 5.6, f'10 coups annoncés : un amas doit être désigné (« {texte} », cercle {r0})')
    p.tap('#btn-photo-double'); p.tap('#btn-photo-double')
    e1 = etat_photo(s)
    nt1, nl1 = len(pres(e1['impacts'], v['triangle'])), len(pres(e1['impacts'], v['ligne']))
    ecart = max(plus_proche(e1['impacts'], q) for q in v['triangle'] + v['ligne'])
    texte1 = p.inner_text('#photo-ecart')
    verifier(len(e1['impacts']) == 10 and nt1 == 3 and nl1 == 3 and 'Le compte y est : 10 coups, 10 impacts.' in texte1 and p.is_hidden('#btn-photo-double'), f'les deux doublés doivent aller dans les deux amas : {len(e1["impacts"])} impacts, triangle {nt1}, ligne {nl1}, « {texte1} »')
    verifier(ecart < 2.8, f'chaque balle des deux amas doit avoir un impact à moins d\'un demi-calibre (écart le plus grand : {ecart:.2f} mm)')
    preuve = s.capture('F45_amas_complet', pleine=True)
    p.tap('#btn-photo-annuler'); p.tap('#btn-photo-annuler')
    e2 = etat_photo(s)
    verifier(e2['impacts'] == e0['impacts'] and e2['candidats'] == e0['candidats'] and repere_mm(s) == r0, 'deux « Annuler » doivent rendre exactement les impacts, la liste des doublés probables et le cercle vert du départ')
    # Les deux ronds de l'amas en ligne retirés : cet amas n'est plus désigné, l'autre l'est.
    for m in pres(e0['impacts'], v['ligne']):
        toucher_mm(s, m['xMm'], m['yMm'])
    e3 = etat_photo(s)
    verifier(len(e3['impacts']) == 6 and not pres(e3['impacts'], v['ligne']), f'les deux ronds de l\'amas en ligne doivent être retirés ({len(e3["impacts"])} impacts)')
    p.fill('#photo-coups', '7')
    r3 = repere_mm(s)
    verifier(r3 is not None and loin_de(r3, v['ligne']) > 12 and loin_de(r3, v['triangle']) < 5.6, f'l\'amas sans rond ne doit plus être désigné ; l\'amas en triangle, qui garde ses ronds, doit l\'être (cercle {r3})')
    # Deux doublés discrets de même excès : après « Annuler », le cercle vert revient sur le même trou.
    donner_photo(s, ph['dossier'] / 'jumeaux.png')
    p.select_option('#photo-calibre', '0')
    j0 = etat_photo(s); n = len(j0['impacts'])
    verifier(n == 8 and len(j0['candidats']) >= 2 and j0['candidats'][0]['exces'] == j0['candidats'][1]['exces'], f'photo des deux doublés jumeaux : 8 impacts et deux premiers doublés probables de même excès attendus ({n} impacts, excès {[c["exces"] for c in j0["candidats"]]})')
    p.fill('#photo-coups', str(n + 1))
    rj = repere_mm(s)
    p.tap('#btn-photo-double'); p.tap('#btn-photo-annuler')
    j1 = etat_photo(s)
    verifier(rj is not None and repere_mm(s) == rj and j1['impacts'] == j0['impacts'] and j1['candidats'] == j0['candidats'], f'un doublé posé puis annulé : le cercle vert doit revenir au même endroit ({rj} puis {repere_mm(s)}) et la liste garder son ordre')
    p.fill('#photo-coups', str(n + 2))
    p.tap('#btn-photo-double'); p.tap('#btn-photo-double')
    verifier(len(etat_photo(s)['impacts']) == n + 2 and 'Le compte y est' in p.inner_text('#photo-ecart'), 'les deux doublés jumeaux posés : le compte doit y être')
    p.tap('#btn-photo-annuler'); p.tap('#btn-photo-annuler')
    j2 = etat_photo(s)
    verifier(j2['impacts'] == j0['impacts'] and j2['candidats'] == j0['candidats'], 'tous les doublés posés puis annulés : retour exact à l\'état de départ')
    s.sans_erreur(); s.fermer()
    return f'amas de trois en ligne et en triangle, taille non indiquée : 8 impacts, puis 10 après deux doublés, 3 dans chaque amas (écart le plus grand {ecart:.2f} mm) ; deux « Annuler » : état de départ exact ; ronds de l\'amas en ligne retirés : il n\'est plus désigné, le triangle l\'est ; deux doublés de même excès : cercle vert au même endroit après « Annuler »', preuve


def session_horloge(nav, **options):
    """Une session dont l'horloge se pilote : on fait passer des minutes en un instant. Entre deux sauts, le temps coule normalement."""
    s = Session(nav, **options)
    s.page.clock.install()
    return s


def minuteur(s):
    return s.etat()['minuteur']


def attendre_mot(s, mot, delai=4000):
    s.page.wait_for_function("(m) => { const x = window.tir.etat().minuteur; return !!x && x.mot === m; }", arg=mot, timeout=delai)


def passer_temps(s, secondes, puis, laisses=None):
    """Fait passer ce qui reste de l'étape en cours, à un tiers de seconde près, puis attend le mot suivant : l'étape doit finir d'elle-même.
    Le temps réel coule aussi pendant l'essai : on saute d'après le temps restant lu dans l'appli, pas d'après la durée entière.
    La durée réelle de chaque étape est contrôlée à part, sur les heures d'entrée relevées par l'appli."""
    m = minuteur(s); i = m['i']
    verifier(m['etapes'][i][1] == secondes, f'étape {i} ({m["etapes"][i][0]}) : durée prévue {m["etapes"][i][1]} s, attendue {secondes} s')
    saut = int(m['reste_ms']) - 350
    if saut > 0:
        s.page.clock.run_for(saut)
    attendre_mot(s, puis)
    if laisses is not None:
        laisses.append(i)


def geste(p, selecteur):
    """Touche un bouton du minuteur en cours. Un bouton qui vient d'apparaître n'obéit pas pendant un tiers de seconde
    (un toucher double ne doit pas tomber sur le bouton d'après) : on attend que l'appli accepte les gestes."""
    p.wait_for_function("(() => { const m = window.tir.etat().minuteur; return !!m && m.gestes; })()")
    p.tap(selecteur)


def double_toucher(p, selecteur, ecart_ms=60):
    """Deux touchers au même endroit de l'écran, comme un doigt qui rebondit : le second tombe sur ce qui s'y trouve alors."""
    p.wait_for_function("!document.querySelector('.sourd')")   # le premier toucher est voulu : il attend que l'appli écoute ; le second est le rebond
    b = p.eval_on_selector(selecteur, 'e => { e.scrollIntoView({ block: "center" }); const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, window.innerHeight]; }')
    verifier(0 < b[1] < b[2], f'bouton hors de l\'écran, le toucher double ne l\'atteindrait pas : {selecteur}')
    p.touchscreen.tap(b[0], b[1])
    if ecart_ms:
        p.wait_for_timeout(ecart_ms)
    p.touchscreen.tap(b[0], b[1])


def fond_minuteur(p):
    return p.evaluate("getComputedStyle(document.getElementById('minuteur-cours')).backgroundColor")


def couleur_jeton(p, nom):
    return p.evaluate("(n) => { const d = document.createElement('div'); d.style.color = getComputedStyle(document.documentElement).getPropertyValue(n); document.body.append(d); const c = getComputedStyle(d).color; d.remove(); return c; }", nom)


def demarrer_epreuve(s, identifiant):
    p = s.page
    p.tap(f'[data-epreuve="{identifiant}"]'); p.wait_for_selector('#epreuve-deroule')
    p.tap('[role=dialog] [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours')


def serie_gongs(s, duree, tombes, laisses=None):
    """Joue une série sur gongs à partir de « chargez » (chargement passé) et note les gongs tombés. Rend le texte du bouton de validation."""
    p = s.page
    attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION')
    passer_temps(s, 7, 'TIREZ', laisses); passer_temps(s, duree, 'STOP', laisses)
    p.wait_for_selector('#gongs')
    for g in tombes:
        p.tap(f'[data-gong="{g}"]')
    texte = p.inner_text('#btn-gongs-valider')
    geste(p, '#btn-gongs-valider'); p.wait_for_selector('#gongs-notes')
    return texte


def arreter_minuteur(p):
    geste(p, '#btn-min-arreter'); p.wait_for_function("document.getElementById('btn-min-arreter').textContent.includes('Confirmer')")
    geste(p, '#btn-min-arreter')


def deux_temps(p, selecteur, confirmation):
    """Un geste qui efface demande deux touchers : le premier change le texte du bouton, rien n'est encore effacé."""
    p.tap(selecteur)
    verifier(confirmation in p.inner_text(selecteur), f'premier toucher : le bouton doit demander confirmation (« {p.inner_text(selecteur)} »)')
    return lambda: p.tap(selecteur)


def lire_reglage(s, cle):
    return s.page.evaluate("""(cle) => new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => {
        const q = d.result.transaction('reglages').objectStore('reglages').get(cle); q.onsuccess = () => { d.result.close(); ok(q.result ? q.result.valeur : null); }; }; })""", cle)


def brouillon_note(s, series, mot='CHARGEZ'):
    """Attend que le match en cours soit gardé sur le téléphone, avec ce nombre de séries sur gongs, à une étape portant ce mot."""
    for _ in range(40):
        b = lire_reglage(s, 'match_en_cours')
        if b and len(b['series']) == series and minuteur(s) and minuteur(s)['etapes'][b['i']][0] == mot:
            return b
        s.page.wait_for_timeout(50)
    verifier(False, f'match en cours non gardé : {lire_reglage(s, "match_en_cours")}')


def dernier_son(s):
    j = s.etat()['sons']
    return j[-1] if j else None


SERIE_GONGS = [['CHARGEZ', 60], ['ATTENTION', 7], ['TIREZ', None], ['STOP', None]]


@essai('F46', 'Minuteur : épreuves du TAR', 'Trois épreuves, celles qui ont été vérifiées dans le règlement ; chacune montre son déroulement, ses temps, sa source et ses pages ; aucune autre n\'est proposée')
def f46(nav):
    s = session_horloge(nav); p = s.ouvrir(); aller_minuteur(s)
    lignes = p.eval_on_selector_all('#liste-epreuves [data-epreuve]', 'els => els.map(e => [e.dataset.epreuve, e.innerText.replace(/\\s+/g, " ").trim()])')
    verifier([l[0] for l in lignes] == ['830', '832', '821'], f'épreuves proposées : {[l[0] for l in lignes]}')
    verifier('35 coups · sur 200' in lignes[0][1] and '35 coups · sur 200' in lignes[1][1] and '25 m et 50 m · 50 coups · sur 400' in lignes[2][1], f'résumés : {lignes}')
    note = p.inner_text('#tar-source')
    verifier('Les autres épreuves arriveront une fois vérifiées' in note and 'l\'arbitre fait foi' in note, f'note sous la liste : « {note} »')
    pistolet = ['Essais : 5 coups en 3 min, hors match', 'Précision : 10 coups en 7 min', 'Vitesse 20 s : 2 séries de 5 coups en 20 s, sur gongs', 'Vitesse 10 s : 2 séries de 5 coups en 10 s, sur gongs']
    attendus = {'830': (pistolet, 'pages 10 et 57'), '832': (pistolet, 'pages 14 et 57'),
                '821': (['Essais : 10 coups en 30 s, sur gongs, hors match', 'Précision 30 s : 2 séries de 10 coups en 30 s, sur gongs', 'Vitesse 20 s : 2 séries de 10 coups en 20 s, sur gongs'], 'pages 18 et 62')}
    preuve = None
    for ident, (deroule, pages) in attendus.items():
        p.tap(f'[data-epreuve="{ident}"]'); p.wait_for_selector('#epreuve-deroule')
        vus = p.eval_on_selector_all('#epreuve-deroule li', 'els => els.map(e => e.innerText.trim())')
        verifier(vus == deroule, f'déroulement de {ident} : {vus}')
        source, texte = p.inner_text('#epreuve-source'), p.inner_text('[role=dialog]')
        verifier('Règlement TAR FFTir, saison 2025-2026' in source and pages in source and 'Lu le 27 décembre 2026' in source and 'l\'arbitre fait foi' in source, f'source de {ident} : « {source} »')
        verifier('5 min de préparation' in texte and '1 min de chargement avant chaque série' in texte and '7 secondes entre « attention » et « tirez »' in texte, f'temps communs de {ident} absents')
        if ident == '821':
            preuve = s.capture('F46_epreuve_821')
        p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    # Les étapes que l'appli va dérouler, lues dans la page : préparation, puis chaque série.
    serie = lambda tir, attention=True: [['CHARGEZ', 60]] + ([['ATTENTION', 7]] if attention else []) + [['TIREZ', tir], ['STOP', None]]
    plans = {'830': [['PRÉPARATION', 300]] + serie(180, False) + serie(420, False) + serie(20) * 2 + serie(10) * 2,
             '821': [['PRÉPARATION', 300]] + serie(30) * 3 + serie(20) * 2}
    for ident, plan in plans.items():
        demarrer_epreuve(s, ident)
        m = minuteur(s)
        verifier(m['etapes'] == plan, f'étapes de {ident} : {m["etapes"]}')
        verifier(m['mot'] == 'PRÉPARATION' and m['tir'] is False and m['attente'] is None, f'départ de {ident} : {m["mot"]}')
        arreter_minuteur(p); p.wait_for_selector('#liste-epreuves')
        verifier('Minuteur arrêté.' in p.inner_text('#minuteur-annonce') and not p.query_selector('#match-interrompu'), 'arrêt avant le premier coup : retour à la liste, sans match en attente')
    s.sans_erreur(); s.fermer()
    return '3 épreuves proposées (830, 832, 821), avec déroulement, temps communs, source et pages ; étapes déroulées conformes pour 830 (23 étapes) et 821 (21 étapes) ; arrêt avant le premier coup sans match en attente', preuve


@essai('F47', 'Minuteur : épreuve 830 jouée en entier', 'Préparation, chargement, « attention », « tirez », « stop » : écran vert seulement pendant « tirez », un son à chaque commandement, temps tenus ; gongs tombés notés après chaque série ; score du match gardé')
def f47(nav):
    s = session_horloge(nav); p = s.ouvrir(); aller_minuteur(s)
    vert, rouge, sombre = couleur_jeton(p, '--c-permis'), couleur_jeton(p, '--c-interdit'), couleur_jeton(p, '--c-camera')
    demarrer_epreuve(s, '830')
    laisses = []
    m = minuteur(s)
    verifier(m['mot'] == 'PRÉPARATION' and 297000 < m['reste_ms'] <= 300000 and fond_minuteur(p) == rouge, f'départ : {m["mot"]}, {m["reste_ms"]} ms, fond {fond_minuteur(p)}')
    verifier(not p.query_selector('nav.onglets') and p.inner_text('#min-ou') == 'Épreuve 830 · préparation' and 'Ensuite : CHARGEZ, 1 min' in p.inner_text('#min-ensuite'), f'écran du déroulement : onglets masqués, moment et suite annoncés (« {p.inner_text("#min-ou")} »)')
    verifier(dernier_son(s)['son'] == 'bip-court' and dernier_son(s)['ok'], f'la préparation part sur un bip court : {dernier_son(s)}')
    verifier(re.fullmatch(r'[45]:\d\d', p.inner_text('#min-temps')) is not None, f'temps affiché : « {p.inner_text("#min-temps")} »')
    passer_temps(s, 300, 'CHARGEZ', laisses)
    verifier(dernier_son(s)['son'] == 'bip-grave' and dernier_son(s)['ok'] and fond_minuteur(p) == rouge and 'Essais : 5 coups en 3 min' in p.inner_text('#min-detail'), f'chargement des essais : {dernier_son(s)}')
    verifier(p.inner_text('#min-ou') == 'Épreuve 830 · série 1 sur 6' and p.inner_text('#min-annonce') == 'CHARGEZ. Tir interdit, 1 min. Essais : 5 coups en 3 min.', f'le tireur sait où il en est : « {p.inner_text("#min-ou")} », annonce « {p.inner_text("#min-annonce")} »')
    passer_temps(s, 60, 'TIREZ', laisses)
    verifier(fond_minuteur(p) == vert and minuteur(s)['tir'] is True and dernier_son(s)['son'] == 'bip-long' and p.inner_text('#min-annonce') == 'TIREZ. Tir permis, 3 min. Essais : 5 coups en 3 min.', f'« tirez » : fond {fond_minuteur(p)}, son {dernier_son(s)}, annonce « {p.inner_text("#min-annonce")} »')
    preuve = s.capture('F47_tirez')
    verifier(not p.query_selector('#btn-min-passer') and p.is_visible('#btn-min-pause'), '« tirez » ne se passe pas ; la pause est offerte')
    passer_temps(s, 180, 'STOP', laisses)
    m = minuteur(s)
    verifier(m['attente'] == 'suite' and m['coups'] == 5 and fond_minuteur(p) == rouge and dernier_son(s)['son'] == 'double-bip' and not p.query_selector('#gongs') and p.is_hidden('#min-temps'), f'« stop » des essais : {m["attente"]}, {m["coups"]} coups')
    verifier(p.inner_text('#btn-min-suite') == 'Série suivante', 'bouton de la série suivante')
    # « Stop » attend le tireur : une minute plus tard, rien n'a bougé.
    p.clock.run_for(60000)
    verifier(minuteur(s)['mot'] == 'STOP', '« stop » doit attendre le tireur')
    geste(p, '#btn-min-suite'); attendre_mot(s, 'CHARGEZ')
    verifier('Précision : 10 coups en 7 min' in p.inner_text('#min-detail'), 'chargement de la précision')
    geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ')
    # Pause pendant le tir : écran ni vert ni rouge, le temps ne coule plus.
    p.clock.run_for(100000)
    geste(p, '#btn-min-pause'); p.wait_for_selector('#btn-min-reprendre')
    avant = minuteur(s)['reste_ms']
    verifier(p.inner_text('#min-mot') == 'PAUSE' and fond_minuteur(p) == sombre and minuteur(s)['pause'] is True and p.inner_text('#min-detail') == 'Minuteur en pause : ne tire pas.', f'pause : « {p.inner_text("#min-mot")} », « {p.inner_text("#min-detail")} », fond {fond_minuteur(p)}')
    p.clock.run_for(45000)
    verifier(minuteur(s)['reste_ms'] == avant and 315000 < avant <= 320000, f'en pause, le temps restant ne doit pas bouger ({avant} puis {minuteur(s)["reste_ms"]})')
    geste(p, '#btn-min-reprendre'); p.wait_for_selector('#btn-min-pause')
    verifier(p.inner_text('#min-mot') == 'TIREZ' and fond_minuteur(p) == vert, 'reprise : « tirez », vert')
    p.clock.run_for(int(avant) - 350); attendre_mot(s, 'STOP')
    verifier(minuteur(s)['coups'] == 15 and minuteur(s)['attente'] == 'suite', f'fin de la précision : {minuteur(s)["coups"]} coups')
    geste(p, '#btn-min-suite')
    # Première série sur gongs : « attention » sept secondes, vingt secondes de tir, puis les gongs.
    attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION')
    verifier(fond_minuteur(p) == rouge and dernier_son(s)['son'] == 'bip-court' and not p.query_selector('#btn-min-passer') and 4500 < minuteur(s)['reste_ms'] <= 7000, f'« attention » : {minuteur(s)["reste_ms"]} ms, rouge, ne se passe pas')
    passer_temps(s, 7, 'TIREZ', laisses)
    verifier(fond_minuteur(p) == vert and 17000 < minuteur(s)['reste_ms'] <= 20000, f'« tirez » 20 s : {minuteur(s)["reste_ms"]} ms')
    passer_temps(s, 20, 'STOP', laisses)
    p.wait_for_selector('#gongs')
    noms = p.eval_on_selector_all('#gongs .gong', 'els => els.map(e => [e.dataset.gong, e.getAttribute("aria-label"), e.getAttribute("aria-pressed")])')
    verifier(noms == [[str(k), f'Gong {k + 1}', 'false'] for k in range(5)] and 'Vitesse 20 s, série 1 sur 2 : touche les gongs tombés.' in p.inner_text('#gongs-question'), f'cinq gongs à noter : {noms}')
    verifier(p.inner_text('#btn-gongs-valider') == 'Valider : 0 gong, 0 point', f'bouton avant saisie : « {p.inner_text("#btn-gongs-valider")} »')
    p.tap('[data-gong="0"]'); p.tap('[data-gong="2"]')
    verifier(p.inner_text('#btn-gongs-valider') == 'Valider : 2 gongs, 10 points' and p.get_attribute('[data-gong="2"]', 'aria-pressed') == 'true', 'deux gongs touchés : 10 points annoncés')
    preuve_gongs = s.capture('F47_gongs')
    geste(p, '#btn-gongs-valider'); p.wait_for_selector('#gongs-notes')
    verifier('Gongs notés : 2 gongs sur 5, 10 points.' in p.inner_text('#gongs-notes'), f'après validation : « {p.inner_text("#gongs-notes")} »')
    # Une erreur de saisie se corrige avant de passer à la suite.
    geste(p, '#btn-gongs-corriger'); p.wait_for_selector('#gongs')
    verifier(p.get_attribute('[data-gong="0"]', 'aria-pressed') == 'true' and minuteur(s)['series'] == [], 'correction : la saisie revient telle qu\'elle était, rien n\'est encore noté')
    p.tap('[data-gong="4"]'); geste(p, '#btn-gongs-valider'); p.wait_for_selector('#gongs-notes')
    verifier('3 gongs sur 5, 15 points' in p.inner_text('#gongs-notes') and minuteur(s)['coups'] == 20, 'série 1 : 3 gongs, 15 points')
    geste(p, '#btn-min-suite')
    verifier(serie_gongs(s, 20, [0, 1, 2, 3, 4], laisses) == 'Valider : 5 gongs, 25 points', 'série 2 : 5 gongs')
    geste(p, '#btn-min-suite')
    verifier(serie_gongs(s, 10, [], laisses) == 'Valider : 0 gong, 0 point', 'série 3 : aucun gong')
    geste(p, '#btn-min-suite')
    verifier(serie_gongs(s, 10, [1, 2, 3, 4], laisses) == 'Valider : 4 gongs, 20 points', 'série 4 : 4 gongs')
    m = minuteur(s)
    verifier(m['coups'] == 35 and m['i'] == 22 and p.inner_text('#btn-min-suite') == 'Voir le résultat', f'fin de l\'épreuve : {m["coups"]} coups, étape {m["i"] + 1}')
    # Temps tenus : chaque étape laissée à elle-même a duré ce que dit le règlement, et l'écran l'a montrée à l'heure.
    vues = {x['i']: x for x in m['entrees']}
    ecarts = [(m['etapes'][i][0], m['etapes'][i][1], vues[i + 1]['vu'] - vues[i]['vu']) for i in laisses]
    verifier(len(ecarts) == 11 and all(abs(mesure - duree * 1000) <= 200 for _, duree, mesure in ecarts), f'durées mesurées (mot, secondes prévues, millisecondes mesurées) : {ecarts}')
    retard = max(x['vu'] - x['prevu'] for x in m['entrees'])
    verifier(retard <= 200, f'retard le plus grand entre l\'heure prévue d\'une étape et son affichage : {retard} ms')
    sons_demandes = [x['son'] for x in s.etat()['sons']]
    verifier(sons_demandes.count('bip-long') == 6 and sons_demandes.count('double-bip') == 6 and sons_demandes.count('bip-court') == 5 and all(x['ok'] for x in s.etat()['sons']), f'sons demandés : {sons_demandes}')
    geste(p, '#btn-min-suite'); p.wait_for_selector('#match-total')
    # Le total se lit avant de garder le match.
    verifier(p.inner_text('#match-total') == '60 sur 200' and p.inner_text('#match-detail') == 'Gongs : 12 tombés sur 20, soit 60 points. Précision : à saisir, sur 100.', f'résultat : « {p.inner_text("#match-total")} », « {p.inner_text("#match-detail")} »')
    lire_series = lambda racine: p.eval_on_selector_all(f'{racine} li', 'els => els.map(e => [e.querySelector(".nom").textContent, e.querySelector("output").textContent])')
    series = lire_series('#match-series')
    verifier(series == [['Vitesse 20 s, série 1 sur 2', '3 gongs sur 5, 15 points'], ['Vitesse 20 s, série 2 sur 2', '5 gongs sur 5, 25 points'], ['Vitesse 10 s, série 1 sur 2', '0 gong sur 5, 0 point'], ['Vitesse 10 s, série 2 sur 2', '4 gongs sur 5, 20 points']], f'séries du résultat : {series}')
    # Une série mal notée se corrige encore ici : moins, plus, sans sortir de 0 à 5.
    p.tap('#match-series [data-pas="-1"][data-rang="1"]')
    verifier(lire_series('#match-series')[1][1] == '4 gongs sur 5, 20 points' and p.inner_text('#match-total') == '55 sur 200', f'un gong de moins : « {p.inner_text("#match-total")} »')
    p.tap('#match-series [data-pas="1"][data-rang="1"]'); p.tap('#match-series [data-pas="1"][data-rang="1"]')
    p.tap('#match-series [data-pas="-1"][data-rang="2"]')
    verifier(lire_series('#match-series')[1][1] == '5 gongs sur 5, 25 points' and lire_series('#match-series')[2][1] == '0 gong sur 5, 0 point' and p.inner_text('#match-total') == '60 sur 200' and p.evaluate('location.hash') == '#/minuteur/cours', f'bornes : jamais plus de 5 gongs, jamais moins de 0 ; l\'écran reste celui du résultat (« {p.inner_text("#match-total")} », {p.evaluate("location.hash")})')
    verifier(p.query_selector('nav.onglets') is not None and not p.query_selector('#match-stock'), 'résultat : onglets revenus ; sans lot de munitions, pas de phrase de stock')
    for faux in ('abc', '101', '8,5'):
        p.fill('#match-precision', faux); p.tap('#btn-match-garder'); p.wait_for_selector('#match-precision-erreur:not([hidden])')
        verifier('de 0 à 100' in p.inner_text('#match-precision-erreur') and lire_fiches(s, 'matchs') == [], f'précision « {faux} » : refusée, rien de gardé')
    p.fill('#match-precision', '87')
    verifier(p.inner_text('#match-total') == '147 sur 200' and 'Précision : 87 sur 100.' in p.inner_text('#match-detail') and lire_fiches(s, 'matchs') == [], f'total avec la précision, avant de garder : « {p.inner_text("#match-total")} »')
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    verifier(p.evaluate('location.hash') == '#/minuteur', f'après le résultat, retour à la liste du minuteur ({p.evaluate("location.hash")})')
    verifier('Match gardé : 147 sur 200.' in p.inner_text('#minuteur-annonce'), f'annonce : « {p.inner_text("#minuteur-annonce")} »')
    fiches = lire_fiches(s, 'matchs')
    verifier(len(fiches) == 1 and fiches[0]['epreuve'] == '830' and fiches[0]['total'] == 147 and fiches[0]['max'] == 200 and fiches[0]['precision'] == 87 and fiches[0]['coups'] == 35 and fiches[0]['complet_tir'] is True and len(fiches[0]['series']) == 4 and fiches[0]['munition'] is None, f'match gardé : {fiches}')
    verifier(lire_reglage(s, 'match_en_cours') is None and '830 · 147 sur 200' in p.inner_text('#liste-matchs'), 'liste des matchs, et plus de match en attente')
    # Le match se rouvre : la précision se corrige, le match se supprime en deux touchers.
    p.tap('[data-match]'); p.wait_for_selector('#fiche-match-precision')
    verifier(p.inner_text('#fiche-match-total') == '147 sur 200' and len(p.query_selector_all('#fiche-match-series li')) == 4, 'fiche du match')
    p.fill('#fiche-match-precision', ''); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    verifier('830 · 60 sur 200, précision à compléter' in p.inner_text('#liste-matchs'), f'précision vidée : « {p.inner_text("#liste-matchs")} »')
    # Plus tard, dans « Mes matchs » : la précision et les gongs d'une série se corrigent encore.
    p.tap('[data-match]'); p.wait_for_selector('#fiche-match-precision'); p.fill('#fiche-match-precision', '90')
    p.tap('#fiche-match-series [data-pas="-1"][data-rang="0"]')
    verifier(lire_series('#fiche-match-series')[0][1] == '2 gongs sur 5, 10 points' and p.inner_text('#fiche-match-total') == '145 sur 200' and lire_fiches(s, 'matchs')[0]['total'] == 60, f'fiche : total recalculé à l\'écran (« {p.inner_text("#fiche-match-total")} »), rien d\'écrit avant « Enregistrer »')
    p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    fiche = lire_fiches(s, 'matchs')[0]
    verifier(fiche['total'] == 145 and fiche['precision'] == 90 and sum(fiche['series'][0]['tombes']) == 2 and '830 · 145 sur 200' in p.inner_text('#liste-matchs'), f'précision et série corrigées : {fiche["total"]} sur 200')
    p.tap('[data-match]'); supprimer_fiche(p)
    verifier(lire_fiches(s, 'matchs') == [] and not p.query_selector('#liste-matchs') and 'supprimé' in p.inner_text('#minuteur-annonce'), 'match supprimé')
    s.sans_erreur(); s.fermer()
    return f'épreuve 830 déroulée en entier : vert seulement pendant « tirez », 11 étapes laissées à elles-mêmes tenues à 0,2 s près (retard d\'affichage le plus grand : {retard} ms), pause sans dérive, un son par commandement ; gongs notés, corrigés ; total lu avant de garder (60 sur 200, puis 147 avec la précision) ; une série corrigée sur l\'écran du résultat, puis dans « Mes matchs » avec la précision (145 sur 200) ; match supprimé', preuve_gongs


@essai('F48', 'Minuteur : épreuve 821, stock, match interrompu', 'Dix gongs sur deux rangées, la plus lointaine en haut ; un match coupé par un rechargement reprend à la série suivante ; un match arrêté garde ce qui est noté ; les cartouches sortent du lot une seule fois ; un match compte comme pratique')
def f48(nav):
    s = session_horloge(nav); p = s.ouvrir(); aller_materiel(s)
    creer_lot(s, 'Lot match', 60, 20)
    creer_arme(s, 'Carabine A', distance='50', calibre='5.6', lot=lire_fiches(s, 'munitions')[0]['id'])
    aller_minuteur(s); demarrer_epreuve(s, '821')
    geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION')
    passer_temps(s, 7, 'TIREZ'); passer_temps(s, 30, 'STOP')
    m = minuteur(s)
    verifier(m['attente'] == 'suite' and m['coups'] == 10 and not p.query_selector('#gongs'), f'essais de 821 : hors match, pas de gongs à noter ({m["attente"]})')
    geste(p, '#btn-min-suite')
    attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION'); passer_temps(s, 7, 'TIREZ'); passer_temps(s, 30, 'STOP')
    p.wait_for_selector('#gongs')
    rangs = p.eval_on_selector_all('#gongs .rang', 'els => els.map(r => [r.querySelector(".distance").textContent, [...r.querySelectorAll(".gong")].map(g => [g.dataset.gong, g.getAttribute("aria-label")])])')
    verifier(rangs == [['50 m', [[str(5 + k), f'Gong {k + 1} à 50 m'] for k in range(5)]], ['25 m', [[str(k), f'Gong {k + 1} à 25 m'] for k in range(5)]]], f'deux rangées, la plus lointaine en haut : {rangs}')
    largeurs = p.eval_on_selector_all('#gongs .gong', 'els => els.map(e => Math.round(Math.min(e.getBoundingClientRect().width, e.getBoundingClientRect().height)))')
    verifier(min(largeurs) >= 44, f'touches des gongs trop petites : {largeurs}')
    for g in (5, 6, 7, 0, 1, 2, 3, 4):
        p.tap(f'[data-gong="{g}"]')
    verifier(p.inner_text('#btn-gongs-valider') == 'Valider : 8 gongs, 80 points', f'8 gongs à 10 points : « {p.inner_text("#btn-gongs-valider")} »')
    preuve = s.capture('F48_gongs_821')
    geste(p, '#btn-gongs-valider'); p.wait_for_selector('#gongs-notes')
    # La page est rechargée juste après la validation, avant « Série suivante » : la série notée est déjà gardée, on revient sur ce « stop ».
    brouillon_note(s, 1, 'STOP')
    p.reload(); p.wait_for_selector('#match-interrompu'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours')
    m = minuteur(s)
    verifier(m['mot'] == 'STOP' and m['valide'] is True and m['coups'] == 20 and len(m['series']) == 1 and '8 gongs sur 10, 80 points' in p.inner_text('#gongs-notes') and not p.query_selector('#gongs'), f'reprise sur « stop » : série déjà notée, pas redemandée, coups non recomptés ({m["mot"]}, {m["coups"]} coups, validée : {m["valide"]})')
    geste(p, '#btn-min-suite'); attendre_mot(s, 'CHARGEZ'); brouillon_note(s, 1)
    # Le téléphone recharge la page en plein chargement : il reprend à la série suivante, sans rien perdre.
    p.reload(); p.wait_for_selector('#match-interrompu')
    verifier('Un match 821' in p.inner_text('#match-interrompu') and '1 série sur gongs notée' in p.inner_text('#match-interrompu') and 'Reprise au chargement : Précision 30 s, série 2 sur 2' in p.inner_text('#match-interrompu') and p.inner_text('#btn-match-reprendre') == 'Reprendre le match', f'match en attente : « {p.inner_text("#match-interrompu")} »')
    p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours')
    m = minuteur(s)
    verifier(m['mot'] == 'CHARGEZ' and 'Précision 30 s, série 2 sur 2' in m['detail'] and m['coups'] == 20 and len(m['series']) == 1 and 57000 < m['reste_ms'] <= 60000, f'reprise : {m["mot"]}, {m["detail"]}, {m["coups"]} coups')
    verifier(serie_gongs(s, 30, list(range(10))) == 'Valider : 10 gongs, 100 points', 'série 2 : 10 gongs')
    geste(p, '#btn-min-suite'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION'); passer_temps(s, 7, 'TIREZ')
    # Arrêt en pleine série : deux touchers ; ce qui est noté est gardé, la série en cours ne compte pas.
    geste(p, '#btn-min-arreter'); p.wait_for_function("document.getElementById('btn-min-arreter').textContent.includes('Confirmer')")
    verifier(minuteur(s)['mot'] == 'TIREZ', 'un seul toucher sur « Arrêter » n\'arrête rien')
    geste(p, '#btn-min-arreter'); p.wait_for_selector('#match-total')
    texte = p.inner_text('main')
    verifier(p.inner_text('#match-total') == '180 sur 400' and p.inner_text('#match-detail') == 'Gongs : 18 tombés sur 20 notés (l\'épreuve en compte 40), soit 180 points.' and 'match arrêté avant la fin' in texte and not p.query_selector('#match-precision'), f'résultat partiel : « {p.inner_text("#match-total")} », « {p.inner_text("#match-detail")} »')
    verifier(p.inner_text('#match-stock') == '30 cartouches sortiront du lot « Lot match » pour 30 coups tirés.', f'stock annoncé : « {p.inner_text("#match-stock")} »')
    # Deux validations dans le même instant : un seul match, une seule sortie de stock.
    p.wait_for_function("!document.querySelector('.sourd')")   # le résultat n'obéit pas pendant le tiers de seconde qui suit son apparition
    p.evaluate("const f = document.getElementById('form-match'); f.requestSubmit(); f.requestSubmit();")
    p.wait_for_selector('#liste-matchs')
    fiches, lot = lire_fiches(s, 'matchs'), lire_fiches(s, 'munitions')[0]
    verifier(len(fiches) == 1 and lot['stock'] == 30, f'{len(fiches)} match(s), stock {lot["stock"]} (attendu : 1 match, 60 − 30 = 30)')
    f = fiches[0]
    verifier(f['total'] == 180 and f['max'] == 400 and f['coups'] == 30 and f['complet_tir'] is False and f['precision'] is None and f['munition']['sorties'] == 30 and f['munition']['reste'] == 30 and f['arme']['nom'] == 'Carabine A', f'match gardé : {f}')
    annonce = p.inner_text('#minuteur-annonce')
    verifier('Match gardé : 180 sur 400.' in annonce and '30 cartouches sorties du lot « Lot match », il en reste 30.' in annonce, f'annonce : « {annonce} »')
    verifier('821 · 180 sur 400' in p.inner_text('#liste-matchs') and 'match arrêté avant la fin' in p.inner_text('#liste-matchs') and lire_reglage(s, 'match_en_cours') is None, 'liste des matchs')
    # Un match au minuteur est une pratique : le carnet la compte, au jour du match.
    aujourd_hui = p.evaluate("new Date().toLocaleDateString('sv-SE')")
    aller_materiel(s)
    attendu = f'Dernière pratique : {jour_fr(__import__("datetime").date.fromisoformat(aujourd_hui))}'
    verifier(attendu in p.inner_text('#carnet-resume'), f'carnet : « {p.inner_text("#carnet-resume")} »')
    # Match abandonné : rien n'est gardé, le stock ne bouge pas.
    aller_minuteur(s); demarrer_epreuve(s, '830')
    geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ'); passer_temps(s, 180, 'STOP')
    geste(p, '#btn-min-suite'); attendre_mot(s, 'CHARGEZ'); brouillon_note(s, 0)
    p.reload(); p.wait_for_selector('#match-interrompu')
    verifier('Un match 830' in p.inner_text('#match-interrompu') and 'aucune série sur gongs notée' in p.inner_text('#match-interrompu'), f'match en attente : « {p.inner_text("#match-interrompu")} »')
    confirmer = deux_temps(p, '#btn-match-abandonner', 'Confirmer l\'abandon')
    verifier(lire_reglage(s, 'match_en_cours') is not None, 'un seul toucher sur « Abandonner ce match » n\'abandonne rien')
    confirmer(); p.wait_for_function("!document.getElementById('match-interrompu')")
    verifier('Match abandonné.' in p.inner_text('#minuteur-annonce') and lire_reglage(s, 'match_en_cours') is None and len(lire_fiches(s, 'matchs')) == 1 and lire_fiches(s, 'munitions')[0]['stock'] == 30, 'abandon : rien de gardé, stock inchangé')
    s.sans_erreur(); s.fermer()
    return '821 : essais sans saisie, dix gongs sur deux rangées (50 m en haut), 10 points par gong ; page rechargée en plein match : reprise à la série suivante avec la série notée ; arrêt en deux touchers : 180 sur 400 gardé, « match arrêté avant la fin » ; deux validations au même instant : 1 match, stock 60 → 30 ; carnet : dernière pratique au jour du match ; match abandonné en deux touchers : rien de gardé', preuve


@essai('F49', 'Minuteur : programme libre', 'Un programme se crée d\'un toucher à partir d\'un exemple, se modifie étape par étape, se déroule en vert et rouge avec tours, départ au hasard et pause, puis se supprime ; une épreuve se recopie en programme libre')
def f49(nav):
    s = session_horloge(nav); p = s.ouvrir(); aller_minuteur(s)
    vert, rouge = couleur_jeton(p, '--c-permis'), couleur_jeton(p, '--c-interdit')
    verifier('Aucun programme.' in p.inner_text('main'), 'liste vide annoncée')
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom')
    depart = [p.input_value(x) for x in ('#ph-nom-0', '#ph-duree-0', '#ph-nom-1', '#ph-duree-1', '#prog-tours', '#prog-depart', '#prog-depart-s')]
    verifier(depart == ['Tir', '20', 'Repos', '40', '5', 'fixe', '5'] and p.is_checked('#ph-tir-0') and not p.is_checked('#ph-tir-1'), f'exemple proposé : {depart}')
    p.tap('[role=dialog] [data-action="garder"]'); p.wait_for_selector('#prog-nom-erreur:not([hidden])')
    verifier(p.inner_text('#prog-nom-erreur') == 'Donne un nom à ce programme.' and lire_fiches(s, 'minuteur_programmes') == [], 'sans nom : refusé, avec la consigne')
    p.fill('#prog-nom', 'Vitesse 20'); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    verifier('Programme « Vitesse 20 » enregistré.' in p.inner_text('#minuteur-annonce') and '2 étapes · 5 tours · 5 min' in p.inner_text('#liste-programmes'), f'programme créé : « {p.inner_text("#liste-programmes")} »')
    p.tap('[data-programme]'); p.wait_for_selector('#programme-deroule')
    lignes = p.eval_on_selector_all('#programme-deroule li', 'els => els.map(e => e.innerText.trim())')
    verifier(lignes == ['Tir : 20 s, tir permis, bip long', 'Repos : 40 s, tir interdit, deux bips'], f'résumé du programme : {lignes}')
    # Modification : une étape de plus, remontée d'un rang ; durée en minutes ; départ au hasard ; saisies fausses refusées une à une.
    p.tap('[role=dialog] [data-action="modifier"]'); p.wait_for_selector('#prog-nom')
    p.tap('[data-action="ajouter"]'); p.wait_for_selector('#ph-nom-2')
    p.fill('#ph-nom-2', 'Récup'); p.fill('#ph-duree-2', '1:30'); p.select_option('#ph-son-2', 'bip-grave')
    p.tap('[data-action="monter:2"]'); p.wait_for_function("document.getElementById('ph-nom-1').value === 'Récup'")
    verifier([p.input_value(x) for x in ('#ph-nom-0', '#ph-nom-1', '#ph-duree-1', '#ph-son-1', '#ph-nom-2', '#ph-duree-2')] == ['Tir', 'Récup', '1:30', 'bip-grave', 'Repos', '40'], 'étape remontée : l\'ordre et les saisies suivent')
    p.fill('#ph-duree-0', 'abc'); p.tap('[role=dialog] [data-action="garder"]'); p.wait_for_selector('#ph-duree-0-erreur:not([hidden])')
    verifier('Indique une durée' in p.inner_text('#ph-duree-0-erreur'), 'durée illisible refusée')
    p.fill('#ph-duree-0', '10'); p.fill('#prog-tours', '2')
    p.select_option('#prog-depart', 'hasard'); p.wait_for_selector('#prog-depart-max')
    verifier(p.input_value('#ph-duree-0') == '10' and p.input_value('#prog-tours') == '2', 'changer le départ ne perd pas la saisie en cours')
    p.fill('#prog-depart-s', '3'); p.fill('#prog-depart-max', '2'); p.tap('[role=dialog] [data-action="garder"]'); p.wait_for_selector('#prog-depart-max-erreur:not([hidden])')
    verifier('doit dépasser le plus court' in p.inner_text('#prog-depart-max-erreur'), 'délai le plus long trop court : refusé')
    p.fill('#prog-depart-max', '6'); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    prog = lire_fiches(s, 'minuteur_programmes')
    verifier(len(prog) == 1 and prog[0]['phases'] == [{'nom': 'Tir', 'duree_s': 10, 'tir': True, 'son': 'bip-long'}, {'nom': 'Récup', 'duree_s': 90, 'tir': False, 'son': 'bip-grave'}, {'nom': 'Repos', 'duree_s': 40, 'tir': False, 'son': 'double-bip'}]
             and prog[0]['tours'] == 2 and prog[0]['depart'] == {'mode': 'hasard', 's': 3, 'max_s': 6}, f'programme enregistré : {prog}')
    verifier('3 étapes · 2 tours · 4 min 40 s' in p.inner_text('#liste-programmes'), f'résumé : « {p.inner_text("#liste-programmes")} »')
    # Déroulement : départ au hasard (temps caché), vert pour le tir, rouge sinon, deux tours, fin.
    laisses = []
    p.tap('[data-programme]'); p.wait_for_selector('#programme-deroule'); p.tap('[role=dialog] [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours')
    m = minuteur(s)
    verifier(m['mot'] == 'PRÊT' and m['tir'] is False and 2500 < m['reste_ms'] <= 6000 and p.inner_text('#min-temps') == '…' and fond_minuteur(p) == rouge, f'départ au hasard : {m["mot"]}, {m["reste_ms"]} ms, temps affiché « {p.inner_text("#min-temps")} »')
    p.clock.run_for(6100); attendre_mot(s, 'TIR')
    verifier(fond_minuteur(p) == vert and p.inner_text('#min-detail') == 'Tour 1 sur 2' and dernier_son(s)['son'] == 'bip-long', f'tir : fond {fond_minuteur(p)}, « {p.inner_text("#min-detail")} »')
    preuve = s.capture('F49_tir')
    passer_temps(s, 10, 'RÉCUP', laisses)
    verifier(fond_minuteur(p) == rouge and dernier_son(s)['son'] == 'bip-grave' and 'Ensuite : REPOS, 40 s' in p.inner_text('#min-ensuite'), 'récupération : rouge, son grave, suite annoncée')
    passer_temps(s, 90, 'REPOS', laisses); passer_temps(s, 40, 'TIR', laisses)
    verifier(p.inner_text('#min-detail') == 'Tour 2 sur 2' and fond_minuteur(p) == vert, 'second tour')
    passer_temps(s, 10, 'RÉCUP', laisses); passer_temps(s, 90, 'REPOS', laisses); passer_temps(s, 40, 'TERMINÉ', laisses)
    m = minuteur(s)
    verifier(m['attente'] == 'fin' and dernier_son(s)['son'] == 'triple-bip' and fond_minuteur(p) == rouge and p.is_visible('#btn-min-recommencer') and not p.query_selector('#btn-min-pause'), f'fin : {m["attente"]}')
    vues = {x['i']: x for x in m['entrees']}
    ecarts = [(m['etapes'][i][0], m['etapes'][i][1], vues[i + 1]['vu'] - vues[i]['vu']) for i in laisses]
    verifier(len(ecarts) == 6 and all(abs(mesure - duree * 1000) <= 200 for _, duree, mesure in ecarts), f'durées mesurées : {ecarts}')
    geste(p, '#btn-min-recommencer'); attendre_mot(s, 'PRÊT')
    arreter_minuteur(p); p.wait_for_selector('#liste-programmes')
    verifier('Minuteur arrêté.' in p.inner_text('#minuteur-annonce'), 'arrêt : retour à la liste')
    # Deux programmes ne portent pas le même nom.
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'vitesse 20'); p.tap('[role=dialog] [data-action="garder"]'); p.wait_for_selector('#prog-nom-erreur:not([hidden])')
    verifier('déjà un programme de ce nom' in p.inner_text('#prog-nom-erreur'), 'nom en double refusé')
    # Une seule étape ne se retire pas.
    p.tap('[data-action="retirer:1"]'); p.wait_for_function("!document.getElementById('ph-nom-1')")
    verifier(len(p.query_selector_all('[data-action^="retirer"]')) == 0 and len(p.query_selector_all('fieldset.etape')) == 1, 'la dernière étape ne se retire pas')
    p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    # Une épreuve recopiée en programme libre, puis supprimée.
    p.tap('[data-epreuve="821"]'); p.wait_for_selector('#epreuve-deroule'); p.tap('[role=dialog] [data-action="copier"]'); fermee(p)
    verifier('« 821, à ma façon »' in p.inner_text('#minuteur-annonce') and len(lire_fiches(s, 'minuteur_programmes')) == 2, 'copie de l\'épreuve 821 créée')
    copie = next(f for f in lire_fiches(s, 'minuteur_programmes') if f['nom'] == '821, à ma façon')
    verifier(len(copie['phases']) == 20 and [x['duree_s'] for x in copie['phases'] if x['tir']] == [30, 30, 30, 20, 20], f'copie : {len(copie["phases"])} étapes')
    p.tap(f'[data-programme="{copie["id"]}"]'); p.wait_for_selector('#programme-deroule'); p.tap('[role=dialog] [data-action="modifier"]'); p.wait_for_selector('#prog-nom')
    supprimer_fiche(p)
    verifier([f['nom'] for f in lire_fiches(s, 'minuteur_programmes')] == ['Vitesse 20'] and 'supprimé' in p.inner_text('#minuteur-annonce'), 'copie supprimée')
    s.sans_erreur(); s.fermer()
    return 'programme créé d\'un toucher à partir de l\'exemple ; étape ajoutée et remontée, durée « 1:30 », saisies fausses refusées une à une ; départ au hasard entre 3 et 6 s, temps caché ; deux tours en vert et rouge, 6 étapes tenues à 0,2 s près ; fin, « Recommencer », arrêt ; nom en double refusé ; épreuve 821 recopiée (20 étapes) puis supprimée', preuve


def fichier_wav(dossier, nom, secondes=0.3):
    import math as _m, struct, wave
    chemin = Path(dossier) / nom
    with wave.open(str(chemin), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
        w.writeframes(b''.join(struct.pack('<h', int(12000 * _m.sin(2 * _m.pi * 880 * k / 8000))) for k in range(int(8000 * secondes))))
    return chemin


@essai('F50', 'Minuteur : sons', 'Chaque commandement du TAR a son son, au choix ; un fichier audio du téléphone s\'importe, reste après rechargement, se joue à l\'étape voulue ; un fichier qui n\'est pas un son, trop gros ou illisible est refusé avec la consigne ; un son supprimé est remplacé par un bip')
def f50(nav):
    dossier = Path(tempfile.mkdtemp(prefix='sons-'))
    cloche = fichier_wav(dossier, 'cloche.wav')
    (dossier / 'notes.txt').write_text('ceci n\'est pas un son')
    (dossier / 'gros.wav').write_bytes(b'\0' * (2 * 1024 * 1024 + 10))
    (dossier / 'faux.mp3').write_text('pas de musique ici')
    s = session_horloge(nav); p = s.ouvrir(); aller_minuteur(s)
    p.tap('#btn-sons'); p.wait_for_selector('#son-tirez')
    choix = {c: p.input_value(f'#son-{c}') for c in ('chargez', 'attention', 'tirez', 'stop')}
    verifier(choix == {'chargez': 'bip-grave', 'attention': 'bip-court', 'tirez': 'bip-long', 'stop': 'double-bip'}, f'sons d\'origine : {choix}')
    p.select_option('#son-tirez', 'bip-grave-long')
    for _ in range(30):
        if (lire_reglage(s, 'sons_tar') or {}).get('tirez') == 'bip-grave-long':
            break
        p.wait_for_timeout(100)
    verifier((lire_reglage(s, 'sons_tar') or {}).get('tirez') == 'bip-grave-long', 'le son choisi pour « tirez » doit être gardé')
    p.tap('[data-action="ecouter:tirez"]'); p.wait_for_function("(() => { const j = window.tir.etat().sons; return j.length && j[j.length - 1].son === 'bip-grave-long'; })()")
    verifier(dernier_son(s)['ok'] is True, f'« Écouter » : {dernier_son(s)}')
    # Import d'un fichier audio.
    p.set_input_files('#son-fichier', str(cloche)); p.wait_for_selector('#liste-sons')
    verifier('cloche' in p.inner_text('#liste-sons') and '0,3 s' in p.inner_text('#liste-sons'), f'son importé : « {p.inner_text("#liste-sons")} »')
    ident = next(v for v, n in p.eval_on_selector_all('#son-stop option', 'els => els.map(o => [o.value, o.textContent])') if n == 'cloche')
    verifier(ident.startswith('son:') and p.input_value('#son-tirez') == 'bip-grave-long', 'le son importé est proposé pour chaque commandement ; les choix déjà faits restent')
    p.select_option('#son-stop', ident)
    refus = {}
    for nom, mot in (('notes.txt', 'n\'est pas un son'), ('gros.wav', 'trop gros'), ('faux.mp3', 'ne se lit pas')):
        p.set_input_files('#son-fichier', str(dossier / nom)); p.wait_for_selector('#son-erreur:not([hidden])')
        refus[nom] = p.inner_text('#son-erreur')
        verifier(mot in refus[nom], f'{nom} : « {refus[nom]} »')
        p.evaluate("document.getElementById('son-erreur').hidden = true")
    verifier(len(lire_reglage(s, 'sons')) == 1, 'aucun fichier refusé n\'est gardé')
    preuve = s.capture('F50_sons', pleine=True)
    p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    # Le son importé reste après rechargement, et se joue à « stop ».
    p.reload(); p.wait_for_selector('#liste-epreuves'); p.tap('#btn-sons'); p.wait_for_selector('#son-stop')
    verifier('cloche' in p.inner_text('#liste-sons') and p.input_value('#son-stop') == ident and p.input_value('#son-tirez') == 'bip-grave-long', 'après rechargement : son importé et choix gardés')
    p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    demarrer_epreuve(s, '830'); geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ')
    verifier(dernier_son(s)['son'] == 'bip-grave-long' and dernier_son(s)['ok'], f'« tirez » avec le son choisi : {dernier_son(s)}')
    passer_temps(s, 180, 'STOP')
    verifier(dernier_son(s)['son'] == ident and dernier_son(s)['ok'] is True, f'« stop » avec le son importé : {dernier_son(s)}')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-jeter')
    confirmer = deux_temps(p, '#btn-match-jeter', 'Confirmer')
    verifier(lire_reglage(s, 'match_en_cours') is not None, 'un seul toucher sur « Ne pas garder » ne jette rien')
    confirmer(); p.wait_for_selector('#liste-epreuves')
    verifier('Match non gardé.' in p.inner_text('#minuteur-annonce') and lire_fiches(s, 'matchs') == [] and lire_reglage(s, 'match_en_cours') is None, 'match non gardé')
    # Un programme libre utilise le son importé ; le son est ensuite supprimé.
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Avec cloche'); p.select_option('#prog-depart', 'aucun'); p.wait_for_function("!document.getElementById('prog-depart-s')")
    p.select_option('#ph-son-0', ident); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    p.tap('#btn-sons'); p.wait_for_selector('#liste-sons')
    confirmer = deux_temps(p, f'[data-action="oter:{ident[4:]}"]', 'Confirmer')
    verifier(len(lire_reglage(s, 'sons')) == 1, 'un seul toucher sur « Supprimer » ne supprime pas le son')
    confirmer(); p.wait_for_function("!document.getElementById('liste-sons')")
    verifier('Aucun son importé.' in p.inner_text('[role=dialog]') and p.input_value('#son-stop') == 'double-bip' and lire_reglage(s, 'sons_tar')['stop'] == 'double-bip' and lire_reglage(s, 'sons') == [] and lire_reglage(s, ident) is None, 'son supprimé : « stop » reprend son bip d\'origine, le fichier n\'est plus gardé')
    p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    p.tap('[data-programme]'); p.wait_for_selector('#programme-deroule')
    verifier('son supprimé' in p.inner_text('#programme-deroule li'), f'programme : « {p.inner_text("#programme-deroule li")} »')
    p.tap('[role=dialog] [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); attendre_mot(s, 'TIR')
    d = dernier_son(s)
    verifier(d['son'] == ident and d['ok'] is False and 'bip court à la place' in d['pourquoi'], f'son supprimé à l\'étape : {d}')
    arreter_minuteur(p); p.wait_for_selector('#liste-epreuves')
    s.sans_erreur(); s.fermer(); shutil.rmtree(dossier, ignore_errors=True)
    return 'quatre commandements, quatre sons au choix, gardés ; fichier audio importé (0,3 s), toujours là après rechargement, joué à « stop » ; fichier texte, fichier de plus de 2 Mo et faux MP3 refusés avec la consigne ; son supprimé : « stop » reprend son bip, et l\'étape d\'un programme sonne d\'un bip court. Entendre le son se vérifie sur le téléphone', preuve


@essai('F51', 'Photo : date du tir corrigée', 'Une photo analysée un autre jour que celui du tir se remet à sa date ; le carnet et la liste des séries suivent ; une date à venir est refusée ; un tir en direct ne propose pas de changer sa date')
def f51(nav):
    ph = photos()
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    serie_photo(s, ph['dossier'] / 'double.png')
    aujourd_hui, il_y_a_10, demain = (p.evaluate(f"new Date(Date.now() + ({k}) * 86400000).toLocaleDateString('sv-SE')") for k in (0, -10, 1))
    verifier(p.is_visible('#btn-date') and re.search(r'\d\d:\d\d', p.inner_text('#date-serie')) is not None, f'série sur photo : date avec l\'heure, et bouton pour la changer (« {p.inner_text("#date-serie")} »)')
    p.tap('#btn-date'); p.wait_for_selector('#serie-date')
    verifier(p.input_value('#serie-date') == aujourd_hui and p.get_attribute('#serie-date', 'max') == aujourd_hui, 'la feuille propose la date du jour, sans jour à venir')
    p.fill('#serie-date', demain); p.tap('[role=dialog] [data-action="garder"]'); p.wait_for_selector('#serie-date-erreur:not([hidden])')
    verifier('aujourd\'hui au plus tard' in p.inner_text('#serie-date-erreur'), 'date à venir refusée')
    p.fill('#serie-date', il_y_a_10); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    serie = lire_fiches(s, 'series')[0]
    jour_garde = p.evaluate("(d) => new Date(d).toLocaleDateString('sv-SE')", serie['debut_le'])
    verifier(jour_garde == il_y_a_10 and serie['date_corrigee'] is True and len(lire_fiches(s, 'seances')) == 2, f'série datée du {jour_garde}, rangée dans la séance de ce jour-là')
    texte = p.inner_text('#date-serie')
    verifier(re.search(r'\d\d:\d\d', texte) is None and il_y_a_10[:4] in texte and 'd\'après une photo' in texte, f'date affichée sans heure : « {texte} »')
    preuve = s.capture('F51_date_corrigee')
    attendu = f'Dernière pratique : {jour_fr(__import__("datetime").date.fromisoformat(il_y_a_10))}'
    aller_materiel(s)
    verifier(attendu in p.inner_text('#carnet-resume'), f'carnet : « {p.inner_text("#carnet-resume")} »')
    p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('#liste-series')
    verifier(re.search(r'\d\d:\d\d', p.inner_text('#liste-series .titre')) is None, 'liste des séries : date sans heure')
    # Un tir en direct est daté par le tir lui-même.
    p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#btn-essai'); s.essai_pret(); s.tirer(2); s.terminer()
    verifier(not p.query_selector('#btn-date'), 'un tir en direct ne propose pas de changer sa date')
    s.sans_erreur(); s.fermer()
    return f'photo analysée aujourd\'hui, remise au {il_y_a_10} : série, séance, carnet (« {attendu} ») et liste suivent, sans heure inventée ; jour à venir refusé ; pas de changement de date pour un tir en direct', preuve


@essai('F52', 'Photo : coups tirés d\'une main, trou voisin', 'Deux boutons, moins et plus, règlent le nombre de coups sans clavier ; un amas dont tous les ronds ont été retirés n\'est plus désigné, même si un trou tout proche garde le sien')
def f52(nav):
    ph = photos(); v = ph['verite']['voisin']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir')
    donner_photo(s, ph['dossier'] / 'voisin.png'); p.select_option('#photo-calibre', '0')
    loin_de = lambda point, pts: min(math.hypot(point[0] - q['x'], point[1] - q['y']) for q in pts)
    e0 = etat_photo(s); n0 = len(e0['impacts'])
    de_la_ligne = [m for m in e0['impacts'] if loin_de((m['xMm'], m['yMm']), v['ligne']) < 5.4 and loin_de((m['xMm'], m['yMm']), [v['voisin']]) > 3.6]
    du_voisin = [m for m in e0['impacts'] if loin_de((m['xMm'], m['yMm']), [v['voisin']]) < 3.6]
    verifier(len(du_voisin) == 1 and len(de_la_ligne) == 2 and n0 == 6, f'photo : {n0} impacts, {len(de_la_ligne)} dans l\'amas en ligne, {len(du_voisin)} sur le trou voisin')
    # Boutons « plus » et « moins » : champ vide, on part du nombre d'impacts.
    tailles = p.eval_on_selector_all('#btn-coups-moins, #btn-coups-plus', 'els => els.map(e => Math.round(Math.min(e.getBoundingClientRect().width, e.getBoundingClientRect().height)))')
    verifier(min(tailles) >= 44 and p.get_attribute('#btn-coups-plus', 'aria-label') == 'Un coup de plus' and p.get_attribute('#btn-coups-moins', 'aria-label') == 'Un coup de moins', f'boutons : {tailles}')
    p.tap('#btn-coups-plus')
    verifier(p.input_value('#photo-coups') == str(n0 + 1) and 'il en manque 1' in p.inner_text('#photo-ecart'), f'« plus » depuis un champ vide : {p.input_value("#photo-coups")}, « {p.inner_text("#photo-ecart")} »')
    r1 = repere_mm(s)
    verifier(r1 is not None and loin_de(r1, v['ligne']) < 5.4, f'tous les ronds en place : l\'amas en ligne est désigné (cercle {r1})')
    preuve = s.capture('F52_plus_moins', pleine=True)
    p.tap('#btn-coups-moins')
    verifier(p.input_value('#photo-coups') == str(n0) and 'Le compte y est' in p.inner_text('#photo-ecart'), '« moins » : le compte y est')
    p.tap('#btn-coups-moins')
    verifier(p.input_value('#photo-coups') == str(n0 - 1) and '1 de trop' in p.inner_text('#photo-ecart'), f'« moins » encore : « {p.inner_text("#photo-ecart")} »')
    for _ in range(n0 + 3):
        p.tap('#btn-coups-moins')
    verifier(p.input_value('#photo-coups') == '1', 'le nombre de coups ne descend pas sous 1')
    p.fill('#photo-coups', '')
    p.tap('#btn-coups-moins')
    verifier(p.input_value('#photo-coups') == str(n0 - 1), '« moins » depuis un champ vide part aussi du nombre d\'impacts')
    # Les deux ronds de l'amas retirés : l'amas n'est plus désigné, alors que le trou voisin garde son rond.
    for m in de_la_ligne:
        toucher_mm(s, m['xMm'], m['yMm'])
    e1 = etat_photo(s)
    verifier(len(e1['impacts']) == n0 - 2 and plus_proche(e1['impacts'], v['voisin']) < 3.6, 'ronds de l\'amas retirés, rond du voisin gardé')
    p.fill('#photo-coups', str(n0 - 1))
    r2 = repere_mm(s)
    verifier(r2 is None or loin_de(r2, v['ligne']) > 9, f'l\'amas sans rond ne doit plus être désigné (cercle {r2}, message « {p.inner_text("#photo-ecart")} »)')
    # Témoin : ce voisin est bien dans le cercle que regardait l'ancienne règle.
    k = next(c for c in e0['candidats'] if loin_de((c['x'], c['y']), v['ligne']) < 9)
    trou = e0.get('trouMm') or 9
    dans_le_cercle = math.hypot(du_voisin[0]['xMm'] - k['bx'], du_voisin[0]['yMm'] - k['by']) <= k['portee'] + 0.25 * trou
    verifier(dans_le_cercle, 'témoin : le trou voisin devait être dans le cercle de l\'ancienne règle, sinon l\'essai ne prouve rien')
    # Un rond reposé sur l'amas : il est de nouveau désigné.
    toucher_mm(s, v['ligne'][1]['x'], v['ligne'][1]['y'])
    p.fill('#photo-coups', str(len(etat_photo(s)['impacts']) + 1))
    r3 = repere_mm(s)
    verifier(r3 is not None and loin_de(r3, v['ligne']) < 5.4, f'rond reposé sur l\'amas : il est de nouveau désigné (cercle {r3})')
    s.sans_erreur(); s.fermer()
    return f'boutons « moins » et « plus » de {min(tailles)} points de côté au moins, depuis un champ vide ou rempli, jamais sous 1 ; amas en ligne désigné quand il porte ses ronds, plus désigné quand ils sont retirés alors que le trou voisin (dans le cercle de l\'ancienne règle) garde le sien, désigné de nouveau dès qu\'un rond y revient', preuve


GESTES = "(() => { const m = window.tir.etat().minuteur; return !!m && m.gestes; })()"


def contraste(c1, c2):
    """Rapport de contraste entre deux couleurs écrites « rgb(r, g, b) »."""
    def lum(c):
        v = [int(x) / 255 for x in re.findall(r'\d+', c)[:3]]
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    a, b = sorted((lum(c1), lum(c2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


@essai('F53', 'Minuteur : touchers doubles, page rechargée, bouton retour', 'Un doigt qui rebondit ne met pas en pause, n\'arme pas l\'arrêt et n\'ouvre rien ; « Confirmer l\'arrêt » se désarme seul ; une page rechargée sur un « stop » fait noter les gongs sans rejouer la série ; le bouton retour ramène à la liste, avec le match à reprendre')
def f53(nav):
    s = session_horloge(nav); p = s.ouvrir(); aller_minuteur(s)
    # Toucher double sur « Démarrer l'épreuve » : le minuteur part, rien d'autre.
    p.tap('[data-epreuve="830"]'); p.wait_for_selector('#epreuve-deroule')
    double_toucher(p, '[role=dialog] [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(600)
    m = minuteur(s)
    verifier(m['mot'] == 'PRÉPARATION' and m['arret'] is False and m['pause'] is False and not p.query_selector('[role=dialog]') and p.inner_text('#btn-min-arreter') == 'Arrêter', f'toucher double au départ : {m["mot"]}, arrêt armé {m["arret"]}, pause {m["pause"]}, feuille ouverte {bool(p.query_selector("[role=dialog]"))}')
    verifier(p.evaluate('location.hash') == '#/minuteur/cours', f'le plein écran a sa propre adresse ({p.evaluate("location.hash")})')
    # Toucher double sur « Arrêter » : l'arrêt est armé, pas fait. Il se désarme seul au bout de quelques secondes.
    p.wait_for_function(GESTES); double_toucher(p, '#btn-min-arreter'); p.wait_for_timeout(500)
    verifier(p.query_selector('#minuteur-cours') is not None and minuteur(s)['arret'] is True and 'Confirmer' in p.inner_text('#btn-min-arreter'), 'un toucher double sur « Arrêter » n\'arrête pas')
    p.clock.run_for(4300); p.wait_for_function("document.getElementById('btn-min-arreter').textContent === 'Arrêter'")
    verifier(minuteur(s)['arret'] is False and minuteur(s)['mot'] == 'PRÉPARATION', '« Confirmer l\'arrêt » se désarme seul')
    # Page rechargée en plein premier tir : rien n'est perdu, on reprend au chargement, sans coup compté.
    geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ')
    brouillon_note(s, 0, 'TIREZ')
    p.reload(); p.wait_for_selector('#match-interrompu')
    texte = p.inner_text('#match-interrompu')
    verifier(p.evaluate('location.hash') == '#/minuteur' and 'aucune série sur gongs notée' in texte and 'Reprise au chargement : Essais : 5 coups en 3 min.' in texte and p.inner_text('#btn-match-reprendre') == 'Reprendre le match', f'rechargée pendant « tirez » : « {texte} »')
    p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours')
    m = minuteur(s)
    verifier(m['mot'] == 'CHARGEZ' and m['coups'] == 0 and p.inner_text('#min-ou') == 'Épreuve 830 · série 1 sur 6', f'reprise : {m["mot"]}, {m["coups"]} coup')
    geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ'); passer_temps(s, 180, 'STOP')
    # Toucher double sur « Série suivante » : « Pause » prend la même place, il ne doit pas recevoir le second toucher.
    p.wait_for_function(GESTES); double_toucher(p, '#btn-min-suite'); attendre_mot(s, 'CHARGEZ'); p.wait_for_timeout(600)
    m = minuteur(s)
    verifier(m['pause'] is False and m['mot'] == 'CHARGEZ' and m['arret'] is False and p.inner_text('#min-mot') == 'CHARGEZ' and m['reste_ms'] < 59500, f'toucher double sur « Série suivante » : pause {m["pause"]}, « {p.inner_text("#min-mot")} », {m["reste_ms"]} ms')
    geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ'); passer_temps(s, 420, 'STOP'); geste(p, '#btn-min-suite')
    attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION'); passer_temps(s, 7, 'TIREZ'); passer_temps(s, 20, 'STOP'); p.wait_for_selector('#gongs')
    # Page rechargée sur ce « stop », avant d'avoir noté les gongs : on y revient, la série n'est pas rejouée.
    b = brouillon_note(s, 0, 'STOP')
    verifier(b['compte'] is True and b['coups'] == 20 and bool(b.get('id')), f'match gardé dès l\'arrivée sur « stop » : {b}')
    p.reload(); p.wait_for_selector('#match-interrompu')
    texte = p.inner_text('#match-interrompu')
    verifier('Tu en étais aux gongs de « Vitesse 20 s, série 1 sur 2 ».' in texte and p.inner_text('#btn-match-reprendre') == 'Reprendre : noter les gongs', f'rechargée sur « stop » : « {texte} », bouton « {p.inner_text("#btn-match-reprendre")} »')
    preuve = s.capture('F53_match_a_reprendre')
    p.tap('#btn-match-reprendre'); p.wait_for_selector('#gongs')
    m = minuteur(s)
    verifier(m['mot'] == 'STOP' and m['coups'] == 20 and m['valide'] is False and m['series'] == [], f'reprise sur « stop » : gongs à noter, {m["coups"]} coups (20 attendus, pas 25)')
    # Toucher double sur « Valider » : « Série suivante » prend la même place.
    p.tap('[data-gong="0"]'); p.tap('[data-gong="1"]'); p.wait_for_function(GESTES)
    double_toucher(p, '#btn-gongs-valider'); p.wait_for_selector('#gongs-notes'); p.wait_for_timeout(600)
    m = minuteur(s)
    verifier(m['mot'] == 'STOP' and m['valide'] is True and len(m['series']) == 1 and m['arret'] is False and p.inner_text('#btn-min-arreter') == 'Arrêter', f'toucher double sur « Valider » : {m["mot"]}, {len(m["series"])} série, arrêt armé {m["arret"]}')
    # Bouton retour du téléphone, match commencé : retour à la liste du minuteur, le match attend.
    brouillon_note(s, 1, 'STOP')
    p.go_back(); p.wait_for_selector('#match-interrompu')
    texte = p.inner_text('#match-interrompu')
    verifier(p.evaluate('location.hash') == '#/minuteur' and '1 série sur gongs notée' in texte and 'Reprise après « Vitesse 20 s, série 1 sur 2 ».' in texte and minuteur(s) is None, f'bouton retour : « {texte} »')
    p.tap('#btn-match-reprendre'); p.wait_for_selector('#gongs-notes')
    m = minuteur(s)
    verifier(m['valide'] is True and m['coups'] == 20 and '2 gongs sur 5, 10 points' in p.inner_text('#gongs-notes'), 'match repris après le bouton retour : la série notée est là')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-jeter')
    deux_temps(p, '#btn-match-jeter', 'Confirmer')(); p.wait_for_selector('#liste-epreuves')
    verifier(lire_reglage(s, 'match_en_cours') is None and lire_fiches(s, 'matchs') == [], 'match non gardé : plus rien en attente')
    # Bouton retour avant le premier coup : pas de match à reprendre.
    demarrer_epreuve(s, '830'); geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); brouillon_note(s, 0, 'CHARGEZ')
    p.go_back(); p.wait_for_selector('#liste-epreuves')
    verifier(not p.query_selector('#match-interrompu') and lire_reglage(s, 'match_en_cours') is None, 'quitté avant le premier coup : rien à reprendre')
    # L'adresse du plein écran, ouverte sans minuteur en cours, ramène à la liste.
    p.evaluate("location.hash = '#/minuteur/cours'"); p.wait_for_function("location.hash === '#/minuteur'"); p.wait_for_selector('#liste-epreuves')
    s.sans_erreur(); s.fermer()
    return 'toucher double sur « Démarrer », « Arrêter », « Série suivante » et « Valider » : ni pause, ni arrêt, ni feuille ouverte ; « Confirmer l\'arrêt » désarmé seul après 4 s ; page rechargée pendant « tirez » : reprise au chargement, 0 coup ; rechargée sur « stop » : gongs à noter, 20 coups et non 25 ; bouton retour : liste du minuteur et match à reprendre, rien si aucun coup n\'est tiré', preuve


@essai('F54', 'Minuteur : téléphone mis en veille pendant un match', 'Un « tirez » que personne n\'a vu ne compte aucun coup : au réveil, le minuteur reprend au chargement de la série et le dit ; un « tirez » vu puis fini pendant la veille reste compté')
def f54(nav):
    s = session_horloge(nav); p = s.ouvrir(); aller_minuteur(s); demarrer_epreuve(s, '830')
    # Une heure de veille pendant la préparation : chargement, tir et « stop » des essais seraient passés tout seuls.
    p.clock.fast_forward(3600000); attendre_mot(s, 'CHARGEZ')
    m = minuteur(s)
    verifier(m['i'] == 1 and m['coups'] == 0 and 57000 < m['reste_ms'] <= 60000 and 'Le téléphone s\'est mis en veille : le minuteur reprend au chargement.' in p.inner_text('#min-detail'), f'veille pendant la préparation : étape {m["i"]}, {m["coups"]} coup, « {p.inner_text("#min-detail")} »')
    verifier(dernier_son(s)['son'] == 'bip-grave' and dernier_son(s)['ok'] is True and p.inner_text('#min-ou') == 'Épreuve 830 · série 1 sur 6', f'au réveil, « chargez » sonne : {dernier_son(s)}')
    preuve = s.capture('F54_reveil')
    # Veille pendant le chargement : même chose, et la note disparaît quand le minuteur repart.
    p.clock.fast_forward(1800000); attendre_mot(s, 'CHARGEZ')
    m = minuteur(s)
    verifier(m['i'] == 1 and m['coups'] == 0 and 57000 < m['reste_ms'] <= 60000, f'veille pendant le chargement : étape {m["i"]}, {m["coups"]} coup')
    geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ')
    verifier('veille' not in p.inner_text('#min-detail'), 'la note de veille ne reste pas')
    # Le tireur a vu « tirez », puis le téléphone s'est éteint : la série a été tirée, elle compte. Le « stop » en retard ne sonne pas.
    p.clock.fast_forward(3600000); attendre_mot(s, 'STOP')
    m = minuteur(s)
    verifier(m['coups'] == 5 and m['attente'] == 'suite' and dernier_son(s)['ok'] is False and 'retard' in dernier_son(s)['pourquoi'], f'veille pendant le tir : {m["coups"]} coups, son {dernier_son(s)}')
    geste(p, '#btn-min-suite'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ'); passer_temps(s, 420, 'STOP'); geste(p, '#btn-min-suite')
    # Série sur gongs. Veille de douze secondes pendant « attention » : « tirez » a commencé depuis cinq secondes sans que personne le voie.
    attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION')
    i_charge = minuteur(s)['i'] - 1
    p.clock.fast_forward(12000); attendre_mot(s, 'CHARGEZ')
    m = minuteur(s)
    verifier(m['i'] == i_charge and m['coups'] == 15 and m['series'] == [] and 'veille' in p.inner_text('#min-detail'), f'veille pendant « attention » : étape {m["i"]} (attendue {i_charge}), {m["coups"]} coups')
    # Veille d'une heure pendant « attention » : le tir et le « stop » sont passés ; aucun gong à noter, aucun coup compté.
    geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION'); p.clock.fast_forward(3600000); attendre_mot(s, 'CHARGEZ')
    m = minuteur(s)
    verifier(m['i'] == i_charge and m['coups'] == 15 and not p.query_selector('#gongs'), f'veille d\'une heure : {m["coups"]} coups, pas de gongs demandés')
    # La série se tire ensuite normalement.
    verifier(serie_gongs(s, 20, [0, 1, 2]) == 'Valider : 3 gongs, 15 points' and minuteur(s)['coups'] == 20, f'série tirée après le réveil : {minuteur(s)["coups"]} coups')
    b = brouillon_note(s, 1, 'STOP')
    verifier(b['coups'] == 20, f'match gardé : {b["coups"]} coups')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-jeter'); deux_temps(p, '#btn-match-jeter', 'Confirmer')(); p.wait_for_selector('#liste-epreuves')
    s.sans_erreur(); s.fermer()
    return 'une heure de veille pendant la préparation, puis pendant le chargement : reprise au chargement, 0 coup compté, « chargez » sonne ; « tirez » vu puis veille : 5 coups comptés, « stop » en retard muet ; veille pendant « attention » (12 s, puis 1 h) : retour au chargement, 15 coups et non 20, aucun gong demandé ; série tirée ensuite : 20 coups', preuve


def champs_caches(p, tours=22):
    """Parcourt une feuille à la touche Tab ; rend les champs qui prennent le curseur en restant cachés sous le bouton collé au bas."""
    caches = []
    for _ in range(tours):
        p.keyboard.press('Tab')
        p.evaluate('new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok)))')   # la feuille se replace après l'image suivante
        c = p.evaluate("""(() => { const a = document.activeElement, pied = document.querySelector('[role=dialog] .pied');
          if (!a || !pied || pied.contains(a) || !(pied.compareDocumentPosition(a) & Node.DOCUMENT_POSITION_PRECEDING)) return null;
          const r = a.getBoundingClientRect(), q = pied.getBoundingClientRect();
          return r.bottom > q.top + 1 && r.top < q.bottom ? (a.id || a.dataset.action || a.tagName) : null; })()""")
        if c:
            caches.append(c)
    return caches


@essai('F55', 'Minuteur : nom très long, gros texte, petit écran, clavier', 'Un nom de 40 lettres sans espace n\'élargit aucun écran ; à 200 % de texte le temps tient dans l\'écran ; sur 320 points les dix gongs restent assez grands ; au clavier le curseur ne se perd pas et son cerne se voit ; « Enregistrer » reste en vue dans la feuille d\'un programme')
def f55(nav):
    long_nom = 'W' * 40
    deborde = depasse   # sur un téléphone, une page trop large s'élargit : on compare à la largeur de l'écran
    s = session_horloge(nav); p = s.ouvrir(); aller_minuteur(s)
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom')
    # La feuille est plus haute que l'écran, mais « Enregistrer » y reste en vue.
    f = p.evaluate("(() => { const d = document.querySelector('[role=dialog]'), b = d.querySelector('[data-action=garder]').getBoundingClientRect(); return { contenu: d.scrollHeight, vue: d.clientHeight, bas: Math.round(b.bottom), haut: Math.round(b.top), ecran: window.innerHeight }; })()")
    verifier(f['contenu'] > f['vue'] and 0 <= f['haut'] and f['bas'] <= f['ecran'], f'« Enregistrer » doit rester en vue sans faire défiler : {f}')
    preuve = s.capture('F55_enregistrer_en_vue')
    caches = champs_caches(p)
    verifier(caches == [], f'au clavier, champs cachés sous « Enregistrer » : {caches}')
    p.fill('#prog-nom', long_nom); p.fill('#ph-nom-0', long_nom); p.fill('#ph-duree-0', '2'); p.fill('#ph-duree-1', '2'); p.fill('#prog-tours', '1')
    p.select_option('#prog-depart', 'aucun'); p.wait_for_function("!document.getElementById('prog-depart-s')")
    p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    verifier(long_nom in p.inner_text('#minuteur-annonce') and deborde(p) <= 0, f'liste et annonce avec un nom de 40 lettres : dépasse de {deborde(p)} points')
    p.tap('[data-programme]'); p.wait_for_selector('#programme-deroule')
    large = p.eval_on_selector('[role=dialog]', 'd => d.scrollWidth - d.clientWidth')
    verifier(deborde(p) <= 0 and large <= 0, f'feuille du programme : dépasse de {deborde(p)} et {large} points')
    p.tap('[role=dialog] [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); attendre_mot(s, long_nom)
    dans = lambda sel: p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return r.left >= -0.5 && r.right <= window.innerWidth + 0.5; }')
    verifier(deborde(p) <= 0 and dans('#min-ou') and dans('#min-mot'), f'plein écran avec un nom de 40 lettres : dépasse de {deborde(p)} points')
    passer_temps(s, 2, 'REPOS'); passer_temps(s, 2, 'TERMINÉ')
    verifier(deborde(p) <= 0 and dans('#min-detail') and long_nom in p.inner_text('#min-detail'), f'fin du programme : dépasse de {deborde(p)} points')
    geste(p, '#btn-min-fermer'); p.wait_for_selector('#liste-programmes')
    # Clavier : le curseur reste sur les boutons après chaque action, et son cerne a la couleur du texte de l'écran.
    demarrer_epreuve(s, '830')
    verifier(p.get_attribute('#min-temps', 'role') == 'timer' and p.get_attribute('#min-temps', 'aria-hidden') is None, 'le temps restant doit pouvoir être lu par un lecteur d\'écran')
    p.keyboard.press('Tab')
    verifier(p.evaluate('document.activeElement.id') == 'btn-min-pause', f'première tabulation : {p.evaluate("document.activeElement.id")}')
    cerne = lambda: p.evaluate("(() => { const a = document.activeElement, c = getComputedStyle(a); return [c.outlineColor, c.outlineStyle, parseFloat(c.outlineWidth), a.matches(':focus-visible')]; })()")
    c = cerne(); rapport_rouge = contraste(c[0], fond_minuteur(p))
    verifier(c[3] and c[1] == 'solid' and c[2] >= 3 and c[0] == couleur_jeton(p, '--c-on-interdit') and rapport_rouge >= 3, f'cerne sur le rouge : {c}, contraste {rapport_rouge:.1f}')
    p.wait_for_function(GESTES); p.keyboard.press('Enter'); p.wait_for_selector('#btn-min-reprendre')
    c = cerne(); rapport_sombre = contraste(c[0], fond_minuteur(p))
    verifier(p.evaluate('document.activeElement.id') == 'btn-min-reprendre' and c[3] and rapport_sombre >= 3, f'après « Pause » au clavier : curseur sur « {p.evaluate("document.activeElement.id")} », contraste {rapport_sombre:.1f}')
    p.wait_for_function(GESTES); p.keyboard.press('Enter'); p.wait_for_selector('#btn-min-pause')
    verifier(p.evaluate('document.activeElement.id') == 'btn-min-pause', f'après « Reprendre » : curseur sur « {p.evaluate("document.activeElement.id")} »')
    p.keyboard.press('Tab'); p.wait_for_function(GESTES); p.keyboard.press('Enter'); attendre_mot(s, 'CHARGEZ')
    verifier(p.evaluate('document.activeElement.id') == 'btn-min-passer', f'après « Passer cette attente » : curseur sur « {p.evaluate("document.activeElement.id")} »')
    p.wait_for_function(GESTES); p.keyboard.press('Enter'); attendre_mot(s, 'TIREZ')
    c = cerne(); rapport_vert = contraste(c[0], fond_minuteur(p))
    verifier(p.evaluate('document.activeElement.id') == 'btn-min-pause' and c[0] == couleur_jeton(p, '--c-on-permis') and rapport_vert >= 3, f'pendant « tirez » : curseur sur « {p.evaluate("document.activeElement.id")} », cerne {c[0]}, contraste {rapport_vert:.1f}')
    arreter_minuteur(p); p.wait_for_selector('#liste-epreuves')
    s.sans_erreur(); s.fermer()
    # Texte grossi à 200 % sur un écran de 320 points : le temps et le mot tiennent ; les dix gongs de 821 restent assez grands.
    s = session_horloge(nav, viewport={'width': 320, 'height': 568}); p = s.ouvrir(); aller_minuteur(s)
    mesures = {}
    for taille in ('100', '200'):
        if taille == '200':
            p.add_style_tag(content='html { font-size: 200% !important; }')
        demarrer_epreuve(s, '821')
        dans = lambda sel: p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return r.left >= -0.5 && r.right <= window.innerWidth + 0.5; }')
        verifier(deborde(p) <= 0 and dans('#min-temps') and dans('#min-mot') and p.inner_text('#min-temps') in ('5:00', '4:59'), f'texte à {taille} % : « {p.inner_text("#min-temps")} » dépasse de {deborde(p)} points')
        largeur_temps, lignes_temps = p.eval_on_selector('#min-temps', 'e => { const r = document.createRange(); r.selectNodeContents(e); return [Math.round(r.getBoundingClientRect().width), r.getClientRects().length]; }')
        verifier(largeur_temps <= 320 - 32 and lignes_temps == 1 and p.evaluate('window.innerWidth') == 320, f'texte à {taille} % : le temps fait {largeur_temps} points de large sur {lignes_temps} ligne(s), écran vu large de {p.evaluate("window.innerWidth")}')
        geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION'); passer_temps(s, 7, 'TIREZ'); passer_temps(s, 30, 'STOP')
        geste(p, '#btn-min-suite'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION'); passer_temps(s, 7, 'TIREZ'); passer_temps(s, 30, 'STOP'); p.wait_for_selector('#gongs')
        tailles = p.eval_on_selector_all('#gongs .gong', 'els => els.map(e => Math.round(Math.min(e.getBoundingClientRect().width, e.getBoundingClientRect().height)))')
        verifier(len(tailles) == 10 and min(tailles) >= 44 and deborde(p) <= 0, f'texte à {taille} % : gongs de {tailles} points, dépasse de {deborde(p)}')
        mesures[taille] = (largeur_temps, min(tailles))
        if taille == '200':
            s.capture('F55_gongs_320_200')
        arreter_minuteur(p); p.wait_for_selector('#btn-match-jeter'); deux_temps(p, '#btn-match-jeter', 'Confirmer')(); p.wait_for_selector('#liste-epreuves')
    s.sans_erreur(); s.fermer()
    return f'nom de 40 lettres sans espace : liste, feuille et plein écran ne dépassent pas ; « Enregistrer » en vue dans une feuille de {f["contenu"]} points pour un écran de {f["ecran"]} ; clavier : curseur gardé après chaque action, cerne de la couleur du texte (contraste {rapport_rouge:.1f} sur rouge, {rapport_vert:.1f} sur vert, {rapport_sombre:.1f} en pause) ; écran de 320 points : temps large de {mesures["100"][0]} points à 100 % et {mesures["200"][0]} à 200 %, gongs de 821 d\'au moins {mesures["100"][1]} et {mesures["200"][1]} points', preuve


@essai('F56', 'Minuteur : deux fenêtres, durées en heures, navigateur sans stockage', 'Un toucher double ne copie qu\'une fois ; deux fenêtres ne créent pas deux programmes du même nom, ni deux fois le même match ; « 1h30 » est refusé au lieu d\'être pris pour 1 min 30 ; sans stockage, chaque partie de l\'appli prévient')
def f56(nav):
    s = session_horloge(nav); p = s.ouvrir(); s.choisir('c50'); aller_materiel(s)
    creer_lot(s, 'Lot jumeau', 100, '')
    creer_arme(s, 'Pistolet A', distance='25', calibre='5.6', lot=lire_fiches(s, 'munitions')[0]['id'])
    # « Enregistrer » touché deux fois sans délai : une seule arme, cinq fois de suite (défaut ancien, vu par intermittence).
    # Les deux premières fois, deux envois dans le même instant (le cas sûr) ; ensuite de vrais touchers collés (le cas vu par intermittence).
    for k in range(5):
        p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); p.fill('#fiche-arme-nom', f'Double {k}'); p.fill('#fiche-arme-distance', '25')
        if k < 2:
            p.evaluate("const f = document.querySelector('[role=dialog] form'); f.requestSubmit(); f.requestSubmit();")
        else:
            double_toucher(p, '[role=dialog] [data-action="garder"]', 0)
        fermee(p); p.wait_for_timeout(250)
    noms_armes = sorted(f['nom'] for f in lire_fiches(s, 'armes'))
    verifier(noms_armes == [f'Double {k}' for k in range(5)] + ['Pistolet A'], f'armes après cinq touchers doubles : {noms_armes}')
    aller_minuteur(s)
    # « 1h30 » : refusé, avec la consigne ; « 1:30 » : une minute trente.
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Durées')
    for heure in ('1h30', '2h', '1 h 30', '1.30', '1,30'):
        p.fill('#ph-duree-0', heure); p.tap('[role=dialog] [data-action="garder"]'); p.wait_for_selector('#ph-duree-0-erreur:not([hidden])')
        message = p.inner_text('#ph-duree-0-erreur')
        verifier('des secondes (20) ou des minutes et secondes (1:30)' in message and ('Pas d\'heures ici' in message) == ('h' in heure) and lire_fiches(s, 'minuteur_programmes') == [], f'« {heure} » : refusé, rien d\'enregistré (« {message} »)')
    p.fill('#ph-duree-0', '1:30'); p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    verifier(lire_fiches(s, 'minuteur_programmes')[0]['phases'][0]['duree_s'] == 90, '« 1:30 » : 90 secondes')
    # Toucher double sur « Copier en programme libre » : une seule copie.
    p.tap('[data-epreuve="830"]'); p.wait_for_selector('#epreuve-deroule'); double_toucher(p, '[role=dialog] [data-action="copier"]', 20); fermee(p); p.wait_for_timeout(500)
    noms = sorted(f['nom'] for f in lire_fiches(s, 'minuteur_programmes'))
    verifier(noms == ['830, à ma façon', 'Durées'] and not p.query_selector('[role=dialog]'), f'toucher double sur « Copier » : {noms}')
    # Deux fenêtres : le même nom de programme tapé des deux côtés n'est enregistré qu'une fois.
    p2 = p.context.new_page(); attendre_toucher(p2); p2.goto(p.url); p2.wait_for_selector('#liste-epreuves')
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Jumeau')
    p2.tap('#btn-programme-ajouter'); p2.wait_for_selector('#prog-nom'); p2.fill('#prog-nom', 'Jumeau'); p2.tap('[role=dialog] [data-action="garder"]'); fermee(p2)
    p.tap('[role=dialog] [data-action="garder"]'); p.wait_for_selector('#prog-nom-erreur:not([hidden])')
    verifier('déjà un programme de ce nom' in p.inner_text('#prog-nom-erreur') and [f['nom'] for f in lire_fiches(s, 'minuteur_programmes')].count('Jumeau') == 1, 'deux fenêtres, même nom : un seul programme')
    p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    # Deux fenêtres : le même match repris des deux côtés n'est gardé qu'une fois, les cartouches ne sortent qu'une fois.
    demarrer_epreuve(s, '830'); geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ'); passer_temps(s, 180, 'STOP')
    identite = brouillon_note(s, 0, 'STOP')['id']
    p2.reload(); p2.wait_for_selector('#match-interrompu'); p2.tap('#btn-match-reprendre'); p2.wait_for_selector('#minuteur-cours')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-garder')
    arreter_minuteur(p2); p2.wait_for_selector('#btn-match-garder')
    verifier(p.inner_text('#match-stock') == '5 cartouches sortiront du lot « Lot jumeau » pour 5 coups tirés.' and p2.inner_text('#match-stock') == p.inner_text('#match-stock'), f'les deux fenêtres annoncent la même sortie : « {p.inner_text("#match-stock")} »')
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    p2.tap('#btn-match-garder'); p2.wait_for_selector('#liste-matchs')
    fiches, stock = lire_fiches(s, 'matchs'), lire_fiches(s, 'munitions')[0]['stock']
    verifier(len(fiches) == 1 and fiches[0]['id'] == identite and stock == 95 and 'Ce match était déjà gardé.' in p2.inner_text('#minuteur-annonce') and 'Match gardé' in p.inner_text('#minuteur-annonce'), f'{len(fiches)} match(s), stock {stock} (attendu : 1 match, 100 − 5 = 95) ; seconde fenêtre : « {p2.inner_text("#minuteur-annonce")} »')
    preuve = s.capture('F56_un_seul_match')
    p2.close(); s.sans_erreur(); s.fermer()
    # Navigateur qui ne garde rien : chaque partie de l'appli le dit, dès le premier écran.
    s = Session(nav)
    s.page.add_init_script("Object.defineProperty(window, 'indexedDB', { get: () => undefined });")
    p = s.ouvrir(); p.wait_for_selector('[data-cible]')
    vus = {'premier écran': p.inner_text('#sans-stockage')}
    s.choisir('c50'); aller_materiel(s); vus['Matériel'] = p.inner_text('#sans-stockage')
    aller_minuteur(s); vus['Minuteur'] = p.inner_text('#sans-stockage')
    p.evaluate("location.hash = '#/progression'"); p.wait_for_function("window.tir.etat().route === '#/progression'"); vus['Progression'] = p.inner_text('#sans-stockage')
    verifier(len(vus) == 4 and all('navigation privée' in t for t in vus.values()) and 'armes, munitions et carnet' in vus['Matériel'] and 'programmes, sons importés et matchs' in vus['Minuteur'], f'messages sans stockage : {vus}')
    s.sans_erreur(); s.fermer()
    return '« 1h30 », « 2h », « 1 h 30 », « 1.30 », « 1,30 » refusés avec la consigne, « 1:30 » = 90 s ; « Enregistrer » une arme touché deux fois, cinq fois de suite : 5 armes et non 10 ; toucher double sur « Copier » : 1 copie ; deux fenêtres : 1 seul programme « Jumeau », 1 seul match gardé, stock 100 → 95, la seconde fenêtre dit « Ce match était déjà gardé. » ; sans stockage : premier écran, Matériel, Minuteur et Progression préviennent', preuve


@essai('F57', 'Minuteur : second toucher sur ce qui vient d\'apparaître', 'Un doigt qui rebondit ne passe pas deux attentes, ne coche ni ne décoche un gong, ne change pas une série, ne confirme pas un effacement ; une série corrigée sur le résultat survit à un rechargement ; un match qui attend n\'est pas effacé sans le dire ; le plein écran s\'ouvre en haut')
def f57(nav):
    dossier = Path(tempfile.mkdtemp(prefix='sons-'))
    s = session_horloge(nav, viewport={'width': 320, 'height': 568}); p = s.ouvrir(); aller_minuteur(s)
    coches = lambda: sorted(p.eval_on_selector_all('#gongs .gong[aria-pressed="true"]', 'els => els.map(e => Number(e.dataset.gong))'))
    # Liste défilée, texte grossi à 200 % : le plein écran s'ouvre quand même en haut.
    gros = p.add_style_tag(content='html { font-size: 200% !important; }')
    p.evaluate("document.querySelector('[data-epreuve=\"821\"]').scrollIntoView({ block: 'center' })")
    y0 = p.evaluate('Math.round(window.scrollY)')
    demarrer_epreuve(s, '821')
    haut = p.evaluate("[Math.round(window.scrollY), Math.round(document.getElementById('min-ou').getBoundingClientRect().top), Math.round(document.getElementById('min-temps').getBoundingClientRect().bottom)]")
    verifier(y0 > 100 and haut[0] == 0 and haut[1] >= 0 and haut[2] <= 568, f'liste défilée de {y0} points ; plein écran : défilement {haut[0]}, haut du texte à {haut[1]}, bas du temps à {haut[2]}')
    gros.evaluate('e => e.remove()')
    # « Passer cette attente » touché deux fois pendant la préparation : seule la préparation est passée, pas le chargement.
    ecarts = {}
    for ecart in (0, 150, 300):
        p.wait_for_function(GESTES); p.wait_for_function("!document.querySelector('.sourd')")
        double_toucher(p, '#btn-min-passer', ecart); attendre_mot(s, 'CHARGEZ'); p.wait_for_timeout(700)
        m = minuteur(s); ecarts[ecart] = (m['mot'], m['i'])
        verifier(m['mot'] == 'CHARGEZ' and m['i'] == 1 and m['reste_ms'] > 58000, f'deux touchers à {ecart} ms sur « Passer cette attente » : {m["mot"]}, étape {m["i"]} (attendu : CHARGEZ, étape 1)')
        if ecart != 300:
            arreter_minuteur(p); p.wait_for_selector('#liste-epreuves'); demarrer_epreuve(s, '821')
    # Jusqu'au premier « stop » sur gongs. Un toucher visant « Pause », arrivé juste après la fin du tir, ne coche rien.
    geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION'); passer_temps(s, 7, 'TIREZ'); passer_temps(s, 30, 'STOP'); geste(p, '#btn-min-suite')
    attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION'); passer_temps(s, 7, 'TIREZ')
    ou_pause = p.eval_on_selector('#btn-min-pause', 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
    passer_temps(s, 30, 'STOP'); p.touchscreen.tap(ou_pause[0], ou_pause[1]); p.wait_for_selector('#gongs'); p.wait_for_timeout(500)
    verifier(coches() == [] and minuteur(s)['mot'] == 'STOP', f'toucher visant « Pause » juste après « stop » : gongs cochés {coches()}')
    # « Corriger les gongs » touché deux fois : les trois gongs cochés le restent.
    for ecart in (0, 150):
        if coches() != [0, 1, 2]:
            for g in (0, 1, 2):
                p.tap(f'[data-gong="{g}"]')
        geste(p, '#btn-gongs-valider'); p.wait_for_selector('#gongs-notes'); p.wait_for_function(GESTES); p.wait_for_function("!document.querySelector('.sourd')")
        double_toucher(p, '#btn-gongs-corriger', ecart); p.wait_for_selector('#gongs'); p.wait_for_timeout(700)
        verifier(coches() == [0, 1, 2] and p.inner_text('#btn-gongs-valider') == 'Valider : 3 gongs, 30 points', f'deux touchers à {ecart} ms sur « Corriger les gongs » : cochés {coches()}, « {p.inner_text("#btn-gongs-valider")} »')
    preuve = s.capture('F57_gongs_gardes')
    # Page rechargée sur ce « stop » ; « Reprendre : noter les gongs » touché deux fois : aucun gong coché à l'arrivée.
    brouillon_note(s, 0, 'STOP'); p.reload(); p.wait_for_selector('#match-interrompu'); p.wait_for_function("!document.querySelector('.sourd')")
    double_toucher(p, '#btn-match-reprendre', 0); p.wait_for_selector('#gongs'); p.wait_for_timeout(700)
    verifier(coches() == [] and minuteur(s)['coups'] == 20, f'« Reprendre » touché deux fois : gongs cochés {coches()}, {minuteur(s)["coups"]} coups (10 d\'essai et 10 de la série)')
    # Le match est joué jusqu'au bout : 2, 3, 4 puis 5 gongs.
    for g in (0, 1):
        p.tap(f'[data-gong="{g}"]')
    geste(p, '#btn-gongs-valider'); p.wait_for_selector('#gongs-notes'); geste(p, '#btn-min-suite'); attendre_mot(s, 'CHARGEZ')
    serie_gongs(s, 30, [0, 1, 2]); geste(p, '#btn-min-suite'); attendre_mot(s, 'CHARGEZ')
    serie_gongs(s, 20, [0, 1, 2, 3]); geste(p, '#btn-min-suite'); attendre_mot(s, 'CHARGEZ')
    serie_gongs(s, 20, [0, 1, 2, 3, 4])
    lire_series = lambda: p.eval_on_selector_all('#match-series output', 'els => els.map(e => e.textContent)')
    attendu = ['2 gongs sur 10, 20 points', '3 gongs sur 10, 30 points', '4 gongs sur 10, 40 points', '5 gongs sur 10, 50 points']
    # « Voir le résultat » touché deux fois : le second toucher ne tombe pas sur un « plus » ou un « moins » du résultat.
    p.wait_for_function(GESTES); p.wait_for_function("!document.querySelector('.sourd')")
    double_toucher(p, '#btn-min-suite', 0); p.wait_for_selector('#match-total'); p.wait_for_timeout(700)
    verifier(lire_series() == attendu and p.inner_text('#match-total') == '140 sur 400' and len(p.query_selector_all('#form-match')) == 1, f'« Voir le résultat » touché deux fois : {lire_series()}, « {p.inner_text("#match-total")} »')
    # Même chose depuis la liste, page rechargée sur le résultat.
    p.reload(); p.wait_for_selector('#match-interrompu'); p.wait_for_function("!document.querySelector('.sourd')")
    double_toucher(p, '#btn-match-reprendre', 150); p.wait_for_selector('#match-total'); p.wait_for_timeout(700)
    verifier(lire_series() == attendu and p.inner_text('#match-total') == '140 sur 400', f'résultat rouvert d\'un toucher double : {lire_series()}')
    # Une série corrigée ici est gardée tout de suite : une page rechargée ne la perd pas.
    p.tap('#match-series [data-pas="-1"][data-rang="0"]'); p.tap('#match-series [data-pas="-1"][data-rang="0"]')
    for _ in range(60):
        note = lire_reglage(s, 'match_en_cours')
        if note and sum(note['series'][0]['tombes']) == 0:
            break
        p.wait_for_timeout(50)
    verifier(note and sum(note['series'][0]['tombes']) == 0, f'série corrigée non gardée avec le match en cours : {note and note["series"][0]}')
    p.reload(); p.wait_for_selector('#match-interrompu'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#match-total')
    verifier(lire_series()[0] == '0 gong sur 10, 0 point' and p.inner_text('#match-total') == '120 sur 400', f'correction après rechargement : {lire_series()[0]}, « {p.inner_text("#match-total")} »')
    # « Ne pas garder » touché deux fois : rien n'est jeté, le bouton demande confirmation.
    for ecart in (0, 150):
        p.wait_for_function("!document.querySelector('.sourd')")
        double_toucher(p, '#btn-match-jeter', ecart); p.wait_for_timeout(700)
        vu = (p.query_selector('#btn-match-jeter') is not None, p.inner_text('#btn-match-jeter') if p.query_selector('#btn-match-jeter') else None, lire_reglage(s, 'match_en_cours') is not None)
        verifier(vu[0] and 'Confirmer' in vu[1] and vu[2], f'« Ne pas garder » touché deux fois à {ecart} ms : le match doit rester (bouton présent, texte, match en attente : {vu})')
        p.reload(); p.wait_for_selector('#match-interrompu')
        if ecart == 0:
            p.tap('#btn-match-reprendre'); p.wait_for_selector('#match-total')
    # « Abandonner ce match » touché deux fois : le match attend toujours.
    p.wait_for_function("!document.querySelector('.sourd')")
    double_toucher(p, '#btn-match-abandonner', 0); p.wait_for_timeout(700)
    verifier(lire_reglage(s, 'match_en_cours') is not None and 'Confirmer' in p.inner_text('#btn-match-abandonner'), '« Abandonner ce match » touché deux fois : le match doit rester')
    # Le match est gardé ; dans sa fiche, « Supprimer ce match » touché deux fois ne supprime rien.
    p.reload(); p.wait_for_selector('#match-interrompu'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#btn-match-garder'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    p.tap('[data-match]'); p.wait_for_selector('#fiche-match-total'); p.wait_for_function("!document.querySelector('.sourd')")
    double_toucher(p, '[role=dialog] [data-action="supprimer"]', 0); p.wait_for_timeout(700)
    verifier(len(lire_fiches(s, 'matchs')) == 1 and p.inner_text('[role=dialog] [data-action="supprimer"]') == 'Confirmer la suppression', '« Supprimer ce match » touché deux fois : le match doit rester')
    p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    # Un son importé : « Supprimer » touché deux fois ne le supprime pas.
    p.tap('#btn-sons'); p.wait_for_selector('#son-tirez'); p.set_input_files('#son-fichier', str(fichier_wav(dossier, 'cloche.wav'))); p.wait_for_selector('#liste-sons')
    p.wait_for_function("!document.querySelector('.sourd')")
    double_toucher(p, '#liste-sons [data-action^="oter:"]', 0); p.wait_for_timeout(700)
    verifier(len(lire_reglage(s, 'sons')) == 1 and p.inner_text('#liste-sons [data-action^="oter:"]') == 'Confirmer', '« Supprimer » un son touché deux fois : le son doit rester')
    p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    # Un match attend ; démarrer une autre épreuve le dit, et demande confirmation avant de l'abandonner.
    demarrer_epreuve(s, '830'); geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ'); passer_temps(s, 180, 'STOP')
    brouillon_note(s, 0, 'STOP'); p.go_back(); p.wait_for_selector('#match-interrompu')
    p.tap('[data-epreuve="821"]'); p.wait_for_selector('#epreuve-attente')
    verifier(p.inner_text('#epreuve-attente') == 'Un match 830 n\'est pas fini. Démarrer cette épreuve l\'abandonne.', f'feuille d\'une autre épreuve : « {p.inner_text("#epreuve-attente")} »')
    p.wait_for_function("!document.querySelector('.sourd')")
    double_toucher(p, '[role=dialog] [data-action="demarrer"]', 0); p.wait_for_timeout(700)
    verifier(lire_reglage(s, 'match_en_cours')['epreuve'] == '830' and minuteur(s) is None and 'Confirmer' in p.inner_text('[role=dialog] [data-action="demarrer"]'), 'un toucher double sur « Démarrer l\'épreuve » ne doit pas abandonner le match qui attend')
    p.tap('[role=dialog] [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); attendre_mot(s, 'PRÉPARATION')
    verifier(brouillon_note(s, 0, 'PRÉPARATION')['epreuve'] == '821', 'après confirmation, la nouvelle épreuve remplace le match qui attendait')
    arreter_minuteur(p); p.wait_for_selector('#liste-epreuves')
    # Sans match en attente, la feuille ne dit rien et démarre au premier toucher.
    p.tap('[data-epreuve="830"]'); p.wait_for_selector('#epreuve-deroule')
    verifier(not p.query_selector('#epreuve-attente'), 'sans match en attente, pas d\'avertissement')
    p.tap('[role=dialog] [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); arreter_minuteur(p); p.wait_for_selector('#liste-epreuves')
    # Petit écran : aucun champ caché sous « Enregistrer » au clavier.
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom')
    caches = champs_caches(p, 26)
    verifier(caches == [], f'écran de 320 points, clavier : champs cachés sous « Enregistrer » : {caches}')
    s.sans_erreur(); s.fermer()
    return f'écran de 320 × 568 ; « Passer cette attente » touché deux fois (0, 150, 300 ms) : {ecarts} ; toucher visant « Pause » après « stop », « Corriger les gongs », « Reprendre » et « Voir le résultat » touchés deux fois : aucun gong ni série changé (140 sur 400) ; série corrigée gardée après rechargement (120 sur 400) ; « Ne pas garder », « Abandonner ce match », « Supprimer ce match », « Supprimer » un son touchés deux fois : rien d\'effacé ; autre épreuve démarrée pendant qu\'un match attend : dit, et confirmé en deux touchers ; plein écran ouvert en haut depuis une liste défilée de {y0} points à 200 % ; clavier : aucun champ caché', preuve


@essai('F58', 'Second toucher ailleurs dans l\'appli, touche maintenue, programme rapide', '« Annuler » touché deux fois ne retire qu\'un impact ; un écran ou une cible qui vient d\'apparaître n\'obéit pas au rebond ; sur une photo, un second toucher au même endroit n\'ajoute rien ; Entrée maintenue ne passe pas deux étapes ; dans un programme aux étapes d\'une seconde, « Pause » et « Arrêter » répondent du premier coup')
def f58(nav):
    ph = photos()
    # Premier écran : une cible touchée deux fois est choisie, rien d'autre ne s'ouvre.
    s = session_horloge(nav); p = s.ouvrir(); p.wait_for_selector('[data-cible="c50"]')
    double_toucher(p, '[data-cible="c50"]', 150); p.wait_for_selector('#btn-changer-cible'); p.wait_for_timeout(700)
    e0 = s.etat()
    verifier(e0['route'] == '#/tir' and e0['cible'] == 'c50' and not e0.get('tir') and p.query_selector('#btn-changer-cible') is not None and not p.query_selector('[role=dialog]'), f'cible touchée deux fois au premier écran : route {e0["route"]}, cible {e0["cible"]}')
    # « Changer de cible » touché deux fois : la liste s'ouvre, la cible ne change pas.
    for ecart in (0, 150):
        double_toucher(p, '#btn-changer-cible', ecart); p.wait_for_selector('[data-cible]'); p.wait_for_timeout(700)
        verifier(s.etat()['route'] == '#/cible' and s.etat()['cible'] == 'c50', f'« Changer de cible » touché deux fois à {ecart} ms : route {s.etat()["route"]}, cible {s.etat()["cible"]}')
        p.tap('#btn-retour'); p.wait_for_selector('#btn-changer-cible')
    # Le toucher absorbé par le voile d'un nouvel écran ne fait rien du tout : il ne retire pas le clavier au titre de l'écran.
    # (Trouvé à la 1.0 bêta 8 : un toucher fait pendant l'analyse d'une photo arrivait sur l'écran suivant et le titre perdait le clavier.)
    absorbes = 0
    for essai_voile in range(5):
        p.wait_for_timeout(500)
        p.evaluate("location.hash = '#/materiel'"); p.wait_for_function("window.tir.etat().route === '#/materiel' && document.activeElement && document.activeElement.tagName === 'H1'")
        la = p.evaluate("!!document.querySelector('.sourd')"); p.touchscreen.tap(200, 420)
        actif, encore = p.evaluate("[document.activeElement.tagName, !!document.querySelector('.sourd')]")
        if la and encore:   # le voile était là avant et après le toucher : c'est bien lui qui l'a reçu
            absorbes += 1
            verifier(actif == 'H1' and s.etat()['route'] == '#/materiel' and not p.query_selector('[role=dialog]'), f'toucher absorbé par un nouvel écran : le clavier est sur « {actif} » (attendu : le titre)')
        p.keyboard.press('Escape'); p.wait_for_timeout(400)
        p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#btn-changer-cible')
        if absorbes >= 2:
            break
    verifier(absorbes >= 2, f'le toucher n\'est arrivé que {absorbes} fois pendant que le voile était là : essai à refaire')
    p.wait_for_timeout(500)
    # Tir : « Annuler » touché deux fois ne retire qu'un impact.
    s.essai_pret(); s.tirer(4)
    nombre = lambda: len(s.etat()['tir']['impacts'])
    restes = []
    # L'écart réel entre les deux touchers est relevé dans la page. Si l'ordinateur d'essai a traîné et que le second toucher est
    # arrivé plus de 340 ms après le premier, ce n'était plus un rebond : l'appli a eu raison d'obéir deux fois, et l'essai
    # recommence au lieu d'accuser l'appli (arrivé le 1er janvier 2027, une fois, sur le cas à 300 ms).
    p.evaluate("window.__clics = []; document.addEventListener('click', () => window.__clics.push(performance.now()), true)")
    for ecart in (0, 150, 300):
        for tentative in range(4):
            if nombre() < 2:
                s.tirer(2 - nombre())
            avant = nombre(); double_toucher(p, '#btn-defaire', ecart); p.wait_for_timeout(700)
            clics = p.evaluate("window.__clics.slice(-2)")
            reel = clics[1] - clics[0] if len(clics) == 2 else 0
            if reel < 340:
                break
        else:
            raise NonLance(f'« Annuler » touché deux fois à {ecart} ms : quatre fois de suite, l\'ordinateur d\'essai a espacé les deux touchers de plus de 340 ms ({reel:.0f} ms la dernière fois) ; le rebond n\'a pas pu être imité')
        restes.append(nombre())
        verifier(nombre() == avant - 1, f'« Annuler » touché deux fois à {ecart} ms (écart réel {reel:.0f} ms) : {avant} impacts, puis {nombre()} (attendu {avant - 1})')
    while nombre() > 0:
        reste = nombre(); p.tap('#btn-defaire'); p.wait_for_timeout(500)
        verifier(nombre() == reste - 1, f'un toucher posé ensuite doit retirer un impact : {reste}, puis {nombre()}')
    preuve = s.capture('F58_annuler')
    # Photo : deux touchers au même endroit de l'écran n'ajoutent qu'un impact ; un toucher posé ensuite le retire.
    donner_photo(s, ph['dossier'] / 'voisin.png'); p.select_option('#photo-calibre', '0')
    n0 = len(etat_photo(s)['impacts'])
    coin = p.eval_on_selector('#photo-vue', 'e => { e.scrollIntoView({ block: "center" }); const r = e.getBoundingClientRect(); return [r.left + 0.08 * r.width, r.top + 0.08 * r.height]; }')
    p.wait_for_function("!document.querySelector('.sourd')")
    p.touchscreen.tap(coin[0], coin[1]); p.touchscreen.tap(coin[0], coin[1]); p.wait_for_timeout(600)
    n1 = len(etat_photo(s)['impacts'])
    verifier(n1 == n0 + 1, f'photo, deux touchers au même endroit : {n0} impacts, puis {n1} (attendu {n0 + 1})')
    # Trois touchers au même endroit, toutes les 300 ms : le premier retire l'impact, le deuxième est pris pour un rebond,
    # le troisième, 600 ms après le premier, est pris. Un toucher ignoré ne relance donc pas le délai.
    p.wait_for_timeout(300)
    coin = p.eval_on_selector('#photo-vue', 'e => { e.scrollIntoView({ block: "center" }); const r = e.getBoundingClientRect(); return [r.left + 0.08 * r.width, r.top + 0.08 * r.height]; }')
    suite = []
    for _ in range(3):
        t0 = time.time(); p.touchscreen.tap(coin[0], coin[1]); p.wait_for_timeout(60); suite.append(len(etat_photo(s)['impacts']))
        p.wait_for_timeout(max(0, int(300 - 1000 * (time.time() - t0))))
    verifier(suite == [n0, n0, n0 + 1], f'trois touchers au même endroit toutes les 300 ms : {suite} impacts (attendu {[n0, n0, n0 + 1]})')
    autre = p.eval_on_selector('#photo-vue', 'e => { const r = e.getBoundingClientRect(); return [r.left + 0.92 * r.width, r.top + 0.08 * r.height]; }')
    p.touchscreen.tap(autre[0], autre[1]); p.wait_for_timeout(100); n2 = len(etat_photo(s)['impacts'])
    verifier(n2 == n0 + 2, f'un toucher ailleurs, tout de suite, est bien pris : {n2} impacts')
    # Clavier : Entrée maintenue sur « Ajouter une séance » ouvre la feuille, sans l'enregistrer ni afficher d'erreur.
    aller_materiel(s); p.focus('#btn-seance-ajouter'); p.keyboard.down('Enter')
    for _ in range(14):
        p.wait_for_timeout(40); p.keyboard.down('Enter')
    p.keyboard.up('Enter'); p.wait_for_timeout(300)
    verifier(lire_fiches(s, 'carnet_tirs') == [] and p.query_selector('#seance-date') is not None and not p.query_selector('[role=dialog] .erreur:not([hidden])'), f'Entrée maintenue sur « Ajouter une séance » : {len(lire_fiches(s, "carnet_tirs"))} séance enregistrée, feuille ouverte : {p.query_selector("#seance-date") is not None}')
    p.keyboard.press('Escape'); fermee(p)
    s.sans_erreur(); s.fermer()
    # Minuteur. Entrée maintenue sur « Passer cette attente » : la préparation seule est passée ; sur « Arrêter » : armé, pas arrêté.
    s = session_horloge(nav); p = s.ouvrir(); aller_minuteur(s); demarrer_epreuve(s, '830')
    p.keyboard.press('Tab'); p.keyboard.press('Tab')
    verifier(p.evaluate('document.activeElement.id') == 'btn-min-passer', f'curseur sur « {p.evaluate("document.activeElement.id")} »')
    p.wait_for_function(GESTES); p.keyboard.down('Enter')
    for _ in range(25):
        p.wait_for_timeout(40); p.keyboard.down('Enter')
    p.keyboard.up('Enter'); p.wait_for_timeout(200)
    m = minuteur(s)
    verifier(m['mot'] == 'CHARGEZ' and m['i'] == 1, f'Entrée maintenue une seconde sur « Passer cette attente » : {m["mot"]}, étape {m["i"]} (attendu : CHARGEZ, étape 1)')
    p.keyboard.press('Tab'); verifier(p.evaluate('document.activeElement.id') == 'btn-min-arreter', 'curseur sur « Arrêter »')
    p.wait_for_function(GESTES); p.keyboard.down('Enter')
    for _ in range(25):
        p.wait_for_timeout(40); p.keyboard.down('Enter')
    p.keyboard.up('Enter'); p.wait_for_timeout(200)
    verifier(p.query_selector('#minuteur-cours') is not None and minuteur(s)['arret'] is True, 'Entrée maintenue sur « Arrêter » : armé, pas arrêté')
    p.wait_for_function(GESTES); p.keyboard.press('Enter'); p.wait_for_selector('#liste-epreuves')   # une seconde frappe, posée, confirme
    # La préparation va à son terme ; un toucher qui visait encore son « Passer cette attente » arrive juste après : le chargement reste.
    demarrer_epreuve(s, '830'); ou = p.eval_on_selector('#btn-min-passer', 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
    passer_temps(s, 300, 'CHARGEZ'); p.touchscreen.tap(ou[0], ou[1]); p.wait_for_timeout(250); p.touchscreen.tap(ou[0], ou[1]); p.wait_for_timeout(500)
    m = minuteur(s)
    verifier(m['mot'] == 'CHARGEZ' and m['i'] == 1 and m['reste_ms'] > 58000, f'toucher arrivé juste après la fin de la préparation : {m["mot"]}, étape {m["i"]} (attendu : CHARGEZ, la minute entière)')
    geste(p, '#btn-min-passer'); attendre_mot(s, 'TIREZ')   # posé, le même toucher passe bien le chargement
    arreter_minuteur(p); p.wait_for_selector('#liste-epreuves')
    # Programme aux étapes d'une seconde : « Pause » touché juste après un changement d'étape est pris, cinq fois sur cinq.
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Seconde'); p.fill('#ph-duree-0', '1'); p.fill('#ph-duree-1', '1'); p.fill('#prog-tours', '50')
    p.select_option('#prog-depart', 'aucun'); p.wait_for_function("!document.getElementById('prog-depart-s')")
    p.tap('[role=dialog] [data-action="garder"]'); fermee(p)
    p.tap('[data-programme]'); p.wait_for_selector('#programme-deroule'); p.tap('[role=dialog] [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours')
    centre = lambda sel: p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
    debut_etape = "(() => { const m = window.tir.etat().minuteur; return !!m && !m.pause && m.reste_ms > 860 && m.reste_ms <= 1000; })()"
    p.wait_for_timeout(1200)
    pris = 0
    for _ in range(5):
        ou = centre('#btn-min-pause'); p.wait_for_function(debut_etape); p.touchscreen.tap(ou[0], ou[1]); p.wait_for_timeout(150)
        if minuteur(s)['pause']:
            pris += 1; geste(p, '#btn-min-reprendre'); p.wait_for_function("!window.tir.etat().minuteur.pause"); p.wait_for_timeout(1300)
    verifier(pris == 5, f'« Pause » touché au début d\'une étape d\'une seconde : pris {pris} fois sur 5')
    # « Arrêter » puis « Confirmer l'arrêt », d'un trait, alors que les étapes défilent : arrêté du premier coup.
    ou = centre('#btn-min-arreter'); p.wait_for_function(debut_etape); p.touchscreen.tap(ou[0], ou[1]); p.wait_for_timeout(150)
    verifier(minuteur(s)['arret'] is True, '« Arrêter » touché au début d\'une étape : armé')
    p.wait_for_timeout(1250)   # une étape passe : l'arrêt reste armé
    verifier(minuteur(s)['arret'] is True, 'l\'arrêt armé tient quand l\'étape change toute seule')
    ou = centre('#btn-min-arreter'); p.touchscreen.tap(ou[0], ou[1]); p.wait_for_selector('#liste-programmes')
    verifier('Minuteur arrêté.' in p.inner_text('#minuteur-annonce'), 'programme rapide arrêté en deux touchers, du premier coup')
    s.sans_erreur(); s.fermer()
    return f'cible touchée deux fois au premier écran : choisie, rien d\'autre ouvert ; « Changer de cible » touché deux fois : cible gardée ; « Annuler » touché deux fois à 0, 150 et 300 ms : impacts restants {restes} (un de moins à chaque fois) ; photo : {n0} impacts, {n1} après deux touchers au même endroit ; Entrée maintenue une seconde : une seule étape passée, arrêt armé mais pas fait ; étapes d\'une seconde : « Pause » pris 5 fois sur 5 au début d\'une étape, arrêt en deux touchers du premier coup', preuve


# Ralentit, dans la page, ce qu'un écran attend avant de se dessiner : le règlement du TAR, une lecture du stockage,
# la lecture d'une photo, l'ouverture de la caméra. Rien n'est ralenti tant que window.__lent est vide.
RETARDS = """
(() => {
  window.__lent = {}; window.__lent_n = 0; window.__lent_t = 0;
  const plus = () => { window.__lent_n++; window.__lent_t = performance.now(); };
  const moins = () => { window.__lent_n--; window.__lent_t = performance.now(); };
  const plusTard = (d, f) => { plus(); setTimeout(() => { moins(); f(); }, d); };
  const attendre = (ms) => new Promise((ok) => plusTard(ms, ok));
  const f = window.fetch.bind(window);
  window.fetch = (u, ...r) => { const d = String(u).includes('epreuves-tar') ? window.__lent.reglement : 0; return d ? attendre(d).then(() => f(u, ...r)) : f(u, ...r); };
  // Stockage : « magasin » et « duree » retardent les réponses d'un magasin ; « tout » retarde chaque réponse et chaque fin d'écriture.
  // Pendant le retard, la transaction est tenue ouverte par des demandes « count » : une lecture en plusieurs temps, ou une
  // écriture qui lit d'abord, continue de marcher, comme sur un téléphone dont le stockage est lent. (Procédé repris du
  // contre-essai indépendant de la 1.0 bêta 6.)
  const prop = Object.getOwnPropertyDescriptor(IDBRequest.prototype, 'onsuccess');
  Object.defineProperty(IDBRequest.prototype, 'onsuccess', { configurable: true, get() { return prop.get.call(this); },
    set(g) {
      if (typeof g !== 'function' || this instanceof IDBOpenDBRequest) { prop.set.call(this, g); return; }
      const moi = this;
      prop.set.call(this, function (ev) {
        const src = moi.source, magasin = src && (src.objectStore || src), nom = magasin && magasin.name;
        const curseur = moi.result && typeof moi.result === 'object' && 'primaryKey' in moi.result && typeof moi.result.continue === 'function';
        const d = !nom || curseur ? 0 : (window.__lent.tout || (window.__lent.magasin === nom ? window.__lent.duree : 0));
        if (!d) return g.call(moi, ev);
        const fin = performance.now() + d;
        plus();
        const tourner = () => {
          if (performance.now() >= fin) { moins(); g.call(moi, ev); return; }
          let r; try { r = magasin.count(); } catch (e) { moins(); g.call(moi, ev); return; }
          prop.set.call(r, tourner);
        };
        tourner();
      });
    } });
  const fin = Object.getOwnPropertyDescriptor(IDBTransaction.prototype, 'oncomplete');
  Object.defineProperty(IDBTransaction.prototype, 'oncomplete', { configurable: true, get() { return fin.get.call(this); },
    set(g) {
      const moi = this;
      fin.set.call(this, typeof g !== 'function' ? g : function (ev) {
        const d = moi.mode === 'readwrite' ? (window.__lent.fin || window.__lent.tout) : 0;   // « fin » : seule la fin d'une écriture attend
        if (d) plusTard(d, () => g.call(moi, ev)); else g.call(moi, ev);
      });
    } });
  if (window.createImageBitmap) { const c = window.createImageBitmap.bind(window); window.createImageBitmap = (...a) => (window.__lent.photo ? attendre(window.__lent.photo).then(() => c(...a)) : c(...a)); }
  if (navigator.mediaDevices) navigator.mediaDevices.getUserMedia = () => attendre(window.__lent.camera || 0).then(() => { throw new DOMException('refus', 'NotAllowedError'); });
  // Écran gardé allumé : le navigateur d'essai refuse ce verrou. Une doublure le donne après « verrou » ms, et compte les verrous pris et rendus.
  window.__verrous = { pris: 0, rendus: 0 };
  try {
    Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: { request: () => attendre(window.__lent.verrou || 0).then(() => {
      window.__verrous.pris++; let rendu = false;
      return { release: async () => { if (!rendu) { rendu = true; window.__verrous.rendus++; } }, addEventListener() {}, removeEventListener() {} };
    }) } });
  } catch (e) { window.__verrous = null; }
})();
"""


def calme(p, repos=500, delai=30000):
    """Attend que plus rien de ce qui a été ralenti ne soit en route, depuis un demi-temps : les suites d'une action lente sont alors toutes arrivées."""
    p.evaluate("window.__lent_t = performance.now()")
    p.wait_for_function("(repos) => window.__lent_n === 0 && performance.now() - window.__lent_t >= repos", arg=repos, timeout=delai)


def toucher_brut(p, selecteur):
    """Pose le doigt à l'endroit de l'élément, sans attendre que l'appli soit prête à l'écouter : c'est ce que fait un doigt."""
    b = p.eval_on_selector(selecteur, 'e => { e.scrollIntoView({ block: "center" }); const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
    p.touchscreen.tap(b[0], b[1])



@essai('F59', 'Écran en retard', 'Un écran dont les données arrivent après qu\'un autre a été ouvert ne se dessine pas par-dessus lui : règlement du TAR lent, lecture du stockage lente, photo lente à lire, caméra lente à répondre')
def f59(nav):
    s = Session(nav); s.ctx.add_init_script(RETARDS); p = s.ouvrir(); s.choisir('c50')

    def reste(titre, absent, quoi):
        """L'écran ouvert en dernier est là, et il y est encore une fois le retard passé."""
        p.wait_for_function(f"(document.querySelector('main h1') || {{}}).textContent === {json.dumps(titre)}")
        p.wait_for_timeout(1500)
        verifier(titre_ecran(p) == titre and not p.query_selector(absent), f'{quoi} : l\'écran affiché est « {titre_ecran(p)} » au lieu de « {titre} »')
        courant = p.get_attribute('nav.onglets a[aria-current="page"]', 'href') if p.query_selector('nav.onglets') else None
        verifier(courant is None or TITRES[courant[2:]] == titre or titre in ('Photo',), f'{quoi} : onglet signalé {courant} sous l\'écran « {titre} »')

    # 1. Le règlement du TAR met 0,9 s à arriver : Minuteur touché, puis Matériel aussitôt.
    p.evaluate("window.__lent = { reglement: 900 }")
    p.tap('nav a[href="#/minuteur"]'); p.tap('nav a[href="#/materiel"]')
    reste('Matériel', '#liste-epreuves', 'règlement lent')
    verifier(p.evaluate('location.hash') == '#/materiel' and p.query_selector('#btn-arme-ajouter') is not None, 'règlement lent : l\'écran Matériel n\'est pas complet')
    p.evaluate("window.__lent = {}")
    toucher_onglet(p, 'minuteur'); p.wait_for_selector('#liste-epreuves')

    # 2. La lecture des armes met 0,8 s : Matériel touché, puis Progression aussitôt.
    p.evaluate("window.__lent = { magasin: 'armes', duree: 800 }")
    p.tap('nav a[href="#/materiel"]'); p.tap('nav a[href="#/progression"]')
    reste('Progression', '#btn-arme-ajouter', 'stockage lent')
    lent = p.evaluate("(async () => { const t = performance.now(); location.hash = '#/materiel'; while (!document.querySelector('#btn-arme-ajouter')) await new Promise(r => setTimeout(r, 30)); return performance.now() - t; })()")
    verifier(lent >= 700, f'stockage lent : le retard voulu n\'a pas eu lieu ({lent:.0f} ms), l\'essai ne prouverait rien')
    p.evaluate("window.__lent = {}")

    # 3. La photo met 1 s à se lire : photo choisie, puis « Retour » aussitôt.
    toucher_onglet(p, 'tir'); p.tap('#btn-photo'); p.wait_for_selector('#btn-photo-choisir')
    p.evaluate("window.__lent = { photo: 1000 }")
    p.set_input_files('#photo-fichier', str(photos()['dossier'] / 'biais.png')); p.tap('#btn-photo-retour')
    reste('Tir', '#photo-toile', 'photo lente')
    p.evaluate("window.__lent = {}")
    p.tap('#btn-photo'); p.wait_for_selector('#btn-photo-choisir')
    verifier(not p.query_selector('#photo-toile'), 'photo lente : la photo abandonnée est revenue à l\'ouverture suivante')
    p.tap('#btn-photo-retour'); p.wait_for_selector('#btn-direct')

    # 4. La caméra met 1 s à répondre, par un refus : « Tirer en direct », puis retour aussitôt.
    p.evaluate("window.__lent = { camera: 1000 }")
    p.tap('#btn-direct'); p.wait_for_selector('#consigne'); p.go_back()
    reste('Tir', '#btn-reessayer', 'caméra lente')
    verifier(p.evaluate('window.tir.etat().tir') is None, 'caméra lente : une série est restée ouverte derrière l\'écran')

    # 5. L'écran gardé allumé : le téléphone met 0,9 s à l'accorder, et l'écran est quitté pendant la demande. Le verrou doit être rendu.
    verifier(p.evaluate('window.__verrous') is not None, 'la doublure du verrou d\'écran n\'a pas pu être posée : cet essai ne prouverait rien')
    p.evaluate("window.__lent = { verrou: 900 }; window.__verrous = { pris: 0, rendus: 0 }; window.__lent_n = 0")
    p.tap('#btn-essai'); p.wait_for_function("window.__lent_n > 0"); p.go_back()
    reste('Tir', '#consigne', 'écran gardé allumé, tir en direct')
    calme(p)
    v = p.evaluate('window.__verrous')
    verifier(v['pris'] == 1 and v['rendus'] == 1, f'tir quitté pendant la demande du verrou d\'écran : {v["pris"]} pris, {v["rendus"]} rendu')
    toucher_onglet(p, 'minuteur'); p.wait_for_selector('#liste-epreuves'); p.tap('[data-epreuve="821"]'); p.wait_for_selector('#epreuve-deroule')
    p.evaluate("window.__verrous = { pris: 0, rendus: 0 }; window.__lent_n = 0")
    p.tap('[role=dialog] [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.__lent_n > 0"); p.go_back()
    reste('Minuteur', '#minuteur-cours', 'écran gardé allumé, minuteur')
    calme(p)
    v = p.evaluate('window.__verrous')
    verifier(v['pris'] == 1 and v['rendus'] == 1 and s.etat()['minuteur'] is None, f'minuteur quitté pendant la demande du verrou d\'écran : {v["pris"]} pris, {v["rendus"]} rendu')
    p.evaluate("window.__lent = {}")
    s.sans_erreur(); s.fermer()
    return ('règlement du TAR lent, lecture du stockage lente, photo lente à lire, caméra lente à répondre : chaque fois, l\'écran ouvert en dernier reste seul à l\'écran ; '
            'tir en direct et minuteur quittés pendant la demande du verrou d\'écran : verrou pris puis rendu (doublure du verrou, le navigateur d\'essai le refuse)'), None


@essai('F60', 'Action en retard', 'Une action dont l\'enregistrement ou la lecture finit après qu\'un autre écran a été demandé n\'y ramène pas, n\'y ouvre pas de feuille et n\'y lance rien ; ce qui devait être gardé l\'est')
def f60(nav):
    s = Session(nav); s.ctx.add_init_script(RETARDS); p = s.ouvrir(); p.wait_for_selector('[data-cible]')
    lent = lambda ms=700: p.evaluate(f"window.__lent = {{ tout: {ms} }}")
    vite = lambda: p.evaluate("window.__lent = {}")

    def reste(titre, adresse, quoi):
        calme(p)
        verifier(titre_ecran(p) == titre and p.evaluate('location.hash') == adresse, f'{quoi} : écran « {titre_ecran(p)} » à l\'adresse {p.evaluate("location.hash")}, au lieu de « {titre} » à {adresse}')
        verifier(not p.query_selector('[role=dialog]') and not p.query_selector('#minuteur-cours'), f'{quoi} : une feuille ou un minuteur est resté par-dessus « {titre} »')

    # 1. Cible touchée, enregistrement lent, puis onglet Minuteur : le minuteur reste, la cible est bien choisie.
    lent(); p.tap('[data-cible="c50"]'); p.tap('nav a[href="#/minuteur"]')
    reste('Minuteur', '#/minuteur', 'cible choisie puis onglet')
    verifier(s.etat()['cible'] == 'c50', f'cible choisie : {s.etat()["cible"]}')
    # 2. Tir simulé, « Terminer », enregistrement lent, puis retour : l'écran d'avant reste, la série est gardée une fois.
    vite(); toucher_onglet(p, 'tir'); s.essai_pret(); s.tirer(2)
    lent(); p.tap('#btn-terminer'); p.wait_for_timeout(200); p.go_back()
    p.wait_for_function("(document.querySelector('main h1') || {}).textContent === 'Tir'")
    verifier(not p.query_selector('#brouillon') and p.query_selector('#btn-essai') is not None, 'accueil dessiné après « Terminer » puis retour : la série qu\'on garde y est présentée comme « interrompue »')
    # « Essayer sans caméra » touché aussitôt : un tir simulé démarre ; l'appli ne revient pas sur l'accueil sans rien dire.
    p.tap('#btn-essai'); p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000)
    vite(); p.go_back()
    reste('Tir', '#/tir', '« Terminer » puis retour, puis un nouvel essai quitté')
    verifier(not p.query_selector('#brouillon'), 'enregistrement fini : l\'accueil présente encore la série comme « interrompue »')
    # 2 bis. Un coup part, « Terminer » est touché 0,15 s après, et la suite de l'enregistrement arrive en retard : le coup, compté
    #        pendant l'enregistrement, ne doit pas faire revenir une « série interrompue » pour la série qu'on vient de garder.
    vite(); s.essai_pret(); s.tirer(2)
    p.evaluate("window.__lent = { fin: 900 }")
    p.tap('#btn-coup'); p.wait_for_timeout(150); p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); calme(p); p.wait_for_timeout(600)
    verifier(lire_reglage(s, 'brouillon') is None, f'un coup compté pendant l\'enregistrement a récrit la série interrompue : {lire_reglage(s, "brouillon") and len(lire_reglage(s, "brouillon")["impacts"])} impacts')
    # 2 ter. « Annuler » touché pendant l'enregistrement : l'écran de tir n'obéit plus, la série gardée est celle qu'on voyait.
    vite(); toucher_onglet(p, 'tir'); verifier(not p.query_selector('#brouillon'), 'accueil : « série interrompue » pour une série déjà gardée')
    s.essai_pret(); s.tirer(2)
    p.evaluate("window.__lent = { fin: 900 }")
    p.tap('#btn-terminer'); p.wait_for_timeout(120); toucher_brut(p, '#btn-defaire'); p.wait_for_selector('#val-impacts'); calme(p)
    verifier(lire_reglage(s, 'brouillon') is None and p.inner_text('#val-impacts').strip().startswith('2'), f'« Annuler » pendant l\'enregistrement : série interrompue {lire_reglage(s, "brouillon") is not None}, résultat « {p.inner_text("#val-impacts")} »')
    vite(); toucher_onglet(p, 'tir'); verifier(not p.query_selector('#brouillon'), 'accueil : « série interrompue » après un « Annuler » touché pendant l\'enregistrement')
    # 3. Photo validée, enregistrement lent, puis onglet Matériel : Matériel reste, la série d'après photo est gardée une fois.
    vite(); p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir'); donner_photo(s, photos()['dossier'] / 'biais.png')
    lent(); p.tap('#btn-photo-valider'); p.wait_for_timeout(250); p.tap('nav a[href="#/materiel"]')
    reste('Matériel', '#/materiel', 'photo validée puis onglet')
    vite(); toucher_onglet(p, 'progression'); p.wait_for_selector('#liste-series [data-serie]')
    lignes = p.eval_on_selector_all('#liste-series [data-serie]', 'els => els.map(e => e.innerText.split("\\n")[0])')
    verifier(len(lignes) == 4, f'quatre séries attendues (trois tirs simulés, une photo), gardées une fois chacune : {lignes}')
    # 4. « Démarrer l'épreuve », lecture lente, puis onglet Tir : aucun minuteur ne démarre derrière l'accueil, aucun match n'est noté.
    toucher_onglet(p, 'minuteur'); p.wait_for_selector('#liste-epreuves'); p.tap('[data-epreuve="830"]'); p.wait_for_selector('#epreuve-deroule')
    lent(900); p.tap('[role=dialog] [data-action="demarrer"]'); p.tap('nav a[href="#/tir"]')
    reste('Tir', '#/tir', 'épreuve démarrée puis onglet')
    verifier(s.etat()['minuteur'] is None and lire_reglage(s, 'match_en_cours') is None, f'un minuteur tourne derrière l\'accueil, ou un match a été noté : {s.etat()["minuteur"]}, {lire_reglage(s, "match_en_cours")}')
    # 5. « Régler les sons », lecture lente, puis onglet Tir : la feuille ne s'ouvre pas sur l'accueil.
    vite(); toucher_onglet(p, 'minuteur'); p.wait_for_selector('#btn-sons')
    lent(); p.tap('#btn-sons'); p.tap('nav a[href="#/tir"]')
    reste('Tir', '#/tir', 'feuille des sons puis onglet')
    vite(); toucher_onglet(p, 'minuteur'); p.wait_for_selector('#btn-programme-ajouter')
    lent(); p.tap('#btn-programme-ajouter'); p.tap('nav a[href="#/materiel"]')
    reste('Matériel', '#/materiel', 'feuille d\'un nouveau programme puis onglet')
    # 5 bis. « Copier en programme libre », enregistrement lent, puis retour et onglet Progression : la phrase « Programme … créé »
    #        ne s'affiche pas sur Progression ; elle attend l'écran du minuteur.
    vite(); toucher_onglet(p, 'minuteur'); p.wait_for_selector('#liste-epreuves'); p.tap('[data-epreuve="830"]'); p.wait_for_selector('#epreuve-deroule')
    lent(900); p.tap('[role=dialog] [data-action="copier"]'); p.wait_for_timeout(200); p.tap('nav a[href="#/progression"]')
    reste('Progression', '#/progression', 'programme copié puis onglet')
    verifier('Programme' not in p.inner_text('main'), f'annonce d\'une action finie en retard, affichée sur un autre écran : « {p.inner_text("main")[:120]} »')
    vite(); toucher_onglet(p, 'tir'); verifier('Programme' not in p.inner_text('main'), 'annonce du minuteur affichée sur l\'accueil')
    toucher_onglet(p, 'minuteur'); p.wait_for_selector('#liste-epreuves')
    verifier('créé' in p.inner_text('#minuteur-annonce') and len(lire_fiches(s, 'minuteur_programmes')) == 1, 'de retour sur le minuteur : le programme copié est là, et c\'est ici que l\'appli le dit')
    # 6. Onglet Matériel touché, lectures lentes ; la liste du minuteur est encore affichée : y toucher « 830 » n'ouvre rien.
    vite(); toucher_onglet(p, 'minuteur'); p.wait_for_selector('#liste-epreuves')
    lent(900); p.tap('nav a[href="#/materiel"]'); p.wait_for_timeout(150); toucher_brut(p, '[data-epreuve="830"]')
    reste('Matériel', '#/materiel', 'liste d\'un écran déjà quitté')
    # Et l'écran quitté n'est pas resté sourd pour de bon : le suivant obéit.
    vite(); p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    s.sans_erreur(); s.fermer()
    return 'cible choisie, série terminée, photo validée, épreuve démarrée, feuille des sons, liste d\'un écran quitté : avec un stockage lent, l\'écran demandé en dernier reste seul ; un coup compté ou annulé pendant l\'enregistrement ne fait pas revenir de série interrompue ; quatre séries gardées une fois chacune, aucun minuteur lancé derrière un écran', None


@essai('F61', 'Résultat en retard', 'Le résultat d\'une série avec munitions, et le résultat d\'un match arrêté, ne se dessinent pas par-dessus l\'écran demandé entre-temps ; aucune erreur')
def f61(nav):
    s = session_horloge(nav); s.ctx.add_init_script(RETARDS); p = s.ouvrir(); s.choisir('c50'); aller_materiel(s)
    creer_lot(s, 'Lot du jour', 60, 10)
    creer_arme(s, 'Carabine A', distance='50', calibre='5.6', lot=lire_fiches(s, 'munitions')[0]['id'])
    serie_photo(s, photos()['dossier'] / 'biais.png')
    verifier(p.query_selector('#stock-serie') is not None, 'la série de départ doit porter des munitions, sinon cet essai ne prouve rien')

    def reste(titre, adresse, quoi):
        calme(p)
        verifier(titre_ecran(p) == titre and p.evaluate('location.hash') == adresse, f'{quoi} : écran « {titre_ecran(p)} » à l\'adresse {p.evaluate("location.hash")}, au lieu de « {titre} » à {adresse}')

    # 1. Série avec munitions ouverte depuis Progression, lecture du lot lente, puis onglet Tir.
    toucher_onglet(p, 'progression'); p.wait_for_selector('#liste-series [data-serie]')
    p.evaluate("window.__lent = { magasin: 'munitions', duree: 900 }")
    p.tap('#liste-series [data-serie]'); p.wait_for_timeout(250); p.tap('nav a[href="#/tir"]')
    reste('Tir', '#/tir', 'résultat d\'une série avec munitions')
    verifier(p.get_attribute('nav.onglets a[aria-current="page"]', 'href') == '#/tir', 'onglet signalé sous l\'accueil')
    # 1 bis. Sur le résultat, « changer l'arme » avec des lectures lentes, puis onglet Tir : pas de feuille sur l'accueil.
    p.evaluate("window.__lent = {}"); toucher_onglet(p, 'progression'); p.tap('#liste-series [data-serie]'); p.wait_for_selector('#btn-arme')
    p.evaluate("window.__lent = { tout: 700 }"); p.tap('#btn-arme'); p.tap('nav a[href="#/tir"]')
    reste('Tir', '#/tir', 'feuille de l\'arme d\'une série puis onglet')
    verifier(not p.query_selector('[role=dialog]'), 'une feuille s\'est ouverte sur l\'accueil')
    # 2. Match arrêté après une série tirée : lecture du lot lente, puis retour pendant qu'elle dure.
    p.evaluate("window.__lent = {}"); toucher_onglet(p, 'minuteur'); p.wait_for_selector('#liste-epreuves'); demarrer_epreuve(s, '821')
    geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION')
    passer_temps(s, 7, 'TIREZ'); passer_temps(s, 30, 'STOP')
    geste(p, '#btn-min-arreter'); p.wait_for_function("document.getElementById('btn-min-arreter').textContent.includes('Confirmer')")
    p.evaluate("window.__lent = { magasin: 'munitions', duree: 900 }")
    geste(p, '#btn-min-arreter'); p.wait_for_timeout(250); p.go_back()
    reste('Minuteur', '#/minuteur', 'résultat d\'un match arrêté, lecture du lot lente')
    verifier(p.query_selector('#match-interrompu') is not None, 'le match arrêté doit rester proposé à la reprise')
    # 3. Même arrêt, cette fois l'enregistrement du match en cours est lent, et le retour arrive pendant qu'il dure.
    p.evaluate("window.__lent = {}"); p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours')
    geste(p, '#btn-min-arreter'); p.wait_for_function("document.getElementById('btn-min-arreter').textContent.includes('Confirmer')")
    p.evaluate("window.__lent = { tout: 900 }")
    geste(p, '#btn-min-arreter'); p.wait_for_timeout(250); p.go_back()
    reste('Minuteur', '#/minuteur', 'match arrêté, enregistrement lent')
    p.evaluate("window.__lent = {}")
    # 4. Match gardé, enregistrement lent, puis retour aussitôt. Le match s'écrit d'un seul bloc : la liste, qui lit après ce bloc,
    #    le montre gardé et ne propose rien à reprendre (repris et gardé de nouveau, ses cartouches sortaient deux fois).
    stock0 = lire_fiches(s, 'munitions')[0]['stock']
    p.wait_for_selector('#btn-match-reprendre'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450)
    p.evaluate("window.__lent = { tout: 3000 }; window.__lent_n = 0")   # seule la première lecture du bloc attend : la suite va vite
    p.tap('#btn-match-garder'); p.wait_for_function('window.__lent_n > 0'); p.evaluate("window.__lent = {}"); p.go_back()
    p.wait_for_selector('#liste-epreuves')
    verifier(titre_ecran(p) == 'Minuteur' and not p.query_selector('#match-interrompu'), 'liste du minuteur ouverte pendant l\'enregistrement d\'un match : ce match y est proposé à la reprise')
    calme(p)
    gardes = lire_fiches(s, 'matchs')
    verifier(len(gardes) == 1 and gardes[0]['munition'] and gardes[0]['munition']['sorties'] > 0, f'un match gardé avec ses cartouches attendu, lu : {len(gardes)}')
    stock1 = lire_fiches(s, 'munitions')[0]['stock']
    verifier(stock1 == stock0 - gardes[0]['munition']['sorties'], f'cartouches sorties une seule fois : stock {stock0} puis {stock1}, pour {gardes[0]["munition"]["sorties"]} sorties')
    verifier(lire_reglage(s, 'match_en_cours') is None, 'le match gardé ne doit plus être en attente')
    avant = p.inner_text('main')
    p.tap('nav a[href="#/minuteur"]'); p.wait_for_selector('#liste-matchs')   # l'onglet de l'écran affiché, touché de nouveau, le redessine
    verifier(not p.query_selector('#match-interrompu') and ('Match gardé' in avant or 'Match gardé' in p.inner_text('main')), f'liste redessinée : le match gardé est annoncé, rien à reprendre ; lu : {p.inner_text("main")[:160]!r}')
    # 5. Second match, gardé pendant qu'un autre match est noté « à reprendre » par une autre fenêtre : ce qui permet de reprendre
    #    cet autre match n'est pas effacé.
    demarrer_epreuve(s, '821'); geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION')
    passer_temps(s, 7, 'TIREZ'); passer_temps(s, 30, 'STOP')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450)
    ecrire_reglage(s, 'match_en_cours', {'id': 'match-d-une-autre-fenetre', 'epreuve': '821', 'i': 0, 'series': [], 'coups': 0, 'compte': False, 'debut_le': '2026-12-30T09:00:00.000Z', 'termine': False})
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    autre = lire_reglage(s, 'match_en_cours')
    verifier(len(lire_fiches(s, 'matchs')) == 2 and autre and autre.get('id') == 'match-d-une-autre-fenetre', 'un match gardé a effacé ce qui permettait de reprendre un autre match')
    ecrire_reglage(s, 'match_en_cours', None); p.tap('nav a[href="#/minuteur"]'); p.wait_for_function("!document.querySelector('#match-interrompu')")
    # 6. Troisième match gardé ; la suite de son enregistrement arrive très tard (100 s), alors qu'un quatrième match a commencé.
    #    Elle ne doit ni arrêter ce quatrième match ni effacer ce qui permet de le reprendre.
    demarrer_epreuve(s, '821'); geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION')
    passer_temps(s, 7, 'TIREZ'); passer_temps(s, 30, 'STOP')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450)
    p.evaluate("window.__lent = { fin: 100000 }; window.__lent_n = 0")
    p.tap('#btn-match-garder'); p.wait_for_function('window.__lent_n > 0'); p.evaluate("window.__lent = {}"); p.go_back()
    p.wait_for_selector('#liste-epreuves')
    demarrer_epreuve(s, '821'); geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION')
    passer_temps(s, 7, 'TIREZ'); passer_temps(s, 30, 'STOP')
    quatrieme = lire_reglage(s, 'match_en_cours')
    verifier(quatrieme and p.evaluate('window.__lent_n') > 0, 'le quatrième match doit être noté pendant que la suite du troisième attend encore, sinon cet essai ne prouve rien')
    p.clock.run_for(100000); calme(p)
    verifier(len(lire_fiches(s, 'matchs')) == 3, f'trois matchs gardés attendus, lus : {len(lire_fiches(s, "matchs"))}')
    verifier(minuteur(s) is not None and p.query_selector('#minuteur-cours') is not None and p.evaluate('location.hash') == '#/minuteur/cours',
             'le match en cours a été arrêté par la fin d\'un enregistrement plus ancien')
    encore = lire_reglage(s, 'match_en_cours')
    verifier(encore and encore.get('id') == quatrieme.get('id'), 'le match en cours n\'est plus noté pour la reprise : un enregistrement plus ancien l\'a effacé')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450)
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    verifier(len(lire_fiches(s, 'matchs')) == 4 and lire_reglage(s, 'match_en_cours') is None, 'quatrième match gardé, plus rien en attente')
    s.sans_erreur(); s.fermer()
    return ('série avec munitions ouverte puis onglet Tir : l\'accueil reste ; match arrêté puis retour, lecture du lot lente ou enregistrement lent : la liste du minuteur reste, le match est proposé à la reprise ; '
            'match gardé avec un enregistrement lent, puis retour : rien à reprendre, gardé une fois, cartouches sorties une fois ; un match gardé n\'efface pas ce qui permet d\'en reprendre un autre ; la suite tardive d\'un enregistrement n\'arrête pas le match commencé depuis ; aucune erreur'), None


@essai('F62', 'Règlement injoignable, cible simulée pleine, série interrompue et photo', 'Sans réseau à la première ouverture du minuteur, le message est en français et l\'onglet touché de nouveau relance le chargement ; « Tirer un coup » ne reste jamais sans effet ni sans explication ; une photo validée n\'efface pas une série interrompue')
def f62(nav):
    # 1. Règlement du TAR injoignable.
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    p.route('**/donnees/epreuves-tar.json', lambda r: r.abort())
    p.tap('nav a[href="#/minuteur"]'); p.wait_for_function("(document.querySelector('main h1') || {}).textContent === 'Un souci'")
    texte = p.inner_text('main')
    verifier('épreuves du TAR' in texte and 'onglet Minuteur' in texte and 'fetch' not in texte.lower(), f'message : « {texte[:160]} »')
    verifier(p.get_attribute('nav.onglets a[aria-current="page"]', 'href') == '#/minuteur', 'l\'onglet signalé doit être celui du minuteur')
    p.unroute('**/donnees/epreuves-tar.json')
    p.tap('nav a[href="#/minuteur"]'); p.wait_for_selector('#liste-epreuves')
    verifier(titre_ecran(p) == 'Minuteur', 'l\'onglet touché de nouveau doit relancer le chargement')
    s.fermer()
    # 2. Tir simulé sur la carabine 10 m : chaque toucher fait partir un tir, ou l'appli dit que la cible est pleine.
    s = Session(nav); p = s.ouvrir(); s.choisir('carabine-10m'); s.essai_pret()
    partis, pleine = 0, False
    for _ in range(70):
        avant = len(s.etat()['tir']['verite'])
        p.tap('#btn-coup'); p.wait_for_timeout(760)
        apres = len(s.etat()['tir']['verite'])
        if apres == avant:
            pleine = True
            break
        partis += 1
    p.wait_for_timeout(2500)
    t = s.etat()['tir']
    verifier(partis >= 9, f'{partis} tirs partis seulement avant que la cible soit dite pleine (le défaut : plus rien après 5)')
    verifier(len(t['impacts']) == len(t['verite']) == partis, f'{partis} tirs partis, {len(t["verite"])} sur la cible simulée, {len(t["impacts"])} impacts comptés')
    if pleine:
        verifier('pleine' in p.inner_text('#consigne') and p.is_disabled('#btn-coup'), f'cible pleine : consigne « {p.inner_text("#consigne")} », bouton encore actif')
    s.sans_erreur(); s.fermer()
    # 3. Une série interrompue attend sur l'accueil ; une photo est validée : la série interrompue est toujours proposée.
    s = Session(nav); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2); p.wait_for_timeout(400)
    p.go_back(); p.wait_for_selector('#btn-brouillon-voir')
    serie_photo(s, photos()['dossier'] / 'biais.png')
    toucher_onglet(p, 'tir')
    verifier(p.query_selector('#btn-brouillon-voir') is not None, 'la série interrompue a disparu après la validation d\'une photo')
    p.tap('#btn-brouillon-voir'); p.wait_for_selector('#val-impacts')
    verifier(nombre(p.inner_text('#val-impacts')) == 2, f'série interrompue gardée : {p.inner_text("#val-impacts")} impacts, 2 attendus')
    s.sans_erreur(); s.fermer()
    return f'règlement injoignable : message en français, onglet signalé, second toucher qui recharge ; carabine 10 m simulée : {partis} tirs partis et comptés{", puis cible dite pleine" if pleine else ""} ; série interrompue toujours proposée après une photo validée, 2 impacts gardés', None


def lire_sans_retard(p, magasin):
    """Lit un magasin sans passer par le ralentissement posé par l'essai (qui ne retarde que les réponses reçues par « onsuccess »)."""
    return p.evaluate("""(nom) => new Promise((ok) => { const d = indexedDB.open('tir'); d.addEventListener('success', () => {
        const q = d.result.transaction(nom).objectStore(nom).getAll(); q.addEventListener('success', () => { d.result.close(); ok(q.result); }); }); })""", magasin)


def attendre_stock(p, attendu, delai_s=40):
    """Attend, par des lectures non ralenties, que le stock du premier lot vaille « attendu ». Rend le temps passé."""
    t0 = time.time()
    while time.time() - t0 < delai_s:
        if lire_sans_retard(p, 'munitions')[0]['stock'] == attendu:
            return time.time() - t0
        p.wait_for_timeout(60)
    raise Echec(f'le stock n\'a pas atteint {attendu} en {delai_s} s : {lire_sans_retard(p, "munitions")[0]["stock"]}')


@essai('F63', 'Enregistrement coupé par une fermeture de la page', 'Une série ou un match dont l\'enregistrement est coupé par un rechargement de la page se reprend sans sortir ses cartouches une seconde fois ; un match n\'est jamais écrit à moitié')
def f63(nav):
    s = session_horloge(nav); s.ctx.add_init_script(RETARDS); p = s.ouvrir(); s.choisir('c50'); aller_materiel(s)
    creer_lot(s, 'Lot du jour', 60, 10)
    creer_arme(s, 'Carabine A', distance='50', calibre='5.6', lot=lire_fiches(s, 'munitions')[0]['id'])
    stock = lambda: lire_fiches(s, 'munitions')[0]['stock']
    # 1. Vraie série interrompue de 3 impacts, gardée avec un stockage lent ; page rechargée pendant le bloc d'écriture :
    #    rien n'est écrit, la série reste proposée. Gardée ensuite : 3 cartouches sorties, une fois.
    interrompue = {'id': 'serie-coupee-1', 'cibleId': 'c50', 'simule': False, 'debut_le': '2026-12-30T09:00:00.000Z', 'reperage': 'auto', 'echelle': 0.8, 'centre': {'x': 240, 'y': 240},
                   'impacts': [{'xMm': 5, 'yMm': 3, 't': 1000}, {'xMm': -8, 'yMm': 10, 't': 4000}, {'xMm': 2, 'yMm': -6, 't': 7000}]}
    ecrire_reglage(s, 'brouillon', interrompue)
    p.evaluate("location.hash = '#/tir'"); p.reload(); p.wait_for_selector('#btn-brouillon-voir')
    p.evaluate("window.__lent = { tout: 2500 }")
    p.tap('#btn-brouillon-voir'); p.wait_for_timeout(1200); p.reload(); p.wait_for_selector('#btn-direct, #btn-brouillon-voir')
    verifier(len(lire_fiches(s, 'series')) == 0 and stock() == 60 and p.query_selector('#btn-brouillon-voir') is not None,
             f'page fermée pendant l\'enregistrement d\'une série : {len(lire_fiches(s, "series"))} série, stock {stock()} ; rien ne devait être écrit, et la série devait rester proposée')
    p.tap('#btn-brouillon-voir'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(400)
    series = lire_fiches(s, 'series')
    verifier(len(series) == 1 and series[0].get('munition') and series[0]['munition']['sorties'] == 3 and stock() == 57 and lire_reglage(s, 'brouillon') is None, f'série gardée : {len(series)} série, stock {stock()}')
    # 1 bis. La série est gardée, mais encore notée « interrompue » (enregistrement coupé par une version précédente, ou bloc resté
    #        à l'écran d'une autre fenêtre) : gardée de nouveau, elle ne sort pas ses cartouches une seconde fois.
    ecrire_reglage(s, 'brouillon', interrompue)
    p.evaluate("location.hash = '#/tir'"); p.reload(); p.wait_for_selector('#btn-brouillon-voir')
    p.tap('#btn-brouillon-voir'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(400)
    series = lire_fiches(s, 'series')
    verifier(len(series) == 1 and stock() == 57, f'série déjà gardée, gardée de nouveau : {len(series)} série, stock {stock()} au lieu de 57 (les cartouches sont sorties deux fois)')
    verifier(series[0]['munition']['sorties'] == 3 and lire_reglage(s, 'brouillon') is None and '3 cartouches sorties' in p.inner_text('#stock-serie'), f'série gardée de nouveau : « {p.inner_text("#stock-serie")} »')
    # 1 ter. Série d'après photo, 5 coups annoncés, stockage lent ; page rechargée pendant le bloc d'écriture : ni série ni cartouches.
    #        Refaite sans coupure : la série porte ses 5 coups annoncés et ses 5 cartouches.
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir'); donner_photo(s, photos()['dossier'] / 'biais.png'); p.fill('#photo-coups', '5')
    p.evaluate("window.__lent = { tout: 2500 }")
    p.tap('#btn-photo-valider'); p.wait_for_timeout(1200); p.reload(); p.wait_for_selector('#btn-photo-choisir')
    verifier(len(lire_fiches(s, 'series')) == 1 and stock() == 57, f'photo validée, page fermée pendant l\'enregistrement : {len(lire_fiches(s, "series"))} séries, stock {stock()} ; ni série ni cartouches ne devaient être écrites')
    serie_photo(s, photos()['dossier'] / 'biais.png', coups=5)
    photo = [x for x in lire_fiches(s, 'series') if x.get('mode') == 'photo']
    verifier(len(photo) == 1 and photo[0].get('coups_annonces') == 5 and photo[0]['munition']['sorties'] == 5 and stock() == 52, f'photo gardée : {len(photo)} série, coups annoncés {photo and photo[0].get("coups_annonces")}, stock {stock()}')
    # 2. Match arrêté après une série tirée, gardé avec un stockage lent ; page rechargée pendant le bloc d'écriture : rien n'est écrit.
    toucher_onglet(p, 'minuteur'); p.wait_for_selector('#liste-epreuves'); demarrer_epreuve(s, '821')
    geste(p, '#btn-min-passer'); attendre_mot(s, 'CHARGEZ'); geste(p, '#btn-min-passer'); attendre_mot(s, 'ATTENTION')
    passer_temps(s, 7, 'TIREZ'); passer_temps(s, 30, 'STOP')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450)
    attente = lire_reglage(s, 'match_en_cours')
    verifier(attente and attente.get('id') and attente.get('coups', 0) > 0, 'le match arrêté doit être noté, avec des coups tirés')
    p.evaluate("window.__lent = { tout: 2500 }")
    p.tap('#btn-match-garder'); p.wait_for_timeout(1200); p.reload(); p.wait_for_selector('#liste-epreuves')
    encore = lire_reglage(s, 'match_en_cours')
    verifier(len(lire_fiches(s, 'matchs')) == 0 and stock() == 52 and encore and encore.get('id') == attente['id'] and p.query_selector('#match-interrompu') is not None,
             f'page fermée pendant l\'enregistrement d\'un match : {len(lire_fiches(s, "matchs"))} match, stock {stock()}, match en attente {bool(encore)} ; rien ne devait être écrit')
    # 3. Le même match repris et gardé, stockage lent ; page rechargée dès que le stock a baissé : le match est alors gardé en entier.
    p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450)
    coups = attente['coups']
    p.evaluate("window.__lent = { tout: 2500 }")
    p.tap('#btn-match-garder'); attendre_stock(p, 52 - coups)
    p.reload(); p.wait_for_selector('#liste-epreuves')
    if p.query_selector('#match-interrompu'):   # stock baissé mais match encore « à reprendre » : c'est le défaut ; on va au bout pour le montrer
        p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours'); arreter_minuteur(p); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450)
        p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    gardes = lire_fiches(s, 'matchs')
    verifier(len(gardes) == 1 and gardes[0]['munition']['sorties'] == coups and stock() == 52 - coups and lire_reglage(s, 'match_en_cours') is None,
             f'match dont l\'enregistrement a été coupé : {len(gardes)} match, stock {stock()} au lieu de {52 - coups}, match en attente {lire_reglage(s, "match_en_cours") is not None}')
    # 4. Le match est gardé, mais il est encore noté « à reprendre » (comme après un enregistrement coupé par une version précédente) :
    #    repris et gardé de nouveau, il est dit déjà gardé, et le stock ne bouge pas.
    ecrire_reglage(s, 'match_en_cours', attente)
    p.reload(); p.wait_for_selector('#match-interrompu'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours')
    arreter_minuteur(p); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450)
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    verifier('déjà gardé' in p.inner_text('main') and len(lire_fiches(s, 'matchs')) == 1 and stock() == 52 - coups and lire_reglage(s, 'match_en_cours') is None,
             f'match déjà gardé, repris : « {p.inner_text("main")[:120]} », {len(lire_fiches(s, "matchs"))} match, stock {stock()} au lieu de {52 - coups}')
    s.sans_erreur(); s.fermer()
    return (f'série en direct et série d\'après photo : page rechargée pendant l\'écriture, rien d\'écrit, puis gardées avec leurs cartouches (60, 57, 52) ; série déjà gardée, gardée de nouveau : stock inchangé ; match : page rechargée pendant l\'écriture, rien d\'écrit ; '
            f'rechargée après, match gardé en entier, {coups} cartouches sorties une fois ; match déjà gardé repris : dit « déjà gardé », stock inchangé'), None


@essai('F64', 'Essai sans caméra : taille de trou attendue', 'En essai sans caméra, le comptage attend la taille des trous que le tir simulé dessine, quelle que soit l\'arme par défaut')
def f64(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('pistolet-vitesse-25m'); aller_materiel(s)
    creer_arme(s, 'Pistolet A', distance='25', calibre='9')
    verifier(s.etat()['arme'] and s.etat()['arme']['calibreMm'] == 9, 'l\'arme de 9 mm doit être l\'arme par défaut, sinon cet essai ne prouve rien')
    toucher_onglet(p, 'tir'); s.essai_pret()
    t = s.etat()['tir']; attendu = 5.6 / t['geometrie']['mmParPixel']
    verifier(abs(t['trouAttenduPx'] - attendu) < 0.3 and t['trouAttenduPx'] < 6, f'pistolet vitesse 25 m, arme de 9 mm : trou attendu {t["trouAttenduPx"]:.1f} points, le tir simulé en dessine de {attendu:.1f}')
    s.tirer(5)
    verifier(len(s.etat()['tir']['impacts']) == 5, f'5 tirs simulés : {len(s.etat()["tir"]["impacts"])} impacts')
    vu = t['trouAttenduPx']
    s.sans_erreur(); s.fermer()
    return f'pistolet vitesse 25 m, arme de 9 mm par défaut : trou attendu {vu:.1f} points, comme les trous dessinés ({attendu:.1f}) ; 5 tirs, 5 impacts', None


# --- Bêta 7 : photo d'une vraie cible du 30 décembre 2026 (mauvaise cible choisie, trous plus sombres que le noir) -------

def choisir_ancienne(s, identifiant):
    """Donne pour cible une cible retirée du choix, comme chez le tireur qui l'avait choisie avant la mise à jour : le réglage est
    écrit tel que l'ancienne version l'écrivait, puis l'appli est rechargée."""
    p = s.page
    if not s.etat().get('cible'):
        s.choisir('c50')
    p.evaluate("""(id) => new Promise((ok, ko) => { const o = indexedDB.open('tir'); o.onerror = () => ko(o.error); o.onsuccess = () => {
        const b = o.result, t = b.transaction('reglages', 'readwrite');
        t.objectStore('reglages').put({ cle: 'cible_defaut', valeur: id, modifie_le: new Date().toISOString() });
        t.oncomplete = () => { b.close(); ok(); }; t.onerror = () => ko(t.error); }; })""", identifiant)
    p.goto(BASE + s.params); p.wait_for_function('window.tir && window.tir.etat().route')
    verifier(s.etat()['cible'] == identifiant, f'la cible gardée par le tireur doit être reprise au lancement : {s.etat()["cible"]}')


def donner_photo_question(s, fichier):
    """Donne une photo et attend soit l'écran de correction, soit la question sur la cible. Rend True si la question est posée."""
    p = s.page
    donner_photo(s, fichier, attendre=False)
    p.wait_for_function("window.tir.etat().photo && (document.querySelector('#photo-toile') || document.querySelector('#btn-photo-autre-cible'))", timeout=40000)
    return p.query_selector('#btn-photo-autre-cible') is not None


@essai('F65', 'Photo : la cible choisie n\'est pas celle de la photo', 'Avec une autre cible que celle de la photo, l\'appli ne propose aucun impact : elle nomme la cible reconnue et la cible choisie ; un toucher, et la photo est analysée avec la bonne cible, qui devient la cible du tireur')
def f65(nav):
    ph = photos(); d = ph['dossier']
    vus = []
    for choisie in ('pistolet-vitesse-25m', 'pistolet-10m', 'carabine-300m'):
        s = Session(nav); p = s.ouvrir()
        if choisie == 'carabine-300m':
            choisir_ancienne(s, choisie)   # retirée du choix depuis la 1.0 bêta 8 : reste la cible de qui l'avait choisie
        else:
            s.choisir(choisie)
        nom_choisie = p.evaluate(f"fetch('donnees/cibles.json').then((r) => r.json()).then((c) => c.cibles.find((m) => m.id === {json.dumps(choisie)}).nom)")
        verifier(donner_photo_question(s, d / 'double.png'), f'{choisie} choisie, photo d\'une C50 : la question sur la cible doit être posée')
        e = etat_photo(s)
        verifier(e['cible'] == choisie and e['autre'] == 'c50', f'cible proposée : {e["autre"]}')
        verifier(not p.query_selector('#photo-toile') and not p.query_selector('#photo-marques'), 'aucun impact ne doit être montré avant la réponse')
        texte = p.inner_text('#photo-autre-cible')
        verifier('C50' in texte and nom_choisie in texte, f'le message doit nommer les deux cibles : « {texte} »')
        verifier(p.inner_text('h1') == 'Vérifie ta cible', f'titre : {p.inner_text("h1")}')
        if choisie == 'pistolet-vitesse-25m':
            preuve = s.capture('F65_photo_autre_cible')
        p.tap('#btn-photo-autre-cible')
        if choisie == 'pistolet-10m':
            # « Choisir une autre photo » touché aussitôt, pendant l'analyse : il ne doit plus rien faire. Sinon la cible du tireur
            # change sans analyse ni annonce (second contrôle de la 1.0 bêta 7, S-1).
            verifier(p.get_attribute('#btn-photo-autre', 'aria-disabled') == 'true', 'pendant l\'analyse, « Choisir une autre photo » doit être éteint')
            toucher_brut(p, '#btn-photo-autre')
        p.wait_for_selector('#photo-cible-changee', timeout=40000)
        e = etat_photo(s)
        verifier(e['cible'] == 'c50' and e['autre'] is None and e['venueDe'] == choisie and e['redresse'] is True, f'après accord : {e["cible"]}, autre {e["autre"]}, venue de {e["venueDe"]}')
        verifier(s.etat()['cible'] == 'c50', f'la cible du tireur doit être la C50 : {s.etat()["cible"]}')
        verifier('C50' in p.inner_text('#photo-cible-changee') and 'maintenant ta cible' in p.inner_text('#photo-cible-changee'), 'l\'appli doit dire que la cible a changé')
        verifier(p.evaluate('document.activeElement && document.activeElement.tagName') == 'H1', 'après le changement, le titre du nouvel écran doit recevoir le clavier')
        n = len(e['impacts']); positions = sorted((round(m['xMm'], 1), round(m['yMm'], 1)) for m in e['impacts'])
        # La même photo, redonnée maintenant que la C50 est choisie : même proposition, et plus de question.
        verifier(not donner_photo_question(s, d / 'double.png'), 'avec la bonne cible, aucune question')
        e2 = etat_photo(s)
        verifier(sorted((round(m['xMm'], 1), round(m['yMm'], 1)) for m in e2['impacts']) == positions and not p.query_selector('#photo-cible-changee'), 'la proposition doit être la même que par le chemin direct')
        # La cible choisie par ce chemin est gardée : elle revient après un rechargement.
        p.reload(); p.wait_for_function('window.tir && window.tir.etat().route')
        verifier(s.etat()['cible'] == 'c50', f'après rechargement, cible : {s.etat()["cible"]}')
        vus.append(f'{nom_choisie} : C50 proposée, {n} impacts après accord')
        s.sans_erreur(); s.fermer()
    return ' ; '.join(vus) + ' ; même proposition que par le chemin direct ; cible gardée après rechargement', preuve


@essai('F66', 'Photo : garder sa cible, bonne cible, autre photo', 'À la question sur la cible, « Garder » montre la proposition faite avec la cible choisie, sans la changer ; « Choisir une autre photo » repart de zéro ; avec la bonne cible, la question n\'est jamais posée')
def f66(nav):
    ph = photos(); d = ph['dossier']
    s = Session(nav); p = s.ouvrir(); choisir_ancienne(s, 'carabine-300m')
    verifier(donner_photo_question(s, d / 'double.png'), 'question attendue')
    # Quitter l'écran pendant la question, puis y revenir : la question est toujours là, rien n'a été décidé à la place du tireur.
    toucher_onglet(p, 'materiel'); p.wait_for_function("window.tir.etat().route.startsWith('#/materiel')")
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-autre-cible')
    verifier(s.etat()['cible'] == 'carabine-300m', 'la cible ne change pas tant que le tireur n\'a pas répondu')
    b = p.eval_on_selector('#btn-photo-garder-cible', 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
    p.wait_for_timeout(500)   # l'écran de la question vient d'arriver : il est sourd un tiers de seconde
    p.touchscreen.tap(b[0], b[1]); p.wait_for_selector('#photo-toile'); p.wait_for_timeout(500)
    # Où la photo arrive-t-elle à l'écran ? Un point de la photo, loin de tout rond, pour le second toucher de l'essai suivant.
    ou = p.eval_on_selector('#photo-vue', 'e => { const r = e.getBoundingClientRect(); return [r.left + 0.5 * r.width, Math.min(r.top + 0.5 * r.height, innerHeight - 90), r.top]; }')
    verifier(ou[2] < 700, f'la photo doit être en partie à l\'écran sans défiler, sinon l\'essai ne prouve rien : son haut est à {ou[2]:.0f} points')
    # « Garder », puis un second toucher là où la photo arrive : il ne doit pas y poser d'impact (contre-essai de la 1.0 bêta 7, B7-2).
    p.tap('#btn-photo-revoir-cible'); p.wait_for_selector('#btn-photo-garder-cible'); p.wait_for_timeout(500)
    p.touchscreen.tap(b[0], b[1]); p.wait_for_timeout(120); p.touchscreen.tap(ou[0], ou[1])
    p.wait_for_selector('#photo-toile'); p.wait_for_timeout(500)
    e = etat_photo(s)
    sous_le_doigt = p.evaluate(f"(() => {{ const el = document.elementFromPoint({ou[0]}, {ou[1]}); return el ? (el.id || el.className) : null; }})()")
    verifier(sous_le_doigt in ('photo-toile', 'photo-marques', 'photo-vue'), f'le second toucher doit viser la photo, sinon l\'essai ne prouve rien : sous le doigt, « {sous_le_doigt} »')
    verifier(not any(m['origine'] == 'manuel' for m in e['impacts']), f'un impact a été ajouté par le second toucher : {[m for m in e["impacts"] if m["origine"] == "manuel"]}')
    # Témoin : le même toucher, une fois l'écran posé, ajoute bien un impact (la photo écoute), puis « Annuler » le retire.
    n0 = len(e['impacts']); p.touchscreen.tap(ou[0], ou[1]); p.wait_for_timeout(200)
    verifier(len(etat_photo(s)['impacts']) == n0 + 1, 'témoin : une fois l\'écran posé, un toucher sur la photo doit ajouter un impact')
    p.wait_for_timeout(400); p.tap('#btn-photo-annuler'); e = etat_photo(s)
    verifier(len(e['impacts']) == n0, 'témoin : « Annuler » doit retirer l\'impact ajouté')
    verifier(e['cible'] == 'carabine-300m' and e['autre'] is None and e['refusee'] == 'c50' and e['venueDe'] is None and s.etat()['cible'] == 'carabine-300m', f'« Garder » : cible {e["cible"]}, cible du tireur {s.etat()["cible"]}')
    verifier(not p.query_selector('#photo-cible-changee') and '300 m' in p.inner_text('#photo-cible'), 'l\'écran de correction doit rappeler la cible gardée')
    rappel = p.inner_text('#photo-cible-gardee')
    verifier('300 m' in rappel and 'C50' in rappel and 'change de cible' in rappel, f'après « Garder », l\'écran doit rappeler la question : « {rappel} »')
    preuve = s.capture('F66_photo_cible_gardee')
    # Changement d'avis : « Changer de cible » ramène la question, et « Analyser avec … » fait le reste.
    p.wait_for_timeout(400); p.tap('#btn-photo-revoir-cible'); p.wait_for_selector('#btn-photo-autre-cible')
    verifier(etat_photo(s)['autre'] == 'c50' and s.etat()['cible'] == 'carabine-300m', 'la question doit revenir, sans que la cible ait changé')
    p.wait_for_timeout(400); p.tap('#btn-photo-autre-cible'); p.wait_for_selector('#photo-cible-changee', timeout=40000)
    verifier(etat_photo(s)['cible'] == 'c50' and s.etat()['cible'] == 'c50' and not p.query_selector('#photo-cible-gardee'), 'après le changement d\'avis, la photo doit être analysée avec la C50')
    # La C50 est devenue la cible du tireur : la carabine 300 m, retirée du choix, n'est plus proposée dans la liste.
    p.evaluate("location.hash = '#/cible'"); p.wait_for_selector('[data-cible="c50"]')
    verifier(not p.query_selector('[data-cible="carabine-300m"]'), 'une fois quittée, la carabine 300 m ne doit plus être proposée')
    choisir_ancienne(s, 'carabine-300m')
    verifier(donner_photo_question(s, d / 'double.png'), 'question attendue pour la photo suivante')
    p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    verifier(etat_photo(s) is None and s.etat()['cible'] == 'carabine-300m', '« Choisir une autre photo » doit repartir de zéro sans changer de cible')
    s.sans_erreur(); s.fermer()
    # Bonne cible : jamais de question, pour chaque photo de synthèse de l'essai.
    sans = []
    for cible, fichier in (('c50', 'double.png'), ('c50', 'biais.png'), ('c50', 'neuve.png'), ('c50', 'amas.png'), ('pistolet-10m', 'pistolet10.png'), ('pistolet-vitesse-25m', 'vitesse.png'), ('carabine-10m', 'carabine10.png'), ('c200-50', 'c200moitie.png')):
        s = Session(nav); p = s.ouvrir(); s.choisir(cible)
        verifier(not donner_photo_question(s, d / fichier), f'{cible} avec sa propre photo ({fichier}) : aucune question ne doit être posée — {etat_photo(s)["reconnue"]}')
        sans.append(f'{cible} / {fichier}')
        s.sans_erreur(); s.fermer()
    # Photo d'un pistolet 10 m avec la C50 choisie : c'est le pistolet 10 m qui est proposé.
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    verifier(donner_photo_question(s, d / 'pistolet10.png') and etat_photo(s)['autre'] == 'pistolet-10m', f'photo d\'un pistolet 10 m, C50 choisie : {etat_photo(s)["autre"]} proposé')
    s.sans_erreur(); s.fermer()
    # Photo d'une carabine 10 m avec la C50 choisie. La carabine 300 m a les mêmes proportions sur ses trois premiers anneaux :
    # elle n'est écartée que parce que son anneau de plus, attendu dans le cadre, n'est pas sur le carton.
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    pose = donner_photo_question(s, d / 'carabine10.png'); e = etat_photo(s)
    grande = next(x for x in e['reconnue']['essais'] if x['id'] == 'carabine-300m')
    verifier(grande['redresse'] and not grande['colle'], f'le cas ne prouve rien si la carabine 300 m ne se redresse pas sur cette photo, ou si elle colle : {grande}')
    verifier(pose and e['autre'] == 'carabine-10m', f'photo d\'une carabine 10 m, C50 choisie : {e["autre"]} proposé — {e["reconnue"]}')
    s.sans_erreur(); s.fermer()
    # Carabine 300 m cadrée de près : elle ne montre plus que 3 cercles, la carabine 10 m (mêmes proportions) en lit 4.
    # Ni question au tireur qui a choisi la bonne cible, ni « Carabine 10 m » proposée à celui qui en a choisi une autre.
    for choisie in ('carabine-300m', 'c50'):
        s = Session(nav); p = s.ouvrir()
        if choisie == 'carabine-300m':
            choisir_ancienne(s, choisie)
        else:
            s.choisir(choisie)
        pose = donner_photo_question(s, d / 'carabine300serre.png'); e = etat_photo(s)
        vraie = next(x for x in e['reconnue']['essais'] if x['id'] == 'carabine-300m'); voisine = next(x for x in e['reconnue']['essais'] if x['id'] == 'carabine-10m')
        verifier(vraie['colle'] and vraie['cercles'] == 3 and voisine['colle'], f'le cas ne prouve rien si la carabine 300 m lit plus de 3 cercles ou si la carabine 10 m ne colle pas : {e["reconnue"]["essais"]}')
        if choisie == 'carabine-300m':
            verifier(not pose and e['autre'] is None, f'carabine 300 m cadrée de près, {choisie} choisie : {e["autre"]} proposée')
        else:
            verifier(e['autre'] != 'carabine-10m', f'carabine 300 m cadrée de près, {choisie} choisie : {e["autre"]} proposée')
        s.sans_erreur(); s.fermer()
    return f'« Garder » touché deux fois : aucun impact ajouté, la question est rappelée, « Changer de cible » la ramène ; « Choisir une autre photo » : retour au choix ; aucune question avec la bonne cible ({len(sans)} cas) ; pistolet 10 m et carabine 10 m proposés pour leur photo ; carabine 300 m cadrée de près : rien de proposé', preuve


@essai('F67', 'Photo : trous plus sombres que le noir', 'Des trous plus sombres que l\'encre du rond noir, entourés de leur carton déchiré, sont proposés un par un, à moins de 1,5 mm ; la série se garde')
def f67(nav):
    ph = photos(); v = ph['verite']['sombres']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    verifier(not donner_photo_question(s, ph['dossier'] / 'sombres.png'), 'aucune question attendue')
    p.select_option('#photo-calibre', '9')
    e = etat_photo(s); attendus = v['impacts']
    ecarts = [min(math.hypot(m['xMm'] - q['x'], m['yMm'] - q['y']) for m in e['impacts']) if e['impacts'] else 99 for q in attendus]
    verifier(len(e['impacts']) == len(attendus), f'{len(e["impacts"])} impacts proposés pour {len(attendus)} trous (dont {len(v["dansLeNoir"])} sombres dans le noir)')
    verifier(max(ecarts) < 1.5, f'écart maximal {max(ecarts):.2f} mm')
    verifier(e['redresse'] is True, 'photo redressée attendue')
    preuve = s.capture('F67_photo_trous_sombres')
    # Taille indiquée trop petite (5,6 mm pour des trous de 9 mm) : un trou sombre bien rond reste un seul impact, à vérifier,
    # et l'écran invite à vérifier la taille. Sans la règle du rond, chaque trou serait compté deux ou trois fois (1.0 bêta 8).
    p.select_option('#photo-calibre', '5.6'); p.wait_for_timeout(300)
    petit = etat_photo(s)
    dans_le_noir = [m for m in petit['impacts'] if min(math.hypot(m['xMm'] - q['x'], m['yMm'] - q['y']) for q in v['dansLeNoir']) < 3]
    verifier(len(petit['impacts']) == len(attendus) and len(dans_le_noir) == len(v['dansLeNoir']), f'taille 5,6 mm indiquée pour des trous de 9 mm : {len(petit["impacts"])} impacts pour {len(attendus)} trous')
    verifier(all(m['doute'] for m in dans_le_noir), 'un trou plus grand que la taille indiquée doit être « à vérifier »')
    verifier(p.is_visible('#photo-taille'), 'l\'écran doit inviter à vérifier la taille des trous')
    p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300)
    verifier(len(etat_photo(s)['impacts']) == len(attendus), 'retour à 9 mm : même proposition qu\'au départ')
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#val-impacts').strip() == str(len(attendus)), f'série gardée : {p.inner_text("#val-impacts")} impacts')
    s.sans_erreur(); s.fermer()
    return f'{len(attendus)} trous ({len(v["dansLeNoir"])} plus sombres que le noir, avec leur bord déchiré) : {len(attendus)} impacts proposés, écart maximal {max(ecarts):.2f} mm ; série gardée', preuve


@essai('F68', 'Photo : cible toute noire', 'Sur une cible dont le rond noir va jusqu\'au bord (pistolet vitesse 25 m), les trous sont proposés, et « Voir toute la cible », qui n\'y changerait rien, n\'est pas montré')
def f68(nav):
    ph = photos(); v = ph['verite']['vitesse']
    s = Session(nav); p = s.ouvrir(); s.choisir('pistolet-vitesse-25m')
    verifier(not donner_photo_question(s, ph['dossier'] / 'vitesse.png'), 'aucune question attendue')
    p.select_option('#photo-calibre', '9')
    e = etat_photo(s); attendus = v['impacts']
    ecarts = [min(math.hypot(m['xMm'] - q['x'], m['yMm'] - q['y']) for m in e['impacts']) if e['impacts'] else 99 for q in attendus]
    verifier(len(e['impacts']) == len(attendus) and max(ecarts) < 3, f'{len(e["impacts"])} impacts pour {len(attendus)} trous, écart maximal {max(ecarts):.2f} mm — {e["infos"]}')
    verifier(e['infos'].get('raison') != 'contraste' and e['infos']['contraste'] > 30, f'écart sombre / clair : {e["infos"]}')
    verifier(not p.is_visible('#btn-photo-vue'), '« Voir toute la cible » ne doit pas être montré quand la vue de près montre déjà toute la cible')
    verifier('Voir toute la cible' not in p.inner_text('main'), 'aucun texte ne doit renvoyer à un bouton absent')
    verifier(p.is_visible('#btn-photo-tourner') and p.is_visible('#btn-photo-annuler'), 'les autres outils restent là')
    preuve = s.capture('F68_photo_cible_toute_noire')
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    s.sans_erreur(); s.fermer()
    # Sur une cible à rond noir plus petit que la cible, le bouton est là et change la vue.
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    donner_photo(s, ph['dossier'] / 'double.png')
    avant = etat_photo(s)['vue']['demi']
    verifier(p.is_visible('#btn-photo-vue'), 'sur une C50, « Voir toute la cible » doit être montré')
    p.tap('#btn-photo-vue')
    apres = etat_photo(s)['vue']['demi']
    verifier(apres > 1.5 * avant, f'vue de près ± {avant:.0f} mm, vue large ± {apres:.0f} mm')
    s.sans_erreur(); s.fermer()
    return f'pistolet vitesse 25 m : {len(attendus)} impacts pour {len(attendus)} trous (écart maximal {max(ecarts):.2f} mm), bouton de vue absent ; C50 : bouton présent, vue de ± {avant:.0f} à ± {apres:.0f} mm', preuve


@essai('F69', 'Choix de la cible : les deux tailles sont écrites', 'Chaque ligne donne la taille du rond noir et celle de la cible : les vignettes, toutes à la même taille, ne se comparent pas entre elles')
def f69(nav):
    s = Session(nav); p = s.ouvrir()
    if not p.query_selector('[data-cible]'):
        p.evaluate("location.hash = '#/cible'")
    p.wait_for_selector('[data-cible="carabine-10m"]')
    lu = {c: p.inner_text(f'[data-cible="{c}"] .texte').replace('\u00a0', ' ') for c in ('carabine-10m', 'pistolet-10m', 'c50', 'pistolet-vitesse-25m', 'carabine-50m', 'c200-50')}
    attendu = {'carabine-10m': 'Rond noir de 30,5 mm, cible de 45,5 mm', 'pistolet-10m': 'Rond noir de 59,5 mm, cible de 155,5 mm', 'c50': 'Rond noir de 200 mm, cible de 500 mm',
               'pistolet-vitesse-25m': 'Rond noir de 500 mm : toute la cible', 'carabine-50m': 'Rond noir de 112,4 mm, cible de 154,4 mm', 'c200-50': 'Rond noir de 200 mm, cible de 400 mm'}
    for c, texte in attendu.items():
        verifier(texte in lu[c], f'{c} : « {lu[c]} », attendu « {texte} »')
    preuve = s.capture('F69_choix_cible_tailles', pleine=True)
    s.sans_erreur(); s.fermer()
    return ' ; '.join(f'{c} : {t}' for c, t in attendu.items()), preuve


# Écriture refusée par le téléphone (plus de place) : l'écriture dans le magasin nommé par window.__refus annule tout le bloc et échoue.
REFUS = """
(() => {
  const ecrire = IDBObjectStore.prototype.put;
  IDBObjectStore.prototype.put = function (...a) {
    if (window.__refus && this.name === window.__refus) { try { this.transaction.abort(); } catch (e) { /* déjà finie */ } throw new DOMException('Plus de place sur le téléphone (essai).', 'QuotaExceededError'); }
    return ecrire.apply(this, a);
  };
})();
"""


@essai('F70', 'Série refusée par le stockage', 'Quand le téléphone refuse de garder la série : au clavier, la feuille fermée rend le curseur à « Terminer » et Entrée relance ; si l\'écran de tir a été quitté entre-temps, l\'accueil dit pourquoi la série attend encore')
def f70(nav):
    # 1. Au clavier, sur l'écran de tir.
    s = Session(nav); s.ctx.add_init_script(REFUS); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2)
    p.evaluate("window.__refus = 'series'")
    p.focus('#btn-terminer'); p.keyboard.press('Enter')
    p.wait_for_selector('[role=dialog]')
    verifier('pas pu être gardée' in p.inner_text('[role=dialog]') and 'toujours là' in p.inner_text('[role=dialog]'), f'feuille : « {p.inner_text("[role=dialog]")[:120]} »')
    verifier('manque de place' in p.inner_text('[role=dialog]') and '(essai)' not in p.inner_text('[role=dialog]'), f'la feuille doit dire la cause en clair, sans le texte brut de l\'erreur du navigateur : « {p.inner_text("[role=dialog]")[:160]} »')
    preuve = s.capture('F70_serie_refusee')
    p.keyboard.press('Escape'); p.wait_for_selector('[role=dialog]', state='detached')
    curseur = p.evaluate("document.activeElement && document.activeElement.id")
    verifier(curseur == 'btn-terminer', f'après Échap, le curseur doit être sur « Terminer » : il est sur « {curseur or "rien"} »')
    verifier(len(s.etat()['tir']['impacts']) == 2 and not p.is_disabled('#btn-terminer'), 'les impacts doivent être toujours là et « Terminer » de nouveau actif')
    p.evaluate("window.__refus = null"); p.wait_for_timeout(500)
    p.keyboard.press('Enter'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#val-impacts').strip() == '2', f'série gardée au second essai : {p.inner_text("#val-impacts")} impacts')
    autres = [x for x in s.erreurs if 'Plus de place' not in x]
    verifier(not autres, f'erreurs autres que le refus voulu : {autres[:3]}'); vues = len(s.erreurs); s.fermer()
    # 2. L'écran de tir est quitté pendant un enregistrement lent, qui échoue ensuite : l'accueil le dit, la série attend.
    s = Session(nav); s.ctx.add_init_script(RETARDS); s.ctx.add_init_script(REFUS); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2)
    p.evaluate("window.__refus = 'series'; window.__lent = { tout: 400 }")
    p.tap('#btn-terminer'); p.evaluate("location.hash = '#/tir'")
    p.wait_for_function("document.querySelector('#brouillon') && [...document.querySelectorAll('main .message')].some((m) => m.textContent.includes('pas pu être gardée'))", timeout=20000)
    message = p.evaluate("[...document.querySelectorAll('main .message')].find((m) => m.textContent.includes('pas pu être gardée')).textContent")
    verifier('2 impacts' in p.inner_text('#brouillon') and not p.query_selector('[role=dialog]') and titre_ecran(p) == 'Tir', f'accueil : « {p.inner_text("#brouillon")[:80]} »')
    p.evaluate("window.__refus = null; window.__lent = {}")
    p.tap('#btn-brouillon-voir'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#val-impacts').strip() == '2', 'la série en attente doit se garder une fois la place revenue')
    autres = [x for x in s.erreurs if 'Plus de place' not in x]
    verifier(not autres, f'erreurs autres que le refus voulu : {autres[:3]}'); s.fermer()
    return f'clavier : feuille, Échap, curseur sur « Terminer », Entrée garde les 2 impacts ; écran quitté pendant l\'enregistrement : l\'accueil dit « {message} », la série se garde ensuite', preuve


@essai('F71', 'Photo, carton à fond sombre : trous comptés d\'après leur noyau', 'Sur un carton qui laisse voir du sombre derrière ses trous : trois trous qui se touchent sont comptés trois, deux trous serrés deux, un petit noyau est vu, un lambeau de carton clair n\'est pas compté ; chaque impact est posé sur son trou ; la série se garde')
def f71(nav):
    ph = photos(); v = ph['verite']['noyaux']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    verifier(not donner_photo_question(s, ph['dossier'] / 'noyaux.png'), 'aucune question attendue')
    bilans = []
    for calibre in ('9', '0'):
        p.select_option('#photo-calibre', calibre); p.wait_for_timeout(300)
        e = etat_photo(s); trous = v['ligne'] + v['serres'] + v['seuls']
        verifier(e['analyse'] and e['analyse']['fondSombre'], f'le carton doit être reconnu « à fond sombre » : {e["analyse"]}')
        verifier(len(e['impacts']) == len(trous), f'taille des trous {"9 mm" if calibre == "9" else "non indiquée"} : {len(e["impacts"])} impacts proposés pour {len(trous)} trous')
        ecarts = [plus_proche(e['impacts'], q) for q in trous]
        verifier(max(ecarts) < 2.5, f'écart maximal au centre d\'un trou : {max(ecarts):.2f} mm')
        verifier(max(plus_proche(e['impacts'], q) for q in v['seuls']) < 1.2, 'un trou seul doit avoir son impact sur son noyau, à moins de 1,2 mm')
        verifier(plus_proche(e['impacts'], v['lambeau']) > 6, f'un impact est posé sur le lambeau de carton clair (à {plus_proche(e["impacts"], v["lambeau"]):.1f} mm)')
        verifier(e['analyse']['lambeaux'] == 1 and e['analyse']['noyaux'] == len(trous), f'analyse : {e["analyse"]}')
        en_ligne = [m for m in e['impacts'] if min(math.hypot(m['xMm'] - q['x'], m['yMm'] - q['y']) for q in v['ligne']) < 4]
        verifier(len(en_ligne) == 3, f'les trois trous en ligne : {len(en_ligne)} impacts')
        serres = [m for m in e['impacts'] if min(math.hypot(m['xMm'] - q['x'], m['yMm'] - q['y']) for q in v['serres']) < 4]
        verifier(len(serres) == 2 and all(m['doute'] for m in serres), f'les deux trous serrés partagent un noyau : {len(serres)} impacts, « à vérifier » attendu pour les deux')
        verifier(not any(m['doute'] for m in e['impacts'] if plus_proche([m], v['seuls'][0]) < 2), 'un trou seul n\'est pas « à vérifier »')
        bilans.append(f'taille {"9 mm" if calibre == "9" else "non indiquée"} : {len(e["impacts"])} impacts pour {len(trous)} trous, écart maximal {max(ecarts):.2f} mm')
    p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300)
    preuve = s.capture('F71_photo_fond_sombre')
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#val-impacts').strip() == '10', f'série gardée : {p.inner_text("#val-impacts")} impacts')
    s.sans_erreur(); s.fermer()
    return ' ; '.join(bilans) + ' ; trois trous en ligne comptés 3, deux trous serrés comptés 2, petit noyau vu, lambeau non compté ; série gardée', preuve


@essai('F76', 'Photo, carton à fond sombre : groupement serré, amas seul', 'Sept balles qui ne font plus qu\'un gros trou rond ne sont pas comptées pour une seule : le groupement porte plusieurs impacts, tous à vérifier ; trois trous en ligne, seuls sur le carton et sans taille indiquée, sont comptés trois ; un groupement seul sur le carton, sans taille, n\'est jamais donné pour un seul impact sûr : tout est à vérifier et l\'écran demande la taille des trous')
def f76(nav):
    ph = photos(); v = ph['verite']['rosace']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    verifier(not donner_photo_question(s, ph['dossier'] / 'rosace.png'), 'aucune question attendue')
    bilans = []
    for calibre in ('9', '0'):
        p.select_option('#photo-calibre', calibre); p.wait_for_timeout(300)
        e = etat_photo(s); nom = '9 mm' if calibre == '9' else 'non indiquée'
        dedans = [m for m in e['impacts'] if math.hypot(m['xMm'] - v['coeur']['x'], m['yMm'] - v['coeur']['y']) <= 14]
        verifier(5 <= len(dedans) <= 8, f'taille {nom} : {len(dedans)} impacts dans le groupement de 7 balles (attendu : 5 à 8, et surtout pas 1)')
        verifier(all(m['doute'] for m in dedans), 'les impacts d\'un groupement serré sont « à vérifier »')
        verifier(max(plus_proche(e['impacts'], q) for q in v['seuls']) < 1.2 and len(e['impacts']) == len(dedans) + 3, f'les trois trous seuls gardent chacun leur impact, rien d\'autre n\'est proposé : {len(e["impacts"])} impacts')
        bilans.append(f'taille {nom} : {len(dedans)} impacts pour les 7 balles du groupement, {len(e["impacts"])} pour 10 coups')
    p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300)
    preuve = s.capture('F76_photo_groupement_serre')
    # Le tireur annonce ses 10 coups : l'appli dit combien il en manque, sans l'envoyer chercher hors du carton seulement.
    n = len(etat_photo(s)['impacts'])
    p.fill('#photo-coups', '10'); p.wait_for_timeout(300)
    texte = p.inner_text('#photo-ecart')
    verifier(('Le compte y est' in texte) if n == 10 else (f'il en manque {10 - n}' in texte and ('entouré en vert' in texte or 'dans le même trou' in texte)), f'10 coups annoncés, {n} impacts : « {texte} »')
    s.sans_erreur(); s.fermer()
    # Amas seul sur le carton, aucune arme indiquée : la taille d'un trou se lit sur l'amas lui-même.
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    verifier(not donner_photo_question(s, ph['dossier'] / 'amasseul.png'), 'aucune question attendue')
    verifier(p.input_value('#photo-calibre') == '0', f'sans arme, la taille des trous doit être « non indiquée » : {p.input_value("#photo-calibre")}')
    e = etat_photo(s); trous = ph['verite']['amasseul']['impacts']
    verifier(len(e['impacts']) == 3 and max(plus_proche(e['impacts'], q) for q in trous) < 1.5, f'trois trous en ligne, seuls, sans taille : {len(e["impacts"])} impacts')
    s.sans_erreur(); s.fermer()
    # Groupement seul sur le carton, aucune arme indiquée (second contrôle, S2-1) : rien ne dit la taille d'un trou. Jamais un seul
    # impact donné pour sûr : tout est « à vérifier », et l'écran demande la taille des trous.
    seuls = []
    for fichier, balles, mini, maxi in (('rosaceseule.png', 7, 7, 15), ('carreseul.png', 4, 1, 8)):
        s = Session(nav); p = s.ouvrir(); s.choisir('c50')
        verifier(not donner_photo_question(s, ph['dossier'] / fichier), 'aucune question attendue')
        e = etat_photo(s); n = len(e['impacts']); resume = p.inner_text('#photo-resume')
        verifier(mini <= n <= maxi, f'{fichier}, {balles} balles seules sur le carton, sans taille : {n} impacts (attendu : {mini} à {maxi})')
        verifier(all(m['doute'] for m in e['impacts']), f'{fichier} : sans aucune taille connue, tout impact doit être « à vérifier »')
        verifier('à vérifier' in resume and 'Indique la taille des trous' in resume, f'{fichier} : l\'écran doit demander la taille des trous : « {resume} »')
        if fichier == 'rosaceseule.png':   # une fois la taille indiquée, le compte se resserre
            p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300); avec = len(etat_photo(s)['impacts'])
            verifier(5 <= avec <= 8, f'la même rosace, « 9 mm » indiqué : {avec} impacts pour 7 balles')
            seuls.append(f'rosace de 7 balles seule : {n} impacts à vérifier sans taille, {avec} avec « 9 mm »')
        else:
            seuls.append(f'4 plombs en carré serré, seuls : {n} impact(s) à vérifier, taille demandée')
        s.sans_erreur(); s.fermer()
    return ' ; '.join(bilans) + ' ; trois trous en ligne seuls sur le carton, sans taille : 3 impacts ; ' + ' ; '.join(seuls), preuve


@essai('F72', 'Photo, fond perforé vu à travers les trous', 'Des trous dont le noir est criblé de points de la teinte de l\'encre (fond perforé derrière le carton) sont proposés un par un')
def f72(nav):
    ph = photos(); v = ph['verite']['pois']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    verifier(not donner_photo_question(s, ph['dossier'] / 'pois.png'), 'aucune question attendue')
    p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300)
    e = etat_photo(s); trous = v['impacts']
    verifier(len(e['impacts']) == len(trous), f'{len(e["impacts"])} impacts proposés pour {len(trous)} trous à pois')
    ecarts = [plus_proche(e['impacts'], q) for q in trous]
    verifier(max(ecarts) < 1.5, f'écart maximal {max(ecarts):.2f} mm')
    preuve = s.capture('F72_photo_fond_perfore')
    s.sans_erreur(); s.fermer()
    return f'{len(trous)} trous à pois : {len(e["impacts"])} impacts proposés, écart maximal {max(ecarts):.2f} mm', preuve


@essai('F73', 'Photo, fond clair : une ombre au bord du trou n\'est pas un noyau', 'Des trous qui laissent voir du clair, bordés d\'un croissant d\'ombre : l\'impact est posé sur le trou, pas sur l\'ombre, et le carton n\'est pas pris pour un carton à fond sombre')
def f73(nav):
    ph = photos(); v = ph['verite']['ourles']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    verifier(not donner_photo_question(s, ph['dossier'] / 'ourles.png'), 'aucune question attendue')
    p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300)
    e = etat_photo(s); centres = v['centres']
    verifier(e['analyse'] and not e['analyse']['fondSombre'] and e['analyse']['noyaux'] == 0, f'le carton ne doit pas être pris pour un carton à fond sombre : {e["analyse"]}')
    verifier(len(e['impacts']) == len(centres), f'{len(e["impacts"])} impacts proposés pour {len(centres)} trous')
    ecarts = [plus_proche(e['impacts'], q) for q in centres]
    verifier(max(ecarts) < 2.5, f'un impact est posé à {max(ecarts):.1f} mm du centre de son trou (sur l\'ombre ?)')
    preuve = s.capture('F73_photo_ombre_au_bord')
    s.sans_erreur(); s.fermer()
    return f'{len(centres)} trous clairs bordés d\'ombre : {len(e["impacts"])} impacts, écart maximal au centre {max(ecarts):.2f} mm ; carton non pris pour un fond sombre', preuve


@essai('F74', 'Choix de la cible : carabine 100 m à la place de la 300 m', 'La liste propose la carabine 100 m (C200 à 50 %, le carton du règlement TAR à 100 m) et plus la carabine 300 m ; ses impacts sont placés et notés sur ses propres zones, la distance proposée est 100 m ; elle n\'est pas confondue avec la C50, qui a le même rond noir ; qui avait la carabine 300 m pour cible la garde, la voit dans la liste et relit ses séries')
def f74(nav):
    ph = photos(); d = ph['dossier']; v = ph['verite']['c200moitie']
    modele = next(c for c in CATALOGUE if c['id'] == 'c200-50')
    s = Session(nav); p = s.ouvrir()
    if not p.query_selector('[data-cible]'):
        p.evaluate("location.hash = '#/cible'")
    p.wait_for_selector('[data-cible="c200-50"]')
    liste = p.eval_on_selector_all('[data-cible]', 'l => l.map((b) => b.dataset.cible)')
    verifier(liste == ['carabine-10m', 'pistolet-10m', 'c50', 'pistolet-vitesse-25m', 'carabine-50m', 'c200-50'], f'cibles proposées : {liste}')
    titre = p.inner_text('[data-cible="c200-50"] .titre')
    verifier('Carabine 100 m' in titre and 'C200' in titre, f'nom de la ligne : « {titre} »')
    preuve = s.capture('F74_choix_carabine_100m', pleine=True)
    s.choisir('c200-50')
    verifier(s.etat()['cible'] == 'c200-50' and 'Carabine 100 m' in p.inner_text('main'), f'cible du tireur : {s.etat()["cible"]}')
    # Sa propre photo : aucune question, chaque trou à sa place sur les zones de 40 mm, score compté sur ces zones.
    verifier(not donner_photo_question(s, d / 'c200moitie.png'), 'carabine 100 m choisie, photo d\'une C200 à 50 % : aucune question ne doit être posée')
    p.select_option('#photo-calibre', '7.8'); p.wait_for_timeout(300)
    e = etat_photo(s); trous = v['impacts']
    ecarts = [plus_proche(e['impacts'], q) for q in trous]
    verifier(len(e['impacts']) == len(trous) and max(ecarts) < 1.5, f'{len(e["impacts"])} impacts pour {len(trous)} trous, écart maximal {max(ecarts):.2f} mm')
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    total, _ = score_attendu([{'xMm': q['x'], 'yMm': q['y']} for q in trous], modele, 7.8)
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance')
    verifier(p.input_value('#arme-distance') == '100', f'distance proposée : {p.input_value("#arme-distance")} (100 m attendus pour la carabine 100 m)')
    p.select_option('#arme-calibre', '7.8'); p.tap('[data-action="garder"]'); p.wait_for_selector('#val-score')
    lu = p.inner_text('#val-score').strip()
    verifier(re.match(r'\d+', lu) and re.match(r'\d+', lu).group(0) == str(total), f'score affiché « {lu} », attendu {total} sur les zones de la C200 à 50 %')
    s.sans_erreur(); s.fermer()
    # Même rond noir de 200 mm que la C50 : les anneaux les départagent, dans les deux sens.
    for choisie, photo, attendue in (('c50', 'c200moitie.png', 'c200-50'), ('c200-50', 'double.png', 'c50')):
        s = Session(nav); p = s.ouvrir(); s.choisir(choisie)
        pose = donner_photo_question(s, d / photo)
        verifier(pose and etat_photo(s)['autre'] == attendue, f'{choisie} choisie, photo {photo} : {etat_photo(s)["autre"]} proposée, {attendue} attendue')
        s.sans_erreur(); s.fermer()
    # Tir en direct (essai sans caméra) sur la carabine 100 m : la cible est trouvée, trois coups comptés.
    s = Session(nav); p = s.ouvrir(); s.choisir('c200-50')
    s.essai_pret(); s.tirer(3); s.terminer()
    verifier(p.inner_text('#val-impacts').strip() == '3', f'tir en direct sur la carabine 100 m : {p.inner_text("#val-impacts")} impacts pour 3 coups')
    s.sans_erreur(); s.fermer()
    # Le tireur qui avait la carabine 300 m pour cible avant la mise à jour : il la garde, la voit cochée, tire, relit sa série.
    s = Session(nav); p = s.ouvrir(); choisir_ancienne(s, 'carabine-300m')
    verifier('Carabine 300 m' in p.inner_text('main'), 'l\'accueil doit nommer la cible gardée')
    s.essai_pret(); s.tirer(3); s.terminer()
    verifier(p.inner_text('#val-impacts').strip() == '3', 'série de 3 coups sur la carabine 300 m')
    toucher_onglet(p, 'progression'); p.wait_for_selector('[data-serie]'); p.tap('[data-serie]'); p.wait_for_selector('#val-impacts')
    verifier('Carabine 300 m' in p.inner_text('main'), 'la série gardée doit nommer sa cible')
    p.evaluate("location.hash = '#/cible'"); p.wait_for_selector('[data-cible="carabine-300m"]')
    liste = p.eval_on_selector_all('[data-cible]', 'l => l.map((b) => b.dataset.cible)')
    verifier(liste.count('carabine-300m') == 1 and 'c200-50' in liste and p.get_attribute('[data-cible="carabine-300m"]', 'aria-pressed') == 'true', f'la cible gardée doit rester dans la liste, cochée : {liste}')
    p.tap('[data-cible="c200-50"]'); p.wait_for_selector('#btn-changer-cible')
    p.evaluate("location.hash = '#/cible'"); p.wait_for_selector('[data-cible="c200-50"]')
    verifier(not p.query_selector('[data-cible="carabine-300m"]'), 'une fois quittée, la carabine 300 m ne doit plus être proposée')
    toucher_onglet(p, 'progression'); p.wait_for_selector('[data-serie]'); p.tap('[data-serie]'); p.wait_for_selector('#val-impacts')
    verifier('Carabine 300 m' in p.inner_text('main'), 'après le changement de cible, la série gardée sur la carabine 300 m doit rester lisible')
    s.sans_erreur(); s.fermer()
    return f'liste : carabine-10m, pistolet-10m, c50, pistolet-vitesse-25m, carabine-50m, c200-50 ; carabine 100 m (C200 à 50 %) : {len(trous)} trous placés à {max(ecarts):.2f} mm près, score {total} sur ses zones, distance proposée 100 m, tir en direct compté ; C50 et C200 à 50 % départagées dans les deux sens ; carabine 300 m gardée par qui l\'avait : cochée dans la liste, série de 3 coups relue, retirée de la liste une fois quittée', preuve


@essai('F75', 'Choix de la cible : où sont les gongs', 'La page des cibles dit que les gongs du TAR se comptent dans le Minuteur et y mène d\'un toucher ; le Minuteur propose bien les épreuves sur gongs')
def f75(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    p.evaluate("location.hash = '#/cible'"); p.wait_for_selector('#cible-gongs')
    texte = p.inner_text('#cible-gongs')
    verifier('gongs' in texte and 'Minuteur' in texte and 'prochaine version' not in texte, f'phrase sur les gongs : « {texte} »')
    b = p.eval_on_selector('#btn-cible-minuteur', 'e => { const r = e.getBoundingClientRect(); return [r.width, r.height, e.textContent.trim()]; }')
    verifier(b[1] >= 44 and b[2] == 'Ouvrir le Minuteur', f'bouton : {b}')
    preuve = s.capture('F75_cibles_gongs', pleine=True)
    p.tap('#btn-cible-minuteur')
    p.wait_for_function("window.tir.etat().route === '#/minuteur' && (document.querySelector('main h1') || {}).textContent === 'Minuteur'")
    p.wait_for_selector('#liste-epreuves [data-epreuve="830"]')
    epreuves = p.eval_on_selector_all('#liste-epreuves [data-epreuve]', 'l => l.map((b) => b.dataset.epreuve)')
    verifier('830' in epreuves and '832' in epreuves, f'épreuves proposées : {epreuves}')
    p.tap('[data-epreuve="830"]'); p.wait_for_selector('[role="dialog"]')
    fiche = p.inner_text('[role="dialog"]')
    verifier('gong' in fiche.lower(), f'la fiche de l\'épreuve 830 doit parler des gongs : « {fiche[:200]} »')
    verifier(s.etat()['cible'] == 'c50', 'aller au Minuteur ne doit pas changer la cible')
    s.sans_erreur(); s.fermer()
    return f'« {texte} » ; le bouton « Ouvrir le Minuteur » y mène ; épreuves proposées : {", ".join(epreuves)} ; la fiche de la 830 annonce ses gongs', preuve



# --- Progression (jalon 5) --------------------------------------------------------------------------------------------------
# Les séries datées sont écrites par la fonction d'enregistrement de l'appli elle-même (js/base.js), avec des impacts fabriqués
# ici. Groupements, scores, moyennes par séance, tendance et records sont recalculés ici, sans le code de l'appli.

ARME_A = {'id': 'essai-arme-a', 'nom': 'Carabine A', 'clicValeur': 0.25, 'clicUnite': 'moa', 'distanceM': 25, 'calibreMm': 5.6, 'munition_id': None}
ARME_B = {'id': 'essai-arme-b', 'nom': 'Pistolet B', 'clicValeur': 0.25, 'clicUnite': 'moa', 'distanceM': 25, 'calibreMm': 9, 'munition_id': None}
JOURS_FR = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
MOIS_COURTS = ['janv', 'févr', 'mars', 'avr', 'mai', 'juin', 'juil', 'août', 'sept', 'oct', 'nov', 'déc']


def serie_voulue(ilya, n=10, groupement=80.0, heure=10, minute=0, cible_id='c50', arme=ARME_A, simule=False, centre=(0.0, 0.0)):
    """Une série de n impacts dont le plus grand écart vaut « groupement » mm, tirée il y a « ilya » jours, à l'heure locale donnée."""
    alea = random.Random(ilya * 1009 + heure * 61 + minute * 7 + n)
    pts = [(alea.uniform(-1, 1), alea.uniform(-1, 1)) for _ in range(n)]
    if n >= 2:
        d = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a in pts for b in pts)
        pts = [(x * groupement / d, y * groupement / d) for x, y in pts]
    mx, my = sum(x for x, _ in pts) / n, sum(y for _, y in pts) / n
    modele = cible(cible_id)
    calibre = arme['calibreMm'] if arme else 0
    impacts = [{'xMm': x - mx + centre[0], 'yMm': y - my + centre[1], 't': None, 'origine': 'detecte'} for x, y in pts]
    for m in impacts:
        m['points'] = score_attendu([m], modele, calibre)[0]
    b = bilan_attendu(impacts)
    total = score_attendu(impacts, modele, calibre)[0]
    serie = {'arme': dict(arme) if arme else None, 'mode': 'direct', 'simule': simule, 'cible_id': cible_id, 'photo': None, 'photo_demi_mm': None, 'calibre_photo_mm': None,
             'distance_m': arme['distanceM'] if arme else None, 'echelle_mm_px': 0.8, 'centre_x': 250, 'centre_y': 230, 'reperage': 'auto',
             'dispersion_mm': b['groupement'] if n >= 2 else None, 'biais_x_mm': b['droite'], 'biais_y_mm': b['haut'], 'score_total': total}
    return {'ilya': ilya, 'heure': heure, 'minute': minute, 'n': n, 'groupement': b['groupement'], 'score': total, 'serie': serie, 'impacts': impacts}


SEMER = """async (liste) => {
  const base = await import(new URL('js/base.js', location.href).href);   // le module déjà chargé par l'appli : même base ouverte
  const ids = [];
  for (const x of liste) {
    const t = new Date(), d = new Date(t.getFullYear(), t.getMonth(), t.getDate() - x.ilya, x.heure, x.minute, 0);
    ids.push(await base.enregistrerSerie({ ...x.serie, debut_le: d.toISOString(), fin_le: d.toISOString() }, x.impacts, x.suite || {}));
  }
  return ids;
}"""


def semer(s, liste):
    ids = s.page.evaluate(SEMER, [{k: x.get(k) for k in ('ilya', 'heure', 'minute', 'serie', 'impacts', 'suite')} for x in liste])
    for x, i in zip(liste, ids):
        x['id'] = i
    return liste


def jour_du_telephone(p):
    return datetime.date.fromisoformat(p.evaluate("new Date().toLocaleDateString('sv-SE')"))


def ouvrir_progression(s):
    p = s.page
    if s.etat()['route'] == '#/progression':
        toucher_onglet(p, 'tir')
    toucher_onglet(p, 'progression'); p.wait_for_selector('#evolution, main .vide')
    return s.etat()['progression']


def mois_avant(jour, mois):
    """Le même quantième « mois » mois plus tôt, ramené au dernier jour du mois s'il n'existe pas (31 décembre : 30 novembre)."""
    rang = jour.year * 12 + jour.month - 1 - mois
    annee, m = divmod(rang, 12)
    dernier = (datetime.date(annee + (m == 11), (m + 1) % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return datetime.date(annee, m + 1, min(jour.day, dernier))


def seuil_pente(n):
    """Seuil du test de Student à 5 % des deux côtés, pour n séances, pris dans scipy (l'appli a sa propre table)."""
    import scipy.stats
    return float(scipy.stats.t.ppf(0.975, n - 2))


def progression_attendue(liste, jour0, cible_id='c50', arme_id=None, mois=None):
    """Recalcul indépendant de ce que l'écran doit montrer : séances (du plus ancien au plus récent), tendances, records.
    mois : la vue (1 ou 3 mois de calendrier, aujourd'hui compris, sans borne de fin) ; None : tout."""
    vraies = [x for x in liste if not x['serie']['simule'] and x['serie']['cible_id'] == cible_id and (arme_id is None or (x['serie']['arme'] or {}).get('id') == arme_id)]
    du = mois_avant(jour0, mois) if mois else None
    par_jour = {}
    for x in vraies:
        if du is None or jour0 - datetime.timedelta(days=x['ilya']) >= du:
            par_jour.setdefault(x['ilya'], []).append(x)
    seances = []
    for ilya in sorted(par_jour, reverse=True):
        du_jour = par_jour[ilya]
        groupes = [x['groupement'] for x in du_jour if x['n'] >= 3]
        coups = sum(x['n'] for x in du_jour)
        seances.append({'ilya': ilya, 'jour': (jour0 - datetime.timedelta(days=ilya)).isoformat(), 'series': len(du_jour), 'impacts': coups,
                        'groupementMm': sum(groupes) / len(groupes) if groupes else None, 'pointsParCoup': sum(x['score'] for x in du_jour) / coups})

    def tendance(cle, mieux_en_bas):
        pts = [(-q['ilya'], q[cle]) for q in seances if q[cle] is not None]
        if len(pts) < 3:
            return None
        xs, ys, n = [x for x, _ in pts], [y for _, y in pts], len(pts)
        pente, origine = statistics.linear_regression(xs, ys)
        debut, fin, moyenne = origine + pente * xs[0], origine + pente * xs[-1], sum(ys) / n
        # Une pente n'est une tendance que si elle se détache des écarts d'une séance à l'autre (test de Student à 5 %).
        residus = sum((y - origine - pente * x) ** 2 for x, y in pts)
        erreur = math.sqrt(residus / (n - 2) / sum((x - sum(xs) / n) ** 2 for x in xs))
        nette = pente != 0 and abs(pente) >= seuil_pente(n) * erreur
        if moyenne == 0:
            sens = 'stable'
        elif nette and abs(fin - debut) >= 0.05 * abs(moyenne):
            sens = 'mieux' if (fin < debut) == mieux_en_bas else 'moins-bien'
        else:
            sens = 'stable' if statistics.pstdev(ys) < 0.05 * abs(moyenne) else 'variable'
        return {'debut': debut, 'fin': fin, 'moyenne': moyenne, 'sens': sens, 'nette': nette, 'x0': xs[0], 'x1': xs[-1]}

    longues = sorted((x for x in vraies if x['n'] >= 5), key=lambda x: (-x['ilya'], x['heure'], x['minute']))   # de la plus ancienne à la plus récente
    return {'seances': seances, 'groupement': tendance('groupementMm', True), 'points': tendance('pointsParCoup', False),
            'record_groupement': min(longues, key=lambda x: x['groupement']) if longues else None,      # à égalité, la plus ancienne
            'record_points': max(longues, key=lambda x: x['score'] / x['n']) if longues else None}


def proche(a, b, tolerance=1e-6):
    return (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= tolerance)


def memes_seances(vues, attendues):
    return len(vues) == len(attendues) and all(v['jour'] == a['jour'] and v['series'] == a['series'] and v['impacts'] == a['impacts']
                                               and proche(v['groupementMm'], a['groupementMm']) and proche(v['pointsParCoup'], a['pointsParCoup']) for v, a in zip(vues, attendues))


def resume_seances(liste):
    return [(q['jour'], q['series'], q['impacts'], None if q['groupementMm'] is None else round(q['groupementMm'], 2), None if q['pointsParCoup'] is None else round(q['pointsParCoup'], 3)) for q in liste]


def date_courte(jour, annee=True):
    """« 31 déc. 2026 » ou « 1er janv. 2027 », comme l'appli l'écrit : on compare le jour, le début du mois et l'année."""
    return ('1er' if jour.day == 1 else str(jour.day), MOIS_COURTS[jour.month - 1][:3], str(jour.year) if annee else '')


def porte_date(texte, jour, annee=True):
    j, m, a = date_courte(jour, annee)
    return re.search(rf'(?<!\d){j} {m}', texte) is not None and a in texte


def jeu_progression():
    """Huit séances sur la C50 (groupement qui se resserre, points qui montent), un tir simulé, une autre cible, une seconde arme."""
    return [
        serie_voulue(40, groupement=96, centre=(40, 20)),
        serie_voulue(33, groupement=88, centre=(36, 16)), serie_voulue(33, n=5, groupement=92, heure=11, centre=(36, 16)),
        serie_voulue(26, groupement=90, centre=(34, 14)),
        serie_voulue(20, groupement=84, centre=(28, 12), arme=ARME_B),
        serie_voulue(19, groupement=75, centre=(24, 10)),
        serie_voulue(12, groupement=79, centre=(22, 8)),
        serie_voulue(5, groupement=66, centre=(14, 6)), serie_voulue(5, n=2, groupement=12, heure=11, centre=(14, 6)),   # 2 impacts : hors du groupement moyen
        serie_voulue(0, groupement=62, centre=(6, 2)),
        serie_voulue(2, groupement=20, simule=True),                                  # tir simulé : ne compte nulle part
        serie_voulue(3, groupement=35, cible_id='pistolet-10m', arme=ARME_B, centre=(4, 3)),   # autre cible
    ]


def session_progression(nav, liste=None, cible_id='c50', **options):
    s = Session(nav, **options); p = s.ouvrir(); s.choisir(cible_id)
    liste = semer(s, jeu_progression() if liste is None else liste)
    return s, p, liste, jour_du_telephone(p)


def points_dessines(p, nom):
    """Les points d'une courbe, tels qu'ils sont posés à l'écran : rang de la séance, place en largeur et en hauteur (en %)."""
    return p.eval_on_selector_all(f'#courbe-{nom} .point', "els => els.map(e => ({ i: Number(e.dataset.i), x: parseFloat(e.style.left), y: parseFloat(e.style.top), choisi: e.classList.contains('choisi') }))")


def toucher_courbe(p, nom, pour_cent):
    p.wait_for_function("!document.querySelector('.sourd')")   # comme un tireur qui lit avant de toucher (voir attendre_toucher)
    b = p.eval_on_selector(f'#courbe-{nom} .trace-courbe', "e => { e.scrollIntoView({ block: 'center' }); const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }")
    p.touchscreen.tap(b[0] + b[2] * pour_cent / 100, b[1] + b[3] / 2); p.wait_for_timeout(120)


@essai('F77', 'Progression : seuls les vrais tirs comptent', 'Sans série, l\'écran dit qu\'il se remplira tout seul ; un tir simulé reste dans l\'historique mais n\'ouvre aucune courbe ; une vraie série (d\'après une photo) devient la première séance, avec les valeurs du résultat')
def f77(nav):
    ph = photos()
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    e = ouvrir_progression(s)
    verifier(e['series'] == 0 and 'Aucune série' in p.inner_text('main') and not p.query_selector('main button') and not p.query_selector('#evolution'), f'écran vide attendu, sans bouton : {e}')
    toucher_onglet(p, 'tir'); s.essai_pret(); s.tirer(3); s.terminer()
    e = ouvrir_progression(s)
    vide = p.inner_text('#evo-vide')
    verifier('simulés ne comptent pas' in vide and not p.query_selector('.courbe') and not p.query_selector('#evo-records') and e['cibles'] == [] and e['seances'] == [], f'un tir simulé ne doit ouvrir aucune courbe : « {vide} », {e}')
    verifier(len(p.query_selector_all('#liste-series [data-serie]')) == 1 and 'Tir simulé' in p.inner_text('#liste-series') and len(p.query_selector_all('#liste-series [data-jour]')) == 1, 'le tir simulé doit rester dans l\'historique, sous son jour')
    # Une vraie série : la photo d'une cible tirée, analysée et validée par l'appli.
    toucher_onglet(p, 'tir'); p.tap('#btn-photo'); p.wait_for_selector('#btn-photo-choisir')
    donner_photo(s, ph['dossier'] / 'biais.png')
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    groupement_resultat = nombre(p.inner_text('#val-groupement'))
    vraie = next(x for x in lire_fiches(s, 'series') if not x['simule'])
    verifier(vraie['nb_impacts'] >= 3 and vraie['dispersion_mm'] > 0, f'série d\'après photo : {vraie["nb_impacts"]} impacts')
    e = ouvrir_progression(s)
    une = p.inner_text('#evo-une')
    jour0 = jour_du_telephone(p)
    points = vraie['score_total'] / vraie['nb_impacts'] if vraie['score_total'] is not None else None
    verifier(len(e['seances']) == 1 and e['seances'][0]['jour'] == jour0.isoformat() and e['seances'][0]['series'] == 1 and e['seances'][0]['impacts'] == vraie['nb_impacts']
             and proche(e['seances'][0]['groupementMm'], vraie['dispersion_mm']) and proche(e['seances'][0]['pointsParCoup'], points), f'première séance : {e["seances"]}')
    verifier('Une séance pour l\'instant' in une and 'La courbe apparaît à la deuxième séance' in une and porte_date(une, jour0) and not p.query_selector('.courbe'), f'une seule séance : « {une} »')
    lu = nombre(une.split('groupement moyen de')[1])
    verifier(lu == groupement_resultat, f'groupement de la séance {lu} mm, résultat de la série {groupement_resultat} mm')
    if points is not None:
        verifier(abs(nombre(une.split(' mm, ')[1]) - points) <= 0.051, f'points par coup : « {une} », {points:.2f} attendus')
    verifier('C50' in p.inner_text('#evo-cible-seule') and not p.query_selector('#evo-cible') and not p.query_selector('#evo-arme'), 'une seule cible, une seule arme : aucun choix à proposer')
    titre = p.inner_text('#liste-series [data-jour] h3')
    verifier(len(p.query_selector_all('#liste-series [data-jour]')) == 1 and f'2 séries · {3 + vraie["nb_impacts"]} impacts' in titre, f'historique du jour : « {titre} »')
    regles = p.inner_text('#evo-regles')
    verifier('simulés ne comptent pas' in regles and '3 impacts' in regles and 'même nombre de coups' in regles, f'règles affichées : « {regles} »')
    preuve = s.capture('F77_progression_une_seance')
    s.sans_erreur(); s.fermer()
    return f'sans série : écran vide, sans bouton ; tir simulé de 3 impacts : gardé dans l\'historique, aucune courbe (« {vide[:44]}… ») ; série d\'après photo de {vraie["nb_impacts"]} impacts : première séance, groupement {lu:g} mm comme au résultat', preuve


@essai('F78', 'Progression : deux courbes et leur tendance', 'Huit séances : chaque point est à sa date et à sa valeur (moyenne du jour recalculée ici), l\'échelle encadre les valeurs, la droite de tendance et sa phrase suivent le recalcul ; tir simulé, autre cible et série de 2 impacts restent hors du groupement')
def f78(nav):
    s, p, liste, jour0 = session_progression(nav)
    e = ouvrir_progression(s)
    A = progression_attendue(liste, jour0)
    verifier(memes_seances(e['seances'], A['seances']), f'séances : {resume_seances(e["seances"])}, attendu {resume_seances(A["seances"])}')
    verifier(e['cible'] == 'c50' and e['periode'] == 'tout' and e['arme'] is None and set(e['cibles']) == {'c50', 'pistolet-10m'}, f'filtres de départ : {e["cible"]}, {e["periode"]}, {e["arme"]}, {e["cibles"]}')
    etendue = A['seances'][0]['ilya'] - A['seances'][-1]['ilya']
    constats = []
    for nom, cle, unite in (('groupement', 'groupementMm', 'mm'), ('points', 'pointsParCoup', 'par coup')):
        T = A[nom]
        valeurs = [q[cle] for q in A['seances']]
        verifier(T is not None and e['tendances'][nom] and proche(e['tendances'][nom]['debut'], T['debut']) and proche(e['tendances'][nom]['fin'], T['fin']) and e['tendances'][nom]['sens'] == T['sens'] == 'mieux',
                 f'{nom} : tendance {e["tendances"][nom]}, attendu de {T["debut"]:.3f} à {T["fin"]:.3f} ({T["sens"]})')
        traits = [nombre(t) for t in p.eval_on_selector_all(f'#courbe-{nom} .echelle span:not(.gabarit)', 'els => els.map(e => e.textContent)')]
        bas, haut = min(traits), max(traits)
        pas = sorted(set(round(b - a, 9) for a, b in zip(sorted(traits), sorted(traits)[1:])))
        rond = pas[0] / 10 ** math.floor(math.log10(pas[0]))
        verifier(len(pas) == 1 and min(abs(rond - r) for r in (1, 2, 5)) < 1e-6 and 3 <= len(traits) <= 7, f'{nom} : graduations {traits}')
        verifier(bas <= min(valeurs + [T['debut'], T['fin']]) + 1e-9 and haut >= max(valeurs + [T['debut'], T['fin']]) - 1e-9 and bas >= 0 and (nom != 'points' or haut <= 10), f'{nom} : l\'échelle {bas} à {haut} n\'encadre pas les valeurs {min(valeurs):.2f} à {max(valeurs):.2f}')
        pts = points_dessines(p, nom)
        verifier(len(pts) == len(valeurs), f'{nom} : {len(pts)} points pour {len(valeurs)} séances')
        for q, v, pt in zip(A['seances'], valeurs, pts):
            x, y = 100 * (A['seances'][0]['ilya'] - q['ilya']) / etendue, 100 * (haut - v) / (haut - bas)
            verifier(abs(pt['x'] - x) < 0.02 and abs(pt['y'] - y) < 0.02, f'{nom}, séance du {q["jour"]} : point à ({pt["x"]}, {pt["y"]}) %, attendu ({x:.2f}, {y:.2f}) %')
        trait = [tuple(float(v) for v in c.split(',')) for c in p.get_attribute(f'#courbe-{nom} polyline.trait', 'points').split()]
        verifier(len(trait) == len(pts) and all(abs(a[0] - b['x']) < 0.02 and abs(a[1] - b['y']) < 0.02 for a, b in zip(trait, pts)), f'{nom} : la ligne ne passe pas par les points')
        d = p.eval_on_selector(f'#courbe-{nom} line.tendance', "e => ['x1', 'y1', 'x2', 'y2'].map(k => parseFloat(e.getAttribute(k)))")
        verifier(abs(d[0]) < 0.02 and abs(d[2] - 100) < 0.02 and abs(d[1] - 100 * (haut - T['debut']) / (haut - bas)) < 0.02 and abs(d[3] - 100 * (haut - T['fin']) / (haut - bas)) < 0.02, f'{nom} : droite de tendance {d}')
        phrase = p.inner_text(f'#courbe-{nom}-phrase')
        lus = [nombre(m) for m in re.findall(r'passe de ([\d,\s]+) à ([\d,\s]+)', phrase)[0]]
        tolerance = 0.51 if nom == 'groupement' else 0.051
        verifier(abs(lus[0] - T['debut']) <= tolerance and abs(lus[1] - T['fin']) <= tolerance and f'sur ces {len(valeurs)} séances' in phrase and unite in phrase, f'{nom} : « {phrase} », tendance recalculée de {T["debut"]:.2f} à {T["fin"]:.2f}')
        verifier(('se resserre' if nom == 'groupement' else 'montent') in phrase, f'{nom} : le sens n\'est pas dit : « {phrase} »')
        legende = p.inner_text(f'#courbe-{nom} .legende')
        verifier('Chaque séance' in legende and 'Tendance' in legende and 'Niveau moyen' not in legende and e['tendances'][nom]['nette'] is True and T['nette'], f'{nom} : légende « {legende} », tendance nette : {e["tendances"][nom]["nette"]}')
        fin = nombre(p.inner_text(f'#courbe-{nom} .valeur-fin'))
        verifier(abs(fin - valeurs[-1]) <= tolerance, f'{nom} : dernière valeur écrite {fin}, attendu {valeurs[-1]:.2f}')
        dates = p.eval_on_selector_all(f'#courbe-{nom} .dates span', 'els => els.map(e => e.textContent)')
        premier, dernier = jour0 - datetime.timedelta(days=A['seances'][0]['ilya']), jour0 - datetime.timedelta(days=A['seances'][-1]['ilya'])
        verifier(len(dates) == 2 and porte_date(dates[0], premier, False) and porte_date(dates[1], dernier, False), f'{nom} : dates sous la courbe {dates}')
        nom_lu = p.get_attribute(f'#courbe-{nom} .trace-courbe', 'aria-label')
        verifier(p.get_attribute(f'#courbe-{nom} .trace-courbe', 'role') == 'group' and f'{len(valeurs)} séances' in nom_lu and 'Flèches' in nom_lu and '..' not in nom_lu and re.search(r', du \d+(er)? [^\s\d.]+\.?( \d{4})? au \d+(er)? [^\s\d.]+(\.? \d{4})?\. Flèches', nom_lu), f'{nom} : nom lu par un lecteur d\'écran « {nom_lu} »')
        constats.append(f'{nom} : {len(pts)} points, échelle {bas:g} à {haut:g}, tendance de {lus[0]:g} à {lus[1]:g}')
    # La séance du jour J−5 a une série de 10 impacts (66 mm) et une de 2 impacts (12 mm) : son groupement moyen ne tient compte que de la première.
    j5 = next(q for q in e['seances'] if q['series'] == 2 and q['impacts'] == 12)
    verifier(abs(j5['groupementMm'] - 66) < 1e-6, f'la série de 2 impacts ne doit pas entrer dans le groupement moyen : {j5["groupementMm"]}')
    lecture = p.inner_text('#evo-lecture')
    der = A['seances'][-1]
    verifier(e['choisie'] == der['jour'] and porte_date(lecture, jour0) and 'groupement moyen' in lecture and '1 série, 10 impacts' in lecture and abs(nombre(lecture.split('groupement moyen')[1]) - der['groupementMm']) <= 0.51, f'lecture de départ : « {lecture} »')
    verifier(p.get_attribute('#evo-lecture', 'role') == 'status' and not re.search(r'NaN|undefined|null|Infinity', p.inner_text('#evolution')) and not p.query_selector('#evolution [style*="NaN"]'), 'texte ou tracé illisible dans le bloc « Évolution »')
    p.evaluate("document.querySelector('#evolution').scrollIntoView({ block: 'start' })")
    preuve = s.capture('F78_progression_courbes', pleine=True)
    s.sans_erreur(); s.fermer()
    return ' ; '.join(constats) + f' ; {len(A["seances"])} séances sur 12 séries semées (tir simulé, autre cible et série de 2 impacts hors du groupement) ; lecture de départ : « {lecture} »', preuve


@essai('F79', 'Progression : toucher une séance, clavier, records', 'Un toucher choisit la séance la plus proche en largeur, sur les deux courbes à la fois ; les flèches passent de l\'une à l\'autre ; « Voir cette séance » mène à son jour ; les records (5 impacts au moins, à égalité le plus ancien) ouvrent la bonne série')
def f79(nav):
    liste = jeu_progression()
    ancien = serie_voulue(45, n=5, groupement=62, centre=(40, 20))     # même groupement que le meilleur : le plus ancien garde le record
    ancien['serie']['dispersion_mm'] = ancien['groupement'] = next(x for x in liste if x['ilya'] == 0)['groupement']
    liste.append(ancien)
    s, p, liste, jour0 = session_progression(nav, liste)
    e = ouvrir_progression(s)
    A = progression_attendue(liste, jour0)
    verifier(memes_seances(e['seances'], A['seances']) and len(A['seances']) == 9, f'séances : {resume_seances(e["seances"])}')
    etendue = A['seances'][0]['ilya']

    def choisie(rang, quoi):
        q = A['seances'][rang]; e2 = s.etat()['progression']
        lecture = p.inner_text('#evo-lecture')
        verifier(e2['choisie'] == q['jour'], f'{quoi} : séance choisie {e2["choisie"]}, attendu {q["jour"]}')
        for nom in ('groupement', 'points'):
            marques = [pt['i'] for pt in points_dessines(p, nom) if pt['choisi']]
            curseur = p.eval_on_selector(f'#courbe-{nom} .curseur', 'e => e.hidden ? null : parseFloat(e.style.left)')
            verifier(marques == [rang] and curseur is not None and abs(curseur - 100 * (etendue - q['ilya']) / etendue) < 0.02, f'{quoi}, courbe {nom} : point marqué {marques}, repère à {curseur} %')
        verifier(porte_date(lecture, jour0 - datetime.timedelta(days=q['ilya'])) and abs(nombre(lecture.split('groupement moyen')[1]) - q['groupementMm']) <= 0.51
                 and f'{q["series"]} série' in lecture and f'{q["impacts"]} impacts' in lecture, f'{quoi} : lecture « {lecture} »')
        return lecture

    choisie(8, 'à l\'ouverture')
    x = lambda rang: 100 * (etendue - A['seances'][rang]['ilya']) / etendue
    toucher_courbe(p, 'groupement', x(3) + 0.8); choisie(3, 'toucher près de la 4e séance')
    # Entre deux séances voisines (J−20 et J−19) : la plus proche en largeur l'emporte, de chaque côté du milieu.
    milieu = (x(4) + x(5)) / 2
    toucher_courbe(p, 'points', milieu - 0.6); choisie(4, 'toucher juste avant le milieu de deux séances')
    toucher_courbe(p, 'points', milieu + 0.6); choisie(5, 'toucher juste après le milieu de deux séances')
    toucher_courbe(p, 'groupement', 0); choisie(0, 'toucher le bord gauche')
    # Clavier : la courbe se prend au clavier, les flèches passent d'une séance à l'autre.
    p.focus('#courbe-points .trace-courbe')
    p.keyboard.press('ArrowRight'); choisie(1, 'flèche droite')
    p.keyboard.press('End'); choisie(8, 'touche Fin')
    p.keyboard.press('ArrowRight'); choisie(8, 'flèche droite sur la dernière')
    p.keyboard.press('ArrowLeft'); p.keyboard.press('ArrowLeft'); lecture = choisie(6, 'deux flèches gauche')
    p.keyboard.press('Home'); choisie(0, 'touche Début')
    p.keyboard.press('ArrowLeft'); choisie(0, 'flèche gauche sur la première')
    contour = p.evaluate("getComputedStyle(document.activeElement).outlineStyle")
    verifier(p.evaluate("document.activeElement.dataset.courbe") == 'points' and contour != 'none', f'la courbe prise au clavier doit garder un contour visible : {contour}')
    # « Voir cette séance » : le titre du jour, plus bas, reçoit le clavier et vient à l'écran.
    toucher_courbe(p, 'groupement', x(1)); choisie(1, 'toucher la 2e séance')
    p.tap('#btn-evo-seance'); p.wait_for_timeout(250)
    q = A['seances'][1]
    vu = p.evaluate("(() => { const a = document.activeElement, r = a.getBoundingClientRect(), j = a.closest('[data-jour]'); return { id: a.id, haut: r.top, bas: r.bottom, ecran: innerHeight, texte: a.innerText.slice(0, 80), series: j ? j.querySelectorAll('[data-serie]').length : -1 }; })()")
    verifier(vu['id'] == f'jour-{q["jour"]}' and 0 <= vu['haut'] and vu['bas'] <= vu['ecran'] and vu['series'] == q['series'] and f'{q["series"]} série{"s" if q["series"] > 1 else ""} · {q["impacts"]} impacts' in vu['texte'], f'« Voir cette séance » : {vu}')
    # Records : séries d'au moins 5 impacts, toutes dates ; la série de 2 impacts (12 mm) et le tir simulé (20 mm) n'en sont pas.
    Rg, Rp = A['record_groupement'], A['record_points']
    verifier(Rg is ancien and e['records']['groupement']['id'] == Rg['id'] and e['records']['points']['id'] == Rp['id'], f'records : {e["records"]}, attendu groupement {Rg["id"]} (J−{Rg["ilya"]}), points {Rp["id"]} (J−{Rp["ilya"]})')
    lignes = p.eval_on_selector_all('#evo-records [data-record]', 'els => els.map(e => [e.dataset.record, e.innerText])')
    verifier(len(lignes) == 2 and lignes[0][0] == Rg['id'] and 'le plus serré' in lignes[0][1] and abs(nombre(lignes[0][1].split(':')[1]) - Rg['groupement']) <= 0.51 and porte_date(lignes[0][1], jour0 - datetime.timedelta(days=45)) and 'série de 5 impacts' in lignes[0][1], f'record de groupement : {lignes[0] if lignes else None}')
    verifier(lignes[1][0] == Rp['id'] and 'Meilleure série' in lignes[1][1] and abs(nombre(lignes[1][1].split(':')[1]) - Rp['score'] / Rp['n']) <= 0.051 and porte_date(lignes[1][1], jour0 - datetime.timedelta(days=Rp['ilya'])), f'record de points : {lignes[1]}')
    verifier('au moins 5 impacts' in p.inner_text('#evo-records') and 'toutes dates confondues' in p.inner_text('#evo-records'), 'la règle des records doit être écrite')
    preuve = s.capture('F79_progression_records')
    toucher_courbe(p, 'groupement', x(3)); choisie(3, 'toucher la 4e séance avant d\'ouvrir une série')
    p.tap(f'#evo-records [data-record="{Rp["id"]}"]'); p.wait_for_selector('#val-impacts')
    verifier(s.etat()['route'] == f'#/serie/{Rp["id"]}' and p.inner_text('#val-impacts') == str(Rp['n']) and abs(nombre(p.inner_text('#val-groupement')) - Rp['groupement']) <= 0.51 and str(Rp['score']) in p.inner_text('#val-score'),
             f'la série du record : {s.etat()["route"]}, {p.inner_text("#val-impacts")} impacts, groupement {p.inner_text("#val-groupement")}, score « {p.inner_text("#val-score")} » pour {Rp["score"]} attendus')
    # Retour arrière : la séance qu'on regardait est encore choisie. Une série de plus, et c'est de nouveau la dernière.
    p.go_back(); p.wait_for_selector('#evo-lecture'); p.wait_for_timeout(150)
    choisie(3, 'retour arrière depuis une série')
    semer(s, [serie_voulue(0, groupement=58, heure=15, centre=(6, 2))])
    e = ouvrir_progression(s)
    verifier(e['choisie'] == jour0.isoformat(), f'après une nouvelle série, la dernière séance doit être choisie : {e["choisie"]}')
    s.sans_erreur(); s.fermer()
    return f'toucher : séance la plus proche en largeur, marquée sur les deux courbes ; flèches, Début et Fin ; « Voir cette séance » mène au {q["jour"]} ; record de groupement {Rg["groupement"]:.0f} mm gardé par la série la plus ancienne (J−45, 5 impacts) ; record de points {Rp["score"] / Rp["n"]:.1f} : sa série s\'ouvre avec les mêmes valeurs ; lecture type : « {lecture} »', preuve


@essai('F80', 'Progression : période, cible, arme', 'Les filtres ne gardent que les séances voulues (recalcul ici), la courbe s\'étend sur la période, les records restent ceux de toutes les dates ; changer la cible montrée ne change pas la cible de tir ; les filtres tiennent tant que l\'appli reste ouverte')
def f80(nav):
    arme_c = dict(ARME_A, id='essai-arme-c', nom='Carabine C')
    liste = jeu_progression() + [serie_voulue(120, groupement=99, centre=(40, 20), arme=arme_c)]   # une séance d'il y a quatre mois, avec une troisième arme
    s, p, liste, jour0 = session_progression(nav, liste)
    e = ouvrir_progression(s)
    records = e['records']
    noms = p.eval_on_selector_all('[data-periode]', 'els => els.map(e => e.textContent)')
    verifier(noms == ['1 mois', '3 mois', 'Tout'] and len(e['seances']) == 9 and p.get_attribute('.segments', 'role') == 'group' and p.get_attribute('.segments', 'aria-label') == 'Période', f'périodes proposées : {noms}, {len(e["seances"])} séances au départ')

    def periode(nom, mois):
        p.tap(f'[data-periode="{nom}"]'); p.wait_for_timeout(120)
        e2 = s.etat()['progression']
        etats = p.eval_on_selector_all('[data-periode]', 'els => els.map(e => [e.dataset.periode, e.getAttribute("aria-pressed")])')
        verifier(etats == [[v, 'true' if v == nom else 'false'] for v in ('1m', '3m', 'tout')] and p.evaluate('document.activeElement.dataset.periode') == nom, f'période {nom} : boutons {etats}, clavier sur « {p.evaluate("document.activeElement.textContent")} »')
        A = progression_attendue(liste, jour0, e2['cible'], e2['arme'], mois)
        verifier(memes_seances(e2['seances'], A['seances']), f'période {nom} : séances {resume_seances(e2["seances"])}, attendu {resume_seances(A["seances"])}')
        return e2, A

    def etendue(mois, A, quoi):
        # La vue part du même quantième, « mois » mois plus tôt (mois de calendrier), et va jusqu'à aujourd'hui.
        du = mois_avant(jour0, mois); large = (jour0 - du).days
        pts = points_dessines(p, 'groupement')
        verifier(len(pts) == len(A['seances']) and all(abs(pt['x'] - 100 * (large - q['ilya']) / large) < 0.02 for pt, q in zip(pts, A['seances'])), f'{quoi} : la courbe doit s\'étendre du {du} à aujourd\'hui : {[pt["x"] for pt in pts]}')
        dates = p.eval_on_selector_all('#courbe-groupement .dates span', 'els => els.map(e => e.textContent)')
        verifier(porte_date(dates[0], du, False) and dates[1] == 'aujourd\'hui', f'{quoi} : dates {dates}, attendu du {du} à aujourd\'hui')
        nom_lu = p.get_attribute('#courbe-groupement .trace-courbe', 'aria-label')
        verifier('à aujourd\'hui. Flèches' in nom_lu and '..' not in nom_lu, f'{quoi} : nom lu par un lecteur d\'écran « {nom_lu} »')

    e30, A30 = periode('1m', 1)
    verifier(len(A30['seances']) == 6 and proche(e30['tendances']['groupement']['debut'], A30['groupement']['debut']) and proche(e30['tendances']['points']['fin'], A30['points']['fin']), f'1 mois : tendances {e30["tendances"]}')
    etendue(1, A30, '1 mois')
    verifier(s.etat()['progression']['records'] == records, 'les records ne dépendent pas de la période')
    e90, A90 = periode('3m', 3)
    verifier(len(A90['seances']) == 8 and proche(e90['tendances']['groupement']['fin'], A90['groupement']['fin']), f'3 mois : {len(A90["seances"])} séances')
    etendue(3, A90, '3 mois')
    e_tout, A_tout = periode('tout', None)
    verifier(len(A_tout['seances']) == 9, 'retour à « Tout »')
    # Arme : les armes de la cible, la plus récente d'abord, précédées de « Toutes les armes ».
    choix = p.eval_on_selector_all('#evo-arme option', 'els => els.map(e => e.textContent)')
    verifier(choix == ['Toutes les armes', 'Carabine A', 'Pistolet B', 'Carabine C'], f'armes proposées : {choix}')
    p.select_option('#evo-arme', ARME_B['id']); p.wait_for_timeout(120)
    eB = s.etat()['progression']; AB = progression_attendue(liste, jour0, 'c50', ARME_B['id'])
    une = p.inner_text('#evo-une')
    verifier(eB['arme'] == ARME_B['id'] and memes_seances(eB['seances'], AB['seances']) and len(AB['seances']) == 1 and 'Une séance pour l\'instant' in une and 'sur cette période' not in une and porte_date(une, jour0 - datetime.timedelta(days=20)) and p.evaluate('document.activeElement.id') == 'evo-arme', f'arme B : {resume_seances(eB["seances"])}, « {une} »')
    verifier(eB['records']['groupement']['id'] == AB['record_groupement']['id'] and 'avec cette arme' in p.inner_text('#evo-records'), f'records de l\'arme B : {eB["records"]}')
    p.tap('[data-periode="1m"]'); p.wait_for_timeout(120)
    verifier('sur cette période' in p.inner_text('#evo-une'), f'une séance sur un mois : « {p.inner_text("#evo-une")} »')
    # L'arme C n'a tiré qu'il y a quatre mois : rien sur un mois, rien sur trois, ses records restent.
    p.select_option('#evo-arme', arme_c['id']); p.wait_for_timeout(120)
    vide = p.inner_text('#evo-vide')
    verifier('Aucune séance depuis un mois' in vide and '« Tout »' in vide and p.query_selector('#evo-records') and not p.query_selector('.courbe') and s.etat()['progression']['seances'] == [], f'période sans séance : « {vide} »')
    p.tap('[data-periode="3m"]'); p.wait_for_timeout(120)
    verifier('Aucune séance depuis trois mois' in p.inner_text('#evo-vide'), f'trois mois sans séance : « {p.inner_text("#evo-vide")} »')
    p.tap('[data-periode="tout"]'); p.wait_for_timeout(120)
    verifier(len(s.etat()['progression']['seances']) == 1 and porte_date(p.inner_text('#evo-une'), jour0 - datetime.timedelta(days=120)), f'arme C, tout : « {p.inner_text("#evo-une")} »')
    p.select_option('#evo-arme', ARME_A['id']); p.wait_for_timeout(120)
    eA = s.etat()['progression']; AA = progression_attendue(liste, jour0, 'c50', ARME_A['id'])
    verifier(memes_seances(eA['seances'], AA['seances']) and len(AA['seances']) == 7, f'arme A : {resume_seances(eA["seances"])}')
    # Cible : l'autre cible tirée. La cible de tir du tireur, elle, ne bouge pas.
    noms = p.eval_on_selector_all('#evo-cible option', 'els => els.map(e => [e.value, e.textContent])')
    verifier([v for v, _ in noms] == ['c50', 'pistolet-10m'] and all(n == cible(v)['nom'] for v, n in noms), f'cibles proposées : {noms}')
    p.select_option('#evo-cible', 'pistolet-10m'); p.wait_for_timeout(120)
    eP = s.etat()['progression']; AP = progression_attendue(liste, jour0, 'pistolet-10m')
    verifier(eP['cible'] == 'pistolet-10m' and eP['arme'] is None and memes_seances(eP['seances'], AP['seances']) and len(AP['seances']) == 1 and not p.query_selector('#evo-arme') and p.evaluate('document.activeElement.id') == 'evo-cible',
             f'autre cible : {resume_seances(eP["seances"])}, arme {eP["arme"]}')
    verifier(s.etat()['cible'] == 'c50' and lire_reglage(s, 'cible_defaut') == 'c50', f'regarder une autre cible ne doit pas changer la cible de tir : {s.etat()["cible"]}, {lire_reglage(s, "cible_defaut")}')
    preuve = s.capture('F80_progression_filtres')
    # Les filtres tiennent d'un onglet à l'autre ; une appli rouverte repart de la cible du tireur, sur tout l'historique.
    p.tap('[data-periode="1m"]'); p.wait_for_timeout(120)
    toucher_onglet(p, 'materiel'); e2 = ouvrir_progression(s)
    verifier(e2['cible'] == 'pistolet-10m' and e2['periode'] == '1m' and p.eval_on_selector('#evo-cible', 'e => e.value') == 'pistolet-10m', f'filtres après un passage par Matériel : {e2["cible"]}, {e2["periode"]}')
    p.reload(); p.wait_for_selector('#evolution'); e3 = s.etat()['progression']
    verifier(e3['cible'] == 'c50' and e3['periode'] == 'tout' and e3['arme'] is None, f'appli rouverte : {e3["cible"]}, {e3["periode"]}, {e3["arme"]}')
    s.sans_erreur(); s.fermer()
    # Le tireur a choisi une cible qu'il n'a pas encore tirée pour de vrai : l'écran montre la dernière cible tirée.
    s2 = Session(nav); p2 = s2.ouvrir(); s2.choisir('carabine-10m')
    semer(s2, [serie_voulue(9, groupement=70), serie_voulue(2, groupement=64), serie_voulue(4, groupement=30, cible_id='pistolet-10m')])
    e4 = ouvrir_progression(s2)
    verifier(e4['cible'] == 'c50' and len(e4['seances']) == 2 and s2.etat()['cible'] == 'carabine-10m', f'cible montrée par défaut : {e4["cible"]}, cible de tir {s2.etat()["cible"]}')
    s2.sans_erreur(); s2.fermer()
    return 'tout : 9 séances ; 1 mois : 6 séances, 3 mois : 8, courbe étendue sur la période, « aujourd\'hui » à droite ; arme B : 1 séance, ses records ; arme sans tir depuis quatre mois : « ' + vide + ' » ; autre cible : 1 séance, cible de tir inchangée ; filtres gardés d\'un onglet à l\'autre, remis à zéro à la réouverture ; cible jamais tirée : la dernière cible tirée est montrée', preuve


@essai('F81', 'Progression : historique par séance', 'Toutes les séries, tirs simulés compris, sont rangées par jour, le plus récent d\'abord ; le jour est celui du téléphone, pas celui du méridien de Greenwich ; une série à la date illisible reste visible, à la fin')
def f81(nav):
    s, p, liste, jour0 = session_progression(nav)
    # Une série dont la date est illisible (fiche abîmée) : écrite telle quelle dans la base.
    p.evaluate("""() => new Promise((ok, ko) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const b = d.result, t = b.transaction('series', 'readwrite'), m = t.objectStore('series'), q = m.getAll();
        q.onsuccess = () => { const a = q.result.find((x) => !x.simule); m.put({ ...a, id: 'date-abimee', debut_le: 'pas une date', fin_le: 'pas une date' });
          m.put({ ...a, id: 'date-absente', debut_le: null, fin_le: null }); m.put({ ...a, id: 'date-vide', debut_le: '', fin_le: '' }); };
        t.oncomplete = () => { b.close(); ok(true); }; t.onerror = () => ko(t.error); }; })""")
    e = ouvrir_progression(s)
    jours = p.eval_on_selector_all('#liste-series [data-jour]', "els => els.map(e => ({ jour: e.dataset.jour, titre: e.querySelector('h3').innerText, series: [...e.querySelectorAll('[data-serie]')].map(b => b.dataset.serie), simule: e.innerText.includes('Tir simulé') }))")
    par_jour = {}
    for x in liste:
        par_jour.setdefault(x['ilya'], []).append(x)
    attendus = sorted(par_jour)
    verifier([j['jour'] for j in jours] == [(jour0 - datetime.timedelta(days=i)).isoformat() for i in attendus] + ['sans-date'], f'jours de l\'historique : {[j["jour"] for j in jours]}')
    for j, ilya in zip(jours, attendus):
        d = jour0 - datetime.timedelta(days=ilya); du_jour = sorted(par_jour[ilya], key=lambda x: (x['heure'], x['minute']), reverse=True)
        compte = f'{len(du_jour)} série{"s" if len(du_jour) > 1 else ""} · {sum(x["n"] for x in du_jour)} impacts'
        verifier(JOURS_FR[d.weekday()] in j['titre'] and f'{"1er" if d.day == 1 else d.day} {MOIS_FR[d.month - 1]} {d.year}' in j['titre'] and compte in j['titre'], f'titre du jour J−{ilya} : « {j["titre"]} », attendu {JOURS_FR[d.weekday()]} {d.day} {MOIS_FR[d.month - 1]} {d.year}, {compte}')
        verifier(j['series'] == [x['id'] for x in du_jour], f'séries du jour J−{ilya} : {j["series"]}')
        verifier(j['simule'] == any(x['serie']['simule'] for x in du_jour), f'étiquette « Tir simulé » du jour J−{ilya}')
    verifier('Date inconnue' in jours[-1]['titre'] and sorted(jours[-1]['series']) == ['date-abimee', 'date-absente', 'date-vide'] and all('Date inconnue' in p.inner_text(f'[data-serie="{i}"]') for i in jours[-1]['series'])
             and '1970' not in p.inner_text('main'), f'séries à la date illisible, absente ou vide : {jours[-1]}')
    total = len(liste) + 3
    verifier(f'{total} séries gardées sur ce téléphone' in p.inner_text('main') and len(p.query_selector_all('#liste-series [data-serie]')) == total, 'le compte des séries gardées')
    verifier(p.get_attribute('#liste-series [data-serie]', 'data-serie') == next(x for x in liste if x['ilya'] == 0)['id'], 'la première ligne doit être la série la plus récente')
    verifier(len(e['seances']) == 8 and e['seances'][0]['jour'] == (jour0 - datetime.timedelta(days=40)).isoformat(), f'une série sans date lisible ne doit pas entrer dans les courbes : {len(e["seances"])} séances, la première le {e["seances"][0]["jour"]}')
    preuve = s.capture('F81_progression_historique', pleine=True)
    p.tap('[data-serie="date-abimee"]'); p.wait_for_selector('#val-impacts')
    verifier('Date inconnue' in p.inner_text('#date-serie'), f'détail d\'une série à la date illisible : « {p.inner_text("#date-serie")} »')
    s.sans_erreur(); s.fermer()
    # Le jour d'une séance est celui du téléphone. Deux séries tirées à 0 h 30 et à 23 h 30 le même jour font une séance,
    # à l'est (Kiritimati, 14 h d'avance) comme à l'ouest (Los Angeles, 8 h de retard) de Greenwich.
    fuseaux = []
    for fuseau in ('Pacific/Kiritimati', 'America/Los_Angeles'):
        deux = [serie_voulue(1, groupement=70, heure=0, minute=30), serie_voulue(1, groupement=50, heure=23, minute=30), serie_voulue(3, groupement=80, heure=23, minute=30)]
        s2, p2, deux, jour2 = session_progression(nav, deux, timezone_id=fuseau)
        e2 = ouvrir_progression(s2)
        A = progression_attendue(deux, jour2)
        verifier(memes_seances(e2['seances'], A['seances']) and len(A['seances']) == 2 and A['seances'][1]['series'] == 2 and abs(A['seances'][1]['groupementMm'] - 60) < 1e-6, f'{fuseau} : séances {resume_seances(e2["seances"])}, attendu {resume_seances(A["seances"])}')
        vus = p2.eval_on_selector_all('#liste-series [data-jour]', 'els => els.map(e => [e.dataset.jour, e.querySelectorAll("[data-serie]").length])')
        verifier(vus == [[(jour2 - datetime.timedelta(days=1)).isoformat(), 2], [(jour2 - datetime.timedelta(days=3)).isoformat(), 1]], f'{fuseau} : historique {vus}')
        fuseaux.append(f'{fuseau} : 0 h 30 et 23 h 30 dans la même séance du {A["seances"][1]["jour"]}')
        s2.sans_erreur(); s2.fermer()
    # Une série datée d'après aujourd'hui (la date du téléphone était fausse ce jour-là) : même règle dans toutes les vues.
    futur = [serie_voulue(20, groupement=70), serie_voulue(5, groupement=64), serie_voulue(-10, groupement=61)]
    s3, p3, futur, jour3 = session_progression(nav, futur)
    e3 = ouvrir_progression(s3)
    apres = jour3 + datetime.timedelta(days=10)
    vues = []
    for nom, mois in (('tout', None), ('1m', 1), ('3m', 3)):
        p3.tap(f'[data-periode="{nom}"]'); p3.wait_for_timeout(120)
        ev = s3.etat()['progression']; A = progression_attendue(futur, jour3, mois=mois)
        droite = p3.eval_on_selector_all('#courbe-groupement .dates span', 'els => els.map(e => e.textContent)')[1]
        note = p3.inner_text('#evo-a-venir') if p3.query_selector('#evo-a-venir') else ''
        verifier(memes_seances(ev['seances'], A['seances']) and len(A['seances']) == 3 and ev['seances'][-1]['jour'] == apres.isoformat(), f'vue {nom} : séances {resume_seances(ev["seances"])}')
        verifier(porte_date(droite, apres, False) and 'aujourd' not in droite and 'datée d\'après aujourd\'hui' in note and 'date du téléphone' in note, f'vue {nom} : l\'axe finit à « {droite} », note « {note} »')
        if mois:
            du = mois_avant(jour3, mois); large = (apres - du).days
            pts = points_dessines(p3, 'groupement')
            verifier(all(abs(pt['x'] - 100 * (large - 10 - q['ilya']) / large) < 0.02 for pt, q in zip(pts, A['seances'])) and abs(pts[-1]['x'] - 100) < 0.02, f'vue {nom} : places en largeur {[pt["x"] for pt in pts]}')
        vues.append(nom)
    verifier(p3.get_attribute('#liste-series [data-jour]', 'data-jour') == apres.isoformat(), 'la séance datée d\'après aujourd\'hui doit rester dans l\'historique, à sa date')
    s3.sans_erreur(); s3.fermer()
    return f'{len(attendus)} jours et {total} séries, du plus récent au plus ancien, chaque jour avec son compte ; tir simulé étiqueté ; séries à la date illisible, absente ou vide gardées à la fin sous « Date inconnue », hors des courbes ; série datée de dans 10 jours : montrée dans les vues {", ".join(vues)}, avec une note ; ' + ' ; '.join(fuseaux), preuve


@essai('F82', 'Progression : petit écran, gros texte, peu de données', 'À 320 px de large et avec un texte à 200 %, rien ne déborde et chaque nombre reste dans sa carte ; une séance sans groupement, des valeurs toutes égales, une cible sans aucun groupement s\'affichent sans erreur')
def f82(nav):
    long_nom = dict(ARME_B, id='essai-arme-longue', nom='Carabine de match à verrou du club de tir de la vallée, prêt')   # 60 caractères
    liste = [
        # Tous les impacts tombent dans le 8 (entre 50 et 75 mm du centre) : 8 points par coup à chaque séance, groupement de 14 mm.
        serie_voulue(21, n=2, groupement=10, centre=(64, 0)),                        # séance sans groupement (2 impacts) : un point sur la seule courbe des points
        serie_voulue(14, n=10, groupement=14, centre=(64, 0)), serie_voulue(7, n=10, groupement=14, centre=(64, 0), arme=long_nom),
        serie_voulue(2, n=10, groupement=14, centre=(64, 0)),
        # Autre cible, tirée plus récemment, sans aucun groupement : l'écran s'ouvre quand même sur la cible du tireur (C50).
        serie_voulue(6, n=2, groupement=8, cible_id='pistolet-10m', arme=ARME_B), serie_voulue(1, n=2, groupement=6, cible_id='pistolet-10m', arme=ARME_B),
    ]
    s, p, liste, jour0 = session_progression(nav, liste, viewport={'width': 320, 'height': 568})
    e = ouvrir_progression(s)
    A = progression_attendue(liste, jour0)
    verifier(e['cible'] == 'c50' and e['cibles'][0] == 'pistolet-10m', f'l\'écran doit s\'ouvrir sur la cible du tireur, même si une autre a été tirée depuis : {e["cible"]}, {e["cibles"]}')
    verifier(memes_seances(e['seances'], A['seances']) and A['seances'][0]['groupementMm'] is None and len(A['seances']) == 4, f'séances : {resume_seances(e["seances"])}')
    valeurs = {round(q['pointsParCoup'], 6) for q in A['seances']}
    verifier(valeurs == {8.0}, f'le jeu d\'essai doit donner 8 points par coup à chaque séance : {valeurs}')

    def dans_les_cartes(quoi):
        verifier(depasse(p) <= 1, f'{quoi} : l\'écran déborde en largeur de {depasse(p)} points')
        dehors = p.evaluate("""(ecran) => { const out = []; for (const c of document.querySelectorAll('.courbe')) { const r = c.getBoundingClientRect();
            for (const el of c.querySelectorAll('.valeur-fin, .echelle span:not(.gabarit), .dates span, .point, .legende span, h3, p')) { const b = el.getBoundingClientRect();
              if (b.width && (b.left < r.left - 1 || b.right > r.right + 1)) out.push(`${c.id} ${el.className || el.tagName} ${Math.round(b.left - r.left)}..${Math.round(b.right - r.left)} / ${Math.round(r.width)}`); } }
          for (const el of document.querySelectorAll('.filtres button, .filtres select, #btn-evo-seance, #evo-records button')) { const b = el.getBoundingClientRect(); if (b.left < -1 || b.right > ecran + 1 || b.height < 44) out.push(`${el.id || el.textContent} ${Math.round(b.left)}..${Math.round(b.right)} haut ${Math.round(b.height)}`); }
          // Un bouton de période garde son nom sur une ligne : faute de place, c'est le bouton qui passe à la ligne, pas son texte.
          for (const el of document.querySelectorAll('.segments button')) { const z = document.createRange(); z.selectNodeContents(el); const lignes = new Set([...z.getClientRects()].map((x) => Math.round(x.top))).size; if (lignes > 1) out.push(`« ${el.textContent} » coupé en ${lignes} lignes`); }
          return out; }""", p.viewport_size['width'])
        verifier(not dehors, f'{quoi} : hors de sa carte ou trop petit : {dehors[:4]}')
        chevauche = p.evaluate("""() => { const out = []; for (const c of document.querySelectorAll('.courbe')) { const v = c.querySelector('.valeur-fin'), d = c.querySelector('.point:last-of-type');
            if (!v) continue; const a = v.getBoundingClientRect(), pts = [...c.querySelectorAll('.point')].map((x) => x.getBoundingClientRect()), b = pts[pts.length - 1];
            if (a.left < b.right - 0.5 && a.right > b.left + 0.5 && a.top < b.bottom && a.bottom > b.top) out.push(c.id); } return out; }""")
        verifier(not chevauche, f'{quoi} : la dernière valeur recouvre son point : {chevauche}')

    dans_les_cartes('320 px')
    # Valeurs toutes égales : la tendance est dite stable, l'échelle reste lisible.
    phrase = p.inner_text('#courbe-points-phrase')
    verifier(e['tendances']['points']['sens'] == 'stable' and 'Tes points sont stables, autour de' in phrase and 'sur ces 4 séances' in phrase and not p.query_selector('#evolution [style*="NaN"]') and not re.search(r'NaN|undefined|Infinity', p.inner_text('#evolution')), f'valeurs égales : « {phrase} »')
    traits = [nombre(t) for t in p.eval_on_selector_all('#courbe-points .echelle span:not(.gabarit)', 'els => els.map(e => e.textContent)')]
    verifier(len(traits) >= 2 and min(traits) < A['seances'][0]['pointsParCoup'] < max(traits) and max(traits) <= 10, f'valeurs égales : graduations {traits}')
    droite = p.eval_on_selector('#courbe-points line.tendance', "e => [parseFloat(e.getAttribute('y1')), parseFloat(e.getAttribute('y2'))]")
    legende = p.inner_text('#courbe-points .legende')
    verifier(abs(droite[0] - droite[1]) < 0.02 and 'Niveau moyen' in legende and 'Tendance' not in legende, f'valeurs égales : la droite doit être à plat et s\'appeler « Niveau moyen » : {droite}, « {legende} »')
    # Groupement : trois séances seulement (la première n'a que 2 impacts), toutes à 14 mm.
    verifier(len(points_dessines(p, 'groupement')) == 3 and len(points_dessines(p, 'points')) == 4 and e['tendances']['groupement']['sens'] == 'stable' and 'est stable, autour de 14 mm' in p.inner_text('#courbe-groupement-phrase'), f'groupement : « {p.inner_text("#courbe-groupement-phrase")} »')
    # La première séance n'a pas de groupement : la lecture ne l'invente pas, le repère se pose quand même sur les deux courbes.
    p.focus('#courbe-points .trace-courbe'); p.keyboard.press('Home'); p.wait_for_timeout(100)
    lecture = p.inner_text('#evo-lecture')
    marques = [pt['i'] for pt in points_dessines(p, 'groupement') if pt['choisi']]
    verifier('groupement' not in lecture and 'par coup' in lecture and '1 série, 2 impacts' in lecture and marques == [] and p.eval_on_selector('#courbe-groupement .curseur', 'e => e.hidden') is False, f'séance sans groupement : « {lecture} », points marqués {marques}')
    preuve = s.capture('F82_progression_320', pleine=True)
    # Nom d'arme de 60 caractères dans le choix : rien ne déborde.
    verifier(long_nom['nom'] in p.inner_text('#evo-arme'), 'l\'arme au long nom doit être proposée')
    p.add_style_tag(content='html { font-size: 200% !important; }'); p.wait_for_timeout(250)
    dans_les_cartes('320 px, texte à 200 %')
    haut = p.eval_on_selector('#courbe-points .trace-courbe', 'e => e.getBoundingClientRect().height')
    verifier(haut >= 120, f'texte à 200 % : le tracé ne fait plus que {haut} px de haut')
    s.capture('F82_progression_320_gros', pleine=True)
    # Une cible dont aucune série n'a 3 impacts : pas de courbe de groupement, la courbe des points reste.
    p.select_option('#evo-cible', 'pistolet-10m'); p.wait_for_timeout(150)
    eP = s.etat()['progression']
    sans = p.inner_text('#courbe-groupement')
    verifier(len(eP['seances']) == 2 and 'Aucune série d\'au moins 3 impacts' in sans and not p.query_selector('#courbe-groupement .trace-courbe') and len(points_dessines(p, 'points')) == 2 and not p.query_selector('#evo-records')
             and 'Deux séances ici' in p.inner_text('#courbe-points-phrase') and 'par coup' in p.inner_text('#evo-lecture'), f'cible sans groupement : « {sans} », lecture « {p.inner_text("#evo-lecture")} »')
    # Deux séances : pas de tendance, ni droite, ni clé de légende, et la phrase le dit.
    verifier(eP['tendances'] == {'groupement': None, 'points': None} and not p.query_selector('line.tendance') and 'Tendance' not in p.inner_text('#courbe-points .legende')
             and 'Deux séances ici : la tendance se trace à partir de 3.' in p.inner_text('#courbe-points-phrase'), f'deux séances : « {p.inner_text("#courbe-points-phrase")} », {eP["tendances"]}')
    dans_les_cartes('cible sans groupement, texte à 200 %')
    # Des séries sans groupement ni score (une cible sans zones, plus tard) : aucune courbe à toucher, donc ni lecture ni bouton, et aucune erreur.
    nues = [serie_voulue(8, n=2, groupement=9, cible_id='carabine-10m'), serie_voulue(4, n=2, groupement=7, cible_id='carabine-10m')]
    for x in nues:
        x['serie']['score_total'] = None
    semer(s, nues); ouvrir_progression(s)
    p.select_option('#evo-cible', 'carabine-10m'); p.wait_for_timeout(150)
    eN = s.etat()['progression']
    verifier(len(eN['seances']) == 2 and 'Aucune série d\'au moins 3 impacts' in p.inner_text('#courbe-groupement') and 'Aucun score' in p.inner_text('#courbe-points')
             and not p.query_selector('#evo-lecture') and not p.query_selector('#btn-evo-seance') and not p.query_selector('.trace-courbe'), f'séries sans groupement ni score : {eN["seances"]}')
    s.sans_erreur(); s.fermer()
    return f'320 × 568 puis texte à 200 % : aucun débordement, nombres et dates dans leur carte, boutons d\'au moins 44 px ; valeurs égales : « {phrase.split(". ")[1]} » ; séance sans groupement lue sans l\'inventer (« {lecture} ») ; cible sans série de 3 impacts : courbe des points seule', preuve


@essai('F83', 'Série : corriger le nombre de coups tirés', 'Depuis le résultat d\'une vraie série, le tireur indique les coups partis hors du carton : le lot de munitions suit l\'écart, la progression compte zéro point pour ces coups ; moins de coups que d\'impacts est refusé ; rien n\'est proposé sur un tir simulé')
def f83(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    s.essai_pret(); s.tirer(3); s.terminer()                       # un tir simulé, pour vérifier qu'il ne propose rien
    lot = p.evaluate("""async () => { const base = await import(new URL('js/base.js', location.href).href); return (await base.ecrireFiche('munitions', { designation: 'Lot essai', calibreMm: 5.6, stock: 50, seuil_alerte: null })).id; }""")
    avec_lot = serie_voulue(0, groupement=40, centre=(10, 5), arme=dict(ARME_A, munition_id=lot)); avec_lot['suite'] = {'stock': True, 'lot': lot, 'cartouches': 10}
    sans_lot = serie_voulue(1, groupement=44, centre=(10, 5), arme=ARME_B)
    semer(s, [avec_lot, sans_lot])
    stock = lambda: next(l['stock'] for l in lire_fiches(s, 'munitions') if l['id'] == lot)
    fiche = lambda x: next(f for f in lire_fiches(s, 'series') if f['id'] == x['id'])
    verifier(stock() == 40 and fiche(avec_lot)['munition']['sorties'] == 10, f'série semée : stock {stock()}')

    def ouvrir_serie(x):
        ouvrir_progression(s); p.tap(f'[data-serie="{x["id"]}"]'); p.wait_for_selector('#val-impacts')

    def corriger(gestes, attendre_fermeture=True):
        p.tap('#btn-coups'); p.wait_for_selector('#serie-coups')
        gestes()
        p.tap('[role=dialog] [data-action="garder"]')
        if attendre_fermeture:
            fermee(p); p.wait_for_selector('#val-impacts')

    ouvrir_serie(avec_lot)
    verifier('10 cartouches sorties du lot « Lot essai »' in p.inner_text('#stock-serie') and 'Il en restait 40' in p.inner_text('#stock-serie') and not p.query_selector('#coups-serie'), f'avant correction : « {p.inner_text("#stock-serie")} »')
    # La feuille : le nombre d'impacts au départ, « moins » ne descend pas dessous, un nombre trop petit ou illisible est refusé.
    p.tap('#btn-coups'); p.wait_for_selector('#serie-coups')
    texte = p.inner_text('[role=dialog]')
    verifier(p.input_value('#serie-coups') == '10' and 'zéro point' in texte and 'sort du lot' in texte and p.evaluate('document.activeElement.id') == 'btn-serie-coups-moins', f'feuille « Coups tirés » : « {texte[:160]} », champ {p.input_value("#serie-coups")}')
    tailles = p.eval_on_selector_all('#btn-serie-coups-moins, #btn-serie-coups-plus', 'els => els.map(e => Math.round(Math.min(e.getBoundingClientRect().width, e.getBoundingClientRect().height)))')
    verifier(min(tailles) >= 44, f'boutons plus et moins : {tailles} points')
    p.tap('#btn-serie-coups-moins'); verifier(p.input_value('#serie-coups') == '10', f'« moins » ne doit pas descendre sous le nombre d\'impacts : {p.input_value("#serie-coups")}')
    refus = []
    # Chaque saisie est tapée touche par touche, comme au clavier du téléphone. « 9999 » ne doit pas devenir 999 en silence.
    for saisie, mot in (('8', 'au moins 10 coups'), ('abc', 'en chiffres'), ('', 'en chiffres'), ('0', 'au moins 10 coups'), ('12.5', 'en chiffres'), ('9999', 'de 1 à 999')):
        p.fill('#serie-coups', ''); p.type('#serie-coups', saisie); p.tap('[role=dialog] [data-action="garder"]'); p.wait_for_timeout(150)
        erreur = p.inner_text('#serie-coups-erreur') if p.query_selector('#serie-coups-erreur') and p.is_visible('#serie-coups-erreur') else ''
        verifier(mot in erreur and p.get_attribute('#serie-coups', 'aria-invalid') == 'true' and stock() == 40 and 'coups_annonces' not in fiche(avec_lot), f'saisie « {saisie} » : erreur « {erreur} », stock {stock()}')
        refus.append(saisie or 'vide')
    p.fill('#serie-coups', '10'); p.tap('#btn-serie-coups-plus'); p.tap('#btn-serie-coups-plus')
    verifier(p.input_value('#serie-coups') == '12' and not p.is_visible('#serie-coups-erreur'), f'deux fois « plus » : {p.input_value("#serie-coups")}')
    p.tap('[role=dialog] [data-action="garder"]'); fermee(p); p.wait_for_selector('#coups-serie')
    f = fiche(avec_lot)
    verifier(stock() == 38 and f['coups_annonces'] == 12 and f['munition']['cartouches'] == 12 and f['munition']['sorties'] == 12 and f['munition']['reste'] == 38 and f['nb_impacts'] == 10, f'12 coups : stock {stock()}, série {f.get("coups_annonces")}, {f["munition"]}')
    verifier('12 coups annoncés, 10 impacts retenus' in p.inner_text('#coups-serie') and '12 cartouches sorties du lot « Lot essai »' in p.inner_text('#stock-serie') and 'Il en restait 38' in p.inner_text('#stock-serie')
             and p.inner_text('#val-impacts') == '10', f'résultat après correction : « {p.inner_text("#coups-serie")} » « {p.inner_text("#stock-serie")} »')
    preuve = s.capture('F83_coups_corriges', pleine=True)
    # Rouverte sans rien changer, puis « Annuler » après un « plus », puis Échap : rien ne bouge, le clavier revient au bouton.
    corriger(lambda: verifier(p.input_value('#serie-coups') == '12', 'la feuille doit repartir du nombre corrigé'))
    p.tap('#btn-coups'); p.wait_for_selector('#serie-coups'); p.tap('#btn-serie-coups-plus'); p.tap('[role=dialog] [data-action="fermer"]'); fermee(p)
    p.tap('#btn-coups'); p.wait_for_selector('#serie-coups'); p.tap('#btn-serie-coups-plus'); p.keyboard.press('Escape'); fermee(p)
    verifier(stock() == 38 and fiche(avec_lot)['coups_annonces'] == 12 and p.evaluate('document.activeElement.id') == 'btn-coups', f'feuille rouverte, annulée, fermée par Échap : stock {stock()}, clavier sur « {p.evaluate("document.activeElement.id")} »')
    p.reload(); p.wait_for_selector('#coups-serie')
    verifier('12 coups annoncés' in p.inner_text('#coups-serie') and stock() == 38, 'après rechargement')
    # Progression : 12 coups pour 10 impacts, les deux coups sans impact valent zéro.
    e = ouvrir_progression(s)
    jour = e['seances'][-1]
    lecture = p.inner_text('#evo-lecture')
    verifier(jour['impacts'] == 10 and jour['coups'] == 12 and proche(jour['pointsParCoup'], avec_lot['score'] / 12) and '12 coups pour 10 impacts' in lecture and abs(nombre(lecture.split('·')[1]) - avec_lot['score'] / 12) <= 0.051
             and p.query_selector('#evo-regle-coups') and 'zéro point' in p.inner_text('#evo-regle-coups'), f'progression : {jour}, « {lecture} »')
    # La ligne de la série, dans « Séances », et la phrase d'une séance seule disent aussi les coups : sans eux, 98 points pour 10 impacts ne font pas 8,2.
    ligne = p.inner_text(f'[data-serie="{avec_lot["id"]}"]')
    verifier('12 coups, 10 impacts' in ligne and '12 coups' not in p.inner_text(f'[data-serie="{sans_lot["id"]}"]'), f'ligne de la série corrigée : « {ligne} »')
    p.select_option('#evo-arme', ARME_A['id']); p.wait_for_timeout(120)
    une = p.inner_text('#evo-une')
    verifier('12 coups pour 10 impacts' in une and abs(nombre(une.split(' mm, ')[1]) - avec_lot['score'] / 12) <= 0.051, f'séance seule : « {une} »')
    p.select_option('#evo-arme', '*'); p.wait_for_timeout(120)
    meilleur = max((avec_lot['score'] / 12, avec_lot['id']), (sans_lot['score'] / 10, sans_lot['id']))
    verifier(e['records'] == {'groupement': None, 'points': None} or e['records']['points']['id'] == meilleur[1], f'record de points : {e["records"]}')
    # Corrigé à la baisse : les deux cartouches retournent dans le lot, la règle disparaît de la progression.
    ouvrir_serie(avec_lot)
    corriger(lambda: (p.tap('#btn-serie-coups-moins'), p.tap('#btn-serie-coups-moins')))
    f = fiche(avec_lot)
    verifier(stock() == 40 and f['coups_annonces'] == 10 and f['munition']['sorties'] == 10 and 'Il en restait 40' in p.inner_text('#stock-serie'), f'retour à 10 coups : stock {stock()}, {f["munition"]}')
    e = ouvrir_progression(s)
    verifier(proche(e['seances'][-1]['pointsParCoup'], avec_lot['score'] / 10) and not p.query_selector('#evo-regle-coups') and '10 impacts' in p.inner_text('#evo-lecture') and 'coups pour' not in p.inner_text('#evo-lecture')
             and 'coups,' not in p.inner_text(f'[data-serie="{avec_lot["id"]}"]'), f'progression après retour à 10 coups : {e["seances"][-1]}')
    # Le lot n'a plus qu'une cartouche et le tireur indique 13 coups : le lot tombe à zéro, et l'écran le dit en haut du résultat.
    p.evaluate("""async (id) => { const base = await import(new URL('js/base.js', location.href).href); const lot = (await base.listerFiches('munitions')).find((l) => l.id === id); await base.ecrireFiche('munitions', { ...lot, stock: 1 }); }""", lot)
    ouvrir_serie(avec_lot)
    verifier(not p.query_selector('#annonce-serie'), 'aucune annonce avant la correction')
    corriger(lambda: (p.fill('#serie-coups', ''), p.type('#serie-coups', '13')))
    p.wait_for_selector('#annonce-serie')
    annonce = p.inner_text('#annonce-serie'); f = fiche(avec_lot)
    verifier('Lot « Lot essai » vide' in annonce and 'il lui manquait 2 cartouches pour ces 13 coups' in annonce and p.get_attribute('#annonce-serie', 'role') == 'status'
             and stock() == 0 and f['coups_annonces'] == 13 and f['munition']['sorties'] == 11 and '13 coups, mais le lot « Lot essai » n\'avait plus que 11 cartouches' in p.inner_text('#stock-serie'), f'lot vidé : « {annonce} », stock {stock()}, {f["munition"]}')
    corriger(lambda: (p.fill('#serie-coups', ''), p.type('#serie-coups', '10')))
    verifier(stock() == 1 and not p.query_selector('#annonce-serie') and fiche(avec_lot)['munition']['sorties'] == 10, f'retour à 10 coups après un lot vidé : stock {stock()}')
    p.evaluate("""async (id) => { const base = await import(new URL('js/base.js', location.href).href); const lot = (await base.listerFiches('munitions')).find((l) => l.id === id); await base.ecrireFiche('munitions', { ...lot, stock: 40 }); }""", lot)
    # Série sans lot : le nombre de coups est noté, aucun stock ne bouge, la feuille ne parle pas de lot.
    ouvrir_serie(sans_lot)
    p.tap('#btn-coups'); p.wait_for_selector('#serie-coups')
    verifier('sort du lot' not in p.inner_text('[role=dialog]'), 'sans lot, la feuille ne doit pas parler de lot')
    p.tap('#btn-serie-coups-plus'); p.tap('[role=dialog] [data-action="garder"]'); fermee(p); p.wait_for_selector('#coups-serie')
    verifier('11 coups annoncés, 10 impacts retenus' in p.inner_text('#coups-serie') and not p.query_selector('#stock-serie') and stock() == 40 and fiche(sans_lot)['coups_annonces'] == 11, f'série sans lot : « {p.inner_text("#coups-serie")} », stock {stock()}')
    # Tir simulé : rien à corriger.
    simule = next(f for f in lire_fiches(s, 'series') if f['simule'])
    ouvrir_progression(s); p.tap(f'[data-serie="{simule["id"]}"]'); p.wait_for_selector('#bandeau-simule')
    verifier(not p.query_selector('#btn-coups'), 'un tir simulé ne doit pas proposer de corriger ses coups')
    s.sans_erreur(); s.fermer()
    return f'10 impacts, 12 coups indiqués : stock 40 → 38, « 12 coups annoncés, 10 impacts retenus », progression à {avec_lot["score"] / 12:.2f} points par coup au lieu de {avec_lot["score"] / 10:.2f} ; saisies refusées : {", ".join(refus)} ; annulation et Échap sans effet ; retour à 10 coups : stock 40 ; lot à 1 cartouche et 13 coups : « {annonce} » ; série sans lot : coups notés, stock inchangé ; tir simulé : rien de proposé', preuve


@essai('F84', 'Progression : un an de séances', 'Soixante séances sur dix mois : l\'écran s\'ouvre vite, la ligne garde ses soixante valeurs, les points serrés s\'effacent sauf celui de la séance choisie, les périodes réduisent la vue, l\'historique garde tous ses jours')
def f84(nav):
    alea = random.Random(84)
    liste = [serie_voulue(5 * k, groupement=60 + 0.5 * k + alea.uniform(-6, 6), centre=(8 + 0.4 * k, 4)) for k in range(60)]     # une séance tous les 5 jours, sur 295 jours
    s, p, liste, jour0 = session_progression(nav, liste)
    toucher_onglet(p, 'tir')
    debut = time.time(); e = ouvrir_progression(s); duree = time.time() - debut
    A = progression_attendue(liste, jour0)
    verifier(memes_seances(e['seances'], A['seances']) and len(A['seances']) == 60 and proche(e['tendances']['groupement']['debut'], A['groupement']['debut']) and e['tendances']['groupement']['sens'] == 'mieux', f'60 séances : {len(e["seances"])} vues, tendance {e["tendances"]["groupement"]}')
    verifier(duree < 3, f'l\'écran a mis {duree:.1f} s à s\'ouvrir avec 60 séances')
    visibles = lambda nom: p.eval_on_selector_all(f'#courbe-{nom} .point', "els => els.filter(e => getComputedStyle(e).visibility !== 'hidden').map(e => Number(e.dataset.i))")
    trait = p.get_attribute('#courbe-groupement polyline.trait', 'points').split()
    verifier(len(trait) == 60 and len(points_dessines(p, 'groupement')) == 60 and visibles('groupement') == [59] and visibles('points') == [59], f'points serrés : ligne de {len(trait)} valeurs, points visibles {visibles("groupement")}')
    verifier(depasse(p) <= 1, f'l\'écran déborde en largeur de {depasse(p)} points')
    # Une séance au milieu se choisit toujours du doigt, et son point apparaît.
    toucher_courbe(p, 'groupement', 100 * (295 - A['seances'][30]['ilya']) / 295)
    verifier(s.etat()['progression']['choisie'] == A['seances'][30]['jour'] and visibles('groupement') == [30] and visibles('points') == [30], f'séance choisie au milieu : {s.etat()["progression"]["choisie"]}, points visibles {visibles("groupement")}')
    preuve = s.capture('F84_progression_un_an')
    # Trois mois : 18 ou 19 séances selon la longueur des mois (J−85 ou J−90 à J−0), assez peu pour revoir chaque point.
    p.tap('[data-periode="3m"]'); p.wait_for_timeout(150)
    e90 = s.etat()['progression']; A90 = progression_attendue(liste, jour0, mois=3)
    verifier(memes_seances(e90['seances'], A90['seances']) and len(A90['seances']) in (18, 19) and len(visibles('groupement')) == len(A90['seances']), f'3 mois : {len(e90["seances"])} séances, {len(visibles("groupement"))} points visibles')
    verifier(len(p.query_selector_all('#liste-series [data-jour]')) == 60 and len(p.query_selector_all('#liste-series [data-serie]')) == 60, 'l\'historique doit garder ses 60 jours, quelle que soit la période')
    s.sans_erreur(); s.fermer()
    return f'60 séances sur 295 jours : écran ouvert en {duree:.1f} s, ligne de 60 valeurs, seul le point de la séance choisie est montré ; séance du milieu choisie du doigt ; 3 mois : {len(A90["seances"])} séances, tous leurs points ; historique de 60 jours', preuve


def serie_notee(ilya, dix, neuf, cible_id='c200-50', arme=ARME_A):
    """Une série dont le score est choisi : « dix » impacts au centre, « neuf » impacts au milieu de la zone du 9."""
    modele = cible(cible_id); z = {x['valeur']: x['diametre_mm'] / 2 for x in modele['zones']}
    r9 = (z[10] + z[9]) / 2 + arme['calibreMm'] / 2          # le bord du trou tombe au milieu de la couronne du 9
    impacts = [{'xMm': math.cos(k), 'yMm': math.sin(k), 't': None, 'origine': 'detecte'} for k in range(dix)] + [{'xMm': r9 + 0.5 * math.cos(k), 'yMm': 0.5 * math.sin(k), 't': None, 'origine': 'detecte'} for k in range(neuf)]
    for m in impacts:
        m['points'] = score_attendu([m], modele, arme['calibreMm'])[0]
    b = bilan_attendu(impacts); total = score_attendu(impacts, modele, arme['calibreMm'])[0]
    verifier(total == 10 * dix + 9 * neuf, f'jeu d\'essai : {dix} dix et {neuf} neuf font {total} points sur la cible {cible_id}')
    serie = {'arme': dict(arme), 'mode': 'direct', 'simule': False, 'cible_id': cible_id, 'photo': None, 'photo_demi_mm': None, 'calibre_photo_mm': None, 'distance_m': arme['distanceM'], 'echelle_mm_px': 0.8,
             'centre_x': 250, 'centre_y': 230, 'reperage': 'auto', 'dispersion_mm': b['groupement'], 'biais_x_mm': b['droite'], 'biais_y_mm': b['haut'], 'score_total': total}
    return {'ilya': ilya, 'heure': 10, 'minute': 0, 'n': dix + neuf, 'groupement': b['groupement'], 'score': total, 'serie': serie, 'impacts': impacts}


@essai('F85', 'Progression : une tendance n\'est annoncée que si elle est nette', 'Des séances en désordre, une cuvette ou trois séances presque pareilles ne donnent ni « se resserre » ni « s\'élargit » : l\'écran dit « varie » ou « stable » et trace le niveau moyen ; une vraie évolution est dite ; la droite ne dépasse jamais le maximum de la cible')
def f85(nav):
    # Un jeu par cible, une séance par semaine. Les trois premiers sont les exemples du contrôle indépendant de la bêta 9 (B9-1).
    jeux = [('c50', [53, 50, 43], 'variable', 'varie d\'une séance à l\'autre'),
            ('pistolet-10m', [57, 49, 42, 48, 55], 'variable', 'varie d\'une séance à l\'autre'),
            ('pistolet-vitesse-25m', [56, 52, 52], 'stable', 'est stable'),
            ('carabine-10m', [80, 74, 69, 66, 60], 'mieux', 'se resserre'),
            ('carabine-50m', [50, 55, 61, 64, 70], 'moins-bien', 's\'élargit')]
    liste = []
    for cible_id, groupements, _, _ in jeux:
        liste += [serie_voulue(7 * (len(groupements) - 1 - k) + 1, groupement=g, cible_id=cible_id) for k, g in enumerate(groupements)]
    # Points par coup de 9,0 à 10,0 sur six séances : la droite ajustée finit à 10,2, au-dessus du maximum de la cible.
    plafond = [(0, 10), (4, 6), (8, 2), (10, 0), (10, 0), (10, 0)]
    liste += [serie_notee(7 * (5 - k), dix, neuf) for k, (dix, neuf) in enumerate(plafond)]
    s, p, liste, jour0 = session_progression(nav, liste)
    ouvrir_progression(s)
    regles = p.inner_text('#evo-regles')
    verifier('Une tendance n\'est annoncée que si elle dépasse nettement les écarts d\'une séance à l\'autre' in regles, f'la règle de la tendance doit être écrite : « {regles} »')
    constats = []
    for cible_id, groupements, attendu, mots in jeux:
        p.select_option('#evo-cible', cible_id); p.wait_for_timeout(150)
        e = s.etat()['progression']; A = progression_attendue(liste, jour0, cible_id)
        T, vu = A['groupement'], e['tendances']['groupement']
        verifier(memes_seances(e['seances'], A['seances']) and all(abs(q['groupementMm'] - g) < 1e-6 for q, g in zip(e['seances'], groupements)), f'{cible_id} : séances {resume_seances(e["seances"])}')
        verifier(T['sens'] == attendu and vu['sens'] == attendu and vu['nette'] == T['nette'], f'{cible_id}, groupements {groupements} : l\'appli dit « {vu["sens"]} » (nette : {vu["nette"]}), le recalcul « {T["sens"]} » (nette : {T["nette"]}), attendu « {attendu} »')
        phrase = p.inner_text('#courbe-groupement-phrase'); legende = p.inner_text('#courbe-groupement .legende')
        d = p.eval_on_selector('#courbe-groupement line.tendance', "e => ['y1', 'y2'].map(k => parseFloat(e.getAttribute(k)))")
        traits = [nombre(x) for x in p.eval_on_selector_all('#courbe-groupement .echelle span:not(.gabarit)', 'els => els.map(e => e.textContent)')]
        bas, haut = min(traits), max(traits)
        y = lambda v: 100 * (haut - v) / (haut - bas)
        if attendu in ('mieux', 'moins-bien'):
            verifier(mots in phrase and 'la tendance passe de' in phrase and 'Tendance' in legende and abs(d[0] - y(T['debut'])) < 0.02 and abs(d[1] - y(T['fin'])) < 0.02 and abs(d[0] - d[1]) > 1, f'{cible_id} : « {phrase} », légende « {legende} », droite {d}')
        else:
            verifier(mots in phrase and 'se resserre' not in phrase and 's\'élargit' not in phrase and 'la tendance passe' not in phrase and abs(nombre(phrase.split('autour de')[1]) - T['moyenne']) <= 0.51
                     and ('pas de tendance nette' in phrase) == (attendu == 'variable') and f'sur ces {len(groupements)} séances' in phrase, f'{cible_id}, groupements {groupements} : « {phrase} »')
            verifier('Niveau moyen' in legende and 'Tendance' not in legende and abs(d[0] - d[1]) < 0.02 and abs(d[0] - y(T['moyenne'])) < 0.02, f'{cible_id} : sans tendance nette, la droite doit marquer le niveau moyen, à plat : {d}, légende « {legende} »')
        constats.append(f'{groupements} : « {phrase.split(". ", 1)[1]} »')
    # Le maximum de la cible : la droite et la phrase s'y arrêtent.
    p.select_option('#evo-cible', 'c200-50'); p.wait_for_timeout(150)
    e = s.etat()['progression']; A = progression_attendue(liste, jour0, 'c200-50')
    T = A['points']
    verifier([round(q['pointsParCoup'], 6) for q in e['seances']] == [9.0, 9.4, 9.8, 10.0, 10.0, 10.0] and T['sens'] == 'mieux' and T['fin'] > 10.1 and e['tendances']['points']['sens'] == 'mieux', f'jeu du maximum : {resume_seances(e["seances"])}, droite ajustée jusqu\'à {T["fin"]:.2f}')
    phrase = p.inner_text('#courbe-points-phrase')
    lus = [nombre(m) for m in re.findall(r'passe de ([\d,\s]+) à ([\d,\s]+)', phrase)[0]]
    d = p.eval_on_selector('#courbe-points line.tendance', "e => ['y1', 'y2'].map(k => parseFloat(e.getAttribute(k)))")
    traits = [nombre(x) for x in p.eval_on_selector_all('#courbe-points .echelle span:not(.gabarit)', 'els => els.map(e => e.textContent)')]
    verifier('Tes points montent' in phrase and abs(lus[0] - T['debut']) <= 0.051 and lus[1] == 10 and max(traits) == 10 and abs(d[1]) < 0.02 and d[0] > d[1], f'maximum de la cible : « {phrase} », droite {d}, graduations {traits}')
    preuve = s.capture('F85_tendance_nette')
    s.sans_erreur(); s.fermer()
    return ' ; '.join(constats) + f' ; points de 9,0 à 10,0 : droite ajustée jusqu\'à {T["fin"]:.1f}, écrite et tracée jusqu\'à 10 (« {phrase.split(". ", 1)[1]} »)', preuve


@essai('F86', 'Progression : à d\'autres dates du téléphone', 'Un 1er janvier, un 1er et un 31 mars, un 29 février, les nuits de changement d\'heure à Paris : séances, vues par mois, titres des jours (« 1er ») et années sous l\'axe restent justes')
def f86(nav):
    constats = []
    for date_tel, fuseau in (('2027-01-01T12:00:00Z', None), ('2027-03-01T09:00:00Z', None), ('2027-03-31T18:00:00Z', None), ('2028-02-29T12:00:00Z', None),
                             ('2026-10-25T00:30:00Z', 'Europe/Paris'), ('2027-03-28T00:30:00Z', 'Europe/Paris')):
        # Selon la date, le tracé tient dans l'année en cours (pas d'année sous l'axe) ou en sort (année écrite).
        s = Session(nav, **({'timezone_id': fuseau} if fuseau else {}))
        s.page.clock.set_fixed_time(date_tel)                      # la date du téléphone, figée ; les minuteries tournent normalement
        p = s.ouvrir(); s.choisir('c50')
        liste = semer(s, jeu_progression()); jour0 = jour_du_telephone(p)
        verifier(jour0.isoformat() == date_tel[:10], f'la date du téléphone devait être le {date_tel[:10]} : {jour0}')
        e = ouvrir_progression(s)
        A = progression_attendue(liste, jour0)
        verifier(memes_seances(e['seances'], A['seances']) and len(A['seances']) == 8 and e['choisie'] == jour0.isoformat(), f'{date_tel} : séances {resume_seances(e["seances"])}, attendu {resume_seances(A["seances"])}')
        # Titres des jours : jour de la semaine, « 1er » le premier du mois, mois en toutes lettres, année.
        titres = dict(p.eval_on_selector_all('#liste-series [data-jour]', "els => els.map(e => [e.dataset.jour, e.querySelector('h3').innerText])"))
        for x in liste:
            d = jour0 - datetime.timedelta(days=x['ilya'])
            attendu = f'{JOURS_FR[d.weekday()]} {"1er" if d.day == 1 else d.day} {MOIS_FR[d.month - 1]} {d.year}'
            verifier(attendu in titres.get(d.isoformat(), ''), f'{date_tel} : titre du {d.isoformat()} : « {titres.get(d.isoformat())} », attendu « {attendu} »')
        lecture = p.inner_text('#evo-lecture')
        verifier(porte_date(lecture, jour0), f'{date_tel} : lecture « {lecture} »')
        # La ligne d'une série écrit sa date comme le titre de son jour : « 1er mars, 10:00 » sous « lundi 1er mars 2027 ».
        ligne = p.inner_text(f'#liste-series [data-jour="{jour0.isoformat()}"] .titre')
        verifier(porte_date(ligne, jour0, False), f'{date_tel} : ligne de la série du jour « {ligne} »')

        def axe(debut, fin, quoi):
            # Sous l'axe : le jour et le mois, avec l'année dès que le tracé sort de l'année en cours.
            dates = p.eval_on_selector_all('#courbe-groupement .dates span', 'els => els.map(e => e.textContent)')
            avec_an = debut.year != jour0.year or (fin or jour0).year != jour0.year
            verifier(porte_date(dates[0], debut, avec_an) and (str(debut.year) in dates[0]) == avec_an and ((dates[1] == 'aujourd\'hui') if fin is None else (porte_date(dates[1], fin, avec_an) and (str(fin.year) in dates[1]) == avec_an)),
                     f'{date_tel}, {quoi} : dates sous l\'axe {dates}, attendu du {debut} à {fin or "aujourd’hui"}, année écrite : {avec_an}')
            nom_lu = p.get_attribute('#courbe-groupement .trace-courbe', 'aria-label')
            verifier('..' not in nom_lu and ((str(debut.year) in nom_lu) == avec_an), f'{date_tel}, {quoi} : nom lu « {nom_lu} »')
            return dates

        dates_tout = axe(jour0 - datetime.timedelta(days=40), jour0, 'tout')
        comptes = []
        for nom, mois in (('1m', 1), ('3m', 3)):
            p.tap(f'[data-periode="{nom}"]'); p.wait_for_timeout(120)
            ev = s.etat()['progression']; Am = progression_attendue(liste, jour0, mois=mois)
            du = mois_avant(jour0, mois); large = (jour0 - du).days
            pts = points_dessines(p, 'groupement')
            verifier(memes_seances(ev['seances'], Am['seances']) and len(Am['seances']) == (6 if mois == 1 else 8), f'{date_tel}, vue {nom} depuis le {du} : séances {resume_seances(ev["seances"])}, attendu {resume_seances(Am["seances"])}')
            verifier(all(abs(pt['x'] - 100 * (large - q['ilya']) / large) < 0.02 for pt, q in zip(pts, Am['seances'])), f'{date_tel}, vue {nom} : places en largeur {[pt["x"] for pt in pts]}')
            axe(du, None, f'vue {nom}')
            comptes.append(f'{nom} depuis le {du.isoformat()} : {len(Am["seances"])} séances')
        verifier(not re.search(r'NaN|undefined|Invalid', p.inner_text('main')), f'{date_tel} : texte illisible à l\'écran')
        s.sans_erreur(); s.fermer()
        constats.append(f'{date_tel[:10]}{" à Paris" if fuseau else ""} (axe « {dates_tout[0]} » à « {dates_tout[1]} » ; {" ; ".join(comptes)})')
    # Un téléphone en juin 2027 dont toutes les séances datent de l'automne 2026 : le tracé tient dans une seule année, mais ce
    # n'est pas l'année en cours. L'année est écrite sous l'axe ; les vues par mois disent qu'elles sont vides.
    s = Session(nav); s.page.clock.set_fixed_time('2027-06-15T12:00:00Z'); p = s.ouvrir(); s.choisir('c50')
    anciennes = jeu_progression()
    for x in anciennes:
        x['ilya'] += 200
    semer(s, anciennes); jour0 = jour_du_telephone(p)
    e = ouvrir_progression(s); A = progression_attendue(anciennes, jour0)
    premier, dernier = jour0 - datetime.timedelta(days=240), jour0 - datetime.timedelta(days=200)
    dates = p.eval_on_selector_all('#courbe-groupement .dates span', 'els => els.map(e => e.textContent)')
    nom_lu = p.get_attribute('#courbe-groupement .trace-courbe', 'aria-label')
    verifier(memes_seances(e['seances'], A['seances']) and len(A['seances']) == 8 and premier.year == dernier.year == 2026 and porte_date(dates[0], premier) and porte_date(dates[1], dernier) and '2026' in nom_lu and '..' not in nom_lu,
             f'séances de l\'an passé : dates sous l\'axe {dates}, nom lu « {nom_lu} »')
    p.tap('[data-periode="3m"]'); p.wait_for_timeout(120)
    verifier('Aucune séance depuis trois mois' in p.inner_text('#evo-vide') and p.query_selector('#evo-records'), f'vue 3 mois sans séance : « {p.inner_text("#evo-vide")} »')
    s.sans_erreur(); s.fermer()
    constats.append(f'2027-06-15, séances de l\'automne 2026 (axe « {dates[0]} » à « {dates[1]} », avec l\'année)')
    return ' · '.join(constats), None


# --- Ce que l'appli garde, et le chemin vers les courbes (1.0 bêta 10) -------------------------------------------------------
# Trois remarques du tireur après la bêta 9 : un bouton de l'onglet Progression laissait croire à une seconde étape ; depuis le
# résultat, rien ne menait aux courbes ; rien ne montrait que les séries étaient gardées.

GARDEE = 'Série gardée. Ta progression est à jour.'
ESSAI_GARDE = 'Essai gardé. Il ne compte pas dans ta progression.'


@essai('F87', 'Progression vide : rien à y faire', 'Sans série, l\'onglet Progression ne porte aucun bouton : il dit que les courbes viendront toutes seules et que le tir se lance dans l\'onglet Tir ; une série gardée depuis l\'onglet Tir suffit à ouvrir les courbes ; rien ne déborde à 320 px avec un texte à 200 %')
def f87(nav):
    ph = photos()
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    e = ouvrir_progression(s)
    texte = ' '.join(p.inner_text('main .vide').split())
    verifier(e['series'] == 0 and 'Aucune série pour l\'instant.' in texte and 'toutes seules' in texte and 'onglet Tir' in texte, f'phrase de l\'écran vide : « {texte} »')
    boutons = p.eval_on_selector_all('main button, main a, main [role=button], main input', 'els => els.map(e => e.id || e.textContent.trim())')
    verifier(boutons == [], f'l\'écran vide ne doit porter aucun bouton (il laissait croire à une seconde étape) : {boutons}')
    preuve = s.capture('F87_progression_vide')
    # Le seul chemin : l'onglet Tir. Une série gardée là, sans rien toucher dans l'onglet Progression, ouvre les courbes.
    toucher_onglet(p, 'tir')
    n = serie_photo(s, ph['dossier'] / 'biais.png')
    e = ouvrir_progression(s)
    verifier(e['series'] == 1 and len(e['seances']) == 1 and e['seances'][0]['impacts'] == n and p.query_selector('#evolution') and not p.query_selector('main .vide'),
             f'une série gardée depuis l\'onglet Tir doit suffire à ouvrir la progression : {e}')
    s.sans_erreur(); s.fermer()
    s = Session(nav, viewport={'width': 320, 'height': 568}); p = s.ouvrir(); s.choisir('c50'); ouvrir_progression(s)
    p.add_style_tag(content='html { font-size: 200% !important; }'); p.wait_for_timeout(120)
    verifier(depasse(p) <= 1, f'320 px, texte à 200 % : l\'écran vide déborde en largeur de {depasse(p)} points')
    s.sans_erreur(); s.fermer()
    return f'écran vide : « {texte} », aucun bouton ; une série de {n} impacts gardée depuis l\'onglet Tir ouvre une séance ; rien ne déborde à 320 px et 200 %', preuve


@essai('F88', 'Résultat : la série est gardée, et l\'écran le dit', 'Après « Terminer », après une photo validée ou une série interrompue reprise, le résultat dit que la série est gardée, et c\'est vrai dans les données du téléphone ; un tir simulé dit qu\'il ne compte pas dans la progression ; la phrase n\'est montrée qu\'une fois et seulement pour la série qu\'on vient de garder ; sans stockage, l\'écran dit que la série sera perdue')
def f88(nav):
    ph = photos()
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    # 1. Tir simulé : gardé, mais hors de la progression.
    s.essai_pret(); s.tirer(3); s.terminer()
    dit = p.inner_text('#serie-gardee').strip()
    series, impacts = lire_fiches(s, 'series'), lire_fiches(s, 'impacts')
    verifier(dit == ESSAI_GARDE and p.get_attribute('#serie-gardee', 'role') == 'status', f'après un tir simulé : « {dit} »')
    verifier(len(series) == 1 and series[0]['simule'] and len(impacts) == 3 and {m['serie_id'] for m in impacts} == {series[0]['id']}, f'l\'écran dit « gardé » : la base devait contenir la série et ses 3 impacts ({len(series)} série, {len(impacts)} impacts)')
    verifier(p.evaluate("document.getElementById('serie-gardee').getBoundingClientRect().bottom <= document.getElementById('trace').getBoundingClientRect().top + 1"), 'la phrase doit se lire avant le tracé')
    messages = p.eval_on_selector_all('main .message', 'els => els.map(e => e.innerText.trim())')
    verifier(p.query_selector('#bandeau-simule #serie-gardee') is not None and len(messages) == 1 and messages[0].startswith('Tir simulé'), f'un tir simulé doit porter un seul message, celui du bandeau « Tir simulé », complété : {messages}')
    e = ouvrir_progression(s)
    verifier(e['seances'] == [], f'un tir simulé ne compte pas : {e["seances"]}')
    simule = series[0]['id']
    # Montrée une fois : la série rouverte depuis l'historique, puis la page rechargée, ne la redisent pas.
    p.tap(f'#liste-series [data-serie="{simule}"]'); p.wait_for_selector('#val-impacts')
    verifier(not p.query_selector('#serie-gardee'), 'la phrase revient quand on rouvre une série déjà gardée')
    p.reload(); p.wait_for_selector('#val-impacts')
    verifier(not p.query_selector('#serie-gardee'), 'la phrase revient après un rechargement de la page')
    # 2. Vraie série, d'après une photo : gardée, et la progression est réellement à jour.
    n = serie_photo(s, ph['dossier'] / 'biais.png')
    dit = p.inner_text('#serie-gardee').strip()
    verifier(dit == GARDEE, f'après une photo validée : « {dit} »')
    verifier(p.evaluate("document.getElementById('serie-gardee').getBoundingClientRect().bottom <= document.getElementById('trace').getBoundingClientRect().top + 1"), 'la phrase « Série gardée » doit se lire avant le tracé')
    preuve = s.capture('F88_serie_gardee')
    vraies = [x for x in lire_fiches(s, 'series') if not x['simule']]
    e = ouvrir_progression(s)
    verifier(len(vraies) == 1 and len(e['seances']) == 1 and e['seances'][0]['impacts'] == n, f'l\'écran dit que la progression est à jour : {e["seances"]}')
    # 3. Série interrompue, gardée depuis l'accueil.
    ecrire_reglage(s, 'brouillon', {'id': 'serie-interrompue-b10', 'cibleId': 'c50', 'simule': False, 'debut_le': datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z'), 'reperage': 'auto', 'echelle': 0.8,
                                    'centre': {'x': 240, 'y': 240}, 'impacts': [{'xMm': 5, 'yMm': 3, 't': 1000}, {'xMm': -8, 'yMm': 10, 't': 4000}]})
    p.evaluate("location.hash = '#/tir'"); p.reload(); p.wait_for_selector('#btn-brouillon-voir')
    p.tap('#btn-brouillon-voir'); p.wait_for_selector('#val-impacts')
    dit = p.inner_text('#serie-gardee').strip()
    verifier(dit == GARDEE and len([x for x in lire_fiches(s, 'series') if not x['simule']]) == 2, f'série interrompue gardée depuis l\'accueil : « {dit} »')
    s.sans_erreur(); s.fermer()
    # 4. Enregistrement lent, écran quitté avant la fin : la phrase attend sa série, et elle seule.
    s = Session(nav); s.ctx.add_init_script(RETARDS); p = s.ouvrir(); s.choisir('c50')
    ancienne = semer(s, [serie_voulue(3, n=4, groupement=30)])[0]['id']
    s.essai_pret(); s.tirer(2)
    p.evaluate("window.__lent = { tout: 700 }"); p.tap('#btn-terminer'); p.wait_for_timeout(200); p.go_back()
    p.wait_for_function("(document.querySelector('main h1') || {}).textContent === 'Tir'")
    p.evaluate("window.__lent = {}"); calme(p)
    nouvelles = [x['id'] for x in lire_fiches(s, 'series') if x['id'] != ancienne]
    verifier(len(nouvelles) == 1 and not p.query_selector('#serie-gardee'), f'série gardée pendant qu\'on quittait l\'écran : {len(nouvelles)} nouvelle série, phrase sur l\'accueil : {p.query_selector("#serie-gardee") is not None}')
    ouvrir_progression(s); p.tap(f'#liste-series [data-serie="{ancienne}"]'); p.wait_for_selector('#val-impacts')
    verifier(not p.query_selector('#serie-gardee'), 'la phrase d\'une série s\'affiche sur le résultat d\'une autre, plus ancienne')
    ouvrir_progression(s); p.tap(f'#liste-series [data-serie="{nouvelles[0]}"]'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#serie-gardee').strip() == ESSAI_GARDE, 'la série gardée pendant qu\'on quittait l\'écran doit le dire quand on ouvre enfin son résultat')
    s.sans_erreur(); s.fermer()
    # 5. Sans stockage (navigation privée) : dire « gardée » serait faux.
    s = Session(nav); s.page.add_init_script("Object.defineProperty(window, 'indexedDB', { get: () => undefined });")
    p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2); s.terminer()
    perdu = p.inner_text('#serie-non-gardee').strip()
    verifier(not p.query_selector('#serie-gardee') and 'perdue à la fermeture' in perdu and 'Safari ou Chrome' in perdu and 'alerte' in p.get_attribute('#serie-non-gardee', 'class'), f'sans stockage : « {perdu} »')
    # L'avertissement reste à chaque ouverture de ce résultat : la série n'est toujours pas gardée.
    p.tap('#btn-courbes'); p.wait_for_function("window.tir.etat().route === '#/progression'"); p.go_back(); p.wait_for_selector('#val-impacts')
    verifier(p.query_selector('#serie-non-gardee') is not None and not p.query_selector('#serie-gardee'), 'sans stockage : l\'avertissement du résultat disparaît après un aller et retour')
    s.sans_erreur(); s.fermer()
    return (f'tir simulé : « {ESSAI_GARDE} », 1 série et 3 impacts lus dans la base, aucune séance comptée ; photo de {n} impacts : « {GARDEE} », 1 séance ; série interrompue reprise : même phrase ; '
            f'phrase absente quand on rouvre la série ou qu\'on recharge ; série gardée pendant qu\'on quittait l\'écran : phrase sur son résultat seulement ; sans stockage : « {perdu} »'), preuve


def place_courbes(p):
    return p.eval_on_selector('#btn-courbes', """(e) => { const r = e.getBoundingClientRect(), t = document.querySelector('main h1'), h = t.getBoundingClientRect();
        return { texte: e.textContent.trim(), balise: e.tagName, gauche: r.left, droite: r.right, haut: r.top, bas: r.bottom, titre: h.top,
                 avant: !!(e.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING), icone: !!e.querySelector('svg[aria-hidden="true"]') }; }""")


@essai('F89', 'Résultat : « Mes courbes » ramène aux courbes', 'En haut du résultat, au-dessus du titre, un bouton « Mes courbes » : après un tir comme depuis l\'historique, un toucher ou la touche Entrée ouvre l\'onglet Progression ; la séance qu\'on regardait reste choisie ; le bouton fait au moins 44 px et tient à 320 px avec un texte à 200 %')
def f89(nav):
    s, p, liste, jour0 = session_progression(nav)
    # 1. Juste après un tir.
    s.essai_pret(); s.tirer(3); s.terminer()
    b = place_courbes(p)
    verifier(b['texte'] == 'Mes courbes' and b['balise'] == 'BUTTON' and b['icone'], f'bouton attendu : « Mes courbes », avec sa flèche : {b}')
    verifier(b['avant'] and b['bas'] <= b['titre'] + 1 and 0 <= b['haut'] < 100, f'le bouton doit être au-dessus du titre, visible sans faire défiler : {b}')
    verifier(b['bas'] - b['haut'] >= 44 and b['droite'] - b['gauche'] >= 44, f'cible du doigt trop petite : {b["droite"] - b["gauche"]:.0f} × {b["bas"] - b["haut"]:.0f}')
    verifier(p.get_attribute('nav a[href="#/progression"]', 'aria-current') == 'page', 'le résultat reste rangé sous l\'onglet Progression')
    preuve = s.capture('F89_mes_courbes')
    p.tap('#btn-courbes'); p.wait_for_function("window.tir.etat().route === '#/progression'"); p.wait_for_selector('#courbe-groupement .trace-courbe')
    verifier(titre_ecran(p) == 'Progression' and len(points_dessines(p, 'groupement')) == 8, f'« Mes courbes » doit ouvrir les courbes : écran « {titre_ecran(p)} »')
    # Le retour du navigateur ramène au résultat : « Mes courbes » avance, il ne remplace pas.
    p.go_back(); p.wait_for_selector('#val-impacts')
    verifier(p.query_selector('#btn-courbes') is not None, 'le retour du navigateur doit ramener au résultat')
    # 2. Depuis l'historique : une séance choisie sur la courbe, une de ses séries ouverte, puis « Mes courbes ».
    ouvrir_progression(s)
    toucher_courbe(p, 'groupement', 30); avant = s.etat()['progression']['choisie']
    verifier(avant and avant != jour0.isoformat(), f'une séance ancienne devait être choisie : {avant}')
    p.tap(f'#liste-series [data-jour="{avant}"] [data-serie]'); p.wait_for_selector('#val-impacts')
    verifier(place_courbes(p)['texte'] == 'Mes courbes', 'bouton absent du résultat ouvert depuis l\'historique')
    # 3. Au clavier : le bouton prend le curseur et obéit à Entrée.
    p.focus('#btn-courbes'); p.keyboard.press('Enter'); p.wait_for_function("window.tir.etat().route === '#/progression'"); p.wait_for_selector('#courbe-groupement .trace-courbe')
    apres = s.etat()['progression']['choisie']
    verifier(apres == avant, f'la séance qu\'on regardait doit rester choisie : {avant} avant, {apres} après')
    # 4. Depuis un record.
    p.tap('#evo-records [data-record]'); p.wait_for_selector('#val-impacts')
    p.tap('#btn-courbes'); p.wait_for_function("window.tir.etat().route === '#/progression'")
    s.sans_erreur(); s.fermer()
    # 5. Petit écran, gros texte : le bouton reste entier, au-dessus du titre, et rien ne déborde.
    s = Session(nav, viewport={'width': 320, 'height': 568}); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(2); s.terminer()
    p.add_style_tag(content='html { font-size: 200% !important; }'); p.wait_for_timeout(150)
    g = place_courbes(p)
    verifier(depasse(p) <= 1 and g['gauche'] >= 0 and g['droite'] <= 321 and g['bas'] <= g['titre'] + 1, f'320 px, texte à 200 % : débordement de {depasse(p)} points, bouton {g}')
    p.tap('#btn-courbes'); p.wait_for_function("window.tir.etat().route === '#/progression'")
    s.sans_erreur(); s.fermer()
    return (f'bouton « Mes courbes » de {b["droite"] - b["gauche"]:.0f} × {b["bas"] - b["haut"]:.0f} px au-dessus du titre ; après un tir il ouvre les 8 séances ; depuis l\'historique, au clavier, la séance du {avant} reste choisie ; '
            f'le retour du navigateur ramène au résultat ; à 320 px et 200 % il tient (de {g["gauche"]:.0f} à {g["droite"]:.0f} px)'), preuve


def impacts_vignette(p, selecteur):
    """Les impacts dessinés dans une vignette : place en millimètres (celle du dessin), taille et place à l'écran."""
    return p.eval_on_selector(selecteur, """(v) => { const c = v.getBoundingClientRect();
        return { cote: c.width, textes: v.querySelectorAll('svg text').length,
                 points: [...v.querySelectorAll('svg circle[fill="var(--c-impact)"]')].map((e) => { const r = e.getBoundingClientRect();
                   return { x: Number(e.getAttribute('cx')), y: Number(e.getAttribute('cy')), large: r.width,
                            dedans: r.left + r.width / 2 >= c.left && r.left + r.width / 2 <= c.right && r.top + r.height / 2 >= c.top && r.top + r.height / 2 <= c.bottom }; }) }; }""")


def memes_impacts(vus, attendus):
    a = sorted((round(m['xMm'], 2), round(m['yMm'], 2)) for m in attendus)
    b = sorted((round(m['x'], 2), round(m['y'], 2)) for m in vus)
    return len(a) == len(b) and all(abs(x[0] - y[0]) < 0.011 and abs(x[1] - y[1]) < 0.011 for x, y in zip(a, b))


def temps_progression(p):
    """Temps entre le toucher de l'onglet Progression et l'écran dessiné (liste comprise), en millisecondes."""
    p.wait_for_function("!document.querySelector('.sourd')")
    return p.evaluate("""() => new Promise((ok) => { const t0 = performance.now();
        const fini = () => { if (document.querySelector('#liste-series [data-serie]')) requestAnimationFrame(() => requestAnimationFrame(() => ok(performance.now() - t0))); else setTimeout(fini, 5); };
        document.querySelector('nav a[href="#/progression"]').click(); fini(); })""")


@essai('F90', 'Vignettes : chaque série montre ses impacts', 'Dans « Dernière série » (onglet Tir) et dans l\'historique (onglet Progression), la vignette d\'une série porte ses propres impacts, aux bonnes places, assez gros pour se voir, sans numéros ; le tracé du résultat garde ses numéros ; une liste de 300 séries s\'affiche sans attente')
def f90(nav):
    liste = [serie_voulue(9, n=3, groupement=40, centre=(10, -5)), serie_voulue(6, n=5, groupement=60, centre=(-20, 15)), serie_voulue(2, n=10, groupement=90, centre=(70, -60)),
             serie_voulue(1, n=4, groupement=25, simule=True), serie_voulue(0, n=1, groupement=0, centre=(3, 4)), serie_voulue(4, n=6, groupement=30, cible_id='pistolet-10m', arme=ARME_B)]
    s, p, liste, jour0 = session_progression(nav, liste)
    # 1. Onglet Tir : « Dernière série » est celle du jour, avec son impact.
    p.reload(); p.wait_for_selector('section[aria-label="Dernière série"] .vignette')
    d = impacts_vignette(p, 'section[aria-label="Dernière série"] .vignette')
    verifier(memes_impacts(d['points'], liste[4]['impacts']) and d['textes'] == 0, f'« Dernière série » : {d["points"]}, attendu {liste[4]["impacts"]}')
    # 2. Historique : chaque ligne porte les impacts de sa série, et d'elle seule.
    ouvrir_progression(s)
    tailles = []
    for x in liste:
        v = impacts_vignette(p, f'#liste-series [data-serie="{x["id"]}"] .vignette')
        verifier(memes_impacts(v['points'], x['impacts']), f'série de {x["n"]} impacts : la vignette en montre {len(v["points"])}, ou pas aux bonnes places')
        verifier(v['textes'] == 0, 'une vignette ne doit pas porter de numéros : ils sont illisibles à cette taille')
        verifier(all(q['dedans'] for q in v['points']), f'série de {x["n"]} impacts : un impact sort de la vignette')
        verifier(all(3.5 <= q['large'] <= v['cote'] / 3 for q in v['points']), f'série de {x["n"]} impacts : taille des points à l\'écran {[round(q["large"], 1) for q in v["points"]]} px pour une vignette de {v["cote"]:.0f} px')
        tailles += [q['large'] for q in v['points']]
    deux = [impacts_vignette(p, f'#liste-series [data-serie="{liste[i]["id"]}"] .vignette')['points'] for i in (0, 1)]
    verifier(deux[0] != deux[1], 'deux séries différentes portent la même vignette')
    preuve = s.capture('F90_vignettes', pleine=True)
    # 3. Le tracé du résultat, lui, garde ses numéros.
    p.tap(f'#liste-series [data-serie="{liste[1]["id"]}"]'); p.wait_for_selector('#val-impacts')
    verifier(len(p.query_selector_all('#trace svg text')) == 5 and len(p.query_selector_all('#trace svg circle[fill="var(--c-impact)"]')) == 5, 'le tracé du résultat doit garder ses 5 impacts numérotés')
    # 4. La page « Ta cible » montre des cibles neuves : aucun impact.
    p.evaluate("location.hash = '#/cible'"); p.wait_for_selector('[data-cible] .vignette')
    verifier(len(p.query_selector_all('[data-cible] .vignette svg circle[fill="var(--c-impact)"]')) == 0, 'la page des cibles ne doit montrer aucun impact')
    s.sans_erreur(); s.fermer()
    # 5. Longue liste : 300 séries de 10 impacts. Une lecture par série ferait attendre ; tout est lu d'un coup.
    grosse = [serie_voulue(i % 150, n=10, groupement=40 + i % 50, heure=8 + i % 10, minute=i % 60, centre=(i % 30, -(i % 20))) for i in range(300)]
    s, p, grosse, jour0 = session_progression(nav, grosse)
    ms = temps_progression(p)
    dessines = p.evaluate("document.querySelectorAll('#liste-series .vignette svg circle[fill=\"var(--c-impact)\"]').length")
    verifier(len(p.query_selector_all('#liste-series [data-serie]')) == 300 and dessines == 3000, f'300 séries de 10 impacts : {dessines} impacts dessinés')
    verifier(ms < 2500, f'300 séries : l\'onglet Progression met {ms:.0f} ms à s\'afficher')
    toucher_onglet(p, 'tir')
    cdp = p.context.new_cdp_session(p); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    lent = temps_progression(p)
    cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
    verifier(lent < 8000, f'300 séries, processeur ralenti 4 fois : {lent:.0f} ms')
    s.sans_erreur(); s.fermer()
    return (f'6 séries (1 à 10 impacts, dont une simulée et une sur une autre cible) : chaque vignette porte ses impacts aux bonnes places, de {min(tailles):.1f} à {max(tailles):.1f} px, sans numéro ; '
            f'le tracé du résultat garde ses numéros ; 300 séries et 3 000 impacts : écran dessiné en {ms:.0f} ms, {lent:.0f} ms avec un processeur ralenti 4 fois'), preuve


@essai('F91', 'Série refusée par le stockage : photo et série interrompue', 'Quand le téléphone refuse de garder une série d\'après photo, ou une série interrompue reprise depuis l\'accueil : une feuille le dit et dit quoi faire, les impacts restent à l\'écran, le bouton obéit de nouveau, et la série se garde une fois la place revenue ; aucune phrase « gardée » tant que ce n\'est pas vrai')
def f91(nav):
    ph = photos()
    # 1. Photo analysée, « Valider » refusé par le stockage.
    s = Session(nav); s.ctx.add_init_script(REFUS); p = s.ouvrir(); s.choisir('c50')
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir'); donner_photo(s, ph['dossier'] / 'biais.png')
    n = len(etat_photo(s)['impacts'])
    p.evaluate("window.__refus = 'series'")
    p.tap('#btn-photo-valider'); p.wait_for_selector('[role=dialog]', timeout=8000)
    feuille = ' '.join(p.inner_text('[role=dialog]').split())
    verifier('pas pu être gardée' in feuille and 'toujours là' in feuille and 'Valider' in feuille, f'feuille après une photo refusée : « {feuille[:160]} »')
    verifier('manque de place' in feuille and '(essai)' not in feuille, f'la feuille doit dire la cause en clair, sans le texte brut de l\'erreur du navigateur : « {feuille[:200]} »')
    verifier(lire_fiches(s, 'series') == [] and lire_fiches(s, 'impacts') == [] and not p.query_selector('#serie-gardee'), 'rien ne doit être gardé, ni dit gardé')
    preuve = s.capture('F91_photo_refusee')
    p.tap('[role=dialog] [data-action="fermer"]'); p.wait_for_selector('[role=dialog]', state='detached')
    verifier(len(etat_photo(s)['impacts']) == n and p.get_attribute('#btn-photo-valider', 'aria-disabled') != 'true', f'après la feuille : {len(etat_photo(s)["impacts"])} impacts sur {n}, « Valider » éteint : {p.get_attribute("#btn-photo-valider", "aria-disabled")}')
    p.evaluate("window.__refus = null"); p.wait_for_timeout(450)
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    gardees = lire_fiches(s, 'series')
    verifier(p.inner_text('#serie-gardee').strip() == GARDEE and len(gardees) == 1 and gardees[0]['nb_impacts'] == n and p.inner_text('#val-impacts').strip() == str(n), f'place revenue : la série de {n} impacts doit être gardée, une fois')
    autres = [x for x in s.erreurs if 'Plus de place' not in x]
    verifier(not autres, f'erreurs autres que le refus voulu : {autres[:3]}'); s.fermer()
    # 2. Série interrompue reprise depuis l'accueil, refusée par le stockage.
    s = Session(nav); s.ctx.add_init_script(REFUS); p = s.ouvrir(); s.choisir('c50')
    ecrire_reglage(s, 'brouillon', {'id': 'serie-interrompue-f91', 'cibleId': 'c50', 'simule': False, 'debut_le': datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z'), 'reperage': 'auto', 'echelle': 0.8,
                                    'centre': {'x': 240, 'y': 240}, 'impacts': [{'xMm': 5, 'yMm': 3, 't': 1000}, {'xMm': -8, 'yMm': 10, 't': 4000}]})
    p.evaluate("location.hash = '#/tir'"); p.reload(); p.wait_for_selector('#btn-brouillon-voir')
    p.evaluate("window.__refus = 'series'")
    p.tap('#btn-brouillon-voir'); p.wait_for_selector('[role=dialog]', timeout=8000)
    feuille2 = ' '.join(p.inner_text('[role=dialog]').split())
    verifier('pas pu être gardée' in feuille2 and 'attend' in feuille2 and 'manque de place' in feuille2 and '(essai)' not in feuille2, f'feuille après une série interrompue refusée : « {feuille2[:200]} »')
    p.tap('[role=dialog] [data-action="fermer"]'); p.wait_for_selector('[role=dialog]', state='detached')
    verifier('2 impacts' in p.inner_text('#brouillon') and p.get_attribute('#btn-brouillon-voir', 'aria-busy') != 'true' and lire_fiches(s, 'series') == [], 'la série interrompue doit rester proposée, son bouton prêt, et rien n\'être gardé')
    p.evaluate("window.__refus = null"); p.wait_for_timeout(450)
    p.tap('#btn-brouillon-voir'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#serie-gardee').strip() == GARDEE and len(lire_fiches(s, 'series')) == 1, 'place revenue : la série interrompue doit se garder')
    autres = [x for x in s.erreurs if 'Plus de place' not in x]
    verifier(not autres, f'erreurs autres que le refus voulu : {autres[:3]}'); s.fermer()
    # 3. Photo refusée alors qu'on a déjà quitté l'écran : aucune feuille ailleurs, le prochain écran dessiné le dit, la photo attend.
    s = Session(nav); s.ctx.add_init_script(RETARDS); s.ctx.add_init_script(REFUS); p = s.ouvrir(); s.choisir('c50')
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir'); donner_photo(s, ph['dossier'] / 'biais.png')
    n3 = len(etat_photo(s)['impacts'])
    p.evaluate("window.__refus = 'series'; window.__lent = { tout: 500 }")
    p.tap('#btn-photo-valider'); p.wait_for_timeout(150); p.tap('nav a[href="#/materiel"]')
    p.wait_for_function("(document.querySelector('main h1') || {}).textContent === 'Matériel'", timeout=20000)
    p.evaluate("window.__lent = {}"); calme(p)
    verifier(not p.query_selector('[role=dialog]') and titre_ecran(p) == 'Matériel', 'aucune feuille ne doit s\'ouvrir sur un autre écran que celui de la photo')
    # Le premier écran dessiné après le refus le dit : celui où l'on vient d'arriver s'il n'était pas encore dessiné, sinon le suivant.
    annonces = lambda: [' '.join(m.split()) for m in p.eval_on_selector_all('main .message', 'els => els.map(e => e.innerText)') if 'pas pu être gardée' in m]
    dit, ou = annonces(), 'Matériel'
    if not dit:
        toucher_onglet(p, 'progression'); dit, ou = annonces(), 'Progression'
    verifier(len(dit) == 1 and 'Analyser une photo' in dit[0] and lire_fiches(s, 'series') == [], f'écran quitté pendant un enregistrement refusé : ni Matériel ni l\'écran suivant ne le disent ({dit})')
    p.evaluate("window.__refus = null"); p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-valider')
    verifier(len(etat_photo(s)['impacts']) == n3, f'la photo et ses {n3} impacts devaient attendre : {len(etat_photo(s)["impacts"])}')
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#serie-gardee').strip() == GARDEE and len(lire_fiches(s, 'series')) == 1, 'la photo qui attendait doit se garder une fois la place revenue')
    autres = [x for x in s.erreurs if 'Plus de place' not in x]
    verifier(not autres, f'erreurs autres que le refus voulu : {autres[:3]}'); s.fermer()
    return (f'photo de {n} impacts refusée : « {feuille[:110]}… », impacts toujours là, gardée au second essai ; série interrompue refusée : « {feuille2[:60]}… », toujours proposée, gardée ensuite ; '
            f'écran quitté pendant le refus : l\'écran {ou} dit « {dit[0]} », la photo attend et se garde'), preuve


PHRASE_MAL_VUE = ("Petits trous et rien de clair derrière\u00a0: je les vois mal, il peut en manquer beaucoup. "
                  "La prochaine fois, glisse une feuille claire et unie derrière la cible.")


@essai('F92', 'Photo : l\'appli dit quand elle voit mal les trous', 'Petits trous et rien de clair derrière le carton : une alerte le dit entre le compte et la photo, avec le conseil de la feuille claire ; elle ne paraît ni pour de gros trous sur fond sombre, ni pour de petits trous avec du clair derrière ; elle suit la taille des trous vus, pas celle indiquée')
def f92(nav):
    ph = photos(); v = ph['verite']['petits_sombres']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir'); donner_photo(s, ph['dossier'] / 'petits_sombres.png')
    e = etat_photo(s)
    verifier(e['analyse']['fondSombre'] is True and 0 < e['trouVuMm'] <= 6.9, f'carton à fond sombre {e["analyse"]["fondSombre"]}, trous vus de {e["trouVuMm"]} mm')
    verifier(e['malVue'] is True and p.is_visible('#photo-mal-vue'), f'l\'alerte « je vois mal les trous » doit être affichée ({e["malVue"]})')
    texte = p.inner_text('#photo-mal-vue').strip()
    verifier(texte == PHRASE_MAL_VUE, f'texte de l\'alerte : « {texte} »')
    verifier(p.get_attribute('#photo-mal-vue', 'role') == 'status' and 'alerte' in (p.get_attribute('#photo-mal-vue', 'class') or ''), 'alerte annoncée aux lecteurs d\'écran, avec la forme d\'une alerte')
    place = p.evaluate("""() => { const r = (q) => document.querySelector(q).getBoundingClientRect(); const a = r('#photo-mal-vue'), c = r('#photo-resume'), t = r('#photo-vue');
        return { sous: a.top >= c.bottom - 1, avant: a.bottom <= t.top + 1, hauteur: Math.round(a.height), photoVisible: t.bottom <= innerHeight }; }""")
    verifier(place['sous'] and place['avant'], f'l\'alerte doit être entre le compte et la photo : {place}')
    verifier(not depasse(p), f'rien ne doit dépasser de l\'écran : {depasse(p)}')
    preuve = s.capture('F92_photo_mal_vue')
    # Le tireur indique 9 mm : la proposition est refaite, mais les trous VUS restent petits. L'alerte reste. Retour à « Je ne sais pas » : aussi.
    p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300)
    verifier(etat_photo(s)['malVue'] is True and p.is_visible('#photo-mal-vue'), 'taille 9 mm indiquée pour de petits trous : l\'alerte doit rester')
    p.select_option('#photo-calibre', '0'); p.wait_for_timeout(300)
    n0 = len(etat_photo(s)['impacts'])
    # Une retouche ne la fait pas disparaître : elle parle de la photo.
    toucher_mm(s, 0, -40); p.wait_for_timeout(380)
    verifier(len(etat_photo(s)['impacts']) == n0 + 1 and p.is_visible('#photo-mal-vue'), 'après une retouche, l\'alerte doit rester')
    # Trous clairs de 9 mm : pas d'alerte. Gros trous sombres sur fond sombre : pas d'alerte, même si le tireur indique 5,6 mm.
    donner_photo(s, ph['dossier'] / 'biais.png')
    b = etat_photo(s)
    verifier(b['malVue'] is False and not p.is_visible('#photo-mal-vue'), f'trous clairs : aucune alerte attendue ({b["malVue"]})')
    donner_photo(s, ph['dossier'] / 'sombres.png')
    c = etat_photo(s)
    verifier(c['analyse']['fondSombre'] is True and c['trouVuMm'] > 6.9, f'photo « sombres » : fond sombre {c["analyse"]["fondSombre"]}, trous vus de {c["trouVuMm"]} mm')
    verifier(c['malVue'] is False and not p.is_visible('#photo-mal-vue'), 'gros trous sur fond sombre : aucune alerte attendue')
    p.select_option('#photo-calibre', '5.6'); p.wait_for_timeout(300)
    verifier(etat_photo(s)['malVue'] is False and not p.is_visible('#photo-mal-vue'), 'gros trous, taille 5,6 mm indiquée : toujours aucune alerte')
    # Petits trous clairs (du clair paraît derrière) : pas d'alerte.
    donner_photo(s, ph['dossier'] / 'amas.png')
    a = etat_photo(s)
    verifier(a['analyse']['fondSombre'] is False and 0 < a['trouVuMm'] <= 6.9, f'photo « amas » : fond sombre {a["analyse"]["fondSombre"]}, trous vus de {a["trouVuMm"]} mm')
    verifier(a['malVue'] is False and not p.is_visible('#photo-mal-vue'), 'petits trous clairs : aucune alerte attendue')
    # Deux gros trous sombres : aucune taille vue, donc aucune alerte (contre-essai B11-1). Le tireur indique .22 : elle paraît ;
    # il indique 9 mm : elle disparaît ; « Je ne sais pas » : toujours rien. L'alerte suit bien chaque changement de taille.
    donner_photo(s, ph['dossier'] / 'deux_sombres.png')
    d = etat_photo(s)
    verifier(d['analyse']['fondSombre'] is True and not d['trouVuMm'], f'photo « deux_sombres » : fond sombre {d["analyse"]["fondSombre"]}, taille vue {d["trouVuMm"]} (aucune attendue)')
    verifier(d['malVue'] is False and not p.is_visible('#photo-mal-vue'), 'deux trous, taille inconnue : aucune alerte attendue')
    suite = []
    for taille, attendu in (('5.6', True), ('9', False), ('4.5', True), ('0', False)):
        p.select_option('#photo-calibre', taille); p.wait_for_timeout(300)
        vu = etat_photo(s)['malVue']; suite.append(vu)
        verifier(vu is attendu and p.is_visible('#photo-mal-vue') is attendu, f'deux trous, taille {taille} indiquée : alerte {vu}, attendu {attendu}')
    # La ligne ne se coupe pas juste avant le deux-points (contre-essai B11-5).
    verifier('\u00a0:' in PHRASE_MAL_VUE, 'espace insécable attendue avant le deux-points')
    # Retour à la photo mal vue : l'alerte revient, la série se garde.
    donner_photo(s, ph['dossier'] / 'petits_sombres.png')
    verifier(p.is_visible('#photo-mal-vue'), 'retour à la photo mal vue : l\'alerte doit revenir')
    n = len(etat_photo(s)['impacts'])
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    verifier(p.inner_text('#val-impacts').strip() == str(n), f'série gardée : {p.inner_text("#val-impacts")} impacts pour {n}')
    s.sans_erreur(); s.fermer()
    return (f'petits trous sombres ({e["trouVuMm"]} mm vus, fond sombre) : alerte entre le compte et la photo ({place["hauteur"]} px de haut, photo entière à l\'écran : {place["photoVisible"]}), texte exact ; elle reste si 9 mm est indiqué et après une retouche ; '
            f'aucune alerte pour des trous clairs, pour de gros trous sombres ({c["trouVuMm"]} mm vus, même avec 5,6 mm indiqué), ni pour de petits trous clairs ({a["trouVuMm"]} mm vus) ; deux trous sans taille vue : aucune alerte, puis {suite} pour 5,6, 9, 4,5 mm et « Je ne sais pas » ; série de {n} impacts gardée', preuve)


@essai('F93', 'Photo : grande photo analysée en grand', 'Une photo de téléphone (2400 × 3200) est analysée avec 2600 points de grand côté, au lieu de 1600 ; ses petits trous sont proposés au bon endroit ; une photo plus petite n\'est pas agrandie ; sur un téléphone quatre fois plus lent, l\'analyse aboutit')
def f93(nav):
    ph = photos(); v = ph['verite']['grande']
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir')
    t0 = time.time(); donner_photo(s, ph['dossier'] / 'grande.png'); duree = time.time() - t0
    e = etat_photo(s)
    verifier(e['image'] == {'w': 1950, 'h': 2600}, f'photo de {v["w"]} × {v["h"]} analysée en {e["image"]}, attendu 1950 × 2600')
    p.select_option('#photo-calibre', '5.6'); p.wait_for_timeout(300)
    e = etat_photo(s)
    ecarts = [min(math.hypot(m['xMm'] - q['x'], m['yMm'] - q['y']) for m in e['impacts']) if e['impacts'] else 99 for q in v['impacts']]
    verifier(len(e['impacts']) == len(v['impacts']) and max(ecarts) < 1.5, f'{len(e["impacts"])} impacts proposés pour {len(v["impacts"])} trous de 5,6 mm, écart maximal {max(ecarts):.2f} mm')
    verifier(e['redresse'] is True and e['malVue'] is False, f'photo redressée et sans alerte attendue ({e["redresse"]}, {e["malVue"]})')
    verifier(not depasse(p), f'rien ne doit dépasser de l\'écran : {depasse(p)}')
    preuve = s.capture('F93_grande_photo')
    # Une photo plus petite que la limite garde sa taille.
    donner_photo(s, ph['dossier'] / 'biais.png')
    petite = etat_photo(s)['image']; vb = ph['verite']['biais']
    verifier(petite == {'w': vb['w'], 'h': vb['h']}, f'photo de {vb["w"]} × {vb["h"]} analysée en {petite} : elle ne doit pas changer de taille')
    s.sans_erreur(); s.fermer()
    # Téléphone lent : processeur ralenti quatre fois. L'analyse de la grande photo doit aboutir, la série se garder.
    s2 = Session(nav); p2 = s2.ouvrir(); s2.choisir('c50')
    p2.evaluate("location.hash = '#/photo'"); p2.wait_for_selector('#btn-photo-choisir')
    cdp = p2.context.new_cdp_session(p2); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    t1 = time.time(); donner_photo(s2, ph['dossier'] / 'grande.png'); lente = time.time() - t1
    cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
    verifier(len(etat_photo(s2)['impacts']) >= len(v['impacts']) - 1, f'processeur ralenti : {len(etat_photo(s2)["impacts"])} impacts pour {len(v["impacts"])} trous')
    p2.tap('#btn-photo-valider'); p2.wait_for_selector('#val-impacts')
    s2.sans_erreur(); s2.fermer()
    return (f'photo de {v["w"]} × {v["h"]} analysée en 1950 × 2600 : {len(e["impacts"])} impacts pour {len(v["impacts"])} trous de 5,6 mm, à {max(ecarts):.2f} mm au plus, en {duree:.1f} s sur l\'ordinateur d\'essai ; '
            f'photo de {vb["w"]} × {vb["h"]} laissée à sa taille ; processeur ralenti quatre fois : analyse finie en {lente:.1f} s, série gardée', preuve)


MESURE_COURBES = """() => { const r = (q) => { const e = document.querySelector(q); if (!e) return null; const b = e.getBoundingClientRect();
      return { haut: Math.round(b.top + scrollY), bas: Math.round(b.bottom + scrollY), gauche: Math.round(b.left), droite: Math.round(b.right), texte: e.innerText.trim(), classe: e.className }; };
    return { page: document.documentElement.scrollHeight, ecran: innerHeight, largeur: innerWidth, enHaut: r('#btn-courbes'), enBas: r('#btn-courbes-bas'), nouvelle: r('#btn-nouvelle'), supprimer: r('#btn-supprimer') }; }"""


@essai('F94', 'Résultat : « Mes courbes » aussi en bas de la série', 'Le même bouton « Mes courbes » est répété en bas de l\'écran d\'une série, au-dessus de « Nouvelle série » qui reste le bouton principal ; arrivé en bas, il est à l\'écran alors que celui du haut n\'y est plus ; il ramène aux courbes, en haut de Progression ; celui du haut marche toujours ; rien ne dépasse à 320 points')
def f94(nav):
    s = Session(nav); p = s.ouvrir(); s.choisir('c50')
    semer(s, [serie_voulue(j, groupement=40 + 3 * j, heure=15, centre=(4, 2)) for j in range(12)])
    p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]')
    ligne = p.locator('[data-serie]').nth(7); ligne.scroll_into_view_if_needed(); descendu = p.evaluate('Math.round(scrollY)')
    verifier(descendu > 844, f'la liste des séries doit obliger à descendre ({descendu} points)')
    p.wait_for_function("!document.querySelector('.sourd')"); ligne.tap(); p.wait_for_selector('#btn-courbes')
    m = p.evaluate(MESURE_COURBES)
    verifier(m['enBas'] is not None, 'un bouton « Mes courbes » est attendu en bas de la série')
    verifier(m['enHaut']['texte'] == 'Mes courbes' and m['enBas']['texte'] == 'Mes courbes', f'mêmes mots en haut et en bas : « {m["enHaut"]["texte"]} » et « {m["enBas"]["texte"]} »')
    verifier(m['enBas']['bas'] <= m['nouvelle']['haut'] and m['nouvelle']['bas'] <= m['supprimer']['haut'], f'ordre attendu en bas : Mes courbes, Nouvelle série, Supprimer ({m["enBas"]["haut"]}, {m["nouvelle"]["haut"]}, {m["supprimer"]["haut"]})')
    verifier(m['nouvelle']['haut'] - m['enBas']['bas'] <= 24, f'« Mes courbes » doit être juste au-dessus de « Nouvelle série » ({m["nouvelle"]["haut"] - m["enBas"]["bas"]} points d\'écart)')
    verifier('secondaire' in m['enBas']['classe'].split() and m['nouvelle']['classe'].split() == ['bouton'], f'« Nouvelle série » reste le seul bouton principal : « {m["enBas"]["classe"]} », « {m["nouvelle"]["classe"]} »')
    verifier(m['enBas']['bas'] - m['enBas']['haut'] >= 44, f'bouton assez haut pour le doigt : {m["enBas"]["bas"] - m["enBas"]["haut"]} points')
    verifier(m['page'] > m['ecran'] + 300, f'l\'écran de la série doit obliger à descendre : {m["page"]} points pour {m["ecran"]}')
    # Arrivé en bas : le bouton du bas est à l'écran, au-dessus des onglets ; celui du haut n'y est plus.
    p.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)"); p.wait_for_timeout(200)
    v = p.evaluate("""() => { const r = (q) => document.querySelector(q).getBoundingClientRect(); const b = r('#btn-courbes-bas'), h = r('#btn-courbes'), o = r('.onglets');
        return { basVisible: b.top >= 0 && b.bottom <= o.top, hautVisible: h.bottom > 0, sousLesOnglets: Math.round(o.top - b.bottom) }; }""")
    verifier(v['basVisible'] and not v['hautVisible'], f'en bas de la série : bouton du bas à l\'écran {v["basVisible"]}, bouton du haut à l\'écran {v["hautVisible"]}')
    verifier(not depasse(p), f'rien ne doit dépasser de l\'écran : {depasse(p)}')
    preuve = s.capture('F94_mes_courbes_en_bas')
    # Il ramène aux courbes, en haut de Progression (l'option Q, retour à l'endroit de la liste, n'a pas été retenue).
    p.wait_for_function("!document.querySelector('.sourd')"); p.tap('#btn-courbes-bas')
    p.wait_for_function("location.hash === '#/progression' && !!document.querySelector('[data-serie]')", timeout=5000)
    retour = p.evaluate('Math.round(scrollY)')
    verifier(retour == 0, f'Progression doit se rouvrir en haut, sur les courbes : défilement {retour}')
    # Le retour du navigateur ramène à la série : le bouton ouvre Progression, il ne remplace pas la page (contre-essai T3-1).
    p.go_back(); p.wait_for_function("location.hash.startsWith('#/serie/') && !!document.querySelector('#btn-courbes-bas')", timeout=5000)
    p.go_forward(); p.wait_for_function("location.hash === '#/progression' && !!document.querySelector('[data-serie]')", timeout=5000)
    # Le bouton du haut marche toujours.
    p.wait_for_function("!document.querySelector('.sourd')"); p.locator('[data-serie]').nth(0).tap(); p.wait_for_selector('#btn-courbes')
    p.wait_for_function("!document.querySelector('.sourd')"); p.tap('#btn-courbes')
    p.wait_for_function("location.hash === '#/progression' && !!document.querySelector('[data-serie]')", timeout=5000)
    # Petit écran : rien ne dépasse, le bouton tient dans la largeur.
    p.set_viewport_size({'width': 320, 'height': 568})
    p.wait_for_function("!document.querySelector('.sourd')"); p.locator('[data-serie]').nth(0).tap(); p.wait_for_selector('#btn-courbes-bas')
    e = p.evaluate(MESURE_COURBES)
    verifier(e['enBas']['gauche'] >= 0 and e['enBas']['droite'] <= 320 and not depasse(p), f'à 320 points : bouton de {e["enBas"]["gauche"]} à {e["enBas"]["droite"]}, dépassement {depasse(p)}')
    p.set_viewport_size({'width': 390, 'height': 844})
    # Série qui vient d'être gardée (après une photo) : le bouton du bas est là aussi.
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir'); donner_photo(s, photos()['dossier'] / 'biais.png')
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts')
    verifier(p.query_selector('#btn-courbes-bas') is not None and p.inner_text('#btn-courbes-bas').strip() == 'Mes courbes', 'après une série gardée à l\'instant, le bouton du bas est attendu aussi')
    p.wait_for_function("!document.querySelector('.sourd')"); p.tap('#btn-courbes-bas'); p.wait_for_function("location.hash === '#/progression'", timeout=5000)
    # Série d'essai (tir simulé) : le bouton du bas est là aussi, et ramène à Progression (contre-essai T3-1).
    essai_simule = semer(s, [serie_voulue(0, simule=True, heure=9)])[0]
    p.evaluate(f"location.hash = '#/serie/{essai_simule['id']}'"); p.wait_for_selector('#bandeau-simule')
    verifier(p.query_selector('#btn-courbes-bas') is not None and p.inner_text('#btn-courbes-bas').strip() == 'Mes courbes', 'sur une série d\'essai simulée, le bouton du bas est attendu aussi')
    p.wait_for_function("!document.querySelector('.sourd')"); p.tap('#btn-courbes-bas'); p.wait_for_function("location.hash === '#/progression'", timeout=5000)
    s.sans_erreur(); s.fermer()
    return (f'écran de la série de {m["page"]} points pour {m["ecran"]} : « Mes courbes » en haut ({m["enHaut"]["haut"]}) et en bas ({m["enBas"]["haut"]}), juste au-dessus de « Nouvelle série » ({m["nouvelle"]["haut"]}) puis « Supprimer » ({m["supprimer"]["haut"]}) ; '
            f'arrivé en bas, le bouton du bas est à l\'écran ({v["sousLesOnglets"]} points au-dessus des onglets), celui du haut non ; il ramène à Progression en haut (défilement {retour}, parti de {descendu}) ; retour du navigateur, bouton du haut, écran de 320 points, série gardée à l\'instant et série d\'essai simulée vérifiés', preuve)


def main():
    seulement = {x.strip() for x in OPT.seulement.split(',') if x.strip()}
    resultats = []
    debut = time.time()
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch()
        for f in ESSAIS:
            identifiant, fonction, attendu, special = f.meta
            if seulement and identifiant not in seulement:
                continue
            t0 = time.time()
            ligne = {'id': identifiant, 'fonction': fonction, 'attendu': attendu}
            try:
                constat, preuve = f(jeu if special else nav)
                ligne.update(resultat='réussi', constat=constat, preuve=preuve)
            except NonLance as e:
                ligne.update(resultat='non lancé', constat=str(e), preuve=None)
            except Echec as e:
                ligne.update(resultat='échec', constat=str(e), preuve=None)
            except Exception as e:
                ligne.update(resultat='échec', constat=f'{type(e).__name__} : {str(e).splitlines()[0][:300]}', preuve=None, trace=traceback.format_exc()[-1200:])
            ligne['duree_s'] = round(time.time() - t0, 1)
            resultats.append(ligne)
            print(f"{ligne['id']} {ligne['resultat'].upper():10} {ligne['fonction']} — {ligne['constat']}", flush=True)
            if seulement and ligne.get('trace'):   # essai lancé seul : la trace aide à corriger
                print(ligne['trace'], flush=True)
        nav.close()
    reussis = sum(1 for r in resultats if r['resultat'] == 'réussi')
    rapport = {'version': VERSION, 'base': BASE, 'date': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'navigateur': 'Chromium (Playwright), format téléphone 390 × 844',
               'duree_s': round(time.time() - debut, 1), 'reussis': reussis, 'total': len(resultats), 'essais': resultats}
    nom = f'rapport-{VERSION}{"-" + OPT.suffixe if OPT.suffixe else ""}.json'
    if not seulement:
        (RACINE / 'essais' / nom).write_text(json.dumps(rapport, ensure_ascii=False, indent=1) + '\n')
    print(f'\n{reussis} réussis sur {len(resultats)} en {rapport["duree_s"]} s' + ('' if seulement else f' — essais/{nom}'))
    sys.exit(0 if reussis == len(resultats) else 1)


if __name__ == '__main__':
    main()
