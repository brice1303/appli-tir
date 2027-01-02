# Contre-essai indépendant : Mouche 1.0.0-beta.11

Fait le 1er janvier 2027 par le testeur indépendant, qui n'a pas vu le code s'écrire. Rôle : chercher ce qui ne marche pas.

## 1. Avis

**Livrable avec réserves.**

1. L (photo analysée en 2600 points) tient sa promesse : taille d'analyse exacte, impacts au bon endroit, série gardée, hors ligne, sans stockage. Seul changement de comportement trouvé : une photo très floue, acceptée avant, est maintenant refusée avec un message clair (B11-6, observation).
2. K (alerte « je vois mal les trous ») marche sur le cas prévu, survit à tous les gestes de l'écran et ne casse rien. Mais elle ne s'affiche pas « quand elle doit et seulement quand elle doit » :
   - B11-1 : quand moins de trois trous ronds sont mesurés, la règle ne regarde plus la taille vue mais la taille indiquée (ou 5,6 mm par défaut). Fausse alerte « Petits trous » sur des trous de 9 mm, alerte absente sur de petits trous dès que 7,65 mm ou plus est indiqué.
   - B11-2 : sur une photo à la taille d'un téléphone, la taille « vue » d'un petit trou englobe son bord déchiré et passe la limite : l'alerte disparaît. L'essai F92 ne le voit pas, sa photo fait 900 × 1100.
3. Réserves : soit corriger B11-1 et B11-2 dans une version suivante, soit livrer en le sachant, en corrigeant la phrase « elle regarde la taille des trous vus, pas celle que le tireur indique » dans la trace et la preuve, et en ajoutant les essais terrain de la section 9. L'alerte est un conseil : son absence ou sa présence à tort ne fait perdre aucune donnée.

Niveau de confiance : élevé sur ce que j'ai reproduit (photos de synthèse, Chromium). Moyen à faible sur la fréquence de B11-2 avec de vraies photos : je n'ai pas le droit d'ouvrir les photos réelles, et un bord déchiré de synthèse n'est pas un vrai carton.

## 2. Moyens

- Appli servie sur http://localhost:8090/app/ (serveur déjà lancé, ni relancé ni arrêté). Chromium 158 piloté par Playwright 1.63 (Python), format téléphone 390 × 844, tactile. Autres tailles : 320 × 568, 430 × 932, 844 × 390.
- 75 photos de synthèse fabriquées par moi avec `essais/node/outils-photo.mjs` (positions et tailles différentes de celles des essais du projet), dont 26 de plus de 2700 points, en JPEG comme en sort un téléphone.
- Un film d'essai fabriqué par moi (quatre tirs), injecté à la place de la caméra.
- La bêta 10 (`/tmp/beta10/app`) rejouée à la même adresse par interception des requêtes dans le navigateur : aucun autre port ouvert.
- Mes scripts, photos, captures et résultats : `/tmp/testeur-b11-SKFF1L/` (hors du projet). Aucun fichier de `app/`, `essais/` ou `docs/` modifié, sauf ce rapport. F92 et F93 ont été rejoués depuis une copie dans `/tmp`, pour ne pas réécrire `essais/captures/`.
- Machine partagée avec une autre vérification (charge de 2,0 à 2,6 sur 2 processeurs) : les durées mesurées sont pessimistes.

## 3. Chiffres

**385 vérifications sur la bêta 11 : 345 conformes, 40 écarts.** En plus, 29 relevés de comparaison sur la bêta 10.

| Point | Script | Vérifications | Conformes | Écarts |
| --- | --- | --- | --- | --- |
| 1. Alerte K, 33 photos × 7 tailles indiquées | `e1_alerte.py` | 65 | 47 | 18 |
| 1. Alerte K, 18 photos de plus (limite, grandes photos) | `e1_alerte.py` (bis) | 34 | 29 | 5 |
| 2. Gestes de l'écran | `e2_gestes.py` | 33 | 33 | 0 |
| 3. Mise en page, annonce, contraste | `e3_mise_en_page.py`, `e8b.py` | 50 | 49 | 1 |
| 4. Série gardée, sans stockage, hors ligne, arme | `e4_regressions.py` | 63 | 59 | 4 |
| 1 et 5. Grandes photos : taille, impacts | `e5_grande_photo.py tailles` | 31 | 29 | 2 |
| 5. Durées, processeur ralenti 1, 4 et 6 fois | `e5_grande_photo.py durees` | 27 | 27 | 0 |
| 5. Touchers pendant l'analyse | `e5_grande_photo.py pendant`, `e5b`, `e5c` | 16 | 12 | 4 |
| Parcours complet, film à la place de la caméra | `e6_parcours.py` | 11 | 11 | 0 |
| L : photos floues, bruitées, sombres, 48 millions de points, bêta 11 contre bêta 10 | `e7_flou_bruit.py` | 21 | 19 | 2 |
| Autre cible, typographie, clavier, annonce | `e8_divers.py` | 11 | 11 | 0 |
| Bizarreries héritées, bêta 11 contre bêta 10 | `e9_herite.py` | 7 | 7 | 0 |
| 6. F92 et F93 rejoués, puis 6 versions faussées | copie dans `/tmp`, `mutants.sh` | 8 | 4 | 4 |
| Tests Node de l'analyse photo (55 tests), `diff -r`, liste hors ligne | | 3 | 3 | 0 |
| 7. Textes publics, 5 recherches sur 1327 fichiers | | 5 | 5 | 0 |

Un écart de mon premier passage (R2) venait d'une erreur de ma liste de trous ; corrigé et rejoué, il est compté conforme.

## 4. Constats

### B11-1. L'alerte dépend de la taille indiquée dès que moins de trois trous ronds sont mesurés — majeur

La livraison annonce : « La règle regarde la taille des trous vus, pas celle que le tireur indique. Elle ne s'affiche ni pour de gros trous sur fond sombre… »

**Étapes, cas A (fausse alerte, premier usage) :**
1. Contexte neuf, 390 × 844. Ouvrir l'appli, choisir « Pistolet précision 25 m et 50 m (C50) ». Aucune arme enregistrée.
2. « Analyser une photo », donner `peu2_9.png` : 900 × 1100, deux trous de 9 mm plus sombres que l'encre, bord déchiré de 1,4 mm.
3. Lire l'écran « Vérifie les impacts », taille des trous laissée sur « Je ne sais pas : estime-la ».
4. Choisir « 9 mm », puis revenir à « .22 LR (5,6 mm) ».

