# Second passage, compléments : détails des deux « échecs » de rotation (script ou appli ?), console sans mes sondes de pixels, texte d'une photo un peu floue, pastille hors du noir, score avec des tailles qui départagent.
from outils import *
from lot_h_corrections_d34_d38 import justesse, proche, session, autre, V, PH, C50
L = 'H'
with sync_playwright() as pw:
    s = session(pw); p = s.page
    for nom, k in (('tournee_tete_en_bas', 2), ('tournee_haut_a_droite', 3)):
        s.donner(PH + nom + '.png')
        for _ in range(k): p.tap('#btn-photo-tourner'); p.wait_for_timeout(200)
        e = s.photo(); a = justesse(e, nom, 1.5)
        note(L, f'D35 {nom} : {k} quarts de tour (repris)', a[0] == a[1] and a[2] == 0 and e.get('quarts') == k, f"{a[0]} sur {a[1]} à leur vraie place, {a[2]} en trop, écart maximal {a[3]:.2f} mm ; quarts = {e.get('quarts')}")
        autre(s)
    # console sans sonde : photo, retouche, quart de tour, annulation, validation, arme
    s.logs.clear(); s.donner(PH + 'tournee_haut_a_gauche.png'); s.toucher_mm(-30, -45); p.tap('#btn-photo-tourner'); p.wait_for_timeout(200); p.tap('#btn-photo-annuler'); p.tap('#btn-photo-vue'); p.tap('#btn-photo-tourner'); p.tap('#btn-photo-tourner'); p.tap('#btn-photo-tourner'); p.tap('#btn-photo-tourner'); p.wait_for_timeout(200)
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(400)
    note(L, 'D35 console pendant rotation, retouche, validation (sans mes sondes de pixels)', not s.logs and not s.dehors, f'{s.logs[:3]}')
    # photo un peu floue de la BONNE cible : que dit l'écran ?
    p.evaluate("location.hash = '#/photo'"); p.wait_for_selector('#btn-photo-choisir'); s.donner(PH + 'face_floue_sigma4.png'); e = s.photo()
    bas = [x.inner_text() for x in p.query_selector_all('#appli p.muet')][-1]
    note(L, 'D36, effet de bord : photo un peu floue de la bonne cible, non redressée', 'info' if 'ne collent pas' in bas else True, f"redressée {e['redresse']} ; texte : « {bas[:230]} »")
    autre(s)
    # pastille de 20 mm hors du noir
    s.donner(PH + 'pastille_10mm_hors_noir.png'); e = s.photo(); pa = V['pastille_10mm_hors_noir']['pastille']
    dans = [(round(m['xMm'], 1), round(m['yMm'], 1), 'à vérifier' if m['doute'] else 'sans réserve') for m in e['impacts'] if math.hypot(m['xMm'] - pa['x'], m['yMm'] - pa['y']) <= pa['rayon'] + 2]
    note(L, 'D37 pastille de 20 mm posée sur le carton clair, hors du noir (détail)', len(dans) == 0, f"{len(dans)} impact(s) proposé(s) sur la pastille : {dans} ; visibles en vue de près : non (pastille à 212 mm du centre) ; pastille vue par l'appli : {e['infos'].get('pastille')}")
    autre(s)
    # trou au centre exact de la pastille : peut-on l'ajouter à la main ?
    s.donner(PH + 'pastille_trou_au_centre.png'); n = len(s.photo()['impacts']); s.toucher_mm(1.5, 1); e = s.photo()
    note(L, 'D37 trou au centre de la pastille : ajout à la main', len(e['impacts']) == n + 1 and proche(e['impacts'], 0, 0) < 2.5, f"non proposé ({n} impacts) ; un toucher à 1,8 mm du centre l'ajoute à {proche(e['impacts'], 0, 0):.2f} mm du vrai centre")
    p.select_option('#photo-calibre', '9'); p.wait_for_timeout(300); e = s.photo()
    note(L, 'D37 trou au centre de la pastille, taille 9 mm indiquée', proche(e['impacts'], 0, 0) < 2, f"proposé : {'oui' if proche(e['impacts'], 0, 0) < 2 else 'NON'} ({len(e['impacts'])} impacts)")
    autre(s)
    # score : tailles qui départagent
    s.donner(PH + 'biais_normal_56.png'); p.select_option('#photo-calibre', '11.5'); p.wait_for_timeout(300); p.select_option('#photo-calibre', '0'); p.wait_for_timeout(300)
    for i in range(1): pass
    p.select_option('#photo-calibre', '5.6'); p.wait_for_timeout(300); imp = s.photo()['impacts']
    tous = {c: score(imp, C50, c)[0] for c in (0, 4.5, 5.6, 9, 11.5)}
    p.tap('#btn-photo-valider'); p.wait_for_selector('#val-impacts'); r1 = s.resultat()
    autre_cal = max((4.5, 9, 11.5), key=lambda c: abs(tous[c] - tous[5.6]))
    p.tap('#btn-arme'); p.wait_for_selector('#arme-distance'); p.fill('#arme-distance', '25'); p.select_option('#arme-calibre', str(autre_cal)); p.tap('[data-action="garder"]'); p.wait_for_selector('#arme-serie'); p.wait_for_timeout(300); r2 = s.resultat()
    note(L, 'D38 score avec des tailles qui départagent', nombre(r1['score']) == tous[5.6] and nombre(r2['score']) == tous[autre_cal] and tous[5.6] != tous[0], f"mes recalculs selon la taille : {tous} ; taille 5,6 choisie sur l'écran photo : affiché {r1['score']} ; arme indiquée ensuite en {autre_cal} mm : affiché {r2['score']}")
    note(L, 'Compléments : console', not s.logs, str(s.logs[:3])); s.fermer()
sauver('lot_h_resultats_complements.json')
