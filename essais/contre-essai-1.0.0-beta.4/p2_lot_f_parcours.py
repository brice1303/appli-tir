# SECOND PASSAGE. Même script qu'au premier passage ; attentes changées à dessein : « il reste aujourd'hui », page d'une version plus ancienne
# que la base (« L'appli a été mise à jour… »), échec d'écriture d'une fiche dit dans la fiche.
# Lot F : non-régression. Parcours complet au doigt, série interrompue, six cibles, photo (gestes et refus), onglets,
# sans stockage, base illisible, téléphone plein, sans réseau. Mes recalculs sont dans outils.py.
import shutil, tempfile, traceback
from p2_outils import *
L = 'F'
KW = dict(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='fr-FR', timezone_id='Europe/Paris', device_scale_factor=2)


def recalcul(s, imp, ident, code, titre, calibre=0):
    r = s.resultat(); m = modele(ident); g, (sc, mo) = groupement(imp), score(imp, m, calibre); d, h = centre(imp)
    ok = (r['groupement'] is None if len(imp) < 2 else abs(nombre(r['groupement']) - g) < (0.06 if g < 9.95 else 0.51)) and nombre(r['score']) == sc and nombre(r['impacts']) == len(imp)
    note(L, f"{code} {titre}", ok, f"{r['impacts']} impacts, {r['groupement']} (mon calcul {g:.2f} mm), {r['score']} (mon calcul {sc} points, {mo} mouche(s)), « {r['ecart']} » (mon calcul {d:+.1f} mm à droite, {h:+.1f} mm en haut)")
    return r


