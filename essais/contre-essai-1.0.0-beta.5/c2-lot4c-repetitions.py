# SECOND CONTRÔLE, lot 4c : le doublon d'arme sous deux touchers collés est-il nouveau ? Cinq essais par version (bêta 4 servie par mon serveur 8098).
# Puis la feuille « Arme de cette série » refermée : le bouton, ramené à l'écran, répond-il une demi-seconde après ?
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
O = charger('c2b4', 'c2-outils-b4.py')
from c2b4 import *
L = '4c'
def xy(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
with sync_playwright() as pw:
    bilan = {}
    for version, base in (('bêta 5', 'http://localhost:8090/app/'), ('bêta 4', 'http://localhost:8098/app/')):
        for ecart in (0, 40, 80):
            res = []
            for k in range(5):
                s = S(pw, base=base, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.materiel()
                p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); p.fill('#fiche-arme-nom', 'Ma carabine'); p.select_option('#fiche-arme-clic', '0.25|moa'); p.fill('#fiche-arme-distance', '25')
                p.eval_on_selector('.feuille [data-action="garder"]', 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(100); c = xy(p, '.feuille [data-action="garder"]')
                t0 = time.time(); p.touchscreen.tap(*c)
                if ecart: p.wait_for_timeout(ecart)
                p.touchscreen.tap(*c); dt = (time.time() - t0) * 1000; p.wait_for_timeout(700)
                res.append((len(s.base_de_donnees()['magasins']['armes']), round(dt)))
                s.fermer()
            bilan[(version, ecart)] = res
            print(version, ecart, res, flush=True)
    b5 = {e: sum(1 for n, _ in bilan[('bêta 5', e)] if n > 1) for e in (0, 40, 80)}; b4 = {e: sum(1 for n, _ in bilan[('bêta 4', e)] if n > 1) for e in (0, 40, 80)}
    note(L, 'Matériel, bêta 5 : « Enregistrer » une arme sous deux touchers rapprochés (collés, 40 ms, 80 ms voulus), 5 essais chacun : jamais deux armes', sum(b5.values()) == 0, f"essais avec deux armes du même nom, sur 5 : collés {b5[0]}, 40 ms {b5[40]}, 80 ms {b5[80]} ; écarts mesurés (ms) : {[d for _, d in bilan[('bêta 5', 0)]]}, {[d for _, d in bilan[('bêta 5', 40)]]}, {[d for _, d in bilan[('bêta 5', 80)]]}")
    note(L, 'même geste sur la bêta 4, 5 essais chacun', 'constat', f"essais avec deux armes, sur 5 : collés {b4[0]}, 40 ms {b4[40]}, 80 ms {b4[80]} ; écarts mesurés (ms) : {[d for _, d in bilan[('bêta 4', 0)]]}, {[d for _, d in bilan[('bêta 4', 40)]]}, {[d for _, d in bilan[('bêta 4', 80)]]}")
    s = S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.arme('Une'); p.wait_for_function("!document.querySelector('.voile')"); s.arme('Deux'); p.wait_for_function("!document.querySelector('.voile')")
    s.aller('#/tir', '#btn-essai'); s.serie_simulee(2)
    p.tap('#btn-arme'); p.wait_for_selector('.voile:not(.parti) .feuille'); sy_ouvert = p.evaluate('Math.round(scrollY)'); p.tap('.feuille [data-action="fermer"]'); p.wait_for_timeout(500); sy_ferme = p.evaluate('Math.round(scrollY)')
    p.tap('#btn-arme'); p.wait_for_timeout(300); t = p.inner_text('.voile:not(.parti) #feuille-titre') if p.query_selector('.voile:not(.parti) #feuille-titre') else None
    note(L, 'Résultat, feuille « Arme de cette série » fermée par « Annuler » : le bouton, ramené à l\'écran, répond une demi-seconde après (refait)', t == 'Arme de cette série', f'feuille rouverte : {t}')
    note(L, 'Résultat : « Annuler » sur cette feuille ramène la page tout en haut (le bouton touché est alors sous l\'écran) ; même code qu\'à la bêta 4', 'constat', f'page défilée de {sy_ouvert} px feuille ouverte, {sy_ferme} px après « Annuler »')
    s.fermer()
O.sauver('c2-lot4c-resultats.json')
