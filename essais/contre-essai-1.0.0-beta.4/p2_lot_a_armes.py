# SECOND PASSAGE. Lot A : onglet Matériel, armes. Même script qu'au premier passage ; les lignes changées portent « P2 ».
# Textes et gestes changés à dessein par l'équipe : « Confirmer la suppression », « Enregistrer et prendre par défaut », décimales arrondies,
# nom déjà pris refusé, annonce de la nouvelle arme par défaut, feuille « Arme de cette série » quand la série a une arme sans fiche.
import traceback
from p2_outils import *
L = 'A'
C50 = modele('c50')
ERR = "() => [...document.querySelectorAll('.feuille .champ[data-erreur] .erreur')].filter((e) => !e.hidden).map((e) => e.innerText)"


def fiches(s): return sorted(s.base_de_donnees()['magasins']['armes'], key=lambda x: x['cree_le'])   # dans l'ordre de création, comme à l'écran
def reglage(s): return next((r['valeur'] for r in s.base_de_donnees()['magasins']['reglages'] if r['cle'] == 'arme'), None)


def verifier_resultat(s, imp, arme, code, nom_attendu):
    """Compare l'écran de résultat à mon recalcul (groupement, score au calibre, clics)."""
    r = s.resultat()
    g, (sc, mo) = groupement(imp), score(imp, C50, arme['calibre'])
    attendu = phrase_clics(imp, arme['valeur'], arme['unite'], arme['distance'])
    ok = abs(nombre(r['groupement']) - g) < (0.06 if g < 9.95 else 0.51) and nombre(r['score']) == sc and r['reglage'] == attendu and nom_attendu in (r['calcule'] or '')
    note(L, code, ok, f"écran : groupement {r['groupement']}, score {r['score']}, réglage {r['reglage']}, « {r['calcule']} » ; mon calcul : {g:.2f} mm, {sc} points, {attendu}")
    return r


