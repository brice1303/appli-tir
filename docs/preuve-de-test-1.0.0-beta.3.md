# Preuve de test : version 1.0.0-beta.3

Écrite le 27/12/2026 à 17:55 par `python3 essais/ecrire_preuve.py`, à partir de ce qui a réellement tourné. Rien n'est recopié à la main.

## Bilan

- Tests du code pur : 100 réussis sur 100.
- Essais dans un vrai navigateur : 35 réussis sur 35, le 2026-12-27, sur http://localhost:8090/app/.
- Épreuves du TAR comparées au règlement : contrôles : 40 ; écarts : 0.
- Contrastes de la charte : 26 pairs, 0 failing AA.
- Essais à l'adresse réelle : 35 réussis sur 35, le 2026-12-27, sur https://brice1303.github.io/appli-tir/.
- Passage d'une version déjà installée à celle-ci, dans un navigateur qui a déjà l'ancienne : depuis appli-tir-0.2.2, 5 étapes réussies sur 5 ; depuis mouche-1.0.0-beta.2, 5 étapes réussies sur 5.
- Contre-essai du testeur indépendant sur cette version : `essais/rapport-testeur-1.0.0-beta.3.md`. Avant lui, contre-essai complet, en deux passages, sur la préversion 1.0.0-j1 : `essais/rapport-testeur-1.0.0-j1.md`.
- Photos de vraies cibles (repérage, redressement, impacts proposés) : chiffres dans `docs/essai-photos-reelles.md` et `docs/essai-analyse-photos.md`. Le nombre réel de trous n'y est pas connu : ce n'est pas une mesure de justesse du comptage.
- Essai sur le téléphone réel, au stand : **non fait**. Liste dans `docs/essai-terrain.md`.

## Ce que cette preuve ne couvre pas

- Aucun essai sur un vrai iPhone, dans Safari, ni avec une vraie caméra devant une vraie cible.
- L'essai « caméra » utilise un film produit par le simulateur, présenté au navigateur comme une caméra.
- Les résultats du banc sont des résultats de simulation, pas de terrain.

## Matrice : une fonction, un essai

