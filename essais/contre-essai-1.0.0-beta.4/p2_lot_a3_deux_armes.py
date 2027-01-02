# SECOND PASSAGE. Lot A, deux armes : le cas I1 du premier passage rejoué à l'identique, puis les trous à chercher :
# retour à l'arme d'origine, stock insuffisant dans le nouveau lot, réglage à la main, case « Garder aussi », série ancienne,
# série simulée, coups annoncés, arme sans lot, arme ou lot supprimés entre-temps, deux touchers sur une arme, changement depuis l'accueil.
import traceback
from p2_outils import *
L = 'A'
C50 = modele('c50')
PHOTO = PHOTOS + 'doubles_5.6_noir_1.png'


def bd(s): return s.base_de_donnees()['magasins']
def stocks(s): return {l['designation']: l['stock'] for l in bd(s)['munitions']}
def fiche(s, nom): return next((a for a in bd(s)['armes'] if a['nom'] == nom), None)
def resume_fiche(f): return (f['clicValeur'], f['clicUnite'], f['distanceM'], f['calibreMm']) if f else None


def feuille_serie(s):
    """Ouvre la feuille du bouton « Changer l'arme ou la distance de cette série ». Rend son titre et ses boutons."""
    p = s.page; p.tap('#btn-arme'); p.wait_for_selector('.feuille'); p.wait_for_timeout(100)
    return p.inner_text('#feuille-titre'), [' '.join(b.inner_text().split()) for b in p.query_selector_all('.feuille button')]


def choisir_arme_serie(s, nom):
    p = s.page; t = feuille_serie(s); ident = fiche(s, nom)['id']
    p.tap(f'.feuille [data-action="fiche:{ident}"]'); s.feuille_fermee(); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(250); return t


def reglage_main(s, distance=None, calibre=None, cocher=None):
    """« Autre distance ou autre réglage, pour cette série ». Rend (titre, texte de la case ou None, case cochée au départ)."""
    p = s.page; p.tap('#btn-arme'); p.wait_for_selector('.feuille'); p.wait_for_timeout(100)
    if p.query_selector('.feuille [data-action="main"]'): p.tap('.feuille [data-action="main"]')
    p.wait_for_selector('#arme-distance'); case = p.query_selector('#arme-garder')
    vu = (p.inner_text('#feuille-titre'), p.inner_text('label[for="arme-garder"]') if case else None, p.is_checked('#arme-garder') if case else None)
    if distance: p.fill('#arme-distance', distance)
    if calibre: p.select_option('#arme-calibre', calibre)
    if case and cocher is not None and p.is_checked('#arme-garder') != cocher: p.tap('label[for="arme-garder"]')
    p.tap('.feuille [data-action="garder"]'); s.feuille_fermee(); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(250); return vu


