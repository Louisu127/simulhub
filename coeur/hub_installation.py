# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_installation.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-17 : réglages de l'outil gardés au remplacement, IN2 révisé) ;
          1.1 (2026-12-17 : dossiers vides du zip recréés, IN7) ; 1.0 (2026-12-17)
================================================================================

ROLE DU MODULE
--------------
Installe un programme EXTERNE (PrePoMax, ParaView, OpenRADIOSS, Notepad++...)
dans le dossier des outils de SimulHub, à partir de son archive .zip. C'est le
moteur de l'onglet « Outils externes » de la boîte Réglages (demande de
Louis, 2026-12-17) : choisir le zip téléchargé, et SimulHub le dézippe au bon
endroit, sans manipulation dans l'explorateur.

« Le bon endroit » n'est écrit nulle part en dur : il se déduit des commandes
du .ini. Une commande « {outils}\\ParaView\\bin\\paraview.exe ... » dit que
ParaView vit dans {outils}\\ParaView et qu'on doit y trouver bin\\paraview.exe.
Plusieurs outils peuvent partager un dossier (OpenRADIOSS : starter, moteur,
deux convertisseurs) ; tous leurs exécutables doivent alors être dans le zip.

Le dossier de tête des archives varie (« ParaView-6.0.1-Windows-Python3.12-
msvc2017-AMD64\\bin\\paraview.exe », « OpenRadioss\\exec\\... », ou rien) :
on cherche dans le zip l'exécutable attendu, et ce qui le précède est retiré.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_core          configuration : commandes des outils, dossier des outils
        |
    hub_installation  CE MODULE : lit un zip, l'extrait dans {outils}\\<dossier>
        |
    hub_gui_reglages  onglet « Outils externes », tâche de fond, confirmation

Modules qui écrivent, chacun sur son terrain : hub_actions (études),
hub_etat (état des études), hub_reglages (réglages de SimulHub), et ce module,
dans le seul dossier des outils.

INVARIANTS
----------
  IN1 Ce module n'écrit QUE dans le dossier des outils (config.dossier_outils)
      : le dossier de l'outil, un dossier provisoire « _installation_<nom> »
      et un dossier « _a_supprimer_<nom> » à côté (préfixe « _ » : ignorés
      partout). Jamais dans une étude, jamais ailleurs.
  IN2 L'ancien dossier est REMPLACÉ, sans copie (choix de Louis,
      2026-12-17), SAUF les fichiers que le .ini déclare à garder
      ([outil:<id>] conserver, I23 de hub_core ; révisé à la demande de
      Louis le 2026-12-17 : PrePoMax range ses réglages et sa bibliothèque de
      matériaux dans son propre dossier). Ces fichiers sont recopiés de
      l'ancien dossier dans le nouveau, en écrasant ceux du zip, AVANT le
      remplacement : un échec de copie laisse donc l'ancien dossier intact.
      Contrepartie : une version neuve de ces fichiers livrée dans le zip
      (bibliothèque de matériaux enrichie, par exemple) est ignorée.
      Le remplacement n'a lieu qu'APRÈS une extraction complète et vérifiée :
      tous les exécutables attendus sont présents dans le dossier provisoire.
      Un zip incomplet, une extraction interrompue ou une erreur laissent
      l'ancien dossier intact. La confirmation du remplacement est demandée
      par l'interface, pas ici.
  IN3 Un dossier livré avec SimulHub ([general] dossiers_livres : RadEdit,
      inp2rad...) n'est jamais installable : le remplacer effacerait une
      partie de SimulHub. Seuls les dossiers DIRECTEMENT sous {outils} sont
      installables (pas de « {outils}\\a\\b » comme dossier).
  IN4 Aucune entrée du zip ne peut sortir du dossier de destination : un nom
      absolu, avec lecteur ou avec « .. » fait refuser TOUTE l'archive avant
      la moindre écriture (« zip slip »).
  IN5 Sous Windows, l'extraction passe par des chemins « \\\\?\\ » : les
      archives d'OpenRADIOSS dépassent la limite des 260 caractères, et sans
      ce préfixe l'extraction échouerait au milieu.
  IN6 Ce module ne connaît ni Qt ni aucun processus. L'avancement est rendu
      par une fonction de rappel (octets écrits, octets au total), et un
      arrêt se demande par une fonction qui rend vrai.
  IN7 (1.1) Les dossiers VIDES du zip sont recréés. Un programme peut en
      dépendre : PrePoMax livre un dossier de travail vide (son réglage
      « Work directory » le désigne) et refuse d'ouvrir une géométrie s'il
      manque (« The work directory does not exist. », constaté par Louis le
      2026-12-17). Mêmes contrôles qu'un fichier (IN4).
