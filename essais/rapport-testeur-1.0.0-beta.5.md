# Contre-essai indépendant : Mouche 1.0 bêta 5 (1.0.0-beta.5)

Testeur indépendant, 28 décembre 2026, de 2 h 24 à 3 h 15 (temps universel). Je n'ai pas vu ce code s'écrire. Je vérifie, je ne corrige rien.

**Rien n'a été vu sur un vrai téléphone.** Tout vient d'un navigateur de bureau piloté (Chromium sans écran, format téléphone 390 × 844 ou 320 × 568, tactile), horloge pilotée pour le minuteur. Aucun son n'a été entendu : je sais seulement que l'appli l'a demandé à l'audio du navigateur, à quelle heure et avec quelle forme.

## 1. Bilan

| | Nombre |
|---|---|
| Contrôles faits | 295 |
| Réussis | 244 |
| Échecs (défauts de l'appli) | 14, regroupés en 8 défauts (I1, M1 à M7) ; M8 à M13 viennent des constats |
| Constats (ni réussi ni échec : à juger) | 28 |
| Contrôles dont l'attendu était faux (8 de mon fait, refaits et réussis au lot G ; 1 date codée en dur dans un script rejoué) | 9 |
| Non lancés | 0 dans les scripts ; ce que je n'ai pas pu faire est au chapitre 6 |

- Défauts : **0 bloquant, 1 important, 13 mineurs** (chapitre 3).
- Mon avis : rien n'empêche la mise en ligne du côté de ce que j'ai pu contrôler. Le défaut important (I1) gêne le cœur du match et mérite d'être corrigé avant ou juste après. Confiance : forte sur les temps, le score, la reprise, le passage depuis la bêta 4 (mesurés) ; faible sur tout ce qui touche au son réel et à l'écran qui reste allumé (non vérifiable ici).

## 2. Version testée

- `app/` : 32 fichiers, empreintes SHA-256 dans `essais/contre-essai-1.0.0-beta.5/empreintes_app.txt`. Relevées au début, identiques à la fin : l'appli n'a pas changé pendant mon passage.
- Le serveur de l'équipe (port 8090, processus 8772) sert exactement ces 32 fichiers (comparés un par un). Je m'en suis servi sans y toucher.
- `package.json` : 1.0.0-beta.5 ; `app/sw.js` : `mouche-1.0.0-beta.5`.
- Tout est dans `essais/contre-essai-1.0.0-beta.5/` : un script `lot_*.py`, sa sortie `lot_*_sortie.txt`, ses résultats `lot_*_resultats.json`, les captures.

## 3. Défauts

### Important

**I1. Un toucher double sur « Série suivante » met le chargement en pause.**
- Reproduire : épreuve 821 ou 830, arriver sur un « stop », valider les gongs, toucher « Série suivante » deux fois de suite au même endroit (essayé collé et à 150 ms d'écart : même effet).
- Vu : l'écran passe à « CHARGEZ » puis aussitôt à « PAUSE », fond sombre, 59,9 s figées. Le bouton « Pause » prend la place exacte de « Série suivante » (hauteur 505 à 561 points pour l'un, 492 à 548 pour l'autre). Le tireur qui a posé le téléphone attend un « attention » qui ne vient pas.
- Même cause, effet moindre : un toucher double sur « Démarrer l'épreuve » ou sur « Valider » arme « Confirmer l'arrêt » (le second toucher tombe sur « Arrêter »). Cette demande reste armée sans limite de temps : je l'ai retrouvée armée 6 min 40 plus tard, deux étapes plus loin. Un toucher de plus au même endroit arrête le match.
- Où regarder : `app/js/ecran-minuteur.js`, `peindreActions` et `surAction` (les boutons changent sous le doigt, aucun délai de garde après un changement d'étape ; `C.arret` n'expire pas).
- Preuve : `lot_e_sortie.txt`, `lot_g_sortie.txt`, `lot_b_sortie.txt`.

### Mineurs

**M1. Page rechargée sur un « stop » avant d'avoir validé les gongs : la série est à rejouer.**
- Reproduire : 830, aller au « stop » de la vitesse 20 s série 1, ne rien valider, recharger la page, toucher « Reprendre à la série suivante ».
- Vu : reprise au chargement de cette même série (étape 8), 15 coups au lieu de 20. Pour saisir les gongs déjà tombés il faut laisser passer 7 s d'« attention » et 20 s de « tirez ». La bannière dit « série suivante », ce n'est pas le cas ici.
- Même famille : avant le premier « Série suivante » rien n'est gardé. Page rechargée pendant ou après les essais du 830 : aucune bannière, tout recommence, et les 3 minutes d'essais ne se passent pas.
- Où regarder : `noterBrouillon` n'est appelé qu'à la validation, à la correction, à « Série suivante » et à l'arrêt, jamais à l'entrée d'un « stop ».

**M2. Un nom long d'un seul mot élargit la page.**
- Reproduire : nouveau programme, nom de 40 « W » sans espace, étape nommée 40 « M », enregistrer.
- Vu, écran de 390 : après l'enregistrement la page fait 722 points de large (l'annonce « Programme … enregistré » ne se coupe pas) ; sur la fiche du programme le titre et la liste des étapes sont tronqués (850 points de contenu pour 390) ; en plein écran la page fait 622 points (ligne du haut `#min-ou`, et l'annonce cachée `#min-annonce`, 710 points). Même chose à 320. Après rechargement la liste, elle, tient.
- Preuve : `lot_c_sortie.txt`, `C_nom_long_*.png`.

**M3. Deux programmes du même nom malgré la règle.**
- Toucher double collé sur « Copier en programme libre » : deux programmes « 830, à ma façon ». À 150 ms d'écart : un seul. Deux onglets : « Depuis B » et « depuis b » acceptés.

**M4. Deux onglets : le même match gardé deux fois.**
- Un match en cours dans un onglet est proposé à la reprise dans un second ; fini et gardé dans les deux, « Mes matchs » en compte deux, même heure de début. Avec un lot lié, les cartouches sortiraient deux fois (non essayé).

**M5. Très gros texte (200 %) : le temps dépasse l'écran.**
- « 5:00 » mesure 440 points : la page passe à 440 de large sur un écran de 320, 441 sur 390. À la taille normale tout tient, « 60:00 » compris (274 points).

**M6. Écran de 320 : les gongs du 821 font 40 points de large** (30 à 200 %), sous les 44 habituels. À 390 : 44.

**M7. Clavier et lecteur d'écran : le focus se perd après chaque geste en plein écran.**
- Après « Passer cette attente », « Série suivante », « Valider », le focus retombe sur la page (6 gestes sur 6). Les boutons sont refaits à chaque étape.
- Le repère de focus des boutons blancs est bleu sur le rouge : contraste calculé 1,1 (1,4 sur le vert). Celui d'« Arrêter » est blanc, bien visible.
- Le temps restant est caché au lecteur d'écran et jamais annoncé ; l'annonce dit « STOP. Tir interdit. » sans la série.

**M8. Téléphone resté fermé longtemps pendant la préparation : des coups comptés que personne n'a tirés.**
- Une heure d'un coup pendant la préparation du 830 : l'appli est au « stop » des essais, 5 coups comptés. « Arrêter » mène au résultat d'un match de 5 coups ; gardé avec un lot, 5 cartouches sortiraient (non essayé avec un lot).

**M9. Confirmations inégales.** « Abandonner ce match » (séries déjà notées) et « Supprimer » un son importé : un seul toucher. Match, programme, arme : deux touchers.

**M10. « 1h30 » est accepté et compris 1 min 30 s**, sans message. (« 1.30 », « 1,30 », « 1m30 » aussi : 90 s.)

**M11. Sans stockage, le Minuteur ne prévient pas.** L'avertissement n'est que sur l'accueil du tir, une fois la cible choisie. Ni le premier écran (choix de la cible), ni Minuteur, ni Matériel ne le disent ; programmes, matchs et sons importés disparaissent au rechargement.

**M12. Carabine 10 m : la mouche du catalogue ne correspond pas à la page lue.** La page 20 définit la mouche par le point blanc entièrement enlevé ; le catalogue porte 0,5 mm, soit la zone 10 : tout 10 compte alors comme mouche. Les trois autres cibles sont conformes (zones, mouche, visuel). Défaut ancien, mais la mention « zones, mouche et visuel identiques » est nouvelle.

**M13. Les gongs d'une série ne se corrigent plus** une fois la série suivante lancée, ni dans « Mes matchs » (seule la précision s'y corrige).

## 4. Détail par lot

| Lot | Sujet | Contrôles | Réussis | Échecs | Constats | Attendu faux |
|---|---|---|---|---|---|---|
| A | Trois épreuves déroulées en entier | 33 | 30 | 0 | 3 | 0 |
| B | Match sur gongs | 48 | 42 | 1 | 4 | 1 |
| C | Programmes libres | 30 | 26 | 2 | 2 | 0 |
| D | Sons | 25 | 24 | 0 | 1 | 0 |
| E | Robustesse | 37 | 25 | 4 | 5 | 3 |
| F | Affichage, clavier, lecteur d'écran, contrastes | 45 | 33 | 7 | 1 | 4 |
| G | Compléments et contrôles refaits | 13 | 10 | 0 | 3 | 0 |
| H, I | Correctifs, tir simulé, passage, hors ligne | 24 | 22 | 0 | 2 | 0 |
| I | 80 photos, bêta 4 contre bêta 5 | 2 | 2 | 0 | 0 | 0 |
| rejoué | « Trou voisin » (script de la bêta 4) | 8 | 4 | 0 | 4 | 0 |
| rejoué | Caméra, film injecté (script de la bêta 4) | 15 | 14 | 0 | 0 | 1 |
| J | Dossier | 15 | 12 | 0 | 3 | 0 |
| | **Total** | **295** | **244** | **14** | **28** | **9** |

Trois des 28 constats sont en fait des contrôles conformes que mes scripts ont notés « constat » (bornes du délai au hasard au lot C, tir simulé et date refusée aux lots H et I) : je ne les ai pas reclassés.

**A. Épreuves (`lot_a_durees.py`).** Durées mesurées par mon propre relevé posé dans la page (mot, couleur de fond, heure), comparées à ma lecture des captures du règlement (pages 57, 62, 50), pas au fichier de l'appli.

| Épreuve | Étapes | Durées justes | Écart le plus grand | Vert seulement sur « TIREZ » | Son à chaque étape | Score vérifié |
|---|---|---|---|---|---|---|
| 830 | 23 | 17 sur 17 | 92 ms | oui | oui, 28 bips | 45 sur gongs + 87 = 132 sur 200, 35 coups |
| 832 | 23 | 17 sur 17 | 89 ms | oui | oui, 28 bips | 132 sur 200, 35 coups |
| 821 | 21 | 16 sur 16 | 90 ms | oui | oui, 25 bips | 150 sur 400, 50 coups, pas de précision |

- Lu sur le règlement et retrouvé à l'écran : préparation 5 min, chargement 1 min, « attention » 7 s ; 830 et 832 : 3 min, 7 min, 2 × 20 s, 2 × 10 s ; 821 : 30 s, 2 × 30 s, 2 × 20 s ; 5 points par gong (830, 832), 10 (821).
- L'écart vient du pas d'affichage de 100 ms après un toucher. Aucune dérive : les étapes enchaînées seules tombent à l'heure.
- « Stop » attend : 2 minutes sans toucher, rien ne bouge (17 stops).
- Constat : la préparation démarre sans son.

**B. Match (`lot_b_match.py`).** Réussis : pause (temps figé, pas de second son), « Passer » sur préparation et chargement seulement, arrêt en deux touchers, arrêt avant et après des séries, rechargement pendant chargement, « attention », « tirez », « stop » validé, résultat (coups jamais comptés deux fois), « Ne pas garder », précision vide, 0, 100, « 50 » avec espaces, 101 et neuf saisies fausses refusées, suppression, cartouches (sans arme, arme sans lot, lot de 100, lot de 15 pour 35 coups, lot supprimé en cours), carnet. Échec : M1.

**C. Programmes (`lot_c_programmes.py`).** Réussis : exemple prêt, déroulement de 305 s mesuré (11 durées), durées 0, 3601, « 1:60 », 60:01 refusées et 1, 3600, « 1:30 », 60:00 acceptées, tours 0 et 51 refusés, 1 et 50 acceptés, délais, hasard (8 départs de 2,5 à 5,5 s, temps jamais écrit, vert à l'heure tirée), 40 caractères, balises affichées comme du texte, émojis, doublon refusé, 30 étapes, une étape, monter, modifier, supprimer, épreuve recopiée (22 étapes). Échecs : M2.

**D. Sons (`lot_d_sons.py`).** Tout réussi : 7 choix, écoute, 2 Mo juste accepté, 2 Mo + 2 octets refusé, 10 s jouées 8 s, texte, faux MP3 et fichier vide refusés, 12 imports, 13e refusé, noms piégés, son supprimé pendant qu'il sert (pas de panne), bip court à la place ensuite, commandement qui reprend son bip.

**E. Robustesse (`lot_e_robustesse.py`).** Réussis : touchers doubles sur « Démarrer », « Valider », « Voir le résultat », « Garder ce match » (1 seul match), « Enregistrer » (1 seul programme) ; bouton retour et changement d'adresse en plein match (minuteur muet, match repris, coups justes) ; onglet caché 70 s (retour sur « TIREZ » à 27 s, pas de son en retard) ; une heure pendant un « stop » ou une pause ; sans stockage, tout marche le temps de la visite. Échecs : I1, M3, M4.

**F. Affichage (`lot_f_affichage.py`).** Réussis : aucune largeur dépassée à 320 × 568 en taille normale, boutons atteignables, feuilles tenues à 200 % ; clavier : feuille, Échap, Tab, gongs à l'Espace ; rôles et noms ; plus faible contraste de texte mesuré : 5,4 sur le vert, 6,6 sur le rouge, 7,4 en pause (seuil 4,5). Échecs : M5, M6, M7.

**H, I. Correctifs et non-régression (`lot_i_passage.py`, `lot_i_photos_ab.py`, scripts rejoués).**
- Constat D90 de la bêta 4 : 36 cas rejoués, la tache sans rond n'est plus désignée quand le voisin est séparé (0 cas, 5 en bêta 4). Témoin 36 sur 36.
- Boutons moins et plus : justes, bornés de 1 à 999. Date d'un tir sur photo : demain et vide refusés, 15 novembre gardé, suivi dans la progression et le carnet. « Dimensions à confirmer » : disparue.
- 80 photos de synthèse : la bêta 5 décide et propose exactement comme la bêta 4 (70 acceptées, 10 refusées, 0 différence).
- Tir simulé : 6 coups dont 1 défait, 5 impacts, groupement et score égaux à mon recalcul, série retrouvée.
- Caméra, film injecté : cible trouvée, 3 impacts à 1 mm près, résultat égal à mon recalcul, 14 sur 15 (le 15e attendait la date d'hier).
- Passage : bêta 4 utilisée (lot, arme, séance, série), bêta 5 servie à la même adresse : reçue à la deuxième ouverture, base restée en version 1, données identiques ligne pour ligne ; la page restée sur la bêta 4 tire et garde encore une série.
- Hors ligne : 32 entrées gardées, aucune en trop, aucune manquante ; l'appli s'ouvre, une épreuve démarre, le son importé est joué. Aucune requête vers l'extérieur dans aucun lot.

**J. Dossier.**
- `npm test`, lancé par moi : 152 sur 152. `replica/controle_tar.py` : 42 contrôles, 0 écart.
- Constat : `app/donnees/epreuves-tar.json` est identique octet pour octet à `replica/epreuves-tar.json`. Ce contrôle compare donc l'appli à sa propre transcription. Ma relecture des captures confirme les temps et les points.
- Journal : 58 entrées, D01 à D58 sans trou ; D56 à D58 décrivent bien cette livraison.
- Rapports de l'équipe, dates et totaux seulement : 52 sur 52 à 2 h 18 min 55 s, après la dernière modification de `app/` (2 h 12 min 44 s) ; passages 5 sur 5, 8 sur 8, 8 sur 8 à 2 h 21.
- `README.md`, `docs/plan_action_correctives.md`, `docs/essai-terrain.md` : ce que j'ai pu confronter est vrai. Le README renvoie à `docs/preuve-de-test-1.0.0-beta.5.md`, qui n'existe pas encore (prévu après mon passage).
- Cibles : 4 pages relues, zones et visuel conformes 4 sur 4, mouche 3 sur 4 (M12).

## 5. Simplicité

Bien : l'écran en cours se lit d'un coup d'œil (mot, temps, suite, trois boutons au plus) ; un programme se crée avec un nom et un toucher ; les gongs se cochent du pouce.

De trop :
- La feuille « Nouveau programme » fait 1 588 points de haut : « Enregistrer » est deux écrans plus bas.
- « Copier en programme libre » au même rang que « Démarrer l'épreuve ».
- « étape 9 sur 23 » : un compte de machine. « Série 3 sur 6 » parlerait au tireur.
- « Pause » pendant « attention » et « tirez » d'un match : l'écran sombre ne dit plus si le tir est permis.

Manque :
- Une question avant de quitter un match en cours (bouton retour, « Abandonner »).
- Le total sur l'écran du résultat : il n'apparaît qu'après « Garder ».
- Saisir les gongs d'une série déjà tirée sans la rejouer (M1), et les corriger plus tard (M13).

Se comprend mal :
- « Score de l'épreuve : sur 200. » : une phrase sans score.
- « 9 gongs tombés sur 20 notés ».
- « Reprendre à la série suivante » quand on revient en fait sur un « stop » ou sur la même série.

## 6. Ce que je n'ai pas pu faire

- Entendre un son, juger son volume ou son retard réel.
- Vérifier que l'écran reste allumé : le maintien de l'écran n'a pas de sens sans écran.
- Safari, la navigation privée réelle (refus d'IndexedDB simulé en retirant IndexedDB), le sélecteur de fichiers du téléphone (fichiers donnés directement au champ).
- Un vrai lecteur d'écran : j'ai lu les rôles et les noms, pas écouté.
- Le très gros texte du système : simulé par une taille de police doublée.
- M4 avec un lot lié, et un onglet réellement caché (état simulé, horloge avancée d'un coup).
- La suite navigateur de l'équipe et le banc : non lancés, comme demandé.

## 7. Ce que seul un vrai téléphone peut dire

1. Le premier bip s'entend-il après « Démarrer », et les suivants sans retoucher l'écran ?
2. Bouton silencieux enclenché, casque antibruit : entend-on « tirez » ?
3. L'écran reste-t-il allumé pendant les 5 minutes de préparation et les 7 minutes de précision ?
4. Téléphone verrouillé en plein « tirez », appel entrant : à quelle étape revient-on (M8) ?
5. Import d'un MP3 ou d'un M4A depuis « Fichiers » (ici : WAV seulement).
6. I1 au doigt : le toucher double se produit-il vraiment d'une main, entre deux séries ?
7. Les gongs de 40 points sur un petit iPhone (M6) ; le rouge et le vert en plein soleil.
8. La page se recharge-t-elle seule quand on change d'appli pendant un « stop » (M1) ?

## 8. Serveurs

- Serveur de l'équipe, port 8090, processus 8772 : utilisé, intact, toujours en marche à mon départ.
- Lancés par moi puis arrêtés par leur numéro : port 8097 (processus 8734, copie de travail pour le passage, dans `/tmp/ce-b5/site`) et port 8098 (processus 8736, bêta 4 en lecture seule).
- Écrit hors de mon dossier : ce rapport seulement. Rien dans `app/`, aucune commande git, aucun site extérieur.
- Scripts et données repris du contre-essai de la bêta 4, copiés dans mon dossier sans toucher aux originaux : `outils_b4.py`, `rejoue_p4_*.py`, `rejoue_lot_f_camera.py`, `p4_verite_photos_voisin.json`, `verite_film.json`. Photos et film de synthèse lus dans `/tmp/ce-b4/`.

---

# Second contrôle

29 décembre 2026, de 20 h 12 à 21 h 05 (temps universel). Même version (1.0.0-beta.5), toujours locale, après correction de ce que le premier contrôle avait trouvé. Je n'ai pas vu ces corrections s'écrire.

**Rien n'a été vu sur un vrai téléphone.** Chromium piloté, format téléphone 390 × 844 et 320 × 568, vrais touchers aux coordonnées de l'écran, horloge pilotée. Aucun son entendu : je sais qu'il a été demandé à l'audio du navigateur.

## C2-1. Bilan

| | Nombre |
|---|---|
| Contrôles faits | 388 |
| Réussis | 321 |
| Échecs, défaut important | 18 (2 défauts) |
| Échecs, défaut mineur | 15 (6 défauts) |
| Échecs, défaut bloquant | 0 |
| Constats (à juger, ou contrôles conformes notés en constat) | 23 |
| Contrôles dont mon attendu ou mon geste était faux | 11 |
| Non lancés | 0 |

- Les 14 points : 10 corrigés, 4 corrigés avec réserve (I1, M5, M9, M13), 0 pas corrigé.
- Les 7 remarques de simplicité : 6 traitées, 1 traitée avec réserve (feuille « Nouveau programme », au clavier).
- Non-régression : rien de cassé dans ce qui tenait (128 contrôles aux lots 5a, 5b, 5c, 6 et rejoués, 0 échec réel).
- 8 défauts nouveaux ou restants, tous reproduits : 2 importants (C2-D1, C2-D2), 6 mineurs. Les deux importants sont de la même famille que I1 : un doigt qui rebondit.
- Mon avis : les corrections déclarées tiennent. Il reste que la garde contre le toucher double ne couvre ni « Passer cette attente », ni les gongs, ni les boutons « moins » et « plus » du résultat. Je ne mettrais pas en ligne sans avoir corrigé C2-D1 et C2-D2. Confiance : forte sur ce qui est reproduit (gestes rejoués 2 à 6 fois, même effet) ; faible sur la fréquence réelle d'un rebond de doigt sur un iPhone, que je ne peux pas mesurer ici.
- Les 11 contrôles au mauvais attendu restent en « échec » brut dans les fichiers `c2-*-resultats.json` (44 échecs bruts = 33 réels + 11) ; ils sont expliqués en C2-6.

## C2-2. Code contrôlé

- `app/` : 32 fichiers, conformes à `/tmp/empreintes-beta5-avant-testeur-2.txt` au début et à la fin. Aucun fichier de `app/` n'a changé pendant mon passage.
- 8 fichiers diffèrent de mon premier passage, ceux annoncés. Le serveur du port 8090 (processus 3985) sert ces 32 fichiers.
- Rien écrit dans `app/`, `essais/navigateur/` ni `essais/node/`.

## C2-3. Verdict sur les 14 points

| Point | Verdict | Ce que j'ai vu |
|---|---|---|
| I1 | **corrigé avec réserve** | Toucher double collé, à 150 ms et à 300 ms, puis triple : « Démarrer l'épreuve », « Valider », « Série suivante », « Pause », « Reprendre », « Voir le résultat », « Garder ce match » : ni pause, ni arrêt armé, un seul match. « Arrêter » touché deux ou trois fois : confirmation demandée, match non arrêté. « Confirmer l'arrêt » se désarme seul en 3,9 à 4,1 s et à l'étape suivante. Réserves : C2-D1 et C2-D2 |
| M1 | **corrigé** | 11 rechargements, 18 contrôles. Sur un « stop » sans gongs notés : « Tu en étais aux gongs de … », bouton « Reprendre : noter les gongs », reprise sur ce « stop », 20 coups, pas 25. Pendant « tirez » ou « attention » : retour au chargement de la série, coups non doublés. Pendant la préparation : « Reprise à la préparation », 0 coup. Sur le résultat : « Voir le résultat » |
| M2 | **corrigé** | 40 « W » et 40 « M » : annonce, liste, fiche, plein écran, écran « terminé », feuille de modification : fenêtre restée à 390 et à 320, rien de coupé |
| M3 | **corrigé** | Toucher double collé puis à 60 ms sur « Copier en programme libre » : une copie à chaque fois. Deux onglets : même nom refusé avec un message ; deux copies prennent deux noms |
| M4 | **corrigé** | Même match fini et gardé dans deux onglets : 1 match, 50 cartouches sorties une fois (100 → 50), le second dit « Ce match était déjà gardé. » |
| M5 | **corrigé avec réserve** | À 200 %, 390 et 320 : « PRÉPARATION », « 5:00 », « 60:00 » entiers, le mot sur une ligne, fenêtre non élargie. Réserve : C2-D7 |
| M6 | **corrigé** | 320 points, 821 : gongs de 51 points de côté à 100 % et à 200 %, sur deux rangées, 8 points d'écart ; les 10 se cochent d'un vrai toucher |
| M7 | **corrigé** | Curseur gardé sur un bouton après 14 actions ou changements d'étape sur 14. Cerne blanc de 3 points : contraste 6,6 sur rouge, 5,4 sur vert, 17,3 en pause. Temps restant : rôle de minuteur, plus caché. Annonce de chaque étape avec mot, droit de tirer, durée et série |
| M8 | **corrigé** | 17 contrôles. Veille pendant préparation, chargement ou « attention » avec un « tirez » manqué : retour au chargement, aucun coup compté, son du chargement, phrase « Le téléphone s'est mis en veille ». Veille pendant « tirez » : « stop », coups comptés, pas de son en retard |
| M9 | **corrigé avec réserve** | Deux touchers pour « Abandonner ce match », « Ne pas garder » et la suppression d'un son. Réserve : C2-D3 |
| M10 | **corrigé** | 12 écritures en heures refusées avec un message (« 1h30 », « 2h », « 1 h 30 », « 1H30 », « 0h30 »…). 90, 1:30, 1m30, 1min30, 01:30 valent toujours 90 s |
| M11 | **corrigé** | Avertissement sur le choix de la cible, Tir, Matériel et Minuteur, chacun avec ce qui sera perdu |
| M12 | **corrigé** | Module de l'appli lu dans Node et dans la page : avec 4,5 mm, mouche jusqu'à 2,0 mm du centre, 10 sans mouche de 2,0 à 2,5 mm ; sans calibre, jamais de mouche. Autres cibles : identiques à la bêta 4 sur 14 035 impacts. `app/donnees/cibles.json` et `replica/cibles.json` identiques. La note ne dit plus « mouche identique » |
| M13 | **corrigé avec réserve** | Résultat et « Mes matchs » : « moins » et « plus » par série, bornés, total à jour, enregistré. Réserves : C2-D4, et C2-D2 (c) |

Limite de M12 : dans le navigateur, mes tirs simulés tombaient à plus de 3 mm du centre. Je n'ai donc vu à l'écran que l'absence de mouche ; la règle elle-même est vérifiée sur le module.

## C2-4. Simplicité et feuille qui se ferme

| Remarque | Verdict | Ce que j'ai vu |
|---|---|---|
| « Enregistrer » en vue | traité, avec réserve | En vue dès l'ouverture à 390 × 844, 320 × 568 et à 200 % ; un nom et un toucher suffisent. Réserve : C2-D6 |
| « série 3 sur 6 » | traité | « Épreuve 830 · préparation », puis « série 1 sur 6 » … ; plus de « étape 9 sur 23 » |
| Texte de la pause | traité | « PAUSE », « Minuteur en pause : ne tire pas. » |
| Bouton retour en plein match | traité | Arrivée sur la liste du minuteur, plus aucun son. Avant le premier coup : rien à reprendre. Après des séries : le match attend, avec l'endroit de la reprise. Après « Garder », un appui ramène à l'onglet d'avant |
| Total avant « Garder ce match » | traité | « 45 sur 200 », suit la précision saisie (132 sur 200) et les gongs corrigés |
| Phrases du résultat | traité | « Gongs : 9 tombés sur 20, soit 45 points. Précision : à saisir, sur 100. » |
| Bip au début de la préparation | traité | Un bip court demandé, audio actif |

Feuille qui se ferme (lots 4 et 4c, 12 fermetures suivies de deux touchers : 11 conformes du premier coup, la douzième refaite au lot 4c) : nouvelle arme, nouveau lot, nouvelle séance, arme des prochaines séries, « Quitter la série ? », date du tir, réglage et suppression d'une série. Fermées par « Annuler », Échap ou un toucher hors de la feuille : un toucher 10 à 27 ms après est ignoré, un toucher à 400 ms et à 500 ms est pris. Dix ouvertures et fermetures de suite : aucun voile ne reste. Rien de cassé.

## C2-5. Défauts reproduits

### Importants

**C2-D1. « Passer cette attente » touché deux fois pendant la préparation passe aussi le chargement.**
- Étapes : Minuteur, épreuve 830, « Démarrer l'épreuve », attendre une seconde, toucher « Passer cette attente » deux fois au même endroit.
- Vu : étape 3 « TIREZ », écran vert, 179,5 s, bip long. La minute de chargement n'a pas eu lieu. Sur le 821 : « ATTENTION », 6,5 s avant « tirez ».
- Reproduit 6 fois sur 6 (collé, 150 ms, 300 ms ; 830 et 821). Sur le chargement lui-même, le second toucher est bien ignoré.
- Où regarder : `app/js/ecran-minuteur.js`, `peindreActions`. La garde n'est réarmée que si la liste des boutons change ; préparation et chargement ont les mêmes.
- Preuve : `c2-lot1a-sortie.txt`, `c2-lot1b-sortie.txt`, `c2-passer-double-830.png`.

**C2-D2. Un second toucher coche, décoche un gong ou change une série, sans que le tireur l'ait voulu.**
- (a) 821, sur un « stop » : cocher 3 gongs, « Valider », puis « Corriger les gongs » touché deux fois. Vu : 2 gongs cochés au lieu de 3, bouton « Valider : 2 gongs, 20 points ». 390 × 844 et 320 × 568, collé et à 150 ms : 7 fois sur 7. Pas sur le 830.
- (b) 320 × 568, page rechargée sur un « stop », « Reprendre : noter les gongs » touché deux fois : un gong coché à l'arrivée. 2 sur 2.
- (c) 320 × 568, page rechargée sur le résultat, « Voir le résultat » touché deux fois : la première série passe de 2 à 3 gongs, le total monte de 10 points. 2 sur 2.
- (d) 320 × 568 : un toucher visant « Pause » qui arrive juste après la fin du « tirez » coche un gong. 1 sur 1.
- (b), (c) et (d) ne se produisent pas à 390 × 844.
- Où regarder : `surSaisie` et `brancherSeries` n'ont pas de garde ; la zone des gongs et les boutons « moins » et « plus » apparaissent sous le doigt.
- Preuve : `c2-lot1d-sortie.txt`, `c2-gong-change-821-390.png`.

### Mineurs

**C2-D3. Les confirmations en deux touchers ne résistent pas à un toucher double.**
- « Ne pas garder » touché deux fois (collé ou à 150 ms) : match de 4 séries jeté. Même chose pour « Abandonner ce match », « Supprimer » un son, « Supprimer ce match ». 7 sur 7.
- « Arrêter », lui, résiste.
- Où regarder : `deuxTemps` (minuteur) et `confirmee` (Matériel).

**C2-D4. Gongs corrigés sur le résultat, puis page rechargée : la correction est perdue.**
- Étapes : finir un 830, sur le résultat passer la série 1 de 3 à 0 gong, recharger, « Voir le résultat ». Vu : 3 gongs de nouveau.

**C2-D5. Démarrer une autre épreuve efface sans question le match qui attend.**
- Étapes : un 830 avec une série notée attend sur la liste ; ouvrir le 821, « Démarrer l'épreuve », puis « Arrêter » et « Confirmer l'arrêt ». Vu : plus de match en attente. La feuille de l'épreuve ne prévient pas.

**C2-D6. Au clavier, des champs sont cachés sous le bouton « Enregistrer » collé en bas.**
- Étapes : « Nouveau programme », touche Tab. Vu : à 390 × 844, « Son au début » de l'étape 2 et son « Écouter » sous le bouton ; à 320 × 568, 7 champs ou boutons. `c2-champ-sous-le-pied.png`.

**C2-D7. 320 × 568, texte à 200 % : le plein écran s'ouvre décalé.**
- Étapes : faire défiler la liste jusqu'au 821, « Démarrer l'épreuve ». Vu : page défilée de 224 points, « PRÉPARATION » et « 5:00 » au-dessus de l'écran. À 390 et à taille normale : rien de tel.

**C2-D8. Deux armes du même nom sous deux touchers à moins de 20 ms. Ancien, par intermittence.**
- « Enregistrer » une arme touché deux fois collé : 2 armes, 3 essais sur 18 en bêta 5 ; avec trois touchers, 2 séances aussi. La bêta 4 fait de même (3 essais sur 17). Ce n'est pas une régression. À 40 ms et plus : jamais, sur 10 essais par version.

## C2-6. Détail par lot

| Lot | Sujet | Contrôles | Réussis | Échecs réels | Constats | Attendu faux |
|---|---|---|---|---|---|---|
| 1a | Touchers doubles, M9, M13, résultat, bouton retour | 71 | 55 | 13 | 2 | 1 |
| 1b | M1, M3, M4 | 31 | 24 | 5 | 2 | 0 |
| 1c | M8, veille | 17 | 17 | 0 | 0 | 0 |
| 1d | Gongs sous le doigt | 18 | 9 | 9 | 0 | 0 |
| 2 | M2, M5, M6, M7, M10, M11, feuille de programme | 70 | 62 | 0 | 3 | 5 |
| 2b | Clavier dans la feuille, plein écran décalé, mouche dans la page | 7 | 4 | 3 | 0 | 0 |
| M12 | Module de score lu dans Node | 9 | 9 | 0 | 0 | 0 |
| 4, 4b, 4c | Feuilles qui se ferment, doublons de fiches | 37 | 25 | 3 | 6 | 3 |
| 5a | Trois épreuves en entier | 33 | 30 | 0 | 3 | 0 |
| 5b | Match | 20 | 20 | 0 | 0 | 0 |
| 5c | Programmes et sons | 19 | 18 | 0 | 1 | 0 |
| 6 | Tour des autres onglets | 6 | 4 | 0 | 0 | 2 |
| rejoués | Passage, hors ligne, caméra, trou voisin, photos | 50 | 44 | 0 | 6 | 0 |
| | **Total** | **388** | **321** | **33** | **23** | **11** |

Attendus ou gestes faux, 11 :
- Lot 1a : j'attendais l'onglet Tir après « Garder » puis retour, dans une suite où j'avais aussi appuyé sur « suivant ». Refait au lot 1b, parcours simple : réussi.
- Lot 2 : trois contrôles de champ caché où je donnais le focus par programme (refaits à la touche Tab au lot 2b, où le défaut C2-D6 est confirmé) ; un compte de gongs mal prévu (2 + 2 = 4, l'appli a raison) ; l'écran sans arme affiche « Compté au centre du trou. » au lieu d'un nombre de mouches.
- Lots 4 et 4b : deux touchers faits à d'anciennes coordonnées, la page étant revenue en haut ; refait au lot 4c : réussi. Un compte d'armes faussé par C2-D8.
- Lot 6 : j'attendais 12 impacts sur une photo ; avec le calibre de l'arme connu l'appli en propose 13, comme la bêta 4.

Trois contrôles du lot 1a notés « réussi » à tort ont été reclassés en échec : mon contrôle du toucher double sur « Corriger les gongs » ne regardait pas les gongs, alors que le détail montrait déjà « Valider : 2 gongs ».

Trois scripts ont été interrompus par une erreur de ma part puis relancés (numéros d'étape du 821, une valeur vide, la distance d'une arme oubliée). Les sorties interrompues sont gardées : `c2-*-sortie-premier-essai-interrompu.txt`.

Non-régression (lots 5a, 5b, 5c, 6 et rejoués) :
- Trois épreuves en entier : 50 durées justes, écart le plus grand 94 ms, vert seulement pendant « tirez », un son à chaque étape, scores 132 sur 200, 132 sur 200 et 150 sur 400.
- Match : pause, « Passer », arrêts, précision (vide, 0, 100 acceptés ; 101 refusé), cartouches (100 → 65, lot trop petit, sans lot, sans arme), carnet, suppression.
- Programmes : déroulement de 305 s, hasard, 30 étapes, une étape, copie du 830 en 22 étapes. Sons : 12 imports, 13e refusé, 2 Mo juste accepté, son importé joué puis supprimé.
- Passage depuis la bêta 4 à la même adresse : reçue à la deuxième ouverture, base en version 1, données identiques, page restée en bêta 4 toujours utilisable. Hors ligne : 32 entrées gardées, une épreuve démarre.
- Caméra avec film injecté : 15 sur 15. Trou voisin : 0 cas sur 36. Photos : 80 sans calibre et 16 avec calibre, mêmes impacts qu'en bêta 4.
- Autres onglets : 10 écrans à 390 et à 320, largeur tenue.

## C2-7. À vérifier (non retenu comme défaut)

1. Réveil dans les 3 secondes qui suivent « tirez » : l'écran est vert, à l'heure, sans que le bip ait sonné. Voulu, à juger au stand.
2. Préparation reprise après rechargement : elle repart de 5 minutes entières.
3. Deux onglets : le premier affichait un autre score et « 50 cartouches sortiront », puis « Ce match était déjà gardé. ». Ses gongs sont perdus sans autre mot.
4. La correction après coup garde le nombre de gongs, pas lesquels : les premiers de la série sont cochés.
5. Sans stockage : Progression et l'écran photo ne préviennent pas.
6. « 1.30 » et « 1,30 » valent 1 min 30 s. Le message de refus de « 1h30 » dit « une heure au plus », pas que les heures ne se saisissent pas.
7. « Retour » puis « suivant » laissent deux fois la liste dans l'historique : un appui sur retour sans effet visible.
8. « Annuler » sur « Arme de cette série » ramène la page tout en haut. Même code qu'en bêta 4.
9. Le cerne du focus est blanc autour de boutons blancs : il se détache par 2 points de fond. Lu dans les styles, pas jugé à l'œil sur un téléphone.
10. Seul le téléphone dira si un doigt rebondit vraiment à 150 ms, si le bip de la préparation s'entend, et si la page se recharge seule pendant un « stop ».

## C2-8. Serveurs et fichiers

- Serveur du coordinateur, port 8090, processus 3985 : utilisé, intact, toujours en marche.
- Lancés par moi puis arrêtés par leur numéro : port 8098 (processus 26150, bêta 4 en lecture seule) et port 8097 (processus 29999, copie de travail pour le passage).
- Écrit : ce chapitre, et 138 fichiers préfixés `c2-` dans `essais/contre-essai-1.0.0-beta.5/` (scripts, sorties, résultats, captures). Les fichiers du premier passage n'ont pas été touchés.

---

# Troisième contrôle

29 décembre 2026, de 22 h 05 à 22 h 30 (temps universel), avec une coupure de session vers 22 h 15. Même version (1.0.0-beta.5), toujours locale, après correction de ce que le second contrôle avait trouvé. Je n'ai pas vu ces corrections s'écrire.

**Rien n'a été vu sur un vrai téléphone.** Chromium piloté, 390 × 844 et 320 × 568, vrais touchers aux coordonnées de l'écran, horloge pilotée ou réelle selon le lot. Aucun son entendu.

## C3-1. Bilan

| | Nombre |
|---|---|
| Contrôles faits | 350 |
| Réussis | 315 |
| Échecs, défaut bloquant | 0 |
| Échecs, défaut important | 2 (1 défaut, ancien) |
| Échecs, défaut mineur | 18 (4 défauts) |
| Constats à juger | 11 |
| Contrôles dont mon attendu était faux | 4 |
| Non lancés | 0 |

- Les huit défauts du second contrôle (C2-D1 à C2-D8) : **8 corrigés**. Les trois points « à vérifier » repris : **3 corrigés**.
- Le voile : il ne reste jamais posé (11 situations), et un toucher voulu à 400 ms ou 500 ms est toujours pris (30 gestes).
- Non-régression courte : 70 contrôles, 0 échec.
- 5 défauts reproduits, hors de ce qui était déclaré corrigé. Trois existent déjà dans la bêta 4 aujourd'hui en ligne (C3-D1, C3-D2, C3-D3) ; deux viennent de la nouvelle garde (C3-D4 au clavier, C3-D5 sur les programmes aux étapes d'une seconde).
- Les fichiers `c3-*-resultats.json` portent 24 échecs bruts : 20 réels et 4 de mon fait, expliqués en C3-6.

## C3-2. Code contrôlé

- `app/` : 32 fichiers, conformes à `/tmp/empreintes-beta5-avant-testeur-3.txt` au début, après la coupure et à la fin. Aucun fichier n'a changé pendant mon passage.
- 5 fichiers diffèrent du second passage, ceux annoncés. Le serveur du port 8090 (processus 3985) sert ces 32 fichiers.
- Rien écrit dans `app/`, `essais/navigateur/` ni `essais/node/`.

## C3-3. Verdict point par point

| Point | Verdict | Ce que j'ai vu |
|---|---|---|
| C2-D1 | **corrigé** | 830 et 821, « Passer cette attente » touché deux fois, collé, à 150 ms et à 300 ms : chargement, une minute entière, 6 fois sur 6. Second toucher voulu à 400 ms : le chargement est passé |
| C2-D2 (a) | **corrigé** | « Corriger les gongs » touché deux fois : les 3 gongs reviennent cochés. 821 et 830, deux tailles d'écran, trois écarts : 12 sur 12 |
| C2-D2 (b) | **corrigé** | « Reprendre : noter les gongs » touché deux fois : aucun gong coché, 6 sur 6 |
| C2-D2 (c) | **corrigé** | « Voir le résultat » touché deux fois : aucune série changée, total inchangé, 6 sur 6 |
| C2-D2 (d) | **corrigé** | Toucher visant « Pause » ou « Arrêter », 30 ms et 200 ms après la fin du tir : rien de coché, rien d'armé, 8 sur 8 |
| C2-D3 | **corrigé** | Neuf confirmations (« Ne pas garder » à 390 et à 320, « Abandonner ce match », son, match, programme, arme, lot, séance), deux touchers collés, à 150 ms et à 300 ms : rien d'effacé, 27 sur 27. Second toucher voulu à 400 ms et à 500 ms : confirmé, 18 sur 18 |
| C2-D4 | **corrigé** | Gongs corrigés sur le résultat, page rechargée : la correction est là, le match se garde avec elle |
| C2-D5 | **corrigé** | La feuille prévient (« Un match 830 n'est pas fini. Démarrer cette épreuve l'abandonne. »), « Démarrer » demande une confirmation, un toucher double ne démarre rien. Un programme libre ne touche pas au match en attente |
| C2-D6 | **corrigé** | « Nouveau programme » à la touche Tab : 20 champs et boutons visibles, 48 avec six étapes, aux deux tailles. Sons, épreuve, arme, lot, séance, fiche d'un match : 44 champs, tous visibles |
| C2-D7 | **corrigé** | 320 × 568, 200 %, liste défilée de 728 points, « Démarrer l'épreuve » : page en haut, mot et temps dans l'écran. Même chose pour un programme libre plus bas dans la liste |
| C2-D8 | **corrigé** | Arme, lot, séance : deux touchers collés, trois touchers, deux envois du formulaire dans le même instant : une seule fiche, 15 essais sur 15 |
| À vérifier 1 | **corrigé** | Réveil 0,5 s et 0,9 s après « tirez » : écran vert et le bip sonne. Réveil 1,1 s, 1,5 s et 2,9 s après : retour au chargement, écran rouge |
| À vérifier 5 | **corrigé** | Sans stockage, Progression prévient |
| À vérifier 6 | **corrigé** | « 1.30 », « 1,30 », « 1.5 », « 2,5 » refusés. « 1h30 », « 2h », « 1 h 30 » : « Pas d'heures ici : écris des secondes (20) ou des minutes et secondes (1:30), une heure au plus (60:00). » |

## C3-4. Le voile, éprouvé partout

Ce qu'il ne casse pas :
- Toucher voulu pris à 400 ms et à 500 ms : après une étape arrivée seule, après l'apparition des gongs, sur le résultat, après l'ouverture d'une feuille, après sa fermeture, après le premier toucher d'une confirmation.
- Dix gongs touchés d'affilée, un tous les 80 ms : les dix sont cochés. « Plus » touché trois fois sur le résultat : trois gongs de plus.
- Voile jamais resté posé : feuille ouverte puis fermée aussitôt, douze ouvertures et fermetures collées, page rechargée, bouton retour, onglet caché puis revenu, horloge avancée de 30 s et de 10 minutes, résultat rechargé.

Ce qu'il casse : C3-D5 ci-dessous.

Ce qu'il ne couvre pas : C3-D1 à C3-D4 ci-dessous. Ailleurs, deux touchers font comme un seul pour 29 gestes sur les 41 comparés : onglets, « Terminer », « Quitter », « Garder et voir le résultat », « Nouvelle série », « Valider » une photo, feuilles du Matériel, « Supprimer » une série.

## C3-5. Défauts reproduits

### Important

**C3-D1. Tir : « Annuler » touché deux fois retire deux impacts. Ancien.**
- Étapes : « Essayer sans caméra », 4 tirs, toucher « Annuler » deux fois au même endroit.
- Vu : 2 impacts restants au lieu de 3. Collé, à 150 ms et à 300 ms : 5 fois sur 5.
- La bêta 4 en ligne fait de même. Même famille que C2-D2 : un compte change sans que le tireur l'ait voulu.
- Où regarder : `app/js/app.js`, bouton `#btn-defaire`, sans garde.

### Mineurs

**C3-D2. Choix de la cible : le second toucher choisit ou lance autre chose. Ancien.**
- Accueil, « Changer de cible » touché deux fois (collé, 150 ms, 300 ms) : la cible passe de C50 à pistolet vitesse 25 m, sans que la liste ait été lue. 5 fois sur 5.
- Premier écran, cible touchée deux fois à 150 ms : pistolet vitesse 25 m ouvre la caméra, carabine 50 m ouvre la photo, carabine 300 m lance l'essai. Les trois autres cibles : rien.
- La bêta 4 fait de même au premier écran ; sur « Changer de cible » elle retombait sur la cible en cours.
- Où regarder : `ecranCible` et l'accueil du tir ; le changement d'écran ne pose pas le voile.

**C3-D3. Photo : un second toucher au même endroit pose un second impact 31 mm plus bas. Ancien.**
- Étapes : analyser une photo, toucher deux fois un endroit libre.
- Vu : 2 impacts ajoutés, à (91,9 ; −91,8) et (91,9 ; −61,0) mm. La photo se décale sous le doigt après le premier ajout. Collé, à 150 ms et à 400 ms : même effet. Sur un rond : retiré, puis remis.
- La bêta 4 fait de même, aux mêmes positions. `c3-photo-deux-touchers.png`.

**C3-D4. Clavier : la touche Entrée maintenue passe la garde.**
- Entrée tenue 0,7 s sur « Passer cette attente », épreuve 830 : préparation et chargement passés, « TIREZ », écran vert. 4 fois sur 4 (830 et 821, 0,7 s et 1,5 s).
- Tenue sur « Valider » : série notée, puis série suivante lancée. Sur « Arrêter » : minuteur arrêté. Sur « Ne pas garder » : match jeté. Sur « Supprimer ce match » : match supprimé.
- Entrée frappée deux fois (collée, 100, 150, 300 ms) : tout tient, 20 sur 20. Formulaires et « Démarrer l'épreuve » sous Entrée maintenue : tiennent.
- Cause : le navigateur répète la touche après une demi-seconde, la garde dure un tiers de seconde.

**C3-D5. Programme aux étapes d'une seconde : « Arrêter » presque impossible à confirmer. Nouveau.**
- Étapes : programme de deux étapes d'une seconde, 50 tours ; « Arrêter », puis « Confirmer l'arrêt » une demi-seconde après.
- Vu : arrêté à la 8e tentative. « Pause » : 7 touchers pris sur 10. Avec des étapes de 2 s et de 3 s : arrêt à la première tentative.
- Ça marche à coup sûr par « Pause » puis « Arrêter », ou par le bouton retour.
- Cause : le voile se pose un tiers de seconde à chaque étape, et la demande d'arrêt se désarme à chaque étape.

## C3-6. Détail par lot

| Lot | Sujet | Contrôles | Réussis | Échecs réels | Constats | Attendu faux |
|---|---|---|---|---|---|---|
| 1 | C2-D1, C2-D2, C2-D3, touchers voulus | 122 | 122 | 0 | 0 | 0 |
| 2 | C2-D4 à C2-D8, points à vérifier | 41 | 38 | 0 | 3 | 0 |
| 3 a à d | Second toucher ailleurs, voile | 50 | 38 | 8 | 0 | 4 |
| 3e | Suites, comparaison à la bêta 4 | 5 | 1 | 4 | 0 | 0 |
| 3f | Étapes d'une à trois secondes | 15 | 11 | 1 | 3 | 0 |
| 3g | Voile : horloge, onglet caché, rechargement | 10 | 10 | 0 | 0 | 0 |
| 4 | Clavier | 37 | 29 | 7 | 1 | 0 |
| 5a | Épreuve 830 en entier, avec stock | 12 | 11 | 0 | 1 | 0 |
| 5c | Programmes et sons | 19 | 18 | 0 | 1 | 0 |
| rejoués | Passage, hors ligne, tir simulé, photo, caméra | 39 | 37 | 0 | 2 | 0 |
| | **Total** | **350** | **315** | **20** | **11** | **4** |

Attendus faux, 4 : j'attendais qu'un second toucher ne fasse rien sur « Un coup de plus », sur « Annuler » de la photo et sur la case « contrôlée » d'une séance, où chaque toucher est un geste voulu par construction ; et une comparaison faite trop tôt sur « Essayer sans caméra », refaite au lot 3e (identique).

Non-régression courte :
- 830 en entier : 17 durées justes, écart le plus grand 77 ms, 29 bips demandés, 132 sur 200, 35 cartouches sorties (100 → 65).
- Programmes et sons : 18 sur 18.
- Passage depuis la bêta 4, hors ligne, tir simulé, photo : 22 sur 22. Caméra avec film injecté : 15 sur 15.

Interruptions : la session a été coupée vers 22 h 15 pendant le lot 2-b, relancé ensuite. Quatre sorties interrompues ou refaites sont gardées (`c3-lot2-b-sortie-premier-essai-interrompu.txt`, `c3-lot2-b-sortie-second-essai-interrompu.txt`, `c3-lot3g-sortie-premier-essai.txt`). Trois erreurs étaient de moi : un contrôle de recouvrement mal écrit, un toucher fait hors de l'écran, une horloge avancée avant que la feuille soit ouverte.

## C3-7. À vérifier (non retenu comme défaut)

1. 320 × 568 à 200 % : le plein écran fait 792 points de haut. Après avoir défilé pour toucher « Passer cette attente », le mot et le temps de l'étape suivante sont au-dessus de l'écran.
2. La précision saisie sur le résultat n'est pas gardée si la page est rechargée (les gongs le sont).
3. Programme libre : réveil 3 s après le début d'une étape verte, écran vert sans son. La règle du « tirez » qui a sonné ne vaut que pour les épreuves.
4. Sans stockage, l'écran « Analyser une photo » ne prévient pas.
5. Un toucher voulu fait dans le tiers de seconde est avalé sans signe : le bouton a l'air actif. À juger au doigt.
6. Seul le téléphone dira à quelle fréquence un doigt rebondit, et si un clavier est jamais branché.

## C3-8. Avis sur la mise en ligne

Pour ce que j'ai pu contrôler, la bêta 5 peut être mise en ligne. Les huit défauts du second contrôle sont corrigés, rien de ce qui tenait n'est cassé, et le voile ne reste jamais posé. Les trois défauts anciens (C3-D1, C3-D2, C3-D3) sont déjà dans la bêta 4 en ligne : la bêta 5 n'y perd rien. C3-D1 mérite d'être corrigé vite, c'est le même rebond que C2-D2 sur l'écran de tir. C3-D4 et C3-D5 sont mineurs et ont un contournement.

Confiance : forte sur les corrections (chaque geste rejoué 3 à 27 fois) ; faible sur l'usage réel, puisque rien n'a été vu sur un iPhone. La décision revient au propriétaire.

## C3-9. Serveurs et fichiers

- Serveur du coordinateur, port 8090, processus 3985 : utilisé, intact, toujours en marche.
- Lancés par moi puis arrêtés par leur numéro : port 8097 (processus 17984) et port 8098 (processus 17986). Après la coupure, aucun navigateur ni serveur à moi ne traînait.
- Écrit : ce chapitre, et 66 fichiers préfixés `c3-` dans `essais/contre-essai-1.0.0-beta.5/`. Les fichiers des deux premiers passages n'ont pas été touchés.

# Quatrième contrôle

29 décembre 2026, de 23 h 18 à 23 h 45 (temps universel). Même version (1.0.0-beta.5), toujours locale, après correction de ce que le troisième contrôle avait trouvé. Je n'ai pas vu ces corrections s'écrire.

**Rien n'a été vu sur un vrai téléphone.** Chromium piloté, 390 × 844 et 320 × 568, vrais touchers aux coordonnées de l'écran, clavier simulé, horloge pilotée ou réelle selon le lot, film injecté à la place de la caméra. Aucun son entendu.

## C4-1. Bilan

| | Nombre |
|---|---|
| Contrôles joués | 304 |
| Réussis | 270 |
| Échecs réels | 6, tous mineurs, tous du même défaut (C4-D1) |
| Attendus faux ou périmés de mon côté, refaits avec le bon attendu | 10 |
| Constats (mesures sans attendu) | 18 |
| Non lancés | voir C4-7 |

- Bloquant : 0. Important : 0. Mineur : 3 (C4-D1, C4-D2, C4-D3).
- Les cinq défauts du troisième contrôle : 4 corrigés, 1 corrigé avec réserve (C3-D3). Les trois points « à vérifier » : corrigés.
- C2-D1 et C2-D2 (d) tiennent avec la nouvelle règle.
- Tests du code relancés par moi (`npm test`) : 155 sur 155. Je n'ai lancé ni la suite navigateur de l'équipe ni le banc (consigne).

Les 10 attendus faux, pour qu'on puisse les recompter :

| Lot | Contrôle | Pourquoi l'attendu était faux | Refait |
|---|---|---|---|
| 1 | « Pause » 400 ms et 500 ms après « tirez » (2) | mon script lisait l'étape avant que l'appli l'ait affichée ; la pause était bien prise | lot 6 : pris, 2 sur 2 |
| 1 | C2-D2 (d), toucher 30 ms après la fin du « tirez » (3) | l'appli change d'étape jusqu'à un dixième de seconde après l'heure : mon toucher arrivait encore pendant « tirez ». La pause prise sur « tirez » et l'arrêt armé qui tient sont la règle annoncée | lot 6 : 12 sur 12 une fois le « stop » affiché |
| 3 | « Essayer sans caméra » touché deux fois (1) | états lus à des instants différents (« Cible trouvée » puis « Tire quand tu veux ») | lot 6 : même état |
| 3 | voile après rechargement (1) | attendu du troisième contrôle : depuis, tout écran affiché pose le voile un tiers de seconde | lot 6 : parti en 337 ms |
| caméra | B44, deux touchers sur « Garder et voir le résultat » (1) | mon premier toucher partait dans le tiers de seconde après l'affichage (ignoré, voulu) | reprise : une série, 4 écarts sur 4 |
| photo | trou voisin, D93 et D94 (2) | mon script touchait deux ronds d'un amas à 180 ms d'écart : le second est ignoré par le nouveau filtre (voir C4-D3) | relancé à 420 ms : 4 sur 4, mêmes constats qu'au second contrôle |

## C4-2. Code contrôlé

- `app/` conforme à `/tmp/empreintes-beta5-avant-testeur-4.txt` au début et à la fin (32 fichiers, 0 écart). Le serveur du coordinateur sert les mêmes fichiers.
- Les trois fichiers annoncés ont changé depuis mon troisième passage, et eux seuls : `js/app.js`, `js/ecran-minuteur.js`, `js/ecran-photo.js`.
- Rien n'a changé dans `app/` pendant mon passage.

## C4-3. Verdict point par point

| Point | Verdict | Preuve |
|---|---|---|
| C3-D1, tir, « Annuler » touché deux fois | **corrigé** | 4 impacts, « Annuler » deux fois (collé, 150 ms, 300 ms) et trois fois (à 120 ms) : 3 impacts restants, 4 sur 4. Second « Annuler » voulu à 400 ms et à 500 ms : 2 impacts restants. « Terminer » ensuite garde la série. |
| C3-D2, « Changer de cible », premier écran | **corrigé** | Six cibles touchées deux fois (collé, 150 ms, 300 ms) : accueil du tir, la cible touchée, rien ne se lance (18 sur 18). « Changer de cible » deux fois : la liste, cible inchangée. Une cible touchée 414 ms et 511 ms après l'affichage de la liste est prise. |
| C3-D3, photo, second toucher au même endroit | **corrigé avec réserve** | Même endroit deux fois (collé, 150 ms, 300 ms) : un seul impact ajouté, un seul retiré. Deux endroits à 20 points l'un de l'autre, à 150 ms : deux impacts. Réserve : deux ronds d'un doublé, à moins de 12 points l'un de l'autre, ne sont pas « deux trous voisins qui restent pris » (C4-D3). |
| C3-D4, Entrée maintenue | **corrigé** sur les boutons | Minuteur, lot clavier : 36 sur 36, dont Entrée tenue sur « Passer cette attente » (4 fois), « Valider », un gong, « Arrêter », « Ne pas garder », « Démarrer l'épreuve ». Ailleurs : tir « Annuler » (un impact retiré), « Terminer », « Supprimer », « Changer de cible », photo « Annuler » et « Valider » : 6 sur 6. « Un coup de plus » se répète (10 → 24), voulu. Ce qui reste est un autre chemin : C4-D1. |
| C3-D5, étapes d'une seconde | **corrigé** | Étapes de 1, 2 et 3 s : « Pause » pris 10 fois sur 10 à chaque durée ; « Arrêter » puis « Confirmer l'arrêt » du premier coup, 3 sur 3. Épreuve : arrêt armé 1,5 s avant un changement d'étape, encore armé à l'étape suivante, désarmé au bout de 4,2 s. « Pause » touché 11 ms après l'affichage de « tirez » : pris. |
| C2-D1 tient-il ? | **oui** | « Passer cette attente » deux fois (collé, 150 ms, 300 ms), épreuves 830 et 821 : chargement, une minute entière, 6 sur 6. Au clavier : 8 sur 8, et touche tenue 4 sur 4. Second toucher voulu à 400 ms : pris. Mais voir C4-D2. |
| C2-D2 (d) tient-il ? | **oui** | Toucher visant « Pause » ou « Arrêter », 30, 200 et 330 ms après l'affichage du « stop », aux deux tailles : aucun gong coché, rien de validé, ni pause ni arrêt armé, 12 sur 12. C2-D2 (a), (b), (c) : 24 sur 24. |
| À vérifier (1), 320 × 568 à 200 % | **corrigé** | Après « Passer cette attente » touché en bas de page, et quand une étape arrive seule sur une page défilée de 224 px : le mot et le temps reviennent en haut. Pendant une étape, l'écran reste où le tireur l'a mis (49 px, 49 px deux secondes après). |
| À vérifier (2), précision et rechargement | **corrigé** | 77 saisi, page rechargée : champ « 77 », 117 sur 200. Une saisie fausse (101) n'écrase pas 77. Champ vidé : gardé vide, 40 sur 200. Match gardé avec 80 : 120 sur 200, plus rien en attente. |
| À vérifier (4), photo sans stockage | **corrigé** | L'écran « Analyser une photo » affiche « Ici, ta série ne sera pas gardée après la fermeture… ». |

## C4-4. Ce que la garde étendue à tous les écrans casse

Rien de ce que j'ai cherché.

- **Toucher voulu perdu : aucun.** 18 gestes posés 400 ou 500 ms après un affichage, tous pris : liste des cibles (414, 511 ms), onglet puis « Ajouter une arme » (418, 506), bouton retour puis « Analyser une photo » (407, 506), feuille puis « Annuler » (406, 517), « Pause » après « tirez » (419, 526), second « Passer » (2), gong après le « stop » (2 tailles), « Annuler » du tir (2), premier tir simulé (440, 537). À 100 ms après un changement d'onglet, le toucher est ignoré : voulu.
- **Tir simulé : pas gêné.** Premier tir pris 96 ms après que l'essai est prêt. Cinq tirs à la cadence du bouton, « Annuler » dès le cinquième impact, « Terminer » 150 ms après : aucun voile posé à ces instants, aucun toucher perdu. Le voile se pose 50 ms après l'affichage de l'écran et part bien avant que l'essai soit prêt (460 ms contre 1 646 ms).
- **Tir à la caméra (film injecté) : pas gêné.** 14 contrôles sur 15 tels quels, le quinzième (B44) après reprise. Les impacts sont comptés par l'image, pas par un toucher.
- **Voile jamais resté posé.** Dix changements d'écran collés, page rechargée (voile parti en 337 ms), onglet caché pendant un changement d'écran, douze feuilles ouvertes et fermées d'affilée, bouton retour sur une feuille ouverte : 0 voile restant.
- **Clavier : pas concerné par le voile.** Entrée sur un onglet puis aussitôt sur « Ajouter une arme », Tab dans la feuille, Échap : tout répond sans attendre.

Une chose mesurée, non retenue comme défaut : sur l'écran du direct, le voile ne se pose qu'une fois la caméra ouverte. Avec le film injecté, l'écran reste 146 ms sans voile. « Tirer en direct » touché deux fois (collé, 150 ms, 300 ms) donne quand même le même état qu'un seul toucher. Sur un vrai téléphone la caméra met plus longtemps à s'ouvrir : voir C4-7.

## C4-5. Défauts reproduits

### C4-D1 (mineur, clavier seulement) : Entrée tenue sur un bouton qui ouvre une feuille à remplir

Ancienneté non vérifiée : je ne l'ai pas rejoué sur le code du troisième passage.

Étapes : Matériel, curseur du clavier sur « Ajouter une séance », touche Entrée tenue une demi-seconde, jusqu'à la première répétition du clavier.

- Attendu : la feuille « Nouvelle séance » s'ouvre et attend.
- Observé : la feuille s'ouvre et se referme. Une séance datée d'aujourd'hui, non contrôlée, est enregistrée, sans annonce. Le carnet affiche « Dernière pratique : 29 décembre 2026 ». 3 fois sur 3 (1, 2 et 5 répétitions), une seule séance à chaque fois. Une frappe simple n'enregistre rien.
- Cause visible : la première répétition arrive dans le champ qui vient de recevoir le curseur, et Entrée dans un champ enregistre la feuille. La correction de C3-D4 ne retient les répétitions que sur les boutons.

Même geste ailleurs :

- « Ajouter une arme », « Ajouter un lot », « Nouveau programme » : rien n'est enregistré, mais la feuille s'ouvre avec son message d'erreur (« Donne un nom à cette arme… ») avant que le tireur ait rien écrit.
- Ligne d'une arme ou d'une séance déjà enregistrée : la fiche s'ouvre et se referme seule. Les fiches ne changent pas, aucun doublon.
- Ligne de l'épreuve 830 : la feuille s'ouvre, l'épreuve ne démarre pas. Rien à signaler.

Gravité mineure : un téléphone n'a pas de touche à tenir, et la séance créée se voit et se supprime. Elle ne compte pas comme séance contrôlée.

Fichiers : `c4-lot8-entree-ailleurs.py`, `c4-lot8b-entree-feuilles.py`, `c4-sonde-seance-entree.py` et leurs sorties.

### C4-D2 (mineur, nouveau) : « Passer cette attente » touché juste après la fin de la préparation fait sauter le chargement

C'est la contrepartie de la correction de C3-D5 : la garde ne repart plus quand l'étape change seule.

Étapes : épreuve 830 ou 821, laisser la préparation de 5 minutes aller à son terme, toucher « Passer cette attente » 60 ms ou 250 ms après la fin de la préparation, « chargez » venant de s'afficher (le toucher d'un tireur qui voulait passer la fin de la préparation).

- Attendu : on reste au chargement, une minute.
- Observé : le chargement est passé. Épreuve 830 : étape 3, « tirez », 179,7 s. Épreuve 821 : étape 3, « attention », 6,7 s, donc « tirez » sept secondes plus tard. 4 fois sur 4.
- Avec le code du troisième passage, la garde repartait à chaque étape (c'est ce qui causait C3-D5). Je n'ai pas rejoué ce geste sur ce code.

Gravité mineure : la fenêtre est d'un tiers de seconde toutes les cinq minutes, et « Pause » rattrape. Mais l'effet est celui de C2-D1 (une minute de chargement sautée sans l'avoir voulu), par un autre chemin. « Pause » et « Arrêter » n'ont pas ce souci : touchés à cet instant, ils font ce que le tireur visait.

Fichiers : `c4-lot5-nouveau.py` partie c, `c4-lot5-c-sortie.txt`.

### C4-D3 (mineur, nouveau) : photo, le second rond d'un doublé touché vite n'est pas retiré

C'est la limite de la correction de C3-D3.

Étapes : « Analyser une photo », photo d'essai avec doublés, cible C50. Retirer d'abord un rond ailleurs. Puis toucher l'un après l'autre les deux ronds les plus proches (4,7 points d'écart à l'écran).

- À 144, 254 et 328 ms d'écart : un seul rond retiré, 3 fois sur 3. Le second toucher est ignoré sans aucun signe. Un toucher de plus, une demi-seconde après, retire le second.
- À 395 et 500 ms d'écart : les deux sont retirés.
- Même endroit touché quatre fois, un toucher toutes les 300 ms : seul le premier compte. Chaque toucher ignoré relance le tiers de seconde.

La règle annoncée dit les deux à la fois : « moins de 12 points d'écart, dans le tiers de seconde : ignoré » et « deux touchers rapides sur deux trous voisins restent pris ». Pour un doublé, c'est la première qui l'emporte. Mon propre script de non-régression s'y est pris (voir le tableau de C4-1).

Gravité mineure : rien n'est perdu, le tireur retouche. Mais rien ne lui dit que son toucher n'a pas compté.

Fichiers : `c4-lot7-photo-ronds-proches.py`, `c4-lot5-nouveau.py` partie b, `c4-rejoue-p4-voisin-premier-essai-cadence-rapide-sortie.txt`.

## C4-6. Non-régression

| Domaine | Résultat |
|---|---|
| Épreuve 830 en entier | 11 sur 11. 23 étapes conformes à ma lecture du règlement, 17 durées mesurées à l'écran, écart le plus grand 97 ms, vert seulement pendant « tirez », 29 bips lancés. 9 gongs sur 20 et 87 de précision : 132 sur 200. Stock 100 → 65. Console vide, aucune requête extérieure. |
| Tir simulé | Annuler, terminer, quitter, garder : 6 comparaisons un toucher contre deux, toutes égales. 6 coups dont 1 défait : 5 impacts, 67 mm, 44 sur 50, égal à mon recalcul. |
| Tir à la caméra (film injecté) | Cible trouvée seule, 3 impacts à 1,00 mm au plus de la vérité du film, résultat égal à mon recalcul, stock, série interrompue, refus de caméra : 15 sur 15 après reprise de B44. |
| Photo | Ajout, retrait, « Annuler », doublé le plus probable, validation : 12 → 10 → 11 → 12 → 13, résultat 13. Trou voisin : 4 sur 4, constats identiques au second contrôle (tache encore désignée dans 5 cas sur 36, 0 où le voisin est bien séparé). |
| Minuteur | C2-D1, C2-D2 (a) à (d), touchers voulus, étapes courtes, clavier : voir C4-3. |
| Passage bêta 4 vers bêta 5, hors ligne | 22 sur 22. Bêta 5 reçue en deux ouvertures, base restée en version 1, données identiques ligne pour ligne, page restée ouverte en bêta 4 encore utilisable, 32 entrées gardées, appli ouverte sans réseau. |
| Tests du code | 155 sur 155. |

## C4-7. Non lancé, et à vérifier

Non lancé :

- **« Recadrer » pendant un tir.** Mon film d'essai montre une cible qui ne bouge pas : le bouton n'apparaît jamais. Je n'ai rien pour le déclencher.
- **Ancienneté de C4-D1.** Non rejoué sur le code du troisième passage.
- **Suite navigateur de l'équipe et banc.** Consigne.
- **Tout ce qui demande un téléphone.**

À vérifier, non retenu comme défaut :

- Écran du direct : le voile ne se pose qu'après l'ouverture de la caméra. Sans conséquence avec le film injecté. À revoir si la caméra d'un téléphone met plus d'un tiers de seconde à s'ouvrir, ou demande l'autorisation.
- « Arrêter » touché dans le dernier dixième de seconde du « tirez » : l'arrêt reste armé sur le « stop » qui suit, et « Confirmer l'arrêt » s'affiche 45 à 56 points plus bas que là où « Arrêter » a été touché. Conforme à la règle annoncée, 6 sur 6. Je le note parce que le bouton armé change de place.
- Le toucher ignoré (voile, filtre de la photo) ne laisse toujours aucun signe.

À ajouter aux essais terrain :

- Le tiers de seconde avec un vrai doigt : un doigt qui rebondit est-il bien filtré, un toucher voulu est-il perdu ?
- « Tirer en direct » touché deux fois pendant que la vraie caméra s'ouvre.
- Photo : retirer les deux ronds d'un doublé au doigt.
- Petit iPhone avec le texte agrandi : la nouvelle étape remonte-t-elle bien en haut ?

## C4-8. Avis sur la mise en ligne

Pour ce que j'ai pu contrôler, la bêta 5 peut être mise en ligne. Tout ce que le troisième contrôle avait trouvé est corrigé, la garde étendue à tous les écrans ne casse rien de ce que j'ai cherché, et l'épreuve 830 se déroule juste de bout en bout.

Les trois défauts de ce passage sont mineurs. Aucun ne touche le chronométrage, les scores ni les séries gardées. C4-D2 est celui que je corrigerais en premier, parce qu'il fait arriver « tirez » plus tôt que le tireur ne l'attend.

Confiance : forte sur les corrections, chaque geste ayant été rejoué 3 à 12 fois ; faible sur l'usage réel, puisque rien n'a été vu sur un iPhone. La décision revient au propriétaire.

## C4-9. Serveurs et fichiers

- Serveur du coordinateur, port 8090, processus 3985 : utilisé, intact, toujours en marche.
- Lancé par moi puis arrêté par son numéro : port 8097 (processus 7344). Aucun navigateur à moi ne traîne.
- Vu à la fin, pas à moi, laissé tel quel : le processus 10187, une attente de dix minutes suivie d'une lecture de ce rapport.
- Écrit : ce chapitre, et 79 fichiers préfixés `c4-` dans `essais/contre-essai-1.0.0-beta.5/`. Les fichiers des trois premiers passages n'ont pas été touchés.
- Gardés tels quels : la sortie du lot 5 qui a planté sur ma cadence de tir (`c4-lot5-a-sortie-premier-essai-plante.txt`) et celle du trou voisin joué trop vite.

# Cinquième contrôle

30 décembre 2026, de 0 h 13 à 0 h 35 (temps universel). Même version (1.0.0-beta.5), toujours locale, après correction des trois défauts mineurs du quatrième contrôle. Je n'ai pas vu ces corrections s'écrire. Contrôle limité à ces trois points et à ce que leur correction peut casser. J'ai dépassé les quinze minutes visées : mes scripts ont planté quatre fois sur mes propres erreurs, et un toucher perdu a demandé trois sondes.

**Rien n'a été vu sur un vrai téléphone.** Chromium piloté, 390 × 844 et 320 × 568, vrais touchers aux coordonnées de l'écran, clavier simulé, horloge pilotée ou réelle selon le lot. Aucun son entendu.

## C5-1. Bilan

| | Nombre |
|---|---|
| Contrôles joués | 175 |
| Réussis | 165 |
| Échecs réels reproduits | 0 |
| Échec non reproduit, classé « à vérifier » | 1 |
| Attendus faux de mon côté, refaits | 2 |
| Constats (mesures sans attendu) | 7 |

- Défaut nouveau : aucun.
- C4-D1, C4-D2, C4-D3 : corrigés tous les trois.
- C2-D1, C2-D2 (d) et C3-D5 tiennent.

Les deux attendus faux :

| Lot | Contrôle | Pourquoi | Refait |
|---|---|---|---|
| 6 | C2-D2 (d) à 320 × 568, toucher « à 330 ms » | parti 349 ms après que mon script a vu le « stop », donc après le tiers de seconde | lot 6c, délai mesuré dans la page : ignoré à 248, 254, 283, 291, 304 et 315 ms, 6 sur 6 |
| 3f | étapes d'une seconde, « Pause » 9 sur 10 | le dixième toucher part 284 ms après mon propre « Reprendre » : les boutons viennent de changer, la garde est annoncée | sondes : voir C3-D5 ci-dessous |

## C5-2. Code contrôlé

- `app/` conforme à `/tmp/empreintes-beta5-avant-testeur-5.txt` au début et à la fin (32 fichiers, 0 écart). Le serveur du coordinateur sert les mêmes fichiers.
- Les trois fichiers annoncés ont changé depuis mon quatrième passage, et eux seuls : `js/app.js` (la répétition d'Entrée est retenue partout, sauf sur moins et plus), `js/ecran-minuteur.js` (la garde repart à chaque étape qu'on peut passer), `js/ecran-photo.js` (une ligne déplacée).
- Rien n'a changé dans `app/` pendant mon passage.
- Hors de `app/` : `essais/ecrire_preuve.py` a été modifié à 0 h 13, pas par moi.

## C5-3. Verdict

| Point | Verdict | Preuve |
|---|---|---|
| C4-D1, Entrée tenue sur un bouton qui ouvre une feuille | **corrigé** | « Ajouter une séance », Entrée tenue jusqu'à 1, 2 et 5 répétitions, puis 1,5 s : la feuille reste ouverte, aucune séance, 4 sur 4. « Ajouter une arme », « Ajouter un lot », « Nouveau programme » : rien d'enregistré, aucun message d'erreur. Ligne d'une arme, ligne d'une séance : la fiche reste ouverte, inchangée. Ligne de l'épreuve 830 : la feuille, pas de départ. |
| Entrée frappée normalement | **marche toujours** | 12 sur 12. Bouton activé par Entrée et par Espace. Formulaire validé par Entrée dans un champ : arme, lot, séance, une fiche chacun. Fiche corrigée puis validée par Entrée. Onglet. « Démarrer l'épreuve ». « Passer cette attente » deux fois à 450 ms d'écart : deux étapes passées. « Garder ce match ». |
| Moins et plus se répètent | **oui** | Photo, « Un coup de plus » tenu 1 s : 10 → 24. Résultat d'un match, « plus » tenu 1 s : 2 → 10 gongs. |
| C4-D2, « Passer » juste après la fin de la préparation | **corrigé** | Épreuves 830 et 821, toucher 60 et 250 ms après la fin de la préparation arrivée à son terme, deux essais chacun : on reste au chargement, 59,4 à 59,6 s, 8 sur 8. Une fois « chargez » affiché : ignoré de 33 à 309 ms (6 sur 6), pris de 418 à 518 ms (4 sur 4, voulu). Le voile est parti une demi-seconde après. |
| C4-D3, photo, même endroit à rythme régulier | **corrigé** | Un toucher toutes les 300 ms, quatre fois : le premier et le troisième comptent. Toutes les 150 ms, six fois : le premier et le quatrième. Toutes les 400 ms, trois fois : les trois. |
| Limite du doublé, écrite au plan | **inchangée, et écrite** | Deux ronds à 4,7 points : un seul retiré à 147, 244 et 337 ms d'écart, les deux à 389 et 492 ms. La ligne MD69 est dans `docs/plan_action_correctives.md`. |
| C2-D1 tient-il ? | **oui** | « Passer cette attente » deux fois (collé, 150 ms, 300 ms), épreuves 830 et 821 : chargement, une minute entière, 6 sur 6. Second toucher voulu à 400 ms : pris, 2 sur 2. Au clavier : 8 sur 8, touche tenue 4 sur 4. |
| C2-D2 (d) tient-il ? | **oui** | Toucher visant « Pause » ou « Arrêter » après l'affichage du « stop », aux deux tailles : rien de coché, validé, mis en pause ni armé, 11 sur 12 au lot 6, le douzième étant mon toucher tardif ; 6 sur 6 à la reprise. Dans les derniers instants du « tirez » : pause prise sur « tirez », arrêt armé qui tient, 12 sur 12. |
| C3-D5 tient-il ? | **oui** | Étapes de 2 et 3 s : « Pause » 10 sur 10. Étapes de 1 s, aucun bouton ne venant de changer : 59 touchers pris sur 60 (15 sur 16 au hasard, 24 sur 24 de 0 à 950 ms après un changement d'étape, 20 sur 20 dans les 40 derniers millièmes). « Arrêter » puis « Confirmer l'arrêt » du premier coup à 1, 2 et 3 s. Épreuves : arrêt armé 1,2 s avant la fin de la préparation, confirmé 0,6 s après l'arrivée de « chargez », du premier coup, 2 sur 2. |

## C5-4. Ce que ces corrections cassent

Rien de ce que j'ai cherché.

- **Épreuve 830 en entier** : 11 sur 11. 23 étapes, écart le plus grand 94 ms, vert seulement pendant « tirez », 132 sur 200, stock 100 → 65, console vide.
- **Photo corrigée de bout en bout** : un rond retiré, deux impacts ajoutés, « Annuler », doublé le plus probable, validation : 12 → 11 → 12 → 13 → 12 → 13, une série, 13 impacts en base.
- **C3-D3 tient** : endroit libre touché deux fois (collé, 150 ms, 300 ms), un seul impact ajouté.
- **Clavier du minuteur** : 36 sur 36.
- **Touchers voulus** : « Pause » 416 et 515 ms après « tirez », pris ; « Pause » 409 et 422 ms après « chargez » arrivé seul, pris.

## C5-5. À vérifier, constats, non lancé

À vérifier, non retenu comme défaut :

- **Un toucher sur « Pause » perdu sur 60**, étapes d'une seconde : posé 997 ms après le début de l'étape, sans voile, sans bouton qui vienne de changer. Je ne l'ai pas reproduit en 44 touchers visés, dont 20 autour de cet instant. D'autres lots tournaient sur la machine au même moment. Je ne sais pas l'expliquer.

Constats :

- Avec la nouvelle règle, « Pause » touché 104 et 116 ms après l'arrivée seule de « chargez » est ignoré, 2 sur 2. C'est la règle annoncée. Dans les épreuves 830 et 821, cela n'arrive qu'une fois par match, à la fin de la préparation : les autres chargements viennent après « Série suivante ».
- À 320 × 568, un toucher à l'ancienne place de « Pause », 416 ms après l'affichage du « stop », coche un gong (le troisième). Rien n'est validé. Ce n'est pas nouveau : la garde dure un tiers de seconde.
- Entrée tenue sur « Confirmer la suppression » d'un match le supprime : c'est le premier appui, sur un bouton déjà armé.

Non lancé :

- « Recadrer » pendant un tir : même raison qu'au quatrième contrôle, mon film montre une cible fixe.
- Passage de la bêta 4, tir à la caméra, trou voisin, tour complet des doubles touchers : hors du cadre demandé. `c5-lot3-ailleurs.py` est préparé, pas lancé.
- `npm test`, suite navigateur de l'équipe, banc : non relancés par moi cette fois.
- Tout ce qui demande un téléphone. La liste d'essais terrain de C4-7 reste valable.

Mes plantages, sorties gardées : lot 9 deux fois (je lisais un champ que la fiche d'un lot n'a pas, puis je remplissais une précision que l'épreuve 821 n'a pas), lot 2 de l'épreuve 830 (j'attendais un second chargement arrivé seul, il n'y en a pas), première sonde (un programme de 80 tours, refusé). Aucun n'a coûté de résultat : chaque script a été relancé en entier.

## C5-6. Avis sur la mise en ligne

Pour ce que j'ai pu contrôler, la bêta 5 peut être mise en ligne. Les trois défauts du quatrième contrôle sont corrigés, les trois règles à revérifier tiennent, et l'épreuve 830 comme la photo se déroulent juste.

Confiance : forte sur ces trois points ; faible sur l'usage réel, puisque rien n'a été vu sur un iPhone. Le toucher perdu sur 60 ne change pas mon avis, mais je ne peux pas l'écarter. La décision revient au propriétaire.

## C5-7. Serveurs et fichiers

- Serveur du coordinateur, port 8090, processus 3985 : utilisé, intact, toujours en marche.
- Aucun serveur lancé par moi cette fois. Aucun navigateur à moi ne traîne.
- Vu à la fin, pas à moi, laissé tel quel : le processus 2572, une attente de huit minutes suivie d'une lecture de ce rapport.
- Écrit : ce chapitre, et 64 fichiers préfixés `c5-` dans `essais/contre-essai-1.0.0-beta.5/`. Les fichiers des quatre premiers passages n'ont pas été touchés.
