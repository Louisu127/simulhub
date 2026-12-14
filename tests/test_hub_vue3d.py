# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_vue3d.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-14)
================================================================================
Tests du pipeline des vues 3D (P1–P5) sur un vrai fichier du convertisseur
Kitware (jeux_essai/vue3d/Impact.vtkhdf, voir son LISEZMOI). Aucun rendu
n'est fait : seuls les filtres tournent, ce qui marche sans carte graphique.
Ignoré si VTK n'est pas installé (poste de bureau).
================================================================================
"""

from __future__ import annotations

from pathlib import Path

import pytest

vtk = pytest.importorskip("vtkmodules.vtkIOHDF")

from serveur.appli import hub_vue3d as v  # noqa: E402

__version__ = "1.0"

FICHIER = Path(__file__).resolve().parents[1] / "jeux_essai" / "vue3d" / "Impact.vtkhdf"


@pytest.fixture(scope="module")
def vue():
    if not FICHIER.is_file():
        pytest.skip("jeu d'essai absent")
    vue = v.Vue3D()
    vue.ouvrir(FICHIER)
    return vue


def _cellules(vue, nom):
    """Cellules VOLUMIQUES envoyées au filtre de surface (après seuil et
    coupe). La surface elle-même ne convient pas : retirer des éléments
    érodés fait apparaître des faces internes et peut l'agrandir."""
    piece = next(p for p in vue.pieces if p.nom == nom)
    return piece.surface.GetInput().GetNumberOfCells()


def test_ouverture(vue):
    assert vue.nombre_de_pas == 2
    assert vue.noms_pieces() == ["Impactor_2", "Plate_1", "Impactor_2138", "Plate_SPH_5"]


def test_champs_union_des_pieces(vue):
    """P2 : un champ présent dans une seule pièce reste proposé."""
    cles = [c.cle for c in vue.champs()]
    assert "point:Velocity" in cles
    assert "point:SPH_Diameter" in cles                 # pièce SPH seulement
    assert "cellule:Strs Intg Point111  _3D" in cles    # plaque seulement
    assert cles.index("point:Velocity") < cles.index("cellule:Part_ID")


def test_erodes_masques(vue):
    """P3 : la plaque perd ses 50 éléments à 0, les autres pièces rien."""
    vue.eroder = False
    vue.axe_coupe = ""
    vue.mettre_a_jour()
    avant = {n: _cellules(vue, n) for n in vue.noms_pieces()}
    plaque = next(p for p in vue.pieces if p.nom == "Plate_1")
    vue.eroder = True
    vue.mettre_a_jour()
    apres = {n: _cellules(vue, n) for n in vue.noms_pieces()}
    assert avant["Plate_1"] - apres["Plate_1"] == 50
    assert plaque.entree.GetNumberOfCells() == 1875
    for nom in ("Impactor_2", "Impactor_2138", "Plate_SPH_5"):
        assert apres[nom] == avant[nom]


def test_piece_sans_le_champ_reste_visible_en_gris(vue):
    """P4."""
    vue.choisir_champ("point:SPH_Diameter")
    vue.mettre_a_jour()
    plaque = next(p for p in vue.pieces if p.nom == "Plate_1")
    sph = next(p for p in vue.pieces if p.nom == "Plate_SPH_5")
    assert plaque.acteur.GetVisibility() and not plaque.mapper.GetScalarVisibility()
    assert sph.mapper.GetScalarVisibility()


def test_echelle_commune_et_figee(vue):
    """P5."""
    vue.choisir_champ("point:Velocity")
    vue.mettre_a_jour()
    bas, haut = vue.plage
    assert haut > bas >= 0
    vue.plage_figee = (0.0, 10.0)
    vue.mettre_a_jour()
    assert vue.plage == (0.0, 10.0)
    vue.plage_figee = None


def test_coupe_reduit_le_modele(vue):
    vue.axe_coupe = ""
    vue.mettre_a_jour()
    entier = _cellules(vue, "Plate_SPH_5")
    vue.axe_coupe = "x"
    vue.position_coupe = 0.5
    vue.mettre_a_jour()
    assert 0 < _cellules(vue, "Plate_SPH_5") < entier
    vue.axe_coupe = ""


def test_pas_borne(vue):
    vue.choisir_pas(99)
    assert vue.pas == 1
    vue.choisir_pas(-3)
    assert vue.pas == 0


def test_piece_masquee(vue):
    vue.montrer_piece("Impactor_2", False)
    vue.mettre_a_jour()
    assert not next(p for p in vue.pieces if p.nom == "Impactor_2").acteur.GetVisibility()
    vue.montrer_piece("Impactor_2", True)


def test_fichier_absent_ou_illisible(tmp_path):
    vue = v.Vue3D()
    with pytest.raises(v.ErreurVue3D):
        vue.ouvrir(tmp_path / "absent.vtkhdf")
    faux = tmp_path / "faux.vtkhdf"
    faux.write_text("pas du hdf5")
    with pytest.raises(v.ErreurVue3D):
        vue.ouvrir(faux)


def test_retirer_erodes_garde_moins_un():
    """P3 : -1 (pas d'information) est gardé, seul 0 est masqué."""
    from vtkmodules.util import numpy_support
    from vtkmodules.vtkCommonDataModel import VTK_VERTEX, vtkUnstructuredGrid
    from vtkmodules.vtkCommonCore import vtkPoints
    import numpy as np
    grille = vtkUnstructuredGrid()
    points = vtkPoints()
    for i in range(3):
        points.InsertNextPoint(i, 0, 0)
        grille.InsertNextCell(VTK_VERTEX, 1, [i])
    grille.SetPoints(points)
    tableau = numpy_support.numpy_to_vtk(np.array([-1, 0, 1], dtype=np.int8), deep=True)
    tableau.SetName(v.CHAMP_EROSION)
    grille.GetCellData().AddArray(tableau)
    assert v._retirer_erodes(grille, tableau).GetNumberOfCells() == 2


def test_resume_serialisable(vue):
    import json
    json.dumps(vue.resume())
