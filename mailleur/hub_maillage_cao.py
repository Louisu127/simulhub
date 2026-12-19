# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_maillage_cao.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-19 : hexas par balayage, éléments mélangés, MC12–MC14, lot M6a) ; 1.1 (2026-12-19 : *Surface par sélection nommée, MC11, lot M4) ; 1.0 (2026-12-19 : chantier mailleur, lot M3, MC1–MC10)
================================================================================

ROLE DU MODULE
--------------
Le MAILLAGE VOLUMIQUE d'une CAO, sans Gmsh ni Qt ni VTK (numpy seulement) :
  - les RÉGLAGES (taille globale, taille mini, ordre, finesse sur les
    courbures, raffinements locaux sur des sélections nommées), rangés dans
    le fichier modèle (clé « maillage », hub_fichier_modele) ;
  - le RÉSULTAT rendu par l'ouvrier Gmsh (nœuds, tétraèdres par pièce, nœuds
    et triangles de chaque face CAO, qualité), échangé par un .npz ;
  - l'écriture du maillage en .inp (format Abaqus/CalculiX), l'entrée
    qu'inp2rad sait déjà convertir en starter OpenRADIOSS, comme le .inp de
    PrePoMax aujourd'hui. Les sélections nommées y deviennent des *NSET,
    qu'inp2rad convertit en /GRNOD/NODE, et (1.1) des *SURFACE de faces
    d'éléments, qu'il convertit en /SURF/SEG (contacts, pressions).

PLACE DANS L'ARCHITECTURE
-------------------------
    mailleur/ouvrier_gmsh.py       « mailler » : Gmsh -> .npz (ce format)
    mailleur/hub_lanceur.py        lance l'ouvrier, relit le .npz
    mailleur/hub_maillage_cao.py   CE MODULE : réglages, résultat, .inp
    bureau/hub_gui_geometrie.py    section MAILLAGE de l'onglet CAO

INVARIANTS
----------
MC1 RÉGLAGES VALIDÉS : taille > 0, 0 < taille_min <= taille, ordre 1 ou 2,
    finesse entre 4 et 100 (éléments par tour sur une courbure), chaque
    raffinement nomme une sélection existante avec une taille > 0.
    ErreurMaillageCAO sinon, avec la valeur fautive.
MC2 IDENTITÉ DES FACES : l'ouvrier relit la CAO avec les MÊMES options que la
    lecture (OG7) ; les numéros de face du maillage sont donc ceux de la
    géométrie affichée et des sélections (GT2). Les volumes ne sont PAS
    fusionnés (pas de « fragment », qui renumérote) : deux pièces qui se
    touchent ont des maillages non conformes (contacts au lot M5).
MC3 Le résultat porte un numéro de FORMAT ; un autre numéro est refusé.
    Les tableaux sont validés (formes, indices) à la lecture.
MC4 Éléments : C3D4 (ordre 1) ou C3D10 (ordre 2). L'ordre des nœuds milieux
    de Gmsh (arêtes 01, 12, 20, 30, 32, 31) est remis dans celui d'Abaqus
    (01, 12, 20, 03, 13, 23) à l'écriture du .inp (ORDRE_C3D10).
MC5 QUALITÉ = « minSICN » de Gmsh par élément (1 = parfait, <= 0 = retourné).
    Les éléments sous SEUIL_QUALITE sont comptés et montrés.
MC6 ÉCRITURE DU .inp : atomique (temporaire puis remplacement) ; la 1re
    ligne porte MARQUE. Un .inp existant SANS cette marque (écrit par
    PrePoMax, à la main) n'est JAMAIS remplacé : ErreurMaillageCAO.
MC7 NOMS ABAQUS : pièces et sélections deviennent des noms sans espace ni
    accent (`nom_abaqus`), uniques ; le nom d'origine est rappelé en
    commentaire au-dessus du bloc.
