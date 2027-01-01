"""
================================================================================
SimulHub — radcoeur/rad_edition.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 0.13 (2027-01-01, lot 1 explosifs : détonations /DFS DETPOINT/DETPLAN, ED24) ; 0.12 (2026-12-22, M5 : matériaux écrits au format du /BEGIN, ED23) ; 0.11 (2026-12-22, articulations et ressorts, ED22) ; 0.10 (2026-12-22, contact sur des groupes existants, ED21) ; 0.9 (2026-12-21, rotations RBODY) ; 0.8 (2026-12-21, repères cartésiens fixes) ; 0.7 (2026-12-20 : liaisons rigides /RBODY, /RBE2, /RBE3, ED20) ;
          0.6.1 (2026-12-19 : /BRIC20 rangé avec le maillage, hors arbre) ;
          0.6 (2026-12-19 : lot 7, groupes de nœuds et surfaces tirés
          d'une sélection à la souris, conditions sur ces nœuds, ED17–ED19) ;
          0.5 (2026-12-19 : lot 7, blocage /BCS et vitesse initiale
          /INIVEL sur des pièces ou un groupe, ED14–ED16) ;
          0.4 (2026-12-19 : inventaire des cartes par type pour l'arbre
          de la page Modèle, ED13) ; 0.3 (2026-12-18, lot 6c : contacts de la bibliothèque, contacts
          existants d'une pièce, ED11–ED12) ; 0.2 (2026-12-18, lot 6b :
          ajouter un matériau de la bibliothèque, ED8–ED10) ; 0.1 (2026-12-18, lot 6a : éditer le modèle depuis la
          page Modèle)
================================================================================

RÔLE DE CE MODULE
-----------------
Modifier un starter .rad ouvert dans la page Modèle de SimulHub, sans Qt :
  1. lister les pièces (/PART), matériaux (/MAT) et propriétés (/PROP) du
     fichier principal, avec ce qu'il faut pour réécrire un champ ;
  2. appliquer des CHANGEMENTS en attente (matériau ou propriété d'une
     pièce) au texte, et montrer l'aperçu ligne par ligne ;
  2b. (0.2) composer un MATÉRIAU DE LA BIBLIOTHÈQUE (rad_materiaux), dans
     les unités du /BEGIN, et le mettre en attente comme un AJOUT de cartes
     inséré avant /END ; une pièce peut alors recevoir ce matériau ;
  2c. (0.3) composer une RECETTE DE CONTACT de la bibliothèque (rad_contacts)
     pour des pièces choisies, en AJOUT avant /END, et relever les contacts
     EXISTANTS d'une pièce (/SURF, /GRNOD qui la citent, /INTER qui citent
     ces groupes) ;
  3. enregistrer par rad_fichier (F3, F4, F6), après avoir vérifié que le
     fichier n'a pas changé sur le disque depuis son ouverture ;
  4. tenir l'ORIGINAL dans `_inp2rad/` (choix de Louis du 2026-12-18) : la
     sortie d'inp2rad y est rangée, le .rad du dossier est la COPIE DE
     TRAVAIL, celle que le starter lit et que la page Modèle modifie.

Décision de Louis (2026-12-17) : aux lots 6 et 7, SimulHub écrit dans le
.rad, avec les garanties de rad_fichier. C'est la SEULE exception à la
lecture seule des dossiers d'études (docs/contexte_projet.md, section 7).

PAQUET
------
Module du paquet commun radcoeur/ (règles RC1–RC4 de radcoeur/__init__.py) :
bibliothèque standard seule, imports relatifs. Les messages sont en français,
comme ceux des autres modules du cœur.

PLACE DANS L'ARCHITECTURE
-------------------------
    rad_fichier.py      seul module qui lit et écrit un .rad (F1–F6)
    rad_edition.py  <-- CE MODULE : pièces, changements, aperçu, original
    vue3d/hub_maillage  géométrie (lecture seule, MA1), pour la vue 3D
    bureau/hub_gui_modele  page Modèle : panneau Pièce, modifications en
                        attente, boîte d'enregistrement

INVARIANTS
----------
  ED1 UN CHANGEMENT = UN CHAMP. Changer le matériau d'une pièce réécrit les
      colonnes 11 à 20 de la ligne de données de sa /PART (la propriété : les
      colonnes 1 à 10), valeur alignée à droite sur 10 caractères. Le reste
      de la ligne et tout le reste du fichier sont inchangés (D1 de rad_deck).
  ED2 FICHIER PRINCIPAL SEULEMENT. Seules les cartes écrites dans le fichier
      ouvert sont listées et modifiables ; un `#include` n'est jamais suivi
      ni écrit. Une pièce dont la ligne ne se lit pas en colonnes de 10 est
      listée NON MODIFIABLE, avec la raison.
  ED3 RIEN N'EST DEVINÉ : un nouveau matériau (une nouvelle propriété) doit
      être une carte /MAT (/PROP) du fichier principal. Sinon, refus nommé.
  ED4 REFUS SI LE FICHIER A CHANGÉ. L'empreinte SHA-256 des octets lus à
      l'ouverture est comparée à celle du fichier au moment d'enregistrer ;
      si elles diffèrent (RadEdit, autre page, reconversion), rien n'est
      écrit (ErreurConflit), et l'interface propose de recharger.
  ED5 ÉCRITURE PAR rad_fichier SEULEMENT (RC4) : sauvegarde de l'état
      précédent dans `_radedit/` (une génération, F4), écriture atomique
      (F3), contrôle de fidélité (F6).
  ED6 L'ORIGINAL N'EST JAMAIS MODIFIÉ ICI. `_inp2rad/<nom>` est écrit par
      lancer_inp2rad (sortie de la conversion) ; ce module ne fait que l'y
      COPIER une fois, avant le premier enregistrement, s'il n'existe pas
      encore (le fichier tel qu'il était avant toute modification par
      SimulHub). « Reprendre l'original » recopie l'original sur la copie de
      travail, par rad_fichier (donc avec sauvegarde).
  ED7 Le nom du dossier de l'original (`DOSSIER_ORIGINAL`) est aussi écrit
      dans outils/inp2rad/lancer_inp2rad.py, qui ne dépend pas de radcoeur :
      un test vérifie qu'ils restent égaux.
  ED8 (0.2) UN AJOUT SE PLACE AVANT /END, dans l'ordre de la liste
      d'attente ; sans /END (fichier inclus), à la fin du fichier. Les
      changements de champ portent sur des lignes situées avant /END : les
      numéros de ligne de ces changements sont donc les mêmes avant et après
      les ajouts.
  ED9 (0.2) UNITÉS LUES DANS /BEGIN, JAMAIS SUPPOSÉES. Le matériau est
      converti dans les unités du /BEGIN du fichier (rad_unites.lire_begin).
      Si elles ne se lisent pas, refus nommé : les unités par défaut de
      rad_config.ini, que RadEdit propose en rouge, ne sont pas employées
      ici, car la page Modèle n'a pas de champ pour les vérifier.
  ED10 (0.2) IDENTIFIANTS LIBRES dans le texte AVEC les modifications en
      attente : premier /MAT au-dessus du plus grand, premières fonctions à
      partir de `premier_id` du schéma (7001). Deux ajouts en attente ne
      peuvent pas prendre le même identifiant ; retirer un ajout retire les
      changements de pièce qui le désignent (`retirer`).
  ED11 (0.3) UN CONTACT EST UN AJOUT COMME UN AUTRE (ED8) : /SURF, /GRNOD
      puis /INTER composés par rad_contacts.composer, dans les unités du
      /BEGIN (ED9). Identifiants : règle K5 de rad_contacts (premier libre
      au-dessus des bases de rad_config.ini [contacts]), recensés sur le
      texte AVEC les modifications en attente ; deux contacts en attente ne
      peuvent pas prendre le même identifiant d'une famille.
  ED12 (0.3) CONTACTS EXISTANTS : LECTURE SIMPLE, DITE COMME TELLE. Une
      /SURF/PART... ou /GRNOD/PART... cite une pièce si son numéro figure
      dans ses lignes de données (colonnes de 10) ; une /INTER cite ces
      groupes si l'un d'eux est dans les DEUX PREMIERS champs de sa première
      ligne de données (forme des TYPE2, 7, 19, 24, 25). D'autres formes
      (/SURF/SEG, /GRNOD/NODE, /SUBSET, boîtes, interfaces dont les
      groupes sont ailleurs) ne sont pas suivies ; l'interface le dit.
  ED13 (0.4) INVENTAIRE PAR TYPE. `ModeleEditable.cartes` relève toutes les
      cartes du fichier principal jusqu'à /END (mot-clé complet, famille,
      identifiant, titre, rangs de ses lignes) ; `classer` les range dans les
      rubriques de l'arbre (RUBRIQUES, ordre de l'arbre). Les cartes de
      maillage (/NODE, éléments) et de structure (/BEGIN, /END) ne sont pas
      rangées : elles se voient comme pièces. Une famille inconnue va dans
      « autres », jamais perdue. Lecture seulement : rien n'est modifié.
  ED14 (0.5) UNE CONDITION EST UN AJOUT COMME UN AUTRE (ED8) : blocage
      (/BCS) ou vitesse initiale de translation (/INIVEL/TRA) sur des PIÈCES
      (un /GRNOD/PART est créé avec elles) ou sur un /GRNOD EXISTANT du
      fichier principal. Les identifiants (GRNOD, BCS, INIVEL) sont le plus
      grand déjà pris + 1, dans le texte AVEC les modifications en attente
      (ED10) : deux ajouts ne se marchent pas dessus.
  ED15 (0.5) FORMATS ÉCRITS ICI, PAS LUS DANS LES .cfg : /GRNOD/PART (10
      entiers de 10 par ligne), /BCS (Tra rot sur les colonnes 4–6 et 8–10,
      skew_ID et grnod_ID sur 10), /INIVEL/TRA (Vx Vy Vz sur 20, grnod_ID et
      skew_ID sur 10, puis Tstart et sens_ID sur 10). Ce sont les formes du
      manuel de référence 2022+ et du starter de l'étude exemple (/BEGIN
      2025). Repère global par défaut (skew 0). Un deck d'une version antérieure
      à 2022 pourrait refuser la seconde ligne de /INIVEL/TRA.
  ED16 (0.5) LES VALEURS RESTENT DU TEXTE (S2 de rad_insertion) : une vitesse
      saisie « -30000 » est écrite « -30000 », après contrôle que c'est un
      nombre qui tient dans 20 colonnes. Elles sont DANS LES UNITÉS DU DECK
      (pas de conversion) ; `unites_du_begin` ne sert qu'à les afficher. Un
      blocage sans aucun degré coché, une vitesse vide ou nulle sur les trois
      axes sont refusés : ils n'imposeraient rien.
  ED17 (0.6) GROUPE ET SURFACE D'UNE SÉLECTION. `composer_groupe_noeuds` écrit
      un /GRNOD/NODE (numéros de nœuds triés, sans doublon, 10 par ligne de
      10 colonnes) ; `composer_surface` un /SURF/SEG (une ligne par face :
      seg_ID laissé vide, puis 3 ou 4 numéros de nœuds sur 10, comme les
      /SURF/SEG écrits par inp2rad). L'ORIENTATION des faces est celle donnée
      par l'appelant (normale sortante pour une face d'élément volumique, voir
      MO9 de vue3d/hub_modele) : ce module ne connaît pas la géométrie. Ce sont
      des AJOUTS (AjoutEnsemble) comme les autres (ED8, ED10).
  ED18 (0.6) LES NŒUDS NE SONT PAS VÉRIFIÉS ICI : ce module lit le texte du
      fichier principal, pas le maillage (les /NODE peuvent être dans un
      fichier inclus). Les numéros viennent de la vue, qui a lu le même
      fichier ; seuls leur forme (entier > 0, 10 colonnes) et une face à 3 ou
      4 nœuds DISTINCTS sont contrôlés. Une sélection vide est refusée.
  ED19 (0.6) CONDITION SUR DES NŒUDS : `composer_condition(..., noeuds=...)`
      crée le /GRNOD/NODE avec la condition, dans le même ajout (comme le
      /GRNOD/PART des pièces, ED14). Pièces, groupe existant et nœuds sont
      trois cibles EXCLUSIVES.
  ED20 (0.7) LIAISON RIGIDE : `composer_liaison` écrit un /RBODY, un /RBE2
      ou un /RBE3 entre UN nœud (maître de /RBODY et /RBE2, nœud de
      référence, dépendant, de /RBE3) et UN /GRNOD existant (esclaves de
      /RBODY et /RBE2, nœuds indépendants de /RBE3). Le nœud n'est pas
      vérifié (ED18). Formats écrits dans le code, d'après la documentation
      de Radioss (champs de 10 colonnes, réels de 20), NON lus dans les .cfg :
        /RBODY : RBID ISENS NSKEW ISPHER MASS(20) Gnod_id IKREM ICOG Surf_id,
                 puis Jxx Jyy Jzz, Jxy Jyz Jxz (0 = calculés), Ioptoff Iexpams
                 (comme la sortie d'inp2rad, ICOG = 3 par défaut) ;
        /RBE2  : node_ID Trarot_ref Skew_ID grnd_ID Iflag ;
        /RBE3  : Node_IDr Trarot_ref N_set(=1) I_modif Iform, puis
                 WT(20) Trarot_M Skew_ID grnd_ID.
      Trarot = six 0/1 « TTT RRR » en 10 colonnes, comme /BCS (ED14).
  ED21 (0.10, M6) CONTACT SUR DES GROUPES EXISTANTS : `composer_contact(...,
      existants=...)` cite une /SURF, un /GRNOD ou un /GRBRIC déjà écrit au
      lieu d'en créer un (K13). Son numéro doit exister dans la famille
      attendue, sinon refus.
  ED22 (0.11, M6) ARTICULATION OU RESSORT : `composer_ressort` écrit une /PART
      (matériau 0), sa /PROP et un élément /SPRING entre deux nœuds. Le
      contenu de la /PROP vient de l'appelant. L'élément porte le numéro de
      sa /PART : les deux familles n'ont pas d'autre auteur ici.
  ED23 (0.12, M5) UN MATÉRIAU EST COMPOSÉ AU FORMAT DE LA VERSION DU /BEGIN
      (C14 de rad_cartes), donc parfois antérieur à celui du catalogue : c'est
      ainsi que le Starter le relira. Un paramètre qui n'existe pas dans cette
      version est refusé en le nommant (M4 de rad_materiaux). Les CONTACTS
      gardent le catalogue courant : leur recette est attachée au format de sa
      création (K2 de rad_contacts).
  ED24 (0.13, lot 1) DÉTONATIONS /DFS. `composer_detonation` ajoute, comme les
      conditions (ED14), un AjoutCondition de genre DETPOINT ou DETPLAN.
      DETPOINT se décline en point libre (X Y Z), nœud unique
      (/DFS/DETPOINT/NODE) ou groupe (/DFS/DETPOINT/SET, avec /GRNOD/NODE créé
      pour une sélection). DETPLAN prend un point et une normale non nulle.
      Famille d'identifiants partagée « DFS » (premier segment du mot-clé),
      carte SANS titre (le titre de l'ajout sert à la liste d'attente et au
      /GRNOD). Formats validés Starter + Engine OpenCourant 2026.

================================================================================
"""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import rad_contacts, rad_fichier, rad_materiaux, rad_unites
from .rad_cartes import ErreurRadEdit

