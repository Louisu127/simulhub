"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Conserver des cartes pré-remplies, avec leurs valeurs, pour les réinsérer sans
tout ressaisir. Un favori nommé « acier doux » retient `/MAT/PLAS_JOHNS` avec
sa masse volumique, son module d'Young, son coefficient de Poisson et les
lignes qui avaient été cochées.

C'est en pratique une bibliothèque personnelle de matériaux, de propriétés et
d'interfaces. Le catalogue compte près de deux mille mots-clés ; on en utilise
une vingtaine, presque toujours avec les mêmes valeurs.

POURQUOI UN FICHIER SÉPARÉ ET NON rad_config.ini
------------------------------------------------
`rad_config.ini` est écrit et commenté à la main. Le relire puis le réécrire
avec configparser détruirait tous ses commentaires, qui sont la documentation
de référence du fonctionnement de RadEdit.

`rad_favoris.json` est au contraire écrit entièrement par la machine et n'a
aucun commentaire à préserver. Même partage que SimulHub entre `hub_config.ini`
et `hub_preferences.json`, et pour la même raison.

LE PIÈGE DE LA VERSION — LIRE AVANT DE MODIFIER
-----------------------------------------------
Un favori enregistre des VALEURS À DES POSITIONS. Or les gabarits d'une carte
peuvent changer d'une version de RADIOSS à l'autre : un champ inséré, une
largeur modifiée, et les valeurs se retrouvent dans les mauvaises colonnes.

Le starter accepterait le fichier sans broncher et le calcul serait faux.

Chaque favori mémorise donc la version sous laquelle il a été créé ET la liste
des gabarits qu'il visait. `verifier` compare cette liste à celle du catalogue
courant, et refuse d'appliquer les valeurs si elles diffèrent. Le mot-clé reste
utilisable, les valeurs non — et l'interface dit pourquoi.

PLACE DANS L'ARCHITECTURE
-------------------------
    rad_config.py       lit rad_config.ini
    rad_cartes.py       description du langage, lue dans les .cfg
    rad_deck.py         analyse un texte
    rad_fichier.py      lit et écrit les .rad
    rad_favoris.py  <-- CE MODULE : lit et écrit rad_favoris.json
    rad_insertion.py    fabrique le texte d'une carte
    rad_gui.py          interface

INVARIANTS
----------
  V1  Ce module n'écrit QUE `rad_favoris.json`, dans le dossier de RadEdit.
      Jamais un `.rad`, jamais le `.ini`.
  V2  Écriture atomique : fichier temporaire puis `os.replace`. Un fichier de
      favoris à moitié écrit ferait perdre toute la bibliothèque.
  V3  UN FAVORI DONT LES GABARITS NE CORRESPONDENT PLUS N'EST JAMAIS APPLIQUÉ
      EN SILENCE. Voir la note sur la version ci-dessus.
  V4  Un fichier illisible ou corrompu ne fait pas échouer le démarrage : on
      repart d'une liste vide en le signalant. Perdre ses favoris est ennuyeux,
      ne plus pouvoir ouvrir RadEdit le serait bien davantage.
  V5  Ce module n'importe pas Qt et ne connaît pas l'interface.

================================================================================
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from radcoeur.rad_cartes import Carte, ErreurRadEdit

__version__ = "0.2"  # 0.2 (2026-12-18) : imports vers radcoeur, chantier R

NOM_FICHIER = "rad_favoris.json"

# Version du format du fichier. Un fichier de version supérieure est lu en
# ignorant ce qu'on ne comprend pas, plutôt que refusé : une version plus
# ancienne de RadEdit ne doit pas devenir inutilisable après un aller-retour.
FORMAT_FAVORIS = 1


class ErreurFavoris(ErreurRadEdit):
    """Enregistrement impossible, ou favori invalide."""


@dataclass
class LigneFavorite:
    """Une ligne de carte enregistrée : son gabarit et les valeurs saisies.

    `format` est le gabarit brut du `.cfg` (« %20lg%20lg »). C'est lui qui sert
    à vérifier que la carte n'a pas changé de mise en page (V3) : comparer les
    formats est plus sûr que comparer des noms de champs, qui peuvent être
    renommés sans que les colonnes bougent.
    """

    format: str
    valeurs: list[str] = field(default_factory=list)
    retenue: bool = True


@dataclass
class Favori:
    """Une carte pré-remplie, prête à être réinsérée."""

    nom: str                       # libellé donné par l'utilisateur
    alias: str                     # mot-clé du catalogue, ex. « PLAS_JOHNS »
    mot_cle: str                   # ligne écrite, ex. « /MAT/PLAS_JOHNS/ »
    version_radioss: str           # version sous laquelle il a été créé
    lignes: list[LigneFavorite] = field(default_factory=list)
    avec_commentaires: bool = True

    def formats(self) -> list[str]:
        """Les gabarits visés, dans l'ordre. Sert à la vérification (V3)."""
        return [ligne.format for ligne in self.lignes]