try:
    with sync_playwright() as pw:
        s = S(pw); p = s.ouvrir(); s.choisir('c50')
        s.lot('Lot 22', '5.6', '100', ''); s.lot('Lot 9', '9', '100', ''); lots = {l['designation']: l['id'] for l in bd(s)['munitions']}
        s.arme('Pistolet 9', '0.25|moa', '25', '9', lot=lots['Lot 9']); s.arme('Carabine 22', '0.125|moa', '50', '5.6', lot=lots['Lot 22'])
        P9, C22 = dict(valeur=0.25, unite='moa', distance=25, calibre=9), dict(valeur=0.125, unite='moa', distance=50, calibre=5.6)

        # --- I1 rejoué à l'identique ---
        s.aller('#/tir', '#btn-photo'); arme_accueil = p.inner_text('#arme-en-cours') if p.query_selector('#arme-en-cours') else None; changer = p.inner_text('#btn-changer-arme') if p.query_selector('#btn-changer-arme') else None
        note(L, 'A50 l\'accueil nomme l\'arme en cours et, avec deux armes, propose d\'en changer', arme_accueil == 'Arme : Pistolet 9' and changer == 'Changer d\'arme', f"« {arme_accueil} » ; bouton « {changer} »")
        s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTO); e = s.photo(); nom_arme = p.inner_text('#photo-arme') if p.query_selector('#photo-arme') else None
        note(L, 'A51 l\'écran photo dit pour quelle arme la série sera comptée', nom_arme == 'Taille reprise de ton arme « Pistolet 9 ». Une autre arme ? Tu la choisiras sur le résultat.', f"« {nom_arme} » ; taille préremplie {p.input_value('#photo-calibre')} ; {len(e['impacts'])} impacts proposés pour 15 balles ; alerte de taille : {None if p.is_hidden('#photo-taille') else p.inner_text('#photo-taille')}")
        imp = e['impacts']; n = len(imp); s.valider_photo(); r0 = s.resultat(); adr = r0['adresse']
        sc9, _ = score(imp, C50, 9); sc22, _ = score(imp, C50, 5.6)
        note(L, 'A52 la série validée est comptée pour l\'arme par défaut, son lot baisse', 'Pistolet 9 · ' in r0['calcule'] and stocks(s) == {'Lot 22': 100, 'Lot 9': 100 - n} and nombre(r0['score']) == sc9, f"« {r0['calcule']} » ; score {r0['score']} ; stocks {stocks(s)}")
        titre, boutons = choisir_arme_serie(s, 'Carabine 22'); r1 = s.resultat()
        note(L, 'A53 « Changer l\'arme ou la distance de cette série » ouvre la feuille « Arme de cette série » avec les deux fiches', p.inner_text('#btn-arme') == 'Changer l\'arme ou la distance de cette série' and titre == 'Arme de cette série' and len(boutons) == 4 and boutons[0].startswith('Pistolet 9') and boutons[0].endswith('Arme de cette série') and boutons[1].startswith('Carabine 22') and boutons[2:] == ['Autre distance ou autre réglage, pour cette série', 'Annuler'], f"{titre} : {boutons}")
        intactes = resume_fiche(fiche(s, 'Pistolet 9')) == (0.25, 'moa', 25, 9) and fiche(s, 'Pistolet 9')['munition_id'] == lots['Lot 9'] and resume_fiche(fiche(s, 'Carabine 22')) == (0.125, 'moa', 50, 5.6)
        note(L, 'A54 (défaut I1) toucher « Carabine 22 » ne change que cette série : aucune fiche n\'est réécrite, l\'arme par défaut reste « Pistolet 9 »', intactes and s.etat()['arme']['nom'] == 'Pistolet 9' and len(bd(s)['armes']) == 2, f"fiches : Pistolet 9 {resume_fiche(fiche(s, 'Pistolet 9'))}, Carabine 22 {resume_fiche(fiche(s, 'Carabine 22'))} ; arme par défaut : {s.etat()['arme']['nom']}")
        attendu = phrase_clics(imp, 0.125, 'moa', 50)
        note(L, 'A55 la série est recalculée avec la fiche choisie : réglage et score égaux à mon recalcul', 'Carabine 22 · 1/8 de minute d\'angle, 50 m, .22 LR (5,6 mm)' in r1['calcule'] and nombre(r1['score']) == sc22 and r1['reglage'] == attendu, f"« {r1['calcule']} » ; score {r1['score']} (mon calcul {sc22} ; il valait {sc9} en 9 mm) ; réglage {r1['reglage']} (mon calcul {attendu})")
        note(L, 'A56 les cartouches passent de l\'ancien lot au nouveau', stocks(s) == {'Lot 22': 100 - n, 'Lot 9': 100} and r1['stock'] == f"{n} cartouches sorties du lot « Lot 22 ». Il en restait {100 - n} après cette série.", f"stocks {stocks(s)} ; « {r1['stock']} »")
        s.cap('A_arme_de_cette_serie_changee', pleine=True)
        choisir_arme_serie(s, 'Pistolet 9'); r2 = s.resultat()
        note(L, 'A57 retour à l\'arme d\'origine : résultat et stocks reviennent exactement', all(r2[k] == r0[k] for k in ('score', 'reglage', 'calcule', 'stock', 'groupement')) and stocks(s) == {'Lot 22': 100, 'Lot 9': 100 - n}, f"{r2['score']}, {r2['calcule']} ; stocks {stocks(s)}")

        # --- Réglage à la main, case « Garder aussi » ---
        vu = reglage_main(s, distance='50'); r3 = s.resultat(); att = phrase_clics(imp, 0.25, 'moa', 50)
        note(L, 'A58 deux armes, dernière série, « Autre distance ou autre réglage, pour cette série » : la case nomme la fiche et n\'est pas cochée ; seule la série change', vu == ('Réglage de cette série', 'Garder aussi pour les prochaines séries (fiche « Pistolet 9 »)', False) and r3['reglage'] == att and '50 m' in r3['calcule'] and fiche(s, 'Pistolet 9')['distanceM'] == 25 and s.etat()['arme']['distanceM'] == 25 and stocks(s) == {'Lot 22': 100, 'Lot 9': 100 - n}, f"feuille {vu} ; série « {r3['calcule']} », {r3['reglage']} ; fiche Pistolet 9 : {fiche(s, 'Pistolet 9')['distanceM']} m")
        vu = reglage_main(s, distance='30', cocher=True); r4 = s.resultat()
        note(L, 'A59 la même, case cochée : la fiche « Pistolet 9 » et l\'arme par défaut prennent 30 m, sans doublon ni changement de stock', fiche(s, 'Pistolet 9')['distanceM'] == 30 and s.etat()['arme']['distanceM'] == 30 and '30 m' in r4['calcule'] and len(bd(s)['armes']) == 2 and stocks(s) == {'Lot 22': 100, 'Lot 9': 100 - n} and fiche(s, 'Carabine 22')['distanceM'] == 50, f"fiche Pistolet 9 : {fiche(s, 'Pistolet 9')['distanceM']} m ; série « {r4['calcule']} »")
        choisir_arme_serie(s, 'Carabine 22'); vu = reglage_main(s, distance='100'); r5 = s.resultat()
        note(L, 'A60 dernière série passée sur une arme qui n\'est pas par défaut : pas de case, seule la série change', vu == ('Réglage de cette série', None, None) and '100 m' in r5['calcule'] and 'Carabine 22' in r5['calcule'] and fiche(s, 'Carabine 22')['distanceM'] == 50 and stocks(s) == {'Lot 22': 100 - n, 'Lot 9': 100}, f"feuille {vu} ; série « {r5['calcule']} » ; fiche Carabine 22 : {fiche(s, 'Carabine 22')['distanceM']} m ; stocks {stocks(s)}")
        choisir_arme_serie(s, 'Pistolet 9')

        # --- Stock insuffisant dans le nouveau lot ---
        s.materiel(); p.tap(f"[data-lot=\"{lots['Lot 22']}\"]"); p.wait_for_selector('#lot-stock'); p.fill('#lot-stock', '5'); p.tap('.feuille [data-action="garder"]'); s.feuille_fermee()
        s.aller(adr, '#val-impacts'); choisir_arme_serie(s, 'Carabine 22'); r6 = s.resultat(); st6 = stocks(s)
        note(L, 'A61 nouveau lot trop court (5 cartouches pour la série) : il tombe à 0, l\'ancien lot retrouve tout, l\'écran le dit', st6 == {'Lot 22': 0, 'Lot 9': 100} and r6['stock'] == f"{n} coups, mais le lot « Lot 22 » n'avait plus que 5 cartouches : il est à 0. Corrige le stock dans l'onglet Matériel s'il est faux.", f"stocks {st6} ; « {r6['stock']} » ; « {r6['bas']} »")
        choisir_arme_serie(s, 'Pistolet 9'); st7 = stocks(s)
        note(L, 'A62 retour à l\'arme d\'origine après ce lot trop court : 5 cartouches rendues (pas plus), l\'ancien lot rebaisse', st7 == {'Lot 22': 5, 'Lot 9': 100 - n}, f"stocks {st7}")
        s.materiel(); p.tap(f"[data-lot=\"{lots['Lot 22']}\"]"); p.wait_for_selector('#lot-stock'); p.fill('#lot-stock', '100'); p.tap('.feuille [data-action="garder"]'); s.feuille_fermee()

        # --- Deux touchers sur une arme dans la feuille ---
        s.aller(adr, '#val-impacts'); feuille_serie(s); ident = fiche(s, 'Carabine 22')['id']
        p.evaluate("(sel) => { const b = document.querySelector(sel); b.click(); b.click(); }", f'.feuille [data-action="fiche:{ident}"]'); p.wait_for_timeout(900); st8 = stocks(s)
        note(L, 'A63 deux touchers dans le même instant sur une arme de la feuille : les cartouches ne passent qu\'une fois', st8 == {'Lot 22': 100 - n, 'Lot 9': 100}, f"stocks {st8} (attendu Lot 22 : {100 - n}, Lot 9 : 100)")
        if p.query_selector('.voile'): p.keyboard.press('Escape'); p.wait_for_timeout(200)
        # la série revient sur son arme d'origine, par l'écran : les stocks doivent retrouver 100 et 100 - n
        choisir_arme_serie(s, 'Pistolet 9'); st9 = stocks(s)
        note(L, 'A63b après ces deux touchers, retour à l\'arme d\'origine : stocks exacts', st9 == {'Lot 22': 100, 'Lot 9': 100 - n}, f"stocks {st9}")

        # --- Coups annoncés ; arme sans lot ---
        s.arme('Sans lot', '1|moa', '10', '4.5')
        s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTO); p.fill('#photo-coups', '20'); p.wait_for_timeout(100); n2 = len(s.photo()['impacts']); s.valider_photo(); adr2 = s.resultat()['adresse']
        a = stocks(s); choisir_arme_serie(s, 'Carabine 22'); b = stocks(s); r7 = s.resultat()
        note(L, 'A64 série à 20 coups annoncés : ce sont 20 cartouches qui passent d\'un lot à l\'autre', a == {'Lot 22': 100, 'Lot 9': 80 - n} and b == {'Lot 22': 80, 'Lot 9': 100 - n} and r7['coups'] == f"20 coups annoncés, {n2} impacts retenus.", f"avant {a} ; après {b} ; « {r7['stock']} »")
        choisir_arme_serie(s, 'Sans lot'); c = stocks(s); r8 = s.resultat()
        note(L, 'A65 série passée sur une arme sans lot : les cartouches sont rendues, plus de ligne de stock', c == {'Lot 22': 100, 'Lot 9': 100 - n} and r8['stock'] is None and 'Sans lot · ' in r8['calcule'], f"stocks {c} ; rubrique : {r8['munitions']}")
        choisir_arme_serie(s, 'Pistolet 9'); d = stocks(s)
        note(L, 'A66 puis de nouveau sur une arme avec lot : les 20 coups annoncés ressortent du lot', d == {'Lot 22': 100, 'Lot 9': 80 - n}, f"stocks {d}")

        # --- Série simulée, série ancienne ---
        s.aller('#/tir', '#btn-essai'); imps = s.serie_simulee(3); a = stocks(s); choisir_arme_serie(s, 'Carabine 22'); r9 = s.resultat(); att = phrase_clics(imps, 0.125, 'moa', 50); scs, _ = score(imps, C50, 5.6)
        note(L, 'A67 série simulée : changer son arme recalcule réglage et score, sans toucher aux stocks', stocks(s) == a and r9['reglage'] == att and nombre(r9['score']) == scs and r9['munitions'] is None and r9['simule'] is not None, f"stocks {stocks(s)} ; {r9['score']} (mon calcul {scs}), {r9['reglage']} (mon calcul {att})")
        s.aller(adr, '#val-impacts'); avant = stocks(s); t_anc, b_anc = choisir_arme_serie(s, 'Carabine 22'); apres = stocks(s); vu = reglage_main(s, distance='75'); r10 = s.resultat()
        note(L, 'A68 série ancienne (ce n\'est plus la dernière) : on peut lui donner une autre arme, le stock suit ; le réglage à la main n\'offre pas la case', apres == {'Lot 22': avant['Lot 22'] - n, 'Lot 9': avant['Lot 9'] + n} and vu == ('Réglage de cette série', None, None) and '75 m' in r10['calcule'] and fiche(s, 'Carabine 22')['distanceM'] == 50, f"avant {avant} ; après {apres} ; feuille {vu} ; « {r10['calcule']} »")

        # --- Depuis l'accueil : changer d'arme pour les prochaines séries ---
        s.aller('#/tir', '#btn-changer-arme'); p.tap('#btn-changer-arme'); p.wait_for_selector('.feuille'); t = p.inner_text('#feuille-titre'); lignes = [' '.join(x.inner_text().split()) for x in p.query_selector_all('.feuille button')]
        p.tap(f".feuille [data-action=\"fiche:{fiche(s, 'Carabine 22')['id']}\"]"); s.feuille_fermee(); p.wait_for_timeout(200); acc = p.inner_text('#arme-en-cours')
        note(L, 'A69 accueil, « Changer d\'arme » : feuille des armes, l\'arme en cours marquée ; l\'arme touchée devient celle des prochaines séries', t == 'Ton arme pour les prochaines séries' and any(x.startswith('Pistolet 9') and x.endswith('En cours') for x in lignes) and lignes[-1] == 'Annuler' and acc == 'Arme : Carabine 22' and s.etat()['arme']['nom'] == 'Carabine 22', f"{t} : {lignes} ; puis « {acc} »")
        p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_selector('#arme-en-cours'); s.materiel(); li = s.listes()
        note(L, 'A70 le choix fait depuis l\'accueil est gardé après rechargement et se lit dans le Matériel', s.etat()['arme']['nom'] == 'Carabine 22' and any(x['texte'].startswith('Carabine 22') and 'Par défaut' in x['texte'] for x in li['armes']), str([x['texte'] for x in li['armes']]))
        imps2 = s.serie_simulee(2); r11 = s.resultat()
        note(L, 'A71 la série suivante est comptée pour l\'arme choisie depuis l\'accueil', 'Carabine 22 · ' in r11['calcule'], r11['calcule'])

        # --- Arme de la série supprimée entre-temps ; lot supprimé entre-temps ---
        s.materiel(); supprimer_fiche(s, f"[data-arme=\"{fiche(s, 'Carabine 22')['id']}\"]"); an = s.listes()['annonce']
        s.aller(adr, '#val-impacts'); r12 = s.resultat(); avant = stocks(s); t, bts = feuille_serie(s)
        ok_feuille = t == 'Arme de cette série' and not any('Arme de cette série' in x for x in bts[:-2]) and [x.split(' ')[0] for x in bts[:-2]] == ['Pistolet', 'Sans']
        p.tap(f".feuille [data-action=\"fiche:{fiche(s, 'Pistolet 9')['id']}\"]"); s.feuille_fermee(); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(250); apres = stocks(s); r13 = s.resultat()
        note(L, 'A72 arme de la série supprimée entre-temps : la série garde son résultat ; la feuille propose les armes restantes, sans en marquer une ; en choisir une rend les cartouches à l\'ancien lot', 'Carabine 22' in r12['calcule'] and ok_feuille and apres == {'Lot 22': avant['Lot 22'] + n, 'Lot 9': avant['Lot 9'] - n} and 'Pistolet 9 · ' in r13['calcule'], f"annonce : {an} ; avant : « {r12['calcule']} », {avant} ; feuille {bts} ; après : « {r13['calcule']} », {apres}")
        s.materiel(); supprimer_fiche(s, f"[data-lot=\"{lots['Lot 9']}\"]"); an2 = s.listes()['annonce']
        s.aller(adr, '#val-impacts'); r14 = s.resultat(); avant = stocks(s); choisir_arme_serie(s, 'Sans lot'); r15 = s.resultat(); choisir_arme_serie(s, 'Pistolet 9'); r16 = s.resultat()
        note(L, 'A73 lot de la série supprimé entre-temps : la série garde sa ligne de stock ; changer d\'arme ne plante pas et ne touche à aucun autre lot', an2 == 'Lot « Lot 9 » supprimé. « Pistolet 9 » ne suit plus de stock.' and 'Lot 9' in (r14['stock'] or '') and stocks(s) == avant and r15['stock'] is None and r16['stock'] is None and 'Pistolet 9 · ' in r16['calcule'], f"annonce : {an2} ; avant : « {r14['stock']} » ; stocks {stocks(s)} ; après : rubrique {r16['munitions']}")
        note(L, 'A74 console et requêtes hors de l\'appli sur tout le script', not s.logs and not s.dehors, f"{s.logs[:4]} {s.dehors[:2]}")
        s.fermer()
except Exception:
    note(L, 'A exception du script (deux armes)', False, traceback.format_exc()[-1100:])
sauver('lot_a3_resultats.json')
