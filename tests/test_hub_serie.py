# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_serie.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17)
================================================================================
Tests de vue3d/hub_serie.py (S1–S5) : valeur d'un point sur tous les pas,
lue par h5py. Comparée à la lecture VTK (hub_vue3d) sur le vrai fichier du
convertisseur, et vérifiée sur de petits fichiers fabriqués pour les cas que
le jeu d'essai n'a pas (ordre changé d'un pas à l'autre, point disparu).
Ignoré sans h5py.
================================================================================
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

h5py = pytest.importorskip("h5py")

from vue3d import hub_serie as s  # noqa: E402

__version__ = "1.0"

FICHIER = Path(__file__).resolve().parents[1] / "jeux_essai" / "vue3d" / "Impact.vtkhdf"
TENSEUR = "Strs Intg Point111  _3D"


def _fabriquer(chemin: Path, ids_par_pas, valeurs_par_pas, temps=None):
    """Petit VTKHDF d'une pièce « P », champ aux éléments « F » (1 composante)."""
    with h5py.File(chemin, "w") as f:
        g = f.create_group("VTKHDF").create_group("P")
        donnees = g.create_group("CellData")
        donnees["Element_ID"] = np.concatenate(ids_par_pas)
        donnees["F"] = np.concatenate(valeurs_par_pas).astype(float)
        g["NumberOfCells"] = np.array([len(i) for i in ids_par_pas])
        pas = g.create_group("Steps")
        pas["Values"] = np.asarray(temps if temps is not None else range(len(ids_par_pas)), dtype=float)
        decalages = np.concatenate([[0], np.cumsum([len(i) for i in ids_par_pas])[:-1]])
        cellules = pas.create_group("CellDataOffsets")
        cellules["Element_ID"] = decalages
        cellules["F"] = decalages


@pytest.fixture
def fichier():
    if not FICHIER.is_file():
        pytest.skip("jeu d'essai absent")
    return FICHIER


def test_meme_valeur_que_la_lecture_vtk(fichier):
    vtk = pytest.importorskip("vtkmodules.vtkIOHDF")  # noqa: F841
    from vtkmodules.util import numpy_support
    from vue3d import hub_vue3d
    vue = hub_vue3d.Vue3D()
    vue.ouvrir(fichier)
    vue.choisir_champ(f"cellule:{TENSEUR}")
    plaque = next(p for p in vue.pieces if p.nom == "Plate_1")
    numeros = numpy_support.vtk_to_numpy(plaque.entree.GetCellData().GetArray("Element_ID"))
    attendues = numpy_support.vtk_to_numpy(plaque.entree.GetCellData().GetArray(TENSEUR))
    serie = s.lire_serie(fichier, "Plate_1", s.CELLULE, TENSEUR, int(numeros[42]))
    assert serie.valeurs.shape == (2, 6)
    assert np.allclose(serie.valeurs[0], attendues[42])
    assert list(serie.temps) == [0.0, 1.0]


def test_champ_aux_noeuds(fichier):
    with h5py.File(fichier, "r") as f:
        noeud = int(f["VTKHDF/Plate_1/PointData/NODE_ID"][7])
        attendu = f["VTKHDF/Plate_1/PointData/Displacement"][7]
    serie = s.lire_serie(fichier, "Plate_1", s.POINT, "Displacement", noeud)
    assert np.allclose(serie.valeurs[0], attendu)


def test_ordre_change_d_un_pas_a_l_autre(tmp_path):
    """S3 : le rang est recherché quand le numéro relu ne correspond plus."""
    chemin = tmp_path / "ordre.vtkhdf"
    _fabriquer(chemin, [np.array([10, 20, 30]), np.array([30, 10, 20])],
               [np.array([1.0, 2.0, 3.0]), np.array([33.0, 11.0, 22.0])])
    serie = s.lire_serie(chemin, "P", s.CELLULE, "F", 20)
    assert serie.valeurs[:, 0].tolist() == [2.0, 22.0]


def test_point_disparu_donne_nan(tmp_path):
    """S4 : cas limite, un pas sans le point interrompt la courbe."""
    chemin = tmp_path / "disparu.vtkhdf"
    _fabriquer(chemin, [np.array([10, 20]), np.array([10]), np.array([10, 20])],
               [np.array([1.0, 2.0]), np.array([5.0]), np.array([3.0, 4.0])])
    serie = s.lire_serie(chemin, "P", s.CELLULE, "F", 20)
    assert serie.valeurs[0, 0] == 2.0 and np.isnan(serie.valeurs[1, 0]) and serie.valeurs[2, 0] == 4.0


def test_annulation(tmp_path):
    chemin = tmp_path / "a.vtkhdf"
    _fabriquer(chemin, [np.array([1])] * 5, [np.array([float(i)]) for i in range(5)])
    vus = []
    with pytest.raises(s.SerieAnnulee):
        s.lire_serie(chemin, "P", s.CELLULE, "F", 1, lambda pas, total: vus.append(pas) or pas < 2)
    assert vus == [1, 2]


@pytest.mark.parametrize("piece, champ, numero", [
    ("Inconnue", "F", 1), ("P", "Inconnu", 1), ("P", "F", 999)])
def test_introuvables(tmp_path, piece, champ, numero):
    chemin = tmp_path / "b.vtkhdf"
    _fabriquer(chemin, [np.array([1, 2])], [np.array([1.0, 2.0])])
    with pytest.raises(s.ErreurSerie):
        s.lire_serie(chemin, piece, s.CELLULE, champ, numero)


def test_fichier_illisible_et_lieu_inconnu(tmp_path):
    faux = tmp_path / "faux.vtkhdf"
    faux.write_text("pas du HDF5")
    with pytest.raises(s.ErreurSerie):
        s.lire_serie(faux, "P", s.CELLULE, "F", 1)
    with pytest.raises(s.ErreurSerie):
        s.lire_serie(faux, "P", "ailleurs", "F", 1)


def test_lecture_seule(tmp_path):
    """S1 : le fichier n'est pas modifié."""
    chemin = tmp_path / "c.vtkhdf"
    _fabriquer(chemin, [np.array([1])], [np.array([1.0])])
    avant = chemin.read_bytes()
    s.lire_serie(chemin, "P", s.CELLULE, "F", 1)
    assert chemin.read_bytes() == avant


def test_sans_h5py_un_message(monkeypatch, tmp_path):
    """S2 : h5py absent donne ErreurSerie, pas une ImportError."""
    monkeypatch.setitem(sys.modules, "h5py", None)
    with pytest.raises(s.ErreurSerie, match="h5py"):
        s.lire_serie(tmp_path / "x.vtkhdf", "P", s.CELLULE, "F", 1)