__version__ = "0.13"

LARGEUR = 10                         # ED1 : champs entiers de /PART
COLONNE = {"propriete": 0, "materiau": 1}
DOSSIER_ORIGINAL = "_inp2rad"        # ED6, ED7

# États de la copie de travail par rapport à l'original (etat_copie).
SANS_ORIGINAL = "sans_original"
IDENTIQUE = "identique"
MODIFIEE = "modifiee"
CONVERSION_PLUS_RECENTE = "conversion_plus_recente"


class ErreurEdition(ErreurRadEdit):
    """Changement impossible (pièce, carte ou valeur), message présentable."""


class ErreurConflit(ErreurEdition):
    """Le fichier a changé sur le disque depuis son ouverture (ED4)."""


# =============================================================================
# Données
# =============================================================================

@dataclass
class CarteNommee:
    """/MAT ou /PROP du fichier principal : identifiant, type et titre."""

    identifiant: int
    genre: str                       # loi (ELAST, LAW2...) ou type (SOLID...)
    titre: str
    ligne: int                       # rang (0) de la ligne du mot-clé

    def libelle(self) -> str:
        """« 2 · ELAST · S235 », pour une liste de choix."""
        return " · ".join(p for p in (str(self.identifiant), self.genre, self.titre) if p)


@dataclass
class PieceRad:
    """/PART du fichier principal (ED1, ED2)."""

    numero: int
    titre: str
    ligne_mot_cle: int
    ligne_donnees: int | None        # rang (0) de la ligne prop / mat / subset
    propriete: int | None = None
    materiau: int | None = None
    raison: str = ""                 # non vide : pièce non modifiable

    @property
    def modifiable(self) -> bool:
        return self.ligne_donnees is not None and not self.raison


@dataclass(frozen=True)
class CarteRad:
    """Une carte du fichier principal, pour l'inventaire (ED13)."""

    mot_cle: str                     # tel qu'écrit, sans fin de ligne : /SURF/PART/EXT/101
    famille: str                     # premier segment en majuscules : SURF
    identifiant: int | None
    titre: str
    debut: int                       # rang (0) de la ligne du mot-clé
    fin: int                         # rang (0) exclu : mot-clé suivant

    def libelle(self) -> str:
        """« 101 · Projectile (SURF/PART/EXT) », pour l'arbre."""
        genre = "/".join(s.strip() for s in _segments(self.mot_cle)
                         if not s.strip().isdigit())
        tete = " · ".join(p for p in (str(self.identifiant) if self.identifiant is not None
                                      else "", self.titre) if p)
        return f"{tete} ({genre})" if tete else genre


# Rubriques de l'arbre de la page Modèle, dans l'ordre (ED13) : clé, familles.
# Les pièces et les groupes de nœuds viennent du maillage (hub_maillage) ;
# ils sont rangés ici aussi pour le compte, la page choisit sa source.
RUBRIQUES = (
    ("surfaces", ("SURF", "LINE")),
    ("materiaux", ("MAT", "FAIL", "VISC", "LEAK", "EOS")),
    ("proprietes", ("PROP",)),
    ("contacts", ("INTER", "FRICTION")),
    ("conditions_limites", ("BCS", "IMPVEL", "IMPDISP", "IMPACC", "CLOAD", "PLOAD",
                            "GRAV", "RWALL", "FIXVEL", "DFS")),
    ("conditions_initiales", ("INIVEL", "INITEMP", "INIGRAV", "INIBRI", "INISHE")),
    ("liaisons", ("RBODY", "RBE2", "RBE3", "SPRING", "MERGE", "TIE", "KJOINT")),
    ("fonctions", ("FUNCT", "TABLE", "MOVE_FUNCT")),
    ("sorties", ("TH", "ANIM", "OUTP", "PRINT", "DT", "RUN", "STOP", "VERS", "TFILE",
                 "H3D", "IOFLAG")),
)
# Ni rangées ni « autres » : maillage, pièces, groupes, structure.
FAMILLES_HORS_ARBRE = frozenset({
    "BEGIN", "END", "NODE", "PART", "GRNOD", "SUBSET", "BRICK", "TETRA4", "TETRA10",
    "BRIC20",  # 0.6.1 : hexas à 20 nœuds écrits par inp2rad (C3D20 / C3D20R)
    "PENTA6", "SHELL", "SH3N", "BEAM", "TRUSS", "SPRING_ELEM", "QUAD", "TRIA", "SPHCEL",
    "GRBRIC", "GRSHEL", "GRSH3N", "GRBEAM", "GRTRUS", "GRSPRI", "GRPART", "SKEW", "FRAME",
    "TITLE", "UNIT",
})
AUTRES = "autres"


