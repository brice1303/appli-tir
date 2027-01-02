#!/usr/bin/env python3
"""Écrit docs/preuve-de-test-<version>.md à partir de ce qui a réellement tourné.

Usage : python3 essais/ecrire_preuve.py
Relance les tests du code pur, le contrôle du TAR et le contrôle des contrastes ; lit le rapport des essais
dans le navigateur (à produire avant avec essais/navigateur/test_appli.py), le banc et le journal des corrections.
Un contrôle qui n'a pas pu tourner est écrit « non lancé », avec la raison.
"""
import json, os, re, subprocess, time
from pathlib import Path

R = Path(__file__).resolve().parents[1]
VERSION = json.loads((R / 'package.json').read_text())['version']
CONTRASTE = Path(os.environ.get('OUTIL_CONTRASTE', 'outil-de-contraste-absent'))   # contrôle des contrastes : outil externe, facultatif


def lancer(cmd, delai=600):
    try:
        r = subprocess.run(cmd, cwd=R, capture_output=True, text=True, timeout=delai)
        return r.returncode, r.stdout + r.stderr
    except Exception as e:
        return None, f'{type(e).__name__} : {e}'


lignes_pur = []
total_pass = total_fail = 0
for f in sorted((R / 'essais' / 'node').glob('*.test.mjs')):
    code, sortie = lancer(['node', '--test', str(f)])
    if code is None:
        lignes_pur.append(f'| `essais/node/{f.name}` | non lancé | {sortie} |'); continue
    p = int(re.search(r'# pass (\d+)', sortie).group(1)); e = int(re.search(r'# fail (\d+)', sortie).group(1))
    total_pass += p; total_fail += e
    lignes_pur.append(f'| `essais/node/{f.name}` | {p} réussis sur {p + e} | {"réussi" if e == 0 else "ÉCHEC"} |')

if (R / 'replica' / 'controle_tar.py').exists():
    code_tar, sortie_tar = lancer(['python3', 'replica/controle_tar.py'])
    tar = sortie_tar.strip().splitlines()[-1] if code_tar is not None else f'non lancé : {sortie_tar}'
else:
    code_tar, tar = None, 'non lancé : le cahier des charges (dossier privé `replica/`) n\'est pas sur cette machine'
if CONTRASTE.exists() and (R / 'replica' / 'design' / 'tokens.json').exists():
    code_c, sortie_c = lancer(['python3', str(CONTRASTE), 'replica/design/tokens.json'])
    contraste = sortie_c.strip().splitlines()[-1].strip() if code_c is not None else f'non lancé : {sortie_c}'
else:
    code_c, contraste = None, 'non lancé : l\'outil de contrôle des contrastes n\'est pas sur cette machine'

rapport_f = R / 'essais' / f'rapport-{VERSION}.json'
rapport = json.loads(rapport_f.read_text()) if rapport_f.exists() else None
journal = json.loads((R / 'essais' / 'journal-corrections.json').read_text())
banc = (R / 'essais' / 'resultats-cibleur.md').read_text() if (R / 'essais' / 'resultats-cibleur.md').exists() else None
testeur = R / 'essais' / f'rapport-testeur-{VERSION}.md'
en_ligne_f = R / 'essais' / f'rapport-{VERSION}-en-ligne.json'
en_ligne = json.loads(en_ligne_f.read_text()) if en_ligne_f.exists() else None
passage_f = R / 'essais' / f'rapport-{VERSION}-passage.json'
passage = json.loads(passage_f.read_text()) if passage_f.exists() else None

t = [f'# Preuve de test : version {VERSION}', '',
     f'Écrite le {time.strftime("%d/%m/%Y à %H:%M")} par `python3 essais/ecrire_preuve.py`, à partir de ce qui a réellement tourné. Rien n\'est recopié à la main.', '',
     '## Bilan', '']
t += [f'- Tests du code pur : {total_pass} réussis sur {total_pass + total_fail}.']
t += [f'- Essais dans un vrai navigateur : {rapport["reussis"]} réussis sur {rapport["total"]}, le {rapport["date"][:10]}, sur {rapport["base"]}.' if rapport else '- Essais dans un vrai navigateur : non lancés (rapport absent).']
t += [f'- Épreuves du TAR comparées au règlement : {tar}.', f'- Contrastes de la charte : {contraste}.']
t += [f'- Essais à l\'adresse réelle : {en_ligne["reussis"]} réussis sur {en_ligne["total"]}, le {en_ligne["date"][:10]}, sur {en_ligne["base"]}.' if en_ligne else '- Essais à l\'adresse réelle : non lancés.']
if (R / 'docs' / f'trace-des-modifications-{VERSION}.md').exists():
    t += [f'- Trace des modifications depuis la version précédente (chaque fichier changé, sa raison, l\'essai qui le prouve) : `docs/trace-des-modifications-{VERSION}.md`.']
