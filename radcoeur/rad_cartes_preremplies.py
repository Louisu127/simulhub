# -*- coding: utf-8 -*-
"""Catalogue documentaire de cartes RAD (format 2).

Ce module ne connaît ni le format des lignes RAD, ni les lois du solveur,
ni les entités du modèle. Il valide uniquement la structure du fichier JSON
et les métadonnées des fiches. Le texte est une donnée opaque, conservée
tel quel. L'affectation est une responsabilité distincte.
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from .rad_cartes import ErreurRadEdit

__version__ = "2.0"
FORMAT = 2


class ErreurCartes(ErreurRadEdit):
    """Fichier de catalogue illisible ou métadonnées invalides."""


@dataclass(frozen=True)
class FicheCarte:
    type: str
    nom: str
    unites: dict[str, str]
    texte: str
    description: str = ""


def decoder(donnees: object, chemin: Path) -> list[FicheCarte]:
    """Décode les fiches sans interpréter leur contenu.

    La version 1 (aperçu précédent de la PR) reste lisible. Son nom implicite
    est repris au mieux à la migration, sans contrôler le texte.
    """
    def refus(motif: str) -> ErreurCartes:
        return ErreurCartes(f"« {chemin.name} » : {motif}")

    if (not isinstance(donnees, dict)
            or set(donnees) != {"format_cartes", "cartes"}
            or type(donnees["format_cartes"]) is not int
            or donnees["format_cartes"] not in (1, FORMAT)
            or not isinstance(donnees["cartes"], list)):
        raise refus("format de bibliothèque de cartes inconnu ou invalide.")
    version = donnees["format_cartes"]
    fiches = []
    for indice, entree in enumerate(donnees["cartes"], 1):
        try:
            if (not isinstance(entree, dict)
                    or not {"type", "unites", "texte"} <= entree.keys()
                    or entree.keys() - {"type", "nom", "unites", "texte", "description"}
                    or not isinstance(entree["type"], str) or not entree["type"].strip()
                    or not isinstance(entree["texte"], str)
                    or not isinstance(entree.get("description", ""), str)):
                raise ValueError("métadonnées de fiche invalides.")
            nom = entree.get("nom")
            if version == 1 and nom is None:
                # Compatibilité de lecture uniquement. Le format 2 n'a plus
                # besoin de regarder le texte, même pour déterminer le nom.
                lignes = [l.strip() for l in entree["texte"].splitlines()
                          if l.strip() and not l.lstrip().startswith("#")]
                nom = lignes[1] if len(lignes) > 1 else f"Carte {indice}"
            if not isinstance(nom, str) or not nom.strip():
                raise ValueError("nom de fiche obligatoire.")
            unites = entree["unites"]
            if (not isinstance(unites, dict)
                    or set(unites) != {"masse", "longueur", "temps"}
                    or not all(isinstance(v, str) for v in unites.values())):
                raise ValueError("métadonnées d'unités invalides.")
            fiches.append(FicheCarte(type=entree["type"], nom=nom, unites=dict(unites),
                                    texte=entree["texte"], description=entree.get("description", "")))
        except ValueError as erreur:
            raise refus(f"fiche {indice} : {erreur}") from erreur
    return fiches


def lire(chemin: Path) -> list[FicheCarte]:
    """Lit un catalogue sans modifier le fichier."""
    chemin = Path(chemin)
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError) as erreur:
        raise ErreurCartes(f"Lecture de « {chemin.name} » impossible : {erreur}") from erreur
    return decoder(donnees, chemin)


def filtrer(fiches: list[FicheCarte], famille: str | None = None,
            recherche: str = "") -> list[FicheCarte]:
    """Classe/recherche par métadonnées, sans analyser le texte RAD."""
    recherche = recherche.casefold().strip()
    return [f for f in fiches if (famille is None or f.type == famille)
            and (not recherche or recherche in f.nom.casefold()
                 or recherche in f.description.casefold() or recherche in f.type.casefold())]


def enregistrer(fiches: list[FicheCarte], chemin: Path) -> None:
    """Écrit uniquement un catalogue JSON (pas un fichier de calcul).

    Le texte de chaque fiche est préservé à la relecture. L'écriture atomique
    évite de perdre un catalogue existant en cas d'erreur d'écriture.
    """
    chemin = Path(chemin)
    if chemin.suffix.lower() != ".json":
        raise ErreurCartes("Le catalogue est un fichier JSON.")
    donnees = {"format_cartes": FORMAT, "cartes": [asdict(f) for f in fiches]}
    decoder(donnees, chemin)
    temporaire = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=chemin.parent, delete=False) as fichier:
            temporaire = Path(fichier.name)
            json.dump(donnees, fichier, ensure_ascii=False, indent=2)
            fichier.write("\n")
        os.replace(temporaire, chemin)
    except (OSError, ValueError) as erreur:
        raise ErreurCartes(f"Écriture de « {chemin.name} » impossible : {erreur}") from erreur
    finally:
        if temporaire is not None:
            temporaire.unlink(missing_ok=True)
