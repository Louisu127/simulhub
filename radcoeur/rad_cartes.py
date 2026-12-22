"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Construire la description des cartes RADIOSS à partir des fichiers `.cfg`
livrés avec OpenRADIOSS (dossier `hm_cfg_files`, celui que désigne la variable
d'environnement RAD_CFG_PATH).

Une « carte » est une option du langage RADIOSS : /PART, /MAT/LAW2, /INTER/TYPE7.
Pour chacune, ce module produit :
  - ses alias, c'est-à-dire les mots-clés tels qu'on les écrit dans un `.rad` ;
  - ses « gabarits », c'est-à-dire les découpages en colonnes de ses lignes de
    données, avec le nom, le type et la largeur de chaque champ.

C'est la seule source de savoir de RadEdit sur le langage RADIOSS. Rien n'est
codé en dur ici : tout vient des `.cfg` de l'installation de l'utilisateur.

PLACE DANS L'ARCHITECTURE
-------------------------
Depuis le chantier R (2026-12-18), ce module vit dans le paquet commun
`radcoeur/`, à la racine de SimulHub. Il est importé par RadEdit
(outils/RadEdit, statut Legacy) et par SimulHub. Les imports entre modules du
paquet sont relatifs (`from .rad_cartes import ...`). Règles du paquet :
radcoeur/__init__.py (RC1–RC4).

    rad_cartes.py   <-- CE MODULE : lit les .cfg, ne connaît aucun .rad
    rad_deck.py         lit un .rad, l'associe aux cartes de ce module
    rad_gui.py          interface ; ne contient aucune logique de langage
    rad_config.ini      chemins, chaîne de versions, préférences

COMMENT LES .cfg SONT ORGANISÉS (indispensable pour comprendre la suite)
-----------------------------------------------------------------------
Sous `hm_cfg_files/config/CFG/` se trouvent des dossiers de version :
radioss41, radioss51, ..., radioss2025, radioss2026. Ces dossiers ne sont PAS
des copies complètes : ce sont des INCRÉMENTS. `radioss2026` ne contient que ce
qui a changé cette année-là (61 fichiers) ; la définition de /NODE, inchangée
depuis toujours, n'existe que dans `radioss41`.

En revanche, chaque version possède un INDEX COMPLET : `data_hierarchy.cfg`.
Celui de radioss2026 recense 702 cartes, y compris celles dont le fichier vit
dans un dossier bien plus ancien. Chaque entrée donne :

    HIERARCHY {
        KEYWORD    = MAT_ELASTO_PLASTIC;
        TITLE      = "law 2 mats";
        FILE       = "MAT/matl2_plas.cfg";
        USER_NAMES = (PLAS_JOHNS,PLAS_ZERIL,LAW2,LAW02);
    }

`USER_NAMES` donne les mots-clés tels qu'écrits dans un `.rad`.

Un fichier de carte contient ensuite un ou plusieurs blocs `FORMAT(version)`,
chacun décrivant la mise en page pour une version donnée :

    FORMAT(radioss100) {
        COMMENT("#                  E                  Nu");
        CARD("%20lg%20lg",MAT_E,MAT_NU);
    }

Le `CARD` donne la largeur et le type de chaque colonne, le `COMMENT` qui le
précède donne les noms de colonnes alignés sur ces mêmes largeurs.

INVARIANTS
----------
  C1  Ce module ne lit QUE des fichiers `.cfg`. Il n'ouvre jamais un `.rad`,
      n'importe pas Qt, ne lance aucun processus, n'écrit rien sur le disque.
  C2  L'ordre chronologique des versions n'est JAMAIS calculé : il est fourni
      par l'appelant, qui le lit dans `rad_config.ini`. Un tri numérique ou
      alphabétique classerait `radioss2612` avant `radioss2017` et fausserait
      silencieusement toute la chaîne de résolution. C'est précisément le genre
      de panne sans message qu'on refuse.
  C3  La résolution d'un fichier de carte remonte la chaîne du plus récent au
      plus ancien ; la PREMIÈRE occurrence trouvée gagne. C'est le mécanisme du
      lecteur d'OpenRADIOSS lui-même.
  C4  Dans un fichier de carte, le bloc `FORMAT` retenu est le plus récent
      INFÉRIEUR OU ÉGAL à la version cible. Un `FORMAT(radioss2026)` est ignoré
      si l'utilisateur travaille en 2024.
  C5  Les conditions (`if` / `else`) présentes dans un bloc `FORMAT` ne sont PAS
      interprétées À LA LECTURE (voir C12 pour ce qui en est gardé). Tous les `CARD` du bloc sont collectés, quelle que soit leur
      branche, et la carte est marquée `complete = False`. Reproduire la logique
      conditionnelle du lecteur serait un projet à part entière ; l'appariement
      d'une ligne réelle contre l'ensemble des gabarits donne le même service
      pour une fraction du coût.
  C6  Aucune description approximative. Un gabarit dont UN champ n'a pas pu être
      lu (largeur absente, type inconnu) est rejeté en entier. Mieux vaut aucune
      aide qu'un repère de colonne faux.
      Les ESPACES littéraux placés entre deux champs (« %20lg          %10d »)
      sont des colonnes vides que le lecteur saute : ils décalent les champs
      suivants et doivent être comptés. Tout autre caractère littéral fait
      rejeter le gabarit. (Corrigé en 0.3 : jusque-là ces espaces étaient
      ignorés, ce qui décalait de dix colonnes, sans message, les derniers
      champs de 264 gabarits sur 4010 en radioss2026 — dont /INTER/TYPE2,
      /FAIL/BIQUAD avant 2026 et /MAT/LAW36.)
  C7  Les `.cfg` ne sont jamais copiés ni modifiés : ils sont lus en place, à
      l'emplacement déclaré dans `rad_config.ini`. L'outil suit ainsi
      automatiquement les mises à jour d'OpenRADIOSS, et la licence Siemens qui
      couvre ces fichiers n'est pas mise en cause.
  C10 LISTES DE CELLULES (0.4). Une instruction CELL_LIST(compteur, "%10d",
      NOM, 50) décrit une suite de valeurs de même format, rangées autant par
      ligne que la largeur le permet (ici cinq), sur autant de lignes qu'il
      faut. C'est ainsi que LAW36 liste les identifiants de ses courbes. Elles
      sont décrites à part des gabarits (`Carte.listes`), avec leur compteur et
      leur commentaire, et n'entrent PAS dans l'appariement ligne par ligne :
      une ligne de cinq entiers ressemble à trop de choses. La carte reste
      marquée incomplète (C5), comme avant.
  C11 LISTES LIBRES D'IDENTIFIANTS (0.5). Une instruction
      FREE_OBJECT_LIST("%10d", ids, negativeIds[, largeur]) décrit une suite
      d'identifiants sans compteur : c'est ainsi que /SURF/PART/EXT,
      /SURF/PART/ALL et /GRNOD/PART listent leurs pièces. Elles sont rangées
      dans `Carte.listes` comme les CELL_LIST (C10), avec un compteur VIDE,
      et comme elles n'entrent pas dans l'appariement. Sans largeur de ligne
      explicite, 100 colonnes (même règle que C10) : dix identifiants de dix
      colonnes par ligne. Une même liste citée dans plusieurs branches d'un
      bloc conditionnel n'est retenue qu'une fois.
      Le second nom (negativeIds, identifiants précédés d'un signe moins
      pour une orientation inversée) n'est pas décrit : RadEdit n'écrit que
      des identifiants positifs.
  C12 (0.7, M6) CHAQUE GABARIT GARDE LA CONDITION de sa branche, en texte
      (`Gabarit.condition`, vide = toujours présent). `condition_remplie`
      l'évalue pour qui ÉCRIT une carte : une ligne facultative vide n'est pas
      sans effet, elle décale toutes les suivantes. L'appariement (C5) et
      `complete` ne changent pas. Une condition illisible rend None, jamais
      une réponse devinée.
  C13 (0.7, M6) `lire_choix` lit les valeurs documentées d'un indicateur (blocs
      RADIO / ADD de la partie GUI). Cette liste INFORME, elle ne refuse rien :
      elle est parfois incomplète (Igap = 5 de /INTER/TYPE25 radioss2026 a sa
      ligne dans FORMAT, mais pas son choix).
  C14 (0.8, M5) LE STARTER LIT UNE CARTE AU FORMAT DE LA VERSION DU /BEGIN, pas
      au plus récent. `Catalogue.pour_version(2025)` rend le catalogue relu
      à cette version (gardé en mémoire). Une carte écrite au format 2026 dans
      un fichier 2025 peut avoir des champs ignorés ou des lignes en trop, sans
      message. Version inconnue de la chaîne, ou plus récente que ce catalogue :
      le catalogue lui-même, faute de mieux.
  C8  Les cartes du MOTEUR (`_0001.rad` : /RUN, /PRINT, /ANIM, /MON) ne sont pas
      décrites par les `.cfg`, qui ne couvrent que le starter. Elles viennent
      d'une table déclarée à la main dans `rad_config.ini` et produisent des
      objets `Carte` identiques, pour que le reste du programme n'ait pas à
      savoir d'où vient une description.

