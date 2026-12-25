# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_maj.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-25 : fichiers facultatifs, MJ7) ; 1.1 (2026-12-22 : manifeste requirements.txt, compatibilité ancienne version) ; 1.0 (2026-12-17)
================================================================================

ROLE DU MODULE
--------------
Mises à jour de SimulHub par lui-même (demande de Louis, 2026-12-17 : sa
copie n'avait pas les dernières PR, et rien ne disait quelle version
tournait). Trois temps :

1. INTERROGER GitHub (dépôt public, sans compte) : dernière release
   (canal « stable ») ou dernier commit de main (canal « developpement »).
2. TÉLÉCHARGER le zip de cette version et le PRÉPARER : extrait dans
   _maj/nouvelle/, vérifié.
3. APPLIQUER : sauvegarde des fichiers en place, copie des nouveaux,
   suppression de ceux que la nouvelle version n'a plus. Ce temps-là est fait
   par maj_simulhub.py, un processus lancé APRÈS la fermeture de SimulHub :
   remplacer le code d'un programme qui tourne donnerait un mélange de deux
   versions en mémoire.

Le retour arrière réapplique une sauvegarde par le même chemin.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_version        version installée (fichier VERSION)
        |
    hub_maj            CE MODULE : réseau, zip, plan, copie ; ni Qt ni processus
        |
    maj_simulhub.py    processus d'application (attend la fin de SimulHub,
        |              applique, pip si besoin, relance)
    hub_gui_reglages   onglet « Mises à jour »

Dossier de travail : <SimulHub>/_maj/ (préfixe « _ » : ignoré partout, et
protégé). Il contient nouvelle/, telechargement.zip, installee.json,
manifeste.txt, resultat.json, journal.txt et les sauvegardes ancienne_*/.

