"""Contrôle négatif : on remet un défaut dans l'appli, l'essai qui le surveille doit échouer.

Chaque fichier touché est rétabli aussitôt. À lancer avec le serveur local en marche (npm run servir), jamais pendant un autre essai.
Usage : python3 essais/controle_negatif.py [mots du nom d'un défaut...]
Pour aller plus vite, la liste peut être partagée entre plusieurs copies du projet, chacune avec son serveur : BASE_ESSAI donne
l'adresse de l'appli de la copie, LOT=i/n le lot à rejouer (un défaut sur n, à partir du i-ième). Chaque lot écrit son fichier ;
essais/assembler_controles.py les réunit et refuse un défaut manquant ou rejoué sur un code différent.
Écrit essais/controle-negatif-<version>.json quand tous les défauts sont rejoués.
"""
import json, os, pathlib, signal, subprocess, sys

R = pathlib.Path(__file__).resolve().parent.parent
BASE = os.environ.get('BASE_ESSAI', 'http://localhost:8090/app/')
LOT = os.environ.get('LOT', '')
ESSAI = os.environ.get('ESSAI', '')   # ne rejouer que les défauts surveillés par cet essai (avec REPRENDRE, après la correction d'un essai)
VERSION = json.loads((R / 'package.json').read_text())['version']
MIN, CSS, MAT, APP, DUR = 'app/js/ecran-minuteur.js', 'app/css/appli.css', 'app/js/ecran-materiel.js', 'app/js/app.js', 'app/js/minuteur.js'
VIS, PHO = 'app/js/vision/photo.js', 'app/js/ecran-photo.js'
PRO, EPR = 'app/js/progression.js', 'app/js/ecran-progression.js'
DES, BAS = 'app/js/dessin-cible.js', 'app/js/base.js'

