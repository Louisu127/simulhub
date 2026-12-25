# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — creer_etudes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.12 (2026-12-25 : tube en éléments à intégration complète) ; 1.11 (2026-12-25 : tube écrasé de 75 mm) ; 1.10 (2026-12-25 : écrasement axial d'un tube) ; 1.9 (2026-12-25 : traction, striction raffinée, course plus longue, mass scaling) ; 1.8 (2026-12-25 : traction jusqu'à rupture, éprouvette et 42CrMo4 de Louis) ; 1.7 (2026-12-25 : levier sur pivot et butée) ; 1.6 (2026-12-25 : contact de démonstration, Istf 4 dans la bibliothèque) ; 1.5 (2026-12-25 : élastomère entre deux plateaux, Istf 4) ; 1.4 (2026-12-24 : compression d'un élastomère) ; 1.3 (2026-12-24 : plaque plastique seule) ; 1.2 (2026-12-24 : loi des matériaux livrés) ; 1.1 (2026-12-24 : bille sur plaque, option --etude) ; 1.0 (2026-12-24 : lot M10, poutre en flexion)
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
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:                     # lancé comme script
    sys.path.insert(0, str(RACINE))

import numpy as np

from mailleur import hub_articulations as ha, hub_calcul as ca, hub_definitions_cao as dc, hub_fichier_modele as fm
from mailleur import hub_identite_cao as ic, hub_lanceur as hl, hub_proprietes as hp, hub_maillage_cao as mc
from mailleur.hub_force_distribuee import DISTRIBUEE
from radcoeur import rad_materiaux as rm

__version__ = "1.12"

PROJET = "Demonstrations"        # sans accent : le chemin est donné au solveur
POUTRE = "Poutre en flexion"
BILLE = "Bille sur plaque"
ELASTOMERE = "Compression elastomere"
LEVIER = "Levier sur pivot"
TRACTION = "Traction jusqu a rupture"
TUBE = "Ecrasement de tube"

# Poutre console : axe X, largeur Y, hauteur Z. Unités Mg, mm, s, N, MPa.
LONGUEUR, LARGEUR, HAUTEUR = 200.0, 20.0, 10.0
YOUNG, POISSON, MASSE_VOLUMIQUE = 210000.0, 0.3, 7.85e-9
JC_A, JC_B, JC_N = 235.0, 400.0, 0.36      # S235 plastique (demonstration)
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
RECETTE_SOUPLE = "Contact entre deux corps (demonstration)"      # même fichier, Istf = 4 par défaut

# Compression d'un cylindre d'élastomère entre deux plateaux glissants, quart de modèle.
RAYON_CYLINDRE, HAUTEUR_CYLINDRE = 14.5, 12.5      # éprouvette de compression courante
RAYON_PLATEAU, EPAISSEUR_PLATEAU = 20.0, 4.0       # déborde du cylindre gonflé (16,8 mm)
C10, C01, POISSON_ELASTOMERE = 0.5, 0.2, 0.495     # MPa ; valeurs illustratives
MASSE_VOLUMIQUE_ELASTOMERE = 1.1e-9
ECRASEMENT = 0.25                                  # fraction de la hauteur
JEU_PLATEAU = 0.01                                 # de chaque côté, rattrapé au début de la course
TAILLE_CYLINDRE, TAILLE_PLATEAU = 1.25, 4.0
MONTEE_PLATEAU, FIN_ELASTOMERE = 0.020, 0.022      # s, voir theorie_elastomere
MATERIAU_ELASTOMERE = "Elastomere (demonstration)"

# Levier : pivot en x = 0 (axe Y), butée dessous à BRAS_BUTEE, force au bout à BRAS_FORCE.
BRAS_BUTEE, BRAS_FORCE = 60.0, 180.0
LARGEUR_LEVIER, HAUTEUR_LEVIER, TALON_LEVIER = 20.0, 16.0, 12.0
RAYON_ALESAGE = 4.0
EPAISSEUR_PALIER, HAUT_PALIER, JEU_PALIER = 8.0, 12.0, 1.0      # un palier de chaque côté, sans contact avec le levier
DEMI_LARGEUR_PALIER, SOL = 20.0, -25.0             # pieds des paliers et de la butée en z = SOL
RAYON_BUTEE, JEU_BUTEE = 15.0, 0.001               # dessus arrondi : la ligne de contact reste à BRAS_BUTEE
FORCE_LEVIER = 500.0                               # résultante au bout du levier, suivant -Z
TAILLE_LEVIER = 2.5
MONTEE_LEVIER, FIN_LEVIER = 0.005, 0.008

# Traction : quart d'éprouvette ronde dessinée par Louis, axe Z, amorce de striction en z = 0.
CAO_TRACTION = Path("geometrie") / "eprouvette.step"
DEMI_HAUTEUR_EPROUVETTE = 50.0
RAYON_AMORCE = 4.92                                # fond de l'amorce ; partie utile : 5 mm
CAO_ORIGINALE = Path(__file__).with_name("eprouvette_louis.step")   # pièce d'un seul tenant, fournie par Louis
DEMI_ZONE_FINE = 7.5                               # tronçon central : environ un diamètre et demi de long
TRONCONS = ("Corps bas", "Zone de striction", "Corps haut")
# Maille des têtes (deux fois moins dans la partie utile) et couches le long de l'axe au centre.
TAILLE_EPROUVETTE, TAILLE_STRICTION = 0.9, 0.3
PAS_TRACTION = "6e-8"                              # s ; pas cible du mass scaling (essai quasi statique)
FICHE_TRACTION = Path(__file__).with_name("42CrMo4.json")          # export de la bibliothèque de Louis
MATERIAU_TRACTION = "42CrMo4 - trempé et revenu 260 °C (estimation)"
# Rupture attendue vers 5,3 mm, vers 7,6 mm si le métal tolérait 50 % de déformation de plus :
# la course atteinte à la fin du calcul (10,9 mm) garde une marge au-delà.
ALLONGEMENT, MONTEE_TRACTION = 12.0, 0.004
FIN_TRACTION = 0.0032