INVARIANTS
----------
  MJ1 Une mise à jour n'écrit QUE dans le dossier de SimulHub, et jamais dans
      un chemin protégé : [mise_a_jour] proteges du .ini (réglages
      personnels, préférences, interpréteurs, exemples/, _maj/...) et les
      dossiers des outils externes. Jamais une étude.
  MJ2 On ne SUPPRIME que des fichiers que SimulHub a lui-même installés : ceux
      du manifeste de la version en place (_maj/manifeste.txt) qui ne sont
      plus dans la nouvelle. Sans manifeste (première mise à jour), rien
      n'est supprimé.
  MJ3 Avant de copier quoi que ce soit, les fichiers qui vont être remplacés
      ou supprimés sont SAUVEGARDÉS dans _maj/ancienne_<version>/, avec leur
      manifeste. Une erreur pendant la copie remet la sauvegarde en place.
      Deux sauvegardes au plus sont gardées.
  MJ4 Une version préparée doit contenir les fichiers essentiels
      (FICHIERS_ESSENTIELS) ; sinon rien n'est appliqué. Le zip est vérifié
      contre le « zip slip » comme dans hub_installation (IN4).
  MJ5 Le réseau ne passe que par `lire_url` (urllib, délai borné, en-tête
      User-Agent générique). Aucune donnée personnelle n'est envoyée. Les
      tests remplacent cette fonction.
  MJ6 Ni Qt, ni processus : maj_simulhub.py lance pip et relance SimulHub.
  MJ7 (1.2) [mise_a_jour] facultatifs : un dossier de développement ABSENT du
      poste (l'installeur ne le pose pas) n'est pas ajouté ; PRÉSENT, il est
      tenu à jour comme le reste. Rien n'est supprimé pour autant. Un dossier
      sans aucun fichier compte comme absent.
================================================================================
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import shutil
import tempfile
import time
import urllib.request
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath
from typing import Callable

from coeur.hub_core import ErreurSimulHub
from coeur.hub_installation import _entree_sure, _long
from coeur.hub_langue import tr
from coeur.hub_version import est_plus_recente, lire_version

__version__ = "1.2"

DOSSIER_MAJ = "_maj"
FICHIER_INSTALLEE = "installee.json"
FICHIER_MANIFESTE = "manifeste.txt"
FICHIER_RESULTAT = "resultat.json"
FICHIER_JOURNAL = "journal.txt"
PREFIXE_SAUVEGARDE = "ancienne_"
SAUVEGARDES_GARDEES = 2
FICHIER_DEPENDANCES = "requirements.txt"
ANCIEN_FICHIER_DEPENDANCES = "requirements-bureau.txt"

# MJ4 : sans eux, ce n'est pas une version de SimulHub de bureau utilisable.
FICHIERS_ESSENTIELS = ("VERSION", "hub_config.ini", "coeur/hub_core.py",
                       "bureau/hub_gui.py", "maj_simulhub.py")

API_GITHUB = "https://api.github.com"
ZIP_GITHUB = "https://codeload.github.com"
DELAI_RESEAU = 15                  # secondes
TAILLE_BLOC = 256 * 1024


class ErreurMaj(ErreurSimulHub):
    """Réseau, zip, plan ou copie impossible."""


# =============================================================================
# Réseau (MJ5)
# =============================================================================

def lire_url(url: str):
    """Ouvre une URL en lecture, avec un délai borné. Rend un objet fichier.

    User-Agent générique : GitHub refuse les requêtes sans, et on n'y met
    rien qui désigne l'utilisateur.
    """
    requete = urllib.request.Request(url, headers={
        "User-Agent": "SimulHub-mise-a-jour",
        "Accept": "application/vnd.github+json",
    })
    return urllib.request.urlopen(requete, timeout=DELAI_RESEAU)  # noqa: S310 — https fixe


def _lire_json(url: str, lecteur: Callable = lire_url):
    try:
        with lecteur(url) as reponse:
            return json.loads(reponse.read().decode("utf-8"))
    except (OSError, ValueError) as erreur:
        raise ErreurMaj(tr("GitHub ne répond pas ({erreur}). Vérifiez la connexion.").format(erreur=erreur)) from erreur


# =============================================================================
# Version installée et version disponible
# =============================================================================

@dataclass
class Installee:
    """Ce qui est en place : canal, version (VERSION), commit si connu."""
    canal: str = "stable"
    version: str = ""
    commit: str = ""
    date: str = ""


def dossier_maj(racine: Path) -> Path:
    return Path(racine) / DOSSIER_MAJ


def lire_installee(racine: Path) -> Installee:
    """Version en place. Ne lève jamais : sans fichier, VERSION seule."""
    installee = Installee(version=lire_version(racine))
    try:
        donnees = json.loads((dossier_maj(racine) / FICHIER_INSTALLEE).read_text(encoding="utf-8"))
        installee.canal = str(donnees.get("canal", installee.canal))
        installee.commit = str(donnees.get("commit", ""))
        installee.date = str(donnees.get("date", ""))
    except (OSError, ValueError, AttributeError):
        pass
    return installee


def ecrire_installee(racine: Path, installee: Installee) -> None:
    dossier = dossier_maj(racine)
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / FICHIER_INSTALLEE).write_text(
        json.dumps(asdict(installee), ensure_ascii=False, indent=2), encoding="utf-8")


@dataclass
class Disponible:
    """Dernière version publiée sur le canal suivi."""
    canal: str
    version: str           # étiquette (stable) ou « main <date> » (développement)
    commit: str            # sha complet (développement), vide en stable
    date: str
    notes: str
    url_zip: str
    plus_recente: bool


