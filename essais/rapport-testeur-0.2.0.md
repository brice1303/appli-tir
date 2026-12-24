# Rapport du contre-essai indépendant — Appli Tir 0.2.0

- Date : 24/12/2026 (UTC). Version testée : 0.2.0 (lue dans `package.json`), servie sur `http://127.0.0.1:8080/index.html`.
- Lancé, l'un après l'autre, jamais en parallèle : les trois scripts du premier testeur (`r2_ui.py`, `r2_comptage.py`, `r2_graines.py`), copiés dans `/tmp/contre-essai2/` avec seulement les chemins de sortie changés ; puis deux scripts à moi (`mon_essai.py` : points 3a, 3b et recherche libre ; `extra.py` : quatre vérifications complémentaires) et un passage isolé (`x_graine5_500ms.txt`).
- Seule retouche d'un script du premier testeur : l'essai d11 de `r2_ui.py` butait sur « Terminer la série », masqué exprès pendant la saisie de l'échelle ; je l'ai fait passer par « Arrêter » et relancé seul (`r2_ui_d11.txt`). L'appli n'a pas été touchée.
- Navigateur : Chromium sans écran piloté par Playwright (Python), format téléphone 390 × 844, tactile, sauf mention contraire.
- Durée des essais : de 06:43:55 à 06:55:35 UTC, soit 11 min 40 s d'horloge, dont environ 10 min 30 s de passages (limite : 12 min).
- Erreurs console et exceptions : aucune. Les 49 journaux relevés par les scripts sont vides.
- Je n'ai ni lu ni lancé `essais/navigateur/test_appli.py`. Aucun fichier du projet modifié, hors ce rapport. Le serveur local n'a pas été arrêté.
- Tout vient de la cible simulée (ou de la caméra factice de Chromium) : rien ici ne vaut pour une vraie caméra ni pour un vrai téléphone.
- Sorties et captures : `/tmp/contre-essai2/` (`r2_ui.txt`, `r2_ui.json`, `r2_ui_d11.txt`, `r2_comptage.txt`, `r2_graines.txt`, `mon_essai.txt`, `mon_essai.json`, `extra.txt`, `x_graine5_500ms.txt`, captures `R2_*.png`, `M_*.png`, `X_*.png`).

## Bilan

| Verdict | Défauts (25) | Soupçons (7) | Total |
| --- | --- | --- | --- |
| corrigé | 21 | 4 | 25 |
| partiellement corrigé | 4 (n° 1, 9, 22, 25) | 1 (S1) | 5 |
| non corrigé | 0 | 0 | 0 |
| non revérifié | 0 | 2 (S2, S5) | 2 |

Points 3a et 3b : conformes tous les deux. Nouveaux défauts : 4 (1 gênant, 3 mineurs).

## 1. Verdicts sur les 25 défauts de la 0.1.0

