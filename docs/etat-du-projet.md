# État du projet

Version 0.2.2, 24 décembre 2026.

## Fait et testé

Le parcours complet : caméra ou cible simulée, zone, référence, détection en direct, retrait d'un tir au choix, ajout manuel, échelle, centre, fiche de résultat avec correction en clics, enregistrement des séries, texte pour le coach, diagnostic, usage hors ligne, téléphone debout ou couché, reprise d'une série après un rechargement.

La version 0.2.0 a corrigé les 25 défauts relevés par le testeur indépendant sur la version 0.1.0. Un second testeur indépendant l'a contre-essayée le 24 décembre 2026 : 21 défauts corrigés, 4 partiellement, aucun non corrigé, et 4 nouveaux défauts (`essais/rapport-testeur-0.2.0.md`). La version 0.2.1 a corrigé ces 4 nouveaux défauts et 3 des 4 restes. Un troisième testeur l'a contre-essayée en ligne, à son adresse réelle : 7 corrections confirmées sur 7, parcours complet réussi, 4 défauts mineurs nouveaux (`essais/rapport-testeur-0.2.1.md`). La version 0.2.2 corrige ces 4 défauts et une remarque. La preuve est dans `docs/preuve-de-test-0.2.2.md`, le suivi des actions dans `docs/plan_action_correctives.md`.

## Où l'essayer aujourd'hui

L'appli est en ligne depuis le 24 décembre 2026 : https://brice1303.github.io/appli-tir/

À ouvrir dans Safari sur l'iPhone. C'est la seule version qui peut ouvrir la caméra. Les 63 essais du navigateur ont été relancés contre cette adresse en version 0.2.2 : 63 réussis (`essais/rapport-0.2.2-en-ligne.json`), dont l'usage hors ligne et la mise à jour du cache. Ces essais tournent dans Chromium, pas dans Safari.

Un aperçu privé de l'appli reste enregistré dans Claude. Il marche avec la cible simulée seulement : l'aperçu bloque la caméra, et l'appli le dit dès l'accueil.

## Qui fait quoi sur GitHub

| Geste | Qui |
| --- | --- |
| Envoyer du code, lancer les tests, publier une nouvelle version | Claude, seul : chaque envoi sur `main` teste puis publie |
| Relancer les essais contre l'adresse publiée | Claude, seul |
| Changer un réglage du dépôt (visibilité, Pages, accès) | Claude, dans un navigateur, après que tu t'es connecté toi-même à GitHub ; jamais de mot de passe dans la conversation |

## Pas encore prouvé

Tout ce qui dépend du vrai téléphone : caméra de l'iPhone dans Safari, optique, lumière, vrais trous. Le protocole est dans `docs/essai-terrain.md`. C'est la porte de la phase 1 du plan : tant qu'elle n'est pas passée, le reste n'avance pas.

## Limites connues

| Limite | Conséquence | Parade |
| --- | --- | --- |
| Trou peu contrasté dans le visuel noir | Peut ne pas être compté | Ajouter l'impact à la main |
| Second tir dans le même trou, ou à moins de 1 mm | Invisible, ou mal placé | Ajouter l'impact à la main |
| Deux trous dont les bords sont à moins de 3 mm, tirés à moins de 0,4 s d'écart | Peuvent être comptés comme un seul | Ajouter l'impact à la main |
| Groupement serré | Les cercles se recouvrent sur l'image ; les numéros restent lisibles, sur l'image comme sur le tracé de la fiche | Lire aussi la fiche |
| Très petit écran (320 × 568 px) | Au cadrage, la réglette de taille de la zone est en partie sous le bouton principal | Faire défiler |
| Lecteur d'écran, texte agrandi | Non essayés | Aucune pour l'instant |

## Pas encore fait

| Sujet | Pourquoi pas maintenant |
| --- | --- |
| Inventaire des fonctions attendues, à partir d'une appli de référence | Attend les captures d'écran |
| Coach IA dans l'appli | Attend la décision : accès payant à l'API, ou texte collé dans Claude (déjà possible avec « Copier pour le coach ») |
| Réglage de la détection sur de vraies images | Attend les vidéos du stand |
| Carnet de tir, statistiques par arme, munitions, mode IPSC, communauté | Après la phase 1 |
| Version App Store | Demande un Mac et un compte Apple Developer |

## Décisions en attente

1. Montage optique : comment le téléphone voit la cible.
2. Coach IA : API payante ou texte collé dans Claude.
3. Nom définitif de l'appli.
4. Périmètre de la V1.
