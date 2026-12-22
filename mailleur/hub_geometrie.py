# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_geometrie.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (signature OCC) ; 1.2 (2026-12-19 : faces en vis-à-vis, chevauchements, arêtes et axes, GT9–GT10, lots M5 et M6b) ; 1.1 (2026-12-19 : point d'une face et face la plus proche d'un point, GT8, lot M2) ; 1.0 (2026-12-19 : chantier mailleur, lot M1, GT1–GT7)
================================================================================

ROLE DU MODULE
--------------
Données d'une GÉOMÉTRIE CAO lue par Gmsh (STEP, IGES, BREP) : les pièces
(volumes), leurs faces et leurs arêtes, et une TRIANGULATION D'AFFICHAGE où
chaque triangle porte le numéro de la face CAO dont il vient. C'est le
principe de PrePoMax (fichier .vis) : on affiche et on clique une
triangulation étiquetée, jamais le maillage de calcul.

Ce module ne connaît ni Gmsh, ni VTK, ni Qt (numpy seulement) :
  - l'ouvrier (mailleur/ouvrier_gmsh.py, processus séparé) remplit une
    Geometrie et l'écrit par `ecrire` ;
  - SimulHub la relit par `lire` (mailleur/hub_lanceur.py), puis la vue
    (vue3d/hub_vue_geometrie.py) l'affiche.
Le format du fichier n'est donc défini qu'ICI.

PLACE DANS L'ARCHITECTURE
-------------------------
    mailleur/ouvrier_gmsh.py     lit la CAO avec Gmsh -> fichier .npz (ce format)
    mailleur/hub_lanceur.py      lance l'ouvrier, cache, relit par `lire`
    mailleur/hub_geometrie.py    CE MODULE : données et format du fichier
    vue3d/hub_vue_geometrie.py   affichage VTK, clic sur une face CAO

INVARIANTS
----------
GT1 Lecture seule : `lire` n'écrit rien ; `ecrire` n'écrit que le fichier
    demandé, par un fichier temporaire voisin renommé à la fin (jamais de
    fichier à moitié écrit). Ce fichier est un CACHE hors des études
    (hub_lanceur, LM3) : rien n'est écrit dans un dossier d'étude.
GT2 IDENTITÉ D'UNE FACE = son numéro (tag) OpenCASCADE dans Gmsh, tant que
    le fichier CAO ne change pas. Les numéros d'arêtes et de pièces
    (volumes) aussi. Ce sont eux que les sélections retiendront (lot M2).
GT3 Chaque triangle d'affichage porte le numéro de SA face
    (`faces_triangles`), chaque segment celui de SON arête
    (`aretes_segments`). Une face sans triangle (triangulation échouée) est
    gardée dans `faces` et comptée dans les avertissements, jamais cachée.
GT4 Une face appartient à 0, 1 ou 2 pièces (`FaceCAO.pieces`) : 0 pour une
    surface hors volume (coque), 2 pour une face commune à deux volumes
    collés. Une pièce liste ses faces dans l'ordre de Gmsh.
GT5 Unités : celles que Gmsh rend (millimètres par défaut pour un STEP,
    `unite`). Rien n'est converti ici.
GT6 Le format porte un numéro (`FORMAT`) ; un fichier d'un autre numéro est
    refusé par `lire` (ErreurGeometrie) : le cache est alors refait.
GT7 Les tableaux sont validés à la lecture (formes, indices dans les
    bornes) : un fichier abîmé lève ErreurGeometrie, jamais IndexError plus
    loin dans la vue.
GT8 (1.1) REPÈRE D'UNE FACE. `point_de_face` rend un point SUR la face (centre
    de son plus grand triangle d'affichage) ; `face_la_plus_proche` rend la
    face dont la triangulation passe au plus près d'un point (distance
    point-triangle exacte). Les deux servent à retrouver une face après une
    modification de la CAO, quand les numéros (GT2) ont pu changer : c'est la
    « recette » de PrePoMax (point cliqué rejoué), en plus simple.
