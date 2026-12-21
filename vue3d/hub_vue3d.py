# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_vue3d.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.10 (2026-12-21 : trièdre d’orientation dans les vues de bureau) ; 1.9 (2026-12-17 : refonte RF2 — sans champ, chaque pièce a sa
          couleur (P20)) ;
          1.8 (2026-12-17 : échelle de couleur réglable (palette, bandes,
          inversion, hors plage, log, étiquettes), vues selon les axes (P18, P19)) ;
          1.7 (2026-12-17 : clé de la courbe de sonde, P17) ;
          1.6 (2026-12-17 : courbe de la sonde au cours du temps, P17) ;
          1.5 (2026-12-17 : lot 4, analyse : déformée amplifiée, composantes et
          grandeurs dérivées des tenseurs, sonde, min/max (P12–P16)) ;
          1.4 (2026-12-16 : messages affichés traduisibles par tr() (coeur.hub_langue)) ; 1.3 (2026-12-16) — incrustations (barre d'échelle, titre, temps),
          temps affiché décalé et mis à l'échelle, capture d'image (P9–P11) ;
          1.2 (2026-12-16) — seul le champ affiché est lu (P8) ;
          1.1 (2026-12-16) — déplacé dans le paquet commun vue3d/ ;
          fenêtre de rendu fournie de l'extérieur (P6, P7).
          1.0 (2026-12-14) — version serveur, lot 6
================================================================================

ROLE DU MODULE
--------------
Le pipeline VTK des vues 3D de SimulHub serveur : ouvrir un .vtkhdf produit
par le convertisseur Kitware (openradioss-to-vtkhdf), choisir le pas de
temps et le champ, masquer les éléments érodés, couper le modèle, masquer
des pièces. C'est ce qui remplace ParaView complet sur le serveur
(conception_serveur.md, section 5ter).

Ce module est COMMUN AU BUREAU ET AU SERVEUR (paquet vue3d/, depuis la 1.1) :
  - le serveur (hub_web) crée la vue sans fenêtre, le module fabrique alors
    une fenêtre hors écran que trame-vtk affiche dans le navigateur ;
  - le bureau donnera la fenêtre de rendu de son widget Qt
    (QVTKRenderWindowInteractor) : le module y ajoute seulement son renderer.
Ce module se teste avec pytest, sans navigateur et sans rendu (seuls les
filtres sont exécutés).

FORMAT LU
---------
Le convertisseur écrit une PartitionedDataSetCollection : une partition
(UnstructuredGrid) par pièce, nommée d'après la pièce RADIOSS
(« Plate_1 », « Impactor_2 »...). Les champs de cellules portent un suffixe
de dimension (« _2D », « _3D ») ; chaque partition a un tableau de cellules
« Erosion_status ». Les pas de temps sont ceux de la série d'animations.

INVARIANTS
----------
P1  Lecture seule : ce module n'écrit jamais rien, nulle part.
P2  Une pièce est traitée SEULE (seuil, coupe, surface, couleur) : les
    pièces n'ont pas les mêmes champs, et les fusionner ferait disparaître
    tout champ absent d'une seule pièce.
P3  Masquage des érodés : sur une pièce d'éléments (coques, volumes,
    poutres), une cellule dont Erosion_status vaut 0 est masquée ; les
    valeurs 1 (actif) et -1 (pas d'information) sont gardées. Les pièces SPH
    (cellules VTK_VERTEX) ne sont jamais filtrées : leur tableau vient d'un
    autre champ du fichier animation (« éléments supprimés ») dont le sens
    n'est pas vérifié sur un cas réel. A VERIFIER sur un calcul SPH de Louis.
P4  Une pièce sans le champ choisi est affichée en gris uni, jamais
    masquée : l'absence d'un champ n'est pas l'absence de la pièce.
P5  L'échelle de couleur est commune à toutes les pièces visibles, calculée
    sur le pas courant, sauf si une plage figée est donnée. (1.5) Pour un
    champ à plusieurs composantes, l'échelle est celle de la composante
    affichée (P13), plus la norme d'office.
P6  (1.1) N'importe ni Qt, ni trame, ni bureau/, ni serveur/ : seulement VTK
    et numpy. C'est ce qui permet de servir aux deux interfaces.
    (1.4) Seule exception : coeur.hub_langue (tr), pour traduire les messages ;
    ce module n'utilise que la bibliothèque standard. (1.6) Et vue3d.hub_serie
    (numpy, h5py importé à l'appel seulement), pour courbe_sonde().
P7  (1.1) Fenêtre fournie de l'extérieur : le module y AJOUTE son renderer,
    ne crée ni fenêtre ni interacteur, ne change ni le rendu hors écran ni
    le style d'interaction (ils appartiennent à l'interface qui l'a créée).
    Le module n'appelle jamais Render() pour rafraîchir : c'est le travail
    de l'interface, dans son propre fil (le rendu VTK n'est pas sûr entre
    fils). (1.3) Seule exception : capture(), que l'interface appelle
    elle-même, dans son fil, pour obtenir une image.
P8  (1.2) Lecture réduite : à chaque pas, seuls le champ choisi et
    Erosion_status sont lus (sélection de tableaux de vtkHDFReader). Un pas
    d'animation pèse jusqu'à 500 Mo chez Louis, avec une dizaine de champs :
    tout lire pour en montrer un coûtait l'essentiel du temps. La LISTE des
    champs proposés vient donc des métadonnées du fichier (tous les champs
    de toutes les pièces), jamais des données chargées. Changer de champ
    relit le pas courant.
P9  (1.3) Temps affiché = (temps du fichier - origine) x échelle, suivi de
    l'unité choisie. Ce réglage ne change QUE l'affichage (titre, captures,
    vidéos) : jamais le pas lu ni la liste des temps. Une échelle nulle ou
    non finie est refusée (ErreurVue3D) : tous les pas afficheraient 0.
P10 (1.3) Incrustations (barre d'échelle, titre et temps) : créées seulement
    si l'interface les demande (Vue3D(incrustations=True), le bureau). Le
    serveur ne les demande pas : la page trame transmet la scène à vtk.js,
    dont la prise en charge de ces acteurs 2D n'est pas vérifiée. Quand
    elles existent, elles font partie de la scène, donc des captures et des
    vidéos. La barre n'apparaît que si un champ est affiché.
P11 (1.3) capture() rend une image RGB (lignes de haut en bas, dimensions
    paires, ce que demandent les encodeurs vidéo). Elle n'écrit rien (P1) :
    l'écriture d'un fichier est le travail de l'interface, par hub_actions.
P12 (1.5) Déformée amplifiée : les coordonnées du fichier sont DÉJÀ
    déformées (vérifié sur le jeu d'essai : position - Displacement = la
    géométrie initiale, identique à tous les pas). Avec un facteur k, chaque
    nœud est placé en position + (k - 1) x Displacement : k = 1 montre le
    calcul tel quel, k = 0 la géométrie initiale. Displacement n'est lu en
    plus (P8) que si k != 1 ; un fichier sans Displacement refuse k != 1
    (ErreurVue3D). Les données lues ne sont jamais modifiées : la déformée
    est faite sur une copie (P1 vaut aussi en mémoire pour le lecteur).
P13 (1.5) Un champ à plusieurs composantes n'est JAMAIS coloré par la norme
    de toutes ses composantes sans qu'on l'ait demandé : la norme d'un
    tenseur à 6 composantes n'a pas de sens mécanique. Chaque champ a un
    genre (scalaire, vecteur, tenseur 3D à 6 composantes, tenseur 2D à 3
    composantes, autre) et une composante affichée, calculée en un tableau
    scalaire (VALEUR) :
      vecteur    : norme (défaut), x, y, z ;
      tenseur 3D : Von Mises (défaut), pression = -trace/3, principales,
                   composantes XX YY ZZ XY YZ XZ ;
      tenseur 2D : Von Mises (contraintes planes, défaut), principales,
                   XX YY XY.
    Deux réserves, dites dans les libellés : (a) l'ordre des cisaillements
    (XY, YZ, XZ = ordre de VTK) n'est écrit ni par le convertisseur ni par la
    documentation des fichiers d'animation : A VERIFIER ; Von Mises et la
    pression n'en dépendent pas, les principales si. (b) Les tenseurs des
    coques sont dans le repère de l'élément (documentation Altair de
    /ANIM/SHELL/TENS) : XX, YY, XY sont locales, Von Mises et principales
    ne dépendent pas du repère. Le genre « tenseur 2D » est reconnu au
    suffixe « _2D » que le convertisseur met aux champs d'éléments.
    Von Mises suppose un tenseur de contraintes ; sur un tenseur de
    déformations, la formule n'est pas la déformation équivalente.
P14 (1.5) Identifiants : Element_ID et NODE_ID (numéros RADIOSS) sont lus
    à chaque pas avec le champ (P8 élargi : un entier par élément et par
    nœud). La sonde et les extrêmes donnent ces numéros, jamais l'indice
    VTK, qui change avec la coupe et le masquage des érodés.
P15 (1.5) Sonde : désignée par sa pièce et son numéro d'élément (et le nœud
    le plus proche du point cliqué). Elle SUIT l'élément d'un pas à l'autre
    (sa valeur est recalculée à chaque mise_a_jour) ; un élément érodé est
    signalé, pas perdu. sonde_tous_champs() relit le pas COMPLET avec un
    second lecteur, à la demande seulement (coût : un pas entier, plusieurs
    secondes sur 500 Mo).
