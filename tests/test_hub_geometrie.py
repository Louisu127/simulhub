# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_geometrie.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.15 (OG20, secteur de section carrée) ; 1.14 (autonomie des réglages) ; 1.13 (maillage par pièce) ; 1.12 (M8, révolution collée quadratique) ; 1.11 (OG18, secteurs collés) ; 1.10 (OG17, deux secteurs sur axe) ; 1.9 (2026-12-21 : intégration du préprocesseur) ; 1.8 (2026-12-20 : choix de points et de pièces, points de référence, liaisons rigides) ; 1.7 (2026-12-19 : onglet Modèle, écriture du starter réelle) ; 1.6 (2026-12-19 : arbre de construction, lignes de balayage réelles) ; 1.5 (2026-12-19 : assemblages, révolution complète, arêtes, lots M5 et M6b) ; 1.4 (2026-12-19 : hexas par balayage réels et dans l'onglet, lot M6a) ; 1.3 (2026-12-19 : *Surface dans le .inp réel, lot M4) ; 1.2 (2026-12-19 : maillage réel par Gmsh et section MAILLAGE de l'onglet, lot M3) ; 1.1 (2026-12-19 : sélections nommées et fichier modèle dans l'onglet, lot M2) ; 1.0 (2026-12-19 : chantier mailleur, lot M1)
================================================================================
Tests du paquet mailleur/ (hub_geometrie GT1–GT7, hub_lanceur LM1–LM6,
ouvrier_gmsh OG1–OG7), de la vue de la géométrie (vue3d/hub_vue_geometrie
VG1–VG6) et de l'onglet de la page Modèle (bureau/hub_gui_geometrie GG1–GG7,
GM18 de hub_gui_modele).

Les tests qui demandent Gmsh (lecture réelle d'un STEP) sont ignorés sans
gmsh ; ceux qui demandent VTK sans vtk. Le format, le lanceur (messages,
cache) et les arguments de l'ouvrier se testent sans l'un ni l'autre.
================================================================================
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from mailleur import hub_geometrie as hg  # noqa: E402
from mailleur import hub_lanceur as hl  # noqa: E402
from mailleur import ouvrier_gmsh as og  # noqa: E402

__version__ = "1.14"


def _cube(decalage=(0.0, 0.0, 0.0), premier_point=0, premiere_face=1, piece=1):
    """Cube unité : 8 points, 6 faces de 2 triangles, numéros de face à partir de `premiere_face`."""
    coins = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
                      (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], dtype=float) + decalage
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)]
    triangles, faces_triangles = [], []
    for rang, (a, b, c, d) in enumerate(quads):
        triangles += [(a, b, c), (a, c, d)]
        faces_triangles += [premiere_face + rang] * 2
    triangles = np.array(triangles, dtype=np.int64) + premier_point
    genres = ["Plane"] * 6
    faces = {premiere_face + r: hg.FaceCAO(premiere_face + r, genres[r], (piece,)) for r in range(6)}
    return coins, triangles, np.array(faces_triangles, dtype=np.int64), faces


def geometrie_deux_cubes() -> hg.Geometrie:
    """Deux cubes côte à côte (pièces 1 et 2), faces 1–6 et 7–12, sans arête."""
    p1, t1, f1, faces1 = _cube()
    p2, t2, f2, faces2 = _cube((2.0, 0, 0), premier_point=8, premiere_face=7, piece=2)
    faces = {**faces1, **faces2}
    return hg.Geometrie(
        source="deux_cubes.step", unite="mm",
        points=np.vstack([p1, p2]), triangles=np.vstack([t1, t2]),
        faces_triangles=np.concatenate([f1, f2]),
        segments=np.array([(0, 1), (8, 9)], dtype=np.int64), aretes_segments=np.array([1, 13], dtype=np.int64),
        sommets=np.zeros((0, 3)), sommets_tags=np.zeros(0, dtype=np.int64),
        faces=faces,
        pieces={1: hg.PieceCAO(1, "Cube A", tuple(range(1, 7))), 2: hg.PieceCAO(2, "Cube B", tuple(range(7, 13)))},
        version_gmsh="essai")


# =============================================================================
# hub_geometrie (GT1–GT7)
# =============================================================================

def test_ecrire_puis_lire_rend_la_meme_geometrie(tmp_path):
    """GT1, GT3 : aller-retour complet ; aucun fichier temporaire ne reste."""
    g = geometrie_deux_cubes()
    g.faces[3].aretes = (1, 2)
    g.avertissements.append("remarque é")
    chemin = hg.ecrire(g, tmp_path / "sous" / "g.npz")
    relue = hg.lire(chemin)
    assert np.array_equal(relue.triangles, g.triangles) and np.array_equal(relue.faces_triangles, g.faces_triangles)
    assert relue.faces[3] == g.faces[3] and relue.pieces[2].nom == "Cube B"
    assert relue.avertissements == ["remarque é"] and relue.version_gmsh == "essai"
    assert [p.name for p in chemin.parent.iterdir()] == ["g.npz"]


def test_questions_simples():
    g = geometrie_deux_cubes()
    assert list(g.triangles_de_faces([1, 7])) == [0, 1, 12, 13]
    assert g.piece_de_face(8) == 2 and g.piece_de_face(99) == 0
    mini, maxi = g.boite()
    assert mini.tolist() == [0, 0, 0] and maxi.tolist() == [3, 1, 1]
    g.faces[50] = hg.FaceCAO(50, "Torus")
    assert g.faces_sans_triangle() == [50]                         # GT3 : gardée, signalée
    assert g.resume()["faces_sans_triangle"] == [50]
    assert hg.libelle_genre("Cylinder") == "cylindre" and hg.libelle_genre("Inconnu") == "Inconnu"


def test_autre_format_refuse(tmp_path, monkeypatch):
    """GT6 : un fichier d'un autre format est refusé."""
    chemin = hg.ecrire(geometrie_deux_cubes(), tmp_path / "g.npz")
    monkeypatch.setattr(hg, "FORMAT", hg.FORMAT + 1)
    with pytest.raises(hg.ErreurGeometrie, match="format"):
        hg.lire(chemin)


def test_fichier_abime_ou_absent_refuse(tmp_path):
    """GT7 : indices hors bornes ou face inconnue -> ErreurGeometrie (cas limites)."""
    g = geometrie_deux_cubes()
    g.triangles = g.triangles.copy()
    g.triangles[0, 0] = 999
    with pytest.raises(hg.ErreurGeometrie, match="triangles"):
        hg.lire(hg.ecrire(g, tmp_path / "a.npz"))
    g = geometrie_deux_cubes()
    del g.faces[1]
    with pytest.raises(hg.ErreurGeometrie, match="faces des triangles"):
        hg.lire(hg.ecrire(g, tmp_path / "b.npz"))
    with pytest.raises(hg.ErreurGeometrie):
        hg.lire(tmp_path / "absent.npz")
    (tmp_path / "c.npz").write_bytes(b"pas un npz")
    with pytest.raises(hg.ErreurGeometrie):
        hg.lire(tmp_path / "c.npz")


# =============================================================================
# ouvrier_gmsh sans gmsh (OG1, OG2)
# =============================================================================

def test_ouvrier_arguments_et_fichier_absent(tmp_path, capsys):
    """OG2 : arguments faux = code 4, fichier absent = code 2, sans importer gmsh."""
    assert og.principal(["autre"]) == og.CODE_ARGUMENTS
    assert og.principal(["geometrie", "a.step", "b.npz", "--finesse", "x"]) == og.CODE_ARGUMENTS
    assert og.principal(["geometrie", str(tmp_path / "absent.step"), str(tmp_path / "s.npz")]) == og.CODE_ECHEC
    sortie = capsys.readouterr().out.splitlines()
    assert sortie[0].startswith("ERREUR ARGUMENTS") and sortie[-1].startswith("ERREUR LECTURE")
    assert not (tmp_path / "s.npz").exists()


def test_nom_lisible():
    """OG7."""
    assert og.nom_lisible("Shapes/Ensemble/Bride") == "Bride"
    assert og.nom_lisible("Shapes\\Bride ") == "Bride"
    assert og.nom_lisible("") == ""
    # Signature de l'exportateur (STEP écrit par Gmsh ou FreeCAD) : écartée.
    assert og.nom_lisible("Shapes/Open CASCADE STEP translator 8.0 1.1") == ""


# =============================================================================
# hub_lanceur sans gmsh (LM2, LM3, LM5)
# =============================================================================

def test_commande_sans_shell_et_racine_en_tete():
    """LM2 : interpréteur, « -c » qui met la racine en tête, arguments séparés."""
    commande = hl.commande(Path("a b.step"), Path("s.npz"), 12)
    assert commande[1] == "-c" and repr(str(hl.RACINE)) in commande[2]
    assert "mailleur.ouvrier_gmsh" in commande[2]
    assert commande[3:] == ["geometrie", "a b.step", "s.npz", "--finesse", "12"]


def test_cle_du_cache_suit_le_fichier(tmp_path):
    """LM3 : même fichier = même cache ; fichier modifié ou autre finesse = autre cache ;
    le cache est hors du dossier du fichier (LM4)."""
    cao = tmp_path / "piece.step"
    cao.write_text("A")
    premier = hl.chemin_cache(cao)
    assert premier == hl.chemin_cache(cao) and premier != hl.chemin_cache(cao, 30)
    assert tmp_path not in premier.parents
    cao.write_text("AB")
    os.utime(cao, ns=(1, 1))
    assert hl.chemin_cache(cao) != premier


def test_messages_de_l_ouvrier_traduits(tmp_path, monkeypatch):
    """LM5 : Gmsh absent -> message qui dit comment l'installer ; autre échec ->
    motif de l'ouvrier ; avancement transmis. Fichier CAO absent : refus direct."""
    cao = tmp_path / "piece.step"
    cao.write_text("x")
    etapes = []

    def faux(code, lignes):
        def lancer(arguments, dossier_travail=None, sur_ligne=None, execution=None, **_):
            for ligne in lignes:
                sur_ligne(ligne)
            return code
        return lancer

    monkeypatch.setattr(hl, "lancer_et_suivre", faux(og.CODE_SANS_GMSH,
                                                     ["AVANCEMENT lecture", "ERREUR GMSH_ABSENT No module named 'gmsh'"]))
    with pytest.raises(hl.ErreurMailleur, match="Installer_dependances"):
        hl.lire_geometrie(cao, sur_avancement=etapes.append, utiliser_cache=False)
    assert etapes == ["Lecture du fichier CAO…"]
    monkeypatch.setattr(hl, "lancer_et_suivre", faux(og.CODE_ECHEC, ["ERREUR LECTURE fichier vide"]))
    with pytest.raises(hl.ErreurMailleur, match="fichier vide"):
        hl.lire_geometrie(cao, utiliser_cache=False)
    with pytest.raises(hl.ErreurMailleur, match="introuvable"):
        hl.lire_geometrie(tmp_path / "absent.step")


def test_cache_relu_sans_lancer_l_ouvrier_et_cache_abime_refait(tmp_path, monkeypatch):
    """LM3 : un cache valide est relu tel quel ; un cache illisible est refait."""
    cao = tmp_path / "piece.step"
    cao.write_text("x")
    monkeypatch.setattr(hl, "dossier_cache", lambda: tmp_path / "cache")
    hg.ecrire(geometrie_deux_cubes(), hl.chemin_cache(cao))
    monkeypatch.setattr(hl, "lancer_et_suivre", lambda *a, **k: pytest.fail("ouvrier lancé"))
    assert hl.lire_geometrie(cao).pieces[1].nom == "Cube A"
    hl.chemin_cache(cao).write_bytes(b"abime")
    appels = []

    def refaire(arguments, **_):
        appels.append(arguments)
        hg.ecrire(geometrie_deux_cubes(), Path(arguments[5]))
        return 0

    monkeypatch.setattr(hl, "lancer_et_suivre", refaire)
    assert len(hl.lire_geometrie(cao).faces) == 12 and len(appels) == 1


# =============================================================================
# Lecture réelle par Gmsh (ignorée sans gmsh)
# =============================================================================

@pytest.fixture(scope="module")
def plaque_step(tmp_path_factory):
    """STEP d'une plaque 100 x 50 x 10 percée d'un trou de rayon 8 (écrit par Gmsh)."""
    try:
        import gmsh
    except (ImportError, OSError) as erreur:   # OSError : libGLU absente sous Linux
        pytest.skip(f"gmsh indisponible : {erreur}")
    chemin = tmp_path_factory.mktemp("cao") / "plaque.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("plaque")
        boite = gmsh.model.occ.addBox(0, 0, 0, 100, 50, 10)
        trou = gmsh.model.occ.addCylinder(50, 25, -1, 0, 0, 12, 8)
        gmsh.model.occ.cut([(3, boite)], [(3, trou)])
        gmsh.model.occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    return chemin


