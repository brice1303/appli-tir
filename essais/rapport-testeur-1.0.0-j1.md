# Rapport du testeur indépendant : Tir, jalon 1 (version 1.0.0-j1)

Date : 27 décembre 2026. Testeur : agent indépendant, qui n'a pas vu le code s'écrire.
Rien n'a été corrigé ni modifié dans `app/`. Le fichier `essais/navigateur/test_appli.py` de l'auteur n'a été ni lu ni réutilisé.

## 0. Ce qu'il faut retenir

1. Aucun défaut bloquant sur le parcours principal. Les calculs (groupement, écart, clics, score) sont exacts sur tout ce que j'ai recalculé.
2. Quatre défauts importants, quinze mineurs. Le plus gênant : de faux impacts en tir simulé quand on touche « Tirer un coup » très vite.
3. La vraie caméra n'est pas prouvée. J'ai fait passer le chemin « caméra » avec une vidéo de synthèse injectée dans Chromium : il marche. Ce n'est pas un essai de stand.
4. Durée réelle du contre-essai : environ 50 minutes (11 h 55 à 12 h 45 UTC), pas les 20 visées.
5. Aucun fichier de `app/` n'a changé pendant le contre-essai (dernière modification : 11 h 49, avant mon premier essai).

## 1. Moyens

1. Chromium 158 sans tête, piloté par Playwright (Python). Format par défaut : 390 × 844, tactile, densité 2, langue fr-FR.
2. Appli servie par le serveur déjà en place : `http://localhost:8090/app/`. Je ne l'ai ni lancé ni arrêté.
3. Observation par `window.tir.etat()` et par lecture de l'écran. IndexedDB lu en lecture seule.
4. Recalculs indépendants en Python à partir de `verite` (tir simulé) ou de la vérité de mes vidéos (chemin caméra).
5. Caméra : mire d'essai de Chromium (`--use-fake-device-for-media-stream`), puis trois vidéos de synthèse fabriquées par moi (`--use-file-for-fake-video-capture`) : cible C50 dessinée, trous à des instants et positions connus.
6. Tout est dans `essais/contre-essai-1.0.0-j1/` : scripts `e1` à `e7`, résultats `*.json`, captures `*.png`. Les trois vidéos (290 Mo) ont été supprimées après usage ; `generer_video.py`, `generer_video2.py` et `generer_video3.py` les refabriquent à l'identique.

Bilan chiffré : 333 vérifications automatiques exécutées, 281 réussies, 33 en échec, 17 constats sans verdict, 2 non concluantes (outil du testeur mal écrit, voir 2.10). S'y ajoutent 50 passes de tir en rafale pour mesurer une fréquence.

Trois reclassements faits à la lecture, par honnêteté : D5b (mon essai visait la mauvaise cible ; l'appli a bien choisi celle qui avait le focus, compté réussi), C1 « 12abc » (le champ refuse les lettres, c'est le navigateur ; compté constat), E4b (attente personnelle hors cahier des charges ; compté constat).

## 2. Ce qui a été testé, point par point

Légende : réussi, échec, constat (observé, pas de verdict), non testé.

### 2.1 Première ouverture et choix de la cible (cahier des charges, point 1)

| Vérification | Résultat | Preuve |
|---|---|---|
| Première ouverture : écran « Ta cible » | réussi | e1, 1.1 |
| Six cibles, dans l'ordre attendu | réussi | e1, 1.2 |
| C50 du catalogue = cahier des charges (zones 50 à 500 mm, mouche 25 mm) | réussi | e1, 1.3 |
| Choix gardé après rechargement | réussi | e1, 1.7 |
| « Changer de cible » depuis l'accueil, cible en cours cochée, bouton Retour | réussi | e3, C4a |
| `#/essai` et `#/direct` sans cible choisie : renvoi au choix | réussi | e1, 1.4 et 1.5 |
| Attribut `aria-pressed` valide à la première ouverture | échec | D5l, défaut M11 |

### 2.2 Accueil (point 2)

| Vérification | Résultat | Preuve |
|---|---|---|
| Cible choisie, « Tirer en direct », « Essayer sans caméra » | réussi | e1, 2.1 |
| L'essai est annoncé comme simulé (accueil, bandeau de tir, résultat, étiquette dans la liste) | réussi | e1, 2.2, 5.6, 6.1 |
| « Dernière série » absente sans série, présente ensuite | réussi | e1, 2.3 et 2.4 |

### 2.3 Écran de tir (point 3)

| Vérification | Résultat | Preuve |
|---|---|---|
| Cible trouvée sans saisie, comptage démarré seul, en 1,3 à 1,5 s (simulé, six cibles) | réussi | e3, C6 |
| Consigne « Tire quand tu veux. » | réussi | e1, 3.2 |
| Centre et échelle justes (rond noir mesuré 200,0 mm pour 200) | réussi | e1, 3.3 |
| 5 tirs simulés, 5 impacts, à moins de 1 mm de la vérité | réussi | e1, 3.4 et 3.5 |
| Les six cibles : 5 sur 5 comptés, écart maximal 0,27 à 0,98 mm | réussi | e3, C6 |
| « Annuler » retire le dernier impact ; il n'est pas recompté (4 s d'attente) ; le tir suivant porte le bon numéro | réussi | e1, 3.7 à 3.9 |
| « Terminer » garde la série et ouvre le résultat | réussi | e1, 3.10 |
| « Terminer » sans impact : rien gardé, message clair | réussi | e2, B5j |
| Croix avec impacts : trois choix, chacun fait ce qu'il dit | réussi | e2, B4j, B13a à B13d |
| Croix sans impact : quitte tout de suite | réussi | e2, B13e |
| Série de 15 tirs au rythme normal, trois graines : 15 sur 15, groupement à 0,6 mm près | réussi | e2, B3 |
| 10 touchers au même instant : 10 impacts | réussi | e2, B2a |
| 10 touchers à 180 ms d'écart : 10 impacts | échec | e2, B2b, défaut I1 |