try:
    with sync_playwright() as pw:
        s = S(pw); p = s.ouvrir(); s.choisir('c50')
        s.materiel()
        t = p.inner_text('main')
        note(L, 'A01 Matériel sans arme : phrase d\'accueil et bouton', 'Aucune arme. Ajoute la tienne' in t and p.inner_text('#btn-arme-ajouter') == 'Ajouter une arme' and s.etat()['arme'] is None, t.split('\n')[1][:120])

        # --- Saisie refusée ---
        p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom')
        titre = p.inner_text('#feuille-titre')
        g = s.arme('', ouvrir=False); e1 = p.evaluate(ERR); foyer = p.evaluate('document.activeElement.id')
        note(L, 'A02 nom vide refusé, message qui dit quoi faire, curseur ramené sur le champ', (not g) and e1 == ['Donne un nom à cette arme, par exemple « Carabine du club ».'] and foyer == 'fiche-arme-nom' and len(fiches(s)) == 0, f"titre « {titre} » ; message {e1} ; curseur sur {foyer}")
        refus, acceptes = {}, {}
        p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee(); p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom')   # feuille neuve : le message du nom vide y resterait affiché (voir A40)
        for d in ['', '0', 'abc', '1001', '-5', '0,5', '1e2', ' ', '1 000']:   # P2 : « 12,345 » est maintenant accepté (A04) ; le champ s'arrête à 9 caractères
            g = s.arme('Essai', distance=d, ouvrir=False); refus[d] = (g, p.evaluate(ERR))
            if g: p.tap('[data-arme]'); p.wait_for_selector('#fiche-arme-nom')
        ok = all((not g) and e == ['Indique une distance entre 1 et 1000 mètres.'] for g, e in refus.values()) and len(fiches(s)) == 0
        note(L, 'A03 distance refusée (vide, 0, lettres, 1001, négative, 0,5, 1e2, espace, « 1 000 » avec une espace)', ok, str({k: (v[0], v[1][:1]) for k, v in refus.items()}))
        p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
        for d in ['25,5', '25.5', '1', '1000', '12,345']:
            g = s.arme('Essai ' + d, distance=d); f = fiches(s)
            acceptes[d] = (g, f[-1]['distanceM'] if f else None)
            # ménage : on supprime la fiche d'essai (deux touchers)
            supprimer_fiche(s, f'[data-arme="{f[-1]["id"]}"]')
        note(L, 'A04 distance acceptée avec virgule ou point, bornes 1 et 1000 ; P2 : « 12,345 » accepté et arrondi au centimètre', {k: v for k, v in acceptes.items() if k != '12,345'} == {'25,5': (True, 25.5), '25.5': (True, 25.5), '1': (True, 1), '1000': (True, 1000)} and acceptes['12,345'][0] and acceptes['12,345'][1] in (12.34, 12.35) and len(fiches(s)) == 0 and s.etat()['arme'] is None, str(acceptes))

        # --- Première arme : elle devient l'arme par défaut ---
        A = dict(nom='Carabine A', valeur=0.25, unite='moa', distance=25, calibre=5.6)
        s.arme('Carabine A', '0.25|moa', '25', '5.6'); li = s.listes(); f = fiches(s); ea = s.etat()['arme']
        idA = f[0]['id']
        ok = len(li['armes']) == 1 and li['armes'][0]['texte'].startswith('Carabine A 1/4 de minute d\'angle, 25 m, .22 LR (5,6 mm) Par défaut') and ea and ea['id'] == idA and ea['nom'] == 'Carabine A' and ea['clicValeur'] == 0.25 and ea['clicUnite'] == 'moa' and ea['distanceM'] == 25 and ea['calibreMm'] == 5.6 and reglage(s)['id'] == idA
        note(L, 'A05 première arme ajoutée : dans la liste, « Par défaut », et c\'est l\'arme de l\'appli', ok, f"liste : {li['armes']} ; état : {ea}")
        B = dict(nom='Pistolet B', valeur=0.1, unite='mrad', distance=50, calibre=9)
        s.arme('Pistolet B', '0.1|mrad', '50', '9'); li = s.listes(); f = fiches(s)
        idB = next(x['id'] for x in f if x['nom'] == 'Pistolet B')
        note(L, 'A06 deuxième arme : ajoutée sans prendre la place de la première', len(li['armes']) == 2 and 'Par défaut' not in li['armes'][1]['texte'] and 'Par défaut' in li['armes'][0]['texte'] and s.etat()['arme']['id'] == idA, str([a['texte'] for a in li['armes']]))
        s.cap('A_materiel_deux_armes')

        # --- L'arme par défaut sert au réglage et au score de la série suivante ---
        imp1 = s.serie_simulee(3); r1 = verifier_resultat(s, imp1, A, 'A07 série 1 (simulée) : réglage et score calculés pour l\'arme par défaut (Carabine A), égaux à mon recalcul', 'Carabine A · 1/4 de minute d\'angle, 25 m, .22 LR (5,6 mm)')
        adr1 = r1['adresse']

        # --- Changer d'arme par défaut ---
        s.materiel(); p.tap(f'[data-arme="{idB}"]'); p.wait_for_selector('.feuille [data-action="defaut"]')
        boutons = [b.inner_text() for b in p.query_selector_all('.feuille button')]
        p.tap('.feuille [data-action="defaut"]'); s.feuille_fermee(); li = s.listes()
        ok = li['annonce'] == '« Pistolet B » est maintenant ton arme par défaut.' and 'Par défaut' in li['armes'][1]['texte'] and 'Par défaut' not in li['armes'][0]['texte'] and s.etat()['arme']['id'] == idB
        note(L, 'A08 « Enregistrer et prendre par défaut » (P2 : nouveau nom du bouton) : annonce, étiquette déplacée, arme de l\'appli changée', ok and 'Enregistrer et prendre par défaut' in boutons, f"boutons de la fiche : {boutons} ; annonce : {li['annonce']} ; {[a['texte'] for a in li['armes']]}")
        p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); s.materiel(); li = s.listes()
        note(L, 'A09 après rechargement : les deux armes et le choix par défaut sont gardés', len(li['armes']) == 2 and 'Par défaut' in li['armes'][1]['texte'] and s.etat()['arme']['id'] == idB, str([a['texte'] for a in li['armes']]))
        p.tap(f'[data-arme="{idB}"]'); p.wait_for_selector('#fiche-arme-nom'); a_defaut = p.query_selector('.feuille [data-action="defaut"]') is None; p.keyboard.press('Escape'); s.feuille_fermee()
        note(L, 'A10 la fiche de l\'arme par défaut ne propose pas « Enregistrer et prendre par défaut »', a_defaut)

        imp2 = s.serie_simulee(4); r2 = verifier_resultat(s, imp2, B, 'A11 série 2 : réglage et score calculés pour la nouvelle arme par défaut (Pistolet B, 0,1 milliradian, 50 m, 9 mm)', 'Pistolet B · 0,1 milliradian, 50 m, 9 mm')
        adr2 = r2['adresse']
        s.aller(adr1, '#val-impacts'); r1b = s.resultat()
        note(L, 'A12 la série 1 garde son arme (Carabine A) après le changement d\'arme par défaut', all(r1b[k] == r1[k] for k in ('groupement', 'score', 'reglage', 'calcule', 'ecart')), f"avant : {r1['score']}, {r1['reglage']}, {r1['calcule']} ; après : {r1b['score']}, {r1b['reglage']}, {r1b['calcule']}")

        # --- Modifier une fiche ---
        s.materiel(); p.tap(f'[data-arme="{idB}"]'); p.wait_for_selector('#fiche-arme-nom')
        pre = p.evaluate("() => ({ nom: document.querySelector('#fiche-arme-nom').value, clic: document.querySelector('#fiche-arme-clic').value, d: document.querySelector('#fiche-arme-distance').value, c: document.querySelector('#fiche-arme-calibre').value, titre: document.querySelector('#feuille-titre').innerText })")
        s.arme('Pistolet B', '0.05|mrad', '25', '11.5', ouvrir=False); ea = s.etat()['arme']
        ok = pre == {'nom': 'Pistolet B', 'clic': '0.1|mrad', 'd': '50', 'c': '9', 'titre': 'Modifier l\'arme'} and ea['id'] == idB and ea['clicValeur'] == 0.05 and ea['distanceM'] == 25 and ea['calibreMm'] == 11.5 and len(fiches(s)) == 2
        note(L, 'A13 modifier l\'arme par défaut : fiche préremplie, pas de doublon, l\'arme de l\'appli suit', ok, f"prérempli : {pre} ; état : {ea}")
        s.aller(adr2, '#val-impacts'); r2b = s.resultat()
        note(L, 'A14 la série 2 garde le réglage de l\'arme telle qu\'elle était au moment du tir', all(r2b[k] == r2[k] for k in ('groupement', 'score', 'reglage', 'calcule')), f"{r2b['score']}, {r2b['reglage']}, {r2b['calcule']}")
        s.materiel(); p.tap(f'[data-arme="{idA}"]'); p.wait_for_selector('#fiche-arme-nom'); s.arme('Carabine A bis', '0.125|moa', '50', '5.6', ouvrir=False); ea = s.etat()['arme']
        note(L, 'A15 modifier une arme qui n\'est pas par défaut : l\'arme de l\'appli ne change pas', ea['id'] == idB and ea['nom'] == 'Pistolet B' and [x['nom'] for x in fiches(s)] == ['Carabine A bis', 'Pistolet B'], f"état : {ea['nom']} ; fiches : {[x['nom'] for x in fiches(s)]}")
        # Constat : changement non enregistré + « Prendre comme arme par défaut »
        p.tap(f'[data-arme="{idA}"]'); p.wait_for_selector('#fiche-arme-nom'); p.fill('#fiche-arme-distance', '77'); p.tap('.feuille [data-action="defaut"]'); s.feuille_fermee()
        fa = next(x for x in fiches(s) if x['id'] == idA); ea = s.etat()['arme']
        note(L, 'A16 P2 : distance changée à 77 puis « Enregistrer et prendre par défaut » : la saisie est gardée et l\'arme devient l\'arme par défaut', fa['distanceM'] == 77 and ea['id'] == idA and ea['distanceM'] == 77, f"fiche : {fa['distanceM']} m ; arme de l'appli : {ea['nom']}, {ea['distanceM']} m")
        p.tap(f'[data-arme="{idB}"]'); p.wait_for_selector('.feuille [data-action="defaut"]'); p.tap('.feuille [data-action="defaut"]'); s.feuille_fermee()

        # --- Supprimer (deux touchers) ---
        p.tap(f'[data-arme="{idA}"]'); p.wait_for_selector('.feuille [data-action="supprimer"]'); avant = p.inner_text('.feuille [data-action="supprimer"]')
        p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(150); milieu = p.inner_text('.feuille [data-action="supprimer"]'); n1 = len(fiches(s))
        p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee(); n2 = len(fiches(s))
        note(L, 'A17 supprimer : le premier toucher ne supprime rien et demande confirmation (P2 : « Confirmer la suppression ») ; « Annuler » garde l\'arme', avant == 'Supprimer cette arme' and milieu == 'Confirmer la suppression' and n1 == 2 and n2 == 2, f"« {avant} » puis « {milieu} » ; fiches : {n1}, {n2}")
        supprimer_fiche(s, f'[data-arme="{idA}"]'); li = s.listes()
        ok = [x['nom'] for x in fiches(s)] == ['Pistolet B'] and li['annonce'] == 'Arme « Carabine A bis » supprimée. Les séries déjà tirées gardent leur réglage.' and s.etat()['arme']['id'] == idB
        note(L, 'A18 deuxième toucher : arme supprimée, annonce, l\'arme par défaut reste', ok, f"annonce : {li['annonce']} ; fiches : {[x['nom'] for x in fiches(s)]}")
        s.aller(adr1, '#val-impacts'); r1c = s.resultat()
        note(L, 'A19 la série 1 garde réglage et score après la suppression de sa fiche', all(r1c[k] == r1[k] for k in ('groupement', 'score', 'reglage', 'calcule')), f"{r1c['score']}, {r1c['reglage']}, {r1c['calcule']}")

        # --- Supprimer l'arme par défaut ---
        s.arme('Arme C', '1|moa', '10', '4.5'); s.arme('Arme D', '0.5|moa', '300', '7.8'); f = fiches(s); idC = next(x['id'] for x in f if x['nom'] == 'Arme C')
        supprimer_fiche(s, f'[data-arme="{idB}"]'); li = s.listes(); ea = s.etat()['arme']
        ok = ea and ea['id'] == idC and 'Par défaut' in li['armes'][0]['texte'] and len(li['armes']) == 2 and li['annonce'] == 'Arme « Pistolet B » supprimée. « Arme C » devient ton arme par défaut. Les séries déjà tirées gardent leur réglage.'
        note(L, 'A20 supprimer l\'arme par défaut : la plus ancienne des armes restantes prend la place ; P2 : l\'annonce la nomme', ok, f"annonce : {li['annonce']} ; liste : {[a['texte'] for a in li['armes']]}")
        for _ in range(2):
            supprimer_fiche(s, '[data-arme]')
        note(L, 'A21 plus aucune arme : l\'appli n\'a plus d\'arme, l\'écran le dit', s.etat()['arme'] is None and reglage(s) is None and 'Aucune arme. Ajoute la tienne' in p.inner_text('main') and len(fiches(s)) == 0, f"état : {s.etat()['arme']}")

        # --- La feuille « Ton arme » du résultat crée la fiche « Mon arme » ---
        imp3 = s.serie_simulee(3); r3 = s.resultat(); adr3 = r3['adresse']
        sc0, _ = score(imp3, C50, 0)
        note(L, 'A22 série 3 tirée sans arme : pas de réglage, score compté au centre du trou', 'Indique ton arme pour avoir le réglage en clics.' in r3['reglage_texte'] and nombre(r3['score']) == sc0 and 'Compté au centre du trou.' in (r3['mouches'] or ''), f"{r3['reglage_texte']} ; score {r3['score']} (mon calcul {sc0}) ; {r3['mouches']}")
        p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); champs = p.evaluate("() => [...document.querySelectorAll('.feuille label')].map((l) => l.innerText)")
        p.select_option('#arme-clic', '0.25|moa'); p.fill('#arme-distance', '25'); p.select_option('#arme-calibre', '9'); p.tap('.feuille [data-action="garder"]'); s.feuille_fermee(); p.wait_for_selector('#arme-serie')
        M = dict(nom='Mon arme', valeur=0.25, unite='moa', distance=25, calibre=9)
        verifier_resultat(s, imp3, M, 'A23 « Ton arme » sur le résultat : la série 3 reçoit l\'arme, réglage et score égaux à mon recalcul', 'Mon arme · 1/4 de minute d\'angle, 25 m, 9 mm')
        f = fiches(s); ea = s.etat()['arme']
        note(L, 'A24 la feuille « Ton arme » a créé la fiche « Mon arme », par défaut', len(f) == 1 and f[0]['nom'] == 'Mon arme' and ea['id'] == f[0]['id'] and f[0]['distanceM'] == 25 and f[0]['calibreMm'] == 9, f"champs de la feuille : {champs} ; fiches : {[(x['nom'], x['distanceM'], x['calibreMm']) for x in f]}")
        idM = f[0]['id']
        bouton = p.inner_text('#btn-arme'); p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); feuille25 = (p.inner_text('#feuille-titre'), p.inner_text('label[for="arme-garder"]') if p.query_selector('#arme-garder') else None, p.is_checked('#arme-garder') if p.query_selector('#arme-garder') else None)
        p.fill('#arme-distance', '50'); p.tap('.feuille [data-action="garder"]'); s.feuille_fermee(); p.wait_for_timeout(200)
        f = fiches(s); ea = s.etat()['arme']; M2 = dict(M, distance=50)
        note(L, 'A25 une seule arme, dernière série, « Changer l\'arme ou la distance de cette série » (P2 : nouveau nom) : la case « Garder aussi pour les prochaines séries » est cochée d\'office, la fiche « Mon arme » est mise à jour, sans doublon', len(f) == 1 and f[0]['id'] == idM and f[0]['distanceM'] == 50 and ea['distanceM'] == 50 and bouton == 'Changer l\'arme ou la distance de cette série' and feuille25 == ('Réglage de cette série', 'Garder aussi pour les prochaines séries (fiche « Mon arme »)', True), f"bouton « {bouton} » ; feuille {feuille25} ; fiches : {[(x['nom'], x['distanceM']) for x in f]} ; état : {ea['distanceM']} m")
        verifier_resultat(s, imp3, M2, 'A26 la série 3 suit : réglage recalculé pour 50 m', 'Mon arme · 1/4 de minute d\'angle, 50 m, 9 mm')
        # une série plus ancienne : sa correction ne touche ni la fiche ni l'arme par défaut
        s.aller(adr1, '#val-impacts'); p.tap('#btn-arme'); p.wait_for_selector('.feuille'); feuille27 = (p.inner_text('#feuille-titre'), [b.inner_text().replace('\n', ' ') for b in p.query_selector_all('.feuille button')])
        p.tap('.feuille [data-action="main"]'); p.wait_for_selector('#arme-distance'); case27 = p.query_selector('#arme-garder') is not None   # P2 : la série a une arme dont la fiche n'existe plus : on passe par « Arme de cette série »
        p.fill('#arme-distance', '100'); p.tap('.feuille [data-action="garder"]'); s.feuille_fermee(); p.wait_for_timeout(200)
        f = fiches(s); ea = s.etat()['arme']; r1d = s.resultat()
        A2 = dict(nom='Carabine A', valeur=0.25, unite='moa', distance=100, calibre=5.6)
        ok = len(f) == 1 and f[0]['distanceM'] == 50 and ea['distanceM'] == 50 and not case27 and feuille27[0] == 'Arme de cette série'
        note(L, 'A27 corriger le réglage d\'une série ancienne (P2 : par « Autre distance ou autre réglage, pour cette série », sans case « Garder aussi ») : ni la fiche ni l\'arme par défaut ne changent, aucune fiche créée', ok, f"feuille {feuille27} ; case proposée : {case27} ; fiches : {[(x['nom'], x['distanceM']) for x in f]} ; état : {ea['nom']} {ea['distanceM']} m")
        verifier_resultat(s, imp1, A2, 'A28 la série ancienne, elle, est recalculée pour 100 m', 'Carabine A · 1/4 de minute d\'angle, 100 m')
        s.aller(adr2, '#val-impacts'); r2c = s.resultat()
        note(L, 'A29 les autres séries ne bougent pas', all(r2c[k] == r2[k] for k in ('groupement', 'score', 'reglage', 'calcule')), f"série 2 : {r2c['score']}, {r2c['reglage']}, {r2c['calcule']}")

        # --- Texte saisi par le tireur : affiché tel quel, jamais exécuté ---
        mechant = '<img src=x onerror="window.__x=1">'
        s.arme(mechant, '0.25|moa', '25', '5.6'); li = s.listes(); f = fiches(s); idX = next(x['id'] for x in f if x['nom'] == mechant)   # la base rend les fiches dans l'ordre de leurs identifiants, pas de leur création
        p.tap(f'[data-arme="{idX}"]'); p.wait_for_selector('.feuille [data-action="defaut"]'); p.tap('.feuille [data-action="defaut"]'); s.feuille_fermee(); an = s.listes()['annonce']
        ok = p.evaluate('window.__x') is None and p.query_selector('main img') is None and any(mechant in a['texte'] for a in li['armes']) and mechant in an
        note(L, 'A30 nom contenant du code de page : affiché comme du texte (liste, annonce), rien ne s\'exécute', ok, f"annonce : {an}")
        supprimer_fiche(s, f'[data-arme="{idX}"]'); an = s.listes()['annonce']
        note(L, 'A31 même nom dans l\'annonce de suppression ; l\'arme restante redevient l\'arme par défaut et l\'annonce le dit', p.evaluate('window.__x') is None and mechant in an and s.etat()['arme']['id'] == idM and '« Mon arme » devient ton arme par défaut.' in an, an)

        # --- Limites de saisie, doublons de nom, fermeture de la feuille ---
        p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); p.focus('#fiche-arme-nom'); p.keyboard.type('X' * 55); long = p.input_value('#fiche-arme-nom')
        note(L, 'A32 nom limité à 40 caractères à la frappe', len(long) == 40, f"{len(long)} caractères gardés sur 55 frappés")
        p.keyboard.press('Escape'); s.feuille_fermee(); n = len(fiches(s))
        note(L, 'A33 Échap ferme la feuille sans rien garder', n == 1 and p.query_selector('.voile') is None)
        p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); p.touchscreen.tap(195, 12); p.wait_for_timeout(200)
        note(L, 'A34 toucher hors de la feuille la ferme sans rien garder', p.query_selector('.voile') is None and len(fiches(s)) == 1)
        g = s.arme('Mon arme', '0.25|moa', '25', '5.6'); e35 = p.evaluate(ERR); g2 = s.arme('  mon ARME ', ouvrir=False); e35b = p.evaluate(ERR); g3 = s.arme('Mon arme 2', ouvrir=False); f = fiches(s)
        note(L, 'A35 P2 : un nom d\'arme déjà pris est refusé (même avec d\'autres majuscules ou des espaces), avec un message qui dit quoi faire ; un autre nom passe', (not g) and (not g2) and g3 and e35 == ['Tu as déjà une arme de ce nom. Choisis-en un autre.'] == e35b and [x['nom'] for x in f] == ['Mon arme', 'Mon arme 2'], f"{e35} ; {e35b} ; fiches : {[x['nom'] for x in f]}")
        note(L, 'A36 console et requêtes hors de l\'appli sur tout le lot', not s.logs and not s.dehors, f"console : {s.logs[:4]} ; requêtes : {s.dehors[:3]}")
        s.fermer()
except Exception:
    note(L, 'A exception du script', False, traceback.format_exc()[-900:])
sauver('lot_a_resultats.json')
