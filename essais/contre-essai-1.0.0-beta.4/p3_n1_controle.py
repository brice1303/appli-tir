# TROISIÈME CONTRÔLE. Défaut N1, suite : le contrôle négatif de p3_n1_deux_pages.py (E73) n'a pas reproduit le doublon sur le code du second
# passage (0 sur 20) : le rechargement simultané dépend trop de l'instant. Ici, un scénario plus serré, joué sur les deux codes :
#   E. deux pages déjà ouvertes appellent la reprise de l'arme au même signal (le module de l'appli est appelé directement, sans rechargement) ;
#   F. une seule page lance deux reprises en même temps ;
#   D. le rechargement simultané de p3_n1_deux_pages.py, rejoué 60 fois sur le code du second passage.
# « Code du second passage » : ma copie de app/ du 27/12 à 21 h 49, gardée dans /tmp (mêmes empreintes que p2_empreintes_app.txt).
import traceback
from p3_outils import *
L = 'E'
URL = 'http://127.0.0.1:8094/appli-tir/'
POINTEUR = TMP + 'passage/pointeur.txt'
VB4, VP2 = '/home/claude/clone-tir/app', TMP + 'copie2/app'
ARME = dict(clicValeur=0.25, clicUnite='moa', distanceM=25, calibreMm=9)
REGLER_B3 = """(arme) => new Promise((ok, ko) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const b = d.result, t = b.transaction(['reglages', 'armes'], 'readwrite');
  t.objectStore('armes').clear(); t.objectStore('reglages').put({ cle: 'arme', valeur: arme, modifie_le: new Date().toISOString() }); t.oncomplete = () => { b.close(); ok(true); }; t.onerror = () => ko(t.error); }; d.onerror = () => ko(d.error); })"""
LIRE_BASE = """() => new Promise((ok, ko) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const b = d.result, t = b.transaction(['reglages', 'armes']); const f = t.objectStore('armes').getAll(), r = t.objectStore('reglages').get('arme');
  t.oncomplete = () => { b.close(); ok({ fiches: f.result, reglage: r.result ? r.result.valeur : null }); }; t.onerror = () => ko(t.error); }; d.onerror = () => ko(d.error); })"""
ECOUTER = """() => { window.__rendu = null; const c = new BroadcastChannel('contre-essai-reprise'); c.onmessage = async () => { c.close(); const m = await import('./js/base.js'); try { window.__rendu = await m.reprendreDonnees(); } catch (e) { window.__rendu = { erreur: String(e) }; } }; return import('./js/base.js').then(() => true); }"""
DEUX_FOIS = """async () => { const m = await import('./js/base.js'); return Promise.all([m.reprendreDonnees(), m.reprendreDonnees()]); }"""


def servir(d): open(POINTEUR, 'w').write(d)
def quel_code(page): return 'troisième contrôle (une seule transaction)' if page.evaluate("fetch('js/base.js', { cache: 'no-store' }).then((r) => r.text()).then((t) => t.includes('UNE seule transaction'))") else 'second passage'
def bon(base, rendus):
    f, r = base['fiches'], base['reglage']
    return len(f) == 1 and f[0]['nom'] == 'Mon arme' and all(f[0][k] == v for k, v in ARME.items()) and r is not None and r.get('id') == f[0]['id'] and all(x and x.get('id') == f[0]['id'] for x in rendus)


def deux_pages(pw, dossier, n):
    servir(dossier); s = S(pw, base=URL); a = s.ouvrir(); s.choisir('c50'); b = s.nouvelle(); s.ouvrir(page=b); c = s.nouvelle(); c.goto(URL + 'manifest.webmanifest'); code = quel_code(a); m = []
    for k in range(n):
        c.evaluate(REGLER_B3, ARME)
        for q in (a, b): q.evaluate(ECOUTER)
        c.evaluate("new BroadcastChannel('contre-essai-reprise').postMessage('reprendre')")
        for q in (a, b): q.wait_for_function('window.__rendu !== null')
        base = c.evaluate(LIRE_BASE); rendus = [q.evaluate('window.__rendu') for q in (a, b)]; m.append(dict(fiches=len(base['fiches']), bon=bon(base, rendus)))
    j = list(s.logs); s.fermer(); servir(VB4); return code, m, j


