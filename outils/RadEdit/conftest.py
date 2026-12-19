"""
RadEdit — conftest.py — version 0.2 (2026-12-19)

Les tests de RadEdit importent le paquet commun `radcoeur/`, à la racine de
SimulHub. rad_racine le rend trouvable avant la collecte des tests (Q1, Q2).

0.2 : les éditeurs de bibliothèques vivent désormais dans bureau/ et sont
écrits en français (G21 de rad_gui). Les tests de RadEdit les vérifient EN
ANGLAIS, catalogue de SimulHub installé : c'est ce que voit un utilisateur
anglophone de RadEdit Legacy, et cela vérifie au passage que le catalogue
rend les textes d'origine de RadEdit.
"""

from pathlib import Path

import pytest

import rad_racine  # noqa: F401  (effet voulu : sys.path complété)
from coeur import hub_langue

RACINE = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def langue_anglaise():
    """Installe le catalogue anglais de SimulHub le temps d'un test, puis le français."""
    hub_langue.installer(hub_langue.charger(RACINE / "langues", "simulhub", "en"))
    yield
    hub_langue.installer(hub_langue.Catalogue())
