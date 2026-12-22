# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — maj_simulhub.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-22 : manifeste de la version cible) ; 1.0 (2026-12-17)
================================================================================

ROLE DU SCRIPT
--------------
Processus qui APPLIQUE une mise à jour de SimulHub (ou un retour arrière),
lancé par SimulHub juste avant de se fermer (onglet « Mises à jour » de
Réglages). Il :

  1. attend que SimulHub soit fermé (numéro de processus --pid, 2 minutes au
     plus ; au-delà, il abandonne sans rien modifier) ;
  2. applique la version préparée avec coeur/hub_maj.appliquer (sauvegarde,
     copie, suppressions, retour en arrière automatique en cas d'erreur) ;
  3. relance pip si le manifeste de dépendances a changé ;
  4. écrit le compte rendu dans _maj/resultat.json, que SimulHub affiche au
     démarrage suivant, et relance SimulHub.

Il est lancé DEPUIS LA VERSION PRÉPARÉE (_maj/nouvelle/maj_simulhub.py) :
Python place le dossier du script en tête de son chemin, c'est donc le code
de la NOUVELLE version qui applique la mise à jour. Une correction de ce
script profite ainsi à la mise à jour même qui l'apporte. Un retour arrière
utilise le script en place.

Ce script lance des processus (pip, SimulHub) : il n'est pas dans coeur/, qui
n'en lance pas (MJ6 de hub_maj).

INVARIANTS
----------
  MS1 Rien n'est modifié tant que SimulHub tourne : si le processus --pid ne
      s'est pas terminé dans le délai, abandon, compte rendu en échec.
  MS2 Les chemins protégés sont ceux du .ini EN PLACE (réglages, outils
      externes...), complétés d'une liste minimale toujours appliquée
      (PROTEGES_MINIMUM) : même un .ini illisible ne peut pas exposer les
      réglages personnels ni les interpréteurs.
  MS3 SimulHub est TOUJOURS relancé à la fin, réussite ou échec : l'utilisateur
      ne doit pas se retrouver sans application et sans message.
================================================================================
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

__version__ = "1.1"

DELAI_FERMETURE = 120          # secondes
PROTEGES_MINIMUM = ["_maj", "hub_config_local.ini", "*.sauvegarde",
                    "hub_preferences.json", "python", "WPy64-*", "exemples",
                    ".git", "outils/RadEdit/python",
                    "outils/RadEdit/rad_config_local.ini"]


def attendre_fin(pid: int, delai: float) -> bool:
    """Vrai si le processus `pid` est terminé dans le délai (MS1)."""
    if pid <= 0:
        return True
    if os.name == "nt":
        import ctypes
        noyau = ctypes.windll.kernel32
        poignee = noyau.OpenProcess(0x00100000, False, pid)      # SYNCHRONIZE
        if not poignee:
            return True                                           # déjà fini
        try:
            return noyau.WaitForSingleObject(poignee, int(delai * 1000)) == 0
        finally:
            noyau.CloseHandle(poignee)
    limite = time.time() + delai
    while time.time() < limite:
        try:
            os.kill(pid, 0)
        except OSError:
            return True
        time.sleep(0.2)
    return False


def interpreteur(fenetre: bool) -> str:
    """pythonw.exe (fenêtre) ou python.exe (console) à côté de l'interpréteur."""
    courant = Path(sys.executable)
    voulu = courant.with_name("pythonw.exe" if fenetre else "python.exe")
    return str(voulu) if voulu.is_file() else str(courant)


def motifs(cible: Path, source: Path) -> list[str]:
    """MS2 : motifs du .ini en place, sinon du livré de la source, + minimum."""
    from coeur.hub_core import ErreurSimulHub, charger_configuration
    from coeur.hub_maj import motifs_proteges
    for ini, avec_local in ((cible / "hub_config.ini", True),
                            (source / "hub_config.ini", False)):
        try:
            return motifs_proteges(charger_configuration(ini, avec_local=avec_local)) + PROTEGES_MINIMUM
        except (ErreurSimulHub, OSError, ValueError):
            continue
    return list(PROTEGES_MINIMUM)


def principal(arguments: list[str] | None = None) -> int:
    lecteur = argparse.ArgumentParser(description="Applique une mise à jour de SimulHub.")
    lecteur.add_argument("--cible", required=True, type=Path)
    lecteur.add_argument("--source", required=True, type=Path)
    lecteur.add_argument("--pid", type=int, default=0)
    lecteur.add_argument("--canal", default="stable")
    lecteur.add_argument("--commit", default="")
    lecteur.add_argument("--date", default="")
    lecteur.add_argument("--retour", action="store_true",
                         help="la source est une sauvegarde (retour arrière)")
    lecteur.add_argument("--sans-relance", action="store_true")
    args = lecteur.parse_args(arguments)

    from coeur import hub_maj
    cible = args.cible.resolve()
    source = args.source.resolve()
    hub_maj.journaliser(cible, f"début : source={source} retour={args.retour}")

    if not attendre_fin(args.pid, DELAI_FERMETURE):
        resultat = hub_maj.ResultatMaj(
            ok=False, message="SimulHub ne s'est pas fermé : mise à jour abandonnée, rien n'a été modifié.")
    else:
        if args.retour:
            nouvelle = hub_maj.installee_de_sauvegarde(source)
        else:
            nouvelle = hub_maj.Installee(canal=args.canal, commit=args.commit, date=args.date)
        fichier = cible / hub_maj.fichier_dependances(source).name
        try:
            resultat = hub_maj.appliquer(source, cible, motifs(cible, source), nouvelle)
        except hub_maj.ErreurMaj as erreur:
            resultat = hub_maj.ResultatMaj(ok=False, message=str(erreur))
        if resultat.ok and resultat.dependances_changees:
            hub_maj.journaliser(cible, "paquets : pip install -r " + str(fichier))
            options = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
            try:
                fini = subprocess.run(  # noqa: S603 — arguments fixes, shell=False
                    [interpreteur(False), "-m", "pip", "install", "--no-warn-script-location",
                     "-r", str(fichier)], cwd=str(cible), capture_output=True, text=True,
                    timeout=3600, **options)
                hub_maj.journaliser(cible, (fini.stdout or "")[-4000:] + (fini.stderr or "")[-4000:])
                if fini.returncode != 0:
                    resultat.message += ("\n\nLa liste des paquets Python a changé mais pip a "
                                         "échoué : lancez Installer_dependances.bat.")
            except (OSError, subprocess.SubprocessError) as erreur:
                resultat.message += f"\n\npip n'a pas pu être lancé ({erreur}) : lancez Installer_dependances.bat."
    hub_maj.journaliser(cible, f"fin : ok={resultat.ok} {resultat.message}")
    hub_maj.ecrire_resultat(cible, resultat)

    if not args.sans_relance:                                   # MS3
        options = {}
        if os.name == "nt":
            options["creationflags"] = (subprocess.CREATE_NEW_PROCESS_GROUP
                                        | getattr(subprocess, "DETACHED_PROCESS", 0))
        try:
            subprocess.Popen([interpreteur(True), "-m", "bureau.hub_gui"],  # noqa: S603
                             cwd=str(cible), **options)
        except OSError as erreur:
            hub_maj.journaliser(cible, f"relance impossible : {erreur}")
    return 0 if resultat.ok else 1


if __name__ == "__main__":
    sys.exit(principal())
