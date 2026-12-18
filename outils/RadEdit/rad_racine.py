"""
================================================================================
RadEdit — rad_racine.py — CONTEXTE POUR REPRISE DU CODE
================================================================================

VERSION : 0.1 (2026-12-18, chantier R)

RÔLE DE CE MODULE
-----------------
Rendre le paquet commun `radcoeur/` importable quand RadEdit est lancé comme
un script (`python outils\\RadEdit\\rad_gui.py`). Python ne met alors dans
sys.path que le dossier du script (outils/RadEdit) ; le paquet, lui, est à la
racine de SimulHub, deux niveaux plus haut.

Avec le Python embeddable de SimulHub, la ligne `..` de son ._pth met déjà la
racine dans sys.path : ce module ne fait alors rien. Il sert pour un Python
ordinaire (WinPython, venv de test sous Linux).

À importer EN PREMIER par chaque point d'entrée (rad_gui, rad_web,
rad_rapport) et par conftest.py, avant tout `from radcoeur ...`.

INVARIANTS
----------
  Q1  N'AJOUTE RIEN SI radcoeur EST DÉJÀ TROUVABLE. Dans l'image Docker de
      RadEdit web, radcoeur/ est copié à côté de rad_web.py ; la racine
      calculée ici n'aurait pas de sens.
  Q2  AJOUTE LA RACINE EN FIN DE sys.path, jamais au début : un module du
      dossier de RadEdit garde la priorité sur un homonyme de la racine.

================================================================================
"""

import importlib.util
import sys
from pathlib import Path

__version__ = "0.1"

#: Racine de SimulHub : outils/RadEdit/rad_racine.py -> deux niveaux plus haut.
RACINE_SIMULHUB = Path(__file__).resolve().parent.parent.parent


def rendre_radcoeur_trouvable() -> bool:
    """Ajoute la racine de SimulHub à sys.path si radcoeur est introuvable (Q1, Q2).

    Retourne True si sys.path a été modifié.
    """
    if importlib.util.find_spec("radcoeur") is not None:
        return False
    racine = str(RACINE_SIMULHUB)
    if racine not in sys.path:
        sys.path.append(racine)
    return True


rendre_radcoeur_trouvable()
