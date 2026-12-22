# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_maillage.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (M8, pyramide linéaire) ; 1.2 (2026-12-19 : /BRIC20 dégénéré lu comme penta à 15 nœuds, C3D15 lu, MA9) ;
          1.1 (2026-12-19 : /BRIC20 lu, hexas à 20 nœuds écrits par inp2rad, MA8) ;
          1.0 (2026-12-17 : lot 5 de la vue 3D, « voir le modèle »)
================================================================================

ROLE DU MODULE
--------------
Lire la GÉOMÉTRIE d'un modèle, sans VTK : nœuds, éléments, pièces (avec
leur propriété et leur matériau) et groupes de nœuds, depuis
  - un starter OpenRADIOSS (.rad, en général le _0000.rad) ;
  - un fichier .inp écrit par PrePoMax (format Abaqus / CalculiX).
Le résultat (Maillage) est fait de données simples ; vue3d/hub_modele le
transforme en objets VTK pour l'afficher.

Le cœur de RadEdit (outils/RadEdit/rad_deck) découpe un .rad en cartes mais
ne lit pas la géométrie : ce module ne lui doit rien. Au chantier R (cœur
de RadEdit partagé), il rejoindra le paquet commun.

PLACE DANS L'ARCHITECTURE
-------------------------
    vue3d/hub_maillage.py   CE MODULE : lecture du modèle (Python + numpy)
          |
    vue3d/hub_modele.py     objets VTK, couleurs, clic (commun bureau/serveur)
          |
    bureau/hub_gui_modele.py  onglet « modèle » de la page Vue 3D

INVARIANTS
----------
MA1 Lecture seule : ce module n'écrit rien, nulle part. Les fichiers sont lus
    en latin-1 (comme RadEdit, F2) : un octet non ASCII dans un titre ne
    doit jamais empêcher de voir le modèle.
MA2 Les numéros sont ceux du fichier (nœud, élément, pièce, groupe), jamais
    un rang : c'est ce que l'utilisateur retrouve dans son deck et dans le
    listing du starter.