def interroger(depot: str, canal: str, installee: Installee,
               lecteur: Callable = lire_url) -> Disponible:
    """Dernière version du canal, comparée à celle en place (MJ5).

    Raises:
        ErreurMaj : pas de dépôt configuré, GitHub injoignable, aucune release.
    """
    if not depot:
        raise ErreurMaj(tr("Aucun dépôt dans [mise_a_jour] depot : mises à jour indisponibles."))
    if canal == "developpement":
        donnees = _lire_json(f"{API_GITHUB}/repos/{depot}/commits/main", lecteur)
        sha = str(donnees.get("sha", ""))
        commit = donnees.get("commit") or {}
        date = str((commit.get("committer") or {}).get("date", ""))
        message = str(commit.get("message", "")).splitlines()[0:1]
        return Disponible(
            canal=canal, version=f"main {date[:10]} ({sha[:7]})", commit=sha,
            date=date, notes=message[0] if message else "",
            url_zip=f"{ZIP_GITHUB}/{depot}/zip/{sha}",
            # Un commit inconnu (première fois sur ce canal) est proposé : on
            # ne sait pas ce qui est en place.
            plus_recente=bool(sha) and sha != installee.commit,
        )
    donnees = _lire_json(f"{API_GITHUB}/repos/{depot}/releases/latest", lecteur)
    etiquette = str(donnees.get("tag_name", "")).strip()
    if not etiquette:
        raise ErreurMaj(tr("Aucune release publiée sur {depot}.").format(depot=depot))
    return Disponible(
        canal=canal, version=etiquette, commit="",
        date=str(donnees.get("published_at", "")),
        notes=str(donnees.get("body") or ""),
        url_zip=f"{ZIP_GITHUB}/{depot}/zip/refs/tags/{etiquette}",
        # Jamais de retour à une version plus ancienne par ce chemin : le
        # retour arrière passe par les sauvegardes.
        plus_recente=est_plus_recente(etiquette, installee.version),
    )


# =============================================================================
# Téléchargement et préparation (MJ4)
# =============================================================================

def telecharger(url: str, destination: Path,
                sur_avancement: Callable[[int, int], None] | None = None,
                doit_arreter: Callable[[], bool] | None = None,
                lecteur: Callable = lire_url) -> Path:
    """Télécharge `url` dans `destination` (écrite en entier ou pas du tout).

    Le total vaut 0 quand le serveur ne l'annonce pas (codeload ne le donne
    pas toujours) : l'interface affiche alors une barre indéterminée.
    """
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    provisoire = destination.with_suffix(destination.suffix + ".partiel")
    try:
        with lecteur(url) as reponse, open(provisoire, "wb") as sortie:
            total = int(getattr(reponse, "headers", {}).get("Content-Length") or 0)
            fait = 0
            while True:
                if doit_arreter is not None and doit_arreter():
                    raise ErreurMaj(tr("Téléchargement arrêté."))
                bloc = reponse.read(TAILLE_BLOC)
                if not bloc:
                    break
                sortie.write(bloc)
                fait += len(bloc)
                if sur_avancement is not None:
                    sur_avancement(fait, total)
        os.replace(provisoire, destination)
    except ErreurMaj:
        provisoire.unlink(missing_ok=True)
        raise
    except (OSError, ValueError) as erreur:
        provisoire.unlink(missing_ok=True)
        raise ErreurMaj(tr("Téléchargement impossible ({erreur}).").format(erreur=erreur)) from erreur
    return destination


def preparer(chemin_zip: Path, racine: Path) -> Path:
    """Extrait le zip d'une version dans _maj/nouvelle/ et le vérifie (MJ4).

    Les zips de GitHub ont un dossier de tête (« simulhub-<sha>/ ») : il est
    retiré s'il est unique.

    Returns:
        Le dossier préparé.
    """
    cible = dossier_maj(racine) / "nouvelle"
    try:
        if os.path.lexists(_long(cible)):
            shutil.rmtree(_long(cible))
        with zipfile.ZipFile(chemin_zip) as archive:
            noms = [n.replace("\\", "/") for n in archive.namelist()]
            tetes = {n.split("/", 1)[0] for n in noms if n.strip("/")}
            prefixe = ""
            if len(tetes) == 1 and all("/" in n or n.endswith("/") for n in noms):
                prefixe = next(iter(tetes)) + "/"
            for info, nom in zip(archive.infolist(), noms):
                relatif = nom[len(prefixe):] if nom.startswith(prefixe) else nom
                if info.is_dir() or not relatif.strip("/"):
                    continue
                if not _entree_sure(relatif):
                    raise ErreurMaj(tr("Archive refusée : l'entrée « {nom} » sortirait du dossier.").format(nom=nom))
                destination = Path(_long(cible)) / Path(*PurePosixPath(relatif).parts)
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, open(destination, "wb") as sortie:
                    shutil.copyfileobj(source, sortie, TAILLE_BLOC)
    except (OSError, zipfile.BadZipFile) as erreur:
        raise ErreurMaj(tr("Archive de mise à jour illisible ({erreur}).").format(erreur=erreur)) from erreur
    manquants = [f for f in FICHIERS_ESSENTIELS if not (cible / f).is_file()]
    if manquants:
        raise ErreurMaj(tr("Ce n'est pas une version de SimulHub complète : il manque {liste}.").format(liste=", ".join(manquants)))
    return cible


