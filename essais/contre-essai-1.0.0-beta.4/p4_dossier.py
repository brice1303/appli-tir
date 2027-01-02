# QUATRIÈME CONTRÔLE. Dossier : ce que la session principale annonce, vérifié dans les fichiers (lecture seule).
# Empreintes de app/ par rapport au troisième contrôle, journal jusqu'à D55, plan d'actions (MD51, MD50 complété), essai F45 de l'équipe,
# dates des rapports de l'équipe, tests du code pur (« npm test », lancé par moi vers /tmp).
import datetime as dt, hashlib, os, re
from p4_outils import *
L = 'G'
R = '/home/claude/clone-tir/'
heure = lambda ts: dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime('%H h %M min %S s')
mt = lambda p: os.path.getmtime(R + p)
lire = lambda f: {l.split()[1]: l.split()[0] for l in open(DOSSIER + f) if l.strip()}
maintenant = {'./' + os.path.relpath(os.path.join(d, f), R + 'app'): hashlib.sha256(open(os.path.join(d, f), 'rb').read()).hexdigest() for d, _, fs in os.walk(R + 'app') for f in fs}
p3, p4 = lire('p3_empreintes_app.txt'), lire('p4_empreintes_app.txt'); changes = sorted(k for k in p4 if p3.get(k) != p4[k])
note(L, 'G70 P4 empreintes : deux fichiers de app/ ont changé depuis le troisième contrôle, aucun autre, aucun ajouté ni retiré', changes == ['./js/ecran-photo.js', './js/vision/photo.js'] and set(p3) == set(p4), f"changés : {[(k[2:], heure(mt('app/' + k[2:])), p4[k][:16]) for k in changes]} ; {len(p4)} fichiers")
note(L, 'G71 P4 app/ n\'a pas bougé pendant mon contrôle (empreintes relues maintenant, égales à p4_empreintes_app.txt)', maintenant == p4, f"relu à {heure(dt.datetime.now().timestamp())} ; différences : {sorted(k for k in set(maintenant) | set(p4) if maintenant.get(k) != p4.get(k)) or 'aucune'}")
copie3 = {'./' + os.path.relpath(os.path.join(d, f), TMP + 'copie3/app'): hashlib.sha256(open(os.path.join(d, f), 'rb').read()).hexdigest() for d, _, fs in os.walk(TMP + 'copie3/app') for f in fs}
note(L, 'G72 P4 le code du troisième contrôle servi pour mes contrôles négatifs est bien celui de p3_empreintes_app.txt', copie3 == p3, f"{len(copie3)} fichiers reconstitués dans /tmp ; différences : {sorted(k for k in set(copie3) | set(p3) if copie3.get(k) != p3.get(k)) or 'aucune'}")
j = json.load(open(R + 'essais/journal-corrections.json')); d55 = j[-1]; txt = (d55['defaut'] + ' ' + d55['correction']).lower()
note(L, 'G73 P4 le journal va jusqu\'à D55, qui décrit les deux régressions et leur correction', len(j) == 55 and d55['id'] == 'D55' and 'amas' in txt and 'annuler' in txt and 'étendue' in txt and 'rang' in txt, f"{len(j)} entrées, fichier de {heure(mt('essais/journal-corrections.json'))} ; D55 : « {d55['correction'][:200]} »")
plan = open(R + 'docs/plan_action_correctives.md').read(); li = {m: next((l for l in plan.split('\n') if l.startswith(f'| {m} ')), '') for m in ('MD50', 'MD51')}
note(L, 'G74 P4 le plan d\'actions porte MD51, et MD50 est complété par mes constats D72b, D73b et A83', 'N3' in li['MD51'] and 'N4' in li['MD51'] and 'D55' in li['MD51'] and 'au lieu d\'inviter à toucher le trou oublié' in li['MD50'] and '« 1.000 » et « 1,000 »' in li['MD50'], f"fichier de {heure(mt('docs/plan_action_correctives.md'))} ; MD51 : {li['MD51'].split('|')[2].strip()[:120]}… ; MD50, ajouts : « quand le rond du vrai doublé a été retiré, l'écran peut désigner un autre trou… », « 1.000 et 1,000 sont lus 1 mètre »")
note(L, 'G75 constat P4 : la limite du trou voisin (mon constat D90) dans le dossier', 'info', f"un trou « voisin » (le mot seul, au singulier) : plan d'actions {bool(re.search(r'voisin(?!e)', plan.lower()))}, journal {bool(re.search(r'voisin(?!e)', json.dumps(j, ensure_ascii=False).lower()))}. La limite m'a été annoncée par la session principale ; je ne la trouve écrite ni dans le plan d'actions ni dans le journal")
suite = json.load(open(R + 'essais/rapport-1.0.0-beta.4.json')); passage = json.load(open(R + 'essais/rapport-1.0.0-beta.4-passage.json')); essai = open(R + 'essais/navigateur/test_appli.py').read()
f45 = next((e for e in suite['essais'] if e.get('id') == 'F45'), None)
note(L, 'G76 P4 la suite de l\'équipe a un essai F45 de plus, réussi dans son rapport', "@essai('F45'" in essai and f45 is not None and f45['resultat'] == 'réussi' and suite['total'] == 45, f"F45 : « {f45 and f45['fonction']} », {f45 and f45['resultat']} ; test_appli.py du {heure(mt('essais/navigateur/test_appli.py'))}")
dernier, quel = max((os.path.getmtime(os.path.join(d, f)), os.path.relpath(os.path.join(d, f), R)) for d, _, fs in os.walk(R + 'app') for f in fs)
ts = dt.datetime.fromisoformat(suite['date']).timestamp(); tp = [dt.datetime.fromisoformat(x['date']).replace(tzinfo=dt.timezone.utc).timestamp() for x in passage['passages']]
note(L, 'G77 P4 les rapports de l\'équipe sont postérieurs à la dernière modification de app/', ts > dernier and all(x > dernier for x in tp) and suite['reussis'] == suite['total'] == 45 and [(x['reussis'], x['total']) for x in passage['passages']] == [(5, 5), (8, 8)],
     f"dernier fichier modifié dans app/ : {quel}, {heure(dernier)} ; suite du navigateur : {heure(ts)}, {suite['reussis']} sur {suite['total']} ; passages : {[(x['depuis'], heure(y), str(x['reussis']) + ' sur ' + str(x['total'])) for x, y in zip(passage['passages'], tp)]} ; je n'ai contrôlé que les dates et les totaux")
