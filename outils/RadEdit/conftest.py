"""
RadEdit — conftest.py — version 0.1 (2026-12-18, chantier R)

Les tests de RadEdit importent le paquet commun `radcoeur/`, à la racine de
SimulHub. rad_racine le rend trouvable avant la collecte des tests (Q1, Q2).
"""

import rad_racine  # noqa: F401  (effet voulu : sys.path complété)
