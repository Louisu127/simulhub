# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — creer_etudes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-24 : lot M10, poutre en flexion)
================================================================================

ROLE DU MODULE
--------------
Fabrique les ÉTUDES DE DÉMONSTRATION livrées dans exemples/Demonstrations/ :
une CAO .step et un modèle .shm par étude, plus la bibliothèque de matériaux
bibliotheques/materiaux_demonstration.json. Outil de maintenance : SimulHub ne
l'appelle jamais. L'utilisateur ouvre les études livrées, il ne lance pas ce
script. Mode d'emploi et résultats attendus : docs/demonstrations.md.

PLACE DANS L'ARCHITECTURE
-------------------------
    outils/demonstrations/creer_etudes.py   CE SCRIPT (gmsh pour dessiner la CAO)
    mailleur/hub_lanceur.py                 relit la CAO comme le bureau
    mailleur/hub_fichier_modele.py          écrit le .shm, avec ses contrôles
    tests/test_hub_demonstrations.py        vérifie les études LIVRÉES

INVARIANTS
----------
DM1 Une étude passe par les mêmes fonctions que le bureau (identités, repères,
    écriture contrôlée) : le .shm n'est jamais composé à la main.
DM2 Les sélections ne citent que des faces et des sommets CAO. Des nœuds ou des
    éléments dépendraient du maillage, qui n'est pas livré et peut changer
    d'une version de Gmsh à l'autre.
DM3 Aucun .rad n'est livré : les produire est le but de la démonstration, et
    leur version suit le catalogue installé sur le poste (ER3).
DM4 Une étude existante n'est jamais remplacée sans --remplacer : quelqu'un a pu
    la modifier dans SimulHub.
DM5 Les valeurs théoriques sont calculées ici (`theorie_poutre`) ; la
    documentation et les tests s'y rapportent.

LANCEMENT (depuis la racine du dépôt)
---------
    python outils/demonstrations/creer_etudes.py [--sortie exemples] [--remplacer]
================================================================================
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:                     # lancé comme script
    sys.path.insert(0, str(RACINE))

import numpy as np

from mailleur import hub_calcul as ca, hub_definitions_cao as dc, hub_fichier_modele as fm
from mailleur import hub_identite_cao as ic, hub_lanceur as hl, hub_maillage_cao as mc
from mailleur.hub_force_distribuee import DISTRIBUEE
from radcoeur import rad_materiaux as rm

__version__ = "1.0"

PROJET = "Demonstrations"        # sans accent : le chemin est donné au solveur
POUTRE = "Poutre en flexion"

# Poutre console : axe X, largeur Y, hauteur Z. Unités Mg, mm, s, N, MPa.
LONGUEUR, LARGEUR, HAUTEUR = 200.0, 20.0, 10.0
YOUNG, POISSON, MASSE_VOLUMIQUE = 210000.0, 0.3, 7.85e-9
FORCE = 200.0                    # résultante sur la face libre, suivant -Z
TAILLE = 2.5                     # environ 4 éléments dans la hauteur
MONTEE, FIN = 0.0096, 0.020      # montée = 2 périodes propres (voir theorie_poutre)


def theorie_poutre() -> dict[str, float]:
    """Valeurs attendues de la poutre console (Euler-Bernoulli), DM5.

    Montée linéaire de durée Tr : l'oscillation qui reste ensuite sur le
    premier mode vaut fleche * |sin(pi Tr/T) / (pi Tr/T)|. Elle s'annule quand
    Tr est un multiple de la période T, d'où MONTEE = 2 T : le palier donne la
    flèche statique sans amortissement artificiel.
    """
    inertie = LARGEUR * HAUTEUR**3 / 12
    aire = LARGEUR * HAUTEUR
    fleche = FORCE * LONGUEUR**3 / (3 * YOUNG * inertie)
    frequence = 1.8751040687**2 / (2 * math.pi) * math.sqrt(
        YOUNG * inertie / (MASSE_VOLUMIQUE * aire * LONGUEUR**4))
    x = math.pi * MONTEE * frequence
    return {
        "fleche": fleche,                                          # mm
        "contrainte": FORCE * LONGUEUR * (HAUTEUR / 2) / inertie,  # MPa, peau, encastrement
        "energie": FORCE * fleche / 2,                             # N.mm = mJ
        "frequence": frequence,                                    # Hz
        "periode": 1 / frequence,                                  # s
        "residu": abs(math.sin(x) / x),                            # fraction de la flèche
        "masse": MASSE_VOLUMIQUE * aire * LONGUEUR,                # Mg
    }


def materiaux_demonstration() -> list[rm.Materiau]:
    """Matériaux cités par les études, à importer s'ils manquent sur le poste."""
    return [rm.Materiau(
        "S235", "elasto_plastique", description="Acier de construction non allié (EN 10025-2)",
        source="Valeurs usuelles de manuel (élasticité à température ambiante).",
        valeurs={"masse_volumique": rm.Valeur(7850.0, "kg/m3"),
                 "module_young": rm.Valeur(210.0, "GPa"),
                 "coefficient_poisson": rm.Valeur(0.3, "-")})]


