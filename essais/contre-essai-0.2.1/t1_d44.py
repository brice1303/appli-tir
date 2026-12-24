# D44 (ex N1) : une série interrompue proposée à la reprise ne doit plus être écrasée par une nouvelle série.
import sys, time
sys.path.insert(0, '/tmp/contre-essai3')
from commun import *

BROUILLON, SERIES = 'appli-tir.brouillon.v1', 'appli-tir.series.v1'
r = {}
s = Session()
p = s.page

def serie_interrompue(note):
    """Série de 5 tirs simulés, terminée mais non enregistrée, avec une note, puis rechargement."""
    ouvrir(p, 'tirs=5&intervalle=900&graine=3')
    toucher(p, '#btn-demo')
    attendre_phase(p, 'cadrage')
    toucher(p, '#btn-principal')
    attendre_phase(p, 'serie')
    attendre_impacts(p, 5)
    time.sleep(0.4)
    toucher(p, '#btn-principal')
    attendre_phase(p, 'resultat')
    p.fill('#resultat-notes', note)
    time.sleep(0.2)
    b = stock(p, BROUILLON)
    p.reload()
    p.wait_for_function('window.appliTir && window.appliTir.etat')
    time.sleep(0.3)
    return b

# --- A. Le cas de N1 : reprise proposée, on appuie sur « Essayer sur une cible simulée » ---
b0 = serie_interrompue('Vent de gauche')
a = {'brouillon_avant': {'tirs': len(b0['impacts']), 'notes': b0['notes']},
     'reprise_visible': not boite(p, '#reprise')['cache'], 'reprise_texte': texte(p, '#reprise-texte'),
     'series_avant': len((stock(p, SERIES) or {}).get('series', []))}
p.screenshot(path=DOS + 'D44_1_reprise_proposee.png')
toucher(p, '#btn-demo')
time.sleep(0.25)
a['message_apres_appui'] = message(p)
a['phase_apres_appui'] = etat(p)['phase']
p.screenshot(path=DOS + 'D44_2_message_rangement.png')
st = stock(p, SERIES)
a['series_apres_appui'] = [{'tirs': len(x['impacts']), 'notes': x.get('notes'), 'date': x.get('date')} for x in st['series']]
a['impacts_identiques_au_brouillon'] = [(round(m['x'], 3), round(m['y'], 3)) for m in st['series'][0]['impacts']] == [(round(m['x'], 3), round(m['y'], 3)) for m in b0['impacts']]
a['brouillon_apres_appui'] = stock(p, BROUILLON)
toucher(p, '#btn-principal')
attendre_phase(p, 'serie')
attendre_impacts(p, 2)
time.sleep(0.3)
b2 = stock(p, BROUILLON)
a['brouillon_pendant_nouvelle_serie'] = {'tirs': len(b2['impacts']), 'notes': b2['notes']} if b2 else None
st = stock(p, SERIES)
a['series_pendant_nouvelle_serie'] = [{'tirs': len(x['impacts']), 'notes': x.get('notes')} for x in st['series']]
toucher(p, '.onglets button[data-onglet="series"]')
time.sleep(0.3)
a['liste_series'] = p.evaluate("[...document.querySelectorAll('#series-liste button')].map(b => b.innerText)")
p.locator('#series-liste button').first.tap()
time.sleep(0.3)
a['detail_titre'] = texte(p, '#detail-titre')
a['detail_notes'] = texte(p, '#detail-notes')
a['detail_tirs'] = p.evaluate("document.querySelector('#detail-corps dd').innerText")
p.screenshot(path=DOS + 'D44_3_serie_rangee_detail.png')
toucher(p, '.onglets button[data-onglet="tir"]')
time.sleep(0.3)
e = etat(p)
a['nouvelle_serie_toujours_en_cours'] = {'phase': e['phase'], 'tirs': len(e['impacts'])}
r['A_cible_simulee'] = a

# --- B. Même attente, mais « Ouvrir la caméra » sans caméra disponible (Chromium sans écran, pas de caméra) ---
p.evaluate('localStorage.clear()')
b0 = serie_interrompue('Note B')
c = {'reprise_texte': texte(p, '#reprise-texte')}
toucher(p, '#btn-camera')
time.sleep(1.5)
c['phase'] = etat(p)['phase']
c['bandeau'] = None if boite(p, '#bandeau')['cache'] else texte(p, '#bandeau-texte')
c['reprise_encore_visible'] = not boite(p, '#reprise')['cache']
st = stock(p, SERIES)
c['series'] = [{'tirs': len(x['impacts']), 'notes': x.get('notes')} for x in (st or {}).get('series', [])]
c['brouillon'] = (lambda b: {'tirs': len(b['impacts'])} if b else None)(stock(p, BROUILLON))
p.screenshot(path=DOS + 'D44_4_camera_absente.png')
r['B_camera_absente'] = c

# --- C. Stockage plein : la série ne peut pas être rangée ; elle ne doit pas être écrasée pour autant ---
p.evaluate('localStorage.clear()')
b0 = serie_interrompue('Note C')
plein = p.evaluate("""(() => { let bloc = 'x'.repeat(1024 * 1024), n = 0;
  try { for (;;) { localStorage.setItem('remplissage' + n, bloc); n++; } } catch (e) {}
  let petit = 'x'.repeat(1024), m = 0;
  try { for (;;) { localStorage.setItem('reste' + m, petit); m++; } } catch (e) {}
  let un = 0; try { for (;;) { localStorage.setItem('u' + un, 'x'.repeat(40)); un++; } } catch (e) {}
  return {mo: n, ko: m, petits: un}; })()""")
d = {'remplissage': plein}
toucher(p, '#btn-demo')
time.sleep(0.4)
d['phase'] = etat(p)['phase']
d['bandeau'] = None if boite(p, '#bandeau')['cache'] else texte(p, '#bandeau-texte')
d['message'] = message(p)
d['brouillon_tirs'] = (lambda b: len(b['impacts']) if b else None)(stock(p, BROUILLON))
d['series'] = len((stock(p, SERIES) or {}).get('series', []))
d['reprise_visible'] = not boite(p, '#reprise')['cache']
p.screenshot(path=DOS + 'D44_5_stockage_plein.png')
r['C_stockage_plein'] = d

sortie('t1_d44', r, s.journal)
s.fermer()