# Écrasement axial d'un tube, quart de modèle, axe Z, base encastrée en z = 0. Tube assez
# épais (D/t = 20) et court : il se plisse en accordéon, et des solides suffisent.
RAYON_TUBE, EPAISSEUR_TUBE, HAUTEUR_TUBE = 20.0, 2.0, 100.0      # rayon moyen
RAYON_PRESSE, EPAISSEUR_PRESSE, JEU_PRESSE = 35.0, 5.0, 0.01     # plateaux ; les plis vont à 29 mm
TAILLE_TUBE, COUCHES_TUBE, TAILLE_PRESSE = 0.8, 125, 4.0         # 3 à 4 mailles dans l'épaisseur
COURSE_TUBE, FIN_TUBE = 75.0, 0.005                              # mm, s ; quatre plis, tassement complet vers 80 mm
PAS_TUBE = "6e-8"                                                # s ; pas cible du mass scaling
MATERIAU_TUBE = "S235 plastique (demonstration)"
RECETTE_AUTO = "Auto-contact d'un corps"                         # bibliotheques/contacts_courants.json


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


def force_elastomere(allongement: float, poisson: float | None = None) -> float:
    """Force de compression (N, positive) du cylindre ENTIER, faces sans frottement.

    La déformation est uniforme : section et contrainte ne dépendent pas du
    rayon, la solution est exacte. `allongement` = hauteur / hauteur initiale.
    Sans `poisson`, matériau incompressible (formule classique de Mooney-Rivlin).
    Avec, énergie de LAW42 : partie isochore de Mooney-Rivlin plus K (J-1)²/2 ;
    l'allongement transversal est cherché pour que la paroi latérale soit libre.
    """
    section = math.pi * RAYON_CYLINDRE**2
    if poisson is None:
        return -2 * section * (allongement - allongement**-2) * (C10 + C01 / allongement)
    mu = 2 * (C10 + C01)
    module = 2 * mu * (1 + poisson) / (3 * (1 - 2 * poisson))

    def contraintes(b):                                  # Cauchy axiale et transversale
        j = allongement * b * b
        a2, b2 = (allongement * j**(-1 / 3))**2, (b * j**(-1 / 3))**2
        deviateur = [2 * C10 * x - 2 * C01 / x for x in (a2, b2)]
        moyenne = (deviateur[0] + 2 * deviateur[1]) / 3
        return [(d - moyenne) / j + module * (j - 1) for d in deviateur]

    bas, haut = 0.5 * allongement**-0.5, 1.5 * allongement**-0.5
    for _ in range(80):                                  # la contrainte latérale croît avec b
        milieu = (bas + haut) / 2
        bas, haut = (milieu, haut) if contraintes(milieu)[1] < 0 else (bas, milieu)
    return -contraintes(bas)[0] * bas**2 * section


def theorie_elastomere() -> dict[str, float]:
    """Compression homogène du cylindre (DM5). `_quart` : valeur lue dans le calcul.

    La course dure de nombreux allers-retours d'onde dans la hauteur (`periode`) :
    l'inertie reste faible et la solution statique s'applique.
    """
    allongement = 1 - ECRASEMENT
    young = 6 * (C10 + C01)
    celerite = math.sqrt(young / MASSE_VOLUMIQUE_ELASTOMERE)
    return {
        "course": ECRASEMENT * HAUTEUR_CYLINDRE,                   # mm
        "force": force_elastomere(allongement),                    # N, incompressible
        "force_quart": force_elastomere(allongement) / 4,          # N
        "force_quart_compressible": force_elastomere(allongement, POISSON_ELASTOMERE) / 4,
        "rayon": RAYON_CYLINDRE / math.sqrt(allongement),          # mm, cylindre comprimé
        "contrainte": force_elastomere(allongement) * allongement  # MPa, vraie, = von Mises
        / (math.pi * RAYON_CYLINDRE**2),
        "periode": 2 * HAUTEUR_CYLINDRE / celerite,                # s
    }


def theorie_levier() -> dict[str, float]:
    """Équilibre du levier (exact) et flexion d'une poutre sur deux appuis (DM5).

    Un pivot parfait ne transmet aucun moment autour de son axe : l'équilibre
    donne alors les deux réactions, quelles que soient la maille et les raideurs.
    `butee_bloquee` est la force qu'on lirait si la rotation était bloquée
    (poutre encastrée au pivot) : l'écart révèle un pivot mal écrit.
    La flèche néglige le cisaillement et la souplesse des appuis : le calcul
    doit donner un peu plus.
    """
    a, porte = BRAS_BUTEE, BRAS_FORCE - BRAS_BUTEE
    inertie = LARGEUR_LEVIER * HAUTEUR_LEVIER**3 / 12
    return {
        "butee": FORCE_LEVIER * BRAS_FORCE / a,                                # N, contact, vers le haut
        "pivot": FORCE_LEVIER * porte / a,                                     # N, le levier tire les paliers vers le haut
        "butee_bloquee": FORCE_LEVIER * (1 + 1.5 * porte / a),                 # N, rotation bloquée par erreur
        "contrainte": FORCE_LEVIER * porte * HAUTEUR_LEVIER / 2 / inertie,     # MPa, peau, au droit de la butée
        "fleche": FORCE_LEVIER * porte**2 * BRAS_FORCE / (3 * YOUNG * inertie),       # mm, au bout
        "rotation": math.degrees(FORCE_LEVIER * porte * a / (6 * YOUNG * inertie)),   # degrés, au pivot
    }


