# Rapport du testeur indépendant : version 1.0.0-beta.10

- Contrôle du 1er janvier 2027, de 07 h 52 à 08 h 10 (temps universel). Version contrôlée : 1.0.0-beta.10, servie par le coordinateur sur `http://localhost:8090/app/` (source `app/`). Version de comparaison : la bêta 9 (`/tmp/beta9/app`), servie par moi sur le port 8097, puis arrêtée.
- Méthode : vrai navigateur (Chromium sans écran, tactile, 390 x 844, puis 320 x 568, puis texte à 200 %), avec mes propres scripts, sans lire les essais de l'équipe ni le code de l'appli. Quand l'écran affirme quelque chose (« gardée », « ne compte pas »), je relis les données du téléphone (IndexedDB) au même moment.
- Nature des résultats, toujours dite : **tir simulé** (essai sans caméra), **photo de synthèse** (série créée par l'appli à partir d'une photo fabriquée), **série fabriquée** (écrite par moi dans la base du navigateur). Rien ici n'est un résultat de stand.
- Je teste, je ne corrige pas. Rien n'a été modifié dans `app/` : les 34 empreintes relevées au début sont identiques à la fin (`/tmp/ce10/preuves/0-empreintes-app.txt`, `9-empreintes-app-fin.txt`). Par rapport à la bêta 9, six fichiers diffèrent : `css/appli.css`, `js/app.js`, `js/base.js`, `js/dessin-cible.js`, `js/ecran-progression.js`, `sw.js`. La version de la base de données est restée à 1.
- Une suite d'essais tournait sur la même machine : je ne tire aucune conclusion de vitesse.
- Scripts et preuves en texte hors du projet : `/tmp/ce10/scripts/`, `/tmp/ce10/preuves/`.

## Verdict

**Livrable sans réserve, à mon avis.** La décision ne m'appartient pas.

- Les trois changements (C, D, G) font ce qui est annoncé, dans tous les cas que j'ai su fabriquer.
- La phrase « Série gardée » n'a jamais menti : je ne l'ai vue que lorsque la série était lisible dans la base, avec la bonne nature (vraie série ou essai), une seule fois, et jamais sur le résultat d'une autre série, y compris en forçant une course entre l'écriture et l'ouverture d'une autre série.
- Aucun recul trouvé dans ce que j'ai rejoué de la bêta 9.
- Ce que je relève est mineur ou d'observation (voir B10-1 à B10-6).

Confiance : forte sur C, D et G dans le navigateur (données relues, cas nombreux) ; forte sur l'absence de recul dans ce que j'ai rejoué ; moyenne sur le lecteur d'écran et sur la lisibilité des points en plein jour (mesures de contraste, pas d'œil humain au soleil) ; nulle sur le téléphone réel, où rien n'a été essayé.

## Ce que j'ai fait

| Lot (preuve dans `/tmp/ce10/preuves/`) | Vérifications | Réussies | Échecs | Dont erreurs de mes scripts |
|---|---|---|---|---|
| Phrase « Série gardée » et Progression vide (`C1`) | 13 | 13 | 0 | 0 |
| Bouton « Mes courbes » (`D1`) | 8 | 8 | 0 | 0 |
| Vignettes (`G1`, `G1c`) | 9 | 8 | 1 | 0 |
| Lisibilité aux trois formats, cadrage (`L2`) | 7 | 7 | 0 | 0 |
| Enchaînements, course, passage depuis la bêta 9 (`X3`, `X3b`) | 7 | 6 | 1 | 1 |
| Sans stockage, comparaison à la bêta 9 (`X4`) | 2 | 1 | 1 | 0 |
| Non-régression, 72 contrôles repris de la bêta 9 (`N1`) | 72 | 72 | 0 | 0 |
| Justesse de Progression (`J1`, `J2`) | 46 | 43 | 3 | 3 |
| « Un coup hors du carton ? » et stock (`H1`) | 14 | 13 | 1 | 1 |
| Toucher et glisser sur les courbes (`G1b`) | 6 | 6 | 0 | 0 |
| **Total** | **184** | **177** | **7** | **5** |