MA3 Rien n'est deviné en silence. Une carte d'éléments que le module ne sait
    pas lire est COMPTÉE dans `ignorees` (l'interface le dit), une ligne
    illisible ou un élément qui cite un nœud absent donne un AVERTISSEMENT,
    jamais une erreur qui empêcherait de voir le reste. Un fichier sans
    aucun nœud lève ErreurMaillage.
MA4 .rad : format « standard » à colonnes fixes (entiers sur 10 caractères,
    réels sur 20, comme les cartes écrites par inp2rad et par RadEdit).
    Une ligne qui ne se lit pas ainsi est relue en découpant aux espaces et
    aux virgules ; si cela échoue aussi, elle est comptée en avertissement.
    Les lignes de commentaire (« # ») sont sautées ; « #include fichier »
    est suivi (chemin relatif au fichier qui l'inclut, cycle refusé). La
    lecture s'arrête à /END du fichier principal.
MA5 Ordre des nœuds : celui de VTK pour tous les éléments lus. Vérifié sur
    l'exemple « bille » pour /TETRA10 (nœuds milieux 1-2, 2-3, 3-1, 1-4,
    2-4, 3-4, comme VTK_QUADRATIC_TETRA) et /BRICK. Pour le .inp, l'ordre
    d'Abaqus est celui de VTK pour les types de TYPES_INP (C3D10, C3D20,
    S8... compris).
MA6 Pièces du .inp : une pièce par ensemble « Elset » des lignes *Element
    (c'est ce que PrePoMax écrit, une par pièce). Le matériau vient de la
    section (*Solid section, *Shell section...) dont l'ensemble est cette
    pièce ou un *Elset qui la contient. Les pièces sont numérotées 1, 2...
    dans l'ordre du fichier : le .inp n'a pas de numéro de pièce.
MA7 Ce module n'importe ni VTK, ni Qt, ni rien qui lance un processus. Les
    types de cellules VTK sont des entiers recopiés (GENRES) : ce sont des
    constantes stables du format VTK.
MA8 (1.1) /BRIC20 : trois lignes par élément (numéro + nœuds 1-8, nœuds 9-16,
    nœuds 17-20). Milieux Radioss : 9-12 arêtes du bas, 13-16 verticales,
    17-20 arêtes du haut ; VTK (et Abaqus) met les verticales en dernier :
    ORDRE_VTK_BRIC20 les remet en place. Radioss permet un nœud milieu nul
    (arête linéaire) ; VTK_QUADRATIC_HEXAHEDRON ne le permet pas : un tel
    élément est écarté avec l'avertissement « nœud manquant » (MA3).
MA9 (1.2) /BRIC20 DÉGÉNÉRÉ en penta (coins 3 = 4 et 7 = 8, c'est ainsi
    qu'inp2rad écrit un C3D15) : lu comme VTK_QUADRATIC_WEDGE (genre
    penta15) par ORDRE_VTK_PENTA15 ; les milieux des deux arêtes écrasées
    sont ignorés (0 ou un nœud, peu importe). Le .inp lit C3D15 en penta15 :
    l'ordre d'Abaqus est celui de VTK.
================================================================================
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from coeur.hub_langue import tr

__version__ = "1.3"

ENCODAGE = "latin-1"              # MA1
LARGEUR_ENTIER = 10               # MA4
LARGEUR_REEL = 20                 # MA4
PROFONDEUR_INCLUSION = 20         # garde-fou contre les cycles (MA4)

# Genre d'élément -> (type de cellule VTK, nombre de nœuds). Les entiers sont
# ceux de vtkCellType.h (MA7).
GENRES = {
    "barre2": (3, 2),        # VTK_LINE
    "tri3": (5, 3),          # VTK_TRIANGLE
    "quad4": (9, 4),         # VTK_QUAD
    "tetra4": (10, 4),       # VTK_TETRA
    "hexa8": (12, 8),        # VTK_HEXAHEDRON
    "pyramide5": (14, 5),    # VTK_PYRAMID
    "penta6": (13, 6),       # VTK_WEDGE
    "tri6": (22, 6),         # VTK_QUADRATIC_TRIANGLE
    "quad8": (23, 8),        # VTK_QUADRATIC_QUAD
    "tetra10": (24, 10),     # VTK_QUADRATIC_TETRA
    "hexa20": (25, 20),      # VTK_QUADRATIC_HEXAHEDRON
    "penta15": (26, 15),     # VTK_QUADRATIC_WEDGE (MA9)
}

# Cartes d'éléments du .rad lues (MA4, MA5) : mot-clé -> (genre, nombre de
# nœuds lus, nombre de lignes par élément). Une carte sur deux lignes
# (/TETRA10) porte le numéro seul sur la première, les nœuds sur la seconde.
# /SHELL dont le 4e nœud est nul ou égal au 3e est un triangle.
CARTES_RAD = {
    "BRICK": ("hexa8", 8, 1),
    "TETRA4": ("tetra4", 4, 1),
    "TETRA10": ("tetra10", 10, 2),
    "BRIC20": ("hexa20", 20, 3),      # MA8
    "PENTA6": ("penta6", 6, 1),
    "SHELL": ("quad4", 4, 1),
    "SH3N": ("tri3", 3, 1),
    "QUAD": ("quad4", 4, 1),
    "TRIA": ("tri3", 3, 1),
    "BEAM": ("barre2", 2, 1),
    "TRUSS": ("barre2", 2, 1),
    "SPRING": ("barre2", 2, 1),
}
# Cartes d'éléments connues mais pas lues : comptées dans `ignorees` (MA3).
CARTES_RAD_NON_LUES = {"SHEL16", "SPHCEL", "TETRA10_", "XELEM", "RIVET", "SH3N6"}

# MA8 : rang dans /BRIC20 du nœud à mettre en position k de VTK_QUADRATIC_HEXAHEDRON.
ORDRE_VTK_BRIC20 = list(range(0, 12)) + list(range(16, 20)) + list(range(12, 16))
# MA9 : rang dans /BRIC20 dégénéré (coins 1 2 3 3 5 6 7 7) du nœud en position k
# de VTK_QUADRATIC_WEDGE : coins, milieux du bas, du haut, verticaux.
ORDRE_VTK_PENTA15 = [0, 1, 2, 4, 5, 6, 8, 9, 11, 16, 17, 19, 12, 13, 14]

# Types d'éléments du .inp lus (MA5) : type Abaqus -> genre.
TYPES_INP = {
    "C3D4": "tetra4", "C3D5": "pyramide5", "C3D6": "penta6",
    "C3D8": "hexa8", "C3D8R": "hexa8", "C3D8I": "hexa8", "C3D8H": "hexa8",
    "C3D10": "tetra10", "C3D10M": "tetra10", "C3D10T": "tetra10",
    "C3D20": "hexa20", "C3D20R": "hexa20",
    "C3D15": "penta15",                                        # MA9
    "S3": "tri3", "S3R": "tri3", "M3D3": "tri3", "CPS3": "tri3", "CPE3": "tri3", "CAX3": "tri3",
    "S4": "quad4", "S4R": "quad4", "M3D4": "quad4", "M3D4R": "quad4",
    "CPS4": "quad4", "CPS4R": "quad4", "CPE4": "quad4", "CPE4R": "quad4",
    "CAX4": "quad4", "CAX4R": "quad4",
    "S6": "tri6", "M3D6": "tri6", "CPS6": "tri6", "CPE6": "tri6", "CAX6": "tri6",
    "S8": "quad8", "S8R": "quad8", "M3D8": "quad8", "M3D8R": "quad8",
    "CPS8": "quad8", "CPS8R": "quad8", "CPE8": "quad8", "CPE8R": "quad8",
    "CAX8": "quad8", "CAX8R": "quad8",
    "B31": "barre2", "B21": "barre2", "T3D2": "barre2", "T2D2": "barre2",
}

# Nombre maximal d'avertissements gardés en détail (les autres sont comptés).
AVERTISSEMENTS_MAX = 50


class ErreurMaillage(Exception):
    """Fichier illisible, de format inconnu ou sans aucun nœud (MA3)."""


@dataclass
class Piece:
    """Une pièce : /PART du .rad, ou ensemble d'éléments du .inp (MA6)."""
    numero: int
    nom: str = ""
    propriete: int = 0              # numéro de /PROP (0 = aucun, .inp)
    nom_propriete: str = ""         # titre de la /PROP, ou section du .inp
    materiau: int = 0               # numéro de /MAT (0 = aucun, .inp)
    nom_materiau: str = ""          # titre du /MAT, ou nom du *Material
    loi: str = ""                   # « ELAST », « OGDEN »... (.rad seulement)
    elements: int = 0               # rempli à la fin de la lecture


@dataclass
class Bloc:
    """Éléments d'un même genre dans une même pièce."""
    piece: int
    genre: str
    carte: str                      # « /BRICK » ou « C3D8 », pour l'affichage
    numeros: list[int] = field(default_factory=list)
    noeuds: list[tuple[int, ...]] = field(default_factory=list)


@dataclass
class Groupe:
    """Groupe de nœuds : /GRNOD du .rad, *Nset du .inp."""
    numero: int
    nom: str
    genre: str                      # « NODE », « PART »... (.rad), « NSET » (.inp)
    noeuds: list[int] = field(default_factory=list)
    lu: bool = True                 # False : type de /GRNOD non lu (MA3)


@dataclass
class Maillage:
    """Le modèle lu. `ids` et `coordonnees` sont dans l'ordre du fichier."""
    chemin: Path
    format: str                                     # « rad » ou « inp »
    titre: str = ""
    unites: str = ""
    ids: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    coordonnees: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))
    pieces: dict[int, Piece] = field(default_factory=dict)
    blocs: list[Bloc] = field(default_factory=list)
    groupes: dict[int, Groupe] = field(default_factory=dict)
    ignorees: Counter = field(default_factory=Counter)   # carte -> nombre (MA3)
    avertissements: list[str] = field(default_factory=list)
    fichiers: list[Path] = field(default_factory=list)   # fichier + inclusions

    # --- requêtes ---------------------------------------------------------------

    @property
    def nombre_noeuds(self) -> int:
        """Nombre de nœuds lus."""
        return int(len(self.ids))

    @property
    def nombre_elements(self) -> int:
        """Nombre d'éléments lus, toutes pièces."""
        return sum(len(bloc.numeros) for bloc in self.blocs)

    def elements_par_genre(self) -> dict[str, int]:
        """Nombre d'éléments de chaque carte (« /BRICK » : 9000...)."""
        compte: Counter = Counter()
        for bloc in self.blocs:
            compte[bloc.carte] += len(bloc.numeros)
        return dict(compte)

    def rangs(self) -> dict[int, int]:
        """Numéro de nœud -> rang dans `coordonnees`. Un numéro en double garde
        la DERNIÈRE définition, comme une relecture du fichier ligne à ligne."""
        return {int(n): i for i, n in enumerate(self.ids)}

    def connectivite(self, bloc: Bloc, rangs: dict[int, int] | None = None
                     ) -> tuple[np.ndarray, np.ndarray, int]:
        """Rangs des nœuds des éléments d'un bloc, pour VTK.

        Returns:
            (connectivite (n, nœuds par élément), numéros des éléments gardés,
            nombre d'éléments écartés parce qu'ils citent un nœud absent).
        """
        rangs = self.rangs() if rangs is None else rangs
        _type, taille = GENRES[bloc.genre]
        gardes, numeros, ecartes = [], [], 0
        for numero, noeuds in zip(bloc.numeros, bloc.noeuds):
            try:
                gardes.append([rangs[n] for n in noeuds])
            except KeyError:
                ecartes += 1
                continue
            numeros.append(numero)
        tableau = np.array(gardes, dtype=np.int64).reshape(-1, taille)
        return tableau, np.array(numeros, dtype=np.int64), ecartes

    def avertir(self, message: str) -> None:
        """Ajoute un avertissement (MA3), en bornant la liste."""
        if len(self.avertissements) < AVERTISSEMENTS_MAX:
            self.avertissements.append(message)
        elif len(self.avertissements) == AVERTISSEMENTS_MAX:
            self.avertissements.append(tr("(avertissements suivants non détaillés)"))

    def _finir(self) -> None:
        """Compte les éléments de chaque pièce, vérifie qu'il y a des nœuds."""
        if self.nombre_noeuds == 0:
            raise ErreurMaillage(tr("Aucun nœud lu dans {fichier}.").format(fichier=self.chemin.name))
        for bloc in self.blocs:
            piece = self.pieces.setdefault(bloc.piece, Piece(bloc.piece))
            piece.elements += len(bloc.numeros)


