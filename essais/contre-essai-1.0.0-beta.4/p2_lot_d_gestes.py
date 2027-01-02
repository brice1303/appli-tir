# SECOND PASSAGE. Même script qu'au premier passage ; changements voulus par l'équipe pris en compte : message du trou désigné
# (« plus grand que les autres » ou « sans certitude », « hors de cette vue »), saisie invalide signalée, alerte de taille qui cite le choix,
# disposition finale (21 h 14) : la photo, les trois outils (« Voir toute la cible », « Tourner », « Annuler »), puis le champ « Coups tirés »,
# son message et le bouton du doublé, ensemble. Contrôles ajoutés : D49 à D56.
# Lot D, gestes : champ « Coups tirés sur cette cible », doublé le plus probable, « Annuler le dernier geste »
# (doublé et quart de tour), alerte de taille des trous. Photos de SYNTHÈSE de ma fabrication, vérité connue.
import itertools, traceback
from p2_outils import *
L = 'D'
V = json.load(open(DOSSIER + 'verite_photos.json'))
LIRE = """() => { const t = (s) => { const el = document.querySelector(s); return el && !el.hidden ? el.innerText.replace(/\\s+/g, ' ').trim() : null; };
  const r = document.querySelector('#photo-repere');
  return { resume: t('#photo-resume'), ecart: t('#photo-ecart'), alerte_ecart: document.querySelector('#photo-ecart').classList.contains('alerte'), double: t('#btn-photo-double'), taille: t('#photo-taille'), valider: t('#btn-photo-valider'),
    annuler_actif: document.querySelector('#btn-photo-annuler').getAttribute('aria-disabled') !== 'true', repere: r ? [parseFloat(r.style.left), parseFloat(r.style.top)] : null,
    marques: document.querySelectorAll('#photo-marques .marque').length, marques_double: document.querySelectorAll('#photo-marques .marque.double').length }; }"""


def lire(s):
    e, p = s.page.evaluate(LIRE), s.photo()
    if e['repere']: e['repere_mm'] = [(e['repere'][0] - 50) / 50 * p['vue']['demi'], (e['repere'][1] - 50) / 50 * p['vue']['demi']]
    e['impacts'] = p['impacts']; e['quarts'] = p['quarts']; e['candidats'] = len(p['candidats'])
    return e


def coups(s, v):
    s.page.fill('#photo-coups', str(v)); s.page.wait_for_timeout(120); return lire(s)


def memes(a, b, tol=1e-6):
    return len(a) == len(b) and all(abs(x['xMm'] - y['xMm']) < tol and abs(x['yMm'] - y['yMm']) < tol and x['origine'] == y['origine'] and x['doute'] == y['doute'] for x, y in zip(a, b))


def quart(pts, n=1):
    for _ in range(n): pts = [dict(m, xMm=-m['yMm'], yMm=m['xMm']) for m in pts]
    return pts


def ecart_au_double(impacts, g, cal, tours=0):
    """Écart des deux impacts posés sur le doublé g aux deux vraies balles (meilleur appariement)."""
    balles = [dict(x=b['x'], y=b['y']) for b in g['balles']]
    for _ in range(tours): balles = [dict(x=-b['y'], y=b['x']) for b in balles]
    pres = [m for m in impacts if min(math.hypot(m['xMm'] - b['x'], m['yMm'] - b['y']) for b in balles) <= cal]
    if len(pres) != 2: return None, len(pres)
    return min(max(math.hypot(m['xMm'] - b['x'], m['yMm'] - b['y']) for m, b in zip(perm, balles)) for perm in itertools.permutations(pres)), 2


class Image:
    """Copie de l'image affichée, gardée dans la page. Lue sur une copie, pour ne pas toucher à la toile de l'appli.
    Deux images sont dites pareilles si elles ne diffèrent que du bruit de dessin du navigateur : mesuré à part,
    le même écran redessiné deux fois diffère de 1 niveau sur une vingtaine d'octets parmi 2,56 millions."""
    n = 0
    def __init__(self, s):
        Image.n += 1; self.s, self.nom = s, f"__img{Image.n}"
        s.page.evaluate("(nom) => { const c = document.querySelector('#photo-toile'), k = document.createElement('canvas'); k.width = c.width; k.height = c.height; const x = k.getContext('2d', { willReadFrequently: true }); x.drawImage(c, 0, 0); window[nom] = x.getImageData(0, 0, k.width, k.height).data; }", self.nom)
    def diff(self, autre):
        return self.s.page.evaluate("([a, b]) => { const A = window[a], B = window[b]; let max = 0, n = 0; for (let i = 0; i < A.length; i++) { const d = Math.abs(A[i] - B[i]); if (d) n++; if (d > max) max = d; } return [max, n]; }", [self.nom, autre.nom])
    def __eq__(self, autre): d = self.diff(autre); return d[0] <= 2 and d[1] < 500
    def __ne__(self, autre): return not self.__eq__(autre)


