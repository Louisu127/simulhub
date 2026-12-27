# -*- coding: utf-8 -*-
"""SimulHub — catalogue documentaire et raccordements (sans Qt)."""
import json
import tempfile
import unittest
from pathlib import Path

from radcoeur import rad_materiaux as rm
from radcoeur.rad_cartes import Carte, Catalogue, Gabarit, analyser_format, nommer_champs
from radcoeur.rad_unites import systeme
from radcoeur.rad_cartes_preremplies import ErreurCartes, FicheCarte, enregistrer, filtrer, lire
from mailleur import hub_proprietes as hp


def carte(alias="ELAST", rho=7850, young=210e9, nu=0.3):
    return {"type": "materiau", "nom": "Élastique essai", "unites": {"masse": "kg", "longueur": "m", "temps": "s"},
            "texte": f"/MAT/{alias}/123\nÉlastique essai\n# RHO_I\n{rho:20g}\n"
                     f"# E nu\n{young:20g}{nu:20g}\n"}


def carte_solide(formulation=14):
    return {"type": "propriete", "nom": "Solide standard essai",
            "unites": {"masse": "kg", "longueur": "m", "temps": "s"},
            "texte": "\n".join(hp.lignes_solide(123, "Solide standard essai", {8},
                                                dict(Isolid=formulation, Ismstr=1)))}


