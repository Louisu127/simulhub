# -*- coding: utf-8 -*-
"""Sélections volumiques, symboles et sorties du préprocesseur. Aucun rendu OpenGL."""
from pathlib import Path
import tempfile
import unittest

import numpy as np

from mailleur import hub_calcul as ca, hub_fichier_modele as fm, hub_definitions_cao as dc
from mailleur import hub_export_rad as ex, hub_maillage_cao as mc
from test_hub_export_rad import solide, charge
from test_hub_modele_identites import geometrie


class Groupes(unittest.TestCase):
    def setUp(self):
        rep = tempfile.TemporaryDirectory()
        self.addCleanup(rep.cleanup)
        self.projet = Path(rep.name) / "etude.shm"
        self.cao = self.projet.with_suffix(".step")
        self.cao.write_text("test")
        self.m = solide()
        self.modele = fm.nouveau(self.projet, self.cao)
        fm.recaler(self.modele, geometrie((2,), (0,), ("Bloc",)))
        self.s = self.modele.ajouter_selection("Appui", [])
        self.s.definir_maillage([11], [101], self.m.empreinte())
        self.modele.calcul = ca.Calcul(provisoire=True, charges=[charge()],
                                       suivis=[dict(genre="REAC", selection="Appui")])

    def generer(self):
        return ex.generer(self.projet, self.m, {2: "Bloc"}, [self.s], dc.Definitions(), None,
                          self.modele.calcul, ex.empreintes(self.projet))

    def test_groupes_reouverts_et_historiques(self):
        fm.ecrire(self.modele)
        self.s = fm.lire(self.projet).selection("Appui")
        self.assertFalse(self.s.vide())
        t = self.generer().copie.read_text(encoding="latin-1")
        self.assertIn("/GRBRIC/BRIC/1\nAppui\n       101\n", t)
        self.assertEqual(t.split("/GRNOD/NODE/1\n")[1].splitlines()[1].split(), ["11","12","13","14"])
        self.assertEqual([int(l[:10]) for l in t.split("/TH/NODE/1\n")[1].splitlines()[2:6]], [11,12,13,14])
        self.assertIn("/CLOAD/1", t)
        inp = mc.texte_inp(self.m, {2: "Bloc"}, [(self.s.nom, *self.s.cibles())])[0]
        self.assertIn("Appui", inp)

    def test_renumerotation_bloque_et_reparation(self):
        self.generer()
        avant = ex.empreintes(self.projet)
        self.m.noeuds_ids[[0,1]] = self.m.noeuds_ids[[1,0]]
        with self.assertRaisesRegex(ValueError, "Appui"):
            self.generer()
        self.assertEqual(avant, ex.empreintes(self.projet))
        self.modele.remplacer_faces(self.s, [fm.FaceRetenue(1)])
        self.assertFalse(self.s.de_maillage())
        self.assertNotIn("/GRBRIC/", self.generer().copie.read_text(encoding="latin-1"))

    def test_identifiants_absents(self):
        for noeuds, elements in (([42], []), ([], [42])):
            self.s.definir_maillage(noeuds, elements, self.m.empreinte())
            with self.assertRaises(ValueError):
                self.generer()

    def test_signature_connexions_et_coordonnees(self):
        signature = self.m.empreinte()
        self.m.elements = self.m.elements.astype(np.int32)
        self.assertEqual(signature, self.m.empreinte())
        self.m.elements[0, :2] = [1, 0]
        self.assertNotEqual(signature, self.m.empreinte())
        self.m = solide()
        self.m.noeuds[0, 0] = 0.1
        self.assertNotEqual(signature, self.m.empreinte())

    def test_faces_et_noeuds_non_admissibles_en_pression(self):
        self.s.faces = [fm.FaceRetenue(1)]
        self.modele.calcul.charges = [charge("PLOAD")]
        with self.assertRaisesRegex(ValueError, "Effort"):
            self.generer()


class Vue(unittest.TestCase):
    def setUp(self):
        try:
            from vue3d.hub_vue_geometrie import VueGeometrie
        except ModuleNotFoundError as e:
            if e.name == "vtkmodules":
                self.skipTest("VTK")
            raise
        self.v = VueGeometrie()
        self.v.fenetre.SetSize(600, 600)
        self.v.ouvrir_geometrie(geometrie((2,), (0,), ("Bloc",)))

    def test_clic_sur_les_cinq_solides(self):
        v = self.v
        for k in (4, 6, 8, 10, 20):
            with self.subTest(k=k):
                v.montrer_maillage(solide(k))
                v.mode_maillage(True)
                v.orienter("+z")
                self.assertEqual(v.entite_sous(*v._ecran((.2,.2,0)), False), (101, 2))
                self.assertEqual(v.entite_sous(*v._ecran((.01,.01,0)), True), (11, 2))
                v.montrer_entites([11], [101])
                self.assertIn("noeuds", v._acteurs_choix)
                self.assertEqual(len(v.volumes.choix), 1)
        v.montrer_maillage(None)
        self.assertFalse(v.mode_volume)
        self.assertTrue(v.pieces_cao[2].acteur.GetVisibility())

    def test_coupe_par_centres_et_masquage(self):
        v = self.v
        m = solide()
        avant = m.empreinte()
        v.montrer_maillage(m)
        v.mode_maillage(True)
        v.axe_coupe = "x"
        v.position_coupe = .5
        v.mettre_a_jour()
        self.assertEqual(len(v.volumes.blocs), 0)
        v.inverser_coupe = True
        v.mettre_a_jour()
        self.assertEqual(len(v.volumes.blocs), 1)
        v.montrer_piece(2, False)
        v.mettre_a_jour()
        self.assertFalse(v.volumes.blocs[0][0].GetVisibility())
        self.assertEqual(m.empreinte(), avant)
        v.mode_maillage(False)
        self.assertEqual(v.pieces_cao[2].mapper.GetNumberOfClippingPlanes(), 1)
        v.axe_coupe = ""
        v.mettre_a_jour()
        self.assertEqual(v.pieces_cao[2].mapper.GetNumberOfClippingPlanes(), 0)

    def test_contacts_et_symboles(self):
        v = self.v
        v.ouvrir_geometrie(geometrie())
        v.montrer_roles([[101], [102]])
        couleurs = [a.GetProperty().GetColor() for a in v._acteurs_choix.values()]
        self.assertEqual(len(set(couleurs)), 2)
        v.montrer_piece(1, False)
        v.mettre_a_jour()
        self.assertNotIn("role_0", v._acteurs_choix)
        v.montrer_faces([])
        v.ajouter_symboles([[0,0,0]], [[0,0,-1]], (1,0,0))
        mapper = v._acteurs_choix["symbole_0"].GetMapper()
        mapper.Update()
        self.assertLess(mapper.GetInput().GetBounds()[4], 0)
        v.montrer_faces([])
        self.assertFalse(v._acteurs_choix)
