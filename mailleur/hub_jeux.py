# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_jeux.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-22, M6 : estimation des jeux et pénétrations initiales)
================================================================================

ROLE DU MODULE
--------------
Estimer, sur le maillage, si les deux côtés d'un contact se pénètrent déjà, et
sinon leur jeu mini. C'est un DIAGNOSTIC : il ne corrige ni la géométrie, ni les
options du contact, et ne bloque jamais la génération.

PLACE DANS L'ARCHITECTURE
-------------------------
    mailleur/hub_jeux.py        CE MODULE, sans Qt. VTK est importé au moment du
                                calcul ; absent, le contrôle est « non applicable »
    mailleur/hub_export_rad.py  met les phrases dans le rapport de génération
    bureau/hub_gui_definitions.py  bouton de la fiche du contact

INVARIANTS
----------
JX1 MÉTHODE : distance signée des nœuds de coin d'un côté à la peau de l'autre
    côté (triangles sur les nœuds de coin, normale vers l'extérieur du solide).
    Négative = le nœud est dans la matière. Deux surfaces : essai dans les deux
    sens. Des arêtes qui se croisent sans qu'aucun nœud entre ne sont PAS vues.
JX2 ZONE : seuls les nœuds de la boîte de l'autre côté, élargie de deux tailles
    d'élément, sont mesurés. Au-delà, on dit « jeu supérieur à… ».
JX3 PEAU OUVERTE (sélection de faces) : l'intérieur n'est pas défini partout.
    Un nœud ne compte que s'il est derrière une facette, à moins de deux
    tailles d'élément.
JX4 TROIS RÉPONSES DISTINCTES : une anomalie, « aucune pénétration détectée »,
    ou « contrôle non applicable » avec sa raison. Jamais un silence.
JX5 LE STARTER RESTE JUGE : il ajoute ses propres jeux (Igap, Gapmin, épaisseur).
    Seul un Gapmin donné en paramètre de longueur est comparé au jeu mesuré.
================================================================================
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from coeur.hub_langue import tr
from mailleur import hub_maillage_cao as mc

__version__ = "1.0"

PENETRATION, JEU, NON_APPLICABLE = "penetration", "jeu", "non_applicable"
TOLERANCE_RELATIVE = 1e-6            # × diagonale du maillage : contact affleurant
COLONNES_JEU = {"gap", "gapmin", "gap_min"}
EN_MM = {"mm": 1.0, "cm": 10.0, "m": 1000.0}


@dataclass
class Mesure:
    """Résultat d'une interface d'un contact (JX4)."""
    contact: str
    interface: str
    etat: str
    motif: str = ""                                   # non applicable
    jeu: float | None = None                          # mm ; None = au-delà de `portee`
    portee: float = 0.0
    profondeur: float = 0.0
    noeuds: list[int] = field(default_factory=list)   # identifiants qui pénètrent, du plus profond au moins
    gapmin: float | None = None

    @property
    def anormale(self) -> bool:
        """À signaler dans le rapport de génération."""
        return self.etat == PENETRATION or bool(
            self.gapmin and self.etat == JEU and self.jeu is not None and self.jeu < self.gapmin)

    def phrase(self) -> str:
        """Constat à montrer à l'utilisateur."""
        debut = f"{self.contact} · {self.interface} : "
        if self.etat == NON_APPLICABLE:
            return debut + tr("contrôle des jeux non applicable, {motif}").format(motif=self.motif)
        if self.etat == PENETRATION:
            return debut + tr("{n} nœud(s) déjà dans la matière, jusqu'à {p} mm (nœud {noeud}). Estimation sur le "
                              "maillage.").format(n=len(self.noeuds), p=f"{self.profondeur:.3g}", noeud=self.noeuds[0])
        if self.jeu is None:
            return debut + tr("aucune pénétration détectée, jeu supérieur à {p} mm.").format(p=f"{self.portee:.3g}")
        if self.anormale:
            return debut + tr("jeu mini de {jeu} mm, inférieur au Gapmin de {gap} mm : RADIOSS y verra une "
                              "pénétration initiale.").format(jeu=f"{self.jeu:.3g}", gap=f"{self.gapmin:.3g}")
        return debut + tr("aucune pénétration détectée, jeu mini de {jeu} mm.").format(jeu=f"{self.jeu:.3g}")


def _cles(facettes: np.ndarray) -> np.ndarray:
    """Une clé comparable par facette : ses nœuds triés."""
    triees = np.ascontiguousarray(np.sort(facettes, axis=1))
    return triees.view(np.dtype((np.void, triees.dtype.itemsize * triees.shape[1]))).ravel()


def peau(m, pieces=(), faces=()) -> np.ndarray:
    """Facettes extérieures (n × 4, −1 pour un triangle) : de `pieces`, ou des
    faces CAO `faces`. Nœuds de coin, tournés vers l'extérieur (JX1)."""
    pieces, faces = list(pieces), list(faces)
    dans = np.isin(m.elements_pieces, pieces) if pieces else np.ones(len(m.elements), bool)
    blocs = []
    for k in np.unique(m.elements_types[dans]).tolist():
        rangs = np.flatnonzero(dans & (m.elements_types == k))
        for coins in mc.FACES_ABAQUS[int(k)].values():
            ordre = [coins[0], *reversed(coins[1:])]                    # comme /SURF/SEG : normale sortante
            bloc = np.full((len(rangs), 4), -1, dtype=np.int64)
            bloc[:, :len(ordre)] = m.elements[np.ix_(rangs, ordre)]
            blocs.append(bloc)
    if not blocs:
        return np.zeros((0, 4), dtype=np.int64)
    toutes = np.vstack(blocs)
    cles = _cles(toutes)
    if faces:
        voulues = np.full((int(np.isin(m.peau_faces, faces).sum()), 4), -1, dtype=np.int64)
        brutes = m.peau[np.isin(m.peau_faces, faces)]
        voulues[:, :brutes.shape[1]] = brutes
        return toutes[np.isin(cles, _cles(voulues))]
    _, premiers, combien = np.unique(cles, return_index=True, return_counts=True)
    return toutes[np.sort(premiers[combien == 1])]


def _triangles(facettes: np.ndarray) -> np.ndarray:
    quads = facettes[facettes[:, 3] >= 0]
    return np.vstack([facettes[:, :3], quads[:, [0, 2, 3]]])


def _penetrations(points: np.ndarray, triangles: np.ndarray, noeuds: np.ndarray):
    """(distance signée de chaque point, portée) ; nan hors de la zone (JX1–JX3)."""
    from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
    from vtkmodules.vtkCommonCore import vtkDoubleArray, vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData, vtkStaticCellLocator
    from vtkmodules.vtkCommonCore import mutable
    from vtkmodules.vtkFiltersCore import vtkImplicitPolyDataDistance

    utiles, compacts = np.unique(triangles, return_inverse=True)
    compacts = compacts.reshape(-1, 3)
    xyz = noeuds[utiles]
    cotes = np.linalg.norm(xyz[compacts] - xyz[np.roll(compacts, 1, axis=1)], axis=2)
    portee = 2 * float(np.median(cotes))
    dedans = ((points >= xyz.min(axis=0) - portee) & (points <= xyz.max(axis=0) + portee)).all(axis=1)
    distances = np.full(len(points), np.nan)
    if not dedans.any():
        return distances, portee
    poly, pts, cellules = vtkPolyData(), vtkPoints(), vtkCellArray()
    pts.SetData(numpy_to_vtk(np.ascontiguousarray(xyz), deep=True))
    plat = np.hstack([np.full((len(compacts), 1), 3), compacts]).astype(np.int64)
    cellules.SetCells(len(compacts), numpy_to_vtkIdTypeArray(np.ascontiguousarray(plat.ravel()), deep=True))
    poly.SetPoints(pts)
    poly.SetPolys(cellules)
    fonction = vtkImplicitPolyDataDistance()
    fonction.SetInput(poly)
    rendu = vtkDoubleArray()
    fonction.FunctionValue(numpy_to_vtk(np.ascontiguousarray(points[dedans]), deep=True), rendu)
    valeurs = vtk_to_numpy(rendu).copy()
    # JX3 : une peau est fermée si chaque arête orientée a son opposée.
    aretes = np.vstack([compacts[:, [0, 1]], compacts[:, [1, 2]], compacts[:, [2, 0]]])
    n = len(utiles)
    fermee = np.array_equal(np.sort(aretes[:, 0] * n + aretes[:, 1]), np.sort(aretes[:, 1] * n + aretes[:, 0]))
    if not fermee:
        localise = vtkStaticCellLocator()
        localise.SetDataSet(poly)
        localise.BuildLocator()
        proches, rang, sous, d2 = [0.0] * 3, mutable(0), mutable(0), mutable(0.0)
        rangs_points = np.flatnonzero(dedans)
        for i in np.flatnonzero(valeurs < 0):
            point = points[rangs_points[i]]
            localise.FindClosestPoint(point, proches, rang, sous, d2)
            a, b, c = xyz[compacts[int(rang)]]
            normale = np.cross(b - a, c - a)
            derriere = np.dot(np.asarray(proches) - point, normale) / (np.linalg.norm(normale) or 1.0)
            if derriere < 0.99 * -valeurs[i] or -valeurs[i] > portee:      # à côté du bord, ou trop loin
                valeurs[i] = np.nan
    distances[dedans] = valeurs
    return distances, portee


def _groupes(recette, interface) -> list:
    """Groupes cités par l'interface, dans l'ordre de la carte."""
    return [g for ligne in interface.lignes for s in ligne.sources if s.startswith("@groupe:")
            for g in [recette.groupe(s[len("@groupe:"):])] if g is not None]


def _gapmin(recette, interface, valeurs) -> float | None:
    """JX5. Gapmin en mm s'il vient d'un paramètre de longueur."""
    unites = {p.nom: getattr(p, "unite", "") for p in recette.parametres}
    for ligne in interface.lignes:
        for champ, source in zip(ligne.champs, ligne.sources):
            nom = source[len("@parametre:"):] if source.startswith("@parametre:") else ""
            if champ.lower() in COLONNES_JEU and valeurs.get(nom) is not None and unites.get(nom) in EN_MM:
                return float(valeurs[nom]) * EN_MM[unites[nom]]
    return None


def mesurer(definitions, m, selections, recettes, seulement: str | None = None) -> list[Mesure]:
    """Une mesure par interface des contacts actifs (ou du contact `seulement`)."""
    from mailleur import hub_liaisons as hl
    par_nom = {s.nom.lower(): s for s in selections}
    par_recette = {r.nom: r for r in recettes}
    diagonale = float(np.linalg.norm(m.noeuds.max(axis=0) - m.noeuds.min(axis=0))) if len(m.noeuds) else 0.0
    peaux: dict[tuple, np.ndarray] = {}

    def cote(contact, groupe):
        """(facettes, rangs des nœuds de coin) d'un groupe."""
        nom = contact.get("cibles", {}).get(groupe.role)
        cle = (nom or "", tuple(contact["roles"].get(groupe.role, ())), groupe.famille)
        if cle not in peaux:
            if nom:
                s = par_nom[nom.lower()]
                if groupe.famille == "SURF":
                    peaux[cle] = peau(m, faces=s.numeros())
                else:
                    peaux[cle] = m.noeuds_de_selection(*s.cibles())[0]
            else:
                peaux[cle] = peau(m, pieces=contact["roles"].get(groupe.role, ()))
        valeur = peaux[cle]
        return valeur, np.unique(valeur[valeur >= 0])

    rendu = []
    for c in definitions.contacts:
        recette = par_recette.get(c["recette"])
        if recette is None or not c["actif"] or (seulement is not None and c["nom"] != seulement):
            continue
        for interface in getattr(recette, "interfaces", ()):
            def absent(motif):
                rendu.append(Mesure(c["nom"], interface.nom, NON_APPLICABLE, motif))
            groupes = _groupes(recette, interface)
            if "/TYPE2" in interface.mot_cle and interface.mot_cle.endswith("/TYPE2"):
                absent(tr("c'est un collage."))
                continue
            if len(groupes) < 2 or groupes[0].role == groupes[1].role:
                absent(tr("c'est un auto-contact."))
                continue
            if groupes[1].famille != "SURF" or groupes[0].famille not in ("SURF", "GRNOD"):
                absent(tr("un côté n'est pas une surface."))
                continue
            try:
                (_, noeuds_a), (facettes_b, noeuds_b) = cote(c, groupes[0]), cote(c, groupes[1])
                essais = [(noeuds_a, facettes_b)]
                if groupes[0].famille == "SURF":
                    essais.append((noeuds_b, cote(c, groupes[0])[0]))
                if any(not len(n) or not len(f) for n, f in essais):
                    absent(tr("un côté est vide dans ce maillage."))
                    continue
                touches, jeux, portees = {}, [], []
                for rangs, facettes in essais:
                    triangles = _triangles(facettes)
                    libres = np.setdiff1d(rangs, triangles)               # un nœud commun n'est pas un choc
                    distances, portee = _penetrations(m.noeuds[libres], triangles, m.noeuds)
                    portees.append(portee)
                    if len(libres) < len(rangs):
                        jeux.append(0.0)
                    seuil = TOLERANCE_RELATIVE * diagonale
                    for i in np.flatnonzero(distances < -seuil):
                        touches[int(m.noeuds_ids[libres[i]])] = -float(distances[i])
                    positives = distances[distances >= -seuil]
                    if len(positives):
                        jeux.append(max(float(positives.min()), 0.0))
            except ImportError:
                absent(tr("VTK n'est pas disponible."))
                continue
            except (KeyError, ValueError) as erreur:
                absent(str(erreur))
                continue
            if touches:
                ordre = sorted(touches, key=lambda n: -touches[n])
                rendu.append(Mesure(c["nom"], interface.nom, PENETRATION, profondeur=touches[ordre[0]], noeuds=ordre,
                                    portee=max(portees)))
            else:
                jeu = min(jeux) if jeux and min(jeux) <= min(portees) else None
                rendu.append(Mesure(c["nom"], interface.nom, JEU, jeu=jeu, portee=min(portees),
                                    gapmin=_gapmin(recette, interface, hl._valeurs(c, recette))))
    return rendu
