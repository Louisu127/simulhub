# -*- coding: utf-8 -*-
"""SimulHub — import de cartes matériaux préremplies (sans Qt)."""
import json
import tempfile
import unittest
from pathlib import Path

from radcoeur import rad_materiaux as rm
from radcoeur.rad_cartes import Carte, Catalogue, Gabarit, analyser_format, nommer_champs
from radcoeur.rad_unites import systeme


def carte(alias="ELAST", rho=7850, young=210e9, nu=0.3):
    return {"type": "materiau", "unites": {"masse": "kg", "longueur": "m", "temps": "s"},
            "texte": f"/MAT/{alias}/123\nÉlastique essai\n# RHO_I\n{rho:20g}\n"
                     f"# E nu\n{young:20g}{nu:20g}\n"}


class TestCartesPreremplies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = rm.charger_schema()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.chemin = Path(self.temp.name) / "cartes.json"

    def lire(self, *cartes, version=1):
        texte = json.dumps({"format_cartes": version, "cartes": list(cartes)})
        self.chemin.write_text(texte, encoding="utf-8")
        echange = rm.lire_echange(self.schema, self.chemin)
        self.assertEqual(self.chemin.read_text(encoding="utf-8"), texte)
        return echange

    def test_import_puis_persistance(self):
        m = self.lire(carte()).materiaux[0]
        self.assertEqual(m.nom, "Élastique essai")
        self.assertEqual(m.type, "elasto_plastique")
        self.assertEqual(m.profil, {"loi": "elastique"})
        self.assertEqual(m.valeurs["masse_volumique"], rm.Valeur(7850, "kg/m3"))
        self.assertEqual(m.valeurs["module_young"], rm.Valeur(210, "GPa"))
        self.assertEqual(m.valeurs["coefficient_poisson"], rm.Valeur(0.3, "-"))
        plan = rm.planifier_import([m], [m])
        fusion = rm.appliquer_import([m], plan)
        self.assertEqual(len(fusion.materiaux), 2)
        self.assertNotEqual(fusion.materiaux[0].nom, fusion.materiaux[1].nom)
        cible = self.chemin.with_name("materiaux.json")
        rm.enregistrer_bibliotheque(fusion.materiaux, cible)
        self.assertEqual(rm.lire_echange(self.schema, cible).materiaux, fusion.materiaux)

    def test_alias_et_conversion(self):
        c = carte("LAW1", rho=7.85e-9, young=210000)
        c["unites"] = {"masse": "Mg", "longueur": "mm", "temps": "s"}
        m = self.lire(c).materiaux[0]
        self.assertAlmostEqual(m.valeurs["masse_volumique"].valeur, 7850)
        self.assertAlmostEqual(m.valeurs["module_young"].valeur, 210)

    def test_composition_existante(self):
        def g(fmt, noms):
            return Gabarit(format=fmt, champs=nommer_champs(analyser_format(fmt), noms, ""),
                           commentaire="")

        cat = Catalogue(version="radioss2026", racine=None)
        loi = Carte(cle="MAT_ELAST", alias=("ELAST", "LAW1"), famille="MAT",
                    gabarits=(g("%-100s", ["TITLE"]), g("%20lg", ["MAT_RHO"]),
                              g("%20lg%20lg", ["MAT_E", "MAT_NU"])))
        cat.cartes[loi.cle] = loi
        for alias in loi.alias:
            cat._par_alias[alias] = loi
            cat._par_famille[("MAT", alias)] = loi
        m = self.lire(carte()).materiaux[0]
        ins = rm.composer_insertion(self.schema, cat, m, m.profil["loi"],
                                     systeme("Mg", "mm", "s"), 42)
        lignes = [l for l in ins.texte.splitlines() if l.strip() and not l.startswith("#")]
        self.assertEqual(lignes[0], "/MAT/ELAST/42")
        self.assertEqual(len(lignes), 4)
        self.assertAlmostEqual(float(lignes[2][:20]), 7.85e-9)
        self.assertAlmostEqual(float(lignes[3][:20]), 210000)
        self.assertAlmostEqual(float(lignes[3][20:40]), 0.3)

    def test_refus_types_non_pris_en_charge(self):
        c = carte()
        c["type"] = "contact"
        with self.assertRaises(rm.ErreurMateriaux):
            self.lire(c)
        with self.assertRaises(rm.ErreurMateriaux):
            self.lire(carte("LAW2"))

    def test_refus_cartes_multiples_et_champs_inconnus(self):
        for suffixe in ("/END\n", "/MAT/ELAST/14\n", "42\n"):
            c = carte()
            c["texte"] += suffixe
            with self.subTest(suffixe=suffixe), self.assertRaises(rm.ErreurMateriaux):
                self.lire(carte(), c)
        c = carte()
        c["texte"] = c["texte"].replace(f"{7850:20g}", f"{7850:20g}{7850:20g}")
        with self.assertRaises(rm.ErreurMateriaux):
            self.lire(c)

    def test_refus_unites(self):
        for unites in ({}, {"masse": "?", "longueur": "m", "temps": "s"}):
            c = carte()
            c["unites"] = unites
            with self.subTest(unites=unites), self.assertRaises(rm.ErreurMateriaux):
                self.lire(c)

    def test_refus_valeurs(self):
        for valeurs in ({"rho": 0}, {"young": -1}, {"nu": 0.5},
                        {"young": float("inf")}, {"rho": float("nan")}):
            with self.subTest(valeurs=valeurs), self.assertRaises(rm.ErreurMateriaux):
                self.lire(carte(**valeurs))

    def test_refus_version(self):
        for version in (2, True, "1"):
            with self.subTest(version=version), self.assertRaises(rm.ErreurMateriaux):
                self.lire(carte(), version=version)

    def test_bibliotheque_vide(self):
        self.assertEqual(self.lire().materiaux, [])
