# SECOND CONTRÔLE, lot 4 : quand une feuille se ferme, l'écran du dessous n'obéit pas pendant un tiers de seconde.
# Rien ne doit être cassé sur les feuilles de Matériel, du tir et de la photo ; un toucher fait une demi-seconde après la fermeture doit être pris.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
O = charger('c2b4', 'c2-outils-b4.py')
from c2b4 import *

L = '4'
def xy(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, innerWidth, innerHeight]; }')
    assert 0 <= b[0] <= b[2] and 0 <= b[1] <= b[3], f'{sel} hors de la fenêtre : {b}'
    return b[0], b[1]
def ouverte(p): return p.query_selector('.voile:not(.parti)') is not None
def titre(p):
    el = p.query_selector('.voile:not(.parti) #feuille-titre'); return el.inner_text() if el else None
def voiles(p): return p.evaluate("document.querySelectorAll('.voile').length")
def sans_voile(p): p.wait_for_function("!document.querySelector('.voile')")


def fermeture(s, nom, ouvrir_sel, fermer, dessous_sel, effet, defaire=None, attente2=500):
    """Ouvre la feuille (toucher sur ouvrir_sel), la ferme (fermer : 'annuler', 'echap', 'voile' ou un sélecteur), touche aussitôt dessous_sel
    (un doigt qui rebondit ou un toucher trop rapide) puis de nouveau attente2 ms après la fermeture. effet() dit si le toucher a été pris."""
    p = s.page; sans_voile(p)
    p.tap(ouvrir_sel); p.wait_for_selector('.voile:not(.parti) .feuille'); p.wait_for_timeout(120)
    cible = xy(p, dessous_sel)
    if fermer == 'echap': t0 = time.time(); p.keyboard.press('Escape')
    elif fermer == 'voile': t0 = time.time(); p.touchscreen.tap(195, 12)
    else:
        sel = '.feuille [data-action="fermer"]' if fermer == 'annuler' else fermer
        p.eval_on_selector(sel, 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(60); c = xy(p, sel); t0 = time.time(); p.touchscreen.tap(*c)
    fermee = not ouverte(p)
    p.touchscreen.tap(*cible); d1 = (time.time() - t0) * 1000; p.wait_for_timeout(80); e1 = effet()
    reste = attente2 - (time.time() - t0) * 1000
    if reste > 0: p.wait_for_timeout(reste)
    nv = voiles(p)
    p.touchscreen.tap(*cible); d2 = (time.time() - t0) * 1000; p.wait_for_timeout(300); e2 = effet()
    note(L, nom, fermee and not e1 and e2 and nv == 0, f'feuille fermée : {fermee} ; toucher {d1:.0f} ms après : {"PRIS" if e1 else "ignoré"} ; voiles restants avant le second : {nv} ; toucher {d2:.0f} ms après : {"pris" if e2 else "IGNORÉ"}')
    if defaire: defaire()


with sync_playwright() as pw:
    # ================= Matériel =================
    s = S(pw); p = s.ouvrir(); s.choisir('c50'); s.materiel()
    fermer_ouverte = lambda: (p.tap('.feuille [data-action="fermer"]'), sans_voile(p)) if ouverte(p) else None
    for mode in ('annuler', 'echap', 'voile'):
        fermeture(s, f'Matériel, feuille « Nouvelle arme » fermée par {dict(annuler="« Annuler »", echap="la touche Échap", voile="un toucher hors de la feuille")} : toucher aussitôt ignoré, toucher à 0,5 s pris', '#btn-arme-ajouter', mode, '#btn-arme-ajouter', lambda: titre(p) == 'Nouvelle arme', fermer_ouverte)
    fermeture(s, 'Matériel, feuille « Nouveau lot de munitions » fermée par « Annuler » : toucher aussitôt ignoré, toucher à 0,5 s pris', '#btn-lot-ajouter', 'annuler', '#btn-lot-ajouter', lambda: titre(p) == 'Nouveau lot de munitions', fermer_ouverte)
    fermeture(s, 'Matériel, feuille « Nouvelle séance » fermée par « Annuler » : toucher aussitôt ignoré, toucher à 0,5 s pris', '#btn-seance-ajouter', 'annuler', '#btn-seance-ajouter', lambda: titre(p) == 'Nouvelle séance', fermer_ouverte)
    fermeture(s, 'Matériel, toucher 400 ms après la fermeture (juste après le tiers de seconde) : pris', '#btn-arme-ajouter', 'annuler', '#btn-arme-ajouter', lambda: titre(p) == 'Nouvelle arme', fermer_ouverte, attente2=400)
    # rebond au même endroit que « Annuler » : rien ne s'ouvre, rien ne change
    sans_voile(p); p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); p.eval_on_selector('.feuille [data-action="fermer"]', 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(80)
    c = xy(p, '.feuille [data-action="fermer"]'); avant = (p.evaluate('location.hash'), len(s.listes()['armes'])); p.touchscreen.tap(*c); p.touchscreen.tap(*c); p.wait_for_timeout(120); p.touchscreen.tap(*c); p.wait_for_timeout(450)
    note(L, 'Matériel, « Annuler » touché trois fois de suite au même endroit (rebonds) : feuille fermée, rien d\'autre ne s\'ouvre, même écran', not ouverte(p) and voiles(p) == 0 and (p.evaluate('location.hash'), len(s.listes()['armes'])) == avant, f"{p.evaluate('location.hash')}")
    # création, modification, suppression par de vrais touchers ; rebond sur « Enregistrer »
    ok_lot = s.lot('Lot feuilles', stock='60'); sans_voile(p); lot_id = s.base_de_donnees()['magasins']['munitions'][0]['id']
    p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); p.fill('#fiche-arme-nom', 'Arme feuilles'); p.select_option('#fiche-arme-clic', '0.25|moa'); p.fill('#fiche-arme-distance', '25'); p.select_option('#fiche-arme-calibre', '5.6'); p.select_option('#fiche-arme-lot', lot_id)
    p.eval_on_selector('.feuille [data-action="garder"]', 'e => e.scrollIntoView({block: "center"})'); p.wait_for_timeout(80); c = xy(p, '.feuille [data-action="garder"]'); p.touchscreen.tap(*c); p.touchscreen.tap(*c); p.wait_for_timeout(120); p.touchscreen.tap(*c); p.wait_for_timeout(500)
    li = s.listes()
    note(L, 'Matériel, « Enregistrer » une arme touché trois fois (rebonds) : une seule arme, feuille fermée, rien d\'autre ne s\'ouvre', len(li['armes']) == 1 and not ouverte(p) and voiles(p) == 0 and ok_lot, [x['texte'] for x in li['armes']])
    p.tap('[data-arme]'); p.wait_for_selector('#fiche-arme-nom'); t = titre(p); p.fill('#fiche-arme-nom', 'Arme renommée'); p.tap('.feuille [data-action="garder"]'); sans_voile(p)
    p.wait_for_timeout(200); p.tap('[data-lot]'); p.wait_for_selector('#lot-stock'); t2 = titre(p); p.fill('#lot-stock', '75'); p.tap('.feuille [data-action="garder"]'); sans_voile(p)
    ok_s = s.seance('2026-12-01', controlee=True, lieu='Stand'); sans_voile(p); p.tap('[data-seance]'); p.wait_for_selector('#seance-lieu'); t3 = titre(p); p.fill('#seance-lieu', 'Stand couvert'); p.tap('.feuille [data-action="garder"]'); sans_voile(p)
    li = s.listes()
    note(L, 'Matériel : arme renommée, stock du lot corrigé, séance modifiée, chaque fiche rouverte une demi-seconde au plus après la fermeture de la précédente', t == "Modifier l'arme" and t2 == 'Modifier le lot' and t3 == 'Modifier la séance' and ok_s and 'Arme renommée' in li['armes'][0]['texte'] and '75' in li['lots'][0]['texte'] and 'Stand couvert' in li['seances'][0]['texte'], [x['texte'] for x in li['armes'] + li['lots'] + li['seances']])
    # suppressions en deux touchers
    def supprimer(sel):
        p.tap(sel); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.eval_on_selector('.feuille [data-action="supprimer"]', 'e => e.scrollIntoView({block: "center"})'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(450); m = p.inner_text('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); sans_voile(p); return m
    m1 = supprimer('[data-seance]'); p.wait_for_timeout(150); m2 = supprimer('[data-lot]'); p.wait_for_timeout(150); li = s.listes()
    note(L, 'Matériel : séance puis lot supprimés en deux touchers, l\'arme reste et n\'a plus de lot', m1 == m2 == 'Confirmer la suppression' and not li['seances'] and not li['lots'] and len(li['armes']) == 1 and s.base_de_donnees()['magasins']['armes'][0].get('munition_id') is None, f"{[x['texte'] for x in li['armes']]} ; annonce : {li['annonce']}")
    # dix ouvertures et fermetures rapprochées
    for k in range(10):
        p.tap('#btn-arme-ajouter'); p.wait_for_selector('.voile:not(.parti) #fiche-arme-nom'); p.tap('.feuille [data-action="fermer"]'); p.wait_for_timeout(380)
    p.wait_for_timeout(100); nv = voiles(p); p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom'); t = titre(p); p.tap('.feuille [data-action="fermer"]'); sans_voile(p)
    note(L, 'Matériel : dix ouvertures et fermetures rapprochées, aucun voile ne reste, l\'écran répond', nv == 0 and t == 'Nouveau lot de munitions', f'{nv} voile(s) restant(s)')
    # clavier : Échap puis Entrée aussitôt
    p.focus('#btn-arme-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#fiche-arme-nom'); p.keyboard.press('Escape'); foc = p.evaluate('document.activeElement.id'); p.keyboard.press('Enter'); p.wait_for_timeout(200); re_ = titre(p)
    note(L, 'Matériel au clavier : Échap rend le focus au bouton d\'origine ; Entrée aussitôt rouvre la feuille (le clavier n\'est pas retenu)', 'constat', f'focus : {foc} ; feuille rouverte : {re_}')
    if ouverte(p): p.keyboard.press('Escape'); sans_voile(p)
    note(L, 'Matériel : console', not [x for x in s.logs if 'blocked by Playwright' not in x], s.logs[:4])

    # ================= Tir =================
    s.arme('Seconde arme'); sans_voile(p); s.aller('#/tir', '#btn-essai')
    fermeture(s, 'Tir, feuille « Ton arme pour les prochaines séries » fermée : toucher aussitôt sur « Essayer sans caméra » ignoré, à 0,5 s pris', '#btn-changer-arme', 'annuler', '#btn-essai', lambda: p.evaluate('location.hash') == '#/essai')
    p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000); s.tirer(2)
    nb = lambda: len(s.etat()['tir']['impacts']) if s.etat()['tir'] else -1
    p.tap('#btn-quitter'); p.wait_for_selector('.feuille [data-action="continuer"]'); txt = p.inner_text('.feuille'); cc = xy(p, '#btn-coup'); c = xy(p, '.feuille [data-action="continuer"]')
    p.touchscreen.tap(*c); p.touchscreen.tap(*c); p.wait_for_timeout(40); p.touchscreen.tap(*cc); p.wait_for_timeout(250); n1 = nb(); en_serie = p.evaluate('location.hash') == '#/essai'
    p.wait_for_timeout(300); p.touchscreen.tap(*cc); p.wait_for_function("window.tir.etat().tir.impacts.length === 3", timeout=9000); n2 = nb()
    note(L, 'Tir, « Quitter la série ? » puis « Continuer la série » (touché deux fois) : la série continue ; un tir touché aussitôt est ignoré, un tir une demi-seconde après est compté', en_serie and n1 == 2 and n2 == 3, f'feuille : {txt[:60]!r} ; impacts : 2 → {n1} → {n2}')
    p.wait_for_timeout(800); p.tap('#btn-quitter'); p.wait_for_selector('.feuille [data-action="garder"]'); c = xy(p, '.feuille [data-action="garder"]'); p.touchscreen.tap(*c); p.touchscreen.tap(*c); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(500)
    bd = s.base_de_donnees(); r = s.resultat()
    note(L, 'Tir, « Garder et voir le résultat » touché deux fois : une seule série de 3 impacts, résultat affiché, aucune feuille ouverte', len(bd['magasins']['series']) == 1 and nombre(r['impacts']) == 3 and not ouverte(p) and voiles(p) == 0, f"{len(bd['magasins']['series'])} série(s), {r['impacts']} impacts, {r['adresse'][:8]}")
    fermeture(s, 'Résultat, feuille « Arme de cette série » fermée : toucher aussitôt ignoré, à 0,5 s pris', '#btn-arme', 'annuler', '#btn-arme', lambda: titre(p) == 'Arme de cette série', fermer_ouverte)
    # changer l'arme de la série, puis supprimer la série
    p.tap('#btn-arme'); p.wait_for_selector('.voile:not(.parti) .feuille'); lignes = p.query_selector_all('.feuille [data-arme-choix], .feuille .ligne');
    choix = p.evaluate("[...document.querySelectorAll('.voile:not(.parti) .feuille button')].map(b => b.textContent.trim().slice(0, 40))")
    p.evaluate("[...document.querySelectorAll('.voile:not(.parti) .feuille button')].find(b => b.textContent.includes('Seconde arme')).click()"); p.wait_for_timeout(600)
    apres = (s.resultat()['calcule'] or '') + ' | ' + (titre(p) or 'aucune feuille')
    if ouverte(p): p.tap('.feuille [data-action="fermer"]'); sans_voile(p)
    note(L, 'Résultat : l\'arme de la série se change depuis la feuille, l\'écran suit', 'Seconde arme' in apres, f'choix proposés : {choix} ; après : {apres}')
    fermeture(s, 'Résultat, feuille « Supprimer cette série ? » fermée : toucher aussitôt ignoré, à 0,5 s pris', '#btn-supprimer', 'annuler', '#btn-supprimer', lambda: titre(p) == 'Supprimer cette série ?')
    p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(700); bd = s.base_de_donnees()
    note(L, 'Résultat : série supprimée depuis sa feuille, retour à un écran qui répond', len(bd['magasins']['series']) == 0 and not ouverte(p) and voiles(p) == 0, f"{p.evaluate('location.hash')}")
    note(L, 'Tir : console', not [x for x in s.logs if 'blocked by Playwright' not in x], s.logs[:4])
    s.fermer()

    # ================= Photo =================
    s = S(pw, jour='2026-12-29T10:00:00'); p = s.ouvrir(); s.choisir('c50')
    r = s.donner('/tmp/ce-b4/photos/doubles_5.6_noir_1.png'); n = len(s.photo()['impacts'])
    m0 = s.photo()['impacts'][0]; s.toucher_mm(m0['xMm'], m0['yMm']); n1 = len(s.photo()['impacts']); p.tap('#btn-photo-annuler'); p.wait_for_timeout(150); n2 = len(s.photo()['impacts'])
    s.valider_photo(); res = s.resultat()
    note(L, 'Photo : analyse, un rond retiré, « Annuler », validation : le parcours tient (12 impacts)', r[0] == 'correction' and n == 12 and n1 == 11 and n2 == 12 and nombre(res['impacts']) == 12, f'{n} → {n1} → {n2} ; résultat {res["impacts"]}')
    fermeture(s, 'Photo, feuille « Date du tir » fermée par « Annuler » : toucher aussitôt ignoré, à 0,5 s pris', '#btn-date', 'annuler', '#btn-date', lambda: titre(p) == 'Date du tir', fermer_ouverte)
    p.tap('#btn-date'); p.wait_for_selector('#serie-date'); p.fill('#serie-date', '2026-12-20'); c = xy(p, '.feuille [data-action="garder"]'); p.touchscreen.tap(*c); p.touchscreen.tap(*c); p.wait_for_timeout(600)
    se = s.base_de_donnees()['magasins']['series'][0]
    note(L, 'Photo, « Enregistrer » la date touché deux fois : date gardée (20 décembre), feuille fermée, rien d\'autre ne s\'ouvre', se.get('date_corrigee') is True and se['debut_le'][:10] in ('2026-12-20', '2026-12-19') and not ouverte(p) and voiles(p) == 0 and '20 déc' in p.inner_text('main'), se['debut_le'])
    fermeture(s, 'Photo, résultat : feuille « Ton arme » (réglage de la série) fermée : toucher aussitôt ignoré, à 0,5 s pris', '#btn-arme', 'annuler', '#btn-arme', lambda: ouverte(p), fermer_ouverte)
    note(L, 'Photo : console', not [x for x in s.logs if 'blocked by Playwright' not in x], s.logs[:4])
    s.fermer()
O.sauver('c2-lot4-resultats.json')