def test_lecture_reelle_d_un_step(plaque_step, tmp_path, monkeypatch):
    """OG4–OG7, LM1–LM3 : 7 faces dont un cylindre, une pièce ; chaque face a
    des triangles ; le STEP n'est pas touché ; deuxième lecture par le cache."""
    monkeypatch.setattr(hl, "dossier_cache", lambda: tmp_path / "cache")
    avant = plaque_step.stat().st_mtime_ns
    etapes = []
    g = hl.lire_geometrie(plaque_step, sur_avancement=etapes.append)
    assert len(g.faces) == 7 and len(g.pieces) == 1
    assert sorted(f.genre for f in g.faces.values()).count("Plane") == 6
    assert g.faces_sans_triangle() == [] and len(g.triangles) > 50
    assert all(f.pieces == (1,) and f.aretes for f in g.faces.values())
    assert etapes[0] == "Lecture du fichier CAO…"
    assert plaque_step.stat().st_mtime_ns == avant and sorted(p.name for p in plaque_step.parent.iterdir()) == ["plaque.step"]
    mini, maxi = g.boite()
    assert np.allclose(mini, 0) and np.allclose(maxi, (100, 50, 10))
    monkeypatch.setattr(hl, "lancer_et_suivre", lambda *a, **k: pytest.fail("cache ignoré"))
    assert len(hl.lire_geometrie(plaque_step).faces) == 7


def test_lecture_arretee(plaque_step, tmp_path, monkeypatch):
    """LM6 : arrêt demandé avant le départ -> ErreurMailleur, pas de cache."""
    pytest.importorskip("gmsh")
    from coeur.hub_outils import Execution
    monkeypatch.setattr(hl, "dossier_cache", lambda: tmp_path / "cache")
    execution = Execution()
    execution.arreter()
    with pytest.raises(hl.ErreurMailleur, match="arrêtée"):
        hl.lire_geometrie(plaque_step, execution=execution)
    assert not hl.chemin_cache(plaque_step).exists()


def test_fichier_cao_illisible(tmp_path, monkeypatch):
    pytest.importorskip("gmsh")
    monkeypatch.setattr(hl, "dossier_cache", lambda: tmp_path / "cache")
    faux = tmp_path / "faux.step"
    faux.write_text("ISO-10303-21;\nRIEN\n")
    with pytest.raises(hl.ErreurMailleur, match="faux.step"):
        hl.lire_geometrie(faux)


# =============================================================================
# Vue de la géométrie (VG1–VG6) et onglet (GG1–GG7), ignorés sans VTK
# =============================================================================

@pytest.fixture
def vue():
    pytest.importorskip("vtkmodules.vtkRenderingCore")
    from vue3d.hub_vue_geometrie import VueGeometrie
    vue = VueGeometrie(hors_ecran=True, incrustations=True)
    vue.ouvrir_geometrie(geometrie_deux_cubes(), "deux cubes")
    return vue


def _rendre(vue):
    vue.fenetre.SetSize(300, 300)
    vue.mettre_a_jour()
    try:
        vue.fenetre.Render()
    except Exception:  # noqa: BLE001
        pytest.skip("rendu hors écran indisponible")


def test_vue_une_piece_deux_acteurs_et_numeros_de_face(vue):
    """VG2, VG3 : un acteur de faces et un d'arêtes par pièce ; chaque
    triangle affiché porte son numéro de face."""
    from vue3d.hub_vue_geometrie import FACE_ID
    assert sorted(vue.pieces_cao) == [1, 2]
    piece = vue.pieces_cao[2]
    faces = piece.mapper.GetInput()
    assert faces.GetNumberOfCells() == 12
    assert sorted({int(faces.GetCellData().GetArray(FACE_ID).GetValue(i)) for i in range(12)}) == list(range(7, 13))
    assert piece.acteur_aretes.GetMapper().GetInput().GetNumberOfCells() == 0      # arête 13 : à aucune face
    assert vue.couleur_piece(1) != vue.couleur_piece(2)


def test_vue_clic_reel_rend_la_face(vue):
    """VG4 : vue depuis -X : la face x = 0 du cube A (face 6) ; pièce cachée = ignorée."""
    vue.orienter("+x")
    _rendre(vue)
    touche = vue.face_sous(150, 150)
    if touche is None:
        pytest.skip("rendu hors écran sans profondeur sur ce poste")
    assert touche["face"] == 6 and touche["piece"] == 1
    vue.montrer_piece(1, False)
    _rendre(vue)
    assert vue.face_sous(150, 150)["piece"] == 2
    assert vue.face_sous(1, 1) is None


def test_vue_reperage_et_designation(vue):
    """VG5 : faces dessinées par-dessus, survol, désignation sans clic ; face inconnue = rien."""
    from vue3d.hub_vue_geometrie import texte_face
    vue.montrer_faces([1, 2, 99])
    vue.montrer_survol(8)
    assert set(vue._acteurs_choix) == {"choix", "survol"}
    vue.montrer_faces([])
    vue.montrer_survol(None)
    assert vue._acteurs_choix == {}
    choix = vue.designer(8)
    assert choix["piece"] == 2 and np.allclose(choix["position"][0], 2.5)
    assert texte_face(vue.geometrie, 8) == "Face 8 · plan\nPièce : Cube B"
    assert vue.designer(99) is None and vue.resume()["selection"] is None


@pytest.fixture
def fabrique():
    pytest.importorskip("vtkmodules.vtkRenderingCore")
    from PySide6.QtWidgets import QApplication, QWidget
    from vtkmodules.vtkRenderingCore import vtkRenderWindow
    from bureau import hub_gui_vue3d as g

    QApplication.instance() or QApplication([])

    def creer():
        fenetre = vtkRenderWindow()
        fenetre.SetOffScreenRendering(1)
        return g.ZoneRendu(widget=QWidget(), fenetre=fenetre, rendre=lambda: None, fermer=lambda: None)
    return creer


def test_onglet_arbre_et_choix_des_faces(fabrique):
    """GG4, GG5 : arbre pièces / faces ; choisir dans l'arbre = choisir dans la
    vue ; Ctrl ajoute ou retire ; cocher une pièce la cache ; vider."""
    from PySide6.QtCore import Qt
    from bureau.hub_gui_geometrie import OngletGeometrie
    onglet = OngletGeometrie(Path("deux_cubes.step"), fabrique_zone=fabrique, lancer=False)
    onglet.afficher(geometrie_deux_cubes())
    assert onglet.pile.currentIndex() == 1
    assert onglet.arbre.topLevelItemCount() == 4 and onglet.arbre.topLevelItem(0).childCount() == 6  # + Sélections nommées, Repères locaux
    assert "2 pièce(s), 12 faces" in onglet.etiquette_geometrie.text()
    onglet._lignes_faces[8].setSelected(True)
    assert onglet.faces_choisies == [8] and "Face 8" in onglet.etiquette_faces.text()
    assert onglet.basculer_face(3) and onglet.faces_choisies == [8, 3]
    assert onglet._lignes_faces[3].isSelected()
    assert not onglet.basculer_face(8) and onglet.faces_choisies == [3]
    onglet.choisir_faces([1, 2, 404])                                   # inconnue ignorée
    assert onglet.faces_choisies == [1, 2] and "2 faces" in onglet.etiquette_faces.text()
    onglet._lignes_pieces[2].setCheckState(0, Qt.Unchecked)
    assert not onglet.vue.pieces_cao[2].visible
    onglet.arbre.clearSelection()
    onglet._lignes_pieces[2].setSelected(True)                          # une pièce = ses faces
    assert onglet.faces_choisies == list(range(7, 13))
    onglet.choisir_faces([])
    assert not onglet.bouton_vider.isEnabled()
    onglet.fermer()


def test_onglet_echec_montre_le_motif(fabrique):
    """GG2 : le motif s'affiche dans l'onglet, « Relire » est proposé."""
    from bureau.hub_gui_geometrie import OngletGeometrie
    onglet = OngletGeometrie(Path("x.step"), fabrique_zone=fabrique, lancer=False)
    onglet.echec("Gmsh n'est pas installé")
    assert onglet.pile.currentIndex() == 0
    assert "Gmsh n'est pas installé" in onglet.etiquette_attente.text()
    assert not onglet.bouton_relire.isHidden() and onglet.bouton_arreter.isHidden()
    onglet.fermer()


def test_onglet_lecture_reelle_en_tache_de_fond(fabrique, plaque_step, tmp_path, monkeypatch):
    """GG2 : la lecture tourne dans un fil ; l'onglet affiche la géométrie à la fin."""
    from PySide6.QtCore import QCoreApplication
    from bureau.hub_gui_geometrie import OngletGeometrie
    monkeypatch.setattr(hl, "dossier_cache", lambda: tmp_path / "cache")
    onglet = OngletGeometrie(plaque_step, fabrique_zone=fabrique)
    assert onglet.pile.currentIndex() == 0                              # attente d'abord
    assert onglet.tache.wait(120000)
    QCoreApplication.processEvents()
    assert onglet.pile.currentIndex() == 1 and len(onglet.geometrie.faces) == 7
    onglet.fermer()


def test_page_modele_ouvre_un_step_dans_un_onglet_de_geometrie(fabrique, tmp_path, monkeypatch):
    """GM18 : la page Modèle accepte un .step et crée un OngletGeometrie ; un
    .rad garde son onglet de modèle."""
    from bureau import hub_gui_geometrie
    from bureau.hub_gui_modele import PageModele
    from bureau.hub_gui_vue3d import est_modele
    monkeypatch.setattr(hub_gui_geometrie.OngletGeometrie, "lancer_lecture", lambda self: None)
    cao = tmp_path / "piece.STEP"
    cao.write_text("x")
    assert est_modele(cao) and not est_modele(tmp_path / "r.vtkhdf")
    page = PageModele()
    page.fabrique_zone = fabrique
    onglet = page.ouvrir(cao)
    assert isinstance(onglet, hub_gui_geometrie.OngletGeometrie) and page.nombre() == 1
    assert page.ouvrir(cao) is onglet                                   # U5 : pas de doublon
    page.fermer_tout()
    assert page.nombre() == 0


# =============================================================================
# Lot M2 : sélections nommées et fichier modèle (GG8–GG11, GM19, U25)
# =============================================================================

@pytest.fixture
def etude_cao(tmp_path):
    """(cao, fichier modèle) d'une étude : geometrie/deux_cubes.step, modele/deux_cubes.shm."""
    cao = tmp_path / "Etude" / "geometrie" / "deux_cubes.step"
    cao.parent.mkdir(parents=True)
    cao.write_text("ISO-10303-21; deux cubes", encoding="utf-8")
    return cao, tmp_path / "Etude" / "modele" / "deux_cubes.shm"


def test_onglet_selections_nommees(fabrique, etude_cao):
    """GG10 : nommer, choisir par l'arbre, renommer, remplacer, supprimer ;
    GG3 : rien n'est écrit avant « Enregistrer » ; GG11 : fermeture consultée."""
    from PySide6.QtWidgets import QMessageBox
    from bureau.hub_gui_geometrie import OngletGeometrie
    from mailleur import hub_fichier_modele as fm
    cao, chemin = etude_cao
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    titres = []
    onglet.titre_change.connect(titres.append)
    onglet.afficher(geometrie_deux_cubes())
    assert not onglet.bouton_nommer.isEnabled()                          # rien de choisi
    onglet.choisir_faces([1, 2])
    selection = onglet.nommer_choix("Encastrement")
    assert selection.numeros() == [1, 2] and onglet.modifie and titres == ["deux_cubes.step *"]
    assert onglet._ligne_selections.childCount() == 1
    assert not chemin.exists()                                           # GG3
    assert onglet.enregistrer() == chemin and not onglet.modifie
    assert fm.lire(chemin).selection("Encastrement").numeros() == [1, 2]
    assert "enregistré" in onglet.etiquette_modele.text()
    # Choisir la sélection dans l'arbre choisit ses faces.
    onglet.choisir_faces([])
    onglet._ligne_selections.child(0).setSelected(True)
    assert onglet.faces_choisies == [1, 2] and onglet.selection_courante is selection
    assert onglet.renommer_selection("Appui") and onglet._ligne_selections.child(0).text(0) == "Appui"
    onglet.choisir_faces([7])
    onglet.remplacer_par_choix()
    assert selection.numeros() == [7] and onglet.modifie
    # GG11 : Annuler garde l'onglet ; Ne pas enregistrer le laisse fermer.
    onglet._demander_fermeture = lambda: QMessageBox.Cancel
    assert not onglet.peut_fermer()
    onglet._demander_fermeture = lambda: QMessageBox.Discard
    assert onglet.peut_fermer()
    onglet.supprimer_selection()
    assert onglet.modele.selections == [] and onglet.selection_courante is None
    onglet.fermer()


def test_onglet_nom_refuse_affiche_un_message(fabrique, etude_cao, monkeypatch):
    """MF5 via GG10 : un doublon est refusé avec un message, rien n'est créé."""
    from bureau.hub_gui_geometrie import OngletGeometrie
    cao, chemin = etude_cao
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    messages = []
    monkeypatch.setattr(onglet, "_avertir", messages.append)
    onglet.afficher(geometrie_deux_cubes())
    onglet.choisir_faces([1])
    onglet.nommer_choix("A")
    assert onglet.nommer_choix(" a ") is None and len(messages) == 1
    monkeypatch.setattr(onglet, "_demander_nom", lambda _t, defaut: None)  # Annuler
    assert onglet.nommer_choix() is None and len(onglet.modele.selections) == 1
    onglet.fermer()


