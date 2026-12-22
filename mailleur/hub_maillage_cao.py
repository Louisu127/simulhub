# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_maillage_cao.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.13 (M8, pyramide linéaire) ; 1.12 (autonomie des tailles par pièce) ; 1.11 (maillage par pièce) ; 1.10 (M8, prismes quadratiques) ; 1.8 (OG18, fermeture commune des secteurs collés) ; 1.7 (empreinte et résolution des entités du maillage) ; 1.6 (2026-12-20 : sélections de points et de pièces, points de référence et groupes des liaisons rigides, MC20–MC21) ; 1.5 (2026-12-19 : noms écrits dans le .inp rendus à l'appelant, MC19, onglet Modèle) ; 1.4 (2026-12-19 : réglages en lignes désactivables pour l'arbre de construction, MC18, rapport par ligne) ; 1.3 (2026-12-19 : révolution complète et assemblages, MC15–MC17, lots M6b et M5) ; 1.2 (2026-12-19 : hexas par balayage, éléments mélangés, MC12–MC14, lot M6a) ; 1.1 (2026-12-19 : *Surface par sélection nommée, MC11, lot M4) ; 1.0 (2026-12-19 : chantier mailleur, lot M3, MC1–MC10)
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
    nombre de couches tiré de `taille_balayage` (0 = la taille des
    éléments), qui est la taille MAXI le long du balayage : pour une
    révolution, Gmsh la mesure sur le plus grand rayon (essai : quart de
    tube de rayons 20 et 30, taille 4 -> 12 couches, 3,9 dehors et 2,6
    dedans), comme la « taille maxi des secteurs » de PrePoMax. En ordre 2 : hexaèdres à 20 nœuds
    (C3D20) et prismes à 15 nœuds (C3D15), écrits en /BRIC20
    par le Starter natif et par inp2rad (PR 45).
MC13 (1.2) ÉLÉMENTS MÉLANGÉS : `elements` a autant de colonnes que le plus
    grand élément, complétées par -1 ; `elements_types` donne le nombre de
    nœuds de chacun (4 C3D4, 10 C3D10, 8 C3D8, 6 C3D6, 15 C3D15, 20 C3D20 :
    TYPES_ABAQUS). Les nœuds des hexaèdres et prismes linéaires ont le même
    ordre chez Gmsh et Abaqus ; C3D10, C3D15 et C3D20 passent par
    ORDRES_ABAQUS (MC4). Dans le .inp, un bloc *Element par (pièce, type), tous dans la
    même Elset de la pièce.
MC14 (1.2) PEAU : `peau` a 4 colonnes ; un triangle a -1 en 4e. Une face
    de *Surface se reconnaît à ses sommets triés : triangle (S1–S4 d'un
    tétraèdre, S1–S2 d'un prisme) ou quadrangle (S1–S6 d'un hexaèdre,
    S3–S5 d'un prisme), numérotation Abaqus (FACES_ABAQUS).
MC15 (1.3) RÉVOLUTION COMPLÈTE (lot M6b, façon PrePoMax 2.6) : on maille
    un quart (ou 1/k) de pièce de révolution par balayage, puis
    `completer_revolution` recopie le volume k fois autour de l'axe ; les
    nœuds des plans de coupe se raccordent (la cible de la copie j est la
    source de la copie j+1) et ceux de l'axe ne sont pas dupliqués. Les
    faces CAO des copies gardent leur numéro : une sélection sur la face
    extérieure du quart vaut pour tout le tour. Les deux faces de coupe
    deviennent intérieures : plus de nœuds ni de peau. `trouver_revolution`
    trouve la cible, l'axe (donné par une arête, ou intersection des plans
    source et cible) et l'angle, en vérifiant nœud par nœud que la rotation
    envoie la source sur la cible ; sinon rien (pas une révolution).
    `revolution_complete` et `axe` (deux points, ou None = automatique)
    sont dans les réglages.
MC16 (1.3) LIAISONS (lot M5) : `liaisons` = [{"genre", "a", "b"}], a et b
    = faces repérées (face, genre, point, comme une sélection), genre
    « collee » (nœuds communs, OG15 de l'ouvrier) ou « contact » (deux
    *Surface CONTACT_<n>_A et CONTACT_<n>_B dans le .inp, à relier ensuite
    dans la page Modèle). Une liaison collée dont les faces ne partagent
    aucun nœud après maillage est signalée (jeu entre les pièces, ou faces
    qui ne coïncident pas).
MC17 (1.3) CÔTÉ D'UNE SURFACE : `faces_d_elements` peut se limiter aux
    éléments de certaines pièces : sur une face commune à deux pièces
    collées, la *Surface d'une sélection ne prend que le côté de la pièce
    qui porte la face choisie.
MC18 (1.4) LIGNES DE RÉGLAGE (arbre de construction façon PrePoMax,
    demande de Louis) : raffinements, balayages et liaisons sont des
    LIGNES, chacune avec « actif ». Un balayage porte ses propres faces de
    départ, couches, taille le long du balayage, et pour une révolution le
    tour complet et l'axe (MC12 et MC15 valent par ligne). Une face ne
    peut être le départ que d'une seule ligne active. Seules les lignes
    actives vont à l'ouvrier (`pour_ouvrier`). Un ancien fichier (clés
    hexas, couches, taille_balayage, revolution_complete, axe) devient une
    seule ligne (`balayages_lus`). `MaillageCAO.rapport` dit, par nom de
    ligne, les volumes balayés, ceux restés en tétraèdres et ceux complétés
    sur 360°.
MC19 (1.5) NOMS DU .inp : `texte_inp(..., noms=...)` rend les noms Elset
    des pièces et Nset des sélections tels qu'écrits (MC7). inp2rad garde
    ces noms comme titres des /PART et /GRNOD/NODE (essai : « Solide_1 »,
    « Dessus_socle ») : mailleur/hub_definitions_cao s'en sert pour
    retrouver les cartes.
MC20 (1.6) Une sélection peut aussi tenir des POINTS CAO (coordonnées du
    sommet ; le nœud retenu est celui du maillage le plus proche, à moins
    de TOLERANCE_POINT fois la diagonale : Gmsh pose toujours un nœud sur
    chaque sommet) et des PIÈCES ENTIÈRES (tous les nœuds de leurs
    éléments). La *Surface ne vient que des faces. Un point sans nœud
    proche est signalé (remarque), jamais ignoré en silence.
