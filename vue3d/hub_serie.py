# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_serie.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17) — courbe d'une sonde au cours du temps (lot 4bis
          de la feuille de route de la vue 3D)
================================================================================

ROLE DU MODULE
--------------
Lire la valeur d'UN élément ou d'UN nœud sur TOUS les pas d'un .vtkhdf, pour
tracer sa courbe au cours du temps (sonde de la vue 3D, P15 de hub_vue3d).

Pourquoi pas VTK : vtkHDFReader lit un pas entier (le champ de toutes les
pièces) ; sur les calculs de Louis (100 à 400 pas de 10 à 500 Mo), une seule
courbe relirait des gigaoctets. Ici le fichier est lu avec h5py, qui ne lit
que la ligne du point voulu à chaque pas : quelques octets par pas.

FORMAT LU (VTKHDF 2.x, PartitionedDataSetCollection du convertisseur Kitware)
------------------------------------------------------------------------------
    /VTKHDF/<pièce>/PointData/<champ>   (lignes de tous les pas, à la suite)
    /VTKHDF/<pièce>/CellData/<champ>
    /VTKHDF/<pièce>/NumberOfPoints, NumberOfCells   (une valeur par pas)
    /VTKHDF/<pièce>/Steps/Values                    (temps des pas)
    /VTKHDF/<pièce>/Steps/PointDataOffsets/<champ>  (début du pas dans le tableau)
    /VTKHDF/<pièce>/Steps/CellDataOffsets/<champ>
Le point est désigné par son numéro RADIOSS (NODE_ID ou Element_ID, P14 de
hub_vue3d), jamais par un indice VTK.

INVARIANTS
----------
S1  Lecture seule : le fichier est ouvert en mode "r", rien n'est écrit.
S2  N'importe que numpy, h5py et coeur.hub_langue (pas de VTK, pas de Qt) :
    utilisable par le bureau comme par le serveur. h5py est importé à
    l'appel seulement : son absence donne un message (ErreurSerie), jamais
    un échec à l'import.
S3  Le rang du point dans un pas est cherché au premier pas, puis CONTRÔLÉ
    à chaque pas (son numéro est relu, un entier) : si l'ordre a changé, le
    numéro est recherché dans ce pas. Le convertisseur garde le même ordre
    à tous les pas, mais rien ne le garantit par écrit.
S4  Un pas où le point n'existe plus donne NaN (la courbe s'interrompt), pas
    une erreur.
S5  progression(pas, total) est appelée après chaque pas ; si elle rend
    False, la lecture s'arrête (SerieAnnulee). Rien n'est gardé en mémoire
    au-delà de la courbe.
================================================================================
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from coeur.hub_langue import tr

__version__ = "1.0"

POINT = "point"            # mêmes valeurs que hub_vue3d.POINT / CELLULE
CELLULE = "cellule"
ID_ELEMENT = "Element_ID"
ID_NOEUD = "NODE_ID"


class ErreurSerie(Exception):
    """Lecture impossible ; message pour l'utilisateur."""


class SerieAnnulee(Exception):
    """L'utilisateur a arrêté la lecture (S5)."""


@dataclass
class Serie:
    """Valeurs d'un champ en un point, pas par pas."""
    temps: np.ndarray        # (pas,)
    valeurs: np.ndarray      # (pas, composantes), NaN où le point manque (S4)
    piece: str
    lieu: str
    champ: str
    numero: int


def _h5py():
    try:
        import h5py
    except ImportError as erreur:
        raise ErreurSerie(tr("La courbe d'une sonde a besoin de la bibliothèque h5py, qui n'est pas "
                             "installée ({erreur}). Lancez Installer_dependances.bat, puis "
                             "relancez SimulHub.").format(erreur=erreur)) from erreur
    return h5py