GT9 (1.2) ASSEMBLAGE (lot M5), calculé par l'ouvrier sur la géométrie
    EXACTE (pas sur la triangulation d'affichage, dont les cordes s'écartent
    des surfaces courbes) : `vis_a_vis` = [(face A, face B, jeu)] pour les
    faces de pièces différentes qui se font face, A < B, jeu = distance
    typique (médiane des points de A posés sur B) ; `chevauchements` =
    [(pièce, pièce, volume commun)] des pièces qui s'interpénètrent.
    `paires_en_vis_a_vis(jeu_maxi)` filtre les paires sans relire la CAO.
GT10 (1.2) ARÊTES (lot M6b) : `arete_la_plus_proche` (distance aux segments
    d'affichage) et `axe_d_arete` (deux points de l'arête si elle est
    droite, sinon None) : l'axe d'une révolution se donne en cliquant une
    arête droite.
================================================================================
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from coeur.hub_langue import marquer, tr

__version__ = "1.4"

# Types de face rendus par Gmsh/OpenCASCADE, en mots simples (traduits à
# l'affichage). Un type absent de la table est montré tel quel.
GENRES_FACES = {
    "Plane": marquer("plan"),
    "Cylinder": marquer("cylindre"),
    "Cone": marquer("cône"),
    "Sphere": marquer("sphère"),
    "Torus": marquer("tore"),
    "BSpline surface": marquer("surface libre (BSpline)"),
    "Bezier surface": marquer("surface libre (Bézier)"),
    "Surface of Revolution": marquer("surface de révolution"),
    "Surface of Extrusion": marquer("surface extrudée"),
    "Offset surface": marquer("surface décalée"),
}


def libelle_genre(genre: str) -> str:
    """Type de face en mots simples, traduit (GENRES_FACES)."""
    return tr(GENRES_FACES[genre]) if genre in GENRES_FACES else genre  # LG8-ok

FORMAT = 4                     # GT6 : signatures de faces et incidence des sommets (GT11)


class ErreurGeometrie(Exception):
    """Fichier de géométrie illisible, d'un autre format, ou incohérent."""


@dataclass
class FaceCAO:
    """Une face de la CAO (GT2, GT4)."""
    tag: int
    genre: str = ""            # type Gmsh/OCC : « Plane », « Cylinder », « BSpline surface »...
    pieces: tuple[int, ...] = ()
    aretes: tuple[int, ...] = ()
    nom: str = ""
    signature_occ: str = ""     # GT11 : signature indépendante de la triangulation


@dataclass
class PieceCAO:
    """Une pièce = un volume de la CAO (GT4). Le numéro 0 regroupe les
    surfaces hors volume."""
    tag: int
    nom: str = ""
    faces: tuple[int, ...] = ()
    signature_occ: str = ""    # signature géométrique indépendante de la triangulation


