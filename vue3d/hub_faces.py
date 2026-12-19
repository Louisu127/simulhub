# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_faces.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-19 : lot M0 du chantier mailleur, « face entière par
          angle », FA1–FA7)
================================================================================

ROLE DU MODULE
--------------
Trouver la PEAU d'une pièce maillée (ses faces extérieures) et, à partir
d'une face cliquée, toutes les faces voisines qui continuent la même surface
tant que l'angle entre deux faces voisines reste sous un seuil. C'est le mode
« surface par angle » de PrePoMax : un clic sur une facette d'une face plane
ou d'un trou prend toute la face ou tout le trou, en s'arrêtant aux arêtes
vives.

Ce module ne connaît ni VTK ni Qt : il travaille sur des tableaux numpy
(types de cellules au sens VTK, connectivité en RANGS de nœuds, coordonnées).
vue3d/hub_modele lui passe la grille d'une pièce, et l'interface
(bureau/hub_gui_modele, GM17) ajoute les faces trouvées à la sélection.

PLACE DANS L'ARCHITECTURE
-------------------------
    vue3d/hub_maillage.py   lecture du .rad / .inp
    vue3d/hub_faces.py      CE MODULE : peau d'une pièce, propagation par angle
    vue3d/hub_modele.py     objets VTK ; `faces_par_angle` (MO11) appelle ce module
    bureau/hub_gui_modele.py  mode de la souris « face entière » (GM17)

INVARIANTS
----------
FA1 Lecture seule, aucun fichier, aucun VTK, aucun Qt : des tableaux numpy en
    entrée, des tableaux numpy en sortie.
FA2 PEAU = faces de coin (3 ou 4 nœuds, sans les nœuds milieux d'un élément
    quadratique) citées par UN SEUL élément de la pièce, plus chaque coque
    (élément 2D) elle-même. Deux faces sont la même si elles ont les mêmes
    nœuds, dans n'importe quel ordre. Une barre n'a pas de face.
FA3 ORIENTATION : une face de volume est rangée pour que sa normale (main
    droite) SORTE de l'élément (même règle que MO9 de hub_modele, que
    rad_edition écrit dans /SURF/SEG) ; une coque garde l'ordre de l'élément.
FA4 ANGLE : deux faces voisines (une arête commune) continuent la même surface
    si l'angle entre leurs normales est <= au seuil. Pour deux faces de
    volume, les normales sont sortantes, donc un pli à 90° ou une arête vive
    arrête la propagation. Si l'une des deux est une coque, on compare les
    DIRECTIONS (valeur absolue), car l'orientation des coques voisines n'est
    pas garantie : un retournement complet de coque (180°) passerait, c'est
    accepté.
FA5 Le critère est LOCAL (de proche en proche), comme dans PrePoMax : un
    congé tangent prolonge la surface, c'est voulu ; il n'y a pas de limite
    d'angle cumulé.
FA6 Une face d'aire nulle (élément dégénéré, nœuds confondus) fait partie de
    la peau mais n'a pas de normale : elle n'est jamais prise par la
    propagation et ne la transmet pas, sauf si c'est la face de départ.
FA7 Pas de boucle Python par élément pour construire la peau (tableaux
    numpy, par type de cellule) ; seul le parcours de la propagation est une
    boucle, sur les faces de la peau prises.
