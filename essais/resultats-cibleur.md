# Banc d'essai du repérage automatique

Résultats de simulation, produits par `node essais/banc-cibleur.mjs --ecrire`. Ce ne sont pas des résultats de terrain : le simulateur n'imite ni une vraie optique, ni la mise au point, ni le papier qui bat au vent.

Image analysée : 480 × 480 px. 7 cibles du catalogue, 5 positions par cible et par condition.

## Repérage de la cible

| Condition | Cibles trouvées | Erreur de centre médiane (px) | maximale (px) | Erreur d'échelle médiane (%) | maximale (%) |
| --- | --- | --- | --- | --- | --- |
| nominal | 35 sur 35 | 0,04 | 0,14 | 0,09 | 0,21 |
| cible à moitié taille | 35 sur 35 | 0,07 | 0,12 | 0,21 | 0,90 |
| bruit fort du capteur | 35 sur 35 | 0,06 | 0,14 | 0,09 | 0,23 |
| fond sombre derrière le carton | 35 sur 35 | 0,05 | 0,12 | 0,22 | 0,90 |
| éclairage en pente (de 55 % à 100 %) | 35 sur 35 | 0,06 | 0,16 | 0,08 | 0,26 |
| ombre portée sur la moitié basse (30 %) | 35 sur 35 | 0,04 | 0,14 | 0,08 | 0,22 |
| mise au point imparfaite (flou de 2 px) | 35 sur 35 | 0,03 | 0,08 | 0,09 | 0,16 |
| 10 impacts déjà présents | 34 sur 35 | 0,04 | 0,87 | 0,07 | 0,96 |
| vue légèrement de travers (3 %) | 35 sur 35 | 0,46 | 0,93 | sans objet | sans objet |

Non trouvées :

- 10 impacts déjà présents : carabine-10m, position 4 (floue)

Total : 314 cibles trouvées sur 315. Temps moyen du repérage : 2,4 ms par image sur cette machine.

Refus attendus (image unie, cible très de travers, cible qui sort du cadre, cible minuscule) : 28 cas, 0 cible annoncée à tort.

## Boucle complète, sans aucun réglage

Pour chaque cible : 5 scènes, 10 tirs par scène, analyse à 8 images par seconde. L'appli cherche la cible, la verrouille, prend son image de départ et compte.

| Cible | Tirs comptés et bien placés | Impacts inventés ou mal placés | Prête à compter après (s) | Écart de position médian (px) | maximal (px) |
| --- | --- | --- | --- | --- | --- |
| carabine-10m | 50 sur 50 | 0 | 1,4 | 0,52 | 2,21 |
| pistolet-10m | 50 sur 50 | 0 | 1,4 | 0,44 | 1,31 |
| c50 | 50 sur 50 | 0 | 1,4 | 0,39 | 1,49 |
| pistolet-vitesse-25m | 50 sur 50 | 0 | 1,4 | 0,38 | 1,66 |
| carabine-50m | 50 sur 50 | 0 | 1,4 | 0,40 | 1,20 |
| carabine-300m | 50 sur 50 | 0 | 1,4 | 0,33 | 2,12 |
| c200-50 | 50 sur 50 | 0 | 1,4 | 0,40 | 1,60 |
