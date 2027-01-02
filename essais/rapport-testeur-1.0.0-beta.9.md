# Rapport du testeur indépendant : version 1.0.0-beta.9

- Contrôle du 31 décembre 2026, de 16 h 34 à 17 h 25 (temps universel). Version contrôlée : 1.0.0-beta.9, non publiée, servie par le coordinateur sur `http://127.0.0.1:8090/app/` (source `app/`). Version de comparaison : la bêta 8 en ligne (`/tmp/beta8/app`), servie par moi sur le port 8097.
- Méthode : vrai navigateur (Chromium sans écran, tactile, 390 x 844, puis 320 x 568, puis texte à 200 %), sans lire le code de l'appli avant d'essayer. Une exception, dite ici : j'ai lu par recherche de texte la constante de version de la base (`VERSION_BASE`, 1 dans les deux versions) avant mes essais de passage.
- Nature des résultats, toujours dite : **série fabriquée** (écrite par moi dans la base du navigateur, puis page rechargée), **photo de synthèse** (série créée par l'appli elle-même à partir d'une photo fabriquée), **tir simulé** (essai sans caméra). Rien ici n'est un résultat de stand. Les calculs sont refaits à part, par mon propre programme (`/tmp/ce9/scripts/lire.py`), puis comparés à ce que l'écran affiche : tracé des courbes, encadré lu séance par séance au clavier, phrases de tendance, records.
- Je teste, je ne corrige pas. Rien n'a été modifié dans `app/` : les 34 empreintes relevées au début sont identiques à la fin (`/tmp/ce9/preuves/0-empreintes-app.txt` et `9-empreintes-app-fin.txt`). Par rapport à la bêta 8, sept fichiers diffèrent : `css/appli.css`, `css/jetons.css`, `js/app.js`, `js/base.js`, `sw.js`, et deux nouveaux, `js/progression.js` et `js/ecran-progression.js`.
- Mes scripts et mes preuves en texte sont hors du projet : `/tmp/ce9/scripts/` et `/tmp/ce9/preuves/`. Rien du dossier privé `replica/` n'est dans ce rapport.

## Verdict

*Verdict du premier passage. Le verdict à jour est à la fin, dans « Second contrôle ».*

**Livrable avec réserve, à mon avis.** La décision ne m'appartient pas.

- Ce qui est acquis : les chiffres sont justes. Moyennes par jour, points par coup, droite de tendance, records, filtres par cible et par arme, découpage des jours (minuit, heure d'été, autre fuseau, autre langue) : aucun écart imputable à l'appli sur une quarantaine de comparaisons complètes de l'écran à mon calcul, hors les deux cas de date tordue ci-dessous. Le stock de munitions suit « Un coup hors du carton ? » dans tous les sens essayés, y compris touchers rapprochés, rechargement pendant l'écriture, deux onglets et changement d'arme. Rien ne déborde aux trois formats. Le reste de l'appli n'a pas bougé (mon lot de 72 contrôles, la suite de l'équipe).
- La réserve (B9-1) : la phrase de tendance affirme un sens (« Ton groupement se resserre », « s'élargit ») dès trois séances et dès que la droite bouge de 5 %, sans regarder si les points sont dispersés. Sur des séances tirées au hasard, sans aucune évolution, elle annonce un sens 12 fois sur 14. C'est exactement le cas que tu m'as demandé de relever : une tendance annoncée sur trop peu de données.
- Le reste est mineur : deux dates tordues mal traitées (date absente, date future), la fenêtre « 1 mois » qui vaut 30 jours, un lot vidé sans le dire, une faute dans un nom lu par le lecteur d'écran.

Confiance : forte sur la justesse des calculs et du stock (recalcul indépendant, cas nombreux) ; forte sur l'absence de recul dans ce que j'ai rejoué ; moyenne sur le lecteur d'écran (noms et rôles lus dans la page, aucun vrai lecteur d'écran) et sur la lisibilité (mesures automatiques et une seule capture regardée) ; nulle sur le téléphone réel, où rien n'a été essayé.

## Bilan chiffré

| Lot (preuve dans `/tmp/ce9/preuves/`) | Contrôles | Réussis | Échecs | Dont erreurs de mes scripts |
|---|---|---|---|---|
| Justesse, bases (`J1`) | 15 | 15 | 0 | 0 |
| Justesse, dates et vues (`J2`) | 31 | 24 | 7 | 2 |
| Justesse, armes, cibles, records, honnêteté (`J3`, `J3b`) | 36 | 30 | 6 | 3 |
| Gestes sur les courbes (`G1`, `G1b`) | 13 | 10 | 3 | 2 |
| « Un coup hors du carton ? » (`H1`, `H2`, `H3`) | 23 | 18 | 4 (et 1 non lancé) | 3 |
| Retour arrière, onglets, stockage, passage (`R1`, `R1b`) | 11 | 8 | 3 | 1 |
| Lisibilité aux trois formats (`L1`) | 9 | 9 | 0 | 0 |
| Axe des dates, date changée par l'appli, attente (`M1`) | 3 | 3 | 0 | 0 |
| Non-régression, 72 contrôles repris de la bêta 8 (`N1`) | 72 | 72 | 0 | 0 |
| **Mes contrôles dans le navigateur** | **213** | **189** | **23 (et 1 non lancé)** | **11** |
| Suite de l'équipe rejouée (84 essais, dont F77 à F84) | 84 | 84 | 0 | |
| Tests du code pur rejoués | 208 | 208 | 0 | |

Les 12 échecs qui ne sont pas des erreurs de mes scripts : B9-1 (1), B9-2 (2), B9-3 (1), B9-4 (4), B9-5 (1), B9-6 (1), B9-7 (1), et l'attente sans annonce quand le stockage est lent (1, identique en bêta 8). Mes 11 erreurs sont listées à la fin.

## Constats, par gravité

