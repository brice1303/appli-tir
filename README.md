# Mouche

Appli web installable pour téléphone, pour le tir sportif sur cible. Pose le téléphone face à la cible : l'appli la trouve seule, compte chaque nouvel impact en direct, mesure le groupement, donne le réglage en clics et le score. « Mouche » est un nom de travail.

**Adresse de l'appli : https://brice1303.github.io/appli-tir/** (à ouvrir dans Safari sur l'iPhone, puis « Sur l'écran d'accueil »).

Version 1.0 bêta 11 (1.0.0-beta.11), repartie de zéro le 27 décembre 2026. La bêta 11 suit un essai réel de l'analyse d'une photo sur deux cibles tirées : la photo est analysée en plus grande taille (2600 points de grand côté au lieu de 1600), et l'appli dit quand elle voit mal les trous (petits trous, rien de clair derrière le carton), avec le conseil d'une feuille claire derrière la cible. Le bouton « Mes courbes » est répété en bas de l'écran d'une série. Sur la cible la plus difficile, l'appli propose 31 impacts au lieu de 23 (au banc d'essai, hors du navigateur : 33 au lieu de 24), pour 43 à 48 trous relevés à l'œil : le défaut n'est corrigé qu'en partie.

## Ce que fait cette version

- Trois gestes, aucun réglage : choisir sa cible une fois, cadrer, tirer.
- Six cibles à zones au choix : carabine 10 m, pistolet 10 m, C50, pistolet vitesse 25 m, carabine 50 m, carabine 100 m (C200 réduite à 50 %, la cible du TAR pour les épreuves 810 à 816 tirées à 100 m). La carabine 300 m n'est plus proposée ; qui l'avait choisie la garde, et ses séries restent lisibles. Sur la C200 à 50 %, le diamètre du rond noir (200 mm, zones 6 à 10) est lu sur le dessin du règlement, qui ne l'écrit pas : à mesurer sur un vrai carton.
- Les gongs du TAR ne se filment pas : ils se comptent pendant le match, dans le Minuteur (épreuves 830 et 832). La page des cibles le dit et y mène.
- Caméra arrière en direct (essayée avec un film de synthèse, pas encore au stand), ou essai sans caméra sur une cible simulée.
- Analyse d'une photo de cible tirée : la photo est redressée d'après les anneaux, l'appli propose les impacts, tu corriges du doigt. La photo est gardée avec la série. Si la photo ressemble à une autre cible que celle choisie, l'appli le dit avant de proposer quoi que ce soit, et un toucher suffit pour changer. Un trou plus sombre que le noir de la cible est proposé aussi. Quand le carton laisse voir du sombre derrière ses trous, chaque trou est compté et placé d'après ce sombre, pas d'après le carton déchiré autour : des trous qui se touchent sont séparés, un petit lambeau de carton n'est plus pris pour un impact, et un fond perforé fin ne cache plus les trous (un fond à gros pois les cache encore). Un groupement serré, qui ne fait plus qu'un gros trou, porte plusieurs impacts « à vérifier » : leur nombre est une estimation. Sur un carton presque vide et sans arme indiquée, rien ne dit la taille d'un trou : tous les impacts sont alors « à vérifier » et l'appli demande la taille. Un trou de la même teinte que le noir est encore mal placé (le rond tombe sur son ombre) ou oublié. Cette règle a un prix, vu sur des photos de synthèse seulement : une ombre fine sur le rond noir, ou une gommette noire, peut passer pour des trous. Photographie la cible sans ombre sur le rond noir.
- Sur la photo, chaque trou est mesuré : deux balles nettement décalées sont comptées pour deux. Si tu indiques le nombre de coups tirés et qu'il manque un impact, l'appli désigne le trou le plus grand (entouré en vert, ou signalé s'il est hors de la vue) et propose d'y poser le doublé. Deux balles presque dans le même trou restent difficiles à désigner : l'appli le dit.
- Onglet Matériel : plusieurs armes, dont une par défaut, rappelée sur l'accueil ; des lots de munitions dont le stock baisse à chaque vraie série gardée (un tir simulé ne consomme rien), avec une alerte quand il est bas ; un carnet de tir qui compte les séances contrôlées et donne les dates utiles.
- Sur le résultat d'une série, on choisit l'arme avec laquelle elle a été tirée : réglage, score et stock suivent.
- Onglet Minuteur : trois épreuves du TAR (830, 832, 821), avec les temps du règlement de la FFTir, saison 2025-2026, et leurs pages ; écran vert quand le tir est permis, rouge sinon, avec le mot et le temps en grand ; un son au début de chaque commandement, au choix, ou un fichier audio du téléphone. Après chaque série sur gongs, on touche les gongs tombés : l'appli tient le score du match, et une série mal notée se corrige après coup. Un match interrompu (page rechargée, bouton retour, téléphone mis en veille) se reprend où il en était ; un « tirez » que l'écran n'a pas montré ne compte aucun coup. Les autres épreuves du TAR arriveront une fois vérifiées dans le règlement.
- Programmes libres : tes propres étapes (nom, durée, tir permis ou non, son), en plusieurs tours, départ fixe ou au hasard.
- Une photo analysée un autre jour se remet à la date du tir. Le nombre de coups tirés se règle aussi avec deux boutons, moins et plus.
- Résultat : groupement en millimètres, score estimé, réglage en clics une fois l'arme renseignée.
- Onglet Progression : pour chaque cible, deux courbes dans le temps, une par mesure : le groupement moyen de la séance et les points par coup. À partir de 3 séances, l'écran dit ce que font tes séances : « se resserre » ou « s'élargit » seulement quand l'évolution dépasse nettement les écarts d'une séance à l'autre, avec sa droite de tendance ; sinon « stable » ou « varie d'une séance à l'autre », avec le niveau moyen. Vue sur 1 mois, 3 mois (mois de calendrier) ou tout, et par arme si tu en as plusieurs. Toucher la courbe, ou les flèches du clavier, choisit une séance et la lit ; « Voir cette séance » mène à son jour.
- Tes records sur la cible : le groupement le plus serré et la meilleure série, sur les séries d'au moins 5 impacts.
- Les tirs simulés ne comptent ni dans les courbes ni dans les records. Un groupement entre dans la courbe à partir de 3 impacts.
- Toutes les séries gardées sur le téléphone restent dans l'historique, rangées par jour de tir. La vignette de chaque série porte ses impacts, dans l'historique comme dans « Dernière série ».
- Juste après l'enregistrement, le résultat le dit : « Série gardée. Ta progression est à jour. » Un essai sans caméra dit qu'il est gardé mais ne compte pas. En navigation privée, l'écran dit que la série sera perdue à la fermeture. Si le téléphone refuse de garder une série (plus de place), l'appli le dit et laisse réessayer, sans rien perdre à l'écran.
- Du résultat d'une série, le bouton « Mes courbes » ouvre l'onglet Progression.
- Les séries ne sont gardées que sur le téléphone : il n'y a pas encore de copie de secours. Ajoute l'appli à l'écran d'accueil.
- « Un coup hors du carton ? », sur le résultat d'une vraie série : tu indiques le nombre de coups tirés. Le coup sans impact compte zéro point dans la progression et sort du lot de munitions comme les autres.
- Utilisable sans réseau après une première visite.

Pas encore faits : copie de secours des séries, partage, sa propre cible, les autres épreuves du TAR, comparaison de deux séances, objectifs chiffrés.

Le minuteur ne remplace pas l'arbitre : en compétition, ses commandements font foi.

Le carnet de tir de l'appli est un suivi personnel : depuis 2020 ce n'est plus un document officiel. Pour toute demande, le club et la préfecture font foi.

## État des essais

- `docs/preuve-de-test-1.0.0-beta.11.md` : ce qui a été testé, avec le résultat de chaque essai.
- `docs/trace-des-modifications-1.0.0-beta.11.md` : chaque modification de cette version, sa raison, ses fichiers et l'essai qui la prouve.
- `docs/essai-analyse-photos.md` : l'analyse d'une photo mesurée sur de vraies cibles tirées, comparée à la version précédente.
- `docs/essai-terrain.md` : ce que seul le téléphone réel, au stand, peut prouver. Rien n'y est encore fait.
- `docs/plan_action_correctives.md` : ce qui reste à corriger ou à vérifier.

Les résultats du banc viennent d'un simulateur. Ce ne sont pas des résultats de terrain.

Une version mise en ligne n'est jamais remplacée par une version plus ancienne : une correction se fait par une version suivante.

## Lancer en local

```
npm run servir          # http://localhost:8090/app/
npm test                # tests du code pur
npm run banc            # banc d'essai du repérage et de la boucle complète
npm run test:navigateur # essais dans Chromium (Python, Playwright, ffmpeg ; scipy pour recalculer la règle de tendance)
```

Les mêmes essais contre la version publiée, sans écraser le rapport local :

```
python3 essais/navigateur/test_appli.py --base https://brice1303.github.io/appli-tir/ --suffixe en-ligne
```

La caméra ne s'ouvre que sur `localhost` ou en https. Sur le téléphone, il faut donc la version publiée.

## Publication

Chaque envoi sur la branche `main` lance les tests du code pur, puis publie le contenu de `app/` sur GitHub Pages (`.github/workflows/pages.yml`). Après chaque publication, les essais du navigateur sont relancés contre l'adresse réelle.

Le cahier des charges du projet est tenu dans un dossier privé, hors de ce dépôt.
