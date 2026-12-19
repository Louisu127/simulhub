# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_modele.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-19 : lot M0 du chantier mailleur, face entière
          par angle, MO11) ;
          1.2 (2026-12-19 : lot 7, nœuds pris dans un cadre, face sous un
          clic, repérage de la sélection, MO7–MO9) ;
          1.1 (2026-12-17 : couleurs des pièces prises dans hub_vue3d, P20) ;
          1.0 (2026-12-17 : lot 5 de la vue 3D, « voir le modèle »)
================================================================================

ROLE DU MODULE
--------------
Afficher un MODÈLE (.rad ou .inp, avant calcul) dans une vue VTK : une
couleur par pièce, les groupes de nœuds en points, les arêtes des
éléments, et dire ce qu'il y a sous un clic (pièce, élément, nœud,
propriété, matériau). La lecture du fichier est faite par
vue3d/hub_maillage (sans VTK).

VueModele HÉRITE de Vue3D (hub_vue3d) la fenêtre (P7), la caméra (recadrer,
orienter, P19) et la capture (capture, png, P11). Les fonctions propres aux
résultats (pas, champs, sonde, extrêmes, courbes) n'ont pas de sens ici :
l'interface du modèle (bureau/hub_gui_modele) ne les appelle pas, et
mettre_a_jour() est redéfinie.

PLACE DANS L'ARCHITECTURE
-------------------------
    vue3d/hub_maillage.py   lecture du .rad / .inp (données simples)
    vue3d/hub_modele.py     CE MODULE : objets VTK, couleurs, clic
    bureau/hub_gui_modele.py  onglet « modèle » de la page Vue 3D

INVARIANTS
----------
MO1 Lecture seule (P1 de hub_vue3d, MA1 de hub_maillage).
MO2 Une pièce = un acteur, de couleur fixe tirée de COULEURS_PIECES dans
    l'ordre des numéros de pièce : la même pièce a la même couleur à chaque
    ouverture du même fichier. Ce sont des données de la vue (comme une
    palette de champ), pas des couleurs du thème (G25 ne s'y applique pas).
MO3 Les nœuds sont partagés : un seul vtkPoints pour tout le modèle, donné
    à chaque pièce ; rien n'est recopié par pièce. Les tableaux Element_ID
    (éléments) et NODE_ID (nœuds) portent les numéros du FICHIER (MA2),
    comme dans les résultats (P14 de hub_vue3d) : un clic donne ces numéros.
MO4 Un élément qui cite un nœud absent n'est pas affiché ; il est compté
    dans les avertissements (MA3), jamais caché en silence.
MO5 Les groupes de nœuds sont cachés à l'ouverture : on en montre un en le
    cochant. Un groupe d'un type non lu (MA3, /GRNOD/PART...) ne peut pas
    être montré ; l'interface le grise.
MO6 Réglages d'affichage (pièce montrée, groupe montré, arêtes) : aucun
    recalcul de géométrie, un rendu suffit.
MO7 (1.2) NŒUDS DANS UN CADRE : `noeuds_dans_cadre` rend les numéros (du
    fichier, MO3) des nœuds des pièces VISIBLES dont la projection à l'écran
    tombe dans le cadre. Le cadre TRAVERSE le modèle : les nœuds cachés
    derrière une face sont pris aussi (pas de test de visibilité). C'est
    voulu pour bloquer toute une épaisseur ; pour n'en prendre qu'une face,
    cacher les pièces de devant ou choisir des faces (MO8). Projection par la
    matrice de la caméra, en numpy : pas de boucle VTK par nœud.
MO8 (1.2) FACE SOUS UN CLIC : `face_sous` rend la face EXTÉRIEURE touchée :
    pour un élément volumique, la face de l'élément (coins seulement, 3 ou 4
    nœuds, aussi pour un élément quadratique) dont le plan passe le plus près
    du point touché ; pour une coque, la coque elle-même ; pour une barre,
    rien. Le point touché est sur la peau (vtkDataSetSurfaceFilter), donc la
    face trouvée est une face extérieure.
MO9 (1.2) ORIENTATION D'UNE FACE : pour un élément volumique, les nœuds sont
    rangés pour que la normale (règle de la main droite) sorte de l'élément ;
    pour une coque, l'ordre de l'élément est gardé. rad_edition (ED17) écrit
    cet ordre tel quel dans /SURF/SEG.
