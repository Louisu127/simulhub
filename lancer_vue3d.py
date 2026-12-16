# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — lancer_vue3d.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-16)
================================================================================
Ouvre la page Vue 3D SEULE, hors de la fenêtre SimulHub, sur les fichiers
.vtkhdf passés en argument. C'est la commande de [outil:vue3d] dans
hub_config.ini, qui ne sert que lorsqu'on lance l'outil hors de SimulHub
(dans SimulHub, interne = vue3d l'ouvre dans la page Vue 3D).

Pourquoi un script à la racine : même raison que lancer_courbes.py. Python
place dans son chemin le dossier du script lancé ; ce script étant à la
racine, les paquets bureau/, coeur/ et vue3d/ sont trouvés quel que soit le
dossier courant (un outil est lancé dans le dossier de l'étude).
================================================================================
"""

import sys

from bureau.hub_gui_vue3d import principal

__version__ = "1.0"

if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
