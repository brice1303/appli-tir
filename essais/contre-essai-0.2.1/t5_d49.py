# D49 (reste du défaut 25) : sur un groupement serré, les numéros ne se recouvrent plus sur l'image.
# Mesure indépendante de l'appli : on écoute ce que la page écrit vraiment sur le calque (fillText), image par image.
import sys, time, itertools
sys.path.insert(0, '/tmp/contre-essai3')
from commun import *

ECOUTE = """(() => { const P = CanvasRenderingContext2D.prototype; const ft = P.fillText, cr = P.clearRect; window.__etq = {};
  P.clearRect = function (...a) { if (this.canvas && this.canvas.id === 'calque') window.__etq = {}; return cr.apply(this, a); };
  P.fillText = function (t, x, y, ...r) { if (this.canvas && this.canvas.id === 'calque' && /^\\d+$/.test(String(t))) window.__etq[String(t)] = {x, y, police: this.font}; return ft.call(this, t, x, y, ...r); }; })()"""

def mesure(p):
    """Numéros réellement écrits sur l'image : écart minimal entre deux numéros, en pixels d'écran (pastille : 18 px de diamètre)."""
    etq = p.evaluate('window.__etq')
    b = boite_calque(p)
    k = b['cw'] / b['w']
    pts = {n: (v['x'] / k, v['y'] / k) for n, v in etq.items()}
    paires = sorted(((math.hypot(a[0] - c[0], a[1] - c[1]), i, j) for (i, a), (j, c) in itertools.combinations(pts.items(), 2)))
    imp = [(m['x'] / k, m['y'] / k) for m in etat(p)['impacts']]
    etendue = max([math.hypot(a[0] - c[0], a[1] - c[1]) for a, c in itertools.combinations(imp, 2)] or [0])
    hors = [n for n, (x, y) in pts.items() if x < 9 or y < 9 or x > b['w'] - 9 or y > b['h'] - 9]
    police = next(iter(etq.values()))['police'] if etq else None
    return {'numeros_ecrits': len(pts), 'impacts': len(imp), 'etendue_du_groupement_px_ecran': round(etendue, 1), 'px_source_par_px_ecran': round(k, 3),
            'ecart_min_entre_numeros_px_ecran': round(paires[0][0], 2) if paires else None, 'paire_la_plus_proche': paires[0][1:] if paires else None,
            'paires_a_moins_de_18_px': [(i, j, round(d, 1)) for d, i, j in paires if d < 18], 'numeros_coupes_par_le_bord': hors, 'police': police,
            'taille_image_ecran': [round(b['w']), round(b['h'])]}

def capture_image(p, nom):
    b = boite_calque(p)
    p.screenshot(path=DOS + nom, clip={'x': b['l'], 'y': b['t'], 'width': b['w'], 'height': b['h']})

def groupe_serre(p, centre, decalages):
    for dx, dy in decalages:
        toucher(p, '#btn-ajouter'); time.sleep(0.12)
        toucher_source(p, centre[0] + dx, centre[1] + dy); time.sleep(0.15)

SERRE = [(0, 0), (5, 3), (-4, 6), (3, -5), (-6, -3), (1, 7), (0, 0), (8, -1)]
r, journaux = {}, {}

for nom, (L, H) in {'portrait_390x844': (390, 844), 'paysage_844x390': (844, 390), 'petit_320x568': (320, 568)}.items():
    s = Session(largeur=L, hauteur=H, init=ECOUTE)
    p = s.page
    d = {}
    # A. Groupement serré posé à la main : 8 impacts dans un rayon de 8 px de la source, dont deux au même endroit.
    ouvrir(p, 'tirs=0&graine=3')
    toucher(p, '#btn-demo'); attendre_phase(p, 'cadrage')
    toucher(p, '#btn-principal'); attendre_phase(p, 'serie'); time.sleep(0.3)
    groupe_serre(p, (240, 240), SERRE)
    time.sleep(0.4)
    d['A_serre_au_centre'] = mesure(p)
    capture_image(p, f'D49_{nom}_A_serre_centre.png')
    if nom == 'portrait_390x844':
        p.screenshot(path=DOS + 'D49_portrait_ecran_entier.png')
        # Un tir choisi dans la bande : toujours lisible ?
        p.locator('#bande button').nth(2).tap(); time.sleep(0.3)
        d['A_avec_tir_3_choisi'] = mesure(p)
        capture_image(p, f'D49_{nom}_A_tir3_choisi.png')
        p.locator('#bande button').nth(2).tap(); time.sleep(0.2)
    # B. Le même groupement dans un coin de l'image : les numéros sortent-ils du cadre ?
    for _ in range(len(SERRE)):
        toucher(p, '#btn-annuler'); time.sleep(0.08)
    groupe_serre(p, (12, 10), SERRE[:5])
    time.sleep(0.4)
    d['B_serre_dans_le_coin'] = mesure(p)
    capture_image(p, f'D49_{nom}_B_serre_coin.png')
    if nom == 'portrait_390x844':
        # Tracé de la fiche pour ce groupement (hors affirmation D49, relevé pour mémoire).
        for _ in range(5):
            toucher(p, '#btn-annuler'); time.sleep(0.08)
        groupe_serre(p, (240, 240), SERRE)
        groupe_serre(p, (60, 420), [(0, 0)])     # un tir isolé loin du paquet : le tracé ne peut plus zoomer sur le paquet
        toucher(p, '#btn-principal'); attendre_phase(p, 'resultat'); time.sleep(0.3)
        d['fiche_trace'] = p.evaluate("""(() => { const sv = document.querySelector('#resultat-corps svg'); const q = sv.getBoundingClientRect(); const e = q.width / 300;
          const t = [...sv.querySelectorAll('text')].filter(x => /^\\d+$/.test(x.textContent)).map(x => [x.textContent, +x.getAttribute('x') * e, +x.getAttribute('y') * e]);
          let min = 1e9, paire = null, n = 0; for (let i = 0; i < t.length; i++) for (let j = i + 1; j < t.length; j++) { const d = Math.hypot(t[i][1] - t[j][1], t[i][2] - t[j][2]); if (d < 18 * e) n++; if (d < min) { min = d; paire = [t[i][0], t[j][0]]; } }
          return {numeros: t.length, ecart_min_px_ecran: Math.round(min * 10) / 10, diametre_pastille_px_ecran: Math.round(18 * e * 10) / 10, paire, paires_qui_se_recouvrent: n}; })()""")
        p.locator('#resultat-corps svg').screenshot(path=DOS + 'D49_fiche_trace_serre.png')
    # C. Série simulée dense : 20 tirs, graine 3 (la graine de la capture de la 0.2.0).
    p.evaluate('localStorage.clear()')
    ouvrir(p, 'tirs=20&intervalle=450&graine=3')
    toucher(p, '#btn-demo'); attendre_phase(p, 'cadrage')
    toucher(p, '#btn-principal'); attendre_phase(p, 'serie')
    time.sleep(2.6)
    d['C_simulee_apres_4_a_6_tirs'] = mesure(p)
    capture_image(p, f'D49_{nom}_C_simulee_debut.png')
    time.sleep(8.2)
    d['C_simulee_20_tirs'] = mesure(p)
    capture_image(p, f'D49_{nom}_C_simulee_20.png')
    r[nom] = d
    journaux[nom] = list(s.journal)
    s.fermer()

sortie('t5_d49', r, journaux)
