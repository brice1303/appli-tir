# SECOND CONTRÔLE, lot 2 : M2 (nom long), M5 (texte à 200 %), M6 (gongs à 320), M7 (clavier, lecteur d'écran), M10 (durées),
# M11 (sans stockage), feuille « Nouveau programme », M12 dans le navigateur.
# Sur un téléphone émulé, une page trop large s'élargit : je compare window.innerWidth à la largeur d'écran demandée.
import sys, importlib.util
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c2o', 'c2-outils.py')
from c2o import *

L = '2'
LARG = """() => { const v = document.querySelector('#minuteur-cours') || document.querySelector('.voile:not(.parti) .feuille') || document.querySelector('main');
  const vis = (el) => el.offsetParent && !el.classList.contains('hors-vue');
  const dehors = [...v.querySelectorAll('*')].filter(vis).map(el => ({ q: (el.id || el.className || el.tagName) + '', r: el.getBoundingClientRect() })).filter(x => x.r.width > 0 && (x.r.right > innerWidth + 1 || x.r.left < -1)).slice(0, 4).map(x => x.q + ' ' + Math.round(x.r.left) + '…' + Math.round(x.r.right));
  const coupes = [...v.querySelectorAll('h1, h2, p, li, span, button, label, output')].filter(vis).filter(el => el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0).slice(0, 4).map(el => (el.id || el.className || el.tagName) + ' ' + el.scrollWidth + '/' + el.clientWidth);
  const hv = [...document.querySelectorAll('.hors-vue')].map(el => Math.round(el.getBoundingClientRect().right)).filter(x => x > innerWidth + 1);
  return { fenetre: innerWidth, vv: Math.round(visualViewport.width), page: document.documentElement.scrollWidth, feuille: v.classList.contains('feuille') ? v.scrollWidth + '/' + v.clientWidth : null, dehors, coupes, horsVueTropLarge: hv }; }"""
def tient(r, w): return r['fenetre'] == w and r['vv'] == w and r['page'] <= w and not r['dehors'] and not r['coupes'] and (r['feuille'] is None or r['feuille'].split('/')[0] == r['feuille'].split('/')[1])
def largeur_texte(p, sel):
    return p.evaluate("(sel) => { const t = document.querySelector(sel); const g = document.createRange(); g.selectNodeContents(t); const r = g.getBoundingClientRect(); const c = getComputedStyle(t); return { texte: t.textContent, largeur: Math.round(r.width), hauteur: Math.round(r.height), gauche: Math.round(r.left), droite: Math.round(r.right), police: Math.round(parseFloat(c.fontSize)), lignes: Math.round(r.height / parseFloat(c.lineHeight)) }; }", sel)
CLIC = lambda p, sel: p.evaluate("(sel) => document.querySelector(sel).click()", sel)


def passer_a(s, cond):
    p = s.page
    for _ in range(300):
        m = s.m()
        if m is None or cond(m): return m
        if m['attente'] is None:
            if p.query_selector('#btn-min-passer'): p.wait_for_timeout(380); CLIC(p, '#btn-min-passer')
            else: s.avancer(int(m['reste_ms']) + 60)
        else:
            p.wait_for_timeout(380)
            if m['attente'] == 'gongs' and not m['valide']: CLIC(p, '#btn-gongs-valider'); p.wait_for_timeout(380)
            CLIC(p, '#btn-min-suite')
        p.wait_for_timeout(30)