def parcours(pw):
    s = S(pw); p = s.ouvrir()
    route = s.etat()['route']; cibles = p.evaluate("() => [...document.querySelectorAll('[data-cible]')].map((b) => b.dataset.cible)"); texte = p.inner_text('main p')
    note(L, 'F01 premier lancement : l\'appli demande la cible, six cibles à zones proposées', route == '#/cible' and cibles == ['carabine-10m', 'pistolet-10m', 'c50', 'pistolet-vitesse-25m', 'carabine-50m', 'carabine-300m'] and texte == 'Choisis ta cible. Tu pourras en changer plus tard.', f"{route} ; {cibles}")
    s.choisir('c50'); boutons = [b.inner_text().strip() for b in p.query_selector_all('main .bloc button')]
    note(L, 'F02 accueil : la cible choisie, trois boutons, la version « 1.0 bêta 4 »', p.inner_text('#nom-cible') == 'Pistolet précision 25 m et 50 m (C50)' and boutons == ['Tirer en direct', 'Analyser une photo', 'Essayer sans caméra'] and p.inner_text('#version') == 'Mouche · version 1.0 bêta 4', f"{boutons} ; {p.inner_text('#version')}")
    t0 = time.time(); s.essai_pret(); pret = time.time() - t0
    desactive = p.is_disabled('#btn-terminer') is False and len(s.etat()['tir']['impacts']) == 0
    s.tirer(5); e = s.etat()['tir']; paires, seuls = apparier(e['impacts'], [dict(x=v['xMm'], y=v['yMm']) for v in e['verite']], 6)
    note(L, 'F03 essai sans caméra : cible trouvée seule, cinq tirs, cinq impacts au bon endroit', len(e['impacts']) == 5 and len(paires) == 5 and not seuls, f"prêt en {pret:.1f} s ; écart au plus {max(d for _, d in paires.values()):.2f} mm de la vérité du simulateur ; bandeau « {p.inner_text('#bandeau')} »")
    p.tap('#btn-defaire'); p.wait_for_timeout(200); n4 = len(s.etat()['tir']['impacts']); s.tirer(1); imp = s.etat()['tir']['impacts']
    note(L, 'F04 « Annuler » retire le dernier impact, le tir suivant est compté', n4 == 4 and len(imp) == 5, f"5 -> {n4} -> {len(imp)}")
    p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(150)
    r = recalcul(s, imp, 'c50', 'F05', 'résultat du tir simulé : impacts, groupement, score au centre du trou, égaux à mon recalcul')
    note(L, 'F06 le résultat d\'un tir simulé le dit, et ne propose pas de réglage sans arme', r['simule'] == 'Tir simulé : ce n\'est pas un résultat de stand.' and 'Indique ton arme pour avoir le réglage en clics.' in r['reglage_texte'] and 'Compté au centre du trou.' in r['mouches'], f"{r['simule']} ; {r['mouches']}")
    p.go_back(); p.wait_for_timeout(500); h = p.evaluate('location.hash')
    note(L, 'F07 le bouton retour du téléphone, depuis le résultat, ne relance pas un tir', h in ('#/tir', '') and s.etat()['tir'] is None, f"retour arrière : écran {h or 'accueil'}")
    s.aller('#/progression', '[data-serie]'); t = p.inner_text('main').replace('\n', ' ')
    note(L, 'F08 Progression : la série, avec l\'étiquette « Tir simulé »', '1 série gardée sur ce téléphone.' in t and 'Tir simulé' in t and '5 impacts' in t, t[:200])
    p.tap('[data-serie]'); p.wait_for_selector('#btn-supprimer'); p.tap('#btn-supprimer'); p.wait_for_selector('.feuille'); f = p.inner_text('.feuille').replace('\n', ' | ')
    p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee(); n1 = len(s.base_de_donnees()['magasins']['series'])
    p.tap('#btn-supprimer'); p.wait_for_selector('.feuille'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_function("location.hash === '#/progression'"); p.wait_for_timeout(250); t = p.inner_text('main').replace('\n', ' '); bd = s.base_de_donnees()['magasins']
    note(L, 'F09 supprimer une série : confirmation, « Garder la série » la garde, « Supprimer » l\'efface avec ses impacts', n1 == 1 and 'Série supprimée.' in t and 'Aucune série pour l\'instant.' in t and not bd['series'] and not bd['impacts'], f"feuille : {f} ; puis : {t[:90]}")

    # --- Série interrompue ---
    s.aller('#/tir', '#btn-essai'); s.essai_pret(); s.tirer(3); avant = s.etat()['tir']['impacts']
    p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_selector('#brouillon'); t = p.inner_text('#brouillon p'); caches = p.query_selector('#btn-essai') is None
    p.tap('#btn-brouillon-voir'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(200); bd = s.base_de_donnees()['magasins']; gardes = sorted(bd['impacts'], key=lambda m: m['ordre'])
    memes = len(gardes) == 3 and all(abs(a['xMm'] - b['x']) < 1e-9 and abs(a['yMm'] - b['y']) < 1e-9 for a, b in zip(avant, gardes))
    note(L, 'F10 série interrompue (page rechargée après 3 tirs) : proposée à l\'accueil, gardée à l\'identique', t == 'Série interrompue : 3 impacts gardés. Garde-la ou efface-la avant d\'en tirer une autre.' and caches and memes and len(bd['series']) == 1 and s.resultat()['simule'] is not None, f"« {t} » ; boutons de tir masqués : {caches} ; mêmes positions : {memes}")
    s.aller('#/tir', '#btn-essai'); s.essai_pret(); s.tirer(2); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_selector('#brouillon'); p.tap('#btn-brouillon-effacer'); p.wait_for_selector('#btn-essai'); t = p.inner_text('main .message')
    note(L, 'F11 série interrompue, « Effacer » : rien n\'est gardé, l\'accueil redevient normal', t == 'Série interrompue effacée.' and len(s.base_de_donnees()['magasins']['series']) == 1, t)
    s.essai_pret(); p.tap('#btn-quitter'); p.wait_for_selector('#btn-essai'); sans = p.query_selector('.voile') is None
    s.essai_pret(); s.tirer(2); p.tap('#btn-quitter'); p.wait_for_selector('.feuille'); f = [b.inner_text() for b in p.query_selector_all('.feuille button')]; p.tap('.feuille [data-action="continuer"]'); s.feuille_fermee(); s.tirer(1); n = len(s.etat()['tir']['impacts'])
    p.tap('#btn-quitter'); p.wait_for_selector('.feuille'); p.tap('.feuille [data-action="garder"]'); p.wait_for_selector('#val-impacts'); n2 = nombre(p.inner_text('#val-impacts'))
    note(L, 'F12 quitter : sans impact, retour direct ; avec impacts, on peut continuer, puis garder', sans and f == ['Garder et voir le résultat', 'Quitter sans garder', 'Continuer la série'] and n == 3 and n2 == 3, f"{f} ; {n} impacts après « Continuer », {n2:.0f} gardés")

    # --- Les six cibles ---
    for ident in ('carabine-10m', 'pistolet-10m', 'c50', 'pistolet-vitesse-25m', 'carabine-50m', 'carabine-300m'):
        s.aller('#/cible', '[data-cible]'); s.choisir(ident); imp = s.serie_simulee(2)
        recalcul(s, imp, ident, 'F13', f"cible « {modele(ident)['nom']} » : deux tirs simulés, résultat égal à mon recalcul")
    s.aller('#/cible', '[data-cible]'); s.choisir('c50')

    # --- Onglets, adresses inconnues ---
    vus = {}
    for route, titre in (('#/tir', 'Tir'), ('#/progression', 'Progression'), ('#/materiel', 'Matériel'), ('#/minuteur', 'Minuteur')):
        p.tap(f'nav.onglets a[href="{route}"]'); p.wait_for_function(f"window.tir.etat().route === '{route}'"); p.wait_for_timeout(120)
        vus[route] = (p.inner_text('h1'), p.evaluate("document.querySelector('nav.onglets a[aria-current=page]').getAttribute('href')"), p.title())
    note(L, 'F14 quatre onglets : chacun ouvre son écran et se marque comme l\'écran en cours', all(vus[r][0] == t and vus[r][1] == r and vus[r][2] == f'{t} · Mouche' for r, t in (('#/tir', 'Tir'), ('#/progression', 'Progression'), ('#/materiel', 'Matériel'), ('#/minuteur', 'Minuteur'))), str(vus))
    note(L, 'F15 Minuteur : dit clairement qu\'il n\'est pas encore fait', 'Pas encore construit dans cette version.' in p.inner_text('main'), p.inner_text('main').replace('\n', ' ')[:140])
    p.evaluate("location.hash = '#/nimporte'"); p.wait_for_timeout(300); a = p.evaluate('location.hash'); p.evaluate("location.hash = '#/serie/inconnue'"); p.wait_for_timeout(300); b = p.inner_text('main').replace('\n', ' ')
    note(L, 'F16 adresse inconnue : retour à l\'accueil ; série inconnue : l\'écran le dit', a == '#/tir' and 'Cette série n\'existe plus.' in b, f"{a} ; {b[:60]}")

    # --- Photo : gestes ---
    s.aller('#/photo', '#btn-photo-choisir'); conseils = [x.inner_text() for x in p.query_selector_all('.conseils li')]
    r = s.donner(PHOTOS + 'ronds_5.6_noir.png'); e = s.photo(); n0 = len(e['impacts'])
    note(L, 'F17 photo : conseils avant la photo, analyse, dix impacts proposés pour dix trous', conseils == ['La cible en entier, bien de face.', 'Le haut de la cible en haut de la photo.', 'Posée sur un fond clair : je vois mieux les trous.'] and r[0] == 'correction' and n0 == 10 and e['redresse'], f"{r[1]:.1f} s ; {n0} impacts ; « {p.inner_text('#photo-resume')} »")
    m = e['impacts'][2]; s.toucher_mm(m['xMm'], m['yMm']); n1 = len(s.photo()['impacts']); p.tap('#btn-photo-annuler'); p.wait_for_timeout(120); n2 = len(s.photo()['impacts'])
    s.toucher_mm(5, -40); e2 = s.photo(); ajoute = e2['impacts'][-1]; p.tap('#btn-photo-annuler'); p.wait_for_timeout(120); n3 = len(s.photo()['impacts'])
    note(L, 'F18 photo : toucher un rond le retire, « Annuler » le remet ; toucher le carton ajoute un impact, « Annuler » l\'enlève', (n1, n2, len(e2['impacts']), n3) == (9, 10, 11, 10) and ajoute['origine'] == 'manuel' and math.hypot(ajoute['xMm'] - 5, ajoute['yMm'] + 40) < 1.5, f"{n0} -> {n1} -> {n2} -> {len(e2['impacts'])} -> {n3} ; impact ajouté à {math.hypot(ajoute['xMm'] - 5, ajoute['yMm'] + 40):.2f} mm du point touché")
    p.tap('#btn-photo-vue'); p.wait_for_timeout(200); large = s.photo()['vue']; t1 = p.inner_text('#btn-photo-vue'); p.tap('#btn-photo-vue'); p.wait_for_timeout(200); pres = s.photo()['vue']
    note(L, 'F19 photo : vue large, puis retour à la vue de près', large['large'] and large['demi'] > 250 and t1 == 'Voir de près' and not pres['large'] and abs(pres['demi'] - 115) < 0.01, f"large ±{large['demi']:.0f} mm, de près ±{pres['demi']:.0f} mm")
    p.select_option('#photo-calibre', '5.6'); p.wait_for_timeout(250); e3 = s.photo()
    note(L, 'F20 photo : indiquer la taille des trous refait la proposition', e3['calibreMm'] == 5.6 and len(e3['impacts']) == 10, f"{len(e3['impacts'])} impacts, taille {e3['calibreMm']}")
    imp = s.photo()['impacts']; s.valider_photo(); r = recalcul(s, imp, 'c50', 'F21', 'photo validée : résultat égal à mon recalcul (score avec des trous de 5,6 mm)', 5.6)
    ph = p.evaluate("() => { const im = document.querySelector('#photo-serie img'); return { large: im ? im.naturalWidth : 0, marques: document.querySelectorAll('#photo-serie .marque').length, sens: (document.querySelector('#sens-photo') || {}).innerText }; }")
    note(L, 'F22 photo gardée avec la série : image affichée, un rond par impact, mention du sens du réglage, pas de bandeau « simulé »', ph['large'] > 300 and ph['marques'] == 10 and ph['sens'] == 'Le sens du réglage suppose que le haut de la cible était en haut de la photo.' and r['simule'] is None, str(ph))
    adr = r['adresse']; p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_selector('#photo-serie img'); p.wait_for_timeout(300); l2 = p.evaluate("document.querySelector('#photo-serie img').naturalWidth"); s.aller('#/progression', '[data-serie]'); t = p.inner_text('[data-serie]').replace('\n', ' ')
    note(L, 'F23 après rechargement : la photo est toujours là ; Progression porte l\'étiquette « Photo »', l2 > 300 and 'Photo' in t and 'Tir simulé' not in t, f"image de {l2} px ; {t}")
    s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + 'ronds_5.6_noir.png'); p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    note(L, 'F24 « Choisir une autre photo » repart de zéro', s.photo() is None)

    # --- Photo : refus ---
    attendus = {'refus_temoin_face.png': None, 'refus_texte.jpg': 'Je n\'arrive pas à lire ce fichier. Choisis une photo.', 'refus_vide.png': 'Je n\'arrive pas à lire ce fichier. Choisis une photo.',
                'refus_gros_plan_sans_anneau.png': 'Reprends-la d\'un peu plus loin', 'refus_gros_plan_98mm.png': 'Reprends-la d\'un peu plus loin', 'refus_gros_plan_180mm.png': 'Reprends-la d\'un peu plus loin',
                'refus_rond_coupe.png': 'Le rond noir n\'est pas en entier sur la photo. Reprends-la d\'un peu plus loin.', 'refus_cote_25.png': 'La cible est prise trop de biais. Reprends la photo bien en face.',
                'refus_cote_35.png': 'La cible est prise trop de biais. Reprends la photo bien en face.', 'refus_floue.png': 'La photo est floue. Reprends-la en tenant le téléphone immobile.', 'refus_minuscule.png': 'assez grande sur la photo'}
    for nom, att in attendus.items():
        r = s.donner(PHOTOS + nom)
        if att is None:
            note(L, f"F25 photo témoin de face ({nom}) : acceptée", r[0] == 'correction' and len(s.photo()['impacts']) == 8, f"{r[0]}, {len(s.photo()['impacts']) if r[0] == 'correction' else r[1]} impacts pour 8 trous"); p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        else:
            vu = r[1] if r[0] == 'refus' else f"ACCEPTÉE : {len(s.photo()['impacts'])} impact proposé, « {p.inner_text('#photo-resume')[:60]} », photo dite redressée : {s.photo()['redresse']}"
            note(L, f"F26 refus, {nom} : message qui dit quoi faire", r[0] == 'refus' and att in r[1] and p.inner_text('#btn-photo-choisir') == 'Choisir une autre photo', f"{r[0]} : « {vu} »")
            if r[0] == 'correction': p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    r = s.donner(PHOTOS + 'refus_tronquee.png'); r2 = s.donner(PHOTOS + 'refus_gros_plan_60mm.png')
    note(L, 'F26b constat : fichier PNG coupé après 3000 octets ; gros plan de 60 mm de côté', 'info', f"PNG coupé : {r[0]}, « {r[1] if r[0] == 'refus' else ''} » ; gros plan de 60 mm : {r2[0]}, « {r2[1] if r2[0] == 'refus' else ''} »")
    if p.query_selector('#btn-photo-autre'): p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
    note(L, 'F27 console et requêtes hors de l\'appli sur tout le parcours', not s.logs and not s.dehors, f"{s.logs[:4]} {s.dehors[:2]}")
    s.fermer()


def stockage(pw):
    # --- Navigation privée simulée : le navigateur n'a pas de base de données ---
    nav = pw.chromium.launch(headless=True); ctx = nav.new_context(**KW); ctx.add_init_script("Object.defineProperty(window, 'indexedDB', { get: () => undefined });")
    s = S(pw, ctx=ctx); s.nav = nav; p = s.ouvrir(); s.choisir('c50'); av = p.inner_text('#sans-stockage') if p.query_selector('#sans-stockage') else None
    note(L, 'F30 sans stockage (navigation privée simulée) : l\'appli s\'ouvre et prévient sur l\'accueil', av == 'Ici, tes séries ne seront pas gardées après la fermeture. Pour les garder, ouvre l\'appli dans Safari ou Chrome, hors navigation privée.', str(av))
    imp = s.serie_simulee(3); r1 = s.resultat(); s.aller('#/progression', '[data-serie]'); n = len(p.query_selector_all('[data-serie]'))
    note(L, 'F31 sans stockage : une série simulée se tire, s\'affiche et se retrouve dans Progression', nombre(r1['impacts']) == 3 and n == 1, f"{r1['impacts']} impacts, {n} série")
    s.lot('Lot mémoire', '5.6', '30', '25'); idl = s.listes()['lots'][0]['id']; s.arme('Carabine mémoire', '0.25|moa', '50', '5.6', lot=idl); s.seance('2026-12-20', True, 'Stand'); li = s.listes()
    note(L, 'F32 sans stockage : arme, lot et séance du carnet s\'ajoutent', len(li['armes']) == 1 and 'Par défaut' in li['armes'][0]['texte'] and len(li['lots']) == 1 and len(li['seances']) == 1 and li['carnet'][0].startswith('1 séance contrôlée compte sur 3'), f"{[x['texte'] for x in li['armes']]} ; {[x['texte'] for x in li['lots']]} ; {li['carnet']}")
    s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + 'ronds_5.6_noir.png'); s.valider_photo(); r = s.resultat(); s.materiel(); li = s.listes()
    note(L, 'F33 sans stockage : une série d\'après photo baisse le stock et lève l\'alerte', r['stock'] == '10 cartouches sorties du lot « Lot mémoire ». Il en restait 20 après cette série.' and r['bas'] == 'Stock bas : il reste aujourd\'hui 20 cartouches du lot « Lot mémoire ».' and 'Stock bas' in li['lots'][0]['texte'], f"« {r['stock']} » ; {li['lots'][0]['texte']}")
    p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); route = s.etat()['route']
    note(L, 'F34 constat : sans stockage, après rechargement', 'info', f"tout est perdu, comme annoncé : l'appli redemande la cible ({route})")
    note(L, 'F35 sans stockage : console', not s.logs, str(s.logs[:3])); s.fermer()

    # --- Une base plus récente que l'appli (ce que verra la bêta 4 le jour où une version suivante aura changé la base) ---
    s = S(pw); p = s.ouvrir(); s.choisir('c50'); s.serie_simulee(2)
    p.evaluate("() => new Promise((ok, ko) => { const d = indexedDB.open('tir', 3); d.onupgradeneeded = () => {}; d.onsuccess = () => { d.result.close(); ok(); }; d.onerror = () => ko(d.error); })")
    p.goto(s.base); p.wait_for_timeout(1500); ecran = (p.evaluate('location.hash'), p.inner_text('h1') if p.query_selector('h1') else None, p.inner_text('main')[:160].replace('\n', ' '))
    clair = 'L\'appli a été mise à jour. Cette page vient d\'une version plus ancienne : recharge-la pour continuer.' in ecran[2] and 'Tes séries sont gardées' in ecran[2] and p.query_selector('#btn-recharger') is not None
    note(L, 'F36 base de données d\'une version plus récente que l\'appli : l\'écran dit ce qui se passe et quoi faire', clair and 'Choisis ta cible' not in ecran[2], f"écran : {ecran} ; console : {s.logs[:2]}")
    s.fermer()

    # --- Téléphone plein : l'écriture est refusée ---
    for magasin, code, titre in (('series', 'F37', 'téléphone plein au moment de garder une série'), ('armes', 'F38', 'téléphone plein au moment d\'enregistrer une arme'), ('munitions', 'F39', 'téléphone plein au moment d\'enregistrer un lot'), ('carnet_tirs', 'F40', 'téléphone plein au moment d\'enregistrer une séance')):
        nav = pw.chromium.launch(headless=True); ctx = nav.new_context(**KW)
        ctx.add_init_script("(() => { const vrai = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) { if (this.name === '%s') throw new DOMException('Quota dépassé', 'QuotaExceededError'); return vrai.apply(this, a); }; })();" % magasin)
        s = S(pw, ctx=ctx); s.nav = nav; p = s.ouvrir(); s.choisir('c50')
        if magasin == 'series':
            s.essai_pret(); s.tirer(2); p.tap('#btn-terminer'); p.wait_for_timeout(800); f = p.inner_text('.feuille').replace('\n', ' | ') if p.query_selector('.feuille') else None
            note(L, f"{code} {titre} : l'écran le dit, les impacts restent", f is not None and 'La série n\'a pas pu être gardée' in f and 'Tes impacts sont toujours là' in f and len(s.etat()['tir']['impacts']) == 2, str(f)[:260])
        else:
            if magasin == 'armes': g = s.arme('Carabine', '0.25|moa', '25', '5.6')
            elif magasin == 'munitions': g = s.lot('Lot', '5.6', '50', '')
            else: g = s.seance('2026-12-20', True)
            p.wait_for_timeout(500); ouverte = p.query_selector('.voile') is not None
            messages = p.evaluate("() => [...document.querySelectorAll('.feuille .erreur, .feuille .message, main .message')].filter((e) => !e.hidden && e.id !== 'carnet-resume').map((e) => e.innerText)")
            saisie = p.evaluate("() => [...document.querySelectorAll('.feuille input[type=text], .feuille input[type=date]')].map((c) => c.value).filter(Boolean)") if ouverte else []
            note(L, f"{code} {titre} : la fiche reste ouverte avec la saisie, et dit que rien n'a été gardé et quoi faire", ouverte and messages == ['L\'enregistrement n\'a pas marché. Ta saisie est toujours là : libère un peu de place sur le téléphone, puis réessaie.'] and len(saisie) >= 1, f"feuille restée ouverte : {ouverte} ; saisie toujours là : {saisie} ; messages à l'écran : {messages or 'aucun'} ; console : {[x[:90] for x in s.logs[:2]]}")
        s.fermer()