| N° | Fonction | Ce qui est attendu | Résultat | Constat | Preuve |
| --- | --- | --- | --- | --- | --- |
| F01 | Première ouverture | L'appli demande de choisir une cible ; les 6 cibles à zones du catalogue sont proposées | réussi | 6 cibles proposées dès l'ouverture, sans autre question | `essais/captures/F01_choix_cible.png` |
| F02 | Choisir sa cible | La cible choisie s'affiche sur l'accueil et reste choisie après rechargement | réussi | C50 choisie, retrouvée après rechargement, sans repasser par le choix | `essais/captures/F02_accueil.png` |
| F03 | Changer de cible | Depuis l'accueil, on change de cible ; la cible en cours est cochée ; le retour ne change rien | réussi | cible en cours cochée, retour sans effet, passage de la C50 à la carabine 50 m | rapport d'essai |
| F04 | Mise en route sans réglage | En essai sans caméra, la cible est trouvée seule et le comptage démarre, sans aucune saisie ni aucun pointage | réussi | cible trouvée et comptage prêt en 1.6 s, deux touchers en tout (cible déjà choisie, puis « Essayer »), centre à 1.0 px, échelle à 0.0 % | `essais/captures/F04_cible_trouvee.png` |
| F05 | Comptage des impacts en direct | 5 tirs simulés donnent 5 impacts, chacun à moins de 2 mm de sa position vraie | réussi | 5 impacts pour 5 tirs, écart maximal 1.20 mm, aucun impact en trop après 1,5 s | `essais/captures/F05_cinq_impacts.png` |
| F06 | Annuler le dernier impact | Le dernier impact est retiré ; le bouton disparaît quand il n'y en a plus ; un nouveau tir est compté ensuite | réussi | 2 impacts, puis 1, puis 0 ; bouton masqué à 0 ; le tir suivant porte le numéro 1 | rapport d'essai |
| F07 | Résultat : groupement et centre du groupement | Les valeurs affichées égalent, à 2 mm près, celles calculées à part sur les positions vraies des tirs | réussi | groupement 53 mm (vrai 52.9), centre à 30 mm à droite et 26 mm en haut (vrai 29.9 et 26.2) | `essais/captures/F07_resultat.png` |
| F08 | Score estimé | Le score affiché égale celui recalculé à part, sans calibre puis avec le calibre indiqué | réussi | 43 sur 50 sans calibre, 46 sur 50 avec un calibre de 9 mm : égaux au recalcul | rapport d'essai |
| F09 | Réglage en clics | Après avoir indiqué son arme une fois, l'appli donne les clics et leur sens ; ils égalent le recalcul ; une distance nulle est refusée avec un message | réussi | distance 0, « 12abc », « 0,5 », 1001, vide, « 1e3 » et −5 refusées (« Indique une distance entre 1 et 1000 mètres. ») ; « 25,5 » comprise et Entrée enregistre ; 1/4 MOA à 25 m : dérive 17 clics vers la gauche, hausse 15 clics vers le bas ; 0,1 mrad : dérive 12 clics ; arme gardée après rechargement | `essais/captures/F09_arme_refus.png` |
| F10 | Série gardée | La série terminée est gardée toute seule : on la retrouve sur l'accueil, dans Progression, et identique après rechargement | réussi | série retrouvée à l'identique après rechargement, listée dans Progression avec l'étiquette « Tir simulé », et rappelée sur l'accueil | `essais/captures/F10_progression.png` |
| F11 | Supprimer une série | La suppression demande confirmation ; « Garder la série » ne supprime rien ; « Supprimer » l'efface pour de bon | réussi | confirmation demandée ; refus sans effet ; suppression définitive, confirmée après rechargement | rapport d'essai |
| F12 | Quitter une série en cours | Avec des impacts, quitter propose trois choix : continuer, garder et voir le résultat, quitter sans garder | réussi | les trois choix font ce qu'ils disent ; sans impact, on quitte sans question | `essais/captures/F12_quitter.png` |
| F13 | Terminer sans impact | Rien n'est gardé et l'appli le dit | réussi | retour à l'accueil avec « Aucun impact compté : rien n'a été gardé. », aucune série créée | rapport d'essai |
| F14 | Série interrompue | Si l'appli est rechargée en plein tir, les impacts comptés sont proposés au retour ; on peut les garder ou les effacer ; une nouvelle série ne les écrase pas | réussi | rechargement en plein tir : 3 impacts proposés, gardés à l'identique ; second brouillon effacé sans toucher à la série gardée ; adresse directe bloquée tant que le brouillon attend | `essais/captures/F14_serie_interrompue.png` |
| F15 | Les six cibles du catalogue | Pour chacune : cible trouvée seule, 2 tirs comptés et placés, résultat affiché | réussi | 2 tirs comptés sur chacune, écart maximal : carabine-10m (0.2 px), pistolet-10m (0.6 px), c50 (1.5 px), pistolet-vitesse-25m (0.3 px), carabine-50m (0.5 px), carabine-300m (0.2 px) | `essais/captures/F15_pistolet_vitesse.png` |
| F16 | Caméra : cible trouvée, rapprochement automatique, tirs comptés | Un film de cible est présenté à l'appli comme venant de la caméra : elle trouve la cible, se rapproche seule, et compte les 3 tirs du film | réussi | film 1280 × 720, cible sur la moitié de la hauteur : prête en 2.4 s, zone analysée ramenée de 720 à 403 px, centre à 0.1 px, 3 tirs sur 3, écart maximal 2.8 mm | `essais/captures/F16_camera_trois_tirs.png` |
| F17 | Caméra sans cible : placement à la main | Si la cible n'est pas trouvée, « Placer à la main » apparaît après 6 secondes ; deux touchers suffisent ; un toucher trop près du centre est refusé avec une consigne | réussi | bouton absent au début, proposé après 6 s (consigne : « Le rond noir sort du cadre. Recule un peu. ») ; centre puis bord ; bord collé au centre refusé (« Touche le bord du rond noir, pas son centre. Touche de nouveau le bord. ») ; comptage démarré | `essais/captures/F17_cible_introuvable.png` |
| F18 | Caméra refusée, absente ou occupée | Chaque cas donne un message qui dit quoi faire, avec « Réessayer » et « Essayer sans caméra » | réussi | NotAllowedError : « Accès à la caméra refusé. Autorise la caméra pour ce site dans les réglages du navigateur, puis réessaie. » ; NotFoundError : « Aucune caméra trouvée sur cet appareil. Ouvre l'appli sur ton téléphone, ou essaie sans caméra. » ; NotReadableError : « La caméra est utilisée par une autre application. Ferme-la, puis réessaie. » ; dans un aperçu : « La caméra n'est pas disponible dans cet aperçu. Elle fonctionne quand l'appli est ouverte à sa propre adresse, dans Safari ou Chrome. » ; « Essayer sans caméra » fonctionne depuis ce message | `essais/captures/F18_camera_refusee.png` |
| F19 | Sans réseau | Une fois ouverte une première fois, l'appli s'ouvre sans aucun réseau (navigateur relancé, toute connexion impossible) et permet une série complète | réussi | navigateur relancé sans aucun réseau (témoin hors cache : 503) ; l'appli s'ouvre en 1.0.0-beta.3 depuis ses 26 fichiers gardés ; série de 2 tirs comptée et gardée | `essais/captures/F19_hors_ligne.png` |
| F20 | Tailles d'écran | À 320 × 568, 390 × 844, 844 × 390 (couché) et 1440 × 900 : rien ne déborde en largeur ; pendant le tir, « Terminer » est visible sans faire défiler | réussi | vérifié à 320 × 568, 390 × 844, 568 × 320, 844 × 390, 1024 × 768, 1280 × 720, 1440 × 900 ; texte à 200 % : rien ne déborde, tous les boutons atteignables | `essais/captures/F20_tir_320x568.png` |
| F21 | Au clavier seul | Choisir la cible, lancer l'essai, tirer, terminer et régler l'arme se font avec Tab, Entrée et Échap, le focus restant visible | réussi | parcours complet au clavier ; focus visible ; focus gardé dans la feuille ; Échap la ferme et rend le focus | rapport d'essai |
| F22 | Onglets | Quatre onglets ; l'onglet en cours est signalé ; Matériel et Minuteur disent qu'ils ne sont pas encore construits | réussi | quatre onglets, onglet en cours signalé, parties non construites annoncées comme telles, adresse inconnue ramenée à l'accueil | rapport d'essai |
| F23 | Données sur le téléphone | La base est créée en version 1 avec ses 10 magasins ; aucune requête ne part ailleurs que vers l'appli | réussi | version 1, 10 magasins ; 1 séance, 1 série et 2 impacts écrits avec les champs prévus ; aucune requête hors de l'appli | rapport d'essai |
| F25 | Navigateur qui refuse de garder les données | L'appli reste utilisable et prévient que les séries seront perdues à la fermeture | réussi | série complète, arme et liste des séries sans stockage ; message : « Ici, tes séries ne seront pas gardées après la fermeture. Pour les garder, ouvre l'appli dans Safari ou Chrome, hors navigation privée. » | `essais/captures/F25_sans_stockage.png` |
| F26 | Bouton retour du téléphone | Après un résultat, le retour ramène à l'accueil sans relancer de tir ; après une suppression, il ne rouvre pas la série supprimée | réussi | retour depuis le résultat : accueil, aucun tir relancé, aucune série interrompue créée ; retour après suppression : pas de série fantôme | rapport d'essai |
| F27 | L'arme est gardée avec chaque série | Changer l'arme sur une série ne change ni le réglage ni le score des autres ; la liste et le détail donnent le même score | réussi | série A (25 m, 9 mm) inchangée après passage de la série B à 50 m et .22 ; scores identiques dans la liste et le détail ; distances 25 et 50 m gardées | rapport d'essai |
| F28 | Adresse abîmée et deux onglets | Une adresse de série illisible affiche « Cette série n'existe plus » ; une série finie dans un onglet après avoir été gardée dans un autre n'existe qu'une fois | réussi | trois adresses illisibles ou inconnues : « Cette série n'existe plus » ; série gardée dans un second onglet puis finie dans le premier : une seule série, de 5 impacts | rapport d'essai |
| F29 | Tir simulé : un coup à la fois | Des touchers en rafale sur « Tirer un coup » ne créent ni tir en trop ni impact inventé | réussi | 12 touchers en 1,8 s : 3 tirs partis (un toutes les 0,7 s au plus), 3 impacts comptés, tous à leur place | rapport d'essai |
| F30 | Photo : de la photo au résultat | Une photo prise de biais est redressée ; les trous visibles sont proposés à moins de 1,5 mm ; le résultat égale le recalcul ; la série et sa photo sont gardées | réussi | 7 impacts proposés pour 7 trous visibles, écart maximal 0.08 mm ; groupement 230.0 mm pour 230.4 recalculé ; photo gardée et retrouvée après rechargement | `essais/captures/F30_photo_correction.png` |
| F31 | Photo : corriger du doigt | Toucher un rond le retire ; « Annuler » le remet ; toucher près d'un trou ajoute un impact ramené sur son centre ; toucher ailleurs l'ajoute là ; au clavier, Entrée retire | réussi | retrait, annulation, ajout ramené sur le trou (0.02 mm), ajout libre (0.25 mm), vue large, quart de tour (4 fois : retour au départ), rappel de la cible et du sens, retrait au clavier, changement de taille des trous | `essais/captures/F31_photo_retouches.png` |
| F32 | Photo : refus et cas limites | Un fichier qui n'est pas une image, un gros plan où le rond sort du cadre, une photo prise de côté : message qui dit quoi faire ; une cible neuve : aucun impact inventé, rien à valider | réussi | pas_une_photo.txt : « Je n'arrive pas à lire ce fichier. Choisis une photo. » ; gros_plan.png : « Le rond noir n'est pas en entier sur la photo. Reprends-la d'un peu plus loin. » ; de_cote.png : « La cible est prise trop de biais. Reprends la photo bien en face. » ; cible neuve : aucun impact proposé, « Valider » inactif | `essais/captures/F32_photo_cible_neuve.png` |
| F33 | Photo d'une vraie cible | Sur une photo de vraie cible tirée (trous à fond clair) : cible trouvée, photo redressée, impacts proposés, série gardée | réussi | photo réelle analysée en 0.7 s : redressée, 49 impacts proposés dont 30 à vérifier, série gardée. Le nombre réel de trous n'est pas connu : ce n'est pas une mesure de justesse | rapport d'essai |
| F34 | Nom et version à l'écran | L'accueil affiche le nom de l'appli et sa version, pour savoir sur le téléphone quelle version est installée | réussi | accueil : « Mouche · version 1.0 bêta 3 » | rapport d'essai |
| F35 | Onglets en très gros texte | Texte à 200 %, à 320 × 568 et 390 × 844 : chaque nom d'onglet se lit en entier, rien ne déborde ; à taille normale la barre garde sa hauteur | réussi | 320 × 568 : 4 noms lisibles en entier ; 390 × 844 : 4 noms lisibles en entier | rapport d'essai |
| F24 | Mots de l'interface | Aucun des mots techniques bannis n'apparaît ; chaque bouton a un nom ; la consigne de tir est annoncée aux lecteurs d'écran | réussi | 9 écrans relus : aucun mot banni (référence, étalonn, zone surveillée, calibrage, seuil…), tous les boutons nommés, consigne annoncée | rapport d'essai |

