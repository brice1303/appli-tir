# Premier essai du repérage sur des photos de vraies cibles

Écrit par `python3 essais/photos/banc_photos.py`, le 27/12/2026. Les photos sont privées et ne sont pas dans ce dépôt.

- Photos : 6, cible C50 tirée, prises au téléphone, à la main, de près.
- Cible trouvée seule : 5 sur 6.
- Ce que cet essai couvre : trouver le rond noir, son centre et sa taille, sur une photo fixe.
- Ce qu'il ne couvre pas : le comptage des impacts (il compare des images avant et après chaque tir), la vidéo, la distance de tir réelle, une longue-vue, Safari.

## Résultat par photo

| Photo | Repérage de l'appli | Écart de centre avec la mesure de référence (mm) | Écart de taille du rond (%) | Anneau 6 : échelle (%) / décalage (mm) | Anneau 5 | Anneau 4 |
| --- | --- | --- | --- | --- | --- | --- |
| IMG_4235 | trouvée | 0.3 | 0.0 | +0.03 / 1.1 | +0.7 / 2.2 | +1.1 / 3.1 |
| IMG_4325 | refusée, raison « petite » ; le rond noir sort du cadre |  |  |  |  |  |
| IMG_4331 | trouvée | 0.3 | -0.0 | +0.02 / 0.7 | +0.02 / 1.3 | -0.18 / 2.2 |
| IMG_4425 | trouvée | 0.6 | -0.1 | +0.1 / 0.2 | +0.37 / 0.2 | +0.48 / 0.5 |
| IMG_4434 | trouvée | 0.9 | -0.2 | -0.5 / 1.6 | -0.96 / 4.5 | -1.23 / 7.4 |
| IMG_4451 | trouvée | 0.5 | 0.0 | -0.07 / 0.4 | -0.16 / 1.4 | -0.45 / 2.9 |

## Comment lire ce tableau

- Mesure de référence : contour du rond noir relevé à pleine définition avec OpenCV, ellipse ajustée, points aberrants écartés. Elle ne passe pas par le code de l'appli.
- Anneaux : à partir du centre et de l'échelle donnés par l'appli, et des diamètres du catalogue, où devrait être chaque anneau imprimé ; puis où il est vraiment sur la photo, le long de 180 rayons. Échelle : écart de rayon. Décalage : écart de centre.
- Un écart qui grandit de l'anneau 6 à l'anneau 4 vient du carton penché ou bombé : l'appli suppose une cible plane et vue de face.