MO10 (1.2) REPÉRAGE : `montrer_choix` dessine les nœuds et faces choisis
    (couleurs COULEUR_CHOIX, par-dessus les pièces) ; c'est un affichage,
    la sélection elle-même est gardée par l'interface.
MO11 (1.3) FACE ENTIÈRE PAR ANGLE : `faces_par_angle` part d'une face
    extérieure (celle de MO8) et rend toutes les faces de la PEAU de la même
    pièce atteintes de proche en proche sans franchir d'arête où l'angle
    dépasse le seuil (vue3d/hub_faces, FA1–FA7). Les faces rendues ont la
    même forme que celles de `face_sous` (numéros du fichier, coins, normale
    sortante MO9) : l'interface les range avec les autres. La peau d'une
    pièce est calculée au premier appel puis gardée (le maillage d'un onglet
    ne change pas). La propagation ne passe jamais d'une pièce à l'autre.
================================================================================
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from vtkmodules.util import numpy_support
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData, vtkUnstructuredGrid
from vtkmodules.vtkFiltersGeometry import vtkDataSetSurfaceFilter
from vtkmodules.vtkRenderingCore import (
    vtkActor, vtkCellPicker, vtkPolyDataMapper, vtkRenderer,
)

from coeur.hub_langue import tr
from vue3d import hub_faces
from vue3d.hub_maillage import GENRES, Maillage, lire_modele
from vue3d.hub_vue3d import COULEURS_PIECES as COULEURS_PIECES_VUE
from vue3d.hub_vue3d import ID_ELEMENT, ID_NOEUD, ErreurVue3D, Vue3D

__version__ = "1.3"

# MO2 : couleurs des pièces (cycle de 10, couleurs claires et distinctes,
# lisibles sur le fond sombre de la vue).
COULEURS_PIECES = COULEURS_PIECES_VUE   # P20 de hub_vue3d : mêmes couleurs avant et après calcul
# MO5 : couleurs des groupes de nœuds (autre cycle, pour ne pas confondre).
COULEURS_GROUPES = [
    (1.0, 0.95, 0.2), (0.2, 1.0, 0.95), (1.0, 0.3, 1.0), (1.0, 1.0, 1.0),
    (0.3, 1.0, 0.3), (1.0, 0.6, 0.1),
]
COULEUR_ARETES = (0.12, 0.12, 0.12)
TAILLE_POINTS = 7
# MO10 : sélection à la souris (nœuds en rouge, faces en magenta : couleurs
# absentes du cycle des pièces, pour rester visibles sur toutes).
COULEUR_CHOIX_NOEUDS = (1.0, 0.15, 0.15)
COULEUR_CHOIX_FACES = (0.95, 0.1, 0.85)
OPACITE_CHOIX_FACES = 0.9
TAILLE_CHOIX = 9


def couleur_hex(rgb: tuple[float, float, float]) -> str:
    """(0.36, 0.60, 0.85) -> « #5c99d9 », pour les pastilles de l'interface."""
    return "#" + "".join(f"{int(round(c * 255)):02x}" for c in rgb)


class _PieceModele:
    """Acteur d'une pièce du modèle (MO2)."""

    def __init__(self, numero: int, grille: vtkUnstructuredGrid, couleur, renderer: vtkRenderer) -> None:
        self.numero = numero
        self.grille = grille
        self.couleur = couleur
        self.visible = True
        self.peau: hub_faces.Peau | None = None          # MO11 : calculée au premier usage
        self.surface = vtkDataSetSurfaceFilter()
        self.surface.SetInputData(grille)
        self.surface.Update()
        self.mapper = vtkPolyDataMapper()
        self.mapper.SetInputData(self.surface.GetOutput())
        self.mapper.ScalarVisibilityOff()
        self.acteur = vtkActor()
        self.acteur.SetMapper(self.mapper)
        proprietes = self.acteur.GetProperty()
        proprietes.SetColor(*couleur)
        proprietes.SetEdgeColor(*COULEUR_ARETES)
        renderer.AddActor(self.acteur)


