# Trace des modifications : version 1.0 bêta 10

Écrite par `python3 essais/tracer_modifications.py`, qui compare l'appli livrée à celle de la version précédente, fichier par fichier. Le programme refuse d'écrire cette page si un fichier de l'appli a changé sans être expliqué ci-dessous, ou si un essai cité n'a pas réussi.

Origine : trois remarques du propriétaire du projet, le 1er janvier 2027, après avoir essayé la 1.0 bêta 9. Il a validé une solution pour chacune avant tout changement (options C, D et G).

## Ce qui a changé, et pourquoi

| N° | Demande | Modification | Fichiers | Prouvée par | Défauts remis exprès |
| --- | --- | --- | --- | --- | --- |
| M1 | Remarque 1 : « je dois aller aussi sur l'onglet Progression et appuyer sur le bouton tirer la première série ? » (option C) | Onglet Progression sans série : le bouton « Tirer ma première série » est retiré. L'écran dit que les courbes apparaîtront toutes seules et que le tir se lance dans l'onglet Tir. | `app/js/ecran-progression.js` | F87, F77 | 3 détectés sur 3 |
| M2 | Remarques 1 et 3 : « on n'a pas la sensation que les cibles soient sauvegardées » (option C) | Résultat, juste après l'enregistrement : « Série gardée. Ta progression est à jour. », une fois, pour cette série seulement. Tir simulé : la phrase « Essai gardé. Il ne compte pas dans ta progression. » rejoint le bandeau « Tir simulé », en un seul message (contre-essai, B10-1). Sans stockage : l'écran dit que la série sera perdue à la fermeture, à chaque ouverture du résultat (contre-essai, B10-2). | `app/js/app.js`, `app/css/appli.css` | F88, F16 | 9 détectés sur 9 |
| M3 | Remarque 2 : « il faut réappuyer sur Progression pour passer à l'affichage des courbes » (option D) | Résultat : bouton « Mes courbes » au-dessus du titre, qui ouvre l'onglet Progression, après un tir comme depuis l'historique ou un record. | `app/js/app.js`, `app/css/appli.css` | F89, F16 | 6 détectés sur 6 |
| M4 | Remarque 3 : les vignettes des séries montraient toutes une cible neuve (option G) | La vignette de chaque série porte ses impacts, dans « Dernière série » (onglet Tir) et dans l'historique (onglet Progression). Les impacts de toutes les séries sont lus d'un seul coup. | `app/js/app.js`, `app/js/ecran-progression.js`, `app/js/base.js`, `app/js/dessin-cible.js` | F90 ; `essais/node/base.test.mjs` ; `essais/node/dessin-cible.test.mjs` ; passages depuis les versions précédentes (étape « Vignettes et résultat ») ; coût mesuré sur 300 séries : `essais/mesure-vignettes.json` | 8 détectés sur 8 |
| M5 | Trouvé par l'équipe en écrivant les tests du dessin | Un impact dont la place est illisible n'empêche plus de dessiner les autres (il cassait tout le dessin de la cible). | `app/js/dessin-cible.js` | `essais/node/dessin-cible.test.mjs` | sans objet |
| M6 | Règle du projet : le numéro de version change à chaque livraison | Version 1.0.0-beta.10 ; le cache hors ligne change de nom, ce qui fait remplacer l'ancienne appli sur les téléphones. | `app/js/app.js`, `app/sw.js`, `package.json` | passages depuis les versions précédentes (étapes « Première ouverture après la mise en ligne » et « Sans réseau ») | sans objet |
| M7 | Contre-essai indépendant de cette version (point « à vérifier »), reproduit par l'équipe : quand le téléphone refusait de garder une série d'après photo ou une série interrompue, rien ne le disait | Une feuille dit que la série n'a pas pu être gardée, pourquoi en clair (sans le texte brut de l'erreur du navigateur : second contrôle, B10-7) et quoi faire ; la photo, les impacts ou la série interrompue restent là ; le bouton obéit de nouveau. Si l'écran a été quitté entre-temps, le premier écran dessiné ensuite le dit (B10-8). La feuille de « Terminer » dit aussi la cause en clair. | `app/js/ecran-photo.js`, `app/js/app.js` | F91, F70 | 8 détectés sur 8 |

## Fichiers de l'appli changés depuis la version précédente

7 fichiers sur 34. Les autres sont identiques, octet pour octet, à ceux de la version précédente.

| Fichier | État | Lignes ajoutées | Lignes retirées | Modifications |
| --- | --- | --- | --- | --- |
| `app/css/appli.css` | modifié | 7 | 0 | M2, M3 |
| `app/js/app.js` | modifié | 47 | 10 | M2, M3, M4, M6, M7 |
| `app/js/base.js` | modifié | 17 | 0 | M4 |
| `app/js/dessin-cible.js` | modifié | 10 | 4 | M4, M5 |
| `app/js/ecran-photo.js` | modifié | 17 | 4 | M7 |
| `app/js/ecran-progression.js` | modifié | 7 | 7 | M1, M4 |
| `app/sw.js` | modifié | 1 | 1 | M6 |

Le code de vision (`app/js/vision/`) est inchangé : repérage, comptage et analyse d'une photo sont ceux de la version précédente.

## Ce qui a été envisagé et non fait

- Option E (un repère « Ta moyenne sur cette cible » sous le groupement) : proposée, non retenue pour cette version ; une moyenne sur peu de séries trompe.
- Option H (garder l'image filmée de la cible) : à décider après l'essai au stand, la qualité de l'image à 25 m n'est pas connue.
- Option I (copie de secours des séries, hors de l'appli) : recommandée pour la version suivante.
