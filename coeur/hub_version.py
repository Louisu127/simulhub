# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_version.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17)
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
      acceptées par le workflow du serveur, G2) ; tout suffixe après un
      tiret (« 7.5-dev ») est ignoré dans la comparaison.
================================================================================
"""

from __future__ import annotations

import re
from pathlib import Path

__version__ = "1.0"

NOM_FICHIER_VERSION = "VERSION"
VERSION_INCONNUE = "?"

# Racine de SimulHub : coeur/ est juste en dessous.
RACINE_SIMULHUB = Path(__file__).resolve().parents[1]

_NUMEROS = re.compile(r"^[vV]?(?P<nombres>\d+(?:\.\d+)*)")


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
    """Clé de comparaison d'une version (VS4), ou None si illisible.

    « 7.4 » et « 7.4.0 » donnent la même clé : les zéros de fin sont retirés.
    """
    correspondance = _NUMEROS.match((texte or "").strip())
    if correspondance is None:
        return None
    nombres = [int(n) for n in correspondance.group("nombres").split(".")]
    while len(nombres) > 1 and nombres[-1] == 0:
        nombres.pop()
    return tuple(nombres)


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
    return cle_candidate > cle_installee
