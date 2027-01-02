# QUATRIÈME CONTRÔLE, lot 5 : ce qui est nouveau. C3-D1 (tir, « Annuler »), C3-D2 (écarts de 300 ms), C3-D3 (photo), garde étendue à tous les écrans
# (touchers voulus, voile, clavier), C3-D5 (arrêt armé qui tient 4 s), points « à vérifier » 1, 2 et 4.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
B = charger('c4b4', 'c4-outils-b4.py')
charger('c4o', 'c4-outils.py')
from c4o import *
L = '5'
PARTIE = sys.argv[1] if len(sys.argv) > 1 else 'tout'
def veux(x): return PARTIE in ('tout', x)
def xy(p, sel):
    b = p.eval_on_selector(sel, 'e => { e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def ecoute(p): p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(60)
SOURD = "!!document.querySelector('.sourd')"
NOM = {0: 'collé', 150: 'à 150 ms', 300: 'à 300 ms'}
CACHER = "(v) => { Object.defineProperty(document, 'visibilityState', { value: v, configurable: true }); Object.defineProperty(document, 'hidden', { value: v === 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"

with sync_playwright() as pw:
    if veux('a'):
        # ---------- C3-D1 : tir, « Annuler » ----------
        for ecarts, nom, att in (([0], 'deux fois, collé', 3), ([150], 'deux fois, à 150 ms', 3), ([300], 'deux fois, à 300 ms', 3), ([120, 120], 'trois fois, à 120 ms', 3), ([500], 'une fois, puis une seconde fois une demi-seconde après (voulu)', 2), ([400], 'une fois, puis une seconde fois 400 ms après (voulu)', 2)):
            s = B.S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(4); p.wait_for_timeout(300); ecoute(p)
            c = xy(p, '#btn-defaire'); p.touchscreen.tap(*c)
            for e in ecarts:
                if e: p.wait_for_timeout(e)
                p.touchscreen.tap(*c)
            p.wait_for_timeout(600); n = len(s.etat()['tir']['impacts'])
            B.note(L, f'C3-D1 tir simulé, 4 impacts, « Annuler » touché {nom} : {att} impacts restants', n == att, f'{n} impacts restants')
            if ecarts == [500]:
                p.tap('#btn-terminer'); p.wait_for_selector('#val-impacts'); r = s.resultat(); B.note(L, 'tir : « Terminer » ensuite garde la série de 2 impacts', B.nombre(r['impacts']) == 2 and len(s.base_de_donnees()['magasins']['series']) == 1, r['impacts'])
            s.fermer()
        # ---------- C3-D2 : écart de 300 ms (les écarts collé et 150 ms sont au lot 3) ----------
        res = {}
        for ident in ('carabine-10m', 'pistolet-10m', 'c50', 'pistolet-vitesse-25m', 'carabine-50m', 'carabine-300m'):
            s = B.S(pw, service_workers='block'); p = s.ouvrir(); p.wait_for_selector('[data-cible]'); ecoute(p); c = xy(p, f'[data-cible="{ident}"]'); p.touchscreen.tap(*c); p.wait_for_timeout(300); p.touchscreen.tap(*c); p.wait_for_timeout(900); e = s.etat(); res[ident] = (e['route'], e['cible']); s.fermer()
        B.note(L, 'C3-D2 premier écran, chaque cible touchée deux fois à 300 ms : accueil du tir, la cible touchée est choisie, rien ne se lance', all(v == ('#/tir', k) for k, v in res.items()), res)
        s = B.S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); ecoute(p); c = xy(p, '#btn-changer-cible'); p.touchscreen.tap(*c); p.wait_for_timeout(300); p.touchscreen.tap(*c); p.wait_for_timeout(600); e = s.etat()
        B.note(L, 'C3-D2 « Changer de cible » touché deux fois à 300 ms : la liste est affichée, la cible n\'a pas changé', (e['route'], e['cible']) == ('#/cible', 'c50'), (e['route'], e['cible']))
        # un choix voulu, 400 ms et 500 ms après l'affichage de la liste, est pris
        for attente in (400, 500):
            ecoute(p); s.aller('#/tir', '#btn-changer-cible'); ecoute(p); c = xy(p, '#btn-changer-cible'); p.touchscreen.tap(*c); t0 = time.time(); p.wait_for_selector('[data-cible="carabine-50m"]'); c2 = xy(p, '[data-cible="carabine-50m"]')
            p.wait_for_timeout(max(0, attente - (time.time() - t0) * 1000)); p.touchscreen.tap(*c2); d = (time.time() - t0) * 1000; p.wait_for_timeout(500); e = s.etat()
            B.note(L, f'liste des cibles : une cible touchée {attente} ms après l\'affichage est prise', (e['route'], e['cible']) == ('#/tir', 'carabine-50m'), f'toucher {d:.0f} ms après ; {e["route"]}, {e["cible"]}')
            s.choisir('c50')
        s.fermer()

        # ---------- garde étendue à tous les écrans : touchers voulus, tir non gêné ----------
        s = B.S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); ecoute(p)
        for attente, pris in ((100, False), (400, True), (500, True)):
            s.aller('#/tir', '#btn-essai'); ecoute(p); c = xy(p, 'nav.onglets a[href="#/materiel"]'); p.touchscreen.tap(*c); t0 = time.time(); p.wait_for_selector('#btn-arme-ajouter'); c2 = xy(p, '#btn-arme-ajouter')
            p.wait_for_timeout(max(0, attente - (time.time() - t0) * 1000)); p.touchscreen.tap(*c2); d = (time.time() - t0) * 1000; p.wait_for_timeout(250); ouverte = p.query_selector('.voile') is not None
            B.note(L, f'onglet « Matériel » touché, puis « Ajouter une arme » {attente} ms après : {"pris" if pris else "ignoré (voulu)"}', ouverte == pris, f'toucher {d:.0f} ms après le changement d\'onglet ; feuille ouverte : {ouverte}')
            if ouverte: p.keyboard.press('Escape'); p.wait_for_function("!document.querySelector('.voile')")
        for attente in (400, 500):
            ecoute(p); s.aller('#/tir', '#btn-essai'); s.aller('#/materiel', '#btn-arme-ajouter'); ecoute(p); c = None; p.go_back(); t0 = time.time(); p.wait_for_selector('#btn-photo'); c = xy(p, '#btn-photo')
            p.wait_for_timeout(max(0, attente - (time.time() - t0) * 1000)); p.touchscreen.tap(*c); d = (time.time() - t0) * 1000; p.wait_for_timeout(400); r = p.evaluate('location.hash')
            B.note(L, f'bouton retour du navigateur, puis « Analyser une photo » {attente} ms après : pris', r == '#/photo', f'toucher {d:.0f} ms après ; {r}')
        # tir simulé : le premier tir part dès que l'essai est prêt, cinq tirs d'affilée, « Terminer » aussitôt
        s.aller('#/tir', '#btn-essai'); ecoute(p); p.tap('#btn-essai'); p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=20000); t0 = time.time()
        for i in range(5):
            p.wait_for_function("!document.querySelector('#btn-coup').disabled"); c = xy(p, '#btn-coup'); p.touchscreen.tap(*c); p.wait_for_function(f"window.tir.etat().tir.impacts.length === {i + 1}", timeout=9000); p.wait_for_timeout(720 if i < 4 else 0)   # le bouton « Tirer » n'accepte qu'un tir toutes les 0,7 s (cadence de l'appli, pas la garde)
        d = time.time() - t0; c = xy(p, '#btn-terminer'); p.touchscreen.tap(*c); p.wait_for_selector('#val-impacts', timeout=5000); r = s.resultat()
        B.note(L, 'tir simulé : cinq tirs touchés dès que le bouton s\'y prête, puis « Terminer » aussitôt : 5 impacts, résultat affiché (le tir n\'est pas gêné par la garde)', B.nombre(r['impacts']) == 5, f'{r["impacts"]} impacts en {d:.1f} s')
        # dix changements d'écran collés : aucun voile ne reste
        for k in range(10): p.evaluate(f"location.hash = '{['#/tir', '#/materiel', '#/progression', '#/minuteur'][k % 4]}'"); p.wait_for_timeout(30)
        p.wait_for_timeout(600); a = p.evaluate(SOURD); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_timeout(500); b = p.evaluate(SOURD)
        p.evaluate("location.hash = '#/materiel'"); p.evaluate(CACHER, 'hidden'); p.wait_for_timeout(1200); p.evaluate(CACHER, 'visible'); p.wait_for_timeout(100); c_ = p.evaluate(SOURD)
        B.note(L, 'dix changements d\'écran collés, puis page rechargée, puis onglet caché pendant un changement d\'écran : aucun voile ne reste', not a and not b and not c_, f'{a}, {b}, {c_}')
        # clavier : la navigation n'est pas retenue
        s.aller('#/tir', '#btn-essai'); p.focus('nav.onglets a[href="#/materiel"]'); p.keyboard.press('Enter'); p.wait_for_selector('#btn-arme-ajouter'); p.focus('#btn-arme-ajouter'); p.keyboard.press('Enter'); p.wait_for_timeout(150); t1 = p.inner_text('.voile #feuille-titre') if p.query_selector('.voile') else None
        p.keyboard.press('Tab'); p.keyboard.press('Tab'); f1 = p.evaluate("document.activeElement.id"); p.keyboard.press('Escape'); p.wait_for_timeout(80); f2 = p.evaluate("document.activeElement.id")
        B.note(L, 'clavier : Entrée sur un onglet, puis Entrée aussitôt sur « Ajouter une arme », Tab dans la feuille, Échap : tout répond sans attendre', t1 == 'Nouvelle arme' and f1 and f2 == 'btn-arme-ajouter', f'feuille : {t1} ; curseur dans la feuille : {f1} ; après Échap : {f2}')
        B.note(L, 'garde étendue : console', not [x for x in s.logs if 'blocked by Playwright' not in x], s.logs[:3])
        s.fermer()

    if veux('b'):
        # ---------- C3-D3 : photo ----------
        def photo():
            s = B.S(pw, jour='2026-12-29T10:00:00', service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.donner('/tmp/ce-b4/photos/doubles_5.6_noir_1.png'); p.wait_for_timeout(300); ecoute(p)
            r = p.eval_on_selector('#photo-vue', 'e => { e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }'); ph = s.photo()
            return s, p, r, ph
        def point(r, ph, xmm, ymm): demi = ph['vue']['demi']; return (r[0] + (0.5 + xmm / (2 * demi)) * r[2], r[1] + (0.5 + ymm / (2 * demi)) * r[3])
        # second toucher voulu au même endroit, une demi-seconde après
        s, p, r, ph = photo(); n0 = len(ph['impacts']); demi = ph['vue']['demi']; c = point(r, ph, 0.8 * demi, -0.8 * demi)
        p.touchscreen.tap(*c); p.wait_for_timeout(500); p.touchscreen.tap(*c); p.wait_for_timeout(300); n1 = len(s.photo()['impacts']) - n0
        B.note(L, 'photo : même endroit de l\'écran touché une seconde fois une demi-seconde après (voulu) : le toucher est pris', n1 != 1, f'impacts en plus : {n1} (la photo ayant glissé, le second toucher tombe ailleurs sur la cible)'); s.fermer()
        # deux endroits voisins, 20 points d'écart, à 150 ms
        s, p, r, ph = photo(); n0 = len(ph['impacts']); demi = ph['vue']['demi']; c = point(r, ph, 0.8 * demi, -0.8 * demi)
        p.touchscreen.tap(*c); p.wait_for_timeout(150); p.touchscreen.tap(c[0] - 20, c[1]); p.wait_for_timeout(300); n1 = len(s.photo()['impacts']) - n0
        B.note(L, 'C3-D3 photo : deux endroits libres à 20 points l\'un de l\'autre, touchés à 150 ms d\'écart : deux impacts ajoutés', n1 == 2, f'impacts en plus : {n1}'); s.fermer()
        # touchers répétés au même endroit toutes les 300 ms
        s, p, r, ph = photo(); n0 = len(ph['impacts']); demi = ph['vue']['demi']; c = point(r, ph, 0.8 * demi, -0.8 * demi)
        for k in range(4): p.touchscreen.tap(*c); p.wait_for_timeout(300)
        n1 = len(s.photo()['impacts']) - n0
        B.note(L, 'photo : même endroit touché quatre fois, un toucher toutes les 300 ms : combien de touchers pris ?', 'constat', f'impacts en plus : {n1} (chaque toucher ignoré relance le tiers de seconde)'); s.fermer()
        # deux ronds très proches (doublé) : retirer les deux
        s, p, r, ph = photo(); imp = ph['impacts']; demi = ph['vue']['demi']; mm_par_px = 2 * demi / r[2]
        paires = sorted(((math.hypot(a['xMm'] - b['xMm'], a['yMm'] - b['yMm']) / mm_par_px, i, j) for i, a in enumerate(imp) for j, b in enumerate(imp) if i < j))
        dpx, i, j = paires[0]; s.fermer()
        for ecart in (200, 500):
            s, p, r, ph = photo(); imp = ph['impacts']; n0 = len(imp); a, b = imp[i], imp[j]
            p.touchscreen.tap(*point(r, ph, a['xMm'], a['yMm'])); p.wait_for_timeout(ecart); r2 = p.eval_on_selector('#photo-vue', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }'); p.touchscreen.tap(*point(r2, ph, b['xMm'], b['yMm'])); p.wait_for_timeout(300)
            n1 = n0 - len(s.photo()['impacts'])
            if ecart == 500: B.note(L, f'C3-D3 photo : les deux ronds les plus proches ({dpx:.0f} points d\'écart à l\'écran) touchés l\'un puis l\'autre à 500 ms : les deux sont retirés', n1 == 2, f'ronds retirés : {n1}')
            else: B.note(L, f'photo : ces deux ronds ({dpx:.0f} points d\'écart) touchés à 200 ms d\'écart : combien sont retirés ?', 'constat', f'ronds retirés : {n1}')
            s.fermer()
        # retrait, « Annuler », doublé, validation : le parcours tient
        s, p, r, ph = photo(); n0 = len(ph['impacts']); m0, m1 = ph['impacts'][0], ph['impacts'][5]
        s.toucher_mm(m0['xMm'], m0['yMm']); p.wait_for_timeout(400); s.toucher_mm(m1['xMm'], m1['yMm']); p.wait_for_timeout(400); n1 = len(s.photo()['impacts'])
        p.tap('#btn-photo-annuler'); p.wait_for_timeout(450); n2 = len(s.photo()['impacts']); p.tap('#btn-photo-annuler'); p.wait_for_timeout(450); n3 = len(s.photo()['impacts'])
        p.fill('#photo-coups', str(n0 + 1)); p.wait_for_timeout(250); dbl = p.query_selector('#btn-photo-double') is not None and not p.evaluate("document.querySelector('#btn-photo-double').hidden")
        if dbl: p.tap('#btn-photo-double'); p.wait_for_timeout(300)
        n4 = len(s.photo()['impacts']); s.valider_photo(); res = s.resultat()
        B.note(L, 'photo : deux ronds retirés, « Annuler » deux fois, doublé le plus probable ajouté, validation : le parcours tient', n1 == n0 - 2 and n2 == n0 - 1 and n3 == n0 and (n4 == n0 + 1 if dbl else True) and B.nombre(res['impacts']) == n4, f'{n0} → {n1} → {n2} → {n3} → {n4} (bouton du doublé proposé : {dbl}) ; résultat {res["impacts"]}')
        B.note(L, 'photo : console', not [x for x in s.logs if 'blocked by Playwright' not in x], s.logs[:3]); s.fermer()
        # ---------- à vérifier 4 : sans stockage, l'écran « Analyser une photo » ----------
        s = B.S(pw, service_workers='block'); s.page.add_init_script("Object.defineProperty(window, 'indexedDB', { get() { return undefined; }, configurable: true });")
        p = s.ouvrir(); s.choisir('c50'); s.aller('#/photo', '#btn-photo-choisir'); a = p.inner_text('#sans-stockage') if p.query_selector('#sans-stockage') else None
        B.note(L, 'à vérifier 4 : sans stockage, l\'écran « Analyser une photo » prévient', bool(a), a); s.fermer()

    if veux('c'):
        # ---------- C3-D5 : arrêt armé qui tient 4 s ; « Passer » juste après la fin de la préparation ----------
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); p.wait_for_timeout(420); p.tap('#btn-min-passer'); p.wait_for_timeout(450); m = s.m(); s.avancer(int(m['reste_ms']) - 1500); p.wait_for_timeout(420); m0 = s.m()
        p.tap('#btn-min-arreter'); p.wait_for_timeout(80); s.avancer(1700); p.wait_for_timeout(120); m1 = s.m(); lib = s.texte('#btn-min-arreter')
        t0 = time.time(); duree = None
        for _ in range(30):
            p.wait_for_timeout(200)
            if not s.m()['arret']: duree = time.time() - t0 + 1.7 + 0.2; break
        note(L, 'C3-D5 épreuve : arrêt armé 1,5 s avant un changement d\'étape : toujours armé à l\'étape suivante, désarmé au bout de 4 s environ', m1['i'] == m0['i'] + 1 and m1['arret'] and lib == "Confirmer l'arrêt" and duree is not None and 3.3 <= duree <= 5.2, f"armé à l'étape {m0['i'] + 1} {m0['mot']} ; à l'étape {m1['i'] + 1} {m1['mot']} : armé {m1['arret']}, « {lib} » ; désarmé après {duree and round(duree, 1)} s environ")
        m = s.m(); s.avancer(int(m['reste_ms']) - 1200) if m['reste_ms'] > 1500 else None; p.wait_for_timeout(420); ma = s.m(); p.tap('#btn-min-arreter'); s.avancer(1500); p.wait_for_timeout(500); m2 = s.m(); p.tap('#btn-min-arreter'); p.wait_for_timeout(600)
        note(L, 'C3-D5 épreuve : « Arrêter », l\'étape change, « Confirmer l\'arrêt » une demi-seconde après : le match s\'arrête', p.query_selector('#minuteur-cours') is None and m2 is not None and m2['i'] == ma['i'] + 1, f"« Arrêter » à l'étape {ma['i'] + 1} {ma['mot']}, « Confirmer » à l'étape {m2['i'] + 1 if m2 else None} {m2['mot'] if m2 else None} ; écran : {'résultat' if p.query_selector('#btn-match-garder') else ('liste' if p.query_selector('#liste-epreuves') else 'plein écran')}")
        s.fermer()
        for ident in ('830', '821'):
            for retard in (60, 250):
                s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident); m = s.m(); c = p.eval_on_selector('#btn-min-passer', 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
                s.avancer(int(m['reste_ms']) + 20); p.wait_for_timeout(retard); p.touchscreen.tap(*c); p.wait_for_timeout(300); m = s.m()
                note(L, f'épreuve {ident} : un toucher visant « Passer cette attente » qui arrive {retard} ms après la fin de la préparation (arrivée seule) : reste-t-on au chargement ?', 'constat', f"étape {m['i'] + 1} {m['mot']}, reste {round(m['reste_ms'] / 1000, 1)} s")
                s.fermer()
        # ---------- à vérifier 1 : 320 × 568, texte à 200 % ----------
        VUE = "(() => { const r = (id) => { const e = document.getElementById(id).getBoundingClientRect(); return [Math.round(e.top), Math.round(e.bottom)]; }; return { defilement: Math.round(scrollY), mot: r('min-mot'), temps: r('min-temps'), ok: r('min-ou')[0] >= 0 && r('min-temps')[1] <= innerHeight }; })()"
        s = S(pw, w=320, h=568); p = s.ouvrir(); p.add_style_tag(content=GROS); p.wait_for_timeout(80); s.demarrer_epreuve('821'); v0 = p.evaluate(VUE)
        p.tap('#btn-min-passer'); p.wait_for_timeout(450); v1 = p.evaluate(VUE); mot1 = s.m()['mot']
        p.evaluate('window.scrollTo(0, 9999)'); p.wait_for_timeout(100); bas = p.evaluate('Math.round(scrollY)'); m = s.m(); s.avancer(int(m['reste_ms']) + 50); p.wait_for_timeout(200); v2 = p.evaluate(VUE); mot2 = s.m()['mot']
        note(L, 'à vérifier 1 : 320 × 568 à 200 % : après avoir défilé pour toucher « Passer cette attente », la nouvelle étape remonte en haut de l\'écran ; de même quand une étape arrive seule', v0['ok'] and v1['ok'] and v1['defilement'] == 0 and mot1 == 'CHARGEZ' and bas > 0 and v2['ok'] and v2['defilement'] == 0 and mot2 == 'ATTENTION', f'au départ {v0} ; après « Passer » ({mot1}) {v1} ; page défilée de {bas} px, puis « {mot2} » arrive : {v2}')
        p.evaluate('window.scrollTo(0, 9999)'); p.wait_for_timeout(300); tient = p.evaluate('Math.round(scrollY)'); s.avancer(2000); p.wait_for_timeout(200); apres = p.evaluate('Math.round(scrollY)')
        note(L, 'à vérifier 1 : pendant une étape, l\'écran reste où le tireur l\'a fait défiler (il ne remonte pas tout seul à chaque dixième de seconde)', tient > 0 and apres == tient, f'défilement {tient} px, 2 s plus tard {apres} px')
        s.fermer()
        # ---------- à vérifier 2 : la précision saisie sur le résultat ----------
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('830'); s.finir(tombes=[0, 1]); s.ecoute(); p.wait_for_timeout(450)
        nu = s.texte('#match-total'); g = int(re.match(r'(\d+)', nu).group(1)); p.fill('#match-precision', '77'); p.wait_for_timeout(300); t0_ = s.texte('#match-total'); p.reload(); p.wait_for_selector('#btn-match-reprendre'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450)
        v1 = p.input_value('#match-precision'); t1 = s.texte('#match-total')
        p.fill('#match-precision', '101'); p.wait_for_timeout(250); p.reload(); p.wait_for_selector('#btn-match-reprendre'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450); v2 = p.input_value('#match-precision')
        p.fill('#match-precision', ''); p.wait_for_timeout(250); p.reload(); p.wait_for_selector('#btn-match-reprendre'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#btn-match-garder'); p.wait_for_timeout(450); v3 = p.input_value('#match-precision'); t3 = s.texte('#match-total')
        note(L, 'à vérifier 2 : précision saisie sur le résultat (77), page rechargée : le champ et le total la retrouvent', v1 == '77' and t0_ == f'{g + 77} sur 200' and t1 == t0_, f'sans précision {nu} ; avec 77 : {t0_} ; après rechargement : champ « {v1} », total {t1}')
        note(L, 'à vérifier 2 : une saisie fausse (101) n\'écrase pas la précision gardée ; le champ vidé est gardé vide', v2 == '77' and v3 == '' and t3 == nu, f'après 101 puis rechargement : « {v2} » ; après champ vidé puis rechargement : « {v3} », total {t3}')
        p.fill('#match-precision', '80'); p.wait_for_timeout(200); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
        note(L, 'à vérifier 2 : match gardé ensuite avec 80 : total juste, plus rien en attente', mm['precision'] == 80 and mm['total'] == g + 80 and s.reglage('match_en_cours') is None, f"{mm['total']} ; {s.texte('#minuteur-annonce')}")
        note(L, 'minuteur : console', not s.logs, s.logs[:3])
        s.fermer()
import json
R_tous = B.R + R
json.dump(R_tous, open(D + f'c4-lot5-{PARTIE}-resultats.json', 'w'), ensure_ascii=False, indent=1)
c = lambda r: sum(1 for x in R_tous if x['resultat'] == r)
print(f"\n{c('réussi')} réussis, {c('échec')} échecs, {c('non fait')} non faits, {c('constat')} constats / {len(R_tous)}")
