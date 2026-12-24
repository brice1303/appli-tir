#!/usr/bin/env python3
"""Essais de l'appli dans un vrai navigateur (Chromium), au format iPhone.

Chaque fonction de l'appli a son essai. Le script écrit :
  essais/rapport-<version>.json   résultat brut de chaque essai
  essais/captures/                une capture d'écran par essai

Usage : python3 essais/navigateur/test_appli.py [--base http://127.0.0.1:8080/] [--suffixe nom]
Le serveur local doit tourner (npm run servir). ffmpeg et node sont requis pour l'essai de la caméra.

Pour essayer la version publiée : --base https://<compte>.github.io/appli-tir/ --suffixe en-ligne
Le rapport s'écrit alors dans essais/rapport-<version>-en-ligne.json et les captures, en JPEG, dans
essais/captures/en-ligne-<version>/, sans toucher au rapport ni aux captures des essais locaux.
"""
import json, math, os, re, subprocess, sys, tempfile, time, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright

RACINE = Path(__file__).resolve().parents[2]
SUFFIXE = sys.argv[sys.argv.index('--suffixe') + 1] if '--suffixe' in sys.argv else ''
BASE = sys.argv[sys.argv.index('--base') + 1] if '--base' in sys.argv else 'http://127.0.0.1:8080/'
LOCAL = BASE.startswith(('http://127.0.0.1', 'http://localhost'))
# Les captures d'une série annexe (--suffixe) doublent celles des essais locaux : elles sont gardées en JPEG, dix fois plus légères.
IMAGE = dict(ext='jpg', type='jpeg', quality=70) if SUFFIXE else dict(ext='png', type='png')
IPHONE = dict(
    viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
    user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
)
VERSION = '0.2.2'
CAPTURES = RACINE / 'essais' / 'captures' / f'{SUFFIXE}-{VERSION}' if SUFFIXE else RACINE / 'essais' / 'captures'
DELAI = 850  # ms : au-delà du délai de confirmation de l'appli (700 ms)
resultats = []


class Echec(Exception):
    pass


def verifier(condition, message):
    if not condition:
        raise Echec(message)


def nombre(texte):
    """Lit un nombre écrit à la française : '1 234,5' -> 1234.5"""
    m = re.search(r'-?[\d\u202f\u00a0 ]*\d(?:,\d+)?', texte)
    verifier(m, f'aucun nombre dans « {texte} »')
    return float(m.group(0).replace('\u202f', '').replace('\u00a0', '').replace(' ', '').replace(',', '.'))


class Session:
    """Une page neuve, avec son propre stockage."""

    def __init__(self, navigateur, params='', **options):
        self.ctx = navigateur.new_context(**{**IPHONE, **options})
        self.page = self.ctx.new_page()
        self.erreurs = []
        self.page.on('console', lambda m: self.erreurs.append(f'{m.type}: {m.text}') if m.type == 'error' else None)
        self.page.on('pageerror', lambda e: self.erreurs.append(f'exception: {e}'))
        self.params = params

    def ouvrir(self, params=None):
        self.page.goto(BASE + 'index.html' + (params if params is not None else self.params))
        self.page.wait_for_function('window.appliTir && window.appliTir.version')
        return self.page

    def etat(self, expression):
        return self.page.evaluate(f'(() => {{ const e = window.appliTir.etat; return {expression}; }})()')

    def demo(self):
        self.page.tap('#btn-demo')
        self.page.wait_for_function("window.appliTir.etat.phase === 'cadrage'")

    def reference(self):
        self.page.tap('#btn-principal')
        self.page.wait_for_function("window.appliTir.etat.phase === 'serie'", timeout=8000)

    def attendre_impacts(self, n, delai=30000):
        self.page.wait_for_function(f'window.appliTir.etat.impacts.length >= {n}', timeout=delai)

    def ecran(self, sx, sy):
        """Coordonnées de l'image source -> coordonnées de l'écran."""
        return self.page.evaluate('''([sx, sy]) => { const c = document.getElementById('calque'); const b = c.getBoundingClientRect();
            return [b.left + sx / c.width * b.width, b.top + sy / c.height * b.height]; }''', [sx, sy])

    def toucher_image(self, sx, sy):
        x, y = self.ecran(sx, sy)
        self.page.touchscreen.tap(x, y)

    def capture(self, nom, pleine=False):
        CAPTURES.mkdir(parents=True, exist_ok=True)
        self.page.evaluate('window.scrollTo(0, 0)')
        options = {'quality': IMAGE['quality']} if 'quality' in IMAGE else {}
        self.page.screenshot(path=str(CAPTURES / f'{nom}.{IMAGE["ext"]}'), full_page=pleine, type=IMAGE['type'], **options)
        return str((CAPTURES / f'{nom}.{IMAGE["ext"]}').relative_to(RACINE))

    def fermer(self):
        self.ctx.close()


def essai(identifiant, fonction, attendu):
    def decorateur(f):
        f.meta = (identifiant, fonction, attendu)
        ESSAIS.append(f)
        return f
    return decorateur


ESSAIS = []


def bilan_attendu(impacts, mm=None, centre=None):
    """Calcul indépendant du bilan, pour le comparer à ce que l'appli affiche."""
    k = mm or 1
    n = len(impacts)
    cx = sum(p['x'] for p in impacts) / n
    cy = sum(p['y'] for p in impacts) / n
    disp = max((math.hypot(a['x'] - b['x'], a['y'] - b['y']) for a in impacts for b in impacts), default=0) * k
    rayon = sum(math.hypot(p['x'] - cx, p['y'] - cy) for p in impacts) / n * k
    r = {'tirs': n, 'dispersion': disp, 'rayon': rayon}
    if centre:
        r['droite'] = (cx - centre['x']) * k
        r['haut'] = (centre['y'] - cy) * k
        r['ecart'] = math.hypot(r['droite'], r['haut'])
    return r


def chiffres(page, conteneur='#resultat-corps'):
    return page.evaluate('''(sel) => Object.fromEntries([...document.querySelectorAll(sel + ' .chiffres div')]
        .map((d) => [d.querySelector('dt').textContent, d.querySelector('dd').textContent]))''', conteneur)


# ------------------------------------------------------------------------------------------------

@essai('F01', 'Ouverture de l\'appli', 'La page se charge sans erreur, avec ses trois onglets et ses deux boutons de départ')
def f01(nav):
    s = Session(nav); p = s.ouvrir()
    verifier(p.title() == 'Appli Tir', f'titre inattendu : {p.title()}')
    verifier(p.is_visible('#btn-camera') and p.is_visible('#btn-demo'), 'boutons de départ absents')
    verifier(p.is_hidden('#accueil-note') and p.is_hidden('#reprise'), 'la note d\'aperçu et la reprise ne doivent pas s\'afficher sur une ouverture normale')
    onglets = p.eval_on_selector_all('.onglets button', 'b => b.map(x => x.textContent)')
    verifier(onglets == ['Tir', 'Séries', 'Réglages'], f'onglets : {onglets}')
    verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
    preuve = s.capture('F01_accueil'); s.fermer()
    return f'titre « Appli Tir », onglets {onglets}, 0 erreur console', preuve


@essai('F02', 'Cible simulée', 'La cible simulée s\'affiche et l\'appli passe au cadrage')
def f02(nav):
    s = Session(nav); p = s.ouvrir(); s.demo()
    p.wait_for_timeout(400)
    stats = p.evaluate('''() => { const c = document.getElementById('demo'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
        let min = 255, max = 0; for (let i = 0; i < d.length; i += 4) { if (d[i] < min) min = d[i]; if (d[i] > max) max = d[i]; } return [min, max, c.width, c.height]; }''')
    verifier(stats[1] - stats[0] > 120, f'image sans contraste : {stats}')
    verifier(s.etat('e.source.type') == 'demo', 'source inattendue')
    verifier(p.inner_text('#btn-principal') == 'Prendre la référence', 'bouton principal inattendu')
    preuve = s.capture('F02_cible_simulee'); s.fermer()
    return f'image {stats[2]}×{stats[3]} px, niveaux de gris de {stats[0]} à {stats[1]}', preuve


@essai('F03', 'Zone surveillée : taille et déplacement', 'Le curseur change la taille, le doigt déplace le cadre, le cadre reste dans l\'image')
def f03(nav):
    s = Session(nav); p = s.ouvrir(); s.demo()
    p.eval_on_selector('#zone-taille', "e => { e.value = 50; e.dispatchEvent(new Event('input', { bubbles: true })); }")
    z1 = s.etat('e.zone')
    verifier(z1['c'] == 240 and z1['x'] == 120 and z1['y'] == 120, f'zone après curseur : {z1}')
    x0, y0 = s.ecran(240, 240); x1, y1 = s.ecran(300, 290)
    p.mouse.move(x0, y0); p.mouse.down(); p.mouse.move((x0 + x1) / 2, (y0 + y1) / 2); p.mouse.move(x1, y1); p.mouse.up()
    z2 = s.etat('e.zone')
    verifier(abs(z2['x'] - 180) <= 2 and abs(z2['y'] - 170) <= 2, f'zone après glissement : {z2}')
    x2, y2 = s.ecran(470, 470)
    p.mouse.move(x1, y1); p.mouse.down(); p.mouse.move(x2, y2); p.mouse.move(x2 + 200, y2 + 200); p.mouse.up()
    z3 = s.etat('e.zone')
    verifier(z3['x'] + z3['c'] <= 480 and z3['y'] + z3['c'] <= 480, f'zone sortie de l\'image : {z3}')
    preuve = s.capture('F03_zone'); s.fermer()
    return f'taille 50 % -> {z1}, glissé -> {z2}, poussé hors image -> {z3}', preuve