def classer(cartes: list[CarteRad]) -> dict[str, list[CarteRad]]:
    """Cartes rangées par rubrique (ED13). Toutes les clés de RUBRIQUES sont
    présentes, plus AUTRES ; l'ordre du fichier est gardé dans chaque rubrique."""
    rubriques: dict[str, list[CarteRad]] = {cle: [] for cle, _ in RUBRIQUES}
    rubriques[AUTRES] = []
    par_famille = {famille: cle for cle, familles in RUBRIQUES for famille in familles}
    for carte in cartes:
        if carte.famille in FAMILLES_HORS_ARBRE:
            continue
        rubriques[par_famille.get(carte.famille, AUTRES)].append(carte)
    return rubriques


@dataclass(frozen=True)
class Changement:
    """Nouveau matériau ou nouvelle propriété d'une pièce, en attente."""

    piece: int
    champ: str                       # "materiau" ou "propriete"
    nouveau: int


@dataclass(frozen=True)
class AjoutMateriau:
    """Matériau de la bibliothèque composé, en attente d'insertion (ED8–ED10).

    `texte` est le bloc rendu par rad_materiaux.composer_insertion : /MAT,
    /VISC et /FAIL éventuels, puis les /FUNCT des courbes.
    """

    nom: str                         # nom dans la bibliothèque (titre du /MAT)
    genre: str                       # loi écrite : LAW2, LAW42...
    id_materiau: int
    ids_fonctions: tuple[int, ...]
    texte: str

    def carte(self) -> "CarteNommee":
        """La carte /MAT telle qu'une liste de choix la montre (ligne -1 :
        pas encore dans le fichier)."""
        return CarteNommee(self.id_materiau, self.genre, self.nom, -1)


@dataclass(frozen=True)
class AjoutContact:
    """Recette de contact composée, en attente d'insertion (ED11).

    `ids` : identifiants pris par famille (« SURF », « GRNOD », « INTER »).
    `pieces` : (libellé du rôle, numéros des pièces), pour la liste d'attente.
    """

    nom: str                         # nom de la recette
    texte: str
    ids: tuple[tuple[str, tuple[int, ...]], ...]
    pieces: tuple[tuple[str, tuple[int, ...]], ...]

    def ids_de(self, famille: str) -> tuple[int, ...]:
        """Identifiants de cette famille pris par l'ajout."""
        return dict(self.ids).get(famille, ())


@dataclass(frozen=True)
class AjoutCondition:
    """Blocage ou vitesse initiale composé, en attente d'insertion (ED14).

    `ids` : identifiants pris par famille (« GRNOD » s'il est créé, « BCS »
    ou « INIVEL »). `cible` : ce qui reçoit la condition, pour la liste
    d'attente (« pièces 1, 2 », « groupe 12 »).
    """

    genre: str                       # « BCS » ou « INIVEL »
    titre: str
    texte: str
    ids: tuple[tuple[str, tuple[int, ...]], ...]
    cible: str

    def ids_de(self, famille: str) -> tuple[int, ...]:
        """Identifiants de cette famille pris par l'ajout."""
        return dict(self.ids).get(famille, ())


@dataclass(frozen=True)
class AjoutEnsemble:
    """Groupe de nœuds (/GRNOD/NODE) ou surface (/SURF/SEG) composé à partir
    d'une sélection, en attente d'insertion (ED17).

    `genre` : « GRNOD » ou « SURF ». `nombre` : nœuds ou faces, pour la liste
    d'attente.
    """

    genre: str
    titre: str
    texte: str
    ids: tuple[tuple[str, tuple[int, ...]], ...]
    nombre: int

    def ids_de(self, famille: str) -> tuple[int, ...]:
        """Identifiants de cette famille pris par l'ajout."""
        return dict(self.ids).get(famille, ())


@dataclass(frozen=True)
class AjoutLiaison:
    """/RBODY, /RBE2 ou /RBE3 composé, en attente d'insertion (ED20)."""

    genre: str                       # « RBODY », « RBE2 » ou « RBE3 »
    titre: str
    texte: str
    ids: tuple[tuple[str, tuple[int, ...]], ...]
    cible: str

    def ids_de(self, famille: str) -> tuple[int, ...]:
        """Identifiants de cette famille pris par l'ajout."""
        return dict(self.ids).get(famille, ())


AJOUTS = (AjoutMateriau, AjoutContact, AjoutCondition, AjoutEnsemble, AjoutLiaison)
# Ajouts qui prennent des identifiants par famille (ED10, ED11, ED14, ED17).
AJOUTS_IDS = (AjoutContact, AjoutCondition, AjoutEnsemble, AjoutLiaison)


@dataclass(frozen=True)
class GroupeExistant:
    """/SURF ou /GRNOD du fichier principal qui cite une pièce (ED12)."""

    famille: str                     # « SURF » ou « GRNOD »
    identifiant: int
    mot_cle: str                     # ligne du mot-clé, sans l'identifiant
    titre: str


@dataclass(frozen=True)
class InterfaceExistante:
    """/INTER du fichier principal qui cite un groupe d'une pièce (ED12)."""

    identifiant: int
    genre: str                       # TYPE7, TYPE19...
    titre: str
    groupes: tuple[int, ...]         # identifiants cités parmi ceux de la pièce


# =============================================================================
# Lecture des cartes du fichier principal (ED2)
# =============================================================================

def _segments(ligne: str) -> list[str]:
    return [s for s in ligne.strip().split("/") if s]


def _identifiant(segments: list[str]) -> int | None:
    """Premier segment entièrement numérique après le mot-clé (le second est
    l'identifiant d'unité, ignoré)."""
    for segment in segments[1:]:
        texte = segment.strip()
        if texte.isdigit():
            return int(texte)
    return None


def _genre(segments: list[str]) -> str:
    """Loi d'un /MAT ou type d'un /PROP : le segment qui suit le mot-clé."""
    if len(segments) > 1 and not segments[1].strip().isdigit():
        return segments[1].strip()
    return ""


def _lignes_utiles(lignes: list[str], debut: int) -> list[int]:
    """Rangs des lignes de la carte qui commence à `debut`, hors commentaires,
    jusqu'au mot-clé suivant."""
    rangs = []
    for rang in range(debut + 1, len(lignes)):
        texte = lignes[rang]
        if texte.startswith("/"):
            break
        if texte.startswith("#"):
            continue
        rangs.append(rang)
    return rangs


def lire_champs(ligne: str) -> tuple[int | None, int | None, str]:
    """(propriété, matériau, raison) lus dans une ligne de /PART (ED1).

    Cas limite : une ligne écrite en format libre (séparée par des espaces
    hors des colonnes, ou des virgules) n'est pas modifiable sans risque de
    tout décaler ; elle est signalée, jamais réécrite.
    """
    valeurs = []
    for colonne in (0, 1):
        brut = ligne[colonne * LARGEUR:(colonne + 1) * LARGEUR]
        texte = brut.strip()
        if "," in ligne[:2 * LARGEUR]:
            return None, None, "ligne en format libre (virgules)"
        if not texte:
            valeurs.append(0)
            continue
        if not texte.lstrip("-").isdigit():
            return None, None, "ligne non lisible en colonnes de 10"
        valeurs.append(int(texte))
    return valeurs[0], valeurs[1], ""


