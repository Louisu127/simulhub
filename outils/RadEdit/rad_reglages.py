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
  R7  (0.2) FICHIER LOCAL. Si le `.ini` livré déclare `[general]
      fichier_local` (N6 de rad_config), `definir_valeurs` n'écrit QUE dans
      ce fichier local, et n'y garde que les valeurs qui DIFFÈRENT du livré
      (une valeur égale en est retirée). Le livré n'est plus jamais modifié :
      une mise à jour peut le remplacer sans perdre les préférences. La
      vérification R4 porte sur le couple livré + local candidat. R1 devient
      donc : ce module n'écrit que `rad_config.ini` OU son fichier local.

================================================================================
"""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

from radcoeur.rad_cartes import ErreurRadEdit

__version__ = "0.4"  # 0.4 (2026-12-18, lot 6b) : rad_config importé de radcoeur ; 0.3 (2026-12-18) : imports vers radcoeur, chantier R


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
    from radcoeur.rad_config import charger          # importé ici pour éviter un cycle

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
    # R7 : livré déclarant un fichier local -> seul le local est écrit.
    chemin_local = chemin_local_de(chemin_ini)
    if chemin_local is not None:
        _ecrire_local(chemin_ini, chemin_local, modifications)
        return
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


# =============================================================================
# Fichier local de surcharge (0.2, R7)
# =============================================================================

ENTETE_LOCAL = (
    "; ==============================================================================\n"
    "; RadEdit - réglages personnels (fichier local, voir N6 de rad_config.py)\n"
    "; ==============================================================================\n"
    "; Ne contient que les valeurs qui DIFFÈRENT de rad_config.ini. rad_config.ini\n"
    "; est livré et remplacé à chaque mise à jour ; ce fichier-ci ne l'est jamais.\n"
    "; Écrit par la boîte de préférences, modifiable à la main. Le supprimer rend\n"
    "; les réglages livrés.\n"
    "; ==============================================================================\n"
)


def _valeurs_brutes(lignes: list[str]) -> dict[tuple[str, str], str]:
    """(section, clé en minuscules) -> valeur brute, première occurrence."""
    valeurs: dict[tuple[str, str], str] = {}
    for section, (debut, fin) in _decouper_sections(lignes).items():
        for index in range(debut, fin):
            nue = lignes[index].strip()
            if not nue or nue.startswith((";", "#")) or "=" not in nue:
                continue
            cle, _, valeur = nue.partition("=")
            valeurs.setdefault((section, cle.strip().lower()), valeur.strip())
    return valeurs


def chemin_local_de(chemin_ini: Path) -> Path | None:
    """Fichier local déclaré par le livré (N6), ou None.

    Raises:
        ErreurReglages : livré illisible, ou valeur qui n'est pas un nom simple.
    """
    from radcoeur.rad_config import ErreurConfiguration, chemin_fichier_local

    chemin_ini = Path(chemin_ini)
    try:
        lignes = chemin_ini.read_text(encoding="utf-8").splitlines(keepends=True)
    except OSError as erreur:
        raise ErreurReglages(f"Lecture impossible de {chemin_ini} ({erreur})") from erreur
    valeur = _valeurs_brutes(lignes).get(("general", "fichier_local"), "")
    try:
        return chemin_fichier_local(chemin_ini, valeur)
    except ErreurConfiguration as erreur:
        raise ErreurReglages(str(erreur)) from erreur


def _ecrire_local(chemin_ini: Path, chemin_local: Path,
                  modifications: list[tuple[str, str, str]]) -> None:
    """R7 : écarts au livré dans le local, vérifiés avec le livré, puis écrits."""
    from radcoeur.rad_config import charger          # importé ici pour éviter un cycle

    try:
        livre_lignes = chemin_ini.read_text(encoding="utf-8").splitlines(keepends=True)
        texte = (chemin_local.read_text(encoding="utf-8")
                 if chemin_local.is_file() else ENTETE_LOCAL)
    except OSError as erreur:
        raise ErreurReglages(f"Lecture impossible ({erreur})") from erreur
    livre = _valeurs_brutes(livre_lignes)
    sections_livrees = set(_decouper_sections(livre_lignes))
    lignes = texte.splitlines(keepends=True)

    for section, cle, valeur in modifications:
        if section not in sections_livrees:
            raise ErreurReglages(f"Section [{section}] absente de {chemin_ini.name}.")
        bornes = _decouper_sections(lignes)
        if section in bornes:
            # Retire l'ancienne valeur personnelle, s'il y en a une.
            debut, fin = bornes[section]
            index = _ligne_de_cle(lignes, debut, fin, cle)
            if index is not None:
                del lignes[index]
        if valeur == livre.get((section, cle.lower())):
            continue                        # R7 : pas d'écart, rien à garder
        bornes = _decouper_sections(lignes)
        nouvelle = f"{cle} = {valeur}\n"
        if section not in bornes:
            if lignes and not lignes[-1].endswith("\n"):
                lignes[-1] += "\n"
            lignes.extend(["\n", f"[{section}]\n", nouvelle])
        else:
            debut, fin = bornes[section]
            insertion = debut
            for position in range(debut, fin):
                nue = lignes[position].strip()
                if nue and not nue.startswith((";", "#")):
                    insertion = position + 1
            lignes.insert(insertion, nouvelle)

    # Sections devenues vides : retirées (elles laisseraient croire à un réglage).
    for section, (debut, fin) in sorted(_decouper_sections(lignes).items(),
                                        key=lambda e: -e[1][0]):
        if not any(l.strip() and not l.strip().startswith((";", "#"))
                   for l in lignes[debut:fin]):
            del lignes[debut - 1:fin]

    contenu = "".join(lignes)
    temporaire: Path | None = None
    try:
        descripteur, nom = tempfile.mkstemp(
            dir=str(chemin_local.parent), prefix=chemin_local.name + ".",
            suffix=".temporaire")
        temporaire = Path(nom)
        with os.fdopen(descripteur, "w", encoding="utf-8") as flux:
            flux.write(contenu)
            flux.flush()
            os.fsync(flux.fileno())
        try:
            charger(chemin_ini, chemin_local=temporaire)    # R4 sur le couple
        except ErreurRadEdit as erreur:
            raise ErreurReglages(
                f"La modification rendrait la configuration invalide, elle n'a "
                f"donc pas été enregistrée :\n\n{erreur}"
            ) from erreur
        os.replace(temporaire, chemin_local)
        temporaire = None
    except OSError as erreur:
        raise ErreurReglages(f"Écriture impossible de {chemin_local} ({erreur})") from erreur
    finally:
        if temporaire is not None and temporaire.exists():
            try:
                temporaire.unlink()
            except OSError:
                pass
