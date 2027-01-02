# Contre-essai indépendant : Mouche 1.0 bêta 7 (1.0.0-beta.7)

Testeur indépendant, 30 décembre 2026, de 18 h 24 à 19 h 30 (temps universel). Je n'ai pas vu ce code s'écrire. Je ne corrige rien.

**Rien n'a été vu sur un vrai téléphone.** Chromium sans écran, format téléphone 390 × 844, et Node pour le code de vision. Une seule photo réelle a un relevé de ses trous : celle du propriétaire. Tout le reste de la partie photo repose sur des photos de synthèse, ou sur des photos réelles dont le nombre de trous n'est pas connu.

## 1. Cadre et version

- `app/` : 32 fichiers, empreintes dans `essais/contre-essai-1.0.0-beta.7/0-empreintes-app.txt`. Identiques au début et à la fin ; les fichiers servis sur le port 8090 sont ceux du dossier.
- 4 fichiers diffèrent de la bêta 6 de mon dernier contrôle, et de `/tmp/beta6/app` : `js/app.js`, `js/ecran-photo.js`, `js/vision/photo.js`, `sw.js`. Les neuf autres fichiers de vision sont inchangés.
- Bêta 6 de comparaison : copie de `/tmp/beta6/app` dans `/tmp/ce7/b6`, servie par moi sur le port 8096, arrêtée par son numéro (3404). Serveur de l'équipe, port 8090 : non touché.
- Je n'ai rien modifié dans `app/` ni dans les fichiers de l'équipe. Mes scripts et mes copies sont hors du projet (`/tmp/ce7/`). Mes preuves sont en texte, dans `essais/contre-essai-1.0.0-beta.7/` : aucune image.
- Photos privées. Aucune n'a été copiée hors de `replica/` : le navigateur et mes programmes les lisent sur place, Node les reçoit par un tube. Pour compter les trous, j'ai fait des agrandissements dans `replica/cibles-reelles/testeur-tmp/`, effacé à la fin. J'ai aussi effacé une copie d'une ancienne photo que j'avais faite hors de `replica/` lors d'un contrôle de la bêta 6 (`/tmp/ce6-equipe/replica`).
- La commande du banc (`banc_analyse.py`), lancée cinq fois comme demandé, récrit `replica/cibles-reelles/analyse.json` et les images `analyse_*.jpg`. À la fin, les images et `verite.json` ont leurs empreintes du début ; `analyse.json` a changé parce qu'il contient des durées.
- Je n'ai pas lancé `essais/controle_negatif.py`.

## 2. Bilan

| Lot | Contrôles | Réussis | Sortie |
|---|---|---|---|
| A. Relevé des trous, chiffres de D117 rejoués | 5 | 5 | `A1`, `A2`, `A3` |
| B. Photo du propriétaire dans le navigateur, bêta 6 et bêta 7 | 55 | 55 | `B1-photo-proprietaire.txt`, `C4-parcours.txt` (P9) |
| C. Parcours « Vérifie ta cible » dans le navigateur | 24 | 19 | `C4-parcours.txt`, `C4-parcours-bis.txt` |
| C. Doigt qui rebondit sur les deux nouveaux boutons | 10 | 6 | `C5-rebond.txt` |
| D. Ombres, gommettes, trous sombres dans le navigateur | 8 | 2 | `D2-trous-sombres-navigateur.txt` |
| F. D121 | 3 | 3 | `C4-parcours.txt` (F1 à F3) |
| G. Mon lot de régression A5 | 72 | 72 | `G3-A5-regression.txt` |
| **Total** | **177** | **162** | |

Les 15 échecs : 4 pour B7-1, 5 pour B7-2, 4 pour B7-3, 1 pour B7-4, 1 pour B7-6.

Évaluations faites dans Node, avec le code de vision remis :

| Lot | Évaluations | Fautives | Sortie |
|---|---|---|---|
| C. Reconnaissance : 6 cibles vraies × 23 variantes × 6 cibles choisies | 828 | 5 (B7-3) | `C1-reconnaissance-synthese.txt` |
| C. Cadrages : 45 cadres, puis 100 cadres en quatre formats de photo | 2 676 | 2 (B7-3) | `C2…`, `C3…` |
| C. Photos réelles droites, puis tournées d'un, deux et trois quarts de tour | 150 | 0 | `C6…`, `C7…` |
| D. 56 cas de synthèse, bêta 6 et bêta 7, avec et sans taille de trou | 224 | voir B7-1, B7-4, B7-6 | `D1-trous-sombres-synthese.txt` |
| E. Pistolet vitesse et carabine 300 m, 72 tailles et épaisseurs de trait | 288 | voir B7-6 | `E1…`, `E2…` |

Chiffres de l'équipe rejoués : `npm test` 175 sur 175 ; suite du navigateur 69 sur 70 (F16 en échec pendant que je chargeais la machine, puis 3 fois réussi seul) ; passage de la bêta 6 à la bêta 7, 8 étapes sur 8.

Trois erreurs de mes scripts, corrigées et rejouées : mon premier générateur de photos donnait la même échelle à toutes les cibles (première matrice jetée) ; mon contrôle des écrans ne connaissait pas le titre « Vérifie ta cible » (P2a) ; mon lot A5 attendait encore « bêta 6 » à deux endroits.

## 3. A. Le relevé des trous

- J'ai compté les trous de la photo du propriétaire avant d'ouvrir `verite.json` et les images d'analyse de l'équipe : agrandissements de 3 à 12 fois, contraste relevé, plus un relevé chiffré des taches plus sombres que l'encre (`A1-taches.txt`). Mon relevé est daté de 18 h 27 (`A1-mon-releve.json`).
- **Mon compte : 35 trous**, dont 33 sûrs et 2 probables, plus un candidat que je n'ai pas compté. 33 dans le noir, 2 dehors.
- **Comparaison** : les 35 trous de l'équipe s'apparient un à un aux miens. Écart moyen 2,2 points de photo, le plus grand 5,4 points, soit 2,7 mm ; un trou de 9 mm fait 18 points. Aucun trou chez l'un sans pareil chez l'autre.
- **Trous douteux** : nous doutons tous deux du second trou du bas de l'amas central. L'équipe doute aussi d'un trou de l'amas de droite et d'un trou de l'amas du bas à droite, que je tiens pour sûrs ; je doute du lobe étroit de l'amas central, qu'elle tient pour sûr. Le total de 35 ne se discute pas ; la place exacte de trois ou quatre centres, dans les amas, reste une lecture.
- **Les chiffres de D117 tiennent-ils ?** Oui. Avec le banc de l'équipe et son relevé, je retrouve les quatre :

