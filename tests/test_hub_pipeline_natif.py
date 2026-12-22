# -*- coding: utf-8 -*-
"""SimulHub — pipeline natif CAO (configuration 4.21).
VERSION : 1.0 (2026-12-21)
Tests de classement, de dépendances et d'ouverture sans Qt ni solveur.
"""
from pathlib import Path
import unittest
from unittest.mock import patch

from coeur import hub_core as c

__version__ = "1.0"
INI = Path(__file__).resolve().parents[1] / "hub_config.ini"


class PipelineNatif(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(c, "_ANTISLASH_REFUSE", False):
            cls.config = c.charger_configuration(INI, avec_local=False)

    def test_branches(self):
        cfg = self.config
        self.assertEqual(cfg.branche_principale().identifiant, "radioss")
        self.assertEqual([p.identifiant for p in cfg.phases_de_branche("tronc")], ["depart"])
        self.assertEqual([p.identifiant for p in cfg.phases_de_branche("radioss")], [
            "modele_simulhub", "rad", "starter", "moteur", "conversion_animations",
            "conversion_courbes", "exploitation_rad"])
        self.assertEqual([p.identifiant for p in cfg.phases_de_branche("calculix")], [
            "modele", "calcul_ccx", "exploitation_ccx"])
        self.assertNotIn("modele", cfg.phases_en_amont("starter"))
        self.assertNotIn("rad", cfg.phases_en_amont("calcul_ccx"))
        self.assertEqual(cfg.phase("rad").outil, "")
        self.assertIn("inp2rad", cfg.outils)

    def test_classement_natif(self):
        cfg = self.config
        etude = c.Etude(Path("Etude"))
        for nom in ("bloc.step", "bloc.shm", "bloc_0000.rad", "bloc_0001.rad",
                    "bloc_0000.out", "bloc_0001.out", "blocA001", "blocT01",
                    "bloc.vtkhdf", "blocT01.csv"):
            etape, base, index = c.classer(nom, cfg.etapes)
            etude.ajouter(c.Fichier(etude.chemin / nom, etape, base, index, 0, 0.))
        contenu = etude.contenu_par_phase(cfg)
        def noms(phase, role):
            return {f.nom for f in getattr(contenu[phase], role)}
        self.assertEqual(noms("modele_simulhub", "entrees"), {"bloc.step"})
        self.assertEqual(noms("rad", "entrees"), {"bloc.shm"})
        self.assertEqual(noms("rad", "sorties"), {"bloc_0000.rad", "bloc_0001.rad"})
        self.assertEqual(noms("starter", "entrees"), {"bloc_0000.rad"})
        self.assertEqual(noms("moteur", "entrees"), {"bloc_0001.rad"})
        self.assertEqual(noms("conversion_animations", "entrees"), {"blocA001"})
        self.assertEqual(noms("conversion_courbes", "entrees"), {"blocT01"})
        self.assertEqual(noms("exploitation_rad", "entrees"), {"bloc.vtkhdf", "blocT01.csv"})
        self.assertEqual(self.config.etape("geometrie_cao").outil_defaut, "vue3d")
        self.assertEqual(self.config.etape("starter").outil_defaut, "radedit")

    def test_anciens_fichiers_et_outils(self):
        cfg = self.config
        self.assertEqual(cfg.etape("modele").sorties, ("modele",))
        self.assertEqual(cfg.etape("modele").outil_defaut, "prepomax")
        self.assertEqual(cfg.etape("entree_inp").sorties, ("depart",))
        self.assertIn("rad", cfg.etape("entree_inp").entrees)
        self.assertEqual(cfg.phase("moteur").enchainer,
                         ("conversion_animations", "conversion_courbes"))

    def test_etat_ancien_conserve_et_nouvelle_suggestion(self):
        from tempfile import TemporaryDirectory
        from coeur import hub_etat as he
        with TemporaryDirectory() as dossier:
            chemin = Path(dossier)
            cfg = self.config
            etat = he.lire_etat(chemin, cfg)
            etat.definir("export_inp", he.STATUT_FAIT, "Ancien export")
            etat.definir("depart", he.STATUT_FAIT)
            etat.definir("modele", he.STATUT_FAIT)
            he.ecrire_etat(etat)
            etat = he.lire_etat(chemin, cfg)
            self.assertIsNone(cfg.phase("export_inp"))
            self.assertEqual(etat.statut("modele_simulhub"), he.STATUT_A_FAIRE)
            etat.definir("modele_simulhub", he.STATUT_FAIT)
            he.ecrire_etat(etat)
            relu = he.lire_etat(chemin, cfg)
            self.assertEqual(relu.note("export_inp"), "Ancien export")
            self.assertEqual(relu.statut("export_inp"), he.STATUT_FAIT)
            etape, base, index = c.classer("bloc.shm", cfg.etapes)
            fichier = c.Fichier(chemin / "bloc.shm", etape, base, index, 0, 0.)
            etude = c.Etude(chemin)
            etude.ajouter(fichier)
            self.assertEqual(he.prochaine_phase(relu, etude.contenu_par_phase(cfg), cfg), "rad")
