# CINQUIÈME CONTRÔLE, sonde 3 (la sonde 2 avec des délais serrés autour de la fin de l'étape) : programme aux étapes d'une seconde. « Pause » touché à un délai choisi après un changement d'étape arrivé seul : pris ou non ?
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c5o', 'c5-outils.py')
from c5o import *
L = 'sonde-pause-3'
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
SUIVI = """() => { window.__etape = { i: null, t: performance.now(), n: 0 }; window.__clics = []; setInterval(() => { const m = window.tir.etat().minuteur; if (m && m.i !== window.__etape.i) window.__etape = { i: m.i, t: performance.now(), n: window.__etape.n + 1 }; }, 5);
  document.addEventListener('click', (ev) => window.__clics.push((ev.target.id || ev.target.className || ev.target.tagName) + '@' + Math.round(performance.now() - window.__etape.t)), true); }"""
AVANT = "() => ({ depuis_etape: Math.round(performance.now() - window.__etape.t), voile: !!document.querySelector('.sourd'), i: window.__etape.i, boutons: [...document.querySelectorAll('#min-actions button')].map(b => b.id).join(',') })"
with sync_playwright() as pw:
    s = S(pw, horloge=False); p = s.ouvrir()
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Cadence 1 s'); p.fill('#ph-duree-0', '1'); p.fill('#ph-duree-1', '1'); p.fill('#prog-tours', '50'); p.select_option('#prog-depart', 'aucun'); p.wait_for_timeout(80)
    p.tap('.feuille [data-action="garder"]'); s.sans_voile()
    def lancer():
        s.sans_voile(); p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(700); p.evaluate(SUIVI); p.wait_for_timeout(300)
    lancer(); lignes = []; c = centre(p, '#btn-min-pause')
    for delai in (965, 970, 975, 980, 983, 986, 989, 992, 995, 998, 965, 970, 975, 980, 983, 986, 989, 992, 995, 998):
        if p.query_selector('#minuteur-cours') is None: lancer(); c = centre(p, '#btn-min-pause')
        p.wait_for_timeout(600)   # loin de ma propre reprise
        n = p.evaluate('window.__etape.n'); p.wait_for_function(f'window.__etape.n > {n}'); t0 = time.time(); p.wait_for_timeout(delai) if delai else None
        a = p.evaluate(AVANT); p.evaluate('window.__clics = []'); p.touchscreen.tap(*c); p.wait_for_timeout(150); m = s.m(); clics = p.evaluate('window.__clics'); etat_apres = (m['i'], m['mot'], m['reste_ms'], m['pause']) if m else None
        lignes.append(dict(delai=delai, depuis_etape=a['depuis_etape'], voile=a['voile'], pris=bool(m and m['pause']), clics=clics, etape=a['i'], apres=etat_apres))
        if m and m['pause']: p.wait_for_timeout(450); p.tap('#btn-min-reprendre'); p.wait_for_function("!window.tir.etat().minuteur.pause")
    for l in lignes: print(l)
    perdus = [l for l in lignes if not l['pris']]
    note(L, 'C3-D5 étapes de 1 s : « Pause » touché 20 fois dans les 40 derniers millièmes de l\'étape ou à l\'instant du changement : tous pris', not perdus, f"pris : {len(lignes) - len(perdus)} sur {len(lignes)} ; perdus : {[(l['delai'], l['depuis_etape'], l['voile'], l['clics']) for l in perdus]}")
    note(L, 'sonde 3 : console', not s.logs, s.logs[:3]); s.fermer()
    sauver('c5-sonde-pause-fin-etape-resultats.json')