- Attendu : aucune alerte, à aucune étape. Les trous font 9 mm.
- Obtenu : à l'étape 3, « Petits trous et rien de clair derrière : je les vois mal, il peut en manquer beaucoup… » est affichée, alors que les 2 trous sont proposés. À l'étape 4, elle disparaît avec « 9 mm » et revient avec « 5,6 mm ».
- Preuve : taille vue vide (`trouVuMm` 0), taille retenue 5,6 mm (valeur par défaut), capture `captures/e4_peu2_9.png`. Même résultat avec un trou de 9 mm (`peu1_9`), sept balles de 9 mm en un seul trou plus deux trous seuls (`groupe90`, 8 impacts proposés pour 9 coups), dix balles de 9 mm en deux paquets (`paquets90`, 20 impacts proposés pour 10 coups).

**Étapes, cas B (alerte absente) :**
1. Contexte neuf. Matériel, « Ajouter une arme » : nom libre, distance 25, calibre « 9 mm », « Enregistrer ».
2. Tir, « Analyser une photo », donner `s56.png` : 900 × 1100, huit trous de 5,6 mm plus sombres que l'encre, bien séparés, photo de face.

- Attendu : l'alerte, puisque les trous sont petits et le fond sombre, quelle que soit la taille reprise de l'arme.
- Obtenu : aucune alerte. L'écran dit « Taille reprise de ton arme ». L'alerte « cela ne colle pas à la taille choisie » ne s'affiche pas non plus. En passant à « Je ne sais pas », l'alerte apparaît.
- Preuve : `trouVuMm` 0, fond sombre vrai, capture `captures/e4_arme9_petits_trous.png`.

**Étendue, relevée dans le navigateur (A : alerte affichée, - : absente) :**

| Photo | Vrais trous | Taille vue | Je ne sais pas | 4,5 | 5,6 | 6,5 | 7,65 | 9 | .45 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `s45`, `s50`, `s56`, `paysage56` | 8 sombres de 4,5 à 5,6 mm | vide | A | A | A | A | - | - | - |
| `peu1_56`, `peu2_56`, `peu3_56` | 1 à 3 sombres de 5,6 mm | vide | A | A | A | A | - | - | - |
| `peu1_9`, `peu2_9` | 1 ou 2 sombres de 9 mm | vide | A | A | A | A | - | - | - |
| `groupe90`, `paquets90` | groupements sombres de 9 mm | vide | A | A | A | A | - | - | - |

Sur les 40 autres photos rejouées avec les sept tailles, l'alerte ne change pas.

**Ce que j'ai lu dans la règle :** `malVue()` prend `infos.trouVuMm || infos.trouHabituelMm`. La taille vue n'existe qu'à partir de trois taches rondes ; sinon la règle retombe sur 0,95 fois la taille indiquée, ou sur 5,6 mm. Un test Node (« aucune taille vue : à défaut, la taille retenue par l'analyse ») montre que ce repli est voulu ; il n'est écrit ni dans la trace ni dans le titre de F92.

**Pourquoi majeur :** promesse écrite non tenue, sur le chemin du premier usage (aucune arme, aucun réglage), avec des cartons ordinaires : peu de trous, ou un groupement serré. Sur ma photo la plus simple (huit petits trous séparés, de face, 900 × 1100) la taille vue est déjà vide.

### B11-2. Sur une photo à la taille d'un téléphone, le bord déchiré gonfle la taille vue : l'alerte disparaît pour de petits trous — majeur, fréquence réelle inconnue

**Étapes :**
1. Contexte neuf, cible C50, aucune arme. « Analyser une photo ».
2. Donner `f92_grand.jpg` : la photo « petits_sombres » de l'essai F92 (mêmes huit trous de 5,6 mm, même biais, même bord déchiré de 1,4 mm), refaite en 2400 × 3200 et enregistrée en JPEG.

- Attendu : l'alerte, comme sur la photo de F92.
- Obtenu : aucune alerte. Taille vue 7,5 mm, fond sombre vrai, 8 impacts proposés pour 8.
- Preuve : tableau ci-dessous, fichiers `table-e1-*.json`, `table-e7.json`.

| Photo (huit trous sombres de 5,6 mm, bord déchiré de 1,4 mm sauf mention) | Analysée en | Taille vue | Alerte |
| --- | --- | --- | --- |
| `f92_petit` : photo de F92 refaite à l'identique, 900 × 1100, PNG | 900 × 1100 | 5,4 mm | oui |
| `f92_moyen` : 1500 × 2000, PNG | 1500 × 2000 | 6,6 mm | oui |
| `f92_grand_png` : 2400 × 3200, PNG | 1950 × 2600 | 6,7 mm | oui, à 0,2 mm de la limite |
| `f92_grand` : 2400 × 3200, JPEG | 1950 × 2600 | 7,5 mm | **non** |
| `g_s56` : 3024 × 4032, JPEG | 1950 × 2600 | 7,6 mm | **non** |
| `gp_s56` : 4032 × 3024, photo couchée, JPEG | 2600 × 1950 | 7,8 mm | **non** |
| `g_s56` dans la bêta 10 (pour comparer) | 1200 × 1600 | 6,5 mm | la règle aurait dit oui |
| `g_s56_fin` : bord déchiré de 0,8 mm | 1950 × 2600 | 6,7 mm | oui |
| `g_s56_nu` : sans bord déchiré | 1950 × 2600 | 5,5 mm | oui |
| `g_s56` avec du grain (bruit 12, puis 25) | 1950 × 2600 | 7,0 puis 6,6 mm | non, puis oui |
| `g_s56` assombrie | 1950 × 2600 | 5,5 mm | oui |
| `s56_large` : 900 × 1100, bord déchiré de 2,4 mm | 900 × 1100 | 10,6 mm | **non** |
| `s63` : trous de 6,3 mm, 900 × 1100 | 900 × 1100 | 7,3 mm | **non** |
| `s42` : trous de 4,2 mm, 900 × 1100 | 900 × 1100 | 7,0 mm | **non**, et 7 impacts pour 8 |

**Lecture :**
1. La taille « vue » est celle de la tache entière, bord déchiré compris. Elle s'écarte de la vraie taille, jusqu'à 5 mm, selon la définition de la photo, son format, son grain, son exposition. Autres relevés : trous de 7,65 mm vus 9,1 ; de 9 mm vus 8,1 ; de 7,0 mm vus 6,1 ; de 7,2 mm vus 6,6 (alerte) ; de 7,4 mm vus 7,8.
2. K et L se croisent : la même photo, analysée à la taille de la bêta 10, donne 6,5 mm (sous la limite) ; analysée en 2600 points, 7,6 mm (au-dessus).
3. Sur la même cible, l'alerte tient donc à peu de chose. La documentation dit que la seule vraie cible mal vue donne 5,8 mm, soit 1,1 mm de marge : je n'ai pas pu le revérifier (photos privées).
4. Cas voisin, photo floue (flou de 8 points sur 3024 × 4032, `v_s56_flou8`) : fond sombre non reconnu, 1 impact proposé, 0 trou trouvé sur 8, aucune alerte. C'est là que le tireur en aurait le plus besoin. Même analyse dans la bêta 10.