@essai('F04', 'Prise de référence', 'La référence se construit sur 8 images, puis la série démarre')
def f04(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo()
    p.tap('#btn-principal')
    p.wait_for_function("window.appliTir.etat.phase === 'reference'")
    desactive = p.is_disabled('#btn-principal')
    texte = p.inner_text('#etat-signal')
    p.wait_for_function("window.appliTir.etat.phase === 'serie'", timeout=8000)
    verifier(desactive, 'le bouton doit être inactif pendant la référence')
    verifier('Référence en cours' in texte, f'état affiché : {texte}')
    verifier(s.etat('e.detecteur.aReference'), 'référence absente')
    verifier(p.inner_text('#btn-principal') == 'Terminer la série', 'bouton principal inattendu')
    verifier(p.inner_text('#compteur') == '0 tir', 'compteur inattendu')
    preuve = s.capture('F04_reference'); s.fermer()
    return f'« {texte} » puis série ouverte, compteur à 0', preuve


@essai('F05', 'Détection des impacts en direct', 'Chaque tir simulé est compté une fois, au bon endroit, dans l\'ordre')
def f05(nav):
    s = Session(nav, '?tirs=6&intervalle=1300&graine=3'); p = s.ouvrir(); s.demo(); s.reference()
    s.attendre_impacts(6)
    p.wait_for_timeout(2500)
    impacts = s.etat('e.impacts'); verite = s.etat('e.source.simu.verite')
    verifier(len(impacts) == 6, f'{len(impacts)} impacts comptés pour 6 tirs')
    ecarts = [math.hypot(i['x'] - v['x'], i['y'] - v['y']) for i, v in zip(impacts, verite)]
    verifier(max(ecarts) <= 3, f'écarts de position (px) : {[round(e, 1) for e in ecarts]}')
    verifier(p.inner_text('#compteur') == '6 tirs', p.inner_text('#compteur'))
    jetons = p.eval_on_selector_all('#bande li', 'l => l.map(x => x.textContent)')
    verifier(jetons == ['1', '2', '3', '4', '5', '6'], f'bande : {jetons}')
    verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
    preuve = s.capture('F05_detection'); s.fermer()
    return f'6 tirs sur 6, écart maximal {max(ecarts):.1f} px soit {max(ecarts) * 0.5:.1f} mm, ordre respecté', preuve


@essai('F06', 'Annuler le dernier impact', 'Le dernier impact est retiré et n\'est pas recompté')
def f06(nav):
    s = Session(nav, '?tirs=3&intervalle=1300'); p = s.ouvrir(); s.demo(); s.reference()
    s.attendre_impacts(3); p.wait_for_timeout(1500)
    p.tap('#btn-annuler')
    verifier(s.etat('e.impacts.length') == 2, 'impact non retiré')
    p.wait_for_timeout(3000)
    n = s.etat('e.impacts.length')
    verifier(n == 2, f'impact recompté : {n}')
    verifier(p.inner_text('#compteur') == '2 tirs', p.inner_text('#compteur'))
    p.tap('#btn-annuler'); p.tap('#btn-annuler')
    verifier(s.etat('e.impacts.length') == 0 and p.is_disabled('#btn-annuler'), 'bouton actif alors qu\'il n\'y a plus d\'impact')
    preuve = s.capture('F06_annuler'); s.fermer()
    return '3 impacts -> 2 après annulation, toujours 2 trois secondes plus tard ; bouton inactif à 0', preuve


@essai('F07', 'Ajouter un impact à la main', 'Un toucher sur l\'image ajoute un impact marqué comme manuel')
def f07(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo(); s.reference()
    p.tap('#btn-ajouter')
    consigne = p.inner_text('#consigne')
    s.toucher_image(100, 380)
    impacts = s.etat('e.impacts')
    verifier(len(impacts) == 1 and impacts[0]['manuel'], f'impacts : {impacts}')
    verifier(abs(impacts[0]['x'] - 100) <= 2 and abs(impacts[0]['y'] - 380) <= 2, f'position : {impacts[0]}')
    verifier(p.eval_on_selector('#bande li', 'l => l.className') == 'manuel', 'jeton non marqué manuel')
    verifier(p.is_hidden('#consigne'), 'la consigne doit disparaître après le toucher')
    preuve = s.capture('F07_ajout_manuel'); s.fermer()
    return f'consigne « {consigne} », impact posé en ({impacts[0]["x"]:.0f}, {impacts[0]["y"]:.0f}) pour (100, 380) visé', preuve


@essai('F08', 'Étalonnage de l\'échelle', 'Deux repères et une distance réelle donnent les millimètres par pixel')
def f08(nav):
    s = Session(nav); p = s.ouvrir(); s.demo()
    p.tap('#btn-echelle'); c1 = p.inner_text('#consigne')
    s.toucher_image(140, 240); c2 = p.inner_text('#consigne')
    s.toucher_image(340, 240)
    verifier(p.is_visible('#form-echelle'), 'formulaire d\'échelle absent')
    p.fill('#echelle-mm', '100'); p.tap('#echelle-valider')
    mm = s.etat('e.mmParPixel')
    verifier(mm and abs(mm - 0.5) < 0.01, f'échelle : {mm}')
    verifier('0,50 mm' in p.inner_text('#reperes'), p.inner_text('#reperes'))
    preuve = s.capture('F08_echelle'); s.fermer()
    return f'« {c1} » puis « {c2} » ; 200 px pour 100 mm -> 1 px = {mm:.3f} mm', preuve


@essai('F09', 'Échelle : saisie refusée et abandon', 'Une distance nulle est refusée, l\'abandon efface les repères')
def f09(nav):
    s = Session(nav); p = s.ouvrir(); s.demo()
    p.tap('#btn-echelle'); s.toucher_image(140, 240); s.toucher_image(340, 240)
    p.fill('#echelle-mm', '0'); p.tap('#echelle-valider')
    verifier(s.etat('e.mmParPixel') is None, 'échelle acceptée avec une distance nulle')
    verifier(p.is_visible('#form-echelle') and p.is_visible('#echelle-erreur'), 'le formulaire doit rester ouvert avec son message')
    message = p.inner_text('#echelle-erreur')
    p.tap('#echelle-abandon')
    verifier(s.etat('e.pointsEchelle.length') == 0 and p.is_hidden('#form-echelle'), 'abandon sans effet')
    p.tap('#btn-echelle'); s.toucher_image(200, 200); s.toucher_image(201, 201)
    verifier(s.etat('e.pointsEchelle.length') == 1, 'deux repères confondus acceptés')
    s.fermer()
    return f'distance 0 refusée (« {message} »), abandon efface les repères, repères confondus refusés', None


@essai('F10', 'Pointage du centre de la cible', 'Un toucher fixe le centre de la cible')
def f10(nav):
    s = Session(nav); p = s.ouvrir(); s.demo()
    p.tap('#btn-centre'); s.toucher_image(240, 240)
    c = s.etat('e.centreCible')
    verifier(c and abs(c['x'] - 240) <= 2 and abs(c['y'] - 240) <= 2, f'centre : {c}')
    verifier('Centre de la cible pointé' in p.inner_text('#reperes'), p.inner_text('#reperes'))
    preuve = s.capture('F10_centre'); s.fermer()
    return f'centre posé en ({c["x"]:.0f}, {c["y"]:.0f}) pour (240, 240) visé', preuve


def serie_complete(s, tirs=6):
    """Démo, échelle, centre, réglages de clic, puis série jusqu'au bout."""
    p = s.page
    s.demo()
    p.tap('#btn-echelle'); s.toucher_image(140, 240); s.toucher_image(340, 240)
    p.fill('#echelle-mm', '100'); p.tap('#echelle-valider')
    p.tap('#btn-centre'); s.toucher_image(240, 240)
    s.reference(); s.attendre_impacts(tirs); p.wait_for_timeout(2500)
    return s.etat('e.impacts'), s.etat('e.source.simu.verite'), s.etat('e.centreCible'), s.etat('e.mmParPixel')


@essai('F11', 'Fiche de résultat', 'Tirs, dispersion, rayon moyen et écart au centre affichés correspondent au calcul indépendant et à la vérité terrain')
def f11(nav):
    s = Session(nav, '?tirs=6&intervalle=1300&graine=3'); p = s.ouvrir()
    impacts, verite, centre, mm = serie_complete(s)
    p.tap('#btn-principal')
    p.wait_for_selector('#resultat:not([hidden])')
    c = chiffres(p)
    att = bilan_attendu(impacts, mm, centre)
    vrai = bilan_attendu(verite, 0.5, {'x': 240, 'y': 240})
    verifier(nombre(c['Tirs']) == 6, c['Tirs'])
    for cle, nom in (('dispersion', 'Dispersion maximale'), ('rayon', 'Rayon moyen'), ('ecart', 'Écart au centre')):
        verifier(abs(nombre(c[nom]) - att[cle]) <= 0.06, f'{nom} : affiché {c[nom]}, calculé {att[cle]:.2f}')
        verifier(abs(nombre(c[nom]) - vrai[cle]) <= 1.5, f'{nom} : affiché {c[nom]}, vérité terrain {vrai[cle]:.2f} mm')
    verifier('mm' in c['Dispersion maximale'], 'unité attendue : mm')
    verifier(p.locator('#resultat-corps svg.trace circle.impact').count() == 6 and p.locator('#resultat-corps svg.trace circle.numero').count() == 6, 'le tracé doit montrer 6 impacts et 6 numéros')
    preuve = s.capture('F11_resultat', pleine=True); s.fermer()
    return (f'affiché : dispersion {c["Dispersion maximale"]}, rayon {c["Rayon moyen"]}, écart {c["Écart au centre"]} ; '
            f'vérité terrain : {vrai["dispersion"]:.1f} / {vrai["rayon"]:.1f} / {vrai["ecart"]:.1f} mm'), preuve


@essai('F12', 'Correction en clics', 'Le sens et le nombre de clics correspondent à l\'écart mesuré et au réglage de la lunette')
def f12(nav):
    s = Session(nav, '?tirs=6&intervalle=1300&graine=3'); p = s.ouvrir()
    impacts, verite, centre, mm = serie_complete(s)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    texte = p.inner_text('#resultat-corps .correction')
    att = bilan_attendu(impacts, mm, centre)
    mm_clic = 0.25 * 29.0888 * 25 / 100
    h, v = round(abs(att['droite']) / mm_clic), round(abs(att['haut']) / mm_clic)
    sens_h = 'gauche' if att['droite'] > 0 else 'droite'
    sens_v = 'bas' if att['haut'] > 0 else 'haut'
    if h: verifier(f'{h} clic' in texte and f'la {sens_h}' in texte, f'horizontal attendu {h} vers la {sens_h} : « {texte} »')
    if v: verifier(f'{v} clic' in texte and f'le {sens_v}' in texte, f'vertical attendu {v} vers le {sens_v} : « {texte} »')
    verifier('1,82 mm à 25 m' in texte, texte)
    s.fermer()
    return f'groupement {att["droite"]:+.1f} mm en x, {att["haut"]:+.1f} mm en y -> « {texte} »', None


@essai('F13', 'Enregistrer une série', 'La série est enregistrée sur le téléphone et apparaît dans l\'onglet Séries')
def f13(nav):
    s = Session(nav, '?tirs=3&intervalle=1300'); p = s.ouvrir(); s.demo(); s.reference(); s.attendre_impacts(3)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    p.fill('#resultat-notes', 'essai automatique')
    p.tap('#btn-enregistrer')
    verifier(p.inner_text('#btn-enregistrer') == 'Série enregistrée' and p.is_disabled('#btn-enregistrer'), 'bouton non mis à jour')
    brut = json.loads(p.evaluate("localStorage.getItem('appli-tir.series.v1')"))
    verifier(len(brut['series']) == 1 and len(brut['series'][0]['impacts']) == 3 and brut['series'][0]['notes'] == 'essai automatique', f'stockage : {brut}')
    p.tap('.onglets button[data-onglet="series"]')
    lignes = p.eval_on_selector_all('#series-liste li', 'l => l.map(x => x.innerText)')
    verifier(len(lignes) == 1 and '3 tirs' in lignes[0], f'liste : {lignes}')
    preuve = s.capture('F13_series'); s.fermer()
    return f'1 série en stockage (3 impacts, notes gardées) ; liste : « {lignes[0].strip()} »'.replace('\n', ' — '), preuve


@essai('F14', 'Les séries survivent à la fermeture', 'Après rechargement de la page, la série est toujours là, avec les mêmes chiffres')
def f14(nav):
    s = Session(nav, '?tirs=3&intervalle=1300'); p = s.ouvrir(); s.demo(); s.reference(); s.attendre_impacts(3)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    avant = chiffres(p)
    p.tap('#btn-enregistrer')
    s.ouvrir('')
    p.tap('.onglets button[data-onglet="series"]')
    p.tap('#series-liste button')
    p.wait_for_selector('#serie-detail:not([hidden])')
    apres = chiffres(p, '#detail-corps')
    verifier(avant == apres, f'avant {avant} / après {apres}')
    preuve = s.capture('F14_detail_apres_rechargement', pleine=True); s.fermer()
    return f'mêmes chiffres avant et après rechargement : {apres}', preuve


@essai('F15', 'Copier pour le coach', 'Le texte copié contient les mesures de la série')
def f15(nav):
    s = Session(nav, '?tirs=6&intervalle=1300&graine=3', permissions=['clipboard-read', 'clipboard-write']); p = s.ouvrir()
    serie_complete(s)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    p.tap('#btn-copier')
    p.wait_for_timeout(300)
    copie = p.evaluate('navigator.clipboard.readText()')
    for attendu in ('Série de tir', 'Tirs : 6', 'Dispersion maximale', 'Écart au centre', 'Centre du groupement', 'Correction de lunette', 'Impacts en mm depuis le centre', '.22 LR, 25 m'):
        verifier(attendu in copie, f'« {attendu} » absent du texte copié')
    verifier(len(re.findall(r'\d+:\(', copie)) == 6, 'le texte doit lister 6 impacts')
    s.fermer()
    return 'presse-papiers : ' + ' / '.join(copie.split('\n')[:5]), None


@essai('F16', 'Copie refusée par le navigateur', 'Si la copie automatique échoue, le texte est affiché et sélectionné')
def f16(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir()
    p.evaluate("() => { navigator.clipboard.writeText = () => Promise.reject(new Error('refus')); }")
    s.demo(); s.reference(); p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    p.tap('#btn-copier'); p.wait_for_timeout(300)
    ouvert = p.evaluate("document.getElementById('resultat-texte').closest('details').open")
    message = p.inner_text('#message')
    verifier(ouvert and 'copie-le à la main' in message, f'repli absent : ouvert={ouvert}, message={message}')
    s.fermer()
    return f'texte déplié, message « {message} »', None


@essai('F17', 'Supprimer une série', 'La suppression demande une confirmation, puis retire la série du téléphone')
def f17(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo(); s.reference()
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); p.tap('#btn-enregistrer')
    p.tap('.onglets button[data-onglet="series"]'); p.tap('#series-liste button')
    p.tap('#detail-supprimer')
    etape = p.inner_text('#detail-supprimer')
    verifier(len(json.loads(p.evaluate("localStorage.getItem('appli-tir.series.v1')"))['series']) == 1, 'supprimée sans confirmation')
    p.wait_for_timeout(DELAI)
    p.tap('#detail-supprimer')
    reste = json.loads(p.evaluate("localStorage.getItem('appli-tir.series.v1')"))['series']
    verifier(reste == [] and p.is_visible('#series-vide') and p.is_hidden('#serie-detail'), f'reste : {reste}')
    preuve = s.capture('F17_suppression'); s.fermer()
    return f'premier appui : « {etape} », série encore là ; second appui : stockage vide', preuve


@essai('F18', 'Réglages', 'Arme, calibre, distance et clic sont enregistrés, gardés après rechargement et repris dans les séries')
def f18(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir()
    p.tap('.onglets button[data-onglet="reglages"]')
    defaut = p.inner_text('#reg-clic-mm')
    p.fill('#reg-arme', 'CZ 457'); p.select_option('#reg-calibre', '9 mm')
    diametre = p.input_value('#reg-diametre')
    p.fill('#reg-distance', '100'); p.fill('#reg-clic', '0.1'); p.select_option('#reg-unite', 'mrad')
    p.eval_on_selector('#reg-unite', "e => e.dispatchEvent(new Event('change', { bubbles: true }))")
    aide = p.inner_text('#reg-clic-mm')
    verifier('1,82 mm à 25 m' in defaut, defaut)
    verifier(diametre == '9,0', f'diamètre non mis à jour : {diametre}')
    verifier('10,00 mm à 100 m' in aide, aide)
    s.ouvrir('?tirs=0'); p.tap('.onglets button[data-onglet="reglages"]')
    relu = [p.input_value(i) for i in ('#reg-arme', '#reg-calibre', '#reg-distance', '#reg-clic', '#reg-unite')]
    verifier(relu == ['CZ 457', '9 mm', '100', '0,1', 'mrad'], f'réglages relus : {relu}')
    p.tap('.onglets button[data-onglet="tir"]'); s.demo(); s.reference(); p.tap('#btn-principal')
    texte = p.input_value('#resultat-texte')
    verifier('CZ 457, 9 mm, 100 m' in texte, texte)
    preuve = None; p.tap('.onglets button[data-onglet="reglages"]'); preuve = s.capture('F18_reglages', pleine=True); s.fermer()
    return f'par défaut « {defaut} » ; après saisie « {aide} » ; relus après rechargement {relu} ; repris dans la série', preuve


@essai('F19', 'Nouvelle série sur la même cible', 'Le compteur repart de zéro, les anciens trous ne sont pas recomptés, les nouveaux tirs le sont')
def f19(nav):
    s = Session(nav, '?tirs=3&intervalle=1300'); p = s.ouvrir(); s.demo(); s.reference(); s.attendre_impacts(3); p.wait_for_timeout(1500)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    p.tap('#btn-meme-cible'); p.wait_for_timeout(DELAI); p.tap('#btn-meme-cible')  # série non enregistrée : abandon à confirmer
    p.wait_for_function("window.appliTir.etat.phase === 'serie'", timeout=8000)
    verifier(s.etat('e.impacts.length') == 0, 'la série ne repart pas de zéro')
    s.attendre_impacts(3); p.wait_for_timeout(2500)
    n = s.etat('e.impacts.length'); total = s.etat('e.source.simu.verite.length')
    verifier(n == 3 and total == 6, f'{n} impacts comptés dans la 2e série, {total} trous sur la cible')
    impacts = s.etat('e.impacts'); verite = s.etat('e.source.simu.verite')[3:]
    ecarts = [math.hypot(i['x'] - v['x'], i['y'] - v['y']) for i, v in zip(impacts, verite)]
    verifier(max(ecarts) <= 3, f'écarts : {ecarts}')
    preuve = s.capture('F19_meme_cible'); s.fermer()
    return f'2e série : 3 nouveaux tirs comptés, les 3 anciens trous ignorés (6 trous sur la cible)', preuve


@essai('F20', 'Changer de cible et arrêter', '« Changer de cible » ramène au cadrage, « Arrêter » ramène à l\'accueil')
def f20(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo(); s.reference()
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); p.tap('#btn-autre-cible')
    p.wait_for_function("window.appliTir.etat.phase === 'cadrage'")
    verifier(s.etat('e.impacts.length') == 0 and s.etat('e.detecteur') is None, 'état non remis à zéro')
    p.tap('#btn-arreter')
    verifier(s.etat('e.phase') == 'accueil' and s.etat('e.source') is None and p.is_visible('#btn-camera'), 'retour à l\'accueil incomplet')
    s.fermer()
    return 'cadrage après « Changer de cible », accueil après « Arrêter », source fermée', None


@essai('F21', 'Série sans aucun tir', 'Terminer sans impact donne une fiche claire, sans erreur')
def f21(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo(); s.reference()
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    texte = p.inner_text('#resultat-corps')
    verifier('Aucun impact' in texte and not s.erreurs, f'{texte} / {s.erreurs}')
    s.fermer()
    return '« Aucun impact dans cette série. », 0 erreur console', None


@essai('F22', 'Caméra : chaque panne a son message', 'Refus, caméra absente, caméra occupée, navigateur sans caméra : message clair et repli proposé')
def f22(nav):
    obtenus = []
    cas = [('NotAllowedError', 'Accès à la caméra refusé'), ('NotFoundError', 'Aucune caméra trouvée'), ('NotReadableError', 'utilisée par une autre application')]
    for nom, attendu in cas:
        s = Session(nav); p = s.ouvrir()
        p.evaluate(f"() => {{ navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('essai', '{nom}')); }}")
        p.tap('#btn-camera'); p.wait_for_selector('#bandeau:not([hidden])')
        texte = p.inner_text('#bandeau-texte')
        verifier(attendu in texte and 'cible simulée' in texte, f'{nom} : « {texte} »')
        verifier(s.etat('e.phase') == 'accueil' and p.is_visible('#btn-demo'), 'l\'accueil doit rester utilisable')
        if nom == 'NotAllowedError': preuve = s.capture('F22_camera_refusee')
        obtenus.append(f'{nom} -> « {texte[:48]}… »'); s.fermer()
    s = Session(nav); s.ctx.add_init_script("Object.defineProperty(navigator, 'mediaDevices', { value: undefined })"); p = s.ouvrir()
    p.tap('#btn-camera'); p.wait_for_selector('#bandeau:not([hidden])')
    texte = p.inner_text('#bandeau-texte')
    verifier('ne donne pas accès à la caméra' in texte, texte)
    p.tap('#bandeau-fermer'); verifier(p.is_hidden('#bandeau'), 'le bandeau doit se fermer')
    obtenus.append(f'sans caméra -> « {texte[:48]}… »'); s.fermer()
    return ' ; '.join(obtenus), preuve


@essai('F23', 'Diagnostic', 'Le diagnostic liste la version, l\'image reçue, l\'échelle et le navigateur, et se copie')
def f23(nav):
    s = Session(nav, '?tirs=0', permissions=['clipboard-read', 'clipboard-write']); p = s.ouvrir(); s.demo(); s.reference()
    p.wait_for_timeout(800)
    p.tap('.onglets button[data-onglet="reglages"]')
    lignes = dict(zip(p.eval_on_selector_all('#diagnostic dt', 'l => l.map(x => x.textContent)'), p.eval_on_selector_all('#diagnostic dd', 'l => l.map(x => x.textContent)')))
    verifier(lignes['Version'] == VERSION and lignes['Source'] == 'cible simulée' and lignes['Image reçue'] == '480 × 480 px', f'{lignes}')
    verifier('ms par image' in lignes["Temps d'analyse"] and 'iPhone' in lignes['Navigateur'], f'{lignes}')
    p.tap('#btn-diagnostic'); p.wait_for_timeout(300)
    copie = p.evaluate('navigator.clipboard.readText()')
    verifier(f'Version : {VERSION}' in copie and 'Image reçue : 480 × 480 px' in copie, copie)
    preuve = s.capture('F23_diagnostic', pleine=True); s.fermer()
    return f'{len(lignes)} lignes, dont version {lignes["Version"]}, image {lignes["Image reçue"]}, analyse {lignes["Temps d\'analyse"]} ; copie vérifiée', preuve


@essai('F24', 'Utilisation hors ligne', 'Après une première visite, l\'appli se recharge et fonctionne réseau coupé')
def f24(nav):
    s = Session(nav, '?tirs=2&intervalle=1300'); p = s.ouvrir()
    p.evaluate('navigator.serviceWorker.ready.then(() => true)')
    if not p.evaluate('!!navigator.serviceWorker.controller'):
        p.reload()
        p.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000)
    caches = p.evaluate('caches.keys()')
    nb = p.evaluate("caches.open('appli-tir-" + VERSION + "').then(c => c.keys()).then(k => k.length)")
    s.ctx.set_offline(True)
    p.reload()
    p.wait_for_function('window.appliTir && window.appliTir.version')
    s.demo(); s.reference(); s.attendre_impacts(2)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); p.tap('#btn-enregistrer')
    verifier(len(json.loads(p.evaluate("localStorage.getItem('appli-tir.series.v1')"))['series']) == 1, 'série non enregistrée hors ligne')
    p.tap('.onglets button[data-onglet="reglages"]')
    hors = p.evaluate("[...document.querySelectorAll('#diagnostic dt')].findIndex(d => d.textContent === 'Utilisable hors ligne')")
    valeur = p.eval_on_selector_all('#diagnostic dd', 'l => l.map(x => x.textContent)')[hors]
    verifier(valeur == 'oui', f'diagnostic hors ligne : {valeur}')
    verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
    preuve = s.capture('F24_hors_ligne', pleine=True); s.ctx.set_offline(False); s.fermer()
    return f'cache {caches} avec {nb} fichiers ; réseau coupé : rechargement, série de 2 tirs détectée et enregistrée', preuve


@essai('F25', 'Mise en page sur petits et grands téléphones', 'Aucun défilement horizontal, boutons d\'au moins 44 px, action principale visible')
def f25(nav):
    obtenus = []
    for largeur, hauteur in ((320, 568), (375, 667), (390, 844), (430, 932)):
        s = Session(nav, '?tirs=2&intervalle=1300', viewport={'width': largeur, 'height': hauteur}); p = s.ouvrir()
        def controler(etape, principal=None):
            m = p.evaluate('''(principal) => {
                const visibles = [...document.querySelectorAll('button, select, input:not([type=range])')].filter((b) => b.offsetParent !== null);
                const petits = visibles.filter((b) => b.getBoundingClientRect().height < 43.5).map((b) => (b.id || b.textContent.trim()) + ':' + Math.round(b.getBoundingClientRect().height));
                const barre = document.querySelector('.onglets').getBoundingClientRect().top;
                let visible = null;
                if (principal) { const r = document.getElementById(principal).getBoundingClientRect(); visible = r.top >= 0 && r.bottom <= barre + 0.5; }
                return { debord: document.documentElement.scrollWidth - window.innerWidth, petits, visible };
            }''', principal)
            verifier(m['debord'] <= 0, f'{largeur} px, {etape} : défilement horizontal de {m["debord"]} px')
            verifier(not m['petits'], f'{largeur} px, {etape} : éléments trop petits {m["petits"]}')
            verifier(m['visible'] in (None, True), f'{largeur} px, {etape} : action principale hors de l\'écran')
        controler('accueil', 'btn-camera')
        s.demo(); controler('cadrage', 'btn-principal')
        s.reference(); s.attendre_impacts(2); controler('série', 'btn-principal')
        def outils_visibles(etape):
            g = p.evaluate('''() => { const r = (id) => document.getElementById(id).getBoundingClientRect();
                return { annuler: r('btn-annuler').bottom, ajouter: r('btn-ajouter').bottom, principal: r('btn-principal').top, cadre: r('cadre').bottom, haut: r('cadre').top, defile: window.scrollY }; }''')
            verifier(g['annuler'] <= g['principal'] + 0.5 and g['ajouter'] <= g['principal'] + 0.5, f'{largeur}×{hauteur}, {etape} : outils masqués par le bouton principal {g}')
            verifier(g['haut'] >= -0.5 and g['defile'] == 0, f'{largeur}×{hauteur}, {etape} : l\'image est sortie de l\'écran {g}')
        outils_visibles('série')
        p.tap('#btn-ajouter'); p.wait_for_timeout(150); outils_visibles('série avec consigne de pointage'); p.tap('#btn-ajouter')
        if largeur == 320: preuve = s.capture('F25_petit_telephone_320')
        p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); controler('résultat')
        p.tap('.onglets button[data-onglet="series"]'); controler('séries')
        p.tap('.onglets button[data-onglet="reglages"]'); controler('réglages')
        obtenus.append(f'{largeur}×{hauteur}'); s.fermer()
    return 'six écrans contrôlés sur ' + ', '.join(obtenus) + ' : aucun débord, aucun bouton sous 44 px ; en série, image, quatre outils et bouton principal visibles ensemble, consigne affichée ou non', preuve


@essai('F26', 'Stockage bloqué par le navigateur', 'Si le navigateur refuse le stockage, l\'appli le dit et ne plante pas')
def f26(nav):
    s = Session(nav, '?tirs=0')
    s.ctx.add_init_script("Storage.prototype.getItem = Storage.prototype.setItem = function () { throw new DOMException('interdit', 'SecurityError'); }")
    p = s.ouvrir()
    verifier(s.etat('window.appliTir.stockage.persistant') is False, 'le stockage devrait être signalé comme non durable')
    s.demo(); s.reference(); p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); p.tap('#btn-enregistrer')
    message = p.inner_text('#message')
    verifier('jusqu\'à la fermeture' in message and not s.erreurs, f'{message} / {s.erreurs}')
    p.tap('.onglets button[data-onglet="series"]')
    verifier(p.locator('#series-liste li').count() == 1, 'la série doit rester visible pendant la session')
    s.fermer()
    return f'message « {message} », série visible pendant la session, 0 erreur console', None


@essai('F27', 'Installation sur l\'écran d\'accueil : fichiers', 'Le manifeste est valide et toutes ses icônes existent')
def f27(nav):
    s = Session(nav); p = s.ouvrir()
    m = p.evaluate("fetch('manifest.webmanifest').then(r => r.json())")
    verifier(m['display'] == 'standalone' and m['name'] == 'Appli Tir' and m['start_url'] == '.', f'{m}')
    tailles = []
    for icone in m['icons'] + [{'src': 'icons/icone-180.png', 'sizes': '180x180'}]:
        dims = p.evaluate("(src) => new Promise((ok, ko) => { const i = new Image(); i.onload = () => ok(i.naturalWidth + 'x' + i.naturalHeight); i.onerror = () => ko(new Error('introuvable ' + src)); i.src = src; })", icone['src'])
        verifier(dims == icone['sizes'], f'{icone["src"]} : {dims} au lieu de {icone["sizes"]}')
        tailles.append(dims)
    lien = p.get_attribute('link[rel="apple-touch-icon"]', 'href')
    s.fermer()
    return f'manifeste « {m["name"]} », affichage {m["display"]}, icônes {sorted(set(tailles))}, icône Apple {lien}', None


@essai('F29', 'Un message ne masque jamais un bouton', 'Pendant qu\'un message est affiché, le bouton principal reste touchable tout de suite')
def f29(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo(); s.reference()
    visible = p.is_visible('#message')
    dessus = p.evaluate("""() => { const b = document.getElementById('btn-principal').getBoundingClientRect();
        const e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return e && e.id; }""")
    verifier(visible, 'le message de référence devrait être affiché à cet instant')
    verifier(dessus == 'btn-principal', f'élément au-dessus du bouton : {dessus}')
    debut = time.time(); p.tap('#btn-principal', timeout=1000); p.wait_for_selector('#resultat:not([hidden])')
    s.fermer()
    return f'message affiché, bouton touché en {time.time() - debut:.2f} s sans attendre la fin du message', None


@essai('F30', 'Image en hauteur (téléphone debout)', 'Le cadre garde les proportions de l\'image, laisse le bouton principal à l\'écran, et les touchers tombent au bon endroit')
def f30(nav):
    s = Session(nav, '?tirs=3&intervalle=1300&forme=portrait'); p = s.ouvrir(); s.demo()
    m = p.evaluate("""() => { const c = document.getElementById('cadre').getBoundingClientRect(); const b = document.getElementById('btn-principal').getBoundingClientRect();
        return { l: c.width, h: c.height, bas: b.bottom, barre: document.querySelector('.onglets').getBoundingClientRect().top }; }""")
    verifier(abs(m['l'] / m['h'] - 360 / 640) < 0.01, f'proportions déformées : {m}')
    verifier(m['bas'] <= m['barre'] + 0.5, f'bouton principal hors écran : {m}')
    source = s.etat('({ l: e.source.largeur, h: e.source.hauteur, zone: e.zone })')
    verifier(source['l'] == 360 and source['h'] == 640 and source['zone']['c'] == 360, f'{source}')
    s.reference(); s.attendre_impacts(3); p.wait_for_timeout(1500)
    impacts = s.etat('e.impacts'); verite = s.etat('e.source.simu.verite')
    ecarts = [math.hypot(i['x'] - v['x'], i['y'] - v['y']) for i, v in zip(impacts, verite)]
    verifier(len(impacts) == 3 and max(ecarts) <= 3, f'{len(impacts)} impacts, écarts {ecarts}')
    p.tap('#btn-ajouter'); s.toucher_image(60, 200)
    dernier = s.etat('e.impacts[e.impacts.length - 1]')
    verifier(dernier['manuel'] and abs(dernier['x'] - 60) <= 2 and abs(dernier['y'] - 200) <= 2, f'toucher mal placé : {dernier}')
    preuve = s.capture('F30_image_en_hauteur'); s.fermer()
    return f'cadre {m["l"]:.0f}×{m["h"]:.0f} px pour une image 360×640, 3 tirs sur 3, toucher posé en ({dernier["x"]:.0f}, {dernier["y"]:.0f}) pour (60, 200) visé', preuve


# ------------------------------------------------------------------------------------------------
# Essais ajoutés en version 0.2.0 : un essai au moins par correction du journal (D08 à D31).

def series_stockees(p):
    brut = p.evaluate("localStorage.getItem('appli-tir.series.v1')")
    return json.loads(brut)['series'] if brut else []


def quitter_fiche(p, bouton):
    """Touche un bouton de sortie de la fiche ; si l'appli demande de confirmer l'abandon, confirme."""
    p.tap(bouton)
    if p.get_attribute(bouton, 'data-arme'):
        p.wait_for_timeout(DELAI); p.tap(bouton)


def geometrie(p, *ids):
    return p.evaluate('''(ids) => Object.fromEntries(ids.map((id) => { const b = document.getElementById(id).getBoundingClientRect();
        return [id, { g: b.left, h: b.top, d: b.right, b: b.bottom, l: b.width, ht: b.height }]; }))''', list(ids))


@essai('F31', 'Retirer un tir au choix', 'Un tir choisi dans la bande est retiré, les autres restent à leur place, le trou n\'est pas recompté')
def f31(nav):
    s = Session(nav, '?tirs=4&intervalle=1300&graine=3'); p = s.ouvrir(); s.demo(); s.reference(); s.attendre_impacts(4); p.wait_for_timeout(1500)
    avant = s.etat('e.impacts')
    p.tap('#bande li:nth-child(2) button')
    libelle = p.inner_text('#btn-annuler')
    verifier(libelle == 'Retirer le tir n° 2', f'libellé : {libelle}')
    preuve = s.capture('F31_tir_choisi')
    p.tap('#btn-annuler')
    apres = s.etat('e.impacts')
    verifier([m['id'] for m in apres] == [avant[0]['id'], avant[2]['id'], avant[3]['id']], f'mauvais tir retiré : {[m["id"] for m in apres]}')
    p.wait_for_timeout(3000)
    verifier(s.etat('e.impacts.length') == 3, 'le trou retiré a été recompté')
    jetons = p.eval_on_selector_all('#bande li', 'l => l.map(x => x.textContent)')
    verifier(jetons == ['1', '2', '3'] and p.inner_text('#btn-annuler') == 'Annuler le dernier', f'{jetons} / {p.inner_text("#btn-annuler")}')
    verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
    s.fermer()
    return '4 tirs, tir n° 2 choisi puis retiré : restent les tirs 1, 3 et 4 renumérotés 1 à 3 ; toujours 3 après 3 s', preuve


@essai('F32', 'Double appui sur « Supprimer la série »', 'Deux appuis coup sur coup ne suppriment rien ; il faut un second appui distinct')
def f32(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo(); s.reference()
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); p.tap('#btn-enregistrer')
    p.tap('.onglets button[data-onglet="series"]'); p.tap('#series-liste button')
    debut = time.time(); p.tap('#detail-supprimer'); p.tap('#detail-supprimer'); ecart = (time.time() - debut) * 1000
    verifier(len(series_stockees(p)) == 1, f'série supprimée par un double appui ({ecart:.0f} ms)')
    verifier(p.inner_text('#detail-supprimer') == 'Confirmer la suppression définitive', p.inner_text('#detail-supprimer'))
    p.wait_for_timeout(DELAI); p.tap('#detail-supprimer')
    verifier(series_stockees(p) == [], 'la confirmation distincte doit supprimer')
    s.fermer()
    return f'deux appuis en {ecart:.0f} ms : série toujours là, bouton « Confirmer la suppression définitive » ; appui distinct : supprimée', None


@essai('F33', 'Tir rapide et longue série', 'À 2 tirs par seconde comme sur 30 tirs, chaque tir est compté une fois, au bon endroit')
def f33(nav):
    obtenus = []
    for params, n in (('?tirs=12&intervalle=500&graine=3', 12), ('?tirs=12&intervalle=500&graine=5', 12), ('?tirs=12&intervalle=500&graine=8', 12), ('?tirs=30&intervalle=700&graine=3', 30)):
        s = Session(nav, params); p = s.ouvrir(); s.demo(); s.reference()
        fin = s.etat('e.source.simu.verite[e.source.simu.verite.length - 1].t') - s.etat('performance.now() - e.source.t0')
        p.wait_for_timeout(int(fin) + 3500)
        impacts = s.etat('e.impacts'); verite = s.etat('e.source.simu.verite')
        libres = list(impacts); manques = 0
        for v in verite:
            proche = min(libres, key=lambda m: math.hypot(m['x'] - v['x'], m['y'] - v['y']), default=None)
            if proche and math.hypot(proche['x'] - v['x'], proche['y'] - v['y']) <= 4.5: libres.remove(proche)
            else: manques += 1
        verifier(len(impacts) == n and manques == 0 and not libres, f'{params} : {len(impacts)} comptés pour {n}, {manques} manqué(s), {len(libres)} en trop')
        verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
        if n == 30:
            bande = p.evaluate("(() => { const b = document.getElementById('bande'); const d = b.lastElementChild.getBoundingClientRect(); return d.right <= window.innerWidth + 1 && document.documentElement.scrollWidth <= window.innerWidth; })()")
            verifier(bande, 'la bande de 30 tirs déborde ou cache le dernier tir')
            preuve = s.capture('F33_trente_tirs')
            p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
            verifier(nombre(chiffres(p)['Tirs']) == 30, 'fiche : nombre de tirs')
            s.capture('F33_trente_tirs_fiche', pleine=True)
        obtenus.append(f'{n} sur {n} ({params.split("&", 1)[1]})'); s.fermer()
    return ' ; '.join(obtenus) + ' ; aucun tir manqué, aucun en trop', preuve


@essai('F34', 'Téléphone couché (paysage)', 'L\'image occupe la hauteur de l\'écran, la fiche est à côté, tout reste touchable et précis')
def f34(nav):
    s = Session(nav, '?tirs=3&intervalle=1300&graine=3', viewport={'width': 844, 'height': 390}); p = s.ouvrir(); s.demo()
    g = geometrie(p, 'cadre', 'btn-principal', 'panneau')
    barre = p.evaluate("document.querySelector('.onglets').getBoundingClientRect().top")
    verifier(g['cadre']['ht'] >= 300, f'image trop petite : {g["cadre"]}')
    verifier(g['panneau']['g'] >= g['cadre']['d'] - 1, f'la fiche devrait être à droite de l\'image : {g}')
    s.reference(); s.attendre_impacts(3); p.wait_for_timeout(1500)
    impacts = s.etat('e.impacts'); verite = s.etat('e.source.simu.verite')
    ecarts = [math.hypot(i['x'] - v['x'], i['y'] - v['y']) for i, v in zip(impacts, verite)]
    verifier(len(impacts) == 3 and max(ecarts) <= 3, f'{len(impacts)} impacts, écarts {ecarts}')
    g = geometrie(p, 'cadre', 'btn-principal', 'btn-annuler', 'btn-ajouter')
    verifier(g['btn-principal']['b'] <= barre + 0.5 and g['btn-annuler']['b'] <= g['btn-principal']['h'] + 0.5, f'boutons hors écran ou masqués : {g}')
    p.tap('#btn-ajouter'); p.wait_for_timeout(150)
    g2 = geometrie(p, 'cadre', 'consigne')
    verifier(g2['consigne']['h'] >= g2['cadre']['b'] - 0.5 and g2['consigne']['b'] <= barre + 0.5 and g2['cadre']['ht'] >= 270, f'consigne mal placée : {g2}')
    s.toucher_image(100, 380)
    dernier = s.etat('e.impacts[e.impacts.length - 1]')
    verifier(dernier['manuel'] and abs(dernier['x'] - 100) <= 2 and abs(dernier['y'] - 380) <= 2, f'toucher mal placé : {dernier}')
    debord = p.evaluate('[document.documentElement.scrollWidth - window.innerWidth, document.documentElement.scrollHeight - window.innerHeight]')
    verifier(debord[0] <= 0, f'défilement horizontal : {debord}')
    preuve = s.capture('F34_paysage')
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); s.capture('F34_paysage_fiche')
    s.fermer()
    return f'écran 844×390 : image de {g["cadre"]["l"]:.0f}×{g["cadre"]["ht"]:.0f} px, fiche à droite, 3 tirs sur 3, toucher posé en ({dernier["x"]:.0f}, {dernier["y"]:.0f}) pour (100, 380) visé', preuve


@essai('F35', 'La consigne de pointage ne couvre pas l\'image', 'On peut pointer jusqu\'au bord haut de l\'image, même pendant qu\'un message est affiché')
def f35(nav):
    obtenus = []
    for largeur, hauteur in ((390, 844), (320, 568)):
        s = Session(nav, '?tirs=0', viewport={'width': largeur, 'height': hauteur}); p = s.ouvrir(); s.demo(); s.reference()
        message = p.is_visible('#message')
        p.tap('#btn-ajouter')
        g = geometrie(p, 'cadre', 'consigne')
        verifier(g['consigne']['h'] >= g['cadre']['b'] - 0.5, f'{largeur} px : la consigne recouvre l\'image {g}')
        s.toucher_image(240, 5)
        impacts = s.etat('e.impacts')
        verifier(len(impacts) == 1 and abs(impacts[0]['y'] - 5) <= 2.5 and abs(impacts[0]['x'] - 240) <= 2.5, f'{largeur} px : toucher au bord haut perdu ou déplacé {impacts}')
        if largeur == 390: preuve = s.capture('F35_bord_haut')
        obtenus.append(f'{largeur}×{hauteur} : impact posé à y = {impacts[0]["y"]:.0f} px pour 5 visé' + (', message affiché au même instant' if message else ''))
        s.fermer()
    return ' ; '.join(obtenus), preuve


@essai('F36', 'Notes écrites après l\'enregistrement', 'Le bouton redevient « Enregistrer les changements » et les notes sont gardées, sans créer de doublon')
def f36(nav):
    s = Session(nav, '?tirs=2&intervalle=1300'); p = s.ouvrir(); s.demo(); s.reference(); s.attendre_impacts(2)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); p.tap('#btn-enregistrer')
    verifier(p.is_disabled('#btn-enregistrer'), 'bouton encore actif après enregistrement')
    p.fill('#resultat-notes', 'vent de droite')
    libelle = p.inner_text('#btn-enregistrer')
    verifier(libelle == 'Enregistrer les changements' and p.is_enabled('#btn-enregistrer'), f'bouton : {libelle}')
    p.tap('#btn-enregistrer')
    series = series_stockees(p)
    verifier(len(series) == 1 and series[0]['notes'] == 'vent de droite', f'stockage : {[(x["id"], x["notes"]) for x in series]}')
    s.fermer()
    return 'notes tapées après l\'enregistrement : bouton « Enregistrer les changements », 1 seule série en stockage, notes « vent de droite » gardées', None