# =============================================================================
# Entrée commune
# =============================================================================

def lire_modele(chemin: str | Path) -> Maillage:
    """Lit un .rad ou un .inp selon son extension.

    Raises:
        ErreurMaillage : extension inconnue, fichier illisible, aucun nœud.
    """
    chemin = Path(chemin)
    suffixe = chemin.suffix.lower()
    if suffixe == ".rad":
        return lire_rad(chemin)
    if suffixe == ".inp":
        return lire_inp(chemin)
    raise ErreurMaillage(tr("Format de modèle non pris en charge : {fichier} (.rad ou .inp attendu).")
                         .format(fichier=chemin.name))


def _lignes(chemin: Path, maillage: Maillage) -> list[str]:
    """Lignes d'un fichier, en latin-1 (MA1)."""
    try:
        texte = chemin.read_text(encoding=ENCODAGE)
    except OSError as erreur:
        raise ErreurMaillage(tr("Lecture impossible de {fichier} : {erreur}")
                             .format(fichier=chemin, erreur=erreur)) from erreur
    maillage.fichiers.append(chemin)
    return texte.splitlines()


# =============================================================================
# .rad
# =============================================================================

def _champs_fixes(ligne: str, nombre: int, largeur: int) -> list[str]:
    return [ligne[i * largeur:(i + 1) * largeur] for i in range(nombre)]


