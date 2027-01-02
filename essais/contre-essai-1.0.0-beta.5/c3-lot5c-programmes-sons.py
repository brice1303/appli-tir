# TROISIÈME CONTRÔLE, lot 5c (non-régression, repris du second contrôle) : programmes libres et sons. Ce qui tenait au premier passage (lots C et D), rejoué sur le code corrigé.
import sys, importlib.util, wave, struct
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c3o', 'c3-outils.py')
from c3o import *
L = '5c'
os.makedirs(TMP + 'sons', exist_ok=True)
def wav(nom, secondes, hz=8000, canaux=1, octets_voulus=None):
    chemin = TMP + 'sons/' + nom; n = int(secondes * hz)
    with wave.open(chemin, 'wb') as f:
        f.setnchannels(canaux); f.setsampwidth(2); f.setframerate(hz)
        f.writeframes(b''.join(struct.pack('<h', int(12000 * math.sin(2 * math.pi * 440 * i / hz))) * canaux for i in range(n)))
    if octets_voulus:
        d = open(chemin, 'rb').read(); d = bytearray(d + b'\0' * (octets_voulus - len(d))); struct.pack_into('<I', d, 4, len(d) - 8); struct.pack_into('<I', d, 40, len(d) - 44); open(chemin, 'wb').write(d)
    return chemin
def nouveau(s):
    p = s.page; s.sans_voile(); p.tap('#btn-programme-ajouter'); p.wait_for_selector('.voile:not(.parti) #prog-nom')
def enregistrer(s):
    p = s.page; p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(450)
    if not s.feuille_ouverte(): return True, None
    return False, p.evaluate("(() => { const e = [...document.querySelectorAll('.feuille .erreur')].find(x => !x.hidden && x.textContent.trim()); return e ? e.textContent.trim() : null; })()")
def annuler(s):
    if s.feuille_ouverte(): s.page.tap('.feuille [data-action="fermer"]')
    s.sans_voile()
def programmes(s): return s.bd()['magasins']['minuteur_programmes']
def demarrer(s, sel='[data-programme]'):
    p = s.page; s.sans_voile(); p.tap(sel); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); p.wait_for_timeout(60)
def derouler(s):
    for _ in range(4000):
        m = s.m()
        if m is None or m['attente'] == 'fin': return m
        s.avancer(int(m['reste_ms']) + 30)
def arreter(s):
    p = s.page; p.wait_for_timeout(420); p.tap('#btn-min-arreter'); p.wait_for_timeout(450); p.tap('#btn-min-arreter'); p.wait_for_selector('#liste-epreuves'); s.sans_voile()