@essai('F37', 'Page rechargée en pleine série', 'Les tirs déjà comptés ne sont pas perdus : l\'accueil propose de reprendre la série, qui peut être enregistrée ou effacée')
def f37(nav):
    s = Session(nav, '?tirs=3&intervalle=1300&graine=3'); p = s.ouvrir()
    serie_complete(s, tirs=3)
    avant = s.etat('e.impacts')
    s.ouvrir('?tirs=0')
    verifier(s.etat('e.phase') == 'accueil' and p.is_visible('#reprise'), 'la reprise n\'est pas proposée')
    texte = p.inner_text('#reprise-texte')
    verifier('3 tirs' in texte, texte)
    preuve = s.capture('F37_reprise')
    p.tap('#btn-reprendre'); p.wait_for_selector('#resultat:not([hidden])')
    c = chiffres(p); att = bilan_attendu(avant, 0.5, {'x': 240, 'y': 240})
    verifier(nombre(c['Tirs']) == 3 and abs(nombre(c['Dispersion maximale']) - att['dispersion']) <= 0.6 and 'Écart au centre' in c, f'fiche reprise : {c} / attendu {att}')
    verifier(p.is_hidden('#btn-meme-cible') and p.is_visible('#btn-accueil'), 'boutons de sortie inadaptés à une fiche reprise')
    p.tap('#btn-enregistrer')
    verifier(len(series_stockees(p)) == 1 and p.evaluate("localStorage.getItem('appli-tir.brouillon.v1')") is None, 'série non enregistrée ou brouillon non effacé')
    p.tap('#btn-accueil')
    verifier(s.etat('e.phase') == 'accueil' and p.is_hidden('#reprise'), 'la reprise ne doit plus être proposée')
    # Second cas : la série interrompue est effacée, après confirmation.
    s.demo(); s.reference(); p.tap('#btn-ajouter'); s.toucher_image(200, 200)
    s.ouvrir('?tirs=0')
    verifier(p.is_visible('#reprise') and '1 tir' in p.inner_text('#reprise-texte'), 'reprise absente pour le second cas')
    p.tap('#btn-oublier'); p.tap('#btn-oublier')
    verifier(p.is_visible('#reprise'), 'effacée par un double appui')
    p.wait_for_timeout(DELAI); p.tap('#btn-oublier')
    verifier(p.is_hidden('#reprise') and p.evaluate("localStorage.getItem('appli-tir.brouillon.v1')") is None, 'brouillon non effacé')
    verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
    s.fermer()
    return f'après rechargement : « {texte} » ; fiche reprise avec 3 tirs, dispersion {c["Dispersion maximale"]}, puis enregistrée ; second cas : effacement après confirmation', preuve