Échelle : bloquant (perte de données, fonction principale inutilisable) ; important (l'écran affirme quelque chose de faux ou de non fondé, ou une fonction est fausse) ; mineur. Aucun constat bloquant.

### Important

**B9-1. La phrase de tendance annonce un sens sur du bruit (honnêteté ; séries fabriquées).**

- Pas à pas : page neuve ; cible C50 ; écrire dans la base trois séries de 6 impacts, une par jour, de groupements 53, 50 et 43 mm (`/tmp/ce9/scripts/j3.py`, fonction `tendance`) ; recharger ; onglet Progression.
- Vu : « Ton groupement se resserre : la tendance passe de … à … mm sur ces 3 séances. »
- Mesure (21 jeux en tout, avec ceux de la règle ci-dessous) : 14 jeux de 3 à 8 séances tirés au hasard autour de 50 mm (écart type 6 mm, donc aucune évolution réelle). La phrase dit « se resserre » 8 fois, « s'élargit » 4 fois, « stable » 2 fois. Exemples : [56, 52, 52] « se resserre » ; [51, 60, 56, 58] « s'élargit » ; [60, 51, 51, 56, 48] « se resserre » ; [43, 46, 61, 47, 48, 53, 59, 35] « stable ».
- La règle observée (5 séances parfaitement alignées) : « stable » tant que la droite bouge de moins de 5 % de la moyenne entre la première et la dernière séance ; à 5 % et au-delà, un sens est annoncé, quel que soit le nombre de séances (dès 3) et quelle que soit la dispersion des points autour de la droite.
- Autre exemple, mon premier jeu : groupements de 57, 49, 42, 48, 55 mm (une cuvette) : « Ton groupement se resserre : la tendance passe de 52 à 49 mm sur ces 5 séances. »
- Même famille : la droite sort du possible. Trois séances à 9,0, 10,0 et 10,0 points par coup : « Tes points montent : la tendance passe de 9,2 à 10,2 points par coup » (le maximum est 10).
- Pourquoi c'est important : d'un jour à l'autre, un groupement varie couramment de plus de 5 %. Le tireur lira donc presque toujours « se resserre » ou « s'élargit », et la phrase changera de sens d'une séance à la suivante. Les nombres de la phrase sont justes (voir « Justesse ») ; c'est le verbe qui promet trop.
- Ce qui limite la gravité : la courbe montre les points, la phrase donne ses chiffres et le nombre de séances, et la règle « à partir de 3 séances » est tenue.

### Mineurs

**B9-2. Une série sans date est rangée au 1er janvier 1970 et entre dans la courbe (série fabriquée).** Pas à pas : cinq séances normales en décembre 2026, plus une série dont `debut_le` est absent (valeur nulle) ; Progression. Vu : dans « Séances », un jour « jeudi 1 janvier 1970 » ; dans « Évolution », 6 séances au lieu de 5, l'axe part de 1970, et la phrase devient « la tendance passe de 11 à 54 mm sur ces 6 séances » (calcul sans cette série : de 58 à 50). Les quatre autres dates illisibles essayées (texte quelconque, vide, « 31/12/2026 », date impossible) s'affichent bien « Date inconnue », restent hors des courbes, et la série s'ouvre sans erreur. Le point 4 de la livraison est donc tenu, sauf pour la date absente.

**B9-3. Une série datée dans le futur porte les records et tire la tendance, sans que rien le dise (série fabriquée).** Pas à pas : date du téléphone au 31 décembre 2026 ; trois séances en décembre, une série datée du 10 janvier 2027 et une du 1er février 2028 (cas d'un téléphone dont la date était fausse le jour du tir). Vu : « Tout » montre 5 séances, les deux records sont « le 1 févr. 2028 », la tendance passe « de 70 à 13 mm ». « 1 mois » et « 3 mois » n'en montrent que 3 : les séances futures y sont écartées. Les deux vues ne suivent donc pas la même règle. Par l'appli elle-même, un jour à venir est refusé (« Indique un jour, aujourd'hui au plus tard. ») : le cas ne vient que d'une horloge fausse.

**B9-4. « 1 mois » vaut 30 jours, « 3 mois » vaut 90 jours, et l'écran ne le dit pas (séries fabriquées).** Pas à pas : séances placées à 0, 1, 15, 27 à 33, 59 à 62, 88 à 94, 120, 366 et 400 jours avant la date du téléphone ; essayé au 31 décembre 2026, au 31 mars et au 1er mars 2027. Vu : « 1 mois » garde la séance d'il y a 29 jours et écarte celle d'il y a 30 jours ; « 3 mois » garde 89 jours et écarte 90. Le 31 décembre, une séance du 1er décembre n'est donc pas dans « 1 mois », et une du 1er octobre n'est pas dans « 3 mois ». Les calculs dans la fenêtre sont justes et les records restent « toutes dates confondues », comme annoncé.

**B9-5. Un lot vidé par la correction ne le dit pas (photo de synthèse).** Pas à pas : lot de 7 cartouches lié à l'arme ; série d'après photo de 6 impacts (il reste 1) ; « Un coup hors du carton ? » : 9. Vu : le stock passe à 0, la série note 9 coups et 7 cartouches sorties, la feuille se ferme sans un mot sur les 2 cartouches que le lot n'avait pas. La comptabilité, elle, est juste : en revenant à 6 coups, le stock revient à 1. Même famille : « 9999 » tapé dans le champ est pris pour 999 sans message (le champ ne garde que trois chiffres) et vide le lot ; c'est réversible.

**B9-6. Nom des courbes pour le lecteur d'écran : une faute.** Vu dans la page : « Groupement, en millimètres, 17 séances, du 1 oct. à 30 déc.. Flèches gauche et droite : d'une séance à l'autre. » Deux points de suite, et « à » pour « au ».

**B9-7. Retour arrière : la séance choisie est perdue.** Pas à pas : « 1 mois », une arme choisie, la séance du 9 décembre choisie ; ouvrir une série ; retour arrière. Vu : Progression revient avec « 1 mois » et l'arme, mais la séance choisie est redevenue la dernière. Après un rechargement, tout revient à « Tout » et « Toutes les armes ». Observation plus que défaut.

**B9-8. Après une correction de coups, la phrase de la séance unique et la liste « Séances » ne disent pas les coups tirés.** Pas à pas : série de 6 impacts et 49 points, corrigée à 8 coups ; Progression. Vu : « … 6,1 points par coup » dans Évolution, et dans « Séances » la ligne « 6 impacts · groupement 145 mm · 49 points ». Le calcul est juste (49 pour 8 coups), mais avec ce qui est écrit sur cet écran le tireur trouve 8,2 et non 6,1. Dès qu'il y a deux séances, l'encadré le dit bien (« 1 série, 9 coups pour 5 impacts ») et le résultat de la série aussi (« 9 coups annoncés, 5 impacts retenus. ») : le manque ne touche que la phrase de la séance unique et la liste « Séances ».

## Justesse (séries fabriquées, sauf mention)

Mon calcul à part : une séance par jour à la date du téléphone ; tirs simulés écartés ; groupement du jour = moyenne des groupements des séries d'au moins 3 impacts ; points par coup = points du jour divisés par les coups (coups déclarés, sinon impacts) ; droite des moindres carrés sur les jours, à partir de 3 séances ; records sur les séries d'au moins 5 impacts, la plus ancienne à égalité. Comparé à l'écran : place de chaque point en largeur et en hauteur (lue dans le tracé), encadré lu séance par séance au clavier, nombres des phrases, records.

| Cas | Résultat |
|---|---|
| 5 séances dont une de 3 séries (une de 2 impacts), un tir simulé le lendemain | conforme |
| 0, 1, 2, 3 séances | conforme : « Aucune série pour l'instant. » ; une séance, phrase sans courbe ; deux, courbe et « la tendance se trace à partir de 3 » ; trois, tendance |
| 3 tirs simulés seulement | « Tes tirs simulés ne comptent pas ici… » ; les 3 sont dans « Séances », marqués « Tir simulé » |
| Séries de 1 et 2 impacts, jours sans groupement | conforme : hors du groupement, dans les points par coup |
| 4 séances à zéro point | conforme, « stables, autour de 0,0 point par coup » |
| 5 séances aux valeurs toutes égales | conforme, « stable », tracé plat |
| Groupements de 0, 0,4, 38 et 2 378 mm | conforme, rien ne déborde, graduations 0 à 3 000 |
| 230 séances, 240 séries | conforme (40 premières lectures vérifiées), 240 séries listées, affichage en 1,4 s sur cette machine |
| Paris : séries à 23 h 30 et 0 h 30 | deux jours, conforme |
| Mêmes séries relues en temps universel, à Auckland, à Los Angeles | jours à la date du téléphone, courbe et liste d'accord |
| Passage à l'heure d'été (29 mars 2026) et retour à l'heure d'hiver (25 octobre 2026), Paris | conforme, 4 jours chaque fois, places en largeur au jour près |
| Navigateur en anglais, allemand, arabe, japonais | conforme ; dates et nombres restent en français |
| Deux armes, une arme renommée, une arme supprimée, séries sans arme | choix : « Toutes les armes », chaque arme une fois sous son nom actuel, l'arme supprimée sous son dernier nom, « Sans arme indiquée » ; chaque filtre conforme |
| Quatre cibles dont la carabine 300 m retirée et une cible inconnue du catalogue | choix proposé, la 300 m y est, l'inconnue s'appelle « Cible retirée de l'appli » ; chaque filtre conforme |
| Records : trois séries à égalité, une série de 4 impacts meilleure, un tir simulé meilleur, une série de 5 impacts pour 9 coups | conforme : la plus ancienne gagne, les deux meilleures sont écartées ; toucher le record ouvre la bonne série |
| Vues « 1 mois » et « 3 mois », trois dates du téléphone | calculs conformes dans la fenêtre ; fenêtre : voir B9-4 |
| Date future, date absente | voir B9-3, B9-2 |
| Séries faites par la bêta 8 (deux photos de synthèse dont une à 8 coups annoncés, un tir simulé, un lot), puis bêta 9 au même endroit | conforme : 7,0 points par coup comptés sur les coups annoncés, 3 séries listées, stock inchangé |
| Par l'appli seule : trois photos de synthèse, l'une redatée 6 jours plus tôt | deux séances, une courbe ; mes séries fabriquées se comportent comme celles de l'appli |

Deux précisions : au-dessous de 10 mm l'appli écrit une décimale (« 9,5 mm ») ; en « 1 mois » et « 3 mois » l'axe va jusqu'à « aujourd'hui » et le dernier point est placé à son jour (vérifié avec une dernière séance la veille et douze jours plus tôt).

## Gestes

- Toucher : à l'aplomb de chaque séance sur chacune des deux courbes (14 touchers), l'encadré lit la bonne séance ; entre deux séances, la plus proche en largeur est choisie (8 touchers) ; la séance choisie est marquée sur les deux courbes.
- Glisser : doigt glissé en travers de la courbe, la séance lue suit jusqu'à la dernière et la page ne bouge pas ; doigt glissé vers le haut depuis la courbe, droit ou en biais, la page défile.
- Clavier seul : Tab passe par les trois périodes, le choix de l'arme, les deux courbes, « Voir cette séance », les records, puis les séries ; cadre visible partout ; sur la courbe, Début, Fin, flèches gauche et droite ; pas de bouclage au bout. « Voir cette séance » amène l'écran et le curseur sur le titre du jour.
- Lecteur d'écran, lu dans la page : titres hiérarchisés (Progression, Évolution, les deux mesures, records, Séances) ; périodes avec leur état pressé ; choix nommés « Cible » et « Arme » ; chaque courbe est un groupe nommé (mesure, nombre de séances, dates, mode d'emploi) ; dessins cachés au lecteur ; encadré en zone d'état, qui dit date, groupement, points par coup, séries, impacts. Une faute : B9-6.
- Retour arrière et rechargement : pas d'écran vide ni d'erreur ; voir B9-7.
- Deux onglets : un second onglet ajoute une série et en efface une pendant que Progression est ouverte ; « Voir cette séance » et le record touché ne plantent pas ; au retour, la courbe est à jour.
- Stockage refusé (ouverture de la base refusée, comme en navigation privée stricte) : « Ici, tes séries ne seront pas gardées après la fermeture. Pour les garder, ouvre l'appli dans Safari ou Chrome, hors navigation privée. », sur l'accueil et sur Progression.
- Stockage ralenti de 2,5 s : l'écran précédent reste affiché 2,5 s sans annonce, puis Progression arrive. Identique en bêta 8 : pas un recul.