@dataclass
class ModeleEditable:
    """Un starter .rad ouvert pour modification (ED1 à ED5)."""

    chemin: Path
    document: rad_fichier.Document
    empreinte: str
    pieces: dict[int, PieceRad] = field(default_factory=dict)
    materiaux: dict[int, CarteNommee] = field(default_factory=dict)
    proprietes: dict[int, CarteNommee] = field(default_factory=dict)
    cartes: list[CarteRad] = field(default_factory=list)          # ED13

    # --- ouverture ----------------------------------------------------------

    @classmethod
    def ouvrir(cls, chemin: str | Path) -> "ModeleEditable":
        """Lit le fichier et relève pièces, matériaux, propriétés (ED2).

        Raises:
            rad_fichier.ErreurFichier : fichier illisible.
        """
        chemin = Path(chemin)
        document = rad_fichier.lire(chemin)
        modele = cls(chemin=chemin, document=document, empreinte=empreinte_fichier(chemin))
        modele._relever()
        return modele

    def _relever(self) -> None:
        lignes = self.document.texte.split("\n")
        for rang, texte in enumerate(lignes):
            if not texte.startswith("/"):
                continue
            segments = _segments(texte)
            if not segments:
                continue
            mot = segments[0].strip().upper()
            if mot == "END":
                break                                    # comme le starter
            self._inventorier(lignes, rang, segments)    # ED13
            if mot not in ("PART", "MAT", "PROP"):
                continue
            identifiant = _identifiant(segments)
            if identifiant is None:
                continue
            utiles = _lignes_utiles(lignes, rang)
            titre = lignes[utiles[0]].strip() if utiles else ""
            if mot == "MAT":
                self.materiaux[identifiant] = CarteNommee(identifiant, _genre(segments), titre, rang)
            elif mot == "PROP":
                self.proprietes[identifiant] = CarteNommee(identifiant, _genre(segments), titre, rang)
            else:
                self._relever_piece(identifiant, titre, rang, utiles, lignes)

    def _inventorier(self, lignes: list[str], rang: int, segments: list[str]) -> None:
        """Ajoute la carte qui commence au rang `rang` à l'inventaire (ED13)."""
        fin = rang + 1
        while fin < len(lignes) and not lignes[fin].startswith("/"):
            fin += 1
        utiles = _lignes_utiles(lignes, rang)
        titre = lignes[utiles[0]].strip() if utiles else ""
        self.cartes.append(CarteRad(lignes[rang].rstrip(), segments[0].strip().upper(),
                                    _identifiant(segments), titre, rang, fin))

    def texte_carte(self, carte: CarteRad) -> str:
        """Lignes de la carte, telles qu'écrites dans le fichier (ED13)."""
        return "\n".join(self.document.texte.split("\n")[carte.debut:carte.fin]).rstrip("\n")

    def pieces_avec(self, champ: str, identifiant: int) -> list[int]:
        """Pièces dont le matériau (ou la propriété) est `identifiant`, dans le fichier."""
        return [n for n, p in self.pieces.items()
                if (p.materiau if champ == "materiau" else p.propriete) == identifiant]

    def _relever_piece(self, numero, titre, rang, utiles, lignes) -> None:
        if len(utiles) < 2:
            self.pieces[numero] = PieceRad(numero, titre, rang, None,
                                           raison="ligne prop / mat absente")
            return
        donnees = utiles[1]
        propriete, materiau, raison = lire_champs(lignes[donnees])
        self.pieces[numero] = PieceRad(numero, titre, rang, donnees, propriete, materiau, raison)

    # --- changements ---------------------------------------------------------

    def valeur_actuelle(self, piece: int, champ: str) -> int | None:
        """Valeur lue dans le fichier, avant tout changement."""
        trouvee = self.pieces.get(piece)
        if trouvee is None:
            return None
        return trouvee.materiau if champ == "materiau" else trouvee.propriete

    def materiaux_avec(self, attente: list) -> dict[int, CarteNommee]:
        """Les /MAT du fichier et ceux des ajouts en attente (0.2)."""
        cartes = dict(self.materiaux)
        for element in attente:
            if isinstance(element, AjoutMateriau):
                cartes[element.id_materiau] = element.carte()
        return cartes

    def verifier(self, changement: Changement, attente: list = ()) -> None:
        """Lève ErreurEdition si le changement ne peut pas être appliqué (ED2, ED3).

        `attente` (0.2) : un matériau d'un ajout en attente est accepté.
        """
        piece = self.pieces.get(changement.piece)
        if piece is None:
            raise ErreurEdition(f"La pièce {changement.piece} n'est pas dans le fichier principal.")
        if not piece.modifiable:
            raise ErreurEdition(f"Pièce {piece.numero} non modifiable : {piece.raison}.")
        if changement.champ not in COLONNE:
            raise ErreurEdition(f"Champ inconnu : {changement.champ}.")
        cartes = (self.materiaux_avec(attente) if changement.champ == "materiau"
                  else self.proprietes)
        if changement.nouveau not in cartes:
            quoi = "matériau (/MAT)" if changement.champ == "materiau" else "propriété (/PROP)"
            raise ErreurEdition(f"Aucun {quoi} n°{changement.nouveau} dans le fichier principal.")
        if len(str(changement.nouveau)) > LARGEUR:
            raise ErreurEdition(f"Identifiant trop long pour 10 colonnes : {changement.nouveau}.")

    def ajouter(self, attente: list, changement) -> list:
        """Nouvelle liste d'attente : remplace un changement du même champ de la
        même pièce ; le retire s'il ramène la valeur du fichier. (0.2) Un
        AjoutMateriau est ajouté à la fin, après contrôle de ses identifiants.

        Raises:
            ErreurEdition : changement impossible (rien n'est ajouté).
        """
        if isinstance(changement, AJOUTS):
            self._verifier_ajout(attente, changement)
            return list(attente) + [changement]
        reste = [c for c in attente
                 if isinstance(c, AJOUTS) or (c.piece, c.champ) != (changement.piece, changement.champ)]
        # Revenir à la valeur du fichier n'écrit rien : accepté même si cette
        # valeur désigne une carte hors du fichier principal (cas limite).
        if (changement.piece in self.pieces
                and changement.nouveau == self.valeur_actuelle(changement.piece, changement.champ)):
            return reste
        self.verifier(changement, attente)
        return reste + [changement]

    def _verifier_ajout(self, attente: list, ajout) -> None:
        """ED10, ED11 : identifiants libres dans le fichier et parmi les ajouts en attente."""
        if isinstance(ajout, AJOUTS_IDS):
            familles = set(rad_contacts.FAMILLES_IDS) | {f for f, _ in ajout.ids}
            for famille in sorted(familles):
                pris = {i for e in attente if isinstance(e, AJOUTS_IDS)
                        for i in e.ids_de(famille)}
                doublons = sorted(pris & set(ajout.ids_de(famille)))
                if doublons:
                    raise ErreurEdition(f"/{famille} déjà en attente : "
                                        + ", ".join(str(i) for i in doublons) + ".")
            return
        if ajout.id_materiau in self.materiaux_avec(attente):
            raise ErreurEdition(f"Le matériau {ajout.id_materiau} existe déjà "
                                "(dans le fichier ou en attente).")
        pris = {i for e in attente if isinstance(e, AjoutMateriau) for i in e.ids_fonctions}
        doublons = sorted(pris & set(ajout.ids_fonctions))
        if doublons:
            raise ErreurEdition("Fonction(s) déjà en attente : "
                                + ", ".join(str(i) for i in doublons) + ".")

    def retirer(self, attente: list, element) -> list:
        """Nouvelle liste d'attente sans `element` (0.2, ED10).

        Retirer un AjoutMateriau retire aussi les changements de pièce qui
        désignent son matériau : sans lui, ils n'auraient plus de sens.
        """
        reste = [e for e in attente if e != element]
        if isinstance(element, AjoutMateriau):
            reste = [e for e in reste
                     if not (isinstance(e, Changement) and e.champ == "materiau"
                             and e.nouveau == element.id_materiau)]
        return reste

    def _rang_fin(self, lignes: list[str]) -> int:
        """Rang (0) de la ligne /END, ou fin du fichier sans /END (ED8)."""
        for rang, texte in enumerate(lignes):
            segments = _segments(texte) if texte.startswith("/") else []
            if segments and segments[0].strip().upper() == "END":
                return rang
        # Sans /END : après la dernière ligne non vide (un fichier qui finit
        # par un saut de ligne garde ce saut de ligne en dernier).
        rang = len(lignes)
        while rang > 0 and not lignes[rang - 1].strip():
            rang -= 1
        return rang

    def _lignes_modifiees(self, attente: list) -> tuple[list[str], int, int]:
        """(lignes du texte modifié, rang du premier ajout, nombre de lignes ajoutées)."""
        lignes = self.document.texte.split("\n")
        for changement in attente:
            if isinstance(changement, AJOUTS):
                continue
            self.verifier(changement, attente)
            piece = self.pieces[changement.piece]
            lignes[piece.ligne_donnees] = remplacer_champ(
                lignes[piece.ligne_donnees], COLONNE[changement.champ], changement.nouveau)
        ajoutees: list[str] = []
        for ajout in attente:
            if isinstance(ajout, AJOUTS):
                ajoutees += ajout.texte.rstrip("\n").split("\n")
        debut = self._rang_fin(lignes)
        lignes[debut:debut] = ajoutees
        return lignes, debut, len(ajoutees)

    def texte_modifie(self, attente: list) -> str:
        """Le texte du fichier après les changements (ED1) et les ajouts (ED8)."""
        return "\n".join(self._lignes_modifiees(attente)[0])

    def apercu(self, attente: list) -> list[tuple[int, str | None, str]]:
        """(numéro de ligne à partir de 1, avant, après) pour chaque ligne changée.

        (0.2) Une ligne ajoutée a `avant` = None et le numéro qu'elle aura
        dans le fichier écrit. Les changements de champ précèdent /END, donc
        leur numéro ne bouge pas (ED8).
        """
        avant = self.document.texte.split("\n")
        apres, debut, nombre = self._lignes_modifiees(attente)
        resultat = [(rang + 1, a, b) for rang, (a, b) in enumerate(zip(avant[:debut], apres[:debut]))
                    if a != b]
        resultat += [(rang + 1, None, apres[rang]) for rang in range(debut, debut + nombre)]
        return resultat

    # --- enregistrement ---------------------------------------------------------

    def a_change_sur_le_disque(self) -> bool:
        """Vrai si le fichier n'est plus celui qui a été lu (ED4)."""
        try:
            return empreinte_fichier(self.chemin) != self.empreinte
        except OSError:
            return True

    def enregistrer(self, attente: list,
                    mode: str = rad_fichier.MODE_DOSSIER_CACHE) -> Path | None:
        """Écrit les changements (ED4, ED5, ED6). Retourne la sauvegarde.

        Avant le premier enregistrement d'un fichier sans original, l'état
        actuel est copié dans `_inp2rad/` (ED6).

        Raises:
            ErreurConflit : fichier changé sur le disque, rien n'est écrit.
            ErreurEdition : changement impossible, rien n'est écrit.
            rad_fichier.ErreurFichier : écriture refusée ou impossible.
        """
        if not attente:
            raise ErreurEdition("Aucune modification à enregistrer.")
        texte = self.texte_modifie(attente)
        if self.a_change_sur_le_disque():
            raise ErreurConflit(
                f"{self.chemin.name} a changé sur le disque depuis son ouverture "
                "(RadEdit, une autre fenêtre ou une reconversion). Rien n'a été écrit : "
                "rechargez le modèle, puis refaites les modifications.")
        garder_original(self.chemin)
        sauvegarde = rad_fichier.ecrire(self.document, texte, mode)
        self.document.texte = texte
        self.empreinte = empreinte_fichier(self.chemin)
        self.pieces.clear()
        self.materiaux.clear()
        self.proprietes.clear()
        self.cartes.clear()                                   # ED13
        self._relever()
        return sauvegarde


# =============================================================================
# Matériau de la bibliothèque (0.2, ED8–ED10)
# =============================================================================