def test_onglet_relit_le_modele_et_recale(fabrique, etude_cao):
    """GG8, GG9 : le fichier modèle est relu ; une face renumérotée est
    retrouvée par son repère et le changement est dit."""
    from bureau.hub_gui_geometrie import OngletGeometrie
    from mailleur import hub_fichier_modele as fm
    cao, chemin = etude_cao
    g = geometrie_deux_cubes()
    modele = fm.nouveau(chemin, cao)
    ancienne = fm.face_retenue(g, 3)
    ancienne.face = 33                                                   # numéro d'une « ancienne » CAO
    modele.ajouter_selection("Bride", [ancienne])
    fm.ecrire(modele)
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    onglet.afficher(g)
    assert onglet.modele.selection("Bride").numeros() == [3] and onglet.modifie
    assert "face 33 devenue face 3" in onglet.etiquette_modele.text()
    onglet.fermer()


def test_onglet_modele_illisible_jamais_remplace(fabrique, etude_cao):
    """GG8 : un fichier modèle abîmé est signalé, et l'enregistrement est refusé."""
    from bureau.hub_gui_geometrie import OngletGeometrie
    cao, chemin = etude_cao
    chemin.parent.mkdir(parents=True)
    chemin.write_text("abîmé", encoding="utf-8")
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    onglet.afficher(geometrie_deux_cubes())
    assert "illisible" in onglet.etiquette_modele.text()
    assert not onglet.bouton_enregistrer.isEnabled() and onglet.enregistrer() is None
    assert chemin.read_text(encoding="utf-8") == "abîmé"
    onglet.fermer()


def test_page_modele_ouvre_un_fichier_modele(fabrique, etude_cao, monkeypatch):
    """GM19 : ouvrir le .shm ouvre l'onglet de sa CAO avec ce fichier modèle ;
    la règle de la page donne le fichier modèle d'une CAO ; .shm abîmé refusé."""
    from bureau import hub_gui_geometrie
    from bureau.hub_gui_modele import PageModele
    from mailleur import hub_fichier_modele as fm
    monkeypatch.setattr(hub_gui_geometrie.OngletGeometrie, "lancer_lecture", lambda self: None)
    cao, chemin = etude_cao
    autre = chemin.with_name("autre_nom.shm")
    fm.ecrire(fm.nouveau(autre, cao))
    page = PageModele()
    page.fabrique_zone = fabrique
    onglet = page.ouvrir(autre)
    assert onglet.chemin == cao and onglet.chemin_modele == autre
    assert page.ouvrir(cao) is onglet                                    # U5
    page.fermer_tout()
    page.regle_modele = lambda c: Path(c).parent.parent / "modele" / (Path(c).stem + ".shm")
    assert page.ouvrir(cao).chemin_modele == chemin
    page.fermer_tout()
    messages = []
    monkeypatch.setattr(page, "_avertir", lambda titre, message: messages.append(message))
    autre.write_text("{}", encoding="utf-8")
    assert page.ouvrir(autre) is None and messages


def test_page_fermeture_consulte_l_onglet(fabrique, etude_cao, monkeypatch):
    """U25 : la croix d'un onglet modifié le consulte ; peut_tout_fermer aussi."""
    from bureau import hub_gui_geometrie
    from bureau.hub_gui_modele import PageModele
    monkeypatch.setattr(hub_gui_geometrie.OngletGeometrie, "lancer_lecture", lambda self: None)
    cao, chemin = etude_cao
    page = PageModele()
    page.fabrique_zone = fabrique
    onglet = page.ouvrir(cao)
    onglet.afficher(geometrie_deux_cubes())
    onglet.choisir_faces([1])
    onglet.nommer_choix("A")
    assert page.onglets.tabText(0) == "deux_cubes.step *"
    monkeypatch.setattr(onglet, "peut_fermer", lambda: False)
    assert not page.fermer_onglet(0) and page.nombre() == 1
    assert not page.peut_tout_fermer()
    page.fermer_tout()                                                   # sans redemander
    assert page.nombre() == 0


# =============================================================================
# Lot M3 : maillage (OG8–OG10, LM7, GG12–GG15)
# =============================================================================

def test_ouvrier_mailler_arguments(tmp_path):
    """OG2 : « mailler » sans réglages ou avec des réglages illisibles = code 4."""
    assert og.principal(["mailler", "a.step", "b.npz"]) == og.CODE_ARGUMENTS
    (tmp_path / "r.json").write_text("{}", encoding="utf-8")
    assert og.principal(["mailler", "a.step", "b.npz", str(tmp_path / "r.json")]) == og.CODE_ARGUMENTS


def test_maillage_reel_par_gmsh(plaque_step, tmp_path):
    """OG8, LM7 : tétraèdres quadratiques ; faces de la géométrie retrouvées
    (mêmes numéros) ; le .inp écrit est relu par inp2rad sans erreur de format."""
    from mailleur import hub_maillage_cao as mc
    geometrie = hl.lire_geometrie(plaque_step, utiliser_cache=False)
    trou = next(t for t, f in geometrie.faces.items() if f.genre == "Cylinder")
    etapes = []
    m = hl.mailler(plaque_step, {"taille": 10, "taille_min": 1, "ordre": 2, "finesse": 12,
                                 "raffinements": [{"faces": [trou], "taille": 2}]}, etapes.append)
    assert m.type_abaqus == "C3D10" and len(m.elements) > 100 and m.resume()["qualite_min"] > 0
    assert set(m.faces_tags.tolist()) == set(geometrie.faces)                # MC2
    rangs, vides = m.noeuds_de_faces([trou])
    assert not vides and np.allclose(np.hypot(m.noeuds[rangs, 0] - 50, m.noeuds[rangs, 1] - 25), 8, atol=0.05)
    assert any("tétraèdres" in e for e in etapes)
    texte, remarques = mc.texte_inp(m, {t: p.nom for t, p in geometrie.pieces.items()}, [("Trou", [trou])])
    assert not remarques and "*Nset, Nset=Trou" in texte
    assert "*Surface, Name=Trou, Type=Element" in texte                     # MC11 (lot M4)


def test_maillage_refuse_une_cao_sans_volume(tmp_path):
    """OG10 : surfaces seules = message clair."""
    gmsh = pytest.importorskip("gmsh")
    chemin = tmp_path / "coque.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.addRectangle(0, 0, 0, 10, 10)
        gmsh.model.occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    with pytest.raises(hl.ErreurMailleur, match="aucun volume"):
        hl.mailler(chemin, {"taille": 2, "taille_min": 0.5})


def test_onglet_section_maillage(fabrique, etude_cao, monkeypatch):
    """GG12 : réglages proposés puis rangés dans le modèle ; GG15 : raffinement
    qui suit la sélection ; GG14 : périmé si les réglages changent, .inp écrit
    à côté du fichier modèle et jamais par-dessus un .inp étranger."""
    from test_hub_maillage_cao import maillage
    from bureau.hub_gui_geometrie import OngletGeometrie
    cao, chemin = etude_cao
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    messages = []
    monkeypatch.setattr(onglet, "_avertir", messages.append)
    onglet.afficher(geometrie_deux_cubes())
    assert onglet.champ_taille.value() > 0 and not onglet.modifie         # proposé, pas « modifié »
    assert onglet.chemin_maillage == chemin.with_suffix(".inp")
    onglet.choisir_faces([10])  # face présente dans le maillage de test
    onglet.nommer_choix("Appui")
    assert onglet.raffiner_selection(0.5) and onglet.modele.maillage["raffinements"] == [
        {"selection": "Appui", "taille": 0.5, "actif": True}]
    onglet.renommer_selection("Base")
    assert onglet.reglages().raffinements == [{"selection": "Base", "taille": 0.5, "actif": True}]
    assert "Raffinement 1 · Base" in onglet._lignes_maillage[("raffinement", 0)].text(0)   # GG19 : l'arbre suit
    assert not onglet.bouton_inp.isEnabled()
    onglet.recevoir_maillage(maillage())
    assert onglet.bouton_inp.isEnabled() and "2 éléments C3D4" in onglet.etiquette_maillage.text()
    assert onglet.ecrire_inp() == chemin.with_suffix(".inp") and "Maillage écrit" in onglet.etiquette_maillage.text()
    assert onglet.choisir_ligne(("piece", 1))
    onglet.champ_taille.setValue(onglet.champ_taille.value() * 2)
    assert onglet.maillage_perime() and not onglet.bouton_inp.isEnabled() and onglet.ecrire_inp() is None
    onglet.recevoir_maillage(maillage())
    chemin.with_suffix(".inp").write_text("*Heading\nPrePoMax\n", encoding="utf-8")
    assert onglet.ecrire_inp() is None and "pas été écrit" in messages[-1]
    onglet.supprimer_selection()
    assert onglet.reglages().raffinements == []
    assert onglet.choisir_ligne(("piece", 1))
    onglet.champ_taille_min.setValue(onglet.champ_taille.value() * 10)    # MC1 : refusé avant de lancer
    assert not onglet.lancer_maillage() and "Taille mini" in onglet.etiquette_maillage.text()
    onglet.fermer()


def test_onglet_maillage_reel_en_tache_de_fond(fabrique, plaque_step, tmp_path, monkeypatch):
    """GG13 : « Mailler » tourne dans un fil ; le résultat est montré."""
    from PySide6.QtCore import QCoreApplication
    from bureau.hub_gui_geometrie import OngletGeometrie
    monkeypatch.setattr(hl, "dossier_cache", lambda: tmp_path / "cache")
    onglet = OngletGeometrie(plaque_step, fabrique_zone=fabrique, lancer=False,
                             chemin_modele=tmp_path / "plaque.shm")
    onglet.afficher(hl.lire_geometrie(plaque_step))
    onglet.champ_taille.setValue(12)
    onglet.champ_taille_min.setValue(1)
    assert onglet.lancer_maillage() and onglet.bouton_arreter_maillage.isVisibleTo(onglet)
    assert onglet.tache_maillage.wait(120000)
    QCoreApplication.processEvents()
    assert onglet.maillage is not None and onglet.vue._acteurs_maillage
    assert onglet.ecrire_inp() == tmp_path / "plaque.inp"
    onglet.fermer()



def test_maillage_reel_hexas_par_balayage(plaque_step, tmp_path):
    """OG11, MC12–MC14, LM8 : plaque trouée extrudée depuis sa face du dessus
    = hexaèdres en 3 couches ; sphère (pas un balayage) = tétraèdres et
    avertissement, sans pyramide ; *Surface sur des quadrangles."""
    gmsh = pytest.importorskip("gmsh")
    from mailleur import hub_maillage_cao as mc
    chemin = tmp_path / "plaque_et_bille.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.importShapes(str(plaque_step))
        gmsh.model.occ.addSphere(200, 0, 0, 5)
        gmsh.model.occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    geometrie = hl.lire_geometrie(chemin, utiliser_cache=False)
    dessus = next(t for t, f in geometrie.faces.items()
                  if f.genre == "Plane" and abs(geometrie.point_de_face(t)[2] - 10) < 1e-6)
    bille = next(t for t, f in geometrie.faces.items() if f.genre == "Sphere")
    etapes = []
    m = hl.mailler(chemin, {"taille": 6, "taille_min": 0.5, "ordre": 1, "finesse": 12,
                            "hexas": [dessus, bille], "couches": 3}, etapes.append)
    plaque = geometrie.piece_de_face(dessus)
    dans_plaque = m.elements_pieces == plaque
    assert set(m.elements_types[dans_plaque].tolist()) == {8}                # que des hexaèdres
    assert set(m.elements_types[~dans_plaque].tolist()) == {4}               # bille en tétraèdres
    hexas = m.elements[dans_plaque][:, :8]
    assert np.allclose(np.unique(np.round(m.noeuds[hexas.ravel(), 2], 6)), [0, 10 / 3, 20 / 3, 10])
    assert m.resume()["qualite_min"] > 0                                     # jacobiens positifs
    assert any("pas un balayage" in a for a in m.avertissements)
    assert any("balayage" in e for e in etapes)
    cotes, orphelins = mc.faces_d_elements(m, [dessus])
    # La source est la base (S1) ou le dessus (S2) des hexaèdres selon le sens du balayage.
    assert orphelins == 0 and cotes and len({c for _e, c in cotes}) == 1 <= len(cotes)
    assert {c for _e, c in cotes} <= {"S1", "S2"}
    texte, _ = mc.texte_inp(m, {t: p.nom for t, p in geometrie.pieces.items()}, [("Dessus", [dessus])])
    assert "Type=C3D8" in texte and "Type=C3D4" in texte