# (défaut remis, [(fichier, texte en place, texte fautif)...], essai qui doit échouer)
DEFAUTS = [
 ('Premier contrôle, I1 : plus de délai après l\'apparition d\'un bouton', [(MAT, "export const REBOND_MS = 350;", "export const REBOND_MS = 0;")], 'F53'),
 ('Premier contrôle, M1 : match noté seulement à « Série suivante »', [(MIN, "    noterBrouillon();   // à chaque étape : une page rechargée reprend là où le match en était", "")], 'F53'),
 ('Premier contrôle, M2 : annonce qui élargit la page', [(CSS, ".feuille h2, .feuille p, .feuille li, .message { overflow-wrap: anywhere; }", ".feuille h2, .feuille p, .feuille li { overflow-wrap: anywhere; }")], 'F55'),
 ('Premier contrôle, M2 : nom long dans le plein écran', [(CSS, ".minuteur-cours p, .minuteur-cours h1 { overflow-wrap: anywhere; }", "")], 'F55'),
 ('Premier contrôle, M3 : nom en double non relu au moment d\'enregistrer', [(MIN, "if (!erreurs.length && (await base.listerFiches('minuteur_programmes')).some(memeNom))", "if (false)")], 'F56'),
 ('Premier contrôle, M4 : match gardé deux fois', [('app/js/base.js', "  const deja = !!(await reponse(matchs.get(fiche.id)));", "  const deja = false;")], 'F56'),
 ('Premier contrôle, M5 : temps trop large à 200 %', [(CSS, "font-size: min(var(--taille-compteur), 26vw);", "")], 'F55'),
 ('Premier contrôle, M6 : distance à côté des gongs', [(CSS, ".gongs .distance { font: var(--t-sm); font-weight: 700; flex: 1 0 100%; text-align: left; }", ".gongs .distance { font: var(--t-sm); font-weight: 700; flex: none; width: 3.2em; text-align: left; }")], 'F55'),
 ('Premier contrôle, M7 : cerne de la couleur du bouton', [(CSS, ".minuteur-cours :focus-visible { outline: 3px solid var(--cerne); outline-offset: 3px; }", ".minuteur-cours :focus-visible { outline-color: currentColor; }")], 'F55'),
 ('Premier contrôle, M7 : curseur perdu après une action', [(MIN, "  if (avait) (zone.querySelector(`#${avait}`) || zone.querySelector('button')).focus({ preventScroll: true });", "")], 'F55'),
 ('Premier contrôle, M8 : veille, coups comptés sans tir', [(MIN, "    if (tirManque || (ici.mot === 'ATTENTION' && retard > 3000)) {", "    if (false) {")], 'F54'),
 ('Premier contrôle, M9 : abandon en un toucher', [(MIN, "      if (!deuxTemps(ev.currentTarget, 'Confirmer l\\'abandon')) return;", "")], 'F48'),
 ('Premier contrôle, M10 : « 1h30 » accepté', [(DUR, "m = /^(\\d{1,3})[:m](\\d{2})$/.exec(t.replace('min', 'm'));", "m = /^(\\d{1,3})[:hm](\\d{2})$/.exec(t.replace('min', 'm'));")], 'F56'),
 ('Premier contrôle, M11 : Minuteur muet sans stockage', [(MIN, "    ${base.sansStockage() ? AVIS_SANS_STOCKAGE : ''}", "")], 'F56'),
 ('Premier contrôle, M13 : série non corrigible', [(MIN, "    if (!b || performance.now() - depuis < GARDE_MS) return;   // apparus sous le doigt : pas tout de suite", "    return;")], 'F47'),
 ('Premier contrôle, simplicité : « Enregistrer » hors de vue', [(CSS, ".feuille .pied { position: sticky;", ".feuille .pied { position: static;")], 'F55'),
 ('Premier contrôle, simplicité : plein écran sans adresse à lui', [(MIN, "  if (location.hash !== ROUTE_COURS) { try { history.pushState(null, '', ROUTE_COURS); } catch { /* certains cadres l'interdisent */ } }", "")], 'F53'),
 ('Second contrôle, D1 : la garde ne repart pas à chaque étape', [(MIN, "const ids = `${et.passable ? D.i : ''}:` + (h.match", "const ids = (h.match")], 'F57'),
 ('Second contrôle, D2 : gongs et séries qui obéissent dès leur apparition', [
     (MIN, "if (!b || !C || C.valide || performance.now() - C.saisieDepuis < GARDE_MS) return;", "if (!b || !C || C.valide) return;"),
     (MIN, "    if (!b || performance.now() - depuis < GARDE_MS) return;   // apparus sous le doigt : pas tout de suite", "    if (!b) return;"),
     (MIN, "if (ids !== C.boutons) { C.boutons = ids; C.boutonsDepuis = performance.now(); o.assourdir(); }", "if (ids !== C.boutons) { C.boutons = ids; C.boutonsDepuis = performance.now(); }"),
     (MIN, "  o.assourdir();   // « Voir le résultat » ou « Confirmer l'arrêt » touché deux fois : le second toucher ne change rien ici", "")], 'F57'),
 ('Second contrôle, D3 : confirmation qui cède à un toucher double', [(MAT, "  if (bouton.dataset.sur) return performance.now() - Number(bouton.dataset.depuis) >= REBOND_MS;", "  if (bouton.dataset.sur) return true;"), (MAT, "bouton.textContent = texte;\n  o.assourdir();", "bouton.textContent = texte;")], 'F57'),
 ('Second contrôle, D4 : série corrigée perdue au rechargement', [(MIN, "  brancherSeries(form, M0.series, ep.points_par_gong, 'match-series', () => { total(); noter({ series: M0.series }); }, affiche);", "  brancherSeries(form, M0.series, ep.points_par_gong, 'match-series', total, affiche);")], 'F57'),
 ('Second contrôle, D5 : match en attente effacé sans le dire', [(MIN, "      if (enAttente && !deuxTemps(feuille.querySelector('[data-action=\"demarrer\"]'), 'Confirmer : abandonner l\\'autre match')) return;", "")], 'F57'),
 ('Second contrôle, D6 : champ caché sous « Enregistrer » au clavier', [(APP, "    if (r.bottom > q.top - 8 && r.top < q.bottom) feuille.scrollTop += r.bottom - q.top + 8;", "")], 'F57'),
 # Deux protections se recouvrent depuis le troisième contrôle (au départ, puis à chaque nouvelle étape) : le défaut ne revient que si les deux manquent.
 ('Second contrôle, D7 : plein écran ouvert décalé', [(MIN, "  window.scrollTo(0, 0);   // la liste avait pu défiler : le mot et le temps s'ouvrent toujours en haut de l'écran", ""),
                                                      (MIN, "    if (o.$('#min-ou').getBoundingClientRect().top < 0) window.scrollTo(0, 0);", "")], 'F57'),
 ('Second contrôle, D8 : formulaire envoyé deux fois', [(MAT, "  if (feuille.dataset.envoi) return;", "")], 'F56'),
 ('Troisième contrôle, D1 : « Annuler » touché deux fois retire deux impacts', [(APP, "    if (t - (T.defaitA || 0) < REBOND_MS) return;", "")], 'F58'),
 ('Troisième contrôle, D2 : un écran qui obéit dès son apparition', [(APP, "  assourdir();   // l'écran qui vient d'apparaître sous le doigt n'obéit pas à un doigt qui rebondit", "")], 'F58'),
 ('Troisième contrôle, D3 : photo, second toucher au même endroit', [('app/js/ecran-photo.js', "    if (rebond) return;   // un toucher ignoré ne relance pas le tiers de seconde : le suivant, posé, sera pris", "")], 'F58'),
 ('Troisième contrôle, D4 : touche Entrée maintenue', [(APP, "    if (ev.repeat && ev.key === 'Enter' && ev.target instanceof Element && !ev.target.closest('.pas')) ev.preventDefault();", "")], 'F58'),
 ('Troisième contrôle, D5 : écran sourd à chaque étape d\'un programme rapide', [(MIN, "const ids = `${et.passable ? D.i : ''}:` + (h.match", "const ids = `${D.i}:` + (h.match")], 'F58'),
 ('Quatrième contrôle, D1 : Entrée maintenue valide la feuille qui s\'ouvre', [(APP, "    if (ev.repeat && ev.key === 'Enter' && ev.target instanceof Element && !ev.target.closest('.pas')) ev.preventDefault();", "    if (ev.repeat && ev.key === 'Enter' && ev.target instanceof Element && ev.target.closest('button') && !ev.target.closest('.pas')) ev.preventDefault();")], 'F58'),
 ('Quatrième contrôle, D2 : chargement arrivé seul, passé par un toucher qui visait la préparation', [(MIN, "const ids = `${et.passable ? D.i : ''}:` + (h.match", "const ids = (h.match")], 'F58'),
 ('Quatrième contrôle, D3 : photo, un toucher ignoré relance le délai', [('app/js/ecran-photo.js', "    if (rebond) return;   // un toucher ignoré ne relance pas le tiers de seconde : le suivant, posé, sera pris\n    dernier = { t, x: ev.clientX, y: ev.clientY };", "    dernier = { t, x: ev.clientX, y: ev.clientY };\n    if (rebond) return;")], 'F58'),
 # Défaut vu à l'adresse réelle après la mise en ligne de la bêta 5 (MD70) : un écran en retard se dessinait par-dessus un autre.
 ('Après mise en ligne, MD70 : écran du minuteur dessiné après qu\'un autre onglet a été touché', [(MIN, "  if (moi !== o.tour()) return;\n", "")], 'F59'),
 ('Après mise en ligne, MD70 : écran Matériel dessiné en retard', [(MAT, "  if (moi !== o.tour()) return;   // un autre écran a été demandé pendant la lecture\n", "")], 'F59'),
 ('Après mise en ligne, MD70 : photo analysée après avoir quitté l\'écran', [('app/js/ecran-photo.js', "  if (moi !== o.tour()) return;   // l'écran a été quitté pendant la lecture de la photo : rien ne se dessine par-dessus le suivant\n", "")], 'F59'),
 ('Après mise en ligne, MD70 : erreur de caméra affichée après avoir quitté l\'écran', [(APP, "    if (moi !== tour) return;   // l'utilisateur est parti pendant l'ouverture : pas d'écran d'erreur par-dessus le sien\n", "")], 'F59'),
 # Contre-essai indépendant de la 1.0 bêta 6 : actions et résultats en retard (M1 à M6), règlement injoignable (M7), cible simulée pleine (M8).
 ('Contre-essai bêta 6, M6 : cible choisie, puis retour forcé à l\'accueil', [(APP, "    if (ici()) aller('#/tir');   // un onglet touché pendant l'enregistrement : la cible est choisie, on reste où le tireur est allé", "    aller('#/tir');")], 'F60'),
 ('Contre-essai bêta 6, M6 : série terminée, puis retour forcé au résultat', [(APP, "    if (ici()) remplacer(`#/serie/${encodeURIComponent(id)}`);", "    remplacer(`#/serie/${encodeURIComponent(id)}`);")], 'F60'),
 ('Contre-essai bêta 6, M6 : photo validée, puis retour forcé au résultat', [('app/js/ecran-photo.js', "    if (ici()) o.remplacer(", "    o.remplacer(")], 'F60'),
 ('Contre-essai bêta 6, M2 : minuteur démarré derrière un autre écran', [
     (MIN, "  if (!ici()) return;   // un autre écran a été demandé pendant la préparation des sons : le minuteur ne démarre pas derrière lui\n", ""),
     (MIN, "  if (!ici()) { lancement = false; return; }   // un autre écran a été demandé pendant la lecture : rien ne démarre derrière lui\n", "")], 'F60'),
 ('Contre-essai bêta 6, M3 : feuille des sons ouverte sur un autre écran', [(MIN, "  if (!ici()) return;   // écran quitté pendant la lecture : pas de feuille sur l'écran d'après\n", "")], 'F60'),
 ('Contre-essai bêta 6, M3 : feuille d\'un programme ouverte sur un autre écran', [(MIN, "return occupe() || !ici() ? null : liste; };", "return occupe() ? null : liste; };")], 'F60'),
 ('Contre-essai bêta 6, M4 : l\'écran quitté obéit encore', [(APP, "  if (quitte) quitte.inert = true;\n", "")], 'F60'),
 ('Contre-essai bêta 6, M1 : résultat d\'une série dessiné après la lecture du lot', [(APP, "    if (moi !== tour) return;   // un autre écran a été demandé pendant la lecture du lot\n", "")], 'F61'),
 ('Contre-essai bêta 6, M3 : feuille de l\'arme d\'une série ouverte sur un autre écran', [(APP, "  if (!ici()) return;   // écran quitté pendant la lecture : pas de feuille sur l'écran d'après\n", "")], 'F61'),
 ('Contre-essai bêta 6, M5 : résultat d\'un match dessiné après la lecture du lot', [(MIN, "  if (C !== M0) return;   // le minuteur a été quitté pendant la lecture du lot : pas de résultat par-dessus l'écran d'après\n", "")], 'F61'),
 ('Contre-essai bêta 6, M5 : résultat d\'un match demandé après avoir quitté le minuteur', [(MIN, "await noterBrouillon(false); if (C === moi) ecranBilan(); return; }", "await noterBrouillon(false); ecranBilan(); return; }")], 'F61'),
 ('Contre-essai bêta 6, M7 : règlement injoignable, message du navigateur', [(MIN, "  try { r = await fetch('donnees/epreuves-tar.json'); } catch { throw new Error(echec); }", "  r = await fetch('donnees/epreuves-tar.json');")], 'F62'),
 ('Contre-essai bêta 6, M7 : onglet touché de nouveau sans effet', [(APP, "  if (onglet && onglet.getAttribute('href') === location.hash) { ev.preventDefault(); rendre(); }\n", "")], 'F62'),
 ('Contre-essai bêta 6, M8 : « Tirer un coup » sans effet quand le groupe est plein', [(APP, "    for (const large of [1, 1.6, 2.6]) {", "    for (const large of [1]) {"), (APP, "if (!T.source.tirer()) T.pleine = true; };", "T.source.tirer(); };")], 'F62'),
 ('Contre-essai bêta 6, à vérifier : une photo validée efface la série interrompue', [('app/js/base.js', "    if (attente && laSienne(attente.valeur, id)) reglages.delete('brouillon');", "    if (attente) reglages.delete('brouillon');")], 'F62'),
 ('Contre-essai bêta 6, à vérifier : un enregistrement plus ancien arrête le match en cours', [(MIN, "  if (moi !== C) { o.annoncer(annonce, 'minuteur'); return; }\n", "")], 'F61'),
 ('Contre-essai bêta 6, à vérifier : un enregistrement plus ancien efface le match en cours', [('app/js/base.js', "  if (attente && leSien(attente.valeur)) reglages.delete('match_en_cours');", "  if (attente) reglages.delete('match_en_cours');")], 'F61'),
 # Second contrôle de la 1.0 bêta 6 : écritures d'un seul bloc pour ce qui sort d'un lot.
 ('Second contrôle bêta 6 : une série enregistrée de nouveau perd la sortie de cartouches déjà notée', [('app/js/base.js', "  let ligne = { ...serie, id, seance_id: seance.id, nb_impacts: impacts.length, etat: 'terminee', cree_le: serie.cree_le || maintenant, modifie_le: maintenant, ...dejaSorti(ancienne) };", "  let ligne = { ...serie, id, seance_id: seance.id, nb_impacts: impacts.length, etat: 'terminee', cree_le: serie.cree_le || maintenant, modifie_le: maintenant };")], 'F63'),
 ('Second contrôle bêta 6 : un match déjà gardé est gardé de nouveau', [('app/js/base.js', "  const deja = !!(await reponse(matchs.get(fiche.id)));", "  const deja = false;")], 'F63'),
 ('Troisième contrôle bêta 6 : la série gardée reste notée « interrompue » après son enregistrement', [('app/js/base.js', "    if (attente && laSienne(attente.valeur, id)) reglages.delete('brouillon');", "    if (false) reglages.delete('brouillon');")], 'F60'),
 ('Troisième contrôle bêta 6 : une série d\'après photo est gardée sans ses cartouches', [(APP, "  { stock: !infos.simule, lot: etat.arme ? etat.arme.munition_id || null : null,", "  { stock: false, lot: etat.arme ? etat.arme.munition_id || null : null,")], 'F63'),
 ('Second contrôle bêta 6 : verrou d\'écran gardé quand le minuteur est quitté pendant la demande', [(MIN, "    if (C === moi) moi.verrou = verrou; else { try { verrou.release(); } catch { /* déjà rendu */ } }", "    moi.verrou = verrou;")], 'F59'),
 ('Second contrôle bêta 6 : verrou d\'écran gardé quand le tir est quitté pendant la demande', [(APP, "  if (moi !== tour) { if (T.verrou) { try { T.verrou.release(); } catch { /* déjà rendu */ } } T.source.fermer(); return; }", "  if (moi !== tour) { T.source.fermer(); return; }")], 'F59'),
 ('Second contrôle bêta 6, N4 : annonce d\'une action finie en retard montrée par un autre écran', [(APP, "  const cle = annonces.has(ecran) ? ecran : '', texte = annonces.get(cle) || null;", "  const cle = annonces.has(ecran) ? ecran : [...annonces.keys()][0] || '', texte = annonces.get(cle) || null;")], 'F60'),
 ('Second contrôle bêta 6, N1 : en essai sans caméra, trou attendu d\'après l\'arme par défaut', [(APP, "    calibreMm: mode === 'essai' ? source.sim.o.calibreMm : (arme && arme.calibreMm > 0 ? arme.calibreMm : 5.6),", "    calibreMm: arme && arme.calibreMm > 0 ? arme.calibreMm : 5.6,")], 'F64'),
 ('Quatrième contrôle bêta 6, N9 : un coup est encore compté pendant l\'enregistrement de la série', [(APP, "  if (T.fin) return;   // série en cours d'enregistrement : plus rien n'est compté, ce qui est à l'écran est ce qui est gardé\n", "")], 'F60'),
 ('Quatrième contrôle bêta 6, N9 : l\'écran de tir obéit encore pendant l\'enregistrement de la série', [(APP, "  if (ecran) ecran.inert = true;\n", "")], 'F60'),
 # Bêta 7 : photo d'une vraie cible du 30 décembre 2026 (cible mal choisie, trous plus sombres que le noir, bouton sans effet).
 ('Bêta 7 : les trous plus sombres que le noir ne sont pas cherchés', [(VIS, "  sombrePart: 0.6,", "  sombrePart: 0,")], 'F67'),
 ('Bêta 7 : cible toute noire, écart sombre / clair jamais mesuré', [(VIS, "  if (!kc) for (let i = 0; i < N && kc < 4000; i += 7) if (!dehors[i] && rayon[i] > rv + bande && rayon[i] <= rv + p.margeMm) echC[kc++] = gris[i];\n", "")], 'F68'),
 ('Bêta 7 : « Voir toute la cible » montré alors qu\'il ne change rien', [(PHO, "  bVue.hidden = !v.large && vueProche().demi >= P.planche.demiMm;", "  bVue.hidden = false;")], 'F68'),
 ('Bêta 7 : la cible reconnue n\'est jamais proposée', [(PHO, "  const autre = reconnue.meilleur && reconnue.meilleur !== modele.id ? o.cibles().find((c) => c.id === reconnue.meilleur) || null : null;", "  const autre = null;")], 'F65'),
 ('Bêta 7 : impacts montrés avant la réponse sur la cible', [(PHO, "function ecranSuite() { if (P.autre) ecranDoute(); else ecranCorrection(); }", "function ecranSuite() { ecranCorrection(); }")], 'F65'),
 ('Bêta 7 : la cible acceptée n\'est pas gardée', [(APP, "etat.cible = m; await base.ecrireReglage('cible_defaut', m.id); } });", "etat.cible = m; } });")], 'F65'),
 ('Bêta 7 : un modèle dont un anneau attendu manque est quand même retenu', [(VIS, "colle: R.redresse && cercles >= attendus });", "colle: R.redresse });")], 'F66'),
 ('Bêta 7 : la question sur la cible est oubliée au retour sur l\'écran', [(PHO, "  if (P && P.modele.id === etat.cible.id) { ecranSuite(); return; }", "  if (P && P.modele.id === etat.cible.id) { ecranCorrection(); return; }")], 'F66'),
 ('Bêta 7 : « Garder » change quand même la cible du tireur', [(PHO, "  bGarder.onclick = () => {\n    P.refusee = P.autre; P.autre = null;", "  bGarder.onclick = async () => {\n    await o.choisirCible(P.autre.id); P.refusee = P.autre; P.autre = null;")], 'F66'),
 ('Bêta 7 : sans impact, la cible choisie n\'est pas rappelée', [(PHO, "    : `Je n'ai vu aucun impact. Si ta cible n'est pas « ${P.modele.nom} », change de cible, puis reprends la photo. Sinon, touche chaque trou pour l'ajouter.`;", "    : 'Je n\\'ai vu aucun impact. Touche chaque trou pour l\\'ajouter.';")], 'F32'),
 ('Bêta 7, N10 du contrôle précédent : après un enregistrement refusé, le curseur n\'est pas rendu à « Terminer »', [(APP, "    T.el.terminer.focus({ preventScroll: true });\n", "")], 'F70'),
 ('Bêta 7, N10 du contrôle précédent : l\'accueil ne dit pas pourquoi la série attend encore', [(APP, "      annoncer('La série n\\'a pas pu être gardée. Elle t\\'attend ici : libère un peu de place sur le téléphone, puis garde-la.', 'tir');\n", "")], 'F70'),
 ('Contre-essai bêta 7, B7-2 : la photo arrivée sous le doigt après « Garder » obéit au second toucher', [(PHO, "    o.assourdir();   // même raison : la photo arrive sous le doigt (contre-essai de la 1.0 bêta 7, B7-2)\n", "")], 'F66'),
 ('Contre-essai bêta 7, B7-3 : un modèle qui colle avec 3 cercles n\'empêche pas d\'en désigner un autre', [(VIS, "  const bons = essais.filter((e) => e.colle);", "  const bons = essais.filter((e) => e.colle && e.cercles >= cerclesMin);")], 'F66'),
 ('Contre-essai bêta 7 : après « Garder », rien ne rappelle la question', [(PHO, "    P.refusee = P.autre; P.autre = null;", "    P.autre = null;")], 'F66'),
 ('Second contrôle bêta 7, S-1 : « Choisir une autre photo » obéit pendant l\'analyse avec la nouvelle cible', [(PHO, "    for (const b of [bCible, bGarder, bAutre]) { b.setAttribute('aria-disabled', 'true'); b.onclick = null; }", "    for (const b of [bCible, bGarder]) { b.setAttribute('aria-disabled', 'true'); b.onclick = null; }")], 'F65'),
 ('Second contrôle bêta 7 : le conseil « sans ombre sur le rond noir » n\'est pas donné', [(PHO, "<li>Sans ombre sur le rond noir : une ombre fine peut passer pour des trous.</li>", "")], 'F32'),
 ('Bêta 7 : choix de la cible, seule la taille du rond noir est écrite', [(APP, "<span class=\"muet\">${e(tailleCible(m))}</span>", "<span class=\"muet\">Rond noir de ${e(enMm(m.visuel_mm))} mm</span>")], 'F69'),
 # 1.0 bêta 8 : trous comptés d'après leur noyau sur un carton à fond sombre, carabine 100 m, gongs.
 ('Bêta 8 : les trous ne sont plus comptés d\'après leur noyau', [(VIS, "    infos.fondSombre = ns > 0 && ns >= p.noyauPartMasque * nm", "    infos.fondSombre = false && ns >= p.noyauPartMasque * nm")], 'F71'),
 ('Bêta 8 : deux trous qui partagent un noyau sont comptés pour un', [(VIS, "        if (!n.rond) while (r.etalement * q > limite && k < p.amasMax) r = grappes(n.pts, ++k);\n", "")], 'F71'),
 ('Bêta 8 : un lambeau de carton déchiré est compté comme un impact', [(VIS, "{ infos.lambeaux++; continue; }", "{ infos.lambeaux++; }")], 'F71'),
 ('Bêta 8 : un petit noyau est écarté', [(VIS, "  noyauAirePart: 0.15,", "  noyauAirePart: 0.5,")], 'F71'),
 ('Bêta 8 : le fond perforé cache de nouveau les trous', [(VIS, "  sombreFermeMm: 0.8,", "  sombreFermeMm: 0,")], 'F72'),
 ('Bêta 8 : l\'ombre au bord d\'un trou clair passe pour un noyau', [(VIS, " && (!nc || ps / ns >= pc / nc);", ";")], 'F73'),
 ('Bêta 8 : un trou rond plus grand que la taille indiquée est compté plusieurs fois', [(VIS, "        n.rond = estRond(n) && diametre(n) <= plafond;", "        n.rond = false;")], 'F67'),
 ('Bêta 8 : la carabine 300 m est encore proposée dans le choix', [(APP, "const ciblesTir = () => ciblesConnues().filter((c) => c.choix !== false || (etat.cible && etat.cible.id === c.id));", "const ciblesTir = () => ciblesConnues();")], 'F74'),
 ('Bêta 8 : la cible retirée du choix disparaît même pour qui l\'a pour cible', [(APP, "const ciblesTir = () => ciblesConnues().filter((c) => c.choix !== false || (etat.cible && etat.cible.id === c.id));", "const ciblesTir = () => ciblesConnues().filter((c) => c.choix !== false);")], 'F74'),
 ('Bêta 8 : la distance proposée pour la carabine 100 m n\'est pas 100 m', [(APP, "'c200-50': 100, ", "")], 'F74'),
 ('Bêta 8 : la carabine 100 m n\'est pas proposée', [('app/donnees/cibles.json', '   "cordon_mm": 1.5,\n   "carton_mm": [\n    520,\n    530\n   ],\n   "famille": "zones",\n   "version": "V1"', '   "cordon_mm": 1.5,\n   "carton_mm": [\n    520,\n    530\n   ],\n   "famille": "zones",\n   "version": "V2"')], 'F74'),
 ('Bêta 8 : le rond noir de la C200 à 50 % n\'est pas celui de la zone 6', [('app/donnees/cibles.json', '   "visuel_mm": 200,\n   "visuel_zones": "6 à 10",\n   "source": "Règlement TAR FFTir, saison 2025-2026, diffusion du 12/01/2026, chapitre VII.1, page 45 (dimensions)', '   "visuel_mm": 240,\n   "visuel_zones": "5 à 10",\n   "source": "Règlement TAR FFTir, saison 2025-2026, diffusion du 12/01/2026, chapitre VII.1, page 45 (dimensions)')], 'F74'),
 ('Bêta 8 : la page des cibles annonce encore les gongs pour plus tard', [(APP, "Les gongs du TAR ne sont pas une cible à filmer : ils se comptent pendant le match, dans le Minuteur (épreuves 830 et 832).", "Les gongs du TAR arrivent dans une prochaine version.")], 'F75'),
 ('Bêta 8 : le bouton « Ouvrir le Minuteur » ne mène nulle part', [(APP, "  $('#btn-cible-minuteur').onclick = () => aller('#/minuteur');", "")], 'F75'),
 ('Bêta 8, contre-essai B8-1 : un groupement serré qui ne fait qu\'un trou rond est compté pour un seul impact', [(VIS, "        n.rond = estRond(n) && diametre(n) <= plafond;", "        n.rond = estRond(n);")], 'F76'),
 ('Bêta 8, contre-essai B8-6 : un amas seul sur le carton, sans taille indiquée, est compté deux fois', [(VIS, "      const trouEtale = indices.length ? Math.min(p.trouMaxMm, Math.max(trou, milieuDe(indices))) : trou;", "      const trouEtale = trou;")], 'F76'),
 ('Bêta 8, second contrôle S2-1 : sans aucune taille connue, un groupement seul est donné pour un impact sûr', [(VIS, "impacts.push(enMm(c[0], c[1], sansTaille || n.k > 1 ||", "impacts.push(enMm(c[0], c[1], n.k > 1 ||")], 'F76'),
 ('Bêta 8, contre-essai B8-1 : sans trou à désigner, le message envoie chercher hors du carton seulement', [(PHO, "Aucun trou ne me paraît assez grand pour une balle de plus : touche l'endroit du trou oublié. Plusieurs balles ont pu passer dans le même trou, ou l'une est hors du carton.", "Aucun trou ne me paraît assez grand pour deux balles : touche l'endroit du trou oublié. Il est peut-être hors du carton.")], 'F40'),
 ('Bêta 8 : le toucher absorbé par un nouvel écran retire le clavier à son titre', [(APP, "    sourd.addEventListener('mousedown', (ev) => ev.preventDefault());\n", "")], 'F58'),
 ('Bêta 9 : un tir simulé entre dans les courbes', [(PRO, "export const compte = (s) => !!s && !s.simule && s.nb_impacts > 0 && jourDe(s.debut_le) !== null;", "export const compte = (s) => !!s && s.nb_impacts > 0 && jourDe(s.debut_le) !== null;")], 'F77'),
 ('Bêta 9 : le tir simulé disparaît de l\'historique', [(EPR, "${G.parJour(series).map((j) => jourHtml(j, impacts)).join('')}", "${G.parJour(series.filter(G.compte)).map((j) => jourHtml(j, impacts)).join('')}")], 'F77'),
 ('Bêta 9 : les séries d\'une autre cible sont mêlées à la courbe', [(PRO, "    if (!compte(s) || s.cible_id !== cible) return false;", "    if (!compte(s)) return false;")], 'F78'),
 ('Bêta 9 : une série de 2 impacts entre dans le groupement moyen', [(PRO, "const groupes = liste.filter((s) => s.nb_impacts >= IMPACTS_MIN && fini(s.dispersion_mm))", "const groupes = liste.filter((s) => s.nb_impacts >= 1 && fini(s.dispersion_mm))")], 'F78'),
 ('Bêta 9 : points par coup calculés comme la moyenne des séries, pas les points du jour divisés par ses coups', [(PRO, "pointsParCoup: coups ? notees.reduce((n, s) => n + s.score_total, 0) / coups : null,", "pointsParCoup: coups ? notees.reduce((n, s) => n + s.score_total / s.nb_impacts, 0) / notees.length : null,")], 'F78'),
 ('Bêta 9 : la tendance du groupement est dite à l\'envers', [(EPR, "valeur: (s) => s.groupementMm, mieuxEnBas: true,", "valeur: (s) => s.groupementMm, mieuxEnBas: false,")], 'F78'),
 ('Bêta 9 : les points sont dessinés à l\'envers (le plus grand en bas)', [(PRO, "    y: haut > 0 ? 100 * (echelle.haut - p.v) / haut : 50,", "    y: haut > 0 ? 100 * (p.v - echelle.bas) / haut : 50,")], 'F78'),
 ('Bêta 9 : les points sont posés à intervalles égaux, pas à leur date', [(PRO, "    x: large > 0 ? 100 * (p.s.rang - domaine.x0) / large : 50,", "    x: liste.length > 1 ? 100 * p.i / (liste.length - 1) : 50,")], 'F78'),
 ('Bêta 9 : la droite de tendance s\'arrête à l\'avant-dernière séance', [(PRO, "  const x0 = Math.min(...P.map((p) => p.x)), x1 = Math.max(...P.map((p) => p.x));", "  const x0 = Math.min(...P.map((p) => p.x)), x1 = P[P.length - 2].x;")], 'F78'),
 ('Bêta 9 : l\'échelle ne descend pas jusqu\'à la plus petite valeur', [(PRO, "const bas = Math.max(plancher, net(Math.floor(min / pas + 1e-9) * pas)), haut", "const bas = Math.max(plancher, net(Math.ceil(min / pas + 1e-9) * pas)), haut")], 'F78'),
 ('Bêta 9 : un toucher sur la courbe ne tient pas compte de sa place dans l\'écran', [(EPR, "pc = b.width > 0 ? 100 * (ev.clientX - b.left) / b.width : 0;", "pc = b.width > 0 ? 100 * ev.clientX / b.width : 0;")], 'F79'),
 ('Bêta 9 : la séance choisie n\'est marquée que sur la courbe touchée', [(EPR, "    for (const t of traces) {\n      for (const p of t.querySelectorAll('.point')) p.classList.toggle('choisi', Number(p.dataset.i) === i);", "    for (const t of traces.slice(0, 1)) {\n      for (const p of t.querySelectorAll('.point')) p.classList.toggle('choisi', Number(p.dataset.i) === i);")], 'F79'),
 ('Bêta 9 : les flèches du clavier ne font rien sur la courbe', [(EPR, "      const vers = { ArrowLeft: voisin(-1), ArrowRight: voisin(1), Home: rangs[0], End: rangs[rangs.length - 1] }[ev.key];", "      const vers = undefined;")], 'F79'),
 ('Bêta 9 : « Voir cette séance » ne donne pas le clavier au jour', [(EPR, "titre.scrollIntoView({ block: 'start' }); titre.focus({ preventScroll: true });", "titre.scrollIntoView({ block: 'start' });")], 'F79'),
 ('Bêta 9 : un record sur une série de 2 impacts', [(PRO, ".filter((s) => s.nb_impacts >= IMPACTS_RECORD)", ".filter((s) => s.nb_impacts >= 1)")], 'F79'),
 ('Bêta 9 : à égalité, le record passe à la série la plus récente', [(PRO, "(!groupement || s.dispersion_mm < groupement.valeur)", "(!groupement || s.dispersion_mm <= groupement.valeur)")], 'F79'),
 ('Bêta 9 : la période ne filtre rien', [(PRO, "    return (!du || jour >= du) && (!au || jour <= au);", "    return true;")], 'F80'),
 ('Bêta 9 : la vue « 1 mois » remonte à deux mois', [(PRO, "premier = new Date(Date.UTC(a, m - 1 - Number(mois[1]), 1)),", "premier = new Date(Date.UTC(a, m - 2 - Number(mois[1]), 1)),")], 'F80'),
 ('Bêta 9, B9-4 du contre-essai : « 1 mois » vaut 30 jours glissants, pas un mois de calendrier', [(EPR, "const PERIODES = [['1m', '1 mois', 'depuis un mois'], ['3m', '3 mois', 'depuis trois mois'], ['tout', 'Tout', '']];", "const PERIODES = [['30', '1 mois', 'depuis un mois'], ['90', '3 mois', 'depuis trois mois'], ['tout', 'Tout', '']];")], 'F80'),
 ('Bêta 9 : le choix de l\'arme ne filtre rien', [(PRO, "    if (arme !== null && cleArme(s) !== arme) return false;\n", "")], 'F80'),
 ('Bêta 9 : regarder une autre cible change la cible de tir', [(EPR, "{ F.cible = ev.target.value; F.arme = null; evolution(series, '#evo-cible'); };", "{ F.cible = ev.target.value; F.arme = null; o.etat.cible = o.cibleDe(F.cible); evolution(series, '#evo-cible'); };")], 'F80'),
 ('Bêta 9 : le clavier est perdu après un changement de filtre', [(EPR, "  if (garder && $(garder)) $(garder).focus({ preventScroll: true });\n", "")], 'F80'),
 ('Bêta 9 : sur une période, la courbe ne s\'étend que d\'une séance à l\'autre', [(EPR, "const domaine = bornes.du ? { x0: G.rangDuJour(bornes.du), x1: Math.max(rangJour, L.length ? L[L.length - 1].rang : rangJour) } : L.length", "const domaine = L.length")], 'F80'),
 ('Bêta 9 : le jour d\'une séance est celui de Greenwich, pas celui du téléphone', [(PRO, "`${d.getFullYear()}-${deux(d.getMonth() + 1)}-${deux(d.getDate())}`;", "`${d.getUTCFullYear()}-${deux(d.getUTCMonth() + 1)}-${deux(d.getUTCDate())}`;")], 'F81'),
 ('Bêta 9 : l\'historique va du plus ancien au plus récent', [(PRO, "sort((a, b) => instant(b) - instant(a) || 0)", "sort((a, b) => instant(a) - instant(b) || 0)")], 'F81'),
 ('Bêta 9 : une série à la date illisible fait planter la liste', [(APP, "return Number.isNaN(d.getTime()) ? 'Date inconnue' : (s.date_corrigee ? jourCourt : dateCourte).format(d).replace(", "return (s.date_corrigee ? jourCourt : dateCourte).format(d).replace(")], 'F81'),
 ('Bêta 9 : l\'écran s\'ouvre sur la dernière cible tirée, pas sur celle du tireur', [(EPR, "F.cible = o.etat.cible && C.cibles.some((c) => c.id === o.etat.cible.id) ? o.etat.cible.id : C.cibles[0].id;", "F.cible = C.cibles[0].id;")], 'F82'),
 ('Bêta 9 : la dernière valeur sort de sa carte quand le texte est grossi', [(CSS, ".marge-fin { visibility: hidden; padding-left: var(--e-3);", ".marge-fin { display: none; padding-left: var(--e-3);")], 'F82'),
 ('Bêta 9 : les boutons de période ne passent pas à la ligne', [(CSS, ".segments { display: flex; flex-wrap: wrap; gap: var(--e-1); }", ".segments { display: flex; gap: var(--e-1); }")], 'F82'),
 ('Bêta 9 : valeurs toutes égales, échelle sans hauteur', [(PRO, "  if (max - min < 1e-9) { const marge = Math.abs(max) > 0 ? Math.abs(max) * 0.1 : 1; min -= marge; max += marge; }\n", "")], 'F82'),
 ('Bêta 9 : des séances toutes pareilles sont dites variables, jamais stables', [(PRO, "  return t.dispersion < STABLE * repere ? 'stable' : 'variable';", "  return 'variable';")], 'F82'),
 ('Bêta 9 : sans aucun point à toucher, la lecture et son bouton restent là, vides', [(EPR, "+ (dessinee ? '<p class=\"message\" role=\"status\" id=\"evo-lecture\"></p>", "+ (true ? '<p class=\"message\" role=\"status\" id=\"evo-lecture\"></p>")], 'F82'),
 ('Bêta 9 : la lecture invente un groupement pour une séance qui n\'en a pas', [(EPR, "const morceaux = [s.groupementMm !== null ? `groupement moyen ${MESURES.groupement.ecrire(s.groupementMm)}` : '',", "const morceaux = [`groupement moyen ${MESURES.groupement.ecrire(s.groupementMm || 0)}`,")], 'F82'),
 ('Bêta 9, coups tirés : corriger les coups ne fait pas suivre le lot', [('app/js/base.js', "    if (r.lot) lots.put(r.lot);\n    series.put(r.ligne); ligne = r.ligne;", "    series.put(r.ligne); ligne = r.ligne;")], 'F83'),
 ('Bêta 9, coups tirés : corrigé à la baisse, les cartouches ne retournent pas dans le lot', [('app/js/base.js', "sorties = n >= avant ? avant + Math.min(n - avant, stock) : n;", "sorties = n >= avant ? avant + Math.min(n - avant, stock) : avant;")], 'F83'),
 ('Bêta 9, coups tirés : moins de coups que d\'impacts est accepté', [(APP, "    if (!(n >= mini)) {", "    if (Number.isNaN(n)) {")], 'F83'),
 ('Bêta 9, coups tirés : la feuille repart du nombre d\'impacts, pas du nombre déjà corrigé', [(APP, "const actuel = Math.max(impacts, serie.coups_annonces > 0 ? Math.round(serie.coups_annonces) : 0), mini", "const actuel = impacts, mini")], 'F83'),
 ('Bêta 9, coups tirés : la correction est proposée sur un tir simulé', [(APP, "${serie.simule ? '' : '<button class=\"bouton discret compact\" id=\"btn-coups\"", "${false ? '' : '<button class=\"bouton discret compact\" id=\"btn-coups\"")], 'F83'),
 ('Bêta 9, coups tirés : la progression divise les points par les impacts, pas par les coups tirés', [(PRO, "    const coups = notees.reduce((n, s) => n + coupsDe(s), 0);", "    const coups = notees.reduce((n, s) => n + s.nb_impacts, 0);")], 'F83'),
 ('Bêta 9, coups tirés : la lecture d\'une séance tait les coups sans impact', [(EPR, "${s.coups > s.impacts ? `${pluriel(s.coups, 'coup')} pour ${pluriel(s.impacts, 'impact')}` : pluriel(s.impacts, 'impact')}", "${pluriel(s.impacts, 'impact')}")], 'F83'),
 ('Bêta 9 : avec deux séances, une droite de tendance est tracée quand même', [(PRO, "  if (P.length < SEANCES_TENDANCE) return null;", "  if (P.length < 2) return null;")], 'F82'),
 ('Bêta 9 : une période sans séance est annoncée comme un mois, quelle qu\'elle soit', [(EPR, "Aucune séance ${(PERIODES.find((x) => x[0] === F.periode) || PERIODES[0])[2]}.", "Aucune séance ${PERIODES[0][2]}.")], 'F80'),
 ('Bêta 9 : soixante points serrés restent tous affichés, les uns sur les autres', [(CSS, ".trace-courbe.dense .point:not(.choisi) { visibility: hidden; }\n", "")], 'F84'),
 ('Bêta 9, B9-1 du contre-essai : un sens est annoncé dès que la droite bouge de 5 %, même sur des séances en désordre', [(PRO, "const nette = pente !== 0 && Math.abs(pente) >= (SEUILS_PENTE[n - 3] || 1.960) * erreur;", "const nette = pente !== 0;")], 'F85'),
 ('Bêta 9, B9-1 : sans tendance nette, la droite reste penchée', [(EPR, ": { debut: t.moyenne, fin: t.moyenne }) : null;", ": { debut: t.debut, fin: t.fin }) : null;")], 'F85'),
 ('Bêta 9, B9-1 : la droite et la phrase dépassent le maximum de la cible', [(EPR, "const borner = (v) => Math.max(0, Math.min(nom === 'points' ? plafond : Infinity, v));", "const borner = (v) => v;")], 'F85'),
 ('Bêta 9, B9-1 : « varie » n\'est jamais dit, tout ce qui n\'est pas net est « stable »', [(PRO, "  return t.dispersion < STABLE * repere ? 'stable' : 'variable';", "  return 'stable';")], 'F85'),
 ('Bêta 9, B9-2 : une série sans date est rangée au 1er janvier 1970', [(PRO, "  if (!(typeof iso === 'string' && iso.trim()) && !(iso instanceof Date)) return null;   // une date absente (nulle) n'est pas le 1er janvier 1970\n", "")], 'F81'),
 ('Bêta 9, B9-2 : la ligne d\'une série sans date affiche 1970', [(APP, "const d = new Date(typeof s.debut_le === 'string' && s.debut_le.trim() ? s.debut_le : NaN);", "const d = new Date(s.debut_le);")], 'F81'),
 ('Bêta 9, B9-3 : une séance datée d\'après aujourd\'hui disparaît des vues « 1 mois » et « 3 mois »', [(PRO, "${deux(Math.min(j, dernierJour))}`, au: null };", "${deux(Math.min(j, dernierJour))}`, au: aujourdHui };")], 'F81'),
 ('Bêta 9, B9-3 : rien ne signale une séance datée d\'après aujourd\'hui', [(EPR, "${aVenir ? ` <span id=\"evo-a-venir\">", "${false ? ` <span id=\"evo-a-venir\">")], 'F81'),
 ('Bêta 9, B9-3 : l\'axe dit « aujourd\'hui » alors qu\'il finit plus tard', [(EPR, "const jusquAujourdHui = !!bornes.du && domaine.x1 === rangJour,", "const jusquAujourdHui = !!bornes.du,")], 'F81'),
 ('Bêta 9, B9-5 : un lot vidé par la correction des coups n\'est pas annoncé', [(APP, "if (mu && mu.sorties < mu.cartouches && mu.reste === 0) { const manque", "if (false) { const manque")], 'F83'),
 ('Bêta 9, B9-5 : quatre chiffres tapés sont coupés à trois en silence', [(APP, "<input id=\"serie-coups\" type=\"text\" inputmode=\"numeric\" autocomplete=\"off\" maxlength=\"4\"", "<input id=\"serie-coups\" type=\"text\" inputmode=\"numeric\" autocomplete=\"off\" maxlength=\"3\"")], 'F83'),
 # Surveillé par F86 (dates du téléphone figées) et plus par F78 : le défaut ne se voit que si la dernière date s'écrit sans année,
 # donc pas un jour où le tracé passe d'une année à l'autre. Le 1er janvier 2027, F78 ne le voyait plus (1.0 bêta 10).
 ('Bêta 9, B9-6 : le nom lu de la courbe finit par deux points', [(EPR, "sansPoint = (texte) => texte.replace(/\\.$/, '');", "sansPoint = (texte) => texte;")], 'F86'),
 ('Bêta 9, B9-7 : la séance choisie est perdue au retour d\'une série', [(EPR, "  const gardee = rangs.find((i) => L[i].jour === F.jour);", "  const gardee = undefined;")], 'F79'),
 ('Bêta 9, B9-7 : après une nouvelle série, l\'écran reste sur l\'ancienne séance choisie', [(EPR, "  if (F.vu !== vu) { F.vu = vu; F.jour = null; }\n", "")], 'F79'),
 ('Bêta 9, B9-8 : la ligne d\'une série tait ses coups sans impact', [(APP, "const coups = s.coups_annonces > s.nb_impacts ? Math.round(s.coups_annonces) : 0;   // des coups tirés sans impact : la ligne le dit", "const coups = 0;")], 'F83'),
 ('Bêta 9, B9-8 : la phrase d\'une séance seule tait ses coups sans impact', [(EPR, "s.coups > s.impacts ? `${pluriel(s.coups, 'coup')} pour ${pluriel(s.impacts, 'impact')}` : ''].filter(Boolean).join(', ') || pluriel(s.impacts, 'impact')}. La courbe", "''].filter(Boolean).join(', ') || pluriel(s.impacts, 'impact')}. La courbe")], 'F83'),
 ('Bêta 9, second contrôle : le premier du mois s\'écrit « 1 janvier »', [(EPR, "return { format: (d) => f.format(d).replace(/(^|\\s)1 (?=\\p{L})/u, '$11er ') }; };", "return { format: (d) => f.format(d) }; };")], 'F86'),
 ('Bêta 9, second contrôle : sous un axe à cheval sur deux années, les dates n\'ont pas d\'année', [(EPR, "const ecrireJour = jour0.getFullYear() === cetteAnnee && jour1.getFullYear() === cetteAnnee ? jourCourt : jourAn;", "const ecrireJour = jourCourt;")], 'F86'),
 ('Bêta 9, troisième contrôle : la ligne d\'une série écrit « 1 janv. » sous le titre « 1er janvier »', [(APP, ".format(d).replace(/(^|\\s)1 (?=\\p{L})/u, '$11er '); };   // « 1er déc. », comme dans les titres des jours", ".format(d); };")], 'F86'),
 ('Bêta 9 : la vue « 3 mois » part d\'un mois trop court en fin de février', [(PRO, "${deux(Math.min(j, dernierJour))}`, au: null };", "${deux(j)}`, au: null };")], 'F86'),
 # 1.0 bêta 10 : trois remarques du tireur (une fausse seconde étape, pas de chemin vers les courbes, rien ne montrait que c'était gardé).
 ('Bêta 10, C : le bouton « Tirer ma première série » revient dans Progression vide', [(EPR, "<p>Pour tirer, va dans l'onglet Tir.</p></div>`);", "<p>Pour tirer, va dans l'onglet Tir.</p><button class=\"bouton\" id=\"btn-premiere\">Tirer ma première série</button></div>`);")], 'F87'),
 ('Bêta 10, C : Progression vide ne dit plus que les courbes viennent toutes seules', [(EPR, "<p>Tes courbes apparaîtront ici toutes seules, après ta première série.</p>", "")], 'F87'),
 ('Bêta 10, C : Progression vide ne dit plus où tirer', [(EPR, "<p>Pour tirer, va dans l'onglet Tir.</p>", "")], 'F87'),
 ('Bêta 10, C : aucune phrase après l\'enregistrement', [(APP, "  gardee = id;\n", "")], 'F88'),
 ('Bêta 10, C : aucune phrase après un tir à la caméra', [(APP, "  gardee = id;\n", "")], 'F16'),
 ('Bêta 10, C : « Série gardée » redite à chaque ouverture d\'un résultat', [(APP, "  const vientDeGarder = gardee === id;", "  const vientDeGarder = true;")], 'F88'),
 ('Bêta 10, C : la phrase d\'une série s\'affiche sur le résultat d\'une autre', [(APP, "  const vientDeGarder = gardee === id;", "  const vientDeGarder = gardee !== null;")], 'F88'),
 ('Bêta 10, C : un tir simulé annonce une progression à jour', [('app/js/app.js', '    : vientDeGarder && !serie.simule ? `<p class="message confirme"', '    : vientDeGarder ? `<p class="message confirme"')], 'F88'),
 ('Bêta 10, C : « gardée » dit alors que rien ne sera gardé (sans stockage)', [('app/js/app.js', '  const sansRien = base.sansStockage();', '  const sansRien = false;')], 'F88'),
 ('Bêta 10, C : la phrase « gardée » sous le tracé, hors de vue', [(APP, "    ${garde}\n    ${annonce ? `<p class=\"message alerte\" role=\"status\" id=\"annonce-serie\">${e(annonce)}</p>` : ''}", "    ${annonce ? `<p class=\"message alerte\" role=\"status\" id=\"annonce-serie\">${e(annonce)}</p>` : ''}"),
                                                                    (APP, "    ${photoSerie}\n    <section class=\"mesures\" aria-label=\"Mesures\">", "    ${photoSerie}\n    ${garde}\n    <section class=\"mesures\" aria-label=\"Mesures\">")], 'F88'),
 ('Bêta 10, D : le résultat n\'a pas de bouton vers les courbes', [(APP, "il se compte à la jauge.</p>`, versCourbes, 'resultat');\n  $('#btn-courbes').onclick = () => aller('#/progression');\n", "il se compte à la jauge.</p>`, '', 'resultat');\n")], 'F89'),
 ('Bêta 10, D : « Mes courbes » ramène à l\'onglet Tir', [(APP, "  $('#btn-courbes').onclick = () => aller('#/progression');", "  $('#btn-courbes').onclick = () => aller('#/tir');")], 'F89'),
 ('Bêta 10, D : « Mes courbes » remplace l\'écran : le retour du navigateur ne ramène plus au résultat', [(APP, "  $('#btn-courbes').onclick = () => aller('#/progression');", "  $('#btn-courbes').onclick = () => remplacer('#/progression');")], 'F89'),
 ('Bêta 10, D : « Mes courbes » sur la ligne du titre', [(CSS, ".page.resultat > header { flex-wrap: wrap; row-gap: 0; }", "")], 'F89'),
 ('Bêta 10, D : bouton « Mes courbes » sans sa flèche', [(APP, "id=\"btn-courbes\">${icone('gauche')}Mes courbes</button>", "id=\"btn-courbes\">Mes courbes</button>")], 'F89'),
 ('Bêta 10, D : bouton « Mes courbes » plus petit que le doigt', [(APP, "<button class=\"bouton discret compact\" id=\"btn-courbes\">", "<button class=\"bouton discret compact\" id=\"btn-courbes\" style=\"min-height:0;padding-block:0\">")], 'F89'),
 ('Bêta 10, G : vignettes de l\'historique sans impacts', [(EPR, "o.ligneSerie(s, impacts.get(s.id))", "o.ligneSerie(s)")], 'F90'),
 ('Bêta 10, G : « Dernière série » sans impacts', [(APP, "${ligneSerie(series[0], derniere ? derniere.impacts : null)}", "${ligneSerie(series[0])}")], 'F90'),
 ('Bêta 10, G : toutes les vignettes portent les impacts de la même série', [(EPR, "o.ligneSerie(s, impacts.get(s.id))", "o.ligneSerie(s, impacts.values().next().value)")], 'F90'),
 ('Bêta 10, G : impacts placés de travers dans les vignettes (x et y échangés)', [(BAS, "    par.get(m.serie_id).push({ n: m.ordre, xMm: m.x, yMm: m.y });", "    par.get(m.serie_id).push({ n: m.ordre, xMm: m.y, yMm: m.x });")], 'F90'),
 ('Bêta 10, G : vignettes avec des numéros illisibles', [(DES, "      if (petit) continue;\n", "")], 'F90'),
 ('Bêta 10, G : points de vignette trop petits pour se voir', [(DES, "const POINT_VIGNETTE = 10;", "const POINT_VIGNETTE = 40;")], 'F90'),
 ('Bêta 10, G : le tracé du résultat perd ses numéros', [(DES, "    const petit = !!options.vignette;", "    const petit = true;")], 'F90'),
 ('Bêta 10, G : une lecture par série, l\'une après l\'autre, pour l\'historique', [(EPR, "  const [series, impacts] = await Promise.all([o.listerSeries(), o.listerImpacts()]);", "  const series = await o.listerSeries(), impacts = new Map();\n  for (const s of series) { impacts.set(s.id, []); for (let k = 0; k < 40; k++) await o.listerSeries(); impacts.set(s.id, (await o.listerImpacts()).get(s.id) || []); }")], 'F90'),
 ('Bêta 10, contre-essai B10-1 : deux messages empilés sur un tir simulé', [('app/js/app.js', "ce n'est pas un résultat de stand.${essaiGarde}</p>` : ''}", 'ce n\'est pas un résultat de stand.</p><p class="message">${essaiGarde}</p>` : \'\'}')], 'F88'),
 ("Bêta 10, contre-essai B10-2 : sans stockage, l'avertissement du résultat ne s'affiche qu'une fois", [('app/js/app.js', '  const garde = sansRien ? \'<p class="message alerte" role="status" id="serie-non-gardee">', '  const garde = sansRien && vientDeGarder ? \'<p class="message alerte" role="status" id="serie-non-gardee">')], 'F88'),
 ('Bêta 10, série refusée : une photo refusée par le stockage, et rien ne le dit', [('app/js/ecran-photo.js', "      o.ouvrirFeuille('La série n\\'a pas pu être gardée', `<p>${o.e(o.raisonRefus(err))", "      if (false) o.ouvrirFeuille('La série n\\'a pas pu être gardée', `<p>${o.e(o.raisonRefus(err))")], 'F91'),
 ('Bêta 10, série refusée : après une photo refusée, « Valider » reste éteint', [('app/js/ecran-photo.js', "      bouton.removeAttribute('aria-disabled'); bouton.onclick = valider;\n", '')], 'F91'),
 ('Bêta 10, série refusée : une série interrompue refusée par le stockage, et rien ne le dit', [('app/js/app.js', "        if (ici()) ouvrirFeuille('La série n\\'a pas pu être gardée', `<p>${e(raisonRefus(err))}</p><p>Elle t'attend toujours ici", "        if (false) ouvrirFeuille('La série n\\'a pas pu être gardée', `<p>${e(raisonRefus(err))}</p><p>Elle t'attend toujours ici")], 'F91'),
 ('Bêta 10, série refusée : après un refus, le bouton de la série interrompue reste sans effet', [('app/js/app.js', "        bouton.removeAttribute('aria-busy');\n        if (ici()) ouvrirFeuille(", '        if (ici()) ouvrirFeuille(')], 'F91'),
 ("Bêta 10, contre-essai B10-7 : la feuille montre le texte brut de l'erreur du navigateur", [('app/js/app.js', '  const sienne = !!err && err.constructor === Error && !!err.message;', '  const sienne = !!err && !!err.message;')], 'F91'),
 ('Bêta 10, contre-essai B10-7 : même texte brut après « Terminer »', [('app/js/app.js', '  const sienne = !!err && err.constructor === Error && !!err.message;', '  const sienne = !!err && !!err.message;')], 'F70'),
 ("Bêta 10, contre-essai B10-8 : photo refusée après avoir quitté l'écran, et rien ne le dit", [('app/js/ecran-photo.js', "      if (!ici()) { o.annoncer('La série d\\'après photo n\\'a pas pu être gardée. Libère un peu de place sur le téléphone, puis rouvre « Analyser une photo » pour la valider.'); return; }", '      if (!ici()) return;')], 'F91'),
 ("Bêta 10, contre-essai B10-8 : photo refusée après avoir quitté l'écran, annoncée seulement sur l'accueil", [('app/js/ecran-photo.js', "puis rouvre « Analyser une photo » pour la valider.'); return; }", "puis rouvre « Analyser une photo » pour la valider.', 'tir'); return; }")], 'F91'),
 # --- 1.0 bêta 11 : K (l'appli dit quand elle voit mal les trous) et L (grande photo analysée en grand)
 ('Bêta 11, L : la photo est de nouveau réduite à 1600 points', [('app/js/ecran-photo.js', "export const COTE_PHOTO = 2600;", "export const COTE_PHOTO = 1600;")], 'F93'),
 ('Bêta 11, L : une petite photo est agrandie', [('app/js/ecran-photo.js', "const k = Math.min(1, COTE_PHOTO / Math.max(w0, h0)),", "const k = COTE_PHOTO / Math.max(w0, h0),")], 'F93'),
 ("Bêta 11, K : l'alerte « je vois mal les trous » ne s'affiche jamais", [('app/js/ecran-photo.js', "  $('#photo-mal-vue').hidden = !P.malVue;", "  $('#photo-mal-vue').hidden = true;")], 'F92'),
 ("Bêta 11, K : l'alerte s'affiche sur toutes les photos", [('app/js/ecran-photo.js', "  $('#photo-mal-vue').hidden = !P.malVue;", "  $('#photo-mal-vue').hidden = false;")], 'F92'),
 ("Bêta 11, K : l'alerte s'affiche dès que le carton est à fond sombre, même pour de gros trous", [('app/js/ecran-photo.js', "  return (petit(calibreMm) && !infos.tailleDouteuse) || petit(infos.trouVuMm || 0);", "  return true;")], 'F92'),
 ("Bêta 11, K : l'alerte s'affiche pour de petits trous même quand du clair paraît derrière", [('app/js/ecran-photo.js', "  if (!infos || !infos.fondSombre) return false;", "  if (!infos) return false;")], 'F92'),
 ("Bêta 11, K : la taille indiquée par le tireur n'est pas regardée", [('app/js/ecran-photo.js', "  return (petit(calibreMm) && !infos.tailleDouteuse) || petit(infos.trouVuMm || 0);", "  return petit(infos.trouVuMm || 0);")], 'F92'),
 ("Bêta 11, K : une petite taille indiquée l'emporte même quand l'analyse voit de gros trous", [('app/js/ecran-photo.js', "  return (petit(calibreMm) && !infos.tailleDouteuse) || petit(infos.trouVuMm || 0);", "  return petit(calibreMm) || petit(infos.trouVuMm || 0);")], 'F92'),
 ("Bêta 11, K : sans taille vue, la taille par défaut de l'analyse déclenche l'alerte (B11-1)", [('app/js/ecran-photo.js', "  return (petit(calibreMm) && !infos.tailleDouteuse) || petit(infos.trouVuMm || 0);", "  return (petit(calibreMm) && !infos.tailleDouteuse) || petit(infos.trouVuMm || infos.trouHabituelMm || 0);")], 'F92'),
 ("Bêta 11, K : l'alerte n'est pas refaite quand la taille des trous change", [('app/js/ecran-photo.js', "    P.malVue = r.malVue;\n", "")], 'F92'),
 ("Bêta 11, K : la limite des petits trous est montée à 12 mm", [('app/js/ecran-photo.js', "export const PETIT_TROU_MM = 6.9;", "export const PETIT_TROU_MM = 12;")], 'F92'),
 ("Bêta 11, K : la limite des petits trous est descendue à 5 mm", [('app/js/ecran-photo.js', "export const PETIT_TROU_MM = 6.9;", "export const PETIT_TROU_MM = 5;")], 'F92'),
 ("Bêta 11, K : l'alerte reste affichée après une autre photo", [('app/js/ecran-photo.js', "coups: null, malVue: A.malVue,\n  };", "coups: null, malVue: (window.__vu = window.__vu || A.malVue),\n  };")], 'F92'),
 ("Bêta 11, K : l'alerte est placée sous la photo", [('app/js/ecran-photo.js', '    <p class="message alerte" role="status" id="photo-mal-vue" hidden>Petits trous et rien de clair derrière : je les vois mal, il peut en manquer beaucoup. La prochaine fois, glisse une feuille claire et unie derrière la cible.</p>\n', ''), ('app/js/ecran-photo.js', '    <p class="message" role="status" id="photo-ecart" hidden></p>\n', '    <p class="message" role="status" id="photo-ecart" hidden></p>\n    <p class="message alerte" role="status" id="photo-mal-vue" hidden>Petits trous et rien de clair derrière : je les vois mal, il peut en manquer beaucoup. La prochaine fois, glisse une feuille claire et unie derrière la cible.</p>\n')], 'F92'),
 ("Bêta 11, K : le conseil de la feuille a disparu de l'alerte", [('app/js/ecran-photo.js', " La prochaine fois, glisse une feuille claire et unie derrière la cible.</p>", "</p>")], 'F92'),
 # --- 1.0 bêta 11, N : « Mes courbes » répété en bas de l'écran d'une série
 ('Bêta 11, N : pas de bouton « Mes courbes » en bas de la série', [('app/js/app.js', '      <button class="bouton secondaire" id="btn-courbes-bas">${icone(\'gauche\')}Mes courbes</button>\n', ''), ('app/js/app.js', "  $('#btn-courbes-bas').onclick = () => aller('#/progression');\n", '')], 'F94'),
 ('Bêta 11, N : le bouton du bas ne fait rien', [('app/js/app.js', "  $('#btn-courbes-bas').onclick = () => aller('#/progression');\n", '')], 'F94'),
 ("Bêta 11, N : le bouton du bas mène à l'onglet Tir", [('app/js/app.js', "  $('#btn-courbes-bas').onclick = () => aller('#/progression');", "  $('#btn-courbes-bas').onclick = () => aller('#/tir');")], 'F94'),
 ('Bêta 11, N : le bouton du bas est placé sous « Supprimer cette série »', [('app/js/app.js', '      <button class="bouton secondaire" id="btn-courbes-bas">${icone(\'gauche\')}Mes courbes</button>\n      <button class="bouton" id="btn-nouvelle">Nouvelle série</button>\n      <button class="bouton danger" id="btn-supprimer">${icone(\'corbeille\')}Supprimer cette série</button>\n', '      <button class="bouton" id="btn-nouvelle">Nouvelle série</button>\n      <button class="bouton danger" id="btn-supprimer">${icone(\'corbeille\')}Supprimer cette série</button>\n      <button class="bouton secondaire" id="btn-courbes-bas">${icone(\'gauche\')}Mes courbes</button>\n')], 'F94'),
 ('Bêta 11, N : le bouton du bas est un second bouton principal', [('app/js/app.js', '<button class="bouton secondaire" id="btn-courbes-bas">', '<button class="bouton" id="btn-courbes-bas">')], 'F94'),
 ('Bêta 11, N : le bouton du bas dit « Retour »', [('app/js/app.js', 'id="btn-courbes-bas">${icone(\'gauche\')}Mes courbes</button>', 'id="btn-courbes-bas">${icone(\'gauche\')}Retour</button>')], 'F94'),
 ("Bêta 11, N : pas de bouton du bas sur une série d'essai simulée (contre-essai T3-1)", [('app/js/app.js', '      <button class="bouton secondaire" id="btn-courbes-bas">${icone(\'gauche\')}Mes courbes</button>\n', '      ${serie.simule ? \'\' : `<button class="bouton secondaire" id="btn-courbes-bas">${icone(\'gauche\')}Mes courbes</button>`}\n'), ('app/js/app.js', "  $('#btn-courbes-bas').onclick = () => aller('#/progression');", "  if ($('#btn-courbes-bas')) $('#btn-courbes-bas').onclick = () => aller('#/progression');")], 'F94'),
 ("Bêta 11, N : le bouton du bas remplace la page au lieu de l'ouvrir (contre-essai T3-1)", [('app/js/app.js', "  $('#btn-courbes-bas').onclick = () => aller('#/progression');", "  $('#btn-courbes-bas').onclick = () => location.replace('#/progression');")], 'F94'),
]