@essai('F38', 'Échelle : virgule, décimales et valeurs absurdes', 'La virgule est comprise quelle que soit la langue du navigateur ; une distance absurde est refusée avec un message ; la fiche ne se fige pas')
def f38(nav):
    s = Session(nav, '?tirs=3&intervalle=1300', locale='en-US'); p = s.ouvrir(); s.demo()
    p.tap('#btn-echelle'); s.toucher_image(140, 240); s.toucher_image(340, 240)
    focus = p.evaluate('document.activeElement && document.activeElement.id')
    verifier(focus == 'echelle-mm', f'le champ de distance devrait avoir le focus, pas « {focus} »')
    refus = []
    for saisie in ('999999999999', '5000', 'abc', '-50', ''):
        p.fill('#echelle-mm', saisie); p.tap('#echelle-valider')
        verifier(s.etat('e.mmParPixel') is None and p.is_visible('#echelle-erreur'), f'« {saisie} » accepté')
        refus.append(f'« {saisie} » : {p.inner_text("#echelle-erreur")}')
    p.fill('#echelle-mm', '62,25'); p.tap('#echelle-valider')
    mm = s.etat('e.mmParPixel')
    verifier(mm and abs(mm - 62.25 / 200) < 0.002, f'62,25 mm sur 200 px : {mm}')
    p.tap('#btn-echelle'); s.toucher_image(140, 240); s.toucher_image(340, 240); p.fill('#echelle-mm', '12,5'); p.tap('#echelle-valider')
    mm2 = s.etat('e.mmParPixel'); bouton = p.inner_text('#btn-echelle')
    verifier(abs(mm2 - 0.0625) < 0.001 and '0,063 mm' in bouton, f'12,5 mm : {mm2} / bouton « {bouton} »')
    # Échelle la plus grande admise : la fiche doit s'afficher tout de suite, avec un tracé borné.
    p.tap('#btn-echelle'); s.toucher_image(140, 240); s.toucher_image(240, 240); p.fill('#echelle-mm', '1900'); p.tap('#echelle-valider')
    verifier(abs(s.etat('e.mmParPixel') - 19) < 0.3, f'{s.etat("e.mmParPixel")}')
    s.reference(); s.attendre_impacts(3)
    debut = time.time(); p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden]) svg.trace'); duree = time.time() - debut
    cercles = p.locator('#resultat-corps svg.trace circle').count()
    verifier(duree < 1.5 and cercles <= 3 * 2 + 8, f'fiche en {duree:.2f} s avec {cercles} cercles')  # 3 impacts, 3 numéros, 8 anneaux au plus
    verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
    preuve = s.capture('F38_echelle_bornee', pleine=True); s.fermer()
    return (f'navigateur en anglais : « 62,25 » -> {mm:.4f} mm/px, « 12,5 » -> {mm2:.4f} mm/px (bouton « {bouton} ») ; refusés : ' + ' | '.join(refus)
            + f' ; à 19 mm/px, fiche en {duree:.2f} s, {cercles} cercles dans le tracé'), preuve