Rapport brut : `essais/rapport-1.0.0-beta.3.json`. Script : `essais/navigateur/test_appli.py`.

## Tests du code pur

| Fichier | Tests | Résultat |
| --- | --- | --- |
| `essais/node/bilan.test.mjs` | 4 réussis sur 4 | réussi |
| `essais/node/cibleur.test.mjs` | 13 réussis sur 13 | réussi |
| `essais/node/detecteur.test.mjs` | 26 réussis sur 26 | réussi |
| `essais/node/mesures.test.mjs` | 22 réussis sur 22 | réussi |
| `essais/node/photo.test.mjs` | 16 réussis sur 16 | réussi |
| `essais/node/score.test.mjs` | 4 réussis sur 4 | réussi |
| `essais/node/seance.test.mjs` | 15 réussis sur 15 | réussi |

## Passage de l'ancienne appli à la nouvelle

Les deux applis sont servies l'une après l'autre à la même adresse, sur cette machine, dans le même navigateur (Chromium). Le serveur d'essai laisse le navigateur garder les fichiers plus longtemps que le site réel : l'essai est plus sévère que la réalité. Ce n'est pas un essai sur iPhone.

| Étape | Résultat | Constat |
| --- | --- | --- |
| **Depuis appli-tir-0.2.2** | 5 sur 5 | le 2026-12-27 |
| Ancienne appli ouverte et mise en cache | réussi | titre « Appli Tir », caches : ['appli-tir-0.2.2'] |
| Première ouverture après la mise en ligne | réussi | titre affiché « Appli Tir » ; après quelques secondes, caches : ['mouche-1.0.0-beta.3'] |
| Ouverture suivante : nouvelle appli | réussi | titre « Ta cible · Mouche », version chargée : 1.0.0-beta.3, caches : ['mouche-1.0.0-beta.3'], écran : « Ta cible /  / Choisis ta cible. Tu pourras en changer plus tard. /  / Carabine 10 m / Rond noir de 30,5 mm / Dimensions à confirmer / Pistolet 10 m / Rond noir de 59,5 mm / Dimen » |
| Sans réseau après le passage (serveur arrêté) | réussi | titre « Ta cible · Mouche », version chargée : 1.0.0-beta.3, fichier témoin hors cache : 503 |
| Données de l'ancienne appli et erreurs | réussi | donnée témoin de l'ancienne appli : présent ; erreurs relevées : aucune |
| **Depuis mouche-1.0.0-beta.2** | 5 sur 5 | le 2026-12-27 |
| Ancienne appli ouverte et mise en cache | réussi | titre « Ta cible · Mouche », caches : ['mouche-1.0.0-beta.2'] |
| Première ouverture après la mise en ligne | réussi | titre affiché « Mouche » ; après quelques secondes, caches : ['mouche-1.0.0-beta.3'] |
| Ouverture suivante : nouvelle appli | réussi | titre « Ta cible · Mouche », version chargée : 1.0.0-beta.3, caches : ['mouche-1.0.0-beta.3'], écran : « Ta cible /  / Choisis ta cible. Tu pourras en changer plus tard. /  / Carabine 10 m / Rond noir de 30,5 mm / Dimensions à confirmer / Pistolet 10 m / Rond noir de 59,5 mm / Dimen » |
| Sans réseau après le passage (serveur arrêté) | réussi | titre « Ta cible · Mouche », version chargée : 1.0.0-beta.3, fichier témoin hors cache : 503 |
| Données de l'ancienne appli et erreurs | réussi | donnée témoin de l'ancienne appli : présent ; erreurs relevées : aucune |

