# CINQUIÈME CONTRÔLE (repris du quatrième) (repris du troisième), lot 5a (non-régression courte) : l'épreuve 830 en entier, horloge pilotée, avec une arme et un lot de 100 cartouches. Chaque durée est mesurée par mon propre relevé
# (ce que l'écran montre, à quelle heure de la page), et comparée à ce que j'ai lu moi-même sur les captures du règlement.
import sys, importlib.util
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c5o', 'c5-outils.py')
from c5o import *

# Lu sur les captures des pages 57 et 62 (synopsis et commandements), et page 50 pour les points.
def attendu(prep, series):
    L = [('PRÉPARATION', prep, False)]
    for (charg, att, tir) in series:
        L.append(('CHARGEZ', charg, False))
        if att: L.append(('ATTENTION', att, False))
        L.append(('TIREZ', tir, True))
        L.append(('STOP', None, False))
    return L

REGLE = {
    '830': dict(etapes=attendu(300, [(60, None, 180), (60, None, 420), (60, 7, 20), (60, 7, 20), (60, 7, 10), (60, 7, 10)]), gongs_par_serie=5, series_gongs=4, points=5, coups=35, maxi=200, precision=100, coups_series=[5, 10, 5, 5, 5, 5]),
    '832': dict(etapes=attendu(300, [(60, None, 180), (60, None, 420), (60, 7, 20), (60, 7, 20), (60, 7, 10), (60, 7, 10)]), gongs_par_serie=5, series_gongs=4, points=5, coups=35, maxi=200, precision=100, coups_series=[5, 10, 5, 5, 5, 5]),
    '821': dict(etapes=attendu(300, [(60, 7, 30), (60, 7, 30), (60, 7, 30), (60, 7, 20), (60, 7, 20)]), gongs_par_serie=10, series_gongs=4, points=10, coups=50, maxi=400, precision=0, coups_series=[10, 10, 10, 10, 10]),
}
SON = {'CHARGEZ': ('bip-grave', [392]), 'ATTENTION': ('bip-court', [880]), 'TIREZ': ('bip-long', [880]), 'STOP': ('double-bip', [880, 880]), 'PRÉPARATION': ('bip-court', [880])}
VERT, ROUGE = (11, 122, 61), (179, 32, 44)
TOMBES = {'830': [[0, 1, 2], [0, 1, 2, 3, 4], [], [4]], '832': [[1], [0, 4], [0, 1, 2, 3], [2, 3]], '821': [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [0, 5], [], [9, 8, 7]]}

