# Mouche : règles du projet

Appli web installable pour téléphone (iPhone d'abord) : elle trouve seule la cible, compte chaque nouvel impact en direct, mesure le groupement, donne le réglage en clics et le score. « Mouche » est un nom de travail, à confirmer à l'étape de marque. Projet reparti de zéro le 27 décembre 2026 ; le cahier des charges est dans `replica/`, dossier privé qui n'est pas dans le dépôt public.

## Règle fondamentale

Chaque fonction et chaque modification est testée pour de vrai avant d'être déclarée faite, et la preuve est remise :

1. Un essai automatique par fonction, dans un vrai navigateur (`essais/navigateur/test_appli.py`), plus les tests du code pur (`essais/node/`).
2. Après toute modification : relancer **tous** les essais, pas seulement celui de la fonction touchée.
3. Mettre à jour `docs/preuve-de-test-<version>.md` avec `python3 essais/ecrire_preuve.py` : matrice fonction, essai, résultat, preuve ; journal des défauts trouvés et corrigés (`essais/journal-corrections.json`).
4. Un essai qui n'a pas pu tourner s'écrit « non lancé » avec la raison. Jamais « réussi ».
5. Ce que seul le téléphone réel peut prouver (vraie caméra, vraie optique, Safari) va dans `docs/essai-terrain.md` et reste « à tester au stand » tant que ce n'est pas fait.
6. Chaque livraison passe par un contre-essai du testeur indépendant, qui n'a pas vu le code s'écrire.

## Commandes

- `npm test` : tests du code pur (détecteur, repérage de la cible, redressement et analyse d'une photo, déroulement d'une série, mesures, score).
- `npm run banc` : banc d'essai du repérage et de la boucle complète, écrit `essais/resultats-cibleur.md`.
- `npm run banc:instants`, `npm run banc:detecteur` : bancs du comptage. Lancer d'abord `npm run banc:empreintes` : il relève l'état de `app/js/vision/`, et la preuve de test dit ensuite si les bancs ont tourné sur le code livré.
- `npm run servir` puis `npm run test:navigateur` : essais dans le navigateur, sur http://localhost:8090/app/.
- `python3 essais/navigateur/test_passage.py <dossier de la version en ligne>` : vérifie qu'un téléphone qui a déjà la version en ligne reçoit bien la nouvelle. À lancer avant chaque mise en ligne.
- `npm run controle:tar` : compare les épreuves du TAR à la transcription du règlement (demande le dossier privé `replica/`).
- `python3 replica/design/generer_css.py` : régénère `app/css/jetons.css` après un changement de la charte (dossier privé).
- `python3 essais/photos/banc_analyse.py <dossier de photos>` : banc de l'analyse d'une photo sur des photos de vraies cibles (privées).

## Organisation

- `app/` : l'appli livrée. Rien d'autre n'est servi à l'adresse de l'appli.
- `app/js/vision/` : JavaScript pur, sans accès au navigateur ; tourne aussi dans Node pour les tests et le banc.
- `essais/` : tests, banc, captures, rapports.
- `replica/` : cahier des charges (architecture, cibles, minuteur, charte, documents de référence). Privé : jamais livré, jamais dans le dépôt public.

## Contraintes

- HTML, CSS et JavaScript sans cadre applicatif ni étape de compilation. Modules ES chargés tels quels.
- Aucune ressource externe : l'appli doit s'ouvrir sans réseau. Toute nouvelle ressource s'ajoute à la liste de `app/sw.js`, et `VERSION` y change à chaque livraison.
- Cadence d'analyse : 8 images par seconde (`CADENCE_MS`). Le banc montre de faux impacts à 15 images par seconde : ne pas accélérer sans refaire le banc.
- Aucune couleur ni taille écrite en dur dans les composants : tout passe par les jetons.
- Aucune donnée de tir ne quitte le téléphone sans action explicite de l'utilisateur.
- Tout changement du format de stockage passe par `app/js/base.js`, avec son essai : `migrer()` pour la structure (magasin ou index nouveau), `reprendreDonnees()` pour le contenu. On ne monte la version de la base que si la structure change : une page restée ouverte dans une version précédente ne peut plus lire une base montée de version, et ce qu'on y tire est alors perdu (contre-essai de la 1.0 bêta 4).
- Une version mise en ligne n'est jamais remplacée par une version plus ancienne : une correction se fait par une version suivante.
- Interface en français, tutoiement, phrases courtes, aucun mot technique, messages d'erreur qui disent quoi faire.
- Mise en route : trois gestes, aucun réglage avant le premier tir. Toute nouvelle question posée au tireur avant de tirer est un recul.

## Interdits

- Reprendre le code, les textes, les visuels, les noms de niveaux ou la mise en page d'une appli existante. On refait des fonctions, avec une forme originale.
- Annoncer une précision en millimètres sans étalonnage mesuré.
- Présenter un résultat du simulateur comme un résultat de terrain.
- Publier quoi que ce soit sans l'accord du propriétaire du projet.
- Écrire dans un fichier public un modèle d'arme réel, un nom de famille ou un nom de club.

## Agents

Les définitions sont dans `.claude/agents/`. La session principale tient le cahier des charges et valide chaque livraison ; le testeur vérifie sans avoir vu le code s'écrire.