MC21 (1.6) POINTS DE RÉFÉRENCE : nœuds AJOUTÉS au .inp, numérotés après le
    plus grand nœud du maillage, chacun dans son propre *Nset (son nom) ;
    groupes des LIAISONS RIGIDES : un *Nset (nom de la liaison) = union des
    nœuds de ses sélections. `noms` rend {"references": {nom: {"noeud", "nset"}},
    "rigides": {nom: nset}} : hub_definitions_cao compose ensuite /RBODY,
    /RBE2 ou /RBE3 dans le .rad (inp2rad n'écrit pas de /RBE2).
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

from coeur.hub_langue import marquer, tr

__version__ = "1.13"

FORMAT = 2                                           # 2 : éléments mélangés, peau à 4 colonnes (MC13, MC14)
SEUIL_QUALITE = 0.1                                  # MC5
TOLERANCE_POINT = 1e-6                               # MC20 : fraction de la diagonale
MARQUE = "** SimulHub mailleur : fichier ecrit par SimulHub, reecrit a chaque maillage."
MATERIAU_PROVISOIRE = "MATERIAU_PROVISOIRE"         # MC8
# MC4 : rang Gmsh de chaque nœud, dans l'ordre Abaqus.
ORDRE_C3D10 = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]
# MC13 : type Abaqus d'après le nombre de nœuds.
TYPES_ABAQUS = {4: "C3D4", 5: "C3D5", 10: "C3D10", 8: "C3D8", 6: "C3D6", 15: "C3D15", 20: "C3D20"}
# MC4 : hexaèdre à 20 nœuds. Milieux Gmsh : 8 (0-1), 9 (0-3), 10 (0-4), 11 (1-2),
# 12 (1-5), 13 (2-3), 14 (2-6), 15 (3-7), 16 (4-5), 17 (4-7), 18 (5-6), 19 (6-7) ;
# Abaqus : 9-12 arêtes du bas 1-2, 2-3, 3-4, 4-1 ; 13-16 du haut ; 17-20 verticales.
ORDRE_C3D20 = [0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 13, 9, 16, 18, 19, 17, 10, 12, 14, 15]
# Ordre Abaqus des nœuds, par nombre de nœuds (None : même ordre que Gmsh).
ORDRE_C3D15 = [0, 1, 2, 3, 4, 5, 6, 9, 7, 12, 14, 13, 8, 10, 11]
ORDRES_ABAQUS = {10: ORDRE_C3D10, 15: ORDRE_C3D15, 20: ORDRE_C3D20}


class ErreurMaillageCAO(Exception):
    """Réglages invalides, résultat abîmé ou écriture refusée (MC1, MC3, MC6)."""


# =============================================================================
# Réglages (MC1)
# =============================================================================

GENRES_LIAISON = ("collee", "contact")              # MC16
GENRES_BALAYAGE = ("extrusion", "revolution")       # MC18
NOMS_BALAYAGE = {"extrusion": marquer("Extrusion {numero}"), "revolution": marquer("Révolution {numero}")}   # MC18, nom par défaut


def _face_reperee(donnees: dict) -> dict:
    """Face repérée lue (face, genre, point) : comme une face de sélection."""
    from mailleur.hub_fichier_modele import _de_dict, _en_dict
    repere = _en_dict(_de_dict(donnees))
    if donnees.get("perdue", False):
        repere["perdue"] = True
    return repere


def _axe_lu(axe) -> list | None:
    return None if axe is None else [[float(v) for v in p] for p in axe]


def balayage(genre: str, faces: list[dict], nom: str = "", couches: int = 0, taille: float = 0.0,
             complet: bool = False, axe: list | None = None, actif: bool = True, faces_perdues=()) -> dict:
    """Une ligne « balayage » des réglages (MC18) : extrusion ou révolution
    depuis `faces` (faces repérées), avec son nombre de couches (0 = d'après
    `taille`, 0 = la taille de la pièce), et pour une révolution le tour complet
    et l'axe (deux points, ou None = automatique). Une face donnée par son
    seul numéro (réglages envoyés à l'ouvrier) est acceptée."""
    ligne = {"nom": str(nom), "genre": str(genre), "actif": bool(actif),
            "faces": [_face_reperee(f if isinstance(f, dict) else {"face": f}) for f in faces], "couches": int(couches), "taille": float(taille),
            "complet": bool(complet), "axe": _axe_lu(axe)}
    if faces_perdues:
        ligne["faces_perdues"] = [_face_reperee(f) for f in faces_perdues]
    return ligne


def balayages_lus(donnees: dict) -> list[dict]:
    """Lignes de balayage d'un dictionnaire de réglages (MC18). Un fichier
    écrit avant les lignes (clés « hexas », « couches », « taille_balayage »,
    « revolution_complete », « axe ») donne UNE ligne qui reprend ces
    réglages : extrusion, ou révolution si le tour complet était demandé."""
    if "balayages" in donnees:
        return [balayage(b["genre"], b.get("faces", []), b.get("nom", ""), b.get("couches", 0),
                         b.get("taille", 0.0), b.get("complet", False), b.get("axe"), b.get("actif", True),
                         b.get("faces_perdues", [])) for b in donnees["balayages"]]
    hexas = donnees.get("hexas") or []
    if not hexas and not donnees.get("hexas_perdues"):
        return []
    complet = bool(donnees.get("revolution_complete", False))
    genre = "revolution" if complet else "extrusion"
    # Dans le .json de l'ouvrier, les anciennes sources étaient des numéros seuls.
    faces = [h if isinstance(h, dict) else {"face": int(h)} for h in hexas]
    return [balayage(genre, faces, NOMS_BALAYAGE[genre].format(numero=1), donnees.get("couches", 0),
                     donnees.get("taille_balayage", 0.0), complet, donnees.get("axe"),
                     faces_perdues=donnees.get("hexas_perdues", []))]


def _raffinement_lu(r) -> dict:
    """{"selection", "taille", "actif"} depuis un dictionnaire ou un couple (MC18)."""
    if isinstance(r, dict):
        return {"selection": str(r["selection"]), "taille": float(r["taille"]), "actif": bool(r.get("actif", True))}
    nom, taille = r
    return {"selection": str(nom), "taille": float(taille), "actif": True}


