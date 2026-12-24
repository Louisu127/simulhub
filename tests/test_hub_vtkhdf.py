# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_vtkhdf.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-24 : temps réel des pas) ; 1.2 (2026-12-22 : délai sur les sous-processus, suite sous Windows) ; 1.1 (2026-12-22 : titres accentués, échecs jamais annoncés comme réussis)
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

Constaté par Louis (2026-12-22) : conversion très rapide, fichier illisible,
phase déclarée réussie. Un titre accentué suffisait : le convertisseur
s'arrêtait à la première animation et sortait quand même avec le code 0.
================================================================================
"""

from __future__ import annotations

import importlib.util
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

__version__ = "1.3"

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
    assert subprocess.run(commande, timeout=120).returncode == 0


def test_conversion_d_une_animation_reelle(tmp_path):
    """Bout en bout : le jeu d'essai de Kitware (cube_TYPE7A001) devient un
    .vtkhdf, par la commande que l'enveloppe construit."""
    h5py = pytest.importorskip("h5py")
    anim = tmp_path / "cube_TYPE7A001"
    shutil.copy(DONNEES / "cube_TYPE7A001", anim)
    sortie = tmp_path / "cube.vtkhdf"
    commande = _isole(_enveloppe().commande_python(module_principal=True))
    resultat = subprocess.run([*commande, "-q", str(anim), str(sortie)],
                              capture_output=True, text=True, timeout=300)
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


# --- 1.1 : titres accentués, échecs visibles -----------------------------------

ANIMATIONS = ("cube_TYPE7A001", "cube_TYPE7A684")


def _serie(dossier: Path, titre: bytes = b"1:cup") -> Path:
    """Copie les deux animations de Kitware, avec un autre titre de pièce.

    Le titre garde sa longueur : les champs de l'animation sont de taille fixe.
    """
    assert len(titre) == len(b"1:cup")
    dossier.mkdir()
    for nom in ANIMATIONS:
        brut = (DONNEES / nom).read_bytes()
        assert b"1:cup" in brut
        (dossier / nom).write_bytes(brut.replace(b"1:cup", titre))
    return dossier


def _convertir(anims: Path, sortie: Path) -> subprocess.CompletedProcess:
    """Lance l'enveloppe entière, comme le fait AnimToVTKHDF.bat."""
    return subprocess.run(
        [sys.executable, str(DOSSIER / "AnimToVTKHDF.py"),
         str(anims), str(sortie.parent), sortie.name],
        capture_output=True, encoding="utf-8", errors="replace")


def test_titre_accentue_converti(tmp_path):
    """Un titre en latin-1 (« cùp ») passe ; le bloc garde un nom ASCII lisible."""
    h5py = pytest.importorskip("h5py")
    sortie = tmp_path / "cube.vtkhdf"
    resultat = _convertir(_serie(tmp_path / "anim", "1:cùp".encode("latin-1")), sortie)
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr
    with h5py.File(sortie) as fichier:
        assert "cup_1" in fichier["VTKHDF/Assembly"]
        assert len(fichier["VTKHDF/cup_1/NumberOfPoints"]) == len(ANIMATIONS)
    assert not list(tmp_path.glob("*.partiel"))


def test_titre_accentue_lu_par_vtk(tmp_path):
    """Le fichier obtenu s'ouvre avec le lecteur de la Vue 3D et de ParaView."""
    pytest.importorskip("h5py")
    lecteurs = pytest.importorskip("vtkmodules.vtkIOHDF")
    sortie = tmp_path / "cube.vtkhdf"
    _convertir(_serie(tmp_path / "anim", "1:cùp".encode("latin-1")), sortie)
    lecteur = lecteurs.vtkHDFReader()
    assert lecteur.CanReadFile(str(sortie))
    lecteur.SetFileName(str(sortie))
    lecteur.Update()
    assert lecteur.GetNumberOfSteps() == len(ANIMATIONS)
    assert lecteur.GetOutputDataObject(0).GetNumberOfCells() > 0


def test_animation_tronquee_signalee(tmp_path):
    """Cas limite : dernière animation coupée (calcul arrêté). Code 30, fichier
    fautif nommé, et le .vtkhdf de la conversion précédente reste intact."""
    pytest.importorskip("h5py")
    anims = _serie(tmp_path / "anim")
    derniere = anims / ANIMATIONS[-1]
    derniere.write_bytes(derniere.read_bytes()[:5000])
    sortie = tmp_path / "cube.vtkhdf"
    sortie.write_bytes(b"conversion precedente")
    resultat = _convertir(anims, sortie)
    assert resultat.returncode == 30
    assert f"{ANIMATIONS[-1]}: " in resultat.stdout
    assert "completed successfully" not in resultat.stdout
    assert sortie.read_bytes() == b"conversion precedente"
    assert not list(tmp_path.glob("*.partiel"))


