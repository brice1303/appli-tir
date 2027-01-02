# TROISIÈME CONTRÔLE. Rejoue tel quel un script du second passage (p2_lot_*.py) sur le code du troisième contrôle, sans rien écraser :
#  - le module « p2_outils » demandé par le script est remplacé par p3_outils : résultats et captures préfixés p3_ ;
#  - tout fichier de données « p2_… » de mon dossier est écrit sous le nom « p3_… », et relu sous ce nom s'il existe (sinon le fichier du second passage sert de référence) ;
#  - les attentes périmées par une retouche voulue de l'équipe sont corrigées ici, à la vue de tous (ATTENTES), jamais dans le script d'origine.
# Usage : python3 p3_rejouer.py p2_lot_a_armes.py [arguments du script]
import builtins, os, runpy, sys
import p3_outils
sys.modules['p2_outils'] = p3_outils
DOSSIER = p3_outils.DOSSIER
ATTENTES = {
    # Constat A03 du second passage : « 1 000 » (avec une espace) est maintenant accepté pour une distance. Il sort donc de la liste des refus ; il est contrôlé à part (p3_a03_distance.py).
    'p2_lot_a_armes.py': [("for d in ['', '0', 'abc', '1001', '-5', '0,5', '1e2', ' ', '1 000']:", "for d in ['', '0', 'abc', '1001', '-5', '0,5', '1e2', ' ']:"),
                          ("'A03 distance refusée (vide, 0, lettres, 1001, négative, 0,5, 1e2, espace, « 1 000 » avec une espace)'", "'A03 distance refusée (vide, 0, lettres, 1001, négative, 0,5, 1e2, espace)'")],
}
_ouvrir = builtins.open
def ouvrir(fichier, mode='r', *a, **k):
    if isinstance(fichier, str) and os.path.dirname(os.path.abspath(fichier)) + '/' == DOSSIER and os.path.basename(fichier).startswith('p2_') and fichier.endswith(('.json', '.txt')):
        p3 = DOSSIER + 'p3_' + os.path.basename(fichier)[3:]
        if any(c in mode for c in 'wax+') or os.path.exists(p3): fichier = p3
    return _ouvrir(fichier, mode, *a, **k)
builtins.open = ouvrir
script = sys.argv[1]; source = _ouvrir(DOSSIER + script).read()
for ancien, nouveau in ATTENTES.get(script, []):
    assert source.count(ancien) == 1, (script, ancien); source = source.replace(ancien, nouveau)
sys.argv = [DOSSIER + script] + sys.argv[2:]
exec(compile(source, DOSSIER + script, 'exec'), {'__name__': '__main__', '__file__': DOSSIER + script})
