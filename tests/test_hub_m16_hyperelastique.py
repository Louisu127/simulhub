# -*- coding: utf-8 -*-
"""M16.4 — contrôles et composition des lois hyperélastiques.
VERSION : 1.0 (2026-12-26). Valeurs synthétiques, aucune calibration physique.
"""
import copy
import os
from pathlib import Path
import tempfile
import unittest

from radcoeur import rad_materiaux as rm
from radcoeur.rad_cartes import Carte, Catalogue, Gabarit, analyser_format, nommer_champs, charger_catalogue
from radcoeur.rad_unites import systeme

__version__ = "1.0"

def catalogue_test():
    def g(fmt, noms):
        return Gabarit(format=fmt, commentaire="", champs=nommer_champs(analyser_format(fmt), noms, ""))
    cat = Catalogue(version="radioss2026", racine=None)
    communs = (g("%-100s", ["TITLE"]), g("%20lg", ["MAT_RHO"]))
    c95 = Carte(cle="LAW95", alias=("LAW95",), famille="MAT", gabarits=communs + (
        g("%20lg"*5, ["MAT_C_10","MAT_C_01","MAT_C_20","MAT_C_11","MAT_C_02"]),
        g("%20lg"*5, ["MAT_C_30","MAT_C_21","MAT_C_12","MAT_C_03","MAT_Sb"]),
        g("%20lg"*4+"%10d", ["MAT_D_1","MAT_D_2","MAT_D_3","MAT_NU","IFORM"]),
        g("%20lg"*5, ["MLAW95_A","MLAW95_C","MLAW95_M","MLAW95_KSI","MAT_TAU_REF"]),
    ))
    c100 = Carte(cle="LAW100", alias=("LAW100",), famille="MAT", gabarits=communs + (
        g("%10d"*3, ["MAT_N_net","MAT_Flag_HE","MAT_Flag_Cr"]),
        g("%20lg"*4, ["MAT_C_10","MAT_C_20","MAT_C_30","MAT_D_1"]),
    ))
    for c in (c95,c100):
        cat.cartes[c.cle] = c
        cat._par_alias[c.alias[0]] = c
    return cat


class Hyperelastiques(unittest.TestCase):
    def setUp(self):
        self.schema = rm.charger_schema()
        vals = {"masse_volumique": rm.Valeur(1100., "kg/m3")}
        for i, c in enumerate(("10","01","20","11","02","30","21","12","03"), 1):
            vals["poly_c"+c] = rm.Valeur(float(i), "MPa")
        for i in range(1,4):
            vals["poly_d"+str(i)] = rm.Valeur(i*.01, "1/MPa")
        for n, v, u in (("sb", .5, "-"), ("a", 50., "1/s"), ("c", -.5, "-"),
                        ("m", 2., "-"), ("ksi", .01, "-"), ("tau_ref", 5., "MPa")):
            vals["l95_"+n] = rm.Valeur(v,u)
        self.m = rm.Materiau("Elastomere essai", type="elastomere", valeurs=vals)

    def test_profils_et_echange(self):
        with tempfile.TemporaryDirectory() as dossier:
            for loi in ("law95", "law100_yeoh"):
                self.m.profil = {"loi": loi}
                self.assertTrue(rm.profil_compatible(self.schema, "elastomere", self.m.profil))
                self.assertFalse(rm.profil_compatible(self.schema, "mousse", self.m.profil))
                f = Path(dossier)/f"{loi}.json"
                rm.exporter([self.m], f)
                e = rm.lire_echange(self.schema, f)
                self.assertFalse(e.avertissement)
                self.assertEqual(e.materiaux, [self.m])
                self.assertIn('"format": 5', f.read_text(encoding="utf-8"))

    def _verifier(self, cat):
        for unites, rho, p, a in (
            (("kg","m","s"), 1100., 1e6, 50.),
            (("Mg","mm","s"), 1.1e-9, 1., 50.),
            (("g","mm","ms"), .0011, 1., .05),
        ):
            for loi, alias in (("law95","LAW95"), ("law100_yeoh","LAW100")):
                with self.subTest(loi=loi, unites=unites, version=cat.version):
                    ins = rm.composer_insertion(self.schema, cat, self.m, loi, systeme(*unites), 7)
                    l = [x for x in ins.texte.splitlines() if not x.startswith("#")]
                    self.assertEqual(l[0], "/MAT/"+alias+"/7")
                    self.assertEqual(l[1].strip(), self.m.nom)
                    self.assertAlmostEqual(float(l[2])/rho,1.,places=10)
                    self.assertFalse(ins.ids_courbes)
                    def nombres(ligne, attendus, largeur=20):
                        self.assertEqual(len(ligne), largeur*len(attendus))
                        for i,b in enumerate(attendus):
                            x = float(ligne[i*largeur:(i+1)*largeur])
                            if b:
                                self.assertAlmostEqual(x / b, 1., places=10)
                            else:
                                self.assertEqual(x, 0.)
                    if loi=="law95":
                        self.assertEqual(len(l),7)
                        nombres(l[3], [p*i for i in range(1,6)])
                        nombres(l[4], [6*p,7*p,8*p,9*p,.5])
                        self.assertEqual(len(l[5]),90)
                        nombres(l[5][:60], [.01/p,.02/p,.03/p])
                        self.assertFalse(l[5][60:].strip())
                        nombres(l[6],[a,-.5,2.,.01,5*p])
                    else:
                        self.assertEqual(len(l),5)
                        nombres(l[3], [0,5,0],10)
                        nombres(l[4], [p,3*p,6*p,.01/p])

    def test_composition(self):
        self._verifier(catalogue_test())

    def test_cfg_reel(self):
        racine=os.environ.get("SIMULHUB_CFG_RADIOSS")
        if not racine or not Path(racine).is_dir():
            self.skipTest("SIMULHUB_CFG_RADIOSS non donné")
        chaine=["radioss41","radioss51","radioss90","radioss100","radioss110",
                "radioss120","radioss130","radioss140"]+[f"radioss{a}" for a in range(2017,2027)]
        for version in ("radioss2025","radioss2026"):
            self._verifier(charger_catalogue(Path(racine),version,chaine))

    def test_refus_et_champs_absents(self):
        for loi, nom, nombre in (
            ("law95","poly_d1",0.),("law95","poly_c10",-100.),
            ("law95","l95_c",0.),("law95","l95_c",-1.),
            ("law95","l95_m",.5),("law95","l95_tau_ref",0.),
            ("law100_yeoh","poly_c10",0.),("law100_yeoh","poly_d1",0.),
        ):
            with self.subTest(loi=loi,nom=nom,nombre=nombre):
                m=copy.deepcopy(self.m)
                m.valeurs[nom].valeur=nombre
                with self.assertRaises(rm.ErreurMateriaux):
                    rm.composer_insertion(self.schema,catalogue_test(),m,loi,systeme("kg","m","s"),7)
        m=copy.deepcopy(self.m)
        del m.valeurs["l95_tau_ref"]
        with self.assertRaisesRegex(rm.ErreurMateriaux,"obligatoires"):
            rm.composer_insertion(self.schema,catalogue_test(),m,"law95",systeme("kg","m","s"),7)


if __name__ == "__main__":
    unittest.main()