def fiche_traction() -> rm.Materiau:
    """Le 42CrMo4 de Louis, tel qu'exporté de sa bibliothèque (loi LAW36, rupture BIQUAD)."""
    materiaux, avertissement = rm.charger_bibliotheque(rm.charger_schema(), FICHE_TRACTION)
    if avertissement:
        raise ValueError(avertissement)
    return next(m for m in materiaux if m.nom == MATERIAU_TRACTION)


def theorie_traction() -> dict[str, float]:
    """Force maximale de l'éprouvette, critère de Considère (DM5).

    Tant que la section est uniforme, F = S0 s(e) exp(-e) (volume plastique constant,
    élasticité négligée). F culmine quand ds/de = s : la striction commence là. La
    section la plus faible est le fond de l'amorce. L'amorce gêne un peu la
    contraction : le calcul doit donner une force légèrement plus grande. Après la
    striction, la force et la rupture dépendent du maillage : pas de valeur exacte.
    """
    courbe = np.array(fiche_traction().faisceaux["l36_courbes"][0].points)
    e = np.linspace(0, courbe[-1, 0], 1_000_001)
    s = np.interp(e, courbe[:, 0], courbe[:, 1])
    nominale = s * np.exp(-e)
    i = int(nominale.argmax())
    force = nominale[i] * math.pi * RAYON_AMORCE**2
    return {
        "deformation": e[i],                                       # vraie, au début de la striction
        "contrainte_vraie": s[i],                                  # MPa
        "resistance": nominale[i],                                 # MPa, contrainte conventionnelle (Rm)
        "force": force, "force_quart": force / 4,                  # N
        "limite_quart": courbe[0, 1] * math.pi * RAYON_AMORCE**2 / 4,        # N, début de plasticité
    }


def theorie_tube() -> dict[str, float]:
    """Effort moyen d'écrasement en accordéon, deux formules publiées (DM5).

    Alexander : P = 6 s0 t (D t)^0.5. Abramowicz et Jones, avec M0 = s0 t^2 / (2 3^0.5) :
    P = M0 (20.79 (D/t)^0.5 + 11.90) / k, k = 0.86 - 0.568 (t/D)^0.5, part de la hauteur
    d'un pli réellement écrasée. Elles supposent un métal sans écrouissage, de contrainte
    s0. On prend ici la contrainte moyenne de la loi jusqu'à la déformation moyenne e du
    métal plissé, qui vient du bilan d'énergie : P k = s0 e A, A étant la section du tube.
    P / s0 ne dépend que de la géométrie : e est donc connue directement.
    """
    d, t = 2 * RAYON_TUBE, EPAISSEUR_TUBE
    aire = math.pi * d * t
    k = .86 - .568 * math.sqrt(t / d)
    valeurs = {}
    for nom, par_s0, part in (("alexander", 6 * t * math.sqrt(d * t), 1.0),
                              ("abramowicz", t * t / (2 * math.sqrt(3)) * (20.79 * math.sqrt(d / t) + 11.9) / k, k)):
        e = par_s0 * part / aire
        s0 = JC_A + JC_B * e**JC_N / (1 + JC_N)
        valeurs |= {f"deformation_{nom}": e, f"contrainte_{nom}": s0, f"force_{nom}": par_s0 * s0,
                    f"energie_quart_{nom}": par_s0 * s0 * COURSE_TUBE / 4}         # N, mJ
    return valeurs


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
        valeurs={**acier, "jc_a": rm.Valeur(JC_A, "MPa"), "jc_b": rm.Valeur(JC_B, "MPa"),
                 "jc_n": rm.Valeur(JC_N, "-")}, profil={"loi": "johnson_cook"}), rm.Materiau(
        MATERIAU_ELASTOMERE, "elastomere",
        description="Caoutchouc plein de Mooney-Rivlin, module initial 4,2 MPa, pour la démonstration",
        source="C10 et C01 sont des ordres de grandeur choisis pour la démonstration, pas un "
               "essai. À ne pas utiliser pour une étude.",
        valeurs={"masse_volumique": rm.Valeur(1100.0, "kg/m3"),
                 "coefficient_poisson": rm.Valeur(POISSON_ELASTOMERE, "-"),
                 "mr_c10": rm.Valeur(C10, "MPa"), "mr_c01": rm.Valeur(C01, "MPa")},
        profil={"loi": "mooney_rivlin"}), fiche_traction()]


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


def tracer_elastomere(occ) -> None:
    """Quart de cylindre, base en z = 0, entre deux quarts de plateau."""
    occ.addCylinder(0, 0, 0, 0, 0, HAUTEUR_CYLINDRE, RAYON_CYLINDRE, angle=math.pi / 2)
    for z in (-JEU_PLATEAU - EPAISSEUR_PLATEAU, HAUTEUR_CYLINDRE + JEU_PLATEAU):
        occ.addCylinder(0, 0, z, 0, 0, EPAISSEUR_PLATEAU, RAYON_PLATEAU, angle=math.pi / 2)