| | Bêta 6, « 9 mm » | Bêta 6, sans taille | Bêta 7, « 9 mm » | Bêta 7, sans taille |
|---|---|---|---|---|
| Relevé de l'équipe | 13 trouvés, 3 en trop | 17 trouvés, 7 en trop | 31 trouvés, 3 en trop | 35 trouvés, 4 en trop |
| Mon relevé | 13 trouvés, 3 en trop | 17 trouvés, 7 en trop | 30 trouvés, 4 en trop | 34 trouvés, 5 en trop |

- L'écart d'un trou vient de l'amas du bas à droite : j'y pose un centre à 4 points de celui de l'équipe, et la règle « à moins de 6 mm » apparie alors autrement. Avec une tolérance de 4,5 mm et mon relevé : 29 trouvés et 5 en trop avec « 9 mm ».
- La photo tournée d'un quart, d'un demi ou de trois quarts de tour donne 32, 35 et 35 impacts au lieu de 34 : le compte dépend un peu du sens de la photo.

## 4. B. La photo du propriétaire dans le navigateur

- **Ce qu'il a vu, retrouvé** sur la bêta 6 telle qu'en ligne, « Pistolet vitesse 25 m » choisie : 0 impact, et « Voir toute la cible » qui laisse la vue à ± 256 mm (P9).
- **Bêta 6**, arme de 9 mm par défaut : C50 16 impacts ; carabine 10 m 0 ; pistolet 10 m 0 ; pistolet vitesse 0 ; carabine 50 m 2 ; carabine 300 m 254 dont 248 à vérifier. Ce sont les chiffres du journal (D115). Sans arme : 24, 0, 0, 0, 4 et 478.
- **Bêta 7**, bonne cible : 34 impacts avec l'arme de 9 mm (13 à vérifier), 39 sans arme (17 à vérifier). Mêmes comptes que le banc.
- **Bêta 7**, chacune des cinq autres cibles, avec puis sans arme : dix fois sur dix, l'écran « Vérifie ta cible » propose la C50. « Analyser avec … » donne ensuite la même proposition qu'avec la bonne cible (34 ou 39), la C50 devient la cible du tireur, et l'écran le dit.
- « Garder » montre la proposition faite avec la cible choisie, sans rien changer à la cible du tireur. Elle ne veut rien dire : 0 impact (carabine 10 m, pistolet 10 m), 4 ou 15 (carabine 50 m), 205 ou 449 (pistolet vitesse), 282 ou 513 (carabine 300 m). Le tireur a été prévenu une fois ; l'écran de correction ne le redit pas.
- « Voir toute la cible » : caché sur le pistolet vitesse, comme annoncé ; sur les cinq autres, la vue passe bien de près à large.

## 5. C. Reconnaissance de la cible

- **Photos réelles** (7, toutes des C50, une refusée « coupée ») : avec la C50 choisie, aucune question, droites ou tournées (24 cas sur 24). Avec une autre cible choisie, la C50 est proposée (120 cas sur 120).
- **Photos de synthèse des six cibles**, 23 variantes : de face, petite, très petite, grande, de biais, couchée, cadrée serré, décentrée, floue, sous-exposée, 30 et 60 trous sur les anneaux, pastille, traits fins ou épais, fond sombre, clair ou rayé derrière le carton. Bonne cible choisie : aucune fausse question, sauf un cas. Autre cible choisie : la bonne est proposée, ou rien.
- **Le cas fautif : B7-3.** Une carabine 300 m cadrée serré fait proposer « Carabine 10 m », même au tireur qui a choisi la bonne cible.
- **Quand aucune question n'est posée alors que la cible est fausse** (171 cas sur 828) : toute photo d'un pistolet vitesse, comme le journal le dit ; une cible cadrée au ras du rond noir (les anneaux du dehors sont hors cadre) ; une photo très floue. L'analyse se fait alors avec la mauvaise cible, sans un mot, comme en bêta 6.
- **Photos refusées avec la bonne cible** : une cible prise très de biais (« de travers »), et la carabine 10 m criblée de trous sur ses anneaux (« coupée »). Refus dits à l'écran.
- **« Garder », puis changement d'avis.** L'écran de correction écrit « Cible : Pistolet 10 m. » mais n'offre aucun bouton pour revenir à la question. Le tireur doit toucher « Choisir une autre photo » et redonner la même : la question revient (P1c). Ou changer de cible sur l'accueil : la photo est alors oubliée, il faut la redonner (P1f). Un quart de tour ne repose pas la question (P6).
- **« Analyser avec … », puis changement d'avis** : la cible proposée est devenue sa cible ; il la rechange sur l'accueil. La série validée est gardée avec la C50 (P1e).
- **Écran quitté pendant le changement de cible**, écriture ralentie : Matériel reste seul, la cible est changée ; au retour, l'écran du choix de la photo (P3). Le commentaire du code annonce que « la photo sera reprise à la prochaine visite » : elle ne l'est pas, il faut la redonner. Sans gravité.
- **Doigt qui rebondit : B7-2.** Le second toucher sur « Garder » ajoute un impact.

## 6. D. Trous sombres

