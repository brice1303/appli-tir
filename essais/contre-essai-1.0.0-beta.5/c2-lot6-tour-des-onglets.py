# SECOND CONTRÔLE, lot 6 : tour rapide des autres onglets (les styles et la feuille commune ont changé) : largeur tenue, rien hors de l'écran, console propre.
import sys, importlib.util
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
O = charger('c2b4', 'c2-outils-b4.py')
from c2b4 import *
L = '6'
LARG = """() => { const v = document.querySelector('.voile:not(.parti) .feuille') || document.querySelector('main') || document.body; const vis = (el) => el.offsetParent && !el.classList.contains('hors-vue');
  const dehors = [...v.querySelectorAll('*')].filter(vis).map(el => ({ q: (el.id || el.className || el.tagName) + '', r: el.getBoundingClientRect() })).filter(x => x.r.width > 0 && (x.r.right > innerWidth + 1 || x.r.left < -1)).slice(0, 4).map(x => x.q + ' ' + Math.round(x.r.left) + '…' + Math.round(x.r.right));
  return { fenetre: innerWidth, page: document.documentElement.scrollWidth, dehors }; }"""
with sync_playwright() as pw:
    for (w, h) in [(390, 844), (320, 568)]:
        s = S(pw, w=w, h=h, jour='2026-12-29T10:00:00', service_workers='block'); p = s.ouvrir(); vus = {}
        def voir(nom, cap=True):
            p.wait_for_timeout(150); r = p.evaluate(LARG); vus[nom] = r
            if cap: s.cap(f'c2-tour-{nom}-{w}', pleine=True)
        p.wait_for_selector('[data-cible]'); voir('cible')
        s.choisir('c50'); s.lot('Lot du tour', stock='80', seuil='20'); p.wait_for_function("!document.querySelector('.voile')"); lot_id = s.base_de_donnees()['magasins']['munitions'][0]['id']
        s.arme('Arme du tour', lot=lot_id); p.wait_for_function("!document.querySelector('.voile')"); s.seance('2026-12-15', controlee=True, lieu='Stand'); p.wait_for_function("!document.querySelector('.voile')")
        voir('materiel'); p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); voir('feuille-arme', cap=False); p.tap('.feuille [data-action="fermer"]'); p.wait_for_function("!document.querySelector('.voile')")
        s.aller('#/tir', '#btn-essai'); voir('tir')
        s.essai_pret(); s.tirer(3); voir('tir-en-cours'); imp = s.etat()['tir']['impacts']; p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); voir('resultat-simule'); r1 = s.resultat()
        g = groupement(imp); sc, mo = score(imp, modele('c50'), 5.6)
        res = s.donner('/tmp/ce-b4/photos/doubles_5.6_noir_1.png'); voir('photo-correction'); n = len(s.photo()['impacts']); s.valider_photo(); voir('resultat-photo'); r2 = s.resultat()
        s.aller('#/progression'); p.wait_for_timeout(200); voir('progression'); nb = len(p.query_selector_all('[data-serie]'))
        s.aller('#/minuteur', '#liste-epreuves'); voir('minuteur')
        stock = s.base_de_donnees()['magasins']['munitions'][0]['stock']
        mauvais = {k: v for k, v in vus.items() if v['fenetre'] != w or v['page'] > w or v['dehors']}
        note(L, f'{w} × {h} : 10 écrans des autres onglets (cible, Matériel, feuille d\'une arme, Tir, tir en cours, deux résultats, correction d\'une photo, Progression, liste du minuteur) : largeur de l\'écran tenue, rien dehors', not mauvais, f'écrans en défaut : {mauvais}' if mauvais else f'{len(vus)} écrans')
        note(L, f'{w} × {h} : parcours des onglets : tir simulé de 3 impacts (groupement et score = mon recalcul), photo de 12 impacts validée (12 cartouches sorties du lot : 80 → 68), 2 séries dans la progression', nombre(r1['impacts']) == 3 and abs(nombre(r1['groupement']) - g) < 0.6 and nombre(r1['score']) == sc and res[0] == 'correction' and n == 12 and nombre(r2['impacts']) == 12 and nb == 2 and stock == 68, f"simulé : {r1['impacts']}, {r1['groupement']} (recalcul {g:.1f}), {r1['score']} (recalcul {sc}) ; photo : {r2['impacts']} impacts ; séries : {nb} ; stock {stock}")
        note(L, f'{w} × {h} : console et requêtes extérieures', not [x for x in s.logs if 'blocked by Playwright' not in x] and not s.dehors, f'{s.logs[:3]} {s.dehors[:2]}')
        s.fermer()
O.sauver('c2-lot6-resultats.json')