def composer_materiau(modele: ModeleEditable, attente: list, schema, catalogue, materiau,
                      nom_loi: str, *, nom_rupture: str = "", nom_viscosite: str = "",
                      options_actives: frozenset[str] = frozenset(),
                      avec_commentaires: bool = True) -> AjoutMateriau:
    """Compose un matériau de la bibliothèque pour ce fichier (ED9, ED10).

    Les unités sont celles du /BEGIN, les identifiants les premiers libres
    dans le texte AVEC les modifications en attente. Toute la composition
    est faite par rad_materiaux.composer_insertion (conversion d'unités,
    contrôle des champs, M7 à M9).

    Raises:
        ErreurEdition : unités illisibles ou identifiant déjà pris.
        ErreurRadEdit : composition impossible (message de rad_materiaux).
    """
    texte = modele.texte_modifie(attente)
    try:
        unites = rad_unites.lire_begin(texte, catalogue)
    except ErreurRadEdit as erreur:
        raise ErreurEdition(
            f"Unités du fichier illisibles : {erreur}. Le matériau n'est converti que dans "
            "les unités écrites dans /BEGIN.") from erreur
    catalogue = catalogue.pour_version(rad_unites.version_begin(texte))       # ED23
    id_materiau = rad_materiaux.premier_id_libre(
        rad_materiaux.ids_utilises(texte, ("MAT",), avec_type=True))
    id_courbe = rad_materiaux.premier_id_libre(
        rad_materiaux.ids_utilises(texte, schema.fonction.mots_cles_ids, avec_type=False),
        a_partir_de=schema.fonction.premier_id)
    insertion = rad_materiaux.composer_insertion(
        schema, catalogue, materiau, nom_loi, unites, id_materiau,
        nom_rupture=nom_rupture, options_actives=options_actives,
        id_premiere_courbe=id_courbe, avec_commentaires=avec_commentaires,
        nom_viscosite=nom_viscosite)
    conflits = rad_materiaux.conflits_d_identifiants(schema, texte, insertion)
    if conflits:
        raise ErreurEdition(f"Insertion refusée : {conflits}.")
    genre = ""
    for ligne in insertion.texte.split("\n"):
        segments = _segments(ligne) if ligne.startswith("/") else []
        if segments and segments[0].strip().upper() == "MAT":
            genre = _genre(segments)
            break
    return AjoutMateriau(nom=materiau.nom, genre=genre, id_materiau=insertion.id_materiau,
                         ids_fonctions=tuple(sorted(insertion.ids_courbes.values())),
                         texte=insertion.texte)


# =============================================================================
# Contacts (0.3, ED11–ED12)
# =============================================================================

def composer_contact(modele: ModeleEditable, attente: list, catalogue, table_unites,
                     reglages_contacts, contact, pieces: dict[str, list[int]],
                     valeurs: dict[str, float] | None = None,
                     existants: dict[str, int] | None = None) -> AjoutContact:
    """Compose une recette de contact pour ce fichier (ED9, ED11).

    `table_unites` : table des unités du schéma des matériaux (partagée par
    rad_contacts). `reglages_contacts` : section [contacts] de
    rad_config.ini (bases des identifiants). `pieces` : numéros de pièces par
    nom de rôle. `valeurs` : paramètres saisis, dans l'unité du paramètre.
    `existants` : numéro d'un groupe déjà écrit dans le fichier principal, par
    clé de groupe de la recette (ED21, K13 de rad_contacts).

    Raises:
        ErreurEdition : unités illisibles, pièce absente du fichier principal.
        ErreurRadEdit : composition impossible (message de rad_contacts).
    """
    texte = modele.texte_modifie(attente)
    try:
        unites = rad_unites.lire_begin(texte, catalogue)
    except ErreurRadEdit as erreur:
        raise ErreurEdition(
            f"Unités du fichier illisibles : {erreur}. Le contact n'est converti que dans "
            "les unités écrites dans /BEGIN.") from erreur
    recensement = rad_contacts.recenser(texte)
    connues = {p.id for p in recensement.pieces}
    for role, numeros in pieces.items():
        absentes = [n for n in numeros if n not in connues]
        if absentes:
            raise ErreurEdition("Pièce(s) absente(s) du fichier principal : "
                                + ", ".join(str(n) for n in absentes) + ".")
    existants = dict(existants or {})
    for nom, numero in existants.items():                              # ED21
        groupe = contact.groupe(nom)
        if groupe is None or numero not in recensement.ids.get(groupe.famille, ()):
            raise ErreurEdition(f"Groupe {nom} : aucune carte n°{numero} dans le fichier principal.")
    motifs = rad_contacts.controler_surfaces_maillage(contact, pieces, recensement)
    if motifs:
        raise ErreurEdition("Insertion refusée : " + " ; ".join(motifs))
    attribution = rad_contacts.attribuer_ids(
        contact, recensement, reglages_contacts.base_id_surf,
        reglages_contacts.base_id_grnod, reglages_contacts.base_id_inter,
        getattr(reglages_contacts, "base_id_grbric", None), existants)
    motifs = rad_contacts.conflits(contact, attribution, recensement, existants)
    if motifs:
        raise ErreurEdition("Insertion refusée : " + " ; ".join(motifs))
    affectation = rad_contacts.Affectation(pieces={r: list(n) for r, n in pieces.items()},
                                           attribution=attribution, valeurs=dict(valeurs or {}),
                                           existants=existants)
    bloc = rad_contacts.composer(contact, catalogue, unites, table_unites, affectation)
    ids: dict[str, list[int]] = {f: [] for f in rad_contacts.FAMILLES_IDS}
    for groupe in contact.groupes:
        if groupe.nom in attribution.groupes and groupe.nom not in existants:
            ids[groupe.famille].append(attribution.groupes[groupe.nom])
    ids["INTER"] += list(attribution.interfaces.values())
    libelles = []
    for role, numeros in pieces.items():
        trouve = contact.role(role)
        libelles.append((trouve.libelle if trouve else role, tuple(numeros)))
    return AjoutContact(nom=contact.nom, texte=bloc,
                        ids=tuple((f, tuple(v)) for f, v in ids.items() if v),
                        pieces=tuple(libelles))


def _entiers(ligne: str) -> list[int]:
    """Entiers lus en colonnes de 10 (champs vides ou non entiers ignorés)."""
    valeurs = []
    for debut in range(0, len(ligne.rstrip()), LARGEUR):
        texte = ligne[debut:debut + LARGEUR].strip()
        if texte.lstrip("-").isdigit():
            valeurs.append(int(texte))
    return valeurs


def contacts_de_piece(texte: str, piece: int) -> tuple[list[GroupeExistant], list[InterfaceExistante]]:
    """Groupes et interfaces du texte qui citent une pièce (lecture simple, ED12).

    Ne regarde que le fichier principal, jusqu'à /END.
    """
    lignes = texte.split("\n")
    groupes: list[GroupeExistant] = []
    inters: list[tuple[int, str, str, list[int]]] = []
    for rang, ligne in enumerate(lignes):
        if not ligne.startswith("/"):
            continue
        segments = _segments(ligne)
        if not segments:
            continue
        mot = segments[0].strip().upper()
        if mot == "END":
            break
        if mot not in ("SURF", "GRNOD", "GRBRIC", "INTER"):
            continue
        identifiant = _identifiant(segments)
        if identifiant is None:
            continue
        utiles = _lignes_utiles(lignes, rang)
        titre = lignes[utiles[0]].strip() if utiles else ""
        donnees = utiles[1:]
        if mot == "INTER":
            premiers = _entiers(lignes[donnees[0]])[:2] if donnees else []
            genre = "/".join(s.upper() for s in segments[1:] if not s.isdigit())
            inters.append((identifiant, genre, titre, premiers))
            continue
        if len(segments) < 2 or segments[1].strip().upper() != "PART":
            continue                              # /SURF/SEG, /GRNOD/NODE... non suivis
        cites = {n for rang_donnee in donnees for n in _entiers(lignes[rang_donnee])}
        if piece in cites:
            sans_id = "/" + "/".join(s.strip() for s in segments if s.strip() != str(identifiant))
            groupes.append(GroupeExistant(mot, identifiant, sans_id, titre))
    ids_groupes = {g.identifiant for g in groupes if g.famille in ("SURF", "GRNOD")}
    ids_par_famille = {f: {g.identifiant for g in groupes if g.famille == f}
                       for f in ("GRNOD", "GRBRIC")}
    interfaces = []
    for i, genre, titre, premiers in inters:
        if genre == "LAGMUL/TYPE16":
            lies = tuple(x for x, f in zip(premiers, ("GRNOD", "GRBRIC"))
                         if x in ids_par_famille[f])
        elif genre in ("LAGMUL/TYPE17", "HERTZ/TYPE17"):
            lies = tuple(x for x in premiers if x in ids_par_famille["GRBRIC"])
        else:
            lies = tuple(x for x in premiers if x in ids_groupes)
        if lies:
            interfaces.append(InterfaceExistante(i, genre, titre, lies))
    return groupes, interfaces


def remplacer_champ(ligne: str, colonne: int, valeur: int) -> str:
    """Réécrit un champ entier de 10 caractères, aligné à droite (ED1).

    Cas limite : une ligne plus courte que le champ est complétée par des
    espaces jusqu'au début du champ ; rien n'est ajouté après lui.
    """
    debut, fin = colonne * LARGEUR, (colonne + 1) * LARGEUR
    texte = str(valeur)
    if len(texte) > LARGEUR:
        raise ErreurEdition(f"Identifiant trop long pour 10 colonnes : {valeur}.")
    ligne = ligne.ljust(debut)
    return ligne[:debut] + texte.rjust(LARGEUR) + ligne[fin:]


def empreinte_fichier(chemin: Path) -> str:
    """SHA-256 des octets du fichier (ED4)."""
    return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()


# =============================================================================
# Original et copie de travail (ED6)
# =============================================================================

def chemin_original(copie: str | Path) -> Path:
    """`<dossier>/_inp2rad/<nom>` pour la copie de travail `<dossier>/<nom>`."""
    copie = Path(copie)
    return copie.parent / DOSSIER_ORIGINAL / copie.name


