# TROISIÈME CONTRÔLE. Dossier : ce que la session principale annonce, vérifié dans les fichiers (lecture seule).
# Journal jusqu'à D54, plan d'actions MD47 à MD50, essais terrain T43 et T44, README (pas de retour à une version plus ancienne),
# dates des rapports de l'équipe, empreintes de app/ par rapport au second passage, tests du code pur (« npm test », lancé à part vers /tmp).
import datetime as dt, os, re
from p3_outils import *
L = 'G'
R = '/home/claude/clone-tir/'
heure = lambda ts: dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime('%H h %M min %S s')
mt = lambda p: os.path.getmtime(R + p)
lire = lambda f: {l.split()[1]: l.split()[0] for l in open(DOSSIER + f) if l.strip()}

# Empreintes
import hashlib
maintenant = {'./' + os.path.relpath(os.path.join(d, f), R + 'app'): hashlib.sha256(open(os.path.join(d, f), 'rb').read()).hexdigest() for d, _, fs in os.walk(R + 'app') for f in fs}
p2, p3 = lire('p2_empreintes_app.txt'), lire('p3_empreintes_app.txt'); p1 = lire('empreintes_app.txt')
changes = sorted(k for k in p3 if p2.get(k) != p3[k])
note(L, 'G50 P3 empreintes : trois fichiers de app/ ont changé depuis le second passage, aucun autre, aucun ajouté ni retiré', changes == ['./js/base.js', './js/ecran-materiel.js', './js/ecran-photo.js'] and set(p2) == set(p3), f"changés : {[(k[2:], heure(mt('app/' + k[2:]))) for k in changes]} ; {len(p3)} fichiers")
note(L, 'G51 P3 app/ n\'a pas bougé pendant mon contrôle (empreintes relues maintenant, égales à p3_empreintes_app.txt)', maintenant == p3, f"relu à {heure(dt.datetime.now().timestamp())} ; différences : {sorted(k for k in set(maintenant) | set(p3) if maintenant.get(k) != p3.get(k)) or 'aucune'}")
# Journal
j = json.load(open(R + 'essais/journal-corrections.json')); par = {e['id']: e for e in j}
txt = lambda i: (par[i]['defaut'] + ' ' + par[i]['correction']).lower() if i in par else ''
note(L, 'G52 P3 le journal va jusqu\'à D54 ; D52 à D54 décrivent les retouches du second passage', len(j) == 54 and j[-1]['id'] == 'D54' and 'cercle inscrit' in txt('D52') and 'sans certitude' in txt('D52') and 'coups tirés' in txt('D52') and 'une seule transaction' in txt('D53') and 'porte encore un impact' in txt('D54') and 'espace' in txt('D54'),
     f"{len(j)} entrées, la dernière : {j[-1]['id']}, fichier de {heure(mt('essais/journal-corrections.json'))} ; D52 : règle du trou rond par le cercle inscrit, trou affirmé seulement s'il est allongé, disposition de l'écran photo ; D53 : reprise de l'arme en une seule transaction (N1) ; D54 : trou sans rond plus désigné (N2), espaces dans une distance (A03)")
