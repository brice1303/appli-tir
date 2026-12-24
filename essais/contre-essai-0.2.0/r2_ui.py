# Contre-essai 0.2.0 : interface (défauts 3 à 25, soupçons 4 à 7).
import sys, json, time, traceback
sys.path.insert(0, '/tmp/testeur')
from lib import *
R = {}
sel = sys.argv[1:]
def essai(nom, **kw):
    def deco(f):
        if sel and not any(nom.startswith(x) for x in sel): return f
        s = Session(**kw)
        try: R[nom] = f(s, s.page) or {}
        except Exception as ex:
            R[nom] = {'ERREUR_ESSAI': traceback.format_exc()[-500:]}
            try: s.page.screenshot(path=DOS + f'R2_{nom}_erreur.png')
            except Exception: pass
        R[nom]['journal'] = s.journal
        print(nom, json.dumps(R[nom], ensure_ascii=False, default=str)[:2300], flush=True)
        try: s.fermer()
        except Exception: pass
        return f
    return deco
def serie(p, q):
    ouvrir(p, q); demarrer_demo(p); prendre_reference(p); attendre_fin_tirs(p, 2500)
def n_series(p): return p.evaluate('window.appliTir.stockage.lireSeries().length')
def msg(p): return p.inner_text('#message') if p.is_visible('#message') else ''
def bandeau(p): return p.inner_text('#bandeau-texte') if p.is_visible('#bandeau') else ''
def boite(p, s_): return p.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)]; }", s_)
def a_l_ecran(p, s_): return p.evaluate("s => { const el = document.querySelector(s); const r = el.getBoundingClientRect(); if (!r.width) return 'caché'; const d = document.elementFromPoint(Math.min(innerWidth - 1, r.left + r.width / 2), r.top + r.height / 2); return r.top >= 0 && r.bottom <= innerHeight && (d === el || el.contains(d)) ? 'visible' : 'masqué ou hors écran [' + Math.round(r.top) + ';' + Math.round(r.bottom) + ']'; }", s_)
def echelle(p, mm='50', a=(240, 240), b=(340, 240)):
    p.tap('#btn-echelle'); toucher_source(p, *a); toucher_source(p, *b); p.wait_for_selector('#form-echelle:not([hidden])', timeout=4000)
    p.fill('#echelle-mm', mm); p.tap('#echelle-valider'); p.wait_for_timeout(200)

@essai('d03_paysage', largeur=844, hauteur=390)
def _(s, p):
    ouvrir(p, 'tirs=4&intervalle=700&graine=3'); demarrer_demo(p)
    r = {'cadre_cadrage': boite(p, '#cadre'), 'ecran': [844, 390], 'bouton_principal': a_l_ecran(p, '#btn-principal'), 'debordement': p.evaluate('[document.documentElement.scrollWidth, innerWidth]')}
    echelle(p); r['mmParPixel'] = etat(p)['mmParPixel']
    p.tap('#btn-centre'); toucher_source(p, 240, 240); r['centre'] = etat(p)['centreCible']
    p.locator('#btn-principal').scroll_into_view_if_needed(); p.tap('#btn-principal'); attendre_phase(p, 'serie'); attendre_fin_tirs(p, 2500)
    e = etat(p); r.update({'comptes': [len(e['impacts']), len(e['verite'])], 'cadre_serie': boite(p, '#cadre'), 'compteur': a_l_ecran(p, '#compteur'), 'terminer': a_l_ecran(p, '#btn-principal')})
    p.screenshot(path=DOS + 'R2_paysage_serie.png')
    return r

@essai('d04_consigne')
def _(s, p):
    ouvrir(p, 'tirs=0'); demarrer_demo(p); prendre_reference(p)
    p.tap('#btn-ajouter'); p.wait_for_timeout(100)
    r = {'consigne': boite(p, '#consigne'), 'calque': boite(p, '#calque'), 'message': boite(p, '#message') if p.is_visible('#message') else None, 'consigne_visible': a_l_ecran(p, '#consigne'), 'essais': []}
    p.screenshot(path=DOS + 'R2_consigne.png')
    for sy in (6, 20, 40, 60):
        avant = len(etat(p)['impacts'])
        if etat(p)['mode'] != 'ajout': p.tap('#btn-ajouter')
        toucher_source(p, 240, sy); p.wait_for_timeout(150); e = etat(p)
        r['essais'].append({'y': sy, 'ajoute': len(e['impacts']) > avant, 'y_lu': round(e['impacts'][-1]['y'], 1) if len(e['impacts']) > avant else None})
    r['manuels_bande'] = p.locator('#bande .manuel').count(); r['compteur'] = p.inner_text('#compteur')
    return r

