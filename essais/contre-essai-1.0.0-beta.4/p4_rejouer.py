# QUATRIÈME CONTRÔLE. Rejoue tel quel un script du second passage (p2_*.py) ou du troisième contrôle (p3_*.py) sur le code du quatrième contrôle,
# sans rien écraser :
#  - les modules « p2_outils » et « p3_outils » demandés par le script sont remplacés par p4_outils : résultats et captures préfixés p4_ ;
#  - tout fichier de données « p2_… » ou « p3_… » de mon dossier est écrit sous le nom « p4_… », et relu sous ce nom s'il existe
#    (sinon le fichier d'origine sert de référence).
# Usage : python3 p4_rejouer.py p3_n2_rond_retire.py [arguments du script]
import builtins, os, sys
import p4_outils
sys.modules['p2_outils'] = sys.modules['p3_outils'] = p4_outils
DOSSIER = p4_outils.DOSSIER
_ouvrir = builtins.open
def ouvrir(fichier, mode='r', *a, **k):
    if isinstance(fichier, str) and os.path.dirname(os.path.abspath(fichier)) + '/' == DOSSIER and os.path.basename(fichier).startswith(('p2_', 'p3_')) and fichier.endswith(('.json', '.txt')):
        p4 = DOSSIER + 'p4_' + os.path.basename(fichier)[3:]
        if any(c in mode for c in 'wax+') or os.path.exists(p4): fichier = p4
    return _ouvrir(fichier, mode, *a, **k)
builtins.open = ouvrir
script = sys.argv[1]; source = _ouvrir(DOSSIER + script).read()
sys.argv = [DOSSIER + script] + sys.argv[2:]
exec(compile(source, DOSSIER + script, 'exec'), {'__name__': '__main__', '__file__': DOSSIER + script})