# =============================================================================
# Plan et application (MJ1 à MJ3)
# =============================================================================

def est_protege(relatif: str, motifs: list[str]) -> bool:
    """MJ1 : le chemin, ou l'un de ses dossiers parents, correspond à un motif.

    Comparaison sans la casse (Windows), chemins en « / ».
    """
    morceaux = PurePosixPath(relatif.replace("\\", "/").lower()).parts
    motifs_bas = [m.strip().replace("\\", "/").strip("/").lower() for m in motifs if m.strip()]
    for longueur in range(1, len(morceaux) + 1):
        partiel = "/".join(morceaux[:longueur])
        if any(fnmatch.fnmatchcase(partiel, motif) for motif in motifs_bas):
            return True
    return False


def motifs_proteges(config) -> list[str]:
    """Motifs du .ini, plus les dossiers des outils externes (MJ1) et les
    fichiers facultatifs absents du poste (MJ7)."""
    from coeur.hub_installation import outils_installables
    motifs = list(config.maj_proteges)
    try:
        racine = Path(config.chemin_ini).parent.resolve()
        for installable in outils_installables(config):
            try:
                motifs.append(installable.chemin.resolve().relative_to(racine).as_posix())
            except ValueError:
                pass                    # dossier des outils hors de SimulHub
    except ErreurSimulHub:
        pass
    # MJ7 : hors du bloc ci-dessus, pour ne pas dépendre des outils externes.
    poste = Path(config.chemin_ini).parent
    motifs += [f for f in config.maj_facultatifs if not _contient_un_fichier(poste / f)]
    return motifs


def _contient_un_fichier(chemin: Path) -> bool:
    """Vrai pour un fichier, ou un dossier qui en contient au moins un."""
    return chemin.is_file() or any(p.is_file() for p in chemin.rglob("*"))


def lister_fichiers(dossier: Path) -> list[str]:
    """Fichiers d'un dossier, chemins relatifs en « / », triés."""
    dossier = Path(dossier)
    return sorted(p.relative_to(dossier).as_posix()
                  for p in dossier.rglob("*") if p.is_file())


def lire_manifeste(dossier: Path) -> list[str] | None:
    """Liste des fichiers installés (MJ2), ou None s'il n'y en a pas."""
    try:
        texte = (Path(dossier) / FICHIER_MANIFESTE).read_text(encoding="utf-8")
    except OSError:
        return None
    return [ligne.strip() for ligne in texte.splitlines() if ligne.strip()]


@dataclass
class PlanMaj:
    a_copier: list[str] = field(default_factory=list)
    a_supprimer: list[str] = field(default_factory=list)
    ignores: list[str] = field(default_factory=list)      # protégés, laissés


def planifier(source: Path, racine: Path, motifs: list[str]) -> PlanMaj:
    """Ce que fera l'application, sans rien écrire (MJ1, MJ2)."""
    plan = PlanMaj()
    # Le manifeste et la description d'une SAUVEGARDE (retour arrière) ne
    # sont pas des fichiers de SimulHub : ils restent dans la sauvegarde.
    nouveaux = [f for f in lister_fichiers(source)
                if f not in (FICHIER_MANIFESTE, FICHIER_INSTALLEE)]
    for relatif in nouveaux:
        (plan.ignores if est_protege(relatif, motifs) else plan.a_copier).append(relatif)
    ancien = lire_manifeste(dossier_maj(racine))
    if ancien is not None:
        garde = {f.lower() for f in nouveaux}
        plan.a_supprimer = [f for f in ancien
                            if f.lower() not in garde
                            and not est_protege(f, motifs)
                            and (Path(racine) / f).is_file()]
    return plan


