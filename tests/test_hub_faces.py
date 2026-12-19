# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_faces.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-19 : lot M0 du chantier mailleur, FA1–FA7)
================================================================================
Tests de vue3d/hub_faces (peau d'une pièce, face entière par angle). Aucun
VTK ni Qt : les grilles sont construites à la main en tableaux numpy (types
de cellules VTK, décalages, connectivité en rangs).
================================================================================
"""

from __future__ import annotations

import numpy as np
import pytest

from vue3d import hub_faces as hf

__version__ = "1.0"

HEXA, TETRA, TETRA10, QUAD, TRIANGLE, BARRE = 12, 10, 24, 9, 5, 3


def _grille(cellules):
    """[(type, [rangs]), ...] -> (types, décalages, connectivité)."""
    types = np.array([t for t, _ in cellules], dtype=np.int64)
    tailles = [len(n) for _, n in cellules]
    decalages = np.concatenate([[0], np.cumsum(tailles)]).astype(np.int64)
    connectivite = np.concatenate([np.asarray(n, dtype=np.int64) for _, n in cellules])
    return types, decalages, connectivite


def _bloc_de_cubes(n=2):
    """n x n x n cubes unités (/BRICK), coordonnées et cellules."""
    cote = n + 1
    xyz = np.array([(i, j, k) for k in range(cote) for j in range(cote) for i in range(cote)], dtype=float)

    def r(i, j, k):
        return i + cote * (j + cote * k)

    cellules = []
    for k in range(n):
        for j in range(n):
            for i in range(n):
                cellules.append((HEXA, [r(i, j, k), r(i + 1, j, k), r(i + 1, j + 1, k), r(i, j + 1, k),
                                        r(i, j, k + 1), r(i + 1, j, k + 1), r(i + 1, j + 1, k + 1),
                                        r(i, j + 1, k + 1)]))
    return xyz, cellules


def _face_du_haut(peau, xyz):
    """Rang d'une face de la peau dont tous les nœuds sont à z max."""
    zmax = xyz[:, 2].max()
    return next(i for i in range(len(peau)) if np.allclose(xyz[list(peau.coins(i)), 2], zmax))


def test_peau_d_un_bloc_de_cubes_sans_faces_interieures():
    """FA2 : 8 cubes -> 24 faces extérieures, aucune face intérieure ; FA3 :
    normales sortantes."""
    xyz, cellules = _bloc_de_cubes(2)
    peau = hf.construire_peau(*_grille(cellules), xyz)
    assert len(peau) == 24 and peau.volume.all() and (peau.tailles == 4).all()
    centre = xyz.mean(axis=0)
    for i in range(len(peau)):
        milieu = xyz[list(peau.coins(i))].mean(axis=0)
        assert np.dot(peau.normales[i], milieu - centre) > 0          # sortante


def test_face_plane_entiere_s_arrete_aux_aretes_vives():
    """FA4 : depuis une facette du dessus, les 4 facettes du dessus et rien
    d'autre (angle droit sur les bords) ; avec 91°, tout le bloc."""
    xyz, cellules = _bloc_de_cubes(2)
    peau = hf.construire_peau(*_grille(cellules), xyz)
    depart = _face_du_haut(peau, xyz)
    prises = hf.propager(peau, depart, 30)
    assert prises[0] == depart and len(prises) == 4
    assert all(np.allclose(xyz[list(peau.coins(int(i))), 2], 2) for i in prises)
    assert len(hf.propager(peau, depart, 91)) == 24


def _cylindre_de_coques(cotes=12, retourner=()):
    """Tube de `cotes` coques quadrangles (angle entre voisines = 360/cotes)."""
    angles = np.linspace(0, 2 * np.pi, cotes, endpoint=False)
    bas = np.c_[np.cos(angles), np.sin(angles), np.zeros(cotes)]
    xyz = np.vstack([bas, bas + (0, 0, 1)])
    cellules = []
    for i in range(cotes):
        j = (i + 1) % cotes
        noeuds = [i, j, cotes + j, cotes + i]
        cellules.append((QUAD, noeuds[::-1] if i in retourner else noeuds))
    return xyz, cellules


def test_trou_en_coques_seuil_et_orientation_quelconque():
    """FA4 : 12 facettes à 30° l'une de l'autre : prises en entier au-dessus
    de 30°, une seule en dessous ; une coque retournée ne coupe rien (on
    compare des directions)."""
    xyz, cellules = _cylindre_de_coques(12, retourner=(3, 7))
    peau = hf.construire_peau(*_grille(cellules), xyz)
    assert len(peau) == 12 and not peau.volume.any()
    assert len(hf.propager(peau, 0, 31)) == 12
    assert list(hf.propager(peau, 0, 29)) == [0]


def test_coque_garde_l_ordre_de_l_element():
    """FA3 : une coque n'est pas réorientée."""
    xyz, cellules = _cylindre_de_coques(6, retourner=(2,))
    peau = hf.construire_peau(*_grille(cellules), xyz)
    rang = int(np.flatnonzero(peau.cellules == 2)[0])
    assert peau.coins(rang) == tuple(cellules[2][1])


def test_brique_repliee_retrouve_la_face_du_voisin():
    """FA2, cas limite : un prisme écrit en /BRICK replié (nœud répété) contre
    un cube : la face commune n'est pas sur la peau."""
    xyz = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1),
                    (2, 0, 0), (2, 0, 1)], dtype=float)
    cube = (HEXA, [0, 1, 2, 3, 4, 5, 6, 7])
    # Prisme à droite (x de 1 à 2), face commune x = 1 : 1, 2, 6, 5 ; nœuds 2 et 6 répétés.
    prisme = (HEXA, [1, 8, 2, 2, 5, 9, 6, 6])
    peau = hf.construire_peau(*_grille([cube, prisme]), xyz)
    communes = [i for i in range(len(peau)) if set(peau.coins(i)) == {1, 2, 5, 6}]
    assert communes == []


