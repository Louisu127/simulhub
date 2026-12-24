# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — creer_etudes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-24 : plaque plastique seule) ; 1.2 (2026-12-24 : loi des matériaux livrés) ; 1.1 (2026-12-24 : bille sur plaque, option --etude) ; 1.0 (2026-12-24 : lot M10, poutre en flexion)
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
DM5 Les valeurs théoriques sont calculées ici (`theorie_<étude>`) ; la
    documentation et les tests s'y rapportent.
DM6 (1.1) Un matériau ou un type de contact cité par une étude est livré dans
    bibliotheques/ : materiaux_demonstration.json, contacts_courants.json.
    L'installeur en fait les bibliothèques de départ (IS5 de SimulHub.iss) :
    une étude livrée s'ouvre et se génère sans rien importer ni activer.

LANCEMENT (depuis la racine du dépôt)
---------
    python outils/demonstrations/creer_etudes.py [--sortie exemples]
        [--etude "Bille sur plaque"] [--remplacer]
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

__version__ = "1.3"

PROJET = "Demonstrations"        # sans accent : le chemin est donné au solveur
POUTRE = "Poutre en flexion"
BILLE = "Bille sur plaque"

# Poutre console : axe X, largeur Y, hauteur Z. Unités Mg, mm, s, N, MPa.
LONGUEUR, LARGEUR, HAUTEUR = 200.0, 20.0, 10.0
YOUNG, POISSON, MASSE_VOLUMIQUE = 210000.0, 0.3, 7.85e-9
FORCE = 200.0                    # résultante sur la face libre, suivant -Z
TAILLE = 2.5                     # environ 4 éléments dans la hauteur
MONTEE, FIN = 0.0096, 0.020      # montée = 2 périodes propres (voir theorie_poutre)

# Bille sur plaque : quart de modèle, axe d'impact Z, dessus de plaque en z = 0.
RAYON, VITESSE = 10.0, 5000.0    # mm, mm/s (chute d'environ 1,3 m)
RAYON_PLAQUE, EPAISSEUR = 20.0, 10.0
JEU = 0.05                       # la bille parcourt ce jeu en 10 µs avant le choc
RAYON_ZONE = 3.0                 # face découpée autour du contact, pour y raffiner
TAILLE_BILLE, TAILLE_ZONE = 1.5, 0.15
FIN_BILLE = 8e-5                 # approche 10 µs, choc 50 µs, puis vol libre
RECETTE = "Contact entre deux corps"      # bibliotheques/contacts_courants.json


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


def theorie_bille() -> dict[str, float]:
    """Choc élastique de Hertz, bille et massif plan de même matériau (DM5).

    Valeurs pour la bille ENTIÈRE, sauf `force_quart` : le modèle est un quart,
    les efforts et énergies lus dans le calcul sont donc quatre fois plus petits.
    La plaque livrée est plastique : la force de Hertz est un repère que le
    calcul doit rester en dessous, pas la valeur attendue.
    """
    masse = MASSE_VOLUMIQUE * 4 / 3 * math.pi * RAYON**3
    module = YOUNG / (2 * (1 - POISSON**2))                        # E* de deux corps identiques
    ecrasement = (15 * masse * VITESSE**2 / (16 * module * math.sqrt(RAYON)))**0.4
    force = 4 / 3 * module * math.sqrt(RAYON) * ecrasement**1.5
    rayon = math.sqrt(RAYON * ecrasement)
    return {
        "masse": masse,                                            # Mg
        "ecrasement": ecrasement,                                  # mm, rapprochement des centres
        "force": force,                                            # N
        "force_quart": force / 4,                                  # N, celle du calcul
        "rayon_contact": rayon,                                    # mm
        "pression": 1.5 * force / (math.pi * rayon**2),            # MPa, au centre
        "duree": 2.943 * ecrasement / VITESSE,                     # s
        "energie_quart": masse * VITESSE**2 / 8,                   # N.mm = mJ
    }


