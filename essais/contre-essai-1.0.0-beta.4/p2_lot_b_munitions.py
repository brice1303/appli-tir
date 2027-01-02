# SECOND PASSAGE. Même script qu'au premier passage ; textes changés à dessein par l'équipe : « Nom du lot », « vraie série gardée »,
# « il reste aujourd'hui », lot « Vide », lot qui n'avait plus assez de cartouches, « Confirmer la suppression », arme détachée annoncée, espaces dans un nombre.
# Lot B : onglet Matériel, munitions. Les séries « réelles » viennent ici de l'analyse d'une photo de synthèse ;
# la série à la caméra (film injecté) et la série interrompue sont au lot F.
import traceback
from p2_outils import *
L = 'B'
PHOTO = PHOTOS + 'un_double_10_5.6_noir_propre.png'
ERR = "() => [...document.querySelectorAll('.feuille .champ[data-erreur] .erreur')].filter((e) => !e.hidden).map((e) => e.innerText)"


def lots(s): return {l['designation']: l for l in s.base_de_donnees()['magasins']['munitions']}
def stock(s, nom): return lots(s)[nom]['stock']


def serie_photo(s, coups=None, double_toucher=False):
    """Analyse la photo, annonce éventuellement un nombre de coups, valide. Rend (impacts validés, résultat lu à l'écran)."""
    p = s.page
    s.aller('#/photo', '#btn-photo-choisir'); r = s.donner(PHOTO); assert r[0] == 'correction', r
    if coups is not None: p.fill('#photo-coups', str(coups)); p.wait_for_timeout(100)
    n = len(s.photo()['impacts'])
    if double_toucher:
        p.evaluate("() => { const b = document.querySelector('#btn-photo-valider'); b.click(); b.click(); b.click(); }"); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(400)
    else: s.valider_photo()
    return n, s.resultat()


def modifier_lot(s, lequel, **champs):
    p = s.page; s.materiel(); ident = lots(s)[lequel]["id"]
    p.tap(f'[data-lot="{ident}"]'); p.wait_for_selector('#lot-nom')
    for k, v in champs.items(): p.fill({'stock': '#lot-stock', 'seuil': '#lot-seuil', 'nom': '#lot-nom'}[k], v)
    p.tap('.feuille [data-action="garder"]'); s.feuille_fermee()


