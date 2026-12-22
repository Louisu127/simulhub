# -*- coding: utf-8 -*-
"""SimulHub — test_hub_modele_identites.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (migration des tailles) ; 1.2 (maillage par pièce) ; 1.1 (2026-12-20)
MF14 : scénarios de bout en bout, sans Qt ni Gmsh (unittest ou pytest)."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from mailleur import hub_fichier_modele as fm
from mailleur import hub_identite_cao as ic
from mailleur import hub_geometrie as hg
from mailleur import hub_definitions_cao as dc
from mailleur import hub_lanceur as hl
from mailleur import ouvrier_gmsh as og
from mailleur import hub_proprietes as hp

__version__ = "1.3"


def geometrie(tags=(1, 2), positions=(0, 10), noms=("A", "B")):
    points, triangles, faces_tags, faces, pieces = [], [], [], {}, {}
    for tag, x, nom in zip(tags, positions, noms):
        i = len(points)
        points += [(x, 0, 0), (x + 1, 0, 0), (x, 1, 0)]
        triangles.append((i, i + 1, i + 2))
        faces_tags.append(tag + 100)
        faces[tag + 100] = hg.FaceCAO(tag + 100, "Plane", (tag,))
        pieces[tag] = hg.PieceCAO(tag, nom, (tag + 100,))
    return hg.Geometrie(points=np.array(points, float).reshape(-1, 3),
                        triangles=np.array(triangles, int).reshape(-1, 3),
                        faces_triangles=np.array(faces_tags, int), faces=faces,
                        pieces=pieces, version_gmsh="essai")


class Identites(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cao = Path(self.temp.name) / "piece.step"
        self.cao.write_text("avant")
        self.shm = self.cao.with_suffix(".shm")
        self.modele = fm.nouveau(self.shm, self.cao)
        self.g = geometrie()

    def definir(self):
        self.modele.ajouter_selection("Appui", [], pieces=[fm.piece_retenue(self.g, 1)])
        self.modele.definitions = dc.Definitions(
            proprietes=[hp.propriete("Solide", [1], {"qa": "1,23"})],
            materiaux=[dc.materiau("Acier", "S355", pieces=[1])],
            conditions=[dc.condition(dc.BCS, "Fixe", pieces=[2], ddl=[True]*6)],
            contacts=[dc.contact("Contact", "recette", {"maitre":[1], "esclave":[2]})],
        ).en_dict()

    def test_permutation_reglages_maillage(self):
        from mailleur.hub_maillage_cao import ReglagesMaillage
        fm.recaler(self.modele, self.g)
        r = ReglagesMaillage.pour_geometrie(self.g, {"taille": 3, "taille_min": .1})
        taille_piece_2 = r.par_piece[2]["taille"]
        r.par_piece[1]["taille"] = 7
        self.modele.maillage = r.en_dict()
        fm.ecrire(self.modele)
        brut = json.loads(self.shm.read_text())
        self.assertEqual(brut["version_format"], 7)
        self.assertEqual(brut["maillage"]["par_piece"][self.modele.identite_de_tag(1)["id"]]["taille"], 7)
        self.cao.write_text("apres")
        relu = fm.lire(self.shm)
        fm.recaler(relu, geometrie(tags=(2, 1)))
        self.assertEqual(relu.maillage["par_piece"]["2"]["taille"], 7)
        self.assertEqual(relu.maillage["par_piece"]["1"]["taille"], taille_piece_2)

    def test_formats_rotations_et_maillage_par_piece(self):
        from mailleur.hub_maillage_cao import ReglagesMaillage
        self.modele.definitions = dc.Definitions(
            references=[dc.reference("Pivot")],
            conditions=[dc.condition(dc.INIROT, "Omega", selection="Pivot",
                                      vitesse=("1", "", ""))]).en_dict()
        fm.ecrire(self.modele)
        self.assertEqual(json.loads(self.shm.read_text())["version_format"], 6)
        relu = fm.lire(self.shm)
        self.assertEqual(relu.definitions, self.modele.definitions)
        fm.recaler(relu, self.g)
        relu.maillage = ReglagesMaillage.pour_geometrie(self.g, {"taille": 3, "taille_min": .1}).en_dict()
        fm.ecrire(relu)
        self.assertEqual(json.loads(self.shm.read_text())["version_format"], 7)
        combine = fm.lire(self.shm)
        self.assertEqual(combine.definitions, relu.definitions)
        self.assertEqual(combine.maillage, relu.maillage)

    def test_permutation_et_persistance_uuid(self):
        fm.recaler(self.modele, self.g)
        self.definir()
        identifiant = self.modele.identite_de_tag(1)["id"]
        fm.ecrire(self.modele)
        brut = json.loads(self.shm.read_text())
        self.assertEqual(brut["version_format"], fm.FORMAT_IDENTITES)
        self.assertEqual(brut["definitions"]["materiaux"][0]["pieces"], [identifiant])
        self.assertEqual(brut["definitions"]["proprietes"][0]["pieces"], [identifiant])
        self.assertEqual(brut["selections"][0]["pieces"][0]["piece"], identifiant)

        self.cao.write_text("apres")
        self.modele = fm.lire(self.shm)
        fm.recaler(self.modele, geometrie(tags=(2, 1)))
        self.assertEqual(self.modele.identite_de_tag(2)["id"], identifiant)
        self.assertEqual(self.modele.selection("Appui").volumes(), [2])
        d = self.modele.definitions
        self.assertEqual(d["proprietes"][0]["pieces"], [2])
        self.assertEqual(d["proprietes"][0]["reglages"]["qa"], "1,23")
        self.assertEqual(d["materiaux"][0]["pieces"], [2])
        self.assertEqual(d["conditions"][0]["pieces"], [1])
        self.assertEqual(d["contacts"][0]["roles"], {"maitre":[2], "esclave":[1]})
        fm.ecrire(self.modele)
        relu = fm.lire(self.shm)
        self.assertTrue(fm.recaler(relu, geometrie(tags=(2, 1))).vide())
        self.assertEqual(relu.definitions, d)

    def test_disparition_tag_reutilise_et_reouverture(self):
        fm.recaler(self.modele, self.g)
        self.definir()
        identifiant = self.modele.identite_de_tag(1)["id"]
        self.cao.write_text("modif")
        autre = geometrie(positions=(5, 10))  # même nom et tag, autre position
        fm.recaler(self.modele, autre)
        orphelin = self.modele.definitions["materiaux"][0]["pieces"][0]
        self.assertLess(orphelin, 0)
        self.assertEqual(self.modele.identite_de_tag(orphelin)["id"], identifiant)
        self.assertNotEqual(self.modele.identite_de_tag(1)["id"], identifiant)
        self.assertTrue(self.modele.problemes_identites())
        self.assertTrue(dc.Definitions.de_dict(self.modele.definitions).problemes({1, 2}, ["Appui"]))
        fm.ecrire(self.modele)
        relu = fm.lire(self.shm)
        fm.recaler(relu, autre)
        self.assertEqual(relu.selection("Appui").volumes(), [orphelin])
        self.assertEqual(relu.definitions["contacts"][0]["roles"]["maitre"], [orphelin])
        # Une réaffectation explicite ne nécessite pas de supprimer les autres définitions.
        relu.remplacer_faces(relu.selection("Appui"), [], pieces=[fm.piece_retenue(autre, 1)])
        self.assertEqual(relu.definitions["proprietes"][0]["pieces"], [orphelin])
        relu.definitions["proprietes"][0]["pieces"] = [1]
        relu.definitions["materiaux"][0]["pieces"] = [1]
        relu.definitions["contacts"][0]["roles"]["maitre"] = [1]
        self.assertFalse(relu.problemes_identites())
        self.assertFalse(dc.Definitions.de_dict(relu.definitions).problemes({1, 2}, ["Appui"]))
        fm.ecrire(relu)

    def test_ambiguite_et_import_identique(self):
        g = geometrie(positions=(0, 0), noms=("A", "A"))
        fm.recaler(self.modele, g)
        ancien = self.modele.identite_de_tag(1)["id"]
        self.definir()
        self.assertTrue(fm.recaler(self.modele, g).vide())
        self.assertEqual(self.modele.identite_de_tag(1)["id"], ancien)
        self.cao.write_text("change")
        resultat = fm.recaler(self.modele, g)
        self.assertTrue(any("ambiguë" in r for r in resultat.remarques))
        self.assertLess(self.modele.selection("Appui").volumes()[0], 0)
        self.assertTrue(all(p < 0 for p in self.modele.definitions["conditions"][0]["pieces"]))

    def test_migration_v1_cao_inchangee(self):
        self.definir()
        fm.ecrire(self.modele)
        self.assertEqual(json.loads(self.shm.read_text())["version_format"], 1)
        relu = fm.lire(self.shm)
        fm.recaler(relu, self.g)
        self.assertEqual(relu.definitions["materiaux"][0]["pieces"], [1])
        fm.ecrire(relu)
        self.assertEqual(json.loads(self.shm.read_text())["version_format"], fm.FORMAT_IDENTITES)

    def test_migration_v1_cao_deja_modifiee(self):
        self.definir()
        fm.ecrire(self.modele)
        self.cao.write_text("apres")
        relu = fm.lire(self.shm)
        fm.recaler(relu, self.g)
        self.assertLess(relu.definitions["materiaux"][0]["pieces"][0], 0)
        self.assertLess(relu.selection("Appui").volumes()[0], 0)
        self.assertTrue(relu.problemes_identites())

    def test_uuid_inconnu_et_registre_duplique_refuses(self):
        fm.recaler(self.modele, self.g)
        self.definir()
        fm.ecrire(self.modele)
        brut = json.loads(self.shm.read_text())
        brut["definitions"]["materiaux"][0]["pieces"] = ["inconnu"]
        self.shm.write_text(json.dumps(brut))
        with self.assertRaises(fm.ErreurModele):
            fm.lire(self.shm)
        brut["identites_cao"]["pieces"].append(brut["identites_cao"]["pieces"][0])
        self.shm.write_text(json.dumps(brut))
        with self.assertRaises(fm.ErreurModele):
            fm.lire(self.shm)

    def test_source_et_cache_contenu(self):
        fm.recaler(self.modele, self.g)
        cache = hl.chemin_cache(self.cao)
        avant = self.cao.stat()
        self.cao.write_text("autre")
        os.utime(self.cao, ns=(avant.st_atime_ns, avant.st_mtime_ns))
        self.assertNotEqual(cache, hl.chemin_cache(self.cao))
        with self.assertRaises(fm.ErreurModele):
            fm.ecrire(self.modele)
        self.g.empreinte_source = self.modele.identites_empreinte
        with self.assertRaises(fm.ErreurModele):
            fm.recaler(self.modele, self.g)

    def test_signature_occ_cache_et_collision_boite(self):
        g = geometrie()
        avant = ic.signature_piece(g, 1)
        g.points[2] = (1, 1, 0)  # même boîte, même nombre de faces
        self.assertNotEqual(avant, ic.signature_piece(g, 1))
        g.pieces[1].signature_occ = "empreinte"
        avant = ic.signature_piece(g, 1)
        chemin = hg.ecrire(g, self.cao.with_suffix(".npz"))
        relu = hg.lire(chemin)
        self.assertEqual(relu.pieces[1].signature_occ, "empreinte")
        self.assertEqual(ic.signature_piece(relu, 1), avant)

    def test_controle_second_import(self):
        from types import SimpleNamespace
        modele = SimpleNamespace(getEntities=lambda dim: [(3, 1), (3, 2)],
                                 getBoundary=lambda *a, **k: [(2, 100)])
        gmsh = SimpleNamespace(model=modele)
        with patch.object(og, "signature_occ", side_effect=lambda g, tag, f: str(tag)):
            og.verifier_volumes_importes(gmsh, {"1": "1", "2": "2"})
            with self.assertRaises(RuntimeError):
                og.verifier_volumes_importes(gmsh, {"1": "2", "2": "1"})


if __name__ == "__main__":
    unittest.main()