def test_onglet_hexas_depuis_les_faces_choisies(fabrique, etude_cao):
    """GG16, GG20 : une ligne d'extrusion prend les faces choisies (rangées
    dans le modèle ; l'ordre choisi est gardé : C3D20 en quadratique) ; ses
    couches comptent dans la signature du maillage ; supprimée = tout en
    tétraèdres."""
    from test_hub_maillage_cao import maillage
    from bureau.hub_gui_geometrie import BALAYAGE, FICHE_BALAYAGE, OngletGeometrie
    cao, chemin = etude_cao
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    onglet.afficher(geometrie_deux_cubes())
    assert onglet.ajouter_balayage("extrusion") == 0                      # sans face : ligne vide
    assert "sans face" in onglet._lignes_maillage[(BALAYAGE, 0)].text(1)
    assert not onglet.bouton_prendre_faces.isEnabled() and not onglet.prendre_faces_choisies()
    onglet.choix_ordre.setCurrentIndex(1)
    onglet.choisir_faces([2])
    assert onglet.bouton_prendre_faces.isEnabled() and onglet.prendre_faces_choisies()
    assert onglet.choix_ordre.currentData() == 2 and onglet.modifie
    ligne = onglet.modele.maillage["balayages"][0]
    assert [f["face"] for f in ligne["faces"]] == [2] and ligne["faces"][0]["genre"] == "Plane"
    assert ligne["nom"] == "Extrusion 1" and onglet.fiches.currentIndex() == FICHE_BALAYAGE
    assert "Face 2" in onglet.etiquette_faces_balayage.text()
    assert not onglet.groupe_revolution.isVisibleTo(onglet)             # extrusion : pas d'axe
    onglet.recevoir_maillage(maillage())
    onglet.champ_couches.setValue(4)
    assert onglet.modele.maillage["balayages"][0]["couches"] == 4 and onglet.maillage_perime()
    assert "4 couches" in onglet._lignes_maillage[(BALAYAGE, 0)].text(1)
    onglet.supprimer_ligne((BALAYAGE, 0))
    assert onglet.modele.maillage["balayages"] == [] and (BALAYAGE, 0) not in onglet._lignes_maillage
    onglet.fermer()


def test_onglet_arbre_de_construction(fabrique, etude_cao):
    """GG19, GG20 : lignes désactivées, dupliquées (désactivées), supprimées ;
    une face dans deux lignes actives refusée en clair ; le choix d'une ligne
    montre ses faces ; l'état de la ligne vient du rapport du maillage."""
    from test_hub_maillage_cao import maillage
    from bureau.hub_gui_geometrie import (BALAYAGE, FICHE_GEOMETRIE, FICHE_RAFFINEMENT, PIECE,
                                          OngletGeometrie, RAFFINEMENT)
    cao, chemin = etude_cao
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    onglet.afficher(geometrie_deux_cubes())
    assert not onglet.ajouter_raffinement()                               # pas de sélection nommée
    onglet.choisir_faces([1, 3])
    onglet.nommer_choix("Bord")
    assert onglet.ajouter_raffinement(taille=0.2)
    assert onglet.onglets_arbres.currentIndex() == 1 and onglet.fiches.currentIndex() == FICHE_RAFFINEMENT
    assert onglet.choix_selection_raffinement.currentText() == "Bord"
    onglet.champ_taille_raffinement.setValue(0.3)
    assert onglet.modele.maillage["raffinements"][0]["taille"] == 0.3
    assert not onglet.basculer_actif((RAFFINEMENT, 0))
    assert onglet.modele.maillage["raffinements"][0]["actif"] is False
    assert onglet._lignes_maillage[(RAFFINEMENT, 0)].font(0).strikeOut()  # grisée et barrée
    onglet.choisir_faces([2])
    assert onglet.ajouter_balayage("revolution") == 0
    assert onglet.groupe_revolution.isVisibleTo(onglet) and "automatique" in onglet.etiquette_axe.text()
    copie = onglet.dupliquer_ligne((BALAYAGE, 0))
    assert copie == (BALAYAGE, 1) and onglet.modele.maillage["balayages"][1]["actif"] is False
    assert onglet.modele.maillage["balayages"][1]["nom"] == "Révolution 1 (copie)"
    onglet.basculer_actif((BALAYAGE, 1))                                  # face 2 dans deux lignes actives
    assert not onglet.lancer_maillage() and "désactivez" in onglet.etiquette_etat.text()
    onglet.supprimer_ligne((BALAYAGE, 1))
    assert onglet._courante == (PIECE, 1)
    onglet.choisir_faces([])
    assert onglet.choisir_ligne((BALAYAGE, 0)) and onglet.faces_choisies == [2]   # la ligne est montrée
    m = maillage()
    m.rapport = {"Révolution 1": {"balayes": [1], "tetras": [2], "completes": [1]}}
    onglet.recevoir_maillage(m)
    etat = onglet.etiquette_etat_balayage.text()
    assert "En hexas" in etat and "Restées en tétraèdres" in etat and "360°" in etat
    assert onglet._lignes_maillage[("piece", 1)].text(1).endswith("hexas")
    assert onglet._lignes_maillage[("piece", 2)].text(1).endswith("tétras")
    assert "à jour" in onglet.etiquette_etat.text()
    onglet.onglets_arbres.setCurrentIndex(0)
    assert onglet.fiches.currentIndex() == FICHE_GEOMETRIE
    onglet.fermer()


def test_maillage_reel_lignes_de_balayage(tmp_path):
    """OG16, MC18 : deux lignes d'extrusion, chacune ses couches, dans le même
    maillage ; ligne désactivée ignorée ; rapport par ligne ; un volume
    touché par deux lignes est refusé en clair."""
    gmsh = pytest.importorskip("gmsh")
    from mailleur import hub_maillage_cao as mc
    chemin = tmp_path / "deux_blocs.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.addBox(0, 0, 0, 10, 10, 10)
        gmsh.model.occ.addBox(20, 0, 0, 10, 10, 10)
        gmsh.model.occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    g = hl.lire_geometrie(chemin, utiliser_cache=False)
    bas = {p: _face(g, p, "Plane", lambda c: abs(c[2]) < 1e-6) for p in g.pieces}
    haut = {p: _face(g, p, "Plane", lambda c: abs(c[2] - 10) < 1e-6) for p in g.pieces}
    un, deux = sorted(g.pieces)
    reglages = mc.ReglagesMaillage(taille=5, taille_min=0.5, balayages=[
        mc.balayage("extrusion", [{"face": bas[un]}], "A", couches=2),
        mc.balayage("extrusion", [{"face": bas[deux]}], "B", couches=5),
        mc.balayage("extrusion", [{"face": haut[deux]}], "C", couches=9, actif=False)])
    reglages.valider([])
    m = hl.mailler(chemin, reglages.pour_ouvrier({}))
    for piece, couches in ((un, 2), (deux, 5)):
        dedans = m.elements_pieces == piece
        assert set(m.elements_types[dedans].tolist()) == {8}
        z = np.unique(np.round(m.noeuds[m.elements[dedans][:, :8].ravel(), 2], 6))
        assert len(z) == couches + 1                                     # ses propres couches
    assert m.rapport == {"A": {"balayes": [un], "tetras": [], "completes": []},
                         "B": {"balayes": [deux], "tetras": [], "completes": []}}
    reglages.balayages[2]["actif"] = True
    reglages.balayages[1]["actif"] = False
    reglages.balayages[0]["faces"].append({"face": haut[deux]})          # B ôté : A et C touchent le bloc 2
    with pytest.raises(mc.ErreurMaillageCAO, match="départ de"):
        reglages.pour_ouvrier({})
    reglages.balayages[0]["faces"][-1] = {"face": bas[deux]}  # deux faces distinctes du même volume
    with pytest.raises(hl.ErreurMailleur, match="une seule ligne par pièce"):
        hl.mailler(chemin, reglages.pour_ouvrier({}))


def test_maillage_reel_hexas_quadratiques(plaque_step):
    """OG12, MC4 : hexaèdres à 20 nœuds (pas 27) ; milieux des arêtes droites
    au milieu, dans l'ordre Abaqus."""
    pytest.importorskip("gmsh")
    from mailleur import hub_maillage_cao as mc
    geometrie = hl.lire_geometrie(plaque_step, utiliser_cache=False)
    dessus = next(t for t, f in geometrie.faces.items()
                  if f.genre == "Plane" and abs(geometrie.point_de_face(t)[2] - 10) < 1e-6)
    m = hl.mailler(plaque_step, {"taille": 10, "taille_min": 1, "ordre": 2, "finesse": 12,
                                 "hexas": [dessus], "couches": 1})
    assert [t for t, _n in m.composition()] == ["C3D20"] and m.resume()["qualite_min"] > 0
    texte, _ = mc.texte_inp(m, {}, [])
    lignes = texte.splitlines()
    i = lignes.index("*Element, Type=C3D20, Elset=Solide_1")
    numeros = [int(v) for v in "".join(lignes[i + 1:i + 4]).replace(" ", "").split(",")[1:]]
    x = {int(n): p for n, p in zip(m.noeuds_ids, m.noeuds)}
    for rang, (a, b) in zip((16, 17, 18, 19), [(0, 4), (1, 5), (2, 6), (3, 7)]):   # arêtes verticales, droites
        assert np.allclose(x[numeros[rang]], (x[numeros[a]] + x[numeros[b]]) / 2), rang



# =============================================================================
# Lots M5 et M6b : arêtes, assemblages, révolution complète
# =============================================================================

def test_aretes_et_paires_sans_gmsh(tmp_path):
    """GT9 : paires filtrées par le jeu, gardées par le fichier ; GT10 :
    arête la plus proche, axe d'une arête droite, None sinon."""
    g = geometrie_deux_cubes()
    g.vis_a_vis = [(2, 7, 0.0), (5, 12, 0.5)]
    g.chevauchements = [(1, 2, 3.0)]
    assert g.paires_en_vis_a_vis(0.1) == [(2, 7, 0.0)]
    relu = hg.lire(hg.ecrire(g, tmp_path / "g.npz"))
    assert relu.vis_a_vis == g.vis_a_vis and relu.chevauchements == g.chevauchements
    assert g.arete_la_plus_proche((0.5, 0.1, 0.0)) == (1, pytest.approx(0.1))
    assert g.arete_la_plus_proche((2.5, 0.0, 0.0), [1])[0] == 1
    a, b = g.axe_d_arete(1)
    assert sorted([tuple(a), tuple(b)]) == [(0, 0, 0), (1, 0, 0)]
    assert g.axe_d_arete(99) is None
    g.points = g.points.copy()
    g.segments = np.array([(0, 1), (1, 2)], dtype=np.int64)               # arête 5 en L : pas droite
    g.aretes_segments = np.array([5, 5], dtype=np.int64)
    assert g.axe_d_arete(5) is None


@pytest.fixture(scope="module")
def assemblage_step(tmp_path_factory):
    """Socle + bloc posé dessus (contact partiel) + bloc collé à côté + plaque
    trouée avec goupille + deux cubes qui se chevauchent."""
    try:
        import gmsh
    except (ImportError, OSError) as erreur:
        pytest.skip(f"gmsh indisponible : {erreur}")
    chemin = tmp_path_factory.mktemp("cao") / "assemblage.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        o = gmsh.model.occ
        o.addBox(0, 0, 0, 20, 20, 10)
        o.addBox(5, 5, 10, 10, 10, 5)
        o.addBox(20, 0, 0, 10, 20, 10)
        plaque = o.addBox(40, 0, 0, 30, 20, 5)
        o.cut([(3, plaque)], [(3, o.addCylinder(55, 10, -1, 0, 0, 7, 4))])
        o.addCylinder(55, 10, -3, 0, 0, 10, 4)
        o.addBox(80, 0, 0, 10, 10, 10)
        o.addBox(85, 5, 5, 10, 10, 10)
        o.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    return chemin


def _face(g, piece, genre, test):
    return next(t for t in g.pieces[piece].faces if g.faces[t].genre == genre and test(g.point_de_face(t)))


