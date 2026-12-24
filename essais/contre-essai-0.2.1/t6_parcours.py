# Parcours complet à l'adresse publiée, puis réouverture sans réseau (deux façons : réseau coupé en cours de session,
# puis navigateur relancé avec un accès réseau mort).
import sys, time, itertools, shutil, os
sys.path.insert(0, '/tmp/contre-essai3')
from commun import *
from playwright.sync_api import sync_playwright

PROFIL = '/tmp/contre-essai3/profil-parcours'
shutil.rmtree(PROFIL, ignore_errors=True)
r, journal = {}, []
REQ = 'tirs=6&intervalle=1500&graine=3'

def brancher(p):
    p.on('console', lambda m: journal.append({'type': 'console.' + m.type, 'texte': m.text}) if m.type in ('error', 'warning') else None)
    p.on('pageerror', lambda e: journal.append({'type': 'exception', 'texte': str(e)}))

def etape(nom, f):
    try:
        v = f()
        r[nom] = {'resultat': 'réussi' if v.pop('ok') else 'échoué', **v}
    except Exception as ex:
        r[nom] = {'resultat': 'échoué', 'erreur': str(ex)[:300]}

pw = sync_playwright().start()
ctx = pw.chromium.launch_persistent_context(PROFIL, proxy={'server': PROXY}, viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                                            locale='fr-FR', device_scale_factor=2)
ctx.set_default_timeout(15000)
p = ctx.pages[0] if ctx.pages else ctx.new_page()
brancher(p)

def e1():
    rep = p.goto(BASE + 'index.html?' + REQ); p.wait_for_function('window.appliTir && window.appliTir.etat')
    v = p.evaluate('window.appliTir.version')
    return {'ok': rep.status == 200 and v == '0.2.1', 'http': rep.status, 'version': v, 'titre': texte(p, '#accueil h1')}
etape('1_ouvrir', e1)

def e2():
    toucher(p, '#btn-demo'); attendre_phase(p, 'cadrage'); e = etat(p)
    return {'ok': e['type'] == 'demo', 'source': e['type'], 'image': [e['largeur'], e['hauteur']]}
etape('2_cible_simulee', e2)

def e3():
    toucher(p, '#btn-echelle'); time.sleep(0.15)
    toucher_source(p, 240, 240); time.sleep(0.15); toucher_source(p, 336, 240); time.sleep(0.25)
    p.fill('#echelle-mm', '48'); toucher(p, '#echelle-valider'); time.sleep(0.25)
    m1 = message(p)
    toucher(p, '#btn-centre'); time.sleep(0.15); toucher_source(p, 240, 240); time.sleep(0.25)
    e = etat(p); pts = e['pointsEchelle']
    attendu = 48 / math.hypot(pts[1]['x'] - pts[0]['x'], pts[1]['y'] - pts[0]['y'])
    return {'ok': abs(e['mmParPixel'] - attendu) < 1e-6 and e['centreCible'] is not None, 'mm_par_pixel': round(e['mmParPixel'], 4), 'attendu': round(attendu, 4),
            'message': m1, 'centre': e['centreCible'], 'boutons': [texte(p, '#btn-echelle'), texte(p, '#btn-centre')]}
etape('3_etalonner', e3)

def e4():
    toucher(p, '#btn-principal'); attendre_phase(p, 'serie'); time.sleep(0.2)
    return {'ok': True, 'phase': etat(p)['phase'], 'compteur': texte(p, '#compteur'), 'bouton': texte(p, '#btn-principal')}
etape('4_reference', e4)

def e5():
    t0 = time.time(); suivi = []
    while time.time() - t0 < 14:
        e = etat(p); suivi.append((round(time.time() - t0, 1), len(e['verite'] or []), len(e['impacts'])))
        if len(e['verite'] or []) >= 6 and len(e['impacts']) >= 6: break
        time.sleep(0.5)
    time.sleep(1.5)
    e = etat(p); ver = e['verite']; imp = e['impacts']
    ecarts = [min(math.hypot(m['x'] - v['x'], m['y'] - v['y']) for v in ver) for m in imp]
    p.screenshot(path=DOS + 'P_5_serie_6_tirs.png')
    return {'ok': len(imp) == 6 and len(ver) == 6 and max(ecarts) < 6, 'tirs_simules': len(ver), 'comptes': len(imp), 'ecart_max_px': round(max(ecarts), 2),
            'compteur': texte(p, '#compteur'), 'premier_et_dernier_releve': [suivi[0], suivi[-1]]}