def course_plateau(points: int = 20) -> str:
    """Courbe temps / déplacement Z du plateau : départ et arrivée à vitesse nulle.

    Une rampe droite lancerait une onde à chaque extrémité et ferait osciller la force."""
    course = 2 * JEU_PLATEAU + ECRASEMENT * HAUTEUR_CYLINDRE
    lignes = [f"{MONTEE_PLATEAU * i / points:.6g} {-course * (1 - math.cos(math.pi * i / points)) / 2:.6g}"
              for i in range(points + 1)]
    return "\n".join([*lignes, f"{FIN_ELASTOMERE:g} {-course:.6g}"])


def creer_elastomere(dossier: Path) -> Path:
    """Cylindre comprimé sans frottement ; quart de modèle ; rend le chemin du .shm.

    Deux plateaux d'acier, le bas fixe, le haut mobile : la hauteur entière est
    représentée. L'effort total se lit sur la courbe d'un contact ; les deux
    contacts doivent donner la même force, sinon l'inertie n'est pas négligeable.

    Istf = 4 (la plus petite des deux raideurs) est INDISPENSABLE ; il vient du
    contact de la bibliothèque (RECETTE_SOUPLE). Par défaut,
    TYPE25 prend la seule raideur du côté principal : celle de l'acier, appliquée
    à des nœuds de caoutchouc très légers. Le pas critique de ce ressort (de
    l'ordre de 1e-7 s) passe sous le pas des éléments, et l'énergie diverge.
    """
    (dossier / "geometrie").mkdir(parents=True, exist_ok=True)
    cao = dessiner(dossier / "geometrie" / "cylindre.step", tracer_elastomere, ["Cylindre", "Plateau bas", "Plateau haut"])
    g = hl.lire_geometrie(cao, utiliser_cache=False)
    par_nom = {p.nom: tag for tag, p in g.pieces.items()}
    pieces = cylindre, bas, haut = [par_nom[n] for n in ("Cylindre", "Plateau bas", "Plateau haut")]
    modele = fm.nouveau(dossier / "modele" / "cylindre.shm", cao)
    fm.recaler(modele, g)                                # identités des deux pièces
    sommet = HAUTEUR_CYLINDRE + JEU_PLATEAU + EPAISSEUR_PLATEAU

    def plan(piece, axe, cote):
        return faces_dans(g, piece, lambda q: np.abs(q[:, axe] - cote) < 1e-6)

    choix = {"Appui plateau bas": plan(bas, 2, -JEU_PLATEAU - EPAISSEUR_PLATEAU),
             "Dessus plateau haut": plan(haut, 2, sommet),
             "Symetrie X": [f for p in pieces for f in plan(p, 0, 0.0)],
             "Symetrie Y": [f for p in pieces for f in plan(p, 1, 0.0)]}
    for nom, faces in choix.items():
        if len(faces) != (3 if nom.startswith("Symetrie") else 1):
            raise ValueError(f"faces inattendues : {nom} {faces}")
        modele.ajouter_selection(nom, [retenir_face(g, f) for f in faces])
    modele.ajouter_selection("Course du plateau", [], points=[retenir_sommet(g, (0, 0, sommet))])
    modele.ajouter_selection("Bord du cylindre", [], points=[retenir_sommet(g, (RAYON_CYLINDRE, 0, 0))])

    def depart(face):
        # Signature posée ici : le jeu est plus petit que la tolérance du repérage
        # par point, qui hésiterait entre la face du cylindre et celle du plateau.
        return [{"face": face, "genre": g.faces[face].genre, "signature": ic.signature_face(g, face),
                 "point": [float(v) for v in g.point_de_face(face)]}]

    modele.maillage = mc.ReglagesMaillage(
        par_piece={cylindre: dict(taille=TAILLE_CYLINDRE, taille_min=TAILLE_CYLINDRE / 2, ordre=1, finesse=12),
                   **{p: dict(taille=TAILLE_PLATEAU, taille_min=TAILLE_PLATEAU / 2, ordre=1, finesse=12)
                      for p in (bas, haut)}},
        balayages=[mc.balayage("extrusion", depart(plan(cylindre, 2, 0.0)[0]), "Hauteur cylindre",
                               couches=round(HAUTEUR_CYLINDRE / TAILLE_CYLINDRE)),
                   *(mc.balayage("extrusion", depart(choix[face][0]), nom, couches=1)
                     for face, nom in (("Appui plateau bas", "Epaisseur plateau bas"),
                                       ("Dessus plateau haut", "Epaisseur plateau haut")))]).en_dict()

    def blocage(nom, axe):
        return dc.condition(dc.BCS, nom, selection=nom, ddl=[a == axe for a in "XYZ"] + [False] * 3)

    modele.definitions = dc.Definitions(
        materiaux=[dc.materiau("Elastomere", MATERIAU_ELASTOMERE, "mooney_rivlin", [cylindre]),
                   dc.materiau("Plateaux acier", "S235", "elastique", [bas, haut])],
        conditions=[blocage("Symetrie X", "X"), blocage("Symetrie Y", "Y"), blocage("Appui plateau bas", "Z")],
        contacts=[dc.contact(nom, RECETTE_SOUPLE, {"corps_a": [cylindre], "corps_b": [p]})
                  for nom, p in (("Contact plateau haut", haut), ("Contact plateau bas", bas))]).en_dict()

    modele.calcul = ca.Calcul(
        fin=f"{FIN_ELASTOMERE:g}", intervalles=40, historique="4e-5", bilan_pieces=True,
        sorties=["VECT/DISP", "VECT/VEL", "VECT/CONT", "VECT/PCONT", "BRICK/TENS/STRESS", "ELEM/VONM"],
        charges=[dict(nom="Descente du plateau", genre="IMPDISP", axe="Z", selection="Dessus plateau haut",
                      courbe=course_plateau())],
        suivis=[dict(famille="INTER", genre="DEF", selection="Contact plateau haut"),
                dict(famille="INTER", genre="DEF", selection="Contact plateau bas"),
                dict(genre="D", selection="Course du plateau"), dict(genre="D", selection="Bord du cylindre")])
    fm.recaler(modele, g)                                # signatures des faces et des sommets
    fm.ecrire(modele)
    return modele.chemin