Les deux échecs qui ne viennent pas de mes scripts sont B10-2 et un cas fabriqué d'impacts hors du carton (B10-5). Mes cinq erreurs : un script qui cherchait le bouton « Essayer sans caméra » après « Nouvelle série » (rejoué avec succès), trois échecs connus de mon lot des dates (plantage sur les langues, arrondi d'un record, mot attendu dans une note), et mon script de suppression d'un lot, fautif depuis la bêta 9.

## C. Progression vide et phrase du résultat

**Progression sans aucune série.** Vu : « Aucune série pour l'instant. / Tes courbes apparaîtront ici toutes seules, après ta première série. / Pour tirer, va dans l'onglet Tir. » Aucun bouton hors de la barre d'onglets. Après suppression de la seule série : « Série supprimée. » puis les mêmes trois phrases.

**La phrase, contre les données du téléphone.**

| Cas | Ce que dit l'écran | Ce qu'il y a dans la base au même moment |
|---|---|---|
| Tir simulé, « Terminer » | « Essai gardé. Il ne compte pas dans ta progression. » | la série, marquée simulée, 3 impacts ; Progression dit « Tes tirs simulés ne comptent pas ici… » |
| Photo de synthèse validée | « Série gardée. Ta progression est à jour. » | la série, vraie, 6 impacts ; Progression la compte (une séance, 8,2 points par coup) |
| Essai interrompu (page rechargée sans terminer), « Garder et voir le résultat » | « Essai gardé. Il ne compte pas dans ta progression. » | rien avant le geste, la série simulée après |
| Essai interrompu, « Effacer » | « Série interrompue effacée. », rien d'autre | aucune série de plus |
| Stockage refusé, tir simulé puis photo | « Ici, cette série sera perdue à la fermeture de l'appli. Pour la garder, ouvre l'appli dans Safari ou Chrome, hors navigation privée. » ; jamais « gardé » | rien |
| Écriture refusée au moment de valider (dans les séries, les impacts ou les séances) | l'écran reste sur « Vérifie les impacts », pas de phrase | rien (0 série, 0 impact) |
| Stockage lent (fin d'écriture retardée de 2,5 s) | la phrase apparaît après 2,5 s | à cet instant, la série est lisible depuis un autre onglet |
| Photo d'une cible neuve, aucun impact | « Valider » inactif, rien n'est gardé, pas de phrase | rien |

**Une seule fois, pour cette série seulement.** La phrase ne revient pas : série rouverte par son adresse, depuis « Séances », page rechargée, « Mes courbes » puis retour du navigateur, autre série ouverte puis retour, résultat du tir simulé rouvert. Deux onglets : gardée dans le premier, ouverte dans le second, pas de phrase dans le second. « Nouvelle série » puis « Terminer » : la phrase est montrée pour la nouvelle série.

**Course.** Pendant que la seconde série s'écrit (écritures ralenties de 2,5 s), j'ouvre le résultat de la première : 50 relevés en 5 secondes, la phrase n'apparaît jamais sur la première. La seconde est bien gardée ; sa phrase n'est alors jamais montrée, ce qui ne ment pas.

**Après d'autres gestes sur la même série.** « Un coup hors du carton ? » qui vide le lot : la phrase laisse la place à l'annonce du lot, une seule à l'écran. Date changée, feuille de l'arme ouverte puis annulée : plus de phrase, rien de faux. Série supprimée aussitôt : plus aucun « gardée » nulle part.

Non couvert par moi : « Terminer » en direct avec la caméra, et une vraie série interrompue (il me faudrait une vidéo injectée ; je n'ai que l'essai sans caméra et la photo).

## D. Bouton « Mes courbes »

- Présent, au-dessus du titre, 175 x 44 points (282 x 60 avec le texte à 200 %), après un tir simulé, après une photo validée, sur une série ouverte depuis « Séances », depuis un record, depuis « Dernière série ». La flèche est cachée aux lecteurs d'écran, le nom lu est « Mes courbes ».
- Il ouvre Progression ; le retour du navigateur ramène au même résultat ; l'avance y retourne ; un retour de plus ramène à l'écran d'avant.
- La séance regardée reste choisie : vue « 1 mois », séance du 9 décembre choisie, série du 16 décembre ouverte, « Mes courbes » : toujours « 1 mois » et le 9 décembre ; de même depuis un record, et après deux retours du navigateur (séries fabriquées).
- Clavier seul : à l'arrivée le curseur est sur le titre ; « Mes courbes » est juste avant (Maj+Tab), cadre visible, Entrée ouvre Progression et le curseur va sur son titre.
- Série inexistante (« Cette série n'existe plus. ») : pas de bouton « Mes courbes », seulement « Voir mes séries ».

## G. Vignettes

- 14 séries fabriquées : chaque vignette de « Séances » porte exactement les impacts de sa série (même nombre, mêmes places au centième de millimètre), sans numéro : 5 impacts, 1 impact au centre, 60 impacts, tir simulé, date illisible, carabine 50 m, carabine 100 m, carabine 300 m. Série dont les impacts ne sont pas dans la base, série de zéro impact : cible sans point, sans erreur.
- Chaque vignette a le même cadre que le tracé du résultat de la même série (13 séries comparées). Le tracé du résultat garde ses numéros.
- Le cadre suit les impacts : tout dans le noir, cadre de 250 mm ; un impact à 110, 130, 180, 250 mm du centre, le cadre s'élargit (286, 338, 468, 530 mm) et tous les impacts posés sur le carton sont dedans.
- Accueil, « Dernière série » : la vignette montre les impacts de la série la plus récente.
- Page « Ta cible » : sept cibles neuves, aucun impact dessiné.
- Longue liste : 240 séries de 10 impacts, 240 vignettes à 10 points, aucune erreur, la dernière ligne s'ouvre.
- Séries faites avec la bêta 9 puis relues en bêta 10 au même endroit : mêmes séries et mêmes impacts dans la base, vignettes avec leurs points, aucune phrase « gardée » sur ces anciennes séries, bouton « Mes courbes » présent.
- Par rapport à la bêta 9 : même ligne, même texte, même nom lu ; seule la vignette change (cible neuve avant, impacts maintenant).

## Constats

Aucun constat bloquant ni important.

**B10-1. Observation, simplicité : deux messages empilés sur le résultat d'un tir simulé.**
- Étapes : page neuve ; cible C50 ; « Essayer sans caméra » ; 3 tirs ; « Terminer ».
- Attendu : une seule information sur la nature de la série.
- Vu : « Essai gardé. Il ne compte pas dans ta progression. », et juste dessous « Tir simulé : ce n'est pas un résultat de stand. » Les deux sont vrais et ne disent pas la même chose, mais ils répètent que c'est un essai. Après rechargement, seul le second reste.

**B10-2. Mineur : sans stockage, l'avertissement du résultat disparaît après un aller et retour, alors que la série n'est toujours pas gardée.**
- Étapes : ouverture de la base refusée (mon script, comme en navigation privée stricte) ; C50 ; photo de synthèse validée ; le résultat dit « Ici, cette série sera perdue à la fermeture de l'appli… » ; toucher « Mes courbes » ; retour du navigateur.
- Attendu : le résultat dit encore que la série sera perdue.
- Vu : plus aucun message sur le résultat. L'avertissement général (« Ici, tes séries ne seront pas gardées après la fermeture… ») reste affiché sur l'accueil et sur Progression, où la série apparaît tant que l'appli est ouverte. Rien ne ment, mais l'écran de la série ne dit plus qu'elle est en sursis.

**B10-3. Observation : taille des points des vignettes.**
- Vu : vignette de 48 points de côté, à toutes les tailles de texte ; chaque impact est un point magenta de 2,4 points de rayon, avec un liseré blanc. Contraste mesuré du point : 3,4 contre le noir de la cible, 4,2 contre le carton ; liseré blanc à 18,9 contre le noir.
- Sur capture agrandie, les points se voient bien. Ce que donne un point de 5 points de large au soleil, seul un vrai téléphone le dira.

**B10-4. Observation : ce que lit un lecteur d'écran.**
- Vu : la vignette a pour nom celui de la cible (« Pistolet précision 25 m et 50 m (C50) »), comme en bêta 9 ; elle ne dit pas qu'elle montre les impacts. La ligne lue est : nom de la cible, date, « 3 impacts · groupement 76 mm · 27 points », « Photo ». Le nombre d'impacts est donc dit par le texte.
- La phrase « Série gardée » est une zone d'état déjà présente quand l'écran s'affiche : un vrai lecteur d'écran l'annonce-t-il à l'arrivée ? À vérifier sur téléphone.

**B10-5. Observation : trois cas fabriqués que l'appli ne sait pas créer.**
- Série sur une cible inconnue du catalogue : pas de vignette du tout. Série sur la cible à plaques (gongs) : vignette des plaques, sans point. Impacts à 400 mm du centre d'une C50 (hors du carton) : hors du cadre, dans la vignette comme dans le tracé du résultat.
- Aucun de ces cas ne vient d'un geste du tireur ; je les note pour mémoire.

**B10-6. Observation : « Mes courbes » sur un tir simulé.**
- Vu : le bouton mène à Progression, où cet essai ne compte pas ; avec seulement des tirs simulés, l'écran dit « Tes tirs simulés ne comptent pas ici. Tire une vraie série : ta courbe commencera avec elle. » C'est cohérent avec la phrase du résultat. Le bouton fait la même chose que l'onglet Progression, en gardant la séance choisie.

## Régressions

- Mon lot de 72 contrôles (accueil, cible, essai sans caméra, annuler, terminer, résultat, Progression, Matériel, photo de synthèse, Minuteur, rechargement sans réseau après une première visite, aucune requête hors de la machine) : 72 sur 72.
- Justesse de Progression (moyennes, points par coup, tendance, records, fuseaux, heure d'été, vues par mois, dates futures) : 43 sur 46 ; les trois échecs sont de mon fait, les mêmes qu'à la bêta 9.
- « Un coup hors du carton ? » et stock : 13 sur 14 ; l'échec est mon script de suppression d'un lot.
- Toucher et glisser sur les courbes : 6 sur 6.
- Lisibilité (résultat avec la phrase et le bouton, accueil, « Séances ») à 390, 320 et texte à 200 % : 6 sur 6. Rien ne déborde ; la phrase est visible sans défiler ; texte de la phrase à 13,9 de contraste, coche à 5,3, bordure verte à 5,9.

## Simplicité

- Une phrase de trop : non. Deux messages qui se répètent : un cas, B10-1.
- Un bouton de trop : « Mes courbes » double l'onglet Progression, mais il dit ce qu'il fait et garde la séance choisie.
- Un écran de trop : non. Progression vide n'a plus de bouton et renvoie à l'onglet Tir.
- Libellés : « Mes courbes », « Série gardée. Ta progression est à jour. », « Essai gardé. Il ne compte pas dans ta progression. » disent ce qu'ils font. La flèche vers la gauche de « Mes courbes » n'est pas un retour : après un tir, on arrive sur un écran où l'on n'était pas. Je ne l'ai pas vu gêner ; à regarder à l'usage.

## À vérifier (non reproduit ou non lancé)

- « Terminer » en direct avec la caméra, et vraie série interrompue puis reprise : non lancé, je n'ai pas de vidéo injectée dans mes scripts. Couvert chez moi seulement par l'essai sans caméra et par la photo.
- Écriture refusée au moment de valider une photo : l'écran reste sur « Vérifie les impacts » et je n'ai relevé aucun message d'erreur dans les 2,5 secondes ; je n'ai pas comparé à la bêta 9 et je ne sais pas si un message passe plus tôt. À regarder.
- Hors ligne : vérifié seulement par mon contrôle « rechargement sans réseau après une première visite » (réussi). L'installation sur l'écran d'accueil et le service de mise en cache sur téléphone : non lancé.
- La suite de l'équipe, `npm test`, les passages depuis les versions antérieures à la bêta 9, `controle_negatif.py` : non lancés par moi.
- Minuteur et carnet de tir : pas de scénario à moi au-delà de mon lot de 72 contrôles.

## Ce que seul un vrai téléphone peut montrer

1. Les points des vignettes en plein jour, et la coche verte de la phrase.
2. Le lecteur d'écran : annonce de « Série gardée » à l'arrivée sur le résultat, ordre de lecture (« Mes courbes », titre, phrase), lecture d'une ligne de « Séances ».
3. La vraie navigation privée de Safari : la phrase « sera perdue à la fermeture ».
4. « Terminer » en direct avec la caméra, puis la phrase et la vignette de cette série.
5. Le pouce sur « Mes courbes », tout en haut de l'écran, téléphone tenu d'une main.

## Ce que j'ai touché

- Créé dans le projet : ce rapport, rien d'autre.
- Programmes lancés par moi et arrêtés par leur numéro : serveur de la bêta 9 (8097), serveur de passage (8098). Le serveur du coordinateur (8090) et sa suite d'essais n'ont pas été touchés.
- Rien du dossier privé `replica/` n'est dans ce rapport.

# Second contrôle

- Le 1er janvier 2027, de 08 h 36 à 08 h 46 (temps universel). Même version 1.0.0-beta.10, modifiée depuis mon premier contrôle : deux fichiers ont changé, `js/app.js` et `js/ecran-photo.js` (empreintes `/tmp/ce10/preuves/P2-0-empreintes-app.txt`, identiques à la fin, 34 fichiers).
- Même méthode : vrai navigateur, mes scripts, base du téléphone relue quand l'écran affirme quelque chose. Tirs simulés et photos de synthèse ; les refus d'écriture et de stockage sont provoqués par mon script. Rien n'est un résultat de stand. La machine était partagée : aucune conclusion de vitesse.
- Le premier contrôle ci-dessus n'est pas réécrit. Preuves : `/tmp/ce10/preuves/P2-second-controle.json` et les carnets suffixés `-P2`. Script nouveau : `/tmp/ce10/scripts/p2.py`.

## Avis mis à jour

**Livrable sans réserve, à mon avis.** La décision ne m'appartient pas.

- B10-1 et B10-2 sont corrigés. Le défaut ancien de l'écriture refusée est corrigé lui aussi, dans tous les enchaînements que j'ai essayés, sans rien laisser de faux dans la base.
- Rien d'autre n'a bougé dans ce que j'ai rejoué.
- Un constat nouveau, mineur (B10-7), et deux observations.

Confiance : forte sur les quatre points dans le navigateur ; moyenne sur ce que dira la feuille sur un vrai téléphone plein (je ne peux que provoquer le refus moi-même) ; nulle sur le téléphone réel.

## Ce que j'ai fait

| Lot | Vérifications | Réussies | Échecs | Dont erreurs de mes scripts |
|---|---|---|---|---|
| Les quatre points et leurs alentours (`P2-second-controle`) | 12 | 10 | 2 | 2 |
| Phrase « Série gardée », Progression vide (`C1-…-P2`) | 13 | 13 | 0 | 0 |
| « Mes courbes » (`D1-…-P2`) | 8 | 8 | 0 | 0 |
| Vignettes (`G1-…-P2`) | 8 | 7 | 1 | 0 |
| Lisibilité aux trois formats (`L2-…-P2`) | 7 | 7 | 0 | 0 |
| Enchaînements, course, passage depuis la bêta 9 (`X3-…-P2`, `X3b-…-P2`) | 7 | 6 | 1 | 1 |
| Sans stockage, comparaison à la bêta 9 (`X4-…-P2`) | 2 | 2 | 0 | 0 |
| Non-régression, 72 contrôles (`N1-…-P2`) | 72 | 72 | 0 | 0 |
| **Total** | **129** | **125** | **4** | **3** |

Mes trois erreurs : deux contrôles qui comptaient deux messages sur le résultat d'un essai parce que la phrase est un élément placé à l'intérieur du bandeau (vérifié ensuite dans la page et sur capture : une seule phrase à l'écran) ; et mon ancien script de « Nouvelle série », déjà fautif au premier contrôle et remplacé. Le quatrième échec est le cas fabriqué d'impacts hors du carton (B10-5), inchangé.

## État de B10-1 et B10-2

**B10-1 : corrigé.** Tir simulé, « Terminer » : un seul message, le bandeau, qui dit « Tir simulé : ce n'est pas un résultat de stand. Essai gardé. Il ne compte pas dans ta progression. » ; la série simulée est dans la base. Série rouverte (rechargée, depuis « Séances », après « Mes courbes » et retour) : le bandeau seul, « Tir simulé : ce n'est pas un résultat de stand. » Second essai gardé après « Nouvelle série » : de nouveau un seul message avec la phrase.

**B10-2 : corrigé.** Ouverture de la base refusée, photo de synthèse validée : « Ici, cette série sera perdue à la fermeture de l'appli. Pour garder les suivantes, ouvre l'appli dans Safari ou Chrome, hors navigation privée. » Le message est encore là après « Mes courbes » et retour, après un passage par Matériel et Tir puis « Dernière série », et quand la série est rouverte depuis « Séances ». Jamais « Série gardée ».

## Point 3 : quand le téléphone refuse de garder la série

Refus provoqué par mon script (toute écriture dans un magasin de la base est refusée), avec un lot de 50 cartouches lié à l'arme pour surveiller le stock.

| Cas | Ce que j'ai vu |
|---|---|
| « Valider » une photo, refus sur les séries | feuille « La série n'a pas pu être gardée », « Ta photo et tes impacts sont toujours là. Libère un peu de place sur le téléphone, puis touche de nouveau « Valider ». », bouton « Compris » ; base : 0 série, 0 impact, 0 séance, lot à 50 ; après « Compris » : écran « Vérifie les impacts », photo et 6 impacts toujours là, « Valider 6 impacts » actif |
| Le même, refus sur les impacts, puis sur les séances | identique : rien dans la base, pas de série sans ses impacts, lot à 50 |
| Refus deux fois de suite | la feuille revient, toujours rien dans la base |
| Place revenue, « Valider » | « Série gardée. Ta progression est à jour. » ; base : 1 série, 6 impacts, 1 séance, lot à 44 (les cartouches ne sortent qu'une fois) |
| Refus, puis autre photo (7 impacts), « Valider » | la seconde est gardée seule, 7 impacts ; la première n'a laissé aucune trace |
| Série interrompue, « Garder et voir le résultat », refus sur les séries deux fois puis sur les impacts | feuille à chaque fois : « Elle t'attend toujours ici, avec ses impacts. Libère un peu de place sur le téléphone, puis touche de nouveau « Garder et voir le résultat ». » ; rien dans la base ; série toujours proposée sur l'accueil, bouton prêt |
| Place revenue, « Garder et voir le résultat » | gardée une seule fois, 3 impacts, phrase de l'essai ; plus de série interrompue sur l'accueil |
| « Terminer » un essai sans caméra, refus | feuille : « Tes impacts sont toujours là. Libère un peu de place sur le téléphone, puis touche de nouveau « Terminer ». » ; l'écran de tir reste, rien dans la base |
| Quitter l'écran juste après « Valider » pendant un refus | voir B10-8 |

Aucune erreur de console dans ces parcours.

## Point 4 : rien d'autre n'a bougé

- Vraie série d'après photo : « Série gardée. Ta progression est à jour. », seule, avec sa coche ; une seule fois ; jamais sur une autre série (13 vérifications sur 13, course comprise).
- « Mes courbes » : 8 sur 8. Vignettes : 7 sur 8, l'échec est le cas fabriqué B10-5. Progression vide : inchangée. Lisibilité aux trois formats : 7 sur 7.
- Séries de la bêta 9 relues au même endroit : données intactes, version de la base à 1.
- Mon lot de non-régression : 72 sur 72.

## Constats nouveaux

**B10-7. Mineur : la feuille « La série n'a pas pu être gardée » affiche le texte brut de l'erreur.**
- Étapes : cible C50 ; photo de synthèse analysée ; refus d'écriture provoqué par mon script, dont l'erreur porte le texte « Écriture refusée (testeur) » ; « Valider ».
- Attendu : un titre, ce qui reste à l'écran, quoi faire ; aucun mot technique.
- Vu : entre le titre et la consigne, la feuille écrit « Écriture refusée (testeur) », c'est-à-dire mot pour mot le texte de l'erreur que j'ai fabriquée. Sur un vrai téléphone, c'est donc le texte de l'erreur du navigateur qui s'affichera à cet endroit ; je ne sais pas lequel (probablement en anglais). Même chose dans les feuilles de la série interrompue et de « Terminer ».
- La consigne qui suit est claire et suffit. À vérifier sur téléphone : ce que cette ligne dit vraiment.

**B10-8. Observation : si l'on quitte l'écran juste après « Valider » et que l'enregistrement est refusé, rien ne le dit là où l'on est.**
- Étapes : photo analysée ; refus d'écriture et lectures ralenties de 1,5 s ; « Valider », puis 0,15 s après, aller sur Matériel.
- Vu : on reste sur Matériel, sans feuille. Rien n'est dans la base. En revenant sur l'analyse d'une photo, la photo et ses 6 impacts sont toujours là et « Valider » garde la série. Rien n'est perdu ni faux, mais le tireur qui ne revient pas ne sait pas que sa série n'est pas gardée.

**B10-9. Observation : tir simulé sans stockage, deux messages.**
- Vu : « Ici, cette série sera perdue à la fermeture de l'appli. Pour garder les suivantes… » et, dessous, « Tir simulé : ce n'est pas un résultat de stand. » Ils ne disent pas la même chose ; pas de « Essai gardé », ce qui est juste.

## À vérifier

- Le texte exact de la deuxième ligne de la feuille quand un vrai téléphone est plein (B10-7).
- « Terminer » en direct avec la caméra refusé par le téléphone : non lancé, je n'ai pas de vidéo injectée ; seul l'essai sans caméra est couvert.
- La suite de l'équipe, `npm test`, `controle_negatif.py` : non lancés par moi.

## Ce que j'ai touché au second contrôle

- Dans le projet : ce rapport seulement (cette section). Les 34 empreintes de `app/` sont identiques au début et à la fin.
- Mes serveurs (8097 pour la bêta 9, 8098 pour le passage) sont arrêtés par leur numéro. Le serveur du coordinateur (8090) et ses essais n'ont pas été touchés.

# Troisième contrôle

- Le 1er janvier 2027, de 08 h 51 à 09 h 00 (temps universel). Même version 1.0.0-beta.10 ; deux fichiers ont changé depuis mon second contrôle, `js/app.js` et `js/ecran-photo.js` (empreintes `/tmp/ce10/preuves/P3-0-empreintes-app.txt`, identiques à la fin, 34 fichiers).
- Même méthode : vrai navigateur, mes scripts, base du téléphone relue. Tirs simulés et photos de synthèse ; les refus d'écriture sont provoqués par mon script. Rien n'est un résultat de stand ; machine partagée, aucune conclusion de vitesse. Les deux premiers contrôles ne sont pas réécrits. Preuves : `/tmp/ce10/preuves/P3-troisieme-controle.json` et les carnets suffixés `-P3`. Script nouveau : `/tmp/ce10/scripts/p3.py`.

## Avis mis à jour

**Livrable sans réserve, à mon avis.** La décision ne m'appartient pas.

- B10-7 et B10-8 sont corrigés. Rien n'a bougé autour.
- Une observation nouvelle, sans gravité (B10-10).

Confiance : forte sur ces deux points dans le navigateur ; moyenne sur ce qui se passera sur un vrai téléphone plein (je provoque le refus moi-même) ; nulle sur le téléphone réel.

## Ce que j'ai fait

| Lot | Vérifications | Réussies | Échecs |
|---|---|---|---|
| Les deux points (`P3-troisieme-controle`) | 7 | 6 | 1 (observation B10-10) |
| Contrôles du second passage rejoués, avec la phrase de la feuille exigée (`P2-rejoue-P3`) | 12 | 12 | 0 |
| Phrase « Série gardée », Progression vide (`C1-…-P3`) | 13 | 13 | 0 |
| Non-régression, 72 contrôles (`N1-…-P3`) | 72 | 72 | 0 |
| **Total** | **104** | **103** | **1** |

Une erreur de ma part à dire : mon premier lancement de `p3.py` a planté avant tout contrôle (une fonction de mes scripts n'était pas chargée) ; corrigé et relancé en entier.

## B10-7 : corrigé

Refus provoqué par mon script au moment d'écrire la série, avec trois erreurs de navigateur différentes (« Écriture refusée (testeur) », « The quota has been exceeded. », « An internal error was encountered in the Indexed Database server »).

| Feuille | Ce que j'ai vu |
|---|---|
| « Valider » une photo | « La série n'a pas pu être gardée / Le téléphone a refusé de l'enregistrer, le plus souvent par manque de place. / Ta photo et tes impacts sont toujours là. Libère un peu de place sur le téléphone, puis touche de nouveau « Valider ». / Compris » : aucun des trois textes bruts n'apparaît |
| « Terminer » un essai | même titre, même seconde ligne, « Tes impacts sont toujours là… touche de nouveau « Terminer ». » |
| Série interrompue, « Garder et voir le résultat » | même titre, même seconde ligne, « Elle t'attend toujours ici, avec ses impacts… » |

Dans les trois cas : rien dans la base après le refus ; place revenue, la série est gardée une seule fois et la phrase est vraie (« Série gardée. Ta progression est à jour. » ou celle de l'essai).

## B10-8 : corrigé

Photo analysée ; refus d'écriture et lectures ralenties de 1,5 s ; « Valider », puis 0,15 s après je vais sur un autre onglet. Essayé vers Matériel, vers Progression, vers Tir.

- Aucune feuille ailleurs.
- L'annonce « La série d'après photo n'a pas pu être gardée. Libère un peu de place sur le téléphone, puis rouvre « Analyser une photo » pour la valider. » s'affiche sur l'écran où je suis arrivé (Matériel, Progression ou Tir selon le cas), une fois et une seule : elle n'est plus là sur les deux écrans suivants, ni en revenant au premier.
- Rien dans la base. Dans « Analyser une photo », la photo et ses 6 impacts attendent ; « Valider » garde alors la série (1 série, phrase vraie), sans nouvelle annonce.
- Aucune erreur de console.

## Rien n'a bougé autour

- Refus sans quitter l'écran (sur les séries, les impacts, les séances), deux fois de suite, puis place revenue, avec un lot lié à l'arme : feuille, base vide, lot à 50, puis une seule série, 6 impacts, lot à 44. Refus puis autre photo. Série interrompue refusée trois fois puis gardée. 12 sur 12.
- Vraie série gardée avec sa phrase et sa coche, une seule fois, jamais sur une autre série ; essai gardé avec un seul message ; sans stockage, l'avertissement qui reste : 13 sur 13, plus les contrôles rejoués ci-dessus.
- Mon lot de non-régression : 72 sur 72.

## Constat nouveau

**B10-10. Observation : une erreur ordinaire en anglais serait montrée telle quelle.**
- Étapes : photo analysée ; mon script fait échouer l'écriture avec une erreur ordinaire du langage (ni une erreur du stockage, ni une erreur de type) portant le texte « Something went wrong » ; « Valider ».
- Vu : la seconde ligne de la feuille dit « Something went wrong ». Avec une erreur de type (« undefined is not an object… »), la feuille dit bien la phrase du téléphone.
- C'est la règle annoncée (un message écrit par l'appli reste montré tel quel) : l'appli ne peut pas distinguer son propre message d'une autre erreur de la même sorte. Je n'ai pas de cas réel où le navigateur renvoie une telle erreur à cet endroit ; je le note pour mémoire.

## Une observation de plus

- Même départ que B10-8, puis page rechargée avant de changer d'écran : après le rechargement, l'annonce n'est plus là (elle a déjà été montrée) et « Analyser une photo » ne propose plus la photo. La photo en attente ne vit que tant que l'appli reste ouverte ; rien n'est faux dans la base. L'annonce dit de rouvrir « Analyser une photo » : c'est vrai tant qu'on ne ferme ni ne recharge l'appli.

## À vérifier

- Sur un vrai téléphone plein : la feuille et l'annonce telles qu'elles s'affichent.
- « Terminer » en direct avec la caméra refusé par le téléphone : non lancé, pas de vidéo injectée dans mes scripts.
- La suite de l'équipe, `npm test`, `controle_negatif.py` : non lancés par moi.
- « Mes courbes », vignettes, lisibilité aux trois formats, passage depuis la bêta 9 : non rejoués cette fois (contrôle très court) ; leur dernier passage est celui du second contrôle.

## Ce que j'ai touché au troisième contrôle

- Dans le projet : ce rapport seulement (cette section). Les 34 empreintes de `app/` sont identiques au début et à la fin.
- Aucun serveur lancé par moi cette fois. Le serveur du coordinateur (8090) et ses essais n'ont pas été touchés.