- **Ce qui marche, en synthèse** : 6 trous sombres trouvés là où la bêta 6 n'en voyait aucun, y compris sous une photo sous-exposée ; trous clairs et bruns inchangés (6 sur 6 dans les deux versions) ; 3 clairs et 3 sombres ensemble, 6 sur 6.
- **Ce qui ne fait pas de faux impact** : photo sous-exposée, gros grain, encre très noire ou grise, ombre à bord doux, ombre dure couvrant la moitié du rond noir jusqu'à un tiers plus sombre. C'est le cas que l'équipe a essayé.
- **Ce qui en fait, et que la bêta 6 ne faisait pas : B7-1.** Une ombre fine ou petite, une gommette noire.
- **Ce qui en faisait déjà en bêta 6**, pareil en bêta 7 : une ombre dure couvrant la moitié du rond noir, 40 à 50 % plus sombre (3 à 53 impacts inventés). Au-delà, la photo est refusée (« coupée »).
- **Limite confirmée** : sur une encre très noire (25 sur 255), des trous à 14 ne sont pas vus ; il faut 14 niveaux d'écart.
- **Les cinq photos anciennes** : le nombre d'impacts passe de 2, 40, 39, 55, 32 à 2, 43, 41, 55, 45, comme le journal le dit. Les nouveaux tombent bien sur des trous. Mais j'ai vu deux choses que le journal ne dit pas : B7-4 et B7-5.

## 7. E. Pistolet vitesse 25 m

- **Ce que valent les essais de synthèse.** Ils prouvent que le défaut D118 est levé : là où la bêta 6 ne proposait jamais rien, la bêta 7 trouve 3 trous clairs sur 3, à toutes les tailles essayées (rond noir de 153 à 504 points ; une photo refusée « floue »). Le bouton sans effet a disparu.
- **Ils reposent sur une seule photo** dans la suite de l'équipe : rond noir de 330 points, traits de 1,75 mm, trois trous clairs. Les traits d'une vraie cible font au plus 1 mm.
- **Ce qui n'est pas prouvé** : la marge réelle du carton (25 mm supposés, « non mesuré ») et ce qu'il y a derrière ; les chiffres blancs imprimés dans le noir ; des trous sombres dans ce noir ; une vraie photo, tout simplement (T74).
- **Un effet de bord : B7-6.** Une cible de vitesse neuve, petite dans la photo, reçoit des impacts inventés.
- **Carabine 300 m**, pour mémoire : en synthèse, avec les traits épais du générateur (2,1 mm), une cible neuve reçoit de 100 à 450 impacts dans les deux versions ; avec des traits de 0,5 à 1 mm, aucun, sauf à la plus petite taille (20 à 27). C'est d'abord un défaut des photos de synthèse. Aucune photo réelle de cette cible n'existe ici.

## 8. F. D121

- Mon scénario N10 : « Terminer » par Entrée, écriture refusée, feuille fermée par Échap. Le curseur revient sur « Terminer », Entrée garde la série (F1). **Corrigé.**
- Écran quitté pendant l'enregistrement, puis refus : l'accueil dit « La série n'a pas pu être gardée. Elle t'attend ici : libère un peu de place sur le téléphone, puis garde-la. », au-dessus de la série interrompue (F2). La série gardée, le message disparaît (F3). **Fait.**

## 9. G. Régressions

- **Rejoué** : `npm test`, 175 sur 175. La suite de l'équipe en entier (70 essais) depuis ma copie hors du projet : 69 sur 70 en 1 035 s. F16 (caméra, film) a échoué avec un écart de 210 mm, pendant que je faisais tourner `npm test` et deux analyses Node en même temps ; rejoué seul, machine au repos : 3 fois sur 3 réussi. Je le tiens pour un effet de ma charge, sans pouvoir l'exclure tout à fait. F32, F33 (photo réelle) et F65 à F70 : réussis.
- **Passage bêta 6 vers bêta 7** : 8 étapes sur 8 (`G2-passage-beta6.txt`).
- **Mon lot A5** : 72 sur 72.
- **Partie photo, mes scénarios** : chapitres 4 à 7.
- **Non rejoué** : mes scénarios d'écrans en retard (R, X, matrice), de caméra (K), de minuteur, de match, de comptage en direct et de série figée des contrôles de la bêta 6. Le code du tir, du minuteur et du stockage n'a changé que de 27 lignes dans `app.js` ; la suite de l'équipe les couvre. Les passages depuis la 0.2.2 et les bêta 3 à 5 : lus dans le fichier.

## 10. H. Les documents

Ce que je retrouve :
- D115 : les cinq chiffres « à l'adresse réelle » (0, 0, 0, 2, 254 dont 248) ; « C50 proposée 5 fois, puis même proposition » ; « les 6 photos réelles lisibles sont reconnues comme des C50 ».
- D116 : vue de ± 115 à ± 256 mm sur la C50 ; bouton absent sur le pistolet vitesse.
- D117 : 16 impacts en ligne ; 13, 22, 3 ; 17 et 7 ; 31, 4, 3 ; 35 et 4 ; la suite 2, 40, 39, 55, 32 puis 2, 43, 41, 55, 45.
- D118, D119, D120, D121 : faits comme écrits. Les textes à l'écran sont ceux du journal.
- `essai-analyse-photos.md` : ses tableaux sont ceux que le banc me donne. Sa phrase « sur un carton de 30 à 40 coups, la proposition est une aide, pas un comptage » est juste.
- `essai-terrain.md` : les deux lignes de limites sont prudentes et exactes. README : exact.
- Suite de l'équipe : 70 sur 70 en 960,4 s, écrit à 18 h 15, après la dernière modification de `app.js` (17 h 59). Passages : 5, 8, 8, 8, 8. Relevé d'empreintes de la vision (17 h 48) : celui des fichiers remis.

Ce qui affirme trop, ou que je ne retrouve pas : constat B7-8.

## 11. I. Mots et simplicité

- « Vérifie ta cible » : trois phrases courtes, tutoiement, aucun mot technique. Le message dit ce qui se passe (« Cette photo ressemble à la cible … Tu as choisi … »), pourquoi cela compte (« les impacts et les mesures sont faux »), et les trois boutons disent ce qu'ils font. La ligne du bas prévient que la cible change et que la photo reste sur le téléphone. Bon.
- Deux remarques. La photo n'est pas montrée sur cet écran : le tireur décide sans la voir. Et après « Garder », rien ne rappelle l'avertissement, alors que l'écran peut porter des centaines de marques.
- « Je n'ai vu aucun impact. Si ta cible n'est pas « … », change de cible, puis reprends la photo. Sinon, touche chaque trou pour l'ajouter. » : dit quoi faire, dans l'ordre. Bon.
- « Photo analysée avec « … ». C'est maintenant ta cible. » : bon.
- Choix de la cible : « Rond noir de 30,5 mm, cible de 45,5 mm » ; pour le pistolet vitesse, « Rond noir de 500 mm : toute la cible ». Bon.
- « La série n'a pas pu être gardée. Elle t'attend ici : libère un peu de place sur le téléphone, puis garde-la. » : bon.