@essai('d09_petit_ecran', largeur=320, hauteur=568)
def _(s, p):
    ouvrir(p, 'tirs=3&intervalle=700&graine=3'); demarrer_demo(p)
    r = {'cadrage_sans_defiler': {k: a_l_ecran(p, k) for k in ('#btn-echelle', '#btn-centre', '#btn-principal', '#calque')}, 'cadre': boite(p, '#cadre'), 'page': p.evaluate('[document.documentElement.scrollHeight, innerHeight]')}
    p.tap('#btn-echelle'); p.wait_for_timeout(150)
    r['apres_appui_echelle'] = {'defilement': p.evaluate('scrollY'), 'calque': boite(p, '#calque'), 'consigne': boite(p, '#consigne'), 'consigne_visible': a_l_ecran(p, '#consigne'), 'part_image_visible_pct': p.evaluate("(() => { const r = document.getElementById('calque').getBoundingClientRect(); return Math.round((Math.min(innerHeight, r.bottom) - Math.max(0, r.top)) / r.height * 100); })()")}
    p.screenshot(path=DOS + 'R2_320_echelle.png')
    toucher_source(p, 240, 240); toucher_source(p, 340, 240); p.wait_for_timeout(200); r['formulaire'] = p.is_visible('#form-echelle')
    if r['formulaire']:
        r['formulaire_champ'] = a_l_ecran(p, '#echelle-mm'); p.fill('#echelle-mm', '50'); p.tap('#echelle-valider'); r['mmParPixel'] = etat(p)['mmParPixel']
    p.locator('#btn-principal').scroll_into_view_if_needed(); p.tap('#btn-principal'); attendre_phase(p, 'serie'); attendre_fin_tirs(p, 2500)
    p.evaluate('window.scrollTo(0, 0)'); p.wait_for_timeout(150)
    r['serie_sans_defiler'] = {k: a_l_ecran(p, k) for k in ('#calque', '#compteur', '#btn-echelle', '#btn-centre', '#btn-ajouter', '#btn-annuler', '#btn-principal')}
    r['serie_page'] = p.evaluate('[document.documentElement.scrollHeight, innerHeight]'); r['comptes'] = len(etat(p)['impacts'])
    p.screenshot(path=DOS + 'R2_320_serie.png')
    return r

@essai('d05_notes_apres_enregistrement')
def _(s, p):
    serie(p, 'tirs=3&intervalle=700'); p.tap('#btn-principal'); attendre_phase(p, 'resultat'); p.tap('#btn-enregistrer'); p.wait_for_timeout(200)
    p.fill('#resultat-notes', 'Note après coup'); p.wait_for_timeout(200)
    r = {'bouton': p.inner_text('#btn-enregistrer'), 'desactive': p.is_disabled('#btn-enregistrer')}
    if not r['desactive']: p.tap('#btn-enregistrer'); p.wait_for_timeout(200)
    r['notes_stockees'] = p.evaluate('window.appliTir.stockage.lireSeries()[0].notes'); r['n'] = n_series(p); r['bouton_apres'] = p.inner_text('#btn-enregistrer')
    p.tap('.onglets button[data-onglet="series"]'); p.tap('#series-liste li button'); p.wait_for_timeout(200)
    r['notes_dans_detail'] = p.inner_text('#detail-notes') if p.is_visible('#detail-notes') else None
    return r

