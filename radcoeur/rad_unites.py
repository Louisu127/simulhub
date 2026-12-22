"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Savoir dans quelles unités un deck attend ses valeurs, et y convertir une
valeur physique exprimée dans une unité lisible (« 210 GPa », « 7850 kg/m3 »).

RADIOSS ne connaît pas d'unités : il lit des nombres. C'est la carte /BEGIN qui
déclare, sur sa troisième ligne de données, les unités D'ENTRÉE du deck
(masse, longueur, temps). Une valeur insérée dans une autre unité donne un
calcul faux qui tourne jusqu'au bout. Ce module existe pour que ce cas ne
puisse pas arriver en silence.

Il sert la bibliothèque de matériaux (rad_materiaux) mais ne sait rien des
matériaux : il manipule des nombres, des dimensions et des codes d'unités.

PLACE DANS L'ARCHITECTURE
-------------------------
Depuis le chantier R (2026-12-18), ce module vit dans le paquet commun
`radcoeur/`, à la racine de SimulHub. Il est importé par RadEdit
(outils/RadEdit, statut Legacy) et par SimulHub. Les imports entre modules du
paquet sont relatifs (`from .rad_cartes import ...`). Règles du paquet :
radcoeur/__init__.py (RC1–RC4).

    rad_cartes.py       description du langage (fournit la mise en page de /BEGIN)
    rad_unites.py   <-- CE MODULE : codes d'unités, lecture de /BEGIN, conversion
    rad_materiaux.py    bibliothèque de matériaux, composition des cartes
    rad_insertion.py    mise en colonnes d'une carte
    rad_gui.py          interface

D'OÙ VIENT LA RÈGLE DES CODES D'UNITÉS
--------------------------------------
Elle reproduit le sous-programme UNIT_CODE du starter d'OpenRADIOSS
(starter/source/general_controls/computation/unit_code.F), relu pour écrire ce
module. Un champ d'unité de /BEGIN est :
  - soit un NOMBRE réel (« 1 », « 1.D0 », « 1000. ») : facteur direct vers le
    SI (kg, m, s) ;
  - soit un CODE d'au plus trois caractères : un préfixe SI facultatif suivi de
    l'unité de base, qui est « g » pour la masse, « m » pour la longueur et
    « s » pour le temps. « Mg » vaut donc 1000 kg, « mus » ou « us » une
    microseconde. « t » (tonne) n'est PAS accepté par le starter, donc pas ici
    non plus.

Cette table n'est pas une règle de l'utilisateur mais celle du solveur : elle
est reproduite dans le code, avec sa source, et non dans rad_config.ini. Si le
starter l'étend un jour, c'est ici qu'il faut la reprendre.

INVARIANTS
----------
  U1  Ce module n'importe pas Qt, ne lit ni n'écrit aucun fichier, ne lance
      aucun processus.
  U2  Un code d'unité est interprété EXACTEMENT comme le starter. Un code non
      reconnu lève une erreur ; il n'est jamais remplacé par un défaut.
  U3  AUCUNE SUPPOSITION SUR LES UNITÉS D'UN DECK. /BEGIN absent, ligne des
      unités manquante ou champ vide : on lève ErreurUnites. C'est à l'appelant
      de demander explicitement les unités à l'utilisateur.
  U4  Les dimensions ne portent que sur la masse, la longueur et le temps.
      RADIOSS n'a pas d'unité de température : une température n'est jamais
      convertie. La bibliothèque les donne en kelvins.
  U5  Formatage d'un nombre : au plus 12 chiffres significatifs, et JAMAIS de
      troncature. Une valeur trop longue pour son champ lève une erreur (même
      principe que S1 de rad_insertion).
  U6  (0.4) `version_begin` rend la version de format du fichier. Illisible ou
      absente : None, jamais une version supposée.

================================================================================
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .rad_cartes import Catalogue, ErreurRadEdit

__version__ = "0.4"  # 2026-12-22 (M5) : version du /BEGIN (U6) ; 2026-12-22 : nombres non finis en champs entiers
# 0.2 (2026-12-18) : déplacé dans radcoeur/ (chantier R)


