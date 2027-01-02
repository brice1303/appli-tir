# CINQUIÈME CONTRÔLE, lot 9 : ce que la correction de C4-D1 peut casser. Entrée frappée normalement valide toujours un formulaire et active toujours un bouton ;
# les boutons moins et plus se répètent encore quand Entrée est tenue. (L'épreuve 821 n'a pas de champ de précision : mon second essai le remplissait à tort.)
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
B = charger('c5b4', 'c5-outils-b4.py')
O = charger('c5o', 'c5-outils.py')
from c5b4 import *
L = '9'
def pret(p): p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(420)
def ferme(p): p.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')"); p.wait_for_timeout(80)
def maintenir(p, sel, duree=1000, delai=500, cadence=33, touche='Enter'):
    pret(p); p.focus(sel); n = 1; p.keyboard.down(touche); t0 = time.time(); p.wait_for_timeout(delai)
    while (time.time() - t0) * 1000 < duree: p.keyboard.down(touche); n += 1; p.wait_for_timeout(cadence)
    p.keyboard.up(touche); p.wait_for_timeout(450); return n
def titre(p): return p.inner_text('.voile #feuille-titre') if p.query_selector('.voile') else None
with sync_playwright() as pw:
    s = S(pw, jour='2026-12-30T10:00:00', service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.aller('#/materiel', '#btn-arme-ajouter')
    # boutons et liens
    pret(p); p.focus('#btn-arme-ajouter'); p.keyboard.press('Enter'); p.wait_for_timeout(200); t1 = titre(p); p.keyboard.press('Escape'); ferme(p)
    pret(p); p.focus('#btn-lot-ajouter'); p.keyboard.press('Space'); p.wait_for_timeout(200); t2 = titre(p); p.keyboard.press('Escape'); ferme(p)
    note(L, 'Entrée frappée sur « Ajouter une arme », Espace sur « Ajouter un lot » : la feuille s\'ouvre', t1 == 'Nouvelle arme' and t2 == 'Nouveau lot de munitions', f'{t1} ; {t2}')
    # formulaires validés par Entrée dans un champ
    pret(p); p.focus('#btn-arme-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#fiche-arme-nom'); p.fill('#fiche-arme-nom', 'Carabine'); p.select_option('#fiche-arme-clic', '0.25|moa'); p.fill('#fiche-arme-distance', '25'); p.select_option('#fiche-arme-calibre', '5.6')
    p.focus('#fiche-arme-nom'); p.wait_for_timeout(420); p.keyboard.press('Enter'); p.wait_for_timeout(500); a = s.base_de_donnees()['magasins']['armes']; ta = titre(p); ferme(p)
    note(L, 'Entrée frappée dans le nom d\'une arme remplie : la fiche est enregistrée, une fois, la feuille se ferme', len(a) == 1 and a[0]['nom'] == 'Carabine' and ta is None, f'{[x["nom"] for x in a]} ; feuille : {ta}')
    pret(p); p.focus('#btn-lot-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#lot-nom'); p.fill('#lot-nom', 'Lot du clavier'); p.select_option('#lot-calibre', '5.6'); p.fill('#lot-stock', '100')
    p.focus('#lot-stock'); p.wait_for_timeout(420); p.keyboard.press('Enter'); p.wait_for_timeout(500); l = s.base_de_donnees()['magasins']['munitions']; tl = titre(p); ferme(p)
    note(L, 'Entrée frappée dans le stock d\'un lot rempli : le lot est enregistré, une fois, la feuille se ferme', len(l) == 1 and l[0]['stock'] == 100 and tl is None, f'{[(x.get("nom") or x.get("libelle") or sorted(x)[:6], x["stock"]) for x in l]} ; feuille : {tl}')
    pret(p); p.focus('#btn-seance-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#seance-date'); p.fill('#seance-lieu', 'Stand'); p.focus('#seance-lieu'); p.wait_for_timeout(420); p.keyboard.press('Enter'); p.wait_for_timeout(500); c = s.base_de_donnees()['magasins']['carnet_tirs']; tc = titre(p); ferme(p)
    note(L, 'Entrée frappée dans le lieu d\'une séance (voulu) : la séance est enregistrée, une fois, la feuille se ferme', len(c) == 1 and c[0].get('lieu') == 'Stand' and tc is None, f'{len(c)} séance(s), lieu {c[0].get("lieu") if c else None} ; feuille : {tc}')
    # fiche existante : Entrée frappée sur sa ligne l'ouvre, une correction validée par Entrée est gardée
    pret(p); p.focus('[data-arme]'); p.keyboard.press('Enter'); p.wait_for_selector('#fiche-arme-nom'); t3 = titre(p); p.fill('#fiche-arme-nom', 'Carabine corrigée'); p.wait_for_timeout(420); p.keyboard.press('Enter'); p.wait_for_timeout(500); a = s.base_de_donnees()['magasins']['armes']; ferme(p)
    note(L, 'Entrée frappée sur la ligne d\'une arme : la fiche s\'ouvre ; nom corrigé puis Entrée : la correction est gardée, toujours une seule arme', t3 == "Modifier l'arme" and [x['nom'] for x in a] == ['Carabine corrigée'], f'{t3} ; {[x["nom"] for x in a]}')
    # onglet au clavier
    p.focus('nav.onglets a[href="#/minuteur"]'); p.keyboard.press('Enter'); p.wait_for_selector('#liste-epreuves'); r = p.evaluate('location.hash')
    note(L, 'Entrée frappée sur l\'onglet « Minuteur » : l\'écran change', r == '#/minuteur', r)
    note(L, 'Entrée normale, Matériel : console', not [x for x in s.logs if 'blocked by Playwright' not in x], s.logs[:3]); s.fermer()
    # minuteur : feuille d'une épreuve et « Démarrer l'épreuve » par Entrée ; « plus » tenu sur le résultat se répète
    s = O.S(pw); p = s.ouvrir(); pret(p); p.focus('[data-epreuve="821"]'); p.keyboard.press('Enter'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.wait_for_timeout(420); p.focus('.feuille [data-action="demarrer"]'); p.keyboard.press('Enter'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(450); m = s.m()
    O.note(L, 'Entrée frappée sur la ligne de l\'épreuve 821 puis sur « Démarrer l\'épreuve » : l\'épreuve démarre à la préparation', m['i'] == 0 and m['mot'] == 'PRÉPARATION', f"étape {m['i'] + 1} {m['mot']}")
    p.focus('#btn-min-passer'); p.keyboard.press('Enter'); p.wait_for_timeout(450); m1 = s.m(); p.keyboard.press('Enter'); p.wait_for_timeout(300); m2 = s.m()
    O.note(L, 'Entrée frappée sur « Passer cette attente », puis de nouveau 450 ms après : la préparation puis le chargement sont passés (voulu)', m1['i'] == 1 and m2['i'] == 2, f"étape {m1['i'] + 1} {m1['mot']} puis étape {m2['i'] + 1} {m2['mot']}")
    s.finir(tombes=[0, 1]); s.ecoute(); p.wait_for_timeout(450); avant = s.texte('#match-series-1'); n = maintenir(p, '#match-series [data-rang="1"][data-pas="1"]'); apres = s.texte('#match-series-1')
    O.note(L, f'résultat du match, Entrée tenue 1 000 ms sur « plus » d\'une série ({n} appuis répétés) : le nombre de gongs monte à chaque répétition (voulu)', avant.startswith('2 gongs') and int(apres.split()[0]) >= 5, f'{avant} → {apres}')
    p.focus('#btn-match-garder'); p.wait_for_timeout(300); p.keyboard.press('Enter'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs']
    O.note(L, 'Entrée frappée sur « Garder ce match » : un match gardé', len(mm) == 1, f"{len(mm)} match(s) ; {s.texte('#minuteur-annonce')}")
    O.note(L, 'Entrée normale, minuteur : console', not s.logs, s.logs[:3]); s.fermer()
    R_tous = R + O.R
    json.dump(R_tous, open(D + 'c5-lot9-resultats.json', 'w'), ensure_ascii=False, indent=1)
    c = lambda r: sum(1 for x in R_tous if x['resultat'] == r)
    print(f"\n{c('réussi')} réussis, {c('échec')} échecs, {c('non fait')} non faits, {c('constat')} constats / {len(R_tous)}")
