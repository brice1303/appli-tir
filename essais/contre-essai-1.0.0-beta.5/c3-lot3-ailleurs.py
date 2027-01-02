# TROISIÈME CONTRÔLE, lot 3 : ce que la garde ne couvre pas, ailleurs que dans le minuteur. Pour chaque geste, je compare ce que donne UN toucher
# à ce que donnent DEUX touchers au même endroit (collés, puis à 150 ms) : si l'état diffère, le second toucher a fait quelque chose.
# Puis ce que la garde pourrait casser : voile resté posé, toucher voulu perdu, écran sourd.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
O = charger('c3b4', 'c3-outils-b4.py')
from c3b4 import *
L = '3'
PARTIE = sys.argv[1] if len(sys.argv) > 1 else 'tout'
def veux(x): return PARTIE in ('tout', x)
def xy(p, sel):
    b = p.eval_on_selector(sel, 'e => { e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }'); return b[0], b[1]
def ecoute(p): p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(60)
ETAT = """() => { const t = window.tir.etat(); const f = document.querySelector('.voile #feuille-titre');
  return { route: location.hash.replace(/#\\/serie\\/.*/, '#/serie/…'), feuille: f ? f.textContent : null, cible: t.cible, impacts_tir: t.tir ? t.tir.impacts.length : null, impacts_photo: t.photo && t.photo.impacts ? t.photo.impacts.length : null,
           coups: document.querySelector('#photo-coups') ? document.querySelector('#photo-coups').value : null, titre: (document.querySelector('h1') || {}).textContent || null, coche: document.querySelector('#seance-controlee') ? document.querySelector('#seance-controlee').checked : null }; }"""
def etat_complet(s):
    p = s.page; e = p.evaluate(ETAT); bd = s.base_de_donnees()['magasins']; e['series'] = len(bd['series']); e['armes'] = len(bd['armes']); return e

def comparer(nom, preparer, sel, attendre=700, apres=None):
    """preparer(s) amène l'écran ; sel : ce qu'on touche. Rend et note la différence entre un toucher et deux."""
    vus = {}
    for ecarts, cle in (([], 'un'), ([0], 'deux collés'), ([150], 'deux à 150 ms')):
        s = S(pw, jour='2026-12-29T10:00:00', service_workers='block'); p = s.page
        try:
            preparer(s); ecoute(p); c = xy(p, sel); p.wait_for_timeout(60)
            p.touchscreen.tap(*c)
            for e in ecarts:
                if e: p.wait_for_timeout(e)
                p.touchscreen.tap(*c)
            p.wait_for_timeout(attendre); vus[cle] = etat_complet(s)
            if apres: vus[cle]['apres'] = apres(s)
            vus[cle]['console'] = [x for x in s.logs if 'blocked by Playwright' not in x][:2]
        except Exception as ex:
            vus[cle] = {'erreur': str(ex)[:160]}
        s.fermer()
    diff = {k: {c: (vus['un'].get(c), v.get(c)) for c in set(vus['un']) | set(v) if vus['un'].get(c) != v.get(c)} for k, v in vus.items() if k != 'un'}
    diff = {k: v for k, v in diff.items() if v}
    note(L, f'{nom} : deux touchers au même endroit donnent le même état qu\'un seul', not diff and 'erreur' not in vus['un'], f"un toucher : {vus['un']} ; différences avec deux : {diff}" if diff else f"un toucher : { {k: v for k, v in vus['un'].items() if v not in (None, [], '')} }")
    return vus

