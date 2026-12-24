# Plan d'action correctives, versions 0.2.0 et 0.2.1

Ouvert le 23 décembre 2026 sur les cinq dettes déclarées à la livraison de la version 0.2.0. Mis à jour le 24 décembre 2026.

Règle suivie : ce qui peut être fait tout de suite est fait tout de suite. Une action n'est différée que si elle dépend d'un accès ou d'un appareil que l'atelier n'a pas, et la raison est écrite.

## État des modificatifs

| MD | Dette traitée | Action | Acteur | Décision | Statut |
| --- | --- | --- | --- | --- | --- |
| MD1a | Publication jamais exécutée | Préparer le premier envoi vers `brice1303/appli-tir` | Claude | Exécuter maintenant | FAIT |
| MD1b | Publication jamais exécutée | Envoyer le code et lancer les tests automatiques sur GitHub | Claude | Exécuter maintenant | FAIT |
| MD1d | Publication jamais exécutée | Mettre en ligne, puis tester l'appli à son adresse réelle | Claude (connexion à GitHub faite par l'utilisateur) | Exécuter maintenant | FAIT |
| MD1c | iPhone réel non testé | Dérouler `docs/essai-terrain.md` au stand | Utilisateur | Différer | DIFFÉRÉ |
| MD2 | Contre-essai indépendant interrompu | Relancer un testeur indépendant sur la version 0.2.0 | Claude | Exécuter maintenant | FAIT |
| MD5 | Constats du contre-essai (4 nouveaux défauts, 4 restes) | Corriger, ajouter les essais, tout relancer : version 0.2.1 | Claude | Exécuter maintenant | FAIT |
| MD6 | Corrections de la 0.2.1 non vues par un testeur indépendant | Contre-essai indépendant de la version publiée | Claude | Différer | DIFFÉRÉ |
| MD3 | Aperçu vérifié en fenêtre large seulement | Vérifier l'aperçu au format téléphone | Claude | Exécuter maintenant | FAIT |
| MD4 | Détail des essais non repris dans le compte rendu | Aucune | — | Ne pas traiter | N/A |

## Preuves et justifications

### MD1a, FAIT

Le dépôt `brice1303/appli-tir` existe, public et vide (clonage du 24 décembre 2026). Le premier envoi est prêt en local sur la branche `main` : l'appli, les essais, la preuve de test. Avant mise en public, deux mentions d'une appli tierce et le lien de l'aperçu privé ont été retirés des documents ; la recherche de données personnelles dans les fichiers n'a rien trouvé.

### MD1b, FAIT

L'accès en écriture a été ouvert le 24 décembre 2026. Le code est sur la branche `main` de `brice1303/appli-tir` (version 0.2.1). Sur GitHub, l'exécution n° 51534869807 du flux « Tests et publication » a réussi son étape de tests : les tests du code pur passent aussi sur une machine de GitHub.

### MD1d, FAIT

Adresse de l'appli : https://brice1303.github.io/appli-tir/

Le 24 décembre 2026, l'étape de mise en ligne avait échoué à `actions/configure-pages@v5` : GitHub Pages n'était pas activé, et l'accès de l'atelier à GitHub ne permet pas de l'activer (`Access to this GitHub API path is not permitted through this proxy.`). L'utilisateur s'est connecté lui-même à GitHub dans un navigateur piloté par Claude, sans que son mot de passe ni son code passent par la conversation. Claude a alors réglé Settings, Pages, Source sur « GitHub Actions » ; GitHub a répondu « GitHub Pages source saved. »

| Contrôle | Résultat |
| --- | --- |
| Exécution n° 51542751370 du flux « Tests et publication », envoi `e7cc9dd` | tests : réussi ; publication : réussi, à 08:12:42 UTC |
| Les 61 essais du navigateur relancés contre l'adresse réelle, à 08:21 UTC | 61 réussis sur 61 (`essais/rapport-0.2.1-en-ligne.json`, captures dans `essais/captures/en-ligne-0.2.1/`) |
| Dont usage hors ligne (F24) | cache `appli-tir-0.2.1` de 14 fichiers ; réseau coupé : rechargement, série de 2 tirs détectée et enregistrée |
| Dont mise à jour depuis un ancien cache (F55) | cache `appli-tir-0.1.0` remplacé par `appli-tir-0.2.1`, appli servie en 0.2.1 |
| Second navigateur, hors atelier, à la même adresse | cible simulée, référence, 3 tirs comptés |

Limite : ces essais tournent dans Chromium. Safari sur l'iPhone reste à essayer (MD1c).