def garder_original(copie: str | Path) -> Path | None:
    """Copie le fichier dans `_inp2rad/` s'il n'y a pas encore d'original (ED6).

    Retourne le chemin de l'original créé, ou None s'il existait déjà. La
    copie est atomique (temporaire puis remplacement) ; un original existant
    n'est jamais remplacé.
    """
    copie = Path(copie)
    original = chemin_original(copie)
    if original.exists():
        return None
    original.parent.mkdir(parents=True, exist_ok=True)
    descripteur, nom = tempfile.mkstemp(dir=str(original.parent), prefix=copie.name + ".",
                                        suffix=".temporaire")
    os.close(descripteur)
    try:
        shutil.copy2(copie, nom)
        if original.exists():                       # course improbable : ne rien écraser
            return None
        os.replace(nom, original)
        nom = ""
        return original
    except OSError as erreur:
        raise rad_fichier.ErreurFichier(f"Copie de l'original impossible : {erreur}") from erreur
    finally:
        if nom and Path(nom).exists():
            Path(nom).unlink()


def etat_copie(copie: str | Path) -> str:
    """Où en est la copie de travail par rapport à l'original.

    SANS_ORIGINAL, IDENTIQUE, MODIFIEE (modifiée depuis la conversion), ou
    CONVERSION_PLUS_RECENTE (une reconversion a déposé dans `_inp2rad/` un
    original plus récent que la copie de travail, qui garde ses
    modifications : elles ne sont pas dans la nouvelle conversion).
    """
    copie = Path(copie)
    original = chemin_original(copie)
    if not original.is_file() or not copie.is_file():
        return SANS_ORIGINAL
    if empreinte_fichier(original) == empreinte_fichier(copie):
        return IDENTIQUE
    if original.stat().st_mtime > copie.stat().st_mtime:
        return CONVERSION_PLUS_RECENTE
    return MODIFIEE


def reprendre_original(copie: str | Path, mode: str = rad_fichier.MODE_DOSSIER_CACHE) -> Path | None:
    """Remplace la copie de travail par l'original (ED5, ED6).

    La copie actuelle est sauvegardée par rad_fichier (F4). Retourne le
    chemin de cette sauvegarde.

    Raises:
        ErreurEdition : pas d'original.
        rad_fichier.ErreurFichier : écriture refusée ou impossible.
    """
    copie = Path(copie)
    original = chemin_original(copie)
    if not original.is_file():
        raise ErreurEdition(f"Aucun original dans {DOSSIER_ORIGINAL} pour {copie.name}.")
    source = rad_fichier.lire(original)
    actuel = rad_fichier.lire(copie)
    # Fins de ligne et saut final de l'ORIGINAL : c'est lui qu'on reprend.
    actuel.fin_de_ligne, actuel.saut_final, actuel.melange = (
        source.fin_de_ligne, source.saut_final, source.melange)
    return rad_fichier.ecrire(actuel, source.texte, mode)


# =============================================================================
# Conditions aux limites et initiales (ED14–ED16, 0.5)
# =============================================================================

BCS, INIVEL = "BCS", "INIVEL"
LARGEUR_REEL = 20
DDL = ("Tx", "Ty", "Tz", "Wx", "Wy", "Wz")
GRNOD, SURF = "GRNOD", "SURF"
RBODY, RBE2, RBE3 = "RBODY", "RBE2", "RBE3"                            # ED20
GENRES_LIAISON = (RBODY, RBE2, RBE3)
SPRING = "SPRING"                      # ED22
# Lot 1 explosifs : détonations /DFS (DETPOINT et DETPLAN). La famille d'IDs
# partagée est « DFS » (premier segment du mot-clé, ED10) ; le sous-type
# (point libre, nœud, groupe, plan) est porté par le texte de la carte.
DETPOINT, DETPLAN = "DETPOINT", "DETPLAN"
GENRES_DETONATION = (DETPOINT, DETPLAN)
DFS = "DFS"
TITRES_PAR_DEFAUT = {BCS: "Blocage", INIVEL: "Vitesse initiale",
                     GRNOD: "Groupe de noeuds", SURF: "Surface",
                     RBODY: "Corps rigide", RBE2: "RBE2", RBE3: "RBE3", SPRING: "Ressort",
                     DETPOINT: "Detonation ponctuelle", DETPLAN: "Detonation plane"}


def ids_utilises(texte: str, famille: str) -> set[int]:
    """Identifiants d'une famille (« GRNOD », « BCS »…) dans le fichier
    principal, jusqu'à /END. Toutes les variantes de la famille comptent
    (/GRNOD/NODE et /GRNOD/PART partagent les mêmes numéros)."""
    pris: set[int] = set()
    for ligne in texte.split("\n"):
        if not ligne.startswith("/"):
            continue
        segments = _segments(ligne)
        if not segments:
            continue
        mot = segments[0].strip().upper()
        if mot == "END":
            break
        if mot == famille:
            identifiant = _identifiant(segments)
            if identifiant is not None:
                pris.add(identifiant)
    return pris


def _suivant(texte: str, famille: str) -> int:
    pris = ids_utilises(texte, famille)
    return max(pris) + 1 if pris else 1


def unites_du_begin(texte: str) -> tuple[str, str, str] | None:
    """(masse, longueur, temps) d'entrée lus dans /BEGIN, pour l'AFFICHAGE
    seulement (ED16). None si /BEGIN est absent ou ne se lit pas ainsi."""
    lignes = texte.split("\n")
    for rang, ligne in enumerate(lignes):
        if _segments(ligne)[:1] == ["BEGIN"] and ligne.startswith("/"):
            utiles = _lignes_utiles(lignes, rang)
            if len(utiles) < 3:
                return None
            brut = lignes[utiles[2]]
            unites = tuple(brut[i:i + LARGEUR_REEL].strip() for i in (0, 20, 40))
            return unites if all(unites) else None
    return None


def _titre_valide(titre: str, genre: str) -> str:
    titre = (titre or "").strip() or TITRES_PAR_DEFAUT[genre]
    if "\n" in titre or len(titre) > 100:
        raise ErreurEdition("Le titre tient sur une ligne de 100 caractères au plus.")
    try:
        titre.encode("latin-1")
    except UnicodeEncodeError as erreur:
        raise ErreurEdition("Le titre contient un caractère hors latin-1 : "
                            f"« {titre[erreur.start]} ».") from erreur
    return titre


def _reel(texte: str, nom: str) -> str:
    """Texte d'un réel, contrôlé mais gardé tel quel (ED16) ; vide = vide."""
    texte = (texte or "").strip().replace(",", ".")
    if not texte:
        return ""
    try:
        float(texte)
    except ValueError as erreur:
        raise ErreurEdition(f"{nom} : « {texte} » n'est pas un nombre.") from erreur
    if len(texte) > LARGEUR_REEL:
        raise ErreurEdition(f"{nom} : « {texte} » ne tient pas dans {LARGEUR_REEL} colonnes.")
    return texte


def _bloc_grnod_part(identifiant: int, titre: str, pieces: list[int]) -> list[str]:
    lignes = [f"/GRNOD/PART/{identifiant}", titre, "#  part_IDs"]
    for debut in range(0, len(pieces), 10):
        lignes.append("".join(f"{n:>{LARGEUR}}" for n in pieces[debut:debut + 10]))
    return lignes


def composer_condition(modele: ModeleEditable, attente: list, genre: str, titre: str = "",
                       pieces: list[int] | tuple[int, ...] = (), groupe: int | None = None,
                       ddl: tuple[bool, ...] = (), vitesse: tuple[str, str, str] = ("", "", ""),
                       noeuds=(), skew: int = 0, rotation: bool = False) -> AjoutCondition:
    """Compose un blocage (/BCS) ou une vitesse initiale (/INIVEL/TRA ou ROT) (ED14–ED16).

    Cible : `pieces` (un /GRNOD/PART est créé) OU `groupe` (/GRNOD existant
    du fichier principal) OU (0.6, ED19) `noeuds`, numéros de nœuds d'une
    sélection (un /GRNOD/NODE est créé). `ddl` : six booléens Tx Ty Tz Wx Wy Wz (BCS).
    `vitesse` : Vx, Vy, Vz en texte, dans les unités du deck (INIVEL).

    Raises:
        ErreurEdition : cible absente ou ambiguë, rien à imposer, valeur illisible.
    """
    if type(skew) is not int or not 0 <= skew <= 9999999999:
        raise ErreurEdition("Identifiant de repère incorrect.")
    if genre not in (BCS, INIVEL) or (rotation and genre != INIVEL):
        raise ErreurEdition(f"Condition inconnue : {genre}.")
    titre = _titre_valide(titre, genre)
    texte = modele.texte_modifie(attente)
    pieces = sorted(set(pieces))
    noeuds = _noeuds_valides(noeuds) if len(noeuds) else []
    if sum((bool(pieces), groupe is not None, bool(noeuds))) != 1:
        raise ErreurEdition("Choisissez des pièces OU un groupe de nœuds existant "
                            "OU des nœuds sélectionnés.")
    lignes: list[str] = []
    ids: dict[str, tuple[int, ...]] = {}
    if noeuds:
        id_groupe = _suivant(texte, GRNOD)
        lignes += _bloc_grnod_node(id_groupe, titre, noeuds)
        ids[GRNOD] = (id_groupe,)
        cible = f"{len(noeuds)} nœud(s) sélectionné(s)"
    elif pieces:
        absentes = [n for n in pieces if n not in modele.pieces]
        if absentes:
            raise ErreurEdition("Pièce(s) absente(s) du fichier principal : "
                                + ", ".join(str(n) for n in absentes) + ".")
        id_groupe = _suivant(texte, "GRNOD")
        lignes += _bloc_grnod_part(id_groupe, titre, pieces)
        ids["GRNOD"] = (id_groupe,)
        cible = (("pièce " if len(pieces) == 1 else "pièces ")
                 + ", ".join(str(n) for n in pieces))
    else:
        if groupe not in ids_utilises(texte, "GRNOD"):
            raise ErreurEdition(f"Aucun /GRNOD n°{groupe} dans le fichier principal.")
        id_groupe = groupe
        cible = f"groupe {groupe}"
    identifiant = _suivant(texte, genre)
    ids[genre] = (identifiant,)
    if genre == BCS:
        ddl = tuple(bool(d) for d in ddl)
        if len(ddl) != 6 or not any(ddl):
            raise ErreurEdition("Blocage : cochez au moins un degré de liberté.")
        tra = "".join("1" if d else "0" for d in ddl[:3])
        rot = "".join("1" if d else "0" for d in ddl[3:])
        lignes += [f"/BCS/{identifiant}", titre, "#  Tra rot   skew_ID  grnod_ID",
                   f"   {tra} {rot}{skew:>{LARGEUR}}{id_groupe:>{LARGEUR}}"]
    else:
        valeurs = [_reel(v, axe) for v, axe in zip(vitesse, ("Vx", "Vy", "Vz"))]
        if len(valeurs) != 3 or all(not v or float(v) == 0 for v in valeurs):
            raise ErreurEdition("Vitesse initiale : au moins une composante non nulle.")
        type_vitesse = "ROT" if rotation else "TRA"
        lignes += [f"/INIVEL/{type_vitesse}/{identifiant}", titre,
                   "#                 Vx                  Vy                  Vz  Grnod_id   Skew_id",
                   "".join(f"{v:>{LARGEUR_REEL}}" for v in valeurs)
                   + f"{id_groupe:>{LARGEUR}}{skew:>{LARGEUR}}",
                   "#   Tstart   sens_ID", f"{'0.0':>{LARGEUR}}{0:>{LARGEUR}}"]
    return AjoutCondition(genre=genre, titre=titre, texte="\n".join(lignes),
                          ids=tuple(ids.items()), cible=cible)


