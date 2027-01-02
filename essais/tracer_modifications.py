#!/usr/bin/env python3
"""Trace des modifications d'une version : chaque fichier de l'appli qui a changé depuis la version précédente doit être
expliqué par une modification, avec sa raison, l'essai qui la prouve et les défauts remis exprès qui la surveillent.

Usage : python3 essais/tracer_modifications.py <dossier app/ de la version précédente>
Lit essais/trace-<version>.json (écrit à la main), les rapports d'essais et le contrôle négatif de la version.
Écrit docs/trace-des-modifications-<version>.md. S'arrête sans rien écrire si un fichier changé n'est cité par aucune modification,
si une modification cite un fichier qui n'a pas changé, ou si un essai cité n'existe pas ou n'a pas réussi.
"""
import difflib, json, subprocess, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
VERSION = json.loads((R / 'package.json').read_text())['version']
AVANT = Path(sys.argv[1]).resolve()
APRES = R / 'app'
TRACE = json.loads((R / 'essais' / f'trace-{VERSION}.json').read_text())


def fichiers(racine):
    return {str(f.relative_to(racine)): f for f in racine.rglob('*') if f.is_file()}


a, b = fichiers(AVANT), fichiers(APRES)
changes = {}
for nom in sorted(set(a) | set(b)):
    x = a[nom].read_bytes() if nom in a else None
    y = b[nom].read_bytes() if nom in b else None
    if x == y:
        continue
    try:
        la, lb = (x or b'').decode().splitlines(), (y or b'').decode().splitlines()
        d = list(difflib.unified_diff(la, lb, lineterm='', n=0))
        plus = sum(1 for l in d if l.startswith('+') and not l.startswith('+++'))
        moins = sum(1 for l in d if l.startswith('-') and not l.startswith('---'))
    except UnicodeDecodeError:
        plus = moins = None
    changes['app/' + nom] = {'ajoutees': plus, 'retirees': moins, 'etat': 'nouveau' if x is None else 'supprimé' if y is None else 'modifié'}

cites = {f for m in TRACE['modifications'] for f in m['fichiers'] if f.startswith('app/')}
erreurs = []
for f in sorted(set(changes) - cites):
    erreurs.append(f'fichier changé sans explication : {f}')
for f in sorted(cites - set(changes)):
    erreurs.append(f'fichier cité mais inchangé depuis la version précédente : {f}')

# Les essais cités doivent exister et avoir réussi, d'après les rapports de la version.
rapport_f = R / 'essais' / f'rapport-{VERSION}.json'
navigateur = {e['id']: e['resultat'] for e in json.loads(rapport_f.read_text())['essais']} if rapport_f.exists() else {}
negatif_f = R / 'essais' / f'controle-negatif-{VERSION}.json'
negatif = json.loads(negatif_f.read_text()) if negatif_f.exists() else []
for m in TRACE['modifications']:
    for e in m.get('essais_navigateur', []):
        if navigateur.get(e) != 'réussi':
            erreurs.append(f"{m['id']} : essai {e} {'absent du rapport' if e not in navigateur else navigateur[e]}")
    for fichier in m.get('tests_code', []):
        if not (R / fichier).exists():
            erreurs.append(f"{m['id']} : fichier de tests introuvable : {fichier}")
    for f in m['fichiers']:
        if not (R / f).exists():
            erreurs.append(f"{m['id']} : fichier cité introuvable : {f}")
    prefixe = m.get('defauts_remis')
    if prefixe:
        les_siens = [d for d in negatif if (d['defaut_remis'].startswith(prefixe) or any(m.get(k) and d['defaut_remis'].startswith(m[k]) for k in ('defauts_remis_aussi', 'defauts_remis_aussi2')))
                     and not any(d['defaut_remis'].startswith(x) for x in ([m['defauts_remis_sauf']] if isinstance(m.get('defauts_remis_sauf'), str) else m.get('defauts_remis_sauf', [])))]
        m['_remis'] = (sum(1 for d in les_siens if d['detecte']), len(les_siens))
        if negatif and not les_siens:
            erreurs.append(f"{m['id']} : aucun défaut remis exprès ne commence par « {prefixe} »")
        if any(not d['detecte'] for d in les_siens):
            erreurs.append(f"{m['id']} : un défaut remis exprès n'est pas détecté")
if erreurs:
    sys.exit('TRACE REFUSÉE :\n- ' + '\n- '.join(erreurs))

lisible = VERSION.replace('.0-beta.', ' bêta ')
t = [f'# Trace des modifications : version {lisible}', '',
     f"Écrite par `python3 essais/tracer_modifications.py`, qui compare l'appli livrée à celle de la version précédente, fichier par fichier. "
     f"Le programme refuse d'écrire cette page si un fichier de l'appli a changé sans être expliqué ci-dessous, ou si un essai cité n'a pas réussi.", '',
     TRACE['origine'], '',
     '## Ce qui a changé, et pourquoi', '',
     '| N° | Demande | Modification | Fichiers | Prouvée par | Défauts remis exprès |', '| --- | --- | --- | --- | --- | --- |']
for m in TRACE['modifications']:
    preuves = [', '.join(m.get('essais_navigateur', []))] if m.get('essais_navigateur') else []
    preuves += [f'`{f}`' for f in m.get('tests_code', [])]
    preuves += m.get('autres_preuves', [])
    remis = m.get('_remis')
    remis_txt = (f'{remis[0]} détectés sur {remis[1]}' if remis and remis[1] else 'non rejoués' if m.get('defauts_remis') else 'sans objet')
    t.append(f"| {m['id']} | {m['demande']} | {m['modification']} | {', '.join('`' + f + '`' for f in m['fichiers'])} | {' ; '.join(preuves) or 'sans objet'} | {remis_txt} |")
t += ['', "## Fichiers de l'appli changés depuis la version précédente", '',
      f"{len(changes)} fichiers sur {len(b)}. Les autres sont identiques, octet pour octet, à ceux de la version précédente.", '',
      '| Fichier | État | Lignes ajoutées | Lignes retirées | Modifications |', '| --- | --- | --- | --- | --- |']
for f, c in changes.items():
    qui = ', '.join(m['id'] for m in TRACE['modifications'] if f in m['fichiers'])
    t.append(f"| `{f}` | {c['etat']} | {c['ajoutees'] if c['ajoutees'] is not None else 'sans objet'} | {c['retirees'] if c['retirees'] is not None else 'sans objet'} | {qui} |")
vision = [f for f in changes if f.startswith('app/js/vision/')]
t += ['', ('Le code de vision (`app/js/vision/`) est inchangé : repérage, comptage et analyse d\'une photo sont ceux de la version précédente.' if not vision
           else 'Le code de vision a changé : ' + ', '.join(vision) + '. Les bancs sont à rejouer.'), '']
if TRACE.get('non_fait'):
    t += ['## Ce qui a été envisagé et non fait', ''] + [f'- {x}' for x in TRACE['non_fait']] + ['']
(R / 'docs' / f'trace-des-modifications-{VERSION}.md').write_text('\n'.join(t))
print(f"docs/trace-des-modifications-{VERSION}.md écrit : {len(TRACE['modifications'])} modifications, {len(changes)} fichiers de l'appli changés, tous expliqués")
