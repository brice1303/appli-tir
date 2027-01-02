# SECOND PASSAGE. Suite du contrôle E50 : une fois le doublon « Mon arme » apparu (deux onglets de la bêta 4 ouverts au même instant sur une arme
# laissée par la bêta 3), que voit le tireur, et peut-il s'en sortir seul ? Le doublon est provoqué comme dans p2_lot_e_passage.py (course) :
# l'état laissé par la bêta 3 est remis dans la base, puis les deux onglets sont rechargés par un signal commun, jusqu'à ce que le doublon apparaisse.
import traceback
from p2_outils import *
L = 'E'
URL = 'http://127.0.0.1:8094/appli-tir/'
assert open(TMP + 'passage/pointeur.txt').read().strip() == '/home/claude/clone-tir/app'
REGLER_B3 = """(arme) => new Promise((ok, ko) => { const d = indexedDB.open('tir'); d.onsuccess = () => { const b = d.result, t = b.transaction(['reglages', 'armes'], 'readwrite');
  t.objectStore('armes').clear(); t.objectStore('reglages').put({ cle: 'arme', valeur: arme, modifie_le: new Date().toISOString() }); t.oncomplete = () => { b.close(); ok(true); }; t.onerror = () => ko(t.error); }; d.onerror = () => ko(d.error); })"""
try:
    with sync_playwright() as pw:
        s = S(pw, base=URL); a = s.ouvrir(); s.choisir('c50'); b = s.nouvelle(); s.ouvrir(page=b); c = s.nouvelle(); c.goto(URL + 'manifest.webmanifest'); essais = 0; fiches = []
        while essais < 40 and len(fiches) != 2:
            essais += 1
            for q in (a, b): q.evaluate("() => { window.__signal = new BroadcastChannel('contre-essai'); window.__signal.onmessage = () => location.reload(); }")
            c.evaluate(REGLER_B3, dict(clicValeur=0.25, clicUnite='moa', distanceM=25, calibreMm=9)); c.evaluate("new BroadcastChannel('contre-essai').postMessage('recharger')")
            for q in (a, b): q.wait_for_timeout(250); q.wait_for_function('window.tir && window.tir.etat().route && !window.__signal')
            a.wait_for_timeout(700); fiches = s.base_de_donnees(page=c)['magasins']['armes']
        if len(fiches) != 2:
            note(L, 'E50b suite du doublon', None, f"non fait : le doublon n'est pas apparu en {essais} rechargements au même instant")
        else:
            ea, eb = s.etat(page=a)['arme'], s.etat(page=b)['arme']
            note(L, 'E50b constat P2 : le doublon est apparu', 'info', f"au {essais}e rechargement au même instant : fiches {[(x['nom'], x['distanceM'], x['calibreMm']) for x in fiches]} ; arme de l'onglet A : fiche n° {[x['id'] for x in fiches].index(ea['id']) + 1} ; de l'onglet B : fiche n° {[x['id'] for x in fiches].index(eb['id']) + 1}")
            for q in (a, b): q.reload(); q.wait_for_function('window.tir && window.tir.etat().route')
            a.wait_for_timeout(500); f2 = s.base_de_donnees(page=c)['magasins']['armes']; ea, eb = s.etat(page=a)['arme'], s.etat(page=b)['arme']
            s.page = a; s.materiel(); li = s.listes(); s.cap('E_doublon_mon_arme')
            note(L, 'E50c constat P2 : après rechargement des deux onglets, le doublon reste', 'info', f"{len(f2)} fiches ; les deux onglets ont maintenant la même arme : {ea['id'] == eb['id']} ; Matériel affiche : {[x['texte'] for x in li['armes']]}")
            autre = next(x for x in li['armes'] if x['id'] != ea['id'])
            a.tap(f"[data-arme=\"{autre['id']}\"]"); a.wait_for_selector('.feuille [data-action="garder"]'); a.fill('#fiche-arme-distance', '50'); a.tap('.feuille [data-action="garder"]'); a.wait_for_timeout(300)
            ouverte = a.query_selector('.voile') is not None; msg = [e.inner_text() for e in a.query_selector_all('.feuille .erreur, .feuille .echec, .feuille [role="alert"]') if e.inner_text().strip()]
            note(L, 'E50d constat P2 : modifier la distance d\'une des deux fiches « Mon arme » sans toucher à son nom', 'info', f"fiche gardée : {not ouverte} ; message : {msg or 'aucun'}")
            if ouverte: a.keyboard.press('Escape'); s.feuille_fermee()
            milieu = supprimer_fiche(s, f"[data-arme=\"{autre['id']}\"]"); f3 = s.base_de_donnees(page=c)['magasins']['armes']; li = s.listes()
            note(L, 'E50e P2 : le tireur peut supprimer la fiche en double ; il reste une fiche « Mon arme », par défaut', len(f3) == 1 and f3[0]['id'] == ea['id'] and 'Par défaut' in li['armes'][0]['texte'], f"bouton : « {milieu} » ; il reste : {[x['texte'] for x in li['armes']]} ; console : {s.logs}")
        s.fermer()
except Exception:
    traceback.print_exc(); note(L, 'E50b script interrompu', None, traceback.format_exc()[-400:])
sauver('lot_e_resultats_doublon_suite.json')
