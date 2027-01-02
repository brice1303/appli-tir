# Trace des modifications : version 1.0 bêta 11

Écrite par `python3 essais/tracer_modifications.py`, qui compare l'appli livrée à celle de la version précédente, fichier par fichier. Le programme refuse d'écrire cette page si un fichier de l'appli a changé sans être expliqué ci-dessous, ou si un essai cité n'a pas réussi.

Origine : le 1er janvier 2027, le propriétaire du projet a envoyé deux photos de cibles tirées et demandé un essai réel de l'analyse d'une photo (« Elle a trouvé peu de trou »). L'essai a confirmé le défaut sur la première cible. Quatre pistes lui ont été proposées (J, K, L, M) ; il a validé K et L avant tout changement. Le 2 janvier 2027, il a ajouté une remarque d'ergonomie (« Mes courbes » n'est qu'en haut de l'écran d'une série) et validé l'option N, sans l'option Q.

## Ce qui a changé, et pourquoi

| N° | Demande | Modification | Fichiers | Prouvée par | Défauts remis exprès |
| --- | --- | --- | --- | --- | --- |
| M1 | Option K : l'appli dit clairement quand elle voit mal les trous, avec le conseil d'une feuille unie derrière la cible. | Quand les trous sont petits (6,9 mm au plus) et que rien de clair ne paraît derrière le carton, l'écran « Vérifie les impacts » affiche une alerte entre le compte et la photo : « Petits trous et rien de clair derrière : je les vois mal, il peut en manquer beaucoup. La prochaine fois, glisse une feuille claire et unie derrière la cible. » « Petits » : la taille indiquée par le tireur est petite et l'analyse ne la contredit pas, ou bien la taille des trous vus est petite. Sans taille indiquée ni taille vue, pas d'alerte. Elle ne s'affiche ni pour de gros trous sur fond sombre, ni pour de petits trous avec du clair derrière. | `app/js/ecran-photo.js` | F92 | 13 détectés sur 13 |
| M2 | Option L : analyser la photo en grande taille. | La photo est analysée avec 2600 points de grand côté au lieu de 1600. Une photo plus petite garde sa taille. Le banc d'essai des vraies photos prend la même valeur, et un essai vérifie que les deux réglages restent égaux. | `app/js/ecran-photo.js` | F93 | 2 détectés sur 2 |
| M3 | Option N (remarque du 2 janvier 2027) : « Mes courbes » aussi en bas de l'écran d'une série, en tenant compte des boutons existants. | Le même bouton « Mes courbes » est répété en bas de l'écran d'une série, juste au-dessus de « Nouvelle série », avec un style secondaire : « Nouvelle série » reste le bouton principal, « Supprimer cette série » reste en dernier. Le bouton du haut reste. Les deux ramènent à Progression, en haut, sur les courbes. | `app/js/app.js` | F94 | 8 détectés sur 8 |
| M4 | Livraison : numéro de version. | Version 1.0.0-beta.11 dans l'appli et dans le service hors ligne, pour que les téléphones reçoivent la nouvelle version. | `app/js/app.js`, `app/sw.js` | F01 | sans objet |

## Fichiers de l'appli changés depuis la version précédente

3 fichiers sur 34. Les autres sont identiques, octet pour octet, à ceux de la version précédente.

| Fichier | État | Lignes ajoutées | Lignes retirées | Modifications |
| --- | --- | --- | --- | --- |
| `app/js/app.js` | modifié | 5 | 1 | M3, M4 |
| `app/js/ecran-photo.js` | modifié | 39 | 6 | M1, M2 |
| `app/sw.js` | modifié | 1 | 1 | M4 |

Le code de vision (`app/js/vision/`) est inchangé : repérage, comptage et analyse d'une photo sont ceux de la version précédente.

## Ce qui a été envisagé et non fait

- Option J (glisser une feuille unie derrière la cible avant la photo) : c'est un geste du tireur, pas un changement de l'appli ; l'essai avec la même cible rephotographiée sur une feuille reste à faire.
- Option M (nouvelle détection des trous de la même teinte que l'impression) : proposée, non validée. Mesure faite en passant, sans changer l'appli : avec des seuils deux fois plus bas, l'analyse trouve 20 trous nets sur 30 au lieu de 17 sur la première cible, au prix de 3 à 6 marques hors de tout trou ; sur les deux autres cibles comptées, elle trouve 25 sur 25 et 35 sur 35.
- La limite de l'alerte (trous vus de 6,9 mm au plus, fond sombre) repose sur six photos de vraies cibles dont une seule est mal vue : elle reste à confirmer au stand.
- Une première idée a été essayée puis abandonnée : refaire le compte avec des seuils plus bas et alerter quand il grimpe. Sur la cible mal vue, l'écart valait +26 à +33 % hors du navigateur mais +13 à +19 % dans l'appli réelle, contre +10 % au plus sur les autres cibles : trop peu de marge pour s'y fier.
- Limites de l'alerte, trouvées par le testeur indépendant sur ses photos de synthèse (constats B11-2, S2-1, S2-2, S2-3, non levés) : sans taille indiquée, elle s'affiche sur 11 de ses 24 photos de petits trous sombres, et sur 19 avec la bonne taille ; l'analyse ne donne pas toujours de taille vue, même pour huit trous séparés ; le bord déchiré d'un petit trou peut le faire voir trop gros ; une petite taille indiquée à tort peut afficher l'alerte sur de gros trous. Quand l'alerte se tait, rien n'est prouvé. Sur les six photos de vraies cibles, elle s'affiche sur la seule cible mal vue.
- Option Q (au retour, rouvrir Progression à l'endroit de la liste où l'on était) : proposée, non retenue par le propriétaire. Progression se rouvre en haut, comme avant.
