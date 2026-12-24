# -*- coding: utf-8 -*-
"""SimulHub — RL1. Repères cartésiens fixes du Starter, indépendants de Qt.
VERSION : 1.2 (2026-12-24, RL6 : points O, X, Y) ; 1.1 (2026-12-24, RL5 : recensement pour l'arbre et la vue) ; 1.0 (2026-12-21)
Le .shm garde les coordonnées de trois points, jamais leurs tags.
RL6. Demande de Louis : le repère se définit par O, X, Y et sa normale Z′ en
découle. Il s'écrit {"O": [..], "X": [..], "Y": [..]}. Une liste [O, Y, Z] est
l'ancienne forme : elle garde son sens, sinon l'effort d'une étude enregistrée
changerait de direction sans prévenir. Ne jamais lire une liste comme O, X, Y.
Les lignes portent chacune leur copie. Seule la génération mutualise les cartes.
"""
import re
import numpy as np
from coeur.hub_langue import tr

__version__ = "1.2"


def depuis_points(points):
    """RL6. Repère à enregistrer, depuis trois points dans l'ordre O, X, Y."""
    o, x, y = points
    return {"O": list(o), "X": list(x), "Y": list(y)}


def coordonnees(repere):
    """Les trois points donnés, un par ligne : O, X, Y, ou O, Y, Z (ancienne forme)."""
    from mailleur.hub_calcul import nombre
    if isinstance(repere, dict):
        repere = [repere.get(n) for n in "OXY"]
        if None in repere:
            raise ValueError(tr("Trois points O, X et Y sont nécessaires."))
    if not isinstance(repere, (tuple, list)) or len(repere) != 3 or any(
            not isinstance(p, (tuple, list)) or len(p) != 3 for p in repere):
        raise ValueError(tr("Trois points O, X et Y sont nécessaires."))
    return np.array([[nombre(v) for v in p] for p in repere])


def base(repere):
    """Vecteurs unitaires en lignes.

    O, X, Y : X′ suit OX, Z′ est normal au plan OXY, Y′ = Z′ × X′.
    O, Y, Z (ancienne forme) : Z′ suit OZ, X′ = Y × Z′, Y′ = Z′ × X′."""
    if repere is None:
        return np.eye(3)
    o, p, q = coordonnees(repere)
    def unitaire(v):
        longueur = np.linalg.norm(v)
        if not np.isfinite(longueur) or longueur <= 1e-10:
            raise ValueError(tr("Repère local invalide. Choisissez trois points distincts et non alignés."))
        return v / longueur
    if isinstance(repere, dict):
        x = unitaire(p - o)
        z = unitaire(np.cross(x, unitaire(q - o)))
    else:
        z = unitaire(q - o)
        x = unitaire(np.cross(unitaire(p - o), z))
    return np.array([x, np.cross(z, x), z])


def points_oxy(repere):
    """RL6. Points O, X, Y à montrer. Une ancienne forme est convertie : mêmes
    origine et axes, X et Y à 1 mm de O."""
    points = coordonnees(repere)
    if isinstance(repere, dict):
        return points
    x, y, _ = base(repere)
    return np.array([points[0], points[0] + x, points[0] + y])


def direction(ligne):
    return base(ligne.get("repere"))["XYZ".index(ligne["axe"])]


def cle(repere):
    """Clé de comparaison : même origine et mêmes axes, donc même carte /SKEW/FIX (RL2)."""
    from mailleur.hub_calcul import reel
    # Arrondi : ni « -0 » ni reste de calcul, sinon deux repères égaux auraient deux cartes.
    _, y, z = np.round(base(repere), 12) + 0.
    return tuple("".join(reel(v) for v in p) for p in (coordonnees(repere)[0], y, z))


def recenser(modele):
    """RL5. Repères distincts des conditions, articulations et chargements.

    Rend, dans l'ordre du fichier, des dictionnaires : `cle` ; `repere` ;
    `erreur`, vide si le repère se calcule ; `usages`, une liste de
    (famille, rang, nom, actif). Un repère invalide est rendu avec son motif,
    jamais ignoré : l'utilisateur doit pouvoir le retrouver."""
    if modele is None:
        return []
    trouves = {}
    for famille, lignes in (("conditions", modele.definitions.get("conditions", [])),
                            ("articulations", modele.definitions.get("articulations", [])),
                            ("charges", modele.calcul.charges)):
        for rang, ligne in enumerate(lignes):
            repere = ligne.get("repere")
            if repere is None:
                continue
            try:
                identite, erreur = cle(repere), ""
            except ValueError as exc:
                identite, erreur = ("invalide", str(repere)), str(exc)
            trouves.setdefault(identite, dict(cle=identite, repere=repere, erreur=erreur, usages=[]))[
                "usages"].append((famille, rang, ligne.get("nom", ""), bool(ligne.get("actif", True))))
    return list(trouves.values())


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
        repere = ligne.get("repere")
        if repere is None:
            return 0
        if ligne["genre"] == "PLOAD":
            raise ValueError(tr("Une pression suit la normale de la surface."))
        carte = cle(repere)
        if carte not in self.ids:
            numero = len(self.ids) + 1
            while numero in self.pris:
                numero += 1
            self.pris.add(numero)
            self.ids[carte] = numero
            self.lignes.extend([f"/SKEW/FIX/{numero}", f"Repere_{numero}", *carte])
        return self.ids[carte]