def verifier(favori: Favori, carte: Carte | None, version: str) -> str:
    """Contrôle qu'un favori peut être appliqué. Retourne un motif de refus.

    Chaîne vide = le favori est applicable tel quel.

    Trois causes de refus, de la plus à la moins grave :
      - le mot-clé n'existe plus dans le catalogue ;
      - les gabarits de la carte ont changé : les valeurs iraient dans les
        mauvaises colonnes, et le starter accepterait le fichier sans broncher ;
      - la version diffère alors que les gabarits, eux, correspondent — c'est un
        simple avertissement, pas un refus.

    Le message retourné est destiné à être affiché tel quel.
    """
    if carte is None:
        return (
            f"Le mot-clé « {favori.alias} » n'existe pas dans le catalogue "
            f"{version}. Ce favori vient de {favori.version_radioss}."
        )

    disponibles = {gabarit.format for gabarit in carte.gabarits}
    manquants = [f for f in favori.formats() if f not in disponibles]
    if manquants:
        return (
            f"La mise en page de « {favori.alias} » a changé depuis "
            f"{favori.version_radioss} : {len(manquants)} ligne(s) de ce favori "
            "n'ont plus de gabarit correspondant. Les valeurs iraient dans les "
            "mauvaises colonnes ; elles ne sont donc pas appliquées."
        )
    return ""


# =============================================================================
# Lecture et écriture
# =============================================================================

def chemin_par_defaut() -> Path:
    """Le fichier de favoris, à côté des modules de RadEdit.

    Pas dans le dossier de l'utilisateur : les favoris doivent voyager avec le
    disque, comme tout le reste de l'installation.
    """
    return Path(__file__).resolve().parent / NOM_FICHIER


def charger(chemin: Path | None = None) -> tuple[list[Favori], str]:
    """Lit les favoris. Retourne (liste, message d'avertissement).

    Le message est vide en fonctionnement normal. Il est renseigné quand le
    fichier est illisible : la liste est alors vide, mais RadEdit démarre (V4).
    """
    chemin = Path(chemin) if chemin is not None else chemin_par_defaut()
    if not chemin.is_file():
        return [], ""

    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as erreur:
        return [], (
            f"Fichier de favoris illisible ({erreur}). RadEdit démarre sans "
            f"favoris ; le fichier n'est PAS effacé, il reste réparable à la "
            f"main : {chemin}"
        )

    favoris: list[Favori] = []
    for brut in donnees.get("favoris", []):
        try:
            favoris.append(
                Favori(
                    nom=str(brut["nom"]),
                    alias=str(brut["alias"]),
                    mot_cle=str(brut.get("mot_cle", "")),
                    version_radioss=str(brut.get("version_radioss", "?")),
                    avec_commentaires=bool(brut.get("avec_commentaires", True)),
                    lignes=[
                        LigneFavorite(
                            format=str(ligne["format"]),
                            valeurs=[str(v) for v in ligne.get("valeurs", [])],
                            retenue=bool(ligne.get("retenue", True)),
                        )
                        for ligne in brut.get("lignes", [])
                    ],
                )
            )
        except (KeyError, TypeError, ValueError):
            # Une entrée abîmée est ignorée, les autres restent utilisables.
            continue
    return favoris, ""


def enregistrer(favoris: list[Favori], chemin: Path | None = None) -> None:
    """Écrit la liste des favoris, de façon atomique (V2).

    Le fichier temporaire est créé dans le MÊME dossier que la cible :
    `os.replace` n'est atomique qu'à l'intérieur d'un volume.
    """
    chemin = Path(chemin) if chemin is not None else chemin_par_defaut()
    contenu = {
        "format": FORMAT_FAVORIS,
        "favoris": [
            {
                "nom": favori.nom,
                "alias": favori.alias,
                "mot_cle": favori.mot_cle,
                "version_radioss": favori.version_radioss,
                "avec_commentaires": favori.avec_commentaires,
                "lignes": [
                    {
                        "format": ligne.format,
                        "valeurs": ligne.valeurs,
                        "retenue": ligne.retenue,
                    }
                    for ligne in favori.lignes
                ],
            }
            for favori in favoris
        ],
    }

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
        raise ErreurFavoris(f"Enregistrement des favoris impossible : {erreur}") from erreur
    finally:
        if temporaire is not None and temporaire.exists():
            try:
                temporaire.unlink()
            except OSError:
                pass


def ajouter(favoris: list[Favori], nouveau: Favori) -> list[Favori]:
    """Ajoute un favori, ou remplace celui qui porte déjà ce nom.

    Remplacer plutôt qu'accumuler : réenregistrer « acier doux » après avoir
    corrigé une valeur doit mettre à jour l'entrée, pas en créer une seconde
    identique qui sèmerait le doute sur laquelle est la bonne.
    """
    resultat = [f for f in favoris if f.nom != nouveau.nom]
    resultat.append(nouveau)
    resultat.sort(key=lambda f: f.nom.lower())
    return resultat


def retirer(favoris: list[Favori], nom: str) -> list[Favori]:
    """Retire le favori portant ce nom. Sans effet s'il n'existe pas."""
    return [f for f in favoris if f.nom != nom]
