# -*- coding: utf-8 -*-
"""M7 : AMS et historiques de solides, contacts et sections."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

from mailleur import hub_calcul as ca, hub_export_rad as ex, hub_definitions_cao as dc
from mailleur import hub_fichier_modele as fm
from radcoeur import rad_edition as ed
from test_hub_export_rad import solide


class Historiques(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.projet = Path(d.name) / "cas.shm"
        self.m = solide(8)
        self.selections = [fm.SelectionNommee("Coupe", pieces=[fm.PieceRetenue(2)])]
        for nom, ids in (("Cote", [11, 12, 13, 14]), ("O", [11]), ("X", [12]), ("Y", [14])):
            s = fm.SelectionNommee(nom)
            s.definir_maillage(ids, [], self.m.empreinte())
            self.selections.append(s)
        self.c = ca.Calcul(provisoire=True)
        self.defs = dc.Definitions()

    def exporter(self, ressources=None):
        return ex.generer(self.projet, self.m, {2: "Bloc"}, self.selections, self.defs,
                          ressources, self.c, ex.empreintes(self.projet))

    def test_ams_sur_paire(self):
        self.c.reglages_engine = {"mode_dt": "ams", "minimum_dt": "1e-6", "facteur_dt": "0,67"}
        r = self.exporter()
        self.assertIn("/AMS\n         0", r.copie.read_text())
        moteur = r.moteur.read_text()
        self.assertIn("/DT/AMS/0", moteur)
        self.assertNotIn("/DT/NODA/CST", moteur)
        self.assertIn("0.67", moteur)
        self.c.reglages_engine["minimum_dt"] = "0"
        avant = ex.empreintes(self.projet)
        with self.assertRaises(ValueError):
            self.exporter()
        self.assertEqual(ex.empreintes(self.projet), avant)
        self.c.reglages_engine = {}
        self.assertNotIn("/AMS\n", self.exporter().copie.read_text())

    def test_ams_formulations_tetra(self):
        self.c.reglages_engine = {"mode_dt": "ams", "minimum_dt": "1e-6"}
        self.assertTrue(ex.problemes_ams(self.c, self.defs, {2: {4, 10}}))
        from mailleur import hub_proprietes as hp
        self.defs.proprietes = [hp.propriete("Standard", [2], {"Itetra4": 1000, "Itetra10": 1000})]
        self.assertFalse(ex.problemes_ams(self.c, self.defs, {2: {4, 10}}))

    def test_ams_ancien_bloc(self):
        self.c.reglages_engine = {"mode_dt": "ams", "minimum_dt": "1e-6"}
        self.c.cartes = [{"destination": "Starter", "texte": "/AMS\n0"}]
        with self.assertRaises(ValueError):
            self.exporter()

    def section(self):
        return dict(famille="SECTIO", selection="Coupe", genre="LOCAL",
                    cote="Cote", repere_section=["O", "X", "Y"])

    def test_sections_et_solides(self):
        self.c.suivis = [dict(famille="BRIC", selection="Coupe", genre="STRESS"), self.section()]
        r = self.exporter()
        t = r.copie.read_text()
        self.assertIn("/TH/BRIC/1\nSTRESS - Coupe\nSTRESS    \n       101", t)
        self.assertIn("/GRBRIC/BRIC/1\nLOCAL - Coupe\n       101", t)
        lignes = t.split("/SECT/1\n")[1].splitlines()
        self.assertEqual([int(lignes[1][i:i+10]) for i in range(0, 60, 10)], [11, 12, 14, 2, 0, 0])
        self.assertEqual(int(lignes[3][:10]), 1)
        self.assertIn("/TH/SECTIO/2\nLOCAL - Coupe\nLOCAL     \n         1", t)
        avant = ex.empreintes(self.projet)
        self.c.suivis[-1]["repere_section"] = ["O", "X", "X"]
        with self.assertRaises(ValueError):
            self.exporter()
        self.assertEqual(ex.empreintes(self.projet), avant)

    def test_refus_section_hors_coupe(self):
        self.c.suivis = [self.section()]
        self.selections[1].definir_maillage(list(map(int, self.m.noeuds_ids)), [], self.m.empreinte())
        with self.assertRaisesRegex(ValueError, "traversés"):
            self.exporter()

    def test_contacts_resolution_ids(self):
        self.c.suivis = [dict(famille="INTER", selection="Contact A", genre="FN")]
        t = self.c.completer("/BEGIN\n/INTER/TYPE7/54\n/INTER/TYPE25/52\n/END\n",
                             {}, {}, {}, contacts={"Contact A": [54, 52]})
        self.assertIn("/TH/INTER/1\nFN - Contact A\nFN        \n        52        54", t)
        with self.assertRaises(ValueError):
            self.c.completer("/BEGIN\n/END\n", {}, {}, {}, contacts={})
        self.c.historique = ""
        self.assertTrue(self.c.problemes("cas", [], contacts={"Contact A"}))

    def test_contact_multi_interface_via_composition(self):
        import numpy as np
        from copy import deepcopy
        from mailleur import hub_maillage_cao as mc
        from radcoeur import rad_materiaux, rad_unites
        from test_hub_contacts_quadratiques import recette, catalogue
        a = self.m
        m = mc.MaillageCAO(
            noeuds_ids=np.arange(11, 27), noeuds=np.vstack([a.noeuds, a.noeuds + [5, 0, 0]]),
            elements_ids=np.array([101, 102]), elements=np.vstack([a.elements, a.elements+8]),
            elements_pieces=np.array([1, 2]), elements_types=np.array([8, 8]),
            faces_tags=np.array([1, 2]), faces_debuts=np.array([0, 4, 8]),
            faces_noeuds=np.concatenate([a.faces_noeuds, a.faces_noeuds+8]),
            peau=np.vstack([a.peau, a.peau+8]), peau_faces=np.array([1, 2]), qualites=np.array([.8, .8]))
        r = recette()
        seconde = deepcopy(r.interfaces[0])
        seconde.nom = "Deuxième"
        r.interfaces.append(seconde)
        defs = dc.Definitions(contacts=[dc.contact("Contact A", r.nom, {"a": [1], "b": [2]})])
        reglages = SimpleNamespace(base_id_surf=100, base_id_grnod=1000, base_id_inter=200, base_id_grbric=3000)
        res = SimpleNamespace(catalogue=catalogue(), schema=rad_materiaux.charger_schema(), materiaux=[],
                              reglages=SimpleNamespace(contacts=reglages),
                              contacts=SimpleNamespace(contacts=[r]))
        self.c.suivis = [dict(famille="INTER", selection="Contact A", genre="FN")]
        # Unités réelles du jeu d'essai, catalogue synthétique sans carte BEGIN.
        with patch.object(ed.rad_unites, "lire_begin", return_value=rad_unites.systeme("Mg", "mm", "s", origine="essai")):
            resultat = ex.generer(self.projet, m, {1: "A", 2: "B"}, [], defs, res, self.c,
                                   ex.empreintes(self.projet))
        t = resultat.copie.read_text(encoding="latin-1")
        ids = sorted(ed.ids_utilises(t, "INTER"))
        self.assertEqual(len(ids), 2)
        self.assertIn("/TH/INTER/1\nFN - Contact A\nFN        \n" + "".join(f"{n:10}" for n in ids), t)

    def test_element_selection_invalide_et_refus_ecrasement(self):
        r = self.exporter()
        self.c.suivis = [dict(famille="BRIC", selection="O", genre="STRESS")]
        avant = ex.empreintes(self.projet)
        with self.assertRaises(ValueError):
            self.exporter()
        self.assertEqual(ex.empreintes(self.projet), avant)

    def test_persistance_et_renommage(self):
        self.c.suivis = [self.section(), dict(famille="INTER", selection="O", genre="DEF")]
        self.c.reglages_engine = {"mode_dt": "ams", "minimum_dt": "1e-6"}
        source = self.projet.with_suffix(".step")
        source.write_text("test")
        modele = fm.nouveau(self.projet, source)
        modele.calcul = self.c
        fm.ecrire(modele)
        relu = fm.lire(self.projet)
        self.assertEqual(relu.calcul.en_dict(), self.c.en_dict())
        relu.renommer_cible("O", "Origine")
        self.assertEqual(relu.calcul.suivis[0]["repere_section"][0], "Origine")
        self.assertEqual(relu.calcul.suivis[1]["selection"], "O")
        relu.renommer_contact("O", "Contact nouveau")
        self.assertEqual(relu.calcul.suivis[1]["selection"], "Contact nouveau")


if __name__ == "__main__":
    unittest.main()
