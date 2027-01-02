# QUATRIÈME CONTRÔLE, sonde : Entrée tenue sur « Ajouter une séance » : qu'est-ce qui est enregistré, et au bout de combien de temps ?
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
B = charger('c4b4', 'c4-outils-b4.py')
from c4b4 import *
L = 'sonde'
with sync_playwright() as pw:
    lignes = []
    for repetitions in (0, 1, 2, 5):
        s = S(pw, jour='2026-12-29T10:00:00', service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.aller('#/materiel', '#btn-seance-ajouter'); p.wait_for_function("!document.querySelector('.sourd')"); p.wait_for_timeout(420)
        p.focus('#btn-seance-ajouter'); p.keyboard.down('Enter'); p.wait_for_timeout(500)
        for _ in range(repetitions): p.keyboard.down('Enter'); p.wait_for_timeout(33)
        p.keyboard.up('Enter'); p.wait_for_timeout(500); c = s.base_de_donnees()['magasins']['carnet_tirs']; li = s.listes()
        lignes.append(dict(repetitions=repetitions, feuille=(p.inner_text('.voile #feuille-titre') if p.query_selector('.voile') else None), seances=[{k: v for k, v in x.items() if k in ('date', 'controlee', 'lieu', 'notes')} for x in c], liste=[x['texte'] for x in li['seances']], annonce=li['annonce'], carnet=li['carnet'][:2]))
        s.fermer()
    for l in lignes: print(l)
    note(L, 'Matériel, clavier : Entrée frappée une fois sur « Ajouter une séance » (sans répétition) : la feuille s\'ouvre, rien n\'est enregistré', lignes[0]['feuille'] is not None and not lignes[0]['seances'], lignes[0])
    note(L, 'Matériel, clavier : Entrée tenue une demi-seconde sur « Ajouter une séance », jusqu\'à la première répétition du clavier : aucune séance ne doit être enregistrée sans que le tireur l\'ait décidé', not lignes[1]['seances'], lignes[1])
    note(L, 'Matériel, clavier : Entrée tenue plus longtemps (5 répétitions) : une seule séance au plus', len(lignes[3]['seances']) <= 1, f"{len(lignes[3]['seances'])} séance(s)")
    sauver('c4-sonde-seance-entree-resultats.json')