@dataclass
class Geometrie:
    """Géométrie lue (voir l'en-tête du module).

    Tableaux (GT3) :
        points (n, 3)            sommets de la triangulation d'affichage
        triangles (m, 3)         indices dans `points`
        faces_triangles (m,)     numéro de face CAO de chaque triangle
        segments (k, 2)          indices dans `points`
        aretes_segments (k,)     numéro d'arête CAO de chaque segment
        sommets (s, 3)           points CAO (coins)
        sommets_tags (s,)        leurs numéros
    """
    source: str = ""
    unite: str = ""
    points: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))
    triangles: np.ndarray = field(default_factory=lambda: np.zeros((0, 3), dtype=np.int64))
    faces_triangles: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    segments: np.ndarray = field(default_factory=lambda: np.zeros((0, 2), dtype=np.int64))
    aretes_segments: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    sommets: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))
    sommets_tags: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    faces: dict[int, FaceCAO] = field(default_factory=dict)
    pieces: dict[int, PieceCAO] = field(default_factory=dict)
    avertissements: list[str] = field(default_factory=list)
    version_gmsh: str = ""
    vis_a_vis: list[tuple[int, int, float]] = field(default_factory=list)          # GT9
    chevauchements: list[tuple[int, int, float]] = field(default_factory=list)     # GT9
    empreinte_source: str = ""    # renseignée par le lanceur, après vérification du fichier
    sommets_faces: dict[int, tuple[int, ...]] = field(default_factory=dict)  # GT11

    # --- questions simples -------------------------------------------------------

    def boite(self) -> tuple[np.ndarray, np.ndarray]:
        """Coins (min, max) de la boîte englobante ; zéros si vide."""
        if not len(self.points):
            return np.zeros(3), np.zeros(3)
        return self.points.min(axis=0), self.points.max(axis=0)

    def triangles_de_faces(self, tags) -> np.ndarray:
        """Rangs des triangles des faces `tags` (GT3)."""
        return np.flatnonzero(np.isin(self.faces_triangles, np.asarray(list(tags), dtype=np.int64)))

    def faces_sans_triangle(self) -> list[int]:
        """Faces que la triangulation n'a pas couvertes (GT3)."""
        couvertes = set(np.unique(self.faces_triangles).tolist())
        return sorted(t for t in self.faces if t not in couvertes)

    def piece_de_face(self, tag: int) -> int:
        """Première pièce de la face (0 : hors volume, GT4)."""
        face = self.faces.get(int(tag))
        return face.pieces[0] if face is not None and face.pieces else 0

    def point_de_face(self, tag: int) -> np.ndarray | None:
        """Point SUR la face `tag` : centre de son plus grand triangle (GT8).
        None si la face n'a pas de triangle."""
        rangs = self.triangles_de_faces([tag])
        if not len(rangs):
            return None
        sommets = self.points[self.triangles[rangs]]                      # (r, 3, 3)
        aires = np.linalg.norm(np.cross(sommets[:, 1] - sommets[:, 0], sommets[:, 2] - sommets[:, 0]), axis=1)
        return sommets[int(np.argmax(aires))].mean(axis=0)

    def face_la_plus_proche(self, point, tags=None) -> tuple[int, float] | None:
        """(face, distance) de la face dont un triangle passe au plus près de
        `point` (GT8) ; parmi `tags` seulement si donné. None sans triangle."""
        rangs = np.arange(len(self.triangles)) if tags is None else self.triangles_de_faces(tags)
        if not len(rangs):
            return None
        sommets = self.points[self.triangles[rangs]]
        distances = distances_points_triangles(np.asarray(point, dtype=float), sommets)
        meilleur = int(np.argmin(distances))
        return int(self.faces_triangles[rangs[meilleur]]), float(distances[meilleur])

    def paires_en_vis_a_vis(self, jeu_maxi: float) -> list[tuple[int, int, float]]:
        """Paires de faces en vis-à-vis dont le jeu est au plus `jeu_maxi` (GT9)."""
        return [(a, b, j) for a, b, j in self.vis_a_vis if j <= jeu_maxi]

    def arete_la_plus_proche(self, point, aretes=None) -> tuple[int, float] | None:
        """(arête, distance) de l'arête dont un segment passe au plus près de
        `point` (GT10) ; parmi `aretes` seulement si donné. None sans segment."""
        garder = (np.ones(len(self.segments), dtype=bool) if aretes is None
                  else np.isin(self.aretes_segments, np.asarray(list(aretes), dtype=np.int64)))
        if not garder.any():
            return None
        p = self.points[self.segments[garder, 0]]
        q = self.points[self.segments[garder, 1]]
        point = np.asarray(point, dtype=float)
        d = q - p
        l2 = np.einsum("ij,ij->i", d, d)
        t = np.clip(np.einsum("ij,ij->i", point - p, d) / np.where(l2 > 0, l2, 1), 0.0, 1.0)
        distances = np.linalg.norm(point - (p + t[:, None] * d), axis=1)
        meilleur = int(np.argmin(distances))
        return int(self.aretes_segments[garder][meilleur]), float(distances[meilleur])

    def axe_d_arete(self, tag: int) -> tuple[np.ndarray, np.ndarray] | None:
        """Deux points distants de l'arête `tag` si elle est droite (GT10) :
        tous ses points à moins de 1e-6 fois sa longueur de la droite. None
        si l'arête est courbe ou inconnue."""
        rangs = np.unique(self.segments[self.aretes_segments == int(tag)])
        if len(rangs) < 2:
            return None
        points = self.points[rangs]
        # Les deux points les plus éloignés du 1er, puis de celui-là : les bouts.
        a = points[int(np.argmax(np.linalg.norm(points - points[0], axis=1)))]
        b = points[int(np.argmax(np.linalg.norm(points - a, axis=1)))]
        longueur = float(np.linalg.norm(b - a))
        if longueur <= 0:
            return None
        u = (b - a) / longueur
        ecarts = np.linalg.norm(np.cross(points - a, u), axis=1)
        if ecarts.max() > 1e-6 * longueur + 1e-12:
            return None
        return a.copy(), b.copy()

    def resume(self) -> dict:
        """Données simples pour l'interface."""
        mini, maxi = self.boite()
        return {
            "source": self.source, "unite": self.unite, "version_gmsh": self.version_gmsh,
            "pieces": len(self.pieces), "faces": len(self.faces),
            "aretes": int(len(np.unique(self.aretes_segments))) if len(self.aretes_segments) else 0,
            "triangles": int(len(self.triangles)),
            "boite": [mini.tolist(), maxi.tolist()],
            "faces_sans_triangle": self.faces_sans_triangle(),
            "avertissements": list(self.avertissements),
        }


