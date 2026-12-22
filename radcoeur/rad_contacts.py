"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Bibliothèque de contacts de RadEdit. Une « recette » de contact décrit un
groupe de cartes que l'on réinsère souvent : par exemple, pour un impact
balistique, trois /INTER/TYPE19 (projectile-cible, auto-contact projectile,
auto-contact cible) et les /SURF dont elles ont besoin.

Une recette ne contient AUCUNE pièce ni aucun identifiant réel. Elle contient :
  - des RÔLES (« projectile », « cible ») : à l'insertion, chaque rôle reçoit
    une ou plusieurs pièces (/PART) du deck ;
  - des GROUPES : une surface ou un groupe de nœuds par couple (rôle, mot-clé),
    par exemple (projectile, /SURF/PART/EXT) ;
  - des PARAMÈTRES nommés, avec une unité et une valeur par défaut, partagés
    entre les interfaces (un même frottement pour les trois TYPE19) ;
  - des INTERFACES : pour chaque ligne de la carte /INTER, la SOURCE de chaque
    champ (vide, valeur fixe, paramètre, identifiant d'un groupe, titre).

Ce module fait six choses, toutes sans Qt et sans écrire de `.rad` :
  1. contrôler une recette (structure, puis concordance avec le catalogue) ;
  2. lire et écrire `rad_contacts.json` ;
  3. RECENSER, dans le texte d'un deck, les pièces et les identifiants déjà
     pris par famille (/SURF, /GRNOD, /INTER) ;
  4. ATTRIBUER des identifiants libres à partir des bases de rad_config.ini ;
  5. COMPOSER le texte à insérer ;
  6. ÉCHANGER des recettes avec un autre fichier : exporter une sélection,
     lire un fichier à importer, et fusionner ses recettes dans une liste
     existante sans rien écraser par défaut (0.2).

La première livraison (0.1) se sert de 1 à 5 pour l'éditeur de recettes et
son aperçu. La 0.2 ajoute 6 pour l'import et l'export de l'éditeur. La 0.3
sert l'assistant d'insertion (3, 4 et 5) : recensement en une passe (K9) et
contrôle de l'affectation des pièces (K11).

FORMAT DES FICHIERS D'ÉCHANGE (0.2)
-----------------------------------
Un fichier d'échange a EXACTEMENT le format de `rad_contacts.json` : un objet
{"format": 1, "contacts": [...]}. Un export d'une seule recette, et la
bibliothèque elle-même, s'importent donc de la même façon. Le format est décrit
en détail, avec un exemple complet, dans `rad_contacts_format.md` : c'est ce
document qu'il faut lire pour écrire une recette à la main ou la faire écrire
par une autre application.

POURQUOI UN SEUL FICHIER DE DONNÉES (et pas un schéma TOML + un JSON)
---------------------------------------------------------------------
La bibliothèque de matériaux sépare des RÈGLES écrites à la main (TOML) et des
DONNÉES écrites par la machine (JSON). Ici, les recettes SONT les règles, et
c'est l'utilisateur qui les écrit, avec l'éditeur de contacts : un seul
fichier, écrit par la machine, suffit. La seule règle partagée est la table des
UNITÉS, lue dans le schéma des matériaux pour ne pas en tenir deux (voir
`rad_materiaux_lois.toml`, sections [dimensions] et [unites]).

POURQUOI LES PIÈCES SONT LUES DANS LE TEXTE, ET PAS VIA LE CATALOGUE
--------------------------------------------------------------------
L'index radioss2026 déclare /PART (COMPONENT) sans fichier de description :
le catalogue ne connaît pas ses colonnes. On lit donc seulement ce qui ne
dépend d'aucune colonne : l'identifiant (dernier segment du mot-clé) et la
ligne de titre (la première ligne non commentée qui suit, prise en entier).

SOURCES D'UN CHAMP D'INTERFACE (LigneContact.sources)
-----------------------------------------------------
    ""                      vide : RADIOSS applique sa valeur par défaut (S3)
    "=4"                    valeur fixe, écrite telle quelle — champs ENTIERS
                            seulement (K3)
    "@parametre:frottement" paramètre de la recette, converti dans les unités
                            du deck
    "@groupe:<nom>"         identifiant attribué au groupe <nom>
    "@titre"                titre généré pour la carte

PLACE DANS L'ARCHITECTURE
-------------------------
Depuis le chantier R (2026-12-18), ce module vit dans le paquet commun
`radcoeur/`, à la racine de SimulHub. Il est importé par RadEdit
(outils/RadEdit, statut Legacy) et par SimulHub. Les imports entre modules du
paquet sont relatifs (`from .rad_cartes import ...`). Règles du paquet :
radcoeur/__init__.py (RC1–RC4).

    rad_cartes.py       description du langage, lue dans les .cfg
    rad_deck.py         résolution d'un mot-clé en carte (chercher_carte)
    rad_unites.py       conversion vers les unités du deck
    rad_insertion.py    mise en colonnes d'une ligne, composition d'une carte
    rad_contacts.py <-- CE MODULE : recettes, recensement, identifiants,
                        échange avec d'autres fichiers
    rad_contacts_types.toml   types de contact courants (K17)
    rad_gui_contacts.py éditeur de recettes (interface), import et export,
                        assistant d'insertion (0.3)
    rad_gui.py          fenêtre principale, menu Carte

INVARIANTS
----------
  K1  (réécrit en 0.2) Ce module écrit `rad_contacts.json` et, sur commande
      explicite de l'utilisateur, un FICHIER D'EXPORT dont l'utilisateur a
      choisi le chemin. Toute écriture est atomique (fichier temporaire puis
      os.replace dans le même dossier). Un export refuse d'écrire sur
      `rad_contacts.json` lui-même : un export mal dirigé remplacerait la
      bibliothèque par un extrait. Le module n'ouvre aucun `.rad` (le texte du
      deck lui est passé par l'appelant) et n'importe pas Qt.
  K2  UNE LIGNE DE RECETTE EST IDENTIFIÉE PAR SON FORMAT **ET** LES NOMS DE
      SES CHAMPS. Le format seul ne suffit pas : dans /INTER/TYPE19 radioss2026,
      la ligne Stfac/Fric/Gapmin/Tstart/Tstop et la ligne C1..C5 ont le même
      format « %20lg » × 5. Une recette dont une ligne ne correspond plus à
      aucun gabarit du catalogue courant n'est JAMAIS composée : les valeurs
      iraient dans les mauvaises colonnes (même principe que V3 des favoris).
  K3  AUCUN RÉEL ÉCRIT SANS UNITÉ. Un champ réel ne reçoit qu'un paramètre,
      qui porte une unité (« - » pour une grandeur sans dimension), jamais une
      valeur fixe. Une valeur fixe est écrite telle quelle : un gap « 0.5 »
      pensé en millimètres, écrit dans un deck en mètres, donnerait un calcul
      faux qui tourne. Les valeurs fixes sont réservées aux champs entiers
      (indicateurs Istf, Igap, Idel…).
  K4  UNE BIBLIOTHÈQUE ILLISIBLE NE BLOQUE PAS RADEDIT ET N'EST JAMAIS ÉCRASÉE.
      Fichier illisible : bibliothèque vide en LECTURE SEULE, l'enregistrement
      est refusé tant que le fichier n'est pas réparé ou déplacé. Recette
      illisible dans un fichier lisible : conservée BRUTE et réécrite telle
      quelle à l'enregistrement.
  K5  IDENTIFIANTS : le PREMIER identifiant libre STRICTEMENT supérieur à la
      base de rad_config.ini, en sautant ceux déjà pris dans le deck (toutes
      variantes d'une famille : /SURF/PART/EXT et /SURF/SEG partagent la même
      numérotation) et ceux déjà attribués dans la même insertion.
      Différence voulue avec rad_materiaux (qui prend le maximum + 1) : c'est
      la convention de l'utilisateur pour ses cartes de contact (surfaces à
      partir de 101, groupes de nœuds de 1001, interfaces de 201).
  K6  UN GROUPE PAR COUPLE (rôle, mot-clé). Il est créé une fois et réutilisé
      par toutes les interfaces de la recette qui le citent. Deux groupes de
      même couple sont refusés.
  K7  L'IDENTIFIANT EST LE DERNIER SEGMENT DU MOT-CLÉ. C'est la forme des
      en-têtes HEADER des .cfg (« /SURF/%-s/EXT/%d », « /INTER/TYPE19/%d »).
      Un mot-clé de recette s'écrit donc SANS identifiant.
  K8  RIEN N'EST COMPOSÉ S'IL MANQUE QUELQUE CHOSE : rôle sans pièce, groupe
      sans identifiant, recette en défaut (K2), valeur trop longue pour son
      champ (S1, U5). Le message nomme la carte et le champ.
  K9  LE RECENSEMENT EST UNE SEULE PASSE sur le texte entier, faite en C :
      la recherche du motif littéral « \n/ » repère les lignes de mot-clé, et
      les motifs de familles ne sont appliqués qu'à ces lignes (quelques
      dizaines). (0.3) Un motif ancré « ^ » en mode MULTILINE teste chaque
      début de ligne : 0,65 s par famille sur un deck de 110 Mo, contre
      0,06 s en tout pour la recherche littérale. Appelée à l'ouverture de
      l'assistant ou de l'aperçu, jamais pendant la frappe (G4 de rad_gui).
  K10 (0.2) L'IMPORT N'ÉCRASE RIEN PAR DÉFAUT ET NE MODIFIE PAS SA SOURCE.
      Le fichier importé est seulement LU. Une recette dont le nom est déjà
      pris est RENOMMÉE (« nom (importé) ») sauf si l'utilisateur a demandé
      explicitement de remplacer l'existante ; deux recettes de même nom dans
      le fichier importé sont distinguées de la même façon. Une recette en
      défaut (problemes() non vide) est importée quand même : elle se
      corrige dans l'éditeur (E4 de rad_gui_contacts), elle ne se perd pas.
  K11 (0.3) UNE PIÈCE N'APPARAÎT QU'UNE FOIS DANS UNE AFFECTATION : ni deux
      fois dans un rôle, ni dans deux rôles. Une même pièce côté projectile et
      côté cible mettrait ses segments des deux côtés de l'interface
      d'impact, et le starter ne le signalerait probablement pas. La
      composition est refusée en nommant la pièce et les rôles.
  K13 (0.5, M6) UN GROUPE PEUT DÉJÀ EXISTER DANS LE DECK. Un groupe cité dans
      `Affectation.existants` n'est pas composé : l'interface reçoit le numéro
      d'une carte déjà écrite (surface de faces, groupe de nœuds ou de solides
      d'une sélection). L'appelant garantit que la carte existe et qu'elle est
      de la même famille. Sans `existants`, rien ne change (RadEdit Legacy).
  K14 (0.5, M6) `proposer_recette` lit les colonnes du catalogue, jamais une
      table de types /INTER écrite ici : un en-tête illisible est refusé.
      (0.6) Une carte dont les colonnes se lisent mais dont l'usage documenté
      est autre (fluide, coques, ellipsoïde) est refusée avec son motif, donné
      par [hors_modele] de rad_contacts_types.toml.
      (0.6) Une seule colonne de surface remplie suffit pour un auto-contact.
  K15 (0.6, M6) UNE LIGNE FACULTATIVE N'EST ÉCRITE QUE SI SA CONDITION EST
      REMPLIE (C12 de rad_cartes). Écrite vide, elle prendrait la place de la
      suivante et décalerait toute la fin de la carte : /INTER/TYPE19 lirait
      Stfac, Fric et Gapmin dans la ligne « node_ID1 node_ID2 ». Une recette
      peut donc garder toutes les lignes du catalogue. À l'inverse, une ligne
      attendue mais absente de la recette est écrite BLANCHE (défauts de
      RADIOSS). Une ligne remplie dont l'option est inactive est refusée.
  K16 (0.6, M6) UN GROUPE VA DANS UNE COLONNE DE SA FAMILLE. L'en-tête du .cfg
      dit ce qu'elle attend (surf_ID, grnd_ID, grbrc_ID). Une surface dans
      « node_ID1 » ou « grnd_IDs » est refusée. Un en-tête inconnu ne refuse
      rien. Une interface qui ne cite aucun groupe est refusée.
  K17 (0.6, M6) UN TYPE DE CONTACT est ce que l'utilisateur choisit : une
      recette, modélisée par UNE OU PLUSIEURS interfaces. Les types courants
      (rad_contacts_types.toml) deviennent des recettes ordinaires, bâties sur
      les lignes du catalogue installé. Aucun ne porte de valeur de
      frottement, d'érosion ou de pénétration : ce sont des paramètres vides.
  K18 (0.6, M6) `remarques` signale une valeur d'indicateur absente des choix
      du .cfg (C13) sans rien refuser : ces listes sont parfois incomplètes.
  K12 (0.4, chantier R) LA BIBLIOTHÈQUE RESTE CHEZ RADEDIT. Le module vit
      dans radcoeur/, mais `rad_contacts.json` (données de l'utilisateur, hors
      dépôt, protégé par la mise à jour) reste dans outils/RadEdit/
      (radcoeur.DOSSIER_DONNEES) : SimulHub et RadEdit lisent la même.