| N° | Défaut | Ce que j'ai refait | Observé | Verdict |
| --- | --- | --- | --- | --- |
| 1 | Tirs manqués à 2 tirs par seconde | `?tirs=12&intervalle=500` : graine 3 cinq fois, graines 2, 4, 5, 6, 8, 9, 10, 11, puis graine 5 une fois de plus ; `?tirs=10&intervalle=150&graine=5` trois fois | À 500 ms : 12 comptés sur 12 aux 14 passages, 0 manqué, 0 en trop (0.1.0 : 10, 11, 10, 11, 10). À 150 ms : 9 sur 10 aux 3 passages, comme en 0.1.0. Aux 2 passages où je l'ai identifié, le manqué est le tir n° 5, en (288,7 ; 276,5), tiré 150 ms après le n° 4 situé à 16,2 px (8,1 mm). Les trous font 11,2 px de diamètre : 2,5 mm séparent leurs bords, ils ne se touchent pas. Ce même tir n° 5 est compté à 500 ms | partiellement corrigé |
| 2 | Impact en trop, impossible à retirer s'il n'est pas le dernier | `?tirs=30&intervalle=700`, graines 3, 1 et 7 ; puis retrait du tir n° 15 par la bande, attente 4,5 s, fiche | 30 comptés sur 30 aux 3 passages, 0 en trop ; 0 en trop aussi sur les 17 autres séries de comptage. Retrait : bouton « Retirer le tir n° 15 », puis 29 impacts, le 15 parti, « Tir n° 15 retiré. Les suivants sont renumérotés. », dernière puce « 29 », trou non recompté 4,5 s après, fiche « 29 ». Réserve : l'impact en trop était intermittent (2 séries sur une vingtaine en 0.1.0) ; 20 séries sans lui ne prouvent pas qu'il a disparu | corrigé |
| 3 | Paysage : image de 60 × 60 px | Écran 844 × 390, cible simulée, échelle, centre, série de 4 tirs | Cadre de 326 × 326 px (de 73 à 399 px), 4 comptés sur 4, compteur et « Terminer la série » visibles, page large de 844 px sans débordement | corrigé |
| 4 | Consigne de pointage qui recouvre le haut de l'image | « Ajouter un impact », appuis à 6, 20, 40 et 60 px du haut de l'image | Consigne sous l'image (de 390 à 434 px, image de 0 à 390). Les 4 appuis posent un impact (y lus : 6,2 ; 19,7 ; 40,6 ; 60,3). Le message temporaire reste en haut (10 à 62 px) mais laisse passer les appuis | corrigé |
| 5 | Notes tapées après l'enregistrement perdues | Enregistrer, taper une note, réenregistrer, ouvrir le détail | Bouton devenu « Enregistrer les changements », actif ; note stockée « Note après coup » ; 1 seule série ; détail : « Notes : Note après coup » | corrigé |
| 6 | Rechargement en pleine série : tout est perdu | Série avec échelle, 3 impacts, rechargement, reprise, enregistrement | Accueil : « Une série du 24/12 06:44 n'a pas été enregistrée : 3 tirs. » Après « Reprendre » : fiche, 3 impacts identiques, échelle gardée (0,5015). Enregistrée : 1 série de 3 impacts, plus de reprise proposée ensuite. Voir pourtant le nouveau défaut N1 | corrigé |
| 7 | Double appui sur « Supprimer » supprime sans confirmation | Double appui rapide, puis second appui 0,9 s plus tard | Après le double appui : toujours 1 série, bouton « Confirmer la suppression définitive ». Après l'appui lent : 0 série, « Série supprimée. » | corrigé |
| 8 | Très grande distance d'échelle : appli figée | Saisie de 999999999999, 1000000, 100000, 10000, 2000, puis fiche | Les quatre premières refusées : « Distance trop grande : 2000 mm au plus entre les deux repères. » 2000 acceptée (10,03 mm/px) ; fiche en 0,09 s, 7 cercles, page de 390 px | corrigé |
| 9 | 320 × 568 : outils et image ne tiennent pas ensemble | Écran 320 × 568 : cadrage au repos, appui sur « Étalonner l'échelle », deux repères, série de 3 tirs | Série : image, compteur, 4 outils et « Terminer la série » tous visibles sans défiler (page de 568 px). Cadrage, une fois défilé : l'image reste épinglée en haut (180 × 180 px, visible à 100 %), consigne dessous, outils et formulaire visibles. Reste, en cadrage au repos : « Étalonner l'échelle » et « Pointer le centre » (de 433 à 489 px) sont sous « Prendre la référence » (de 438 à 496 px), seuls leurs 5 px du haut dépassent ; il faut faire défiler de 175 px (page de 750 px) | partiellement corrigé |
| 10 | Double appui « même cible » : série aussitôt terminée | Série enregistrée, double appui rapide sur « Nouvelle série, même cible » | 0,3 s après : phase « reference » ; 2,5 s après : phase « serie », 0 impact (série ouverte, pas terminée) | corrigé |
| 11 | Formulaire d'échelle périmé, message d'erreur brut | Formulaire ouvert, « Arrêter », relance (en cadrage puis en série) ; puis état périmé forcé par programme et « Valider » | Formulaire refermé dans les deux cas. État forcé : « Les repères ont été effacés : recommence l'étalonnage. », aucune exception. L'ancien chemin par « Terminer la série » n'existe plus (bouton masqué pendant la saisie) | corrigé |
| 12 | Virgule décimale perdue hors navigateur français | Chromium en anglais (`navigator.language` = en-US) : « 12,5 » dans l'échelle, « 0,25 » dans le clic, « 12,5 » dans la distance ; mêmes saisies en français | En anglais : 12,5 → 0,0627 mm/px (attendu 0,0627 ; une virgule perdue aurait donné 0,627) ; clic 0,25 → 0,25 ; distance 12,5 → 12,5. En français : mêmes valeurs, et 62,25 → 0,3122 | corrigé |
| 13 | Bornes des champs non respectées | Réglages : clic −1 et vide, distance 99999999, 0, −25, vide, diamètre 500 ; échelle 62,25 | Clic −1, distance 99999999 / 0 / −25, diamètre 500 : refusés avec message chiffré (« La distance de tir doit être un nombre entre 1 et 1000 m. Valeur refusée : « 99999999 ». »), ancienne valeur gardée. Vide : « … n'est plus renseignée : la correction en clics ne sera pas calculée. » 62,25 acceptée | corrigé |
| 14 | Texte « pour le coach » incomplet, point décimal | Série de 5 tirs avec échelle et centre, lecture du texte, copie, recalcul indépendant | Texte : « Dispersion maximale : 56,5 mm », « Écart au centre : 16,8 mm », « Correction de lunette : 9 clics vers la gauche, 3 clics vers le haut ». Virgules partout. Recalcul : 56,5 / 20,9 / 16,8, 9 à gauche, 3 en haut. Copie identique | corrigé |
| 15 | Trous apparus pendant la fiche comptés dans la série suivante | 8 tirs programmés, fin après 3, attente des 5 autres, « même cible », 8 nouveaux tirs | Message « Nouvelle référence prise : les trous déjà là ne seront pas comptés. » Série 2 : 0 impact avant son premier tir, puis 8 comptés pour 8 programmés, 0 manqué, 0 hors programme | corrigé |
| 16 | Série non enregistrée abandonnée sans avertissement | Fiche non enregistrée : double appui puis appui lent sur « même cible » ; un appui sur « Changer de cible » | « Même cible », double appui : reste sur la fiche, bouton « Série non enregistrée : l'abandonner ? », 3 impacts gardés ; second appui lent : nouvelle référence. « Changer de cible », un appui : reste sur la fiche, même demande de confirmation | corrigé |
| 17 | Entrée invalide du stockage : onglet Séries bloqué | Stockage avec `null`, 42, texte, objets incomplets et 1 série valide ; puis nouvelle série enregistrée | Liste : la série valide seule (« 01/12/2026 10:00, 2 tirs, dispersion 47,8 px »), détail lisible ; enregistrement : « Série enregistrée », 2 séries ; aucune exception | corrigé |
| 18 | Caméra : « Changer de cible » garde échelle et centre | Caméra factice, échelle et centre, série, fiche, « Changer de cible » | Avant : 0,508 mm/px et centre (960 ; 542). Après : échelle et centre vides, « Nouvelle cible : l'échelle et le centre sont à refaire. » | corrigé |
| 19 | Message d'erreur caméra en anglais brut | Caméra sans interface d'autorisation | « La caméra n'a pas pu démarrer. Ferme les autres applis qui l'utilisent, recharge la page, puis réessaie. Tu peux essayer l'appli sur une cible simulée en attendant. » | corrigé |
| 20 | Trois zones de texte sans étiquette | Recherche des champs sans étiquette | Aucun champ sans étiquette (liste vide) | corrigé |
| 21 | Contraste blanc sur rose insuffisant (3,5) | Couleurs de la puce du dernier tir et des numéros du tracé | Puce : noir sur rose (255, 46, 136), rapport 6 pour 1 ; numéros du tracé en noir | corrigé |
| 22 | Clavier : pointage impossible, focus perdu, compteur muet | Parcours au clavier : cible simulée, échelle, centre et deux ajouts pointés aux flèches, référence, fin, enregistrement, détail ; flèches sur l'image en cadrage pour déplacer la zone | Échelle : repères (240 ; 240) et (336 ; 240), 48 mm → 0,5. Centre posé en (312 ; 240). Deux impacts ajoutés, « 2 tirs ». Focus gardé après cible simulée, référence, fin (titre), enregistrement, détail (titre). Compteur en `aria-live="polite"`. Reste : la zone ne se déplace pas au clavier (6 flèches à droite, 3 en bas : zone inchangée, 96 ; 96 ; 288), seule sa taille se règle. Deux pertes de focus sur les fonctions nouvelles : voir N2 | partiellement corrigé |
| 23 | Détail d'une série ouvert hors de l'écran | 60 séries, liste défilée de 3 524 px, ouverture de la dernière | Page ramenée en haut (défilement 0), titre du détail visible, notes visibles | corrigé |
| 24 | Appui perdu juste après un glissement rapide de la zone | Glissement rapide du cadre (appuis synthétiques), « Prendre la référence » 0 ms et 300 ms après | Zone déplacée (192 ; 192 ; 288), phase « reference » dans les deux cas : appui pris | corrigé |
| 25 | Petits défauts d'affichage (aide sous le bouton, etc.) | Série en 390 × 844, échelle 0,0625, détail d'une série avec notes, captures en paysage et fiche de 29 tirs | Plus de texte d'aide sous le bouton principal (page de 844 px, sans défilement). Échelle affichée avec 3 décimales (« 0,062 mm »). Notes lisibles dans le détail. Fiche de 29 tirs lisible. Reste : sur un groupement serré, les numéros se recouvrent encore sur l'image (`R2_paysage_serie.png` : le 1 à moitié caché par le 3) | partiellement corrigé |

