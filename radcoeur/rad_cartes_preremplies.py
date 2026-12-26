# -*- coding: utf-8 -*-
"""Bibliothèque commune de cartes RAD préremplies (format 1).

Catalogue partagé par les fiches du modèle. Chaque lecteur transforme une
famille prise en charge en données structurées ; aucun texte RAD arbitraire
n'est transmis à un exporteur. Les familles prévues mais non raccordées ne
sont pas importables. Le fichier source reste intact.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

from .rad_cartes import ErreurRadEdit
from .rad_unites import ErreurUnites, SystemeUnites, systeme

__version__ = "1.0"


class ErreurCartes(ErreurRadEdit):
    """Bibliothèque illisible ou carte hors du périmètre pris en charge."""


@dataclass(frozen=True)
class CartePreremplie:
    type: str
    nom: str
    unites: SystemeUnites
    valeurs: dict[str, float | int]
    description: str = ""


def _reel(champ: str) -> float:
    champ = champ.strip()
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eEdD][+-]?[0-9]+)?", champ):
        raise ValueError("champ numérique invalide.")
    valeur = float(champ.replace("D", "E").replace("d", "e"))
    if not math.isfinite(valeur):
        raise ValueError("valeur non finie.")
    return valeur


def _elastique(lignes: list[str]) -> dict[str, float]:
    if len(lignes) != 4 or not re.fullmatch(r"/MAT/(?:ELAST|LAW1)/[1-9][0-9]{0,9}", lignes[0]):
        raise ValueError("une seule carte /MAT/ELAST ou /MAT/LAW1 est acceptée.")
    densite, elasticite = lignes[2:]
    if not (0 < len(densite) <= 20 and 20 < len(elasticite) <= 40):
        raise ValueError("colonnes LAW1 invalides ou champ supplémentaire.")
    rho, young, nu = _reel(densite), _reel(elasticite[:20]), _reel(elasticite[20:])
    if not (rho > 0 and young > 0 and -1 < nu < 0.5):
        raise ValueError("masse volumique, module ou coefficient de Poisson invalide.")
    return dict(masse_volumique=rho, module_young=young, coefficient_poisson=nu)


def _solide(lignes: list[str]) -> dict[str, int]:
    """Profil standard de solide en petites déformations.

    Seuls les choix de formulation classiques de ce profil sont acceptés.
    Les autres champs doivent correspondre exactement aux réglages standard
    que hub_proprietes.lignes_solide sait restituer, sans perte de données.
    """
    if len(lignes) != 6 or not re.fullmatch(r"/PROP/(?:SOLID|TYPE14)/[1-9][0-9]{0,9}", lignes[0]):
        raise ValueError("une seule carte /PROP/SOLID ou /PROP/TYPE14 est acceptée.")
    options, numerique, seuils, suite = lignes[2:]
    if (len(options), len(numerique), len(seuils), len(suite)) != (100, 100, 100, 30):
        raise ValueError("colonnes de propriété solide invalides.")
    champs = [options[i:i+10].strip() for i in range(0, 80, 10)]
    if champs[0] not in ("14", "17", "24"):
        raise ValueError("formulation solide non prise en charge.")
    solid = int(champs[0])
    inpts = "222" if solid == 14 else "0"
    if (champs[1:] != ["1", "", "-1", "2", inpts, "3", "-1"]
            or _reel(options[80:]) != (0.1 if solid == 24 else 0)
            or [_reel(numerique[i:i+20]) for i in range(0, 100, 20)] != [1.1, 0.05, 0, 0, 0]
            or [_reel(seuils[i:i+20]) for i in range(0, 100, 20)] != [0, 0.01, 100, 100, 0.01]
            or suite.strip() != "1"):
        raise ValueError("seul le profil solide standard en petites déformations est pris en charge.")
    return dict(Isolid=solid, Ismstr=1)


# Connexions explicites : ne pas ajouter de lecteur de texte RAD générique.
_LECTEURS = {"materiau": _elastique, "propriete": _solide}


def decoder(donnees: object, chemin: Path) -> list[CartePreremplie]:
    """Valide le fichier entier avant de retourner les cartes, par type."""
    def refus(motif: str) -> ErreurCartes:
        return ErreurCartes(f"« {chemin.name} » : {motif}")

    if (not isinstance(donnees, dict)
            or set(donnees) != {"format_cartes", "cartes"}
            or type(donnees["format_cartes"]) is not int
            or donnees["format_cartes"] != 1
            or not isinstance(donnees["cartes"], list)):
        raise refus("format de bibliothèque de cartes inconnu ou invalide.")
    cartes = []
    for indice, entree in enumerate(donnees["cartes"], 1):
        try:
            if (not isinstance(entree, dict)
                    or not {"type", "unites", "texte"} <= set(entree)
                    or set(entree) - {"type", "unites", "texte", "description"}
                    or not isinstance(entree["type"], str) or entree["type"] not in _LECTEURS
                    or not isinstance(entree["texte"], str)
                    or not isinstance(entree.get("description", ""), str)):
                raise ValueError("type de carte inconnu ou non pris en charge.")
            unites = entree["unites"]
            if (not isinstance(unites, dict) or set(unites) != {"masse", "longueur", "temps"}
                    or not all(isinstance(v, str) and v.strip() for v in unites.values())):
                raise ValueError("les trois unités d'entrée sont obligatoires.")
            source = systeme(**unites)
            lignes = [l.rstrip(" ") for l in entree["texte"].splitlines()
                      if l.strip() and not l.lstrip().startswith("#")]
            if len(lignes) < 2:
                raise ValueError("carte incomplète.")
            nom = lignes[1].strip()
            if (not nom or len(nom) > 100 or not nom.isprintable()
                    or nom.startswith(("/", "#"))):
                raise ValueError("titre de carte invalide.")
            nom.encode("latin-1")
            valeurs = _LECTEURS[entree["type"]](lignes)
            cartes.append(CartePreremplie(entree["type"], nom, source, valeurs,
                                          entree.get("description", "")))
        except (ValueError, ErreurUnites, OverflowError) as erreur:
            raise refus(f"carte {indice} : {erreur}") from erreur
    return cartes


def lire(chemin: Path) -> list[CartePreremplie]:
    """Lit une bibliothèque commune, sans modifier le fichier."""
    chemin = Path(chemin)
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError) as erreur:
        raise ErreurCartes(f"Lecture de « {chemin.name} » impossible : {erreur}") from erreur
    return decoder(donnees, chemin)