class ErreurUnites(ErreurRadEdit):
    """Unités d'un deck introuvables ou illisibles, conversion impossible."""


# =============================================================================
# Codes d'unités de /BEGIN — reproduction de unit_code.F (U2)
# =============================================================================

# Préfixes SI reconnus par le starter, avec leur facteur. « mu » et « u »
# désignent tous deux micro : le starter convertit la lettre grecque µ en
# « mu » avant d'arriver là, on fait de même dans `facteur_code`.
_PREFIXES: dict[str, float] = {
    "y": 1e-24, "z": 1e-21, "a": 1e-18, "f": 1e-15, "p": 1e-12, "n": 1e-9,
    "mu": 1e-6, "u": 1e-6, "m": 1e-3, "c": 1e-2, "d": 1e-1, "": 1.0,
    "da": 1e1, "h": 1e2, "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12,
    "P": 1e15, "E": 1e18, "Z": 1e21, "Y": 1e24,
}

# Unité de base attendue pour chaque grandeur, et correction vers le SI. Le
# starter compte la masse en grammes dans les codes, puis multiplie par 1e-3.
_BASES: dict[str, tuple[str, float]] = {
    "masse": ("g", 1e-3),
    "longueur": ("m", 1.0),
    "temps": ("s", 1.0),
}

# Nombre réel au sens de Fortran : « 1 », « 1. », « .5 », « 1.D0 », « 1E-3 ».
_NOMBRE = re.compile(r"[-+]?(\d+\.?\d*|\.\d+)([EeDd][-+]?\d+)?")


def facteur_code(code: str, grandeur: str) -> float:
    """Facteur vers le SI d'un champ d'unité de /BEGIN.

    `grandeur` vaut « masse », « longueur » ou « temps ». Exemples :
        facteur_code("mm", "longueur")  -> 1e-3
        facteur_code("Mg", "masse")     -> 1e3     (kg)
        facteur_code("1.D0", "temps")   -> 1.0

    Lève ErreurUnites pour un champ vide, un préfixe inconnu, une unité de base
    qui ne correspond pas à la grandeur, ou un code de plus de trois caractères
    — les mêmes cas que ceux que le starter refuse (U2).
    """
    if grandeur not in _BASES:
        raise ErreurUnites(f"Grandeur inconnue : « {grandeur} ».")
    brut = code.strip()
    if not brut:
        raise ErreurUnites(
            f"Unité de {grandeur} non déclarée (champ vide). RadEdit ne suppose "
            "pas d'unité par défaut."
        )

    # Premier cas : un nombre, facteur direct vers le SI.
    if _NOMBRE.fullmatch(brut):
        valeur = float(brut.replace("D", "E").replace("d", "e"))
        if valeur <= 0:
            raise ErreurUnites(
                f"Facteur d'unité de {grandeur} « {brut} » : il doit être "
                "strictement positif."
            )
        return valeur

    # Second cas : préfixe + unité de base.
    brut = brut.replace("µ", "mu")
    base_attendue, correction = _BASES[grandeur]
    if len(brut) > 3 or not brut.endswith(base_attendue):
        raise ErreurUnites(
            f"Code d'unité de {grandeur} « {code.strip()} » non reconnu. Le "
            f"starter attend un préfixe SI suivi de « {base_attendue} » "
            f"(exemples : k{base_attendue}, m{base_attendue}) ou un nombre."
        )
    prefixe = brut[: -len(base_attendue)]
    if prefixe not in _PREFIXES:
        raise ErreurUnites(
            f"Préfixe « {prefixe} » inconnu dans le code d'unité « {code.strip()} »."
        )
    return _PREFIXES[prefixe] * correction