================================================================================
"""

from __future__ import annotations

import operator
import re
from dataclasses import dataclass, field
from pathlib import Path

__version__ = "0.8"  # 0.8 (2026-12-22, M5) : catalogue à la version d'un fichier (C14) ; 0.7 (2026-12-22, M6) : condition de chaque gabarit (C12), choix documentés (C13) ; 0.6 (2026-12-18) : déplacé dans radcoeur/ (chantier R)


class ErreurRadEdit(Exception):
    """Racine de toutes les erreurs de RadEdit. L'interface n'attrape que ça."""


class ErreurCartes(ErreurRadEdit):
    """Dossier de configuration introuvable, index illisible, version inconnue."""


# =============================================================================
# Modèle de données
# =============================================================================

# Types de champs rencontrés dans les gabarits des .cfg, relevés sur l'ensemble
# du dépôt OpenRADIOSS. Les trois premiers couvrent plus de 99 % des cas.
TYPES_CHAMPS = {
    "lg": "reel",     # double précision
    "lf": "reel",
    "d": "entier",
    "u": "entier",    # entier non signé
    "s": "texte",
    "mesh": "texte",  # identifiant d'entité de maillage
}


@dataclass(frozen=True)
class Champ:
    """Une colonne d'une ligne de données.

    `debut` et `largeur` sont exprimés en caractères, pas en octets : les `.rad`
    sont en ASCII, mais un commentaire peut contenir de l'accentué.

    `etiquette` est le nom lisible extrait de la ligne COMMENT située au-dessus
    du CARD dans le `.cfg` (par exemple "RHO_I"). Il est souvent plus parlant
    que `nom`, qui est l'identifiant interne du lecteur (par exemple "MAT_RHO").
    Il peut être vide si aucun COMMENT n'accompagnait le CARD.
    """

    nom: str
    type: str          # une valeur de TYPES_CHAMPS
    debut: int         # colonne de début, comptée à partir de 0
    largeur: int       # toujours positive ; l'alignement est dans `a_gauche`
    a_gauche: bool     # une largeur négative dans le .cfg signifie « aligné à gauche »
    etiquette: str = ""

    @property
    def fin(self) -> int:
        """Colonne suivant la dernière du champ (bornes à la Python)."""
        return self.debut + self.largeur

    def contient(self, colonne: int) -> bool:
        """Vrai si `colonne` (comptée à partir de 0) tombe dans ce champ."""
        return self.debut <= colonne < self.fin


@dataclass(frozen=True)
class Gabarit:
    """Une mise en page possible pour une ligne de données d'une carte.

    Une carte a souvent plusieurs gabarits : ses lignes successives, et parfois
    des variantes issues de branches conditionnelles (C5). C'est l'appariement
    avec la ligne réellement écrite qui tranche, pas ce module.
    """

    format: str            # le gabarit brut, par exemple "%20lg%20lg"
    champs: tuple[Champ, ...]
    commentaire: str = ""  # la ligne COMMENT associée, telle quelle
    # Condition de la branche du .cfg (C12), « (Icurv==1 || Icurv==2) ».
    # Exclue de la comparaison : la même mise en page reste la même.
    condition: str = field(default="", compare=False)

    @property
    def largeur_totale(self) -> int:
        """Longueur d'une ligne entièrement remplie selon ce gabarit.

        Le résultat est mémorisé dans `_largeur` à la construction : `apparier`
        consulte cette valeur pour chaque gabarit et chaque ligne, soit près de
        trois cent mille fois sur un maillage de 145 000 lignes. Recalculée à
        chaque accès, elle pesait plusieurs pourcents du temps d'analyse.
        """
        return self._largeur

    def __post_init__(self) -> None:
        # `object.__setattr__` parce que la classe est figée.
        object.__setattr__(
            self, "_largeur", self.champs[-1].fin if self.champs else 0
        )

    def champ_a(self, colonne: int) -> Champ | None:
        """Le champ qui occupe cette colonne, ou None si on est hors des champs."""
        for c in self.champs:
            if c.contient(colonne):
                return c
        return None


@dataclass(frozen=True)
class ListeCellules:
    """Une liste de valeurs de même format, décrite par CELL_LIST (C10).

    `champ` décrit UNE cellule (colonne de début 0). `largeur_ligne` est la
    largeur maximale d'une ligne : 50 pour des cellules de 10 donne cinq
    valeurs par ligne. `compteur` est le nom du champ qui donne le nombre de
    valeurs (NFUNC pour LAW36).
    """

    nom: str
    compteur: str
    champ: Champ
    largeur_ligne: int
    commentaire: str = ""

    @property
    def par_ligne(self) -> int:
        """Nombre de cellules par ligne (au moins une)."""
        return max(1, self.largeur_ligne // self.champ.largeur)


@dataclass
class Carte:
    """Une option du langage RADIOSS et sa description.

    `alias` contient les mots-clés tels qu'on les écrit : pour la loi 2, ce sont
    PLAS_JOHNS, PLAS_ZERIL, LAW2, LAW02. Ils sont tous en majuscules.

    `complete` vaut False dès que la description a dû être simplifiée : bloc
    conditionnel (C5), délégation à un SUBOBJECT, ou gabarit rejeté (C6).
    L'interface doit le signaler à l'utilisateur.
    """

    cle: str                       # KEYWORD interne, identifiant unique de l'index
    titre: str = ""
    alias: tuple[str, ...] = ()
    chemin_relatif: str = ""       # tel qu'écrit dans l'index, ex. "MAT/matl2_plas.cfg"
    famille: str = ""              # premier dossier du chemin : "MAT", "PROP", "INTER"
    version_fichier: str = ""      # dossier où le fichier a finalement été trouvé (C3)
    version_format: str = ""       # bloc FORMAT retenu (C4)
    gabarits: tuple[Gabarit, ...] = ()
    sous_objets: tuple[str, ...] = ()   # noms référencés par SUBOBJECTS (voir C9)
    listes: tuple[ListeCellules, ...] = ()   # listes de cellules (C10)
    complete: bool = True
    motif_incomplet: str = ""      # explication affichable ; vide si complete

    @property
    def decrite(self) -> bool:
        """Vrai si au moins un gabarit exploitable a pu être extrait."""
        return bool(self.gabarits)


# =============================================================================
# Analyse d'un gabarit de champs
# =============================================================================

# Un champ dans un gabarit : "%20lg", "%10d", "%-100s", "%8s".
# La largeur peut être négative (alignement à gauche) et peut manquer
# entièrement ("%d", "%s") : dans ce dernier cas le champ est en format libre et
# le gabarit devient inutilisable pour un repérage en colonnes (C6).
_CHAMP = re.compile(r"%(-?\d+)?([A-Za-z]+)")


def analyser_format(gabarit: str) -> tuple[Champ, ...] | None:
    """Découpe un gabarit de CARD en champs positionnés.

    Retourne None si le gabarit n'est pas exploitable pour un repérage en
    colonnes : largeur absente sur au moins un champ, type inconnu, ou gabarit
    contenant autre chose que des champs et des espaces (C6).

    Les espaces littéraux entre les champs sont des colonnes blanches : ils
    avancent la position sans créer de champ. C'est ainsi que le `.cfg` de
    /FAIL/BIQUAD (radioss2018 à 2025) réserve dix colonnes vides avant
    FCT_IDEL :

        "%20lg%10d%10d%20lg          %10d%20lg"
         0    20  30  40  60 (vide)  70  80

    >>> [ (c.debut, c.largeur, c.type) for c in analyser_format("%20lg%10d") ]
    [(0, 20, 'reel'), (20, 10, 'entier')]
    >>> [c.debut for c in analyser_format("%10d   %10d")]
    [0, 13]
    """
    champs: list[Champ] = []
    position = 0
    curseur = 0          # indice dans la chaîne du gabarit, pas une colonne

    for correspondance in _CHAMP.finditer(gabarit):
        # Texte littéral entre la fin du champ précédent et celui-ci. Seuls
        # des espaces sont admis ; ils occupent autant de colonnes vides.
        litteral = gabarit[curseur:correspondance.start()]
        if litteral.strip():
            return None                              # « %10d/%10d » : refusé
        position += len(litteral)
        curseur = correspondance.end()

        brut_largeur, type_brut = correspondance.groups()
        if brut_largeur is None:
            return None                              # format libre : inutilisable
        type_champ = TYPES_CHAMPS.get(type_brut)
        if type_champ is None:
            return None                              # type inconnu : on refuse
        largeur = int(brut_largeur)
        champs.append(
            Champ(
                nom="",
                type=type_champ,
                debut=position,
                largeur=abs(largeur),
                a_gauche=largeur < 0,
            )
        )
        position += abs(largeur)

    if not champs:
        return None

    # Ce qui suit le dernier champ : des espaces de fin sont sans effet sur les
    # positions ; tout autre caractère rend le gabarit suspect.
    if gabarit[curseur:].strip():
        return None

    return tuple(champs)


def nommer_champs(
    champs: tuple[Champ, ...],
    noms: list[str],
    commentaire: str = "",
) -> tuple[Champ, ...]:
    """Attache à chaque champ son nom interne et son étiquette lisible.

    `noms` vient de la liste d'arguments du CARD, dans l'ordre. Il peut être
    plus court que `champs` si le .cfg est mal formé : les champs en trop
    gardent un nom vide plutôt que de décaler toute la correspondance.

    `commentaire` est la ligne COMMENT qui précédait le CARD. Comme elle est
    alignée sur les mêmes colonnes, on en extrait l'étiquette de chaque champ
    par simple découpage. C'est ce qui permet d'afficher "RHO_I" plutôt que
    l'identifiant interne "MAT_RHO".
    """
    # La ligne COMMENT commence par un dièse qui occupe la colonne 0, donc la
    # première colonne du premier champ. On le remplace par une espace pour ne
    # pas le retrouver collé à la première étiquette ("#      RHO_I").
    if commentaire.startswith("#"):
        commentaire = " " + commentaire[1:]

    resultat = []
    for indice, champ in enumerate(champs):
        nom = noms[indice] if indice < len(noms) else ""
        etiquette = commentaire[champ.debut:champ.fin].strip() if commentaire else ""
        resultat.append(
            Champ(
                nom=nom,
                type=champ.type,
                debut=champ.debut,
                largeur=champ.largeur,
                a_gauche=champ.a_gauche,
                etiquette=etiquette,
            )
        )
    return tuple(resultat)


# =============================================================================
# Lecture d'un fichier de carte
# =============================================================================

# Repérage des blocs FORMAT(version) { ... }. L'accolade fermante est trouvée
# par comptage, pas par expression régulière : les blocs contiennent des
# accolades imbriquées (conditions).
_DEBUT_FORMAT = re.compile(r"FORMAT\s*\(\s*([A-Za-z0-9_]+)\s*\)\s*\{")
_CARD = re.compile(r'\bCARD\s*\(\s*"((?:[^"\\]|\\.)*)"\s*((?:,[^;]*)?)\)\s*;')
_COMMENT = re.compile(r'\bCOMMENT\s*\(\s*"((?:[^"\\]|\\.)*)"\s*\)\s*;')
# Constructions qui signalent une description simplifiée (C5).
_CONDITIONNEL = re.compile(
    r"\b(if|else|CARD_LIST|FREE_CARD_LIST|FREE_CELL_LIST"
    r"|FREE_OBJECT_LIST|CELL_LIST|CARD_PREREAD)\b"
)
# Renvoi vers une autre description : SUBOBJECTS(SUBGRP_X,/SUBOBJECT/MATL2_PLAS_JOHNS)
# Le nom cité après /SUBOBJECT/ est un alias du catalogue (C9).
_SOUS_OBJET = re.compile(r"SUBOBJECTS?\s*\([^)]*?/SUBOBJECT/([A-Za-z0-9_]+)")


def _corps_du_format(texte: str, debut: int) -> str:
    """Extrait le contenu d'un bloc FORMAT par comptage d'accolades.

    `debut` est la position juste après l'accolade ouvrante.
    """
    profondeur = 1
    indice = debut
    while indice < len(texte) and profondeur:
        if texte[indice] == "{":
            profondeur += 1
        elif texte[indice] == "}":
            profondeur -= 1
        indice += 1
    return texte[debut:indice - 1]


def choisir_bloc_format(texte: str, chaine: list[str]) -> tuple[str, str] | None:
    """Retourne (version, corps) du bloc FORMAT le plus récent utilisable (C4).

    `chaine` est la liste des versions du plus ANCIEN au plus RÉCENT, tronquée
    à la version cible : seuls les FORMAT qui y figurent sont candidats.
    Retourne None si le fichier ne contient aucun FORMAT exploitable.
    """
    meilleur: tuple[int, str, str] | None = None
    for correspondance in _DEBUT_FORMAT.finditer(texte):
        version = correspondance.group(1)
        if version not in chaine:
            continue                       # version postérieure à la cible, ou inconnue
        rang = chaine.index(version)
        if meilleur is None or rang > meilleur[0]:
            corps = _corps_du_format(texte, correspondance.end())
            meilleur = (rang, version, corps)
    if meilleur is None:
        return None
    return meilleur[1], meilleur[2]


# --- Conditions des branches (C12) -------------------------------------------

_MASQUE = re.compile(r'"(?:[^"\\]|\\.)*"|//[^\n]*|/\*.*?\*/', re.S)
_SI = re.compile(r"\b(?:(else)\s+)?if\s*\(|\belse\b")
_JETON = re.compile(r'\s*(\|\||&&|==|!=|<=|>=|[<>!()]|-?\d+(?:\.\d+)?|"[^"]*"|[A-Za-z_]\w*)')


def _fin_de_groupe(texte: str, debut: int, ouvre: str, ferme: str) -> int:
    """Position qui suit la fermeture du groupe ouvert juste avant `debut`."""
    profondeur = 1
    while debut < len(texte) and profondeur:
        profondeur += {ouvre: 1, ferme: -1}.get(texte[debut], 0)
        debut += 1
    return debut


def _branches(corps: str) -> list[tuple[int, int, str]]:
    """Étendue (début, fin) de chaque branche if / else, et sa condition (C12).

    Une branche « else » porte la négation de toutes celles qui la précèdent.
    Une carte imbriquée appartient à plusieurs étendues : ses conditions
    s'ajoutent. Chaînes et commentaires sont masqués à longueur égale.
    """
    if "if" not in corps:
        return []
    texte = _MASQUE.sub(lambda m: " " * len(m.group()), corps)
    branches: list[tuple[int, int, str]] = []
    precedentes: dict[int, list[str]] = {}      # fin de branche -> conditions déjà vues
    for m in _SI.finditer(texte):
        suite = m.group().startswith("else")
        avant: list[str] = []
        if suite:
            avant = precedentes.get(len(texte[:m.start()].rstrip()), [])
        curseur, propre = m.end(), ""
        if m.group().endswith("("):
            curseur = _fin_de_groupe(texte, curseur, "(", ")")
            # Le texte d'origine : une chaîne comparée reste lisible.
            propre = " ".join(corps[m.end():curseur - 1].split())
        while curseur < len(texte) and texte[curseur].isspace():
            curseur += 1
        if texte[curseur:curseur + 1] == "{":
            debut, fin = curseur + 1, _fin_de_groupe(texte, curseur + 1, "{", "}")
        else:                                   # une seule instruction, sans accolades
            point = texte.find(";", curseur)
            debut, fin = curseur, len(texte) if point < 0 else point + 1
        termes = [f"!({c})" for c in avant] + ([f"({propre})"] if propre else [])
        branches.append((debut, fin, " && ".join(termes)))
        precedentes[fin] = avant + ([propre] if propre else [])
    return branches


def noms_de_condition(condition: str) -> set[str]:
    """Noms de champs cités par une condition (C12)."""
    return {j for j in _JETON.findall(condition)
            if re.fullmatch(r"[A-Za-z_]\w*", j) and j not in ("TRUE", "FALSE", "NONE")}


def condition_remplie(condition: str, valeurs: dict[str, float]) -> bool | None:
    """Vrai si la branche s'applique avec ces valeurs, None si illisible (C12).

    Un nom absent de `valeurs` vaut zéro : c'est la lecture que RADIOSS fait
    d'un champ blanc. Petite descente récursive, jamais `eval` : le texte
    vient d'un fichier extérieur.
    """
    if not condition:
        return True
    jetons, position = [], 0
    while position < len(condition.rstrip()):
        m = _JETON.match(condition, position)
        if m is None:
            return None
        jetons.append(m.group(1))
        position = m.end()
    jetons.append("")                           # fin
    rang = 0

    def lire() -> str:
        nonlocal rang
        rang += 1
        return jetons[rang - 1]

    def atome():
        jeton = lire()
        if jeton == "!":
            return not atome()
        if jeton == "(":
            resultat = ou()
            if lire() != ")":
                raise ValueError(condition)
            return resultat
        if jeton in ("TRUE", "FALSE", "NONE"):
            return float(jeton == "TRUE")
        if re.fullmatch(r"-?\d+(\.\d+)?", jeton):
            return float(jeton)
        if re.fullmatch(r"[A-Za-z_]\w*", jeton):
            return float(valeurs.get(jeton, 0) or 0)
        raise ValueError(condition)             # chaîne, opérateur mal placé

    def comparaison():
        gauche = atome()
        if jetons[rang] not in _COMPARAISONS:
            return gauche
        return _COMPARAISONS[lire()](gauche, atome())

    def et():
        resultat = comparaison()
        while jetons[rang] == "&&":
            lire()
            resultat = bool(comparaison()) and bool(resultat)
        return resultat

    def ou():
        resultat = et()
        while jetons[rang] == "||":
            lire()
            resultat = bool(et()) or bool(resultat)
        return resultat

    try:
        resultat = ou()
    except ValueError:
        return None
    return bool(resultat) if jetons[rang] == "" else None


_COMPARAISONS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, ">": operator.gt,
                 "<=": operator.le, ">=": operator.ge}

# --- Choix documentés (C13) --------------------------------------------------

_RADIO = re.compile(r"\bRADIO\s*\(\s*([A-Za-z_]\w*)[^)]*\)\s*\{")
_ADD = re.compile(r'\bADD\s*\(\s*(-?\d+)\s*,\s*"((?:[^"\\]|\\.)*)"')


def lire_choix(texte: str) -> dict[str, dict[int, str]]:
    """{champ: {valeur: libellé}} des indicateurs d'une carte (C13).

    `texte` est le contenu du .cfg, lu en place (C7). Un champ décrit deux
    fois (selon une condition) réunit ses valeurs. Les libellés sont ceux du
    fichier, en anglais.
    """
    choix: dict[str, dict[int, str]] = {}
    for m in _RADIO.finditer(texte):
        bloc = texte[m.end():_fin_de_groupe(texte, m.end(), "{", "}")]
        for valeur, libelle in _ADD.findall(bloc):
            choix.setdefault(m.group(1), {}).setdefault(int(valeur), libelle.strip())
    return choix


def extraire_gabarits(corps: str) -> tuple[tuple[Gabarit, ...], tuple[str, ...], bool, str]:
    """Extrait les gabarits et les renvois d'un corps de bloc FORMAT.

    Retourne (gabarits, sous_objets, complete, motif). `complete` est False si
    le bloc contenait des conditions ou des délégations qu'on n'interprète pas
    (C5), ou si au moins un CARD a dû être rejeté (C6).

    Les CARD de TOUTES les branches sont collectés : on ne cherche pas à savoir
    laquelle s'applique, c'est l'appariement avec la ligne réelle qui tranchera.

    `sous_objets` contient les noms cités par les instructions SUBOBJECTS, qui
    sont résolus après coup par `_etendre_sous_objets` (C9).
    """
    gabarits: list[Gabarit] = []
    rejetes = 0
    dernier_commentaire = ""
    branches = _branches(corps)                                         # C12

    # On parcourt COMMENT et CARD dans l'ordre du texte pour garder leur
    # association : un COMMENT décrit le CARD qui le suit immédiatement.
    evenements = sorted(
        [(m.start(), "commentaire", m) for m in _COMMENT.finditer(corps)]
        + [(m.start(), "carte", m) for m in _CARD.finditer(corps)]
    )

    for _, genre, correspondance in evenements:
        if genre == "commentaire":
            dernier_commentaire = correspondance.group(1)
            continue

        format_brut = correspondance.group(1)
        champs = analyser_format(format_brut)
        if champs is None:
            rejetes += 1
            dernier_commentaire = ""
            continue

        # Les arguments du CARD, après le gabarit : ce sont les noms internes.
        arguments = correspondance.group(2).lstrip(",")
        noms = [a.strip() for a in arguments.split(",")] if arguments.strip() else []
        gabarits.append(
            Gabarit(
                format=format_brut,
                champs=nommer_champs(champs, noms, dernier_commentaire),
                commentaire=dernier_commentaire,
                condition=" && ".join(c for debut, fin, c in branches
                                      if debut <= correspondance.start() < fin),
            )
        )
        dernier_commentaire = ""

    sous_objets = tuple(dict.fromkeys(_SOUS_OBJET.findall(corps)))

    motifs = []
    if _CONDITIONNEL.search(corps):
        motifs.append("description conditionnelle non interprétée")
    if rejetes:
        motifs.append(f"{rejetes} ligne(s) au format libre, non positionnable(s)")
    return tuple(gabarits), sous_objets, not motifs, " ; ".join(motifs)


# CELL_LIST(compteur, "format", NOM, largeur). « \b » écarte FREE_CELL_LIST,
# dont le format est libre et donc non positionnable (C6).
_CELL_LIST = re.compile(
    r'\bCELL_LIST\s*\(\s*([A-Za-z0-9_]+)\s*,\s*"([^"]*)"\s*,\s*'
    r'([A-Za-z0-9_]+)\s*(?:,\s*(\d+)\s*)?\)'
)


# FREE_OBJECT_LIST("format", NOM[, NOM_NEGATIFS][, largeur]) (C11). Le second
# nom, facultatif, désigne les identifiants négatifs ; il n'est pas retenu.
_FREE_OBJECT_LIST = re.compile(
    r'\bFREE_OBJECT_LIST\s*\(\s*"([^"]*)"\s*,\s*([A-Za-z0-9_]+)\s*'
    r'(?:,\s*[A-Za-z_][A-Za-z0-9_]*\s*)?(?:,\s*(\d+)\s*)?\)'
)


def extraire_listes(corps: str) -> tuple[ListeCellules, ...]:
    """Extrait les listes de cellules d'un corps de bloc FORMAT (C10, C11).

    Chaque liste reçoit le COMMENT qui la précède immédiatement. Une liste dont
    le format de cellule n'est pas positionnable est ignorée (C6). Sans largeur
    de ligne explicite, on retient 100 colonnes, la largeur usuelle d'une
    ligne RADIOSS.

    Les listes libres d'identifiants (FREE_OBJECT_LIST, C11) ont un compteur
    vide. Citées dans plusieurs branches d'un bloc conditionnel, elles ne sont
    retenues qu'une fois : sans cela /SURF/PART décrirait deux listes « ids »
    et l'appelant ne saurait laquelle remplir.
    """
    evenements = sorted(
        [(m.start(), "commentaire", m) for m in _COMMENT.finditer(corps)]
        + [(m.start(), "carte", m) for m in _CARD.finditer(corps)]
        + [(m.start(), "liste", m) for m in _CELL_LIST.finditer(corps)]
        + [(m.start(), "liste_libre", m) for m in _FREE_OBJECT_LIST.finditer(corps)]
    )
    listes: list[ListeCellules] = []
    libres_vues: set[tuple[str, str]] = set()       # (nom, format), pour C11
    dernier_commentaire = ""
    for _, genre, correspondance in evenements:
        if genre == "commentaire":
            dernier_commentaire = correspondance.group(1)
            continue
        if genre == "liste":
            compteur, format_brut, nom, largeur = correspondance.groups()
        elif genre == "liste_libre":
            format_brut, nom, largeur = correspondance.groups()
            compteur = ""
            if (nom, format_brut) in libres_vues:
                dernier_commentaire = ""
                continue
            libres_vues.add((nom, format_brut))
        else:
            dernier_commentaire = ""
            continue
        champs = analyser_format(format_brut)
        if champs is not None and len(champs) == 1:
            champ = nommer_champs(champs, [nom], "")[0]
            listes.append(ListeCellules(
                nom=nom, compteur=compteur, champ=champ,
                largeur_ligne=int(largeur) if largeur else 100,
                commentaire=dernier_commentaire,
            ))
        dernier_commentaire = ""
    return tuple(listes)


# =============================================================================
# Index et catalogue
# =============================================================================

# Un bloc HIERARCHY de data_hierarchy.cfg. On ne lit que les quatre clés utiles,
# et on ne cherche pas à reconstruire l'arbre : la structure hiérarchique sert
# au lecteur d'OpenRADIOSS, pas à nous.
_CLE_HIERARCHIE = re.compile(r"\bKEYWORD\s*=\s*([A-Za-z0-9_]+)\s*;")
_TITRE = re.compile(r'\bTITLE\s*=\s*"([^"]*)"\s*;')
_FICHIER = re.compile(r'\bFILE\s*=\s*"([^"]*)"\s*;')
_ALIAS = re.compile(r"\bUSER_NAMES\s*=\s*\(([^)]*)\)\s*;", re.S)


@dataclass
class Catalogue:
    """L'ensemble des cartes connues pour une version donnée.

    Construit par `charger_catalogue()`. La recherche se fait par alias, en
    majuscules ; c'est la seule entrée que le reste du programme utilise.
    """

    version: str
    racine: Path
    cartes: dict[str, Carte] = field(default_factory=dict)   # clé interne -> carte
    _par_alias: dict[str, Carte] = field(default_factory=dict, repr=False)
    # (famille, alias) -> carte. Nécessaire parce qu'un même alias existe dans
    # plusieurs familles : TYPE1 désigne à la fois /PROP/TYPE1 et /INTER/TYPE1.
    # Chercher sans la famille renverrait l'une pour l'autre, silencieusement.
    _par_famille: dict[tuple[str, str], Carte] = field(default_factory=dict, repr=False)
    # C14 : de quoi relire les mêmes .cfg à une version antérieure.
    chaine: tuple[str, ...] = field(default=(), repr=False)
    _cartes_moteur: dict[str, list[str]] | None = field(default=None, repr=False)
    _versions: dict[str, "Catalogue"] = field(default_factory=dict, repr=False)

    @property
    def annee(self) -> int | None:
        """Numéro à écrire dans /BEGIN pour cette version (2026), ou None (C14)."""
        numero = self.version.removeprefix("radioss")
        return int(numero) if numero.isdigit() else None

    def pour_version(self, numero: int | None) -> "Catalogue":
        """Ce catalogue relu à la version `numero` d'un /BEGIN (C14).

        Lève ErreurCartes si l'index de cette version manque dans les .cfg.
        """
        version = f"radioss{numero}"
        if version not in self.chaine or version == self.version:
            return self                 # inconnue ou plus récente : voir C14
        if version not in self._versions:
            self._versions[version] = charger_catalogue(
                self.racine, version, list(self.chaine), self._cartes_moteur)
        return self._versions[version]

    def par_alias(self, mot_cle: str) -> Carte | None:
        """Retrouve une carte par un de ses mots-clés (insensible à la casse).

        À n'utiliser que lorsqu'on n'a pas de famille sous la main : préférer
        `par_famille_et_alias`, qui ne peut pas confondre deux cartes homonymes.
        """
        return self._par_alias.get(mot_cle.strip().upper())

    def par_famille_et_alias(self, famille: str, mot_cle: str) -> Carte | None:
        """Retrouve une carte dans une famille donnée (« MAT », « PROP »…)."""
        return self._par_famille.get(
            (famille.strip().upper(), mot_cle.strip().upper())
        )

    @property
    def alias_connus(self) -> int:
        """Nombre de mots-clés distincts reconnus. Utile aux rapports."""
        return len(self._par_alias)

    @property
    def alias(self) -> list[str]:
        """Tous les mots-clés reconnus, triés.

        Accès public destiné à l'interface, qui en remplit sa liste de choix.
        Elle n'a ainsi pas besoin de toucher aux dictionnaires internes.
        """
        return sorted(self._par_alias)

    @property
    def familles(self) -> set[str]:
        """Les familles existantes : MAT, PROP, INTER, ELEM, GROUP...

        Sert à savoir si le premier segment d'un mot-clé désigne une famille.
        Beaucoup n'en désignent pas : /GRNOD/NODE et /TH/NODE appartiennent
        respectivement aux familles GROUP et OUTPUTBLOCK.
        """
        return {famille for famille, _ in self._par_famille}


def _lire_index(chemin: Path) -> list[dict]:
    """Découpe data_hierarchy.cfg en entrées {cle, titre, fichier, alias}.

    Les blocs HIERARCHY sont imbriqués. Plutôt que de reconstruire l'arbre, on
    découpe sur les occurrences de « HIERARCHY { » et on lit chaque segment
    jusqu'au suivant : les quatre clés qui nous intéressent sont toujours au
    même niveau que leur KEYWORD, jamais reportées d'un parent à un enfant.
    """
    texte = chemin.read_text(encoding="utf-8", errors="replace")
    entrees = []
    segments = re.split(r"\bHIERARCHY\s*\{", texte)[1:]
    for segment in segments:
        # On s'arrête au prochain HIERARCHY : le découpage l'a déjà fait.
        fichier = _FICHIER.search(segment)
        alias = _ALIAS.search(segment)
        if not fichier and not alias:
            continue
        cle = _CLE_HIERARCHIE.search(segment)
        titre = _TITRE.search(segment)
        noms = []
        if alias:
            noms = [n.strip().strip('"').upper() for n in alias.group(1).split(",")]
            noms = [n for n in noms if n]
        entrees.append(
            {
                "cle": cle.group(1) if cle else "",
                "titre": titre.group(1) if titre else "",
                "fichier": fichier.group(1) if fichier else "",
                "alias": noms,
            }
        )
    return entrees


def resoudre_fichier(racine: Path, relatif: str, chaine: list[str]) -> tuple[Path, str] | None:
    """Trouve un fichier de carte en remontant la chaîne de versions (C3).

    `chaine` va du plus ancien au plus récent ; on la parcourt à l'envers et on
    retient la première occurrence. Retourne (chemin, version) ou None.
    """
    for version in reversed(chaine):
        candidat = racine / version / relatif
        if candidat.is_file():
            return candidat, version
    return None


def charger_catalogue(
    racine: Path,
    version: str,
    chaine_complete: list[str],
    cartes_moteur: dict[str, list[str]] | None = None,
) -> Catalogue:
    """Construit le catalogue des cartes pour une version cible.

    `racine`        : dossier `hm_cfg_files/config/CFG` (C7, jamais copié).
    `version`       : version cible, par exemple "radioss2026".
    `chaine_complete` : toutes les versions dans l'ordre chronologique, lue dans
                      rad_config.ini (C2). Elle est tronquée ici à la cible.
    `cartes_moteur` : table facultative {mot_clé: [alias]} pour les cartes du
                      fichier moteur, absentes des .cfg (C8). Elles sont créées
                      sans gabarit : reconnues mais non décrites.

    Lève ErreurCartes si la racine ou la version sont introuvables.
    """
    if not racine.is_dir():
        raise ErreurCartes(f"Dossier de configuration RADIOSS introuvable : {racine}")
    if version not in chaine_complete:
        raise ErreurCartes(
            f"Version « {version} » absente de la chaîne déclarée dans rad_config.ini. "
            f"Versions connues : {', '.join(chaine_complete)}"
        )

    chaine = chaine_complete[: chaine_complete.index(version) + 1]
    index = racine / version / "data_hierarchy.cfg"
    if not index.is_file():
        raise ErreurCartes(f"Index introuvable : {index}")

    catalogue = Catalogue(version=version, racine=racine, chaine=tuple(chaine),
                          _cartes_moteur=cartes_moteur)

    for entree in _lire_index(index):
        # La famille se lit dans le chemin du fichier de description :
        # "MAT/matl2_plas.cfg" appartient à la famille MAT. C'est une donnée du
        # dépôt, pas une convention qu'on invente.
        relatif = entree["fichier"]
        famille = relatif.split("/")[0].upper() if "/" in relatif else ""

        carte = Carte(
            cle=entree["cle"],
            titre=entree["titre"],
            alias=tuple(entree["alias"]),
            chemin_relatif=relatif,
            famille=famille,
        )

        if entree["fichier"]:
            trouve = resoudre_fichier(racine, entree["fichier"], chaine)
            if trouve is None:
                carte.complete = False
                carte.motif_incomplet = "fichier de description introuvable"
            else:
                chemin, version_fichier = trouve
                carte.version_fichier = version_fichier
                texte = chemin.read_text(encoding="utf-8", errors="replace")
                bloc = choisir_bloc_format(texte, chaine)
                if bloc is None:
                    carte.complete = False
                    carte.motif_incomplet = "aucun bloc FORMAT pour cette version"
                else:
                    carte.version_format, corps = bloc
                    gabarits, renvois, complete, motif = extraire_gabarits(corps)
                    carte.gabarits = gabarits
                    carte.listes = extraire_listes(corps)
                    carte.sous_objets = renvois
                    carte.complete = complete
                    carte.motif_incomplet = motif
        else:
            carte.complete = False
            carte.motif_incomplet = "entrée d'index sans fichier"

        # Une même clé peut réapparaître (surcharge dans l'index) : la première
        # gagne, comme pour les fichiers.
        if carte.cle and carte.cle not in catalogue.cartes:
            catalogue.cartes[carte.cle] = carte
        for nom in carte.alias:
            catalogue._par_alias.setdefault(nom, carte)
            if carte.famille:
                catalogue._par_famille.setdefault((carte.famille, nom), carte)

    # C8 : cartes du moteur, déclarées à la main faute de .cfg.
    for cle, alias in (cartes_moteur or {}).items():
        carte = Carte(
            cle=cle,
            titre=cle,
            alias=tuple(a.upper() for a in alias),
            complete=False,
            motif_incomplet="carte moteur : mise en page non décrite",
        )
        catalogue.cartes.setdefault(cle, carte)
        for nom in carte.alias:
            catalogue._par_alias.setdefault(nom.upper(), carte)

    _etendre_sous_objets(catalogue)
    return catalogue


# Profondeur maximale de résolution des renvois. Une chaîne plus longue est
# soit une erreur du .cfg, soit un cycle : on s'arrête sans exception, la carte
# reste simplement moins bien décrite.
PROFONDEUR_SOUS_OBJETS = 4


def _etendre_sous_objets(catalogue: Catalogue) -> None:
    """Recopie dans chaque carte les gabarits des descriptions qu'elle appelle.

    Invariant C9 : une carte qui délègue par SUBOBJECTS n'a presque aucun
    gabarit propre. /MAT/LAW2 par exemple ne décrit que sa ligne de titre ; ses
    lignes de données (rho, E, nu, a, b, n...) sont dans MATL2_PLAS_JOHNS, une
    autre entrée du même index. Sans cette passe, les lois matériau — c'est-à-
    dire ce qu'on édite le plus souvent — resteraient sans description.

    Les gabarits sont AJOUTÉS, jamais substitués : une carte qui délègue à
    plusieurs variantes (PLAS_JOHNS et PLAS_ZERIL) reçoit les gabarits des deux,
    et c'est l'appariement avec la ligne réelle qui départage (C5).

    Modifie le catalogue en place.
    """
    for _ in range(PROFONDEUR_SOUS_OBJETS):
        modifie = False
        for carte in catalogue.cartes.values():
            if not carte.sous_objets:
                continue
            ajouts: list[Gabarit] = []
            restants: list[str] = []
            for nom in carte.sous_objets:
                cible = catalogue.par_alias(nom)
                # Un renvoi vers soi-même ou vers une carte inconnue est ignoré.
                if cible is None or cible is carte:
                    continue
                ajouts.extend(g for g in cible.gabarits if g not in carte.gabarits)
                # C10 : les listes suivent le même chemin que les gabarits.
                carte.listes = carte.listes + tuple(
                    l for l in cible.listes if l not in carte.listes
                )
                # Si la cible délègue elle-même, on refera un tour.
                restants.extend(cible.sous_objets)
            if ajouts:
                carte.gabarits = carte.gabarits + tuple(ajouts)
                modifie = True
            # Les renvois traités sont retirés ; ceux hérités de la cible restent
            # à traiter au tour suivant.
            nouveaux = tuple(n for n in restants if n not in carte.sous_objets)
            carte.sous_objets = nouveaux
            if nouveaux:
                modifie = True
        if not modifie:
            break