MC8 MATÉRIAU PROVISOIRE : chaque pièce reçoit une *Solid section sur le
    matériau MATERIAU_PROVISOIRE (acier : 7,85e-9 t/mm³, 210000 MPa, 0,3),
    pour qu'inp2rad produise une /PART par pièce. Il se change ensuite dans
    la page Modèle (bibliothèque de matériaux, lot 6). Il est NOMMÉ pour
    qu'on ne le confonde pas avec un vrai choix.
MC10 Le .inp est en ASCII seul (commentaires compris, accents retirés) :
    inp2rad ou un autre outil peut le lire avec l'encodage du poste
    (cp1252 sous Windows), où certains octets UTF-8 n'existent pas.
MC11 (1.1) SURFACE d'une sélection : chaque triangle de peau de ses faces
    est rattaché au tétraèdre qui a ces trois sommets, avec le numéro de face
    Abaqus (S1 = 1-2-3, S2 = 1-4-2, S3 = 2-4-3, S4 = 3-4-1, sommets). Une
    face commune à deux pièces donne les deux côtés. Un triangle sans
    tétraèdre (surface hors volume) est compté et signalé.
MC12 (1.2) HEXAS PAR BALAYAGE (façon PrePoMax 2.6, description de Louis) :
    `hexas` = faces SOURCES (numéro, genre, repère, comme une sélection) ;
    chaque volume qui va d'une source à une face cible (extrusion,
    révolution, balayage) est maillé en couches d'hexaèdres (ou de prismes)
    par Gmsh (setExtrudedAutomatic), les autres en tétraèdres. `couches` = 0 :
    nombre de couches tiré de la taille. En ordre 2 : hexaèdres à 20 nœuds
    (C3D20, lus par inp2rad depuis la PR 40 : /BRIC20) ; les prismes à 15
    nœuds (C3D15) ne sont lus par personne et sont refusés par l'ouvrier
    (OG12).
MC13 (1.2) ÉLÉMENTS MÉLANGÉS : `elements` a autant de colonnes que le plus
    grand élément, complétées par -1 ; `elements_types` donne le nombre de
    nœuds de chacun (4 C3D4, 10 C3D10, 8 C3D8, 6 C3D6, 20 C3D20 :
    TYPES_ABAQUS). Les nœuds des hexaèdres et prismes linéaires ont le même
    ordre chez Gmsh et Abaqus ; C3D10 et C3D20 passent par ORDRE_C3D10 et
    ORDRE_C3D20 (MC4). Dans le .inp, un bloc *Element par (pièce, type), tous dans la
    même Elset de la pièce.
MC14 (1.2) PEAU : `peau` a 4 colonnes ; un triangle a -1 en 4e. Une face
    de *Surface se reconnaît à ses sommets triés : triangle (S1–S4 d'un
    tétraèdre, S1–S2 d'un prisme) ou quadrangle (S1–S6 d'un hexaèdre,
    S3–S5 d'un prisme), numérotation Abaqus (FACES_ABAQUS).
MC9 Une sélection nommée = l'union des nœuds de ses faces, bords compris
    (getNodes(2, face, includeBoundary=True)). Une face sans nœud (pas
    maillée) est signalée, jamais ignorée en silence.
================================================================================
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from coeur.hub_langue import tr

__version__ = "1.2"

FORMAT = 2                                           # 2 : éléments mélangés, peau à 4 colonnes (MC13, MC14)
SEUIL_QUALITE = 0.1                                  # MC5
MARQUE = "** SimulHub mailleur : fichier ecrit par SimulHub, reecrit a chaque maillage."
MATERIAU_PROVISOIRE = "MATERIAU_PROVISOIRE"         # MC8
# MC4 : rang Gmsh de chaque nœud, dans l'ordre Abaqus.
ORDRE_C3D10 = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]
# MC13 : type Abaqus d'après le nombre de nœuds.
TYPES_ABAQUS = {4: "C3D4", 10: "C3D10", 8: "C3D8", 6: "C3D6", 20: "C3D20"}
# MC4 : hexaèdre à 20 nœuds. Milieux Gmsh : 8 (0-1), 9 (0-3), 10 (0-4), 11 (1-2),
# 12 (1-5), 13 (2-3), 14 (2-6), 15 (3-7), 16 (4-5), 17 (4-7), 18 (5-6), 19 (6-7) ;
# Abaqus : 9-12 arêtes du bas 1-2, 2-3, 3-4, 4-1 ; 13-16 du haut ; 17-20 verticales.
ORDRE_C3D20 = [0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 13, 9, 16, 18, 19, 17, 10, 12, 14, 15]
# Ordre Abaqus des nœuds, par nombre de nœuds (None : même ordre que Gmsh).
ORDRES_ABAQUS = {10: ORDRE_C3D10, 20: ORDRE_C3D20}