def materiaux_demonstration() -> list[rm.Materiau]:
    """Matériaux cités par les études, à importer s'ils manquent sur le poste.

    Chacun porte sa loi (profil). Sans elle, la fiche importée affiche « Sans
    préférence » et une étude qui choisit ce matériau prend la première loi
    complète du type, LAW1 : l'écrouissage serait ignoré sans message."""
    acier = {"masse_volumique": rm.Valeur(7850.0, "kg/m3"), "module_young": rm.Valeur(210.0, "GPa"),
             "coefficient_poisson": rm.Valeur(0.3, "-")}
    return [rm.Materiau(
        "S235", "elasto_plastique", description="Acier de construction non allié (EN 10025-2)",
        source="Valeurs usuelles de manuel (élasticité à température ambiante).",
        valeurs=dict(acier), profil={"loi": "elastique"}), rm.Materiau(
        "S235 plastique (demonstration)", "elasto_plastique",
        description="S235 avec un écrouissage de Johnson-Cook, pour la démonstration",
        source="Limite nominale 235 MPa ; b et n sont des ordres de grandeur choisis pour la "
               "démonstration, pas un essai. À ne pas utiliser pour une étude.",
        valeurs={**acier, "jc_a": rm.Valeur(235.0, "MPa"), "jc_b": rm.Valeur(400.0, "MPa"),
                 "jc_n": rm.Valeur(0.36, "-")}, profil={"loi": "johnson_cook"})]


def dessiner(chemin: Path, tracer, noms: list[str]) -> Path:
    """STEP du dessin fait par `tracer(gmsh.model.occ)`, solides nommés dans l'ordre.
    Date d'en-tête figée, sinon chaque fabrication changerait l'empreinte de la CAO (MF4)."""
    import gmsh
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        tracer(gmsh.model.occ)
        gmsh.model.occ.synchronize()
        gmsh.write(str(chemin))
    finally:
        gmsh.finalize()
    texte = chemin.read_text(encoding="ascii")
    texte = re.sub(r"'\d{4}-\d\d-\d\dT[\d:]+'", "'2026-12-24T00:00:00'", texte)
    # Open CASCADE nomme chaque produit d'après son traducteur : noms lisibles à
    # la place. Avec plusieurs solides, le premier produit est l'assemblage.
    produits = list(dict.fromkeys(re.findall(r"'Open CASCADE STEP translator [^']*'", texte)))
    titres = noms if len(noms) == 1 else ["Assemblage", *noms]
    if len(produits) != len(titres):
        raise ValueError(f"produits STEP inattendus : {produits}")
    for ancien, nom in zip(produits, titres):
        texte = texte.replace(ancien, f"'{nom}'")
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
    cao = dessiner(dossier / "geometrie" / "poutre.step",
                   lambda occ: occ.addBox(0, 0, 0, LONGUEUR, LARGEUR, HAUTEUR), ["Poutre"])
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


def tracer_bille(occ) -> None:
    """Quart de bille et quart de plaque ronde, par révolution de deux profils.

    La face de contact est coupée au rayon RAYON_ZONE sur chaque pièce : un
    raffinement porte sur une face entière, et ces deux faces seules sont fines.
    """
    def point(x, z):
        return occ.addPoint(x, 0, z)

    def contour(lignes):
        return occ.addPlaneSurface([occ.addCurveLoop(lignes)])

    centre_z = JEU + RAYON
    centre = point(0, centre_z)
    bas, haut, flanc = point(0, JEU), point(0, centre_z + RAYON), point(RAYON, centre_z)
    bord = point(RAYON_ZONE, centre_z - math.sqrt(RAYON**2 - RAYON_ZONE**2))
    profils = [contour([occ.addCircleArc(bas, centre, bord), occ.addCircleArc(bord, centre, flanc),
                        occ.addCircleArc(flanc, centre, haut), occ.addLine(haut, bas)])]
    coins = [point(0, 0), point(RAYON_ZONE, 0), point(RAYON_PLAQUE, 0),
             point(RAYON_PLAQUE, -EPAISSEUR), point(0, -EPAISSEUR)]
    profils.append(contour([occ.addLine(a, b) for a, b in zip(coins, coins[1:] + coins[:1])]))
    for profil in profils:
        occ.revolve([(2, profil)], 0, 0, 0, 0, 0, 1, math.pi / 2)
    occ.synchronize()
    occ.remove([(0, centre)])


def faces_dans(g, piece: int, condition) -> list[int]:
    """Faces de `piece` dont tous les points (n, 3) vérifient `condition`."""
    return [tag for tag in g.pieces[piece].faces if np.all(condition(
        g.points[g.triangles[g.faces_triangles == tag]].reshape(-1, 3)))]


