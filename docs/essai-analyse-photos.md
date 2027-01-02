# Analyse d'une photo : essai sur des photos de vraies cibles

Écrit par `python3 essais/photos/banc_analyse.py`, le 01/01/2027. Les photos sont privées et ne sont pas dans ce dépôt.

- Photos : 7, cible C50 tirée, prises au téléphone, à la main. Cible trouvée : 6 sur 7.
- Le nombre réel de trous n'est connu que pour les photos de la section « Photos dont les trous ont été relevés ». Pour les autres, les impacts proposés sont comptés, leur justesse n'est pas mesurée.
- Le calibre de chaque carton est supposé d'après la taille des trous, à l'œil.

## Redressement : écart entre les anneaux prévus et les anneaux imprimés

Mesuré avec OpenCV, sans le code de l'appli. Écart médian en mm, anneau par anneau, avant (cible supposée plane et de face) puis après redressement.

| Photo | Redressée | Avant : anneaux 6 / 5 / 4 | Après : anneaux 6 / 5 / 4 | Après : anneau le plus éloigné lu |
| --- | --- | --- | --- | --- |
| IMG_4235 | oui | 0.77 / 1.22 / 3.59 | 0.31 / 0.41 / 0.46 | anneau 3 : 0.48 |
| IMG_4325 | cible refusée (coupee) | | | |
| IMG_4331 | oui | 0.47 / 0.69 / 0.94 | 0.27 / 0.32 / 0.32 | anneau 1 : 0.45 |
| IMG_4425 | oui | 0.36 / 0.67 / 0.83 | 0.26 / 0.21 / 0.23 | anneau 1 : 0.78 |
| IMG_4434 | oui | 1.43 / 2.28 / 4.35 | 0.52 / 0.47 / 0.57 | anneau 1 : 2.07 |
| IMG_4451 | oui | 0.29 / 1.03 / 2.31 | 0.25 / 0.34 / 0.37 | anneau 1 : 1.51 |
| cible-25m-2026-12-30 | oui | 0.99 / 1.74 / 2.79 | 0.19 / 0.14 / 0.25 | anneau 1 : 2.97 |

## Impacts proposés

| Photo | Calibre supposé (mm) | Taille des trous mesurée (mm) | Pastille de couleur vue | Fond sombre derrière les trous | Impacts proposés (1.0 bêta 10) | Impacts proposés | dont à vérifier | dont posés d'après un noyau | Lambeaux de carton écartés | Candidats au doublé | Durée (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IMG_4235 | 5.6 | 5.8 | non | oui | 24 | 33 | 21 | 32 | 0 | 6 | 959 |
| IMG_4331 | 9 | 7.6 | oui | non | 43 | 40 | 21 | 0 | 0 | 12 | 1029 |
| IMG_4425 | 9 | 8.7 | non | non | 41 | 42 | 28 | 0 | 0 | 10 | 819 |
| IMG_4434 | 9 | 10.3 | oui | non | 55 | 48 | 29 | 0 | 0 | 4 | 736 |
| IMG_4451 | 9 | 8 | oui | oui | 40 | 40 | 19 | 34 | 1 | 11 | 1074 |
| cible-25m-2026-12-30 | 9 | 7.7 | non | oui | 35 | 35 | 12 | 33 | 1 | 11 | 665 |

Mesure des trous (depuis la 1.0 bêta 4) : un trou est compté pour deux quand sa longueur, sa largeur et sa surface concordent avec deux ronds décalés. Les candidats sont des trous plus grands que les autres : ils ne servent que si le tireur annonce plus de coups que d'impacts. Ni l'un ni l'autre n'est vérifié ici : le nombre réel de coups de chaque carton n'est pas connu.

Depuis la 1.0 bêta 8, sur un carton « à fond sombre » (on voit du sombre derrière les trous), chaque trou est compté et placé d'après son noyau, la partie plus noire que l'encre : le carton déchiré autour, plus clair, ne compte plus, et un fond perforé vu à travers les trous ne les cache plus. Sur les autres cartons (fond clair, fond brun), l'analyse est celle de la 1.0 bêta 7 : mêmes chiffres.