def test_assemblage_reel_vis_a_vis_chevauchement_collage_contact(assemblage_step, tmp_path):
    """OG13 : 3 paires (plan partiel, plan entier, cylindre dans le trou),
    pas les faces coplanaires côte à côte ; chevauchement signalé. OG15 :
    collage = nœuds communs, numéros d'origine gardés ; MC16 : contact en
    deux *Surface ; hexas collés à des tétras : pyramides (OG19)."""
    from mailleur import hub_maillage_cao as mc
    g = hl.lire_geometrie(assemblage_step, utiliser_cache=False)
    pieces_des_paires = sorted(tuple(sorted(g.faces[a].pieces + g.faces[b].pieces)) for a, b, _j in g.vis_a_vis)
    assert len(g.vis_a_vis) == 3 and all(j < 1e-6 for _a, _b, j in g.vis_a_vis)
    assert len(g.chevauchements) == 1 and abs(g.chevauchements[0][2] - 125) < 1e-3
    assert any("chevauchent" in a for a in g.avertissements)
    assert not any("Intersection is empty" in a for a in g.avertissements)
    socle, cote = next((a, b) for a, b, _j in g.vis_a_vis
                       if {g.faces[a].pieces[0], g.faces[b].pieces[0]} == {1, 3})
    dessus, bloc = next((a, b) for a, b, _j in g.vis_a_vis
                        if {g.faces[a].pieces[0], g.faces[b].pieces[0]} == {1, 2})
    assert len(pieces_des_paires) == 3
    m = hl.mailler(assemblage_step, {"taille": 3, "taille_min": 0.3,
                                     "liaisons": [{"genre": "collee", "a": socle, "b": cote},
                                                  {"genre": "contact", "a": dessus, "b": bloc}]})
    assert set(m.faces_tags.tolist()) == set(g.faces)                     # OG15 : numéros d'origine
    assert set(m.elements_pieces.tolist()) == set(g.pieces)
    commun = np.intersect1d(m.noeuds_de_faces([socle])[0], m.noeuds_de_faces([cote])[0])
    assert len(commun) == len(m.noeuds_de_faces([socle])[0]) > 3          # nœuds communs
    assert not len(np.intersect1d(m.noeuds_de_faces([dessus])[0], m.noeuds_de_faces([bloc])[0]))
    pieces_de_face = {t: f.pieces for t, f in g.faces.items()}
    texte, remarques = mc.texte_inp(m, {}, [], "", liaisons=[("collee", socle, cote), ("contact", dessus, bloc)],
                                    pieces_de_face=pieces_de_face)
    assert not remarques and "*Surface, Name=CONTACT_2_A, Type=Element" in texte
    cotes = mc.faces_d_elements(m, [socle], [1])[0]
    assert cotes and {e for e, _c in cotes} <= set(m.elements_ids[m.elements_pieces == 1].tolist())
    plat = _face(g, 1, "Plane", lambda p: abs(p[2]) < 1e-6)                # dessous du socle
    mixte = hl.mailler(assemblage_step, {"taille": 3, "taille_min": 0.3, "hexas": [plat],
                                         "liaisons": [{"genre": "collee", "a": socle, "b": cote}]})
    assert set(mixte.elements_types[mixte.elements_pieces == 3]) == {4, 5}   # OG19 (test_hub_m8_transitions)


@pytest.fixture(scope="module")
def quart_de_tube_step(tmp_path_factory):
    """Quart de tube (rayons 20 et 30, hauteur 30, axe z) ; profil dans le plan y = 0."""
    try:
        import gmsh
    except (ImportError, OSError) as erreur:
        pytest.skip(f"gmsh indisponible : {erreur}")
    chemin = tmp_path_factory.mktemp("cao") / "quart.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        o = gmsh.model.occ
        profil = o.addRectangle(20, 0, 0, 10, 30)
        o.rotate([(2, profil)], 0, 0, 0, 1, 0, 0, np.pi / 2)
        o.revolve([(2, profil)], 0, 0, 0, 0, 0, 1, np.pi / 2)
        o.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    return chemin


def test_revolution_complete_reelle(quart_de_tube_step):
    """OG14, MC15 : quart en hexas complété sur 360° ; taille le long du
    balayage = taille maxi des secteurs au plus grand rayon ; maillage fermé
    (chaque face d'élément vue une ou deux fois, faces vues une fois = peau)."""
    from collections import Counter

    from mailleur import hub_maillage_cao as mc
    g = hl.lire_geometrie(quart_de_tube_step, utiliser_cache=False)
    profil = _face(g, 1, "Plane", lambda p: abs(p[1]) < 1e-6 and p[0] > 1)
    reglages = {"taille": 5, "taille_min": 0.5, "hexas": [profil], "taille_balayage": 4,
                "revolution_complete": True}
    m = hl.mailler(quart_de_tube_step, reglages)
    assert [t for t, _n in m.composition()] == ["C3D8"]
    angles = np.unique(np.round(np.degrees(np.arctan2(m.noeuds[:, 1], m.noeuds[:, 0])), 3))
    assert len(angles) == 48                                              # 12 secteurs par quart x 4
    assert len(np.unique(np.round(m.noeuds, 6), axis=0)) == len(m.noeuds)  # pas de doublon
    vues = Counter(tuple(sorted(e[list(c)])) for e, k in zip(m.elements, m.elements_types)
                   for c in mc.FACES_ABAQUS[int(k)].values())
    assert set(vues.values()) <= {1, 2} and sum(v == 1 for v in vues.values()) == len(m.peau)
    assert any("révolution complétée" in a for a in m.avertissements)
    # Axe donné par une arête droite (un bord vertical du profil) : même tour.
    arete = next(a for a in g.faces[profil].aretes if (axe := g.axe_d_arete(a)) is not None
                 and abs(axe[0][0] - 20) < 1e-6 and abs(axe[1][0] - 20) < 1e-6)
    a, b = g.axe_d_arete(arete)
    decale = [[0, 0, a[2]], [0, 0, b[2]]]                                  # l'axe vrai est x = y = 0
    m2 = hl.mailler(quart_de_tube_step, dict(reglages, axe=decale))
    assert len(m2.noeuds) == len(m.noeuds)
    m3 = hl.mailler(quart_de_tube_step, dict(reglages, axe=[list(map(float, a)), list(map(float, b))]))
    assert len(m3.elements) < len(m.elements)                              # arête hors axe : quart laissé
    assert any("pas une révolution" in w for w in m3.avertissements)


def test_onglet_assemblage_et_axe(fabrique, etude_cao):
    """GG18 : paires listées, liaison posée sur la sélection, rangée dans le
    modèle ; GG17 : axe par arête droite, refus d'une arête courbe, axe
    automatique ; le clic armé choisit une arête."""
    from bureau.hub_gui_geometrie import OngletGeometrie
    cao, chemin = etude_cao
    g = geometrie_deux_cubes()
    g.vis_a_vis = [(5, 12, 0.0)]                                          # x = 1 contre x = 2 : jeu 0 pour l'essai
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    onglet.afficher(g)
    assert onglet.liste_paires.topLevelItemCount() == 1
    assert not onglet.boutons_liaison["collee"].isEnabled()
    onglet.liste_paires.topLevelItem(0).setSelected(True)
    assert onglet.faces_choisies == [5, 12] and onglet.boutons_liaison["collee"].isEnabled()
    assert onglet.poser_liaison("contact") == 1 and onglet.genre_liaison(12, 5) == "contact"
    assert onglet.modele.maillage["liaisons"][0]["genre"] == "contact" and onglet.modifie
    assert "1 contact" in onglet.etiquette_assemblage.text()
    onglet.champ_jeu.setValue(0)
    onglet.geometrie.vis_a_vis = []
    onglet._remplir_paires()
    assert onglet.liste_paires.topLevelItemCount() == 1                    # liaison posée : toujours là
    onglet.poser_liaison("", [(5, 12)])
    assert onglet.modele.maillage["liaisons"] == [] and onglet.liste_paires.topLevelItemCount() == 0
    assert not onglet.choisir_axe(1)                                      # pas de ligne de révolution choisie
    onglet.choisir_faces([2])
    onglet.ajouter_balayage("revolution")
    assert onglet.choisir_axe(1) and onglet.modele.maillage["balayages"][0]["axe"] is not None
    assert "arête 1" in onglet.etiquette_axe.text()
    onglet.geometrie.segments = np.array([(0, 1), (1, 2), (8, 9)], dtype=np.int64)
    onglet.geometrie.aretes_segments = np.array([1, 1, 13], dtype=np.int64)  # arête 1 devient un L
    assert not onglet.choisir_axe(1) and "pas droite" in onglet.etiquette_axe.text()
    onglet.axe_automatique()
    assert onglet.modele.maillage["balayages"][0]["axe"] is None and "automatique" in onglet.etiquette_axe.text()
    onglet.armer_choix_axe()
    onglet.vue.arete_sous = lambda x, y: 13
    assert onglet.cliquer(10, 10) is None and not onglet._mode_axe
    assert onglet.modele.maillage["balayages"][0]["axe"] is not None and "arête 13" in onglet.etiquette_axe.text()
    onglet.case_revolution.setChecked(True)
    onglet.champ_taille_balayage.setValue(2)
    ligne = onglet.modele.maillage["balayages"][0]
    assert ligne["complet"] and ligne["taille"] == 2 and "360°" in onglet._lignes_maillage[("balayage", 0)].text(1)
    onglet.fermer()


# =============================================================================
# 1.7 : onglet Modèle (GG21, hub_gui_definitions GD1–GD8)
# =============================================================================

def test_onglet_modele_definitions_et_starter(fabrique, etude_cao, monkeypatch):
    """GD1 : lignes rangées dans le .shm ; GD3 : problèmes dits ; GD8 :
    sélection renommée suivie ; GD5 : génération du Starter et de l’Engine
    sans intermédiaire INP ; GD6 : copie retouchée remplacée après question seulement."""
    from test_hub_definitions_cao import ressources_d_essai
    from test_hub_maillage_cao import maillage
    from PySide6.QtCore import Qt
    from bureau import hub_gui_definitions as gd
    from bureau.hub_gui_geometrie import OngletGeometrie
    from mailleur import hub_definitions_cao as dc
    from mailleur import hub_fichier_modele as fm
    cao, chemin = etude_cao
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                             ressources_modele=ressources_d_essai())
    onglet.afficher(geometrie_deux_cubes())
    branche = onglet.branche_modele
    assert onglet.onglets_arbres.isTabEnabled(2) and onglet.onglets_arbres.tabText(2) == "Modèle"
    assert branche._lignes[(gd.PIECE, 1)].text(1) == "—"
    # Matériau sur les pièces des faces choisies (les deux cubes).
    onglet.choisir_faces([1, 7])
    rang = branche.ajouter_materiau()
    assert branche.definitions.materiaux[rang]["pieces"] == [1, 2] and onglet.modifie
    assert branche._lignes[(gd.PIECE, 2)].text(1) == "Matériau 1"
    assert onglet.fiches.currentWidget() is branche.fiche_materiau
    assert branche.choix_materiau.currentData() == "S355 essai"
    branche.choix_loi.setCurrentIndex(branche.choix_loi.findData("johnson_cook"))
    assert branche.definitions.materiaux[0]["loi"] == "johnson_cook"
    # Blocage sur la sélection courante, puis renommée (DC9).
    onglet.choisir_faces([1])
    onglet.nommer_choix("Appui")
    branche.ajouter_condition(dc.BCS)
    assert branche.definitions.conditions[0]["selection"] == "Appui"
    onglet.renommer_selection("Base")
    assert branche.definitions.conditions[0]["selection"] == "Base"
    # Vitesse sans valeur : problème dit sur la ligne et refus d'écrire.
    onglet.selection_courante = None
    onglet.choisir_faces([7])
    branche.ajouter_condition(dc.INIVEL)
    assert branche._lignes[(gd.CONDITION, 1)].text(1) == "⚠"
    branche.champs_vitesse[0].setText("1000")
    branche.champs_vitesse[0].editingFinished.emit()
    assert branche.definitions.conditions[1]["vitesse"] == ["1000", "", ""]
    assert not branche.peut_ecrire()                                     # pas de maillage
    # Le blocage sur sélection : le faux maillage n'a pas de nœud sur la face 1 -> sur pièces.
    branche.courante = (gd.CONDITION, 0)
    branche.poser_fiche()
    branche.radio_pieces.setChecked(True)
    branche.liste_pieces_condition.item(0).setCheckState(Qt.Checked)
    assert branche.definitions.conditions[0] == dc.condition(dc.BCS, "Blocage 1", pieces=[1], ddl=[True] * 6)
    assert branche.problemes() == []
    assert onglet.enregistrer() is not None
    assert fm.lire(chemin).definitions["conditions"][1]["vitesse"] == ["1000", "", ""]
    # La sélection Base correspond à la face 1 de la première pièce.
    m = maillage()
    m.faces_tags[0] = m.peau_faces[0] = 1
    onglet.recevoir_maillage(m)
    onglet.onglets_arbres.setCurrentIndex(3)
    onglet.atelier_calcul.fin.setText("0,02")
    assert onglet.modele.calcul.fin == "0,02"
    assert onglet.bouton_starter.isEnabled()
    assert branche.ecrire_starter(attendre=True)
    copie = branche.copie_starter()
    assert "Starter écrit" in branche.dernier_rapport, branche.dernier_rapport
    moteur = chemin.with_name("deux_cubes_0001.rad")
    assert "/RUN/deux_cubes/1\n0.02" in moteur.read_text(encoding="latin-1")
    assert not onglet.chemin_maillage.exists()
    texte = copie.read_text(encoding="latin-1")
    assert "/BCS/1" in texte and "/INIVEL/TRA/1" in texte and "S355 essai" in texte
    assert dc.etat_starter(copie) == dc.GENERE
    # Retouche à la main : question ; « Annuler » ne touche à rien.
    copie.write_text(texte + "# main\n", encoding="latin-1")
    questions = []
    monkeypatch.setattr(branche, "_demander_remplacement", lambda c: questions.append(c) or False)
    assert not branche.ecrire_starter(attendre=True) and questions == [copie]
    assert copie.read_text(encoding="latin-1").endswith("# main\n")
    monkeypatch.setattr(branche, "_demander_remplacement", lambda c: True)
    assert branche.ecrire_starter(attendre=True)
    assert "_radedit" in branche.dernier_rapport and "# main" not in copie.read_text(encoding="latin-1")
    # Clic droit : désactiver, dupliquer (matériau copié désactivé), supprimer.
    assert branche.basculer_actif((gd.CONDITION, 1)) is False
    assert branche.dupliquer((gd.MATERIAU, 0)) == (gd.MATERIAU, 1)
    assert branche.definitions.materiaux[1]["actif"] is False and branche.problemes() == []
    branche.supprimer((gd.MATERIAU, 1))
    assert len(branche.definitions.materiaux) == 1
    onglet.supprimer_selection() if onglet.selection_courante else None
    onglet.fermer()