================================================================================
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from . import DOSSIER_DONNEES
from .rad_cartes import (
    Carte, Catalogue, Champ, ErreurRadEdit, Gabarit, ListeCellules, condition_remplie, lire_choix,
    noms_de_condition,
)
from .rad_deck import chercher_carte, segments_du_mot_cle
from .rad_insertion import LigneProposee, composer as composer_carte, sequence_proposee
from .rad_insertion import formater_ligne, valider_valeur
from .rad_unites import SystemeUnites, convertir, formater_nombre

__version__ = "0.6"  # 0.6 (2026-12-22, M6) : lignes facultatives (K15), sens des colonnes (K16), types courants (K17), remarques (K18) ; 0.5 (2026-12-22, M6) : groupes existants (K13), recette proposée (K14) ; 0.4 (2026-12-18) : déplacé dans radcoeur/ (chantier R)

NOM_BIBLIOTHEQUE = "rad_contacts.json"
TYPES_COURANTS = Path(__file__).with_name("rad_contacts_types.toml")      # K17

# Version du format du fichier. Un fichier de format supérieur est lu en
# ignorant ce qu'on ne comprend pas, comme pour les favoris. Les fichiers
# d'échange (0.2) ont le MÊME format : il n'y a qu'un numéro à suivre.
FORMAT_BIBLIOTHEQUE = 1

# Familles dont on recense les identifiants (K5). Chaque famille a sa propre
# numérotation dans RADIOSS (ID_POOL distincts dans data_hierarchy.cfg).
FAMILLES_IDS = ("SURF", "GRNOD", "GRBRIC", "INTER")

# Préfixes des sources de champ (voir l'en-tête).
PREFIXE_FIXE = "="
PREFIXE_PARAMETRE = "@parametre:"
PREFIXE_GROUPE = "@groupe:"
SOURCE_TITRE = "@titre"

# Nom interne des colonnes réservées vides dans les .cfg (« %10s » sans nom).
CHAMP_RESERVE = "_BLANK_"
# Autre nom d'une colonne laissée vide (« %10s », empty_string).
CHAMP_VIDE = "empty_string"

TYPES_PARAMETRE = ("reel", "entier")

# Dimension qu'un paramètre entier doit avoir : un entier n'est jamais
# converti (un indicateur, un nombre de cycles).
DIMENSION_SANS = "sans_dimension"

_NOM_INTERNE = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
_ENTIER = re.compile(r"[-+]?\d+")


class ErreurContacts(ErreurRadEdit):
    """Recette invalide, bibliothèque illisible, composition impossible."""


# =============================================================================
# Modèle de données
# =============================================================================

@dataclass
class Role:
    """Un rôle de la recette : « projectile », « cible ».

    `nom` est un identifiant interne (lettres, chiffres, « _ ») : il sert de
    clé aux groupes. `libelle` est affiché et entre dans les titres générés.
    """

    nom: str
    libelle: str
    description: str = ""


@dataclass
class ParametreContact:
    """Une grandeur nommée de la recette, avec son unité de saisie.

    `defaut` est exprimé dans `unite`. None = pas de valeur par défaut : le
    champ reste blanc tant qu'aucune valeur n'est donnée à l'insertion.
    """

    nom: str
    libelle: str
    unite: str = "-"
    type: str = "reel"
    defaut: float | None = None
    description: str = ""


@dataclass
class GroupeContact:
    """Une surface ou un groupe de nœuds, défini par (rôle, mot-clé) (K6)."""

    role: str
    mot_cle: str               # sans identifiant (K7), ex. « /SURF/PART/EXT »

    @property
    def nom(self) -> str:
        """Clé du groupe, dérivée du couple : deux groupes égaux ont même nom."""
        return nom_groupe(self.role, self.mot_cle)

    @property
    def famille(self) -> str:
        """Famille du groupe : décide de la base d’identifiants utilisée."""
        segments = segments_du_mot_cle(self.mot_cle)
        return segments[0] if segments else ""


@dataclass
class LigneContact:
    """Une ligne de carte d'interface : son gabarit (K2) et ses sources.

    `champs` et `sources` sont indexés comme les champs du gabarit.
    """

    format: str
    champs: tuple[str, ...]
    sources: list[str] = field(default_factory=list)


@dataclass
class InterfaceContact:
    """Une carte /INTER de la recette."""

    nom: str                   # libellé, entre dans le titre généré
    mot_cle: str               # sans identifiant (K7), ex. « /INTER/TYPE19 »
    lignes: list[LigneContact] = field(default_factory=list)


@dataclass
class Contact:
    """Une recette de contact complète."""

    nom: str
    categorie: str = ""
    description: str = ""
    version_radioss: str = ""  # version du catalogue à la création
    roles: list[Role] = field(default_factory=list)
    parametres: list[ParametreContact] = field(default_factory=list)
    groupes: list[GroupeContact] = field(default_factory=list)
    interfaces: list[InterfaceContact] = field(default_factory=list)
    avec_commentaires: bool = True

    def role(self, nom: str) -> Role | None:
        """Le rôle de ce nom interne, ou None."""
        return next((r for r in self.roles if r.nom == nom), None)

    def parametre(self, nom: str) -> ParametreContact | None:
        """Le paramètre de ce nom interne, ou None."""
        return next((p for p in self.parametres if p.nom == nom), None)

    def groupe(self, nom: str) -> GroupeContact | None:
        """Le groupe de cette clé (voir `nom_groupe`), ou None."""
        return next((g for g in self.groupes if g.nom == nom), None)


@dataclass
class Bibliotheque:
    """Contenu de rad_contacts.json (K4).

    `illisibles` : recettes qu'on n'a pas su lire, gardées brutes pour être
    réécrites telles quelles. `lecture_seule` : le fichier entier était
    illisible ; `motif` dit pourquoi et l'enregistrement est refusé.
    """

    contacts: list[Contact] = field(default_factory=list)
    illisibles: list[dict] = field(default_factory=list)
    lecture_seule: bool = False
    motif: str = ""


def nom_groupe(role: str, mot_cle: str) -> str:
    """Clé d'un groupe : « projectile:/SURF/PART/EXT » (K6)."""
    return f"{role}:{normaliser_mot_cle(mot_cle)}"


def normaliser_mot_cle(mot_cle: str) -> str:
    """« surf/part/ext/ » -> « /SURF/PART/EXT ». Aucun identifiant n'est retiré."""
    segments = [s.strip().upper() for s in mot_cle.strip().split("/") if s.strip()]
    return "/" + "/".join(segments) if segments else ""


# =============================================================================
# Cartes du catalogue
# =============================================================================

def carte_de(catalogue: Catalogue, mot_cle: str) -> Carte | None:
    """La carte décrivant un mot-clé de recette, ou None.

    On essaie d'abord l'alias formé de TOUS les segments (« SURF_PART_EXT »),
    puis la recherche générale de rad_deck. L'ordre compte : pour
    /SURF/PART/EXT, la recherche générale s'arrête à « SURF_PART » et renvoie
    la description de /SURF/PART (SETS/surf.cfg), pas celle de
    /SURF/PART/EXT (SETS/surf_ext.cfg) — relevé sur radioss2026.
    """
    segments = segments_du_mot_cle(mot_cle)
    if not segments:
        return None
    if len(segments) > 1:
        carte = catalogue.par_alias("_".join(segments))
        if carte is not None:
            return carte
        if segments[:2] == ("INTER", "LAGMUL") and len(segments) == 3:
            carte = catalogue.par_famille_et_alias("INTER", "_".join(segments[1:]))
            if carte is not None:
                return carte
    return chercher_carte(catalogue, segments)


_FORMULATION = re.compile(r"^(LAGMUL|LAGDT|HERTZ)_(TYPE\d+)$")


def alias_d_interfaces(catalogue: Catalogue) -> list[str]:
    """Mots-clés des cartes /INTER du catalogue, triés : « TYPE19 », « TYPE25 »…

    On ne garde que la forme courte des alias : « INTER_TYPE19 » désigne la
    même carte que « TYPE19 » et doublerait la liste proposée.
    """
    alias = set()
    for carte in catalogue.cartes.values():
        if carte.famille != "INTER" or not carte.gabarits:
            continue
        courts = [a for a in carte.alias if not a.startswith("INTER_")]
        # (0.6) Certaines cartes n'ont que la forme longue : TYPE18, HERTZ/TYPE17.
        alias.update(courts or [a[len("INTER_"):] for a in carte.alias])
    # LAGMUL, LAGDT et HERTZ sont un segment du mot-clé : « LAGMUL/TYPE16 ».
    alias = {_FORMULATION.sub(r"\1/\2", a) for a in alias}
    # TYPE16 has a mandatory LAGMUL qualifier; don't emit /INTER/TYPE16.
    if "TYPE16" in alias:
        alias.remove("TYPE16")
        alias.add("LAGMUL/TYPE16")
    return sorted(alias)


