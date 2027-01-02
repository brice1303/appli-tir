# SECOND PASSAGE. Lot G, compléments : tests du code pur, vérification par moi-même des corrections D45 à D51 (à partir de MES résultats
# du second passage), contrôle négatif du test de la liste hors réseau sur une COPIE dans /tmp, dates des rapports de l'équipe.
# Usage : python3 p2_lot_g_complements.py   (relit /tmp/ce-b4/p2-npm-test.txt, écrit par « npm test » lancé à part)
import datetime as dt, os, re, shutil, subprocess
from p2_outils import *
L = 'G'
RACINE = '/home/claude/clone-tir/'
R_ = lambda nom: json.load(open(DOSSIER + 'p2_' + nom))
def res(fichier, *debuts): return [r for r in R_(fichier) if r['code'].startswith(debuts)]
def tous_reussis(liste, n): return len(liste) >= n and all(r['resultat'] == 'réussi' for r in liste)
def dit(liste): return ', '.join(f"{r['code'].split(' ')[0]} {r['resultat']}" for r in liste)

t = open(TMP + 'p2-npm-test.txt').read(); chiffres = {k: int(re.search(rf'^# {k} (\d+)', t, re.M).group(1)) for k in ('tests', 'pass', 'fail', 'skipped')}; duree = float(re.search(r'^# duration_ms ([\d.]+)', t, re.M).group(1)) / 1000
note(L, 'G20 « npm test » passe sur l\'appli finale', chiffres['fail'] == 0 and chiffres['pass'] == chiffres['tests'] > 0, f"{chiffres['pass']} tests réussis sur {chiffres['tests']} (117 au premier passage), {chiffres['fail']} en échec, {chiffres['skipped']} sautés, en {duree:.0f} s")

a3 = res('lot_a3_resultats.json', 'A50', 'A51', 'A53', 'A54', 'A55', 'A56', 'A57', 'A58', 'A59', 'A60')
note(L, 'G31 D45 (deux armes : aucune fiche réécrite, arme nommée sur l\'accueil et l\'écran photo, arme de la série choisie sur le résultat) : correction réelle', tous_reussis(a3, 10), dit(a3))
c = res('lot_c_resultats.json', 'C21', 'C22', 'C27', 'C33', 'C40', 'C41', 'C42', 'C43') + res('lot_c_resultats_hasard.json', 'C90')
note(L, 'G32 D46 (carnet : chemin le plus court vers trois séances, 29 février, douze mois dépassés, « dès aujourd\'hui ») : correction réelle', tous_reussis(c, 12), dit(c))
m = res('lot_f_resultats_camera.json', 'B42', 'B44') + res('lot_b_resultats.json', 'B03b', 'B16b', 'B17 ', 'B17b')
note(L, 'G33 D47 (une série n\'est gardée qu\'une fois ; lot qui n\'avait plus assez de cartouches ; « Vide » ; espaces dans un nombre) : correction réelle', tous_reussis(m, 6), dit(m))
f = res('lot_a2_resultats.json', 'A40', 'A42', 'A43', 'A44') + res('lot_f_resultats_parcours.json', 'F38', 'F39', 'F40') + res('lot_a_resultats.json', 'A16', 'A20', 'A35') + res('lot_f_resultats_affichage.json', 'F75 ')
note(L, 'G34 D48 (fiches : messages effacés et reliés, échec d\'écriture dit, « Enregistrer et prendre par défaut », nouvelle arme par défaut annoncée, nom déjà pris refusé, « Confirmer la suppression ») : correction réelle', tous_reussis(f, 11), dit(f))
d = res('lot_d_resultats_bilan.json', 'D12 ', 'D13', 'D14', 'D15') + res('lot_d_resultats_gestes.json', 'D28', 'D46', 'D49 ', 'D50') + res('lot_d_resultats_amas.json', 'D55')
note(L, 'G35 D49 (photo : trou désigné hors de la vue dit à l\'écran, « sans certitude », tache ronde plus comptée pour deux, alerte qui cite le choix, « 1 coup », saisie invalide signalée) : correction réelle', tous_reussis(d, 11), dit(d) + ' ; la règle du trou rond de 20 h 17 faisait tomber un amas en triangle à un impact : retouchée à 21 h 04, sans entrée au journal')
e = res('lot_e_resultats.json', 'E04', 'E32', 'E33', 'E36', 'E40', 'E41', 'E43', 'E44', 'E60', 'E61 ', 'E62') + res('lot_f_resultats_parcours.json', 'F36'); e50 = res('lot_e_resultats.json', 'E50')[0]
note(L, 'G36 D50 (la base reste en version 1 ; série tirée dans l\'ancienne version gardée ; page plus ancienne que la base : « L\'appli a été mise à jour ») : correction réelle', tous_reussis(e, 12), dit(e) + f" ; réserve : « sans doublon » n'est pas tenu quand deux onglets s'ouvrent au même instant (E50 : {e50['resultat']})")
# D51 : contrôle négatif du test de la liste hors réseau, sur une copie
copie = TMP + 'copie2/'; shutil.rmtree(copie, ignore_errors=True); os.makedirs(copie + 'essais'); shutil.copytree(RACINE + 'app', copie + 'app'); shutil.copytree(RACINE + 'essais/node', copie + 'essais/node'); shutil.copy(RACINE + 'package.json', copie)
def syntaxe(): r = subprocess.run(['node', '--test', 'essais/node/syntaxe.test.mjs'], cwd=copie, capture_output=True, text=True).stdout; return int(re.search(r'^# fail (\d+)', r, re.M).group(1))
sw = open(RACINE + 'app/sw.js').read(); temoin = syntaxe(); essais = {}
for nom, ligne in (('feuille de style', "  'css/appli.css',\n"), ('image', "  'icones/icone-512.png',\n"), ('données', "  'donnees/cibles.json',\n"), ('module', "  'js/carnet.js',\n")):
    assert ligne in sw; open(copie + 'app/sw.js', 'w').write(sw.replace(ligne, '')); essais[nom + ' retiré de la liste'] = syntaxe()
