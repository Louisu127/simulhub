# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_fichier_modele.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.4 (2026-12-20 : points et pièces dans les sélections, MF13) ; 1.3 (2026-12-19 : recalage des lignes de balayage, MF11) ; 1.2 (2026-12-19 : recalage des liaisons, MF10, lot M5) ; 1.1 (2026-12-19 : recalage des sources des hexas, MF9, lot M6a) ; 1.0 (2026-12-19 : chantier mailleur, lot M2)
================================================================================

Tests du fichier modèle SimulHub (mailleur/hub_fichier_modele.py, MF1–MF8) et
du repère d'une face (mailleur/hub_geometrie.py, GT8). Sans Gmsh, sans Qt :
la géométrie est construite à la main (deux faces planes, un cylindre).
================================================================================
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from mailleur import hub_fichier_modele as fm  # noqa: E402
from mailleur.hub_geometrie import FaceCAO, Geometrie, PieceCAO, distances_points_triangles  # noqa: E402


def geometrie(decalage_tags: int = 0, sans_face_2: bool = False) -> Geometrie:
    """Face 1 : carré z=0 ; face 2 : carré z=10 ; face 3 : « cylindre » x=10.
    `decalage_tags` renumérote les faces comme le ferait une CAO modifiée."""
    points = np.array([[0, 0, 0], [10, 0, 0], [10, 10, 0], [0, 10, 0],
                       [0, 0, 10], [10, 0, 10], [10, 10, 10], [0, 10, 10]], float)
    carres = {1: [(0, 1, 2), (0, 2, 3)], 2: [(4, 5, 6), (4, 6, 7)], 3: [(1, 5, 6), (1, 6, 2)]}
    genres = {1: "Plane", 2: "Plane", 3: "Cylinder"}
    triangles, faces_tri, faces = [], [], {}
    for tag, tris in carres.items():
        if sans_face_2 and tag == 2:
            continue
        nouveau = tag + decalage_tags
        faces[nouveau] = FaceCAO(nouveau, genres[tag], [1], [])
        for t in tris:
            triangles.append(t)
            faces_tri.append(nouveau)
    return Geometrie(source="cube.step", unite="mm", points=points,
                     triangles=np.array(triangles, dtype=np.int64),
                     faces_triangles=np.array(faces_tri, dtype=np.int64),
                     faces=faces, pieces={1: PieceCAO(1, "Cube", sorted(faces))})


@pytest.fixture
def etude(tmp_path):
    """Étude avec geometrie/cube.step ; rend (cao, chemin du modèle)."""
    cao = tmp_path / "Etude" / "geometrie" / "cube.step"
    cao.parent.mkdir(parents=True)
    cao.write_text("ISO-10303-21; cube", encoding="utf-8")
    return cao, tmp_path / "Etude" / "modele" / "cube.shm"


# =============================================================================
# GT8 : repère d'une face
# =============================================================================

def test_point_de_face_et_face_la_plus_proche():
    g = geometrie()
    point = g.point_de_face(3)
    assert point is not None and abs(point[0] - 10) < 1e-9           # SUR la face x = 10
    assert g.face_la_plus_proche(point)[0] == 3
    assert g.face_la_plus_proche((5, 5, 9.0)) == (2, pytest.approx(1.0))
    assert g.face_la_plus_proche((5, 5, 9.0), tags=[1])[0] == 1        # restreint
    assert g.point_de_face(99) is None                                  # cas limite
    assert Geometrie().face_la_plus_proche((0, 0, 0)) is None


def test_distance_a_un_triangle_degenere():
    """Cas limite : triangle plat (aire nulle) : seuls ses côtés comptent."""
    plat = np.array([[[0, 0, 0], [1, 0, 0], [2, 0, 0]]], float)
    assert distances_points_triangles(np.array([1.0, 1.0, 0.0]), plat)[0] == pytest.approx(1.0)


# =============================================================================
# MF1–MF6, MF8 : contenu et fichier
# =============================================================================