@essai('d06_rechargement')
def _(s, p):
    ouvrir(p, 'tirs=8&intervalle=1200&graine=4'); demarrer_demo(p); echelle(p); prendre_reference(p)
    p.wait_for_function('window.appliTir.etat.impacts.length >= 3', timeout=20000)
    avant = etat(p)['impacts'][:3]
    dial = []; p.on('dialog', lambda d: (dial.append(d.type), d.accept()))
    p.reload(); p.wait_for_function('window.appliTir && window.appliTir.etat'); p.wait_for_timeout(400)
    r = {'dialogue': dial, 'reprise_visible': p.is_visible('#reprise'), 'texte': p.inner_text('#reprise-texte') if p.is_visible('#reprise') else ''}
    p.screenshot(path=DOS + 'R2_reprise.png')
    if r['reprise_visible']:
        b = p.locator('#btn-oublier').bounding_box(); x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
        p.touchscreen.tap(x, y); p.touchscreen.tap(x, y); p.wait_for_timeout(300)
        r['double_appui_effacer'] = {'reprise_encore_la': p.is_visible('#reprise'), 'bouton': p.inner_text('#btn-oublier')}
        p.tap('#btn-reprendre'); p.wait_for_timeout(400); e = etat(p)
        r['apres_reprise'] = {'phase': e['phase'], 'impacts': len(e['impacts']), 'au_moins_les_3': all(any(abs(m['x'] - a['x']) < 0.01 and abs(m['y'] - a['y']) < 0.01 for m in e['impacts']) for a in avant), 'mmParPixel': e['mmParPixel'], 'fiche': p.inner_text('#resultat-corps')[:90] if p.is_visible('#resultat-corps') else '', 'boutons': [b for b in ('#btn-meme-cible', '#btn-autre-cible', '#btn-accueil') if p.is_visible(b)]}
        if p.is_visible('#btn-enregistrer'):
            p.tap('#btn-enregistrer'); p.wait_for_timeout(200); r['enregistree'] = {'n': n_series(p), 'impacts': p.evaluate('window.appliTir.stockage.lireSeries()[0].impacts.length'), 'brouillon_reste': p.evaluate("localStorage.getItem('appli-tir.brouillon.v1') !== null")}
            p.reload(); p.wait_for_function('window.appliTir && window.appliTir.etat'); p.wait_for_timeout(300); r['reprise_apres_enregistrement'] = p.is_visible('#reprise')
    return r

@essai('d07_double_supprimer')
def _(s, p):
    serie(p, 'tirs=2&intervalle=700'); p.tap('#btn-principal'); attendre_phase(p, 'resultat'); p.tap('#btn-enregistrer')
    p.tap('.onglets button[data-onglet="series"]'); p.tap('#series-liste li button'); p.wait_for_timeout(200)
    p.locator('#detail-supprimer').scroll_into_view_if_needed(); b = p.locator('#detail-supprimer').bounding_box(); x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
    p.touchscreen.tap(x, y); p.touchscreen.tap(x, y); p.wait_for_timeout(300)
    r = {'apres_double_appui': n_series(p), 'bouton': p.inner_text('#detail-supprimer')}
    p.wait_for_timeout(600); p.tap('#detail-supprimer'); p.wait_for_timeout(300)
    r['apres_confirmation_lente'] = n_series(p); r['message'] = msg(p)
    return r

@essai('d08_tres_grande_echelle')
def _(s, p):
    ouvrir(p, 'tirs=3&intervalle=700'); demarrer_demo(p)
    p.tap('#btn-echelle'); toucher_source(p, 140, 240); toucher_source(p, 340, 240); p.wait_for_selector('#form-echelle:not([hidden])')
    r = {}
    for v in ('999999999999', '1000000', '100000', '10000', '2000'):
        p.fill('#echelle-mm', v); p.tap('#echelle-valider'); p.wait_for_timeout(200)
        r[v] = {'erreur': p.inner_text('#echelle-erreur') if p.is_visible('#echelle-erreur') else '', 'mmParPixel': etat(p)['mmParPixel']}
        if etat(p)['mmParPixel']: r['plus_grande_acceptee'] = v; break
    if etat(p)['mmParPixel']:
        prendre_reference(p); attendre_fin_tirs(p, 2500); t = time.time()
        p.tap('#btn-principal'); p.wait_for_function("window.appliTir.etat.phase === 'resultat' && document.querySelector('#resultat-corps svg')", timeout=8000)
        r['fiche'] = {'s': round(time.time() - t, 2), 'cercles': p.evaluate("document.querySelectorAll('#resultat-corps svg circle').length"), 'chiffres': p.locator('#resultat-corps dl.chiffres dd').all_inner_texts(), 'largeur': p.evaluate('[document.documentElement.scrollWidth, innerWidth]')}
        p.screenshot(path=DOS + 'R2_grande_echelle.png', full_page=True)
    return r