# =============================================================================
# 1.8 : choix de points et de pièces (GG22), points de référence et liaisons
# rigides (hub_gui_definitions GD9, GD10)
# =============================================================================

def _avec_sommets(g: hg.Geometrie) -> hg.Geometrie:
    """Les 16 coins des deux cubes comme sommets CAO (tags 1–16, dans l'ordre de `_cube`)."""
    g.sommets = g.points.copy()
    g.sommets_tags = np.arange(1, 17, dtype=np.int64)
    return g


def test_onglet_points_pieces_reference_et_liaison(fabrique, etude_cao):
    """GG22 : modes Points et Pièces, sélection mixte nommée et relue ; GD9 :
    point de référence au point choisi, renommé (la condition suit) ; GD10 :
    liaison RBE2 puis RBE3 ; écriture native des deux .rad."""
    from test_hub_definitions_cao import ressources_d_essai
    from test_hub_maillage_cao import maillage
    from PySide6.QtCore import Qt
    from bureau import hub_gui_definitions as gd
    from bureau.hub_gui_geometrie import OngletGeometrie
    from mailleur import hub_definitions_cao as dc
    from mailleur import hub_fichier_modele as fm
    cao, chemin = etude_cao
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                             ressources_modele=ressources_d_essai())
    onglet.afficher(_avec_sommets(geometrie_deux_cubes()))
    branche = onglet.branche_modele
    # Matériau sur les deux pièces (mode Faces).
    onglet.choisir_faces([1, 7])
    branche.ajouter_materiau()
    # Mode Points : deux coins, Ctrl ajoute.
    onglet.choix_mode.setCurrentIndex(onglet.choix_mode.findData("points"))
    assert onglet.mode_choix == "points"
    onglet.choisir_points([2])
    onglet.choisir_points([3], ajouter=True)
    assert onglet.points_choisis == [2, 3] and onglet.faces_choisies == []
    coins = onglet.nommer_choix("Coins")
    assert coins.sommets() == [2, 3] and coins.resume() == "2 points"
    # Mode Pièces : la pièce 2 entière.
    onglet.choix_mode.setCurrentIndex(onglet.choix_mode.findData("pieces"))
    onglet.choisir_pieces([2, 99])                                       # 99 inconnue : ignorée
    assert onglet.pieces_choisies == [2]
    bloc = onglet.nommer_choix("Bloc")
    assert bloc.volumes() == [2] and bloc.resume() == "1 pièce"
    # Point de référence au coin (1, 1, 1) choisi, puis liaison RBE2 sur « Bloc ».
    onglet.choisir_points([7])
    rang = branche.ajouter_reference()
    assert branche.definitions.references[rang]["xyz"] == ["1", "1", "1"]
    assert onglet.fiches.currentWidget() is branche.fiche_reference
    onglet.selection_courante = bloc
    branche.ajouter_rigide(dc.RBE2)
    r = branche.definitions.rigides[0]
    assert (r["reference"], r["selections"], r["genre"]) == ("RP 1", ["Bloc"], dc.RBE2)
    assert not branche.bloc_ddl_rigide.isHidden()
    # Cocher aussi « Coins » : un seul groupe ; passer en RBE3.
    for i in range(branche.liste_selections_rigide.count()):
        item = branche.liste_selections_rigide.item(i)
        if item.data(gd.ROLE) == "Coins":
            item.setCheckState(Qt.Checked)
    branche.choix_genre_rigide.setCurrentIndex(branche.choix_genre_rigide.findData(dc.RBE3))
    assert sorted(r["selections"]) == ["Bloc", "Coins"] and r["genre"] == dc.RBE3
    # Blocage sur le point de référence ; le renommer : liaison et condition suivent.
    branche.definitions.conditions.append(dc.condition(dc.BCS, "Pilote", selection="RP 1", ddl=[True] * 6))
    branche.courante = (gd.REFERENCE, 0)
    branche.poser_fiche()
    branche.champ_nom_reference.setText("Moyeu")
    branche.champ_nom_reference.editingFinished.emit()
    assert r["reference"] == "Moyeu" and branche.definitions.conditions[0]["selection"] == "Moyeu"
    assert branche.problemes() == [] and branche.definitions.avertissements() == []
    # Enregistré puis relu : sélections mixtes gardées.
    assert onglet.enregistrer() == chemin
    relu = fm.lire(chemin)
    assert [(s.nom, s.sommets(), s.volumes()) for s in relu.selections] == [("Coins", [2, 3], []),
                                                                             ("Bloc", [], [2])]
    # Les deux sommets de Coins sont présents dans le maillage de test.
    m = maillage()
    m.noeuds[2] = [1., 1., 0.]
    onglet.recevoir_maillage(m)
    # GG14 révisé : une sélection nommée après le maillage ne le périme pas,
    # sauf si un raffinement la cite.
    onglet.choisir_pieces([1])
    autre = onglet.nommer_choix("Autre")
    assert not onglet.maillage_perime()
    onglet.selection_courante = autre
    assert onglet.raffiner_selection(0.5) and onglet.maillage_perime()
    onglet.supprimer_selection()
    assert not onglet.maillage_perime()
    assert branche.ecrire_starter(attendre=True), branche.dernier_rapport
    texte = branche.copie_starter().read_text(encoding="latin-1")
    assert "/RBE3/1" in texte and "/BCS/1" in texte and "Moyeu" in texte
    onglet.fermer()


def test_edition_volumique_et_radedit(fabrique, etude_cao, monkeypatch):
    """Sélection, blocage et historique, puis ouverture des deux entrées dans Legacy."""
    from test_hub_maillage_cao import maillage
    from bureau import hub_gui_calcul as gc
    from bureau.hub_gui_geometrie import OngletGeometrie
    from mailleur import hub_definitions_cao as dc, hub_fichier_modele as fm
    from types import SimpleNamespace
    cao, chemin = etude_cao
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                        ressources_modele=SimpleNamespace(materiaux=[], contacts=None))
    o.afficher(geometrie_deux_cubes())
    a = o.atelier_calcul
    assert not any(b.isEnabled() for b in a.legacy)
    o.recevoir_maillage(maillage())
    o.choix_mode.setCurrentIndex(o.choix_mode.findData("elements"))
    o.choisir_entites("elements", [101])
    o.choisir_entites("elements", [102], ajouter=True)
    assert o.elements_choisis == [101, 102]
    o.choisir_entites("elements", [102], ajouter=True)
    s = o.nommer_choix("Appui")
    assert s.elements == [101] and s.noeuds == []
    o.edition.sur_choix(dc.BCS)
    assert o.branche_modele.definitions.conditions[0]["selection"] == "Appui"
    assert len([c for c in o.vue._acteurs_choix if c.startswith("symbole_")]) == 3
    o.edition.visibilite("isoler", {1})
    assert not o.vue.pieces_cao[2].visible
    o.edition.visibilite("tout")
    assert o.vue.pieces_cao[2].visible
    o.choix_mode.setCurrentIndex(o.choix_mode.findData("noeuds"))
    o.choisir_entites("noeuds", [5])
    o.nommer_choix("Mesure")
    o.modele.calcul.suivis.append(dict(genre="D", selection="Mesure"))
    o.modele.calcul.charges.append(dict(nom="Force", selection="Mesure", genre="CLOAD",
                                         axe="X", courbe="0 0\n0,001 -20"))
    o.modele.calcul.provisoire = True
    a.cle = ("charges", 0)
    o.onglets_arbres.setCurrentWidget(a.arbre)
    assert o.noeuds_choisis == [5]
    assert len([c for c in o.vue._acteurs_choix if c.startswith("symbole_")]) == 1
    assert o.enregistrer() == chemin
    assert fm.lire(chemin).selection("Mesure").noeuds == [5]
    assert o.branche_modele.ecrire_starter(attendre=True)
    assert all(b.isEnabled() for b in a.legacy), o.branche_modele.dernier_rapport
    appels = []
    def lancer(python, arguments, dossier):
        appels.append(arguments)
        return True, 123
    monkeypatch.setattr(gc, "QProcess", SimpleNamespace(startDetached=lancer))
    for bouton in a.legacy:
        bouton.click()
    assert [Path(args[1]).name for args in appels] == ["deux_cubes_0000.rad", "deux_cubes_0001.rad"]
    assert all(Path(args[0]).name == "rad_gui.py" for args in appels)
    assert "/TH/NODE/" in Path(appels[0][1]).read_text(encoding="latin-1")
    o.fermer()


def test_roles_et_menu_de_la_vue(fabrique, etude_cao, monkeypatch):
    from types import SimpleNamespace
    from bureau import hub_gui_edition_cao as edition
    from bureau.hub_gui_geometrie import OngletGeometrie
    from PySide6.QtWidgets import QMenu
    cao, chemin = etude_cao
    recette = SimpleNamespace(nom="Contact", roles=[SimpleNamespace(nom=n, libelle=n) for n in ("A", "B")])
    ressources = SimpleNamespace(materiaux=[], contacts=SimpleNamespace(contacts=[recette]))
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                        ressources_modele=ressources)
    o.afficher(geometrie_deux_cubes())
    b = o.branche_modele
    b.ajouter_contact()
    o.choisir_pieces([1])
    b.affecter_role("A")
    o.choisir_faces([7])
    b.affecter_role("B")
    assert b.definitions.contacts[0]["roles"] == {"A": [1], "B": [2]}
    assert {"role_0", "role_1"} <= set(o.vue._acteurs_choix)
    class MenuEssai(QMenu):
        def exec(self, pos):
            actions = {a.text(): a for a in self.actions()}
            assert actions["Modifier"].isEnabled()
            actions["Isoler"].trigger()
    monkeypatch.setattr(edition, "QMenu", MenuEssai)
    o.choisir_faces([7])
    o.edition.menu(-10, -10, None)
    assert not o.vue.pieces_cao[1].visible and o.vue.pieces_cao[2].visible
    o.fermer()


def test_reparation_liaison_depuis_la_vue(fabrique, etude_cao):
    """MF15 : la liaison perdue reste éditable, sans réutiliser son ancien tag."""
    from bureau.hub_gui_geometrie import OngletGeometrie, LIAISON
    cao, chemin = etude_cao
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    onglet.afficher(geometrie_deux_cubes())
    try:
        assert onglet.poser_liaison("contact", [(5, 12)]) == 1
        onglet._liaisons[0]["a"]["perdue"] = True
        onglet._reglage_change()
        assert onglet.choisir_ligne((LIAISON, 0))
        assert onglet.faces_choisies == [12]
        assert not onglet.bouton_reparer_liaison.isEnabled()
        onglet.choisir_faces([1, 2])
        assert not onglet.reparer_liaison()  # même pièce
        onglet.choisir_faces([6, 12])
        assert onglet.bouton_reparer_liaison.isEnabled()
        assert onglet.reparer_liaison()
        l = onglet.modele.maillage["liaisons"][0]
        assert l["genre"] == "contact" and l["actif"]
        assert l["a"]["face"] == 6 and l["b"]["face"] == 12
        assert l["a"]["signature"] and l["b"]["signature"]
        assert not onglet.modele.problemes_maillage()
    finally:
        onglet.fermer()


def _recette_deux_surfaces():
    from radcoeur import rad_contacts as rk
    return rk.Contact(nom="Essai", roles=[rk.Role("A", "Côté A"), rk.Role("B", "Côté B")],
                      groupes=[rk.GroupeContact("A", "/SURF/PART/EXT"), rk.GroupeContact("B", "/SURF/PART/EXT")])