Sur le défaut 1 : la limite annoncée parle de deux trous « qui se touchent » tirés à moins de 0,4 s d'écart. Ici ils sont tirés à 0,15 s mais séparés de 2,5 mm. Si cet écart est jugé couvert par la limite annoncée, le défaut 1 passe à « corrigé » ; sinon c'est la limite annoncée qui est à élargir, ou le détecteur à resserrer.

## 2. Verdicts sur les 7 soupçons

| N° | Soupçon | Ce que j'ai refait | Observé | Verdict |
| --- | --- | --- | --- | --- |
| S1 | Tirs manqués à 500 ms causés par la fusion de trous voisins | 14 séries à 500 ms ; à graine 5, les mêmes positions à 150 ms et à 500 ms | Plus aucun manqué à 500 ms (168 tirs). Mais la fusion existe toujours à cadence plus serrée : les tirs 4 et 5 de la graine 5, distants de 8,1 mm, font 2 impacts à 500 ms et 1 seul à 150 ms | partiellement corrigé |
| S2 | Impact en trop causé par la secousse du tir | Aucun essai de la cause ; relevé des impacts en trop sur toutes les séries | 0 impact en trop sur 20 séries de comptage. Symptôme non reproduit, cause ni confirmée ni écartée | non revérifié |
| S3 | `?graine=N` ne fige pas la position des tirs | Positions de la vérité terrain sur 5 passages à `graine=3` et 3 passages à `graine=5` | Identiques à chaque passage : graine 3 → (301,85 ; 264,44), (278,99 ; 220,88), (321,25 ; 263,17) ; graine 5 → tir n° 5 en (288,7 ; 276,5) à 150 ms comme à 500 ms | corrigé |
| S4 | Tirer la page vers le bas la recharge (perte de la série) | Lecture du style appliqué ; rechargement en pleine série (défaut 6) | `overscroll-behavior-y: contain` sur `html` et `body` ; et un rechargement ne perd plus la série (reprise proposée). Le geste réel sur un téléphone n'a pas été essayé | corrigé |
| S5 | Gommettes collées entre deux séries comptées comme impacts | Pas de scène de caméra avec gommettes ; seul l'équivalent simulé du défaut 15 | En simulation, les trous apparus entre deux séries ne sont plus comptés (0 hors programme). Rien d'observé en caméra | non revérifié |
| S6 | Champ de distance sans focus après le second repère | Deux repères au doigt, puis frappe directe de « 50 » et Entrée ; refait en 320 × 568 et 844 × 390 | Focus sur « echelle-mm » à chaque fois ; la frappe règle l'échelle (0,5015 mm/px) | corrigé |
| S7 | Stockage plein : message trompeur, séries invisibles | Stockage rempli à ras, ouverture, série, enregistrement | La série déjà enregistrée reste visible (1). À l'enregistrement : « La série n'a pas pu être enregistrée : le stockage du navigateur est plein ou bloqué. Copie le texte pour le coach afin de ne pas la perdre. », bouton resté « Enregistrer la série » | corrigé |