@essai('F39', 'Formulaire d\'échelle laissé ouvert', 'Arrêter referme le formulaire ; pendant la saisie, on ne peut pas terminer la série par mégarde ; aucun message d\'erreur brut')
def f39(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo()
    p.tap('#btn-echelle'); s.toucher_image(140, 240); s.toucher_image(340, 240)
    verifier(p.is_visible('#form-echelle'), 'formulaire absent')
    p.tap('#btn-arreter'); s.demo()
    verifier(p.is_hidden('#form-echelle') and s.etat('e.pointsEchelle.length') == 0, 'formulaire encore ouvert après « Arrêter »')
    s.reference(); p.tap('#btn-echelle'); s.toucher_image(140, 240); s.toucher_image(340, 240)
    # Formulaire ouvert en pleine série : « Terminer la série » s'efface tant que l'échelle n'est ni validée ni abandonnée.
    verifier(p.is_visible('#form-echelle') and p.is_hidden('#btn-principal'), 'le bouton principal devrait s\'effacer pendant la saisie de l\'échelle')
    p.tap('#echelle-abandon')
    verifier(p.is_hidden('#form-echelle') and p.is_visible('#btn-principal') and s.etat('e.pointsEchelle.length') == 0, 'abandon : formulaire ou repères encore là')
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); quitter_fiche(p, '#btn-autre-cible')
    p.wait_for_function("window.appliTir.etat.phase === 'cadrage'")
    verifier(p.is_hidden('#form-echelle') and p.is_visible('#btn-principal'), 'formulaire ouvert ou bouton principal absent après « Changer de cible »')
    verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
    s.fermer()
    return 'formulaire refermé et repères effacés après « Arrêter » ; en série, le bouton principal s\'efface pendant la saisie et revient après « Abandonner » ; 0 erreur', None


@essai('F40', 'Réglages : valeurs hors bornes, vides ou à virgule', 'Une valeur hors bornes est refusée avec un message et l\'ancienne est rétablie ; la virgule est comprise ; un champ vidé est signalé')
def f40(nav):
    s = Session(nav, '?tirs=0', locale='en-US'); p = s.ouvrir(); p.tap('.onglets button[data-onglet="reglages"]')
    def saisir(champ, valeur):
        p.fill(champ, valeur); p.eval_on_selector(champ, "e => e.dispatchEvent(new Event('change', { bubbles: true }))")
        return json.loads(p.evaluate("localStorage.getItem('appli-tir.reglages.v1')") or 'null')
    obtenus = []
    for champ, valeur, cle, garde in (('#reg-distance', '99999999', 'distanceM', '25'), ('#reg-diametre', '500', 'diametreMm', '5,6'), ('#reg-distance', '0', 'distanceM', '25'), ('#reg-clic', '-1', 'clicValeur', '0,25'), ('#reg-clic', 'abc', 'clicValeur', '0,25')):
        stocke = saisir(champ, valeur)
        erreur = p.inner_text('#reg-erreur') if p.is_visible('#reg-erreur') else ''
        verifier(erreur and p.input_value(champ) == garde and (stocke is None or stocke[cle] == float(garde.replace(',', '.'))), f'{champ}={valeur} : erreur « {erreur} », champ « {p.input_value(champ)} », stocké {stocke}')
        obtenus.append(f'{valeur} refusé')
    stocke = saisir('#reg-clic', '0,25')
    verifier(stocke['clicValeur'] == 0.25 and '1,82 mm à 25 m' in p.inner_text('#reg-clic-mm') and p.is_hidden('#reg-erreur'), f'virgule : {stocke} / {p.inner_text("#reg-clic-mm")}')
    stocke = saisir('#reg-distance', '50,5')
    aide = p.inner_text('#reg-clic-mm')
    verifier(stocke['distanceM'] == 50.5 and 'à 50,5 m' in aide and '50.5' not in aide, f'{stocke} / « {aide} »')
    stocke = saisir('#reg-distance', '')
    message = p.inner_text('#message')
    verifier(stocke['distanceM'] is None and 'n\'est plus renseigné' in message, f'champ vidé : {stocke} / « {message} »')
    preuve = s.capture('F40_reglages_refus', pleine=True); s.fermer()
    return ', '.join(obtenus) + f' (ancienne valeur rétablie, rien d\'enregistré) ; « 0,25 » et « 50,5 » compris avec un navigateur en anglais ; champ vidé : « {message} »', preuve


@essai('F41', 'Texte pour le coach : complet et écrit comme la fiche', 'Le texte donne l\'écart au centre et la correction en clics, avec la virgule décimale')
def f41(nav):
    s = Session(nav, '?tirs=6&intervalle=1300&graine=3'); p = s.ouvrir(); serie_complete(s)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    texte = p.input_value('#resultat-texte'); c = chiffres(p); correction = p.inner_text('#resultat-corps .correction')
    verifier(f'Écart au centre : {c["Écart au centre"]}' in texte, f'écart absent ou différent de la fiche ({c["Écart au centre"]}) : {texte}')
    verifier(f'Dispersion maximale : {c["Dispersion maximale"]}' in texte, 'dispersion écrite autrement que sur la fiche')
    verifier(correction in texte, f'correction absente : {correction}')
    verifier(not re.search(r'\d\.\d', texte), f'point décimal dans le texte : {texte}')
    s.fermer()
    return 'texte : ' + ' / '.join(texte.split('\n')[2:8]), None


@essai('F42', 'Trous apparus entre deux séries', 'Une nouvelle série sur la même cible reprend une référence : les trous faits pendant l\'affichage de la fiche ne sont pas comptés')
def f42(nav):
    s = Session(nav, '?tirs=4&intervalle=1300&graine=3'); p = s.ouvrir(); s.demo(); s.reference(); s.attendre_impacts(2)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    p.wait_for_timeout(5000)  # les tirs 3 et 4 de la cible simulée arrivent pendant que la fiche est affichée
    verifier(s.etat('e.source.simu.verite.length') == 4, 'préparation de l\'essai : 4 trous attendus sur la cible')
    quitter_fiche(p, '#btn-meme-cible')
    verifier(s.etat('e.phase') == 'reference', f'une nouvelle référence devrait être en cours : {s.etat("e.phase")}')
    p.wait_for_function("window.appliTir.etat.phase === 'serie'", timeout=8000)
    message = p.inner_text('#message')
    p.wait_for_timeout(4 * 1300 + 2000 + 3000)
    n = s.etat('e.impacts.length'); total = s.etat('e.source.simu.verite.length')
    verifier(n == 4 and total == 8, f'{n} tirs comptés dans la 2e série pour 4 tirés ({total} trous sur la cible)')
    s.fermer()
    return f'2 trous apparus pendant la fiche ; nouvelle série : « {message} », 4 tirs comptés pour 4 tirés', None


@essai('F43', 'Quitter une série non enregistrée', '« Changer de cible », « Nouvelle série » et « Arrêter » demandent de confirmer quand des tirs seraient perdus')
def f43(nav):
    s = Session(nav, '?tirs=2&intervalle=1300'); p = s.ouvrir(); s.demo(); s.reference(); s.attendre_impacts(2)
    p.tap('#btn-arreter')
    verifier(s.etat('e.phase') == 'serie' and p.inner_text('#btn-arreter') == 'Abandonner la série ?', '« Arrêter » abandonne sans confirmer')
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    p.tap('#btn-meme-cible')
    libelle_meme = p.inner_text('#btn-meme-cible')
    p.tap('#btn-autre-cible'); p.tap('#btn-autre-cible')
    libelle = p.inner_text('#btn-autre-cible')
    verifier(s.etat('e.phase') == 'resultat' and libelle == 'Abandonner cette série et changer de cible ?', f'série abandonnée sans confirmation : {s.etat("e.phase")} / {libelle}')
    verifier(libelle_meme == 'Abandonner cette série et en refaire une ?' and p.inner_text('#btn-meme-cible') == 'Nouvelle série, même cible', f'deux confirmations confondues : « {libelle_meme} » / « {p.inner_text("#btn-meme-cible")} »')
    preuve = s.capture('F43_abandon_a_confirmer', pleine=True)
    p.tap('#btn-enregistrer'); p.tap('#btn-autre-cible')
    verifier(s.etat('e.phase') == 'cadrage', 'une série enregistrée se quitte sans confirmation')
    s.reference(); p.tap('#btn-ajouter'); s.toucher_image(200, 200)
    p.tap('#btn-arreter'); p.wait_for_timeout(DELAI); p.tap('#btn-arreter')
    verifier(s.etat('e.phase') == 'accueil' and p.is_hidden('#reprise'), 'abandon confirmé : retour à l\'accueil sans série à reprendre')
    s.fermer()
    return f'« Arrêter » en série : « Abandonner la série ? » ; « Changer de cible » : « {libelle} », double appui ignoré ; « Nouvelle série » : « {libelle_meme} », désarmé quand l\'autre est armé ; après enregistrement, sortie directe', preuve


@essai('F44', 'Stockage abîmé', 'Des entrées illisibles dans la liste des séries sont ignorées : les séries valides s\'affichent et l\'enregistrement marche')
def f44(nav):
    s = Session(nav, '?tirs=0')
    abime = {'version': 1, 'series': [None, 5, 'x', {'id': 'sans-impacts'}, {'impacts': [{'x': 10, 'y': 10}, {'x': 40, 'y': 50}, None], 'date': '2026-01-01T10:00:00Z'}]}
    s.ctx.add_init_script(f"if (!localStorage.getItem('appli-tir.series.v1')) localStorage.setItem('appli-tir.series.v1', {json.dumps(json.dumps(abime))}); localStorage.setItem('appli-tir.reglages.v1', '[1,2]');")
    p = s.ouvrir(); p.tap('.onglets button[data-onglet="series"]')
    lignes = p.eval_on_selector_all('#series-liste li', 'l => l.map(x => x.innerText)')
    verifier(len(lignes) == 1 and '2 tirs' in lignes[0] and 'dispersion 50,0 px' in lignes[0], f'liste : {lignes}')
    p.tap('#series-liste button'); p.wait_for_selector('#serie-detail:not([hidden])')
    p.tap('.onglets button[data-onglet="tir"]'); s.demo(); s.reference(); p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); p.tap('#btn-enregistrer')
    verifier(len(series_stockees(p)) == 2 and not s.erreurs, f'{len(series_stockees(p))} séries / erreurs {s.erreurs}')
    p.tap('.onglets button[data-onglet="reglages"]')
    verifier(p.input_value('#reg-distance') == '25', 'réglages illisibles : les valeurs par défaut sont attendues')
    s.fermer()
    return 'liste contenant null, un nombre, un texte et une série sans impacts : seule la série valide est listée (2 tirs, 50,0 px) ; nouvel enregistrement réussi ; 0 erreur', None


@essai('F46', 'Caméra : panne inconnue', 'Pas de texte technique en anglais dans le message ; le détail est gardé pour le diagnostic')
def f46(nav):
    s = Session(nav); p = s.ouvrir()
    p.evaluate("() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new Error('Not supported')); }")
    p.tap('#btn-camera'); p.wait_for_selector('#bandeau:not([hidden])')
    texte = p.inner_text('#bandeau-texte')
    verifier('Not supported' not in texte and 'réessaie. Tu peux essayer' in texte, texte)
    p.tap('.onglets button[data-onglet="reglages"]')
    diag = dict(zip(p.eval_on_selector_all('#diagnostic dt', 'l => l.map(x => x.textContent)'), p.eval_on_selector_all('#diagnostic dd', 'l => l.map(x => x.textContent)')))
    verifier('Not supported' in diag['Dernière erreur de caméra'], f'{diag}')
    preuve = s.capture('F46_panne_inconnue'); s.fermer()
    return f'« {texte} » ; diagnostic : « {diag["Dernière erreur de caméra"]} »', preuve


