# SECOND CONTRÔLE, lot 1a : I1 (touchers doubles, arrêt qui se désarme), M9 (gestes qui effacent), M13 (gongs corrigés après coup),
# simplicité du plein écran et du résultat. Vrais touchers aux coordonnées de l'écran, horloge pilotée.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c2o', 'c2-outils.py')
from c2o import *

L = '1a'


def centre(p, sel):
    b = p.eval_on_selector(sel, 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
    return b[0], b[1]


def double(p, sel, ecart_ms=0, n=2):
    """n vrais touchers au même endroit de l'écran, l'un derrière l'autre (ou à ecart_ms d'écart). Le premier part après la garde."""
    p.wait_for_timeout(450)
    x, y = centre(p, sel)
    for k in range(n):
        if k and ecart_ms: p.wait_for_timeout(ecart_ms)
        p.touchscreen.tap(x, y)
    p.wait_for_timeout(450)


def boutons(p): return p.evaluate("[...document.querySelectorAll('#min-actions button')].map(b => b.textContent)")
def ecran(s):
    p = s.page
    if p.query_selector('#minuteur-cours'): return 'plein écran'
    if p.query_selector('#btn-match-garder'): return 'résultat'
    if s.feuille_ouverte(): return 'feuille : ' + (s.texte('#feuille-titre') or '')
    if p.query_selector('#liste-epreuves'): return 'liste'
    return 'autre'


with sync_playwright() as pw:
    for ecart in (0, 150, 300):
        e = f'toucher double ({"collé" if not ecart else f"à {ecart} ms"})'
        s = S(pw); p = s.ouvrir()
        p.tap('[data-epreuve="821"]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); double(p, '.feuille [data-action="demarrer"]', ecart)
        p.wait_for_selector('#minuteur-cours'); m = s.m()
        note(L, f'I1 {e} sur « Démarrer l\'épreuve » : un seul déroulement, étape 1, ni pause ni arrêt armé, aucune feuille rouverte', m is not None and m['i'] == 0 and len(m['entrees']) == 1 and not m['pause'] and not m['arret'] and not s.feuille_ouverte(), f"étape {m['i'] + 1} {m['mot']}, pause {m['pause']}, arrêt armé {m['arret']}, boutons {boutons(p)}")
        # Passer cette attente : un seul passage
        double(p, '#btn-min-passer', ecart); m = s.m()
        note(L, f'I1 {e} sur « Passer cette attente » (préparation) : on arrive au chargement, le chargement n\'est pas passé lui aussi', m['i'] == 1 and m['mot'] == 'CHARGEZ' and not m['pause'] and not m['arret'], f"étape {m['i'] + 1} {m['mot']}, reste {m['reste_ms']:.0f} ms")
        # Pause puis Reprendre
        double(p, '#btn-min-pause', ecart); m = s.m(); ok1 = m['pause'] and not m['arret']
        double(p, '#btn-min-reprendre', ecart); m = s.m(); ok2 = not m['pause'] and not m['arret']
        note(L, f'I1 {e} sur « Pause » puis sur « Reprendre » : en pause après le premier, reparti après le second', ok1 and ok2, f'en pause {ok1}, reparti {ok2}')
        s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs')
        for i in (0, 1, 2): p.tap(f'[data-gong="{i}"]')
        i0 = s.m()['i']; double(p, '#btn-gongs-valider', ecart); m = s.m()
        note(L, f'I1 {e} sur « Valider » : série notée une fois, toujours sur ce « stop », ni arrêt armé ni série suivante', m['i'] == i0 and m['valide'] and len(m['series']) == 1 and not m['arret'], f"étape {m['i'] + 1} {m['mot']}, validée {m['valide']}, séries {len(m['series'])}, arrêt armé {m['arret']}, boutons {boutons(p)}")
        if ecart == 0: s.cap('c2-I1-apres-double-valider')
        double(p, '#btn-gongs-corriger', ecart); m = s.m()
        note(L, f'I1 {e} sur « Corriger les gongs » : retour à la saisie, rien d\'autre', m['i'] == i0 and not m['valide'] and len(m['series']) == 0 and not m['arret'] and p.query_selector('#btn-gongs-valider') is not None, f"validée {m['valide']}, arrêt armé {m['arret']}, boutons {boutons(p)}")
        s.valider()
        double(p, '#btn-min-suite', ecart); m = s.m()
        note(L, f'I1 {e} sur « Série suivante » : chargement de la série suivante, ni pause ni arrêt armé', m['i'] == i0 + 1 and m['mot'] == 'CHARGEZ' and not m['pause'] and not m['arret'] and m['reste_ms'] > 58000, f"étape {m['i'] + 1} {m['mot']}, pause {m['pause']}, arrêt armé {m['arret']}, reste {m['reste_ms']:.0f} ms, boutons {boutons(p)}")
        if ecart == 0: s.cap('c2-I1-apres-double-serie-suivante')
        double(p, '#btn-min-arreter', ecart); m = s.m()
        note(L, f'I1 {e} sur « Arrêter » : la confirmation est demandée, le match n\'est pas arrêté', m is not None and m['arret'] and ecran(s) == 'plein écran' and boutons(p)[-1] == "Confirmer l'arrêt", f"écran : {ecran(s)}, boutons {boutons(p)}")
        # la demande se désarme seule
        t0 = time.time(); duree = None
        for _ in range(40):
            p.wait_for_timeout(200)
            if not s.m()['arret']: duree = time.time() - t0 + 0.45; break
        note(L, f'I1 « Confirmer l\'arrêt » se désarme seul au bout de 4 s environ ({e})', duree is not None and 3.3 <= duree <= 5.2 and boutons(p)[-1] == 'Arrêter', f'désarmé après {duree:.1f} s environ' if duree else 'toujours armé après 8 s')
        # … et à l'étape suivante
        m = s.m(); s.avancer(int(m['reste_ms']) - 1500); p.wait_for_timeout(450); p.tap('#btn-min-arreter'); p.wait_for_timeout(80); arme = s.m()['arret']
        s.avancer(1700); p.wait_for_timeout(60); m = s.m()
        note(L, f'I1 « Confirmer l\'arrêt » armé 1,5 s avant un changement d\'étape : désarmé à l\'étape suivante ({e})', arme and m['mot'] == 'ATTENTION' and not m['arret'] and boutons(p)[-1] == 'Arrêter', f"armé {arme} ; à l'étape {m['mot']} : armé {m['arret']}, boutons {boutons(p)}")
        # dernier stop : « Voir le résultat » puis « Garder »
        s.jusqua(lambda m: m['mot'] == 'STOP' and m['i'] == m['n'] - 1)
        if p.query_selector('#btn-gongs-valider'): s.valider()
        double(p, '#btn-min-suite', ecart); p.wait_for_timeout(300)
        nb = len(s.bd()['magasins']['matchs'])
        note(L, f'I1 {e} sur « Voir le résultat » : résultat affiché, rien de gardé ni de jeté', ecran(s) == 'résultat' and nb == 0 and s.texte('#btn-match-jeter') == 'Ne pas garder', f"écran : {ecran(s)}, matchs {nb}, bouton du bas : {s.texte('#btn-match-jeter')}")
        if ecran(s) == 'résultat':
            double(p, '#btn-match-garder', ecart); p.wait_for_timeout(500)
        nb = len(s.bd()['magasins']['matchs'])
        note(L, f'I1 {e} sur « Garder ce match » : un seul match, retour à la liste, aucune feuille ouverte par le second toucher', nb == 1 and ecran(s) == 'liste', f'{nb} match(s), écran : {ecran(s)}, adresse {p.evaluate("location.hash")}')
        note(L, f'I1 {e} : console', not s.logs, s.logs[:4])
        s.fermer()

    # Trois touchers (doigt qui rebondit deux fois) et l'arrêt en deux vrais touchers
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.valider()
    i0 = s.m()['i']; double(p, '#btn-min-suite', 110, n=3); m = s.m()
    note(L, 'I1 trois touchers à 110 ms sur « Série suivante » : chargement, ni pause ni arrêt armé', m['i'] == i0 + 1 and not m['pause'] and not m['arret'], f"étape {m['mot']}, pause {m['pause']}, arrêt armé {m['arret']}")
    double(p, '#btn-min-arreter', 110, n=3); m = s.m()
    note(L, 'I1 trois touchers à 110 ms sur « Arrêter » : confirmation demandée, match toujours en cours', m is not None and m['arret'] and ecran(s) == 'plein écran', ecran(s))
    p.wait_for_timeout(600); p.tap('#btn-min-arreter'); p.wait_for_selector('#btn-match-garder')
    note(L, 'arrêt voulu : « Arrêter », puis « Confirmer l\'arrêt » une demi-seconde plus tard : le match s\'arrête (résultat, arrêté avant la fin)', 'match arrêté avant la fin' in s.texte('main'), s.texte('main')[:160])
    # second toucher lent (450 ms) : ce n'est plus un rebond
    p.wait_for_timeout(450); p.tap('#btn-match-jeter'); p.wait_for_timeout(450); p.tap('#btn-match-jeter'); p.wait_for_selector('#liste-epreuves'); s.sans_voile()
    s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.valider()
    double(p, '#btn-min-suite', 450); m = s.m()
    note(L, 'second toucher 450 ms après « Série suivante » (voulu, hors garde) : il tombe sur « Pause »', 'constat', f"pause {m['pause']}, écran : mot « {s.texte('#min-mot')} », détail « {s.texte('#min-detail')} »")
    s.fermer()

    # ---------- M9 : gestes qui effacent ----------
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs', tombes=None); s.gongs([0, 1]); s.valider()
    p.reload(); p.wait_for_selector('#match-interrompu')
    p.tap('#btn-match-abandonner'); p.wait_for_timeout(150); t1 = s.texte('#btn-match-abandonner'); la = s.reglage('match_en_cours') is not None
    p.wait_for_timeout(450); p.tap('#btn-match-abandonner'); p.wait_for_timeout(400)
    note(L, 'M9 « Abandonner ce match » : deux touchers (le premier demande « Confirmer l\'abandon »)', t1 == "Confirmer l'abandon" and la and s.reglage('match_en_cours') is None and s.texte('#minuteur-annonce') == 'Match abandonné.', f'après le premier : « {t1} », match encore là : {la} ; après le second : {s.texte("#minuteur-annonce")}')
    # toucher double sur ces demandes de confirmation
    for ecart in (0, 150):
        s.sans_voile(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.gongs([0]); s.valider()
        p.reload(); p.wait_for_selector('#match-interrompu')
        double(p, '#btn-match-abandonner', ecart)
        reste = s.reglage('match_en_cours') is not None
        note(L, f'M9 toucher double ({"collé" if not ecart else "à 150 ms"}) sur « Abandonner ce match » : le match (1 série notée) est-il encore là ?', reste, f"match en attente encore là : {reste} ; écran : {s.texte('#btn-match-abandonner') or s.texte('#minuteur-annonce')}")
        if reste: p.wait_for_timeout(450); p.tap('#btn-match-abandonner'); p.wait_for_timeout(300)
        if s.reglage('match_en_cours') is not None: p.wait_for_timeout(450); p.tap('#btn-match-abandonner'); p.wait_for_timeout(300)
    for ecart in (0, 150):
        s.sans_voile(); s.demarrer_epreuve('821'); s.finir(tombes=[0, 1, 2])
        double(p, '#btn-match-jeter', ecart); p.wait_for_timeout(300)
        la = ecran(s) == 'résultat'
        note(L, f'M9 toucher double ({"collé" if not ecart else "à 150 ms"}) sur « Ne pas garder » : le résultat (4 séries notées) est-il encore à l\'écran ?', la, f"écran : {ecran(s)} ; {s.texte('#btn-match-jeter') or s.texte('#minuteur-annonce')}")
        if la: p.wait_for_timeout(450); p.tap('#btn-match-jeter'); p.wait_for_timeout(300)
        if ecran(s) == 'résultat': p.wait_for_timeout(450); p.tap('#btn-match-jeter'); p.wait_for_timeout(300)
        p.wait_for_selector('#liste-epreuves')
    s.sans_voile(); s.demarrer_epreuve('821'); s.finir()
    p.tap('#btn-match-jeter'); p.wait_for_timeout(150); t1 = s.texte('#btn-match-jeter'); la = ecran(s) == 'résultat'
    p.wait_for_timeout(450); p.tap('#btn-match-jeter'); p.wait_for_selector('#liste-epreuves')
    note(L, 'M9 « Ne pas garder » : deux touchers (le premier demande « Confirmer : ne pas garder »)', t1 == 'Confirmer : ne pas garder' and la and not s.bd()['magasins']['matchs'] and s.texte('#minuteur-annonce') == 'Match non gardé.' and s.reglage('match_en_cours') is None, f'« {t1} » puis « {s.texte("#minuteur-annonce")} »')
    # son importé
    s.sans_voile(); p.tap('#btn-sons'); p.wait_for_selector('#son-fichier'); p.set_input_files('#son-fichier', TMP + 'sons/sifflet.wav'); p.wait_for_selector('[data-action^="oter:"]')
    sel = '[data-action^="oter:"]'
    p.tap(sel); p.wait_for_timeout(150); t1 = s.texte(sel); la = len(s.reglage('sons') or [])
    p.wait_for_timeout(450); p.tap(sel); p.wait_for_timeout(400)
    note(L, 'M9 suppression d\'un son importé : deux touchers (le premier demande « Confirmer »)', t1 == 'Confirmer' and la == 1 and not (s.reglage('sons') or []) and s.feuille_ouverte(), f'« {t1} », sons après le premier : {la}, après le second : {len(s.reglage("sons") or [])}')
    for ecart in (0, 150):
        p.set_input_files('#son-fichier', TMP + 'sons/sifflet.wav'); p.wait_for_selector(sel)
        double(p, sel, ecart); n = len(s.reglage('sons') or [])
        note(L, f'M9 toucher double ({"collé" if not ecart else "à 150 ms"}) sur « Supprimer » un son : le son est-il encore là ?', n == 1, f'{n} son(s) restant(s)')
        if n: p.wait_for_timeout(450); p.tap(sel); p.wait_for_timeout(300)
        if len(s.reglage('sons') or []): p.wait_for_timeout(450); p.tap(sel); p.wait_for_timeout(300)
    p.tap('.feuille [data-action="fermer"]'); s.sans_voile()
    note(L, 'M9 : console', not s.logs, s.logs[:4])
    s.fermer()

    # ---------- Simplicité du plein écran et du résultat, M13 ----------
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('830')
    p.wait_for_timeout(100); a = s.audio(); j = s.sons(); ou0 = s.texte('#min-ou')
    note(L, 'simplicité : un bip au début de la préparation', len(a) == 1 and round(a[0]['hz']) == 880 and a[0]['etat'] == 'running' and j[0]['ok'] and j[0]['son'] == 'bip-court', f'audio : {[(round(x["hz"]), x["etat"]) for x in a]} ; journal : {j[:1]}')
    vus = {0: ou0}
    def suivre():
        m = s.m()
        if m: vus[m['i']] = s.texte('#min-ou')
    for _ in range(80):
        m = s.m()
        if m is None or (m['mot'] == 'STOP' and m['attente'] == 'gongs'): suivre(); break
        suivre()
        if m['attente'] is None:
            if p.query_selector('#btn-min-passer'): p.wait_for_timeout(400); p.tap('#btn-min-passer')
            else: s.avancer(int(m['reste_ms']) + 60)
        else: s.suite()
        p.wait_for_timeout(30)
    att = {0: 'Épreuve 830 · préparation', 1: 'Épreuve 830 · série 1 sur 6', 2: 'Épreuve 830 · série 1 sur 6', 3: 'Épreuve 830 · série 1 sur 6', 4: 'Épreuve 830 · série 2 sur 6', 6: 'Épreuve 830 · série 2 sur 6', 7: 'Épreuve 830 · série 3 sur 6', 8: 'Épreuve 830 · série 3 sur 6', 9: 'Épreuve 830 · série 3 sur 6', 10: 'Épreuve 830 · série 3 sur 6'}
    note(L, 'simplicité : la ligne du haut dit « préparation » puis « série 3 sur 6 », plus « étape 9 sur 23 »', all(vus.get(k) == v for k, v in att.items()) and not any('étape' in (v or '') for v in vus.values()), vus)
    s.gongs([0, 1, 2]); s.valider(); s.suite(); p.wait_for_timeout(100)
    s.jusqua(lambda m: m['mot'] == 'TIREZ'); s.avancer(5000); p.wait_for_timeout(420); p.tap('#btn-min-pause'); p.wait_for_timeout(100)
    pa = p.evaluate("({ mot: document.getElementById('min-mot').textContent, detail: document.getElementById('min-detail').textContent, cl: document.getElementById('minuteur-cours').className, temps: document.getElementById('min-temps').textContent })")
    s.cap('c2-pause')
    note(L, 'simplicité : en pause, l\'écran dit de ne pas tirer', pa['mot'] == 'PAUSE' and 'ne tire pas' in pa['detail'] and 'pause' in pa['cl'], pa)
    p.wait_for_timeout(420); p.tap('#btn-min-reprendre'); p.wait_for_timeout(80); d2 = s.texte('#min-detail')
    note(L, 'simplicité : à la reprise, le détail de la série revient', 'Vitesse 20 s' in d2 and 'pause' not in d2, d2)
    s.finir(tombes=[0, 1])        # séries sur gongs : 3, 2, 2, 2 = 9 gongs
    tot = s.texte('#match-total'); det = s.texte('#match-detail'); s.cap('c2-resultat-830', pleine=True)
    note(L, 'simplicité : le total se lit avant « Garder ce match » (45 sur 200, précision à saisir)', tot == '45 sur 200' and 'Gongs : 9 tombés sur 20, soit 45 points.' in det and 'Précision : à saisir, sur 100.' in det, f'{tot} | {det}')
    p.fill('#match-precision', '87'); p.wait_for_timeout(80); tot2 = s.texte('#match-total'); det2 = s.texte('#match-detail')
    p.fill('#match-precision', '101'); p.wait_for_timeout(80); tot3 = s.texte('#match-total'); det3 = s.texte('#match-detail')
    note(L, 'simplicité : le total suit la précision saisie (87 → 132 sur 200) ; une saisie fausse (101) n\'entre pas dans le total', tot2 == '132 sur 200' and 'Précision : 87 sur 100.' in det2 and tot3 == '45 sur 200', f'{tot2} | {det2} || avec 101 : {tot3} | {det3}')
    note(L, 'simplicité : phrases du résultat (plus de « Score de l\'épreuve : sur 200. » ni de « gongs tombés sur 20 notés »)', 'Score de l' not in s.texte('main') and 'notés.' not in det, s.texte('main')[:330])
    # M13 : corriger les gongs sur le résultat
    lab = p.evaluate("[...document.querySelectorAll('#match-series [data-pas]')].map(b => b.getAttribute('aria-label'))")
    tailles = p.evaluate("[...document.querySelectorAll('#match-series [data-pas]')].map(b => { const r = b.getBoundingClientRect(); return Math.round(Math.min(r.width, r.height)); })")
    p.fill('#match-precision', '87')
    moins = '#match-series [data-rang="0"][data-pas="-1"]'; plus = '#match-series [data-rang="2"][data-pas="1"]'
    p.tap(moins); p.wait_for_timeout(60); l0 = s.texte('#match-series-0'); t0 = s.texte('#match-total')
    for _ in range(5): p.tap(moins)
    p.wait_for_timeout(60); l0b = s.texte('#match-series-0')
    for _ in range(7): p.tap(plus)
    p.wait_for_timeout(60); l2 = s.texte('#match-series-2'); t2 = s.texte('#match-total'); d2 = s.texte('#match-detail')
    # séries : 0, 2, 5, 2 = 9 gongs = 45 ; + 87 = 132
    note(L, 'M13 résultat : « moins » et « plus » par série, bornés de 0 à 5, le total suit', l0 == '2 gongs sur 5, 10 points' and t0 == '127 sur 200' and l0b == '0 gong sur 5, 0 point' and l2 == '5 gongs sur 5, 25 points' and t2 == '132 sur 200' and 'Gongs : 9 tombés sur 20' in d2 and min(tailles) >= 44, f'{l0} ({t0}) → {l0b} ; série 3 : {l2} ; total {t2} ; {d2} ; boutons de {min(tailles)} px au moins ; noms : {lab[:2]}')
    s.cap('c2-M13-resultat-corrige', pleine=True)
    # rechargement sur le résultat après correction : la correction est-elle gardée ?
    p.reload(); p.wait_for_selector('#btn-match-reprendre'); ban = s.texte('#match-interrompu'); p.tap('#btn-match-reprendre'); p.wait_for_selector('#btn-match-garder')
    apres = [s.texte(f'#match-series-{k}') for k in range(4)]
    note(L, 'M13 page rechargée sur le résultat après correction des gongs : la correction est-elle encore là ?', apres[0].startswith('0 gong') and apres[2].startswith('5 gongs'), f'{apres} ; bannière : {ban}')
    for k, n in ((0, 3), (2, 2)):   # je remets 0 et 5 par les boutons
        cur = int(s.texte(f'#match-series-{k}').split(' ')[0]); cible_n = 0 if k == 0 else 5
        for _ in range(abs(cur - cible_n)): p.tap(f'#match-series [data-rang="{k}"][data-pas="{1 if cible_n > cur else -1}"]')
    p.fill('#match-precision', '87'); p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); mm = s.bd()['magasins']['matchs'][0]
    note(L, 'M13 match gardé après correction : séries 0, 2, 5, 2 gongs, total 132, 35 coups', [sum(x['tombes']) for x in mm['series']] == [0, 2, 5, 2] and mm['total'] == 132 and mm['coups'] == 35 and '132 sur 200' in s.texte('#liste-matchs'), f"{[sum(x['tombes']) for x in mm['series']]} total {mm['total']} | {s.texte('#minuteur-annonce')}")
    # M13 : dans « Mes matchs »
    s.sans_voile(); p.tap('[data-match]'); p.wait_for_selector('#fiche-match-total'); t0 = s.texte('#fiche-match-total'); s.cap('c2-M13-fiche-match')
    p.tap('#fiche-match-series [data-rang="0"][data-pas="1"]'); p.tap('#fiche-match-series [data-rang="0"][data-pas="1"]'); p.tap('#fiche-match-series [data-rang="3"][data-pas="-1"]'); p.wait_for_timeout(60)
    t1 = s.texte('#fiche-match-total'); l = [s.texte(f'#fiche-match-series-{k}') for k in range(4)]
    p.tap('.feuille [data-action="fermer"]'); s.sans_voile(); sans = [sum(x['tombes']) for x in s.bd()['magasins']['matchs'][0]['series']]
    p.tap('[data-match]'); p.wait_for_selector('#fiche-match-total'); t_rouvert = s.texte('#fiche-match-total')
    p.tap('#fiche-match-series [data-rang="0"][data-pas="1"]'); p.tap('#fiche-match-series [data-rang="0"][data-pas="1"]'); p.tap('#fiche-match-series [data-rang="3"][data-pas="-1"]')
    p.fill('#fiche-match-precision', '90'); p.wait_for_timeout(60); t2 = s.texte('#fiche-match-total')
    p.tap('.feuille [data-action="garder"]'); s.sans_voile(); mm = s.bd()['magasins']['matchs'][0]
    note(L, 'M13 « Mes matchs » : gongs corrigés série par série, total à jour avant d\'enregistrer ; « Fermer » sans enregistrer ne change rien', t0 == '132 sur 200' and t1 == '137 sur 200' and sans == [0, 2, 5, 2] and t_rouvert == '132 sur 200', f'{t0} → {t1} ({l}) ; fermé sans enregistrer : {sans}, rouvert : {t_rouvert}')
    note(L, 'M13 « Mes matchs » : enregistré, séries 2, 2, 5, 1 gongs et précision 90 = 140 sur 200', [sum(x['tombes']) for x in mm['series']] == [2, 2, 5, 1] and mm['precision'] == 90 and mm['total'] == 140 and t2 == '140 sur 200' and '140 sur 200' in s.texte('#liste-matchs') and mm['coups'] == 35, f"{[sum(x['tombes']) for x in mm['series']]} précision {mm['precision']} total {mm['total']} | {s.texte('#minuteur-annonce')}")
    note(L, 'M13 la correction garde le nombre de gongs, pas lesquels (les premiers de la série sont cochés)', 'constat', f"série 1 après correction : {mm['series'][0]['tombes']}")
    note(L, 'simplicité et M13 : console', not s.logs, s.logs[:4])
    s.fermer()

    # ---------- Bouton retour du navigateur en plein match ----------
    s = S(pw); p = s.ouvrir('#/cible'); p.wait_for_selector('[data-cible="c50"]'); p.tap('[data-cible="c50"]'); p.wait_for_selector('#btn-essai')
    p.tap('nav.onglets a[href="#/minuteur"]'); p.wait_for_selector('#liste-epreuves'); s.demarrer_epreuve('821')
    adr = p.evaluate('location.hash'); s.avancer(8000)
    p.go_back(); p.wait_for_timeout(500); e1 = s.etat(); ban = s.texte('#match-interrompu'); ann = s.texte('#minuteur-annonce')
    n0 = len(s.sons()); s.avancer(400000); n1 = len(s.sons())
    note(L, 'bouton retour pendant la préparation (aucun coup tiré) : on arrive sur la liste du minuteur, rien à reprendre, plus aucun son', adr == '#/minuteur/cours' and e1['route'] == '#/minuteur' and p.query_selector('#liste-epreuves') is not None and ban is None and s.reglage('match_en_cours') is None and n1 == n0, f"adresse du plein écran {adr} ; après retour : {e1['route']}, bannière : {ban}, annonce : {ann}, sons ensuite : {n1 - n0}")
    s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.gongs([0, 5]); s.valider(); s.suite(); p.wait_for_timeout(100); s.avancer(20000)
    p.go_back(); p.wait_for_timeout(500); e1 = s.etat(); ban = s.texte('#match-interrompu'); ann = s.texte('#minuteur-annonce')
    n0 = len(s.sons()); s.avancer(200000); n1 = len(s.sons())
    note(L, 'bouton retour en plein match (20 coups, 1 série notée) : liste du minuteur, le match attend, on sait où il reprendra', e1['route'] == '#/minuteur' and ban is not None and '1 série sur gongs notée' in ban and 'Reprise au chargement' in ban and n1 == n0, f'{ban} | annonce : {ann}')
    s.cap('c2-retour-en-plein-match')
    p.go_forward(); p.wait_for_timeout(500); e2 = s.etat()
    note(L, 'bouton « suivant » ensuite : on reste sur la liste (pas d\'écran vide)', e2['route'] == '#/minuteur' and p.query_selector('#match-interrompu') is not None and p.query_selector('#minuteur-cours') is None, f"route {e2['route']}, adresse {p.evaluate('location.hash')}")
    p.tap('#btn-match-reprendre'); p.wait_for_selector('#minuteur-cours'); p.wait_for_timeout(450); m = s.m()
    note(L, 'reprise après le bouton retour : chargement de la série suivante, 20 coups, gongs gardés', m['mot'] == 'CHARGEZ' and m['coups'] == 20 and len(m['series']) == 1 and sum(m['series'][0]['tombes']) == 2, f"étape {m['i'] + 1} {m['mot']} ({m['detail']}), {m['coups']} coups")
    s.finir(); p.fill('#match-precision', '') if p.query_selector('#match-precision') else None
    p.tap('#btn-match-garder'); p.wait_for_selector('#liste-matchs'); adr2 = p.evaluate('location.hash')
    p.go_back(); p.wait_for_timeout(500); e3 = s.etat()
    note(L, 'après « Garder », retour sur la liste à l\'adresse du minuteur ; le bouton retour ramène ensuite à l\'onglet d\'avant (Tir), pas dans le match', adr2 == '#/minuteur' and e3['route'] == '#/tir' and p.query_selector('#minuteur-cours') is None, f"après garder : {adr2} ; après retour : {e3['route']}")
    # programme libre : retour
    p.go_forward(); p.wait_for_selector('#liste-epreuves'); s.sans_voile()
    p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Retour'); p.tap('.feuille [data-action="garder"]'); s.sans_voile(); p.wait_for_selector('[data-programme]')
    p.tap('[data-programme]'); p.wait_for_selector('.feuille [data-action="demarrer"]'); p.tap('.feuille [data-action="demarrer"]'); p.wait_for_selector('#minuteur-cours'); s.avancer(8000)
    p.go_back(); p.wait_for_timeout(500)
    note(L, 'bouton retour pendant un programme libre : liste du minuteur, « Minuteur arrêté. »', s.etat()['route'] == '#/minuteur' and s.texte('#minuteur-annonce') == 'Minuteur arrêté.', s.texte('#minuteur-annonce'))
    note(L, 'bouton retour : console', not s.logs, s.logs[:4])
    s.fermer()
sauver('c2-lot1a-resultats.json')