def test_contact_sur_faces_choisies_et_relu(fabrique, etude_cao):
    """GD12, DC16 : faces et pièces mélangées, enregistrées puis relues ; sélection renommée suivie."""
    from types import SimpleNamespace
    from bureau import hub_gui_definitions as gd
    from bureau.hub_gui_geometrie import OngletGeometrie
    from mailleur import hub_fichier_modele as fm
    cao, chemin = etude_cao
    ressources = SimpleNamespace(materiaux=[], contacts=SimpleNamespace(contacts=[_recette_deux_surfaces()]))
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin, ressources_modele=ressources)
    try:
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        o._demander_nom = lambda titre, propose: propose
        b.ajouter_contact()
        o.vider_choix()
        assert not b.affecter_role_choix("A")                      # rien de choisi
        o.choisir_faces([2, 3])
        assert b.affecter_role_choix("A")
        o.choisir_pieces([2])
        b.affecter_role("B")
        nom = o.modele.selections[0].nom
        ligne = b.definitions.contacts[0]
        assert ligne["roles"] == {"A": [], "B": [2]} and ligne["cibles"] == {"A": nom}
        assert not b.listes_roles["A"].isEnabled() and b.listes_roles["B"].isEnabled()
        assert b._faces_roles(ligne)["A"] == [2, 3]
        o.choisir_faces([2, 3])                                    # même choix : même sélection
        assert b.affecter_role_choix("A") and len(o.modele.selections) == 1
        o.selection_courante = o.modele.selections[0]
        assert o.renommer_selection("Dessus")
        assert b.definitions.contacts[0]["cibles"] == {"A": "Dessus"}
        assert o.enregistrer()
        relu = fm.lire(chemin)
        assert relu.definitions["contacts"][0]["cibles"] == {"A": "Dessus"}
        # Revenir à des pièces retire la sélection du rôle.
        b.choisir((gd.CONTACT, 0))
        o.choisir_pieces([1])
        b.affecter_role("A")
        assert "cibles" not in b.definitions.contacts[0]
        assert b.definitions.contacts[0]["roles"]["A"] == [1]
    finally:
        o.fermer()


def test_choix_du_type_de_contact(fabrique, etude_cao, monkeypatch):
    """GD13 : le type est demandé dès qu'il y en a deux ; annuler ne crée rien."""
    from types import SimpleNamespace
    from bureau import hub_gui_definitions as gd
    from bureau.hub_gui_geometrie import OngletGeometrie, LIAISON
    from radcoeur import rad_contacts as rk
    cao, chemin = etude_cao
    seul = rk.Contact(nom="Auto", categorie="contact", roles=[rk.Role("c", "Corps")],
                      groupes=[rk.GroupeContact("c", "/SURF/PART/EXT")])
    ressources = SimpleNamespace(materiaux=[], contacts=SimpleNamespace(contacts=[seul, _recette_deux_surfaces()]))
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin, ressources_modele=ressources)
    reponse, vus = {"nom": None}, []

    class Boite(gd.BoiteTypeContact):
        def exec(self):
            vus.append({c.nom: c.motif for _, c in self.items})
            if reponse["nom"] is None:
                return 0
            self.choisir(reponse["nom"])
            self.accept()
            return int(self.choix is not None)

    monkeypatch.setattr(gd, "BoiteTypeContact", Boite)
    try:
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        assert o.poser_liaison("contact", [(5, 12)]) == 1
        o.choisir_ligne((LIAISON, 0))
        assert not o.contact_de_liaison()                          # annulé
        assert not b.definitions.contacts and not o.modele.selections
        reponse["nom"] = "Auto"                                    # un seul rôle pour deux faces
        assert not o.contact_de_liaison() and vus[-1]["Auto"] and not vus[-1]["Essai"]
        reponse["nom"] = "Essai"
        assert o.contact_de_liaison()
        assert [c["recette"] for c in b.definitions.contacts] == ["Essai"] and len(o.modele.selections) == 2
        reponse["nom"] = "Auto"
        assert b.nouveau_contact() and b.definitions.contacts[1]["roles"] == {"c": []}
        assert "Aucune interface" in b.etiquette_type.text()
        assert b._contacts_cites() == {"Essai": ["Contact 1"], "Auto": ["Contact 2"]}
        # Un type disparu de la bibliothèque est dit, pas remplacé.
        ressources.contacts.contacts.remove(seul)
        b.poser_fiche()
        assert "Auto" in b.etiquette_type.text() and b.definitions.contacts[1]["recette"] == "Auto"
    finally:
        o.fermer()


def test_contact_depuis_une_paire(fabrique, etude_cao):
    """La paire « contact » donne deux sélections persistantes ; pas de doublon."""
    from types import SimpleNamespace
    from bureau.hub_gui_geometrie import OngletGeometrie, LIAISON
    cao, chemin = etude_cao
    ressources = SimpleNamespace(materiaux=[], contacts=SimpleNamespace(contacts=[_recette_deux_surfaces()]))
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin, ressources_modele=ressources)
    try:
        o.afficher(geometrie_deux_cubes())
        assert o.poser_liaison("collee", [(5, 12)]) == 1
        o.choisir_ligne((LIAISON, 0))
        assert not o.bouton_contact_liaison.isEnabled() and not o.contact_de_liaison()
        o._liaisons[0]["genre"] = "contact"
        o._reglage_change()
        o.choisir_ligne((LIAISON, 0))
        assert o.contact_de_liaison()
        contacts = o.branche_modele.definitions.contacts
        assert [o.modele.selection(n).numeros() for n in contacts[0]["cibles"].values()] == [[5], [12]]
        assert contacts[0]["roles"] == {"A": [], "B": []}
        o.choisir_ligne((LIAISON, 0))
        assert o.contact_de_liaison()
        assert len(o.modele.selections) == 2 and contacts[1]["cibles"] == contacts[0]["cibles"]
        assert not o.branche_modele.problemes()
    finally:
        o.fermer()


def test_second_import_signatures_faces_reel(plaque_step):
    """GT11 : les mesures OCC restent identiques avant/après triangulation."""
    from mailleur import hub_maillage_cao as mc
    g = hl.lire_geometrie(plaque_step, utiliser_cache=False)
    assert all(f.signature_occ for f in g.faces.values())
    reglages = mc.ReglagesMaillage.par_defaut(float(np.linalg.norm(g.boite()[1] - g.boite()[0])))
    donnees = reglages.pour_ouvrier({})
    donnees["identites_faces"] = {str(t): f.signature_occ for t, f in g.faces.items()}
    m = hl.mailler(plaque_step, donnees)
    assert len(m.elements) > 0


@pytest.mark.parametrize("ensemble", [True, False])
def test_revolution_deux_profils_sur_axe(tmp_path, ensemble):
    """OG17 : deux tronçons d'axe par profil, plaque indépendante."""
    gmsh = pytest.importorskip("gmsh")
    chemin = tmp_path / "secteurs.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        modele = gmsh.model
        occ = modele.occ
        for z in (0, 24):
            contour = [(0, 0), (10, 0), (10, 8), (8, 12), (8, 18), (6, 20),
                       (0, 20), (0, 17), (5, 17), (5, 3), (0, 3)]
            pts = [occ.addPoint(r, 0, z + h) for r, h in contour]
            lignes = [occ.addLine(a, b) for a, b in zip(pts, pts[1:] + pts[:1])]
            profil = occ.addPlaneSurface([occ.addCurveLoop(lignes)])
            occ.revolve([(2, profil)], 0, 0, 0, 0, 0, 1, np.pi / 2)
        occ.addBox(-5, -5, -8, 10, 10, 4)
        occ.synchronize()
        gmsh.write(str(chemin))
        gmsh.clear()
        occ.importShapes(str(chemin))
        occ.synchronize()
        sources = [f for _, f in modele.getEntities(2) if abs(modele.getBoundingBox(2, f)[4]) < 1e-5]
        assert len(sources) == 2
        faces = {f for _, f in modele.getEntities(2)}
        if not ensemble:
            sources = [f for f in faces if abs(modele.getBoundingBox(2, f)[3]) < 1e-5]
        groupes = [sources] if ensemble else [[f] for f in sources]
        lignes = [dict(genre="revolution", faces=groupe, complet=True, couches=0 if ensemble else 6)
                  for groupe in groupes]
        m = og.mailler_cao(gmsh, chemin, dict(taille=2, taille_min=0.2, balayages=lignes))
        assert set(m.faces_tags) == faces
        assert not set(sources).intersection(m.peau_faces)
        assert sorted(v for r in m.rapport.values() for v in r["completes"]) == [1, 2]
        for piece in (1, 2):
            assert set(m.elements_types[m.elements_pieces == piece]) == {6, 8}
        assert set(m.elements_types[m.elements_pieces == 3]) == {4}
        assert np.min(m.qualites) > 0
        assert len(np.unique(m.noeuds.round(6), axis=0)) == len(m.noeuds)
    finally:
        gmsh.finalize()


@pytest.mark.parametrize("ordre", [1, 2])
@pytest.mark.parametrize("par_piece", [True, False])
def test_revolution_section_carree(tmp_path, ordre, par_piece):
    """OG20 : quart d'anneau de section carrée. Le balayage automatique décale les
    nœuds d'une coupe de 0,04 mm ; la pièce restait un quart. Cas limite :
    le pavé de la même ligne n'est pas une révolution et reste une extrusion."""
    gmsh = pytest.importorskip("gmsh")
    chemin = tmp_path / "carre.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ = gmsh.model.occ
        profil = occ.addRectangle(20, 0, 0, 10, 10)
        occ.rotate([(2, profil)], 0, 0, 0, 1, 0, 0, np.pi / 2)
        occ.revolve([(2, profil)], 0, 0, 0, 0, 0, 1, np.pi / 2)
        occ.remove([(2, profil)], recursive=True)
        occ.addBox(50, 0, 0, 10, 10, 10)
        occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    g = hl.lire_geometrie(chemin, utiliser_cache=False)
    faces = [_face(g, v, "Plane", lambda p: abs(p[1]) < 1e-6) for v in (1, 2)]
    fiche = dict(taille=4., taille_min=.2, ordre=ordre, finesse=12)
    reglages = {"par_piece": {"1": fiche, "2": fiche}} if par_piece else dict(fiche)
    reglages["balayages"] = [dict(genre="revolution", faces=faces, complet=True, nom="R")]
    m = hl.mailler(chemin, reglages)
    assert m.rapport["R"]["completes"] == [1] and m.rapport["R"]["balayes"] == [1, 2]
    # Le pavé, carré lui aussi, peut être dit « laissé tel quel » : c'est exact.
    assert not any("volume 1 pas une révolution" in a for a in m.avertissements), m.avertissements
    assert set(m.faces_tags) <= set(g.faces) and m.qualites.min() > 0
    assert len(np.unique(m.noeuds.round(6), axis=0)) == len(m.noeuds)      # copies soudées
    anneau = m.noeuds[np.unique(m.elements[m.elements_pieces == 1])[int(m.elements.min() < 0):]]
    np.testing.assert_allclose(anneau.min(axis=0), [-30, -30, 0], atol=1e-6)
    np.testing.assert_allclose(anneau.max(axis=0), [30, 30, 10], atol=1e-6)
    boite = m.noeuds[m.elements[m.elements_pieces == 2][:, :8]]
    np.testing.assert_allclose(boite.reshape(-1, 3).min(axis=0), [50, 0, 0], atol=1e-6)


@pytest.mark.parametrize("ordre", [1, 2])
def test_revolution_collee_coupes_opposees(tmp_path, ordre):
    """OG18 : deux tubes décalés radialement, collage partiel et deux sens de départ."""
    gmsh = pytest.importorskip("gmsh")
    chemin = tmp_path / "tubes.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ = gmsh.model.occ
        for r, z in [(5, 0), (10, 10)] if ordre == 1 else [(0, 0), (5, 10)]:
            profil = occ.addRectangle(r, z, 0, 10, 10)
            occ.rotate([(2, profil)], 0, 0, 0, 1, 0, 0, np.pi / 2)
            occ.revolve([(2, profil)], 0, 0, 0, 0, 0, 1, np.pi / 2)
        occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()

    g = hl.lire_geometrie(chemin, utiliser_cache=False)
    a, b = [_face(g, v, "Plane", lambda p: abs(p[2] - 10) < 1e-6) for v in (1, 2)]
    sources = [_face(g, v, "Plane", lambda p: abs(p[axe]) < 1e-6) for v, axe in [(1, 1), (2, 0)]]
    lignes = [dict(genre="revolution", faces=[f], complet=True) for f in sources]
    reglages = dict(ordre=ordre, taille=3, taille_min=0.25, balayages=lignes, liaisons=[dict(genre="collee", a=a, b=b)])
    m = hl.mailler(chemin, reglages)
    assert [r["completes"] for r in m.rapport.values()] == [[1], [2]]
    assert set(m.elements_types) == ({8} if ordre == 1 else {15, 20})
    assert m.qualites.min() > 0
    assert len(np.unique(m.noeuds.round(6), axis=0)) == len(m.noeuds)
    communs = np.intersect1d(*[np.unique(m.elements[m.elements_pieces == v]) for v in (1, 2)])
    communs = communs[communs >= 0]
    assert len(communs) > 0
    assert np.array_equal(communs, np.intersect1d(*[m.noeuds_de_faces([f])[0] for f in (a, b)]))
    assert np.allclose(m.noeuds[communs, 2], 10)
    seuil = 9 if ordre == 1 else 8
    assert np.all(m.noeuds[communs, :2].min(axis=0) < -seuil)
    assert np.all(m.noeuds[communs, :2].max(axis=0) > seuil)
    lignes[0]["couches"], lignes[1]["couches"] = 6, 8
    with pytest.raises(hl.ErreurMailleur, match="même nombre de couches"):
        hl.mailler(chemin, reglages)


