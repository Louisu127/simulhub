# -*- coding: utf-8 -*-
"""SimulHub — test_hub_force_distribuee.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-21 : intégration du préprocesseur) ; 1.0 (2026-12-20)

FD1–FD3 Reconstituer la résultante depuis les champs du Starter final,
indépendamment des fonctions de calcul des poids. Fichiers temporaires.
"""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np

from mailleur import hub_calcul as ca, hub_definitions_cao as dc, hub_export_rad as ex
from mailleur import hub_fichier_modele as fm, hub_force_distribuee as fd
from test_hub_export_rad import charge, solide

__version__ = "1.1"


def deux_triangles():
    """Faces d'aires 0,5 et 1 mm², arête commune entre les nœuds 11 et 12."""
    m = solide()
    m.noeuds = np.vstack((m.noeuds, [0., -2., 0.]))
    m.noeuds_ids = np.arange(11, 16)
    m.elements = np.array([[0, 1, 2, 3], [0, 4, 1, 3]])
    m.elements_ids = np.array([101, 102])
    m.elements_types = np.array([4, 4])
    m.elements_pieces = np.array([2, 2])
    m.qualites = np.array([.8, .8])
    m.peau = np.array([[0, 1, 2, -1], [0, 4, 1, -1]])
    m.peau_faces = np.array([1, 1])
    m.faces_noeuds = np.array([0, 1, 2, 4])
    m.faces_debuts = np.array([0, 4])
    return m


def relire(texte):
    """Lire les cartes sur 10 ou 20 colonnes, avec leurs vrais identifiants."""
    lignes = texte.splitlines()
    groupes, courbes, forces = {}, {}, {}
    for i, ligne in enumerate(lignes):
        if ligne.startswith("/GRNOD/NODE/"):
            n = int(ligne.split("/")[-1])
            assert n not in groupes
            groupes[n] = []
            j = i + 2
            while not lignes[j].startswith("/"):
                groupes[n].extend(map(int, lignes[j].split()))
                j += 1
        if ligne.startswith("/FUNCT/"):
            n = int(ligne.split("/")[-1])
            assert n not in courbes
            courbes[n] = []
            j = i + 2
            while not lignes[j].startswith("/"):
                courbes[n].append((float(lignes[j][:20]), float(lignes[j][20:40])))
                j += 1
        if ligne.startswith("/CLOAD/"):
            n = int(ligne.split("/")[-1])
            assert n not in forces
            champs = lignes[i + 2]
            assert len(champs) == 100 and int(champs[50:60]) == 1 and float(champs[60:80]) == 1
            forces[n] = (int(champs[:10]), champs[10:20].strip(), int(champs[40:50]), float(champs[80:]))
    return groupes, courbes, forces


