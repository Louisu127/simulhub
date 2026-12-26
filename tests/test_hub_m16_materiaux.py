# -*- coding: utf-8 -*-
"""SimulHub — M16.1–2 — VERSION : 1.1 (2026-12-26).

M14 : capacité inconnue par défaut, schémas anciens et fichiers RAD
inchangés ; unités à dimensions distinctes. Aucun solveur nécessaire.
"""
import copy
from dataclasses import replace
from pathlib import Path
import tempfile
import tomllib
import unittest

from radcoeur import rad_materiaux as rm
from radcoeur.rad_cartes import Carte, Catalogue, Gabarit, analyser_format, nommer_champs
from radcoeur.rad_unites import convertir, systeme

__version__ = "1.1"


def _catalogue_elastique():
    def g(fmt, noms):
        return Gabarit(format=fmt, commentaire="", champs=nommer_champs(analyser_format(fmt), noms, ""))
    cat = Catalogue(version="radioss2026", racine=None)
    carte = Carte(cle="MAT_ELAST", alias=("ELAST", "LAW1"), famille="MAT",
                  gabarits=(g("%-100s", ["TITLE"]), g("%20lg", ["MAT_RHO"]),
                            g("%20lg%20lg", ["MAT_E", "MAT_NU"])))
    cat.cartes[carte.cle] = carte
    for alias in carte.alias:
        cat._par_alias[alias] = carte
    return cat


