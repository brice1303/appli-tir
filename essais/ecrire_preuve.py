#!/usr/bin/env python3
"""Rassemble les résultats d'essais en un seul document de preuve : docs/preuve-de-test-<version>.md

Entrées : essais/rapport-<version>.json (navigateur), sortie de `node --test` (code pur),
essais/resultats.md (banc du détecteur), essais/journal-corrections.json, essais/rapport-testeur-<version>.md.
Usage : python3 essais/ecrire_preuve.py
"""
import json, re, subprocess, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
VERSION = json.loads((RACINE / 'package.json').read_text())['version']


def tests_node():
    fichiers = sorted(str(f.relative_to(RACINE)) for f in (RACINE / 'essais' / 'node').glob('*.test.mjs'))
    r = subprocess.run(['node', '--test', '--test-reporter=tap', *fichiers], cwd=RACINE, capture_output=True, text=True)
    lignes = [l for l in r.stdout.splitlines() if re.match(r'^(ok|not ok) \d+ - ', l)]
    tests = [(l.startswith('ok'), re.sub(r'^(ok|not ok) \d+ - ', '', l)) for l in lignes]
    return tests, r.returncode


def cellule(texte):
    return str(texte).replace('|', '/').replace('\n', ' ').strip()


def main():
    rapport = json.loads((RACINE / 'essais' / f'rapport-{VERSION}.json').read_text())
    journal = json.loads((RACINE / 'essais' / 'journal-corrections.json').read_text())
    banc = (RACINE / 'essais' / 'resultats.md').read_text()
    tableau_banc = '\n'.join(l for l in banc.splitlines() if l.startswith('|'))
    tests, code = tests_node()
    chemin_ligne = RACINE / 'essais' / f'rapport-{VERSION}-en-ligne.json'
    en_ligne = json.loads(chemin_ligne.read_text()) if chemin_ligne.exists() else None
    chemin_publication = RACINE / 'essais' / 'publication.json'
    publication = json.loads(chemin_publication.read_text()) if chemin_publication.exists() else None
    contres = [json.loads(c.read_text()) for c in sorted((RACINE / 'essais').glob('contre-essai-*.json'))]
    chromium = subprocess.run([sys.executable, '-c', 'from playwright.sync_api import sync_playwright as s\nwith s() as p:\n b=p.chromium.launch(); print(b.version); b.close()'], capture_output=True, text=True).stdout.strip()
    node = subprocess.run(['node', '-v'], capture_output=True, text=True).stdout.strip()
    ok_node = sum(1 for t in tests if t[0])
    o = []
    o.append(f'# Preuve de test, version {VERSION}')
    o.append('')
    o.append(f'Essais du {rapport["date"]}. Navigateur : Chromium {chromium} piloté par Playwright, au format iPhone (390 × 844, écran tactile). Node {node}.')
    o.append('')
    o.append('## Ce que cette preuve couvre, et ce qu\'elle ne couvre pas')
    o.append('')
    o.append('- **Couvert** : chaque fonction de l\'appli, exécutée pour de vrai dans un navigateur, avec un contrôle chiffré du résultat. La caméra est testée par son vrai chemin (`getUserMedia`), le navigateur présentant une vidéo d\'essai comme caméra.')
    o.append('- **Non couvert** : Safari sur iPhone, la vraie caméra, la vraie optique, de vrais trous. Chromium est le seul navigateur installé dans l\'atelier ; ces points sont dans `docs/essai-terrain.md` et restent à tester au stand.')
    o.append('- Les chiffres de détection viennent d\'une cible **simulée** dont la position exacte des tirs est connue.')
    o.append('')
    o.append('## Synthèse')
    o.append('')
    o.append('| Série d\'essais | Réussis | Total |')
    o.append('| --- | --- | --- |')
    o.append(f'| Fonctions de l\'appli dans le navigateur, copie locale | {rapport["reussis"]} | {rapport["total"]} |')
    if en_ligne:
        o.append(f'| Les mêmes essais, sur la version publiée ({en_ligne["adresse"]}) | {en_ligne["reussis"]} | {en_ligne["total"]} |')
    o.append(f'| Code pur : détecteur, mesures, stockage | {ok_node} | {len(tests)} |')
    o.append(f'| Défauts trouvés puis corrigés et revérifiés (dont {sum(1 for d in journal if d.get("version") == VERSION)} dans cette version) | {len(journal)} | {len(journal)} |')
    nouveaux = [e for e in rapport['essais'] if int(e['id'][1:]) >= 31 or e['id'] == 'F29' or e['id'] == 'F30']
    o.append(f'| dont essais ajoutés pour vérifier une correction | {sum(1 for e in nouveaux if e["statut"] == "réussi")} | {len(nouveaux)} |')
    o.append('')
    o.append('## Matrice des fonctions')
    o.append('')
    o.append('| N° | Fonction | Attendu | Obtenu | Résultat | Preuve |')
    o.append('| --- | --- | --- | --- | --- | --- |')
    for e in rapport['essais']:
        preuve = f'`{e["preuve"]}`' if e['preuve'] else 'valeurs lues'
        o.append(f'| {e["id"]} | {cellule(e["fonction"])} | {cellule(e["attendu"])} | {cellule(e["obtenu"])} | {e["statut"]} | {preuve} |')
    if rapport.get('film'):
        o.append('')
        o.append(f'Film d\'une série complète, de l\'accueil à la fiche de résultat : `{rapport["film"]}`.')
    if en_ligne:
        o.append('')
        o.append('## Version publiée')
        o.append('')
        if publication:
            o.append(f'{publication["reglage"]}. Sur GitHub, l\'exécution n° {publication["execution"]} du flux « Tests et publication » (envoi {publication["commit"]}, version {publication["version"]}) a réussi ses deux étapes : tests, puis publication, terminée le {publication["publie_le"]}.')
            o.append('')
            if publication.get('historique'):
                o.append('Publications précédentes :')
                o.append('')
                for h in publication['historique']:
                    o.append(f'- {h}')
                o.append('')
        o.append(f'Les {en_ligne["total"]} essais du navigateur ont ensuite été relancés contre l\'adresse réelle, {en_ligne["adresse"]}, le {en_ligne["date"]} : {en_ligne["reussis"]} réussis sur {en_ligne["total"]}. Résultat brut : `essais/rapport-{VERSION}-en-ligne.json`. Captures : `essais/captures/en-ligne-{VERSION}/`.')
        o.append('')
        echecs = [e for e in en_ligne['essais'] if e['statut'] != 'réussi']
        if echecs:
            o.append('| N° | Fonction | Obtenu sur la version publiée | Résultat |')
            o.append('| --- | --- | --- | --- |')
            for e in echecs:
                o.append(f'| {e["id"]} | {cellule(e["fonction"])} | {cellule(e["obtenu"])} | {e["statut"]} |')
            o.append('')
        o.append('Ce que seule la version publiée pouvait montrer :')
        o.append('')
        o.append('| N° | Fonction | Obtenu à l\'adresse réelle | Résultat |')
        o.append('| --- | --- | --- | --- |')
        for e in en_ligne['essais']:
            if e['id'] in ('F01', 'F24', 'F27', 'F28', 'F52', 'F55'):
                o.append(f'| {e["id"]} | {cellule(e["fonction"])} | {cellule(e["obtenu"])} | {e["statut"]} |')
        o.append('')
        o.append('Pour F52, la page-cadre qui bloque la caméra est un outil d\'essai, absent du site publié : l\'essai la fournit lui-même à la même adresse ; l\'appli affichée dans le cadre est bien celle en ligne.')
        if publication and publication.get('second_navigateur'):
            o.append('')
            o.append(publication['second_navigateur'] + '.')
        o.append('')
        o.append('Limite : ces essais tournent dans Chromium, avec une vidéo d\'essai à la place de la caméra. Ils ne disent rien de Safari sur iPhone.')
    o.append('')
    o.append('## Tests du code pur')
    o.append('')
    o.append('| Test | Résultat |')
    o.append('| --- | --- |')
    for ok, nom in tests:
        o.append(f'| {cellule(nom)} | {"réussi" if ok else "échoué"} |')
    o.append('')
    o.append('## Banc d\'essai du détecteur')
    o.append('')
    o.append('Cible simulée, cinq tirages aléatoires par scénario, vérité terrain connue.')
    o.append('')
    o.append(tableau_banc)
    o.append('')
    o.append('## Défauts trouvés et corrigés')
    o.append('')
    o.append('La colonne « Testeur » renvoie au numéro du défaut dans le rapport du testeur indépendant.')
    o.append('')
    o.append('| N° | Version | Testeur | Défaut | Cause | Trouvé par | Correction | Revérifié par |')
    o.append('| --- | --- | --- | --- | --- | --- | --- | --- |')
    for d in journal:
        o.append(f'| {d["id"]} | {d.get("version", "")} | {d.get("testeur", "") or "—"} | {cellule(d["defaut"])} | {cellule(d["cause"])} | {cellule(d["trouve_par"])} | {cellule(d["correction"])} | {cellule(d["reverifie_par"])} |')
    o.append('')
    o.append('## Testeur indépendant')
    o.append('')
    o.append('Un agent qui n\'a pas écrit le code a cherché à casser la version 0.1.0 avec ses propres essais : 0 défaut bloquant, 9 gênants, 16 mineurs. Son rapport complet : `essais/rapport-testeur-0.1.0.md`.')
    o.append('')
    traites = {d['testeur']: d['id'] for d in journal if d.get('testeur')}
    o.append('| Défaut du testeur | Suite donnée |')
    o.append('| --- | --- |')
    for n in range(1, 26):
        ids = [d['id'] for d in journal if d.get('testeur') == str(n)]
        o.append(f'| {n} | corrigé : {", ".join(ids)} |' if ids else f'| {n} | NON TRAITÉ |')
    for n, texte in ((1, 'cause du défaut 1 : confirmée, corrigée par D08'), (2, 'cause du défaut 2 : c\'était le bord du trou sur le trait, pas la secousse ; corrigé par D09'),
                     (3, 'confirmé, corrigé par D34'), (4, 'geste désactivé par D14 ; à vérifier sur le téléphone (T12)'),
                     (5, 'couvert par D23 : la nouvelle série reprend une référence'), (6, 'confirmé, corrigé par D35'), (7, 'confirmé, corrigé par D36')):
        o.append(f'| soupçon {n} | {texte} |')
    o.append('')
    o.append('Essais que le testeur n\'avait pas pu lancer, et ce qui les couvre maintenant :')
    o.append('')
    o.append('| Essai du testeur | Couvert par |')
    o.append('| --- | --- |')
    for a, b in (('B7, lisibilité de la fiche à 30 tirs', 'F33 (capture `essais/captures/F33_trente_tirs_fiche.png`)'),
                 ('C14, marquage des impacts ajoutés à la main', 'F56'), ('C23, justesse dans une zone réduite et déplacée', 'F57'),
                 ('C24, page en arrière-plan', 'non lancé : impossible sans téléphone'), ('E5, formulaire d\'échelle sur petit écran et en paysage', 'F58'),
                 ('F6, lecteur d\'écran réel', 'non lancé : pas d\'outil'), ('G9, refus de la caméra', 'F22 et F52'),
                 ('G10, zoom et choix de caméra', 'non lancé : la caméra d\'essai n\'en propose pas'), ('H5, mise à jour du cache', 'F55'), ('I7, stockage qui se remplit', 'F51')):
        o.append(f'| {a} | {b} |')
    if (RACINE / 'essais' / 'rapport-testeur-0.2.0.md').exists():
        o.append('')
        o.append('### Contre-essai indépendant de la version 0.2.0')
        o.append('')
        o.append('Le 24 décembre 2026, un second testeur indépendant a rejoué les scripts du premier sur la version 0.2.0, puis ses propres essais. Son rapport signé : `essais/rapport-testeur-0.2.0.md`. Il n\'a ni lu ni lancé la suite de l\'auteur.')
        o.append('')
        o.append('| Verdict du testeur | Défauts (25) | Soupçons (7) |')
        o.append('| --- | --- | --- |')
        o.append('| corrigé | 21 | 4 |')
        o.append('| partiellement corrigé | 4 | 1 |')
        o.append('| non corrigé | 0 | 0 |')
        o.append('| non revérifié | 0 | 2 |')
        o.append('')
        o.append('Suite donnée dans la version 0.2.1 :')
        o.append('')
        o.append('| Constat du contre-essai | Suite |')
        o.append('| --- | --- |')
        for constat, suite in (
            ('Défaut 1, partiel : à 0,15 s d\'écart, deux trous dont les bords sont à 2,5 mm comptent pour un seul', 'non corrigé ; la limite connue est réécrite pour dire exactement cela'),
            ('Défaut 9, partiel : en 320 × 568, outils d\'échelle et de centre sous le bouton principal au cadrage', 'corrigé : D50'),
            ('Défaut 22, partiel : zone non déplaçable au clavier', 'corrigé : D48'),
            ('Défaut 25, partiel : numéros qui se recouvrent sur un groupement serré', 'corrigé : D49'),
            ('N1, gênant : série à reprendre écrasée par la suivante', 'corrigé : D44'),
            ('N2, mineur : deux pertes de focus au clavier', 'corrigé : D45'),
            ('N3, mineur : distance décimale écrite avec un point', 'corrigé : D46'),
            ('N4, mineur : deux confirmations au libellé identique', 'corrigé : D47'),
            ('Soupçons S2 et S5, non revérifiés', 'restent ouverts : S5 demande une vraie caméra'),
        ):
            o.append(f'| {constat} | {suite} |')
        o.append('')
        for contre in contres:
            o.append(f'### Contre-essai indépendant de la version {contre["version"]} publiée')
            o.append('')
            o.append(contre['resume'])
            o.append('')
            o.append('| Correction | Verdict du testeur | Constat |')
            o.append('| --- | --- | --- |')
            for v in contre['verdicts']:
                o.append(f'| {v["id"]} | {v["verdict"]} | {cellule(v["constat"])} |')
            if contre.get('nouveaux'):
                o.append('')
                o.append('Défauts nouveaux relevés par ce contre-essai :')
                o.append('')
                o.append('| Gravité | Défaut | Suite donnée |')
                o.append('| --- | --- | --- |')
                for n in contre['nouveaux']:
                    o.append(f'| {n["gravite"]} | {cellule(n["defaut"])} | {cellule(n["suite"])} |')
            if contre.get('non_verifie'):
                o.append('')
                o.append('Non vérifié par le testeur : ' + contre['non_verifie'])
            o.append('')
        recentes = [d['id'] for d in journal if d.get('version') == VERSION]
        if recentes and not any(c['version'] == VERSION for c in contres):
            o.append(f'Les corrections {recentes[0]} à {recentes[-1]} de la version {VERSION} sont postérieures au dernier contre-essai : elles sont vérifiées par la suite de l\'auteur et par un contrôle négatif (les essais concernés échouent sur la version précédente), pas encore par un testeur indépendant.')
    o.append('')
    o.append('## Limites connues, non corrigées')
    o.append('')
    for l in ['Trou peu contrasté dans le visuel noir : peut ne pas être compté (banc : scénario « trous peu contrastés »).',
              'Second tir dans le même trou, ou à moins de 1 mm du premier : invisible ou mal placé.',
              'Deux trous dont les bords sont à moins de 3 mm, tirés à moins de 0,4 s d\'écart : peuvent être comptés comme un seul (banc : « Trois tirs par seconde » ; contre-essai : 9 tirs sur 10 à 0,15 s).',
              'Groupement serré : les cercles se recouvrent sur l\'image ; les numéros, eux, sont écartés.',
              'Écran de 320 × 568 px, au cadrage : la réglette « Taille de la zone » est en partie sous le bouton principal, il faut faire défiler pour l\'atteindre.']:
        o.append(f'- {l}')
    o.append('')
    o.append('## Aperçu enregistré dans Claude')
    o.append('')
    o.append('L\'appli est aussi enregistrée comme aperçu privé dans Claude, pour l\'essayer sur la cible simulée. Contrôle dans le visualiseur d\'essai, en fenêtre large puis au format téléphone (390 × 657 px) : la page démarre, la note « Aperçu : ici, le navigateur bloque la caméra » s\'affiche, une série sur cible simulée compte ses tirs, la fiche s\'ouvre et la série s\'enregistre. Captures : `essais/captures/apercu-heberge.png` et `essais/captures/apercu-heberge-telephone.png`. Deux refus attendus dans la console, sans effet : le mode hors ligne et le maintien de l\'écran allumé. Non vérifié : cet aperçu dans l\'appli Claude du téléphone.')
    o.append('')
    o.append('## Non testé ici')
    o.append('')
    for l in ['Safari sur iPhone et appli installée sur l\'écran d\'accueil : seul Chromium est disponible dans l\'atelier.',
              'Vraie caméra, vraie optique, vrais trous, lumière du stand.',
              'Zoom et choix de la caméra : la caméra d\'essai de Chromium n\'en propose pas.',
              'Geste « tirer vers le bas pour rafraîchir », fermeture puis réouverture de l\'appli, mise en arrière-plan, verrouillage de l\'écran.',
              'Lecteur d\'écran réel et texte agrandi.',
              'Maintien de l\'écran allumé pendant la série.',
              'Rotation du téléphone en cours de série.',
              ]:
        o.append(f'- {l}')
    if not en_ligne:
        o.append('- Version publiée : pas encore essayée à son adresse réelle.')
    o.append('')
    sortie = RACINE / 'docs' / f'preuve-de-test-{VERSION}.md'
    sortie.write_text('\n'.join(o))
    print(f'{sortie.relative_to(RACINE)} écrit : navigateur {rapport["reussis"]}/{rapport["total"]}, code pur {ok_node}/{len(tests)}, {len(journal)} défauts corrigés')
    sys.exit(0 if code == 0 and rapport['reussis'] == rapport['total'] else 1)


if __name__ == '__main__':
    main()
