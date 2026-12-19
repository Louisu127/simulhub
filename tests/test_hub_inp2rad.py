# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_inp2rad.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-18 : original dans _inp2rad, copie de travail protégée, point 5) ; 1.0 (2026-12-17)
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

__version__ = "1.1"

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


# =============================================================================
# 1.1 : original dans _inp2rad, copie de travail protégée (point 5 de l'en-tête)
# =============================================================================

class _ConvertisseurFactice:
    """Remplace inp2rad.py : écrit <nom>_0000.rad et _0001.rad à côté du .inp."""

    def __init__(self, contenu: str = "NOUVEAU\n", reussir: bool = True):
        self.contenu, self.reussir = contenu, reussir

    def start(self, chemin: str) -> bool:
        base = Path(chemin).with_suffix("")
        for suffixe in ("_0000.rad", "_0001.rad"):
            base.with_name(base.name + suffixe).write_text(self.contenu, encoding="latin-1")
        return self.reussir


@pytest.fixture
def conversion(tmp_path, monkeypatch):
    """(enveloppe, .inp, fonction qui lance la conversion avec un faux convertisseur)."""
    enveloppe = _charger_enveloppe()
    inp = tmp_path / "bille.inp"
    inp.write_text("*NODE\n", encoding="latin-1")

    def lancer(ecraser=True, **reglages):
        monkeypatch.setattr(enveloppe, "_charger_convertisseur",
                            lambda dossier: _ConvertisseurFactice(**reglages))
        return enveloppe.convertir(inp, 2025, ecraser, False)
    return enveloppe, inp, lancer


def test_premiere_conversion_range_l_original(conversion):
    enveloppe, inp, lancer = conversion
    assert lancer(ecraser=False) == 0
    starter = inp.with_name("bille_0000.rad")
    assert enveloppe.chemin_original(starter).read_text(encoding="latin-1") == "NOUVEAU\n"
    assert not enveloppe.copie_protegee(starter)


def test_copie_intacte_remplacee_avec_ecraser(conversion):
    enveloppe, inp, lancer = conversion
    lancer(ecraser=False, contenu="V1\n")
    assert lancer(ecraser=True, contenu="V2\n") == 0
    starter = inp.with_name("bille_0000.rad")
    assert starter.read_text(encoding="latin-1") == "V2\n"
    assert enveloppe.chemin_original(starter).read_text(encoding="latin-1") == "V2\n"


def test_copie_modifiee_gardee_code_4(conversion):
    enveloppe, inp, lancer = conversion
    lancer(ecraser=False, contenu="V1\n")
    starter = inp.with_name("bille_0000.rad")
    starter.write_text("V1 MODIFIEE\n", encoding="latin-1")
    assert lancer(ecraser=True, contenu="V2\n") == 4
    assert starter.read_text(encoding="latin-1") == "V1 MODIFIEE\n"
    assert enveloppe.chemin_original(starter).read_text(encoding="latin-1") == "V2\n"
    # Le moteur, jamais modifié, a suivi la conversion.
    assert inp.with_name("bille_0001.rad").read_text(encoding="latin-1") == "V2\n"
    restes = [p.name for p in (inp.parent / enveloppe.DOSSIER_ORIGINAL).iterdir()]
    assert not [n for n in restes if n.startswith(enveloppe.PREFIXE_MISE_DE_COTE)]


def test_copie_sans_original_gardee(conversion):
    """Cas limite : un .rad d'avant la 1.2, sans original, peut avoir été modifié."""
    enveloppe, inp, lancer = conversion
    starter = inp.with_name("bille_0000.rad")
    starter.write_text("ANCIEN\n", encoding="latin-1")
    assert lancer(ecraser=True) == 4
    assert starter.read_text(encoding="latin-1") == "ANCIEN\n"


def test_echec_remet_la_copie_de_travail(conversion):
    enveloppe, inp, lancer = conversion
    starter = inp.with_name("bille_0000.rad")
    starter.write_text("PRECIEUX\n", encoding="latin-1")
    assert lancer(ecraser=True, contenu="PARTIEL\n", reussir=False) == 1
    assert starter.read_text(encoding="latin-1") == "PRECIEUX\n"
    assert not enveloppe.chemin_original(starter).exists()


def test_sans_ecraser_toujours_refus(conversion):
    _enveloppe, inp, lancer = conversion
    inp.with_name("bille_0000.rad").write_text("X\n", encoding="latin-1")
    assert lancer(ecraser=False) == 2


def test_meme_dossier_original_que_radcoeur():
    """ED7 de rad_edition : les deux noms doivent rester égaux."""
    from radcoeur import rad_edition
    assert _charger_enveloppe().DOSSIER_ORIGINAL == rad_edition.DOSSIER_ORIGINAL
