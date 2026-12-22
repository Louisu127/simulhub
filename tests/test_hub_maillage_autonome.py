# -*- coding: utf-8 -*-
"""SimulHub — autonomie des réglages, VERSION : 1.0 (2026-12-22).

Contrôles du contrat du mailleur sans Qt ni Gmsh ; les essais réels restent
dans test_hub_geometrie. Le double Gmsh vérifie les entités et les tailles
effectivement envoyées, pas la qualité géométrique des éléments.
"""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from mailleur import hub_maillage_cao as mc, hub_maillage_pieces as mp
from test_hub_modele_identites import geometrie


def reglages():
    return dict(par_piece={1: dict(taille=1., taille_min=.1, ordre=1, finesse=24),
                           2: dict(taille=5., taille_min=.5, ordre=1, finesse=12)},
                taille=5., taille_min=.1, finesse=24, ordre=1)


class Autonomie(unittest.TestCase):
    def test_migration_et_nouvelles_pieces(self):
        g = geometrie()
        # Une pièce plus grande ; le défaut dépend de sa boîte, pas de l'assemblage.
        g.points[3:] *= 10
        r = mc.ReglagesMaillage.pour_geometrie(g, dict(taille=99., taille_min=7., ordre=2, finesse=32))
        self.assertAlmostEqual(r.par_piece[1]["taille"], .071)
        self.assertAlmostEqual(r.par_piece[2]["taille"], .71)
        self.assertEqual(r.par_piece[1]["ordre"], 2)
        self.assertEqual(r.par_piece[2]["finesse"], 32)
        r.par_piece[1]["taille"] = 2.
        r.par_piece.pop(2)
        partiel = r.en_dict()
        partiel.update(taille=99., taille_min=7.)
        relu = mc.ReglagesMaillage.pour_geometrie(g, partiel)
        self.assertEqual(relu.par_piece[1], r.par_piece[1])
        self.assertAlmostEqual(relu.par_piece[2]["taille"], .71)
        self.assertEqual(relu.par_piece[2]["ordre"], 1)
        self.assertEqual(set(relu.pour_ouvrier({})), {"par_piece", "raffinements", "balayages", "liaisons"})

    def test_balayage_auto_local(self):
        mesh = Mock()
        mesh.setExtrudedAutomatic.side_effect = lambda tags, **kw: [t for d, t in tags if d == 3]
        gmsh = SimpleNamespace(model=SimpleNamespace(mesh=mesh))
        origines = {21: [1], 22: [2]}
        visees = {10: {21}, 11: {22}}
        r = reglages()
        self.assertEqual(mp.balayages_automatiques(gmsh, r, {21, 22}, visees, origines, {}), {21, 22})
        appels = mesh.setExtrudedAutomatic.call_args_list
        self.assertEqual([(c.args[0], c.kwargs["size"]) for c in appels],
                         [([(3, 21), (2, 10)], 1.), ([(3, 22), (2, 11)], 5.)])
        for options, taille, couches in (({"taille": 3.}, 3., []), ({"couches": 6}, 0., [6])):
            mesh.reset_mock()
            mp.balayages_automatiques(gmsh, r, {21, 22}, visees, origines, options)
            mesh.setExtrudedAutomatic.assert_called_once_with(
                [(3, 21), (3, 22), (2, 10), (2, 11)], numElements=couches, recombine=True, size=taille)
        self.assertEqual(mp.taille_volume(r, [1, 2]), 1.)

    def test_bornes_entites_et_raffinement(self):
        # Deux volumes collés : une face commune, une face extérieure chacun.
        bords = {(3, 21): [(2, 10), (2, 12)], (3, 22): [(2, 11), (2, 12)],
                 (2, 10): [(1, 30)], (2, 11): [(1, 31)], (2, 12): [(1, 32)],
                 (1, 30): [(0, 40)], (1, 31): [(0, 41)], (1, 32): [(0, 42)]}
        def bord(entites, **kw):
            return [c for e in entites for c in bords.get(e, ())]
        mesh = Mock()
        gmsh = SimpleNamespace(model=SimpleNamespace(mesh=mesh, getBoundary=bord))
        r = reglages()
        r["raffinements"] = [{"faces": [101], "taille": .05}, {"faces": [101], "taille": .2}]
        self.assertTrue(mp.tailles_heterogenes(r))
        self.assertTrue(mp.tailles_locales(gmsh, r, {21: [1], 22: [2]}, {10: [100], 11: [101], 12: [102, 103]}))
        callback = mesh.setSizeCallback.call_args.args[0]
        self.assertEqual(callback(3, 21, 0, 0, 0, .1), 1.)  # intérieur : pas la finesse commune
        self.assertEqual(callback(3, 22, 0, 0, 0, .1), 5.)
        self.assertEqual(callback(2, 12, 0, 0, 0, 100.), 1.)  # interface partagée
        self.assertEqual(callback(2, 10, 0, 0, 0, 100.), 1.)
        self.assertEqual(callback(2, 11, 0, 0, 0, 100.), .05)  # raffinement prioritaire
        self.assertEqual(callback(1, 31, 0, 0, 0, 100.), .05)
        self.assertEqual(callback(0, 41, 0, 0, 0, 100.), .05)
        self.assertEqual(callback(2, 99, 0, 0, 0, 7.), 7.)


if __name__ == "__main__":
    unittest.main()