### 2.4 Cible introuvable et « Placer à la main » (point 4)

| Vérification | Résultat | Preuve |
|---|---|---|
| Mire sans cible : consigne « Je ne vois pas la cible… », pas de comptage, « Terminer » désactivé | réussi | e5, E1b et E1d |
| « Placer à la main » proposé à 6,0 s | réussi | e5, E1c |
| Consignes « centre » puis « bord », cible placée au bon rayon | réussi | e5, E1f et E1h |
| Bord touché sur le centre : message d'erreur lisible | échec | e7, G1, défaut M6 |
| Après placement sur une image animée : aucun faux impact en 6 s, consigne « L'image bouge, j'attends. » par moments | constat | e5, E1i |
| Résultat d'une série placée à la main (mention « cible placée à la main ») | non testé | aucun impact compté sur la mire, donc pas de série |

### 2.5 Résultat (point 5)

| Vérification | Résultat | Preuve |
|---|---|---|
| Groupement = plus grand écart recalculé (67 affiché, 66,94 vrai) | réussi | e1, 5.1 et 5.2 |
| Nombre d'impacts | réussi | e1, 5.3 |
| Score sans calibre, au centre du trou (44 sur 50, 1 mouche) | réussi | e1, 5.4 |
| Score avec calibre .22, bord = centre moins 2,8 mm (46 sur 50) | réussi | e1, 5.11 |
| Phrase du centre du groupement (« 24 mm à droite et 20 mm en haut ») | réussi | e1, 5.5 |
| Clics 1/4 de minute à 25 m (1,818 mm) : 13 à gauche, 11 vers le bas | réussi | e1, 5.10 |
| Clics 0,1 milliradian à 25 m (2,5 mm) | réussi | e1, 5.13 |
| 24 combinaisons : 6 valeurs de clic × 10, 25, 50, 300 m | réussi | e3, C2 |
| Sens : groupement à droite, dérive vers la gauche ; en haut, hausse vers le bas | réussi | e1, 5.10 ; e3, C2 |
| Arme jamais demandée avant le résultat ; gardée ensuite | réussi | e1, 5.7 et 5.12 |
| Mention « Tir simulé : ce n'est pas un résultat de stand. » | réussi | e1, 5.6 |
| Série en direct (vidéo injectée) : pas de mention « simulé » | réussi | e5, E3g, E3i, E3j |
| Six cibles : groupement et score affichés = recalcul | réussi | e3, C6 |
| Un seul impact : « Il faut au moins 2 impacts. », réglage donné avec « peu sûr » | réussi | e6, F3b et F3d |
| Cas « Rien à toucher : ton groupement est centré. » et « Pas de réglage à proposer. » | non testé | pas obtenus avec le tir simulé, qui vise à côté exprès |

### 2.6 Tracé du résultat (demande 3)

| Vérification | Résultat | Preuve |
|---|---|---|
| Coordonnées du tracé = positions des impacts (x à droite, y vers le bas) | réussi | e1, 5.8 |
| Contrôle par l'image : pastilles de la capture de tir et de la capture du résultat, même disposition, sans retournement (écart maximal 0,15 mm) | réussi | captures `e1_04_avant_terminer.png` et `e1_05_resultat.png` |
| Chemin caméra : côté de chaque impact conforme à la vidéo (droite/gauche, haut/bas) | réussi | e5, E3e |

### 2.7 Séries gardées et Progression (point 6)

| Vérification | Résultat | Preuve |
|---|---|---|
| Stockage dans IndexedDB (base `tir`), rien dans localStorage ni dans les cookies | réussi | e1, 6.4 |
| Série listée, rouvrable, toujours là après rechargement | réussi | e1, 6.1 à 6.3 |
| Suppression avec confirmation ; « Garder la série » ne supprime rien | réussi | e1, 6.5 à 6.7 |
| Suppression puis retour arrière : « Cette série n'existe plus. » | réussi | e1, 6.8 |
| Aucune requête hors de `localhost:8090` sur tous les parcours ; aucun lien externe dans les fichiers livrés | réussi | e1 (69 requêtes) ; e6, F2a |
| Score de la liste = score du détail après avoir indiqué l'arme | échec | e3, C4g, défaut M2 |

### 2.8 Série interrompue (point 7)

| Vérification | Résultat | Preuve |
|---|---|---|
| Rechargement en plein tir (4 impacts) : l'accueil propose de garder ou d'effacer | réussi | e2, B5a |
| Pas de bouton de tir tant que la série attend ; `#/essai` et `#/direct` écrits à la main renvoient à l'accueil | réussi | e2, B5b et B5c |
| « Voir le résultat » garde la série, avec sa cible d'origine même si la cible a changé entre-temps | réussi | e2, B4e et B5e |
| « Effacer » : rien gardé, boutons de tir rendus | réussi | e2, B4l et B4m |
| Tout annuler puis recharger : pas de série interrompue | réussi | e2, B5i |
| Singulier « 1 impact gardé » | réussi | e6, F3f |
| Page fermée (et non rechargée) en plein tir | non testé | même mécanisme attendu, pas exécuté |