etape('5_detection', e5)

def e6():
    avant = etat(p)['impacts']
    p.locator('#bande button').nth(1).tap(); time.sleep(0.2)
    lib = texte(p, '#btn-annuler')
    toucher(p, '#btn-annuler'); time.sleep(0.3)
    m = message(p)
    time.sleep(3.5)
    apres = etat(p)['impacts']
    reste = [x['id'] for x in apres]
    return {'ok': len(apres) == 5 and avant[1]['id'] not in reste and lib == 'Retirer le tir n° 2', 'bouton': lib, 'message': m, 'tirs_apres_3,5_s': len(apres),
            'tir_2_parti': avant[1]['id'] not in reste, 'puces': p.evaluate("[...document.querySelectorAll('#bande button')].map(b => b.textContent).join(' ')")}
etape('6_retirer_un_tir', e6)

memo = {}
def e7():
    e = etat(p); imp = e['impacts']; k = e['mmParPixel']
    disp = max(math.hypot(a['x'] - b['x'], a['y'] - b['y']) for a, b in itertools.combinations(imp, 2)) * k
    gx = sum(m['x'] for m in imp) / len(imp); gy = sum(m['y'] for m in imp) / len(imp)
    ecart = math.hypot(gx - e['centreCible']['x'], gy - e['centreCible']['y']) * k
    toucher(p, '#btn-principal'); attendre_phase(p, 'resultat'); time.sleep(0.3)
    fiche = p.evaluate("document.getElementById('resultat-corps').innerText")
    att_d = ('%.1f' % disp).replace('.', ','); att_e = ('%.1f' % ecart).replace('.', ',')
    memo['disp'] = att_d
    p.screenshot(path=DOS + 'P_7_fiche.png', full_page=True)
    return {'ok': (att_d + ' mm') in fiche and (att_e + ' mm') in fiche and fiche.startswith('Tirs\n5'), 'fiche': fiche.replace('\n', ' | ')[:330],
            'recalcul_dispersion_mm': att_d, 'recalcul_ecart_au_centre_mm': att_e, 'titre': texte(p, '#resultat-titre')}
etape('7_terminer', e7)

def e8():
    p.fill('#resultat-notes', 'Parcours du contre-essai'); toucher(p, '#btn-enregistrer'); time.sleep(0.3)
    st = stock(p, 'appli-tir.series.v1')
    return {'ok': len(st['series']) == 1 and len(st['series'][0]['impacts']) == 5 and stock(p, 'appli-tir.brouillon.v1') is None, 'message': message(p), 'bouton': texte(p, '#btn-enregistrer'),
            'series_stockees': len(st['series']), 'tirs': len(st['series'][0]['impacts']), 'notes': st['series'][0]['notes']}
etape('8_enregistrer', e8)

def e9():
    toucher(p, '.onglets button[data-onglet="series"]'); time.sleep(0.3)
    liste = p.evaluate("[...document.querySelectorAll('#series-liste button')].map(b => b.innerText.replace('\\n', ' | '))")
    p.locator('#series-liste button').first.tap(); time.sleep(0.3)
    detail = p.evaluate("document.getElementById('detail-corps').innerText").replace('\n', ' | ')
    p.screenshot(path=DOS + 'P_9_series_detail.png', full_page=True)
    return {'ok': len(liste) == 1 and '5 tirs' in liste[0] and memo.get('disp', '?') in liste[0] and 'Parcours du contre-essai' in (texte(p, '#detail-notes') or ''),
            'liste': liste, 'detail': detail[:200], 'notes': texte(p, '#detail-notes')}
etape('9_retrouver_dans_Series', e9)

