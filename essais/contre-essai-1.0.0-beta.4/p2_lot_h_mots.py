# SECOND PASSAGE. Même relevé qu'au premier passage, plus les nouveaux écrans : accueil avec l'arme en cours, feuilles « Ton arme pour les
# prochaines séries », « Arme de cette série », « Réglage de cette série », règle du carnet dépliée, page « Mise à jour ».
# Lot H : mots de l'interface sur les nouveaux écrans (Matériel et ses fiches, coups annoncés et doublé sur l'écran photo,
# rubrique Munitions du résultat). Étiquettes, noms des boutons, tutoiement, mots techniques, longueur des phrases.
# Les textes relevés sont gardés dans lot_h_textes.json pour relecture.
import re, traceback
from p2_outils import *
L = 'H'
RELEVE = """() => { const z = document.querySelector('.feuille') || document.querySelector('main'); if (!z) return null; const t = (e) => (e.innerText || '').replace(/\\s+/g, ' ').trim();
  const champs = [...z.querySelectorAll('input:not(.hors-vue), select, textarea')].map((c) => { const l = c.id && document.querySelector('label[for="' + c.id + '"]'); return { id: c.id, etiquette: l ? t(l) : (c.getAttribute('aria-label') || null), type: c.type, clavier: c.getAttribute('inputmode') }; });
  const boutons = [...z.querySelectorAll('button, a')].filter((b) => b.getBoundingClientRect().width > 0).map((b) => ({ nom: t(b) || b.getAttribute('aria-label') || '', id: b.id || null }));
  const phrases = [...z.querySelectorAll('p, h1, h2, li > button .titre, li > button .muet, .etiquette, label, option, legend')].filter((e) => (e.getBoundingClientRect().width > 0 && e.checkVisibility()) || e.tagName === 'OPTION').map(t).filter(Boolean);
  const f = document.querySelector('.feuille');
  return { champs, boutons, phrases, dialogue: f ? { role: f.getAttribute('role'), modal: f.getAttribute('aria-modal'), titre: (document.getElementById(f.getAttribute('aria-labelledby')) || {}).innerText || null } : null, langue: document.documentElement.lang }; }"""