### 2.9 Sans réseau (point 8)

| Vérification | Résultat | Preuve |
|---|---|---|
| Service worker actif après la première visite | réussi | e6, F1a |
| Les 23 fichiers de `app/` sont dans le cache ; liste de `sw.js` = fichiers livrés | réussi | e6, F1b et F2c |
| Réseau coupé : rechargement, relance dans une nouvelle page, parcours complet, Progression, arme, adresse avec paramètre | réussi | e6, F1c à F1g |
| Réseau coupé : « Tirer en direct » ouvre la caméra (mire) | réussi | e6, F1h |
| Manifeste : nom, plein écran, icônes 180, 192 et 512 aux bonnes tailles | réussi | e6, F2b |
| Passage d'une version à la suivante (ancien cache remplacé) | non testé | il faudrait modifier l'appli, ce que je n'ai pas le droit de faire |
| Premier lancement sans réseau (message « catalogue ») | non testé | pas exécuté |

### 2.10 Onglets et règles d'écriture (points 9 et 10)

| Vérification | Résultat | Preuve |
|---|---|---|
| Quatre onglets ; Matériel et Minuteur disent « Pas encore construit dans cette version. » | réussi | e1, 9 |
| Boutons d'action principale à 56 px sur 15 tailles d'écran | réussi | e4, D1 |
| Clavier : focus visible partout (contour 3 px), ordre logique, Entrée et Espace agissent | réussi | e4, D5a à D5e |
| Feuilles : focus piégé, Échap ferme, focus rendu au bouton d'origine, étiquettes des champs | réussi | e4, D5f à D5j |
| Contraste des textes, 106 textes mesurés, thème clair et thème sombre du système | réussi | e4, D3 |
| Animations réduites : plus aucune animation | réussi | e4, D4 |
| Erreurs de caméra : sept cas, tous en français, sans jargon, avec « Réessayer », « Essayer sans caméra », « Retour » | réussi | e5, E2 |
| Erreurs de caméra : le message dit quoi faire | échec pour 2 messages sur 5 | e5, E2, défaut M7 |
| Mots techniques : recherche automatique | non concluant | mon outil relevait du code, pas des textes (F3h, F3i) |
| Mots techniques, fautes, pluriels : relecture à la main de tous les textes des écrans | réussi, avec les remarques M5, M8 à M10, M13 | lecture de `app.js`, `camera.js`, `base.js`, `bilan.js` et des écrans |

### 2.11 Tailles d'écran (point 11)

| Vérification | Résultat | Preuve |
|---|---|---|
| Aucun débordement horizontal, 9 écrans × 15 tailles (320 × 568 à 1920 × 1080, portrait et paysage) | réussi | e4, D1 |
| « Terminer » visible sans défiler : 320 × 568, 360 × 640, 390 × 844, 430 × 932, 667 × 375, 844 × 390, 932 × 430, 768 × 1024, 1440 × 900, 1920 × 1080 | réussi | e4, D1 |
| « Terminer » visible sans défiler : 1024 × 768, 1280 × 720, 1366 × 768, 1280 × 800 | échec | e4, D1, défaut I3 |
| « Terminer » visible sans défiler : 568 × 320 | échec | e4, D1, défaut M3 |
| Feuilles entières à l'écran sur les 15 tailles | réussi | e4, D1 |
| Rotation en plein tir : série gardée, « Terminer » visible, pas de faux impact | réussi | e7, G3 |

### 2.12 Tentatives de casse (demande 2)

