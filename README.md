# Appli Tir

Appli web pour téléphone : pose le téléphone face à la cible (à travers une longue-vue si la cible est loin), l'appli compte chaque nouvel impact en direct, mesure le groupement et garde l'historique des séries. Nom provisoire.

**Adresse de l'appli : https://brice1303.github.io/appli-tir/** (à ouvrir dans Safari sur l'iPhone).

Version 0.2.2 : parcours complet, corrigé après trois passages de testeurs indépendants. Voir `docs/etat-du-projet.md` pour ce qui est fait, ce qui ne l'est pas, et `docs/preuve-de-test-0.2.2.md` pour la preuve de test.

## Ce que fait la version 0.2.2

- Caméra arrière en direct (adresse en https obligatoire), ou cible simulée pour s'entraîner à l'usage.
- Zone surveillée réglable, référence prise sur 8 images, détection de chaque nouvel impact par comparaison d'images.
- Retrait du dernier impact ou d'un tir choisi dans la bande, ajout d'un impact à la main.
- Étalonnage de l'échelle par deux repères, pointage du centre de la cible.
- Fiche de résultat : dispersion maximale, rayon moyen, écart au centre, correction de lunette en clics (MOA ou MRAD).
- Séries enregistrées sur le téléphone, texte prêt à coller pour un coach, diagnostic technique.
- Série en cours gardée à chaque impact : après un rechargement, l'accueil propose de la reprendre.
- Téléphone debout ou couché.
- Utilisable hors ligne après une première visite ; installable sur l'écran d'accueil.

## Lancer en local

```
npm run servir          # http://127.0.0.1:8080
npm test                # tests du code pur
npm run banc            # banc d'essai du détecteur
npm run test:navigateur # essais dans Chromium (Python, Playwright, ffmpeg)
```

Les mêmes essais contre la version publiée, sans écraser le rapport local :

```
python3 essais/navigateur/test_appli.py --base https://brice1303.github.io/appli-tir/ --suffixe en-ligne
```

La caméra ne s'ouvre que sur `localhost` ou en https. Sur le téléphone, il faut donc la version publiée.

## Publication

Chaque envoi sur la branche `main` lance les tests puis publie le site sur GitHub Pages (`.github/workflows/pages.yml`), à l'adresse https://brice1303.github.io/appli-tir/. Dans les réglages du dépôt, la source de Pages est « GitHub Actions » (réglé le 24 décembre 2026). Après chaque publication, les essais du navigateur sont relancés contre cette adresse.

## Organisation

| Dossier | Contenu |
| --- | --- |
| `js/vision/` | Détecteur, simulateur de cible, mesures : JavaScript pur, testé dans Node |
| `js/` | Caméra, stockage, interface |
| `essais/` | Tests, banc d'essai, captures de preuve |
| `docs/` | État du projet, preuve de test, protocole d'essai au stand |
| `.claude/agents/` | Agents du projet |

## Limites connues

- Les chiffres de détection viennent d'une cible simulée. Rien n'est encore mesuré sur une vraie caméra à travers une vraie optique.
- Un trou peu contrasté dans le visuel noir, ou un tir exactement dans un trou existant, n'est pas détecté : il s'ajoute à la main.
- Deux trous dont les bords sont à moins de 3 mm, tirés à moins de 0,4 s d'écart, peuvent être comptés comme un seul.
- Essais faits dans Chromium. Safari sur iPhone reste à tester sur l'appareil.
