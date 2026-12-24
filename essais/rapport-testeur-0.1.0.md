# Rapport du testeur indépendant — Appli Tir 0.1.0

- Date : 22/12/2026. Appli servie sur `http://127.0.0.1:8080/index.html`.
- Navigateur : Chromium sans écran (HeadlessChrome 158), piloté par Playwright (Python), format téléphone 390 × 844, tactile, sauf mention contraire.
- Mes scripts, sorties et captures sont dans `/tmp/testeur/` (scripts `t_*.py`, résultats `res_*.json` et `sortie_*.txt`, captures `*.png`). Je n'ai lu ni lancé `essais/navigateur/test_appli.py`. Aucun fichier du projet n'a été modifié, hors ce rapport.
- Durée : le temps prévu (20 minutes) a été dépassé ; les essais ont été arrêtés à la demande de la session principale. Ce qui n'a pas tourné est marqué « non lancé ».
- Toutes les mesures de détection viennent de la cible simulée ou de la mire de Chromium. Rien ici ne vaut pour une vraie caméra.

## 1. Bilan

| Gravité | Nombre |
| --- | --- |
| Bloquant | 0 |
| Gênant | 9 |
| Mineur | 16 |

Ce qui tient bien : le parcours complet, la justesse des calculs (mes recalculs donnent les mêmes chiffres que la fiche), le comptage à cadence normale (un tir toutes les 0,7 s ou plus), le hors ligne, la résistance à l'injection de HTML, l'absence d'erreur console sur le parcours normal.

Ce qui casse le plus : le comptage à 2 tirs par seconde, le paysage, le pointage en haut de l'image, plusieurs pertes de données sans avertissement.

## 2. Tableau des essais

Verdicts : réussi / défaut (numéro en section 3) / non lancé.

### A. Parcours complet et justesse (`t_justesse.py`, `res_A.json`)

| N° | Ce que j'ai fait | Attendu | Observé | Verdict |
| --- | --- | --- | --- | --- |
| A1 | Accueil, « Essayer sur une cible simulée » | Passage au cadrage, zone sur toute l'image | Phase cadrage, image 480 × 480, zone 480 | réussi |
| A2 | Échelle en cadrage : deux repères à 100 px, saisie 50 mm | 0,5 mm par pixel | 0,5 ; message « 1 pixel = 0,50 mm » | réussi |
| A3 | Pointer le centre en (240 ; 240) | Centre mémorisé | Centre (240 ; 240), texte « Centre de la cible pointé » | réussi |
| A4 | Prendre la référence | Bouton bloqué pendant les 8 images, puis série | « Référence en cours… », bouton désactivé, puis « Référence prise. Tu peux tirer. » | réussi |
| A5 | Série de 8 tirs toutes les 1,5 s, comparaison à `source.simu.verite` | 8 impacts, aux bons endroits | 8 sur 8, aucun en trop ; écart de position 0,35 à 2,33 px (0,2 à 1,2 mm) ; délai entre le tir et le compte 0,48 à 0,61 s | réussi |
| A6 | Recalcul indépendant de la dispersion, du rayon moyen, de l'écart au centre | Mêmes valeurs que la fiche | Recalcul 61,55 / 22,45 / 15,97 mm ; fiche 61,6 / 22,5 / 16,0 mm. Face à la vérité terrain : −0,36 / +0,14 / +0,40 mm | réussi |
| A7 | Recalcul de la correction, 0,25 MOA à 25 m | 6 clics à gauche, 7 en haut, 1,82 mm par clic | Fiche : « 6 clics vers la gauche, 7 clics vers le haut. Un clic vaut 1,82 mm à 25 m » | réussi |
| A8 | Même chose en MRAD : 0,1 mrad à 50 m, nouvelle série | 5,00 mm par clic ; 3 à gauche, 1 en haut (recalcul) | « 3 clics vers la gauche, 1 clic vers le haut. Un clic vaut 5,00 mm à 50 m » | réussi |
| A9 | « Copier pour le coach », lecture du presse-papiers | Texte copié identique au texte affiché, mêmes chiffres que la fiche | Copie identique. Mais le texte n'a ni écart au centre ni correction en clics, et écrit « 61.6 » quand la fiche écrit « 61,6 » | défaut 14 |
| A10 | Notes, enregistrement, onglet Séries, rechargement, détail | Série gardée avec ses notes | Présente après rechargement, détail identique, notes dans le texte | réussi |
| A11 | Suppression en deux appuis séparés | Demande de confirmation, puis suppression | « Confirmer la suppression définitive », puis liste vide | réussi |
| A12 | Calibre « 9 mm » dans les réglages | Diamètre mis à 9 | Diamètre 9, réglages stockés | réussi |

