# Rapport du testeur indépendant : version 1.0.0-beta.8

- Contrôle du 31 décembre 2026, de 09 h 13 à 10 h 45 (temps universel). Version contrôlée : 1.0.0-beta.8, non publiée, servie par le coordinateur sur `http://127.0.0.1:8090/app/` (source `app/`). Version de comparaison : la bêta 7 telle qu'en ligne (`/tmp/beta7/app`), servie par moi sur le port 8097.
- Méthode : vrai navigateur (Chromium sans écran, format téléphone 390 x 844, tactile), sans lire le code de l'appli avant d'essayer. Les analyses en série passent par les modules de vision de chaque version, chargés tels quels dans Node, puis les résultats qui comptent sont rejoués dans le navigateur.
- Trois natures de résultat, toujours dites : **photo réelle** (les sept photos privées de `replica/cibles-reelles/`), **synthèse** (photos fabriquées par le générateur de l'équipe, retouchées par moi), **tir simulé** (essai sans caméra). Rien ici n'est un résultat de stand.
- Je teste, je ne corrige pas. Rien n'a été modifié dans `app/` : les 32 empreintes relevées au début sont identiques à la fin (`/tmp/ce8/preuves/0-empreintes-app.txt` et `9-empreintes-app-fin.txt`).
- Mes scripts et mes preuves en texte sont hors du projet : `/tmp/ce8/scripts/` et `/tmp/ce8/preuves/`. Aucune image tirée des photos privées n'est dans `essais/` ni `docs/` ; mes agrandissements de travail (`/tmp/ce8/prive/`) sont supprimés.

## Verdict

*Verdict du premier passage. Il est mis à jour à la fin de ce rapport, dans « Second contrôle ».*

**Livrable, à mon avis, avec une réserve à traiter avant la mise en ligne.** La décision ne m'appartient pas.

- Ce qui est acquis : sur les trois photos réelles à fond sombre, la bêta 8 fait nettement mieux que la bêta 7, y compris sur la photo de contrôle que la règle n'avait pas vue (IMG_4451 avec « 9 mm » : 24 trous nets retrouvés sur 26 en Node et 23 dans le navigateur, au lieu de 13 ; plus aucune marque hors d'un trou, au lieu de 5). Sur les trois photos à fond clair ou brun, elle propose exactement les impacts de la bêta 7. La carabine 100 m, le retrait du 300 m, le renvoi des gongs vers le Minuteur et le curseur du clavier tiennent tous mes essais.
- La réserve (constat B8-1, synthèse) : un groupement serré, qui ne fait plus qu'un seul trou à peu près rond, est compté pour **un seul impact**, là où la bêta 7 en proposait la plupart. C'est l'envers de la règle « un trou rond plus grand que la taille reste un seul impact ». Le rond est bien marqué « à vérifier », mais le message qui suit oriente mal. Je n'ai pas de photo réelle de ce cas : c'est à corriger, ou au minimum à écrire dans les limites connues et à l'écran, avant de publier.
- Le constat B7-1 de la bêta 7 (ombre fine prise pour des trous) n'est pas corrigé, et il est un peu pire sur une ombre fine quand la taille est indiquée.

