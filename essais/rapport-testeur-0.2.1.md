# Rapport du contre-essai indépendant — Appli Tir 0.2.1 (version publiée)

## 1. Cadre

- Adresse testée : `https://brice1303.github.io/appli-tir/` (jamais de copie locale). HTTP 200.
- Version constatée : **0.2.1** par `window.appliTir.version`, par Réglages > Diagnostic (« Version 0.2.1 ») et par le cache du service worker (`appli-tir-0.2.1`, 14 fichiers).
- Date : 24/12/2026, passages de 08:23:57 à 08:34:46 UTC (environ 4 min 15 s de navigateur, 11 min d'horloge avec l'écriture des scripts).
- Navigateur : Chromium 158.0.8127.107 sans écran, piloté par Playwright (Python), 390 × 844, densité 2, mobile, tactile, français. Un seul navigateur à la fois.
- Scripts à moi seulement, dans `/tmp/contre-essai3/` (9 scripts `t0` à `t8`, `commun.py`, sorties `.json`, 44 captures). `essais/navigateur/test_appli.py` ni lu ni lancé. Dépôt non modifié.
- Erreurs console et exceptions de l'appli : **aucune** sur les 9 scripts. Seule ligne relevée : un « 503 » provoqué par ma propre requête témoin hors ligne (réponse voulue du service worker).
- Tout vient de la cible simulée ou de la caméra factice de Chromium : rien ici ne vaut résultat de terrain.

## 2. Verdicts D44 à D50 : 7 corrigés, 0 partiel, 0 non corrigé, 0 non lancé

