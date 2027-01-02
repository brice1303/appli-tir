# TROISIÈME CONTRÔLE, lot 2 : C2-D4 (correction gardée au rechargement), C2-D5 (autre épreuve pendant qu'un match attend), C2-D6 (clavier dans les
# feuilles longues), C2-D7 (plein écran décalé), C2-D8 (fiches en double), points « à vérifier » 1, 5 et 6.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c3o', 'c3-outils.py')
from c3o import *
L = '2'
PARTIE = sys.argv[1] if len(sys.argv) > 1 else 'tout'
def veux(x): return PARTIE in ('tout', x)
def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def touchers(s, sel, ecarts):
    p = s.page; s.ecoute(); p.wait_for_timeout(60); x, y = centre(p, sel); p.touchscreen.tap(x, y)
    for e in ecarts:
        if e: p.wait_for_timeout(e)
        p.touchscreen.tap(x, y)
    return x, y
CACHER = "(v) => { Object.defineProperty(document, 'visibilityState', { value: v, configurable: true }); Object.defineProperty(document, 'hidden', { value: v === 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"

with sync_playwright() as pw:
    if veux('a'):
        # ---------- C2-D4 ----------
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('830'); s.finir(tombes=[0, 1, 2]); s.ecoute(); p.wait_for_timeout(450)
        for _ in range(3): p.tap('#match-series [data-rang="0"][data-pas="-1"]')
        p.tap('#match-series [data-rang="3"][data-pas="1"]'); p.fill('#match-precision', '77'); p.wait_for_timeout(300)
        avant = [s.texte(f'#match-series-{k}') for k in range(4)]; t_avant = s.texte('#match-total')
        p.reload(); p.wait_for_selector('#btn-match-reprendre'); ban = s.texte('#match-interrompu'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450)
        apres = [s.texte(f'#match-series-{k}') for k in range(4)]; prec = p.input_value('#match-precision'); t_apres = s.texte('#match-total')
        note(L, 'C2-D4 gongs corrigés sur le résultat (série 1 : 3 → 0, série 4 : 3 → 4), page rechargée, « Voir le résultat » : la correction est toujours là', apres == avant and apres[0].startswith('0 gong') and apres[3].startswith('4 gongs'), f'avant : {avant} ({t_avant}) ; après rechargement : {apres} ({t_apres})')
        note(L, 'C2-D4 la précision saisie avant le rechargement (77) n\'est pas gardée', 'constat', f'champ après rechargement : « {prec} »')
        p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
        note(L, 'C2-D4 match gardé ensuite : séries 0, 3, 3, 4 gongs (50 points), 35 coups', [sum(x['tombes']) for x in mm['series']] == [0, 3, 3, 4] and mm['total'] == 50 and mm['coups'] == 35, f"{[sum(x['tombes']) for x in mm['series']]} total {mm['total']}")
        s.fermer()
        # correction pendant le match, sur un « stop », puis rechargement
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.gongs([0, 1, 2]); s.valider()
        p.wait_for_timeout(420); p.tap('#btn-gongs-corriger'); p.wait_for_selector('#btn-gongs-valider'); s.gongs([2, 9]); s.valider(); p.wait_for_timeout(250)
        p.reload(); p.wait_for_selector('#btn-match-reprendre'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(450); m = s.m()
        note(L, 'C2-D4 (voisin) gongs corrigés pendant le match puis page rechargée : la série corrigée est gardée (gongs 1, 2 et 10)', m['valide'] and len(m['series']) == 1 and [i for i, v in enumerate(m['series'][0]['tombes']) if v] == [0, 1, 9], f"{[i for i, v in enumerate(m['series'][0]['tombes']) if v]}")
        s.fermer()

        # ---------- C2-D5 ----------
        def attente_830(s):
            p = s.ouvrir(); s.demarrer_epreuve('830'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.gongs([0, 1]); s.valider(); p.wait_for_timeout(250)
            p.go_back(); p.wait_for_selector('#match-interrompu'); s.sans_voile(); return p
        s = S(pw); p = attente_830(s)
        p.tap('[data-epreuve="821"]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); avert = s.texte('#epreuve-attente'); s.cap('c3-D5-feuille-avertit')
        s.ecoute(); p.wait_for_timeout(60); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_timeout(200); lib = s.texte('.feuille [data-action="demarrer"]'); encore = p.query_selector('#minuteur-cours') is None
        p.tap('.feuille [data-action="fermer"]'); s.sans_voile(); reste = s.reglage('match_en_cours')
        note(L, 'C2-D5 un 830 attend (1 série notée) ; la feuille du 821 prévient, « Démarrer l\'épreuve » demande une confirmation ; « Fermer » : le 830 attend toujours', avert and '830' in avert and 'abandonne' in avert and lib == "Confirmer : abandonner l'autre match" and encore and reste and reste['epreuve'] == '830' and len(reste['series']) == 1, f'« {avert} » ; bouton : « {lib} »')
        s.fermer()
        for ecart in (0, 150, 300):
            s = S(pw); p = attente_830(s); p.tap('[data-epreuve="821"]'); p.wait_for_selector('.feuille [data-action="demarrer"]')
            touchers(s, '.feuille [data-action="demarrer"]', [ecart]); p.wait_for_timeout(300); pas_parti = p.query_selector('#minuteur-cours') is None; reste = s.reglage('match_en_cours')
            note(L, f'C2-D5 « Démarrer l\'épreuve » touché deux fois ({ {0: "collé", 150: "à 150 ms", 300: "à 300 ms"}[ecart] }) alors qu\'un match attend : rien ne démarre, le match attend toujours', pas_parti and reste and reste['epreuve'] == '830', f"plein écran : {not pas_parti} ; en attente : {reste and reste['epreuve']}")
            p.wait_for_timeout(300); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(450); m = s.m(); reste = s.reglage('match_en_cours')
            if ecart == 0: note(L, 'C2-D5 le toucher voulu qui suit démarre le 821 ; c\'est lui qui est désormais en cours', m['titre'] == 'Épreuve 821' and m['i'] == 0 and reste and reste['epreuve'] == '821', f"{m['titre']} étape {m['i'] + 1} ; en attente : {reste and reste['epreuve']}")
            s.fermer()
        # un programme libre lancé pendant qu'un match attend ne le touche pas
        s = S(pw); p = attente_830(s); p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Libre'); p.tap('.feuille [data-action="garder"]'); s.sans_voile()
        p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); s.avancer(8000)
        p.wait_for_timeout(420); p.tap('#btn-min-arreter'); p.wait_for_timeout(450); p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves'); reste = s.reglage('match_en_cours')
        note(L, 'C2-D5 un programme libre lancé puis arrêté pendant qu\'un match attend : le match attend toujours', reste and reste['epreuve'] == '830' and p.query_selector('#match-interrompu') is not None, s.texte('#match-interrompu'))
        s.fermer()

    if veux('b'):
        # ---------- C2-D6 : clavier dans les feuilles longues ----------
        VU = """() => { const a = document.activeElement, f = document.querySelector('.voile .feuille'); if (!f || !f.contains(a)) return null;
          const r = a.getBoundingClientRect(), pied = f.querySelector('.pied'), q = pied ? pied.getBoundingClientRect() : null, fr = f.getBoundingClientRect(), dansPied = !!(pied && pied.contains(a));
          const el = document.elementFromPoint(r.left + r.width / 2, Math.min(innerHeight - 1, r.top + r.height / 2));
          const atteint = !!el && (el === a || a.contains(el) || el.contains(a) || (a.labels && [...a.labels].some(l => l.contains(el))));
          return { q: a.id || (a.getAttribute('aria-label') || a.textContent).trim().slice(0, 26), haut: Math.round(r.top), bas: Math.round(r.bottom), sousPied: !!q && !dansPied && r.bottom > q.top + 2 && r.top < q.bottom - 2, horsFenetre: r.bottom > innerHeight + 1 || r.top < -1, horsFeuille: r.top < fr.top - 1 || r.bottom > fr.bottom + 1, couvert: !atteint }; }"""
        def parcours(s, nom, maxi=70):
            p = s.page; p.wait_for_timeout(450); pb = []; vus = []
            premier = p.evaluate("(document.activeElement.id || document.activeElement.textContent.trim().slice(0, 20))")
            for k in range(maxi):
                p.keyboard.press('Tab'); p.wait_for_timeout(60); x = p.evaluate(VU)
                if x is None: break
                if x['q'] in vus and len(vus) > 2 and x['q'] == vus[0]: break
                vus.append(x['q'])
                if x['sousPied'] or x['horsFenetre'] or x['horsFeuille'] or x['couvert']: pb.append(f"{x['q']} ({x['haut']}…{x['bas']}{' sous le bouton collé' if x['sousPied'] else ''}{' hors de la fenêtre' if x['horsFenetre'] else ''}{' hors de la feuille' if x['horsFeuille'] else ''}{' recouvert' if x['couvert'] else ''})")
            return pb, vus
        for (w, h) in [(390, 844), (320, 568)]:
            s = S(pw, w=w, h=h); p = s.ouvrir()   # écran tactile, clavier branché : les feuilles s'ouvrent à la touche Entrée, le parcours se fait à la touche Tab
            p.focus('#btn-programme-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#prog-nom'); pb, vus = parcours(s, 'Nouveau programme')
            note(L, f'C2-D6 {w} × {h}, « Nouveau programme » au clavier : chacun des {len(vus)} champs et boutons atteints par Tab est visible, au-dessus du bouton collé', not pb and len(vus) >= 16, f'en défaut : {pb}')
            # avec six étapes
            for k in range(4): p.focus('.feuille [data-action="ajouter"]'); p.keyboard.press('Enter'); p.wait_for_timeout(80)
            p.focus('#prog-nom'); pb, vus = parcours(s, 'programme de six étapes')
            note(L, f'C2-D6 {w} × {h}, même feuille avec six étapes : {len(vus)} champs et boutons, tous visibles', not pb and len(vus) >= 40, f'en défaut : {pb}')
            p.keyboard.press('Escape'); s.sans_voile()
            # les autres feuilles longues
            autres = {}
            p.focus('#btn-sons'); p.keyboard.press('Enter'); p.wait_for_selector('#son-fichier')
            for k in range(6): p.set_input_files('.voile #son-fichier', TMP + 'sons/sifflet.wav'); p.wait_for_timeout(450)
            p.focus('.voile #son-chargez'); autres['Sons, 6 sons importés'] = parcours(s, 'Sons'); p.keyboard.press('Escape'); s.sans_voile()
            p.focus('[data-epreuve="830"]'); p.keyboard.press('Enter'); p.wait_for_selector('.feuille [data-action="demarrer"]'); autres['Épreuve 830'] = parcours(s, 'Épreuve'); p.keyboard.press('Escape'); s.sans_voile()
            s.aller('#/materiel', '#btn-arme-ajouter')
            p.focus('#btn-arme-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#fiche-arme-nom'); autres['Nouvelle arme'] = parcours(s, 'arme'); p.keyboard.press('Escape'); s.sans_voile()
            p.focus('#btn-lot-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#lot-nom'); autres['Nouveau lot'] = parcours(s, 'lot'); p.keyboard.press('Escape'); s.sans_voile()
            p.focus('#btn-seance-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#seance-date'); autres['Nouvelle séance'] = parcours(s, 'séance'); p.keyboard.press('Escape'); s.sans_voile()
            s.aller('#/minuteur', '#liste-epreuves'); s.demarrer_epreuve('830'); s.finir(tombes=[0]); s.ecoute(); p.wait_for_timeout(450); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); s.sans_voile()   # « Garder » n'obéit pas dans le tiers de seconde qui suit l'affichage du résultat : j'attends, comme un tireur
            p.focus('[data-match]'); p.keyboard.press('Enter'); p.wait_for_selector('#fiche-match-total'); autres['Fiche d\'un match 830'] = parcours(s, 'match'); p.keyboard.press('Escape'); s.sans_voile()
            mauvais = {k: v[0] for k, v in autres.items() if v[0]}
            note(L, f'C2-D6 {w} × {h}, autres feuilles longues au clavier (Sons avec 6 sons, épreuve, arme, lot, séance, fiche d\'un match) : chaque champ atteint par Tab est visible', not mauvais, f"champs parcourus : { {k: len(v[1]) for k, v in autres.items()} } ; en défaut : {mauvais}")
            note(L, f'C2-D6 {w} × {h} : console', not s.logs, s.logs[:3])
            s.fermer()

        # ---------- C2-D7 ----------
        VUE = """() => { const r = (id) => { const e = document.getElementById(id).getBoundingClientRect(); return [Math.round(e.top), Math.round(e.bottom)]; }; return { defilement: Math.round(scrollY), fenetre: innerHeight, mot: r('min-mot'), temps: r('min-temps'), ok: r('min-mot')[0] >= 0 && r('min-temps')[1] <= innerHeight && r('min-temps')[0] >= 0 }; }"""
        for (w, h, gros) in [(320, 568, True), (390, 844, True), (320, 568, False)]:
            nom = f"{w} × {h}{', texte à 200 %' if gros else ''}"
            s = S(pw, w=w, h=h); p = s.ouvrir()
            if gros: p.add_style_tag(content=GROS); p.wait_for_timeout(80)
            p.tap('[data-epreuve="821"]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); avant = p.evaluate('Math.round(scrollY)')
            p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); p.wait_for_timeout(450); v0 = p.evaluate(VUE)
            if gros and w == 320: s.cap('c3-D7-plein-ecran-320-200')
            p.tap('#btn-min-passer'); p.wait_for_timeout(450); v1 = p.evaluate(VUE)
            note(L, f'C2-D7 {nom}, liste défilée de {avant} px, « Démarrer l\'épreuve » : le mot et le temps sont dans l\'écran au départ', v0['ok'] and v0['defilement'] == 0, f'au départ : {v0} ; après « Passer » : {v1}')
            # programme libre, plus bas dans la liste, et reprise d'un match
            p.wait_for_timeout(420); p.tap('#btn-min-arreter'); p.wait_for_timeout(450); p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves'); s.sans_voile()
            p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Bas de liste'); p.tap('.feuille [data-action="garder"]'); s.sans_voile()
            if gros: p.add_style_tag(content=GROS)
            p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); avant2 = p.evaluate('Math.round(scrollY)'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(450); v2 = p.evaluate(VUE)
            note(L, f'C2-D7 {nom}, programme libre démarré depuis la liste défilée de {avant2} px : le mot et le temps sont dans l\'écran', v2['ok'] and v2['defilement'] == 0, f'{v2}')
            s.fermer()

    if veux('c'):
        # ---------- C2-D8 ----------
        res = {'arme': [], 'lot': [], 'seance': []}
        for essai in range(5):
            s = S(pw); p = s.ouvrir('#/materiel'); p.wait_for_selector('#btn-arme-ajouter')
            def remplir(quoi):
                if quoi == 'arme': p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); p.fill('#fiche-arme-nom', 'Ma carabine'); p.select_option('#fiche-arme-clic', '0.25|moa'); p.fill('#fiche-arme-distance', '25')
                if quoi == 'lot': p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom'); p.fill('#lot-nom', 'Mon lot'); p.fill('#lot-stock', '50')
                if quoi == 'seance': p.tap('#btn-seance-ajouter'); p.wait_for_selector('#seance-date'); p.fill('#seance-date', '2026-12-01')
                p.eval_on_selector('.feuille [data-action="garder"]', 'e => e.scrollIntoView({block: "center"})'); s.ecoute(); p.wait_for_timeout(80)
            for quoi, magasin in (('arme', 'armes'), ('lot', 'munitions'), ('seance', 'carnet_tirs')):
                remplir(quoi); c = centre(p, '.feuille [data-action="garder"]')
                if essai < 3:
                    t0 = time.time(); p.touchscreen.tap(*c); p.touchscreen.tap(*c); dt = (time.time() - t0) * 1000
                    if essai == 2: p.wait_for_timeout(100); p.touchscreen.tap(*c)
                else:   # deux envois du formulaire dans le même instant, sans passer par le doigt
                    dt = 0; p.evaluate("(() => { const f = document.querySelector('.voile form'); f.requestSubmit(); f.requestSubmit(); })()")
                p.wait_for_timeout(700)
                if s.feuille_ouverte(): p.keyboard.press('Escape')
                s.sans_voile(); res[quoi].append((len(s.bd()['magasins'][magasin]), round(dt)))
            s.fermer()
        ok = all(n == 1 for v in res.values() for n, _ in v)
        note(L, 'C2-D8 « Enregistrer » une arme, un lot, une séance : deux touchers collés (2 essais), trois touchers (1 essai), deux envois du formulaire dans le même instant (2 essais) : une seule fiche à chaque fois', ok, f'(fiches créées, écart mesuré en ms) : {res}')
        # même chose pour le programme libre et la fiche d'un match
        s = S(pw); p = s.ouvrir(); p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Deux envois'); p.evaluate("(() => { const f = document.querySelector('.voile form'); f.requestSubmit(); f.requestSubmit(); })()"); p.wait_for_timeout(600); s.sans_voile()
        n = len(s.bd()['magasins']['minuteur_programmes'])
        note(L, 'C2-D8 (voisin) programme libre, deux envois du formulaire dans le même instant : un seul programme', n == 1, n)
        s.fermer()

        # ---------- À vérifier (1) : un « tirez » découvert en retard ----------
        def veille(nom, cond, avant_ms, saut_ms, att_mot, att_son, att_note, ident='821'):
            s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident); s.jusqua(cond)
            if avant_ms: s.avancer(avant_ms)
            m0 = s.m(); n0 = len(s.sons()); a0 = len(s.audio())
            p.evaluate(CACHER, 'hidden'); p.clock.fast_forward(saut_ms); p.evaluate(CACHER, 'visible'); p.wait_for_timeout(300)
            m1 = s.m(); j = s.sons()[n0:]; a = s.audio()[a0:]; det = s.texte('#min-detail'); vert = 'permis' in p.get_attribute('#minuteur-cours', 'class')
            sonne = any(x['ok'] and x['son'] == 'bip-long' for x in j) and any(round(x.get('hz', 0)) == 880 for x in a)
            ok = m1['mot'] == att_mot and (('veille' in det) == att_note) and (att_son is None or sonne == att_son) and (not vert or sonne or m0['mot'] == 'TIREZ')
            note(L, f'à vérifier 1 : {nom}', ok, f"avant : {m0['mot']} ({round(m0['reste_ms'] / 1000, 1)} s restantes), {m0['coups']} coups ; au réveil : {m1['mot']}, reste {None if m1['reste_ms'] is None else round(m1['reste_ms'] / 1000, 1)} s, {m1['coups']} coups, écran {'vert' if vert else 'rouge'}, « tirez » sonné : {sonne} ; « {det[:60]} »")
            s.sans_voile() if False else None
            return s
        C5 = lambda m: m['mot'] == 'CHARGEZ' and m['i'] == 5
        veille('réveil 0,5 s après « tirez » : « tirez » montré, et il sonne', C5, 2000, 65500, 'TIREZ', True, False).fermer()
        veille('réveil 0,9 s après « tirez » : « tirez » montré, et il sonne', C5, 2000, 65900, 'TIREZ', True, False).fermer()
        veille('réveil 1,1 s après « tirez » : retour au chargement (écran rouge), pas de « tirez » muet', C5, 2000, 66100, 'CHARGEZ', False, True).fermer()
        veille('réveil 1,5 s après « tirez » : retour au chargement', C5, 2000, 66500, 'CHARGEZ', False, True).fermer()
        veille('réveil 2,9 s après « tirez » : retour au chargement', C5, 2000, 67900, 'CHARGEZ', False, True).fermer()
        veille('830, essais (pas d\'« attention ») : réveil 1,5 s après « tirez » : retour au chargement', lambda m: m['mot'] == 'CHARGEZ' and m['i'] == 1, 2000, 59500, 'CHARGEZ', False, True, ident='830').fermer()
        veille('veille de 10 s commencée en plein « tirez » (il avait sonné) : toujours « tirez », à l\'heure', lambda m: m['mot'] == 'TIREZ' and m['i'] == 7, 5000, 10000, 'TIREZ', None, False).fermer()
        x = veille('veille pendant « tirez » jusqu\'après sa fin : « stop », 20 coups comptés', lambda m: m['mot'] == 'TIREZ' and m['i'] == 7, 5000, 600000, 'STOP', None, False); m = x.m()
        note(L, 'à vérifier 1 : après ce « stop », l\'écran écoute de nouveau et les gongs se notent', m['coups'] == 20 and (x.page.wait_for_timeout(500) or True) and not x.sourd(), f"{m['coups']} coups, voile sourd : {x.sourd()}"); x.fermer()
        # programme libre : pas de retour en arrière (constat)
        s = S(pw); p = s.ouvrir(); p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Libre veille'); p.tap('.feuille [data-action="garder"]'); s.sans_voile()
        p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); s.avancer(2000)
        n0 = len(s.audio()); p.evaluate(CACHER, 'hidden'); p.clock.fast_forward(6000); p.evaluate(CACHER, 'visible'); p.wait_for_timeout(300); m = s.m()
        note(L, 'à vérifier 1 : programme libre, réveil 3 s après le début d\'une étape « tir permis » : écran vert sans son (la règle ne vaut que pour les épreuves)', 'constat', f"étape {m['mot']}, vert : {'permis' in p.get_attribute('#minuteur-cours', 'class')}, sons joués au réveil : {len(s.audio()) - n0}")
        s.fermer()

        # ---------- À vérifier (5) et (6) ----------
        s = S(pw); s.page.add_init_script("Object.defineProperty(window, 'indexedDB', { get() { return undefined; }, configurable: true });")
        p = s.ouvrir('#/cible'); p.wait_for_selector('[data-cible="c50"]'); p.tap('[data-cible="c50"]'); p.wait_for_selector('#btn-essai')
        av = {}
        for route, sel in (('#/progression', 'main'), ('#/photo', 'main'), ('#/tir', '#btn-essai'), ('#/materiel', '#btn-arme-ajouter'), ('#/minuteur', '#liste-epreuves')):
            s.aller(route, sel); p.wait_for_timeout(150); av[route] = s.texte('#sans-stockage')
        note(L, 'à vérifier 5 : sans stockage, Progression prévient (comme Tir, Matériel et Minuteur)', all(av[r] for r in ('#/progression', '#/tir', '#/materiel', '#/minuteur')), f"progression : {av['#/progression']}")
        note(L, 'à vérifier 5 : sans stockage, l\'écran « Analyser une photo »', 'constat', f"photo : {av['#/photo']}")
        s.fermer()
        s = S(pw); p = s.ouvrir(); D6 = {}
        for v in ['1.30', '1,30', '1h30', '2h', '1 h 30', '1:30', '1m30', '1min30', '90', '0:45', '60:00', '1.5', '2,5']:
            s.sans_voile(); p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Durée ' + str(len(D6))); p.focus('#ph-duree-0'); p.keyboard.press('Control+a'); p.keyboard.type(v)
            p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(450)
            if s.feuille_ouverte(): D6[v] = (None, s.texte('#ph-duree-0-erreur')); p.tap('.feuille [data-action="fermer"]')
            else: D6[v] = ([x for x in s.bd()['magasins']['minuteur_programmes'] if x['nom'] == 'Durée ' + str(len(D6))][0]['phases'][0]['duree_s'], None)
        note(L, 'à vérifier 6 : « 1.30 », « 1,30 », « 1.5 », « 2,5 » refusés avec un message', all(D6[v][0] is None and D6[v][1] for v in ('1.30', '1,30', '1.5', '2,5')), f"{D6['1.30']}")
        note(L, 'à vérifier 6 : « 1h30 », « 2h », « 1 h 30 » refusés avec une consigne qui parle des heures', all(D6[v][0] is None and D6[v][1] and 'heure' in D6[v][1] and 'Pas d\'heures' in D6[v][1] for v in ('1h30', '2h', '1 h 30')), f"{D6['1h30'][1]}")
        note(L, 'à vérifier 6 : « 1:30 », « 1m30 », « 1min30 », « 90 » valent toujours 90 s ; « 0:45 » 45 s ; « 60:00 » une heure', [D6[v][0] for v in ('1:30', '1m30', '1min30', '90', '0:45', '60:00')] == [90, 90, 90, 90, 45, 3600], {k: v[0] for k, v in D6.items()})
        s.fermer()
sauver(f'c3-lot2-{PARTIE}-resultats.json')
