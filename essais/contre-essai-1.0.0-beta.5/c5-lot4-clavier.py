# CINQUIÈME CONTRÔLE (repris du quatrième) (repris du troisième), lot 4 : le clavier, que le voile ne concerne pas. Touche Entrée frappée deux fois (0, 100, 150, 300 ms), puis maintenue
# (répétition automatique : première répétition après 500 ms, puis une toutes les 33 ms), sur « Passer cette attente », « Valider », des confirmations.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
charger('c5o', 'c5-outils.py')
from c5o import *
L = '4'
NOM = {0: 'collées', 100: 'à 100 ms', 150: 'à 150 ms', 300: 'à 300 ms'}
def frapper(p, sel, ecarts, touche='Enter'):
    p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(420); p.focus(sel); p.keyboard.press(touche)
    for e in ecarts:
        if e: p.wait_for_timeout(e)
        p.keyboard.press(touche)
    p.wait_for_timeout(300)
def maintenir(p, sel, duree=1200, delai=500, cadence=33, touche='Enter'):
    """Touche enfoncée et tenue : le navigateur répète l'appui. Rend le nombre d'appuis envoyés."""
    p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(420); p.focus(sel); n = 1
    p.keyboard.down(touche); t0 = time.time(); p.wait_for_timeout(delai)
    while (time.time() - t0) * 1000 < duree: p.keyboard.down(touche); n += 1; p.wait_for_timeout(cadence)
    p.keyboard.up(touche); p.wait_for_timeout(450); return n
def boutons(p): return p.evaluate("[...document.querySelectorAll('#min-actions button')].map(b => b.textContent)")
ACTIF = "document.activeElement === document.body ? 'page' : (document.activeElement.id || document.activeElement.tagName)"
COCHES = "[...document.querySelectorAll('[data-gong]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => Number(b.dataset.gong)).sort((a, b) => a - b)"

