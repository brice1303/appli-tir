# D48 (reste du défaut 22) : au cadrage, hors pointage, les flèches déplacent le cadre, avec butée.
# D50 (reste du défaut 9) : en 320 x 568, au cadrage, les deux boutons de repère sont visibles sans défiler.
import sys, time
sys.path.insert(0, '/tmp/contre-essai3')
from commun import *

r = {}

def tab_jusqua(p, cond, maxi=60, arriere=False):
    for i in range(maxi):
        if p.evaluate(f"(() => {{ const a = document.activeElement; return !!(a && ({cond})); }})()"):
            return i
        p.keyboard.press('Shift+Tab' if arriere else 'Tab')
    raise RuntimeError('non atteint au clavier : ' + cond)

def zone(p):
    z = etat(p)['zone']
    return {k: round(v, 2) for k, v in z.items()}

# ================= D48 =================
s = Session()
p = s.page
ouvrir(p, 'tirs=6&intervalle=900&graine=3')
tab_jusqua(p, "a.id === 'btn-demo'"); p.keyboard.press('Enter'); attendre_phase(p, 'cadrage')
d = {'zone_au_depart': zone(p), 'source': [etat(p)['largeur'], etat(p)['hauteur']]}
tab_jusqua(p, "a.id === 'zone-taille'")
p.keyboard.press('Home')
for _ in range(20): p.keyboard.press('ArrowRight')
time.sleep(0.2)
d['zone_apres_reglage_taille_40pc'] = zone(p)
tab_jusqua(p, "a.id === 'calque'", arriere=True)
d['contour_du_focus_sur_l_image'] = p.evaluate("(() => { const c = getComputedStyle(document.getElementById('calque')); return c.outlineStyle + ' ' + c.outlineWidth + ' ' + c.outlineColor; })()")
p.screenshot(path=DOS + 'D48_1_avant_fleches.png')
y0 = p.evaluate('window.scrollY')
for _ in range(6): p.keyboard.press('ArrowRight')
for _ in range(3): p.keyboard.press('ArrowDown')
time.sleep(0.2)
d['apres_6_droite_3_bas'] = zone(p)
p.screenshot(path=DOS + 'D48_2_apres_fleches.png')
p.keyboard.press('ArrowLeft'); p.keyboard.press('ArrowUp'); time.sleep(0.1)
d['puis_1_gauche_1_haut'] = zone(p)
p.keyboard.press('Shift+ArrowRight'); time.sleep(0.1)
d['puis_Maj_droite'] = zone(p)
for _ in range(40): p.keyboard.press('Shift+ArrowLeft')
for _ in range(40): p.keyboard.press('Shift+ArrowUp')
time.sleep(0.1)
d['butee_haut_gauche'] = zone(p)
for _ in range(40): p.keyboard.press('Shift+ArrowRight')
for _ in range(40): p.keyboard.press('Shift+ArrowDown')
time.sleep(0.1)
d['butee_bas_droite'] = zone(p)
for _ in range(200): p.keyboard.press('ArrowRight')
d['butee_apres_200_petits_pas'] = zone(p)
d['defilement_page_avant_apres'] = [y0, p.evaluate('window.scrollY')]
p.screenshot(path=DOS + 'D48_3_butee_bas_droite.png')
# En pointage, les flèches ne doivent pas déplacer le cadre.
tab_jusqua(p, "a.id === 'btn-centre'"); p.keyboard.press('Enter'); time.sleep(0.1)
tab_jusqua(p, "a.id === 'calque'", arriere=True)
z1 = zone(p)
for _ in range(5): p.keyboard.press('ArrowLeft')
d['en_pointage_zone_inchangee'] = zone(p) == z1
d['en_pointage_curseur'] = etat(p)['curseur']
p.keyboard.press('Escape'); time.sleep(0.1)
d['mode_apres_Echap'] = etat(p)['mode']
if etat(p)['mode']:
    p.keyboard.press('Enter'); time.sleep(0.2)
# Zone placée au clavier sur des pas non entiers, puis série : la détection suit-elle ?
tab_jusqua(p, "a.id === 'zone-taille'")
p.keyboard.press('Home')
for _ in range(60): p.keyboard.press('ArrowRight')       # 80 %
tab_jusqua(p, "a.id === 'calque'", arriere=True)
for _ in range(3): p.keyboard.press('ArrowRight')
for _ in range(2): p.keyboard.press('ArrowUp')
time.sleep(0.1)
zs = etat(p)['zone']
d['zone_pour_la_serie'] = zs
tab_jusqua(p, "a.id === 'btn-principal'"); p.keyboard.press('Enter')
attendre_phase(p, 'serie')
z2 = etat(p)['zone']
tab_jusqua(p, "a.id === 'calque'", arriere=True)
for _ in range(4): p.keyboard.press('ArrowRight')
d['en_serie_zone_inchangee'] = etat(p)['zone'] == z2
time.sleep(7.5)
e = etat(p)
ver = e['verite'] or []
dedans = [v for v in ver if zs['x'] + 8 <= v['x'] <= zs['x'] + zs['c'] - 8 and zs['y'] + 8 <= v['y'] <= zs['y'] + zs['c'] - 8]
d['serie'] = {'tirs_programmes': len(ver), 'dans_la_zone_a_8px_du_bord': len(dedans), 'comptes': len(e['impacts']),
              'ecart_max_px': round(max([min(math.hypot(m['x'] - v['x'], m['y'] - v['y']) for v in ver) for m in e['impacts']] or [0]), 2)}
