# Contre-essai du testeur indépendant : Mouche 1.0 bêta 3 (1.0.0-beta.3)

Fait le 27/12/2026, avant la mise en ligne. Je n'ai pas vu le code s'écrire. Je constate, je ne corrige rien.

Version testée : le dossier `app/` du projet, servi par moi sur `http://127.0.0.1:8093/app/` (et sur `:8094` pour le passage de version). Navigateur : Chromium piloté par Playwright, écran de téléphone 390 × 844, tactile. Mes scripts, mes sorties et 10 captures sont dans `essais/contre-essai-1.0.0-beta.3/`.

**Ce que ce rapport ne prouve pas.** Je n'ai testé ni iPhone, ni Safari, ni vraie caméra, ni vraie optique. Le tir « en direct » est vu avec un film de synthèse injecté à la place de la caméra. Les photos du lot A sont des photos de synthèse. Une simulation n'est pas un résultat de terrain.

## 1. Bilan chiffré

| | Nombre |
| --- | --- |
| Contrôles faits | 156 |
| Réussis | 124 |
| En échec | 19 |
| Constats sans verdict (mesures, comportements à connaître) | 13 |
| Non faits | 5 (liste au chapitre 6) |

Échecs et constats se ramènent à 10 défauts distincts : **0 bloquant, 3 importants, 7 mineurs**. S'y ajoute un écart de dossier (chapitre 4, point 1). Sur les 19 échecs, 4 (les contrôles d'écart de la photo A2) viennent uniquement d'une rotation de 1,7° que ma propre photo contenait (voir A et le défaut I3) : la mesure de l'appli est juste, c'est l'orientation qui ne peut pas être devinée.

Par lot :

| Lot | Faits | Réussis | Échecs | Constats |
| --- | --- | --- | --- | --- |
| A. Photo, justesse | 48 | 32 | 11 | 5 |
| B. Photo, gestes et états | 52 | 42 | 5 | 5 |
| C. Photos réelles | 6 | 5 | 0 | 1 |
| D. Corrections D27 à D32 | 12 | 10 | 2 | 0 |
| E. Non-régression | 25 | 25 | 0 | 0 |
| F. Mise à jour | 7 | 5 | 0 | 2 |
| G. Fichiers à publier, tests du code pur | 6 | 5 | 1 | 0 |

