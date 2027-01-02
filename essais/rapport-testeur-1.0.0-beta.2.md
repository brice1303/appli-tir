# Contre-essai ciblé du testeur indépendant : Mouche 1.0.0-beta.2

Fait le 27/12/2026, de 14 h 46 à 15 h 10 environ (UTC). Je n'ai pas vu le code s'écrire. Je constate, je ne corrige rien.

- Appli testée : https://brice1303.github.io/appli-tir/ (lots 1, 2 et 4). Lot 3 : sur cette machine, avec mon propre serveur.
- Outils : Chromium piloté par Playwright, écran 390 × 844 sauf mention contraire.
- **Ce n'est ni un iPhone, ni Safari, ni une vraie caméra.** Tous les tirs sont simulés (« Essayer sans caméra »). Aucun résultat ci-dessous n'est un résultat de terrain.
- Scripts, sorties et 12 captures : `essais/contre-essai-1.0.0-beta.2/`. Aucune vidéo.

## 1. Bilan

| | Nombre |
| --- | --- |
| Contrôles faits | 91 |
| Réussis | 89 |
| En échec | 2 |
| Non faits | 2 |
| Total prévu | 93 |

1. Les cinq corrections demandées (D22, D23, D24, D25, D26) sont confirmées.
2. Aucun défaut bloquant. Aucun défaut important. Cinq points mineurs (section 7).
3. Les deux échecs : libellés d'onglet coupés quand le texte est à 200 % ; la preuve publiée contredit le README sur les essais à l'adresse réelle.
4. Les deux « non faits » : comparaison complète des textes avec ceux d'une autre appli ; état du dépôt sur github.com.
5. Confiance : élevée sur les lots 1 à 4 dans Chromium ; moyenne sur le lot 5 (images de l'historique vues en vignettes) ; nulle sur le téléphone réel, que je n'ai pas.

Préalable (compté dans le bilan) : les 23 fichiers servis à l'adresse réelle sont identiques, octet pour octet, à `app/` du projet local et au commit `8a6c34f` du dépôt. Réussi. Preuve : `lot0_en_ligne_vs_local.json`. Le site réel répond avec `Cache-Control: max-age=600`.

## 2. Lot 1 : corrections D22 à D25 (appli en ligne)

Preuves : `lot1_corrections.py`, `lot1_resultats.json`, `lot1_sortie.txt`.

| Contrôle | Résultat | Ce que j'ai observé | Preuve |
| --- | --- | --- | --- |
| **D22** téléphone couché, 844 × 390, 568 × 320, 667 × 375, 932 × 430 : « Tirer un coup » et « Terminer » font 56 px et se voient sans défiler (4 contrôles) | réussi | 56 px partout, « Annuler » aussi. « Terminer » finit à 240 px du haut sur les quatre tailles. Image de la cible carrée (264 à 374 px). | `lot1_D22_844x390_tir.png` |
| D22 repère debout 390 × 844 (1 contrôle) | réussi | 56 px. Accueil : « Tirer en direct » et « Essayer » à 56 px. | `lot1_resultats.json` |
| **D23** texte à 200 %, 320 × 568 : le résultat ne déborde plus en largeur, sans arme et avec arme (1 contrôle) | réussi | Page de 320 px pour 320. Les mesures sont sur une colonne. Texte courant : 34 px. | `lot1_D23_texte200_320x568_resultat.png` |
| D23 texte à 200 %, 320 × 568 : aucun libellé d'onglet ne dépasse de sa case (1 contrôle) | réussi | Dépassement : 0 px pour les quatre onglets. | `lot1_resultats.json` |
| D23 mêmes contrôles à 390 × 844 (texte à 200 %) et à 195 × 422 (zoom de page à 200 %), plus les autres écrans et la console (10 contrôles) | réussi | Aucune page plus large que l'écran. Aucun élément hors écran. Console vide. | `lot1_resultats.json` |
| D23, complément : à 200 %, les libellés d'onglet se lisent en entier (1 contrôle) | **échec** | Trois libellés sur quatre sont coupés : « Pro… », « Mat… », « Min… ». « Progression » demande 149 px, sa case en fait 80 (320 px) ou 98 (390 px). Voir défaut m1. | `lot1_D23_texte200_320x568_resultat.png` |
| **D24** séries A puis B avec la même arme ; je corrige l'arme de A, la plus ancienne (0,1 milliradian, 50 m, .45) ; puis je tire C (9 contrôles) | réussi | A prend la correction. L'arme courante de l'appli ne change pas. C garde « 1/4 de minute d'angle, 25 m, 9 mm ». B ne bouge pas (27 sur 30). Après rechargement, D aussi garde l'arme d'avant. Contrôle inverse : l'arme changée sur D, la plus récente, passe bien à E. | `lot1_D24_serie_C_apres_correction_de_A.png` |
| **D25** données non gardées (stockage absent, puis stockage qui refuse de s'ouvrir), enregistrement de l'arme au bouton puis à la touche Entrée ; repère avec stockage normal (6 contrôles) | réussi | Bandeau « tes séries ne seront pas gardées » présent. Arme enregistrée, réglage affiché, feuille refermée. Aucun message de console dans les six cas. L'avertissement « Form submission canceled… » ne revient pas. | `lot1_resultats.json` |

Total du lot : 32 réussis, 1 échec.

## 3. Lot 2 : nom « Mouche » et version (appli en ligne)

Preuves : `lot2_nom_version.py`, `lot2_resultats.json`, `lot2_ecrans.json`.

| Contrôle | Résultat | Ce que j'ai observé |
| --- | --- | --- |
| Titre écrit dans `index.html` | réussi | `<title>Mouche</title>` |
| Nom pour l'écran d'accueil de l'iPhone | réussi | `apple-mobile-web-app-title` = « Mouche » |
| Manifeste | réussi | `name` et `short_name` = « Mouche » |
| Titre de page sur 14 écrans | réussi | « Ta cible · Mouche », « Tir · Mouche », « Tir en direct · Mouche », « Résultat · Mouche », « Progression · Mouche », « Matériel · Mouche », « Minuteur · Mouche », « Série · Mouche », « Caméra · Mouche ». Aucun « … · Tir », aucun « Appli Tir ». |
| Texte affiché sur les 14 écrans | réussi | Aucune occurrence de l'ancien nom. |
| Version chargée | réussi | `import('./js/app.js')` : `VERSION` = `1.0.0-beta.2`, `NOM` = « Mouche ». `window.tir.version` identique. |
| Cache du service worker | réussi | Un seul cache, `mouche-1.0.0-beta.2`, 23 fichiers. |
| Fichiers servis (21 fichiers texte) | réussi | Aucune chaîne « Appli Tir », « appli-tir » ni titre « · Tir ». |
| Console sur le parcours des écrans | réussi | Aucune erreur, aucun avertissement. |
| Requêtes hors de l'adresse de l'appli | réussi | Aucune. |

Total du lot : 10 réussis. Trois constats, hors compte :

1. L'adresse elle-même contient l'ancien nom : `…/appli-tir/`. Il se voit dans la barre d'adresse, pas une fois l'appli installée.
2. Le mot « Mouche » n'est écrit sur aucun écran. Il n'apparaît que dans le titre de page et le manifeste.
3. Le numéro de version n'est affiché sur aucun écran (défaut m2).

## 4. Lot 3 : défaut D26, mise à jour depuis une ancienne version

Ma méthode, écrite sans lire `essais/navigateur/test_passage.py` (lu après coup, voir section 8).

1. Mon serveur (`serveur.py`, port 8093) sert l'ancienne version puis la nouvelle à la même adresse. Il envoie les mêmes en-têtes que le site réel (`max-age=600`, ETag) et note chaque requête reçue.
2. Profil de navigateur gardé sur disque. Deux façons de rouvrir : navigateur fermé puis relancé ; même session, nouvelle page.
3. À la deuxième ouverture, je lis la version chargée, le titre, le nom du cache, et **l'empreinte de chacun des 23 fichiers du cache**, comparée aux fichiers de la bêta 2.
4. « Sans réseau » : mon serveur est arrêté pour de bon. Une sonde vérifie qu'un fichier hors cache échoue (réponse 503 du service worker).
5. Contrôle inverse : mêmes gestes, avec le `sw.js` de la bêta 1 à la place de celui de la bêta 2.

Preuves : `lot3_passage.py`, `serveur.py`, `preparer_passage.sh`, `lot3_resultats.json`, `passage/journal_serveur.jsonl`.

| Contrôle | Résultat | Ce que j'ai observé | Preuve |
| --- | --- | --- | --- |
| (a) depuis l'ancienne appli 0.2.2, deuxième ouverture (2 contrôles : navigateur relancé, même session) | réussi | Première ouverture : encore « Appli Tir » 0.2.2, puis le cache devient `mouche-1.0.0-beta.2`. Le serveur a reçu 23 demandes marquées « no-cache » : les fichiers sont bien redemandés. Deuxième ouverture : « Ta cible · Mouche », version 1.0.0-beta.2, 23 fichiers sur 23 identiques à la bêta 2. | `lot3_a_deuxieme_ouverture_beta2.png` |
| (a) ce que le navigateur gardait n'est pas effacé (2 contrôles) | réussi | Mon témoin est toujours là. C'est un témoin posé par moi, pas une série de l'ancienne appli. | `lot3_resultats.json` |
| (a) sans réseau ensuite (2 contrôles) | réussi | Serveur arrêté, 0 requête reçue, sonde : 503. L'appli s'ouvre en 1.0.0-beta.2. 23 fichiers sur 23 servis depuis le navigateur. Série de 2 tirs jusqu'au résultat. | `lot3_resultats.json` |
| (b) depuis la bêta 1, deuxième ouverture (2 contrôles) | réussi | Même déroulé. Deuxième ouverture : version 1.0.0-beta.2, 23 sur 23. | `lot3_resultats.json` |
| (b) la série tirée en bêta 1 est toujours dans Progression (2 contrôles) | réussi | « 2 impacts · groupement 31 mm · 17 points », identique avant et après. | `lot3_resultats.json` |
| (b) sans réseau ensuite (2 contrôles) | réussi | Comme (a). | `lot3_resultats.json` |
| Contrôle inverse (a) : 0.2.2, puis bêta 2 avec le `sw.js` de la bêta 1 (2 contrôles) | réussi : le défaut réapparaît | Deuxième ouverture : toujours « Appli Tir » 0.2.2. Dans le cache : 6 fichiers de l'ancienne appli (`index.html`, `js/app.js`, `js/camera.js`, `js/vision/simulateur.js`, `manifest.webmanifest`, la page d'entrée). 0 demande « no-cache » reçue par le serveur. | `lot3_a_controle_inverse_defaut.png` |
| Contrôle inverse (b) : bêta 1, puis bêta 2 avec le `sw.js` de la bêta 1 tel quel (2 contrôles) | réussi : le défaut réapparaît | Deuxième ouverture : version 1.0.0-beta.1. `js/app.js` est resté celui de la bêta 1. Le serveur n'a reçu qu'une requête. | `lot3_resultats.json` |
| Contrôle inverse (b') : variante à moi, `sw.js` de la bêta 1 où seul le nom du cache passe à beta.2 (2 contrôles) | réussi : le défaut réapparaît | Cache nommé `mouche-1.0.0-beta.2`, mais version chargée 1.0.0-beta.1 : c'est le « mélange » décrit par D26. | `lot3_resultats.json` |

Total du lot : 18 réussis. Mon essai distingue donc bien le bon `sw.js` du mauvais.

À savoir :

1. La nouvelle version n'apparaît qu'à la **deuxième** ouverture. À la première, l'utilisateur voit encore l'ancienne. C'est le comportement annoncé.
2. Je n'ai pas relevé les erreurs de console pendant cette première ouverture (mon script ne les a pas gardées). Non fait.
3. Ce lot a débordé du temps prévu : j'ai dû refaire la partie « sans réseau », puis vérifier un doute sur la coupure de réseau de l'outil.

Constat de méthode sur la coupure de réseau de l'outil (`set_offline` de Playwright). Hors compte. Preuves : `lot3b_coupure_outil.py`, `lot3b_resultats.json`.

| Situation | Fichiers de l'appli reçus par mon serveur pendant la « coupure » | Sonde d'un fichier hors cache |
| --- | --- | --- |
| A. Même session, recharger (geste de F19) | 0 | 503 : réseau bien coupé |
| C. Même session, profil sur disque, rouvrir l'adresse (geste de `test_passage.py`) | 0 | 503 : réseau bien coupé |
| B. Navigateur relancé sur le même profil, coupure posée avant d'ouvrir la page (mon premier geste) | 17 | 404 : le serveur répond, rien n'est coupé |

1. Dans les trois cas, la vérification de mise à jour de `sw.js` atteint encore le serveur (1 requête).
2. Les gestes de l'équipe (A et C) coupent donc bien les fichiers. Mon premier geste (B) ne coupait rien : je l'ai remplacé par l'arrêt du serveur.
3. À retenir pour tout futur essai : ne pas relancer le navigateur en comptant sur cette coupure.

## 5. Lot 4 : parcours complet à l'adresse réelle, 390 × 844

Preuves : `lot4_parcours.py`, `lot4_resultats.json`, `lot4_debordements.json`, `lot4b_hors_ligne_reel.py`, `lot4b_resultats.json`.

| Contrôle | Résultat | Ce que j'ai observé | Preuve |
| --- | --- | --- | --- |
| 1. Première ouverture | réussi | Écran « Ta cible », 6 cibles, aucune autre question. | `lot4_01_premiere_ouverture.png` |
| 2. Choisir une cible (C50) | réussi | Accueil avec « Pistolet précision 25 m et 50 m (C50) », « Tirer en direct », « Essayer sans caméra ». | `lot4_resultats.json` |
| 3. « Essayer sans caméra » | réussi | Cible trouvée seule en 1,3 s. « Tire quand tu veux. » | `lot4_resultats.json` |
| 4. Cinq tirs | réussi | 5 impacts pour 5 tirs. Écart maximal : 1,08 mm. Aucun impact en trop après 1,5 s. | `lot4_02_cinq_impacts.png` |
| 4 bis. Annuler un impact | réussi | 3 impacts, puis 2 après « Annuler », puis 3 après un nouveau tir, numérotés 1, 2, 3. | `lot4b_resultats.json` |
| 5a. Terminer : groupement | réussi | Affiché : 53 mm. Mon calcul : 52,9 mm. Bandeau « Tir simulé : ce n'est pas un résultat de stand. » | `lot4_03_resultat.png` |
| 5b. Score sans calibre | réussi | Affiché : 43 sur 50. Mon calcul : 43. | `lot4_resultats.json` |
| 5c. Sans arme, pas de clics | réussi | « Indique ton arme pour avoir le réglage en clics. » | `lot4_resultats.json` |
| 6a. Arme renseignée (1/4 de minute, 25 m, 9 mm) : clics | réussi | Affiché : « Dérive : 17 clics vers la gauche », « Hausse : 15 clics vers le bas ». Mon calcul : 17 et 15 (1 clic = 1,82 mm). Distance 0 refusée : « Indique une distance entre 1 et 1000 mètres. » | `lot4_04_reglage_en_clics.png` |
| 6b. Score avec le calibre 9 mm | réussi | Affiché : 46 sur 50. Mon calcul : 46. | `lot4_resultats.json` |
| 7. Onglet Progression | réussi | 1 série : « 5 impacts · groupement 53 mm · 46 points », étiquette « Tir simulé ». | `lot4_05_progression.png` |
| 8. Page rechargée | réussi | Série identique dans la liste et dans le détail. | `lot4_resultats.json` |
| 9. Supprimer la série | réussi | Confirmation : « Elle sera effacée de ce téléphone. Ce n'est pas réversible. » « Garder la série » ne supprime rien. « Supprimer » l'efface ; après rechargement, 0 série, et son adresse donne « Cette série n'existe plus. » | `lot4_resultats.json` |
| 10. Rechargement hors ligne (coupure de réseau de l'outil, même session) | réussi | L'appli se recharge en 1.0.0-beta.2, série de 2 tirs gardée et retrouvée. Je n'ai pas posé de sonde ici ; le 10 bis le refait avec une coupure que je contrôle. | `lot4_06_hors_ligne.png` |
| 10 bis. Hors ligne réel : navigateur relancé sur le même profil, aucun réseau possible | réussi | Sonde d'un fichier hors cache : 503, « Hors ligne : cette page n'est pas disponible sans réseau… ». Version 1.0.0-beta.2. 23 fichiers sur 23 servis depuis le navigateur. La série d'avant est dans Progression. Nouvelle série de 2 tirs, retrouvée après rechargement. | `lot4_07_hors_ligne_reel.png` |
| Console sur tout le parcours | réussi | 0 message. Hors ligne réel : seules mes deux sondes laissent une ligne « 503 », attendue. | `lot4_resultats.json` |
| Requêtes en échec, réponses 4xx ou 5xx | réussi | Aucune. | `lot4_resultats.json` |
| Requêtes hors de l'adresse de l'appli | réussi | Aucune sur 85. | `lot4_resultats.json` |
| Texte qui déborde ou coupé, 9 écrans mesurés | réussi | Largeur de page 390 px partout. Aucun élément hors écran, aucun texte coupé. | `lot4_debordements.json` |
| Console du complément | réussi | Aucune erreur. | `lot4b_resultats.json` |

Total du lot : 20 réussis. Constat : ouverte avec `?graine=7`, l'appli garde une 24e entrée dans son cache (la page avec son paramètre). Sans effet vu.

## 6. Lot 5 : dépôt public (clone local, commit `8a6c34f`)

Preuves : `lot5_depot.sh`, `lot5_sortie.txt`. Lecture seule. Les captures ont été regardées sur des planches temporaires, non gardées.

| Contrôle | Résultat | Ce que j'ai observé |
| --- | --- | --- |
| Pas de dossier `replica/` | réussi | 0 fichier suivi, 0 chemin dans tout l'historique. |
| Aucune capture privée copiée telle quelle | réussi | 53 fichiers du dossier privé comparés par empreinte à tout l'historique. 3 identiques, tous propres au projet : le catalogue des cibles, la feuille de jetons, et une capture de l'accueil de Mouche. Aucun des 17 fichiers de `replica/screens/`. Limite : une image recadrée ou réenregistrée ne serait pas vue. |
| Les deux chaînes interdites de la mission, toute casse, dans l'arbre | réussi | 0 ligne. |
| Les mêmes dans `git log -p` des deux derniers commits et dans tout l'historique | réussi | 0 ligne. |
| Mot de passe, jeton, clé (arbre, deux derniers commits, tout l'historique) | réussi | 0 motif de jeton ou de clé. Les mots trouvés sont les « jetons » de la charte et la permission `id-token` de GitHub Pages. |
| Captures actuelles (24) | réussi | Toutes montrent Mouche. |
| Images de l'historique absentes de l'arbre (148) | réussi, confiance moyenne | Vues en vignettes de 120 px : ancienne appli 0.2.x, cibles d'essai, anciennes icônes. Rien d'une autre appli. |
| Le README ne promet rien que l'appli ne fait pas | réussi | Six cibles, essai sans caméra, groupement, score, clics après l'arme, Progression, sans réseau : vus au lot 4. Les parties « pas encore faites » sont annoncées comme telles dans l'appli (Matériel, Minuteur). Réserve : « Caméra arrière en direct » n'a pas été essayée dans ce contre-essai. |
| Le README et la preuve publiée disent la même chose | **échec** | README : « Après chaque publication, les essais du navigateur sont relancés contre l'adresse réelle. » Preuve publiée, ligne 11 : « Essais à l'adresse réelle : non lancés. » Voir défaut m3. |
| Texte repris d'une autre appli : comparaison complète | **non fait** | Je n'ai pas de liste des textes de l'appli étudiée à comparer dans le temps donné. Contrôle limité aux chaînes interdites et aux fichiers identiques. |
| Dépôt sur github.com au même commit que le clone | **non fait** | Il m'est interdit d'appeler un autre site que l'adresse de l'appli. Ce que je sais : `app/` du clone est identique à l'appli en ligne. |

Total du lot : 8 réussis, 1 échec, 2 non faits.

## 7. Défauts trouvés

**Bloquant : aucun.**

**Important : aucun.**

**Mineurs :**

**m1. Texte à 200 % : trois libellés d'onglet sur quatre sont coupés.**
1. Ouvrir l'appli sur un écran de 320 × 568 ou de 390 × 844.
2. Doubler la taille du texte (j'ai doublé la taille de base de la page ; même chose en zoom de page à 200 %).
3. Regarder la barre d'onglets : « Tir », « Pro… », « Mat… », « Min… ».
4. D23 est bien corrigé (rien ne dépasse), mais le nom de l'onglet ne se lit plus. Les icônes restent. Simulation : le réglage de taille du texte de l'iPhone reste à essayer.

**m2. Le numéro de version n'est affiché nulle part.**
1. Parcourir les 14 écrans (`lot2_ecrans.json`).
2. Chercher « 1.0.0 » ou « bêta » : rien.
3. Conséquence : sur le téléphone, on ne peut pas vérifier que la mise à jour est arrivée (D26), sauf à reconnaître l'écran.

**m3. La preuve publiée est en retard sur un point.**
1. Lire `docs/preuve-de-test-1.0.0-beta.2.md`, ligne 11 : « Essais à l'adresse réelle : non lancés. » (écrite à 14 h 38).
2. Lire le README : les essais sont relancés contre l'adresse réelle après chaque publication.
3. Sur la machine, `essais/rapport-1.0.0-beta.2-en-ligne.json` existe (14 h 44, 29 sur 29), mais il n'est pas dans le dépôt et la preuve n'a pas été réécrite.

**m4. Le dossier privé est cité dans des fichiers publics.**
1. Ouvrir `https://brice1303.github.io/appli-tir/css/jetons.css`, ligne 1, et `js/base.js`, ligne 2 : le chemin `replica/…` y est écrit.
2. `CLAUDE.md` (lignes 3, 22, 23, 30, 31) parle de « l'appli étudiée » et de ses « captures privées ». `package.json` garde `controle:tar`, qui échoue sans ce dossier.
3. Aucun contenu privé n'est publié. Mais le lien avec une appli étudiée, lui, est public. À décider par Brice.

**m5. Des modèles d'armes réels sont cités dans le dépôt public.**
1. `essais/node/mesures.test.mjs`, lignes 95 et 101 : un modèle de carabine sert d'exemple.
2. Dans l'historique (ancienne appli), le champ « Arme » propose ce modèle et un modèle de pistolet. 15 lignes dans les deux derniers commits, 32 dans tout l'historique.
3. Le prénom du propriétaire figure 9 fois dans le dépôt, et l'adresse porte son identifiant. À Brice de dire si ce rapprochement le gêne. Hors de la liste demandée ; je le signale.

## 8. Écarts entre la preuve de l'équipe et ce que j'ai observé

1. **Essais à l'adresse réelle** : la preuve dit « non lancés ». Mes lots 1, 2 et 4 y ont tourné : 62 contrôles réussis, 1 échec (m1). Un rapport local de l'équipe (14 h 44, 29 sur 29) existe aussi, hors preuve (m3).
2. **F19 et « Sans réseau après le passage »** : aucun écart. J'ai eu un doute sur la coupure de réseau de l'outil et je l'ai levé : les gestes de l'équipe coupent bien les fichiers (section 4, situations A et C). Résultat confirmé aussi par ma coupure plus dure (serveur arrêté, puis navigateur sans aucun réseau à l'adresse réelle).
3. **F20, texte à 200 %** : « rien ne déborde, tous les boutons atteignables ». Vrai. La preuve ne dit pas que les libellés d'onglet sont coupés (m1).
4. **Passage (D26)** : aucun écart. Même déroulé chez moi (ancienne version à la première ouverture, nouvelle à la deuxième), avec les en-têtes du site réel au lieu d'un serveur plus sévère. Le contrôle inverse reproduit le défaut.
5. **F07, F08, F09** : aucun écart. Avec le tirage 7, je retrouve les mêmes valeurs à l'adresse réelle : 53 mm, 43 puis 46 sur 50, 17 clics à gauche et 15 vers le bas.
6. **« Contre-essai du testeur : pas encore fait sur cette version »** et la ligne MD9 du plan d'action (« différer au jalon 2 ») : c'est maintenant fait pour D22 à D26.

## 9. Ce que ce contre-essai ne couvre pas

1. iPhone, Safari, vraie caméra, vraie optique, vraie cible. Rien.
2. Chemin caméra avec une vidéo injectée : **non lancé**. Raison : contre-essai ciblé sur cinq lots ; dernier essai de ce chemin par moi sur la préversion 1.0.0-j1.
3. Installation sur l'écran d'accueil, et mise à jour d'une appli installée.
4. D26 dans Safari : la demande « sans passer par la mémoire du navigateur » n'a été vue que dans Chromium.
5. Mise à jour avec l'appli ouverte dans deux onglets ; mise à jour après plus de 10 minutes (mémoire du navigateur expirée).
6. Les cinq autres cibles, le clavier seul, les contrastes, la série interrompue : non rejoués.
7. `npm test` et `essais/navigateur/test_appli.py` : non relancés par moi.
8. Erreurs de console pendant la première ouverture qui suit une mise en ligne : non relevées.

Mes propres erreurs, corrigées en cours de route :

1. Premier passage du lot 3 : j'attendais `sw.js` dans le cache, ce qui n'a pas lieu d'être. Faux échec, corrigé avant la série complète.
2. Première comparaison du dossier privé : chemin mal passé, résultat « 0 identique » faux. Refaite : 3 identiques, tous propres au projet.
3. Lot 3, « sans réseau » : mon premier geste (navigateur relancé, puis coupure de l'outil) ne coupait rien, 18 requêtes arrivaient au serveur. Remplacé par l'arrêt du serveur.
4. J'ai d'abord cru que ce défaut touchait aussi les essais de l'équipe. Vérifié avant de l'écrire : non (section 4). Je ne le compte pas comme défaut.

## 10. Essais terrain à ajouter (seul le téléphone peut le prouver)

| N° | À faire sur l'iPhone | Statut |
| --- | --- | --- |
| T-a | Avec l'ancienne appli déjà ouverte une fois : ouvrir, fermer, rouvrir. L'écran « Ta cible » de Mouche doit apparaître à la deuxième ouverture. Même essai depuis l'icône de l'écran d'accueil. | à tester |
| T-b | Mode avion après une première visite : ouvrir l'appli, tirer une série, la retrouver. | à tester |
| T-c | Réglage iOS de taille du texte au maximum : la barre d'onglets reste-t-elle lisible ? | à tester |
| T-d | Téléphone couché sur un pied : « Terminer » visible et facile à toucher. | à tester |
| T-e | Nom sous l'icône de l'écran d'accueil : « Mouche ». | à tester |
| T-f | Navigation privée de Safari : enregistrer l'arme, au bouton puis à la touche du clavier. | à tester |
| T-g | Tout le chemin caméra de `docs/essai-terrain.md`. | à tester au stand |

## 11. Ménage

1. Serveurs lancés par moi, tous arrêtés par leur numéro de processus. Port 8093 : 21110, 21672, 22250, 22396, 26483, 29924. Port 8094 : 29558, 29706. Ports 8093 à 8099 libres à la fin. Le port 8099 a servi de relais mort : rien n'y a écouté.
2. Aucun fichier modifié dans `app/`, `docs/`, `essais/` (hors mon dossier) ni dans le dépôt. Aucune commande git qui écrit.
3. Les dossiers des anciennes versions ont été supprimés de mon dossier ; `preparer_passage.sh` les reconstruit.
