# SECOND PASSAGE : même script qu'au premier passage ; la balise « claude:search » doit avoir disparu de la page publique.
# Lot G : le dossier à publier (tout le projet sauf replica/). Contenu privé, mots interdits, version, liste de sw.js.
# Les mots cherchés (nom d'une autre appli, modèles d'armes, noms privés) sont lus dans un fichier tenu HORS du projet :
# ils ne doivent apparaître dans aucun fichier public, donc pas non plus dans ce script ni dans sa sortie.
# Quand un motif est trouvé, la sortie donne la famille du motif, le fichier et la ligne, jamais le mot.
import hashlib, os, re, subprocess
from p2_outils import *
L = 'G'
RACINE = '/home/claude/clone-tir/'
MOTIFS = [l.strip().split('|', 1) for l in open('/tmp/ce-b4/prive/motifs.txt') if l.strip() and not l.startswith('#')]
TEXTE = ('.md', '.js', '.mjs', '.json', '.py', '.html', '.css', '.txt', '.sh', '.svg', '.webmanifest', '.csv', '.jsonl', '.yml', '.gitignore')


def fichiers(prive=False):
    for d, sous, fs in os.walk(RACINE):
        rel = os.path.relpath(d, RACINE)
        dans_prive = rel == 'replica' or rel.startswith('replica/')
        if 'node_modules' in rel or '__pycache__' in rel or rel.startswith('.git'): continue
        if dans_prive != prive: continue
        for f in fs: yield os.path.join(d, f)


publics = list(fichiers()); prives = list(fichiers(prive=True))
# 1. Mots interdits
trouves = []
for f in publics:
    if not f.endswith(TEXTE) and os.path.basename(f) not in ('.gitignore',): continue
    try: lignes = open(f, encoding='utf-8', errors='replace').read().split('\n')
    except Exception: continue
    for famille, motif in MOTIFS:
        for n, ligne in enumerate(lignes, 1):
            if re.search(motif, ligne, re.I): trouves.append((famille, os.path.relpath(f, RACINE), n))
