# Lot C : programmes libres. Création, déroulement mesuré, saisies limites et fausses, 30 étapes, une étape, hasard, copie d'une épreuve.
import sys; sys.path.insert(0, '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5')
from outils import *

L = 'C'
RECOUVERT = []
GEO = """() => { const b = document.querySelector('.feuille [data-action="garder"]'), f = document.querySelector('.feuille'), r = b.getBoundingClientRect(), fr = f.getBoundingClientRect();
  const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { bouton: [Math.round(r.top), Math.round(r.bottom)], feuille: [Math.round(fr.top), Math.round(fr.bottom)], scrollTop: f.scrollTop, scrollHeight: f.scrollHeight, clientHeight: f.clientHeight, sous: el ? el.tagName + '#' + el.id + ' ' + (el.textContent || '').slice(0, 30) : null, vh: innerHeight, voiles: document.querySelectorAll('.voile').length, etapes: document.querySelectorAll('fieldset.etape').length,
    form: [...f.querySelector('form').children].map(c => c.tagName + '#' + c.id + ':' + Math.round(c.getBoundingClientRect().top) + '-' + Math.round(c.getBoundingClientRect().bottom)), nom: document.querySelector('#prog-nom').value.length, largeurNom: document.querySelector('#prog-nom').scrollWidth, largeurFeuille: f.scrollWidth + '/' + f.clientWidth }; }"""


def nouveau(s):
    p = s.page
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom')


def enregistrer(s):
    """Touche Enregistrer. Rend (fermée ?, texte de la première erreur visible)."""
    p = s.page
    try:
        p.tap('.feuille [data-action="garder"]', timeout=3000)
    except Exception as ex:
        # Le toucher n'atteint pas le bouton : je relève la géométrie pour comprendre, puis je continue par un clic direct.
        geo = p.evaluate(GEO); geo['fenetre'] = p.evaluate("({ iw: innerWidth, ih: innerHeight, sw: document.documentElement.scrollWidth, sx: scrollX, sy: scrollY, vv: [visualViewport.scale, visualViewport.offsetLeft, visualViewport.width], larges: [...document.querySelectorAll('body *')].filter(x => x.getBoundingClientRect().width > 400).slice(0, 5).map(x => x.tagName + '#' + x.id + '.' + x.className + ':' + Math.round(x.getBoundingClientRect().width)) })"); RECOUVERT.append(geo); s.cap(f'C_bouton_recouvert_{len(RECOUVERT)}')
        print('TOUCHER EMPÊCHÉ', str(ex).split('intercepts')[0][-160:], geo, flush=True)
        p.evaluate("document.querySelector('.feuille [data-action=\"garder\"]').click()")
    p.wait_for_timeout(180)
    if p.query_selector('.voile') is None: return True, None
    err = p.evaluate("(() => { const e = [...document.querySelectorAll('.feuille .erreur')].find(x => !x.hidden && x.textContent.trim()); return e ? e.textContent.trim() : null; })()")
    return False, err


def programmes(s): return s.bd()['magasins']['minuteur_programmes']


def derouler(s, limite=4000):
    p = s.page
    for _ in range(limite):
        m = s.m()
        if m is None or m['attente'] == 'fin': return m
        s.avancer(int(m['reste_ms']) + 30)
    raise RuntimeError('derouler')