def distances_points_triangles(point: np.ndarray, sommets: np.ndarray) -> np.ndarray:
    """Distance exacte d'un point à chacun des triangles `sommets` (m, 3, 3).

    Projection sur le plan du triangle si elle tombe dedans, sinon distance
    au plus proche des trois côtés. Un triangle dégénéré (aire nulle) n'a
    pas de plan : seuls ses côtés comptent."""
    a, b, c = sommets[:, 0], sommets[:, 1], sommets[:, 2]
    normale = np.cross(b - a, c - a)
    longueur = np.linalg.norm(normale, axis=1)
    valide = longueur > 0
    n = np.zeros_like(normale)
    n[valide] = normale[valide] / longueur[valide, None]
    hauteur = np.einsum("ij,ij->i", point - a, n)
    projete = point - hauteur[:, None] * n
    # Le projeté est dedans s'il est du même côté des trois arêtes.
    def cote(p, q):
        return np.einsum("ij,ij->i", np.cross(q - p, projete - p), n)
    dedans = valide & (cote(a, b) >= 0) & (cote(b, c) >= 0) & (cote(c, a) >= 0)

    def au_segment(p, q):
        d = q - p
        l2 = np.einsum("ij,ij->i", d, d)
        t = np.where(l2 > 0, np.einsum("ij,ij->i", point - p, d) / np.where(l2 > 0, l2, 1), 0.0)
        t = np.clip(t, 0.0, 1.0)
        return np.linalg.norm(point - (p + t[:, None] * d), axis=1)
    bords = np.minimum(np.minimum(au_segment(a, b), au_segment(b, c)), au_segment(c, a))
    return np.where(dedans, np.abs(hauteur), bords)


# =============================================================================
# Fichier (GT1, GT6, GT7)
# =============================================================================