def contraste(c1, c2):
    def lum(c):
        v = [int(x) / 255 for x in re.findall(r'\d+', c)[:3]]
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    a, b = sorted((lum(c1), lum(c2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


@essai('F47', 'Accessibilité', 'Champs nommés, contraste suffisant, compteur annoncé, pointage possible au clavier, focus placé après chaque étape')
def f47(nav):
    s = Session(nav, '?tirs=2&intervalle=1300'); p = s.ouvrir()
    sans_nom = p.evaluate('''() => [...document.querySelectorAll('input, select, textarea')].filter((e) => !e.getAttribute('aria-label') && !(e.id && document.querySelector('label[for="' + e.id + '"]'))).map((e) => e.id)''')
    verifier(not sans_nom, f'champs sans étiquette : {sans_nom}')
    s.demo()
    verifier(p.evaluate('document.activeElement.id') == 'btn-principal', 'focus attendu sur le bouton principal après l\'ouverture de la cible')
    s.reference()
    verifier(p.evaluate('document.activeElement.id') == 'btn-principal', f'focus perdu après la référence : {p.evaluate("document.activeElement.tagName")}')
    s.attendre_impacts(2)
    couleurs = p.evaluate("(() => { const b = document.querySelector('#bande li:last-child button'); const c = getComputedStyle(b); return [c.color, c.backgroundColor]; })()")
    ratio = contraste(*couleurs)
    verifier(ratio >= 4.5, f'contraste de la puce du dernier tir : {ratio:.2f} ({couleurs})')
    verifier(p.get_attribute('#compteur', 'aria-live') == 'polite', 'le compteur de tirs doit être annoncé')
    # Pointage au clavier : flèches puis Entrée.
    p.focus('#btn-ajouter'); p.keyboard.press('Enter')
    p.focus('#calque')
    for _ in range(5): p.keyboard.press('ArrowRight')
    for _ in range(3): p.keyboard.press('ArrowUp')
    p.keyboard.press('Shift+ArrowLeft')
    preuve = s.capture('F47_pointage_clavier')
    p.keyboard.press('Enter')
    dernier = s.etat('e.impacts[e.impacts.length - 1]')
    attendu = (240 + 5 * 4.8 - 24, 240 - 3 * 4.8)
    verifier(dernier['manuel'] and abs(dernier['x'] - attendu[0]) < 0.6 and abs(dernier['y'] - attendu[1]) < 0.6, f'impact au clavier : {dernier}, attendu {attendu}')
    p.focus('#btn-principal'); p.keyboard.press('Enter'); p.wait_for_selector('#resultat:not([hidden])')
    verifier(p.evaluate('document.activeElement.id') == 'resultat-titre', f'focus après « Terminer » : {p.evaluate("document.activeElement.id")}')
    noir_sur_rose = p.evaluate("(() => { const t = document.querySelector('#resultat-corps svg.trace text[font-weight]'); return t.getAttribute('fill'); })()")
    verifier(noir_sur_rose == '#000', f'numéros du tracé : {noir_sur_rose}')
    p.focus('#btn-enregistrer'); p.keyboard.press('Enter')
    verifier(p.evaluate('document.activeElement.id') == 'btn-copier', f'focus perdu après l\'enregistrement : {p.evaluate("document.activeElement.tagName")}')
    s.fermer()
    return f'tous les champs sont nommés ; puce du dernier tir : contraste {ratio:.1f} pour 1 ; compteur annoncé ; impact posé au clavier en ({dernier["x"]:.0f}, {dernier["y"]:.0f}) ; focus gardé après la référence, la fin de série et l\'enregistrement', preuve


@essai('F48', 'Détail d\'une série ouvert depuis une longue liste', 'Le détail s\'ouvre en haut de page, avec les notes lisibles')
def f48(nav):
    s = Session(nav, '?tirs=0')
    series = [{'id': f's{i}', 'date': f'2026-12-{1 + i % 28:02d}T10:00:00Z', 'impacts': [{'x': 10, 'y': 10}, {'x': 40 + i, 'y': 50}], 'reglages': {'calibre': '.22 LR', 'distanceM': 25}, 'notes': f'note de la série {i}'} for i in range(40)]
    s.ctx.add_init_script(f"if (!localStorage.getItem('appli-tir.series.v1')) localStorage.setItem('appli-tir.series.v1', {json.dumps(json.dumps({'version': 1, 'series': series}))});")
    p = s.ouvrir(); debut = time.time(); p.tap('.onglets button[data-onglet="series"]')
    verifier(p.locator('#series-liste li').count() == 40, 'liste incomplète'); duree = time.time() - debut
    p.locator('#series-liste li:nth-child(38) button').scroll_into_view_if_needed()
    defile = p.evaluate('window.scrollY')
    p.locator('#series-liste li:nth-child(38) button').tap(); p.wait_for_selector('#serie-detail:not([hidden])')
    g = geometrie(p, 'detail-titre', 'detail-notes')
    verifier(defile > 500 and p.evaluate('window.scrollY') == 0 and 0 <= g['detail-titre']['h'] < 200, f'détail hors écran : défilement {p.evaluate("window.scrollY")}, titre {g["detail-titre"]}')
    notes = p.inner_text('#detail-notes')
    verifier(notes == 'Notes : note de la série 37', notes)
    preuve = s.capture('F48_detail_en_haut'); s.fermer()
    return f'40 séries listées en {duree:.2f} s ; liste défilée de {defile:.0f} px, détail ouvert en haut de page ; « {notes} » affiché', preuve


@essai('F49', 'Double appui sur « Nouvelle série, même cible »', 'Le second appui ne termine pas la série qui vient de s\'ouvrir')
def f49(nav):
    obtenus = []
    for largeur, hauteur in ((390, 844), (320, 568)):
        s = Session(nav, '?tirs=0', viewport={'width': largeur, 'height': hauteur}); p = s.ouvrir(); s.demo(); s.reference()
        p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
        p.evaluate('window.scrollTo(0, document.documentElement.scrollHeight)')
        b = geometrie(p, 'btn-meme-cible')['btn-meme-cible']
        barre = p.evaluate("document.querySelector('.onglets').getBoundingClientRect().top")
        verifier(b['b'] <= barre, f'préparation : bouton sous la barre d\'onglets {b}')
        x, y = b['g'] + b['l'] / 2, b['h'] + b['ht'] / 2
        p.touchscreen.tap(x, y); p.touchscreen.tap(x, y); p.wait_for_timeout(60); p.touchscreen.tap(x, y)
        p.wait_for_timeout(1800)
        phase = s.etat('e.phase')
        verifier(phase == 'serie', f'{largeur} px : après un triple appui au même endroit, phase « {phase} »')
        obtenus.append(f'{largeur}×{hauteur} : série en cours'); s.fermer()
    return 'trois appuis au même endroit de l\'écran -> ' + ' ; '.join(obtenus), None


@essai('F50', 'Appui juste après un glissement rapide du cadre', '« Prendre la référence » touché aussitôt après avoir déplacé la zone est pris en compte')
def f50(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo()
    p.eval_on_selector('#zone-taille', "e => { e.value = 50; e.dispatchEvent(new Event('input', { bubbles: true })); }")
    cdp = s.ctx.new_cdp_session(p)
    x0, y0 = s.ecran(240, 240); x1, y1 = s.ecran(330, 300)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x0, 'y': y0}]})
    for i in range(1, 5):
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x0 + (x1 - x0) * i / 4, 'y': y0 + (y1 - y0) * i / 4}]})
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    zone = s.etat('e.zone')
    verifier(abs(zone['x'] - 210) <= 3 and abs(zone['y'] - 180) <= 3, f'zone après glissement tactile : {zone}')
    debut = time.time(); p.tap('#btn-principal')
    p.wait_for_function("window.appliTir.etat.phase !== 'cadrage'", timeout=1500)
    delai = (time.time() - debut) * 1000
    p.wait_for_function("window.appliTir.etat.phase === 'serie'", timeout=8000)
    verifier(s.etat('e.zone.x') == zone['x'], 'la zone a bougé pendant la référence')
    s.fermer()
    return f'glissement tactile rapide (zone déplacée en x = {zone["x"]}, y = {zone["y"]}), puis appui : référence lancée en {delai:.0f} ms', None


@essai('F51', 'Stockage plein', 'Les séries déjà enregistrées restent visibles ; l\'échec d\'un enregistrement est annoncé clairement')
def f51(nav):
    s = Session(nav, '?tirs=0')
    ancienne = {'version': 1, 'series': [{'id': 'a', 'date': '2026-12-01T10:00:00Z', 'impacts': [{'x': 10, 'y': 10}, {'x': 40, 'y': 50}], 'reglages': {}}]}
    s.ctx.add_init_script(f"if (!localStorage.getItem('appli-tir.series.v1')) localStorage.setItem('appli-tir.series.v1', {json.dumps(json.dumps(ancienne))}); Storage.prototype.setItem = function () {{ throw new DOMException('plein', 'QuotaExceededError'); }};")
    p = s.ouvrir(); p.tap('.onglets button[data-onglet="series"]')
    verifier(p.locator('#series-liste li').count() == 1, 'la série déjà enregistrée doit rester visible')
    p.tap('.onglets button[data-onglet="tir"]'); s.demo(); s.reference(); p.tap('#btn-ajouter'); s.toucher_image(200, 200)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); p.tap('#btn-enregistrer')
    texte = p.inner_text('#bandeau-texte') if p.is_visible('#bandeau') else ''
    preuve = s.capture('F51_stockage_plein')
    verifier('n\'a pas pu être enregistrée' in texte and 'Copie le texte' in texte and p.is_enabled('#btn-enregistrer'), f'bandeau : « {texte} »')
    p.tap('.onglets button[data-onglet="reglages"]')
    diag = dict(zip(p.eval_on_selector_all('#diagnostic dt', 'l => l.map(x => x.textContent)'), p.eval_on_selector_all('#diagnostic dd', 'l => l.map(x => x.textContent)')))
    verifier(diag['Stockage durable'] == 'oui, mais plein' and not s.erreurs, f'{diag["Stockage durable"]} / {s.erreurs}')
    s.fermer()
    return f'série ancienne toujours listée ; enregistrement refusé, alerte visible sur la fiche : « {texte} » ; diagnostic « oui, mais plein » ; 0 erreur console', preuve


@essai('F54', 'Cible simulée rejouable', 'La même graine donne les mêmes tirs aux mêmes endroits, quel que soit l\'instant du départ')
def f54(nav):
    positions = []
    for attente, graine in ((0, 3), (700, 3), (0, 4)):
        s = Session(nav, f'?tirs=5&intervalle=400&graine={graine}'); p = s.ouvrir(); s.demo(); p.wait_for_timeout(attente); s.reference()
        positions.append([(round(v['x'], 3), round(v['y'], 3)) for v in s.etat('e.source.simu.verite')]); s.fermer()
    verifier(positions[0] == positions[1], f'même graine, positions différentes : {positions[0]} / {positions[1]}')
    verifier(positions[0] != positions[2], 'deux graines différentes donnent les mêmes tirs')
    return f'graine 3, départ décalé de 0,7 s : 5 positions identiques ({positions[0][0]} …) ; graine 4 : positions différentes', None


@essai('F55', 'Mise à jour de l\'appli hors ligne', 'À l\'installation de la nouvelle version, le cache de l\'ancienne version est supprimé')
def f55(nav):
    s = Session(nav); p = s.page
    p.goto(BASE + 'manifest.webmanifest')
    p.evaluate("caches.open('appli-tir-0.1.0').then((c) => c.put('index.html', new Response('ancienne version')))")
    verifier(p.evaluate('caches.keys()') == ['appli-tir-0.1.0'], 'préparation : ancien cache absent')
    s.ouvrir()
    p.wait_for_function("navigator.serviceWorker.ready.then(() => caches.keys()).then((k) => k.length === 1 && k[0] === 'appli-tir-" + VERSION + "')", timeout=15000)
    cles = p.evaluate('caches.keys()')
    p.reload(); p.wait_for_function('window.appliTir && window.appliTir.version')
    version = p.evaluate('window.appliTir.version')
    verifier(cles == ['appli-tir-' + VERSION] and version == VERSION, f'{cles} / {version}')
    s.fermer()
    return f'cache « appli-tir-0.1.0 » présent avant l\'ouverture ; après installation : {cles}, appli servie en version {version}', None


@essai('F56', 'Impact ajouté à la main : marquage partout', 'L\'impact manuel est en pointillé dans la bande et le tracé, et marqué d\'un astérisque dans le texte')
def f56(nav):
    s = Session(nav, '?tirs=1&intervalle=1300&graine=3'); p = s.ouvrir(); serie_complete(s, tirs=1)
    p.tap('#btn-ajouter'); s.toucher_image(300, 200)
    bande = p.eval_on_selector_all('#bande li', 'l => l.map(x => x.className)')
    libelle = p.get_attribute('#bande li:nth-child(2) button', 'aria-label')
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
    pointilles = p.eval_on_selector_all('#resultat-corps svg.trace circle.impact', 'l => l.map(x => x.getAttribute("stroke-dasharray"))')
    texte = p.input_value('#resultat-texte')
    verifier(bande == ['', 'manuel'] and 'ajouté à la main' in libelle, f'bande : {bande} / {libelle}')
    verifier(pointilles == ['', '3 2'], f'tracé : {pointilles}')
    verifier(re.search(r'2:\([^)]*\)\*', texte) and '* impact ajouté à la main' in texte, texte)
    s.fermer()
    return 'bande : 2e puce en pointillé, nommée « ' + libelle + ' » ; tracé : 2e cercle en pointillé ; texte : « 2:(…)* » et sa légende', None


@essai('F57', 'Zone surveillée réduite et déplacée', 'Les tirs sont comptés au bon endroit de l\'image quand la zone ne couvre qu\'une partie de l\'image')
def f57(nav):
    s = Session(nav, '?tirs=5&intervalle=1300&graine=3'); p = s.ouvrir(); s.demo()
    p.eval_on_selector('#zone-taille', "e => { e.value = 50; e.dispatchEvent(new Event('input', { bubbles: true })); }")
    x0, y0 = s.ecran(240, 240); x1, y1 = s.ecran(270, 250)
    p.mouse.move(x0, y0); p.mouse.down(); p.mouse.move((x0 + x1) / 2, (y0 + y1) / 2); p.mouse.move(x1, y1); p.mouse.up()
    zone = s.etat('e.zone')
    verifier(abs(zone['x'] - 150) <= 2 and abs(zone['y'] - 130) <= 2 and zone['c'] == 240, f'zone : {zone}')
    s.reference(); s.attendre_impacts(5); p.wait_for_timeout(2000)
    impacts = s.etat('e.impacts'); verite = s.etat('e.source.simu.verite')
    dans = [v for v in verite if zone['x'] + 12 <= v['x'] <= zone['x'] + zone['c'] - 12 and zone['y'] + 12 <= v['y'] <= zone['y'] + zone['c'] - 12]
    verifier(len(dans) == 5, f'préparation : {len(dans)} tirs sur 5 tombent dans la zone')
    ecarts = [math.hypot(i['x'] - v['x'], i['y'] - v['y']) for i, v in zip(impacts, verite)]
    verifier(len(impacts) == 5 and max(ecarts) <= 3, f'{len(impacts)} impacts, écarts {[round(e, 1) for e in ecarts]}')
    preuve = s.capture('F57_zone_reduite'); s.fermer()
    return f'zone de 240 px placée en ({zone["x"]}, {zone["y"]}) : 5 tirs sur 5, écart maximal {max(ecarts):.1f} px', preuve


@essai('F58', 'Étalonner l\'échelle sur petit écran et téléphone couché', 'Au repos, les outils d\'échelle et de centre sont touchables sans défiler ; l\'image reste à l\'écran ; les repères se posent au bon endroit et le formulaire est utilisable')
def f58(nav):
    obtenus = []
    for largeur, hauteur in ((320, 568), (844, 390)):
        s = Session(nav, '?tirs=0', viewport={'width': largeur, 'height': hauteur}); p = s.ouvrir(); s.demo()
        au_repos = p.evaluate('''() => ['btn-echelle', 'btn-centre', 'btn-principal'].map((id) => { const b = document.getElementById(id).getBoundingClientRect();
            const e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return e ? e.id : 'hors écran'; }).concat([String(window.scrollY)])''')
        verifier(au_repos == ['btn-echelle', 'btn-centre', 'btn-principal', '0'], f'{largeur}×{hauteur} : au repos, outils recouverts ou hors écran {au_repos}')
        p.tap('#btn-echelle')
        g = geometrie(p, 'cadre')['cadre']
        verifier(g['h'] >= -0.5 and g['b'] <= hauteur, f'{largeur}×{hauteur} : image sortie de l\'écran après défilement vers les outils {g}')
        s.toucher_image(140, 240); s.toucher_image(340, 240)
        points = s.etat('e.pointsEchelle')
        verifier(len(points) == 2 and abs(points[0]['x'] - 140) <= 3 and abs(points[1]['x'] - 340) <= 3 and abs(points[0]['y'] - 240) <= 3, f'{largeur}×{hauteur} : repères mal posés {points}')
        barre = p.evaluate("document.querySelector('.onglets').getBoundingClientRect().top")
        c = geometrie(p, 'echelle-mm', 'cadre')
        verifier(p.is_visible('#form-echelle') and c['echelle-mm']['b'] <= barre and c['echelle-mm']['h'] >= c['cadre']['b'] - 0.5 if largeur < 500 else c['echelle-mm']['h'] >= 0, f'{largeur}×{hauteur} : champ de distance masqué {c}')
        # Le champ et son bouton doivent être réellement touchables : rien ne les recouvre.
        dessus = p.evaluate('''() => ['echelle-mm', 'echelle-valider'].map((id) => { const b = document.getElementById(id).getBoundingClientRect();
            const e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return e ? (e.id || e.tagName) : 'hors écran'; })''')
        verifier(dessus == ['echelle-mm', 'echelle-valider'] and p.is_hidden('#btn-principal'), f'{largeur}×{hauteur} : champ ou bouton recouvert par {dessus}')
        p.fill('#echelle-mm', '100'); p.tap('#echelle-valider')
        mm = s.etat('e.mmParPixel')
        verifier(mm and abs(mm - 0.5) < 0.02 and p.is_visible('#btn-principal'), f'{largeur}×{hauteur} : échelle {mm}')
        if largeur == 320: preuve = s.capture('F58_echelle_petit_ecran')
        obtenus.append(f'{largeur}×{hauteur} : image de {g["ht"]:.0f} px visible, échelle {mm:.3f} mm/px'); s.fermer()
    return ' ; '.join(obtenus), preuve


