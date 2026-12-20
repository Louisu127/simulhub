# -*- coding: utf-8 -*-
"""SimulHub — test_hub_proprietes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-20)

PS1–PS4 Affectations, format des champs et refus avant écriture.
DC15 Persistance et validation des paramètres locaux, sans Qt ni catalogue externe.
"""
import unittest
from types import SimpleNamespace

import numpy as np

from mailleur import hub_definitions_cao as dc, hub_proprietes as hp

__version__ = "1.0"


class Proprietes(unittest.TestCase):
    def test_defauts_et_colonnes_des_cinq_solides(self):
        for k in (4, 6, 8, 10, 20):
            with self.subTest(k=k):
                lignes = hp.lignes_solide(2, "Essai", {k})
                self.assertEqual(lignes[:2], ["/PROP/SOLID/2", "Essai"])
                self.assertEqual(list(map(len, lignes[3:])), [100, 100, 100, 30])
                choix = [lignes[3][i:i+10].strip() for i in range(0, 80, 10)]
                attendu = [16, -1, "", 0, 0, 333, 0, -1] if k == 20 else [24, -1, "", -1, 2, 0, 3, -1]
                self.assertEqual(choix, list(map(str, attendu)))
                self.assertEqual(float(lignes[3][80:]), .1)
                self.assertEqual(list(map(float, lignes[4].split())), [1.1, .05, 0, 0, 0])
                self.assertEqual(list(map(float, lignes[5].split())), [0, .01, 100, 100, .01])
                self.assertEqual(int(lignes[6]), int(k != 20))

    def test_formulations_et_seuils(self):
        for code in hp.FORMULATIONS:
            with self.subTest(code=code):
                reglages = dict(Isolid=code, h="0,07", Inpts=222, Vdef_min=0, Vdef_max=0, COL_min=.4)
                lignes = hp.lignes_solide(1, "Bloc", {20 if code == 16 else 8}, reglages)
                self.assertEqual(int(lignes[3][:10]), code or 24)
                self.assertEqual(int(lignes[3][50:60]), 222 if code in (14, 16) else 0)
                self.assertEqual(float(lignes[4][40:60]), .07 if code in (1, 2) else 0)
                self.assertEqual(list(map(float, lignes[5].split())), [0, 0, 0, 100, .4])
        ligne = hp.lignes_solide(1, "Tétra", {4, 10}, dict(Itetra4=1000, Itetra10=1000))[3]
        self.assertEqual((int(ligne[40:50]), int(ligne[60:70])), (1000, 1000))

    def test_types_et_affectations(self):
        maillage = SimpleNamespace(elements_types=np.array([8, 10, 4, 20]), elements_pieces=np.array([1, 1, 1, 2]))
        types = hp.types_par_piece(maillage)
        self.assertEqual(types, {1: {4, 8, 10}, 2: {20}})
        a = hp.propriete("Solide", [2, 1, 2])
        b = hp.propriete("Copie", [1], actif=False)
        self.assertFalse(hp.problemes([a, b], {1, 2}, types))
        b["actif"] = True
        self.assertIn("Solide", hp.problemes([a, b])[0])
        self.assertTrue(hp.problemes([a], {1}))
        self.assertTrue(hp.problemes([a], {1, 2}, {1: {8}}))
        self.assertTrue(hp.problemes([hp.propriete("/END", [1])]))
        self.assertTrue(hp.problemes([hp.propriete("Vide")]))

    def test_refus_topologies_et_valeurs(self):
        for types, code in (({8}, 16), ({4}, 24), ({20}, 14), ({20, 8}, 0), (set(), 0)):
            with self.subTest(types=types, code=code), self.assertRaises(hp.ErreurPropriete):
                hp.verifier(dict(Isolid=code), types)
        for r in (dict(Isolid=99), dict(Isolid=True), dict(h=[]), dict(qa="nan"), dict(dn="-1"),
                  dict(qb="1e400"), dict(Isolid=2, h=.15), dict(Isolid=1, h=0), dict(Vdef_min=1),
                  dict(Vdef_max=.9), dict(ASP_max=.5), dict(COL_min=2), dict(autre=0)):
            with self.subTest(r=r), self.assertRaises(hp.ErreurPropriete):
                hp.verifier(r)

    def test_persistance_et_copie_independante(self):
        ancien = dc.Definitions.de_dict({"materiaux": [{"nom": "A", "materiau": "Acier"}]})
        self.assertEqual(ancien.materiaux[0]["parametres"], {})
        self.assertEqual(ancien.nom_libre("proprietes"), "Propriété 1")
        ancien.proprietes.append(hp.propriete("Propriété 1", [1]))
        ancien.contacts.append(dc.contact("C", parametres={"jeu": dict(valeur="0,2", unite="mm")}))
        sauvegarde = ancien.en_dict()
        relu = dc.Definitions.de_dict(sauvegarde)
        self.assertEqual(relu.en_dict(), sauvegarde)
        relu.proprietes[0]["reglages"]["qa"] = "0"
        relu.contacts[0]["parametres"]["jeu"]["valeur"] = "2"
        self.assertEqual(ancien.en_dict(), sauvegarde)
        self.assertNotEqual(relu.en_dict(), sauvegarde)
        for contenu in ({"proprietes": [dict(nom="P", reglages=dict(Inpts=12))]},
                        {"materiaux": [dict(nom="M", exclusions="x")]},
                        {"contacts": [dict(nom="C", parametres={"jeu": "0"})]}):
            with self.assertRaises(dc.ErreurDefinitions):
                dc.Definitions.de_dict(contenu)

    def test_controle_des_scalaires(self):
        specs = {"mode": SimpleNamespace(unite="-", type="entier", libelle="Mode")}
        for cle, valeur, unite in (("x", "2", "-"), ("mode", "2", "m"), ("mode", "1.5", "-"),
                                   ("mode", "inf", "-")):
            with self.subTest(cle=cle, valeur=valeur), self.assertRaises(dc.ErreurDefinitions):
                dc.valeurs_locales({cle: dict(valeur=valeur, unite=unite)}, specs)
        self.assertEqual(dc.valeurs_locales({"mode": dict(valeur="2", unite="-")}, specs), {"mode": 2})
