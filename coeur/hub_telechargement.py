# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_telechargement.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-24)
================================================================================

ROLE DU MODULE
--------------
Télécharge un programme externe depuis les releases GitHub de son projet, puis
le confie à hub_installation. Premier usage (demande de Louis, 2026-12-24) :
la case « OpenCourant » de l'assistant d'installation de SimulHub.

Ce qu'il faut télécharger est dans le .ini, jamais ici :

    [telechargement:OpenRADIOSS]        nom du dossier sous {outils}
    depot   = OpenCourant/OpenCourant   projet GitHub
    fichier = OpenCourant_win64.zip     fichier joint à la release

On n'écrit PAS d'adresse complète : OpenCourant ne garde que ses trois
dernières releases (étiquettes latest-AAAAMMJJ), une adresse figée cesserait
donc de répondre au bout de quelques semaines. Contrepartie : la version
installée est la plus récente publiée, pas une version essayée avec SimulHub.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_core           lit [telechargement:*] (Configuration.telechargements)
    hub_maj            lire_url, telecharger : seul accès au réseau (MJ5)
    hub_installation   vérifie le zip et remplit {outils}\\<dossier> (IN1–IN7)
        |
    hub_telechargement CE MODULE : choisit la release, vérifie, enchaîne
        |
    installer_outil.py script lancé par installeur/SimulHub.iss

INVARIANTS
----------
  TL1 Un programme DÉJÀ INSTALLÉ (tous ses exécutables présents) n'est ni
      téléchargé ni remplacé : relancer l'assistant d'installation ne change
      pas de solveur en silence. Pour en changer : Réglages > Outils externes.
  TL2 La release retenue est la plus récente qui PORTE le fichier voulu,
      brouillons et préversions écartés. « releases/latest » ne suffit pas :
      un projet peut publier autre chose (bibliothèque, outil) entre-temps.
  TL3 Rien n'est installé si la taille ou l'empreinte SHA-256 annoncées par
      GitHub ne correspondent pas au fichier reçu. Si GitHub n'annonce pas
      d'empreinte, restent la taille et les contrôles du zip.
  TL4 Le zip est écrit dans {outils}\\_telechargement_<dossier> (même disque
      que la destination), effacé à la fin, réussite ou échec.
  TL5 Après l'installation, FICHIER_MARQUEUR est écrit dans le dossier de
      l'outil : version, adresse, empreinte. La désinstallation de SimulHub
      n'efface que les dossiers qui le portent (IS2 de SimulHub.iss). Une
      installation ultérieure depuis un zip remplace le dossier, donc le
      marqueur disparaît : le programme est alors celui de l'utilisateur.
  TL6 Ni Qt, ni processus.
