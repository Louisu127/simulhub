# -*- coding: utf-8 -*-
"""SimulHub — test_hub_export_rad.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (M8, prismes quadratiques) ; 1.2 (2026-12-21, couverture IMPACC) ; 1.1 (2026-12-20)
ER1 Génération native Starter + Engine, sans Qt ni Gmsh."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from mailleur import hub_calcul as ca, hub_export_rad as ex, hub_definitions_cao as dc
from mailleur import hub_fichier_modele as fm, hub_maillage_cao as mc, hub_lanceur as hl
from mailleur import hub_geometrie as hg, hub_proprietes as hp
from vue3d.hub_maillage import lire_rad


__version__ = "1.3"


def solide(k=4):
    tetra = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
    if k in (4, 10):
        xyz = tetra
        aretes = [(0, 1), (1, 2), (2, 0), (3, 0), (3, 2), (3, 1)]
    elif k in (6, 15):
        aretes = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 4), (2, 5), (3, 4), (3, 5), (4, 5)]
        xyz = tetra + [(1, 0, 1), (0, 1, 1)]
    else:
        xyz = [(x, y, z) for z in (0, 1) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))]
        aretes = [(0, 1), (0, 3), (0, 4), (1, 2), (1, 5), (2, 3),
                  (2, 6), (3, 7), (4, 5), (4, 7), (5, 6), (6, 7)]
    if k in (10, 15, 20):
        xyz += [np.mean([xyz[a], xyz[b]], axis=0) for a, b in aretes]
    face = [0, 1, 2, 3] if k in (8, 20) else [0, 1, 2]
    return mc.MaillageCAO(noeuds_ids=np.arange(11, 11+k), noeuds=np.array(xyz, float),
                          elements_ids=np.array([101]), elements=np.arange(k).reshape(1, k),
                          elements_pieces=np.array([2]), elements_types=np.array([k]),
                          faces_tags=np.array([1]), faces_debuts=np.array([0, len(face)]),
                          faces_noeuds=np.array(face), peau=np.array([face + [-1]*(4-len(face))]),
                          peau_faces=np.array([1]), qualites=np.array([.8]))


def charge(genre="CLOAD", axe="Z"):
    return dict(nom="Effort", genre=genre, axe=axe, selection="Appui", courbe="0 0\n0,001;-50")


class ExportRad(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.projet = Path(dossier.name) / "cas.shm"
        self.m = solide()
        self.s = fm.SelectionNommee("Appui", [fm.FaceRetenue(1)])
        self.defs = dc.Definitions()
        self.c = ca.Calcul(provisoire=True)

    def generer(self, **options):
        options.setdefault("attendus", ex.empreintes(self.c.projet(self.projet)))
        return ex.generer(self.projet, self.m, {2: "Bloc"}, [self.s], self.defs, None, self.c, **options)

    def test_propriete_et_protection_de_la_paire(self):
        self.m = solide(8)
        self.defs.proprietes = [hp.propriete("Bloc précis", [2], {"Isolid": 14, "Inpts": 333, "qa": "1,35"})]
        rendu = self.generer()
        lignes = rendu.copie.read_text(encoding="latin-1").split("/PROP/SOLID/1\n")[1].splitlines()
        self.assertEqual(lignes[0], "Bloc precis")
        self.assertEqual((int(lignes[2][:10]), int(lignes[2][50:60])), (14, 333))
        self.assertEqual(float(lignes[3][:20]), 1.35)
        self.assertIn("/RUN/cas/1", rendu.moteur.read_text())
        avant = ex.empreintes(self.projet)
        self.m = solide(20)
        with self.assertRaisesRegex(hp.ErreurPropriete, "BRIC20"):
            self.generer()
        self.assertEqual(ex.empreintes(self.projet), avant)
        self.defs.proprietes[0]["actif"] = False
        self.assertNotIn("Bloc precis", self.generer().copie.read_text(encoding="latin-1"))

    def test_prisme_quadratique_et_hexa_dans_la_meme_piece(self):
        for types, integration in (({15}, 222), ({15, 20}, 333)):
            self.assertEqual(ex.problemes_affectations(self.defs, {2: types}, None, True), [])
            champs = hp.lignes_solide(1, "Mixte", types)[3]
            self.assertEqual((int(champs[:10]), int(champs[50:60])), (16, integration))
        self.assertTrue(ex.problemes_affectations(self.defs, {2: {15, 8}}, None, True))
        with self.assertRaises(hp.ErreurPropriete):
            hp.lignes_solide(1, "Incompatible", {15, 20}, {"Isolid": 24})
        prisme = solide(15)
        for coins in mc.FACES_ABAQUS[15].values():
            contour = ex.contour(15, coins)
            for i in range(0, len(contour), 2):
                a, milieu, b = contour[i], contour[i + 1], contour[(i + 2) % len(contour)]
                np.testing.assert_allclose(prisme.noeuds[milieu], (prisme.noeuds[a] + prisme.noeuds[b]) / 2)

    def test_equivalence_inp2rad(self):
        for k in (4, 6, 8, 10, 15, 20):
            with self.subTest(k=k):
                self.m = solide(k)
                texte, _ = mc.texte_inp(self.m, {2: "Bloc"}, [("Appui", [1])])
                inp = mc.ecrire_inp(self.projet.with_name(f"temoin{k}.inp"), texte)
                processus = subprocess.run(hl.commande_inp2rad(inp), cwd=inp.parent, capture_output=True, timeout=60)
                self.assertIn(processus.returncode, hl.CODES_INP2RAD_REUSSIS, processus.stdout + processus.stderr)
                temoin = lire_rad(inp.with_name(f"temoin{k}_0000.rad"))
                natif = lire_rad(self.generer().copie)
                self.assertEqual(temoin.blocs, natif.blocs)
                self.assertEqual(temoin.groupes[1], natif.groupes[1])

    def test_deux_fichiers_reproductibles(self):
        self.c.fin = "0,01"
        self.c.charges = [charge(), charge("GRAV"), charge("PLOAD"),
                          charge("IMPVEL", "X"), charge("IMPDISP", "Y"), charge("IMPACC", "Z")]
        self.c.suivis = [dict(genre="REAC", selection="Appui")]
        self.c.bilan_pieces = True
        self.defs.conditions = [dc.condition(dc.BCS, "Fixe", selection="Appui", ddl=[False]*5 + [True]),
                                dc.condition(dc.INIVEL, "Initiale", pieces=[2], vitesse=("10", "", ""))]
        r = self.generer()
        self.assertEqual({f.name for f in self.projet.parent.iterdir() if f.is_file()},
                         {"cas_0000.rad", "cas_0001.rad"})
        t = r.copie.read_text(encoding="latin-1")
        self.assertIn("/BEGIN\ncas\n", t)
        self.assertTrue(t.endswith("/END\n"))
        for mot in (*ca.CHARGES, "INIVEL/TRA", "BCS", "TH/PART"):
            self.assertIn(f"/{mot}/1\n", t)
        self.assertEqual(t.count("/FUNCT/"), 6)
        self.assertEqual(t.split("/PLOAD/1\n")[1].splitlines()[1].split(), ["1", "3", "0", "0", "1", "1", "1"])
        suivi = t.split("/TH/NODE/2\n")[1].splitlines()
        self.assertEqual(suivi[1].split(), ["REACX", "REACY", "REACZ"])
        self.assertEqual([int(l[:10]) for l in suivi[2:5]], [11, 12, 13])
        e = r.moteur.read_text()
        self.assertIn("/RUN/cas/1\n0.01\n/ANIM/DT\n0 0.0001", e)
        self.assertIn("/TFILE/4", e)
        avant = ex.empreintes(self.projet)
        self.assertFalse(self.generer().sauvegardes)
        self.assertEqual(avant, ex.empreintes(self.projet))

    def test_nom_de_calcul(self):
        self.projet = self.projet.with_name("Étude de flexion.shm")
        self.c.nom = "flexion_01"
        r = self.generer()
        self.assertEqual(r.copie.name, "flexion_01_0000.rad")
        self.assertIn("/BEGIN\nflexion_01\n", r.copie.read_text(encoding="latin-1"))
        self.assertIn("/RUN/flexion_01/1", r.moteur.read_text())
        self.c.nom = "../ailleurs"
        with self.assertRaises(ValueError):
            self.generer()

    def test_cartes_avancees(self):
        self.c.cartes = [dict(destination="Starter", texte="/FUNCT/8\nTest\n" + ca.reel(0) + ca.reel(0)
                              + "\n" + ca.reel(1) + ca.reel(1)),
                         dict(destination="Engine", texte="/STOP\n1"), dict(destination="Engine", texte="/END", actif=False)]
        self.c.charges = [charge()]
        r = self.generer()
        self.assertIn("/FUNCT/9", r.copie.read_text(encoding="latin-1"))
        self.assertTrue(r.moteur.read_text().endswith("/STOP\n1\n"))
        self.c.cartes.append(self.c.cartes[0])
        with self.assertRaises(ValueError):
            self.generer()
        for texte in ("/END", "/RUN/a/1", "/NODE", "/TEST\n /END", "/INCLUDE", "/ANIM/DT"):
            with self.assertRaises(ValueError):
                ca.verifier_bloc(texte, "Engine")

    def test_controles(self):
        for texte in ("0 0", "0 0\n0 1", "0 0\n-1 1", "0 nan\n1 0", "0 0\n1 1 1"):
            with self.assertRaises(ValueError):
                ca.points_courbe(texte)
        for c in (ca.Calcul(fin="inf"), ca.Calcul(fin="-1"), ca.Calcul(historique="1"),
                  ca.Calcul(intervalles=0), ca.Calcul(sorties=["INCONNU"]), ca.Calcul(historique="", bilan_pieces=True)):
            self.assertTrue(c.problemes("cas", []))
        self.assertNotIn("/ANIM", ca.Calcul(sorties=[]).engine("cas"))
        self.assertTrue(ca.Calcul(charges=[charge("PLOAD")]).problemes("cas", ["Appui"], set()))
        self.c.provisoire = False
        with self.assertRaises(ValueError):
            self.generer()
        self.assertFalse(any(self.projet.parent.iterdir()))

    def test_mouvement_et_blocage_sur_groupes_distincts(self):
        self.c.charges = [charge("IMPVEL")]
        self.defs.conditions = [dc.condition(dc.BCS, "Fixe", pieces=[2], ddl=[True]*6)]
        with self.assertRaisesRegex(ValueError, "Effort"):
            self.generer()

    def test_pression_face_interne_ambigue(self):
        self.m.noeuds = np.vstack((self.m.noeuds, [0., 0., -1.]))
        self.m.noeuds_ids = np.arange(11, 16)
        self.m.elements = np.array([[0, 1, 2, 3], [0, 2, 1, 4]])
        self.m.elements_ids = np.array([101, 102])
        self.m.elements_types = np.array([4, 4])
        self.m.elements_pieces = np.array([2, 2])
        self.m.qualites = np.array([.8, .8])
        self.c.charges = [charge("PLOAD")]
        with self.assertRaisesRegex(ValueError, "Effort"):
            self.generer()

    def test_maillage_invalide(self):
        for champ, valeur in (("elements", [[0, 1, 1, 3]]), ("elements", [[0, 1, 2, 4]]),
                              ("noeuds_ids", [11, 12, 13, 11]), ("qualites", [-.01]), ("qualites", [np.nan])):
            self.m = solide()
            setattr(self.m, champ, np.array(valeur))
            with self.assertRaises(ValueError):
                self.generer()

    def test_persistence_et_perte_partielle(self):
        cao = self.projet.with_suffix(".step")
        cao.write_text("test")
        modele = fm.nouveau(self.projet, cao)
        self.s.faces.append(fm.FaceRetenue(17))
        modele.selections = [self.s]
        modele.calcul = ca.Calcul(charges=[charge()], suivis=[dict(genre="V", selection="Appui")])
        geo = hg.Geometrie(points=self.m.noeuds, triangles=np.array([[0, 1, 2]]), faces_triangles=np.array([1]),
                           faces={1: hg.FaceCAO(1, "Plane", (2,))}, pieces={2: hg.PieceCAO(2, "Bloc", (1,))})
        fm.recaler(modele, geo)
        fm.ecrire(modele)
        relu = fm.lire(self.projet)
        self.assertEqual(relu.calcul, modele.calcul)
        self.s = relu.selections[0]
        self.assertTrue(self.s.a_revoir)
        with self.assertRaises(ValueError):
            self.generer()
        relu.remplacer_faces(self.s, [fm.FaceRetenue(1)])
        self.assertFalse(self.s.a_revoir)
        relu.renommer(self.s, "Fond")
        self.assertFalse(relu.calcul.problemes("cas", ["Fond"]))
        relu.supprimer(self.s)
        self.assertEqual(len(relu.calcul.problemes("cas", ["Fond"])), 2)

    def test_retouche_engine_et_sauvegarde(self):
        r = self.generer()
        r.moteur.write_text("manuel")
        with self.assertRaises(ValueError):
            self.generer()
        self.assertEqual(r.moteur.read_text(), "manuel")
        r = self.generer(autoriser=[r.moteur])
        self.assertEqual(r.sauvegardes[0].read_text(), "manuel")
        self.assertEqual(dc.etat_starter(r.moteur), dc.GENERE)

    def test_modification_concurrente(self):
        r = self.generer()
        avant = ex.empreintes(self.projet)
        def modifier():
            r.moteur.write_text("concurrent")
        with self.assertRaises(ValueError):
            self.generer(verifier_source=modifier)
        self.assertEqual(r.moteur.read_text(), "concurrent")
        self.assertEqual(ex.empreintes(self.projet)[r.copie], avant[r.copie])

    def test_restauration_des_deux_fichiers(self):
        r = self.generer()
        avant = ex.empreintes(self.projet)
        self.c.charges = [charge()]
        self.c.fin = ".02"
        remplacer = os.replace
        def incident(src, dst):
            if dst == r.moteur:
                raise PermissionError("Engine verrouillé")
            remplacer(src, dst)
        with patch.object(ex.os, "replace", incident), self.assertRaises(PermissionError):
            self.generer()
        self.assertEqual(ex.empreintes(self.projet), avant)
        self.assertTrue(all(dc.etat_starter(f) == dc.GENERE for f in avant))
