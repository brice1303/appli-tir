# TROISIÈME CONTRÔLE. Défaut N1 du second passage : deux pages de la bêta 4 ouvertes au même instant sur une arme laissée par la bêta 3
# créaient deux fiches « Mon arme ». L'équipe annonce une reprise en une seule transaction. Je rejoue mon scénario (p2_lot_e_doublon_suite.py,
# p2_lot_e_passage.py « course ») bien plus de 20 fois, et je compte les essais avec doublon.
#   A. état laissé par la bêta 3 remis à la main dans la base, deux onglets rechargés au même instant par un signal commun : 3 navigateurs x 15 essais ;
#   B. vraies données de la bêta 3 (profil gardé sur disque, bêta 3 installée et utilisée, mise en ligne, première ouverture), puis deux onglets ouverts sans attendre : 8 essais ;
#   C. comme A, avec trois onglets : 10 essais ;
#   D. contrôle négatif : le scénario A sur le code du second passage (copie gardée dans /tmp), pour savoir si mon scénario voit encore le défaut.
# Lancé deux fois : la sortie du premier lancement est gardée dans p3_n1_sortie_premier_lancement.txt et p3_n1_essais_premier_lancement.json
# (63 essais sans doublon ; son contrôle D n'avait pas reproduit le défaut, d'où p3_n1_controle.py).
# Usage : python3 p3_n1_deux_pages.py
import shutil, tempfile, traceback
from p3_outils import *
L = 'E'
URL = 'http://127.0.0.1:8094/appli-tir/'
POINTEUR = TMP + 'passage/pointeur.txt'
VB3, VB4, VP2 = TMP + 'passage/vb3/app', '/home/claude/clone-tir/app', TMP + 'copie2/app'
KW = dict(headless=True, viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR', timezone_id='Europe/Paris')
ARME = dict(clicValeur=0.25, clicUnite='moa', distanceM=25, calibreMm=9)
REGLER_B3 = """(arme) => new Promise((ok, ko) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const b = d.result, t = b.transaction(['reglages', 'armes'], 'readwrite');
  t.objectStore('armes').clear(); t.objectStore('reglages').put({ cle: 'arme', valeur: arme, modifie_le: new Date().toISOString() }); t.oncomplete = () => { b.close(); ok(true); }; t.onerror = () => ko(t.error); }; d.onerror = () => ko(d.error); })"""
LIRE_BASE = """() => new Promise((ok, ko) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const b = d.result, t = b.transaction(['reglages', 'armes']); const f = t.objectStore('armes').getAll(), r = t.objectStore('reglages').get('arme');
  t.oncomplete = () => { b.close(); ok({ fiches: f.result, reglage: r.result ? r.result.valeur : null }); }; t.onerror = () => ko(t.error); }; d.onerror = () => ko(d.error); })"""


def servir(d): open(POINTEUR, 'w').write(d)
def session(pw, profil): s = S(pw, ctx=pw.chromium.launch_persistent_context(profil, **KW), base=URL); return s, s.page


def juger(cas, base, armes_des_pages):
    """Un essai est bon si : une seule fiche, « Mon arme », aux valeurs de la bêta 3 ; le réglage la désigne ; toutes les pages ont cette arme."""
    f, r = base['fiches'], base['reglage']
    bon = len(f) == 1 and f[0]['nom'] == 'Mon arme' and all(f[0][k] == v for k, v in ARME.items()) and r is not None and r.get('id') == f[0]['id'] and all(a and a.get('id') == f[0]['id'] for a in armes_des_pages)
    return dict(cas=cas, fiches=[x['nom'] for x in f], meme_arme=len(set((a or {}).get('id') for a in armes_des_pages)) == 1, bon=bon)


def rechargements(pw, n, onglets, dossier, nom):
    """n essais : état de la bêta 3 remis à la main, puis tous les onglets rechargés au même instant."""
    servir(dossier); mesures = []
    s = S(pw, base=URL); pages = [s.ouvrir()]; s.choisir('c50')
    for _ in range(onglets - 1): q = s.nouvelle(); s.ouvrir(page=q); pages.append(q)
    c = s.nouvelle(); c.goto(URL + 'manifest.webmanifest')
    for k in range(n):
        for q in pages: q.evaluate("() => { window.__signal = new BroadcastChannel('contre-essai'); window.__signal.onmessage = () => location.reload(); }")
        c.evaluate(REGLER_B3, ARME); c.evaluate("new BroadcastChannel('contre-essai').postMessage('recharger')")
        for q in pages: q.wait_for_timeout(250); q.wait_for_function('window.tir && window.tir.etat().route && !window.__signal')
        pages[0].wait_for_timeout(700)
        mesures.append(juger(f'{nom}, essai {k + 1}', c.evaluate(LIRE_BASE), [s.etat(page=q)['arme'] for q in pages]))
    journal = list(s.logs); s.fermer(); servir(VB4)
    return mesures, journal


def vraies_donnees(pw, n):
    mesures, journal = [], []
    for essai in range(n):
        profil = tempfile.mkdtemp(prefix='ce-b4-passage-')
        try:
            servir(VB3); s, p = session(pw, profil); s.ouvrir(); s.choisir('c50'); p.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000); s.serie_simulee(3)
            p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.select_option('#arme-clic', '0.25|moa'); p.fill('#arme-distance', '25'); p.select_option('#arme-calibre', '9'); p.tap('.feuille [data-action="garder"]'); p.wait_for_selector('#arme-serie'); p.wait_for_timeout(300)
            avant = p.evaluate(LIRE_BASE); assert avant['fiches'] == [] and avant['reglage'] and 'id' not in avant['reglage'], avant
            s.ctx.close()
            servir(VB4); s, p = session(pw, profil); s.ouvrir(graine=False); t = 0
            while t < 15000 and list(p.evaluate('caches.keys()')) != ['mouche-1.0.0-beta.4']: p.wait_for_timeout(300); t += 300
            p.wait_for_timeout(800); encore_b3 = p.evaluate('window.tir.version'); pas_encore = p.evaluate(LIRE_BASE); s.ctx.close()
            s, a = session(pw, profil); b = s.nouvelle()
            a.goto(URL, wait_until='commit'); b.goto(URL, wait_until='commit')
            for q in (a, b): q.wait_for_function('window.tir && window.tir.etat().route')
            a.wait_for_timeout(800); m = juger(f'vraies données de la bêta 3, essai {essai + 1}', a.evaluate(LIRE_BASE), [s.etat(page=q)['arme'] for q in (a, b)])
            m['versions'] = [encore_b3, a.evaluate('window.tir.version'), b.evaluate('window.tir.version')]; m['fiches_avant_les_deux_onglets'] = len(pas_encore['fiches']); mesures.append(m); journal += s.logs; s.ctx.close()
        finally:
            shutil.rmtree(profil, ignore_errors=True); servir(VB4)
    return mesures, journal


