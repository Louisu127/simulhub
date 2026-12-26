"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

0.11 (2026-12-26, M16.1) Capacités déclaratives des lois, sans effet sur les cartes.

0.8 (2026-12-21) Profil facultatif loi, rupture et viscosité par matériau.
Les préférences ne modifient jamais rétroactivement une affectation existante.

RÔLE DE CE MODULE
-----------------
Bibliothèque de matériaux de RadEdit. Quatre responsabilités :

  1. lire le SCHÉMA (`rad_materiaux_lois.toml`) : quels paramètres existent,
     dans quelle unité on les saisit, et comment chaque loi matériau, chaque
     critère de rupture ou chaque viscosité additionnelle les range dans les
     champs d'une carte RADIOSS ;
  2. lire et écrire la BIBLIOTHÈQUE (`rad_materiaux.json`) : les valeurs de
     chaque matériau, chacune avec son unité ;
  3. COMPOSER le texte à insérer : /MAT, éventuellement /VISC et /FAIL, et les
     /FUNCT des courbes, avec des valeurs converties dans les unités du deck ;
  4. (0.6) ÉCHANGER des matériaux avec un autre fichier : exporter une
     sélection, lire un fichier à importer, fusionner ses matériaux dans la
     liste de l'éditeur sans rien écraser par défaut (M1, M11). Le format
     d'échange est EXACTEMENT celui de `rad_materiaux.json`, décrit avec un
     exemple complet dans `rad_materiaux_format.md`.

Il ne connaît ni Qt ni le tampon d'édition. Il rend une chaîne ; l'interface
décide où la poser.

POURQUOI DEUX FICHIERS
----------------------
Même partage que rad_config.ini / rad_favoris.json, et pour la même raison :

  rad_materiaux_lois.toml   RÈGLES, écrites à la main, commentées. Jamais
                            réécrit par RadEdit : ses commentaires sont sa
                            documentation.
  rad_materiaux.json        DONNÉES, écrites par l'éditeur de bibliothèque.
                            Aucun commentaire à préserver.

COMMENT UNE VALEUR DEVIENT UN CHAMP DE CARTE
--------------------------------------------
    bibliothèque        « module_young = 210 GPa »
    schéma              la loi johnson_cook range module_young dans MAT_E
    catalogue (.cfg)    MAT_E est un réel de 20 colonnes, en colonne 0 de la
                        ligne qui contient aussi MAT_NU et MAT_Iflag
    /BEGIN du deck      unités d'entrée Mg mm s  -> 1 unité de pression = 1 MPa
    résultat            « 210000. » aligné à droite dans les colonnes 1 à 20

Les largeurs ne sont jamais écrites dans le schéma : elles viennent des `.cfg`
de la version de RADIOSS déclarée. Un changement de mise en page entre deux
versions est donc suivi automatiquement ; un champ qui disparaît provoque un
refus explicite (M4), jamais un décalage.