def dessiner_poutre(chemin: Path) -> Path:
    """STEP de la poutre, un seul bloc. Date d'en-tête figée, sinon chaque
    fabrication changerait l'empreinte de la CAO (MF4)."""
    import gmsh
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.addBox(0, 0, 0, LONGUEUR, LARGEUR, HAUTEUR)
        gmsh.model.occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    texte = chemin.read_text(encoding="ascii")
    texte = re.sub(r"'\d{4}-\d\d-\d\dT[\d:]+'", "'2026-12-24T00:00:00'", texte)
    # Open CASCADE nomme le solide d'après son traducteur : nom lisible à la place.
    texte = re.sub(r"'Open CASCADE STEP translator [^']*'", "'Poutre'", texte)
    chemin.write_bytes(texte.encode("ascii"))
    return chemin


def face_plane(g, axe: int, valeur: float) -> int:
    """La face dont tous les points ont la coordonnée donnée."""
    faces = [tag for tag in g.faces
             if np.allclose(g.points[g.triangles[g.faces_triangles == tag]][..., axe], valeur, atol=1e-6)]
    if len(faces) != 1:
        raise ValueError(f"face introuvable ou multiple : axe {axe}, {valeur}")
    return faces[0]


def retenir_face(g, tag: int) -> fm.FaceRetenue:
    """Face avec son repère ; signature et pièce parente sont mises par `recaler` (DM1)."""
    return fm.FaceRetenue(tag, g.faces[tag].genre, tuple(float(v) for v in g.point_de_face(tag)))


def retenir_sommet(g, position) -> fm.PointRetenu:
    """Le sommet CAO placé à `position`."""
    distances = np.linalg.norm(g.sommets - np.asarray(position, float), axis=1)
    i = int(distances.argmin())
    if distances[i] > 1e-6:
        raise ValueError(f"sommet introuvable : {position}")
    return fm.PointRetenu(int(g.sommets_tags[i]), tuple(float(v) for v in g.sommets[i]))


def creer_poutre(dossier: Path) -> Path:
    """Étude complète dans `dossier` ; rend le chemin du .shm."""
    (dossier / "geometrie").mkdir(parents=True, exist_ok=True)
    cao = dessiner_poutre(dossier / "geometrie" / "poutre.step")
    g = hl.lire_geometrie(cao, utiliser_cache=False)
    piece, = g.pieces
    modele = fm.nouveau(dossier / "modele" / "poutre.shm", cao)
    fm.recaler(modele, g)                                # identité de la pièce

    encastree, libre = face_plane(g, 0, 0.0), face_plane(g, 0, LONGUEUR)
    modele.ajouter_selection("Encastrement", [retenir_face(g, encastree)])
    modele.ajouter_selection("Extremite", [retenir_face(g, libre)])
    modele.ajouter_selection("Point de mesure", [], points=[
        retenir_sommet(g, (LONGUEUR, 0.0, HAUTEUR))])

    # Balayage de la section : hexaèdres réguliers, 80 couches dans la longueur.
    depart = {"face": encastree, "genre": g.faces[encastree].genre,
              "point": [float(v) for v in g.point_de_face(encastree)]}
    modele.maillage = mc.ReglagesMaillage(
        par_piece={piece: dict(taille=TAILLE, taille_min=TAILLE / 20, ordre=1, finesse=12)},
        balayages=[mc.balayage("extrusion", [depart], "Longueur",
                               couches=round(LONGUEUR / TAILLE))]).en_dict()

    definitions = dc.Definitions(
        materiaux=[dc.materiau("Acier", "S235", "elastique", [piece])],
        conditions=[dc.condition(dc.BCS, "Encastrement", selection="Encastrement",
                                 ddl=[True] * 3 + [False] * 3)])
    modele.definitions = definitions.en_dict()

    modele.calcul = ca.Calcul(
        fin=f"{FIN:g}", intervalles=40, historique="2e-5", bilan_pieces=True,
        sorties=["VECT/DISP", "VECT/VEL", "VECT/FREAC", "BRICK/TENS/STRESS", "ELEM/VONM"],
        charges=[dict(nom="Force en bout", genre=DISTRIBUEE, axe="Z", selection="Extremite",
                      courbe=f"0 0\n{MONTEE:g} {-FORCE:g}\n{FIN:g} {-FORCE:g}", repartition="aire")],
        suivis=[dict(genre="D", selection="Point de mesure")])
    fm.recaler(modele, g)                                # signatures des faces et du sommet
    fm.ecrire(modele)
    return modele.chemin


ETUDES = {POUTRE: creer_poutre}


def main(arguments=None) -> int:
    """Crée les études demandées (DM4)."""
    analyseur = argparse.ArgumentParser(description="Fabrique les études de démonstration.")
    analyseur.add_argument("--sortie", type=Path, default=RACINE / "exemples")
    analyseur.add_argument("--remplacer", action="store_true", help="remplacer une étude déjà présente")
    options = analyseur.parse_args(arguments)
    for nom, creer in ETUDES.items():
        dossier = options.sortie / PROJET / nom
        existant = list(dossier.glob("modele/*.shm"))
        if existant and not options.remplacer:
            print(f"{nom} : déjà présente, inchangée (--remplacer pour la refaire).")
            continue
        for ancien in existant:
            ancien.unlink()
        print(f"{nom} : {creer(dossier)}")
    if options.sortie.resolve() == RACINE / "exemples":
        rm.exporter(materiaux_demonstration(), RACINE / "bibliotheques" / "materiaux_demonstration.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