================================================================================
"""

from __future__ import annotations

import os
import re
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Callable

from coeur.hub_core import Configuration, ErreurSimulHub
from coeur.hub_langue import tr

__version__ = "1.2"

PREFIXE_PROVISOIRE = "_installation_"
PREFIXE_A_SUPPRIMER = "_a_supprimer_"
TAILLE_BLOC = 1024 * 1024

# « {outils}\Dossier\chemin\vers\programme.exe » dans une commande. Le chemin
# s'arrête au premier guillemet ou blanc : les commandes du .ini entourent
# leurs chemins de guillemets (« "{outils}\Notepad++\notepad++.exe" »).
_CHEMIN_OUTIL = re.compile(r"\{outils\}[\\/](?P<chemin>[^\"\s]+)")


class ErreurInstallation(ErreurSimulHub):
    """Zip inutilisable, dossier protégé, ou remplacement impossible."""


@dataclass
class OutilInstallable:
    """Un dossier de {outils} que l'onglet « Outils externes » sait remplir.

    dossier      : nom du dossier sous {outils} (« ParaView »).
    chemin       : son chemin absolu.
    executables  : chemins relatifs attendus, en « / » (« bin/paraview.exe »).
    libelles     : libellés des outils du .ini qui l'utilisent.
    conserver    : fichiers gardés au remplacement (IN2), relatifs, en « / »,
                   réunis depuis les outils du .ini qui partagent le dossier.
    """
    dossier: str
    chemin: Path
    executables: list[str] = field(default_factory=list)
    libelles: list[str] = field(default_factory=list)
    conserver: list[str] = field(default_factory=list)

    def conserves_presents(self) -> list[str]:
        """Fichiers à garder qui existent dans le dossier actuel (IN2)."""
        return [c for c in self.conserver
                if (self.chemin / Path(*PurePosixPath(c).parts)).is_file()]

    @property
    def manquants(self) -> list[str]:
        """Exécutables attendus absents du disque (liste vide = installé)."""
        return [e for e in self.executables if not (self.chemin / e).is_file()]

    @property
    def installe(self) -> bool:
        return self.chemin.is_dir() and not self.manquants


def outils_installables(config: Configuration) -> list[OutilInstallable]:
    """Dossiers d'outils externes déduits des commandes du .ini (IN3).

    Un dossier n'apparaît qu'une fois, avec tous les exécutables que ses
    outils attendent, dans l'ordre de déclaration du .ini. Les dossiers livrés
    avec SimulHub sont exclus.
    """
    livres = {d.lower() for d in config.dossiers_livres}
    par_dossier: dict[str, OutilInstallable] = {}
    for outil in config.outils.values():
        for correspondance in _CHEMIN_OUTIL.finditer(outil.commande):
            morceaux = [m for m in re.split(r"[\\/]", correspondance.group("chemin")) if m]
            if len(morceaux) < 2:
                continue            # {outils}\programme.exe : pas de dossier propre
            dossier, relatif = morceaux[0], "/".join(morceaux[1:])
            if dossier.lower() in livres or dossier.startswith(("{", "_")):
                continue
            cle = dossier.lower()
            if cle not in par_dossier:
                par_dossier[cle] = OutilInstallable(
                    dossier=dossier, chemin=Path(config.dossier_outils) / dossier)
            installable = par_dossier[cle]
            if relatif not in installable.executables:
                installable.executables.append(relatif)
            if outil.libelle not in installable.libelles:
                installable.libelles.append(outil.libelle)
            for relatif_garde in outil.conserver:
                if relatif_garde not in installable.conserver:
                    installable.conserver.append(relatif_garde)
    return list(par_dossier.values())


# =============================================================================
# Lecture du zip : où est le programme dans l'archive ?
# =============================================================================

def _nom_normalise(nom: str) -> str:
    """Nom d'entrée de zip en « / », sans « / » final."""
    return nom.replace("\\", "/").rstrip("/")