def description_groupe(carte: Carte) -> tuple[Gabarit, ListeCellules]:
    """Ligne de titre et liste des pièces d'une carte de groupe.

    Attendu : un gabarit d'un seul champ texte (le titre) et exactement une
    liste libre d'identifiants (C11 de rad_cartes). Lève ErreurContacts sinon,
    en disant ce qui manque.
    """
    nom = carte.alias[0] if carte.alias else carte.cle
    titres = [g for g in carte.gabarits
              if len(g.champs) == 1 and g.champs[0].type == "texte"]
    if not titres:
        raise ErreurContacts(f"{nom} : aucune ligne de titre décrite dans le catalogue.")
    libres = [liste for liste in carte.listes if not liste.compteur]
    if len(libres) != 1:
        raise ErreurContacts(
            f"{nom} : {len(libres)} liste(s) d'identifiants décrite(s), une seule "
            "attendue pour y écrire les pièces."
        )
    return titres[0], libres[0]


def trouver_gabarit(carte: Carte, format_brut: str, champs: tuple[str, ...]) -> Gabarit | None:
    """Le gabarit de même format ET de mêmes noms de champs (K2), ou None."""
    for gabarit in carte.gabarits:
        if gabarit.format == format_brut and tuple(c.nom for c in gabarit.champs) == tuple(champs):
            return gabarit
    return None


def lignes_par_defaut(carte: Carte) -> tuple[list[LigneContact], str]:
    """Lignes proposées pour une nouvelle interface, et un avertissement.

    Toutes les lignes du .cfg, facultatives comprises : la composition écarte
    celles dont l'option est inactive (K15). La première ligne faite d'un seul
    champ texte reçoit la source « @titre » ; tout le reste est vide.
    L'avertissement ne reste que si une condition est illisible.
    """
    proposees, avertissement = sequence_proposee(carte)
    if proposees and all(condition_remplie(g.condition, {}) is not None for g in carte.gabarits) \
            and any(g.condition for g in carte.gabarits):
        avertissement = ""
    lignes: list[LigneContact] = []
    titre_pose = False
    for proposee in proposees:
        gabarit = proposee.gabarit
        if any(_cle(gabarit) == (l.format, l.champs) for l in lignes):
            continue                            # même ligne citée par deux branches
        sources = [""] * len(gabarit.champs)
        if (not titre_pose and len(gabarit.champs) == 1
                and gabarit.champs[0].type == "texte"):
            sources[0] = SOURCE_TITRE
            titre_pose = True
        lignes.append(LigneContact(
            format=gabarit.format,
            champs=tuple(c.nom for c in gabarit.champs),
            sources=sources,
        ))
    return lignes, avertissement


# =============================================================================
# Lignes facultatives (K15)
# =============================================================================

# Drapeau du lecteur de .cfg : ici on écrit toujours.
_DRAPEAUX_CFG = {"IO_FLAG": 0}


def _cle(gabarit: Gabarit) -> tuple[str, tuple[str, ...]]:
    """Ce qui identifie une ligne de recette (K2)."""
    return gabarit.format, tuple(c.nom for c in gabarit.champs)


def _reservee(gabarit: Gabarit) -> bool:
    """Vrai pour une ligne entièrement laissée blanche par le .cfg."""
    return all(c.nom in (CHAMP_RESERVE, CHAMP_VIDE) for c in gabarit.champs)


def resume_interfaces(contact: Contact) -> str:
    """« Projectile - cible (TYPE25), Auto-contact (TYPE25) » (K17)."""
    return ", ".join(f"{i.nom} ({i.mot_cle.removeprefix('/INTER/')})" for i in contact.interfaces)


def valeurs_des_champs(interface: InterfaceContact, valeurs: dict[str, float | None]) -> dict[str, float]:
    """Valeur de chaque champ rempli par une constante ou un paramètre connu.

    `valeurs` : valeur de chaque paramètre. Un paramètre sans valeur vaut un
    champ blanc et n'apparaît pas."""
    resultat: dict[str, float] = {}
    for ligne in interface.lignes:
        for champ, source in zip(ligne.champs, ligne.sources):
            genre, argument = decomposer_source(source)
            if genre == "fixe" and _ENTIER.fullmatch(argument.strip()):
                resultat[champ] = float(argument)
            elif genre == "parametre" and valeurs.get(argument) is not None:
                resultat[champ] = float(valeurs[argument])
            elif genre == "groupe":
                resultat[champ] = 1.0           # un identifiant : non nul
    return resultat


def condition_en_clair(carte: Carte, condition: str) -> str:
    """Condition avec les en-têtes de colonnes : « Spotflag==25 », pas « WFLAG »."""
    etiquettes = {c.nom: c.etiquette for g in carte.gabarits for c in g.champs if c.etiquette}
    return re.sub(r"[A-Za-z_]\w*", lambda m: etiquettes.get(m.group(), m.group()), condition).strip("()")


def lignes_a_ecrire(carte: Carte, interface: InterfaceContact, valeurs: dict[str, float | None],
                    ) -> tuple[list[tuple[Gabarit, LigneContact | None]], list[str]]:
    """Suite exacte des lignes de la carte, et les motifs de refus (K15).

    Une ligne sans recette (None) est attendue par RADIOSS mais absente de la
    recette, ou réservée : elle est à écrire blanche. Une condition illisible
    laisse la décision à la recette : la ligne est écrite si elle y figure.
    """
    connus = {**valeurs_des_champs(interface, valeurs), **_DRAPEAUX_CFG}
    champs_de_carte = {c.nom for g in carte.gabarits for c in g.champs}
    restantes = {(l.format, l.champs): l for l in interface.lignes}

    def applicable(gabarit: Gabarit) -> bool | None:
        ligne = restantes.get(_cle(gabarit))
        # Un drapeau du lecteur (« Heat_Inp_opt ») n'est pas une colonne : il
        # dit seulement que l'utilisateur a rempli la ligne.
        remplie = float(ligne is not None and any(ligne.sources))
        drapeaux = {n: remplie for n in noms_de_condition(gabarit.condition) - champs_de_carte}
        return condition_remplie(gabarit.condition, {**drapeaux, **connus})

    suite: list[tuple[Gabarit, LigneContact | None]] = []
    motifs: list[str] = []
    for gabarit in carte.gabarits:
        ligne, remplit = restantes.get(_cle(gabarit)), applicable(gabarit)
        if remplit is False:
            jumelles = [g for g in carte.gabarits if _cle(g) == _cle(gabarit) and applicable(g)]
            if ligne is not None and any(ligne.sources) and not jumelles:
                nom = ", ".join(c.etiquette or c.nom for c in gabarit.champs
                                if c.nom not in (CHAMP_RESERVE, CHAMP_VIDE))
                motifs.append(f"ligne « {nom} » remplie, mais RADIOSS ne la lit que si "
                              f"{condition_en_clair(carte, gabarit.condition)} (K15).")
            continue
        if ligne is None and remplit is None:
            continue
        suite.append((gabarit, ligne))
        if not _reservee(gabarit):
            restantes.pop(_cle(gabarit), None)
    return suite, motifs


# K14 : en-têtes de colonnes des .cfg (« grnd_IDs », « surf_IDm »...) -> groupe
# que cette colonne attend. Une paire de surfaces vaut aussi en auto-contact.
_COLONNE_GROUPE = re.compile(r"(grnd|grnod|surf|grbrc|grbric)_?ids?_?[a-z12]?", re.I)
_MOT_DE_COLONNE = {"grnd": "/GRNOD/PART", "grnod": "/GRNOD/PART", "surf": "/SURF/PART/EXT",
                   "grbrc": "/GRBRIC/PART", "grbric": "/GRBRIC/PART"}
# Colonnes d'identifiants qui ne sont pas des groupes de contact (K16).
_AUTRE_COLONNE = re.compile(r"(node|line|fct|skew|sens|fric|inter|part|main|second)_?ids?\w*", re.I)


def famille_de_colonne(champ: Champ) -> str | None:
    """Famille de groupe attendue par une colonne (K16).

    « SURF », « GRNOD » ou « GRBRIC » ; « » pour une colonne qui attend un
    autre objet ; None si l'en-tête ne permet pas de le dire.
    """
    etiquette = champ.etiquette.lstrip("#").strip()
    trouve = _COLONNE_GROUPE.fullmatch(etiquette)
    if trouve is not None:
        return segments_du_mot_cle(_MOT_DE_COLONNE[trouve.group(1).lower()])[0]
    return "" if _AUTRE_COLONNE.fullmatch(etiquette) else None


def proposer_recette(catalogue: Catalogue, mot_cle: str, nom: str) -> tuple[Contact, str]:
    """Recette à deux rôles prête à compléter, et un avertissement éventuel (K14).

    Les deux premières colonnes de la première ligne de données doivent être
    des groupes reconnus par leur en-tête : côté secondaire, puis principal.
    Les autres champs restent vides (défauts du solveur).

    Raises:
        ErreurContacts : carte inconnue, ou colonnes de groupes non reconnues.
    """
    mot_cle = normaliser_mot_cle(mot_cle)
    carte = carte_de(catalogue, mot_cle)
    if carte is None or carte.famille != "INTER":
        raise ErreurContacts(f"« {mot_cle} » est inconnu du catalogue {catalogue.version}.")
    motif = cartes_hors_modele().get(mot_cle)
    if motif:
        raise ErreurContacts(f"{mot_cle} : {motif} Une recette peut être écrite à la main dans l'éditeur.")
    lignes, avertissement = lignes_par_defaut(carte)
    roles = [Role("secondaire", "Secondaire"), Role("principal", "Principal")]
    groupes: list[GroupeContact] = []
    ligne = next((l for l in lignes if SOURCE_TITRE not in l.sources), None)
    gabarit = trouver_gabarit(carte, ligne.format, ligne.champs) if ligne is not None else None
    for role, champ in zip(roles, gabarit.champs if gabarit is not None else ()):
        trouve = _COLONNE_GROUPE.fullmatch(champ.etiquette.lstrip("#").strip())
        if champ.type != "entier" or trouve is None:
            break
        groupes.append(GroupeContact(role.nom, _MOT_DE_COLONNE[trouve.group(1).lower()]))
    if len(groupes) != 2:
        raise ErreurContacts(f"{mot_cle} : les colonnes des deux côtés ne sont pas reconnues dans le "
                             "catalogue. Créer la recette à la main dans l'éditeur.")
    for rang, groupe in enumerate(groupes):
        ligne.sources[rang] = PREFIXE_GROUPE + groupe.nom
    return Contact(nom=nom, version_radioss=catalogue.version, roles=roles, groupes=groupes,
                   interfaces=[InterfaceContact("Interface", mot_cle, lignes)]), avertissement


# =============================================================================
# Contrôle d'une recette
# =============================================================================