@dataclass(frozen=True)
class SystemeUnites:
    """Unités d'entrée d'un deck : trois codes et leurs facteurs vers le SI.

    `origine` dit d'où viennent ces unités (« /BEGIN, ligne 4 » ou « saisies
    par l'utilisateur ») : l'interface l'affiche, pour qu'on sache toujours sur
    quoi repose une conversion.
    """

    masse: str
    longueur: str
    temps: str
    f_masse: float
    f_longueur: float
    f_temps: float
    origine: str = ""

    @property
    def libelle(self) -> str:
        """Forme courte, par exemple « Mg  mm  s »."""
        return f"{self.masse}  {self.longueur}  {self.temps}"

    def facteur(self, exposants: tuple[int, int, int]) -> float:
        """Valeur SI d'une unité du deck pour une dimension (M, L, T) donnée.

        Pour une pression (1, -1, -2) en Mg-mm-s : 1e3 × (1e-3)^-1 × 1 = 1e6,
        c'est-à-dire que « 1 » dans le deck vaut 1e6 Pa = 1 MPa.
        """
        m, l, t = exposants
        return (self.f_masse ** m) * (self.f_longueur ** l) * (self.f_temps ** t)


def systeme(masse: str, longueur: str, temps: str, origine: str = "") -> SystemeUnites:
    """Construit un système d'unités à partir de trois codes de /BEGIN.

    Lève ErreurUnites si l'un des codes est illisible (U2).
    """
    return SystemeUnites(
        masse=masse.strip(),
        longueur=longueur.strip(),
        temps=temps.strip(),
        f_masse=facteur_code(masse, "masse"),
        f_longueur=facteur_code(longueur, "longueur"),
        f_temps=facteur_code(temps, "temps"),
        origine=origine,
    )


# =============================================================================
# Lecture de /BEGIN dans un texte
# =============================================================================

# Noms internes des trois champs d'unités d'entrée dans CARDS/begin.cfg. Ils
# servent à retrouver le gabarit, donc les colonnes, dans le catalogue : la
# mise en page n'est pas codée ici.
CHAMPS_UNITES_ENTREE = (
    "mass_inputunit_code",
    "length_inputunit_code",
    "time_inputunit_code",
)

_BEGIN = re.compile(r"^/BEGIN\b[^\n]*$", re.M)

# Au-delà de ce nombre de caractères après /BEGIN, on cesse de chercher : la
# carte fait quatre lignes et ses commentaires, jamais davantage. Évite de
# découper en lignes un deck entier de plusieurs mégaoctets.
_FENETRE_BEGIN = 20000


def version_begin(texte: str) -> int | None:
    """Version de format déclarée par /BEGIN (2025), ou None si illisible (U6).

    C'est le premier entier de la deuxième ligne de données, après le nom du
    calcul. Sa place n'a pas changé d'une version à l'autre : elle se lit donc
    sans catalogue, ce qui évite de devoir connaître la version pour la lire.
    """
    correspondance = _BEGIN.search(texte)
    if correspondance is None:
        return None
    suite = texte[correspondance.end():correspondance.end() + _FENETRE_BEGIN]
    donnees = []
    for ligne in suite.split("\n")[1:]:
        if ligne.startswith("/"):
            break
        if not ligne.startswith(("#", "$")):
            donnees.append(ligne)
    champ = donnees[1][:10].strip() if len(donnees) > 1 else ""
    return int(champ) if champ.isdigit() else None


