# Résultats du banc « coups tirés à des instants quelconques »

Cible **simulée**, avec vérité terrain : ces chiffres mesurent le comptage en direct, pas une vraie optique. Ils ne remplacent pas l'essai au stand.

Chaque série rejoue la boucle de l'appli (chercher la cible, image de départ, compter) : 10 coups espacés de 0,7 à 3 s, chacun tiré à un instant tiré au sort entre deux images, une image analysée toutes les 133,3 ms comme dans le navigateur. 360 séries : 180 tirages sur la C50, 30 sur chacune des autres cibles à zones.

Les trois colonnes « témoin » rejouent les mêmes séries sans le contrôle des taches posées sur un trait imprimé, c'est-à-dire avec le détecteur de la 1.0 bêta 5. Elles montrent que le banc voit le défaut corrigé. Sur les cibles dont les trous font moins de 6 points d'image de large à cette échelle (pistolet vitesse 25 m, carabine 300 m), ce contrôle ne joue pas : les deux résultats y sont les mêmes.

| Cible | Séries | Tirs réels | Comptés à leur place | Manqués | En trop | Séries exactes | Témoin : manqués | Témoin : en trop | Témoin : séries exactes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| carabine-10m | 30 | 147 | 147 | 0 | 0 | 30 | 0 | 0 | 30 |
| pistolet-10m | 30 | 300 | 300 | 0 | 0 | 30 | 0 | 0 | 30 |
| c50 | 180 | 1800 | 1800 | 0 | 0 | 180 | 0 | 5 | 176 |
| pistolet-vitesse-25m | 30 | 300 | 300 | 0 | 1 | 29 | 0 | 1 | 29 |
| carabine-50m | 30 | 300 | 300 | 0 | 0 | 30 | 0 | 0 | 30 |
| carabine-300m | 30 | 300 | 300 | 0 | 0 | 30 | 0 | 0 | 30 |
| c200-50 | 30 | 300 | 300 | 0 | 0 | 30 | 0 | 0 | 30 |
| **Total** | 360 | 3447 | 3447 | 0 | 1 | 359 | 0 | 6 | 355 |

Témoin, séries à défaut : c50 tirage 80 (0 manqué, 1 en trop) ; c50 tirage 88 (0 manqué, 2 en trop) ; c50 tirage 96 (0 manqué, 1 en trop) ; c50 tirage 120 (0 manqué, 1 en trop) ; pistolet-vitesse-25m tirage 6 (0 manqué, 1 en trop).

Séries à défaut avec le détecteur actuel : pistolet-vitesse-25m tirage 6 (0 manqué, 1 en trop).

Commande : `npm run banc:instants`. Durée de ce passage : 926 s sur 2 processus.