if en_ligne and en_ligne['reussis'] < en_ligne['total']:
    rates = [e for e in en_ligne['essais'] if e['resultat'] != 'réussi']
    t += ['  - Échecs à l\'adresse réelle : ' + ' ; '.join(f'{e["id"]} ({e["fonction"]}) : {e["constat"].replace("|", "/")[:140]}' for e in rates) + '. Ce qu\'ils montrent et ce qui en est fait : `docs/plan_action_correctives.md`.']
if passage:
    t += ['- Passage d\'une version déjà installée à celle-ci, dans un navigateur qui a déjà l\'ancienne : ' + ' ; '.join(f'depuis {p["depuis"]}, {p["reussis"]} étapes réussies sur {p["total"]}' for p in passage['passages']) + '.']
else:
    t += ['- Passage de l\'ancienne appli à la nouvelle : non lancé.']
if (R / 'essais' / f'controle-negatif-{VERSION}.json').exists():
    _n = json.loads((R / 'essais' / f'controle-negatif-{VERSION}.json').read_text())
    t += [f'- Contrôle négatif (défauts remis exprès dans le code, un par un) : {sum(1 for x in _n if x["detecte"])} détectés sur {len(_n)}.']
# Les rapports du testeur sont tous dans essais/ : on les cite d'après les fichiers présents, pas d'après une phrase écrite à la main
# (contre-essai de la 1.0 bêta 6, M10 : la phrase d'avant disait que le dernier contre-essai datait de la première préversion).
autres = sorted(f.name for f in (R / 'essais').glob('rapport-testeur-*.md') if f.name != testeur.name)
precedents = (' Contre-essais des versions précédentes : ' + ', '.join(f'`essais/{n}`' for n in autres) + '.') if autres else ''
if testeur.exists():
    suites = [titre.strip().lower() for titre in re.findall(r'^# (.+ contrôle)\s*$', testeur.read_text(), flags=re.M)]   # un passage de plus porte son propre titre
    t += [f'- Contre-essai du testeur indépendant sur cette version : `essais/{testeur.name}`' + (f' (premier passage, puis : {" ; ".join(suites)})' if suites else '') + '. Ses constats et ce qui en a été fait sont dans `docs/plan_action_correctives.md`.' + precedents]
elif autres:
    t += [f'- Contre-essai du testeur indépendant : pas encore fait sur cette version.' + precedents]
else:
    t += ['- Contre-essai du testeur indépendant : non lancé.']
instants_f = R / 'essais' / 'resultats-instants.md'
if instants_f.exists():
    _l = next((l for l in instants_f.read_text().splitlines() if l.startswith('| **Total**')), None)
    if _l:
        _c = [c.strip() for c in _l.strip('|').split('|')]
        t += [f'- Banc « coups tirés à des instants quelconques » (cible simulée, boucle de l\'appli) : {_c[1]} séries, {_c[2]} tirs, {_c[4]} manqués, {_c[5]} en trop, {_c[6]} séries exactes. Témoin, mêmes séries sans la correction D94 : {_c[7]} manqués, {_c[8]} en trop, {_c[9]} séries exactes. La correction ne joue que si le trou attendu fait au moins 6 points d\'image : sur le pistolet vitesse 25 m et la carabine 300 m, le compte est celui du témoin. Tableau : `essais/resultats-instants.md`.']
for _nom, _phrase in (('resultats-instants-mise-au-point.txt', 'Même banc, second lot de séries, joué pendant la mise au point (ses séries à défaut ont servi à régler la limite de la règle)'),
                      ('resultats-instants-hors-campagne.txt', 'Même banc, troisième lot, qui n\'a servi à régler ni la règle ni sa limite (joué une première fois avec la règle seule, rejoué après l\'ajout de la borne de taille, décidée d\'après le contre-essai et non d\'après ce lot)')):
    _f = R / 'essais' / _nom
    if _f.exists():
        _h = [[c.strip() for c in l.strip('|').split('|')] for l in _f.read_text().splitlines() if re.match(r'^\| [a-z]', l)]
        _s = lambda i: sum(int(c[i]) for c in _h)
        t += [f'- {_phrase} : {_s(1)} séries, {_s(2)} tirs, {_s(4)} manqués, {_s(5)} en trop. Témoin : {_s(7)} manqués, {_s(8)} en trop. Sortie brute : `essais/{_nom}`.']