## 12. Constats

Aucun constat bloquant.

### Important (en synthèse seulement)

**B7-1. Une ombre fine ou petite sur le rond noir, ou une gommette noire, fait inventer des impacts à la bêta 7. La bêta 6 n'en inventait pas.**
- Étapes : cible C50, sans arme ; « Analyser une photo » ; photo de synthèse d'une C50 neuve (générateur de l'équipe, encre à 62) traversée par une ombre en bande de 8 mm, moitié de la lumière. Puis la même avec une arme de 9 mm.
- Attendu : aucun impact, la cible est neuve.
- Obtenu, navigateur : bêta 6, 0 puis 0 ; **bêta 7, 38 puis 17**, tous « à vérifier ». Bord de l'ombre adouci sur 3 mm : 31 puis 14. Ombre ronde de 30 mm : bêta 6 2 puis 1, bêta 7 21 puis 9. Quatre gommettes noires de 15 mm plus sombres que l'encre (20 contre 62) : bêta 6 0 puis 0, bêta 7 20 puis 4.
- Dans Node, en bêta 7, bande de 4 mm : 0 avec « 9 mm », 17 sans taille ; bande de 12 mm : 28 et 62 en bêta 6, 51 et 114 en bêta 7. Des gommettes à peine plus sombres (45 contre 62) : aucun impact.
- Cause : c'est la règle de D117. Un point au plus à 60 % du gris de l'encre voisine compte comme un morceau de trou ; une ombre étroite est plus étroite que la zone où l'encre est estimée.
- Portée. C'est de la synthèse : je n'ai aucune photo réelle avec une ombre fine. Au soleil, une ombre portée est bien plus sombre que la moitié ; à l'ombre ou en salle, comme sur la photo du propriétaire, le cas ne se présente pas. Les gommettes noires sont courantes sur une cible reprise.
- Ce que disent les documents : D117, « ombre portée sans faux impact » ; MD105, « un tiers plus sombre : aucun faux impact ». Vrai pour le seul cas essayé.
- Preuve : `D2-trous-sombres-navigateur.txt`, `D1-trous-sombres-synthese.txt`.

### Mineurs

**B7-2. « Garder … » touché deux fois ajoute un impact sur la photo.**
- Étapes : Pistolet 10 m choisi ; photo de synthèse d'une C50 à 6 trous ; sur « Vérifie ta cible », toucher « Garder « Pistolet 10 m » » deux fois au même endroit, à 60, 150, 250 ou 400 ms d'écart.
- Attendu : l'écran de correction tel que l'analyse l'a laissé (ici 0 impact).
- Obtenu : 1 impact « ajouté à la main », quatre fois sur quatre. Un seul toucher : 0.
- Cause : l'écran de correction arrive sous le doigt, la photo à la place du bouton, sans le tiers de seconde sourd que l'appli pose partout ailleurs (`assourdir` n'est appelé qu'au changement d'adresse ; ici l'adresse ne change pas).
- « Analyser avec … » touché deux fois : rien, le second toucher tombe sur le message (5 cas sur 5). Mais deux touchers sur « Analyser avec … » suivis d'un toucher sur « Garder » ajoutent aussi un impact (P4).
- L'impact se voit et se retire d'un toucher. C'est la famille de défauts que le projet a corrigée sur les autres écrans.
- Preuve : `C5-rebond.txt`, `C4-parcours-bis.txt` (P4).

**B7-3. Une carabine 300 m cadrée serré fait proposer « Carabine 10 m ».**
- Étapes : Carabine 300 m choisie ; photo de synthèse d'une carabine 300 m neuve, 900 × 1200, rond noir de 413 points (le cadre s'arrête à 1,09 rayon du noir). Autre photo : 900 × 1100, rond noir de 390 points.
- Attendu : aucune question.
- Obtenu, navigateur : « Cette photo ressemble à la cible « Carabine 10 m ». Tu as choisi « Carabine 300 m ». » Avec la C50 ou le pistolet 10 m choisis : « Carabine 10 m » proposée aussi. La même cible photographiée en entier : aucune question.
- Cause : les deux cartons ont les mêmes proportions. Dans ce cadre, le modèle 300 m ne lit que 3 cercles, sous le minimum de 4, et il est écarté alors qu'il colle cinq fois mieux (0,19 point d'écart contre 0,94) ; le modèle 10 m en lit 4.
- Portée : 2 des 168 photos de synthèse de cette cible, aucune autre cible touchée. Le tireur peut répondre « Garder ». S'il accepte, sa cible devient la carabine 10 m et les mesures sont fausses d'un facteur vingt.
- Le journal (D115) écrit : « Deux cartons de mêmes proportions ne se distinguent pas… : dans ces cas, aucune question. » Ici, une question est posée.
- Preuve : `C4-parcours-bis.txt` (P5), `C1…`, `C3…`.

**B7-4. Un trou sombre à bord déchiré peut porter deux marques quand la taille du trou est indiquée.**
- Photo réelle IMG_4451 (calibre 5,6 mm), vu à l'œil sur agrandissement : trois trous du bas à gauche portent la marque de la bêta 6, posée sur le bord déchiré clair, et la nouvelle, posée sur le fond noir, à 5 ou 6 mm l'une de l'autre. Sans taille indiquée, l'ancienne marque disparaît et il n'en reste qu'une.
- Synthèse : 6 trous sombres de 9 mm à bord déchiré de 1,5 mm : 7 impacts, dans Node comme dans le navigateur.
- Photo du propriétaire : les 3 ou 4 impacts en trop sont dans les amas.
- Le journal (D117) écrit que le trou et son bord « forment une seule tache, de la taille du trou ». Pas toujours.
- Preuve : `C6-photos-reelles.txt`, `D1…`, `D2…`. Le nombre réel de trous d'IMG_4451 n'est pas connu.

