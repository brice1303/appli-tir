# CINQUIÈME CONTRÔLE (repris du quatrième), lot 8 : C3-D4 ailleurs dans l'appli. Touche Entrée tenue enfoncée sur des boutons hors du minuteur.
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
B = charger('c5b4', 'c5-outils-b4.py')
from c5b4 import *
L = '8'
def maintenir(p, sel, duree=1200, delai=500, cadence=33, touche='Enter'):
    """Touche enfoncée et tenue : le navigateur répète l'appui. Rend le nombre d'appuis envoyés."""
    p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(420); p.focus(sel); n = 1
    p.keyboard.down(touche); t0 = time.time(); p.wait_for_timeout(delai)
    while (time.time() - t0) * 1000 < duree: p.keyboard.down(touche); n += 1; p.wait_for_timeout(cadence)
    p.keyboard.up(touche); p.wait_for_timeout(450); return n
def propre(s): return [x for x in s.logs if 'blocked by Playwright' not in x]
with sync_playwright() as pw:
    # tir : « Annuler »
    s = S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.essai_pret(); s.tirer(4); n = maintenir(p, '#btn-defaire'); r = len(s.etat()['tir']['impacts'])
    note(L, f'C3-D4 tir simulé, 4 impacts, Entrée MAINTENUE 1 200 ms sur « Annuler » ({n} appuis répétés) : un seul impact retiré', r == 3, f'{r} impacts restants')
    p.keyboard.press('Enter'); p.wait_for_timeout(300); r2 = len(s.etat()['tir']['impacts'])
    note(L, 'tir simulé : Entrée frappée de nouveau ensuite (voulu) : un impact de plus retiré', r2 == 2, f'{r2} impacts restants')
    # tir : « Terminer » tenu : une seule série gardée, et rien ne s'enchaîne sur l'écran du résultat
    n = maintenir(p, '#btn-terminer', duree=1500); bd = s.base_de_donnees()['magasins']; h = p.evaluate('location.hash'); f = p.inner_text('.voile #feuille-titre') if p.query_selector('.voile') else None
    note(L, f'C3-D4 tir simulé, Entrée MAINTENUE 1 500 ms sur « Terminer » ({n} appuis répétés) : une série gardée, résultat affiché, aucune feuille ouverte derrière', len(bd['series']) == 1 and h.startswith('#/serie/') and f is None, f'{len(bd["series"])} série(s) ; écran {h[:8]} ; feuille : {f}')
    # résultat : « Supprimer » tenu : la feuille s'ouvre, la série reste
    n = maintenir(p, '#btn-supprimer', duree=1500); bd = s.base_de_donnees()['magasins']; f = p.inner_text('.voile #feuille-titre') if p.query_selector('.voile') else None
    note(L, f'C3-D4 résultat, Entrée MAINTENUE 1 500 ms sur « Supprimer » ({n} appuis répétés) : la question est posée, la série est toujours là', len(bd['series']) == 1 and f == 'Supprimer cette série ?', f'{len(bd["series"])} série(s) ; feuille : {f}')
    p.keyboard.press('Escape'); p.wait_for_function("!document.querySelector('.voile')")
    # accueil : « Changer de cible » tenu : la liste s'affiche, la cible ne change pas
    s.aller('#/tir', '#btn-changer-cible'); n = maintenir(p, '#btn-changer-cible', duree=1500); e = s.etat()
    note(L, f'C3-D4 accueil, Entrée MAINTENUE 1 500 ms sur « Changer de cible » ({n} appuis répétés) : la liste est affichée, la cible n\'a pas changé', (e['route'], e['cible']) == ('#/cible', 'c50'), (e['route'], e['cible']))
    # Matériel : « Ajouter une arme » tenu : une feuille, vide, rien d'enregistré
    s.aller('#/materiel', '#btn-arme-ajouter'); n = maintenir(p, '#btn-arme-ajouter', duree=1500); f = p.inner_text('.voile #feuille-titre') if p.query_selector('.voile') else None; bd = s.base_de_donnees()['magasins']
    err = p.evaluate("[...document.querySelectorAll('.feuille .erreur, .feuille [role=alert]')].filter(e => !e.hidden && e.textContent.trim()).map(e => e.textContent.trim())")
    note(L, f'C3-D4 Matériel, Entrée MAINTENUE 1 500 ms sur « Ajouter une arme » ({n} appuis répétés) : la feuille est ouverte, aucune arme enregistrée, aucun message d\'erreur', f == 'Nouvelle arme' and not bd['armes'] and not err, f'feuille : {f} ; armes : {len(bd["armes"])} ; messages : {err}')
    note(L, 'Entrée maintenue, tir et Matériel : console', not propre(s), propre(s)[:3]); s.fermer()
    # photo : « Annuler » tenu, « plus » tenu (se répète, voulu)
    s = S(pw, service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.donner('/tmp/ce-b4/photos/doubles_5.6_noir_1.png'); p.wait_for_timeout(300); ph = s.photo(); n0 = len(ph['impacts'])
    for m in (ph['impacts'][0], ph['impacts'][5], ph['impacts'][9]): s.toucher_mm(m['xMm'], m['yMm']); p.wait_for_timeout(400)
    n1 = len(s.photo()['impacts']); n = maintenir(p, '#btn-photo-annuler'); n2 = len(s.photo()['impacts'])
    note(L, f'C3-D4 photo, trois ronds retirés, Entrée MAINTENUE 1 200 ms sur « Annuler » ({n} appuis répétés) : un seul geste annulé', n1 == n0 - 3 and n2 == n0 - 2, f'{n0} → {n1} → {n2}')
    p.fill('#photo-coups', '10'); n = maintenir(p, '#btn-coups-plus', duree=1000); v = p.input_value('#photo-coups')
    note(L, f'photo, Entrée maintenue 1 000 ms sur « Un coup de plus » ({n} appuis répétés) : le nombre monte à chaque répétition (voulu)', int(v) > 12, f'10 → {v}')
    n = maintenir(p, '#btn-photo-valider', duree=1500); bd = s.base_de_donnees()['magasins']; h = p.evaluate('location.hash'); f = p.inner_text('.voile #feuille-titre') if p.query_selector('.voile') else None
    note(L, f'C3-D4 photo, Entrée MAINTENUE 1 500 ms sur « Valider » ({n} appuis répétés) : une série gardée, résultat affiché, aucune feuille ouverte derrière', len(bd['series']) == 1 and h.startswith('#/serie/') and f is None, f'{len(bd["series"])} série(s) ; écran {h[:8]} ; feuille : {f}')
    note(L, 'Entrée maintenue, photo : console', not propre(s), propre(s)[:3]); s.fermer()
    sauver('c5-lot8-resultats.json')