class ErreurMaillageCAO(Exception):
    """Réglages invalides, résultat abîmé ou écriture refusée (MC1, MC3, MC6)."""


# =============================================================================
# Réglages (MC1)
# =============================================================================

@dataclass
class ReglagesMaillage:
    """Réglages d'un maillage tétraédrique (MC1). Tailles dans l'unité de la CAO."""
    taille: float
    taille_min: float
    ordre: int = 1
    finesse: int = 12
    raffinements: list[tuple[str, float]] = field(default_factory=list)   # (sélection, taille)
    hexas: list[dict] = field(default_factory=list)      # MC12 : {"face", "genre", "point"}
    couches: int = 0                                     # MC12 : 0 = d'après la taille

    @classmethod
    def par_defaut(cls, diagonale: float) -> "ReglagesMaillage":
        """Taille = diagonale / 20, arrondie à 2 chiffres significatifs."""
        taille = float(f"{max(diagonale, 1e-9) / 20:.2g}")
        return cls(taille=taille, taille_min=float(f"{taille / 20:.2g}"))

    def valider(self, selections: list[str] | None = None) -> None:
        """MC1 ; `selections` = noms des sélections nommées existantes."""
        if not self.taille > 0:
            raise ErreurMaillageCAO(tr("Taille des éléments : {valeur} (positive attendue).").format(valeur=self.taille))
        if not 0 < self.taille_min <= self.taille:
            raise ErreurMaillageCAO(tr("Taille mini : {valeur} (entre 0 et la taille des éléments).").format(
                valeur=self.taille_min))
        if self.ordre not in (1, 2):
            raise ErreurMaillageCAO(tr("Ordre : {valeur} (1 ou 2).").format(valeur=self.ordre))
        if not 4 <= self.finesse <= 100:
            raise ErreurMaillageCAO(tr("Finesse sur les courbures : {valeur} (de 4 à 100).").format(valeur=self.finesse))
        if not 0 <= self.couches <= 1000:
            raise ErreurMaillageCAO(tr("Couches : {valeur} (de 0 à 1000).").format(valeur=self.couches))
        connues = {n.lower() for n in (selections or [])}
        for nom, taille in self.raffinements:
            if selections is not None and nom.lower() not in connues:
                raise ErreurMaillageCAO(tr("Raffinement sur « {nom} » : pas de sélection de ce nom.").format(nom=nom))
            if not taille > 0:
                raise ErreurMaillageCAO(tr("Raffinement sur « {nom} » : taille {valeur} (positive attendue).").format(
                    nom=nom, valeur=taille))

    def en_dict(self) -> dict:
        """Pour la clé « maillage » du fichier modèle."""
        return {"taille": self.taille, "taille_min": self.taille_min, "ordre": self.ordre,
                "finesse": self.finesse,
                "raffinements": [{"selection": n, "taille": t} for n, t in self.raffinements],
                "hexas": [dict(h) for h in self.hexas], "couches": self.couches}

    @classmethod
    def de_dict(cls, donnees: dict) -> "ReglagesMaillage | None":
        """Réglages lus dans le fichier modèle, ou None s'il n'y en a pas."""
        if not donnees or "taille" not in donnees:
            return None
        try:
            return cls(taille=float(donnees["taille"]), taille_min=float(donnees["taille_min"]),
                       ordre=int(donnees.get("ordre", 1)), finesse=int(donnees.get("finesse", 12)),
                       raffinements=[(str(r["selection"]), float(r["taille"]))
                                     for r in donnees.get("raffinements", [])],
                       hexas=[{"face": int(h["face"]), "genre": str(h.get("genre", "")),
                               "point": None if h.get("point") is None else [float(v) for v in h["point"]]}
                              for h in donnees.get("hexas", [])],
                       couches=int(donnees.get("couches", 0)))
        except (KeyError, TypeError, ValueError) as erreur:
            raise ErreurMaillageCAO(tr("Réglages de maillage abîmés : {erreur}").format(erreur=erreur)) from erreur


