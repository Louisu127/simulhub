# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_vue_geometrie.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.8 (2026-12-24, repères locaux dessinés, VG15) ; 1.7 (2026-12-22, M9 : piquage indexé, entités cachées, cadrage du choix, caméra gardée, VG11–VG14) ; 1.6 (2026-12-21, rotations RBODY) ; 1.5 (coupe et édition volumique) ; 1.4 (2026-12-20 : points CAO montrés et choisis, références, VG10) ; 1.3 (2026-12-19 : arête sous le clic et arête montrée, VG9, lot M6b) ; 1.2 (2026-12-19 : quadrangles de peau des hexas, VG8, lot M6a) ; 1.1 (2026-12-19 : maillage montré en fil de fer sur la géométrie, VG7, lot M3) ; 1.0 (2026-12-19 : chantier mailleur, lot M1, VG1–VG6)
================================================================================

ROLE DU MODULE
--------------
Afficher une GÉOMÉTRIE CAO (mailleur/hub_geometrie.Geometrie) dans une vue
VTK : une couleur par pièce, les arêtes CAO en traits, et dire quelle FACE
CAO est sous un clic. C'est la moitié « géométrie » de PrePoMax : on clique
une face entière, jamais des nœuds.

VueGeometrie HÉRITE de Vue3D (hub_vue3d) la fenêtre, la caméra (recadrer,
orienter) et la capture (capture, png), comme VueModele (hub_modele). Les
fonctions propres aux résultats ne sont pas appelées par son interface
(bureau/hub_gui_geometrie).

PLACE DANS L'ARCHITECTURE
-------------------------
    mailleur/hub_geometrie.py     données de la géométrie (sans VTK)
    vue3d/hub_vue_geometrie.py    CE MODULE : objets VTK, couleurs, clic
    bureau/hub_gui_geometrie.py   onglet de la page Modèle pour un fichier CAO

INVARIANTS
----------
VG1 Lecture seule : rien n'est écrit (la capture PNG passe par l'interface,
    comme pour la vue du modèle, GM2).
VG2 Une pièce = un acteur de faces + un acteur d'arêtes, couleur tirée de
    COULEURS_PIECES dans l'ordre des numéros de pièce (MO2 de hub_modele :
    mêmes couleurs que la vue du maillage). Une face commune à deux pièces
    est dessinée avec la première (GT4).
VG3 Chaque triangle affiché porte le numéro de SA face CAO dans le tableau
    de cellules FACE_ID (GT3) ; le lissage des normales (vtkPolyDataNormals)
    garde ce tableau et l'ordre des triangles : un clic rend donc une face.
VG4 `face_sous` ne regarde que les pièces visibles ; il rend le numéro de
    face, la pièce et le point touché, ou None.
VG5 Repérage : `montrer_faces` dessine des faces par-dessus leur pièce
    (couleur COULEUR_CHOIX), `montrer_survol` une face survolée (couleur
    plus claire). Ce sont des affichages ; ce qui est choisi est gardé par
    l'interface.
VG6 Réglages d'affichage (pièce montrée, arêtes) : aucun recalcul, un rendu
    suffit.
VG7 (1.1) MAILLAGE : `montrer_maillage` dessine les arêtes des triangles de
    peau du maillage (hub_maillage_cao) en fil de fer PAR-DESSUS la
    géométrie, qui reste cliquable : le choix des faces marche pareil, avec
    ou sans maillage montré. Les arêtes d'une pièce cachée sont cachées.
VG8 (1.2) La peau mêle triangles et quadrangles (hexas, MC14) : chaque
    facette est dessinée telle quelle, un quadrangle n'est pas coupé en deux
    (sa diagonale serait une fausse arête du maillage).
VG9 (1.3) ARÊTE : `arete_sous` rend l'arête de la face cliquée la plus
    proche du point cliqué (GT10) : on vise une arête en cliquant tout
    près d'elle, sans viser un trait d'un pixel. `montrer_arete` la dessine
    en trait épais (axe de révolution choisi).
VG10 (1.4) POINTS CAO : `sommet_sous` rend le sommet le plus proche du
    point touché sur la face cliquée, s'il est à moins de RAYON_SOMMET_PX
    pixels à l'écran (une face cachée ne peut donc pas donner son sommet) ;
    `montrer_sommets` dessine tous les sommets en petits points (mode
    Points), `montrer_points` des points choisis (gros, COULEUR_CHOIX) et
    `montrer_references` les points de référence (losanges orange).