with sync_playwright() as pw:
    s = S(pw); p = s.ouvrir()
    nouveau(s)
    champs = p.evaluate("({ depart: document.querySelector('#prog-depart').value, s: document.querySelector('#prog-depart-s').value, tours: document.querySelector('#prog-tours').value, etapes: [...document.querySelectorAll('fieldset.etape')].map((f, i) => [f.querySelector('#ph-nom-' + i).value, f.querySelector('#ph-duree-' + i).value, f.querySelector('#ph-tir-' + i).checked, f.querySelector('#ph-son-' + i).value]) })")
    f0, e0 = enregistrer(s)
    p.fill('#prog-nom', 'Mon premier'); f1, e1 = enregistrer(s); lg = programmes(s)
    note(L, 'nouveau programme : exemple prêt, nom vide refusé, un nom et « Enregistrer » suffisent', champs['etapes'] == [['Tir', '20', True, 'bip-long'], ['Repos', '40', False, 'double-bip']] and champs['tours'] == '5' and champs['depart'] == 'fixe' and not f0 and e0 and f1 and len(lg) == 1 and [x['duree_s'] for x in lg[0]['phases']] == [20, 40], f'{e0} ; {s.texte("#liste-programmes")}')
    demarrer(s); haut = s.texte('#min-ou'); derouler(s)
    vu = [x for x in s.vu() if x['cl'] in ('permis', 'interdit')]
    att = [('PRÊT', 5, 'interdit')] + [('TIR', 20, 'permis'), ('REPOS', 40, 'interdit')] * 5 + [('TERMINÉ', None, 'interdit')]
    pb = []
    for j, (mot, d, cl) in enumerate(att):
        if j >= len(vu): pb.append('écran manquant'); break
        if vu[j]['mot'] != mot or vu[j]['cl'] != cl: pb.append(f"{j}: {vu[j]['mot']} {vu[j]['cl']}")
        if d and abs((vu[j + 1]['t'] - vu[j]['t']) / 1000 - d) > 0.15: pb.append(f"{j} {mot}: {(vu[j + 1]['t'] - vu[j]['t']) / 1000:.3f} s")
    total = (vu[-1]['t'] - vu[0]['t']) / 1000 if vu else 0; journal = s.sons(); audio = s.audio()
    note(L, 'programme libre déroulé : 12 écrans, 11 durées justes, vert pendant « Tir » seulement, total 305 s ; un son par étape, trois bips à la fin', not pb and len(vu) == 12 and abs(total - 305) < 0.2 and sum(1 for x in journal if x['ok'] and x['son'] != 'aucun') == 11 and len([x for x in audio if round(x['hz']) == 988]) == 3 and haut == 'Mon premier', f'total {total:.3f} s ; {pb} ; ligne du haut : {haut}')
    p.wait_for_timeout(420); p.tap('#btn-min-recommencer'); p.wait_for_timeout(200); m = s.m()
    note(L, '« Recommencer » repart de la première étape', m and m['i'] == 0 and m['mot'] == 'PRÊT' and p.evaluate('location.hash') == '#/minuteur/cours', m and m['mot'])
    arreter(s)
    note(L, 'programme arrêté en deux touchers : liste, « Minuteur arrêté. », adresse du minuteur', s.texte('#minuteur-annonce') == 'Minuteur arrêté.' and p.evaluate('location.hash') == '#/minuteur', s.texte('#minuteur-annonce'))
    # limites
    def essai(champ, v, autres=None):
        nouveau(s); p.fill('#prog-nom', 'Essai limite')
        for k, val in (autres or {}).items():
            if k == '#prog-depart': p.select_option(k, val); p.wait_for_timeout(80)
            else: p.fill(k, val)
        p.fill(champ, v); f, err = enregistrer(s)
        if f:
            pr = [x for x in programmes(s) if x['nom'] == 'Essai limite'][0]
            p.evaluate("""async (id) => { const b = await new Promise((ok) => { const d = indexedDB.open('tir'); d.onsuccess = () => ok(d.result); }); await new Promise((ok) => { const t = b.transaction('minuteur_programmes', 'readwrite'); t.objectStore('minuteur_programmes').delete(id); t.oncomplete = ok; }); b.close(); }""", pr['id'])
            p.reload(); p.wait_for_selector('#liste-epreuves'); return pr, None
        annuler(s); return None, err
    T = {v: essai('#prog-tours', v) for v in ['0', '1', '50', '51', '']}
    F = {v: essai('#prog-depart-s', v) for v in ['0', '120', '121']}
    H = {k: essai('#prog-depart-max', k[1], {'#prog-depart': 'hasard', '#prog-depart-s': k[0]}) for k in [('3', '3'), ('2', '6'), ('1', '121')]}
    ok = all(T[v][0] is None for v in ['0', '51', '']) and T['1'][0]['tours'] == 1 and T['50'][0]['tours'] == 50 and F['0'][0] is None and F['121'][0] is None and F['120'][0]['depart']['s'] == 120 and H[('3', '3')][0] is None and H[('1', '121')][0] is None and H[('2', '6')][0]['depart']['max_s'] == 6
    note(L, 'limites : tours 0, 51 et vide refusés, 1 et 50 acceptés ; délai 0 et 121 refusés, 120 accepté ; hasard 3 à 3 et 1 à 121 refusés, 2 à 6 accepté', ok is True, f"{T['0'][1]} | {F['0'][1]} | {H[('3', '3')][1]}")
    s.fermer()
    # hasard, noms, 30 étapes, une étape, monter, supprimer, copie
    s = S(pw); p = s.ouvrir()
    nouveau(s); p.fill('#prog-nom', 'Surprise'); p.select_option('#prog-depart', 'hasard'); p.wait_for_timeout(80); p.fill('#prog-depart-s', '2'); p.fill('#prog-depart-max', '6'); p.fill('#prog-tours', '1'); enregistrer(s)
    tirages = []; fuites = []
    for k in range(5):
        demarrer(s); m = s.m(); tirages.append(round(m['etapes'][0][1], 1)); s.avancer(1000)
        ecran = p.evaluate("document.getElementById('minuteur-cours').innerText + ' | ' + document.title")
        if re.search(r'\d[,:]\d', ecran.split('Ensuite')[0]): fuites.append(ecran)
        arreter(s)
    demarrer(s); prevu = s.m()['etapes'][0][1]; derouler(s); vu = [x for x in s.vu() if x['cl'] in ('permis', 'interdit')][-4:]
    note(L, 'départ au hasard : 5 départs entre 2 et 6 s, pas toujours le même, temps restant jamais écrit ; le vert arrive à l\'heure tirée', all(2 <= t <= 6 for t in tirages) and len(set(tirages)) >= 3 and not fuites and abs((vu[1]['t'] - vu[0]['t']) / 1000 - prevu) < 0.15 and vu[1]['cl'] == 'permis', f'{tirages} ; tiré {prevu} s, vu {(vu[1]["t"] - vu[0]["t"]) / 1000:.3f} s')
    p.wait_for_timeout(420); p.tap('#btn-min-fermer'); p.wait_for_selector('#liste-epreuves'); s.sans_voile()
    note(L, '« Fermer » sur l\'écran « terminé » : liste du minuteur, sans annonce d\'arrêt, adresse du minuteur', p.evaluate('location.hash') == '#/minuteur' and s.texte('#minuteur-annonce') is None, s.texte('#minuteur-annonce'))
    nouveau(s); p.fill('#prog-nom', '<img src=x onerror="window.__xss=1"><b>gras</b>'); p.fill('#ph-nom-0', '<script>window.__xss=2</script>'); fx, _ = enregistrer(s)
    nouveau(s); p.fill('#prog-nom', 'Été 🎯 çà et là « œ »'); fe, _ = enregistrer(s)
    nouveau(s); p.fill('#prog-nom', 'SURPRISE'); fd, ed = enregistrer(s); annuler(s)
    cible = p.evaluate("[...document.querySelectorAll('[data-programme]')].find(b => b.textContent.includes('<img')).dataset.programme")
    demarrer(s, f'[data-programme="{cible}"]'); s.avancer(5200); mot = s.texte('#min-mot'); inj = p.evaluate("document.querySelectorAll('#minuteur-cours img, #minuteur-cours script, #minuteur-cours b').length"); arreter(s)
    note(L, 'noms : balises affichées comme du texte et rien d\'exécuté, accents et émojis gardés, doublon (autre casse) refusé', fx and fe and not fd and 'déjà' in (ed or '') and p.evaluate('window.__xss || null') is None and inj == 0 and '<SCRIPT>' in mot and 'Été 🎯 çà et là « œ »' in s.texte('#liste-programmes'), f'{mot} ; {ed}')
    s.fermer()
    s = S(pw); p = s.ouvrir()
    nouveau(s); p.fill('#prog-nom', 'Trente')
    for k in range(2, 30):
        p.tap('.feuille [data-action="ajouter"]'); p.wait_for_timeout(30); p.fill(f'#ph-nom-{k}', f'Étape {k + 1}'); p.fill(f'#ph-duree-{k}', '2')
    plus = p.query_selector('.feuille [data-action="ajouter"]') is not None; nb = len(p.query_selector_all('fieldset.etape')); f, err = enregistrer(s); pr = programmes(s)
    note(L, '30 étapes ajoutées par de vrais touchers (le bouton collé en bas ne gêne pas) : la trentième s\'ajoute, « Ajouter une étape » disparaît, enregistrement réussi', nb == 30 and not plus and f and len(pr[0]['phases']) == 30, f'{s.texte("#liste-programmes")} ; {err}')
    s.sans_voile(); p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="modifier"]'); p.tap('.feuille [data-action="modifier"]'); p.wait_for_selector('.voile:not(.parti) #prog-nom')
    for k in range(29, 0, -1): p.tap(f'.feuille [data-action="retirer:{k}"]'); p.wait_for_timeout(20)
    seul = len(p.query_selector_all('fieldset.etape')); retirer = p.query_selector('.feuille [data-action^="retirer"]') is not None
    p.fill('#prog-nom', 'Une seule'); p.fill('#ph-duree-0', '3'); p.fill('#prog-tours', '1'); p.select_option('#prog-depart', 'aucun'); p.wait_for_timeout(80); f, err = enregistrer(s); pr2 = programmes(s)
    demarrer(s); m0 = s.m(); derouler(s); vu = [x for x in s.vu() if x['cl'] in ('permis', 'interdit')]
    note(L, 'modification : 29 étapes retirées, même fiche renommée ; programme d\'une étape déroulé : TIR 3 s puis TERMINÉ', f and seul == 1 and not retirer and len(pr2) == 1 and pr2[0]['id'] == pr[0]['id'] and [x['mot'] for x in vu] == ['TIR', 'TERMINÉ'] and abs((vu[1]['t'] - vu[0]['t']) / 1000 - 3) < 0.15, f"{[(x['mot'], x['cl']) for x in vu]}")
    p.wait_for_timeout(420); p.tap('#btn-min-fermer'); p.wait_for_selector('#liste-epreuves'); s.sans_voile()
    p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="modifier"]'); p.tap('.feuille [data-action="modifier"]'); p.wait_for_selector('.voile:not(.parti) #prog-nom')
    p.tap('.feuille [data-action="ajouter"]'); p.fill('#ph-nom-1', 'Seconde'); p.fill('#ph-duree-1', '1:05'); p.tap('.feuille [data-action="monter:1"]'); p.wait_for_timeout(60); ordre = [p.input_value('#ph-nom-0'), p.input_value('#ph-nom-1'), p.input_value('#ph-duree-0')]
    f, err = enregistrer(s); pr3 = programmes(s)[0]
    s.sans_voile(); p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="modifier"]'); p.tap('.feuille [data-action="modifier"]'); p.wait_for_selector('.voile:not(.parti) #prog-nom')
    p.eval_on_selector('.feuille [data-action="supprimer"]', 'e => e.scrollIntoView({block: "center"})'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(450); t1 = s.texte('.feuille [data-action="supprimer"]'); la = len(programmes(s)); p.tap('.feuille [data-action="supprimer"]'); s.sans_voile()
    note(L, '« Monter » échange deux étapes, « 1:05 » = 65 s ; supprimer un programme : deux touchers, annonce', ordre == ['Seconde', 'Tir', '1:05'] and f and [x['duree_s'] for x in pr3['phases']] == [65, 3] and t1 == 'Confirmer la suppression' and la == 1 and not programmes(s) and 'supprimé' in s.texte('#minuteur-annonce'), f'{ordre} ; {s.texte("#minuteur-annonce")}')
    p.tap('[data-epreuve="830"]'); p.wait_for_selector('.feuille [data-action="copier"]'); p.tap('.feuille [data-action="copier"]'); s.sans_voile(); pr = programmes(s)
    att = [60, 180, 10, 60, 420, 10] + [60, 7, 20, 10] * 2 + [60, 7, 10, 10] * 2
    note(L, 'épreuve 830 recopiée en programme libre : 22 étapes aux temps du règlement, « stop » de 10 s, 6 étapes vertes', len(pr) == 1 and [x['duree_s'] for x in pr[0]['phases']] == att and [x['tir'] for x in pr[0]['phases']].count(True) == 6, f"{pr[0]['nom']} ; {s.texte('#minuteur-annonce')}")
    note(L, 'programmes : console', not s.logs and not s.dehors, s.logs[:4])
    s.fermer()

    # ================= Sons =================
    court = wav('sifflet.wav', 1.0); long_ = wav('long dix secondes.wav', 10.0)
    juste = wav('juste 2 Mo.wav', 1.0, hz=44100, canaux=2, octets_voulus=2 * 1024 * 1024); trop = wav('trop gros.wav', 1.0, hz=44100, canaux=2, octets_voulus=2 * 1024 * 1024 + 2)
    open(TMP + 'sons/faux.mp3', 'w').write('ceci n\'est pas un son' * 50); open(TMP + 'sons/notes.txt', 'w').write('texte')
    s = S(pw); p = s.ouvrir()
    def ouvrir_sons():
        if p.query_selector('.voile:not(.parti) #son-fichier') is None: s.sans_voile(); p.tap('#btn-sons'); p.wait_for_selector('.voile:not(.parti) #son-fichier')
    def importer(chemin, attendre=700):
        ouvrir_sons(); p.set_input_files('.voile:not(.parti) #son-fichier', chemin); p.wait_for_timeout(attendre)
        return (s.reglage('sons') or []), p.evaluate("(() => { const e = document.querySelector('.voile:not(.parti) #son-erreur'); return e && !e.hidden ? e.textContent : null; })()")
    ouvrir_sons(); F2 = '.voile:not(.parti) '
    defauts = p.evaluate("Object.fromEntries([...document.querySelectorAll('.voile:not(.parti) select[data-commandement]')].map(x => [x.dataset.commandement, x.value]))"); formes = {}
    for v in ['bip-court', 'double-bip', 'triple-bip', 'bip-grave', 'aucun']:
        n0 = len(s.audio()); p.select_option(F2 + '#son-tirez', v); p.wait_for_timeout(100); p.tap(F2 + '[data-action="ecouter:tirez"]'); p.wait_for_timeout(180); formes[v] = [round(x['hz']) for x in s.audio()[n0:]]
    p.select_option(F2 + '#son-tirez', 'triple-bip'); p.wait_for_timeout(200)
    note(L, 'sons : quatre commandements avec leur bip d\'origine ; « Écouter » lance le bon nombre de bips ; le choix « trois bips » pour « Tirez » est gardé', defauts == {'chargez': 'bip-grave', 'attention': 'bip-court', 'tirez': 'bip-long', 'stop': 'double-bip'} and formes == {'bip-court': [880], 'double-bip': [880, 880], 'triple-bip': [988, 988, 988], 'bip-grave': [392], 'aucun': []} and (s.reglage('sons_tar') or {}).get('tirez') == 'triple-bip', formes)
    l1, e1 = importer(court); l2, e2 = importer(long_); txt = s.texte(F2 + '#liste-sons')
    n0 = len(s.audio()); p.select_option(F2 + '#son-stop', f"son:{l2[1]['id']}"); p.wait_for_timeout(150); p.tap(F2 + '[data-action="ecouter:stop"]'); p.wait_for_timeout(350); a = s.audio()[n0:]
    l3, e3 = importer(trop); l4, e4 = importer(juste, 1300); l5, e5 = importer(TMP + 'sons/notes.txt'); l6, e6 = importer(TMP + 'sons/faux.mp3')
    note(L, 'import : 1 s accepté, 10 s accepté et annoncé « joué 8 s » (lecture demandée pour 8 s), 2 Mo + 2 octets refusé, 2 Mo juste accepté, texte et faux MP3 refusés avec un message', len(l1) == 1 and l1[0]['nom'] == 'sifflet' and len(l2) == 2 and 'joué 8 s' in txt and len(a) == 1 and a[0]['quoi'] == 'fichier' and a[0]['jouee'] == 8 and len(l3) == 2 and e3 and '2 Mo' in e3 and len(l4) == 3 and e4 is None and len(l5) == 3 and e5 and len(l6) == 3 and e6, f'{e3} | {e5} | {e6}')
    for k in range(9): l, err = importer(wav(f'serie {k}.wav', 0.3), 500)
    l13, e13 = importer(wav('treizieme.wav', 0.3)); brut = [x for x in s.bd()['magasins']['reglages'] if x['cle'].startswith('son:')]
    note(L, 'douze sons importés, le treizième refusé avec un message, douze fichiers gardés', len(l) == 12 and len(l13) == 12 and e13 and '12' in e13 and len(brut) == 12, e13)
    idcourt, idlong = l1[0]['id'], l2[1]['id']
    p.tap(F2 + '[data-action="fermer"]'); s.sans_voile()
    nouveau(s); p.fill('#prog-nom', 'Avec mon son'); p.fill('#prog-tours', '1'); p.fill('#ph-duree-0', '3'); p.fill('#ph-duree-1', '3'); p.select_option('#prog-depart', 'aucun'); p.wait_for_timeout(80); p.select_option('#ph-son-0', f'son:{idcourt}'); enregistrer(s)
    p.reload(); p.wait_for_selector('#liste-epreuves'); demarrer(s); p.wait_for_timeout(120); a1 = [x for x in s.audio() if x['quoi'] == 'fichier']; j1 = s.sons()[-1]
    arreter(s)
    s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP'); p.wait_for_timeout(150)
    fich = [x for x in s.audio() if x['quoi'] == 'fichier' and x['duree'] and abs(x['duree'] - 10) < 0.01]; tirez = [round(x['hz']) for x in s.audio() if x['quoi'] == 'bip'][-3:]
    note(L, 'son importé joué : dans un programme libre après rechargement de la page, et dans une épreuve (« stop » = son de 10 s, « tirez » = trois bips)', len(a1) == 1 and j1['ok'] and len(fich) == 1 and fich[0]['jouee'] == 8 and tirez == [988, 988, 988], f'{j1} ; {fich} ; {tirez}')
    arreter(s) if False else None
    p.wait_for_timeout(420); p.tap('#btn-min-arreter'); p.wait_for_timeout(450); p.tap('#btn-min-arreter'); p.wait_for_selector('#btn-match-jeter'); p.wait_for_timeout(300); p.tap('#btn-match-jeter'); p.wait_for_timeout(450); p.tap('#btn-match-jeter'); p.wait_for_selector('#liste-epreuves'); s.sans_voile()
    ouvrir_sons()
    for ident in (idcourt, idlong):
        sel = F2 + f'[data-action="oter:{ident}"]'; p.eval_on_selector(sel, 'e => e.scrollIntoView({block: "center"})'); p.tap(sel); p.wait_for_timeout(450); p.tap(F2 + f'[data-action="oter:{ident}"]'); p.wait_for_timeout(500)
    apres = s.reglage('sons_tar'); reste = len(s.reglage('sons') or [])
    p.tap(F2 + '[data-action="fermer"]'); s.sans_voile()
    p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); fiche = s.texte('#programme-deroule'); n0 = len(s.audio()); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); p.wait_for_function("window.tir.etat().minuteur"); p.wait_for_timeout(180)
    j3 = s.sons()[-1]; a3 = [round(x['hz']) for x in s.audio()[n0:] if x['quoi'] == 'bip']
    note(L, 'sons supprimés (deux touchers chacun) : le commandement « stop » reprend ses deux bips ; le programme affiche « son supprimé » et joue un bip court à la place', reste == 10 and apres.get('stop') == 'double-bip' and apres.get('tirez') == 'triple-bip' and 'son supprimé' in fiche and a3[:1] == [880] and j3['pourquoi'].startswith('son introuvable'), f'{apres} ; {fiche} ; {j3}')
    arreter(s)
    note(L, 'sons : console', not [x for x in s.logs if 'decod' not in x.lower()] and not s.dehors, s.logs[:5])
    s.fermer()
sauver('c3-lot5c-resultats.json')