@essai('d10_d16_d15_meme_cible')
def _(s, p):
    ouvrir(p, 'tirs=8&intervalle=1500&graine=3'); demarrer_demo(p); prendre_reference(p)
    p.wait_for_function('window.appliTir.etat.impacts.length >= 3', timeout=20000)
    p.tap('#btn-principal'); attendre_phase(p, 'resultat'); r = {'serie1': len(etat(p)['impacts'])}
    attendre_fin_tirs(p, 1500); avant = len(etat(p)['verite'])
    p.locator('#btn-meme-cible').scroll_into_view_if_needed(); b = p.locator('#btn-meme-cible').bounding_box(); x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
    p.touchscreen.tap(x, y); p.touchscreen.tap(x, y); p.wait_for_timeout(400)
    r['d16_apres_double_appui_non_enregistree'] = {'phase': etat(p)['phase'], 'bouton': p.inner_text('#btn-meme-cible') if p.is_visible('#btn-meme-cible') else None, 'impacts': len(etat(p)['impacts'])}
    p.wait_for_timeout(500); p.tap('#btn-meme-cible'); p.wait_for_timeout(250); r['phase_juste_apres_confirmation'] = etat(p)['phase']
    attendre_phase(p, 'serie'); r['message'] = msg(p); p.wait_for_timeout(1500)
    e = etat(p); r['d15_serie2_avant_son_premier_tir'] = len(e['impacts'])
    attendre_fin_tirs(p, 3500); e = etat(p); nouveaux = e['verite'][avant:]; pa, ma, su = apparier(e['impacts'], nouveaux)
    r['d15_serie2'] = {'comptes': len(e['impacts']), 'programmes': len(nouveaux), 'manques': len(ma), 'hors_programme': len(su)}
    # d10 : série enregistrée, puis double appui
    p.tap('#btn-principal'); attendre_phase(p, 'resultat'); p.tap('#btn-enregistrer'); p.wait_for_timeout(200)
    p.locator('#btn-meme-cible').scroll_into_view_if_needed(); b = p.locator('#btn-meme-cible').bounding_box(); x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
    p.touchscreen.tap(x, y); p.touchscreen.tap(x, y); p.wait_for_timeout(300); r['d10_0s3_apres_double_appui'] = etat(p)['phase']
    p.wait_for_timeout(2200); e = etat(p); r['d10_2s5_apres_double_appui'] = {'phase': e['phase'], 'impacts': len(e['impacts'])}
    return r

@essai('d11_formulaire_perime')
def _(s, p):
    ouvrir(p, 'tirs=0'); demarrer_demo(p)
    p.tap('#btn-echelle'); toucher_source(p, 100, 100); toucher_source(p, 300, 100); p.wait_for_selector('#form-echelle:not([hidden])')
    p.tap('#btn-arreter'); p.wait_for_timeout(200); demarrer_demo(p); p.wait_for_timeout(200)
    r = {'apres_arret_relance': p.is_visible('#form-echelle')}
    prendre_reference(p); p.tap('#btn-echelle'); toucher_source(p, 100, 100); toucher_source(p, 300, 100); p.wait_for_selector('#form-echelle:not([hidden])')
    p.tap('#btn-principal'); attendre_phase(p, 'resultat'); p.locator('#btn-autre-cible').scroll_into_view_if_needed(); p.tap('#btn-autre-cible'); attendre_phase(p, 'cadrage'); p.wait_for_timeout(200)
    r['apres_changer_de_cible'] = p.is_visible('#form-echelle')
    if r['apres_changer_de_cible']: p.fill('#echelle-mm', '50'); p.tap('#echelle-valider'); p.wait_for_timeout(200); r['message'] = msg(p)
    return r

