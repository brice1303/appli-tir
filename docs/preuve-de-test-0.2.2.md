# Preuve de test, version 0.2.2

Essais du 2026-12-24 09:05:00 UTC. Navigateur : Chromium 158.0.8127.107 piloté par Playwright, au format iPhone (390 × 844, écran tactile). Node v22.23.5.

## Ce que cette preuve couvre, et ce qu'elle ne couvre pas

- **Couvert** : chaque fonction de l'appli, exécutée pour de vrai dans un navigateur, avec un contrôle chiffré du résultat. La caméra est testée par son vrai chemin (`getUserMedia`), le navigateur présentant une vidéo d'essai comme caméra.
- **Non couvert** : Safari sur iPhone, la vraie caméra, la vraie optique, de vrais trous. Chromium est le seul navigateur installé dans l'atelier ; ces points sont dans `docs/essai-terrain.md` et restent à tester au stand.
- Les chiffres de détection viennent d'une cible **simulée** dont la position exacte des tirs est connue.

## Synthèse

| Série d'essais | Réussis | Total |
| --- | --- | --- |
| Fonctions de l'appli dans le navigateur, copie locale | 63 | 63 |
| Les mêmes essais, sur la version publiée (https://brice1303.github.io/appli-tir/) | 63 | 63 |
| Code pur : détecteur, mesures, stockage | 59 | 59 |
| Défauts trouvés puis corrigés et revérifiés (dont 5 dans cette version) | 55 | 55 |
| dont essais ajoutés pour vérifier une correction | 35 | 35 |

## Matrice des fonctions

| N° | Fonction | Attendu | Obtenu | Résultat | Preuve |
| --- | --- | --- | --- | --- | --- |
| F01 | Ouverture de l'appli | La page se charge sans erreur, avec ses trois onglets et ses deux boutons de départ | titre « Appli Tir », onglets ['Tir', 'Séries', 'Réglages'], 0 erreur console | réussi | `essais/captures/F01_accueil.png` |
| F02 | Cible simulée | La cible simulée s'affiche et l'appli passe au cadrage | image 480×480 px, niveaux de gris de 26 à 220 | réussi | `essais/captures/F02_cible_simulee.png` |
| F03 | Zone surveillée : taille et déplacement | Le curseur change la taille, le doigt déplace le cadre, le cadre reste dans l'image | taille 50 % -> {'x': 120, 'y': 120, 'c': 240}, glissé -> {'x': 180, 'y': 170, 'c': 240}, poussé hors image -> {'x': 240, 'y': 240, 'c': 240} | réussi | `essais/captures/F03_zone.png` |
| F04 | Prise de référence | La référence se construit sur 8 images, puis la série démarre | « Référence en cours : 0 image sur 8. Ne touche pas le téléphone. » puis série ouverte, compteur à 0 | réussi | `essais/captures/F04_reference.png` |
| F05 | Détection des impacts en direct | Chaque tir simulé est compté une fois, au bon endroit, dans l'ordre | 6 tirs sur 6, écart maximal 1.8 px soit 0.9 mm, ordre respecté | réussi | `essais/captures/F05_detection.png` |
| F06 | Annuler le dernier impact | Le dernier impact est retiré et n'est pas recompté | 3 impacts -> 2 après annulation, toujours 2 trois secondes plus tard ; bouton inactif à 0 | réussi | `essais/captures/F06_annuler.png` |
| F07 | Ajouter un impact à la main | Un toucher sur l'image ajoute un impact marqué comme manuel | consigne « Touche l'endroit de l'impact à ajouter. », impact posé en (100, 380) pour (100, 380) visé | réussi | `essais/captures/F07_ajout_manuel.png` |
| F08 | Étalonnage de l'échelle | Deux repères et une distance réelle donnent les millimètres par pixel | « Touche le premier repère sur l'image. » puis « Touche le second repère. » ; 200 px pour 100 mm -> 1 px = 0.502 mm | réussi | `essais/captures/F08_echelle.png` |
| F09 | Échelle : saisie refusée et abandon | Une distance nulle est refusée, l'abandon efface les repères | distance 0 refusée (« Écris la distance en millimètres, par exemple 50 ou 62,5. »), abandon efface les repères, repères confondus refusés | réussi | valeurs lues |
| F10 | Pointage du centre de la cible | Un toucher fixe le centre de la cible | centre posé en (240, 240) pour (240, 240) visé | réussi | `essais/captures/F10_centre.png` |
| F11 | Fiche de résultat | Tirs, dispersion, rayon moyen et écart au centre affichés correspondent au calcul indépendant et à la vérité terrain | affiché : dispersion 56,8 mm, rayon 22,9 mm, écart 18,9 mm ; vérité terrain : 56.3 / 22.7 / 18.7 mm | réussi | `essais/captures/F11_resultat.png` |
| F12 | Correction en clics | Le sens et le nombre de clics correspondent à l'écart mesuré et au réglage de la lunette | groupement +15.2 mm en x, -11.3 mm en y -> « Correction de lunette : 8 clics vers la gauche, 6 clics vers le haut. Un clic vaut 1,82 mm à 25 m. » | réussi | valeurs lues |
| F13 | Enregistrer une série | La série est enregistrée sur le téléphone et apparaît dans l'onglet Séries | 1 série en stockage (3 impacts, notes gardées) ; liste : « 24/12/2026 08:58 — .22 LR, 25 m — 3 tirs, dispersion 60,1 px » | réussi | `essais/captures/F13_series.png` |
| F14 | Les séries survivent à la fermeture | Après rechargement de la page, la série est toujours là, avec les mêmes chiffres | mêmes chiffres avant et après rechargement : {'Tirs': '3', 'Dispersion maximale': '60,3 px', 'Rayon moyen': '25,4 px'} | réussi | `essais/captures/F14_detail_apres_rechargement.png` |
| F15 | Copier pour le coach | Le texte copié contient les mesures de la série | presse-papiers : Série de tir du 24/12/2026 / .22 LR, 25 m / Tirs : 6 / Dispersion maximale : 56,9 mm / Rayon moyen : 22,9 mm | réussi | valeurs lues |
| F16 | Copie refusée par le navigateur | Si la copie automatique échoue, le texte est affiché et sélectionné | texte déplié, message « Copie automatique refusée : le texte est sélectionné, copie-le à la main. » | réussi | valeurs lues |
| F17 | Supprimer une série | La suppression demande une confirmation, puis retire la série du téléphone | premier appui : « Confirmer la suppression définitive », série encore là ; second appui : stockage vide | réussi | `essais/captures/F17_suppression.png` |
| F18 | Réglages | Arme, calibre, distance et clic sont enregistrés, gardés après rechargement et repris dans les séries | par défaut « Un clic déplace l'impact de 1,82 mm à 25 m. » ; après saisie « Un clic déplace l'impact de 10,00 mm à 100 m. » ; relus après rechargement ['CZ 457', '9 mm', '100', '0,1', 'mrad'] ; repris dans la série | réussi | `essais/captures/F18_reglages.png` |
| F19 | Nouvelle série sur la même cible | Le compteur repart de zéro, les anciens trous ne sont pas recomptés, les nouveaux tirs le sont | 2e série : 3 nouveaux tirs comptés, les 3 anciens trous ignorés (6 trous sur la cible) | réussi | `essais/captures/F19_meme_cible.png` |
| F20 | Changer de cible et arrêter | « Changer de cible » ramène au cadrage, « Arrêter » ramène à l'accueil | cadrage après « Changer de cible », accueil après « Arrêter », source fermée | réussi | valeurs lues |
| F21 | Série sans aucun tir | Terminer sans impact donne une fiche claire, sans erreur | « Aucun impact dans cette série. », 0 erreur console | réussi | valeurs lues |
| F22 | Caméra : chaque panne a son message | Refus, caméra absente, caméra occupée, navigateur sans caméra : message clair et repli proposé | NotAllowedError -> « Accès à la caméra refusé. Autorise la caméra pou… » ; NotFoundError -> « Aucune caméra trouvée sur cet appareil. Tu peux … » ; NotReadableError -> « La caméra est utilisée par une autre application… » ; sans caméra -> « Ce navigateur ne donne pas accès à la caméra en … » | réussi | `essais/captures/F22_camera_refusee.png` |
| F23 | Diagnostic | Le diagnostic liste la version, l'image reçue, l'échelle et le navigateur, et se copie | 17 lignes, dont version 0.2.2, image 480 × 480 px, analyse 11 ms par image ; copie vérifiée | réussi | `essais/captures/F23_diagnostic.png` |
| F24 | Utilisation hors ligne | Après une première visite, l'appli se recharge et fonctionne réseau coupé | cache ['appli-tir-0.2.2'] avec 14 fichiers ; réseau coupé : rechargement, série de 2 tirs détectée et enregistrée | réussi | `essais/captures/F24_hors_ligne.png` |
| F25 | Mise en page sur petits et grands téléphones | Aucun défilement horizontal, boutons d'au moins 44 px, action principale visible | six écrans contrôlés sur 320×568, 375×667, 390×844, 430×932 : aucun débord, aucun bouton sous 44 px ; en série, image, quatre outils et bouton principal visibles ensemble, consigne affichée ou non | réussi | `essais/captures/F25_petit_telephone_320.png` |
| F26 | Stockage bloqué par le navigateur | Si le navigateur refuse le stockage, l'appli le dit et ne plante pas | message « Série gardée jusqu'à la fermeture : ce navigateur bloque le stockage. », série visible pendant la session, 0 erreur console | réussi | valeurs lues |
| F27 | Installation sur l'écran d'accueil : fichiers | Le manifeste est valide et toutes ses icônes existent | manifeste « Appli Tir », affichage standalone, icônes ['180x180', '192x192', '512x512'], icône Apple icons/icone-180.png | réussi | valeurs lues |
| F28 | Caméra en direct (flux vidéo d'essai présenté comme caméra) | La caméra s'ouvre par getUserMedia, l'image arrive, les tirs filmés sont comptés au bon endroit | flux caméra 640×480 reçu par getUserMedia, 4 tirs sur 4, écart maximal 1.0 px, analyse 5 ms par image, caméra libérée à l'arrêt | réussi | `essais/captures/F28_camera_detection.png` |
| F29 | Un message ne masque jamais un bouton | Pendant qu'un message est affiché, le bouton principal reste touchable tout de suite | message affiché, bouton touché en 0.08 s sans attendre la fin du message | réussi | valeurs lues |
| F30 | Image en hauteur (téléphone debout) | Le cadre garde les proportions de l'image, laisse le bouton principal à l'écran, et les touchers tombent au bon endroit | cadre 255×454 px pour une image 360×640, 3 tirs sur 3, toucher posé en (60, 200) pour (60, 200) visé | réussi | `essais/captures/F30_image_en_hauteur.png` |
| F31 | Retirer un tir au choix | Un tir choisi dans la bande est retiré, les autres restent à leur place, le trou n'est pas recompté | 4 tirs, tir n° 2 choisi puis retiré : restent les tirs 1, 3 et 4 renumérotés 1 à 3 ; toujours 3 après 3 s | réussi | `essais/captures/F31_tir_choisi.png` |
| F32 | Double appui sur « Supprimer la série » | Deux appuis coup sur coup ne suppriment rien ; il faut un second appui distinct | deux appuis en 105 ms : série toujours là, bouton « Confirmer la suppression définitive » ; appui distinct : supprimée | réussi | valeurs lues |
| F33 | Tir rapide et longue série | À 2 tirs par seconde comme sur 30 tirs, chaque tir est compté une fois, au bon endroit | 12 sur 12 (intervalle=500&graine=3) ; 12 sur 12 (intervalle=500&graine=5) ; 12 sur 12 (intervalle=500&graine=8) ; 30 sur 30 (intervalle=700&graine=3) ; aucun tir manqué, aucun en trop | réussi | `essais/captures/F33_trente_tirs.png` |
| F34 | Téléphone couché (paysage) | L'image occupe la hauteur de l'écran, la fiche est à côté, tout reste touchable et précis | écran 844×390 : image de 326×326 px, fiche à droite, 3 tirs sur 3, toucher posé en (100, 381) pour (100, 380) visé | réussi | `essais/captures/F34_paysage.png` |
| F35 | La consigne de pointage ne couvre pas l'image | On peut pointer jusqu'au bord haut de l'image, même pendant qu'un message est affiché | 390×844 : impact posé à y = 5 px pour 5 visé, message affiché au même instant ; 320×568 : impact posé à y = 5 px pour 5 visé, message affiché au même instant | réussi | `essais/captures/F35_bord_haut.png` |
| F36 | Notes écrites après l'enregistrement | Le bouton redevient « Enregistrer les changements » et les notes sont gardées, sans créer de doublon | notes tapées après l'enregistrement : bouton « Enregistrer les changements », 1 seule série en stockage, notes « vent de droite » gardées | réussi | valeurs lues |
| F37 | Page rechargée en pleine série | Les tirs déjà comptés ne sont pas perdus : l'accueil propose de reprendre la série, qui peut être enregistrée ou effacée | après rechargement : « Une série du 24/12 09:02 n'a pas été enregistrée : 3 tirs. » ; fiche reprise avec 3 tirs, dispersion 30,0 mm, puis enregistrée ; second cas : effacement après confirmation | réussi | `essais/captures/F37_reprise.png` |
| F38 | Échelle : virgule, décimales et valeurs absurdes | La virgule est comprise quelle que soit la langue du navigateur ; une distance absurde est refusée avec un message ; la fiche ne se fige pas | navigateur en anglais : « 62,25 » -> 0.3122 mm/px, « 12,5 » -> 0.0627 mm/px (bouton « Échelle : 0,063 mm par pixel ») ; refusés : « 999999999999 » : Distance trop grande : 2000 mm au plus entre les deux repères. / « 5000 » : Distance trop grande : 2000 mm au plus entre les deux repères. / « abc » : Écris la distance en millimètres, par exemple 50 ou 62,5. / « -50 » : Écris la distance en millimètres, par exemple 50 ou 62,5. / «  » : Écris la distance en millimètres, par exemple 50 ou 62,5. ; à 19 mm/px, fiche en 0.07 s, 10 cercles dans le tracé | réussi | `essais/captures/F38_echelle_bornee.png` |
| F39 | Formulaire d'échelle laissé ouvert | Arrêter referme le formulaire ; pendant la saisie, on ne peut pas terminer la série par mégarde ; aucun message d'erreur brut | formulaire refermé et repères effacés après « Arrêter » ; en série, le bouton principal s'efface pendant la saisie et revient après « Abandonner » ; 0 erreur | réussi | valeurs lues |
| F40 | Réglages : valeurs hors bornes, vides ou à virgule | Une valeur hors bornes est refusée avec un message et l'ancienne est rétablie ; la virgule est comprise ; un champ vidé est signalé | 99999999 refusé, 500 refusé, 0 refusé, -1 refusé, abc refusé (ancienne valeur rétablie, rien d'enregistré) ; « 0,25 » et « 50,5 » compris avec un navigateur en anglais ; champ vidé : « La distance de tir n'est plus renseignée : la correction en clics ne sera pas calculée. » | réussi | `essais/captures/F40_reglages_refus.png` |
| F41 | Texte pour le coach : complet et écrit comme la fiche | Le texte donne l'écart au centre et la correction en clics, avec la virgule décimale | texte : Tirs : 6 / Dispersion maximale : 56,7 mm / Rayon moyen : 22,8 mm / Écart au centre : 19,0 mm / Centre du groupement : 15,2 mm à droite, 11,3 mm en bas / Correction de lunette : 8 clics vers la gauche, 6 clics vers le haut. Un clic vaut 1,82 mm à 25 m. | réussi | valeurs lues |
| F42 | Trous apparus entre deux séries | Une nouvelle série sur la même cible reprend une référence : les trous faits pendant l'affichage de la fiche ne sont pas comptés | 2 trous apparus pendant la fiche ; nouvelle série : « Nouvelle référence prise : les trous déjà là ne seront pas comptés. », 4 tirs comptés pour 4 tirés | réussi | valeurs lues |
| F43 | Quitter une série non enregistrée | « Changer de cible », « Nouvelle série » et « Arrêter » demandent de confirmer quand des tirs seraient perdus | « Arrêter » en série : « Abandonner la série ? » ; « Changer de cible » : « Abandonner cette série et changer de cible ? », double appui ignoré ; « Nouvelle série » : « Abandonner cette série et en refaire une ? », désarmé quand l'autre est armé ; après enregistrement, sortie directe | réussi | `essais/captures/F43_abandon_a_confirmer.png` |
| F44 | Stockage abîmé | Des entrées illisibles dans la liste des séries sont ignorées : les séries valides s'affichent et l'enregistrement marche | liste contenant null, un nombre, un texte et une série sans impacts : seule la série valide est listée (2 tirs, 50,0 px) ; nouvel enregistrement réussi ; 0 erreur | réussi | valeurs lues |
| F45 | Changer de cible avec la caméra | L'échelle et le centre de l'ancienne cible sont effacés, et l'appli le dit | caméra 1920×1080 : échelle 0.51 mm/px et centre posés, puis « Changer de cible » : les deux sont effacés, message « Nouvelle cible : l'échelle et le centre sont à refaire. » | réussi | `essais/captures/F45_camera_autre_cible.png` |
| F46 | Caméra : panne inconnue | Pas de texte technique en anglais dans le message ; le détail est gardé pour le diagnostic | « La caméra n'a pas pu démarrer. Ferme les autres applis qui l'utilisent, recharge la page, puis réessaie. Tu peux essayer l'appli sur une cible simulée en attendant. » ; diagnostic : « Error : Not supported » | réussi | `essais/captures/F46_panne_inconnue.png` |
| F47 | Accessibilité | Champs nommés, contraste suffisant, compteur annoncé, pointage possible au clavier, focus placé après chaque étape | tous les champs sont nommés ; puce du dernier tir : contraste 6.0 pour 1 ; compteur annoncé ; impact posé au clavier en (240, 226) ; focus gardé après la référence, la fin de série et l'enregistrement | réussi | `essais/captures/F47_pointage_clavier.png` |
| F48 | Détail d'une série ouvert depuis une longue liste | Le détail s'ouvre en haut de page, avec les notes lisibles | 40 séries listées en 0.06 s ; liste défilée de 2116 px, détail ouvert en haut de page ; « Notes : note de la série 37 » affiché | réussi | `essais/captures/F48_detail_en_haut.png` |
| F49 | Double appui sur « Nouvelle série, même cible » | Le second appui ne termine pas la série qui vient de s'ouvrir | trois appuis au même endroit de l'écran -> 390×844 : série en cours ; 320×568 : série en cours | réussi | valeurs lues |
| F50 | Appui juste après un glissement rapide du cadre | « Prendre la référence » touché aussitôt après avoir déplacé la zone est pris en compte | glissement tactile rapide (zone déplacée en x = 210, y = 180), puis appui : référence lancée en 68 ms | réussi | valeurs lues |
| F51 | Stockage plein | Les séries déjà enregistrées restent visibles ; l'échec d'un enregistrement est annoncé clairement | série ancienne toujours listée ; enregistrement refusé, alerte visible sur la fiche : « La série n'a pas pu être enregistrée : le stockage du navigateur est plein ou bloqué. Copie le texte pour le coach afin de ne pas la perdre. » ; diagnostic « oui, mais plein » ; 0 erreur console | réussi | `essais/captures/F51_stockage_plein.png` |
| F52 | Appli affichée dans un cadre qui bloque la caméra | L'appli explique qu'il faut l'ouvrir à son adresse https ; la cible simulée reste utilisable | dans un cadre sans droit de caméra : « Accès à la caméra refusé. Autorise la caméra pour ce site dans les réglages du navigateur, puis réessaie. Cette page est affichée dans un cadre qui bloque la caméra : ouvre l'appli à son adresse https, directement dans le navigateur. Tu peux essayer l'appli sur une cible simulée en attendant. » ; la cible simulée y fonctionne | réussi | `essais/captures/F52_cadre_bloquant.png` |
| F54 | Cible simulée rejouable | La même graine donne les mêmes tirs aux mêmes endroits, quel que soit l'instant du départ | graine 3, départ décalé de 0,7 s : 5 positions identiques ((301.851, 264.438) …) ; graine 4 : positions différentes | réussi | valeurs lues |
| F55 | Mise à jour de l'appli hors ligne | À l'installation de la nouvelle version, le cache de l'ancienne version est supprimé | cache « appli-tir-0.1.0 » présent avant l'ouverture ; après installation : ['appli-tir-0.2.2'], appli servie en version 0.2.2 | réussi | valeurs lues |
| F56 | Impact ajouté à la main : marquage partout | L'impact manuel est en pointillé dans la bande et le tracé, et marqué d'un astérisque dans le texte | bande : 2e puce en pointillé, nommée « Tir n° 2, ajouté à la main » ; tracé : 2e cercle en pointillé ; texte : « 2:(…)* » et sa légende | réussi | valeurs lues |
| F57 | Zone surveillée réduite et déplacée | Les tirs sont comptés au bon endroit de l'image quand la zone ne couvre qu'une partie de l'image | zone de 240 px placée en (150, 130) : 5 tirs sur 5, écart maximal 0.8 px | réussi | `essais/captures/F57_zone_reduite.png` |
| F58 | Étalonner l'échelle sur petit écran et téléphone couché | Au repos, les outils d'échelle et de centre sont touchables sans défiler ; l'image reste à l'écran ; les repères se posent au bon endroit et le formulaire est utilisable | 320×568 : image de 180 px visible, échelle 0.500 mm/px ; 844×390 : image de 290 px visible, échelle 0.499 mm/px | réussi | `essais/captures/F58_echelle_petit_ecran.png` |
| F59 | Appli hébergée comme aperçu : série gardée quand la page est rechargée par une mise à jour | La série confiée à l'hébergeur est proposée à la reprise, même sans stockage du navigateur | stockage du navigateur interdit, page rechargée : « 2 tirs » proposés à la reprise, fiche rouverte avec ses 2 tirs | réussi | valeurs lues |
| F60 | Série à reprendre et nouvelle série | Commencer une autre série ne détruit pas la série interrompue : elle est rangée dans les séries enregistrées | série de 3 tirs interrompue, avec une note ; caméra absente : rien n'est rangé, la reprise reste proposée ; nouvelle série lancée : « La série interrompue (3 tirs) est rangée dans l'onglet Séries. », 3 tirs retrouvés dans Séries, note « Vent de gauche. Série interrompue, rangée automatiquement. » ; stockage plein : démarrage refusé, série à reprendre intacte | réussi | `essais/captures/F60_serie_rangee.png` |
| F61 | Numéros lisibles sur un groupement serré | Les étiquettes numérotées ne se recouvrent pas, même quand les impacts se touchent | 6 impacts dans un carré de 14 px : écart minimal entre deux étiquettes 19.5 px d'écran (diamètre d'une étiquette : 18 px), étiquette la plus éloignée à 22 px de son impact ; 5 impacts de plus dans le coin de l'image : numéro le plus proche du bord à 10.0 px, écart minimal 19.5 px ; tracé de la fiche : 11 points, 11 numéros, écart minimal 19.0 pour des pastilles de 18, aucun numéro à moins de 15.0 d'un impact | réussi | `essais/captures/F61_groupement_serre.png` |
| F62 | Clavier : zone, échelle et choix d'un tir | Les flèches déplacent la zone au cadrage ; le focus reste sur un élément utile après l'échelle, le choix d'un tir et le dernier retrait | zone déplacée aux flèches de (96 ; 96) à (120 ; 106), butée au bord ; échelle saisie au clavier (0.500 mm/px), focus rendu à « Étalonner l'échelle » ; tir choisi à Entrée : focus sur sa puce ; dernier tir retiré : focus sur « Ajouter un impact » | réussi | valeurs lues |
| F63 | Série à reprendre, puis caméra | La série interrompue est rangée dans les séries quand la caméra s'ouvre | série de 4 tirs à reprendre, puis « Ouvrir la caméra » : la caméra s'ouvre, « La série interrompue (4 tirs) est rangée dans l'onglet Séries. », 4 tirs retrouvés dans Séries | réussi | `essais/captures/F63_camera_serie_rangee.png` |
| F64 | Reprise après un effacement commencé | Toucher « Effacer cette série » puis « Reprendre » reprend la série, et le bouton d'effacement ne reste pas armé | « Effacer cette série » touché (« Confirmer : effacer cette série »), puis « Reprendre » : série de 2 tirs reprise, bouton revenu à « Effacer cette série », rien d'effacé 6,5 s plus tard | réussi | valeurs lues |