@dataclass
class ReglagesMaillage:
    """Réglages d'un maillage (MC1, MC18). Tailles dans l'unité de la CAO.

    par_piece contient les paramètres propres à chaque volume. Les quatre
    champs historiques servent à lire les anciennes études et à initialiser
    une fiche. Ils ne sont jamais émis en présence de fiches par pièce.

    (1.4) Chaque réglage local est une LIGNE qu'on peut désactiver :
    `raffinements` = [{"selection", "taille", "actif"}] (un couple
    (sélection, taille) est accepté et converti), `balayages` = lignes de
    `balayage()`, `liaisons` = [{"genre", "a", "b", "actif"}]."""
    taille: float = 1.0       # Compatibilité des anciens .shm uniquement
    taille_min: float = 0.05
    ordre: int = 1
    finesse: int = 12
    raffinements: list[dict] = field(default_factory=list)   # MC18
    balayages: list[dict] = field(default_factory=list)      # MC18 (MC12, MC15 par ligne)
    liaisons: list[dict] = field(default_factory=list)       # MC16 : {"genre", "a", "b", "actif"}

    par_piece: dict[int, dict] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.raffinements = [_raffinement_lu(r) for r in self.raffinements]
        self.liaisons = [{"genre": str(l["genre"]), "a": _face_reperee(l["a"]), "b": _face_reperee(l["b"]),
                          "actif": bool(l.get("actif", True))} for l in self.liaisons]

    @classmethod
    def par_defaut(cls, diagonale: float) -> "ReglagesMaillage":
        """Taille = diagonale / 20, arrondie à 2 chiffres significatifs."""
        taille = float(f"{max(diagonale, 1e-9) / 20:.2g}")
        return cls(taille=taille, taille_min=float(f"{taille / 20:.2g}"))

    def dimensions(self):
        return dict(taille=self.taille, taille_min=self.taille_min, ordre=self.ordre, finesse=self.finesse)

    @classmethod
    def pour_geometrie(cls, geometrie, donnees):
        """Une fiche autonome par volume, initialisée selon sa propre boîte.

        Une ancienne taille générale ne devient pas une taille locale fictive.
        Seuls l'ordre et la finesse historiques sont copiés lors de la
        migration, pour préserver les choix de formulation. Les fiches
        existantes restent intactes, y compris les identités à réparer.
        """
        anciens = cls.de_dict(donnees)
        r = anciens or cls()
        migration = anciens is not None and not r.par_piece
        for tag, piece in sorted(geometrie.pieces.items()):
            if tag <= 0 or tag in r.par_piece:
                continue
            triangles = geometrie.triangles[geometrie.triangles_de_faces(piece.faces)]
            points = geometrie.points[triangles.ravel()]
            diagonale = float(np.linalg.norm(np.ptp(points, axis=0))) if len(points) else 1.
            valeurs = cls.par_defaut(max(0.04, diagonale)).dimensions()
            if migration:
                valeurs.update(ordre=r.ordre, finesse=r.finesse)
            r.par_piece[tag] = valeurs
        return r

    def _parametres(self):
        if self.par_piece:
            return {"par_piece": {str(t): dict(v) for t, v in sorted(self.par_piece.items())}}
        return self.dimensions()

    @staticmethod
    def _valider_dimensions(taille, taille_min, ordre, finesse):
        if not np.isfinite(taille) or not taille > 0:
            raise ErreurMaillageCAO(tr("Taille des éléments : {valeur} (positive attendue).").format(valeur=taille))
        if not 0 < taille_min <= taille:
            raise ErreurMaillageCAO(tr("Taille mini : {valeur} (entre 0 et la taille des éléments).").format(
                valeur=taille_min))
        if ordre not in (1, 2):
            raise ErreurMaillageCAO(tr("Ordre : {valeur} (1 ou 2).").format(valeur=ordre))
        if not 4 <= finesse <= 100:
            raise ErreurMaillageCAO(tr("Finesse sur les courbures : {valeur} (de 4 à 100).").format(valeur=finesse))

    def valider(self, selections: list[str] | None = None) -> None:
        """MC1, MC18 ; `selections` = noms des sélections nommées existantes.
        Les lignes désactivées sont validées aussi : on peut les réactiver."""
        if not self.par_piece:
            self._valider_dimensions(**self.dimensions())
        for tag, valeurs in self.par_piece.items():
            if tag <= 0:
                continue  # fiche d'une ancienne identité, jamais envoyée à Gmsh
            try:
                self._valider_dimensions(**valeurs)
            except ErreurMaillageCAO as erreur:
                raise ErreurMaillageCAO(tr("Pièce {piece} · {motif}").format(piece=tag, motif=erreur)) from erreur
        prises: dict[int, str] = {}
        for numero, b in enumerate(self.balayages, start=1):
            nom = b.get("nom") or str(numero)
            if b.get("genre") not in GENRES_BALAYAGE:
                raise ErreurMaillageCAO(tr("{nom} : genre « {genre} » inconnu (extrusion ou revolution).").format(
                    nom=nom, genre=b.get("genre")))
            if not b.get("taille", 0) >= 0:
                raise ErreurMaillageCAO(tr("{nom} : taille le long du balayage {valeur} (positive, ou 0).").format(
                    nom=nom, valeur=b.get("taille")))
            if not 0 <= b.get("couches", 0) <= 1000:
                raise ErreurMaillageCAO(tr("{nom} : couches {valeur} (de 0 à 1000).").format(
                    nom=nom, valeur=b.get("couches")))
            axe = b.get("axe")
            if axe is not None and (len(axe) != 2 or any(len(p) != 3 for p in axe) or np.allclose(axe[0], axe[1])):
                raise ErreurMaillageCAO(tr("{nom} : axe de révolution, deux points distincts attendus.").format(nom=nom))
            if not b.get("actif", True):
                continue
            if b.get("faces_perdues"):
                raise ErreurMaillageCAO(tr("{nom} : faces de départ à réparer ou ligne à désactiver.").format(nom=nom))
            for f in b.get("faces", []):                       # MC18 : une face, une seule ligne active
                face = int(f["face"])
                if face in prises:
                    raise ErreurMaillageCAO(tr("Face {face} : départ de « {a} » et de « {b} » ; "
                                               "désactivez l'une des deux lignes.").format(face=face, a=prises[face], b=nom))
                prises[face] = nom
        for liaison in self.liaisons:
            if liaison.get("genre") not in GENRES_LIAISON:
                raise ErreurMaillageCAO(tr("Liaison : genre « {genre} » inconnu (collee ou contact).").format(
                    genre=liaison.get("genre")))
            if liaison.get("actif", True) and any(liaison[c].get("perdue", False) for c in ("a", "b")):
                raise ErreurMaillageCAO(tr("Liaison à réparer : face non reconnue. Remplacez les faces, désactivez ou supprimez la liaison."))
        connues = {n.lower() for n in (selections or [])}
        for r in map(_raffinement_lu, self.raffinements):
            nom, taille = r["selection"], r["taille"]
            if r["actif"] and selections is not None and nom.lower() not in connues:
                raise ErreurMaillageCAO(tr("Raffinement sur « {nom} » : pas de sélection de ce nom.").format(nom=nom))
            if not taille > 0:
                raise ErreurMaillageCAO(tr("Raffinement sur « {nom} » : taille {valeur} (positive attendue).").format(
                    nom=nom, valeur=taille))

    def en_dict(self) -> dict:
        """Pour la clé « maillage » du fichier modèle."""
        return {**self._parametres(),
                "raffinements": [_raffinement_lu(r) for r in self.raffinements],
                "balayages": [balayage(b["genre"], b["faces"], b.get("nom", ""), b.get("couches", 0),
                                       b.get("taille", 0.0), b.get("complet", False), b.get("axe"),
                                       b.get("actif", True), b.get("faces_perdues", [])) for b in self.balayages],
                "liaisons": [{"genre": l["genre"], "a": dict(l["a"]), "b": dict(l["b"]), "actif": l["actif"]}
                             for l in self.liaisons]}

    @classmethod
    def de_dict(cls, donnees: dict) -> "ReglagesMaillage | None":
        """Réglages lus dans le fichier modèle, ou None s'il n'y en a pas.
        Les anciens fichiers (avant les lignes, MC18) sont convertis."""
        if not donnees or ("taille" not in donnees and "par_piece" not in donnees):
            return None
        try:
            pieces = {}
            if "par_piece" in donnees:
                if not isinstance(donnees["par_piece"], dict) or not donnees["par_piece"]:
                    raise ValueError("par_piece")
                for tag, valeurs in donnees["par_piece"].items():
                    if not isinstance(valeurs, dict) or not int(tag) or int(tag) in pieces:
                        raise ValueError(tag)
                    pieces[int(tag)] = dict(taille=float(valeurs["taille"]), taille_min=float(valeurs["taille_min"]),
                                            ordre=int(valeurs["ordre"]), finesse=int(valeurs["finesse"]))
            anciens = {} if pieces else dict(taille=float(donnees["taille"]), taille_min=float(donnees["taille_min"]),
                                              ordre=int(donnees.get("ordre", 1)), finesse=int(donnees.get("finesse", 12)))
            return cls(par_piece=pieces, **anciens,
                       raffinements=list(donnees.get("raffinements", [])),
                       balayages=balayages_lus(donnees),
                       liaisons=list(donnees.get("liaisons", [])))
        except (KeyError, TypeError, ValueError) as erreur:
            raise ErreurMaillageCAO(tr("Réglages de maillage abîmés : {erreur}").format(erreur=erreur)) from erreur

    def pour_ouvrier(self, faces_de_selection: dict[str, list[int]]) -> dict:
        """Réglages pour l'ouvrier Gmsh (MC18) : lignes ACTIVES seulement,
        faces en numéros seuls ; `faces_de_selection` donne les faces de
        chaque sélection nommée (raffinements, OG9)."""
        self.valider(list(faces_de_selection))
        selon = {n.lower(): f for n, f in faces_de_selection.items()}
        for r in map(_raffinement_lu, self.raffinements):
            if r["actif"] and not selon.get(r["selection"].lower()):
                raise ErreurMaillageCAO(tr("Raffinement sur « {nom} » : une sélection de faces valide est nécessaire.").format(nom=r["selection"]))
        params = self._parametres()
        if self.par_piece:
            params["par_piece"] = {t: v for t, v in params["par_piece"].items() if int(t) > 0}
        return {**params,
                "raffinements": [{"faces": list(selon.get(r["selection"].lower(), [])), "taille": r["taille"]}
                                 for r in map(_raffinement_lu, self.raffinements) if r["actif"]],
                "balayages": [{"nom": b.get("nom", ""), "genre": b["genre"],
                               "faces": [int(f["face"]) for f in b["faces"]], "couches": int(b.get("couches", 0)),
                               "taille": float(b.get("taille", 0.0)), "complet": bool(b.get("complet", False)),
                               "axe": b.get("axe")}
                              for b in self.balayages if b.get("actif", True) and b["faces"]],
                "liaisons": [{"genre": l["genre"], "a": int(l["a"]["face"]), "b": int(l["b"]["face"])}
                             for l in self.liaisons if l["actif"]]}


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
    ordre: int = 1  # 0 si les pièces ont des ordres différents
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
    rapport: dict = field(default_factory=dict)      # MC18 : {nom de ligne: {"balayes", "tetras", "completes"}}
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

    def noeud_le_plus_proche(self, point) -> tuple[int, float]:
        """(rang, distance) du nœud le plus proche de `point` (MC20)."""
        if not len(self.noeuds):
            return -1, float("inf")
        distances = np.linalg.norm(self.noeuds - np.asarray(point, dtype=float), axis=1)
        rang = int(np.argmin(distances))
        return rang, float(distances[rang])

    def empreinte(self):
        """Identité stricte du maillage, indépendante de la largeur des entiers NumPy."""
        import hashlib
        h = hashlib.sha256()
        for tableau in (self.noeuds_ids, self.noeuds, self.elements_ids, self.elements,
                        self.elements_types, self.elements_pieces):
            a = np.ascontiguousarray(tableau, dtype="<f8" if tableau is self.noeuds else "<i8")
            h.update(str(a.shape).encode("ascii"))
            h.update(a.tobytes() if not a.size else memoryview(a).cast("B"))
        return h.hexdigest()

    def noeuds_de_selection(self, faces=(), points=(), pieces=(), noeuds=(), elements=()) -> tuple[np.ndarray, list[int], list[int]]:
        """(rangs des nœuds, faces sans nœud, rangs des points sans nœud) — MC9, MC20.
        `points` : coordonnées des sommets ; `pieces` : numéros de volume."""
        rangs, vides = self.noeuds_de_faces(faces) if len(faces) else (np.zeros(0, dtype=np.int64), [])
        morceaux = [rangs]
        for ids, table in ((noeuds, self.noeuds_ids), (elements, self.elements_ids)):
            if not len(ids):
                continue
            indices = np.flatnonzero(np.isin(table, ids))
            if len(indices) != len(set(ids)):
                raise ValueError(tr("Identifiant absent du maillage courant."))
            if table is self.elements_ids:
                connectivite = self.elements[indices]
                indices = connectivite[connectivite >= 0]
            morceaux.append(indices)
        perdus = []
        if len(points):
            diagonale = float(np.linalg.norm(self.noeuds.max(axis=0) - self.noeuds.min(axis=0))) if len(self.noeuds) else 0.0
            tolerance = max(diagonale * TOLERANCE_POINT, 1e-9)
            for i, point in enumerate(points):
                distances = np.linalg.norm(self.noeuds - np.asarray(point, dtype=float), axis=1)
                candidats = np.flatnonzero(distances <= tolerance)
                if len(candidats) == 1:
                    morceaux.append(candidats)
                else:
                    perdus.append(i)
        for piece in pieces:
            dans = self.elements[self.elements_pieces == int(piece)]
            morceaux.append(dans[dans >= 0].astype(np.int64))
        return np.unique(np.concatenate(morceaux)).astype(np.int64), vides, perdus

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
            "avertissements": maillage.avertissements, "rapport": maillage.rapport, "version_gmsh": maillage.version_gmsh}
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
                            rapport=dict(meta.get("rapport", {})),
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
    # M8 : base et quatre faces latérales. Les sommets restent dans l'ordre Gmsh.
    5: {"S1": (0, 1, 2, 3), "S2": (0, 4, 1), "S3": (1, 4, 2),
        "S4": (2, 4, 3), "S5": (3, 4, 0)},
    20: {"S1": (0, 1, 2, 3), "S2": (4, 7, 6, 5), "S3": (0, 4, 5, 1),
         "S4": (1, 5, 6, 2), "S5": (2, 6, 7, 3), "S6": (3, 7, 4, 0)},
    8: {"S1": (0, 1, 2, 3), "S2": (4, 7, 6, 5), "S3": (0, 4, 5, 1),
        "S4": (1, 5, 6, 2), "S5": (2, 6, 7, 3), "S6": (3, 7, 4, 0)},
    6: {"S1": (0, 1, 2), "S2": (3, 5, 4), "S3": (0, 3, 4, 1), "S4": (1, 4, 5, 2), "S5": (2, 5, 3, 0)},
}