def tracer_levier(occ) -> None:
    """Levier, deux paliers et butée ; tout est prismatique suivant Y, donc balayable."""
    def perce(x, y, z, dx, dy, dz):
        plaque = occ.addBox(x, y, z, dx, dy, dz)
        occ.cut([(3, plaque)], [(3, occ.addCylinder(0, y, 0, 0, dy, 0, RAYON_ALESAGE))])

    demi = LARGEUR_LEVIER / 2
    perce(-TALON_LEVIER, -demi, -HAUTEUR_LEVIER / 2, TALON_LEVIER + BRAS_FORCE, LARGEUR_LEVIER, HAUTEUR_LEVIER)
    for y in (-demi - JEU_PALIER - EPAISSEUR_PALIER, demi + JEU_PALIER):
        perce(-DEMI_LARGEUR_PALIER, y, SOL, 2 * DEMI_LARGEUR_PALIER, EPAISSEUR_PALIER, HAUT_PALIER - SOL)
    # Arc coupé au sommet : une rangée de nœuds y est posée, le jeu maillé est le jeu dessiné.
    haut = -HAUTEUR_LEVIER / 2 - JEU_BUTEE
    centre = occ.addPoint(BRAS_BUTEE, -demi, haut - RAYON_BUTEE)
    droite, sommet, gauche = (occ.addPoint(BRAS_BUTEE + x, -demi, z) for x, z in (
        (RAYON_BUTEE, haut - RAYON_BUTEE), (0, haut), (-RAYON_BUTEE, haut - RAYON_BUTEE)))
    pied_gauche, pied_droit = (occ.addPoint(BRAS_BUTEE + x, -demi, SOL) for x in (-RAYON_BUTEE, RAYON_BUTEE))
    profil = occ.addPlaneSurface([occ.addCurveLoop([
        occ.addCircleArc(droite, centre, sommet), occ.addCircleArc(sommet, centre, gauche),
        occ.addLine(gauche, pied_gauche), occ.addLine(pied_gauche, pied_droit), occ.addLine(pied_droit, droite)])])
    occ.extrude([(2, profil)], 0, LARGEUR_LEVIER, 0)
    occ.synchronize()
    occ.remove([(0, centre)])


def montee_douce(montee: float, fin: float, valeur: float, points: int = 20) -> str:
    """Courbe temps / valeur : montée en cosinus, tangente nulle aux deux bouts, puis palier."""
    lignes = [f"{montee * i / points:.6g} {valeur * (1 - math.cos(math.pi * i / points)) / 2:.6g}"
              for i in range(points + 1)]
    return "\n".join([*lignes, f"{fin:g} {valeur:g}"])