def controler_nom(nom: str, quoi: str = "Le nom de la recette") -> str:
    """Contrôle un texte qui finira dans un titre de carte. Motif, ou vide.

    Une ligne, encodable en latin-1 (F2 de rad_fichier).
    """
    if not nom.strip():
        return f"{quoi} est vide."
    if "\n" in nom or "\r" in nom:
        return f"{quoi} doit tenir sur une ligne."
    try:
        nom.encode("latin-1")
    except UnicodeEncodeError:
        return (f"{quoi} contient un caractère que les fichiers .rad ne peuvent "
                "pas contenir (encodage latin-1).")
    return ""


def decomposer_source(source: str) -> tuple[str, str]:
    """(genre, argument) d'une source. Genre : vide, fixe, parametre, groupe,
    titre, ou inconnu."""
    if source == "":
        return "vide", ""
    if source == SOURCE_TITRE:
        return "titre", ""
    if source.startswith(PREFIXE_FIXE):
        return "fixe", source[len(PREFIXE_FIXE):]
    if source.startswith(PREFIXE_PARAMETRE):
        return "parametre", source[len(PREFIXE_PARAMETRE):]
    if source.startswith(PREFIXE_GROUPE):
        return "groupe", source[len(PREFIXE_GROUPE):]
    return "inconnu", source


def controler_structure(contact: Contact, unites: dict) -> list[str]:
    """Contrôles qui ne demandent pas le catalogue. Liste de motifs, vide si OK.

    `unites` est la table {symbole: Unite} du schéma des matériaux.
    """
    motifs: list[str] = []
    motif = controler_nom(contact.nom)
    if motif:
        motifs.append(motif)

    # --- rôles --------------------------------------------------------------
    vus: set[str] = set()
    for role in contact.roles:
        if not _NOM_INTERNE.fullmatch(role.nom):
            motifs.append(f"Rôle « {role.nom} » : nom interne invalide (lettres, "
                          "chiffres et « _ », en commençant par une lettre).")
        if role.nom in vus:
            motifs.append(f"Rôle « {role.nom} » déclaré deux fois.")
        vus.add(role.nom)
        motif = controler_nom(role.libelle, f"Le libellé du rôle « {role.nom} »")
        if motif:
            motifs.append(motif)

    # --- paramètres ---------------------------------------------------------
    vus = set()
    for parametre in contact.parametres:
        quoi = f"Paramètre « {parametre.libelle or parametre.nom} »"
        if not _NOM_INTERNE.fullmatch(parametre.nom):
            motifs.append(f"{quoi} : nom interne invalide.")
        if parametre.nom in vus:
            motifs.append(f"{quoi} déclaré deux fois.")
        vus.add(parametre.nom)
        if parametre.type not in TYPES_PARAMETRE:
            motifs.append(f"{quoi} : type « {parametre.type} » inconnu.")
        unite = unites.get(parametre.unite)
        if unite is None:
            motifs.append(f"{quoi} : unité « {parametre.unite} » inconnue.")
        elif parametre.type == "entier" and unite.dimension != DIMENSION_SANS:
            motifs.append(f"{quoi} : un paramètre entier doit être sans dimension "
                          "(unité « - »), un entier n'est jamais converti.")
        if (parametre.type == "entier" and parametre.defaut is not None
                and float(parametre.defaut) != int(parametre.defaut)):
            motifs.append(f"{quoi} : la valeur par défaut doit être entière.")

    # --- groupes ------------------------------------------------------------
    vus = set()
    for groupe in contact.groupes:
        quoi = f"Groupe {groupe.nom}"
        if contact.role(groupe.role) is None:
            motifs.append(f"{quoi} : le rôle « {groupe.role} » n'existe pas.")
        if groupe.famille not in ("SURF", "GRNOD", "GRBRIC"):
            motifs.append(f"{quoi} : ni une surface (/SURF), ni un groupe de nœuds (/GRNOD), ni un groupe de solides (/GRBRIC).")
        elif groupe.famille == "GRBRIC" and normaliser_mot_cle(groupe.mot_cle) != "/GRBRIC/PART":
            motifs.append(f"{quoi} : seul /GRBRIC/PART accepte les identifiants de pièces fournis par une recette.")
        if any(s.isdigit() for s in groupe.mot_cle.split("/")):
            motifs.append(f"{quoi} : le mot-clé contient un identifiant (K7).")
        if groupe.nom in vus:
            motifs.append(f"{quoi} déclaré deux fois (K6).")
        vus.add(groupe.nom)

    # --- interfaces ---------------------------------------------------------
    if not contact.interfaces:
        motifs.append("La recette ne contient aucune interface.")
    vus = set()
    for interface in contact.interfaces:
        quoi = f"Interface « {interface.nom} »"
        motif = controler_nom(interface.nom, f"Le nom de l'interface « {interface.nom} »")
        if motif:
            motifs.append(motif)
        if interface.nom in vus:
            motifs.append(f"{quoi} déclarée deux fois.")
        vus.add(interface.nom)
        segments = segments_du_mot_cle(interface.mot_cle)
        if not segments or segments[0] != "INTER":
            motifs.append(f"{quoi} : le mot-clé « {interface.mot_cle} » n'est pas une /INTER.")
        if any(s.isdigit() for s in interface.mot_cle.split("/")):
            motifs.append(f"{quoi} : le mot-clé contient un identifiant (K7).")
        if normaliser_mot_cle(interface.mot_cle) == "/INTER/TYPE16":
            motifs.append(f"{quoi} : utiliser le mot-clé complet /INTER/LAGMUL/TYPE16.")
        if not interface.lignes:
            motifs.append(f"{quoi} : aucune ligne retenue.")
        for numero, ligne in enumerate(interface.lignes, 1):
            if len(ligne.sources) != len(ligne.champs):
                motifs.append(f"{quoi}, ligne {numero} : {len(ligne.sources)} source(s) "
                              f"pour {len(ligne.champs)} champ(s).")
                continue
            for nom_champ, source in zip(ligne.champs, ligne.sources):
                motif = _controler_reference(contact, source)
                if motif:
                    motifs.append(f"{quoi}, champ {nom_champ} : {motif}")
    return motifs


def _controler_reference(contact: Contact, source: str) -> str:
    """Vérifie qu'une source désigne quelque chose qui existe. Motif ou vide."""
    genre, argument = decomposer_source(source)
    if genre == "inconnu":
        return f"source « {source} » non reconnue."
    if genre == "fixe" and not _ENTIER.fullmatch(argument.strip()):
        return f"valeur fixe « {argument} » : un entier est attendu (K3)."
    if genre == "parametre" and contact.parametre(argument) is None:
        return f"le paramètre « {argument} » n'existe pas."
    if genre == "groupe" and contact.groupe(argument) is None:
        return f"le groupe « {argument} » n'existe pas."
    return ""


def controler_catalogue(contact: Contact, catalogue: Catalogue) -> list[str]:
    """Concordance avec le catalogue courant (K2). Liste de motifs, vide si OK.

    Vérifie que chaque carte existe, que chaque ligne retenue a encore un
    gabarit de même format ET de mêmes noms, et que chaque source convient au
    type de son champ (K3).
    """
    motifs: list[str] = []
    for groupe in contact.groupes:
        carte = carte_de(catalogue, groupe.mot_cle)
        if carte is None:
            motifs.append(f"Groupe {groupe.nom} : « {groupe.mot_cle} » est inconnu du "
                          f"catalogue {catalogue.version}.")
            continue
        try:
            description_groupe(carte)
        except ErreurContacts as erreur:
            motifs.append(f"Groupe {groupe.nom} : {erreur}")

    for interface in contact.interfaces:
        quoi = f"Interface « {interface.nom} »"
        carte = carte_de(catalogue, interface.mot_cle)
        if carte is None or carte.famille != "INTER":
            motifs.append(f"{quoi} : « {interface.mot_cle} » est inconnu du catalogue "
                          f"{catalogue.version}.")
            continue
        if not any(decomposer_source(s)[0] == "groupe" for l in interface.lignes for s in l.sources):
            motifs.append(f"{quoi} : aucune surface ni aucun groupe n'est cité, l'interface ne "
                          "porterait sur rien (K16).")
        # Une option laissée à un paramètre sans défaut se juge à la composition.
        if not _options_ouvertes(contact, interface, carte):
            motifs += [f"{quoi} : {m}" for m in lignes_a_ecrire(
                carte, interface, {p.nom: p.defaut for p in contact.parametres})[1]]
        for numero, ligne in enumerate(interface.lignes, 1):
            gabarit = trouver_gabarit(carte, ligne.format, ligne.champs)
            if gabarit is None:
                motifs.append(
                    f"{quoi}, ligne {numero} ({', '.join(ligne.champs)}) : cette mise en "
                    f"page n'existe plus dans le catalogue {catalogue.version}. Les "
                    "valeurs iraient dans les mauvaises colonnes ; la recette n'est "
                    "pas composée (K2)."
                )
                continue
            for champ, source in zip(gabarit.champs, ligne.sources):
                motif = _source_compatible(contact, champ, source)
                if motif:
                    motifs.append(f"{quoi}, champ {champ.etiquette or champ.nom} : {motif}")
    return motifs


def _options_ouvertes(contact: Contact, interface: InterfaceContact, carte: Carte) -> bool:
    """Vrai si une condition de ligne dépend d'un paramètre de la recette."""
    cites = {n for g in carte.gabarits for n in noms_de_condition(g.condition)}
    return any(champ in cites and decomposer_source(source)[0] == "parametre"
               for l in interface.lignes for champ, source in zip(l.champs, l.sources))


def _source_compatible(contact: Contact, champ: Champ, source: str) -> str:
    """Motif si une source ne convient pas au type du champ (K3), sinon vide."""
    genre, argument = decomposer_source(source)
    if genre == "vide":
        return ""
    if champ.nom == CHAMP_RESERVE:
        return "colonnes réservées par le .cfg : elles doivent rester vides."
    if genre == "titre":
        return "" if champ.type == "texte" else "un titre ne va que dans un champ texte."
    if genre == "fixe":
        return "" if champ.type == "entier" else (
            "une valeur fixe n'est admise que dans un champ entier ; pour un réel, "
            "déclarer un paramètre avec son unité (K3)."
        )
    if genre == "groupe":
        if champ.type != "entier":
            return "un identifiant va dans un champ entier."
        attendue, groupe = famille_de_colonne(champ), contact.groupe(argument)
        if attendue is None or groupe is None or groupe.famille == attendue:
            return ""
        return (f"cette colonne attend un groupe /{attendue}, pas /{groupe.famille} (K16)." if attendue
                else f"cette colonne n'attend ni surface ni groupe (/{groupe.famille} refusé, K16).")
    if genre == "parametre":
        parametre = contact.parametre(argument)
        if parametre is None:
            return ""                               # déjà signalé par la structure
        if champ.type == "texte":
            return "un paramètre ne va pas dans un champ texte."
        if champ.type == "entier" and parametre.type != "entier":
            return (f"le paramètre « {parametre.libelle} » est réel, le champ attend "
                    "un entier.")
    return ""