## « Un coup hors du carton ? » (photos de synthèse)

Lot de 50 cartouches lié à l'arme, série de 6 impacts d'après photo (il reste 44), sauf mention.

| Cas | Résultat |
|---|---|
| 8, 6, 7, 12, 6 coups à la suite | stock 42, 44, 43, 38, 44 ; la série garde le nombre ; la feuille rouvre sur la dernière valeur |
| Moins que les impacts, zéro | refusé : « Cette série compte 6 impacts : indique au moins 6 coups. » |
| Négatif, lettres, vide, « 6,5 », « 1e3 » | refusé : « Indique un nombre de coups, de 1 à 999, en chiffres. » |
| Après correction à 8 | le résultat dit les 8 coups ; Progression compte 49 points pour 8 coups ; Matériel affiche 42 |
| Lot presque vide | voir B9-5 |
| Série sans lot | 9 coups acceptés, rien d'autre ne bouge |
| Tir simulé | pas de bouton |
| Série d'après photo avec 8 coups annoncés à l'analyse | lot à 42, la feuille s'ouvre sur 8 ; corrigé à 7 : lot à 43 |
| Changement d'arme après correction : A (lot A, 9 coups), B (lot B), 7 coups, C (sans lot), 10 coups, retour à A | lots A et B : 41 et 30 ; 50 et 21 ; 50 et 23 ; 50 et 30 ; 50 et 30 ; 40 et 30. Exact à chaque étape |
| Suppression de la série | le stock ne change pas, et la feuille le dit (« Le stock de munitions ne change pas. ») ; identique en bêta 8 |
| Trois touchers rapprochés sur « Enregistrer », écriture ralentie | les coups ne sortent qu'une fois (stock 41 pour 9 coups) |
| Page rechargée 40, 150, 400, 900 ms après « Enregistrer », écritures ralenties | série et lot toujours d'accord, quatre fois sur quatre |
| Deux onglets sur la même série : 9 coups dans l'un, puis 7 dans l'autre (ouvert avant) | stock final 43, d'accord avec la série |
| Série supprimée dans un onglet, coups déclarés dans l'autre | « Cette série n'existe plus. » et « Voir mes séries » ; la série ne revient pas, le lot ne bouge pas |
| Lot effacé de la base après la série (état fabriqué), 9 coups | accepté sans erreur, aucun lot recréé |