@essai('d12_d13_saisies')
def _(s, p):
    ouvrir(p, 'tirs=0'); demarrer_demo(p); r = {}
    for v in ('12,5', '62,25', '-50', '0', '', 'abc'):
        p.tap('#btn-echelle')
        if etat(p)['mode'] != 'echelle1': p.tap('#btn-echelle')
        toucher_source(p, 140, 240); toucher_source(p, 340, 240); p.wait_for_selector('#form-echelle:not([hidden])')
        p.evaluate('window.appliTir.etat.mmParPixel = null'); p.click('#echelle-mm'); p.keyboard.type(v); p.tap('#echelle-valider'); p.wait_for_timeout(200)
        r['echelle ' + repr(v)] = {'champ': p.input_value('#echelle-mm'), 'mmParPixel': etat(p)['mmParPixel'], 'erreur': p.inner_text('#echelle-erreur') if p.is_visible('#echelle-erreur') else '', 'message': msg(p)}
        if p.is_visible('#form-echelle'): p.tap('#echelle-abandon')
    p.tap('.onglets button[data-onglet="reglages"]')
    def saisir(c, v):
        p.click(c); p.keyboard.press('Control+A'); p.keyboard.press('Delete'); p.keyboard.type(v); p.keyboard.press('Tab'); p.wait_for_timeout(200)
        e = etat(p)['reglages']; return {'champ': p.input_value(c), 'reglages': [e['diametreMm'], e['distanceM'], e['clicValeur']], 'erreur': p.inner_text('#reg-erreur') if p.is_visible('#reg-erreur') else '', 'message': msg(p), 'aide': p.inner_text('#reg-clic-mm')[:60]}
    r['clic 0,25'] = saisir('#reg-clic', '0,25'); r['clic 0.125'] = saisir('#reg-clic', '0.125'); r['clic -1'] = saisir('#reg-clic', '-1'); r['clic vide'] = saisir('#reg-clic', '')
    r['distance 99999999'] = saisir('#reg-distance', '99999999'); r['distance 0'] = saisir('#reg-distance', '0'); r['distance -25'] = saisir('#reg-distance', '-25'); r['distance 12,5'] = saisir('#reg-distance', '12,5'); r['distance vide'] = saisir('#reg-distance', '')
    r['diametre 500'] = saisir('#reg-diametre', '500'); r['diametre 5,6'] = saisir('#reg-diametre', '5,6')
    p.screenshot(path=DOS + 'R2_reglages_erreur.png', full_page=True)
    r['stocke'] = p.evaluate("localStorage.getItem('appli-tir.reglages.v1')")
    return r

@essai('d14_texte_coach_d25', permissions=['clipboard-read', 'clipboard-write'])
def _(s, p):
    ouvrir(p, 'tirs=5&intervalle=700&graine=3'); demarrer_demo(p); echelle(p, '12,5', (240, 240), (440, 240)); r = {'message_echelle_0,0625': msg(p), 'reperes': p.inner_text('#reperes')}
    echelle(p); p.tap('#btn-centre'); toucher_source(p, 240, 240); prendre_reference(p); attendre_fin_tirs(p, 2500)
    r['d25_reperes_sous_le_bouton'] = p.evaluate("(() => { const el = document.getElementById('reperes'); const r = el.getBoundingClientRect(); const b = document.getElementById('btn-principal').getBoundingClientRect(); return {reperes: [Math.round(r.top), Math.round(r.bottom)], bouton: [Math.round(b.top), Math.round(b.bottom)], recouvert: r.bottom > b.top + 1 && r.top < b.bottom, page: [document.documentElement.scrollHeight, innerHeight]}; })()")
    p.screenshot(path=DOS + 'R2_serie_390.png')
    e = etat(p); p.tap('#btn-principal'); attendre_phase(p, 'resultat'); p.wait_for_timeout(200)
    m = mesures(e['impacts'], e['mmParPixel'], e['centreCible']); c = clics(m, 0.25, 'moa', 25)
    r['texte'] = p.input_value('#resultat-texte'); r['fiche'] = p.inner_text('#resultat-corps')[:400]
    r['recalcul'] = {'dispersion': fr(m['dispersion']), 'rayon': fr(m['rayon']), 'ecart': fr(m['ecart']), 'clics': c}
    p.tap('#btn-copier'); p.wait_for_timeout(200); r['copie_identique'] = p.evaluate('navigator.clipboard.readText()') == r['texte']
    return r