FACES_ABAQUS[15] = FACES_ABAQUS[6]  # Même numérotation des cinq faces par leurs coins.


def faces_d_elements(maillage: MaillageCAO, faces, pieces=None) -> tuple[list[tuple[int, str]], int]:
    """(élément, « S1 »…« S6 ») des facettes de peau (triangles et quadrangles)
    des faces CAO `faces`, et le nombre de facettes sans élément (MC11, MC14).
    `pieces` : seulement les éléments de ces pièces (MC17)."""
    garder = np.isin(maillage.peau_faces, np.asarray(list(faces), dtype=np.int64))
    facettes = maillage.peau[garder]
    if not len(facettes):
        return [], 0
    permis = (np.ones(len(maillage.elements), dtype=bool) if pieces is None
              else np.isin(maillage.elements_pieces, np.asarray(list(pieces), dtype=np.int64)))
    # Seuls les éléments qui touchent ces facettes par trois nœuds peuvent les porter.
    permis &= np.isin(maillage.elements, np.unique(facettes[facettes >= 0])).sum(axis=1) >= 3
    # Index de toutes les faces d'éléments, par sommets triés.
    index: dict[tuple, list] = {}
    for k in np.unique(maillage.elements_types).tolist():
        rangs = np.flatnonzero((maillage.elements_types == k) & permis)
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
              selections: list[tuple[str, list[int]]], source: str = "",
              liaisons=(), pieces_de_face: dict[int, tuple] | None = None,
              noms: dict | None = None, references=(), rigides=()) -> tuple[str, list[str]]:
    """Texte du .inp et remarques (faces sans nœud, MC9).

    (1.5, MC19) `noms`, s'il est donné, est rempli avec les noms écrits :
    {"pieces": {volume: Elset}, "selections": {sélection: Nset}}. inp2rad
    en fait les TITRES des /PART et des /GRNOD/NODE : c'est par eux que les
    définitions du modèle retrouvent leurs cartes dans le .rad.

    `selections` : (nom, faces CAO) de chaque sélection nommée, ou (1.6,
    MC20) (nom, faces, coordonnées des points, pièces).
    `references` (MC21) : (nom, (x, y, z)) des points de référence.
    `rigides` (MC21) : (nom, [noms de sélections]) des liaisons rigides.
    `liaisons` : (genre, face A, face B) (MC16). `pieces_de_face` : pièces
    de chaque face CAO, pour ne prendre que le bon côté d'une face commune
    (MC17) ; sans elle, tous les côtés."""
    # C3D5 est hors du contrat historique avec inp2rad/CalculiX.
    # Ne pas écrire un .inp qui risquerait de perdre ces éléments.
    if 5 in maillage.elements_types:
        raise ErreurMaillageCAO(tr("Les pyramides à 5 nœuds nécessitent la génération native des deux .rad ; l’export .inp historique ne les prend pas en charge."))
    remarques: list[str] = []
    lignes = [MARQUE, "*Heading", ascii_seul(f"SimulHub - maillage de {source}").rstrip(), "**", "*Node"]
    ids = maillage.noeuds_ids
    for i, (x, y, z) in zip(ids, maillage.noeuds):
        lignes.append(f"{int(i)}, {x:.8E}, {y:.8E}, {z:.8E}")
    pris: set[str] = {MATERIAU_PROVISOIRE.lower()}
    elsets: list[str] = []
    if noms is not None:
        noms.clear()
        noms.update({"pieces": {}, "selections": {}, "references": {}, "rigides": {}})
    # MC21 : points de référence, après le plus grand nœud du maillage.
    premier = int(ids.max()) + 1 if len(ids) else 1
    noeuds_references = []
    for i, (nom, xyz) in enumerate(references):
        x, y, z = (float(v) for v in xyz)
        lignes.append(f"{premier + i}, {x:.8E}, {y:.8E}, {z:.8E}")
        noeuds_references.append((nom, premier + i))
    for piece in sorted(set(maillage.elements_pieces.tolist())):
        nom = nom_abaqus(noms_pieces.get(piece, f"Solide {piece}"), pris)
        elsets.append(nom)
        if noms is not None:
            noms["pieces"][int(piece)] = nom
        lignes.append(ascii_seul(f"** Piece : {noms_pieces.get(piece, f'Solide {piece}')} (volume CAO {piece})"))
        dans_piece = maillage.elements_pieces == piece
        for k in sorted(set(maillage.elements_types[dans_piece].tolist()), reverse=True):   # MC13
            lignes.append(f"*Element, Type={TYPES_ABAQUS[k]}, Elset={nom}")
            for e in np.flatnonzero(dans_piece & (maillage.elements_types == k)):
                lignes.append(_ligne_element(maillage, e, k))
    rangs_selections: dict[str, np.ndarray] = {}
    for entree in selections:
        nom, faces = entree[0], entree[1]
        points = entree[2] if len(entree) > 2 else ()
        pieces = entree[3] if len(entree) > 3 else ()
        rangs, vides, perdus = maillage.noeuds_de_selection(faces, points, pieces, *entree[4:])
        rangs_selections[nom.lower()] = rangs
        if vides:
            remarques.append(tr("« {nom} » : face(s) sans nœud {faces}").format(
                nom=nom, faces=", ".join(map(str, vides))))
        if perdus:
            remarques.append(tr("« {nom} » : {n} point(s) sans nœud du maillage").format(nom=nom, n=len(perdus)))
        if not len(rangs):
            continue
        lignes.append(ascii_seul(f"** Selection nommee : {nom}"))
        nom_inp = nom_abaqus(nom, pris)
        if noms is not None:
            noms["selections"][nom] = nom_inp
        lignes.append(f"*Nset, Nset={nom_inp}")
        numeros = ids[rangs]
        for debut in range(0, len(numeros), 16):
            lignes.append(", ".join(str(int(v)) for v in numeros[debut:debut + 16]))
        if not len(faces):
            continue                                              # MC20 : *Surface des faces seulement
        cotes, orphelins = faces_d_elements(maillage, faces, _pieces_de(faces, pieces_de_face))  # MC11, MC17
        if orphelins:
            remarques.append(tr("« {nom} » : {nombre} facette(s) sans élément volumique, hors surface").format(
                nom=nom, nombre=orphelins))
        if cotes:
            lignes.append(f"*Surface, Name={nom_inp}, Type=Element")
            lignes += [f"{e}, {cote}" for e, cote in cotes]
    for numero, (genre, a, b) in enumerate(liaisons, start=1):                     # MC16
        if genre == "collee":
            commun = np.intersect1d(maillage.noeuds_de_faces([a])[0], maillage.noeuds_de_faces([b])[0])
            if not len(commun):
                remarques.append(tr("Liaison collée {numero} (faces {a} et {b}) : aucun nœud commun ; "
                                    "les pièces ne se touchent pas exactement.").format(numero=numero, a=a, b=b))
            continue
        lignes.append(f"** Contact {numero} : faces CAO {a} et {b}, a relier dans la page Modele")
        for cote, face in (("A", a), ("B", b)):
            nom_inp = nom_abaqus(f"CONTACT_{numero}_{cote}", pris)
            elements, _orphelins = faces_d_elements(maillage, [face], _pieces_de([face], pieces_de_face))
            if not elements:
                remarques.append(tr("Contact {numero} : face {face} sans élément.").format(numero=numero, face=face))
                continue
            lignes.append(f"*Surface, Name={nom_inp}, Type=Element")
            lignes += [f"{e}, {c}" for e, c in elements]
    for nom, noeud in noeuds_references:                                            # MC21
        nom_inp = nom_abaqus(nom, pris)
        lignes += [ascii_seul(f"** Point de reference : {nom}"), f"*Nset, Nset={nom_inp}", str(noeud)]
        if noms is not None:
            noms["references"][nom] = {"noeud": noeud, "nset": nom_inp}
    for nom, cites in rigides:                                                      # MC21
        morceaux = [rangs_selections[c.lower()] for c in cites if c.lower() in rangs_selections]
        rangs = np.unique(np.concatenate(morceaux)) if morceaux else np.zeros(0, dtype=np.int64)
        if not len(rangs):
            remarques.append(tr("Liaison rigide « {nom} » : aucun nœud esclave.").format(nom=nom))
            continue
        nom_inp = nom_abaqus(nom, pris)
        lignes += [ascii_seul(f"** Liaison rigide : {nom}"), f"*Nset, Nset={nom_inp}"]
        numeros = ids[rangs]
        for debut in range(0, len(numeros), 16):
            lignes.append(", ".join(str(int(v)) for v in numeros[debut:debut + 16]))
        if noms is not None:
            noms["rigides"][nom] = nom_inp
    lignes += ["**", f"** {MATERIAU_PROVISOIRE} : a remplacer dans la page Modele (bibliotheque).",
               f"*Material, Name={MATERIAU_PROVISOIRE}", "*Density", "7.85E-09", "*Elastic", "210000, 0.3"]
    for nom in elsets:
        lignes.append(f"*Solid section, Elset={nom}, Material={MATERIAU_PROVISOIRE}")
    return "\n".join(lignes) + "\n", remarques