@essai('F59', 'Appli hébergée comme aperçu : série gardée quand la page est rechargée par une mise à jour', 'La série confiée à l\'hébergeur est proposée à la reprise, même sans stockage du navigateur')
def f59(nav):
    s = Session(nav, '?tirs=0')
    # Hébergeur simulé : il garde ce que la page lui confie et le lui rend au chargement suivant. Le stockage du navigateur est interdit.
    s.ctx.add_init_script("""Storage.prototype.getItem = Storage.prototype.setItem = function () { throw new DOMException('interdit', 'SecurityError'); };
        const garde = JSON.parse(window.name || 'null');
        window.claude = { hot: { snapshot: (f) => { window.__prise = f; }, ready: (f) => f(garde), data: garde } };""")
    p = s.ouvrir(); s.demo(); s.reference()
    p.tap('#btn-ajouter'); s.toucher_image(200, 210); p.tap('#btn-ajouter'); s.toucher_image(260, 250)
    p.evaluate('window.name = JSON.stringify(window.__prise())')  # l'hébergeur prend l'état juste avant de recharger la page
    s.ouvrir('?tirs=0')
    verifier(p.is_visible('#reprise') and '2 tirs' in p.inner_text('#reprise-texte'), f'reprise absente : {p.inner_text("#accueil")}')
    p.tap('#btn-reprendre'); p.wait_for_selector('#resultat:not([hidden])')
    verifier(nombre(chiffres(p)['Tirs']) == 2 and not s.erreurs, f'{chiffres(p)} / {s.erreurs}')
    s.fermer()
    return 'stockage du navigateur interdit, page rechargée : « 2 tirs » proposés à la reprise, fiche rouverte avec ses 2 tirs', None


@essai('F60', 'Série à reprendre et nouvelle série', 'Commencer une autre série ne détruit pas la série interrompue : elle est rangée dans les séries enregistrées')
def f60(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo(); s.reference()
    for x, y in ((200, 200), (230, 215), (250, 260)):
        p.tap('#btn-ajouter'); s.toucher_image(x, y)
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])'); p.fill('#resultat-notes', 'Vent de gauche')
    s.ouvrir('?tirs=0')
    verifier(p.is_visible('#reprise') and '3 tirs' in p.inner_text('#reprise-texte'), 'préparation : la reprise devrait être proposée')
    # La caméra ne s'ouvre pas : aucune série ne commence, donc rien n'est rangé et la reprise reste proposée.
    p.evaluate("() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('essai', 'NotFoundError')); }")
    p.tap('#btn-camera'); p.wait_for_selector('#bandeau:not([hidden])')
    alerte_camera = p.inner_text('#bandeau-texte')
    brouillon = json.loads(p.evaluate("localStorage.getItem('appli-tir.brouillon.v1')") or 'null')
    verifier('Aucune caméra trouvée' in alerte_camera and brouillon and len(brouillon['impacts']) == 3 and series_stockees(p) == [],
             f'caméra absente : « {alerte_camera} », brouillon {brouillon and len(brouillon["impacts"])}, séries {len(series_stockees(p))}')
    verifier(p.is_visible('#reprise') and '3 tirs' in p.inner_text('#reprise-texte') and not p.is_visible('#message'), f'caméra absente : reprise visible {p.is_visible("#reprise")}, message « {p.inner_text("#message")} »')
    s.capture('F60_camera_absente')
    s.demo()
    message = p.inner_text('#message')
    series = series_stockees(p)
    verifier(len(series) == 1 and len(series[0]['impacts']) == 3 and series[0]['notes'] == 'Vent de gauche. Série interrompue, rangée automatiquement.', f'série interrompue non rangée : {[(len(x["impacts"]), x.get("notes")) for x in series]}')
    verifier('rangée dans l\'onglet Séries' in message and p.evaluate("localStorage.getItem('appli-tir.brouillon.v1')") is None, f'« {message} »')
    s.reference(); p.tap('#btn-ajouter'); s.toucher_image(300, 300)
    s.ouvrir('?tirs=0')
    series = series_stockees(p)
    verifier('1 tir' in p.inner_text('#reprise-texte') and len(series) == 1 and len(series[0]['impacts']) == 3, 'la nouvelle série a abîmé l\'ancienne')
    # Stockage plein au moment de ranger : on ne commence pas, et la série à reprendre reste intacte.
    p.evaluate("() => { Storage.prototype.setItem = function () { throw new DOMException('plein', 'QuotaExceededError'); }; }")
    p.tap('#btn-demo')
    alerte = p.inner_text('#bandeau-texte') if p.is_visible('#bandeau') else ''
    brouillon = json.loads(p.evaluate("localStorage.getItem('appli-tir.brouillon.v1')") or 'null')
    verifier(s.etat('e.phase') == 'accueil' and 'n\'a pas pu être rangée' in alerte and brouillon and len(brouillon['impacts']) == 1, f'phase {s.etat("e.phase")} / « {alerte} » / {brouillon}')
    verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
    preuve = s.capture('F60_serie_rangee'); s.fermer()
    return (f'série de 3 tirs interrompue, avec une note ; caméra absente : rien n\'est rangé, la reprise reste proposée ; nouvelle série lancée : « {message} », '
            f'3 tirs retrouvés dans Séries, note « {series[0]["notes"]} » ; stockage plein : démarrage refusé, série à reprendre intacte'), preuve


@essai('F61', 'Numéros lisibles sur un groupement serré', 'Les étiquettes numérotées ne se recouvrent pas, même quand les impacts se touchent')
def f61(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo(); s.reference()
    for x, y in ((240, 240), (245, 243), (237, 247), (247, 235), (241, 244), (233, 238)):
        p.tap('#btn-ajouter'); s.toucher_image(x, y)
    etiquettes = s.etat('e.etiquettes'); impacts = s.etat('e.impacts')
    k = s.etat('e.source.largeur') / p.evaluate("document.getElementById('cadre').getBoundingClientRect().width")
    ecarts = [math.hypot(a['x'] - b['x'], a['y'] - b['y']) / k for i, a in enumerate(etiquettes) for b in etiquettes[i + 1:]]
    eloignement = max(math.hypot(e['x'] - m['x'], e['y'] - m['y']) / k for e, m in zip(etiquettes, impacts))
    verifier(len(etiquettes) == 6 and min(ecarts) >= 18.5, f'étiquettes trop proches : {min(ecarts):.1f} px d\'écran pour 18 px de diamètre')
    verifier(eloignement <= 70, f'une étiquette part à {eloignement:.0f} px de son impact')
    preuve = s.capture('F61_groupement_serre')
    # Second groupement serré, dans le coin de l'image : les numéros doivent rester entiers dans le cadre.
    for x, y in ((12, 10), (15, 13), (10, 15), (17, 9), (13, 12)):
        p.tap('#btn-ajouter'); s.toucher_image(x, y)
    etiquettes = s.etat('e.etiquettes'); largeur, hauteur = s.etat('e.source.largeur'), s.etat('e.source.hauteur')
    ecarts_coin = [math.hypot(a['x'] - b['x'], a['y'] - b['y']) / k for i, a in enumerate(etiquettes) for b in etiquettes[i + 1:]]
    marge = min(min(e['x'], e['y'], largeur - e['x'], hauteur - e['y']) for e in etiquettes) / k
    verifier(len(etiquettes) == 11 and marge >= 9 and min(ecarts_coin) >= 18.5, f'coin de l\'image : numéro à {marge:.1f} px d\'écran du bord (9 voulus), écart minimal {min(ecarts_coin):.1f} px')
    s.capture('F61_coin_image')
    # Tracé de la fiche : 11 points à leur place, 11 numéros qui ne s'empilent pas et restent dans le tracé.
    p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden]) svg.trace')
    numeros = p.eval_on_selector_all('#resultat-corps svg.trace circle.numero', 'l => l.map(c => [Number(c.getAttribute("cx")), Number(c.getAttribute("cy"))])')
    textes = p.eval_on_selector_all('#resultat-corps svg.trace text[font-weight]', 'l => l.map(x => x.textContent)')
    points = p.locator('#resultat-corps svg.trace circle.impact').count()
    places = p.eval_on_selector_all('#resultat-corps svg.trace circle.impact', 'l => l.map(c => [Number(c.getAttribute("cx")), Number(c.getAttribute("cy"))])')
    ecarts_fiche = [math.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(numeros) for b in numeros[i + 1:]]
    degagement = min(math.hypot(n[0] - m[0], n[1] - m[1]) for n in numeros for m in places)
    dans_trace = all(9 <= v <= 291 for n in numeros for v in n)
    verifier(points == 11 and textes == [str(i) for i in range(1, 12)], f'tracé : {points} points, numéros {textes}')
    verifier(min(ecarts_fiche) >= 18.5 and dans_trace, f'tracé de la fiche : écart minimal {min(ecarts_fiche):.1f} pour des pastilles de 18, dans le tracé : {dans_trace}')
    verifier(degagement >= 14.5, f'tracé de la fiche : un numéro est à {degagement:.1f} d\'un impact et le cache (14,5 voulus : pastille de 9, point de 5)')
    verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
    p.eval_on_selector('#resultat-corps svg.trace', 'e => e.scrollIntoView({ block: "center" })'); p.screenshot(path=str(CAPTURES / f'F61_trace_fiche.{IMAGE["ext"]}'), type=IMAGE['type'], **({'quality': IMAGE['quality']} if 'quality' in IMAGE else {}))
    s.fermer()
    return (f'6 impacts dans un carré de 14 px : écart minimal entre deux étiquettes {min(ecarts):.1f} px d\'écran (diamètre d\'une étiquette : 18 px), étiquette la plus éloignée à {eloignement:.0f} px de son impact ; '
            f'5 impacts de plus dans le coin de l\'image : numéro le plus proche du bord à {marge:.1f} px, écart minimal {min(ecarts_coin):.1f} px ; '
            f'tracé de la fiche : 11 points, 11 numéros, écart minimal {min(ecarts_fiche):.1f} pour des pastilles de 18, aucun numéro à moins de {degagement:.1f} d\'un impact'), preuve


@essai('F62', 'Clavier : zone, échelle et choix d\'un tir', 'Les flèches déplacent la zone au cadrage ; le focus reste sur un élément utile après l\'échelle, le choix d\'un tir et le dernier retrait')
def f62(nav):
    s = Session(nav, '?tirs=2&intervalle=1300'); p = s.ouvrir(); s.demo()
    p.eval_on_selector('#zone-taille', "e => { e.value = 60; e.dispatchEvent(new Event('input', { bubbles: true })); }")
    avant = s.etat('e.zone')
    p.focus('#calque')
    for _ in range(5): p.keyboard.press('ArrowRight')
    for _ in range(2): p.keyboard.press('ArrowDown')
    zone = s.etat('e.zone')
    verifier(abs(zone['x'] - avant['x'] - 24) < 0.6 and abs(zone['y'] - avant['y'] - 9.6) < 0.6 and zone['c'] == avant['c'], f'zone au clavier : {avant} -> {zone}')
    for _ in range(40): p.keyboard.press('Shift+ArrowLeft')
    verifier(s.etat('e.zone.x') == 0, 'la zone doit s\'arrêter au bord de l\'image')
    for _ in range(4): p.keyboard.press('Shift+ArrowRight')   # zone ramenée sur la cible pour la suite
    # Échelle entièrement au clavier.
    p.focus('#btn-echelle'); p.keyboard.press('Enter'); p.focus('#calque'); p.keyboard.press('Enter')
    for _ in range(20): p.keyboard.press('ArrowRight')
    p.keyboard.press('Enter')
    verifier(p.evaluate('document.activeElement.id') == 'echelle-mm', 'le champ de distance devrait avoir le focus')
    p.keyboard.type('48'); p.keyboard.press('Enter')
    mm = s.etat('e.mmParPixel'); focus_echelle = p.evaluate('document.activeElement.id')
    verifier(mm and abs(mm - 0.5) < 0.01 and focus_echelle == 'btn-echelle', f'échelle {mm}, focus « {focus_echelle} »')
    p.focus('#btn-principal'); p.keyboard.press('Enter'); p.wait_for_function("window.appliTir.etat.phase === 'serie'", timeout=8000)
    s.attendre_impacts(2); p.wait_for_timeout(1200)
    p.focus('#bande li:nth-child(1) button'); p.keyboard.press('Enter')
    focus_puce = p.evaluate("(() => { const e = document.activeElement; return [e.tagName, e.getAttribute('aria-pressed'), e.textContent, e.closest('#bande') ? 'bande' : 'ailleurs']; })()")
    verifier(focus_puce == ['BUTTON', 'true', '1', 'bande'] and p.inner_text('#btn-annuler') == 'Retirer le tir n° 1', f'focus après le choix d\'un tir : {focus_puce}')
    p.focus('#btn-annuler'); p.keyboard.press('Enter'); p.keyboard.press('Enter')
    focus_fin = p.evaluate('document.activeElement.id')
    verifier(s.etat('e.impacts.length') == 0 and focus_fin == 'btn-ajouter', f'{s.etat("e.impacts.length")} impact(s), focus « {focus_fin} »')
    s.fermer()
    return f'zone déplacée aux flèches de ({avant["x"]:.0f} ; {avant["y"]:.0f}) à ({zone["x"]:.0f} ; {zone["y"]:.0f}), butée au bord ; échelle saisie au clavier ({mm:.3f} mm/px), focus rendu à « Étalonner l\'échelle » ; tir choisi à Entrée : focus sur sa puce ; dernier tir retiré : focus sur « Ajouter un impact »', None