def fichier_dependances(racine: Path) -> Path:
    """Manifeste bureau : nom standard, avec repli pour une version antérieure."""
    chemin = Path(racine) / FICHIER_DEPENDANCES
    return chemin if chemin.is_file() else Path(racine) / ANCIEN_FICHIER_DEPENDANCES


def _empreinte(chemin: Path) -> str:
    try:
        return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()
    except OSError:
        return ""


def _copier(source: Path, destination: Path) -> None:
    Path(_long(destination)).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(_long(source), _long(destination))


def sauvegardes(racine: Path) -> list[Path]:
    """Sauvegardes disponibles, la plus récente d'abord."""
    dossier = dossier_maj(racine)
    if not dossier.is_dir():
        return []
    return sorted((p for p in dossier.iterdir()
                   if p.is_dir() and p.name.startswith(PREFIXE_SAUVEGARDE)),
                  key=lambda p: p.stat().st_mtime, reverse=True)


@dataclass
class ResultatMaj:
    """Compte rendu d'une application, écrit dans _maj/resultat.json."""
    ok: bool
    message: str
    version: str = ""
    copies: int = 0
    supprimes: int = 0
    dependances_changees: bool = False
    sauvegarde: str = ""


def appliquer(source: Path, racine: Path, motifs: list[str],
              nouvelle: Installee) -> ResultatMaj:
    """Remplace les fichiers de SimulHub par ceux de `source` (MJ1 à MJ3).

    `source` est une version préparée (preparer) ou une sauvegarde (retour
    arrière). `nouvelle` décrit ce qui sera en place après coup.

    Raises:
        ErreurMaj : échec ; la sauvegarde a alors été remise en place.
    """
    racine = Path(racine)
    source = Path(source)
    plan = planifier(source, racine, motifs)
    if not plan.a_copier:
        raise ErreurMaj(tr("Rien à installer : la version préparée est vide."))
    avant = lire_installee(racine)
    manifeste_actuel = fichier_dependances(racine)
    manifeste_source = fichier_dependances(source)
    source_avec_dependances = manifeste_source.is_file()
    dependances_avant = (manifeste_actuel.name, _empreinte(manifeste_actuel))

    # --- MJ3 : sauvegarde ---------------------------------------------------
    ancien = lire_manifeste(dossier_maj(racine)) or []
    a_sauver = sorted({f for f in ancien + plan.a_copier
                       if not est_protege(f, motifs) and (racine / f).is_file()})
    horodatage = time.strftime("%Y%m%d-%H%M%S")
    nom = f"{PREFIXE_SAUVEGARDE}{avant.version or 'inconnue'}_{horodatage}".replace("/", "_")
    sauvegarde = dossier_maj(racine) / nom
    numero = 2
    while sauvegarde.exists():           # deux applications dans la même seconde
        sauvegarde = dossier_maj(racine) / f"{nom}_{numero}"
        numero += 1
    try:
        for relatif in a_sauver:
            _copier(racine / relatif, sauvegarde / relatif)
        sauvegarde.mkdir(parents=True, exist_ok=True)
        (sauvegarde / FICHIER_MANIFESTE).write_text("\n".join(a_sauver) + "\n", encoding="utf-8")
        (sauvegarde / FICHIER_INSTALLEE).write_text(
            json.dumps(asdict(avant), ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as erreur:
        shutil.rmtree(_long(sauvegarde), ignore_errors=True)
        raise ErreurMaj(tr("Sauvegarde impossible ({erreur}) : rien n'a été modifié.").format(erreur=erreur)) from erreur

    # --- copie et suppressions ----------------------------------------------
    try:
        for relatif in plan.a_copier:
            _copier(source / relatif, racine / relatif)
        for relatif in plan.a_supprimer:
            os.remove(_long(racine / relatif))
    except OSError as erreur:
        _restaurer(sauvegarde, racine, a_sauver, plan.a_copier)
        raise ErreurMaj(
            tr("Mise à jour interrompue ({erreur}). L'ancienne version a été remise "
               "en place.").format(erreur=erreur)) from erreur

    # --- état ---------------------------------------------------------------
    dossier_maj(racine).mkdir(parents=True, exist_ok=True)
    (dossier_maj(racine) / FICHIER_MANIFESTE).write_text(
        "\n".join(plan.a_copier) + "\n", encoding="utf-8")
    nouvelle.version = lire_version(racine)
    ecrire_installee(racine, nouvelle)
    _elaguer_sauvegardes(racine, garder=sauvegarde)
    return ResultatMaj(
        ok=True,
        message=tr("SimulHub {version} est installé.").format(version=nouvelle.version),
        version=nouvelle.version, copies=len(plan.a_copier),
        supprimes=len(plan.a_supprimer),
        dependances_changees=(source_avec_dependances and
                              (manifeste_source.name, _empreinte(racine / manifeste_source.name))
                              != dependances_avant),
        sauvegarde=sauvegarde.name)


def _restaurer(sauvegarde: Path, racine: Path, sauves: list[str],
               copies: list[str]) -> None:
    """MJ3 : remet les fichiers sauvegardés, retire ceux qui n'existaient pas."""
    existaient = {f.lower() for f in sauves}
    for relatif in sauves:
        try:
            _copier(sauvegarde / relatif, racine / relatif)
        except OSError:
            pass
    for relatif in copies:
        if relatif.lower() not in existaient:
            try:
                os.remove(_long(racine / relatif))
            except OSError:
                pass


def _elaguer_sauvegardes(racine: Path, garder: Path) -> None:
    """MJ3 : au plus SAUVEGARDES_GARDEES sauvegardes, dont la dernière."""
    for ancienne in sauvegardes(racine)[SAUVEGARDES_GARDEES:]:
        if ancienne.resolve() != garder.resolve():
            shutil.rmtree(_long(ancienne), ignore_errors=True)


def installee_de_sauvegarde(sauvegarde: Path) -> Installee:
    """Ce que décrivait la sauvegarde (pour un retour arrière)."""
    try:
        donnees = json.loads((Path(sauvegarde) / FICHIER_INSTALLEE).read_text(encoding="utf-8"))
        return Installee(**{k: str(v) for k, v in donnees.items() if k in Installee.__dataclass_fields__})
    except (OSError, ValueError, TypeError):
        return Installee()


# =============================================================================
# Compte rendu entre le processus d'application et SimulHub
# =============================================================================

def ecrire_resultat(racine: Path, resultat: ResultatMaj) -> None:
    dossier = dossier_maj(racine)
    dossier.mkdir(parents=True, exist_ok=True)
    descripteur, provisoire = tempfile.mkstemp(dir=str(dossier), suffix=".tmp")
    with os.fdopen(descripteur, "w", encoding="utf-8") as fichier:
        json.dump(asdict(resultat), fichier, ensure_ascii=False, indent=2)
    os.replace(provisoire, dossier / FICHIER_RESULTAT)


def lire_et_effacer_resultat(racine: Path) -> ResultatMaj | None:
    """Compte rendu de la dernière application, lu une seule fois au démarrage."""
    chemin = dossier_maj(racine) / FICHIER_RESULTAT
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
        chemin.unlink()
        return ResultatMaj(**{k: v for k, v in donnees.items() if k in ResultatMaj.__dataclass_fields__})
    except (OSError, ValueError, TypeError):
        return None


def journaliser(racine: Path, ligne: str) -> None:
    """Une ligne horodatée dans _maj/journal.txt. Ne lève jamais."""
    try:
        dossier = dossier_maj(racine)
        dossier.mkdir(parents=True, exist_ok=True)
        with open(dossier / FICHIER_JOURNAL, "a", encoding="utf-8") as journal:
            journal.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {ligne}\n")
    except OSError:
        pass
