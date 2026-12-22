# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_boites_modales.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-22)
================================================================================

Tests des gardes de tests/conftest.py (version 1.2) : une boîte modale
ouverte pendant un test le fait échouer tout de suite, au lieu de bloquer la
suite pendant des heures (constaté par Louis sous Windows, 2026-12-22) ;
un processus suivi qui ne finit pas est arrêté.
Chaque test vide ensuite la liste des boîtes ouvertes, sinon la garde ferait
échouer le test à la fin.
================================================================================
"""

from __future__ import annotations

import pytest

QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from conftest import BoiteModaleOuverte  # noqa: E402 — après importorskip

__version__ = "1.0"


@pytest.fixture
def application():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_boite_statique_refusee_avec_son_texte(application, _boites_modales_interdites):
    with pytest.raises(BoiteModaleOuverte, match="Écraser le fichier"):
        QtWidgets.QMessageBox.question(None, "Confirmation", "Écraser le fichier ?")
    assert len(_boites_modales_interdites) == 1
    _boites_modales_interdites.clear()


def test_exec_d_un_dialogue_refuse(application, _boites_modales_interdites):
    """Cas limite : une sous-classe de QDialog, ouverte par exec()."""
    class Dialogue(QtWidgets.QDialog):
        pass

    dialogue = Dialogue()
    dialogue.setWindowTitle("Réglages")
    with pytest.raises(BoiteModaleOuverte, match="Réglages"):
        dialogue.exec()
    _boites_modales_interdites.clear()


def test_remplacement_par_le_test_prioritaire(application, monkeypatch):
    """Un test qui remplace lui-même la boîte n'est pas gêné par la garde."""
    monkeypatch.setattr(QtWidgets.QMessageBox, "question",
                        staticmethod(lambda *a, **k: QtWidgets.QMessageBox.Yes))
    assert QtWidgets.QMessageBox.question(None, "t", "x") == QtWidgets.QMessageBox.Yes


def test_processus_trop_long_arrete(monkeypatch, _processus_limites):
    """Garde sur lancer_et_suivre : un processus qui ne finit pas est arrêté
    (ici après 1 s au lieu de DUREE_MAX_PROCESSUS) et le test est signalé."""
    import sys
    import time

    import conftest
    from coeur import hub_outils
    monkeypatch.setattr(conftest, "DUREE_MAX_PROCESSUS", 1)
    debut = time.monotonic()
    hub_outils.lancer_et_suivre([sys.executable, "-c", "import time; time.sleep(60)"])
    assert time.monotonic() - debut < 30
    assert len(_processus_limites) == 1 and "time.sleep(60)" in _processus_limites[0]
    _processus_limites.clear()