## Lisibilité

- Trois formats (390 x 844, 320 x 568, 390 x 844 avec le texte à 200 %), Progression en « Tout » et en « 1 mois » avec une arme au nom long et une valeur de 2 244 mm, puis le résultat d'une série et la feuille « Coups tirés » : la page ne dépasse jamais la largeur de l'écran, aucun élément ne sort, tous les boutons, choix et courbes font au moins 44 points, « Enregistrer » reste atteignable. 9 contrôles réussis sur 9.
- Contraste mesuré : aucun texte sous 4,5 ; trait de la courbe 7,4 ; trait de tendance 7,5 (tirets) ; lignes de grille 1,5 (décor).
- Regardé sur capture (texte à 200 % et 320 points) : rien ne se chevauche ; à 200 %, « 2 déc. » passe sur deux lignes sous l'axe et le nom de la cible est coupé dans le choix. Mon contrôle automatique du chevauchement des graduations reposait sur des noms de classes devinés : je ne m'y fie pas, d'où la capture.
- Textes : tutoiement partout, phrases courtes, pas de mot technique relevé, messages d'erreur qui disent quoi faire. Aucun « NaN », « undefined » ou « null » à l'écran, y compris dans les cas extrêmes.

## Reculs

- Mon lot de non-régression (accueil, cible, essai sans caméra, annuler, terminer, résultat, Progression, Matériel, photo de synthèse, Minuteur, rechargement sans réseau, aucune requête hors de la machine) : 72 réussis sur 72.
- Suite de l'équipe : rejouée en entier depuis ma copie hors projet (`/tmp/ce9/equipe`), contre ton serveur, seule sur la machine : 84 réussis sur 84 en 1 075 s, dont F77 à F84. Tes chiffres sont confirmés.
- Tests du code pur : `npm test` depuis la même copie : 208 réussis sur 208.
- Passage depuis la bêta 8 : mon propre scénario (voir « Justesse ») ; une page de l'appli restée ouverte pendant le passage relit ses 3 séries après une correction faite en bêta 9. La version de la base est restée à 1.

## Non lancé, non vérifié

- Suppression d'un lot par l'écran avant la correction de coups : non lancé. Raison : je n'ai pas réussi à supprimer le lot depuis Matériel avec mon script (le lot était encore là après « Supprimer ce lot ») et je n'ai pas cherché plus loin ; le cas est remplacé par un lot effacé directement dans la base.
- Vrai lecteur d'écran (VoiceOver) : non lancé, il n'y en a pas sur cette machine. Seuls les noms, rôles et zones d'annonce ont été lus dans la page.
- Vraie navigation privée de Safari : non lancé ; le refus du stockage est simulé.
- Téléphone réel, Safari, doigt réel sur la courbe : non lancé.
- Essais de passage de l'équipe (`test_passage.py`, 8 versions) : non lancés par moi ; j'ai fait mon propre passage depuis la bêta 8 seulement. Les versions plus anciennes ne sont pas couvertes par moi.
- `essais/controle_negatif.py` : non lancé (il modifie `app/`).
- Minuteur, carnet de tir, tir en direct avec vidéo injectée : pas de scénario à moi cette fois au-delà de mon lot de 72 contrôles ; couverts par la suite de l'équipe rejouée.
- Durées : aucune mesure de durée n'est à retenir, la machine était partagée.

## Essais terrain à ajouter (sur le téléphone de l'utilisateur)

1. Glisser le doigt sur la courbe, puis faire défiler la page en partant de la courbe, sur le téléphone réel.
2. Lire l'onglet Progression avec le lecteur d'écran du téléphone : la courbe, les flèches, l'encadré.
3. Après quelques vraies séances, relire la phrase de tendance et dire si elle correspond à ce que le tireur pense de ses tirs (B9-1).
4. Déclarer un coup hors du carton sur une vraie série liée à un lot, et vérifier le stock dans Matériel.
5. Ouvrir la bêta 9 sur le téléphone qui a la bêta 8 et de vraies séries : l'onglet Progression doit les montrer toutes.

## Ce que j'ai touché, et mes erreurs

- Créé dans le projet : ce rapport, rien d'autre.
- Programmes lancés par moi et arrêtés par leur numéro : serveur de la bêta 8 (8097), serveur du passage (8098). Le serveur du coordinateur (8090) n'a pas été touché. Les essais de l'équipe ont été rejoués depuis une copie hors projet (`/tmp/ce9/equipe`).
- Mes 11 contrôles en échec par ma faute, dits tels quels : (1) plantage de mon script sur trois langues, rejoué ensuite avec succès ; (2) et (3) mon calcul arrondissait un record à 10 mm et à 8 mm quand l'appli écrit 9,5 et 7,6 mm ; (4) mon filtre « sans arme » était mal écrit, rejoué avec succès ; (5) plantage sur la cible inconnue, rejoué ; (6) je touchais la courbe sous la barre d'onglets, rejoué avec succès ; (7) trois de mes huit attentes « séance la plus proche » étaient fausses, l'appli avait raison ; (8) à (10) lot non supprimé et feuille du choix de l'arme mal pilotée, rejoués autrement ; (11) passage sans vrai rechargement de la page, rejoué avec succès.
- Une de mes valeurs « illisibles » était un nombre (12345), que l'appli lit comme une date de 1970 : ce n'est pas un défaut, je l'ai retirée ; la date absente, elle, en est un (B9-2).