Rapport brut : `essais/rapport-1.0.0-beta.3-passage.json`. Script : `essais/navigateur/test_passage.py`.

## Banc d'essai du repérage et de la boucle complète

Résultats de simulation, produits par `node essais/banc-cibleur.mjs --ecrire`. Ce ne sont pas des résultats de terrain : le simulateur n'imite ni une vraie optique, ni la mise au point, ni le papier qui bat au vent.

Image analysée : 480 × 480 px. 6 cibles du catalogue, 5 positions par cible et par condition.

### Repérage de la cible

| Condition | Cibles trouvées | Erreur de centre médiane (px) | maximale (px) | Erreur d'échelle médiane (%) | maximale (%) |
| --- | --- | --- | --- | --- | --- |
| nominal | 30 sur 30 | 0,04 | 0,14 | 0,09 | 0,21 |
| cible à moitié taille | 30 sur 30 | 0,07 | 0,12 | 0,38 | 0,90 |
| bruit fort du capteur | 30 sur 30 | 0,06 | 0,14 | 0,09 | 0,23 |
| fond sombre derrière le carton | 30 sur 30 | 0,06 | 0,12 | 0,38 | 0,90 |
| éclairage en pente (de 55 % à 100 %) | 30 sur 30 | 0,05 | 0,16 | 0,08 | 0,26 |
| ombre portée sur la moitié basse (30 %) | 30 sur 30 | 0,04 | 0,14 | 0,08 | 0,22 |
| mise au point imparfaite (flou de 2 px) | 30 sur 30 | 0,03 | 0,08 | 0,09 | 0,16 |
| 10 impacts déjà présents | 29 sur 30 | 0,04 | 0,87 | 0,07 | 0,96 |
| vue légèrement de travers (3 %) | 30 sur 30 | 0,47 | 0,93 | sans objet | sans objet |

