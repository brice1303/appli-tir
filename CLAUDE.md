# Appli Tir : règles du projet

Appli web pour téléphone (iPhone d'abord) : elle filme une cible, compte chaque nouvel impact en direct, mesure le groupement et garde les séries. Nom provisoire.

## Règle fondamentale

Chaque fonction et chaque modification est testée pour de vrai avant d'être déclarée faite, et la preuve est remise :

1. Un essai automatique par fonction, dans un vrai navigateur (`essais/navigateur/test_appli.py`), plus les tests du code pur (`essais/node/`).
2. Après toute modification : relancer **tous** les essais, pas seulement celui de la fonction touchée.
3. Mettre à jour `docs/preuve-de-test-<version>.md` : matrice fonction, essai, résultat, preuve ; journal des défauts trouvés et corrigés.
4. Un essai qui n'a pas pu tourner s'écrit « non lancé » avec la raison. Jamais « réussi ».
5. Ce que seul le téléphone réel peut prouver (vraie caméra, vraie optique, Safari) va dans `docs/essai-terrain.md` et reste « à tester au stand » tant que ce n'est pas fait.

## Commandes

- `npm test` : tests du code pur (détecteur, mesures, stockage).
- `npm run banc` : banc d'essai complet du détecteur, écrit `essais/resultats.md`.
- `npm run servir` puis `npm run test:navigateur` : essais dans le navigateur. Ajouter `--film` pour la vidéo de preuve.

## Contraintes

- HTML, CSS et JavaScript sans cadre applicatif ni étape de compilation. Modules ES chargés tels quels.
- Aucune ressource externe : l'appli doit s'ouvrir sans réseau. Toute nouvelle ressource s'ajoute à la liste de `sw.js`, et `VERSION` y change à chaque livraison.
- `js/vision/` reste du JavaScript pur, sans accès au navigateur : il tourne aussi dans Node pour le banc d'essai.
- Aucune donnée de tir ne quitte le téléphone sans action explicite de l'utilisateur.
- Tout changement du format de stockage passe par `migrer()` dans `js/stockage.js`, avec son test.
- Interface en français, tutoiement, phrases courtes, messages d'erreur qui disent quoi faire.

## Interdits

- Reprendre le code, les textes, les visuels, les noms de niveaux ou la mise en page d'une appli existante. On refait des fonctions, avec une forme originale.
- Annoncer une précision en millimètres sans étalonnage mesuré.
- Présenter un résultat du simulateur comme un résultat de terrain.

## Agents

Les définitions sont dans `.claude/agents/`. La session principale tient le cahier des charges et valide chaque livraison ; le testeur vérifie sans avoir vu le code s'écrire.
