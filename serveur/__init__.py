# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — serveur/__init__.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-14)
================================================================================

Dossier de la VERSION SERVEUR. Seul le sous-paquet appli/ contient du Python
de SimulHub ; docker/ contient les images, le Compose et les scripts
d'installation (aucun module Python importable).

Ce fichier n'exécute rien : importer le paquet ne charge aucun module. Chaque
module s'importe explicitement, par exemple « from serveur.appli import hub_web ».
Les modules ne s'importent qu'avec la RACINE de SimulHub dans le chemin de
Python : c'est le cas quand on lance « python -m … » depuis la racine (voir
Lancer_SimulHub.bat), un script de la racine (lancer_courbes.py), ou pytest
(pytest.ini : pythonpath = .).
================================================================================
"""

__version__ = "1.0"
