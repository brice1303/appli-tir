# Lot A, complément : un tireur a deux armes. Il analyse la photo d'une cible tirée avec celle qui n'est PAS par défaut.
# Que voit-il, que devient le score, le stock, et que se passe-t-il s'il corrige « l'arme de cette série » ?
from outils import *
L = 'A'
with sync_playwright() as pw:
    s = S(pw); p = s.ouvrir(); s.choisir('c50')
    s.lot('Lot 22', '5.6', '100', ''); s.lot('Lot 9', '9', '100', ''); lots = {l['designation']: l['id'] for l in s.base_de_donnees()['magasins']['munitions']}
    s.arme('Pistolet 9', '0.25|moa', '25', '9', lot=lots['Lot 9']); s.arme('Carabine 22', '0.125|moa', '50', '5.6', lot=lots['Lot 22'])
    s.aller('#/tir', '#btn-photo'); accueil = p.inner_text('main').replace('\n', ' ')
    note(L, 'A50 constat : l\'accueil rappelle-t-il l\'arme par défaut en cours (celle qui servira à la prochaine série) ? ' + ('oui' if 'Pistolet 9' in accueil else 'non'), 'info', f"accueil : « {accueil[:230]} »")
    # la cible a été tirée à la carabine .22 : 15 balles, dont 5 doublés
    s.aller('#/photo', '#btn-photo-choisir'); avant = p.inner_text('main').replace('\n', ' '); s.donner(PHOTOS + 'doubles_5.6_noir_1.png'); e = s.photo(); ecran = p.inner_text('main').replace('\n', ' ')
    note(L, 'A51 constat : l\'écran photo (avant ou après l\'analyse) dit-il avec quelle arme la série sera comptée ? ' + ('oui' if ('Pistolet 9' in avant or 'Pistolet 9' in ecran) else 'non'), 'info', f"taille des trous préremplie : {p.input_value('#photo-calibre')} ; alerte de taille : {None if p.is_hidden('#photo-taille') else p.inner_text('#photo-taille')} ; {len(e['impacts'])} impacts proposés pour 15 balles ; le nom de l'arme n'apparaît nulle part sur ces deux écrans")
    n = len(e['impacts']); imp = e['impacts']; s.valider_photo(); r = s.resultat(); st = {l['designation']: l['stock'] for l in s.base_de_donnees()['magasins']['munitions']}
    sc9, _ = score(imp, modele('c50'), 9); sc22, _ = score(imp, modele('c50'), 5.6)
    note(L, 'A52 constat : la série est comptée pour l\'arme par défaut (9 mm), le lot de 9 mm baisse', 'info', f"« {r['calcule']} » ; score {r['score']} (avec des trous de 9 mm : {sc9} ; avec des trous de 5,6 mm : {sc22}) ; stocks : {st} ; « {r['stock']} »")
    # il s'en aperçoit sur le résultat et corrige « l'arme de cette série »
    boutons = [b.inner_text().strip() for b in p.query_selector_all('#reglage button')]
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); choix = p.evaluate("() => [...document.querySelectorAll('.feuille label')].map((l) => l.innerText)")
    p.select_option('#arme-clic', '0.125|moa'); p.fill('#arme-distance', '50'); p.select_option('#arme-calibre', '5.6'); p.tap('.feuille [data-action="garder"]'); s.feuille_fermee(); p.wait_for_timeout(250)
    r2 = s.resultat(); f = {a['nom']: a for a in s.base_de_donnees()['magasins']['armes']}; st2 = {l['designation']: l['stock'] for l in s.base_de_donnees()['magasins']['munitions']}; ea = s.etat()['arme']
    note(L, 'A53 constat : corriger « l\'arme de cette série » permet-il de choisir l\'autre arme (sa fiche) ? non', 'info', f"boutons du résultat : {boutons} ; champs de la feuille « Ton arme » : {choix} (pas de choix parmi les fiches)")
    intacte = f['Pistolet 9']['calibreMm'] == 9 and f['Pistolet 9']['distanceM'] == 25
    note(L, 'A54 « Modifier l\'arme de cette série » ne change que cette série : la fiche de l\'arme par défaut reste intacte', intacte, f"après correction (1/8 de minute, 50 m, .22) : fiche « Pistolet 9 » = {f['Pistolet 9']['clicValeur']} {f['Pistolet 9']['clicUnite']}, {f['Pistolet 9']['distanceM']} m, calibre {f['Pistolet 9']['calibreMm']} mm, lot {'Lot 9' if f['Pistolet 9']['munition_id'] == lots['Lot 9'] else f['Pistolet 9']['munition_id']} ; arme par défaut : {ea['nom']}, {ea['calibreMm']} mm ; série : « {r2['calcule']} » ; stocks inchangés : {st2}")
    s.materiel(); s.cap('A_fiche_arme_par_defaut_ecrasee'); note(L, 'A55 constat : liste des armes après cette correction', 'info', str([a['texte'] for a in s.listes()['armes']]))
    s.fermer()
sauver('lot_a3_resultats.json')