def _entiers(ligne: str, nombre: int) -> list[int]:
    """`nombre` entiers d'une ligne (MA4) ; un champ vide vaut 0.

    Raises:
        ValueError : ligne illisible même découpée aux espaces.
    """
    try:
        return [int(c) if c.strip() else 0 for c in _champs_fixes(ligne, nombre, LARGEUR_ENTIER)]
    except ValueError:
        morceaux = [m for m in re.split(r"[\s,]+", ligne.strip()) if m]
        if not morceaux:
            raise
        valeurs = [int(m) for m in morceaux[:nombre]]
        return valeurs + [0] * (nombre - len(valeurs))


def _noeud(ligne: str) -> tuple[int, float, float, float]:
    """Une ligne de /NODE : numéro (10 car.) puis X, Y, Z (20 car.) (MA4)."""
    try:
        numero = int(ligne[:LARGEUR_ENTIER])
        reels = [ligne[LARGEUR_ENTIER + i * LARGEUR_REEL: LARGEUR_ENTIER + (i + 1) * LARGEUR_REEL]
                 for i in range(3)]
        x, y, z = (float(r) if r.strip() else 0.0 for r in reels)
        return numero, x, y, z
    except ValueError:
        morceaux = [m for m in re.split(r"[\s,]+", ligne.strip()) if m]
        if len(morceaux) < 4:
            raise
        return int(morceaux[0]), float(morceaux[1]), float(morceaux[2]), float(morceaux[3])


