#!/usr/bin/env python3
"""Ce que coûtent les vignettes avec impacts (1.0 bêta 10) sur une longue liste : temps d'affichage de l'onglet Progression
avec 300 séries de 10 impacts, dans la version donnée et dans la version précédente, à vitesse normale puis processeur ralenti 4 fois.

Usage : python3 essais/mesurer_vignettes.py <dossier de la version précédente> [--ecrire]
Le serveur local doit tourner (npm run servir). Mesure de navigateur d'ordinateur : ce n'est pas un temps d'iPhone.
"""
import json, random, statistics, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

R = Path(__file__).resolve().parent.parent
VERSION = json.loads((R / 'package.json').read_text())['version']
AVANT = Path(sys.argv[1]).resolve()
TEL = dict(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR', service_workers='block')
SERIES, IMPACTS, PASSAGES = 300, 10, 7

SEMER = """async (liste) => {
  const base = await import(new URL('js/base.js', location.href).href);
  for (const x of liste) {
    const t = new Date(), d = new Date(t.getFullYear(), t.getMonth(), t.getDate() - x.ilya, x.heure, x.minute, 0);
    await base.enregistrerSerie({ arme: null, mode: 'direct', simule: false, cible_id: 'c50', photo: null, echelle_mm_px: 0.8, centre_x: 250, centre_y: 230, reperage: 'auto',
      dispersion_mm: x.groupement, biais_x_mm: 0, biais_y_mm: 0, score_total: 80, debut_le: d.toISOString(), fin_le: d.toISOString() }, x.impacts, {});
  }
}"""
MESURER = """() => new Promise((ok) => { const t0 = performance.now();
  const fini = () => { if (document.querySelector('#liste-series [data-serie]')) requestAnimationFrame(() => requestAnimationFrame(() => ok(performance.now() - t0))); else setTimeout(fini, 5); };
  document.querySelector('nav a[href="#/progression"]').click(); fini(); })"""


def jeu():
    alea = random.Random(2027)
    return [{'ilya': i % 150, 'heure': 8 + i % 10, 'minute': i % 60, 'groupement': 40 + i % 50,
             'impacts': [{'xMm': alea.uniform(-45, 45), 'yMm': alea.uniform(-45, 45), 't': None, 'origine': 'detecte', 'points': 8} for _ in range(IMPACTS)]} for i in range(SERIES)]


def mesurer(nav, adresse):
    ctx = nav.new_context(**TEL); p = ctx.new_page()
    p.goto(adresse + '?graine=7'); p.wait_for_function('window.tir && window.tir.etat().route')
    p.wait_for_selector('[data-cible="c50"]'); p.wait_for_function("!document.querySelector('.sourd')"); p.tap('[data-cible="c50"]'); p.wait_for_selector('#btn-changer-cible')
    p.evaluate(SEMER, jeu())
    cdp = ctx.new_cdp_session(p)
    vu = {}
    for nom, frein in (('normal', 1), ('ralenti 4 fois', 4)):
        temps = []
        for _ in range(PASSAGES):
            p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#btn-changer-cible'); p.wait_for_function("!document.querySelector('.sourd')")
            cdp.send('Emulation.setCPUThrottlingRate', {'rate': frein})
            temps.append(p.evaluate(MESURER))
            cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
        vu[nom] = {'mediane_ms': round(statistics.median(temps)), 'min_ms': round(min(temps)), 'max_ms': round(max(temps))}
    vu['lignes'] = p.evaluate("document.querySelectorAll('#liste-series [data-serie]').length")
    vu['impacts_dessines'] = p.evaluate("document.querySelectorAll('#liste-series .vignette svg circle[fill=\"var(--c-impact)\"]').length")
    vu['version'] = p.evaluate("window.tir.version")
    ctx.close()
    return vu


serveur = subprocess.Popen([sys.executable, '-m', 'http.server', '8093', '--bind', '127.0.0.1'], cwd=AVANT.parent, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1)
    with sync_playwright() as jeu_pw:
        nav = jeu_pw.chromium.launch()
        avant = mesurer(nav, f'http://localhost:8093/{AVANT.name}/')
        apres = mesurer(nav, 'http://localhost:8090/app/')
        nav.close()
finally:
    serveur.terminate(); serveur.wait(timeout=10)
bilan = {'date': time.strftime('%Y-%m-%d'), 'navigateur': 'Chromium (Playwright), format téléphone 390 × 844, ordinateur d\'essai', 'series': SERIES, 'impacts_par_serie': IMPACTS,
         'passages': PASSAGES, 'avant': avant, 'apres': apres}
print(json.dumps(bilan, ensure_ascii=False, indent=1))
if '--ecrire' in sys.argv:
    (R / 'essais' / 'mesure-vignettes.json').write_text(json.dumps(bilan, ensure_ascii=False, indent=1) + '\n')