try:
    with sync_playwright() as pw:
        s = S(pw); p = s.ouvrir(); s.choisir('c50'); s.materiel()
        t = p.inner_text('main')
        note(L, 'B01 Matériel sans lot : la phrase explique à quoi sert un lot', 'Aucun lot. Ajoute tes munitions, puis choisis le lot dans la fiche de ton arme : le stock baissera à chaque vraie série gardée.' in t)

        # --- Saisie refusée ---
        p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom'); titre = p.inner_text('#feuille-titre'); etiquettes = p.evaluate("() => [...document.querySelectorAll('.feuille label')].map((l) => l.innerText)")
        g = s.lot('', stock='50', ouvrir=False); e1 = p.evaluate(ERR)
        note(L, 'B02 désignation vide refusée, message qui dit quoi faire', (not g) and e1 == ['Donne un nom à ce lot, par exemple la marque et le type.'], f"titre « {titre} » ; champs : {etiquettes} ; message : {e1}")
        p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
        refus = {}
        for v in ['', 'abc', '-5', '1,5', '1.5', '100001', '100 001', '1e3']:
            p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom'); g = s.lot('Essai', stock=v, ouvrir=False); refus[v] = (g, p.evaluate(ERR))
            if not g: p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
        ok = all((not g) and e == ['Indique un nombre entier de cartouches, de 0 à 100 000.'] for g, e in refus.values()) and not lots(s)
        note(L, 'B03 stock refusé (vide, lettres, négatif, décimal, 100001, « 100 001 », 1e3)', ok, str(refus))
        g = s.lot('Essai espace', '5.6', '12 000', '1 000'); le = lots(s).get('Essai espace')
        note(L, 'B03b P2 : « 12 000 » et « 1 000 », écrits avec une espace, sont compris', g and le and le['stock'] == 12000 and le['seuil_alerte'] == 1000, f"gardé : {g} ; stock {le and le['stock']}, seuil {le and le['seuil_alerte']}")
        if le: supprimer_fiche(s, f"[data-lot=\"{le['id']}\"]")
        refus = {}
        for v in ['abc', '-1', '2,5', '100001']:
            p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom'); g = s.lot('Essai', stock='50', seuil=v, ouvrir=False); refus[v] = (g, p.evaluate(ERR))
            if not g: p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
        note(L, 'B04 seuil d\'alerte refusé (lettres, négatif, décimal, 100 001)', all((not g) and e == ['Indique un nombre entier, ou laisse vide.'] for g, e in refus.values()) and not lots(s), str(refus))

        # --- Un lot, une arme qui l'utilise ---
        s.lot('Lot A', '5.6', '50', '20'); li = s.listes(); la = lots(s)['Lot A']
        note(L, 'B05 lot ajouté : désignation, calibre et stock dans la liste, pas d\'alerte à 50 pour un seuil de 20', li['lots'][0]['texte'] == 'Lot A .22 LR (5,6 mm) · 50 cartouches' and la['stock'] == 50 and la['seuil_alerte'] == 20, li['lots'][0]['texte'])
        s.materiel(); p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-lot'); options = p.evaluate("() => [...document.querySelectorAll('#fiche-arme-lot option')].map((o) => o.innerText)")
        s.arme('Carabine', '0.25|moa', '25', '5.6', lot=la['id'], ouvrir=False); ea = s.etat()['arme']
        note(L, 'B06 la fiche de l\'arme propose le lot ; une fois choisi, l\'arme par défaut le porte', options == ['Aucun lot : le stock n\'est pas suivi', 'Lot A (50 cartouches)'] and ea['munition_id'] == la['id'], f"choix : {options}")

        # --- Tir simulé : rien ne sort du stock ---
        s.serie_simulee(3); r = s.resultat()
        note(L, 'B07 tir simulé (3 impacts) : le stock ne bouge pas, pas de rubrique Munitions sur le résultat', stock(s, 'Lot A') == 50 and r['munitions'] is None and r['simule'] is not None, f"stock {stock(s, 'Lot A')} ; bandeau : {r['simule']}")

        # --- Photo : le stock baisse du nombre d'impacts ---
        n, r = serie_photo(s); reste = 50 - n; adr_a = r['adresse']
        attendu = f"{n} cartouches sorties du lot « Lot A ». Il en restait {reste} après cette série."
        note(L, 'B08 série d\'après une photo : le stock baisse du nombre d\'impacts validés, le résultat le dit', stock(s, 'Lot A') == reste and r['stock'] == attendu and r['bas'] is None and r['coups'] is None, f"{n} impacts validés ; stock {stock(s, 'Lot A')} ; écran : « {r['stock']} »")
        note(L, 'B08b le résultat dit où corriger un chiffre', 'Un chiffre à corriger ? Onglet Matériel, puis le lot.' in (r['munitions'] or ''), r['munitions'])
        # --- Photo avec coups annoncés : le stock baisse du nombre annoncé ---
        n2, r = serie_photo(s, coups=15); reste -= 15
        ok = stock(s, 'Lot A') == reste and r['coups'] == f"15 coups annoncés, {n2} impacts retenus." and r['stock'] == f"15 cartouches sorties du lot « Lot A ». Il en restait {reste} après cette série."
        note(L, 'B09 photo avec 15 coups annoncés : le stock baisse de 15, pas du nombre d\'impacts', ok, f"{n2} impacts validés, 15 annoncés ; stock {stock(s, 'Lot A')} (attendu {reste}) ; écran : « {r['coups']} » « {r['stock']} » ; alerte : {r['bas']}")
        n3, r = serie_photo(s, coups=3); reste -= 3
        note(L, 'B10 photo avec 3 coups annoncés pour davantage d\'impacts : le stock baisse de 3', stock(s, 'Lot A') == reste and r['coups'] == f"3 coups annoncés, {n3} impacts retenus.", f"{n3} impacts validés, 3 annoncés ; stock {stock(s, 'Lot A')} (attendu {reste}) ; « {r['stock']} »")

        # --- Alerte de stock bas ---
        modifier_lot(s, 'Lot A', stock=str(20 + n + 1)); li = s.listes()
        note(L, 'B11 stock à un de plus que seuil + impacts : pas d\'étiquette', 'Stock bas' not in li['lots'][0]['texte'], li['lots'][0]['texte'])
        n4, r = serie_photo(s); adr_bas = r['adresse']
        note(L, 'B12 la série laisse 21 cartouches pour un seuil de 20 : pas d\'alerte', stock(s, 'Lot A') == 21 and r['bas'] is None, f"stock {stock(s, 'Lot A')} ; alerte : {r['bas']}")
        modifier_lot(s, 'Lot A', stock=str(20 + n))
        n5, r = serie_photo(s); adr_20 = r['adresse']; s.materiel(); li = s.listes()
        ok = stock(s, 'Lot A') == 20 and r['bas'] == 'Stock bas : il reste aujourd\'hui 20 cartouches du lot « Lot A ».' and li['lots'][0]['texte'] == 'Lot A .22 LR (5,6 mm) · 20 cartouches Stock bas'
        note(L, 'B13 la série laisse exactement le seuil (20) : alerte sur le résultat et étiquette « Stock bas » dans la liste', ok, f"résultat : « {r['bas']} » ; liste : {li['lots'][0]['texte']}")
        s.aller(adr_20, '#val-impacts'); s.cap('B_resultat_stock_bas', pleine=True)
        s.aller(adr_bas, '#val-impacts'); r = s.resultat()
        note(L, 'B14 constat : une série plus ancienne affiche aussi l\'alerte du jour', 'info', f"série qui avait laissé 21 cartouches : « {r['stock']} » puis « {r['bas']} » (l'alerte suit le stock d'aujourd'hui, la phrase du dessus le stock d'alors)")

        # --- Supprimer une série ne rend pas les cartouches ---
        p.tap('#btn-supprimer'); p.wait_for_selector('.feuille [data-action="supprimer"]'); texte = p.inner_text('.feuille p'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_function("location.hash === '#/progression'"); p.wait_for_timeout(200)
        note(L, 'B15 supprimer une série : l\'écran dit que le stock ne change pas, et il ne change pas', 'Le stock de munitions ne change pas.' in texte and stock(s, 'Lot A') == 20, f"« {texte} » ; stock {stock(s, 'Lot A')}")

        # --- Jamais sous zéro ---
        modifier_lot(s, 'Lot A', stock='3')
        n6, r = serie_photo(s)
        note(L, 'B16 série plus grande que le stock restant (3) : le stock s\'arrête à 0', stock(s, 'Lot A') == 0, f"{n6} impacts ; stock {stock(s, 'Lot A')} ; écran : « {r['stock']} » ; « {r['bas']} »")
        note(L, 'B16b P2 : l\'écran dit que le lot n\'avait plus assez de cartouches, et quoi faire', r['stock'] == f"{n6} coups, mais le lot « Lot A » n'avait plus que 3 cartouches : il est à 0. Corrige le stock dans l'onglet Matériel s'il est faux." and r['bas'] == 'Le lot « Lot A » est vide.', f"« {r['stock']} » ; « {r['bas']} »")
        n7, r = serie_photo(s); s.materiel(); li = s.listes()
        note(L, 'B17 série suivante, stock déjà à 0 : il reste à 0 ; la liste écrit « 0 cartouche » et, P2, l\'étiquette « Vide »', stock(s, 'Lot A') == 0 and li['lots'][0]['texte'] == 'Lot A .22 LR (5,6 mm) · 0 cartouche Vide' and r['bas'] == 'Le lot « Lot A » est vide.', f"liste : {li['lots'][0]['texte']} ; résultat : « {r['stock']} » ; « {r['bas']} »")
        note(L, 'B17b P2 : à 0 cartouche, le résultat dit que le lot n\'avait plus rien et renvoie au Matériel', r['stock'] == f"{n7} coups, mais le lot « Lot A » n'avait plus que 0 cartouche : il est à 0. Corrige le stock dans l'onglet Matériel s'il est faux.", f"« {r['stock']} »")

        # --- Seuil absent, seuil à zéro ---
        modifier_lot(s, 'Lot A', stock='0', seuil=''); li = s.listes()
        modifier_lot(s, 'Lot A', stock='1', seuil=''); un = s.listes()['lots'][0]['texte']
        note(L, 'B18 sans seuil d\'alerte : pas d\'étiquette « Stock bas » (1 cartouche) ; P2 : à 0, l\'étiquette « Vide »', li['lots'][0]['texte'] == 'Lot A .22 LR (5,6 mm) · 0 cartouche Vide' and un == 'Lot A .22 LR (5,6 mm) · 1 cartouche', f"{un} / {li['lots'][0]['texte']}")
        modifier_lot(s, 'Lot A', stock='1', seuil='0'); a = s.listes()['lots'][0]['texte']; modifier_lot(s, 'Lot A', stock='0', seuil='0'); b = s.listes()['lots'][0]['texte']
        note(L, 'B19 seuil à 0 : pas d\'alerte à 1 (« 1 cartouche »), « Vide » à 0', a == 'Lot A .22 LR (5,6 mm) · 1 cartouche' and b == 'Lot A .22 LR (5,6 mm) · 0 cartouche Vide', f"{a} / {b}")

        # --- Le lot d'une arme qui n'est pas par défaut ne bouge pas ; arme par défaut sans lot ---
        modifier_lot(s, 'Lot A', stock='200', seuil='')
        s.lot('Lot B', '9', '80', '10'); lb = lots(s)['Lot B']
        s.arme('Pistolet', '0.1|mrad', '25', '9', lot=lb['id'])
        n8, r = serie_photo(s)
        note(L, 'B20 deux armes, deux lots : seul le lot de l\'arme par défaut baisse', stock(s, 'Lot A') == 200 - n8 and stock(s, 'Lot B') == 80, f"Lot A {stock(s, 'Lot A')}, Lot B {stock(s, 'Lot B')}")
        idP = next(a['id'] for a in s.base_de_donnees()['magasins']['armes'] if a['nom'] == 'Pistolet')
        s.materiel(); p.tap(f'[data-arme="{idP}"]'); p.wait_for_selector('.feuille [data-action="defaut"]'); p.tap('.feuille [data-action="defaut"]'); s.feuille_fermee()
        n9, r = serie_photo(s, double_toucher=True); nb_series = len(s.base_de_donnees()['magasins']['series'])
        note(L, 'B21 arme par défaut changée : c\'est son lot (Lot B) qui baisse ; trois « Valider » dans le même instant ne sortent les cartouches qu\'une fois', stock(s, 'Lot B') == 80 - n9 and stock(s, 'Lot A') == 200 - n8, f"Lot B {stock(s, 'Lot B')} (attendu {80 - n9}), Lot A {stock(s, 'Lot A')} ; « {r['stock']} »")
        note(L, 'B22 constat : lot de 9 mm, trous de 5,6 mm sur la photo', 'info', 'P2 : l\'écran photo nomme maintenant l\'arme, et l\'arme de la série se change sur le résultat (lot A, contrôles A50 à A73) ; le lot, lui, n\'est toujours pas nommé avant la validation')

        # --- Supprimer un lot utilisé ---
        s.materiel(); p.tap(f'[data-lot="{lb["id"]}"]'); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(120); milieu = p.inner_text('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); s.feuille_fermee()
        li = s.listes(); ea = s.etat()['arme']; fp = next(a for a in s.base_de_donnees()['magasins']['armes'] if a['id'] == idP)
        ok = milieu == 'Confirmer la suppression' and li['annonce'] == 'Lot « Lot B » supprimé. « Pistolet » ne suit plus de stock.' and ea['munition_id'] is None and fp['munition_id'] is None and len(li['lots']) == 1
        note(L, 'B23 supprimer un lot utilisé (deux touchers) : l\'arme qui l\'utilisait ne suit plus de stock ; P2 : l\'annonce la nomme', ok, f"annonce : {li['annonce']} ; arme par défaut : lot {ea['munition_id']}")
        n10, r = serie_photo(s)
        note(L, 'B24 série suivante, arme sans lot : gardée, aucune rubrique Munitions, aucun stock touché', r['munitions'] is None and stock(s, 'Lot A') == 200 - n8, f"Lot A {stock(s, 'Lot A')}")
        s.aller('#/progression', '[data-serie]'); p.query_selector_all('[data-serie]')[1].tap(); p.wait_for_selector('#val-impacts'); r = s.resultat()
        note(L, 'B25 la série tirée avec le lot supprimé garde sa ligne Munitions', r['stock'] == f"{n9} cartouches sorties du lot « Lot B ». Il en restait {80 - n9} après cette série." and r['bas'] is None, f"« {r['stock']} »")

        # --- Modifier un lot, nom contenant du code, rechargement ---
        mechant = '<img src=x onerror="window.__x=1">'
        modifier_lot(s, 'Lot A', nom=mechant, seuil='500'); li = s.listes()
        idC = next(a['id'] for a in s.base_de_donnees()['magasins']['armes'] if a['nom'] == 'Carabine')
        p.tap(f'[data-arme="{idC}"]'); p.wait_for_selector('#fiche-arme-lot'); opt = p.evaluate("() => [...document.querySelectorAll('#fiche-arme-lot option')].map((o) => o.innerText)"); p.tap('.feuille [data-action="defaut"]'); s.feuille_fermee()
        n11, r = serie_photo(s)
        ok = p.evaluate('window.__x') is None and mechant in li['lots'][0]['texte'] and mechant in opt[1] and mechant in r['stock'] and mechant in r['bas'] and p.query_selector('main img[src="x"]') is None
        note(L, 'B26 désignation contenant du code de page : affichée comme du texte (liste, choix de l\'arme, résultat, alerte)', ok, f"liste : {li['lots'][0]['texte'][:60]} ; résultat : {r['stock'][:70]}")
        p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); s.materiel(); li2 = s.listes()
        note(L, 'B27 après rechargement : lot, stock et lien avec l\'arme gardés', len(li2['lots']) == 1 and f"{200 - n8 - n11} cartouches" in li2['lots'][0]['texte'] and s.etat()['arme']['munition_id'] == la['id'], li2['lots'][0]['texte'][-40:])
        note(L, 'B28 console et requêtes hors de l\'appli sur tout le lot', not s.logs and not s.dehors, f"console : {s.logs[:4]} ; requêtes : {s.dehors[:3]}")
        s.fermer()
except Exception:
    note(L, 'B exception du script', False, traceback.format_exc()[-900:])
sauver('lot_b_resultats.json')
