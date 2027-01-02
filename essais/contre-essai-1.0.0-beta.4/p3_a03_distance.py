# TROISIÈME CONTRÔLE. Constat A03 du second passage : « 1 000 » (avec une espace) était refusé pour une distance, alors qu'il était accepté pour un stock.
# L'équipe annonce : accepté ; une distance illisible reste refusée. Je vérifie les deux, sur la fiche d'une arme (Matériel) et sur la feuille « Ton arme » du résultat.
import traceback
from p3_outils import *
L = 'A'
ERR = "[...document.querySelectorAll('.feuille .erreur')].filter((e) => !e.hidden && e.innerText.trim()).map((e) => e.innerText.trim())"
def fiches(s): return sorted(s.base_de_donnees()['magasins']['armes'], key=lambda f: f['cree_le'])
ESPACE_INSECABLE, ESPACE_FINE = '\u00a0', '\u202f'
try:
    with sync_playwright() as pw:
        s = S(pw); p = s.ouvrir(); s.choisir('c50'); s.materiel()
        acceptes = {}
        for nom, d, attendu in (('espace ordinaire', '1 000', 1000), ('espace insécable', '1' + ESPACE_INSECABLE + '000', 1000), ('espace fine insécable', '1' + ESPACE_FINE + '000', 1000), ('espaces autour', ' 25 ', 25), ('espace et virgule', '1 0,5', 10.5), ('« 100 » en trois morceaux', '1 0 0', 100)):
            g = s.arme('Essai ' + nom, distance=d); f = fiches(s); acceptes[nom] = (g, f[-1]['distanceM'] if g and f else None, attendu)
            if g: supprimer_fiche(s, f'[data-arme="{f[-1]["id"]}"]')
            else: p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
        note(L, 'A80 P3 (constat A03) « 1 000 » avec une espace est accepté pour une distance et vaut 1000 m', acceptes['espace ordinaire'][:2] == (True, 1000), str(acceptes['espace ordinaire']))
        note(L, 'A81 P3 les autres écritures avec espaces (insécable, fine, autour du nombre, au milieu) sont lues comme le nombre écrit', all(g and v == a for g, v, a in acceptes.values()), str(acceptes))
        refus = {}
        p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom')
        for d in ['', ' ', 'abc', '0', '1001', '1 001', '-5', '0,5', '1e2', '12 abc', '1 000 000', '10 000', '1 000,5', '1,2,3', '--5', '2 5 m']:
            g = s.arme('Illisible', distance=d, ouvrir=False); refus[d] = (g, p.evaluate(ERR))
            if g:
                f = fiches(s); refus[d] = (g, f[-1]['distanceM']); supprimer_fiche(s, f'[data-arme="{f[-1]["id"]}"]'); p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom')
        p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
        note(L, 'A82 P3 une distance illisible ou hors bornes reste refusée, avec le message qui dit quoi écrire', all((not g) and e == ['Indique une distance entre 1 et 1000 mètres.'] for g, e in refus.values()) and len(fiches(s)) == 0, str({k: (v[0], v[1] if v[0] else v[1][:1]) for k, v in refus.items()}))
        ambigus = {}
        for d in ('1.000', '1,000', '2.500'):
            g = s.arme('Ambigu ' + d, distance=d); f = fiches(s); ambigus[d] = (g, f[-1]['distanceM'] if g and f else None)
            if g: supprimer_fiche(s, f'[data-arme="{f[-1]["id"]}"]')
            else: p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
        note(L, 'A83 constat P3 : « 1.000 » et « 1,000 » (point ou virgule de milliers)', 'info', f"{ambigus} : lus comme un nombre à décimales, donc 1 m, sans remarque ; comme au second passage, je ne l'avais pas relevé")
        # Feuille « Ton arme » du résultat (première arme, indiquée depuis une série) : la même règle ?
        s.aller('#/tir', '#btn-essai'); s.serie_simulee(3); p.tap('#btn-arme'); p.wait_for_selector('#arme-distance')
        p.select_option('#arme-clic', '0.25|moa'); p.fill('#arme-distance', '1 000'); p.select_option('#arme-calibre', '9'); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(400)
        ouverte = p.query_selector('.voile') is not None; err = p.evaluate(ERR) if ouverte else []; a = s.etat()['arme']
        note(L, 'A84 P3 feuille « Ton arme » du résultat : « 1 000 » y est accepté aussi', (not ouverte) and a and a['distanceM'] == 1000, f"feuille fermée : {not ouverte} ; message : {err} ; arme de l'appli : {a and a['distanceM']} m ; « {s.resultat()['calcule']} »")
        note(L, 'A85 P3 console', not s.logs, str(s.logs[:4]))
        s.fermer()
except Exception:
    traceback.print_exc(); note(L, 'A8x script interrompu', None, traceback.format_exc()[-700:])
sauver('lot_a_resultats_a03.json')