def _entree_sure(relatif: str) -> bool:
    """IN4 : un chemin relatif qui ne peut pas sortir de la destination."""
    if not relatif:
        return False
    chemin = PurePosixPath(relatif)
    if chemin.is_absolute() or ":" in chemin.parts[0]:
        return False
    return ".." not in chemin.parts


def prefixe_dans_le_zip(noms: list[str], executables: list[str]) -> str:
    """Dossier de tête à retirer pour que les exécutables tombent en place.

    Args:
        noms        : noms des entrées du zip.
        executables : chemins relatifs attendus, en « / ».

    Returns:
        Le préfixe, « » ou « Dossier/ » ou « a/b/ ». Le plus court qui
        convient à TOUS les exécutables (comparaison sans la casse, comme
        Windows).

    Raises:
        ErreurInstallation : aucun emplacement du zip ne contient tous les
            exécutables : ce n'est pas l'archive de ce programme.
    """
    if not executables:
        raise ErreurInstallation(tr("Aucun exécutable attendu : rien à vérifier dans l'archive."))
    presents = {_nom_normalise(n).lower() for n in noms}
    premier = executables[0].lower()
    candidats = set()
    for nom in presents:
        if nom == premier:
            candidats.add("")
        elif nom.endswith("/" + premier):
            candidats.add(nom[: -len(premier)])
    valables = [p for p in candidats
                if all((p + e.lower()) in presents for e in executables)]
    if not valables:
        raise ErreurInstallation(
            tr("Cette archive ne contient pas {liste} : ce n'est pas le bon "
               "programme, ou pas la version Windows en zip.").format(liste=", ".join(executables)))
    court = min(valables, key=lambda p: (p.count("/"), len(p)))
    # On rend le préfixe avec la casse réelle du zip, pour le comparer aux noms.
    for nom in noms:
        normal = _nom_normalise(nom)
        if normal.lower().startswith(court) and court:
            return normal[: len(court)]
    return court


@dataclass
class PlanInstallation:
    """Ce que fera l'installation d'un zip, calculé sans rien écrire.

    prefixe   : dossier de tête retiré.
    fichiers  : nombre de fichiers extraits.
    octets    : taille totale décompressée.
    remplace  : vrai si le dossier de l'outil existe déjà (IN2 : l'interface
                doit alors demander confirmation).
    conserves : fichiers de réglages de l'ancien dossier qui seront gardés.
    """
    prefixe: str
    fichiers: int
    octets: int
    remplace: bool
    conserves: list[str] = field(default_factory=list)


def _entrees_a_extraire(archive: zipfile.ZipFile, prefixe: str
                        ) -> list[tuple[zipfile.ZipInfo, str]]:
    """(entrée, chemin relatif dans la destination) des fichiers sous le préfixe.

    Raises:
        ErreurInstallation : une entrée sortirait de la destination (IN4).
    """
    bas = prefixe.lower()
    resultat = []
    for info in archive.infolist():
        normal = _nom_normalise(info.filename)
        if not normal.lower().startswith(bas):
            continue
        relatif = normal[len(prefixe):]
        if info.is_dir() or not relatif:
            continue
        if not _entree_sure(relatif):
            raise ErreurInstallation(
                tr("Archive refusée : l'entrée « {nom} » sortirait du dossier de "
                   "destination.").format(nom=info.filename))
        resultat.append((info, relatif))
    return resultat