VG11 (1.7) PIQUAGE INDEXÉ : un capteur et des localisateurs VTK gardés tant
    que les acteurs ne changent pas. Même entité que le parcours complet,
    sauf à moins d'un demi-pixel d'une arête, et sur les pyramides, où le
    parcours complet de VTK rendait souvent un élément caché derrière. Un
    localisateur n'est construit qu'au premier rayon qui traverse sa pièce.
VG12 (1.7) CACHÉ = NI MONTRÉ NI DÉSIGNÉ : sommets, points et faces d'une pièce
    cachée ne sont pas dessinés et ne peuvent pas être pris à la souris. Une
    entité partagée reste visible si l'une de ses pièces l'est.
VG13 (1.7) CADRER : `cadrer` vise des points donnés sans tourner la caméra.
    Relire une géométrie de même encombrement garde la caméra.
VG14 (1.7) `style_souris` : rotation à gauche, déplacement au milieu, zoom à
    droite ou à la molette. Les raccourcis clavier internes de VTK sont
    coupés : « w » passait tout en fil de fer, « a » faisait glisser les pièces.
VG15 (1.8) TRIÈDRES : `montrer_triedres` dessine les repères locaux, à part des
    symboles : changer de ligne ou d'arbre ne les efface pas. Ils passent
    devant les pièces et ignorent la coupe, car leur origine est souvent sur
    une arête ou dans la matière. Ils ne se prennent pas à la souris.
================================================================================
"""

from __future__ import annotations

import numpy as np
from vtkmodules.util import numpy_support
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
from vtkmodules.vtkFiltersCore import vtkPolyDataNormals
from vtkmodules.vtkInteractionStyle import vtkInteractorStyleTrackballCamera
from vtkmodules.vtkRenderingCore import vtkActor, vtkPolyDataMapper, vtkTextActor

from coeur.hub_langue import tr
from mailleur.hub_geometrie import Geometrie, libelle_genre
from vue3d.hub_edition_cao import AXES, ROLES, CapteurIndexe, Volumes, symboles
from vue3d.hub_vue3d import COULEURS_PIECES, Vue3D

__version__ = "1.8"

FACE_ID = "Face_ID"                       # VG3
COULEUR_ARETES_CAO = (0.08, 0.08, 0.08)
EPAISSEUR_ARETES = 1.6
COULEUR_CHOIX = (0.95, 0.1, 0.85)          # même magenta que les faces choisies du modèle (MO10)
COULEUR_SURVOL = (1.0, 0.85, 0.3)
COULEUR_MAILLAGE = (0.92, 0.92, 0.95)       # VG7 : fil de fer clair sur les couleurs de pièces
RAYON_SOMMET_PX = 15                        # VG10
COULEUR_SOMMETS = (0.1, 0.1, 0.1)
COULEUR_REFERENCES = (1.0, 0.55, 0.0)


def _poly_facettes(points: vtkPoints, facettes: np.ndarray) -> vtkPolyData:
    """Polydonnée de triangles et quadrangles mêlés (VG8) : `facettes` (t, 4),
    -1 en 4e colonne pour un triangle (MC14 de hub_maillage_cao)."""
    facettes = np.asarray(facettes, dtype=np.int64).reshape(-1, 4)
    nombres = np.where(facettes[:, 3] < 0, 3, 4)
    decalages = np.concatenate([[0], np.cumsum(nombres)]).astype(np.int64)
    poly = vtkPolyData()
    poly.SetPoints(points)
    tableau = vtkCellArray()
    if len(facettes):
        tableau.SetData(numpy_support.numpy_to_vtk(decalages, deep=True),
                        numpy_support.numpy_to_vtk(np.ascontiguousarray(facettes[facettes >= 0]), deep=True))
    poly.SetPolys(tableau)
    return poly


def _poly(points: vtkPoints, cellules: np.ndarray, taille: int) -> vtkPolyData:
    """Polydonnée de triangles (taille 3) ou de segments (taille 2), en une fois."""
    poly = vtkPolyData()
    poly.SetPoints(points)
    tableau = vtkCellArray()
    if len(cellules):
        decalages = np.arange(0, (len(cellules) + 1) * taille, taille, dtype=np.int64)
        tableau.SetData(numpy_support.numpy_to_vtk(decalages, deep=True),
                        numpy_support.numpy_to_vtk(np.ascontiguousarray(cellules, dtype=np.int64).reshape(-1),
                                                   deep=True))
    if taille == 3:
        poly.SetPolys(tableau)
    else:
        poly.SetLines(tableau)
    return poly


class _PieceCAO:
    """Acteurs d'une pièce (VG2)."""

    def __init__(self, tag: int, nom: str, faces: vtkPolyData, aretes: vtkPolyData, couleur, renderer) -> None:
        self.tag, self.nom, self.couleur = tag, nom, couleur
        self.visible = True
        self.lissage = vtkPolyDataNormals()                   # VG3
        self.lissage.SetInputData(faces)
        self.lissage.SetFeatureAngle(35.0)
        self.lissage.SplittingOn()
        self.lissage.ConsistencyOff()                         # garde l'ordre des sommets
        self.lissage.Update()
        self.mapper = vtkPolyDataMapper()
        self.mapper.SetInputData(self.lissage.GetOutput())
        self.mapper.ScalarVisibilityOff()
        self.acteur = vtkActor()
        self.acteur.SetMapper(self.mapper)
        self.acteur.GetProperty().SetColor(*couleur)
        renderer.AddActor(self.acteur)
        mapper_aretes = vtkPolyDataMapper()
        mapper_aretes.SetInputData(aretes)
        mapper_aretes.ScalarVisibilityOff()
        mapper_aretes.SetResolveCoincidentTopologyToPolygonOffset()
        self.acteur_aretes = vtkActor()
        self.acteur_aretes.SetMapper(mapper_aretes)
        self.acteur_aretes.PickableOff()
        proprietes = self.acteur_aretes.GetProperty()
        proprietes.SetColor(*COULEUR_ARETES_CAO)
        proprietes.SetLineWidth(EPAISSEUR_ARETES)
        renderer.AddActor(self.acteur_aretes)


