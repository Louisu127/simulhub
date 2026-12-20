# -*- coding: utf-8 -*-
"""Tests des identités persistantes de pièces CAO."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from mailleur import hub_identite_cao as identites  # noqa: E402
from mailleur.hub_geometrie import FaceCAO, Geometrie, PieceCAO  # noqa: E402


def geometrie(decalage: int = 0, nom: str = "Bloc") -> Geometrie:
    points = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=float)
    face_tag = 10 + decalage
    piece_tag = 20 + decalage
    return Geometrie(
        points=points,
        triangles=np.array([[0, 1, 2]], dtype=np.int64),
        faces_triangles=np.array([face_tag], dtype=np.int64),
        faces={face_tag: FaceCAO(face_tag, "Plane", (piece_tag,), ())},
        pieces={piece_tag: PieceCAO(piece_tag, nom, (face_tag,))},
    )


def test_identite_conservee_si_les_tags_changent():
    avant = geometrie()
    registre = identites.nouvelles_identites(avant)
    apres = identites.reconcilier(registre, geometrie(decalage=100))
    assert apres["identites"][0]["id"] == registre[0]["id"]
    assert apres["conservees"] == [{
        "id": registre[0]["id"], "ancien_tag": 20,
        "nouveau_tag": 120, "nom": "Bloc"
    }]
    assert apres["nouvelles"] == []
    assert apres["perdues"] == []


def test_piece_geometriquement_modifiee_n_est_pas_associee_par_nom_seul():
    registre = identites.nouvelles_identites(geometrie())
    changee = geometrie(nom="Bloc modifié")
    resultat = identites.reconcilier(registre, changee)
    assert resultat["identites"][0]["id"] != registre[0]["id"]
    assert resultat["nouvelles"] == [20]
    assert resultat["perdues"] == [20]


def test_registre_vide_cree_une_identite():
    resultat = identites.reconcilier([], geometrie())
    assert len(resultat["identites"]) == 1
    assert resultat["identites"][0]["tag"] == 20
    assert resultat["nouvelles"] == [20]