================================================================================
"""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from coeur.hub_core import Configuration
from coeur.hub_installation import (
    ErreurInstallation,
    analyser_zip,
    installer_depuis_zip,
    outils_installables,
)
from coeur.hub_langue import tr
from coeur.hub_maj import API_GITHUB, _lire_json, lire_url, telecharger

__version__ = "1.0"

PREFIXE_TELECHARGEMENT = "_telechargement_"
FICHIER_MARQUEUR = "_installe_par_simulhub.txt"
RELEASES_LUES = 30
MO = 1024 * 1024


@dataclass
class FichierPublie:
    """Fichier joint à une release GitHub."""
    version: str          # étiquette de la release
    url: str
    octets: int           # 0 si GitHub ne l'annonce pas
    sha256: str           # vide si GitHub ne l'annonce pas


@dataclass
class ResultatOutil:
    """Fin de l'opération. `installe` est faux si l'outil était déjà là (TL1)."""
    installe: bool
    message: str


def chercher_fichier(depot: str, fichier: str, lecteur: Callable = lire_url) -> FichierPublie:
    """Release la plus récente de `depot` qui porte `fichier` (TL2).

    Raises:
        ErreurMaj : GitHub injoignable.
        ErreurInstallation : aucune release ne porte ce fichier.
    """
    releases = _lire_json(f"{API_GITHUB}/repos/{depot}/releases?per_page={RELEASES_LUES}", lecteur)
    trouves = []
    for release in releases if isinstance(releases, list) else []:
        if release.get("draft") or release.get("prerelease"):
            continue
        for joint in release.get("assets") or []:
            if joint.get("name") == fichier and joint.get("browser_download_url"):
                empreinte = str(joint.get("digest") or "")
                trouves.append((str(release.get("published_at") or ""), FichierPublie(
                    version=str(release.get("tag_name") or ""),
                    url=str(joint["browser_download_url"]),
                    octets=int(joint.get("size") or 0),
                    sha256=empreinte[7:].lower() if empreinte.startswith("sha256:") else "")))
    if not trouves:
        raise ErreurInstallation(
            tr("Aucune release de {depot} ne contient {fichier}.").format(depot=depot, fichier=fichier))
    # Dates ISO 8601 en UTC : l'ordre alphabétique est l'ordre du temps.
    return max(trouves, key=lambda t: t[0])[1]


def verifier_fichier(chemin: Path, publie: FichierPublie) -> None:
    """TL3 : taille et empreinte du fichier reçu. Lève ErreurInstallation."""
    taille = chemin.stat().st_size
    if publie.octets and taille != publie.octets:
        raise ErreurInstallation(
            tr("Téléchargement incomplet : {recu} octets reçus sur {attendu}.").format(
                recu=taille, attendu=publie.octets))
    if publie.sha256:
        with open(chemin, "rb") as flux:
            recue = hashlib.file_digest(flux, "sha256").hexdigest()
        if recue != publie.sha256:
            raise ErreurInstallation(
                tr("Fichier téléchargé refusé : son empreinte n'est pas celle annoncée par GitHub."))


def telecharger_et_installer(dossier: str, config: Configuration,
                             sur_etape: Callable[[str], None] | None = None,
                             sur_avancement: Callable[[int, int], None] | None = None,
                             lecteur: Callable = lire_url) -> ResultatOutil:
    """Installe dans {outils}\\<dossier> la dernière version publiée.

    Args:
        dossier        : nom de la section [telechargement:<dossier>].
        sur_etape      : appelée avec une phrase au début de chaque étape.
        sur_avancement : appelée avec (octets faits, octets au total).

    Raises:
        ErreurSimulHub (ErreurInstallation, ErreurMaj) : échec ; le dossier de
            l'outil n'a pas changé.
    """
    dire = sur_etape or (lambda _texte: None)
    source = config.telechargements.get(dossier.lower())
    if source is None:
        raise ErreurInstallation(
            tr("Aucune section [telechargement:{dossier}] dans la configuration.").format(dossier=dossier))
    installable = next((i for i in outils_installables(config)
                        if i.dossier.lower() == dossier.lower()), None)
    if installable is None:
        raise ErreurInstallation(
            tr("Aucun outil de la configuration n'utilise le dossier {dossier}.").format(dossier=dossier))
    if installable.installe:                                                # TL1
        return ResultatOutil(False, tr("{dossier} est déjà installé : rien n'a été changé.").format(
            dossier=installable.dossier))

    dire(tr("Recherche de la dernière version de {depot}…").format(depot=source.depot))
    publie = chercher_fichier(source.depot, source.fichier, lecteur)
    travail = Path(config.dossier_outils) / (PREFIXE_TELECHARGEMENT + installable.dossier)
    try:
        dire(tr("Téléchargement de {fichier} ({version}, {mo} Mo)…").format(
            fichier=source.fichier, version=publie.version, mo=round(publie.octets / MO)))
        archive = telecharger(publie.url, travail / "archive.zip", sur_avancement, lecteur=lecteur)
        verifier_fichier(archive, publie)
        plan = analyser_zip(archive, installable, config)
        libre = shutil.disk_usage(travail).free
        if libre < plan.octets:
            raise ErreurInstallation(
                tr("Place insuffisante sur le disque : {besoin} Mo nécessaires, {libre} Mo libres.").format(
                    besoin=round(plan.octets / MO), libre=round(libre / MO)))
        dire(tr("Extraction de {n} fichiers ({mo} Mo)…").format(
            n=plan.fichiers, mo=round(plan.octets / MO)))
        remarques = installer_depuis_zip(archive, installable, config, sur_avancement)
    finally:
        shutil.rmtree(travail, ignore_errors=True)                          # TL4
    try:                                                                    # TL5
        (installable.chemin / FICHIER_MARQUEUR).write_text(
            f"version = {publie.version}\nadresse = {publie.url}\nsha256 = {publie.sha256}\n",
            encoding="utf-8")
    except OSError as erreur:
        # Le programme est en place ; seule la désinstallation l'ignorera.
        remarques.append(str(erreur))
    return ResultatOutil(True, "\n".join(
        [tr("{fichier} ({version}) est installé dans {chemin}.").format(
            fichier=source.fichier, version=publie.version, chemin=installable.chemin)] + remarques))
