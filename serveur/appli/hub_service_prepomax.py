# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — serveur/appli/hub_service_prepomax.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-16 : messages traduisibles, tr() de coeur/hub_langue) ;
          1.0 (2026-12-14) — version serveur 7.4, assistant d'installation
================================================================================

ROLE DU MODULE
--------------
Installe PrePoMax sur le serveur à partir du zip Windows officiel envoyé par
le navigateur (assistant de la page Réglages, demande de Louis : « un bouton
qui permet d'upload le .zip de PrePoMax puis qui le met au bon endroit
dézippé »). Sans interface : hub_web reçoit le fichier et appelle installer().

DISPOSITION DU DOSSIER DE PREPOMAX (dossier_prepomax du .ini, /prepomax_appli
dans le conteneur simulhub, monté en LECTURE SEULE en /opt/prepomax dans le
conteneur prepomax) :

    versions/PrePoMax_v2.4.0_20261214_180501/   une version par installation
    versions/...
    courant -> versions/PrePoMax_v2.4.0_...     lien RELATIF (même cible vue
                                                des deux conteneurs)

lancer_prepomax.sh (image prepomax) cherche PrePoMax.exe sous « courant ».
Sans lien « courant » (copie faite à la main avant la 7.4), il garde son
ancienne recherche : rien ne casse.

PLACE DANS L'ARCHITECTURE
-------------------------
Feuille côté serveur : bibliothèque standard seulement, n'importe ni trame,
ni Qt, ni le cœur. N'écrit QUE dans le dossier de PrePoMax (jamais dans les
études : la règle « lecture seule sur les études » n'est pas touchée).