def lire_begin(texte: str, catalogue: Catalogue) -> SystemeUnites:
    """Lit les unités d'ENTRÉE déclarées par la carte /BEGIN d'un texte.

    Méthode :
      1. on cherche la ligne « /BEGIN » (la première ; un sous-modèle en aurait
         d'autres, qu'on ignore) ;
      2. on demande au catalogue le gabarit qui contient les champs d'unités
         d'entrée, et son rang parmi les lignes de /BEGIN ;
      3. on compte les lignes de données qui suivent /BEGIN, en sautant les
         commentaires (« # » ou « $ ») comme le starter, jusqu'à ce rang ;
      4. on découpe cette ligne aux colonnes du gabarit.

    Lève ErreurUnites dans tous les cas où la réponse n'est pas certaine (U3) :
    pas de /BEGIN, /BEGIN non décrit par le catalogue, ligne d'unités absente,
    champ vide ou code non reconnu.
    """
    correspondance = _BEGIN.search(texte)
    if correspondance is None:
        raise ErreurUnites(
            "Aucune carte /BEGIN dans ce fichier : ses unités ne peuvent pas être "
            "lues. C'est le cas d'un fichier inclus ; indiquer les unités à la main."
        )

    carte = catalogue.par_alias("BEGIN")
    rang = -1
    gabarit = None
    if carte is not None:
        for indice, candidat in enumerate(carte.gabarits):
            if {c.nom for c in candidat.champs} >= set(CHAMPS_UNITES_ENTREE):
                rang, gabarit = indice, candidat
                break
    if gabarit is None:
        raise ErreurUnites(
            "Le catalogue ne décrit pas les champs d'unités de /BEGIN pour cette "
            "version de RADIOSS. Indiquer les unités à la main."
        )

    # Numéro de la ligne /BEGIN dans le fichier, pour le message d'origine.
    # `count` est une boucle en C : sans effet mesurable même sur 150 000 lignes.
    numero_begin = texte.count("\n", 0, correspondance.start()) + 1

    suite = texte[correspondance.end():correspondance.end() + _FENETRE_BEGIN]
    donnees: list[tuple[int, str]] = []
    for decalage, ligne in enumerate(suite.split("\n")[1:], start=1):
        ligne = ligne.rstrip("\r")
        if ligne.startswith("/"):
            break                                   # carte suivante
        if ligne.startswith("#") or ligne.startswith("$"):
            continue                                # commentaire, sauté
        donnees.append((numero_begin + decalage, ligne))
        if len(donnees) > rang:
            break

    if len(donnees) <= rang:
        raise ErreurUnites(
            f"La carte /BEGIN (ligne {numero_begin}) ne déclare pas d'unités : "
            f"elle n'a que {len(donnees)} ligne(s) de données. Indiquer les "
            "unités à la main."
        )

    numero, ligne = donnees[rang]
    par_nom = {c.nom: c for c in gabarit.champs}
    codes = [ligne[par_nom[n].debut:par_nom[n].fin] for n in CHAMPS_UNITES_ENTREE]
    try:
        return systeme(*codes, origine=f"/BEGIN, ligne {numero}")
    except ErreurUnites as erreur:
        raise ErreurUnites(f"/BEGIN, ligne {numero} : {erreur}") from erreur


# =============================================================================
# Conversion et formatage
# =============================================================================

def convertir(
    valeur: float,
    facteur_si: float,
    exposants: tuple[int, int, int],
    cible: SystemeUnites,
) -> float:
    """Convertit une valeur d'une unité de la bibliothèque vers le deck.

    `facteur_si` est la valeur SI d'une unité de la bibliothèque (1e9 pour
    GPa), `exposants` la dimension (M, L, T) de la grandeur. Exemple :
        convertir(210, 1e9, (1, -1, -2), Mg-mm-s) -> 210000.0
    """
    return valeur * facteur_si / cible.facteur(exposants)


def formater_nombre(valeur: float | int, type_champ: str, largeur: int, nom: str) -> str:
    """Écrit un nombre pour un champ de carte, sans jamais le tronquer (U5).

    `type_champ` vient du catalogue (« reel » ou « entier »). Un entier doit
    être exactement entier : 2.5 dans un champ entier est une erreur, pas un 2.

    Un réel est écrit avec au plus 12 chiffres significatifs, ce qui efface le
    bruit des conversions (7850 kg/m3 en Mg/mm3 donne 7.850000000000001e-09 en
    flottant, écrit « 7.85e-09 »). Un point est ajouté aux réels sans partie
    décimale (« 210000. » plutôt que « 210000 ») pour qu'on les distingue d'un
    entier à la relecture.

    Lève ErreurUnites si le texte ne tient pas dans la largeur du champ.
    """
    if not math.isfinite(float(valeur)):
        raise ErreurUnites(f"Champ « {nom} » : valeur non finie ({valeur}).")
    if type_champ == "entier":
        if float(valeur) != int(float(valeur)):
            raise ErreurUnites(
                f"Champ « {nom} » : il attend un entier, la valeur est {valeur}."
            )
        texte = str(int(float(valeur)))
    else:
        texte = format(float(valeur), ".12g")
        if not any(c in texte for c in ".eE"):
            texte += "."

    if len(texte) > largeur:
        raise ErreurUnites(
            f"Champ « {nom} » : « {texte} » fait {len(texte)} caractères pour une "
            f"largeur de {largeur}. RadEdit ne tronque pas une valeur."
        )
    return texte