p.screenshot(path=DOS + 'D48_4_serie_zone_clavier.png')
r['D48'] = d
j48 = list(s.journal)
s.fermer()

# ================= D50 =================
def releve_320(p):
    return p.evaluate("""(() => { const H = innerHeight, W = innerWidth; const out = {ecran: [W, H], defilement: scrollY, hauteur_page: document.documentElement.scrollHeight};
      for (const id of ['calque', 'btn-echelle', 'btn-centre', 'btn-principal', 'zone-taille', 'reperes']) { const e = document.getElementById(id); const q = e.getBoundingClientRect();
        const pts = [[(q.left + q.right) / 2, (q.top + q.bottom) / 2], [q.left + 3, q.top + 3], [q.right - 3, q.top + 3], [q.left + 3, q.bottom - 3], [q.right - 3, q.bottom - 3]];
        const dessus = pts.map(([x, y]) => { const t = document.elementFromPoint(x, y); return t ? (t.id || t.tagName) : 'hors écran'; });
        out[id] = {haut: Math.round(q.top * 10) / 10, bas: Math.round(q.bottom * 10) / 10, gauche: Math.round(q.left), droite: Math.round(q.right), dans_l_ecran: q.top >= 0 && q.bottom <= H && q.left >= 0 && q.right <= W,
                   au_dessus_aux_5_points: dessus, texte: (e.textContent || '').trim().slice(0, 40)}; }
      const nav = document.querySelector('.onglets').getBoundingClientRect(); out.barre_onglets_haut = nav.top; return out; })()""")

d = {}
s = Session(largeur=320, hauteur=568)
p = s.page
ouvrir(p, 'tirs=3&intervalle=900&graine=3')
toucher(p, '#btn-demo'); attendre_phase(p, 'cadrage'); time.sleep(0.4)
d['cible_simulee_au_repos'] = releve_320(p)
p.screenshot(path=DOS + 'D50_1_320_cadrage_simulee.png')
# Appuis aux coordonnées brutes, sans défilement par l'outil.
q = boite(p, '#btn-centre'); p.touchscreen.tap((q['l'] + q['r']) / 2, (q['t'] + q['b']) / 2); time.sleep(0.2)
d['appui_brut_sur_Pointer_le_centre'] = {'mode': etat(p)['mode'], 'defilement': p.evaluate('scrollY')}
q = boite(p, '#btn-centre'); p.touchscreen.tap((q['l'] + q['r']) / 2, (q['t'] + q['b']) / 2); time.sleep(0.2)
q = boite(p, '#btn-echelle'); p.touchscreen.tap((q['l'] + q['r']) / 2, (q['t'] + q['b']) / 2); time.sleep(0.2)
d['appui_brut_sur_Etalonner'] = {'mode': etat(p)['mode'], 'defilement': p.evaluate('scrollY')}
q = boite(p, '#btn-echelle'); p.touchscreen.tap((q['l'] + q['r']) / 2, (q['t'] + q['b']) / 2); time.sleep(0.2)
# Une fois l'échelle et le centre réglés, les libellés s'allongent : toujours visibles ?
toucher(p, '#btn-echelle'); time.sleep(0.15)
toucher_source(p, 240, 240); time.sleep(0.15); toucher_source(p, 336, 240); time.sleep(0.25)
p.fill('#echelle-mm', '4,8'); p.keyboard.press('Enter'); time.sleep(0.2)
toucher(p, '#btn-centre'); time.sleep(0.15); toucher_source(p, 240, 240); time.sleep(0.3)
p.evaluate('window.scrollTo(0, 0)'); time.sleep(0.2)
d['cible_simulee_reperes_regles'] = releve_320(p)
p.screenshot(path=DOS + 'D50_2_320_reperes_regles.png')
j50 = list(s.journal)
s.fermer()

# Même relevé avec la caméra factice de Chromium (image plus large que haute, réglages de caméra en plus).
s = Session(largeur=320, hauteur=568, permissions=['camera'], args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
p = s.page
ouvrir(p)
try:
    toucher(p, '#btn-camera'); attendre_phase(p, 'cadrage'); time.sleep(0.8)
    d['camera_factice_au_repos'] = releve_320(p)
    d['camera_factice_source'] = [etat(p)['largeur'], etat(p)['hauteur']]
    p.screenshot(path=DOS + 'D50_3_320_cadrage_camera_factice.png')
except Exception as ex:
    d['camera_factice_au_repos'] = 'non lancé : ' + str(ex)[:200]
r['D50'] = d
sortie('t4_d48_d50', r, {'d48': j48, 'd50_simulee': j50, 'd50_camera': s.journal})
s.fermer()