t = open(TMP + 'p4-npm-test.txt').read(); c = {k: int(re.search(rf'^# {k} (\d+)', t, re.M).group(1)) for k in ('tests', 'pass', 'fail', 'skipped')}; duree = float(re.search(r'^# duration_ms ([\d.]+)', t, re.M).group(1)) / 1000
note(L, 'G78 P4 « npm test » passe sur ce code', c['fail'] == 0 and c['pass'] == c['tests'] == 136, f"{c['pass']} tests réussis sur {c['tests']} (135 au troisième contrôle), {c['fail']} en échec, {c['skipped']} sautés, en {duree:.0f} s ; lancé par moi, sortie du {heure(os.path.getmtime(TMP + 'p4-npm-test.txt'))}")
docs = sorted(os.listdir(R + 'docs'))
note(L, 'G79 constat P4 : docs/preuve-de-test-1.0.0-beta.4.md', 'info', f"présent : {'preuve-de-test-1.0.0-beta.4.md' in docs} ; le README y renvoie")
sw = open(R + 'app/sw.js').read()
note(L, 'G80 constat P4 : nom du cache et sw.js', 'info', f"VERSION = {re.search(chr(39) + '(mouche-[^' + chr(39) + ']+)', sw).group(1)} ; sw.js du {heure(mt('app/sw.js'))}, inchangé depuis le premier passage")
note(L, 'G81 suite de l\'équipe, essais de passage, « npm run banc »', None, 'non lancés par moi : ils écrivent hors de mon dossier')
note(L, 'G82 nom de famille et nom de club dans les fichiers publics', None, 'non fait : je ne les connais pas')
sauver('lot_g_resultats_dossier.json')