def creer_levier(dossier: Path) -> Path:
    """Levier articulé sur deux paliers, en appui sur une butée ; rend le chemin du .shm.

    Le pivot (/PROP/TYPE45) relie deux corps rigides : l'alésage du levier d'une
    part, ceux des deux paliers de l'autre. Leurs points maîtres sont confondus,
    sur l'axe et à mi-largeur, donc au centre des nœuds liés (ICOG = 3 les y laisse).
    Modèle entier : un plan de symétrie passerait par ces points maîtres.
    """
    (dossier / "geometrie").mkdir(parents=True, exist_ok=True)
    noms = ["Levier", "Palier avant", "Palier arriere", "Butee"]
    cao = dessiner(dossier / "geometrie" / "levier.step", tracer_levier, noms)
    g = hl.lire_geometrie(cao, utiliser_cache=False)
    par_nom = {p.nom: tag for tag, p in g.pieces.items()}
    pieces = levier, avant, arriere, butee = [par_nom[n] for n in noms]
    modele = fm.nouveau(dossier / "modele" / "levier.shm", cao)
    fm.recaler(modele, g)                                # identités des pièces

    def plan(piece, axe, cote):
        return faces_dans(g, piece, lambda q: np.abs(q[:, axe] - cote) < 1e-6)

    def alesage(piece):
        return faces_dans(g, piece, lambda q: np.hypot(q[:, 0], q[:, 2]) < RAYON_ALESAGE + 1e-3)

    choix = {"Alesage levier": alesage(levier), "Alesages paliers": alesage(avant) + alesage(arriere),
             "Pieds paliers": plan(avant, 2, SOL) + plan(arriere, 2, SOL), "Pied butee": plan(butee, 2, SOL),
             "Bout du levier": plan(levier, 0, BRAS_FORCE)}
    for nom, faces in choix.items():
        if len(faces) != (2 if nom.endswith("paliers") else 1):
            raise ValueError(f"faces inattendues : {nom} {faces}")
        modele.ajouter_selection(nom, [retenir_face(g, f) for f in faces])
    modele.ajouter_selection("Point de mesure", [], points=[
        retenir_sommet(g, (BRAS_FORCE, LARGEUR_LEVIER / 2, HAUTEUR_LEVIER / 2))])

    def largeur(piece, nom):                             # face avant de la pièce, balayée suivant Y
        cote = g.points[g.triangles[np.isin(g.faces_triangles, g.pieces[piece].faces)]][..., 1]
        base, = plan(piece, 1, cote.min())
        return mc.balayage("extrusion", [{
            "face": base, "genre": g.faces[base].genre, "signature": ic.signature_face(g, base),
            "point": [float(v) for v in g.point_de_face(base)]}], nom,
            couches=round((cote.max() - cote.min()) / TAILLE_LEVIER))

    modele.maillage = mc.ReglagesMaillage(
        par_piece={p: dict(taille=TAILLE_LEVIER, taille_min=TAILLE_LEVIER / 2, ordre=1, finesse=16) for p in pieces},
        balayages=[largeur(p, f"Largeur {nom.lower()}") for p, nom in zip(pieces, noms)]).en_dict()

    def encastrement(nom):
        return dc.condition(dc.BCS, nom, selection=nom, ddl=[True] * 3 + [False] * 3)

    modele.definitions = dc.Definitions(
        materiaux=[dc.materiau("Acier", "S235", "elastique", pieces)],
        references=[dc.reference("Pivot cote levier"), dc.reference("Pivot cote paliers")],
        rigides=[dc.rigide("Alesage levier rigide", dc.RBODY, "Pivot cote levier", ["Alesage levier"]),
                 dc.rigide("Alesages paliers rigides", dc.RBODY, "Pivot cote paliers", ["Alesages paliers"])],
        articulations=[ha.articulation("Pivot du levier", ha.PIVOT, "Pivot cote paliers", "Pivot cote levier", "Y")],
        conditions=[encastrement("Pieds paliers"), encastrement("Pied butee")],
        contacts=[dc.contact("Levier contre butee", RECETTE, {"corps_a": [levier], "corps_b": [butee]})]).en_dict()

    modele.calcul = ca.Calcul(
        fin=f"{FIN_LEVIER:g}", intervalles=30, historique="1e-5", bilan_pieces=True,
        sorties=["VECT/DISP", "VECT/VEL", "VECT/CONT", "VECT/PCONT", "VECT/FREAC", "BRICK/TENS/STRESS", "ELEM/VONM"],
        charges=[dict(nom="Force au bout", genre=DISTRIBUEE, axe="Z", selection="Bout du levier", repartition="aire",
                      courbe=montee_douce(MONTEE_LEVIER, FIN_LEVIER, -FORCE_LEVIER))],
        suivis=[dict(famille="INTER", genre="DEF", selection="Levier contre butee"),
                dict(genre="D", selection="Point de mesure"),
                dict(genre="DR", selection="Pivot cote levier"), dict(genre="DR", selection="Pivot cote paliers")])
    fm.recaler(modele, g)                                # signatures des faces et du sommet
    fm.ecrire(modele)
    return modele.chemin


def tracer_traction(occ) -> None:
    """L'éprouvette de Louis, coupée en trois tronçons par les plans z = ±DEMI_ZONE_FINE.

    La matière est la même. Un balayage Gmsh répartit ses couches également sur toute la
    pièce : seul un tronçon séparé permet des couches plus fines dans la striction.
    """
    piece, = occ.importShapes(str(CAO_ORIGINALE))
    grand, fin = 4 * DEMI_HAUTEUR_EPROUVETTE, DEMI_ZONE_FINE
    for bas, haut in ((-grand, -fin), (-fin, fin), (fin, grand)):
        outil = occ.addBox(-grand, -grand, bas, 2 * grand, 2 * grand, haut - bas)
        occ.intersect([piece], [(3, outil)], removeObject=False, removeTool=True)
    occ.remove([piece], recursive=True)