open(copie + 'app/sw.js', 'w').write(sw.replace("  'js/carnet.js',\n", "  'js/carnet.js',\n  'js/absent.js',\n")); essais['fichier inexistant ajouté à la liste'] = syntaxe()
open(copie + 'app/sw.js', 'w').write(sw); open(copie + 'app/css/oublie.css', 'w').write('/* fichier de plus, hors liste */'); essais['fichier de plus dans app/, absent de la liste'] = syntaxe()
g = res('lot_g_resultats.json', 'G12') + res('lot_h_resultats.json', 'H10', 'H12') + res('lot_c_resultats.json', 'C71')
note(L, 'G37 D51 (balise retirée ; le test de la liste hors réseau couvre tous les fichiers ; « Nom du lot » ; « 1er » ; règle repliée) : correction réelle', temoin == 0 and all(v == 1 for v in essais.values()) and tous_reussis(g, 4), f"copie intacte : {temoin} échec ; {essais} ; {dit(g)}")

# Rapports de l'équipe : postérieurs à la dernière modification de l'appli ?
dernier = max(os.path.getmtime(os.path.join(d_, f_)) for d_, _, fs in os.walk(RACINE + 'app') for f_ in fs); quel = max(((os.path.getmtime(os.path.join(d_, f_)), os.path.relpath(os.path.join(d_, f_), RACINE)) for d_, _, fs in os.walk(RACINE + 'app') for f_ in fs))[1]
heure = lambda ts: dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime('%H h %M min %S s')
suite = json.load(open(RACINE + 'essais/rapport-1.0.0-beta.4.json')); passage = json.load(open(RACINE + 'essais/rapport-1.0.0-beta.4-passage.json'))
ts_suite = dt.datetime.fromisoformat(suite['date']).timestamp(); ts_pass = [dt.datetime.fromisoformat(p_['date']).replace(tzinfo=dt.timezone.utc).timestamp() for p_ in passage['passages']]
note(L, 'G38 les rapports de l\'équipe sont postérieurs à la dernière modification de app/', ts_suite > dernier and all(x > dernier for x in ts_pass) and suite['reussis'] == suite['total'] and all(p_['reussis'] == p_['total'] for p_ in passage['passages']),
     f"dernier fichier modifié dans app/ : {quel}, à {heure(dernier)} (temps universel) ; suite du navigateur : {heure(ts_suite)}, {suite['reussis']} sur {suite['total']} ; essais de passage : {[(p_['depuis'], heure(x), str(p_['reussis']) + ' sur ' + str(p_['total'])) for p_, x in zip(passage['passages'], ts_pass)]} ; je n'ai pas rejoué ces essais")