Lecture, d'après le contrôle à l'œil des tracés : les trous qui laissent voir un fond clair ou brun sont proposés ; depuis la 1.0 bêta 7, un trou nettement plus sombre que l'encre du rond noir l'est aussi ; un trou de la même teinte que l'encre ne l'est pas, et s'il porte une ombre sur un bord, c'est sur cette ombre que la marque est posée, à 2 ou 3 mm du centre (photo IMG_4235 : ces marques sont « à vérifier ») ; dans un amas de trous qui se touchent, le nombre proposé est approximatif. Sur un carton de 30 à 40 coups, la proposition est une aide, pas un comptage.

## Photos dont les trous ont été relevés

Les positions des trous ont été relevées à l'œil sur un agrandissement de la photo, par l'auteur de l'appli et non par le tireur ; le nombre de coups est celui que le tireur annonce. Un impact proposé à moins de 6 mm d'un trou relevé compte pour ce trou. Dans un amas, le partage entre deux trous voisins reste une lecture.

| Photo | Coups annoncés | Trous relevés | Calibre indiqué (mm) | Impacts proposés | Trous trouvés | Trous manqués | Impacts en trop |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cible-25m-2026-12-30, 1.0 bêta 10 | 35 | 35 | 9 | 35 | 34 | 1 | 1 |
| cible-25m-2026-12-30 | 35 | 35 | 9 | 35 | 34 | 1 | 1 |

## Photo de contrôle : relevée après la mise au point

La règle des noyaux a été mise au point sur la photo du tableau précédent. Pour savoir si elle vaut ailleurs, une autre photo a été relevée ensuite, sans y toucher : même carton C50, autre séance, un fond perforé derrière les trous. Le relevé est fait à l'œil par l'auteur de l'appli, sur des vues sans marques, à 1,5 mm près ; il avait déjà vu les marques de l'appli sur une vue d'ensemble de cette photo, le relevé n'est donc pas tout à fait à l'aveugle. Les trous nets sont appariés un à un (6 mm). Dans un amas, les trous ne se séparent pas à l'œil : le relevé donne une fourchette, et le tableau compte les marques posées dans la zone.

| Photo | Version | Calibre indiqué (mm) | Trous relevés (fourchette) | Impacts proposés | Trous nets trouvés | Marques hors de tout trou | Amas dans la fourchette | Marques par amas (fourchette relevée) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IMG_4235 | 1.0 bêta 10 | 5.6 | 43 à 48 | 24 | 15 sur 30 | 0 | 4 sur 6 | 2 (2 à 3) ; 1 (1 à 2) ; 1 (1 à 2) ; 0 (2) ; 3 (3 à 4) ; 2 (4 à 5) |
| IMG_4235 | cette version | 5.6 | 43 à 48 | 33 | 17 sur 30 | 1 | 4 sur 6 | 2 (2 à 3) ; 1 (1 à 2) ; 2 (1 à 2) ; 2 (2) ; 5 (3 à 4) ; 3 (4 à 5) |
| IMG_4451 | 1.0 bêta 10 | 9 | 43 à 49 | 40 | 24 sur 25 | 0 | 4 sur 6 | 1 (2 à 3) ; 2 (2) ; 4 (4 à 6) ; 2 (2 à 3) ; 3 (4 à 5) ; 4 (4 à 5) |
| IMG_4451 | cette version | 9 | 43 à 49 | 40 | 25 sur 25 | 0 | 3 sur 6 | 1 (2 à 3) ; 1 (2) ; 4 (4 à 6) ; 2 (2 à 3) ; 3 (4 à 5) ; 4 (4 à 5) |

## Alerte « je vois mal les trous » (depuis la 1.0 bêta 11)

L'appli affiche cette alerte quand les trous vus sont petits (6,9 mm au plus) et que rien de clair ne paraît derrière le carton. Une seule des photos est dans ce cas, et c'est celle où l'analyse manque le plus de trous : la limite repose sur cette seule cible et reste à confirmer au stand.

| Photo | Taille des trous vue (mm) | Fond sombre derrière les trous | Alerte affichée |
| --- | --- | --- | --- |
| IMG_4235 | 5.8 | oui | oui |
| IMG_4331 | 7.6 | non | non |
| IMG_4425 | 8.7 | non | non |
| IMG_4434 | 10.3 | non | non |
| IMG_4451 | 8 | oui | non |
| cible-25m-2026-12-30 | 7.7 | oui | non |

Ces chiffres viennent du banc, hors du navigateur. Dans l'appli elle-même (Chromium, format téléphone), les six photos ont été rejouées le 1er janvier 2027 : même réponse pour chacune, avec et sans taille de trous indiquée.