def _groupe_piece(racine, piece: str):
    """Groupe HDF5 de la pièce : par son nom (celui que VTK affiche)."""
    if piece in racine and "Steps" in racine[piece]:
        return racine[piece]
    raise ErreurSerie(tr("Pièce introuvable dans le fichier : {piece}").format(piece=piece))


def lire_serie(chemin: str | Path, piece: str, lieu: str, champ: str, numero: int,
               progression: Callable[[int, int], bool] | None = None) -> Serie:
    """Valeurs de `champ` au nœud (lieu POINT) ou à l'élément (lieu CELLULE)
    de numéro RADIOSS `numero`, sur tous les pas.

    Raises:
        ErreurSerie : h5py absent, fichier illisible, pièce, champ ou numéro
            introuvable.
        SerieAnnulee : progression() a rendu False (S5).
    """
    h5py = _h5py()
    if lieu not in (POINT, CELLULE):
        raise ErreurSerie(tr("Lieu inconnu : {lieu}").format(lieu=lieu))
    try:
        fichier = h5py.File(str(chemin), "r")                     # S1
    except OSError as erreur:
        raise ErreurSerie(tr("{fichier} n'est pas un fichier VTKHDF lisible.").format(
            fichier=Path(chemin).name)) from erreur
    with fichier:
        if "VTKHDF" not in fichier:
            raise ErreurSerie(tr("{fichier} n'est pas un fichier VTKHDF lisible.").format(
                fichier=Path(chemin).name))
        groupe = _groupe_piece(fichier["VTKHDF"], piece)
        donnees_nom, decalages_nom, nombre_nom, id_nom = (
            ("PointData", "PointDataOffsets", "NumberOfPoints", ID_NOEUD) if lieu == POINT
            else ("CellData", "CellDataOffsets", "NumberOfCells", ID_ELEMENT))
        donnees = groupe[donnees_nom]
        if champ not in donnees:
            raise ErreurSerie(tr("La pièce {piece} n'a pas le champ {champ}.").format(
                piece=piece, champ=champ))
        if id_nom not in donnees:
            raise ErreurSerie(tr("La pièce {piece} n'a pas de numéros ({ids}).").format(
                piece=piece, ids=id_nom))
        valeurs_h5, ids_h5 = donnees[champ], donnees[id_nom]
        pas_h5 = groupe["Steps"]
        temps = np.asarray(pas_h5["Values"][:], dtype=float).reshape(-1)
        total = len(temps)
        decalages = pas_h5[decalages_nom]
        debut_valeurs = np.asarray(decalages[champ][:]).reshape(-1)
        debut_ids = np.asarray(decalages[id_nom][:]).reshape(-1)
        nombres = np.asarray(groupe[nombre_nom][:]).reshape(-1)
        composantes = 1 if valeurs_h5.ndim == 1 else valeurs_h5.shape[1]
        sortie = np.full((total, composantes), np.nan)

        rang = None
        for pas in range(total):
            n = int(nombres[pas] if pas < len(nombres) else nombres[-1])
            d_ids = int(debut_ids[pas])
            # S3 : rang trouvé une fois, contrôlé à chaque pas.
            if rang is None or rang >= n or int(ids_h5[d_ids + rang]) != numero:
                egaux = np.nonzero(np.asarray(ids_h5[d_ids:d_ids + n]).reshape(-1) == numero)[0]
                rang = int(egaux[0]) if len(egaux) else None
            if rang is not None:                                       # S4 sinon
                sortie[pas] = np.asarray(valeurs_h5[int(debut_valeurs[pas]) + rang],
                                         dtype=float).reshape(-1)
            if progression is not None and progression(pas + 1, total) is False:
                raise SerieAnnulee()
        if np.isnan(sortie).all():
            raise ErreurSerie(tr("Numéro {numero} introuvable dans la pièce {piece}.").format(
                numero=numero, piece=piece))
    return Serie(temps=temps, valeurs=sortie, piece=piece, lieu=lieu, champ=champ, numero=int(numero))
