# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — tests/test_hub_radcoeur.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-18, lot 6b : rad_config déplacé aussi) ; 1.0 (2026-12-18, chantier R)
================================================================================

Vérifie les règles du paquet commun radcoeur/ (cœur de RadEdit partagé avec
SimulHub, invariants RC1–RC4 de radcoeur/__init__.py) et le passage de RadEdit
au Python de SimulHub (choix de Louis du 2026-12-18) :
  - RC1 : radcoeur/ n'importe ni Qt, ni VTK, ni trame, ni subprocess, ni les
    paquets de SimulHub ;
  - RC2 : imports relatifs dans le paquet, et plus AUCUN « import rad_cartes »
    à plat ailleurs (double import => deux ErreurRadEdit, sans message) ;
  - RC3 : bibliothèques de l'utilisateur dans outils/RadEdit, schéma livré à
    côté de son module ;
  - rad_racine (Q1, Q2) ;
  - un seul Python : requirements, hub_config.ini, installeur, Dockerfile.

Les tests de comportement des modules eux-mêmes restent dans
outils/RadEdit/test_rad_*.py (lancés par outils/RadEdit/Lancer_tests.bat).
================================================================================
"""

from __future__ import annotations

import ast
import configparser
import importlib.util
import re
import sys
from pathlib import Path

import pytest

__version__ = "1.1"

RACINE = Path(__file__).resolve().parents[1]
PAQUET = RACINE / "radcoeur"
RADEDIT = RACINE / "outils" / "RadEdit"

# Les sept modules déplacés au chantier R, et rad_config au lot 6b.
MODULES_DEPLACES = ("rad_cartes", "rad_deck", "rad_fichier", "rad_unites", "rad_config",
                    "rad_insertion", "rad_materiaux", "rad_contacts")

# Dossiers de code de SimulHub où un import à plat serait une faute (RC2).
# outils/ n'est pas parcouru en entier : VTKHDF et inp2rad sont des outils
# tiers ou indépendants, sans rapport avec radcoeur.
DOSSIERS_SCANNES = ("coeur", "bureau", "vue3d", "serveur", "tests", "radcoeur",
                    "outils/RadEdit")


def _imports_absolus(fichier: Path) -> set[str]:
    """Modules importés en absolu (niveau 0) par un fichier, analyse textuelle."""
    arbre = ast.parse(fichier.read_text(encoding="utf-8"))
    noms: set[str] = set()
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Import):
            noms.update(a.name for a in noeud.names)
        elif isinstance(noeud, ast.ImportFrom) and noeud.module and noeud.level == 0:
            noms.add(noeud.module)
    return noms


def _fichiers_python() -> list[Path]:
    fichiers = sorted(RACINE.glob("*.py"))
    for dossier in DOSSIERS_SCANNES:
        fichiers += sorted((RACINE / dossier).rglob("*.py"))
    return [f for f in fichiers if "__pycache__" not in f.parts]


# =============================================================================
# RC1, RC2 : le paquet
# =============================================================================

def test_le_paquet_contient_les_sept_modules_et_le_schema():
    for nom in MODULES_DEPLACES:
        assert (PAQUET / f"{nom}.py").is_file(), nom
        assert not (RADEDIT / f"{nom}.py").exists(), f"{nom} encore dans RadEdit"
    assert (PAQUET / "rad_materiaux_lois.toml").is_file()
    assert not (RADEDIT / "rad_materiaux_lois.toml").exists()


@pytest.mark.parametrize("fichier", sorted(PAQUET.glob("*.py")), ids=lambda p: p.name)
def test_rc1_le_paquet_n_importe_que_la_bibliotheque_standard(fichier):
    interdits = ("PySide6", "vtk", "trame", "subprocess", "coeur", "bureau",
                 "serveur", "vue3d", "numpy", "h5py")
    for nom in _imports_absolus(fichier):
        racine = nom.split(".")[0]
        assert racine not in interdits, f"{fichier.name} importe {nom}"
        # RC2 : un voisin du paquet ne s'importe jamais en absolu.
        assert racine not in MODULES_DEPLACES, f"{fichier.name} importe {nom} à plat"
        assert racine != "radcoeur", f"{fichier.name} : import relatif attendu ({nom})"


@pytest.mark.parametrize("fichier", _fichiers_python(),
                         ids=lambda p: p.relative_to(RACINE).as_posix())
def test_rc2_aucun_import_a_plat_d_un_module_deplace(fichier):
    """`import rad_cartes` chargerait le module une 2e fois sous un autre nom."""
    fautes = {n for n in _imports_absolus(fichier) if n.split(".")[0] in MODULES_DEPLACES}
    assert not fautes, f"{fichier.relative_to(RACINE)} : {sorted(fautes)}"


def test_rc2_une_seule_classe_d_erreur():
    """Cas limite du double import : RadEdit et SimulHub voient la même ErreurRadEdit."""
    from radcoeur import rad_cartes, rad_fichier
    assert rad_fichier.ErreurRadEdit is rad_cartes.ErreurRadEdit
    assert "rad_cartes" not in sys.modules


# =============================================================================
# RC3 : données de l'utilisateur
# =============================================================================

def test_rc3_bibliotheques_dans_le_dossier_de_radedit():
    import radcoeur
    from radcoeur import rad_contacts, rad_materiaux
    assert radcoeur.DOSSIER_DONNEES == RADEDIT
    assert rad_materiaux.chemin_bibliotheque_par_defaut().parent == RADEDIT
    assert rad_contacts.chemin_par_defaut().parent == RADEDIT
    # Le schéma LIVRÉ suit son module.
    assert rad_materiaux.chemin_schema_par_defaut() == PAQUET / "rad_materiaux_lois.toml"


def test_rc3_bibliotheques_toujours_protegees_par_la_mise_a_jour():
    """Elles n'ont pas bougé : la liste `proteges` de hub_config.ini reste juste."""
    lecteur = configparser.ConfigParser(interpolation=None)
    lecteur.read(RACINE / "hub_config.ini", encoding="utf-8")
    proteges = lecteur["mise_a_jour"]["proteges"]
    for nom in ("rad_materiaux.json", "rad_contacts.json"):
        assert f"outils/RadEdit/{nom}" in proteges