**Pourquoi majeur :** c'est le cas pour lequel K a été demandée (petits trous, rien de clair derrière, photo de téléphone), et l'essai F92 ne peut pas le voir. Réserve d'honnêteté : mes photos sont de synthèse ; seul un essai sur de vraies photos, à la taille du téléphone, dira si le bord déchiré réel pèse autant.

### B11-3. F92 et F93 laissent passer quatre versions faussées sur six — mineur

Contrôle négatif fait par moi : la page reçoit un `ecran-photo.js` modifié, F92 et F93 sont rejoués depuis une copie. Le projet n'est pas touché.

| Version faussée | F92 | F93 | Verdict |
| --- | --- | --- | --- |
| M1 : 1600 points au lieu de 2600 | réussi | échec | vue |
| M2 : la règle prend la taille indiquée avant la taille vue | échec | réussi | vue |
| M5a : limite à 5,5 mm au lieu de 6,9 | réussi | réussi | **non vue** |
| M5b : limite à 9,0 mm | réussi | réussi | **non vue** |
| M7 : repli sur la taille indiquée retiré | réussi | réussi | **non vue** |
| M10 : alerte non recalculée au changement de taille | réussi | réussi | **non vue** |

Sans modification, les deux essais réussissent chez moi (122,9 s). Le détail de ce qu'ils ne couvrent pas est en section 6.

### B11-4. Pendant « J'analyse la photo… », le bouton grisé rouvre le choix d'une photo ; deux analyses peuvent se croiser — mineur, hérité de la bêta 10

**Étapes (lecture de la première photo rallongée de 4 s par un retard posé sur `createImageBitmap` : condition simulée) :**
1. Écran « Photo », donner `s60.png`. Le message « J'analyse la photo… » s'affiche, le bouton est grisé (`aria-disabled="true"`, opacité 0,45).
2. Toucher le bouton grisé (toucher brut au doigt).
3. Dans le choix qui s'ouvre, donner `peu3_9.png`. Elle s'affiche : 3 impacts. Ajouter deux impacts du doigt : 5 impacts.
4. Attendre 5 s.

- Attendu : le bouton grisé ne fait rien. À défaut, la dernière photo choisie reste à l'écran avec ses retouches.
- Obtenu : le choix se rouvre. À l'étape 4, l'écran est remplacé sous le doigt par la première photo (8 impacts, alerte affichée) ; les deux retouches sont perdues.
- Preuve : `e5c_deux_photos.py`, capture `captures/e5c_v11.png`. Résultat identique avec la bêta 10 : ce n'est pas une régression.
- Portée : sans retard posé, processeur ralenti 4 fois, la phase où l'écran répond encore dure environ 0,1 s ; je n'ai pas réussi à y placer un toucher. Le risque existe si la lecture d'une grosse photo est lente sur le téléphone : à vérifier au stand.

### B11-5. Le deux-points de l'alerte passe seul en début de ligne à certaines largeurs — mineur

- Étapes : photo `s60.png`, écran « Vérifie les impacts », largeur d'écran de 348 à 356 points, texte normal.
- Attendu : « derrière : » reste d'un seul tenant.
- Obtenu : la deuxième ligne commence par « : je les vois mal, il peut en manquer ». L'espace avant le deux-points est une espace ordinaire (U+0020).
- Preuve : `e8b.py` (largeurs 320 à 430 par pas de 2 : écart à 348, 350, 352, 354, 356 ; aucun à 200 % de texte), `e8c.py`, capture `captures/e8c_deux_points_352.png`.
- Portée : la police est celle du système. Sur un iPhone, les coupures de ligne tomberont ailleurs : à regarder sur le téléphone.

### B11-6. Une photo très floue, acceptée par la bêta 10, est refusée par la bêta 11 — observation

- Étapes : `v_c56_flou12.jpg` (3024 × 4032, huit trous clairs de 5,6 mm, flou gaussien de 12 points), cible C50.
- Bêta 10 : acceptée, 9 impacts proposés, 8 trous trouvés sur 8. Bêta 11 : « La photo est floue. Reprends-la en tenant le téléphone immobile. »
- Même bascule avec des trous sombres (`v_s56_flou12`), où la bêta 10 ne trouvait aucun trou. Jusqu'à un flou de 8 points, les deux versions acceptent et donnent le même compte.
- Le message dit quoi faire. À surveiller au stand : une photo prise à main levée est-elle refusée plus souvent qu'avant ?

### B11-7. L'écran est figé pendant presque toute l'analyse — observation

Photo `g_s56.jpg`, 3024 × 4032, trois passages par réglage, de la remise de la photo à l'écran « Vérifie les impacts » :

| Processeur | Bêta 11 (2600 points) | dont écran figé | Bêta 10 (1600 points) |
| --- | --- | --- | --- |
| normal | 1,2 à 1,6 s | 1,1 à 1,5 s | 1,0 à 1,2 s |
| ralenti 4 fois | 3,8 à 4,4 s | 3,5 à 4,2 s | 3,4 à 4,1 s |
| ralenti 6 fois | 5,7 à 7,5 s | 5,3 à 7,0 s | 5,1 à 6,2 s |

- L coûte de 10 à 35 % de durée selon le réglage (moyennes de trois passages : 1,4 contre 1,1 s ; 4,1 contre 3,7 s ; 6,6 contre 5,6 s). L'analyse aboutit dans tous les cas, 8 impacts sur 8, série gardée ensuite.
- Le message « J'analyse la photo… » s'affiche en 0,1 s, puis rien ne bouge : texte fixe, aucun signe d'avancement.
- Touchers faits pendant le gel (là où la photo et « Valider » vont apparaître) : aucun impact ajouté par erreur, écran d'arrivée intact. « Retour » ou un onglet touché pendant la lecture : l'appli va où on le demande, rien ne se dessine par-dessus.
- Photo de 6048 × 8064 (48 millions de points) : analysée en 1,4 s, 8 impacts sur 8, dans Chromium.

### B11-8. Place et forme de l'alerte — observation