**B7-5. Sur une photo ancienne, deux trous bruns qui se chevauchent, comptés pour deux par la bêta 6, sont comptés pour un.**
- Photo réelle IMG_4425 (9 mm) : les impacts de la bêta 6 en (1015, 1199) et (1026, 1225) disparaissent ; la bêta 7 en pose un seul entre les deux, en (1018, 1215). À l'œil, la tache brune est longue de près de deux trous.
- Le total de la photo monte quand même de 39 à 41.
- Preuve : `C6-photos-reelles.txt`. Vu sur une seule paire.

**B7-6. Pistolet vitesse 25 m : une cible neuve, petite dans la photo, reçoit des impacts inventés.**
- Étapes : Pistolet vitesse 25 m choisie, sans arme ; photo de synthèse d'une cible neuve, rond noir de 153 points sur une photo de 900 de large, traits de 1 mm.
- Obtenu, navigateur : bêta 6, 0 ; **bêta 7, 16 impacts** dont 12 à vérifier. Avec une arme de 9 mm : 0. Avec les traits de 1,75 mm de l'équipe, dans Node : 15 avec taille, 97 sans. Rond noir de 198 points et plus : 0, à un cas près.
- C'est l'envers de D118 : avant, rien n'était jamais proposé sur cette cible.
- Preuve : `D2…`, `E1-vitesse-et-300m-neuves.txt`.

**B7-7. Le banc de l'équipe laisse des copies des photos privées hors de `replica/`.**
- `essais/photos/banc_analyse.py` écrit chaque photo, en pixels bruts, dans un dossier `/tmp/photos-…` qu'il n'efface jamais. J'en ai trouvé 31, de 120 Mo chacun ; celui de 17 h 48 contient la photo du propriétaire.
- J'ai effacé les cinq que mes propres lancements ont créés. Je n'ai pas touché aux autres.

**B7-8. Documents : ce qui affirme trop, ce qui manque.**
- `docs/preuve-de-test-1.0.0-beta.7.md` n'existe pas. La règle du projet la demande pour chaque version.
- Aucun fichier de contrôle négatif pour la bêta 7. Le journal et le plan écrivent « 6 », « 1 », « 2 défauts remis exprès, détectés » (13 en tout) : je ne peux pas le vérifier. L'équipe annonce la campagne des 77 après ce contrôle.
- D115, « dans ces cas, aucune question » : voir B7-3.
- D117, « une seule tache, de la taille du trou » : voir B7-4. « Ombre portée sans faux impact » : vrai pour une ombre large, un tiers plus sombre ; voir B7-1. « Les nouveaux tombent sur des trous » : vrai, mais certains de ces trous étaient déjà marqués (B7-4), et une paire a perdu une marque (B7-5).
- MD95, « bancs du comptage rejoués » : trois fichiers de résultats datent d'après le relevé d'empreintes (17 h 49 à 18 h 05) ; les deux autres lots du banc des instants et `mesure-part-trait.txt` datent du matin. Les fichiers du comptage en direct n'ont pas changé depuis : ces résultats restent valables, mais ils n'ont pas été rejoués.
- T75 ne cite pas la carabine 300 m. T76 parle d'un bord d'auvent et de l'ombre du tireur, pas d'une ombre fine ni d'une gommette noire.

## 13. Ce que je n'ai pas vérifié

- Tout ce qui demande un téléphone : Safari, la photo prise par l'appareil, le toucher réel.
- Une photo réelle d'une autre cible que la C50. Une photo réelle avec une ombre portée, ou avec des gommettes.
- Le nombre réel de trous des cinq photos anciennes : B7-4 et B7-5 sont vus à l'œil, par moi seul.
- Les 13 défauts remis exprès pour cette version, et la campagne des 77.
- Des chiffres imprimés dans le rond noir sur une photo de synthèse : le générateur n'en dessine pas. Sur la photo du propriétaire, aucun impact en trop ne tombe sur un chiffre.
- Le rebond du doigt (B7-2) à d'autres tailles d'écran : une seule essayée, 390 × 844.
- Mes scénarios de la bêta 6 cités au chapitre 9.

## 14. Avis

**Peut être mise en ligne : oui.**

1. Ce que le propriétaire a signalé est corrigé, et je l'ai retrouvé puis rejoué avec sa photo : la cible mal choisie est dite et se corrige d'un toucher ; le bouton sans effet a disparu ; avec la bonne cible, l'appli trouve 30 ou 31 de ses 35 trous au lieu de 13.
2. Son relevé de 35 trous, refait par moi sans le lire, tient : les chiffres du journal sont justes à un trou près.
3. « Est-ce que cela se répète sur les autres cibles ? » Sur les cinq autres, sa photo fait poser la bonne question. En synthèse, une seule fausse question trouvée, sur la carabine 300 m cadrée serré (B7-3).
4. Rien n'est cassé ailleurs dans ce que j'ai rejoué : 72 contrôles de régression, la suite de l'équipe, le passage depuis la bêta 6.
5. Ce que la bêta 7 fait moins bien que la bêta 6 : elle invente des impacts sous une ombre fine ou sur une gommette noire (B7-1), et sur une cible de vitesse petite dans la photo (B7-6). Tout y est marqué « à vérifier », et ce n'est vu qu'en synthèse. Pour le propriétaire, qui tire sous abri, le gain l'emporte nettement.

Avant la mise en ligne, côté équipe : écrire la preuve de test de la bêta 7 et rejouer les contrôles négatifs, comme annoncé ; écrire B7-1 dans les limites et dans T76 ; retoucher les trois phrases de D115 et D117. B7-2 se corrige en peu de lignes : je le ferais avant, ou dans la version suivante.

Confiance :
- Forte : les défauts signalés par le propriétaire sont corrigés ; le relevé des trous ; l'absence de régression hors de la photo.
- Moyenne : la reconnaissance de la cible, large en synthèse, mais prouvée sur de vraies photos pour la seule C50.
- Faible : les trous sombres hors de la photo du propriétaire. Une seule photo mesurée ; B7-1 montre que la règle a un prix que personne n'a vu sur une vraie photo.
- Nulle : le pistolet vitesse 25 m sur une vraie photo ; le terrain.