@essai('F64', 'Reprise après un effacement commencé', 'Toucher « Effacer cette série » puis « Reprendre » reprend la série, et le bouton d\'effacement ne reste pas armé')
def f64(nav):
    s = Session(nav, '?tirs=0'); p = s.ouvrir(); s.demo(); s.reference()
    for x, y in ((200, 200), (260, 230)):
        p.tap('#btn-ajouter'); s.toucher_image(x, y)
    s.ouvrir('?tirs=0')
    libelle = p.inner_text('#btn-oublier')
    p.tap('#btn-oublier')
    arme = p.inner_text('#btn-oublier')
    verifier(arme == 'Confirmer : effacer cette série' and p.get_attribute('#btn-oublier', 'data-arme'), f'préparation : bouton non armé (« {arme} »)')
    p.tap('#btn-reprendre'); p.wait_for_function("window.appliTir.etat.phase !== 'accueil'")
    etat_bouton = p.evaluate("(() => { const b = document.getElementById('btn-oublier'); return [b.dataset.arme || null, b.textContent]; })()")
    verifier(etat_bouton == [None, libelle], f'bouton d\'effacement après la reprise : {etat_bouton}')
    brouillon = json.loads(p.evaluate("localStorage.getItem('appli-tir.brouillon.v1')") or 'null')
    verifier(s.etat('e.impacts.length') == 2 and brouillon and len(brouillon['impacts']) == 2, f'{s.etat("e.impacts.length")} impacts repris, brouillon {brouillon and len(brouillon["impacts"])}')
    p.wait_for_timeout(6500)  # au-delà du délai de désarmement automatique : rien ne doit s'effacer
    brouillon = json.loads(p.evaluate("localStorage.getItem('appli-tir.brouillon.v1')") or 'null')
    verifier(s.etat('e.impacts.length') == 2 and brouillon and len(brouillon['impacts']) == 2, 'la série reprise a été abîmée après 6 s')
    verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
    s.fermer()
    return f'« {libelle} » touché (« {arme} »), puis « Reprendre » : série de 2 tirs reprise, bouton revenu à « {etat_bouton[1]} », rien d\'effacé 6,5 s plus tard', None


def lancer_camera(jeu, fichier=None):
    args = ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream']
    if fichier: args.append(f'--use-file-for-fake-video-capture={fichier}')
    return jeu.chromium.launch(args=args)


def camera_f28(jeu):
    """Caméra réelle du point de vue de l'appli : Chromium présente une vidéo d'essai comme caméra."""
    dossier = Path(tempfile.mkdtemp(prefix='appli-tir-video-'))
    subprocess.run(['node', str(RACINE / 'essais' / 'navigateur' / 'generer_video.mjs'), str(dossier)], check=True, capture_output=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '640x480', '-r', '10',
                    '-i', str(dossier / 'cible.gray'), '-pix_fmt', 'yuv420p', str(dossier / 'cible.y4m')], check=True)
    (dossier / 'cible.gray').unlink()
    verite = json.loads((dossier / 'verite.json').read_text())
    nav = lancer_camera(jeu, dossier / 'cible.y4m')
    try:
        s = Session(nav, permissions=['camera']); p = s.ouvrir()
        debut = time.time()
        p.tap('#btn-camera')
        p.wait_for_function("window.appliTir.etat.phase === 'cadrage'", timeout=10000)
        source = s.etat('({ type: e.source.type, largeur: e.source.largeur, hauteur: e.source.hauteur })')
        verifier(source == {'type': 'camera', 'largeur': 640, 'hauteur': 480}, f'source : {source}')
        verifier(p.evaluate("document.getElementById('video').hasAttribute('playsinline')"), 'attribut playsinline absent')
        p.wait_for_timeout(600)
        s.capture('F28_camera_cadrage')
        s.reference()
        verifier(time.time() - debut < 7, 'référence prise trop tard pour cet essai')
        s.attendre_impacts(4, delai=20000)
        p.wait_for_timeout(1500)
        impacts = s.etat('e.impacts')
        verifier(len(impacts) == 4, f'{len(impacts)} impacts comptés pour 4 tirs')
        ecarts = [math.hypot(i['x'] - v['x'], i['y'] - v['y']) for i, v in zip(impacts, verite['tirs'])]
        verifier(max(ecarts) <= 4, f'écarts de position (px) : {[round(e, 1) for e in ecarts]}')
        verifier(time.time() - debut < 23, 'essai trop lent : la vidéo a pu reboucler')
        p.tap('.onglets button[data-onglet="reglages"]')
        diag = dict(zip(p.eval_on_selector_all('#diagnostic dt', 'l => l.map(x => x.textContent)'), p.eval_on_selector_all('#diagnostic dd', 'l => l.map(x => x.textContent)')))
        verifier(diag['Source'] == 'caméra' and diag['Image reçue'] == '640 × 480 px', f'{diag}')
        p.tap('.onglets button[data-onglet="tir"]')
        preuve = s.capture('F28_camera_detection')
        verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
        p.tap('#btn-arreter'); p.wait_for_timeout(DELAI); p.tap('#btn-arreter')  # 4 tirs comptés : abandon à confirmer
        pistes = p.evaluate("document.getElementById('video').srcObject")
        verifier(pistes is None, 'la caméra doit être libérée à l\'arrêt')
        s.fermer()
        return (f'flux caméra 640×480 reçu par getUserMedia, 4 tirs sur 4, écart maximal {max(ecarts):.1f} px, '
                f'analyse {diag["Temps d\'analyse"]}, caméra libérée à l\'arrêt'), preuve
    finally:
        nav.close()
        for f in dossier.iterdir(): f.unlink()
        dossier.rmdir()


def camera_f45(jeu):
    nav = lancer_camera(jeu)
    try:
        s = Session(nav, permissions=['camera']); p = s.ouvrir()
        p.tap('#btn-camera'); p.wait_for_function("window.appliTir.etat.phase === 'cadrage'", timeout=10000)
        l, h = s.etat('e.source.largeur'), s.etat('e.source.hauteur')
        p.tap('#btn-echelle'); s.toucher_image(l / 2 - 100, h / 2); s.toucher_image(l / 2 + 100, h / 2); p.fill('#echelle-mm', '100'); p.tap('#echelle-valider')
        p.tap('#btn-centre'); s.toucher_image(l / 2, h / 2)
        avant = s.etat('({ mm: e.mmParPixel, centre: e.centreCible })')
        verifier(avant['mm'] and avant['centre'], f'préparation : {avant}')
        s.reference(); p.tap('#btn-principal'); p.wait_for_selector('#resultat:not([hidden])')
        quitter_fiche(p, '#btn-autre-cible')
        p.wait_for_function("window.appliTir.etat.phase === 'cadrage'")
        message = p.inner_text('#message')
        apres = s.etat('({ mm: e.mmParPixel, centre: e.centreCible, points: e.pointsEchelle.length })')
        verifier(apres == {'mm': None, 'centre': None, 'points': 0} and 'à refaire' in message, f'{apres} / « {message} »')
        verifier(p.inner_text('#btn-echelle') == 'Étalonner l\'échelle' and s.etat('e.source.type') == 'camera', 'boutons ou source inattendus')
        verifier(not s.erreurs, f'erreurs console : {s.erreurs}')
        preuve = s.capture('F45_camera_autre_cible'); s.fermer()
        return f'caméra {l}×{h} : échelle {avant["mm"]:.2f} mm/px et centre posés, puis « Changer de cible » : les deux sont effacés, message « {message} »', preuve
    finally:
        nav.close()


def camera_f52(jeu):
    nav = lancer_camera(jeu)
    try:
        s = Session(nav, permissions=['camera']); p = s.page
        if not LOCAL:  # la page-cadre est un outil d'essai, absente du site publié : l'essai la sert lui-même, l'appli dans le cadre reste celle en ligne
            p.route('**/essais/navigateur/cadre.html', lambda r: r.fulfill(path=str(RACINE / 'essais' / 'navigateur' / 'cadre.html'), content_type='text/html; charset=utf-8'))
        p.goto(BASE + 'essais/navigateur/cadre.html')
        cadre = p.frame_locator('#cadre-essai')
        cadre.locator('#btn-camera').wait_for()
        note = cadre.locator('#accueil-note').inner_text()
        verifier(cadre.locator('#accueil-note').is_visible() and 'bloque la caméra' in note, f'note d\'aperçu absente : {note}')
        cadre.locator('#btn-camera').tap(); cadre.locator('#bandeau:not([hidden])').wait_for()
        texte = cadre.locator('#bandeau-texte').inner_text()
        verifier('Accès à la caméra refusé' in texte and 'cadre qui bloque la caméra' in texte and 'adresse https' in texte, texte)
        cadre.locator('#btn-demo').tap(); cadre.locator('#btn-principal').wait_for()
        cadre.locator('#btn-principal').tap(); cadre.locator('#compteur').wait_for()
        verifier(not [e for e in s.erreurs if 'Permissions policy' not in e and 'camera' not in e.lower()], f'erreurs console : {s.erreurs}')
        preuve = s.capture('F52_cadre_bloquant'); s.fermer()
        return f'dans un cadre sans droit de caméra : « {texte} » ; la cible simulée y fonctionne', preuve
    finally:
        nav.close()


def camera_f63(jeu):
    nav = lancer_camera(jeu)
    try:
        s = Session(nav, '?tirs=0', permissions=['camera']); p = s.ouvrir(); s.demo(); s.reference()
        for x, y in ((200, 200), (230, 215), (250, 260), (270, 240)):
            p.tap('#btn-ajouter'); s.toucher_image(x, y)
        s.ouvrir('?tirs=0')
        verifier(p.is_visible('#reprise') and '4 tirs' in p.inner_text('#reprise-texte'), 'préparation : la reprise devrait être proposée')
        p.tap('#btn-camera'); p.wait_for_function("window.appliTir.etat.phase === 'cadrage'", timeout=10000)
        message = p.inner_text('#message')
        series = series_stockees(p)
        verifier(len(series) == 1 and len(series[0]['impacts']) == 4 and series[0]['notes'] == 'Série interrompue, rangée automatiquement.', f'séries : {[(len(x["impacts"]), x.get("notes")) for x in series]}')
        verifier('rangée dans l\'onglet Séries' in message and p.evaluate("localStorage.getItem('appli-tir.brouillon.v1')") is None and s.etat('e.source.type') == 'camera', f'« {message} », source {s.etat("e.source.type")}')
        verifier(not p.is_visible('#bandeau') and not s.erreurs, f'alerte ou erreurs : {s.erreurs}')
        preuve = s.capture('F63_camera_serie_rangee'); s.fermer()
        return f'série de 4 tirs à reprendre, puis « Ouvrir la caméra » : la caméra s\'ouvre, « {message} », 4 tirs retrouvés dans Séries', preuve
    finally:
        nav.close()


ESSAIS_CAMERA = [
    ('F28', 'Caméra en direct (flux vidéo d\'essai présenté comme caméra)', 'La caméra s\'ouvre par getUserMedia, l\'image arrive, les tirs filmés sont comptés au bon endroit', camera_f28),
    ('F45', 'Changer de cible avec la caméra', 'L\'échelle et le centre de l\'ancienne cible sont effacés, et l\'appli le dit', camera_f45),
    ('F52', 'Appli affichée dans un cadre qui bloque la caméra', 'L\'appli explique qu\'il faut l\'ouvrir à son adresse https ; la cible simulée reste utilisable', camera_f52),
    ('F63', 'Série à reprendre, puis caméra', 'La série interrompue est rangée dans les séries quand la caméra s\'ouvre', camera_f63),
]


def film(jeu):
    """Enregistre en vidéo une série complète sur la cible simulée, comme preuve visible."""
    dossier = RACINE / 'essais' / 'captures'
    nav = jeu.chromium.launch()
    ctx = nav.new_context(**IPHONE, record_video_dir=str(dossier), record_video_size={'width': 390, 'height': 844})
    p = ctx.new_page()
    p.goto(BASE + 'index.html?tirs=6&intervalle=1500&graine=3'); p.wait_for_timeout(1200)
    s = Session.__new__(Session); s.ctx = ctx; s.page = p; s.erreurs = []
    s.demo(); p.wait_for_timeout(900)
    p.tap('#btn-echelle'); p.wait_for_timeout(500); s.toucher_image(140, 240); p.wait_for_timeout(500); s.toucher_image(340, 240); p.wait_for_timeout(500)
    p.fill('#echelle-mm', '100'); p.wait_for_timeout(400); p.tap('#echelle-valider'); p.wait_for_timeout(700)
    p.tap('#btn-centre'); p.wait_for_timeout(400); s.toucher_image(240, 240); p.wait_for_timeout(700)
    s.reference(); s.attendre_impacts(6); p.wait_for_timeout(1500)
    p.tap('#bande li:nth-child(2) button'); p.wait_for_timeout(1200)   # choisir le tir n° 2
    p.tap('#btn-annuler'); p.wait_for_timeout(1800)                    # le retirer
    p.tap('#btn-principal'); p.wait_for_timeout(1800)
    p.mouse.wheel(0, 500); p.wait_for_timeout(1800)
    p.tap('#btn-enregistrer'); p.wait_for_timeout(1500)
    chemin = p.video.path()
    ctx.close(); nav.close()
    sortie = dossier / 'serie-complete.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', chemin, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '26', str(sortie)], check=True)
    Path(chemin).unlink()
    return 'essais/captures/serie-complete.mp4'


def main():
    seulement = [a for a in sys.argv[1:] if re.fullmatch(r'F\d\d', a)]
    with sync_playwright() as jeu:
        nav = jeu.chromium.launch()
        version = None
        for f in ESSAIS:
            ident, fonction, attendu = f.meta
            if seulement and ident not in seulement: continue
            debut = time.time()
            try:
                obtenu, preuve = f(nav)
                statut = 'réussi'
            except Exception as e:  # un essai qui casse ne doit pas arrêter les autres
                obtenu, preuve, statut = (str(e) if isinstance(e, Echec) else ''.join(traceback.format_exception_only(type(e), e)).strip()[:600]), None, 'échoué'
            resultats.append(dict(id=ident, fonction=fonction, attendu=attendu, obtenu=obtenu, statut=statut, preuve=preuve, duree_s=round(time.time() - debut, 1)))
            print(f'{ident} {statut.upper():8} {fonction} — {obtenu}', flush=True)
        nav.close()
        for ident, fonction, attendu, f in ESSAIS_CAMERA:
            if seulement and ident not in seulement: continue
            debut = time.time()
            try:
                obtenu, preuve = f(jeu); statut = 'réussi'
            except Exception as e:
                obtenu, preuve, statut = (str(e) if isinstance(e, Echec) else ''.join(traceback.format_exception_only(type(e), e)).strip()[:600]), None, 'échoué'
            resultats.append(dict(id=ident, fonction=fonction, attendu=attendu, obtenu=obtenu, statut=statut, preuve=preuve, duree_s=round(time.time() - debut, 1)))
            print(f'{ident} {statut.upper():8} {fonction} — {obtenu}', flush=True)
        resultats.sort(key=lambda r: r['id'])
        video = None
        if '--film' in sys.argv:
            video = film(jeu); print('film :', video)
    reussis = sum(1 for r in resultats if r['statut'] == 'réussi')
    rapport = dict(version=VERSION, adresse=BASE, date=time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), navigateur='Chromium (Playwright), format iPhone 390×844, écran tactile',
                   total=len(resultats), reussis=reussis, echoues=len(resultats) - reussis, film=video, essais=resultats)
    if not seulement:
        (RACINE / 'essais' / f'rapport-{VERSION}{"-" + SUFFIXE if SUFFIXE else ""}.json').write_text(json.dumps(rapport, ensure_ascii=False, indent=1))
    print(f'\n{reussis} essais réussis sur {len(resultats)}')
    sys.exit(0 if reussis == len(resultats) else 1)


if __name__ == '__main__':
    main()
