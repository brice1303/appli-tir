# Contre-essai du testeur indépendant : Mouche 1.0 bêta 4 (1.0.0-beta.4)

Fait le 27/12/2026, avant la mise en ligne. Je n'ai pas vu le code s'écrire. Je constate, je ne corrige rien.

Version testée : le dossier `app/` du projet, servi par moi sur `http://127.0.0.1:8093/app/` (et sur `http://127.0.0.1:8094/appli-tir/` pour le passage de version). Les 28 fichiers testés sont identifiés par leurs empreintes dans `essais/contre-essai-1.0.0-beta.4/empreintes_app.txt` ; le plus récent a été modifié à 18 h 51 min 22 s (temps universel), mon premier contrôle a tourné après 18 h 57. Navigateur : Chromium 158 piloté par Playwright 1.63, écran de téléphone 390 × 844, tactile, en français. Mes scripts, mes sorties et 39 captures sont dans `essais/contre-essai-1.0.0-beta.4/`.

**Ce que ce rapport ne prouve pas.** Je n'ai testé ni iPhone, ni Safari, ni vraie caméra, ni vraie optique. Le tir « en direct » est vu avec un film de synthèse injecté à la place de la caméra. Les photos du lot D sont des **photos de synthèse** de ma fabrication : cible dessinée, trous faits de ronds nets, pas de carton réellement déchiré, pas d'ombre. La date du jour du lot C est celle d'une horloge pilotée. Le téléphone plein, le refus de la caméra et la navigation privée sont simulés. Les six photos de vraies cibles ne donnent que des chiffres : je ne connais pas leur vrai nombre de trous. Une simulation n'est pas un résultat de terrain.

## 1. Bilan chiffré

Compté par `bilan.py` sur mes 16 fichiers de résultats (`bilan_sortie.txt`).

| | Nombre |
| --- | --- |
| Contrôles faits | 389 |
| Réussis | 296 |
| En échec | 31 |
| Constats sans verdict (mesures, comportements à connaître) | 62 |
| Non faits | 3 (liste au chapitre 6) |

Les 31 échecs se ramènent à 15 défauts distincts : **0 bloquant, 2 importants, 13 mineurs** (chapitre 3). Deux des 13 mineurs ne sont pas nouveaux : m13 est connu depuis la bêta 3, et m12 tient à un comportement que la bêta 3 avait déjà. S'y ajoutent trois points de dossier à faire avant la mise en ligne (chapitre 4).

Par lot :

| Lot | Faits | Réussis | Échecs | Constats | Non faits |
| --- | --- | --- | --- | --- | --- |
| A. Matériel, armes | 49 | 35 | 5 | 9 | 0 |
| B. Matériel, munitions | 38 | 30 | 2 | 6 | 0 |
| C. Carnet de tir | 72 | 64 | 5 | 3 | 0 |
| D. Photo, mesure des trous et coups annoncés | 78 | 45 | 9 | 24 | 0 |
| E. Mise à jour bêta 3 → bêta 4 | 25 | 18 | 3 | 4 | 0 |
| F. Non-régression | 95 | 81 | 6 | 8 | 0 |
| G. Dossier à publier | 21 | 16 | 0 | 5 | 3 |
| H. Mots de l'interface | 11 | 7 | 1 | 3 | 0 |
| **Total** | **389** | **296** | **31** | **62** | **3** |