def image(s): return Image(s)


try:
    with sync_playwright() as pw:
        s = S(pw); p = s.ouvrir(); s.choisir('c50')

        # --- Le champ « Coups tirés » sur une cible à un doublé discret (20 %) : 10 impacts vus pour 11 balles ---
        nom = 'un_double_20_5.6_noir_propre'; v = V[nom]; g = v['groupes'][0]; cal = v['calibre']
        s.donner(PHOTOS + nom + '.png'); e0 = lire(s)
        champ = p.evaluate("() => { const c = document.querySelector('#photo-coups'); return { etiquette: document.querySelector('label[for=photo-coups]').innerText, aide: document.querySelector('#' + c.getAttribute('aria-describedby').split(' ')[0]).innerText, clavier: c.getAttribute('inputmode'), valeur: c.value }; }")
        note(L, 'D20 champ « Coups tirés sur cette cible » : étiquette, mention « facultatif », phrase d\'aide, clavier de chiffres, vide au départ', champ == {'etiquette': 'Coups tirés sur cette cible (facultatif)', 'aide': 'Si tu l\'indiques, je te dis s\'il manque un impact ou s\'il y en a de trop.', 'clavier': 'numeric', 'valeur': ''} and e0['ecart'] is None and e0['double'] is None, str(champ))
        n0 = len(e0['impacts'])
        e = coups(s, n0)
        note(L, 'D21 autant de coups que d\'impacts : « Le compte y est »', e['ecart'] == f"Le compte y est : {n0} coups, {n0} impacts." and not e['alerte_ecart'] and e['double'] is None and e['repere'] is None, e['ecart'])
        e = coups(s, n0 - 2)
        note(L, 'D22 moins de coups que d\'impacts : l\'écran dit combien sont en trop et quoi faire', e['ecart'] == f"Tu annonces {n0 - 2} coups, je compte {n0} impacts : 2 de trop. Retire les ronds qui ne sont pas des trous." and e['alerte_ecart'] and e['double'] is None and e['repere'] is None, e['ecart'])
        e = coups(s, n0 + 1); d_rep = math.hypot(e['repere_mm'][0] - g['centre'][0], e['repere_mm'][1] - g['centre'][1]) if e['repere'] else None
        debut23 = f"Tu annonces {n0 + 1} coups, je compte {n0} impacts : il en manque 1. Le trou entouré en vert est "
        ok = e['ecart'] in (debut23 + 'plus grand que les autres : deux balles y sont peut-être passées.', debut23 + "un peu plus grand que les autres, sans certitude : regarde-le avant d'y ajouter une balle.") and e['double'] == 'Ajouter le doublé le plus probable' and d_rep is not None and d_rep < cal / 2
        note(L, 'D23 un coup de plus que d\'impacts : message, cercle vert sur le vrai doublé, bouton « Ajouter le doublé le plus probable »', ok, f"{e['ecart']} ; cercle à {d_rep if d_rep is None else round(d_rep, 2)} mm du centre du vrai doublé")
        s.cap('D_coup_de_plus_cercle_vert')
        couleur = p.evaluate("() => { const r = document.querySelector('#photo-repere'), c = getComputedStyle(r); return [c.borderTopColor, c.borderTopWidth, c.borderTopStyle, r.getBoundingClientRect().width]; }")
        note(L, 'D23b constat : aspect du cercle', 'info', f"bordure {couleur[0]}, {couleur[1]}, {couleur[2]}, {couleur[3]:.0f} px de large à l'écran")
        avant = e['impacts']
        p.tap('#btn-photo-double'); p.wait_for_timeout(150); e = lire(s); ec, nb = ecart_au_double(e['impacts'], g, cal)
        ok = len(e['impacts']) == n0 + 1 and e['ecart'] == f"Le compte y est : {n0 + 1} coups, {n0 + 1} impacts." and e['double'] is None and e['repere'] is None and nb == 2 and ec <= 0.3 * cal and e['marques_double'] == 1 and e['valider'] == f"Valider {n0 + 1} impacts" and e['annuler_actif']
        note(L, 'D24 « Ajouter le doublé le plus probable » : un impact de plus, deux impacts sur le vrai doublé à moins de 0,3 calibre des vraies balles, « Le compte y est »', ok, f"{len(e['impacts'])} impacts ; {nb} sur le doublé, écart au plus {ec if ec is None else round(ec, 2)} mm ; « {e['ecart']} » ; « {e['resume']} »")
        deux = [m for m in e['impacts'] if math.hypot(m['xMm'] - g['centre'][0], m['yMm'] - g['centre'][1]) <= cal]
        note(L, 'D25 les deux impacts du doublé ajouté sont marqués « à vérifier »', all(m['doute'] for m in deux) and sorted(m['origine'] for m in deux) == ['detecte', 'double'], str([(m['origine'], m['doute']) for m in deux]))
        s.cap('D_double_ajoute')
        p.tap('#btn-photo-annuler'); p.wait_for_timeout(150); e = lire(s)
        ok = memes(e['impacts'], avant) and e['double'] == 'Ajouter le doublé le plus probable' and e['repere'] is not None and not e['annuler_actif'] and 'il en manque 1' in e['ecart']
        note(L, 'D26 « Annuler le dernier geste » défait le doublé : mêmes impacts qu\'avant, au même endroit, le cercle et le bouton reviennent', ok, f"{len(e['impacts'])} impacts, identiques : {memes(e['impacts'], avant)} ; « {e['ecart'][:60]} »")
        # trois coups de plus pour un seul trou désigné
        e = coups(s, n0 + 3); nc = e['candidats']; p.tap('#btn-photo-double'); p.wait_for_timeout(150); e2 = lire(s)
        note(L, 'D27 constat : trois coups de plus annoncés sur cette cible', 'info', f"{nc} trou(x) désigné(s) possible(s) au départ ; après un doublé ajouté : « {e2['ecart']} » ; bouton : {e2['double']}")
        p.tap('#btn-photo-annuler'); p.wait_for_timeout(100)
        # saisies sans valeur
        vus = {}
        for x in ['abc', '0', '-3', '1,5', '12 ', ' 7']:
            e = coups(s, x); vus[x] = (e['ecart'], p.input_value('#photo-coups'))
        err = {}
        for x in ['abc', '0', '-3', '1,5', '']:
            p.fill('#photo-coups', x); p.wait_for_timeout(100); err[x] = p.evaluate("() => { const m = document.querySelector('#photo-coups-erreur'), c = document.querySelector('#photo-coups'); return [m.hidden ? null : m.innerText, c.getAttribute('aria-invalid'), (c.getAttribute('aria-describedby') || '').includes('photo-coups-erreur')]; }")
        note(L, 'D28 P2 : une saisie qui n\'est pas un nombre de coups (lettres, 0, négatif, décimal) est signalée, avec ce qu\'il faut écrire ; le champ vide ne l\'est pas', all(err[x] == ['Indique un nombre de coups, de 1 à 999, en chiffres.', 'true', True] for x in ['abc', '0', '-3', '1,5']) and err[''][:2] == [None, None], f"{err} ; « 12 » suivi d'une espace et « 7 » précédé d'une espace sont lus : {vus['12 '][0] is not None and vus[' 7'][0] is not None}")
        p.fill('#photo-coups', ''); p.focus('#photo-coups'); p.keyboard.type('1234'); p.wait_for_timeout(100)
        note(L, 'D29 champ limité à trois chiffres à la frappe', p.input_value('#photo-coups') == '123', p.input_value('#photo-coups'))
        # retirer un impact quand le compte y est
        e = coups(s, n0); m = e['impacts'][3]; s.toucher_mm(m['xMm'], m['yMm']); e = lire(s)
        note(L, 'D30 le message suit les retouches : un rond retiré, « il en manque 1 »', len(e['impacts']) == n0 - 1 and 'il en manque 1' in (e['ecart'] or ''), e['ecart'])
        p.tap('#btn-photo-annuler'); p.wait_for_timeout(100)

        # --- Quart de tour et « Annuler » ---
        coups(s, ''); e0 = lire(s); h0 = image(s)
        p.tap('#btn-photo-tourner'); p.wait_for_timeout(250); e1 = lire(s); h1 = image(s)
        note(L, 'D31 quart de tour : les impacts tournent avec l\'image (x, y) -> (-y, x)', e1['quarts'] == 1 and memes(e1['impacts'], quart(e0['impacts'])) and h1 != h0 and e1['annuler_actif'], f"quarts {e1['quarts']}")
        p.tap('#btn-photo-annuler'); p.wait_for_timeout(250); e2 = lire(s); h2 = image(s)
        note(L, 'D32 « Annuler le dernier geste » défait un quart de tour seul : image et impacts reviennent', e2['quarts'] == 0 and memes(e2['impacts'], e0['impacts']) and h2 == h0 and not e2['annuler_actif'], f"quarts {e2['quarts']} ; écart d'image avec le départ : {h2.diff(h0)[0]} niveau(x) sur {h2.diff(h0)[1]} octets parmi 2 560 000 ; après le quart de tour : {h1.diff(h0)[1]} octets")
        for _ in range(3): p.tap('#btn-photo-tourner'); p.wait_for_timeout(200)
        e3 = lire(s)
        for _ in range(3): p.tap('#btn-photo-annuler'); p.wait_for_timeout(200)
        e4 = lire(s)
        note(L, 'D33 trois quarts de tour puis trois « Annuler » : retour exact au départ', e3['quarts'] == 3 and memes(e3['impacts'], quart(e0['impacts'], 3)) and e4['quarts'] == 0 and memes(e4['impacts'], e0['impacts']) and image(s) == h0, f"quarts {e3['quarts']} puis {e4['quarts']}")
        # cercle et doublé après un quart de tour
        p.tap('#btn-photo-tourner'); p.wait_for_timeout(200); e = coups(s, n0 + 1); c = [-g['centre'][1], g['centre'][0]]
        d_rep = math.hypot(e['repere_mm'][0] - c[0], e['repere_mm'][1] - c[1]) if e['repere'] else None
        p.tap('#btn-photo-double'); p.wait_for_timeout(150); e5 = lire(s); ec, nb = ecart_au_double(e5['impacts'], g, cal, tours=1)
        note(L, 'D34 après un quart de tour : le cercle vert est sur le doublé tourné, et le doublé ajouté tombe sur les vraies balles', d_rep is not None and d_rep < cal / 2 and nb == 2 and ec <= 0.3 * cal, f"cercle à {d_rep if d_rep is None else round(d_rep, 2)} mm ; doublé : {nb} impacts, écart au plus {ec if ec is None else round(ec, 2)} mm")
        p.tap('#btn-photo-tourner'); p.wait_for_timeout(200); e6 = lire(s); ec2, nb2 = ecart_au_double(e6['impacts'], g, cal, tours=2)
        p.tap('#btn-photo-annuler'); p.wait_for_timeout(200); p.tap('#btn-photo-annuler'); p.wait_for_timeout(200); p.tap('#btn-photo-annuler'); p.wait_for_timeout(200); e7 = lire(s)
        note(L, 'D35 quart de tour, doublé, quart de tour, puis trois « Annuler » : retour exact au départ', nb2 == 2 and ec2 <= 0.3 * cal and e7['quarts'] == 0 and memes(e7['impacts'], e0['impacts']) and image(s) == h0 and not e7['annuler_actif'], f"après le 2e quart : écart {ec2 if ec2 is None else round(ec2, 2)} mm ; à la fin : quarts {e7['quarts']}, impacts identiques {memes(e7['impacts'], e0['impacts'])}")
        # doublé ajouté, puis l'impact déplacé retiré à la main, puis deux « Annuler »
        e = coups(s, n0 + 1); p.tap('#btn-photo-double'); p.wait_for_timeout(150); e = lire(s); m = next(m for m in e['impacts'] if m['origine'] == 'detecte' and math.hypot(m['xMm'] - g['centre'][0], m['yMm'] - g['centre'][1]) <= cal)
        s.toucher_mm(m['xMm'], m['yMm']); e8 = lire(s); p.tap('#btn-photo-annuler'); p.wait_for_timeout(120); p.tap('#btn-photo-annuler'); p.wait_for_timeout(120); e9 = lire(s)
        note(L, 'D36 doublé ajouté, un de ses deux ronds retiré, puis deux « Annuler » : retour exact au départ', len(e8['impacts']) == n0 and memes(e9['impacts'], e0['impacts']), f"{len(e8['impacts'])} impacts après le retrait ; identiques à la fin : {memes(e9['impacts'], e0['impacts'])}")
        note(L, 'D37 console sur ces gestes', not s.logs, str(s.logs[:3]))

        # --- Valider avec un doublé ajouté : la série, le compte annoncé ---
        e = coups(s, n0 + 1); p.tap('#btn-photo-double'); p.wait_for_timeout(150); e = lire(s); s.valider_photo(); r = s.resultat()
        gr, (sc, mo) = groupement(e['impacts']), score(e['impacts'], modele('c50'), 0)
        bd = s.base_de_donnees()['magasins']; serie = bd['series'][-1]; orig = sorted(m['origine'] for m in bd['impacts'] if m['serie_id'] == serie['id'])
        ok = nombre(r['impacts']) == n0 + 1 and r['coups'] == f"{n0 + 1} coups annoncés, {n0 + 1} impacts retenus." and abs(nombre(r['groupement']) - gr) < 0.51 and nombre(r['score']) == sc and orig.count('double') == 1 and serie['coups_annonces'] == n0 + 1
        note(L, 'D38 série validée avec le doublé : impacts, groupement et score égaux à mon recalcul, « 11 coups annoncés, 11 impacts retenus »', ok, f"{r['impacts']} impacts, {r['groupement']} (mon calcul {gr:.1f}), {r['score']} (mon calcul {sc}) ; « {r['coups']} » ; origines gardées : {dict((o, orig.count(o)) for o in set(orig))}")

        # --- Trois doublés discrets : trois coups de plus ---
        for nom in ('trois_discrets_5.6_noir', 'trois_discrets_9_noir'):
            v = V[nom]; cal = v['calibre']; s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + nom + '.png'); p.select_option('#photo-calibre', f"{cal:g}"); p.wait_for_timeout(250); e = lire(s); n0 = len(e['impacts'])
            e = coups(s, v['balles']); designes = []
            for k in range(v['balles'] - n0):
                e = lire(s)
                if not e['double']: break
                designes.append(next((i for i, gg in enumerate(v['groupes']) if math.hypot(e['repere_mm'][0] - gg['centre'][0], e['repere_mm'][1] - gg['centre'][1]) < cal), None) if e['repere'] else 'hors de la vue')
                p.tap('#btn-photo-double'); p.wait_for_timeout(150)
            e = lire(s); ecs = [ecart_au_double(e['impacts'], gg, cal) for gg in v['groupes'][:3]]
            ok = sorted(d for d in designes if isinstance(d, int)) == [0, 1, 2] and e['ecart'] == f"Le compte y est : {v['balles']} coups, {v['balles']} impacts." and all(nb == 2 and ec <= 0.3 * cal for ec, nb in ecs)
            note(L, f"D39 {nom} : trois coups de plus annoncés, les trois trous désignés tour à tour sont les trois doublés, impacts posés à moins de 0,3 calibre", ok, f"{n0} impacts vus pour {v['balles']} balles ; trous désignés (0 à 2 = doublés) : {designes} ; écarts : {[(round(ec, 2) if ec is not None else None, nb) for ec, nb in ecs]} ; « {e['ecart']} »")
            p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')

        # --- Aucun doublé sur la cible : que dit l'appli si on annonce un coup de plus ? ---
        faux = []
        for nom in ('ronds_5.6_noir', 'ronds_5.6_clair', 'ronds_9_noir', 'ronds_9_clair'):
            v = V[nom]; s.donner(PHOTOS + nom + '.png')
            for mode in ('inconnue', 'indiquee'):
                if mode == 'indiquee': p.select_option('#photo-calibre', f"{v['calibre']:g}"); p.wait_for_timeout(250)
                e = coups(s, 11); faux.append((nom, mode, len(e['impacts']), e['candidats'], 'cercle sur un trou rond' if e['double'] else 'aucun trou désigné', (e['ecart'] or '')[57:]))
            p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        designes = [f for f in faux if f[3] > 0]
        note(L, 'D40 constat : dix trous ronds seuls, onze coups annoncés (le onzième est hors du carton)', 'info', f"un trou rond est désigné comme doublé probable dans {len(designes)} cas sur {len(faux)} : {[(f[0], f[1], f[3]) for f in designes]} ; sinon : « {next((f[5] for f in faux if f[3] == 0), '')} »")

        # --- Doublé sur le clair, vue de près : le cercle vert se voit-il ? ---
        nom = 'un_double_20_5.6_clair_propre'; v = V[nom]; g = v['groupes'][0]; s.donner(PHOTOS + nom + '.png'); e = lire(s); n0 = len(e['impacts']); e = coups(s, n0 + 1); demi = s.photo()['vue']['demi']
        hors = abs(g['centre'][0]) > demi or abs(g['centre'][1]) > demi
        note(L, 'D41 doublé hors de la vue de près (trou sur le clair) : le cercle est visible, ou l\'écran dit d\'ouvrir la vue large', (e['repere'] is not None) or ('Un trou hors de cette vue (touche « Voir toute la cible » pour le voir entouré en vert)' in (e['ecart'] or '')), f"doublé à ({g['centre'][0]:.0f} ; {g['centre'][1]:.0f}) mm, vue de près : ±{demi:.0f} mm, donc hors de la vue : {hors} ; cercle affiché : {e['repere'] is not None} ; message : « {e['ecart']} » ; résumé : « {e['resume']} »")
        s.cap('D_cercle_hors_de_la_vue')
        p.tap('#btn-photo-double'); p.wait_for_timeout(150); e2 = lire(s)
        note(L, 'D41b constat : dans cette vue, « Ajouter le doublé le plus probable » pose un impact qu\'on ne voit pas', 'info', f"{len(e2['impacts'])} impacts, {e2['marques']} ronds visibles ; « {e2['resume']} »")
        p.tap('#btn-photo-vue'); p.wait_for_timeout(200); p.tap('#btn-photo-annuler'); p.wait_for_timeout(150); e3 = lire(s); d_rep = math.hypot(e3['repere_mm'][0] - g['centre'][0], e3['repere_mm'][1] - g['centre'][1]) if e3['repere'] else None
        note(L, 'D42 en vue large, le cercle vert est affiché sur le vrai doublé', d_rep is not None and d_rep < v['calibre'] / 2, f"cercle à {d_rep if d_rep is None else round(d_rep, 2)} mm")
        p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')

        # --- Alerte de taille : la taille indiquée ne colle pas aux trous mesurés ---
        table = {}
        for nom in ('ronds_5.6_noir', 'ronds_9_noir'):
            v = V[nom]; s.donner(PHOTOS + nom + '.png'); options = p.evaluate("() => [...document.querySelectorAll('#photo-calibre option')].map((o) => [o.value, o.innerText])")
            for val, texte in options:
                p.select_option('#photo-calibre', val); p.wait_for_timeout(250); e = lire(s); table[(nom, texte)] = (len(e['impacts']), e['taille'])
            p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        for nom, vrai in (('ronds_5.6_noir', 5.6), ('ronds_9_noir', 9.0)):
            print(f"  {nom} (vrais trous de {vrai:g} mm, 10 trous) :")
            for (n2, texte), (nb, al) in table.items():
                if n2 == nom: print(f"     taille choisie « {texte} » : {nb} impacts proposés ; alerte : {al}")
        a1 = table[('ronds_9_noir', '.22 LR (5,6 mm)')]; a2 = table[('ronds_5.6_noir', '9 mm')]; b1 = table[('ronds_9_noir', '9 mm')]; b2 = table[('ronds_5.6_noir', '.22 LR (5,6 mm)')]; z1 = table[('ronds_9_noir', 'Je ne sais pas : estime-la')]
        note(L, 'D43 trous de 9 mm, taille indiquée 5,6 mm (écart de 61 %) : l\'écran le signale et dit quoi faire', a1[1] is not None and 'Vérifie la taille des trous' in a1[1], f"{a1[0]} impacts proposés pour 10 trous ; « {a1[1]} »")
        note(L, 'D44 trous de 5,6 mm, taille indiquée 9 mm (écart de 61 %) : l\'écran le signale', a2[1] is not None, f"{a2[0]} impacts proposés pour 10 trous ; alerte : {a2[1]}")
        note(L, 'D45 taille juste, ou « Je ne sais pas » : pas d\'alerte', b1[1] is None and b2[1] is None and z1[1] is None, f"9 mm sur 9 mm : {b1} ; 5,6 sur 5,6 : {b2} ; je ne sais pas : {z1}")
        a3 = table[('ronds_9_noir', '6,5 mm')]
        note(L, 'D46 le message d\'alerte cite la taille telle que le tireur l\'a choisie', a3[1] is not None and '« 6,5 mm »' in a3[1], f"taille choisie « 6,5 mm » sur des trous de 9 mm : « {a3[1]} »")
        s.donner(PHOTOS + 'ronds_9_noir.png'); p.select_option('#photo-calibre', '5.6'); p.wait_for_timeout(250); s.cap('D_alerte_taille', pleine=True)
        p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        # Cible de 5,6 mm à cinq doublés, analysée avec « 9 mm » : que devient le compte ?
        nom = 'doubles_5.6_noir_1'; v = V[nom]; s.donner(PHOTOS + nom + '.png'); p.select_option('#photo-calibre', '5.6'); p.wait_for_timeout(250); a = lire(s); p.select_option('#photo-calibre', '9'); p.wait_for_timeout(250); b = lire(s)
        note(L, 'D48 constat : cible de 5,6 mm (15 balles, dont 5 doublés) analysée avec la taille « 9 mm »', 'info', f"taille 5,6 : {len(a['impacts'])} impacts ; taille 9 : {len(b['impacts'])} impacts, alerte de taille : {b['taille']} ; les doublés nets (50 % et 80 %) ne sont plus comptés pour deux et rien ne le signale")
        p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        # --- P2 : accord du nombre, invitation à indiquer la taille, disposition de l'écran, amas en triangle ---
        s.donner(PHOTOS + 'ronds_9_noir.png')
        for _ in range(len(s.photo()['impacts'])):
            q = s.photo()['impacts'][0]; s.toucher_mm(q['xMm'], q['yMm'])
        e = coups(s, 1)
        note(L, 'D49 P2 (défaut m11) : « 1 coup » au singulier', (e['ecart'] or '').startswith('Tu annonces 1 coup, je compte 0 impact : il en manque 1.'), e['ecart'])
        note(L, 'D49b constat : tous les ronds retirés, un coup annoncé : ce que dit l\'écran', 'info', f"« {(e['ecart'] or '')[57:]} » ; bouton du doublé : {e['double']} (au premier passage, l'écran désignait encore un trou)")
        p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        nom = 'un_double_20_5.6_noir_propre'; s.donner(PHOTOS + nom + '.png'); a = lire(s); e = coups(s, len(a['impacts']) + 1); p.tap('#btn-photo-double'); p.wait_for_timeout(150); b = lire(s)
        note(L, 'D50 P2 : après un doublé ajouté, le résumé n\'invite plus à changer la taille des trous (ce qui effacerait le doublé)', 'Indique la taille des trous' not in b['resume'] and 'Les 2 ronds en pointillés sont à vérifier.' in b['resume'], b['resume'])
        p.tap('#btn-photo-annuler'); p.wait_for_timeout(120)
        g = p.evaluate("""() => { const r = (s) => { const el = document.querySelector(s), b = el.getBoundingClientRect(); return [Math.round(b.top + window.scrollY), Math.round(b.bottom + window.scrollY)]; };
          const ordre = ['#photo-vue', '#btn-photo-vue', '#btn-photo-tourner', '#btn-photo-annuler', '#photo-coups', '#photo-ecart', '#btn-photo-double', '#photo-calibre', '#btn-photo-valider'];
          const nom = (s) => { const b = document.querySelector(s); return [b.innerText.trim(), b.getAttribute('aria-label')]; };
          return { haut: ordre.map((s) => r(s)[0]), photo: r('#photo-vue'), bouton: r('#btn-photo-double'), champ: [r('label[for=photo-coups]')[0], r('#photo-coups')[1]], outils: ['#btn-photo-vue', '#btn-photo-tourner', '#btn-photo-annuler'].map(nom),
                   outils_haut: ['#btn-photo-vue', '#btn-photo-tourner', '#btn-photo-annuler'].map((s) => r(s)), barre: Math.round(document.querySelector('nav.onglets').getBoundingClientRect().height), ecran: window.innerHeight }; }""")
        ordre_ok = g['haut'] == sorted(g['haut']); visible = g['ecran'] - g['barre']; bloc = g['bouton'][1] - g['champ'][0]; tout = g['bouton'][1] - g['photo'][0]
        note(L, 'D51 P2 : sous la photo, dans l\'ordre : les trois outils, le champ « Coups tirés », son message, le bouton du doublé', ordre_ok, f"du haut vers le bas : photo, voir, tourner, annuler, coups tirés, message, bouton du doublé, taille, valider : {g['haut']}")
        note(L, 'D52 P2 : à 390 x 844, le champ « Coups tirés », son message et le bouton « Ajouter le doublé le plus probable » tiennent ensemble à l\'écran', bloc <= visible, f"de l'étiquette du champ au bas du bouton : {bloc} px pour {visible} px visibles (écran de {g['ecran']} px moins la barre d'onglets de {g['barre']} px)")
        note(L, 'D52b constat : la photo entière et le bouton du doublé', 'info', f"du haut de la photo au bas du bouton : {tout} px pour {visible} px visibles ; du bas de la photo au bas du bouton : {g['bouton'][1] - g['photo'][1]} px (573 px au premier passage). Le cercle vert et le bouton sont ensemble à l'écran si le trou désigné est à moins de {visible - (g['bouton'][1] - g['photo'][1])} px du bas de la photo, haute de {g['photo'][1] - g['photo'][0]} px")
        note(L, 'D56 P2 : libellés courts des outils, nom complet pour les lecteurs d\'écran', g['outils'] == [['Voir toute la cible', None], ['Tourner', 'Tourner la photo d\'un quart de tour'], ['Annuler', 'Annuler le dernier geste']], f"{g['outils']} ; hauts et bas des trois outils : {g['outils_haut']}")
        s.cap('D_disposition_un_coup_de_plus')
        p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        suites = {}
        for nom in ('amas_5.6_noir', 'amas_9_noir'):
            v = V[nom]; s.donner(PHOTOS + nom + '.png'); e = lire(s); depart = len(e['impacts']); e = coups(s, v['balles']); pas = []
            while lire(s)['double']:
                m = lire(s)['ecart']; pas.append('sans certitude' if 'sans certitude' in m else 'affirmé'); p.tap('#btn-photo-double'); p.wait_for_timeout(150)
            fin = lire(s); p.select_option('#photo-calibre', f"{v['calibre']:g}"); p.wait_for_timeout(250); avec = len(lire(s)['impacts'])
            suites[nom] = dict(depart=depart, balles=v['balles'], doubles_ajoutes=pas, fin=len(fin['impacts']), message=fin['ecart'], avec_taille=avec)
            p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        note(L, 'D53 constat P2 : cible à deux amas de trois (triangle, ligne) et quatre trous seuls, taille « Je ne sais pas », dix coups annoncés', 'info', str(suites))
        note(L, 'D54 P2 : sur ces cibles, le doublé proposé puis la taille indiquée mènent au bon compte', all(x['avec_taille'] == x['balles'] for x in suites.values()), f"avec la taille indiquée : {[(n_, x['avec_taille'], x['balles']) for n_, x in suites.items()]} ; sans la taille, après tous les doublés proposés : {[(n_, x['fin'], x['balles']) for n_, x in suites.items()]}")
        json.dump(suites, open(DOSSIER + 'p2_lot_d_amas_suite.json', 'w'), ensure_ascii=False, indent=1)
        note(L, 'D47 console et requêtes hors de l\'appli sur tout le script', not s.logs and not s.dehors, f"{s.logs[:3]} {s.dehors[:2]}")
        json.dump({f"{k[0]} | {k[1]}": v2 for k, v2 in table.items()}, open(DOSSIER + 'p2_lot_d_table_tailles.json', 'w'), ensure_ascii=False, indent=1)
        json.dump(faux, open(DOSSIER + 'p2_lot_d_onzieme_coup.json', 'w'), ensure_ascii=False, indent=1)
        s.fermer()
except Exception:
    note(L, 'D exception du script des gestes', False, traceback.format_exc()[-1200:])
sauver('lot_d_resultats_gestes.json')