**Avis court.** L'appli n'a aucun défaut bloquant. Sur une photo bien cadrée, bien de face et à l'endroit, l'analyse est juste et l'écran de correction est solide. Elle ne peut pas partir « telle quelle » pour une raison de dossier : le fichier de preuve que le README annonce n'existe pas. Trois défauts importants touchent les photos mal prises (de côté, tournées, ou d'une autre cible). Détail au chapitre 7.

Niveau de confiance : élevé sur les lots B, D, E, F (comportements observés, répétables). Moyen sur le lot A : mes photos de synthèse sont propres, sans flou, sans ombre, sans carton déchiré. Faible sur tout ce qui touche le téléphone réel.

## 2. Résultats par lot

### Lot A. Photo, justesse (photos de ma fabrication)

Photos fabriquées par `fabriquer_photos.mjs` et `fabriquer_photos_obliques.mjs` (cible C50, vérité connue au millimètre). Tolérance d'appariement : la moitié du trou, 3 mm au moins. « Inventé » : impact proposé loin de tout trou.

| Photo | Trouvée | Redressée | Trous visibles proposés | Écart à la vérité | Inventés | Résultat = mon recalcul |
| --- | --- | --- | --- | --- | --- | --- |
| A1 : biais à gauche, 1200 × 1500, trous de 5,6 mm (6 clairs, 2 bruns, 2 sombres sur le clair, 1 brun sur le clair, amas de 3, 1 noir sur noir) | oui, 0,7 s | oui | taille non indiquée : 13 sur 14 (amas : 2 sur 3) ; taille 5,6 indiquée : 14 sur 14 | 0,30 mm au plus, 0,14 en moyenne | 0 | oui : 14 impacts, 287 mm (286,8), 107 sur 140, centre 8,3 mm à droite et 3,1 mm en bas |
| A2 : biais à droite et en haut, ovale penché (cisaillement 6 %), trous de 9 mm, amas de 2, pastille au centre ; en PNG puis en JPEG | oui, 0,7 s | oui | 13 sur 13 une fois la rotation retirée ; amas : 2 sur 2 | brut : 5,0 mm au plus loin du centre ; rotation d'ensemble de 1,72° retirée : 0,21 mm au plus | 1 : le point central de la pastille, proposé sans réserve | oui sur les impacts validés : 14 impacts, 303 mm, 103 sur 140, 1 mouche (la pastille). Score vrai des 13 trous : 93 |
| A3 : biais vers le bas, ovale marqué (cisaillement 12 %, ovalité 1,13), trous de 9 mm, amas de 3 | **non** | | | | | Refus : « La photo est floue. Reprends-la en tenant le téléphone immobile. » La photo est nette |
| A4 : paysage 1600 × 1100, biais double, trous de 5,6 mm (6 clairs, 2 bruns, 2 sombres sur le clair) | oui, 0,6 s | oui | 10 sur 10 | 0,37 mm au plus | 0 | oui : 10 impacts, 208 mm (208,0), 84 sur 100 |

Compléments :

| Contrôle | Résultat |
| --- | --- |
| Trou noir sur le noir (invisible) | Jamais inventé, sur aucune photo. L'écran prévient que ce cas lui échappe |
| Photo gardée avec la série | Oui sur les 4 photos acceptées : image affichée, autant de ronds que d'impacts, mention « d'après une photo », pas de bandeau « simulé » |
| Série retrouvée dans Progression après rechargement | Oui, étiquette « Photo », mêmes valeurs |
| Console, requêtes hors de l'appli | Aucune erreur, aucune requête |
| Photo vraiment vue de côté, à 14° et 19° (ovalité 1,03 et 1,06) | Trouvée, redressée, 10 sur 10, 0,25 mm au plus, groupement 310,7 mm pour 310,6 |
| Photo vue de côté à 22°, 25°, 30°, 37° (ovalité 1,08 à 1,25) | **Refusée, raison « floue »** (défaut I1). Mesuré hors navigateur, puis confirmé dans le navigateur à 30° |
| Taille des trous choisie sur l'écran photo, puis score | Constat : le score reste « compté au centre du trou » (103). Avec des trous de 9 mm il vaudrait 106. La taille choisie ne sert qu'à proposer les impacts |

Les 11 échecs du lot : amas de 3 incomplet sans taille (1), A2 en PNG et en JPEG (8 : la pastille et la rotation de ma photo), A3 refusée (1), point de la pastille (1).

### Lot B. Photo, gestes et états

| Contrôle | Résultat | Détail |
| --- | --- | --- |
| B01 « Annuler » inactif avant tout geste | réussi | |
| B02 toucher un rond le retire | réussi | 14 → 13, le bouton dit « Valider 13 impacts » |
| B03 trois retraits, trois annulations | réussi | mêmes positions, même ordre, « Annuler » redevient inactif |
| B04 annuler quand il n'y a plus rien | réussi | sans effet |
| B05 ajout ramené sur le trou voisin | réussi | toucher à 2,5 mm du trou : posé à 0,24 mm du vrai centre |
| B06 ajout libre (trou noir sur noir) | réussi | posé à 0,29 mm du point touché |
| B07 suite mêlée puis 4 annulations | réussi | retour exact à l'état de départ |
| B08 vue large : marques, retrait, ajout | réussi | 15 marques pour 15 impacts |
| B09 retour à la vue de près | réussi | « 3 hors de cette vue » annoncé |
| B10 retour arrière du navigateur, puis retour | réussi | retouches gardées, « Annuler » encore possible |
| B11 changer la taille des trous | réussi | proposition refaite, retouches effacées ; l'écran le dit avant |
| B12 revenir à « Je ne sais pas » | réussi | |
| B13 rechargement en cours de correction | constat | **le travail est perdu, sans avertissement**. Retour à l'écran de choix. Aucune série fantôme (B14 réussi) |
| B15 « Choisir une autre photo » | réussi | repart de zéro |
| B16 valider trois fois dans le même instant | réussi | 1 seule série |
| B17 double toucher rapide sur « Valider » | réussi | 1 seule série |
| B20 à B22, B24 clavier seul | réussi | ouvrir l'écran, choisir un fichier, retirer (Entrée ou Espace), annuler, vue large, taille, valider |
| B23 clavier : ajouter un impact | **échec** | impossible : la photo n'est pas atteignable au clavier (défaut m5) |
| B30 fichier qui n'est pas une image (texte, faux .jpg, fichier vide) | réussi × 3 | « Je n'arrive pas à lire ce fichier. Choisis une photo. » |
| B32 gros plan (rond coupé ; noir plein cadre) | réussi × 2 | « … Reprends-la d'un peu plus loin. » |
| B32 cible minuscule (rond de 44 px sur 1600) | **échec** | message général « Je ne trouve pas le rond noir… », sans dire de se rapprocher (défaut m4) |
| B33, B34 cible neuve | réussi | 0 impact, « Valider » inactif ; un ajout à la main le rend actif |
| B35 très grande photo 4000 × 3000 | réussi | 1,1 s, 7 sur 7, 0,08 mm au plus |
| B36 photo vue de côté à 19° | réussi | 10 sur 10 |
| B36 photo vue de côté à 30° | **échec** | « La photo est floue… » (défaut I1) |
| B37 photo tournée de 5° et de 90° | constat × 2 | groupement juste, mais le centre du groupement suit l'orientation de la photo (défaut I3) |
| B39 photo d'une cible pistolet 10 m, C50 choisie | **échec** | acceptée, « redressée », 141 impacts proposés (défaut I2) |
| B40 photo d'une C50, pistolet 10 m choisie | **échec** | acceptée, « redressée », 0 impact pour 10 trous (défaut I2) |
| B50 écran de correction à 320 × 568, 390 × 844, 844 × 390 | réussi × 3 | rien ne déborde, photo carrée, gestes au doigt, « Valider » atteignable |
| B50 idem, texte à 200 %, à 320 × 568 et 390 × 844 | réussi × 2 | voir constat ci-dessous |
| B51 à 844 × 390 | constat | photo de 528 px de haut pour 390 px d'écran : il faut faire défiler pour voir le bas de la cible |
| B52 résultat avec photo, 5 tailles | réussi × 5 | rien ne déborde |
| Console sur tout le lot | réussi × 4 | aucune erreur, aucune requête hors de l'appli |
| Photo en paysage | réussi | voir A4 |

Constat sur capture (`B_correction_320x568_texte200.png`) : à 200 % sur 320 px, la liste « Taille des trous » affiche « Je ne sais pas » ; la fin « : estime-la » est coupée.

### Lot C. Photos de vraies cibles (privées : chiffres seulement, aucune capture, aucune copie)

Condition : première utilisation, aucune arme, taille des trous sur « Je ne sais pas ». Je ne juge pas la justesse.

| Photo | Trouvée | Redressée | Impacts proposés | dont à vérifier | Durée | Jusqu'au résultat |
| --- | --- | --- | --- | --- | --- | --- |
| IMG_4235 | oui | oui | 1 | 1 | 0,7 s | oui |
| IMG_4325 | non : « Le rond noir n'est pas en entier sur la photo. Reprends-la d'un peu plus loin. » | | | | 0,1 s | non |
| IMG_4331 | oui | oui | 49 | 30 | 0,7 s | oui |
| IMG_4425 | oui | oui | 38 | 27 | 0,6 s | oui |
| IMG_4434 | oui | oui | 44 | 23 | 0,7 s | oui |
| IMG_4451 | oui | oui | 21 | 5 | 0,7 s | oui |

Aucune erreur de console. Entre la moitié et les deux tiers des impacts proposés sont « à vérifier » sur trois photos : le travail de correction au doigt sera réel.

### Lot D. Corrections D27 à D32

| Défaut | Situation rejouée | Résultat |
| --- | --- | --- |
| D27 | Photo en gros plan, noir plein cadre, puis rond coupé | corrigé : « … Reprends-la d'un peu plus loin. » (2 contrôles) |
| D27 | Caméra, film fixe injecté d'un gros plan (2 cadrages) | corrigé : « Le rond noir sort du cadre. Recule un peu. » (2 contrôles) |
| D27 | Cas « ni trop petite ni trop grosse décidable » (consigne double) | non fait : je n'ai pas su produire ce cas |
| D28 | Gros plan, traits des anneaux de 0,3 à 1,5 mm, trois grossissements | corrigé : refusée dans les 15 cas, rond déclaré hors du cadre (mesuré hors navigateur, non compté au bilan ; 1 cas confirmé dans le navigateur, compté avec D27) |
| D28 | Gros plan, traits de 2,5 mm | **non corrigé** (2 contrôles) : acceptée, la zone du 10 (47 mm réels) est prise pour le rond de 200 mm. Défaut m3 |
| D29 | Onglets, texte à 200 %, 320 × 568 et 390 × 844 | corrigé : 4 noms lisibles en entier, coupés par des traits d'union ; barre de 67 à 108 px ; rien ne déborde, sur les 4 onglets |
| D30 | Accueil | corrigé : « Mouche · version 1.0 bêta 3 », en bas de l'accueil |
| D31 | Recherche du nom du dossier privé dans `app/` | corrigé : aucune occurrence |
| D32 | 5 ouvertures avec des paramètres d'adresse différents | corrigé : 26 fichiers gardés avant, 26 après, aucune entrée avec « ? » |

D33 (essai F14) n'est pas dans ma mission. Mon contrôle E09 rejoue la même situation avec 0,4 s d'attente : réussi.

### Lot E. Non-régression

| Contrôle | Résultat | Détail |
| --- | --- | --- |
| E01 essai sans caméra, cible trouvée seule | réussi | prêt en 1,8 s, aucune saisie |
| E02 cinq tirs, cinq impacts | réussi | écart maximal 1,17 mm |
| E03 annuler, puis nouveau tir | réussi | 5 → 4 → 5 |
| E04 résultat = mon recalcul | réussi | 67 mm (66,95), 44 sur 50, 1 mouche, bandeau « Tir simulé » |
| E05 arme : distance 0 refusée, clics | réussi | dérive 14 clics à gauche, hausse 11 clics en bas, comme mon calcul |
| E06 score avec trous de 9 mm | réussi | 47 (44 au centre du trou) |
| E07 série et arme après rechargement | réussi | |
| E08 Progression, étiquette « Tir simulé » | réussi | |
| E09 série interrompue | réussi | 3 impacts proposés, gardés à l'identique |
| E10 suppression avec confirmation | réussi | |
| E11 console | réussi | rien |
| E12 les 6 cibles | réussi × 6 | 2 tirs comptés, groupement et score égaux à mon recalcul |
| E20 navigateur relancé sans réseau possible | réussi | témoin hors cache : 503 ; l'accueil affiche la bêta 3 |
| E21 sans réseau : série complète | réussi | |
| E22 sans réseau : écran photo de bout en bout | réussi | analyse, retouche, validation, photo gardée |
| E23 sans réseau : rechargement, console | réussi | |
| E30 caméra (film injecté) : cible trouvée, rapprochement | réussi | prête en 2,5 s, 1 rapprochement |
| E31 caméra (film injecté) : 3 tirs, 3 impacts | réussi | écart maximal 2,72 mm |
| E32 caméra (film injecté) : résultat sans bandeau « simulé » | réussi | 98 mm (97,6), 25 sur 30 |
| E33 caméra refusée | réussi | message, « Réessayer », « Essayer sans caméra » |

### Lot F. Mise à jour bêta 2 → bêta 3

La bêta 2 vient du dépôt (`git archive HEAD app`, lecture seule). Les deux versions sont servies l'une après l'autre à la même adresse, avec les en-têtes du site réel. Profil de navigateur gardé sur disque, navigateur fermé entre deux ouvertures.

| Contrôle | Résultat | Détail |
| --- | --- | --- |
| F01 bêta 2 installée, 2 séries tirées, arme indiquée | réussi | 23 fichiers gardés |
| F02 première ouverture après la mise en ligne | constat | l'écran montre encore la bêta 2 ; 2,7 s plus tard la bêta 3 est rangée ; la page ouverte ne change pas seule |
| F03 deuxième ouverture | réussi | bêta 3 à l'écran, 26 fichiers, bouton « Analyser une photo » présent |
| F04 séries de la bêta 2 | réussi | 2 séries, mêmes valeurs, arme et cible gardées |
| F05 une photo analysée s'ajoute | réussi | 3 séries |
| F06 base de données | constat | « tir », version 1, inchangée |
| F07 serveur muet après la mise à jour | réussi | l'appli s'ouvre en bêta 3 avec ses 3 séries |

### Lot G. Fichiers à publier (tout le projet sauf `replica/`)

| Contrôle | Résultat | Détail |
| --- | --- | --- |
| Les deux noms interdits, toute casse | réussi | aucune occurrence en mot entier. La suite de lettres apparaît dans « impact proposé » : ce n'est pas le nom |
| Modèle d'arme réel | réussi | 30 marques et désignations cherchées, dont celles du propriétaire : aucune. Seuls des calibres sont cités |
| Secrets | réussi | aucun. Seul mon ancien script de recherche contient les motifs cherchés |
| Photo privée | réussi | aucun fichier JPEG hors du dossier privé, aucune empreinte commune avec les 6 photos. Les captures F30 à F32 de l'équipe sont des photos de synthèse. Deux documents citent les noms de fichier IMG_… avec des chiffres seulement |
| Le README ne promet rien que je n'aie vu | **échec** | voir chapitre 4 |
| Tests du code pur (`node --test essais/node/*.test.mjs`) | réussi | 98 sur 98, 143 s |
| Nom de famille, nom de club | non fait | je ne les connais pas |

## 3. Défauts

### Bloquant

Aucun.

### Important

**I1. Une photo prise de côté est refusée avec la consigne « La photo est floue ».**
- Reproduire : `node fabriquer_photos_obliques.mjs <dossier>`, convertir `c_oblique_30deg.rgba` en PNG ; accueil > « Analyser une photo » > choisir ce fichier.
- Vu : « La photo est floue. Reprends-la en tenant le téléphone immobile. » La photo est nette.
- Attendu : « La cible est prise trop de biais. Reprends la photo bien en face. » Ce message existe dans l'appli mais ne sort pas.
- Étendue : dès que le rond est ovale de 8 % (photo prise à 22° environ). Jusqu'à 6 % (19°), tout va bien. Le tireur qui reçoit « floue » reprendra la photo du même endroit, sans fin.
- Les photos d'essai de l'équipe ont toutes un rond parfaitement rond (ovalité 1,00) : ce cas n'était pas couvert.

**I2. La photo d'une autre cible que celle choisie est acceptée sans un mot.**
- Reproduire : choisir la C50 ; donner `b_autre_cible_pistolet10.png` (cible pistolet 10 m de synthèse).
- Vu : écran de correction, « Photo redressée d'après les anneaux de la cible », 141 impacts proposés. Les distances seraient fausses d'un facteur 3,4.
- Inverse (cible pistolet 10 m choisie, photo d'une C50) : acceptée, « redressée », 0 impact pour 10 trous visibles.
- Attendu : un refus, ou au moins un avertissement quand les anneaux lus ne collent pas à la cible choisie.
- Portée : erreur du tireur au départ, et 141 ronds se voient. Mais l'appli affirme avoir redressé d'après des anneaux qui ne sont pas ceux du modèle.

**I3. Le haut de la photo est pris pour le haut de la cible, et rien ne le dit.**
- Reproduire : donner `c_tournee_90deg.png` (même cible, tournée d'un quart de tour), valider.
- Vu : centre du groupement « 17 mm à droite et 12 mm en haut ». Vrai sur la cible : 11,7 mm à droite et 17,5 mm en bas. Le groupement (310,6 mm) et le nombre d'impacts (10 sur 10) sont justes.
- Conséquence : une fois l'arme indiquée, le réglage en clics part dans le mauvais sens. L'écran conseille une cible « posée sur un fond clair » : posée sur une table, elle est rarement à l'endroit.
- Attendu : une consigne à l'écran (« le haut de la cible en haut de la photo »), ou pas de réglage en clics pour une série venue d'une photo sans confirmation du sens.
- Les anneaux seuls ne donnent pas le sens : ce n'est pas une erreur de calcul, c'est un silence.

### Mineur

**m1. Le point sombre au centre d'une pastille est proposé comme impact, sans réserve.** Photo A2 : pastille de 24 mm, point central de 8 mm. Vu : 1 impact en (0 ; 0), non pointillé, compté 10 et « 1 mouche ». L'appli voit pourtant la pastille (`infos.pastille` vrai, 24 mm). À confirmer sur une vraie pastille.

**m2. Amas de trois trous de 5,6 mm qui se touchent : 2 proposés sur 3 tant que la taille n'est pas indiquée.** Avec la taille 5,6 : 3 sur 3. Les deux ronds proposés sont en pointillés et l'écran prévient. Défaut léger : rien n'invite à indiquer la taille quand un amas est vu.

**m3. D28 reste ouvert pour des traits d'anneau épais (2,5 mm).** Reproduire : `b_gros_plan_trait_epais.png`. Vu : acceptée, non redressée, échelle fausse d'un facteur 4. Jusqu'à 1,5 mm de trait : refusée, à raison. Je ne sais pas si une vraie cible a des traits aussi épais.

**m4. Cible minuscule sur la photo : le message ne dit pas de se rapprocher.** Reproduire : `b_minuscule.png`. Vu : « Je ne trouve pas le rond noir sur cette photo. Vérifie que la cible est bien « … », entière et bien éclairée. »

**m5. Au clavier seul, on ne peut pas ajouter un impact.** Tout le reste se fait au clavier.

**m6. Recharger la page en cours de correction perd le travail sans avertissement.** Le tir en direct, lui, propose la série interrompue au retour.

**m7. La taille des trous choisie sur l'écran photo ne sert pas au score.** Le résultat dit « Compté au centre du trou » alors que le tireur vient d'indiquer 9 mm. Il doit l'indiquer une seconde fois avec son arme.

Constats sans gravité : photo plus haute que l'écran en paysage (B51) ; libellé de la liste coupé à 200 % sur 320 px ; ronds de 12 px à 390 px de large (les pointillés se distinguent mal sur ma capture, à voir sur le téléphone).

## 4. Écarts avec CLAUDE.md, le README et le journal

1. **Le README et CLAUDE.md renvoient à `docs/preuve-de-test-1.0.0-beta.3.md`. Ce fichier n'existe pas.** La règle fondamentale (point 3) le demande à chaque livraison. Le rapport brut de l'équipe existe (`essais/rapport-1.0.0-beta.3.json`, 35 essais sur 35).
2. Le README cite `.github/workflows/pages.yml` et CLAUDE.md cite `.claude/agents/` : absents de ce dossier de travail. Le premier existe dans le dépôt.
3. README : « la photo est redressée d'après les anneaux ». Vrai jusqu'à 19° environ. Au-delà, refus avec une mauvaise raison (I1). Le commentaire de `app/js/ecran-photo.js` annonce un rond accepté « plus ovale qu'en direct » : je ne l'ai pas observé.
4. CLAUDE.md : « messages d'erreur qui disent quoi faire ». I1 dit de faire autre chose que ce qu'il faut ; m4 ne dit pas de se rapprocher.
5. Journal, D28 « corrigé » : vrai pour des traits fins, pas pour des traits de 2,5 mm (m3).
6. Journal, D27 : la consigne « qui couvre les deux cas » n'est sortie dans aucun de mes essais.
7. `docs/essai-analyse-photos.md` donne d'autres nombres d'impacts proposés que les miens sur les photos réelles (par exemple 38 contre 49, 55 contre 44, 31 contre 21). Les conditions diffèrent : le document suppose un calibre, mon essai part de « Je ne sais pas », comme un premier lancement. Les deux séries de chiffres ne se contredisent pas, mais le tireur verra les miens.
8. README : « Caméra arrière en direct ». Vu seulement avec un film injecté.

## 5. À ajouter à la liste d'essais terrain (téléphone réel)

1. « Choisir ou prendre une photo » : l'iPhone propose-t-il l'appareil photo et la photothèque ? Une photo au format d'origine de l'iPhone est-elle lue ?
2. Photo de 12 puis de 48 millions de points : durée, mémoire, appli qui se ferme ou non. Mon essai s'arrête à 4000 × 3000.
3. Photo prise téléphone debout puis couché : arrive-t-elle dans le bon sens ?
4. Cible posée de travers sur une table : sens du centre du groupement (I3).
5. Vraie cible photographiée à 20° puis 30° de côté : message affiché (I1).
6. Agrandir avec deux doigts, toucher un trou précis, retirer un rond de 12 px du doigt ; les pointillés se voient-ils ?
7. Vraie pastille de visée : son point central est-il proposé comme impact (m1) ?
8. Sur une vraie cible comptée à la main : trous manqués, trous en trop, amas.
9. Mode avion après installation sur l'écran d'accueil : écran photo compris.
10. Passage bêta 2 → bêta 3 sur le téléphone : deuxième ouverture, séries gardées.

## 6. Ce que je n'ai pas couvert

Non faits (5) :
1. Nom de famille et nom de club dans les fichiers publics : je ne les connais pas.
2. La suite complète de l'équipe (`essais/navigateur/test_appli.py`) : elle écrit hors de mon dossier. J'ai refait les contrôles à ma façon.
3. `npm run banc` : il écrit hors de mon dossier.
4. Mise à jour sans fermer le navigateur (même session) : pas le temps.
5. D27, consigne « qui couvre les deux cas » : cas non reproduit.

Hors de ma portée : iPhone, Safari, vraie caméra, vraie optique, écartement de deux doigts, format de photo d'origine de l'iPhone. Non regardés : thème sombre, lecteur d'écran réel, justesse sur les photos réelles (nombre de trous inconnu), photos floues ou mal éclairées de synthèse.

Budget : dépassé. Les lots A, B, D, E ont été faits d'abord, puis C, F, G en entier.

Ménage : mes deux serveurs (ports 8093 et 8094) sont arrêtés, par leur numéro de processus. Aucun fichier modifié hors de `essais/contre-essai-1.0.0-beta.3/` et de ce rapport. Aucune commande git qui écrit. Aucun site extérieur appelé. 10 captures PNG, aucune vidéo, aucune image des photos privées.

## 7. Avis

**Cette version peut-elle être mise en ligne telle quelle ? Non, mais de peu, et pas à cause d'un défaut bloquant.**

1. Ce qui manque pour respecter les règles du projet : `docs/preuve-de-test-1.0.0-beta.3.md`, annoncé par le README, n'existe pas.
2. Ce que je conseille de traiter avant, parce que c'est court et que cela évite de tromper le tireur : I1 (mauvaise consigne) et I3 (une phrase à l'écran sur le sens de la cible, ou pas de réglage en clics sans confirmation).
3. Ce qui peut attendre, inscrit au plan d'actions : I2, m1 à m7.

Ce qui marche et que j'ai vu : l'analyse d'une photo bien cadrée (0,4 mm au plus sur mes photos, aucun impact inventé hors pastille), les gestes de correction, la validation unique, le hors-ligne, la mise à jour depuis la bêta 2 sans perte de série, et toute la non-régression (25 sur 25).

La décision de publier revient au propriétaire du projet.

## 8. Contre-essai des corrections D34 à D38

Second passage, le 27/12/2026, après cinq corrections faites d'après ce rapport. Toujours la 1.0.0-beta.3, toujours pas en ligne. Les chapitres 1 à 7 décrivent l'état d'avant ces corrections et ne sont pas réécrits.

Mêmes moyens et mêmes limites : Chromium, 390 × 844, photos de synthèse de ma fabrication (`fabriquer_photos_d34_d38.mjs`, 23 photos, plus 6 versions floutées). Ni iPhone, ni Safari, ni vraie caméra. Scripts et sorties : `lot_h_*` dans mon dossier, 2 captures de plus (12 en tout).

### 8.1 Bilan chiffré de ce passage

| | Faits | Réussis | Échecs | Constats |
| --- | --- | --- | --- | --- |
| D34 (I1) photo de côté, photo floue | 17 | 14 | 1 | 2 |
| D35 (I3) sens de la cible, quart de tour | 20 | 19 | 0 | 1 |
| D36 (I2) autre cible | 7 | 5 | 1 | 1 |
| D37 (m1) pastille | 9 | 5 | 4 | 0 |
| D38 (m7, m4) taille des trous et score, cible minuscule | 8 | 7 | 0 | 1 |
| Non-régression rapide | 4 | 4 | 0 | 0 |
| **Total** | **65** | **54** | **6** | **5** |

Non fait : la suite de l'équipe (`test_appli.py`, citée par le journal pour F30 à F32), parce qu'elle écrit hors de mon dossier. Son rapport du jour dit 35 sur 35 ; je ne l'ai pas rejoué.

Trois contrôles de D35 ont d'abord échoué par la faute de mon script, pas de l'appli. Deux rotations étaient lancées avec une arme de 5,6 mm restée en mémoire sur des trous de 9 mm. L'avertissement de console venait de mes propres lectures de pixels. Je les ai refaits proprement : réussis. Ils sont comptés une fois, avec le résultat de la reprise.

### 8.2 D34 : photo prise de côté

| Photo | Résultat |
| --- | --- |
| Vue à 19° | acceptée, redressée, 10 trous sur 10, 0,25 mm au plus |
| Vue à 22°, 25°, 30°, 37° | « La cible est prise trop de biais. Reprends la photo bien en face. » |
| Vue à 30° autour de l'autre axe | même consigne |
| Ma photo A3 (ovale penché de 13 %) | même consigne |
| Vue à 45° | **échec** : « Le rond noir n'est pas en entier sur la photo. Reprends-la d'un peu plus loin. » Le rond est pourtant entier |
| De face, nette | acceptée, 10 sur 10, 0,21 mm |
| De face, flou léger (2 px) | acceptée, redressée, 10 sur 10, 0,60 mm |
| De face, flou de 4 px | acceptée, non redressée, 10 sur 10, 0,73 mm (voir 8.4) |
| De face, flou de 8, 16 et 30 px | « La photo est floue. Reprends-la en tenant le téléphone immobile. » |
| De face, bougé de 25 px | « La photo est floue… » |

**Corrigé.** Plus aucune photo de côté ne reçoit « floue », et une photo vraiment floue reçoit toujours « floue ». Reste le cas extrême à 45°, où la consigne dit de reculer.

### 8.3 D35 : le sens de la cible

| Contrôle | Résultat |
| --- | --- |
| Conseil avant la photo | réussi : « Le haut de la cible en haut de la photo. » |
| Rappel sur l'écran de correction, bouton | réussi : « … Le haut de l'image est pris pour le haut de la cible : si elle est de travers, tourne-la. » ; bouton « Tourner d'un quart de tour » |
| Cible le haut à gauche : 1 quart de tour | réussi : 0 trou sur 10 à sa vraie place avant, tous après, 0,21 mm au plus |
| L'image tourne avec les ronds | réussi : la photo est claire sous le trou vrai après rotation (clarté 40 avant, 234 après) |
| Retouches faites avant de tourner | réussi : l'impact ajouté en (20 ; 50) se retrouve en (−50,2 ; 19,9) ; le rond retiré reste retiré |
| « Annuler le dernier geste » après un quart de tour | réussi : l'ajout disparaît, puis l'impact retiré revient à 0,19 mm de sa vraie place |
| Toucher près d'un trou après rotation | réussi : ramené à 0,12 mm du trou |
| Changer la taille des trous après rotation | réussi : 10 sur 10, la photo reste tournée |
| Cible tête en bas : 2 quarts ; le haut à droite : 3 quarts | réussi × 2 : 10 sur 10, 0,21 mm |
| 4 quarts de tour | réussi × 2 : retour exact au départ |
| Résultat | réussi : « 12 mm à droite et 17 mm en bas ». Vérité : 11,7 à droite, 17,5 en bas. Au premier passage : « 17 mm à droite et 12 mm en haut » |
| Photo gardée | réussi : gardée dans le sens tourné, les trous clairs sont sous leurs ronds |
| Mention sous le réglage | réussi : « Le sens du réglage suppose que le haut de la cible était en haut de la photo. » Absente d'une série tirée en direct |
| Réglage en clics | réussi : dérive vers la gauche, hausse vers le haut, comme attendu pour un groupement à droite et en bas |
| Rotation en vue large, retour arrière puis retour du navigateur | réussi |
| Trois boutons sous la photo à 320 × 568 | réussi : rien ne déborde, aucun libellé coupé |
| Console, sans mes sondes | réussi : rien |
| Un quart de tour seul peut-il être annulé ? | constat : non. « Annuler le dernier geste » reste inactif ; il faut trois autres quarts de tour |

**Corrigé.** L'appli ne devine toujours pas le sens : elle le demande, le rappelle et donne le moyen de le corriger. À confirmer au stand avec une vraie cible posée de travers.

### 8.4 D36 : photo d'une autre cible

| Cible choisie | Photo donnée | Ce que dit l'écran | Verdict |
| --- | --- | --- | --- |
| C50 | pistolet 10 m | rappel de la cible ; « Beaucoup de marques. Vérifie que la cible choisie est la bonne… » (141 marques) ; mais toujours « redressée » | prévenu |
| C50 | carabine 50 m | rappel ; « Les anneaux lus ne collent pas à la cible… Vérifie que c'est la bonne cible. » | prévenu |
| C50 | carabine 300 m | refusée : rond pas en entier (vrai sur ma photo) | refusé |
| pistolet 10 m | C50 | rappel seulement ; « redressée » ; 0 impact pour 10 trous | **non détecté** |
| carabine 50 m | C50 | rappel ; « Les anneaux lus ne collent pas… » | prévenu |
| carabine 300 m | C50 | rappel ; les deux alertes (140 marques) | prévenu |

**Corrigé en partie**, comme le journal l'annonce. Ce qui reste non détecté :
1. Photo d'une C50 quand « Pistolet 10 m » est choisie : aucun avertissement. Seul le rappel du nom de la cible peut alerter. Les deux cibles ont des proportions voisines.
2. Photo d'une cible pistolet 10 m quand la C50 est choisie : l'alerte ne tient qu'au nombre de marques. Les anneaux sont jugés conformes. Avec moins de 60 marques, rien ne préviendrait. Je n'ai pas su fabriquer ce cas.

Effet de bord du nouveau texte : une photo un peu floue (4 px) de la **bonne** cible n'est pas redressée, et l'écran dit alors « Les anneaux lus ne collent pas à la cible « … »… Vérifie que c'est la bonne cible. » La cause est le flou, pas la cible. Les impacts restent justes (0,73 mm).

### 8.5 D37 : pastille

| Photo | Résultat |
| --- | --- |
| Pastille de 24 mm au centre, point sombre de 8 mm | réussi : le point n'est plus proposé ; 6 trous sur 6 autour |
| Vrai trou de 5,6 mm dans la pastille, à côté du point | réussi : proposé à 0,06 mm, avec ou sans taille indiquée (2 contrôles) |
| Vrai trou de 9 mm dans la pastille, qui mord sur le point | **échec** : proposé à 3,2 mm du vrai centre, sans pointillés |
| Vrai trou de 9 mm au centre exact de la pastille | **échec** : non proposé, même avec la taille 9 mm indiquée (2 contrôles). Un toucher l'ajoute au bon endroit (réussi) |
| Pastille de 20 mm sur le carton clair, hors du noir | **échec** : pastille non reconnue, 3 impacts proposés dessus, tous en pointillés, hors de la vue de près |

**Corrigé pour le cas signalé.** Trois limites nouvelles ou restantes, toutes mineures. La deuxième est le revers de la correction : un tir en plein centre de la pastille n'est plus proposé.

### 8.6 D38 : taille des trous et score, cible minuscule

| Contrôle | Résultat |
| --- | --- |
| « Je ne sais pas », aucune arme | réussi : 43 sur 60, « Compté au centre du trou. » |
| 9 mm choisi sur l'écran photo, aucune arme | réussi : 45 sur 60 (mon recalcul : 45 avec 9 mm, 43 au centre) ; la mention « centre du trou » disparaît |
| Après rechargement et dans la liste | réussi : même score |
| Arme indiquée ensuite : son calibre l'emporte | réussi sur deux photos : 5,6 mm choisi puis arme en 9 mm, 69 puis 70 sur 90, comme mes recalculs |
| Cible minuscule (rond de 44 px) | réussi : « … entière, bien éclairée et assez grande sur la photo. » |
| Rond de 120 px sur 1600 | constat : acceptée, redressée |

**Corrigé.** Le message parle de la taille ; il ne dit pas mot pour mot de se rapprocher.

### 8.7 Non-régression rapide

| Contrôle | Résultat |
| --- | --- |
| Photo de biais normale jusqu'au résultat | réussi : 9 trous sur 9, 0,24 mm au plus ; 287 mm (286,8), 68 sur 90 |
| Tir en direct sans caméra, 3 tirs, résultat | réussi : 1,22 mm au plus ; 35 mm (35,1), 25 sur 30 ; bandeau « simulé » |
| Deux séries dans Progression, console | réussi : aucune erreur, aucune requête hors de l'appli |
| Console pendant les compléments | réussi |

### 8.8 Défauts après ce passage

Bloquant : aucun. Important : aucun.

Corrigés : I1 (D34), I3 (D35), m1 pour le cas signalé (D37), m4 et m7 (D38).

I2 est ramené à mineur : l'écran rappelle la cible, cinq cas sur six sont prévenus ou refusés, le cas restant est écrit au journal.

Mineurs, nouveaux :
- **n1.** Photo vue à 45° : la consigne dit de reculer au lieu de se mettre en face. Reproduire : `oblique_45deg`.
- **n2.** Un vrai trou au centre exact d'une pastille n'est plus proposé, même taille indiquée. Reproduire : `pastille_trou_au_centre`. Il s'ajoute d'un toucher.
- **n3.** Un trou de 9 mm qui mord sur le point de la pastille est posé à 3,2 mm du vrai centre, sans pointillés. Reproduire : `pastille_trou_dedans`.
- **n4.** Une pastille collée hors du noir n'est pas reconnue : 3 impacts en pointillés dessus. Reproduire : `pastille_10mm_hors_noir`.
- **n5.** Photo un peu floue de la bonne cible : l'écran invite à vérifier la cible (8.4).
- **n6.** Le quart de tour ne s'annule pas avec « Annuler le dernier geste ».

Mineurs du premier passage, non retestés et que je tiens pour ouverts : m2 (amas sans taille indiquée), m3 (traits d'anneau de 2,5 mm), m5 (ajout au clavier), m6 (rechargement en cours de correction).

Écart de dossier, toujours là : `docs/preuve-de-test-1.0.0-beta.3.md`, annoncé par le README et CLAUDE.md, n'existe pas à l'heure de ce passage.

### 8.9 Avis après ce passage

**Côté appli, je n'ai plus d'objection à la mise en ligne.** Les deux défauts qui pouvaient tromper le tireur (mauvaise consigne, réglage dans le mauvais sens) sont corrigés et vérifiés. Ce qui reste est mineur et se corrige du doigt ou se voit à l'écran.

Deux conditions, qui ne sont pas des défauts de l'appli :
1. Écrire `docs/preuve-de-test-1.0.0-beta.3.md` avant de publier, ou retirer le renvoi du README.
2. L'accord du propriétaire du projet.

À porter à l'essai terrain : cible posée de travers puis tournée dans l'appli, photo prise à 25° de côté, vraie pastille avec et sans trou dedans.

Niveau de confiance : élevé sur D35 et D38 (mesures exactes, répétées). Moyen sur D34, D36 et D37 : tout repose sur des photos de synthèse, nettes et sans ombre. Ménage : mon serveur (port 8093) est arrêté par son numéro de processus ; rien de modifié hors de mon dossier et de ce chapitre.
