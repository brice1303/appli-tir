# Contre-essai indépendant : Mouche 1.0 bêta 6 (1.0.0-beta.6)

Testeur indépendant, 30 décembre 2026, de 6 h 06 à 7 h 55 (temps universel). Je n'ai pas vu ce code s'écrire. Je vérifie, je ne corrige rien.

**Rien n'a été vu sur un vrai téléphone.** Tout vient de Chromium sans écran, format téléphone 390 × 844, tactile, et de Node pour le moteur de détection. La cible est simulée, ou filmée par le simulateur et donnée au navigateur à la place de la caméra. Aucun chiffre de ce rapport n'est un résultat de terrain.

## 1. Bilan

| | Nombre |
|---|---|
| Contrôles faits | 451 |
| Réussis | 403 |
| Échecs | 48, regroupés en 2 constats importants et 10 mineurs (chapitre 3) |
| Non lancés jusqu'au bout | 1 (recherche de graines sur la carabine 300 m, arrêtée au tiers) ; le reste de ce que je n'ai pas fait est au chapitre 9 |

Détail :

| Lot | Faits | Réussis | Échecs |
|---|---|---|---|
| A1 Écran en retard, scénarios ciblés (navigateur) | 26 | 5 | 21 |
| A2 Matrice « écran A puis écran B », stockage lent (navigateur) | 216 | 208 | 8 |
| A3 Caméra factice et film de synthèse (navigateur) | 16 | 16 | 0 |
| A4 Photo, enregistrements lents, défilement, rechargement, réseau (navigateur) | 41 | 36 | 5 |
| A5 Régression générale (navigateur) | 72 | 72 | 0 |
| A6 Comptage en tir simulé (navigateur) | 28 | 25 | 3 |
| A7 Un tir posé sur un trait, bêta 6 contre bêta 5 (navigateur) | 3 | 3 | 0 |
| A8 Placement de la cible à la main (navigateur) | 2 | 2 | 0 |
| Contrôle négatif sur une copie dans /tmp | 4 | 4 | 0 |
| E Moteur de détection dans Node, bêta 6 contre bêta 5 | 27 | 21 | 6 |
| V Affirmations et chiffres de l'équipe | 16 | 11 | 5 |

- Constats : **0 bloquant, 2 importants, 10 mineurs.**
- La bêta 6 n'a rien cassé de ce que j'ai parcouru : 72 contrôles de régression réussis sur 72, caméra 16 sur 16.
- Le défaut D95 (minuteur dessiné par-dessus un autre onglet) est bien corrigé, rejoué par mes moyens (réponse du réseau retenue).
- Deux affirmations de l'équipe ne tiennent pas : « aucun tir manqué en plus » (constat I1) et « corrigé pour tous les écrans qui lisent avant de se dessiner » (constats M1 à M5).

**Mon avis : oui, on peut mettre en ligne, à une condition.** La bêta 6 compte mieux que la bêta 5 et n'a pas de régression d'écran. La condition : corriger d'abord les documents, qui affirment plus que ce qui est prouvé (chapitre 7). Détail et confiance au chapitre 11. La décision ne m'appartient pas.

## 2. Version testée

- `app/` : 32 fichiers, empreintes dans `essais/contre-essai-1.0.0-beta.6/empreintes_app.txt`. Identiques à la copie prise à 6 h 43 : l'appli n'a pas changé pendant mon passage.
- Le serveur de l'équipe (port 8090, processus 28115) sert exactement ces 32 fichiers, comparés un par un. Je m'en suis servi sans y toucher.
- `package.json` 1.0.0-beta.6, `app/js/app.js` 1.0.0-beta.6, `app/sw.js` mouche-1.0.0-beta.6.
- Bêta 5 de comparaison : `/home/claude/apercu-beta5` (version 1.0.0-beta.5). Son détecteur ne diffère de celui de la bêta 6 que par la règle des taches sur un trait ; `seance.js`, `simulateur.js`, `scene.js`, `cibleur.js` sont identiques. L'option `traitPartMax: Infinity` rend donc bien le détecteur de la bêta 5 (contrôle V5).
- Pendant mon passage, trois fichiers de `replica/` ont changé (`build-log.md`, `parity.md`, `test-plan.md`). Ce n'est pas de mon fait. Je n'ai écrit que dans `essais/contre-essai-1.0.0-beta.6/` et ce rapport.
- Tout est dans `essais/contre-essai-1.0.0-beta.6/` : scripts `a1` à `a8` (navigateur), `E1` à `E4` (Node), sorties `.txt`, `.md`, `.json`, captures `.png`.

## 3. Constats

### Importants (compte faux, en simulation)