def _segments(mot_cle: str) -> tuple[list[str], int | None]:
    """« /MAT/LAW2/12/3 » -> (["MAT", "LAW2"], 12) : le premier segment
    numérique est le numéro de la carte (les suivants : unité...)."""
    noms, numero = [], None
    for segment in mot_cle.strip().strip("/").split("/"):
        segment = segment.strip()
        if segment.isdigit():
            numero = int(segment)
            break
        noms.append(segment.upper())
    return noms, numero


def lire_rad(chemin: str | Path) -> Maillage:
    """Lit la géométrie d'un starter OpenRADIOSS (MA4).

    Raises:
        ErreurMaillage : fichier illisible ou sans nœud.
    """
    chemin = Path(chemin)
    maillage = Maillage(chemin=chemin, format="rad")
    ids: list[int] = []
    xyz: list[tuple[float, float, float]] = []
    proprietes: dict[int, tuple[str, str]] = {}     # numéro -> (type, titre)
    materiaux: dict[int, tuple[str, str]] = {}      # numéro -> (loi, titre)
    blocs: dict[tuple[int, str, str], Bloc] = {}
    _lire_rad_fichier(chemin, maillage, ids, xyz, proprietes, materiaux, blocs, set(), 0)
    maillage.ids = np.array(ids, dtype=np.int64)
    maillage.coordonnees = np.array(xyz, dtype=float).reshape(-1, 3)
    maillage.blocs = list(blocs.values())
    for piece in maillage.pieces.values():
        piece.nom_propriete = proprietes.get(piece.propriete, ("", ""))[1]
        piece.loi, piece.nom_materiau = materiaux.get(piece.materiau, ("", ""))
    maillage._finir()
    return maillage


def _lire_rad_fichier(chemin: Path, maillage: Maillage, ids, xyz, proprietes, materiaux,
                      blocs, ouverts: set, profondeur: int) -> bool:
    """Lit un fichier (principal ou inclus). Rend True si /END a été lu."""
    cle = chemin.resolve()
    if cle in ouverts or profondeur > PROFONDEUR_INCLUSION:
        maillage.avertir(tr("Inclusion en boucle ignorée : {fichier}").format(fichier=chemin.name))
        return False
    ouverts = ouverts | {cle}
    lignes = _lignes(chemin, maillage)

    carte: list[str] = []          # segments du mot-clé ouvert
    numero: int | None = None
    donnees: list[str] = []        # lignes de données de la carte ouverte
    ligne_carte = 0

    def fermer() -> None:
        if carte:
            _carte_rad(carte, numero, donnees, maillage, ids, xyz, proprietes,
                       materiaux, blocs, f"{chemin.name}:{ligne_carte}")

    for rang, ligne in enumerate(lignes, start=1):
        if ligne.startswith("#"):
            if ligne[:8].lower() == "#include":
                nom = ligne[8:].strip().strip('"')
                inclus = (chemin.parent / nom)
                if not inclus.is_file():
                    maillage.avertir(tr("Fichier inclus introuvable : {fichier}").format(fichier=nom))
                    continue
                _lire_rad_fichier(inclus, maillage, ids, xyz, proprietes, materiaux,
                                  blocs, ouverts, profondeur + 1)
            continue
        if ligne.startswith("/"):
            fermer()
            carte, numero = _segments(ligne)
            donnees, ligne_carte = [], rang
            if carte == ["END"]:
                return True
            continue
        if carte and ligne.strip():
            donnees.append(ligne)
    fermer()
    return False