class _GroupeModele:
    """Points d'un groupe de nœuds (MO5)."""

    def __init__(self, numero: int, points: vtkPolyData, couleur, renderer: vtkRenderer) -> None:
        self.numero = numero
        self.couleur = couleur
        self.visible = False
        self.mapper = vtkPolyDataMapper()
        self.mapper.SetInputData(points)
        self.mapper.ScalarVisibilityOff()
        self.acteur = vtkActor()
        self.acteur.SetMapper(self.mapper)
        proprietes = self.acteur.GetProperty()
        proprietes.SetColor(*couleur)
        proprietes.SetPointSize(TAILLE_POINTS)
        proprietes.RenderPointsAsSpheresOn()
        self.acteur.VisibilityOff()
        renderer.AddActor(self.acteur)


class VueModele(Vue3D):
    """Vue 3D d'un modèle .rad ou .inp.

    Usage :
        vue = VueModele()
        vue.ouvrir("…/modele/bille_0000.rad")
        vue.montrer_groupe(1, True); vue.regler_aretes(True)
        vue.mettre_a_jour()
    """

    def __init__(self, hors_ecran: bool = True, fenetre=None, incrustations: bool = False) -> None:
        super().__init__(hors_ecran=hors_ecran, fenetre=fenetre, incrustations=incrustations)
        self.maillage: Maillage | None = None
        self.pieces_modele: dict[int, _PieceModele] = {}
        self.groupes_modele: dict[int, _GroupeModele] = {}
        self.aretes = True
        self.ecartes = 0                 # MO4 : éléments non affichés
        self.selection: dict | None = None
        self._rangs_noeuds: dict[int, int] | None = None     # numéro -> rang (MO7, MO10)
        self._points: vtkPoints | None = None
        self._acteurs_choix: list[vtkActor] = []

    # --- ouverture --------------------------------------------------------------

    def ouvrir(self, chemin: str | Path) -> None:
        """Lit le modèle et construit les acteurs (une fois pour toutes).

        Raises:
            ErreurMaillage : fichier illisible (hub_maillage).
        """
        chemin = Path(chemin)
        maillage = lire_modele(chemin)
        self._vider()
        self.chemin = chemin
        self.maillage = maillage
        rangs = maillage.rangs()
        points = vtkPoints()
        points.SetData(numpy_support.numpy_to_vtk(np.ascontiguousarray(maillage.coordonnees), deep=True))
        self._points, self._rangs_noeuds = points, rangs
        ids_noeuds = numpy_support.numpy_to_vtk(maillage.ids.astype(np.int64), deep=True)
        ids_noeuds.SetName(ID_NOEUD)
        blocs_par_piece: dict[int, list] = {}
        for bloc in maillage.blocs:
            blocs_par_piece.setdefault(bloc.piece, []).append(bloc)
        self.ecartes = 0
        for rang, numero in enumerate(sorted(maillage.pieces)):
            grille = vtkUnstructuredGrid()
            grille.SetPoints(points)                                   # MO3
            grille.GetPointData().AddArray(ids_noeuds)
            types, connectivites, numeros = [], [], []
            for bloc in blocs_par_piece.get(numero, []):
                connectivite, gardes, ecartes = maillage.connectivite(bloc, rangs)
                self.ecartes += ecartes
                if not len(gardes):
                    continue
                types.append(np.full(len(gardes), GENRES[bloc.genre][0], dtype=np.uint8))
                connectivites.append(connectivite)
                numeros.append(gardes)
            if types:
                _remplir(grille, types, connectivites, numeros)
            couleur = COULEURS_PIECES[rang % len(COULEURS_PIECES)]
            self.pieces_modele[numero] = _PieceModele(numero, grille, couleur, self.renderer)
        if self.ecartes:
            maillage.avertir(tr("{nombre} élément(s) citent un nœud absent : non affichés.")
                             .format(nombre=self.ecartes))
        for rang, (numero, groupe) in enumerate(sorted(maillage.groupes.items())):
            if not groupe.lu:
                continue
            gardes = [rangs[n] for n in groupe.noeuds if n in rangs]
            poly = vtkPolyData()
            poly.SetPoints(points)
            sommets = vtkCellArray()
            for indice in gardes:
                sommets.InsertNextCell(1)
                sommets.InsertCellPoint(indice)
            poly.SetVerts(sommets)
            couleur = COULEURS_GROUPES[rang % len(COULEURS_GROUPES)]
            self.groupes_modele[numero] = _GroupeModele(numero, poly, couleur, self.renderer)
        self.titre = maillage.titre or chemin.name
        self.mettre_a_jour()
        self.orienter("iso")             # vue d'ensemble, recadrée (P19)

    def _vider(self) -> None:
        for objet in list(self.pieces_modele.values()) + list(self.groupes_modele.values()):
            self.renderer.RemoveActor(objet.acteur)
        self.pieces_modele, self.groupes_modele = {}, {}
        self.selection = None
        self.montrer_choix((), ())

    # --- réglages (MO6) ---------------------------------------------------------

    def montrer_piece(self, numero, visible: bool) -> None:  # type: ignore[override]
        """Montre ou cache une pièce (par son NUMÉRO, pas son nom)."""
        if int(numero) in self.pieces_modele:
            self.pieces_modele[int(numero)].visible = bool(visible)

    def montrer_groupe(self, numero: int, visible: bool) -> None:
        """Montre ou cache les points d'un groupe de nœuds (MO5).

        Raises:
            ErreurVue3D : groupe inconnu ou de type non lu.
        """
        if int(numero) not in self.groupes_modele:
            raise ErreurVue3D(tr("Le groupe {numero} ne peut pas être montré (type non lu).")
                              .format(numero=numero))
        self.groupes_modele[int(numero)].visible = bool(visible)

    def regler_aretes(self, visibles: bool) -> None:
        """Arêtes des éléments dessinées ou non."""
        self.aretes = bool(visibles)

    def couleur_piece(self, numero: int) -> str:
        """Couleur de la pièce, en « #rrggbb » (MO2)."""
        return couleur_hex(self.pieces_modele[int(numero)].couleur)

    def couleur_groupe(self, numero: int) -> str:
        """Couleur des points du groupe, en « #rrggbb »."""
        return couleur_hex(self.groupes_modele[int(numero)].couleur)

    def mettre_a_jour(self) -> None:
        """Applique les réglages aux acteurs (aucune relecture, MO6)."""
        for piece in self.pieces_modele.values():
            piece.acteur.SetVisibility(piece.visible)
            piece.acteur.GetProperty().SetEdgeVisibility(self.aretes)
        for groupe in self.groupes_modele.values():
            groupe.acteur.SetVisibility(groupe.visible)
        self.placer_reperes()
        self._incruster()

    def _incruster(self) -> None:
        """Titre du modèle seul : pas de barre d'échelle, pas de temps."""
        if self.barre is not None:
            self.barre.VisibilityOff()
        if self.texte is not None:
            self.texte.SetInput(self.titre)
            self.texte.SetVisibility(bool(self.montrer_incrustations))

    def placer_reperes(self) -> None:
        """Repère de l'élément cliqué (même étiquette que la sonde)."""
        montrer = bool(self.selection and self.selection.get("position"))
        if montrer or "sonde" in self._reperes:
            repere = self._repere("sonde")
            repere.SetVisibility(montrer)
            if montrer:
                repere.SetAttachmentPoint(*self.selection["position"])
                repere.SetCaption(texte_selection(self.selection))

    # --- clic -------------------------------------------------------------------

    def sonder(self, x: float, y: float) -> dict | None:
        """Ce qu'il y a sous le point (x, y) (pixels VTK, origine en bas à
        gauche) : pièce, élément, nœud le plus proche. None si rien.
        La sélection est gardée et repérée dans la vue."""
        capteur = vtkCellPicker()
        capteur.SetTolerance(0.0005)
        capteur.PickFromListOn()
        for piece in self.pieces_modele.values():
            if piece.visible:
                capteur.AddPickList(piece.acteur)
        if not capteur.Pick(float(x), float(y), 0.0, self.renderer):
            return None
        piece = next((p for p in self.pieces_modele.values() if p.acteur is capteur.GetActor()), None)
        cellule = capteur.GetCellId()
        if piece is None or cellule < 0:
            return None
        surface = piece.mapper.GetInput()
        position = np.array(capteur.GetPickPosition())
        element = int(surface.GetCellData().GetArray(ID_ELEMENT).GetTuple1(cellule))
        sommets = surface.GetCell(cellule).GetPointIds()
        proche = min(range(sommets.GetNumberOfIds()), key=lambda i: float(np.sum(
            (np.array(surface.GetPoint(sommets.GetId(i))) - position) ** 2)))
        indice = sommets.GetId(proche)
        noeud = int(surface.GetPointData().GetArray(ID_NOEUD).GetTuple1(indice))
        return self.selectionner(piece.numero, element, noeud, list(surface.GetPoint(indice)))

    def selectionner(self, piece: int, element: int | None, noeud: int | None = None,
                     position: list[float] | None = None) -> dict:
        """Garde une sélection et rend sa description (aussi sans clic, pour
        les tests et pour une recherche par numéro)."""
        info = self.maillage.pieces[int(piece)] if self.maillage else None
        carte = ""
        if self.maillage is not None and element is not None:
            carte = next((b.carte for b in self.maillage.blocs
                          if b.piece == int(piece) and element in b.numeros), "")
        self.selection = {
            "piece": int(piece),
            "nom_piece": info.nom if info else "",
            "propriete": info.propriete if info else 0,
            "nom_propriete": info.nom_propriete if info else "",
            "materiau": info.materiau if info else 0,
            "nom_materiau": info.nom_materiau if info else "",
            "loi": info.loi if info else "",
            "element": element,
            "carte": carte,
            "noeud": noeud,
            "position": position,
        }
        self.placer_reperes()
        return self.selection

    def effacer_selection(self) -> None:
        """Retire la sélection et son repère."""
        self.selection = None
        self.placer_reperes()

    # --- sélection à la souris (MO7–MO10) ---------------------------------------------

    def projeter(self, rangs: np.ndarray) -> np.ndarray:
        """Coordonnées écran (pixels VTK, origine en bas à gauche) des nœuds de
        rangs `rangs` : tableau (n, 2). Hors du champ de la caméra : NaN."""
        largeur, hauteur = self.renderer.GetSize()
        if not len(rangs) or not largeur or not hauteur:
            return np.full((len(rangs), 2), np.nan)
        x0, y0 = self.renderer.GetOrigin()
        camera = self.renderer.GetActiveCamera()
        matrice = camera.GetCompositeProjectionTransformMatrix(self.renderer.GetTiledAspectRatio(), -1, 1)
        m = np.array([[matrice.GetElement(i, j) for j in range(4)] for i in range(4)])
        xyz = np.asarray(self.maillage.coordonnees, dtype=float)[rangs]
        homogenes = np.c_[xyz, np.ones(len(xyz))] @ m.T
        w = homogenes[:, 3]
        with np.errstate(divide="ignore", invalid="ignore"):
            ndc = homogenes[:, :2] / w[:, None]
        ndc[w <= 0] = np.nan                       # derrière la caméra
        return np.c_[x0 + (ndc[:, 0] + 1) * largeur / 2, y0 + (ndc[:, 1] + 1) * hauteur / 2]

    def _rangs_visibles(self) -> np.ndarray:
        """Rangs des nœuds cités par les éléments des pièces visibles."""
        morceaux = []
        for piece in self.pieces_modele.values():
            if piece.visible and piece.grille.GetNumberOfCells():
                connectivite = piece.grille.GetCells().GetConnectivityArray()
                morceaux.append(numpy_support.vtk_to_numpy(connectivite))
        return np.unique(np.concatenate(morceaux)) if morceaux else np.zeros(0, dtype=np.int64)

    def noeuds_dans_cadre(self, x0: float, y0: float, x1: float, y1: float) -> set[int]:
        """Numéros des nœuds des pièces visibles dont la projection tombe dans
        le cadre (pixels VTK, coins dans n'importe quel ordre). Le cadre
        traverse le modèle (MO7)."""
        if self.maillage is None:
            return set()
        rangs = self._rangs_visibles()
        ecran = self.projeter(rangs)
        xa, xb = sorted((float(x0), float(x1)))
        ya, yb = sorted((float(y0), float(y1)))
        with np.errstate(invalid="ignore"):
            dedans = ((ecran[:, 0] >= xa) & (ecran[:, 0] <= xb)
                      & (ecran[:, 1] >= ya) & (ecran[:, 1] <= yb))
        return {int(n) for n in np.asarray(self.maillage.ids)[rangs[dedans]]}

    def face_sous(self, x: float, y: float) -> dict | None:
        """Face extérieure sous le pixel (x, y) (MO8, MO9) : {"piece",
        "element", "noeuds"} (numéros du fichier, 3 ou 4, normale sortante),
        ou None (rien touché, ou une barre)."""
        capteur = vtkCellPicker()
        capteur.SetTolerance(0.0005)
        capteur.PickFromListOn()
        for piece in self.pieces_modele.values():
            if piece.visible:
                capteur.AddPickList(piece.acteur)
        if not capteur.Pick(float(x), float(y), 0.0, self.renderer):
            return None
        piece = next((p for p in self.pieces_modele.values() if p.acteur is capteur.GetActor()), None)
        if piece is None or capteur.GetCellId() < 0:
            return None
        surface = piece.mapper.GetInput()
        element = int(surface.GetCellData().GetArray(ID_ELEMENT).GetTuple1(capteur.GetCellId()))
        noeuds = self.face_d_element(piece.numero, element, capteur.GetPickPosition())
        if noeuds is None:
            return None
        return {"piece": piece.numero, "element": element, "noeuds": noeuds}

    def face_d_element(self, piece: int, element: int, position) -> tuple[int, ...] | None:
        """Face de l'élément `element` de la pièce `piece` la plus proche du
        point `position` (MO8), orientée (MO9). None pour une barre ou un
        élément inconnu. Séparée de `face_sous` pour être vérifiée sans clic."""
        grille = self.pieces_modele[int(piece)].grille
        numeros = numpy_support.vtk_to_numpy(grille.GetCellData().GetArray(ID_ELEMENT))
        trouves = np.flatnonzero(numeros == int(element))
        if not len(trouves):
            return None
        cellule = grille.GetCell(int(trouves[0]))
        xyz = np.asarray(self.maillage.coordonnees, dtype=float)
        position = np.asarray(position, dtype=float)
        dimension = cellule.GetCellDimension()
        if dimension == 2:
            return tuple(self._numeros(_coins(cellule)))
        if dimension != 3:
            return None
        tous = [cellule.GetPointId(i) for i in range(cellule.GetNumberOfPoints())]
        centre_element = xyz[tous].mean(axis=0)
        meilleure, cle_meilleure = None, None
        for rang in range(cellule.GetNumberOfFaces()):
            coins = _coins(cellule.GetFace(rang))
            sommets = xyz[coins]
            centre = sommets.mean(axis=0)
            normale = _normale(sommets)
            longueur = float(np.linalg.norm(normale))
            if longueur == 0:
                continue
            normale /= longueur
            cle = (abs(float(np.dot(position - centre, normale))),
                   float(np.linalg.norm(position - centre)))
            if cle_meilleure is None or cle < cle_meilleure:
                if float(np.dot(normale, centre - centre_element)) < 0:      # MO9 : sortante
                    coins = coins[::-1]
                meilleure, cle_meilleure = coins, cle
        return None if meilleure is None else tuple(self._numeros(meilleure))

    def peau(self, piece: int) -> hub_faces.Peau:
        """Peau de la pièce `piece` (FA2, FA3), calculée une fois (MO11)."""
        objet = self.pieces_modele[int(piece)]
        if objet.peau is None:
            grille = objet.grille
            if grille.GetNumberOfCells():
                cellules = grille.GetCells()
                types = _types_de_cellules(grille)
                objet.peau = hub_faces.construire_peau(
                    numpy_support.vtk_to_numpy(types),
                    numpy_support.vtk_to_numpy(cellules.GetOffsetsArray()),
                    numpy_support.vtk_to_numpy(cellules.GetConnectivityArray()),
                    self.maillage.coordonnees)
            else:
                objet.peau = hub_faces.construire_peau(
                    np.zeros(0), np.zeros(1), np.zeros(0), self.maillage.coordonnees)
        return objet.peau

    def faces_par_angle(self, piece: int, noeuds_face, angle_deg: float = hub_faces.ANGLE_PAR_DEFAUT
                        ) -> list[tuple[int, ...]]:
        """Faces de la peau de `piece` qui continuent la face `noeuds_face`
        (numéros du fichier, dans n'importe quel ordre) sans franchir d'arête
        de plus de `angle_deg` degrés (MO11). La face de départ vient en
        premier. Liste vide si la face n'est pas sur la peau de la pièce."""
        if self.maillage is None or int(piece) not in self.pieces_modele:
            return []
        rangs = self._rangs_noeuds or {}
        if not all(int(n) in rangs for n in noeuds_face):
            return []
        peau = self.peau(piece)
        depart = peau.trouver(rangs[int(n)] for n in noeuds_face)
        if depart is None:
            return []
        return [tuple(self._numeros(list(peau.coins(int(i)))))
                for i in hub_faces.propager(peau, depart, angle_deg)]

    def face_entiere_sous(self, x: float, y: float, angle_deg: float = hub_faces.ANGLE_PAR_DEFAUT
                          ) -> dict | None:
        """Face sous le pixel (MO8) étendue par l'angle (MO11) : {"piece",
        "element", "depart", "faces"} ; None si rien n'est touché."""
        face = self.face_sous(x, y)
        if face is None:
            return None
        faces = self.faces_par_angle(face["piece"], face["noeuds"], angle_deg) or [face["noeuds"]]
        return {"piece": face["piece"], "element": face["element"], "depart": face["noeuds"],
                "faces": faces}

    def _numeros(self, rangs: list[int]) -> list[int]:
        ids = np.asarray(self.maillage.ids)
        return [int(ids[r]) for r in rangs]

    def montrer_choix(self, noeuds, faces) -> None:
        """Dessine les nœuds et faces choisis (MO10). `noeuds` : numéros du
        fichier ; `faces` : suites de numéros. Vide : efface le repérage."""
        for acteur in self._acteurs_choix:
            self.renderer.RemoveActor(acteur)
        self._acteurs_choix = []
        if self._points is None or self._rangs_noeuds is None:
            return
        rangs = self._rangs_noeuds
        gardes = [rangs[int(n)] for n in noeuds if int(n) in rangs]
        if gardes:
            poly = vtkPolyData()
            poly.SetPoints(self._points)
            sommets = vtkCellArray()
            for indice in gardes:
                sommets.InsertNextCell(1)
                sommets.InsertCellPoint(indice)
            poly.SetVerts(sommets)
            acteur = self._acteur_choix(poly)
            acteur.GetProperty().SetColor(*COULEUR_CHOIX_NOEUDS)
            acteur.GetProperty().SetPointSize(TAILLE_CHOIX)
            acteur.GetProperty().RenderPointsAsSpheresOn()
        polygones = vtkCellArray()
        for face in faces:
            if all(int(n) in rangs for n in face):
                polygones.InsertNextCell(len(face))
                for n in face:
                    polygones.InsertCellPoint(rangs[int(n)])
        if polygones.GetNumberOfCells():
            poly = vtkPolyData()
            poly.SetPoints(self._points)
            poly.SetPolys(polygones)
            acteur = self._acteur_choix(poly)
            acteur.GetProperty().SetColor(*COULEUR_CHOIX_FACES)
            acteur.GetProperty().SetOpacity(OPACITE_CHOIX_FACES)

    def _acteur_choix(self, poly: vtkPolyData) -> vtkActor:
        mapper = vtkPolyDataMapper()
        mapper.SetInputData(poly)
        mapper.ScalarVisibilityOff()
        # Par-dessus les faces des pièces qu'il recouvre exactement.
        mapper.SetResolveCoincidentTopologyToPolygonOffset()
        mapper.SetRelativeCoincidentTopologyPolygonOffsetParameters(-2, -2)
        acteur = vtkActor()
        acteur.SetMapper(mapper)
        acteur.PickableOff()
        self.renderer.AddActor(acteur)
        self._acteurs_choix.append(acteur)
        return acteur

    # --- état -------------------------------------------------------------------

    def resume(self) -> dict:
        """État de la vue, en données simples pour l'interface."""
        m = self.maillage
        if m is None:
            return {"fichier": "", "pieces": [], "groupes": []}
        return {
            "fichier": str(self.chemin),
            "format": m.format,
            "titre": m.titre,
            "noeuds": m.nombre_noeuds,
            "elements": m.nombre_elements,
            "par_carte": m.elements_par_genre(),
            "pieces": [{
                "numero": p.numero, "nom": p.nom, "elements": p.elements,
                "propriete": p.propriete, "nom_propriete": p.nom_propriete,
                "materiau": p.materiau, "nom_materiau": p.nom_materiau, "loi": p.loi,
                "visible": self.pieces_modele[p.numero].visible if p.numero in self.pieces_modele else False,
            } for p in sorted(m.pieces.values(), key=lambda p: p.numero)],
            "groupes": [{
                "numero": g.numero, "nom": g.nom, "genre": g.genre, "noeuds": len(g.noeuds),
                "lu": g.numero in self.groupes_modele,
                "visible": self.groupes_modele[g.numero].visible if g.numero in self.groupes_modele else False,
            } for g in sorted(m.groupes.values(), key=lambda g: g.numero)],
            "ignorees": dict(m.ignorees),
            "avertissements": list(m.avertissements),
            "aretes": self.aretes,
            "selection": self.selection,
        }