def problemes(contact: Contact, catalogue: Catalogue, unites: dict) -> list[str]:
    """Tous les motifs de refus d'une recette. Vide = recette utilisable."""
    return controler_structure(contact, unites) + controler_catalogue(contact, catalogue)


# =============================================================================
# Choix documentés et remarques (K18)
# =============================================================================

@lru_cache(maxsize=64)
def _choix_du_fichier(chemin: str) -> dict[str, dict[int, str]]:
    """Choix d'un .cfg, lu en place une seule fois (C7, C13)."""
    try:
        return lire_choix(Path(chemin).read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return {}


def choix_des_champs(catalogue: Catalogue, mot_cle: str) -> dict[str, dict[int, str]]:
    """{champ: {valeur: libellé}} d'une carte ; vide si le .cfg n'est pas lisible."""
    carte = carte_de(catalogue, mot_cle)
    if carte is None or catalogue.racine is None or not carte.version_fichier:
        return {}
    return _choix_du_fichier(str(Path(catalogue.racine) / carte.version_fichier / carte.chemin_relatif))


def choix_du_parametre(contact: Contact, catalogue: Catalogue, nom: str) -> dict[int, str]:
    """Valeurs documentées pour un paramètre entier, communes à ses champs."""
    communs: dict[int, str] | None = None
    for interface in contact.interfaces:
        for ligne in interface.lignes:
            for champ, source in zip(ligne.champs, ligne.sources):
                if source != PREFIXE_PARAMETRE + nom:
                    continue
                choix = choix_des_champs(catalogue, interface.mot_cle).get(champ, {})
                communs = dict(choix) if communs is None else \
                    {v: l for v, l in communs.items() if v in choix}
    return communs or {}


def remarques(contact: Contact, catalogue: Catalogue, valeurs: dict[str, float] | None = None) -> list[str]:
    """Indicateurs dont la valeur n'est pas dans les choix du .cfg (K18)."""
    retenues = {p.nom: p.defaut for p in contact.parametres} | (valeurs or {})
    messages = []
    for interface in contact.interfaces:
        carte = carte_de(catalogue, interface.mot_cle)
        documentes = choix_des_champs(catalogue, interface.mot_cle)
        etiquettes = {c.nom: c.etiquette or c.nom for g in carte.gabarits for c in g.champs} if carte else {}
        for champ, valeur in valeurs_des_champs(interface, retenues).items():
            choix = documentes.get(champ)
            if choix and valeur not in choix:
                messages.append(
                    f"Interface « {interface.nom} » ({interface.mot_cle}) : {etiquettes.get(champ, champ)} = "
                    f"{valeur:g} n'est pas dans les valeurs documentées ({', '.join(map(str, sorted(choix)))}). "
                    "Le Starter peut l'ignorer.")
    return messages


# =============================================================================
# Types de contact courants (K17)
# =============================================================================

@dataclass(frozen=True)
class TypeCourant:
    """Un type livré, tel que décrit dans rad_contacts_types.toml."""

    nom: str
    categorie: str
    description: str
    cartes: tuple[str, ...]
    brut: dict = field(repr=False, compare=False)


def types_courants(chemin: Path | None = None) -> list[TypeCourant]:
    """Types livrés, dans l'ordre du fichier. Lève ErreurContacts s'il est illisible."""
    chemin = chemin or TYPES_COURANTS
    try:
        with open(chemin, "rb") as flux:
            donnees = tomllib.load(flux)
        return [TypeCourant(t["nom"], t["categorie"], t["description"],
                            tuple(i["carte"] for i in t["interfaces"]), t) for t in donnees["types"]]
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError) as erreur:
        raise ErreurContacts(f"Types de contact illisibles ({chemin.name}) : {erreur}") from erreur


def cartes_hors_modele(chemin: Path | None = None) -> dict[str, str]:
    """{carte: motif} des /INTER qui ne relient pas deux corps volumiques (K14)."""
    try:
        with open(chemin or TYPES_COURANTS, "rb") as flux:
            return {normaliser_mot_cle(c): str(m) for c, m in tomllib.load(flux).get("hors_modele", {}).items()}
    except (OSError, tomllib.TOMLDecodeError) as erreur:
        raise ErreurContacts(f"Types de contact illisibles : {erreur}") from erreur


def recette_du_type(catalogue: Catalogue, courant: TypeCourant, nom: str = "") -> Contact:
    """Recette ordinaire d'un type courant, sur les lignes du catalogue installé.

    Raises:
        ErreurContacts : carte ou colonne absente de cette version. Rien n'est
            remplacé par une approximation.
    """
    brut = courant.brut
    contact = Contact(nom=nom or courant.nom, categorie=courant.categorie, description=courant.description,
                      version_radioss=catalogue.version, roles=[Role(**r) for r in brut["roles"]],
                      parametres=[ParametreContact(**p) for p in brut.get("parametres", [])])
    for i in brut["interfaces"]:
        carte = carte_de(catalogue, i["carte"])
        if carte is None or carte.famille != "INTER" or not carte.gabarits:
            raise ErreurContacts(f"{courant.nom} : « {i['carte']} » est absente du catalogue {catalogue.version}.")
        lignes, _ = lignes_par_defaut(carte)
        a_poser = dict(i["champs"])
        for ligne in lignes:
            for rang, champ in enumerate(ligne.champs):
                source = a_poser.pop(champ, None)
                if source is None:
                    continue
                genre, argument = decomposer_source(source)
                if genre == "groupe":
                    role, mot_cle = argument.split(":", 1)
                    if contact.groupe(nom_groupe(role, mot_cle)) is None:
                        contact.groupes.append(GroupeContact(role, normaliser_mot_cle(mot_cle)))
                ligne.sources[rang] = source
        if a_poser:
            raise ErreurContacts(f"{courant.nom} : colonne(s) {', '.join(a_poser)} absente(s) de "
                                 f"{i['carte']} dans le catalogue {catalogue.version}.")
        contact.interfaces.append(InterfaceContact(i["nom"], i["carte"], lignes))
    return contact


# =============================================================================
# Lecture et écriture de la bibliothèque (K1, K4)
# =============================================================================

def chemin_par_defaut() -> Path:
    """rad_contacts.json, dans le dossier de RadEdit (K12).

    Il y reste depuis le chantier R : SimulHub et RadEdit Legacy lisent la
    même bibliothèque, et les postes déjà installés n'ont rien à déplacer.
    """
    return DOSSIER_DONNEES / NOM_BIBLIOTHEQUE


def _contact_depuis_json(brut: dict) -> Contact:
    """Construit une recette depuis son dictionnaire JSON. Lève sur défaut."""
    return Contact(
        nom=str(brut["nom"]),
        categorie=str(brut.get("categorie", "")),
        description=str(brut.get("description", "")),
        version_radioss=str(brut.get("version_radioss", "")),
        avec_commentaires=bool(brut.get("avec_commentaires", True)),
        roles=[Role(nom=str(r["nom"]), libelle=str(r.get("libelle", r["nom"])),
                    description=str(r.get("description", "")))
               for r in brut.get("roles", [])],
        parametres=[ParametreContact(
            nom=str(p["nom"]), libelle=str(p.get("libelle", p["nom"])),
            unite=str(p.get("unite", "-")), type=str(p.get("type", "reel")),
            defaut=None if p.get("defaut") is None else float(p["defaut"]),
            description=str(p.get("description", "")),
        ) for p in brut.get("parametres", [])],
        groupes=[GroupeContact(role=str(g["role"]),
                               mot_cle=normaliser_mot_cle(str(g["mot_cle"])))
                 for g in brut.get("groupes", [])],
        interfaces=[InterfaceContact(
            nom=str(i["nom"]),
            mot_cle=normaliser_mot_cle(str(i["mot_cle"])),
            lignes=[LigneContact(
                format=str(ligne["format"]),
                champs=tuple(str(c) for c in ligne["champs"]),
                sources=[str(s) for s in ligne.get("sources", [])],
            ) for ligne in i.get("lignes", [])],
        ) for i in brut.get("interfaces", [])],
    )


def _contact_vers_json(contact: Contact) -> dict:
    """Dictionnaire JSON d'une recette. Inverse exact de `_contact_depuis_json`."""
    return {
        "nom": contact.nom,
        "categorie": contact.categorie,
        "description": contact.description,
        "version_radioss": contact.version_radioss,
        "avec_commentaires": contact.avec_commentaires,
        "roles": [{"nom": r.nom, "libelle": r.libelle, "description": r.description}
                  for r in contact.roles],
        "parametres": [{"nom": p.nom, "libelle": p.libelle, "unite": p.unite,
                        "type": p.type, "defaut": p.defaut, "description": p.description}
                       for p in contact.parametres],
        "groupes": [{"role": g.role, "mot_cle": g.mot_cle} for g in contact.groupes],
        "interfaces": [{"nom": i.nom, "mot_cle": i.mot_cle,
                        "lignes": [{"format": l.format, "champs": list(l.champs),
                                    "sources": list(l.sources)} for l in i.lignes]}
                       for i in contact.interfaces],
    }


def _decoder_recettes(donnees: dict) -> tuple[list[Contact], list[dict]]:
    """(recettes lues, entrées illisibles) d'un contenu JSON déjà décodé.

    Commun à la bibliothèque (K4) et aux fichiers d'échange (K10) : un seul
    endroit décide de ce qu'est une recette lisible. Une entrée qui n'est même
    pas un objet JSON est comptée parmi les illisibles.
    """
    contacts: list[Contact] = []
    illisibles: list[dict] = []
    brutes = donnees.get("contacts", [])
    if not isinstance(brutes, list):
        raise ValueError("« contacts » n'est pas une liste")
    for brut in brutes:
        try:
            contacts.append(_contact_depuis_json(brut))
        except (KeyError, TypeError, ValueError, AttributeError):
            illisibles.append(brut)
    return contacts, illisibles


def charger(chemin: Path | None = None) -> tuple[Bibliotheque, str]:
    """Lit la bibliothèque. Retourne (bibliothèque, avertissement) (K4).

    Fichier absent : bibliothèque vide, modifiable, sans avertissement.
    Fichier illisible : bibliothèque vide en LECTURE SEULE, avertissement.
    Recette illisible : conservée brute, avertissement qui la compte.
    """
    chemin = Path(chemin) if chemin is not None else chemin_par_defaut()
    if not chemin.is_file():
        return Bibliotheque(), ""
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
        if not isinstance(donnees, dict):
            raise ValueError("le contenu n'est pas un objet JSON")
        contacts, illisibles = _decoder_recettes(donnees)
    except (OSError, ValueError) as erreur:
        motif = (
            f"Bibliothèque de contacts illisible ({erreur}). Elle est ouverte en "
            f"lecture seule et ne sera PAS réécrite : réparer ou déplacer le "
            f"fichier, puis relancer RadEdit. {chemin}"
        )
        return Bibliotheque(lecture_seule=True, motif=motif), motif

    bibliotheque = Bibliotheque(contacts=contacts, illisibles=illisibles)
    avertissement = ""
    if bibliotheque.illisibles:
        avertissement = (
            f"{len(bibliotheque.illisibles)} recette(s) de contact illisible(s) dans "
            f"{chemin.name}. Elles sont conservées telles quelles dans le fichier, "
            "mais ne sont pas proposées."
        )
    bibliotheque.contacts.sort(key=lambda c: c.nom.lower())
    return bibliotheque, avertissement