**I1. La correction du comptage fait manquer des tirs que la bêta 5 comptait.**
- Où : cible pistolet vitesse 25 m, à l'échelle du tir simulé de l'appli (trou de 4,3 points d'image). Trou posé sur un trait de zone.
- Étapes : `node essais/contre-essai-1.0.0-beta.6/E1b-rejeu-manques.mjs`. Deux séries de 8 tirs posés sur un trait, graine 9002, rejouées tir par tir avec les deux détecteurs sur les mêmes images.
- Attendu (affirmation de l'équipe) : aucun tir manqué en plus.
- Obtenu : série 1 (trait de la zone de 180 mm, décalage 0,3 point), tir 2 : compté par la bêta 5, **manqué par la bêta 6**. La tache a 54 % de ses pixels sur un trait. Série 2 (zone de 340 mm), tir 8 : même chose, 46 %. La règle écarte au-dessus de 42 %.
- Mesures autour, toujours sur les mêmes images pour les deux détecteurs :
  - E1, tirs posés sur un trait ou à 0,3 point : pistolet vitesse 25 m, 288 tirs, 5 manqués avec la bêta 6, 3 avec la bêta 5. Autres cibles : 0 manqué sur 1 082 tirs, pour les deux.
  - Paires de trous collés dont un sur un trait : 1 tir manqué de plus (95 contre 94 sur 960).
  - E3, positions du tir simulé de l'appli (`?graine=N`), 69 graines où un tir tombe à moins de 0,45 point d'un trait, 9 rythmes de toucher : 35 manqués contre 29 sur 6 210 tirs. Graines 9, 75, 195, 272.
  - Graine 9, premier tir, 54 instants de toucher : 8 manqués contre 1.
- Dans le navigateur, je n'ai **pas** montré de différence entre les deux versions : graine 9, 22 essais par version, 0 tir manqué ; avec le processeur ralenti 4 fois, 1 sur 12 pour chacune. Le navigateur d'essai analyse toujours aux mêmes instants ; un téléphone, non.
- Ce que contredit ce constat : `docs/plan_action_correctives.md` (MD71, « 0 manqué »), le journal D94 (« 40 % au plus pour 2 116 vrais tirs »), le commentaire de `detecteur.js` (« un trou posé sur un trait le déborde toujours largement »).
- Où regarder : `app/js/vision/detecteur.js`, `_suivre`, ligne 546.
- Preuve : `E1-sur-trait.md`, `E1b-rejeu-manques.txt`, `E2-paires.md`, `E3-recherche-graines-pistolet-vitesse-25m.txt`, `E3b-pv25-9.txt`, `A7-graine-pv25-9-*.txt`.

**I2. Un impact en trop reste possible sur un trait seul, et la limite de 42 % ne sépare pas les vrais tirs des faux.**
- Étapes : `node essais/contre-essai-1.0.0-beta.6/E4-rejeu-en-trop.mjs`. Séries de 15 tirs, un toutes les 0,7 s (le plus serré que l'appli permette), graine 32001.
- Attendu : 15 impacts.
- Obtenu, bêta 6 : C50, 16 impacts. L'impact en trop est à 0,03 point d'un trait, à 9,5 calibres du tir le plus proche ; part sur un trait 0,42. Carabine 10 m : 16 impacts, impact en trop à 0,01 point d'un trait ; part 0,40. La bêta 5, sur les mêmes séries : 31 et 24 impacts.
- Lecture : des faux à 0,40 et 0,42, des vrais tirs à 0,43, 0,46, 0,54 et jusqu'à 0,63 (I1). Les deux familles se croisent. Le plan dit « marge mince » (MD77) ; ici il n'y a plus de marge.
- Sur 24 séries serrées (360 tirs) : 2 impacts en trop avec la bêta 6, 36 avec la bêta 5.
- Preuve : `E2-rapides.md`, `E4-rejeu-en-trop.txt`.

### Mineurs

Les constats M1 à M6 demandent tous un stockage lent (de 0,4 à 1,2 s par lecture ou écriture), posé par moi dans la page. Sans retard, aucun ne se produit. C'est la même famille que D95 et D96, que l'équipe dit close.

**M1. Le résultat d'une série avec munitions se dessine par-dessus l'écran demandé ensuite.**
- Étapes : un lot, une arme liée au lot, une série d'après photo. Progression ; lecture du magasin « munitions » retardée de 0,9 s ; toucher la série ; 0,25 s après, toucher l'onglet Tir.
- Attendu : l'accueil.
- Obtenu : écran « Résultat » sous l'adresse `#/tir`, onglet Progression signalé, photo de la série cassée (adresse déjà révoquée, erreur dans la console). L'onglet Tir, touché de nouveau, ne fait rien. Pareil vers Minuteur, vers `#/cible`, et avec le bouton retour. Vers Matériel : l'écran faux passe un instant, puis Matériel.
- Même défaut avec toutes les lectures retardées de 0,35 ou 0,4 s (matrice A2 : 8 échecs sur 216, tous sur cet écran).
- L'équipe cite « résultat d'une série » parmi les écrans corrigés (journal D96).
- Où regarder : `app/js/app.js`, `ecranSerie`, ligne 720 : une lecture sans contrôle après elle.
- Preuve : `A1-ecran-en-retard.txt` (R01-1 à R01-7), `R01-1.png`, `A2-matrice-350ms.json` (M099 à M120).

**M2. Un minuteur démarre derrière un autre écran.**
- Étapes : Minuteur ; épreuve 830 ; lecture du magasin « reglages » retardée de 0,5 s ; « Démarrer l'épreuve » ; dès que l'écran obéit, onglet Tir.
- Attendu : l'accueil, rien d'autre.
- Obtenu : accueil affiché sous l'adresse `#/minuteur/cours` ; le minuteur tourne sans écran ; 10 erreurs par seconde dans la console (`Cannot set properties of null`) ; un match 830 « pas fini » est gardé et sera proposé à la reprise. Pareil avec le bouton retour.
- Où regarder : `app/js/ecran-minuteur.js`, `lancerEpreuve` et `commencer`, lignes 401 à 417.
- Preuve : `A1-ecran-en-retard.txt` (R05-1 à R05-3), `R05-1.png`.

**M3. Des feuilles s'ouvrent en retard sur un autre écran.**
- Étapes : Minuteur ; lecture lente (0,8 s) ; « Régler les sons » ; 0,15 s après, onglet Tir.
- Obtenu : la feuille « Sons » s'ouvre sur l'accueil. Pareil pour « Nouveau programme » (sur Matériel) et, depuis un résultat, pour « Changer l'arme ou la distance de cette série » (feuille « Réglage de cette série » sur l'accueil ou sur le minuteur).
- Où regarder : `feuilleSons` et `importes` dans `ecran-minuteur.js` (lignes 118 à 122, 316), `ouvrirArmeSerie` dans `app.js` (ligne 639).
- Preuve : R04-1 à R04-4.

**M4. Une feuille ouverte sur un écran déjà quitté reste sur le suivant.**
- Étapes : Minuteur ; toutes les lectures retardées de 0,9 s ; onglet Matériel ; 0,12 s après, toucher « 830 » sur la liste encore affichée.
- Obtenu : la feuille « Épreuve 830 » reste sur Matériel. « Démarrer l'épreuve » y lance le minuteur.
- Preuve : R05-4, R05-4b.

**M5. Arrêt d'un match : résultat en retard, ou erreur non rattrapée.**
- Étapes : épreuve 830 jusqu'au premier « stop » ; « Arrêter » ; écritures retardées de 0,9 s ; « Confirmer l'arrêt » ; 0,2 s après, bouton retour.
- Obtenu : liste du minuteur correcte, mais erreur dans la console : `Cannot read properties of null (reading 'ep')`, `ecranBilan`, ligne 587.
- Variante, arme avec un lot, lecture du lot retardée : « Résultat du match » se dessine par-dessus la liste.
- Preuve : R06-1, R06-2.

**M6. Après un enregistrement lent, l'appli ramène à l'écran d'avant la demande.**
- « Terminer » puis retour : le résultat revient par-dessus l'accueil. « Garder et voir le résultat » puis onglet Matériel : le résultat revient. Cible touchée puis onglet Minuteur : l'accueil revient. « Valider » une photo puis onglet Matériel : le résultat revient.
- Aucune perte : dans les quatre cas la série est gardée une fois, la cible est la bonne (X01b à X04b).
- À trancher par l'équipe : défaut ou comportement voulu.
- Preuve : `A4-autres-retards.txt` (X01 à X04).

**M7. Règlement du TAR injoignable : message en anglais.**
- Étapes : page neuve, C50, réseau coupé pour `epreuves-tar.json` (service worker bloqué), onglet Minuteur.
- Attendu : « Les épreuves du TAR n'ont pas pu être chargées. Vérifie ta connexion, puis recharge la page. »
- Obtenu : écran « Un souci », message « Failed to fetch », onglet Tir signalé sous l'adresse `#/minuteur`. Le réseau revenu, il faut passer par un autre onglet.
- Déjà ainsi en bêta 5. Rare : le fichier est gardé hors réseau après la première visite.
- Où regarder : `chargerEpreuves`, ligne 37 : seul un refus du serveur a son message.
- Preuve : N05, `N05.png`.

**M8. Tir simulé sur la carabine 10 m : après 5 tirs, « Tirer un coup » ne fait plus rien.**
- Étapes : cible carabine 10 m, « Essayer sans caméra », tirer.
- Obtenu : 5 tirs, 5 impacts ; puis trois touchers posés sans effet, sans message. Vu avec les graines 11, 23 et 37.
- Cause probable : plus de place pour un trou qui ne chevauche pas les autres. Le banc de l'équipe le montre sans le dire : 147 tirs pour 30 séries de « 10 coups ».
- Preuve : `A6-comptage-navigateur.txt` (D01 à D03).

**M9. La preuve de test donne un chiffre que son fichier ne donne pas.**
- `docs/preuve-de-test-1.0.0-beta.6.md`, ligne 16 : « séries jamais utilisées pour choisir la correction : 270 séries, 2547 tirs, 0 manqués, 0 en trop. Témoin : 13 en trop. Sortie brute : `resultats-instants-hors-campagne.txt` ».
- Ce fichier dit : 2 546 tirs, 1 manqué, 1 en trop ; témoin 1 manqué, 15 en trop. Les chiffres de la preuve sont ceux du lot de mise au point, qui a servi à régler la limite.
- La preuve date de 5 h 56, le fichier de 6 h 04 : elle n'a pas été refaite. Le plan et `essai-terrain.md`, eux, sont justes.

**M10. Deux mentions périmées.**
- La preuve dit que le dernier contre-essai date de la préversion j1 et que le testeur n'a pas revu D22 à D98. Les rapports des bêtas 2 à 5 sont dans `essais/`.
- Le `README.md` annonce la bêta 6 et renvoie à la preuve de la bêta 5.

Détail de texte, hors compte : le texte de remplacement de la photo dit « avec les 1 impacts retenus ».

## 4. Comptage : ce que la correction change

Bêta 6 contre bêta 5, mêmes images, mes propres séries. Simulation. Mes tirages visent exprès les traits : ce ne sont pas des taux d'usage.

| Expérience | Séries | Tirs | B6 manqués | B6 en trop | B5 manqués | B5 en trop |
|---|---|---|---|---|---|---|
| Trous posés sur un trait ou à côté, six cibles | 485 | 3 451 | 5 | 0 | 3 | 0 |
| Tirs au hasard sur toute la cible | 60 | 600 | 0 | 0 | 0 | 2 |
| Deux trous collés dont un sur un trait | 120 | 960 | 95 | 1 | 94 | 1 |
| 4 minutes sans tir | 6 | 0 | | 0 | | 0 |
| 4 minutes sans tir, tremblement fort, éclairage variable | 6 | 0 | | 0 | | 0 |
| 30 tirs, un toutes les 0,7 à 1,6 s | 18 | 540 | 2 | 0 | 2 | 0 |
| 15 tirs, un toutes les 0,7 s | 24 | 360 | 0 | 2 | 0 | 36 |
| Tremblement 3 points, éclairage 15 %, bruit 6 | 36 | 360 | 4 | 0 | 4 | 0 |
| Trous qui peuvent se chevaucher | 48 | 480 | 0 | 0 | 0 | 3 |
| Une image toutes les 125 ms | 36 | 360 | 0 | 0 | 0 | 0 |
| Cadence irrégulière, images perdues | 36 | 360 | 0 | 0 | 0 | 4 |
| Annulation du 4e impact, puis 2 tirs | 36 | 180 | 0 | 0 | 0 | 0 |
| 5 tirs, recadrage (cible déplacée ou non), 5 tirs | 24 | 240 | 0 | 0 | 0 | 0 |
| Graines du tir simulé avec un tir sur un trait | 621 | 6 210 | 35 | 0 | 29 | 12 |
| Graine 9, premier tir, 54 instants | 54 | 54 | 8 | 0 | 1 | 0 |
| **Total** | | 14 155 | 149 | 3 | 133 | 58 |

1. **En mieux** : les impacts en trop passent de 58 à 3. Nette amélioration, confirmée sur des séries que l'équipe n'a pas jouées.
2. **En pire** : 16 tirs manqués de plus, tous sur le pistolet vitesse 25 m, tous sur un trait.
3. Annulation, recadrage, repos, cadence : aucune différence, aucun défaut.
4. Dans le navigateur, tir simulé : 21 séries, 255 tirs, 0 manqué, 0 en trop (lot A6), dont trois séries de 30 tirs à 0,8 s. Film à la place de la caméra : 3 tirs sur 3, à moins de 0,5 mm (K10).

Limites anciennes, pareilles dans les deux versions, plus fortes que ce que disent les documents :
- Pistolet vitesse 25 m, deux trous collés dont un sur un trait : 63 manqués sur 192 (un tiers), même à 3 s d'écart. Carabine 300 m : 23 sur 192. C50 à 0,7 s d'écart : 8 sur 96. Trous de 12 points et plus : 0 sur 384.
- Le plan (MD76) parle de « 1 tir manqué sur 2 117 » pour le pistolet vitesse 25 m. Sur un trait, c'est de l'ordre de 1 sur 100.

## 5. Écran en retard : ce qui tient

- D95 rejoué par mes moyens : réponse du règlement retenue au niveau du réseau, Minuteur puis Matériel, réponse relâchée ensuite. Matériel reste (N01). Minuteur, Tir, Minuteur : liste complète, une épreuve démarre (N02, N03). Règlement coupé après le départ : pas d'erreur sur l'écran suivant (N04).
- Matrice A2 : 9 écrans, 72 couples, 3 instants, lectures retardées de 0,35 s. 208 réussis sur 216. Les 8 échecs sont M1.
- Caméra, chemin où elle s'ouvre vraiment, que F59 ne joue pas : retour, croix, adresse tapée pendant l'ouverture ; aller, retour, aller. Caméra refermée, pas de série derrière, une seule caméra ouverte (K03 à K07). Refus tardif : pas d'erreur sur Progression (K08).
- Photo lente : onglet, retour, adresse tapée, fichier illisible. Rien par-dessus l'écran suivant ; l'écran Photo rouvert obéit (P02 à P07).
- Défilement et tiers de seconde sourd : un écran périmé ne remonte pas la page et ne pose pas de voile (S01, S02).
- Adresse tapée et rechargement, lectures lentes ou non : 18 réussis sur 18 (L01 à L26).

## 6. Régression générale

72 contrôles, 72 réussis (`A5-regression.txt`), console sans erreur, aucune requête hors de l'appli, aucune page qui déborde en largeur :
1. Première ouverture, choix et changement de cible, rechargement.
2. Tir simulé : 5 tirs à moins de 1,1 mm, annuler, terminer, groupement égal à mon recalcul, arme et clics, retour arrière.
3. Quitter (trois choix), terminer sans impact, série interrompue gardée puis effacée, suppression.
4. Matériel : lot (saisies refusées), arme, séance, stock qui baisse pour une vraie série seulement, alerte de stock bas, arme par défaut.
5. Photo jusqu'au résultat, coups annoncés, date corrigée.
6. Minuteur : épreuve 830 en entier (35 coups, 4 séries sur gongs, 50 puis 137 sur 200), match gardé et retrouvé, pause, programme libre, arrêt en deux touchers, sons choisis et importés, 23 sons demandés pour 23 étapes.
7. Onglets, retour arrière six fois, suivant, rechargement sur chaque écran.
8. Sans réseau après une première visite : 32 fichiers gardés, série simulée, minuteur.
9. Caméra : film de synthèse, cible trouvée en 2 s, 3 tirs, annuler, terminer, Progression, rechargement (K10). Placement à la main (K21).

## 7. Chiffres et affirmations de l'équipe

| N° | Affirmation | Résultat |
|---|---|---|
| V1 | `npm test` : 158 sur 158 | retrouvé (167 s) |
| V2 | `banc-instants`, C50, tirages 2000 à 2019 | 200 tirs, 0 manqué, 0 en trop ; témoin identique : ces tirages ne montrent pas le défaut |
| V3 | `mesure-cadence.mjs 5` | 30 séries, 274 tirs, 0 et 0 : cohérent avec les 548 de l'équipe |
| V4 | F59 | réussi, 19 s |
| V5 | Le témoin est bien le détecteur de la bêta 5 | vrai, fichiers comparés |
| V6 | `mesure-second-tir.mjs` | identique ligne à ligne |
| V7 | Plan : 19 en trop sur 5 694 tirs, 10 séries sur 600 ; 2 546 tirs, 15 puis 1 | retrouvé dans les fichiers |
| V8 | Preuve, ligne 16 | **faux** (M9) |
| V9 | Preuve : dernier contre-essai sur la j1 | **périmé** (M10) |
| V10 | README : état des essais | **périmé** (M10) |
| V11 | 59 essais sur 59, 37 défauts détectés sur 37 | retrouvé dans les fichiers |
| V12 | `essai-terrain.md` : 65 points, T64 et T65 | retrouvé |
| V13 | Versions, 32 fichiers gardés hors réseau | retrouvé |
| V14 | Journal D96 : tous les écrans qui lisent avant de se dessiner | **faux** (M1 à M5) |
| V15 | Journal D94 et plan : aucun tir manqué en plus ; 40 % au plus pour les vrais tirs, 44 % au moins pour les faux | **faux en simulation** (I1, I2) |
| V16 | L'appli servie est celle du dossier, inchangée | vrai |

Non rejoués : `mesure-part-trait.mjs`, `npm run banc`, `npm run banc:detecteur`, le banc des instants en entier, les essais à l'adresse réelle, l'essai de passage. Les trois corrections « essayées puis écartées » du journal D94 ne sont plus dans le code : invérifiables.

## 8. Contrôle négatif

Sur une copie de `app/` dans `/tmp/ce6-neg`, servie sur le port 8097. Jamais dans le projet.

| Protection retirée | Mon essai | Sur la bêta 6 | Sur la copie |
|---|---|---|---|
| `ecran-minuteur.js` ligne 87 | N01 | réussi | échec : « Minuteur » sous `#/materiel` |
| `app.js` lignes 537 et 540 | K03 à K06 | réussis | 4 échecs : caméra ouverte, série derrière |
| `ecran-materiel.js` ligne 104 | M064, M070 | réussis | 2 échecs : « Matériel » sous `#/photo` et `#/cible` |
| Copie remise à l'identique | N01 | réussi | réussi |

Preuve : `NEG1` à `NEG3` (`-diff.txt` et sortie), `NEG0-temoin.txt`. Côté Node, la colonne B5 du chapitre 4 joue le même rôle : mes séries voient 58 impacts en trop sans la règle.

## 9. Ce que je n'ai pas pu vérifier

1. Rien sur un vrai téléphone, ni Safari, ni vraie caméra, ni vraie optique, ni son entendu.
2. I1 dans le navigateur : pas de différence montrée entre les deux versions.
3. Le verrou d'écran rendu quand on quitte pendant sa demande : le navigateur d'essai refuse le verrou (K20). K06 ne prouve que la fermeture de la caméra.
4. La carabine 300 m dans la recherche de graines : arrêtée par moi à 65 graines sur 200, aucun tir manqué en plus jusque-là.
5. Le repos de 4 minutes : un seul tirage par cible.
6. La fréquence réelle des retards de stockage qui déclenchent M1 à M6. Je les ai posés ; je ne sais pas s'ils arrivent sur un iPhone.

À vérifier, lu dans le code, non reproduit :
- Une photo validée dont l'enregistrement finit pendant qu'une série en direct a commencé efface la série interrompue de celle-ci (`garderSerieUneFois`, fin).
- Un match gardé en retard après retour, puis une autre épreuve lancée : `finir` met le nouveau minuteur à l'arrêt.

Erreurs de mon fait, corrigées et rejouées :
1. Touchers faits pendant le tiers de seconde sourd (témoin R01, P02).
2. Remise à zéro entre scénarios qui ne redessinait rien ; scénarios R05 pollués par un match en attente.
3. Matrice A2 arrêtée au contrôle 198 par mon script ; les 24 derniers rejoués.
4. Réseau retardé par une pause qui bloquait mon pilote (N01, N04, S01 faussement en échec).
5. X04 lu trop tôt (faussement réussi).
6. A5 : 40 coups attendus pour l'épreuve 830, le bon nombre est 35 ; journal des sons lu après rechargement.
7. A6 : second toucher à moins de 0,7 s du premier.
8. E1 : 2 séries où mes trous se superposaient, écartées du compte.

## 10. Essais terrain à ajouter

1. T64 demande si un trou sur un trait est compté une seule fois. Ajouter : est-il compté du tout ? Surtout quand le trou est petit à l'image (pistolet vitesse 25 m, carabine 300 m).
2. Série serrée, un tir toutes les secondes : un impact apparaît-il sur un trait, loin de tout trou ?
3. Deux trous qui se touchent sur ces deux cibles : comptés pour deux ?
4. iPhone chargé (beaucoup de séries, photos) : ouvrir une série avec munitions et toucher aussitôt un onglet ; « Démarrer l'épreuve » puis un onglet ; « Régler les sons » puis un onglet.
5. L'écran s'éteint-il de nouveau après avoir quitté le tir en direct ?
6. Première ouverture du minuteur sans réseau, en navigation privée : quel message ?

## 11. Avis

**Oui, la bêta 6 peut être mise en ligne, une fois les documents corrigés.**

1. Elle vaut mieux que la bêta 5 en ligne. Impacts en trop : 3 contre 58 sur mes séries. Écrans : D95 corrigé, aucune régression sur 72 contrôles, caméra sûre.
2. Elle a un prix, que l'équipe ne dit pas : quelques tirs manqués de plus quand un petit trou tombe sur un trait (I1), et la règle repose sur une limite sans marge (I2). À écrire au plan comme une dette, à côté de MD77 et MD78, et à porter à l'essai au stand.
3. Les défauts d'écran qui restent (M1 à M6) demandent un stockage lent et se rattrapent en touchant un autre onglet. Ils ne perdent rien. Ils ne bloquent pas, mais le journal ne peut pas dire « tous les écrans ».
4. Avant de publier : refaire la preuve (M9, M10), retirer « aucun tir manqué en plus » et « tous les écrans » du journal et du plan.

Confiance :
- Forte : régression, D95, caméra, chiffres rejoués, constats M1 à M10 (chacun reproduit, plusieurs fois pour M1 et M2).
- Forte sur l'existence de I1 et I2 en simulation (rejoués tir par tir). Faible sur leur fréquence réelle : mes tirages visent les traits, le simulateur n'est pas une optique, et le navigateur ne m'a pas montré I1.
- Nulle sur le terrain : rien n'y a été fait.

La décision de mettre en ligne ne m'appartient pas.

# Second contrôle

Testeur indépendant, 30 décembre 2026, de 9 h 52 à 11 h 20 (temps universel). Même cadre qu'au premier passage : je n'ai pas vu les corrections s'écrire, je ne corrige rien, je n'ai écrit que dans `essais/contre-essai-1.0.0-beta.6/` (fichiers `P2-…`) et à la suite de ce rapport. Le texte du premier passage, ci-dessus, n'a pas été touché.

**Rien n'a été vu sur un vrai téléphone.** Chromium sans écran, format téléphone 390 × 844 ; Node pour le détecteur. **Tout ce qui touche au comptage est de la simulation** : cible simulée, ou film de synthèse à la place de la caméra.

## 12. Version testée

- `app/` : 32 fichiers. Empreintes relevées au début : `P2-empreintes_app.txt`, identiques à `/tmp/empreintes-beta6-avant-testeur-passe2.txt`. Relevées de nouveau à la fin : identiques (`P2-empreintes_app-fin.txt`) ; les 32 fichiers servis sur le port 8090 sont ceux du dossier. Aucun autre fichier du projet n'a changé pendant ce passage.
- 6 fichiers diffèrent du premier passage : `js/app.js`, `js/ecran-materiel.js`, `js/ecran-minuteur.js`, `js/ecran-photo.js`, `js/vision/detecteur.js`, `js/vision/seance.js`. Je les ai comparés aux copies de `/tmp/md71/` (mêmes empreintes que mes relevés du premier passage pour `app.js` et `detecteur.js`).
- Numéros de version inchangés : `package.json` et `app.js` 1.0.0-beta.6, `sw.js` mouche-1.0.0-beta.6. Serveur de l'équipe, port 8090, processus 28115 : non touché.
- Bêta 5 de comparaison : option `{ detecteur: { traitPartMax: Infinity } }`, comme au premier passage.

## 13. Bilan

| | Nombre |
|---|---|
| Contrôles faits | 486 |
| Réussis | 472 |
| Échecs | 14 : 3 pour N1, 3 pour I2 (pas corrigé, dit par l'équipe), 5 pour N2, 1 pour N3, 1 pour N4, 1 pour N5 |
| Non lancés | 0 dans mes scripts ; ce que je n'ai pas rejoué est au chapitre 20 |

| Lot | Faits | Réussis | Échecs |
|---|---|---|---|
| P2-A1 Écran en retard, mes scénarios R01, R04, R05, R06 | 25 | 25 | 0 |
| P2-A2 Matrice « écran A puis écran B », lectures retardées de 0,35 s | 216 | 216 | 0 |
| P2-A3 Caméra factice et film de synthèse (K) | 16 | 16 | 0 |
| P2-A4 Photo, enregistrements lents (X01 à X04), défilement, rechargement, réseau | 41 | 41 | 0 |
| P2-A5 Régression générale | 72 | 72 | 0 |
| P2-A6 Comptage en tir simulé dans le navigateur | 28 | 28 | 0 |
| P2-A8 Placement de la cible à la main | 2 | 2 | 0 |
| P2-A9 Scénarios nouveaux (points « à vérifier », règlement, cible pleine, autres actions en retard, gestes voulus) | 36 | 33 | 3 |
| P2-A10 Vraie série (film), arme liée à un lot, enregistrement lent | 10 | 6 | 4 |
| Contrôle négatif sur une copie hors du projet | 4 | 4 | 0 |
| P2-E Détecteur dans Node, bêta 6 remise contre bêta 5 | 19 | 14 | 5 |
| G et H Documents et chiffres de l'équipe | 17 | 15 | 2 |

- Constats nouveaux : **0 bloquant, 1 important, 4 mineurs** (chapitre 15).
- Mes constats du premier passage : 9 corrigés, 2 corrigés en partie (I1, M6), 1 pas corrigé et dit comme tel par l'équipe (I2) ; mes 2 points « à vérifier » corrigés (chapitre 14).
- Aucune régression sur ce que j'ai rejoué : 72 sur 72, caméra 16 sur 16, matrice 216 sur 216.

**Mon avis : oui, on peut mettre en ligne.** Détail et confiance au chapitre 21. La décision ne m'appartient pas.

## 14. Mes constats du premier passage

| Constat | Aujourd'hui | Preuve |
|---|---|---|
| I1 Tirs manqués en plus sur un petit trou posé sur un trait | **Corrigé en partie.** Sans arme déclarée, ou avec une arme de moins de 9 mm : corrigé, le compte est celui de la bêta 5. Avec une arme de 9 mm ou plus déclarée, sur le pistolet vitesse 25 m en tir simulé : inchangé (constat N1) | `P2-E1b-rejeu-manques.txt`, `P2-E3-graines.txt`, `P2-E3b-pv25-9.txt`, `P2-E2-paires.md`, `P2-E1-sur-trait.md` ; `P2-E5-seuil.md`, `P2-E3-graines-cal9.txt` |
| I2 Impact en trop sur un trait seul, limite de 42 % sans marge | **Pas corrigé**, et l'équipe le dit (plan, MD79). Chiffres d'aujourd'hui au chapitre 16 | `P2-E4-rejeu-en-trop.txt`, `P2-E2-rapides.md` |
| M1 Résultat d'une série avec munitions par-dessus l'écran suivant | **Corrigé.** Mes 7 scénarios, et les 8 cases de la matrice qui échouaient (les 24 cases de cet écran réussissent) | R01-1 à R01-7, M097 à M120 |
| M2 Minuteur démarré derrière un autre écran | **Corrigé.** Ni minuteur, ni match fantôme, ni erreur | R05-1 à R05-3 |
| M3 Feuilles ouvertes en retard | **Corrigé** | R04-1 à R04-4 |
| M4 Feuille d'un écran quitté restée sur le suivant | **Corrigé** : l'écran quitté n'obéit plus | R05-4 |
| M5 Résultat d'un match en retard, erreur non rattrapée | **Corrigé** | R06-1, R06-2 |
| M6 Retour forcé après un enregistrement lent | **Corrigé en partie.** L'appli ne ramène plus à l'écran d'avant (X01 à X04, données gardées une fois). Mais la correction laisse à l'écran un accueil dessiné pendant l'enregistrement, qui présente la série comme « interrompue » (constat N2) | `P2-A4-autres-retards.txt`, `P2-A9-F.txt`, `P2-A10-*.txt` |
| M7 Règlement injoignable : message en anglais | **Corrigé.** Message en français, onglet Minuteur signalé, l'onglet touché de nouveau recharge | D1a à D1c, N05, N06 |
| M8 « Tirer un coup » sans effet sur la carabine 10 m | **Corrigé.** 10 tirs sur 10 avec trois graines ; 25 tirs partis et comptés, puis « La cible simulée est pleine », bouton éteint, « Terminer » marche | D01 à D03 (P2-A6), D2a, D2b |
| M9 Chiffre de la preuve pris dans le mauvais lot | **Corrigé.** Les trois lignes des lots collent à leurs fichiers | chapitre 19 |
| M10 Mentions périmées (preuve, README) | **Corrigé** | chapitre 19 |
| Détail : « avec les 1 impacts retenus » | **Corrigé** : « avec l'impact retenu », « avec les 3 impacts retenus » | D5 |
| À vérifier 1 : photo validée en retard qui efface la série interrompue d'un tir en cours | **Corrigé.** Et le défaut était réel : protection retirée sur ma copie, la série interrompue disparaît | E1a, E1b ; `P2-NEGC-photo.txt` |
| À vérifier 2 : match gardé en retard qui arrête le minuteur lancé depuis | **Corrigé.** Défaut réel aussi : protection retirée, le minuteur suivant s'arrête | E2a ; `P2-NEGD-match.txt` |
| Ajout de l'équipe : le même enregistrement efface ce qui permet de reprendre le match suivant | **Corrigé** | E2a, E3a |
| Ajout de l'équipe : un match en cours d'enregistrement proposé à la reprise | **Corrigé pour le bouton retour** (E4a). **Pas pour une page rechargée** pendant l'enregistrement (constat N3) | E4a, E4b |

## 15. Nouveaux constats

### Important (compte faux, en simulation)

**N1. Reste de I1 : la largeur « attendue » d'un trou vient du calibre de l'arme déclarée, pas du trou. Avec une arme de 9 mm ou plus, la règle joue de nouveau sur les petits trous du pistolet vitesse 25 m, et des tirs sont manqués que la bêta 5 compte.**
- Ce que fait le code : `app.js`, lignes 511 et 517, la séance reçoit le calibre de l'arme par défaut (5,6 mm sans arme). `seance.js` annonce au détecteur ce calibre divisé par l'échelle. Pistolet vitesse 25 m, tir simulé : 1,302 mm par point. Sans arme : 4,3 points, règle coupée. Arme de 9 mm : 6,9 points, règle active. Les trous simulés, eux, font toujours 5,6 mm, soit 4,3 points.
- Étapes : `node essais/contre-essai-1.0.0-beta.6/P2-E5-seuil.mjs` et `node …/P2-E3-graines.mjs 9`. Mêmes images pour les deux détecteurs ; seule l'option `calibreMm: 9` (ou 11,5) est donnée à la séance, comme l'appli le fait pour une arme de ce calibre.
- Attendu (affirmation A) : sur le pistolet vitesse 25 m, le compte de la bêta 5.
- Obtenu : tirs posés sur un trait, 288 tirs : 5 manqués contre 3, les deux mêmes tirs qu'au premier passage. Pareil avec un calibre .45. Graines du tir simulé de l'appli (9, 75, 195, 272 et 14 autres), 1 620 tirs : 35 manqués contre 29, 6 passages où la bêta 6 manque un tir que la bêta 5 compte. Ce sont les chiffres de mon premier passage.
- Ce qui tient : carabine 300 m avec une arme .45 déclarée (trous de 5 points, 7,4 annoncés) : 0 tir manqué de plus sur 286. Calibre 7,62 sur le pistolet vitesse 25 m : 5,99 points, règle coupée, compte de la bêta 5.
- Portée. Tir simulé : cas naturel, un pistolet de 9 mm et la cible pistolet vitesse 25 m. Tir à la caméra : seulement si l'arme déclarée est plus grosse que celle qu'on tire (un tireur qui a un pistolet de 9 mm par défaut et tire à la .22 sans changer d'arme), et si le trou fait moins de 6 points. **Supposé, non rejoué** : je n'ai pas de film à cette échelle.
- Non rejoué dans le navigateur : au premier passage déjà, il ne m'avait pas montré de différence (il analyse toujours aux mêmes instants).
- Où regarder : `seance.js`, `_annoncerTrou` ; `app.js`, ligne 511. Le plan (MD80) et le journal (D99) disent « d'après le calibre » sans dire que c'est celui de l'arme déclarée.
- Preuve : `P2-E5-seuil.md`, `P2-E5-seuil-details.json`, `P2-E3-graines-cal9.txt`.

### Mineurs

N2 et N3 demandent, comme M1 à M6, un enregistrement ralenti exprès (0,9 à 4 s par écriture).

**N2. Après « Terminer » puis retour pendant un enregistrement lent, l'accueil présente la série comme « interrompue ». La garder de nouveau sort les cartouches une seconde fois.**
- Étapes (vraie série) : film de synthèse à la place de la caméra, C50, un lot de 200 cartouches, une arme liée au lot ; tir en direct, 3 impacts ; écritures retardées de 2,5 s ; « Terminer » ; 0,3 s après, retour du navigateur ; attendre la fin de l'enregistrement ; toucher « Garder et voir le résultat » sur le bloc resté à l'écran.
- Attendu : une série, 3 cartouches sorties, stock 197 ; pas de bloc « Série interrompue » pour une série gardée.
- Obtenu : l'accueil dit « Série interrompue : 3 impacts gardés. Garde-la ou efface-la avant d'en tirer une autre. » et cache les boutons de tir, alors que la série est gardée et que plus rien n'attend en base. « Garder et voir le résultat » : **stock 194**, le résultat dit « il en restait 194 ». Une seule série en base.
- Même bloc périmé en tir simulé (F5), et avec « Garder et voir le résultat » puis l'onglet Tir touché de nouveau (variante « onglet »). « Effacer » sur ce bloc dit « Série interrompue effacée. » ; la série reste gardée (F5b).
- C'est une suite de la correction de M6 : avant, l'appli ramenait au résultat et ce bloc ne restait pas.
- Limite de ma preuve : dans mes deux premiers passages (G1c réussi), je touchais trop tôt, pendant que l'enregistrement finissait ; l'appli rend alors le travail en cours, sans rien refaire. Le défaut ne se voit qu'une fois l'enregistrement fini (passage « tard »).
- Où regarder : `app.js`, `ecranTir` (le bloc vient d'une lecture faite pendant l'enregistrement) et `garderSerieUneFois` (une série déjà gardée ressort ses cartouches).
- Preuve : `P2-A10-camera-stock-tard.txt`, `P2-A10-camera-stock.txt`, `P2-A10-camera-stock-onglet.txt`, `P2-A9-F.txt`, `P2-G1b.png`.

**N3. Page rechargée pendant l'enregistrement d'un match : le match est proposé à la reprise, et ses cartouches sortent deux fois.**
- Étapes : un lot de 200, une arme liée ; épreuve 830 jusqu'au premier « stop » (5 coups) ; « Arrêter », « Confirmer l'arrêt » ; écritures retardées de 4 s ; « Garder ce match » ; 1,5 s après, recharger la page ; « Reprendre le match » ; « Arrêter », « Confirmer l'arrêt » ; « Garder ce match ».
- Attendu : un match gardé, stock 195.
- Obtenu : au moment du rechargement, le stock est déjà à 195, le match n'est pas encore gardé et il est toujours « en cours ». Après reprise : un match gardé, **stock 190**.
- La protection de l'équipe tient en mémoire de la page : elle couvre le bouton retour (E4a), pas le rechargement ni l'appli fermée puis rouverte.
- Où regarder : `ecran-minuteur.js`, enregistrement du match : le stock sort avant que le match soit écrit.
- Preuve : `P2-A9-E2bis.txt` (E4b).

**N4. L'annonce d'une action finie en retard s'affiche plus tard, sur un autre écran.**
- Étapes : Minuteur ; épreuve 830 ; écritures retardées de 0,9 s ; « Copier en programme libre » ; 0,2 s après, retour ; puis onglet Progression.
- Obtenu : l'accueil reste, sans feuille (C2a, réussi). Progression affiche ensuite « Programme « 830, à ma façon » créé. Tu peux le modifier dans « Mes programmes ». »
- Sans conséquence sur les données. À trancher : garder l'annonce, ou la réserver à son écran.
- Preuve : `P2-A9-DCF.txt` (C2b).

**N5. Deux chiffres des documents ne sont plus ceux du code remis.**
- Plan (MD79) et `essai-terrain.md` : « 2 en trop sur 360 tirs avec la bêta 6 » en série serrée. C'était mon chiffre du premier passage. Avec le détecteur remis : **10** (chapitre 16), puisque la règle ne joue plus sur deux cibles.
- Plan (MD80) et `mesure-part-trait.txt` : « carabine 300 m (3,6 points) ». C'est la largeur annoncée pour 5,6 mm ; le trou simulé fait 5,0 points. Voir N1.

## 16. Comptage : chiffres d'aujourd'hui

Bêta 6 remise contre bêta 5, mêmes images. Simulation. Mes tirages visent exprès les traits : ce ne sont pas des taux d'usage.

| Expérience | Tirs | B6 manqués | B6 en trop | B5 manqués | B5 en trop | Premier passage (B6) |
|---|---|---|---|---|---|---|
| E1b : mes deux séries à un tir manqué en plus | 16 | 0 | 0 | 0 | 0 | 2 manqués |
| Graine 9, premier tir, 54 instants | 54 | 1 | 0 | 1 | 0 | 8 manqués |
| 18 graines du tir simulé avec un tir sur un trait, sans arme | 1 620 | 29 | 12 | 29 | 12 | 35 manqués, 0 en trop |
| Les mêmes, arme de 9 mm déclarée (N1) | 1 620 | 35 | 0 | 29 | 12 | |
| Deux trous collés dont un sur un trait | 960 | 94 | 1 | 94 | 1 | 95 manqués |
| E1 : trous posés sur un trait ou à côté, six cibles, mêmes 485 séries | 3 451 | 3 | 0 | 3 | 0 | 5 manqués |
| Trous de 6,1 à 7,4 points sur un trait, bon calibre annoncé | 1 425 | 0 | 0 | 0 | 0 | |
| Trous de 4,3 points, arme de 9 mm puis .45 déclarée, pistolet vitesse 25 m (N1) | 576 | 10 | 0 | 6 | 0 | |
| 15 tirs, un toutes les 0,7 s (I2) | 360 | 0 | 10 | 0 | 36 | 2 en trop |
| Tirs au hasard sur toute la cible | 600 | 0 | 0 | 0 | 2 | pareil |
| Cadence irrégulière, images perdues | 360 | 0 | 4 | 0 | 4 | 0 en trop |
| Trous qui peuvent se chevaucher | 480 | 0 | 0 | 0 | 3 | pareil |

1. **I1** : sans arme déclarée, il ne reste aucun tir que la bêta 5 compte et que la bêta 6 manque, sur aucune cible, dans tout ce que j'ai rejoué. Avec une arme de 9 mm ou plus déclarée, il en reste sur le pistolet vitesse 25 m (N1).
2. **I2** : E4 rejoué, rien n'a changé : C50, 16 impacts pour 15 tirs, impact en trop à 0,03 point d'un trait, part 0,42 ; carabine 10 m, 16 pour 15, part 0,40. Séries serrées, 360 tirs : 10 impacts en trop (carabine 10 m 1, C50 1, pistolet vitesse 25 m 1, carabine 300 m 7), contre 36 avec la bêta 5. Les 8 de plus qu'au premier passage sont ceux de la bêta 5, revenus sur les deux cibles où la règle ne joue plus.
3. Cadence irrégulière : 4 impacts en trop (pistolet vitesse 25 m 3, carabine 300 m 1), ceux de la bêta 5, revenus eux aussi.
4. Juste au-dessus du seuil de 6 points, la règle n'a fait manquer aucun tir (1 425 tirs sur un trait).
5. Dans le navigateur, tir simulé : 21 séries, 270 tirs, 0 manqué, 0 en trop. Film à la place de la caméra : 3 tirs sur 3.

## 17. Écrans et actions en retard : ce qui tient

- Mes scénarios du premier passage : 25 sur 25, 216 sur 216, 41 sur 41.
- Cherché ailleurs, avec un enregistrement lent, et qui tient : tir parti juste avant « Terminer » (pas de série fantôme, C1) ; arme enregistrée puis retour (C3) ; série supprimée puis onglet (C4) ; photo, série interrompue, cible, « Terminer » (X01 à X04).
- Ce qui ne tient pas : N2, N3, N4.
- **Lu dans le code, non reproduit** : `veiller`, dans `ecran-minuteur.js`. Si le minuteur est quitté pendant la demande « garder l'écran allumé », le verrou obtenu est rangé dans le minuteur oublié et n'est jamais rendu. Le navigateur d'essai refuse ce verrou : je ne peux pas le montrer. Déjà ainsi au premier passage.

## 18. Régression, et ce que les protections auraient pu casser

- P2-A5 : 72 sur 72. Caméra : 16 sur 16. Placement à la main : 2 sur 2. Comptage dans le navigateur : 28 sur 28.
- L'onglet de l'écran en cours, touché de nouveau : l'écran se redessine et obéit, sur les quatre onglets ; deux touchers collés aussi (F1, F2).
- Onglets touchés en rafale avec un stockage lent : le dernier gagne, une épreuve s'ouvre et démarre (F3).
- Un démarrage d'épreuve abandonné ne bloque pas le suivant, et ne laisse pas de match fantôme (F4).
- Aucun écran resté inerte : le contrôle est dans chacun de mes relevés d'écran depuis P2-A9.
- Aucun enregistrement perdu : séries, armes, programmes, matchs gardés une fois dans tous les scénarios, hors N2 et N3 (stock).
- Cible simulée : carabine 50 m et pistolet 10 m, 45 tirs partis, 45 comptés (D3, D4).

## 19. Documents et chiffres de l'équipe

| Affirmation | Résultat |
|---|---|
| `npm test` : 160 sur 160 | rejoué sur le code remis : 160 sur 160 |
| Navigateur : 62 sur 62, dont F60 à F62 | rejoué en entier sur le code remis, depuis une copie de la suite hors du projet (`/tmp/ce6-equipe`) contre l'appli servie : 62 sur 62 en 860 s (`P2-V5-suite-equipe.txt`) ; F59 à F62 rejoués à part : 4 sur 4 |
| Passages depuis la 0.2.2 et les bêtas 3, 4, 5 : 5/5, 8/8, 8/8, 8/8 | fichier conforme ; **non rejoué** |
| 55 défauts remis exprès, 55 détectés | fichier conforme (37 + 18) ; **non rejoué** |
| Banc des instants : 3 147 tirs, 0 manqué, 1 en trop, témoin 6 | fichier conforme ; tranche rejouée : pistolet vitesse 25 m, 300 tirs, 1 en trop au tirage 6, témoin pareil |
| Second lot : 2 547 tirs, 0 et 0, témoin 13 | fichier conforme ; **non rejoué** |
| Troisième lot : 2 546 tirs, 1 manqué et 1 en trop, témoin 1 et 15 | fichier conforme ; **non rejoué** |
| `mesure-part-trait.txt` : 777 vrais tirs à 15 % au plus, 18 impacts en trop à 44 % au moins, là où la règle joue | fichier conforme ; **non rejoué**. Mes impacts en trop à 40 et 42 % (I2) sont sur ces cibles : le plan le dit (MD77) |
| `mesure-md71.json` : 0 passage sur 24 | fichier conforme ; **non rejoué** |
| Preuve refaite : chaque ligne du bilan contre son fichier | conforme : 3 147 / 0 / 1 / 329 et témoin 0 / 6 / 325 ; 2 547 / 0 / 0, témoin 13 ; 2 546 / 1 / 1, témoin 1 et 15. M9 et M10 corrigés |
| Plan : ni « aucun tir manqué en plus » ni « tous les écrans » | vrai : les deux phrases ne restent que dans MD84, qui dit les avoir retirées. Sommes vérifiées : 870 séries, 8 240 tirs, 34 puis 2 ; 6 440 tirs, 32 puis 0 ; 1 800 tirs, 2 puis 2 |
| Plan : ce qu'il dit de mes constats | exact pour I1, I2, M1 à M10 et les chiffres repris (16 tirs sur 14 155 ; 63, 23, 8, 0). Deux chiffres périmés (N5) |
| Plan, journal D99, preuve : « sur le pistolet vitesse 25 m et la carabine 300 m, le compte est celui de la bêta 5 » | **vrai sans arme déclarée, faux avec une arme de 9 mm ou plus sur le pistolet vitesse 25 m** (N1) |
| Journal : D94 et D96 réécrits, D99 à D106 | conforme à ce que j'ai vu. D102 dit 26 tirs avant « cible pleine » ; j'en ai eu 25 avec une autre graine |
| `essai-terrain.md` : 71 points, T66 à T71 | conforme, tirés de mon chapitre 10 |
| `README.md` | renvoie à la preuve de la bêta 6 |

Une remarque de dates : le rapport du navigateur de l'équipe est de 9 h 22 ; quatre fichiers de l'appli portent une heure plus tardive (9 h 39 à 9 h 47). Le contrôle négatif de l'équipe, qui modifie puis rétablit ces fichiers, finit à 9 h 47 : c'est sans doute lui. Je ne peux pas le prouver par les dates ; c'est pourquoi j'ai rejoué la suite sur le code remis.

## 20. Contrôle négatif, et ce que je n'ai pas pu vérifier

Contrôle négatif, sur une copie hors du projet (`/tmp/ce6-neg2`, port 8097) :

| Protection retirée | Mon essai | Sur le code remis | Sur la copie |
|---|---|---|---|
| `app.js` ligne 749 (lecture du lot) | R01-1 à R01-6 | réussis | 6 échecs : « Résultat » sous l'adresse de l'écran suivant |
| `ecran-minuteur.js` lignes 432 et 445 | R05-1 à R05-3 | réussis | 3 échecs : minuteur derrière l'accueil |
| `app.js` ligne 436 (série interrompue effacée seulement si c'est la sienne) | E1a, E1b | réussis | 2 échecs : série interrompue perdue |
| `ecran-minuteur.js` ligne 408 (fin d'un enregistrement) | E2a | réussi | échec : le minuteur suivant est arrêté |

Preuve : `P2-NEGA` à `P2-NEGD` (`-diff.txt` et sorties), `P2-NEG0-diff.txt` (copie remise à l'identique).

Ce que je n'ai pas pu vérifier :
1. Rien sur un vrai téléphone, ni Safari, ni vraie caméra, ni son entendu.
2. N1 à la caméra et dans le navigateur : montré dans Node seulement.
3. La fréquence réelle des enregistrements lents qui déclenchent N2 et N3 : je les ai posés.
4. Le verrou d'écran (chapitre 17) : le navigateur d'essai le refuse.
5. Non rejoués, faute de temps : l'essai de passage, le contrôle négatif de l'équipe, les trois lots du banc en entier, `mesure-part-trait`, `mesure-md71`, `mesure-cadence`, le banc du détecteur et celui du repérage, le contrôle du TAR, les essais à l'adresse réelle.
6. De mes propres séries Node, arrêtées faute de temps : annulation, recadrage, séries longues, conditions dures, cadence de 125 ms, repos de 4 minutes. Le détecteur n'a changé que par la borne de taille ; je ne les ai pas rejouées pour autant.

Erreurs de mon fait pendant ce passage, corrigées et rejouées :
1. E4b : j'attendais l'écran du résultat après « Reprendre le match », alors que le match reprend au chargement ; rejoué dans `P2-A9-E2bis.txt`.
2. F5 : mon script touchait « Essayer sans caméra », que le bloc « Série interrompue » cachait. C'est ce qui m'a fait voir N2 ; rejoué dans `P2-A9-F.txt`.
3. G1c : touché trop tôt dans les deux premiers passages (voir N2).

## 21. Avis

**Oui, la bêta 6 remise peut être mise en ligne.**

1. Tout ce que j'avais relevé est traité ou dit : 9 constats corrigés, I2 écrit au plan comme une dette, les documents ne promettent plus ce qui n'est pas prouvé (à deux chiffres près, N5).
2. Elle vaut mieux que la bêta 5 en ligne : mêmes comptes sur les deux cibles aux petits trous, bien moins d'impacts en trop sur les quatre autres, écrans en retard corrigés, aucune régression sur 72 contrôles.
3. Ce qui reste et que l'équipe ne dit pas encore : N1. Il ne touche que le tir simulé avec une arme de 9 mm ou plus, ou une arme déclarée qui n'est pas celle qu'on tire. À écrire au plan, à côté de MD80, et à corriger ou à trancher.
4. N2 est le seul point où la bêta 6 peut faire pire que la bêta 5 : un stock de munitions faux, sans message. Il demande un enregistrement lent, un retour dans l'instant, puis un toucher sur un bloc périmé. Je le corrigerais avant ou juste après la mise en ligne. N3 est plus rare encore.

Confiance :
- Forte : corrections de M1 à M10 et des points « à vérifier » (chacune rejouée, quatre avec un contrôle négatif), régression, chiffres rejoués.
- Forte sur l'existence de N1, N2, N3 (chacun reproduit). Faible sur leur fréquence réelle : retards posés par moi, simulateur.
- Moyenne sur le comptage : tout est simulé ; le seuil de 6 points tient sur mes tirages, pas sur une optique.
- Nulle sur le terrain : rien n'y a été fait.

La décision de mettre en ligne ne m'appartient pas.

# Troisième contrôle

Testeur indépendant, 30 décembre 2026, de 12 h 40 à 13 h 20 (temps universel). Contrôle court : seulement ce qui a changé depuis le second contrôle, plus une régression rapide. Même cadre : je n'ai pas vu les corrections s'écrire, je ne corrige rien, je n'ai écrit que dans `essais/contre-essai-1.0.0-beta.6/` (fichiers `P3-…`) et à la suite de ce rapport. Les deux premières parties, ci-dessus, n'ont pas été touchées.

**Rien n'a été vu sur un vrai téléphone.** Chromium sans écran, format téléphone 390 × 844. **Tout ce qui touche au comptage est de la simulation** : cible simulée, ou film de synthèse à la place de la caméra. Les retards (stockage, verrou d'écran) sont posés par moi : ils disent qu'un défaut existe ou non, pas à quelle fréquence il arriverait.

## 22. Version testée

- `app/` : 32 fichiers. Empreintes relevées au début : `P3-empreintes_app.txt`, identiques à `/tmp/empreintes-beta6-avant-testeur-passe3.txt`. Relevées de nouveau à la fin : identiques (`P3-empreintes_app-fin.txt`) ; les 32 fichiers servis sur le port 8090 sont ceux du dossier. Aucun autre fichier du projet n'a changé pendant ce contrôle.
- 4 fichiers diffèrent du second contrôle : `js/app.js`, `js/base.js`, `js/ecran-materiel.js`, `js/ecran-minuteur.js`. Je les ai comparés aux copies de `/tmp/md71/avant-tour3/`, qui ont bien les empreintes de mon second contrôle.
- `app/js/vision/` : inchangé, vérifié. Les 10 empreintes sont celles de mon second contrôle (`P2-empreintes_app.txt`, relevé à 9 h 52).
- Numéros de version inchangés : 1.0.0-beta.6, `sw.js` mouche-1.0.0-beta.6. Serveur de l'équipe, port 8090, processus 28115 : non touché.

## 23. Bilan

| | Nombre |
|---|---|
| Contrôles faits | 231 |
| Réussis | 225 |
| Échecs | 6 : 2 pour N6, 1 pour N7, 3 pour N8 (documents) |
| Non lancés | 0. Un premier passage du contrôle du verrou du tir (2 contrôles) n'a pas su quitter à temps : écrit « non lancé », puis refait (chapitre 24) |

| Lot | Contrôles | Réussis | Sortie |
|---|---|---|---|
| N2 rejoué : vraie série (film), lot de 200, passages « tard » et « onglet, tard » | 6 | 6 | `P3-A10-camera-stock-tard.txt`, `P3-A10-camera-stock-onglet-tard.txt` |
| Vraie série, page rechargée entre deux écritures | 8 | 8 | `P3-A12-camera-recharge-1.txt`, `-2.txt` |
| Scénarios E2, E5, C, F du second contrôle (E4a, E4b, C2b, F5…) | 23 | 23 | `P3-A9-nouveaux.txt` |
| Scénarios nouveaux : match coupé en pleine écriture, deux fenêtres, photo, changement d'arme, sans stockage, taille de trou, phrases, verrou, accueil pendant un enregistrement | 29 | 26 | `P3-A11-troisieme.txt`, `P3-A11-S6bis.txt` |
| Taille de trou attendue à la caméra (film) | 1 | 1 | `P3-A13-camera-trou.txt` |
| Verrou d'écran du tir, avec une doublure | 2 | 2 | `P3-A14-verrou-tir.txt` |
| Régression : mes scénarios R | 25 | 25 | `P3-A1-ecran-en-retard.txt` |
| Régression : mes scénarios X, P, S, L, N | 41 | 41 | `P3-A4-autres-retards.txt` |
| Régression : lot A5 | 72 | 72 | `P3-A5-regression.txt` |
| Contrôles négatifs, sur une copie hors du projet | 5 | 5 | `P3-NEGA…` à `P3-NEGE…` |
| Chiffres et documents de l'équipe | 19 | 16 | chapitre 27 |

Une erreur de mon script, corrigée et rejouée : dans le premier passage de S6, mon toucher visait « Arme D » et tombait sur l'arme marquée « Arme de cette série » (mon sélecteur ne regardait pas les majuscules). Les 7 contrôles de S6 comptés ici sont ceux du passage refait (`P3-A11-S6bis.txt`), tous réussis.

## 24. Constats du second contrôle : où ils en sont

| Constat | État | Preuve |
|---|---|---|
| N1, taille de trou attendue | **corrigé en essai sans caméra** ; **inchangé à la caméra**, et l'équipe le dit | S8, H1, NEGC |
| N2, cartouches sorties deux fois après un retour pendant l'enregistrement | **corrigé** | G1a, G1b, G2, F5, NEGA, NEGB |
| N3, cartouches sorties deux fois après un match rechargé | **corrigé** | E4b, S1, S3 |
| N4, annonce affichée sur un autre écran | **corrigé** | C2b, S9, NEGD |
| N5, deux chiffres périmés | **corrigé** | chapitre 27 |
| Verrou d'écran du minuteur (lu dans le code) | **corrigé dans le navigateur d'essai, avec une doublure du verrou** ; rien de prouvé sur un téléphone | S10, J1, NEGE |
| E4a, match en cours d'enregistrement non proposé à la reprise | **tient** sans la protection retirée | E4a, S2 |

### N1

- Navigateur, essai sans caméra, arme de 9 mm par défaut, puis de .45, six cibles (`window.tir.etat().tir.trouAttenduPx`) : 18,0 ; 11,9 ; 7,0 ; 4,3 ; 15,0 ; 5,0 points. Ce sont les largeurs des trous que le tir simulé dessine. La règle est coupée sur le pistolet vitesse 25 m et la carabine 300 m, active sur les quatre autres, quelle que soit l'arme (S8-9, S8-11.5).
- Avec le calibre de l'arme, comme avant, on aurait eu 6,9 points sur le pistolet vitesse 25 m avec le 9 mm : c'est ce que donne ma copie où la ligne est remise comme avant (NEGC : 36,0 ; 23,9 ; 11,2 ; 6,9…, contrôle en échec comme attendu).
- **L'affirmation A de mon second contrôle est-elle vraie en essai sans caméra avec une arme de 9 mm ?** Oui, pour ce que je peux en dire sans rejouer les séries : la règle n'y joue plus sur le pistolet vitesse 25 m, donc le détecteur y suit le chemin de la bêta 5, celui que j'avais comparé au second contrôle sans arme (mêmes comptes). Je n'ai pas rejoué mes séries Node : les fichiers de vision n'ont pas changé, et la correction est dans `app.js`, que Node ne charge pas.
- À la caméra (film de synthèse, C50, 0,800 mm par point) : 7,0 points sans arme, 11,3 avec une arme de 9 mm, 14,4 avec une .45 (H1). C'est le calibre de l'arme par défaut, comme avant. Le plan (MD86), la feuille de stand (T66) et « ce que le banc ne dit pas » le disent, avec la consigne de garder pour arme par défaut celle qu'on tire. Le reste de N1 à la caméra n'est donc ni corrigé ni caché. Je ne l'ai pas rejoué à la caméra : pas de film à cette échelle.

### N2

- Film, lot de 200, 3 impacts, écritures retardées de 2,5 s, « Terminer », retour 0,3 s après. Pendant l'enregistrement, l'accueil ne montre plus de « Série interrompue ». Après : une série, stock 197, aucun bloc périmé (passage « tard »). Pareil avec la série interrompue gardée puis l'onglet Tir touché de nouveau (passage « onglet, tard »). En tir simulé : F5 et F5c réussis.
- Page rechargée entre deux écritures (écritures retardées de 3 s) :
  - quand la série est écrite, pas encore ses cartouches : l'accueil propose la série interrompue ; « Garder et voir le résultat » : une série, 3 cartouches sorties, stock 197 (G2-1) ;
  - quand la série et ses cartouches sont écrites, la série interrompue pas encore effacée : « Garder et voir le résultat » : stock toujours 197 (G2-2).
- Les deux défenses comptent, chacune a son contrôle négatif : sans le filtre de l'accueil, le bloc « Série interrompue » revient (NEGA) ; sans la mémoire de la sortie déjà notée, G2-2 donne 194 (NEGB).
- Il reste deux choses, mineures : N6 et N7 ci-dessous.

### N3 et E4a

- E4b rejoué (écritures retardées de 4 s, page rechargée 1,5 s après « Garder ce match ») : au rechargement, le match est gardé, le stock est à 195, plus rien n'attend ; aucune reprise proposée.
- Page rechargée à l'intérieur du bloc d'écriture, à trois endroits (lecture retardée de 3 s sur le magasin des matchs, puis des lots, puis des réglages ; dans ce dernier cas, le match et le stock sont déjà demandés à la base, pas encore validés) : chaque fois, rien n'est écrit (aucun match, stock 200, match toujours en attente). Repris et gardé : un match, stock 195 (S1, six contrôles).
- Le même match au résultat dans deux fenêtres, gardé dans la seconde puis dans la première : la première dit « Ce match était déjà gardé. », un match, stock 195 (S3).
- E4a : réussi comme au second contrôle, et aussi avec un bloc ralenti de l'intérieur (S2a : la liste arrive après le bloc, avec le match gardé et sans reprise) ; une autre épreuve démarre ensuite au premier toucher (S2b).

### N4

- C2b rejoué : Progression n'affiche plus l'annonce du programme créé en retard.
- Aucune phrase courante n'a disparu. Quinze phrases essayées, chacune vue sur son écran, et plus là quand on touche l'onglet de nouveau (S9a, S9b) : arme par défaut, arme supprimée, lot supprimé, séance du carnet supprimée, programme enregistré, programme créé, programme supprimé, « Minuteur arrêté. » au retour sur la liste, « Minuteur arrêté. » dit par Progression quand on y arrive, match abandonné, match gardé, match supprimé, « Aucun impact compté », série interrompue effacée, série supprimée.
- Contrôle négatif : si la phrase est donnée au premier écran venu, C2b échoue (NEGD).
- Lu dans le code, non rejoué : deux phrases destinées au même écran avant qu'il s'affiche, seule la dernière est montrée.

### Verrou d'écran

- Le navigateur d'essai refuse le vrai verrou. Avec une doublure qui l'accorde 1,5 s après la demande : minuteur quitté 0,4 s après son départ, le verrou accordé ensuite est rendu (S10a). Témoin : en marche il est tenu, quitté il est rendu (S10b). Sur la copie où la ligne est retirée, il reste pris (NEGE).
- Tir : même chose pour le tir en direct (film) et pour l'essai sans caméra, quittés 0,5 s après leur ouverture, avec une doublure qui répond après 2,5 s : le verrou accordé ensuite est rendu (J1, deux contrôles). Au premier passage, mon script quittait trop tard, après l'accord du verrou : écrit « non lancé » (`P3-A14-verrou-tir-passage1.txt`), puis refait.
- Ce que cela ne dit pas : si un iPhone accorde le verrou assez tard pour que le cas arrive, et si l'écran s'y éteint bien ensuite.

## 25. Nouveaux constats

Aucun constat bloquant, aucun constat important. Trois mineurs.

**N6. Série d'après photo : la page fermée entre l'écriture de la série et celle de ses cartouches laisse une série gardée sans ses cartouches ni ses coups annoncés. Les documents disent « tout est fait, ou rien ».**
- Étapes : un lot de 200, une arme liée ; « Analyser une photo », photo de synthèse, 5 coups annoncés ; écritures retardées de 3 s ; « Valider » ; 1,2 s après, recharger la page.
- Attendu (journal D107, plan MD87) : rien d'écrit, ou la série avec ses 5 cartouches sorties (stock 195).
- Obtenu : la série est gardée (1 impact, « d'après une photo »), sans coups annoncés, sans munitions ; stock 200. Son résultat n'a pas de bloc « Munitions ». Rien ne propose de finir.
- La même coupure sur une série en direct ne perd rien : la série interrompue la reprend (G2-1). Un match s'écrit bien d'un seul bloc (S1).
- Ce que fait le code : `app.js`, `garderSerieUneFois` : `base.enregistrerSerie`, puis `base.munitionsDeSerie`, deux blocs. Le commentaire du code le dit (« la série est déjà gardée : si le stock ne peut pas être mis à jour, elle reste »). Ce sont les documents qui en disent plus que le code.
- Portée : sur un téléphone, l'intervalle entre les deux écritures se compte en millièmes de seconde ; mon retard l'étire à 3 s. Conséquence : un stock trop haut, sans message ; il se corrige à la main dans Matériel.
- Preuve : `P3-A11-troisieme.txt` (S4a, S4b), `P3-S4b.png`.

**N7. Pendant qu'une série s'enregistre, « Essayer sans caméra » touché sur l'accueil ne fait rien et ne dit rien.**
- Étapes : page neuve, C50 ; « Essayer sans caméra », 1 tir compté ; écritures retardées de 2,5 s ; « Terminer » ; 0,3 s après, retour ; l'accueil montre ses trois boutons ; toucher « Essayer sans caméra ».
- Attendu : le tir démarre, ou l'écran dit pourquoi il attend.
- Obtenu : l'accueil se redessine, sans message. L'enregistrement fini, le même bouton marche, et la série est gardée une fois (S11c).
- C'est l'envers de la correction de N2 : l'accueil ne montre plus le bloc « Série interrompue », mais l'écran de tir, lui, lit encore la série interrompue en base et renvoie à l'accueil. Lu dans le code : « Tirer en direct » passe par la même garde ; non rejoué.
- Aucune donnée touchée. Sur un téléphone, il faudrait revenir et toucher pendant l'enregistrement, soit quelques millièmes de seconde.
- Preuve : `P3-A11-troisieme.txt` (S11a à S11c), `P3-S11b.png`.

**N8. Documents : trois phrases disent plus que ce qui est fait.**
- Plan (MD87), journal (D107), preuve : « ce qui sort d'un lot s'écrit dans le même bloc que la série ou le match : tout est fait, ou rien ». Vrai pour un match. Pour une série, il y a deux blocs : voir N6.
- Plan (MD89) et journal (D110) renvoient à T70 pour le verrou du minuteur sur un vrai téléphone. T70 ne parle que du tir en direct (« Après avoir quitté le tir en direct, l'écran du téléphone s'éteint-il… »). Aucune ligne de la feuille de stand ne demande si l'écran s'éteint de nouveau après un minuteur quitté.
- Preuve, bilan : « bancs joués sur les 10 fichiers de vision tels qu'ils sont livrés (empreintes identiques, `essais/bancs-empreintes-vision.txt`) ». Les empreintes de ce fichier sont bien celles des fichiers livrés. Mais le fichier date de 11 h 45, trois heures après les bancs (8 h 10 à 9 h 00), et aucun programme du projet ne l'écrit ; `ecrire_preuve.py` dit « relevées au lancement des bancs ». Il prouve que la vision n'a pas changé depuis 11 h 45, pas qu'elle était celle-là à 8 h. Ce qui va dans le sens de l'équipe : les fichiers de vision portent des dates antérieures aux bancs (les derniers à 7 h 58), mes empreintes de 9 h 52 sont les mêmes, et les tranches de banc que j'ai rejouées au second contrôle donnaient ses chiffres. La phrase est donc vraie pour ce que j'ai pu recouper ; sa preuve est plus faible qu'elle ne le dit.

## 26. Ce que la correction des cartouches aurait pu casser

| Cas | Résultat |
|---|---|
| Vraie série (film), 3 impacts, lot de 200 | 197, une fois (G1a, G2) |
| Série d'après photo, 5 coups annoncés | 195 (S6a) |
| Tir simulé, arme liée à un lot | rien ne sort, pas de ligne de munitions (S6g) |
| Match 830, 5 coups | 195, l'annonce le dit (S1, S2a) |
| Série passée d'une arme à une autre | les 5 cartouches retournent au premier lot et sortent du second (S6b) |
| Même changement, page rechargée pendant le bloc | rien n'a bougé (S6c) |
| Lot presque vide (2 cartouches pour 5 coups) | lot à 0, 2 sorties notées, l'écran le dit ; série repassée ailleurs : les 2 reviennent (S6d, S6e) |
| Série passée à une arme sans lot | plus de sortie notée, stocks rétablis (S6e) |
| Lot supprimé alors qu'une série en porte une sortie | pas d'erreur ; la série repasse à une autre arme, 5 cartouches sortent du nouveau lot (S6f) |
| Deux fenêtres gardent le même match | une fois, « Ce match était déjà gardé. » (S3) |
| Navigateur sans stockage | photo de 5 coups puis match de 5 coups : stock 190, chaque sortie dite (S7) |

Régression : 72 contrôles sur 72 (A5), 25 sur 25 (R), 41 sur 41 (X et les autres retards), aucune erreur dans la console.

## 27. Documents et chiffres de l'équipe

| Ce que dit l'équipe | Ce que j'ai vérifié |
|---|---|
| `npm test` : 164 sur 164 | rejoué sur le code remis : 164 sur 164 (`P3-V1-npm-test.txt`) |
| Navigateur : 64 sur 64, dont F63 et F64 | rejoué en entier sur le code remis, depuis une copie de la suite hors du projet (`/tmp/ce6-equipe`) contre l'appli servie : 64 sur 64 en 890 s (`P3-V5-suite-equipe.txt`) |
| `rapport-1.0.0-beta.6.json` : 64 sur 64 | lu : 64 sur 64, écrit à 11 h 59 |
| Passages : 5 sur 5, 8 sur 8, 8 sur 8, 8 sur 8 | lu dans le fichier (12 h 00). Rejoué pour le seul passage depuis la bêta 5, celle qui est en ligne, depuis ma copie de la suite (ancienne version lue dans `/tmp/beta5/app`, sans y écrire) : 8 étapes sur 8 (`P3-V6-passage-b5.txt`). Les trois autres passages : non rejoués |
| 61 défauts remis, 61 détectés | lu dans le fichier (12 h 33) ; non rejoué |
| `mesure-md71.json` : 0 sur 24 | lu dans le fichier (12 h 04) ; non rejoué |
| Bancs du comptage non rejoués, vision inchangée | vision inchangée : vérifié par les empreintes |
| Bancs joués sur les fichiers de vision livrés | empreintes identiques ; réserve sur la date du relevé : N8 |
| Plan, MD79 : 10 en trop sur 360 | corrigé ; le détail par cible est celui de mon second contrôle |
| Plan, MD80 : trous de 5,0 points, 3,6 annoncés | corrigé |
| Plan, MD86 : reste de N1 à la caméra | juste, et prudent : « non rejoué à la caméra » |
| Plan, MD87 et journal D107 | « tout est fait, ou rien » est trop dit pour une série : N6, N8 |
| Plan, MD88 et journal D109 | juste |
| Plan, MD89 et journal D110 | justes sur ce qui est fait ; T70 ne couvre pas le minuteur : N8 |
| Plan, MD90 et journal D111 | justes |
| Journal, D103 retouché | cohérent avec D107 |
| `essai-terrain.md`, T66 et « ce que le banc ne dit pas » | à jour ; mes chiffres y sont bien recopiés (10 sur 360, 35 contre 29 sur 1 620) |
| `mesure-part-trait.txt` : taille annoncée et taille du trou simulé | justes : je retrouve les douze valeurs par le calcul (`P3-V3-tailles.txt`), et les six tailles simulées dans le navigateur (S8). Le reste du fichier : non rejoué |
| Preuve : bilan | 164, 64, les quatre passages et 61 sont ceux de leurs fichiers ; les chiffres des bancs viennent de fichiers qui n'ont pas changé depuis le second contrôle ; épreuves du TAR et contrastes : non regardés |

Une précision sur les dates. Les quatre fichiers modifiés de `app/` portent une date (12 h 22 à 12 h 33) postérieure au rapport de la suite du navigateur (11 h 59), aux passages et à `mesure-md71.json`. `app.js` date de la seconde même où le contrôle négatif de l'équipe écrit son rapport : c'est lui qui remet les fichiers en place. Les dates ne prouvent donc pas que la suite de 11 h 59 a tourné sur le code remis. C'est pourquoi je l'ai rejouée.

## 28. Contrôles négatifs

Cinq, chacun sur une copie de `app/` dans `/tmp/ce6-neg3`, servie sur le port 8097 par un serveur à moi, arrêté par son numéro de processus (32081). Rien n'a été modifié dans le projet ; à la fin, la copie est de nouveau identique au code remis.

| | Ce qui est retiré dans la copie | Mon contrôle | Résultat sur la copie |
|---|---|---|---|
| NEGA | le filtre de l'accueil (série en cours d'enregistrement) | S11a | échec : le bloc « Série interrompue » revient |
| NEGB | la mémoire de la sortie déjà notée | G2-2b | échec : stock 194 |
| NEGC | le calibre du tir simulé en essai sans caméra | S8 | échec : 6,9 points sur le pistolet vitesse 25 m |
| NEGD | la phrase réservée à son écran | C2b | échec : l'annonce revient sur Progression |
| NEGE | le verrou rendu quand le minuteur est quitté | S10a | échec : verrou resté pris |

## 29. Ce que je n'ai pas vérifié

Non rejoué, faute de temps (contrôle d'une heure) :
- ma matrice des écrans en retard (216 contrôles), mes scénarios de caméra K01 à K10, le comptage dans le navigateur (28 contrôles), les parties E1 et D de mes scénarios du second contrôle ;
- mes séries Node sur le comptage et les tranches de banc : les fichiers de vision sont les mêmes, à l'octet près ;
- `mesure-part-trait.mjs`, le contrôle négatif de l'équipe (61 défauts), `mesure-md71`, les passages depuis la 0.2.2, la bêta 3 et la bêta 4, le contrôle des épreuves du TAR, les contrastes : lus dans leurs fichiers, ou pas regardés.

Non vérifié :
- tout ce qui demande un téléphone : vraie caméra, vraie optique, Safari, verrou d'écran réel, lenteur réelle du stockage ;
- le reste de N1 à la caméra (arme déclarée plus grosse que celle qu'on tire) : pas de film à cette échelle ;
- le changement d'arme d'une série dans un navigateur sans stockage ; la même série interrompue gardée dans deux fenêtres (lu dans le code : même chemin que G2-2) ; un lot à 0 dès le départ ; la série interrompue plus ancienne que la série gardée.

## 30. Avis

**Oui, la bêta 6 remise peut être mise en ligne.**

1. Les cinq constats du second contrôle sont traités. N2, N3 et N4 sont corrigés, chacun rejoué et chacun avec un contrôle négatif. N1 est corrigé là où il était naturel (essai sans caméra) et écrit comme une dette là où il reste (caméra, arme déclarée plus grosse que celle qu'on tire). N5 est corrigé.
2. La correction des cartouches n'a rien cassé de ce que j'ai essayé : onze cas de stock, 138 contrôles de régression, aucun échec.
3. Ce qui reste est mineur et demande un enregistrement ralenti exprès : une photo validée dont la page se ferme entre deux écritures garde la série sans ses cartouches (N6) ; un bouton de l'accueil ne répond pas pendant un enregistrement (N7). Je ne retarderais pas la mise en ligne pour eux.
4. À corriger dans les documents, avant ou juste après : la phrase « tout est fait, ou rien » pour une série, le renvoi à T70 pour le minuteur, la date du relevé d'empreintes (N8).

Confiance :
- Forte : corrections de N2, N3, N4 et de N1 en essai sans caméra ; régression ; chiffres rejoués.
- Forte sur l'existence de N6 et N7 (reproduits). Faible sur leur fréquence réelle : retards posés par moi.
- Moyenne sur le verrou d'écran : prouvé avec une doublure seulement.
- Moyenne sur le comptage : rien n'a changé dans la vision depuis le second contrôle, et tout y reste simulé.
- Nulle sur le terrain : rien n'y a été fait.

La décision de mettre en ligne ne m'appartient pas.

# Quatrième contrôle

Testeur indépendant, 30 décembre 2026, de 14 h 13 à 14 h 32 (temps universel). Contrôle très court : seulement mes constats N6, N7 et N8 du troisième contrôle, et ce que leur correction a pu casser. Même cadre : je n'ai pas vu les corrections s'écrire, je ne corrige rien, je n'ai écrit que dans `essais/contre-essai-1.0.0-beta.6/` (fichiers `P4-…`) et à la suite de ce rapport. Les trois premières parties, ci-dessus, n'ont pas été touchées.

**Rien n'a été vu sur un vrai téléphone.** Chromium sans écran, format téléphone 390 × 844 ; tir simulé, ou film de synthèse à la place de la caméra. Les retards de stockage sont posés par moi : ils disent qu'un défaut existe ou non, pas à quelle fréquence il arriverait.

## 31. Version testée

- `app/` : 32 fichiers. Empreintes relevées au début : `P4-empreintes_app.txt`, identiques à `/tmp/empreintes-beta6-avant-testeur-passe4.txt`. Relevées de nouveau à la fin : identiques (`P4-empreintes_app-fin.txt`) ; les 32 fichiers servis sur le port 8090 sont ceux du dossier. Aucun autre fichier du projet n'a changé pendant ce contrôle.
- 2 fichiers diffèrent du troisième contrôle, et eux seuls : `js/app.js` et `js/base.js`. Les copies de `/tmp/md71/avant-tour4/` ont bien les empreintes de mon troisième contrôle. `app/js/vision/` : inchangé.
- Numéros de version inchangés : 1.0.0-beta.6, `sw.js` mouche-1.0.0-beta.6. Serveur de l'équipe, port 8090, processus 28115 : non touché.

## 32. Bilan

| | Nombre |
|---|---|
| Contrôles faits | 138 |
| Réussis | 132 |
| Échecs | 6 : 5 pour N9 ; 1 contrôle négatif où c'est mon propre scénario qui ne voyait plus rien (chapitre 37) |
| Non lancés | 0 |

| Lot | Contrôles | Réussis | Sortie |
|---|---|---|---|
| S4, S6, S7, S11 du troisième contrôle, rejoués | 12 | 12 | `P4-A11-troisieme.txt` |
| Scénarios nouveaux : page rechargée à l'intérieur du bloc (photo, vraie série), série gardée deux fois, écran pendant le bloc | 11 | 11 | `P4-A15-un-seul-bloc.txt` |
| E1, C, F du second contrôle, rejoués | 20 | 19 | `P4-A9-nouveaux.txt` |
| Un tir compté pendant l'enregistrement, cinq durées | 5 | 1 | `P4-A16-tir-pendant-enregistrement.txt` |
| Régression : lot A5 | 72 | 72 | `P4-A5-regression.txt` |
| Une photo validée alors qu'une série interrompue attend ; C1 avec 100 ms | 2 | 2 | `P4-A17-photo-et-serie-interrompue.txt` |
| Contrôles négatifs, sur une copie hors du projet | 5 | 4 | `P4-NEGA…` à `P4-NEGD2…` |
| Chiffres et documents de l'équipe | 11 | 11 | chapitre 36 |

## 33. Constats du troisième contrôle : où ils en sont

| Constat | État | Preuve |
|---|---|---|
| N6, série d'après photo gardée sans ses cartouches | **corrigé** | S4a, Q1, Q3 |
| N7, « Essayer sans caméra » muet pendant un enregistrement | **corrigé** | S11a à S11c, Q5 |
| N8, trois phrases des documents | **corrigé** | chapitre 36 |

### N6

- S4a rejoué tel quel (écritures retardées de 3 s, page rechargée 1,2 s après « Valider ») : la série est là avec ses 5 coups annoncés et ses 5 cartouches sorties, stock 195. S4b n'a plus lieu d'être.
- Page rechargée à l'intérieur du bloc, retenu 3 s par moi à deux endroits : avant toute écriture, puis après que la série et le stock ont été demandés à la base. Les deux fois : aucune série, stock 200. L'écran revient sur « Photo », photo à choisir de nouveau. Validée de nouveau : une série, 5 coups annoncés, 5 cartouches sorties, stock 195 (Q1, quatre contrôles).
- Vraie série (film, 3 impacts, lot de 200), page rechargée à l'intérieur du bloc : aucune série, stock 200, la série interrompue est proposée. « Garder et voir le résultat » : une série, 3 cartouches, stock 197, plus rien en attente (Q3).
- Série déjà gardée, gardée de nouveau : la même série interrompue affichée dans deux fenêtres, gardée dans la seconde puis dans la première : une série, stock 197 (Q4). Sur la copie où la mémoire de la sortie est retirée : stock 194 (NEGC).
- Une photo validée n'efface toujours pas la série interrompue d'un autre tir : une série interrompue de 2 impacts attend, une photo est validée, la photo est gardée et la série interrompue reste proposée (W1). Sur la copie où le contrôle « c'est bien la sienne » est retiré, elle disparaît (NEGD2). Mon scénario E1 du second contrôle réussit aussi, mais il ne prouve plus ce point : voir chapitre 37.
- Cas de stock du troisième contrôle, tous rejoués et réussis : photo de 5 coups (195), changement d'arme (les cartouches retournent au premier lot et sortent du second), page rechargée pendant ce changement (rien n'a bougé), lot presque vide (0, 2 sorties notées, l'écran le dit), arme sans lot, lot supprimé, tir simulé (rien ne sort), navigateur sans stockage (190 après une photo et un match).

### N7

- S11 rejoué (écritures retardées de 2,5 s, « Terminer », retour 0,3 s après) : pas de « Série interrompue » sur l'accueil ; « Essayer sans caméra » touché aussitôt lance un tir ; la série précédente est gardée une fois.
- **Ce qui se passe à l'écran pendant que le bloc dure** (bloc retenu 3 s par moi, Q5) : l'adresse change tout de suite, mais l'écran de tir reste affiché tel quel, « Tire quand tu veux. », avec ses boutons « Tirer un coup », « Annuler » et « Terminer ». Il n'obéit plus et rien ne dit qu'il enregistre. L'accueil arrive 3,2 s après « Terminer », quand le bloc finit, sans « Série interrompue ». Même chose si l'on demande Matériel pendant le bloc : l'écran de tir reste 3,1 s, puis Matériel s'affiche, seul. Preuve : `P4-Q5-pendant-le-bloc.png`.
- C'est le prix du choix fait : tous les écrans qui lisent les séries, les lots ou les réglages attendent la fin du bloc. Sans mes retards, je n'ai vu aucune attente. Si un bloc durait sur un téléphone chargé, le tireur verrait un écran figé, sans explication. Ce n'est pas un défaut de données ; à ranger avec T69.
- Sur la copie où la série interrompue n'est plus effacée dans le bloc : le bloc « Série interrompue » revient sur l'accueil et les boutons de tir disparaissent (NEGA).

### N8

- « Tout est fait, ou rien » pour une série (journal D112, plan MD91) : vrai maintenant, voir N6.
- T70 : « Après avoir quitté le tir en direct, puis après avoir quitté un minuteur en marche… ». Les deux sont couverts.
- Preuve, bilan : « Pour cette version, ce relevé a été fait au lancement des bancs dans un fichier de travail, puis recopié dans le projet ; la commande `npm run banc:empreintes` le fait désormais. » La phrase ne dit plus davantage que ce qui est fait. La commande existe (`package.json`, `essais/relever-empreintes-vision.mjs`) ; lancée depuis ma copie hors du projet, elle écrit le même fichier que celui du projet, qui a bien les empreintes des fichiers de vision remis.
- Deux limites, pour mémoire : je ne peux pas vérifier le « fichier de travail » ; et la commande relève l'état de la vision au moment où on la lance, rien ne l'attache à une sortie de banc. `CLAUDE.md` dit de la lancer d'abord : cela repose sur la discipline.
- D113 et MD92 : justes.

## 34. Nouveau constat

Aucun constat bloquant, aucun constat important. Un mineur, qui est une régression.

**N9. Un tir compté pendant l'enregistrement de la série fait revenir la « Série interrompue », pour une série déjà gardée.**
- Étapes : page neuve, C50 ; « Essayer sans caméra », 2 tirs comptés ; écritures retardées de 1,5 s ; « Tirer un coup » ; 0,15 s après, « Terminer » ; attendre le résultat ; onglet Tir.
- Attendu : le résultat, puis un accueil sans « Série interrompue ». C'est mon contrôle C1 du second contrôle : réussi au second et au troisième contrôle (`P3-A9-nouveaux.txt`).
- Obtenu : le résultat montre 2 impacts ; la série est gardée avec 2 impacts. L'accueil dit « Série interrompue : 3 impacts gardés. Garde-la ou efface-la avant d'en tirer une autre. » et cache les trois boutons de tir. « Garder et voir le résultat » : la même série passe à 3 impacts, sans série en double (C1b).
- Selon la durée de l'enregistrement (`P4-A16…`, `P4-A17…`) : rien sans retard, rien avec une fin d'écriture annoncée 100 ms en retard ; le défaut apparaît à 300, 600 et 1 000 ms, et aussi quand c'est le bloc lui-même qui est retenu 1,5 s. Un enregistrement d'environ un tiers de seconde suffit donc.
- Ce que fait le code : `app.js`. La série interrompue est maintenant effacée dans le bloc de la série, au début de l'enregistrement. Avant, elle l'était à la fin. Pendant que l'appli attend la fin du bloc, l'écran de tir compte encore : le tir parti juste avant « Terminer » est confirmé, et `sauverBrouillon` récrit la série interrompue après le bloc. `sauverBrouillon` ne regarde pas si la série est en train d'être gardée (`T.fin`). « Annuler » passe par le même chemin : lu dans le code, non rejoué.
- Conséquence pour une vraie série, lue dans le code et non rejouée : « Garder et voir le résultat » ajoute l'impact à la série, mais le stock ne bouge pas (la sortie déjà notée est gardée) : une cartouche de moins que de coups. « Effacer » laisse la série telle qu'elle a été gardée. Rien n'est perdu.
- Portée : il faut un tir parti juste avant « Terminer » (0,15 s dans mes essais), pas encore compté, et un enregistrement qui dure assez pour qu'il le soit. Sans retard, et avec 100 ms, rien ne se voit. Je ne sais pas combien dure un enregistrement sur un téléphone chargé.
- Preuve : `P4-A9-nouveaux.txt` (C1, C1b), `P4-C1.png`, `P4-A16-tir-pendant-enregistrement.txt`.

## 35. Régression

- Lot A5 : 72 contrôles sur 72, aucune erreur dans la console.
- E1, C et F du second contrôle : 19 sur 20. Le seul échec est C1 (N9). F5 et F5c, qui étaient N2, réussissent.

## 36. Documents et chiffres de l'équipe

| Ce que dit l'équipe | Ce que j'ai vérifié |
|---|---|
| `npm test` : 165 sur 165 | rejoué sur le code remis : 165 sur 165 (`P4-V1-npm-test.txt`) |
| Navigateur : 64 sur 64 | lu dans `rapport-1.0.0-beta.6.json` : 64 sur 64, écrit à 13 h 41. Rejoué depuis ma copie de la suite hors du projet, contre l'appli servie : F10, F14, F26 et F59 à F64, 9 sur 9 en 193 s (`P4-V5-essais-equipe.txt`). Les 55 autres : non rejoués |
| Passages : 5 sur 5, 8 sur 8, 8 sur 8, 8 sur 8 | lu dans le fichier (13 h 43) ; non rejoué |
| 62 défauts remis, 62 détectés | lu dans le fichier (14 h 09) ; non rejoué. Les deux nouveaux visent F60 et F63 |
| Vision inchangée | vérifié par les empreintes |
| `bancs-empreintes-vision.txt` = fichiers de vision remis | vérifié |
| `npm run banc:empreintes` | la commande existe et redonne le même fichier (lancée depuis ma copie) |
| Journal D112, plan MD91 | justes sur ce qu'ils disent ; ils ne parlent pas de N9 |
| Journal D113, plan MD92 | justes |
| T70 | couvre le tir en direct et le minuteur |
| Preuve : phrase sur le relevé d'empreintes | ne dit plus davantage que ce qui est fait |

Comme au troisième contrôle, `app.js` et `base.js` portent une date (14 h 07 et 14 h 09) postérieure au rapport de la suite du navigateur (13 h 41) : c'est le contrôle négatif de l'équipe qui les remet en place. Je n'ai pas eu le temps de rejouer les 64 essais ; les 9 rejoués sont ceux qui touchent aux séries, aux séries interrompues et aux retards.

## 37. Contrôles négatifs

Cinq, chacun sur une copie de `app/` dans `/tmp/ce6-neg4`, servie sur le port 8097 par un serveur à moi, lancé deux fois et arrêté chaque fois par son numéro de processus (30133, puis 31301). Rien n'a été modifié dans le projet ; à la fin, la copie est de nouveau identique au code remis.

| | Ce qui est retiré dans la copie | Mon contrôle | Résultat sur la copie |
|---|---|---|---|
| NEGA | l'effacement de la série interrompue dans le bloc | S11a | échec : le bloc « Série interrompue » revient |
| NEGB | la sortie des cartouches dans le bloc | Q1 (suite) | échec : série sans cartouches, stock 200 |
| NEGC | la mémoire de la sortie déjà notée | Q4 | échec : stock 194 |
| NEGD | le contrôle « cette série interrompue est bien la sienne » | E1 | **réussi : mon scénario ne voit rien** |
| NEGD2 | le même | W1 | échec : la série interrompue de l'autre tir est effacée |

NEGD est un défaut de mon scénario, pas de l'appli. E1 validait la photo avant de commencer le tir, avec une fin d'écriture annoncée en retard : depuis que la série s'écrit d'un seul bloc, ce bloc est fini avant que la série interrompue existe, et E1 ne passe plus par le contrôle visé. J'ai écrit W1 (la série interrompue attend déjà quand la photo est validée) et refait le contrôle négatif avec lui.

Le « tout ou rien » lui-même n'a pas de contrôle négatif, chez moi non plus : l'écriture en deux temps ne se remet pas par un remplacement de ligne. Il est prouvé directement (Q1, Q3).

## 38. Ce que je n'ai pas vérifié

Non rejoué, faute de temps (contrôle de 30 minutes) :
- 55 des 64 essais de l'équipe dans le navigateur, les passages, le contrôle négatif de l'équipe ;
- mes scénarios R et X, ma matrice des écrans en retard, mes scénarios de caméra, le minuteur et les matchs (leur code n'a pas changé), tout le comptage (vision inchangée).

Non vérifié :
- tout ce qui demande un téléphone ;
- N9 sur une vraie série, et sa conséquence sur le stock : lues dans le code ;
- un stockage lent sans mes retards : je ne sais pas si un bloc peut durer assez pour que l'écran figé (N7) ou N9 se voient.

## 39. Avis

**Oui, la bêta 6 remise peut être mise en ligne.**

1. N6, N7 et N8 sont corrigés. Une série s'écrit bien d'un seul bloc : coupée en plein enregistrement, rien n'est écrit, et rien ne sort deux fois.
2. La correction a un prix, N9 : un tir compté pendant un enregistrement lent fait revenir une « Série interrompue » pour une série déjà gardée. C'est une régression par rapport au troisième contrôle. Elle ne perd rien, elle dit quoi faire, et elle demande un tir dans l'instant qui précède « Terminer » et un enregistrement d'au moins un tiers de seconde. Je ne retarderais pas la mise en ligne pour elle, mais je l'écrirais au plan dès maintenant et je la corrigerais dans la version suivante. Si l'équipe préfère la corriger avant, il faudra rejouer au moins C1, les cinq durées, S11, Q1 à Q5 et le lot A5.
3. Aucune autre régression trouvée : 72 contrôles sur 72, les cas de stock, les 9 essais de l'équipe rejoués.

Confiance :
- Forte : N6 et N7 corrigés (rejoués, page rechargée à l'intérieur du bloc) ; existence de N9 (reproduit, six durées).
- Faible sur la fréquence réelle de N9 et de l'écran figé : retards posés par moi.
- Moyenne sur le reste de l'appli : je n'ai rejoué qu'une partie de mes lots, le code touché étant celui de l'enregistrement des séries.
- Nulle sur le terrain : rien n'y a été fait.

La décision de mettre en ligne ne m'appartient pas.

# Cinquième contrôle

Testeur indépendant, 30 décembre 2026, de 14 h 57 à 15 h 17 (temps universel). Contrôle le plus court : mon constat N9 du quatrième contrôle, et ce que sa correction a pu casser. Même cadre : je n'ai pas vu la correction s'écrire, je ne corrige rien, je n'ai écrit que dans `essais/contre-essai-1.0.0-beta.6/` (fichiers `P5-…`) et à la suite de ce rapport. Les quatre premières parties, ci-dessus, n'ont pas été touchées.

**Rien n'a été vu sur un vrai téléphone.** Chromium sans écran, format téléphone 390 × 844 ; tir simulé, ou film de synthèse à la place de la caméra. Les retards et les refus d'écriture sont posés par moi.

## 40. Version testée

- `app/` : 32 fichiers. Empreintes relevées au début : `P5-empreintes_app.txt`, identiques à `/tmp/empreintes-beta6-avant-testeur-passe5.txt`. Relevées de nouveau à la fin : identiques (`P5-empreintes_app-fin.txt`) ; les 32 fichiers servis sur le port 8090 sont ceux du dossier. Aucun autre fichier du projet n'a changé pendant ce contrôle.
- Un seul fichier diffère du quatrième contrôle : `js/app.js`. La copie de `/tmp/md71/avant-tour5/` a bien l'empreinte de mon quatrième contrôle. Trois ajouts : la boucle du tir ne compte plus quand la série s'enregistre ; l'écran de tir est rendu inerte dès « Terminer » ; il redevient actif si l'enregistrement échoue.
- Numéros de version inchangés : 1.0.0-beta.6, `sw.js` mouche-1.0.0-beta.6. Serveur de l'équipe, port 8090, processus 28115 : non touché.

## 41. Bilan

| | Nombre |
|---|---|
| Contrôles faits | 135 |
| Réussis | 134 |
| Échecs | 1 : N10 (clavier, défaut ancien) |
| Non lancés | 0 |

| Lot | Contrôles | Réussis | Sortie |
|---|---|---|---|
| C1 et ses durées (0, 300, 600, 1 000 ms, bloc retenu 1,5 s) | 5 | 5 | `P5-A16-tir-pendant-enregistrement.txt` |
| C1 à 100 ms ; photo validée alors qu'une série interrompue attend | 2 | 2 | `P5-A17-photo-et-serie-interrompue.txt` |
| C et F du second contrôle (dont C1 et F5) | 17 | 17 | `P5-A9-nouveaux.txt` |
| S11 | 3 | 3 | `P5-A11-troisieme.txt` |
| Q1 à Q5 | 11 | 11 | `P5-A15-un-seul-bloc.txt` |
| Scénarios nouveaux : touchers pendant l'enregistrement, enregistrement refusé, retour, caméra, clavier | 18 | 17 | `P5-A18-serie-figee.txt`, `P5-A18-V1bis.txt` |
| Régression : lot A5 | 72 | 72 | `P5-A5-regression.txt` |
| Contrôles négatifs, sur une copie hors du projet | 3 | 3 | `P5-NEGA…` à `P5-NEGC…` |
| Chiffres de l'équipe | 4 | 4 | chapitre 45 |

## 42. N9 : corrigé

- C1 rejoué : le résultat montre 2 impacts, la série est gardée avec 2 impacts, plus rien n'attend, l'accueil est sans « Série interrompue ».
- Les durées : sans retard, puis avec une fin d'écriture annoncée 100, 300, 600 et 1 000 ms en retard, puis avec le bloc lui-même retenu 1,5 s. Six fois le même résultat, juste. Au quatrième contrôle, quatre de ces six échouaient.
- Le coup parti 0,15 s avant « Terminer » n'est pas dans la série : l'équipe le dit (journal D114), et c'était déjà vrai avant.
- Pourquoi cela tient. Pendant l'enregistrement (bloc retenu 2,5 s, puis fin d'écriture annoncée 3 s en retard), j'ai touché « Annuler » deux fois, « Tirer un coup », la croix, puis Tab et Entrée au clavier : 2 impacts avant, 2 après ; aucun tir de plus ; 30 images analysées avant, 30 après ; aucune feuille (V1). Au film, à la place de la caméra : 194 images analysées au toucher de « Terminer », 194 après 1,2 s (V5a).
- Les deux lignes comptent, chacune a son contrôle négatif : sans l'arrêt de la boucle, quatre des cinq durées échouent de nouveau (NEGA) ; sans l'écran inerte, « Annuler » obéit pendant l'enregistrement (NEGB).

## 43. Ce que la correction aurait pu casser

Rien, dans ce que j'ai essayé.

| Question | Réponse | Preuve |
|---|---|---|
| « Annuler » touché pendant l'enregistrement | sans effet : la série gardée a ses 2 impacts, rien n'attend ensuite | V1, huit contrôles |
| L'enregistrement échoue (écriture refusée par moi, bloc annulé) | l'appli le dit et dit quoi faire : « La série n'a pas pu être gardée… Tes impacts sont toujours là. Libère un peu de place sur le téléphone, puis touche de nouveau « Terminer ». » ; aucune série écrite, les 2 impacts restent | V3a |
| L'écran de tir obéit-il de nouveau ? | oui : il n'est plus inerte, « Terminer » est libre, la croix ouvre « Quitter la série ? » | V3b, V3c |
| Compte-t-il de nouveau ? | oui : les images sont de nouveau analysées (37, puis 42 en 0,7 s), un tir part et est compté, « Annuler » le retire | V3b |
| « Terminer » marche-t-il au second essai ? | un second refus redit le message ; l'écriture de nouveau permise, la série est gardée une fois, 2 impacts, rien en attente | V3c |
| Refus alors que l'écran a été quitté (retour 0,3 s après « Terminer ») | l'accueil arrive, obéit, et propose la série interrompue de 2 impacts ; aucune série écrite ; « Garder et voir le résultat » la garde ensuite. Rien ne dit qu'un enregistrement a échoué : le tireur voit seulement « Série interrompue » | V4a, V4b |
| Bouton retour du téléphone pendant l'enregistrement | l'accueil arrive quand le bloc finit, sans « Série interrompue », série gardée une fois ; « Essayer sans caméra » lance un tir | S11, Q5, V5c |
| Caméra (film) : refermée après « Terminer » ? | oui. Pendant l'enregistrement elle reste ouverte, l'écran de tir étant encore là ; au résultat elle est refermée et le verrou d'écran est rendu (doublure). Avec le retour du téléphone, elle est refermée tout de suite, avant même que l'accueil s'affiche | V5a à V5c |
| Caméra et refus | la caméra reste ouverte, les images sont de nouveau analysées (200, puis 207 en 0,9 s) ; « Terminer » au second essai garde les 3 impacts et referme la caméra | V5d |
| L'écran suivant reste-t-il inerte ? | non : ni le résultat (V1, V3c, V5b), ni l'accueil (V4a, V5c, Q5). L'onglet Tir obéit, un nouveau tir démarre et compte | V1 (suite) |
| Une série d'un seul bloc (quatrième contrôle) | tient toujours : page rechargée à l'intérieur du bloc, rien d'écrit ; série gardée deux fois, stock 197 | Q1 à Q4 |

Régression : lot A5, 72 sur 72 ; C et F du second contrôle, 17 sur 17 ; aucune erreur dans la console.

Une erreur de mon script, corrigée et rejouée : au premier passage de V1, avec une fin d'écriture annoncée 1,5 s en retard, mes touches Tab et Entrée arrivaient après la fin de l'enregistrement, sur l'écran du résultat, et y ouvraient une feuille. Refait avec 3 s (`P5-A18-V1bis.txt`) : 8 sur 8. Les 8 contrôles de V1 comptés au bilan sont ceux du passage refait.

## 44. Nouveaux constats

Aucun constat bloquant, aucun constat important. Un mineur, qui n'est pas une régression.

**N10. Au clavier, après un enregistrement refusé, le curseur n'est plus sur « Terminer ».**
- Étapes : tir simulé, 2 tirs comptés ; écriture des séries refusée ; curseur sur « Terminer », Entrée ; la feuille « La série n'a pas pu être gardée » s'ouvre ; Échap.
- Attendu : le curseur revient sur « Terminer » ; Entrée relance l'enregistrement.
- Obtenu : le curseur est sur la page, nulle part ; Entrée ne fait rien. Il faut revenir à « Terminer » avec Tab.
- Ce n'est pas la correction de N9 : même résultat sur le code de mon quatrième contrôle (`P5-A18-V6-code-du-4e-controle.txt`, copie hors du projet, port 8098). Le bouton, désactivé pendant l'enregistrement, perd le curseur ; la feuille note où rendre le curseur à ce moment-là.
- Portée : clavier seulement, et seulement après un refus d'écriture. Au doigt, rien ne se voit.
- Preuve : `P5-A18-serie-figee.txt` (V6).

À connaître, sans être des défauts :
- Pendant l'enregistrement, l'écran de tir figé ne dit rien, comme au quatrième contrôle. Si l'enregistrement ne finissait ni bien ni mal, l'écran resterait figé : non essayé.
- Le coup parti juste avant « Terminer » et pas encore compté est perdu sans un mot. C'était déjà vrai ; le journal le dit.

## 45. Chiffres de l'équipe

| Ce que dit l'équipe | Ce que j'ai vérifié |
|---|---|
| `npm test` : 165 sur 165 | rejoué sur le code remis : 165 sur 165 (`P5-V1-npm-test.txt`) |
| Navigateur : 64 sur 64 en 900,1 s | lu dans `rapport-1.0.0-beta.6.json` : 64 sur 64, 900,1 s, écrit à 14 h 52. Cette fois `app.js` (14 h 34) est antérieur au rapport. Rejoué depuis ma copie de la suite hors du projet, contre l'appli servie : F05, F06, F10, F12, F13, F14, F16, F17, F26 et F60 à F63, 13 sur 13 en 240 s (`P5-V5-essais-equipe.txt`). Les 51 autres : non rejoués |
| Passages : 5 sur 5, 8 sur 8, 8 sur 8, 8 sur 8 | lu dans le fichier (14 h 53) ; non rejoué |
| Journal D114, plan MD93 | justes sur le défaut et sur la correction. Ils disent « 2 défauts remis exprès, 2 détectés » : les deux défauts sont bien dans `controle_negatif.py`, mais le fichier de résultats en est encore à 62 (14 h 09). L'équipe annonce qu'elle rejouera les 64 après ce contrôle |

`docs/preuve-de-test-1.0.0-beta.6.md` date de 14 h 13, avant cette correction : elle ne parle pas encore de D114. À refaire avant la mise en ligne.

## 46. Contrôles négatifs

Trois, chacun sur une copie de `app/` dans `/tmp/ce6-neg5`, servie sur le port 8097 par un serveur à moi, arrêté par son numéro de processus (10080). Rien n'a été modifié dans le projet ; à la fin, la copie est de nouveau identique au code remis.

| | Ligne retirée dans la copie | Mon contrôle | Résultat sur la copie |
|---|---|---|---|
| NEGA | `if (T.fin) return;` dans la boucle du tir | C1 et ses durées | 4 échecs sur 5 : la « Série interrompue » revient à 300, 600, 1 000 ms et avec le bloc retenu |
| NEGB | `ecran.inert = true` à « Terminer » | V1 | échec : « Annuler » et la croix obéissent pendant l'enregistrement |
| NEGC | `ecran.inert = false` après un refus | V3 | échec : après le refus, l'écran de tir reste figé |

## 47. Ce que je n'ai pas vérifié

Non rejoué, faute de temps (contrôle de 20 minutes) :
- 51 des 64 essais de l'équipe, les passages, le contrôle négatif de l'équipe (62 dans le fichier, 64 annoncés) ;
- mes scénarios R et X, ma matrice des écrans en retard, mes scénarios de caméra K, le minuteur, les matchs, le comptage (leur code n'a pas changé : un seul fichier, trois ajouts).

Non vérifié :
- tout ce qui demande un téléphone ;
- à la caméra, un trou qui apparaît pendant que le comptage est arrêté, puis un enregistrement refusé : est-il compté à la reprise ? Je n'ai pas de film pour cela ;
- un enregistrement qui ne finit jamais ;
- un vrai refus d'écriture (téléphone plein) : le mien est posé dans la page, il annule le bloc et lève une erreur de place.

## 48. Avis

**Oui, la bêta 6 remise peut être mise en ligne.**

1. N9 est corrigé : rejoué sur six durées, avec deux contrôles négatifs.
2. La correction n'a rien cassé de ce que j'ai essayé : touchers pendant l'enregistrement, enregistrement refusé puis repris, retour du téléphone, caméra refermée, écran suivant, 72 contrôles de régression, 13 essais de l'équipe.
3. Ce qui reste de ce contrôle est mineur et ancien : N10, au clavier seulement.
4. Avant la mise en ligne, côté équipe : refaire la preuve de test (elle date d'avant cette correction) et rejouer les 64 contrôles négatifs, comme annoncé. Si le code ne change pas, les empreintes de `P5-empreintes_app.txt` permettent de vérifier que ce qui part en ligne est ce que j'ai contrôlé.

Confiance :
- Forte : N9 corrigé ; rien de cassé dans l'enregistrement d'une série, ce cinquième contrôle et le quatrième l'ayant retourné dans tous les sens que j'ai trouvés.
- Moyenne sur le reste de l'appli : rejoué en partie seulement aux quatrième et cinquième contrôles, le code touché étant celui du tir et de l'enregistrement.
- Faible sur ce qu'un téléphone lent ferait vraiment : tous les retards et les refus sont posés par moi.
- Nulle sur le terrain : rien n'y a été fait, et tout ce qui touche au comptage reste de la simulation.

La décision de mettre en ligne ne m'appartient pas.