with sync_playwright() as pw:
    for ident, regle in [('830', REGLE['830'])]:
        s = S(pw); p = s.ouvrir('#/materiel'); p.wait_for_selector('#btn-arme-ajouter'); s.lot('Lot 830', stock='100'); s.sans_voile(); s.arme('Arme 830', lot=s.bd()['magasins']['munitions'][0]['id']); s.sans_voile(); s.aller('#/minuteur', '#liste-epreuves')
        lot = '5a'
        # Ce que la liste et la feuille annoncent
        ligne = s.texte(f'[data-epreuve="{ident}"]')
        note(lot, f'{ident} liste : coups et maximum annoncés', f"{regle['coups']} coups" in ligne and f"sur {regle['maxi']}" in ligne, ligne)
        p.tap(f'[data-epreuve="{ident}"]'); p.wait_for_selector('.feuille [data-action="demarrer"]')
        feuille = s.texte('.feuille')
        note(lot, f'{ident} feuille : texte', 'constat', feuille)
        if ident == '830': s.cap('c5-5a-feuille-830', pleine=False)
        p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours')
        p.wait_for_function("window.tir.etat().minuteur && window.tir.etat().minuteur.mot")
        m = s.m()
        etapes_appli = [(x[0], x[1]) for x in m['etapes']]
        etapes_regle = [(x[0], x[1]) for x in regle['etapes']]
        note(lot, f'{ident} : suite des étapes annoncée par l\'appli = lue sur le règlement ({len(etapes_regle)} étapes)', etapes_appli == etapes_regle, '' if etapes_appli == etapes_regle else f'appli {etapes_appli} / règle {etapes_regle}')
        k_gongs = 0; total_tombes = 0; caps = 0
        garde_fou = 0
        while True:
            garde_fou += 1
            if garde_fou > 4000: note(lot, f'{ident} : déroulement', False, 'boucle sans fin'); break
            if p.query_selector('#minuteur-cours') is None: break
            m = s.m()
            if m is None: break
            if m['attente'] is None:
                if m['mot'] == 'TIREZ' and caps < 1 and ident == '830': s.cap('c5-5a-830-tirez'); caps += 1
                if m['mot'] == 'ATTENTION' and ident == '821' and caps < 1: s.cap('c5-5a-821-attention'); caps += 1
                s.avancer(min(5000, max(100, int(m['reste_ms']) + 50)))
                continue
            # STOP : l'appli attend le tireur. Je vérifie qu'elle attend vraiment (2 minutes d'horloge sans rien toucher).
            i0 = m['i']
            s.avancer(120000)
            m = s.m()
            if m['i'] != i0: note(lot, f'{ident} : « stop » attend le tireur (étape {i0 + 1})', False, f"passé seul à l'étape {m['i'] + 1}")
            if m['attente'] == 'gongs':
                boutons = p.query_selector_all('[data-gong]')
                if len(boutons) != regle['gongs_par_serie']: note(lot, f'{ident} : nombre de gongs proposés', False, len(boutons))
                t = TOMBES[ident][k_gongs]
                s.gongs(t)
                libelle = s.texte('#btn-gongs-valider')
                ok = f"{len(t)} gong" in libelle and f"{len(t) * regle['points']} point" in libelle
                if not ok: note(lot, f'{ident} : bouton Valider, série sur gongs {k_gongs + 1}', False, libelle)
                if ident == '821' and k_gongs == 0: s.cap('c5-5a-821-gongs')
                if ident == '830' and k_gongs == 0: s.cap('c5-5a-830-gongs')
                s.valider()
                if ident == '830' and k_gongs == 0: s.cap('c5-5a-830-gongs-notes')
                k_gongs += 1; total_tombes += len(t)
            s.suite(); p.wait_for_timeout(120)
        # --- Résultat
        p.wait_for_selector('#btn-match-garder')
        vu, audio, sons = s.vu(), s.audio(), s.sons()
        json.dump({'vu': vu, 'audio': audio, 'sons': sons}, open(DOSSIER + f'c5-lot5a-releve-{ident}.json', 'w'), ensure_ascii=False)
        # 1. Chaque durée, d'après MON relevé de l'écran
        cours = [x for x in vu if x['cl'] in ('permis', 'interdit', 'pause')]
        ecarts = []; pb = []
        vraies = [x for x in cours]   # une entrée par changement de mot ou de couleur
        if len(vraies) != len(regle['etapes']): note(lot, f'{ident} : nombre d\'écrans vus', False, f"{len(vraies)} vus pour {len(regle['etapes'])} attendus : {[(x['mot'], x['cl']) for x in vraies]}")
        for j, (mot, duree, tir) in enumerate(regle['etapes']):
            if j >= len(vraies): break
            x = vraies[j]
            if x['mot'] != mot: pb.append(f"écran {j + 1} : « {x['mot']} » au lieu de « {mot} »")
            if (x['cl'] == 'permis') != tir: pb.append(f"écran {j + 1} {mot} : classe {x['cl']}")
            fond = tuple(int(v) for v in rgb(x['fond'])[0])
            if fond != (VERT if tir else ROUGE): pb.append(f"écran {j + 1} {mot} : fond {fond}")
            if duree is not None and j + 1 < len(vraies):
                d = (vraies[j + 1]['t'] - x['t']) / 1000
                ecarts.append((mot, duree, round(d, 3)))
                if abs(d - duree) > 0.25: pb.append(f"écran {j + 1} {mot} : {d:.3f} s au lieu de {duree} s")
        note(lot, f'{ident} : {len(ecarts)} durées mesurées sur l\'écran, mot, couleur (vert seulement pendant TIREZ)', not pb, '; '.join(pb) if pb else f"écart le plus grand : {max(abs(d - n) for _, n, d in ecarts) * 1000:.0f} ms ; durées vues : {[(m_, d) for m_, _, d in ecarts]}")
        # 2. Un son au début de chaque étape : journal de l'appli ET appels réels à l'audio
        pbs = []
        for j, (mot, duree, tir) in enumerate(regle['etapes']):
            if j >= len(vraies): break
            t = vraies[j]['t']; nom, hz = SON[mot]
            js = [x for x in sons if abs(x['t'] - t) < 300]
            if not any(x['son'] == nom and x['ok'] for x in js): pbs.append(f"étape {j + 1} {mot} : journal {js}")
            au = [x for x in audio if abs(x['t'] - t) < 300 and x['quoi'] == 'bip']
            if [round(x['hz']) for x in au] != hz: pbs.append(f"étape {j + 1} {mot} : audio réel {[(round(x['hz']), x['etat']) for x in au]} au lieu de {hz}")
            if any(x['etat'] != 'running' for x in au): pbs.append(f"étape {j + 1} : audio non actif")
        note(lot, f'{ident} : son demandé au début de chaque étape (journal de l\'appli et appels réels à l\'audio du navigateur)', not pbs, '; '.join(pbs[:6]) if pbs else f"{len(audio)} bips lancés, {len(sons)} lignes au journal")
        # 3. Résultat
        pts = total_tombes * regle['points']
        tot = s.texte('#match-total'); det = s.texte('#match-detail'); ser = s.texte('#match-series')
        note(lot, f'{ident} : score sur gongs à l\'écran du résultat', tot == f"{pts} sur {regle['maxi']}" and f"Gongs : {total_tombes} tombé" in det and f"sur {regle['series_gongs'] * regle['gongs_par_serie']}, soit {pts} point" in det, f'{tot} | {det} | {ser}')
        a_precision = p.query_selector('#match-precision') is not None
        note(lot, f'{ident} : champ des points de précision {"présent" if regle["precision"] else "absent"}', a_precision == bool(regle['precision']), s.texte('label[for="match-precision"]') or 'aucun champ')
        s.cap(f'c5-5a-{ident}-resultat', pleine=True)
        if a_precision: p.fill('#match-precision', '87'); p.wait_for_timeout(80)
        avant_garder = s.texte('#match-total')
        stock_annonce = s.texte('#match-stock'); s.ecoute(); p.wait_for_timeout(450); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs')
        note(lot, f'{ident} : stock : 35 cartouches annoncées puis sorties du lot (100 → 65)', '35 cartouches sortiront' in (stock_annonce or '') and s.bd()['magasins']['munitions'][0]['stock'] == 65 and 'il en reste 65' in (s.texte('#minuteur-annonce') or ''), f"{stock_annonce} | {s.texte('#minuteur-annonce')}")
        bd = s.bd(); matchs = bd['magasins']['matchs']
        att_total = pts + (87 if a_precision else 0)
        mm = matchs[0] if matchs else {}
        note(lot, f'{ident} : match gardé, total {att_total} sur {regle["maxi"]}, {regle["coups"]} coups', len(matchs) == 1 and mm.get('total') == att_total and mm.get('max') == regle['maxi'] and mm.get('coups') == regle['coups'] and mm.get('complet_tir') is True,
             {k: mm.get(k) for k in ('epreuve', 'total', 'max', 'coups', 'precision', 'complet_tir', 'date_locale', 'arme', 'munition')})
        note(lot, f'{ident} : annonce et ligne du match', avant_garder == f'{att_total} sur {regle["maxi"]}' and f'{att_total} sur {regle["maxi"]}' in (s.texte('#minuteur-annonce') or '') and f'{att_total} sur {regle["maxi"]}' in (s.texte('#liste-matchs') or ''), f"{s.texte('#minuteur-annonce')} | {s.texte('#liste-matchs')}")
        note(lot, f'{ident} : brouillon effacé après « Garder », base en version 1', s.reglage('match_en_cours') is None and bd['version'] == 1, f"version {bd['version']}")
        note(lot, f'{ident} : console et requêtes extérieures', not s.logs and not s.dehors, f'{s.logs[:4]} {s.dehors[:4]}')
        s.fermer()
    sauver('c5-lot5a-resultats.json')