def test_ecrire_puis_relire(etude):
    cao, chemin = etude
    g = geometrie()
    modele = fm.nouveau(chemin, cao)
    assert modele.cao_empreinte.startswith("sha1:") and modele.etat_cao() == "identique"
    modele.ajouter_selection("Encastrement", [fm.face_retenue(g, 1), fm.face_retenue(g, 1), fm.face_retenue(g, 3)])
    assert modele.selection("encastrement").numeros() == [1, 3]           # MF6 : sans doublon
    fm.ecrire(modele)
    donnees = json.loads(chemin.read_text(encoding="utf-8"))
    assert donnees["format"] == fm.FORMAT
    assert donnees["cao"]["chemin"] == "../geometrie/cube.step"          # MF3
    relu = fm.lire(chemin)
    assert relu.cao == cao.resolve()
    assert [(s.nom, s.numeros()) for s in relu.selections] == [("Encastrement", [1, 3])]
    assert relu.selections[0].faces[1].genre == "Cylinder"
    assert not list(chemin.parent.glob("*.tmp"))                           # MF1


def test_noms_de_selection(etude):
    """MF5 : vide, doublon sans la casse, trop long refusés ; espaces nettoyés."""
    modele = fm.nouveau(etude[1], etude[0])
    s = modele.ajouter_selection("  Appui   gauche ", [])
    assert s.nom == "Appui gauche"
    for mauvais in ("   ", "APPUI GAUCHE", "x" * 81):
        with pytest.raises(fm.ErreurModele):
            modele.ajouter_selection(mauvais, [])
    modele.renommer(s, "appui GAUCHE")                                    # soi-même : permis
    assert modele.nom_libre() == "Sélection 1"
    modele.ajouter_selection("Sélection 1", [])
    assert modele.nom_libre() == "Sélection 2"
    modele.supprimer(s)
    assert modele.selection("appui gauche") is None


def test_refus_si_le_fichier_a_change(etude):
    """MF2 : modifié par ailleurs depuis la lecture, ou modèle neuf sur un fichier existant."""
    cao, chemin = etude
    fm.ecrire(fm.nouveau(chemin, cao))
    with pytest.raises(fm.ErreurModele, match="existe déjà"):
        fm.ecrire(fm.nouveau(chemin, cao))
    relu = fm.lire(chemin)
    fm.ecrire(relu)                                                       # inchangé : permis
    chemin.write_text(chemin.read_text(encoding="utf-8").replace('"maillage": {}', '"maillage": {"x": 1}'),
                      encoding="utf-8")
    with pytest.raises(fm.ErreurModele, match="a changé"):
        fm.ecrire(relu)


def test_cles_inconnues_gardees_et_format_refuse(etude):
    """MF8 : clé d'un SimulHub plus récent réécrite ; format plus récent refusé."""
    cao, chemin = etude
    fm.ecrire(fm.nouveau(chemin, cao))
    donnees = json.loads(chemin.read_text(encoding="utf-8"))
    donnees["futur"] = {"a": 1}
    chemin.write_text(json.dumps(donnees), encoding="utf-8")
    relu = fm.lire(chemin)
    fm.ecrire(relu)
    assert json.loads(chemin.read_text(encoding="utf-8"))["futur"] == {"a": 1}
    donnees["version_format"] = fm.VERSION_FORMAT + 1
    chemin.write_text(json.dumps(donnees), encoding="utf-8")
    with pytest.raises(fm.ErreurModele, match="plus récent"):
        fm.lire(chemin)
    for texte in ("pas du json", json.dumps({"format": "autre"}), json.dumps({"format": fm.FORMAT, "version_format": 1})):
        chemin.write_text(texte, encoding="utf-8")
        with pytest.raises(fm.ErreurModele):
            fm.lire(chemin)


def test_etat_de_la_cao(etude):
    """MF4 : identique, modifiée (même taille, contenu différent), absente."""
    cao, chemin = etude
    modele = fm.nouveau(chemin, cao)
    cao.write_text("ISO-10303-21; cubf", encoding="utf-8")
    assert modele.etat_cao() == "modifiee"
    cao.unlink()
    assert modele.etat_cao() == "absente"


# =============================================================================
# MF7 : recalage
# =============================================================================