Confiance : forte sur les chiffres des photos réelles (deux relevés indépendants concordants) et sur la carabine 100 m en synthèse ; moyenne sur la portée réelle de B8-1 et de B8-2, qui ne reposent que sur des photos de synthèse ; nulle sur le téléphone réel (rien n'y a été essayé).

## Bilan chiffré

| Lot | Contrôles | Réussis | Échecs |
|---|---|---|---|
| Photos réelles dans le navigateur (A, B) | 6 | 4 | 2 (mon attente trop stricte) |
| Synthèse dans le navigateur (C) | 9 | 5 | 4 (B8-1 deux fois, B8-2, B8-4) |
| Coups annoncés (D) | 20 | 18 | 2 (sur la bêta 7, pour comparer) |
| Carabine 100 m et page « Ta cible » (E) | 27 | 27 | 0 |
| Tireur resté sur 300 m (E) | 9 | 9 | 0 |
| Durée, processeur ralenti (F) | 6 | 3 | 3 (B8-1, un impact de moins dans l'amas de 5) |
| Curseur du clavier (G) | 3 | 3 | 0 |
| Mon lot de non-régression (G) | 72 | 72 | 0 |
| **Mes contrôles dans le navigateur** | **152** | **141** | **11** |
| Suite de l'équipe rejouée | 75 | 75 | 0 |
| Passage bêta 7 vers bêta 8 (essai de l'équipe) | 9 | 9 | 0 |
| Tests du code pur | 190 | 190 | 0 |

En plus, en Node : 334 analyses de photos de synthèse par version (C), 2 471 cas de reconnaissance de la cible (E), 12 analyses de photos réelles par version (A, B). Aucun contrôle « non lancé » dans ces lots ; ce qui n'a pas été essayé est listé plus bas.

## Constats, par gravité

Échelle : bloquant (perte de données, fonction principale inutilisable) ; important (compte faux sans que l'appli le dise clairement, ou fonction fausse) ; mineur. Aucun constat bloquant.

### Importants

**B8-1. Un groupement serré qui ne fait qu'un trou rond est compté pour un seul impact (synthèse ; régression par rapport à la bêta 7).**

- Étapes : page neuve ; cible C50 ; créer une arme de 9 mm dans Matériel ; « Analyser une photo » ; photo de synthèse `r-rosace-7mm.png` (7 balles de 9 mm, une au centre et six autour, centres à 7 mm : un seul trou de 23 mm ; plus 3 trous isolés). Fabrication : `/tmp/ce8/scripts/gen8b.mjs`. Puis écrire 10 dans « Coups tirés » et toucher « Ajouter le doublé le plus probable ».
- Vu, bêta 8 : 4 impacts proposés (1 à vérifier) pour 10 balles ; le groupement entier porte une seule marque. « 10 » annoncé : « il en manque 6. Le trou entouré en vert est plus grand que les autres : deux balles y sont peut-être passées. » Après un doublé : 5 impacts, puis « il en manque 5. Aucun trou ne me paraît assez grand pour deux balles : touche l'endroit du trou oublié. Il est peut-être hors du carton. » Cinq balles manquent pourtant dans ce même trou.
- Vu, bêta 7, mêmes gestes : 8 impacts proposés (5 à vérifier), 9 après le doublé, dont 9 sur les 10 trous posés à 3 mm près.
- Étendue, en Node (`c_synthese.mjs`, groupes R et K, 54 analyses par version) :

| Photo de synthèse (plus 3 trous isolés) | Balles | Bêta 7, trous trouvés (avec taille / sans) | Bêta 8 (avec / sans) |
|---|---|---|---|
| 7 en rosace, centres à 5 mm | 10 | 6 / 7 | 4 / 4 |
| 7 en rosace, centres à 6 mm | 10 | 7 / 7 | 4 / 4 |
| 7 en rosace, centres à 7 mm | 10 | 8 / 9 | 4 / 4 |
| 7 en rosace, centres à 8 mm (bord déchiré, bord net, rond noir de 150 ou 400 points) | 10 | 8 à 10 | 4 / 4 |
| 7 en rosace, centres à 9 mm ou 9,5 mm | 10 | 10 / 8 à 10 | 10 / 8 à 10 |
| 7 en rosace de trous de 5,6 mm, centres à 5 mm | 10 | 8 / 8 | 4 / 4 |
| 4 en carré, centres à 5 mm | 7 | 5 / 5 | 4 / 4 |
| 4 en carré, centres à 6,5 mm | 7 | 6 / 6 | 4 / 4 |
| 9 en grille 3 x 3, centres à 8 mm | 12 | 10 à 12 (et jusqu'à 3 en trop) | 8 à 11, rien en trop |
| 5 en paquet (centres de 5,4 à 8 mm), photo de 12 millions de points, navigateur | 10 | 10 / 8 | 9 / 8 |

- La règle annoncée, elle, est tenue : un trou rond unique de 13, 16, 20 ou 25 mm avec « 9 mm » indiqué donne un seul impact « à vérifier » en bêta 8 (la bêta 7 en proposait 2, 3, 4 puis 11). À 30 mm, les deux versions en proposent 15.
- Pourquoi c'est important : c'est le cas du bon groupement (plusieurs balles dans le même trou agrandi). Le compte est très en dessous (4 pour 10), le seul signe est un rond en pointillés, et le message après le premier doublé envoie chercher hors du carton. Ce qui limite la gravité : le rond est « à vérifier », le nombre de coups annoncé révèle l'écart, et on peut ajouter les impacts à la main.
- Ce que je ne sais pas : si un vrai groupement serré, avec ses bords déchirés, tombe sous cette règle. Sur les photos réelles, aucun amas n'est rond et la bêta 8 y gagne partout. À mettre aux essais terrain.

**B8-2. Une ombre fine sur le rond noir est encore prise pour des trous ; un peu pire qu'en bêta 7 quand la taille est indiquée (synthèse ; ancien constat B7-1, non corrigé).**

- Étapes : page neuve ; cible C50 ; arme de 9 mm (ou non) ; « Analyser une photo » ; `c-bande-4mm.png` (C50 neuve, bande d'ombre de 4 mm, moitié de la lumière ; `/tmp/ce8/scripts/gen8.mjs`).
- Vu dans le navigateur : bêta 7, 17 impacts inventés sans arme et **0 avec « 9 mm »** ; bêta 8, 28 sans arme et **19 avec « 9 mm »**, tous « à vérifier ».
- Tous mes cas d'ombre et de gommettes sur cible neuve (Node, 22 photos dont une refusée « coupée » par les deux versions ; tout impact proposé est inventé), avec « 9 mm » / sans taille :

| Cible C50 neuve | Bêta 7 | Bêta 8 | |
|---|---|---|---|
| Bande d'ombre de 2 mm, 50 % | 0 / 0 | 0 / 0 | pareil |
| Bande de 4 mm, 50 % | 0 / 17 | 19 / 28 | pire |
| Bande de 8 mm, 50 % | 17 / 38 | 22 / 49 | pire |
| Bande de 8 mm à bord doux | 21 / 46 | 24 / 56 | pire |
| Bande de 8 mm, 65 % | 18 / 42 | 16 / 17 | mieux |
| Bandes de 12, 20, 40 mm, 50 % | 51 à 56 / 91 à 114 | identique | pareil |
| Ombre ronde de 10 mm | 0 / 2 | 2 / 4 | pire |
| Ombre ronde de 30 mm, 60 mm | 9 / 21, 11 / 26 | 10 / 22, 11 / 26 | pareil |
| Ombre dure sur la moitié, 50 % ; en biais | 22 / 53 ; 10 / 18 | identique | pareil |
| Ombres à 30 %, ombre à bord doux de 20 mm | 0 / 0 | 0 / 0 | pareil |
| 4 gommettes noires de 15 mm, plus sombres que l'encre | 4 / 20 | 4 / 4 | mieux sans taille |
| 4 gommettes à peine plus sombres, de la teinte de l'encre, plus claires | 0 / 0 | 0 / 0 | pareil |

- Total des impacts en trop sur les 24 photos du groupe (les 22 neuves et 2 photos à six vrais trous, avec ombre ou gommettes) : 907 en bêta 7, 923 en bêta 8. Réponse à la question posée : **pareil dans l'ensemble, pire sur l'ombre fine (2 à 8 mm) avec la taille indiquée, mieux sur les gommettes sans taille.**
- Le conseil à l'écran « Sans ombre sur le rond noir : une ombre fine peut passer pour des trous. » est toujours là.

**B8-3. IMG_4235 : gros progrès, mais le compte reste en dessous (photo réelle ; pas une régression).**

- Étapes : la photo est passée aux modules de vision de chaque version par un tuyau, sans copie (`/tmp/ce8/scripts/a_reelles.py`), avec la taille de `calibres.json` (5,6 mm) puis sans ; puis rejouée dans le navigateur (cible C50, arme de 5,6 mm ou non, « Analyser une photo »).
- Vu en Node : bêta 7, 2 impacts ; bêta 8, 24 avec taille (17 à vérifier) et 27 sans (21 à vérifier). Dans le navigateur : bêta 7, 1 ; bêta 8, 23 avec et sans taille (18 à vérifier). Les marques du rond noir sont toutes sur un trou.
- Mon comptage à l'œil, approximatif et **non aveugle** (fait après avoir vu les marques) : 31 à 33 trous dans le noir, et au moins 3 trous à fond clair dans le blanc. Sans taille : environ 24 trous distincts marqués (2 trous portent deux marques), 8 à 10 trous du noir sans marque dont 5 trous sombres nets et isolés, aucun trou du blanc marqué (comme en bêta 7).
- C'est la photo « trous sombres dans le noir et trous clairs dans le blanc » de ta question C, en vrai : les sombres sont trouvés aux trois quarts, les clairs du blanc pas du tout. Aucun relevé de référence n'existe pour cette photo : il en faudrait un.

### Mineurs

**B8-4. Fond perforé à gros pois : les trous restent cachés (synthèse ; les deux versions).** `c-pois-3mm.png` (6 trous sombres, pois clairs de 3 mm tous les 6 mm vus à travers) : 0 impact proposé en bêta 7 et en bêta 8, avec et sans taille ; l'écran dit « Je n'ai vu aucun impact… ». Avec des pois de 2 mm tous les 4 mm : bêta 7, 0 ; bêta 8, 3 sur 6 avec taille, 5 sur 6 et 3 en trop sans taille. L'affirmation « un fond perforé ne cache plus les trous » n'est donc tenue qu'en partie en synthèse ; elle l'est sur la photo réelle IMG_4451 (voir A).

**B8-5. Un lambeau clair de la taille d'un trou est encore compté (synthèse ; les deux versions).** 3 trous sombres avec chacun un lambeau clair collé : lambeau de 6 mm, bêta 7 propose 6 impacts, bêta 8 en propose 3 (corrigé) ; lambeau de 9 mm, 6 impacts dans les deux versions.

**B8-6. Un amas seul sur la photo, sans taille indiquée : deux marques par trou (synthèse ; un peu plus qu'en bêta 7).** Trous de 9 mm qui se touchent, rien d'autre sur la cible, pas d'arme : 2 trous à 8 mm donnent 4 marques ; 3 en ligne, 6 ; 4 en ligne, 9 (bêta 7 : 4, 5, 7). Avec la taille indiquée, ou dès que trois trous isolés sont sur la même photo, la bêta 8 est exacte (20 analyses justes sur 26, 0 impact en trop ; bêta 7 : 6 sur 26).

**B8-7. Trou à cheval sur le bord du rond noir : deux ou trois marques sans taille (synthèse ; les deux versions).** Trou sombre de 9 mm centré à 96, 100, 104 ou 108 mm du centre : 2 ou 3 marques sans taille dans les deux versions ; avec « 9 mm », une seule, sauf à 104 mm (2 marques dans les deux versions). Un trou sur un trait de zone (25, 50, 75 mm) : une seule marque en bêta 8 dans tous les cas.

**B8-8. La cible retirée reste proposée par la question de la photo (synthèse).** Cible « Carabine 100 m » choisie ; photo de synthèse d'une carabine 300 m (`e-car300-deux.png`) : l'écran « Vérifie ta cible » propose « Carabine 300 m » ; un toucher l'accepte, elle devient la cible de l'appli et revient dans la liste. C'est cohérent avec « qui l'a la garde », mais ce n'est pas « elle n'est plus proposée ». À décider.

**B8-9. Cibles à grand rond noir, neuves et petites dans la photo : impacts inventés (synthèse ; ancien B7-6, inchangé).** Pistolet vitesse 25 m neuve, rond noir de 150 points de rayon, sans taille : 75 à 140 impacts inventés selon l'encre et le grain, identiques en bêta 7 et en bêta 8 ; 0 avec « 9 mm » ; 0 à 300 points. Carabine 300 m neuve : 120 à 150 points même avec la taille, 75 à 267 à 300 points sans taille. Quand le rond noir ne fait que 60 points de rayon : 496 et 1 499 impacts inventés sans taille.

**B8-10. L'analyse d'une photo à fond sombre est plus longue (synthèse ; observation).** Voir F : 6,2 s au lieu de 4,0 s processeur ralenti six fois. L'attente est annoncée, l'écran reste cohérent, la page ne répond pas pendant le calcul (comme en bêta 7).

**B8-11. Documents.** À 10 h 40, `docs/preuve-de-test-1.0.0-beta.8.md` n'existe pas encore (attendu : il s'écrit après la suite complète et les contrôles négatifs). Le plan d'action est passé à la bêta 8 pendant mon contrôle ; il ne dit rien du cas B8-1. `docs/essai-terrain.md` porte la bêta 8. Je n'ai pas relu ces documents en détail : tu m'as prévenu qu'ils étaient en cours.

## A. Photos réelles à fond sombre : mes relevés contre les deux versions

### IMG_4451 (photo de contrôle)

Mon relevé à l'œil, fait sur agrandissements **avant** d'ouvrir `verite-mm.json` et avant de regarder les marques de la bêta 8 (`/tmp/ce8/preuves/A1-releve-4451.json`). Deux réserves : la veille j'avais vu les marques des bêtas 6 et 7 sur le quart bas gauche de cette photo ; et j'ai ajouté le trou hors du noir en haut après avoir vu, en chiffres, que les deux versions marquaient cet endroit (ma première vue commençait trop bas).

- Mon relevé : 26 trous nets et 4 amas : AB (grand amas sur fond perforé et sa branche) 7 à 11 ; C (chaîne à droite de la gommette) 3 à 4 ; D (amas du 8 de gauche) 3 à 5 ; E (croix noire) 4 à 6. Total 43 à 52.
- Où il diffère du tien (25 nets, 6 amas, 43 à 49) : 24 de mes 26 trous nets sont dans tes 25 à 5 mm près ; mes deux autres sont la paire de gauche, que tu comptes comme un amas de 2 à 3 ; ton trou net près de la chaîne est dans mon amas C ; ma fourchette pour le grand amas (7 à 11) est plus haute que la tienne (6 à 8 en réunissant branche et grand amas).

| IMG_4451, contre mon relevé | Impacts proposés | Trous nets trouvés (sur 26, à 4 mm) | Amas AB (7 à 11) | C (3 à 4) | D (3 à 5) | E (4 à 6) | Marques hors de tout trou |
|---|---|---|---|---|---|---|---|
| Bêta 7, « 9 mm » | 25 | 13 | 1 | 1 | 0 | 5 | 5 |
| Bêta 7, sans taille | 35 | 14 | 4 | 2 | 1 | 7 | 7 |
| Bêta 8, « 9 mm » | 40 | 24 | 6 | 3 | 3 | 4 | 0 |
| Bêta 8, sans taille | 44 | 25 | 6 | 3 | 3 | 5 | 2 |

- Bêta 8 : les amas C, D, E sont dans mes fourchettes ; le grand amas (6) est sous la mienne et dans la tienne. Les 2 marques « hors de tout trou » sans taille sont à côté de la paire de gauche (troisième balle plausible) et à 5,9 mm d'un trou net (probablement son bord déchiré).
- Bêta 7 : aucun amas dans mes fourchettes sauf E avec « 9 mm ».

### cible-25m-2026-12-30 (35 trous)

Mon relevé de la bêta 7 (`essais/contre-essai-1.0.0-beta.7/A1-mon-releve.json`) et le tien (`verite.json`), tolérance 6 mm.

| | Impacts proposés (à vérifier) | Mon relevé : trouvés / manqués / en trop | Ton relevé | Trous 7, 9, 19, 20, 27 |
|---|---|---|---|---|
| Bêta 7, « 9 mm » | 34 (13) | 30 / 5 / 4 | 31 / 4 / 3 | 19 et 27 seulement |
| Bêta 7, sans taille | 39 (17) | 34 / 1 / 5 | 35 / 0 / 4 | les cinq |
| Bêta 8, « 9 mm » | 35 (12) | 35 / 0 / 0 | 35 / 0 / 0 | les cinq |
| Bêta 8, sans taille | 35 (12) | 35 / 0 / 0 | 35 / 0 / 0 | les cinq |

À lire avec prudence : c'est la photo sur laquelle la règle a été mise au point. La preuve indépendante est IMG_4451.

### IMG_4235 et IMG_4325

IMG_4235 : voir B8-3 (2 impacts en bêta 7 ; 24 avec taille et 27 sans en bêta 8). IMG_4325 : refusée « coupée » par les deux versions, comme avant.

### Dans le navigateur

`a_navigateur.py` : les six photos lisibles, lues sur place dans `replica/` par le champ de fichier (aucune copie, aucune capture d'écran), bêta 7 puis bêta 8, avec l'arme de la taille de `calibres.json` puis sans arme. Le navigateur décode l'image lui-même : les nombres diffèrent de un à quatre impacts de ceux de Node sur quatre photos, dans les deux versions.

| Photo (navigateur) | Bêta 7, avec taille / sans | Bêta 8, avec taille / sans | En Node, bêta 8 |
|---|---|---|---|
| IMG_4451 | 23 / 35 | 38 / 45 | 40 / 44 |
| cible-25m-2026-12-30 | 34 / 39 | 35 / 35 | 35 / 35 |
| IMG_4235 | 1 / 1 | 23 / 23 | 24 / 27 |
| IMG_4331 | 40 / 49 | 40 / 49 | 43 / 52 |
| IMG_4425 | 41 / 41 | 41 / 41 | 41 / 41 |
| IMG_4434 | 54 / 44 | 54 / 44 | 55 / 46 |

- IMG_4451 dans le navigateur, contre mon relevé (`A6-IMG_4451-navigateur.txt`) : bêta 7 avec « 9 mm », 13 trous nets sur 26, amas AB 1, C 0, D 0, E 4, 5 marques hors de tout trou ; bêta 7 sans taille, 14 sur 26, amas 4, 2, 1, 7, 7 marques hors trou ; **bêta 8 avec « 9 mm », 23 sur 26, amas 5, 3, 3, 4, aucune marque hors trou ; bêta 8 sans taille, 25 sur 26, amas 6, 3, 4, 5, 2 marques hors trou** (l'une à côté de la paire de gauche, l'autre à 6 mm du bord de ma boîte du grand amas, que je n'ai pas identifiée). Même conclusion qu'en Node ; avec « 9 mm », le grand amas (5) est sous ma fourchette et sous la tienne (6 à 8).
- Les trois photos à fond clair ou brun : listes identiques impact par impact entre bêta 7 et bêta 8 dans le navigateur aussi (3 contrôles réussis sur 3).
- 6 contrôles, 4 réussis ; les 2 échecs sont ma propre attente trop stricte (« mêmes nombres qu'en Node ») sur IMG_4451 et IMG_4235, pas un défaut de l'appli.

## B. Photos qui ne doivent pas bouger

IMG_4331, IMG_4425, IMG_4434 (fond clair ou brun), bêta 7 contre bêta 8, impact par impact (place en millimètres et marque « à vérifier ») :

| Photo | Avec « 9 mm » (bêta 7 = bêta 8) | Sans taille (bêta 7 = bêta 8) | Plus grand écart de place |
|---|---|---|---|
| IMG_4331 | 43 = 43 | 52 = 52 | 0,00 mm |
| IMG_4425 | 41 = 41 | 41 = 41 | 0,00 mm |
| IMG_4434 | 55 = 55 | 46 = 46 | 0,00 mm |

Affirmation vérifiée (Node, modules de vision de chaque version). Cible proposée : C50 pour les six photos lisibles, quelle que soit la cible choisie parmi les sept (42 cas sur 42). À noter pour la suite : sur deux des six photos réelles de C50, le modèle de la carabine 100 m « colle » aussi aux anneaux (écart 1,8 et 1,3 contre 1,1 et 0,7 pour la C50) ; la C50 gagne à chaque fois, mais la marge n'est pas grande et aucune photo réelle de carabine 100 m n'existe pour essayer l'inverse.

## C. Ce que la nouvelle règle casse ou répare (synthèse)

`/tmp/ce8/scripts/c_synthese.mjs` : 173 photos de synthèse (3 refusées par les deux versions), 334 analyses par version (avec taille juste, fausse ou absente). « Juste » = tous les trous posés trouvés à 3 mm et rien en trop.

| Groupe | Analyses | Justes, bêta 7 | Justes, bêta 8 | À retenir |
|---|---|---|---|---|
| S. Ombres et gommettes, cible neuve | 46 | 18 | 16 | B8-2 |
| N. Cibles neuves sans trou (7 cibles, 3 tailles, grain, flou, biais, sous-exposée) | 36 | 31 | 31 | 0 impact partout, sauf B8-9 |
| M. Trous sombres et clairs (ou bruns) mêlés, dans le noir et dans le blanc | 18 | 18 | 18 | rien de cassé |
| T. Trous de 5,6, 9 et 11,4 mm, taille juste, fausse ou absente ; trou rond plus grand que la taille | 32 | 20 | 32 | tout juste en bêta 8 |
| A. Amas de 2, 3, 4 seuls sur la photo, deux balles presque dans le même trou | 42 | 18 | 28 | B8-6 |
| I. Les mêmes amas avec 3 trous isolés | 26 | 6 | 20 | 0 en trop ; 6 trous manqués contre 22 |
| L. Lambeaux, fond perforé | 12 | 2 | 4 | B8-4, B8-5 |
| B. Bord du noir, trait de zone, trous dans le blanc | 20 | 12 | 15 | B8-7 |
| Q. Petite cible, floue, de biais, grain, sous-exposée, ombre | 24 | 13 | 20 | 0 en trop en bêta 8 (14 en bêta 7) |
| X. Les six autres cibles, trous sombres et clairs | 24 | 20 | 20 | B8-9 |
| K. Amas serrés où un trou est entouré | 24 | 4 | 5 | B8-1 |
| R. Gros trou rond, groupement en rosace | 30 | 3 | 10 | B8-1 |
| **Total** | **334** | **165** | **219** | |

Détails utiles :

- Taille fausse : 6 trous de 11,4 mm avec « 5,6 mm » indiqué, 21 impacts en bêta 7, 6 en bêta 8 (tous à vérifier) ; 6 trous de 5,6 mm avec « 11,4 mm », 0 en bêta 7, 6 en bêta 8.
- Deux balles presque dans le même trou (9 mm, centres à 2 mm) : un seul impact, marqué « à vérifier » en bêta 8 (non marqué en bêta 7). À 3 et 4 mm : deux impacts en bêta 8.
- Trou sombre à bord déchiré avec la taille indiquée (ancien B7-4) : 6 trous, 7 impacts en bêta 7, 6 en bêta 8. Corrigé en synthèse.
- Petite cible : 6 trous sombres retrouvés avec un rond noir de 50, 70, 100 et 300 points de rayon, rien en trop.
- Limites communes aux deux versions : photo floue (rayon 4), 0 impact proposé sans refus ; encre très noire (25) et trous sombres, 0 impact ; photo très floue ou écrasée, refusée.
- Rejoué dans le navigateur (`c_navigateur.py`, 7 photos, sans arme puis avec une arme de 9 mm) : mêmes comptes qu'en Node ; 5 contrôles réussis, 2 échecs (B8-2 et B8-4). Groupement serré (`C9`, 2 photos) : 2 échecs (B8-1).

## D. Nombre de coups annoncé sur fond sombre (synthèse, navigateur)

`d_coups.py`, 20 contrôles : 18 réussis ; les 2 échecs concernent la bêta 7, rejouée pour comparer.

- `d-dix-dont-doublon.png` (8 trous isolés et 2 balles à 2 mm l'une de l'autre), avec « 9 mm » puis sans taille : 9 impacts, le trou double « à vérifier » ; « 10 » annoncé : « il en manque 1. Le trou entouré en vert est plus grand que les autres : deux balles y sont peut-être passées. » ; le trou désigné est le bon ; le doublé pose les deux marques à (28,8 ; 39,7) et (33,2 ; 40,7) pour des balles posées à (30 ; 40) et (32 ; 40,4), soit 1,2 et 1,3 mm d'écart ; les 8 autres marques ne bougent pas ; « Le compte y est : 10 coups, 10 impacts. » ; « Annuler » rend exactement les 9 impacts d'avant (places et marques), puis le bouton devient inactif.
- Bêta 7, mêmes gestes : le trou double n'était pas « à vérifier », le doublé tombait à 0,5 mm des balles posées. La bêta 8 écarte donc un peu plus les deux marques (4,4 mm au lieu de 2), sans conséquence sur le compte.
- `d-neuf-isoles.png`, 10 annoncés : « Aucun trou ne me paraît assez grand pour deux balles : touche l'endroit du trou oublié. Il est peut-être hors du carton. », pas de bouton de doublé. 8 annoncés : « 1 de trop. Retire les ronds qui ne sont pas des trous. », rien n'est retiré d'office. 9 annoncés : « Le compte y est ».
- `d-dix-dont-trois-en-ligne.png` (7 isolés et 3 en ligne, centres à 5 mm) : 9 impacts, tous sur des trous ; 10 annoncés : aucun trou désigné (l'amas de trois porte deux marques et n'est pas jugé assez grand). Limite, pas défaut : le cas est ambigu même à l'œil.
- Le cas qui ne va pas est celui de B8-1 (groupement serré).

## E. Carabine 100 m

**Page « Ta cible » (5 contrôles, 5 réussis).** « Carabine 100 m (C200 à 50 %) » offerte, « Rond noir de 200 mm, cible de 400 mm » ; « Carabine 300 m » absente ; phrase sur les gongs (« … ils se comptent pendant le match, dans le Minuteur (épreuves 830 et 832). ») ; « Ouvrir le Minuteur » mène au Minuteur où 830 et 832 sont offertes ; revenir à l'onglet Tir sans avoir choisi ramène à « Ta cible ».

**Reconnaissance en synthèse (Node, `c_reconnaitre.mjs`).** 7 cibles vraies x 23 prises de vue x 7 cibles choisies = 1 127 cas : 0 fausse question, 0 mauvaise proposition, 152 justes sans question, 684 questions justes, 228 sans question alors que la cible choisie est fausse, 63 refusées. Balayage du cadrage sur les photos de C50 et de carabine 100 m (1 344 cas) : 0 fausse question, 0 mauvaise proposition.

- Photo de carabine 100 m, carabine 100 m choisie : 22 fois sur 23 sans question (la 23e, très de biais, est refusée, comme pour toutes les cibles).
- Photo de carabine 100 m, autre cible choisie (C50, carabine 50 m, carabine 10 m, 300 m, pistolets) : la question propose la carabine 100 m 19 fois sur 23 ; pas de question dans 3 cas (cadrage très serré, deux fois ; très floue) ; jamais une autre cible.
- Photo de C50, de carabine 50 m, de carabine 10 m ou de 300 m, carabine 100 m choisie : la vraie cible est proposée 18 à 20 fois sur 23, jamais une autre. Photo de pistolet vitesse : jamais de question, quelle que soit la cible choisie (comme en bêta 7).

**Dans le navigateur (`e_carabine100.py`, 22 contrôles, 22 réussis).**

- Bonne cible choisie : pas de question ; 5 trous clairs, 5 trous sombres, 5 trous sur grande photo : 5 impacts, 0 à vérifier ; cible neuve : 0 impact. La photo validée donne 43 points sur 50 pour mes 5 trous (45 avec les zones de la C50) : ce sont bien ses zones.
- Mauvaise cible choisie (C50, carabine 50 m, carabine 10 m, pistolet 10 m, pistolet vitesse) : « Vérifie ta cible », bouton « Analyser avec « Carabine 100 m (C200 à 50 %) » » ; un seul toucher donne les 5 impacts, et la cible de l'appli devient la carabine 100 m.
- Carabine 100 m choisie, photo d'une C50, d'une carabine 50 m, d'une 300 m : la vraie cible est proposée (voir B8-8 pour la 300 m).
- Tir simulé : 5 impacts comptés ; score 41 sur 50, égal à mon recalcul sur les zones de 40, 80, 120, 160, 200 mm (43 avec celles de la C50) ; « Indiquer mon arme » propose 100 m et .22 LR ; réglage pour un groupement à 30 mm à droite et 26 mm en haut : 4 clics à gauche et 4 vers le bas à 1/4 de minute d'angle (7,27 mm par clic à 100 m), 3 et 3 à 0,1 milliradian (10 mm par clic). Égal à mon calcul, dans le bon sens.

**Le tireur resté sur 300 m (`e_passage300.py`, 9 contrôles, 9 réussis ; tir simulé ; mon serveur sur 8098, même stockage).** Bêta 7 : 300 m choisie, deux séries gardées (3 impacts, 23 sur 30, 110 mm ; 5 impacts, 39 sur 50, 166 mm). Bêta 8 au même endroit : l'écran Tir s'ouvre sur « Carabine 300 m » sans rien redemander ; dans « Ta cible » le 300 m est dans la liste et coché, la carabine 100 m est offerte ; les deux séries se rouvrent avec les mêmes chiffres ; une nouvelle série sur le 300 m se compte (23 sur 30, égal à mon recalcul). Il choisit la carabine 100 m : le 300 m disparaît de la liste ; ses trois séries restent lisibles avec « Carabine 300 m » et leur score ; aucune erreur de console.

## F. Durée de l'analyse, processeur ralenti (synthèse, navigateur)

`f_duree.py` : photos de 3000 x 4000 points (JPEG), cible C50, arme de 9 mm, ralentissement par le navigateur (1, 4, 6 fois). Durée du choix du fichier à l'écran « Vérifie les impacts ».

| Photo | Ralenti | Bêta 7 | Bêta 8 |
|---|---|---|---|
| 10 trous sombres dont un amas de 5 | 1 fois | 0,7 s | 1,0 s |
| | 4 fois | 2,5 s | 4,5 s |
| | 6 fois | 4,0 s | 6,2 s |
| 6 trous clairs | 1 fois | 0,8 s | 0,9 s |
| | 4 fois | 2,6 s | 2,9 s |
| | 6 fois | 4,2 s | 4,0 s |

- L'attente est annoncée (« J'analyse la photo… », affiché dès le choix du fichier, moins de 0,1 s). Le titre passe de « Photo » à « Vérifie les impacts » sans écran vide ; « Choisir une photo » est inactif pendant l'attente ; aucune erreur de console.
- La page ne répond pas pendant le calcul (plus long gel mesuré : 6,0 s en bêta 8, 3,8 s en bêta 7, processeur ralenti six fois) : le texte d'attente est donc fixe, sans mouvement.
- Fond clair : même durée. Fond sombre : la bêta 8 met de 40 à 80 % de plus.
- 6 contrôles, 3 réussis ; les 3 échecs sont le même écart de compte (9 impacts au lieu de 10 sur l'amas de 5, voir B8-1), pas un défaut d'attente.
- Ces durées viennent d'un ordinateur ralenti, pas d'un téléphone : à mesurer au stand.

## G. Le reste n'a pas bougé

- **Point 4, curseur du clavier (`g_curseur.py`, 3 contrôles, 3 réussis, 18 cas).** Sur Matériel, Progression, Minuteur, Tir, Ta cible et Photo, un toucher donné aussitôt l'écran arrivé (sur un bouton, sur un point vide, sur le titre) est absorbé et le curseur reste sur le titre. En bêta 7, dans les 18 mêmes cas, il passait au corps de la page.
- **Tests du code pur.** `npm test` depuis ma copie hors projet (`/tmp/ce8/equipe`, lien vers `replica/`) : 190 tests, 190 réussis (158 au premier passage ; les 32 tests de `detecteur.test.mjs` et `instants.test.mjs` rejoués après avoir complété ma copie, voir mes erreurs).
- **Suite de l'équipe dans le navigateur.** `test_appli.py --suffixe testeur` depuis ma copie, contre ton serveur, seule sur la machine : **75 réussis sur 75** en 1 055 s. Le résultat est écrit dans ma copie, pas dans le projet.
- **Passage de la bêta 7 à la bêta 8 (essai de l'équipe).** `test_passage.py /tmp/beta7/app --port 8093` depuis ma copie : 9 réussis sur 9 (mise à jour reçue, données gardées, ouverture sans réseau après le passage).
- **Mon lot de non-régression (72 contrôles repris de la bêta 7).** `g_regression.py` : 72 réussis sur 72 (choisir la cible, essai sans caméra, compter, annuler un impact, terminer, résultat, Progression, Matériel, photo de synthèse, Minuteur, rechargement sans réseau, aucune requête hors de la machine).

## Non lancé, non vérifié

- `essais/controle_negatif.py` : non lancé (il modifie `app/` sur place ; ce n'est pas à moi de le faire).
- `essais/photos/banc_analyse.py` : non lancé cette fois (il réécrit des fichiers dans `replica/`) ; mes chiffres viennent des mêmes modules, appelés directement.
- Vraie caméra, vraie optique, Safari, installation sur l'écran d'accueil : non lancé, rien de cela n'existe sur cette machine.
- Photo réelle d'une cible « Carabine 100 m » : non lancé, aucune dans `replica/cibles-reelles/`.
- Photo réelle d'un groupement serré en un seul trou : non lancé, aucune dans le corpus.
- Relevé de référence d'IMG_4235 : il n'existe pas ; mon comptage est approximatif.
- Tir en direct avec une vidéo injectée à la place de la caméra : pas de scénario à moi cette fois. Raison : la bêta 8 ne touche pas ce chemin (dans `js/vision/`, seuls `photo.js` et une ligne de `scene.js`, la taille de trou simulée de la nouvelle cible, diffèrent de la bêta 7). Il n'est couvert ici que par la suite de l'équipe rejouée (75 sur 75).
- Relecture détaillée des documents de la bêta 8 : non faite (en cours d'écriture chez toi).

## Essais terrain à ajouter (sur le téléphone de l'utilisateur)

1. Photographier une vraie cible « Carabine 100 m (C200 à 50 %) » tirée : avec la bonne cible choisie (pas de question attendue), puis avec la C50 choisie (question attendue). Les deux cibles ont le même rond noir de 200 mm : c'est le cas à surveiller.
2. Photographier un groupement serré (plusieurs balles dans un seul trou agrandi), annoncer le nombre de coups, noter le compte proposé et ce que dit l'écran (B8-1).
3. Photographier une cible à fond sombre avec une ombre fine en travers du rond noir (fil, agrafeuse, bord d'auvent), avec l'arme indiquée (B8-2).
4. Photographier une cible posée sur un fond perforé (B8-4).
5. Chronométrer l'analyse d'une photo à fond sombre sur le téléphone et vérifier que l'attente reste supportable (F).
6. Ouvrir la bêta 8 sur un téléphone où la bêta 7 avait « Carabine 300 m » pour cible : la cible est gardée, les séries sont lisibles.

## Ce que j'ai touché, et mes erreurs

- Créé : ce rapport. Rien d'autre dans le projet. Les essais de l'équipe ont été rejoués depuis une copie hors projet (`/tmp/ce8/equipe`) : leurs fichiers de résultat sont dans cette copie.
- Programmes lancés par moi et arrêtés par leur numéro : serveur de la bêta 7 (port 8097), serveur du passage (port 8098). Le serveur du coordinateur (8090) n'a pas été touché.
- Erreurs de mes scripts, corrigées et rejouées : (1) dans D, je touchais un bouton « Annuler » devenu inactif (il est inactif à raison) ; (2) dans E, j'attendais l'écran Tir après « Nouvelle série », qui relance en fait un essai ; (3) ma copie hors projet de la suite de l'équipe n'avait pas les modules `essais/*.mjs`, d'où deux fichiers de tests en erreur au premier passage, sans rapport avec l'appli ; (4) ma photo de 12 millions de points contenait par mégarde un amas de 5 et non de 4 : le résultat est gardé et dit tel quel ; (5) mon premier relevé d'IMG_4451 commençait trop bas (voir A).

# Second contrôle

- Le 31 décembre 2026, de 10 h 59 à 11 h 32 (temps universel). Même version 1.0.0-beta.8, appli modifiée depuis mon premier passage : deux fichiers ont changé, `js/ecran-photo.js` et `js/vision/photo.js` (empreintes `/tmp/ce8/preuves/P2-0-empreintes-app.txt`, identiques à la fin, 32 fichiers). Comparaison : la bêta 7 en ligne, resservie par moi sur 8097 puis arrêtée.
- Même méthode, mêmes natures de résultat (photo réelle, synthèse). Les bancs du coordinateur tournaient pendant ce contrôle : je ne tire rien des durées.
- Preuves en texte : `/tmp/ce8/preuves/P2-*` et les carnets suffixés `-P2`. Scripts : `/tmp/ce8/scripts/` (`p2_groupement.py`, `p2_comparer_corpus.py`, `gen8c.mjs`, `gen8d.mjs`, et ceux du premier passage rejoués tels quels).

## Verdict mis à jour

*Verdict du second passage. Le dernier verdict est à la fin, dans « Troisième contrôle ».*

**Livrable, à mon avis. La réserve B8-1 est levée dès que la taille des trous est connue ; il en reste une forme plus étroite (S2-1), sans taille indiquée, à corriger ou à écrire à l'écran et dans les limites connues.** La décision ne m'appartient pas.

- B8-1 : levé quand une arme est indiquée, ou quand le carton porte au moins deux ou trois trous isolés. Mes groupements en rosace et en carré sont maintenant comptés aussi bien ou mieux que par la bêta 7, sans impact en trop, et le message ne dit plus de chercher hors du carton sans évoquer le même trou.
- S2-1 (nouveau, synthèse) : sans taille, un groupement serré seul sur le carton est compté pour **un seul impact, sans rond « à vérifier » ni conseil d'indiquer la taille**. C'est l'état d'un tireur qui n'a pas encore indiqué son arme.
- Le prix payé (un gros trou rond porte plusieurs marques, les gommettes aussi) me paraît acceptable : tout est « à vérifier », et la bêta 7 faisait pareil ou pire, sauf sur deux cas dits plus bas.
- Photos réelles : rien n'a bougé, impact par impact.
- Confiance : forte sur les photos réelles et sur ce qui a été rejoué à l'identique ; moyenne sur la portée réelle de S2-1 et du prix payé (synthèse seulement, aucune photo réelle de groupement serré ni de gommette).

## A. B8-1 rejoué

**Dans le navigateur (`p2_groupement.py`, mêmes gestes qu'au premier passage).**

| Photo de synthèse | Bêta 7 | Bêta 8, premier passage | Bêta 8, maintenant |
|---|---|---|---|
| `r-rosace-7mm.png` (7 balles en rosace et 3 isolées), « 9 mm » | 8 impacts, 8 trous sur 10 | 4 impacts, 4 sur 10 | 9 impacts (6 à vérifier), 8 sur 10 à 3 mm |
| La même, sans taille | 8, 8 sur 10 | 4 (en Node, non joué alors dans le navigateur) | 9 (6 à vérifier), 8 sur 10 |
| `r-carre-6mm5.png` (4 en carré et 3 isolées), « 9 mm » | 6, 5 sur 7 | 4, 3 sur 7 | 7 (4 à vérifier), 7 sur 7 |
| La même, sans taille | 6, 5 sur 7 | 4 (en Node) | 7, 7 sur 7 |

- Rosace, 10 coups annoncés : « il en manque 1. Aucun trou ne me paraît assez grand pour une balle de plus : touche l'endroit du trou oublié. Plusieurs balles ont pu passer dans le même trou, ou l'une est hors du carton. » Aucun doublé n'est offert. La neuvième marque est dans le trou, à plus de 3 mm d'une balle posée : c'est mon seul « en trop », et je ne le tiens pas pour inventé. La bêta 7 offrait un doublé et arrivait à 9 impacts dont 9 justes.
- Carré, 7 coups annoncés : « Le compte y est : 7 coups, 7 impacts. »
- 4 contrôles sur ces deux photos réussis, 2 échecs dus à ma règle des 3 mm sur la rosace (dit ci-dessus).

**En Node, groupes R et K (54 analyses par version), trous trouvés avec taille / sans :**

| Photo de synthèse (plus 3 trous isolés) | Balles | Bêta 7 | Bêta 8, premier passage | Bêta 8, maintenant |
|---|---|---|---|---|
| 7 en rosace à 5 mm | 10 | 6 / 7 | 4 / 4 | 7 / 7 |
| 7 en rosace à 6 mm | 10 | 7 / 7 | 4 / 4 | 8 / 8 |
| 7 en rosace à 7 mm | 10 | 8 / 9 | 4 / 4 | 9 / 9 |
| 7 en rosace à 8 mm (4 variantes) | 10 | 8 à 10, jusqu'à 2 en trop | 4 / 4 | 9 ou 10 / 7 à 10, rien en trop |
| 7 en rosace de trous de 5,6 mm à 5 mm | 10 | 8 / 8, 1 en trop | 4 / 4 | 9 / 9 |
| 4 en carré à 5 mm | 7 | 5 / 5 | 4 / 4 | 6 / 6 |
| 4 en carré à 6,5 mm | 7 | 6 / 6 | 4 / 4 | 7 / 7 |
| 5 en paquet, rond noir de 400 points | 8 | 8 / 6 | 7 / 6 | 7 / 6 (inchangé) |
| 9 en grille 3 x 3 | 12 | 10 à 12, jusqu'à 3 en trop | 8 à 11 | 8 à 11 (inchangé) |

Bilan des deux groupes : trous manqués 131 au premier passage, 45 maintenant (bêta 7 : 54) ; impacts en trop 37, puis 63 (bêta 7 : 89) : 54 sur les gros trous ronds uniques et 9 sur la rosace double, qui n'a pas changé.

**Le prix payé (point 1), tel que je le mesure :**

| Photo de synthèse, « 9 mm » indiqué | Bêta 7 | Bêta 8, premier passage | Bêta 8, maintenant |
|---|---|---|---|
| 1 trou rond de 13 mm et 3 trous isolés | 2 marques sur le gros trou | 1 | 1 (à vérifier) |
| 1 trou rond de 16 mm et 3 isolés | 3 | 1 | 3 (4 sans taille) |
| 1 trou rond de 20 mm et 3 isolés | 4 | 1 | 5 (6 sans taille) |
| 1 trou rond de 25 mm et 3 isolés | 11 | 1 | 7 |
| 1 trou rond de 16 mm seul sur le carton | 1 | 1 | 3 ; 1 sans taille |
| 1 trou rond de 12 mm seul, « 5,6 mm » indiqué | 4 | 1 | 4 ; 1 sans taille |
| 6 trous de 9 mm et 4 gommettes noires de 15 mm | 5 en trop | 4 en trop (1 par gommette) | 12 en trop (3 par gommette) |
| 4 gommettes seules sur cible neuve | 4 ; 20 sans taille | 4 ; 4 | 4 ; 4 |

Mon avis : le prix est acceptable. Un trou rond de plus d'une fois et demie le calibre vient bien plus souvent de plusieurs balles que d'une seule ; les marques en trop sont toutes « à vérifier » et se retirent d'un toucher, alors que les balles manquantes du premier passage devaient être replacées une à une dans le même trou. Deux cas sont moins bons qu'en bêta 7 et sont à écrire dans les limites connues : le trou rond de 16 mm seul avec la taille indiquée (3 marques contre 1) et les gommettes sombres à côté de vrais trous (12 en trop contre 5).

## B. Le corpus de synthèse entier, rejoué

`c_synthese.mjs` sans changement, 173 photos, 334 analyses par version ; comparaison cas par cas dans `P2-B-corpus-compare.txt`. La bêta 7 donne exactement les résultats de mon premier passage (0 cas différent).

| Groupe | Analyses | Justes, bêta 7 | Justes, bêta 8 au premier passage | Justes, bêta 8 maintenant | Trous manqués, bêta 8 | Impacts en trop, bêta 8 |
|---|---|---|---|---|---|---|
| S. Ombres, gommettes | 46 | 18 | 16 | 16 | 0, puis 0 | 923, puis 857 |
| N. Cibles neuves | 36 | 31 | 31 | 31 | 0, puis 0 | 2 459, puis 2 459 |
| M. Sombres et clairs mêlés | 18 | 18 | 18 | 18 | 0, puis 0 | 0, puis 0 |
| T. Tailles de trou | 32 | 20 | 32 | 30 | 0, puis 0 | 0, puis 5 |
| A. Amas seuls sur le carton | 42 | 18 | 28 | 31 | 5, puis 15 | 23, puis 0 |
| L. Lambeaux, fond perforé | 12 | 2 | 4 | 4 | 17, puis 17 | 13, puis 10 |
| B. Bord du noir, traits | 20 | 12 | 15 | 16 | 0, puis 0 | 8, puis 7 |
| Q. Qualité de la photo | 24 | 13 | 20 | 20 | 24, puis 24 | 0, puis 0 |
| X. Autres cibles | 24 | 20 | 20 | 20 | 0, puis 0 | 468, puis 468 |
| I. Amas et 3 trous isolés | 26 | 6 | 20 | 20 | 6, puis 6 | 0, puis 0 |
| K. Amas serrés | 24 | 4 | 5 | 7 | 46, puis 26 | 0, puis 0 |
| R. Gros trou rond, rosaces | 30 | 3 | 10 | 8 | 85, puis 19 | 37, puis 63 |
| **Total** | **334** | **165** | **219** | **221** | **183, puis 107** (bêta 7 : 156) | **3 931, puis 3 869** (bêta 7 : 4 023) |

Sur les 334 analyses de la bêta 8 : 288 identiques à mon premier passage, 30 meilleures, **16 en recul** :

1. 6 trous sombres et 4 gommettes sombres, avec et sans taille : 4 impacts en trop deviennent 12 (2 analyses). Connu de toi.
2. Trou rond de 16 mm seul, « 9 mm » : 1 impact devient 3. Voulu.
3. Trou rond de 12 mm seul, « 5,6 mm » : 1 devient 4. Connu de toi.
4. Trou rond de 16, 20, 25 mm et 3 trous isolés, avec et sans taille : 2 à 6 marques en trop (6 analyses). Voulu.
5. Deux balles presque dans le même trou, seules sur le carton, sans taille, centres à 3 mm et à 2 mm : 2 trous trouvés et 1 en trop deviennent 1 impact « à vérifier » (2 analyses). Acceptable : rien ne distingue ce trou d'un trou déchiré.
6. **3 et 4 trous en paquet seuls sur le carton, sans taille, en 9 mm et en 5,6 mm (4 analyses) : 3 et 4 trous trouvés deviennent 1 et 2.** En 5,6 mm le premier passage était exact (3 sur 3, 4 sur 4). Non annoncé : voir S2-1.

Ce qui s'améliore hors des groupes R et K : les lignes de 2, 3, 4 trous seules sans taille sont exactes ; ombre en bande de 8 mm sans taille, 49 impacts inventés deviennent 22 ; ombre ronde de 30 mm sans taille, 22 deviennent 4 ; fond perforé à petits pois sans taille, plus d'impact en trop ; trou à cheval sur le bord du noir à 96 mm, une seule marque.

B8-2 après ce passage : la bande de 4 mm avec « 9 mm » donne toujours 19 impacts inventés (bêta 7 : 0), celle de 8 mm 22 (bêta 7 : 17). Total du groupe : 857 en trop contre 907 en bêta 7. Pareil dans l'ensemble, toujours pire sur l'ombre fine avec la taille. Rejoué dans le navigateur : `c-bande-4mm.png`, 28 sans arme et 19 avec, comme au premier passage.

## C. Photos réelles : rien n'a bougé

Les sept photos, avec la taille de `calibres.json` puis sans, passées aux modules de vision par un tuyau (aucune copie), comparées impact par impact à mon premier passage (`P2-C-photos-reelles.txt`).

| Photo | Bêta 8, avec taille / sans | Plus grand écart de place avec le premier passage | Marques « à vérifier » changées |
|---|---|---|---|
| cible-25m-2026-12-30 | 35 / 35 | 0,00 mm | 0 |
| IMG_4451 | 40 / 44 | 0,00 mm | 0 |
| IMG_4235 | 24 / 27 | 0,00 mm | 0 |
| IMG_4331 | 43 / 52 | 0,00 mm | 0 |
| IMG_4425 | 41 / 41 | 0,00 mm | 0 |
| IMG_4434 | 55 / 46 | 0,00 mm | 0 |
| IMG_4325 | refusée « coupée » | | |

- Tes mesures sont confirmées. Contre mon relevé d'IMG_4451 : 24 trous nets sur 26 avec « 9 mm », 25 sans, amas 6, 3, 3, 4 puis 6, 3, 3, 5, 0 puis 2 marques hors de tout trou : les chiffres du premier passage. Photo du 30 décembre : 35 trouvés, 0 manqué, 0 en trop contre les deux relevés ; les trous 7, 9, 19, 20, 27 sont trouvés.
- Cible proposée inchangée pour les 42 cas. La bêta 7 est identique à mon premier passage sur les six photos.
- Dans le navigateur (`a_navigateur.py`, photos lues sur place) : 38 / 45 pour IMG_4451, 35 / 35, 23 / 23 pour IMG_4235, 40 / 49, 41 / 41, 54 / 44, avec les mêmes nombres de ronds « à vérifier » qu'au premier passage ; listes identiques entre bêta 7 et bêta 8 sur les trois photos à fond clair ou brun. 6 contrôles, 4 réussis ; les 2 échecs sont encore mon attente trop stricte (« mêmes nombres qu'en Node »).

## D. B8-6 et le message, dans le navigateur

| Photo de synthèse, seule sur le carton, sans arme | Bêta 7 | Bêta 8, maintenant | Bêta 8 avec la taille |
|---|---|---|---|
| `s-ligne-2.png` (2 trous de 9 mm, centres à 8 mm) | 4 | 2 | 2 |
| `s-ligne-3.png` | 5 | 3 | 3 |
| `s-ligne-4.png` | 7 | 4 | 4 |
| `s-ligne-3-56.png` (3 trous de 5,6 mm à 5 mm) | 3 | 3 | 3 |
| `s-paquet-3.png` (3 en triangle à 8 mm) | 5 (3 trouvés) | **1 (0 trouvé à 3 mm)** | 3 |
| `s-paquet-4.png` | 7 (4 trouvés) | **2 (2 trouvés)** | 4 |

- B8-6 est corrigé pour les amas en ligne (4 contrôles réussis). Il ne l'est pas pour les amas en paquet (2 échecs) : voir S2-1.
- Message du point 3, mot pour mot sur `d-neuf-isoles.png` avec 10 coups annoncés : « Tu annonces 10 coups, je compte 9 impacts : il en manque 1. Aucun trou ne me paraît assez grand pour une balle de plus : touche l'endroit du trou oublié. Plusieurs balles ont pu passer dans le même trou, ou l'une est hors du carton. » Pas de bouton de doublé. Même message sur `d-dix-dont-trois-en-ligne.png` (9 impacts pour 10).
- `d_coups.py` rejoué : 20 contrôles, 18 réussis, les 2 mêmes échecs sur la bêta 7. Deux balles à 2 mm : 9 impacts, trou double « à vérifier » et désigné, doublé à 1,2 et 1,3 mm, « Annuler » exact. Rien n'a bougé.

## E. Ce que j'ai cherché d'autre

**S2-1 (important, synthèse ; nouveau). Sans taille indiquée, un groupement serré seul sur le carton est compté pour un seul impact, sans signe.**

- Étapes : page neuve ; cible C50 ; **pas d'arme** ; « Analyser une photo » ; `u-rosace-seule.png` (7 balles de 9 mm en rosace, centres à 7 mm, rien d'autre sur le carton ; `/tmp/ce8/scripts/gen8d.mjs`). Puis écrire 7 dans « Coups tirés » et toucher le doublé.
- Vu, bêta 8 : « 1 impact. Touche un trou oublié pour l'ajouter, un rond pour le retirer. » Aucun rond en pointillés, pas de conseil d'indiquer la taille. « 7 » annoncé : « il en manque 6. Le trou entouré en vert est plus grand que les autres : deux balles y sont peut-être passées. » (il n'y a qu'un trou). Après un doublé : 2 impacts, puis « il en manque 5. Aucun trou ne me paraît assez grand pour une balle de plus… ».
- Vu, bêta 7 : 12 impacts, tous « à vérifier », dont les 7 balles.
- Avec « 9 mm » indiqué, bêta 8 : 6 impacts sur 7, tous à vérifier, puis un doublé offert. Le défaut ne tient donc qu'à l'absence de taille.
- Autres cas, navigateur : `u-carre-seul.png` (4 balles en carré), 1 impact non signalé (bêta 7 : 6) ; `u-rosace-56-seule.png` (7 balles de 5,6 mm), 1 impact non signalé (bêta 7 : 6) ; `u-rosace-un-isole.png` (la rosace et un trou isolé), 7 impacts sur 8, correct. 4 contrôles, 1 réussi.
- En Node (`c_synthese.mjs U`, 64 analyses par version), sans taille :

| Amas de trous sombres | Seul | Avec 1 trou isolé | Avec 2 trous isolés |
|---|---|---|---|
| 3 en paquet, 9 mm | 1 sur 3 | 4 sur 4 | 5 sur 5 |
| 4 en carré, 9 mm | 1 sur 4, non signalé | 2 sur 5 | 6 sur 6 |
| 7 en rosace, 9 mm | 1 sur 7, non signalé | 7 sur 8 | 8 sur 9 |
| 3 en ligne, 9 mm | 3 sur 3 | 4 sur 4 | 5 sur 5 |
| 3 en paquet, 5,6 mm | 1 sur 3 | 4 sur 4 | 5 sur 5 |
| 4 en paquet, 5,6 mm | 2 sur 4 | 5 sur 5 | 6 sur 6 |
| 7 en rosace, 5,6 mm | 1 sur 7, non signalé | 2 sur 8 | 8 sur 9 |
| 3 en ligne, 5,6 mm | 3 sur 3 | 4 sur 4 | 5 sur 5 |

  Avec la taille indiquée, les 24 mêmes photos sont justes ou à une balle près. Sur l'ensemble du groupe : bêta 7, 12 analyses justes et 47 impacts en trop ; bêta 8, 35 justes et 4 en trop.
- Pourquoi c'est important : c'est le premier carton d'un tireur qui n'a pas encore indiqué son arme, et le compte est faux sans aucun signe. La rosace de 9 mm fait 23 mm de large, plus qu'une fois et demie le plus gros trou d'une balle (11,5 mm) : d'après ta propre règle elle devrait être un amas. Ce qui limite : le tireur voit tout de suite « 1 impact », et la taille indiquée règle tout.
- Ce que j'attendrais au minimum : le rond « à vérifier » et la phrase « Indique la taille des trous, plus bas… » quand un trou seul dépasse ce qu'une balle peut faire.

**Le reste tient.**

- Fond clair ou brun, en synthèse : rosace, paquet, ligne et gros trou de 16 mm en trous clairs puis bruns, avec 3 trous isolés (16 analyses) : bêta 8 identique à la bêta 7 dans tous les cas. Groupe M inchangé (18 sur 18). Photos réelles à fond clair ou brun : identiques.
- Cartons de 5,6 mm : groupe T à 30 justes sur 32 (les deux reculs sont les trous seuls dits plus haut) ; amas de 5,6 mm avec trous isolés inchangés ; carabine 100 m dans le navigateur, 27 contrôles sur 27 comme au premier passage.
- Deux balles presque dans le même trou : avec 3 trous isolés, inchangé (5 sur 5) ; seules sur le carton avec taille, inchangé ; seules sans taille, 1 impact « à vérifier » (recul n° 5).
- Mes 7 photos de synthèse dans le navigateur (`c_navigateur.py`) : mêmes comptes qu'au premier passage, 5 réussis, 2 échecs (B8-2 et B8-4, inchangés).
- Mon lot de non-régression : 72 réussis sur 72.
- Tes essais, depuis ma copie hors projet rafraîchie : les 50 tests de l'analyse d'une photo réussis ; les 16 essais « Photo » de la suite dans le navigateur réussis, dont F76. F76 ne couvre pas le paquet ni la rosace seuls sans taille.

## Bilan chiffré du second contrôle

| Lot | Contrôles | Réussis | Échecs |
|---|---|---|---|
| Groupement serré, amas seuls, message (A, D) | 16 | 12 | 4 (2 par ma règle des 3 mm, 2 pour S2-1) |
| Groupement seul sans taille (E) | 4 | 1 | 3 (S2-1) |
| Coups annoncés rejoués (D) | 20 | 18 | 2 (sur la bêta 7) |
| Photos réelles dans le navigateur (C) | 6 | 4 | 2 (mon attente trop stricte) |
| Synthèse dans le navigateur rejouée | 7 | 5 | 2 (B8-2, B8-4) |
| Carabine 100 m rejouée | 27 | 27 | 0 |
| Non-régression | 72 | 72 | 0 |
| **Mes contrôles dans le navigateur** | **152** | **139** | **13** |
| Essais « Photo » de l'équipe, navigateur | 16 | 16 | 0 |
| Tests de l'analyse d'une photo, code pur | 50 | 50 | 0 |

En Node : 398 analyses de synthèse par version (334 du corpus et 64 nouvelles), 12 analyses de photos réelles par version.

## Non lancé au second contrôle

- La suite complète de l'équipe (76 essais) et `npm test` en entier : non lancés. Raison : tes bancs occupaient la machine, et tu la rejoues en entier après mon passage ; seuls les essais et tests de la photo ont été rejoués.
- Durée de l'analyse (F) : non rejouée, la machine était chargée.
- Passage bêta 7 vers bêta 8, tireur resté sur 300 m, curseur du clavier : non rejoués, les deux fichiers modifiés ne les concernent pas à ma connaissance.
- `controle_negatif.py`, `banc_analyse.py`, téléphone réel : comme au premier passage.

## Essais terrain à ajouter

7. Sans arme indiquée, photographier un groupement serré seul sur un carton neuf : nombre proposé, rond en pointillés ou non (S2-1).
8. Photographier un carton rebouché avec des gommettes noires à côté de vrais trous, arme indiquée : nombre de marques par gommette.

## Ce que j'ai touché au second contrôle

- Dans le projet : ce rapport seulement (la partie « Second contrôle » et une ligne de renvoi sous le premier verdict). Les 32 empreintes de `app/` sont identiques au début et à la fin de ce contrôle.
- Mon serveur de la bêta 7 (8097) est arrêté par son numéro. Le serveur du coordinateur (8090) et ses bancs n'ont pas été touchés.
- Aucune copie de photo privée cette fois (lecture sur place). Ma copie hors projet des essais de l'équipe (`/tmp/ce8/equipe`) a été rafraîchie.
- Erreur de ma part : dans A, mon contrôle « rien d'inventé » compte comme inventée une marque posée dans le groupement à plus de 3 mm d'une balle ; je l'ai laissé en échec et je le dis plutôt que de changer la règle après coup.

# Troisième contrôle

- Le 31 décembre 2026, de 11 h 55 à 12 h 27 (temps universel). Même version 1.0.0-beta.8 ; un seul fichier de l'appli a changé depuis mon second passage, `js/vision/photo.js` (empreintes `/tmp/ce8/preuves/P3-0-empreintes-app.txt`, identiques à la fin, 32 fichiers). Comparaison : la bêta 7 en ligne, resservie par moi sur 8097 puis arrêtée.
- Tes bancs tournaient : rien n'est tiré des durées. Preuves en texte : `/tmp/ce8/preuves/P3-*` et les carnets suffixés `-P3`. Scripts : `p3_seul.py`, `p3_comparer_corpus.py`, et les précédents rejoués tels quels.

## Verdict final

**Livrable, à mon avis, sans réserve de ma part. La réserve S2-1 est levée.** La décision ne m'appartient pas.

- Sans taille connue, un groupement seul sur le carton n'est plus jamais compté pour un seul impact sans signe : je n'ai trouvé aucun contre-exemple sur 101 analyses sans taille faites pour cela, ni dans le navigateur.
- Avec la taille indiquée, rien n'a bougé depuis mon second passage (0 analyse changée, marques « à vérifier » comprises). Photos réelles : rien n'a bougé non plus.
- Ce qui reste, et qui va aux limites connues plutôt qu'en réserve : sans taille, un paquet de gros trous seul est compté trop haut (comme en bêta 7, tout « à vérifier », taille demandée) ; l'ombre fine (B8-2) ; les gommettes sombres et le gros trou rond seul (prix du second passage) ; IMG_4235 (B8-3) ; B8-4, B8-5, B8-7, B8-8, B8-9.
- Confiance : forte sur ce qui est rejoué à l'identique et sur les photos réelles ; moyenne sur le comportement réel d'un groupement serré, que seule la synthèse couvre ; nulle sur le téléphone réel.

## A. S2-1 dans le navigateur

`p3_seul.py`, mêmes gestes : page neuve, C50, pas d'arme, « Analyser une photo », la photo, le nombre de coups, le doublé tant qu'il est offert, « Annuler » jusqu'au bout. 20 contrôles, 20 réussis.

`u-rosace-seule.png` (7 balles de 9 mm en un seul trou de 23 mm), étape par étape :

1. Proposition : 11 impacts, les 7 balles trouvées à 3 mm près, 4 marques en trop. « 11 impacts. Touche un trou oublié pour l'ajouter, un rond pour le retirer. Les 11 ronds en pointillés sont à vérifier. Indique la taille des trous, plus bas : je sépare mieux ceux qui se touchent. »
2. « 7 » annoncé : « Tu annonces 7 coups, je compte 11 impacts : 4 de trop. Retire les ronds qui ne sont pas des trous. » Aucun doublé offert, à raison.
3. Avec une arme de 9 mm : 6 impacts sur 7, tous à vérifier ; un doublé offert, puis 7 sur 7 (comme au second passage).

| Photo de synthèse, seule sur le carton, sans arme | Balles | Bêta 7 | Bêta 8, second passage | Bêta 8, maintenant | Conseil d'indiquer la taille |
|---|---|---|---|---|---|
| `u-rosace-seule.png` | 7 | 12 (7 trouvées) | 1, non signalé | 11 (7 trouvées), tous à vérifier | oui |
| `u-carre-seul.png` | 4 | 6 (4) | 1, non signalé | 7 (4), tous à vérifier | oui |
| `u-rosace-56-seule.png` | 7 | 6 (4) | 1, non signalé | 6 (6), tous à vérifier ; doublé, puis 7 sur 7 | oui |
| `u-rosace-un-isole.png` | 8 | 13 (8) | 7 (7) | 7 (7), tous à vérifier ; doublé, puis 8 sur 8 | oui |
| `s-paquet-3.png` | 3 | 5 (3) | 1 (0) | 6 (3), tous à vérifier | oui |
| `s-paquet-4.png` | 4 | 7 (4) | 2 (2) | 8 (4), tous à vérifier | oui |
| `s-ligne-2`, `-3`, `-4`, `s-ligne-3-56` | 2, 3, 4, 3 | 4, 5, 7, 3 | 2, 3, 4, 3 | 2, 3, 4, 3, à vérifier, « Le compte y est » | oui |

Avec l'arme indiquée, les dix photos donnent les nombres du second passage. « Annuler » rend la proposition de départ dans les dix cas.

**La réserve est levée.** Le tireur sans arme voit maintenant trop de ronds plutôt que trop peu, tous en pointillés, avec la consigne qui règle le problème. C'est le comportement de la bêta 7 en ligne sur ces cas, en un peu mieux (5,6 mm exact ou presque, lignes exactes).

## B. Aucune taille connue : recherche d'un contre-exemple (Node)

`c_synthese.mjs`, groupes A, U et un groupe V nouveau (formes très serrées seules sur le carton : 2 balles, triangle, carré, rosace, en 9 mm à 2, 3, 4, 5 mm et en 5,6 mm à 1,5, 2,5, 3,5, 4 mm, bord déchiré ou net ; un trou rond seul de 4,5 à 20 mm ; carré et un trou isolé ; trous clairs).

- **Sur les 101 analyses sans taille (81 cartons ne portant qu'un amas ou qu'un trou, 20 avec un ou deux trous isolés), aucune ne donne un impact unique sans pointillés pour plusieurs balles, et toutes les marques sont « à vérifier ».**
- Tes mesures, contre les miennes (sans taille, seuls sur le carton) : files de 2, 3, 4 : 2, 3, 4, d'accord ; paquet de 3 en 9 mm : 6, d'accord ; carrés de 4 : 7 et 8, d'accord ; rosace de 7 : 11, d'accord ; rosace et un trou isolé : 7 sur 8, d'accord ; carré et un trou isolé : 5 sur 5, d'accord ; 5,6 mm, paquet de 3 : 3, paquet de 4 à 5 mm : 4, d'accord ; rosace de 5,6 mm : 6 sur 7 chez moi à 5 mm, 4 sur 7 à 4 mm (tu annonces 5).
- Ce qui reste compté pour un seul impact sans taille, toujours en pointillés et avec la consigne : les formes à peine plus grosses qu'une balle (en 9 mm, triangle à 2 et 3 mm, carré à 2 mm ; en 5,6 mm, presque tout à 3,5 mm et moins ; ton « carré serré »). La bêta 7 fait pareil ou à peine mieux sur ces cas. Limite physique, pas défaut.
- Un trou rond seul, sans taille : jusqu'à 11,4 mm, 1 impact à vérifier (la bêta 7 en propose 2 à 9 mm et 3 à 11,4 mm) ; à 12,5, 14, 16, 20 mm : 4, 6, 7, 10 marques (bêta 7 : 4, 5, 6, 10). C'est le « compté trop haut plutôt que trop bas » annoncé.
- Trous clairs ou bruns (groupes U et V) : identiques à la bêta 7 dans 24 analyses sur 24.
- À noter, avec la taille indiquée (inchangé depuis le second passage) : un triangle de trois balles de 9 mm à 4 ou 5 mm et un carré de quatre à 4 mm donnent 1 impact « à vérifier » (bêta 7 : 2). C'est la règle « pas plus d'une fois et demie la taille » ; le nombre de coups annoncé offre alors le doublé.

## C. Le corpus entier

| Groupe | Analyses | Justes, bêta 7 | Bêta 8, 1er passage | 2e passage | Maintenant | Trous manqués (2e, puis maintenant) | Impacts en trop (2e, puis maintenant) |
|---|---|---|---|---|---|---|---|
| S | 46 | 18 | 16 | 16 | 16 | 0, 0 | 857, 859 |
| N | 36 | 31 | 31 | 31 | 31 | 0, 0 | 2 459, 2 459 |
| M | 18 | 18 | 18 | 18 | 18 | 0, 0 | 0, 0 |
| T | 32 | 20 | 32 | 30 | 28 | 0, 0 | 5, 14 |
| A | 42 | 18 | 28 | 31 | 32 | 15, 5 | 0, 11 |
| L | 12 | 2 | 4 | 4 | 4 | 17, 17 | 10, 13 |
| B | 20 | 12 | 15 | 16 | 15 | 0, 0 | 7, 8 |
| Q | 24 | 13 | 20 | 20 | 20 | 24, 24 | 0, 0 |
| X | 24 | 20 | 20 | 20 | 20 | 0, 0 | 468, 468 |
| I | 26 | 6 | 20 | 20 | 20 | 6, 6 | 0, 0 |
| K | 24 | 4 | 5 | 7 | 7 | 26, 26 | 0, 0 |
| R | 30 | 3 | 10 | 8 | 8 | 19, 19 | 63, 63 |
| **Total** | **334** | **165** | **219** | **221** | **219** | **107, 97** (bêta 7 : 156) | **3 869, 3 895** (bêta 7 : 4 023) |
| U (second contrôle) | 64 | 12 | | 35 | 38 | 55, 27 | 4, 14 |
| V (nouveau) | 105 | 15 | | | 25 | 164 (bêta 7 : 162) | 41 (bêta 7 : 40) |

La bêta 7 donne exactement ses résultats des deux premiers passages. Sur les 398 analyses de la bêta 8 déjà faites au second passage : 378 identiques, 14 meilleures, **6 en recul, toutes sans taille** ; avec la taille, aucune n'a changé.

1. Trou rond de 13 mm seul, sans taille : 1 impact devient 4, à vérifier. Trou rond de 16 mm seul : 1 devient 7. Conséquence annoncée (la taille par défaut sert).
2. Deux balles de 9 mm à 4 mm, seules, sans taille : 2 impacts deviennent 4 (les 2 balles et 2 en trop ; bêta 7 : 3).
3. Fond perforé à petits pois, sans taille : 5 trous sur 6 sans rien en trop redeviennent 5 et 3 en trop (valeur du premier passage).
4. Trou à cheval sur le bord du noir à 96 mm, sans taille : 1 marque redevient 2 (valeur du premier passage et de la bêta 7).
5. Ombre ronde de 30 mm sur cible neuve, sans taille : 4 impacts inventés deviennent 6 (bêta 7 : 21).

Aucun de ces reculs ne me paraît grave : tous sont en pointillés, aucun ne fait perdre une balle. Le groupe A gagne 10 trous (les paquets seuls) et prend 11 marques en trop.

## D. Photos réelles

- En Node, impact par impact contre mon second passage (`P3-D-photos-reelles.txt`) : 35 / 35 (12 et 12 à vérifier), 40 / 44 (22 et 26), 24 / 27 (17 et 21), 43 / 52 (27 et 36), 41 / 41 (29 et 28), 55 / 46 (37 et 24) ; écart de place 0,00 mm, aucune marque « à vérifier » changée, cible proposée inchangée ; IMG_4325 refusée. Identique pour les deux versions, 12 photos sur 12. Tes mesures sont confirmées. La comparaison à mes relevés (IMG_4451 et photo du 30 décembre) est identique ligne pour ligne à celle du second passage.
- Dans le navigateur : mêmes nombres et mêmes ronds « à vérifier » qu'au second passage (38 / 45, 35 / 35, 40 / 49, 41 / 41, 54 / 44 ; listes identiques entre bêta 7 et bêta 8 sur les trois photos à fond clair ou brun), **sauf une différence : IMG_4235 sans arme donne toujours 23 impacts, mais 23 « à vérifier » au lieu de 18.** En Node, la même photo sans taille n'a pas bougé (27, dont 21 à vérifier). Le navigateur décode l'image à sa façon et n'y trouve sans doute pas assez de trous ronds pour lire une taille : c'est alors ta nouvelle règle qui joue. Sans gravité (plus prudent, même compte), mais tes mesures ne le voient pas : à savoir. 6 contrôles, 4 réussis ; les 2 échecs sont toujours mon attente trop stricte.

## Le reste, rejoué

- Coups annoncés (`d_coups.py`) : 18 réussis sur 20, les 2 mêmes échecs sur la bêta 7 ; deux balles à 2 mm, inchangé.
- Mes 7 photos de synthèse dans le navigateur : mêmes comptes qu'aux deux premiers passages (B8-2 : bande de 4 mm, 28 sans arme et 19 avec ; B8-4 : 0 impact).
- Carabine 100 m (photos jouées sans arme) : 27 réussis sur 27 ; 5 impacts, 0 à vérifier sur les trois photos à cinq trous, 0 impact sur la cible neuve.
- Non-régression : 72 réussis sur 72.
- Tes essais, depuis ma copie hors projet rafraîchie : 51 tests de l'analyse d'une photo réussis sur 51 ; les 16 essais « Photo » de la suite dans le navigateur réussis, dont F76 étendu (rosace seule : 11 à vérifier sans taille, 6 avec « 9 mm » ; carré serré : 1 à vérifier, taille demandée).

## Bilan chiffré du troisième contrôle

| Lot | Contrôles | Réussis | Échecs |
|---|---|---|---|
| Groupement seul sans arme (A) | 20 | 20 | 0 |
| Photos réelles dans le navigateur (D) | 6 | 4 | 2 (mon attente trop stricte) |
| Coups annoncés | 20 | 18 | 2 (sur la bêta 7) |
| Synthèse dans le navigateur | 7 | 5 | 2 (B8-2, B8-4, inchangés) |
| Carabine 100 m | 27 | 27 | 0 |
| Non-régression | 72 | 72 | 0 |
| **Mes contrôles dans le navigateur** | **152** | **146** | **6** |
| Essais « Photo » de l'équipe, navigateur | 16 | 16 | 0 |
| Tests de l'analyse d'une photo, code pur | 51 | 51 | 0 |

En Node : 503 analyses de synthèse par version (334 du corpus, 64 du groupe U, 105 du groupe V), 12 analyses de photos réelles par version.

## Non lancé au troisième contrôle

- La suite complète de l'équipe (76 essais) et `npm test` en entier : non lancés. Raison : tes bancs occupaient la machine et tu la rejoues après moi.
- Durée de l'analyse, passage depuis la bêta 7, tireur resté sur 300 m, curseur du clavier : non rejoués (un seul fichier de vision a changé).
- `controle_negatif.py`, `banc_analyse.py`, téléphone réel : comme avant.

## Ce que j'ai touché au troisième contrôle

- Dans le projet : ce rapport seulement (cette partie et une ligne de renvoi sous le verdict du second passage). Les 32 empreintes de `app/` sont identiques au début et à la fin.
- Mon serveur de la bêta 7 (8097), lancé deux fois, est arrêté par son numéro. Le serveur du coordinateur (8090) et ses bancs n'ont pas été touchés.
- Aucune copie de photo privée (lecture sur place), aucune image dans `essais/` ni `docs/`.
