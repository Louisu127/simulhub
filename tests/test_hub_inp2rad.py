# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_inp2rad.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17)
================================================================================

Tests de l'enveloppe outils/inp2rad/lancer_inp2rad.py, point 4 de son en-tête :
le Python embeddable posé par l'installeur n'a pas tkinter, que inp2rad.py
(fichier d'Altair, non modifié) importe en tête de fichier.

L'absence de tkinter est simulée par sys.modules["tkinter"] = None, qui fait
échouer tout « import tkinter » ; monkeypatch rétablit l'état à la fin.
================================================================================
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

__version__ = "1.0"

DOSSIER = Path(__file__).resolve().parent.parent / "outils" / "inp2rad"


def _charger_enveloppe():
    """Importe lancer_inp2rad.py par son chemin (outils/ n'est pas un paquet)."""
    spec = importlib.util.spec_from_file_location(
        "lancer_inp2rad_test", DOSSIER / "lancer_inp2rad.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def sans_tkinter(monkeypatch):
    """Fait comme si ce Python n'avait pas tkinter (Python embeddable)."""
    for nom in ("tkinter", "tkinter.filedialog", "tkinter.messagebox"):
        monkeypatch.setitem(sys.modules, nom, None)
    # Le module d'Altair chargé par un test ne doit pas rester pour le suivant.
    monkeypatch.delitem(sys.modules, "inp2rad_altair", raising=False)


def test_inp2rad_se_charge_sans_tkinter(sans_tkinter):
    """Le vrai inp2rad.py s'importe quand tkinter manque (code 3 avant 1.1)."""
    enveloppe = _charger_enveloppe()
    assert enveloppe._suppleer_tkinter() is True
    convertisseur = enveloppe._charger_convertisseur(DOSSIER)
    assert callable(convertisseur.start)


def test_usage_de_tkinter_absent_donne_une_erreur_claire(sans_tkinter):
    """Cas limite : si quelque chose se sert quand même de tkinter, le message
    dit que tkinter manque, au lieu d'une AttributeError obscure."""
    enveloppe = _charger_enveloppe()
    enveloppe._suppleer_tkinter()
    import tkinter
    from tkinter import filedialog
    with pytest.raises(ImportError, match="tkinter n'est pas installe"):
        tkinter.Tk()
    with pytest.raises(ImportError, match="tkinter n'est pas installe"):
        filedialog.askopenfilename()


def test_vrai_tkinter_jamais_remplace(monkeypatch):
    """Si tkinter est là, l'enveloppe n'y touche pas."""
    pytest.importorskip("tkinter")
    import tkinter
    enveloppe = _charger_enveloppe()
    assert enveloppe._suppleer_tkinter() is False
    assert sys.modules["tkinter"] is tkinter