1. À 320 × 568, l'alerte fait 168 points de haut : à l'arrivée, 30 % de la photo seulement est visible. À 390 × 844 et 430 × 932, la photo est entière à l'écran.
2. Texte à 200 % : l'alerte fait 408 à 551 points de haut, la photo n'est plus à l'écran à l'arrivée (0 %). Elle reste atteignable en faisant défiler, et un toucher y pose bien un impact.
3. Avec trois messages empilés (« Tu as gardé… », le compte, l'alerte) à 320 points : photo à 660 points du haut ; à 200 % de texte, à 1874 points.
4. Seule la couleur du bord gauche distingue l'alerte du compte juste au-dessus (brun contre bleu) : ni pictogramme ni mot d'alerte. Contrastes mesurés : texte 13,9 pour 1, bord 5,5 pour 1.
5. À l'arrivée sur l'écran, le curseur est sur la page, pas sur le titre (inchangé depuis la bêta 10).

### B11-9. L'alerte et le message sur les coups donnent deux explications — observation

- Étapes : `s60.png`, puis « 12 » dans « Coups tirés sur cette cible ».
- L'alerte dit « il peut en manquer beaucoup ». Le message d'écart, plus bas, dit : « il en manque 4. Aucun trou ne me paraît assez grand pour une balle de plus : touche l'endroit du trou oublié. Plusieurs balles ont pu passer dans le même trou, ou l'une est hors du carton. » Il n'évoque pas les trous mal vus.
- Preuve : capture `captures/e2_alerte_et_coups.png`.

### B11-10. Bizarreries de l'analyse sur petites photos, identiques dans la bêta 10 — observation, hérité

| Photo (900 × 1100 sauf mention) | Obtenu, bêta 11 et bêta 10 |
| --- | --- |
| `biaisfort56` : huit trous sombres de 5,6 mm, photo très de biais | 68 impacts proposés, « Beaucoup de marques… » affiché ; 91 avec « 4,5 mm » |
| `s45_large` : huit trous sombres de 4,5 mm, bord déchiré de 2,4 mm | « Je n'ai vu aucun impact » sans taille ; 25 impacts avec « 4,5 mm » ; 8 avec « 7,65 mm » |
| `mini56` : 300 × 360 | acceptée, aucun impact, pas de refus « trop petite » |
| `paquets90` : dix balles de 9 mm en deux paquets | 20 impacts sans taille, 10 avec « 9 mm » |

### B11-11. Documents de la livraison — observation

1. À l'heure de mon contrôle, `docs/preuve-de-test-1.0.0-beta.11.md` et `docs/trace-des-modifications-1.0.0-beta.11.md`, cités par le README, n'existent pas encore. Normal si la preuve attend le contrôle négatif en cours ; à vérifier avant la livraison (règle 3 du projet).
2. Le README annonce 31 impacts au lieu de 23 sur la cible difficile ; `docs/essai-analyse-photos.md` donne 33 au lieu de 24 pour la même cible. Deux moyens de mesure (appli, banc), mais rien ne le dit à côté des chiffres.
3. La phrase « La règle regarde la taille des trous vus, pas celle que le tireur indique » (`essais/trace-1.0.0-beta.11.json`, titre de F92) est inexacte : voir B11-1.

## 5. Ce qui tient

### Point 1, K et L

1. Texte de l'alerte : exact au caractère près à chaque affichage, tutoiement, aucun mot technique, aucune faute. Sur 46 photos à l'attendu ferme, sans taille indiquée : 34 conformes, 12 écarts (4 fausses alertes de B11-1, 8 alertes absentes de B11-2 et B11-10).
2. Jamais d'alerte pour des trous clairs (4,5, 5,6 et 9 mm ; petite et grande photo), pour une cible sans trou, pour huit trous sombres de 7,65, 8 ou 9 mm, pour trois trous sombres de 9 mm.
3. Alerte affichée pour huit trous sombres de 6,0, 6,5, 6,8, 7,0 et 7,2 mm, pour vingt trous sombres de 5,6 mm, photo de biais, photo de 480 × 600, photo de 1200 × 1600, pistolet 10 m aux plombs de 4,5 mm, C200 à 50 %.
4. L : 3024 × 4032 analysée en 1950 × 2600 ; 4032 × 3024 en 2600 × 1950 ; 1951 × 2601 en 1950 × 2600 ; 1950 × 2600, 1200 × 1600, 480 × 600 et 300 × 360 gardent leur taille. Huit impacts sur huit à moins de 0,1 mm sur toutes les grandes photos nettes. Photo gardée avec la série : 550 × 550 points, 26 ko, inchangée par L.
5. `diff -r` contre la bêta 10 : seuls `js/app.js` (une ligne), `js/ecran-photo.js` et `sw.js` (une ligne) diffèrent. La liste hors ligne de `sw.js` nomme les 33 fichiers de `app/` autres que `sw.js` lui-même ; le cache du navigateur en garde 34 avec la page d'entrée.

### Point 2, gestes : 33 vérifications, aucun écart

L'alerte reste après « Voir toute la cible », « Voir de près », quatre « Tourner » (impacts revenus à leur place, écart 0,000 mm), quatre « Annuler », un ajout, un retrait, tous les impacts retirés, 12 coups annoncés, un passage par l'onglet Progression, retour arrière puis avancer. Elle disparaît avec une autre photo qui ne la mérite pas, revient avec la première. Rien de périmé : ni après « Choisir une autre photo » sans rien choisir, ni après un fichier illisible, ni après une cible neuve, ni après rechargement, ni après un changement de cible à la main. Quand l'appli propose une autre cible : aucune alerte sur la question ; après « Garder », « Changer de cible » puis « Analyser avec », l'alerte est recalculée pour la nouvelle cible.

### Point 3, mise en page : 50 vérifications, un écart (B11-5)

Rien ne dépasse à 320, 390 et 430 points, texte normal et à 200 %, ni téléphone couché. L'alerte est entière, entre le compte et la photo. `role="status"`, vue par le navigateur comme région d'annonce ; elle quitte l'arbre d'accessibilité quand elle disparaît et y revient. Au clavier : les ronds, puis les boutons ; Entrée retire un rond, l'alerte reste.

### Point 4, régressions : 63 vérifications, 4 écarts (tous B11-1)

1. « Valider » : « Série gardée. Ta progression est à jour. » ; dans la base, série « photo », bons impacts (écart 0,000000 mm avec l'écran de correction), dont celui ajouté à la main, sans celui retiré ; coups annoncés gardés ; taille choisie gardée.
2. Bonne photo gardée : sous chaque impact détecté, la photo gardée montre un trou (gris 11 à 14 pour les sombres, 233 à 235 pour les clairs). Après « Choisir une autre photo », c'est la seconde qui est gardée. Après un quart de tour, photo et impacts tournent ensemble.
3. Progression : ligne de la série, vignette avec les bons impacts (0,005 mm), série rouverte avec ses marques. Écran Tir : « Dernière série » et sa vignette.
4. Sans stockage (IndexedDB retirée) : l'écran Photo prévient, l'alerte s'affiche, le résultat s'affiche sans dire « Série gardée », la série est dans la Progression tant que la page reste ouverte.
5. Hors ligne (service hors ligne actif, réseau coupé, page rechargée) : l'appli se rouvre en 1.0.0-beta.11, la photo est analysée, l'alerte s'affiche, la série se garde et se retrouve après une seconde relance. Aucune requête ratée, aucune requête vers l'extérieur.

### Parcours complet, film injecté à la place de la caméra : 11 vérifications, aucun écart

Ouverture ; cible trouvée seule en 2,9 s (centre à 0,3 point, échelle 1,264 pour 1,263 mm par point) ; 4 impacts pour 4 tirs, écart maximal 2,2 mm ; « Annuler le dernier impact » : 3, non recompté ensuite ; « Terminer » : série gardée, 3 impacts en base ; retrouvée dans la Progression ; relancée sans réseau, rouverte avec ses 3 impacts.

### Point 7, textes publics

Recherche en mots entiers dans 1327 fichiers texte de `app/`, `docs/`, `essais/` et `README.md` : aucun nom d'appli existante (22 noms cherchés), aucun modèle d'arme réel (une soixantaine de marques et modèles), aucune civilité suivie d'un nom, aucun nom de club (« du club », « ton club » : génériques). Deux remarques, déjà faites au contre-essai de la bêta 2 et laissées au propriétaire : son prénom figure deux fois dans `essais/rapport-testeur-1.0.0-beta.2.md`, et l'adresse en ligne de l'appli, citée 27 fois, porte un identifiant formé sur ce prénom. Ce n'est ni un nom de famille ni un nom de club.

## 6. F92 et F93 : ce qu'ils prouvent, ce qu'ils ne couvrent pas

**F92 prouve :** sur une photo de 900 × 1100, l'alerte s'affiche avec son texte exact, son rôle, sa place ; elle reste si 9 mm est indiqué et après une retouche ; elle est absente pour des trous clairs, pour de gros trous sombres (même avec 5,6 mm indiqué), pour de petits trous clairs ; la série se garde.

**F92 ne couvre pas :**
1. Le cas où moins de trois trous ronds sont mesurés : toutes ses photos ont une taille vue. D'où M7 et M10 non vues, et B11-1.
2. La limite : ses deux photos à fond sombre donnent 5,4 et 9,2 mm. Toute limite entre 5,5 et 9,1 mm passe (M5a, M5b). Seul le test Node fixe la valeur 6,9, pas son effet à l'écran.
3. Une photo à la taille d'un téléphone, en JPEG : B11-2.
4. Les gestes : « Voir toute la cible », « Tourner », « Annuler », quitter et revenir, recharger, changer de cible. Je les ai faits : conformes.
5. Les largeurs 320 et 430, le gros texte. Faits : conformes, sauf B11-5.
6. La photo visible sous l'alerte : la valeur `photoVisible` est calculée et écrite dans le constat, jamais vérifiée.
7. L'annonce : seul l'attribut `role` est lu.

**F93 prouve :** une photo de 2400 × 3200 est analysée en 1950 × 2600 ; avec « 5,6 mm » indiqué, 8 impacts sur 8 à moins de 1,5 mm ; une photo de 900 × 1100 garde sa taille ; processeur ralenti 4 fois, l'analyse aboutit et la série se garde.

**F93 ne couvre pas :**
1. Le gain : sur mes grandes photos de trous clairs ou sombres, la bêta 10 en 1600 points trouve aussi 8 trous sur 8. F93 prouve la taille d'analyse, pas que l'appli voit mieux. Le gain n'est établi que par le banc sur les photos réelles, que je n'ai pas pu rejouer.
2. La durée : aucune borne. Toute durée sous le délai de 40 s passe. Ni ralenti 6 fois, ni mesure de l'écran figé.
3. Photo couchée, limite exacte (2600 et 2601), JPEG, 48 millions de points. Faits : conformes.
4. La taille « Je ne sais pas » : F93 indique 5,6 mm avant de compter.
5. Les touchers pendant l'analyse.
6. De petits trous sombres sur une grande photo : sa grande photo a des trous clairs.

## 7. À vérifier (non reproduit, ou hors de ma portée)

1. Fréquence réelle de B11-2 : sur de vraies photos de petits trous sans rien de clair derrière, à la taille du téléphone, la taille vue reste-t-elle sous 6,9 mm ? Une seule vraie cible l'établit aujourd'hui.
2. Fréquence réelle de B11-1 : sur un vrai carton de 5 ou 10 coups de gros calibre, bien groupés, sur fond sombre, y a-t-il au moins trois trous ronds mesurés ?
3. B11-4 sans retard simulé : la lecture d'une grosse photo sur le téléphone laisse-t-elle le temps de toucher le bouton grisé ?
4. Lecteur d'écran : l'alerte est-elle lue à l'arrivée sur « Vérifie les impacts » ? Elle est écrite dans la page dès son dessin, puis montrée dans le même instant : certains lecteurs n'annoncent pas une région déjà remplie.
5. Chiffres du README (23 puis 31 impacts) et du banc (24 puis 33) sur la cible difficile.

## 8. Ce que je n'ai PAS pu vérifier

| Quoi | État | Raison |
| --- | --- | --- |
| K et L sur les photos de vraies cibles | non lancé | dossier privé, interdit d'accès |
| Safari et iPhone : lecture des photos HEIC, sens de la photo, mémoire, police du système | non lancé | Chromium sous Linux seulement |
| Durée et gel sur un vrai téléphone | non lancé | le ralentissement du processeur sur une machine partagée n'est qu'une approximation |
| Voix du lecteur d'écran | non lancé | seul l'arbre d'accessibilité est lisible ici |
| Suite complète `test_appli.py` (93 essais) | non lancé | interdit sans `--seulement` ; seuls F92 et F93 rejoués, depuis une copie |
| `essais/controle_negatif.py` | non lancé | interdit ; remplacé par six versions faussées de mon cru, sur F92 et F93 seulement |
| Autres tests Node que `photo.test.mjs` | non lancé | code non touché par la bêta 11 ; `photo.test.mjs` seul a pris 300 s sur la machine chargée |
| Passage d'un téléphone de la bêta 10 en ligne à la bêta 11 (`test_passage.py`) | non lancé | demande la version en ligne ; aucune adresse hors de localhost autorisée |
| Version en ligne | non lancé | même raison |
| Photo avec sens d'image enregistré à part (photo prise téléphone tourné) | non lancé | aucune photo de ce type fabriquée |
| Contenu des 891 images du dépôt (noms visibles sur une capture) | non lancé | recherche faite sur les fichiers texte seulement |
| Preuve de test et trace de la bêta 11 dans `docs/` | non lancé | fichiers absents à l'heure du contrôle |

## 9. Essais terrain à ajouter (téléphone réel)

1. Même cible aux petits trous, sans rien derrière, photographiée de près puis de plus loin, avec l'appareil photo du téléphone : l'alerte s'affiche-t-elle les deux fois ? Noter la taille affichée si l'alerte « cela ne colle pas à la taille choisie » paraît. (B11-2 ; complète T103.)
2. Carton de gros calibre sur fond sombre, un ou deux trous, puis un groupement serré, sans arme enregistrée : l'alerte « Petits trous » reste-t-elle absente ? (B11-1 ; complète T104.)
3. Arme de gros calibre enregistrée, photo d'un carton de petits trous sans rien derrière : l'alerte s'affiche-t-elle ? (B11-1.)
4. Photo prise à main levée, un peu floue : est-elle refusée comme « floue » ? Plus souvent qu'avec la version précédente ? (B11-6.)
5. Photo de 12 puis de 48 millions de points prise à l'instant : secondes d'attente, écran figé ou non, l'appli se recharge-t-elle toute seule ? (B11-7 ; complète T106.)
6. Pendant « J'analyse la photo… », toucher le bouton grisé : le choix d'une photo se rouvre-t-il ? (B11-4.)
7. Avec VoiceOver : l'alerte est-elle lue à l'arrivée sur « Vérifie les impacts » ?
8. Sur l'écran du téléphone : le deux-points de l'alerte est-il en début de ligne ? La photo se voit-elle sous l'alerte sans faire défiler ? (B11-5, B11-8.)

## Second contrôle (1er janvier 2027, après correction)

Contrôle court, mêmes moyens et mêmes interdits. Le code a changé après le premier contrôle : `app/js/ecran-photo.js` seulement (règle `malVue(infos, calibreMm)`, espace insécable). Le numéro de version est resté 1.0.0-beta.11 : sans effet si le premier état n'a jamais été mis en ligne, ce que je ne peux pas vérifier.

### Avis

**Livrable avec réserves.** B11-1 (fausses alertes sans taille indiquée), B11-3 et B11-5 sont levés. Aucune régression sur l'écran « Vérifie les impacts ». Réserve : l'alerte reste peu fiable dans son propre cas d'usage. Sur mes 24 photos de petits trous sur fond sombre, elle s'affiche 11 fois sans taille indiquée et 19 fois avec la bonne taille. La limite écrite dans la trace (« si le tireur n'a pas indiqué la taille ») est plus étroite que ce que je reproduis : voir S2-1 et S2-2.

Niveau de confiance : élevé sur le comportement relevé ; moyen à faible sur sa fréquence avec de vraies photos, pour la même raison qu'au premier contrôle.

### Chiffres

**230 vérifications : 204 conformes, 26 écarts.**

| Point | Script | Vérifications | Conformes | Écarts |
| --- | --- | --- | --- | --- |
| 1. Nouvelle règle, 38 photos × 7 tailles indiquées | `e10_second.py` | 114 | 96 | 18 |
| 1. Arme enregistrée (5,6 mm, 9 mm, 6,5 mm) × 7 photos ; 2. deux-points | `e11_second_divers.py` | 27 | 19 | 8 |
| 4. Gestes de l'écran, rejoués | `e2_gestes.py` | 33 | 33 | 0 |
| 4. Série gardée, quart de tour, sans stockage, hors ligne, rejoués | `e4_regressions.py` | 44 | 44 | 0 |
| 3. F92 et F93 sans modification, puis 8 versions faussées | `mutants2.sh` | 10 | 10 | 0 |
| Différences avec le premier état, caractère avant le deux-points | | 2 | 2 | 0 |

### Ce qui est levé

1. **B11-1, fausses alertes sans taille indiquée : levé.** Un ou deux trous de 9 mm, groupement de 9 mm, deux paquets de 9 mm, sans arme ni taille : plus d'alerte. Avec « 9 mm » indiqué : pas d'alerte non plus.
2. **La règle annoncée est bien celle de l'écran.** Sur 38 photos et 7 tailles indiquées (266 relevés), l'alerte est affichée exactement quand : fond sombre ET ((taille indiquée ≤ 6,9 mm ET pas de contradiction) OU taille vue ≤ 6,9 mm). Aucune alerte sur les trous clairs ni sur la cible neuve, quelle que soit la taille indiquée. Par le choix « Taille des trous » comme par l'arme enregistrée : même résultat.
3. **B11-5 : levé.** Espace insécable (U+00A0) avant le deux-points. De 320 à 430 points, point par point (111 largeurs), texte normal et à 200 % : le deux-points n'est jamais seul en début de ligne. Rien ne dépasse.
4. **B11-3 : levé.** Mes six versions faussées, refaites sur la nouvelle règle, sont toutes vues, plus deux autres :

| Version faussée | F92 | F93 | Tests Node de la règle |
| --- | --- | --- | --- |
| M1 : 1600 points au lieu de 2600 | réussi | échec | 1 échec |
| M2 : la taille indiquée compte même contredite | échec | réussi | 1 échec |
| M5a : limite à 5,5 mm | échec | réussi | 3 échecs |
| M5b : limite à 9,0 mm | échec | réussi | 3 échecs |
| M7 : taille indiquée ignorée | échec | réussi | 1 échec |
| M10 : alerte non recalculée au changement de taille | échec | réussi | aucun (normal : c'est l'écran qui est faussé) |
| M11 : ancien repli sur la taille par défaut remis | échec | réussi | 1 échec |
| M12 : fond sombre non exigé | échec | échec | 1 échec |

   Sans modification : F92 et F93 réussis. Les tests Node lancés sont les cinq de la règle et de la taille d'analyse, depuis une copie du projet ; le reste de `photo.test.mjs` n'a pas été relancé (non lancé : cinq minutes sur cette machine, et il ne lit pas le fichier modifié).
5. **Aucune régression trouvée** : gestes (33 sur 33), série gardée avec les bons impacts et la bonne photo, quart de tour, sans stockage, hors ligne (44 sur 44), aucune erreur de console.

### Constats

#### S2-1. Sans taille indiquée, de petits trous sombres bien séparés ne déclenchent plus l'alerte — majeur, créé par la nouvelle règle (limite annoncée, mais plus large que décrite)

**Étapes :**
1. Contexte neuf, cible C50, aucune arme. « Analyser une photo », donner `s56.png` (900 × 1100, huit trous de 5,6 mm plus sombres que l'encre, bien séparés, de face).
2. Lire l'écran, taille sur « Je ne sais pas : estime-la ».

- Attendu : l'alerte. C'est le cas pour lequel elle existe, et le premier état de la bêta 11 l'affichait.
- Obtenu : aucune alerte. Fond sombre vrai, taille vue vide, 8 impacts proposés. En choisissant « .22 LR (5,6 mm) », l'alerte paraît.
- Même résultat : `s45`, `s50`, `paysage56` (huit trous chacune), `peu1_56`, `peu2_56`, `peu3_56`. Soit 7 photos sur 24.
- La limite est écrite comme « moins de trois trous ronds mesurés ». Ici les cartons portent huit trous séparés : c'est la mesure qui ne les juge pas ronds sur une photo peu définie (1,5 point par millimètre).
- Atténuation constatée : sur ces écrans le compte dit « Indique la taille des trous, plus bas » quand des ronds sont à vérifier ; si le tireur le fait, l'alerte vient.

#### S2-2. B11-2 non levé, et la limite écrite est incomplète : même avec la bonne taille indiquée, pas d'alerte quand le bord déchiré gonfle la taille vue — majeur, fréquence réelle inconnue

**Étapes :**
1. Matériel : enregistrer une arme de calibre « .22 LR (5,6 mm) », distance 25.
2. « Analyser une photo », donner `g_s56.jpg` (3024 × 4032, huit trous sombres de 5,6 mm, bord déchiré de 1,4 mm).

- Attendu, d'après la trace (« si le tireur n'a pas indiqué la taille des trous, l'alerte ne s'affiche pas ») : la taille étant indiquée, l'alerte s'affiche.
- Obtenu : aucune alerte. À la place : « Les trous de cette photo font environ 8 mm : cela ne colle pas à la taille choisie, « .22 LR (5,6 mm) ». Vérifie la taille des trous… » Le tireur a raison, l'écran lui dit le contraire.
- Preuve : taille vue 7,6 mm, contradiction vraie (au-delà de 1,4 fois 0,95 fois la taille indiquée, soit 7,45 mm pour 5,6), capture `captures/e11_arme22_grande_photo.png`.
- Même résultat avec la bonne taille choisie à la main : `f92_grand` (vus 7,5 mm), `gp_s56` (7,8), `s56_large` (10,6), `s42` avec « 4,5 mm » (7,0). Sans taille indiquée, s'y ajoute `s63` (7,3) : limite annoncée.
- Le message « cela ne colle pas » existait déjà au premier état sur ces photos ; je ne l'avais pas relevé. Il vient de la même cause que B11-2 (taille vue, bord déchiré compris) et bloque maintenant l'alerte.

#### S2-3. Fausse alerte « Petits trous » quand une petite taille est reprise de l'arme et que rien ne la contredit — mineur, créé par la nouvelle règle

**Étapes :**
1. Matériel : enregistrer une arme de calibre « .22 LR (5,6 mm) ».
2. « Analyser une photo », donner `peu2_9.png` (deux trous sombres de 9 mm), puis `groupe90.png` (sept balles de 9 mm en un trou, deux trous seuls).

- Attendu : pas d'alerte, les trous font 9 mm.
- Obtenu : alerte « Petits trous… » sur les deux. La taille vient de l'arme par défaut (« Taille reprise de ton arme »), sans geste du tireur sur cet écran. Taille vue vide : rien ne contredit. Capture `captures/e11_arme22_deux_gros_trous.png`.
- Avec huit trous de 9 mm (`s90`, vus 8,1 mm) la contradiction joue : pas d'alerte avec l'arme de 5,6 mm. Mais avec une arme de « 6,5 mm », l'alerte s'affiche sur `s90` : 8,1 mm ne contredit pas 6,5 (seuil à 8,9).
- Conforme à la règle annoncée ; c'est la règle qui le permet. Touche le tireur qui a deux armes et photographie le carton de la seconde.

#### Autres relevés

1. Arme de 9 mm enregistrée et carton de petits trous (`s56`, taille vue vide ; `g_s56`, vus 7,6 mm) : pas d'alerte. La taille indiquée est fausse ; la règle ne peut pas le savoir.
2. Non repris dans ce contrôle, comme annoncé : B11-4, B11-6 à B11-11. `docs/preuve-de-test-1.0.0-beta.11.md` et la trace dans `docs/` sont toujours absentes à l'heure de ce second contrôle.

### Essais terrain à ajouter ou préciser

1. Petits trous sans rien derrière, aucune arme, « Je ne sais pas » : l'alerte s'affiche-t-elle ? Sinon, s'affiche-t-elle dès que la taille est indiquée ? (S2-1.)
2. Arme de petit calibre enregistrée, photo prise avec le téléphone : l'alerte s'affiche-t-elle, ou bien le message « cela ne colle pas à la taille choisie » ? (S2-2.)
3. Deux armes, la petite par défaut, carton de la grosse avec peu de trous ou un groupement serré : « Petits trous » s'affiche-t-il à tort ? (S2-3.)

## Troisième contrôle (2 janvier 2027 : « Mes courbes » répété en bas d'une série)

Contrôle court, mêmes moyens et mêmes interdits. Seul le changement d'ergonomie est jugé ici ; les réserves du second contrôle sur l'alerte (S2-1, S2-2, S2-3) ne sont pas rejouées.

### Avis sur ce changement

**Livrable sans réserve.** Le bouton du bas est présent, à sa place et avec ses mots sur les neuf chemins essayés ; il ramène toujours aux courbes, en haut de Progression. Les boutons voisins marchent comme avant, un doigt qui rebondit ne déclenche rien, aucune régression trouvée. Un constat mineur sur l'essai F94, deux observations.

### Ce qui a changé, vérifié par moi

1. `app/js/ecran-photo.js` : des commentaires seulement, comparé à ma propre copie du second contrôle (et à `/tmp/photo25/b11/app.v2`, lue sans y toucher).
2. `app/js/app.js` : trois lignes dans l'écran d'une série (un commentaire, le bouton `btn-courbes-bas`, son geste). L'écran d'une série s'allonge de 68 points.
3. Le numéro de version reste 1.0.0-beta.11 pour un troisième état du code : sans effet tant que rien n'a été mis en ligne, ce que je ne peux pas vérifier.

### Chiffres

**75 vérifications : 72 conformes, 3 écarts.**

| Point | Script | Vérifications | Conformes | Écarts |
| --- | --- | --- | --- | --- |
| 1 et 4. Neuf chemins vers l'écran d'une série, retour du navigateur | `e12_troisieme.py chemins film` | 26 | 26 | 0 |
| 2. Boutons voisins | `e12_troisieme.py voisins` | 6 | 6 | 0 |
| 2. Doigt qui rebondit sur le bouton du bas | `e13_rebond.py` | 16 | 16 | 0 |
| 3. Mise en page, clavier, noms annoncés, contraste | `e12_troisieme.py page`, `e14.py` | 18 | 17 | 1 |
| Différences de code | | 2 | 2 | 0 |
| 5. F94 sans modification, puis 6 versions faussées | `mutants3.sh` | 7 | 5 | 2 |

Deux erreurs de mes propres essais, écartées du compte : un premier essai du rebond plaçait le bouton sous la barre d'onglets (le toucher tombait sur un onglet, pas sur le bouton), refait dans `e13_rebond.py` ; et mon contrôle « rien hors largeur » comptait deux cercles du tracé de la cible, rognés par leur cadre et identiques avant le changement.

### Ce qui tient

1. **Chemins** (bouton présent, « Mes courbes », style secondaire, ordre « Mes courbes », « Nouvelle série », « Supprimer cette série », 12 points au-dessus de « Nouvelle série », bouton du haut toujours là ; un toucher mène à Progression, défilement 0) : après une photo validée ; série ouverte depuis Progression ; page rechargée sur la série ; après un tir simulé (« Essayer sans caméra ») ; série interrompue reprise (« Garder et voir le résultat ») ; sans stockage ; hors ligne (code venu du cache) ; hors ligne et page rechargée ; après un tir en direct, mon film injecté à la place de la caméra.
2. **Retour du navigateur** : série, bouton du bas, retour : on revient sur la série ; retour : Progression ; avancer deux fois : Progression, en haut. Même historique qu'avec le bouton du haut.
3. **Voisins** : « Un coup hors du carton ? » ouvre « Coups tirés » ; « Changer l'arme ou la distance de cette série » ouvre « Réglage de cette série » ; « Supprimer cette série » puis « Garder la série » ne supprime rien, puis « Supprimer » efface (3 séries, puis 2) et Progression l'annonce ; « Nouvelle série » reste le seul bouton principal et mène à l'écran Photo pour une série d'après photo.
4. **Doigt qui rebondit** : second toucher au même endroit 0, 60, 150 et 280 ms après le premier, trois passages chacun. À cet endroit, Progression montre un bouton de record qui ouvre une série : rien ne s'ouvre, l'état est celui d'un seul toucher. Un second toucher posé 520 ms après ouvre cette série : ce n'est plus un rebond, c'est normal. Limite de l'essai : le bouton n'a pu être placé qu'à une hauteur d'écran (y = 499), la fin de la page ne permettant pas d'autre position sur mes séries.
5. **Mise en page** : à 320, 390 et 430 points, texte normal et à 200 %, la page ne dépasse pas, le bouton tient dans la largeur, ses mots sont entiers, il fait 56 points de haut (68 à 116 en gros texte). Arrivé en bas de la série, il est à l'écran au-dessus des onglets, sauf le cas de T3-2.
6. **Clavier** : ordre « Mes courbes » du haut, date, coups, arme, « Mes courbes » du bas, « Nouvelle série », « Supprimer », puis les onglets. Cerne visible sur le bouton du bas (trait plein de 3 points), bouton à l'écran quand il reçoit le curseur. Entrée mène à Progression, curseur sur le titre.
7. **Contraste du bouton secondaire** : texte 7,4 pour 1 sur son fond blanc ; bord de 2 points à 6,5 pour 1 sur le fond de page.

### Constats

#### T3-1. F94 laisse passer deux versions faussées sur six — mineur (essai, pas appli)

| Version faussée de `app.js` | F94 |
| --- | --- |
| N1 : bouton du bas sans effet | échec : vue |
| N2 : il mène à l'onglet Tir | échec : vue |
| N3 : il est placé sous « Nouvelle série » | échec : vue |
| N6 : absent sur une série tirée en direct | échec : vue |
| N4 : absent sur une série d'essai (tir simulé) | réussi : **non vue** |
| N5 : il remplace la page au lieu d'y aller (le retour du navigateur ne ramène plus à la série) | réussi : **non vue** |

Sans modification, F94 réussit chez moi (5,3 s). F94 n'ouvre que des séries tirées en direct et une série d'après photo, et n'essaie pas le retour du navigateur. J'ai fait les deux à la main : conformes (points 1 et 2 ci-dessus). Il ne couvre pas non plus : série interrompue, sans stockage, hors ligne, rechargement, clavier, texte à 200 %, doigt qui rebondit, largeur de 430 points.

#### T3-2. À 320 points et texte à 200 %, le bouton du bas n'est plus à l'écran quand on est tout en bas — observation

Chacun des trois boutons fait alors 116 points de haut, pour 460 points d'écran utile : en bas de page on voit « Nouvelle série » et « Supprimer », il faut remonter d'un cran pour « Mes courbes ». Aux cinq autres réglages, les trois boutons sont à l'écran ensemble. Capture `captures/e12_320-gros.png`.

#### T3-3. Deux boutons du même nom pour le lecteur d'écran — observation

Le navigateur annonce deux boutons « Mes courbes » sur l'écran (la flèche n'entre pas dans le nom). Ils font la même chose : rien de trompeur. Reste à entendre au téléphone si la répétition gêne dans la liste des boutons.

### Ce que je n'ai pas pu vérifier

| Quoi | État | Raison |
| --- | --- | --- |
| Voix de VoiceOver sur les deux boutons | non lancé | seul l'arbre d'accessibilité est lisible ici |
| Pouce sur un vrai téléphone, plein jour, geste de retour de Safari | non lancé | Chromium sous Linux seulement |
| Suite complète et `controle_negatif.py` | non lancé | interdits ; F94 seul rejoué, depuis une copie |
| Série avec munitions (bloc de plus au-dessus des trois boutons) | non lancé | faute de temps dans ce contrôle court |
| Rebond à d'autres hauteurs d'écran | non lancé | une seule position possible avec mes séries |

### Essais terrain à ajouter

1. En bas d'une série, d'une main : « Mes courbes » se trouve-t-il sans chercher, sans toucher « Nouvelle série » par erreur ?
2. Après « Mes courbes » du bas : arriver en haut de Progression te convient-il, ou cherches-tu la ligne de la série que tu viens de quitter ?
3. Avec VoiceOver : les deux boutons « Mes courbes » gênent-ils ?