def _carte_rad(carte, numero, donnees, maillage, ids, xyz, proprietes, materiaux, blocs, ou):
    """Interprète une carte fermée. Seules les cartes de géométrie comptent."""
    tete = carte[0] if carte else ""
    if tete == "BEGIN":
        # Nom du calcul, puis version, puis unités d'entrée (masse, longueur, temps).
        maillage.titre = donnees[0].strip() if donnees else ""
        if len(donnees) > 2:
            maillage.unites = " ".join(donnees[2].split())
        return
    if tete == "NODE" and len(carte) == 1:
        for ligne in donnees:
            try:
                n, x, y, z = _noeud(ligne)
            except ValueError:
                maillage.avertir(tr("Ligne de nœud illisible ({ou}) : {ligne}")
                                 .format(ou=ou, ligne=ligne.strip()))
                continue
            ids.append(n)
            xyz.append((x, y, z))
        return
    if tete == "PART" and numero is not None:
        nom = donnees[0].strip() if donnees else ""
        prop = mat = 0
        if len(donnees) > 1:
            try:
                prop, mat = _entiers(donnees[1], 2)
            except ValueError:
                maillage.avertir(tr("Ligne de /PART illisible ({ou})").format(ou=ou))
        maillage.pieces[numero] = Piece(numero, nom, prop, materiau=mat)
        return
    if tete == "PROP" and numero is not None:
        proprietes[numero] = ("/".join(carte[1:]), donnees[0].strip() if donnees else "")
        return
    if tete == "MAT" and numero is not None:
        materiaux[numero] = ("/".join(carte[1:]), donnees[0].strip() if donnees else "")
        return
    if tete == "GRNOD" and numero is not None:
        genre = "/".join(carte[1:]) or "NODE"
        groupe = Groupe(numero, donnees[0].strip() if donnees else "", genre, lu=(genre == "NODE"))
        if groupe.lu:
            for ligne in donnees[1:]:
                try:
                    valeurs = _entiers(ligne, 10)
                except ValueError:
                    maillage.avertir(tr("Ligne de /GRNOD illisible ({ou})").format(ou=ou))
                    continue
                groupe.noeuds.extend(v for v in valeurs if v)
        maillage.groupes[numero] = groupe
        return
    if tete in CARTES_RAD and len(carte) == 1 and numero is not None:
        _elements_rad(tete, numero, donnees, maillage, blocs, ou)
        return
    if tete in CARTES_RAD or tete in CARTES_RAD_NON_LUES:
        # Carte d'éléments sous une forme non lue (sans numéro de pièce...).
        maillage.ignorees["/" + "/".join(carte)] += len(donnees)


def _elements_rad(tete: str, piece: int, donnees: list[str], maillage, blocs, ou) -> None:
    genre, nombre, lignes_par_element = CARTES_RAD[tete]
    i = 0
    while i + lignes_par_element <= len(donnees):
        try:
            if lignes_par_element == 1:
                valeurs = _entiers(donnees[i], nombre + 1)
                numero, noeuds = valeurs[0], valeurs[1:]
            elif tete == "BRIC20":
                # MA8 : 1 + 8, puis 8, puis 4 champs ; remis dans l'ordre de VTK.
                valeurs = _entiers(donnees[i], 9)
                lus = valeurs[1:] + _entiers(donnees[i + 1], 8) + _entiers(donnees[i + 2], 4)
                numero = valeurs[0]
                if lus[2] == lus[3] and lus[6] == lus[7] and lus[2]:
                    # MA9 : penta à 15 nœuds écrit en /BRIC20 dégénéré.
                    genre_bric20, noeuds = "penta15", [lus[k] for k in ORDRE_VTK_PENTA15]
                else:
                    genre_bric20, noeuds = "hexa20", [lus[k] for k in ORDRE_VTK_BRIC20]
            else:
                numero = _entiers(donnees[i], 1)[0]
                noeuds = _entiers(donnees[i + 1], nombre)
        except ValueError:
            maillage.avertir(tr("Élément illisible ({ou}) : {ligne}").format(ou=ou, ligne=donnees[i].strip()))
            i += lignes_par_element
            continue
        i += lignes_par_element
        genre_element = genre if tete != "BRIC20" else genre_bric20
        # M8 : reconnaître le /BRICK à sommet unique émis par l'export natif.
        if tete == "BRICK" and len(set(noeuds[:5])) == 5 and len(set(noeuds[4:])) == 1:
            genre_element, noeuds = "pyramide5", noeuds[:5]
        if tete == "SHELL" and (noeuds[3] == 0 or noeuds[3] == noeuds[2]):
            genre_element, noeuds = "tri3", noeuds[:3]
        if 0 in noeuds:
            maillage.avertir(tr("Élément {numero} : nœud manquant ({ou})").format(numero=numero, ou=ou))
            continue
        cle = (piece, genre_element, tete)
        bloc = blocs.get(cle)
        if bloc is None:
            bloc = blocs[cle] = Bloc(piece, genre_element, "/" + tete)
        bloc.numeros.append(numero)
        bloc.noeuds.append(tuple(noeuds))
    if i < len(donnees):
        maillage.avertir(tr("Élément incomplet en fin de carte ({ou})").format(ou=ou))