par = {}
for famille, f, n in trouves: par.setdefault(famille, {}).setdefault(f, []).append(n)
textes = sum(1 for f in publics if f.endswith(TEXTE))
note(L, 'G01 nom d\'une autre appli de tir : aucune occurrence dans les fichiers publics', 'appli' not in par, f"{textes} fichiers de texte lus ; trouvé dans : { {f: l[:5] for f, l in par.get('appli', {}).items()} or 'rien'}")
note(L, 'G02 modèle ou marque d\'arme réelle : aucune occurrence dans les fichiers publics', 'modele' not in par, f"{sum(len(m[1].split('|')) for m in MOTIFS if m[0] == 'modele')} motifs cherchés ; trouvé dans : { {f: l[:5] for f, l in par.get('modele', {}).items()} or 'rien'}")
note(L, 'G03 constat : prénom du propriétaire et autres noms privés connus de moi', 'info', f"trouvé dans (fichier : lignes) : { {f: l[:6] for f, l in par.get('prive', {}).items()} or 'rien'}")
# 2. Aucun fichier du dossier privé recopié ailleurs
def empreinte(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
ep = {}
for f in prives:
    if os.path.getsize(f) > 0: ep.setdefault(empreinte(f), []).append(os.path.relpath(f, RACINE))
copies = [(os.path.relpath(f, RACINE), ep[e]) for f in publics if os.path.getsize(f) > 0 for e in [empreinte(f)] if e in ep]
# Deux fichiers de l'appli sont fabriqués à partir du cahier des charges et faits pour être livrés : le catalogue des cibles et les jetons de la charte.
LIVRES = {'app/donnees/cibles.json', 'app/css/jetons.css'}
autres = [c for c in copies if c[0] not in LIVRES]
note(L, 'G04 aucun fichier du dossier privé n\'est recopié ailleurs dans le projet (empreintes), hors les deux fichiers faits pour être livrés', not autres, f"{len(prives)} fichiers privés, {len(publics)} fichiers publics comparés ; copies inattendues : {autres[:5] or 'aucune'} ; identiques à leur source, par construction : {sorted(c[0] for c in copies if c[0] in LIVRES)}")
jpeg = [os.path.relpath(f, RACINE) for f in publics if f.lower().endswith(('.jpg', '.jpeg', '.heic'))]
note(L, 'G05 aucune photo (JPEG, HEIC) hors du dossier privé', not jpeg, str(jpeg[:8] or 'aucune'))
ign = open(RACINE + '.gitignore').read()
note(L, 'G06 .gitignore écarte le dossier privé et les captures PNG des contre-essais', 'replica/' in ign and 'essais/contre-essai-*/*.png' in ign, ign.replace('\n', ' | ')[:300])
# 3. Version
v = {}
v['package.json'] = json.load(open(RACINE + 'package.json'))['version']
v['app/js/app.js'] = re.search(r"VERSION = '([^']+)'", open(RACINE + 'app/js/app.js').read()).group(1)
v['app/sw.js'] = re.search(r"const VERSION = '([^']+)'", open(RACINE + 'app/sw.js').read()).group(1)
v['README.md'] = re.search(r"Version ([^,\n]+\(([^)]+)\))", open(RACINE + 'README.md').read()).group(2)
note(L, 'G07 même version partout : package.json, app.js, sw.js, README', v == {'package.json': '1.0.0-beta.4', 'app/js/app.js': '1.0.0-beta.4', 'app/sw.js': 'mouche-1.0.0-beta.4', 'README.md': '1.0.0-beta.4'}, str(v))
restes = []
for f in ['README.md', 'CLAUDE.md', 'package.json'] + [os.path.relpath(x, RACINE) for x in publics if '/app/' in x and x.endswith(TEXTE)]:
    for n, ligne in enumerate(open(RACINE + f, encoding='utf-8').read().split('\n'), 1):
        if re.search(r'beta\.[123]\b|bêta [123]\b', ligne) and 'VERSION_LISIBLE' not in ligne and '« 1.0.0-beta.3 » se lit' not in ligne and 'Jusqu\'à la 1.0 bêta 3' not in ligne: restes.append(f"{f}:{n}")   # P2 : app/js/base.js explique en commentaire ce que gardait la bêta 3 : ce n'est pas un oubli
note(L, 'G08 aucune mention d\'une bêta précédente oubliée dans l\'appli, le README, CLAUDE.md', not restes, str(restes or 'aucune'))
docs = sorted(os.listdir(RACINE + 'docs'))
note(L, 'G09 à faire avant mise en ligne (annoncé) : docs/preuve-de-test-1.0.0-beta.4.md', 'info', f"présent : {'preuve-de-test-1.0.0-beta.4.md' in docs} ; docs/ contient : {docs} ; le README y renvoie")
# 4. Liste de sw.js
sw = open(RACINE + 'app/sw.js').read(); liste = re.findall(r"^\s+'([^']+)',$", sw, re.M)
reels = sorted(os.path.relpath(os.path.join(d, f), RACINE + 'app') for d, _, fs in os.walk(RACINE + 'app') for f in fs if f != 'sw.js')
note(L, 'G10 la liste de app/sw.js contient tous les fichiers de l\'appli, et rien qui n\'existe pas', sorted(x for x in liste if x != './') == reels and './' in liste, f"{len(liste)} entrées, {len(reels)} fichiers ; manquants : {sorted(set(reels) - set(liste))} ; en trop : {sorted(set(liste) - set(reels) - {'./'})}")
html = open(RACINE + 'app/index.html').read(); refs = re.findall(r'(?:href|src)="([^"#]+)"', html) + [i['src'] for i in json.load(open(RACINE + 'app/manifest.webmanifest'))['icons']]
note(L, 'G11 tout fichier cité par index.html et par le manifeste existe ; aucune adresse extérieure dans l\'appli', all(os.path.exists(RACINE + 'app/' + r) for r in refs) and not re.findall(r'https?://', ''.join(open(f, encoding='utf-8', errors='replace').read() for f in publics if '/app/' in f and f.endswith(('.js', '.html', '.css', '.webmanifest')))), f"{refs}")
meta = re.findall(r'<meta name="([^"]+)"', html)
note(L, 'G12 P2 : la balise « claude:search » n\'est plus dans la page publique', 'claude:search' not in html, f"balises : {meta}")
sauver('lot_g_resultats.json')