class Distribution(unittest.TestCase):
    def setUp(self):
        rep = tempfile.TemporaryDirectory()
        self.addCleanup(rep.cleanup)
        self.projet = Path(rep.name) / "cas.shm"
        self.s = fm.SelectionNommee("Appui", [fm.FaceRetenue(1)])
        self.m = deux_triangles()
        self.ligne = dict(charge(fd.DISTRIBUEE), courbe="0 0\n0,0005 90\n0,001 -18", repartition="aire")
        self.c = ca.Calcul(provisoire=True, charges=[self.ligne])

    def generer(self):
        sortie = ex.generer(self.projet, self.m, {2: "Bloc"}, [self.s], dc.Definitions(), None, self.c,
                            attendus=ex.empreintes(self.projet))
        self.assertIn("/RUN/cas/1", sortie.moteur.read_text())
        texte = sortie.copie.read_text(encoding="latin-1")
        self.assertNotIn("/FORCE_DISTRIBUEE", texte)
        return relire(texte)

    def test_aires_et_somme_aux_trois_instants(self):
        groupes, courbes, forces = self.generer()
        self.assertEqual(len(forces), 3)
        self.assertEqual(courbes, {1: [(0., 0.), (.0005, 90.), (.001, -18.)]})
        for _, valeur in courbes[1]:
            nodales = {}
            for f, axe, g, poids in forces.values():
                self.assertEqual((f, axe), (1, "Z"))
                for n in groupes[g]:
                    self.assertNotIn(n, nodales)
                    nodales[n] = valeur * poids
            self.assertAlmostEqual(sum(nodales.values()), valeur)
            for n, part in {11: 3, 12: 3, 13: 1, 15: 2}.items():
                self.assertAlmostEqual(nodales[n], valeur * part / 9)

    def test_remaillage_a_parts_egales(self):
        self.ligne["repartition"] = "noeuds"
        for m, nombre in ((solide(), 3), (deux_triangles(), 4)):
            self.m = m
            groupes, courbes, forces = self.generer()
            self.assertEqual(len(groupes), 1)
            self.assertEqual(len(groupes[1]), nombre)
            self.assertAlmostEqual(forces[1][-1] * nombre, 1.)
            self.assertEqual(courbes[1][1][1], 90.)

    def test_raffinement_asymetrique_meme_resultante_et_meme_moment(self):
        # Couper la même face triangulaire au quart d'une arête.
        fin = deux_triangles()
        fin.noeuds[1] = [.75, .25, 0]
        fin.noeuds[4] = [1, 0, 0]
        for self.m in (solide(), fin):
            groupes, courbes, forces = self.generer()
            charge_z, moment = 0., np.zeros(3)
            for f, _, g, poids in forces.values():
                for n in groupes[g]:
                    z = courbes[f][1][1] * poids
                    charge_z += z
                    moment += np.cross(self.m.noeuds[n - 11], [0., 0., z])
            self.assertAlmostEqual(charge_z, 90.)
            np.testing.assert_allclose(moment, [30., -30., 0.])

    def test_les_cinq_solides_et_les_milieux(self):
        for k, ids in ((4, [11, 12, 13]), (6, [11, 12, 13]), (8, [11, 12, 13, 14]),
                       (10, [11, 12, 13, 15, 16, 17]), (20, [11, 12, 13, 14, 19, 20, 22, 24])):
            with self.subTest(k=k):
                self.m = solide(k)
                self.m.faces_noeuds = np.array(ids) - 11
                self.m.faces_debuts = np.array([0, len(ids)])
                groupes, _, forces = self.generer()
                self.assertEqual(groupes, {1: ids})
                self.assertEqual(len(forces), 1)
                self.assertAlmostEqual(forces[1][-1], 1 / len(ids))

    def test_groupes_mutualises_et_identifiants(self):
        self.c.charges = [charge(), self.ligne, dict(self.ligne, nom="Effort X", axe="X")]
        self.c.cartes = [dict(destination="Starter", texte="/GRNOD/NODE/9\nReserve\n        14")]
        groupes, courbes, forces = self.generer()
        self.assertEqual(set(groupes), {1, 9, 10, 11, 12})
        self.assertEqual(len(courbes), 3)
        self.assertEqual(forces[1], (1, "Z", 1, 1.))
        for i in range(2, 5):
            self.assertEqual(forces[i][:2], (2, "Z"))
            self.assertEqual(forces[i+3][:2], (3, "X"))
            self.assertEqual(forces[i][2:], forces[i+3][2:])

    def test_maillage_distinct_et_cible_mixte(self):
        self.s.faces = []
        self.s.definir_maillage([11, 12], [101], self.m.empreinte())
        with self.assertRaisesRegex(ValueError, "Effort"):
            self.generer()
        self.ligne["repartition"] = "noeuds"
        groupes, _, forces = self.generer()
        self.assertEqual(groupes[1], [11, 12, 13, 14])
        self.assertEqual(forces[1][-1], .25)
        self.ligne["actif"] = False
        self.assertEqual(self.generer()[2], {})

    def test_face_partagee_par_deux_solides(self):
        self.m.elements[1] = [0, 2, 1, 4]
        self.m.noeuds[4] = [0, 0, -1]
        self.m.peau = self.m.peau[:1]
        self.m.peau_faces = self.m.peau_faces[:1]
        self.m.faces_noeuds = self.m.faces_noeuds[:3]
        self.m.faces_debuts[1] = 3
        with self.assertRaisesRegex(ValueError, "Effort"):
            self.generer()
        self.ligne["repartition"] = "noeuds"
        self.assertAlmostEqual(self.generer()[2][1][-1], 1 / 3)

    def test_erreurs_sans_ecrasement(self):
        self.generer()
        avant = ex.empreintes(self.projet)
        self.m.noeuds[2] = [2, 0, 0]
        with self.assertRaisesRegex(ValueError, "Appui"):
            self.generer()
        self.m = solide(10)  # la sélection d'essai ne contient que les trois coins
        with self.assertRaisesRegex(ValueError, "Appui"):
            self.generer()
        self.ligne["repartition"] = "inconnue"
        with self.assertRaisesRegex(ValueError, "Effort"):
            self.generer()
        self.assertEqual(ex.empreintes(self.projet), avant)

    def test_poids_invalides(self):
        for ids, aires in (([], None), ([1], {}), ([1], {2: 1}), ([1], {1: -1}), ([1], {1: float("nan")})):
            with self.assertRaises(ValueError):
                fd.coefficients(ids, aires)
        with self.assertRaisesRegex(ValueError, "Appui"):
            self.c.completer("/BEGIN\n/END\n", {"Appui": 1}, {"Appui": 1}, {"Appui": [11]})

    def test_aller_retour_shm_et_renommage(self):
        cao = self.projet.with_suffix(".step")
        cao.write_text("essai")
        modele = fm.nouveau(self.projet, cao)
        appui = modele.ajouter_selection("Appui", self.s.faces)
        modele.calcul = self.c
        modele.renommer(appui, "Charge")
        fm.ecrire(modele)
        relu = fm.lire(self.projet)
        self.assertEqual(relu.calcul.charges, [dict(self.ligne, selection="Charge")])
        self.assertEqual(relu.calcul.charges[0]["repartition"], "aire")