releves = {}
try:
    with sync_playwright() as pw:
        s = S(pw, jour='2026-12-27T10:00:00'); p = s.ouvrir(); s.choisir('c50')
        def prendre(nom): p.wait_for_timeout(120); releves[nom] = p.evaluate(RELEVE)
        s.materiel(); prendre('Matériel vide')
        p.tap('#btn-lot-ajouter'); p.wait_for_selector('#lot-nom'); prendre('feuille Nouveau lot'); s.lot('', stock='x', ouvrir=False); s.lot('Lot', stock='x', ouvrir=False); s.lot('Lot', stock='5', seuil='x', ouvrir=False); prendre('feuille lot, erreurs'); s.lot('Lot A', '5.6', '12', '20', ouvrir=False)
        idl = s.listes()['lots'][0]['id']
        p.tap('#btn-arme-ajouter'); p.wait_for_selector('#fiche-arme-nom'); prendre('feuille Nouvelle arme'); s.arme('', distance='0', ouvrir=False); s.arme('Carabine', distance='0', ouvrir=False); prendre('feuille arme, erreurs'); s.arme('Carabine', '0.25|moa', '50', '5.6', lot=idl, ouvrir=False); s.arme('Pistolet', '0.1|mrad', '25', '9')
        p.tap('#btn-seance-ajouter'); p.wait_for_selector('#seance-date'); prendre('feuille Nouvelle séance'); s.seance('2027-01-05', True, ouvrir=False); prendre('feuille séance, erreur'); s.seance('2026-12-01', True, 'Stand', 'note', ouvrir=False); s.seance('2026-12-10', True); s.seance('2025-10-01', False)
        prendre('Matériel rempli')
        resume_h = p.evaluate("document.querySelector('#carnet-regle summary').getBoundingClientRect().height"); p.tap('#carnet-regle summary'); p.wait_for_timeout(150); prendre('Matériel, règle dépliée'); p.tap('#carnet-regle summary'); p.wait_for_timeout(100)
        s.aller('#/tir', '#btn-changer-arme'); prendre('accueil, deux armes'); p.tap('#btn-changer-arme'); p.wait_for_selector('.feuille'); prendre('feuille Ton arme pour les prochaines séries'); p.keyboard.press('Escape'); s.feuille_fermee(); s.materiel()
        li = s.listes(); idP = next(x['id'] for x in li['armes'] if x['texte'].startswith('Pistolet')); idC = next(x['id'] for x in li['armes'] if x['texte'].startswith('Carabine'))   # l'horloge est figée : les deux fiches ont la même heure de création, leur ordre à l'écran n'est pas sûr
        p.tap(f"[data-arme=\"{idP}\"]"); p.wait_for_selector('.feuille [data-action="defaut"]'); prendre('feuille Modifier l\'arme'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(100); prendre('feuille arme, confirmation de suppression'); p.tap('.feuille [data-action="defaut"]'); s.feuille_fermee(); prendre('Matériel, annonce arme par défaut')
        p.tap(f"[data-arme=\"{idC}\"]"); p.wait_for_selector('.feuille [data-action="defaut"]'); p.tap('.feuille [data-action="defaut"]'); s.feuille_fermee()
        p.tap(f"[data-lot=\"{li['lots'][0]['id']}\"]"); p.wait_for_selector('#lot-nom'); prendre('feuille Modifier le lot'); p.keyboard.press('Escape'); s.feuille_fermee()
        p.tap(f"[data-seance=\"{li['seances'][0]['id']}\"]"); p.wait_for_selector('#seance-date'); prendre('feuille Modifier la séance'); p.keyboard.press('Escape'); s.feuille_fermee()
        s.aller('#/photo', '#btn-photo-choisir'); s.donner(PHOTOS + 'un_double_20_5.6_noir_propre.png'); prendre('photo, correction'); p.fill('#photo-coups', '11'); p.wait_for_timeout(120); prendre('photo, un coup de plus'); p.fill('#photo-coups', '8'); p.wait_for_timeout(120); prendre('photo, coups en trop'); p.select_option('#photo-calibre', '11.5'); p.wait_for_timeout(250); prendre('photo, alerte de taille'); p.select_option('#photo-calibre', '5.6'); p.wait_for_timeout(250)
        # « 1 coup » annoncé pour 0 impact : accord du pluriel
        for m in list(s.photo()['impacts']):
            q = s.photo()['impacts'][0]; s.toucher_mm(q['xMm'], q['yMm'])
        p.fill('#photo-coups', '1'); p.wait_for_timeout(150); un = p.inner_text('#photo-ecart'); p.tap('#btn-photo-autre'); p.wait_for_selector('#btn-photo-choisir')
        s.donner(PHOTOS + 'un_double_20_5.6_noir_propre.png'); p.fill('#photo-coups', '11'); p.wait_for_timeout(120); p.tap('#btn-photo-double'); p.wait_for_timeout(120); prendre('photo, doublé ajouté'); s.valider_photo(); prendre('résultat avec munitions'); p.tap('#btn-arme'); p.wait_for_selector('.feuille [data-action="main"]'); prendre('feuille Arme de cette série'); p.tap('.feuille [data-action="main"]'); p.wait_for_selector('#arme-distance'); prendre('feuille Réglage de cette série'); p.keyboard.press('Escape'); s.feuille_fermee(); p.tap('#btn-supprimer'); p.wait_for_selector('.feuille'); prendre('feuille Supprimer la série'); p.keyboard.press('Escape'); s.feuille_fermee()
        p.clock.set_fixed_time('2028-03-01T10:00:00'); p.reload(); p.wait_for_function('window.tir && window.tir.etat().route'); s.materiel(); prendre('Matériel, plus de douze mois sans pratique')
        p.evaluate("() => new Promise((ok) => { const d = indexedDB.open('tir', 2); d.onupgradeneeded = () => {}; d.onsuccess = () => { d.result.close(); ok(); }; d.onblocked = () => ok(); })"); p.wait_for_timeout(500); prendre('page Mise à jour')
        json.dump(releves, open(DOSSIER + 'p2_lot_h_textes.json', 'w'), ensure_ascii=False, indent=1)

        sans = [(n, c['id']) for n, r in releves.items() for c in r['champs'] if not c['etiquette']]
        nb = sum(len(r['champs']) for r in releves.values())
        note(L, 'H01 chaque champ des nouveaux écrans a son étiquette', not sans, f"{nb} champs relevés sur {len(releves)} écrans et feuilles ; sans étiquette : {sans or 'aucun'}")
        muets = [(n, b['id']) for n, r in releves.items() for b in r['boutons'] if not b['nom']]
        note(L, 'H02 chaque bouton a un nom', not muets, f"{sum(len(r['boutons']) for r in releves.values())} boutons et liens relevés ; sans nom : {muets or 'aucun'}")
        dial = {n: r['dialogue'] for n, r in releves.items() if r['dialogue']}
        note(L, 'H03 chaque feuille est annoncée comme une boîte de dialogue, avec son titre', all(d['role'] == 'dialog' and d['modal'] == 'true' and d['titre'] for d in dial.values()), str({n: d['titre'] for n, d in dial.items()}))
        note(L, 'H04 la page est déclarée en français', all(r['langue'] == 'fr' for r in releves.values()))
        toutes = sorted(set(ph for r in releves.values() for ph in r['phrases']) | set(b['nom'] for r in releves.values() for b in r['boutons']))
        vous = [t for t in toutes if re.search(r'\b(vous|votre|vos|veuillez|merci de)\b', t, re.I)]
        note(L, 'H05 tutoiement partout, aucun « vous »', not vous, f"{len(toutes)} textes différents relevés ; avec vouvoiement : {vous or 'aucun'}")
        casse = [t for t in toutes if re.search(r'\b(undefined|null|NaN|\[object|Infinity)\b', t)]
        note(L, 'H06 aucun texte cassé à l\'écran (valeur vide du programme affichée telle quelle)', not casse, str(casse or 'aucun'))
        techniques = [t for t in toutes if re.search(r'\b(IndexedDB|cache|service worker|JSON|upload|download|reset|bug|pixel|px|ID|identifiant|base de données|stockage|erreur \d|exception|timeout|token|sync)\b', t, re.I)]
        note(L, 'H07 aucun mot d\'informatique ou d\'anglais sur les nouveaux écrans', not techniques, str(techniques or 'aucun'))
        longues = sorted(((len(ph.split()), ph) for t in toutes for ph in re.split(r'(?<=[.!?])\s+', t) if len(ph.split()) > 22), reverse=True)
        note(L, 'H08 constat : phrases de plus de 22 mots', 'info', f"{len(longues)} : " + ' | '.join(f"{n} mots : « {ph[:150]} »" for n, ph in longues[:6]))
        note(L, 'H09 accord du nombre : « 1 coup » annoncé pour 0 impact', un.startswith('Tu annonces 1 coup, je compte 0 impact'), f"« {un} »")
        dates = sorted(set(m for t in toutes for m in re.findall(r'\b1 (?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre) \d{4}', t)))
        premiers = sorted(set(m for t in toutes for m in re.findall(r'1er (?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre) \d{4}', t)))
        note(L, 'H10 P2 : le premier du mois s\'écrit « 1er »', not dates and len(premiers) >= 2, f"« 1 » seul : {dates or 'aucun'} ; « 1er » : {premiers}")
        note(L, 'H11 constat : mots du métier gardés tels quels', 'info', str(sorted(set(m for t in toutes for m in re.findall(r"minute d'angle|milliradian|contrôlée|calibre|lot\b|doublé", t, re.I)))))
        note(L, 'H12 P2 : « Nom du lot » à la place de « Désignation »', not any('Désignation' in t for t in toutes) and any(c['etiquette'] == 'Nom du lot' for r_ in releves.values() if r_ for c in r_['champs']), 'aucune occurrence de « Désignation »')
        note(L, 'H13 P2 : « D\'où vient cette règle ? » se touche facilement (44 px de haut au moins)', resume_h >= 43.5, f"{resume_h:.0f} px")
        nouveaux = {n: releves[n] for n in ('accueil, deux armes', 'feuille Ton arme pour les prochaines séries', 'feuille Arme de cette série', 'feuille Réglage de cette série', 'page Mise à jour', 'Matériel, règle dépliée')}
        note(L, 'H14 constat P2 : textes des nouveaux écrans', 'info', ' | '.join(f"{n} : {[x for x in r_['phrases'] if len(x) > 12][:5]} ; boutons {[b['nom'] for b in r_['boutons'] if b['nom'] not in ('Tir', 'Progression', 'Matériel', 'Minuteur')][:6]}" for n, r_ in nouveaux.items()))
        s.fermer()
except Exception:
    import re as _re; tb = traceback.format_exc(); note(L, 'H exception du script', False, str(_re.findall(r'p2_lot_h_mots.py", line (\d+)', tb)) + ' ' + tb[-400:])
sauver('lot_h_resultats.json')
