# -*- coding: utf-8 -*-
"""SimulHub — RL1. Repères cartésiens fixes du Starter, indépendants de Qt.
VERSION : 1.0 (2026-12-21)
Le .shm garde les coordonnées de trois points O, Y, Z, jamais leurs tags.
Les lignes portent chacune leur copie. Seule la génération mutualise les cartes.
"""
import re
import numpy as np
from coeur.hub_langue import tr

__version__ = "1.0"


def coordonnees(repere):
    from mailleur.hub_calcul import nombre
    if not isinstance(repere, (tuple, list)) or len(repere) != 3 or any(
            not isinstance(p, (tuple, list)) or len(p) != 3 for p in repere):
        raise ValueError(tr("Trois points O, Y et Z sont nécessaires."))
    return np.array([[nombre(v) for v in p] for p in repere])


def base(repere):
    """Vecteurs unitaires en lignes. Z prioritaire, X = Y × Z, puis Y = Z × X."""
    if repere is None:
        return np.eye(3)
    o, y, z = coordonnees(repere)
    def unitaire(v):
        longueur = np.linalg.norm(v)
        if not np.isfinite(longueur) or longueur <= 1e-10:
            raise ValueError(tr("Repère local invalide. Choisissez trois points distincts et non alignés."))
        return v / longueur
    z = unitaire(z - o)
    x = unitaire(np.cross(unitaire(y - o), z))
    return np.array([x, np.cross(z, x), z])


def direction(ligne):
    return base(ligne.get("repere"))["XYZ".index(ligne["axe"])]


class Reperes:
    """RL2. Les /FRAME et /SKEW partagent le même espace d'identifiants."""
    def __init__(self, cartes=(), texte=""):
        self.ids = {}
        self.lignes = []
        self.pris = set()
        for bloc in [texte, *(c["texte"] for c in cartes
                              if c.get("actif", True) and c["destination"] == "Starter")]:
            self.pris.update(map(int, re.findall(r"^/(?:SKEW|FRAME)/[^/\s]+/(\d+)", bloc, re.I | re.M)))

    def identifiant(self, ligne):
        from mailleur.hub_calcul import reel
        repere = ligne.get("repere")
        if repere is None:
            return 0
        if ligne["genre"] == "PLOAD":
            raise ValueError(tr("Une pression suit la normale de la surface."))
        _, y, z = base(repere)
        cle = tuple("".join(reel(v) for v in p) for p in (coordonnees(repere)[0], y, z))
        if cle not in self.ids:
            numero = len(self.ids) + 1
            while numero in self.pris:
                numero += 1
            self.pris.add(numero)
            self.ids[cle] = numero
            self.lignes.extend([f"/SKEW/FIX/{numero}", f"Repere_{numero}", *cle])
        return self.ids[cle]
