# -*- coding: utf-8 -*-
"""SimulHub — tests VR1–VR4, sans exécutable OpenRADIOSS.
VERSION : 1.1 (2026-12-22 : rapport.json lu en UTF-8, suite sous Windows) ; 1.0 (2026-12-21). Les processus Python simulent le protocole de
lancement et de contrôle, pas le comportement mécanique du solveur.
"""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

from coeur import hub_diagnostics_rad as dr
from jeux_essai.reference import lancer as vr
from mailleur import hub_cas_reference as cr
from radcoeur import rad_ressources, rad_materiaux

__version__ = "1.1"


def ressources_d_essai():
    # Réutilise les gabarits relevés sur les CFG, déjà employés par RadEdit.
    dossier = Path(__file__).resolve().parents[1] / "outils" / "RadEdit"
    def module(nom):
        spec = importlib.util.spec_from_file_location(nom, dossier / (nom + ".py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    catalogue = module("test_rad_materiaux").catalogue()
    for autre in (module("test_rad_unites").catalogue_begin(), module("test_rad_contacts").catalogue()):
        for attribut in ("cartes", "_par_alias", "_par_famille"):
            getattr(catalogue, attribut).update(getattr(autre, attribut))
    return rad_ressources.Ressources(catalogue=catalogue, schema=rad_materiaux.charger_schema(),
        reglages=SimpleNamespace(contacts=SimpleNamespace(base_id_surf=100, base_id_grnod=1000, base_id_inter=200)))


class Diagnostics(unittest.TestCase):
    def test_listing(self):
        b = dr.analyser("""WARNING ID : 1166
** INITIAL PENETRATIONS IN INTERFACE
DESCRIPTION :
ERROR ID : 314
** INVALID ELEMENT
NORMAL TERMINATION
""".splitlines())
        self.assertEqual((b.erreurs, b.avertissements, b.etat), (1, 1, "echec"))
        self.assertEqual(b.messages[0].titre, "INITIAL PENETRATIONS IN INTERFACE")
        self.assertEqual(b.messages[1].ligne, 4)

    def test_resume_et_limite(self):
        self.assertEqual(dr.analyser(["NUMBER OF ERRORS: 0", "NORMAL TERMINATION"]).etat, "reussi")
        self.assertEqual(dr.analyser(["ERROR TERMINATION"]).etat, "echec")
        self.assertEqual(dr.analyser(["NUMBER OF ERRORS: 2", "NORMAL TERMINATION"]).etat, "echec")
        self.assertEqual(dr.analyser(["NUMBER OF WARNINGS: 2", "NORMAL TERMINATION"]).etat, "avertissements")
        self.assertEqual(dr.analyser(["NO NORMAL TERMINATION"]).etat, "indetermine")
        self.assertEqual(dr.analyser(["  5.3% ENERGY ERROR"]).etat, "indetermine")
        b = dr.analyser(["WARNING ID: 11", "Titre"]*200 + ["NORMAL TERMINATION"], limite=3)
        self.assertEqual((b.avertissements, len(b.messages), b.etat), (200, 3, "avertissements"))


class Reference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ressources = ressources_d_essai()

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.dossier = Path(dossier.name)

    def test_generation_des_six_cas(self):
        attendus = {"traction": "/CLOAD/", "compression": "/IMPDISP/", "quadratique": "/BRIC20/",
                    "rigide": "/RBODY/", "contact": "/INTER/TYPE19/", "hyperelastique": "/MAT/OGDEN/"}
        for nom, carte in attendus.items():
            with self.subTest(nom=nom):
                cas = cr.construire(nom, self.ressources)
                dossier = self.dossier / nom
                r = cas.generer(dossier)
                texte = r.copie.read_text(encoding="latin-1")
                self.assertIn(carte, texte)
                self.assertIn("/TH/NODE/", texte)
                self.assertIn(f"/RUN/{nom}/1", r.moteur.read_text())
                self.assertIn("Materiau de reference", texte)
                avant = r.copie.read_bytes(), r.moteur.read_bytes()
                r = cas.generer(dossier)
                self.assertEqual(avant, (r.copie.read_bytes(), r.moteur.read_bytes()))
                self.assertFalse(r.sauvegardes)
        self.assertEqual(self.ressources.materiaux, [])
        self.assertIsNone(self.ressources.contacts)

    def test_surfaces_quadratiques(self):
        cas = cr.construire("quadratique", self.ressources)
        self.assertEqual(len(cas.mesures[0].noeuds), 8)
        self.assertEqual(len(cas.mesures[1].noeuds), 8)

    def test_csv_somme_et_validation(self):
        m = cr.Mesure("Reaction", "REACZ", (1, 11), 9, 11, "N", "somme_absolue")
        csv = self.dossier / "th.csv"
        entete = "time,Nodes 1 REACZ,Nodes 11 REACZ,Nodes 12 REACZ\n"
        def ecrire(valeur, n=21):
            csv.write_text(entete + "".join(f"{i/20},-4,{valeur},1000\n" for i in range(n)))
        ecrire(-6, 21)
        # 10 % de 21 points ne suffisent pas (au moins 5), on ne doit pas valider.
        with self.assertRaises(ValueError):
            vr.verifier_csv(csv, [m], 1, .05)
        def ecrire_fenetre(valeur, n=101):
            csv.write_text(entete + "".join(f"{i/100},-4,{valeur},1000\n" for i in range(n)))
        ecrire_fenetre(-6)
        self.assertTrue(vr.verifier_csv(csv, [m], 1, .01)[0]["ok"])
        ecrire_fenetre(6)
        self.assertFalse(vr.verifier_csv(csv, [m], 1, .01)[0]["ok"])
        ecrire_fenetre(-6, 81)
        with self.assertRaisesRegex(ValueError, "incomplet"):
            vr.verifier_csv(csv, [m], 1, .01)
        ecrire_fenetre("nan")
        with self.assertRaisesRegex(ValueError, "non finie"):
            vr.verifier_csv(csv, [m], 1, .01)
        with self.assertRaises(ValueError):
            vr.colonne_nodale(["Nodes 1 REACZ", "Nodes 1 REACZ"], 1, "REACZ")
        with self.assertRaises(ValueError):
            vr.colonne_nodale(["Nodes 11 REACZ"], 1, "REACZ")

    def config(self, script):
        programme = self.dossier / "solveur fictif.py"
        programme.write_text(script, encoding="utf-8")
        ids = ("starter_radioss", "moteur_radioss", "th_to_csv")
        return SimpleNamespace(outils={n: SimpleNamespace(commande=f'"{sys.executable}" "{programme}" "{{fichier}}"',
                                                          environnement="") for n in ids},
                               environnements={}, dossier_outils=self.dossier, chemin_ini=self.dossier / "hub_config.ini")

    def test_processus_code_zero_mais_listing_en_erreur(self):
        cfg = self.config('from pathlib import Path\nimport sys\nPath(sys.argv[1]).with_suffix(".out").write_text("ERROR ID: 1\\nNORMAL TERMINATION")\n')
        r = vr.lancer_cas("traction", self.ressources, cfg, self.dossier / "cas", 10)
        self.assertEqual(r["statut"], "echec")
        self.assertEqual(len(r["phases"]), 1)
        self.assertEqual(r["phases"][0]["code_retour"], 0)
        self.assertFalse(r["phases"][0]["ok"])
        self.assertTrue((self.dossier / "cas" / "rapport.json").exists())

    def test_processus_avec_csv_fictif(self):
        cas = cr.construire("traction", self.ressources)
        mesures = cas.mesures
        colonnes, valeurs = ["time"], []
        for m in mesures:
            nombre = (m.minimum+m.maximum)/2
            for n in m.noeuds:
                colonnes.append(f"Nodes {n} {m.variable}")
                valeurs.append(nombre/len(m.noeuds) if m.reduction == "somme_absolue" else nombre)
        csv = ",".join(colonnes) + "\n" + "".join(f"{i*.001/200}," + ",".join(map(str, valeurs)) + "\n" for i in range(201))
        cfg = self.config('from pathlib import Path\nimport sys\np=Path(sys.argv[1])\n'
                          'if p.suffix==".rad":\n p.with_suffix(".out").write_text("NORMAL TERMINATION")\n'
                          ' if p.stem.endswith("0001"): (p.parent/"tractionT01").write_text("fictif")\n'
                          f'else: p.with_suffix(".csv").write_text({csv!r})\n')
        r = vr.lancer_cas("traction", self.ressources, cfg, self.dossier / "cas", 10)
        self.assertEqual(r["statut"], "reussi", r)
        self.assertTrue(all(m["ok"] for m in r["mesures"]))
        self.assertEqual(len(r["phases"]), 3)
        self.assertEqual(json.loads((self.dossier / "cas" / "rapport.json").read_text(encoding="utf-8"))["statut"], "reussi")

    def test_generation_sans_solveur(self):
        r = vr.lancer_cas("rigide", self.ressources, None, self.dossier / "cas", 10, True)
        self.assertEqual(r["statut"], "genere_non_valide", r)
        self.assertFalse(r["phases"])
        self.assertNotIn("mesures", r)

    def test_listing_absent_et_timeout(self):
        f = self.dossier / "cas_0000.rad"
        f.write_text("test")
        cfg = self.config("pass\n")
        self.assertFalse(vr.phase(cfg, "starter_radioss", f, self.dossier, 10)["ok"])
        cfg = self.config("import time\ntime.sleep(2)\n")
        phase = vr.phase(cfg, "starter_radioss", f, self.dossier, .05)
        self.assertIn("erreur", phase)
        self.assertFalse(phase["ok"])

    def test_catalogue_absent(self):
        r = vr.lancer_cas("traction", rad_ressources.Ressources(), None, self.dossier / "cas", 10, True)
        self.assertEqual(r["statut"], "echec")
        self.assertIn("Catalogue", r["erreur"])


if __name__ == "__main__":
    unittest.main()