with sync_playwright() as pw:
    nav = pw.chromium.launch(headless=True)
    s = S(pw); p = s.ouvrir()
    vide = s.texte('section[aria-labelledby="titre-programmes"]')
    nouveau(s)
    champs = p.evaluate("({ nom: document.querySelector('#prog-nom').value, depart: document.querySelector('#prog-depart').value, s: document.querySelector('#prog-depart-s').value, tours: document.querySelector('#prog-tours').value, etapes: [...document.querySelectorAll('fieldset.etape')].map((f, i) => [f.querySelector('#ph-nom-' + i).value, f.querySelector('#ph-duree-' + i).value, f.querySelector('#ph-tir-' + i).checked, f.querySelector('#ph-son-' + i).value]) })")
    s.cap('C_nouveau_programme', pleine=True)
    note(L, 'nouveau programme : exemple prêt (20 s de tir, 40 s de repos, 5 tours, départ fixe 5 s)', champs['etapes'] == [['Tir', '20', True, 'bip-long'], ['Repos', '40', False, 'double-bip']] and champs['tours'] == '5' and champs['depart'] == 'fixe' and champs['s'] == '5', f'{champs} | {vide}')
    f, err = enregistrer(s)
    note(L, 'nom vide refusé avec un message', not f and bool(err), err)
    p.fill('#prog-nom', 'Mon premier'); f, err = enregistrer(s)
    lg = programmes(s)
    note(L, 'création à partir de l\'exemple : un nom et Enregistrer suffisent', f and len(lg) == 1 and lg[0]['nom'] == 'Mon premier' and lg[0]['tours'] == 5 and [x['duree_s'] for x in lg[0]['phases']] == [20, 40], f"{s.texte('#minuteur-annonce')} | {s.texte('#liste-programmes')}")
    # Déroulement mesuré
    p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); resume = s.texte('.feuille')
    p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur")
    derouler(s)
    vu = [x for x in s.vu() if x['cl'] in ('permis', 'interdit')]
    att = [('PRÊT', 5, 'interdit')] + [('TIR', 20, 'permis'), ('REPOS', 40, 'interdit')] * 5 + [('TERMINÉ', None, 'interdit')]
    pb = []
    for j, (mot, d, cl) in enumerate(att):
        if j >= len(vu): pb.append('écran manquant'); break
        if vu[j]['mot'] != mot or vu[j]['cl'] != cl: pb.append(f"{j}: {vu[j]['mot']} {vu[j]['cl']}")
        if d and abs((vu[j + 1]['t'] - vu[j]['t']) / 1000 - d) > 0.15: pb.append(f"{j} {mot}: {(vu[j + 1]['t'] - vu[j]['t']) / 1000:.3f} s")
    total = (vu[-1]['t'] - vu[0]['t']) / 1000 if vu else 0
    note(L, 'programme libre déroulé : 12 écrans, 11 durées, vert pendant « Tir » seulement, total 305 s', not pb and len(vu) == 12 and abs(total - 305) < 0.2, f'total {total:.3f} s ; {pb} ; fiche : {resume}')
    audio = s.audio(); journal = s.sons()
    note(L, 'programme libre : un son par étape (journal et audio réel), trois bips à la fin', sum(1 for x in journal if x['ok'] and x['son'] != 'aucun') == 11 and len([x for x in audio if round(x['hz']) == 988]) == 3, f"{len(audio)} oscillateurs ; journal : {[x['son'] for x in journal]}")
    fin = s.texte('#minuteur-cours'); s.cap('C_termine')
    p.tap('#btn-min-recommencer'); p.wait_for_timeout(150); m = s.m()
    note(L, '« Recommencer » repart de la première étape', m and m['i'] == 0 and m['mot'] == 'PRÊT', f'écran de fin : {fin}')
    p.tap('#btn-min-arreter'); p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves')

    # ----- Saisies limites : durée
    def essai_duree(v):
        nouveau(s); p.fill('#prog-nom', 'Essai durée ' + v[:12]); p.fill('#ph-duree-0', v)
        f, err = enregistrer(s)
        r = None
        if f:
            pr = [x for x in programmes(s) if x['nom'].startswith('Essai durée')][0]; r = pr['phases'][0]['duree_s']
            p.evaluate("""async (id) => { const b = await new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => ok(d.result); }); await new Promise((ok) => { const t = b.transaction('minuteur_programmes', 'readwrite'); t.objectStore('minuteur_programmes').delete(id); t.oncomplete = ok; }); b.close(); }""", pr['id'])
            p.reload(); p.wait_for_selector('#liste-epreuves')
        else:
            p.tap('.feuille [data-action="fermer"]'); p.wait_for_timeout(60)
        return r, err
    D = {v: essai_duree(v) for v in ['0', '1', '3600', '3601', '1:60', '1:30', '60:00', '60:01', '1h30', '1.30', '1,30', '1m30', '-5', '', 'abc', '1:5', ' 20 ', '00:30', '9999', '1 min 30', '20s', '1e3', '٢٠', '1:30:00']}
    att = {'0': None, '1': 1, '3600': 3600, '3601': None, '1:60': None, '1:30': 90, '60:00': 3600, '60:01': None, '-5': None, '': None, 'abc': None, ' 20 ': 20, '00:30': 30, '9999': None, '1e3': None, '1:30:00': None}
    faux = {k: D[k] for k in att if D[k][0] != att[k]}
    note(L, 'durées : 0, 3601, « 1:60 », 60:01, vide, lettres, négatif refusés ; 1, 3600, « 1:30 », 60:00 acceptés', not faux, f"écarts : {faux} ; message : {D['0'][1]}")
    note(L, 'durées : autres écritures (lecture de l\'appli)', 'constat', {k: D[k][0] for k in ['1h30', '1.30', '1,30', '1m30', '1:5', '1 min 30', '20s', '٢٠']})
    # ----- tours
    def essai_champ(champ, v, autres=None):
        nouveau(s); p.fill('#prog-nom', 'Essai champ')
        for k, val in (autres or {}).items():
            if k == '#prog-depart': p.select_option(k, val); p.wait_for_timeout(60)
            else: p.fill(k, val)
        p.fill(champ, v); f, err = enregistrer(s)
        if f:
            pr = [x for x in programmes(s) if x['nom'] == 'Essai champ'][0]
            p.evaluate("""async (id) => { const b = await new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => ok(d.result); }); await new Promise((ok) => { const t = b.transaction('minuteur_programmes', 'readwrite'); t.objectStore('minuteur_programmes').delete(id); t.oncomplete = ok; }); b.close(); }""", pr['id'])
            p.reload(); p.wait_for_selector('#liste-epreuves'); return pr, None
        p.tap('.feuille [data-action="fermer"]'); p.wait_for_timeout(60); return None, err
    T = {v: essai_champ('#prog-tours', v) for v in ['0', '1', '50', '51', '', '5.5', '-1', 'dix']}
    ok = all(T[v][0] is None for v in ['0', '51', '', '5.5', '-1', 'dix']) and T['1'][0]['tours'] == 1 and T['50'][0]['tours'] == 50
    note(L, 'tours : 0, 51, vide, 5.5, -1, lettres refusés ; 1 et 50 acceptés', ok, f"message : {T['0'][1]}")
    F = {v: essai_champ('#prog-depart-s', v) for v in ['0', '1', '120', '121', '']}
    ok = all(F[v][0] is None for v in ['0', '121', '']) and F['1'][0]['depart']['s'] == 1 and F['120'][0]['depart']['s'] == 120
    note(L, 'départ fixe : 0, 121, vide refusés ; 1 et 120 acceptés', ok, f"message : {F['0'][1]}")
    H = {}
    for (a, b) in [('3', '3'), ('5', '4'), ('2', '6'), ('1', '121'), ('0', '5'), ('119', '120')]:
        H[(a, b)] = essai_champ('#prog-depart-max', b, {'#prog-depart': 'hasard', '#prog-depart-s': a})
    ok = all(H[k][0] is None for k in [('3', '3'), ('5', '4'), ('1', '121'), ('0', '5')]) and H[('2', '6')][0] and H[('119', '120')][0]
    note(L, 'départ au hasard : plus long égal ou inférieur au plus court refusé, 121 refusé ; 2 à 6 et 119 à 120 acceptés', ok, f"message : {H[('3', '3')][1]} | {H[('0', '5')][1]}")
    s.fermer()

    # ----- Hasard : temps caché, délai dans les bornes, différent d'un départ à l'autre
    s = S(pw); p = s.ouvrir()
    nouveau(s); p.fill('#prog-nom', 'Surprise'); p.select_option('#prog-depart', 'hasard'); p.wait_for_timeout(60); p.fill('#prog-depart-s', '2'); p.fill('#prog-depart-max', '6'); p.fill('#prog-tours', '1'); enregistrer(s)
    tirages = []; fuites = []
    for k in range(8):
        p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur")
        m = s.m(); tirages.append(round(m['etapes'][0][1], 1))
        s.avancer(1000)
        ecran = p.evaluate("document.getElementById('minuteur-cours').innerText + ' | ' + document.title + ' | ' + [...document.querySelectorAll('#minuteur-cours [aria-label], #minuteur-cours [title]')].map(x => x.getAttribute('aria-label') || x.title).join(',')")
        if re.search(r'\d[,:]\d', ecran.split('Ensuite')[0]): fuites.append(ecran)
        if k == 0: s.cap('C_hasard_temps_cache'); premier = ecran
        p.tap('#btn-min-arreter'); p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves')
    note(L, 'départ au hasard : 8 départs, délai entre 2 et 6 s, pas toujours le même, temps restant jamais écrit', all(2 <= t <= 6 for t in tirages) and len(set(tirages)) >= 4 and not fuites, f"délais tirés : {tirages} ; écran : {premier!r}")
    # le son de départ : un délai au hasard mesuré jusqu'au vert
    p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur")
    prevu = s.m()['etapes'][0][1]; derouler(s); vu = [x for x in s.vu() if x['cl'] in ('permis', 'interdit')][-4:]
    note(L, 'départ au hasard : le vert arrive à l\'heure tirée', abs((vu[1]['t'] - vu[0]['t']) / 1000 - prevu) < 0.15 and vu[1]['cl'] == 'permis', f"tiré {prevu} s, vu {(vu[1]['t'] - vu[0]['t']) / 1000:.3f} s")
    p.tap('#btn-min-fermer'); p.wait_for_selector('#liste-epreuves')

    # ----- Noms : longs, émojis, accents, balises
    def essai_nom(v, etape=None):
        nouveau(s); p.fill('#prog-nom', v)
        if etape is not None: p.fill('#ph-nom-0', etape)
        f, err = enregistrer(s)
        if not f: p.tap('.feuille [data-action="fermer"]'); p.wait_for_timeout(60)
        return f, err
    n40, n41 = ('Nom assez long ' * 4)[:40], ('Autre nom long ' * 4)[:41]
    r40 = essai_nom(n40)
    # 41 caractères : le champ coupe à 40 ; je force la valeur pour voir si l'appli vérifie elle aussi
    nouveau(s); p.evaluate("(v) => { const c = document.querySelector('#prog-nom'); c.value = v; }", n41); f41, e41 = enregistrer(s); r41 = (f41, e41)
    if not f41: p.tap('.feuille [data-action="fermer"]'); p.wait_for_timeout(60)
    saisie41 = None
    nouveau(s); p.focus('#prog-nom'); p.keyboard.type('M' * 45, delay=0); saisie41 = len(p.input_value('#prog-nom')); p.tap('.feuille [data-action="fermer"]'); p.wait_for_timeout(60)
    note(L, 'nom de 40 caractères accepté, 41 refusé, le clavier s\'arrête à 40', r40[0] and not r41[0] and saisie41 == 40, f'{r41[1]} ; au clavier : {saisie41} caractères')
    rx = essai_nom('<img src=x onerror="window.__xss=1"><b>gras</b>', '<script>window.__xss=2</script>')
    re_ = essai_nom('Été 🎯 çà et là « œ »', 'Tir 🔫 à l\'épaulé')
    rsp = essai_nom('   ')
    p.wait_for_timeout(200)
    xss = p.evaluate("({ x: window.__xss || null, img: document.querySelectorAll('#liste-programmes img, #liste-programmes b, #liste-programmes script').length })")
    liste = s.texte('#liste-programmes')
    # ouvrir la fiche et lancer le programme aux balises
    cible = p.evaluate("[...document.querySelectorAll('[data-programme]')].find(b => b.textContent.includes('<img')).dataset.programme")
    p.tap(f'[data-programme="{cible}"]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); titre = s.texte('#feuille-titre'); injecte = p.evaluate("document.querySelectorAll('.feuille img, .feuille b, .feuille script').length")
    p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); s.avancer(5200)
    mot = s.texte('#min-mot'); inj2 = p.evaluate("document.querySelectorAll('#minuteur-cours img, #minuteur-cours script, #minuteur-cours b').length"); s.cap('C_balises_en_cours')
    deb = s.deborde()
    p.tap('#btn-min-arreter'); p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves')
    xss2 = p.evaluate("window.__xss || null")
    note(L, 'balises HTML dans les noms : affichées comme du texte, rien d\'exécuté (liste, fiche, plein écran, annonce)', rx[0] and xss['x'] is None and xss['img'] == 0 and injecte == 0 and inj2 == 0 and xss2 is None and '<img' in titre, f'titre de la fiche : {titre} ; mot en plein écran : {mot} ; débordement en largeur : {deb}')
    note(L, 'accents, émojis, guillemets dans les noms : gardés tels quels ; nom fait d\'espaces refusé', re_[0] and 'Été 🎯 çà et là « œ »' in liste and not rsp[0], rsp[1])
    # doublon de nom
    rd = essai_nom('SURPRISE')
    note(L, 'deux programmes du même nom (casse différente) refusés', not rd[0] and 'déjà' in (rd[1] or ''), rd[1])
    s.fermer()

    # ----- 30 étapes, une étape, monter, retirer, modifier, supprimer
    s = S(pw); p = s.ouvrir()
    nouveau(s); p.fill('#prog-nom', 'Trente')
    for k in range(2, 30):
        p.tap('.feuille [data-action="ajouter"]'); p.wait_for_timeout(20)
        p.fill(f'#ph-nom-{k}', f'Étape {k + 1}'); p.fill(f'#ph-duree-{k}', '2')
    plus = p.query_selector('.feuille [data-action="ajouter"]') is not None
    nb = len(p.query_selector_all('fieldset.etape'))
    s.cap('C_trente_etapes')
    f, err = enregistrer(s); pr = programmes(s)
    note(L, '30 étapes : la trentième s\'ajoute, le bouton « Ajouter une étape » disparaît, enregistrement réussi', nb == 30 and not plus and f and len(pr[0]['phases']) == 30, f"{s.texte('#liste-programmes')} ; {err}")
    # étape ajoutée laissée vide : message sur la bonne étape
    p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="modifier"]'); p.tap('.feuille [data-action="modifier"]'); p.wait_for_selector('#prog-nom')
    for k in range(29, 0, -1):
        p.tap(f'.feuille [data-action="retirer:{k}"]'); p.wait_for_timeout(15)
    seul = len(p.query_selector_all('fieldset.etape')); retirer = p.query_selector('.feuille [data-action^="retirer"]') is not None
    p.fill('#prog-nom', 'Une seule'); p.fill('#ph-duree-0', '3'); p.fill('#prog-tours', '1'); p.select_option('#prog-depart', 'aucun'); p.wait_for_timeout(60)
    f, err = enregistrer(s); pr2 = programmes(s)
    note(L, 'modification : 29 étapes retirées, renommé, même fiche (pas de doublon) ; la dernière étape ne peut pas être retirée', f and seul == 1 and not retirer and len(pr2) == 1 and pr2[0]['id'] == pr[0]['id'] and pr2[0]['nom'] == 'Une seule' and len(pr2[0]['phases']) == 1 and pr2[0]['depart']['mode'] == 'aucun', s.texte('#liste-programmes'))
    p.tap('[data-programme]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur")
    n0 = len(s.vu()); m0 = s.m(); derouler(s); vu = [x for x in s.vu() if x['cl'] in ('permis', 'interdit')]
    note(L, 'programme d\'une étape, un tour, départ tout de suite : TIR 3 s puis TERMINÉ', [x['mot'] for x in vu] == ['TIR', 'TERMINÉ'] and abs((vu[1]['t'] - vu[0]['t']) / 1000 - 3) < 0.15 and m0['detail'] == '', f"{[(x['mot'], x['cl']) for x in vu]} ; {(vu[1]['t'] - vu[0]['t']) / 1000:.3f} s")
    p.tap('#btn-min-fermer'); p.wait_for_selector('#liste-epreuves')
    # monter
    p.tap('[data-programme]'); p.tap('.feuille [data-action="modifier"]'); p.wait_for_selector('#prog-nom')
    p.tap('.feuille [data-action="ajouter"]'); p.fill('#ph-nom-1', 'Seconde'); p.fill('#ph-duree-1', '1:05'); p.tap('.feuille [data-action="monter:1"]'); p.wait_for_timeout(40)
    ordre = [p.input_value('#ph-nom-0'), p.input_value('#ph-nom-1'), p.input_value('#ph-duree-0')]
    f, err = enregistrer(s); pr3 = programmes(s)[0]
    note(L, '« Monter » échange deux étapes sans perdre la saisie ; « 1:05 » = 65 s', ordre == ['Seconde', 'Tir', '1:05'] and f and [x['duree_s'] for x in pr3['phases']] == [65, 3], ordre)
    # supprimer
    p.tap('[data-programme]'); p.tap('.feuille [data-action="modifier"]'); p.wait_for_selector('#prog-nom')
    p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(60); t1 = s.texte('.feuille [data-action="supprimer"]'); la = len(programmes(s))
    p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(200)
    note(L, 'supprimer un programme : deux touchers, annonce', t1 == 'Confirmer la suppression' and la == 1 and not programmes(s) and 'supprimé' in s.texte('#minuteur-annonce'), s.texte('#minuteur-annonce'))
    # ----- Épreuve recopiée
    for k in range(2):
        p.tap('[data-epreuve="830"]'); p.wait_for_selector('.feuille [data-action="copier"]'); p.tap('.feuille [data-action="copier"]'); p.wait_for_timeout(250)
    pr = sorted(programmes(s), key=lambda x: x['nom'])
    att = [60, 180, 10, 60, 420, 10] + [60, 7, 20, 10] * 2 + [60, 7, 10, 10] * 2
    ok = len(pr) == 2 and [x['duree_s'] for x in pr[0]['phases']] == att and [x['tir'] for x in pr[0]['phases']].count(True) == 6 and pr[0]['nom'] != pr[1]['nom']
    note(L, 'épreuve 830 recopiée deux fois : 22 étapes aux temps du règlement, « stop » de 10 s, deux noms différents', ok, f"{[x['nom'] for x in pr]} ; {s.texte('#minuteur-annonce')} ; étapes : {[(x['nom'], x['duree_s']) for x in pr[0]['phases']][:8]}")
    p.tap('[data-programme]'); p.wait_for_selector('.feuille'); s.cap('C_copie_830', pleine=False)
    p.tap('.feuille [data-action="modifier"]'); p.wait_for_selector('#prog-nom'); f, err = enregistrer(s)
    note(L, 'la copie d\'une épreuve se rouvre et se réenregistre sans rien changer', f, err)
    note(L, 'bouton Enregistrer atteint par un vrai toucher à chaque essai du lot', not RECOUVERT, RECOUVERT[:2])
    s.fermer()
    # ----- Nom long d'un seul mot (40 lettres larges, sans espace) : la page garde-t-elle la largeur de l'écran ?
    LARG = "(() => ({ fenetre: innerWidth, page: document.documentElement.scrollWidth, coupables: [...document.querySelectorAll('body *')].filter(x => x.scrollWidth > x.clientWidth + 1 && x.clientWidth > 0 && !['INPUT', 'SELECT'].includes(x.tagName)).slice(0, 4).map(x => x.tagName + (x.id ? '#' + x.id : '') + (x.className ? '.' + String(x.className).split(' ').join('.') : '') + ' ' + x.scrollWidth + '/' + x.clientWidth) }))()"
    for (w, h) in [(390, 844), (320, 568)]:
        s = S(pw, w=w, h=h); p = s.ouvrir()
        nouveau(s); p.fill('#prog-nom', 'W' * 40); p.fill('#ph-nom-0', 'M' * 40); p.fill('#prog-tours', '1'); f, err = enregistrer(s)
        l1 = p.evaluate(LARG); s.cap(f'C_nom_long_liste_{w}')
        p.reload(); p.wait_for_selector('#liste-epreuves'); l2 = p.evaluate(LARG)
        note(L, f'{w} × {h} : programme au nom de 40 lettres larges sans espace, la liste garde la largeur de l\'écran', l2['page'] <= w + 1, f"juste après l'enregistrement : {l1} ; après rechargement : {l2}")
        p.evaluate("document.querySelector('[data-programme]').click()"); p.wait_for_selector('.feuille [data-action=\"demarrer\"]'); l3 = p.evaluate(LARG)
        p.evaluate("document.querySelector('.feuille [data-action=\"demarrer\"]').click()"); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); s.avancer(5300)
        l4 = p.evaluate(LARG); s.cap(f'C_nom_long_en_cours_{w}')
        note(L, f'{w} × {h} : même programme, fiche et plein écran (étape de 40 lettres larges) à la largeur de l\'écran', l3['page'] <= w + 1 and l4['page'] <= w + 1, f'fiche : {l3} ; plein écran : {l4}')
        s.fermer()
    s = S(pw); p = s.ouvrir()
    note(L, 'console du lot', not s.logs and not s.dehors, s.logs[:5])
    s.fermer(); nav.close()
    sauver('lot_c_resultats.json')
