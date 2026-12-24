# Étape 11 refaite seule : navigateur relancé sur le même profil (celui du parcours), accès réseau mort (rien n'écoute sur 127.0.0.1:9).
import sys, time
sys.path.insert(0, '/tmp/contre-essai3')
from commun import *
from playwright.sync_api import sync_playwright
PROFIL = '/tmp/contre-essai3/profil-parcours'
r, journal = {}, []
pw = sync_playwright().start()
c2 = pw.chromium.launch_persistent_context(PROFIL, proxy={'server': 'http://127.0.0.1:9'}, viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='fr-FR', device_scale_factor=2)
c2.set_default_timeout(15000)
q = c2.new_page()
q.on('console', lambda m: journal.append({'type': 'console.' + m.type, 'texte': m.text}) if m.type in ('error', 'warning') else None)
q.on('pageerror', lambda e: journal.append({'type': 'exception', 'texte': str(e)}))
for nom, url in (('adresse_nue', BASE), ('index_avec_parametres', BASE + 'index.html?tirs=3&intervalle=900&graine=3')):
    try:
        rep = q.goto(url, timeout=12000)
        q.wait_for_function('window.appliTir && window.appliTir.etat', timeout=8000)
        r[nom] = {'ouverte': True, 'http': rep.status if rep else None, 'depuis_service_worker': rep.from_service_worker if rep else None, 'version': q.evaluate('window.appliTir.version'), 'titre': texte(q, '#accueil h1')}
    except Exception as ex:
        r[nom] = {'ouverte': False, 'erreur': str(ex).split('Call log')[0][:260], 'url_affichee': q.url}
        q.screenshot(path=DOS + f'P_11_echec_{nom}.png')
if r['index_avec_parametres'].get('ouverte'):
    r['requete_hors_cache'] = q.evaluate("fetch('README.md?sans-cache=' + Date.now(), {cache: 'no-store'}).then(x => 'réponse ' + x.status).catch(e => 'échec réseau : ' + e.message)")
    toucher(q, '.onglets button[data-onglet="series"]'); time.sleep(0.3)
    r['series_listees'] = q.evaluate("[...document.querySelectorAll('#series-liste button')].map(b => b.innerText.replace('\\n', ' | '))")
    toucher(q, '.onglets button[data-onglet="tir"]'); time.sleep(0.2)
    toucher(q, '#btn-demo'); attendre_phase(q, 'cadrage'); toucher(q, '#btn-principal'); attendre_phase(q, 'serie'); attendre_impacts(q, 3, 12000)
    r['serie_simulee_tirs'] = len(etat(q)['impacts'])
    q.screenshot(path=DOS + 'P_11_relance_sans_reseau.png')
t = c2.new_page()
try:
    t.goto('https://example.com/', timeout=8000); r['site_temoin'] = "ATTEINT : le réseau n'était pas coupé"
except Exception as ex:
    r['site_temoin'] = 'inaccessible (' + str(ex).split('\n')[0][:70] + ')'
c2.close(); pw.stop()
sortie('t7_relance_sans_reseau', r, journal)
