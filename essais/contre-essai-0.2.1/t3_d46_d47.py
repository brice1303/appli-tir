# D46 (ex N3) : distance décimale écrite avec une virgule partout. D47 (ex N4) : boutons de confirmation nommés, un seul armé.
import sys, time
sys.path.insert(0, '/tmp/contre-essai3')
from commun import *

r = {}

def regler(p, clic, distance):
    toucher(p, '.onglets button[data-onglet="reglages"]')
    p.fill('#reg-clic', clic); p.keyboard.press('Tab')
    time.sleep(0.15)
    p.fill('#reg-distance', distance); p.keyboard.press('Tab')
    time.sleep(0.25)
    return {'phrase_clic': texte(p, '#reg-clic-mm'), 'champ_distance': p.input_value('#reg-distance'), 'champ_clic': p.input_value('#reg-clic'),
            'erreur': None if boite(p, '#reg-erreur')['cache'] else texte(p, '#reg-erreur'), 'stocke': stock(p, 'appli-tir.reglages.v1').get('distanceM')}

def serie_avec_echelle(p, tirs):
    toucher(p, '.onglets button[data-onglet="tir"]')
    toucher(p, '#btn-demo')
    attendre_phase(p, 'cadrage')
    toucher(p, '#btn-echelle'); time.sleep(0.15)
    toucher_source(p, 240, 240); time.sleep(0.15)
    toucher_source(p, 336, 240); time.sleep(0.25)
    p.fill('#echelle-mm', '48'); p.keyboard.press('Enter'); time.sleep(0.2)
    toucher(p, '#btn-centre'); time.sleep(0.15)
    toucher_source(p, 250, 232); time.sleep(0.2)
    toucher(p, '#btn-principal')
    attendre_phase(p, 'serie')
    attendre_impacts(p, tirs)
    time.sleep(0.4)
    toucher(p, '#btn-principal')
    attendre_phase(p, 'resultat')
    time.sleep(0.2)

def points_partout(p):
    """Cherche une distance écrite avec un point dans tout ce qui est affiché (textes et zones de texte)."""
    return p.evaluate("""(() => { const t = document.body.innerText + '\\n' + [...document.querySelectorAll('textarea, input[type=text]')].map(e => e.value).join('\\n');
      return [...new Set(t.match(/\\d+\\.\\d+ ?m\\b[^m]?/g) || [])]; })()""")

def boutons_fiche(p):
    return p.evaluate("""['btn-meme-cible','btn-autre-cible','btn-accueil'].map(id => { const b = document.getElementById(id); const q = b.getBoundingClientRect();
      return {id, texte: b.textContent, arme: !!b.dataset.arme, cache: b.hidden, l: Math.round(q.left), r: Math.round(q.right), t: Math.round(q.top), b: Math.round(q.bottom), deborde: b.scrollWidth > b.clientWidth}; }).filter(x => !x.cache)""")

# ================= Passage en français =================
s = Session(permissions=['clipboard-read', 'clipboard-write'])
p = s.page
ouvrir(p, 'tirs=4&intervalle=900&graine=3')
d = {}
d['reglages_12,5'] = regler(p, '0,25', '12,5')
d['reglages_points_affiches'] = points_partout(p)
p.screenshot(path=DOS + 'D46_1_reglages.png')
serie_avec_echelle(p, 4)
d['fiche'] = p.evaluate("document.getElementById('resultat-corps').innerText")
d['fiche_phrase_correction'] = texte(p, '#resultat-corps .correction')
d['texte_coach'] = p.input_value('#resultat-texte')
toucher(p, '#btn-copier'); time.sleep(0.4)
try:
    d['presse_papiers'] = p.evaluate('navigator.clipboard.readText()')
except Exception as e:
    d['presse_papiers'] = 'non lu : ' + str(e)[:120]
d['presse_papiers_identique_au_texte'] = d['presse_papiers'] == d['texte_coach']
d['fiche_points_affiches'] = points_partout(p)
p.screenshot(path=DOS + 'D46_2_fiche.png', full_page=True)

# ---- D47 sur la fiche non enregistrée ----
c = {'au_repos': boutons_fiche(p)}
toucher(p, '#btn-meme-cible'); time.sleep(0.2)
c['apres_appui_meme_cible'] = boutons_fiche(p)
p.screenshot(path=DOS + 'D47_1_meme_cible_arme.png', full_page=True)
time.sleep(0.8)
toucher(p, '#btn-autre-cible'); time.sleep(0.2)
c['puis_appui_autre_cible'] = boutons_fiche(p)
c['largeur_page'] = p.evaluate('document.documentElement.scrollWidth')
p.screenshot(path=DOS + 'D47_2_autre_cible_arme.png', full_page=True)
time.sleep(0.8)
toucher(p, '#btn-meme-cible'); time.sleep(0.2)      # retour sur le premier : un seul appui ne doit que le réarmer
c['puis_appui_meme_cible'] = boutons_fiche(p)
c['phase_apres_ces_trois_appuis'] = etat(p)['phase']
c['tirs_gardes'] = len(etat(p)['impacts'])
r['D47_fiche'] = c