# =============================================================================
# .inp
# =============================================================================

def _mot_cle_inp(ligne: str) -> tuple[str, dict[str, str]]:
    """« *Element, Type=C3D8, Elset=A » -> ("ELEMENT", {"TYPE": "C3D8", "ELSET": "A"})."""
    morceaux = [m.strip() for m in ligne[1:].split(",")]
    parametres = {}
    for morceau in morceaux[1:]:
        if "=" in morceau:
            nom, valeur = morceau.split("=", 1)
            parametres[nom.strip().upper()] = valeur.strip()
        elif morceau:
            parametres[morceau.upper()] = ""
    return morceaux[0].upper(), parametres


def _valeurs_inp(ligne: str) -> list[str]:
    return [m.strip() for m in ligne.split(",") if m.strip()]


def lire_inp(chemin: str | Path) -> Maillage:
    """Lit la géométrie d'un .inp écrit par PrePoMax (MA5, MA6).

    Raises:
        ErreurMaillage : fichier illisible ou sans nœud.
    """
    chemin = Path(chemin)
    maillage = Maillage(chemin=chemin, format="inp")
    etat = {
        "ids": [], "xyz": [],
        "pieces_par_nom": {},            # ensemble d'éléments -> numéro de pièce
        "blocs": {},
        "elsets": {},                    # *Elset -> (numéros, noms d'ensembles)
        "nsets": {},                     # *Nset -> numéros
        "sections": [],                  # (genre de section, ensemble, matériau)
        "materiaux": [],
    }
    _lire_inp_fichier(chemin, maillage, etat, set(), 0)
    maillage.ids = np.array(etat["ids"], dtype=np.int64)
    maillage.coordonnees = np.array(etat["xyz"], dtype=float).reshape(-1, 3)
    maillage.blocs = list(etat["blocs"].values())
    for rang, (nom, noeuds) in enumerate(etat["nsets"].items(), start=1):
        maillage.groupes[rang] = Groupe(rang, nom, "NSET", noeuds)
    _sections_inp(maillage, etat)
    maillage._finir()
    return maillage


