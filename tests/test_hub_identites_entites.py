# -*- coding: utf-8 -*-
"""SimulHub — IC2/MF15/GT11 : identités persistantes des faces/sommets.
VERSION : 1.0 (2026-12-21). Sans Qt ni Gmsh, assemblages analytiques.
Les signatures OCC fictives isolent le protocole de réconciliation ; elles
ne valident pas les mesures OCC sur un vrai STEP.
"""
from pathlib import Path
import json
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from mailleur import hub_fichier_modele as fm, hub_geometrie as hg, hub_maillage_cao as mc
from mailleur import hub_identite_cao as ic, ouvrier_gmsh as og
from mailleur import hub_export_rad as ex, hub_calcul as ca, hub_definitions_cao as dc

__version__ = "1.0"


def geometrie(cao, faces=(1, 2), volumes=(1, 2), sommets=(10, 20), signatures=("meme-face", "meme-face"),
              pieces_signatures=("volume-a", "volume-b")):
    """Deux faces coïncidentes de pièces distinctes, deux sommets distincts
    à la même position. Les tags sont librement permutés entre imports.
    """
    return hg.Geometrie(points=np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]]*2, float),
        triangles=np.array([[0, 1, 2], [3, 4, 5]]), faces_triangles=np.array(faces),
        sommets=np.zeros((2, 3)), sommets_tags=np.array(sommets),
        faces={f: hg.FaceCAO(f, "Plane", (v,), signature_occ=s) for f, v, s in zip(faces, volumes, signatures)},
        pieces={v: hg.PieceCAO(v, nom, (f,), s) for v, f, nom, s in zip(volumes, faces, ("A", "B"), pieces_signatures)},
        sommets_faces={p: (f,) for p, f in zip(sommets, faces)},
        version_gmsh="essai", empreinte_source=fm.empreinte_fichier(cao))