with sync_playwright() as pw:
    def accueil(s, cible='c50'):
        p = s.ouvrir(); s.choisir(cible)
    def avec_arme(s):
        accueil(s); s.arme('Une'); s.page.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')"); s.arme('Deux'); s.page.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')"); s.aller('#/tir', '#btn-essai')
    def essai(n):
        def f(s):
            accueil(s); s.essai_pret(); s.tirer(n); s.page.wait_for_timeout(300)
        return f
    def resultat_simule(s):
        accueil(s); s.serie_simulee(2); s.page.wait_for_timeout(400)
    def photo(s):
        accueil(s); s.donner('/tmp/ce-b4/photos/doubles_5.6_noir_1.png'); s.page.wait_for_timeout(300)
    def resultat_photo(s):
        photo(s); s.valider_photo(); s.page.wait_for_timeout(400)

    if veux('a'):
        # --- choix de la cible, accueil du tir
        for ident in ('carabine-10m', 'pistolet-10m', 'c50', 'pistolet-vitesse-25m', 'carabine-50m', 'carabine-300m'):
            comparer(f'choix de la cible « {ident} » (premier écran)', lambda s: (s.ouvrir(), s.page.wait_for_selector('[data-cible]')), f'[data-cible="{ident}"]')
        comparer('accueil, « Changer de cible »', accueil, '#btn-changer-cible')
        for ident in ('carabine-10m', 'carabine-300m'):
            comparer(f'« Changer de cible », puis « {ident} »', lambda s: (accueil(s), s.page.tap('#btn-changer-cible'), s.page.wait_for_selector('[data-cible]')), f'[data-cible="{ident}"]')
        comparer('accueil, « Essayer sans caméra »', accueil, '#btn-essai', attendre=1500)
        comparer('accueil, « Analyser une photo »', accueil, '#btn-photo')
        comparer('accueil, « Tirer en direct » (sans caméra sur cet appareil)', accueil, '#btn-direct', attendre=1500)
        comparer('accueil, « Changer d\'arme » (deux armes)', avec_arme, '#btn-changer-arme')
        comparer('barre d\'onglets, « Matériel »', accueil, 'nav.onglets a[href="#/materiel"]')
        comparer('barre d\'onglets, « Minuteur »', accueil, 'nav.onglets a[href="#/minuteur"]')
        comparer('barre d\'onglets, « Progression »', resultat_simule, 'nav.onglets a[href="#/progression"]')
    if veux('b'):
        # --- tir en cours (essai sans caméra)
        comparer('tir simulé, « Tirer un coup »', essai(1), '#btn-coup', attendre=2500)
        comparer('tir simulé, « Annuler » le dernier impact (3 impacts)', essai(3), '#btn-defaire', attendre=900)
        comparer('tir simulé, « Terminer » (2 impacts)', essai(2), '#btn-terminer', attendre=1200)
        comparer('tir simulé, « Quitter »', essai(2), '#btn-quitter')
        comparer('tir simulé, « Quitter » puis « Quitter sans garder »', lambda s: (essai(2)(s), s.page.tap('#btn-quitter'), s.page.wait_for_selector('.feuille [data-action="jeter"]')), '.feuille [data-action="jeter"]', attendre=1200)
        comparer('tir simulé, « Quitter » puis « Garder et voir le résultat »', lambda s: (essai(2)(s), s.page.tap('#btn-quitter'), s.page.wait_for_selector('.feuille [data-action="garder"]')), '.feuille [data-action="garder"]', attendre=1200)
        # --- résultat d'une série
        comparer('résultat, « Nouvelle série »', resultat_simule, '#btn-nouvelle', attendre=1500)
        comparer('résultat, « Supprimer »', resultat_simule, '#btn-supprimer')
        comparer('résultat, « Supprimer », puis « Supprimer » dans la feuille', lambda s: (resultat_simule(s), s.page.tap('#btn-supprimer'), s.page.wait_for_selector('.feuille [data-action="supprimer"]')), '.feuille [data-action="supprimer"]', attendre=1000)
        comparer('résultat, « Indiquer mon arme »', resultat_simule, '#btn-arme')
        comparer('progression, une série de la liste', lambda s: (resultat_simule(s), s.aller('#/progression'), s.page.wait_for_selector('[data-serie]')), '[data-serie]', attendre=900)
    if veux('c'):
        # --- photo
        comparer('photo, « Valider »', photo, '#btn-photo-valider', attendre=1200)
        comparer('photo, « Un coup de plus »', photo, '#btn-coups-plus')
        comparer('photo, « Annuler » après deux ronds retirés', lambda s: (photo(s), [s.toucher_mm(m['xMm'], m['yMm']) for m in s.photo()['impacts'][:2]]), '#btn-photo-annuler')
        comparer('photo, « Choisir une autre photo »', photo, '#btn-photo-autre')
        comparer('photo, résultat, « Ce tir date d\'un autre jour ? »', resultat_photo, '#btn-date')
        # toucher sur la photo elle-même : un endroit libre, puis un rond
        for quoi in ('libre', 'rond'):
            vus = {}
            for ecarts, cle in (([], 'un'), ([0], 'deux collés'), ([150], 'deux à 150 ms'), ([400], 'deux à 400 ms')):
                s = S(pw, jour='2026-12-29T10:00:00', service_workers='block'); p = s.page; photo(s); ph = s.photo(); demi = ph['vue']['demi']
                r = p.eval_on_selector('#photo-vue', 'e => { e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }')
                if quoi == 'libre': mm = (0.8 * demi, -0.8 * demi)
                else: m0 = ph['impacts'][0]; mm = (m0['xMm'], m0['yMm'])
                c = (r[0] + (0.5 + mm[0] / (2 * demi)) * r[2], r[1] + (0.5 + mm[1] / (2 * demi)) * r[3]); n0 = len(ph['impacts'])
                p.touchscreen.tap(*c)
                for e in ecarts:
                    if e: p.wait_for_timeout(e)
                    p.touchscreen.tap(*c)
                p.wait_for_timeout(300); vus[cle] = len(s.photo()['impacts']) - n0; s.fermer()
            att = 1 if quoi == 'libre' else -1
            note(L, f"photo, toucher sur {'un endroit libre (un impact à ajouter)' if quoi == 'libre' else 'un rond (un impact à retirer)'} : deux touchers rapprochés font comme un seul", vus['un'] == att and vus['deux collés'] == att and vus['deux à 150 ms'] == att, f'impacts en plus ou en moins : {vus}')
    if veux('d'):
        # --- Matériel
        def materiel(s):
            accueil(s); s.lot('Lot', stock='50'); s.page.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')"); s.arme('Arme'); s.page.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')")
            s.seance('2026-12-01', controlee=True); s.page.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')")
        comparer('Matériel, « Ajouter une arme »', materiel, '#btn-arme-ajouter')
        comparer('Matériel, une arme de la liste', materiel, '[data-arme]')
        comparer('Matériel, un lot de la liste', materiel, '[data-lot]')
        comparer('Matériel, une séance de la liste', materiel, '[data-seance]')
        comparer('Matériel, feuille d\'une séance, case « contrôlée »', lambda s: (materiel(s), s.page.tap('[data-seance]'), s.page.wait_for_selector('#seance-date')), 'label[for="seance-controlee"]')
        comparer('Matériel, feuille d\'une arme, « Annuler »', lambda s: (materiel(s), s.page.tap('[data-arme]'), s.page.wait_for_selector('#fiche-arme-nom')), '.feuille [data-action="fermer"]')
        comparer('Matériel, feuille d\'une arme, « Enregistrer »', lambda s: (materiel(s), s.page.tap('[data-arme]'), s.page.wait_for_selector('#fiche-arme-nom')), '.feuille [data-action="garder"]')

        # ================= ce que la garde pourrait casser =================
        s = S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.materiel()
        SOURD = "!!document.querySelector('.sourd')"
        # feuille ouverte puis fermée très vite
        p.tap('#btn-arme-ajouter'); p.keyboard.press('Escape'); t0 = time.time(); a = p.evaluate(SOURD); p.wait_for_timeout(450); b = p.evaluate(SOURD)
        note(L, 'feuille ouverte puis fermée aussitôt (Échap) : le voile sourd est là, puis parti 450 ms plus tard', a and not b, f'aussitôt : {a} ; 450 ms après : {b}')
        for k in range(12): p.evaluate("document.querySelector('#btn-arme-ajouter').click()"); p.keyboard.press('Escape')
        p.wait_for_timeout(450); b = p.evaluate(SOURD); p.tap('#btn-lot-ajouter', timeout=3000); p.wait_for_selector('#lot-nom'); ok = p.inner_text('.voile #feuille-titre')
        note(L, 'douze ouvertures et fermetures collées : aucun voile ne reste, un toucher ouvre la feuille suivante', not b and ok == 'Nouveau lot de munitions', f'voile restant : {b} ; feuille : {ok}')
        # feuille ouverte : un bouton de la feuille touché 100 ms après l'ouverture est ignoré, 400 ms et 500 ms après il est pris
        for attente, pris in ((100, False), (400, True), (500, True)):
            if p.query_selector('.voile'): p.keyboard.press('Escape')
            p.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')")
            c0 = xy(p, '#btn-lot-ajouter'); p.touchscreen.tap(*c0); t0 = time.time(); p.wait_for_selector('.voile .feuille'); c = xy(p, '.feuille [data-action="fermer"]')
            p.wait_for_timeout(max(0, attente - (time.time() - t0) * 1000)); p.touchscreen.tap(*c); d = (time.time() - t0) * 1000; p.wait_for_timeout(150); fermee = p.query_selector('.voile') is None
            note(L, f'feuille tout juste ouverte, « Annuler » touché {attente} ms après : {"pris" if pris else "ignoré (voulu)"}', fermee == pris, f'toucher {d:.0f} ms après l\'ouverture ; feuille fermée : {fermee}')
        if p.query_selector('.voile'): p.keyboard.press('Escape')
        # rechargement, bouton retour, onglet caché, pendant que le voile est posé
        p.wait_for_function("!document.querySelector('.sourd')"); p.tap('#btn-arme-ajouter'); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); p.wait_for_selector('#btn-arme-ajouter'); a = p.evaluate(SOURD)
        note(L, 'page rechargée pendant que le voile est posé : aucun voile au retour, l\'écran répond', not a and (p.tap('#btn-arme-ajouter', timeout=2000) or True) and p.inner_text('.voile #feuille-titre') == 'Nouvelle arme', f'voile : {a}')
        p.keyboard.press('Escape'); p.wait_for_function("!document.querySelector('.sourd')")
        s.aller('#/tir', '#btn-essai'); s.aller('#/materiel', '#btn-arme-ajouter'); p.tap('#btn-arme-ajouter'); p.wait_for_selector('.voile'); p.go_back(); p.wait_for_timeout(500); a = p.evaluate(SOURD); r = p.evaluate('location.hash'); v = p.query_selector('.voile') is not None
        note(L, 'bouton retour du navigateur, feuille ouverte : la feuille se ferme avec l\'écran, aucun voile ne reste une demi-seconde après', not a and not v and r == '#/tir', f'route {r}, feuille encore là : {v}, voile sourd : {a}')
        s.aller('#/materiel', '#btn-arme-ajouter')
        CACHER = "(v) => { Object.defineProperty(document, 'visibilityState', { value: v, configurable: true }); Object.defineProperty(document, 'hidden', { value: v === 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"
        p.tap('#btn-arme-ajouter'); p.wait_for_selector('.voile'); p.keyboard.press('Escape'); p.evaluate(CACHER, 'hidden'); p.wait_for_timeout(1500); p.evaluate(CACHER, 'visible'); p.wait_for_timeout(100); a = p.evaluate(SOURD)
        note(L, 'onglet caché juste après la fermeture d\'une feuille, revenu 1,5 s plus tard : pas de voile, l\'écran répond', not a and (p.tap('#btn-lot-ajouter', timeout=2000) or True) and p.inner_text('.voile #feuille-titre') == 'Nouveau lot de munitions', f'voile : {a}')
        p.keyboard.press('Escape')
        note(L, 'voile et feuilles : console', not [x for x in s.logs if 'blocked by Playwright' not in x], s.logs[:3])
        s.fermer()
O.sauver(f'c3-lot3-{PARTIE}-resultats.json')