def _lire_inp_fichier(chemin: Path, maillage: Maillage, etat: dict, ouverts: set, profondeur: int) -> None:
    cle = chemin.resolve()
    if cle in ouverts or profondeur > PROFONDEUR_INCLUSION:
        maillage.avertir(tr("Inclusion en boucle ignorée : {fichier}").format(fichier=chemin.name))
        return
    ouverts = ouverts | {cle}
    lignes = _lignes(chemin, maillage)
    mot, parametres = "", {}
    attente: list[str] = []          # élément sur plusieurs lignes (virgule finale)
    for rang, ligne in enumerate(lignes, start=1):
        brute = ligne.strip()
        if not brute or brute.startswith("**"):
            continue
        if brute.startswith("*"):
            attente = []
            mot, parametres = _mot_cle_inp(brute)
            if mot == "INCLUDE":
                nom = parametres.get("INPUT", "").strip('"')
                inclus = chemin.parent / nom
                if nom and inclus.is_file():
                    _lire_inp_fichier(inclus, maillage, etat, ouverts, profondeur + 1)
                else:
                    maillage.avertir(tr("Fichier inclus introuvable : {fichier}").format(fichier=nom))
                mot = ""
            elif mot == "MATERIAL":
                etat["materiaux"].append(parametres.get("NAME", ""))
            elif mot.endswith(" SECTION"):
                etat["sections"].append((mot.title(), parametres.get("ELSET", ""),
                                         parametres.get("MATERIAL", "")))
            elif mot == "ELEMENT" and parametres.get("TYPE", "").upper() not in TYPES_INP:
                type_inp = parametres.get("TYPE", "?").upper()
                mot = "ELEMENT_IGNORE"
                parametres["TYPE"] = type_inp
            elif mot == "HEADING":
                parametres["_titre_attendu"] = "1"
            continue
        ou = f"{chemin.name}:{rang}"
        try:
            if mot == "NODE":
                valeurs = _valeurs_inp(brute)
                coordonnees = [float(v) for v in valeurs[1:4]] + [0.0] * (4 - len(valeurs))
                etat["ids"].append(int(valeurs[0]))
                etat["xyz"].append(tuple(coordonnees[:3]))
                if "NSET" in parametres:
                    etat["nsets"].setdefault(parametres["NSET"], []).append(int(valeurs[0]))
            elif mot == "ELEMENT":
                attente.extend(_valeurs_inp(brute))
                genre = TYPES_INP[parametres["TYPE"].upper()]
                if brute.endswith(",") and len(attente) < GENRES[genre][1] + 1:
                    continue
                _element_inp(attente, parametres, maillage, etat, ou)
                attente = []
            elif mot == "ELEMENT_IGNORE":
                maillage.ignorees[parametres["TYPE"]] += 1
            elif mot in ("NSET", "ELSET"):
                nom = parametres.get(mot, "")
                valeurs = _valeurs_inp(brute)
                if "GENERATE" in parametres:
                    debut, fin, *pas = (int(v) for v in valeurs)
                    numeros = list(range(debut, fin + 1, pas[0] if pas else 1))
                    noms: list[str] = []
                else:
                    numeros = [int(v) for v in valeurs if v.lstrip("-").isdigit()]
                    noms = [v for v in valeurs if not v.lstrip("-").isdigit()]
                if mot == "NSET":
                    etat["nsets"].setdefault(nom, []).extend(numeros)
                else:
                    ensemble = etat["elsets"].setdefault(nom, ([], []))
                    ensemble[0].extend(numeros)
                    ensemble[1].extend(noms)
            elif mot == "HEADING" and parametres.pop("_titre_attendu", None):
                maillage.titre = brute
        except (ValueError, IndexError):
            maillage.avertir(tr("Ligne illisible ({ou}) : {ligne}").format(ou=ou, ligne=brute))
            attente = []


def _element_inp(valeurs: list[str], parametres: dict, maillage: Maillage, etat: dict, ou: str) -> None:
    type_inp = parametres["TYPE"].upper()
    genre = TYPES_INP[type_inp]
    nombre = GENRES[genre][1]
    if len(valeurs) < nombre + 1:
        maillage.avertir(tr("Élément incomplet ({ou})").format(ou=ou))
        return
    numero = int(valeurs[0])
    noeuds = tuple(int(v) for v in valeurs[1:nombre + 1])
    nom = parametres.get("ELSET", "")
    pieces = etat["pieces_par_nom"]
    if nom not in pieces:
        pieces[nom] = len(pieces) + 1
        maillage.pieces[pieces[nom]] = Piece(pieces[nom], nom or tr("(sans ensemble)"))
    piece = pieces[nom]
    cle = (piece, genre, type_inp)
    bloc = etat["blocs"].get(cle)
    if bloc is None:
        bloc = etat["blocs"][cle] = Bloc(piece, genre, type_inp)
    bloc.numeros.append(numero)
    bloc.noeuds.append(noeuds)


def _sections_inp(maillage: Maillage, etat: dict) -> None:
    """Rattache chaque section à ses pièces (MA6)."""
    pieces = etat["pieces_par_nom"]
    elements_piece: dict[int, int] = {}
    for bloc in maillage.blocs:
        for numero in bloc.numeros:
            elements_piece[numero] = bloc.piece

    def pieces_de(nom: str, vus: set) -> set[int]:
        if nom in pieces:
            return {pieces[nom]}
        if nom in vus or nom not in etat["elsets"]:
            return set()
        numeros, noms = etat["elsets"][nom]
        trouvees = {elements_piece[n] for n in numeros if n in elements_piece}
        for autre in noms:
            trouvees |= pieces_de(autre, vus | {nom})
        return trouvees

    for genre, ensemble, materiau in etat["sections"]:
        for numero in pieces_de(ensemble, set()):
            piece = maillage.pieces[numero]
            piece.nom_propriete = f"{genre} ({ensemble})"
            piece.nom_materiau = materiau
