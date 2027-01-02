# SECOND CONTRÔLE, lot 4b : « Enregistrer » touché deux ou trois fois sur les fiches du Matériel (bêta 5, et bêta 4 pour savoir si c'est nouveau),
# et le contrôle refait de la feuille « Arme de cette série ».
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
O = charger('c2b4', 'c2-outils-b4.py')
from c2b4 import *
L = '4b'
def xy(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def touchers(p, ecarts):
    p.eval_on_selector('.feuille [data-action="garder"]', 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(100); c = xy(p, '.feuille [data-action="garder"]')
    p.touchscreen.tap(*c)
    for e in ecarts:
        if e: p.wait_for_timeout(e)
        p.touchscreen.tap(*c)
    p.wait_for_timeout(700)
    if p.query_selector('.voile:not(.parti)'): p.keyboard.press('Escape'); p.wait_for_timeout(450)
with sync_playwright() as pw:
    for version, base in (('bêta 5', 'http://localhost:8090/app/'), ('bêta 4', 'http://localhost:8098/app/')):
        for nom, ecarts in (('deux touchers collés', [0]), ('deux touchers à 150 ms', [150]), ('trois touchers (0 puis 120 ms)', [0, 120])):
            s = S(pw, base=base, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.materiel()
            p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); p.fill('#fiche-arme-nom', 'Ma carabine'); p.select_option('#fiche-arme-clic', '0.25|moa'); p.fill('#fiche-arme-distance', '25'); touchers(p, ecarts)
            p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom'); p.fill('#lot-nom', 'Mon lot'); p.fill('#lot-stock', '50'); touchers(p, ecarts)
            p.tap('#btn-seance-ajouter'); p.wait_for_selector('#seance-date'); p.fill('#seance-date', '2026-12-01'); touchers(p, ecarts)
            bd = s.base_de_donnees()['magasins']; n = (len(bd['armes']), len(bd['munitions']), len(bd['carnet_tirs']))
            ok = n == (1, 1, 1)
            if version == 'bêta 5': note(L, f'Matériel, « Enregistrer » sous {nom} : une arme, un lot, une séance', ok, f"armes {[a['nom'] for a in bd['armes']]}, lots {[a['designation'] for a in bd['munitions']]}, séances {len(bd['carnet_tirs'])}")
            else: note(L, f'même geste sur la bêta 4 ({nom}), pour savoir si c\'est nouveau', 'constat', f"armes {[a['nom'] for a in bd['armes']]}, lots {[a['designation'] for a in bd['munitions']]}, séances {len(bd['carnet_tirs'])}")
            if version == 'bêta 5' and not ok and ecarts == [0]: s.cap('c2-materiel-doublons')
            s.fermer()
    # feuille « Arme de cette série » : fermée, puis un vrai toucher une demi-seconde après sur le bouton là où il est alors
    s = S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.arme('Une'); p.wait_for_function("!document.querySelector('.voile')"); s.arme('Deux'); p.wait_for_function("!document.querySelector('.voile')")
    s.aller('#/tir', '#btn-essai'); s.serie_simulee(2)
    y0 = p.eval_on_selector('#btn-arme', 'e => Math.round(e.getBoundingClientRect().top)'); sy0 = p.evaluate('Math.round(scrollY)')
    p.tap('#btn-arme'); p.wait_for_selector('.voile:not(.parti) .feuille'); p.tap('.feuille [data-action="fermer"]'); t0 = time.time()
    p.wait_for_timeout(500); y1 = p.eval_on_selector('#btn-arme', 'e => Math.round(e.getBoundingClientRect().top)'); sy1 = p.evaluate('Math.round(scrollY)')
    c = xy(p, '#btn-arme'); p.touchscreen.tap(*c); d = (time.time() - t0) * 1000; p.wait_for_timeout(300)
    t = p.inner_text('.voile:not(.parti) #feuille-titre') if p.query_selector('.voile:not(.parti) #feuille-titre') else None
    note(L, 'Résultat, feuille « Arme de cette série » fermée par « Annuler », puis toucher sur le bouton (là où il se trouve alors) une demi-seconde après : pris (refait)', t == 'Arme de cette série', f'toucher {d:.0f} ms après la fermeture ; bouton à {y0} px avant, {y1} px après (page défilée de {sy0} à {sy1}) ; feuille : {t}')
    s.fermer()
O.sauver('c2-lot4b-resultats.json')