def _remplir(grille: vtkUnstructuredGrid, types: list, connectivites: list, numeros: list) -> None:
    """Pose les cellules d'une pièce d'un seul coup (tableaux numpy), avec
    leurs numéros Element_ID (MO3)."""
    tous_types = np.concatenate(types)
    morceaux = [c.reshape(-1) for c in connectivites]
    tailles = np.concatenate([np.full(len(c), c.shape[1], dtype=np.int64) for c in connectivites])
    decalages = np.zeros(len(tailles) + 1, dtype=np.int64)
    np.cumsum(tailles, out=decalages[1:])
    cellules = vtkCellArray()
    cellules.SetData(numpy_support.numpy_to_vtk(decalages, deep=True),
                     numpy_support.numpy_to_vtk(np.concatenate(morceaux).astype(np.int64), deep=True))
    grille.SetCells(numpy_support.numpy_to_vtk(tous_types, deep=True), cellules)
    ids = numpy_support.numpy_to_vtk(np.concatenate(numeros).astype(np.int64), deep=True)
    ids.SetName(ID_ELEMENT)
    grille.GetCellData().AddArray(ids)


def _types_de_cellules(grille: vtkUnstructuredGrid):
    """Tableau VTK des types de cellules : GetCellTypes() sans argument depuis
    VTK 9.6 (GetCellTypesArray y est déprécié) ; avant, GetCellTypesArray()."""
    try:
        types = grille.GetCellTypes()
    except TypeError:                       # VTK < 9.6 : GetCellTypes(vtkCellTypes)
        types = None
    return types if hasattr(types, "GetNumberOfTuples") else grille.GetCellTypesArray()