def lecture_hors_ligne(p):
    v = p.evaluate('window.appliTir.version')
    preuve = p.evaluate("fetch('README.md?sans-cache=' + Date.now(), {cache: 'no-store'}).then(x => 'réponse ' + x.status).catch(e => 'échec réseau : ' + e.message)")
    toucher(p, '.onglets button[data-onglet="series"]'); time.sleep(0.3)
    liste = p.evaluate("[...document.querySelectorAll('#series-liste button')].map(b => b.innerText.replace('\\n', ' | '))")
    toucher(p, '.onglets button[data-onglet="reglages"]'); time.sleep(0.3)
    diag = p.evaluate("(() => { const d = [...document.querySelectorAll('#diagnostic dt')]; const o = {}; for (const t of d) o[t.textContent] = t.nextElementSibling.textContent; return {v: o['Version'], hl: o['Utilisable hors ligne']}; })()")
    toucher(p, '.onglets button[data-onglet="tir"]'); time.sleep(0.2)
    toucher(p, '#btn-demo'); attendre_phase(p, 'cadrage'); toucher(p, '#btn-principal'); attendre_phase(p, 'serie'); attendre_impacts(p, 2, 12000)
    n = len(etat(p)['impacts'])
    icone = p.evaluate("fetch('icons/icone-192.png').then(x => x.status).catch(e => 'échec')")
    return {'version': v, 'requete_hors_cache': preuve, 'series_listees': liste, 'diagnostic': diag, 'serie_simulee_hors_ligne_tirs': n, 'icone_192_depuis_le_cache': icone,
            'feuille_de_style_appliquee': p.evaluate("getComputedStyle(document.querySelector('.onglets')).position")}

def e10():
    sw = p.evaluate("navigator.serviceWorker.ready.then(x => ({actif: !!x.active, etat: x.active && x.active.state, portee: x.scope}))")
    cache = p.evaluate("caches.keys().then(async ks => { const o = {}; for (const k of ks) o[k] = (await (await caches.open(k)).keys()).length; return o; })")
    ctx.set_offline(True)
    p.reload(); p.wait_for_function('window.appliTir && window.appliTir.etat', timeout=10000)
    x = lecture_hors_ligne(p)
    p.screenshot(path=DOS + 'P_10_hors_ligne_rechargee.png')
    ok = x['version'] == '0.2.1' and len(x['series_listees']) == 1 and x['serie_simulee_hors_ligne_tirs'] >= 2 and not x['requete_hors_cache'].startswith('réponse 200') and not x['requete_hors_cache'].startswith('réponse 404')
    return {'ok': ok, 'service_worker': sw, 'caches': cache, **x}
etape('10_recharger_reseau_coupe', e10)
ctx.set_offline(False)
ctx.close()

# Relance du navigateur avec un accès réseau mort (rien n'écoute sur 127.0.0.1:9) : aucune requête ne peut sortir, service worker compris.
def e11():
    c2 = pw.chromium.launch_persistent_context(PROFIL, proxy={'server': 'http://127.0.0.1:9'}, viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                                               locale='fr-FR', device_scale_factor=2)
    c2.set_default_timeout(15000)
    q = c2.pages[0] if c2.pages else c2.new_page(); brancher(q)
    try:
        temoin = 'non essayé'
        try:
            q.goto('https://example.com/', timeout=8000); temoin = 'ATTEINT : le réseau n\'est pas coupé'
        except Exception as ex:
            temoin = 'inaccessible (' + str(ex).split('\n')[0][:60] + ')'
        q.goto(BASE, timeout=10000); q.wait_for_function('window.appliTir && window.appliTir.etat', timeout=10000)
        x = lecture_hors_ligne(q)
        q.screenshot(path=DOS + 'P_11_relance_sans_reseau.png')
        ok = x['version'] == '0.2.1' and len(x['series_listees']) == 1 and x['serie_simulee_hors_ligne_tirs'] >= 2 and temoin.startswith('inaccessible')
        return {'ok': ok, 'site_temoin': temoin, **x}
    finally:
        c2.close()
etape('11_relancer_navigateur_sans_reseau', e11)
pw.stop()
sortie('t6_parcours', r, journal)
