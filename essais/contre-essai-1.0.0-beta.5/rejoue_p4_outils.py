# Outils du QUATRIÈME CONTRÔLE du contre-essai 1.0.0-beta.4. Reprend outils.py tel quel ; les fichiers écrits portent le préfixe « p4_ ».
import outils_b4 as outils
from outils_b4 import *


def sauver(nom):
    outils.sauver('rejoue_p4_' + nom)


_cap = S.cap
def cap(self, nom, pleine=False): return _cap(self, 'rejoue_p4_' + nom, pleine)
S.cap = cap


def supprimer_fiche(s, selecteur):
    """Ouvre la fiche désignée, touche « Supprimer… », puis « Confirmer la suppression ». Rend le texte du bouton après le premier toucher."""
    p = s.page
    p.tap(selecteur); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(120)
    milieu = p.inner_text('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); s.feuille_fermee()
    return milieu