class TestCartesPreremplies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = rm.charger_schema()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.chemin = Path(self.temp.name) / "cartes.json"

    def lire(self, *cartes, version=2):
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

    def test_bibliotheque_mixte(self):
        mat = carte()
        mat["description"] = "Données fictives"
        echange = self.lire(mat, carte_solide())
        self.assertEqual(echange.materiaux[0].description, "Données fictives")
        self.assertEqual(len(echange.materiaux), 1)
        self.assertEqual([c.type for c in lire(self.chemin)], ["materiau", "propriete"])
        proprietes = hp.lire_cartes_solides(self.chemin)
        self.assertEqual(len(proprietes), 1)
        prop = proprietes[0]
        self.assertEqual(prop["nom"], "Solide standard essai")
        self.assertEqual(prop["pieces"], [])
        self.assertEqual(prop["reglages"]["Ismstr"], 1)
        self.assertEqual(prop["reglages"]["Isolid"], 14)

    def test_recomposition_proprietes(self):
        for formulation in (14, 17, 24):
            with self.subTest(formulation=formulation):
                source = carte_solide(formulation)
                self.lire(source)
                prop = hp.lire_cartes_solides(self.chemin)[0]
                prop["pieces"] = [5]
                self.assertFalse(hp.problemes([prop], {5}, {5: {8}}))
                lignes = hp.lignes_solide(42, prop["nom"], {8}, prop["reglages"])
                self.assertEqual(lignes[0], "/PROP/SOLID/42")
                self.assertEqual(lignes[1:], source["texte"].splitlines()[1:])

    def test_filtrage_sans_cartes_compatibles(self):
        self.assertFalse(self.lire(carte_solide()).materiaux)
        self.lire(carte())
        self.assertFalse(hp.lire_cartes_solides(self.chemin))

    def test_propriete_non_raccordee_ne_bloque_pas_le_catalogue(self):
        prop = carte_solide()
        prop["texte"] = "\n".join(hp.lignes_solide(123, "Autre profil", {8},
                                                  dict(Isolid=14, Ismstr=4)))
        echange = self.lire(carte(), prop, carte_solide())
        self.assertEqual(len(echange.materiaux), 1)
        self.assertEqual(len(lire(self.chemin)), 3)
        self.assertEqual(len(hp.lire_cartes_solides(self.chemin)), 1)

    def test_type_et_entete_incoherents_documentaires(self):
        prop = carte_solide()
        prop["type"] = "materiau"
        self.assertFalse(self.lire(prop).materiaux)
        self.assertEqual(lire(self.chemin)[0].texte, prop["texte"])

    def test_types_non_raccordes_documentaires(self):
        c = carte()
        c["type"] = "contact"
        self.assertFalse(self.lire(c).materiaux)
        self.assertEqual(lire(self.chemin)[0].type, "contact")
        echange = self.lire(carte("LAW2"), carte())
        self.assertEqual(len(echange.materiaux), 1)
        self.assertTrue(echange.avertissement)
        self.assertEqual(len(lire(self.chemin)), 2)

    def test_cartes_multiples_et_champs_inconnus_documentaires(self):
        for suffixe in ("/END\n", "/MAT/ELAST/14\n", "42\n"):
            c = carte()
            c["texte"] += suffixe
            with self.subTest(suffixe=suffixe):
                self.assertEqual(len(self.lire(carte(), c).materiaux), 1)
                self.assertEqual(lire(self.chemin)[1].texte, c["texte"])
        c = carte()
        c["texte"] = c["texte"].replace(f"{7850:20g}", f"{7850:20g}{7850:20g}")
        self.assertFalse(self.lire(c).materiaux)

    def test_unites_documentaires(self):
        c = carte()
        c["unites"] = {}
        with self.assertRaises(rm.ErreurMateriaux):
            self.lire(c)
        c["unites"] = {"masse": "?", "longueur": "m", "temps": "s"}
        self.assertFalse(self.lire(c).materiaux)
        self.assertEqual(lire(self.chemin)[0].unites, c["unites"])

    def test_valeurs_documentaires(self):
        for valeurs in ({"rho": 0}, {"young": -1}, {"nu": 0.5},
                        {"young": float("inf")}, {"rho": float("nan")}):
            with self.subTest(valeurs=valeurs):
                doc = carte(**valeurs)
                self.assertFalse(self.lire(doc).materiaux)
                self.assertEqual(lire(self.chemin)[0].texte, doc["texte"])

    def test_refus_version(self):
        for version in (3, True, "2"):
            with self.subTest(version=version), self.assertRaises(rm.ErreurMateriaux):
                self.lire(carte(), version=version)

    def test_bibliotheque_vide(self):
        self.assertEqual(self.lire().materiaux, [])

    def test_catalogue_autonome_persistance_et_recherche(self):
        fiches = [
            FicheCarte("repere", "Repère documentaire", {"masse": "", "longueur": "", "temps": ""},
                       "# Exemple documentaire\r\nTexte libre\r\n", "Notice"),
            FicheCarte("nouvelle_famille", "Carte à compléter",
                       {"masse": "inconnue", "longueur": "?", "temps": ""}, "", "À classer"),
        ]
        enregistrer(fiches, self.chemin)
        self.assertEqual(lire(self.chemin), fiches)
        self.assertEqual(json.loads(self.chemin.read_text(encoding="utf-8"))["format_cartes"], 2)
        self.assertEqual(filtrer(fiches, famille="repere"), fiches[:1])
        self.assertEqual(filtrer(fiches, recherche="NOTICE"), fiches[:1])
        self.assertEqual(filtrer(fiches, recherche="à CLASSER"), fiches[1:])
        self.assertFalse(rm.lire_echange(self.schema, self.chemin).materiaux)
        self.assertFalse(hp.lire_cartes_solides(self.chemin))

    def test_nom_metadata_independant_du_titre(self):
        c = carte()
        c["nom"] = "Fiche utilisateur"
        echange = self.lire(c)
        self.assertEqual(echange.materiaux[0].nom, "Fiche utilisateur")
        self.assertEqual(lire(self.chemin)[0].texte, c["texte"])

    def test_migration_ancien_format(self):
        c = carte()
        c.pop("nom")
        self.lire(c, version=1)
        fiches = lire(self.chemin)
        self.assertEqual(fiches[0].nom, "Élastique essai")
        self.assertEqual(fiches[0].texte, c["texte"])
        enregistrer(fiches, self.chemin)
        self.assertEqual(lire(self.chemin), fiches)
        self.assertEqual(json.loads(self.chemin.read_text(encoding="utf-8"))["format_cartes"], 2)

    def test_metadata_invalide_n_ecrase_pas_le_catalogue(self):
        fiche = FicheCarte("materiau", "Fiche", {"masse": "kg", "longueur": "m", "temps": "s"}, "Texte")
        enregistrer([fiche], self.chemin)
        avant = self.chemin.read_bytes()
        with self.assertRaises(ErreurCartes):
            enregistrer([FicheCarte("", "Fiche", fiche.unites, fiche.texte)], self.chemin)
        self.assertEqual(self.chemin.read_bytes(), avant)

    def test_enregistrement_uniquement_catalogue(self):
        fiche = FicheCarte("repere", "Fiche", {"masse": "", "longueur": "", "temps": ""}, "Document")
        deck = self.chemin.with_suffix(".rad")
        deck.write_text("fichier existant", encoding="utf-8")
        with self.assertRaises(ErreurCartes):
            enregistrer([fiche], deck)
        self.assertEqual(deck.read_text(encoding="utf-8"), "fichier existant")
