# -*- coding: utf-8 -*-
"""SimulHub — vérification préalable ER2 — VERSION : 1.1 (2026-12-21 : intégration du préprocesseur) ; 1.0 (2026-12-21).
Contrôles communs au bilan et au générateur, sans écrire ni lancer le solveur.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from mailleur import hub_calcul as ca, hub_definitions_cao as dc, hub_export_rad as ex
from mailleur import hub_fichier_modele as fm
from radcoeur import rad_contacts as rk
from test_hub_export_rad import solide

__version__ = "1.1"


class Preflight(unittest.TestCase):
    def test_tableaux_et_surface_invalides(self):
        for cle, valeur in (
                ("noeuds_ids", [[11, 12, 13, 14]]), ("elements", [0, 1, 2, 3]),
                ("elements", [[0., 1., 2., 3.]]), ("elements_types", [4.]),
                ("elements_pieces", [[2]]), ("qualites", [[.8]]),
                ("faces_debuts", [0, 4]), ("faces_debuts", [0, -1]),
                ("faces_tags", [1, 1]), ("faces_noeuds", [-1, 1, 2]),
                ("peau", [[0, 1, 4, -1]]), ("peau", [[0, 1, 1, -1]]),
                ("peau_faces", [9])):
            with self.subTest(champ=cle):
                m = solide()
                setattr(m, cle, np.asarray(valeur))
                with self.assertRaises(ValueError):
                    ex.controler(m, {2})
        with self.assertRaisesRegex(ValueError, "2"):
            ex.controler(solide(), {3})
        # Toutes les topologies déjà prises en charge restent admises.
        for k in (4, 6, 8, 10, 20):
            ex.controler(solide(k), {2})

    def test_compatibilite_contact_et_bibliotheques(self):
        groupe = rk.GroupeContact("peau", "/SURF/PART/EXT")
        recette = rk.Contact(nom="Recette", groupes=[groupe])
        ressources = SimpleNamespace(catalogue=object(), materiaux=(),
                                    contacts=SimpleNamespace(contacts=[recette]))
        d = dc.Definitions(contacts=[dc.contact("Contact A", "Recette", {groupe.role: [2]})])
        self.assertEqual(ex.problemes_affectations(d, {2: {8}}, ressources, True), [])
        motifs = ex.problemes_affectations(d, {2: {20}}, ressources, True)
        self.assertEqual(len(motifs), 1)
        self.assertIn("Contact A", motifs[0])
        self.assertIn("651", motifs[0])
        # Le groupe d'éléments n'est pas rejeté par cette règle de surface.
        groupe.mot_cle = "/GRBRIC/PART"
        self.assertEqual(ex.problemes_affectations(d, {2: {20}}, ressources, True), [])
        d.contacts[0]["recette"] = "Supprimée"
        d.materiaux = [dc.materiau("Mat A", "Inconnu", pieces=[2])]
        motifs = ex.problemes_affectations(d, {2: {20}}, ressources, True)
        self.assertEqual(len(motifs), 2)
        self.assertIn("Supprimée", "\n".join(motifs))
        self.assertIn("Inconnu", "\n".join(motifs))
        d.contacts[0]["actif"] = d.materiaux[0]["actif"] = False
        self.assertEqual(ex.problemes_affectations(d, {2: {20}}, None, True), [])

    def test_recette_incompatible_refusee_avant_composition(self):
        with TemporaryDirectory() as dossier:
            projet = Path(dossier) / "cas.shm"
            m = solide(20)
            s = fm.SelectionNommee("Appui", [fm.FaceRetenue(1)])
            calcul = ca.Calcul(provisoire=True)
            d = dc.Definitions()
            ex.generer(projet, m, {2: "Bloc"}, [s], d, None, calcul, ex.empreintes(projet))
            avant = ex.empreintes(projet)
            groupe = rk.GroupeContact("peau", "/SURF/PART/EXT")
            recette = rk.Contact(nom="Recette", groupes=[groupe])
            ressources = SimpleNamespace(catalogue=object(), materiaux=(),
                                        contacts=SimpleNamespace(contacts=[recette]))
            d.contacts = [dc.contact("Contact A", "Recette", {groupe.role: [2]})]
            with patch.object(dc, "composer") as composer:
                with self.assertRaisesRegex(ValueError, "651"):
                    ex.generer(projet, m, {2: "Bloc"}, [s], d, ressources, calcul, avant)
                composer.assert_not_called()
            self.assertEqual(ex.empreintes(projet), avant)

    def test_volume_non_maille(self):
        d = dc.Definitions(conditions=[dc.condition(dc.BCS, "Appui", pieces=[7], ddl=[True]*6)])
        motifs = ex.problemes_affectations(d, {2: {4}}, None)
        self.assertEqual(len(motifs), 2)
        self.assertIn("Appui", motifs[1])
        self.assertIn("7", motifs[1])

    def test_bilan_cao_actualise_apres_remaillage(self):
        from types import MethodType
        try:
            from bureau.hub_gui_definitions import BrancheModele
        except ModuleNotFoundError as erreur:
            if erreur.name == "PySide6":
                self.skipTest("PySide6 absent")
            raise
        groupe = rk.GroupeContact("peau", "/SURF/PART/EXT")
        recette = rk.Contact(nom="Recette", groupes=[groupe])
        ressources = SimpleNamespace(catalogue=object(), materiaux=(),
                                    contacts=SimpleNamespace(contacts=[recette]))
        d = dc.Definitions(contacts=[dc.contact("Contact A", "Recette", {groupe.role: [2]})])
        modele = SimpleNamespace(selections=[], calcul=ca.Calcul(provisoire=True), problemes_identites=lambda: [],
                                 problemes_maillage=lambda: [])
        o = SimpleNamespace(modele=modele, maillage=solide(20), chemin_maillage=Path("cas.inp"))
        o.empreinte_maillage = o.maillage.empreinte()
        b = SimpleNamespace(onglet=o, definitions=d, ressources=lambda: ressources,
                            _pieces=lambda: {2: "Bloc"}, _noms_selections=lambda: [])
        for nom in ("_analyse_maillage", "problemes", "problemes_export"):
            setattr(b, nom, MethodType(getattr(BrancheModele, nom), b))
        with patch.object(ex, "controler", wraps=ex.controler) as controler:
            self.assertIn("651", "\n".join(b.problemes_export()))
            self.assertIn("651", "\n".join(b.problemes_export()))
            self.assertEqual(controler.call_count, 1)
            o.maillage = solide(8)
            o.empreinte_maillage = o.maillage.empreinte()
            self.assertEqual(b.problemes_export(), [])
            self.assertEqual(controler.call_count, 2)