## 3. Points vérifiés par mon propre script

### 3a. Écran 320 × 568 : champ de distance et « Valider l'échelle » touchables — conforme

Refait deux fois, en cadrage puis en pleine série (2 impacts), avec des appuis aux coordonnées brutes de l'écran, sans défilement par l'outil. Les relevés sont les mêmes dans les deux cas.

| Relevé | Valeur |
| --- | --- |
| Image après l'appui sur « Étalonner l'échelle » | de 0 à 180 px, visible à 100 % |
| Champ `#echelle-mm` | de 380 à 428 px, dans l'écran |
| `elementFromPoint` au centre du champ (160 ; 404) et à ses 4 coins | `echelle-mm` aux 5 points |
| Bouton « Valider l'échelle » | de 444 à 492 px ; la barre d'onglets commence à 506 px |
| `elementFromPoint` au centre du bouton (101 ; 468) et à ses 4 coins | `echelle-valider` aux 5 points |
| Focus après le second repère, puis après l'appui sur le champ | `echelle-mm` les deux fois |
| Saisie de 100, appui sur « Valider » | 0,5000 mm/px pour 0,5000 attendu (100 mm sur 200,0 px) ; « Échelle réglée : 1 pixel = 0,50 mm. » ; formulaire refermé |
| Bouton principal | masqué pendant la saisie (voulu), de retour et touchable après |
| En série | 2 impacts avant et après, phase « serie » |