La décision de mettre en ligne ne m'appartient pas.

# Second contrôle

Testeur indépendant, 30 décembre 2026, de 20 h 33 à 20 h 50 (temps universel). Contrôle court : ce qui a été corrigé après mon premier contrôle, et ce que cela a pu casser dans la partie photo. Même cadre : je n'ai pas vu les corrections s'écrire, je n'ai rien modifié dans `app/` ni dans les fichiers de l'équipe, mes scripts sont hors du projet, mes preuves sont en texte (fichiers `S-…` de `essais/contre-essai-1.0.0-beta.7/`). Le premier contrôle, ci-dessus, n'a pas été touché.

**Rien n'a été vu sur un vrai téléphone.** Chromium sans écran et Node, photos de synthèse, plus la photo du propriétaire lue sur place.

## 15. Version

- `app/` : 32 fichiers, empreintes dans `S0-empreintes-app.txt`, identiques au début et à la fin ; les fichiers servis sont ceux du dossier.
- 3 fichiers diffèrent de mon premier contrôle : `js/app.js` (une ligne), `js/ecran-photo.js`, `js/vision/photo.js` (la fonction `reconnaitre`).
- Mon serveur de comparaison (bêta 6, port 8096) a été relancé puis arrêté par son numéro (1244). Celui de l'équipe : non touché. Je n'ai pas lancé `essais/controle_negatif.py`.
- Le banc des photos, lancé quatre fois, récrit `analyse.json` et les images `analyse_*.jpg` de `replica/`. J'ai fini par le mode sans calibre, qui est l'état que j'avais trouvé : les images ont leurs empreintes du début.

## 16. Bilan

| Lot | Contrôles | Réussis | Sortie |
|---|---|---|---|
| Rebond du doigt (C5 rejoué) | 10 | 10 | `S-C5-rebond.txt` |
| Parcours du premier contrôle, dont P4, P5 et D121 | 28 | 28 | `S-C4-parcours.txt` |
| Rappel après « Garder », « Changer de cible », touchers pendant l'analyse | 11 | 10 | `S-C8-rappel-et-touchers.txt`, `-bis.txt` |
| Photo du propriétaire, bonne cible et les cinq autres, avec et sans arme | 42 | 42 | `S-B1-photo-proprietaire.txt` |
| Ombres, gommettes, trous sombres (constats laissés ouverts) | 8 | 2 | `S-D2-trous-sombres-navigateur.txt` |
| Mon lot de régression A5 | 72 | 72 | `S-G3-A5-regression.txt` |
| **Total** | **171** | **164** | |

Les 7 échecs : 6 sont les constats que l'équipe dit ne pas avoir corrigés (B7-1 quatre fois, B7-4, B7-6), aux mêmes chiffres qu'au premier contrôle ; 1 est nouveau (S-1).

Dans Node : ma matrice de reconnaissance entière, 3 504 évaluations sur photos de synthèse, 0 fautive ; les photos réelles tournées, 108 évaluations, 0 fautive.

Rejoué aussi : `npm test`, 177 sur 177 ; 13 essais photo de l'équipe depuis ma copie (F30 à F35, F40, F65 à F70), 13 sur 13.

Une erreur de mon script, corrigée et rejouée : mes touchers répétés pendant la seconde analyse tombaient sur « Choisir une autre photo ». C'est ce qui m'a fait trouver S-1.

## 17. Mes constats du premier contrôle : où ils en sont

| Constat | État | Preuve |
|---|---|---|
| B7-3, « Carabine 10 m » proposée pour une carabine 300 m cadrée serré | **corrigé** | P5, matrices |
| B7-2, « Garder » touché deux fois ajoute un impact | **corrigé** | C5, P4, N3 à N7 |
| B7-7, copies brutes des photos privées dans `/tmp` | **corrigé** | banc relancé |
| B7-8, documents | **corrigé pour les phrases** ; la preuve de test et les contrôles négatifs restent à écrire, comme annoncé | chapitre 19 |
| B7-1, B7-4, B7-5, B7-6 | **pas corrigés**, et écrits comme tels | `S-D2…`, chapitre 19 |

### B7-3

- Mes cas du navigateur : les deux cadres (900 × 1200 avec un rond de 413 points, 900 × 1100 avec un rond de 390), carabine 300 m choisie : aucune question. C50 ou pistolet 10 m choisis : aucune proposition. Le cadre de 900 × 1200 n'est pas refusé « flou » chez moi : la photo est analysée.
- Mes 7 évaluations fautives : plus aucune.
- La matrice entière, avant puis après :

| Matrice | Évaluations | Fausses questions | Mauvaises propositions | Bonnes propositions |
|---|---|---|---|---|
| 23 variantes × 6 cibles × 6 choix | 828 | 1, puis 0 | 4, puis 0 | 475, puis 475 |
| 45 cadres | 1 620 | 0, puis 0 | 0, puis 0 | 750, puis 745 |
| 100 cadres en quatre formats | 1 056 | 1, puis 0 | 1, puis 0 | 314, puis 314 |

- **Ce que la prudence nouvelle fait perdre : 5 bonnes propositions sur 1 539.** Toutes sur une seule photo : une carabine 10 m dans un cadre carré décentré qui s'arrête à 1,2 rayon du rond noir. Les cinq tireurs qui ont choisi une autre cible n'y reçoivent plus de question.
- Photos réelles, droites ou tournées : toujours aucune question avec la C50 choisie, toujours la C50 proposée sinon.

### B7-2

- « Garder » touché deux fois, à 60, 150, 250 et 400 ms : aucun impact ajouté, quatre fois sur quatre. « Analyser avec … » deux fois, puis « Garder » : 6 impacts, tous proposés par l'analyse (P4).
- Autres chemins où un écran de la photo arrive sous le doigt :
  - touchers répétés pendant l'analyse d'une photo, là où elle va s'afficher : aucun impact ajouté (N4) ;
  - pareil pendant la seconde analyse, après « Analyser avec … » (N5) ;
  - « Changer de cible » touché deux fois, à 60 et 200 ms : la question s'affiche et attend, le second toucher ne choisit rien (N3).