# =============================================================================
# Résultat (MC3–MC5, MC9)
# =============================================================================

@dataclass
class MaillageCAO:
    """Maillage rendu par l'ouvrier (voir l'en-tête).

    Tableaux :
        noeuds_ids (n,)          numéros Gmsh des nœuds
        noeuds (n, 3)            coordonnées
        elements_ids (m,)        numéros Gmsh des éléments
        elements (m, k)          RANGS dans `noeuds` (ordre Gmsh), complétés par -1 (MC13)
        elements_types (m,)      nombre de nœuds de chaque élément (TYPES_ABAQUS)
        elements_pieces (m,)     numéro du volume CAO de chaque élément
        qualites (m,)            minSICN (MC5)
        faces_tags, faces_debuts, faces_noeuds   nœuds (rangs) de chaque face
                                 CAO, en lignes compressées : ceux de la face
                                 faces_tags[i] sont faces_noeuds[debuts[i]:debuts[i+1]]
        peau (t, 4), peau_faces (t,)   triangles (4e = -1) et quadrangles de surface (rangs, sommets) et
                                 leur face CAO, pour l'affichage
    """
    ordre: int = 1
    noeuds_ids: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    noeuds: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))
    elements_ids: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    elements: np.ndarray = field(default_factory=lambda: np.zeros((0, 4), dtype=np.int64))
    elements_pieces: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    elements_types: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    qualites: np.ndarray = field(default_factory=lambda: np.zeros(0))
    faces_tags: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    faces_debuts: np.ndarray = field(default_factory=lambda: np.zeros(1, dtype=np.int64))
    faces_noeuds: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    peau: np.ndarray = field(default_factory=lambda: np.zeros((0, 4), dtype=np.int64))
    peau_faces: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    reglages: dict = field(default_factory=dict)
    avertissements: list[str] = field(default_factory=list)
    version_gmsh: str = ""

    @property
    def type_abaqus(self) -> str:
        """Types Abaqus présents, du plus nombreux au moins nombreux (MC13)."""
        return ", ".join(t for t, _n in self.composition()) or ("C3D10" if self.ordre == 2 else "C3D4")

    def composition(self) -> list[tuple[str, int]]:
        """[(type Abaqus, nombre)] (MC13)."""
        valeurs, nombres = np.unique(self.elements_types, return_counts=True)
        return sorted(((TYPES_ABAQUS.get(int(v), f"?{int(v)}"), int(n)) for v, n in zip(valeurs, nombres)),
                      key=lambda c: -c[1])

    def noeuds_de_faces(self, faces) -> tuple[np.ndarray, list[int]]:
        """(rangs des nœuds des faces, faces sans nœud) — MC9."""
        position = {int(t): i for i, t in enumerate(self.faces_tags)}
        morceaux, vides = [], []
        for face in faces:
            i = position.get(int(face))
            bloc = (self.faces_noeuds[self.faces_debuts[i]:self.faces_debuts[i + 1]]
                    if i is not None else np.zeros(0, dtype=np.int64))
            if not len(bloc):
                vides.append(int(face))
            morceaux.append(bloc)
        rangs = np.unique(np.concatenate(morceaux)) if morceaux else np.zeros(0, dtype=np.int64)
        return rangs, vides

    def resume(self) -> dict:
        """Chiffres pour l'interface (MC5)."""
        q = self.qualites
        return {"noeuds": int(len(self.noeuds)), "elements": int(len(self.elements)),
                "type": self.type_abaqus, "pieces": int(len(np.unique(self.elements_pieces))),
                "qualite_min": float(q.min()) if len(q) else 0.0,
                "qualite_moyenne": float(q.mean()) if len(q) else 0.0,
                "mauvais": int((q < SEUIL_QUALITE).sum()),
                "avertissements": list(self.avertissements), "version_gmsh": self.version_gmsh}


