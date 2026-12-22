# -*- coding: utf-8 -*-
"""SimulHub — hub_force_distribuee.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (M8, prismes quadratiques) ; 1.0 (2026-12-20)

FD1 La courbe donne la résultante en N, suivant un axe global fixe.
    Les coefficients nodaux sont positifs et normalisés à chaque export.
FD2 Les aires tributaires sont calculées sur la peau initiale, par facette
    linéarisée. Les nœuds de milieu d'arête font partie du contour.
FD3 Les contributions de toutes les facettes incidentes sont additionnées
    avant de former les groupes de nœuds pour /CLOAD. Aucun état de maillage
    n'est enregistré dans le .shm.
"""
from __future__ import annotations

import math

from coeur.hub_langue import tr

__version__ = "1.1"

DISTRIBUEE = "FORCE_DISTRIBUEE"

# MC4 : rangs Gmsh des milieux dans les connectivités TETRA10 et BRIC20.
_MILIEUX = {
    10: {(0, 1): 4, (1, 2): 5, (0, 2): 6, (0, 3): 7, (2, 3): 8, (1, 3): 9},
    15: {(0, 1): 6, (0, 2): 7, (0, 3): 8, (1, 2): 9, (1, 4): 10,
         (2, 5): 11, (3, 4): 12, (3, 5): 13, (4, 5): 14},
    20: {(0, 1): 8, (0, 3): 9, (0, 4): 10, (1, 2): 11, (1, 5): 12,
         (2, 3): 13, (2, 6): 14, (3, 7): 15, (4, 5): 16, (4, 7): 17,
         (5, 6): 18, (6, 7): 19},
}


def verifier_repartition(mode, cible, surfaces):
    """Le contrôle du côté unique est possible après résolution du maillage."""
    if mode not in ("noeuds", "aire"):
        raise ValueError(tr("Mode de répartition de la force inconnu."))
    if mode == "aire" and surfaces is not None and cible not in surfaces:
        raise ValueError(tr("La répartition par aire exige uniquement des faces à un seul côté."))


def contour(type_element, coins):
    """FD2. Sommets et éventuels milieux dans l'ordre cyclique de la face."""
    milieux = _MILIEUX.get(type_element)
    if milieux is None:
        return coins
    rangs = []
    for a, b in zip(coins, coins[1:] + coins[:1]):
        rangs.extend((a, milieux[min(a, b), max(a, b)]))
    return rangs


def aires_nodales(maillage, contours, attendus, nom):
    """FD2–FD3. Aire par identifiant de nœud, calculée par lots de même taille.

    Chaque arête et le barycentre du contour forment un triangle. Un tiers
    de son aire revient à chaque extrémité. La part du barycentre est
    redistribuée à parts égales aux nœuds dont il est la moyenne.
    """
    import numpy as np
    sommes = {}
    for lignes in contours.values():
        indices = np.asarray(lignes, dtype=np.int64)
        points = maillage.noeuds[indices]
        rayons = points - points.mean(axis=1, keepdims=True)
        normales = np.cross(rayons, np.roll(rayons, -1, axis=1))
        aires = np.linalg.norm(normales, axis=2) / 2
        sens = np.einsum("ijk,ik->ij", normales, normales.sum(axis=1))
        if not np.isfinite(aires).all() or np.any(aires <= 0) or np.any(sens <= 0):
            raise ValueError(tr("Force distribuée sur « {nom} » : facette dégénérée ou repliée.").format(nom=nom))
        parts = (aires + np.roll(aires, 1, axis=1) + aires.mean(axis=1, keepdims=True)) / 3
        for identifiant, part in zip(maillage.noeuds_ids[indices].flat, parts.flat):
            n = int(identifiant)
            sommes[n] = sommes.get(n, 0.) + float(part)
    if not sommes or sommes.keys() != set(attendus):
        raise ValueError(tr("Force distribuée sur « {nom} » : les nœuds de la peau et de la sélection diffèrent.").format(nom=nom))
    return sommes


def coefficients(noeuds, aires=None):
    """FD1. Retourne (coefficient par nœud, numéros) pour chaque poids distinct."""
    if not len(noeuds):
        raise ValueError(tr("Force distribuée sans nœud cible."))
    if aires is None:
        # MC9 : noeuds_de_selection fournit déjà une union sans doublon.
        return [(1. / len(noeuds), noeuds)]
    if not aires or aires.keys() != set(noeuds) or any(
            not math.isfinite(a) or a <= 0 for a in aires.values()):
        raise ValueError(tr("Les aires tributaires doivent être finies et strictement positives."))
    # Même groupe pour les aires égales à l'arrondi géométrique près.
    echelle = max(aires.values())
    classes = {}
    for n in sorted(aires):
        classes.setdefault(float(format(aires[n] / echelle, ".13g")), []).append(n)
    total = math.fsum(a * len(ids) for a, ids in classes.items())
    if min(classes) / total <= 0:
        raise ValueError(tr("Les aires tributaires doivent être finies et strictement positives."))
    return [(a / total, ids) for a, ids in classes.items()]