P16 (1.5) Min / max : calculés sur tout le VOLUME de chaque pièce visible
    (après masquage des érodés et déformée, AVANT la coupe), pas sur sa
    peau : le maximum d'une contrainte peut être à l'intérieur. L'échelle de
    couleur (P5) reste calculée sur ce qui est affiché : elle peut donc
    montrer un maximum plus bas que celui des extrêmes. Les repères (min,
    max, sonde) sont des étiquettes 2D accrochées à un point 3D : visibles
    même quand le point est caché, et présentes sur les captures.
P17 (1.6) Courbe de la sonde : courbe_sonde() lit le champ affiché à la
    sonde sur TOUS les pas par vue3d.hub_serie (h5py, une ligne par pas,
    jamais un pas entier). Champ aux nœuds : nœud de la sonde ; champ aux
    éléments : élément de la sonde. La valeur tracée est la composante
    affichée (P13), le temps est le temps AFFICHÉ (P9). Un pas où la valeur
    manque, ou une ligne non finie, donne NaN : la courbe s'interrompt.
P18 (1.8) Échelle de couleur réglable : palette (PALETTES, points de
    contrôle RGB interpolés), nombre de bandes (0 = continu), inversion,
    couleur hors plage (gris au-dessus et au-dessous de la plage : utile avec
    une échelle figée, pour voir ce qui la dépasse), échelle logarithmique
    (refusée si le bas de la plage n'est pas > 0 : la table reste alors
    linéaire et un message le dit), nombre et format des étiquettes de la
    barre. Ces réglages ne changent QUE les couleurs, jamais les valeurs
    (sonde, extrêmes, courbes). Avec des bandes, les étiquettes tombent sur
    les limites des bandes (jusqu'à 20 bandes).
P19 (1.8) Vues selon les axes (+X, -X, +Y, -Y, +Z, -Z, isométrique) :
    seule la caméra bouge, puis elle est recadrée sur le modèle.
P20 (1.9) Sans champ choisi (« couleur unie »), chaque pièce a SA couleur,
    tirée de COULEURS_PIECES dans l'ordre des pièces du fichier (même
    pièce, même couleur à chaque ouverture) ; l'arbre de l'onglet montre la
    même couleur en pastille. P4 ne change pas : avec un champ, une pièce
    qui ne l'a pas reste grise. Ce sont des données de la vue, pas du thème.
================================================================================
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from vtkmodules.util import numpy_support
from vtkmodules.vtkCommonCore import vtkLookupTable, vtkPoints
from vtkmodules.vtkCommonDataModel import (
    VTK_VERTEX, vtkCompositeDataSet, vtkPlane, vtkSelection, vtkSelectionNode,
    vtkUnstructuredGrid,
)
from vtkmodules.vtkCommonExecutionModel import vtkStreamingDemandDrivenPipeline
from vtkmodules.vtkFiltersExtraction import vtkExtractSelection
from vtkmodules.vtkFiltersGeneral import vtkTableBasedClipDataSet
from vtkmodules.vtkFiltersGeometry import vtkDataSetSurfaceFilter
from vtkmodules.vtkIOHDF import vtkHDFReader
from vtkmodules.vtkIOImage import vtkPNGWriter
from vtkmodules.vtkRenderingAnnotation import vtkAxesActor, vtkCaptionActor2D, vtkScalarBarActor
from vtkmodules.vtkInteractionWidgets import vtkOrientationMarkerWidget
from vtkmodules.vtkRenderingCore import (
    vtkActor, vtkCellPicker, vtkPolyDataMapper, vtkRenderer, vtkRenderWindow, vtkRenderWindowInteractor,
    vtkTextActor, vtkWindowToImageFilter,
)
# Polices des textes incrustés (P10). Sans cet import, vtkTextActor ne dessine rien.
import vtkmodules.vtkRenderingFreeType  # noqa: F401
# Enregistre les implémentations OpenGL et le style d'interaction (sans
# effet sur les tests, qui ne rendent rien).
import vtkmodules.vtkInteractionStyle  # noqa: F401
import vtkmodules.vtkRenderingOpenGL2  # noqa: F401

from coeur.hub_langue import marquer, tr

__version__ = "1.10"

CHAMP_EROSION = "Erosion_status"
# Noms écrits par le convertisseur Kitware (format, pas règle de nommage).
CHAMP_DEPLACEMENT = "Displacement"       # P12
ID_ELEMENT = "Element_ID"                # P14
ID_NOEUD = "NODE_ID"                     # P14
# Tableau scalaire calculé pour la composante affichée (P13). Le nom ne peut
# pas venir du fichier : le convertisseur n'écrit pas d'espace en tête.
VALEUR = " valeur affichée"

# Genres de champ (P13) et leurs composantes : (code, libellé marqué).
SCALAIRE, VECTEUR, TENSEUR_3D, TENSEUR_2D, AUTRE = (
    "scalaire", "vecteur", "tenseur_3d", "tenseur_2d", "autre")
COMPOSANTES = {
    VECTEUR: (("norme", marquer("Norme")), ("x", "X"), ("y", "Y"), ("z", "Z")),
    TENSEUR_3D: (
        ("vm", marquer("Von Mises")),
        ("pression", marquer("Pression (-trace/3)")),
        ("s1", marquer("Principale max (ordre des cisaillements à vérifier)")),
        ("s2", marquer("Principale intermédiaire (ordre des cisaillements à vérifier)")),
        ("s3", marquer("Principale min (ordre des cisaillements à vérifier)")),
        ("xx", "XX"), ("yy", "YY"), ("zz", "ZZ"),
        ("xy", marquer("XY (ordre à vérifier)")), ("yz", marquer("YZ (ordre à vérifier)")),
        ("xz", marquer("XZ (ordre à vérifier)")),
    ),
    TENSEUR_2D: (
        ("vm", marquer("Von Mises (contraintes planes)")),
        ("s1", marquer("Principale max")),
        ("s2", marquer("Principale min")),
        ("xx", marquer("XX (repère de l'élément)")),
        ("yy", marquer("YY (repère de l'élément)")),
        ("xy", marquer("XY (repère de l'élément)")),
    ),
}
# Indice de chaque composante brute dans le tableau (ordre VTK, P13 a).
INDICES = {
    VECTEUR: {"x": 0, "y": 1, "z": 2},
    TENSEUR_3D: {"xx": 0, "yy": 1, "zz": 2, "xy": 3, "yz": 4, "xz": 5},
    TENSEUR_2D: {"xx": 0, "yy": 1, "xy": 2},
}
AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
GRIS = (0.75, 0.75, 0.75)
# P20 : couleurs des pièces sans champ (reprises par la vue du modèle, MO2 de
# hub_modele, pour qu'une pièce ait la même couleur avant et après calcul
# quand l'ordre des pièces est le même).
COULEURS_PIECES = [
    (0.36, 0.60, 0.85), (0.93, 0.56, 0.25), (0.45, 0.74, 0.40), (0.85, 0.36, 0.38),
    (0.65, 0.53, 0.80), (0.67, 0.50, 0.40), (0.90, 0.55, 0.76), (0.62, 0.62, 0.62),
    (0.80, 0.80, 0.36), (0.33, 0.78, 0.80),
]
GRIS_HORS_PLAGE = (0.45, 0.45, 0.45)

# P18 : palettes (code -> (libellé marqué, points de contrôle RGB du bas vers le haut)).
PALETTES = {
    "arc_en_ciel": (marquer("Arc-en-ciel"),
                    ((0, 0, 1), (0, 1, 1), (0, 1, 0), (1, 1, 0), (1, 0, 0))),
    "froid_chaud": (marquer("Froid-chaud (divergente)"),
                    ((0.230, 0.299, 0.754), (0.865, 0.865, 0.865), (0.706, 0.016, 0.150))),
    "viridis": (marquer("Viridis"),
                ((0.267, 0.005, 0.329), (0.229, 0.322, 0.546), (0.128, 0.567, 0.551),
                 (0.369, 0.789, 0.383), (0.993, 0.906, 0.144))),
    "chaleur": (marquer("Chaleur (noir-rouge-jaune-blanc)"),
                ((0, 0, 0), (0.9, 0.1, 0.1), (0.95, 0.9, 0.1), (1, 1, 1))),
    "gris": (marquer("Niveaux de gris"), ((0, 0, 0), (1, 1, 1))),
}
NOTATIONS = {"auto": "%-#8.3g", "scientifique": "%-.{n}e", "decimale": "%-.{n}f"}
# P19 : direction de visée (de la caméra vers le modèle) et haut de l'écran.
ORIENTATIONS = {
    "+x": ((1, 0, 0), (0, 0, 1)), "-x": ((-1, 0, 0), (0, 0, 1)),
    "+y": ((0, 1, 0), (0, 0, 1)), "-y": ((0, -1, 0), (0, 0, 1)),
    "+z": ((0, 0, 1), (0, 1, 0)), "-z": ((0, 0, -1), (0, 1, 0)),
    "iso": ((-1, -1, -1), (0, 0, 1)),
}

# Préfixes des champs proposés : la même étiquette peut exister aux points
# et aux cellules.
POINT = "point"
CELLULE = "cellule"


class ErreurVue3D(Exception):
    """Fichier illisible ou demande impossible ; message pour l'utilisateur."""