def test_recalage_renumerote_et_signale_les_perdues(etude):
    cao, chemin = etude
    g = geometrie()
    modele = fm.nouveau(chemin, cao)
    modele.ajouter_selection("Haut", [fm.face_retenue(g, 2)])
    modele.ajouter_selection("Deux", [fm.face_retenue(g, 1), fm.face_retenue(g, 3)])
    assert fm.recaler(modele, g).vide()                                   # même géométrie
    # CAO modifiée : faces renumérotées (+10), la face 2 a disparu.
    rendu = fm.recaler(modele, geometrie(decalage_tags=10, sans_face_2=True))
    assert sorted(rendu.renumerotees) == [("Deux", 1, 11), ("Deux", 3, 13)]
    assert rendu.perdues == [("Haut", 2)]
    assert modele.selection("Haut").numeros() == []
    assert modele.selection("Deux").numeros() == [11, 13]


def test_recalage_refuse_un_autre_genre(etude):
    """MF7 : un repère tombé sur une face d'un autre genre ne la prend pas."""
    cao, chemin = etude
    g = geometrie()
    modele = fm.nouveau(chemin, cao)
    retenue = fm.face_retenue(g, 3)
    retenue.genre = "Torus"
    modele.ajouter_selection("Tore", [retenue])
    assert fm.recaler(modele, g).perdues == [("Tore", 3)]


def test_recalage_des_sources_des_hexas(etude):
    """MF9 : les sources des hexas suivent la renumérotation ; perdue = signalée."""
    cao, chemin = etude
    g = geometrie()
    modele = fm.nouveau(chemin, cao)
    sources = [fm.face_retenue(g, 1), fm.face_retenue(g, 2)]
    modele.maillage = {"taille": 1, "taille_min": 0.1,
                       "hexas": [{"face": f.face, "genre": f.genre, "point": list(f.point)} for f in sources]}
    assert fm.recaler(modele, g).vide()
    rendu = fm.recaler(modele, geometrie(decalage_tags=10, sans_face_2=True))
    assert rendu.renumerotees == [(fm.NOM_HEXAS, 1, 11)] and rendu.perdues == [(fm.NOM_HEXAS, 2)]
    assert [h["face"] for h in modele.maillage["hexas"]] == [11]
    assert [h["face"] for h in modele.maillage["hexas_perdues"]] == [2]
    modele.maillage = {"hexas": [{"pas_de_face": 1}]}                     # illisible : laissé tel quel
    assert fm.recaler(modele, g).vide() and modele.maillage == {"hexas": [{"pas_de_face": 1}]}


def test_recalage_des_lignes_de_balayage(etude):
    """MF11 : les faces de chaque ligne suivent la renumérotation, sous le nom
    de la ligne ; une ligne qui perd toutes ses faces reste, vide ; une ligne
    illisible est laissée telle quelle."""
    cao, chemin = etude
    g = geometrie()
    modele = fm.nouveau(chemin, cao)
    f1, f2 = fm.face_retenue(g, 1), fm.face_retenue(g, 2)
    modele.maillage = {"taille": 1, "taille_min": 0.1, "balayages": [
        {"nom": "Extrusion 1", "genre": "extrusion", "faces": [fm._en_dict(f1)]},
        {"nom": "Révolution 1", "genre": "revolution", "faces": [fm._en_dict(f2)]},
        {"nom": "Abîmée", "genre": "extrusion", "faces": [{"pas_de_face": 1}]}]}
    assert fm.recaler(modele, g).vide()
    rendu = fm.recaler(modele, geometrie(decalage_tags=10, sans_face_2=True))
    assert rendu.renumerotees == [("Extrusion 1", 1, 11)] and rendu.perdues == [("Révolution 1", 2)]
    lignes = modele.maillage["balayages"]
    assert [f["face"] for f in lignes[0]["faces"]] == [11] and lignes[1]["faces"] == []
    assert [f["face"] for f in lignes[1]["faces_perdues"]] == [2]
    assert lignes[2]["faces"] == [{"pas_de_face": 1}]