================================================================================
"""

from __future__ import annotations

from collections import deque

import numpy as np

__version__ = "1.0"

ANGLE_PAR_DEFAUT = 30.0       # degrés : un trou de 12 facettes ou plus passe, un angle droit non

# FA2 : faces de COIN de chaque type de cellule VTK (rangs locaux dans la
# cellule), dans l'ordre de VTK. Les types quadratiques ont les mêmes coins
# en tête de leur connectivité. L'orientation est corrigée ensuite (FA3).
_TETRA = ((0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1))
_HEXA = ((0, 4, 7, 3), (1, 2, 6, 5), (0, 1, 5, 4), (3, 7, 6, 2), (0, 3, 2, 1), (4, 5, 6, 7))
_PRISME = ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0))
_PYRAMIDE = ((0, 3, 2, 1), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4))
FACES_PAR_TYPE: dict[int, tuple[tuple[int, ...], ...]] = {
    10: _TETRA, 24: _TETRA,            # VTK_TETRA, VTK_QUADRATIC_TETRA
    12: _HEXA, 25: _HEXA,              # VTK_HEXAHEDRON, VTK_QUADRATIC_HEXAHEDRON
    13: _PRISME, 26: _PRISME,          # VTK_WEDGE, VTK_QUADRATIC_WEDGE
    14: _PYRAMIDE,                     # VTK_PYRAMID
}
# Coques (FA2, FA3) : nombre de nœuds de coin.
COINS_COQUE: dict[int, int] = {5: 3, 22: 3, 9: 4, 23: 4}   # triangle, quad, et quadratiques


class Peau:
    """Peau d'une pièce (FA2, FA3).

    Attributs (n = nombre de faces de la peau) :
        faces    : (n, 4) rangs des nœuds de coin ; un triangle répète son
                   dernier nœud en 4e colonne (la méthode de Newell n'en est
                   pas changée, et l'arête répétée est ignorée) ;
        tailles  : (n,) 3 ou 4 ;
        volume   : (n,) True pour une face d'élément volumique (orientée, FA3) ;
        normales : (n, 3) normales unitaires (zéro pour une face d'aire nulle, FA6) ;
        cellules : (n,) rang de la cellule d'origine dans la grille.
    """

    def __init__(self, faces: np.ndarray, tailles: np.ndarray, volume: np.ndarray,
                 normales: np.ndarray, cellules: np.ndarray) -> None:
        self.faces = faces
        self.tailles = tailles
        self.volume = volume
        self.normales = normales
        self.cellules = cellules
        self._index: dict[tuple[int, ...], int] | None = None
        self._voisins: tuple[np.ndarray, np.ndarray] | None = None

    def __len__(self) -> int:
        return len(self.faces)

    def coins(self, rang: int) -> tuple[int, ...]:
        """Rangs des nœuds de la face `rang`, sans la répétition d'un triangle."""
        return tuple(int(n) for n in self.faces[rang, :self.tailles[rang]])

    def trouver(self, rangs_noeuds) -> int | None:
        """Rang de la face de peau qui a ces nœuds (dans n'importe quel ordre),
        ou None. L'index est construit au premier appel."""
        if self._index is None:
            self._index = {tuple(sorted(set(self.coins(i)))): i for i in range(len(self))}
        return self._index.get(tuple(sorted(set(int(n) for n in rangs_noeuds))))

    def voisins(self) -> tuple[np.ndarray, np.ndarray]:
        """Paires (a, b) de faces de la peau qui ont une arête commune (FA4),
        en tableaux numpy ; calculées une fois."""
        if self._voisins is None:
            self._voisins = _paires_voisines(self.faces)
        return self._voisins


def construire_peau(types: np.ndarray, decalages: np.ndarray, connectivite: np.ndarray,
                    xyz: np.ndarray) -> Peau:
    """Peau d'une pièce à partir de sa grille (FA2, FA3, FA7).

    Args:
        types : (c,) type VTK de chaque cellule ;
        decalages : (c+1,) début de chaque cellule dans `connectivite` ;
        connectivite : rangs des nœuds (dans `xyz`), cellule après cellule ;
        xyz : (N, 3) coordonnées de tous les nœuds.
    """
    types = np.asarray(types, dtype=np.int64)
    decalages = np.asarray(decalages, dtype=np.int64)
    connectivite = np.asarray(connectivite, dtype=np.int64)
    xyz = np.asarray(xyz, dtype=float)
    faces, cellules, centres = [], [], []
    coques, cellules_coques = [], []
    for genre in np.unique(types):
        rangs = np.flatnonzero(types == genre)
        if not len(rangs):
            continue
        genre = int(genre)
        if genre in FACES_PAR_TYPE:
            # Nœuds de coin de chaque cellule de ce type, en (m, nombre de coins).
            modele = FACES_PAR_TYPE[genre]
            nombre_coins = max(max(f) for f in modele) + 1
            debuts = decalages[rangs]
            noeuds = connectivite[debuts[:, None] + np.arange(nombre_coins)[None, :]]
            centre = xyz[noeuds].mean(axis=1)
            for face in modele:
                colonnes = list(face) + [face[-1]] * (4 - len(face))      # triangle : dernier répété
                faces.append(noeuds[:, colonnes])
                cellules.append(rangs)
                centres.append(centre)
        elif genre in COINS_COQUE:
            nombre = COINS_COQUE[genre]
            debuts = decalages[rangs]
            noeuds = connectivite[debuts[:, None] + np.arange(nombre)[None, :]]
            colonnes = list(range(nombre)) + [nombre - 1] * (4 - nombre)
            coques.append(noeuds[:, colonnes])
            cellules_coques.append(rangs)
        # Autres types (barres, ressorts, points) : pas de face (FA2).
    morceaux_faces, morceaux_cellules, morceaux_volume = [], [], []
    if faces:
        toutes = np.concatenate(faces)
        cellules_v = np.concatenate(cellules)
        centres_v = np.concatenate(centres)
        # Clé = nœuds DISTINCTS triés, complétés par -1 : une face d'élément
        # dégénéré (nœud répété, cas courant des /BRICK repliées) retrouve la
        # face du voisin quelle que soit la place du nœud répété.
        cles = np.sort(toutes, axis=1)
        cles[:, 1:][cles[:, 1:] == cles[:, :-1]] = -1
        cles = np.sort(cles, axis=1)
        _, inverse, comptes = np.unique(cles, axis=0, return_inverse=True, return_counts=True)
        exterieures = comptes[inverse.reshape(-1)] == 1                 # FA2 : citée une seule fois
        toutes, cellules_v, centres_v = toutes[exterieures], cellules_v[exterieures], centres_v[exterieures]
        # FA3 : retourner les faces dont la normale entre dans l'élément.
        normales = _newell(xyz, toutes)
        milieux = xyz[toutes].mean(axis=1)
        rentrantes = np.einsum("ij,ij->i", normales, milieux - centres_v) < 0
        toutes[rentrantes] = _retourner(toutes[rentrantes])
        morceaux_faces.append(toutes)
        morceaux_cellules.append(cellules_v)
        morceaux_volume.append(np.ones(len(toutes), dtype=bool))
    if coques:
        morceaux_faces.append(np.concatenate(coques))
        morceaux_cellules.append(np.concatenate(cellules_coques))
        morceaux_volume.append(np.zeros(sum(len(c) for c in coques), dtype=bool))
    if not morceaux_faces:
        vide = np.zeros((0, 4), dtype=np.int64)
        return Peau(vide, np.zeros(0, dtype=np.int64), np.zeros(0, dtype=bool),
                    np.zeros((0, 3)), np.zeros(0, dtype=np.int64))
    toutes = np.concatenate(morceaux_faces)
    tailles = np.where(toutes[:, 3] == toutes[:, 2], 3, 4)
    normales = _newell(xyz, toutes)
    longueurs = np.linalg.norm(normales, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        unitaires = np.where(longueurs[:, None] > 0, normales / longueurs[:, None], 0.0)
    return Peau(toutes, tailles, np.concatenate(morceaux_volume), unitaires,
                np.concatenate(morceaux_cellules))


def propager(peau: Peau, depart: int, angle_deg: float = ANGLE_PAR_DEFAUT) -> np.ndarray:
    """Rangs (dans la peau) des faces atteintes depuis `depart` sans franchir
    d'arête où l'angle entre faces voisines dépasse `angle_deg` (FA4, FA5,
    FA6). La face de départ est toujours rendue, en premier.

    Raises:
        IndexError : `depart` n'est pas une face de la peau.
    """
    if not 0 <= int(depart) < len(peau):
        raise IndexError(depart)
    a, b = peau.voisins()
    n = peau.normales
    produits = np.einsum("ij,ij->i", n[a], n[b])
    une_coque = ~(peau.volume[a] & peau.volume[b])
    produits = np.where(une_coque, np.abs(produits), produits)              # FA4
    nulles = ~np.any(n[a], axis=1) | ~np.any(n[b], axis=1)                  # FA6
    seuil = np.cos(np.radians(float(angle_deg))) - 1e-9
    garder = (produits >= seuil) & ~nulles
    a, b = a[garder], b[garder]
    # Liste d'adjacence en tableaux triés (CSR), parcours en largeur.
    origines = np.concatenate([a, b])
    cibles = np.concatenate([b, a])
    ordre = np.argsort(origines, kind="stable")
    origines, cibles = origines[ordre], cibles[ordre]
    debuts = np.searchsorted(origines, np.arange(len(peau) + 1))
    vues = np.zeros(len(peau), dtype=bool)
    vues[int(depart)] = True
    resultat = [int(depart)]
    file = deque([int(depart)])
    while file:
        courante = file.popleft()
        for voisine in cibles[debuts[courante]:debuts[courante + 1]]:
            if not vues[voisine]:
                vues[voisine] = True
                resultat.append(int(voisine))
                file.append(int(voisine))
    return np.asarray(resultat, dtype=np.int64)


def _newell(xyz: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """Normales (non unitaires) de faces (m, 4) par la méthode de Newell,
    juste aussi pour un quadrangle gauche ; un triangle (dernier nœud
    répété) donne la normale du triangle."""
    p = xyz[faces]                          # (m, 4, 3)
    q = np.roll(p, -1, axis=1)
    return np.stack([
        np.sum((p[:, :, 1] - q[:, :, 1]) * (p[:, :, 2] + q[:, :, 2]), axis=1),
        np.sum((p[:, :, 2] - q[:, :, 2]) * (p[:, :, 0] + q[:, :, 0]), axis=1),
        np.sum((p[:, :, 0] - q[:, :, 0]) * (p[:, :, 1] + q[:, :, 1]), axis=1),
    ], axis=1)


def _retourner(faces: np.ndarray) -> np.ndarray:
    """Inverse l'ordre des nœuds en gardant la convention du triangle (dernier
    nœud répété) : (a, b, c, c) -> (c, b, a, a) ; (a, b, c, d) -> (d, c, b, a)."""
    triangles = faces[:, 3] == faces[:, 2]
    sortie = faces[:, ::-1].copy()
    sortie[triangles] = faces[triangles][:, [2, 1, 0, 0]]
    return sortie


def _paires_voisines(faces: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Paires de faces qui partagent une arête (arêtes répétées d'un
    triangle ignorées). Une arête commune à plus de deux faces relie chaque
    face à la suivante dans le tri : la connexité est la même."""
    m = len(faces)
    if not m:
        vide = np.zeros(0, dtype=np.int64)
        return vide, vide
    debut = faces
    fin = np.roll(faces, -1, axis=1)
    aretes = np.stack([np.minimum(debut, fin), np.maximum(debut, fin)], axis=2).reshape(-1, 2)
    proprietaires = np.repeat(np.arange(m), 4)
    utiles = aretes[:, 0] != aretes[:, 1]
    aretes, proprietaires = aretes[utiles], proprietaires[utiles]
    ordre = np.lexsort((aretes[:, 1], aretes[:, 0]))
    aretes, proprietaires = aretes[ordre], proprietaires[ordre]
    memes = np.all(aretes[1:] == aretes[:-1], axis=1)
    a, b = proprietaires[:-1][memes], proprietaires[1:][memes]
    differentes = a != b
    return a[differentes], b[differentes]
