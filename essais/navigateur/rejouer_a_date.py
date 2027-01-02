#!/usr/bin/env python3
"""Rejoue des essais de test_appli.py avec la date du téléphone figée à un autre jour.

Un essai qui réussit aujourd'hui peut échouer un autre jour sans que l'appli soit en cause (trouvé le 1er janvier 2027 : l'essai
F78 ne savait pas lire une date écrite avec son année). Ce programme ne change pas les essais : il fige l'horloge de chaque page
avant qu'elle s'ouvre. Les minuteries continuent de tourner.

Usage : python3 essais/navigateur/rejouer_a_date.py 2027-06-15T12:00:00Z --seulement F77,F78 [--base URL]
"""
import importlib.util, sys
from pathlib import Path

date = sys.argv[1]
sys.argv = [sys.argv[0]] + sys.argv[2:]
spec = importlib.util.spec_from_file_location('test_appli', Path(__file__).with_name('test_appli.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
depart = m.Session.__init__


def init(self, *a, **k):
    depart(self, *a, **k)
    self.page.clock.set_fixed_time(date)


m.Session.__init__ = init
print(f'Date du téléphone figée : {date}', flush=True)
m.main()