def hors_ligne(pw):
    profil = tempfile.mkdtemp(prefix='ce-b4-hl-')
    try:
        kw = dict(headless=True, **KW)
        ctx = pw.chromium.launch_persistent_context(profil, **kw); s = S(pw, ctx=ctx); p = s.ouvrir(); s.choisir('c50'); p.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000)
        t = 0
        while t < 15000 and p.evaluate("caches.open('mouche-1.0.0-beta.4').then((c) => c.keys()).then((k) => k.length)") < 28: p.wait_for_timeout(300); t += 300
        gardes = sorted(u.split('/app/')[1] for u in p.evaluate("caches.open('mouche-1.0.0-beta.4').then((c) => c.keys()).then((k) => k.map((r) => r.url))")); ctx.close()
        import os
        fichiers = sorted(os.path.relpath(os.path.join(d, f), '/home/claude/clone-tir/app') for d, _, fs in os.walk('/home/claude/clone-tir/app') for f in fs if f != 'sw.js')
        note(L, 'F50 après une première visite : tous les fichiers de l\'appli sont gardés pour le hors-ligne', sorted(g for g in gardes if g) == fichiers and '' in gardes, f"{len(gardes)} entrées gardées ; fichiers de app/ hors sw.js : {len(fichiers)} ; manquants : {sorted(set(fichiers) - set(gardes))} ; en trop : {sorted(set(g for g in gardes if g) - set(fichiers))}")
        ctx = pw.chromium.launch_persistent_context(profil, args=['--proxy-server=http://127.0.0.1:9', '--proxy-bypass-list=<-loopback>'], **kw); s = S(pw, ctx=ctx); p = s.page
        s.ouvrir(); p.wait_for_timeout(400); avant = list(s.logs); temoin = p.evaluate("fetch('temoin-hors-cache.txt').then((r) => r.status).catch(() => 'échec')"); p.wait_for_timeout(200); del s.logs[len(avant):]
        note(L, 'F51 sans réseau (aucune requête ne peut sortir) : l\'appli s\'ouvre, en bêta 4, avec la cible choisie', p.inner_text('#version') == 'Mouche · version 1.0 bêta 4' and s.etat()['cible'] == 'c50' and temoin in (503, 'échec'), f"fichier témoin hors cache : {temoin}")
        imp = s.serie_simulee(3); r = s.resultat()
        s.lot('Lot', '5.6', '100', ''); idl = s.listes()['lots'][0]['id']; s.arme('Carabine', '0.25|moa', '50', '5.6', lot=idl); s.seance('2026-12-20', True); li = s.listes()
        s.aller('#/photo', '#btn-photo-choisir'); rp = s.donner(PHOTOS + 'un_double_20_5.6_noir_propre.png'); p.fill('#photo-coups', '11'); p.wait_for_timeout(150); p.tap('#btn-photo-double'); p.wait_for_timeout(150); s.valider_photo(); r2 = s.resultat()
        ok = nombre(r['impacts']) == 3 and len(li['armes']) == 1 and len(li['seances']) == 1 and rp[0] == 'correction' and nombre(r2['impacts']) == 11 and r2['stock'] == '11 cartouches sorties du lot « Lot ». Il en restait 89 après cette série.'
        note(L, 'F52 sans réseau : tir simulé, arme, lot, séance, photo avec doublé annoncé, stock : tout marche', ok, f"simulé {r['impacts']} impacts ; matériel {len(li['armes'])} arme, {len(li['lots'])} lot, {len(li['seances'])} séance ; photo {r2['impacts']} impacts, « {r2['stock']} »")
        for route in ('#/tir', '#/progression', '#/materiel', '#/minuteur'): s.aller(route)
        p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); s.aller('#/progression', '[data-serie]'); n = len(p.query_selector_all('[data-serie]'))
        note(L, 'F53 sans réseau : rechargement, les quatre onglets, les séries sont là, console vide', n == 2 and not s.logs and not s.dehors, f"{n} séries ; console {s.logs[:3]} ; requêtes hors appli {s.dehors[:2]}")
        ctx.close()
    finally:
        shutil.rmtree(profil, ignore_errors=True)


with sync_playwright() as pw:
    for nom in (sys.argv[1:] or ['parcours', 'stockage', 'hors_ligne']):
        try: {'parcours': parcours, 'stockage': stockage, 'hors_ligne': hors_ligne}[nom](pw)
        except Exception: note(L, f'F exception du script ({nom})', False, traceback.format_exc()[-1100:])
sauver('lot_f_resultats_parcours' + ('_' + '_'.join(sys.argv[1:]) if sys.argv[1:] else '') + '.json')