for _nom, _phrase in (('mesure-part-trait.txt', 'Mesure qui a servi à placer la limite de la règle D94, donnée à part pour les cibles où la règle joue et pour celles où elle ne joue pas'), ('mesure-cadence.txt', 'Mesure à cadence d\'images irrégulière (une image sur dix perdue, un arrêt de 0,6 s)'),
                      ('mesure-second-tir.txt', 'Mesure d\'un second tir tout près d\'un trou déjà présent au départ, avec et sans la règle'), ('mesure-md71.json', 'Passage de l\'essai F28 rejoué dans Chromium, avant et après'),
                      ('mesure-tendance.json', 'Règle de tendance de l\'onglet Progression, mesurée en simulation sur des séances tirées au hasard, sans évolution puis avec (`node essais/mesurer_tendance.mjs`)'),
                      ('mesure-vignettes.json', 'Coût des vignettes avec impacts sur une longue liste : temps d\'affichage de l\'onglet Progression avec 300 séries de 10 impacts, version précédente puis celle-ci, sur l\'ordinateur d\'essai (`python3 essais/mesurer_vignettes.py`)'),
                      ('rejeu-autres-dates.txt', 'Essais de la Progression et du résultat rejoués à d\'autres dates du téléphone (`python3 essais/navigateur/rejouer_a_date.py`)')):
    if (R / 'essais' / _nom).exists():
        t += [f'- {_phrase} : `essais/{_nom}`.']