| Tentative | Résultat | Preuve |
|---|---|---|
| Deux fois « Terminer » (même instant, puis double toucher) : une seule série | réussi | e2, B1a et B1b |
| Double toucher sur « Garder et voir le résultat » : une seule série | réussi | e2, B13f |
| « Annuler » 6 fois pour 2 impacts | réussi | e2, B13g |
| « Tirer un coup » puis « Terminer » 0 à 220 ms après : pas de série fantôme | réussi | e2, B12 |
| Retour arrière pendant le tir, avec et sans impact, feuille ouverte ou non | réussi | e2, B4b, B4c, B4d, B4k |
| Retour arrière depuis le résultat | échec | e2, B4g, défaut I2 |
| Rechargement à chaque étape | réussi | e2, B5 |
| Changement de cible alors que des séries existent | réussi | e3, C4b à C4e |
| Adresses écrites à la main, 11 cas | réussi pour 10, échec pour 1 | e3, C3, défaut M4 |
| Feuille de l'arme : vide, négatif, 0, 0.99, 1, 1000, 1001, texte, 1e3, 25.5, nombre énorme | réussi | e3, C1 |
| Feuille de l'arme : virgule (« 25,5 », « 0,5 ») | échec | e3, C1 ; e7, G2, défaut M1 |
| Feuille de l'arme : touche Entrée | échec | e3, C1, défaut M12 |
| Deux onglets ouverts en même temps | échec sur un cas | e3, C5b, défaut M14 |
| Zoom du texte à 200 % et zoom de page à 200 % | échec | e4, D2, défaut M15 |
| Écran très étroit (195 px) | échec | e4, D2b, défaut M15 |
| Mode sombre du système | réussi (l'appli reste claire, textes lisibles) | e4, D3 |
| Réduction des animations | réussi | e4, D4 |

### 2.13 Chemin « caméra » avec vidéo de synthèse (demande 5)

Ce sont des vidéos dessinées par moi, propres et bien éclairées. Elles prouvent que le chemin « caméra » du code tourne. Elles ne prouvent rien sur une vraie caméra.

| Vérification | Résultat | Preuve |
|---|---|---|
| Vidéo 1 : cible trouvée sans saisie en 1,4 s ; centre à 0,5 px, rayon à 0,1 px, échelle à 0,03 % | réussi | e5, E3a et E3b |
| Vidéo 1 : 5 trous de 9 mm, 5 impacts, à moins de 0,6 mm, dans l'ordre | réussi | e5, E3c et E3d |
| Vidéo 1 : « Annuler » en direct, trou non recompté ; résultat = recalcul (114 mm, 35 sur 40) | réussi | e5, E3f et E3h |
| Vidéo 2 : secousses brèves et secousse entretenue de 2,5 s : 2 impacts vrais, aucun faux, deux passes | réussi | e5b, E4a |
| Vidéo 2 : cible décalée de 6 px pour de bon : aucun message, aucun faux impact | constat | e5b, E4b ; la suite (impacts bien placés après le décalage) n'est pas testée |
| Vidéo 3 : rafale de 10 trous à 180 ms d'écart avec secousses : 10 sur 10, aucun faux, trois passes | réussi | e5c, E5 |
| Caméra relâchée en quittant (croix et retour arrière) | réussi | e7, G4 |
| Consignes « coupée », « trop petite », « de travers », « floue », « Ne bouge plus » | non testé | jamais apparues avec mes vidéos |
| Rapprochement automatique quand la cible est petite à l'image | non testé | ma cible occupait déjà 42 % de la largeur |
| Bouton « La cible a bougé ? Recadrer » | non testé | jamais apparu |

## 3. Défauts

### 3.1 Bloquants

Aucun trouvé.

### 3.2 Importants

**I1. Faux impacts en tir simulé quand on touche « Tirer un coup » très vite.**
1. Étapes : ouvrir `http://localhost:8090/app/?graine=7`, choisir la C50, « Essayer sans caméra », attendre « Tire quand tu veux. », toucher « Tirer un coup » 10 fois à 180 ms d'écart.
2. Attendu : 10 impacts.
3. Vu : 11 à 16 impacts sur 6 passes sur 6 avec la graine 7 (1 sur 2 à 150 ms). Les faux impacts tombent sur les traits des anneaux, à gauche et à droite du rond noir (25, 125, 150, 175 mm du centre). La consigne reste « Tire quand tu veux. ». Résultat affiché : groupement 300 mm pour 68 mm vrais.
4. Fréquence : 0 passe sur 19 avec 17 autres graines à 180 ms. Aucun faux impact à 220 ms d'écart et plus (20 passes), ni sur 15 tirs au rythme normal.
5. Même essai, variante : un impact manque (9 sur 10) dans 7 passes sur 39 à 300 ms d'écart ou moins. À 500 ms et plus : 12 passes sur 12 justes.
6. Portée, à dire franchement : je ne l'ai reproduit qu'en tir simulé. Mes vidéos de synthèse secouées, sur le chemin caméra, n'ont donné aucun faux impact (5 passes). Le risque au stand n'est ni établi ni écarté.
7. Pourquoi important : sans `?graine`, la graine est tirée au hasard ; un premier utilisateur qui tapote vite dans la démonstration peut tomber dessus, et rien ne le prévient.
8. Captures : `e2c_faux_impacts_g7_180ms_2.png`, `e2c_faux_impacts_g7_180ms_2_resultat.png`. Données : `e2b_rafale.json`, `e2c_rafale_repetee.json`, `e2d_rafale_graines.json`.

**I2. Le retour arrière depuis le résultat relance un tir sans le demander.**
1. Étapes : tirer 3 coups simulés, « Terminer », puis bouton retour du navigateur.
2. Attendu : l'accueil, ou rien.
3. Vu : l'écran de tir se rouvre et une nouvelle série démarre (« Tire quand tu veux. », 0 impact). Deux tirs puis « avancer » : on revoit l'ancien résultat, et l'accueil annonce ensuite « Série interrompue : 2 impacts gardés ».
4. Exécuté en tir simulé seulement. En direct, l'historique est construit de la même façon, donc la caméra se rouvrirait : non exécuté.
5. Capture : `e2_b4g_retour_depuis_resultat.png`.

**I3. Sur un écran d'ordinateur courant, « Terminer » est hors de l'écran pendant le tir.**
1. Étapes : fenêtre 1366 × 768 (ou 1024 × 768, 1280 × 720, 1280 × 800), lancer un tir simulé.
2. Attendu (point 11) : « Terminer » visible sans défiler.
3. Vu : la page fait 916 px de haut. « Terminer » et « Annuler » sont entre 844 et 900 px ; « Tirer un coup » aussi sous le bord à 768 px. Il faut défiler, et la croix sort alors par le haut.
4. Sans effet sur un téléphone. C'est le cahier des charges qui n'est pas tenu.
5. Captures : `e4_1366x768_tir.png`, `e4_1280x800_tir.png`.

**I4. L'arme est unique : la changer réécrit le réglage et le score de toutes les séries déjà tirées.**
1. Étapes : deux séries gardées. Sur la série 1, « Modifier mon arme », passer la distance de 25 à 50 m. Ouvrir la série 2.
2. Attendu : la série 2 garde le réglage de l'arme avec laquelle elle a été tirée.
3. Vu : la série 2 passe de « Dérive : 39 clics » à « Dérive : 20 clics ». Changer le calibre change de même le score des anciennes séries. Le champ `distance_m` gardé dans les séries est vide (`null`) quand l'arme a été indiquée après le premier tir, ce qui est le parcours normal.
4. Limite de conception du jalon 1 plus que faute de code. Elle touche tout tireur qui a deux armes ou deux distances : à lui dire avant l'essai.

### 3.3 Mineurs

**M1. Distance avec une virgule : « 25,5 » devient 255 m, sans message.** Étapes : résultat, « Indiquer mon arme », taper `25,5` dans la distance, « Enregistrer ». Attendu : 25,5 m. Vu : le champ affiche `255`, la feuille se ferme, 255 m est gardé (« 0,5 » donne 5 m). Vu dans Chromium sans tête, y compris lancé avec `--lang=fr-FR`. Incertain sur iPhone : Safari en français accepte en principe la virgule dans ce type de champ. À vérifier au clavier de l'iPhone (essai terrain 13). Conséquence si le défaut existe aussi là-bas : clics faux d'un facteur 10.

**M2. Le score de la liste et celui du détail ne sont pas d'accord.** Étapes : deux séries tirées sans arme ; indiquer l'arme (9 mm) sur la seconde ; ouvrir Progression. Vu : la première série est listée « 43 points » ; ouverte, elle affiche « 46 sur 50 » ; la liste se corrige seulement après cette ouverture.

**M3. En 568 × 320 (petit téléphone couché), l'image est déformée et « Terminer » est coupé.** Vu : l'image de la cible fait 248 × 280 px, le rond noir devient ovale ; « Terminer » et « Annuler » dépassent de 20 px sous l'écran. À partir de 667 × 375, tout est bon. Capture : `e4_568x320_tir.png`.

**M4. Adresse `#/serie/%E0%A4%A` : écran « Un souci » avec « URI malformed ».** Attendu : « Cette série n'existe plus. ». Vu : un message en anglais, technique, plus une erreur en console. Capture : `e3_c3_adresse___serie__e0_a4_a.png`.

**M5. Les consignes parlent d'un zoom que l'appli n'offre pas.** « Recule ou dézoome. », « Rapproche-toi ou zoome. », « Zoome si tu peux : les impacts sont petits à l'image. » Aucun réglage de zoom n'existe à l'écran. La dernière s'affiche même en tir simulé (carabine 300 m), où il n'y a rien à zoomer. Capture : `e3_c6_carabine-300m_tir.png`.

**M6. « Placer à la main » : le message d'erreur disparaît en 49 ms.** Étapes : mire sans cible, « Placer à la main », toucher le centre, retoucher le même point. Vu : « Touche le bord du rond noir, pas son centre. » s'affiche 49 ms, puis revient « Touche maintenant le bord du rond noir. ». Illisible.

**M7. Deux messages de caméra ne disent pas quoi faire.** « Aucune caméra trouvée sur cet appareil. » et « Ce navigateur ne donne pas accès à la caméra en direct. » Les boutons proposent bien une suite, mais la phrase s'arrête au constat.

**M8. « Tracé des 1 impacts sur la cible ».** Texte de remplacement du tracé avec un seul impact (lu par les lecteurs d'écran).

**M9. Série interrompue : la phrase dit « Garde-la ou efface-la », le bouton dit « Voir le résultat ».** Les deux mots ne se répondent pas.

**M10. « Tu ne le feras qu'une fois. »** Sur le premier écran, alors que « Changer de cible » existe juste après. Petite contradiction.

**M11. `aria-pressed="null"` sur les six cibles à la première ouverture.** Valeur invalide ; elle devrait être `false`.

**M12. La touche Entrée n'enregistre pas la feuille de l'arme.** Après avoir tapé la distance, Entrée ne fait rien ; il faut atteindre « Enregistrer ».

**M13. Message de secours du service worker : « Hors ligne : cette ressource n'est pas en cache. »** Deux mots techniques, et rien à faire. Visible seulement si un fichier manque au cache : cas non provoqué.

**M14. Deux onglets : une série peut être gardée deux fois.** Étapes : onglet 1 en plein tir (3 impacts) ; onglet 2 ouvre l'accueil, voit « Série interrompue », touche « Voir le résultat » ; l'onglet 1 tire encore 2 coups et termine. Vu : deux séries (3 et 5 impacts), les 3 premiers impacts en double.

**M15. Texte à 200 % : écran de tir et feuille « Quitter » cassés.** Méthode : taille de police de base doublée (390 × 844 et 320 × 568), puis zoom de page à 200 % (écran équivalent 195 × 422). Vu : « Terminer » passe sous l'écran et dépasse à droite ; dans la feuille « Quitter », les boutons sortent à droite et « Continuer la série » ne peut plus être touché ; l'onglet « Minuteur » dépasse de 6 px. Captures : `e4_texte200_390x844_tir.png`, `e4_texte200_390x844_feuille_quitter.png`. Réserve : c'est une simulation ; le réglage de taille de texte d'iOS n'agit pas exactement ainsi (essai terrain 14).

### 3.4 Constats sans verdict

1. Pas de thème sombre : l'appli reste claire quand le système est en sombre. Textes lisibles dans les deux cas.
2. Quatre cibles sur six portent « Dimensions à confirmer » (carabine 10 m, pistolet 10 m, carabine 50 m, carabine 300 m). C'est honnête, mais le score sur ces cibles n'est pas garanti.
3. Dans la feuille « Quitter », le premier bouton à recevoir le focus est « Garder et voir le résultat ».
4. La liste de Progression ne nomme pas la cible ; seul le petit dessin la distingue.
5. La feuille de l'arme présélectionne « .22 LR » et « 1/4 de minute d'angle » : un tireur en 9 mm qui valide sans regarder aura un score compté en .22.
6. Supprimer une série laisse sa « séance » du jour dans la base (invisible à l'écran ; lu dans IndexedDB).
7. Un second onglet annonce « Série interrompue » pour une série en cours dans le premier.

## 4. Ce que je n'ai pas pu tester ici

1. Vraie caméra, vraie optique, vraie cible en carton, lumière réelle. Tout le chemin « caméra » a tourné sur des vidéos dessinées.
2. Vrai iPhone et Safari : autorisation de la caméra, objectif choisi, mise au point, installation sur l'écran d'accueil, vibreur, écran maintenu allumé.
3. Adresse en https : la caméra et le service worker l'exigent hors de `localhost`. L'appli n'est publiée nulle part ; je n'ai rien publié.
4. Appli mise en arrière-plan, écran verrouillé ou appel entrant en pleine série.
5. Mémoire du téléphone pleine, navigation privée, effacement des données par Safari après une longue inactivité.
6. Mise à jour d'une version à la suivante.
7. Lecteur d'écran (VoiceOver).
8. Les consignes et fonctions listées « non testé » en 2.4, 2.5, 2.8, 2.9 et 2.13.

## 5. Essais terrain, à faire sur le téléphone du client

Tous « à tester au stand » tant que ce n'est pas fait.

1. Ouvrir l'appli en https dans Safari, l'ajouter à l'écran d'accueil, la relancer en mode avion.
2. Autoriser la caméra ; refuser, puis réautoriser dans les réglages : le message guide-t-il assez ?
3. Quel objectif l'iPhone choisit-il ? La mise au point se fait-elle sur la cible ? À quelle distance du carton la cible est-elle trouvée, seule, puis derrière une lunette d'observation ?
4. Vraie C50 à 25 m : temps jusqu'à « Tire quand tu veux. », au soleil, à l'ombre, sous néon, cible un peu de travers.
5. Cinq coups lents en .22, puis en 9 mm : compte juste ? Impacts qui se touchent ? Impact dans le blanc ?
6. Cinq coups rapides (2 secondes) : faux impacts ou impacts manquants (défaut I1) ?
7. Voisins qui tirent, table qui vibre, vent sur le carton, ombre qui passe, mouche : faux impacts ?
8. « Annuler » sur un vrai trou : n'est-il pas recompté ?
9. Groupement affiché contre groupement mesuré au pied à coulisse. Aucune précision en millimètres ne doit être annoncée avant cette mesure.
10. Appliquer les clics donnés et retirer : le groupement revient-il au centre ? Le sens écrit correspond-il aux tourelles de sa visée ?
11. Verrouiller l'écran, recevoir un appel, changer d'appli en pleine série : la série interrompue est-elle proposée au retour ?
12. Trente minutes de tir : chauffe, batterie, écran qui reste allumé, téléphone tourné en paysage sur son pied.
13. Taper « 25,5 » au clavier de l'iPhone dans la distance : 25,5 ou 255 (défaut M1) ?
14. Taille du texte d'iOS agrandie : « Terminer » reste-t-il visible (défaut M15) ?
15. Geste de retour (balayage depuis le bord) sur l'écran de résultat : la caméra se rouvre-t-elle (défaut I2) ?
16. Lisibilité de l'écran de tir en plein soleil.
17. Les séries sont-elles toujours là après une semaine sans ouvrir l'appli ?

## 6. Avis franc

1. Acceptable pour un premier essai sur le téléphone du client : oui, à condition de le présenter comme un essai et non comme une appli prête pour le stand. Confiance : moyenne.
2. Ce qui est solide : le parcours « trois gestes » tient, les calculs sont justes, les séries sont gardées, le hors-ligne marche, les doubles touchers et les rechargements ne cassent rien, les messages sont en français clair.
3. Ce qui me retient de dire « oui » sans réserve :
   1. Rien ne prouve que la vraie caméra d'un iPhone trouve une vraie cible. C'est le cœur de l'appli et c'est le seul point que je ne peux pas juger.
   2. I1 peut gâcher la première démonstration en tir simulé. À corriger, ou au moins à connaître, avant de mettre l'appli entre ses mains.
   3. I4 est à dire au client avant qu'il change d'arme.
   4. Il faut une adresse en https pour l'essai sur téléphone. Cette publication est une décision du client, pas la mienne.
4. I3 et les mineurs ne gênent pas un premier essai sur téléphone.

## 7. Résumé

1. 333 vérifications automatiques : 281 réussies, 33 en échec, 17 constats, 2 non concluantes. Plus 50 passes de tir en rafale.
2. Défauts : 0 bloquant, 4 importants, 15 mineurs.
3. Premier : faux impacts en tir simulé avec des touchers à 150 à 180 ms d'écart (graine 7 : 6 passes sur 6), résultat faux sans avertissement.
4. Deuxième : le retour arrière depuis le résultat relance un tir sans le demander.
5. Troisième : « Terminer » hors de l'écran sur un ordinateur de 768 à 800 px de haut ; le point 11 n'est pas tenu.
6. Quatrième : changer l'arme réécrit le réglage et le score des séries passées.
7. Calculs, stockage, hors-ligne, série interrompue, clavier, contrastes : conformes.
8. Chemin caméra : réussi sur vidéos de synthèse seulement. Vraie caméra, iPhone, Safari, stand : non testés, 17 essais terrain listés.
9. Avis : acceptable pour un premier essai encadré sur le téléphone, pas pour un usage de stand.

## 8. Contre-essai des corrections

Fait le 27 décembre 2026, de 13 h 12 à 13 h 30 UTC environ, sur `app/` corrigé (fichiers modifiés entre 12 h 45 et 13 h 05 : `app.js`, `base.js`, `camera.js`, `appli.css`, `index.html`, `sw.js`). Aucun fichier de l'appli modifié par moi. Les sections 0 à 7 décrivent l'état d'avant les corrections et ne sont pas réécrites.

### 8.1 Moyens

1. Mes essais e1 à e7 rejoués tels quels, en versions `r_e1` à `r_e7` (seuls changements : 0,8 s entre deux tirs simulés, attente « 1e3 » passée en refus, essai D5b réparé).
2. Vérifications nouvelles : `r_nouveau.py` (retour arrière, arme par série, distance, textes, deux onglets, stockage absent, cadre) et `r_n1b_rafale.py` (rafale).
3. Vidéo de synthèse n° 1 refabriquée pour le chemin caméra, puis supprimée.
4. Résultats : `essais/contre-essai-1.0.0-j1/r_*.json`, sorties `r_sortie_*.txt`, captures `r_*.png`.

Bilan chiffré : 381 vérifications exécutées, 348 réussies, 10 en échec, 16 constats, 7 non concluantes.

Deux reclassements, par honnêteté :
1. Les 7 non concluantes sont des fautes de mon outillage, rejouées autrement : 5 passes de rafale lancées avec un clic que Playwright retarde tant que le bouton est annoncé occupé (remplacées par 10 passes en vrais touchers), et l'essai du cadre fait d'abord depuis la même origine, où la caméra reste permise (refait depuis une autre origine).
2. e1, 6.8 (« retour arrière après suppression ») attendait l'ancien écran « Cette série n'existe plus. ». Le retour reste maintenant sur la liste. C'est mieux : compté réussi.

### 8.2 Les 33 vérifications en échec, rejouées

| Défaut | Vérifications d'origine | Maintenant | Preuve |
|---|---|---|---|
| I1 faux impacts en rafale simulée | B2b | réussi | r_n1b : 10 passes, 10 appuis à 60, 100, 150 ou 180 ms, graines 7, 3, 11, 2040. 1 à 3 tirs acceptés, écarts de 800 à 933 ms, tous comptés, aucun faux |
| I2 retour arrière depuis le résultat | B4g | réussi | r_e2 ; N2a à N2g ; N2h en direct avec vidéo injectée (caméra relâchée, pas rouverte) |
| I3 « Terminer » hors écran sur ordinateur | D1 × 8 (1024 × 768, 1280 × 720, 1366 × 768, 1280 × 800) | réussi × 8 | r_e4 : « Terminer » entre 632 et 768 px, image carrée de 348 à 428 px |
| M3 568 × 320 : image ovale, « Terminer » coupé | D1 × 2 | réussi × 2 | r_e4 : image 264 × 264, « Terminer » de 172 à 216 px |
| M1 virgule dans la distance | C1 « 25,5 », C1 « 0,5 », G2 × 2 | réussi × 4 | r_e3, r_e7 ; plus 10 saisies limites (N4), toutes conformes |
| M12 Entrée dans la feuille de l'arme | C1 Entrée | réussi | r_e3 |
| M4 adresse de série abîmée | C3 | réussi | r_e3 : « Cette série n'existe plus. », console vide |
| M2 score de la liste et du détail | C4g | réussi | r_e3 ; N3d et N3h |
| M14 deux onglets | C5b | réussi | N7c : une série, 5 impacts ; N7d, N7e |
| M11 `aria-pressed` | D5l | réussi | r_e4 : `false` |
| M6 message de « Placer à la main » | E1g, G1 | réussi × 2 | r_e5, r_e7 : « Touche le bord du rond noir, pas son centre. Touche de nouveau le bord. », encore affiché à la fin de ma mesure (1,4 s) |
| M7 messages de caméra | E2 × 3 | réussi × 3 | r_e5 : « … Ouvre l'appli sur ton téléphone, ou essaie sans caméra. », « … Ouvre l'appli dans Safari ou Chrome. » |
| M8 « Tracé des 1 impacts » | F3c | réussi | r_e6 |
| M15 texte à 200 % | D2 × 6 | échec × 6 | r_e4, voir 8.4 |

Total : 27 passent, 6 échouent encore (toutes sur M15).

Corrections vérifiées qui n'avaient pas de vérification en échec :

| Défaut | Maintenant | Preuve |
|---|---|---|
| I4 arme unique | réussi | N3f, N3g, N3i, N3k : modifier l'arme de B ne change ni A ni C ; `distance_m` écrite (25 et 50) ; ligne « Calculé pour : … » présente ; tenu après rechargement |
| M5 consignes de zoom | réussi | N6b, N6d : plus de « zoom » à l'écran ni dans les textes de `app.js` |
| M9 « Garde-la » et bouton | réussi | N6c : bouton « Garder et voir le résultat » |
| M10 « Tu ne le feras qu'une fois. » | réussi | N6a : « Tu pourras en changer plus tard. » |
| M13 message du service worker | réussi à la lecture seulement | N6e : texte lu dans `sw.js` ; le cas n'a pas été provoqué |
| Stockage indisponible | réussi | N9a à N9c, deux façons de le rendre indisponible : avertissement sur l'accueil, parcours complet en mémoire |
| Appli dans un cadre sans droit caméra | réussi | N9d à N9f : « La caméra n'est pas disponible dans cet aperçu. Elle fonctionne quand l'appli est ouverte à sa propre adresse, dans Safari ou Chrome. » |
| Limite du détecteur écrite | réussi | `docs/essai-terrain.md`, ligne 43 |

### 8.3 Régressions cherchées

1. Parcours principal e1 : 47 sur 47 (après le reclassement de 6.8). Calculs, clics, score, tracé, Progression, suppression : inchangés.
2. Casse e2 : 36 réussies, 0 échec, 3 constats. Doubles touchers, rechargements, série interrompue, série de 15 tirs : tenus.
3. Limites e3 : 56 réussies, 0 échec. Les 24 combinaisons de clics, les six cibles, les adresses, le changement de cible : tenus.
4. Caméra e5 : 38 réussies, 0 échec. Mire, sept erreurs, vidéo de synthèse (5 trous, moins de 0,6 mm) : tenus.
5. Hors-ligne et manifeste e6 : 18 réussies, 0 échec. Rotation, caméra relâchée e7 : 7 sur 7.
6. Non relancé : les vidéos secouées et la rafale sur le chemin caméra (e5b, e5c). Les fichiers de `js/vision/` n'ont pas changé depuis.

**Une régression trouvée. R1 : en paysage sur téléphone, « Terminer » et « Tirer un coup » font 44 px de haut.**
1. Étapes : fenêtre 844 × 390 (ou 568 × 320, 667 × 375, 932 × 430), lancer un tir simulé.
2. Attendu (point 10) : 56 px au moins pour l'action principale.
3. Vu : 44 px sur les quatre tailles. Avant les corrections, ces boutons faisaient 56 px, et « Terminer » tenait déjà à l'écran en 667 × 375, 844 × 390 et 932 × 430.
4. La place ne manque pas : en 844 × 390, « Terminer » finit à 216 px sur 390. Capture : `r_e4_844x390_tir.png`.
5. Gravité : mineure, mais le paysage sur un pied est une position probable au stand.

### 8.4 Ce qui reste à corriger ou a été mal corrigé

1. **M15, corrigé en partie.** Tenu : l'écran de tir ne déborde plus en largeur, et tous les boutons de la feuille « Quitter » se touchent. Pas tenu :
   1. Texte à 200 % en 320 × 568 et zoom de page à 200 % : l'écran de résultat déborde (page de 374 px pour 320, de 235 px pour 195 ; ce sont les blocs de mesures).
   2. Le libellé du dernier onglet dépasse de 7 px en 390 × 844 et de 16 px en 320 × 568.
   3. « Terminer » reste sous l'écran à 200 % (986 px pour 844 de haut). Ce point n'est pas dans le cahier des charges.
   4. L'annonce « rien ne déborde » n'est donc pas confirmée. Même réserve qu'avant : c'est une simulation de la taille de texte.
2. **R1**, ci-dessus.
3. **I1 : le défaut du détecteur est contourné, pas corrigé.** C'est dit dans `docs/essai-terrain.md`. Le tir simulé ne peut plus le montrer ; le stand reste le seul juge.
4. **Arme : deux comportements à connaître** (constats, pas des échecs) :
   1. La première arme indiquée est donnée à toutes les séries qui n'en avaient pas. La série A, tirée avant, est passée de 25 à 27 points et porte « 9 mm » (N3c). Si elle a été tirée avec une autre arme, il faut la corriger à la main.
   2. Modifier l'arme d'une ancienne série change l'arme proposée à la série suivante : la série D a pris l'arme que je venais de donner à B (N3j). La ligne « Calculé pour : … » le montre, mais rien ne le signale.
5. **`VERSION` de `sw.js` est restée `tir-1.0.0-j1`** alors que six fichiers ont changé. La règle du projet demande de la changer à chaque livraison. Sans conséquence si la version d'avant n'a jamais été ouverte sur le téléphone.
6. **Avertissement en console** quand on enregistre l'arme sans stockage : « Form submission canceled because the form is not connected ». Aucun effet vu dans Chromium. Non vérifié dans Safari.
7. **Toujours non testé :** tout ce que listent les sections 4 et 5, et le passage d'une version à la suivante.

### 8.5 Avis après corrections

1. Les quatre défauts importants sont levés à l'écran : I2, I3 et I4 corrigés, I1 contourné.
2. Treize mineurs sur quinze corrigés et confirmés ; M13 confirmé à la lecture seulement ; M15 à moitié.
3. Une régression mineure (R1).
4. L'avis de la section 6 tient, en mieux : acceptable pour un premier essai encadré sur le téléphone. La vraie caméra reste le point non prouvé. Confiance : moyenne.

### 8.6 Résumé du contre-essai

1. 381 vérifications : 348 réussies, 10 en échec, 16 constats, 7 non concluantes (mon outillage, rejouées autrement).
2. Sur les 33 échecs d'origine : 27 passent, 6 échouent encore, toutes sur M15.
3. Confirmées : I1 (contournement), I2, I3, I4, M1 à M12, M14, et les deux ajouts (stockage absent, cadre). M13 : lu, pas provoqué.
4. En échec : M15, corrigé en partie (résultat qui déborde à 200 % en 320 px, libellé d'onglet, « Terminer » sous l'écran).
5. Régression : R1, boutons de 44 px au lieu de 56 en paysage sur téléphone.
6. À connaître : première arme donnée aux séries sans arme ; arme d'une ancienne série modifiée = arme de la série suivante ; `VERSION` de `sw.js` inchangée.
7. Aucune régression sur les calculs, le stockage, le hors-ligne ni le chemin caméra en vidéo de synthèse.
