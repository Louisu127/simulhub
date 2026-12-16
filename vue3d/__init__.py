# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — vue3d/__init__.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-16)
================================================================================

Paquet du CŒUR 3D commun au bureau et au serveur : lecture d'un .vtkhdf et
filtres VTK (hub_vue3d). Le bureau l'affiche dans un widget Qt, le serveur
dans une page trame ; le calcul est le même des deux côtés.

Pourquoi un paquet à part et pas coeur/ : VTK pèse plusieurs centaines de Mo
et fait du rendu OpenGL. coeur/ doit rester utilisable et testable sans VTK
et sans aucun graphisme (étude bureau_vue3d/etude_vue3d_bureau.md, section 4).

Règles du paquet (vérifiées par tests/test_hub_paquets.py) :
  - vue3d/ importe VTK et numpy, jamais Qt, trame, bureau/ ni serveur/ ;
  - coeur/ n'importe jamais vue3d/ ;
  - bureau/ et serveur/appli/ l'importent À LA DEMANDE (import dans la
    fonction qui ouvre la vue), pour que l'application démarre même quand
    VTK n'est pas installé.

Ce fichier n'exécute rien : importer le paquet ne charge pas VTK. Le module
s'importe explicitement : « from vue3d import hub_vue3d ». Comme les autres
paquets, il ne s'importe qu'avec la RACINE de SimulHub dans le chemin de
Python (python -m depuis la racine, ou pytest avec pythonpath = .).
================================================================================
"""

__version__ = "1.0"