class Interface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PySide6.QtWidgets import QApplication
        except ModuleNotFoundError as erreur:
            if erreur.name == "PySide6":
                raise unittest.SkipTest("PySide6 absent") from erreur
            raise
        cls.application = QApplication.instance() or QApplication([])

    @staticmethod
    def valider(dialogue):
        from PySide6.QtWidgets import QDialogButtonBox
        dialogue.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()

    def test_changer_de_repartition_et_de_grandeur(self):
        from PySide6.QtWidgets import QMessageBox
        from bureau.hub_gui_calcul import Charge
        cibles = ["Appui", "Nœuds"]
        dialogue = Charge(None, cibles, charge(fd.DISTRIBUEE), {"Appui"})
        self.assertEqual(dialogue.repartition.currentData(), "noeuds")
        dialogue.repartition.setCurrentIndex(dialogue.repartition.findData("aire"))
        dialogue.cible.setCurrentIndex(dialogue.cible.findData("Nœuds"))
        with patch.object(QMessageBox, "warning") as alerte:
            self.valider(dialogue)
            alerte.assert_called_once()
            self.assertFalse(hasattr(dialogue, "resultat"))
        dialogue.cible.setCurrentIndex(dialogue.cible.findData("Appui"))
        self.valider(dialogue)
        self.assertEqual(dialogue.resultat["repartition"], "aire")
        reprise = Charge(None, cibles, dialogue.resultat, {"Appui"})
        self.assertEqual(reprise.repartition.currentData(), "aire")
        reprise.grandeur.setCurrentIndex(reprise.grandeur.findData("CLOAD"))
        self.assertTrue(reprise.repartition.isHidden())
        self.valider(reprise)
        self.assertEqual(reprise.resultat, charge())

    def test_depuis_le_choix_3d(self):
        try:
            from vtkmodules.vtkRenderingCore import vtkRenderWindow
        except ModuleNotFoundError as erreur:
            raise unittest.SkipTest("VTK absent") from erreur
        from PySide6.QtWidgets import QMenu, QPlainTextEdit, QWidget
        from coeur.hub_langue import tr
        from bureau.hub_gui_vue3d import ZoneRendu
        from bureau.hub_gui_geometrie import OngletGeometrie
        from bureau.hub_gui_calcul import Charge
        from test_hub_geometrie import geometrie_deux_cubes

        def zone():
            fenetre = vtkRenderWindow()
            fenetre.SetOffScreenRendering(1)
            return ZoneRendu(widget=QWidget(), fenetre=fenetre, rendre=lambda: None, fermer=lambda: None)

        def accepter(dialogue):
            self.assertEqual(dialogue.grandeur.currentData(), fd.DISTRIBUEE)
            self.assertEqual(dialogue.cible.currentData(), "Appui")
            dialogue.findChild(QPlainTextEdit).setPlainText("0 0\n0.001 -120")
            dialogue.repartition.setCurrentIndex(dialogue.repartition.findData("aire"))
            self.valider(dialogue)
            return dialogue.result()

        rep = tempfile.TemporaryDirectory()
        self.addCleanup(rep.cleanup)
        cao = Path(rep.name) / "deux_cubes.step"
        cao.write_text("deux cubes")
        o = OngletGeometrie(cao, fabrique_zone=zone, lancer=False)
        self.addCleanup(o.fermer)
        o.afficher(geometrie_deux_cubes())
        o.choisir_faces([1])
        o.nommer_choix("Appui")

        class MenuEssai(QMenu):
            def exec(self, position):
                action, = [a for a in self.actions() if a.text() == tr("Force distribuée…")]
                action.trigger()

        with patch.object(Charge, "exec", accepter), patch("bureau.hub_gui_edition_cao.QMenu", MenuEssai), \
                patch.object(o.vue, "face_sous", return_value={"face": 1, "piece": 1}):
            o.edition.menu(0, 0, None)
        ligne, = o.modele.calcul.charges
        self.assertEqual(ligne["repartition"], "aire")
        self.assertEqual(ligne["selection"], "Appui")
        self.assertIn("-120 N", o.edition.legende.text())
        self.assertIn("Z", o.edition.legende.text())