# Second contrôle

- Le 31 décembre 2026, de 17 h 44 à 18 h 03 (temps universel). Même version 1.0.0-beta.9, corrigée depuis mon premier passage : quatre fichiers ont changé, `js/progression.js`, `js/ecran-progression.js`, `js/app.js`, `js/ecran-photo.js` (empreintes `/tmp/ce9/preuves/P2-0-empreintes-app.txt`, identiques à la fin, 34 fichiers). La bêta 8 a été resservie par moi sur 8097 pour deux comparaisons, puis arrêtée.
- Même méthode et mêmes natures de résultat (séries fabriquées, photos de synthèse, tirs simulés). Rien n'est un résultat de stand. Le premier passage ci-dessus n'est pas réécrit ; seule une ligne de renvoi a été ajoutée sous son verdict.
- Preuves : `/tmp/ce9/preuves/P2-*` et les carnets suffixés `-P2`. Scripts nouveaux : `p2_banc.py`, `p2_reste.py` ; les autres sont ceux du premier passage, rejoués.

## Verdict mis à jour

**Livrable, à mon avis, sans réserve de ma part.** La décision ne m'appartient pas.

- Les huit constats sont corrigés, vérifiés avec mes pas à pas d'origine.
- La réserve B9-1 est levée : sur mes 14 jeux du premier passage, un sens n'est plus annoncé qu'une fois (12 fois avant) ; sur 500 jeux tirés au hasard, 21 fois, soit 4 %.
- Je n'ai trouvé aucun recul : mêmes calculs, mêmes gestes, même comptabilité du stock, mon lot de 72 contrôles intact.
- Ce qui reste est à écrire dans les limites connues plutôt qu'à corriger : la règle de tendance est prudente et tait une partie des vraies évolutions (chiffres plus bas).

Confiance : forte sur la justesse des calculs, sur la règle de tendance (1 044 jeux comparés à mon propre calcul) et sur le stock ; moyenne sur le lecteur d'écran et la lisibilité (pas de vrai lecteur d'écran, mesures automatiques) ; nulle sur le téléphone réel.

## Chaque constat, rejoué

| Constat | État | Ce que j'ai vu |
|---|---|---|
| B9-1, phrase de tendance | corrigé | voir la mesure ci-dessous |
| B9-2, date absente | corrigé | 8 dates illisibles essayées (texte, absente, vide, blancs, « null », « undefined », « 31/12/2026 », date impossible) : toutes sous « Date inconnue », aucune en 1970, hors des courbes ; la tendance redevient celle de mon calcul |
| B9-3, date future | corrigé | les deux séries futures sont montrées dans « Tout », « 1 mois » et « 3 mois » (5 séances partout) ; l'axe finit à « 1 févr. » ; note sous les courbes : « 2 séances sont datées d'après aujourd'hui : la date du téléphone était peut-être fausse ce jour-là. » Les records restent portés par la série de 2028, mais c'est maintenant dit |
| B9-4, « 1 mois » et « 3 mois » | corrigé | mois de calendrier, aujourd'hui compris, vérifié à 12 dates du téléphone avec une séance par jour sur 101 jours (24 vues, aucun écart) : 31 décembre (du 30 novembre ; du 30 septembre), 31 mars 2027 (du 28 février), 31 mars 2028 (du 29 février), 29 février 2028, 1er mars, 31 mai 2027 et 2028, 1er janvier, 30 mars, et à Paris à 0 h 30 un 31 décembre, à 23 h 30 un 28 février, la nuit du changement d'heure d'octobre |
| B9-5, lot vidé | corrigé | en haut du résultat : « Le lot « Lot A » n'avait pas assez de cartouches pour ces 9 coups : il est à 0. Corrige son stock dans l'onglet Matériel s'il est faux. » ; après rechargement il reste « 9 coups, mais le lot « Lot A » n'avait plus que 7 cartouches : il est à 0… ». « 9999 » et « 1000 » sont refusés avec « Indique un nombre de coups, de 1 à 999, en chiffres. », dans la feuille « Coups tirés » comme dans le champ des coups de l'analyse d'une photo ; 999 est accepté |
| B9-6, nom lu des courbes | corrigé | « …, 4 séances, du 2 déc au 30 déc. Flèches… » et « …, du 30 nov à aujourd'hui. Flèches… » |
| B9-7, séance choisie | corrigé | vue, arme et séance du 9 décembre gardées après un retour arrière depuis une série, puis après un détour par Matériel ; une série supprimée : la dernière séance est de nouveau choisie, sans erreur |
| B9-8, coups tirés | corrigé | accueil : « 8 coups, 6 impacts · groupement 145 mm · 49 points » ; séance seule : « … 6,1 points par coup, 8 coups pour 6 impacts. » ; ligne de « Séances » : « 8 coups, 6 impacts · … » |

## B9-1 : la mesure