def ecrire(geometrie: Geometrie, chemin: str | Path) -> Path:
    """Écrit la géométrie dans `chemin` (.npz), par un fichier temporaire
    voisin renommé à la fin (GT1). Rend le chemin écrit."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    meta = {
        "format": FORMAT,
        "source": geometrie.source,
        "unite": geometrie.unite,
        "version_gmsh": geometrie.version_gmsh,
        "avertissements": list(geometrie.avertissements),
        "faces": [[f.tag, f.genre, list(f.pieces), list(f.aretes), f.nom, f.signature_occ] for f in geometrie.faces.values()],
        "pieces": [[p.tag, p.nom, list(p.faces), p.signature_occ] for p in geometrie.pieces.values()],
        "sommets_faces": [[int(t), list(fs)] for t, fs in sorted(geometrie.sommets_faces.items())],
        "vis_a_vis": [[int(a), int(b), float(j)] for a, b, j in geometrie.vis_a_vis],            # GT9
        "chevauchements": [[int(a), int(b), float(v)] for a, b, v in geometrie.chevauchements],
    }
    temporaire = chemin.with_name(chemin.name + f".{os.getpid()}.tmp")
    with open(temporaire, "wb") as flux:
        np.savez_compressed(
            flux,
            meta=np.array(json.dumps(meta, ensure_ascii=False)),
            points=np.asarray(geometrie.points, dtype=np.float64).reshape(-1, 3),
            triangles=np.asarray(geometrie.triangles, dtype=np.int64).reshape(-1, 3),
            faces_triangles=np.asarray(geometrie.faces_triangles, dtype=np.int64).reshape(-1),
            segments=np.asarray(geometrie.segments, dtype=np.int64).reshape(-1, 2),
            aretes_segments=np.asarray(geometrie.aretes_segments, dtype=np.int64).reshape(-1),
            sommets=np.asarray(geometrie.sommets, dtype=np.float64).reshape(-1, 3),
            sommets_tags=np.asarray(geometrie.sommets_tags, dtype=np.int64).reshape(-1),
        )
    os.replace(temporaire, chemin)
    return chemin


def lire(chemin: str | Path) -> Geometrie:
    """Relit un fichier écrit par `ecrire`.

    Raises:
        ErreurGeometrie : fichier absent, illisible, d'un autre format (GT6)
            ou incohérent (GT7).
    """
    chemin = Path(chemin)
    try:
        with np.load(chemin, allow_pickle=False) as donnees:
            meta = json.loads(str(donnees["meta"]))
            tableaux = {cle: donnees[cle] for cle in (
                "points", "triangles", "faces_triangles", "segments", "aretes_segments",
                "sommets", "sommets_tags")}
    except (OSError, KeyError, ValueError) as erreur:
        raise ErreurGeometrie(f"{chemin.name} : {erreur}") from erreur
    if meta.get("format") != FORMAT:
        raise ErreurGeometrie(f"{chemin.name} : format {meta.get('format')} (attendu {FORMAT})")
    geometrie = Geometrie(
        source=meta.get("source", ""), unite=meta.get("unite", ""),
        version_gmsh=meta.get("version_gmsh", ""),
        avertissements=list(meta.get("avertissements", [])),
        faces={int(t): FaceCAO(int(t), g, tuple(int(p) for p in ps), tuple(int(a) for a in ars), n, sig)
               for t, g, ps, ars, n, sig in meta.get("faces", [])},
        pieces={int(t): PieceCAO(int(t), n, tuple(int(f) for f in fs), signature)
                for t, n, fs, signature in meta.get("pieces", [])},
        sommets_faces={int(t): tuple(map(int, fs)) for t, fs in meta.get("sommets_faces", [])},
        vis_a_vis=[(int(a), int(b), float(j)) for a, b, j in meta.get("vis_a_vis", [])],
        chevauchements=[(int(a), int(b), float(v)) for a, b, v in meta.get("chevauchements", [])],
        **tableaux,
    )
    _valider(geometrie, chemin.name)
    return geometrie


def _valider(g: Geometrie, nom: str) -> None:
    """GT7 : formes et bornes des indices."""
    n = len(g.points)
    controles = [
        (g.points.ndim == 2 and g.points.shape[1] == 3, "points"),
        (g.triangles.ndim == 2 and g.triangles.shape[1] == 3, "triangles"),
        (len(g.faces_triangles) == len(g.triangles), "faces_triangles"),
        (g.segments.ndim == 2 and g.segments.shape[1] == 2, "segments"),
        (len(g.aretes_segments) == len(g.segments), "aretes_segments"),
        (len(g.sommets_tags) == len(g.sommets), "sommets_tags"),
        (not g.triangles.size or (g.triangles.min() >= 0 and g.triangles.max() < n), "indices des triangles"),
        (not g.segments.size or (g.segments.min() >= 0 and g.segments.max() < n), "indices des segments"),
        (set(np.unique(g.faces_triangles).tolist()) <= set(g.faces), "faces des triangles"),
        (all(a in g.faces and b in g.faces for a, b, _j in g.vis_a_vis), "faces en vis-à-vis"),
        (set(g.sommets_faces) <= set(g.sommets_tags.tolist()) and all(
            set(fs) <= set(g.faces) for fs in g.sommets_faces.values()), "incidence des sommets"),
    ]
    for valide, quoi in controles:
        if not valide:
            raise ErreurGeometrie(f"{nom} : {quoi} incohérent(s)")
