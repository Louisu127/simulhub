# -*- coding: utf-8 -*-
"""SimulHub — VR5, accès au diagnostic depuis une sortie du pipeline.
VERSION : 1.0 (2026-12-21). Aucune boîte de dialogue réelle pendant les tests.
"""
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from coeur.hub_core import Fichier

__version__ = "1.0"


class DiagnosticsGUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PySide6.QtWidgets import QApplication
            from bureau import hub_gui_etude
        except ImportError as exc:
            raise unittest.SkipTest(f"PySide6 absent : {exc}")
        cls.application = QApplication.instance() or QApplication([])
        cls.gui = hub_gui_etude

    def fichier(self, nom, etape):
        chemin = Path(self.dossier.name) / nom
        chemin.write_text("WARNING ID : 12\n** TEST\nNORMAL TERMINATION\n")
        return Fichier(chemin, etape, chemin.stem, None, chemin.stat().st_size, 0.)

    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self.dossier.cleanup)
        self.fenetre = SimpleNamespace(config=SimpleNamespace(seuil_repli=5))

    def test_bouton_reserve_aux_listings(self):
        zone = self.gui.ZoneFichiers(self.fenetre, "Sorties", [self.fichier("test.rad", "starter")])
        self.assertIsNone(zone.bouton_diagnostic)
        fichier = self.fichier("test_0000.out", "listing_starter")
        zone = self.gui.ZoneFichiers(self.fenetre, "Sorties", [fichier])
        with patch.object(zone, "_diagnostic") as ouvrir:
            zone.bouton_diagnostic.click()
            ouvrir.assert_called_once_with(fichier)

    def test_menu_plusieurs_listings(self):
        fichiers = [self.fichier(f"test_{i:04d}.out", "listing_moteur") for i in (1, 2)]
        zone = self.gui.ZoneFichiers(self.fenetre, "Sorties", fichiers)
        with patch.object(zone, "_diagnostic") as ouvrir:
            zone.bouton_diagnostic.menu().actions()[1].trigger()
            ouvrir.assert_called_once_with(fichiers[1])

    def test_boite_diagnostic(self):
        fichier = self.fichier("test_0001.out", "listing_moteur")
        zone = self.gui.ZoneFichiers(self.fenetre, "Sorties", [fichier])
        with patch.object(self.gui, "QMessageBox") as classe:
            boite = classe.return_value
            zone._diagnostic(fichier)
            self.assertIn("test_0001.out", boite.setText.call_args.args[0])
            self.assertIn("WARNING ID 12", boite.setDetailedText.call_args.args[0])
            boite.exec.assert_called_once()