@dataclass(frozen=True)
class Champ:
    """Un champ affichable : « point:Velocity », « cellule:Erosion_status »."""
    lieu: str        # POINT ou CELLULE
    nom: str

    @property
    def cle(self) -> str:
        return f"{self.lieu}:{self.nom}"

    @staticmethod
    def depuis_cle(cle: str) -> "Champ | None":
        lieu, _, nom = (cle or "").partition(":")
        if lieu in (POINT, CELLULE) and nom:
            return Champ(lieu, nom)
        return None


class _Piece:
    """Filtres et acteur d'une pièce (P2)."""

    def __init__(self, nom: str, renderer: vtkRenderer) -> None:
        self.nom = nom
        self.visible = True
        self.entree = None           # données lues (jamais modifiées, P12)
        self.preparee = None         # copie déformée, avec VALEUR (P12, P13)
        self.volume = None           # après érodés, avant coupe (P16)
        self.coupe = vtkTableBasedClipDataSet()
        self.surface = vtkDataSetSurfaceFilter()
        self.mapper = vtkPolyDataMapper()
        self.acteur = vtkActor()
        self.acteur.SetMapper(self.mapper)
        renderer.AddActor(self.acteur)

    def est_sph(self) -> bool:
        if self.entree is None or self.entree.GetNumberOfCells() == 0:
            return False
        return self.entree.GetCellType(0) == VTK_VERTEX

    def construire(self, eroder: bool, plan: vtkPlane | None):
        """Enchaîne seuil (P3), coupe, surface. Rend la surface calculée."""
        courant = self.preparee if self.preparee is not None else self.entree
        tableau = courant.GetCellData().GetArray(CHAMP_EROSION)
        if eroder and tableau is not None and not self.est_sph():
            courant = _retirer_erodes(courant, tableau)
        self.volume = courant
        if plan is not None:
            self.coupe.SetInputData(courant)
            self.coupe.SetClipFunction(plan)
            self.coupe.Update()
            courant = self.coupe.GetOutput()
        self.surface.SetInputData(courant)
        self.surface.Update()
        sortie = self.surface.GetOutput()
        self.mapper.SetInputData(sortie)
        self.acteur.SetVisibility(self.visible)
        return sortie


def _retirer_erodes(donnees, tableau):
    """Garde les cellules dont Erosion_status n'est pas 0 (P3).

    Rend `donnees` tel quel s'il n'y a aucun 0 : pas de filtre inutile.
    """
    valeurs = numpy_support.vtk_to_numpy(tableau)
    gardees = np.nonzero(valeurs != 0)[0]
    if len(gardees) == len(valeurs):
        return donnees
    noeud = vtkSelectionNode()
    noeud.SetFieldType(vtkSelectionNode.CELL)
    noeud.SetContentType(vtkSelectionNode.INDICES)
    noeud.SetSelectionList(numpy_support.numpy_to_vtkIdTypeArray(
        gardees.astype(np.int64), deep=True))
    selection = vtkSelection()
    selection.AddNode(noeud)
    extraction = vtkExtractSelection()
    extraction.SetInputData(0, donnees)
    extraction.SetInputData(1, selection)
    extraction.Update()
    return extraction.GetOutput()


