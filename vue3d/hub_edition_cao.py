# -*- coding: utf-8 -*-
"""Piquage du maillage volumique et symboles de modélisation, sans Qt.

VERSION : 1.4 (2026-12-22, M9 : piquage indexé, sans changer les entités rendues) ; 1.3 (M8, pyramide linéaire) ; 1.2 (2026-12-21, ordres mixtes par pièce) ; 1.1 (2026-12-21, flèches de rotation).
Ordres mixtes par pièce, y compris les prismes à 15 nœuds.
Les rangs VTK sont locaux à chaque bloc de cellules. Seuls les numéros du
maillage sont renvoyés à l'interface, même après une coupe par éléments.
"""
from __future__ import annotations

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import (
    vtkCellArray, vtkCellLocator, vtkPolyData, vtkUnstructuredGrid, VTK_TETRA, VTK_HEXAHEDRON,
    VTK_PYRAMID, VTK_WEDGE, VTK_QUADRATIC_WEDGE, VTK_QUADRATIC_TETRA, VTK_QUADRATIC_HEXAHEDRON,
)
from vtkmodules.vtkFiltersCore import vtkAppendPolyData, vtkGlyph3D, vtkTubeFilter
from vtkmodules.vtkFiltersSources import vtkArrowSource, vtkConeSource, vtkCubeSource, vtkLineSource
from vtkmodules.vtkRenderingCore import vtkActor, vtkCellPicker, vtkDataSetMapper, vtkPolyDataMapper

from mailleur.hub_maillage_cao import ORDRES_ABAQUS

TYPES = {4: VTK_TETRA, 5: VTK_PYRAMID, 6: VTK_WEDGE, 8: VTK_HEXAHEDRON,
         10: VTK_QUADRATIC_TETRA, 15: VTK_QUADRATIC_WEDGE, 20: VTK_QUADRATIC_HEXAHEDRON}
ROLES = ((0.0, .8, 1.), (1., .42, .05), (.36, .94, .46), (.8, .47, 1.))
AXES = ((1., .26, .24), (.25, .92, .4), (.22, .58, 1.))
CHOIX = (1., .14, .75)


def traverse(bornes, a, b) -> bool:
    """Vrai si le segment a-b coupe la boîte VTK, élargie de 1 % (tolérance de piquage)."""
    bornes = np.asarray(bornes, dtype=float).reshape(3, 2)
    marge = np.linalg.norm(bornes[:, 1] - bornes[:, 0]) * .01
    sens = np.where(np.abs(b - a) < 1e-300, 1e-300, b - a)
    t = np.sort(((bornes + (-marge, marge)) - a[:, None]) / sens[:, None], axis=1)
    return bool(max(t[:, 0].max(), 0.) <= min(t[:, 1].min(), 1.))


class CapteurIndexe:
    """Piquage avec un localisateur par acteur, gardé entre deux clics.

    Sans lui, vtkCellPicker essaie toutes les cellules des pièces sous la souris.
    Un localisateur n'est construit que pour une pièce dont la boîte est
    traversée par le rayon : ouvrir un gros assemblage ne coûte rien de plus.
    """

    def __init__(self):
        self._index = {}                     # acteur -> localisateur
        self._capteur = None

    def vider(self):
        """À appeler quand des acteurs disparaissent."""
        self._index.clear()
        self._capteur = None

    def viser(self, x, y, renderer, acteurs):
        """Capteur VTK après un tir réussi sur un de ces acteurs, ou None."""
        if self._capteur is None:
            self._capteur = vtkCellPicker()
            self._capteur.SetTolerance(.0005)
            self._capteur.PickFromListOn()
        capteur = self._capteur
        capteur.InitializePickList()
        rayon = []
        for z in (0., 1.):
            renderer.SetDisplayPoint(float(x), float(y), z)
            renderer.DisplayToWorld()
            p = np.array(renderer.GetWorldPoint())
            rayon.append(p[:3] / p[3] if p[3] else p[:3])
        for acteur in acteurs:
            capteur.AddPickList(acteur)
            if acteur not in self._index and traverse(acteur.GetBounds(), *rayon):
                index = vtkCellLocator()
                index.SetDataSet(acteur.GetMapper().GetInput())
                index.BuildLocator()
                capteur.AddLocator(index)
                self._index[acteur] = index
        return capteur if capteur.Pick(float(x), float(y), 0., renderer) else None


