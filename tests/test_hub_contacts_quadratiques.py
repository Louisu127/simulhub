"""Contrôles du moteur de recettes : groupes d'éléments et compatibilité."""
import configparser
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from radcoeur import rad_contacts as rk, rad_config as rc, rad_edition as ed
from radcoeur.rad_cartes import Carte, Catalogue, Gabarit, ListeCellules, analyser_format, nommer_champs
from radcoeur.rad_unites import systeme


def gabarit(fmt, noms):
    return Gabarit(format=fmt, champs=nommer_champs(analyser_format(fmt), noms, ""))


def catalogue():
    cat = Catalogue(version="essai", racine=None)
    titre = gabarit("%-100s", ["TITLE"])
    liste = ListeCellules(nom="ids", compteur="", champ=gabarit("%10d", ["ids"]).champs[0], largeur_ligne=100)
    liens = gabarit("%10d%10d", ["grnod", "grbric"])
    for cle, famille, alias, gabarits, listes in (
        ("NODES", "SETS", "GRNOD_PART", (titre,), (liste,)),
        ("BRICKS", "SETS", "GRBRIC_PART", (titre,), (liste,)),
        ("TYPE16", "INTER", "TYPE16", (titre, liens), ()),
    ):
        carte = Carte(cle=cle, famille=famille, alias=(alias,), gabarits=gabarits, listes=listes)
        cat.cartes[cle] = carte
        cat._par_alias[alias] = carte
        cat._par_famille[(famille, alias)] = carte
    return cat


def recette():
    noeuds = rk.GroupeContact("a", "/GRNOD/PART")
    solides = rk.GroupeContact("b", "/GRBRIC/PART")
    return rk.Contact(nom="Contact de démonstration - Quadratique",
                      roles=[rk.Role("a", "Bloc A"), rk.Role("b", "Bloc B")],
                      groupes=[noeuds, solides], interfaces=[
                          rk.InterfaceContact("Glissement", "/INTER/LAGMUL/TYPE16", [
                              rk.LigneContact("%-100s", ("TITLE",), ["@titre"]),
                              rk.LigneContact("%10d%10d", ("grnod", "grbric"),
                                             ["@groupe:" + noeuds.nom, "@groupe:" + solides.nom]),
                          ])
                      ])


class ContactsQuadratiques(unittest.TestCase):
    def test_groupes_et_identifiants_independants(self):
        c = recette()
        rec = rk.recenser("/GRBRIC/BRIC/11\n/GRBRIC/PART/12\n/GRNOD/PART/11\n")
        a = rk.attribuer_ids(c, rec, 10, 10, 20, 10)
        self.assertEqual(a.groupes, {c.groupes[0].nom: 12, c.groupes[1].nom: 13})
        self.assertFalse(rk.conflits(c, a, rec))
        a.groupes[c.groupes[1].nom] = 11
        self.assertTrue(rk.conflits(c, a, rec))

    def test_composition_et_mot_cle_qualifie(self):
        c = recette()
        cat = catalogue()
        self.assertIn("LAGMUL/TYPE16", rk.alias_d_interfaces(cat))
        self.assertNotIn("TYPE16", rk.alias_d_interfaces(cat))
        a = rk.affectation_fictive(c, 100, 1000, 200, 3000)
        texte = rk.composer(c, cat, systeme("Mg", "mm", "s", origine="essai"), {}, a)
        self.assertIn("/GRBRIC/PART/3001", texte)
        self.assertIn("/INTER/LAGMUL/TYPE16/201", texte)
        self.assertEqual(texte.splitlines()[-1].split(), ["1001", "3001"])
        self.assertEqual(texte.split("/GRBRIC/PART/3001\n")[1].splitlines()[1].split(), ["2"])
        groupes, interfaces = ed.contacts_de_piece(texte, 2)
        self.assertEqual(len(groupes), 1)
        self.assertEqual(groupes[0].famille, "GRBRIC")
        self.assertEqual(len(interfaces), 1)

    def test_surfaces_avec_bric20_detectees(self):
        rec = rk.recenser("/BRIC20/2\n/BRICK/3\n/TETRA10/4\n/SHEL16/5\n")
        c = recette()
        for mot in ("/SURF/PART/EXT", "/SURF/PART/ALL", "/SURF/PART"):
            c.groupes[1].mot_cle = mot
            self.assertIn("651", rk.controler_surfaces_maillage(c, {"b": [2, 5]}, rec)[0])
            self.assertFalse(rk.controler_surfaces_maillage(c, {"b": [3, 4]}, rec))
        c.groupes[1].mot_cle = "/GRBRIC/PART"
        self.assertFalse(rk.controler_surfaces_maillage(c, {"b": [2]}, rec))

    def test_insertion_refuse_avant_composition(self):
        c = recette()
        c.groupes[1].mot_cle = "/SURF/PART/EXT"
        modele = SimpleNamespace(texte_modifie=lambda attente: "/PART/1\nA\n/PART/2\nB\n/BRIC20/2\n")
        with patch.object(ed.rad_unites, "lire_begin", return_value=None):
            with self.assertRaisesRegex(ed.ErreurEdition, "651"):
                ed.composer_contact(modele, [], catalogue(), {}, None, c, {"a": [1], "b": [2]})

    def test_configuration_ancienne_et_nouvelle(self):
        config = configparser.ConfigParser()
        config.read_string("[contacts]\nbase_id_surf=100\nbase_id_grnod=1000\n"
                           "base_id_inter=200\nmots_cles_groupes=/SURF/PART/EXT\n")
        c, _ = rc._lire_contacts(config, {}, {})
        self.assertIn("/GRBRIC/PART", c.mots_cles_groupes)
        self.assertIsNone(c.base_id_grbric)
        config["contacts"]["base_id_grbric"] = "3000"
        c, _ = rc._lire_contacts(config, {}, {})
        self.assertEqual(c.base_id_grbric, 3000)

    def test_grbric_bric_interdit_dans_une_recette(self):
        c = recette()
        c.groupes[1].mot_cle = "/GRBRIC/BRIC"
        self.assertTrue(any("seul /GRBRIC/PART" in m for m in rk.controler_structure(c, {})))


if __name__ == "__main__":
    unittest.main()