def creer_traction(dossier: Path) -> Path:
    """Éprouvette ronde tirée jusqu'à rupture ; quart de modèle ; rend le chemin du .shm.

    La forme n'est pas dessinée ici : c'est la CAO de Louis, seulement coupée en trois
    tronçons collés (nœuds communs, même matériau). Chaque face d'extrémité suit, en Z
    seulement, un point placé sur l'axe (/RBE2) : la force se lit alors sur UNE courbe
    (réaction du point fixe) au lieu d'une par nœud. Un /RBODY lierait aussi X et Y, que
    les plans de symétrie bloquent déjà sur ces nœuds.
    """
    cao = dossier / CAO_TRACTION
    cao.parent.mkdir(parents=True, exist_ok=True)
    dessiner(cao, tracer_traction, list(TRONCONS))
    g = hl.lire_geometrie(cao, utiliser_cache=False)
    pieces = [next(t for t, p in g.pieces.items() if p.nom == nom) for nom in TRONCONS]
    modele = fm.nouveau(dossier / "modele" / "eprouvette.shm", cao)
    fm.recaler(modele, g)                                # identité des pièces

    def faces(axe, valeur, piece=None):
        """Faces planes à la coordonnée donnée, toutes pièces ou une seule."""
        return [t for t, f in g.faces.items() if (piece is None or piece in f.pieces)
                and np.allclose(g.points[g.triangles[g.faces_triangles == t]][..., axe], valeur, atol=1e-6)]

    haut_piece = DEMI_HAUTEUR_EPROUVETTE
    for nom, retenues in (("Tete fixe", faces(2, -haut_piece)), ("Tete mobile", faces(2, haut_piece)),
                          ("Symetrie X", faces(0, 0.0)), ("Symetrie Y", faces(1, 0.0))):
        modele.ajouter_selection(nom, [retenir_face(g, face) for face in retenues])

    def reperee(face):
        """Repère complet : deux tronçons collés ont une face au même endroit, la pièce les distingue."""
        return fm._en_dict(fm.face_retenue(g, face, modele))

    # Section balayée suivant l'axe : hexaèdres seuls. Une révolution mettrait des prismes
    # très fins sur l'axe, là où la rupture commence. Une seule ligne de balayage, sans
    # nombre de couches : chaque tronçon prend alors sa propre taille le long de l'axe.
    bas, centre, haut = pieces
    fin = DEMI_ZONE_FINE
    departs = [faces(2, -haut_piece, bas), faces(2, -fin, centre), faces(2, fin, haut)]
    collages = [(faces(2, -fin, bas), faces(2, -fin, centre)), (faces(2, fin, centre), faces(2, fin, haut))]
    modele.maillage = mc.ReglagesMaillage(
        par_piece={piece: dict(taille=TAILLE_STRICTION if piece == centre else TAILLE_EPROUVETTE,
                               taille_min=0.1, ordre=1, finesse=12) for piece in pieces},
        balayages=[mc.balayage("extrusion", [reperee(f) for (f,) in departs], "Longueur")],
        liaisons=[dict(genre="collee", a=reperee(a), b=reperee(b)) for (a,), (b,) in collages]).en_dict()

    def blocage(nom, *axes):
        return dc.condition(dc.BCS, nom, selection=nom, ddl=[a in axes for a in "XYZ"] + [False] * 3)

    axe = [("Point fixe", "Tete fixe", -DEMI_HAUTEUR_EPROUVETTE), ("Point mobile", "Tete mobile", DEMI_HAUTEUR_EPROUVETTE)]
    modele.definitions = dc.Definitions(
        materiaux=[dc.materiau("Eprouvette", MATERIAU_TRACTION, "law36", pieces, rupture="biquad")],
        references=[dc.reference(point, xyz=("0", "0", f"{z:g}")) for point, _, z in axe],
        rigides=[dc.rigide(f"{face} pilotee", dc.RBE2, point, [face], ddl=[False, False, True] + [False] * 3)
                 for point, face, _ in axe],
        conditions=[blocage("Symetrie X", "X"), blocage("Symetrie Y", "Y"),
                    dc.condition(dc.BCS, "Point fixe", selection="Point fixe", ddl=[True] * 6),
                    dc.condition(dc.BCS, "Guidage point mobile", selection="Point mobile",
                                 ddl=[True, True, False, True, True, True])]).en_dict()

    modele.calcul = ca.Calcul(
        fin=f"{FIN_TRACTION:g}", intervalles=80, historique="5e-6", bilan_pieces=True,
        sorties=["VECT/DISP", "VECT/VEL", "BRICK/TENS/STRESS", "ELEM/VONM", "ELEM/EPSP"],
        charges=[dict(nom="Traction", genre="IMPDISP", axe="Z", selection="Point mobile",
                      courbe=montee_douce(MONTEE_TRACTION, 1.1 * MONTEE_TRACTION, ALLONGEMENT))],
        suivis=[dict(genre="REAC", selection="Point fixe"), dict(genre="D", selection="Point mobile")],
        # Le pas ne descend pas sous cette valeur : RADIOSS alourdit les nœuds des plus petites mailles.
        reglages_engine=dict(mode_dt="masse", facteur_dt="0.9", minimum_dt=PAS_TRACTION))
    fm.recaler(modele, g)                                # signatures des faces
    fm.ecrire(modele)
    return modele.chemin


def tracer_tube(occ) -> None:
    """Quart de tube et ses deux plateaux, x > 0 et y > 0."""
    profil = occ.addRectangle(RAYON_TUBE - EPAISSEUR_TUBE / 2, 0, 0, EPAISSEUR_TUBE, HAUTEUR_TUBE)
    occ.rotate([(2, profil)], 0, 0, 0, 1, 0, 0, math.pi / 2)         # plan XY -> plan XZ
    occ.revolve([(2, profil)], 0, 0, 0, 0, 0, 1, math.pi / 2)
    for bas in (-JEU_PRESSE - EPAISSEUR_PRESSE, HAUTEUR_TUBE + JEU_PRESSE):
        occ.addCylinder(0, 0, bas, 0, 0, EPAISSEUR_PRESSE, RAYON_PRESSE, angle=math.pi / 2)


