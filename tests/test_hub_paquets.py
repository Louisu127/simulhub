# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — tests/test_hub_paquets.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-16 : paquet commun vue3d/) ; 1.0 (2026-12-14)
================================================================================

Vérifie les règles du rangement en paquets (dépôt réorganisé le 2026-12-14) :
  - coeur/ n'importe ni Qt, ni bureau/, ni serveur/ (cœur commun) ;
  - serveur/appli/ n'importe jamais bureau/ (pas de Qt dans l'image serveur) ;
  - (1.1) vue3d/ n'importe ni Qt, ni trame, ni bureau/, ni serveur/, et coeur/
    n'importe jamais vue3d/ (le cœur reste sans VTK) ;
  - plus aucun « import hub_x » à plat dans les paquets et les tests : un
    oubli marcherait par hasard sur un poste et casserait ailleurs ;
  - les lanceurs (lancer_courbes.py, Lancer_SimulHub.bat, demarrer.sh)
    désignent des modules qui existent.
L'analyse est TEXTUELLE (module ast) : aucun module n'est importé, donc le
test ne dépend ni de PySide6 ni de trame.
================================================================================
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

__version__ = "1.1"

RACINE = Path(__file__).resolve().parents[1]
PAQUETS = {"coeur": RACINE / "coeur", "bureau": RACINE / "bureau",
           "serveur.appli": RACINE / "serveur" / "appli", "vue3d": RACINE / "vue3d"}


def _imports(fichier: Path) -> set[str]:
    """Noms de modules importés par un fichier (premier niveau compris)."""
    arbre = ast.parse(fichier.read_text(encoding="utf-8"))
    noms: set[str] = set()
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Import):
            noms.update(a.name for a in noeud.names)
        elif isinstance(noeud, ast.ImportFrom) and noeud.module and noeud.level == 0:
            noms.add(noeud.module)
            noms.update(f"{noeud.module}.{a.name}" for a in noeud.names)
    return noms


def _modules(paquet: str) -> list[Path]:
    return sorted(PAQUETS[paquet].glob("*.py"))


@pytest.mark.parametrize("fichier", _modules("coeur"), ids=lambda p: p.name)
def test_le_coeur_n_importe_ni_qt_ni_bureau_ni_serveur(fichier):
    interdits = ("PySide6", "PyQt5", "PyQt6", "bureau", "serveur", "vue3d", "vtk", "vtkmodules")
    fautifs = {n for n in _imports(fichier) if n.split(".")[0] in interdits}
    assert not fautifs, f"{fichier.name} importe {sorted(fautifs)}"


@pytest.mark.parametrize("fichier", _modules("serveur.appli"), ids=lambda p: p.name)
def test_le_serveur_n_importe_pas_le_bureau(fichier):
    interdits = ("PySide6", "PyQt5", "PyQt6", "bureau")
    fautifs = {n for n in _imports(fichier) if n.split(".")[0] in interdits}
    assert not fautifs, f"{fichier.name} importe {sorted(fautifs)}"


@pytest.mark.parametrize("fichier", _modules("vue3d"), ids=lambda p: p.name)
def test_vue3d_n_importe_que_vtk(fichier):
    """P6 de hub_vue3d : commun aux deux interfaces, donc lié à aucune."""
    interdits = ("PySide6", "PyQt5", "PyQt6", "trame", "bureau", "serveur", "coeur")
    fautifs = {n for n in _imports(fichier) if n.split(".")[0] in interdits}
    assert not fautifs, f"{fichier.name} importe {sorted(fautifs)}"


def test_vue3d_copiee_dans_l_image_serveur():
    """Sans cette ligne, la page Vue 3D du serveur casserait à l'ouverture."""
    docker = (RACINE / "serveur" / "docker" / "simulhub" / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY vue3d ./vue3d" in docker


def test_le_bureau_n_importe_pas_le_serveur():
    for fichier in _modules("bureau"):
        assert not {n for n in _imports(fichier) if n.split(".")[0] == "serveur"}, fichier.name


def test_plus_aucun_import_a_plat():
    """Un « import hub_core » à plat ne doit plus exister nulle part."""
    fichiers = [f for p in PAQUETS.values() for f in p.glob("*.py")]
    fichiers += sorted((RACINE / "tests").glob("*.py")) + sorted(RACINE.glob("*.py"))
    for fichier in fichiers:
        a_plat = {n for n in _imports(fichier) if n.startswith("hub_")}
        assert not a_plat, f"{fichier.relative_to(RACINE)} importe à plat {sorted(a_plat)}"


def test_chaque_paquet_a_son_init():
    for dossier in (*PAQUETS.values(), RACINE / "serveur"):
        assert (dossier / "__init__.py").is_file(), dossier


def test_les_lanceurs_designent_des_modules_existants():
    assert "bureau.hub_gui_courbes" in _imports(RACINE / "lancer_courbes.py")
    assert "bureau.hub_gui_vue3d" in _imports(RACINE / "lancer_vue3d.py")
    bat = (RACINE / "Lancer_SimulHub.bat").read_text(encoding="utf-8")
    assert "-m bureau.hub_gui" in bat and (RACINE / "bureau" / "hub_gui.py").is_file()
    demarrer = (RACINE / "serveur" / "docker" / "simulhub" / "demarrer.sh").read_text(encoding="utf-8")
    assert "-m serveur.appli.hub_web" in demarrer
    assert (RACINE / "serveur" / "appli" / "hub_web.py").is_file()
