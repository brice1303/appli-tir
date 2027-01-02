# SECOND PASSAGE : même script qu au premier passage (lot_a2_erreur_restante.py), sorties préfixées p2_.
# Lot A, complément : un message d'erreur reste-t-il affiché une fois le champ corrigé ?
from p2_outils import *
L = 'A'
LIRE = "() => [...document.querySelectorAll('.feuille .champ')].map((c) => ({ champ: c.querySelector('label').innerText, erreur: (() => { const e = c.querySelector('.erreur'); return e && !e.hidden ? e.innerText : null; })(), invalide: c.querySelector('input, select').getAttribute('aria-invalid'), decrit: c.querySelector('input, select').getAttribute('aria-describedby') })).filter((c) => c.erreur || c.invalide)"
with sync_playwright() as pw:
    s = S(pw); p = s.ouvrir(); s.choisir('c50'); s.materiel()
    # Arme : nom vide, puis nom corrigé et distance fausse
    p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); s.arme('', distance='25', ouvrir=False); un = p.evaluate(LIRE)
    s.arme('Carabine', distance='0', ouvrir=False); deux = p.evaluate(LIRE); s.cap('A_erreur_restante_arme')
    note(L, 'A40 arme : nom vide refusé, puis nom corrigé et distance 0 : le message du nom corrigé disparaît', len(deux) == 1 and deux[0]['champ'].startswith('Distance'), f"après la 1re tentative : {un} ; après la 2e (nom rempli, distance 0) : {deux}")
    s.arme('Carabine', distance='25', ouvrir=False); note(L, 'A41 arme : une fois tout corrigé, la fiche est gardée', p.query_selector('.voile') is None and len(s.listes()['armes']) == 1)
    # Lot : nom vide, puis nom corrigé et stock faux
    p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom'); s.lot('', stock='50', ouvrir=False); un = p.evaluate(LIRE)
    s.lot('Lot 1', stock='abc', ouvrir=False); deux = p.evaluate(LIRE)
    note(L, 'A42 lot : nom vide refusé, puis nom corrigé et stock « abc » : le message du nom corrigé disparaît', len(deux) == 1 and deux[0]['champ'].startswith('Cartouches'), f"après la 1re : {un} ; après la 2e : {deux}")
    s.lot('Lot 1', stock='50', seuil='x', ouvrir=False); trois = p.evaluate(LIRE)
    note(L, 'A43 lot : stock corrigé, seuil « x » : seul le message du seuil reste', len(trois) == 1 and trois[0]['champ'].startswith('Me prévenir'), str(trois))
    note(L, 'A44 les champs en erreur sont reliés à leur message pour un lecteur d\'écran (aria-describedby)', all(c['decrit'] for c in trois), f"aria-describedby : {[c['decrit'] for c in trois]}")
    s.fermer()
sauver('lot_a2_resultats.json')