def creer_tube(dossier: Path) -> Path:
    """Tube écrasé suivant son axe entre deux plateaux ; quart de modèle ; rend le chemin du .shm.

    Trois contacts : le tube contre chaque plateau, et le tube contre lui-même, sans quoi
    les plis se traverseraient. Le plateau bas est fixe ; il empêche le premier pli de
    descendre sous la base. La base du tube est encastrée : l'endroit du premier pli ne
    dépend alors pas d'un frottement.
    """
    (dossier / "geometrie").mkdir(parents=True, exist_ok=True)
    cao = dessiner(dossier / "geometrie" / "tube.step", tracer_tube, ["Tube", "Plateau bas", "Plateau haut"])
    g = hl.lire_geometrie(cao, utiliser_cache=False)
    par_nom = {p.nom: tag for tag, p in g.pieces.items()}
    pieces = tube, bas, haut = [par_nom[n] for n in ("Tube", "Plateau bas", "Plateau haut")]
    modele = fm.nouveau(dossier / "modele" / "tube.shm", cao)
    fm.recaler(modele, g)                                # identités des trois pièces
    sommet = HAUTEUR_TUBE + JEU_PRESSE + EPAISSEUR_PRESSE

    def plan(piece, axe, cote):
        return faces_dans(g, piece, lambda q: np.abs(q[:, axe] - cote) < 1e-6)

    choix = {"Base du tube": plan(tube, 2, 0.0),
             "Appui plateau bas": plan(bas, 2, -JEU_PRESSE - EPAISSEUR_PRESSE),
             "Dessus plateau haut": plan(haut, 2, sommet),
             "Symetrie X": [f for p in pieces for f in plan(p, 0, 0.0)],
             "Symetrie Y": [f for p in pieces for f in plan(p, 1, 0.0)]}
    for nom, faces in choix.items():
        if len(faces) != (3 if nom.startswith("Symetrie") else 1):
            raise ValueError(f"faces inattendues : {nom} {faces}")
        modele.ajouter_selection(nom, [fm.face_retenue(g, f, modele) for f in faces])     # signées : jeux très petits
    modele.ajouter_selection("Course du plateau", [], points=[retenir_sommet(g, (0, 0, sommet))])

    def depart(face):
        return [fm._en_dict(fm.face_retenue(g, face, modele))]

    # Le tube est balayé suivant son axe. Autour de l'axe, le profil rectangulaire serait
    # découpé en quadrangles très irréguliers (qualité médiane 0,56 au lieu de 0,87).
    modele.maillage = mc.ReglagesMaillage(
        par_piece={tube: dict(taille=TAILLE_TUBE, taille_min=TAILLE_TUBE / 2, ordre=1, finesse=12),
                   **{p: dict(taille=TAILLE_PRESSE, taille_min=TAILLE_PRESSE / 2, ordre=1, finesse=12)
                      for p in (bas, haut)}},
        balayages=[mc.balayage("extrusion", depart(choix["Base du tube"][0]), "Hauteur du tube", couches=COUCHES_TUBE),
                   *(mc.balayage("extrusion", depart(choix[face][0]), nom, couches=1)
                     for face, nom in (("Appui plateau bas", "Epaisseur plateau bas"),
                                       ("Dessus plateau haut", "Epaisseur plateau haut")))]).en_dict()

    def blocage(nom, axes):
        return dc.condition(dc.BCS, nom, selection=nom, ddl=[a in axes for a in "XYZ"] + [False] * 3)

    modele.definitions = dc.Definitions(
        materiaux=[dc.materiau("Tube", MATERIAU_TUBE, "johnson_cook", [tube]),
                   dc.materiau("Plateaux acier", "S235", "elastique", [bas, haut])],
        conditions=[blocage("Symetrie X", "X"), blocage("Symetrie Y", "Y"),
                    blocage("Base du tube", "XYZ"), blocage("Appui plateau bas", "XYZ")],
        # Isolid 24 (HEPH, 1 point), le choix automatique, a donné chez Louis un tube qui se
        # tasse au lieu de plisser. Un calcul séparé retrouve cette forme si la stabilisation
        # de flexion reste élastique. Isolid 17 plastifie en 8 points ; Icpre 1 évite le
        # verrouillage en volume.
        proprietes=[hp.propriete("Tube integration complete", [tube], dict(Isolid=17, Icpre=1))],
        contacts=[dc.contact("Plis du tube", RECETTE_AUTO, {"corps": [tube]}),
                  *(dc.contact(nom, RECETTE, {"corps_a": [tube], "corps_b": [p]})
                    for nom, p in (("Contact plateau haut", haut), ("Contact plateau bas", bas)))]).en_dict()

    modele.calcul = ca.Calcul(
        fin=f"{FIN_TUBE:g}", intervalles=60, historique="1e-5", bilan_pieces=True,
        sorties=["VECT/DISP", "VECT/VEL", "VECT/CONT", "BRICK/TENS/STRESS", "ELEM/VONM", "ELEM/EPSP"],
        charges=[dict(nom="Descente du plateau", genre="IMPDISP", axe="Z", selection="Dessus plateau haut",
                      courbe=montee_douce(FIN_TUBE, 1.1 * FIN_TUBE, -COURSE_TUBE))],
        suivis=[dict(famille="INTER", genre="DEF", selection="Contact plateau haut"),
                dict(famille="INTER", genre="DEF", selection="Contact plateau bas"),
                dict(genre="D", selection="Course du plateau")],
        reglages_engine=dict(mode_dt="masse", facteur_dt="0.9", minimum_dt=PAS_TUBE))
    fm.recaler(modele, g)                                # signatures des faces et du sommet
    fm.ecrire(modele)
    return modele.chemin


ETUDES = {POUTRE: creer_poutre, BILLE: creer_bille, ELASTOMERE: creer_elastomere, LEVIER: creer_levier,
          TRACTION: creer_traction, TUBE: creer_tube}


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