### MD1c, DIFFÉRÉ

Justification : demande le téléphone au stand ; l'atelier n'a ni iPhone ni Safari. L'appli est maintenant en ligne, donc plus rien d'autre ne bloque. Acteur : utilisateur. Le protocole est prêt : `docs/essai-terrain.md`, étapes T1 à T17. Premier pas possible sans aller au stand : ouvrir https://brice1303.github.io/appli-tir/ dans Safari et dérouler « Avant de partir ».

### MD2, FAIT

Contre-essai du 24 décembre 2026 par un testeur indépendant qui n'a ni écrit le code ni lu la suite d'essais de l'auteur. Il a rejoué les trois scripts du premier testeur, puis ses propres essais, en 11 min 40 s. Rapport signé : `essais/rapport-testeur-0.2.0.md`.

| Verdict | Défauts (25) | Soupçons (7) |
| --- | --- | --- |
| corrigé | 21 | 4 |
| partiellement corrigé | 4 | 1 |
| non corrigé | 0 | 0 |
| non revérifié | 0 | 2 |

Il a aussi trouvé 4 nouveaux défauts : 1 gênant, 3 mineurs. Aucune erreur dans la console sur 49 journaux.

### MD5, FAIT

Version 0.2.1, du 24 décembre 2026. Détail dans `essais/journal-corrections.json`, entrées D44 à D50.

| Constat du contre-essai | Correction | Revérifié par |
| --- | --- | --- |
| N1, gênant : série à reprendre écrasée par la suivante | D44 : elle est rangée dans les séries enregistrées | Essai F60 |
| N2, mineur : focus perdu après l'échelle et après le choix d'un tir | D45 | Essai F62 |
| N3, mineur : « 12.5 m » écrit avec un point | D46 | Essai F40, test « distance décimale » |
| N4, mineur : deux confirmations au libellé identique | D47 | Essai F43 |
| Reste du défaut 22 : zone non déplaçable au clavier | D48 | Essai F62 |
| Reste du défaut 25 : numéros qui se recouvrent | D49 | Essai F61, tests « étiquettes » |
| Reste du défaut 9 : outils sous le bouton principal en 320 × 568 | D50 | Essai F58 |
| Reste du défaut 1 : deux trous aux bords distants de 2,5 mm, tirés à 0,15 s d'écart, comptés pour un | Non corrigé. La limite connue est réécrite pour le dire exactement | Banc « Trois tirs par seconde » |

Après ces corrections, tout a été relancé : 61 essais réussis sur 61 dans le navigateur, 56 tests réussis sur 56 pour le code pur, banc du détecteur refait. Preuve : `docs/preuve-de-test-0.2.1.md`.

### MD6, DIFFÉRÉ

Justification : les corrections D44 à D50 ne sont vérifiées que par la suite de l'auteur. Un nouveau contre-essai indépendant a plus de valeur sur la version en ligne, à son adresse réelle : il attend MD1b. Acteur : Claude, dès la mise en ligne.

### MD3, FAIT

Contrôle du 24 décembre 2026 dans le visualiseur d'essai, fenêtre de 390 × 657 px (zone de l'appli : 390 × 609 px). Relevés :

| Étape | Observé |
| --- | --- |
| Accueil | Note « Aperçu : ici, le navigateur bloque la caméra » affichée |
| Cadrage | Image de 219 px de côté, bouton « Prendre la référence » visible au-dessus des onglets |
| Série | 3 tirs comptés ; les quatre outils et « Terminer la série » visibles ensemble, sans débord horizontal |
| Fiche | « Série terminée », 3 tirs, tracé affiché |
| Enregistrement | « Série enregistrée sur ce téléphone. » |

Capture : `essais/captures/apercu-heberge-telephone.png`. Deux refus attendus dans la console, sans effet : le mode hors ligne et le maintien de l'écran allumé.

Limite de ce contrôle : le visualiseur d'essai n'est pas l'appli Claude du téléphone. Reste à ouvrir l'aperçu une fois sur le téléphone (utilisateur).

Note de méthode : un premier passage en 390 × 844 a donné de faux échecs. La fenêtre réelle du visualiseur fait 657 px de haut ; au-delà, les clics de l'outil d'essai ne portent pas. Ce n'était pas un défaut de l'appli : le même clic à la souris, rejoué en local à 390 × 796, déclenche bien la référence.

### MD4, N/A

Dette d'information seulement : le détail des 58 essais et des 43 défauts est dans `docs/preuve-de-test-0.2.0.md`.