def _pieces_de(faces, pieces_de_face) -> set[int] | None:
    """Pièces qui portent les faces (MC17) ; None = sans restriction."""
    if pieces_de_face is None:
        return None
    pieces = {p for f in faces for p in pieces_de_face.get(int(f), ())}
    return pieces or None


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


# =============================================================================
# Révolution complète (MC15, lot M6b)
# =============================================================================

def tourner(points: np.ndarray, centre, direction, angle: float) -> np.ndarray:
    """Points tournés de `angle` (radians) autour de l'axe (centre,
    direction) — formule de Rodrigues."""
    k = np.asarray(direction, dtype=float)
    k = k / np.linalg.norm(k)
    v = np.asarray(points, dtype=float) - np.asarray(centre, dtype=float)
    c, s = np.cos(angle), np.sin(angle)
    return (v * c + np.cross(k, v) * s + np.outer(v @ k, k) * (1 - c)) + np.asarray(centre, dtype=float)


def _plus_proches(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Pour chaque point de `a` : rang du plus proche dans `b` et distance
    (par paquets, pour borner la mémoire)."""
    rangs, distances = [], []
    for debut in range(0, len(a), 2000):
        d = np.linalg.norm(a[debut:debut + 2000, None, :] - b[None, :, :], axis=2)
        rangs.append(d.argmin(axis=1))
        distances.append(d.min(axis=1))
    if not rangs:
        return np.zeros(0, dtype=np.int64), np.zeros(0)
    return np.concatenate(rangs), np.concatenate(distances)


def _plan(points: np.ndarray, tolerance: float):
    """(point, normale) du plan moyen de `points`, ou None s'ils ne sont pas plans."""
    centre = points.mean(axis=0)
    _u, valeurs, vecteurs = np.linalg.svd(points - centre, full_matrices=False)
    normale = vecteurs[-1]
    if np.abs((points - centre) @ normale).max() > tolerance:
        return None
    return centre, normale


def trouver_revolution(maillage: MaillageCAO, volume: int, source: int, axe=None,
                       tolerance: float | None = None):
    """Cible, axe et angle de la révolution qui mène la face `source` du
    `volume` sur une autre de ses faces (MC15). Rend (cible, centre,
    direction, angle, copies) ou None si ce n'est pas une révolution d'un
    angle qui divise le tour.

    `axe` : deux points (arête choisie), ou None : intersection des plans
    source et cible (il faut alors deux faces planes)."""
    x = maillage.noeuds
    tolerance = tolerance or 1e-6 * float(np.linalg.norm(x.max(axis=0) - x.min(axis=0)) or 1.0)
    dans_volume = np.unique(maillage.elements[maillage.elements_pieces == volume])
    dans_volume = dans_volume[dans_volume >= 0]
    s_rangs, vides = maillage.noeuds_de_faces([source])
    if vides or not len(s_rangs):
        return None
    xs = x[s_rangs]
    for i, cible in enumerate(maillage.faces_tags.tolist()):
        if cible == source:
            continue
        t_rangs = maillage.faces_noeuds[maillage.faces_debuts[i]:maillage.faces_debuts[i + 1]]
        if len(t_rangs) != len(s_rangs) or not np.isin(t_rangs, dans_volume).all():
            continue
        xt = x[np.unique(t_rangs)]
        if axe is not None:
            centre = np.asarray(axe[0], dtype=float)
            direction = np.asarray(axe[1], dtype=float) - centre
        else:
            ps, pt = _plan(xs, 100 * tolerance), _plan(xt, 100 * tolerance)
            if ps is None or pt is None:
                continue
            direction = np.cross(ps[1], pt[1])
            if np.linalg.norm(direction) < 1e-9:
                continue                                    # plans parallèles : une extrusion
            # Un point des deux plans : moindres carrés sur les deux équations.
            systeme = np.array([ps[1], pt[1], direction])
            centre = np.linalg.solve(systeme, [ps[1] @ ps[0], pt[1] @ pt[0], direction @ ps[0]])
        direction = direction / np.linalg.norm(direction)

        def angle_autour(p):
            v = p - centre - np.outer((p - centre) @ direction, direction)
            return v
        vs, vt = angle_autour(xs).mean(axis=0), angle_autour(xt).mean(axis=0)
        if np.linalg.norm(vs) < tolerance or np.linalg.norm(vt) < tolerance:
            continue
        base = np.arccos(np.clip(vs @ vt / (np.linalg.norm(vs) * np.linalg.norm(vt)), -1, 1))
        for angle in (base, -base, 2 * np.pi - base, base - 2 * np.pi):
            if abs(angle) < 1e-6:
                continue
            _r, d = _plus_proches(tourner(xs, centre, direction, angle), xt)
            if d.max() <= 100 * tolerance:
                copies = int(round(2 * np.pi / abs(angle)))
                if copies < 2 or abs(copies * abs(angle) - 2 * np.pi) > 1e-3:
                    return None                             # angle qui ne divise pas le tour
                return cible, centre, direction, float(angle), copies
    return None


def completer_revolution(maillage: MaillageCAO, volume: int | list[int],
                         source: int | list[int], cible: int | list[int],
                         centre, direction, angle: float, copies: int,
                         tolerance: float | None = None) -> MaillageCAO:
    """Maillage où le `volume` est recopié `copies` fois autour de l'axe, de
    `angle` en `angle` (MC15). Pour des pièces collées, les trois listes
    décrivent une rotation commune afin de ne copier chaque nœud qu’une fois."""
    x = maillage.noeuds
    n = len(x)
    tolerance = tolerance or 1e-6 * float(np.linalg.norm(x.max(axis=0) - x.min(axis=0)) or 1.0)
    rangs_el = np.flatnonzero(np.isin(maillage.elements_pieces, volume))
    noeuds_v = np.unique(maillage.elements[rangs_el])
    noeuds_v = noeuds_v[noeuds_v >= 0]
    sources, cibles = np.atleast_1d(source).tolist(), np.atleast_1d(cible).tolist()
    s_rangs = maillage.noeuds_de_faces(sources)[0]
    t_rangs = maillage.noeuds_de_faces(cibles)[0]
    proche, distance = _plus_proches(tourner(x[s_rangs], centre, direction, angle), x[t_rangs])
    if (len(distance) == 0 or distance.max() > 100 * tolerance or len(s_rangs) != len(t_rangs)
            or len(np.unique(proche)) != len(t_rangs)):
        raise ErreurMaillageCAO(tr("Révolution : la face {cible} n'est pas l'image de la face {source}.").format(
            cible=cible, source=source))
    t_de_s = dict(zip(s_rangs.tolist(), t_rangs[proche].tolist()))
    s_de_t = {t: s for s, t in t_de_s.items()}
    d = np.asarray(direction, dtype=float) / np.linalg.norm(direction)
    v = x[noeuds_v] - np.asarray(centre, dtype=float)
    sur_axe = set(noeuds_v[np.linalg.norm(v - np.outer(v @ d, d), axis=1) <= 100 * tolerance].tolist())

    nouveaux_x = [x]
    suivant = n
    cartes = [np.arange(n)]                                  # copie 0 : rien ne change
    for j in range(1, copies):
        carte = np.arange(n)
        a_creer = []
        for noeud in noeuds_v.tolist():
            if noeud in sur_axe:
                continue                                     # l'axe n'est pas dupliqué
            if noeud in t_de_s:
                carte[noeud] = cartes[j - 1][t_de_s[noeud]]  # raccord avec la copie d'avant
            elif j == copies - 1 and noeud in s_de_t:
                carte[noeud] = s_de_t[noeud]                 # fermeture du tour sur la copie 0
            else:
                a_creer.append(noeud)
        a_creer = np.asarray(a_creer, dtype=np.int64)
        carte[a_creer] = np.arange(suivant, suivant + len(a_creer))
        suivant += len(a_creer)
        nouveaux_x.append(tourner(x[a_creer], centre, direction, j * angle) if len(a_creer) else np.zeros((0, 3)))
        cartes.append(carte)
    # Le raccord a été écrit « noeud de la source <- cible de la copie d'avant » :
    # t_de_s va de la source vers la cible PAR LA ROTATION, donc la source de
    # la copie j est la cible de la copie j-1. La fermeture le fait pour la
    # dernière copie, dont la cible retombe sur la source de la copie 0.
    noeuds = np.vstack(nouveaux_x)
    noeuds_ids = np.concatenate([maillage.noeuds_ids,
                                 maillage.noeuds_ids.max() + 1 + np.arange(len(noeuds) - n)])

    def appliquer(carte, tableau):
        rendu = tableau.copy()
        utiles = rendu >= 0
        rendu[utiles] = carte[rendu[utiles]]
        return rendu
    bloc = maillage.elements[rangs_el]
    elements = [maillage.elements] + [appliquer(c, bloc) for c in cartes[1:]]
    m_el = len(rangs_el)
    elements_ids = np.concatenate([maillage.elements_ids,
                                   maillage.elements_ids.max() + 1 + np.arange(m_el * (copies - 1))])
    # Peau : les facettes du volume hors coupes sont recopiées ; les coupes deviennent intérieures.
    coupe = np.isin(maillage.peau_faces, sources + cibles)
    du_volume = np.all(np.isin(np.where(maillage.peau >= 0, maillage.peau, noeuds_v[0] if len(noeuds_v) else 0),
                               noeuds_v), axis=1) & ~coupe
    peau = [maillage.peau[~coupe]] + [appliquer(c, maillage.peau[du_volume]) for c in cartes[1:]]
    peau_faces = [maillage.peau_faces[~coupe]] + [maillage.peau_faces[du_volume]] * (copies - 1)
    # Nœuds des faces CAO : union des copies pour les faces du volume, rien pour les coupes.
    debuts, blocs = [0], []
    for i, face in enumerate(maillage.faces_tags.tolist()):
        rangs = maillage.faces_noeuds[maillage.faces_debuts[i]:maillage.faces_debuts[i + 1]]
        if face in sources or face in cibles:
            rangs = np.zeros(0, dtype=np.int64)
        elif len(rangs) and np.isin(rangs, noeuds_v).all():
            rangs = np.unique(np.concatenate([c[rangs] for c in cartes]))
        blocs.append(rangs)
        debuts.append(debuts[-1] + len(rangs))
    return MaillageCAO(
        ordre=maillage.ordre, noeuds_ids=noeuds_ids, noeuds=noeuds,
        elements_ids=elements_ids, elements=np.vstack(elements),
        elements_pieces=np.concatenate([maillage.elements_pieces] + [maillage.elements_pieces[rangs_el]] * (copies - 1)),
        elements_types=np.concatenate([maillage.elements_types] + [maillage.elements_types[rangs_el]] * (copies - 1)),
        qualites=np.concatenate([maillage.qualites] + [maillage.qualites[rangs_el]] * (copies - 1)),
        faces_tags=maillage.faces_tags.copy(), faces_debuts=np.asarray(debuts, dtype=np.int64),
        faces_noeuds=np.concatenate(blocs).astype(np.int64) if blocs else np.zeros(0, dtype=np.int64),
        peau=np.vstack(peau), peau_faces=np.concatenate(peau_faces),
        reglages=dict(maillage.reglages), version_gmsh=maillage.version_gmsh, rapport=dict(maillage.rapport),
        avertissements=list(maillage.avertissements) + [
            tr("Volume {volume} : révolution complétée, {copies} copies de {degres:.4g}°.").format(
                volume=volume, copies=copies, degres=np.degrees(abs(angle)))])


def est_extrusion(maillage: MaillageCAO, volume: int, source: int) -> bool:
    """Vrai si une autre face du `volume` est la face `source` translatée
    (MC15) : une extrusion, qu'une révolution complète laisse telle quelle
    sans avertir."""
    x = maillage.noeuds
    s_rangs, vides = maillage.noeuds_de_faces([source])
    if vides or not len(s_rangs):
        return False
    tolerance = 1e-4 * float(np.linalg.norm(x.max(axis=0) - x.min(axis=0)) or 1.0)
    dans_volume = np.unique(maillage.elements[maillage.elements_pieces == volume])
    xs = x[s_rangs]
    for i, face in enumerate(maillage.faces_tags.tolist()):
        t_rangs = maillage.faces_noeuds[maillage.faces_debuts[i]:maillage.faces_debuts[i + 1]]
        if face == source or len(t_rangs) != len(s_rangs) or not np.isin(t_rangs, dans_volume).all():
            continue
        xt = x[t_rangs]
        decalage = xt.mean(axis=0) - xs.mean(axis=0)
        if np.linalg.norm(decalage) > tolerance and _plus_proches(xs + decalage, xt)[1].max() <= tolerance:
            return True
    return False