class Vue3D:
    """Une vue 3D d'un fichier .vtkhdf.

    Usage :
        vue = Vue3D()
        vue.ouvrir("/etudes/p/e/resultats/vtkhdf/calcul.vtkhdf")
        vue.choisir_pas(10); vue.choisir_champ("point:Velocity")
        vue.mettre_a_jour()      # recalcule les filtres ; hub_web rafraîchit
    """

    def __init__(self, hors_ecran: bool = True, fenetre: vtkRenderWindow | None = None,
                 incrustations: bool = False) -> None:
        """Crée la vue, vide (rien n'est lu avant ouvrir()).

        Args:
            hors_ecran : sans `fenetre`, rendu hors écran (cas du serveur).
                Ignoré quand `fenetre` est donnée (P7).
            fenetre : fenêtre de rendu de l'interface (bureau : celle du
                widget Qt). None = le module crée la sienne, avec son
                interacteur (serveur, tests).
            incrustations : barre d'échelle, titre et temps dans la scène
                (P10). Le bureau les demande, le serveur non.
        """
        self.renderer = vtkRenderer()
        self.renderer.SetBackground(0.16, 0.18, 0.21)
        if fenetre is None:
            self.fenetre = vtkRenderWindow()
            self.fenetre.SetOffScreenRendering(1 if hors_ecran else 0)
            self.fenetre.AddRenderer(self.renderer)
            self.interacteur = vtkRenderWindowInteractor()
            self.interacteur.SetRenderWindow(self.fenetre)
            self.interacteur.GetInteractorStyle().SetCurrentStyleToTrackballCamera()
        else:
            # P7 : la fenêtre et son interacteur appartiennent à l'interface.
            # GetInteractor() peut rendre None si l'interface n'en a pas encore
            # posé : on le garde tel quel, sans en fabriquer un.
            self.fenetre = fenetre
            self.fenetre.AddRenderer(self.renderer)
            self.interacteur = fenetre.GetInteractor()
        self.table = vtkLookupTable()
        # P18 : réglages de l'échelle de couleur (appliqués par _appliquer_table).
        self.palette = "arc_en_ciel"
        self.bandes = 0                  # 0 = continu
        self.inverser_palette = False
        self.gris_hors_plage = False
        self.echelle_log = False
        self.nombre_etiquettes = 5
        self.notation = "auto"
        self.chiffres = 3
        self.message_couleurs = ""
        self._appliquer_table()

        self.chemin: Path | None = None
        self._lecteur: vtkHDFReader | None = None
        self.temps: list[float] = []
        self.pas = 0
        self.pieces: list[_Piece] = []
        self.champ: Champ | None = None
        self.eroder = True
        self.axe_coupe = ""          # "" = pas de coupe, sinon "x", "y" ou "z"
        self.position_coupe = 0.5    # fraction de l'étendue du modèle
        self.inverser_coupe = False
        self.plage_figee: tuple[float, float] | None = None
        self.plage: tuple[float, float] = (0.0, 1.0)
        # P12 : facteur de la déformée (1 = tel que calculé).
        self.facteur_deformee = 1.0
        # P13 : composante affichée du champ (code de COMPOSANTES), "" = défaut.
        self.composante = ""
        # P15 : sonde (pièce, élément, nœud) et sa dernière mesure.
        self.sonde: dict | None = None
        self.mesure: dict | None = None
        # P16 : extrêmes du pas courant, repérés dans la vue si demandé.
        self.extremes_courants: list[dict] = []
        self.montrer_extremes = False
        self._reperes: dict[str, vtkCaptionActor2D] = {}

        # P9 : temps affiché = (t - origine) x échelle, puis l'unité.
        self.origine_temps = 0.0
        self.echelle_temps = 1.0
        self.unite_temps = ""
        # P10 : incrustations, seulement si l'interface les demande.
        self.titre = ""
        self.montrer_incrustations = True
        self.barre: vtkScalarBarActor | None = None
        self.texte: vtkTextActor | None = None
        self.repere: vtkOrientationMarkerWidget | None = None
        if incrustations:
            self._creer_incrustations()
            self._creer_repere()

    def _creer_repere(self) -> None:
        """Trièdre global dans le coin inférieur droit, indépendant du modèle.

        Le widget VTK suit la caméra de la scène et ne capte pas les clics.
        Une fenêtre de test sans interacteur ne reçoit pas de widget.
        """
        if self.interacteur is None or self.repere is not None:
            return
        axes = vtkAxesActor()
        axes.SetAxisLabels(True)
        for acteur, couleur in (
                (axes.GetXAxisCaptionActor2D(), (1., .30, .30)),
                (axes.GetYAxisCaptionActor2D(), (.35, .9, .35)),
                (axes.GetZAxisCaptionActor2D(), (.40, .65, 1.))):
            texte = acteur.GetCaptionTextProperty()
            texte.SetColor(*couleur)
            texte.BoldOn()
            texte.ItalicOff()
            texte.ShadowOff()
        repere = vtkOrientationMarkerWidget()
        repere.SetOrientationMarker(axes)
        repere.SetInteractor(self.interacteur)
        repere.SetCurrentRenderer(self.renderer)
        repere.SetViewport(.80, .01, .99, .20)
        repere.SetEnabled(1)
        repere.InteractiveOff()
        self.repere = repere

    def fermer_repere(self) -> None:
        """Détache le renderer et les observateurs avant Finalize du widget Qt."""
        if self.repere is not None:
            self.repere.SetEnabled(0)
            self.repere.SetInteractor(None)
            self.repere.SetOrientationMarker(None)
            self.repere = None

    def _creer_incrustations(self) -> None:
        """Barre d'échelle à droite, titre et temps en haut à gauche (P10)."""
        self.barre = vtkScalarBarActor()
        self.barre.SetLookupTable(self.table)
        self.barre.SetNumberOfLabels(self.nombre_etiquettes)
        self.barre.SetLabelFormat(NOTATIONS["auto"])
        self.barre.SetMaximumWidthInPixels(110)
        self.barre.GetPositionCoordinate().SetValue(0.88, 0.23)
        self.barre.SetWidth(0.10)
        self.barre.SetHeight(0.55)
        # Sans écart, le titre chevauche l'étiquette du haut.
        self.barre.SetVerticalTitleSeparation(14)
        self.barre.UnconstrainedFontSizeOn()
        self.barre.GetTitleTextProperty().SetFontSize(14)
        self.barre.GetLabelTextProperty().SetFontSize(12)
        self.barre.GetTitleTextProperty().ItalicOff()
        self.barre.GetLabelTextProperty().ItalicOff()
        self.barre.GetTitleTextProperty().ShadowOff()
        self.barre.GetLabelTextProperty().ShadowOff()
        self.barre.VisibilityOff()
        self.renderer.AddViewProp(self.barre)
        self.texte = vtkTextActor()
        self.texte.GetPositionCoordinate().SetCoordinateSystemToNormalizedViewport()
        self.texte.GetPositionCoordinate().SetValue(0.02, 0.98)
        proprietes = self.texte.GetTextProperty()
        proprietes.SetFontSize(16)
        proprietes.SetVerticalJustificationToTop()
        proprietes.ShadowOff()
        self.renderer.AddViewProp(self.texte)
        self._appliquer_table()                  # P18 : étiquettes de la barre

    # --- ouverture --------------------------------------------------------------

    def ouvrir(self, chemin: str | Path) -> None:
        """Ouvre un .vtkhdf et lit son premier pas de temps.

        Raises:
            ErreurVue3D : fichier absent ou illisible par vtkHDFReader.
        """
        chemin = Path(chemin)
        if not chemin.is_file():
            raise ErreurVue3D(tr("Fichier introuvable : {chemin}").format(chemin=chemin))
        lecteur = vtkHDFReader()
        if not lecteur.CanReadFile(str(chemin)):
            raise ErreurVue3D(tr("{fichier} n'est pas un fichier VTKHDF lisible.").format(fichier=chemin.name))
        lecteur.SetFileName(str(chemin))
        lecteur.UpdateInformation()
        info = lecteur.GetOutputInformation(0)
        cle = vtkStreamingDemandDrivenPipeline.TIME_STEPS()
        temps = list(info.Get(cle)) if info.Has(cle) else []
        for piece in self.pieces:
            self.renderer.RemoveActor(piece.acteur)
        self.pieces = []
        self._lecteur = lecteur
        self.chemin = chemin
        self.temps = temps or [0.0]
        self.pas = 0
        self.champ = None
        self.composante = ""
        self.facteur_deformee = 1.0
        self.sonde = self.mesure = None
        self.extremes_courants = []
        self.titre = chemin.stem
        self._lire()

    def _selectionner_tableaux(self) -> None:
        """P8 : n'active que le champ choisi et Erosion_status."""
        points = self._lecteur.GetPointDataArraySelection()
        cellules = self._lecteur.GetCellDataArraySelection()
        points.DisableAllArrays()
        cellules.DisableAllArrays()
        # P3 a besoin d'Erosion_status même quand on colore par un autre champ.
        if cellules.ArrayExists(CHAMP_EROSION):
            cellules.EnableArray(CHAMP_EROSION)
        # P14 : numéros RADIOSS, pour la sonde et les extrêmes.
        if cellules.ArrayExists(ID_ELEMENT):
            cellules.EnableArray(ID_ELEMENT)
        if points.ArrayExists(ID_NOEUD):
            points.EnableArray(ID_NOEUD)
        # P12 : le déplacement seulement s'il sert.
        if self.facteur_deformee != 1.0 and points.ArrayExists(CHAMP_DEPLACEMENT):
            points.EnableArray(CHAMP_DEPLACEMENT)
        if self.champ is not None:
            selection = points if self.champ.lieu == POINT else cellules
            if selection.ArrayExists(self.champ.nom):
                selection.EnableArray(self.champ.nom)

    def _lire(self) -> None:
        self._selectionner_tableaux()
        if self._lecteur.GetNumberOfSteps() > 1:
            self._lecteur.SetStep(self.pas)
        self._lecteur.Update()
        sortie = self._lecteur.GetOutputDataObject(0)
        blocs = _partitions(sortie)
        if not self.pieces:
            self.pieces = [_Piece(nom, self.renderer) for nom, _ in blocs]
        for piece, (_, donnees) in zip(self.pieces, blocs):
            piece.entree = donnees

    # --- consultation ----------------------------------------------------------

    @property
    def nombre_de_pas(self) -> int:
        return len(self.temps)

    def champs(self) -> list[Champ]:
        """Union des champs de toutes les pièces, points d'abord (P2).

        Lue dans les métadonnées du fichier (P8) : les données chargées ne
        contiennent que le champ affiché.
        """
        if self._lecteur is None:
            return []
        vus: dict[str, Champ] = {}
        for lieu, selection in ((POINT, self._lecteur.GetPointDataArraySelection()),
                                (CELLULE, self._lecteur.GetCellDataArraySelection())):
            for i in range(selection.GetNumberOfArrays()):
                nom = selection.GetArrayName(i)
                if nom:
                    vus.setdefault(f"{lieu}:{nom}", Champ(lieu, nom))
        return sorted(vus.values(), key=lambda c: (c.lieu != POINT, c.nom.lower()))

    def couleur_piece(self, nom: str) -> tuple[float, float, float]:
        """Couleur de la pièce sans champ (P20) ; gris pour un nom inconnu."""
        noms = self.noms_pieces()
        if nom not in noms:
            return GRIS
        return COULEURS_PIECES[noms.index(nom) % len(COULEURS_PIECES)]

    def noms_pieces(self) -> list[str]:
        return [p.nom for p in self.pieces]

    # --- réglages ----------------------------------------------------------------

    def choisir_pas(self, pas: int) -> None:
        """Change de pas de temps (borné à la série)."""
        self.pas = max(0, min(int(pas), self.nombre_de_pas - 1))
        if self._lecteur is not None:
            self._lire()

    def choisir_champ(self, cle: str) -> None:
        """Champ coloré, par sa clé « point:Nom » ; vide = couleur unie.

        Relit le pas courant si le champ change (P8) : seul le champ affiché
        est en mémoire.
        """
        champ = Champ.depuis_cle(cle)
        if champ == self.champ:
            return
        self.champ = champ
        self.composante = ""                 # P13 : défaut du nouveau champ
        if self._lecteur is not None:
            self._lire()

    def regler_temps(self, origine: float = 0.0, echelle: float = 1.0, unite: str = "") -> None:
        """Décalage et échelle du temps AFFICHÉ (P9), comme Temporal Shift Scale.

        Exemple : origine = instant de l'impact, échelle = 1000, unité = « ms »
        quand le modèle est en secondes.

        Raises:
            ErreurVue3D : échelle nulle ou non finie, origine non finie.
        """
        origine, echelle = float(origine), float(echelle)
        if not np.isfinite(origine):
            raise ErreurVue3D(tr("L'origine du temps doit être un nombre."))
        if not np.isfinite(echelle) or echelle == 0.0:
            raise ErreurVue3D(tr("L'échelle du temps doit être un nombre non nul."))
        self.origine_temps, self.echelle_temps = origine, echelle
        self.unite_temps = (unite or "").strip()

    def temps_affiche(self, pas: int | None = None) -> float:
        """Temps du pas (courant par défaut) après décalage et échelle (P9)."""
        if not self.temps:
            return 0.0
        indice = self.pas if pas is None else max(0, min(int(pas), len(self.temps) - 1))
        return (self.temps[indice] - self.origine_temps) * self.echelle_temps

    def texte_du_temps(self, pas: int | None = None) -> str:
        """« t = 1.25 ms » : le temps affiché, prêt à écrire."""
        unite = f" {self.unite_temps}" if self.unite_temps else ""
        return f"t = {self.temps_affiche(pas):.6g}{unite}"

    def montrer_piece(self, nom: str, visible: bool) -> None:
        for piece in self.pieces:
            if piece.nom == nom:
                piece.visible = bool(visible)

    # --- déformée (P12) -------------------------------------------------------

    def deformable(self) -> bool:
        """Vrai si le fichier contient Displacement (condition de P12)."""
        return (self._lecteur is not None
                and bool(self._lecteur.GetPointDataArraySelection().ArrayExists(CHAMP_DEPLACEMENT)))

    def regler_deformee(self, facteur: float) -> None:
        """Facteur d'amplification de la déformée (P12) : 1 = réel, 0 = initial.

        Relit le pas si Displacement doit être lu ou ne plus l'être.

        Raises:
            ErreurVue3D : facteur non fini, ou fichier sans Displacement.
        """
        facteur = float(facteur)
        if not np.isfinite(facteur):
            raise ErreurVue3D(tr("Le facteur de déformée doit être un nombre."))
        if facteur != 1.0 and not self.deformable():
            raise ErreurVue3D(tr("Ce fichier ne contient pas le champ Displacement "
                                 "(/ANIM/VECT/DISP) : la déformée ne peut pas être amplifiée."))
        relire = (facteur != 1.0) != (self.facteur_deformee != 1.0)
        self.facteur_deformee = facteur
        if relire and self._lecteur is not None:
            self._lire()

    # --- composantes (P13) -----------------------------------------------------

    def genre(self) -> str:
        """Genre du champ affiché (P13), d'après les données lues."""
        if self.champ is None:
            return SCALAIRE
        for piece in self.pieces:
            donnees = piece.entree
            if donnees is None:
                continue
            attributs = donnees.GetPointData() if self.champ.lieu == POINT else donnees.GetCellData()
            tableau = attributs.GetArray(self.champ.nom)
            if tableau is not None:
                return genre_du_tableau(self.champ, tableau.GetNumberOfComponents())
        return SCALAIRE

    def composantes(self) -> list[tuple[str, str]]:
        """(code, libellé traduit) des composantes du champ affiché ; vide
        pour un scalaire."""
        genre = self.genre()
        if genre == SCALAIRE:
            return []
        if genre == AUTRE:
            nombre = self._nombre_composantes()
            return [("norme", tr("Norme"))] + [
                (f"c{i + 1}", tr("Composante {numero}").format(numero=i + 1)) for i in range(nombre)]
        return [(code, tr(libelle)) for code, libelle in COMPOSANTES[genre]]  # LG8-ok

    def _nombre_composantes(self) -> int:
        for piece in self.pieces:
            if piece.entree is None:
                continue
            attributs = (piece.entree.GetPointData() if self.champ.lieu == POINT
                         else piece.entree.GetCellData())
            tableau = attributs.GetArray(self.champ.nom)
            if tableau is not None:
                return tableau.GetNumberOfComponents()
        return 1

    def composante_affichee(self) -> str:
        """Code de la composante en vigueur : le choix, sinon la première."""
        codes = [code for code, _ in self.composantes()]
        if not codes:
            return ""
        return self.composante if self.composante in codes else codes[0]

    def choisir_composante(self, code: str) -> None:
        """Composante affichée du champ (P13). Un code inconnu revient au défaut."""
        self.composante = code or ""

    def libelle_champ(self) -> str:
        """« Stress_3D — Von Mises » : champ et composante, pour les textes."""
        if self.champ is None:
            return ""
        code = self.composante_affichee()
        libelle = dict(self.composantes()).get(code, "")
        return f"{self.champ.nom} — {libelle}" if libelle else self.champ.nom

    # --- calcul ------------------------------------------------------------------

    def _plan(self) -> vtkPlane | None:
        if self.axe_coupe not in AXES:
            return None
        bornes = self._bornes()
        indice = "xyz".index(self.axe_coupe)
        mini, maxi = bornes[2 * indice], bornes[2 * indice + 1]
        origine = [(bornes[0] + bornes[1]) / 2, (bornes[2] + bornes[3]) / 2,
                   (bornes[4] + bornes[5]) / 2]
        origine[indice] = mini + (maxi - mini) * min(1.0, max(0.0, self.position_coupe))
        normale = AXES[self.axe_coupe]
        if self.inverser_coupe:
            normale = tuple(-n for n in normale)
        plan = vtkPlane()
        plan.SetOrigin(*origine)
        plan.SetNormal(*normale)
        return plan

    def _bornes(self) -> list[float]:
        bornes = [float("inf"), float("-inf")] * 3
        for piece in self.pieces:
            donnees = piece.preparee if piece.preparee is not None else piece.entree
            if donnees is None or donnees.GetNumberOfPoints() == 0:
                continue
            b = donnees.GetBounds()
            for i in range(3):
                bornes[2 * i] = min(bornes[2 * i], b[2 * i])
                bornes[2 * i + 1] = max(bornes[2 * i + 1], b[2 * i + 1])
        return [0.0 if abs(v) == float("inf") else v for v in bornes]

    def mettre_a_jour(self) -> None:
        """Recalcule toutes les pièces et l'échelle de couleur (P3, P4, P5),
        puis extrêmes, sonde et repères (P12–P16)."""
        if self._lecteur is None:
            return
        code = self.composante_affichee()
        for piece in self.pieces:
            if piece.entree is not None:
                piece.preparee = self._preparer(piece.entree, code)
        plan = self._plan()
        mini, maxi = float("inf"), float("-inf")
        surfaces = []
        for piece in self.pieces:
            if piece.entree is None:
                continue
            surface = piece.construire(self.eroder, plan)
            surfaces.append((piece, surface))
            tableau = self._tableau(surface)
            if piece.visible and tableau is not None and tableau.GetNumberOfTuples():
                bas, haut = tableau.GetRange(0)         # scalaire (P13)
                mini, maxi = min(mini, bas), max(maxi, haut)
        if self.plage_figee is not None:
            mini, maxi = self.plage_figee
        elif mini > maxi:
            mini, maxi = 0.0, 1.0
        if maxi == mini:
            maxi = mini + 1.0
        self.plage = (mini, maxi)
        self.table.SetRange(mini, maxi)
        self._appliquer_table()
        for piece, surface in surfaces:
            self._colorer(piece, surface)
        self._calculer_extremes()
        self._mesurer_sonde()
        self._incruster()
        self.placer_reperes()

    def _preparer(self, entree, code: str):
        """Copie des données lues, déformée (P12) et munie du tableau VALEUR
        de la composante affichée (P13). Les données lues restent intactes."""
        copie = entree.NewInstance()
        copie.ShallowCopy(entree)        # attributs propres à la copie, tableaux partagés
        if self.facteur_deformee != 1.0 and copie.GetNumberOfPoints():
            deplacement = copie.GetPointData().GetArray(CHAMP_DEPLACEMENT)
            if deplacement is not None:
                positions = numpy_support.vtk_to_numpy(copie.GetPoints().GetData())
                nouvelles = positions + (self.facteur_deformee - 1.0) * numpy_support.vtk_to_numpy(deplacement)
                points = vtkPoints()
                points.SetData(numpy_support.numpy_to_vtk(np.ascontiguousarray(nouvelles), deep=True))
                copie.SetPoints(points)
        if self.champ is not None:
            attributs = copie.GetPointData() if self.champ.lieu == POINT else copie.GetCellData()
            tableau = attributs.GetArray(self.champ.nom)
            if tableau is not None and tableau.GetNumberOfComponents() > 1:
                nombre = tableau.GetNumberOfComponents()
                brutes = numpy_support.vtk_to_numpy(tableau).reshape(-1, nombre)
                genre = genre_du_tableau(self.champ, nombre)
                valeurs = valeurs_derivees(brutes, genre, code or _code_par_defaut(genre))
                derive = numpy_support.numpy_to_vtk(valeurs, deep=True)
                derive.SetName(VALEUR)
                attributs.AddArray(derive)
        return copie

    def _valeurs(self, donnees) -> np.ndarray | None:
        """Valeurs scalaires affichées (VALEUR ou le champ scalaire) d'un jeu
        de données préparé, en numpy ; None si la pièce n'a pas le champ."""
        tableau = self._tableau(donnees)
        if tableau is None:
            return None
        return numpy_support.vtk_to_numpy(tableau).reshape(-1)

    # --- extrêmes (P16) ------------------------------------------------------------

    def _calculer_extremes(self) -> None:
        self.extremes_courants = []
        if self.champ is None:
            return
        for piece in self.pieces:
            if not piece.visible or piece.volume is None:
                continue
            valeurs = self._valeurs(piece.volume)
            if valeurs is None or not len(valeurs) or not np.isfinite(valeurs).any():
                continue
            imin, imax = int(np.nanargmin(valeurs)), int(np.nanargmax(valeurs))
            self.extremes_courants.append({
                "piece": piece.nom,
                "lieu": self.champ.lieu,
                "min": float(valeurs[imin]),
                "max": float(valeurs[imax]),
                "id_min": self._numero(piece.volume, imin),
                "id_max": self._numero(piece.volume, imax),
                "position_min": self._position(piece.volume, imin),
                "position_max": self._position(piece.volume, imax),
            })

    def extremes_globaux(self) -> tuple[dict | None, dict | None]:
        """(extrême du min, extrême du max) sur toutes les pièces visibles :
        dictionnaires de extremes_courants, ou None sans champ."""
        if not self.extremes_courants:
            return None, None
        bas = min(self.extremes_courants, key=lambda e: e["min"])
        haut = max(self.extremes_courants, key=lambda e: e["max"])
        return bas, haut

    def _numero(self, donnees, indice: int) -> int | None:
        """Numéro RADIOSS (P14) du nœud ou de l'élément d'indice donné."""
        attributs = donnees.GetPointData() if self.champ.lieu == POINT else donnees.GetCellData()
        tableau = attributs.GetArray(ID_NOEUD if self.champ.lieu == POINT else ID_ELEMENT)
        if tableau is None or indice >= tableau.GetNumberOfTuples():
            return None
        return int(tableau.GetTuple1(indice))

    def _position(self, donnees, indice: int, lieu: str | None = None) -> list[float]:
        """Coordonnées du nœud, ou centre de l'élément, d'indice donné."""
        if (lieu or self.champ.lieu) == POINT:
            return [float(c) for c in donnees.GetPoint(indice)]
        points = donnees.GetCell(indice).GetPoints()
        coordonnees = np.array([points.GetPoint(i) for i in range(points.GetNumberOfPoints())])
        return [float(c) for c in coordonnees.mean(axis=0)] if len(coordonnees) else [0.0] * 3

    # --- sonde (P15) -----------------------------------------------------------------

    def sonder(self, x: float, y: float) -> dict | None:
        """Pose la sonde sous le point (x, y) de la fenêtre (pixels VTK,
        origine en bas à gauche). Rend la mesure, ou None si rien n'est sous
        le point (la sonde précédente est alors gardée).

        Raises:
            ErreurVue3D : la pièce touchée n'a pas de numéros (pièce SPH).
        """
        capteur = vtkCellPicker()
        capteur.SetTolerance(0.0005)
        capteur.PickFromListOn()
        for piece in self.pieces:
            if piece.visible and piece.entree is not None:
                capteur.AddPickList(piece.acteur)
        if not capteur.Pick(float(x), float(y), 0.0, self.renderer):
            return None
        piece = next((p for p in self.pieces if p.acteur is capteur.GetActor()), None)
        cellule = capteur.GetCellId()
        if piece is None or cellule < 0:
            return None
        surface = piece.mapper.GetInput()
        position = np.array(capteur.GetPickPosition())
        ids_elements = surface.GetCellData().GetArray(ID_ELEMENT)
        ids_noeuds = surface.GetPointData().GetArray(ID_NOEUD)
        element = int(ids_elements.GetTuple1(cellule)) if ids_elements is not None else None
        noeud = None
        if ids_noeuds is not None:
            sommets = surface.GetCell(cellule).GetPointIds()
            proches = sorted(range(sommets.GetNumberOfIds()), key=lambda i: float(np.sum(
                (np.array(surface.GetPoint(sommets.GetId(i))) - position) ** 2)))
            if proches:
                noeud = int(ids_noeuds.GetTuple1(sommets.GetId(proches[0])))
        if element is None and noeud is None:
            raise ErreurVue3D(tr("La pièce {piece} n'a pas de numéros d'éléments ni de nœuds : "
                                 "la sonde ne peut pas s'y poser.").format(piece=piece.nom))
        return self.poser_sonde(piece.nom, element, noeud)

    def poser_sonde(self, piece: str, element: int | None = None,
                    noeud: int | None = None) -> dict:
        """Pose la sonde sur un élément et/ou un nœud d'une pièce, par leurs
        numéros RADIOSS (P14, P15), et rend la mesure du pas courant.

        Raises:
            ErreurVue3D : pièce inconnue, ou ni élément ni nœud donné.
        """
        if piece not in self.noms_pieces():
            raise ErreurVue3D(tr("Pièce inconnue : {piece}").format(piece=piece))
        if element is None and noeud is None:
            raise ErreurVue3D(tr("Donnez un numéro d'élément ou de nœud."))
        self.sonde = {"piece": piece, "element": element, "noeud": noeud}
        self._mesurer_sonde()
        return self.mesure

    def effacer_sonde(self) -> None:
        self.sonde = self.mesure = None
        self.placer_reperes()

    def _indices_sonde(self, donnees) -> tuple[int | None, int | None]:
        """Indices VTK de l'élément et du nœud de la sonde dans `donnees`."""
        trouves = []
        for numero, attributs, nom in ((self.sonde["element"], donnees.GetCellData(), ID_ELEMENT),
                                       (self.sonde["noeud"], donnees.GetPointData(), ID_NOEUD)):
            tableau = attributs.GetArray(nom)
            indice = None
            if numero is not None and tableau is not None:
                egaux = np.nonzero(numpy_support.vtk_to_numpy(tableau).reshape(-1) == numero)[0]
                indice = int(egaux[0]) if len(egaux) else None
            trouves.append(indice)
        return trouves[0], trouves[1]

    def _mesurer_sonde(self) -> None:
        """Valeur de la sonde au pas courant (P15) : suit l'élément."""
        if self.sonde is None:
            self.mesure = None
            return
        piece = next((p for p in self.pieces if p.nom == self.sonde["piece"]), None)
        donnees = None
        if piece is not None:
            donnees = piece.preparee if piece.preparee is not None else piece.entree
        mesure = dict(self.sonde, trouvee=False, erode=False, position=None,
                      champ=self.libelle_champ(), valeur=None, composantes=None)
        self.mesure = mesure
        if donnees is None:
            return
        ie, ino = self._indices_sonde(donnees)
        if ie is None and ino is None:
            return
        mesure["trouvee"] = True
        if ie is not None:
            erosion = donnees.GetCellData().GetArray(CHAMP_EROSION)
            mesure["erode"] = bool(erosion is not None and erosion.GetTuple1(ie) == 0)
        mesure["position"] = (self._position(donnees, ino, POINT) if ino is not None
                              else self._position(donnees, ie, CELLULE))
        if self.champ is None:
            return
        indice = ino if self.champ.lieu == POINT else ie
        attributs = donnees.GetPointData() if self.champ.lieu == POINT else donnees.GetCellData()
        brut = attributs.GetArray(self.champ.nom)
        if indice is None or brut is None:
            return
        mesure["composantes"] = [float(v) for v in brut.GetTuple(indice)]
        valeurs = self._valeurs(donnees)
        if valeurs is not None:
            mesure["valeur"] = float(valeurs[indice])

    def sonde_tous_champs(self) -> list[dict]:
        """Tous les champs du fichier à l'endroit de la sonde, au pas courant
        (P15) : relit le pas COMPLET avec un second lecteur (coûteux).

        Returns:
            [{"lieu": POINT | CELLULE, "nom": ..., "valeurs": [...]}, ...] ;
            vide sans sonde ou si l'élément n'est plus trouvé.
        """
        if self.sonde is None or self.chemin is None:
            return []
        indice_piece = self.noms_pieces().index(self.sonde["piece"])
        lecteur = vtkHDFReader()
        lecteur.SetFileName(str(self.chemin))
        lecteur.UpdateInformation()
        if lecteur.GetNumberOfSteps() > 1:
            lecteur.SetStep(self.pas)
        lecteur.Update()
        blocs = _partitions(lecteur.GetOutputDataObject(0))
        if indice_piece >= len(blocs):
            return []
        donnees = blocs[indice_piece][1]
        ie, ino = self._indices_sonde(donnees)
        resultats = []
        for lieu, attributs, indice in ((POINT, donnees.GetPointData(), ino),
                                        (CELLULE, donnees.GetCellData(), ie)):
            if indice is None:
                continue
            for i in range(attributs.GetNumberOfArrays()):
                tableau = attributs.GetArray(i)
                if tableau is None or not tableau.GetName():
                    continue
                resultats.append({"lieu": lieu, "nom": tableau.GetName(),
                                  "valeurs": [float(v) for v in tableau.GetTuple(indice)]})
        return resultats

    def courbe_sonde(self, progression=None) -> dict:
        """Courbe du champ affiché à la sonde, sur tous les pas (P17).

        Args:
            progression : progression(pas, total) -> bool, voir S5 de hub_serie
                (False arrête : hub_serie.SerieAnnulee remonte).

        Returns:
            {"x": temps affichés, "y": valeurs, "libelle": ... (complet, pour
             le CSV), "legende": ... (court, pour le graphe), "piece", "lieu",
             "numero"} (listes de floats, NaN où la valeur manque).

        Raises:
            ErreurVue3D : pas de sonde, pas de champ, point sans numéro pour
                ce lieu, ou lecture impossible (message de hub_serie).
        """
        if self.sonde is None or self.champ is None or self.chemin is None:
            raise ErreurVue3D(tr("Posez une sonde et choisissez un champ coloré."))
        numero = self.sonde["noeud"] if self.champ.lieu == POINT else self.sonde["element"]
        if numero is None:
            raise ErreurVue3D(tr("La sonde n'a pas de numéro de nœud pour un champ aux nœuds "
                                 "(ou d'élément pour un champ aux éléments)."))
        from vue3d import hub_serie
        try:
            serie = hub_serie.lire_serie(self.chemin, self.sonde["piece"], self.champ.lieu,
                                         self.champ.nom, numero, progression)
        except hub_serie.ErreurSerie as erreur:
            raise ErreurVue3D(str(erreur)) from erreur
        brutes = serie.valeurs
        y = np.full(len(brutes), np.nan)
        finies = np.isfinite(brutes).all(axis=1)
        if brutes.shape[1] == 1:
            y[finies] = brutes[finies, 0]
        elif finies.any():
            genre = genre_du_tableau(self.champ, brutes.shape[1])
            code = self.composante_affichee() or _code_par_defaut(genre)
            y[finies] = valeurs_derivees(brutes[finies], genre, code)
        x = (serie.temps - self.origine_temps) * self.echelle_temps
        lieu = tr("nœud") if self.champ.lieu == POINT else tr("élément")
        return {
            "x": [float(v) for v in x], "y": [float(v) for v in y],
            "libelle": f"{self.sonde['piece']} {lieu} {numero} — {self.libelle_champ()}",
            # Légende courte pour le graphe : le champ est souvent le même.
            "legende": f"{self.sonde['piece']} {lieu} {numero} · "
                       f"{dict(self.composantes()).get(self.composante_affichee(), '') or self.champ.nom}",
            "piece": self.sonde["piece"], "lieu": self.champ.lieu, "numero": int(numero),
            # Même point, champ et composante = même courbe (U19 du bureau).
            "cle": f"{self.sonde['piece']}|{self.champ.cle}|{numero}|{self.composante_affichee()}",
        }

    # --- repères (P16) -------------------------------------------------------------

    TAILLE_REPERES = 14
    COULEURS_REPERES = {"min": (0.55, 0.75, 1.0), "max": (1.0, 0.6, 0.45), "sonde": (1.0, 1.0, 1.0)}

    def _repere(self, cle: str) -> vtkCaptionActor2D:
        """Étiquette 2D accrochée à un point 3D (créée à la première demande)."""
        if cle not in self._reperes:
            repere = vtkCaptionActor2D()
            repere.BorderOff()
            repere.LeaderOn()
            repere.ThreeDimensionalLeaderOff()
            repere.SetPosition(18, 18)               # décalage en pixels du point
            repere.SetWidth(0.22)
            repere.SetHeight(0.07)
            # Taille de texte fixe : sinon le texte rétrécit pour tenir dans
            # la boîte et devient illisible dès qu'il est un peu long.
            repere.GetTextActor().SetTextScaleModeToNone()
            proprietes = repere.GetCaptionTextProperty()
            proprietes.SetFontSize(self.TAILLE_REPERES)
            proprietes.BoldOff()
            proprietes.ItalicOff()
            proprietes.ShadowOff()
            proprietes.SetJustificationToLeft()
            proprietes.SetColor(*self.COULEURS_REPERES[cle])
            repere.GetProperty().SetColor(*self.COULEURS_REPERES[cle])
            repere.VisibilityOff()
            self.renderer.AddViewProp(repere)
            self._reperes[cle] = repere
        return self._reperes[cle]

    def placer_reperes(self) -> None:
        """Montre ou cache les repères min, max et sonde (P16) sans rien
        recalculer d'autre : après un clic de sonde ou un réglage des
        repères (mettre_a_jour l'appelle aussi)."""
        bas, haut = self.extremes_globaux()
        for cle, extreme in (("min", bas), ("max", haut)):
            montrer = self.montrer_extremes and extreme is not None
            if not montrer and cle not in self._reperes:
                continue
            repere = self._repere(cle)
            repere.SetVisibility(montrer)
            if montrer:
                numero = extreme[f"id_{cle}"]
                lieu = tr("nœud") if extreme["lieu"] == POINT else tr("élément")
                repere.SetAttachmentPoint(*extreme[f"position_{cle}"])
                repere.SetCaption(f"{cle} {extreme[cle]:.4g}\n{extreme['piece']} · {lieu} "
                                  f"{numero if numero is not None else '—'}")
        mesure = self.mesure
        montrer = bool(mesure and mesure.get("position"))
        if montrer or "sonde" in self._reperes:
            repere = self._repere("sonde")
            repere.SetVisibility(montrer)
            if montrer:
                repere.SetAttachmentPoint(*mesure["position"])
                repere.SetCaption(texte_mesure(mesure))

    # --- échelle de couleur (P18) -------------------------------------------------

    def regler_couleurs(self, palette: str | None = None, bandes: int | None = None,
                        inverser: bool | None = None, gris_hors_plage: bool | None = None,
                        log: bool | None = None) -> None:
        """Règle la palette et sa forme (P18) ; None garde la valeur actuelle.

        Raises:
            ErreurVue3D : palette inconnue, ou bandes hors de 0 à 64.
        """
        if palette is not None:
            if palette not in PALETTES:
                raise ErreurVue3D(tr("Palette inconnue : {palette}").format(palette=palette))
            self.palette = palette
        if bandes is not None:
            bandes = int(bandes)
            if not 0 <= bandes <= 64:
                raise ErreurVue3D(tr("Le nombre de bandes doit aller de 0 (continu) à 64."))
            self.bandes = bandes
        if inverser is not None:
            self.inverser_palette = bool(inverser)
        if gris_hors_plage is not None:
            self.gris_hors_plage = bool(gris_hors_plage)
        if log is not None:
            self.echelle_log = bool(log)
        self._appliquer_table()

    def regler_etiquettes(self, nombre: int | None = None, notation: str | None = None,
                          chiffres: int | None = None) -> None:
        """Nombre et format des étiquettes de la barre (P18).

        Raises:
            ErreurVue3D : nombre hors de 2 à 20, notation inconnue, chiffres
                hors de 1 à 8.
        """
        if nombre is not None:
            if not 2 <= int(nombre) <= 20:
                raise ErreurVue3D(tr("Le nombre d'étiquettes doit aller de 2 à 20."))
            self.nombre_etiquettes = int(nombre)
        if notation is not None:
            if notation not in NOTATIONS:
                raise ErreurVue3D(tr("Notation inconnue : {notation}").format(notation=notation))
            self.notation = notation
        if chiffres is not None:
            if not 1 <= int(chiffres) <= 8:
                raise ErreurVue3D(tr("Le nombre de chiffres doit aller de 1 à 8."))
            self.chiffres = int(chiffres)
        self._appliquer_table()

    def format_etiquettes(self) -> str:
        """Format printf des étiquettes de la barre (P18)."""
        if self.notation == "auto":
            return f"%-#8.{self.chiffres}g"
        return NOTATIONS[self.notation].format(n=self.chiffres)

    def couleurs_palette(self, nombre: int) -> np.ndarray:
        """`nombre` couleurs RGB (0 à 1) de la palette, du bas vers le haut,
        inversion comprise (P18)."""
        points = np.asarray(PALETTES[self.palette][1], dtype=float)
        if self.inverser_palette:
            points = points[::-1]
        positions = np.linspace(0.0, 1.0, len(points))
        voulues = np.linspace(0.0, 1.0, max(1, nombre)) if nombre > 1 else np.array([0.5])
        return np.stack([np.interp(voulues, positions, points[:, c]) for c in range(3)], axis=1)

    def _appliquer_table(self) -> None:
        """Construit la table de couleurs d'après les réglages P18."""
        nombre = self.bandes if self.bandes > 0 else 256
        couleurs = self.couleurs_palette(nombre)
        table = self.table
        mini, maxi = table.GetRange()
        self.message_couleurs = ""
        if self.echelle_log and mini > 0:
            table.SetScaleToLog10()
        else:
            if self.echelle_log:
                self.message_couleurs = tr("Échelle logarithmique impossible : le bas de la plage "
                                           "doit être strictement positif. Échelle linéaire gardée.")
            table.SetScaleToLinear()
        table.SetNumberOfTableValues(nombre)
        for i, (r, v, b) in enumerate(couleurs):
            table.SetTableValue(i, float(r), float(v), float(b), 1.0)
        table.SetUseAboveRangeColor(self.gris_hors_plage)
        table.SetUseBelowRangeColor(self.gris_hors_plage)
        table.SetAboveRangeColor(*GRIS_HORS_PLAGE, 1.0)
        table.SetBelowRangeColor(*GRIS_HORS_PLAGE, 1.0)
        table.Modified()
        barre = getattr(self, "barre", None)          # absente pendant __init__
        if barre is not None:
            # Avec des bandes, une étiquette à chaque limite (jusqu'à 20 bandes).
            etiquettes = self.bandes + 1 if 0 < self.bandes <= 20 else self.nombre_etiquettes
            barre.SetNumberOfLabels(etiquettes)
            barre.SetLabelFormat(self.format_etiquettes())
            barre.SetMaximumNumberOfColors(max(nombre, 2))
            barre.SetDrawAboveRangeSwatch(self.gris_hors_plage)
            barre.SetDrawBelowRangeSwatch(self.gris_hors_plage)

    # --- caméra (P19) ----------------------------------------------------------------

    def orienter(self, direction: str) -> None:
        """Regarde le modèle selon un axe (« +x » : caméra du côté -X, visée
        vers +X) ou en isométrique, puis recadre (P19).

        Raises:
            ErreurVue3D : direction inconnue.
        """
        if direction not in ORIENTATIONS:
            raise ErreurVue3D(tr("Orientation inconnue : {direction}").format(direction=direction))
        visee, haut = ORIENTATIONS[direction]
        camera = self.renderer.GetActiveCamera()
        camera.SetFocalPoint(0.0, 0.0, 0.0)
        camera.SetPosition(*(-float(c) for c in visee))
        camera.SetViewUp(*(float(c) for c in haut))
        self.renderer.ResetCamera()

    def _incruster(self) -> None:
        """Met à jour barre d'échelle et texte (P10), s'ils existent."""
        if self.barre is None or self.texte is None:
            return
        montrer = bool(self.montrer_incrustations)
        self.barre.SetVisibility(montrer and self.champ is not None)
        if self.champ is not None:
            # Titre court : la composante seule quand il y en a une (le nom
            # du champ est déjà dans le texte en haut à gauche). Un nom long
            # et sa composante déborderaient de la fenêtre.
            libelle = dict(self.composantes()).get(self.composante_affichee(), "")
            self.barre.SetTitle(libelle or self.champ.nom)
        lignes = [self.titre] if self.titre else []
        if self.champ is not None:
            lieu = tr("nœuds") if self.champ.lieu == POINT else tr("éléments")
            lignes.append(f"{self.libelle_champ()} ({lieu})")
        if self.facteur_deformee != 1.0:
            lignes.append(tr("Déformée x {facteur:g}").format(facteur=self.facteur_deformee))
        lignes.append(self.texte_du_temps())
        self.texte.SetInput("\n".join(lignes))
        self.texte.SetVisibility(montrer)

    # --- capture ------------------------------------------------------------------

    def capture(self, facteur: int = 1) -> np.ndarray:
        """Image de la vue telle qu'affichée, incrustations comprises (P10, P11).

        Args:
            facteur : agrandissement (2 = deux fois la taille de la fenêtre).

        Returns:
            Tableau numpy (hauteur, largeur, 3) d'octets RGB, lignes de haut
            en bas, hauteur et largeur paires.

        Raises:
            ErreurVue3D : facteur inférieur à 1, ou fenêtre de taille nulle.
        """
        facteur = int(facteur)
        if facteur < 1:
            raise ErreurVue3D(tr("Le facteur d'agrandissement doit valoir 1 ou plus."))
        largeur, hauteur = self.fenetre.GetSize()
        if largeur <= 0 or hauteur <= 0:
            raise ErreurVue3D(tr("La vue n'a pas encore de taille : rien à capturer."))
        # Le texte incrusté a une taille fixe en pixels : sans agrandissement,
        # il deviendrait minuscule sur une capture x2 (la barre, elle, suit).
        # Même chose pour les repères (P16), dont le texte a une taille fixe.
        textes = [r.GetCaptionTextProperty() for r in self._reperes.values()]
        if self.texte is not None:
            textes.append(self.texte.GetTextProperty())
        tailles = [proprietes.GetFontSize() for proprietes in textes]
        if facteur > 1:
            for proprietes, taille in zip(textes, tailles):
                proprietes.SetFontSize(taille * facteur)
        try:
            return self._capturer(facteur)
        finally:
            for proprietes, taille in zip(textes, tailles):
                proprietes.SetFontSize(taille)

    def _capturer(self, facteur: int) -> np.ndarray:
        self.fenetre.Render()                                    # P7 : seule exception
        filtre = vtkWindowToImageFilter()
        filtre.SetInput(self.fenetre)
        filtre.SetScale(facteur)
        filtre.SetInputBufferTypeToRGB()
        filtre.ReadFrontBufferOff()                              # image juste rendue
        filtre.Update()
        image = filtre.GetOutput()
        l, h, _ = image.GetDimensions()
        pixels = numpy_support.vtk_to_numpy(image.GetPointData().GetScalars())
        pixels = pixels.reshape(h, l, -1)[::-1, :, :3]           # VTK : bas en haut
        return np.ascontiguousarray(pixels[: h - h % 2, : l - l % 2])

    def png(self, facteur: int = 1) -> bytes:
        """La capture encodée en PNG, en mémoire (P11 : rien n'est écrit)."""
        pixels = self.capture(facteur)
        h, l, _ = pixels.shape
        tableau = numpy_support.numpy_to_vtk(pixels[::-1].reshape(-1, 3), deep=True)
        from vtkmodules.vtkCommonDataModel import vtkImageData
        image = vtkImageData()
        image.SetDimensions(l, h, 1)
        image.GetPointData().SetScalars(tableau)
        ecrivain = vtkPNGWriter()
        ecrivain.WriteToMemoryOn()
        ecrivain.SetInputData(image)
        ecrivain.Write()
        return bytes(numpy_support.vtk_to_numpy(ecrivain.GetResult()))

    def _tableau(self, surface):
        """Tableau SCALAIRE affiché (P13) : VALEUR pour un champ à plusieurs
        composantes, le champ lui-même sinon ; None si absent (P4)."""
        if self.champ is None:
            return None
        donnees = surface.GetPointData() if self.champ.lieu == POINT else surface.GetCellData()
        tableau = donnees.GetArray(self.champ.nom)
        if tableau is not None and tableau.GetNumberOfComponents() > 1:
            return donnees.GetArray(VALEUR)
        return tableau

    def _colorer(self, piece: _Piece, surface) -> None:
        tableau = self._tableau(surface)
        mapper = piece.mapper
        if tableau is None:                                       # P4, P20
            mapper.ScalarVisibilityOff()
            couleur = self.couleur_piece(piece.nom) if self.champ is None else GRIS
            piece.acteur.GetProperty().SetColor(*couleur)
            return
        mapper.ScalarVisibilityOn()
        mapper.SetLookupTable(self.table)
        mapper.UseLookupTableScalarRangeOn()
        if self.champ.lieu == POINT:
            mapper.SetScalarModeToUsePointFieldData()
        else:
            mapper.SetScalarModeToUseCellFieldData()
        mapper.SelectColorArray(tableau.GetName())
        mapper.SetColorModeToMapScalars()

    def recadrer(self) -> None:
        """Remet la caméra sur l'ensemble du modèle."""
        self.renderer.ResetCamera()

    def resume(self) -> dict:
        """État de la vue, en données simples pour l'interface."""
        return {
            "fichier": str(self.chemin) if self.chemin else "",
            "pas": self.pas,
            "nombre_de_pas": self.nombre_de_pas,
            "temps": self.temps[self.pas] if self.temps else 0.0,
            "temps_affiche": self.temps_affiche(),
            "texte_temps": self.texte_du_temps(),
            "champs": [{"title": c.cle.replace("point:", tr("Nœuds : ")).replace(
                "cellule:", tr("Éléments : ")), "value": c.cle} for c in self.champs()],
            "champ": self.champ.cle if self.champ else "",
            "pieces": [{"nom": p.nom, "visible": p.visible} for p in self.pieces],
            "plage": list(self.plage),
            "composante": self.composante_affichee(),
            "composantes": [{"title": libelle, "value": code} for code, libelle in self.composantes()],
            "facteur_deformee": self.facteur_deformee,
            "deformable": self.deformable(),
            "sonde": self.mesure,
            "extremes": self.extremes_courants,
        }


