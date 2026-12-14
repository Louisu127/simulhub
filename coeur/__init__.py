# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — coeur/__init__.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-14)
================================================================================

Paquet du CŒUR COMMUN au bureau et au serveur : configuration et classement
(hub_core), écritures dans les études (hub_actions), état (hub_etat),
lancement des outils (hub_outils), réglages (hub_reglages), courbes
(hub_courbes, hub_courbes_rendu), travaux de fond (hub_travaux), boîte aux
lettres des outils (hub_echange).

Règle du paquet : AUCUN module de coeur/ n'importe Qt ni un module de bureau/
ou de serveur/. Le bureau et le serveur importent le cœur, jamais l'inverse.

Ce fichier n'exécute rien : importer le paquet ne charge aucun module. Chaque
module s'importe explicitement, par exemple « from coeur import hub_core ».
Les modules ne s'importent qu'avec la RACINE de SimulHub dans le chemin de
Python : c'est le cas quand on lance « python -m … » depuis la racine (voir
Lancer_SimulHub.bat), un script de la racine (lancer_courbes.py), ou pytest
(pytest.ini : pythonpath = .).
================================================================================
"""

__version__ = "1.0"