@essai('d17_stockage_abime')
def _(s, p):
    ouvrir(p)
    p.evaluate("localStorage.setItem('appli-tir.series.v1', JSON.stringify({version: 1, series: [null, 42, 'texte', {id: 'x'}, {id: 'y', date: 'hier', impacts: 'abc'}, {id: 'ok', date: '2026-12-01T10:00:00Z', impacts: [{x: 1, y: 2, t: 1, manuel: false}, {x: 30, y: 40, t: 2, manuel: false}], reglages: null}]}))")
    p.reload(); p.wait_for_function('window.appliTir && window.appliTir.etat')
    p.tap('.onglets button[data-onglet="series"]'); p.wait_for_timeout(300)
    r = {'lignes': p.locator('#series-liste li').all_inner_texts(), 'vide_visible': p.is_visible('#series-vide'), 'bandeau': bandeau(p)}
    if p.locator('#series-liste li button').count(): p.locator('#series-liste li button').first.tap(); p.wait_for_timeout(200); r['detail'] = p.inner_text('#detail-corps')[:60]
    serie(p, 'tirs=2&intervalle=700'); p.tap('#btn-principal'); attendre_phase(p, 'resultat'); p.tap('#btn-enregistrer'); p.wait_for_timeout(200)
    r['enregistrement'] = {'bouton': p.inner_text('#btn-enregistrer'), 'n': n_series(p), 'bandeau': bandeau(p)}
    return r

@essai('d18_camera_changer_de_cible', camera=True)
def _(s, p):
    ouvrir(p); p.tap('#btn-camera'); attendre_phase(p, 'cadrage', 15000); p.wait_for_timeout(500)
    echelle(p, '100', (860, 540), (1060, 540)); p.tap('#btn-centre'); toucher_source(p, 960, 540); p.wait_for_timeout(200)
    r = {'avant': [etat(p)['mmParPixel'], etat(p)['centreCible']]}
    p.locator('#btn-principal').scroll_into_view_if_needed(); p.tap('#btn-principal'); attendre_phase(p, 'serie', 15000); p.wait_for_timeout(3000); r['faux_impacts_3s'] = len(etat(p)['impacts'])
    p.tap('#btn-principal'); attendre_phase(p, 'resultat'); p.locator('#btn-autre-cible').scroll_into_view_if_needed(); p.tap('#btn-autre-cible'); p.wait_for_timeout(400)
    if etat(p)['phase'] == 'resultat': p.wait_for_timeout(500); p.tap('#btn-autre-cible'); p.wait_for_timeout(400)
    e = etat(p); r['apres'] = {'phase': e['phase'], 'mmParPixel': e['mmParPixel'], 'centre': e['centreCible'], 'message': msg(p), 'reperes': p.inner_text('#reperes')}
    return r

@essai('d19_camera_erreur', camera=True, fake_ui=False)
def _(s, p):
    ouvrir(p); p.tap('#btn-camera'); p.wait_for_timeout(2500)
    p.screenshot(path=DOS + 'R2_camera_erreur.png'); return {'bandeau': bandeau(p), 'phase': etat(p)['phase']}

