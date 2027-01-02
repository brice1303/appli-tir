# Outils du SECOND PASSAGE du contre-essai 1.0.0-beta.4. Reprend outils.py tel quel ; les fichiers écrits portent le préfixe « p2_ ».
import outils
from outils import *


def sauver(nom):
    outils.sauver('p2_' + nom)


_cap = S.cap
def cap(self, nom, pleine=False): return _cap(self, 'p2_' + nom, pleine)
S.cap = cap


def supprimer_fiche(s, selecteur):
    """Ouvre la fiche désignée, touche « Supprimer… », puis « Confirmer la suppression ». Rend le texte du bouton après le premier toucher."""
    p = s.page
    p.tap(selecteur); p.wait_for_selector('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); p.wait_for_timeout(120)
    milieu = p.inner_text('.feuille [data-action="supprimer"]'); p.tap('.feuille [data-action="supprimer"]'); s.feuille_fermee()
    return milieu