def _dossiers_a_creer(archive: zipfile.ZipFile, prefixe: str) -> list[str]:
    """Chemins relatifs des dossiers du zip sous le préfixe, vides compris (IN7).

    Raises:
        ErreurInstallation : un nom sortirait de la destination (IN4).
    """
    bas = prefixe.lower()
    resultat = []
    for info in archive.infolist():
        normal = _nom_normalise(info.filename)
        if not info.is_dir() or not normal.lower().startswith(bas):
            continue
        relatif = normal[len(prefixe):].strip("/")
        if not relatif:
            continue
        if not _entree_sure(relatif):
            raise ErreurInstallation(
                tr("Archive refusée : l'entrée « {nom} » sortirait du dossier de "
                   "destination.").format(nom=info.filename))
        resultat.append(relatif)
    return resultat


def analyser_zip(chemin_zip: Path, installable: OutilInstallable,
                 config: Configuration) -> PlanInstallation:
    """Vérifie un zip pour un outil, sans rien écrire (IN3, IN4).

    Raises:
        ErreurInstallation : dossier protégé, zip illisible, programme absent
            de l'archive, ou entrée dangereuse.
    """
    _verifier_dossier(installable, config)
    try:
        with zipfile.ZipFile(chemin_zip) as archive:
            prefixe = prefixe_dans_le_zip(archive.namelist(), installable.executables)
            entrees = _entrees_a_extraire(archive, prefixe)
            _dossiers_a_creer(archive, prefixe)          # IN4 vérifié avant écriture
    except (OSError, zipfile.BadZipFile) as erreur:
        raise ErreurInstallation(
            tr("Archive illisible : {chemin} ({erreur})").format(chemin=chemin_zip, erreur=erreur)) from erreur
    return PlanInstallation(
        prefixe=prefixe,
        fichiers=len(entrees),
        octets=sum(info.file_size for info, _ in entrees),
        remplace=installable.chemin.exists(),
        conserves=installable.conserves_presents(),
    )


def _verifier_dossier(installable: OutilInstallable, config: Configuration) -> None:
    """IN1, IN3 : un dossier directement sous {outils}, et non livré."""
    dossier_outils = Path(config.dossier_outils).resolve()
    if installable.chemin.resolve().parent != dossier_outils:
        raise ErreurInstallation(
            tr("{chemin} n'est pas directement dans le dossier des outils.").format(chemin=installable.chemin))
    if installable.dossier.lower() in {d.lower() for d in config.dossiers_livres}:
        raise ErreurInstallation(
            tr("{dossier} est livré avec SimulHub : il ne s'installe pas depuis "
               "un zip.").format(dossier=installable.dossier))


# =============================================================================
# Extraction et remplacement
# =============================================================================

def _long(chemin: Path) -> str:
    """IN5 : chemin utilisable au-delà de 260 caractères sous Windows."""
    texte = str(Path(chemin).resolve())
    if os.name == "nt" and not texte.startswith("\\\\?\\"):
        if texte.startswith("\\\\"):
            return "\\\\?\\UNC\\" + texte[2:]
        return "\\\\?\\" + texte
    return texte


def _supprimer(chemin: Path) -> None:
    """Supprime un dossier (chemins longs compris). Lève OSError."""
    if os.path.lexists(_long(chemin)):
        shutil.rmtree(_long(chemin))