**Avis court.** Aucun défaut bloquant. Le passage de la bêta 3 à la bêta 4 ne perd rien : séries identiques champ par champ, arme devenue « Mon arme », pas de doublon, marche sans réseau. Les armes, les munitions et le carnet font ce qui est annoncé dans les cas simples. Je ne conseille pas de publier telle quelle : deux défauts importants trompent le tireur (I1 : avec deux armes, corriger « l'arme de cette série » réécrit la fiche de l'arme par défaut ; I2 : le carnet annonce une date « utile » qui ne l'est pas quand la plus ancienne séance va sortir des douze mois). Détail au chapitre 7.

Niveau de confiance. Élevé sur A, B, C, E (chemin principal) et F : comportements observés, rejoués deux fois ou plus avec le même résultat. Moyen sur D : mes photos de synthèse sont propres, un vrai carton ne l'est pas. Moyen sur les cas limites de E : Chromium seulement. Faible sur tout ce qui touche le téléphone réel.

Reprises de mes propres scripts. Plusieurs premiers passages ont échoué par ma faute, pas celle de l'appli : lecture d'une phrase du carnet (« compte » au singulier), ordre des fiches lu dans la base, empreinte d'image trop stricte (le navigateur redessine à 1 niveau près sur une vingtaine d'octets parmi 2,56 millions, mesuré), avertissement de console causé par mes lectures de pixels, erreur 503 de ma propre demande témoin, Entrée sur une liste déroulante (le navigateur n'envoie pas la fiche), motifs de recherche trop larges au lot G. Chaque contrôle est compté une fois, avec le résultat de la reprise.

## 2. Résultats par lot

### Lot A. Matériel, armes

Scripts : `lot_a_armes.py` (38 contrôles ; les deux derniers passages donnent le même résultat), `lot_a2_erreur_restante.py` (5), `lot_a3_deux_armes.py` (6).

| Contrôle | Résultat | Détail |
| --- | --- | --- |
| A01 Matériel sans arme | réussi | « Aucune arme. Ajoute la tienne pour avoir le réglage en clics et le score à ton calibre. » |
| A02 nom vide | réussi | « Donne un nom à cette arme, par exemple « Carabine du club ». », curseur ramené sur le champ |
| A03 distance refusée (9 saisies : vide, 0, lettres, 1001, négative, 0,5, 12,345, 1e2, espace) | réussi | « Indique une distance entre 1 et 1000 mètres. » |
| A04 distance acceptée : 25,5, 25.5, 1, 1000 | réussi | |
| A05, A06 première arme par défaut, la deuxième ne prend pas sa place | réussi × 2 | |
| A07, A11 réglage et score de la série suivante = mon recalcul | réussi × 2 | arme A (1/4 de minute d'angle, 25 m, 5,6 mm) : 26 sur 30, dérive 16 clics à gauche, hausse 20 clics en bas ; arme B (0,1 milliradian, 50 m, 9 mm) : 37 sur 40, 6 et 5 clics |
| A08 à A10 changer d'arme par défaut, gardé après rechargement | réussi × 3 | « « Pistolet B » est maintenant ton arme par défaut. » |
| A12, A14, A19, A29 une série déjà tirée garde son arme (changement, modification, suppression de la fiche) | réussi × 4 | |
| A13, A15 modifier une fiche | réussi × 2 | pas de doublon ; l'arme de l'appli ne suit que la fiche par défaut |
| A17, A18 supprimer en deux touchers | réussi × 2 | « Touche encore pour supprimer » ; « Annuler » garde l'arme |
| A20, A21 supprimer l'arme par défaut, puis la dernière | réussi × 2 | la plus ancienne des armes restantes prend la place |
| A22 à A26 feuille « Ton arme » du résultat | réussi × 5 | crée « Mon arme », par défaut ; la met à jour ensuite, sans doublon |
| A27, A28 corriger l'arme d'une série ancienne | réussi × 2 | ni la fiche ni l'arme par défaut ne changent |
| A30, A31 nom contenant du code de page | réussi × 2 | affiché comme du texte, rien ne s'exécute |
| A32 à A34 limite de 40 caractères, Échap, toucher hors de la feuille | réussi × 3 | |
| A36 console, requêtes hors de l'appli | réussi | rien |
| A41 fiche gardée une fois tout corrigé | réussi | |
| A40, A42, A43 un message d'erreur disparaît quand son champ est corrigé | **échec × 3** | défaut m2 |
| A44 messages d'erreur reliés à leur champ | **échec** | défaut m2 |
| A54 « Modifier l'arme de cette série » ne change que cette série | **échec** | défaut I1 |

Constats (9) : « 12,345 » est refusé avec un message qui ne parle pas des décimales (A03b) ; une saisie en cours est abandonnée sans un mot si l'on touche « Prendre comme arme par défaut » (A16) ; l'annonce de suppression ne dit pas quelle arme devient l'arme par défaut (A20b) ; deux armes peuvent porter le même nom (A35) ; l'accueil ne rappelle pas l'arme en cours (A50) ; l'écran photo non plus (A51) ; la série est comptée pour l'arme par défaut, quel que soit le carton (A52) ; la feuille « Ton arme » ne permet pas de choisir une autre fiche (A53) ; état de la liste après I1 (A55).

### Lot B. Matériel, munitions

Scripts : `lot_b_munitions.py` (33 contrôles, séries d'après une photo de synthèse), et cinq contrôles à la caméra (film injecté) dans `lot_f_camera.py` (B40 à B44).

| Contrôle | Résultat | Détail |
| --- | --- | --- |
| B01 à B04 état vide, saisies refusées (8 stocks, 4 seuils) | réussi × 4 | messages qui disent quoi faire |
| B05, B06 lot ajouté, choisi dans la fiche de l'arme | réussi × 2 | « Lot A (50 cartouches) » |
| B07 tir simulé | réussi | stock inchangé (50), pas de rubrique Munitions |
| B08, B08b photo : 10 impacts validés ; le résultat dit où corriger | réussi × 2 | 50 → 40 ; « 10 cartouches sorties du lot « Lot A ». Il en restait 40 après cette série. » ; « Un chiffre à corriger ? Onglet Matériel, puis le lot. » |
| B09 photo, 15 coups annoncés pour 10 impacts | réussi | 40 → 25 ; « 15 coups annoncés, 10 impacts retenus. » |
| B10 photo, 3 coups annoncés pour 10 impacts | réussi | 25 → 22 |
| B11 à B13 alerte de stock bas, seuil 20 | réussi × 3 | pas d'alerte à 21 ; à 20 : « Stock bas : il reste 20 cartouches du lot « Lot A ». » et étiquette dans la liste |
| B15 supprimer une série | réussi | « Le stock de munitions ne change pas. » ; il ne change pas |
| B16, B17 jamais sous zéro | réussi × 2 | stock 3, série de 10 : 0 ; puis reste à 0 ; « 0 cartouche » |
| B18, B19 sans seuil, seuil à 0 | réussi × 2 | |
| B20, B21 deux armes, deux lots ; trois « Valider » dans le même instant | réussi × 2 | seul le lot de l'arme par défaut baisse, une seule fois |
| B23 à B25 supprimer un lot utilisé | réussi × 3 | l'arme ne suit plus de stock ; l'ancienne série garde sa ligne |
| B26, B27, B28 désignation contenant du code, rechargement, console | réussi × 3 | |
| B40 série à la caméra (film injecté), 3 impacts | réussi | 50 → 47 |
| B41 série interrompue (caméra) puis gardée | réussi | 50 → 48, une série |
| B43 « Quitter sans garder » | réussi | rien gardé, stock 50 |
| B42, B44 « Garder et voir le résultat » touché deux fois | **échec × 2** | défaut m1 |

Constats (6) : « 12 000 » avec une espace est refusé alors que le message écrit « 100 000 » (B03b) ; une série plus ancienne affiche l'alerte du jour (B14) ; avec 3 cartouches en stock et 10 impacts, l'écran dit « 10 cartouches sorties » (B16b) ; à 0, rien d'autre que « Stock bas » (B17b) ; rien ne rappelle l'arme ni le lot avant de valider une photo (B22) ; supprimer le lot de l'arme par défaut ne le signale pas (B23b). À savoir aussi : une série à la caméra sort autant de cartouches que d'impacts comptés ; un coup hors du carton n'est pas compté, et l'écran de tir en direct n'a pas de champ « coups tirés ».

### Lot C. Carnet de tir

Script : `lot_c_carnet.py` (72 contrôles, lancé deux fois). Séances saisies par l'écran. Ce que l'écran dit est comparé à ma lecture de la règle, calculée à part par force brute (`regle_carnet.py`) : toutes les suites de séances possibles sont essayées, et le dernier jour valable est cherché jour après jour. Conventions que j'ai prises, que l'appli ne dit pas : deux mois après le 31 décembre, c'est le dernier jour de février ; une séance de douze mois pile ne compte plus.

| Cas (date du jour fixée par l'horloge) | Résultat |
| --- | --- |
| C01, C02 aucune séance, une séance | réussi × 2 |
| C03, C04 deux mois pile (15 janvier, 15 mars) ; un jour de moins (14 mars) | réussi × 2 : 2 comptent ; puis 1 compte et 1 « ne compte pas : moins de deux mois après la précédente » |
| C05 à C08 fins de mois et année bissextile (31 décembre puis 28, 27 ou 29 février) | réussi × 4 |
| C09, C10 départ un 29 février (puis 29 ou 28 avril) | réussi × 2 |
| C11 à C13 31 août puis 31 ou 30 octobre ; 31 juillet puis 30 septembre | réussi × 3 |
| C14 à C16, C34 trois, cinq, six, quatre séances : les trois plus récentes qui respectent l'écart sont retenues | réussi × 4 |
| C14b, C15b, C16b, C18b, C20b, C34b : le dernier jour annoncé, les 3 comptent encore ; le lendemain, plus toutes (6 cas × 2 jours). C21b au dernier jour annoncé | réussi × 13 |
| C17 deux séances le même jour | réussi : comptées pour une |
| C18 changement d'année | réussi : « jusqu'au 19 novembre 2026 » |
| C19, C20 douze mois pile, et la veille | réussi × 2 |
| C23 à C26, C35 séances de plus de douze mois, non contrôlées, mêlées, trop rapprochées | réussi × 5 |
| C27 deux séances qui comptent, dont une qui sortira des douze mois | réussi sur les chiffres ; voir C40 |
| C28 à C32 alerte à dix mois pile, la veille, fin de mois, douze mois pile | réussi × 5 |
| C33 plus de douze mois sans pratique | réussi sur les chiffres ; voir C42 |
| C50 à C55, C57 à C59 liste, modifier, décocher, supprimer en deux touchers, date future ou vide refusée, code de page, rechargement, console | réussi × 9 |
| C60 à C62 dernière pratique = carnet + séries réelles ; un tir simulé ne compte pas ; alerte dix mois après | réussi × 3 |
| C64, C65 à 0 h 30 heure de Paris, le jour est celui du téléphone | réussi × 2 |
| C70 à C73 pas un document officiel ; rappel de la règle ; source et date de lecture ; « Ton club et la préfecture font foi. » | réussi × 4 |
| C21, C21b, C22 séance un 29 février | **échec × 3** : défaut m4 |
| C40 la date « La prochaine comptera à partir du » mène à une séance de plus qui compte | **échec** : défaut I2 |
| C42 plus de douze mois sans pratique | **échec** : défaut m5 |

Constats (3) : la date « à partir du » est souvent déjà passée, par exemple « La prochaine comptera à partir du 15 mars 2026 » lue le 1er avril (C41, 8 cas sur 35) ; une séance du 31 décembre 1899 est acceptée (C56) ; une photo analysée aujourd'hui compte comme pratique d'aujourd'hui, même si la cible a été tirée avant (C63).

### Lot D. Photo, mesure des trous et coups annoncés (photos de synthèse)

Photos : `fabriquer_photos.py`, 66 photos, 684 trous, 848 balles, cible C50, trous de 5,6 et 9 mm, sur le noir et sur le clair, vues de face (54), de biais à 12° et 7° (8), et au cadrage d'un téléphone de 12 millions de points (4). Vérité dans `verite_photos.json`. Relevé dans le navigateur : `lot_d_mesure.py`. Comparaison hors navigateur : `lot_d_bilan.py`. Gestes : `lot_d_gestes.py`. Deux conditions : taille des trous sur « Je ne sais pas » (premier lancement), puis taille indiquée.

Généralités mesurées : 66 photos acceptées sur 66, toutes redressées, analyse en 0,4 à 1,1 s. 1518 impacts proposés sur les deux conditions, **aucun hors d'un trou** (D01). Trous ronds seuls : 408 sur 408 avec un seul impact, à 0,13 mm de la vérité en moyenne, 0,56 mm au plus (D02).

Trous seuls comptés pour deux (faux doublés) :

| Forme du trou seul | Trous | « Je ne sais pas » | Taille indiquée |
| --- | --- | --- | --- |
| rond | 408 | 0 | 0 |
| ovale de 10 % | 28 | 0 | 0 |
| ovale de 20 % | 16 | 0 | 0 |
| ovale de 30 % | 16 | 0 | 2 |
| agrandi de 15 % | 20 | 0 | 0 |
| agrandi de 30 % | 8 | 0 | 4 |
| déchiré, courte déchirure | 20 | 0 | 0 |
| déchiré, longue déchirure | 8 | 0 | 0 |

Les 6 faux doublés sont tous sur des trous de 5,6 mm avec la taille « .22 LR » indiquée, et tous marqués « à vérifier ». Aucun trou seul manqué.

Doublés comptés pour deux :

| Décalage (en part du calibre) | Doublés | « Je ne sais pas » | Taille indiquée | Écart des deux impacts aux vraies balles |
| --- | --- | --- | --- | --- |
| 10 % | 32 | 0 | 0 | |
| 20 % | 38 | 0 | 0 | |
| 30 % | 32 | 9 (28 %) | 15 (47 %) | 0,7 mm en moyenne ; 1,0 et 2,5 mm au plus |
| 50 % | 30 | 30 | 30 | 0,4 à 0,5 mm en moyenne ; 0,9 mm au plus |
| 80 % | 24 | 24 | 24 | 0,4 à 0,5 mm en moyenne ; 1,3 mm au plus |

Les doublés « nettement décalés » (50 % et 80 %) sont tous comptés pour deux, en 5,6 et en 9 mm, sur le noir et sur le clair, de face, de biais et au cadrage téléphone (D04). Tous sont marqués « à vérifier » (D05b). À 30 %, c'est une fois sur trois à une fois sur deux, et surtout quand le trou touche un trait d'anneau (13 sur 19 contre 2 sur 13, taille indiquée) : le trait allonge le trou mesuré.

Un seul doublé parmi neuf trous seuls, un coup de plus annoncé (24 photos, même résultat dans les deux conditions) :

| Décalage | Cible « propre » (9 ronds) | Cible « avec leurres » (ovale 10 %, agrandi 15 %, déchiré) |
| --- | --- | --- |
| 10 % | bon trou désigné : 2 sur 4 | 0 sur 4 |
| 20 % | 4 sur 4 | 4 sur 4 |
| 30 % | 4 sur 4 (2 déjà comptés pour deux) | 4 sur 4 (1 déjà compté pour deux) |

| Autres contrôles | Résultat | Détail |
| --- | --- | --- |
| D07 amas de trois trous, taille indiquée | réussi | 3 sur 3, quatre amas ; écart au plus 3,7 mm (9 mm, en triangle) |
| D07 amas de trois, « Je ne sais pas » | constat | 2 sur 3 ; l'amas est en tête des trous désignés si l'on annonce un coup de plus |
| D08 trois doublés à 50 % sur la même cible | réussi × 2 | 6 sur 6, 13 impacts pour 13 balles |
| D09, D39 trois doublés à 20 %, trois coups de plus annoncés | réussi × 4 | les trois trous désignés tour à tour sont les trois doublés ; impacts à 0,2 mm au plus ; « Le compte y est : 13 coups, 13 impacts. » |
| D20 à D22 champ « Coups tirés » : étiquette, compte juste, coups en moins | réussi × 3 | « Tu annonces 8 coups, je compte 10 impacts : 2 de trop. Retire les ronds qui ne sont pas des trous. » |
| D23 à D26 un coup de plus : message, cercle vert sur le vrai doublé (0,04 mm), doublé ajouté, « Annuler » le défait | réussi × 4 | mêmes impacts qu'avant, au même endroit |
| D29, D30 trois chiffres au plus ; le message suit les retouches | réussi × 2 | |
| D31 à D36 quart de tour et « Annuler » (seul, trois de suite, mêlé à un doublé, rond retiré) | réussi × 6 | retour exact au départ ; image identique à 1 niveau près sur 1 octet |
| D38 série validée avec le doublé | réussi | 11 impacts, 164 mm, 94 sur 110, comme mon recalcul ; « 11 coups annoncés, 11 impacts retenus. » |
| D42 cercle vert en vue large | réussi | |
| D43, D45 alerte de taille : trous de 9 mm, taille 5,6 indiquée ; pas d'alerte si la taille est juste | réussi × 2 | « Les trous de cette photo font environ 10 mm, pas 5,6 mm. Vérifie la taille des trous, juste en dessous : le compte en dépend. » |
| D37, D47, D00, D00b console, requêtes, photos acceptées | réussi × 4 | |
| D03 trous agrandis jamais comptés pour deux (taille indiquée) | **échec** | défaut m8 |
| D05 position des deux impacts à moins de 0,3 calibre (taille indiquée) | **échec** | 1 cas sur 69 : 2,5 mm pour 5,6 mm. Défaut m10 |
| D06 doublé désigné en premier (4 contrôles) | **échec × 4** | tous à 10 % de décalage. Défaut m7 |
| D41 cercle vert visible, ou invitation à ouvrir la vue large | **échec** | défaut m6 |
| D44 trous de 5,6 mm, taille 9 mm indiquée : l'écran le signale | **échec** | défaut m9 |
| D46 le message cite la taille choisie | **échec** | défaut m9 |

Constats à connaître :

1. L'appli mesure mes trous un peu trop grands : 6,3 à 6,9 mm pour 5,6 (6,5 en moyenne), 9,7 à 10,5 mm pour 9 (10,0 en moyenne). Mes photos ont un léger flou.
2. Dix trous ronds, aucun doublé, onze coups annoncés : un trou rond est entouré comme « doublé probable » dans 2 cas sur 8 ; sinon « Aucun trou ne me paraît assez grand pour deux balles : touche l'endroit du trou oublié. Il est peut-être hors du carton. » (D40).
3. Dans la liste des doublés probables, on trouve 14 à 17 trous ronds seuls sur 408, 12 trous agrandis de 15 % sur 20, 8 ovales de 10 % sur 28.
4. Photos de biais : mêmes comptes que de face, sauf un doublé à 30 %. Les positions tournent de 2,1° à 2,3° : 8 mm à 200 mm du centre. L'appli le dit (« le haut de l'image est pris pour le haut de la cible »). Rotation retirée, l'écart est de 0,27 mm en moyenne.
5. Cadrage téléphone (3024 × 4032 ramenée à 1600) : mêmes comptes que de face.
6. Cible de 5,6 mm à cinq doublés analysée avec « 9 mm » : 12 impacts au lieu de 13, sans alerte (D48).
7. Saisies « abc », « 0 », « −3 », « 1,5 » dans « Coups tirés » : ignorées sans message (D28).
8. Après un doublé ajouté, le résumé invite à « indiquer la taille des trous » ; or changer la taille « efface tes retouches », donc le doublé.

Photos de vraies cibles (privées : chiffres seulement, aucune image, `lot_d_reelles.py`). Je ne juge pas la justesse.

| Photo | « Je ne sais pas » | Taille notée dans le dossier privé | Doublés probables en réserve | Un coup de plus annoncé |
| --- | --- | --- | --- | --- |
| IMG_4235 | 1 impact, 1 à vérifier | 1, 1 à vérifier | 1 | bouton proposé, cercle hors de la vue |
| IMG_4325 | refusée : « Le rond noir n'est pas en entier sur la photo… » | | | |
| IMG_4331 | 49, dont 30 à vérifier | 39, dont 21 | 10 | cercle visible |
| IMG_4425 | 39, dont 28 | 39, dont 28 | 10 | cercle visible |
| IMG_4434 | 44, dont 23 | 54, dont 35 | 6 | bouton proposé, cercle hors de la vue |
| IMG_4451 | 24, dont 9 | 32, dont 24 | 7 | cercle visible |

Aucune alerte de taille, aucune erreur de console, 0,6 à 0,7 s par photo. Par rapport à mon passage sur la bêta 3, sur les quatre cartons les plus chargés et en « Je ne sais pas » : 49, 38, 44, 21 alors ; 49, 39, 44, 24 maintenant.

### Lot E. Mise à jour bêta 3 → bêta 4

Script : `lot_e_passage.py`, lancé deux fois en entier. La bêta 3 vient du dépôt (`git archive HEAD app`, lecture seule). Les deux versions sont servies l'une après l'autre à la même adresse par `serveur.py`, avec les en-têtes du site réel. Profil de navigateur gardé sur disque, navigateur fermé entre deux ouvertures.

| Contrôle | Résultat | Détail |
| --- | --- | --- |
| E01, E02 bêta 3 : une série simulée, une série d'après photo de synthèse, une arme ; résultats = mon recalcul | réussi × 2 | 26 fichiers gardés, base en version 1 |
| E03 première ouverture après la mise en ligne | constat | l'écran montre encore la bêta 3 ; 2,7 s plus tard la bêta 4 est rangée ; la page ouverte ne change pas seule ; la base reste en version 1 |
| E04 deuxième ouverture | réussi | « Mouche · version 1.0 bêta 4 », 28 fichiers, base en version 2 |
| E05, E07 séries, impacts, séances : identiques champ par champ | réussi × 2 | 2 séries, 13 impacts, aucun écart, y compris après les avoir rouvertes |
| E06 affichage identique : impacts, groupement, score, centre, réglage, arme | réussi | 27 sur 30 et 84 sur 100, mêmes clics |
| E08 l'arme est devenue « Mon arme », par défaut | réussi | 1/4 de minute d'angle, 25 m, 9 mm |
| E09 trois réouvertures de plus | réussi | toujours une seule fiche |
| E10 nouvelle série, puis correction de son arme | réussi | fiche mise à jour, pas de doublon |
| E11 console pendant le passage | réussi | rien |
| E12 sans réseau après le passage | réussi | fichier témoin hors cache : 503 ; séries, matériel, photo et tir simulé marchent |
| E20 à E22 téléphone sans arme indiquée | réussi × 3 | aucune fiche créée ; l'indiquer ensuite crée une seule « Mon arme » |
| E30, E31 deux onglets ouverts pendant le passage | réussi × 2 | l'onglet rechargé passe en bêta 4 et met la base à niveau sans rester bloqué |
| E34, E42 les séries d'avant sont intactes dans tous les cas | réussi × 2 | |
| E32, E35, E40 l'onglet resté en bêta 3, la bêta 3 revenue : ce qu'on voit | constat × 3 | 0 série affichée, écran « Choisis ta cible » ou avertissement de navigation privée ; console vide |
| E33 série tirée dans l'onglet resté en bêta 3 | **échec** | perdue. Défaut m12 |
| E41, E43 la bêta 3 rouverte sur la base mise à niveau | **échec × 2** | écran de premier lancement, 0 série affichée, série tirée perdue. Défaut m12 |

**L'utilisateur risque-t-il de perdre des données ?** Ses données d'avant : non, dans aucun des cas rejoués. Une série tirée dans une ancienne version restée ouverte, ou revenue, après la mise à niveau de la base : oui, elle n'est gardée qu'en mémoire et disparaît à la fermeture. L'ancienne version affiche alors « Ici, tes séries ne seront pas gardées après la fermeture. Pour les garder, ouvre l'appli dans Safari ou Chrome, hors navigation privée. » : l'avertissement est là, la raison donnée est fausse.

### Lot F. Non-régression

Scripts : `lot_f_parcours.py` (57 contrôles, lancé deux fois), `lot_f_camera.py` (10 contrôles F, film de `fabriquer_film.py`, lancé deux fois), `lot_f_affichage.py` (28).

| Contrôle | Résultat | Détail |
| --- | --- | --- |
| F01, F02 premier lancement, accueil | réussi × 2 | six cibles, trois boutons, aucune question avant de tirer |
| F03 à F06 essai sans caméra, annuler, résultat = mon recalcul | réussi × 4 | prêt en 1,7 s ; écart au plus 1,19 mm de la vérité du simulateur ; 67 mm (66,7), 44 sur 50 ; bandeau « Tir simulé » |
| F07 à F09 retour arrière, Progression, suppression avec confirmation | réussi × 3 | |
| F10 à F12 série interrompue (gardée à l'identique, effacée), quitter | réussi × 3 | |
| F13 les six cibles, deux tirs, résultat = mon recalcul | réussi × 6 | |
| F14 à F16 onglets, Minuteur « pas encore construit », adresses inconnues | réussi × 3 | |
| F17 à F24 photo : proposition, retrait, ajout, vue large, taille des trous, validation, photo gardée, autre photo | réussi × 8 | 10 sur 10 ; 147 mm (147,4), 88 sur 100 |
| F25 photo témoin de face | réussi | 8 sur 8 |
| F26 refus : texte, fichier vide, noir plein cadre, rond coupé, vue de côté à 25° et 35°, floue, minuscule | réussi × 8 | chaque message dit quoi faire |
| F26 gros plan avec anneaux visibles (98 et 180 mm de côté) | **échec × 2** | accepté. Défaut m13, déjà connu |
| F27 console sur le parcours | réussi | rien |
| F30 à F33, F35 sans stockage (navigation privée simulée) | réussi × 5 | l'accueil prévient ; séries, arme, lot, séance et stock marchent en mémoire |
| F36 base plus récente que l'appli | **échec** | écran de premier lancement, sans explication. Défaut m12 |
| F37 téléphone plein en gardant une série (simulé) | réussi | « La série n'a pas pu être gardée… Tes impacts sont toujours là. Libère un peu de place… » |
| F38 à F40 téléphone plein en enregistrant une arme, un lot, une séance (simulé) | **échec × 3** | aucun message. Défaut m3 |
| F50 à F53 sans réseau | réussi × 4 | 28 entrées gardées pour 27 fichiers ; tir simulé, matériel, photo avec doublé, rechargement |
| F60 à F65 caméra (film injecté) | réussi × 6 | prête en 2,4 s, 1 rapprochement ; 3 impacts sur 3, à 1,0 mm au plus ; 77 mm (77,1), 27 sur 30, clics = mon recalcul ; pas de bandeau « simulé » |
| F66 série interrompue à la caméra | réussi | proposée à l'accueil |
| F67 à F69 pas de caméra, caméra refusée (simulé), caméra qui ne démarre pas | réussi × 3 | trois messages distincts, trois boutons |
| F70 à F81 clavier seul | réussi × 12 | cible, tir, « Ton arme », arme, lot, séance, suppression en deux Entrée, Échap rend le curseur à la ligne, contour de 3 px, coups annoncés, doublé, quart de tour, valider |
| F90 320 × 568 et 390 × 844, texte à 100 % et 200 % (20 écrans et feuilles chaque fois) | réussi × 4 | rien ne déborde, rien n'est coupé, tout bouton de feuille s'atteint, rien sous la barre d'onglets |
| F91 hauteur des boutons, champs, lignes | réussi × 2 | 44 px ou plus |
| F92 trois messages de l'écran photo affichés ensemble | réussi × 4 | |

Constats (8) : PNG coupé et gros plan de 60 mm refusés avec un message général ou « floue » (F26b) ; sans stockage, tout est perdu au rechargement, comme annoncé (F34) ; au clavier, « Touche encore pour supprimer » parle du doigt (F75b) ; au clavier on ne peut toujours pas ajouter un impact libre sur la photo (F80b, déjà relevé) ; un nom de 40 lettres sans espace ne fait rien déborder (F93 × 4).

### Lot G. Dossier à publier (tout le projet sauf `replica/`)

Scripts : `lot_g_dossier.py`, `lot_g_complements.py`. Les mots cherchés sont tenus dans un fichier hors du projet, pour ne pas les écrire dans un fichier public.

| Contrôle | Résultat | Détail |
| --- | --- | --- |
| G01 nom d'une autre appli de tir | réussi | 291 fichiers de texte lus (ce rapport compris), aucune occurrence |
| G02 modèle ou marque d'arme réelle | réussi | 58 motifs, aucune occurrence. Seuls des calibres sont cités |
| G04 aucun fichier privé recopié | réussi | 82 fichiers privés comparés à 758 publics par empreinte. Deux fichiers de l'appli sont identiques à leur source par construction : le catalogue des cibles et les couleurs de la charte |
| G05, G06 aucune photo hors du dossier privé ; `.gitignore` | réussi × 2 | |
| G07, G08 même version partout ; aucune mention oubliée d'une bêta précédente | réussi × 2 | `package.json`, `app.js`, `sw.js`, README : 1.0.0-beta.4 |
| G10, G11 liste de `app/sw.js` complète ; aucune adresse extérieure dans l'appli | réussi × 2 | 28 entrées pour 27 fichiers |
| G20 `npm test` | réussi | 117 tests sur 117, 143 s |
| G21 D39 : correction réelle | réussi | 0 faux doublé sur 56 trous déchirés et 88 ovales de 10 à 20 % ; réserve : défaut m8 |
| G22 D40 : correction réelle pour le cas décrit | réussi | trous de 9 mm, taille 5,6 : alerte. Le cas inverse n'est pas signalé (défaut m9) |
| G23 D41 : correction réelle | réussi | quart de tour annulé (D32, D33, D35) ; invitation à indiquer la taille lue à l'écran |
| G24 D42 : correction réelle | réussi | 15 contrôles sur 15 ; réserve : défaut m4 |
| G25 D43 : correction réelle | réussi | arme, lot, séance : deux touchers |
| G26 D44 : correction réelle | réussi | sur une copie hors du projet : un nom déclaré deux fois fait échouer le test ; un module retiré de la liste aussi |

Constats (5) : l'adresse publique de l'appli contient l'identifiant du compte, qui reprend un prénom (G03) ; `docs/preuve-de-test-1.0.0-beta.4.md` n'existe pas encore (G09) ; `index.html` porte une balise `claude:search` qui n'est pas une balise courante du web, à confirmer (G12) ; le test de la liste de `sw.js` ne regarde que `js/` : une feuille de style retirée de la liste ne le fait pas échouer (G26b) ; écarts du README (G27, chapitre 4).

### Lot H. Mots de l'interface (nouveaux écrans)

Script : `lot_h_mots.py`. 21 écrans et feuilles relevés, 140 textes différents, gardés dans `lot_h_textes.json`.

| Contrôle | Résultat | Détail |
| --- | --- | --- |
| H01 chaque champ a son étiquette | réussi | 54 champs |
| H02 chaque bouton a un nom | réussi | 138 boutons et liens |
| H03 chaque feuille est une boîte de dialogue titrée | réussi | 11 feuilles |
| H04 page en français | réussi | |
| H05 tutoiement partout | réussi | aucun « vous » |
| H06 aucun texte cassé | réussi | |
| H07 aucun mot d'informatique ou d'anglais | réussi | |
| H09 accord du nombre | **échec** | « Tu annonces 1 coups, je compte 0 impact ». Défaut m11 |

Constats (3) : une seule phrase de plus de 22 mots, la citation de la règle (42 mots) ; le premier du mois s'écrit « 1 décembre 2026 » et non « 1er » ; mots du métier gardés : « minute d'angle », « milliradian », « calibre », « lot », « doublé », et un mot d'administration, « Désignation ».

Ce qui me paraît compliqué ou de trop pour un tireur au stand, une main prise :

1. Changer d'arme avant de tirer demande quatre touchers (onglet Matériel, la ligne, « Prendre comme arme par défaut », onglet Tir), et rien sur l'accueil ne dit quelle arme est en cours.
2. Le Matériel est une seule longue page : 1618 px de haut pour 2 armes, 2 lots et 3 séances sur un écran de 844 px. Le carnet est tout en bas.
3. Sur l'écran photo, le champ « Coups tirés » est sous la photo et sous trois boutons. Mesuré sur ma capture à 390 × 844 : 573 px séparent le bas de la photo du bas du bouton « Ajouter le doublé le plus probable ». Le cercle vert et ce bouton ne tiennent ensemble à l'écran que si le trou est dans le bas de la photo, et jamais à 320 × 568 : il faut monter pour voir, descendre pour toucher. Taper un nombre demande le clavier ; deux boutons « plus » et « moins » iraient d'une main.
4. La fiche d'une arme : cinq champs et jusqu'à quatre boutons.
5. La règle du carnet : douze lignes de petit texte, dont une référence de 42 mots.
6. « Désignation » : « Nom du lot » serait plus simple.

## 3. Défauts

### Bloquant

Aucun.

### Important

**I1. Avec deux armes, « Modifier l'arme de cette série » réécrit la fiche de l'arme par défaut.**
- Reproduire : Matériel > deux lots (« Lot 9 », 9 mm, 100 ; « Lot 22 », .22, 100) > deux armes : « Pistolet 9 » (1/4 de minute d'angle, 25 m, 9 mm, Lot 9), puis « Carabine 22 » (1/8, 50 m, .22, Lot 22). Accueil > « Analyser une photo » > `doubles_5.6_noir_1.png` (cible tirée en 5,6 mm) > Valider. Sur le résultat : « Modifier l'arme de cette série » > 1/8 de minute d'angle, 50 m, .22 LR > Enregistrer.
- Vu : la fiche « Pistolet 9 » vaut maintenant 1/8 de minute d'angle, 50 m, .22 LR, reste par défaut et reste liée au « Lot 9 ». La série reste au nom de « Pistolet 9 ». 12 cartouches sont sorties du Lot 9 (88), aucune du Lot 22 (100).
- Attendu : le bouton dit « de cette série » : seule la série change. Ou bien la feuille propose de choisir l'autre fiche.
- Autour de ce défaut : ni l'accueil ni l'écran photo ne disent quelle arme servira (A50, A51) ; la taille des trous est préremplie à 9 mm, sans alerte, sur un carton de 5,6 mm (défaut m9).
- Preuve : `lot_a3_deux_armes.py`, `lot_a3_sortie.txt`, `A_fiche_arme_par_defaut_ecrasee.png`.
- Portée : dès que le tireur a deux armes, ce que la bêta 4 permet. Avec une seule arme, tout est juste (A25 à A28).

**I2. Le carnet annonce une date « à partir du » qui ne mène pas à trois séances.**
- Reproduire : date du jour 27/12/2026 ; séances contrôlées le 10/01/2026 et le 20/11/2026.
- Vu : « 2 séances contrôlées comptent sur 3. La prochaine comptera à partir du 20 janvier 2027. »
- Or le 20/01/2027, la séance du 10/01/2026 a plus de douze mois. Avec une séance ce jour-là, 2 comptent, pas 3 (mon calcul, `regle_carnet.py`).
- Attendu : dire que la séance du 10 janvier sort des douze mois le 10 janvier 2027, donc qu'il en faudra deux de plus.
- Preuve : `lot_c_carnet.py` (C27, C40), `lot_c_sortie.txt`.
- Portée : chaque fois que la plus ancienne séance comptée a plus de dix mois. C'est le moment où le tireur regarde son carnet.

### Mineur

**m1. Série interrompue : deux touchers rapprochés sur « Garder et voir le résultat » sortent les cartouches deux fois.** Arme avec un lot de 50 ; tir à la caméra (film injecté), 2 impacts ; page rechargée ; deux touchers. Vu : une seule série, mais stock 46 au lieu de 48, et « Il en restait 46 ». Mesuré : à 24 et 39 ms d'écart, double sortie ; à 79 ms et plus, une seule. Sur un téléphone lent, la fenêtre est sans doute plus large : non mesuré. « Terminer » et « Valider » sont protégés (B21). Preuve : `lot_f_camera.py` (B42, B44).

**m2. Dans les fiches du Matériel, un message d'erreur reste affiché une fois le champ corrigé.** Ajouter une arme > nom vide > Enregistrer ; taper un nom, distance 0 > Enregistrer. Vu : « Donne un nom à cette arme… » reste sous un nom rempli, à côté du message de la distance. Trois messages à la fois dans la fiche d'un lot. De plus ces messages ne sont pas reliés à leur champ pour un lecteur d'écran, alors que la feuille « Ton arme » le fait. Preuve : `lot_a2_erreur_restante.py`, `A_erreur_restante_arme.png`.

**m3. Si l'écriture échoue, la fiche d'une arme, d'un lot ou d'une séance reste ouverte sans un mot.** Simulé en faisant refuser l'écriture (téléphone plein). Vu : aucun message, une exception dans la console. Attendu : un message comme celui d'une série (F37). Preuve : `lot_f_parcours.py` (F38 à F40).

**m4. Séance un 29 février : la date limite annoncée est fausse d'un jour.** Séances contrôlées les 29/02/2024, 02/05/2024, 05/07/2024. Vu le 28/02/2025 : « Elles restent dans les douze mois jusqu'au 27 février 2025. », alors que l'écran les compte encore ce jour-là. Le 1er mars, 2 comptent. Preuve : C21, C21b, C22, `C_carnet_29_fevrier_vu_le_28.png`.

**m5. Plus de douze mois sans pratique : l'écran parle d'une échéance passée comme si elle était à venir.** Séance du 01/10/2025, vue le 27/12/2026 : « Attention : sans pratique d'ici le 1 octobre 2026, cela fera douze mois. » Attendu : dire que les douze mois sont dépassés. Preuve : C33, C42, `C_carnet_plus_de_douze_mois.png`.

**m6. « Le trou entouré en vert » n'est pas à l'écran quand le trou est hors du rond noir.** Photo `un_double_20_5.6_clair_propre.png`, taper 11 dans « Coups tirés ». Vu : le message parle du trou entouré en vert, aucun cercle dans la vue de près (±115 mm) ; « Ajouter le doublé le plus probable » pose un impact qu'on ne voit pas. En vue large, le cercle est bien placé (D42). Vu aussi sur 2 des 5 photos réelles acceptées. Preuve : D41, `D_cercle_hors_de_la_vue.png`.

**m7. Deux balles presque dans le même trou (10 % de décalage) : le trou désigné n'est le bon que 2 fois sur 8.** Jamais sur une cible qui a aussi un trou agrandi de 15 %. À 20 % et 30 % : 16 sur 16. C'est une limite de la mesure plus qu'une erreur : un trou agrandi de 15 % est plus grand qu'un doublé à 10 %. L'écran dit « peut-être », mais rien ne dit que le choix est peu sûr. Preuve : D06, `lot_d_sortie_bilan.txt`.

**m8. Un trou rond agrandi de 30 % est compté pour deux quand la taille « .22 LR » est indiquée.** `seuls_5.6_noir.png` et `seuls_5.6_clair.png`, taille des trous « .22 LR (5,6 mm) » : 16 et 15 impacts pour 14 trous. 4 trous agrandis sur 8, 2 ovales de 30 % sur 16, tous marqués « à vérifier ». Avec « Je ne sais pas » : aucun. À 15 % : aucun. Preuve : D03.

**m9. L'alerte de taille ne marche que dans un sens, et cite un autre chiffre que celui choisi.** Trous de 5,6 mm, taille « 9 mm » : pas d'alerte (l'appli mesure environ 6,5 mm, à moins de 40 % de 9). Trous de 9 mm, taille 5,6 : alerte. Et pour le choix « 6,5 mm », le message dit « pas 6,7 mm » ; pour « .45 », « pas 11,5 mm ». Preuve : D44, D46, `lot_d_table_tailles.json`.

**m10. Un doublé à 30 % posé à 2,5 mm des vraies balles** (0,45 calibre), 1 cas sur 69, photo de biais, trou sur un trait d'anneau. Preuve : D05.

**m11. « Tu annonces 1 coups ».** Retirer tous les ronds, taper 1. Vu : « Tu annonces 1 coups, je compte 0 impact : il en manque 1. Le trou entouré en vert… ». Preuve : H09.

**m12. Une version plus ancienne que la base se présente comme un premier lancement.** Trois cas rejoués : l'onglet resté en bêta 3 (E33), la bêta 3 revenue une fois (E41, E43), et la bêta 4 elle-même devant une base plus récente (F36). Écran « Choisis ta cible », aucune série, puis l'avertissement de navigation privée. Les messages prévus (« L'appli est ouverte dans un autre onglet avec une version plus ancienne… ») ne sortent jamais. Les données d'avant sont intactes.

**m13. Gros plan avec anneaux visibles accepté comme une cible entière** (déjà connu : défaut m3 du rapport bêta 3). `refus_gros_plan_98mm.png` et `refus_gros_plan_180mm.png` : acceptées, « non redressée », 0 impact. La bêta 3 fait pareil sur les mêmes photos : ce n'est pas une régression. Preuve : F26, `F_gros_plan_accepte_98mm.png`.

## 4. Écarts avec CLAUDE.md, le README et le journal

À faire avant la mise en ligne :

1. **`docs/preuve-de-test-1.0.0-beta.4.md` n'existe pas**, et le README y renvoie. Annoncé comme à écrire après mon passage, comme la mise à jour de `docs/plan_action_correctives.md`.
2. **L'appli a changé après les essais de l'équipe.** Le rapport de l'équipe (`essais/rapport-1.0.0-beta.4.json`, 40 sur 40) est daté de 18 h 50 min 07 s ; l'essai de passage, de 18 h 41. Or `app/js/ecran-materiel.js` et `app/js/icones.js` ont été modifiés à 18 h 51, et `essais/navigateur/test_appli.py` à 18 h 55. La règle 2 de CLAUDE.md demande de tout relancer après toute modification. Mon contre-essai, lui, porte sur l'appli finale.
3. `.github/workflows/pages.yml` (README) et `.claude/agents/` (CLAUDE.md) sont absents de ce dossier de travail. Ils sont dans le dépôt.

Écarts de fond :

4. README : « un carnet de tir qui… donne les dates utiles ». Vrai dans 33 cas sur 35 ; voir I2 et m4.
5. README : « des lots de munitions dont le stock baisse à chaque série gardée ». Pas pour un tir simulé. L'appli le dit bien, le README non.
6. README : « l'appli entoure le trou le plus grand ». Vrai, mais le cercle n'est pas toujours à l'écran (m6).
7. CLAUDE.md : « messages d'erreur qui disent quoi faire ». Trois silences : échec d'écriture d'une fiche (m3), saisie invalide dans « Coups tirés », ancienne version devant une base récente (m12).
8. Journal, D40 « corrigé » : vrai pour le cas décrit, pas pour le cas inverse (m9).
9. Journal, D44 : le test voit bien un nom déclaré deux fois et un module oublié ; il ne voit pas une feuille de style ou une image oubliée dans la liste.
10. README : « Caméra arrière en direct ». Vu seulement avec un film injecté.

## 5. À ajouter à la liste d'essais terrain (téléphone réel)

1. Fiches du Matériel avec le clavier de l'iPhone ouvert : « Enregistrer » reste-t-il atteignable ? Le choix de la date s'ouvre-t-il ? Le clavier de chiffres sort-il pour le stock et les coups tirés ?
2. Deux armes au stand : changer d'arme par défaut avant la série, puis lire « Calculé pour » sur le résultat (I1).
3. Vraie cible avec un nombre de coups connu, dont deux balles dans le même trou : le trou désigné est-il le bon (m7) ? Le cercle vert se voit-il au soleil ?
4. Vrais trous déchirés en .22 : comptés pour deux (m8) ?
5. Coups tirés à saisir d'une main, puis monter et descendre entre la photo et le bouton.
6. Série à la caméra avec un coup hors du carton : le stock est-il juste ?
7. Carnet : comparer à un vrai carnet tenu par le club, sur un cas réel.
8. Passage bêta 3 → bêta 4 sur le téléphone : deuxième ouverture, séries, « Mon arme ».
9. Mode avion après installation : Matériel et écran photo compris.
10. L'appli installée sur l'écran d'accueil et la même adresse ouverte dans Safari partagent-elles leurs données (cas des deux onglets, m12) ?

## 6. Ce que je n'ai pas couvert

Non faits (3) :

1. La suite d'essais de l'équipe (`essais/navigateur/test_appli.py`) : non lancée, elle écrit son rapport et ses captures hors de mon dossier.
2. `npm run banc` : non lancé, il écrit `essais/resultats-cibleur.md`.
3. Nom de famille et nom de club dans les fichiers publics : je ne les connais pas.

Hors de ma portée : iPhone, Safari, vraie caméra, vraie optique, écartement de deux doigts, clavier du téléphone. Non regardés : thème sombre, lecteur d'écran réel, écran couché (844 × 390), justesse sur les photos réelles, photos de synthèse floues ou mal éclairées avec doublés, cibles autres que la C50 pour la mesure des trous, calibres autres que 5,6 et 9 mm.

À vérifier (doutes que je n'ai pas reproduits) :

1. Sur un téléphone lent, le double toucher de m1 pourrait jouer avec des touchers plus espacés que 39 ms.
2. Un vrai doublé ne ressemble peut-être pas à deux ronds nets : le seuil de 30 % mesuré ici peut bouger sur du vrai carton.
3. Un fichier de l'ancienne version servi par erreur juste après la mise en ligne mènerait au cas m12 ; je ne l'ai pas provoqué, seulement simulé par un retour en arrière du site.
4. L'appli mesure mes trous 0,9 à 1 mm trop grands ; sur les photos réelles, c'est plutôt l'inverse pour deux cartons de 9 mm (6,9 et 8,7 mm mesurés). Je ne sais pas lequel des deux est la règle.

Ménage : mes deux serveurs (ports 8093 et 8094) sont arrêtés, par leur numéro de processus ; le serveur du port 8090 n'a pas été touché. Aucun fichier modifié hors de `essais/contre-essai-1.0.0-beta.4/` et de ce rapport. Aucune commande git qui écrit. Aucun site extérieur appelé. 39 captures PNG, aucune vidéo gardée, aucune image tirée des photos privées. Les photos de synthèse (297 Mo) et le film (221 Mo) sont hors du projet ; `fabriquer_photos.py`, `fabriquer_photos_refus.py` et `fabriquer_film.py` les refont.

## 7. Avis

**Cette version peut-elle être mise en ligne telle quelle ? Non. Aucun défaut n'est bloquant, mais deux trompent le tireur, et le dossier n'est pas complet.**

À corriger d'abord, dans cet ordre :

1. **I1** : que « Modifier l'arme de cette série » ne touche plus la fiche de l'arme par défaut quand il y a plusieurs armes. Et montrer l'arme en cours sur l'accueil ou sur l'écran photo.
2. **I2** : que le carnet ne promette pas une troisième séance « à partir du » quand la première sera sortie des douze mois. Avec **m4** et **m5**, qui sont dans les mêmes phrases.
3. **m1** : protéger « Garder et voir le résultat » comme « Terminer » l'est déjà.
4. Dossier : relancer la suite et l'essai de passage de l'équipe sur l'appli finale, écrire la preuve de la bêta 4, mettre à jour le plan d'actions.

Peut attendre, inscrit au plan d'actions : m2, m3, m6 à m13. Pour m12, une règle suffit d'ici là : après la mise en ligne de la bêta 4, ne jamais remettre la bêta 3 en ligne ; une correction se fait par une version suivante.

Ce qui marche et que j'ai vu : le passage de version sans aucune perte, les armes et le stock dans les cas simples, le carnet sur 33 cas de dates sur 35, les doublés nets tous comptés pour deux sans un seul impact inventé sur 1518, l'annulation du doublé et du quart de tour, le clavier seul, les petits écrans, le texte à 200 %, le hors-ligne, et toute la non-régression hors les défauts déjà connus.

La décision de publier revient au propriétaire du projet.


## 8. Second passage (27/12/2026, sur l'appli corrigée)

Demandé par la session principale après les corrections de l'équipe. Mêmes règles qu'au premier passage : je constate, je ne corrige rien. Les chapitres 1 à 7 sont laissés tels qu'ils étaient ; ce chapitre s'y ajoute. Mes nouveaux fichiers portent le préfixe `p2_` dans `essais/contre-essai-1.0.0-beta.4/`.

**Version testée.** Le dossier `app/` après la dernière retouche de l'équipe : 28 fichiers, empreintes au paragraphe 8.10 et dans `p2_empreintes_app.txt`. Huit fichiers ont changé depuis le premier passage. Six étaient en place à 20 h 17 min 32 s (temps universel de la machine), quand j'ai commencé. Deux ont été retouchés pendant mon passage : `app/js/vision/photo.js` (21 h 04 min 11 s) et `app/js/ecran-photo.js` (21 h 14 min 24 s). Je l'ai contrôlé moi-même, par les dates et par les empreintes : aucun autre fichier de `app/` n'a bougé. J'ai donc rejoué **tous** les lots après 21 h 14. Chaque chiffre de ce chapitre vient d'un contrôle lancé après 21 h 24, sur l'appli finale. Deux exceptions, nommées là où elles servent : l'état de 20 h 17 au paragraphe 8.3, et deux lancements du scénario de N1 au paragraphe 8.5. À la fin de mon passage (21 h 58), les empreintes de `app/` étaient toujours les mêmes.

Même banc qu'au premier passage : Chromium 158 piloté par Playwright 1.63, écran de téléphone 390 × 844, tactile, en français ; mes serveurs sur les ports 8093 et 8094 ; un profil de navigateur neuf à chaque script.

**Ce que ce second passage ne prouve pas.** Rien de plus que le premier. Ni iPhone, ni Safari, ni vraie caméra, ni vraie optique. Les photos du lot D sont des photos de synthèse. La date du jour du carnet est celle d'une horloge pilotée. Le téléphone plein, le refus de la caméra et la base « d'une version suivante » sont simulés. Une simulation n'est pas un résultat de terrain.

### 8.1 Bilan chiffré

Compté par `p2_bilan.py` sur mes 20 fichiers de résultats du second passage (`p2_bilan_sortie.txt`).

| | Second passage | Premier passage |
| --- | --- | --- |
| Contrôles faits | 464 | 389 |
| Réussis | 399 | 296 |
| En échec | 9 | 31 |
| Constats sans verdict | 56 | 62 |
| Non faits | 3 (paragraphe 8.8) | 3 |

Par lot :

| Lot | Faits | Réussis | Échecs | Constats | Non faits | Échecs au premier passage |
| --- | --- | --- | --- | --- | --- | --- |
| A. Matériel, armes | 67 | 67 | 0 | 0 | 0 | 5 |
| B. Matériel, munitions | 37 | 35 | 0 | 2 | 0 | 2 |
| C. Carnet de tir | 84 | 82 | 0 | 2 | 0 | 5 |
| D. Photo, mesure des trous et coups annoncés | 96 | 62 | 6 | 28 | 0 | 9 |
| E. Mise à jour bêta 3 → bêta 4 | 45 | 37 | 1 | 7 | 0 | 3 |
| F. Non-régression | 95 | 85 | 2 | 8 | 0 | 6 |
| G. Dossier à publier | 25 | 20 | 0 | 5 | 3 | 0 |
| H. Mots de l'interface | 15 | 11 | 0 | 4 | 0 | 1 |
| **Total** | **464** | **399** | **9** | **56** | **3** | **31** |

Les 9 échecs se ramènent à 5 défauts distincts, **tous mineurs : 0 bloquant, 0 important.**

- 4 sont connus depuis le premier passage et inscrits comme limites au plan d'actions : m7 (4 échecs D06), m9 dans son sens inverse (D44), m10 (D05), m13 (2 échecs F26).
- 1 est nouveau : N1 (E50), paragraphe 8.5.

S'y ajoute N2, un défaut de texte sur un cas limite, relevé comme constat (H15).

**Avis court.** Les deux défauts importants du premier passage sont corrigés, et je l'ai vérifié sans me fier au journal : I1 sur 26 contrôles, I2 sur 42 cas de dates et 300 carnets tirés au hasard. Onze des treize mineurs sont corrigés, dont deux avec une réserve (m7, m9) ; la correction de m12 amène un défaut mineur nouveau (N1). Deux ne le sont pas (m10, m13) : ils sont inscrits au plan d'actions. Les corrections n'ont rien cassé de ce que je sais rejouer. Du côté de l'appli, je ne vois plus rien qui s'oppose à la mise en ligne. Du côté du dossier, il reste trois choses à écrire (paragraphe 8.6). Détail au paragraphe 8.9.

Niveau de confiance. Élevé sur A, B, C, F et sur le chemin principal de E : comportements observés sur l'appli finale. Moyen sur D : photos de synthèse. Moyen sur les cas limites de E : Chromium seulement, et N1 dépend de l'instant. Faible sur tout ce qui touche le téléphone réel.

### 8.2 Défauts du premier passage : où ils en sont

| Défaut du premier passage | État | Ce que j'ai vu au second passage |
| --- | --- | --- |
| **I1.** Avec deux armes, corriger l'arme d'une série réécrivait la fiche de l'arme par défaut | **Corrigé** | L'accueil écrit « Arme : Pistolet 9 » et propose « Changer d'arme » (A50). L'écran photo nomme l'arme (A51). Sur le résultat, « Changer l'arme ou la distance de cette série » ouvre la feuille « Arme de cette série ». Choisir « Carabine 22 » ne change que la série : aucune fiche réécrite (A54), série recalculée comme mon calcul (A55), cartouches passées de l'ancien lot au nouveau (A56), retour exact à l'arme d'origine (A57). Cas durs rejoués : lot trop court (A61, A62), deux touchers au même instant (A63), arme ou lot supprimé entre-temps (A72, A73). 26 contrôles sur 26, console vide. `p2_lot_a3_deux_armes.py`. |
| **I2.** Le carnet annonçait une date « à partir du » qui ne menait pas à trois séances | **Corrigé** | Même cas : « Attention : la séance du 10 janvier 2026 aura plus de douze mois le 10 janvier 2027, avant que la troisième puisse compter. Il te faudra 2 séances de plus, et non 1. » (C27, C40). 42 cas de dates sur 42 (35 du premier passage, 7 nouveaux : C80 à C86). 300 carnets tirés au hasard : 300 sans écart avec ma lecture de la règle (C90). Contrôle négatif : le même tirage sur l'appli du premier passage donne 204 carnets en écart. |
| **m1.** Deux touchers rapprochés sortaient les cartouches deux fois | **Corrigé** | Deux touchers à 25, 74, 164 et 313 ms d'écart mesuré : une série, stock 48 à chaque fois (B42, B44). |
| **m2.** Message d'erreur qui restait une fois le champ corrigé | **Corrigé** | Seul le message du champ encore faux reste ; chaque champ en erreur est relié à son message (A40 à A44). |
| **m3.** Échec d'écriture d'une fiche : aucun message | **Corrigé** | La fiche reste ouverte, la saisie est gardée, l'écran dit : « L'enregistrement n'a pas marché. Ta saisie est toujours là : libère un peu de place sur le téléphone, puis réessaie. » (F38 à F40, téléphone plein simulé). |
| **m4.** 29 février : date limite fausse d'un jour | **Corrigé** | « jusqu'au 28 février 2025 » ; les trois séances comptent encore ce jour-là, plus le lendemain (C21, C22 et leurs contrôles b). |
| **m5.** Plus de douze mois sans pratique : échéance passée dite au futur | **Corrigé** | « Cela fait plus de douze mois : parles-en à ton club avant toute demande. » (C32, C33, C42). Aucune date « à partir du » déjà passée (C41). |
| **m6.** « Le trou entouré en vert » absent de l'écran quand il est hors du rond noir | **Corrigé** | Le message dit : « Un trou hors de cette vue (touche « Voir toute la cible » pour le voir entouré en vert)… ». Vu sur les 24 et 22 photos de synthèse concernées (D13) et sur 2 photos réelles. Reste un constat : dans la vue de près, le bouton pose toujours un impact qu'on ne voit pas ; le résumé le dit (« 8 hors de cette vue ») (D41b). |
| **m7.** Doublé à 10 % de décalage : le trou désigné n'est le bon que 2 fois sur 8 | **Corrigé avec réserve** | La mesure n'a pas changé : toujours 2 sur 8 (4 échecs D06). Ce qui a changé, c'est ce que l'écran dit. Quand il manque vraiment une balle, un trou désigné à tort n'est jamais affirmé : les 6 mauvais choix de chaque condition sont dits « un peu plus grand que les autres, sans certitude : regarde-le avant d'y ajouter une balle » (D12). Limite inscrite au plan d'actions (MD41). |
| **m8.** Trou rond agrandi de 30 % compté pour deux quand la taille est indiquée | **Corrigé** | Faux doublés sur 524 trous seuls, taille indiquée : 6 au premier passage, 1 ici. Celui qui reste est un ovale de 30 %, qui a la forme d'un doublé décalé de 30 % : je ne le compte pas en échec. La correction ne coûte rien sur mes photos : aucun doublé vrai, aucune balle d'amas en moins (D15, D55, paragraphe 8.3). |
| **m9.** Alerte de taille à sens unique, et qui citait un autre chiffre que celui choisi | **Corrigé avec réserve** | Le message cite maintenant le choix du tireur : « cela ne colle pas à la taille choisie, « 6,5 mm » » (D46). Le sens inverse n'est pas corrigé, comme annoncé : trous de 5,6 mm, taille « 9 mm », pas d'alerte (D44), et les doublés nets ne sont plus comptés pour deux sans que rien le dise (D48). Inscrit au plan d'actions (MD42). |
| **m10.** Un doublé à 30 % posé à 2,5 mm des vraies balles | **Pas corrigé** | Même cas, même chiffre : 1 doublé sur 69, 2,51 mm (D05). Inscrit au plan d'actions (MD41). |
| **m11.** « Tu annonces 1 coups » | **Corrigé** | « Tu annonces 1 coup, je compte 0 impact : il en manque 1. » (D49, H09). Voir N2 pour la suite de la phrase. |
| **m12.** Une version plus ancienne que la base se présentait comme un premier lancement | **Corrigé**, par un autre choix | La bêta 4 ne monte plus la version de la base : elle reste en version 1 (E04, E30). L'onglet resté en bêta 3 montre toujours les séries (E32) ; une série qu'on y tire est gardée et se voit dans la bêta 4 (E33). La bêta 3 revenue une fois : séries visibles, série tirée gardée (E40 à E45). Devant une base montée en version 2 à la main, la page écrit : « L'appli a été mise à jour. Cette page vient d'une version plus ancienne : recharge-la pour continuer. Tes séries sont gardées et t'attendent. » (E60, E61, F36) ; en plein tir, les 2 impacts comptés sont gardés dans la série interrompue (E62). Ce choix amène un défaut mineur nouveau, N1. |
| **m13.** Gros plan avec anneaux accepté comme une cible entière | **Pas corrigé** | Mêmes deux photos acceptées (F26). Connu depuis la bêta 3, inscrit au plan d'actions (MD30). |

Constats du premier passage que l'équipe dit avoir traités, vérifiés un par un :

| Constat | Vu au second passage |
| --- | --- |
| A03b : « 12,345 » refusé sans dire pourquoi | Accepté et arrondi à 12,35 m (A04). |
| A16 : « Prendre par défaut » abandonnait la saisie en cours | « Enregistrer et prendre par défaut » garde la saisie : 77 m dans la fiche et dans l'appli (A16). |
| A20b : l'annonce de suppression ne nommait pas la nouvelle arme par défaut | « Arme « Pistolet B » supprimée. « Arme C » devient ton arme par défaut. » (A20). |
| A35 : deux armes pouvaient porter le même nom | Refusé, même avec d'autres majuscules : « Tu as déjà une arme de ce nom. Choisis-en un autre. » (A35). Voir pourtant N1. |
| B03b : « 12 000 » refusé | Compris, pour le stock et le seuil (B03b). Pour la distance, « 1 000 » reste refusé : constat mineur. |
| B16b, B17b : lot trop court, rien de dit | « 10 coups, mais le lot « Lot A » n'avait plus que 3 cartouches : il est à 0. Corrige le stock dans l'onglet Matériel s'il est faux. » ; étiquette « Vide » dans la liste (B16, B17). |
| B23b : lot supprimé, arme non prévenue | « Lot « Lot B » supprimé. « Pistolet » ne suit plus de stock. » (B23). |
| F75b : « Touche encore pour supprimer » au clavier | « Confirmer la suppression » (F75). Reste à écouter sur le téléphone : aucune zone d'annonce ne signale le changement de nom du bouton (F75b). |
| D28 : saisie invalide dans « Coups tirés », sans message | « Indique un nombre de coups, de 1 à 999, en chiffres. », champ marqué en erreur ; le champ vide ne l'est pas (D28). |
| Règle du carnet trop longue à l'écran | Repliée sous « D'où vient cette règle ? », dépliable au doigt et au clavier ; l'avertissement « Suivi personnel… Ton club et la préfecture font foi. » reste visible sans rien déplier (C70 à C74). |
| « 1 octobre », « Désignation » | « 1er » partout (C43, H10) ; « Nom du lot » (H12). |

Non-régression (lots A, B, F, H) : rien de cassé. Parcours complet rejoué : ouvrir, choisir la cible, tir simulé, tir « en direct » avec le film injecté, annuler un impact, terminer, retrouver la série dans Progression, analyser une photo, relancer sans réseau. Clavier seul, 320 × 568 et 390 × 844, texte à 100 % et 200 % : 24 écrans et feuilles sans débordement ni bouton caché (F90, F91). Console vide sur tous mes scripts.

### 8.3 Lot D rejoué en entier (photos de synthèse)

Mêmes 66 photos, mêmes deux conditions (« Je ne sais pas » et taille indiquée), même vérité (`verite_photos.json`). Trois états de l'appli sont comparés dans `p2_lot_d_trois_etats.json` : le premier passage, l'état de 20 h 17 (que j'avais mesuré avant la retouche de 21 h 04) et l'appli finale.

| Mesure | Premier passage | 20 h 17 | Appli finale |
| --- | --- | --- | --- |
| Trous seuls comptés pour deux, « Je ne sais pas » (524 trous) | 0 | 0 | 0 |
| Trous seuls comptés pour deux, taille indiquée (524 trous) | 6 (4 ronds agrandis de 30 %, 2 ovales de 30 %) | 1 (ovale de 30 %) | 1 (ovale de 30 %) |
| Trous seuls manqués | 0 | 0 | 0 |
| Doublés à 80 % et 50 % comptés pour deux | 24 sur 24, 30 sur 30 | pareil | pareil |
| Doublés à 30 % comptés pour deux | 9 sur 32 ; 15 sur 32 avec la taille | pareil | pareil |
| Doublés à 20 % et 10 % comptés pour deux | 0 sur 38, 0 sur 32 | pareil | pareil |
| Amas de trois, taille indiquée : impacts proposés | 3, 3, 3, 3 | 3, 3, 3, 3 | 3, 3, 3, 3 |
| Amas de trois, « Je ne sais pas » : impacts proposés (triangle, ligne, deux calibres) | 2, 2, 2, 2 | **1**, 2, **1**, 2 | 2, 2, 2, 2 |
| Impacts proposés en tout (« Je ne sais pas » ; taille indiquée) | 751 ; 767 | 749 ; 762 | 751 ; 762 |
| Un coup de plus annoncé, une balle manque vraiment : le premier trou désigné est le bon | 43 photos sur 49 ; 41 sur 47 | pareil | pareil |
| Ce que l'écran dit d'un mauvais trou désigné | « plus grand que les autres : deux balles y sont peut-être passées » | « sans certitude » | « sans certitude » (6 sur 6, deux conditions) |
| Doublé à 10 % parmi neuf trous seuls : désigné en premier | 2 sur 8 | 2 sur 8 | 2 sur 8 |
| Position d'un doublé compté pour deux : pire écart | 2,51 mm (1 cas sur 69) | pareil | pareil |

Ce que ce tableau dit :

1. **Faux doublés (m8)** : 6 → 1. Corrigé.
2. **Doublés comptés pour deux** : aucun changement, à aucun décalage. La correction de m8 n'en fait perdre aucun (D15).
3. **Amas (mes D15 et D55)** : la règle du trou rond de 20 h 17 faisait tomber un amas en triangle à un seul impact proposé pour trois balles. La retouche de 21 h 04 (cercle inscrit) le ramène à deux, comme au premier passage. Suite rejouée sur l'appli finale : dix coups annoncés, les doublés proposés mènent à trois impacts sur chaque amas, « Le compte y est : 10 coups, 10 impacts. », pour les deux calibres (D55, `p2_lot_d_amas_detail.py`).
4. **Trou désigné (m7, mon D12)** : le choix du trou n'a pas changé, la phrase oui. Quand une balle manque vraiment, le bon trou est désigné sur 43 photos sur 49 (24 affirmés, 19 « sans certitude ») et 41 sur 47 avec la taille (20 et 21). Les 6 mauvais sont tous « sans certitude ». Aucun mauvais trou n'est affirmé.
5. Constat D12b : quand il ne manque aucune balle et que j'annonce quand même un coup de plus (le onzième est hors du carton), l'écran affirme un trou une fois sur 19 photos, taille indiquée : un trou rond agrandi de 30 % qui touche un trait d'anneau (`seuls_5.6_noir`). Les 5 autres trous de ce genre sont dits « sans certitude ». Avec « Je ne sais pas » : aucun sur 17.

Gestes sur l'écran photo (`p2_lot_d_gestes.py`) : 41 contrôles, 32 réussis, 1 échec (D44, limite annoncée), 8 constats. Doublé ajouté, annulé, quart de tour, annulations en chaîne, série validée égale à mon recalcul : tout passe comme au premier passage.

Disposition de l'écran (mon D52b). De haut en bas : la photo, les trois outils (« Voir toute la cible », « Tourner », « Annuler », avec leur nom complet pour un lecteur d'écran : D56), le champ « Coups tirés », son message, le bouton « Ajouter le doublé le plus probable », puis la taille des trous et « Valider » (D51). Le champ, son message et le bouton tiennent ensemble : 376 px pour 777 px visibles (D52). La photo entière et le bouton ne tiennent toujours pas ensemble : 878 px. Du bas de la photo au bas du bouton : 520 px, contre 573 au premier passage. Le cercle vert et le bouton se voient ensemble si le trou désigné est dans les 257 px du bas de la photo, haute de 358 px. À juger d'une main, sur le téléphone.

Photos réelles (6, privées, chiffres seulement, `p2_lot_d_reelles.py`) : mêmes comptes qu'au premier passage (49 et 39 impacts, 39 et 39, 44 et 54, 24 et 32, 1 et 1 ; une photo refusée). Je ne connais toujours pas leur vrai nombre de trous. La mention « hors de cette vue » sort sur deux d'entre elles.

### 8.4 Lot E : ce que le nouveau choix peut casser

L'équipe a remplacé la montée de version de la base par une reprise de l'arme à chaque ouverture. J'ai rejoué les scénarios du premier passage avec ce qui est maintenant attendu, puis cherché ce que ce choix peut casser (`p2_lot_e_passage.py`, 8 scénarios, profils gardés sur disque).

- Passage simple : séries identiques champ par champ, « Mon arme » par défaut, une seule fiche après trois réouvertures, hors-ligne (E01 à E12). Téléphone sans arme : aucune fiche créée (E20 à E22).
- Deux onglets, l'un resté en bêta 3 : traité au tableau 8.2 (E30 à E36). Arme changée depuis l'onglet resté en bêta 3 : au rechargement de la bêta 4, la fiche « Mon arme » a suivi, sans doublon (E36).
- Bêta 3 revenue une fois, puis bêta 4 : rien de perdu, l'arme changée entre-temps (75 m, .22) se retrouve dans la fiche (E40 à E45).
- Base montée en version 2, pour simuler une version future : message « L'appli a été mise à jour… » (E60 à E62).
- Deux onglets de la bêta 4, arme changée dans l'un : l'autre garde l'ancienne jusqu'à son rechargement, et compte sa série pour l'arme qu'il affiche ; rien n'est mêlé (E55 à E57, constat).
- Bêta 4 avec deux fiches, arme changée depuis un onglet resté en bêta 3 avec des valeurs nouvelles : une troisième fiche « Mon arme (2) » est créée et devient l'arme par défaut ; les fiches existantes sont intactes (E51, E52, constat). Avec des valeurs égales à celles d'une fiche existante, cette fiche devient l'arme par défaut, sans création (E53).
- Deux onglets de la bêta 4 ouverts au même instant sur l'arme laissée par la bêta 3 : **défaut N1** (E50).

### 8.5 Nouveaux défauts

**N1 (mineur). Deux pages de la bêta 4 ouvertes au même instant, la première fois après la bêta 3, créent deux fiches « Mon arme ».**
- Reproduire : bêta 3 installée, une arme indiquée sur un résultat (1/4 de minute d'angle, 25 m, 9 mm). Mise en ligne de la bêta 4. Une ouverture pour que la nouvelle version se télécharge, puis fermer. Ouvrir deux onglets sur l'appli sans attendre que le premier ait fini de s'afficher.
- Vu : deux fiches « Mon arme » identiques dans le Matériel. Chaque onglet a la sienne pour arme par défaut, jusqu'à son rechargement.
- Attendu : une seule fiche.
- Fréquence : cela dépend de l'instant. 1 essai sur 5, 1 sur 9, 2 sur 9 dans trois lancements du scénario, puis dès le premier rechargement simultané dans le scénario de suite. Les deux premiers lancements datent de 21 h 01 et 21 h 03, avant la dernière retouche ; les fichiers en cause (`base.js`, `app.js`) n'ont pas changé depuis 20 h 17.
- Suite, rejouée (`p2_lot_e_doublon_suite.py`) : après rechargement, les deux onglets ont la même arme, mais le doublon reste. Modifier l'une des deux fiches sans changer son nom est refusé : « Tu as déjà une arme de ce nom. Choisis-en un autre. » Le tireur peut supprimer la fiche en double ; il reste une fiche, par défaut (E50e). Aucune série perdue, aucun stock touché.
- Où regarder (lecture du code, sans y toucher) : `reprendreDonnees()`, `app/js/base.js`, lignes 247 à 259. Les lectures et les écritures y sont des opérations séparées : deux pages peuvent lire « aucune fiche » avant que l'une ait écrit.
- Portée : seulement à la première ouverture de la bêta 4 sur un téléphone qui avait une arme en bêta 3, et seulement si deux pages se chargent ensemble. Je ne sais pas si cela peut arriver sur un iPhone (appli installée et Safari ouverts ensemble) : à essayer.
- Preuve : E50, E50b à E50e, `p2_lot_e_sortie.txt`, `p2_lot_e_sortie_doublon_suite.txt`, `p2_E_doublon_mon_arme.png`.

**N2 (mineur, texte, cas limite). Tous les ronds retirés, un coup annoncé : l'écran parle encore de « deux balles ».**
- Reproduire : « Analyser une photo » > `un_double_20_5.6_noir_propre.png` > retirer les dix ronds un par un > taper 1 dans « Coups tirés ».
- Vu : « Tu annonces 1 coup, je compte 0 impact : il en manque 1. Le trou entouré en vert est plus grand que les autres : deux balles y sont peut-être passées. » Le bouton « Ajouter le doublé le plus probable » pose alors un seul impact, sur ce trou, et l'écran dit « Le compte y est : 1 coup, 1 impact. »
- Attendu : inviter à toucher le trou oublié, comme le fait l'écran sur une cible sans doublé (« Aucun trou ne me paraît assez grand pour deux balles : touche l'endroit du trou oublié. »).
- Fréquence : 4 cas sur 4 sur les cibles qui portent un doublé, 0 sur 2 sur une cible de trous ronds seuls (H15, `p2_lot_h_zero_impact.py`). Le comportement existait au premier passage ; je n'avais relevé que la faute d'accord.

Constats nouveaux, sans verdict, à connaître :

1. E51 : une arme changée depuis un onglet resté en bêta 3, quand la bêta 4 a déjà deux fiches, crée « Mon arme (2) » et en fait l'arme par défaut.
2. E55 : deux onglets de la bêta 4 ne se préviennent pas d'un changement d'arme ; chacun reste cohérent avec ce qu'il affiche.
3. D12b : un trou rond agrandi de 30 % est affirmé une fois sur 19 quand aucune balle ne manque (8.3).
4. D52b : la photo entière et le bouton du doublé ne tiennent pas ensemble à l'écran (8.3).
5. A03 : « 1 000 » avec une espace est refusé pour une distance, accepté pour un stock.
6. E61b : dans mon cas simulé, « Recharger l'appli » redonne la même page, puisqu'aucune version plus récente n'existe. Le jour venu, le rechargement amènera la nouvelle version : non vérifiable aujourd'hui.

### 8.6 Lot G : le dossier

Ce qui est vérifié (`p2_lot_g_dossier.py`, `p2_lot_g_complements.py`) :

1. `npm test` sur l'appli finale : 135 tests réussis sur 135, en 128 s (117 au premier passage).
2. Journal, entrées D45 à D51 : chaque correction annoncée est réelle, vérifiée par mes propres contrôles et non par le texte du journal (G31 à G37). Une réserve sur D50 : « sans doublon » n'est pas tenu dans le cas N1.
3. Le test de la liste hors réseau couvre maintenant tous les fichiers. Contrôle négatif sur une copie dans `/tmp` : une feuille de style, une image, un fichier de données ou un module retiré de la liste, un fichier inexistant ajouté, un fichier de plus dans `app/` : le test échoue les six fois ; copie intacte : il passe (G37). La liste de `sw.js` est complète : 28 entrées pour 27 fichiers (G10).
4. Version : `1.0.0-beta.4` dans `package.json`, `app.js`, `sw.js` et le README (G07).
5. Les rapports de l'équipe sont postérieurs à la dernière modification de `app/` (21 h 14 min 24 s) : suite du navigateur à 21 h 22 min 37 s, 44 sur 44 ; essais de passage à 21 h 22 min 43 s (5 sur 5) et 21 h 22 min 57 s (8 sur 8) (G38). L'écart 2 de mon chapitre 4 est donc levé. Je n'ai pas rejoué ces essais.
6. La balise de l'aperçu privé n'est plus dans la page publique (G12). Aucun des mots interdits que je connais dans les 374 fichiers de texte publics (G01, G02). Aucun fichier privé recopié ailleurs (G04).
7. `CLAUDE.md` porte la règle de stockage et « Une version mise en ligne n'est jamais remplacée par une version plus ancienne » (G40).

Ce qui reste à faire avant la mise en ligne :

1. **`docs/preuve-de-test-1.0.0-beta.4.md` n'existe toujours pas**, et le README y renvoie (G09). Annoncé comme à écrire après mon passage.
2. **Le journal n'a pas d'entrée pour les deux retouches de 21 h.** `essais/journal-corrections.json` s'arrête à D51 et date de 20 h 25 min 04 s. La règle du trou rond par le cercle inscrit, le trou « affirmé » seulement s'il est allongé et la nouvelle disposition de l'écran photo n'y sont pas (G39).
3. **Plan d'actions** : `docs/plan_action_correctives.md` a été mis à jour à 21 h 40, pendant mon passage. Il porte bien m7 et m10 (MD41), m9 (MD42) et m13 (MD30). Il lui manque N1 et N2, trouvés après (G42).

Remarques :

4. Le README est à jour pour les fonctions (arme rappelée sur l'accueil, arme choisie sur le résultat, trou désigné « entouré en vert, ou signalé s'il est hors de la vue »). La règle « pas de retour à une version plus ancienne » n'y est pas : elle n'est que dans `CLAUDE.md` (G41).
5. Le nom du cache (`mouche-1.0.0-beta.4`) n'a pas changé entre mes deux passages, et `sw.js` date de 18 h 21. Sans conséquence si aucun téléphone n'a reçu la bêta 4 d'avant les corrections. Sinon, ce téléphone garderait les anciens fichiers.
6. G03, inchangé : le prénom du propriétaire figure dans des fichiers publics (README et rapports précédents). La règle du projet interdit le nom de famille, pas le prénom : au propriétaire de dire.

### 8.7 À ajouter à la liste d'essais terrain (téléphone réel)

1. Première ouverture de la bêta 4 avec l'appli installée et Safari ouverts ensemble : une seule fiche « Mon arme » ? (N1)
2. Écran photo d'une main : lire le message, voir le cercle vert et toucher « Ajouter le doublé le plus probable » sans perdre le trou de vue (D52b).
3. Deux armes au stand : « Changer d'arme » sur l'accueil avant la série ; « Changer l'arme ou la distance de cette série » après, avec le stock des deux lots relu dans le Matériel (I1).
4. « Confirmer la suppression » avec le lecteur d'écran du téléphone : le changement de nom du bouton est-il annoncé ? (F75b)
5. Fiche d'une arme avec le clavier du téléphone ouvert : « Enregistrer » et « Enregistrer et prendre par défaut » restent-ils atteignables ?
6. Carnet : la phrase « Attention : la séance du… » relue avec le club sur un cas réel (I2).

Les dix points du chapitre 5 restent valables.

### 8.8 Ce que je n'ai pas pu faire

Non faits (3), les mêmes qu'au premier passage :

1. La suite d'essais de l'équipe et ses essais de passage : non lancés par moi, ils écrivent hors de mon dossier. J'ai seulement contrôlé leurs dates et leurs totaux.
2. `npm run banc` : non lancé, il écrit `essais/resultats-cibleur.md`.
3. Nom de famille et nom de club dans les fichiers publics : je ne les connais pas.

Limites de ce second passage :

- N1 : je n'ai pas mesuré sa fréquence avec méthode, ni essayé hors de Chromium.
- L'état de 20 h 17 n'a été gardé que pour les mesures par trou du lot D. Pour les autres lots, je ne rends que l'appli finale.
- La page « L'appli a été mise à jour » n'est vue que devant une base montée de version à la main. Aucune vraie version suivante n'existe.
- Les six photos réelles ne donnent toujours que des chiffres sans vérité.
- Non regardés, comme au premier passage : thème sombre, lecteur d'écran réel, écran couché, cibles autres que la C50 pour la mesure des trous, calibres autres que 5,6 et 9 mm.

À vérifier (doutes que je n'ai pas reproduits) :

1. Sur un iPhone, l'appli installée et Safari partagent-ils leurs données ? Si oui, N1 peut s'y produire ; si non, il ne concerne que deux onglets de Safari.
2. Si un téléphone a déjà reçu une bêta 4 d'avant les corrections, il ne recevra pas les fichiers corrigés tant que le nom du cache ne change pas (remarque 5 du paragraphe 8.6). Je ne sais pas si ce cas existe.
3. Les doutes 2 et 4 du chapitre 6 restent ouverts : un vrai doublé ne ressemble peut-être pas à deux ronds nets, et la taille mesurée sur de vrais cartons s'écarte de mes photos.

Ménage : mes deux serveurs (ports 8093 et 8094, processus 24873 et 24875) sont arrêtés par leur numéro, et les deux ports ne répondent plus ; le serveur du port 8090 n'a pas été touché. Aucun fichier modifié hors de `essais/contre-essai-1.0.0-beta.4/` et de ce rapport. Aucune commande git. Aucun site extérieur appelé. 49 captures `p2_*.png`, aucune vidéo gardée, aucune image tirée des photos privées. La liste des mots interdits que je cherche, les photos de synthèse, le film et mes copies de l'appli restent dans `/tmp`, hors du projet.

### 8.9 Avis

**La version peut-elle partir ? Pour l'appli, oui. Pour le dossier, pas avant trois écritures.**

Ce qui me fait dire oui :

1. Les deux défauts importants sont corrigés, et les corrections tiennent sur des cas que l'équipe n'avait pas écrits : 26 contrôles sur les deux armes, 300 carnets tirés au hasard.
2. Il ne reste aucun défaut bloquant ni important. Les quatre mineurs anciens qui restent (m7, m9 en sens inverse, m10, m13) sont des limites de la mesure, dites à l'écran pour m7 et inscrites au plan d'actions.
3. Le passage de la bêta 3 à la bêta 4 ne perd rien, y compris dans les deux cas où le premier passage perdait une série (onglet resté ouvert, ancienne version revenue).
4. Les corrections n'ont rien cassé : 0 échec sur les lots A, B, C et H, et sur F hors m13 ; lot D sans aucun doublé ni aucune balle d'amas en moins.

À faire avant de publier (dossier) :

1. Écrire `docs/preuve-de-test-1.0.0-beta.4.md`.
2. Inscrire au journal les deux retouches de 21 h.
3. Ajouter N1 et N2 au plan d'actions.

Sur N1 : il est mineur, rare, sans perte, et le tireur peut s'en sortir seul. Mais il ne peut se produire qu'au moment du passage de la bêta 3 à la bêta 4. Le corriger dans une version suivante n'aidera pas ceux qui l'auront eu ; il faudrait alors aussi fondre deux fiches identiques. À l'équipe et au propriétaire de dire si cela vaut une retouche avant la mise en ligne. Si l'appli est retouchée, tout est à relancer : règle 2 de `CLAUDE.md`.

Ce que personne n'a encore vu : l'appli sur le téléphone réel. Tout ce chapitre vient d'un navigateur de bureau, d'un film et de photos de synthèse.

La décision de publier revient au propriétaire du projet.

### 8.10 Empreintes des fichiers testés

Appli finale : 28 fichiers de `app/`, empreintes SHA-256, relevées avant mes contrôles et recontrôlées à la fin (21 h 58) : identiques. Même liste dans `p2_empreintes_app.txt` (empreinte de ce fichier : `cd333821684ea2280b788c501459031855b2edd8372cf060920b74b82b2e4f46`). Les empreintes du premier passage sont dans `empreintes_app.txt`. « Modifié » : heure du fichier, temps universel de la machine, le 27/12/2026. Une étoile marque les huit fichiers qui ont changé depuis le premier passage.

| Fichier | Modifié | SHA-256 |
| --- | --- | --- |
| `css/appli.css` * | 20 h 17 min 32 s | `940b4e0b11ec9ee063c7ad2d54994bf1120fda06456a34142a7d9e4c609f9992` |
| `css/jetons.css` | 16 h 39 min 07 s | `e51f087184dc65678ebd85a260e135834a775a8ce252ea9706dec3422be6efab` |
| `donnees/cibles.json` | 11 h 05 min 11 s | `3f07259922419c36b3c606eb4532660e843ce7aafc5124dd61c6448ad3bcdebf` |
| `icones/icone-180.png` | 11 h 41 min 32 s | `7a7869d53f02fb5df84db66e5d514bd79a7a311fe206c693233dd93b8cf0bfca` |
| `icones/icone-192.png` | 11 h 41 min 32 s | `e30881e2476e9c31b8482a45add15a4a0ffd72de460e1a12e9d9579a39fe9a3d` |
| `icones/icone-512.png` | 11 h 41 min 32 s | `b202033b597c74f677be7c99a59d6e5eeca8aea5d08a9503de273023f2718b7b` |
| `icones/icone.svg` | 11 h 41 min 32 s | `e36d12ea69c4d1df3a38b3ccefeb0070541df8c6799ae1a5cfb2170045920aba` |
| `index.html` * | 20 h 17 min 32 s | `a5c4aab85933d9069d4a82a9a3a4e6178e912faa4520713fe80ef7023427f813` |
| `js/app.js` * | 20 h 17 min 14 s | `6f5a1748081245cd2016f8a89f3ccf79300a9f077158a087070513f6086ee249` |
| `js/base.js` * | 20 h 09 min 40 s | `4acdd27bdf3d4b9be1323fd51158841f22edd6c9d6fdaa4f47c8f3c9d8db13dd` |
| `js/camera.js` | 12 h 45 min 31 s | `f288eb4101881cac16cefd935f63ecc4c9649417bf3c42ea2a209e263ee50c8e` |
| `js/carnet.js` * | 20 h 11 min 44 s | `1fd3ec45fae3179998ff2d3cd67e9b41f5c67f63a6605c7ffd4e5a5e16b0a1db` |
| `js/dessin-cible.js` | 11 h 38 min 10 s | `096ed375dbdb106f613cd686e55a3697703d44e99b71c48307e84d754a5b8393` |
| `js/ecran-materiel.js` * | 20 h 14 min 22 s | `298b06cf285e5799b353a62a0d4c77bf96d30dbafa67285abac0025eb3bb1fcb` |
| `js/ecran-photo.js` * | 21 h 14 min 24 s | `cc8ed37d89e3cfd7fa9ce34be2e9da941dc783287a84d57cd358fb1a3a92e0d8` |
| `js/icones.js` | 18 h 51 min 22 s | `2b57866585ca226ca2ef86a5664eae0fa415e40865610740925deb22fb826473` |
| `js/vision/bilan.js` | 11 h 37 min 45 s | `c78aa84b9344e247407a8eac249fae233e24cbd02f98f39adf24fede2a997f90` |
| `js/vision/cibleur.js` | 17 h 24 min 17 s | `d9b50ccfb9b4788ecf85f79a8db989bd70d9e70f11aac95c322c491018eb7dd4` |
| `js/vision/detecteur.js` | 11 h 05 min 11 s | `a9637367f630ae00283542fc4d8215d84176eec82cbfb0eef7bd019f46bfd96f` |
| `js/vision/mesures.js` | 11 h 05 min 11 s | `035c07c612e50046a4465f83d9e522197ea932646721f1a4c8cacf7b5b44a7bf` |
| `js/vision/photo.js` * | 21 h 04 min 11 s | `682e28552a209f9a396baddaa423f7025992057911846dafeaa78ac8ced5b401` |
| `js/vision/redresseur.js` | 16 h 24 min 35 s | `0e043f9efc9cf3164112e099809e28b64daad796d96df758b2db59f4f76a22e4` |
| `js/vision/scene.js` | 11 h 29 min 28 s | `643f2b9cdfe25f17f6b2e8841f5609373f14064a811e5d1a171454922f05864e` |
| `js/vision/score.js` | 11 h 07 min 49 s | `003300da63b39947c52778589e362ef46c161085136f44411c707b51ae45f277` |
| `js/vision/seance.js` | 11 h 49 min 41 s | `e5a4fbedfd747c5c3a57ae6d9d9c37797e92d8210f19d20f1d883efa32b0a285` |
| `js/vision/simulateur.js` | 11 h 33 min 52 s | `eed4c12d13d3051e02286462945cfe65ddfc495fae31b708b3a0773483970f7e` |
| `manifest.webmanifest` | 14 h 01 min 46 s | `4630a0a4f5bbe4128475e76855549fe0e9626271ea927846a550c6b85a8f9ae0` |
| `sw.js` | 18 h 21 min 32 s | `6ae3546d8dfe8cf82c7bf702877f7c10bbedf88fd0f5a745952b7f966ebebd57` |


## 9. Troisième contrôle (27/12/2026, après les retouches de 21 h 58)

Demandé par la session principale : contrôle court et ciblé des retouches faites après mon second passage. Mêmes règles : je constate, je ne corrige rien. Les chapitres 1 à 8 sont laissés tels qu'ils étaient. Mes nouveaux fichiers portent le préfixe `p3_` dans `essais/contre-essai-1.0.0-beta.4/`.

**Version testée.** Le dossier `app/`, 28 fichiers, empreintes dans `p3_empreintes_app.txt` (empreinte de ce fichier : `bc0c5b3cd549758a8afc64d88a23da8172d1076b65aad30fc1d9ae1b555b3e06`). Par rapport à `p2_empreintes_app.txt`, trois fichiers ont changé, aucun autre, aucun ajouté ni retiré (G50) :

| Fichier | Modifié (temps universel de la machine) | SHA-256 |
| --- | --- | --- |
| `js/base.js` | 21 h 58 min 44 s | `c1fce007201662c4b02557726ce7c80aff6d55be770fd12a37b9e43f0df8c972` |
| `js/ecran-materiel.js` | 21 h 58 min 44 s | `5da72d0c06e9c5625ca02b7d9cfcabe2642e71a0a0f8fb21979a33961046378e` |
| `js/ecran-photo.js` | 21 h 59 min 19 s | `61c8e9a5cab927e3c9f550bd1caaec334a7016baa6bbce6787bb8ddbdc51433f` |

Tous mes contrôles ont tourné entre 22 h 10 et 22 h 50, après ces retouches. À 22 h 49, les empreintes de `app/` étaient toujours celles de `p3_empreintes_app.txt` (G51). Même banc qu'avant : Chromium 158, Playwright 1.63, écran 390 × 844.

**Ce que ce contrôle ne prouve pas.** Rien de plus que les deux premiers : ni iPhone, ni Safari, ni vraie caméra. Photos de synthèse. Une simulation n'est pas un résultat de terrain.

### 9.1 Bilan chiffré

Compté par `p3_bilan.py` sur 24 fichiers de résultats (`p3_bilan_sortie.txt`). J'ai rejoué en entier les lots A, B, C, D, E, F et H du second passage sur ce code (`p3_rejouer.py`), et ajouté des contrôles ciblés.

| Lot | Faits | Réussis | Échecs | Constats | Non faits |
| --- | --- | --- | --- | --- | --- |
| A. Matériel, armes | 73 | 72 | 0 | 1 | 0 |
| B. Matériel, munitions | 37 | 35 | 0 | 2 | 0 |
| C. Carnet de tir | 84 | 82 | 0 | 2 | 0 |
| D. Photo, mesure des trous et coups annoncés | 120 | 74 | 13 | 33 | 0 |
| E. Mise à jour bêta 3 → bêta 4 | 52 | 46 | 0 | 6 | 0 |
| F. Non-régression | 95 | 85 | 2 | 8 | 0 |
| G. Dossier à publier | 23 | 18 | 0 | 5 | 2 |
| H. Mots de l'interface | 14 | 11 | 0 | 3 | 0 |
| **Total** | **498** | **423** | **15** | **60** | **2** |

Les 15 échecs :

- 8 sont les limites connues, inchangées : m7 (4 échecs D06), m9 en sens inverse (D44), m10 (D05), m13 (2 échecs F26).
- 7 portent sur **deux régressions mineures nouvelles**, N3 et N4, amenées par la retouche de `ecran-photo.js` (paragraphe 9.3) : D55, D82, D86, D87 pour N3 ; D78, D83, D88 pour N4.

Comparaison contrôle par contrôle avec le second passage (`p3_comparer.py`, 446 contrôles rejoués) : deux verdicts ont changé. E50 passe d'échec à réussi (N1 corrigé). D55 passe de réussi à échec (N3).

**0 bloquant, 0 important.** N1 et N2 sont corrigés. Le constat A03 aussi. La correction de N2 casse un cas que les deux premiers passages faisaient juste.

### 9.2 Ce qui était à vérifier

**1. N1 (deux fiches « Mon arme ») : corrigé.**

| Scénario | Code du troisième contrôle | Code du second passage (contrôle négatif) |
| --- | --- | --- |
| Deux onglets rechargés au même instant, état de la bêta 3 remis dans la base | 0 doublon sur 90 essais | 5 sur 100 |
| Vraies données de la bêta 3 (profil gardé, mise en ligne, première ouverture), puis deux onglets ouverts sans attendre | 0 sur 16 | 1 sur 3 au second passage (dans E50) |
| Contrôle E50 du second passage rejoué tel quel (3 essais sur vraies données, 6 rechargements simultanés) | 0 sur 9 | 2 sur 9 au second passage |
| Trois onglets rechargés au même instant | 0 sur 20 | non joué |
| Deux pages appellent la reprise de l'arme au même signal | 0 sur 40 | 31 sur 40 |
| Une page lance deux reprises en même temps | 0 sur 20 | 20 sur 20 |

- Soit 126 essais « de l'extérieur » sans un seul doublon (`p3_n1_deux_pages.py`, lancé deux fois : 63 essais chaque fois), et 60 essais d'appel direct sans doublon (`p3_n1_controle.py`).
- Pourquoi deux sortes d'essais : le rechargement simultané dépend de l'instant. Sur l'ancien code, il ne donne le doublon que 5 fois sur 100 ; mon premier contrôle négatif a même fait 0 sur 20. Zéro sur 126 ne suffisait donc pas à conclure. L'appel direct, lui, tranche : 31 sur 40 et 20 sur 20 avant, 0 après.
- « Code du second passage » : ma copie de `app/` du 27/12 à 21 h 49, gardée dans `/tmp`, aux empreintes de `p2_empreintes_app.txt`.
- Cas ordinaires de reprise, rejeu complet du lot E : 41 contrôles, 37 réussis, 0 échec, 4 constats. Une arme sans nom reprise en fiche « Mon arme » (E08). Pas de doublon après trois réouvertures (E09). Série tirée dans un onglet resté sur la bêta 3 gardée et visible dans la bêta 4 (E33). Arme changée depuis la bêta 3 retrouvée dans la fiche, sans doublon (E36, E44). Base restée en version 1 (E04). Page périmée, sans stockage, téléphone plein : comme au second passage (E60 à E62, F34, F36, F38 à F40).

**2. N2 (trou sans rond encore désigné) : corrigé.** `p3_n2_rond_retire.py`, 17 contrôles.

- Mes 4 cas (tous les ronds retirés, 1 coup annoncé, cible à un doublé) : plus aucun trou désigné, plus de bouton. L'écran dit : « Tu annonces 1 coup, je compte 0 impact : il en manque 1. Aucun trou ne me paraît assez grand pour deux balles : touche l'endroit du trou oublié. Il est peut-être hors du carton. » (D70). Les 2 cas sans doublé : pareil (D71).
- Rond retiré du seul trou allongé, un coup de plus annoncé : ce trou n'est plus désigné, sur 4 photos sur 4 (D72, D73). Le rond revenu par « Annuler », ou reposé à la main, le trou est de nouveau désigné (D74).
- Constat D72b, D73b : à la place, sur 3 photos sur 4, l'écran désigne un autre trou, qui porte un impact, « sans certitude », et n'invite pas à toucher le trou oublié. C'est le comportement déjà relevé au constat D40.
- Cas normal : 11 coups annoncés pour 10 impacts sur ma photo au doublé (`un_double_20_5.6_noir_propre` ; c'est, sur ma photo, le cas « 9 coups annoncés sur la photo au doublé » de la demande) : message, cercle vert à 0,04 mm du vrai doublé, bouton (D75) ; doublé posé, deux impacts à 0,04 mm des vraies balles, « Le compte y est : 11 coups, 11 impacts. » (D76) ; « Annuler » rend les mêmes impacts, le cercle et le bouton (D77).

**3. Constat A03 : corrigé.** `p3_a03_distance.py`. « 1 000 » est accepté pour une distance et vaut 1000 m, avec une espace ordinaire, insécable ou fine (A80, A81), et aussi sur la feuille « Ton arme » du résultat (A84). Restent refusés, avec « Indique une distance entre 1 et 1000 mètres. » : vide, espace seule, « abc », 0, 1001, « 1 001 », −5, 0,5, 1e2, « 12 abc », « 1 000 000 », « 10 000 », « 1 000,5 », « 1,2,3 », « --5 », « 2 5 m » (A82). Constat A83 : « 1.000 » et « 1,000 » sont lus 1 m, sans remarque ; ce n'est pas nouveau.

**4. Empreintes** : en tête de ce chapitre.

**5. Dossier : tout ce qui est annoncé est vrai** (`p3_dossier.py`).

- Journal : 54 entrées, la dernière est D54. D52 décrit les retouches de 21 h (cercle inscrit, trou affirmé seulement s'il est allongé, disposition de l'écran photo), D53 la reprise en une seule transaction, D54 le trou sans rond et les espaces dans une distance (G52).
- Plan d'actions : MD47, MD48, MD49 et MD50 y sont (G54).
- `docs/essai-terrain.md` : T43 et T44 y sont, « à tester » (G55).
- README : « Une version mise en ligne n'est jamais remplacée par une version plus ancienne : une correction se fait par une version suivante. » (G56).
- Rapports de l'équipe postérieurs à la dernière modification de `app/` (21 h 59 min 19 s) : suite du navigateur à 22 h 09 min 06 s, 44 sur 44 ; passages à 22 h 09 min 11 s (5 sur 5) et 22 h 09 min 26 s (8 sur 8) (G57). Je n'ai contrôlé que les dates et les totaux.
- `npm test`, lancé par moi sur ce code : 135 sur 135 (G58).
- Versions cohérentes, liste hors réseau complète, aucun des mots interdits que je connais dans 453 fichiers de texte publics, ce chapitre compris (rejeu de `p2_lot_g_dossier.py`).
- `docs/preuve-de-test-1.0.0-beta.4.md` manque encore : annoncé, normal (G59).
- À dire quand même : D54 et MD49 notent N2 comme fait, sans les deux effets décrits ci-dessous, que la suite de l'équipe ne voit pas (G53).
- Rappel : le nom du cache et `sw.js` n'ont pas changé depuis 18 h 21 (G60, remarque 5 du paragraphe 8.6).

**6. Rejeu complet.** Lots A (67 contrôles), B (37), C (84), E (41), F (95), H (14) : aucun verdict changé, hors E50 devenu réussi. Lot D rejoué en entier parce que la retouche de `ecran-photo.js` change le choix du trou désigné : sur les 66 photos et les deux conditions, les 1368 mesures par trou sont identiques à celles du second passage (faux doublés, doublés comptés pour deux, 43 photos sur 49 et 41 sur 47 pour le trou désigné, m7 et m10 inchangés). Deux relevés seulement diffèrent, sur les deux photos d'amas avec « Je ne sais pas » : le premier trou désigné, l'amas en triangle, est maintenant affirmé au lieu de « sans certitude ». Et D55 échoue : c'est N3.

### 9.3 Régressions

Les deux viennent de la retouche de `app/js/ecran-photo.js` faite pour N2. Sur le code du second passage, les mêmes contrôles passent.

**N3 (mineur, régression). Un amas de trois trous en ligne n'est plus proposé comme doublé quand la taille des trous n'est pas indiquée.**
- Reproduire : « Analyser une photo » > `amas_9_noir.png` (dix balles : un amas de trois en triangle, un amas de trois en ligne, quatre trous seuls) > laisser « Je ne sais pas » > taper 10 dans « Coups tirés » > « Ajouter le doublé le plus probable ».
- Vu : 8 impacts, puis 9 (le troisième de l'amas en triangle), puis : « Tu annonces 10 coups, je compte 9 impacts : il en manque 1. Aucun trou ne me paraît assez grand pour deux balles : touche l'endroit du trou oublié. Il est peut-être hors du carton. » Plus de bouton. L'amas en ligne reste à 2 impacts pour 3 balles (D86, `p3_D_N3_amas_9_noir.png`).
- Sur `amas_5.6_noir.png`, mêmes gestes : le second doublé est proposé sur un trou rond seul (« un peu plus grand que les autres, sans certitude »). Une fois accepté : « Le compte y est : 10 coups, 10 impacts. », avec 2 impacts sur un trou d'une balle et 2 sur l'amas de trois (D87, `p3_D_N3_amas_5.6_noir.png`).
- Attendu, et vu aux deux premiers passages : le second doublé proposé sur l'amas en ligne, 3 impacts sur chaque amas, 10 sur 10 (D55 du second passage).
- Où regarder (lecture du code, sans y toucher) : `candidatsUtiles()`, `app/js/ecran-photo.js`, lignes 143 à 147. Un doublé probable n'est gardé que s'il a un impact à moins de 0,8 trou de son centre. Pour l'amas en ligne, l'impact le plus proche est à 0,80 et 0,81 trou : il est écarté alors qu'il porte tous ses ronds (D82 : 2 doublés probables écartés à tort sur 119 cas, les deux amas en ligne).
- Portée : amas de trois en ligne, taille « Je ne sais pas », coups annoncés. Avec la taille indiquée, les trois impacts sont proposés d'emblée (D07, 4 sur 4). Je n'ai que deux photos d'amas, de synthèse.

**N4 (mineur, régression). Après « Annuler », le cercle vert peut revenir sur un autre trou.**
- Reproduire : « Analyser une photo » > `trois_discrets_9_noir.png` (trois doublés à 20 %) > taper 11 dans « Coups tirés » > « Ajouter le doublé le plus probable » > « Annuler ».
- Vu : mêmes 10 impacts, même message, mais le cercle vert est passé du trou situé à (23,8 ; −5,3) mm à celui situé à (−33,7 ; 41,4) mm, 74 mm plus loin (D88, `p3_D_N4_apres_annuler.png`). Les deux sont de vrais doublés.
- Attendu : le retour exact à l'état d'avant, comme au second passage (0 écart sur 119 cas, D85).
- Fréquence : un doublé posé puis annulé, 2 cas sur 119 (D83). Tous les doublés probables posés puis annulés, 14 cas sur 119, sur 8 photos (D78).
- Où regarder : même fichier, ligne 276. Le doublé annulé est remis en fin de liste, puis la liste est retriée ; deux trous de même excès (0,23 et 0,23 ici) échangent leur place.
- Portée : faible. Le compte n'est pas faussé.

### 9.4 Ce que je n'ai pas pu faire

Non faits (2) :

1. La suite de l'équipe, ses essais de passage et `npm run banc` : non lancés, ils écrivent hors de mon dossier.
2. Nom de famille et nom de club dans les fichiers publics : je ne les connais pas.

Limites :

- N1 n'est prouvé que dans Chromium. Sur iPhone, c'est l'essai terrain T43.
- N3 n'est vu que sur mes deux photos d'amas, à la limite du seuil (0,80 et 0,81). Je ne sais pas ce que donne un vrai amas.
- Les six photos réelles ont été rejouées : mêmes chiffres, toujours sans vérité.
- Je n'ai pas rejoué le contrôle négatif du test de la liste hors réseau (`p2_lot_g_complements.py`) : `sw.js` n'a pas changé.

Ménage : deux serveurs lancés à 22 h 10, sur le port 8093 (processus 7287) et le port 8094 (processus 7290, lancé par l'enveloppe 7288), arrêtés tous les trois par leur numéro à 22 h 50 ; les deux ports ne répondent plus. Le serveur du port 8090 (processus 17620) n'a pas été touché. Aucun fichier modifié hors de `essais/contre-essai-1.0.0-beta.4/` et de ce rapport. Aucune commande git. Aucun site extérieur. 51 captures `p3_*.png`, aucune image tirée des photos privées.

### 9.5 Avis

N1, N2 et le constat A03 sont corrigés, et les preuves tiennent avec contrôle négatif. Les lots A, B, C, E, F et H ne montrent aucune régression.

La retouche faite pour N2 amène deux régressions mineures sur l'écran photo. N4 ne fausse rien. N3 touche un cas étroit, mais c'est un cas que l'appli faisait juste aux deux premiers passages, et sur l'une de mes deux photos elle finit par dire « Le compte y est » avec un impact sur le mauvais trou, après une proposition « sans certitude » que le tireur a acceptée.

Je ne tiens ni l'une ni l'autre pour bloquante. Deux voies, à l'équipe et au propriétaire de choisir :

1. Retoucher `ecran-photo.js`, puis tout relancer (règle 2 de `CLAUDE.md`) ; mes contrôles D55, D78 et D82 à D88 sont prêts à être rejoués.
2. Publier en l'état, en inscrivant N3 et N4 au journal et au plan d'actions, et en écrivant la preuve de la bêta 4.

Dans les deux cas, personne n'a encore vu l'appli sur le téléphone réel. La décision de publier revient au propriétaire du projet.


## 10. Quatrième contrôle (27/12/2026, après les retouches de 22 h 54)

Demandé par la session principale : l'équipe a retouché l'écran photo pour N3 et N4, puis tout relancé. Mêmes règles : je constate, je ne corrige rien. Les chapitres 1 à 9 sont laissés tels qu'ils étaient. Mes nouveaux fichiers portent le préfixe `p4_`.

**Version testée.** Le dossier `app/`, 28 fichiers, empreintes dans `p4_empreintes_app.txt` (empreinte de ce fichier : `d9bb152c4807e7e0109752efcaedf209328ae246da317e5bdd428b63c73ffe26`). Par rapport à `p3_empreintes_app.txt`, deux fichiers ont changé, aucun autre, aucun ajouté ni retiré (G70) :

| Fichier | Modifié (temps universel de la machine) | SHA-256 |
| --- | --- | --- |
| `js/vision/photo.js` | 22 h 54 min 13 s | `e21e689ae437ee3d002faeed98284f959a2ffcaa483c6fa4d79778a9e9479427` |
| `js/ecran-photo.js` | 22 h 54 min 13 s | `40517d5132a0bf8ea2f094c7af67978102789cfc6fc3bcd16cdbb5a014a783aa` |

Mes contrôles ont tourné de 23 h 09 à 23 h 34. À 23 h 34, les empreintes de `app/` étaient toujours les mêmes (G71). La session a redémarré vers 23 h 27 : le script en cours a fini seul à 23 h 32, rien n'a été lancé deux fois.

**Contrôle négatif.** J'ai reconstitué dans `/tmp` le code du troisième contrôle, à partir de ma copie du second passage, et je l'ai vérifié : ses 28 empreintes sont celles de `p3_empreintes_app.txt` (G72). Les mêmes mesures sont donc prises sur trois codes : celui d'aujourd'hui, celui du troisième contrôle, celui du second passage.

**Ce que ce contrôle ne prouve pas.** Comme avant : ni iPhone, ni Safari, ni vraie caméra ; photos de synthèse.

### 10.1 Bilan chiffré

Compté par `p4_bilan.py` sur 17 fichiers de résultats (`p4_bilan_sortie.txt`).

| Lot | Faits | Réussis | Échecs | Constats | Non faits |
| --- | --- | --- | --- | --- | --- |
| A. Matériel, armes (deux armes, par l'écran photo) | 26 | 26 | 0 | 0 | 0 |
| B. Matériel, munitions | 32 | 30 | 0 | 2 | 0 |
| D. Photo, mesure des trous et coups annoncés | 133 | 90 | 6 | 37 | 0 |
| E. Mise à jour bêta 3 → bêta 4 (scénario principal) | 12 | 11 | 0 | 1 | 0 |
| F. Non-régression (parcours, affichage) | 85 | 75 | 2 | 8 | 0 |
| G. Dossier à publier | 23 | 18 | 0 | 5 | 2 |
| H. Mots de l'interface | 14 | 11 | 0 | 3 | 0 |
| **Total** | **325** | **261** | **8** | **56** | **2** |

Les 8 échecs sont les quatre limites connues, inchangées : m7 (4 échecs D06), m9 en sens inverse (D44), m10 (D05), m13 (2 échecs F26). **Aucun défaut nouveau, aucune régression. 0 bloquant, 0 important.**

Lots rejoués : le lot D en entier ; et, parce qu'ils passent par l'écran photo, les deux armes (`p2_lot_a3_deux_armes.py`), les munitions, le scénario principal du passage de version, le parcours et l'affichage du lot F, le lot H. Les lots C, le reste de A, E et F (caméra) n'ont pas été rejoués : leurs fichiers n'ont pas changé d'empreinte.

### 10.2 Ce qui était à vérifier

**1. N3 (amas de trois en ligne plus proposé) : corrigé.**

| Mesure | Code d'aujourd'hui | Code du troisième contrôle | Code du second passage |
| --- | --- | --- | --- |
| Doublés probables jamais proposés par le bouton alors que tous les ronds sont en place (119 cas) | 0 | 2 (les deux amas en ligne) | 0 |
| `amas_9_noir`, « Je ne sais pas », 10 coups : impacts par trou à la fin | 3, 3, 1, 1, 1, 1 : 10 sur 10 | 3, 2, 1, 1, 1, 1 : 9 sur 10 | 3, 3, 1, 1, 1, 1 |
| `amas_5.6_noir`, mêmes gestes | 3, 3, 1, 1, 1, 1 : 10 sur 10 | 3, 2, 1, 2, 1, 1 (doublé sur un trou seul) | 3, 3, 1, 1, 1, 1 |

- D55, D86 et D87, rejoués tels quels : réussis (en échec au troisième contrôle).
- D82 mesurait la règle du troisième contrôle (un impact à moins de 0,8 trou du centre). Cette règle n'est plus celle de l'appli : je l'ai remplacé par une mesure du comportement, D100 (première ligne du tableau).
- Preuves : `p4_n3_n4.py` (D100, D101, contrôle négatif D106), `p4_lot_d_sortie_amas.txt`, `p4_n3_sortie_etapes.txt`.

**2. N4 (cercle vert déplacé après « Annuler ») : corrigé.**

| Mesure | Code d'aujourd'hui | Code du troisième contrôle | Code du second passage |
| --- | --- | --- | --- |
| Un doublé posé puis annulé : liste, trou désigné ou message différents (119 cas) | 0 | 2 | 0 |
| Tous les doublés probables posés puis annulés : liste différente (119 cas) | 0 | 14 | 0 |
| `trois_discrets_9_noir`, 11 coups, un doublé puis « Annuler » : déplacement du cercle | 0,0 mm | 74,1 mm | 0,0 mm |

- D78 et D88, rejoués tels quels : réussis (en échec au troisième contrôle). D83 et D85 sont repris par les deux premières lignes du tableau (D102, D103, D108).
- Contrôle négatif : D107.

**3. N2 n'est pas revenu.** `p3_n2_rond_retire.py` rejoué tel quel : D70 à D77 réussis (17 contrôles : 13 réussis, 0 échec, 4 constats). Tous les ronds retirés, 1 coup annoncé : aucun trou désigné, sur mes 4 cas. Rond retiré du seul trou allongé : ce trou n'est plus désigné, 4 photos sur 4. Cas normal : cercle sur le vrai doublé, bouton, doublé posé, annulable.

**4. Lot D en entier, comparé aux passages précédents** (`p4_comparer.py`).

- Mesures par trou (66 photos, deux conditions, 1368 mesures) : identiques à celles du second passage et à celles du troisième contrôle.
- Relevés par photo (132) : identiques à ceux du second passage. Deux diffèrent du troisième contrôle : sur les deux photos d'amas avec « Je ne sais pas », l'amas en triangle, désigné en premier, est de nouveau dit « sans certitude » (il était « affirmé » au troisième contrôle).
- Verdicts : 265 contrôles comparés au second passage, aucun changé. 285 comparés au troisième contrôle, 5 changés, tous d'échec à réussi : D55, D78, D86, D87, D88.
- Détail du lot D : mesure 2 sur 2 ; bilan 27 réussis, 5 échecs (m7, m10), 14 constats ; gestes 32 réussis, 1 échec (m9), 8 constats ; photos réelles : mêmes chiffres, 6 constats.

**5. Cas limite du trou voisin : je l'ai produit.**

J'ai fabriqué 18 photos de synthèse pour ce cas (`p4_fabriquer_photos_voisin.py`) : une tache (amas de trois en ligne, amas en triangle, doublé à 30 %) et un trou seul sur son côté, à 1,12 à 1,7 calibre de son centre, en 5,6 et 9 mm. Sur chacune, avec deux réglages de taille : je retire tous les ronds de la tache, le voisin garde le sien, j'annonce un coup de plus (`p4_voisin.py`, 36 cas).

- **La tache sans rond est encore désignée dans 5 cas où le voisin est bien séparé** : amas en ligne, « Je ne sais pas », voisin à 1,3 et 1,45 calibre en 5,6 mm ; à 1,15, 1,3 et 1,45 calibre en 9 mm (D90).
- Ce que l'écran dit alors. En 5,6 mm : « Tu annonces 6 coups, je compte 5 impacts : il en manque 1. Le trou entouré en vert est un peu plus grand que les autres, sans certitude : regarde-le avant d'y ajouter une balle. » En 9 mm : « … Le trou entouré en vert est plus grand que les autres : deux balles y sont peut-être passées. » Le cercle est sur l'amas, qui ne porte aucun rond. Le bouton y pose un impact, le voisin garde le sien, puis : « Le compte y est : 6 coups, 6 impacts. », avec 1 impact sur un amas de trois balles (D90b, `p4_D_voisin_voisin_ligne_5.6_130.png`, `p4_D_voisin_voisin_ligne_9_130.png`).
- Dans 5 autres cas, la tache est désignée parce que l'analyse a fondu le voisin dans la tache (voisin à 1,12 à 1,25 calibre) : elle porte alors bien un rond.
- Pas produit : voisin à 1,7 calibre (8 cas, D94) ; amas en triangle ou doublé à 30 % avec un voisin séparé ; taille indiquée (l'amas a ses trois impacts d'emblée, rien n'est désigné).
- Témoin : le rond du voisin retiré aussi, plus rien n'est désigné, 36 cas sur 36 (D93).
- C'est le défaut N2 dans un cas étroit : amas en ligne, taille non indiquée, tous ses ronds retirés par le tireur, un autre trou à moins d'un calibre et demi. Je le classe mineur, limite connue. Elle m'a été annoncée par la session principale ; je ne la trouve écrite ni dans le plan d'actions ni dans le journal (G75).

**6. Dossier : tout ce qui est annoncé est vrai** (`p4_dossier.py`).

- Journal : 55 entrées, la dernière est D55, qui décrit les deux régressions et leur correction (G73).
- Plan d'actions : MD51 y est ; MD50 est complété par mes constats D72b, D73b et A83 (G74).
- La suite de l'équipe a un essai F45, réussi dans son rapport (G76).
- Rapports de l'équipe postérieurs à la dernière modification de `app/` (22 h 54 min 13 s) : suite du navigateur à 23 h 06 min 57 s, 45 sur 45 ; passages à 23 h 07 min 02 s (5 sur 5) et 23 h 07 min 16 s (8 sur 8) (G77). Je n'ai contrôlé que les dates et les totaux.
- `npm test`, lancé par moi : 136 sur 136 (G78).
- Versions cohérentes, liste hors réseau complète, aucun des mots interdits que je connais dans 512 fichiers de texte publics, ce chapitre compris.
- Reste à écrire : `docs/preuve-de-test-1.0.0-beta.4.md` (G79), et la limite du trou voisin dans le plan d'actions.
- Rappel : le nom du cache et `sw.js` n'ont pas changé depuis 18 h 21 (G80).

### 10.3 Ce que je n'ai pas pu faire

Non faits (2) : la suite de l'équipe, ses essais de passage et `npm run banc` (ils écrivent hors de mon dossier) ; nom de famille et nom de club dans les fichiers publics (je ne les connais pas).

Limites :

- Le cas du trou voisin n'est vu que sur ma géométrie : voisin posé sur le côté de l'amas, à quatre distances. Je n'ai pas cherché d'autres dispositions, ni une photo de biais.
- D82, D83 et D85 ne sont pas rejoués à la lettre : leurs mesures sont reprises par D100, D102, D103 et D108.
- Lots C, A (hors deux armes), E (hors scénario principal) et F (caméra) non rejoués : aucun de leurs fichiers n'a changé.
- Chromium seulement ; photos de synthèse seulement.

Ménage : deux serveurs lancés à 23 h 09, sur le port 8093 (processus 1449) et le port 8094 (processus 1450), arrêtés par leur numéro à 23 h 34 ; les deux ports ne répondent plus. Le script resté en arrière-plan au redémarrage (processus 3576, avec son pilote 3577 et son navigateur) a fini seul à 23 h 32 : je n'ai pas eu à l'arrêter. Le serveur du port 8090 (processus 17620) n'a pas été touché. Aucun fichier modifié hors de `essais/contre-essai-1.0.0-beta.4/` et de ce rapport. Aucun site extérieur. Une commande git a été tapée par erreur, une fois : `git status`, en lecture, sur ce dossier, qui n'a pas de dépôt ; elle n'a rien fait. 45 captures `p4_*.png`. Les 18 photos de synthèse du cas voisin et ma copie du code du troisième contrôle sont dans `/tmp`, hors du projet.

### 10.4 Avis

N3 et N4 sont corrigés, avec contrôle négatif sur le code d'avant. N2 tient. Le lot D donne, mesure pour mesure et message pour message, ce qu'il donnait au second passage. Aucun autre contrôle rejoué n'a changé de verdict.

Du côté de l'appli, je ne vois plus rien qui s'oppose à la mise en ligne. Il reste les limites connues, mineures : m7, m9 en sens inverse, m10, m13, et le trou voisin décrit ci-dessus.

Du côté du dossier, il reste à écrire la preuve de la bêta 4 et à inscrire la limite du trou voisin au plan d'actions.

Personne n'a encore vu l'appli sur le téléphone réel. La décision de publier revient au propriétaire du projet.