def _ecrire_json(contenu: dict, chemin: Path, quoi: str) -> None:
    """Écriture atomique d'un fichier JSON (K1).

    Le fichier temporaire est créé dans le MÊME dossier que la cible :
    `os.replace` n'est atomique qu'à l'intérieur d'un volume. Commun à la
    bibliothèque et aux exports, pour qu'il n'existe qu'une façon d'écrire.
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
        raise ErreurContacts(f"{quoi} impossible : {erreur}") from erreur
    finally:
        if temporaire is not None and temporaire.exists():
            try:
                temporaire.unlink()
            except OSError:
                pass


def enregistrer(bibliotheque: Bibliotheque, chemin: Path | None = None) -> None:
    """Écrit la bibliothèque, de façon atomique (K1). Refuse en lecture seule (K4)."""
    if bibliotheque.lecture_seule:
        raise ErreurContacts(
            "La bibliothèque de contacts était illisible au démarrage : elle n'est "
            "pas réécrite, pour ne pas effacer un fichier encore réparable. "
            + bibliotheque.motif
        )
    chemin = Path(chemin) if chemin is not None else chemin_par_defaut()
    contenu = {
        "format": FORMAT_BIBLIOTHEQUE,
        "contacts": [_contact_vers_json(c) for c in bibliotheque.contacts]
        + list(bibliotheque.illisibles),
    }
    _ecrire_json(contenu, chemin, "Enregistrement des contacts")


def ajouter(contacts: list[Contact], nouveau: Contact, ancien_nom: str = "") -> list[Contact]:
    """Ajoute une recette, ou remplace celle qui porte ce nom (ou `ancien_nom`).

    `ancien_nom` sert au renommage : sans lui, renommer une recette en
    créerait une seconde et laisserait l'ancienne.
    """
    retires = {nouveau.nom, ancien_nom} - {""}
    resultat = [c for c in contacts if c.nom not in retires]
    resultat.append(nouveau)
    resultat.sort(key=lambda c: c.nom.lower())
    return resultat


def retirer(contacts: list[Contact], nom: str) -> list[Contact]:
    """Retire la recette portant ce nom. Sans effet si elle n'existe pas."""
    return [c for c in contacts if c.nom != nom]


# =============================================================================
# Échange avec d'autres fichiers : export, lecture, fusion (K1, K10) — 0.2
# =============================================================================

# Actions possibles pour une recette arrivant par import (K10).
IMPORT_AJOUTER = "ajouter"        # nom libre : ajoutée telle quelle
IMPORT_RENOMMER = "renommer"      # nom pris : ajoutée sous « nom (importé) »
IMPORT_REMPLACER = "remplacer"    # nom pris : remplace l'existante (explicite)
IMPORT_IGNORER = "ignorer"        # non importée
ACTIONS_IMPORT = (IMPORT_AJOUTER, IMPORT_RENOMMER, IMPORT_REMPLACER, IMPORT_IGNORER)

# Suffixe des recettes renommées à l'import. Visible dans la liste, pour qu'on
# sache d'où vient une recette et qu'on pense à la vérifier.
SUFFIXE_IMPORT = "importé"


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

    Sert à l'export (refus K1) et à l'interface, qui refuse d'importer la
    bibliothèque dans elle-même : toutes ses recettes reviendraient en double,
    sous « (importé) ».
    """
    proteges = [chemin_par_defaut()]
    if chemin_bibliotheque is not None:
        proteges.append(Path(chemin_bibliotheque))
    return any(_meme_fichier(Path(chemin), protege) for protege in proteges)


def exporter(contacts: list[Contact], chemin: Path,
             chemin_bibliotheque: Path | None = None) -> None:
    """Écrit une sélection de recettes dans un fichier d'échange (K1).

    Args:
        contacts            : recettes à exporter, telles quelles (une recette
                              en défaut s'exporte aussi : on la corrigera
                              ailleurs, K10).
        chemin              : fichier choisi par l'utilisateur. Un fichier
                              existant est remplacé : la boîte d'enregistrement
                              l'a déjà fait confirmer.
        chemin_bibliotheque : la bibliothèque en service. L'export y est
                              REFUSÉ (K1) ; le chemin par défaut est aussi
                              protégé.

    Raises:
        ErreurContacts : sélection vide, cible interdite, écriture impossible.
    """
    if not contacts:
        raise ErreurContacts("Aucune recette sélectionnée : rien à exporter.")
    chemin = Path(chemin)
    if est_la_bibliotheque(chemin, chemin_bibliotheque):
        raise ErreurContacts(
            f"Export refusé : « {chemin.name} » est la bibliothèque de contacts "
            "elle-même. L'exporter dessus la remplacerait par un extrait (K1). "
            "Choisir un autre nom de fichier."
        )
    contenu = {
        "format": FORMAT_BIBLIOTHEQUE,
        "contacts": [_contact_vers_json(c) for c in contacts],
    }
    _ecrire_json(contenu, chemin, "Export des contacts")


@dataclass
class Echange:
    """Contenu d'un fichier d'échange lu pour import (K10).

    `illisibles` : nombre d'entrées qu'on n'a pas su lire ; elles ne sont pas
    importées (le fichier source n'étant jamais réécrit, rien n'est perdu).
    `avertissement` : texte prêt à afficher, vide si tout a été lu.
    """

    contacts: list[Contact] = field(default_factory=list)
    illisibles: int = 0
    avertissement: str = ""


def lire_echange(chemin: Path) -> Echange:
    """Lit un fichier d'échange ou une bibliothèque, pour import (K10).

    Le fichier n'est que LU. Il est accepté s'il a la forme de
    `rad_contacts.json` ; un format plus récent est lu au mieux, avec un
    avertissement, comme pour la bibliothèque.

    Raises:
        ErreurContacts : fichier absent, JSON invalide, ou contenu qui n'a pas
            la forme d'un fichier de contacts. Le message est prêt à afficher.
    """
    chemin = Path(chemin)
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
    except OSError as erreur:
        raise ErreurContacts(f"Lecture de « {chemin.name} » impossible : {erreur}") from erreur
    except ValueError as erreur:
        raise ErreurContacts(
            f"« {chemin.name} » n'est pas un fichier JSON valide ({erreur})."
        ) from erreur
    if not isinstance(donnees, dict) or "contacts" not in donnees:
        raise ErreurContacts(
            f"« {chemin.name} » n'a pas la forme d'un fichier de recettes de "
            "contact : un objet avec une liste « contacts » est attendu (voir "
            "rad_contacts_format.md)."
        )
    try:
        contacts, illisibles = _decoder_recettes(donnees)
    except ValueError as erreur:
        raise ErreurContacts(f"« {chemin.name} » : {erreur}.") from erreur

    messages: list[str] = []
    if illisibles:
        messages.append(
            f"{len(illisibles)} recette(s) illisible(s) dans « {chemin.name} » : "
            "elles ne sont pas proposées à l'import."
        )
    format_lu = donnees.get("format", FORMAT_BIBLIOTHEQUE)
    if isinstance(format_lu, int) and format_lu > FORMAT_BIBLIOTHEQUE:
        messages.append(
            f"Fichier au format {format_lu}, plus récent que celui de cette version "
            f"de RadEdit ({FORMAT_BIBLIOTHEQUE}) : les informations inconnues sont "
            "ignorées."
        )
    return Echange(contacts=contacts, illisibles=len(illisibles),
                   avertissement=" ".join(messages))


def nom_importe(nom: str, pris: set[str]) -> str:
    """Nom libre pour une recette importée dont le nom est déjà pris (K10).

    « Balistique » -> « Balistique (importé) », puis « Balistique (importé 2) »…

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
    """Une recette du fichier importé, son état et l'action retenue (K10).

    `etat` : « nouvelle » (nom libre), « nom_pris » (une recette de la
    bibliothèque porte ce nom) ou « doublon » (une recette précédente DU
    FICHIER porte déjà ce nom). Seul « nom_pris » admet le remplacement.
    """

    contact: Contact
    etat: str
    action: str


ETAT_NOUVELLE = "nouvelle"
ETAT_NOM_PRIS = "nom_pris"
ETAT_DOUBLON = "doublon"


def planifier_import(existants: list[Contact], arrivees: list[Contact]) -> list[LigneImport]:
    """Propose une action par recette arrivante, sans rien modifier (K10).

    Défauts : AJOUTER si le nom est libre, RENOMMER sinon. Le remplacement
    n'est JAMAIS proposé par défaut.
    """
    noms_existants = {c.nom for c in existants}
    vus: set[str] = set()
    lignes: list[LigneImport] = []
    for contact in arrivees:
        if contact.nom in vus:
            etat = ETAT_DOUBLON
        elif contact.nom in noms_existants:
            etat = ETAT_NOM_PRIS
        else:
            etat = ETAT_NOUVELLE
        vus.add(contact.nom)
        action = IMPORT_AJOUTER if etat == ETAT_NOUVELLE else IMPORT_RENOMMER
        lignes.append(LigneImport(contact=contact, etat=etat, action=action))
    return lignes


@dataclass
class ResultatImport:
    """Liste fusionnée et compte rendu d'un import (K10)."""

    contacts: list[Contact]
    ajoutees: list[str] = field(default_factory=list)      # noms finaux
    remplacees: list[str] = field(default_factory=list)
    renommees: list[tuple[str, str]] = field(default_factory=list)   # (avant, après)
    ignorees: int = 0