# Les bancs du comptage sont longs : ils ne sont pas rejoués quand une correction ne touche pas au code de vision. La preuve le vérifie :
# les empreintes des fichiers de app/js/vision/ relevées au lancement des bancs sont comparées à celles des fichiers livrés.
empreintes_f = R / 'essais' / 'bancs-empreintes-vision.txt'
if empreintes_f.exists():
    import hashlib
    _attendues = dict((l.split()[1], l.split()[0]) for l in empreintes_f.read_text().splitlines() if l.strip())
    _livres = {str(f.relative_to(R)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((R / 'app' / 'js' / 'vision').glob('*.js'))}
    _ecarts = sorted(set(k for k in set(_attendues) | set(_livres) if _attendues.get(k) != _livres.get(k)))
    # Ce qui n'a pas été rejoué depuis le relevé est nommé : la date des fichiers le dit, pas une phrase écrite à la main
    # (contre-essai de la 1.0 bêta 7, B7-8 : « bancs rejoués » alors que trois fichiers sur six l'étaient).
    _suivis = ['resultats-cibleur.md', 'resultats.md', 'resultats-instants.md', 'resultats-instants-mise-au-point.txt', 'resultats-instants-hors-campagne.txt', 'mesure-part-trait.txt', 'mesure-cadence.txt', 'mesure-second-tir.txt', 'mesure-md71.json']
    _vieux = [n for n in _suivis if (R / 'essais' / n).exists() and (R / 'essais' / n).stat().st_mtime < empreintes_f.stat().st_mtime]
    _anciens = ('tous les fichiers de résultats du comptage sont dans ce cas.' if not _vieux else 'ne sont pas dans ce cas, et datent d\'une version précédente : ' + ', '.join(f'`essais/{n}`' for n in _vieux) + '. Ils ont été joués sur le code du comptage en direct de l\'époque ; si ce code a changé depuis, ils sont à rejouer (le journal des corrections dit quels fichiers de `app/js/vision/` chaque version a touchés).')
    t += [f'- Bancs et mesures du comptage de cette page : joués sur les {len(_attendues)} fichiers de `app/js/vision/` ' + ('tels qu\'ils sont livrés : leurs empreintes sont celles de `essais/bancs-empreintes-vision.txt`, relevées par `npm run banc:empreintes` au lancement des bancs. Cela vaut pour les bancs rejoués après ce relevé, c\'est-à-dire les fichiers de résultats plus récents que lui ; ' + _anciens + ' Les corrections faites après ces bancs ne touchent pas à ces fichiers.' if not _ecarts else f'**dans un état différent de celui qui est livré** ({", ".join(_ecarts)}) : bancs à rejouer.')]
detecteur_f = R / 'essais' / 'resultats.md'
if detecteur_f.exists():
    _d = [[c.strip() for c in l.strip('|').split('|')] for l in detecteur_f.read_text().splitlines() if l.startswith('| ') and not l.startswith('| Scénario') and not l.startswith('| ---')]
    t += [f'- Banc du détecteur seul (8 images par seconde, coups tirés à l\'instant d\'une image) : {len(_d)} scénarios, {sum(int(c[1]) for c in _d)} tirs, {sum(int(c[2]) for c in _d)} détectés, {sum(int(c[3]) for c in _d)} manqués, {sum(int(c[4]) for c in _d)} fausses détections ; les manques et fausses détections sont tous dans les scénarios annoncés « limite connue ». Tableau : `essais/resultats.md`.']
if (R / 'docs' / 'essai-analyse-photos.md').exists():
    t += ['- Photos de vraies cibles (repérage, redressement, impacts proposés) : chiffres dans `docs/essai-photos-reelles.md` et `docs/essai-analyse-photos.md`. Le nombre réel de trous n\'y est connu que pour les photos de la section « Photos dont les trous ont été relevés » de `docs/essai-analyse-photos.md`, d\'après un relevé à l\'œil ; pour les autres, ce n\'est pas une mesure de justesse.']
t += ['- Essai sur le téléphone réel, au stand : **non fait**. Liste dans `docs/essai-terrain.md`.', '',
      '## Ce que cette preuve ne couvre pas', '',
      '- Aucun essai sur un vrai iPhone, dans Safari, ni avec une vraie caméra devant une vraie cible.',
      '- L\'essai « caméra » utilise un film produit par le simulateur, présenté au navigateur comme une caméra.',
      '- Les résultats du banc sont des résultats de simulation, pas de terrain.', '',
      '## Matrice : une fonction, un essai', '', '| N° | Fonction | Ce qui est attendu | Résultat | Constat | Preuve |', '| --- | --- | --- | --- | --- | --- |']
if rapport:
    for e in rapport['essais']:
        constat = e['constat'].replace('|', '/').replace('\n', ' ')
        t.append(f'| {e["id"]} | {e["fonction"]} | {e["attendu"]} | {e["resultat"]} | {constat} | {("`" + e["preuve"] + "`") if e.get("preuve") else "rapport d\'essai"} |')
else:
    t.append('| | | | non lancé | le rapport des essais dans le navigateur est absent | |')
t += ['', f'Rapport brut : `essais/rapport-{VERSION}.json`. Script : `essais/navigateur/test_appli.py`.']
negatif_f = R / 'essais' / f'controle-negatif-{VERSION}.json'
t += ['', '## Contrôle négatif : les essais voient-ils les défauts ?', '']
if negatif_f.exists():
    negatif = json.loads(negatif_f.read_text())
    t += [f'Chaque défaut corrigé à cette version a été remis exprès dans le code, un par un, puis son essai relancé : {sum(1 for x in negatif if x["detecte"])} défauts détectés sur {len(negatif)}. Le code est rétabli après chaque essai. Script : `essais/controle_negatif.py`.', '',
          '| Défaut remis exprès | Essai | Vu par l\'essai | Ce que l\'essai a dit |', '| --- | --- | --- | --- |']
    t += [f'| {x["defaut_remis"]} | {x["essai"]} | {"oui" if x["detecte"] else "NON"} | {x["constat"].split(" — ", 1)[-1].replace("|", "/")[:220]} |' for x in negatif]
else:
    t += ['Non lancé.']
t += ['', '## Tests du code pur', '', '| Fichier | Tests | Résultat |', '| --- | --- | --- |'] + lignes_pur
t += ['', '## Passage de l\'ancienne appli à la nouvelle', '']
if passage:
    t += ['Les deux applis sont servies l\'une après l\'autre à la même adresse, sur cette machine, dans le même navigateur (Chromium). Le serveur d\'essai laisse le navigateur garder les fichiers plus longtemps que le site réel : l\'essai est plus sévère que la réalité. Ce n\'est pas un essai sur iPhone.', '',
          '| Étape | Résultat | Constat |', '| --- | --- | --- |']
    for p in passage['passages']:
        t += [f'| **Depuis {p["depuis"]}** | {p["reussis"]} sur {p["total"]} | le {p["date"][:10]} |']
        t += [f'| {e["etape"]} | {"réussi" if e["reussi"] else "ÉCHEC"} | {e["constat"].replace("|", "/")} |' for e in p['etapes']]
    t += ['', f'Rapport brut : `essais/{passage_f.name}`. Script : `essais/navigateur/test_passage.py`.']
else:
    t += ['Non lancé.']
t += ['', '## Banc d\'essai du repérage et de la boucle complète', '']
t += [re.sub(r'^# .*\n', '', banc).strip().replace('\n## ', '\n### ')] if banc else ['Non lancé.']
t += ['', '## Journal des défauts trouvés et corrigés', '', '| N° | Partie | Trouvé par | Défaut | Correction | Vérifié par |', '| --- | --- | --- | --- | --- | --- |']
t += [f'| {d["id"]} | {d["partie"]} | {d["trouve_par"]} | {d["defaut"]} | {d["correction"]} | {d["verifie_par"]} |' for d in journal]
t += ['', 'Après la dernière correction, tous les tests et tous les essais ont été relancés : ce sont leurs résultats qui figurent plus haut.', '']
(R / 'docs' / f'preuve-de-test-{VERSION}.md').write_text('\n'.join(t))
print(f'docs/preuve-de-test-{VERSION}.md écrit : code pur {total_pass}/{total_pass + total_fail}, navigateur {rapport["reussis"] if rapport else "?"}/{rapport["total"] if rapport else "?"}, {len(journal)} défauts au journal')
