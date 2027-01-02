# Lot F : passage de la bêta 2 (version en ligne, extraite du dépôt par « git archive », lecture seule) à la bêta 3, à la même adresse locale.
# Mon serveur de la bêta 2 du contre-essai précédent (serveur.py, en-têtes du site réel : max-age=600) sert le dossier écrit dans un fichier pointeur.
import os, shutil, tempfile, traceback
from outils import *
L = 'F'
URL = 'http://127.0.0.1:8094/appli-tir/'
P = '/tmp/ce-b3/passage/'
servir = lambda d: open(P + 'pointeur.txt', 'w').write(P + d)
kw = dict(headless=True, viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR')
LIRE = """async () => { const c = {}; for (const n of await caches.keys()) c[n] = (await (await caches.open(n)).keys()).length;
  return { version: window.tir ? window.tir.version : null, ecrit: (document.querySelector('#version') || {}).innerText || null, caches: c, controle: !!navigator.serviceWorker.controller, photo: !!document.querySelector('#btn-photo') }; }"""
profil = tempfile.mkdtemp(prefix='ce-b3-passage-')
try:
    with sync_playwright() as pw:
        servir('vb2')
        ctx = pw.chromium.launch_persistent_context(profil, **kw); s = S(pw, ctx=ctx, base=URL); p = s.ouvrir(); s.choisir('c50')
        p.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000)
        s.essai_pret(); s.tirer(3); p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts')
        p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '25'); p.select_option('#arme-calibre', '5.6'); p.tap('[data-action="garder"]'); p.wait_for_selector('#arme-serie'); p.wait_for_timeout(300)
        r_b2 = s.resultat()
        p.tap('nav.onglets a[href="#/tir"]'); p.wait_for_selector('#btn-essai'); s.essai_pret(); s.tirer(2); p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); r_b2b = s.resultat()
        p.evaluate("location.hash = '#/tir'"); p.wait_for_selector('#btn-essai'); a = p.evaluate(LIRE)
        note(L, 'F01 bêta 2 installée, 2 séries tirées', a['version'] == '1.0.0-beta.2' and list(a['caches']) == ['mouche-1.0.0-beta.2'] and not a['photo'], f"{a} ; série 1 : {r_b2['impacts']} impacts, {r_b2['groupement']}, {r_b2['score']}, {r_b2['calcule']} ; série 2 : {r_b2b['impacts']} impacts, {r_b2b['groupement']}")
        ctx.close()
        servir('vb3')                                   # la mise en ligne
        ctx = pw.chromium.launch_persistent_context(profil, **kw); s = S(pw, ctx=ctx, base=URL); p = s.ouvrir(graine=False); p.wait_for_timeout(300); un = p.evaluate(LIRE)
        t = 0
        while t < 12000 and list(p.evaluate('caches.keys()')) != ['mouche-1.0.0-beta.3']: p.wait_for_timeout(300); t += 300
        p.wait_for_timeout(1000)
        note(L, 'F02 première ouverture après la mise en ligne', 'info', f"à l'ouverture : version {un['version']}, caches {un['caches']} ; {t / 1000:.1f} s plus tard : caches {p.evaluate('caches.keys()')} ; la page ouverte ne se recharge pas seule (version à l'écran : {p.evaluate('window.tir.version')})")
        ctx.close()
        ctx = pw.chromium.launch_persistent_context(profil, **kw); s = S(pw, ctx=ctx, base=URL); p = s.ouvrir(graine=False); p.wait_for_timeout(600); deux = p.evaluate(LIRE)
        note(L, 'F03 deuxième ouverture : la bêta 3 est là', deux['version'] == '1.0.0-beta.3' and deux['ecrit'] == 'Mouche · version 1.0 bêta 3' and list(deux['caches']) == ['mouche-1.0.0-beta.3'] and deux['caches']['mouche-1.0.0-beta.3'] == 26 and deux['photo'], str(deux))
        s.cap('F_deuxieme_ouverture_beta3')
        p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]'); lignes = [x.inner_text().replace('\n', ' ') for x in p.query_selector_all('[data-serie]')]
        p.query_selector_all('[data-serie]')[-1].tap(); p.wait_for_selector('#val-impacts'); r_b3 = s.resultat()
        memes = all(r_b3[k] == r_b2[k] for k in ('impacts', 'groupement', 'score', 'ecart', 'calcule'))
        note(L, 'F04 les séries tirées en bêta 2 sont toujours là, identiques', len(lignes) == 2 and memes and s.etat()['cible'] == 'c50' and s.etat()['arme'] is not None, f"{len(lignes)} séries : {lignes} ; première série rouverte : {r_b3['impacts']} impacts, {r_b3['groupement']}, {r_b3['score']}, {r_b3['calcule']} ; identique à la bêta 2 : {memes} ; cible {s.etat()['cible']}, arme {s.etat()['arme']}")
        p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir'); r = s.donner(PHOTOS + 'a4_paysage_56.png')
        ok = r[0] == 'correction'
        if ok: p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]')
        note(L, 'F05 après la mise à jour, une photo analysée s\'ajoute aux séries de la bêta 2', ok and len(p.query_selector_all('[data-serie]')) == 3, f"{len(p.query_selector_all('[data-serie]'))} séries ; console : {s.logs[:3]}")
        base = p.evaluate("indexedDB.databases().then((b) => b.map((x) => x.name + ' v' + x.version))")
        note(L, 'F06 base de données après le passage', 'info', str(base))
        ctx.close()
        # sans réseau après la mise à jour
        ctx = pw.chromium.launch_persistent_context(profil, args=['--proxy-server=http://127.0.0.1:9', '--proxy-bypass-list=<-loopback>'], **kw)
        servir('inexistant'); s = S(pw, ctx=ctx, base=URL)
        try:
            p = s.ouvrir(graine=False); p.wait_for_timeout(500); h = p.evaluate(LIRE)
            p.evaluate("location.hash = '#/progression'"); p.wait_for_selector('[data-serie]')
            note(L, 'F07 bêta 3 mise à jour, puis serveur muet : l\'appli s\'ouvre encore', h['version'] == '1.0.0-beta.3' and len(p.query_selector_all('[data-serie]')) == 3, f"{h} ; {len(p.query_selector_all('[data-serie]'))} séries")
        except Exception as ex: note(L, 'F07 bêta 3 mise à jour, puis serveur muet', False, str(ex)[:300])
        ctx.close()
except Exception:
    note(L, 'F passage', False, 'exception du script : ' + traceback.format_exc()[-700:])
finally:
    shutil.rmtree(profil, ignore_errors=True); servir('vb3')
sauver('lot_f_resultats.json')