# Un essai qui échoue parce que l'appli n'a pas pu être ouverte (serveur d'essai arrêté) n'a rien détecté : il n'a pas tourné.
# Trouvé à la 1.0 bêta 8 : quatre défauts ont été notés « détectés » alors que le serveur venait de s'arrêter.
PAS_TOURNE = ('ERR_CONNECTION', 'net::ERR', 'ECONNREFUSED', 'Connection refused')

def serveur_repond():
    import urllib.request
    try:
        with urllib.request.urlopen(BASE + 'sw.js', timeout=5) as rep:
            return rep.status == 200
    except Exception:
        return False

def main():
    # Arrêté de l'extérieur (délai dépassé, fenêtre fermée), le programme doit quand même rétablir le fichier qu'il vient de
    # modifier : sans cela, le défaut remis exprès restait dans l'appli (arrivé le 1er janvier 2027, en préparant la 1.0 bêta 10).
    for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(s, lambda *_: sys.exit(143))
    filtre = sys.argv[1:]
    bilan = []
    if not serveur_repond():
        sys.exit(f'Le serveur d\'essai ne répond pas sur {BASE} : lance « npm run servir » puis recommence. Aucun défaut n\'a été remis.')
    liste = DEFAUTS
    if LOT:
        i, n = (int(x) for x in LOT.split('/'))
        liste = DEFAUTS[i::n]
    for nom, remplacements, essai in liste:
        if filtre and not any(mot in nom for mot in filtre):
            continue
        if ESSAI and essai != ESSAI:
            continue
        avant = {}
        try:
            for fichier, a, b in remplacements:
                p = R / fichier
                avant.setdefault(fichier, p.read_text())
                texte = p.read_text()
                assert texte.count(a) == 1, f'{nom} : texte attendu introuvable ou en double dans {fichier}'
                p.write_text(texte.replace(a, b))
            r = subprocess.run([sys.executable, 'essais/navigateur/test_appli.py', '--base', BASE, '--seulement', essai, '--suffixe', 'controle-negatif'], cwd=R, capture_output=True, text=True, timeout=500)
        finally:
            for fichier, texte in avant.items():
                (R / fichier).write_text(texte)
        ligne = next((l for l in r.stdout.splitlines() if l.startswith(essai)), r.stdout[-300:])
        if any(m in ligne for m in PAS_TOURNE) or not serveur_repond():
            sys.exit(f'NON LANCÉ : {nom} → l\'appli n\'a pas pu être ouverte ({ligne[:160]}). Le code est rétabli ; rien n\'est écrit. Relance le serveur puis recommence.')
        vu = 'ÉCHEC' in ligne
        bilan.append({'defaut_remis': nom, 'essai': essai, 'detecte': vu, 'constat': ligne[:300]})
        print(('DÉTECTÉ   ' if vu else 'NON VU    ') + nom + ' → ' + ligne[:200], flush=True)
    # REPRENDRE=<fichier d'un lot> : les défauts rejoués ici (choisis par leurs mots) remplacent leurs lignes dans ce lot.
    # Sert quand un essai ou le choix de l'essai qui surveille un défaut a été corrigé après le passage du lot.
    if (filtre or ESSAI) and os.environ.get('REPRENDRE'):
        lot_f = pathlib.Path(os.environ['REPRENDRE']); lot = json.loads(lot_f.read_text())
        nouveaux = {x['defaut_remis']: x for x in bilan}
        assert all(n in {x['defaut_remis'] for x in lot} for n in nouveaux), 'défaut absent de ce lot'
        lot_f.write_text(json.dumps([nouveaux.get(x['defaut_remis'], x) for x in lot], ensure_ascii=False, indent=1) + '\n')
        print(len(nouveaux), 'ligne(s) reprise(s) dans', lot_f.name)
    if not filtre and not ESSAI:
        nom_fichier = f'controle-negatif-{VERSION}' + (f'-lot-{LOT.replace("/", "-sur-")}' if LOT else '') + '.json'
        (R / 'essais' / nom_fichier).write_text(json.dumps(bilan, ensure_ascii=False, indent=1) + '\n')
    print(sum(x['detecte'] for x in bilan), 'défauts détectés sur', len(bilan))

if __name__ == '__main__':
    main()
