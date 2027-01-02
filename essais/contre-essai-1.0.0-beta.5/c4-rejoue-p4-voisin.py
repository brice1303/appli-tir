# QUATRIÈME CONTRÔLE, rejoué : scénario « trou voisin » du contre-essai de la bêta 4 (outils puis scénario, recopiés).
# Outils du QUATRIÈME CONTRÔLE du contre-essai 1.0.0-beta.4. Reprend outils.py tel quel ; les fichiers écrits portent le préfixe « p4_ ».
import sys, importlib.util
D = '/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.5/'
def charger(nom, fichier):
    sp = importlib.util.spec_from_file_location(nom, D + fichier); m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m); return m
outils = charger('c4b4', 'c4-outils-b4.py')
from c4b4 import *


def sauver(nom):
    outils.sauver('c4-rejoue-p4-' + nom)


_cap = S.cap
def cap(self, nom, pleine=False): return _cap(self, 'c4-rejoue-p4-' + nom, pleine)
S.cap = cap


def supprimer_fiche(s, selecteur):
    """Ouvre la fiche désignée, touche « Supprimer… », puis « Confirmer la suppression ». Rend le texte du bouton après le premier toucher."""
    p = s.page
    p.tap(selecteur); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(120)
    milieu = p.inner_text('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); s.feuille_fermee()
    return milieu


# QUATRIÈME CONTRÔLE. Cas limite demandé : une tache (amas de trois en ligne, amas en triangle, doublé à 30 %) dont TOUS les ronds ont été
# retirés, avec un trou seul tout proche, non relié, qui garde le sien. L'équipe annonce une limite connue : l'étendue d'une tache allongée
# (un disque autour de son centre, jusqu'à son point le plus éloigné, plus un quart de trou) peut atteindre le rond du voisin.
# Photos de SYNTHÈSE faites pour ce cas (p4_fabriquer_photos_voisin.py, vérité dans p4_verite_photos_voisin.json) : le voisin est à 1,12 à 1,7
# calibre du centre de la tache, sur son côté. Pour chaque photo et chaque réglage de taille :
#   a. ce que l'analyse propose (impacts sur la tache, sur le voisin, doublé probable sur la tache, son étendue) ;
#   b. tous les ronds de la tache retirés, un coup de plus annoncé : la tache sans rond est-elle encore désignée ? que dit l'écran ? que fait le bouton ?
#   c. témoin : le rond du voisin retiré aussi : plus rien ne doit désigner la tache.
import traceback
# (outils du quatrième contrôle recopiés ci-dessus)
L = 'D'
PH = TMP + 'photos_p4/'
V = json.load(open(DOSSIER + 'p4_verite_photos_voisin.json'))
LIRE = """() => { const t = (s) => { const el = document.querySelector(s); return el && !el.hidden ? el.innerText.replace(/\\s+/g, ' ').trim() : null; }; const r = document.querySelector('#photo-repere');
  return { ecart: t('#photo-ecart'), double: t('#btn-photo-double'), repere: r && !r.hidden ? [parseFloat(r.style.left), parseFloat(r.style.top)] : null }; }"""
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def lire(s):
    e, p = s.page.evaluate(LIRE), s.photo(); e['mm'] = [(e['repere'][0] - 50) / 50 * p['vue']['demi'], (e['repere'][1] - 50) / 50 * p['vue']['demi']] if e['repere'] else None; e['impacts'] = p['impacts']; return e
def coups(s, n): s.page.fill('#photo-coups', str(n)); s.page.wait_for_timeout(150); return lire(s)
def sur(imp, g, cal, k=0.75): return [i for i in imp if min(dist((i['xMm'], i['yMm']), (b['x'], b['y'])) for b in g['balles']) < k * cal]
def genre_message(m):
    if not m: return 'aucun message'
    if 'Aucun trou ne me paraît assez grand' in m: return 'aucun trou désigné'
    return 'sans certitude' if 'sans certitude' in m else 'affirmé' if 'deux balles y sont peut-être passées' in m else 'le compte y est' if 'Le compte y est' in m else m[:60]


lignes = []
try:
    with sync_playwright() as pw:
        s = S(pw, jour='2026-12-27T10:00:00'); p = s.ouvrir(); s.choisir('c50')
        for nom in sorted(V):
            v = V[nom]; cal = v['calibre']; tache, voisin = v['groupes'][0], v['groupes'][1]
            for taille in ('', '5.6' if cal == 5.6 else '9'):
                s.aller('#/photo', '#btn-photo-choisir'); r = s.donner(PH + nom + '.png')
                if r[0] != 'correction': lignes.append(dict(photo=nom, taille=taille or 'je ne sais pas', refusee=str(r)[:120])); continue
                if taille: p.select_option('#photo-calibre', taille); p.wait_for_timeout(250)
                ph = s.photo(); it, iv = sur(ph['impacts'], tache, cal), sur(ph['impacts'], voisin, cal, 0.6)
                cands = [c for c in ph['candidats'] if dist((c.get('bx', c.get('cx', c['x'])) if c.get('bx') is not None else c['x'], c.get('by', c.get('cy', c['y'])) if c.get('by') is not None else c['y']), tache['centre']) < 1.6 * cal]
                li = dict(photo=nom, taille=taille or 'je ne sais pas', genre=v['genre'], distance_cal=v['distance_cal'], balles_tache=len(tache['balles']), impacts=len(ph['impacts']), impacts_tache=len(it), impacts_voisin=len(iv),
                          relie=len(iv) == 0, candidat_tache=bool(cands), trou_mm=ph['trouMm'])
                if cands:
                    c = cands[0]; li['portee_mm'] = c.get('portee'); li['rang'] = c.get('rang'); li['atteinte_mm'] = round((c.get('portee') or 0.55 * ph['trouMm']) + 0.25 * ph['trouMm'], 2)
                    li['voisin_a_mm'] = round(dist((c.get('bx', c['x']), c.get('by', c['y'])), (iv[0]['xMm'], iv[0]['yMm'])), 2) if iv else None
                    # Le voisin est-il fondu dans la tache par l'analyse ? Si oui, le centre de la tache mesurée s'est déplacé vers lui : la distance mesurée
                    # du centre de la tache au rond du voisin n'est plus la distance vraie (d calibres).
                    li['voisin_fondu_dans_la_tache'] = None if li['voisin_a_mm'] is None else abs(li['voisin_a_mm'] - v['distance_cal'] * cal) > 0.6
                avant = coups(s, len(ph['impacts']) + 1); li['avant'] = genre_message(avant['ecart']); li['avant_sur_tache'] = avant['mm'] is not None and dist(avant['mm'], tache['centre']) < 1.3 * cal
                if len(iv) == 1 and it:
                    for m in it: s.toucher_mm(m['xMm'], m['yMm']); p.wait_for_timeout(300)   # quatrième contrôle : plus d'un tiers de seconde entre deux touchers (filtre de rebond de la photo)
                    ph2 = s.photo(); li['ronds_restants_tache'] = len(sur(ph2['impacts'], tache, cal)); li['voisin_garde_son_rond'] = len(sur(ph2['impacts'], voisin, cal, 0.6)) == 1
                    e = coups(s, len(ph2['impacts']) + 1); li['message'] = e['ecart']; li['dit'] = genre_message(e['ecart']); li['bouton'] = e['double'] is not None
                    li['tache_sans_rond_designee'] = e['mm'] is not None and dist(e['mm'], tache['centre']) < 1.3 * cal
                    if li['tache_sans_rond_designee'] and li.get('distance_cal') == 1.3 and not taille and v['genre'] == 'ligne': s.cap(f'D_voisin_{nom}')
                    # témoin : le rond du voisin retiré aussi
                    mv = sur(ph2['impacts'], voisin, cal, 0.6)[0]; p.wait_for_timeout(300); s.toucher_mm(mv['xMm'], mv['yMm']); p.wait_for_timeout(80); t = coups(s, len(s.photo()['impacts']) + 1)
                    li['temoin_dit'] = genre_message(t['ecart']); li['temoin_tache_designee'] = t['mm'] is not None and dist(t['mm'], tache['centre']) < 1.3 * cal
                    p.tap('#btn-photo-annuler'); p.wait_for_timeout(100); e = coups(s, len(ph2['impacts']) + 1)
                    if li['tache_sans_rond_designee'] and e['double']:
                        p.tap('#btn-photo-double'); p.wait_for_timeout(150); f = lire(s); ph3 = s.photo()
                        li['apres_bouton'] = dict(impacts=len(ph3['impacts']), sur_tache=len(sur(ph3['impacts'], tache, cal)), voisin=len(sur(ph3['impacts'], voisin, cal, 0.6)), message=f['ecart'])
                lignes.append(li); print({k: w for k, w in li.items() if k != 'message'}, flush=True)
                p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        json.dump(lignes, open(DOSSIER + 'c4-rejoue-p4-voisin-details.json', 'w'), ensure_ascii=False, indent=1)
        joues = [l for l in lignes if 'tache_sans_rond_designee' in l]; produits = [l for l in joues if l['tache_sans_rond_designee']]
        separes = [l for l in produits if l.get('voisin_fondu_dans_la_tache') is False]; fondus = [l for l in produits if l.get('voisin_fondu_dans_la_tache')]
        resume = lambda l: f"{l['photo']} ({l['taille']})"
        note(L, 'D90 constat P4 : tache dont tous les ronds sont retirés, trou seul voisin (non relié) qui garde le sien, un coup de plus annoncé : la tache sans rond est-elle encore désignée ?', 'info',
             f"{len(lignes)} cas (18 photos, deux réglages de taille), tous joués : {len(joues)} ; tache sans rond encore désignée : {len(produits)}, dont {len(separes)} où le voisin est bien séparé de la tache ({[resume(l) for l in separes]}) et {len(fondus)} où l'analyse a fondu le voisin dans la tache ({[resume(l) for l in fondus]}) : " + ' ; '.join(f"{resume(l)} : voisin à {l.get('voisin_a_mm')} mm du centre de la tache pour une étendue de {l.get('atteinte_mm')} mm, écran : « {l['dit']} », bouton : {l['bouton']}" + (f", après le bouton : {l['apres_bouton']['sur_tache']} impact(s) sur la tache, voisin : {l['apres_bouton']['voisin']}, « {l['apres_bouton']['message'][:60]} »" if 'apres_bouton' in l else '') for l in produits))
        non = [l for l in joues if not l['tache_sans_rond_designee']]
        note(L, 'D90b constat P4 : ce que l\'écran dit dans les cas où le voisin est bien séparé', 'info', ' | '.join(f"{resume(l)} : « {l['message']} » ; après le bouton : {l['apres_bouton']['impacts']} impacts dont {l['apres_bouton']['sur_tache']} sur la tache de {l['balles_tache']} balles, « {l['apres_bouton']['message']} »" for l in separes) or 'aucun cas')
        note(L, 'D91 constat P4 : les autres cas joués (tache sans rond non désignée)', 'info', ' ; '.join(f"{resume(l)} : voisin à {l.get('voisin_a_mm')} mm, étendue {l.get('atteinte_mm')} mm, écran : « {l['dit']} »" for l in non) or 'aucun')
        pas = [l for l in lignes if 'tache_sans_rond_designee' not in l]
        note(L, 'D92 constat P4 : cas non joués', 'info', ' ; '.join(f"{resume(l)} : {'photo refusée' if 'refusee' in l else 'voisin relié à la tache par l’analyse' if l['relie'] else 'aucun rond sur la tache'} (impacts sur la tache : {l.get('impacts_tache')}, sur le voisin : {l.get('impacts_voisin')})" for l in pas) or 'aucun')
        note(L, 'D93 P4 témoin : le rond du voisin retiré aussi, la tache n\'est plus désignée', all(not l['temoin_tache_designee'] for l in joues) and len(joues) > 0, f"{len(joues)} cas ; tache encore désignée : {[resume(l) for l in joues if l['temoin_tache_designee']] or 'aucun'} ; l'écran dit alors : {sorted(set(l['temoin_dit'] for l in joues))}")
        loin = [l for l in joues if l['distance_cal'] == 1.7]
        note(L, 'D94 P4 voisin à 1,7 calibre (hors de l\'étendue) : la tache sans rond n\'est pas désignée', all(not l['tache_sans_rond_designee'] for l in loin) and len(loin) > 0, f"{len(loin)} cas ; {[(resume(l), l['dit']) for l in loin]}")
        note(L, 'D95 P4 avant tout geste, sur ces photos, la tache est bien proposée quand un coup de plus est annoncé (amas et doublé à 30 %)', all(l['avant_sur_tache'] for l in lignes if l.get('candidat_tache')) and any(l.get('candidat_tache') for l in lignes), f"tache candidate dans {sum(1 for l in lignes if l.get('candidat_tache'))} cas sur {len(lignes)} ; désignée en premier : {sum(1 for l in lignes if l.get('avant_sur_tache'))} ; impacts proposés sur la tache : {sorted(set((l['genre'], l['taille'], l['impacts_tache']) for l in lignes if 'impacts_tache' in l))}")
        note(L, 'D96 P4 console', not s.logs and not s.dehors, f"{s.logs[:4]} {s.dehors[:2]}")
        s.fermer()
except Exception:
    traceback.print_exc(); note(L, 'D9x script interrompu', None, traceback.format_exc()[-800:])
sauver('voisin-resultats.json')