def _partitions(sortie) -> list[tuple[str, object]]:
    """(nom, UnstructuredGrid) pour chaque partition non vide du fichier."""
    if sortie is None:
        raise ErreurVue3D(tr("Le fichier ne contient aucune donnée."))
    if not sortie.IsA("vtkPartitionedDataSetCollection"):
        # Fichier d'une seule pièce (UnstructuredGrid simple).
        return [(tr("modèle"), sortie)]
    blocs = []
    for i in range(sortie.GetNumberOfPartitionedDataSets()):
        nom = tr("pièce {numero}").format(numero=i + 1)
        meta = sortie.GetMetaData(i) if sortie.HasMetaData(i) else None
        if meta is not None and meta.Has(vtkCompositeDataSet.NAME()):
            nom = meta.Get(vtkCompositeDataSet.NAME())
        partitionne = sortie.GetPartitionedDataSet(i)
        for j in range(partitionne.GetNumberOfPartitions() if partitionne else 0):
            donnees = partitionne.GetPartition(j)
            if donnees is not None:
                blocs.append((nom if j == 0 else f"{nom} ({j + 1})", donnees))
    return blocs


# =============================================================================
# Grandeurs dérivées (P13) : fonctions pures, testées sans fichier
# =============================================================================

def genre_du_tableau(champ: Champ, nombre: int) -> str:
    """Genre d'un champ d'après son lieu, son nom et son nombre de composantes.

    6 composantes aux éléments : tenseur 3D ; 3 composantes aux éléments et
    nom en « _2D » : tenseur 2D (coques) ; 3 composantes sinon : vecteur.
    """
    if nombre <= 1:
        return SCALAIRE
    if nombre == 6 and champ.lieu == CELLULE:
        return TENSEUR_3D
    if nombre == 3 and champ.lieu == CELLULE and champ.nom.rstrip().endswith("_2D"):
        return TENSEUR_2D
    if nombre == 3:
        return VECTEUR
    return AUTRE


