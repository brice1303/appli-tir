# Lot G, compléments : tests du code pur, vérification par moi-même des corrections D39 à D44 (à partir de mes propres
# résultats des lots A à F), contrôle négatif du test de syntaxe sur une COPIE du projet dans /tmp, affirmations du README.
# Usage : python3 lot_g_complements.py [--npm]   (--npm relance « npm test », 2 à 3 minutes ; sinon relit /tmp/ce-b4/npm-test.txt)
import os, re, shutil, subprocess
from outils import *
L = 'G'
RACINE = '/home/claude/clone-tir/'
R_ = lambda nom: json.load(open(DOSSIER + nom))
trouver = lambda res, debut: [r for r in res if r['code'].startswith(debut)]

# --- npm test ---
if '--npm' in sys.argv or not os.path.exists(TMP + 'npm-test.txt'):
    open(TMP + 'npm-test.txt', 'w').write(subprocess.run(['npm', 'test'], cwd=RACINE, capture_output=True, text=True).stdout)
t = open(TMP + 'npm-test.txt').read(); chiffres = {k: int(re.search(rf'^# {k} (\d+)', t, re.M).group(1)) for k in ('tests', 'pass', 'fail', 'skipped')}; duree = float(re.search(r'^# duration_ms ([\d.]+)', t, re.M).group(1)) / 1000
note(L, 'G20 « npm test » passe', chiffres['fail'] == 0 and chiffres['pass'] == chiffres['tests'] > 0, f"{chiffres['pass']} tests réussis sur {chiffres['tests']}, {chiffres['fail']} en échec, {chiffres['skipped']} sautés, en {duree:.0f} s")

# --- D39 à D44 : la correction annoncée est-elle réelle ? (d'après MES contrôles) ---
bilan, gestes, c, a, b = R_('lot_d_resultats_bilan.json'), R_('lot_d_resultats_gestes.json'), R_('lot_c_resultats.json'), R_('lot_a_resultats.json'), R_('lot_b_resultats.json')
d03 = trouver(bilan, 'D03 trous seuls déchirés') + trouver(bilan, 'D03 trous seuls un peu ovales')
note(L, 'G21 D39 (un trou déchiré ou simplement allongé n\'est plus compté pour deux) : correction réelle', all(r['resultat'] == 'réussi' for r in d03), ' ; '.join(f"{r['code'][4:60]} : {r['detail'][:36]}" for r in d03) + ' ; réserve : un trou rond agrandi de 30 % est encore compté pour deux quand la taille 5,6 mm est indiquée (voir D03)')
d43, d44 = trouver(gestes, 'D43')[0], trouver(gestes, 'D44')[0]
note(L, 'G22 D40 (carton de 9 mm analysé avec une arme de 5,6 mm : l\'écran le signale) : correction réelle pour le cas décrit', d43['resultat'] == 'réussi', f"{d43['detail'][:150]} ; le cas inverse (trous de 5,6 mm, taille 9 mm) n'est pas signalé : {d44['resultat']} (D44)")
d41 = trouver(gestes, 'D32') + trouver(gestes, 'D33') + trouver(gestes, 'D35')
invite = 'Indique la taille des trous, plus bas' in trouver(gestes, 'D24')[0]['detail']
note(L, 'G23 D41 (le quart de tour s\'annule ; le résumé invite à indiquer la taille des trous) : correction réelle', all(r['resultat'] == 'réussi' for r in d41) and invite, f"quart de tour annulé : {[r['resultat'] for r in d41]} ; invitation à indiquer la taille lue à l'écran : {invite} ; texte « Je n'ai pas lu les anneaux assez nettement » lu à l'écran sur mes gros plans (lot F)")
d42 = trouver(c, 'C15') + trouver(c, 'C16') + trouver(c, 'C34') + trouver(c, 'C14b') + trouver(c, 'C18b') + trouver(c, 'C20b')
note(L, 'G24 D42 (carnet : les trois séances les plus récentes sont retenues, la date limite est le dernier jour) : correction réelle', all(r['resultat'] == 'réussi' for r in d42), f"{sum(1 for r in d42 if r['resultat'] == 'réussi')} contrôles réussis sur {len(d42)} (C14b à C20b, C15, C16, C34) ; réserve : séance du 29 février (C21, C22)")
d43s = trouver(a, 'A17') + trouver(a, 'A18') + trouver(b, 'B23 ') + trouver(c, 'C53')
note(L, 'G25 D43 (supprimer une arme, un lot, une séance demande deux touchers) : correction réelle', all(r['resultat'] == 'réussi' for r in d43s) and len(d43s) == 4, str([(r['code'][:3], r['resultat']) for r in d43s]))
# D44 : contrôle négatif sur une copie
copie = TMP + 'copie/'; shutil.rmtree(copie, ignore_errors=True); os.makedirs(copie + 'essais'); shutil.copytree(RACINE + 'app', copie + 'app'); shutil.copytree(RACINE + 'essais/node', copie + 'essais/node'); shutil.copy(RACINE + 'package.json', copie)
def syntaxe(): r = subprocess.run(['node', '--test', 'essais/node/syntaxe.test.mjs'], cwd=copie, capture_output=True, text=True).stdout; return int(re.search(r'^# fail (\d+)', r, re.M).group(1))
temoin = syntaxe()
open(copie + 'app/js/ecran-materiel.js', 'a').write('\nconst jourLong = 1;\n'); double = syntaxe(); shutil.copy(RACINE + 'app/js/ecran-materiel.js', copie + 'app/js/')
sw = open(RACINE + 'app/sw.js').read(); open(copie + 'app/sw.js', 'w').write(sw.replace("  'js/carnet.js',\n", '')); manque_js = syntaxe()
open(copie + 'app/sw.js', 'w').write(sw.replace("  'css/appli.css',\n", '')); manque_css = syntaxe()
note(L, 'G26 D44 (un test voit un nom déclaré deux fois et un module oublié dans la liste de sw.js) : correction réelle', temoin == 0 and double == 1 and manque_js == 1, f"sur une copie dans /tmp : copie intacte {temoin} échec ; nom déclaré deux fois dans ecran-materiel.js : {double} échec ; js/carnet.js retiré de la liste : {manque_js} échec")
note(L, 'G26b constat : le test de la liste de sw.js ne regarde que les fichiers de js/', 'info', f"css/appli.css retiré de la liste, sur la copie : {manque_css} échec du test. Aujourd'hui la liste est complète (G10, F50)")

