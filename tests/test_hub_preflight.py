# -*- coding: utf-8 -*-
"""SimulHub — vérification préalable ER2 — VERSION : 1.2 (2026-12-22 : contrôle des matériaux) ; 1.1 (2026-12-21 : intégration du préprocesseur) ; 1.0 (2026-12-21).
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
from radcoeur import rad_contacts as rk, rad_materiaux as rm, rad_unites as ru
from radcoeur.rad_cartes import Carte, Catalogue, Gabarit, analyser_format, nommer_champs
from test_hub_export_rad import solide

__version__ = "1.2"


class Preflight(unittest.TestCase):
    def ressources_materiau(self):
        def g(fmt, noms):
            return Gabarit(format=fmt, champs=nommer_champs(analyser_format(fmt), noms))
        # Mêmes champs LAW1 et BEGIN que les gabarits de référence RadEdit.
        elast = Carte(cle="MAT_ELAST", alias=("ELAST", "LAW1"), famille="MAT", gabarits=(
            g("%-100s", ["TITLE"]), g("%20lg", ["MAT_RHO"]), g("%20lg%20lg", ["MAT_E", "MAT_NU"])))
        begin = Carte(cle="BEGIN", alias=("BEGIN",), famille="CARDS", gabarits=(
            g("%-100s", ["RUNNAME"]), g("%10d", ["INVERS"]),
            g("%20s%20s%20s", ["mass_inputunit_code", "length_inputunit_code", "time_inputunit_code"]),
            g("%20s%20s%20s", ["mass_workunit_code", "length_workunit_code", "time_workunit_code"])))
        cat = Catalogue(version="radioss2026", racine=None)
        for carte in (elast, begin):
            cat.cartes[carte.cle] = carte
            for alias in carte.alias:
                cat._par_alias[alias] = carte
                cat._par_famille[(carte.famille, alias)] = carte
        mat = rm.Materiau("Acier essai", "elasto_plastique", valeurs={
            "masse_volumique": rm.Valeur(7850, "kg/m3"),
            "module_young": rm.Valeur(210, "GPa"),
            "coefficient_poisson": rm.Valeur(.3, "-")})
        return SimpleNamespace(catalogue=cat, schema=rm.charger_schema(), materiaux=[mat], contacts=None)

    def test_composition_materiau_et_bilan(self):
        r = self.ressources_materiau()
        m = dc.materiau("Affectation A", r.materiaux[0].nom, "elastique", [2],
                        parametres={"module_young": {"valeur": "123", "unite": "GPa"}})
        d = dc.Definitions(materiaux=[m])
        self.assertEqual(ex.problemes_affectations(d, {2: {4}}, r), [])
        with TemporaryDirectory() as dossier:
            projet = Path(dossier) / "cas.shm"
            calcul = ca.Calcul()
            resultat = ex.generer(projet, solide(), {2: "Bloc"}, [], d, r, calcul, ex.empreintes(projet))
            # ER3 : /BEGIN annonce la version du catalogue qui a donné les cartes.
            entete = resultat.copie.read_text(encoding="latin-1").split("/BEGIN\n")[1].splitlines()
            self.assertEqual(entete[1].split(), ["2026", "0"])
            lignes = resultat.copie.read_text(encoding="latin-1").split("/MAT/ELAST/2\n")[1]
            donnees = [x for x in lignes.splitlines() if not x.startswith("#")]
            self.assertAlmostEqual(float(donnees[1][:20]), 7.85e-9)
            self.assertEqual(float(donnees[2][:20]), 123000)
            self.assertEqual(float(donnees[2][20:40]), .3)
            self.assertTrue(resultat.moteur.exists())
            avant = ex.empreintes(projet)
            for modifications, motif in (
                ({"loi": "johnson_cook"}, "obligatoires"),
                ({"loi": "mooney_rivlin", "parametres": {}}, "type"),
                ({"rupture": "biquad"}, "ne s'applique pas"),
                ({"parametres": {"module_young": {"valeur": "123", "unite": "mm"}}}, "unité"),
            ):
                with self.subTest(modifications=modifications):
                    d.materiaux = [{**m, **modifications}]
                    motifs = ex.problemes_affectations(d, {2: {4}}, r)
                    self.assertEqual(len(motifs), 1)
                    self.assertIn("Affectation A", motifs[0])
                    self.assertIn(motif, motifs[0])
                    with self.assertRaises(dc.ErreurDefinitions):
                        ex.generer(projet, solide(), {2: "Bloc"}, [], d, r, calcul, avant)
                    self.assertEqual(ex.empreintes(projet), avant)
            self.assertEqual(r.materiaux[0].valeurs["module_young"], rm.Valeur(210, "GPa"))

    def test_champ_cfg_absent_et_materiau_inactif(self):
        r = self.ressources_materiau()
        d = dc.Definitions(materiaux=[dc.materiau("A", r.materiaux[0].nom, "elastique", [2])])
        r.catalogue._par_famille.clear()
        r.catalogue._par_alias.clear()
        self.assertIn("/MAT/ELAST", ex.problemes_affectations(d, {2: {4}}, r)[0])
        d.materiaux[0]["actif"] = False
        self.assertEqual(ex.problemes_affectations(d, {2: {4}}, r, True), [])

    def test_refus_non_fini(self):
        r = self.ressources_materiau()
        d = dc.Definitions(materiaux=[dc.materiau("A", r.materiaux[0].nom, "elastique", [2])])
        for valeur in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(valeur=valeur):
                r.materiaux[0].valeurs["module_young"] = rm.Valeur(valeur, "GPa")
                self.assertIn("non finie", ex.problemes_affectations(d, {2: {4}}, r)[0])
                self.assertIn("non finie", rm.controler_valeur(r.schema, "bq_m_flag", valeur))
                self.assertIn("non finie", rm.controler_points([(0, 0), (1, valeur)], "Courbe"))
                self.assertIn("non finie", rm.controler_points([(0, 0), (valeur, 1)], "Courbe"))
                for type_champ in ("entier", "reel"):
                    with self.assertRaisesRegex(ru.ErreurUnites, "non finie"):
                        ru.formater_nombre(valeur, type_champ, 20, "Test")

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
        o.geometrie = SimpleNamespace(faces={})
        b._recettes = lambda: [recette]
        for nom in ("_analyse_maillage", "problemes", "problemes_export", "_interactions"):
            setattr(b, nom, MethodType(getattr(BrancheModele, nom), b))
        with patch.object(ex, "controler", wraps=ex.controler) as controler:
            self.assertIn("651", "\n".join(b.problemes_export()))
            self.assertIn("651", "\n".join(b.problemes_export()))
            self.assertEqual(controler.call_count, 1)
            o.maillage = solide(8)
            o.empreinte_maillage = o.maillage.empreinte()
            self.assertEqual(b.problemes_export(), [])
            self.assertEqual(controler.call_count, 2)