# =============================================================================
# rad_racine (Q1, Q2)
# =============================================================================

def _charger_rad_racine():
    spec = importlib.util.spec_from_file_location("rad_racine_essai", RADEDIT / "rad_racine.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_rad_racine_ne_touche_a_rien_si_radcoeur_est_trouvable():
    avant = list(sys.path)
    module = _charger_rad_racine()
    assert module.rendre_radcoeur_trouvable() is False
    assert sys.path == avant
    assert module.RACINE_SIMULHUB == RACINE


def test_rad_racine_ajoute_la_racine_en_fin_une_seule_fois(monkeypatch):
    module = _charger_rad_racine()
    chemin = [c for c in sys.path if c != str(RACINE)]
    monkeypatch.setattr(sys, "path", chemin)
    monkeypatch.setattr(module.importlib.util, "find_spec", lambda nom: None)
    assert module.rendre_radcoeur_trouvable() is True
    assert sys.path[-1] == str(RACINE)
    module.rendre_radcoeur_trouvable()                       # 2e appel : pas de doublon
    assert sys.path.count(str(RACINE)) == 1


# =============================================================================
# Un seul Python (choix de Louis du 2026-12-18)
# =============================================================================

def test_pyside6_fige_avec_pyside6_scintilla():
    lignes = [l.strip() for l in (RACINE / "requirements-bureau.txt").read_text(
        encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    pyside = [l for l in lignes if re.match(r"PySide6(?=[<>=!~ ]|$)", l)]
    scintilla = [l for l in lignes if l.lower().startswith("pyside6-scintilla")]
    assert scintilla == ["pyside6-scintilla==5.6.9.0"]
    # 5.6.9.0 est compilé pour PySide6 6.12 : un PySide6 non borné casserait RadEdit.
    assert pyside == ["PySide6>=6.12,<6.13"]


def test_radedit_lance_par_le_python_de_simulhub():
    lecteur = configparser.ConfigParser(interpolation=None)
    lecteur.read(RACINE / "hub_config.ini", encoding="utf-8")
    commande = lecteur["outil:radedit"]["commande"]
    assert commande.startswith('"{pythonw}"')
    assert "RadEdit\\python" not in commande


def test_plus_de_python_propre_a_radedit():
    assert not (RADEDIT / "rad_installation.py").exists()
    iss = (RACINE / "installeur" / "SimulHub.iss").read_text(encoding="utf-8-sig")
    assert 'Name: "radedit"' not in iss
    assert "Tasks: radedit" not in iss
    lanceur = (RADEDIT / "_trouver_python.bat").read_text(encoding="ascii")
    assert "..\\..\\_trouver_python.bat" in lanceur


@pytest.mark.parametrize("nom", ["_trouver_python.bat", "Installer_dependances.bat",
                                 "Lancer_RadEdit.bat", "Lancer_tests.bat"])
def test_bat_de_radedit_en_crlf(nom):
    brut = (RADEDIT / nom).read_bytes()
    assert b"\r\n" in brut
    assert b"\n" not in brut.replace(b"\r\n", b"")


def test_image_radedit_web_copie_le_paquet():
    dockerfile = (RACINE / "serveur" / "docker" / "radedit" / "Dockerfile").read_text(
        encoding="utf-8")
    assert "COPY radcoeur/ ./radcoeur/" in dockerfile
