# Premier contre-essai de la version 0.2.0 : interrompu

Un contre-essai complet a été mené ensuite, le 24 décembre 2026 : voir `essais/rapport-testeur-0.2.0.md`. Ce dossier garde la trace du premier, resté sans verdict.

Le testeur indépendant a rejoué ses propres scripts sur la version 0.2.0 le 22 décembre 2026. Il a été interrompu avant d'écrire son verdict : les crédits d'usage étaient épuisés. Il n'existe donc **pas** de rapport signé du testeur pour la version 0.2.0.

Ce dossier garde ce qu'il a produit avant l'arrêt :

| Fichier | Contenu |
| --- | --- |
| `r2_ui.py`, `r2_ui.txt` | Ses essais des défauts 3 à 25 et des soupçons 4, 6 et 7, avec les valeurs relevées |
| `r2_comptage.py`, `r2_comptage.txt` | Ses essais des défauts 1 et 2 (tir rapide, 30 tirs) et du soupçon 3 |
| `r2_graines.py`, `r2_graines.txt` | Tir à 2 tirs par seconde sur 8 tirages |
| `R2_*.png` | Trois de ses captures |

Lecture de ces sorties par la session principale, et non par le testeur :

- Les relevés vont dans le sens d'une correction pour les défauts 1 à 8 et 10 à 25.
- Défaut 9 (petit écran) : en série tout est visible, mais le champ de distance de l'échelle était encore recouvert par le bouton principal à 320 × 568. Corrigé ensuite (D42 du journal), revérifié par l'essai F58.
- Le focus retombait sur la page après la prise de référence et après l'enregistrement. Corrigé ensuite (D43), revérifié par l'essai F47.
- À 0,15 s entre deux tirs, 9 tirs comptés sur 10 : c'est la limite connue des tirs à moins de 0,4 s d'écart.

Ces sorties datent d'avant les corrections D42 et D43 et d'avant l'ajout de la note d'aperçu à l'accueil.