def appliquer_import(existants: list[Contact], lignes: list[LigneImport]) -> ResultatImport:
    """Fusionne les recettes importées dans une COPIE de la liste existante (K10).

    La liste `existants` n'est pas modifiée. Les recettes importées sont des
    copies indépendantes de celles du plan.

    Les noms finaux sont recalculés ici, dans l'ordre du plan, contre TOUS les
    noms déjà présents (existants et importés juste avant) : deux recettes
    renommées depuis le même nom reçoivent « (importé) » et « (importé 2) ».

    Raises:
        ErreurContacts : action inconnue, remplacement demandé pour une recette
            dont le nom n'existe pas dans la bibliothèque, ou ajout sous un nom
            déjà pris. Ces cas ne viennent que d'un appelant fautif : l'éditeur
            ne les propose pas.
    """
    import copy

    resultat = [copy.deepcopy(c) for c in existants]
    noms = {c.nom for c in resultat}
    noms_existants = {c.nom for c in existants}
    compte = ResultatImport(contacts=resultat)
    remplaces_deja: set[str] = set()

    for ligne in lignes:
        if ligne.action not in ACTIONS_IMPORT:
            raise ErreurContacts(f"Action d'import inconnue : « {ligne.action} ».")
        if ligne.action == IMPORT_IGNORER:
            compte.ignorees += 1
            continue
        arrivee = copy.deepcopy(ligne.contact)
        if ligne.action == IMPORT_REMPLACER:
            if arrivee.nom not in noms_existants or arrivee.nom in remplaces_deja:
                raise ErreurContacts(
                    f"« {arrivee.nom} » : remplacement demandé, mais aucune recette de "
                    "la bibliothèque ne porte ce nom (ou elle a déjà été remplacée "
                    "par cet import)."
                )
            resultat[:] = [c for c in resultat if c.nom != arrivee.nom]
            resultat.append(arrivee)
            remplaces_deja.add(arrivee.nom)
            compte.remplacees.append(arrivee.nom)
            continue
        if ligne.action == IMPORT_RENOMMER:
            ancien = arrivee.nom
            arrivee.nom = nom_importe(ancien, noms)
            compte.renommees.append((ancien, arrivee.nom))
        elif arrivee.nom in noms:
            raise ErreurContacts(
                f"« {arrivee.nom} » : ce nom est déjà pris ; la recette doit être "
                "renommée ou remplacer l'existante (K10)."
            )
        resultat.append(arrivee)
        noms.add(arrivee.nom)
        compte.ajoutees.append(arrivee.nom)

    resultat.sort(key=lambda c: c.nom.lower())
    return compte


# =============================================================================
# Recensement d'un deck (K9)
# =============================================================================

@dataclass(frozen=True)
class Piece:
    """Une pièce du deck : identifiant, titre, et numéro de ligne du /PART."""

    id: int
    titre: str
    ligne: int


@dataclass
class Recensement:
    """Pièces du deck et identifiants déjà pris, par famille (K5)."""

    pieces: list[Piece] = field(default_factory=list)
    ids: dict[str, set[int]] = field(default_factory=lambda: {f: set() for f in FAMILLES_IDS})
    pieces_bric20: set[int] = field(default_factory=set)


# /PART/12, espaces de fin tolérés. Le mot-clé seul : une pièce se déclare
# toujours ainsi, sans sous-type. Appliqué à UNE ligne de mot-clé (K9).
_PART = re.compile(r"/PART/(\d+)[ \t]*\r?", re.I)
_BRIC20 = re.compile(r"/(?:BRIC20|SHEL16)/(\d+)(?:/\d+)?[ \t]*\r?", re.I)

# Début d'une ligne de mot-clé, sauf la toute première ligne du texte. Motif
# LITTÉRAL : le moteur le cherche comme une sous-chaîne, sans tester chaque
# début de ligne (K9).
_DEBUT_MOT_CLE = re.compile(r"\n/")


def _motif_famille(famille: str) -> re.Pattern:
    """Identifiant d'une famille : premier segment NUMÉRIQUE après le nom.

    /SURF/PART/EXT/101 -> 101 ; /INTER/TYPE19/201 -> 201 ; /GRNOD/NODE/5 -> 5.
    Les segments intermédiaires commencent par une lettre (TYPE19 compris).
    Appliqué avec `match` à une ligne de mot-clé (K9).
    """
    return re.compile(rf"/{famille}(?:/[A-Za-z_][A-Za-z0-9_]*)*/(\d+)", re.I)


_MOTIFS_FAMILLES = {famille: _motif_famille(famille) for famille in FAMILLES_IDS}


def _lignes_de_mots_cles(texte: str):
    """(position du début, texte de la ligne) de chaque ligne commençant par « / ».

    Une seule recherche littérale sur le texte entier (K9) ; la ligne est
    rendue sans son saut de ligne (un « \r » final éventuel reste, les motifs
    le tolèrent).
    """
    debuts = [0] if texte.startswith("/") else []
    debuts.extend(m.start() + 1 for m in _DEBUT_MOT_CLE.finditer(texte))
    for debut in debuts:
        fin = texte.find("\n", debut)
        yield debut, texte[debut:fin if fin >= 0 else len(texte)]


def recenser(texte: str) -> Recensement:
    """Pièces et identifiants pris dans le texte d'un deck (K9).

    Le titre d'une pièce est la première ligne non commentée qui suit son
    /PART, prise entière et débarrassée de ses espaces de bord. Si c'est un
    autre mot-clé, le titre est vide. Aucune colonne n'est supposée : /PART
    n'est pas décrit par le catalogue (voir l'en-tête).

    Seules les lignes de mot-clé sont examinées ; le numéro de ligne d'une
    pièce est compté par `str.count` entre deux mots-clés (boucle en C).
    """
    recensement = Recensement()
    numero = 1
    position = 0
    for debut, ligne in _lignes_de_mots_cles(texte):
        for famille, motif in _MOTIFS_FAMILLES.items():
            correspondance = motif.match(ligne)
            if correspondance:
                recensement.ids[famille].add(int(correspondance.group(1)))
        quadratique = _BRIC20.fullmatch(ligne)
        if quadratique:
            recensement.pieces_bric20.add(int(quadratique.group(1)))
        piece = _PART.fullmatch(ligne)
        if piece:
            numero += texte.count("\n", position, debut)
            position = debut
            recensement.pieces.append(Piece(
                id=int(piece.group(1)),
                titre=_titre_suivant(texte, debut + len(ligne)),
                ligne=numero,
            ))
    return recensement


# Au-delà, on cesse de chercher le titre : une carte /PART a trois lignes et
# quelques commentaires, jamais davantage.
_FENETRE_TITRE = 4000


def controler_surfaces_maillage(contact: Contact, pieces: dict[str, list[int]], recensement: Recensement) -> list[str]:
    """Erreur 651 : les surfaces automatiques par pièce ne traitent pas BRIC20/SHEL16."""
    motifs = []
    for groupe in contact.groupes:
        if normaliser_mot_cle(groupe.mot_cle) not in ("/SURF/PART", "/SURF/PART/EXT", "/SURF/PART/ALL"):
            continue
        incompatibles = sorted(set(pieces.get(groupe.role, ())) & recensement.pieces_bric20)
        if incompatibles:
            motifs.append(f"Groupe {groupe.nom} : {groupe.mot_cle} incompatible avec BRIC20/SHEL16 "
                          f"sur les pièces {', '.join(map(str, incompatibles))} (Radioss 651). "
                          "Choisir un maillage ou une formulation de contact compatible.")
    return motifs


def _titre_suivant(texte: str, debut: int) -> str:
    """Première ligne non commentée après `debut`, ou vide si c'est un mot-clé."""
    for ligne in texte[debut:debut + _FENETRE_TITRE].split("\n")[1:]:
        ligne = ligne.rstrip("\r")
        if ligne.startswith("#") or ligne.startswith("$"):
            continue
        if ligne.startswith("/"):
            return ""
        return ligne.strip()
    return ""


# =============================================================================
# Attribution des identifiants (K5)
# =============================================================================

@dataclass
class Attribution:
    """Identifiants attribués : par clé de groupe, et par nom d'interface."""

    groupes: dict[str, int] = field(default_factory=dict)
    interfaces: dict[str, int] = field(default_factory=dict)


def premier_libre(utilises: set[int], base: int) -> int:
    """Premier identifiant STRICTEMENT supérieur à `base` et absent de `utilises`.

    >>> premier_libre({101, 102, 104}, 100)
    103
    """
    candidat = base + 1
    while candidat in utilises:
        candidat += 1
    return candidat


def attribuer_ids(contact: Contact, recensement: Recensement,
                  base_surf: int, base_grnod: int, base_inter: int,
                  base_grbric: int | None = None,
                  existants: dict[str, int] | None = None) -> Attribution:
    """Attribue un identifiant à chaque groupe et à chaque interface (K5).

    Les groupes sont servis dans l'ordre de la recette, puis les interfaces.
    Chaque identifiant attribué est aussitôt compté comme pris, pour que deux
    cartes de la même insertion ne reçoivent jamais le même. Un groupe de
    `existants` garde le numéro de la carte déjà présente (K13).
    """
    existants = existants or {}
    pris = {famille: set(ids) for famille, ids in recensement.ids.items()}
    for famille in FAMILLES_IDS:
        pris.setdefault(famille, set())
    bases = {"SURF": base_surf, "GRNOD": base_grnod, "INTER": base_inter,
             "GRBRIC": base_grnod if base_grbric is None else base_grbric}

    attribution = Attribution()
    for groupe in contact.groupes:
        famille = groupe.famille
        if groupe.nom in existants:
            attribution.groupes[groupe.nom] = existants[groupe.nom]     # K13
            continue
        if famille not in bases:
            continue                        # refusé par controler_structure
        identifiant = premier_libre(pris[famille], bases[famille])
        pris[famille].add(identifiant)
        attribution.groupes[groupe.nom] = identifiant
    for interface in contact.interfaces:
        identifiant = premier_libre(pris["INTER"], bases["INTER"])
        pris["INTER"].add(identifiant)
        attribution.interfaces[interface.nom] = identifiant
    return attribution


def conflits(contact: Contact, attribution: Attribution, recensement: Recensement,
             existants=()) -> list[str]:
    """Identifiants en collision, avec le deck ou entre eux. Vide si aucun.

    Sert quand l'utilisateur a modifié à la main un identifiant proposé. Les
    groupes `existants` (K13) sont dans le deck par définition : non contrôlés.
    """
    motifs: list[str] = []
    vus: dict[str, dict[int, str]] = {f: {} for f in FAMILLES_IDS}

    def controler(famille: str, identifiant: int | None, quoi: str) -> None:
        if identifiant is None or identifiant <= 0:
            motifs.append(f"{quoi} : aucun identifiant valide.")
            return
        if identifiant in recensement.ids.get(famille, set()):
            motifs.append(f"{quoi} : l'identifiant {identifiant} est déjà pris dans le "
                          f"deck (/{famille}).")
        elif identifiant in vus[famille]:
            motifs.append(f"{quoi} : l'identifiant {identifiant} est déjà attribué à "
                          f"{vus[famille][identifiant]}.")
        vus[famille][identifiant] = quoi

    for groupe in contact.groupes:
        if groupe.famille in vus and groupe.nom not in existants:
            controler(groupe.famille, attribution.groupes.get(groupe.nom), f"Groupe {groupe.nom}")
    for interface in contact.interfaces:
        controler("INTER", attribution.interfaces.get(interface.nom),
                  f"Interface « {interface.nom} »")
    return motifs


# =============================================================================
# Composition (K8)
# =============================================================================

@dataclass
class Affectation:
    """Ce que l'insertion fournit à une recette.

    `pieces` : identifiants de pièces par nom de rôle. `valeurs` : valeurs des
    paramètres, dans l'unité du paramètre ; un paramètre absent prend sa
    valeur par défaut, et reste blanc s'il n'en a pas. `existants` : numéro
    de la carte déjà présente dans le deck, par clé de groupe (K13).
    """

    pieces: dict[str, list[int]]
    attribution: Attribution
    valeurs: dict[str, float] = field(default_factory=dict)
    existants: dict[str, int] = field(default_factory=dict)


