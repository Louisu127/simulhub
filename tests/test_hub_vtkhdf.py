# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_vtkhdf.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17)
================================================================================

Tests de l'enveloppe outils/VTKHDF/AnimToVTKHDF.py, version 1.1 : le
convertisseur de Kitware est lu dans la copie livrée
(openradioss-to-vtkhdf/src), sans « pip install ».

Constaté par Louis (2026-12-17) : avec le Python embeddable posé par le
setup.exe, config.bat visait l'ancien WinPython (code 11), et animtovtkhdf
n'était installé dans aucun Python neuf (code 20).

Le Python embeddable ignore PYTHONPATH (fichier ._pth) : les commandes sont
lancées ici en mode isolé (-I), qui l'ignore aussi, pour vérifier que le
chemin passe bien par la commande elle-même.
================================================================================
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

__version__ = "1.0"

DOSSIER = Path(__file__).resolve().parent.parent / "outils" / "VTKHDF"
DONNEES = DOSSIER / "openradioss-to-vtkhdf" / "testing" / "data"


def _enveloppe():
    """Importe AnimToVTKHDF.py par son chemin (outils/ n'est pas un paquet)."""
    spec = importlib.util.spec_from_file_location(
        "anim_to_vtkhdf_test", DOSSIER / "AnimToVTKHDF.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _isole(commande: list[str]) -> list[str]:
    """Ajoute -I après l'interpréteur : PYTHONPATH et site utilisateur ignorés."""
    return [commande[0], "-I", *commande[1:]]


def test_import_depuis_la_copie_livree():
    """Le contrôle d'import passe sans pip install ni PYTHONPATH."""
    pytest.importorskip("h5py")
    commande = _isole(_enveloppe().commande_python(module_principal=False))
    assert subprocess.run(commande).returncode == 0


def test_conversion_d_une_animation_reelle(tmp_path):
    """Bout en bout : le jeu d'essai de Kitware (cube_TYPE7A001) devient un
    .vtkhdf, par la commande que l'enveloppe construit."""
    h5py = pytest.importorskip("h5py")
    anim = tmp_path / "cube_TYPE7A001"
    shutil.copy(DONNEES / "cube_TYPE7A001", anim)
    sortie = tmp_path / "cube.vtkhdf"
    commande = _isole(_enveloppe().commande_python(module_principal=True))
    resultat = subprocess.run([*commande, "-q", str(anim), str(sortie)],
                              capture_output=True, text=True)
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr
    with h5py.File(sortie) as fichier:
        assert "VTKHDF" in fichier


def test_sans_copie_livree_retour_a_pip(monkeypatch, tmp_path):
    """Cas limite : dossier livré absent → commande d'avant (module installé
    par pip), pour ne pas casser une installation faite par install.bat."""
    enveloppe = _enveloppe()
    monkeypatch.setattr(enveloppe, "SOURCES_CONVERTISSEUR", tmp_path / "absent")
    assert enveloppe.commande_python(True) == [sys.executable, "-m", "animtovtkhdf"]
    assert enveloppe.commande_python(False) == [sys.executable, "-c", "import animtovtkhdf"]


def test_config_bat_ne_vise_plus_un_winpython_precis():
    """config.bat passe par _trouver_python.bat, en CRLF comme tout .bat."""
    brut = (DOSSIER / "config.bat").read_bytes()
    # Aucune ligne « set » ne fige un dossier WinPython (les REM en parlent).
    assert not any(l.startswith(b"set") and b"WPy64" in l for l in brut.splitlines())
    assert b"_trouver_python.bat" in brut
    assert brut.count(b"\n") == brut.count(b"\r\n")