class IdentitesEntites(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.cao = Path(dossier.name) / "assemblage.step"
        self.cao.write_text("version 1")
        self.shm = self.cao.with_suffix(".shm")
        self.m = fm.nouveau(self.shm, self.cao)
        self.g = geometrie(self.cao)
        fm.recaler(self.m, self.g)

    def selection(self, nom="Appui", f=1, p=10):
        return self.m.ajouter_selection(nom, [fm.face_retenue(self.g, f, self.m)],
                                       [fm.point_retenu(self.g, p, self.m)])

    def modifier(self, **kw):
        self.cao.write_text("version 2")
        return geometrie(self.cao, **kw)

    def test_faces_et_points_coincidents_restent_sur_leur_piece(self):
        s = self.selection()
        parent = s.faces[0].parents
        self.assertEqual(parent, s.points[0].parents)
        self.assertEqual(len(parent), 1)
        fm.ecrire(self.m)
        brut = json.loads(self.shm.read_text())
        self.assertEqual(brut["version_format"], 3)
        self.assertEqual(brut["selections"][0]["faces"][0]["parents"], list(parent))
        self.m = fm.lire(self.shm)
        g = self.modifier(faces=(2, 1), volumes=(2, 1), sommets=(20, 10))
        r = fm.recaler(self.m, g)
        s = self.m.selection("Appui")
        self.assertEqual(s.numeros(), [2])
        self.assertEqual(s.sommets(), [20])
        self.assertEqual(s.faces[0].parents, parent)
        self.assertFalse(s.a_reparer())
        self.assertEqual(r.renumerotees, [("Appui", 1, 2)])

    def test_face_reutilisee_et_parent_disparu_refuses(self):
        self.selection()
        fm.ecrire(self.m)
        g = self.modifier(signatures=("nouvelle-face", "meme-face"), pieces_signatures=("nouveau-a", "volume-b"))
        fm.recaler(self.m, g)
        s = self.m.selection("Appui")
        self.assertEqual(s.faces, [])
        self.assertEqual(s.points, [])
        self.assertEqual(s.faces_perdues[0].face, 1)
        self.assertEqual(s.points_perdus[0].sommet, 10)
        self.assertTrue(s.a_reparer())
        fm.ecrire(self.m)
        self.m = fm.lire(self.shm)
        # La réouverture ne doit pas oublier le défaut ni réattacher l'ancien tag.
        fm.recaler(self.m, g)
        s = self.m.selection("Appui")
        self.assertTrue(s.a_reparer())
        self.assertIn("1", s.detail_reparation())
        self.assertEqual(len(s.faces_perdues), 1)
        self.assertTrue(self.m.problemes_identites())
        self.m.remplacer_faces(s, [fm.face_retenue(g, 1, self.m)], [fm.point_retenu(g, 10, self.m)], [])
        self.assertFalse(s.a_reparer())
        self.assertFalse(s.faces_perdues or s.points_perdus)
        self.assertFalse(self.m.problemes_identites())

    def test_signature_face_independante_du_maillage_et_des_tags(self):
        f = fm.face_retenue(self.g, 1, self.m)
        g = self.modifier(faces=(4, 5))
        # Simuler un changement de triangulation : l'empreinte OCC reste stable.
        g.triangles = g.triangles[:, ::-1]
        self.assertEqual(ic.signature_face(g, 4), f.signature)
        self.m.ajouter_selection("Face", [f])
        fm.recaler(self.m, g)
        self.assertEqual(self.m.selection("Face").numeros(), [4])

    def test_ambiguite_non_scopiee_refusee_et_fusion_globale(self):
        # Références signées mais sans parent (géométrie extérieure au lanceur).
        self.m.ajouter_selection("A", [fm.face_retenue(self.g, 1)], [fm.point_retenu(self.g, 10)])
        self.m.ajouter_selection("B", [fm.face_retenue(self.g, 2)], [fm.point_retenu(self.g, 20)])
        g = self.modifier(faces=(3, 4), signatures=("meme-face", "autre"))
        fm.recaler(self.m, g)
        for s in self.m.selections:
            self.assertTrue(s.a_reparer())
            self.assertEqual(s.numeros(), [])
            self.assertEqual(s.sommets(), [])

    def test_migration_legacy_refuse_si_ambigu_ou_source_changee(self):
        self.m.ajouter_selection("Legacy", [fm.FaceRetenue(1, "Plane", (0.25, 0.25, 0))],
                                 [fm.PointRetenu(10, (0, 0, 0))])
        fm.ecrire(self.m)
        brut = json.loads(self.shm.read_text())
        brut["version_format"] = 2
        self.shm.write_text(json.dumps(brut))
        self.m = fm.lire(self.shm)
        fm.recaler(self.m, self.g)
        self.assertTrue(self.m.selection("Legacy").a_reparer())
        # Même sur une surface sans concurrent, une CAO remplacée ne permet
        # pas une migration par point de proximité d'une référence ancienne.
        self.m.ajouter_selection("Legacy 2", [fm.FaceRetenue(1, "Plane", (0.25, .25, 0))])
        g = self.modifier(signatures=("meme-face", "autre"))
        g.points[3:, 2] += 5
        fm.recaler(self.m, g)
        self.assertTrue(self.m.selection("Legacy 2").a_reparer())

    def test_migration_legacy_unique_puis_signature(self):
        self.g.points[3:, 2] = 5
        self.g.sommets[1, 2] = 5
        self.m.ajouter_selection("Legacy", [fm.FaceRetenue(999, "Plane", (.25, .25, 0))],
                                 [fm.PointRetenu(999, (0, 0, 0))])
        fm.recaler(self.m, self.g)
        s = self.m.selection("Legacy")
        self.assertEqual(s.numeros(), [1])
        self.assertEqual(s.sommets(), [10])
        self.assertTrue(s.faces[0].signature and s.faces[0].parents)
        self.assertFalse(s.a_reparer())

    def test_regles_perdues_conservees_et_blocage_actif(self):
        f1, f2 = [fm._en_dict(fm.face_retenue(self.g, f, self.m)) for f in (1, 2)]
        self.m.maillage = mc.ReglagesMaillage(1, .1,
            balayages=[mc.balayage("extrusion", [f1, f2], "Balayage")],
            liaisons=[{"genre": "collee", "a": f1, "b": f2, "actif": True}]).en_dict()
        g = self.modifier(signatures=("autre", "meme-face"), pieces_signatures=("nouveau", "volume-b"))
        fm.recaler(self.m, g)
        fm.ecrire(self.m)
        self.m = fm.lire(self.shm)
        fm.recaler(self.m, g)
        r = mc.ReglagesMaillage.de_dict(self.m.maillage)
        self.assertEqual([f["face"] for f in r.balayages[0]["faces"]], [2])
        self.assertEqual([f["face"] for f in r.balayages[0]["faces_perdues"]], [1])
        self.assertTrue(r.liaisons[0]["a"]["perdue"])
        with self.assertRaisesRegex(mc.ErreurMaillageCAO, "réparer"):
            r.pour_ouvrier({})
        r.balayages[0]["actif"] = False
        with self.assertRaisesRegex(mc.ErreurMaillageCAO, "Liaison"):
            r.pour_ouvrier({})
        r.liaisons[0]["actif"] = False
        envoi = r.pour_ouvrier({})
        self.assertFalse(envoi["balayages"] or envoi["liaisons"])
        self.assertEqual(mc.ReglagesMaillage.de_dict(r.en_dict()).en_dict(), r.en_dict())

    def test_raffinement_sur_selection_partielle_refuse(self):
        s = self.selection()
        r = mc.ReglagesMaillage(1, .1, raffinements=[{"selection": s.nom, "taille": .5}])
        self.assertFalse(self.m.problemes_maillage(r))
        s.a_revoir = True
        self.assertTrue(self.m.problemes_maillage(r))
        r.raffinements[0]["actif"] = False
        self.assertFalse(self.m.problemes_maillage(r))

    def test_point_maillage_coincident_ne_choisit_pas_un_noeud_arbitraire(self):
        from test_hub_export_rad import solide
        m = solide()
        # Deux nœuds distincts au même point, typique d'un assemblage non collé.
        m.noeuds = np.vstack([m.noeuds, m.noeuds[0]])
        m.noeuds_ids = np.append(m.noeuds_ids, 99)
        rangs, _, perdus = m.noeuds_de_selection(points=[m.noeuds[0]])
        self.assertFalse(len(rangs))
        self.assertEqual(perdus, [0])
        s = fm.SelectionNommee("Ambigu", points=[fm.PointRetenu(1, tuple(m.noeuds[0]))])
        with self.assertRaisesRegex(ValueError, "incomplète"):
            ex.generer(self.shm, m, {2: "Bloc"}, [s], dc.Definitions(), None,
                       ca.Calcul(provisoire=True), ex.empreintes(self.shm))
        # L'utilisateur peut néanmoins choisir explicitement un des deux nœuds.
        s.points = []
        s.definir_maillage([99], [], m.empreinte())
        self.assertIsNotNone(ex.generer(self.shm, m, {2: "Bloc"}, [s], dc.Definitions(), None,
                                        ca.Calcul(provisoire=True), ex.empreintes(self.shm)))

    def test_cache_incidence_et_second_import(self):
        cache = self.cao.with_suffix(".npz")
        hg.ecrire(self.g, cache)
        g = hg.lire(cache)
        self.assertEqual(g.faces[1].signature_occ, self.g.faces[1].signature_occ)
        self.assertEqual(g.sommets_faces, self.g.sommets_faces)
        gmsh = SimpleNamespace(model=SimpleNamespace(getEntities=lambda d: [(2, 1), (2, 2)]))
        with patch.object(og, "signature_face_occ", side_effect=lambda _, t: str(t)):
            og.verifier_faces_importees(gmsh, {"1": "1", "2": "2"})
            with self.assertRaisesRegex(RuntimeError, "faces importées"):
                og.verifier_faces_importees(gmsh, {"1": "2", "2": "1"})
            with self.assertRaises(RuntimeError):
                og.verifier_faces_importees(gmsh, {"1": "1"})


if __name__ == "__main__":
    unittest.main()