@essai('d20_d21_d22_s6_accessibilite')
def _(s, p):
    ouvrir(p, 'tirs=4&intervalle=600&graine=3'); r = {}
    r['champs_sans_etiquette'] = p.evaluate("[...document.querySelectorAll('input, select, textarea')].filter(el => !((el.labels && el.labels.length) || el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || el.title)).map(el => el.id)")
    foc = lambda: p.evaluate("document.activeElement === document.body ? 'BODY' : (document.activeElement.id || document.activeElement.tagName)")
    p.focus('#btn-demo'); p.keyboard.press('Enter'); p.wait_for_timeout(300); r['focus_apres_cible_simulee'] = foc()
    p.focus('#btn-echelle'); p.keyboard.press('Enter'); p.wait_for_timeout(150)
    r['calque_tabindex'] = p.get_attribute('#calque', 'tabindex'); r['focus_apres_bouton_echelle'] = foc()
    p.focus('#calque'); p.keyboard.press('Enter')
    for _ in range(4): p.keyboard.press('Shift+ArrowRight')
    p.keyboard.press('Enter'); p.wait_for_timeout(250)
    e = etat(p); r['pointage_clavier'] = {'points': [[round(q['x']), round(q['y'])] for q in e['pointsEchelle']], 'formulaire': p.is_visible('#form-echelle'), 'focus': foc()}
    p.keyboard.type('48'); p.keyboard.press('Enter'); p.wait_for_timeout(200); r['echelle_au_clavier'] = etat(p)['mmParPixel']
    # s6 : même chose au doigt
    p.tap('#btn-echelle'); toucher_source(p, 240, 240); toucher_source(p, 340, 240); p.wait_for_timeout(350); r['s6_focus_apres_second_repere_au_doigt'] = foc()
    p.keyboard.type('50'); p.keyboard.press('Enter'); p.wait_for_timeout(200); r['s6_frappe_directe_donne'] = etat(p)['mmParPixel']
    p.focus('#btn-principal'); p.keyboard.press('Enter'); attendre_phase(p, 'serie'); p.wait_for_timeout(200); r['focus_apres_reference'] = foc()
    attendre_fin_tirs(p, 2500)
    r['compteur_aria_live'] = p.get_attribute('#compteur', 'aria-live')
    r['puces'] = p.evaluate("""(() => { const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); }; const rgb = s => s.match(/[\\d.]+/g).slice(0, 3).map(Number);
      return [...document.querySelectorAll('#bande button')].slice(-2).map(b => { const st = getComputedStyle(b); let f = st.backgroundColor; if (/rgba\\(0, 0, 0, 0\\)/.test(f)) f = 'rgb(255,255,255)'; const a = lum(rgb(st.color)), c = lum(rgb(f)); return {texte: b.textContent, couleur: st.color, fond: f, ratio: Math.round((Math.max(a, c) + 0.05) / (Math.min(a, c) + 0.05) * 100) / 100, nom: b.getAttribute('aria-label') || b.textContent, taille: [Math.round(b.getBoundingClientRect().width), Math.round(b.getBoundingClientRect().height)]}; }); })()""")
    p.focus('#btn-principal'); p.keyboard.press('Enter'); attendre_phase(p, 'resultat'); p.wait_for_timeout(200); r['focus_apres_terminer'] = foc()
    r['trace_numeros'] = p.evaluate("[...document.querySelectorAll('#resultat-corps svg text')].slice(-1).map(t => t.getAttribute('fill'))")
    p.focus('#btn-enregistrer'); p.keyboard.press('Enter'); p.wait_for_timeout(200); r['focus_apres_enregistrer'] = foc()
    p.focus('.onglets button[data-onglet="series"]'); p.keyboard.press('Enter'); p.focus('#series-liste li button'); p.keyboard.press('Enter'); p.wait_for_timeout(200); r['focus_apres_ouverture_detail'] = foc()
    return r

@essai('d23_detail_defile')
def _(s, p):
    ouvrir(p)
    p.evaluate("(() => { const series = []; for (let i = 0; i < 60; i++) series.push({id: 'c' + i, date: new Date(Date.now() - i * 864e5).toISOString(), reglages: {calibre: '.22 LR', distanceM: 25}, mmParPixel: 0.5, centreCible: {x: 240, y: 240}, impacts: [{x: 200, y: 200, t: 1, manuel: false}, {x: 260, y: 230, t: 2, manuel: false}, {x: 250, y: 280, t: 3, manuel: false}], notes: 'note ' + i, source: 'demo'}); localStorage.setItem('appli-tir.series.v1', JSON.stringify({version: 1, series})); })()")
    p.reload(); p.wait_for_function('window.appliTir && window.appliTir.etat'); p.tap('.onglets button[data-onglet="series"]'); p.wait_for_timeout(200)
    d = p.locator('#series-liste li button').nth(59); d.scroll_into_view_if_needed(); r = {'defilement_avant': p.evaluate('scrollY')}; d.tap(); p.wait_for_timeout(300)
    r.update({'defilement_apres': p.evaluate('scrollY'), 'titre': a_l_ecran(p, '#detail-titre'), 'notes_visibles': p.inner_text('#detail-notes') if p.is_visible('#detail-notes') else None})
    return r

@essai('d24_appui_apres_glissement')
def _(s, p):
    r = {}
    cdp = s.ctx.new_cdp_session(p)
    def touche(t, x, y): cdp.send('Input.dispatchTouchEvent', {'type': t, 'touchPoints': [] if t == 'touchEnd' else [{'x': x, 'y': y}]})
    for attente in (0, 300):
        ouvrir(p, 'tirs=0'); demarrer_demo(p); prendre_reference(p); p.wait_for_timeout(300); p.tap('#btn-arreter'); p.wait_for_timeout(150)
        if etat(p)['phase'] != 'accueil': p.wait_for_timeout(750); p.tap('#btn-arreter')
        demarrer_demo(p); p.evaluate("(() => { const z = document.getElementById('zone-taille'); z.value = 60; z.dispatchEvent(new Event('input', {bubbles: true})); })()")
        xa, ya = vers_ecran(p, 240, 240); xb, yb = vers_ecran(p, 470, 470)
        touche('touchStart', xa, ya)
        for k in range(1, 11): touche('touchMove', xa + (xb - xa) * k / 10, ya + (yb - ya) * k / 10)
        touche('touchEnd', xb, yb); z = etat(p)['zone']
        if attente: p.wait_for_timeout(attente)
        p.tap('#btn-principal'); p.wait_for_timeout(500); r[f'{attente} ms'] = {'zone': z, 'phase': etat(p)['phase']}
    return r

