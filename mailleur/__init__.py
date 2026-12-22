# -*- coding: utf-8 -*-
"""
SimulHub — paquet mailleur/ — version 1.0 (2026-12-19 : chantier mailleur, lot M1)

Géométrie CAO (STEP, IGES, BREP) et, aux lots suivants, maillage par Gmsh.

    hub_geometrie.py  données d'une géométrie lue (sans Gmsh, sans VTK, sans Qt)
    hub_lanceur.py    lance l'ouvrier dans un PROCESSUS SÉPARÉ, cache des résultats
    ouvrier_gmsh.py   seul module qui importe gmsh ; lancé en processus séparé

Gmsh (GPL-2+ / AGPL-3+ pour la 5.0) n'est jamais importé par SimulHub
lui-même : un plantage de Gmsh ne ferme pas l'interface, et le cœur ne
dépend pas de Gmsh (étude /mnt/project-files/mailleur/etude_mailleur.md,
section 4).
"""

__version__ = "1.0"