def _code_par_defaut(genre: str) -> str:
    return COMPOSANTES[genre][0][0] if genre in COMPOSANTES else "norme"


def valeurs_derivees(brutes: np.ndarray, genre: str, code: str) -> np.ndarray:
    """Valeur scalaire de chaque ligne de `brutes` (n x composantes) pour la
    composante `code` (P13). Rend un tableau float64 de longueur n.

    Raises:
        ErreurVue3D : code inconnu pour ce genre.
    """
    a = np.asarray(brutes, dtype=np.float64)
    if a.ndim == 1:
        a = a.reshape(-1, 1)
    if code == "norme":
        return np.linalg.norm(a, axis=1)
    if genre == AUTRE and code.startswith("c") and code[1:].isdigit():
        indice = int(code[1:]) - 1
        if 0 <= indice < a.shape[1]:
            return a[:, indice].copy()
    if code in INDICES.get(genre, {}):
        return a[:, INDICES[genre][code]].copy()
    if genre == TENSEUR_3D:
        xx, yy, zz, xy, yz, xz = (a[:, i] for i in range(6))
        if code == "vm":
            return np.sqrt(0.5 * ((xx - yy) ** 2 + (yy - zz) ** 2 + (zz - xx) ** 2)
                           + 3.0 * (xy ** 2 + yz ** 2 + xz ** 2))
        if code == "pression":
            return -(xx + yy + zz) / 3.0
        if code in ("s1", "s2", "s3"):
            matrices = np.empty((len(a), 3, 3))
            matrices[:, 0, 0], matrices[:, 1, 1], matrices[:, 2, 2] = xx, yy, zz
            matrices[:, 0, 1] = matrices[:, 1, 0] = xy
            matrices[:, 1, 2] = matrices[:, 2, 1] = yz
            matrices[:, 0, 2] = matrices[:, 2, 0] = xz
            propres = np.linalg.eigvalsh(matrices)              # croissantes
            return propres[:, {"s1": 2, "s2": 1, "s3": 0}[code]].copy()
    if genre == TENSEUR_2D:
        xx, yy, xy = a[:, 0], a[:, 1], a[:, 2]
        if code == "vm":
            return np.sqrt(xx ** 2 + yy ** 2 - xx * yy + 3.0 * xy ** 2)
        if code in ("s1", "s2"):
            centre = (xx + yy) / 2.0
            rayon = np.sqrt(((xx - yy) / 2.0) ** 2 + xy ** 2)
            return centre + rayon if code == "s1" else centre - rayon
    raise ErreurVue3D(tr("Composante inconnue : {code}").format(code=code))


def texte_mesure(mesure: dict) -> str:
    """Texte court d'une mesure de sonde (P15), pour l'étiquette de la vue."""
    numeros = []
    if mesure.get("element") is not None:
        numeros.append(tr("élément {numero}").format(numero=mesure["element"]))
    if mesure.get("noeud") is not None:
        numeros.append(tr("nœud {numero}").format(numero=mesure["noeud"]))
    lignes = [f"{mesure.get('piece', '')} · " + ", ".join(numeros)]
    if not mesure.get("trouvee"):
        lignes.append(tr("introuvable à ce pas"))
    elif mesure.get("erode"):
        lignes.append(tr("élément érodé"))
    if mesure.get("valeur") is not None:
        lignes.append(f"{mesure.get('champ', '')} = {mesure['valeur']:.4g}")
    return "\n".join(lignes)