def _coins(cellule) -> list[int]:
    """Rangs des nœuds de COIN d'une face ou d'une coque (MO8) : les 3 ou 4
    premiers, ceux d'un élément quadratique venant ensuite (ordre VTK)."""
    nombre = 3 if cellule.GetCellType() in (5, 22) else 4      # triangle, triangle quadratique
    nombre = min(nombre, cellule.GetNumberOfPoints())
    return [cellule.GetPointId(i) for i in range(nombre)]


def _normale(sommets: np.ndarray) -> np.ndarray:
    """Normale (non unitaire) d'un polygone par la méthode de Newell : juste
    aussi pour un quadrangle gauche."""
    suivants = np.roll(sommets, -1, axis=0)
    return np.array([
        np.sum((sommets[:, 1] - suivants[:, 1]) * (sommets[:, 2] + suivants[:, 2])),
        np.sum((sommets[:, 2] - suivants[:, 2]) * (sommets[:, 0] + suivants[:, 0])),
        np.sum((sommets[:, 0] - suivants[:, 0]) * (sommets[:, 1] + suivants[:, 1])),
    ])


def texte_selection(selection: dict) -> str:
    """Texte court du repère d'une sélection (deux lignes)."""
    lignes = [tr("Pièce {numero} {nom}").format(numero=selection["piece"], nom=selection["nom_piece"]).strip()]
    details = []
    if selection.get("element") is not None:
        details.append(tr("élément {numero}").format(numero=selection["element"]))
    if selection.get("noeud") is not None:
        details.append(tr("nœud {numero}").format(numero=selection["noeud"]))
    if details:
        lignes.append(" · ".join(details))
    return "\n".join(lignes)