Non trouvées :

- 10 impacts déjà présents : carabine-10m, position 4 (floue)

Total : 269 cibles trouvées sur 270. Temps moyen du repérage : 3,4 ms par image sur cette machine.

Refus attendus (image unie, cible très de travers, cible qui sort du cadre, cible minuscule) : 24 cas, 0 cible annoncée à tort.

### Boucle complète, sans aucun réglage

Pour chaque cible : 5 scènes, 10 tirs par scène, analyse à 8 images par seconde. L'appli cherche la cible, la verrouille, prend son image de départ et compte.

| Cible | Tirs comptés et bien placés | Impacts inventés ou mal placés | Prête à compter après (s) | Écart de position médian (px) | maximal (px) |
| --- | --- | --- | --- | --- | --- |
| carabine-10m | 50 sur 50 | 0 | 1,4 | 0,52 | 2,21 |
| pistolet-10m | 50 sur 50 | 0 | 1,4 | 0,44 | 1,31 |
| c50 | 50 sur 50 | 0 | 1,4 | 0,39 | 1,49 |
| pistolet-vitesse-25m | 50 sur 50 | 0 | 1,4 | 0,38 | 1,66 |
| carabine-50m | 50 sur 50 | 0 | 1,4 | 0,40 | 1,20 |
| carabine-300m | 50 sur 50 | 0 | 1,4 | 0,33 | 2,12 |