def installer_depuis_zip(chemin_zip: Path, installable: OutilInstallable,
                         config: Configuration,
                         sur_avancement: Callable[[int, int], None] | None = None,
                         doit_arreter: Callable[[], bool] | None = None) -> list[str]:
    """Extrait le zip dans le dossier de l'outil, en remplaçant l'ancien (IN2).

    Déroulé : extraction complète dans « _installation_<dossier> », contrôle
    des exécutables, puis l'ancien dossier est renommé « _a_supprimer_… », le
    nouveau prend sa place, et l'ancien est effacé.

    Args:
        sur_avancement : appelée avec (octets écrits, octets au total).
        doit_arreter   : interrogée entre deux blocs ; vrai = abandon, l'ancien
                         dossier reste en place.

    Returns:
        Remarques non bloquantes (ancien dossier qu'on n'a pas pu effacer).

    Raises:
        ErreurInstallation : tout échec avant le remplacement ; rien n'a
            alors changé dans le dossier de l'outil.
    """
    plan = analyser_zip(chemin_zip, installable, config)
    dossier_outils = Path(config.dossier_outils)
    provisoire = dossier_outils / (PREFIXE_PROVISOIRE + installable.dossier)
    a_supprimer = dossier_outils / (PREFIXE_A_SUPPRIMER + installable.dossier)
    remarques: list[str] = []
    try:
        dossier_outils.mkdir(parents=True, exist_ok=True)
        # Restes d'une installation interrompue : sans valeur, on repart propre.
        _supprimer(provisoire)
        _supprimer(a_supprimer)
        ecrits = 0
        with zipfile.ZipFile(chemin_zip) as archive:
            for info, relatif in _entrees_a_extraire(archive, plan.prefixe):
                cible = Path(_long(provisoire)) / Path(*PurePosixPath(relatif).parts)
                cible.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, open(cible, "wb") as destination:
                    while True:
                        if doit_arreter is not None and doit_arreter():
                            raise ErreurInstallation(tr("Installation arrêtée."))
                        bloc = source.read(TAILLE_BLOC)
                        if not bloc:
                            break
                        destination.write(bloc)
                        ecrits += len(bloc)
                        if sur_avancement is not None:
                            sur_avancement(ecrits, plan.octets)
            # IN7 : dossiers vides du zip (ex. dossier de travail de PrePoMax).
            for relatif in _dossiers_a_creer(archive, plan.prefixe):
                (Path(_long(provisoire)) / Path(*PurePosixPath(relatif).parts)).mkdir(
                    parents=True, exist_ok=True)
        manquants = [e for e in installable.executables
                     if not (Path(_long(provisoire)) / e).is_file()]
        if manquants:
            raise ErreurInstallation(
                tr("Extraction incomplète, il manque : {liste}.").format(liste=", ".join(manquants)))
        # IN2 : réglages de l'utilisateur recopiés AVANT le remplacement.
        for relatif in installable.conserves_presents():
            parties = PurePosixPath(relatif).parts
            cible = Path(_long(provisoire)) / Path(*parties)
            cible.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(_long(installable.chemin / Path(*parties)), cible)
    except ErreurInstallation:
        _nettoyer(provisoire)
        raise
    except (OSError, zipfile.BadZipFile, RuntimeError) as erreur:
        _nettoyer(provisoire)
        raise ErreurInstallation(
            tr("Extraction impossible ({erreur}). L'ancien dossier n'a pas été "
               "modifié.").format(erreur=erreur)) from erreur

    # Remplacement (IN2) : deux renommages, rapides et réversibles.
    if installable.chemin.exists():
        try:
            os.replace(_long(installable.chemin), _long(a_supprimer))
        except OSError as erreur:
            _nettoyer(provisoire)
            raise ErreurInstallation(
                tr("Impossible de remplacer {dossier} ({erreur}). Le programme est "
                   "peut-être ouvert : fermez-le et recommencez. L'ancien dossier "
                   "n'a pas été modifié.").format(dossier=installable.chemin, erreur=erreur)) from erreur
    try:
        os.replace(_long(provisoire), _long(installable.chemin))
    except OSError as erreur:
        # On remet l'ancien en place avant de signaler l'échec.
        if os.path.lexists(_long(a_supprimer)):
            try:
                os.replace(_long(a_supprimer), _long(installable.chemin))
            except OSError:
                pass
        _nettoyer(provisoire)
        raise ErreurInstallation(
            tr("Impossible de mettre le nouveau dossier en place ({erreur}).").format(erreur=erreur)) from erreur
    try:
        _supprimer(a_supprimer)
    except OSError as erreur:
        remarques.append(
            tr("L'ancien dossier n'a pas pu être effacé entièrement ({erreur}) : "
               "supprimez {chemin} à la main.").format(erreur=erreur, chemin=a_supprimer))
    return remarques


def _nettoyer(provisoire: Path) -> None:
    """Efface le dossier provisoire après un échec, sans masquer l'échec."""
    try:
        _supprimer(provisoire)
    except OSError:
        pass
