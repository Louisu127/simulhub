# -*- coding: utf-8 -*-
"""SimulHub — M7 : réglages Engine natifs, persistance et validation sans Qt."""
import tempfile
import unittest
from pathlib import Path

from mailleur import hub_calcul as ca, hub_fichier_modele as fm


class Engine(unittest.TestCase):
    def calcul(self, **reglages):
        return ca.Calcul(fin="0.01", reglages_engine=reglages)

    def test_defaut_et_ancien_projet(self):
        c = ca.Calcul.lire({})
        self.assertNotIn("reglages_engine", c.en_dict())
        self.assertNotIn("/DT", "\n".join(l for l in c.engine("cas").splitlines() if l.startswith("/DT")))
        self.assertIn("/PRINT/-100/50", c.engine("cas"))
        self.assertIn("/ANIM/DT\n0 1e-05", c.engine("cas"))

    def test_modes_dt(self):
        for mode, mot, mini in (("element", "/DT", 0), ("nodal", "/DT/NODA", 0),
                                ("masse", "/DT/NODA/CST/0", 1e-6)):
            with self.subTest(mode=mode):
                c = self.calcul(mode_dt=mode, facteur_dt="0,8", minimum_dt="1e-6")
                lignes = c.engine("cas").splitlines()
                champs = lignes[lignes.index(mot)+1]
                self.assertEqual(len(champs), 40)
                self.assertEqual((float(champs[:20]), float(champs[20:])), (.8, mini))

    def test_fenetre_anim_et_journal(self):
        c = self.calcul(debut_anim="0,002", fin_anim="0.008", pas_anim="0.001",
                        cycles_print=25, lignes_print=10, console=False)
        e = c.engine("cas")
        self.assertIn("/PRINT/25/10", e)
        self.assertIn("/ANIM/DT\n0.002 0.001 0.008", e)
        c.reglages_engine.pop("pas_anim")
        self.assertAlmostEqual(c.plan_engine()[-1], 0.00006)
        c.sorties = []
        self.assertNotIn("/ANIM", c.engine("cas"))

    def test_invalides(self):
        for o in (dict(mode_dt="autre"), dict(mode_dt="masse"), dict(mode_dt="masse", minimum_dt="0"),
                  dict(mode_dt="masse", minimum_dt="1"), dict(mode_dt="nodal", facteur_dt="1.1"),
                  dict(mode_dt="element", facteur_dt="nan"), dict(debut_anim="-1"),
                  dict(debut_anim=".008", fin_anim=".005"), dict(fin_anim=".02"),
                  dict(pas_anim="0"), dict(pas_anim="0.02"), dict(cycles_print=0),
                  dict(lignes_print=True), dict(inconnue=1)):
            with self.subTest(o=o):
                self.assertTrue(self.calcul(**o).problemes("cas", []))
        with self.assertRaises(ValueError):
            ca.Calcul.lire({"reglages_engine": {"console": "oui"}})

    def test_ancien_bloc_dt(self):
        c = self.calcul()
        c.cartes = [dict(destination="Engine", texte="/DT/NODA/CST/0\n0.9 1e-6")]
        self.assertIn("/DT/NODA/CST/0", c.engine("cas"))
        c.reglages_engine = {"mode_dt": "nodal"}
        self.assertTrue(c.problemes("cas", []))
        c.cartes[0]["actif"] = False
        self.assertIn("/DT/NODA\n", c.engine("cas"))

    def test_seuils_arret(self):
        c = self.calcul(limite_energie="0,05", limite_masse="0.02")
        champs = c.engine("cas").split("/STOP\n")[1].splitlines()[0]
        self.assertEqual([float(champs[i:i+20]) for i in (0, 20, 40)], [.05, .02, 1e30])
        self.assertEqual([int(champs[i:i+10]) for i in (60, 70, 80)], [1, 1, 0])
        c.cartes = [dict(destination="Engine", texte="/STOP\n1")]
        self.assertTrue(c.problemes("cas", []))
        c.cartes = []
        c.reglages_engine["limite_masse"] = "-1"
        self.assertTrue(c.problemes("cas", []))

    def test_paire_et_echec_engine(self):
        from test_hub_export_rad import solide
        from mailleur import hub_export_rad as ex, hub_definitions_cao as dc
        with tempfile.TemporaryDirectory() as d:
            projet = Path(d) / "cas.shm"
            c = self.calcul(mode_dt="masse", minimum_dt="1e-6")
            c.provisoire = True
            m = solide()
            selection = fm.SelectionNommee("Appui", [fm.FaceRetenue(1)])
            def generer():
                return ex.generer(projet, m, {2: "Bloc"}, [selection], dc.Definitions(),
                                  None, c, ex.empreintes(projet))
            r = generer()
            starter = r.copie.read_bytes()
            self.assertIn(b"/DT/NODA/CST/0", r.moteur.read_bytes())
            c.reglages_engine["mode_dt"] = "nodal"
            r = generer()
            self.assertEqual(r.copie.read_bytes(), starter)
            avant = ex.empreintes(projet)
            c.reglages_engine["facteur_dt"] = "2"
            with self.assertRaises(ValueError):
                generer()
            self.assertEqual(ex.empreintes(projet), avant)

    def test_persistance_shm(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = Path(d) / "cas.step"
            chemin.write_text("test")
            shm = chemin.with_suffix(".shm")
            modele = fm.nouveau(shm, chemin)
            modele.calcul = self.calcul(mode_dt="masse", minimum_dt="1e-6", pas_anim="0.001")
            fm.ecrire(modele)
            relu = fm.lire(shm)
            self.assertEqual(relu.calcul.en_dict(), modele.calcul.en_dict())
            self.assertEqual(relu.calcul.engine("cas"), modele.calcul.engine("cas"))

    def test_sorties_et_historiques(self):
        c = self.calcul()
        c.sorties = ["MASS", "NODA/DMAS", "VECT/FINT", "VECT/CONT2"]
        for cle in c.sorties:
            self.assertIn("/ANIM/" + cle + "\n", c.engine("cas"))
        c.suivis = [dict(genre=k, selection="Appui") for k in ("DR", "VR", "AR", "XYZ", "TEMP")]
        s = c.completer("/BEGIN\n/END\n", {"Appui": 1}, {}, {"Appui": [7, 7, 8]})
        self.assertIn("DRX       DRY       DRZ", s)
        self.assertEqual(s.count(f"{7:10}{0:10}\n"), 5)
        c.historique = ""
        self.assertTrue(c.problemes("cas", ["Appui"]))


class EngineQt(unittest.TestCase):
    def test_dialogue_sans_mutation_avant_validation(self):
        import os
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PySide6.QtWidgets import QApplication, QDialogButtonBox
        except ImportError:
            self.skipTest("PySide6 indisponible")
        from bureau.hub_gui_calcul import ReglagesEngine
        app = QApplication.instance() or QApplication([])
        c = ca.Calcul()
        dialogue = ReglagesEngine(None, c)
        self.assertFalse(dialogue.champs["minimum_dt"].isEnabled())
        dialogue.mode.setCurrentIndex(dialogue.mode.findData("masse"))
        self.assertTrue(dialogue.champs["minimum_dt"].isEnabled())
        dialogue.champs["minimum_dt"].setText("1e-6")
        self.assertFalse(c.reglages_engine)
        dialogue.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()
        self.assertEqual(dialogue.resultat, {"mode_dt": "masse", "minimum_dt": "1e-6"})
        self.assertFalse(c.reglages_engine)
        dialogue.close()


if __name__ == "__main__":
    unittest.main()
