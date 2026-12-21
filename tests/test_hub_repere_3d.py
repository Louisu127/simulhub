# -*- coding: utf-8 -*-
"""SimulHub — repère d'orientation XYZ — VERSION : 1.0 (2026-12-21).
Teste les trois types de vue sans Qt et sans rendu OpenGL.
"""
import unittest

__version__ = "1.0"


class Repere3D(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from vtkmodules.vtkCommonCore import vtkCommand
            from vtkmodules.vtkRenderingCore import vtkRenderWindow
        except ModuleNotFoundError as erreur:
            raise unittest.SkipTest("VTK absent") from erreur
        from vue3d.hub_vue3d import Vue3D
        from vue3d.hub_modele import VueModele
        from vue3d.hub_vue_geometrie import VueGeometrie
        cls.types = (Vue3D, VueModele, VueGeometrie)
        cls.commande = vtkCommand
        cls.fenetre = vtkRenderWindow

    def test_trois_vues_et_zone_reservee(self):
        for type_vue in self.types:
            with self.subTest(vue=type_vue.__name__):
                vue = type_vue(incrustations=True)
                try:
                    r = vue.repere
                    self.assertTrue(r.GetEnabled())
                    self.assertFalse(r.GetInteractive())
                    self.assertEqual(r.GetViewport(), (.80, .01, .99, .20))
                    a = r.GetOrientationMarker()
                    self.assertEqual((a.GetXAxisLabelText(), a.GetYAxisLabelText(), a.GetZAxisLabelText()),
                                     ("X", "Y", "Z"))
                    self.assertGreater(vue.barre.GetPositionCoordinate().GetValue()[1], r.GetViewport()[3])
                    self.assertEqual(vue.fenetre.GetRenderers().GetNumberOfItems(), 2)
                    vue._creer_repere()
                    self.assertIs(vue.repere, r)
                finally:
                    vue.fermer_repere()
                    vue.fermer_repere()
                self.assertEqual(vue.fenetre.GetRenderers().GetNumberOfItems(), 1)
                self.assertFalse(r.GetEnabled())
                self.assertIsNone(r.GetInteractor())

    def test_copie_orientation_camera(self):
        vue = self.types[0](incrustations=True)
        self.addCleanup(vue.fermer_repere)
        renderers = vue.fenetre.GetRenderers()
        renderers.InitTraversal()
        renderers.GetNextItem()
        coin = renderers.GetNextItem()
        self.assertFalse(coin.GetInteractive())
        for direction in ("iso", "+x", "-y", "+z"):
            vue.orienter(direction)
            # Le widget met à jour son renderer à l'événement de rendu de la
            # scène. L'invoquer directement évite d'initialiser OpenGL.
            vue.renderer.InvokeEvent(self.commande.StartEvent)
            a = vue.renderer.GetActiveCamera()
            b = coin.GetActiveCamera()
            for v, w in zip(a.GetDirectionOfProjection(), b.GetDirectionOfProjection()):
                self.assertAlmostEqual(v, w)
            for v, w in zip(a.GetViewUp(), b.GetViewUp()):
                self.assertAlmostEqual(v, w)

    def test_sans_incrustations_ou_interacteur(self):
        vue = self.types[0]()
        self.assertIsNone(vue.repere)
        fenetre = self.fenetre()
        fenetre.SetOffScreenRendering(1)
        vue = self.types[0](fenetre=fenetre, incrustations=True)
        self.assertIsNone(vue.repere)
        self.assertEqual(fenetre.GetRenderers().GetNumberOfItems(), 1)

    def test_echec_lecture_detache_le_repere(self):
        import os
        from pathlib import Path
        from tempfile import TemporaryDirectory
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PySide6.QtWidgets import QApplication, QWidget
        except ModuleNotFoundError as erreur:
            if erreur.name == "PySide6":
                self.skipTest("PySide6 absent")
            raise
        from vtkmodules.vtkRenderingCore import vtkRenderWindowInteractor
        from bureau.hub_gui_vue3d import OngletVue3D, ZoneRendu
        from bureau.hub_gui_modele import OngletModele
        from vue3d.hub_maillage import ErreurMaillage
        from vue3d.hub_vue3d import ErreurVue3D
        app = QApplication.instance() or QApplication([])
        self.assertIsNotNone(app)
        with TemporaryDirectory() as dossier:
            for onglet, extension, erreur in ((OngletVue3D, "vtkhdf", ErreurVue3D),
                                             (OngletModele, "rad", ErreurMaillage)):
                with self.subTest(onglet=onglet.__name__):
                    fenetre = self.fenetre()
                    fenetre.SetOffScreenRendering(1)
                    interacteur = vtkRenderWindowInteractor()
                    interacteur.SetRenderWindow(fenetre)
                    ferme = []
                    zone = ZoneRendu(QWidget(), fenetre, lambda: None,
                                     lambda: ferme.append(fenetre.GetRenderers().GetNumberOfItems()))
                    with self.assertRaises(erreur):
                        onglet(Path(dossier) / ("absent." + extension), fabrique_zone=lambda: zone)
                    self.assertEqual(ferme, [1])