- L'écran de correction n'obéit plus pendant un tiers de seconde : chez moi, le premier toucher pris arrive 386 ms après la photo (N7). Ensuite un toucher posé ajoute bien un impact (N6).
- **Le rappel.** Après « Garder » : « Tu as gardé « Pistolet 10 m ». La photo ressemble à « Pistolet précision 25 m et 50 m (C50) » : si les ronds ne tombent pas sur les trous, change de cible. », avec le bouton « Changer de cible ». Phrases courtes, tutoiement, aucun mot technique, et le message dit à quoi reconnaître l'erreur.
- **Changement d'avis, dans les deux sens.** « Changer de cible » ramène la question sans rien changer (N1b). « Garder » de nouveau : la correction et le rappel, rien d'ajouté (N1c). Puis « Changer de cible » et « Analyser avec … » : la C50, 6 impacts, plus de rappel (N1d).

### B7-7

- `banc_analyse.py` efface maintenant son dossier temporaire, même en cas d'erreur. Après quatre lancements : aucun dossier `/tmp/photos-…`, aucun fichier de pixels bruts. Les 31 dossiers d'avant ont disparu.
- Chiffres du banc inchangés : 31 trouvés sur 35 et 3 en trop avec « 9 mm », 35 et 4 sans taille ; avec mon relevé, 30 et 4.

## 18. Nouveau constat

Aucun constat bloquant, aucun important. Un mineur.

**S-1. « Analyser avec … », puis « Choisir une autre photo » touché aussitôt : la cible du tireur est changée, sans analyse et sans que rien le dise.**
- Étapes : Pistolet 10 m choisi ; photo de synthèse d'une C50 ; sur « Vérifie ta cible », toucher « Analyser avec … », puis aussitôt « Choisir une autre photo ».
- Attendu : la photo analysée avec la C50, ou le choix de la photo avec la cible inchangée.
- Obtenu : l'écran du choix de la photo ; la cible du tireur est devenue la C50 ; l'annonce « C'est maintenant ta cible » n'a jamais été montrée.
- Cause : pendant « J'analyse la photo… », les deux premiers boutons sont éteints, pas le troisième.
- Déjà là au premier contrôle ; je ne l'avais pas essayé. Il faut deux touchers sur deux boutons différents. La cible changée est le plus souvent la bonne ; elle se voit sur l'accueil.
- Preuve : `S-C8-rappel-et-touchers-bis.txt` (N8).

## 19. Les documents retouchés

Ce qui est juste :
- D115 : « dans ces cas, rien n'est proposé », avec le renvoi à D122. D122 : la règle écrite est celle du code. D123, D124 : faits comme écrits.
- D117 : « le plus souvent » une seule tache ; « ombre large, un tiers plus sombre, sans faux impact » ; les deux marques pour un trou et la paire de trous bruns ; le prix de la règle, avec mes chiffres (17 et 38, 9 et 21, 4 et 20).
- MD95 : dit maintenant « fait en partie », et nomme les trois fichiers qui ne sont pas rejoués. MD26, MD107, MD108, MD109 : exacts.
- T75 cite la carabine 300 m et le cadrage de près. T76 cite l'ombre fine et les gommettes. La ligne de limites sur le prix de la règle est exacte.
- Chiffres de l'équipe : suite 70 sur 70 en 962,5 s, écrite à 20 h 30, après la dernière modification de l'appli (19 h 46) ; passages 5, 8, 8, 8, 8 ; relevé d'empreintes de la vision (19 h 46) identique aux fichiers remis ; trois bancs datés de 19 h 48 à 20 h 04.

**B7-1 est-il écrit assez clairement pour le propriétaire ?** Oui pour qui lit la feuille d'essai au stand : la ligne de limites dit le cas, les chiffres, et que rien n'a été vu sur une vraie photo. Trois retouches la rendraient plus sûre :
- « se retirent d'un toucher » peut se lire « tous d'un seul toucher » ; c'est un toucher par marque, donc 17 à 38 touchers.
- Rien ne dit quoi faire : photographier la cible sans ombre sur le rond noir.
- Le README, premier document lu, dit que les trous sombres sont proposés et ne dit pas ce prix.

Ce que je ne peux pas vérifier :
- `docs/preuve-de-test-1.0.0-beta.7.md` n'existe pas encore, et aucun fichier de contrôle négatif de la bêta 7 non plus. Les « 16 défauts remis exprès, chacun détecté » ne sont donc pas vérifiables aujourd'hui ; le programme en compte 80.
- D122 : la mesure de l'équipe sur 136 photos (97, 39, 0) n'est pas rejouée ; ma matrice va dans le même sens.
- MD108 : « la C50 a la même limite » sur une cible petite dans la photo. Je l'ai vu pour la carabine 300 m, pas essayé pour la C50.

## 20. Régression de la partie photo

- Photo du propriétaire : 34 impacts avec l'arme de 9 mm, 39 sans, comme au premier contrôle ; la C50 proposée dix fois sur dix avec les cinq autres cibles ; « Analyser avec … » et « Garder » comme avant.
- Mes parcours du premier contrôle : 28 sur 28, dont l'écran quitté pendant le changement de cible, la cible neuve, le pistolet vitesse, D121.
- Les 13 essais photo de l'équipe et mon lot A5 : aucun échec.

## 21. Ce que je n'ai pas vérifié

- Tout ce qui demande un téléphone ; toute photo réelle autre que les sept de `replica/`.
- Le reste de la suite de l'équipe (57 essais), les passages et les bancs du comptage : lus dans leurs fichiers.
- Le rebond du doigt à une autre taille d'écran que 390 × 844.
- La preuve de test et les contrôles négatifs, qui n'existent pas encore.

## 22. Avis

**Peut être mise en ligne : oui.**

