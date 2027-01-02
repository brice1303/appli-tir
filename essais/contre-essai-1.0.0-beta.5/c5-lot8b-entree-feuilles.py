# CINQUIÈME CONTRÔLE (repris du quatrième), lot 8b : Entrée tenue enfoncée sur un bouton qui ouvre une feuille avec des champs. Les répétitions arrivent-elles dans le champ ?
import sys, importlib.util, time
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
B = charger('c5b4', 'c5-outils-b4.py')
O = charger('c5o', 'c5-outils.py')
from c5b4 import *
L = '8b'
def maintenir(p, sel, duree=1500, delai=500, cadence=33, touche='Enter'):
    p.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')"); p.wait_for_timeout(420); p.focus(sel); n = 1
    p.keyboard.down(touche); t0 = time.time(); p.wait_for_timeout(delai)
    while (time.time() - t0) * 1000 < duree: p.keyboard.down(touche); n += 1; p.wait_for_timeout(cadence)
    p.keyboard.up(touche); p.wait_for_timeout(450); return n
ETAT = """() => ({ feuille: document.querySelector('.voile #feuille-titre') ? document.querySelector('.voile #feuille-titre').textContent : null,
  messages: [...document.querySelectorAll('.feuille .erreur, .feuille [role=alert]')].filter(e => !e.hidden && e.textContent.trim()).map(e => e.textContent.trim()),
  curseur: document.activeElement === document.body ? 'page' : (document.activeElement.id || document.activeElement.tagName) })"""
def compte(s): bd = s.base_de_donnees()['magasins']; return {k: len(bd[k]) for k in ('armes', 'munitions', 'carnet_tirs', 'minuteur_programmes', 'matchs')}
with sync_playwright() as pw:
    s = S(pw, jour='2026-12-29T10:00:00', service_workers='block'); p = s.ouvrir(); s.choisir('c50'); s.aller('#/materiel', '#btn-arme-ajouter'); vus = {}
    for nom, sel in (('Ajouter une arme', '#btn-arme-ajouter'), ('Ajouter un lot', '#btn-lot-ajouter'), ('Ajouter une séance', '#btn-seance-ajouter')):
        avant = compte(s); n = maintenir(p, sel); e = p.evaluate(ETAT); apres = compte(s); vus[nom] = dict(appuis=n, **e, enregistre={k: apres[k] - avant[k] for k in apres if apres[k] != avant[k]})
        if p.query_selector('.voile'): p.keyboard.press('Escape')
        p.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')")
    note(L, 'Matériel, Entrée MAINTENUE 1 500 ms sur « Ajouter une arme », « Ajouter un lot », « Ajouter une séance » : rien n\'est enregistré', all(not v['enregistre'] for v in vus.values()), vus)
    note(L, 'Matériel, mêmes gestes : la feuille qui s\'ouvre n\'affiche aucun message d\'erreur avant que le tireur ait écrit quoi que ce soit', all(not v['messages'] for v in vus.values()), {k: v['messages'] for k, v in vus.items()})
    # fiches existantes : une arme, une séance ; Entrée tenue sur leur ligne
    s.arme('Carabine', '0.25|moa', '25', '5.6'); s.feuille_fermee(); s.seance('2026-11-02', True, 'Stand', ''); s.feuille_fermee(); avant = s.base_de_donnees()['magasins']; vus = {}
    for nom, sel in (('ligne d\'une arme', '[data-arme]'), ('ligne d\'une séance', '[data-seance]')):
        n = maintenir(p, sel); e = p.evaluate(ETAT); vus[nom] = dict(appuis=n, **e)
        if p.query_selector('.voile'): p.keyboard.press('Escape')
        p.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')")
    apres = s.base_de_donnees()['magasins']
    note(L, 'Matériel, Entrée MAINTENUE 1 500 ms sur la ligne d\'une arme puis d\'une séance déjà enregistrées : les fiches ne changent pas, aucune en double', apres['armes'] == avant['armes'] and apres['carnet_tirs'] == avant['carnet_tirs'], vus)
    note(L, 'Matériel, mêmes gestes : la fiche reste ouverte pour être lue (elle ne se referme pas toute seule)', all(v['feuille'] for v in vus.values()), {k: v['feuille'] for k, v in vus.items()})
    note(L, 'Entrée maintenue sur les feuilles du Matériel : console', not [x for x in s.logs if 'blocked by Playwright' not in x], s.logs[:3]); s.fermer()
    # minuteur : ligne d'une épreuve, « Nouveau programme »
    s = O.S(pw, horloge=False); p = s.ouvrir(); vus = {}
    for nom, sel in (('épreuve 830', '[data-epreuve="830"]'), ('Nouveau programme', '#btn-programme-ajouter')):
        n = maintenir(p, sel); e = p.evaluate(ETAT); vus[nom] = dict(appuis=n, **e, en_cours=p.query_selector('#minuteur-cours') is not None, programmes=len(s.bd()['magasins']['minuteur_programmes']))
        if p.query_selector('.voile'): p.keyboard.press('Escape')
        p.wait_for_function("!document.querySelector('.voile') && !document.querySelector('.sourd')")
    note(L, 'Minuteur, Entrée MAINTENUE 1 500 ms sur la ligne de l\'épreuve 830 puis sur « Nouveau programme » : aucune épreuve lancée, aucun programme enregistré', all(not v['en_cours'] and not v['programmes'] for v in vus.values()), vus)
    note(L, 'Minuteur, mêmes gestes : aucun message d\'erreur sur la feuille qui s\'ouvre', all(not v['messages'] for v in vus.values()), {k: v['messages'] for k, v in vus.items()})
    note(L, 'Entrée maintenue sur les feuilles du minuteur : console', not s.logs, s.logs[:3]); s.fermer()
    sauver('c5-lot8b-resultats.json')
