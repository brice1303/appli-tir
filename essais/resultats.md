# Résultats du banc d'essai du détecteur

Cible **simulée**, avec vérité terrain. 5 tirages aléatoires par scénario, 8 images traitées par seconde.
Ces chiffres mesurent l'algorithme, pas une vraie caméra ni une vraie optique : seuls des essais au stand le feront.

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

Généré par `node essais/banc.mjs --ecrire`.