with sync_playwright() as pw:
    # ---------- « Passer cette attente » ----------
    for ident in ('830', '821'):
        for ecart in (0, 100, 150, 300):
            s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident); frapper(p, '#btn-min-passer', [ecart]); m = s.m()
            note(L, f'clavier, épreuve {ident}, Entrée frappée deux fois ({NOM[ecart]}) sur « Passer cette attente » pendant la préparation : chargement, une minute', m['i'] == 1 and m['mot'] == 'CHARGEZ' and m['reste_ms'] > 58500, f"étape {m['i'] + 1} {m['mot']}, reste {m['reste_ms'] / 1000:.1f} s, curseur sur {p.evaluate(ACTIF)}")
            s.fermer()
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('830'); frapper(p, '#btn-min-passer', [450]); m = s.m()
    note(L, 'clavier, Entrée frappée une seconde fois 450 ms après (voulu) : le chargement est passé à son tour', m['i'] == 2, f"étape {m['i'] + 1} {m['mot']}")
    s.fermer()
    for ident in ('830', '821'):
        for duree in (700, 1500):
            s = S(pw); p = s.ouvrir(); s.demarrer_epreuve(ident); n = maintenir(p, '#btn-min-passer', duree=duree); m = s.m(); cl = p.get_attribute('#minuteur-cours', 'class').replace('minuteur-cours ', '')
            if ident == '830' and duree == 700: s.cap('c5-entree-maintenue-830')
            note(L, f'clavier, épreuve {ident}, Entrée MAINTENUE {duree} ms sur « Passer cette attente » pendant la préparation ({n} appuis répétés) : on doit rester au chargement', m['i'] == 1 and m['mot'] == 'CHARGEZ' and not m['pause'], f"étape {m['i'] + 1} {m['mot']}, écran {cl}, pause {m['pause']}, arrêt armé {m['arret']}, reste {None if m['reste_ms'] is None else round(m['reste_ms'] / 1000, 1)} s, sons demandés : {[x['son'] for x in s.sons()]}")
            s.fermer()

    # ---------- « Valider », « Série suivante », gongs ----------
    for ecart in (0, 150, 300):
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.gongs([0, 1, 2]); i0 = s.m()['i']
        frapper(p, '#btn-gongs-valider', [ecart]); m = s.m()
        note(L, f'clavier, Entrée frappée deux fois ({NOM[ecart]}) sur « Valider » : série notée une fois, toujours sur ce « stop »', m['i'] == i0 and m['valide'] and len(m['series']) == 1 and sum(m['series'][0]['tombes']) == 3 and not m['arret'], f"étape {m['i'] + 1} {m['mot']}, validée {m['valide']}, curseur sur {p.evaluate(ACTIF)}")
        frapper(p, '#btn-min-suite', [ecart]); m = s.m()
        note(L, f'clavier, Entrée frappée deux fois ({NOM[ecart]}) sur « Série suivante » : chargement, ni pause ni arrêt armé', m['i'] == i0 + 1 and not m['pause'] and not m['arret'] and m['reste_ms'] > 58500, f"étape {m['i'] + 1} {m['mot']}, pause {m['pause']}")
        s.fermer()
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs'); s.gongs([0, 1, 2]); i0 = s.m()['i']
    n = maintenir(p, '#btn-gongs-valider', duree=1500); m = s.m()
    note(L, f'clavier, Entrée MAINTENUE 1 500 ms sur « Valider » ({n} appuis répétés) : la série est notée et on reste sur ce « stop »', m['i'] == i0 and m['valide'] and not m['pause'], f"étape {m['i'] + 1} {m['mot']} (on était à l'étape {i0 + 1}), validée {m['valide']}, pause {m['pause']}, séries notées {len(m['series'])}, boutons {boutons(p)}")
    s.fermer()
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); s.jusqua(lambda m: m['mot'] == 'STOP' and m['attente'] == 'gongs')
    n = maintenir(p, '[data-gong="5"]', duree=1200); a = p.evaluate(COCHES)
    note(L, f'clavier, Entrée maintenue 1 200 ms sur un gong ({n} appuis répétés) : le gong est coché, une fois', a == [5], f'gongs cochés : {a}')
    p.focus('[data-gong="6"]'); p.keyboard.press('Space'); p.keyboard.press('Space'); p.wait_for_timeout(100); a2 = p.evaluate(COCHES)
    note(L, 'clavier, Espace frappé deux fois sur un gong : coché puis décoché (voulu)', 6 not in a2, f'{a2}')
    s.fermer()

    # ---------- « Arrêter » ----------
    for ecart in (0, 150, 300):
        s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); frapper(p, '#btn-min-arreter', [ecart]); m = s.m()
        note(L, f'clavier, Entrée frappée deux fois ({NOM[ecart]}) sur « Arrêter » : confirmation demandée, minuteur toujours en cours', m is not None and m['arret'], f"en cours : {m is not None}, boutons {boutons(p) if m else None}")
        s.fermer()
    s = S(pw); p = s.ouvrir(); s.demarrer_epreuve('821'); n = maintenir(p, '#btn-min-arreter', duree=1200); m = s.m()
    note(L, f'clavier, Entrée MAINTENUE 1 200 ms sur « Arrêter » ({n} appuis répétés) : le minuteur doit rester en cours', m is not None, f"en cours : {m is not None} ; écran : {'liste, annonce « ' + (s.texte('#minuteur-annonce') or '') + ' »' if p.query_selector('#liste-epreuves') else 'autre'}")
    s.fermer()

    # ---------- Confirmations ----------
    def resultat(s):
        p = s.ouvrir(); s.demarrer_epreuve('821'); s.finir(tombes=[0, 1]); s.ecoute(); p.wait_for_timeout(450); return p
    for ecart in (0, 150, 300):
        s = S(pw); p = resultat(s); frapper(p, '#btn-match-jeter', [ecart]); la = p.query_selector('#btn-match-garder') is not None
        note(L, f'clavier, Entrée frappée deux fois ({NOM[ecart]}) sur « Ne pas garder » : le résultat est toujours là, confirmation demandée', la and s.texte('#btn-match-jeter') == 'Confirmer : ne pas garder', s.texte('#btn-match-jeter') or s.texte('#minuteur-annonce'))
        if la and ecart == 0:
            p.wait_for_timeout(300); p.keyboard.press('Enter'); p.wait_for_selector('#liste-epreuves'); note(L, 'clavier, Entrée une troisième fois, voulue : « Match non gardé. »', s.texte('#minuteur-annonce') == 'Match non gardé.', s.texte('#minuteur-annonce'))
        s.fermer()
    s = S(pw); p = resultat(s); n = maintenir(p, '#btn-match-jeter', duree=1200); la = p.query_selector('#btn-match-garder') is not None
    note(L, f'clavier, Entrée MAINTENUE 1 200 ms sur « Ne pas garder » ({n} appuis répétés) : le résultat de 4 séries doit être encore là', la, f"résultat encore affiché : {la} ; {s.texte('#btn-match-jeter') or s.texte('#minuteur-annonce')}")
    s.fermer()
    s = S(pw); p = resultat(s); frapper(p, '#btn-match-garder', [0, 100]); nb = len(s.bd()['magasins']['matchs'])
    note(L, 'clavier, Entrée frappée trois fois sur « Garder ce match » : un seul match gardé', nb == 1, f'{nb} match(s)')
    s.sans_voile(); p.focus('[data-match]'); p.keyboard.press('Enter'); p.wait_for_selector('.feuille [data-action="supprimer"]')
    frapper(p, '.feuille [data-action="supprimer"]', [150]); nb1 = len(s.bd()['magasins']['matchs'])
    n = maintenir(p, '.feuille [data-action="supprimer"]', duree=1200) if nb1 else 0; nb2 = len(s.bd()['magasins']['matchs'])
    note(L, 'clavier, Entrée frappée deux fois (à 150 ms) sur « Supprimer ce match » : le match est toujours là', nb1 == 1, f'{nb1} match(s)')
    note(L, f'clavier, Entrée MAINTENUE 1 200 ms sur « Confirmer la suppression » d\'un match ({n} appuis répétés)', 'constat', f'matchs restants : {nb2}')
    s.fermer()

    # ---------- Formulaires : Entrée maintenue dans un champ ----------
    s = S(pw); p = s.ouvrir('#/materiel'); p.wait_for_selector('#btn-arme-ajouter'); p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom')
    p.fill('#fiche-arme-nom', 'Ma carabine'); p.select_option('#fiche-arme-clic', '0.25|moa'); p.fill('#fiche-arme-distance', '25')
    n = maintenir(p, '#fiche-arme-nom', duree=1500); bd = s.bd()['magasins']; ouverte = s.feuille_ouverte(); err = p.evaluate("[...document.querySelectorAll('.feuille .erreur')].filter(e => !e.hidden).map(e => e.textContent)")
    note(L, f'clavier, Entrée MAINTENUE 1 500 ms dans le nom d\'une arme ({n} appuis répétés) : une seule arme enregistrée', len(bd['armes']) == 1, f"{[a['nom'] for a in bd['armes']]} ; feuille ouverte à la fin : {ouverte and s.texte('#feuille-titre')} ; messages : {err}")
    s.fermer()
    s = S(pw); p = s.ouvrir(); p.tap('#btn-programme-ajouter'); p.wait_for_selector('#prog-nom'); p.fill('#prog-nom', 'Au clavier')
    n = maintenir(p, '#prog-nom', duree=1500); pr = s.bd()['magasins']['minuteur_programmes']; ec = 'plein écran' if p.query_selector('#minuteur-cours') else ('feuille : ' + s.texte('#feuille-titre') if s.feuille_ouverte() else 'liste')
    note(L, f'clavier, Entrée MAINTENUE 1 500 ms dans le nom d\'un programme ({n} appuis répétés) : un seul programme, et aucun minuteur lancé', len(pr) == 1 and ec != 'plein écran', f"{[x['nom'] for x in pr]} ; écran à la fin : {ec}")
    s.fermer()
    # ---------- Depuis la liste ----------
    s = S(pw); p = s.ouvrir(); p.focus('[data-epreuve="830"]'); p.keyboard.press('Enter'); p.wait_for_selector('.feuille [data-action="demarrer"]')
    n = maintenir(p, '.feuille [data-action="demarrer"]', duree=1500); m = s.m()
    note(L, f'clavier, Entrée MAINTENUE 1 500 ms sur « Démarrer l\'épreuve » ({n} appuis répétés) : l\'épreuve démarre et reste à la préparation', m is not None and m['i'] == 0 and not m['pause'] and not m['arret'], f"étape {m['i'] + 1 if m else None} {m['mot'] if m else None}, curseur sur {p.evaluate(ACTIF)}")
    s.fermer()
sauver('c5-lot4-resultats.json')