Film d'une série complète, de l'accueil à la fiche de résultat : `essais/captures/serie-complete.mp4`.

## Version publiée

Source de GitHub Pages réglée sur « GitHub Actions » le 24 décembre 2026, dans un navigateur où le propriétaire du dépôt s'est connecté lui-même. Sur GitHub, l'exécution n° 51552016821 du flux « Tests et publication » (envoi b019ff6, version 0.2.2) a réussi ses deux étapes : tests, puis publication, terminée le 2026-12-24 09:09:29 UTC.

Publications précédentes :

- Exécution n° 51534869807, envoi 589ee26, version 0.2.1 : tests réussis, publication échouée (GitHub Pages n'était pas encore activé).
- Exécution n° 51542751370, envoi e7cc9dd, version 0.2.1 : tests et publication réussis le 2026-12-24 à 08:12:42 UTC ; 61 essais du navigateur réussis sur 61 à l'adresse réelle (`essais/rapport-0.2.1-en-ligne.json`).

Les 63 essais du navigateur ont ensuite été relancés contre l'adresse réelle, https://brice1303.github.io/appli-tir/, le 2026-12-24 09:17:12 UTC : 63 réussis sur 63. Résultat brut : `essais/rapport-0.2.2-en-ligne.json`. Captures : `essais/captures/en-ligne-0.2.2/`.

Ce que seule la version publiée pouvait montrer :

| N° | Fonction | Obtenu à l'adresse réelle | Résultat |
| --- | --- | --- | --- |
| F01 | Ouverture de l'appli | titre « Appli Tir », onglets ['Tir', 'Séries', 'Réglages'], 0 erreur console | réussi |
| F24 | Utilisation hors ligne | cache ['appli-tir-0.2.2'] avec 14 fichiers ; réseau coupé : rechargement, série de 2 tirs détectée et enregistrée | réussi |
| F27 | Installation sur l'écran d'accueil : fichiers | manifeste « Appli Tir », affichage standalone, icônes ['180x180', '192x192', '512x512'], icône Apple icons/icone-180.png | réussi |
| F28 | Caméra en direct (flux vidéo d'essai présenté comme caméra) | flux caméra 640×480 reçu par getUserMedia, 4 tirs sur 4, écart maximal 1.0 px, analyse 5 ms par image, caméra libérée à l'arrêt | réussi |
| F52 | Appli affichée dans un cadre qui bloque la caméra | dans un cadre sans droit de caméra : « Accès à la caméra refusé. Autorise la caméra pour ce site dans les réglages du navigateur, puis réessaie. Cette page est affichée dans un cadre qui bloque la caméra : ouvre l'appli à son adresse https, directement dans le navigateur. Tu peux essayer l'appli sur une cible simulée en attendant. » ; la cible simulée y fonctionne | réussi |
| F55 | Mise à jour de l'appli hors ligne | cache « appli-tir-0.1.0 » présent avant l'ouverture ; après installation : ['appli-tir-0.2.2'], appli servie en version 0.2.2 | réussi |

Pour F52, la page-cadre qui bloque la caméra est un outil d'essai, absent du site publié : l'essai la fournit lui-même à la même adresse ; l'appli affichée dans le cadre est bien celle en ligne.

Dans un second navigateur (Chrome 159 hébergé, hors atelier), qui avait ouvert la 0.2.1 à 08:22 UTC et laissé une série de 8 tirs en cours : à la réouverture de la même adresse, le diagnostic affiche « Version 0.2.2 », « Utilisable hors ligne : oui », et l'accueil propose de reprendre la série de 8 tirs. La mise à jour depuis une version déjà ouverte s'est donc faite sans perte.

Limite : ces essais tournent dans Chromium, avec une vidéo d'essai à la place de la caméra. Ils ne disent rien de Safari sur iPhone.

## Tests du code pur

| Test | Résultat |
| --- | --- |
| détection : Conditions normales, .22 à 0,5 mm/px — tous les tirs comptés, aucune fausse détection | réussi |
| détection : Fort tremblement (3 px) et éclairage qui varie de 15 % — tous les tirs comptés, aucune fausse détection | réussi |
| détection : Capteur bruité (écart-type 6) — tous les tirs comptés, aucune fausse détection | réussi |
| détection : Petits trous sur le papier : .22 à 1 mm/px (rayon 2,8 px) — tous les tirs comptés, aucune fausse détection | réussi |
| détection : Petits trous dans le visuel noir : .22 à 1 mm/px — tous les tirs comptés, aucune fausse détection | réussi |
| détection : Gros trous : 9 mm à 0,5 mm/px (rayon 9 px) — tous les tirs comptés, aucune fausse détection | réussi |
| détection : Tirs groupés dans le visuel noir — tous les tirs comptés, aucune fausse détection | réussi |
| détection : Tirs rapprochés dans le temps (1 s) — tous les tirs comptés, aucune fausse détection | réussi |
| détection : Deux trous qui se touchent, tirés à 3 s d'écart — tous les tirs comptés, aucune fausse détection | réussi |
| perturbation : Mouche qui traverse la cible — aucune fausse détection, aucun tir perdu | réussi |
| perturbation : Main devant la cible pendant 2 s — aucune fausse détection, aucun tir perdu | réussi |
| limite connue : trous peu contrastés dans le noir — des manques, mais aucune fausse détection | réussi |
| limite connue : second tir exactement dans le même trou — invisible, sans fausse détection | réussi |
| sans référence, le détecteur ne signale rien | réussi |
| image de mauvaise taille ou trop petite : erreur claire | réussi |
| scène immobile : aucune détection sur 60 images | réussi |
| annuler et ajouter à la main | réussi |
| un impact annulé n'est pas recompté sur les images suivantes | réussi |
| conversion en niveaux de gris | réussi |
| tir rapide : à 2 tirs par seconde, aucun tir manqué ni compté deux fois (défaut D08) | réussi |
| tir rapide et serré : à 2 tirs par seconde dans 16 mm, aucun tir manqué | réussi |
| reste de bord : un trou à cheval sur un trait ne fait pas compter un tir de plus (défaut D09) | réussi |
| second tir très proche : à 1,5 mm du premier sur le papier, il reste compté | réussi |
| cible simulée : la position des tirs ne dépend pas du nombre d'images déjà produites | réussi |
| reste de bord sur de petits trous : aucun tir en trop dans le visuel noir à 1 mm par pixel (défaut D41) | réussi |
| trous minuscules voisins : la règle des restes de bord ne fait perdre aucun tir | réussi |
| échelle : 200 px pour 100 mm donnent 0,5 mm par pixel | réussi |
| échelle : points confondus ou distance nulle refusés | réussi |
| groupement : centre, dispersion maximale, rayon moyen | réussi |
| clic : un quart de MOA vaut 7,27 mm à 100 m et 1,82 mm à 25 m | réussi |
| clic : 0,1 MRAD vaut 10 mm à 100 m | réussi |
| bilan : groupement à droite et en bas, correction vers la gauche et vers le haut | réussi |
| bilan : groupement à gauche et en haut, correction vers la droite et vers le bas | réussi |
| bilan : sans échelle les valeurs restent en pixels, sans centre il n'y a pas de correction | réussi |
| bilan : série vide | réussi |
| bilan : groupement centré, aucune correction demandée | réussi |
| impacts en millimètres : x vers la droite, y vers le haut | réussi |
| texte pour le coach : contient les mesures et signale ce qui manque | réussi |
| saisie : la virgule et le point sont compris, le reste est refusé | réussi |
| écriture : virgule décimale et nombre de décimales fixe | réussi |
| échelle : une distance absurde ou des repères absents sont refusés | réussi |
| correction : même phrase pour la fiche et le texte, y compris sans correction à faire | réussi |
| distance décimale : écrite avec une virgule dans la correction et dans le texte | réussi |
| étiquettes : aucune ne recouvre une autre, même sur des impacts confondus | réussi |
| étiquettes : un impact seul garde la sienne tout près, deux impacts éloignés ne bougent pas | réussi |
| étiquettes : avec un cadre, aucune ne sort de l'image, même dans un coin ou contre un bord | réussi |
| étiquettes : loin des bords, le cadre ne change rien au placement | réussi |
| étiquettes : avec un dégagement, aucune ne cache un impact, et aucune n'en recouvre une autre | réussi |
| série : enregistrée, relue, mise à jour, supprimée | réussi |
| séries : la plus récente en tête | réussi |
| réglages : valeurs par défaut puis valeurs enregistrées | réussi |
| stockage plein ou bloqué : l'écriture échoue sans planter | réussi |
| contenu illisible : traité comme vide | réussi |
| migration : un ancien tableau simple devient le format courant | réussi |
| sans localStorage : repli en mémoire, signalé comme non durable | réussi |
| stockage abîmé : les entrées illisibles sont écartées, les séries valides gardées | réussi |
| réglages illisibles : retour aux valeurs par défaut | réussi |
| brouillon : la série en cours est gardée, relue, puis effacée | réussi |
| stockage plein : la lecture reste possible, l'écriture échoue sans exception | réussi |

## Banc d'essai du détecteur

Cible simulée, cinq tirages aléatoires par scénario, vérité terrain connue.

| Scénario | Tirs réels | Détectés | Manqués | Fausses détections | Erreur de position (mm) | Délai moyen (s) | Attendu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Conditions normales, .22 à 0,5 mm/px | 50 | 50 | 0 | 0 | 0,44 | 0,4 | tout détecter |
| Fort tremblement (3 px) et éclairage qui varie de 15 % | 50 | 50 | 0 | 0 | 1,01 | 0,4 | tout détecter |
| Capteur bruité (écart-type 6) | 50 | 50 | 0 | 0 | 0,49 | 0,5 | tout détecter |
| Mouche qui traverse la cible | 30 | 30 | 0 | 0 | 0,48 | 0,4 | aucune fausse détection |
| Main devant la cible pendant 2 s | 30 | 30 | 0 | 0 | 0,44 | 0,5 | aucune fausse détection |
| Petits trous sur le papier : .22 à 1 mm/px (rayon 2,8 px) | 50 | 50 | 0 | 0 | 0,78 | 0,4 | tout détecter |
| Petits trous dans le visuel noir : .22 à 1 mm/px | 40 | 40 | 0 | 0 | 1,24 | 0,4 | tout détecter |
| Gros trous : 9 mm à 0,5 mm/px (rayon 9 px) | 40 | 40 | 0 | 0 | 0,58 | 0,4 | tout détecter |
| Tirs groupés dans le visuel noir | 40 | 40 | 0 | 0 | 0,48 | 0,4 | tout détecter |
| Visuel noir, trous peu contrastés | 40 | 0 | 40 | 0 | sans objet | sans objet | limite connue : des manques sont possibles |
| Tirs rapprochés dans le temps (1 s) | 50 | 50 | 0 | 0 | 0,44 | 0,4 | tout détecter |
| Deux tirs par seconde (0,5 s entre deux tirs) | 60 | 60 | 0 | 0 | 0,51 | 0,4 | tout détecter |
| Longue série : 30 tirs, un toutes les 0,7 s | 150 | 150 | 0 | 0 | 0,47 | 0,4 | tout détecter, aucun tir en trop |
| Trois tirs par seconde (0,3 s entre deux tirs) | 50 | 48 | 2 | 1 | 0,48 | 0,5 | limite connue : deux trous qui se touchent, tirés à moins de 0,4 s d'écart, peuvent être comptés comme un seul |
| Deux trous qui se touchent, tirés à 3 s d'écart | 20 | 20 | 0 | 0 | 0,41 | 0,4 | tout détecter |
| Second tir à 1 mm du premier | 10 | 10 | 0 | 0 | 1,18 | 0,4 | limite connue : second tir compté, position approximative |
| Second tir exactement dans le même trou | 10 | 5 | 5 | 0 | 0,42 | 0,4 | limite connue : le second tir est invisible |
| Trous minuscules : .22 à 2,5 mm/px (rayon 1,1 px) | 50 | 50 | 0 | 0 | 2,18 | 0,4 | détecté en simulation ; à confirmer sur une vraie optique |

## Défauts trouvés et corrigés

La colonne « Testeur » renvoie au numéro du défaut dans le rapport du testeur indépendant.

| N° | Version | Testeur | Défaut | Cause | Trouvé par | Correction | Revérifié par |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D01 | 0.1.0 | — | Un même trou était compté deux ou trois fois, et des tirs étaient manqués (banc : 42 détectés sur 50, 17 fausses détections en conditions normales). | Le fond d'éclairage était estimé sur une fenêtre à peine plus large qu'un trou : chaque trou créait un halo autour de lui. | Banc d'essai du détecteur | Fond estimé sur une fenêtre de 32 px de rayon, bien plus large qu'un trou. | Banc d'essai, tests « détection » |
| D02 | 0.1.0 | — | Des centaines de fausses taches le long des anneaux de la cible rendaient la plupart des images inexploitables, et l'analyse d'une image pouvait prendre plusieurs secondes. | Un trait fin n'a pas la même profondeur d'une image à l'autre selon sa position par rapport aux pixels ; la réunion des taches avait un coût qui explosait avec leur nombre. | Banc d'essai du détecteur (chronométrage par étape) | Un pixel n'est retenu que s'il sort de la plage des valeurs voisines de la référence, élargie d'une part du contraste local ; réunion des taches en une passe ; au-delà de 60 taches l'image est jugée instable. | Banc d'essai : 0 image instable hors perturbation, 7 à 17 ms par image |
| D03 | 0.1.0 | — | Un trou à cheval sur un anneau était coupé en deux et compté deux fois. | La tolérance sur les traits masquait la partie du trou posée sur le trait. | Banc d'essai, scénario « fort tremblement » | Rattachement des pixels voisins nettement différents de la référence (pontage), et réunion des morceaux proches. | Tests « détection », scénarios tremblement et trous qui se touchent |
| D04 | 0.1.0 | — | Une mouche traversant la cible pouvait laisser une fausse détection à l'endroit où elle disparaissait. | Le lissage dans le temps laissait une trace qui s'effaçait sur quatre images, assez pour être confirmée. | Banc d'essai complet, scénario « mouche », tirage n° 4 | Une tache n'est comptée que si elle garde au moins 60 % de son contraste maximal : un trou le garde, une trace s'efface. | Test « perturbation : mouche » sur les tirages 1 et 4 |
| D05 | 0.1.0 | — | Le bouton principal (« Prendre la référence », « Terminer la série ») se retrouvait sous les onglets, hors de l'écran, quand la fiche était longue. | Bouton placé en fin de fiche, sans ancrage. | Première capture d'écran au format iPhone | Bouton principal ancré au-dessus des onglets. | Essai F25 (trois tailles d'écran), essai F30 |
| D06 | 0.1.0 | — | Pendant 2,6 s après la prise de référence, le message « Référence prise » recouvrait le bouton « Terminer la série » : le toucher n'arrivait pas au bouton. | Message affiché en bas d'écran, au même endroit que le bouton. | Essai F21 (série sans tir), qui comptait un tir de trop à cause de l'attente | Message déplacé en haut de l'écran et rendu transparent aux touchers. | Essai F29, créé pour ce défaut |
| D07 | 0.1.0 | — | Avec une image plus haute que large (téléphone debout), l'image aurait été déformée dès qu'elle dépassait la hauteur autorisée. | Largeur imposée à 100 % avec une hauteur plafonnée : les proportions n'étaient plus respectées. | Relecture de la mise en page après les captures | Cadre dimensionné par la plus petite des deux contraintes, proportions toujours exactes. | Essai F30, créé pour ce défaut |
| D08 | 0.2.0 | 1 | À 2 tirs par seconde, des tirs n'étaient pas comptés (10 ou 11 sur 12). | Pendant 1,2 s après un impact, toute tache voisine lui était rattachée comme « morceau tardif » : un vrai second trou proche disparaissait. | Testeur indépendant | Rattachement limité à 0,4 s et aux taches nettement plus petites que l'impact voisin (60 % de son aire au plus). | Tests « tir rapide » (10 tirages), banc « Deux tirs par seconde », essai F33 |
| D09 | 0.2.0 | 2 | Un impact était parfois compté en trop, sur le trait d'un anneau, au bord d'un trou déjà compté (9 fois sur 906 tirs simulés). | Le bord d'un trou qui coupe un trait ne retombe pas au même pixel d'une image à l'autre : il reste une petite tache stable, prise pour un tir. | Testeur indépendant, puis mesure sur 60 séries simulées | Une tache de moins de 25 % de l'aire d'un impact voisin, à son contact, est un reste de bord : elle entre dans la référence sans être comptée. Compteur « Restes de bord écartés » au diagnostic. | Test « reste de bord » (7 tirages qui échouaient), banc « Longue série », essai F33 ; mesure refaite : 0 en trop sur 906 |
| D10 | 0.2.0 | 2 | Un impact compté à tort ne pouvait être retiré que s'il était le dernier. | Seule l'annulation du dernier impact existait. | Testeur indépendant | Toucher un numéro de la bande choisit ce tir ; le bouton devient « Retirer le tir n° N ». Les suivants sont renumérotés. | Essai F31 |
| D11 | 0.2.0 | 3 | Téléphone couché, l'image de la cible mesurait 60 × 60 px. | La hauteur de l'image était calculée pour un écran debout. | Testeur indépendant | Mise en page à deux colonnes en paysage : image sur toute la hauteur à gauche, fiche à droite. | Essai F34 (image de 326 px, toucher précis, boutons visibles) |
| D12 | 0.2.0 | 4 | La consigne de pointage recouvrait le haut de l'image : impossible d'y pointer. | La consigne était posée par-dessus l'image. | Testeur indépendant | Consigne placée sous l'image ; elle prend la place de la ligne d'état pendant le pointage. | Essai F35 (impact posé à 5 px du bord haut, message affiché ou non), essai F25 |
| D13 | 0.2.0 | 5 | Les notes tapées après l'enregistrement étaient perdues. | Le bouton restait figé sur « Série enregistrée ». | Testeur indépendant | Toute modification des notes rouvre l'enregistrement (« Enregistrer les changements »), sans créer de doublon. | Essai F36 |
| D14 | 0.2.0 | 6 | Recharger la page en pleine série effaçait tout, sans avertissement. | La série en cours n'existait qu'en mémoire. | Testeur indépendant | La série en cours est gardée à chaque impact ; au retour, l'accueil propose de la reprendre ou de l'effacer. Le geste « tirer vers le bas pour rafraîchir » est désactivé. | Essai F37, test « brouillon ». Le geste de rafraîchissement n'est pas vérifiable sans téléphone. |
| D15 | 0.2.0 | 7 | Un double appui sur « Supprimer la série » supprimait sans vraie confirmation. | Le bouton de confirmation apparaissait sous le doigt. | Testeur indépendant | Un second appui à moins de 0,7 s du premier est ignoré. Même règle pour toutes les confirmations. | Essais F32 et F17 |
| D16 | 0.2.0 | 8 | Une distance d'échelle énorme figeait l'appli à l'affichage de la fiche. | Aucune borne sur la saisie ; le tracé dessinait un anneau par pas, jusqu'à des centaines de milliers. | Testeur indépendant | Distance bornée à 2000 mm, échelle bornée de 0,005 à 20 mm par pixel, message clair ; tracé limité à huit anneaux quelle que soit l'étendue. | Essai F38 (fiche en 0,13 s à 19 mm/px), test « échelle : une distance absurde » |
| D17 | 0.2.0 | 9 | Sur un petit écran (320 × 568), les outils passaient sous le bouton principal. | La fiche était plus haute que la place laissée par l'image. | Testeur indépendant | Fiche raccourcie en série (repères lus sur les boutons, ligne d'état unique), hauteur de l'image calculée pour que tout tienne. | Essai F25 sur quatre tailles d'écran, consigne affichée ou non |
| D18 | 0.2.0 | 10 | Un double appui sur « Nouvelle série, même cible » terminait aussitôt la nouvelle série. | « Terminer la série » apparaissait sous le doigt. | Testeur indépendant | La nouvelle série commence par une prise de référence d'une seconde, bouton principal inactif. | Essai F49 (trois appuis au même endroit, deux tailles d'écran) |
| D19 | 0.2.0 | 11 | Le formulaire d'échelle restait ouvert après « Arrêter », et sa validation affichait une erreur technique en anglais. | Le formulaire n'était pas refermé aux changements d'écran. | Testeur indépendant | Formulaire refermé et repères effacés à chaque changement de cible ; message en clair si les repères manquent. | Essai F39 |
| D20 | 0.2.0 | 12 | « 12,5 » devenait 125 quand le navigateur n'est pas en français. | Les champs de type nombre laissent le navigateur interpréter la virgule. | Testeur indépendant | Champs de texte à clavier numérique, lus par l'appli : virgule et point acceptés partout. | Essais F38 et F40 avec un navigateur en anglais, test « saisie » |
| D21 | 0.2.0 | 13 | Des réglages hors bornes étaient enregistrés ; un champ vidé affichait « Réglages enregistrés » ; une distance à deux décimales était refusée. | Les bornes n'étaient vérifiées que par le navigateur. | Testeur indépendant | Bornes vérifiées par l'appli : valeur refusée avec un message, ancienne valeur rétablie, rien d'enregistré. Champ vidé signalé. | Essai F40, essai F38 (62,25 accepté) |
| D22 | 0.2.0 | 14 | Le texte « Copier pour le coach » ne donnait ni l'écart au centre ni la correction, et utilisait le point décimal. | Le texte était construit à part de la fiche. | Testeur indépendant | Écart au centre et correction ajoutés ; même phrase et même écriture des nombres que la fiche. | Essais F41 et F15, test « texte pour le coach » |
| D23 | 0.2.0 | 15 | Les trous apparus pendant l'affichage de la fiche étaient comptés dans la série suivante. | La nouvelle série reprenait l'ancienne référence. | Testeur indépendant | « Nouvelle série, même cible » reprend une référence : tout ce qui est déjà sur la cible est ignoré. | Essais F42 et F19 |
| D24 | 0.2.0 | 16 | Une série non enregistrée était abandonnée sans avertissement. | Aucune confirmation à la sortie de la fiche ni à « Arrêter ». | Testeur indépendant | Confirmation demandée quand des tirs seraient perdus ; sortie directe si la série est enregistrée ou vide. | Essai F43 |
| D25 | 0.2.0 | 17 | Une entrée illisible dans le stockage vidait l'onglet Séries et bloquait l'enregistrement. | La liste était lue sans contrôle. | Testeur indépendant | Entrées illisibles écartées à la lecture ; réglages illisibles remplacés par les valeurs par défaut. | Essai F44, tests « stockage abîmé » et « réglages illisibles » |
| D26 | 0.2.0 | 18 | Avec la caméra, « Changer de cible » gardait l'échelle et le centre de l'ancienne cible. | Seule la cible simulée remettait ces repères à zéro. | Testeur indépendant | Échelle et centre effacés dans les deux cas, avec un message. | Essai F45 (caméra d'essai) |
| D27 | 0.2.0 | 19 | Message d'erreur caméra en anglais brut (« Not supported »). | Le texte du navigateur était recopié dans le message. | Testeur indépendant | Message en français avec la marche à suivre ; le détail technique part au diagnostic. | Essai F46 |
| D28 | 0.2.0 | 20 | Trois zones de texte sans étiquette pour les lecteurs d'écran. | Étiquettes oubliées. | Testeur indépendant | Étiquettes ajoutées. | Essai F47 |
| D29 | 0.2.0 | 21 | Contraste insuffisant du blanc sur rose (3,5 pour 1). | Couleur du texte. | Testeur indépendant | Chiffres noirs sur rose (6,0 pour 1) dans la bande, sur l'image et sur le tracé. | Essai F47 (contraste mesuré) |
| D30 | 0.2.0 | 22 | Sans toucher l'écran, impossible de pointer sur l'image ; focus perdu après chaque étape ; compteur non annoncé. | L'image ne prenait pas le focus. | Testeur indépendant | Pointage au clavier (flèches, Entrée), focus placé après chaque étape, compteur annoncé. | Essai F47 |
| D31 | 0.2.0 | 23 | Le détail d'une série s'ouvrait hors de l'écran quand la liste était défilée. | La page gardait sa position de défilement. | Testeur indépendant | Le détail s'ouvre en haut de page ; les notes y sont affichées. | Essai F48 |
| D32 | 0.2.0 | 24 | Un appui juste après un glissement rapide du cadre était perdu. | Le navigateur prenait le glissement pour un défilement et avalait l'appui suivant. | Testeur indépendant (appuis de synthèse), reproduit ensuite | Le glissement sur l'image n'est plus traité comme un défilement. | Essai F50 (référence lancée en 65 ms). À confirmer au doigt sur le téléphone. |
| D33 | 0.2.0 | 25 | Petits défauts : aide passant sous le bouton principal, échelle affichée « 0,06 » pour 0,0625, notes illisibles dans le détail. | Divers. | Testeur indépendant | Fiche raccourcie, échelle à trois décimales sous 0,1 mm, notes affichées. Les cercles se recouvrent encore sur un groupement serré (repères réduits, non résolu). | Essais F25, F38, F48 |
| D34 | 0.2.0 | soupçon 3 | La même graine ne donnait pas les mêmes tirs simulés d'un essai à l'autre. | Le même générateur servait au bruit de chaque image et à la position des tirs. | Testeur indépendant (lecture du code) | Générateur séparé pour les tirs. | Essai F54, test « cible simulée » |
| D35 | 0.2.0 | soupçon 6 | Après le second repère d'échelle, le champ de distance perdait le focus. | Le pointage se faisait à l'appui, avant la fin du geste, qui reprenait le focus. | Testeur indépendant | Pointage à la fin du geste : le champ garde le focus et le clavier s'ouvre. | Essai F38 (focus contrôlé) |
| D36 | 0.2.0 | soupçon 7 | Stockage plein : les séries déjà enregistrées n'étaient plus visibles. | Un stockage plein était traité comme un stockage interdit. | Testeur indépendant | Lecture conservée quand seul l'enregistrement échoue ; diagnostic « oui, mais plein ». | Essai F51, test « stockage plein » |
| D37 | 0.2.0 | — | Sur la fiche de résultat, l'alerte d'un enregistrement raté restait invisible. | Le bandeau d'alerte appartenait à l'écran de tir, masqué pendant la fiche. | Essai F51, pendant cette campagne | Bandeau d'alerte commun à tous les écrans. | Essai F51 |
| D38 | 0.2.0 | — | À partir de dix tirs, la bande ne suivait plus le dernier tir. | Le compteur, en passant à deux chiffres, rétrécissait la bande avant la mesure du défilement. | Essai F33, pendant cette campagne | Mesure faite avant la mise à jour du compteur. | Essai F33 (dernier tir visible à 30 tirs) |
| D39 | 0.2.0 | — | La commande `npm test` échouait sur Node 22, donc aussi l'intégration continue prévue. | Un dossier était passé à `node --test` au lieu des fichiers. | Relance complète des tests | Fichiers de test nommés dans la commande. | `npm test` relancé : voir le tableau des tests du code pur |
| D40 | 0.2.0 | — | Dans un aperçu qui affiche l'appli dans un cadre, la caméra est refusée sans explication ; la lecture de `navigator.serviceWorker` pouvait y lever une exception. | Cas non prévu. | Revue du code avant publication | Message dédié (« ouvre l'appli à son adresse https ») et accès protégés. | Essai F52 |
| D41 | 0.2.0 | — | Sur de petits trous (1 mm par pixel), un reste de bord était encore compté comme un tir (banc : 1 en trop sur 40). | La règle de D09 comparait la tache à un quart de l'aire du trou voisin : sur un petit trou, le reste de bord pèse davantage. | Banc d'essai relancé après D09 | Plafond en pixels ajouté pour les petits trous (12 px², sans dépasser la moitié du trou voisin). | Tests « reste de bord sur de petits trous » et « trous minuscules voisins », banc relancé en entier |
| D42 | 0.2.0 | — | Sur un petit écran (320 × 568), le champ de distance de l'échelle était recouvert par le bouton principal. | Le bouton principal reste collé en bas de l'écran, par-dessus la fiche qui défile. | Sorties brutes du contre-essai du testeur (interrompu) | Le bouton principal s'efface pendant la saisie de l'échelle ; le formulaire s'arrête au-dessus de la barre d'onglets. | Essai F58 (champ et bouton réellement touchables, deux tailles d'écran) |
| D43 | 0.2.0 | — | Au clavier, le focus retombait sur la page après la prise de référence et après l'enregistrement. | Un bouton qui se désactive perd le focus. | Sorties brutes du contre-essai du testeur (interrompu) | Focus replacé sur le bouton principal après la référence, sur « Copier pour le coach » après l'enregistrement. | Essai F47 |
| D44 | 0.2.1 | N1 | Une série interrompue, proposée à la reprise, était écrasée sans avertissement dès qu'on commençait une autre série. | Le brouillon de la nouvelle série remplaçait l'ancien. | Contre-essai indépendant de la 0.2.0 | Avant toute nouvelle série, la série interrompue est rangée dans les séries enregistrées, avec une note. Si le rangement échoue, la nouvelle série ne démarre pas. | Essai F60 |
| D45 | 0.2.1 | N2 | Au clavier, le focus retombait sur la page après « Valider l'échelle » et après le choix d'un tir dans la bande. | Le formulaire se referme et la bande est redessinée : l'élément qui avait le focus disparaît. | Contre-essai indépendant de la 0.2.0 | Focus rendu à « Étalonner l'échelle », à la puce du tir choisi, et à « Ajouter un impact » quand il n'y a plus rien à retirer. | Essai F62 |
| D46 | 0.2.1 | N3 | Une distance de tir décimale s'écrivait avec un point (« à 12.5 m »). | La valeur était recopiée telle quelle. | Contre-essai indépendant de la 0.2.0 | Distance écrite avec une virgule dans les réglages, la fiche et le texte pour le coach. | Essai F40, test « distance décimale » |
| D47 | 0.2.1 | N4 | Deux boutons de confirmation affichaient le même libellé. | Libellé commun aux trois sorties de la fiche. | Contre-essai indépendant de la 0.2.0 | Chaque confirmation nomme son action ; un seul bouton armé à la fois. | Essai F43 |
| D48 | 0.2.1 | 22 | Au clavier, la zone surveillée ne pouvait pas être déplacée (reste du défaut 22). | Seul le glissement au doigt déplaçait le cadre. | Contre-essai indépendant de la 0.2.0 | Au cadrage, hors pointage, les flèches déplacent le cadre, avec butée aux bords. | Essai F62 |
| D49 | 0.2.1 | 25 | Sur un groupement serré, les numéros se recouvraient sur l'image (reste du défaut 25). | Chaque numéro était posé au même endroit par rapport à son impact. | Contre-essai indépendant de la 0.2.0 | Les numéros partent vers l'extérieur du groupement et s'écartent entre eux ; un trait les relie à leur impact quand ils s'en éloignent. | Essai F61, tests « étiquettes » |
| D50 | 0.2.1 | 9 | En 320 × 568, au cadrage, « Étalonner l'échelle » et « Pointer le centre » étaient sous le bouton principal tant qu'on ne faisait pas défiler (reste du défaut 9). | Ces deux outils venaient après le réglage de la zone. | Contre-essai indépendant de la 0.2.0 | Au cadrage, les deux outils passent avant le réglage de la zone. | Essai F58 (touchables au repos, sans défiler) |
| D51 | 0.2.2 | N5 | Près du bord de l'image, les numéros d'un groupement étaient repoussés hors du cadre : 4 numéros sur 5 illisibles. | Le placement des numéros les écartait du groupement sans tenir compte des limites de l'image. | Troisième testeur indépendant, contre-essai de la version 0.2.1 publiée | Le placement reçoit les limites de l'image : aucun numéro ne s'approche à moins de 10 px d'écran du bord, et ceux qui sont bloqués par le bord laissent les autres s'écarter. | Essai F61 (coin de l'image), tests « étiquettes : avec un cadre » ; contrôle négatif : F61 échoue sur la 0.2.1 en ligne (numéro à −21,2 px du bord) |
| D52 | 0.2.2 | N6 | Sur le tracé de la fiche de résultat, les numéros d'un groupement serré s'empilaient : un seul lisible sur huit. | Le tracé dessinait une pastille numérotée à la place exacte de chaque impact, sans écarter les pastilles. | Troisième testeur indépendant, contre-essai de la version 0.2.1 publiée | Sur le tracé, chaque impact est un point à sa vraie place ; son numéro est posé à côté, avec le même placement que sur l'image, sans recouvrir un autre numéro ni cacher un impact ; un trait relie les numéros qui ont dû s'éloigner. | Essai F61 (tracé de la fiche : 11 points, 11 numéros), essais F11, F38 et F56 adaptés au nouveau tracé, test « étiquettes : avec un dégagement » |
| D53 | 0.2.2 | N7 | La mention de rangement était collée à la note du tireur, sans ponctuation : « Vent de gauche Série interrompue, rangée automatiquement. » | Les deux textes étaient joints par une simple espace. | Troisième testeur indépendant, contre-essai de la version 0.2.1 publiée | La note du tireur est close par un point si elle n'a pas déjà une ponctuation finale : « Vent de gauche. Série interrompue, rangée automatiquement. » | Essai F60 (note relue dans le stockage) |
| D54 | 0.2.2 | N8 | Avec une série à reprendre, toucher « Ouvrir la caméra » rangeait la série même quand la caméra ne s'ouvrait pas : la reprise disparaissait sans qu'une série commence, et le message de rangement recouvrait l'alerte caméra. | Le rangement était fait avant la demande d'ouverture de la caméra. | Troisième testeur indépendant, contre-essai de la version 0.2.1 publiée | La série interrompue n'est rangée qu'une fois la caméra ouverte. Si la caméra ne s'ouvre pas, rien n'est rangé et la reprise reste proposée. Si le rangement échoue, la caméra est relâchée. | Essai F60 (caméra absente), essai F63 (caméra qui s'ouvre) ; contrôle négatif : F60 échoue sur la 0.2.1 en ligne |
| D55 | 0.2.2 | remarque sur D47 | « Effacer cette série » touché une fois, puis « Reprendre » : le bouton d'effacement restait armé 6 s, caché. Aucun effet constaté. | La reprise ne désarmait pas la confirmation en cours. | Troisième testeur indépendant, contre-essai de la version 0.2.1 publiée | La reprise désarme le bouton d'effacement. | Essai F64 ; contrôle négatif : F64 échoue sur la 0.2.1 en ligne |

## Testeur indépendant

Un agent qui n'a pas écrit le code a cherché à casser la version 0.1.0 avec ses propres essais : 0 défaut bloquant, 9 gênants, 16 mineurs. Son rapport complet : `essais/rapport-testeur-0.1.0.md`.

| Défaut du testeur | Suite donnée |
| --- | --- |
| 1 | corrigé : D08 |
| 2 | corrigé : D09, D10 |
| 3 | corrigé : D11 |
| 4 | corrigé : D12 |
| 5 | corrigé : D13 |
| 6 | corrigé : D14 |
| 7 | corrigé : D15 |
| 8 | corrigé : D16 |
| 9 | corrigé : D17, D50 |
| 10 | corrigé : D18 |
| 11 | corrigé : D19 |
| 12 | corrigé : D20 |
| 13 | corrigé : D21 |
| 14 | corrigé : D22 |
| 15 | corrigé : D23 |
| 16 | corrigé : D24 |
| 17 | corrigé : D25 |
| 18 | corrigé : D26 |
| 19 | corrigé : D27 |
| 20 | corrigé : D28 |
| 21 | corrigé : D29 |
| 22 | corrigé : D30, D48 |
| 23 | corrigé : D31 |
| 24 | corrigé : D32 |
| 25 | corrigé : D33, D49 |
| soupçon 1 | cause du défaut 1 : confirmée, corrigée par D08 |
| soupçon 2 | cause du défaut 2 : c'était le bord du trou sur le trait, pas la secousse ; corrigé par D09 |
| soupçon 3 | confirmé, corrigé par D34 |
| soupçon 4 | geste désactivé par D14 ; à vérifier sur le téléphone (T12) |
| soupçon 5 | couvert par D23 : la nouvelle série reprend une référence |
| soupçon 6 | confirmé, corrigé par D35 |
| soupçon 7 | confirmé, corrigé par D36 |

Essais que le testeur n'avait pas pu lancer, et ce qui les couvre maintenant :

| Essai du testeur | Couvert par |
| --- | --- |
| B7, lisibilité de la fiche à 30 tirs | F33 (capture `essais/captures/F33_trente_tirs_fiche.png`) |
| C14, marquage des impacts ajoutés à la main | F56 |
| C23, justesse dans une zone réduite et déplacée | F57 |
| C24, page en arrière-plan | non lancé : impossible sans téléphone |
| E5, formulaire d'échelle sur petit écran et en paysage | F58 |
| F6, lecteur d'écran réel | non lancé : pas d'outil |
| G9, refus de la caméra | F22 et F52 |
| G10, zoom et choix de caméra | non lancé : la caméra d'essai n'en propose pas |
| H5, mise à jour du cache | F55 |
| I7, stockage qui se remplit | F51 |

### Contre-essai indépendant de la version 0.2.0

Le 24 décembre 2026, un second testeur indépendant a rejoué les scripts du premier sur la version 0.2.0, puis ses propres essais. Son rapport signé : `essais/rapport-testeur-0.2.0.md`. Il n'a ni lu ni lancé la suite de l'auteur.

| Verdict du testeur | Défauts (25) | Soupçons (7) |
| --- | --- | --- |
| corrigé | 21 | 4 |
| partiellement corrigé | 4 | 1 |
| non corrigé | 0 | 0 |
| non revérifié | 0 | 2 |

Suite donnée dans la version 0.2.1 :

| Constat du contre-essai | Suite |
| --- | --- |
| Défaut 1, partiel : à 0,15 s d'écart, deux trous dont les bords sont à 2,5 mm comptent pour un seul | non corrigé ; la limite connue est réécrite pour dire exactement cela |
| Défaut 9, partiel : en 320 × 568, outils d'échelle et de centre sous le bouton principal au cadrage | corrigé : D50 |
| Défaut 22, partiel : zone non déplaçable au clavier | corrigé : D48 |
| Défaut 25, partiel : numéros qui se recouvrent sur un groupement serré | corrigé : D49 |
| N1, gênant : série à reprendre écrasée par la suivante | corrigé : D44 |
| N2, mineur : deux pertes de focus au clavier | corrigé : D45 |
| N3, mineur : distance décimale écrite avec un point | corrigé : D46 |
| N4, mineur : deux confirmations au libellé identique | corrigé : D47 |
| Soupçons S2 et S5, non revérifiés | restent ouverts : S5 demande une vraie caméra |

### Contre-essai indépendant de la version 0.2.1 publiée

Le 24 décembre 2026, de 08:23 à 08:34 UTC, un troisième testeur indépendant a vérifié les corrections D44 à D50 sur la version publiée, à son adresse réelle, avec ses propres scripts (Chromium 158, format iPhone). Il n'a ni lu ni lancé la suite de l'auteur. Son rapport signé : `essais/rapport-testeur-0.2.1.md` ; ses scripts, ses relevés et 6 de ses 44 captures : `essais/contre-essai-0.2.1/`. Verdict : 7 corrections confirmées sur 7, parcours complet réussi (11 étapes, dont deux ouvertures sans réseau), aucune erreur de console, 4 défauts nouveaux, tous mineurs.

| Correction | Verdict du testeur | Constat |
| --- | --- | --- |
| D44 | corrigé | Série interrompue de 5 tirs rangée dans Séries avec sa note ; la nouvelle série (2 tirs) ne l'écrase pas ; stockage plein : la nouvelle série est refusée et le brouillon reste intact |
| D45 | corrigé | Focus sur « Étalonner l'échelle » aux 12 relevés, sur la puce du tir choisi, puis sur « Ajouter un impact » à 0 tir ; aucun relevé sur la page |
| D46 | corrigé | « 12,5 m » dans les réglages, la fiche, le texte du coach et la liste des séries, en navigateur français comme anglais |
| D47 | corrigé | Six libellés de confirmation distincts ; un seul bouton armé à chacun des 3 relevés |
| D48 | corrigé | 4,8 px par appui, 24 px avec Maj ; butées en (0 ; 0) et (288 ; 288) ; série sur zone placée au clavier : 6 comptés sur 6 |
| D49 | corrigé sur l'image | Écart minimal entre deux numéros : 19,5 px pour des pastilles de 18 px, aux 7 relevés et aux 3 tailles d'écran ; réserves N5 et N6 |
| D50 | corrigé | En 320 × 568, les deux outils sont entre 242 et 298 px, visibles sans défiler, dans les 3 cas essayés |

Défauts nouveaux relevés par ce contre-essai :

| Gravité | Défaut | Suite donnée |
| --- | --- | --- |
| mineur | Près du bord de l'image, les numéros sont repoussés hors du cadre et coupés | corrigé : D51 |
| mineur | Sur le tracé de la fiche de résultat, les numéros d'un groupement serré s'empilent | corrigé : D52 |
| mineur | La note de rangement est collée à la note du tireur, sans ponctuation | corrigé : D53 |
| mineur | La série à reprendre est rangée même quand la caméra ne s'ouvre pas, et le message de rangement recouvre l'alerte caméra | corrigé : D54 |
| remarque | « Effacer cette série » armé puis « Reprendre » : le bouton reste armé 6 s, caché, sans effet constaté | corrigé : D55 |
| remarque | En 320 × 568, la réglette « Taille de la zone » reste en partie sous le bouton principal : il faut faire défiler | non corrigé : ajouté aux limites connues |

Non vérifié par le testeur : D44 avec une caméra qui s'ouvre ; D48 sur une image de caméra non carrée ; D49 sur des groupements serrés détectés (impacts posés à la main) ; passage d'un téléphone déjà en 0.2.0 vers la 0.2.1 ; et tout ce qui demande un iPhone.

Les corrections D51 à D55 de la version 0.2.2 sont postérieures au dernier contre-essai : elles sont vérifiées par la suite de l'auteur et par un contrôle négatif (les essais concernés échouent sur la version précédente), pas encore par un testeur indépendant.

## Limites connues, non corrigées

- Trou peu contrasté dans le visuel noir : peut ne pas être compté (banc : scénario « trous peu contrastés »).
- Second tir dans le même trou, ou à moins de 1 mm du premier : invisible ou mal placé.
- Deux trous dont les bords sont à moins de 3 mm, tirés à moins de 0,4 s d'écart : peuvent être comptés comme un seul (banc : « Trois tirs par seconde » ; contre-essai : 9 tirs sur 10 à 0,15 s).
- Groupement serré : les cercles se recouvrent sur l'image ; les numéros, eux, sont écartés.
- Écran de 320 × 568 px, au cadrage : la réglette « Taille de la zone » est en partie sous le bouton principal, il faut faire défiler pour l'atteindre.

## Aperçu enregistré dans Claude

L'appli est aussi enregistrée comme aperçu privé dans Claude, pour l'essayer sur la cible simulée. Contrôle dans le visualiseur d'essai, en fenêtre large puis au format téléphone (390 × 657 px) : la page démarre, la note « Aperçu : ici, le navigateur bloque la caméra » s'affiche, une série sur cible simulée compte ses tirs, la fiche s'ouvre et la série s'enregistre. Captures : `essais/captures/apercu-heberge.png` et `essais/captures/apercu-heberge-telephone.png`. Deux refus attendus dans la console, sans effet : le mode hors ligne et le maintien de l'écran allumé. Non vérifié : cet aperçu dans l'appli Claude du téléphone.

## Non testé ici

- Safari sur iPhone et appli installée sur l'écran d'accueil : seul Chromium est disponible dans l'atelier.
- Vraie caméra, vraie optique, vrais trous, lumière du stand.
- Zoom et choix de la caméra : la caméra d'essai de Chromium n'en propose pas.
- Geste « tirer vers le bas pour rafraîchir », fermeture puis réouverture de l'appli, mise en arrière-plan, verrouillage de l'écran.
- Lecteur d'écran réel et texte agrandi.
- Maintien de l'écran allumé pendant la série.
- Rotation du téléphone en cours de série.
