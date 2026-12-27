# -*- coding: utf-8 -*-
"""Raccordements explicites des cartes documentaires au modèle.

Seuls les deux profils déjà pris en charge sont convertis en données
structurées. Aucun texte documentaire n'est transmis à un exporteur RAD.
Une fiche non raccordée reste dans le catalogue et n'est pas affectable.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .rad_cartes_preremplies import FicheCarte
from .rad_unites import SystemeUnites, systeme

__version__ = "1.0"


@dataclass(frozen=True)
class CarteAffectable:
    nom: str
    description: str
    unites: SystemeUnites
    valeurs: dict[str, float | int]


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


def _lignes(fiche: FicheCarte) -> list[str]:
    return [l.rstrip(" ") for l in fiche.texte.splitlines()
            if l.strip() and not l.lstrip().startswith("#")]


def _titre(lignes: list[str], nom: str) -> None:
    if len(lignes) < 2:
        raise ValueError("carte incomplète.")
    for titre in (lignes[1].strip(), nom):
        if (not titre.strip() or len(titre) > 100 or not titre.isprintable()
                or titre.lstrip().startswith(("/", "#"))):
            raise ValueError("titre de carte invalide pour l'affectation.")
        titre.encode("latin-1")


def materiau_elastique(fiche: FicheCarte) -> CarteAffectable | None:
    """Convertit uniquement une fiche LAW1 compatible avec le profil existant."""
    if fiche.type != "materiau":
        return None
    lignes = _lignes(fiche)
    if not lignes or not re.fullmatch(r"/MAT/(?:ELAST|LAW1)/[1-9][0-9]{0,9}", lignes[0]):
        return None
    _titre(lignes, fiche.nom)
    unites = systeme(**fiche.unites)
    return CarteAffectable(fiche.nom, fiche.description, unites, _elastique(lignes))


def propriete_solide(fiche: FicheCarte) -> CarteAffectable | None:
    """Convertit uniquement le profil solide standard déjà raccordé."""
    if fiche.type != "propriete":
        return None
    lignes = _lignes(fiche)
    if not lignes or not re.fullmatch(r"/PROP/(?:SOLID|TYPE14)/[1-9][0-9]{0,9}", lignes[0]):
        return None
    _titre(lignes, fiche.nom)
    unites = systeme(**fiche.unites)
    return CarteAffectable(fiche.nom, fiche.description, unites, _solide(lignes))