INVARIANTS
----------
  PX1. Le zip est ENTIÈREMENT contrôlé avant la première écriture : zip
       lisible, aucun chemin absolu, aucun « .. », aucun lien symbolique, un
       et un seul PrePoMax.exe, à trois niveaux au plus, taille décompressée
       annoncée sous le plafond. Un zip refusé ne laisse aucune trace.
  PX2. L'extraction se fait dans versions/.partiel_<nom>, renommé en
       versions/<nom> seulement une fois complet. Toute erreur supprime le
       dossier partiel ; la version en service n'a pas changé.
  PX3. Le plafond est vérifié sur les octets RÉELLEMENT écrits, pas seulement
       sur les tailles annoncées par le zip (qui peuvent mentir).
  PX4. La bascule remplace le lien « courant » d'un seul coup (os.replace
       d'un lien préparé à côté) : à aucun moment il n'existe pas ou ne
       désigne une version incomplète.
  PX5. Les anciennes versions sont supprimées au-delà de `garder` (les plus
       récentes d'abord), JAMAIS celle que désigne « courant ». Un PrePoMax
       déjà ouvert continue sur ses fichiers tant qu'ils ne sont pas
       supprimés : avec garder >= 2, la version précédente reste en place.
  PX6. Une seule installation à la fois (verrou) : une seconde demande
       pendant la première est refusée avec un message, pas mise en file.
  PX7. Le zip envoyé est reçu (Reception) dans un fichier caché du dossier
       de PrePoMax (même disque que l'extraction, pas /tmp du conteneur),
       plafonné à la réception, et supprimé à la sortie quoi qu'il arrive.
================================================================================
"""

from __future__ import annotations

import os
import re
import shutil
import stat
import threading
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path, PurePosixPath

from coeur.hub_langue import tr

__version__ = "1.1"

NOM_EXE = "prepomax.exe"                 # comparé en minuscules
DOSSIER_VERSIONS = "versions"
LIEN_COURANT = "courant"
PREFIXE_PARTIEL = ".partiel_"
PROFONDEUR_MAX_EXE = 3                   # comme la recherche de lancer_prepomax.sh
PLAFOND_DEFAUT = 4 * 1024 ** 3           # 4 Go décompressés (PrePoMax en fait ~1)
GARDER_DEFAUT = 2

_verrou = threading.Lock()               # PX6


class ErreurPrepomax(Exception):
    """Erreur présentable telle quelle à l'utilisateur."""


@dataclass(frozen=True)
class Examen:
    """Résultat du contrôle d'un zip (PX1)."""
    fichiers: int
    taille: int                          # octets décompressés annoncés
    prefixe: str                         # dossier commun à retirer ("" si aucun)
    exe: str                             # chemin de PrePoMax.exe dans la version


@dataclass
class EtatPrepomax:
    """Ce qui est installé, pour la page Réglages."""
    courante: str | None = None          # nom de la version désignée par « courant »
    exe: str | None = None               # chemin relatif au dossier de PrePoMax
    versions: list[str] = field(default_factory=list)   # plus récente d'abord
    copie_manuelle: bool = False         # PrePoMax.exe présent hors versions/, sans lien


# =============================================================================
# Contrôle du zip (PX1)
# =============================================================================

def _parties(nom: str) -> tuple[str, ...]:
    """Découpe un nom d'entrée de zip ; lève si le chemin sort de la cible."""
    brut = nom.replace("\\", "/")
    if brut.startswith("/") or re.match(r"^[A-Za-z]:", brut):
        raise ErreurPrepomax(tr("Chemin absolu dans le zip : « {nom} ».").format(nom=nom))
    parties = tuple(p for p in PurePosixPath(brut).parts if p not in ("", "."))
    if ".." in parties:
        raise ErreurPrepomax(tr("Chemin qui remonte (« .. ») dans le zip : « {nom} ».")
                             .format(nom=nom))
    return parties


def _est_lien(info: zipfile.ZipInfo) -> bool:
    return stat.S_ISLNK(info.external_attr >> 16)


def examiner(chemin_zip: str | Path, plafond: int = PLAFOND_DEFAUT) -> Examen:
    """Contrôle complet du zip, sans rien écrire (PX1).

    Raises:
        ErreurPrepomax : zip illisible, dangereux, trop gros, ou qui n'est pas
            un PrePoMax (zéro ou plusieurs PrePoMax.exe).
    """
    if not zipfile.is_zipfile(chemin_zip):
        raise ErreurPrepomax(tr("Ce fichier n'est pas un zip lisible."))
    try:
        with zipfile.ZipFile(chemin_zip) as archive:
            infos = archive.infolist()
    except (zipfile.BadZipFile, OSError) as erreur:
        raise ErreurPrepomax(tr("Zip illisible : {erreur}").format(erreur=erreur)) from None
    if not infos:
        raise ErreurPrepomax("Le zip est vide.")

    taille, fichiers, exes, premiers = 0, 0, [], set()
    for info in infos:
        parties = _parties(info.filename)
        if not parties:
            continue
        if _est_lien(info):
            raise ErreurPrepomax(tr("Lien symbolique dans le zip, refusé : « {nom} ».")
                                 .format(nom=info.filename))
        premiers.add(parties[0])
        if info.is_dir():
            continue
        fichiers += 1
        taille += info.file_size
        if parties[-1].lower() == NOM_EXE:
            exes.append(parties)

    if taille > plafond:
        raise ErreurPrepomax(
            tr("Le zip annonce {taille:.1f} Go une fois décompressé, au-delà du plafond "
               "de {plafond:.1f} Go.").format(taille=taille / 1024 ** 3,
                                              plafond=plafond / 1024 ** 3))
    if not exes:
        raise ErreurPrepomax(tr("Aucun PrePoMax.exe dans ce zip : est-ce bien le zip Windows "
                                "de PrePoMax ?"))
    if len(exes) > 1:
        raise ErreurPrepomax(tr("Plusieurs PrePoMax.exe dans ce zip : {liste}. Lequel "
                                "installer ?").format(liste=", ".join("/".join(e) for e in exes)))

    # Un zip de PrePoMax contient d'habitude un seul dossier racine
    # (« PrePoMax v2.x.y/ ») : il est retiré, la version porte déjà un nom.
    prefixe = ""
    if len(premiers) == 1 and len(exes[0]) > 1:
        unique = next(iter(premiers))
        if all(len(_parties(i.filename)) > 1 or i.is_dir() for i in infos
               if _parties(i.filename)):
            prefixe = unique
    exe = exes[0][1:] if prefixe else exes[0]
    if len(exe) > PROFONDEUR_MAX_EXE:
        raise ErreurPrepomax(tr("PrePoMax.exe est trop profond dans le zip ({liste}) : "
                                "{maximum} niveaux au plus.")
                             .format(liste="/".join(exes[0]), maximum=PROFONDEUR_MAX_EXE))
    return Examen(fichiers=fichiers, taille=taille, prefixe=prefixe, exe="/".join(exe))


# =============================================================================
# Réception du zip envoyé par le navigateur (PX7)
# =============================================================================

class Reception:
    """Fichier temporaire qui reçoit le zip, morceau par morceau (PX7).

    Usage (hub_web) :
        with Reception(dossier, plafond) as reception:
            for morceau in flux:
                reception.ecrire(morceau)          # lève au-delà du plafond
            installer(reception.chemin, dossier, nom_zip)
    """

    def __init__(self, dossier: str | Path, plafond: int) -> None:
        self.dossier = Path(dossier)
        self.plafond = plafond
        self.recus = 0
        self.chemin = self.dossier / f".televersement_{os.getpid()}_{threading.get_ident()}.zip"
        self._flux = None

    def __enter__(self) -> "Reception":
        if not self.dossier.is_dir():
            raise ErreurPrepomax(tr("Dossier de PrePoMax introuvable : {dossier} "
                                    "(dossier_prepomax du .ini, volume de la stack).")
                                 .format(dossier=self.dossier))
        try:
            self._flux = open(self.chemin, "wb")
        except OSError as erreur:
            raise ErreurPrepomax(tr("Écriture impossible dans {dossier} : {erreur}")
                                 .format(dossier=self.dossier, erreur=erreur)) from None
        return self

    def ecrire(self, morceau: bytes) -> None:
        """Ajoute un morceau ; lève ErreurPrepomax au-delà du plafond."""
        self.recus += len(morceau)
        if self.recus > self.plafond:
            raise ErreurPrepomax(tr("Le zip dépasse la taille maximale d'envoi ({taille} Mo, "
                                    "[serveur] taille_max_prepomax).")
                                 .format(taille=self.plafond // 1024 ** 2))
        self._flux.write(morceau)

    def fermer(self) -> None:
        """Termine l'écriture (à appeler avant installer())."""
        if self._flux is not None and not self._flux.closed:
            self._flux.close()

    def __exit__(self, *exc) -> None:
        self.fermer()
        try:
            self.chemin.unlink()
        except FileNotFoundError:
            pass


# =============================================================================
# Installation (PX2–PX6)
# =============================================================================

def nom_de_version(nom_zip: str, maintenant: datetime | None = None) -> str:
    """Nom de dossier lisible : nom du zip nettoyé + date (« PrePoMax_v2.4_20261214_1805 »)."""
    base = Path(nom_zip.replace("\\", "/")).name
    if base.lower().endswith(".zip"):
        base = base[:-4]
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._-") or "PrePoMax"
    return f"{base[:60]}_{(maintenant or datetime.now()):%Y%m%d_%H%M%S}"


def _extraire(chemin_zip: Path, examen: Examen, cible: Path, plafond: int) -> None:
    """Écrit les fichiers du zip sous `cible` (PX3 : plafond sur les octets réels)."""
    ecrits = 0
    with zipfile.ZipFile(chemin_zip) as archive:
        for info in archive.infolist():
            parties = _parties(info.filename)
            if examen.prefixe:
                parties = parties[1:]
            if not parties:
                continue
            destination = cible.joinpath(*parties)
            if info.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, open(destination, "wb") as sortie:
                while morceau := source.read(1024 * 1024):
                    ecrits += len(morceau)
                    if ecrits > plafond:
                        raise ErreurPrepomax(tr("Le contenu réel du zip dépasse le plafond : "
                                                "installation abandonnée."))
                    sortie.write(morceau)
            os.chmod(destination, 0o644)
    for dossier, sous, _ in os.walk(cible):
        os.chmod(dossier, 0o755)


def _basculer(dossier: Path, nom: str) -> None:
    """Fait désigner « courant » vers versions/<nom> d'un seul coup (PX4)."""
    provisoire = dossier / f".{LIEN_COURANT}_{os.getpid()}"
    if provisoire.is_symlink() or provisoire.exists():
        provisoire.unlink()
    os.symlink(f"{DOSSIER_VERSIONS}/{nom}", provisoire)       # relatif
    os.replace(provisoire, dossier / LIEN_COURANT)


def _nettoyer(dossier: Path, garder: int) -> list[str]:
    """Supprime les dossiers partiels et les versions en trop (PX5)."""
    versions = dossier / DOSSIER_VERSIONS
    for partiel in versions.glob(PREFIXE_PARTIEL + "*"):
        shutil.rmtree(partiel, ignore_errors=True)
    courante = etat(dossier).courante
    supprimees = []
    for nom in lister_versions(dossier)[max(garder, 1):]:
        if nom != courante:
            shutil.rmtree(versions / nom, ignore_errors=True)
            supprimees.append(nom)
    return supprimees


def installer(chemin_zip: str | Path, dossier: str | Path, nom_zip: str = "",
              plafond: int = PLAFOND_DEFAUT, garder: int = GARDER_DEFAUT) -> str:
    """Contrôle, extrait et met en service le PrePoMax du zip.

    Args:
        chemin_zip : zip reçu (déjà sur le disque).
        dossier    : dossier de PrePoMax (dossier_prepomax du .ini).
        nom_zip    : nom d'origine du fichier, pour nommer la version.
        plafond    : octets décompressés au plus (PX1, PX3).
        garder     : nombre de versions conservées (PX5).

    Returns:
        Le nom de la version installée (dossier sous versions/).

    Raises:
        ErreurPrepomax : zip refusé, installation déjà en cours, disque plein…
            La version en service est alors inchangée.
    """
    dossier = Path(dossier)
    if not _verrou.acquire(blocking=False):                       # PX6
        raise ErreurPrepomax(tr("Une installation de PrePoMax est déjà en cours."))
    try:
        examen = examiner(chemin_zip, plafond)                     # PX1
        if not dossier.is_dir():
            raise ErreurPrepomax(tr("Dossier de PrePoMax introuvable : {dossier} "
                                    "(dossier_prepomax du .ini, volume de la stack).")
                                 .format(dossier=dossier))
        versions = dossier / DOSSIER_VERSIONS
        versions.mkdir(exist_ok=True)
        nom = nom_de_version(nom_zip or Path(chemin_zip).name)
        partiel = versions / f"{PREFIXE_PARTIEL}{nom}"
        try:
            _extraire(Path(chemin_zip), examen, partiel, plafond)  # PX2, PX3
            if not (partiel / examen.exe).is_file():
                raise ErreurPrepomax(tr("PrePoMax.exe absent après extraction."))
            os.rename(partiel, versions / nom)
        except ErreurPrepomax:
            shutil.rmtree(partiel, ignore_errors=True)
            raise
        except OSError as erreur:
            shutil.rmtree(partiel, ignore_errors=True)
            raise ErreurPrepomax(tr("Écriture impossible dans {dossier} : {erreur}")
                                 .format(dossier=dossier, erreur=erreur)) from None
        _basculer(dossier, nom)                                    # PX4
        _nettoyer(dossier, garder)                                 # PX5
        return nom
    finally:
        _verrou.release()


def utiliser(dossier: str | Path, nom: str) -> None:
    """Remet en service une version déjà installée (retour en arrière)."""
    dossier = Path(dossier)
    if nom not in lister_versions(dossier):
        raise ErreurPrepomax(tr("Version inconnue : {nom}").format(nom=nom))
    _basculer(dossier, nom)


# =============================================================================
# Lecture de l'état
# =============================================================================

def lister_versions(dossier: str | Path) -> list[str]:
    """Versions complètes installées, la plus récente d'abord (date du nom)."""
    versions = Path(dossier) / DOSSIER_VERSIONS
    if not versions.is_dir():
        return []
    noms = [p.name for p in versions.iterdir()
            if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")]
    # Le nom se termine par _AAAAMMJJ_HHMMSS : tri sur ce suffixe.
    return sorted(noms, key=lambda n: (n[-15:], n), reverse=True)


def _trouver_exe(racine: Path) -> Path | None:
    """PrePoMax.exe sous `racine`, à PROFONDEUR_MAX_EXE niveaux au plus, le moins profond d'abord."""
    niveau = [racine]
    for _ in range(PROFONDEUR_MAX_EXE):
        suivant = []
        for dossier in niveau:
            try:
                enfants = sorted(dossier.iterdir())
            except OSError:
                continue
            for enfant in enfants:
                if enfant.is_file() and enfant.name.lower() == NOM_EXE:
                    return enfant
                if enfant.is_dir() and not enfant.is_symlink():
                    suivant.append(enfant)
        niveau = suivant
    return None


def etat(dossier: str | Path) -> EtatPrepomax:
    """Ce qui est installé dans le dossier de PrePoMax (aucune écriture)."""
    dossier = Path(dossier)
    resultat = EtatPrepomax(versions=lister_versions(dossier))
    lien = dossier / LIEN_COURANT
    if lien.is_symlink():
        cible = os.readlink(lien)
        resultat.courante = PurePosixPath(cible).name
        exe = _trouver_exe(dossier / cible) if (dossier / cible).is_dir() else None
        if exe is not None:
            resultat.exe = exe.relative_to(dossier / cible).as_posix()
    elif dossier.is_dir():
        # Copie à la main d'avant la 7.4 : PrePoMax.exe ailleurs que sous versions/.
        for enfant in dossier.iterdir():
            if enfant.name in (DOSSIER_VERSIONS,) or enfant.name.startswith("."):
                continue
            exe = (enfant if enfant.is_file() and enfant.name.lower() == NOM_EXE
                   else _trouver_exe(enfant) if enfant.is_dir() else None)
            if exe is not None:
                resultat.copie_manuelle = True
                resultat.exe = exe.relative_to(dossier).as_posix()
                break
    return resultat