Même relevé en paysage 844 × 390 : champ de 186 à 234 px, bouton de 250 à 298 px, onglets à 328 px, 0,4993 pour 0,4993 attendu.
Limite : le clavier à l'écran d'un vrai téléphone n'existe pas ici ; je ne sais pas si le champ reste visible quand il s'ouvre.

### 3b. Clavier : focus après la référence et après l'enregistrement — conforme

Parcours fait deux fois, avec Entrée puis avec Espace, en atteignant chaque bouton par Tab. Mêmes relevés les deux fois.

| Moment | `document.activeElement` |
| --- | --- |
| Après la prise de référence : à l'ouverture de la série, puis 0,3 s, 1 s et 2 s après | `btn-principal` aux 4 relevés |
| Après « Enregistrer la série » : 50 ms, 0,3 s, 1,5 s et 3,2 s après | `btn-copier` aux 4 relevés ; Tab suivant : « Voir le texte copié » |

À savoir : pendant la seconde que dure la prise de référence, le bouton est désactivé et le focus est sur BODY ; il revient sur le bouton à l'ouverture de la série.

## 4. Nouveaux défauts

### N1 — Gênant. Une série à reprendre est écrasée sans avertissement dès qu'on en commence une autre

- Étapes : série de 5 impacts non enregistrée, avec une note ; recharger la page. L'accueil propose « Reprendre cette série » (« … 5 tirs »). Sans y toucher, appuyer sur « Essayer sur une cible simulée », prendre la référence, attendre 2 tirs.
- Observé : passage direct au cadrage, sans message. Le brouillon stocké contient encore 5 impacts au cadrage, puis 2 impacts et plus de note dès les tirs de la nouvelle série : les 5 tirs ne sont plus récupérables.
- Attendu : la même confirmation en deux temps que pour « Effacer cette série », ou l'ancienne série gardée.
- Pourquoi gênant : « Reprendre » n'ouvre que la fiche (boutons « Enregistrer » et « Revenir à l'accueil »). Le tireur qui veut continuer à tirer après un rechargement accidentel appuiera sur « Ouvrir la caméra », et perdra ses tirs. Essayé avec la cible simulée seulement, pas avec la caméra.
- Preuve : `mon_essai.txt`, essai `libre_reprise` (clés `brouillon_en_attente`, `brouillon_apres_cadrage`, `brouillon_apres_tirs_de_la_nouvelle`).

### N2 — Mineur. Deux pertes de focus au clavier sur les fonctions nouvelles