_TABLEAUX = ("noeuds_ids", "noeuds", "elements_ids", "elements", "elements_pieces", "elements_types", "qualites",
             "faces_tags", "faces_debuts", "faces_noeuds", "peau", "peau_faces")


def ecrire(maillage: MaillageCAO, chemin: str | Path) -> Path:
    """Écrit le résultat en .npz (temporaire puis remplacement)."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    meta = {"format": FORMAT, "ordre": maillage.ordre, "reglages": maillage.reglages,
            "avertissements": maillage.avertissements, "version_gmsh": maillage.version_gmsh}
    temporaire = chemin.with_name(chemin.name + ".tmp.npz")
    np.savez_compressed(temporaire, meta=np.array(json.dumps(meta, ensure_ascii=False)),
                        **{n: getattr(maillage, n) for n in _TABLEAUX})
    os.replace(temporaire, chemin)
    return chemin


def lire(chemin: str | Path) -> MaillageCAO:
    """Relit un résultat (MC3) ; ErreurMaillageCAO s'il est abîmé ou d'un autre format."""
    try:
        with np.load(chemin, allow_pickle=False) as donnees:
            meta = json.loads(str(donnees["meta"]))
            if meta.get("format") != FORMAT:
                raise ErreurMaillageCAO(tr("Maillage d'un autre format : {fichier}").format(fichier=Path(chemin).name))
            m = MaillageCAO(ordre=int(meta["ordre"]), reglages=meta.get("reglages", {}),
                            avertissements=list(meta.get("avertissements", [])),
                            version_gmsh=meta.get("version_gmsh", ""),
                            **{n: np.asarray(donnees[n]) for n in _TABLEAUX})
    except ErreurMaillageCAO:
        raise
    except (OSError, KeyError, ValueError) as erreur:
        raise ErreurMaillageCAO(tr("Maillage illisible : {fichier} ({erreur})").format(
            fichier=Path(chemin).name, erreur=erreur)) from erreur
    n = len(m.noeuds)
    valide = (m.noeuds.shape == (n, 3) and len(m.noeuds_ids) == n
              and m.elements.ndim == 2 and m.peau.ndim == 2 and m.peau.shape[1] == 4
              and len(m.elements_ids) == len(m.elements) == len(m.elements_pieces) == len(m.qualites)
              == len(m.elements_types)
              and set(np.unique(m.elements_types).tolist()) <= set(TYPES_ABAQUS)
              and len(m.faces_debuts) == len(m.faces_tags) + 1
              and (not len(m.faces_debuts) or m.faces_debuts[-1] == len(m.faces_noeuds))
              and len(m.peau) == len(m.peau_faces))
    if valide and len(m.elements):
        colonnes = np.arange(m.elements.shape[1])
        utiles = colonnes[None, :] < m.elements_types[:, None]            # MC13 : -1 seulement après
        if m.elements_types.max() > m.elements.shape[1] or (m.elements[utiles] < 0).any() \
                or (m.elements[~utiles] != -1).any():
            valide = False
    for tableau in (m.elements, m.faces_noeuds, m.peau):
        if len(tableau) and tableau.max() >= n:
            valide = False
    if len(m.faces_noeuds) and m.faces_noeuds.min() < 0 or len(m.peau) and (m.peau[:, :3] < 0).any():
        valide = False
    if not valide:
        raise ErreurMaillageCAO(tr("Maillage abîmé : {fichier}").format(fichier=Path(chemin).name))
    return m


# =============================================================================
# Écriture du .inp (MC4, MC6–MC9)
# =============================================================================

def nom_abaqus(nom: str, pris: set[str]) -> str:
    """Nom sans accent ni espace, unique dans `pris` (sans la casse), qu'il complète (MC7)."""
    simple = ascii_seul(nom)
    simple = re.sub(r"[^A-Za-z0-9_\-]+", "_", simple).strip("_") or "SANS_NOM"
    if simple[0].isdigit():
        simple = "N_" + simple
    candidat, n = simple, 2
    while candidat.lower() in pris:
        candidat, n = f"{simple}_{n}", n + 1
    pris.add(candidat.lower())
    return candidat


