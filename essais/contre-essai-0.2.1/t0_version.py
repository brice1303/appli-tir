# Essai 0 : la page publiée annonce-t-elle la 0.2.1 ? (objet JS, puis onglet Réglages > Diagnostic)
import sys, time, datetime
sys.path.insert(0, '/tmp/contre-essai3')
from commun import *

s = Session()
p = s.page
r = {'debut_utc': datetime.datetime.utcnow().isoformat()}
rep = p.goto(BASE)
r['http'] = rep.status
r['url_finale'] = p.url
p.wait_for_function('window.appliTir && window.appliTir.etat')
r['version_js'] = p.evaluate('window.appliTir.version')
r['navigateur'] = s.browser.version
r['user_agent'] = p.evaluate('navigator.userAgent')
toucher(p, '.onglets button[data-onglet="reglages"]')
time.sleep(0.3)
r['diagnostic'] = p.evaluate("document.getElementById('diagnostic').innerText")
r['sw_js'] = p.evaluate("fetch('sw.js', {cache: 'no-store'}).then(r => r.text()).then(t => (t.match(/VERSION = '([^']+)'/) || [])[1])")
p.screenshot(path=DOS + 'T0_version_diagnostic.png')
sortie('t0_version', r, s.journal)
s.fermer()