def une_page(pw, dossier, n):
    servir(dossier); s = S(pw, base=URL); a = s.ouvrir(); s.choisir('c50'); code = quel_code(a); m = []
    for k in range(n):
        a.evaluate(REGLER_B3, ARME); rendus = a.evaluate(DEUX_FOIS); base = a.evaluate(LIRE_BASE); m.append(dict(fiches=len(base['fiches']), bon=bon(base, rendus)))
    j = list(s.logs); s.fermer(); servir(VB4); return code, m, j


def rechargements(pw, dossier, n):
    servir(dossier); s = S(pw, base=URL); a = s.ouvrir(); s.choisir('c50'); b = s.nouvelle(); s.ouvrir(page=b); c = s.nouvelle(); c.goto(URL + 'manifest.webmanifest'); code = quel_code(a); m = []
    for k in range(n):
        for q in (a, b): q.evaluate("() => { window.__signal = new BroadcastChannel('contre-essai'); window.__signal.onmessage = () => location.reload(); }")
        c.evaluate(REGLER_B3, ARME); c.evaluate("new BroadcastChannel('contre-essai').postMessage('recharger')")
        for q in (a, b): q.wait_for_timeout(250); q.wait_for_function('window.tir && window.tir.etat().route && !window.__signal')
        a.wait_for_timeout(700); base = c.evaluate(LIRE_BASE); m.append(dict(fiches=len(base['fiches']), bon=bon(base, [s.etat(page=q)['arme'] for q in (a, b)])))
    s.fermer(); servir(VB4); return code, m


try:
    with sync_playwright() as pw:
        code, e_new, j1 = deux_pages(pw, VB4, 40); print('E nouveau', code, [x['fiches'] for x in e_new], flush=True)
        note(L, 'E74 P3 (défaut N1) deux pages appellent la reprise de l\'arme au même signal, 40 fois : une seule fiche, la même arme rendue aux deux', code.startswith('troisième') and all(x['bon'] for x in e_new), f"code servi : {code} ; essais avec doublon : {sum(1 for x in e_new if x['fiches'] != 1)} sur {len(e_new)} ; console : {j1[:3]}")
        code, f_new, j2 = une_page(pw, VB4, 20); print('F nouveau', code, [x['fiches'] for x in f_new], flush=True)
        note(L, 'E75 P3 (défaut N1) une page lance deux reprises en même temps, 20 fois : une seule fiche', code.startswith('troisième') and all(x['bon'] for x in f_new), f"code servi : {code} ; essais avec doublon : {sum(1 for x in f_new if x['fiches'] != 1)} sur {len(f_new)} ; console : {j2[:3]}")
        code, e_old, _ = deux_pages(pw, VP2, 40); print('E ancien', code, [x['fiches'] for x in e_old], flush=True)
        nb = sum(1 for x in e_old if x['fiches'] != 1)
        note(L, 'E76 P3 contrôle négatif : le scénario E74, sur le code du second passage, produit le doublon', code == 'second passage' and nb > 0, f"code servi : {code} ; essais avec doublon : {nb} sur {len(e_old)}")
        code, f_old, _ = une_page(pw, VP2, 20); print('F ancien', code, [x['fiches'] for x in f_old], flush=True)
        nb2 = sum(1 for x in f_old if x['fiches'] != 1)
        note(L, 'E77 P3 contrôle négatif : le scénario E75, sur le code du second passage, produit le doublon', code == 'second passage' and nb2 > 0, f"code servi : {code} ; essais avec doublon : {nb2} sur {len(f_old)}")
        d_old = []
        for nav in range(3):
            code, m = rechargements(pw, VP2, 20); d_old += m; print('D ancien', code, [x['fiches'] for x in m], flush=True)
        nb3 = sum(1 for x in d_old if x['fiches'] != 1)
        note(L, 'E78 constat P3 : rechargement simultané de deux onglets sur le code du second passage, 60 essais de plus', 'info', f"code servi : {code} ; essais avec doublon : {nb3} sur {len(d_old)} (plus les 0 sur 20 de E73) : ce scénario-là dépend de l'instant")
        json.dump(dict(E_nouveau=e_new, F_nouveau=f_new, E_ancien=e_old, F_ancien=f_old, D_ancien=d_old), open(DOSSIER + 'p3_n1_controle_essais.json', 'w'), ensure_ascii=False, indent=1)
except Exception:
    traceback.print_exc(); note(L, 'E7x script interrompu', None, traceback.format_exc()[-600:])
finally:
    servir(VB4)
sauver('lot_e_resultats_n1_controle.json')