with sync_playwright() as pw:
    # ---------- M2 : nom de 40 lettres sans espace ----------
    for (w, h) in [(390, 844), (320, 568)]:
        s = S(pw, w=w, h=h); p = s.ouvrir()
        p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'W' * 40); p.fill('#ph-nom-0', 'M' * 40); p.fill('#prog-tours', '1'); p.fill('#ph-duree-0', '4'); p.fill('#ph-duree-1', '4')
        r0 = p.evaluate(LARG)
        p.tap('.feuille [data-action="garder"]'); s.sans_voile(); p.wait_for_selector('#liste-programmes')
        r1 = p.evaluate(LARG); ann = s.texte('#minuteur-annonce'); s.cap(f'c2-M2-liste-{w}', pleine=True)
        note(L, f'M2 {w} points : après l\'enregistrement (annonce et liste), la page garde la largeur de l\'écran', tient(r1, w) and ann and 'W' * 40 in ann, f'{r1}')
        p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); r2 = p.evaluate(LARG); s.cap(f'c2-M2-fiche-{w}')
        note(L, f'M2 {w} points : fiche du programme, titre et étapes entiers dans la largeur', tient(r2, w), f'{r2} ; feuille de saisie : {r0["fenetre"]}/{r0["feuille"]}')
        p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); s.avancer(5300); p.wait_for_timeout(80)
        r3 = p.evaluate(LARG); mot = largeur_texte(p, '#min-mot'); s.cap(f'c2-M2-plein-ecran-{w}')
        note(L, f'M2 {w} points : plein écran (nom du programme en haut, étape de 40 lettres en grand), largeur tenue, rien de coupé', tient(r3, w) and not r3['horsVueTropLarge'], f'{r3} ; mot : {mot["lignes"]} lignes de {mot["police"]} px')
        s.avancer(9000); p.wait_for_timeout(80); r4 = p.evaluate(LARG); fin = s.m()
        note(L, f'M2 {w} points : écran « terminé » (nom du programme en détail), largeur tenue', fin['mot'] == 'TERMINÉ' and tient(r4, w), f'{r4}')
        p.wait_for_timeout(400); p.tap('#btn-min-fermer'); p.wait_for_selector('#liste-epreuves'); s.sans_voile()
        # la même chose pour un nom de son importé et dans la feuille de modification
        p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="modifier"]'); p.tap('.feuille [data-action="modifier"]'); p.wait_for_selector('#prog-nom'); r5 = p.evaluate(LARG)
        note(L, f'M2 {w} points : feuille « Modifier le programme » avec ces noms, largeur tenue', r5['fenetre'] == w and r5['page'] <= w and r5['feuille'].split('/')[0] == r5['feuille'].split('/')[1], f'{r5}')
        note(L, f'M2 {w} points : console', not s.logs, s.logs[:3])
        s.fermer()

    # ---------- M5, M6 : texte à 200 %, gongs ----------
    for (w, h, gros) in [(390, 844, True), (320, 568, True), (320, 568, False), (390, 844, False)]:
        nom = f"{w} points{', texte à 200 %' if gros else ', texte normal'}"; suf = f"{w}{'-200' if gros else ''}"
        s = S(pw, w=w, h=h); p = s.ouvrir()
        if gros: p.add_style_tag(content=GROS); p.wait_for_timeout(100)
        s.demarrer_epreuve('821'); p.wait_for_timeout(60)
        r = p.evaluate(LARG); t = largeur_texte(p, '#min-temps'); mo = largeur_texte(p, '#min-mot'); s.cap(f'c2-M5-preparation-{suf}')
        ok = tient(r, w) and t['droite'] <= w and t['gauche'] >= 0 and mo['lignes'] == 1 and mo['droite'] <= w
        note(L, f'M5 {nom} : « PRÉPARATION » et « 5:00 » entiers dans l\'écran, le mot sur une ligne', ok, f"fenêtre {r['fenetre']}, page {r['page']} ; temps « {t['texte']} » {t['largeur']} px en {t['police']} px ; mot « {mo['texte']} » {mo['largeur']} px en {mo['police']} px, {mo['lignes']} ligne(s) ; {r['dehors']} {r['coupes']}")
        vus = {}
        for cible_mot in ('CHARGEZ', 'ATTENTION', 'TIREZ'):
            passer_a(s, lambda m: m['mot'] == cible_mot); p.wait_for_timeout(60)
            r = p.evaluate(LARG); t = largeur_texte(p, '#min-temps'); mo = largeur_texte(p, '#min-mot')
            vus[cible_mot] = (tient(r, w) and t['droite'] <= w and mo['lignes'] == 1, t['texte'], t['largeur'], mo['largeur'], r['fenetre'])
            if cible_mot == 'TIREZ': s.cap(f'c2-M5-tirez-{suf}')
        note(L, f'M5 {nom} : « CHARGEZ », « ATTENTION », « TIREZ » et leur temps entiers dans l\'écran', all(v[0] for v in vus.values()), f'(tient, temps, largeur du temps, largeur du mot, fenêtre) : {vus}')
        p.wait_for_timeout(400); CLIC(p, '#btn-min-pause'); p.wait_for_timeout(60); r = p.evaluate(LARG); mo = largeur_texte(p, '#min-mot'); de = largeur_texte(p, '#min-detail')
        note(L, f'M5 {nom} : écran de pause entier dans l\'écran', tient(r, w) and mo['lignes'] == 1, f"fenêtre {r['fenetre']} ; détail « {de['texte']} » sur {de['lignes']} ligne(s)")
        p.wait_for_timeout(400); CLIC(p, '#btn-min-reprendre')
        passer_a(s, lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); p.wait_for_timeout(80)
        if gros: p.add_style_tag(content=GROS)
        r = p.evaluate(LARG); s.cap(f'c2-M6-gongs-{suf}', pleine=True)
        g = p.evaluate("[...document.querySelectorAll('[data-gong]')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.width), Math.round(r.height), Math.round(r.top)]; })")
        hors = [x for x in g if x[0] < 0 or x[1] > w + 1]; mini = min(min(x[2], x[3]) for x in g); rangees = len(set(x[4] for x in g))
        ecart_min = p.evaluate("(() => { const b = [...document.querySelectorAll('[data-gong]')].map(x => x.getBoundingClientRect()); let m = 99; for (let i = 0; i < b.length; i++) for (let j = i + 1; j < b.length; j++) { if (Math.abs(b[i].top - b[j].top) < 2) m = Math.min(m, Math.abs(b[j].left - b[i].right), Math.abs(b[i].left - b[j].right)); } return Math.round(m); })()")
        att = p.evaluate("""() => { const out = {}; for (const id of ['btn-gongs-valider', 'btn-min-arreter']) { const b = document.getElementById(id); b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect(); const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); out[id] = !!el && (el === b || b.contains(el)); } return out; }""")
        if w == 320 or gros:
            note(L, f'M6 {nom} : les 10 gongs du 821 dans l\'écran, 44 points au moins de côté, « Valider » et « Arrêter » atteignables', not hors and mini >= 44 and tient(r, w) and all(att.values()), f"plus petit côté {mini} px, {rangees} rangées, écart entre deux gongs {ecart_min} px, hors écran {len(hors)}, fenêtre {r['fenetre']}, page haute de {p.evaluate('document.documentElement.scrollHeight')} px pour {h} ; {att}")
        # vrai toucher sur chaque gong
        for i in range(10): p.tap(f'[data-gong="{i}"]')
        coches = p.evaluate("[...document.querySelectorAll('[data-gong]')].filter(b => b.getAttribute('aria-pressed') === 'true').length")
        note(L, f'M6 {nom} : chacun des 10 gongs se coche d\'un vrai toucher', coches == 10 and '10 gongs, 100 points' in s.texte('#btn-gongs-valider'), s.texte('#btn-gongs-valider'))
        p.wait_for_timeout(400); CLIC(p, '#btn-gongs-valider'); p.wait_for_timeout(60); r = p.evaluate(LARG)
        note(L, f'M5 {nom} : « stop » avec gongs notés, largeur tenue', tient(r, w), f"{r['fenetre']} {r['dehors']} {r['coupes']}")
        passer_a(s, lambda m: False); p.wait_for_selector('#btn-match-garder')
        if gros: p.add_style_tag(content=GROS)
        p.wait_for_timeout(80); r = p.evaluate(LARG); s.cap(f'c2-resultat-{suf}', pleine=True)
        att = p.evaluate("""() => { const out = {}; for (const sel of ['#match-series [data-pas]', '#btn-match-garder', '#btn-match-jeter']) { const b = document.querySelector(sel); b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect(); const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); out[sel] = !!el && (el === b || b.contains(el)); } return out; }""")
        note(L, f'{nom} : écran du résultat (séries avec moins et plus), largeur tenue, boutons atteignables', tient(r, w) and all(att.values()), f"fenêtre {r['fenetre']}, page {r['page']} ; {r['dehors']} {r['coupes']} ; {att}")
        note(L, f'{nom} : console', not s.logs, s.logs[:3])
        s.fermer()
    # le temps le plus long : « 60:00 », à 200 %
    for (w, h, gros) in [(320, 568, True), (390, 844, True), (320, 568, False)]:
        s = S(pw, w=w, h=h); p = s.ouvrir()
        p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Une heure'); p.fill('#ph-duree-0', '60:00'); p.select_option('#prog-depart', 'aucun'); p.tap('.feuille [data-action="garder"]'); s.sans_voile()
        if gros: p.add_style_tag(content=GROS)
        p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); p.wait_for_timeout(80)
        r = p.evaluate(LARG); t = largeur_texte(p, '#min-temps')
        note(L, f"M5 {w} points{', texte à 200 %' if gros else ''} : « 60:00 » entier dans l'écran", tient(r, w) and t['droite'] <= w and t['gauche'] >= 0, f"« {t['texte']} » {t['largeur']} px en {t['police']} px, fenêtre {r['fenetre']}")
        s.fermer()

    # ---------- Feuille « Nouveau programme » : « Enregistrer » en vue ? ----------
    for (w, h, gros) in [(390, 844, False), (320, 568, False), (320, 568, True)]:
        nom = f"{w} × {h}{', texte à 200 %' if gros else ''}"
        s = S(pw, w=w, h=h); p = s.ouvrir()
        if gros: p.add_style_tag(content=GROS)
        p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.wait_for_timeout(100)
        V = """() => { const f = document.querySelector('.voile:not(.parti) .feuille'), b = f.querySelector('[data-action="garder"]'), pied = f.querySelector('.pied').getBoundingClientRect(), r = b.getBoundingClientRect();
          const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
          return { bouton: [Math.round(r.top), Math.round(r.bottom)], fenetre: innerHeight, enVue: r.top >= 0 && r.bottom <= innerHeight && !!el && (el === b || b.contains(el)), feuille: [f.scrollTop, f.scrollHeight, f.clientHeight], pied: Math.round(pied.height), libre: Math.round(pied.top - f.getBoundingClientRect().top) }; }"""
        v0 = p.evaluate(V); s.cap(f"c2-nouveau-programme-{w}{'-200' if gros else ''}")
        p.evaluate("document.querySelector('.voile:not(.parti) .feuille').scrollTop = 99999"); p.wait_for_timeout(80); v1 = p.evaluate(V)
        ann = p.evaluate("""() => { const f = document.querySelector('.voile:not(.parti) .feuille'), b = f.querySelector('[data-action="fermer"]'); b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect(); const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!el && (el === b || b.contains(el)); }""")
        # chaque champ, une fois le focus dessus, est-il visible au-dessus du pied collé ?
        caches = p.evaluate("""() => { const f = document.querySelector('.voile:not(.parti) .feuille'), out = []; for (const c of f.querySelectorAll('input:not([type=checkbox]), select')) { c.focus(); const r = c.getBoundingClientRect(), pied = f.querySelector('.pied').getBoundingClientRect(); if (r.bottom > pied.top + 1 || r.top < f.getBoundingClientRect().top - 1) out.push(c.id + ' ' + Math.round(r.top) + '…' + Math.round(r.bottom) + ' / pied à ' + Math.round(pied.top)); } return out; }""")
        note(L, f'simplicité, {nom} : feuille « Nouveau programme », « Enregistrer » en vue dès l\'ouverture et en bas de feuille, « Annuler » atteignable', v0['enVue'] and v1['enVue'] and ann, f"à l'ouverture {v0} ; feuille défilée en bas {v1['bouton']}")
        note(L, f'simplicité, {nom} : chaque champ qui prend le focus reste visible au-dessus du bouton collé en bas', not caches, f"champs cachés : {caches} ; place libre au-dessus du pied : {v0['libre']} px sur {h}")
        # un vrai toucher sur « Enregistrer » sans faire défiler
        p.evaluate("document.querySelector('.voile:not(.parti) .feuille').scrollTop = 0"); p.fill('#prog-nom', 'Vite fait'); p.tap('.feuille [data-action="garder"]'); s.sans_voile()
        note(L, f'simplicité, {nom} : un nom, un toucher sur « Enregistrer » sans défiler : programme créé', 'Vite fait' in (s.texte('#liste-programmes') or ''), s.texte('#minuteur-annonce'))
        s.fermer()

    # ---------- M10 : durées ----------
    s = S(pw); p = s.ouvrir(); D10 = {}
    for v in ['1h30', '2h', '1 h 30', '1h', '1H30', '1h30m', '0h30', '1 h', '1h 30', '90', '1:30', '1m30', '1min30', '1 min 3', '1.30', '1,30', '01:30', '1:30:00', '1:5', '1:60', '0:30', '0', '3600', '3601', '60:00', '100:00', '1h3', '1h300', 'h30']:
        s.sans_voile(); p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Durée ' + str(len(D10))); p.focus('#ph-duree-0'); p.keyboard.press('Control+a'); p.keyboard.type(v)   # tapé au clavier : le champ coupe à 7 caractères
        saisi = p.input_value('#ph-duree-0'); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(450)
        if s.feuille_ouverte():
            D10[v] = (saisi, None, s.texte('#ph-duree-0-erreur')); p.tap('.feuille [data-action="fermer"]')
        else:
            pr = [x for x in s.bd()['magasins']['minuteur_programmes'] if x['nom'] == 'Durée ' + str(len(D10))][0]; D10[v] = (saisi, pr['phases'][0]['duree_s'], None)
    refus_h = all(D10[v][1] is None and D10[v][2] for v in ['1h30', '2h', '1 h 30', '1h', '1H30', '1h30m', '0h30', '1 h', '1h 30', '1h3', 'h30'])
    note(L, 'M10 « 1h30 », « 2h », « 1 h 30 » et les écritures en heures : refusées avec un message', refus_h, f"message : {D10['1h30'][2]} ; {[(k, v[1]) for k, v in D10.items() if 'h' in k.lower()]}")
    att = {'90': 90, '1:30': 90, '1m30': 90, '1min30': 90, '01:30': 90, '0:30': 30, '3600': 3600, '60:00': 3600, '1:30:00': None, '1:5': None, '1:60': None, '0': None, '3601': None, '100:00': None}
    faux = {k: D10[k] for k in att if D10[k][1] != att[k]}
    note(L, 'M10 les saisies voisines gardent leur sens : 90, 1:30, 1m30, 1min30, 01:30 = 90 s ; 3600 et 60:00 acceptés ; 3601, 100:00, 1:60, 1:5, 0, 1:30:00 refusés', not faux, f'écarts : {faux}')
    note(L, 'M10 « 1.30 » et « 1,30 » : lus 1 min 30 s (et non 1,3 minute) ; le message dit-il qu\'on ne saisit pas d\'heures ?', 'constat', f"1.30 → {D10['1.30'][1]} s ; 1,30 → {D10['1,30'][1]} s ; « 1 min 30 » ne tient pas dans le champ (7 caractères) : « {D10['1 min 3'][0]} » → {D10['1 min 3'][1] or D10['1 min 3'][2]} ; message pour 1h30 : « {D10['1h30'][2]} »")
    aide = None
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); aide = s.texte('#prog-aide-duree'); decrit = p.get_attribute('#ph-duree-0', 'aria-describedby'); p.tap('.feuille [data-action="fermer"]'); s.sans_voile()
    note(L, 'M10 l\'aide sous les étapes dit comment écrire une durée, et le champ y renvoie pour un lecteur d\'écran', aide and '1:30' in aide and decrit == 'prog-aide-duree', aide)
    s.fermer()

    # ---------- M11 : navigateur sans stockage ----------
    s = S(pw); s.page.add_init_script("Object.defineProperty(window, 'indexedDB', { get() { return undefined; }, configurable: true });")
    p = s.ouvrir('#/cible'); p.wait_for_selector('[data-cible="c50"]'); a0 = s.texte('#sans-stockage'); s.cap('c2-M11-premier-ecran')
    p.tap('[data-cible="c50"]'); p.wait_for_selector('#btn-essai'); a1 = s.texte('#sans-stockage')
    s.aller('#/materiel', '#btn-arme-ajouter'); a2 = s.texte('#sans-stockage'); s.aller('#/minuteur', '#liste-epreuves'); a3 = s.texte('#sans-stockage'); s.cap('c2-M11-minuteur')
    s.aller('#/progression'); p.wait_for_timeout(200); a4 = s.texte('#sans-stockage'); s.aller('#/photo'); p.wait_for_timeout(200); a5 = s.texte('#sans-stockage')
    note(L, 'M11 sans stockage : le premier écran (choix de la cible), Tir, Matériel et Minuteur préviennent tous', all([a0, a1, a2, a3]), f'choix de la cible : {a0} | tir : {a1} | matériel : {a2} | minuteur : {a3}')
    note(L, 'M11 sans stockage : Progression et écran photo', 'constat', f'progression : {a4} | photo : {a5}')
    s.aller('#/minuteur', '#liste-epreuves'); s.demarrer_epreuve('821'); s.finir(tombes=[0]); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
    note(L, 'M11 sans stockage : un match se déroule et se garde le temps de la visite, sans erreur', '40 sur 400' in s.texte('#liste-matchs') and not [x for x in s.logs if 'exception' in x], f"{s.texte('#minuteur-annonce')} {s.logs[:2]}")
    s.fermer()

    # ---------- M7 : clavier, lecteur d'écran ----------
    s = S(pw, has_touch=False, is_mobile=False); p = s.ouvrir()
    p.focus('[data-epreuve="821"]'); p.keyboard.press('Enter'); p.wait_for_selector('.feuille'); p.keyboard.press('Enter'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); p.wait_for_timeout(450)
    ACT = "document.activeElement === document.body ? 'PERDU (page)' : (document.activeElement.id || document.activeElement.tagName)"
    CERNE = """() => { const a = document.activeElement, c = getComputedStyle(a), v = getComputedStyle(document.getElementById('minuteur-cours')); return { id: a.id, style: c.outlineStyle, epaisseur: c.outlineWidth, couleur: c.outlineColor, decalage: c.outlineOffset, fond: v.backgroundColor, bouton: c.backgroundColor }; }"""
    annonces = [s.texte('#min-annonce')]; suivi = []; cernes = {}
    def cerne(nom):
        x = p.evaluate(CERNE); cc = contraste(rgb(x['couleur'])[0], rgb(x['fond'])[0])
        cb = contraste(rgb(x['couleur'])[0], rgb(x['bouton'])[0]) if rgb(x['bouton'])[1] > 0.5 else None
        cernes[nom] = (x['id'], x['style'], x['epaisseur'], round(cc, 2), None if cb is None else round(cb, 2), x['couleur'], x['fond'])
    def action(touches, nom, attendre=450):
        for t in touches: p.keyboard.press(t)
        p.wait_for_timeout(attendre); a = p.evaluate(ACT); suivi.append((nom, a)); return a
    actif0 = p.evaluate(ACT)
    p.keyboard.press('Tab'); cerne('rouge, Pause'); p.keyboard.press('Tab'); cerne('rouge, Passer'); p.keyboard.press('Tab'); cerne('rouge, Arrêter'); s.cap('c2-M7-cerne-rouge')
    p.keyboard.press('Shift+Tab')                                   # sur « Passer cette attente »
    action(['Enter'], 'Passer (préparation → chargement)'); annonces.append(s.texte('#min-annonce'))
    action(['Enter'], 'Passer (chargement → attention)'); annonces.append(s.texte('#min-annonce'))
    s.avancer(7050); p.wait_for_timeout(80); suivi.append(('changement d\'étape seul (attention → tirez)', p.evaluate(ACT))); annonces.append(s.texte('#min-annonce')); cerne('vert, bouton sous le curseur'); s.cap('c2-M7-cerne-vert')
    tempsvert = p.evaluate("(() => { const t = document.getElementById('min-temps'); return { role: t.getAttribute('role'), live: t.getAttribute('aria-live'), cache: t.getAttribute('aria-hidden'), texte: t.textContent }; })()")
    p.keyboard.press('Tab'); cerne('vert, Arrêter'); p.keyboard.press('Shift+Tab')
    action(['Enter'], 'Pause'); cerne('pause, Reprendre'); s.cap('c2-M7-cerne-pause'); p.keyboard.press('Tab'); cerne('pause, Arrêter'); p.keyboard.press('Shift+Tab')
    action(['Enter'], 'Reprendre')
    s.avancer(30050); p.wait_for_timeout(450); suivi.append(('changement d\'étape seul (tirez → stop des essais)', p.evaluate(ACT))); annonces.append(s.texte('#min-annonce'))
    action(['Enter'], 'Série suivante'); annonces.append(s.texte('#min-annonce'))
    p.focus('#btn-min-passer'); action(['Enter'], 'Passer (chargement → attention)'); s.avancer(37100); p.wait_for_timeout(450); annonces.append(s.texte('#min-annonce'))
    suivi.append(('changement d\'étape seul (tirez → stop sur gongs)', p.evaluate(ACT)))
    p.focus('[data-gong="5"]'); p.keyboard.press('Space'); p.keyboard.press('Tab'); p.keyboard.press('Enter'); p.wait_for_timeout(80); suivi.append(('gong coché à l\'Espace puis le suivant à Entrée', p.evaluate(ACT)))
    p.focus('#btn-gongs-valider'); action(['Enter'], 'Valider'); cerne('rouge, Série suivante')
    p.focus('#btn-gongs-corriger'); action(['Enter'], 'Corriger les gongs')
    p.focus('#btn-gongs-valider'); action(['Enter'], 'Valider de nouveau')
    p.focus('#btn-min-arreter'); action(['Enter'], 'Arrêter (premier appui)'); cerne('rouge, Confirmer l\'arrêt')
    perdus = [x for x in suivi if x[1].startswith('PERDU') or x[1] in ('BODY', 'min-mot')]
    note(L, 'M7 clavier : après chaque action et chaque changement d\'étape, le curseur reste sur un bouton du plein écran', not perdus and actif0 == 'min-mot', f'{suivi}')
    faibles = {k: v for k, v in cernes.items() if v[1] == 'none' or v[3] < 3}
    note(L, 'M7 clavier : le cerne du focus se voit sur le rouge, le vert et la pause (contraste de 3 au moins avec le fond)', not faibles, f'(bouton, trait, épaisseur, contraste avec le fond, contraste avec le bouton, couleur, fond) : {cernes}')
    note(L, 'M7 lecteur d\'écran : le temps restant est lisible (minuteur, pas caché), sans être crié à chaque dixième', tempsvert['role'] == 'timer' and tempsvert['cache'] is None and tempsvert['live'] == 'off' and tempsvert['texte'], tempsvert)
    okann = len(annonces) >= 6 and 'PRÉPARATION. Tir interdit, 5 min.' in annonces[0] and annonces[1].startswith('CHARGEZ. Tir interdit, 1 min.') and 'Essais' in annonces[1] and annonces[3].startswith('TIREZ. Tir permis, 30 s.') and annonces[4].startswith('STOP. Tir interdit.') and 'Essais' in annonces[4] and 'série 1 sur 2' in annonces[5]
    note(L, 'M7 lecteur d\'écran : chaque étape est annoncée avec le mot, le droit de tirer, la durée et la série', okann, annonces)
    p.wait_for_timeout(450); p.keyboard.press('Enter'); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(100)
    res = p.evaluate("({ focus: document.activeElement.tagName, pas: [...document.querySelectorAll('#match-series [data-pas]')].map(b => b.getAttribute('aria-label')), sortie: document.querySelector('#match-series output').getAttribute('aria-live') })")
    p.focus('#match-series [data-pas="1"]'); p.keyboard.press('Enter'); p.keyboard.press('Enter'); p.wait_for_timeout(60); apres = (s.texte('#match-series-0'), p.evaluate(ACT) != 'PERDU (page)')
    note(L, 'M7 résultat au clavier : focus sur le titre, « moins » et « plus » nommés par série, valeur annoncée poliment, curseur gardé', res['focus'] == 'H1' and all(x and 'gong de' in x for x in res['pas']) and res['sortie'] == 'polite' and apres[1] and apres[0].startswith('3 gongs'), f'{res} ; après deux « plus » au clavier : {apres}')
    note(L, 'M7 : console', not s.logs, s.logs[:3])
    s.fermer()

    # ---------- M12 dans le navigateur : carabine 10 m, tir simulé ----------
    for avec in (True, False):
        s = S(pw, horloge=False); p = s.ouvrir('#/cible'); p.wait_for_selector('[data-cible="carabine-10m"]'); p.tap('[data-cible="carabine-10m"]'); p.wait_for_selector('#btn-essai')
        if avec:
            s.arme('Carabine à plomb', clic='0.25|moa', distance='10', calibre='4.5'); s.sans_voile(); s.aller('#/tir', '#btn-essai')
        p.tap('#btn-essai'); p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000)
        for i in range(5):
            p.tap('#btn-coup'); p.wait_for_function(f"window.tir.etat().tir.impacts.length === {i + 1}", timeout=9000); p.wait_for_timeout(750)
        imp = s.etat()['tir']['impacts']; p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(200)
        dist = [math.hypot(m['xMm'], m['yMm']) for m in imp]
        mouches = sum(1 for d in dist if d <= 2.0) if avec else 0
        pts = sum((max([z['valeur'] for z in next(c for c in CATALOGUE if c['id'] == 'carabine-10m')['zones'] if max(0, d - (2.25 if avec else 0)) <= z['diametre_mm'] / 2], default=0)) for d in dist)
        aff = (s.texte('#val-score'), s.texte('#val-mouches'))
        n_aff = int(re.search(r'\d+', aff[1]).group(0)) if aff[1] and re.search(r'\d+', aff[1]) else None
        ok = str(pts) in (aff[0] or '') and (n_aff == mouches if aff[1] else mouches == 0)
        note(L, f"M12 navigateur, carabine 10 m, tir simulé {'avec une arme de 4,5 mm' if avec else 'sans arme (calibre inconnu)'} : score et mouches affichés = mon recalcul", ok, f"distances au centre {[round(d, 2) for d in dist]} mm ; affiché : {aff} ; recalculé : {pts} points, {mouches} mouche(s)")
        s.fermer()
sauver('c2-lot2-resultats.json')
