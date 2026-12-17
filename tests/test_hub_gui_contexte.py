# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_gui_contexte.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17 : refonte RF1)
================================================================================

Tests de bureau/hub_gui_contexte.py : à qui appartient un onglet (CX4) et
mémoire des onglets par étude (CX3, CX5). Partie sans Qt ; la barre elle-même
est testée dans test_hub_gui.py, au sein de la fenêtre.
================================================================================
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from bureau.hub_gui_contexte import MemoireOnglets, etude_contenant  # noqa: E402


@dataclass
class _Etude:
    chemin: Path


def test_etude_contenant(tmp_path):
    a, b = _Etude(tmp_path / "P" / "A"), _Etude(tmp_path / "P" / "B")
    assert etude_contenant(tmp_path / "P" / "A" / "calcul" / "x.vtkhdf", [a, b]) is a
    assert etude_contenant(tmp_path / "P" / "B" / "x.rad", [a, b]) is b


def test_etude_contenant_hors_etude_et_prefixe(tmp_path):
    """Cas limites : fichier hors de toute étude ; dossier dont le nom
    commence comme une étude (« A2 » n'est pas dans « A »)."""
    a = _Etude(tmp_path / "P" / "A")
    assert etude_contenant(tmp_path / "ailleurs.vtkhdf", [a]) is None
    assert etude_contenant(tmp_path / "P" / "A2" / "x.rad", [a]) is None
    assert etude_contenant(tmp_path / "x.rad", []) is None


def test_etude_contenant_plus_profonde(tmp_path):
    large, fine = _Etude(tmp_path / "P"), _Etude(tmp_path / "P" / "A")
    assert etude_contenant(tmp_path / "P" / "A" / "x.rad", [large, fine]) is fine


def test_memoire_retient_sans_doubler_et_rend_une_fois(tmp_path):
    x, y = tmp_path / "x.vtkhdf", tmp_path / "y.vtkhdf"
    x.write_bytes(b"1")
    y.write_bytes(b"1")
    memoire = MemoireOnglets()
    memoire.retenir("A", [x], courant=x)
    memoire.retenir("A", [x, y])
    assert memoire.cles() == ["A"]
    retenus = memoire.reprendre("A")
    assert retenus.chemins == [x, y] and retenus.courant == x
    assert memoire.reprendre("A").chemins == []     # oublié après usage


def test_memoire_oublie_les_fichiers_effaces(tmp_path):
    """CX5 : un fichier effacé n'est pas rendu, ni comme onglet courant."""
    x, y = tmp_path / "x.vtkhdf", tmp_path / "y.vtkhdf"
    x.write_bytes(b"1")
    memoire = MemoireOnglets()
    memoire.retenir("A", [x, y], courant=y)
    retenus = memoire.reprendre("A")
    assert retenus.chemins == [x] and retenus.courant is None


def test_memoire_liste_vide_ne_cree_rien():
    memoire = MemoireOnglets()
    memoire.retenir("A", [])
    assert memoire.cles() == []
    assert memoire.reprendre("inconnue").chemins == []