@essai('s4_s7_divers')
def _(s, p):
    ouvrir(p); r = {'s4_overscroll': p.evaluate("[getComputedStyle(document.documentElement).overscrollBehaviorY, getComputedStyle(document.body).overscrollBehaviorY]")}
    serie(p, 'tirs=2&intervalle=700'); p.tap('#btn-principal'); attendre_phase(p, 'resultat'); p.tap('#btn-enregistrer'); p.wait_for_timeout(200)
    p.evaluate("(() => { let bloc = 'x'.repeat(1024 * 1024); try { for (let i = 0; ; i++) localStorage.setItem('remplissage' + i, bloc); } catch (e) {} bloc = 'x'.repeat(1024); try { for (let j = 0; ; j++) localStorage.setItem('petit' + j, bloc); } catch (e) {} try { for (let j = 0; ; j++) localStorage.setItem('mini' + j, 'x'); } catch (e) {} })()")
    serie(p, 'tirs=2&intervalle=700')
    r['s7_a_l_ouverture'] = {'persistant': p.evaluate('window.appliTir.stockage.persistant'), 'series_visibles': n_series(p), 'bandeau': bandeau(p)}
    p.tap('#btn-principal'); attendre_phase(p, 'resultat'); p.fill('#resultat-notes', 'n' * 300); p.tap('#btn-enregistrer'); p.wait_for_timeout(300)
    r['s7_enregistrement_stockage_plein'] = {'bandeau': bandeau(p), 'message': msg(p), 'bouton': p.inner_text('#btn-enregistrer'), 'n': n_series(p)}
    p.screenshot(path=DOS + 'R2_stockage_plein.png')
    return r

@essai('libre_arreter_et_bande')
def _(s, p):
    serie(p, 'tirs=4&intervalle=700&graine=2'); r = {}
    b = p.locator('#btn-arreter').bounding_box(); x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
    p.touchscreen.tap(x, y); p.touchscreen.tap(x, y); p.wait_for_timeout(250); r['double_arreter'] = {'phase': etat(p)['phase'], 'bouton': p.inner_text('#btn-arreter'), 'impacts': len(etat(p)['impacts'])}
    # choisir un tir, puis en ajouter un : la sélection tient-elle ? retirer le tir 2 puis annuler le dernier
    p.locator('#bande button').nth(1).tap(); p.wait_for_timeout(150); r['choix_2'] = p.inner_text('#btn-annuler')
    p.locator('#bande button').nth(1).tap(); p.wait_for_timeout(150); r['dechoix'] = p.inner_text('#btn-annuler')
    p.locator('#bande button').nth(1).tap(); p.tap('#btn-ajouter'); toucher_source(p, 80, 400); p.wait_for_timeout(200)
    e = etat(p); r['apres_ajout_avec_selection'] = {'n': len(e['impacts']), 'bouton': p.inner_text('#btn-annuler'), 'manuels': p.locator('#bande .manuel').count()}
    p.tap('#btn-annuler'); p.wait_for_timeout(200); e2 = etat(p); r['retrait'] = {'n': len(e2['impacts']), 'message': msg(p), 'retire_etait_le_2': abs(e2['impacts'][1]['x'] - e['impacts'][1]['x']) > 0.5, 'numeros': p.locator('#bande button').all_inner_texts()}
    p.wait_for_timeout(4000); r['4s_plus_tard'] = len(etat(p)['impacts'])
    p.wait_for_timeout(1000); p.tap('#btn-arreter'); p.wait_for_timeout(800); p.tap('#btn-arreter'); p.wait_for_timeout(300); r['arret_confirme'] = {'phase': etat(p)['phase'], 'reprise_proposee': p.is_visible('#reprise')}
    return r

ecrire('r2_ui' + ('_' + '_'.join(sel) if sel else '') + '.json', R)