def test_fiches_maillage_par_piece(fabrique, etude_cao):
    from bureau.hub_gui_geometrie import OngletGeometrie, PIECE, BRANCHE, RESULTAT, FICHE_RESULTAT
    from mailleur import hub_fichier_modele as fm
    cao, chemin = etude_cao
    onglet = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    onglet.afficher(geometrie_deux_cubes())
    assert ("general", 0) not in onglet._lignes_maillage
    assert onglet.choisir_ligne((PIECE, 1))
    onglet.champ_taille.setValue(.3)
    onglet.champ_taille_min.setValue(.01)
    onglet.choix_ordre.setCurrentIndex(1)
    onglet.champ_finesse.setValue(30)
    signature = onglet._signature()
    assert onglet.choisir_ligne((PIECE, 2))
    assert onglet._signature() == signature
    assert onglet.choix_ordre.currentData() == 1 and onglet.champ_finesse.value() == 12
    onglet.champ_taille.setValue(.5)
    assert onglet.choisir_ligne((PIECE, 1))
    assert onglet.champ_taille.value() == .3 and onglet.champ_finesse.value() == 30
    assert onglet.choix_ordre.currentData() == 2 and onglet.champ_taille_min.value() == .01
    signature = onglet._signature()
    assert onglet.choisir_ligne((BRANCHE, "reglages"))
    assert onglet._courante == (RESULTAT, 0) and onglet.fiches.currentIndex() == FICHE_RESULTAT
    onglet.champ_taille.setValue(8)  # même un signal de la fiche cachée ne modifie rien
    assert onglet._signature() == signature
    assert onglet.enregistrer() == chemin
    donnees = fm.lire(chemin).maillage
    assert "taille" not in donnees and "ordre" not in donnees
    assert donnees["par_piece"]["1"] == dict(taille=.3, taille_min=.01, ordre=2, finesse=30)
    assert donnees["par_piece"]["2"]["taille"] == .5
    onglet.fermer()


def test_independance_des_maillages(tmp_path):
    from mailleur import hub_maillage_cao as mc, hub_export_rad as ex
    gmsh = pytest.importorskip("gmsh")
    chemin = tmp_path / "independants.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ = gmsh.model.occ
        occ.addBox(0, 0, 0, 10, 10, 10)
        occ.addBox(10, 0, 0, 20, 10, 10)
        occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    g = hl.lire_geometrie(chemin, utiliser_cache=False)
    r = mc.ReglagesMaillage.pour_geometrie(g, {})
    assert r.par_piece[1]["taille"] < r.par_piece[2]["taille"]
    r = mc.ReglagesMaillage.pour_geometrie(g, dict(taille=4., taille_min=.2))
    assert r.par_piece[1]["taille"] < r.par_piece[2]["taille"]
    r.par_piece[1].update(taille=4., taille_min=.2)
    r.par_piece[2].update(taille=4., taille_min=.2, ordre=2)
    assert r.par_piece[1]["ordre"] == 1
    a, b = [_face(g, v, "Plane", lambda p: abs(p[0]-10) < 1e-6) for v in (1, 2)]
    r.liaisons = [dict(genre="contact", a=dict(face=a), b=dict(face=b), actif=True)]
    m = hl.mailler(chemin, r.pour_ouvrier({}))
    assert m.ordre == 0 and set(m.elements_types) == {4, 10}
    ex.controler(m, g.pieces)
    assert not np.intersect1d(m.noeuds_de_faces([a])[0], m.noeuds_de_faces([b])[0]).size
    r.par_piece[2].update(taille=2, finesse=24)
    autre = hl.mailler(chemin, r.pour_ouvrier({}))
    assert len(autre.elements) > len(m.elements)
    for maillage in (m, autre):
        assert np.all(maillage.elements_types[maillage.elements_pieces == 1] == 4)
    avant = m.elements[m.elements_pieces == 1, :4]
    apres = autre.elements[autre.elements_pieces == 1, :4]
    np.testing.assert_allclose(autre.noeuds[apres], m.noeuds[avant])
    r.liaisons[0]["genre"] = "collee"
    with pytest.raises(hl.ErreurMailleur, match="même ordre"):
        hl.mailler(chemin, r.pour_ouvrier({}))
    r.par_piece[2]["ordre"] = 1
    colle = hl.mailler(chemin, r.pour_ouvrier({}))
    assert len(colle.noeuds_de_faces([a])[0])
    np.testing.assert_array_equal(colle.noeuds_de_faces([a])[0], colle.noeuds_de_faces([b])[0])


def test_maillage_colle_taille_locale_face_opposee(tmp_path):
    """Un raffinement du volume fin ne doit pas uniformiser le volume collé."""
    from mailleur import hub_maillage_cao as mc
    gmsh = pytest.importorskip("gmsh")
    chemin = tmp_path / "deux_volumes.step"
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ = gmsh.model.occ
        occ.addBox(0, 0, 0, 10, 10, 10)
        occ.addBox(10, 0, 0, 30, 10, 10)
        occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    g = hl.lire_geometrie(chemin, utiliser_cache=False)
    r = mc.ReglagesMaillage.pour_geometrie(g, {})
    r.par_piece[1].update(taille=2., taille_min=.2)
    r.par_piece[2].update(taille=5., taille_min=.5)
    a, b = [_face(g, v, "Plane", lambda p: abs(p[0]-10) < 1e-6) for v in (1, 2)]
    loin = _face(g, 2, "Plane", lambda p: abs(p[0]-40) < 1e-6)
    r.liaisons = [dict(genre="collee", a=dict(face=a), b=dict(face=b), actif=True)]
    m1 = hl.mailler(chemin, r.pour_ouvrier({}))
    r.par_piece[1].update(taille=1., taille_min=.1)
    m2 = hl.mailler(chemin, r.pour_ouvrier({}))
    assert sum(m2.elements_pieces == 1) > sum(m1.elements_pieces == 1)
    for m in (m1, m2):
        np.testing.assert_array_equal(m.noeuds_de_faces([a])[0], m.noeuds_de_faces([b])[0])
        assert len(m.noeuds_de_faces([a])[0]) > 0
    # Une transition peut exister près de la liaison ; la face éloignée ne
    # doit pas hériter du raffinement fin (qui quadruplerait sa densité).
    assert len(m2.noeuds_de_faces([loin])[0]) <= 1.5 * len(m1.noeuds_de_faces([loin])[0])


# =============================================================================
# M6 : articulations, jeux et paires modifiées (GD14)
# =============================================================================

def test_articulation_dans_l_interface(fabrique, etude_cao):
    """GD14, AG2 : fiche, points proposés, genre changé, renommage suivi, aller-retour du .shm."""
    from bureau import hub_gui_definitions as gd
    from bureau.hub_gui_geometrie import OngletGeometrie
    from mailleur import hub_articulations as ha, hub_definitions_cao as dc, hub_fichier_modele as fm
    cao, chemin = etude_cao
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin)
    try:
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        for piece in (1, 2):
            o.choisir_pieces([piece])
            o.nommer_choix(f"Bloc {piece}")
        b.definitions.references = [dc.reference(n, xyz=("1", "0", "0")) for n in ("P1", "P2", "Axe")]
        b.definitions.rigides = [dc.rigide("C1", dc.RBODY, "P1", ["Bloc 1"]), dc.rigide("C2", dc.RBODY, "P2", ["Bloc 2"])]
        # Point entraîné coché dans la fiche du corps ; le maître n'y est pas proposé.
        b.remplir()
        b.choisir((gd.RIGIDE, 0))
        noms = [b.liste_points_rigide.item(i).text() for i in range(b.liste_points_rigide.count())]
        assert noms == ["P2", "Axe"]
        b.liste_points_rigide.item(1).setCheckState(gd.Qt.Checked)
        assert b.definitions.rigides[0]["points"] == ["Axe"]
        rang = b.ajouter_articulation()
        l = b.definitions.articulations[rang]
        assert (l["a"], l["b"], l["genre"]) == ("P2", "Axe", ha.PIVOT)
        f = b.articulation
        assert o.fiches.currentWidget() is f.fiche and f.tableau.rowCount() == 1
        assert any("raideur de blocage" in p for p in b.problemes())
        f.blocage.setText("1e5")
        f.blocage.editingFinished.emit()
        f.tableau.item(0, 0).setText("100")
        assert l["reglages"] == {"Rx": {"raideur": "100"}} and not b.problemes()
        f.genre.setCurrentIndex(f.genre.findData(ha.CYLINDRIQUE))
        assert f.tableau.rowCount() == 2 and l["reglages"] == {"Rx": {"raideur": "100"}}
        assert any(c.startswith("symbole_") for c in o.vue._acteurs_choix)
        f.genre.setCurrentIndex(f.genre.findData(ha.RESSORT))
        assert not f.axe.isEnabled() and l["reglages"] == {} and any("masse" in p for p in b.problemes())
        f.genre.setCurrentIndex(f.genre.findData(ha.FIXE))
        b.dupliquer((gd.ARTICULATION, 0))
        assert [x["actif"] for x in b.definitions.articulations] == [True, False]
        b.choisir((gd.REFERENCE, 2))
        b.champ_nom_reference.setText("Charnière")
        b.champ_nom_reference.editingFinished.emit()
        assert l["b"] == "Charnière" and b.definitions.rigides[0]["points"] == ["Charnière"]
        assert o.enregistrer() == chemin
        assert dc.Definitions.de_dict(fm.lire(chemin).definitions).articulations == b.definitions.articulations
        b.supprimer((gd.ARTICULATION, 1))
        assert len(b.definitions.articulations) == 1
    finally:
        o.fermer()


def test_controle_des_jeux(fabrique, etude_cao):
    """GD14 : demandé par un bouton, il choisit les nœuds en cause et ne change rien à l'étude."""
    from types import SimpleNamespace
    from radcoeur import rad_contacts as rk
    from test_hub_maillage_cao import maillage
    from bureau.hub_gui_geometrie import OngletGeometrie
    cao, chemin = etude_cao
    recette = _recette_deux_surfaces()
    recette.interfaces = [rk.InterfaceContact("Choc", "/INTER/TYPE25", [rk.LigneContact(
        "%10d%10d", ("s1", "s2"), ["@groupe:A:/SURF/PART/EXT", "@groupe:B:/SURF/PART/EXT"])])]
    ressources = SimpleNamespace(materiaux=[], contacts=SimpleNamespace(contacts=[recette]))
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin, ressources_modele=ressources)
    try:
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        b.ajouter_contact()
        b.definitions.contacts[0]["roles"] = {r: [i] for i, r in enumerate(b.definitions.contacts[0]["roles"], 1)}
        assert not b.controler_jeux() and "Maillage" in b.etiquette_jeux.text()
        o.recevoir_maillage(maillage())
        avant = b.definitions.en_dict()
        mesures = b.controler_jeux()
        assert mesures and b.etiquette_jeux.text() and b.definitions.en_dict() == avant
        o.montrer_noeuds([int(o.maillage.noeuds_ids[0])])
        assert o.mode_choix == "noeuds" and len(o.noeuds_choisis) == 1
    finally:
        o.fermer()


def test_contact_suit_sa_paire_modifiee(fabrique, etude_cao, monkeypatch):
    """Remplacer les faces d'une paire propose de mettre à jour son contact, sans l'imposer."""
    from types import SimpleNamespace
    from bureau.hub_gui_geometrie import OngletGeometrie, LIAISON
    cao, chemin = etude_cao
    ressources = SimpleNamespace(materiaux=[], contacts=SimpleNamespace(contacts=[_recette_deux_surfaces()]))
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin, ressources_modele=ressources)
    reponse, demandes = {"oui": False}, []
    monkeypatch.setattr(o, "_confirmer_contacts", lambda noms, ligne: demandes.append(noms) or reponse["oui"])
    try:
        o.afficher(geometrie_deux_cubes())
        o.poser_liaison("contact", [(5, 12)])
        o.choisir_ligne((LIAISON, 0))
        assert o.contact_de_liaison()
        faces = lambda: [s.numeros() for s in o.modele.selections]
        assert faces() == [[5], [12]]

        def remplacer(choix):
            o.choisir_ligne((LIAISON, 0))
            o.choisir_faces(choix)
            assert o.reparer_liaison()
        remplacer([1, 7])                                              # refusé : le contact reste
        assert demandes == [["Contact 1"]] and faces() == [[5], [12]]
        remplacer([12, 5])                                             # ordre des clics : A garde sa pièce
        assert [o._liaisons[0][c]["face"] for c in ("a", "b")] == [5, 12]
        reponse["oui"] = True
        remplacer([7, 1])
        assert faces() == [[1], [7]]
        # Une sélection retouchée n'est plus celle de la paire.
        o.modele.selections[0].faces.append(o.modele.selections[1].faces[0])
        n = len(demandes)
        remplacer([5, 12])
        assert len(demandes) == n
    finally:
        o.fermer()
