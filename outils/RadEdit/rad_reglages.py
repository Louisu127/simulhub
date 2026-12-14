"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Modifier une valeur de `rad_config.ini` sans toucher au reste du fichier. C'est
ce qui permet au dialogue de préférences d'enregistrer les choix de
l'utilisateur.

POURQUOI PAS configparser
-------------------------
`rad_config.ini` est écrit et commenté à la main : plus de deux cents lignes qui
expliquent la chaîne des versions, le piège de `radioss2612`, le choix de
l'encodage, les mesures qui justifient chaque seuil. Le relire avec configparser
puis le réécrire DÉTRUIRAIT tous ces commentaires, ainsi que l'ordre des
sections. Ces commentaires sont la documentation de référence du fonctionnement
de RadEdit ; les perdre coûterait bien plus que le confort d'un enregistrement
automatique.

L'édition se fait donc dans le TEXTE, ligne par ligne : on retrouve la ligne
« cle = valeur » dans la bonne section et on ne remplace qu'elle. Tout le reste
du fichier est rendu à l'identique.

Même mécanisme que `hub_reglages.py` dans SimulHub, et pour la même raison.

PLACE DANS L'ARCHITECTURE
-------------------------
    rad_config.py       LIT rad_config.ini — ne l'écrit jamais (invariant N4)
    rad_reglages.py <-- CE MODULE : l'écrit, et lui seul
    rad_favoris.py      lit et écrit rad_favoris.json
    rad_gui.py          interface

INVARIANTS
----------
  R1  Ce module n'écrit QUE `rad_config.ini`. Jamais un `.rad`, jamais les
      favoris.
  R2  L'ÉDITION EST CHIRURGICALE. Seules les lignes visées changent ; les
      commentaires, l'ordre des sections, la casse et les espaces du reste du
      fichier sont rendus à l'identique.
  R3  Écriture atomique : fichier temporaire puis `os.replace`. Un `.ini` à
      moitié écrit empêcherait RadEdit de démarrer.
  R4  AVANT D'ENREGISTRER, ON VÉRIFIE QUE LE FICHIER SE RECHARGE. Si une
      nouvelle valeur casse la configuration, l'ancien fichier reste en place et
      l'erreur est signalée. Sans ce contrôle, une faute de frappe dans le
      dialogue de préférences rendrait RadEdit impossible à relancer, et la
      seule issue serait d'éditer le `.ini` à la main.
  R5  Une clé absente est INSÉRÉE dans sa section, jamais ailleurs. Une section
      absente fait échouer : créer une section demanderait aussi d'écrire les
      commentaires qui expliquent à quoi elle sert, ce qu'une boîte de dialogue
      ne peut pas faire.
  R6  Une clé présente mais COMMENTÉE n'est pas réactivée. Deviner si un réglage
      a été désactivé exprès n'est pas du ressort d'un dialogue.