def test_recalage_des_liaisons(etude):
    """MF15 : faces renumérotées, liaison perdue conservée à réparer."""
    cao, chemin = etude
    g = geometrie()
    modele = fm.nouveau(chemin, cao)
    deux = lambda a, b: {"genre": "contact", "a": fm._en_dict(fm.face_retenue(g, a)),
                         "b": fm._en_dict(fm.face_retenue(g, b))}
    modele.maillage = {"taille": 1, "taille_min": 0.1, "liaisons": [deux(1, 3), deux(2, 3)]}
    assert fm.recaler(modele, g).vide()
    rendu = fm.recaler(modele, geometrie(decalage_tags=10, sans_face_2=True))
    assert ("Liaison 2", 2) in rendu.perdues
    liaisons = modele.maillage["liaisons"]
    assert len(liaisons) == 2 and (liaisons[0]["a"]["face"], liaisons[0]["b"]["face"]) == (11, 13)
    assert liaisons[1]["a"]["perdue"] and liaisons[1]["a"]["face"] == 2


# =============================================================================
# 1.5 : points CAO et pièces entières dans une sélection (MF13)
# =============================================================================

def _avec_sommets(g: Geometrie, decalage_tags: int = 0, nom_piece: str = "Cube", tag_piece: int = 1) -> Geometrie:
    """La géométrie d'essai avec ses 8 coins comme sommets CAO (numéros 1 à 8, + décalage)."""
    g.sommets = g.points.copy()
    g.sommets_tags = np.arange(1, 9, dtype=np.int64) + decalage_tags
    g.pieces = {tag_piece: PieceCAO(tag_piece, nom_piece, sorted(g.faces))}
    return g


def test_selection_mixte_ecrite_relue_et_recalee(etude):
    """MF13 : faces, points et pièces gardés dans le .shm ; recalage des points
    par leurs coordonnées et des pièces par leur identité ; une sélection sans
    point ni pièce s'écrit comme avant (pas de clé vide)."""
    cao, chemin = etude
    g = _avec_sommets(geometrie())
    modele = fm.nouveau(chemin, cao)
    s = modele.ajouter_selection("Coin", [fm.face_retenue(g, 1)], [fm.point_retenu(g, 7), fm.point_retenu(g, 7)],
                                 [fm.piece_retenue(g, 1)])
    modele.ajouter_selection("Faces seules", [fm.face_retenue(g, 2)])
    assert s.sommets() == [7] and s.volumes() == [1] and s.resume() == "1 face, 1 point, 1 pièce"
    fm.recaler(modele, g)
    fm.ecrire(modele)
    brut = json.loads(chemin.read_text(encoding="utf-8"))
    point = brut["selections"][0]["points"][0]
    assert point["sommet"] == 7 and point["point"] == [10.0, 10.0, 10.0] and point["signature"].startswith("pt:")
    assert "points" not in brut["selections"][1] and "pieces" not in brut["selections"][1]
    relu = fm.lire(chemin)
    assert relu.selection("coin").pieces == [fm.PieceRetenue(1, "Cube")]
    # CAO modifiée : sommets renumérotés, pièce renumérotée (même nom).
    rendu = fm.recaler(relu, _avec_sommets(geometrie(), decalage_tags=100, tag_piece=5))
    assert relu.selection("Coin").sommets() == [107] and relu.selection("Coin").volumes() == [5]
    assert any("point 7 devenu point 107" in r for r in rendu.remarques) and not rendu.vide()


def test_recalage_point_et_piece_perdus(etude):
    """Cas limite MF14 : sommet retiré, pièce orpheline conservée et signalée."""
    cao, chemin = etude
    g = _avec_sommets(geometrie())
    modele = fm.nouveau(chemin, cao)
    modele.ajouter_selection("A", [], [fm.point_retenu(g, 1)], [fm.piece_retenue(g, 1)])
    fm.recaler(modele, g)
    autre = _avec_sommets(geometrie(), nom_piece="Autre")
    autre.sommets = autre.sommets + 5.0
    rendu = fm.recaler(modele, autre)
    assert modele.selection("A").sommets() == []
    assert modele.selection("A").volumes()[0] < 0
    assert modele.problemes_identites()
    assert len([r for r in rendu.remarques if r.startswith("⚠")]) == 2
    assert fm.point_retenu(g, 99).point is None