| N° | Verdict | Ce que j'ai fait | Mesuré ou vu | Preuve |
| --- | --- | --- | --- | --- |
| D44 | corrigé | Série de 5 tirs non enregistrée avec note, rechargement, puis « Essayer sur une cible simulée » sans toucher à « Reprendre », référence, 2 tirs. Refait avec « Ouvrir la caméra » sans caméra, puis stockage plein | Message « La série interrompue (5 tirs) est rangée dans l'onglet Séries. » Séries : 0 → 1, 5 impacts identiques au brouillon, note « Vent de gauche Série interrompue, rangée automatiquement. », visible dans la liste et le détail. Brouillon de la nouvelle série : 2 tirs, l'ancienne toujours à 5. Stockage plein : refus, alerte « … reprends-la ou efface-la avant d'en commencer une autre », brouillon intact (5 tirs). Réserves : N7 et N8 | `t1_d44.json`, `D44_1` à `D44_5` |
| D45 | corrigé | Tout au clavier (Tab, Entrée, Espace, flèches), focus lu 50 ms, 0,3 s et 1 s après chaque action | Après « Valider l'échelle » (Entrée dans le champ, bouton + Espace, en cadrage et en série) et après « Abandonner » : `btn-echelle` aux 12 relevés, et Entrée sans bouger relance l'étalonnage. Choix des tirs 2, 3, 1 dans la bande : focus sur la puce choisie (pressée = vrai), bouton « Retirer le tir n° 2 / 3 / 1 ». Retrait jusqu'à 0 tir : focus sur « Ajouter un impact », bouton de retrait désactivé. Aucun relevé sur BODY | `t2_d45.json`, `D45_1` à `D45_3` |
| D46 | corrigé | Clic 0,25 MOA, distance 12,5 ; série avec échelle et centre ; copie ; enregistrement ; rechargement. Refait en Chromium anglais (en-US), et avec 7,25, 100,5, 25 et « 12.5 » | Réglages : « Un clic déplace l'impact de 0,91 mm à 12,5 m. » Fiche : « Un clic vaut 0,91 mm à 12,5 m. » Texte du coach : « .22 LR, 12,5 m » ; presse-papiers identique au texte. Liste des séries : « .22 LR, 12,5 m ». Aucune distance avec un point dans les 4 écrans, en français comme en anglais. À savoir : « 12.5 » tapé avec un point reste tel quel dans le champ jusqu'au rechargement (la phrase, elle, dit « 12,5 ») | `t3_d46_d47.json`, `D46_1` à `D46_3` |
| D47 | corrigé | Fiche non enregistrée : appui sur « même cible », 0,8 s, « Changer de cible », 0,8 s, « même cible ». Puis « Arrêter », « Effacer cette série », « Revenir à l'accueil », « Supprimer la série » | Libellés armés : « Abandonner cette série et en refaire une ? », « … et changer de cible ? », « … et revenir à l'accueil ? », « Abandonner la série ? », « Confirmer : effacer cette série », « Confirmer la suppression définitive ». Sur la fiche, 1 seul armé à chacun des 3 relevés, l'autre revenu à son libellé ; après les 3 appuis : toujours la fiche, 4 tirs gardés. Page de 390 px, pas de texte coupé. À savoir : « Effacer cette série » armé puis « Reprendre » le laisse armé 6 s, mais caché, sans effet visible | `t3_d46_d47.json`, `D47_1` à `D47_4` |
| D48 | corrigé | Cadrage, zone réduite à 40 % au clavier, focus sur l'image par Tab, flèches | Zone (148 ; 148 ; 192) → 6 à droite, 3 en bas : (176,8 ; 162,4), soit 4,8 px par appui ; Maj + flèche : 24 px. Butées : (0 ; 0) et (288 ; 288) pour une image de 480 px, inchangées après 200 appuis de plus. Page non défilée (0 → 0). En pointage et en série : zone inchangée. Série sur zone placée au clavier (96 ; 86,4 ; 384) : 6 comptés sur 6, écart 0,72 px. Contour de focus : 3 px rose | `t4_d48_d50.json`, `D48_1` à `D48_4` |
| D49 | corrigé (sur l'image) | Écoute de ce que la page écrit sur le calque (`fillText`), en 390 × 844, 844 × 390 et 320 × 568 : 8 impacts posés à la main dans 12 px d'écran (dont 2 au même point), le même paquet dans un coin, puis une série simulée dense (graine 3, 19 tirs affichés) | Écart minimal entre deux numéros : de 19,50 à 19,52 px aux 10 relevés, pour des pastilles de 18 px ; 0 paire à moins de 18 px. 3 captures regardées : 8 numéros lisibles en couronne. Réserves : N5 (bord de l'image) et N6 (tracé de la fiche) | `t5_d49.json`, `D49_*_A_serre_centre.png`, `D49_*_C_simulee_20.png` |
| D50 | corrigé | 320 × 568, cadrage au repos, sans défilement ; `elementFromPoint` au centre et aux 4 coins ; appuis aux coordonnées brutes. Refait repères réglés, puis avec la caméra factice (1920 × 1080) | « Étalonner l'échelle » et « Pointer le centre » : de 242 à 298 px, dans l'écran, au-dessus aux 5 points, dans les 3 cas ; défilement 0. Appuis bruts : modes « echelle1 » et « centre ». « Prendre la référence » de 438 à 496 px, onglets à 506 px. À savoir : la réglette « Taille de la zone » (entre 454 et 540 px selon le cas) reste en partie sous le bouton principal, il faut défiler (page de 708 à 750 px) | `t4_d48_d50.json`, `D50_1` à `D50_3` |

## 3. Parcours complet à l'adresse publiée (`?tirs=6&intervalle=1500&graine=3`)

| Étape | Résultat | Relevé |
| --- | --- | --- |
| 1. Ouvrir | réussi | HTTP 200, version 0.2.1 |
| 2. Cible simulée | réussi | image 480 × 480 |
| 3. Étalonner, pointer le centre | réussi | 48 mm sur 96 px : 0,5000 mm/px pour 0,5000 attendu |
| 4. Prendre la référence | réussi | « 0 tir », « Terminer la série » |
| 5. Détection | réussi | 6 comptés sur 6 simulés, écart maximal 1,14 px |
| 6. Retirer un tir | réussi | « Retirer le tir n° 2 », 5 tirs, non recompté 3,5 s après |
| 7. Terminer | réussi | fiche : 56,5 mm et 20,5 mm ; mon recalcul : 56,5 et 20,5 |
| 8. Enregistrer | réussi | « Série enregistrée sur ce téléphone. », 1 série, 5 tirs, brouillon effacé |
| 9. Retrouver dans Séries | réussi | « 24/12/2026 08:33, .22 LR, 25 m — 5 tirs, dispersion 56,5 mm », note lisible |
| 10. Réseau coupé, rechargement | réussi | appli ouverte, 0.2.1, série listée, série simulée de 2 tirs, diagnostic « Utilisable hors ligne : oui » ; requête hors cache : 503 du service worker |
| 11. Navigateur relancé sans aucun réseau | réussi au second lancement | adresse nue et `index.html?…` servies par le service worker, série listée, 3 tirs simulés, site témoin inaccessible. Le premier lancement avait échoué par la faute de mon script (site témoin ouvert dans le même onglet) : relancé seul (`t7`) |

Hors parcours : 20 tirs à 450 ms, graine 3 : 20 comptés sur 20 (`t8_complements.json`).

## 4. Défauts nouveaux : 0 bloquant, 0 gênant, 4 mineurs

- **N5, mineur. Numéros coupés par le bord de l'image.** Cible simulée, référence, « Ajouter un impact » 5 fois autour du point (12 ; 10) de l'image. Les numéros sont repoussés hors du cadre : centres en (26,7 ; −1,4), (−3,3 ; 31,2), (20 ; −19,7), (−13,5 ; −3,7) px d'écran ; seul le 2 est lisible. Même relevé aux 3 tailles d'écran. Preuve : `N_numeros_coupes_au_bord.png`.
- **N6, mineur. Sur le tracé de la fiche, les numéros s'empilent encore.** 8 impacts serrés et 1 tir isolé, « Terminer la série » : 28 paires de pastilles se recouvrent (écart minimal 0 px pour 21,5 px de diamètre), seul le 8 se lit. Non mesuré en 0.2.0 : je ne sais pas s'il est nouveau. Preuve : `D49_fiche_trace_serre.png`.
- **N7, mineur. Note de rangement collée à la note du tireur**, sans ponctuation : « Vent de gauche Série interrompue, rangée automatiquement. »
- **N8, mineur. Série rangée même si la caméra ne s'ouvre pas.** Reprise proposée, « Ouvrir la caméra » sans caméra : la série part dans Séries, la proposition de reprise disparaît alors qu'aucune série ne commence, et le message de rangement recouvre l'alerte caméra pendant 2,6 s. Rien n'est perdu. Preuve : `D44_4_camera_absente.png`.

## 5. Non vérifié, et pourquoi

1. Vraie caméra, vraie cible, iPhone, Safari, clavier à l'écran, VoiceOver, hors ligne depuis l'écran d'accueil d'iOS : seul Chromium sans écran était disponible. Essais terrain à faire : caméra arrière et étalonnage sur vraie cible ; lisibilité des numéros sur de vrais trous serrés ; rechargement accidentel puis « Ouvrir la caméra » (D44) ; ouverture en mode avion après une première visite.
2. D44 avec une caméra qui s'ouvre : non lancé (seuls le chemin simulé et la caméra absente l'ont été).
3. D48 sur image de caméra, non carrée : non lancé (image simulée 480 × 480 seulement).
4. D49 sur des groupements serrés détectés : non lancé, le simulateur disperse toujours les tirs ; les impacts serrés ont été posés à la main. 3 captures sur 21 regardées à l'œil, le reste par la mesure.
5. Passage d'un téléphone déjà en 0.2.0 vers la 0.2.1 (ancien cache) : non lancé, profil neuf à chaque essai.
6. Retour au libellé d'origine après 6 s sans confirmation : non refait.
