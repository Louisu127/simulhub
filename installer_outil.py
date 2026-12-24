# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — installer_outil.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-24)
================================================================================

ROLE DU SCRIPT
--------------
Télécharge et installe un programme externe déclaré dans hub_config.ini
([telechargement:<dossier>]). Lancé par l'assistant d'installation
(installeur/SimulHub.iss, case « OpenCourant »), ou à la main depuis le
dossier de SimulHub :

    python\\python.exe installer_outil.py OpenRADIOSS

Tout le travail est dans coeur/hub_telechargement.py (TL1–TL6) ; ce script
affiche l'avancement et rend un code. Il est à la racine parce que Python place
le dossier du script lancé en tête de son chemin : « coeur » est ainsi trouvé.

INVARIANTS
----------
  IO1 Bibliothèque standard seulement : il doit fonctionner même si pip a
      échoué juste avant.
  IO2 Code 0 : outil en place (installé, ou déjà là). Code 1 : échec, rien n'a
      changé. Le message final va aussi dans --compte-rendu (UTF-8 avec BOM,
      lu par Inno Setup), parce que la console se ferme avec le script.
================================================================================
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

__version__ = "1.0"

RACINE = Path(__file__).resolve().parent


class Avancement:
    """Affiche un pourcentage sur une seule ligne, quand il change."""

    def __init__(self) -> None:
        self.dernier = -1

    def __call__(self, fait: int, total: int) -> None:
        if total <= 0:
            return
        pourcent = min(100, fait * 100 // total)
        if pourcent != self.dernier:
            self.dernier = pourcent
            print(f"\r  {pourcent:3d} %", end="\n" if pourcent == 100 else "", flush=True)


def principal(arguments: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Télécharge et installe un outil externe.")
    analyseur.add_argument("dossier", help="nom de la section [telechargement:<dossier>]")
    analyseur.add_argument("--langue", default="fr")
    analyseur.add_argument("--compte-rendu", type=Path)
    analyseur.add_argument("--ini", type=Path, default=RACINE / "hub_config.ini")
    args = analyseur.parse_args(arguments)

    # Sortie redirigée sous Windows : cp1252 ne sait pas écrire « … » partout.
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(errors="replace")

    from coeur import hub_langue
    from coeur.hub_core import ErreurSimulHub, charger_configuration
    from coeur.hub_telechargement import telecharger_et_installer
    # charger() ne lève jamais : langue inconnue = français (LG2 de hub_langue).
    hub_langue.installer(hub_langue.charger(RACINE / "langues", "simulhub", args.langue))
    try:
        resultat = telecharger_et_installer(
            args.dossier, charger_configuration(args.ini),
            sur_etape=lambda texte: print(texte, flush=True), sur_avancement=Avancement())
        code, message = 0, resultat.message
    except (ErreurSimulHub, OSError) as erreur:
        code, message = 1, str(erreur)
    print("\n" + message, flush=True)
    if args.compte_rendu is not None:
        try:
            args.compte_rendu.write_text(message, encoding="utf-8-sig")
        except OSError:
            pass                    # le code de retour suffit à signaler l'échec
    return code


if __name__ == "__main__":
    sys.exit(principal())
