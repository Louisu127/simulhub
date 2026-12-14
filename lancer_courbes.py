# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — lancer_courbes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-14)
================================================================================

Ouvre l'assistant de courbes SEUL, hors de la fenêtre SimulHub. C'est la
commande de [outil:assistant_courbes] dans hub_config.ini, qui ne sert que
lorsqu'on lance l'outil hors de SimulHub (dans SimulHub, interne = courbes
l'ouvre dans la page Courbes).

Pourquoi un script à la racine : depuis le rangement en paquets, le module
est bureau/hub_gui_courbes.py et importe « from coeur import … ». Python
place dans son chemin le dossier du script lancé ; ce script étant à la
racine, les paquets coeur/ et bureau/ sont trouvés quel que soit le dossier
courant (un outil est lancé dans le dossier de l'étude).
================================================================================
"""

import sys

from bureau.hub_gui_courbes import principal

__version__ = "1.0"

if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