### B. Longue série et cadence (`t_longue.py`, `t_longue2.py`, `t_rafale.py`)

| N° | Ce que j'ai fait | Attendu | Observé | Verdict |
| --- | --- | --- | --- | --- |
| B1 | `?tirs=30&intervalle=700`, graines 3, 1 et 7 | 30 comptés à chaque fois | 31 (graine 3), 30, 30. Aucun manqué. L'impact en trop est le 15e, en (260 ; 418) | défaut 2 |
| B2 | Même série graine 3, trois fois de plus | 30 | 30, 30, 30 : l'impact en trop ne revient pas | réussi |
| B3 | `?tirs=12&intervalle=500&graine=3`, cinq fois | 12 | 10, 11, 10, 11, 10. Aucun en trop | défaut 1 |
| B4 | `?tirs=10&intervalle=300` (deux graines) et `intervalle=150` | 10 | 10 et 10 à 300 ms ; 9 à 150 ms | réussi à 300 ms, défaut 1 à 150 ms |
| B5 | Ralentissement sur 30 tirs | Cadence tenue | 8,0 images analysées par seconde du début à la fin ; 11 à 12 ms par image en moyenne, 44 ms au pire ; aucune image jugée instable ; délai tir-compte 0,40 à 0,65 s | réussi |
| B6 | Bande de tirs à 30 puces | Utilisable, sans déborder | Dernière puce visible, défilement automatique vers la droite ; retour manuel au début possible et conservé ; page large de 390 px, pas de débordement | réussi |
| B7 | Fiche de résultat à 30 tirs | Lisible | Fiche affichée, « Tirs : 30 » ou 31 dans le texte ; captures prises mais lisibilité du tracé non examinée | non lancé (temps écoulé) |

### C. Enchaînements inhabituels (`t_enchainements.py`, `t_double.py`)