journal = json.load(open(RACINE + 'essais/journal-corrections.json')); mj = os.path.getmtime(RACINE + 'essais/journal-corrections.json')
note(L, 'G39 constat : le journal des corrections et les deux retouches de 21 h', 'info', f"journal : {len(journal)} entrées, la dernière est {journal[-1]['id']}, fichier modifié à {heure(mj)} ; app/js/vision/photo.js (21 h 04) et app/js/ecran-photo.js (21 h 14) ont changé après : la règle du trou rond par le cercle inscrit, le trou « affirmé » seulement s'il est allongé et la nouvelle disposition de l'écran photo n'y sont pas inscrits")
claude, readme = open(RACINE + 'CLAUDE.md').read(), open(RACINE + 'README.md').read()
note(L, 'G40 CLAUDE.md porte la règle de stockage et l\'interdiction de revenir à une version plus ancienne', 'reprendreDonnees()' in claude and 'On ne monte la version de la base que si la structure change' in claude and 'n\'est jamais remplacée par une version plus ancienne' in claude, 'les deux règles sont dans « Contraintes »')
note(L, 'G41 constat : README', 'info', f"mis à jour pour l'arme rappelée sur l'accueil, l'arme choisie sur le résultat, « vraie série gardée », le trou désigné « entouré en vert, ou signalé s'il est hors de la vue ». La règle « pas de retour à une version plus ancienne » n'y figure pas ({'plus ancienne' in readme}) : elle n'est que dans CLAUDE.md")
docs = sorted(os.listdir(RACINE + 'docs'))
plan = open(RACINE + 'docs/plan_action_correctives.md').read()
note(L, 'G42 constat : preuve de la bêta 4 (à écrire, annoncé) et plan d\'actions', 'info', f"docs/preuve-de-test-1.0.0-beta.4.md présent : {'preuve-de-test-1.0.0-beta.4.md' in docs} ; docs/plan_action_correctives.md modifié à {heure(os.path.getmtime(RACINE + 'docs/plan_action_correctives.md'))}, pendant mon second passage : il porte en « ouvert » le trou désigné à 10 % et le doublé posé à 2,5 mm (MD41 : {'MD41' in plan}), l'alerte de taille à sens unique (MD42 : {'MD42' in plan}), le gros plan accepté (MD30 : {'MD30' in plan}) ; il ne peut pas encore porter le doublon « Mon arme » de deux onglets ouverts ensemble (E50), trouvé après")
note(L, 'G28 suite d\'essais de l\'équipe (essais/navigateur/test_appli.py) et essais de passage', None, 'non lancés par moi : ils écrivent hors de mon dossier. Leurs rapports annoncent 44 sur 44, 5 sur 5 et 8 sur 8 (G38)')
note(L, 'G29 « npm run banc »', None, 'non lancé : il écrit essais/resultats-cibleur.md, hors de mon dossier')
note(L, 'G30 nom de famille et nom de club dans les fichiers publics', None, 'non fait : je ne les connais pas. Les mots que je connais ont été cherchés (G01 à G03)')
sauver('lot_g_resultats_complements.json')