## Journal des défauts trouvés et corrigés

| N° | Partie | Trouvé par | Défaut | Correction | Vérifié par |
| --- | --- | --- | --- | --- | --- |
| D01 | moteur | banc du repérage | À 15 images par seconde, le détecteur invente des impacts sur les traits de zone : 22 faux impacts pour 300 tirs. | Cadence d'analyse fixée à 8 images par seconde, celle où le détecteur avait été réglé : 0 faux impact pour 300 tirs. | banc (boucle complète), essais/node/seance.test.mjs |
| D02 | repérage | tests du code pur | Une cible petite sur un fond gris n'était pas vue : le niveau clair de l'image était pris sur le fond, pas sur le carton. | Niveaux sombre et clair pris à 0,5 % et 99 % des pixels. | essais/node/cibleur.test.mjs (tailles, fond sombre), banc |
| D03 | repérage | banc du repérage | Une cible déjà percée sur le bord du rond noir était jugée vue de travers et refusée (4 cas sur 30). | L'ovale est mesuré par un ajustement sur les points du bord, qui ne dépend plus des rayons manquants : 1 cas sur 30 reste refusé (carabine 10 m très percée). | banc, condition « 10 impacts déjà présents » |
| D04 | repérage | banc du repérage | Des traits de zone très serrés, vus de loin, formaient une tache grise prise pour le rond noir. | Le rond trouvé doit être plein : au moins 80 % de pixels sombres. | banc, refus attendus : 0 cible annoncée à tort sur 24 |
| D05 | mesures | essai F15 dans le navigateur | Le centre de la cible et les impacts n'étaient pas mesurés dans la même image : jusqu'à 2,1 px d'écart sur un impact. | La cible est cherchée une dernière fois dans l'image de départ du comptage. Au banc, l'écart médian passe de 0,67 à 0,40 px. | banc, F05, F15 |
| D06 | interface | essai F17 dans le navigateur | Pendant le placement à la main, la consigne ne changeait pas tout de suite après le premier toucher. | La consigne est mise à jour au toucher. | F17 |
| D07 | interface | essai F20 dans le navigateur | Sur un écran de 320 × 568, le bouton « Terminer » sortait de l'écran pendant le tir. | Sur les petits écrans, l'image de la cible cède de la place aux boutons. | F20 |
| D08 | données | relecture avant l'essai F14 | Après un rechargement en plein tir, démarrer une nouvelle série pouvait écraser les impacts de la série interrompue. | Tant qu'une série interrompue attend, l'accueil propose de la garder ou de l'effacer et ne laisse pas en démarrer une autre. | F14 |
| D09 | tests | premier lancement des tests | Quatre attentes fausses dans mes propres tests : un score attendu de 30 au lieu de 28, une image prise pendant la secousse du tir, une scène où le rond noir ne tenait pas dans l'image, un cas de rapprochement mal choisi. | Tests corrigés ; le code testé était juste. | npm test |
| D10 | tir simulé | testeur indépendant | Des touchers en rafale sur « Tirer un coup » (un toutes les 180 ms) donnaient 11 à 16 impacts pour 10 tirs, ou un impact manquant. | Un tir simulé à la fois : 0,7 s au moins entre deux. La limite du détecteur reste : deux tirs à moins d'une demi-seconde d'écart ne sont pas garantis. Elle est écrite dans l'essai au stand. | F29 |
| D11 | navigation | testeur indépendant | Depuis le résultat, le bouton retour du téléphone relançait un tir sans qu'on le demande. | L'écran de tir est remplacé dans l'historique par le résultat : le retour ramène à l'accueil. | F26 |
| D12 | interface | testeur indépendant | Sur un écran d'ordinateur courant (1024 × 768, 1280 × 720), « Terminer » était hors de l'écran pendant le tir. | L'image de la cible cède de la place aux boutons sur tous les écrans. | F20 |
| D13 | résultat | testeur indépendant | Une seule arme pour toutes les séries : modifier l'arme sur une série changeait le réglage et le score de toutes les autres ; le score de la liste différait de celui du détail. | L'arme est gardée avec chaque série. Les séries tirées avant que l'arme soit connue reçoivent celle qu'on indique. La liste et le détail lisent le même score. | F27 |
| D14 | saisie | testeur indépendant | Une distance saisie « 25,5 » était gardée comme 255 m, sans message. | L'appli lit elle-même la saisie : la virgule et le point sont compris, tout le reste est refusé avec un message. | F09 |
| D15 | interface | testeur indépendant | Petit téléphone couché (568 × 320) : image de la cible déformée, « Terminer » coupé. | Mise en page couchée revue : image toujours carrée, boutons visibles. | F20 |
| D16 | navigation | testeur indépendant | Une adresse de série abîmée affichait « URI malformed », en anglais. | Elle affiche « Cette série n'existe plus ». | F28 |
| D17 | textes | testeur indépendant | Des consignes parlaient d'un zoom que l'appli n'offre pas ; deux messages de caméra ne disaient pas quoi faire ; « Tracé des 1 impacts » ; « Tu ne le feras qu'une fois » alors qu'on peut changer de cible ; bouton « Voir le résultat » pour une phrase qui dit « Garde-la » ; message hors ligne avec « ressource » et « cache ». | Six textes réécrits. | F01, F18, F24 |
| D18 | interface | testeur indépendant | Placement à la main : le message de refus ne restait affiché que 49 ms. | Il reste affiché jusqu'au toucher suivant. | F17 |
| D19 | accessibilité | testeur indépendant | État « choisie » mal annoncé à la première ouverture ; la touche Entrée n'enregistrait pas la feuille de l'arme ; texte agrandi à 200 % : boutons hors de l'écran. | Corrigés tous les trois. Le texte à 200 % est simulé : le réglage de taille de texte de l'iPhone reste à essayer. | F01, F09, F20 |
| D20 | données | testeur indépendant | Deux onglets ouverts : une série gardée dans l'un puis finie dans l'autre existait deux fois. | Chaque série reçoit son identifiant dès le premier impact : la seconde écriture remplace la première. | F28 |
| D21 | données | relecture avant publication | Si le navigateur refuse de garder les données (navigation privée, page dans un cadre), l'appli s'arrêtait sur un message. | Elle fonctionne en mémoire et prévient que les séries seront perdues à la fermeture. | F25 |
| D22 | interface | testeur indépendant, contre-essai des corrections | Régression de ma correction D15 : téléphone couché, les boutons d'action étaient passés de 56 à 44 px de haut. | Ils gardent 56 px sur tous les écrans. | F20 |
| D23 | accessibilité | testeur indépendant, contre-essai des corrections | Texte à 200 % sur un écran de 320 px : l'écran de résultat débordait en largeur et un libellé d'onglet dépassait. Ma correction D19 n'avait traité que l'écran de tir. | Les mesures passent sur une colonne quand la place manque ; les libellés d'onglet sont contenus. | F20 |
| D24 | résultat | testeur indépendant, contre-essai des corrections | Corriger l'arme d'une série ancienne changeait l'arme proposée aux séries suivantes. | Seule l'arme indiquée sur la série la plus récente devient celle des suivantes. | F27 |
| D25 | interface | testeur indépendant, contre-essai des corrections | Un avertissement du navigateur apparaissait à l'enregistrement de l'arme quand les données ne sont pas gardées. | L'enregistrement passe par l'envoi du formulaire lui-même. | F09, F25 |
| D26 | hors ligne et mise à jour | essai de passage de l'ancienne appli à la nouvelle, après la mise en ligne de la 1.0 bêta 1 | En se mettant à jour, l'appli pouvait reprendre des fichiers de l'ancienne version dans la mémoire du navigateur. Le téléphone gardait alors l'ancienne appli, ou un mélange des deux, tant que cette mémoire n'avait pas expiré. | À l'installation d'une version et à chaque rafraîchissement, les fichiers sont demandés au serveur, jamais repris de la mémoire du navigateur. | essai de passage (essais/navigateur/test_passage.py), F19 |
| D27 | repérage | photo d'une vraie cible en gros plan (27/12/2026) | Cible trop près, rond noir hors du cadre : l'appli refusait, à raison, mais avec la consigne « Rapproche-toi ». | Quand l'appli ne peut pas dire si la cible est trop petite ou trop grosse, la consigne couvre les deux cas ; quand le rond remplit l'image, elle dit de reculer. | tests du code (cibleur, photo), F32 |
| D28 | repérage | test de synthèse écrit pour D27 | En gros plan, une zone intérieure bordée d'un trait clair pouvait être prise pour le rond noir : l'échelle aurait été fausse. | Le rond trouvé doit être entouré de carton clair ; sinon la cible est déclarée hors du cadre. | tests du code (photo), banc du repérage refait : 269 cibles trouvées sur 270, comme avant |
| D29 | interface | testeur indépendant, contre-essai de la 1.0 bêta 2 (m1) | Texte à 200 % : trois noms d'onglet sur quatre étaient coupés. | Les noms passent sur deux lignes et la barre grandit avec la taille du texte. | F35 |
| D30 | interface | testeur indépendant, contre-essai de la 1.0 bêta 2 (m2) | Ni le nom ni le numéro de version n'étaient écrits à l'écran. | L'accueil affiche « Mouche · version … ». | F34 |
| D31 | fichiers publics | testeur indépendant, contre-essai de la 1.0 bêta 2 (m4) | Deux fichiers de l'appli citaient en commentaire le nom du dossier privé. | Commentaires reformulés. | recherche dans app/ : aucune occurrence |
| D32 | hors ligne et mise à jour | testeur indépendant, contre-essai de la 1.0 bêta 2 (constat) | Une page ouverte avec un paramètre dans l'adresse ajoutait une entrée de plus au cache. | Les fichiers sont rangés sans les paramètres de l'adresse. | F19 (nombre de fichiers gardés) |
| D33 | essais | passage complet de la suite | L'essai F14 rechargeait la page aussitôt après un tir, avant que l'impact soit rangé : échec une fois sur plusieurs. | L'essai attend 0,3 s, comme dans sa première partie. L'appli n'est pas changée : un impact tiré moins de 0,3 s avant une coupure peut manquer au retour. | F14 relancé 3 fois |
| D34 | analyse d'une photo | testeur indépendant, contre-essai de la 1.0 bêta 3 avant mise en ligne (I1) | Une photo prise de côté (rond ovale de 8 % et plus) était refusée avec la consigne « La photo est floue ». | Un rond nettement ovale dont le bord colle mal à un cercle est refusé comme « pris de biais », avec la consigne de se mettre en face. | tests du code (photo), F32 |
| D35 | analyse d'une photo | testeur indépendant, contre-essai de la 1.0 bêta 3 avant mise en ligne (I3) | Le haut de la photo était pris pour le haut de la cible sans que rien le dise : sur une cible photographiée de travers, le réglage en clics partait dans le mauvais sens. | Conseil avant la photo, rappel sur l'écran de correction, bouton « Tourner d'un quart de tour », et mention sous le réglage d'une série venue d'une photo. | F31, F30 |
| D36 | analyse d'une photo | testeur indépendant, contre-essai de la 1.0 bêta 3 avant mise en ligne (I2) | La photo d'une autre cible que celle choisie était acceptée sans un mot. | L'écran de correction rappelle la cible choisie, prévient quand les anneaux lus ne collent pas à cette cible ou quand il y a plus de 60 marques. Deux cibles aux proportions voisines ne peuvent pas être distinguées sur une photo : ce cas reste possible. | F31 (rappel de la cible) ; le cas des proportions voisines reste ouvert au plan d'action |
| D37 | analyse d'une photo | testeur indépendant, contre-essai de la 1.0 bêta 3 avant mise en ligne (m1) | Le point imprimé au centre d'une petite pastille était proposé comme impact. | Le point central est écarté aussi pour une petite pastille. | tests du code (photo) |
| D38 | analyse d'une photo | testeur indépendant, contre-essai de la 1.0 bêta 3 avant mise en ligne (m7, m4) | La taille des trous choisie sur l'écran photo ne servait pas au score ; le refus d'une cible minuscule ne disait pas de se rapprocher. | La taille choisie sert au score tant que l'arme n'est pas indiquée ; le message de refus mentionne la taille de la cible sur la photo. | F30, F32 |

Après la dernière correction, tous les tests et tous les essais ont été relancés : ce sont leurs résultats qui figurent plus haut.
