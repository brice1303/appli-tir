# SECOND PASSAGE. Même script qu'au premier passage ; changé à dessein : « Confirmer la suppression », feuilles « Arme de cette série »,
# « Réglage de cette série » et « Ton arme pour les prochaines séries » ajoutées aux écrans mesurés, règle du carnet dépliée.
# Lot F : clavier seul (sans doigt ni souris), petits écrans (320 x 568) et texte à 200 %, y compris le Matériel et ses fiches.
import traceback
from p2_outils import *
L = 'F'


# ------------------------------------------------------------------ clavier seul
def clavier(pw):
    nav = pw.chromium.launch(headless=True); ctx = nav.new_context(viewport={'width': 390, 'height': 844}, locale='fr-FR', timezone_id='Europe/Paris')
    s = S(pw, ctx=ctx); s.nav = nav; p = s.ouvrir()
    actif = lambda: p.evaluate("(() => { const a = document.activeElement; return a ? (a.id ? '#' + a.id : a.tagName.toLowerCase() + (a.dataset.action ? '[' + a.dataset.action + ']' : '') + ':' + (a.innerText || '').trim().slice(0, 30)) : null; })()")

    def aller_a(sel, maxi=70, arriere=False):
        """Tab (ou Maj+Tab) jusqu'à ce que l'élément voulu ait le curseur. Rend le nombre d'appuis, ou None s'il n'est jamais atteint."""
        for k in range(maxi + 1):
            if p.evaluate("(sel) => !!document.activeElement && document.activeElement.matches(sel)", sel): return k
            p.keyboard.press('Shift+Tab' if arriere else 'Tab'); p.wait_for_timeout(15)
        return None

    def taper(sel, texte):
        n = aller_a(sel)
        if n is None: return None
        p.keyboard.press('Control+A'); p.keyboard.type(texte); return n

    # Choix de la cible, essai, résultat
    a = aller_a('[data-cible="c50"]'); p.keyboard.press('Enter'); p.wait_for_selector('#btn-changer-cible'); f1 = actif()
    b = aller_a('#btn-essai'); p.keyboard.press('Enter'); p.wait_for_function("window.tir.etat().tir && window.tir.etat().tir.etat === 'compte'", timeout=15000)
    c = aller_a('#btn-coup')
    for k in range(2): p.keyboard.press('Space'); p.wait_for_function(f"window.tir.etat().tir.impacts.length === {k + 1}", timeout=9000); p.wait_for_timeout(800)
    d = aller_a('#btn-terminer'); p.keyboard.press('Enter'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(200); f2 = actif()
    note(L, 'F70 clavier seul : choisir la cible, essayer sans caméra, tirer deux coups, terminer', None not in (a, b, c, d) and nombre(p.inner_text('#val-impacts')) == 2, f"appuis sur Tab : cible {a}, essai {b}, tirer {c}, terminer {d} ; curseur à l'arrivée sur l'accueil : {f1} ; sur le résultat : {f2}")
    # Feuille « Ton arme »
    e = aller_a('#btn-arme'); p.keyboard.press('Enter'); p.wait_for_selector('#arme-distance'); f3 = actif()
    p.keyboard.press('ArrowDown'); clic = p.input_value('#arme-clic'); g = taper('#arme-distance', '50'); p.keyboard.press('Enter'); p.wait_for_function("!document.querySelector('.voile')"); p.wait_for_selector('#arme-serie'); p.wait_for_timeout(200); f4 = actif(); ea = s.etat()['arme']
    note(L, 'F71 clavier seul : feuille « Ton arme » (liste aux flèches, distance tapée, Entrée enregistre), le curseur n\'est pas perdu à la fermeture', None not in (e, g) and f3 == '#arme-clic' and ea and ea['distanceM'] == 50 and ea['clicValeur'] == 0.125 and f4 not in (None, 'body:'), f"curseur à l'ouverture : {f3} ; clic choisi aux flèches : {clic} ; arme : {ea['distanceM']} m ; curseur à la fermeture : {f4}")

    # Matériel : arme
    h = aller_a('nav.onglets a[href="#/materiel"]'); p.keyboard.press('Enter'); p.wait_for_selector('#btn-arme-ajouter'); p.wait_for_timeout(150); f5 = actif()
    i = aller_a('#btn-arme-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#fiche-arme-nom'); f6 = actif(); p.keyboard.type('Pistolet du club')
    ordre = []
    for _ in range(9): p.keyboard.press('Tab'); ordre.append(actif())
    piege = ordre[:7] == ['#fiche-arme-clic', '#fiche-arme-distance', '#fiche-arme-calibre', '#fiche-arme-lot', 'button[garder]:Enregistrer', 'button[fermer]:Annuler', '#fiche-arme-nom']
    p.keyboard.press('Shift+Tab'); p.keyboard.press('Shift+Tab'); p.keyboard.press('Shift+Tab'); arr = actif()
    taper('#fiche-arme-distance', '25'); p.keyboard.press('Tab'); p.keyboard.press('ArrowDown'); p.keyboard.press('ArrowDown'); cal = p.input_value('#fiche-arme-calibre'); aller_a('.feuille [data-action="garder"]'); p.keyboard.press('Enter'); p.wait_for_timeout(400)   # Entrée sur une liste déroulante n'envoie pas la fiche (c'est le navigateur) : on va au bouton
    ferme = p.query_selector('.voile') is None; f7 = actif(); li = s.listes()
    note(L, 'F72 clavier seul : ajouter une arme (le curseur arrive dans le premier champ, Tab reste dans la feuille et fait le tour, Entrée enregistre)', None not in (h, i) and f6 == '#fiche-arme-nom' and piege and ferme and len(li['armes']) == 2 and 'Pistolet du club' in li['armes'][1]['texte'], f"arrivée sur Matériel : curseur {f5} ; dans la feuille : {f6} ; tour de Tab : {ordre} ; trois Maj+Tab depuis le nom : {arr} ; calibre choisi aux flèches : {cal} ; après Entrée : fermée {ferme}, curseur {f7} ; {[x['texte'] for x in li['armes']]}")
    # fiche existante : Échap, par défaut, supprimer
    j = aller_a('[data-arme]:nth-of-type(1)') if False else aller_a('li:nth-child(2) > [data-arme]'); p.keyboard.press('Enter'); p.wait_for_selector('.feuille [data-action="defaut"]'); p.keyboard.press('Escape'); p.wait_for_timeout(200); f8 = actif()
    note(L, 'F73 clavier seul : Échap ferme la fiche et rend le curseur à la ligne d\'où l\'on vient', j is not None and p.query_selector('.voile') is None and f8.startswith('button:Pistolet du club'), f"curseur après Échap : {f8}")
    p.keyboard.press('Enter'); p.wait_for_selector('.feuille [data-action="defaut"]'); k = aller_a('.feuille [data-action="defaut"]'); p.keyboard.press('Enter'); p.wait_for_timeout(400); an = s.listes()['annonce']; f9 = actif()
    note(L, 'F74 clavier seul : « Prendre comme arme par défaut »', k is not None and an == '« Pistolet du club » est maintenant ton arme par défaut.' and s.etat()['arme']['nom'] == 'Pistolet du club', f"{an} ; curseur ensuite : {f9}")
    aller_a('li:nth-child(1) > [data-arme]'); p.keyboard.press('Enter'); p.wait_for_selector('.feuille [data-action="supprimer"]'); m = aller_a('.feuille [data-action="supprimer"]'); p.keyboard.press('Enter'); p.wait_for_timeout(150); t1 = p.inner_text('.feuille [data-action="supprimer"]'); f10 = actif(); n1 = len(s.listes()['armes'])
    p.keyboard.press('Enter'); p.wait_for_timeout(400); n2 = len(s.listes()['armes'])
    note(L, 'F75 clavier seul : supprimer une arme en deux appuis sur Entrée (P2 : « Confirmer la suppression », qui ne parle plus du doigt)', m is not None and t1 == 'Confirmer la suppression' and n1 == 2 and n2 == 1, f"après le 1er appui : « {t1} », curseur {f10}, {n1} armes ; après le 2e : {n2}")
    note(L, 'F75b constat : le changement de nom du bouton (« Supprimer cette arme » devient « Confirmer la suppression »)', 'info', 'le curseur reste sur le bouton ; aucune zone d\'annonce ne le signale à un lecteur d\'écran : à écouter sur le téléphone')
    # lot
    aller_a('#btn-lot-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#lot-nom'); f11 = actif(); p.keyboard.type('Lot du clavier'); taper('#lot-stock', '40'); taper('#lot-seuil', '35'); p.keyboard.press('Enter'); p.wait_for_timeout(400); li = s.listes()
    note(L, 'F76 clavier seul : ajouter un lot de munitions', f11 == '#lot-nom' and len(li['lots']) == 1 and li['lots'][0]['texte'] == 'Lot du clavier .22 LR (5,6 mm) · 40 cartouches', str([x['texte'] for x in li['lots']]))
    # lot choisi dans la fiche de l'arme, au clavier
    aller_a('[data-arme]'); p.keyboard.press('Enter'); p.wait_for_selector('#fiche-arme-lot'); aller_a('#fiche-arme-lot'); p.keyboard.press('ArrowDown'); aller_a('.feuille [data-action="garder"]'); p.keyboard.press('Enter'); p.wait_for_timeout(400)
    note(L, 'F77 clavier seul : choisir le lot dans la fiche de l\'arme', s.etat()['arme']['munition_id'] is not None, str(s.etat()['arme']))
    # séance : case à cocher à la barre d'espace
    aller_a('#btn-seance-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#seance-date'); f12 = actif(); o = aller_a('#seance-controlee'); p.keyboard.press('Space'); coche = p.is_checked('#seance-controlee'); taper('#seance-lieu', 'Stand'); p.keyboard.press('Enter'); p.wait_for_timeout(400); li = s.listes()
    note(L, 'F78 clavier seul : ajouter une séance (date du jour, case « contrôlée » à la barre d\'espace)', f12 == '#seance-date' and o is not None and coche and len(li['seances']) == 1 and 'Contrôlée' in li['seances'][0]['texte'] and 'Stand' in li['seances'][0]['texte'], f"curseur à l'ouverture : {f12} ; {[x['texte'] for x in li['seances']]}")
    # curseur visible
    vus = {}
    for nom, sel in (('bouton', '#btn-arme-ajouter'), ('ligne de liste', '[data-arme]'), ('onglet', 'nav.onglets a[href="#/tir"]')):
        aller_a(sel); vus[nom] = p.evaluate("(() => { const c = getComputedStyle(document.activeElement); return c.outlineStyle + ' ' + c.outlineWidth + ' / ' + (c.boxShadow === 'none' ? 'sans ombre' : 'ombre'); })()")
    aller_a('#btn-lot-ajouter'); p.keyboard.press('Enter'); p.wait_for_selector('#lot-nom')
    for nom, sel in (('champ', '#lot-nom'), ('liste déroulante', '#lot-calibre'), ('bouton de feuille', '.feuille [data-action="garder"]')):
        aller_a(sel); vus[nom] = p.evaluate("(() => { const c = getComputedStyle(document.activeElement); return c.outlineStyle + ' ' + c.outlineWidth + ' / ' + (c.boxShadow === 'none' ? 'sans ombre' : 'ombre'); })()")
    p.keyboard.press('Escape'); p.wait_for_timeout(150)
    note(L, 'F79 clavier seul : le curseur se voit (contour) sur bouton, ligne, onglet, champ, liste, bouton de feuille', all(not v.startswith('none') and not v.startswith('auto 0px') or 'ombre' in v.split('/')[1] and 'sans' not in v for v in vus.values()), str(vus))
    # photo : coups annoncés, doublé, retirer un rond, quart de tour, valider
    aller_a('nav.onglets a[href="#/tir"]'); p.keyboard.press('Enter'); p.wait_for_selector('#btn-photo'); q = aller_a('#btn-photo'); p.keyboard.press('Enter'); p.wait_for_selector('#btn-photo-choisir'); r0 = aller_a('#btn-photo-choisir')
    p.set_input_files('#photo-fichier', PHOTOS + 'un_double_20_5.6_noir_propre.png'); p.wait_for_selector('#photo-toile', timeout=60000); p.wait_for_timeout(300)
    r1 = taper('#photo-coups', '11'); p.wait_for_timeout(150); r2 = aller_a('#btn-photo-double'); p.keyboard.press('Enter'); p.wait_for_timeout(150); n11 = len(s.photo()['impacts'])
    r3 = aller_a('#photo-marques .marque', arriere=True); nom_rond = p.evaluate("document.activeElement.getAttribute('aria-label')"); p.keyboard.press('Enter'); p.wait_for_timeout(150); n10 = len(s.photo()['impacts']); f13 = actif(); p.keyboard.press('Enter'); p.wait_for_timeout(150); n11b = len(s.photo()['impacts'])
    r4 = aller_a('#btn-photo-tourner', arriere=True); p.keyboard.press('Enter'); p.wait_for_timeout(250); q1 = s.photo()['quarts']; r5 = aller_a('#btn-photo-annuler'); p.keyboard.press('Enter'); p.wait_for_timeout(250); q0 = s.photo()['quarts']
    r6 = aller_a('#btn-photo-valider'); p.keyboard.press('Enter'); p.wait_for_selector('#val-impacts'); p.wait_for_timeout(200); res = s.resultat()
    ok = None not in (q, r0, r1, r2, r3, r4, r5, r6) and (n11, n10, n11b, q1, q0) == (11, 10, 11, 1, 0) and nombre(res['impacts']) == 11 and res['coups'] == '11 coups annoncés, 11 impacts retenus.' and res['stock'] is not None
    note(L, 'F80 clavier seul : photo, coups annoncés, « Ajouter le doublé », retirer un rond (Entrée) et l\'annuler, quart de tour et l\'annuler, valider', ok, f"impacts : 11 attendu {n11}, puis {n10}, puis {n11b} ; quarts {q1} puis {q0} ; nom du rond : « {nom_rond} » ; curseur après le retrait : {f13} ; résultat : {res['impacts']} impacts, « {res['coups']} », « {res['stock']} »")
    note(L, 'F80b constat : au clavier seul, on ne peut toujours pas ajouter un impact sur la photo', 'info', 'la photo elle-même ne reçoit pas le curseur (déjà relevé pour la bêta 3, défaut m5) ; le doublé le plus probable, lui, s\'ajoute au clavier')
    note(L, 'F81 clavier seul : console', not s.logs, str(s.logs[:3]))
    s.fermer()


# ------------------------------------------------------------------ petits écrans, texte à 200 %
MESURE = """() => {
  const L = window.innerWidth, H = window.innerHeight, visibles = (sel, dans = document) => [...dans.querySelectorAll(sel)].filter((e) => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 0 && r.height > 0 && c.visibility !== 'hidden' && !e.closest('[hidden]') && !e.classList.contains('hors-vue') && e.checkVisibility(); });   // P2 : checkVisibility() écarte le texte de la règle tant qu'elle est repliée (il garde un cadre sans être dessiné)
  const feuille = document.querySelector('.feuille'), zone = feuille || document;
  const nom = (e) => (e.id ? '#' + e.id : e.tagName.toLowerCase()) + ' « ' + (e.innerText || e.value || '').trim().slice(0, 24) + ' »';
  const dehors = visibles('button, a, input, select, label, p, h1, h2, li, span.titre, span.muet, span.etiquette', zone).filter((e) => { const r = e.getBoundingClientRect(); return r.left < -1 || r.right > L + 1; }).map(nom);
  const coupes = visibles('button, label, span.titre, span.muet, span.etiquette, p, h1, h2, option', zone).filter((e) => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX !== 'visible').map(nom);
  const petits = visibles('button, input:not([type=checkbox]), select, a, label.case', zone).filter((e) => !e.classList.contains('marque') && e.getBoundingClientRect().height < 43.5).map((e) => nom(e) + ' ' + Math.round(e.getBoundingClientRect().height) + ' px');
  let sous_barre = null, hors_feuille = null;
  if (feuille) {
    const dernier = [...feuille.querySelectorAll('button')].pop(); dernier.scrollIntoView({ block: 'end' }); const r = dernier.getBoundingClientRect(), premier = feuille.querySelector('input, select');
    hors_feuille = (r.bottom > H + 1 || r.top < -1) ? nom(dernier) + ' bas à ' + Math.round(r.bottom) + ' pour un écran de ' + H : null;
    if (premier) { premier.scrollIntoView({ block: 'start' }); const q = premier.getBoundingClientRect(); if (q.top < -1 || q.bottom > H + 1) hors_feuille = (hors_feuille || '') + ' ; premier champ hors écran'; }
  } else {
    window.scrollTo(0, document.documentElement.scrollHeight); const barre = document.querySelector('nav.onglets'), der = visibles('main button, main a, main p, main li').pop();
    if (barre && der) { const b = barre.getBoundingClientRect(), d = der.getBoundingClientRect(); if (d.bottom > b.top + 1) sous_barre = nom(der) + ' descend à ' + Math.round(d.bottom) + ', la barre commence à ' + Math.round(b.top); }
    window.scrollTo(0, 0);
  }
  return { deborde: document.documentElement.scrollWidth > L + 1, dehors, coupes, petits, sous_barre, hors_feuille, large: document.documentElement.scrollWidth };
}"""


def ecrans(pw, w, h, gros):
    nav = pw.chromium.launch(headless=True); ctx = nav.new_context(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True, locale='fr-FR', timezone_id='Europe/Paris', device_scale_factor=2)
    if gros: ctx.add_init_script("document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = 'html { font-size: 200% !important; }'; document.head.append(s); });")
    s = S(pw, ctx=ctx); s.nav = nav; p = s.ouvrir(); cas = f"{w} x {h}, texte à {'200' if gros else '100'} %"; suffixe = f"{w}x{h}{'_texte200' if gros else ''}"
    fautes, petits, vus = [], [], []

    def controle(nom, capture=False):
        p.wait_for_timeout(120); m = p.evaluate(MESURE); vus.append(nom)
        pb = [f"déborde ({m['large']} px)"] if m['deborde'] else []
        if m['dehors']: pb.append(f"hors de l'écran : {m['dehors'][:4]}")
        if m['coupes']: pb.append(f"texte coupé : {m['coupes'][:4]}")
        if m['sous_barre']: pb.append(f"sous la barre d'onglets : {m['sous_barre']}")
        if m['hors_feuille']: pb.append(f"bouton de la feuille inatteignable : {m['hors_feuille']}")
        if pb: fautes.append(f"{nom} : {' ; '.join(pb)}")
        if m['petits'] and not gros: petits.append(f"{nom} : {m['petits'][:5]}")
        if capture or pb: s.cap(f"F_{nom.replace(' ', '_').replace('«', '').replace('»', '').replace(',', '')}_{suffixe}", pleine=True)

    controle('choix de la cible'); s.choisir('c50'); controle('accueil')
    # Matériel rempli : noms longs, stock bas, séances avec lieu et note
    s.materiel(); controle('matériel vide')
    s.lot('Cartouches du club, boîte de 500, lot B', '5.6', '12', '50'); s.lot('Lot 9 mm', '9', '100000', '')
    idl = s.listes()['lots'][0]['id']
    p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); controle('feuille « Nouvelle arme »', capture=True)
    s.arme('Carabine du club numéro douze, la bleue', '0.125|moa', '50', '5.6', lot=idl, ouvrir=False); s.arme('Pistolet', '0.1|mrad', '25', '9')
    for d, c, lieu, n_ in (('2026-12-20', True, 'Stand municipal, pas de tir de 25 mètres', 'Séance contrôlée par le moniteur, trois cartons'), ('2026-10-12', True, '', ''), ('2026-06-01', False, 'Stand', '')): s.seance(d, c, lieu, n_)
    controle('matériel rempli', capture=True)
    p.tap('#carnet-regle summary'); p.wait_for_timeout(150); controle('matériel, règle du carnet dépliée', capture=gros); p.tap('#carnet-regle summary'); p.wait_for_timeout(100)
    s.aller('#/tir', '#btn-changer-arme'); controle('accueil avec deux armes'); p.tap('#btn-changer-arme'); p.wait_for_selector('.feuille'); controle('feuille « Ton arme pour les prochaines séries »', capture=gros); p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee(); s.materiel()
    li = s.listes()
    p.tap(f"[data-arme=\"{li['armes'][1]['id']}\"]"); p.wait_for_selector('.feuille [data-action="defaut"]'); controle('feuille « Modifier l\'arme » (quatre boutons)', capture=True)
    p.fill('#fiche-arme-nom', ''); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(150); p.fill('#fiche-arme-nom', 'Pistolet'); p.fill('#fiche-arme-distance', '0'); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(150); controle('feuille arme avec deux messages d\'erreur')
    p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(120); controle('feuille arme, « Confirmer la suppression »'); p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
    p.tap(f"[data-lot=\"{li['lots'][0]['id']}\"]"); p.wait_for_selector('#lot-nom'); controle('feuille « Modifier le lot »', capture=gros); p.fill('#lot-stock', 'x'); p.tap('.feuille [data-action="garder"]'); p.wait_for_timeout(150); controle('feuille lot avec message d\'erreur'); p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
    p.tap(f"[data-seance=\"{li['seances'][0]['id']}\"]"); p.wait_for_selector('#seance-date'); controle('feuille « Modifier la séance »', capture=gros); p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
    # Photo : écran de choix, correction avec message d'écart, bouton doublé et alerte de taille
    s.aller('#/photo', '#btn-photo-choisir'); controle('photo, choix')
    s.donner(PHOTOS + 'un_double_20_5.6_noir_propre.png'); p.fill('#photo-coups', '11'); p.wait_for_timeout(150); p.select_option('#photo-calibre', '11.5'); p.wait_for_timeout(300); p.fill('#photo-coups', str(len(s.photo()['impacts']) + 1)); p.wait_for_timeout(150)
    visibles = p.evaluate("() => ['#photo-ecart', '#btn-photo-double', '#photo-taille'].map((x) => !document.querySelector(x).hidden)"); controle('photo, correction avec écart de coups et alerte de taille', capture=True)
    p.select_option('#photo-calibre', '5.6'); p.wait_for_timeout(300); p.fill('#photo-coups', '11'); p.wait_for_timeout(150); p.tap('#btn-photo-double'); p.wait_for_timeout(150); s.valider_photo(); controle('résultat avec munitions et stock bas', capture=True)
    p.tap('#btn-arme'); p.wait_for_selector('.feuille [data-action="main"]'); controle('feuille « Arme de cette série »', capture=gros); p.tap('.feuille [data-action="main"]'); p.wait_for_selector('#arme-distance'); controle('feuille « Réglage de cette série »', capture=gros); p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
    p.tap('#btn-supprimer'); p.wait_for_selector('.feuille'); controle('feuille « Supprimer cette série ? »'); p.tap('.feuille [data-action="fermer"]'); s.feuille_fermee()
    s.aller('#/progression', '[data-serie]'); controle('progression'); s.aller('#/minuteur'); controle('minuteur')
    s.aller('#/tir', '#btn-essai'); s.essai_pret(); s.tirer(1); controle('tir simulé en cours'); p.tap('#btn-quitter'); p.wait_for_selector('.feuille'); controle('feuille « Quitter la série ? »'); p.tap('.feuille [data-action="jeter"]'); p.wait_for_selector('#btn-essai')
    note(L, f"F90 {cas} : rien ne déborde, rien n'est coupé, tout bouton de feuille s'atteint, rien ne passe sous la barre d'onglets ({len(vus)} écrans et feuilles)", not fautes, ' | '.join(fautes) or f"écrans vus : {vus}")
    if not gros: note(L, f"F91 {cas} : boutons, champs, lignes et onglets d'au moins 44 px de haut", not petits, ' | '.join(petits) or 'tous à 44 px ou plus')
    note(L, f"F92 {cas} : les trois messages de l'écran photo (écart de coups, bouton doublé, alerte de taille) étaient bien affichés ensemble pendant le contrôle", visibles == [True, True, True], str(visibles))
    # pire cas : un nom de 40 lettres sans espace
    s.arme('A' * 10 + 'B' * 10 + 'C' * 10 + 'D' * 10, '0.25|moa', '25', '5.6'); p.wait_for_timeout(150); m = p.evaluate(MESURE)
    note(L, f"F93 {cas} : constat, nom d'arme de 40 lettres sans espace", 'info', f"la page déborde : {m['deborde']} ({m['large']} px pour {w}) ; hors écran : {m['dehors'][:2]} ; coupé : {m['coupes'][:2]}")
    if s.logs: note(L, f"F94 {cas} : console", False, str(s.logs[:3]))
    s.fermer()


with sync_playwright() as pw:
    quoi = sys.argv[1:] or ['clavier', 'ecrans']
    if 'clavier' in quoi:
        try: clavier(pw)
        except Exception: note(L, 'F clavier : exception du script', False, traceback.format_exc()[-1100:])
    if 'ecrans' in quoi:
        for w, h, gros in ((320, 568, False), (320, 568, True), (390, 844, False), (390, 844, True)):
            try: ecrans(pw, w, h, gros)
            except Exception: note(L, f'F écrans {w} x {h} {"200 %" if gros else ""} : exception du script', False, traceback.format_exc()[-1100:])
sauver('lot_f_resultats_affichage' + ('_' + '_'.join(sys.argv[1:]) if sys.argv[1:] else '') + '.json')