# =============================================================================
# Groupes et surfaces d'une sélection (ED17–ED19, 0.6)
# =============================================================================

def _noeuds_valides(noeuds) -> list[int]:
    """Numéros de nœuds triés, sans doublon, contrôlés (ED18)."""
    propres: set[int] = set()
    for noeud in noeuds:
        try:
            numero = int(noeud)
        except (TypeError, ValueError) as erreur:
            raise ErreurEdition(f"Numéro de nœud illisible : {noeud!r}.") from erreur
        if numero <= 0 or len(str(numero)) > LARGEUR:
            raise ErreurEdition(f"Numéro de nœud hors format (entier > 0 sur 10 colonnes) : {numero}.")
        propres.add(numero)
    if not propres:
        raise ErreurEdition("La sélection ne contient aucun nœud.")
    return sorted(propres)


def _bloc_grnod_node(identifiant: int, titre: str, noeuds: list[int]) -> list[str]:
    lignes = [f"/GRNOD/NODE/{identifiant}", titre, "#  node_IDs"]
    for debut in range(0, len(noeuds), 10):
        lignes.append("".join(f"{n:>{LARGEUR}}" for n in noeuds[debut:debut + 10]))
    return lignes


def composer_groupe_noeuds(modele: ModeleEditable, attente: list, noeuds,
                           titre: str = "") -> AjoutEnsemble:
    """Compose un /GRNOD/NODE avec les nœuds d'une sélection (ED17, ED18).

    Raises:
        ErreurEdition : sélection vide, numéro hors format, titre invalide.
    """
    titre = _titre_valide(titre, GRNOD)
    propres = _noeuds_valides(noeuds)
    identifiant = _suivant(modele.texte_modifie(attente), GRNOD)
    return AjoutEnsemble(genre=GRNOD, titre=titre,
                         texte="\n".join(_bloc_grnod_node(identifiant, titre, propres)),
                         ids=((GRNOD, (identifiant,)),), nombre=len(propres))


def composer_surface(modele: ModeleEditable, attente: list, faces,
                     titre: str = "") -> AjoutEnsemble:
    """Compose un /SURF/SEG avec les faces d'une sélection (ED17, ED18).

    `faces` : suites de 3 ou 4 numéros de nœuds, dans l'ordre qui donne la
    normale voulue (l'ordre est gardé). Une face en double (mêmes nœuds,
    quel que soit l'ordre) n'est écrite qu'une fois.

    Raises:
        ErreurEdition : aucune face, face à nœuds répétés ou hors 3–4 nœuds.
    """
    titre = _titre_valide(titre, SURF)
    vues: set[frozenset[int]] = set()
    lignes_faces: list[str] = []
    for face in faces:
        numeros = _noeuds_valides(face)          # contrôle de forme (tri sans effet sur l'ordre écrit)
        ordre = [int(n) for n in face]
        if len(ordre) not in (3, 4) or len(numeros) != len(ordre):
            raise ErreurEdition("Une face a 3 ou 4 nœuds distincts : "
                                + " ".join(str(n) for n in ordre) + ".")
        cle = frozenset(ordre)
        if cle in vues:
            continue
        vues.add(cle)
        lignes_faces.append(" " * LARGEUR + "".join(f"{n:>{LARGEUR}}" for n in ordre))
    if not lignes_faces:
        raise ErreurEdition("La sélection ne contient aucune face.")
    identifiant = _suivant(modele.texte_modifie(attente), SURF)
    lignes = [f"/SURF/SEG/{identifiant}", titre,
              "#  seg_ID  node_ID1  node_ID2  node_ID3  node_ID4"] + lignes_faces
    return AjoutEnsemble(genre=SURF, titre=titre, texte="\n".join(lignes),
                         ids=((SURF, (identifiant,)),), nombre=len(lignes_faces))


# =============================================================================
# Détonations /DFS (lot 1 explosifs)
#
# Formats vérifiés sur le Starter ET l'Engine OpenCourant 2026 (01/01/2027) :
#   /DFS/DETPOINT/<id>        XP YP ZP TDET mat            (4 réels 20 + entier 10)
#   /DFS/DETPOINT/NODE/<id>   [60 blancs] TDET(20) mat(10) node(10)
#   /DFS/DETPOINT/SET/<id>    [60 blancs] TDET(20) mat(10) grnod(10)
#   /DFS/DETPLAN/<id>         XP YP ZP TDET mat, puis NX NY NZ
# Le mot-clé 2026 des groupes est SET (l'ancien GRNOD est refusé). Aucune carte
# titre dans ces blocs : le titre de l'AjoutCondition sert à la liste d'attente
# et, le cas échéant, au /GRNOD/NODE créé pour une sélection de nœuds.
# =============================================================================

def _entier_positif(valeur, nom: str) -> int:
    """Entier > 0 sur 10 colonnes (forme seulement, comme ED18 pour les nœuds)."""
    try:
        n = int(valeur)
    except (TypeError, ValueError) as erreur:
        raise ErreurEdition(f"{nom} : « {valeur} » doit être un numéro entier.") from erreur
    if n <= 0 or len(str(abs(n))) > 10:
        raise ErreurEdition(f"{nom} : « {n} » hors format (entier > 0 sur 10 colonnes).")
    return n


def _champ_reel(valeur, nom: str, *, obligatoire: bool = False) -> str:
    """Réel gardé texte (ED16/S2) ; lève si obligatoire et vide."""
    if valeur is None or str(valeur).strip() == "":
        if obligatoire:
            raise ErreurEdition(f"{nom} est obligatoire.")
        return ""
    return _reel(str(valeur), nom)