`p2_banc.py` : 1 044 jeux de séances fabriquées, lus dans le navigateur (chaque jeu sous une arme, phrase lue après le choix de l'arme). Pour chaque jeu, je compare le mot affiché à mon propre calcul de la règle annoncée (pente nette au test de Student à 5 % des deux côtés, et droite qui bouge d'au moins 5 % de la moyenne ; sinon « stable » sous 5 % d'écart type, « varie » au-delà).

- Accord avec mon calcul : 1 043 jeux sur 1 044. Le seul désaccord est un jeu de 40 séances à la limite du seuil.
- Cohérence de l'écran, 1 044 fois sur 1 044 : quand un sens est annoncé, la droite en tirets penche et s'appelle « Tendance » ; sinon elle est à plat au niveau moyen et s'appelle « Niveau moyen ». Les nombres des phrases (« de A à B », « autour de X ») sont ceux de mon calcul à 0,6 mm près.
- La phrase de règle est sous les courbes : « Une tendance n'est annoncée que si elle dépasse nettement les écarts d'une séance à l'autre. »
- La droite ne sort plus du possible : « de 8,3 à 10,0 points par coup », « de 33 à 0,0 mm » sur un jeu fait pour cela.

| Jeux sans aucune évolution réelle (autour de 50 mm, écart type 6 mm) | Jeux | Un sens est annoncé |
|---|---|---|
| Mes 14 jeux du premier passage | 14 | 1 (c'était 12) : [44, 52, 60], trois séances exactement alignées |
| 3 à 8 séances au hasard | 300 | 12, soit 4 % |
| 3, 4, 5, 6, 8, 10, 15, 20, 30, 40 séances, 20 jeux chaque fois | 200 | 9, soit 4,5 % (1, 0, 2, 1, 0, 0, 1, 0, 2, 2) |

| Jeux avec une vraie évolution | Jeux | Le sens est annoncé |
|---|---|---|
| 80 vers 60 mm en 8 séances, écart type 6 mm | 100 | 75 |
| 80 vers 60 mm en 8 séances, écart type 10 mm | 60 | 21 |
| 60 vers 50 mm en 6 séances, écart type 5 mm | 60 | 17 |
| 55 vers 45 mm en 5 séances, écart type 4 mm | 60 | 18 |
| 55 vers 45 mm en 4 séances, puis en 3 | 40 et 40 | 7 et 7 |
| 50 vers 45 mm en 10 séances, écart type 3 mm | 60 | 20 |
| 50 vers 45 mm en 20 séances, puis en 40, écart type 5 mm | 40 et 30 | 11 et 12 |
| 40 vers 50 mm (qui s'élargit) en 8 séances, écart type 4 mm | 40 | 20 |

Jamais un sens contraire à la vraie évolution n'a été annoncé dans ces 530 jeux.

Mon avis sur la prudence de la règle :

- Je ne retrouve pas ton chiffre de 296 sur 300 pour « 80 vers 60 mm en 8 séances » : avec mes écarts d'une séance à l'autre (6 mm, soit 8 à 10 %), j'obtiens 75 sur 100, et 21 sur 60 avec 10 mm. Ton chiffre suppose sans doute des séances plus régulières que les miennes. À préciser dans ta preuve de test.
- La règle est prudente, et c'est le bon côté pour se tromper : quand elle se tait, l'écran dit « varie d'une séance à l'autre… : pas de tendance nette », ce qui est vrai, et la courbe reste là. Avec peu de séances ou des séances irrégulières, une vraie évolution de 15 à 25 % n'est annoncée qu'une fois sur trois ou sur deux.
- Je ne la juge pas trop prudente pour être livrée. Je recommande de l'écrire dans les limites connues, avec ces chiffres, et de la remettre à l'essai terrain n° 3 : c'est le tireur qui dira si la phrase suit ce qu'il voit.

## Ce que les corrections auraient pu casser

| Zone | Ce qui a été rejoué | Résultat |
|---|---|---|
| Calculs de base (0 à 3 séances, même jour, 1 ou 2 impacts, tout à zéro, tout égal, extrêmes, 230 séances) | `j1.py` avec mon calcul mis à la nouvelle règle | 15 réussis sur 15 ; valeurs toutes égales : « stable », droite à plat ; tout à zéro : « stables, autour de 0,0 » |
| Dates, fuseaux, heure d'été, futur, vues | `j2.py` | 28 réussis sur 31 ; les 3 échecs sont de mon fait (un plantage connu de mon script, un arrondi de record, un mot attendu dans la note du futur qui n'est pas celui de l'écran) |
| Armes, cibles, dates illisibles | `j3b.py` | 14 sur 15 ; l'échec est mon arrondi de record (l'appli écrit « 7,6 mm ») |
| Langues du navigateur, records | `j3c.py` | 9 sur 9 |
| Tendances sur 3 à 40 séances | `p2_banc.py` | voir plus haut |
| Fins de mois, 29 février | `p2_reste.py` | 24 vues, aucun écart |
| Toucher et glisser sur les courbes | `g1b.py`, places lues dans le tracé | 6 sur 6 : 14 touchers à l'aplomb, 14 entre deux séances, glissé en travers, défilement de la page |
| Clavier, noms pour le lecteur d'écran | `g1.py` | clavier et noms réussis ; les 2 échecs du lot sont mes anciens calculs de place, périmés depuis que l'axe de « 1 mois » part du début de la fenêtre, remplacés par `g1b.py` |
| Retour arrière, rechargement, deux onglets, stockage refusé | `r1.py` | 7 sur 9 ; restent mon scénario de passage mal écrit (rejoué par `r1b.py`, 2 sur 2) et l'attente sans annonce quand le stockage est lent, identique en bêta 8 |
| Liste des séries sur l'accueil | `p2_reste.py`, lot de 72 contrôles | la dernière série s'affiche, avec « 8 coups, 6 impacts » quand il y a lieu |
| Analyse d'une photo avec coups annoncés | `h1.py` (8 annoncés à l'analyse, feuille ouverte sur 8, corrigé à 7), `p2_reste.py` (champ des coups : 9999, 1000, lettres, 0, vide, 5, 8) | stock 42 puis 43 ; valeurs hors limites refusées avec un message, les messages d'écart inchangés pour 5 et 8 ; avec une valeur refusée dans le champ, « Valider » garde la série sans coups annoncés |
| « Un coup hors du carton ? » | `h1.py`, `h3.py` | hausses, baisses, refus, lot presque vide (maintenant annoncé), sans lot, tir simulé, changement d'arme à six étapes : conformes ; les échecs restants sont mes scripts de suppression de lot, comme au premier passage |
| Lisibilité aux trois formats | `l1.py` | 9 sur 9 |
| Axe des dates, date changée par l'appli, attente | `m1.py` | 3 sur 3 |
| Non-régression | mon lot de 72 contrôles | 72 sur 72 |

## Bilan chiffré du second contrôle

- Mes contrôles dans le navigateur : 224, dont 210 réussis, 13 échecs, 1 non lancé.
- Sur les 13 échecs, 12 sont de mon fait : plantage connu sur les langues, trois arrondis de record (l'appli écrit une décimale sous 10 mm), un mot attendu dans la note du futur, un contrôle qui lisait le message du champ des coups au mauvais endroit (vérifié ensuite à la main : le message y est), deux anciens calculs de place sur la courbe, trois scripts de suppression de lot ou de choix d'arme déjà fautifs au premier passage, mon ancien scénario de passage. Le treizième est l'attente sans annonce quand le stockage est lent, identique en bêta 8.
- Aucun de ces échecs ne tient à une correction.

## Restes mineurs, pour le plan d'action

1. Quand une séance est datée dans le futur, l'axe et le nom de la courbe donnent des dates sans année (« du 5 déc au 1 févr. ») alors que l'écart est de plus d'un an.
2. Juste après la correction qui vide un lot, deux phrases presque pareilles sont à l'écran en même temps ; une seule reste après rechargement.
3. Dans le nom lu de la courbe, l'abréviation du premier mois a perdu son point (« du 2 déc au 30 déc. »).
4. L'attente sans annonce quand le stockage est lent (inchangé depuis la bêta 8).

## Non lancé au second contrôle

- La suite de l'équipe (85 essais) et `npm test` : non lancés, à ta demande ; tu les rejoues après moi. Je n'ai donc pas vérifié F85.
- Tes 59 défauts remis exprès : non vérifiés (`controle_negatif.py` modifie `app/`).
- Suppression d'un lot par l'écran, vrai lecteur d'écran, vraie navigation privée, téléphone réel, passages depuis les versions antérieures à la bêta 8 : comme au premier passage.

## Ce que j'ai touché au second contrôle

- Dans le projet : ce rapport seulement (cette partie, et une ligne de renvoi sous le premier verdict). Les 34 empreintes de `app/` sont identiques au début et à la fin de ce contrôle.
- Mes serveurs (8097 pour la bêta 8, 8098 pour le passage) sont arrêtés par leur numéro. Le serveur du coordinateur (8090) n'a pas été touché.
- Une erreur de ma part à dire : mon premier lancement de la mesure en nombre a planté à l'écriture du résultat ; je l'ai relancée en entier, les chiffres ci-dessus viennent du second lancement.

# Troisième contrôle

- Le 31 décembre 2026, de 18 h 13 à 18 h 20 (temps universel). Même version 1.0.0-beta.9 ; deux fichiers ont changé depuis mon second contrôle, `js/ecran-progression.js` et `js/app.js` (empreintes `/tmp/ce9/preuves/P3-0-empreintes-app.txt`, identiques à la fin, 34 fichiers).
- Même méthode : séries fabriquées et photos de synthèse, date du téléphone changée par mes soins ; rien n'est un résultat de stand. Les deux premiers passages ci-dessus ne sont pas réécrits. Preuves : `/tmp/ce9/preuves/P3-*` et les carnets suffixés `-P3`. Script nouveau : `/tmp/ce9/scripts/p3.py`.

## Verdict mis à jour

**Livrable, à mon avis, sans réserve de ma part.** La décision ne m'appartient pas.

- Les quatre points sont vérifiés. Je n'ai trouvé aucun recul.
- Confiance : forte sur ces quatre points et sur les calculs rejoués ; moyenne sur le lecteur d'écran et la lisibilité (pas de vrai lecteur d'écran) ; nulle sur le téléphone réel.

## Les quatre points

| Point | État | Ce que j'ai vu |
|---|---|---|
| 1. Année quand le tracé change d'année | vérifié | Téléphone au 2 janvier 2027, séances des 22 novembre, 10 décembre, 1er janvier : sous l'axe « 22 nov. 2026 » et « 1er janv. 2027 » ; nom lu « …, 3 séances, du 22 nov. 2026 au 1er janv. 2027. Flèches… » ; en « 1 mois », « 2 déc. 2026 » et « aujourd'hui ». Tracé dans une seule année (2 au 30 décembre 2026) : « 2 déc. » et « 30 déc. », sans année. Séance datée dans le futur : « 5 déc. 2026 » et « 1er févr. 2028 ». Téléphone au 29 février 2028, séances des 1er, 15 et 29 février : « 1er févr. » et « 29 févr. », sans année ; « 1 mois » part du « 29 janv. » |
| 2. « 1er » pour le premier du mois | vérifié | Sept séances (1er octobre, 31 octobre, 1er novembre, 1er, 11, 21, 31 décembre) : lectures « 1er oct. 2026 », « 31 oct. 2026 », « 1er nov. 2026 », « 1er déc. 2026 », « 11 déc. 2026 », « 21 déc. 2026 », « 31 déc. 2026 » ; titres des jours « mardi 1er décembre 2026 », « dimanche 1er novembre 2026 », « jeudi 1er octobre 2026 », et « vendredi 11 », « lundi 21 », « jeudi 31 » sans « er » ; sous l'axe « 1er oct. » ; record tombé un 1er : « le 1er déc. 2026 » |
| 3. Nom lu d'une courbe | vérifié | « …, du 2 déc. au 30 déc. Flèches gauche et droite… », « …, du 30 nov. à aujourd'hui. Flèches… », « …, du 1er févr. au 29 févr. Flèches… » : le point de l'abréviation est là, un seul point à la fin |
| 4. Lot vidé par la correction | vérifié | Une seule annonce en haut du résultat : « Lot « Lot A » vide : il lui manquait 2 cartouches pour ces 9 coups. » (lot de 7), « … 1 cartouche pour ces 8 coups. » (lot de 7), « … 2 cartouches pour ces 13 coups. » (lot de 11), « … 1 cartouche pour ces 7 coups. » (lot de 6) : nombre juste, accord juste. Après rechargement, le détail reste plus bas (« 9 coups, mais le lot « Lot A » n'avait plus que 7 cartouches : il est à 0… »). Lot suffisant (50 cartouches, 9 coups) : aucune annonce. Retour à 6 coups : l'annonce part et le stock est rendu |

## Ce que « 1er » aurait pu casser

- Aucun « 11er », « 21er », « 31er », « 1er série », « 1er impact » dans les écrans lus ; « 1 série », « 1 impact », « 1 cartouche » restent écrits ainsi. Série unique d'un seul impact le 1er décembre : « mardi 1er décembre 2026 / 1 série · 1 impact », « Une séance pour l'instant, le 1er déc. 2026 : 10,0 points par coup. »
- Calculs rejoués avec mon calcul mis à « 1er » : bases 15 sur 15 (dont des séances un 1er du mois) ; dates, fuseaux, vues 28 sur 31 (les trois mêmes échecs de mon fait qu'au second contrôle) ; langues du navigateur et records 9 sur 9.
- Mon lot de non-régression : 72 sur 72.

## Deux observations, sans gravité

1. La ligne d'une série et l'en-tête de son résultat écrivent encore « 1 déc., 10:00 », juste sous le titre « mardi 1er décembre 2026 ». Les quatre endroits que tu annonçais sont corrigés ; ceux-là n'en faisaient pas partie.
2. Téléphone daté de juin 2027, séances de décembre 2026 : en « Tout », l'axe dit « 2 déc. » et « 30 déc. » sans année, puisque le tracé tient dans une seule année ; l'encadré, lui, donne l'année. « 1 mois » et « 3 mois » disent : « Aucune séance depuis un mois. Touche « Tout » pour voir les plus anciennes. »

## Bilan chiffré du troisième contrôle

- 140 contrôles dans le navigateur : 136 réussis, 4 échecs, 0 non lancé.
- Les 4 échecs sont de mon fait : mes nombres attendus étaient faux dans mon premier contrôle du lot vidé (j'attendais 3 cartouches manquantes pour un lot de 7 et 9 coups ; il en manque 2, l'appli a raison), refait ensuite avec les bons nombres ; et les trois échecs connus de mon lot des dates (plantage sur les langues, arrondi d'un record, mot attendu dans la note du futur).

## Non lancé au troisième contrôle

- Les 86 essais de l'équipe, les passages, `npm test`, les défauts remis exprès : non lancés, tu les rejoues après moi.
- Gestes sur les courbes, lisibilité aux trois formats, « Un coup hors du carton ? » hors lot vidé : non rejoués cette fois (contrôle court).
- Vrai lecteur d'écran, vraie navigation privée, téléphone réel : comme avant.
- Le reste n° 4 du second contrôle (attente sans annonce quand le stockage est lent) n'a pas été traité, comme annoncé : inchangé depuis la bêta 8.

## Ce que j'ai touché au troisième contrôle

- Dans le projet : ce rapport seulement (cette partie). Les 34 empreintes de `app/` sont identiques au début et à la fin.
- Aucun serveur lancé par moi cette fois. Le serveur du coordinateur (8090) n'a pas été touché.

# Quatrième contrôle

- Le 31 décembre 2026, de 18 h 24 à 18 h 30 (temps universel). Même version 1.0.0-beta.9 ; deux fichiers ont changé depuis mon troisième contrôle, `js/app.js` et `js/ecran-progression.js` (empreintes `/tmp/ce9/preuves/P4-0-empreintes-app.txt`, identiques à la fin, 34 fichiers).
- Même méthode : séries fabriquées, photo de synthèse, tir simulé, date du téléphone changée par mes soins ; rien n'est un résultat de stand. Les passages précédents ne sont pas réécrits. Preuves : `/tmp/ce9/preuves/P4-dates-des-series.json` et les carnets suffixés `-P4`. Script : `/tmp/ce9/scripts/p4.py`.

## Verdict mis à jour

**Livrable, à mon avis, sans réserve de ma part.** La décision ne m'appartient pas.

- Les deux points sont vérifiés ; aucun recul trouvé dans les autres endroits qui écrivent la date d'une série.
- Confiance : forte sur ces deux points et sur ce que j'ai rejoué ; moyenne sur le lecteur d'écran et la lisibilité (pas de vrai lecteur d'écran) ; nulle sur le téléphone réel.

## Les deux points

| Point | État | Ce que j'ai vu |
|---|---|---|
| 1. « 1er » dans la ligne d'une série et l'en-tête du résultat | vérifié | Séries des 1er novembre, 1er, 11, 21 et 31 décembre 2026 : lignes de « Séances » et en-têtes des résultats « 31 déc., 10:00 », « 21 déc., 10:00 », « 11 déc., 10:00 », « 1er déc., 10:00 », « 1er nov., 10:00 ». Accueil, « Dernière série » : « 1er déc., 10:00 » |
| 2. Année dès que le tracé sort de l'année en cours du téléphone | vérifié | Téléphone en juin 2027, séances de décembre 2026 : « 2 déc. 2026 » et « 30 déc. 2026 » sous l'axe, nom lu « …, du 2 déc. 2026 au 30 déc. 2026. Flèches… ». Téléphone au 31 décembre 2026, mêmes séances : « 2 déc. » et « 30 déc. », sans année. À cheval (22 novembre 2026 au 1er janvier 2027) : années écrites. Téléphone au 15 mars 2027, séances de janvier à mars 2027 : « 1er janv. » et « 14 mars » sans année en « Tout » ; en « 3 mois », la fenêtre part de « 15 déc. 2026 », année écrite. Téléphone au 10 janvier 2027 : « Tout » sans année, « 1 mois » depuis « 10 déc. 2026 », « 3 mois » depuis « 10 oct. 2026 ». Séances de 2028 sur un téléphone en 2026 : « 1er févr. 2028 » et « 20 févr. 2028 » |

## Les autres endroits qui écrivent la date d'une série

Téléphone mis au 1er janvier 2027, 9 h 05 :

- résultat d'un tir simulé : « 1er janv., 09:05 · … » ;
- résultat d'une série d'après photo : « 1er janv., 09:05 · … » ;
- date corrigée à la main avec « Ce tir date d'un autre jour ? » : « 11 déc. 2026 · … », puis « 1er nov. 2026 · … » ;
- accueil : « Dernière série / 1er janv., 09:05 » ;
- « Séances » : « vendredi 1er janvier 2027 / 1 série · 3 impacts / 1er janv., 09:05 » ;
- carnet de tir dans Matériel, séance ajoutée au 1er décembre : « Dernière pratique : 1er décembre 2026. » ;
- « Date inconnue » : écrit ainsi dans la liste et sur le résultat, sans erreur.

Aucun « 11er », « 21er », « 31er », « 1er série » ni « 1er impact » dans les écrans lus.

## Reculs

- Mon lot de non-régression : 72 sur 72.
- Calculs de base (0 à 3 séances, même jour, tout à zéro, tout égal, extrêmes, 230 séances) : 15 sur 15.

## Bilan chiffré du quatrième contrôle

- 93 contrôles dans le navigateur : 93 réussis, 0 échec, 0 non lancé.
- Une erreur de ma part à dire : au premier lancement de `p4.py`, le contrôle de l'année a planté (mon script ne chargeait pas une de ses fonctions) ; corrigé, relancé en entier, les résultats ci-dessus viennent du second lancement.

## Non lancé au quatrième contrôle

- Les 86 essais de l'équipe, les passages, `npm test`, les défauts remis exprès : non lancés, tu les rejoues après moi.
- Gestes sur les courbes, lisibilité aux trois formats, « Un coup hors du carton ? », dates et fuseaux, langues du navigateur : non rejoués cette fois (contrôle très court) ; leur dernier passage est celui du second ou du troisième contrôle.
- Vrai lecteur d'écran, vraie navigation privée, téléphone réel : comme avant.

## Ce que j'ai touché au quatrième contrôle

- Dans le projet : ce rapport seulement (cette partie). Les 34 empreintes de `app/` sont identiques au début et à la fin.
- Aucun serveur lancé par moi. Le serveur du coordinateur (8090) n'a pas été touché.