# ---- D46 suite : enregistrer, onglet Séries, rechargement ----
toucher(p, '#btn-enregistrer'); time.sleep(0.3)
toucher(p, '.onglets button[data-onglet="series"]'); time.sleep(0.3)
d['liste_series'] = p.evaluate("[...document.querySelectorAll('#series-liste button')].map(b => b.innerText)")
p.locator('#series-liste button').first.tap(); time.sleep(0.3)
d['detail_correction'] = texte(p, '#detail-corps .correction')
d['detail_texte'] = p.input_value('#detail-texte')
d['detail_points_affiches'] = points_partout(p)
p.screenshot(path=DOS + 'D46_3_detail_serie.png', full_page=True)
p.reload(); p.wait_for_function('window.appliTir && window.appliTir.etat')
toucher(p, '.onglets button[data-onglet="reglages"]'); time.sleep(0.3)
d['apres_rechargement'] = {'champ_distance': p.input_value('#reg-distance'), 'phrase_clic': texte(p, '#reg-clic-mm'), 'points': points_partout(p)}
d['saisie_avec_point_12.5'] = regler(p, '0,25', '12.5')
d['saisie_7,25'] = regler(p, '0,1', '7,25')
d['saisie_entiere_25'] = regler(p, '0,25', '25')
d['saisie_100,5_mrad'] = regler(p, '0,1', '100,5')
r['D46_fr'] = d

# ---- D47 : les autres boutons en deux temps ----
a = {}
regler(p, '0,25', '25')
toucher(p, '.onglets button[data-onglet="tir"]')
toucher(p, '#btn-demo'); attendre_phase(p, 'cadrage')
toucher(p, '#btn-principal'); attendre_phase(p, 'serie'); attendre_impacts(p, 2); time.sleep(0.3)
a['arreter_repos'] = texte(p, '#btn-arreter')
toucher(p, '#btn-arreter'); time.sleep(0.2)
a['arreter_arme'] = texte(p, '#btn-arreter')
a['arreter_phase'] = etat(p)['phase']
p.screenshot(path=DOS + 'D47_3_arreter_arme.png')
p.reload(); p.wait_for_function('window.appliTir && window.appliTir.etat'); time.sleep(0.3)
a['oublier_repos'] = texte(p, '#btn-oublier')
toucher(p, '#btn-oublier'); time.sleep(0.2)
a['oublier_arme'] = texte(p, '#btn-oublier')
a['armes_a_l_accueil'] = p.evaluate("[...document.querySelectorAll('button')].filter(b => b.dataset.arme).map(b => b.id)")
toucher(p, '#btn-reprendre'); attendre_phase(p, 'resultat'); time.sleep(0.2)
a['fiche_reprise_repos'] = boutons_fiche(p)
toucher(p, '#btn-accueil'); time.sleep(0.2)
a['fiche_reprise_arme'] = boutons_fiche(p)
a['armes_sur_fiche_reprise'] = p.evaluate("[...document.querySelectorAll('button')].filter(b => b.dataset.arme).map(b => b.id + ' : ' + b.textContent)")
p.screenshot(path=DOS + 'D47_4_accueil_arme.png', full_page=True)
time.sleep(0.8)
toucher(p, '#btn-accueil'); time.sleep(0.3)
a['apres_confirmation_accueil'] = {'phase': etat(p)['phase'], 'reprise_visible': not boite(p, '#reprise')['cache']}
toucher(p, '.onglets button[data-onglet="series"]'); time.sleep(0.3)
p.locator('#series-liste button').first.tap(); time.sleep(0.3)
a['supprimer_repos'] = texte(p, '#detail-supprimer')
toucher(p, '#detail-supprimer'); time.sleep(0.2)
a['supprimer_arme'] = texte(p, '#detail-supprimer')
r['D47_autres'] = a
journal_fr = list(s.journal)
s.fermer()

# ================= Passage en anglais (là où N3 avait été relevé) =================
s = Session(locale='en-US')
p = s.page
ouvrir(p, 'tirs=3&intervalle=800&graine=5')
e = {'langue': p.evaluate('navigator.language')}
e['reglages_12.5'] = regler(p, '0.25', '12.5')
serie_avec_echelle(p, 3)
e['fiche_phrase_correction'] = texte(p, '#resultat-corps .correction')
e['texte_coach'] = p.input_value('#resultat-texte')
e['points_affiches'] = points_partout(p)
r['D46_en'] = e
sortie('t3_d46_d47', r, {'fr': journal_fr, 'en': s.journal})
s.fermer()