def points_vtk(xyz):
    points = vtkPoints()
    points.SetData(numpy_to_vtk(np.ascontiguousarray(xyz, dtype=float), deep=True))
    return points


def volume(points, cellules, k):
    ids = np.ascontiguousarray(cellules[:, ORDRES_ABAQUS.get(k, slice(0, k))], dtype=np.int64)
    tableau = vtkCellArray()
    tableau.SetData(numpy_to_vtkIdTypeArray(np.arange(len(ids)+1, dtype=np.int64)*k, deep=True),
                    numpy_to_vtkIdTypeArray(ids.ravel(), deep=True))
    grille = vtkUnstructuredGrid()
    grille.SetPoints(points)
    grille.SetCells(TYPES[k], tableau)
    mapper = vtkDataSetMapper()
    mapper.SetInputData(grille)
    mapper.ScalarVisibilityOff()
    acteur = vtkActor()
    acteur.SetMapper(mapper)
    acteur.GetProperty().EdgeVisibilityOn()
    acteur.GetProperty().SetEdgeColor(.12, .14, .19)
    return acteur


class Volumes:
    """Vue solide réservée aux modes Nœuds et Éléments."""

    def __init__(self, vue, maillage):
        self.vue, self.m = vue, maillage
        self._points = None
        self.blocs = []
        self.choix = []
        self.cle = None
        self.capteur = CapteurIndexe()

    @property
    def points(self):
        if self._points is None:
            self._points = points_vtk(self.m.noeuds)
        return self._points

    def vider(self):
        for acteur, _, _ in self.blocs:
            self.vue.renderer.RemoveActor(acteur)
        self.blocs.clear()
        self.capteur.vider()
        self.effacer_choix()
        self.cle = None

    def effacer_choix(self):
        for acteur in self.choix:
            self.vue.renderer.RemoveActor(acteur)
        self.choix.clear()
        self.vue._nuage("noeuds", [], CHOIX, 12)

    def actualiser(self, actif):
        v, m = self.vue, self.m
        cle = (v.axe_coupe, v.position_coupe, v.inverser_coupe)
        if actif and self.cle != cle:
            self.vider()
            self.cle = cle
            plan = v._plan()
            for tag, piece in v.pieces_cao.items():
                for k in np.unique(m.elements_types[m.elements_pieces == tag]):
                    rangs = np.flatnonzero((m.elements_pieces == tag) & (m.elements_types == k))
                    if plan is not None:
                        axe = "xyz".index(v.axe_coupe)
                        coins = {10: 4, 15: 6, 20: 8}.get(k, k)
                        centres = m.noeuds[m.elements[rangs, :coins], axe].mean(axis=1)
                        rangs = rangs[(centres - plan.GetOrigin()[axe])*plan.GetNormal()[axe] >= 0]
                    if len(rangs):
                        acteur = volume(self.points, m.elements[rangs], int(k))
                        acteur.GetProperty().SetColor(*piece.couleur)
                        v.renderer.AddActor(acteur)
                        self.blocs.append((acteur, rangs, tag))
        for acteur, _, tag in self.blocs:
            acteur.SetVisibility(actif and v.pieces_cao[tag].visible)

    def sous(self, x, y, noeud):
        capteur = self.capteur.viser(x, y, self.vue.renderer, [a for a, _, _ in self.blocs if a.GetVisibility()])
        if capteur is None:
            return None
        for acteur, rangs, tag in self.blocs:
            local = capteur.GetCellId()
            if acteur is not capteur.GetActor() or not 0 <= local < len(rangs):
                continue
            rang = rangs[local]
            m = self.m
            numero = int(m.elements_ids[rang])
            if noeud:
                ids = m.elements[rang, :m.elements_types[rang]]
                i = ids[np.argmin(np.linalg.norm(m.noeuds[ids] - capteur.GetPickPosition(), axis=1))]
                px, py = self.vue._ecran(m.noeuds[i])
                if (px - x)**2 + (py - y)**2 > 15**2:
                    return None
                numero = int(m.noeuds_ids[i])
            return numero, tag
        return None

    def montrer(self, noeuds, elements):
        self.effacer_choix()
        m = self.m
        if not (noeuds or elements):
            return
        garde = np.isin(m.elements_pieces, [t for t, p in self.vue.pieces_cao.items() if p.visible])
        if self.vue.mode_volume and self.vue.axe_coupe:
            garde[:] = False
            for acteur, rangs, _ in self.blocs:
                if acteur.GetVisibility():
                    garde[rangs] = True
        if noeuds:
            indices = np.flatnonzero(np.isin(m.noeuds_ids, noeuds))
            if not garde.all():
                indices = np.intersect1d(indices, m.elements[garde])
            self.vue._nuage("noeuds", m.noeuds[indices], CHOIX, 14)
        if elements:
            masque = garde & np.isin(m.elements_ids, elements)
            for k in np.unique(m.elements_types[masque]):
                acteur = volume(self.points, m.elements[masque & (m.elements_types == k)], int(k))
                acteur.GetProperty().SetColor(*CHOIX)
                acteur.GetProperty().SetEdgeColor(1., .95, .4)
                acteur.GetProperty().SetLineWidth(3)
                acteur.GetMapper().SetResolveCoincidentTopologyToPolygonOffset()
                acteur.GetMapper().SetRelativeCoincidentTopologyPolygonOffsetParameters(-4, -4)
                acteur.PickableOff()
                self.vue.renderer.AddActor(acteur)
                self.choix.append(acteur)


