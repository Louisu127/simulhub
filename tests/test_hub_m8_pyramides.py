# -*- coding: utf-8 -*-
"""M8 phase 1 : topologie pyramide, persistance, faces, génération et rendu."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from mailleur import hub_maillage_cao as mc, hub_export_rad as ex
from mailleur import hub_calcul as ca, hub_definitions_cao as dc, hub_proprietes as hp
from mailleur import hub_fichier_modele as fm
from mailleur.ouvrier_gmsh import TYPES_SOLIDES_GMSH
from vue3d.hub_maillage import lire_rad, lire_inp, GENRES


def pyramide():
    # Nœuds non consécutifs ; ordre Gmsh : base puis sommet.
    faces = [[0, 1, 2, 3], [0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]]
    return mc.MaillageCAO(
        noeuds_ids=np.array([11, 23, 35, 47, 59]),
        noeuds=np.array([(0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0), (1, 1, 2)], float),
        elements_ids=np.array([103]), elements=np.arange(5).reshape(1, 5),
        elements_pieces=np.array([2]), elements_types=np.array([5]),
        qualites=np.array([.8]), faces_tags=np.arange(1, 6),
        faces_debuts=np.array([0, 4, 7, 10, 13, 16]),
        faces_noeuds=np.concatenate(faces), peau=np.array([f+[-1]*(4-len(f)) for f in faces]),
        peau_faces=np.arange(1, 6))


class Pyramides(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dossier = Path(d.name)
        self.m = pyramide()

    def test_tables_topologiques(self):
        self.assertEqual(TYPES_SOLIDES_GMSH[7], 5)
        self.assertNotIn(14, TYPES_SOLIDES_GMSH)
        self.assertNotIn(19, TYPES_SOLIDES_GMSH)
        self.assertEqual(set(TYPES_SOLIDES_GMSH.values()), set(ex.SOLIDES))
        self.assertEqual(set(ex.SOLIDES), set(mc.TYPES_ABAQUS))
        self.assertEqual(set(ex.SOLIDES), set(mc.FACES_ABAQUS))
        self.assertEqual(GENRES["pyramide5"], (14, 5))

    def test_persistance_et_peau(self):
        chemin = mc.ecrire(self.m, self.dossier / "pyramide.npz")
        relu = mc.lire(chemin)
        self.assertEqual(relu.composition(), [("C3D5", 1)])
        self.assertEqual(relu.empreinte(), self.m.empreinte())
        for i in range(1, 6):
            self.assertEqual(mc.faces_d_elements(relu, [i]), ([(103, f"S{i}")], 0))
        ex.controler(relu, {2: "Pyramide"})

    def test_proprietes_et_familles_mixtes(self):
        self.assertEqual(hp.types_par_piece(self.m), {2: {5}})
        for types in ({5}, {4, 5, 8}, {4, 5, 6}):
            self.assertEqual(int(hp.lignes_solide(1, "Mixte", types)[3][:10]), 24)
            self.assertEqual(int(hp.lignes_solide(1, "Mixte", types, {"Isolid": 14})[3][:10]), 14)
        with self.assertRaises(hp.ErreurPropriete):
            hp.lignes_solide(1, "Incompatible", {5, 20})

    def test_paire_rad_et_lecture(self):
        projet = self.dossier / "cas.shm"
        selections = [fm.SelectionNommee(f"Face{i}", [fm.FaceRetenue(i)]) for i in range(1, 6)]
        calcul = ca.Calcul(provisoire=True)
        calcul.charges = [dict(nom="Force", genre="FORCE_DISTRIBUEE", axe="Z",
                              selection="Face2", courbe="0 0\n0,001;10", repartition="aire")]
        r = ex.generer(projet, self.m, {2: "Pyramide"}, selections, dc.Definitions(),
                       None, calcul, ex.empreintes(projet))
        s = r.copie.read_text(encoding="latin-1")
        self.assertIn("/BRICK/1\n" + ex.entiers([103, 11, 23, 35, 47, 59, 59, 59, 59]), s)
        self.assertEqual(s.count("/SURF/SEG/"), 5)
        # Chaque segment a une normale orientée vers l'extérieur.
        for sid in range(1, 6):
            ligne = s.split(f"/SURF/SEG/{sid}\n")[1].splitlines()[1]
            ids = [int(v) for v in ligne.split()]
            rangs = [self.m.noeuds_ids.tolist().index(i) for i in ids]
            pts = self.m.noeuds[rangs]
            normale = np.cross(pts[1]-pts[0], pts[2]-pts[0])
            self.assertGreater(np.dot(normale, pts.mean(axis=0)-self.m.noeuds.mean(axis=0)), 0)
        self.assertIn("/CLOAD/", s)
        self.assertIn("/RUN/cas/1", r.moteur.read_text())
        relu = lire_rad(r.copie)
        b = relu.blocs[0]
        self.assertEqual((b.genre, b.numeros, b.noeuds), ("pyramide5", [103], [(11, 23, 35, 47, 59)]))
        self.assertEqual(relu.connectivite(b)[0].tolist(), [[0, 1, 2, 3, 4]])
        avant = ex.empreintes(projet)
        self.m.elements[0, 4] = 0  # vrai doublon dans la connectivité interne
        with self.assertRaises(ValueError):
            ex.generer(projet, self.m, {2: "Pyramide"}, selections, dc.Definitions(),
                       None, calcul, avant)
        self.assertEqual(ex.empreintes(projet), avant)

    def test_maillage_mixte_dans_un_volume(self):
        from test_hub_export_rad import solide
        a, b, c = self.m, solide(4), solide(8)
        m = mc.MaillageCAO(
            noeuds=np.vstack([a.noeuds, b.noeuds + [10, 0, 0], c.noeuds + [20, 0, 0]]),
            noeuds_ids=np.arange(100, 117), elements_ids=np.array([103, 105, 107]),
            elements=np.array([[0, 1, 2, 3, 4, -1, -1, -1],
                               [5, 6, 7, 8, -1, -1, -1, -1],
                               [9, 10, 11, 12, 13, 14, 15, 16]]),
            elements_types=np.array([5, 4, 8]), elements_pieces=np.array([2, 2, 2]),
            qualites=np.full(3, .8), faces_tags=np.array([], dtype=int),
            faces_debuts=np.array([0]), faces_noeuds=np.array([], dtype=int),
            peau=np.empty((0, 4), dtype=int), peau_faces=np.array([], dtype=int))
        m = mc.lire(mc.ecrire(m, self.dossier / "mixte.npz"))
        self.assertEqual(hp.types_par_piece(m), {2: {4, 5, 8}})
        projet = self.dossier / "mixte.shm"
        r = ex.generer(projet, m, {2: "Mixte"}, [], dc.Definitions(), None,
                       ca.Calcul(provisoire=True), ex.empreintes(projet))
        relu = lire_rad(r.copie)
        self.assertEqual(relu.nombre_elements, 3)
        self.assertEqual({b.genre for b in relu.blocs}, {"tetra4", "pyramide5", "hexa8"})
        self.assertEqual({b.piece for b in relu.blocs}, {1})

    def test_inp_legacy_non_ecrit_et_lecture_externe(self):
        with self.assertRaisesRegex(mc.ErreurMaillageCAO, "pyramides"):
            mc.texte_inp(self.m, {2: "Pyramide"}, [])
        f = self.dossier / "externe.inp"
        f.write_text("*Node\n" + "\n".join(f"{n},{x},{y},{z}" for n, (x,y,z) in
                        zip(self.m.noeuds_ids, self.m.noeuds)) +
                      "\n*Element, Type=C3D5, Elset=PYR\n103,11,23,35,47,59\n")
        b = lire_inp(f).blocs[0]
        self.assertEqual((b.genre, b.noeuds), ("pyramide5", [(11, 23, 35, 47, 59)]))

    def test_vtk_cellule_et_piquage(self):
        try:
            from vue3d.hub_edition_cao import volume, points_vtk
        except ImportError as exc:
            self.skipTest(str(exc))
        acteur = volume(points_vtk(self.m.noeuds), self.m.elements, 5)
        grille = acteur.GetMapper().GetInput()
        self.assertEqual(grille.GetCellType(0), 14)
        self.assertEqual(grille.GetCell(0).GetNumberOfPoints(), 5)
        self.assertEqual(grille.GetCell(0).GetNumberOfFaces(), 5)


if __name__ == "__main__":
    unittest.main()
