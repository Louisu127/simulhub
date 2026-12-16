# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_vue3d.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.4 (2026-12-16 : messages affichés traduisibles par tr() (coeur.hub_langue)) ; 1.3 (2026-12-16) — incrustations (barre d'échelle, titre, temps),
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
    sur le pas courant (norme pour un vecteur ou un tenseur), sauf si une
    plage figée est donnée.
P6  (1.1) N'importe ni Qt, ni trame, ni bureau/, ni serveur/ : seulement VTK
    et numpy. C'est ce qui permet de servir aux deux interfaces.
    (1.4) Seule exception : coeur.hub_langue (tr), pour traduire les messages ;
    ce module n'utilise que la bibliothèque standard.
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
================================================================================
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from vtkmodules.util import numpy_support
from vtkmodules.vtkCommonCore import vtkLookupTable
from vtkmodules.vtkCommonDataModel import (
    VTK_VERTEX, vtkCompositeDataSet, vtkPlane, vtkSelection, vtkSelectionNode,
)
from vtkmodules.vtkCommonExecutionModel import vtkStreamingDemandDrivenPipeline
from vtkmodules.vtkFiltersExtraction import vtkExtractSelection
from vtkmodules.vtkFiltersGeneral import vtkTableBasedClipDataSet
from vtkmodules.vtkFiltersGeometry import vtkDataSetSurfaceFilter
from vtkmodules.vtkIOHDF import vtkHDFReader
from vtkmodules.vtkIOImage import vtkPNGWriter
from vtkmodules.vtkRenderingAnnotation import vtkScalarBarActor
from vtkmodules.vtkRenderingCore import (
    vtkActor, vtkPolyDataMapper, vtkRenderer, vtkRenderWindow, vtkRenderWindowInteractor,
    vtkTextActor, vtkWindowToImageFilter,
)
# Polices des textes incrustés (P10). Sans cet import, vtkTextActor ne dessine rien.
import vtkmodules.vtkRenderingFreeType  # noqa: F401
# Enregistre les implémentations OpenGL et le style d'interaction (sans
# effet sur les tests, qui ne rendent rien).
import vtkmodules.vtkInteractionStyle  # noqa: F401
import vtkmodules.vtkRenderingOpenGL2  # noqa: F401

from coeur.hub_langue import tr

__version__ = "1.4"

CHAMP_EROSION = "Erosion_status"
AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
GRIS = (0.75, 0.75, 0.75)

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
        self.entree = None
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
        courant = self.entree
        tableau = courant.GetCellData().GetArray(CHAMP_EROSION)
        if eroder and tableau is not None and not self.est_sph():
            courant = _retirer_erodes(courant, tableau)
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
        self.table.SetHueRange(0.667, 0.0)       # bleu -> rouge
        self.table.Build()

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

        # P9 : temps affiché = (t - origine) x échelle, puis l'unité.
        self.origine_temps = 0.0
        self.echelle_temps = 1.0
        self.unite_temps = ""
        # P10 : incrustations, seulement si l'interface les demande.
        self.titre = ""
        self.montrer_incrustations = True
        self.barre: vtkScalarBarActor | None = None
        self.texte: vtkTextActor | None = None
        if incrustations:
            self._creer_incrustations()

    def _creer_incrustations(self) -> None:
        """Barre d'échelle à droite, titre et temps en haut à gauche (P10)."""
        self.barre = vtkScalarBarActor()
        self.barre.SetLookupTable(self.table)
        self.barre.SetNumberOfLabels(5)
        self.barre.SetLabelFormat("%-#8.3g")
        self.barre.SetMaximumWidthInPixels(110)
        self.barre.GetPositionCoordinate().SetValue(0.88, 0.12)
        self.barre.SetWidth(0.10)
        self.barre.SetHeight(0.66)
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
            if piece.entree is None or piece.entree.GetNumberOfPoints() == 0:
                continue
            b = piece.entree.GetBounds()
            for i in range(3):
                bornes[2 * i] = min(bornes[2 * i], b[2 * i])
                bornes[2 * i + 1] = max(bornes[2 * i + 1], b[2 * i + 1])
        return [0.0 if abs(v) == float("inf") else v for v in bornes]

    def mettre_a_jour(self) -> None:
        """Recalcule toutes les pièces et l'échelle de couleur (P3, P4, P5)."""
        if self._lecteur is None:
            return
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
                bas, haut = tableau.GetRange(-1)        # -1 = norme
                mini, maxi = min(mini, bas), max(maxi, haut)
        if self.plage_figee is not None:
            mini, maxi = self.plage_figee
        elif mini > maxi:
            mini, maxi = 0.0, 1.0
        if maxi == mini:
            maxi = mini + 1.0
        self.plage = (mini, maxi)
        self.table.SetRange(mini, maxi)
        for piece, surface in surfaces:
            self._colorer(piece, surface)
        self._incruster()

    def _incruster(self) -> None:
        """Met à jour barre d'échelle et texte (P10), s'ils existent."""
        if self.barre is None or self.texte is None:
            return
        montrer = bool(self.montrer_incrustations)
        self.barre.SetVisibility(montrer and self.champ is not None)
        if self.champ is not None:
            self.barre.SetTitle(self.champ.nom)
        lignes = [self.titre] if self.titre else []
        if self.champ is not None:
            lieu = tr("nœuds") if self.champ.lieu == POINT else tr("éléments")
            lignes.append(f"{self.champ.nom} ({lieu})")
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
        taille_texte = self.texte.GetTextProperty().GetFontSize() if self.texte else 0
        if self.texte is not None and facteur > 1:
            self.texte.GetTextProperty().SetFontSize(taille_texte * facteur)
        try:
            return self._capturer(facteur)
        finally:
            if self.texte is not None:
                self.texte.GetTextProperty().SetFontSize(taille_texte)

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
        if self.champ is None:
            return None
        donnees = surface.GetPointData() if self.champ.lieu == POINT else surface.GetCellData()
        return donnees.GetArray(self.champ.nom)

    def _colorer(self, piece: _Piece, surface) -> None:
        tableau = self._tableau(surface)
        mapper = piece.mapper
        if tableau is None:                                       # P4
            mapper.ScalarVisibilityOff()
            piece.acteur.GetProperty().SetColor(*GRIS)
            return
        mapper.ScalarVisibilityOn()
        mapper.SetLookupTable(self.table)
        mapper.UseLookupTableScalarRangeOn()
        if self.champ.lieu == POINT:
            mapper.SetScalarModeToUsePointFieldData()
        else:
            mapper.SetScalarModeToUseCellFieldData()
        mapper.SelectColorArray(self.champ.nom)
        if tableau.GetNumberOfComponents() > 1:
            self.table.SetVectorModeToMagnitude()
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