note(L, 'G53 constat P3 : ce que le journal ne dit pas', 'info', "D54 annonce « un trou n'est désigné comme doublé que s'il porte encore un impact » : vrai (D70 à D74). Il ne dit rien de deux effets de cette retouche, trouvés à ce contrôle : l'amas de trois en ligne n'est plus désigné (D55, D82) et la liste des doublés probables change d'ordre après « Annuler » (D78, D83)")
# Plan d'actions, essais terrain, README
plan = open(R + 'docs/plan_action_correctives.md').read()
lignes = {m: next((l for l in plan.split('\n') if l.startswith(f'| {m} ')), '') for m in ('MD47', 'MD48', 'MD49', 'MD50')}
note(L, 'G54 P3 le plan d\'actions porte MD47 à MD50', all(lignes.values()) and 'D52' in lignes['MD47'] and 'N1' in lignes['MD48'] and 'N2' in lignes['MD49'] and 'Mon arme (2)' in lignes['MD50'], f"fichier de {heure(mt('docs/plan_action_correctives.md'))} ; " + ' ; '.join(f"{m} : {l.split('|')[2].strip()[:95]}…" for m, l in lignes.items()))
terrain = open(R + 'docs/essai-terrain.md').read(); t = {m: next((l for l in terrain.split('\n') if l.startswith(f'| {m} ')), '') for m in ('T43', 'T44')}
note(L, 'G55 P3 la liste d\'essais terrain porte T43 et T44, « à tester »', all(t.values()) and 'Mon arme' in t['T43'] and 'Confirmer la suppression' in t['T44'] and all('à tester' in l for l in t.values()), ' ; '.join(f"{m} : {l.split('|')[2].strip()}" for m, l in t.items()))
readme = open(R + 'README.md').read()
note(L, 'G56 P3 le README dit qu\'on ne revient pas à une version plus ancienne', "n'est jamais remplacée par une version plus ancienne" in readme, next((l.strip() for l in readme.split('\n') if 'plus ancienne' in l), 'absent'))
# Rapports de l'équipe
dernier, quel = max((os.path.getmtime(os.path.join(d, f)), os.path.relpath(os.path.join(d, f), R)) for d, _, fs in os.walk(R + 'app') for f in fs)
suite = json.load(open(R + 'essais/rapport-1.0.0-beta.4.json')); passage = json.load(open(R + 'essais/rapport-1.0.0-beta.4-passage.json'))
ts = dt.datetime.fromisoformat(suite['date']).timestamp(); tp = [dt.datetime.fromisoformat(x['date']).replace(tzinfo=dt.timezone.utc).timestamp() for x in passage['passages']]
note(L, 'G57 P3 les rapports de l\'équipe sont postérieurs à la dernière modification de app/', ts > dernier and all(x > dernier for x in tp) and suite['reussis'] == suite['total'] == 44 and [(x['reussis'], x['total']) for x in passage['passages']] == [(5, 5), (8, 8)],
     f"dernier fichier modifié dans app/ : {quel}, {heure(dernier)} ; suite du navigateur : {heure(ts)}, {suite['reussis']} sur {suite['total']} ; passages : {[(x['depuis'], heure(y), str(x['reussis']) + ' sur ' + str(x['total'])) for x, y in zip(passage['passages'], tp)]} ; je n'ai contrôlé que les dates et les totaux")
# Tests du code pur
t = open(TMP + 'p3-npm-test.txt').read(); c = {k: int(re.search(rf'^# {k} (\d+)', t, re.M).group(1)) for k in ('tests', 'pass', 'fail', 'skipped')}; duree = float(re.search(r'^# duration_ms ([\d.]+)', t, re.M).group(1)) / 1000
note(L, 'G58 P3 « npm test » passe sur ce code', c['fail'] == 0 and c['pass'] == c['tests'] > 0, f"{c['pass']} tests réussis sur {c['tests']}, {c['fail']} en échec, {c['skipped']} sautés, en {duree:.0f} s (lancé par moi pendant mes autres essais)")
docs = sorted(os.listdir(R + 'docs'))
note(L, 'G59 constat P3 : docs/preuve-de-test-1.0.0-beta.4.md', 'info', f"présent : {'preuve-de-test-1.0.0-beta.4.md' in docs} ; annoncé comme à écrire après ce contrôle ; le README y renvoie")
sw = open(R + 'app/sw.js').read()
note(L, 'G60 constat P3 : nom du cache et sw.js', 'info', f"VERSION = {re.search(chr(39) + '(mouche-[^' + chr(39) + ']+)', sw).group(1)} ; sw.js du {heure(mt('app/sw.js'))}, inchangé depuis le premier passage alors que {len([k for k in p3 if p1.get(k) != p3[k]])} fichiers de l'appli ont changé depuis. Sans conséquence si aucun téléphone n'a reçu une bêta 4 d'avant les corrections")
note(L, 'G61 suite de l\'équipe, essais de passage, « npm run banc »', None, 'non lancés par moi : ils écrivent hors de mon dossier')
note(L, 'G62 nom de famille et nom de club dans les fichiers publics', None, 'non fait : je ne les connais pas')
sauver('lot_g_resultats_dossier.json')