1. Les trois constats que l'équipe dit corrigés le sont : plus de fausse question dans 3 504 évaluations, plus d'impact ajouté par un doigt qui rebondit, plus de copie des photos privées hors de `replica/`.
2. La correction de B7-3 coûte peu : 5 bonnes propositions perdues sur 1 539, sur une seule photo.
3. Rien n'est cassé dans la partie photo : la photo du propriétaire, mes parcours, les essais de l'équipe.
4. Ce qui reste ouvert l'est en clair : B7-1, B7-4, B7-5, B7-6 sont écrits au journal, au plan et sur la feuille d'essai au stand, avec leurs chiffres. S-1 est mineur.

Avant la mise en ligne, côté équipe : écrire la preuve de test et rejouer les 80 contrôles négatifs, comme annoncé. Je retoucherais aussi la ligne de limites de B7-1 et le README.

Confiance :
- Forte : B7-2, B7-3 et B7-7 corrigés ; pas de régression dans la partie photo.
- Moyenne : la reconnaissance de la cible hors de la C50, prouvée en synthèse seulement.
- Faible : les trous sombres sur d'autres photos que celle du propriétaire.
- Nulle : le terrain.

La décision de mettre en ligne ne m'appartient pas.

# Troisième contrôle

Testeur indépendant, 30 décembre 2026, de 20 h 55 à 21 h 00 (temps universel). Contrôle de quelques minutes : la correction de S-1, les mots ajoutés sur le risque des ombres, et une régression de la partie photo. Même cadre que les deux premiers ; ils n'ont pas été touchés. Preuves en texte : fichiers `T-…` de `essais/contre-essai-1.0.0-beta.7/`.

**Rien n'a été vu sur un vrai téléphone.**

## 23. Version et bilan

- `app/` : empreintes dans `T0-empreintes-app.txt`, identiques au début et à la fin. Un seul fichier diffère du second contrôle : `js/ecran-photo.js`.
- Mon serveur de comparaison (port 8096) a été relancé puis arrêté par son numéro (9190). Celui de l'équipe : non touché.

| Lot | Contrôles | Réussis | Sortie |
|---|---|---|---|
| Rappel, « Changer de cible », touchers pendant l'analyse, S-1 | 11 | 11 | `T-C8-rappel-et-touchers.txt` |
| Rebond du doigt | 10 | 10 | `T-C5-rebond.txt` |
| Mes parcours « Vérifie ta cible », D121 compris | 28 | 28 | `T-C4-parcours.txt` |
| Photo du propriétaire : bonne cible avec et sans arme, puis pistolet vitesse choisi | 6 | 6 | `T-B1-photo-proprietaire.txt` |
| **Total** | **55** | **55** | |

## 24. S-1 : corrigé

- « Analyser avec … », puis « Choisir une autre photo » touché aussitôt : la photo est analysée avec la C50, 6 impacts, et la C50 est la cible du tireur. Plus de cible changée sans analyse (N8).
- Touchers répétés pendant la seconde analyse, là où la photo va s'afficher : les 6 impacts proposés sont là (N5). Cette fois un septième a été ajouté à la main : mes touchers ont duré 2,5 s, plus longtemps que l'analyse et que le tiers de seconde sourd. C'est le comportement voulu, celui du témoin N6 : passé ce délai, un toucher posé sur la photo compte.

## 25. Les mots sur le risque des ombres

- **Écran de prise de vue**, quatre conseils : « La cible en entier, bien de face. » « Le haut de la cible en haut de la photo. » « Posée sur un fond clair : je vois mieux les trous. » « Sans ombre sur le rond noir : une ombre fine peut passer pour des trous. » Quatre lignes courtes, tutoiement, aucun mot technique ; le nouveau conseil dit quoi faire et pourquoi. C'est encore court. Il est au bon endroit : avant la photo.
- **Feuille d'essai au stand**, ligne de limites : « se retirent un par un, d'un toucher chacun. Pour l'éviter : photographier la cible sans ombre sur le rond noir (l'appli le conseille). » Clair.
- **Plan, MD107** : « se retirent une par une, d'un toucher chacune (17 à 38 touchers dans le cas de la bande d'ombre) ». Clair, avec le chiffre.
- **README** : « Cette règle a un prix, vu sur des photos de synthèse seulement : une ombre fine sur le rond noir, ou une gommette noire, peut passer pour des trous. Photographie la cible sans ombre sur le rond noir. » Il dit le prix et quoi faire. Il ne dit pas « un par un » ; cela ne manque pas.
- Les gommettes noires ne sont pas citées à l'écran, seulement dans les documents. Un cinquième conseil serait de trop.
- Journal, D125 : dit ce qui est fait, pour S-1 et pour le conseil.

## 26. Régression

- Mes parcours : 28 sur 28. Rebond du doigt : 10 sur 10. Rappel et changement d'avis dans les deux sens : inchangés.
- Photo du propriétaire, bonne cible : 34 impacts avec l'arme de 9 mm, 39 sans, comme aux deux premiers contrôles. Pistolet vitesse choisi : la C50 proposée, puis 34 impacts.

## 27. Ce que je n'ai pas vérifié

- Tout ce qui demande un téléphone.
- **Non vérifiable aujourd'hui** : la suite complète du navigateur sur ce code, la campagne des 82 contrôles négatifs et la preuve de test, que l'équipe annonce pour après ce contrôle. `docs/preuve-de-test-1.0.0-beta.7.md` et le fichier de contrôle négatif de la bêta 7 n'existent pas. Les « 2 défauts remis exprès, 2 détectés » de D125 ne se vérifient donc pas.
- Non rejoué dans ce contrôle : `npm test`, les essais de l'équipe, mes matrices de reconnaissance (le code de vision n'a pas changé depuis le second contrôle), mon lot A5, les ombres et les gommettes (B7-1, laissé ouvert).

## 28. Avis

**Peut être mise en ligne : oui**, une fois faits la suite complète, les contrôles négatifs et la preuve de test annoncés.

1. S-1 est corrigé, et rien d'autre n'a bougé dans la partie photo : 55 contrôles sur 55.
2. Le risque des ombres est maintenant dit à l'endroit où le tireur peut l'éviter, en une ligne.
3. Restent ouverts, et écrits comme tels : B7-1, B7-4, B7-5, B7-6.

Confiance : forte sur ce contrôle, qui est étroit ; pour le reste, celle du second contrôle.

La décision de mettre en ligne ne m'appartient pas.