class VueGeometrie(Vue3D):
    """Vue 3D d'une géométrie CAO.

    Usage :
        vue = VueGeometrie()
        vue.ouvrir_geometrie(geometrie)       # mailleur.hub_geometrie.Geometrie
        vue.face_sous(x, y)                   # {"face", "piece", "position"} ou None
    """

    def __init__(self, hors_ecran: bool = True, fenetre=None, incrustations: bool = False) -> None:
        super().__init__(hors_ecran=hors_ecran, fenetre=fenetre, incrustations=incrustations)
        self.geometrie: Geometrie | None = None
        self.pieces_cao: dict[int, _PieceCAO] = {}
        self.aretes = True
        self.selection: dict | None = None
        self._points: vtkPoints | None = None
        self._acteurs_choix: dict[str, vtkActor] = {}
        self.mode_volume = False
        self.volumes = None
        self._choix_volume = ([], [])
        self._roles = []
        self._faces_montrees = []
        self._acteurs_maillage: dict[int, vtkActor] = {}         # VG7 : par pièce
        self._capteur = CapteurIndexe()                          # VG11
        self._sommets_montres = False
        self._points_montres: list[int] = []
        self._face_survolee: int | None = None
        self._triedres: list = []                                # VG15

    # --- ouverture --------------------------------------------------------------

    def ouvrir_geometrie(self, geometrie: Geometrie, titre: str = "") -> None:
        """Construit les acteurs (une fois pour toutes)."""
        camera = None                                            # VG13
        if self.geometrie is not None and all(np.allclose(a, b) for a, b in
                                              zip(self.geometrie.boite(), geometrie.boite())):
            c = self.renderer.GetActiveCamera()
            camera = c.GetPosition(), c.GetFocalPoint(), c.GetViewUp(), c.GetParallelScale()
        self._vider()
        self.geometrie = geometrie
        points = vtkPoints()
        points.SetData(numpy_support.numpy_to_vtk(np.ascontiguousarray(geometrie.points, dtype=float), deep=True))
        self._points = points
        piece_de_face = {tag: geometrie.piece_de_face(tag) for tag in geometrie.faces}
        pieces_triangles = np.array([piece_de_face.get(int(f), 0) for f in geometrie.faces_triangles],
                                    dtype=np.int64)
        for rang, tag in enumerate(sorted(geometrie.pieces)):
            piece = geometrie.pieces[tag]
            garder = pieces_triangles == tag
            faces = _poly(points, geometrie.triangles[garder], 3)
            ids = numpy_support.numpy_to_vtk(geometrie.faces_triangles[garder].astype(np.int64), deep=True)
            ids.SetName(FACE_ID)
            faces.GetCellData().AddArray(ids)
            aretes_piece = {a for f in piece.faces if f in geometrie.faces for a in geometrie.faces[f].aretes}
            garder_segments = np.isin(geometrie.aretes_segments, np.asarray(sorted(aretes_piece), dtype=np.int64))
            aretes = _poly(points, geometrie.segments[garder_segments], 2)
            couleur = COULEURS_PIECES[rang % len(COULEURS_PIECES)]
            self.pieces_cao[tag] = _PieceCAO(tag, piece.nom, faces, aretes, couleur, self.renderer)
        self.titre = titre or geometrie.source
        self.mettre_a_jour()
        if camera is None:
            self.orienter("iso")
            return
        c = self.renderer.GetActiveCamera()
        c.SetPosition(*camera[0])
        c.SetFocalPoint(*camera[1])
        c.SetViewUp(*camera[2])
        c.SetParallelScale(camera[3])
        self.renderer.ResetCameraClippingRange()

    def _vider(self) -> None:
        for piece in self.pieces_cao.values():
            self.renderer.RemoveActor(piece.acteur)
            self.renderer.RemoveActor(piece.acteur_aretes)
        self.pieces_cao = {}
        for acteur in self._acteurs_choix.values():
            self.renderer.RemoveActor(acteur)
        self._acteurs_choix = {}
        self.montrer_triedres(())
        self._capteur.vider()
        self._faces_montrees = []
        self._points_montres = []
        self._sommets_montres = False
        self._face_survolee = None
        self._roles = []
        self.montrer_maillage(None)
        self.selection = None

    # --- réglages (VG6) -----------------------------------------------------------

    def montrer_piece(self, tag, visible: bool) -> None:  # type: ignore[override]
        """Montre ou cache une pièce (par son numéro)."""
        if int(tag) in self.pieces_cao:
            self.pieces_cao[int(tag)].visible = bool(visible)

    def regler_aretes(self, visibles: bool) -> None:
        self.aretes = bool(visibles)

    def couleur_piece(self, tag: int) -> str:
        """Couleur de la pièce en « #rrggbb » (VG2)."""
        return "#" + "".join(f"{int(round(c * 255)):02x}" for c in self.pieces_cao[int(tag)].couleur)

    def mettre_a_jour(self) -> None:
        """Applique les réglages aux acteurs (aucun recalcul, VG6)."""
        for piece in self.pieces_cao.values():
            piece.acteur.SetVisibility(piece.visible and not self.mode_volume)
            piece.acteur_aretes.SetVisibility(piece.visible and self.aretes and not self.mode_volume)
        for tag, acteur in self._acteurs_maillage.items():        # VG7
            piece = self.pieces_cao.get(tag)
            acteur.SetVisibility(not self.mode_volume and (piece is None or piece.visible))
        if self.volumes:
            self.volumes.actualiser(self.mode_volume)
            self.volumes.montrer(*self._choix_volume)
        self._actualiser_surfaces()
        self._actualiser_points()
        self._decouper()
        self.placer_reperes()
        self._incruster()

    # --- visibilité (VG12) --------------------------------------------------------

    def face_visible(self, tag) -> bool:
        """Vrai si une des pièces de la face est montrée."""
        face = self.geometrie.faces.get(int(tag)) if self.geometrie is not None else None
        return face is not None and any(p in self.pieces_cao and self.pieces_cao[p].visible for p in face.pieces)

    def sommet_visible(self, tag) -> bool:
        """Vrai si une face visible porte ce sommet. Sans cette information
        (ancien cache de géométrie), le sommet est dit visible."""
        faces = self.geometrie.sommets_faces.get(int(tag)) if self.geometrie is not None else None
        return not faces or any(self.face_visible(f) for f in faces)

    def tout_visible(self) -> bool:
        return all(p.visible for p in self.pieces_cao.values())

    def _bornes(self):
        if self.geometrie is None:
            return [0.] * 6
        mini, maxi = self.geometrie.boite()
        return [v for paire in zip(mini, maxi) for v in paire]

    def _couper_acteur(self, acteur, plan):
        mapper = acteur.GetMapper()
        mapper.RemoveAllClippingPlanes()
        if plan is not None:
            mapper.AddClippingPlane(plan)

    def _decouper(self):
        plan = self._plan()
        for p in self.pieces_cao.values():
            self._couper_acteur(p.acteur, plan)
            self._couper_acteur(p.acteur_aretes, plan)
        for a in self._acteurs_maillage.values():
            self._couper_acteur(a, plan)
        for cle, a in self._acteurs_choix.items():
            self._couper_acteur(a, None if self.mode_volume and cle == "noeuds" else plan)

    def mode_maillage(self, actif):
        self.mode_volume = bool(actif and self.volumes)
        self.mettre_a_jour()

    def montrer_entites(self, noeuds, elements):
        self._choix_volume = (list(noeuds), list(elements))
        if self.volumes:
            self.volumes.montrer(*self._choix_volume)
            self._decouper()

    def entite_sous(self, x, y, noeud):
        if self.volumes and self.mode_volume:
            return self.volumes.sous(x, y, noeud)
        return None

    def effacer_symboles(self):
        self._roles = []
        for cle in list(self._acteurs_choix):
            if cle.startswith(("role_", "symbole_")):
                self.renderer.RemoveActor(self._acteurs_choix.pop(cle))

    def ajouter_symboles(self, points, directions, couleur, blocage=False, rotation=False):
        if not len(points):
            return
        mini, maxi = self.geometrie.boite()
        taille = max(float(np.linalg.norm(maxi - mini)) * .07, 1.e-10)
        acteur = symboles(points, directions, taille, couleur, blocage, rotation)
        self._couper_acteur(acteur, self._plan())
        self.renderer.AddActor(acteur)
        self._acteurs_choix[f"symbole_{len(self._acteurs_choix)}"] = acteur

    def montrer_triedres(self, triedres) -> None:
        """VG15 : remplace les trièdres montrés ; vide : efface.

        `triedres` : (origine, axes unitaires en lignes, nom, choisi). Le
        trièdre choisi est plus grand et porte son nom."""
        for acteur in self._triedres:
            self.renderer.RemoveViewProp(acteur)
        self._triedres = []
        if self.geometrie is None:
            return
        mini, maxi = self.geometrie.boite()
        diagonale = max(float(np.linalg.norm(maxi - mini)), 1.e-10)
        for origine, axes, nom, choisi in triedres:
            origine, taille = np.asarray(origine, dtype=float), diagonale * (.2 if choisi else .12)
            for lettre, axe, couleur in zip("XYZ", np.asarray(axes, dtype=float), AXES):
                fleche = symboles([origine], [axe], taille, couleur)
                # Toujours devant les pièces : décalage de profondeur maximal.
                fleche.GetMapper().SetResolveCoincidentTopologyToPolygonOffset()
                fleche.GetMapper().SetRelativeCoincidentTopologyPolygonOffsetParameters(0, -66000)
                self._ajouter_triedre(fleche)
                self._ajouter_triedre(self._texte_3d(lettre + "'", origine + axe * taille * 1.08, couleur))
            if choisi and nom:
                self._ajouter_triedre(self._texte_3d(
                    nom, origine - np.asarray(axes, dtype=float).sum(axis=0) * taille * .25, (1, 1, 1), centre=True))

    def _ajouter_triedre(self, acteur) -> None:
        self.renderer.AddViewProp(acteur)
        self._triedres.append(acteur)

    @staticmethod
    def _texte_3d(texte: str, point, couleur, centre: bool = False) -> vtkTextActor:
        """Texte de taille fixe accroché à un point du modèle, jamais caché ;
        `centre` : centré sur le point, sinon à sa droite."""
        acteur = vtkTextActor()
        acteur.SetInput(texte)
        acteur.GetPositionCoordinate().SetCoordinateSystemToWorld()
        acteur.GetPositionCoordinate().SetValue(*point)
        style = acteur.GetTextProperty()
        style.SetFontSize(16)
        style.BoldOn()
        style.SetColor(*couleur)
        if centre:
            style.SetJustificationToCentered()
            style.SetVerticalJustificationToCentered()
        style.SetBackgroundColor(.08, .08, .08)          # lisible sur les pièces comme sur le fond
        style.SetBackgroundOpacity(.75)
        acteur.PickableOff()
        return acteur

    def montrer_roles(self, roles):
        self.effacer_symboles()
        self._roles = roles
        self._actualiser_surfaces()

    def _actualiser_surfaces(self):
        self._dessiner("choix", [] if self._roles else self._faces_montrees, COULEUR_CHOIX,
                       .55 if self._acteurs_maillage else .95)      # le maillage reste lisible dessous
        for i, faces in enumerate(self._roles):
            self._dessiner(f"role_{i}", faces, ROLES[i % len(ROLES)], .85)

    def _incruster(self) -> None:
        if self.barre is not None:
            self.barre.VisibilityOff()
        if self.texte is not None:
            self.texte.SetInput(self.titre)
            self.texte.SetVisibility(bool(self.montrer_incrustations))

    def placer_reperes(self) -> None:
        """Étiquette de la face désignée (même repère que la sonde)."""
        montrer = bool(self.selection and self.selection.get("position") is not None
                       and self.face_visible(self.selection["face"]))
        if montrer or "sonde" in self._reperes:
            repere = self._repere("sonde")
            repere.SetVisibility(montrer)
            if montrer:
                repere.SetAttachmentPoint(*self.selection["position"])
                repere.SetCaption(texte_face(self.geometrie, self.selection["face"]))

    # --- clic (VG4) -----------------------------------------------------------------

    def face_sous(self, x: float, y: float) -> dict | None:
        """Face CAO sous le pixel (x, y) (pixels VTK, origine en bas à gauche) :
        {"face", "piece", "position"}, ou None."""
        capteur = self._capteur.viser(x, y, self.renderer,
                                      [p.acteur for p in self.pieces_cao.values() if p.visible])
        if capteur is None:
            return None
        piece = next((p for p in self.pieces_cao.values() if p.acteur is capteur.GetActor()), None)
        if piece is None or capteur.GetCellId() < 0:
            return None
        tableau = piece.mapper.GetInput().GetCellData().GetArray(FACE_ID)
        return {"face": int(tableau.GetValue(capteur.GetCellId())), "piece": piece.tag,
                "position": list(capteur.GetPickPosition())}

    def arete_sous(self, x: float, y: float) -> int | None:
        """Arête de la face sous le pixel la plus proche du point cliqué (VG9)."""
        touche = self.face_sous(x, y)
        if touche is None or self.geometrie is None:
            return None
        face = self.geometrie.faces.get(touche["face"])
        trouve = self.geometrie.arete_la_plus_proche(touche["position"], face.aretes if face else None)
        return None if trouve is None else trouve[0]

    def montrer_arete(self, tag: int | None) -> None:
        """Dessine l'arête `tag` en trait épais ; None efface (VG9)."""
        ancien = self._acteurs_choix.pop("arete", None)
        if ancien is not None:
            self.renderer.RemoveActor(ancien)
        if tag is None or self.geometrie is None or self._points is None:
            return
        segments = self.geometrie.segments[self.geometrie.aretes_segments == int(tag)]
        if not len(segments):
            return
        mapper = vtkPolyDataMapper()
        mapper.SetInputData(_poly(self._points, segments, 2))
        mapper.ScalarVisibilityOff()
        acteur = vtkActor()
        acteur.SetMapper(mapper)
        acteur.PickableOff()
        acteur.GetProperty().SetColor(*COULEUR_CHOIX)
        acteur.GetProperty().SetLineWidth(5)
        acteur.GetProperty().LightingOff()
        self.renderer.AddActor(acteur)
        self._acteurs_choix["arete"] = acteur
        self._couper_acteur(acteur, self._plan())

    def designer(self, face: int | None, position=None) -> dict | None:
        """Garde la face désignée (repère) ; None efface. Rend la sélection."""
        if face is None or self.geometrie is None or int(face) not in self.geometrie.faces:
            self.selection = None
        else:
            if position is None:                    # sans clic : milieu de ses triangles
                rangs = self.geometrie.triangles_de_faces([face])
                position = (self.geometrie.points[self.geometrie.triangles[rangs].reshape(-1)].mean(axis=0).tolist()
                            if len(rangs) else None)
            self.selection = {"face": int(face), "piece": self.geometrie.piece_de_face(face),
                              "position": position}
        self.placer_reperes()
        return self.selection

    # --- points CAO (VG10) ---------------------------------------------------------

    def _ecran(self, point) -> tuple[float, float]:
        self.renderer.SetWorldPoint(float(point[0]), float(point[1]), float(point[2]), 1.0)
        self.renderer.WorldToDisplay()
        x, y, _z = self.renderer.GetDisplayPoint()
        return x, y

    def sommet_sous(self, x: float, y: float, rayon_px: float = RAYON_SOMMET_PX) -> int | None:
        """Sommet CAO près du pixel (x, y), sur une face visible (VG10), ou None."""
        touche = self.face_sous(x, y)
        if touche is None or self.geometrie is None or not len(self.geometrie.sommets_tags):
            return None
        sommets = np.asarray(self.geometrie.sommets, dtype=float).reshape(-1, 3)
        # VG12 : seulement les sommets montrés ; un voisin caché peut être plus proche.
        distances = np.linalg.norm(sommets - np.asarray(touche["position"]), axis=1)
        if not self.tout_visible():
            distances[[not self.sommet_visible(t) for t in self.geometrie.sommets_tags]] = np.inf
        rang = int(np.argmin(distances))
        if not np.isfinite(distances[rang]):
            return None
        ex, ey = self._ecran(sommets[rang])
        if (ex - x) ** 2 + (ey - y) ** 2 > rayon_px ** 2:
            return None
        return int(self.geometrie.sommets_tags[rang])

    def _nuage(self, cle: str, points, couleur, taille: float) -> None:
        ancien = self._acteurs_choix.pop(cle, None)
        if ancien is not None:
            self.renderer.RemoveActor(ancien)
        points = np.asarray(points, dtype=float).reshape(-1, 3)
        if not len(points):
            return
        vtk_points = vtkPoints()
        vtk_points.SetData(numpy_support.numpy_to_vtk(np.ascontiguousarray(points), deep=True))
        poly = vtkPolyData()
        poly.SetPoints(vtk_points)
        cellules = vtkCellArray()
        decalages = np.arange(len(points) + 1, dtype=np.int64)
        cellules.SetData(numpy_support.numpy_to_vtk(decalages, deep=True),
                         numpy_support.numpy_to_vtk(np.arange(len(points), dtype=np.int64), deep=True))
        poly.SetVerts(cellules)
        mapper = vtkPolyDataMapper()
        mapper.SetInputData(poly)
        mapper.ScalarVisibilityOff()
        acteur = vtkActor()
        acteur.SetMapper(mapper)
        acteur.PickableOff()
        propriete = acteur.GetProperty()
        propriete.SetColor(*couleur)
        propriete.SetPointSize(taille)
        propriete.RenderPointsAsSpheresOn()
        propriete.LightingOff()
        self.renderer.AddActor(acteur)
        self._acteurs_choix[cle] = acteur
        self._couper_acteur(acteur, self._plan())

    def coordonnees_sommets(self, tags) -> np.ndarray:
        """Coordonnées des sommets `tags` (inconnus ignorés)."""
        if self.geometrie is None:
            return np.zeros((0, 3))
        connus = {int(t): i for i, t in enumerate(np.asarray(self.geometrie.sommets_tags).reshape(-1))}
        sommets = np.asarray(self.geometrie.sommets, dtype=float).reshape(-1, 3)
        return sommets[[connus[int(t)] for t in tags if int(t) in connus]].reshape(-1, 3)

    def montrer_sommets(self, visibles: bool) -> None:
        """Tous les sommets CAO en petits points (mode Points, VG10)."""
        self._sommets_montres = bool(visibles)
        self._actualiser_points()

    def _actualiser_points(self) -> None:
        """VG12 : sommets et points choisis des pièces montrées."""
        tags = ([] if self.geometrie is None or not self._sommets_montres
                else [t for t in self.geometrie.sommets_tags if self.sommet_visible(t)])
        self._nuage("sommets", self.coordonnees_sommets(tags), COULEUR_SOMMETS, 6)
        self._nuage("points", self.coordonnees_sommets([t for t in self._points_montres if self.sommet_visible(t)]),
                    COULEUR_CHOIX, 14)

    def montrer_points(self, tags) -> None:
        """Les sommets choisis, en gros (VG10) ; vide : efface."""
        self._points_montres = [int(t) for t in tags]
        self._actualiser_points()

    def montrer_references(self, points) -> None:
        """Points de référence (coordonnées), en orange (VG10)."""
        self._nuage("references", points, COULEUR_REFERENCES, 16)

    # --- caméra et souris (VG13, VG14) ----------------------------------------------

    def cadrer(self, points) -> bool:
        """Cadre ces points sans tourner la caméra. Rend False s'il n'y en a pas."""
        points = np.asarray(points, dtype=float).reshape(-1, 3)
        if not len(points):
            return False
        mini, maxi = points.min(axis=0), points.max(axis=0)
        # Un point ou une petite face : garder un peu de contexte autour.
        a, b = self.geometrie.boite()
        marge = np.maximum((maxi - mini) * .1, float(np.linalg.norm(b - a)) * .04)
        self.renderer.ResetCamera([v for i in range(3) for v in (mini[i] - marge[i], maxi[i] + marge[i])])
        self.renderer.ResetCameraClippingRange()          # le reste du modèle n'est pas tronqué
        return True

    @staticmethod
    def style_souris(interacteur) -> None:
        """Navigation VTK habituelle, sans ses raccourcis clavier (VG14)."""
        style = vtkInteractorStyleTrackballCamera()
        for evenement in ("CharEvent", "KeyPressEvent", "KeyReleaseEvent"):
            style.AddObserver(evenement, lambda *_: None)
        interacteur.SetInteractorStyle(style)

    # --- repérage (VG5) ---------------------------------------------------------------

    def montrer_faces(self, tags) -> None:
        """Dessine les faces `tags` par-dessus leur pièce ; vide : efface."""
        self.effacer_symboles()
        self._faces_montrees = list(tags)
        self._actualiser_surfaces()

    def montrer_survol(self, tag: int | None) -> bool:
        """Dessine la face survolée ; None : efface. Rend False si rien ne change."""
        if tag == self._face_survolee:
            return False
        self._face_survolee = tag
        self._dessiner("survol", [] if tag is None else [tag], COULEUR_SURVOL, 0.6)
        return True

    def _dessiner(self, cle: str, tags, couleur, opacite: float) -> None:
        ancien = self._acteurs_choix.pop(cle, None)
        if ancien is not None:
            self.renderer.RemoveActor(ancien)
        if self.geometrie is None or self._points is None:
            return
        tags = [f for f in tags if self.face_visible(f)]
        if not tags:
            return
        rangs = self.geometrie.triangles_de_faces(tags)
        if not len(rangs):
            return
        mapper = vtkPolyDataMapper()
        mapper.SetInputData(_poly(self._points, self.geometrie.triangles[rangs], 3))
        mapper.ScalarVisibilityOff()
        mapper.SetResolveCoincidentTopologyToPolygonOffset()
        mapper.SetRelativeCoincidentTopologyPolygonOffsetParameters(-2, -2)
        acteur = vtkActor()
        acteur.SetMapper(mapper)
        acteur.PickableOff()
        acteur.GetProperty().SetColor(*couleur)
        acteur.GetProperty().SetOpacity(opacite)
        self.renderer.AddActor(acteur)
        self._acteurs_choix[cle] = acteur
        self._couper_acteur(acteur, self._plan())

    # --- maillage (VG7) ----------------------------------------------------------------

    def montrer_maillage(self, maillage) -> None:
        """Arêtes du maillage (hub_maillage_cao.MaillageCAO) en fil de fer,
        une couche par pièce ; None efface."""
        if self.volumes:
            self.volumes.vider()
        self.volumes = Volumes(self, maillage) if maillage is not None else None
        self.mode_volume = False
        self._choix_volume = ([], [])
        for acteur in self._acteurs_maillage.values():
            self.renderer.RemoveActor(acteur)
        self._acteurs_maillage = {}
        if maillage is None or not len(maillage.peau):
            self.mettre_a_jour()
            return
        points = vtkPoints()
        points.SetData(numpy_support.numpy_to_vtk(np.ascontiguousarray(maillage.noeuds, dtype=float), deep=True))
        piece_de_face = ({t: self.geometrie.piece_de_face(t) for t in self.geometrie.faces}
                         if self.geometrie is not None else {})
        pieces = np.array([piece_de_face.get(int(f), 0) for f in maillage.peau_faces], dtype=np.int64)
        for tag in np.unique(pieces):
            mapper = vtkPolyDataMapper()
            mapper.SetInputData(_poly_facettes(points, maillage.peau[pieces == tag]))   # VG8
            mapper.ScalarVisibilityOff()
            mapper.SetResolveCoincidentTopologyToPolygonOffset()
            mapper.SetRelativeCoincidentTopologyLineOffsetParameters(-3, -3)
            acteur = vtkActor()
            acteur.SetMapper(mapper)
            acteur.PickableOff()
            proprietes = acteur.GetProperty()
            proprietes.SetRepresentationToWireframe()
            proprietes.SetColor(*COULEUR_MAILLAGE)
            proprietes.SetLineWidth(0.8)
            proprietes.LightingOff()
            self.renderer.AddActor(acteur)
            self._acteurs_maillage[int(tag)] = acteur
        self.mettre_a_jour()

    # --- état -----------------------------------------------------------------------

    def resume(self) -> dict:
        """État de la vue, en données simples pour l'interface."""
        if self.geometrie is None:
            return {"pieces": []}
        donnees = self.geometrie.resume()
        donnees["liste_pieces"] = [{
            "tag": p.tag, "nom": p.nom, "faces": len(p.faces),
            "visible": self.pieces_cao[p.tag].visible if p.tag in self.pieces_cao else False,
        } for p in sorted(self.geometrie.pieces.values(), key=lambda p: p.tag)]
        donnees["selection"] = self.selection
        return donnees


def texte_face(geometrie: Geometrie | None, tag: int) -> str:
    """Texte court d'une face : « Face 6 · plan » puis la pièce."""
    if geometrie is None or int(tag) not in geometrie.faces:
        return ""
    face = geometrie.faces[int(tag)]
    lignes = [tr("Face {numero} · {genre}").format(numero=face.tag, genre=libelle_genre(face.genre))]
    if face.pieces:
        noms = ", ".join(geometrie.pieces[p].nom for p in face.pieces if p in geometrie.pieces)
        lignes.append(tr("Pièce : {noms}").format(noms=noms))
    return "\n".join(lignes)