def test_controle_refuse_un_fichier_incomplet(tmp_path):
    """Le contrôle ne se fie pas au code de retour du convertisseur."""
    h5py = pytest.importorskip("h5py")
    controler = _enveloppe().controler_sortie
    fichier = tmp_path / "essai.partiel"
    with h5py.File(fichier, "w"):
        pass
    assert "empty" in controler(fichier, 2)
    with h5py.File(fichier, "w") as h5:
        h5.create_group("VTKHDF/cup_1")
    assert "last time step" in controler(fichier, 2)
    fichier.write_bytes(b"pas du HDF5")
    assert "unreadable" in controler(fichier, 2)
    sortie = tmp_path / "cube.vtkhdf"
    _convertir(_serie(tmp_path / "anim"), sortie)
    assert controler(sortie, 2) == ""
    assert "instead of 3" in controler(sortie, 3)


def test_piece_sans_element_ecartee(tmp_path, monkeypatch):
    """Cas limite : une pièce vide est écartée au lieu de rendre tout le
    fichier illisible (VTK exige une connectivité pour chaque bloc)."""
    h5py = pytest.importorskip("h5py")
    monkeypatch.syspath_prepend(str(DOSSIER / "openradioss-to-vtkhdf" / "src"))
    from animreader import AnimReader
    from vtkhdfwriter import HDFWriter

    sortie = tmp_path / "vide.vtkhdf"
    ecrivain = HDFWriter(str(sortie), len(ANIMATIONS))
    for nom in ANIMATIONS:
        donnees = AnimReader(str(DONNEES / nom)).read()
        hexas = donnees.hexas
        donnees.hexahedra_params.numberOfhexaParts += 1
        hexas.hexaPartNames = [*hexas.hexaPartNames, "99:vide"]
        # Même dernier indice que la pièce précédente : aucun élément.
        hexas.hexaPartLastIndices = [*hexas.hexaPartLastIndices,
                                     hexas.hexaPartLastIndices[-1]]
        ecrivain.write(donnees)
    ecrivain.close()
    assert _enveloppe().controler_sortie(sortie, len(ANIMATIONS)) == ""
    with h5py.File(sortie) as fichier:
        assert "vide_99" not in fichier["VTKHDF"]
        assert "cup_1" in fichier["VTKHDF"]


# --- 1.3 : temps réel des pas ---------------------------------------------------

def _serie_datee(dossier: Path, temps: list[float]) -> Path:
    """Une animation par temps : copies de cube_TYPE7A001, temps réécrit.

    Le temps est le flottant 32 bits gros-boutiste qui suit l'en-tête (4 octets).
    """
    brut = (DONNEES / ANIMATIONS[0]).read_bytes()
    dossier.mkdir()
    for rang, valeur in enumerate(temps, start=1):
        (dossier / f"cubeA{rang:03d}").write_bytes(
            brut[:4] + struct.pack(">f", valeur) + brut[8:])
    return dossier


def _temps_ecrits(sortie: Path) -> list[float]:
    """Temps des pas, après contrôle qu'ils sont les mêmes dans chaque pièce."""
    h5py = pytest.importorskip("h5py")
    with h5py.File(sortie) as fichier:
        series = [list(groupe["Steps/Values"][:]) for groupe in fichier["VTKHDF"].values()
                  if "Steps" in groupe]
    assert series and all(serie == series[0] for serie in series)
    return series[0]


def test_temps_des_animations_ecrit(tmp_path):
    """Constaté par Louis (24/12) : « t = 54 » au lieu de 0,00054 s. Le fichier
    porte le temps du solveur, et non le numéro du pas."""
    pytest.importorskip("h5py")
    sortie = tmp_path / "cube.vtkhdf"
    resultat = _convertir(_serie_datee(tmp_path / "anim", [0.0, 1e-5, 5.4e-4]), sortie)
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr
    assert _temps_ecrits(sortie) == pytest.approx([0.0, 1e-5, 5.4e-4], rel=1e-6)


def test_temps_egaux_restent_distincts(tmp_path):
    """Cas limite : deux animations au même instant. Le lecteur VTK retrouve un
    pas par son temps : les trois pas doivent rester accessibles."""
    pytest.importorskip("h5py")
    lecteurs = pytest.importorskip("vtkmodules.vtkIOHDF")
    from vtkmodules.vtkCommonExecutionModel import vtkStreamingDemandDrivenPipeline
    sortie = tmp_path / "cube.vtkhdf"
    _convertir(_serie_datee(tmp_path / "anim", [0.0, 1e-3, 1e-3]), sortie)
    temps = _temps_ecrits(sortie)
    assert temps[0] < temps[1] < temps[2] == pytest.approx(1e-3, rel=1e-6)
    lecteur = lecteurs.vtkHDFReader()
    lecteur.SetFileName(str(sortie))
    lecteur.UpdateInformation()
    lus = lecteur.GetOutputInformation(0).Get(vtkStreamingDemandDrivenPipeline.TIME_STEPS())
    assert list(lus) == temps


@pytest.mark.parametrize("temps", [[0.0, 2e-3, 1e-3], [0.0, float("nan"), 1e-3]])
def test_temps_incoherents_numero_du_pas(tmp_path, temps):
    """Cas limite : temps qui recule ou illisible. La conversion aboutit avec les
    numéros de pas, comme avant, et le dit."""
    pytest.importorskip("h5py")
    sortie = tmp_path / "cube.vtkhdf"
    resultat = _convertir(_serie_datee(tmp_path / "anim", temps), sortie)
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr
    assert "not increasing" in resultat.stdout
    assert _temps_ecrits(sortie) == [0.0, 1.0, 2.0]