| N° | Ce que j'ai fait | Attendu | Observé | Verdict |
| --- | --- | --- | --- | --- |
| C1 | Onglets Séries puis Réglages en pleine série, retour sur Tir | Le comptage continue | 2, puis 4 sur Séries, 6 sur Réglages, 8 sur 8 au retour | réussi |
| C2 | Rechargement de la page après 3 impacts | Avertissement ou reprise | Retour à l'accueil, 0 impact, rien de stocké, aucun avertissement | défaut 6 |
| C3 | Double appui sur « Essayer sur une cible simulée » | Une seule source | Cadrage normal | réussi |
| C4 | Double appui sur « Prendre la référence » | Second appui ignoré | Référence normale, puis 4 sur 4 | réussi |
| C5 | Double appui sur « Terminer la série », 4 tailles d'écran | Rien de destructeur | Fiche affichée ; le second appui tombe sur un texte, le tracé ou le champ de notes | réussi |
| C6 | Double appui sur « Enregistrer la série » | Une seule série | 1 série | réussi |
| C7 | Double appui sur « Supprimer la série » (26 ms d'écart) | Pas de suppression sans vraie confirmation | Série supprimée | défaut 7 |
| C8 | Double appui sur « Nouvelle série, même cible », 4 tailles d'écran | Nouvelle série en cours | La nouvelle série est aussitôt terminée, fiche « 0 tir » | défaut 10 |
| C9 | Double appui sur « Annuler le dernier » | Deux impacts retirés | 5 puis 3 | réussi |
| C10 | « Arrêter » pendant la prise de référence | Retour propre à l'accueil | Accueil, pas de passage fantôme en série, relance puis 3 sur 3 | réussi |
| C11 | Étalonner l'échelle et pointer le centre pendant la série | Pas d'impact parasite, comptage intact | Aucun impact ajouté par les appuis, 8 sur 8, échelle 0,5 | réussi |
| C12 | « Annuler le dernier », attente 5 s | Le trou annulé n'est pas recompté | 4 puis 3, toujours 3 après 5 s ; tout annuler donne 0, bouton désactivé, toujours 0 après 5 s | réussi |
| C13 | « Ajouter un impact » puis appui sur l'image | Impact ajouté | Ajouté à 57 px du haut et plus bas ; ignoré dans la bande du haut | défaut 4 |
| C14 | Marquage « ajouté à la main » dans la bande, la fiche et le texte | Puce en pointillé, astérisque | Non vérifié | non lancé (temps écoulé) |
| C15 | Terminer, enregistrer, « Nouvelle série, même cible », quatre fois | Anciens impacts ignorés | 3 sur 3 à chaque série, 4 séries stockées | réussi |
| C16 | Ouvrir le formulaire d'échelle, « Arrêter », relancer ; variante par « Changer de cible » | Formulaire refermé | Formulaire encore affiché sans repères ; valider affiche « Cannot read properties of undefined (reading 'x') » | défaut 11 |
| C17 | Enregistrer, puis taper des notes | Notes gardées ou bouton réactivé | Bouton figé sur « Série enregistrée », notes absentes de la série stockée | défaut 5 |
| C18 | Terminer après 3 tirs sur 8, attendre, « même cible » | Seuls les tirs de la nouvelle série comptent | 4 des 5 trous apparus pendant la fiche sont comptés dans la série 2 (12 pour 8 programmés) | défaut 15 |
| C19 | Séries de 0, 1 et 2 tirs | Fiche cohérente, sans erreur | « Aucun impact », dispersion 0, avis « Moins de trois tirs » ; liste « aucun tir » | réussi |
| C20 | Quitter la fiche sans enregistrer (« même cible », « Changer de cible ») | Avertissement | Série abandonnée sans avertissement | défaut 16 |
| C21 | Zone à 50 %, glissée au-delà du bord ; zone à 20 % | Zone bornée à l'image | Bornée en (240 ; 240 ; 240) ; 96 px à 20 % | réussi |
| C22 | Appui sur « Prendre la référence » juste après un glissement rapide de la zone | Appui pris en compte | Ignoré à 0 et 300 ms, pris à 700 ms et après un glissement lent | défaut 24 |
| C23 | Justesse d'une série en zone réduite et déplacée | Impacts de la zone comptés | L'essai a buté sur C22 | non lancé |
| C24 | Page mise en arrière-plan ou gelée pendant la série | Reprise correcte | Le gel par l'outil n'a pas arrêté la page : essai sans valeur | non lancé |

### D. Saisies limites (`t_saisies.py`, `t_virgule.py`)

| N° | Ce que j'ai fait | Attendu | Observé | Verdict |
| --- | --- | --- | --- | --- |
| D1 | Distance d'échelle : −50, 0, vide, « abc » | Refus | Refus par le navigateur, formulaire maintenu, échelle inchangée (message du navigateur en anglais ici, car Chromium est en anglais) | réussi |
| D2 | Distance d'échelle « 12.5 », « 1e3 » | Acceptées | 0,0625 mm/px ; « 1e3 » vaut 1000 | réussi |
| D3 | Distance d'échelle « 62.25 » | Acceptée | Refusée : le champ n'admet qu'une décimale | défaut 13 |
| D4 | « 12,5 » avec Chromium lancé en français | 12,5 | 12,5 ; « 0,25 » donne 0,25 | réussi |
| D5 | « 12,5 » avec un navigateur dont l'interface n'est pas en français | 12,5 ou refus | 125, sans message ; « 0,25 » devient 25 (181,81 mm par clic) | défaut 12 |
| D6 | Deux repères au même endroit | Refus | « Les deux repères sont trop proches. » | réussi |
| D7 | Distance d'échelle 1 000 000, 1 000 000 000, 999 999 999 999, puis fiche | Refus ou fiche normale | 0,06 s ; puis 3,1 s et 326 956 cercles ; puis page figée | défaut 8 |
| D8 | Réglages vides, à zéro, négatifs, énormes | Refus clair ou valeur ignorée avec message | Vide et ≤ 0 : valeur effacée mais « Réglages enregistrés. » ; 99 999 999 m et 500 mm de diamètre acceptés malgré les bornes du champ. Aucune erreur, fiche sans correction quand il manque le clic ou la distance | défaut 13 |
| D9 | Arme et notes avec `<b>x</b>`, `<img onerror>`, `<script>`, guillemets, émoji, texte de droite à gauche, 4 093 caractères | Aucune injection, texte intact | Aucun élément injecté, aucun script lancé, notes identiques après rechargement, pas de débordement | réussi |
| D10 | Options d'adresse : `tirs=abc`, `-5`, `0`, `2.7`, `graine=abc`, `forme=portrait`, `demo=1` | Pas d'erreur | 0 tir pour abc, −5, 0 ; 3 pour 2.7 ; portrait 360 × 640, 3 sur 3 ; aucune erreur | réussi |

### E. Tailles d'écran (`t_ecrans.py`, captures `E_*.png`)

| N° | Ce que j'ai fait | Attendu | Observé | Verdict |
| --- | --- | --- | --- | --- |
| E1 | 390 × 844 : 8 états (accueil, cadrage, formulaire d'échelle, série, fiche, liste, détail, réglages) | Rien ne déborde, tout est atteignable | Aucun débordement, aucun bouton sous 44 px, tout atteignable ; un texte d'aide passe sous le bouton principal | réussi (voir défaut 25) |
| E2 | 430 × 932 : mêmes états | Idem | Aucun débordement, tout atteignable | réussi |
| E3 | 320 × 568 : mêmes états sauf formulaire d'échelle | Idem | Aucun débordement horizontal ; mais outils masqués et image hors écran au moment de pointer | défaut 9 |
| E4 | 844 × 390 (paysage) : mêmes états sauf formulaire d'échelle | Image de la cible utilisable | Image de 60 × 60 px | défaut 3 |
| E5 | Formulaire d'échelle à 320 × 568 et en paysage | Utilisable | Mes appuis n'ont pas atteint l'image, sortie de l'écran | non lancé |

### F. Accessibilité (`t_a11y.py`, `res_F.json`)

| N° | Ce que j'ai fait | Attendu | Observé | Verdict |
| --- | --- | --- | --- | --- |
| F1 | Étiquette de chaque champ | Toutes présentes | 3 zones de texte en lecture seule sans étiquette | défaut 20 |
| F2 | Nom de chaque bouton, y compris ceux de la liste | Tous nommés | Tous nommés ; `lang="fr"`, titre présent, zoom non bloqué | réussi |
| F3 | Contraste des textes gris | 4,5 pour 1 au moins | 6,86 pour 1 sur blanc ; texte d'exemple des champs 4,61 | réussi |
| F4 | Contraste des autres textes | 4,5 pour 1 au moins | Blanc sur rose : 3,5 pour 1 | défaut 21 |
| F5 | Parcours au clavier (Tab, Entrée, Espace, flèches) | Tout faisable | Boutons, onglets, curseur de zone, enregistrement, suppression : oui, contour de 3 px visible. Pointage sur l'image impossible, focus perdu à chaque étape | défaut 22 |
| F6 | Lecteur d'écran réel, texte agrandi | — | — | non lancé (pas d'outil) |

### G. Caméra simulée par Chromium (`t_camera.py`, `res_G.json`)

| N° | Ce que j'ai fait | Attendu | Observé | Verdict |
| --- | --- | --- | --- | --- |
| G1 | Double appui sur « Ouvrir la caméra » | Une caméra, cadrage | 1920 × 1080, une piste active, zone 756 px (70 %), cadre 390 × 219 | réussi |
| G2 | Référence, puis 60 s sur la mire animée | Pas d'avalanche de faux impacts | 0 impact en 60 s. 180 images sur 481 jugées instables ; le message alterne entre « Image stable » et « Image instable : analyse en attente ». 17 à 23 ms par image | réussi |
| G3 | Échelle, centre, fiche, enregistrement en mode caméra | Série stockée, source caméra | Échelle 0,5, fiche « 0 tir », source « camera » | réussi |
| G4 | « Changer de cible » en mode caméra | Repères remis à zéro ou signalés | Échelle et centre de l'ancienne cible gardés sans message | défaut 18 |
| G5 | Diagnostic | Lignes exactes | Caméra, 1920 × 1080, 20 images par seconde, zone 756 px analysée en 480 px, hors ligne « oui » | réussi |
| G6 | « Arrêter », puis rouvrir | Caméra libérée | Piste « ended », vidéo détachée, réouverture correcte | réussi |
| G7 | Caméra sans interface d'autorisation | Message clair en français | « La caméra n'a pas pu démarrer : Not supported Tu peux essayer… » | défaut 19 |
| G8 | Aucune caméra | Message clair | « Aucune caméra trouvée sur cet appareil. […] », cible simulée toujours possible | réussi |
| G9 | Refus de l'autorisation par l'utilisateur | Message « Accès à la caméra refusé… » | — | non lancé (temps écoulé) |
| G10 | Scène de caméra fixe, vrais trous, zoom, choix de caméra | — | — | non lancé (une seule caméra simulée, pas de vidéo de cible préparée) |

### H. Hors ligne et I. Stockage (`t_horsligne.py`, `res_HI.json`)

| N° | Ce que j'ai fait | Attendu | Observé | Verdict |
| --- | --- | --- | --- | --- |
| H1 | Première visite | Mise en cache | 14 fichiers en cache, page prise en charge dès la première visite | réussi |
| H2 | Réseau coupé, rechargement | L'appli s'ouvre | Ouverte, tous les fichiers viennent du cache | réussi |
| H3 | Série complète hors ligne avec options d'adresse, enregistrement | Comme en ligne | 5 sur 5, série dans la liste | réussi |
| H4 | Hors ligne : `/`, `?demo=1`, page inconnue, icône, manifeste | Réponses du cache | Toutes servies ; la page inconnue rend l'accueil | réussi |
| H5 | Passage à une nouvelle version du cache | Ancien cache supprimé | — | non lancé (interdit de modifier `sw.js`) |
| I1 | Stockage au contenu illisible | L'appli repart à vide | Liste vide, réglages par défaut, nouvelle série enregistrée | réussi |
| I2 | Liste de séries contenant `null`, un nombre, des objets incomplets | Entrées invalides ignorées | Onglet Séries vide, exception, enregistrement impossible sans message | défaut 17 |
| I3 | Données d'une version future ; liste qui n'est pas un tableau | Pas d'erreur | Série lisible ; liste vide ; enregistrement correct | réussi |
| I4 | Stockage déjà plein à l'ouverture | Message, pas de perte silencieuse | Bascule en mémoire, diagnostic « Stockage durable : non » ; message affiché non relevé | réussi |
| I5 | Stockage bloqué par le navigateur | Message clair | « Série gardée jusqu'à la fermeture : ce navigateur bloque le stockage. » | réussi |
| I6 | 400 séries de 30 impacts (549 ko) | Liste rapide | Affichée en 0,18 s ; détail ouvert en 0,19 s mais hors de l'écran | défaut 23 |
| I7 | Stockage qui se remplit juste avant l'enregistrement | Bandeau d'erreur | — | non lancé (temps écoulé) |

### Erreurs console et exceptions

Relevées dans tous les essais (console, exceptions, requêtes ratées). Aucune, sauf les deux exceptions de l'essai I2 : `Cannot read properties of null (reading 'reglages')` et `Cannot read properties of null (reading 'id')`.

## 3. Défauts, du plus grave au plus bénin

### Gênants

**1. À 2 tirs par seconde, des impacts ne sont pas comptés.**
- Étapes : ouvrir `index.html?tirs=12&intervalle=500&graine=3`, « Essayer sur une cible simulée », « Prendre la référence », attendre la fin des tirs.
- Attendu : 12 tirs. Observé : 10, 11, 10, 11, 10 sur cinq passages. À 150 ms : 9 sur 10.
- À nuancer : le même réglage a donné 12, 12, 12 et 13 dans l'essai des tailles d'écran, où l'échelle et le centre étaient réglés avant la référence. À 700 ms, aucun manque sur six séries de 30 tirs ; à 800 ms et plus, aucun manque dans les essais A et C.
- Preuve : `sortie_B3.txt`, `res_B3.json`. Confiance : haute sur le fait, nulle sur la cause.

**2. Un impact peut être compté en trop, et on ne peut pas le retirer s'il n'est pas le dernier.**
- Étapes : `?tirs=30&intervalle=700&graine=3`, cible simulée, référence, attendre. Autre cas : `?tirs=12&intervalle=500&graine=3` en 844 × 390.
- Attendu : 30 (ou 12). Observé : 31 une fois sur quatre passages à 30 tirs, 13 une fois. À 30 tirs, l'impact en trop est le 15e, en (260 ; 418), à 179 px du centre, soit sur le trait d'un anneau.
- « Annuler le dernier » ne retire que le dernier : corriger le 15e oblige à retirer les 16 suivants.
- Preuve : `res_B.json`, `B_longue_g3.png`, `E_844x390_4_serie.png`. Confiance : haute, défaut intermittent (2 séries sur une vingtaine).

**3. En paysage, l'image de la cible mesure 60 × 60 px.**
- Étapes : écran 844 × 390, cible simulée.
- Attendu : image utilisable. Observé : cadre de 60 × 60 px, impacts illisibles, pointage impraticable. Le reste de la page ne déborde pas.
- Preuve : `E_844x390_4_serie.png`, `res_E.json` (`cadre: [60, 60]`). Confiance : haute.

**4. La consigne de pointage recouvre le haut de l'image : on ne peut rien y pointer.**
- Étapes : en série, « Ajouter un impact » (ou « Pointer le centre », « Étalonner l'échelle »), puis toucher l'image près du bord haut.
- Attendu : point posé. Observé en 390 × 844 : la consigne occupe de 8 à 52 px sur 390 (11 % de l'image). Les appuis à 8, 24 et 41 px du haut sont absorbés, ceux à 57 px et plus passent. En 320 de large, la consigne tient sur deux lignes et couvre 28 % de l'image.
- Le message temporaire (« Référence prise… ») s'affiche au même endroit et masque la consigne pendant 2,6 s.
- Preuve : `res_C_C03_C14_C15_C16.json`, `C15_consigne_390.png`. Confiance : haute.

**5. Les notes tapées après l'enregistrement sont perdues.**
- Étapes : terminer une série, « Enregistrer la série », puis écrire dans « Notes sur la série ».
- Attendu : notes enregistrées, ou bouton qui redevient « Enregistrer les changements ». Observé : bouton figé sur « Série enregistrée », notes absentes de la série stockée, alors que le texte « pour le coach » les affiche.
- Preuve : `sortie_C.txt` (essai C09), `C09_notes_apres_enregistrement.png`. Confiance : haute.

**6. Recharger la page en pleine série efface tout, sans avertissement.**
- Étapes : série en cours avec 3 impacts, recharger.
- Attendu : avertissement ou reprise. Observé : accueil, 0 impact, rien de stocké, aucune demande de confirmation.
- Preuve : `sortie_C.txt` (essai C02), `C02_apres_rechargement.png`. Confiance : haute.

**7. Un double appui sur « Supprimer la série » supprime sans vraie confirmation.**
- Étapes : Séries, ouvrir une série, toucher deux fois de suite « Supprimer la série ».
- Attendu : le second appui ne vaut pas confirmation. Observé : série supprimée, 26 ms entre les deux appuis. Le bouton de confirmation prend la place exacte du premier.
- Preuve : `sortie_C.txt` (essai C03e). Confiance : haute.

**8. Une très grande distance d'échelle fige l'appli à l'affichage de la fiche.**
- Étapes : « Étalonner l'échelle », deux repères, saisir 999999999999, valider, faire une série de 3 tirs, « Terminer la série ».
- Attendu : valeur refusée, ou fiche normale. Observé : valeur acceptée (« 1 pixel = 5 000 000 000,00 mm »), puis page figée : l'appui reste sans réponse après 20 s et la page ne répond plus. Avec 1 000 000 000 : 3,1 s, 326 956 cercles dans le tracé, page élargie à 399 px.
- Déclencheur improbable, conséquence lourde (série perdue).
- Preuve : `sortie_D.txt` (lignes D5), `D5_echelle_1000000.png`. Confiance : haute.

**9. En 320 × 568, les outils et l'image ne tiennent pas ensemble à l'écran.**
- Étapes : écran 320 × 568, cible simulée, série.
- Observé en série : la seconde rangée d'outils (« Ajouter un impact », « Annuler le dernier ») est cachée derrière « Terminer la série » ; il faut faire défiler. Observé en cadrage : une fois « Étalonner l'échelle » amené à l'écran par l'outil d'essai, l'image est entièrement sortie par le haut (de −242 à −4 px) et la consigne aussi.
- À nuancer : le défilement était celui de l'outil ; une main ferait peut-être défiler moins.
- Preuve : `E_320x568_4_serie.png`, `res_E.json`, `res_C_C03_C14_C15_C16.json` (C15, partie 320). Confiance : moyenne.

### Mineurs

**10. Double appui sur « Nouvelle série, même cible » : la série à peine ouverte est terminée.** Le second appui tombe sur « Terminer la série », qui apparaît sous le doigt. Fiche « 0 tir ». Vu sur les 4 tailles d'écran. Preuve : `res_C03h.json`.

**11. Formulaire d'échelle périmé et message d'erreur brut.** Étapes : poser deux repères (formulaire ouvert), « Arrêter », relancer la cible simulée ; ou « Terminer la série » puis « Changer de cible ». Le formulaire reste affiché sans repères ; « Valider l'échelle » affiche « Cannot read properties of undefined (reading 'x') ». Preuve : `C08_formulaire_perime.png`.

**12. Virgule décimale perdue quand l'interface du navigateur n'est pas en français.** « 12,5 » devient 125 et « 0,25 » devient 25, sans message : échelle ou clic faux d'un facteur 10 ou 100. Correct avec Chromium lancé en français. Preuve : `res_D1b.json`.

**13. Bornes des champs non respectées.** Distance de tir 99 999 999 m et diamètre 500 mm sont enregistrés et utilisés. Une valeur vide, nulle ou négative est effacée, mais le message dit « Réglages enregistrés. ». Une distance d'échelle à deux décimales (62,25) est refusée. Preuve : `sortie_D.txt` (D1, D2), `D2_distance_enorme.png`.

**14. Texte « Copier pour le coach » incomplet et écrit autrement que la fiche.** Il ne donne ni l'écart au centre ni la correction en clics, et utilise le point décimal (« 61.6 mm ») quand la fiche utilise la virgule. Preuve : `res_A.json` (clé `texte`).

**15. Les trous apparus pendant l'affichage de la fiche sont comptés dans la série suivante.** Étapes : `?tirs=8&intervalle=1500`, terminer après 3 impacts, attendre la fin des tirs simulés, « Nouvelle série, même cible ». 4 des 5 trous apparus entre-temps sont comptés dès les premières secondes ; la série 2 finit à 12 pour 8 tirs. Le message dit pourtant « les anciens impacts sont ignorés ». Preuve : `res_C_C03_C14_C15_C16.json` (C16).

**16. Une série non enregistrée est abandonnée sans avertissement** par « Nouvelle série, même cible » comme par « Changer de cible ». Preuve : `sortie_C.txt` (C13).

**17. Une entrée invalide dans le stockage bloque l'onglet Séries et l'enregistrement.** Avec `null` dans la liste des séries : onglet Séries vide (ni liste, ni message), exception, et « Enregistrer la série » ne fait plus rien, sans message. L'appli n'écrit pas elle-même une telle entrée. Preuve : `sortie_HI.txt` (`formes_inattendues`), `I_formes_inattendues_series.png`.

**18. « Changer de cible » en mode caméra garde l'échelle et le centre de l'ancienne cible**, sans le signaler. En cible simulée, ils sont remis à zéro. Preuve : `res_G.json` (`changer_de_cible`).

**19. Message d'erreur caméra en anglais brut.** « La caméra n'a pas pu démarrer : Not supported Tu peux essayer l'appli sur une cible simulée en attendant. » : texte anglais, point manquant, rien à faire d'indiqué. Preuve : `G2_refus.png`.

**20. Trois zones de texte sans étiquette** : `resultat-texte`, `detail-texte`, `diagnostic-texte`. Preuve : `res_F.json`.

**21. Contraste insuffisant du blanc sur rose** : 3,5 pour 1 (puce du dernier tir, 15 px gras ; même couple de couleurs pour les numéros sur l'image et le tracé). Seuil : 4,5. Preuve : `res_F.json`.

**22. Clavier.** Le pointage sur l'image (échelle, centre, ajout, déplacement de la zone) est impossible sans toucher : l'image ne prend pas le focus. Après chaque étape (cible simulée, référence, terminer, enregistrer, ouvrir un détail, supprimer), le focus retombe sur la page. Le compteur de tirs n'est pas annoncé aux lecteurs d'écran. Preuve : `res_F.json` (clé `clavier`).

**23. Le détail d'une série s'ouvre hors de l'écran** quand la liste a été défilée : la page reste à 391 px, le titre n'est pas visible. Preuve : `I_400_series_detail.png`.

**24. Appui perdu juste après un glissement rapide de la zone.** « Prendre la référence » touché moins de 0,3 s après un glissement rapide du cadre : aucun clic. À 0,7 s ou après un glissement lent : pris en compte. Vu avec des appuis synthétiques, pas à la souris ; à confirmer sur un téléphone. Preuve : sorties de `dbg_c14e.py` et `dbg_c14f.py`.

**25. Petits défauts d'affichage.** En 390 × 844, la dernière ligne du texte d'aide sous les outils passe sous le bouton principal. Sur un groupement serré, les cercles et numéros des impacts se recouvrent. L'échelle s'affiche avec deux décimales (« 0,06 mm » pour 0,0625). Les notes d'une série enregistrée ne se lisent que dans le texte pour le coach. Preuve : `C15_consigne_390.png`, `E_320x568_4_serie.png`.

## 4. Ce que je n'ai pas pu tester

1. Trois vérifications prêtes mais non lancées (temps écoulé, script `t_divers.py`) : refus de l'autorisation caméra par l'utilisateur ; stockage qui se remplit au moment d'enregistrer ; contre-essai du focus du champ d'échelle.
2. Mise en arrière-plan, verrouillage de l'écran, changement d'onglet du navigateur : le gel de page de l'outil n'a eu aucun effet.
3. Caméra sur une scène fixe ou une vraie cible : seule la mire animée de Chromium a servi. Zoom et choix de caméra : la caméra simulée n'en propose pas.
4. Safari sur iPhone, installation sur l'écran d'accueil, maintien de l'écran allumé, rotation en cours de série : aucun autre navigateur que Chromium.
5. Mise à jour du cache hors ligne lors d'un changement de version : il aurait fallu modifier `sw.js`.
6. Justesse d'une série dans une zone réduite et déplacée ; formulaire d'échelle en 320 × 568 et en paysage ; marquage des impacts ajoutés à la main ; lisibilité du tracé à 30 tirs.
7. Lecteur d'écran réel et texte agrandi.

## 5. Soupçons non reproduits

1. Cause des tirs manqués à 500 ms : le détecteur rattache un morceau voisin à l'impact qui vient d'être compté pendant 1,2 s (`fusionDelaiMs`). Deux trous proches tirés coup sur coup pourraient être fondus. Lu dans le code, non vérifié.
2. Cause de l'impact en trop : sa position sur le trait d'un anneau fait penser à la secousse du tir. Non vérifié.
3. `?graine=N` ne fige pas la position des tirs simulés : le même générateur sert au bruit de chaque image, donc le tirage dépend du moment où la série démarre. Lu dans le code ; expliquerait les écarts entre passages. Les essais « rejouables » du projet seraient alors moins rejouables qu'attendu.
4. Sur téléphone, tirer la page vers le bas pour la rafraîchir aurait le même effet que le défaut 6 : rien dans la feuille de style ne l'empêche.
5. Des gommettes collées entre deux séries, suivies de « Nouvelle série, même cible », seraient comptées comme des impacts (extension du défaut 15 à la caméra).
6. Après le second repère d'échelle, le champ de distance ne garderait pas le focus : vu une fois dans l'essai d'accessibilité (focus sur la page, frappe sans effet), pas isolé.
7. Stockage plein à l'ouverture : le message parlerait d'un navigateur « qui bloque le stockage » alors qu'il est plein, et les séries déjà enregistrées ne seraient plus visibles. Message non relevé.