================================================================================
"""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

from rad_cartes import ErreurRadEdit

__version__ = "0.1"


class ErreurReglages(ErreurRadEdit):
    """Fichier illisible, section absente, ou configuration devenue invalide."""


_SECTION = re.compile(r"^\s*\[(?P<nom>[^\]]+)\]\s*$")


def _decouper_sections(lignes: list[str]) -> dict[str, tuple[int, int]]:
    """Retourne nom_de_section -> (première ligne de contenu, ligne de fin).

    La ligne de fin est exclusive : c'est l'index du prochain en-tête de
    section, ou la fin du fichier.
    """
    bornes: dict[str, tuple[int, int]] = {}
    courante: str | None = None
    debut = 0
    for index, ligne in enumerate(lignes):
        correspondance = _SECTION.match(ligne)
        if correspondance is None:
            continue
        if courante is not None:
            bornes[courante] = (debut, index)
        courante = correspondance.group("nom").strip()
        debut = index + 1
    if courante is not None:
        bornes[courante] = (debut, len(lignes))
    return bornes


def _ligne_de_cle(lignes: list[str], debut: int, fin: int, cle: str) -> int | None:
    """Index de la ligne « cle = ... » dans une section, ou None.

    Les lignes commentées sont ignorées (R6).
    """
    motif = re.compile(rf"^\s*{re.escape(cle)}\s*=", re.IGNORECASE)
    for index in range(debut, fin):
        nue = lignes[index].lstrip()
        if nue.startswith((";", "#")):
            continue
        if motif.match(lignes[index]):
            return index
    return None


def _verifier_puis_ecrire(chemin: Path, texte: str) -> None:
    """Contrôle que le nouveau contenu se recharge, puis l'écrit (R3, R4).

    Le contrôle passe par un fichier temporaire placé DANS LE MÊME DOSSIER que
    la cible : `rad_config.py` dérive ses variables de chemin de l'emplacement
    du `.ini`, et un temporaire ailleurs les résoudrait autrement.
    """
    from rad_config import charger          # importé ici pour éviter un cycle

    temporaire: Path | None = None
    try:
        descripteur, nom = tempfile.mkstemp(
            dir=str(chemin.parent), prefix=chemin.name + ".", suffix=".temporaire"
        )
        temporaire = Path(nom)
        with os.fdopen(descripteur, "w", encoding="utf-8") as flux:
            flux.write(texte)
            flux.flush()
            os.fsync(flux.fileno())

        try:
            charger(temporaire)             # R4 : le contrôle qui compte
        except ErreurRadEdit as erreur:
            raise ErreurReglages(
                f"La modification rendrait la configuration invalide, elle n'a "
                f"donc pas été enregistrée :\n\n{erreur}"
            ) from erreur

        os.replace(temporaire, chemin)
        temporaire = None
    except OSError as erreur:
        raise ErreurReglages(f"Écriture impossible de {chemin} ({erreur})") from erreur
    finally:
        if temporaire is not None and temporaire.exists():
            try:
                temporaire.unlink()
            except OSError:
                pass


def definir_valeurs(chemin_ini: Path,
                    modifications: list[tuple[str, str, str]]) -> None:
    """Applique plusieurs modifications au `.ini` en une seule écriture.

    Args:
        chemin_ini    : le fichier à modifier.
        modifications : liste de (section, clé, valeur), la section SANS ses
                        crochets (« affichage », « general »).

    Un dialogue de préférences change souvent plusieurs valeurs d'un coup. Les
    écrire une par une multiplierait les contrôles de rechargement et
    laisserait, en cas d'erreur, un fichier à moitié modifié.

    Raises:
        ErreurReglages : section absente (R5), fichier illisible, ou
            configuration devenue invalide après modification (R4).
    """
    chemin_ini = Path(chemin_ini)
    try:
        texte = chemin_ini.read_text(encoding="utf-8")
    except OSError as erreur:
        raise ErreurReglages(
            f"Lecture impossible de {chemin_ini} ({erreur})"
        ) from erreur

    lignes = texte.splitlines(keepends=True)

    for section, cle, valeur in modifications:
        # Recalculé à chaque tour : une insertion décale tout ce qui suit.
        bornes = _decouper_sections(lignes)
        if section not in bornes:
            raise ErreurReglages(
                f"Section [{section}] absente de {chemin_ini.name}. "
                f"Ajoutez-la à la main : une section nouvelle demande aussi les "
                f"commentaires qui expliquent à quoi elle sert."
            )
        debut, fin = bornes[section]
        nouvelle = f"{cle} = {valeur}\n"
        index = _ligne_de_cle(lignes, debut, fin, cle)
        if index is not None:
            lignes[index] = nouvelle
        else:
            # R5 : insertion après la dernière ligne utile de la section, pour
            # ne pas séparer un commentaire du réglage qu'il décrit.
            insertion = debut
            for position in range(debut, fin):
                nue = lignes[position].strip()
                if nue and not nue.startswith((";", "#")):
                    insertion = position + 1
            lignes.insert(insertion, nouvelle)

    _verifier_puis_ecrire(chemin_ini, "".join(lignes))