def test_tetra_quadratique_seuls_les_coins():
    """FA2 : un TETRA10 donne 4 faces de 3 coins, sans nœud milieu."""
    xyz = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (0.5, 0, 0), (0.5, 0.5, 0), (0, 0.5, 0),
                    (0, 0, 0.5), (0.5, 0, 0.5), (0, 0.5, 0.5)], dtype=float)
    peau = hf.construire_peau(*_grille([(TETRA10, list(range(10)))]), xyz)
    assert len(peau) == 4 and (peau.tailles == 3).all()
    assert all(max(peau.coins(i)) <= 3 for i in range(len(peau)))
    assert peau.trouver((2, 1, 0)) is not None and peau.trouver((0, 1, 4)) is None


def test_face_d_aire_nulle_ne_transmet_pas():
    """FA6 : une coque aplatie (aire nulle) entre deux coques n'est jamais
    prise, sauf au départ."""
    xyz = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
                    (2, 0, 0), (2, 1, 0), (3, 0, 0), (3, 1, 0)], dtype=float)
    xyz[5] = xyz[4] + (0, 1, 0)
    cellules = [(QUAD, [0, 1, 2, 3]), (QUAD, [1, 4, 4, 1]), (QUAD, [4, 6, 7, 5])]
    peau = hf.construire_peau(*_grille(cellules), xyz)
    assert not peau.normales[1].any()
    assert list(hf.propager(peau, 0, 89)) == [0]
    assert list(hf.propager(peau, 1, 89)) == [1]


def test_cas_limites_barres_seules_et_depart_hors_peau():
    xyz = np.zeros((2, 3))
    peau = hf.construire_peau(*_grille([(BARRE, [0, 1])]), xyz)
    assert len(peau) == 0
    with pytest.raises(IndexError):
        hf.propager(peau, 0)
    xyz, cellules = _bloc_de_cubes(1)
    peau = hf.construire_peau(*_grille(cellules), xyz)
    with pytest.raises(IndexError):
        hf.propager(peau, len(peau))


def test_bloc_moyen_reste_rapide():
    """FA7 : 20 x 20 x 20 cubes (8 000 éléments) : peau et propagation sans
    boucle par élément."""
    import time
    xyz, cellules = _bloc_de_cubes(20)
    debut = time.perf_counter()
    peau = hf.construire_peau(*_grille(cellules), xyz)
    prises = hf.propager(peau, _face_du_haut(peau, xyz))
    assert len(peau) == 6 * 400 and len(prises) == 400
    assert time.perf_counter() - debut < 5
