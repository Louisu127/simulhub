# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — serveur/appli/__init__.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-14)
================================================================================

Paquet de l'APPLI WEB du serveur (trame) : pages (hub_web, hub_web_courbes),
services sans interface (hub_service, hub_service_courbes), vue 3D
(hub_vue3d).

Règle du paquet : serveur/appli/ importe coeur/, jamais bureau/ (pas de Qt
dans l'image du serveur).

Ce fichier n'exécute rien : importer le paquet ne charge aucun module. Chaque
module s'importe explicitement, par exemple « from serveur.appli import hub_web ».
Les modules ne s'importent qu'avec la RACINE de SimulHub dans le chemin de
Python : c'est le cas quand on lance « python -m … » depuis la racine (voir
Lancer_SimulHub.bat), un script de la racine (lancer_courbes.py), ou pytest
(pytest.ini : pythonpath = .).
================================================================================
"""

__version__ = "1.0"