def composer_detonation(modele: "ModeleEditable", attente: list, genre: str, *,
                        materiau, temps="0",
                        x=None, y=None, z=None,
                        nx=None, ny=None, nz=None,
                        noeud=None, groupe=None, noeuds=(),
                        titre: str = "") -> AjoutCondition:
    """Compose une détonation `/DFS/DETPOINT` ou `/DFS/DETPLAN` (lot 1).

    Formes DETPOINT, cibles EXCLUSIVES (comme ED14/ED19) :
      - point libre : `x`, `y`, `z` ;
      - nœud unique : `noeud` (ID d'un nœud du maillage) ;
      - groupe existant : `groupe` (ID d'un /GRNOD du fichier principal) ;
      - sélection de nœuds : `noeuds` (liste d'IDs) : un seul nœud utilise
        `/DFS/DETPOINT/NODE`, plusieurs créent un `/GRNOD/NODE` + `/SET`.

    DETPLAN : `x,y,z` (point du plan) et `nx,ny,nz` (normale non nulle).

    `materiau` est l'ID du matériau explosif (LAW5/LAW97, ou LAW51 dans les
    maquettes validées). Les matériaux et nœuds pouvant vivre dans un fichier
    inclus (ED2, ED18), leur existence n'est pas vérifiée ici, sauf celle du
    /GRNOD existant, comme pour les conditions (ED14).
    """
    if genre not in GENRES_DETONATION:
        raise ErreurEdition(f"Type de détonation inconnu : {genre!r} "
                            f"(attendu {DETPOINT!r} ou {DETPLAN!r}).")
    texte = modele.texte_modifie(attente)
    titre = _titre_valide(titre, genre)
    mat = _entier_positif(materiau, "Matériau explosif")
    tdet = _reel(str(temps if temps is not None else "0"), "Temps de détonation") or "0"
    id_dfs = _suivant(texte, DFS)
    ids: list[tuple[str, tuple[int, ...]]] = [(DFS, (id_dfs,))]

    def carte_point_libre(px, py, pz):
        return [
            f"/DFS/DETPOINT/{id_dfs}",
            "#               XDET                YDET                ZDET                TDET mat_IDDET",
            f"{px:>20}{py:>20}{pz:>20}{tdet:>20}{mat:>10}",
        ]

    def carte_sur_noeud(id_noeud: int):
        # Carte courte du format 140/2024 : 60 colonnes blanches puis TDET(20),
        # mat(10), node(10). Le header /NODE est celui du format 2026.
        return [
            f"/DFS/DETPOINT/NODE/{id_dfs}",
            "#                                                           TDET                mat_ID    node_ID1",
            f"{'':>60}{tdet:>20}{mat:>10}{id_noeud:>10}",
        ]

    def carte_sur_groupe(id_grnod: int):
        return [
            f"/DFS/DETPOINT/SET/{id_dfs}",
            "#                                                           TDET                mat_ID   grnod_ID1",
            f"{'':>60}{tdet:>20}{mat:>10}{id_grnod:>10}",
        ]

    if genre == DETPLAN:
        px = _champ_reel(x, "XP", obligatoire=True)
        py = _champ_reel(y, "YP", obligatoire=True)
        pz = _champ_reel(z, "ZP", obligatoire=True)
        vx = _champ_reel(nx, "NX", obligatoire=True)
        vy = _champ_reel(ny, "NY", obligatoire=True)
        vz = _champ_reel(nz, "NZ", obligatoire=True)
        if float(vx) == 0.0 and float(vy) == 0.0 and float(vz) == 0.0:
            raise ErreurEdition("Plan de détonation : la normale (NX, NY, NZ) ne peut pas être nulle.")
        lignes = [
            f"/DFS/DETPLAN/{id_dfs}",
            "#                 XP                  YP                  ZP                TDET mat_IDDET",
            f"{px:>20}{py:>20}{pz:>20}{tdet:>20}{mat:>10}",
            "#                 NX                  NY                  NZ",
            f"{vx:>20}{vy:>20}{vz:>20}",
        ]
        cible = f"plan point ({px}, {py}, {pz}), normale ({vx}, {vy}, {vz})"
        return AjoutCondition(genre=genre, titre=titre, texte="\n".join(lignes),
                               ids=tuple(ids), cible=cible)

    # --- DETPOINT : une seule cible parmi coordonnées / nœud / groupe / sélection
    def fourni(v) -> bool:
        return v is not None and str(v).strip() != ""

    a_coords = any(fourni(v) for v in (x, y, z))
    a_noeud = fourni(noeud)
    a_groupe = fourni(groupe)
    liste_noeuds = _noeuds_valides(noeuds) if noeuds else []
    a_selection = bool(liste_noeuds)
    formes = sum((a_coords, a_noeud, a_groupe, a_selection))
    if formes == 0:
        raise ErreurEdition(
            "Détonation ponctuelle : fournir des coordonnées (x, y, z), un nœud "
            "(`noeud`), un groupe existant (`groupe`) ou une sélection (`noeuds`).")
    if formes > 1:
        raise ErreurEdition(
            "Détonation ponctuelle : choisir UNE seule cible parmi coordonnées, "
            "nœud, groupe existant et sélection de nœuds.")

    if a_coords:
        px = _champ_reel(x, "XDET", obligatoire=True)
        py = _champ_reel(y, "YDET", obligatoire=True)
        pz = _champ_reel(z, "ZDET", obligatoire=True)
        lignes = carte_point_libre(px, py, pz)
        cible = f"point ({px}, {py}, {pz})"
    elif a_noeud:
        id_noeud = _entier_positif(noeud, "Nœud de détonation")
        lignes = carte_sur_noeud(id_noeud)
        cible = f"nœud {id_noeud}"
    elif a_groupe:
        id_grnod = _entier_positif(groupe, "Groupe de nœuds")
        if id_grnod not in ids_utilises(texte, GRNOD):
            raise ErreurEdition(f"Aucun /GRNOD n°{id_grnod} dans le fichier principal.")
        lignes = carte_sur_groupe(id_grnod)
        cible = f"groupe de nœuds {id_grnod}"
    else:
        # Sélection de nœuds : un seul -> /NODE ; plusieurs -> /GRNOD/NODE + /SET.
        if len(liste_noeuds) == 1:
            lignes = carte_sur_noeud(liste_noeuds[0])
            cible = f"nœud {liste_noeuds[0]} (sélection)"
        else:
            id_grnod = _suivant(texte, GRNOD)
            ids.append((GRNOD, (id_grnod,)))
            bloc_grnod = _bloc_grnod_node(
                id_grnod, f"{titre} - noeuds", liste_noeuds)
            lignes = bloc_grnod + carte_sur_groupe(id_grnod)
            cible = f"{len(liste_noeuds)} nœuds (groupe {id_grnod})"

    return AjoutCondition(genre=genre, titre=titre, texte="\n".join(lignes),
                           ids=tuple(ids), cible=cible)


# =============================================================================
# Liaisons rigides (ED20, 0.7)
# =============================================================================

def _trarot(ddl, nom: str) -> str:
    """« TTT RRR » sur 10 colonnes (ED20), six booléens."""
    ddl = tuple(bool(d) for d in ddl)
    if len(ddl) != 6:
        raise ErreurEdition(f"{nom} : six degrés de liberté attendus.")
    return "   " + "".join("1" if d else "0" for d in ddl[:3]) + " " + "".join("1" if d else "0" for d in ddl[3:])


def composer_liaison(modele: ModeleEditable, attente: list, genre: str, titre: str, noeud: int,
                     groupe: int, ddl=(True,) * 6, ddl_independants=(True, True, True, False, False, False),
                     icog: int = 3, iflag: int = 0, poids: str = "1.0") -> AjoutLiaison:
    """Compose un /RBODY, /RBE2 ou /RBE3 entre le nœud `noeud` et le
    /GRNOD `groupe` du fichier principal (ED20).

    `ddl` : Trarot_ref de /RBE2 et /RBE3 (ignoré pour /RBODY) ;
    `ddl_independants` : Trarot_M de /RBE3 (translations seules par défaut,
    conseil de la documentation) ; `icog` : ICOG de /RBODY ; `iflag` :
    formulation de /RBE2 (0 = corps rigide).

    Raises:
        ErreurEdition : genre inconnu, nœud illisible, groupe absent, rien de lié.
    """
    if genre not in GENRES_LIAISON:
        raise ErreurEdition(f"Liaison inconnue : {genre}.")
    titre = _titre_valide(titre, genre)
    texte = modele.texte_modifie(attente)
    try:
        noeud = int(noeud)
    except (TypeError, ValueError) as erreur:
        raise ErreurEdition(f"Nœud illisible : {noeud}.") from erreur
    if noeud <= 0 or len(str(noeud)) > LARGEUR:
        raise ErreurEdition(f"Nœud hors limites : {noeud}.")
    if groupe not in ids_utilises(texte, GRNOD):
        raise ErreurEdition(f"Aucun /GRNOD n°{groupe} dans le fichier principal.")
    identifiant = _suivant(texte, genre)
    if genre == RBODY:
        lignes = [f"/RBODY/{identifiant}", titre,
                  "#     RBID     ISENS     NSKEW    ISPHER                MASS   Gnod_id     IKREM      ICOG   Surf_id",
                  f"{noeud:>{LARGEUR}}{0:>{LARGEUR}}{0:>{LARGEUR}}{0:>{LARGEUR}}{0:>{LARGEUR_REEL}}"
                  f"{groupe:>{LARGEUR}}{0:>{LARGEUR}}{int(icog):>{LARGEUR}}{0:>{LARGEUR}}",
                  "#                Jxx                 Jyy                 Jzz",
                  f"{0:>{LARGEUR_REEL}}{0:>{LARGEUR_REEL}}{0:>{LARGEUR_REEL}}",
                  "#                Jxy                 Jyz                 Jxz",
                  f"{0:>{LARGEUR_REEL}}{0:>{LARGEUR_REEL}}{0:>{LARGEUR_REEL}}",
                  "#  Ioptoff   Iexpams", f"{0:>{LARGEUR}}{0:>{LARGEUR}}"]
    elif genre == RBE2:
        if not any(ddl):
            raise ErreurEdition("RBE2 : cochez au moins un degré de liberté.")
        lignes = [f"/RBE2/{identifiant}", titre,
                  "#  node_ID Trarotref   Skew_ID   grnd_ID     Iflag",
                  f"{noeud:>{LARGEUR}}{_trarot(ddl, 'RBE2')}{0:>{LARGEUR}}{groupe:>{LARGEUR}}{int(iflag):>{LARGEUR}}"]
    else:
        if not any(ddl) or not any(ddl_independants):
            raise ErreurEdition("RBE3 : cochez au moins un degré de liberté de chaque côté.")
        valeur = _reel(poids, "Poids") or "1.0"
        lignes = [f"/RBE3/{identifiant}", titre,
                  "# Node_IDr Trarotref     N_set   I_modif     Iform",
                  f"{noeud:>{LARGEUR}}{_trarot(ddl, 'RBE3')}{1:>{LARGEUR}}{0:>{LARGEUR}}{0:>{LARGEUR}}",
                  "#                WT_i Trarot_Mi skew_ID_i grnd_ID_i",
                  f"{valeur:>{LARGEUR_REEL}}{_trarot(ddl_independants, 'RBE3')}{0:>{LARGEUR}}{groupe:>{LARGEUR}}"]
    return AjoutLiaison(genre=genre, titre=titre, texte="\n".join(lignes), ids=((genre, (identifiant,)),),
                        cible=f"nœud {noeud} ↔ groupe {groupe}")


def composer_ressort(modele: ModeleEditable, attente: list, titre: str, noeuds: tuple[int, int],
                     propriete: str, lignes_propriete: list[str]) -> AjoutLiaison:
    """Compose une /PART, sa /PROP/`propriete` et un /SPRING entre deux nœuds (ED22).

    Raises:
        ErreurEdition : titre trop long, nœuds illisibles ou identiques.
    """
    titre = _titre_valide(titre, SPRING)
    a, b = (int(n) for n in noeuds)
    if a == b or min(a, b) <= 0 or len(str(max(a, b))) > LARGEUR:
        raise ErreurEdition(f"Nœuds de l'élément invalides : {a}, {b}.")
    texte = modele.texte_modifie(attente)
    prop = _suivant(texte, "PROP")
    part = max(_suivant(texte, "PART"), _suivant(texte, SPRING))
    lignes = [f"/PROP/{propriete}/{prop}", titre, *lignes_propriete,
              f"/PART/{part}", titre, f"{prop:>{LARGEUR}}{0:>{LARGEUR}}{0:>{LARGEUR}}",
              f"/SPRING/{part}", "#  sprg_ID  node_ID1  node_ID2",
              f"{part:>{LARGEUR}}{a:>{LARGEUR}}{b:>{LARGEUR}}"]
    return AjoutLiaison(genre=SPRING, titre=titre, texte="\n".join(lignes),
                        ids=(("PROP", (prop,)), ("PART", (part,)), (SPRING, (part,))),
                        cible=f"nœuds {a} et {b}")