class CapacitesMateriaux(unittest.TestCase):
    def setUp(self):
        self.brut = tomllib.loads(rm.chemin_schema_par_defaut().read_text(encoding="utf-8"))
        self.schema = rm.valider_schema(self.brut)

    def test_lois_historiques_et_filtre_explicite(self):
        lois = self.schema.modeles_du_genre("loi")
        self.assertEqual(len(lois), 16)
        self.assertEqual(lois, self.schema.modeles_du_genre("loi", formulation="lagrangienne"))
        for formulation in ("ale", "eulerienne", "sph"):
            self.assertEqual([], self.schema.modeles_du_genre("loi", formulation=formulation))
            self.assertTrue(all(m.capacites.compatibilite(formulation) == "inconnue" for m in lois))
        self.assertEqual(self.schema.modeles_du_genre("loi", "mousse"),
                         self.schema.modeles_du_genre("loi", "mousse", formulation="lagrangienne"))

    def test_ancien_schema_sans_capacites(self):
        ancien = copy.deepcopy(self.brut)
        for modele in ancien["modeles"].values():
            modele.pop("capacites", None)
        precedent = rm.valider_schema(ancien)
        self.assertEqual([], precedent.modeles_du_genre("loi", formulation="lagrangienne"))
        for nom, modele in self.schema.modeles.items():
            self.assertEqual(replace(modele, capacites=rm.CapacitesModele()), precedent.modeles[nom])
        self.assertEqual(list(self.schema.modeles), list(precedent.modeles))

    def test_etats_distincts_et_eos_documentaire(self):
        self.brut["modeles"]["elastique"]["capacites"] = {
            "formulations": {"lagrangienne": "compatible", "ale": "incompatible"},
            "equation_etat": "separee", "source": "fixture déclarative, aucun support réel affirmé",
        }
        schema = rm.valider_schema(self.brut)
        c = schema.modeles["elastique"].capacites
        self.assertEqual("incompatible", c.compatibilite("ale"))
        self.assertEqual("inconnue", c.compatibilite("sph"))
        self.assertEqual("separee", c.equation_etat)
        self.assertFalse(schema.modeles_du_genre("loi", formulation="ale"))
        with self.assertRaises(ValueError):
            c.compatibilite("typo")
        with self.assertRaises(ValueError):
            schema.modeles_du_genre("loi", formulation="typo")
        with self.assertRaises(ValueError):
            schema.modeles_du_genre("rupture", formulation="ale")

    def test_declarations_incoherentes_refusees(self):
        for cap in ([], {"formulations": []},
                    {"formulations": {"ale": True}},
                    {"formulations": {"tetras": "compatible"}, "source": "fixture"},
                    {"formulations": {"ale": "compatible"}},
                    {"equation_etat": "separee"},
                    {"equation_etat": "typo"}, {"source": 2}, {"typo": 1}):
            with self.subTest(cap=cap):
                brut = copy.deepcopy(self.brut)
                brut["modeles"]["elastique"]["capacites"] = cap
                with self.assertRaisesRegex(rm.ErreurMateriaux, "capacités"):
                    rm.valider_schema(brut)

    def test_capacites_reservees_aux_lois(self):
        self.brut["modeles"]["biquad"]["capacites"] = {"source": "fixture"}
        with self.assertRaisesRegex(rm.ErreurMateriaux, "réservées"):
            rm.valider_schema(self.brut)

    def test_unites_thermiques_et_energie(self):
        for source, cible in (("kJ/kg", "J/kg"), ("kJ/(kg.K)", "J/(kg.K)")):
            self.assertEqual(1250., rm.valeur_dans_unite(self.schema, rm.Valeur(1.25, source), cible))
        for source, cible in (("J/kg", "J/(kg.K)"), ("K", "1/K"), ("-", "1/K")):
            with self.assertRaises(rm.ErreurMateriaux):
                rm.valeur_dans_unite(self.schema, rm.Valeur(1., source), cible)
        for symbole, exposants in (("W/(m.K)", (1, 1, -3)), ("J/(kg.K)", (0, 2, -2)),
                                   ("1/K", (0, 0, 0)), ("J/kg", (0, 2, -2))):
            self.assertEqual(exposants, self.schema.unites[symbole].exposants)
            self.assertEqual(1., convertir(1., self.schema.unites[symbole].facteur, exposants,
                                         systeme("kg", "m", "s")))

    def test_bibliotheque_inchangee_formats_4_et_5(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "bibliotheque.json"
            for profil in ({}, {"loi": "elastique"}):
                m = rm.Materiau("Acier d'essai", type="elasto_plastique", profil=profil,
                                valeurs={"masse_volumique": rm.Valeur(7850., "kg/m3")})
                rm.enregistrer_bibliotheque([m], chemin)
                avant = chemin.read_bytes()
                lus, avertissement = rm.charger_bibliotheque(self.schema, chemin)
                self.assertFalse(avertissement)
                self.assertEqual([m], lus)
                rm.enregistrer_bibliotheque(lus, chemin)
                self.assertEqual(avant, chemin.read_bytes())
                self.assertNotIn(b"capacites", avant)

    def test_composition_elastique_identique(self):
        ancien = copy.deepcopy(self.brut)
        for modele in ancien["modeles"].values():
            modele.pop("capacites", None)
        precedent = rm.valider_schema(ancien)
        m = rm.Materiau("Acier d'essai", type="elasto_plastique", valeurs={
            "masse_volumique": rm.Valeur(7850., "kg/m3"),
            "module_young": rm.Valeur(210., "GPa"),
            "coefficient_poisson": rm.Valeur(.3, "-")})
        for unites in (systeme("kg", "m", "s"), systeme("Mg", "mm", "s")):
            a = rm.composer_insertion(precedent, _catalogue_elastique(), m, "elastique", unites, 1)
            b = rm.composer_insertion(self.schema, _catalogue_elastique(), m, "elastique", unites, 1)
            self.assertEqual(a, b)


class DonneesThermiques(unittest.TestCase):
    def setUp(self):
        self.brut = tomllib.loads(rm.chemin_schema_par_defaut().read_text(encoding="utf-8"))
        self.schema = rm.valider_schema(self.brut)
        self.noms = {"capacite_thermique_massique", "conductivite_thermique",
                     "dilatation_thermique"}

    def test_groupe_commun_hors_profil(self):
        self.assertEqual(self.noms, self.schema.elements_documentaires())
        for type_ in ("", *self.schema.types):
            groupes = self.schema.groupes_du_type(type_)
            self.assertTrue(any(g.documentaire and set(g.elements) == self.noms
                                for g in groupes))
        for modele in self.schema.modeles.values():
            self.assertFalse(modele.elements() & self.noms)

    def test_schema_refuse_composition_documentaire(self):
        self.brut["modeles"]["elastique"]["lignes"].append(
            {"reperes": ["CHAMP_TEST"], "valeurs": {"CHAMP_TEST": "conductivite_thermique"}})
        with self.assertRaisesRegex(rm.ErreurMateriaux, "documentaires"):
            rm.valider_schema(self.brut)

    def test_minimums(self):
        for nom, nombre, valide in (
            ("capacite_thermique_massique", 0., False),
            ("capacite_thermique_massique", 1., True),
            ("conductivite_thermique", -1., False),
            ("conductivite_thermique", 0., True),
            ("dilatation_thermique", -1e-6, True),
            ("dilatation_thermique", float("inf"), False),
        ):
            with self.subTest(nom=nom, nombre=nombre):
                self.assertEqual(not rm.controler_valeur(self.schema, nom, nombre), valide)

    def test_minimum_schema_invalide(self):
        for modifications in ({"minimum": True}, {"minimum": float("inf")},
                              {"minimum_exclu": "oui"}, {"minimum": None, "minimum_exclu": True}):
            with self.subTest(modifications=modifications):
                brut = copy.deepcopy(self.brut)
                brut["parametres"]["capacite_thermique_massique"].update(modifications)
                with self.assertRaises(rm.ErreurMateriaux):
                    rm.valider_schema(brut)

    def test_edition_qt(self):
        import os
        from types import SimpleNamespace
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest("PySide6 indisponible")
        from bureau.hub_bib_materiaux import BoiteBibliotheque

        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as dossier:
            f = Path(dossier) / "bib.json"
            m = rm.Materiau("Matériau d'essai", type="elasto_plastique",
                            profil={"loi": "elastique"})
            rm.enregistrer_bibliotheque([m], f)
            b = BoiteBibliotheque(None, SimpleNamespace(chemin_bibliotheque=f, schema=self.schema))
            try:
                b.guide.setChecked(True)
                indice = next(i for i, g in enumerate(self.schema.groupes) if g.documentaire)
                self.assertTrue(b.onglets.isTabVisible(indice))
                self.assertFalse(b.saisies["conductivite_thermique"].isHidden())
                self.assertNotIn("conductivite_thermique", b.requis)
                b.saisies["conductivite_thermique"].setText("-1")
                self.assertTrue(b.relire_formulaire())
                b.saisies["conductivite_thermique"].setText("45")
                self.assertFalse(b.relire_formulaire())
                self.assertEqual(b.materiaux[0].valeurs["conductivite_thermique"],
                                 rm.Valeur(45., "W/(m.K)"))
            finally:
                b.deleteLater()

    def test_import_export_et_composition(self):
        m = rm.Materiau("Matériau d'essai", type="elasto_plastique", profil={"loi": "elastique"},
                        valeurs={"masse_volumique": rm.Valeur(7850., "kg/m3"),
                                 "module_young": rm.Valeur(210., "GPa"),
                                 "coefficient_poisson": rm.Valeur(.3, "-")})
        enrichi = copy.deepcopy(m)
        enrichi.valeurs.update({"capacite_thermique_massique": rm.Valeur(.5, "kJ/(kg.K)"),
                               "conductivite_thermique": rm.Valeur(45., "W/(m.K)"),
                               "dilatation_thermique": rm.Valeur(1e-5, "1/K")})
        with tempfile.TemporaryDirectory() as dossier:
            f = Path(dossier) / "echange.json"
            rm.exporter([enrichi], f)
            e = rm.lire_echange(self.schema, f)
            self.assertFalse(e.avertissement)
            lu = e.materiaux[0]
            self.assertEqual(lu.valeurs["capacite_thermique_massique"], rm.Valeur(500., "J/(kg.K)"))
            self.assertEqual(set(lu.valeurs), set(enrichi.valeurs))
            for nom in self.noms - {"capacite_thermique_massique"}:
                self.assertEqual(lu.valeurs[nom], enrichi.valeurs[nom])
            bib = Path(dossier) / "bib.json"
            rm.enregistrer_bibliotheque([lu], bib)
            relus, avertissement = rm.charger_bibliotheque(self.schema, bib)
            self.assertFalse(avertissement)
            self.assertEqual(relus, [lu])
        for unites in (systeme("kg", "m", "s"), systeme("Mg", "mm", "s")):
            a = rm.composer_insertion(self.schema, _catalogue_elastique(), m, "elastique", unites, 1)
            b = rm.composer_insertion(self.schema, _catalogue_elastique(), lu, "elastique", unites, 1)
            self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
