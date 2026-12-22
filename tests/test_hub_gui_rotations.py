# -*- coding: utf-8 -*-
"""SimulHub — vérification de la fiche de vitesse angulaire initiale.
VERSION : 1.0 (2026-12-21)
"""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("vtkmodules.vtkRenderingCore")

from test_hub_geometrie import fabrique, etude_cao, geometrie_deux_cubes
from test_hub_definitions_cao import ressources_d_essai
from bureau.hub_gui_geometrie import OngletGeometrie
from mailleur import hub_definitions_cao as dc

__version__ = "1.0"


def test_fiche_condition(fabrique, etude_cao):
    cao, chemin = etude_cao
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                        ressources_modele=ressources_d_essai())
    try:
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        b.definitions.references = [dc.reference("Pivot"), dc.reference("Libre")]
        b.definitions.rigides = [dc.rigide("Corps", dc.RBODY, "Pivot", ["Appui"])]
        i = b.ajouter_condition(dc.INIROT)
        assert not b.radio_pieces.isEnabled() and b.radio_selection.isChecked()
        assert b.choix_selection_condition.findData("Libre") < 0
        b.choix_selection_condition.setCurrentIndex(b.choix_selection_condition.findData("Pivot"))
        assert "rad/s" in b.bloc_vitesse.layout().labelForField(b.champs_vitesse[0]).text()
        b.champs_vitesse[0].setText("1,5")
        b.champs_vitesse[0].editingFinished.emit()
        c = o.modele.definitions["conditions"][i]
        assert c["selection"] == "Pivot" and c["vitesse"][0] == "1,5"
        b.ajouter_condition(dc.INIVEL)
        assert b.radio_pieces.isEnabled()
        assert "mm/s" in b.bloc_vitesse.layout().labelForField(b.champs_vitesse[0]).text()
    finally:
        o.fermer()
