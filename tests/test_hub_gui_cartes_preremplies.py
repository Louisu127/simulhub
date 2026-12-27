# -*- coding: utf-8 -*-
"""Catalogue documentaire : ouverture, filtrage et enregistrement hors écran."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication
from bureau.hub_bib_cartes import BoiteCatalogueCartes
from radcoeur.rad_cartes_preremplies import FicheCarte, enregistrer, lire


def test_catalogue_sans_ressources(tmp_path):
    app = QApplication.instance() or QApplication([])
    unites = {"masse": "", "longueur": "", "temps": ""}
    fiches = [
        FicheCarte("repere", "Repère documentaire", unites, "Texte libre\r\n"),
        FicheCarte("contact", "Fiche de référence", unites, "Document incomplet"),
    ]
    source = tmp_path / "source.json"
    cible = tmp_path / "copie.json"
    enregistrer(fiches, source)
    boite = BoiteCatalogueCartes()
    try:
        assert boite.ouvrir(source)
        assert boite.liste.count() == 2
        boite.famille.setCurrentIndex(boite.famille.findData("repere"))
        assert boite.liste.count() == 1
        assert boite.apercu.isReadOnly()
        assert "Texte libre" in boite.apercu.toPlainText()
        boite.recherche.setText("absent")
        assert boite.liste.count() == 0
        boite.recherche.clear()
        boite.famille.setCurrentIndex(0)
        assert boite.importer(source)
        assert boite.liste.count() == 4
        assert boite.enregistrer_sous(cible)
        assert lire(cible) == fiches + fiches
        assert lire(source) == fiches
        assert not boite.modifie
    finally:
        boite.close()
        app.processEvents()
