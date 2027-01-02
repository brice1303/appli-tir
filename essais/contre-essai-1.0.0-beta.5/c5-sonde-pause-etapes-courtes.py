# CINQUIÈME CONTRÔLE, sonde : programme aux étapes d'une seconde. Pour chaque toucher sur « Pause » : depuis combien de temps l'étape a changé,
# depuis combien de temps j'ai moi-même touché « Reprendre » (les boutons changent alors : garde annoncée), voile posé ou non, pris ou non.
import sys, importlib.util, time, random
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c5o', 'c5-outils.py')
from c5o import *
L = 'sonde-pause'
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
SUIVI = """() => { window.__etape = { i: null, t: performance.now() }; setInterval(() => { const m = window.tir.etat().minuteur; if (m && m.i !== window.__etape.i) window.__etape = { i: m.i, t: performance.now() }; }, 10); }"""
AVANT = "() => ({ depuis_etape: Math.round(performance.now() - window.__etape.t), voile: !!document.querySelector('.sourd') })"
random.seed(11)
with sync_playwright() as pw:
    s = S(pw, horloge=False); p = s.ouvrir()
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Cadence 1 s'); p.fill('#ph-duree-0', '1'); p.fill('#ph-duree-1', '1'); p.fill('#prog-tours', '50')   # 80 tours : la feuille ne se fermait pas (mon premier essai)
    p.select_option('#prog-depart', 'aucun'); p.wait_for_timeout(80)
    p.tap('.feuille [data-action="garder"]'); s.sans_voile(); p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(700); p.evaluate(SUIVI); p.wait_for_timeout(300)
    lignes = []; t_reprise = time.time() - 10
    # 16 touchers posés au moins 450 ms après ma propre reprise (aucun bouton ne vient de changer), 8 posés 100 à 330 ms après (les boutons viennent de changer)
    for k in range(24):
        apres_reprise = random.randint(450, 1900) if k < 16 else random.randint(100, 330)
        p.wait_for_timeout(max(0, apres_reprise - (time.time() - t_reprise) * 1000)); c = centre(p, '#btn-min-pause'); a = p.evaluate(AVANT); d = round((time.time() - t_reprise) * 1000); p.touchscreen.tap(*c); p.wait_for_timeout(120); pris = s.m()['pause']
        lignes.append(dict(n=k + 1, depuis_ma_reprise=d if d < 5000 else None, depuis_etape=a['depuis_etape'], voile=a['voile'], pris=pris))
        if pris: p.wait_for_timeout(450); p.tap('#btn-min-reprendre'); p.wait_for_function("!window.tir.etat().minuteur.pause"); t_reprise = time.time()
    for l in lignes: print(l)
    loin = lignes[:16]; pres = lignes[16:]
    note(L, 'C3-D5 étapes de 1 s : « Pause » touché 16 fois à des instants quelconques de l\'étape, aucun bouton ne venant de changer : les 16 sont pris', all(l['pris'] for l in loin), f"pris : {sum(1 for l in loin if l['pris'])} sur 16 ; instants dans l'étape (ms) : {[l['depuis_etape'] for l in loin]} ; voile posé au moment du toucher : {sum(1 for l in loin if l['voile'])} fois")
    note(L, 'étapes de 1 s : « Pause » touché 100 à 330 ms après ma propre reprise (les boutons viennent de changer) : combien sont pris ?', 'constat', f"pris : {sum(1 for l in pres if l['pris'])} sur 8 ; délais après la reprise (ms) : {[l['depuis_ma_reprise'] for l in pres]}")
    note(L, 'sonde : console', not s.logs, s.logs[:3]); s.fermer()
    sauver('c5-sonde-pause-etapes-courtes-resultats.json')