# --- README ---
readme = open(RACINE + 'README.md').read()
note(L, 'G27 constat : ce que le README affirme', 'info', "vérifié par mes lots : trois gestes sans réglage (F01 à F03), six cibles (F13), analyse d'une photo et photo gardée (F17 à F23), doublés nets comptés pour deux (D04), trou désigné et doublé proposé (D23, D24), plusieurs armes dont une par défaut (A05 à A12), stock qui baisse et alerte (B08 à B13), carnet (lot C), résultat (A07, F05), séries dans Progression (F08), sans réseau (F50 à F53). "
     "Écarts : 1. « docs/preuve-de-test-1.0.0-beta.4.md » est cité mais n'existe pas encore (annoncé comme à écrire après mon passage). 2. « le stock baisse à chaque série gardée » : pas pour un tir simulé (l'appli, elle, le dit bien). 3. « donne les dates utiles » : voir les réserves du lot C. "
     f"4. « .github/workflows/pages.yml » : absent de ce dossier de travail ({os.path.exists(RACINE + '.github/workflows/pages.yml')}), présent dans le dépôt. 5. « Caméra arrière en direct » : vue seulement avec un film injecté.")
note(L, 'G28 suite d\'essais de l\'équipe (essais/navigateur/test_appli.py)', None, 'non lancée : elle écrit son rapport et ses captures hors de mon dossier. Son rapport du 27/12/2026 annonce 40 essais réussis sur 40 ; je ne l\'ai pas rejoué')
note(L, 'G29 « npm run banc »', None, 'non lancé : il écrit essais/resultats-cibleur.md, hors de mon dossier')
note(L, 'G30 nom de famille et nom de club dans les fichiers publics', None, 'non fait : je ne les connais pas. Les mots que je connais (nom d\'une autre appli, modèles et marques d\'armes, prénom) ont été cherchés : G01 à G03')
sauver('lot_g_resultats_complements.json')