- a. Après « Valider l'échelle » (Entrée dans le champ, ou appui sur le bouton) : focus sur BODY. Vu en 390 × 844, 320 × 568 et 844 × 390. Un Tab mène ensuite à « Prendre la référence ».
- b. Après le choix d'un tir dans la bande avec Entrée : le bouton devient bien « Retirer le tir n° 1 », mais le focus tombe sur BODY.
- Attendu : focus gardé sur un élément utile (le bouton « Étalonner l'échelle » ou le bouton principal ; la puce choisie ou « Retirer le tir »).
- Preuve : `mon_essai.txt` (`p3b_clavier_avec_echelle`), `extra.txt` (`x_d22_clavier_centre_ajout_zone`).

### N3 — Mineur. Distance décimale écrite avec un point

- Étapes : Réglages, clic 0,25, distance 12,5.
- Observé : « Un clic déplace l'impact de 0,91 mm à 12.5 m. » Attendu : « 12,5 m ».
- Relevé dans un Chromium en anglais ; le « 0,91 » de la même phrase montre que l'écriture ne dépend pas de la langue du navigateur. Fiche et texte pour le coach non regardés avec une distance décimale.
- Preuve : `extra.txt` (`x_d12_navigateur_anglais`).

### N4 — Mineur. Deux boutons de confirmation au libellé identique

- Étapes : fiche non enregistrée, appuyer sur « Nouvelle série, même cible », puis sur « Changer de cible ».
- Observé : les deux boutons, côte à côte, affichent « Série non enregistrée : l'abandonner ? ». Rien ne dit plus lequel relance sur la même cible et lequel change de cible.
- Attendu : un libellé qui garde le nom de l'action.
- Preuve : `mon_essai.txt` (`libre_confirmations`).

### Essais libres sans défaut

- Retrait d'un tir choisi : tir n° 2 retiré en 390 × 844 et en paysage, suivants renumérotés, sélection gardée quand un impact est ajouté entre-temps, trou non recompté 4 s après.
- Reprise : après retrait d'un tir et ajout d'un impact à la main, rechargement → « 5 tirs », mêmes impacts et mêmes marques, échelle et centre gardés ; proposition toujours là après un second rechargement ; note tapée sur la fiche reprise retrouvée après un nouveau rechargement.
- Confirmations : suppression armée sur une série, non reportée sur une autre ; « Arrêter » armé redevient « Arrêter » après 6,5 s, et un appui ensuite ne fait que réarmer.
- Saisie de l'échelle : 17 écritures essayées. Acceptées : « 1 000 », « 5. », « +50 », « 50, », « 50 » entouré d'espaces. Refusées avec message : « 1e3 », « 50 mm », « Infinity », « 1,5,2 », « 5e-1 », « 0x10 », chiffres pleine largeur, « .5 » et « 0,0000001 » (« échelle impossible »), 9999 et plus (« 2000 mm au plus »).
- Paysage 844 × 390 : pointage juste (visé 100 ; 380, lu 100,4 ; 380,7), série de 6 sur 6 sans défilement, tous les outils touchables, fiche sans débordement.

## 5. Ce que je n'ai pas pu vérifier, et pourquoi

1. Vraie caméra, vraie cible, vrai téléphone, Safari sur iPhone : seul Chromium sans écran était disponible. Le soupçon S5 (gommettes) reste donc ouvert.
2. Clavier à l'écran : il n'existe pas dans Chromium sans écran ; le point 3a prouve que rien ne recouvre le champ et le bouton, pas qu'ils restent visibles clavier ouvert.
3. Geste « tirer pour rafraîchir » (S4) : non simulable ici ; je n'ai lu que le style et vérifié la reprise après rechargement.
4. Disparition de l'impact en trop (défaut 2, soupçon S2) : 20 séries sans lui, pour un défaut qui sortait environ une fois sur dix ; il aurait fallu une centaine de séries.
5. Cadences entre 150 ms et 500 ms, et la limite annoncée de 0,4 s : non balayées, faute de temps.
6. Lecteur d'écran réel, texte agrandi, mise en arrière-plan, mise à jour du cache hors ligne, refus de l'autorisation caméra par l'utilisateur : non refaits, déjà notés « non lancés » en 0.1.0.
7. Défaut 25 : le recouvrement des numéros n'a été jugé que sur une capture, sans mesure.
8. Focus après la suppression d'une série au clavier (défaut 22) : non refait.
