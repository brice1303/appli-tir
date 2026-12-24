# Essai au stand : ce que seul ton téléphone peut prouver

Les essais automatiques tournent dans Chromium, avec une vidéo d'essai à la place de la caméra. Ils ne prouvent rien sur la vraie caméra de l'iPhone, Safari, ton optique, ni la lumière du stand. Cette fiche couvre cette part.

## Avant de partir

1. Ouvre https://brice1303.github.io/appli-tir/ dans Safari, réseau disponible.
2. Touche « Essayer sur une cible simulée » : vérifie que la démonstration marche sur ton téléphone.
3. Partage > « Sur l'écran d'accueil » pour l'installer.
4. Coupe le réseau (mode avion), rouvre l'appli : elle doit s'ouvrir.

## Au stand, sans tirer

| N° | Geste | À relever |
| --- | --- | --- |
| T1 | « Ouvrir la caméra », accepter la demande | La caméra s'ouvre-t-elle ? Sinon, le message affiché |
| T2 | Viser la cible à travers ton montage | L'image est-elle nette ? Voit-on les anneaux ? |
| T3 | Onglet Réglages > Diagnostic > « Copier le diagnostic » | Coller le texte dans notre conversation |
| T4 | Régler la zone sur la cible, « Prendre la référence » | La série démarre-t-elle ? |
| T5 | Attendre une minute sans tirer | Le compteur doit rester à 0. Sinon, combien de fausses détections |
| T6 | « Étalonner l'échelle » sur deux repères de dimension connue | Les millimètres par pixel affichés |

## Au stand, en tirant

| N° | Geste | À relever |
| --- | --- | --- |
| T7 | Série de 5 tirs, bien espacés | Tirs réels, comptés, manqués, comptés à tort |
| T8 | Série de 10 tirs groupés | Mêmes chiffres, plus le délai ressenti entre le tir et le compte |
| T9 | « Terminer la série », « Enregistrer » | Les mesures paraissent-elles justes face à la cible ? |
| T10 | Même série mesurée par une autre appli, si possible | Dispersion annoncée par chaque appli |
| T11 | Filmer une série avec la caméra du téléphone à travers le montage | La vidéo, pour régler la détection sur de vraies images |

## Gestes à vérifier sur le téléphone

Ces points sont corrigés et testés dans Chromium, mais dépendent du navigateur du téléphone.

| N° | Geste | À relever |
| --- | --- | --- |
| T12 | Pendant une série, tirer la page vers le bas d'un coup de doigt | La page ne doit pas se recharger |
| T13 | Pendant une série avec au moins un tir, fermer Safari puis rouvrir l'appli | L'accueil doit proposer « Reprendre cette série » |
| T14 | Faire glisser le cadre de la zone, puis toucher aussitôt « Prendre la référence » | L'appui doit être pris du premier coup |
| T15 | Coucher le téléphone pendant le cadrage | L'image doit occuper la hauteur de l'écran, la fiche à droite |
| T16 | Toucher un numéro de la bande, puis « Retirer le tir n° … » | Le bon tir disparaît de l'image |
| T17 | « Étalonner l'échelle », second repère posé | Le clavier numérique doit s'ouvrir tout seul |

## Ce qui reste non testé tant que cette fiche n'est pas remplie

- Ouverture de la caméra arrière dans Safari sur iPhone, et dans l'appli installée sur l'écran d'accueil.
- Zoom et choix de la caméra (Chromium n'en propose pas dans les essais).
- Maintien de l'écran allumé pendant la série.
- Rotation du téléphone en cours de série.
- Mise en arrière-plan de l'appli et verrouillage de l'écran pendant une série.
- Lecteur d'écran (VoiceOver) et texte agrandi.
- Détection sur de vrais trous, avec ton optique et la lumière du stand.
- Tenue de la cadence d'analyse sur ton iPhone.
