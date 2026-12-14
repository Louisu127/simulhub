# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — bureau/__init__.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-14)
================================================================================

Paquet de l'application de BUREAU (PySide6) : fenêtre principale (hub_gui),
pages et dialogues (hub_gui_etude, hub_gui_reglages, hub_gui_courbes,
hub_notes), carte du pipeline (hub_carte), thème et icônes (hub_theme,
hub_icones), mode réduit (hub_moniteur).

Règle du paquet : bureau/ importe coeur/, jamais serveur/.

Ce fichier n'exécute rien : importer le paquet ne charge aucun module. Chaque
module s'importe explicitement, par exemple « from bureau import hub_gui ».
Les modules ne s'importent qu'avec la RACINE de SimulHub dans le chemin de
Python : c'est le cas quand on lance « python -m … » depuis la racine (voir
Lancer_SimulHub.bat), un script de la racine (lancer_courbes.py), ou pytest
(pytest.ini : pythonpath = .).
================================================================================
"""

__version__ = "1.0"
