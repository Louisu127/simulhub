# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_version.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-24 : une préversion passe avant la version finale, VS4) ; 1.0 (2026-12-17)
================================================================================

ROLE DU MODULE
--------------
Donne la VERSION GLOBALE de SimulHub (« 7.5 »), celle des livraisons et des
étiquettes GitHub, pour l'afficher (titre de la fenêtre, Réglages) et, plus
tard, pour que l'outil de mise à jour la compare à la dernière publiée.

Jusqu'ici cette version n'était écrite que dans docs/etat_versions.md :
l'application ne la connaissait pas, et rien ne permettait de savoir quelle
version tournait sur un poste.

PLACE DANS L'ARCHITECTURE
-------------------------
    VERSION            fichier texte à la racine de SimulHub, une ligne
       |
    hub_version.py     CE MODULE : lit et compare, n'écrit rien
       |
    bureau/hub_gui.py  affiche

Le fichier VERSION est à la racine, et non dans un module Python, pour être
lisible sans Python : par l'installeur (Inno Setup), par un script de
publication, ou à l'œil dans l'explorateur.

INVARIANTS
----------
  VS1 Une SEULE source : le fichier VERSION. On le change AVANT de poser
      l'étiquette de la version (docs/etat_versions.md le rappelle).
  VS2 La lecture ne lève jamais : un fichier absent ou vide donne
      VERSION_INCONNUE. Afficher « ? » vaut mieux qu'empêcher SimulHub de
      démarrer pour une question d'affichage.
  VS3 Ce module ne connaît ni Qt, ni aucun processus, ni le réseau (règle du
      paquet coeur/).
  VS4 Une version s'écrit en nombres séparés par des points (« 7.4.1 »). Un
      « v » initial est toléré en lecture (étiquettes « v7.4 » et « 7.4 »
      acceptées par le workflow du serveur, G2). Un suffixe après un tiret
      désigne une PRÉVERSION (1.1) : « 8.0-pre1 » passe après 7.5 et AVANT
      « 8.0 », et « 8.0-pre2 » avant « 8.0-pre10 ». Avant la 1.1, le suffixe
      était ignoré : un poste en préversion ne se voyait jamais proposer la
      version finale.
================================================================================
"""

from __future__ import annotations

import re
from pathlib import Path

__version__ = "1.1"

NOM_FICHIER_VERSION = "VERSION"
VERSION_INCONNUE = "?"

# Racine de SimulHub : coeur/ est juste en dessous.
RACINE_SIMULHUB = Path(__file__).resolve().parents[1]

_NUMEROS = re.compile(r"^[vV]?(?P<nombres>\d+(?:\.\d+)*)(?:-(?P<suffixe>\S+))?")


def lire_version(racine: Path | None = None) -> str:
    """Version globale écrite dans <racine>/VERSION (VS1, VS2).

    Args:
        racine : dossier de SimulHub ; par défaut, celui de ce module.

    Returns:
        Le texte de la première ligne non vide, sans espaces ; VERSION_INCONNUE
        si le fichier est absent, illisible ou vide.
    """
    chemin = Path(racine or RACINE_SIMULHUB) / NOM_FICHIER_VERSION
    try:
        texte = chemin.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return VERSION_INCONNUE
    for ligne in texte.splitlines():
        if ligne.strip():
            return ligne.strip()
    return VERSION_INCONNUE


def cle_de_version(texte: str) -> tuple[int, ...] | None:
    """Clé des seuls NOMBRES d'une version, ou None si illisible.

    Le suffixe de préversion n'y est pas : voir est_plus_recente (VS4).

    « 7.4 » et « 7.4.0 » donnent la même clé : les zéros de fin sont retirés.
    """
    correspondance = _NUMEROS.match((texte or "").strip())
    if correspondance is None:
        return None
    nombres = [int(n) for n in correspondance.group("nombres").split(".")]
    while len(nombres) > 1 and nombres[-1] == 0:
        nombres.pop()
    return tuple(nombres)


def _cle_de_suffixe(texte: str) -> tuple:
    """Rang d'une version parmi celles de mêmes nombres (VS4).

    Une version finale passe après toutes ses préversions. Les nombres du
    suffixe se comparent comme des nombres (pre2 avant pre10). Chaque morceau
    porte son type (0 nombre, 1 texte) : Python refuse de comparer les deux.
    """
    correspondance = _NUMEROS.match((texte or "").strip())
    suffixe = correspondance.group("suffixe") if correspondance else None
    if not suffixe:
        return (1,)
    morceaux = re.findall(r"[0-9]+|[^0-9]+", suffixe.lower())
    return (0, tuple((0, int(m), "") if m[0] in "0123456789" else (1, 0, m)
                     for m in morceaux))


def est_plus_recente(candidate: str, installee: str) -> bool:
    """Vrai si `candidate` est strictement plus récente que `installee`.

    Une version illisible n'est jamais « plus récente » : on ne propose pas
    une mise à jour qu'on ne sait pas situer. Une version installée illisible
    (« ? ») est en revanche dépassée par toute version lisible.
    """
    cle_candidate = cle_de_version(candidate)
    if cle_candidate is None:
        return False
    cle_installee = cle_de_version(installee)
    if cle_installee is None:
        return True
    return ((cle_candidate, _cle_de_suffixe(candidate))
            > (cle_installee, _cle_de_suffixe(installee)))