COURBES, FAISCEAUX, SÉRIES ET LISTES
------------------------------------
Une COURBE est une fonction tabulée isolée (mise à l'échelle de BIQUAD). Un
FAISCEAU est une famille de courbes repérées chacune par un INDICE — pour
LAW36, LAW70 et LAW88, la vitesse de déformation. Chaque courbe devient une
/FUNCT, avec des identifiants consécutifs libres ; abscisses, ordonnées et
indices sont convertis dans les unités du deck.

Une SÉRIE (0.5) est un tableau de longueur variable, une ligne par terme et
une colonne par grandeur : les couples (mu_i, alpha_i, nu_i) de LAW62, les
termes de Prony (G_i, tau_i, K_i, tau_ki) de /VISC/PRONY. Elle ne produit
aucune /FUNCT : ses valeurs sont écrites dans la carte elle-même.

Trois façons d'écrire un faisceau ou une série dans une carte, selon le .cfg :
  - les LISTES ([[modeles.x.listes]]) remplissent une liste de cellules
    (CELL_LIST, C10 de rad_cartes) — une valeur par courbe ou par terme, cinq
    par ligne. C'est la forme de LAW36 (faisceau) et de LAW62 (séries) ;
  - les LIGNES RÉPÉTÉES (clé `repetee` d'une ligne) écrivent une LIGNE ENTIÈRE
    par courbe ou par terme. C'est la forme de LAW70, LAW88 (faisceaux) et de
    /VISC/PRONY, /VISC/LPRONY (séries) — CARD_LIST du .cfg ;
  - les COMPTEURS (NFUNC de LAW36, N et M de LAW62) sont calculés par la
    source « @nombre:nom », jamais saisis.

SOURCES D'UNE VALEUR DE CHAMP (schéma, [[modeles.x.lignes]].valeurs)
-------------------------------------------------------------------
    "nom_parametre"         valeur de la bibliothèque, convertie
    "2*nom_parametre"       la même, multipliée par une constante (0.2) :
                            Mooney-Rivlin écrit en Ogden, mu1 = 2*C10
    "=0"                    constante écrite telle quelle
    "@nom"                  nom du matériau
    "@courbe:nom"           identifiant de la /FUNCT d'une courbe
    "@nombre:nom"           nombre de courbes d'un faisceau ou de termes
                            d'une série
    "@courbe" et "@indice"  dans une ligne répétée sur un FAISCEAU (0.4) :
                            identifiant et indice de LA courbe de cette ligne
    "@colonne:c"            dans une ligne répétée sur une SÉRIE (0.5) :
                            valeur de la colonne c du terme de cette ligne
    "@inverse:c"            idem, mais écrit 1/valeur (0.5) : /VISC/PRONY
                            attend beta_i = 1/tau_i, et l'utilisateur saisit
                            tau_i, plus parlant et commun à LAW62 et LPRONY

PLACE DANS L'ARCHITECTURE
-------------------------
Depuis le chantier R (2026-12-18), ce module vit dans le paquet commun
`radcoeur/`, à la racine de SimulHub. Il est importé par RadEdit
(outils/RadEdit, statut Legacy) et par SimulHub. Les imports entre modules du
paquet sont relatifs (`from .rad_cartes import ...`). Règles du paquet :
radcoeur/__init__.py (RC1–RC4).

    rad_cartes.py       description du langage, lue dans les .cfg
    rad_unites.py       codes d'unités, lecture de /BEGIN, conversion
    rad_insertion.py    mise en colonnes d'une ligne, composition d'une carte
    rad_materiaux.py <-- CE MODULE : schéma, bibliothèque, composition du bloc
    rad_gui.py          interface : boîte d'insertion, éditeur de bibliothèque

INVARIANTS
----------
  M1  (réécrit en 0.6) Ce module écrit `rad_materiaux.json` et, sur commande
      explicite de l'utilisateur, un FICHIER D'EXPORT dont l'utilisateur a
      choisi le chemin. Toute écriture est atomique (temporaire puis
      os.replace dans le même dossier). Un export refuse d'écrire sur
      `rad_materiaux.json` lui-même : un export mal dirigé remplacerait la
      bibliothèque par un extrait. Le module ne réécrit jamais le schéma,
      n'ouvre aucun `.rad`, n'importe pas Qt. Même règle que K1 de rad_contacts.
  M2  AUCUNE INSERTION SANS UNITÉS DE DECK CONNUES. La composition exige un
      SystemeUnites ; c'est l'appelant qui l'obtient de /BEGIN ou de
      l'utilisateur (U3 de rad_unites).
  M3  TOUTE VALEUR ENREGISTRÉE PORTE SON UNITÉ. Si l'unité d'un paramètre
      change dans le schéma, les valeurs déjà saisies sont reconverties au
      chargement ; une unité inconnue ou de dimension différente est signalée,
      jamais réinterprétée. (0.6) Les cellules des séries suivent la même
      règle au chargement et à l'import ; avant, elles n'étaient contrôlées
      qu'à la composition.
  M4  REMPLISSAGE PAR NOM DE CHAMP DU .cfg. Un champ à remplir qui n'existe pas
      dans la version de RADIOSS ciblée fait échouer la composition en le
      nommant. Jamais de valeur posée à une position supposée.
  M5  UN SCHÉMA INCOHÉRENT EST REFUSÉ AU CHARGEMENT, avec un message qui dit
      quoi et où. Une référence cassée découverte au moment d'insérer serait
      découverte trop tard.
  M6  UNE BIBLIOTHÈQUE ILLISIBLE NE BLOQUE PAS RADEDIT et n'est jamais
      effacée : on repart d'une liste vide en le signalant (même règle que V4
      des favoris). Les valeurs de paramètres inconnus du schéma sont
      conservées telles quelles à l'enregistrement.
  M7  UNE COURBE N'EST JAMAIS RÉORDONNÉE NI COMPLÉTÉE À LA COMPOSITION.
      Abscisses non strictement croissantes, indices d'un faisceau non
      strictement croissants, moins de deux points, trop de courbes : refus
      nommé. Le starter refuserait aussi, mais sans dire quelle insertion
      en est la cause. (Le tri par indice est fait par l'éditeur, à la saisie,
      là où l'utilisateur le voit.)
  M8  LE TYPE D'UN MATÉRIAU (0.3) FILTRE, IL N'EFFACE PAS. Changer le type
      d'un matériau masque les valeurs des autres types dans l'éditeur, mais
      les conserve dans le fichier : une valeur saisie ne disparaît jamais
      d'elle-même. Un matériau sans type (bibliothèque antérieure à la 0.3)
      voit tout. Une LOI peut appartenir à PLUSIEURS types (0.5 : LAW62 sert
      aux mousses et aux élastomères) ; un groupe aussi.
  M9  UNE SÉRIE (0.5) N'EST JAMAIS RÉORDONNÉE NI COMPLÉTÉE. Ses termes sont
      écrits dans l'ordre saisi. Une colonne obligatoire vide, un terme de
      trop (au-delà de `nombre_max`, limite du starter) ou un inverse de zéro
      sont des refus nommés. Une colonne FACULTATIVE vide laisse son champ
      blanc (S3 de rad_insertion), donc à la valeur par défaut du starter.
  M10 UNE VISCOSITÉ ADDITIONNELLE (/VISC, 0.5) porte l'identifiant du /MAT
      qu'elle complète et n'est proposée qu'aux lois de sa liste
      `lois_compatibles`. LAW42 et LAW62 n'y figurent pas : elles ont leurs
      propres termes de Prony, et une /VISC en plus doublerait la viscosité.
  M11 (0.6) L'IMPORT N'ÉCRASE RIEN PAR DÉFAUT, N'ÉCRIT RIEN ET NE MODIFIE PAS
      SA SOURCE. Le fichier importé est seulement LU ; ses matériaux vont dans
      une COPIE de la liste, que l'éditeur n'écrit qu'à « Enregistrer ». Un
      matériau dont le nom est déjà pris est RENOMMÉ (« nom (importé) ») sauf
      si l'utilisateur a choisi explicitement, ligne par ligne, de remplacer
      l'existant ; deux matériaux de même nom dans le fichier importé sont
      distingués de la même façon. Les unités suivent M3 (valeur retirée et
      signalée, jamais réinterprétée), les éléments inconnus du schéma suivent
      M6 (conservés). Même règle que K10 de rad_contacts.
  M12 (0.7, chantier R) LE SCHÉMA SUIT LE MODULE, LA BIBLIOTHÈQUE RESTE CHEZ
      RADEDIT. `rad_materiaux_lois.toml` (règles livrées, versionnées) est à
      côté de ce module, dans radcoeur/. `rad_materiaux.json` (données de
      l'utilisateur, hors dépôt, protégé par la mise à jour) reste dans
      outils/RadEdit/ (radcoeur.DOSSIER_DONNEES) : SimulHub et RadEdit lisent
      la même bibliothèque, et rien n'est à déplacer sur un poste installé.
  M13 (0.10, M5) CE QUE LE STARTER REFUSE EST REFUSÉ ICI, avant d'écrire, avec
      le nom du paramètre. Les conditions sont DÉCLARÉES dans le schéma
      ([[modeles.x.controles]]) et relevées dans les lecteurs du Starter : elles
      ne traduisent aucun avis de modélisation. Un champ vide n'est contrôlé
      que si la condition l'exige, puisque le Starter lui donne alors son
      défaut. Les valeurs sont comparées dans l'unité du schéma, donc de la
      même façon quel que soit le système du fichier.
  M14 (0.11, M16.1) LES CAPACITÉS SONT DES MÉTADONNÉES DU SCHÉMA.
      Une compatibilité non déclarée est inconnue, jamais autorisée par défaut
      dans un filtre explicite. Aucun changement de format JSON, de cartes
      composées ou de contrôle historique en l’absence de filtre.

================================================================================
"""

from __future__ import annotations

import json
import math
import os
import re
import tempfile
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import DOSSIER_DONNEES
from .rad_cartes import (
    Carte,
    Catalogue,
    Champ,
    ErreurRadEdit,
    Gabarit,
    ListeCellules,
    analyser_format,
    nommer_champs,
)
from .rad_insertion import LigneProposee, composer
from .rad_unites import SystemeUnites, convertir, formater_nombre

__version__ = "0.12"  # 2026-12-26 (M16.2) : données documentaires ; 0.11, 2026-12-26 (M16.1) : capacités déclaratives (M14) ; 0.10, 2026-12-22 (M5) : contrôles déclarés par les modèles (M13) ; 0.9, 2026-12-22 : 2026-12-22 : contrôle des nombres non finis
# 0.7 (2026-12-18) : déplacé dans radcoeur/ (chantier R)

NOM_SCHEMA = "rad_materiaux_lois.toml"
NOM_BIBLIOTHEQUE = "rad_materiaux.json"

# Version minimale acceptée du schéma. Même règle que rad_config.ini : un
# fichier antérieur est refusé plutôt que complété par supposition.
VERSION_SCHEMA_MINIMALE = "0.1"

# Version du format du fichier de bibliothèque (JSON). 2 en 0.2 (faisceaux),
# 3 en 0.3 (type de matériau), 4 en 0.5 (séries). Les formats antérieurs sont
# lus tels quels : un matériau sans type garde un type VIDE, un fichier sans
# séries n'en a simplement pas. Le fichier est réécrit au format courant au
# premier enregistrement.
FORMAT_BIBLIOTHEQUE = 4
FORMAT_PROFILS = 5  # seulement si un matériau précise ses modèles

# « viscosite » ajouté en 0.5 (/VISC/PRONY, /VISC/LPRONY). Comme une rupture,
# une viscosité n'a pas de type de matériau : elle est filtrée par sa liste de
# lois compatibles (M10).
GENRES = ("loi", "rupture", "viscosite")

# Contenu d'une liste de cellules, voir [[modeles.x.listes]]. Les trois
# premiers s'appliquent à un faisceau, « valeurs » à une série (0.5).
CONTENUS_LISTE = ("identifiants", "indices", "vide", "valeurs")


class ErreurMateriaux(ErreurRadEdit):
    """Schéma incohérent, bibliothèque illisible, composition impossible."""


# =============================================================================
# Modèle de données — schéma
# =============================================================================

@dataclass(frozen=True)
class Unite:
    """Une unité de saisie de la bibliothèque (« GPa »)."""

    symbole: str
    dimension: str
    exposants: tuple[int, int, int]   # masse, longueur, temps
    facteur: float                    # valeur SI d'une unité


@dataclass(frozen=True)
class Parametre:
    """Une grandeur physique de la bibliothèque, nommée clairement."""

    nom: str
    libelle: str
    description: str
    unite: str                        # symbole, clé de Schema.unites
    type: str = "reel"                # « reel » ou « entier »
    valeurs_admises: tuple[int, ...] = ()
    minimum: float | None = None
    minimum_exclu: bool = False


@dataclass(frozen=True)
class SpecCourbe:
    """Description d'une courbe : libellé et unités de ses deux axes."""

    nom: str
    libelle: str
    description: str
    unite_x: str
    unite_y: str


@dataclass(frozen=True)
class SpecFaisceau:
    """Description d'un faisceau : courbes repérées par un indice (0.2).

    Pour LAW36, l'indice est la vitesse de déformation de chaque courbe.
    """

    nom: str
    libelle: str
    description: str
    unite_x: str
    unite_y: str
    libelle_indice: str
    unite_indice: str
    nombre_max: int = 100


@dataclass(frozen=True)
class SpecColonne:
    """Une colonne d'une série (0.5) : une grandeur, avec son unité.

    `facultative` : la colonne peut rester vide pour un terme ; le champ de
    carte correspondant est alors écrit blanc (M9).
    """

    nom: str
    libelle: str
    unite: str
    facultative: bool = False


@dataclass(frozen=True)
class SpecSerie:
    """Une série (0.5) : tableau de termes de longueur variable.

    Les colonnes obligatoires sont TOUJOURS déclarées avant les facultatives
    (vérifié à la validation) : c'est ce qui permet de coller depuis un tableur
    un bloc qui n'a que les premières colonnes.
    """

    nom: str
    libelle: str
    description: str
    colonnes: tuple[SpecColonne, ...]
    nombre_max: int = 100

    def colonne(self, nom: str) -> SpecColonne:
        """La colonne de ce nom. Appelée seulement sur un nom validé (M5)."""
        return next(c for c in self.colonnes if c.nom == nom)

    @property
    def nombre_obligatoires(self) -> int:
        """Nombre de colonnes obligatoires (les premières)."""
        return sum(1 for c in self.colonnes if not c.facultative)


@dataclass(frozen=True)
class TypeMateriau:
    """Un type de matériau : élasto-plastique, élastomère (0.3)."""

    nom: str
    libelle: str
    description: str = ""


@dataclass(frozen=True)
class Groupe:
    """Un onglet de l'éditeur de bibliothèque.

    `types` vide = groupe commun à tous les types (masse volumique, Poisson).
    """

    nom: str
    libelle: str
    parametres: tuple[str, ...]
    courbes: tuple[str, ...] = ()
    faisceaux: tuple[str, ...] = ()
    types: tuple[str, ...] = ()
    series: tuple[str, ...] = ()
    documentaire: bool = False  # visible indépendamment du profil, non exporté en RAD

    def visible_pour(self, type_materiau: str) -> bool:
        """Vrai si ce groupe s'affiche pour un matériau de ce type.

        Un matériau sans type (bibliothèque antérieure à la 0.3) voit tout
        (M8) : masquer des valeurs déjà saisies, sans que l'utilisateur ait
        choisi quoi que ce soit, les rendrait introuvables.
        """
        return not self.types or not type_materiau or type_materiau in self.types

    @property
    def elements(self) -> tuple[str, ...]:
        """Tous les éléments du groupe : paramètres, courbes, faisceaux, séries."""
        return self.parametres + self.courbes + self.faisceaux + self.series


@dataclass(frozen=True)
class SpecLigne:
    """Une ligne de carte selon le schéma (voir [[modeles.x.lignes]]).

    `reperes` est une suite de VARIANTES, essayées dans l'ordre : la première
    qui trouve un gabarit l'emporte. Une seule variante dans le cas courant.
    Plusieurs quand un champ a changé de nom interne d'une version à l'autre
    (T_r s'appelle MAT_TMAX avant radioss2025, MAT_TREF ensuite).

    `repetee` nomme un faisceau ou une série (0.5) : la ligne est alors écrite
    une fois par courbe ou par terme, éventuellement zéro fois.
    """

    reperes: tuple[tuple[str, ...], ...]
    valeurs: dict[str, str]           # champ du .cfg -> source
    facultative: bool = False
    repetee: str = ""                 # faisceau ou série écrit une ligne par élément

    @property
    def libelle(self) -> str:
        """Repères de la première variante, pour les messages."""
        return ", ".join(self.reperes[0])


@dataclass(frozen=True)
class SpecListe:
    """Une liste de cellules remplie depuis un faisceau ou une série.

    `champ` est le nom de la liste dans le .cfg (FUN_LOAD pour LAW36, Mu_arr
    pour LAW62). Pour un faisceau, `contenu` dit ce qu'on écrit pour chaque
    courbe : son identifiant de /FUNCT, son indice converti, ou rien. Pour une
    série (0.5), `contenu` vaut « valeurs » et `colonne` dit quelle colonne de
    chaque terme est écrite.
    """

    champ: str
    faisceau: str
    contenu: str
    serie: str = ""
    colonne: str = ""

    @property
    def source(self) -> str:
        """Nom du faisceau ou de la série qui remplit la liste."""
        return self.serie or self.faisceau


@dataclass(frozen=True)
class Option:
    """Groupe de champs activable à l'insertion (mise à l'échelle BIQUAD)."""

    nom: str
    libelle: str
    elements: tuple[str, ...]         # paramètres, courbes, faisceaux, séries
    obligatoires: tuple[str, ...]


@dataclass(frozen=True)
class Controle:
    """Une condition vérifiée avant d'écrire un modèle (M13).

    Une seule forme par contrôle :
      - `element` : valeur d'un paramètre, ou de chaque terme d'une colonne de
        série (« serie.colonne »), comparée à `min` et `max` ;
      - `somme` : somme de termes « parametre » ou « parametre*parametre », ou
        d'une colonne de série, comparée aux mêmes bornes. Un terme vide vaut 0 ;
      - `element` et `au_plus` ou `avant` : comparé à un second paramètre ;
      - `element` et `exige_par` : ne peut être vide ou nul si le second ne
        l'est pas.
    `exclues` nomme les bornes qui sont elles-mêmes refusées.
    """

    motif: str
    element: str = ""
    somme: tuple[str, ...] = ()
    min: float | None = None
    max: float | None = None
    exclues: tuple[str, ...] = ()
    au_plus: str = ""
    avant: str = ""
    exige_par: str = ""


FORMULATIONS = ("lagrangienne", "ale", "eulerienne", "sph")
ETATS_COMPATIBILITE = ("compatible", "incompatible", "inconnue")
ETATS_EOS = ("inconnue", "aucune", "integree", "separee")


@dataclass(frozen=True)
class CapacitesModele:
    """Description documentaire, indépendante de la composition RAD (M14).

    Une formulation absente est inconnue. EOS séparée ne signifie pas que
    le générateur sait écrire une carte supplémentaire.
    """

    formulations: tuple[tuple[str, str], ...] = ()
    equation_etat: str = "inconnue"
    source: str = ""

    def compatibilite(self, formulation: str) -> str:
        if formulation not in FORMULATIONS:
            raise ValueError(f"Formulation inconnue : {formulation}")
        return dict(self.formulations).get(formulation, "inconnue")


@dataclass(frozen=True)
class Modele:
    """Une loi matériau, un critère de rupture ou une viscosité additionnelle.

    `types` (0.5) : les types de matériau qui proposent cette loi. Une loi en
    a au moins un ; ruptures et viscosités n'en ont aucun (M10).
    """

    nom: str
    genre: str                        # « loi », « rupture » ou « viscosite »
    libelle: str
    types: tuple[str, ...]            # types de matériau (lois seulement)
    famille: str
    alias: str
    entete: str                       # contient {id}
    lignes: tuple[SpecLigne, ...]
    obligatoires: tuple[str, ...] = ()
    lois_compatibles: tuple[str, ...] = ()
    options: tuple[Option, ...] = ()
    listes: tuple[SpecListe, ...] = ()
    controles: tuple[Controle, ...] = ()              # M13
    capacites: CapacitesModele = field(default_factory=CapacitesModele)  # M14

    @property
    def type(self) -> str:
        """Premier type de la loi, vide pour une rupture ou une viscosité.

        Conservé pour les appelants antérieurs à la 0.5, qui ne connaissaient
        qu'un type par loi. Tout filtrage doit utiliser `types`.
        """
        return self.types[0] if self.types else ""

    def elements(self) -> set[str]:
        """Paramètres et tableaux utilisés, facteurs et options compris."""
        noms = set(self.obligatoires) | set(self.faisceaux_et_series())
        for ligne in self.lignes:
            noms.update(_element_de_source(source) for source in ligne.valeurs.values())
        for option in self.options:
            noms.update(option.elements)
        return noms - {""}

    def courbes(self) -> list[str]:
        """Noms des courbes isolées référencées, dans l'ordre d'écriture."""
        vues: list[str] = []
        for ligne in self.lignes:
            for source in ligne.valeurs.values():
                if source.startswith("@courbe:") and source[8:] not in vues:
                    vues.append(source[8:])
        return vues

    def faisceaux_et_series(self) -> list[str]:
        """Noms des faisceaux et séries référencés (compteurs, lignes répétées,
        listes), dans l'ordre de première citation."""
        vus: list[str] = []
        for ligne in self.lignes:
            for source in ligne.valeurs.values():
                if source.startswith("@nombre:") and source[8:] not in vus:
                    vus.append(source[8:])
        for ligne in self.lignes:
            if ligne.repetee and ligne.repetee not in vus:
                vus.append(ligne.repetee)
        for liste in self.listes:
            if liste.source not in vus:
                vus.append(liste.source)
        return vus

    def faisceaux(self, schema: "Schema | None" = None) -> list[str]:
        """Noms des faisceaux référencés, dans l'ordre.

        Sans schéma (appelants antérieurs à la 0.5), rend aussi les séries, que
        le modèle ne sait pas distinguer seul. Avec, ne rend que les faisceaux.
        """
        noms = self.faisceaux_et_series()
        if schema is None:
            return noms
        return [n for n in noms if n in schema.faisceaux]


@dataclass(frozen=True)
class SpecFonction:
    """Comment écrire une courbe en carte /FUNCT.

    `premier_id` (0.5) : plus petit identifiant proposé pour une /FUNCT de la
    bibliothèque, à la manière des bases d'identifiants des contacts. Il ne
    force rien : un identifiant déjà plus grand dans le deck fait proposer
    au-dessus.
    """

    famille: str
    alias: str
    entete: str
    titre: str
    format_point: str
    mots_cles_ids: tuple[str, ...]
    premier_id: int = 1


@dataclass
class Schema:
    """Contenu validé de rad_materiaux_lois.toml."""

    version: str
    unites: dict[str, Unite]
    parametres: dict[str, Parametre]
    courbes: dict[str, SpecCourbe]
    groupes: list[Groupe]
    fonction: SpecFonction
    modeles: dict[str, Modele]
    faisceaux: dict[str, SpecFaisceau] = field(default_factory=dict)
    types: dict[str, TypeMateriau] = field(default_factory=dict)
    series: dict[str, SpecSerie] = field(default_factory=dict)

    def modeles_du_genre(self, genre: str, type_materiau: str = "", *,
                         formulation: str = "") -> list[Modele]:
        """Les lois, critères ou viscosités, dans l'ordre, filtrés par type.

        `type_materiau` vide : aucun filtrage (matériau sans type, M8). Les
        critères de rupture et les viscosités n'ont pas de type : ils sont
        filtrés par leur liste de lois compatibles, à l'insertion.

        Le filtre facultatif de formulation ne retourne que les lois dont
        la compatibilité est déclarée. Sans filtre, les anciens appelants
        gardent exactement la liste historique.
        """
        if formulation and formulation not in FORMULATIONS:
            raise ValueError(f"Formulation inconnue : {formulation}")
        if formulation and genre != "loi":
            raise ValueError("Le filtre de formulation concerne les lois matériaux.")
        return [
            m for m in self.modeles.values()
            if m.genre == genre
            and (not type_materiau or m.genre != "loi" or type_materiau in m.types)
            and (not formulation or m.capacites.compatibilite(formulation) == "compatible")
        ]

    def groupes_du_type(self, type_materiau: str) -> list[Groupe]:
        """Onglets à afficher pour un matériau de ce type."""
        return [g for g in self.groupes if g.visible_pour(type_materiau)]

    def elements_documentaires(self) -> set[str]:
        """Éléments stockés dans la fiche, hors composition RAD."""
        return {nom for groupe in self.groupes if groupe.documentaire
                for nom in groupe.elements}

    def libelle(self, element: str) -> str:
        """Libellé d'un paramètre, d'une courbe, d'un faisceau ou d'une série."""
        for table in (self.parametres, self.courbes, self.faisceaux, self.series):
            if element in table:
                return table[element].libelle
        return element


# =============================================================================
# Modèle de données — bibliothèque
# =============================================================================

@dataclass
class Valeur:
    """Une valeur saisie, avec son unité (M3)."""

    valeur: float
    unite: str


@dataclass
class Courbe:
    """Une courbe saisie : points (x, y) et unités des deux axes."""

    points: list[tuple[float, float]]
    unite_x: str
    unite_y: str


@dataclass
class CourbeIndexee:
    """Une courbe d'un faisceau : son indice (vitesse de déformation) et ses points."""

    indice: Valeur
    points: list[tuple[float, float]]
    unite_x: str
    unite_y: str


# Un terme de série : colonne -> valeur. Une colonne absente est vide (M9).
Terme = dict[str, Valeur]


@dataclass
class Materiau:
    """Un matériau de la bibliothèque.

    `valeurs`, `courbes`, `faisceaux` et `series` sont indexés par nom de
    paramètre, de courbe, de faisceau ou de série du schéma. Une entrée absente
    signifie « non renseigné » : le champ de carte correspondant restera blanc,
    donc à sa valeur par défaut RADIOSS.
    """

    nom: str
    type: str = ""                    # clé de Schema.types ; vide = ancien fichier
    description: str = ""
    source: str = ""
    valeurs: dict[str, Valeur] = field(default_factory=dict)
    courbes: dict[str, Courbe] = field(default_factory=dict)
    faisceaux: dict[str, list[CourbeIndexee]] = field(default_factory=dict)
    series: dict[str, list[Terme]] = field(default_factory=dict)
    profil: dict[str, str] = field(default_factory=dict)


def profil_compatible(schema: Schema, type_materiau: str, profil: dict) -> bool:
    """Vérifie les associations du schéma, même pour une fiche encore incomplète."""
    if not isinstance(profil, dict):
        return False
    if not profil:
        return True
    if not profil.get("loi") or not all(isinstance(v, str) for v in profil.values()):
        return False
    for genre, nom in profil.items():
        if genre not in ("loi", "viscosite", "rupture"):
            return False
        modele = schema.modeles.get(nom)
        if not modele or modele.genre != genre:
            return False
        if genre == "loi":
            if type_materiau and type_materiau not in modele.types:
                return False
        elif profil["loi"] not in modele.lois_compatibles:
            return False
    return True


def _format_bibliotheque(materiaux):
    return FORMAT_PROFILS if any(m.profil for m in materiaux) else FORMAT_BIBLIOTHEQUE


# =============================================================================
# Lecture du schéma
# =============================================================================

def chemin_schema_par_defaut() -> Path:
    """Le schéma livré, à côté de ce module (paquet radcoeur, M12)."""
    return Path(__file__).resolve().parent / NOM_SCHEMA


def chemin_bibliotheque_par_defaut() -> Path:
    """La bibliothèque de l'utilisateur, dans le dossier de RadEdit (M12).

    Elle y reste depuis le chantier R : SimulHub et RadEdit Legacy lisent la
    même, et les postes déjà installés n'ont rien à déplacer.
    """
    return DOSSIER_DONNEES / NOM_BIBLIOTHEQUE


def _rang_version(version: str) -> tuple[int, ...]:
    """« 0.10 » -> (0, 10). Même règle que rad_config : jamais de comparaison
    de chaînes, qui classerait « 0.10 » avant « 0.2 »."""
    try:
        return tuple(int(p) for p in str(version).split("."))
    except ValueError:
        return (-1,)


# Formes d'une source de valeur dans [[modeles.x.lignes]].valeurs.
_SOURCE_CONSTANTE = re.compile(r"=.+")
_SOURCE_COURBE = re.compile(r"@courbe:[A-Za-z0-9_]+")
_SOURCE_NOMBRE = re.compile(r"@nombre:[A-Za-z0-9_]+")
# Sources valables dans une ligne répétée sur un FAISCEAU seulement : elles
# désignent la courbe de la ligne en cours d'écriture.
SOURCES_PAR_COURBE = ("@courbe", "@indice")
# Sources valables dans une ligne répétée sur une SÉRIE seulement (0.5) :
# « @colonne:tau » ou « @inverse:tau », colonne du terme de la ligne.
_SOURCE_PAR_TERME = re.compile(r"@(colonne|inverse):([A-Za-z0-9_]+)")
# « 2*mr_c10 », « -2*mr_c01 », « 0.5*x » : facteur constant × paramètre.
_SOURCE_FACTEUR = re.compile(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\*([A-Za-z0-9_]+)")


def decomposer_source(source: str) -> tuple[float, str]:
    """(facteur, paramètre) d'une source de paramètre, avec ou sans facteur.

    « module_young » -> (1.0, "module_young") ; « -2*mr_c01 » -> (-2.0, "mr_c01").
    À n'appeler que sur une source qui désigne un paramètre.
    """
    correspondance = _SOURCE_FACTEUR.fullmatch(source)
    if correspondance:
        return float(correspondance.group(1)), correspondance.group(2)
    return 1.0, source


def _source_de_ligne(source: str) -> bool:
    """Vrai pour une source qui dépend de l'élément de la ligne répétée."""
    return source in SOURCES_PAR_COURBE or bool(_SOURCE_PAR_TERME.fullmatch(source))


def _element_de_source(source: str) -> str:
    """Nom de l'élément de bibliothèque visé par une source, ou "" s'il n'y en a pas."""
    if source == "@nom" or source.startswith("="):
        return ""
    if _source_de_ligne(source):
        return ""                     # dépend de la ligne, pas d'un élément nommé
    if source.startswith("@courbe:") or source.startswith("@nombre:"):
        return source[8:]
    return decomposer_source(source)[1]


def charger_schema(chemin: Path | None = None) -> Schema:
    """Lit et VALIDE le schéma (M5). Lève ErreurMateriaux au moindre défaut.

    Tout ce qui est vérifié ici n'aura plus à l'être au moment d'insérer :
    références entre sections, unités, dimensions, syntaxe des sources.
    """
    chemin = Path(chemin) if chemin is not None else chemin_schema_par_defaut()
    try:
        brut = tomllib.loads(chemin.read_text(encoding="utf-8"))
    except OSError as erreur:
        raise ErreurMateriaux(f"Schéma des matériaux illisible : {erreur}") from erreur
    except tomllib.TOMLDecodeError as erreur:
        raise ErreurMateriaux(
            f"Schéma des matériaux mal formé ({chemin.name}) : {erreur}"
        ) from erreur
    return valider_schema(brut, chemin.name)


def valider_schema(brut: dict, nom: str = NOM_SCHEMA) -> Schema:
    """Construit un Schema depuis le contenu TOML déjà décodé (M5).

    Séparée de `charger_schema` pour que les tests fabriquent des schémas
    minimaux sans écrire de fichier.
    """
    def refus(message: str) -> ErreurMateriaux:
        return ErreurMateriaux(f"{nom} : {message}")

    version = str(brut.get("general", {}).get("version", ""))
    if _rang_version(version) < _rang_version(VERSION_SCHEMA_MINIMALE):
        raise refus(
            f"version « {version or 'inconnue'} », au moins "
            f"{VERSION_SCHEMA_MINIMALE} attendue."
        )

    # --- types de matériau ---------------------------------------------------
    types: dict[str, TypeMateriau] = {}
    for cle, desc in brut.get("types", {}).items():
        types[cle] = TypeMateriau(
            nom=cle,
            libelle=str(desc.get("libelle", cle)),
            description=str(desc.get("description", "")),
        )
    if not types:
        raise refus("aucun type de matériau déclaré en [types].")

    # --- dimensions et unités -----------------------------------------------
    dimensions: dict[str, tuple[int, int, int]] = {}
    for cle, exposants in brut.get("dimensions", {}).items():
        if (not isinstance(exposants, list) or len(exposants) != 3
                or not all(isinstance(e, int) for e in exposants)):
            raise refus(f"[dimensions] {cle} doit être une liste de trois entiers.")
        dimensions[cle] = tuple(exposants)

    unites: dict[str, Unite] = {}
    for symbole, desc in brut.get("unites", {}).items():
        dimension = desc.get("dimension", "")
        if dimension not in dimensions:
            raise refus(f"unité « {symbole} » : dimension « {dimension} » inconnue.")
        facteur = desc.get("facteur")
        if not isinstance(facteur, (int, float)) or facteur <= 0:
            raise refus(f"unité « {symbole} » : facteur absent ou non positif.")
        unites[symbole] = Unite(symbole, dimension, dimensions[dimension], float(facteur))

    # --- paramètres, courbes, faisceaux, séries ------------------------------
    parametres: dict[str, Parametre] = {}
    for cle, desc in brut.get("parametres", {}).items():
        unite = desc.get("unite", "")
        if unite not in unites:
            raise refus(f"paramètre « {cle} » : unité « {unite} » absente de [unites].")
        type_ = desc.get("type", "reel")
        if type_ not in ("reel", "entier"):
            raise refus(f"paramètre « {cle} » : type « {type_} » inconnu.")
        admises = desc.get("valeurs_admises", [])
        if not all(isinstance(v, int) for v in admises):
            raise refus(f"paramètre « {cle} » : valeurs_admises doit lister des entiers.")
        minimum = desc.get("minimum")
        minimum_exclu = desc.get("minimum_exclu", False)
        if minimum is not None and (type(minimum) not in (int, float)
                                    or not math.isfinite(minimum)):
            raise refus(f"paramètre « {cle} » : minimum doit être un nombre fini.")
        if type(minimum_exclu) is not bool or (minimum_exclu and minimum is None):
            raise refus(f"paramètre « {cle} » : minimum_exclu invalide.")
        parametres[cle] = Parametre(
            nom=cle,
            libelle=str(desc.get("libelle", cle)),
            description=str(desc.get("description", "")),
            unite=unite,
            type=type_,
            valeurs_admises=tuple(admises),
            minimum=minimum,
            minimum_exclu=minimum_exclu,
        )

    courbes: dict[str, SpecCourbe] = {}
    for cle, desc in brut.get("courbes", {}).items():
        for axe in ("unite_x", "unite_y"):
            if desc.get(axe, "") not in unites:
                raise refus(f"courbe « {cle} » : {axe} « {desc.get(axe, '')} » inconnue.")
        courbes[cle] = SpecCourbe(
            nom=cle,
            libelle=str(desc.get("libelle", cle)),
            description=str(desc.get("description", "")),
            unite_x=desc["unite_x"],
            unite_y=desc["unite_y"],
        )

    faisceaux: dict[str, SpecFaisceau] = {}
    for cle, desc in brut.get("faisceaux", {}).items():
        for axe in ("unite_x", "unite_y", "unite_indice"):
            if desc.get(axe, "") not in unites:
                raise refus(f"faisceau « {cle} » : {axe} « {desc.get(axe, '')} » inconnue.")
        nombre_max = desc.get("nombre_max", 100)
        if not isinstance(nombre_max, int) or nombre_max < 1:
            raise refus(f"faisceau « {cle} » : nombre_max doit être un entier positif.")
        faisceaux[cle] = SpecFaisceau(
            nom=cle,
            libelle=str(desc.get("libelle", cle)),
            description=str(desc.get("description", "")),
            unite_x=desc["unite_x"],
            unite_y=desc["unite_y"],
            libelle_indice=str(desc.get("libelle_indice", "indice")),
            unite_indice=desc["unite_indice"],
            nombre_max=nombre_max,
        )

    series: dict[str, SpecSerie] = {}
    for cle, desc in brut.get("series", {}).items():
        colonnes: list[SpecColonne] = []
        for rang, col in enumerate(desc.get("colonnes", []), start=1):
            nom_col = str(col.get("nom", ""))
            if not re.fullmatch(r"[A-Za-z0-9_]+", nom_col):
                raise refus(f"série « {cle} », colonne {rang} : nom « {nom_col} » invalide.")
            if col.get("unite", "") not in unites:
                raise refus(
                    f"série « {cle} », colonne « {nom_col} » : unité "
                    f"« {col.get('unite', '')} » absente de [unites]."
                )
            colonnes.append(SpecColonne(
                nom=nom_col,
                libelle=str(col.get("libelle", nom_col)),
                unite=str(col["unite"]),
                facultative=bool(col.get("facultative", False)),
            ))
        if not colonnes:
            raise refus(f"série « {cle} » : aucune colonne.")
        if len({c.nom for c in colonnes}) != len(colonnes):
            raise refus(f"série « {cle} » : deux colonnes portent le même nom.")
        # Obligatoires d'abord : le collage d'un bloc partiel en dépend.
        vu_facultative = False
        for col in colonnes:
            if col.facultative:
                vu_facultative = True
            elif vu_facultative:
                raise refus(
                    f"série « {cle} » : la colonne obligatoire « {col.nom} » suit une "
                    "colonne facultative. Déclarer les obligatoires en premier."
                )
        nombre_max = desc.get("nombre_max", 100)
        if not isinstance(nombre_max, int) or nombre_max < 1:
            raise refus(f"série « {cle} » : nombre_max doit être un entier positif.")
        series[cle] = SpecSerie(
            nom=cle,
            libelle=str(desc.get("libelle", cle)),
            description=str(desc.get("description", "")),
            colonnes=tuple(colonnes),
            nombre_max=nombre_max,
        )

    tables = {"paramètre": set(parametres), "courbe": set(courbes),
              "faisceau": set(faisceaux), "série": set(series)}
    noms_tables = list(tables)
    doublons: set[str] = set()
    for i, a in enumerate(noms_tables):
        for b in noms_tables[i + 1:]:
            doublons |= tables[a] & tables[b]
    if doublons:
        raise refus(
            "un même nom désigne deux éléments (paramètre, courbe, faisceau ou "
            "série) : " + ", ".join(sorted(doublons))
        )

    # --- groupes : chaque élément dans exactement un groupe ------------------
    groupes: list[Groupe] = []
    places: dict[str, str] = {}
    for desc in brut.get("groupes", []):
        if type(desc.get("documentaire", False)) is not bool:
            raise refus(f"groupe « {desc.get('nom', '')} » : documentaire doit être un booléen.")
        groupe = Groupe(
            nom=str(desc.get("nom", "")),
            libelle=str(desc.get("libelle", desc.get("nom", ""))),
            parametres=tuple(desc.get("parametres", [])),
            courbes=tuple(desc.get("courbes", [])),
            faisceaux=tuple(desc.get("faisceaux", [])),
            types=tuple(desc.get("types", [])),
            series=tuple(desc.get("series", [])),
            documentaire=desc.get("documentaire", False),
        )
        for type_groupe in groupe.types:
            if type_groupe not in types:
                raise refus(
                    f"groupe « {groupe.nom} » : type « {type_groupe} » non déclaré "
                    "en [types]."
                )
        for elements, table in ((groupe.parametres, parametres),
                                (groupe.courbes, courbes),
                                (groupe.faisceaux, faisceaux),
                                (groupe.series, series)):
            for element in elements:
                if element not in table:
                    raise refus(f"groupe « {groupe.nom} » : « {element} » n'est pas déclaré.")
                if element in places:
                    raise refus(
                        f"« {element} » figure dans deux groupes "
                        f"(« {places[element]} » et « {groupe.nom} »)."
                    )
                places[element] = groupe.nom
        groupes.append(groupe)
    orphelins = sorted((set(parametres) | set(courbes) | set(faisceaux) | set(series))
                       - set(places))
    if orphelins:
        raise refus(
            "éléments sans groupe, donc invisibles dans l'éditeur : " + ", ".join(orphelins)
        )

    # --- fonction ------------------------------------------------------------
    desc = brut.get("fonction")
    if not desc:
        raise refus("section [fonction] absente.")
    if analyser_format(str(desc.get("format_point", ""))) is None:
        raise refus("[fonction] format_point n'est pas un gabarit exploitable.")
    premier_id = desc.get("premier_id", 1)
    if not isinstance(premier_id, int) or premier_id < 1:
        raise refus("[fonction] premier_id doit être un entier positif.")
    fonction = SpecFonction(
        famille=str(desc.get("famille", "")),
        alias=str(desc.get("alias", "")),
        entete=str(desc.get("entete", "")),
        titre=str(desc.get("titre", "{materiau}")),
        format_point=str(desc["format_point"]),
        mots_cles_ids=tuple(str(m).upper() for m in desc.get("mots_cles_ids", [])),
        premier_id=premier_id,
    )
    if "{id}" not in fonction.entete:
        raise refus("[fonction] entete doit contenir {id}.")

    # --- modèles -------------------------------------------------------------
    modeles: dict[str, Modele] = {}
    for cle, desc in brut.get("modeles", {}).items():
        modeles[cle] = _valider_modele(cle, desc, parametres, courbes, faisceaux,
                                       series, types, refus)

    documentaires = {nom for g in groupes if g.documentaire for nom in g.elements}
    for modele in modeles.values():
        utilises = modele.elements() & documentaires
        if utilises:
            raise refus(f"modèle « {modele.nom} » : éléments documentaires non exportables : "
                        + ", ".join(sorted(utilises)))
        for loi in modele.lois_compatibles:
            if loi not in modeles or modeles[loi].genre != "loi":
                raise refus(
                    f"modèle « {modele.nom} » : loi compatible « {loi} » inconnue."
                )

    return Schema(
        version=version,
        unites=unites,
        parametres=parametres,
        courbes=courbes,
        groupes=groupes,
        fonction=fonction,
        modeles=modeles,
        faisceaux=faisceaux,
        types=types,
        series=series,
    )


def _valider_modele(cle, desc, parametres, courbes, faisceaux, series, types,
                    refus) -> Modele:
    """Valide un [modeles.x] et le convertit. Voir `valider_schema`."""
    genre = desc.get("genre", "")
    if genre not in GENRES:
        raise refus(
            f"modèle « {cle} » : genre « {genre} » ({', '.join(GENRES)} attendu)."
        )

    # Types : clé `types` (liste, 0.5) ou `type` (chaîne, forme antérieure).
    brut_types = desc.get("types", None)
    if brut_types is None:
        brut_types = [desc["type"]] if desc.get("type") else []
    if isinstance(brut_types, str):
        brut_types = [brut_types]
    types_modele = tuple(str(t) for t in brut_types)
    if genre == "loi":
        if not types_modele:
            raise refus(
                f"modèle « {cle} » : type absent. Toute loi appartient à au moins "
                "un type de matériau."
            )
        for t in types_modele:
            if t not in types:
                raise refus(f"modèle « {cle} » : type « {t} » non déclaré en [types].")

    entete = str(desc.get("entete", ""))
    if "{id}" not in entete:
        raise refus(f"modèle « {cle} » : l'entête doit contenir {{id}}.")

    def _compteur_connu(nom: str) -> bool:
        return nom in faisceaux or nom in series

    lignes: list[SpecLigne] = []
    for rang, ligne in enumerate(desc.get("lignes", []), start=1):
        repetee = str(ligne.get("repetee", ""))
        if repetee and not _compteur_connu(repetee):
            raise refus(
                f"modèle « {cle} », ligne {rang} : faisceau ou série répété "
                f"« {repetee} » inconnu."
            )
        brut_reperes = ligne.get("reperes", [])
        # Liste simple de noms, ou liste de variantes (listes de noms).
        if brut_reperes and all(isinstance(r, list) for r in brut_reperes):
            reperes = tuple(tuple(str(n) for n in r) for r in brut_reperes)
        else:
            reperes = (tuple(str(n) for n in brut_reperes),)
        if not all(reperes):
            raise refus(f"modèle « {cle} », ligne {rang} : `reperes` vide.")
        valeurs = {str(k): str(v) for k, v in ligne.get("valeurs", {}).items()}
        for champ, source in valeurs.items():
            if source in SOURCES_PAR_COURBE:
                if repetee not in faisceaux:
                    raise refus(
                        f"modèle « {cle} », champ {champ} : « {source} » n'a de sens "
                        "que dans une ligne répétée sur un faisceau (clé `repetee`)."
                    )
                continue
            par_terme = _SOURCE_PAR_TERME.fullmatch(source)
            if par_terme:
                if repetee not in series:
                    raise refus(
                        f"modèle « {cle} », champ {champ} : « {source} » n'a de sens "
                        "que dans une ligne répétée sur une série (clé `repetee`)."
                    )
                if par_terme.group(2) not in {c.nom for c in series[repetee].colonnes}:
                    raise refus(
                        f"modèle « {cle} », champ {champ} : la série « {repetee} » n'a "
                        f"pas de colonne « {par_terme.group(2)} »."
                    )
                continue
            if source == "@nom" or _SOURCE_CONSTANTE.fullmatch(source):
                continue
            if _SOURCE_COURBE.fullmatch(source):
                if source[8:] not in courbes:
                    raise refus(
                        f"modèle « {cle} », champ {champ} : courbe « {source[8:]} » inconnue."
                    )
                continue
            if _SOURCE_NOMBRE.fullmatch(source):
                if not _compteur_connu(source[8:]):
                    raise refus(
                        f"modèle « {cle} », champ {champ} : faisceau ou série "
                        f"« {source[8:]} » inconnu."
                    )
                continue
            _, parametre = decomposer_source(source)
            if parametre not in parametres:
                raise refus(
                    f"modèle « {cle} », champ {champ} : « {source} » n'est ni un "
                    "paramètre déclaré (éventuellement « k*paramètre »), ni une "
                    "constante (=...), ni @nom, @courbe:nom, @nombre:nom, "
                    "@colonne:c ou @inverse:c."
                )
        lignes.append(SpecLigne(reperes, valeurs,
                                bool(ligne.get("facultative", False)), repetee))
    if not lignes:
        raise refus(f"modèle « {cle} » : aucune ligne décrite.")

    listes: list[SpecListe] = []
    for rang, liste in enumerate(desc.get("listes", []), start=1):
        champ = str(liste.get("champ", ""))
        faisceau = str(liste.get("faisceau", ""))
        serie = str(liste.get("serie", ""))
        colonne = str(liste.get("colonne", ""))
        contenu = str(liste.get("contenu", "valeurs" if serie else ""))
        if not champ:
            raise refus(f"modèle « {cle} », liste {rang} : `champ` vide.")
        if bool(faisceau) == bool(serie):
            raise refus(
                f"modèle « {cle} », liste {rang} : donner `faisceau` OU `serie`."
            )
        if contenu not in CONTENUS_LISTE:
            raise refus(
                f"modèle « {cle} », liste {rang} : contenu « {contenu} » "
                f"({', '.join(CONTENUS_LISTE)} attendu)."
            )
        if faisceau:
            if faisceau not in faisceaux:
                raise refus(
                    f"modèle « {cle} », liste {rang} : faisceau « {faisceau} » inconnu."
                )
            if contenu == "valeurs":
                raise refus(
                    f"modèle « {cle} », liste {rang} : contenu « valeurs » réservé "
                    "aux séries."
                )
        else:
            if serie not in series:
                raise refus(f"modèle « {cle} », liste {rang} : série « {serie} » inconnue.")
            if contenu != "valeurs":
                raise refus(
                    f"modèle « {cle} », liste {rang} : une série s'écrit avec le "
                    "contenu « valeurs »."
                )
            if colonne not in {c.nom for c in series[serie].colonnes}:
                raise refus(
                    f"modèle « {cle} », liste {rang} : la série « {serie} » n'a pas "
                    f"de colonne « {colonne} »."
                )
        listes.append(SpecListe(champ, faisceau, contenu, serie, colonne))

    utilises = {_element_de_source(s) for ligne in lignes for s in ligne.valeurs.values()}
    utilises |= {liste.source for liste in listes}
    utilises |= {ligne.repetee for ligne in lignes if ligne.repetee}
    obligatoires = tuple(desc.get("obligatoires", []))
    connus = set(parametres) | set(courbes) | set(faisceaux) | set(series)
    for nom in obligatoires:
        if nom not in connus:
            raise refus(f"modèle « {cle} » : obligatoire « {nom} » inconnu.")
        if nom not in utilises:
            raise refus(
                f"modèle « {cle} » : « {nom} » est obligatoire mais n'est écrit "
                "dans aucun champ."
            )

    options: list[Option] = []
    for nom_option, opt in desc.get("options", {}).items():
        elements = tuple(opt.get("elements", []))
        obligatoires_opt = tuple(opt.get("obligatoires", []))
        for element in elements + obligatoires_opt:
            if element not in connus:
                raise refus(
                    f"modèle « {cle} », option « {nom_option} » : « {element} » inconnu."
                )
        options.append(Option(nom_option, str(opt.get("libelle", nom_option)),
                              elements, obligatoires_opt))

    return Modele(
        nom=cle,
        genre=genre,
        types=types_modele,
        libelle=str(desc.get("libelle", cle)),
        famille=str(desc.get("famille", "")),
        alias=str(desc.get("alias", "")),
        entete=entete,
        lignes=tuple(lignes),
        obligatoires=obligatoires,
        lois_compatibles=tuple(desc.get("lois_compatibles", [])),
        options=tuple(options),
        listes=tuple(listes),
        controles=tuple(_valider_controle(cle, rang, brut, parametres, series, refus)
                        for rang, brut in enumerate(desc.get("controles", []), start=1)),
        capacites=_valider_capacites(cle, genre, desc.get("capacites", {}), refus),
    )


def _valider_capacites(cle, genre, brut, refus) -> CapacitesModele:
    """M14 : métadonnées explicites, sans supposer de support moteur."""
    def erreur(message):
        return refus(f"modèle « {cle} », capacités : {message}")

    if not isinstance(brut, dict):
        raise erreur("table attendue.")
    if not brut:
        return CapacitesModele()
    if genre != "loi":
        raise erreur("réservées aux lois matériaux.")
    if set(brut) - {"formulations", "equation_etat", "source"}:
        raise erreur("clé inconnue.")
    formulations = brut.get("formulations", {})
    if not isinstance(formulations, dict):
        raise erreur("formulations : table attendue.")
    for nom, etat in formulations.items():
        if nom not in FORMULATIONS or not isinstance(etat, str) or etat not in ETATS_COMPATIBILITE:
            raise erreur(f"formulation ou état invalide : {nom}.")
    eos = brut.get("equation_etat", "inconnue")
    if not isinstance(eos, str) or eos not in ETATS_EOS:
        raise erreur("équation d'état inconnue.")
    source = brut.get("source", "")
    if not isinstance(source, str):
        raise erreur("source : texte attendu.")
    if (eos != "inconnue" or any(e != "inconnue" for e in formulations.values())) and not source.strip():
        raise erreur("source requise pour une capacité déclarée.")
    return CapacitesModele(tuple(formulations.items()), eos, source.strip())


def _valider_controle(cle, rang, desc, parametres, series, refus) -> Controle:
    """Valide un [[modeles.x.controles]] (M5, M13)."""
    ou = f"modèle « {cle} », contrôle {rang}"
    inconnues = set(desc) - {"motif", "element", "somme", "min", "max", "exclues",
                             "au_plus", "avant", "exige_par"}
    if inconnues:
        raise refus(f"{ou} : clé inconnue « {', '.join(sorted(inconnues))} ».")
    if not desc.get("motif"):
        raise refus(f"{ou} : `motif` vide.")
    if bool(desc.get("element")) == bool(desc.get("somme")):
        raise refus(f"{ou} : donner `element` OU `somme`.")
    seconds = [desc[c] for c in ("au_plus", "avant", "exige_par") if desc.get(c)]
    bornes = [c for c in ("min", "max") if c in desc]
    if len(seconds) + bool(bornes) != 1 or (seconds and desc.get("somme")):
        raise refus(f"{ou} : donner des bornes, ou un seul second paramètre.")
    for borne in bornes:
        if isinstance(desc[borne], bool) or not isinstance(desc[borne], (int, float)):
            raise refus(f"{ou} : `{borne}` doit être un nombre.")
    exclues = tuple(desc.get("exclues", []))
    if set(exclues) - set(bornes):
        raise refus(f"{ou} : `exclues` ne peut citer que des bornes données.")
    for terme in [desc["element"]] if desc.get("element") else desc["somme"]:
        if "." in terme:
            serie, colonne = terme.split(".", 1)
            if serie not in series or colonne not in {c.nom for c in series[serie].colonnes}:
                raise refus(f"{ou} : colonne de série « {terme} » inconnue.")
            if seconds:
                raise refus(f"{ou} : une colonne de série ne se compare qu'à des bornes.")
        elif any(nom not in parametres for nom in terme.split("*")):
            raise refus(f"{ou} : paramètre « {terme} » inconnu.")
    if any(nom not in parametres for nom in seconds):
        raise refus(f"{ou} : paramètre « {seconds[0]} » inconnu.")
    return Controle(motif=str(desc["motif"]), element=str(desc.get("element", "")),
                    somme=tuple(desc.get("somme", [])), min=desc.get("min"),
                    max=desc.get("max"), exclues=exclues,
                    au_plus=str(desc.get("au_plus", "")), avant=str(desc.get("avant", "")),
                    exige_par=str(desc.get("exige_par", "")))


# =============================================================================
# Valeurs : unité de la bibliothèque, contrôle, disponibilité des modèles
# =============================================================================

def valeur_convertie(schema: Schema, parametre: str, valeur: Valeur) -> float:
    """Exprime une valeur enregistrée dans l'unité courante du schéma (M3).

    Lève ErreurMateriaux si l'unité enregistrée est inconnue ou n'a pas la
    dimension du paramètre : on ne réinterprète jamais un nombre.
    """
    return _vers_unite(schema, valeur, schema.parametres[parametre].unite, f"« {parametre} »")


def _vers_unite(schema: Schema, valeur: Valeur, unite_cible: str, quoi: str) -> float:
    """Convertit une valeur vers une unité du schéma de même dimension (M3)."""
    cible = schema.unites[unite_cible]
    if valeur.unite == cible.symbole:
        return valeur.valeur
    source = schema.unites.get(valeur.unite)
    if source is None:
        raise ErreurMateriaux(
            f"{quoi} est enregistré en « {valeur.unite} », unité absente du schéma."
        )
    if source.exposants != cible.exposants or source.dimension != cible.dimension:
        raise ErreurMateriaux(
            f"{quoi} est enregistré en « {valeur.unite} » ({source.dimension}) "
            f"alors que le schéma attend du {cible.dimension}."
        )
    return valeur.valeur * source.facteur / cible.facteur


def valeur_dans_unite(schema: Schema, valeur: Valeur, unite: str, quoi: str = "") -> float:
    """Valeur exprimée dans une unité du schéma de même dimension (M3).

    Accès public pour l'éditeur (0.5), qui affiche chaque cellule d'une série
    dans l'unité de sa colonne. Lève ErreurMateriaux si la dimension diffère.
    """
    return _vers_unite(schema, valeur, unite, quoi or f"« {unite} »")


def controler_valeur(schema: Schema, parametre: str, nombre: float) -> str:
    """Contrôle une valeur saisie. Retourne un motif de refus, vide si correcte.

    Vérifie le type entier, la liste des valeurs admises et le minimum
    facultatif déclaré (dans l’unité du schéma). Les contrôles spécifiques
    aux lois restent dans les modèles et les descriptions.
    """
    spec = schema.parametres[parametre]
    if not math.isfinite(nombre):
        return f"« {spec.libelle} » : valeur non finie ({nombre})."
    if spec.minimum is not None and (nombre < spec.minimum or
                                     (spec.minimum_exclu and nombre == spec.minimum)):
        signe = ">" if spec.minimum_exclu else "≥"
        return f"« {spec.libelle} » : valeur attendue {signe} {spec.minimum:g}."
    if spec.type == "entier" and float(nombre) != int(float(nombre)):
        return f"« {spec.libelle} » attend un entier."
    if spec.valeurs_admises and int(float(nombre)) not in spec.valeurs_admises:
        admises = ", ".join(str(v) for v in spec.valeurs_admises)
        return f"« {spec.libelle} » : valeurs admises {admises}."
    return ""


def controler_points(points: list[tuple[float, float]], libelle: str) -> str:
    """Motif de refus d'une suite de points, vide si elle convient (M7).

    Au moins deux points, abscisses strictement croissantes : exigences de
    RADIOSS pour une /FUNCT. Sert à la composition ET à l'éditeur, pour que
    l'erreur apparaisse dès la saisie.
    """
    if len(points) < 2:
        return f"« {libelle} » : au moins deux points sont nécessaires."
    for rang, (x, y) in enumerate(points, start=1):
        if not math.isfinite(x) or not math.isfinite(y):
            return f"« {libelle} » : valeur non finie (point {rang})."
    abscisses = [x for x, _ in points]
    for rang, (a, b) in enumerate(zip(abscisses, abscisses[1:]), start=2):
        if b <= a:
            return (
                f"« {libelle} » : les abscisses doivent être strictement "
                f"croissantes (point {rang} : {b:g} après {a:g})."
            )
    return ""


def controler_serie(spec: SpecSerie, termes: list[Terme]) -> str:
    """Motif de refus d'une série, vide si elle convient (M9).

    Sert à la composition ET à l'éditeur. Vérifie le nombre de termes et la
    présence des colonnes obligatoires dans chaque terme. Les valeurs elles-
    mêmes ne sont pas bornées (même règle que `controler_valeur`).
    """
    if len(termes) > spec.nombre_max:
        return (
            f"« {spec.libelle} » : {len(termes)} termes, {spec.nombre_max} au plus "
            "(limite du starter)."
        )
    for rang, terme in enumerate(termes, start=1):
        for colonne in spec.colonnes:
            if not colonne.facultative and colonne.nom not in terme:
                return (
                    f"« {spec.libelle} », terme {rang} : la colonne "
                    f"« {colonne.libelle} » est obligatoire."
                )
    return ""


def _renseigne(materiau: Materiau, element: str) -> bool:
    """Vrai si un paramètre a une valeur, une courbe au moins un point, ou un
    faisceau ou une série au moins un élément."""
    if element in materiau.valeurs:
        return True
    courbe = materiau.courbes.get(element)
    if courbe is not None and len(courbe.points) > 0:
        return True
    if len(materiau.faisceaux.get(element, [])) > 0:
        return True
    return len(materiau.series.get(element, [])) > 0


def manquants(schema: Schema, materiau: Materiau, modele: Modele) -> list[str]:
    """Libellés des éléments obligatoires non renseignés pour ce modèle."""
    return [
        schema.libelle(nom)
        for nom in modele.obligatoires
        if not _renseigne(materiau, nom)
    ]


def controler_modele(schema: Schema, materiau: Materiau, modele: Modele) -> list[str]:
    """Motifs de refus des valeurs d'un matériau pour ce modèle (M13).

    Liste vide si le Starter n'a rien à y redire, du moins dans ce que le
    schéma déclare. Les éléments obligatoires absents sont l'affaire de
    `manquants`, appelé avant.
    """
    def valeur(nom: str) -> float | None:
        stockee = materiau.valeurs.get(nom)
        return None if stockee is None else valeur_convertie(schema, nom, stockee)

    def colonne(terme: str) -> list[tuple[str, float]]:
        nom, col = terme.split(".", 1)
        spec = schema.series[nom].colonne(col)
        trouvees = []
        for rang, ligne in enumerate(materiau.series.get(nom, []), start=1):
            if col in ligne:
                quoi = f"{spec.libelle}, terme {rang}"
                trouvees.append((quoi, _vers_unite(schema, ligne[col], spec.unite, quoi)))
        return trouvees

    motifs: list[str] = []
    for controle in modele.controles:
        if controle.somme:
            total = 0.0
            for terme in controle.somme:
                if "." in terme:
                    total += sum(v for _, v in colonne(terme))
                else:
                    total += math.prod(valeur(nom) or 0.0 for nom in terme.split("*"))
            mesures = [("somme", total)]
        elif "." in controle.element:
            mesures = colonne(controle.element)
        else:
            premiere = valeur(controle.element)
            if controle.exige_par:
                if valeur(controle.exige_par) and not premiere:
                    motifs.append(controle.motif)
                continue
            if premiere is None:
                continue
            if controle.au_plus or controle.avant:
                seconde = valeur(controle.au_plus or controle.avant)
                # Le Starter lit un champ vide comme un zéro, donc « sans limite ».
                if premiere and seconde and (premiere > seconde or
                                             (controle.avant and premiere == seconde)):
                    motifs.append(controle.motif)
                continue
            mesures = [(schema.libelle(controle.element), premiere)]
        for quoi, mesure in mesures:
            if not math.isfinite(mesure):
                continue                          # dit par `controler_valeur`
            trop_bas = controle.min is not None and (
                mesure < controle.min or ("min" in controle.exclues and mesure == controle.min))
            trop_haut = controle.max is not None and (
                mesure > controle.max or ("max" in controle.exclues and mesure == controle.max))
            if trop_bas or trop_haut:
                motifs.append(f"{controle.motif} ({quoi} = {mesure:g})")
    return motifs


def option_disponible(materiau: Materiau, option: Option) -> bool:
    """Vrai si tous les éléments obligatoires de l'option sont renseignés."""
    return all(_renseigne(materiau, nom) for nom in option.obligatoires)


# =============================================================================
# Saisie de points collés depuis un tableur
# =============================================================================

_SEPARATEURS = re.compile(r"[\t; ]+")


def lire_tableau_colle(texte: str, colonnes: tuple[int, ...]) -> list[tuple[float, ...]]:
    """Lit un bloc de nombres copié depuis Excel ou un fichier texte.

    Règles, choisies pour ne jamais être ambiguës :
      - séparateurs de colonnes : tabulation, point-virgule, espaces ;
      - la VIRGULE est toujours décimale (« 0,25 » vaut 0.25) — un CSV
        anglais séparé par des virgules est donc refusé, pas mal lu ;
      - une PREMIÈRE ligne non numérique est une ligne d'en-tête, ignorée ;
        toute autre ligne non numérique est refusée, avec son numéro ;
      - chaque ligne doit avoir un nombre de colonnes admis par `colonnes`,
        et toutes les lignes le même.

    Retourne une liste de tuples de flottants. Lève ErreurMateriaux sinon.
    """
    lignes = [l.strip() for l in texte.replace("\r", "").split("\n")]
    lignes = [l for l in lignes if l]
    resultat: list[tuple[float, ...]] = []
    largeur = None
    for rang, ligne in enumerate(lignes, start=1):
        morceaux = [m for m in _SEPARATEURS.split(ligne) if m]
        try:
            nombres = tuple(float(m.replace(",", ".")) for m in morceaux)
        except ValueError:
            if rang == 1:
                continue                                  # en-tête
            raise ErreurMateriaux(
                f"Ligne {rang} du collage non numérique : « {ligne[:40]} »."
            ) from None
        if len(nombres) not in colonnes:
            attendu = " ou ".join(str(c) for c in colonnes)
            raise ErreurMateriaux(
                f"Ligne {rang} du collage : {len(nombres)} colonne(s), {attendu} attendue(s)."
            )
        if largeur is None:
            largeur = len(nombres)
        elif len(nombres) != largeur:
            raise ErreurMateriaux(
                f"Ligne {rang} du collage : {len(nombres)} colonnes au lieu de {largeur}."
            )
        resultat.append(nombres)
    if not resultat:
        raise ErreurMateriaux("Le presse-papiers ne contient aucun nombre.")
    return resultat


def grouper_par_indice(
    lignes: list[tuple[float, float, float]],
) -> list[tuple[float, list[tuple[float, float]]]]:
    """Regroupe des lignes (indice, x, y) en courbes, triées par indice.

    Dans une courbe, les points gardent leur ordre d'apparition : les
    réordonner masquerait une erreur de saisie (M7).
    """
    par_indice: dict[float, list[tuple[float, float]]] = {}
    for indice, x, y in lignes:
        par_indice.setdefault(indice, []).append((x, y))
    return [(indice, par_indice[indice]) for indice in sorted(par_indice)]


# =============================================================================
# Bibliothèque : lecture et écriture
# =============================================================================

def _materiau_depuis_json(schema: Schema, brut: dict, problemes: list[str]) -> Materiau:
    """Construit un matériau depuis son dictionnaire JSON. Lève sur défaut.

    Commun à la bibliothèque et aux fichiers d'échange (0.6, M11) : un seul
    endroit décide de ce qu'est un matériau lisible et de la façon dont ses
    unités sont ramenées à celles du schéma (M3).

    `problemes` reçoit un message par valeur retirée (unité inconnue ou de
    dimension fausse). Le matériau reste utilisable sans cette valeur.

    Raises:
        KeyError, TypeError, ValueError, AttributeError : entrée abîmée (nom
            absent, nombre illisible…). L'appelant la compte comme illisible.
    """
    materiau = Materiau(
        nom=str(brut["nom"]),
        # Un type inconnu du schéma est ramené à « sans type » plutôt que
        # conservé : l'éditeur afficherait sinon un onglet vide, sans dire
        # pourquoi.
        type=(str(brut.get("type", ""))
              if str(brut.get("type", "")) in schema.types else ""),
        description=str(brut.get("description", "")),
        source=str(brut.get("source", "")),
    )
    for nom, v in brut.get("valeurs", {}).items():
        valeur = Valeur(float(v["valeur"]), str(v["unite"]))
        if nom in schema.parametres:
            try:
                # M3 : ramener à l'unité courante du schéma.
                unite = schema.parametres[nom].unite
                valeur = Valeur(valeur_convertie(schema, nom, valeur), unite)
            except ErreurMateriaux as erreur:
                problemes.append(f"{materiau.nom} : {erreur}")
                continue
        # Un paramètre inconnu du schéma est conservé tel quel (M6).
        materiau.valeurs[nom] = valeur
    def courbe(c, spec, nom):
        # Comme les scalaires, ramener les axes aux unités affichées AVANT édition.
        ux, uy = str(c.get("unite_x", "-")), str(c.get("unite_y", "-"))
        points = [(float(x), float(y)) for x, y in c.get("points", [])]
        if spec is not None:
            fx = _vers_unite(schema, Valeur(1., ux), spec.unite_x, f"{nom} (x)")
            fy = _vers_unite(schema, Valeur(1., uy), spec.unite_y, f"{nom} (y)")
            if fx != 1 or fy != 1:
                points = [(x * fx, y * fy) for x, y in points]
            ux, uy = spec.unite_x, spec.unite_y
        return Courbe(points, ux, uy)

    for nom, c in brut.get("courbes", {}).items():
        try:
            materiau.courbes[nom] = courbe(c, schema.courbes.get(nom), nom)
        except ErreurMateriaux as erreur:
            problemes.append(f"{materiau.nom} : {erreur}")
    for nom, liste in brut.get("faisceaux", {}).items():
        spec = schema.faisceaux.get(nom)
        courbes = []
        try:
            for c in liste:
                indice = Valeur(float(c["indice"]["valeur"]), str(c["indice"]["unite"]))
                if spec is not None:
                    indice = Valeur(_vers_unite(schema, indice, spec.unite_indice, nom), spec.unite_indice)
                lue = courbe(c, spec, nom)
                courbes.append(CourbeIndexee(indice, lue.points, lue.unite_x, lue.unite_y))
        except ErreurMateriaux as erreur:
            # Ne jamais garder seulement une partie des vitesses d’une loi tabulée.
            problemes.append(f"{materiau.nom} : faisceau {nom} retiré. {erreur}")
        else:
            materiau.faisceaux[nom] = courbes
    for nom, termes in brut.get("series", {}).items():
        spec = schema.series.get(nom)
        lus: list[Terme] = []
        for rang, terme in enumerate(termes, 1):
            lu: Terme = {}
            for col, v in terme.items():
                valeur = Valeur(float(v["valeur"]), str(v["unite"]))
                colonnes = {c.nom for c in spec.colonnes} if spec else set()
                if col in colonnes:
                    # M3 (0.6) : une cellule de série suit la même règle qu'une
                    # valeur. Avant la 0.6 son unité n'était contrôlée qu'à la
                    # composition ; une unité fausse arrivant par import doit
                    # être signalée tout de suite, pas au moment d'insérer.
                    unite = spec.colonne(col).unite
                    try:
                        valeur = Valeur(valeur_dans_unite(
                            schema, valeur, unite,
                            f"« {spec.libelle} », terme {rang}, colonne {col}"), unite)
                    except ErreurMateriaux as erreur:
                        problemes.append(f"{materiau.nom} : {erreur}")
                        continue
                # Série ou colonne inconnue du schéma : conservée telle quelle (M6).
                lu[col] = valeur
            # Le terme est gardé même vidé : retirer une ligne décalerait les
            # suivantes, et M9 interdit de réordonner. Une colonne obligatoire
            # vide sera refusée, nommée, à la composition.
            lus.append(lu)
        materiau.series[nom] = lus
    return materiau


def _decoder_materiaux(schema: Schema, donnees: dict) -> tuple[list[Materiau], int, list[str], list[str]]:
    """(matériaux lus, nombre d'entrées illisibles, valeurs retirées, profils ignorés).

    `donnees` est un contenu JSON déjà décodé, de la forme de
    `rad_materiaux.json`. Lève ValueError si « materiaux » n'est pas une liste.
    """
    brutes = donnees.get("materiaux", [])
    if not isinstance(brutes, list):
        raise ValueError("« materiaux » n'est pas une liste")
    materiaux: list[Materiau] = []
    illisibles = 0
    problemes: list[str] = []
    profils_ignores = []
    for brut in brutes:
        locaux: list[str] = []
        try:
            materiau = _materiau_depuis_json(schema, brut, locaux)
        except (KeyError, TypeError, ValueError, AttributeError):
            illisibles += 1
            continue
        profil = brut.get("profil", {})
        if profil_compatible(schema, materiau.type, profil):
            materiau.profil = profil
        else:
            profils_ignores.append(f"{materiau.nom} : profil incompatible ignoré, données du matériau conservées.")
        materiaux.append(materiau)
        problemes.extend(locaux)
    return materiaux, illisibles, problemes, profils_ignores


def charger_bibliotheque(
    schema: Schema, chemin: Path | None = None
) -> tuple[list[Materiau], str]:
    """Lit la bibliothèque. Retourne (matériaux, avertissement).

    Fichier absent : liste vide, sans avertissement. Fichier illisible : liste
    vide ET avertissement, le fichier n'est pas touché (M6). Une valeur dont
    l'unité ne peut pas être ramenée à celle du schéma est retirée du matériau
    en mémoire et signalée dans l'avertissement (M3).

    Les formats 1 à 5 sont lus. Le profil est facultatif depuis le format 5 : les formats anciens n'ont simplement ni
    faisceaux (1), ni type (1, 2), ni séries (1 à 3).
    """
    chemin = Path(chemin) if chemin is not None else chemin_bibliotheque_par_defaut()
    if not chemin.is_file():
        return [], ""
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
        if not isinstance(donnees, dict):
            raise ValueError("le contenu n'est pas un objet JSON")
        materiaux, illisibles, problemes, profils = _decoder_materiaux(schema, donnees)
        problemes.extend(profils)
    except (OSError, ValueError) as erreur:
        return [], (
            f"Bibliothèque de matériaux illisible ({erreur}). RadEdit démarre sans "
            f"elle ; le fichier n'est PAS effacé, il reste réparable à la main : "
            f"{chemin}"
        )
    problemes = problemes + ["une entrée abîmée a été ignorée"] * illisibles
    avertissement = ""
    if problemes:
        avertissement = (
            "Bibliothèque de matériaux chargée avec des réserves :\n  - "
            + "\n  - ".join(problemes)
        )
    return materiaux, avertissement


def _materiau_vers_json(m: Materiau) -> dict:
    """Dictionnaire JSON d'un matériau. Inverse de `_materiau_depuis_json`."""
    return {
        "nom": m.nom,
        "type": m.type,
        "description": m.description,
        "source": m.source,
        **({"profil": m.profil} if m.profil else {}),
        "valeurs": {
            nom: {"valeur": v.valeur, "unite": v.unite}
            for nom, v in m.valeurs.items()
        },
        "courbes": {
            nom: {"unite_x": c.unite_x, "unite_y": c.unite_y,
                  "points": [[x, y] for x, y in c.points]}
            for nom, c in m.courbes.items()
        },
        "faisceaux": {
            nom: [
                {"indice": {"valeur": c.indice.valeur, "unite": c.indice.unite},
                 "unite_x": c.unite_x, "unite_y": c.unite_y,
                 "points": [[x, y] for x, y in c.points]}
                for c in liste
            ]
            for nom, liste in m.faisceaux.items()
        },
        "series": {
            nom: [
                {col: {"valeur": v.valeur, "unite": v.unite}
                 for col, v in terme.items()}
                for terme in termes
            ]
            for nom, termes in m.series.items()
        },
    }


def _ecrire_json(contenu: dict, chemin: Path, quoi: str) -> None:
    """Écriture atomique d'un fichier JSON (M1).

    Le temporaire est créé dans le MÊME dossier que la cible : os.replace n'est
    atomique qu'à l'intérieur d'un volume. Commun à la bibliothèque et aux
    exports (0.6), pour qu'il n'existe qu'une façon d'écrire.
    """
    temporaire: Path | None = None
    try:
        descripteur, nom = tempfile.mkstemp(
            dir=str(chemin.parent), prefix=chemin.name + ".", suffix=".temporaire"
        )
        temporaire = Path(nom)
        with os.fdopen(descripteur, "w", encoding="utf-8") as flux:
            json.dump(contenu, flux, ensure_ascii=False, indent=2)
            flux.flush()
            os.fsync(flux.fileno())
        os.replace(temporaire, chemin)
        temporaire = None
    except OSError as erreur:
        raise ErreurMateriaux(f"{quoi} impossible : {erreur}") from erreur
    finally:
        if temporaire is not None and temporaire.exists():
            try:
                temporaire.unlink()
            except OSError:
                pass


def enregistrer_bibliotheque(materiaux: list[Materiau], chemin: Path | None = None) -> None:
    """Écrit la bibliothèque de façon atomique (M1), au format courant."""
    chemin = Path(chemin) if chemin is not None else chemin_bibliotheque_par_defaut()
    contenu = {
        "format": _format_bibliotheque(materiaux),
        "materiaux": [_materiau_vers_json(m) for m in materiaux],
    }
    _ecrire_json(contenu, chemin, "Enregistrement de la bibliothèque")


# =============================================================================
# Échange avec d'autres fichiers : export, lecture, fusion (M1, M11) — 0.6
# =============================================================================
#
# Même mécanique que l'échange de recettes de contact (K1, K10 de rad_contacts),
# volontairement : l'utilisateur retrouve les mêmes boîtes et les mêmes règles.
# Le code n'est pas partagé entre les deux modules parce que les objets
# échangés n'ont rien en commun hormis un nom ; seules les constantes d'action
# portent les mêmes valeurs, pour que l'interface parle le même langage.

# Actions possibles pour un matériau arrivant par import (M11).
IMPORT_AJOUTER = "ajouter"        # nom libre : ajouté tel quel
IMPORT_RENOMMER = "renommer"      # nom pris : ajouté sous « nom (importé) »
IMPORT_REMPLACER = "remplacer"    # nom pris : remplace l'existant (explicite)
IMPORT_IGNORER = "ignorer"        # non importé
ACTIONS_IMPORT = (IMPORT_AJOUTER, IMPORT_RENOMMER, IMPORT_REMPLACER, IMPORT_IGNORER)

# Suffixe des matériaux renommés à l'import. Visible dans la liste, pour qu'on
# sache d'où vient un matériau et qu'on pense à le vérifier.
SUFFIXE_IMPORT = "importé"

ETAT_NOUVEAU = "nouveau"          # nom libre
ETAT_NOM_PRIS = "nom_pris"        # un matériau de la bibliothèque porte ce nom
ETAT_DOUBLON = "doublon"          # un matériau précédent DU FICHIER porte ce nom


def _meme_fichier(a: Path, b: Path) -> bool:
    """Vrai si deux chemins désignent le même fichier, existant ou non.

    `samefile` exige que les deux existent ; la comparaison des chemins
    résolus couvre le cas d'un export vers un fichier encore absent. La casse
    est ignorée : Windows ne la distingue pas, et c'est là que tourne RadEdit.
    """
    try:
        if a.exists() and b.exists():
            return a.samefile(b)
    except OSError:
        pass
    return str(a.resolve()).lower() == str(b.resolve()).lower()


def est_la_bibliotheque(chemin: Path, chemin_bibliotheque: Path | None = None) -> bool:
    """Vrai si `chemin` désigne la bibliothèque en service ou celle par défaut.

    Sert à l'export (refus M1) et à l'interface, qui refuse d'importer la
    bibliothèque dans elle-même : tous ses matériaux reviendraient en double,
    sous « (importé) ».
    """
    proteges = [chemin_bibliotheque_par_defaut()]
    if chemin_bibliotheque is not None:
        proteges.append(Path(chemin_bibliotheque))
    return any(_meme_fichier(Path(chemin), protege) for protege in proteges)


def exporter(materiaux: list[Materiau], chemin: Path,
             chemin_bibliotheque: Path | None = None) -> None:
    """Écrit une sélection de matériaux dans un fichier d'échange (M1).

    Le fichier a exactement le format de `rad_materiaux.json` (voir
    `rad_materiaux_format.md`). Les valeurs sont écrites avec leur unité,
    telles qu'en mémoire : rien n'est converti vers un système d'unités
    particulier, le fichier reste lisible par n'importe quel schéma qui
    connaît ces unités (M3).

    Args:
        materiaux           : matériaux à exporter, tels quels (les valeurs de
                              paramètres inconnus du schéma sont exportées
                              aussi, M6).
        chemin              : fichier choisi par l'utilisateur. Un fichier
                              existant est remplacé : la boîte d'enregistrement
                              l'a déjà fait confirmer.
        chemin_bibliotheque : la bibliothèque en service. L'export y est
                              REFUSÉ (M1) ; le chemin par défaut est aussi
                              protégé.

    Raises:
        ErreurMateriaux : sélection vide, cible interdite, écriture impossible.
    """
    if not materiaux:
        raise ErreurMateriaux("Aucun matériau sélectionné : rien à exporter.")
    chemin = Path(chemin)
    if est_la_bibliotheque(chemin, chemin_bibliotheque):
        raise ErreurMateriaux(
            f"Export refusé : « {chemin.name} » est la bibliothèque de matériaux "
            "elle-même. L'exporter dessus la remplacerait par un extrait (M1). "
            "Choisir un autre nom de fichier."
        )
    contenu = {
        "format": _format_bibliotheque(materiaux),
        "materiaux": [_materiau_vers_json(m) for m in materiaux],
    }
    _ecrire_json(contenu, chemin, "Export des matériaux")


@dataclass
class Echange:
    """Contenu d'un fichier d'échange lu pour import (M11).

    `illisibles` : nombre d'entrées qu'on n'a pas su lire ; elles ne sont pas
    importées (le fichier source n'étant jamais réécrit, rien n'est perdu).
    `retraits` : une ligne par valeur retirée pour unité inconnue ou de
    dimension fausse (M3). `avertissement` : texte prêt à afficher, vide si
    tout a été lu.
    """

    materiaux: list[Materiau] = field(default_factory=list)
    illisibles: int = 0
    retraits: list[str] = field(default_factory=list)
    avertissement: str = ""
    profils_ignores: list[str] = field(default_factory=list)


def lire_echange(schema: Schema, chemin: Path) -> Echange:
    """Lit un fichier d'échange ou une bibliothèque, pour import (M11).

    Le fichier n'est que LU. Il est accepté s'il a la forme de
    `rad_materiaux.json` ; un format plus récent est lu au mieux, avec un
    avertissement. Les unités sont traitées comme au chargement (M3) : une
    valeur qu'on ne sait pas ramener à l'unité du schéma est retirée et
    signalée, jamais réinterprétée.

    Raises:
        ErreurMateriaux : fichier absent, JSON invalide, ou contenu qui n'a pas
            la forme d'un fichier de matériaux. Le message est prêt à afficher.
    """
    chemin = Path(chemin)
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
    except OSError as erreur:
        raise ErreurMateriaux(f"Lecture de « {chemin.name} » impossible : {erreur}") from erreur
    except ValueError as erreur:
        raise ErreurMateriaux(
            f"« {chemin.name} » n'est pas un fichier JSON valide ({erreur})."
        ) from erreur
    if not isinstance(donnees, dict) or "materiaux" not in donnees:
        raise ErreurMateriaux(
            f"« {chemin.name} » n'a pas la forme d'un fichier de matériaux : un "
            "objet avec une liste « materiaux » est attendu (voir "
            "rad_materiaux_format.md)."
        )
    try:
        materiaux, illisibles, retraits, profils = _decoder_materiaux(schema, donnees)
    except ValueError as erreur:
        raise ErreurMateriaux(f"« {chemin.name} » : {erreur}.") from erreur

    messages: list[str] = []
    if illisibles:
        messages.append(
            f"{illisibles} matériau(x) illisible(s) dans « {chemin.name} » : ils ne "
            "sont pas proposés à l'import."
        )
    if retraits:
        messages.append(
            f"{len(retraits)} valeur(s) retirée(s), unité inconnue ou de dimension fausse (M3) :\n  - " + "\n  - ".join(retraits)
        )
    messages.extend(profils)
    format_lu = donnees.get("format", FORMAT_BIBLIOTHEQUE)
    if isinstance(format_lu, int) and format_lu > FORMAT_PROFILS:
        messages.append(
            f"Fichier au format {format_lu}, plus récent que celui de cette version "
            f"de RadEdit ({FORMAT_PROFILS}) : les informations inconnues sont "
            "ignorées."
        )
    return Echange(materiaux=materiaux, illisibles=illisibles, retraits=retraits,
                   avertissement="\n".join(messages), profils_ignores=profils)


def nom_importe(nom: str, pris: set[str]) -> str:
    """Nom libre pour un matériau importé dont le nom est déjà pris (M11).

    « Acier » -> « Acier (importé) », puis « Acier (importé 2) »…

    >>> nom_importe("A", {"A"})
    'A (importé)'
    >>> nom_importe("A", {"A", "A (importé)"})
    'A (importé 2)'
    """
    candidat = f"{nom} ({SUFFIXE_IMPORT})"
    rang = 2
    while candidat in pris:
        candidat = f"{nom} ({SUFFIXE_IMPORT} {rang})"
        rang += 1
    return candidat


@dataclass
class LigneImport:
    """Un matériau du fichier importé, son état et l'action retenue (M11).

    `etat` : ETAT_NOUVEAU, ETAT_NOM_PRIS ou ETAT_DOUBLON. Seul ETAT_NOM_PRIS
    admet le remplacement.
    """

    materiau: Materiau
    etat: str
    action: str


def actions_possibles(etat: str) -> tuple[str, ...]:
    """Actions proposables pour un état (M11). La première est le défaut.

    Le remplacement n'est jamais en tête : il faut le choisir.
    """
    if etat == ETAT_NOUVEAU:
        return (IMPORT_AJOUTER, IMPORT_IGNORER)
    if etat == ETAT_NOM_PRIS:
        return (IMPORT_RENOMMER, IMPORT_REMPLACER, IMPORT_IGNORER)
    return (IMPORT_RENOMMER, IMPORT_IGNORER)


def planifier_import(existants: list[Materiau], arrivees: list[Materiau]) -> list[LigneImport]:
    """Propose une action par matériau arrivant, sans rien modifier (M11).

    Défauts : AJOUTER si le nom est libre, RENOMMER sinon. Le remplacement
    n'est JAMAIS proposé par défaut.
    """
    noms_existants = {m.nom for m in existants}
    vus: set[str] = set()
    lignes: list[LigneImport] = []
    for materiau in arrivees:
        if materiau.nom in vus:
            etat = ETAT_DOUBLON
        elif materiau.nom in noms_existants:
            etat = ETAT_NOM_PRIS
        else:
            etat = ETAT_NOUVEAU
        vus.add(materiau.nom)
        lignes.append(LigneImport(materiau=materiau, etat=etat,
                                  action=actions_possibles(etat)[0]))
    return lignes


@dataclass
class ResultatImport:
    """Liste fusionnée et compte rendu d'un import (M11)."""

    materiaux: list[Materiau]
    ajoutes: list[str] = field(default_factory=list)       # noms finaux
    remplaces: list[str] = field(default_factory=list)
    renommes: list[tuple[str, str]] = field(default_factory=list)   # (avant, après)
    ignores: int = 0


def appliquer_import(existants: list[Materiau], lignes: list[LigneImport]) -> ResultatImport:
    """Fusionne les matériaux importés dans une COPIE de la liste existante (M11).

    La liste `existants` n'est pas modifiée. Les matériaux importés sont des
    copies indépendantes de ceux du plan. Rien n'est écrit : c'est l'appelant
    (l'éditeur) qui enregistre, si l'utilisateur le demande.

    Les noms finaux sont recalculés ici, dans l'ordre du plan, contre TOUS les
    noms déjà présents (existants et importés juste avant) : deux matériaux
    renommés depuis le même nom reçoivent « (importé) » et « (importé 2) ».

    Raises:
        ErreurMateriaux : action inconnue, remplacement d'un nom absent de la
            bibliothèque (ou déjà remplacé par cet import), ajout sous un nom
            déjà pris. Ces cas ne viennent que d'un appelant fautif : l'éditeur
            ne les propose pas.
    """
    import copy

    resultat = [copy.deepcopy(m) for m in existants]
    noms = {m.nom for m in resultat}
    noms_existants = {m.nom for m in existants}
    compte = ResultatImport(materiaux=resultat)
    remplaces_deja: set[str] = set()

    for ligne in lignes:
        if ligne.action not in ACTIONS_IMPORT:
            raise ErreurMateriaux(f"Action d'import inconnue : « {ligne.action} ».")
        if ligne.action == IMPORT_IGNORER:
            compte.ignores += 1
            continue
        arrivee = copy.deepcopy(ligne.materiau)
        if ligne.action == IMPORT_REMPLACER:
            if arrivee.nom not in noms_existants or arrivee.nom in remplaces_deja:
                raise ErreurMateriaux(
                    f"« {arrivee.nom} » : remplacement demandé, mais aucun matériau de "
                    "la bibliothèque ne porte ce nom (ou il a déjà été remplacé par "
                    "cet import)."
                )
            resultat[:] = [m for m in resultat if m.nom != arrivee.nom]
            resultat.append(arrivee)
            remplaces_deja.add(arrivee.nom)
            compte.remplaces.append(arrivee.nom)
            continue
        if ligne.action == IMPORT_RENOMMER:
            ancien = arrivee.nom
            arrivee.nom = nom_importe(ancien, noms)
            compte.renommes.append((ancien, arrivee.nom))
        elif arrivee.nom in noms:
            raise ErreurMateriaux(
                f"« {arrivee.nom} » : ce nom est déjà pris ; le matériau doit être "
                "renommé ou remplacer l'existant (M11)."
            )
        resultat.append(arrivee)
        noms.add(arrivee.nom)
        compte.ajoutes.append(arrivee.nom)

    resultat.sort(key=lambda m: m.nom.lower())
    return compte


def ajouter(materiaux: list[Materiau], nouveau: Materiau, ancien_nom: str = "") -> list[Materiau]:
    """Ajoute un matériau, ou remplace celui qui porte ce nom (ou `ancien_nom`).

    `ancien_nom` sert au renommage : l'entrée d'origine est retirée, pour ne
    pas laisser deux versions du même matériau sous deux noms.
    """
    retires = {nouveau.nom, ancien_nom} - {""}
    resultat = [m for m in materiaux if m.nom not in retires]
    resultat.append(nouveau)
    resultat.sort(key=lambda m: m.nom.lower())
    return resultat


def retirer(materiaux: list[Materiau], nom: str) -> list[Materiau]:
    """Retire le matériau portant ce nom. Sans effet s'il n'existe pas."""
    return [m for m in materiaux if m.nom != nom]


def controler_nom(nom: str) -> str:
    """Contrôle un nom de matériau. Retourne un motif de refus, vide si correct.

    Le nom devient le titre de la carte /MAT : il doit tenir sur une ligne et
    s'écrire en latin-1, l'encodage des `.rad` (F2 de rad_fichier).
    """
    if not nom.strip():
        return "Le nom du matériau est vide."
    if "\n" in nom or "\r" in nom:
        return "Le nom du matériau doit tenir sur une ligne."
    try:
        nom.encode("latin-1")
    except UnicodeEncodeError:
        return (
            "Le nom contient un caractère que les fichiers .rad ne peuvent pas "
            "contenir (encodage latin-1)."
        )
    return ""


# =============================================================================
# Identifiants
# =============================================================================

def ids_utilises(texte: str, mots_cles: tuple[str, ...], avec_type: bool) -> set[int]:
    """Identifiants numériques déjà pris dans un texte, pour certains mots-clés.

    `avec_type` : True pour /MAT/LAW2/12 (l'identifiant suit un sous-type),
    False pour /FUNCT/12. Recherche par expression régulière sur le texte
    entier, faite en C : appelée seulement à l'ouverture de la boîte
    d'insertion, jamais pendant la frappe (G4 de rad_gui).
    """
    if not mots_cles:
        return set()
    alternatives = "|".join(re.escape(m) for m in mots_cles)
    if avec_type:
        motif = rf"^/(?:{alternatives})/[A-Za-z0-9_]+/(\d+)"
    else:
        motif = rf"^/(?:{alternatives})/(\d+)"
    return {int(m.group(1)) for m in re.finditer(motif, texte, re.M | re.I)}


def premier_id_libre(utilises: set[int], a_partir_de: int = 1) -> int:
    """Plus petit identifiant supérieur au plus grand utilisé (ou `a_partir_de`).

    Au-dessus du maximum plutôt que dans un trou : un trou dans la
    numérotation est souvent volontaire (plages réservées par pièce).
    """
    return max([a_partir_de - 1, *utilises]) + 1


# =============================================================================
# Composition du bloc à insérer
# =============================================================================

@dataclass
class Insertion:
    """Résultat d'une composition : le texte et les identifiants attribués.

    `ids_courbes` : « nom » pour une courbe isolée, « nom[k] » (k à partir de
    1) pour la k-ième courbe d'un faisceau.
    """

    texte: str
    id_materiau: int
    ids_courbes: dict[str, int] = field(default_factory=dict)


@dataclass
class _Contexte:
    """Ce dont la composition d'une carte a besoin, regroupé pour la lisibilité."""

    schema: Schema
    catalogue: Catalogue
    materiau: Materiau
    unites: SystemeUnites
    inactifs: set[str]
    ids_courbes: dict[str, int]
    avec_commentaires: bool


def _carte(catalogue: Catalogue, famille: str, alias: str, quoi: str) -> Carte:
    """Retrouve une carte dans sa famille, ou lève une erreur qui la nomme.

    Repli (0.5) : si la famille ne donne rien, recherche par le nom interne de
    l'index (0.10 : VISC_PRONY s'y appelle ainsi depuis toujours, alors que son
    alias est VISC jusqu'à radioss2025), puis par alias seul. La
    famille d'une carte est le dossier de son .cfg dans l'index. Le repli est
    sans risque de valeur mal placée : une carte trouvée à tort n'aurait pas
    les champs attendus, et M4 refuserait alors la composition en les nommant.
    """
    carte = catalogue.par_famille_et_alias(famille, alias)
    if carte is None or not carte.gabarits:
        carte = catalogue.cartes.get(alias)
    if carte is None or not carte.gabarits:
        carte = catalogue.par_alias(alias)
    if carte is None or not carte.gabarits:
        raise ErreurMateriaux(
            f"{quoi} : la carte /{famille}/{alias} n'est pas décrite dans le "
            f"catalogue {catalogue.version}."
        )
    return carte


def choisir_gabarit(carte: Carte, reperes: tuple[str, ...]) -> Gabarit | None:
    """Gabarit à utiliser pour une ligne, ou None si aucun ne convient.

    Candidats : les gabarits qui contiennent TOUS les champs repères. Les
    gabarits identiques en format et en noms sont confondus.

    Quand plusieurs candidats restent, on retient le PLUS COMPLET, à une
    condition : chacun des autres doit en être un PRÉFIXE exact (mêmes champs,
    mêmes colonnes, dans le même ordre). C'est le cas de la masse volumique
    (« RHO_I » seul ou « RHO_I RHO_O ») et de la ligne de vitesse de LAW2
    (Zerilli sans Chard, Johnson-Cook avec) : les colonnes communes sont les
    mêmes, et les champs supplémentaires restent blancs, donc à leur défaut.

    Sinon, ErreurMateriaux : choisir entre deux mises en page incompatibles
    serait une supposition sur les colonnes. Il faut alors préciser les repères
    dans le schéma. (Une première version retenait le PLUS COURT : elle
    choisissait la ligne thermique de Zerilli pour Johnson-Cook, où T_r
    n'existe pas. Relevé sur le vrai catalogue radioss2026.)
    """
    voulus = set(reperes)
    candidats: dict[tuple[str, tuple[str, ...]], Gabarit] = {}
    for gabarit in carte.gabarits:
        noms = tuple(c.nom for c in gabarit.champs)
        if voulus <= set(noms):
            candidats.setdefault((gabarit.format, noms), gabarit)
    if not candidats:
        return None

    tries = sorted(candidats.values(), key=lambda g: len(g.champs), reverse=True)
    complet = tries[0]
    signature = [(c.nom, c.debut, c.largeur) for c in complet.champs]
    for autre in tries[1:]:
        propre = [(c.nom, c.debut, c.largeur) for c in autre.champs]
        if propre != signature[:len(propre)]:
            nom_carte = carte.alias[0] if carte.alias else carte.cle
            raise ErreurMateriaux(
                f"Ligne {', '.join(reperes)} de {nom_carte} : mises en page "
                f"incompatibles ({complet.format} / {autre.format}). Préciser "
                "les repères dans le schéma."
            )
    return complet


def _vers_deck(ctx: _Contexte, valeur: float, unite_schema: str) -> float:
    """Convertit une valeur exprimée dans une unité du schéma vers le deck."""
    unite = ctx.schema.unites[unite_schema]
    return convertir(valeur, unite.facteur, unite.exposants, ctx.unites)


def _texte_parametre(ctx: _Contexte, source: str, champ: Champ) -> str:
    """Valeur d'un paramètre (× facteur éventuel), convertie et formatée."""
    facteur, parametre = decomposer_source(source)
    stockee = ctx.materiau.valeurs.get(parametre)
    if stockee is None:
        return ""
    nombre = valeur_convertie(ctx.schema, parametre, stockee)
    motif = controler_valeur(ctx.schema, parametre, nombre)
    if motif:
        raise ErreurMateriaux(f"{ctx.materiau.nom} : {motif}")
    dans_le_deck = _vers_deck(ctx, facteur * nombre, ctx.schema.parametres[parametre].unite)
    return formater_nombre(dans_le_deck, champ.type, champ.largeur, champ.etiquette or champ.nom)


def _source_renseignee(materiau: Materiau, source: str, inactifs: set[str]) -> bool:
    """Vrai si la source d'un champ produira une valeur non blanche.

    Une source par ligne (@courbe, @colonne…) est comptée comme renseignée :
    c'est le terme de chaque ligne qui décidera, voir `_texte_de_terme`.
    """
    if source == "@nom" or source.startswith("=") or _source_de_ligne(source):
        return True
    element = _element_de_source(source)
    if element in inactifs:
        return False
    return _renseigne(materiau, element)


def _texte_de_terme(ctx: _Contexte, source: str, champ: Champ,
                    nom_serie: str, rang: int) -> str:
    """Texte d'un champ « @colonne:c » ou « @inverse:c » pour le terme `rang`.

    Vide si la colonne est vide pour ce terme (colonne facultative, M9). Pour
    un inverse, la valeur est d'abord convertie dans les unités du deck, PUIS
    inversée : 1e-5 s en ms donne 0,01 ms, dont l'inverse 100 ms^-1 est bien
    1e5 s^-1 exprimé dans le deck.
    """
    genre, nom_colonne = _SOURCE_PAR_TERME.fullmatch(source).groups()
    spec = ctx.schema.series[nom_serie]
    colonne = spec.colonne(nom_colonne)
    terme = ctx.materiau.series[nom_serie][rang - 1]
    stockee = terme.get(nom_colonne)
    if stockee is None:
        return ""
    quoi = f"« {spec.libelle} », terme {rang}, {colonne.libelle}"
    dans_le_deck = _vers_deck(ctx, _vers_unite(ctx.schema, stockee, colonne.unite, quoi),
                              colonne.unite)
    if genre == "inverse":
        if dans_le_deck == 0:
            raise ErreurMateriaux(
                f"{ctx.materiau.nom} : {quoi} vaut zéro, son inverse n'existe pas."
            )
        dans_le_deck = 1.0 / dans_le_deck
    return formater_nombre(dans_le_deck, champ.type, champ.largeur,
                           champ.etiquette or champ.nom)


def _texte_source(ctx: _Contexte, source: str, champ: Champ,
                  element: tuple[str, int] | None = None) -> str:
    """Texte d'un champ selon sa source (voir SOURCES en tête de module).

    `element` n'est fourni que dans une ligne répétée : (nom du faisceau ou de
    la série, rang de la courbe ou du terme, à partir de 1).
    """
    if _source_de_ligne(source):
        if element is None:                      # écarté à la validation (M5)
            raise ErreurMateriaux(f"« {source} » hors d'une ligne répétée.")
        nom, rang = element
        if source == "@courbe":
            return str(ctx.ids_courbes[f"{nom}[{rang}]"])
        if source == "@indice":
            spec = ctx.schema.faisceaux[nom]
            indexee = ctx.materiau.faisceaux[nom][rang - 1]
            indice = _vers_unite(ctx.schema, indexee.indice, spec.unite_indice,
                                 f"indice {rang} de « {spec.libelle} »")
            return formater_nombre(_vers_deck(ctx, indice, spec.unite_indice),
                                   champ.type, champ.largeur, champ.etiquette or champ.nom)
        return _texte_de_terme(ctx, source, champ, nom, rang)
    if source == "@nom":
        return ctx.materiau.nom
    if source.startswith("="):
        return source[1:]
    if source.startswith("@courbe:"):
        return str(ctx.ids_courbes[source[8:]])
    if source.startswith("@nombre:"):
        nom = source[8:]
        nombre = len(ctx.materiau.faisceaux.get(nom, [])) or len(ctx.materiau.series.get(nom, []))
        return str(nombre)
    return _texte_parametre(ctx, source, champ)


def _nombre_d_elements(materiau: Materiau, nom: str) -> int:
    """Nombre de courbes d'un faisceau ou de termes d'une série (0 si absent)."""
    return len(materiau.faisceaux.get(nom, [])) or len(materiau.series.get(nom, []))


def _lignes_de_liste(ctx: _Contexte, liste: ListeCellules, spec: SpecListe) -> list[LigneProposee]:
    """Lignes d'une liste de cellules : une valeur par courbe ou par terme.

    Les valeurs sont rangées `liste.par_ligne` par ligne, comme le lit le
    starter (C10). Toutes les lignes partagent le commentaire du .cfg, que
    `composer` n'écrit qu'une fois.
    """
    valeurs: list[str] = []
    if spec.serie:
        serie = ctx.schema.series[spec.serie]
        colonne = serie.colonne(spec.colonne)
        for rang, terme in enumerate(ctx.materiau.series[spec.serie], start=1):
            stockee = terme.get(spec.colonne)
            if stockee is None:
                valeurs.append("")                       # M9 : colonne facultative
                continue
            quoi = f"« {serie.libelle} », terme {rang}, {colonne.libelle}"
            valeurs.append(formater_nombre(
                _vers_deck(ctx, _vers_unite(ctx.schema, stockee, colonne.unite, quoi),
                           colonne.unite),
                liste.champ.type, liste.champ.largeur, f"{liste.nom}_{rang}",
            ))
    else:
        courbes = ctx.materiau.faisceaux[spec.faisceau]
        faisceau = ctx.schema.faisceaux[spec.faisceau]
        for rang, courbe in enumerate(courbes, start=1):
            if spec.contenu == "identifiants":
                valeurs.append(str(ctx.ids_courbes[f"{spec.faisceau}[{rang}]"]))
            elif spec.contenu == "indices":
                indice = _vers_unite(ctx.schema, courbe.indice, faisceau.unite_indice,
                                     f"indice {rang} de « {faisceau.libelle} »")
                valeurs.append(formater_nombre(
                    _vers_deck(ctx, indice, faisceau.unite_indice),
                    liste.champ.type, liste.champ.largeur, f"{liste.nom}_{rang}",
                ))
            else:
                valeurs.append("")

    lignes: list[LigneProposee] = []
    for debut in range(0, len(valeurs), liste.par_ligne):
        morceau = valeurs[debut:debut + liste.par_ligne]
        champs = tuple(
            Champ(nom=f"{liste.nom}_{debut + i + 1}", type=liste.champ.type,
                  debut=i * liste.champ.largeur, largeur=liste.champ.largeur,
                  a_gauche=liste.champ.a_gauche)
            for i in range(len(morceau))
        )
        gabarit = Gabarit(format=f"CELL_LIST {liste.nom}", champs=champs,
                          commentaire=liste.commentaire)
        lignes.append(LigneProposee(gabarit=gabarit, valeurs=tuple(morceau)))
    return lignes


def _composer_modele(ctx: _Contexte, modele: Modele, id_objet: int) -> str:
    """Compose une carte /MAT, /VISC ou /FAIL selon le schéma : lignes, puis listes."""
    carte = _carte(ctx.catalogue, modele.famille, modele.alias, modele.libelle)
    lignes: list[LigneProposee] = []

    for spec in modele.lignes:
        gabarit = None
        for variante in spec.reperes:
            gabarit = choisir_gabarit(carte, variante)
            if gabarit is not None:
                break

        # Sources renseignées pour cette ligne, indépendamment du gabarit : il
        # faut les connaître pour décider si une ligne facultative absente est
        # un problème.
        remplies = {
            champ: source for champ, source in spec.valeurs.items()
            if _source_renseignee(ctx.materiau, source, ctx.inactifs)
        }
        # Une ligne répétée sur un élément vide n'est écrite aucune fois
        # (CARD_LIST de compteur nul) : elle n'a pas à exister dans la version.
        nombre = _nombre_d_elements(ctx.materiau, spec.repetee) if spec.repetee else 0
        if spec.repetee and (nombre == 0 or spec.repetee in ctx.inactifs):
            continue

        if gabarit is None:
            if spec.facultative and not remplies:
                continue
            raise ErreurMateriaux(
                f"{modele.libelle} : la ligne {spec.libelle} n'existe pas "
                f"dans la description {ctx.catalogue.version} de /{modele.famille}/"
                f"{modele.alias}."
            )

        par_nom = {c.nom: c for c in gabarit.champs}
        # M4 : un champ à remplir absent de cette version -> refus nommé.
        for champ_cfg, source in remplies.items():
            if champ_cfg not in par_nom:
                element = _element_de_source(source)
                quoi = ctx.schema.libelle(element) if element else source
                raise ErreurMateriaux(
                    f"{modele.libelle} : le champ {champ_cfg} (« {quoi} ») n'existe pas "
                    f"dans la version {ctx.catalogue.version} de RADIOSS. Vider cette "
                    "valeur, ou changer de version (/BEGIN du fichier, rad_config.ini)."
                )

        if spec.repetee:
            # Une ligne par courbe du faisceau ou par terme de la série (0.4,
            # 0.5). Toutes partagent le même gabarit, donc le même
            # commentaire, que `composer` n'écrit qu'une fois.
            for rang in range(1, nombre + 1):
                lignes.append(LigneProposee(gabarit=gabarit, valeurs=tuple(
                    _texte_source(ctx, remplies[c.nom], c, (spec.repetee, rang))
                    if c.nom in remplies else ""
                    for c in gabarit.champs
                )))
            continue

        valeurs = tuple(
            _texte_source(ctx, remplies[c.nom], c) if c.nom in remplies else ""
            for c in gabarit.champs
        )
        lignes.append(LigneProposee(gabarit=gabarit, valeurs=valeurs))

    # Listes de cellules, écrites après les lignes, dans l'ordre du schéma.
    listes_cfg = {l.nom: l for l in carte.listes}
    for spec in modele.listes:
        if spec.source in ctx.inactifs or not _renseigne(ctx.materiau, spec.source):
            continue
        liste = listes_cfg.get(spec.champ)
        if liste is None:
            raise ErreurMateriaux(
                f"{modele.libelle} : la liste {spec.champ} n'est pas décrite dans "
                f"la version {ctx.catalogue.version} de /{modele.famille}/{modele.alias}."
            )
        lignes.extend(_lignes_de_liste(ctx, liste, spec))

    return composer(modele.entete.format(id=id_objet), lignes, ctx.avec_commentaires)


def _gabarits_fonction(ctx: _Contexte, quoi: str) -> tuple[Gabarit, Gabarit, tuple[Champ, ...]]:
    """Gabarit de titre et gabarit de point d'une /FUNCT, vérifiés contre le .cfg."""
    schema, catalogue = ctx.schema, ctx.catalogue
    carte = _carte(catalogue, schema.fonction.famille, schema.fonction.alias, quoi)
    gabarit_titre = choisir_gabarit(carte, ("TITLE",))
    point_cfg = next(
        (g for g in carte.gabarits
         if g.champs and g.champs[0].nom.startswith("CELL_PAIR")), None
    )
    if gabarit_titre is None or point_cfg is None:
        raise ErreurMateriaux(
            "La description de /FUNCT ne contient pas la ligne de titre ou la "
            f"ligne de points attendues (catalogue {catalogue.version})."
        )
    champs_point = analyser_format(schema.fonction.format_point)
    if champs_point is None or len(champs_point) != 2 or any(
        c.largeur != point_cfg.champs[0].largeur for c in champs_point
    ):
        raise ErreurMateriaux(
            f"[fonction] format_point « {schema.fonction.format_point} » ne "
            f"correspond pas au .cfg ({point_cfg.format} par valeur)."
        )
    gabarit_point = Gabarit(
        format=schema.fonction.format_point,
        champs=nommer_champs(champs_point, ["X", "Y"], point_cfg.commentaire),
        commentaire=point_cfg.commentaire,
    )
    return gabarit_titre, gabarit_point, champs_point


def _facteur_axe(ctx: _Contexte, unite_stockee: str, unite_schema: str, quoi: str) -> float:
    """Facteur multiplicatif d'un axe de courbe, de l'unité stockée vers le deck."""
    source = ctx.schema.unites.get(unite_stockee)
    cible = ctx.schema.unites[unite_schema]
    if source is None or source.dimension != cible.dimension:
        raise ErreurMateriaux(
            f"{ctx.materiau.nom} : {quoi} enregistrée en « {unite_stockee} », "
            f"incompatible avec « {unite_schema} »."
        )
    return convertir(1.0, source.facteur, source.exposants, ctx.unites)


def _texte_fonction(
    ctx: _Contexte, identifiant: int, titre: str, points: list[tuple[float, float]],
    fx: float, fy: float, quoi: str,
) -> str:
    """Compose une /FUNCT à partir de points déjà contrôlés."""
    gabarit_titre, gabarit_point, champs = _gabarits_fonction(ctx, quoi)
    lignes = [LigneProposee(gabarit=gabarit_titre, valeurs=(titre,))]
    for x, y in points:
        lignes.append(LigneProposee(
            gabarit=gabarit_point,
            valeurs=(
                formater_nombre(x * fx, "reel", champs[0].largeur, "X"),
                formater_nombre(y * fy, "reel", champs[1].largeur, "Y"),
            ),
        ))
    return composer(ctx.schema.fonction.entete.format(id=identifiant), lignes,
                    ctx.avec_commentaires)


def _composer_courbe(ctx: _Contexte, nom_courbe: str, identifiant: int) -> str:
    """Compose la /FUNCT d'une courbe isolée."""
    spec = ctx.schema.courbes[nom_courbe]
    courbe = ctx.materiau.courbes[nom_courbe]
    motif = controler_points(courbe.points, spec.libelle)
    if motif:
        raise ErreurMateriaux(f"{ctx.materiau.nom} : {motif}")
    quoi = f"Courbe « {spec.libelle} »"
    fx = _facteur_axe(ctx, courbe.unite_x, spec.unite_x, quoi)
    fy = _facteur_axe(ctx, courbe.unite_y, spec.unite_y, quoi)
    titre = ctx.schema.fonction.titre.format(materiau=ctx.materiau.nom, courbe=nom_courbe)
    return _texte_fonction(ctx, identifiant, titre, courbe.points, fx, fy, quoi)


def _controler_faisceau(ctx: _Contexte, nom: str) -> None:
    """Contrôles d'un faisceau avant composition (M7)."""
    spec = ctx.schema.faisceaux[nom]
    courbes = ctx.materiau.faisceaux[nom]
    if len(courbes) > spec.nombre_max:
        raise ErreurMateriaux(
            f"{ctx.materiau.nom} : « {spec.libelle} » a {len(courbes)} courbes, "
            f"{spec.nombre_max} au plus."
        )
    indices = [
        _vers_unite(ctx.schema, c.indice, spec.unite_indice, f"indice de « {spec.libelle} »")
        for c in courbes
    ]
    for rang, indice in enumerate(indices, start=1):
        if not math.isfinite(indice):
            raise ErreurMateriaux(f"{ctx.materiau.nom} : « {spec.libelle} » : indice non fini (courbe {rang}).")
    for rang, (a, b) in enumerate(zip(indices, indices[1:]), start=2):
        if b <= a:
            raise ErreurMateriaux(
                f"{ctx.materiau.nom} : les {spec.libelle_indice.lower()}s de "
                f"« {spec.libelle} » doivent être strictement croissantes "
                f"(courbe {rang} : {b:g} après {a:g})."
            )
    for rang, courbe in enumerate(courbes, start=1):
        motif = controler_points(courbe.points, f"{spec.libelle}, courbe {rang}")
        if motif:
            raise ErreurMateriaux(f"{ctx.materiau.nom} : {motif}")


def _composer_faisceau(ctx: _Contexte, nom: str) -> list[str]:
    """Compose les /FUNCT d'un faisceau, une par courbe."""
    spec = ctx.schema.faisceaux[nom]
    blocs: list[str] = []
    for rang, courbe in enumerate(ctx.materiau.faisceaux[nom], start=1):
        quoi = f"« {spec.libelle} », courbe {rang}"
        fx = _facteur_axe(ctx, courbe.unite_x, spec.unite_x, quoi)
        fy = _facteur_axe(ctx, courbe.unite_y, spec.unite_y, quoi)
        indice = _vers_unite(ctx.schema, courbe.indice, spec.unite_indice, quoi)
        etiquette = f"{nom} {indice:g} {spec.unite_indice}"
        titre = ctx.schema.fonction.titre.format(materiau=ctx.materiau.nom, courbe=etiquette)
        blocs.append(_texte_fonction(ctx, ctx.ids_courbes[f"{nom}[{rang}]"], titre,
                                     courbe.points, fx, fy, quoi))
    return blocs


def _modele_additionnel(schema: Schema, nom: str, genre: str, nom_loi: str,
                        libelle_loi: str, quoi: str) -> Modele:
    """Rupture ou viscosité demandée, vérifiée contre la loi choisie (M10)."""
    modele = schema.modeles.get(nom)
    if modele is None or modele.genre != genre:
        raise ErreurMateriaux(f"{quoi} « {nom} » inconnu(e).")
    if nom_loi not in modele.lois_compatibles:
        raise ErreurMateriaux(
            f"{modele.libelle} ne s'applique pas à la loi « {libelle_loi} »."
        )
    return modele


def composer_insertion(
    schema: Schema,
    catalogue: Catalogue,
    materiau: Materiau,
    nom_loi: str,
    unites: SystemeUnites,
    id_materiau: int,
    nom_rupture: str = "",
    options_actives: frozenset[str] = frozenset(),
    id_premiere_courbe: int = 1,
    avec_commentaires: bool = True,
    nom_viscosite: str = "",
) -> Insertion:
    """Compose le bloc complet : /MAT, /VISC et /FAIL éventuels, puis les /FUNCT.

    `options_actives` contient des noms « modele.option » (par exemple
    « biquad.echelle »). Une option inactive laisse ses champs blancs et ne
    génère pas sa courbe.

    `nom_viscosite` (0.5) : /VISC/PRONY ou /VISC/LPRONY, écrite juste après le
    /MAT, avec le même identifiant (M10).

    Les courbes reçoivent des identifiants consécutifs à partir de
    `id_premiere_courbe` : d'abord les faisceaux, puis les courbes isolées,
    dans l'ordre où les modèles les citent.

    Lève ErreurMateriaux (ou une ErreurRadEdit d'un module appelé) si la
    composition ne peut pas être faite exactement : paramètre obligatoire
    manquant, critère ou viscosité incompatible avec la loi, champ absent de
    la version, valeur trop longue pour son champ, courbe ou série invalide
    (M7, M9).
    """
    erreur_nom = controler_nom(materiau.nom)
    if erreur_nom:
        raise ErreurMateriaux(erreur_nom)
    if id_materiau <= 0:
        raise ErreurMateriaux("L'identifiant du matériau doit être un entier positif.")

    loi = schema.modeles.get(nom_loi)
    if loi is None or loi.genre != "loi":
        raise ErreurMateriaux(f"Loi « {nom_loi} » inconnue du schéma.")
    if materiau.type and materiau.type not in loi.types:
        # M8 : un matériau garde les valeurs des autres types, mais la loi qui
        # les lirait n'est pas la sienne.
        raise ErreurMateriaux(
            f"{materiau.nom} est de type « {schema.types[materiau.type].libelle} » ; "
            f"la loi « {loi.libelle} » ne s'applique pas à ce type."
        )
    # Ordre d'écriture : /MAT, /VISC (qui le complète), /FAIL.
    modeles = [loi]
    if nom_viscosite:
        modeles.append(_modele_additionnel(schema, nom_viscosite, "viscosite", nom_loi,
                                           loi.libelle, "Viscosité"))
    if nom_rupture:
        modeles.append(_modele_additionnel(schema, nom_rupture, "rupture", nom_loi,
                                           loi.libelle, "Critère de rupture"))

    # Éléments inactifs : ceux des options non cochées, ou cochées mais non
    # disponibles (refus explicite dans ce second cas).
    inactifs: set[str] = set()
    for modele in modeles:
        absents = manquants(schema, materiau, modele)
        if absents:
            raise ErreurMateriaux(
                f"{materiau.nom} — {modele.libelle} : éléments obligatoires non "
                f"renseignés : {', '.join(absents)}."
            )
        refuses = controler_modele(schema, materiau, modele)                 # M13
        if refuses:
            raise ErreurMateriaux(
                f"{materiau.nom} — {modele.libelle} : " + " ; ".join(refuses) + ".")
        for option in modele.options:
            active = f"{modele.nom}.{option.nom}" in options_actives
            if active and not option_disponible(materiau, option):
                raise ErreurMateriaux(
                    f"{materiau.nom} : l'option « {option.libelle} » est demandée mais "
                    "ses éléments obligatoires ne sont pas renseignés."
                )
            if not active:
                inactifs.update(option.elements)

    ctx = _Contexte(schema, catalogue, materiau, unites, inactifs, {}, avec_commentaires)

    # Identifiants : faisceaux d'abord, puis courbes isolées. Les séries n'ont
    # pas de /FUNCT, mais sont contrôlées ici, avant toute composition (M9).
    faisceaux: list[str] = []
    courbes: list[str] = []
    for modele in modeles:
        for nom in modele.faisceaux_et_series():
            if nom in inactifs or not _renseigne(materiau, nom):
                continue
            if nom in schema.series:
                motif = controler_serie(schema.series[nom], materiau.series[nom])
                if motif:
                    raise ErreurMateriaux(f"{materiau.nom} : {motif}")
            elif nom not in faisceaux:
                faisceaux.append(nom)
        courbes += [c for c in modele.courbes()
                    if c not in courbes and c not in inactifs and _renseigne(materiau, c)]
    for nom in faisceaux:
        _controler_faisceau(ctx, nom)
    prochain = id_premiere_courbe
    for nom in faisceaux:
        for rang in range(1, len(materiau.faisceaux[nom]) + 1):
            ctx.ids_courbes[f"{nom}[{rang}]"] = prochain
            prochain += 1
    for nom in courbes:
        ctx.ids_courbes[nom] = prochain
        prochain += 1

    blocs = [_composer_modele(ctx, modele, id_materiau) for modele in modeles]
    for nom in faisceaux:
        blocs.extend(_composer_faisceau(ctx, nom))
    for nom in courbes:
        blocs.append(_composer_courbe(ctx, nom, ctx.ids_courbes[nom]))

    return Insertion(texte="\n".join(blocs), id_materiau=id_materiau,
                     ids_courbes=dict(ctx.ids_courbes))


def conflits_d_identifiants(schema: Schema, texte: str, insertion: Insertion) -> str:
    """Vérifie que les identifiants attribués sont libres dans le deck.

    Retourne un message décrivant les conflits, vide s'il n'y en a pas. Un
    identifiant en double est refusé par le starter, mais le message du starter
    ne dit pas quelle insertion l'a causé : on le dit avant.
    """
    messages: list[str] = []
    if insertion.id_materiau in ids_utilises(texte, ("MAT",), avec_type=True):
        messages.append(f"le matériau {insertion.id_materiau} existe déjà")
    pris = ids_utilises(texte, schema.fonction.mots_cles_ids, avec_type=False)
    doublons = sorted(set(insertion.ids_courbes.values()) & pris)
    for identifiant in doublons:
        messages.append(f"la fonction {identifiant} existe déjà")
    return " ; ".join(messages)