try:
    with sync_playwright() as pw:
        tout, journaux = [], []
        for nav in range(3):
            m, j = rechargements(pw, 15, 2, VB4, f'A, navigateur {nav + 1}, deux onglets rechargés au même instant'); tout += m; journaux += j
        a = list(tout); print('A', [x['fiches'] for x in a], flush=True)
        b, j = vraies_donnees(pw, 8); journaux += j; print('B', b, flush=True)
        c, j = rechargements(pw, 10, 3, VB4, 'C, trois onglets rechargés au même instant'); journaux += j; print('C', [x['fiches'] for x in c], flush=True)
        for nom, m in (('A. état de la bêta 3 remis à la main, deux onglets rechargés au même instant', a), ('B. vraies données de la bêta 3, deux onglets ouverts sans attendre', b), ('C. trois onglets rechargés au même instant', c)):
            mauvais = [x for x in m if not x['bon']]
            note(L, f"E70 P3 (défaut N1) {nom} : une seule fiche « Mon arme », la même arme sur toutes les pages", not mauvais, f"{len(m)} essais ; avec doublon ou armes différentes : {len(mauvais)} {mauvais or ''}" + (f" ; versions à l'écran (1re ouverture, puis les deux onglets) : {sorted(set(tuple(x['versions']) for x in m))} ; fiches avant l'ouverture des deux onglets : {sorted(set(x['fiches_avant_les_deux_onglets'] for x in m))}" if nom.startswith('B') else ''))
        total = a + b + c
        note(L, 'E71 P3 (défaut N1) total : aucun essai avec doublon', all(x['bon'] for x in total), f"{len(total)} essais, {sum(1 for x in total if len(x['fiches']) != 1)} avec doublon, {sum(1 for x in total if not x['meme_arme'])} avec des armes différentes d'une page à l'autre")
        note(L, 'E72 P3 console pendant ces essais', not journaux, str(journaux[:6]))
        d, j = rechargements(pw, 20, 2, VP2, 'D, code du second passage, deux onglets rechargés au même instant'); print('D', [x['fiches'] for x in d], flush=True)
        nb = sum(1 for x in d if len(x['fiches']) != 1)
        note(L, 'E73 constat P3 : le même scénario A sur le code du second passage (contrôle négatif)', 'info', f"{nb} essais avec doublon sur {len(d)} (code du second passage servi depuis ma copie dans /tmp). Ce scénario dépend de l'instant : au premier lancement de ce script, 0 sur 20 (p3_n1_sortie_premier_lancement.txt, où ce contrôle est noté en échec). Le contrôle négatif qui tranche est dans p3_n1_controle.py (E76, E77)")
        json.dump(dict(A=a, B=b, C=c, D=d), open(DOSSIER + 'p3_n1_essais.json', 'w'), ensure_ascii=False, indent=1)
except Exception:
    traceback.print_exc(); note(L, 'E7x script interrompu', None, traceback.format_exc()[-600:])
finally:
    servir(VB4)
sauver('lot_e_resultats_n1.json')