# MC11 : sommets (rangs 0-3) de chaque face Abaqus d'un tétraèdre.
FACES_TETRA = {"S1": (0, 1, 2), "S2": (0, 3, 1), "S3": (1, 3, 2), "S4": (2, 3, 0)}
# MC14 : faces Abaqus de chaque type, par nombre de nœuds (rangs 0-based des coins).
FACES_ABAQUS = {
    4: FACES_TETRA, 10: FACES_TETRA,
    20: {"S1": (0, 1, 2, 3), "S2": (4, 7, 6, 5), "S3": (0, 4, 5, 1),
         "S4": (1, 5, 6, 2), "S5": (2, 6, 7, 3), "S6": (3, 7, 4, 0)},
    8: {"S1": (0, 1, 2, 3), "S2": (4, 7, 6, 5), "S3": (0, 4, 5, 1),
        "S4": (1, 5, 6, 2), "S5": (2, 6, 7, 3), "S6": (3, 7, 4, 0)},
    6: {"S1": (0, 1, 2), "S2": (3, 5, 4), "S3": (0, 3, 4, 1), "S4": (1, 4, 5, 2), "S5": (2, 5, 3, 0)},
}


def faces_d_elements(maillage: MaillageCAO, faces) -> tuple[list[tuple[int, str]], int]:
    """(élément, « S1 »…« S6 ») des facettes de peau (triangles et quadrangles)
    des faces CAO `faces`, et le nombre de facettes sans élément (MC11, MC14)."""
    garder = np.isin(maillage.peau_faces, np.asarray(list(faces), dtype=np.int64))
    facettes = maillage.peau[garder]
    if not len(facettes):
        return [], 0
    # Index de toutes les faces d'éléments, par sommets triés.
    index: dict[tuple, list] = {}
    for k in np.unique(maillage.elements_types).tolist():
        rangs = np.flatnonzero(maillage.elements_types == k)
        for nom, coins in FACES_ABAQUS[int(k)].items():
            cles = np.sort(maillage.elements[np.ix_(rangs, coins)], axis=1)
            for cle, e in zip(map(tuple, cles.tolist()), rangs.tolist()):
                index.setdefault(cle, []).append((e, nom))
    rendu, orphelins = [], 0
    for facette in facettes.tolist():
        sommets = tuple(sorted(v for v in facette if v >= 0))
        trouves = index.get(sommets)
        if not trouves:
            orphelins += 1
            continue
        rendu += [(int(maillage.elements_ids[e]), nom) for e, nom in trouves]
    return sorted(set(rendu)), orphelins


def ascii_seul(texte: str) -> str:
    """Texte sans accent ni caractère hors ASCII (MC10)."""
    return unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode("ascii")


def _ligne_element(maillage: MaillageCAO, e: int, k: int) -> str:
    """Ligne *Element de l'élément de rang `e`, à `k` nœuds (ordre Abaqus, MC4)."""
    rangs = maillage.elements[e, :k]
    if k in ORDRES_ABAQUS:
        rangs = rangs[ORDRES_ABAQUS[k]]
    numeros = [str(int(v)) for v in maillage.noeuds_ids[rangs]]
    # Abaqus : 16 entrées par ligne au plus (numéro d'élément compris) ; on coupe par 8 nœuds.
    texte = ",\n".join(", ".join(numeros[i:i + 8]) for i in range(0, len(numeros), 8))
    return f"{int(maillage.elements_ids[e])}, {texte}"


