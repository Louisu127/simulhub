# -*- coding: utf-8 -*-
"""SimulHub — test_hub_bibliotheques.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-20)

RS6 Lire et échanger les bibliothèques sans CFG, refuser la composition.
GM20 Ouvrir les deux éditeurs sans Starter, puis actualiser les fiches CAO.
BK11 Conserver les lignes des interfaces importées sans validation fictive.
"""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from radcoeur import rad_contacts as rc, rad_materiaux as rm, rad_ressources as rr
from mailleur import hub_definitions_cao as dc

__version__ = "1.0"


class Etude(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.racine = Path(dossier.name)
        self.ini = self.racine / "rad_config.ini"
        modele = Path(__file__).resolve().parents[1] / "outils" / "RadEdit" / "rad_config.ini"
        self.ini.write_bytes(modele.read_bytes())
        (self.racine / "rad_config_local.ini").write_text(
            "[chemins]\n" + "".join(f"{cle} = {self.racine / nom}\n" for cle, nom in (
                ("cfg_radioss", "CFG_absent"), ("bibliotheque_materiaux", "actifs.json"),
                ("bibliotheque_contacts", "recettes.json"))), encoding="utf-8")
        self.r = rr.charger(self.ini)
        self.assertEqual(self.r.chemin_bibliotheque, self.racine / "actifs.json")
        self.assertEqual(self.r.chemin_contacts, self.racine / "recettes.json")
        self.acier = rm.Materiau("Acier essai", "elasto_plastique",
                                 valeurs={"module_young": rm.Valeur(210, "GPa")})
        ligne = rc.LigneContact("%10d", ("Idel",), ["fixe:2"])
        self.recette = rc.Contact("Contact essai", roles=[rc.Role("cible", "Cible")],
                                  interfaces=[rc.InterfaceContact("Essai", "/INTER/TYPE19", [ligne])])
        self.mat = self.racine / "rad_materiaux.json"
        self.con = self.racine / "rad_contacts.json"
        rm.enregistrer_bibliotheque([self.acier], self.mat)
        rc.enregistrer(rc.Bibliotheque(contacts=[self.recette]), self.con)


class Ressources(Etude):
    def test_sans_cfg(self):
        self.assertIsNone(self.r.catalogue)
        self.assertIsNotNone(self.r.schema)
        self.assertFalse(self.r.materiaux)
        self.assertFalse(self.r.contacts.contacts)
        self.assertFalse(self.r.chemin_bibliotheque.exists())
        self.assertFalse(self.r.chemin_contacts.exists())
        self.r.chemin_bibliotheque.write_bytes(self.mat.read_bytes())
        self.r.chemin_contacts.write_bytes(self.con.read_bytes())
        rr.relire_bibliotheque(self.r)
        self.assertEqual(self.r.materiaux, [self.acier])
        self.assertEqual(self.r.contacts.contacts, [self.recette])
        self.assertFalse(self.r.materiaux_disponibles)
        self.assertFalse(self.r.contacts_disponibles)
        for d in (dc.Definitions(materiaux=[dc.materiau("M", self.acier.nom, pieces=[1])]),
                  dc.Definitions(contacts=[dc.contact("C", self.recette.nom, {"cible": [1]})])):
            with self.assertRaisesRegex(dc.ErreurDefinitions, "cfg_radioss"):
                dc.composer(None, d, {}, self.r)

    def test_avec_catalogue_apres_import(self):
        self.r.chemin_bibliotheque.write_bytes(self.mat.read_bytes())
        self.r.chemin_contacts.write_bytes(self.con.read_bytes())
        with patch.object(rr, "charger_catalogue", return_value=object()):
            r = rr.charger(self.ini)
        self.assertTrue(r.materiaux_disponibles and r.contacts_disponibles)
        self.assertEqual(r.materiaux, [self.acier])
        self.assertEqual(r.contacts.contacts, [self.recette])


class BibliothequesQt(Etude):
    @classmethod
    def setUpClass(cls):
        try:
            from PySide6.QtWidgets import QApplication
        except ModuleNotFoundError as erreur:
            if erreur.name == "PySide6":
                raise unittest.SkipTest("PySide6 absent") from erreur
            raise
        cls.application = QApplication.instance() or QApplication([])

    def test_page_vide_et_import_sans_cfg(self):
        from bureau import hub_gui_modele as gm, hub_bib_contacts as bc, hub_bib_materiaux as bm
        from PySide6.QtWidgets import QDialog
        page = gm.PageModele()
        self.addCleanup(page.deleteLater)
        self.assertEqual(page.nombre(), 0)
        self.assertFalse(page.bouton_bibliotheques.isHidden())
        self.assertEqual(len(page.bouton_bibliotheques.menu().actions()), 2)
        sources = self.mat.read_bytes(), self.con.read_bytes()

        def materiaux(boite):
            self.assertTrue(boite.importer(self.mat))
            self.assertFalse(self.r.chemin_bibliotheque.exists())
            self.assertTrue(boite.enregistrer())

        def contacts(boite):
            self.assertTrue(boite.bouton_importer.isEnabled())
            self.assertTrue(boite.importer(self.con))
            self.assertFalse(boite.onglets.isEnabled())
            self.assertFalse(self.r.chemin_contacts.exists())
            self.assertTrue(boite.enregistrer())

        with patch.object(gm, "_ressources_partagees", return_value=self.r), \
             patch.object(bm.BoiteBibliotheque, "exec", materiaux), patch.object(bc.BoiteContacts, "exec", contacts), \
             patch.object(bm.BoiteImportMateriaux, "exec", return_value=QDialog.DialogCode.Accepted), \
             patch.object(bc.BoiteImport, "exec", return_value=QDialog.DialogCode.Accepted):
            self.assertTrue(page.gerer_bibliotheque("materiaux"))
            self.assertTrue(page.gerer_bibliotheque("contacts"))
        self.assertEqual((self.mat.read_bytes(), self.con.read_bytes()), sources)
        relu = rr.charger(self.ini)
        self.assertEqual(relu.materiaux, [self.acier])
        self.assertEqual(relu.contacts.contacts, [self.recette])

    def test_page_sans_reglages(self):
        from bureau import hub_gui_modele as gm
        from PySide6.QtWidgets import QMessageBox
        page = gm.PageModele()
        self.addCleanup(page.deleteLater)
        indisponibles = rr.charger(self.racine / "absent.ini")
        with patch.object(gm, "_ressources_partagees", return_value=indisponibles), \
             patch.object(QMessageBox, "warning") as alerte:
            for cle in ("materiaux", "contacts"):
                self.assertFalse(page.gerer_bibliotheque(cle))
                self.assertIn("absent.ini", alerte.call_args.args[2])

    def test_contacts_lecture_seule(self):
        from bureau import hub_gui_modele as gm
        self.r.chemin_contacts.write_bytes(b"illisible")

        def verifier(boite):
            self.assertFalse(boite.bouton_importer.isEnabled())
            self.assertFalse(boite.bouton_enregistrer.isEnabled())

        gm.AtelierModele(self.r, None, None).gerer("contacts", verifier)
        self.assertEqual(self.r.chemin_contacts.read_bytes(), b"illisible")

    def test_annulation_et_conflit(self):
        from bureau import hub_gui_modele as gm
        from PySide6.QtWidgets import QMessageBox
        atelier = gm.AtelierModele(self.r, None, None)

        def annuler(boite):
            self.assertTrue(boite.importer(self.mat, [rm.IMPORT_AJOUTER]))

        atelier.gerer("materiaux", annuler)
        self.assertFalse(self.r.chemin_bibliotheque.exists())
        self.assertFalse(self.r.materiaux)

        def conflit(boite):
            self.assertTrue(boite.importer(self.con, [rc.IMPORT_AJOUTER]))
            rc.enregistrer(rc.Bibliotheque(), self.r.chemin_contacts)
            with patch.object(QMessageBox, "warning") as alerte:
                self.assertFalse(boite.enregistrer())
                alerte.assert_called_once()

        atelier.gerer("contacts", conflit)
        self.assertFalse(self.r.contacts.contacts)

    def test_actualiser_les_fiches_cao(self):
        try:
            from vtkmodules.vtkRenderingCore import vtkRenderWindow
        except ModuleNotFoundError as erreur:
            raise unittest.SkipTest("VTK absent") from erreur
        from PySide6.QtWidgets import QWidget
        from bureau.hub_gui_vue3d import ZoneRendu
        from bureau.hub_gui_geometrie import OngletGeometrie
        from bureau import hub_bib_contacts as bc, hub_bib_materiaux as bm, hub_gui_definitions as gd
        from test_hub_geometrie import geometrie_deux_cubes

        def zone():
            fenetre = vtkRenderWindow()
            fenetre.SetOffScreenRendering(1)
            return ZoneRendu(widget=QWidget(), fenetre=fenetre, rendre=lambda: None, fermer=lambda: None)

        cao = self.racine / "deux_cubes.step"
        cao.write_text("deux cubes")
        o = OngletGeometrie(cao, fabrique_zone=zone, lancer=False, ressources_modele=self.r)
        self.addCleanup(o.fermer)
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        o.choisir_pieces([1])
        b.ajouter_materiau()
        b.ajouter_contact()
        for cle, genre, combo, classe, nom, source, action in (
                ("materiaux", gd.MATERIAU, b.choix_materiau, bm.BoiteBibliotheque,
                 self.acier.nom, self.mat, rm.IMPORT_AJOUTER),
                ("contacts", gd.CONTACT, b.choix_recette, bc.BoiteContacts,
                 self.recette.nom, self.con, rc.IMPORT_AJOUTER)):
            self.assertTrue(b.choisir((genre, 0)))
            avant = b.definitions.en_dict()
            self.assertEqual(combo.findData(nom), -1)

            def importer(boite):
                self.assertTrue(boite.importer(source, [action]))
                self.assertTrue(boite.enregistrer())

            with patch.object(classe, "exec", importer):
                self.assertTrue(b.ouvrir_bibliotheque(cle))
            self.assertEqual(b.definitions.en_dict(), avant)
            self.assertGreaterEqual(combo.findData(nom), 0)
            combo.setCurrentIndex(combo.findData(nom))
        self.assertEqual(b.definitions.materiaux[0]["pieces"], [1])
        self.assertEqual(b.definitions.contacts[0]["roles"], {"cible": []})
        self.assertIn(self.r.motif_catalogue, b.problemes_export())
