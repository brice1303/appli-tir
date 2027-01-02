# SECOND CONTRÔLE, lot 2b : compléments du lot 2 (champ caché sous le bouton collé, au clavier ; plein écran ouvert décalé quand le texte est gros ;
# règle de la mouche lue dans la page elle-même).
import sys, importlib.util
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c2o', 'c2-outils.py')
from c2o import *
L = '2b'
with sync_playwright() as pw:
    # (i) au clavier, dans « Nouveau programme » : le champ qui a le focus est-il visible ?
    for (w, h) in [(390, 844), (320, 568)]:
        s = S(pw, w=w, h=h, has_touch=False, is_mobile=False); p = s.ouvrir()
        p.focus('#btn-programme-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#prog-nom'); p.wait_for_timeout(100)
        caches = []; vus = []
        for k in range(16):
            p.keyboard.press('Tab'); p.wait_for_timeout(40)
            x = p.evaluate("""() => { const a = document.activeElement, f = document.querySelector('.voile:not(.parti) .feuille'); if (!f || !f.contains(a)) return null; const r = a.getBoundingClientRect(), pied = f.querySelector('.pied').getBoundingClientRect(), dansPied = !!a.closest('.pied');
              const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return { q: a.id || a.textContent.trim().slice(0, 22), haut: Math.round(r.top), bas: Math.round(r.bottom), pied: Math.round(pied.top), dansPied, sous: !dansPied && r.bottom > pied.top + 2, atteint: !!el && (el === a || a.contains(el) || (a.labels && [...a.labels].some(l => l.contains(el)))) }; }""")
            if x is None: break
            vus.append(x['q'])
            if x['sous']: caches.append(f"{x['q']} : {x['haut']}…{x['bas']}, bouton collé à partir de {x['pied']}")
        if caches and w == 390: s.cap('c2-champ-sous-le-pied')
        note(L, f'{w} × {h}, clavier, feuille « Nouveau programme » : chaque champ atteint par la touche Tab reste visible au-dessus du bouton « Enregistrer » collé en bas', not caches, f'{len(caches)} champ(s) en partie ou en entier sous le bouton : {caches} ; parcours : {vus}')
        s.fermer()
    # (ii) règle de la mouche, lue dans la page servie
    s = S(pw, horloge=False); p = s.ouvrir('#/cible'); p.wait_for_selector('[data-cible]')
    r = p.evaluate("""async () => { const sc = await import('./js/vision/score.js'); const cat = (await (await fetch('donnees/cibles.json')).json()).cibles; const c = cat.find(x => x.id === 'carabine-10m'), pi = cat.find(x => x.id === 'pistolet-10m');
      return { c10: [1.9, 2.0, 2.05, 2.5, 2.55].map(d => [d, sc.pointsImpact(d, c, 4.5).points, sc.pointsImpact(d, c, 4.5).mouche]), sans: sc.pointsImpact(0, c, 0).mouche, pistolet: [4.7, 4.75, 4.8].map(d => [d, sc.pointsImpact(d, pi, 4.5).mouche]) }; }""")
    note(L, 'M12 dans la page servie : carabine 10 m, mouche jusqu\'à 2,0 mm avec 4,5 mm, jamais sans calibre ; pistolet 10 m, règle ordinaire (bord du trou dans les 5 mm : centre à 4,75 mm au plus)', r['c10'] == [[1.9, 10, True], [2.0, 10, True], [2.05, 10, False], [2.5, 10, False], [2.55, 9, False]] and r['sans'] is False and r['pistolet'] == [[4.7, True], [4.75, True], [4.8, False]], r)
    s.fermer()
    # (iii) plein écran ouvert depuis une liste qu'on a fait défiler
    VUE = """() => { const r = (id) => { const e = document.getElementById(id).getBoundingClientRect(); return [Math.round(e.top), Math.round(e.bottom)]; }; return { defilement: Math.round(scrollY), fenetre: innerHeight, page: document.documentElement.scrollHeight, mot: r('min-mot'), temps: r('min-temps'), motVisible: r('min-mot')[0] >= 0 && r('min-mot')[1] <= innerHeight, tempsVisible: r('min-temps')[0] >= 0 && r('min-temps')[1] <= innerHeight }; }"""
    for (w, h, gros) in [(320, 568, True), (390, 844, True), (320, 568, False), (390, 844, False)]:
        nom = f"{w} × {h}{', texte à 200 %' if gros else ', texte normal'}"
        s = S(pw, w=w, h=h); p = s.ouvrir()
        if gros: p.add_style_tag(content=GROS); p.wait_for_timeout(80)
        p.tap('[data-epreuve="821"]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); avant = p.evaluate('Math.round(scrollY)')
        p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); p.wait_for_timeout(450)
        v0 = p.evaluate(VUE)
        if gros and w == 320: s.cap('c2-plein-ecran-decale-320-200')
        p.tap('#btn-min-passer'); p.wait_for_timeout(450); v1 = p.evaluate(VUE)
        s.avancer(60050); p.wait_for_timeout(100); v2 = p.evaluate(VUE)   # « attention », arrivé seul
        ok = v0['motVisible'] and v0['tempsVisible'] and v2['motVisible'] and v2['tempsVisible']
        note(L, f'{nom} : épreuve 821 démarrée d\'un vrai toucher (la liste a défilé de {avant} px pour l\'atteindre) : le mot et le temps sont dans l\'écran au départ, puis à « attention »', ok, f"au départ : {v0} ; après « Passer » : défilement {v1['defilement']} ; à « attention » : défilement {v2['defilement']}, mot {v2['mot']}, temps {v2['temps']}")
        s.fermer()
sauver('c2-lot2b-resultats.json')
