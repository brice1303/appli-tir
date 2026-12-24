# D45 (ex N2) : au clavier, le focus ne doit plus retomber sur la page (BODY).
# Tout est fait au clavier : Tab pour atteindre, Entrée ou Espace pour actionner. Aucun appel à focus().
import sys, time
sys.path.insert(0, '/tmp/contre-essai3')
from commun import *

r = {}
s = Session()
p = s.page

def tab_jusqua(cond, maxi=60, arriere=False):
    """Appuie sur Tab jusqu'à ce que l'élément actif vérifie la condition JS (a = élément actif)."""
    for i in range(maxi):
        if p.evaluate(f"(() => {{ const a = document.activeElement; return !!(a && ({cond})); }})()"):
            return i
        p.keyboard.press('Shift+Tab' if arriere else 'Tab')
    raise RuntimeError('élément non atteint au clavier : ' + cond + ' ; actif = ' + str(focus(p)))

def releve(delais=(0.05, 0.3, 1.0)):
    out, t = [], 0
    for d in delais:
        time.sleep(d - t); t = d
        f = focus(p)
        out.append(f"{f['balise']}#{f['id'] or ''} « {f['texte'][:32]} »" + (f" [puce de #{f['parent']}, pressée={f['presse']}]" if f['parent'] == 'bande' else ''))
    return out

def pointer_clavier(droite, bas, shift_droite=0):
    tab_jusqua("a.id === 'calque'")
    for _ in range(shift_droite): p.keyboard.press('Shift+ArrowRight')
    for _ in range(droite): p.keyboard.press('ArrowRight')
    for _ in range(bas): p.keyboard.press('ArrowDown')
    p.keyboard.press('Enter')

def relancer_echelle(cle):
    """Entrée là où se trouve le focus : s'il est bien revenu sur le bouton d'échelle, l'étalonnage repart."""
    p.keyboard.press('Enter')
    time.sleep(0.2)
    m = etat(p)['mode']
    r[cle] = m
    if m != 'echelle1':
        tab_jusqua("a.id === 'btn-echelle'", arriere=True)
        p.keyboard.press('Enter')
        time.sleep(0.2)

ouvrir(p, 'tirs=3&intervalle=1000&graine=3')
tab_jusqua("a.id === 'btn-demo'")
p.keyboard.press('Enter')
attendre_phase(p, 'cadrage')
r['focus_apres_cible_simulee'] = releve((0.05, 0.3))

# --- a1. Échelle validée par Entrée dans le champ (cadrage) ---
tab_jusqua("a.id === 'btn-echelle'", arriere=True)
p.keyboard.press('Enter')
pointer_clavier(0, 0)                    # premier repère au centre de la zone
p.keyboard.press('Shift+ArrowRight'); p.keyboard.press('Shift+ArrowRight'); p.keyboard.press('Shift+ArrowRight'); p.keyboard.press('Shift+ArrowRight')
p.keyboard.press('Enter')                # second repère
time.sleep(0.2)
r['a1_focus_apres_second_repere'] = releve((0.05,))
p.keyboard.type('48')
p.keyboard.press('Enter')
r['a1_focus_apres_Entree_dans_le_champ'] = releve()
e = etat(p)
r['a1_echelle'] = {'mmParPixel': e['mmParPixel'], 'points': e['pointsEchelle'], 'bouton': texte(p, '#btn-echelle'), 'formulaire_cache': boite(p, '#form-echelle')['cache']}
p.screenshot(path=DOS + 'D45_1_apres_valider_echelle.png')

# --- a2. Échelle validée par le bouton « Valider l'échelle » (Tab puis Espace) ---
relancer_echelle('a2_mode_apres_Entree_sans_bouger_le_focus')
pointer_clavier(0, 0)
for _ in range(3): p.keyboard.press('Shift+ArrowRight')
p.keyboard.press('Enter')
time.sleep(0.2)
p.keyboard.type('36')
tab_jusqua("a.id === 'echelle-valider'")
p.keyboard.press('Space')
r['a2_focus_apres_bouton_Valider'] = releve()
r['a2_echelle'] = etat(p)['mmParPixel']

# --- a3. « Abandonner » dans le formulaire ---
relancer_echelle('a3_mode_apres_Entree_sans_bouger_le_focus')
pointer_clavier(0, 0)
for _ in range(3): p.keyboard.press('Shift+ArrowRight')
p.keyboard.press('Enter')
time.sleep(0.2)
tab_jusqua("a.id === 'echelle-abandon'")
p.keyboard.press('Enter')
r['a3_focus_apres_Abandonner'] = releve()

# --- Référence, série de 3 tirs ---
tab_jusqua("a.id === 'btn-principal'")
p.keyboard.press('Enter')
attendre_phase(p, 'serie')
attendre_impacts(p, 3)
time.sleep(0.5)
r['focus_en_serie'] = releve((0.05,))

# --- a4. Échelle validée en pleine série ---
tab_jusqua("a.id === 'btn-echelle'", arriere=True)
p.keyboard.press('Enter')
time.sleep(0.2)
pointer_clavier(0, 0)
for _ in range(4): p.keyboard.press('Shift+ArrowRight')
p.keyboard.press('Enter')
time.sleep(0.2)
p.keyboard.type('48')
p.keyboard.press('Enter')
r['a4_focus_apres_Valider_en_serie'] = releve()

# --- b. Choix d'un tir dans la bande ---
tab_jusqua("a.parentElement && a.parentElement.parentElement && a.parentElement.parentElement.id === 'bande' && a.textContent === '2'")
p.keyboard.press('Enter')
r['b1_focus_apres_choix_tir2_Entree'] = releve()
r['b1_bouton_retrait'] = texte(p, '#btn-annuler')
r['b1_selection'] = etat(p)['selection']
p.screenshot(path=DOS + 'D45_2_puce_choisie.png')
p.keyboard.press('Tab')
p.keyboard.press('Space')
r['b2_focus_apres_choix_tir3_Espace'] = releve()
r['b2_bouton_retrait'] = texte(p, '#btn-annuler')
p.keyboard.press('Space')
r['b3_focus_apres_dechoix_tir3'] = releve()
r['b3_bouton_retrait'] = texte(p, '#btn-annuler')
p.keyboard.press('Shift+Tab'); p.keyboard.press('Shift+Tab')
p.keyboard.press('Enter')
r['b4_focus_apres_choix_tir1'] = releve()
r['b4_bouton_retrait'] = texte(p, '#btn-annuler')

# --- c. Retrait : tir choisi, puis jusqu'à ce qu'il n'y ait plus rien ---
tab_jusqua("a.id === 'btn-annuler'")
p.keyboard.press('Enter')
r['c1_focus_apres_retrait_tir1'] = releve()
r['c1_tirs'] = len(etat(p)['impacts'])
r['c1_message'] = message(p)
p.keyboard.press('Enter')
r['c2_focus_apres_retrait_dernier'] = releve()
r['c2_tirs'] = len(etat(p)['impacts'])
p.keyboard.press('Enter')
r['c3_focus_quand_plus_rien_a_retirer'] = releve()
r['c3_tirs'] = len(etat(p)['impacts'])
r['c3_bouton_retrait_desactive'] = p.evaluate("document.getElementById('btn-annuler').disabled")
p.screenshot(path=DOS + 'D45_3_plus_rien_a_retirer.png')
time.sleep(4)
r['c4_tirs_4s_apres'] = len(etat(p)['impacts'])

sortie('t2_d45', r, s.journal)
s.fermer()