def fleche_rotation():
    """Arc dans YZ orienté selon la main droite autour de +X, axe des glyphes VTK."""
    angles = np.linspace(0, 1.5 * np.pi, 49)
    arc = vtkLineSource()
    arc.SetPoints(points_vtk(np.column_stack((np.zeros_like(angles), .55*np.cos(angles), .55*np.sin(angles)))))
    tube = vtkTubeFilter()
    tube.SetInputConnection(arc.GetOutputPort())
    tube.SetRadius(.04)
    tube.SetNumberOfSides(10)
    tube.CappingOn()
    pointe = vtkConeSource()
    pointe.SetCenter(0, .14, -.55)
    pointe.SetDirection(0, 1, 0)
    pointe.SetHeight(.28)
    pointe.SetRadius(.12)
    pointe.SetResolution(12)
    source = vtkAppendPolyData()
    source.AddInputConnection(tube.GetOutputPort())
    source.AddInputConnection(pointe.GetOutputPort())
    return source


def symboles(points, directions, taille, couleur, blocage=False, rotation=False):
    """Flèches orientées ou butées perpendiculaires au degré de liberté bloqué."""
    base = vtkPolyData()
    base.SetPoints(points_vtk(points))
    base.GetPointData().SetVectors(numpy_to_vtk(np.ascontiguousarray(directions, dtype=float), deep=True))
    if rotation:
        source = fleche_rotation()
    elif blocage:
        source = vtkCubeSource()
        source.SetXLength(.12)
        source.SetYLength(.46)
        source.SetZLength(.46)
    else:
        source = vtkArrowSource()
        source.SetTipResolution(12)
        source.SetShaftResolution(10)
        source.SetTipRadius(.11)
    glyphes = vtkGlyph3D()
    glyphes.SetSourceConnection(source.GetOutputPort())
    glyphes.SetInputData(base)
    glyphes.SetVectorModeToUseVector()
    glyphes.SetScaleModeToDataScalingOff()
    glyphes.SetScaleFactor(taille)
    glyphes.OrientOn()
    mapper = vtkPolyDataMapper()
    mapper.SetInputConnection(glyphes.GetOutputPort())
    mapper.ScalarVisibilityOff()
    acteur = vtkActor()
    acteur.SetMapper(mapper)
    acteur.GetProperty().SetColor(*couleur)
    acteur.PickableOff()
    return acteur
