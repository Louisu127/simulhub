# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_version.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-24 : préversions, VS4) ; 1.0 (2026-12-17)
================================================================================

Tests de coeur/hub_version.py (VS1 à VS4) : lecture du fichier VERSION et
comparaison de deux versions, qui servira à l'outil de mise à jour.
================================================================================
"""

from __future__ import annotations

import pytest

from coeur.hub_version import (
    RACINE_SIMULHUB,
    VERSION_INCONNUE,
    cle_de_version,
    est_plus_recente,
    lire_version,
)

__version__ = "1.1"


def test_version_livree_lisible():
    # Le fichier VERSION du dépôt doit exister et se comparer (VS1, VS4).
    assert cle_de_version(lire_version(RACINE_SIMULHUB)) is not None


def test_lecture_premiere_ligne_avec_bom(tmp_path):
    (tmp_path / "VERSION").write_text("\ufeff\n 7.5.1 \nautre\n", encoding="utf-8")
    assert lire_version(tmp_path) == "7.5.1"


@pytest.mark.parametrize("contenu", [None, "", "\n  \n"])
def test_fichier_absent_ou_vide(tmp_path, contenu):
    # VS2 : jamais d'exception.
    if contenu is not None:
        (tmp_path / "VERSION").write_text(contenu, encoding="utf-8")
    assert lire_version(tmp_path) == VERSION_INCONNUE


@pytest.mark.parametrize("candidate, installee, attendu", [
    ("7.5", "7.4.1", True),
    ("v7.4.1", "7.4", True),
    ("7.4.0", "7.4", False),        # zéros de fin ignorés
    ("7.10", "7.9", True),          # comparaison numérique, pas textuelle
    # Préversions (VS4, 1.1)
    ("v8.0", "8.0-pre1", True),     # la finale est proposée à une préversion
    ("8.0-pre1", "8.0", False),     # jamais l'inverse
    ("v8.0-pre1", "8.0-pre1", False),
    ("8.0-pre1", "7.5", True),
    ("7.5", "8.0-pre1", False),
    ("8.0-pre10", "8.0-pre2", True),    # numérique, pas textuel
    ("8", "8.0-pre1", True),        # zéros de fin et préversion ensemble
    ("8.0-2", "8.0-pre1", False),   # nombre contre texte : pas d'exception
    ("n'importe quoi", "7.4", False),
    ("7.4", VERSION_INCONNUE, True),
])
def test_comparaison(candidate, installee, attendu):
    assert est_plus_recente(candidate, installee) is attendu