def texte_inp(maillage: MaillageCAO, noms_pieces: dict[int, str],
              selections: list[tuple[str, list[int]]], source: str = "") -> tuple[str, list[str]]:
    """Texte du .inp et remarques (faces sans nœud, MC9).

    `selections` : (nom, faces CAO) de chaque sélection nommée."""
    remarques: list[str] = []
    lignes = [MARQUE, "*Heading", ascii_seul(f"SimulHub - maillage de {source}").rstrip(), "**", "*Node"]
    ids = maillage.noeuds_ids
    for i, (x, y, z) in zip(ids, maillage.noeuds):
        lignes.append(f"{int(i)}, {x:.8E}, {y:.8E}, {z:.8E}")
    pris: set[str] = {MATERIAU_PROVISOIRE.lower()}
    elsets: list[str] = []
    for piece in sorted(set(maillage.elements_pieces.tolist())):
        nom = nom_abaqus(noms_pieces.get(piece, f"Solide {piece}"), pris)
        elsets.append(nom)
        lignes.append(ascii_seul(f"** Piece : {noms_pieces.get(piece, f'Solide {piece}')} (volume CAO {piece})"))
        dans_piece = maillage.elements_pieces == piece
        for k in sorted(set(maillage.elements_types[dans_piece].tolist()), reverse=True):   # MC13
            lignes.append(f"*Element, Type={TYPES_ABAQUS[k]}, Elset={nom}")
            for e in np.flatnonzero(dans_piece & (maillage.elements_types == k)):
                lignes.append(_ligne_element(maillage, e, k))
    for nom, faces in selections:
        rangs, vides = maillage.noeuds_de_faces(faces)
        if vides:
            remarques.append(tr("« {nom} » : face(s) sans nœud {faces}").format(
                nom=nom, faces=", ".join(map(str, vides))))
        if not len(rangs):
            continue
        lignes.append(ascii_seul(f"** Selection nommee : {nom}"))
        nom_inp = nom_abaqus(nom, pris)
        lignes.append(f"*Nset, Nset={nom_inp}")
        numeros = ids[rangs]
        for debut in range(0, len(numeros), 16):
            lignes.append(", ".join(str(int(v)) for v in numeros[debut:debut + 16]))
        cotes, orphelins = faces_d_elements(maillage, faces)            # MC11
        if orphelins:
            remarques.append(tr("« {nom} » : {nombre} facette(s) sans élément volumique, hors surface").format(
                nom=nom, nombre=orphelins))
        if cotes:
            lignes.append(f"*Surface, Name={nom_inp}, Type=Element")
            lignes += [f"{e}, {cote}" for e, cote in cotes]
    lignes += ["**", f"** {MATERIAU_PROVISOIRE} : a remplacer dans la page Modele (bibliotheque).",
               f"*Material, Name={MATERIAU_PROVISOIRE}", "*Density", "7.85E-09", "*Elastic", "210000, 0.3"]
    for nom in elsets:
        lignes.append(f"*Solid section, Elset={nom}, Material={MATERIAU_PROVISOIRE}")
    return "\n".join(lignes) + "\n", remarques


def ecrire_inp(chemin: str | Path, texte: str) -> Path:
    """Écrit le .inp (MC6) : refuse de remplacer un fichier sans MARQUE."""
    chemin = Path(chemin)
    if chemin.exists():
        try:
            with open(chemin, encoding="utf-8", errors="replace") as flux:
                premiere = flux.readline().rstrip("\r\n")
        except OSError as erreur:
            raise ErreurMaillageCAO(str(erreur)) from erreur
        if premiere != MARQUE:
            raise ErreurMaillageCAO(tr("{fichier} existe et n'a pas été écrit par le mailleur de SimulHub "
                                       "(PrePoMax, à la main…) : il n'est pas remplacé. Renommez-le ou "
                                       "déplacez-le, puis recommencez.").format(fichier=chemin.name))
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_name(chemin.name + ".tmp")
    try:
        temporaire.write_text(texte, encoding="ascii", errors="replace", newline="\n")
        os.replace(temporaire, chemin)
    finally:
        if temporaire.exists():
            temporaire.unlink()
    return chemin