def creer_bille(dossier: Path) -> Path:
    """Impact d'une bille ; quart de modèle, contact TYPE25 ; rend le chemin du .shm."""
    (dossier / "geometrie").mkdir(parents=True, exist_ok=True)
    cao = dessiner(dossier / "geometrie" / "bille_plaque.step", tracer_bille, ["Bille", "Plaque"])
    g = hl.lire_geometrie(cao, utiliser_cache=False)
    par_nom = {p.nom: tag for tag, p in g.pieces.items()}
    bille, plaque = par_nom["Bille"], par_nom["Plaque"]
    modele = fm.nouveau(dossier / "modele" / "bille_plaque.shm", cao)
    fm.recaler(modele, g)                                # identités des deux pièces

    def zone(p):                                         # près du point d'impact, en surface
        return (np.hypot(p[:, 0], p[:, 1]) < RAYON_ZONE + 1e-3) & (np.abs(p[:, 2]) < 0.6)

    choix = {
        "Zone contact bille": faces_dans(g, bille, zone),
        "Zone contact plaque": faces_dans(g, plaque, zone),
        "Symetrie X": [f for p in (bille, plaque) for f in faces_dans(g, p, lambda q: np.abs(q[:, 0]) < 1e-6)],
        "Symetrie Y": [f for p in (bille, plaque) for f in faces_dans(g, p, lambda q: np.abs(q[:, 1]) < 1e-6)],
        "Dessous plaque": faces_dans(g, plaque, lambda q: np.abs(q[:, 2] + EPAISSEUR) < 1e-6)}
    for nom, faces in choix.items():
        if len(faces) != (2 if nom.startswith("Symetrie") else 1):
            raise ValueError(f"faces inattendues : {nom} {faces}")
        modele.ajouter_selection(nom, [retenir_face(g, f) for f in faces])
    modele.ajouter_selection("Haut de bille", [], points=[retenir_sommet(g, (0, 0, JEU + 2 * RAYON))])

    modele.maillage = mc.ReglagesMaillage(
        par_piece={p: dict(taille=TAILLE_BILLE, taille_min=0.1, ordre=1, finesse=24) for p in (bille, plaque)},
        raffinements=[dict(selection=n, taille=TAILLE_ZONE, actif=True)
                      for n in ("Zone contact bille", "Zone contact plaque")]).en_dict()

    def blocage(nom, *axes):
        return dc.condition(dc.BCS, nom, selection=nom, ddl=[a in axes for a in "XYZ"] + [False] * 3)

    modele.definitions = dc.Definitions(
        materiaux=[dc.materiau("Bille elastique", "S235", "elastique", [bille]),
                   dc.materiau("Plaque plastique", "S235 plastique (demonstration)", "johnson_cook", [plaque])],
        conditions=[blocage("Symetrie X", "X"), blocage("Symetrie Y", "Y"), blocage("Dessous plaque", *"XYZ"),
                    dc.condition(dc.INIVEL, "Vitesse de la bille", pieces=[bille],
                                 vitesse=("0", "0", f"{-VITESSE:g}"))],
        contacts=[dc.contact("Bille contre plaque", RECETTE, {"corps_a": [bille], "corps_b": [plaque]})]).en_dict()

    modele.calcul = ca.Calcul(
        fin=f"{FIN_BILLE:g}", intervalles=40, historique="2e-7", bilan_pieces=True,
        sorties=["VECT/DISP", "VECT/VEL", "VECT/CONT", "VECT/PCONT", "ELEM/VONM", "ELEM/EPSP"],
        suivis=[dict(genre="V", selection="Haut de bille"),
                dict(famille="INTER", genre="DEF", selection="Bille contre plaque")])
    fm.recaler(modele, g)                                # signatures des faces et du sommet
    fm.ecrire(modele)
    return modele.chemin


ETUDES = {POUTRE: creer_poutre, BILLE: creer_bille}


def main(arguments=None) -> int:
    """Crée les études demandées (DM4)."""
    analyseur = argparse.ArgumentParser(description="Fabrique les études de démonstration.")
    analyseur.add_argument("--sortie", type=Path, default=RACINE / "exemples")
    analyseur.add_argument("--remplacer", action="store_true", help="remplacer une étude déjà présente")
    analyseur.add_argument("--etude", choices=list(ETUDES), action="append", help="toutes par défaut")
    options = analyseur.parse_args(arguments)
    for nom, creer in ETUDES.items():
        if options.etude and nom not in options.etude:
            continue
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