def valeur_de(parametre: ParametreContact, affectation: Affectation) -> float | None:
    """Valeur retenue pour un paramètre : saisie, sinon défaut, sinon None."""
    if parametre.nom in affectation.valeurs:
        return affectation.valeurs[parametre.nom]
    return parametre.defaut


def manquants(contact: Contact, affectation: Affectation) -> list[str]:
    """Libellés des paramètres utilisés mais sans valeur (champ laissé blanc)."""
    utilises: list[str] = []
    for interface in contact.interfaces:
        for ligne in interface.lignes:
            for source in ligne.sources:
                genre, argument = decomposer_source(source)
                if genre == "parametre" and argument not in utilises:
                    utilises.append(argument)
    resultat = []
    for nom in utilises:
        parametre = contact.parametre(nom)
        if parametre is not None and valeur_de(parametre, affectation) is None:
            resultat.append(parametre.libelle or parametre.nom)
    return resultat


def titre_groupe(contact: Contact, groupe: GroupeContact) -> str:
    """Titre de la carte d'un groupe : « Balistique - Projectile (SURF/PART/EXT) »."""
    role = contact.role(groupe.role)
    libelle = role.libelle if role is not None else groupe.role
    return f"{contact.nom} - {libelle} ({groupe.mot_cle.lstrip('/')})"


def titre_interface(contact: Contact, interface: InterfaceContact) -> str:
    """Titre d'une carte d'interface : « Balistique - Projectile / cible »."""
    return f"{contact.nom} - {interface.nom}"


def controler_affectation(contact: Contact, affectation: Affectation) -> list[str]:
    """Motifs de refus tenant aux pièces et aux valeurs saisies. Vide si OK.

    - un rôle cité par un groupe sans aucune pièce (K8) ;
    - une pièce présente deux fois dans un rôle ou dans deux rôles (K11) ;
    - un identifiant de pièce non positif ;
    - une valeur non entière pour un paramètre entier : elle serait refusée
      plus tard par le champ, avec un message moins clair.
    Sert à l'assistant d'insertion pour dire tout ce qui manque en une fois ;
    `composer` le rappelle avant d'écrire quoi que ce soit.
    """
    motifs: list[str] = []
    for nom_role in dict.fromkeys(g.role for g in contact.groupes if g.nom not in affectation.existants):
        if not affectation.pieces.get(nom_role):
            role = contact.role(nom_role)
            motifs.append(f"Aucune pièce n'est affectée au rôle "
                          f"« {role.libelle if role else nom_role} » (K8).")
    vues: dict[int, str] = {}
    for nom_role, pieces in affectation.pieces.items():
        role = contact.role(nom_role)
        libelle = role.libelle if role else nom_role
        for piece in pieces:
            if int(piece) <= 0:
                motifs.append(f"Rôle « {libelle} » : identifiant de pièce invalide ({piece}).")
                continue
            if int(piece) in vues:
                autre = vues[int(piece)]
                motifs.append(
                    f"La pièce {int(piece)} est affectée deux fois au rôle « {libelle} » (K11)."
                    if autre == libelle else
                    f"La pièce {int(piece)} est affectée aux rôles « {autre} » et "
                    f"« {libelle} » : une pièce ne peut tenir qu'un rôle (K11)."
                )
                continue
            vues[int(piece)] = libelle
    for parametre in contact.parametres:
        valeur = affectation.valeurs.get(parametre.nom)
        if (parametre.type == "entier" and valeur is not None
                and float(valeur) != int(float(valeur))):
            motifs.append(f"Paramètre « {parametre.libelle} » : un entier est attendu, "
                          f"reçu {valeur:g}.")
    return motifs


def composer(
    contact: Contact,
    catalogue: Catalogue,
    unites_deck: SystemeUnites,
    table_unites: dict,
    affectation: Affectation,
) -> str:
    """Compose le texte complet à insérer : groupes, puis interfaces (K8).

    `unites_deck` : unités d'entrée du deck (rad_unites). `table_unites` : la
    table {symbole: Unite} du schéma des matériaux. Lève ErreurContacts (ou
    ErreurRadEdit d'un module appelé) avec un message qui nomme la carte et le
    champ. Le texte retourné ne se termine pas par un saut de ligne.
    """
    motifs = problemes(contact, catalogue, table_unites)
    if motifs:
        raise ErreurContacts(
            f"Recette « {contact.nom} » inutilisable :\n- " + "\n- ".join(motifs[:8])
            + (f"\n(et {len(motifs) - 8} autre(s))" if len(motifs) > 8 else "")
        )
    motifs = controler_affectation(contact, affectation)
    if motifs:
        raise ErreurContacts("Insertion impossible :\n- " + "\n- ".join(motifs))

    blocs: list[str] = []
    for groupe in contact.groupes:
        if groupe.nom in affectation.existants:
            continue                                                    # K13
        blocs.append(_composer_groupe(contact, catalogue, groupe, affectation))
    for interface in contact.interfaces:
        blocs.append(_composer_interface(contact, catalogue, unites_deck, table_unites,
                                         interface, affectation))
    return "\n".join(blocs)


def _identifiant(attribution: dict[str, int], cle: str, quoi: str) -> int:
    """Identifiant attribué, ou ErreurContacts qui nomme la carte (K8)."""
    identifiant = attribution.get(cle)
    if identifiant is None or identifiant <= 0:
        raise ErreurContacts(f"{quoi} : aucun identifiant attribué.")
    return identifiant


def _composer_groupe(contact: Contact, catalogue: Catalogue, groupe: GroupeContact,
                     affectation: Affectation) -> str:
    """Mot-clé avec identifiant, ligne de titre, puis liste des pièces."""
    quoi = f"Groupe {groupe.nom}"
    pieces = affectation.pieces.get(groupe.role, [])
    if not pieces:
        role = contact.role(groupe.role)
        raise ErreurContacts(
            f"{quoi} : aucune pièce n'est affectée au rôle "
            f"« {role.libelle if role else groupe.role} »."
        )
    identifiant = _identifiant(affectation.attribution.groupes, groupe.nom, quoi)
    carte = carte_de(catalogue, groupe.mot_cle)
    gabarit_titre, liste = description_groupe(carte)          # contrôlé par problemes()

    lignes = [f"{groupe.mot_cle}/{identifiant}"]              # K7
    if contact.avec_commentaires and gabarit_titre.commentaire:
        lignes.append(gabarit_titre.commentaire)
    lignes.append(_ligne(gabarit_titre, [titre_groupe(contact, groupe)], quoi))
    if contact.avec_commentaires and liste.commentaire:
        lignes.append(liste.commentaire)
    par_ligne = liste.par_ligne
    for debut in range(0, len(pieces), par_ligne):
        morceau = pieces[debut:debut + par_ligne]
        texte = ""
        for piece in morceau:
            if int(piece) <= 0:
                raise ErreurContacts(f"{quoi} : identifiant de pièce invalide ({piece}).")
            valeur = valider_valeur(str(int(piece)), liste.champ)
            texte += valeur.ljust(liste.champ.largeur) if liste.champ.a_gauche \
                else valeur.rjust(liste.champ.largeur)
        lignes.append(texte)
    return "\n".join(lignes)


def _ligne(gabarit: Gabarit, valeurs: list[str], quoi: str) -> str:
    """Une ligne mise en colonnes par rad_insertion, erreurs préfixées de `quoi`."""
    try:
        return formater_ligne(LigneProposee(gabarit=gabarit, valeurs=tuple(valeurs)))
    except ErreurRadEdit as erreur:
        raise ErreurContacts(f"{quoi} : {erreur}") from erreur


def _composer_interface(contact: Contact, catalogue: Catalogue, unites_deck: SystemeUnites,
                        table_unites: dict, interface: InterfaceContact,
                        affectation: Affectation) -> str:
    """Carte /INTER : chaque champ reçoit la valeur de sa source."""
    quoi = f"Interface « {interface.nom} »"
    identifiant = _identifiant(affectation.attribution.interfaces, interface.nom, quoi)
    carte = carte_de(catalogue, interface.mot_cle)
    proposees: list[LigneProposee] = []
    suite, motifs = lignes_a_ecrire(carte, interface,
                                    {p.nom: valeur_de(p, affectation) for p in contact.parametres})
    if motifs:
        raise ErreurContacts(f"{quoi} : " + "\n- ".join(motifs))
    for gabarit, ligne in suite:                                        # K15
        if ligne is None:
            proposees.append(LigneProposee(gabarit=gabarit))
            continue
        valeurs = []
        for champ, source in zip(gabarit.champs, ligne.sources):
            valeurs.append(_texte_source(contact, interface, champ, source, unites_deck,
                                         table_unites, affectation))
        proposees.append(LigneProposee(gabarit=gabarit, valeurs=tuple(valeurs)))
    try:
        return composer_carte(f"{interface.mot_cle}/{identifiant}", proposees,
                              contact.avec_commentaires)
    except ErreurRadEdit as erreur:
        raise ErreurContacts(f"{quoi} : {erreur}") from erreur


def _texte_source(contact: Contact, interface: InterfaceContact, champ: Champ, source: str,
                  unites_deck: SystemeUnites, table_unites: dict,
                  affectation: Affectation) -> str:
    """Texte à écrire dans un champ selon sa source. Vide = champ blanc (S3)."""
    quoi = f"Interface « {interface.nom} », champ {champ.etiquette or champ.nom}"
    genre, argument = decomposer_source(source)
    if genre == "vide":
        return ""
    if genre == "titre":
        return titre_interface(contact, interface)
    if genre == "fixe":
        return argument.strip()                     # validé par formater_ligne (S1)
    if genre == "groupe":
        return str(_identifiant(affectation.attribution.groupes, argument, quoi))
    # genre == "parametre" : les autres ont été refusés par problemes().
    parametre = contact.parametre(argument)
    valeur = valeur_de(parametre, affectation)
    if valeur is None:
        return ""
    unite = table_unites[parametre.unite]
    dans_le_deck = convertir(float(valeur), unite.facteur, unite.exposants, unites_deck)
    try:
        return formater_nombre(dans_le_deck, champ.type, champ.largeur,
                               champ.etiquette or champ.nom)
    except ErreurRadEdit as erreur:
        raise ErreurContacts(f"{quoi} : {erreur}") from erreur


def affectation_fictive(contact: Contact, base_surf: int, base_grnod: int,
                        base_inter: int, base_grbric: int | None = None) -> Affectation:
    """Affectation d'aperçu : pièce n° k pour le k-ième rôle, deck vide.

    Sert à l'éditeur de recettes, pour montrer la forme exacte du texte. Les
    pièces et les identifiants sont FICTIFS : l'interface doit le dire.
    """
    pieces = {role.nom: [rang] for rang, role in enumerate(contact.roles, 1)}
    attribution = attribuer_ids(contact, Recensement(), base_surf, base_grnod, base_inter, base_grbric)
    return Affectation(pieces=pieces, attribution=attribution)

