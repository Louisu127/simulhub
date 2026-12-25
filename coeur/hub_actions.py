# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_actions.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 2.11 (2026-12-25 : projet refusé si la première racine est absente, A11) ; 2.10 (2026-12-25 : ranger_sortie, A10) ; 2.9 (2026-12-16 : messages traduisibles (tr), chantier de traduction) ; 2.8 (2026-12-14 : rangé dans coeur/, imports « from coeur import … ») ; avant : 2.7
================================================================================

ROLE DU MODULE
--------------
Le SEUL module de SimulHub autorisé à écrire sur le disque. Il fait quatre
choses :
  1. créer un dossier de projet sous une racine ;
  2. créer un dossier d'étude sous un projet, avec son squelette de
     sous-dossiers ;
  3. copier un fichier depuis n'importe où vers un projet ou une étude
     (« importer ») ;
  4. (VERSION 2.7) écrire les fichiers de l'assistant de courbes : images,
     CSV, modèles de tracé et exports autonomes (voir A9).

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_core.py      modèle et lecture du disque — n'écrit JAMAIS
          |
    hub_actions.py   CE MODULE : écrit, mais n'écrase jamais (sauf A9)
          |
    hub_gui.py       appelle ce module depuis les boutons de la barre d'outils
    hub_gui_courbes.py  idem pour l'assistant de courbes (VERSION 2.7)

Ce module est séparé de hub_outils.py (qui lance des processus) et surtout de
hub_core.py. La raison n'est pas la testabilité — les deux se testent aussi bien
— mais la vérifiabilité : « le cœur n'écrit rien » doit rester une affirmation
qu'on peut contrôler d'un coup d'œil sur les imports.

POURQUOI CE MODULE EXISTE
-------------------------
Le modèle de SimulHub est positionnel : un dossier de niveau 1 est un projet, un
dossier de niveau 2 est une étude (I3 de hub_core). Ce modèle ne fonctionne que
si la structure est respectée. Plutôt que d'espérer que l'utilisateur la
respecte, SimulHub crée lui-même les dossiers au bon endroit.

INVARIANTS METIER
-----------------
  A1  Ce module crée des dossiers et copie des fichiers. Il ne modifie jamais,
      ne déplace jamais et ne supprime jamais quoi que ce soit d'existant.
  A2  Aucun écrasement. Une copie dont la destination existe déjà est refusée
      par une ErreurAction ; c'est à l'appelant de décider quoi faire. C'est
      le seul endroit de SimulHub où l'utilisateur pourrait perdre du travail,
      donc la règle est stricte. UNE SEULE EXCEPTION, documentée en A9 : la
      réécriture d'un modèle de tracé reconnu par son contenu.
  A11 (VERSION 2.11) Un nouveau projet va dans la PREMIERE racine déclarée,
      ou nulle part. Si elle est absente (dossier jamais créé, disque
      débranché), la création est refusée avec le chemin attendu. Passer en
      silence à la racine suivante rangeait le projet dans `exemples`.
  A8  (VERSION 2.4) La RESTAURATION est l'inverse exact de l'archivage, et
      obéit à A2 : elle n'écrase jamais un fichier existant. S'il y a le
      moindre conflit, rien n'est extrait — l'archive peut être plus ancienne
      que ce qui est en place. Aucune entrée de l'archive ne peut sortir du
      dossier de destination, quel que soit son nom.
  A7  (VERSION 2.3) LA SUPPRESSION EST POSSIBLE, mais dans un seul cas et sous
      conditions strictes : `archiver_et_purger`, sur une liste de fichiers
      fournie explicitement par l'appelant, et UNIQUEMENT après que l'archive
      a été écrite ET RELUE avec succès. Chaque fichier doit être retrouvé dans
      l'archive, avec la bonne taille et un contrôle d'intégrité valide, avant
      d'être supprimé. Si la moindre vérification échoue, rien n'est supprimé.
      C'est la seule opération irréversible de tout SimulHub : elle n'est
      jamais déclenchée automatiquement, et l'appelant doit avoir montré à
      l'utilisateur ce qui va disparaître.
  A6  (VERSION 2.2) L'EXPORT est la seule écriture autorisée HORS des racines :
      l'archive est produite là où l'utilisateur la demande, sinon la
      fonction n'aurait aucun intérêt. En contrepartie, elle ne peut jamais
      écraser un fichier existant sans l'option explicite, et elle ne lit que
      le dossier de l'étude — jamais un dossier voisin.
      (VERSION 2.7) Les écritures de l'assistant de courbes (A9) sont, elles
      aussi, autorisées hors des racines : on trace aussi des fichiers qui ne
      sont dans aucune étude (mesures d'essai, par exemple).
  A9  (VERSION 2.7) ECRITURES DE L'ASSISTANT DE COURBES. Deux fonctions, et
      deux seulement :
        - `ecrire_fichier_neuf` écrit un fichier qui N'EXISTE PAS encore
          (image, CSV, modèle neuf, export autonome). A2 s'applique sans
          exception : une destination occupée est refusée.
        - `remplacer_modele_courbes` est la SEULE réécriture de fichier de
          tout SimulHub. Elle n'est acceptée que si le fichier EN PLACE et le
          NOUVEAU contenu sont tous deux des objets JSON portant la signature
          demandée (`format`). Le nom du fichier ne compte pas : un .csv de
          résultats renommé en .courbes.json reste protégé, parce que son
          contenu n'est pas un modèle.
      Les deux écrivent sous un nom provisoire puis renomment : une coupure
      ne laisse jamais un fichier à moitié écrit à la place du bon.
  A10 (VERSION 2.10) RANGER UNE SORTIE D'OUTIL. `ranger_sortie` déplace UN
      fichier, seule exception au « ne déplace jamais » de A1 : celui qu'un
      outil vient d'écrire à côté de son entrée (sortie = voisin, I15), vers
      le sous-dossier que le .ini lui donne. Il peut remplacer la sortie d'une
      conversion précédente : l'appelant a fait confirmer cet écrasement avant
      de lancer l'outil. Si le déplacement échoue, le fichier produit reste où
      l'outil l'a écrit, et le message dit où.
  A3  Toute écriture reste sous une racine déclarée dans le .ini. Un nom
      contenant un séparateur de chemin, un « .. » ou un caractère interdit est
      refusé avant toute opération disque : on ne sort jamais de l'arborescence
      prévue. (Exceptions : l'export, A6, et l'assistant de courbes, A9.)
  A4  Aucun chemin ni squelette de dossiers n'est écrit en dur ici. Le
      squelette d'une nouvelle étude vient de [nouvelle_etude] dans le .ini.
  A5  Une opération refusée ne laisse rien derrière elle. La validation est
      faite avant la première écriture, jamais au milieu.

CONVENTIONS
-----------
  - Code, commentaires et messages en français.
  - ErreurAction dérive de ErreurSimulHub : l'interface n'attrape qu'un type.
  - Les fonctions retournent le Path créé, pour que l'appelant puisse enchaîner
    (créer une étude puis y importer un fichier) sans reconstruire le chemin.
================================================================================
"""

from __future__ import annotations

import json
import os
import shutil
import zipfile
from pathlib import Path

from coeur.hub_core import Configuration, ErreurSimulHub

from coeur.hub_langue import tr

__version__ = "2.11"

# Caractères interdits par Windows dans un nom de fichier ou de dossier. La
# liste est appliquée sur tous les systèmes : le poste de travail réel est sous
# Windows, et un nom créé sous Linux qui deviendrait illisible sous Windows
# serait un piège pour plus tard.
CARACTERES_INTERDITS = set('<>:"/\\|?*')

# Noms réservés par Windows, quelle que soit l'extension. Créer un dossier
# « CON » échoue avec un message incompréhensible : autant le refuser avant.
NOMS_RESERVES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{n}" for n in range(1, 10)),
    *(f"LPT{n}" for n in range(1, 10)),
}


class ErreurAction(ErreurSimulHub):
    """Une écriture a été refusée ou a échoué. Rien n'a été modifié (A5)."""


# =============================================================================
# Validation
# =============================================================================

def valider_nom(nom: str) -> str:
    """Vérifie qu'un nom de projet ou d'étude est utilisable, et le retourne nettoyé.

    Refuse tout ce qui pourrait sortir de l'arborescence prévue (A3) ou produire
    un dossier illisible sous Windows.

    Args:
        nom : nom saisi par l'utilisateur.

    Returns:
        Le nom débarrassé de ses espaces de début et de fin.

    Raises:
        ErreurAction : nom vide, contenant un caractère interdit, un séparateur
            de chemin, réservé par Windows, ou terminé par un point ou un
            espace (Windows les supprime silencieusement, ce qui ferait diverger
            le nom demandé du nom réel).
    """
    propre = nom.strip()
    if not propre:
        raise ErreurAction(tr("Le nom ne peut pas être vide."))
    if propre in {".", ".."} or ".." in propre:
        raise ErreurAction(tr("Nom interdit : « {nom} ».").format(nom=nom))
    interdits = CARACTERES_INTERDITS & set(propre)
    if interdits:
        liste = " ".join(sorted(interdits))
        raise ErreurAction(tr("Caractères interdits dans « {nom} » : {liste}").format(nom=nom, liste=liste))
    if propre.upper().split(".")[0] in NOMS_RESERVES:
        raise ErreurAction(tr("« {nom} » est un nom réservé par Windows.").format(nom=nom))
    if propre.endswith((".", " ")):
        raise ErreurAction(tr("Un nom ne peut pas se terminer par un point ou un espace."))
    return propre


def _verifier_sous_racine(chemin: Path, config: Configuration) -> None:
    """Vérifie que `chemin` se trouve sous l'une des racines du .ini (A3).

    Sans cette vérification, une interface qui passerait un mauvais dossier
    parent ferait créer des dossiers n'importe où sur le disque.
    """
    chemin = chemin.resolve()
    for racine in config.racines:
        racine = racine.expanduser()
        if not racine.is_dir():
            continue
        try:
            chemin.relative_to(racine.resolve())
            return
        except ValueError:
            continue
    raise ErreurAction(
        tr("Chemin hors des racines déclarées dans la configuration : {chemin}").format(chemin=chemin)
    )


def _creer_dossier(chemin: Path) -> None:
    """Crée un dossier, en refusant s'il existe déjà (A2).

    `exist_ok=False` est délibéré : « créer un projet » qui tomberait sur un
    projet existant doit le dire, pas fusionner silencieusement.
    """
    try:
        chemin.mkdir(parents=False, exist_ok=False)
    except FileExistsError as erreur:
        raise ErreurAction(tr("Existe déjà : {chemin}").format(chemin=chemin)) from erreur
    except OSError as erreur:
        raise ErreurAction(tr("Création impossible : {chemin} ({erreur})").format(chemin=chemin, erreur=erreur)) from erreur


# =============================================================================
# Création de projets et d'études
# =============================================================================

def assurer_sous_dossier(dossier_etude: Path, nom: str,
                         config: Configuration) -> Path:
    """Crée si besoin un sous-dossier d'une étude, et retourne son chemin.

    Sert aux conversions qui rangent leurs résultats à part : les .vtk dans
    « resultats\\vtk\\ » plutôt qu'au milieu des centaines d'animations brutes.

    C'est une CREATION, jamais une modification (A1) : un dossier déjà présent
    est simplement retourné tel quel, et son contenu n'est pas touché.

    Args:
        dossier_etude : dossier de l'étude.
        nom           : chemin relatif, éventuellement à plusieurs niveaux
                        (« resultats/vtk »). Chaque segment est validé.
        config        : configuration, pour vérifier qu'on reste sous une racine.

    Returns:
        Le chemin absolu du sous-dossier.

    Raises:
        ErreurAction : nom invalide, sortie de la racine, ou création refusée.
    """
    dossier_etude = Path(dossier_etude).expanduser().resolve()
    segments = [s for s in Path(nom).parts if s not in ("", ".")]
    if not segments:
        raise ErreurAction(tr("Nom de sous-dossier vide."))
    for segment in segments:
        valider_nom(segment)  # interdit « .. », les caractères réservés, etc.

    cible = dossier_etude.joinpath(*segments)
    _verifier_sous_racine(cible, config)  # A3

    # Création niveau par niveau plutôt qu'en une fois : « resultats » peut
    # exister alors que « vtk » non, et une erreur désigne alors le niveau
    # exact qui pose problème.
    courant = dossier_etude
    for segment in segments:
        courant = courant / segment
        if courant.is_dir():
            continue
        if courant.exists():
            raise ErreurAction(
                tr("Un fichier porte déjà ce nom, impossible d'en faire un dossier : "
                   "{courant}").format(courant=courant)
            )
        _creer_dossier(courant)
    return courant


def ranger_sortie(source: Path, cible: Path, config: Configuration) -> Path:
    """Déplace la sortie qu'un outil vient d'écrire à côté de son entrée (A10).

    Args:
        source : fichier écrit par l'outil.
        cible  : place voulue, dans un dossier qui existe déjà
                 (assurer_sous_dossier).
        config : configuration, pour vérifier qu'on reste sous une racine.

    Returns:
        Le chemin final. Rien n'est fait si la source est déjà à sa place.

    Raises:
        ErreurAction : sortie introuvable, hors racine, ou déplacement refusé
        (fichier ouvert dans un tableur, par exemple).
    """
    source, cible = Path(source), Path(cible)
    if not source.is_file():
        raise ErreurAction(
            tr("L'outil s'est terminé sans erreur, mais son fichier est introuvable : "
               "{source}").format(source=source))
    if source.resolve() == cible.resolve():
        return cible
    for chemin in (source, cible):
        _verifier_sous_racine(chemin, config)  # A3
    try:
        os.replace(source, cible)              # même étude, donc même disque
    except OSError as erreur:
        raise ErreurAction(
            tr("La conversion a réussi, mais le fichier n'a pas pu être rangé dans "
               "{dossier}. Il est peut-être ouvert dans un autre programme. Il reste "
               "ici : {source}\n{erreur}").format(dossier=cible.parent, source=source, erreur=erreur)
        ) from erreur
    return cible


def _effacer(chemin: Path) -> None:
    """Retire un fichier provisoire, sans jamais faire échouer l'appelant.

    Utilisé dans les blocs de nettoyage : si l'effacement d'un .partiel
    échoue, ce n'est pas ce qu'il faut signaler à l'utilisateur — l'erreur
    d'origine est plus importante.
    """
    try:
        Path(chemin).unlink(missing_ok=True)
    except OSError:
        pass


def exporter_etude(dossier_etude: Path, destination: Path,
                   exclusions: set[Path] | None = None,
                   ecraser: bool = False,
                   sur_avancement=None) -> tuple[Path, int]:
    """Range toute une étude dans une archive .zip (A6).

    Sert à transmettre une étude, ou à l'archiver avant de libérer de la place.
    L'archive contient l'arborescence complète du dossier de l'étude, dossier
    d'état compris : elle est donc rouvrable telle quelle.

    Args:
        dossier_etude : dossier à archiver.
        destination   : chemin du .zip à créer.
        exclusions    : chemins à ne PAS inclure. Permet de laisser de côté les
                        animations brutes, qui pèsent lourd et se recalculent.
        ecraser       : autorise le remplacement d'une archive existante (A2).
        sur_avancement: appelée avec (fait, total) après chaque fichier, pour
                        que l'appelant puisse afficher une progression. Une
                        étude de plusieurs gigaoctets prend des minutes.

    Returns:
        (chemin de l'archive, nombre de fichiers inclus).

    Raises:
        ErreurAction : étude introuvable, archive existante sans `ecraser`, ou
            écriture impossible.

    L'archive est d'abord écrite sous un nom provisoire puis renommée : une
    interruption ne laisse donc pas un .zip incomplet qui aurait l'air valide.
    """
    dossier_etude = Path(dossier_etude).expanduser().resolve()
    destination = Path(destination).expanduser().resolve()
    exclusions = {Path(c).resolve() for c in (exclusions or set())}

    if not dossier_etude.is_dir():
        raise ErreurAction(tr("Étude introuvable : {dossier_etude}").format(dossier_etude=dossier_etude))
    if destination.exists() and not ecraser:
        raise ErreurAction(
            tr("L'archive existe déjà : {destination}\n"
               "Choisissez un autre nom ou confirmez le remplacement.").format(destination=destination)
        )
    if destination.is_relative_to(dossier_etude):
        # Sinon l'archive s'inclurait elle-même, en grossissant à mesure.
        raise ErreurAction(
            tr("L'archive ne peut pas être créée à l'intérieur de l'étude "
               "qu'elle contient.")
        )

    fichiers = [
        chemin for chemin in sorted(dossier_etude.rglob("*"))
        if chemin.is_file() and chemin.resolve() not in exclusions
    ]
    provisoire = destination.with_name(destination.name + ".partiel")
    total = len(fichiers)
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(provisoire, "w", zipfile.ZIP_DEFLATED) as archive:
            for numero, chemin in enumerate(fichiers, start=1):
                archive.write(chemin, chemin.relative_to(dossier_etude.parent))
                if sur_avancement is not None:
                    sur_avancement(numero, total)
        os.replace(provisoire, destination)
    except OSError as erreur:
        _effacer(provisoire)
        raise ErreurAction(tr("Export impossible ({erreur})").format(erreur=erreur)) from erreur
    except BaseException:
        # Notamment l'annulation, levée depuis `sur_avancement`. On attrape
        # tout : quelle que soit la raison de l'interruption, un .partiel
        # abandonné serait pris pour une archive valide à l'œil nu.
        _effacer(provisoire)
        raise
    return destination, total


def archiver_et_purger(fichiers: list[Path], destination: Path,
                       base: Path | None = None,
                       sur_avancement=None) -> tuple[Path, int, int]:
    """Compresse des fichiers dans une archive, puis les supprime (A7).

    Sert à libérer la place occupée par les résultats bruts déjà convertis :
    les animations Axxx pèsent autant que les .vtk qui en sont issus, et se
    régénèrent à partir du calcul.

    DEROULEMENT, dans cet ordre et sans raccourci possible :
      1. l'archive est écrite sous un nom provisoire ;
      2. elle est RELUE : contrôle d'intégrité de tout le contenu, puis
         vérification que chaque fichier attendu s'y trouve avec la bonne
         taille ;
      3. seulement alors, l'archive prend son nom définitif ;
      4. seulement alors, les originaux sont supprimés.
    À la moindre anomalie, on s'arrête avant l'étape 4 et RIEN n'est supprimé.

    Args:
        fichiers      : chemins à archiver puis supprimer. Rien d'autre ne sera
                        touché : la fonction ne parcourt aucun dossier.
        destination   : chemin de l'archive à créer. Refusé s'il existe déjà,
                        pour ne jamais recouvrir une archive précédente.
        base          : dossier auquel les noms internes sont relatifs. Passer
                        le dossier de l'étude permet à `restaurer_archive` de
                        remettre chaque fichier à sa place sans deviner. Par
                        défaut, le plus proche dossier commun aux fichiers.
        sur_avancement: appelée avec (fait, total) après chaque fichier. Elle
                        PEUT lever une exception pour annuler : l'archive
                        provisoire est alors effacée et aucun fichier
                        d'origine n'est supprimé. C'est sans danger parce que
                        la suppression n'a lieu qu'à la toute fin.

    Returns:
        (chemin de l'archive, nombre de fichiers supprimés, octets libérés).

    Raises:
        ErreurAction : liste vide, fichier manquant, archive déjà présente,
            écriture impossible, ou vérification échouée. Dans tous ces cas,
            aucun fichier d'origine n'a été supprimé.
    """
    chemins = [Path(c).expanduser().resolve() for c in fichiers]
    if not chemins:
        raise ErreurAction(tr("Aucun fichier à archiver."))
    destination = Path(destination).expanduser().resolve()
    if destination.exists():
        raise ErreurAction(tr("L'archive existe déjà : {destination}").format(destination=destination))

    manquants = [c for c in chemins if not c.is_file()]
    if manquants:
        raise ErreurAction(
            tr("Ces fichiers n'existent plus :\n")
            + "\n".join(f"  {c}" for c in manquants[:5])
        )
    if destination in set(chemins):
        raise ErreurAction(tr("L'archive ne peut pas faire partie des fichiers à archiver."))

    # Le nom dans l'archive est relatif à un ancêtre commun : une archive plate
    # perdrait la distinction entre deux fichiers homonymes de sous-dossiers
    # différents.
    if base is not None:
        base = Path(base).expanduser().resolve()
        hors = [c for c in chemins if not c.is_relative_to(base)]
        if hors:
            raise ErreurAction(
                tr("Ces fichiers ne sont pas dans {base} :\n").format(base=base)
                + "\n".join(f"  {c}" for c in hors[:5])
            )
    else:
        try:
            base = Path(os.path.commonpath([str(c.parent) for c in chemins]))
        except ValueError as erreur:  # disques différents sous Windows
            raise ErreurAction(
                tr("Les fichiers ne partagent pas de dossier commun ({erreur}).").format(erreur=erreur)
            ) from erreur

    attendus = {c: str(c.relative_to(base)).replace("\\", "/") for c in chemins}
    tailles = {c: c.stat().st_size for c in chemins}
    provisoire = destination.with_name(destination.name + ".partiel")

    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(provisoire, "w", zipfile.ZIP_DEFLATED) as archive:
            for numero, chemin in enumerate(chemins, start=1):
                archive.write(chemin, attendus[chemin])
                if sur_avancement is not None:
                    sur_avancement(numero, len(chemins))

        # --- vérification, avant toute suppression (A7) ----------------------
        with zipfile.ZipFile(provisoire) as archive:
            if archive.testzip() is not None:
                raise ErreurAction(
                    tr("L'archive est corrompue : aucun fichier n'a été supprimé.")
                )
            presents = {info.filename: info.file_size for info in archive.infolist()}
        for chemin, nom in attendus.items():
            if presents.get(nom) != tailles[chemin]:
                raise ErreurAction(
                    tr("« {nom} » manque dans l'archive ou n'a pas la bonne taille. "
                       "Aucun fichier n'a été supprimé.").format(nom=nom)
                )

        os.replace(provisoire, destination)
    except (OSError, zipfile.BadZipFile) as erreur:
        _effacer(provisoire)
        raise ErreurAction(tr("Archivage impossible ({erreur})").format(erreur=erreur)) from erreur
    except BaseException:
        # Vérification échouée, ou annulation levée depuis `sur_avancement`.
        # Dans tous les cas le provisoire disparaît et AUCUN fichier d'origine
        # n'a été supprimé : la suppression n'a lieu qu'après ce bloc.
        _effacer(provisoire)
        raise

    # --- suppression, seulement maintenant -----------------------------------
    liberes = 0
    supprimes = 0
    echecs: list[str] = []
    for chemin in chemins:
        try:
            chemin.unlink()
        except OSError as erreur:
            echecs.append(f"{chemin.name} ({erreur})")
            continue
        liberes += tailles[chemin]
        supprimes += 1
    if echecs:
        raise ErreurAction(
            tr("{supprimes} fichier(s) supprimés, mais ceux-ci ont résisté :\n").format(supprimes=supprimes)
            + "\n".join(f"  {e}" for e in echecs[:5])
            + tr("\n\nTout le contenu reste disponible dans {fichier}.").format(fichier=destination.name)
        )
    return destination, supprimes, liberes


def contenu_archive(archive: Path) -> list[tuple[str, int]]:
    """Liste (nom interne, taille) du contenu d'une archive, sans rien extraire.

    Permet à l'interface de montrer ce qu'une archive contient avant de
    proposer de la restaurer.
    """
    archive = Path(archive).expanduser().resolve()
    try:
        with zipfile.ZipFile(archive) as contenu:
            return [
                (info.filename, info.file_size)
                for info in contenu.infolist() if not info.is_dir()
            ]
    except (OSError, zipfile.BadZipFile) as erreur:
        raise ErreurAction(tr("Archive illisible : {archive} ({erreur})").format(archive=archive, erreur=erreur)) from erreur


def restaurer_archive(archive: Path, dossier_etude: Path,
                      supprimer_archive: bool = False,
                      sur_avancement=None) -> tuple[int, int]:
    """Remet en place le contenu d'une archive (A8).

    Inverse exact de `archiver_et_purger` : une étude mise de côté redevient
    utilisable. C'est ce qui rend l'archivage acceptable — sans restauration,
    ce serait une voie sans retour.

    DEROULEMENT :
      1. l'archive est relue et son intégrité vérifiée ;
      2. on refuse s'il existe DEJA un fichier à l'une des destinations (A2) :
         l'archive peut être plus ancienne que ce qui est en place, et
         l'écraser détruirait le travail le plus récent ;
      3. extraction, puis vérification des tailles ;
      4. suppression de l'archive, seulement si demandée et seulement après
         l'étape 3.

    Args:
        archive           : le .zip à restaurer.
        dossier_etude     : dossier où remettre les fichiers. Les noms internes
                            de l'archive sont relatifs à lui.
        supprimer_archive : retirer le .zip une fois la restauration vérifiée.
        sur_avancement    : appelée avec (fait, total). Elle ne doit PAS
                            servir à annuler : contrairement à l'archivage,
                            une interruption en cours d'extraction laisserait
                            des fichiers à moitié restaurés, qui entreraient
                            ensuite en conflit avec toute nouvelle tentative.

    Returns:
        (nombre de fichiers restaurés, octets écrits).

    Raises:
        ErreurAction : archive illisible, conflit avec un fichier existant,
            entrée sortant du dossier de destination, ou extraction impossible.
    """
    archive = Path(archive).expanduser().resolve()
    dossier_etude = Path(dossier_etude).expanduser().resolve()
    if not archive.is_file():
        raise ErreurAction(tr("Archive introuvable : {archive}").format(archive=archive))
    if not dossier_etude.is_dir():
        raise ErreurAction(tr("Dossier de destination introuvable : {dossier_etude}").format(dossier_etude=dossier_etude))

    try:
        with zipfile.ZipFile(archive) as contenu:
            if contenu.testzip() is not None:
                raise ErreurAction(tr("Archive corrompue : {archive}").format(archive=archive))
            entrees = [info for info in contenu.infolist() if not info.is_dir()]

            # A8 : une entrée nommée « ..\..\ailleurs » écrirait hors de
            # l'étude. Le nom est donc vérifié avant toute extraction.
            cibles: dict[str, Path] = {}
            for info in entrees:
                cible = (dossier_etude / info.filename).resolve()
                if not cible.is_relative_to(dossier_etude):
                    raise ErreurAction(
                        tr("L'archive contient un chemin qui sort de l'étude : "
                           "{fichier}").format(fichier=info.filename)
                    )
                cibles[info.filename] = cible

            # A2 : aucun écrasement. On vérifie TOUT avant d'extraire quoi que
            # ce soit, pour ne pas laisser une restauration à moitié faite.
            conflits = [nom for nom, cible in cibles.items() if cible.exists()]
            if conflits:
                raise ErreurAction(
                    tr("{n} fichier(s) existent déjà et ne seront pas "
                       "remplacés :\n").format(n=len(conflits))
                    + "\n".join(f"  {nom}" for nom in conflits[:8])
                    + tr("\n\nRien n'a été restauré. Déplacez-les d'abord.")
                )

            octets = 0
            for numero, info in enumerate(entrees, start=1):
                cible = cibles[info.filename]
                cible.parent.mkdir(parents=True, exist_ok=True)
                with contenu.open(info) as source, open(cible, "wb") as sortie:
                    shutil.copyfileobj(source, sortie)
                if cible.stat().st_size != info.file_size:
                    raise ErreurAction(
                        tr("« {fichier} » n'a pas été restauré correctement. "
                           "L'archive n'a pas été supprimée.").format(fichier=info.filename)
                    )
                octets += info.file_size
                if sur_avancement is not None:
                    sur_avancement(numero, len(entrees))
    except (OSError, zipfile.BadZipFile) as erreur:
        raise ErreurAction(tr("Restauration impossible ({erreur})").format(erreur=erreur)) from erreur

    if supprimer_archive:
        try:
            archive.unlink()
        except OSError as erreur:
            raise ErreurAction(
                tr("Fichiers restaurés, mais l'archive n'a pas pu être supprimée "
                   "({erreur}).").format(erreur=erreur)
            ) from erreur
    return len(entrees), octets


def creer_projet(nom: str, config: Configuration,
                 racine: Path | None = None) -> Path:
    """Crée un dossier de projet directement sous une racine (niveau 1).

    Args:
        nom     : nom du projet, tel que saisi.
        config  : configuration chargée, pour connaître les racines.
        racine  : racine visée. Par défaut, la première racine déclarée, sans
            repli sur la suivante si elle est absente (A11).

    Returns:
        Le chemin du dossier créé.

    Raises:
        ErreurAction : nom invalide, aucune racine utilisable, projet existant.
    """
    propre = valider_nom(nom)

    if racine is None:
        if not config.racines:
            raise ErreurAction(
                tr("Aucune racine utilisable dans la configuration : "
                   "vérifiez la section [racines] et que le disque est branché.")
            )
        racine = config.racines[0].expanduser()
        if not racine.is_dir():  # A11 : jamais de repli silencieux
            raise ErreurAction(
                tr("La première racine est introuvable :\n{racine}\n\n"
                   "Créez ce dossier, branchez son disque, ou changez la racine "
                   "dans Réglages → Racines.").format(racine=racine)
            )

    racine = racine.expanduser()
    if not racine.is_dir():
        raise ErreurAction(tr("Racine introuvable : {racine}").format(racine=racine))

    chemin = racine.resolve() / propre
    _verifier_sous_racine(chemin.parent, config)
    _creer_dossier(chemin)
    return chemin


def creer_etude(nom: str, dossier_projet: Path, config: Configuration) -> Path:
    """Crée un dossier d'étude sous un projet (niveau 2), avec son squelette.

    Le squelette de sous-dossiers vient de [nouvelle_etude] dans le .ini (A4).
    Un squelette vide est accepté : l'étude est alors un dossier nu.

    Args:
        nom            : nom de l'étude, tel que saisi.
        dossier_projet : dossier du projet parent, qui doit exister.
        config         : configuration chargée.

    Returns:
        Le chemin du dossier d'étude créé.

    Raises:
        ErreurAction : nom invalide, projet introuvable, étude existante, ou
            dossier situé hors des racines déclarées.
    """
    propre = valider_nom(nom)

    dossier_projet = Path(dossier_projet).expanduser()
    if not dossier_projet.is_dir():
        raise ErreurAction(tr("Projet introuvable : {dossier_projet}").format(dossier_projet=dossier_projet))
    dossier_projet = dossier_projet.resolve()
    _verifier_sous_racine(dossier_projet, config)

    chemin = dossier_projet / propre
    _creer_dossier(chemin)

    # Le squelette est créé après le dossier d'étude. Si l'un des sous-dossiers
    # échoue, l'étude existe déjà : on laisse en l'état plutôt que de supprimer
    # ce qu'on vient de créer (A1 interdit la suppression). Le message dit
    # exactement où on s'est arrêté.
    for nom_sous_dossier in config.sous_dossiers_etude:
        try:
            sous_dossier = valider_nom(nom_sous_dossier)
        except ErreurAction as erreur:
            raise ErreurAction(
                tr("[nouvelle_etude] sous_dossiers : {erreur} "
                   "(l'étude {chemin} a été créée, son squelette est incomplet).").format(erreur=erreur, chemin=chemin)
            ) from erreur
        _creer_dossier(chemin / sous_dossier)

    return chemin


# =============================================================================
# Import de fichiers
# =============================================================================

def importer_fichier(source: Path, dossier_cible: Path,
                     config: Configuration,
                     sous_dossier: str = "") -> Path:
    """Copie un fichier vers une étude ou un projet.

    La copie est un choix assumé, plutôt qu'un lien ou une référence : l'étude
    reste autonome et transmissible par simple copie du dossier, et le fichier
    source peut disparaître sans conséquence.

    Args:
        source        : fichier à importer, n'importe où sur le disque.
        dossier_cible : dossier d'étude ou de projet.
        config        : configuration chargée.
        sous_dossier  : sous-dossier de destination dans la cible
            (ex. « geometrie »). Vide = à la racine de la cible. Il doit déjà
            exister : on ne crée pas de dossier à l'occasion d'une copie, pour
            que l'utilisateur ne se retrouve pas avec un rangement qu'il n'a pas
            demandé.

    Returns:
        Le chemin du fichier copié.

    Raises:
        ErreurAction : source absente, cible absente, destination déjà occupée
            (A2), ou cible hors des racines déclarées.
    """
    source = Path(source).expanduser()
    if not source.is_file():
        raise ErreurAction(tr("Fichier à importer introuvable : {source}").format(source=source))
    source = source.resolve()

    dossier_cible = Path(dossier_cible).expanduser()
    if not dossier_cible.is_dir():
        raise ErreurAction(tr("Dossier de destination introuvable : {dossier_cible}").format(dossier_cible=dossier_cible))
    dossier_cible = dossier_cible.resolve()
    _verifier_sous_racine(dossier_cible, config)

    if sous_dossier:
        dossier_cible = dossier_cible / valider_nom(sous_dossier)
        if not dossier_cible.is_dir():
            raise ErreurAction(tr("Sous-dossier de destination inexistant : {dossier_cible}").format(dossier_cible=dossier_cible))

    destination = dossier_cible / source.name

    # A2 : le contrôle porte sur `exists` et non sur `is_file`, pour couvrir
    # aussi le cas où un DOSSIER porte déjà ce nom.
    if destination.exists():
        raise ErreurAction(
            tr("Un fichier du même nom existe déjà : {destination}. "
               "Renommez la source ou choisissez un autre dossier ; "
               "SimulHub n'écrase jamais un fichier.").format(destination=destination)
        )

    # Cas particulier discret : importer un fichier sur lui-même. La condition
    # ci-dessus l'attrape déjà, mais le message serait déroutant.
    if source.parent == dossier_cible:
        raise ErreurAction(tr("Ce fichier est déjà dans {dossier_cible}.").format(dossier_cible=dossier_cible))

    try:
        # copy2 conserve la date de modification. C'est important : l'ordre
        # d'affichage des études repose dessus, et une géométrie importée ne
        # doit pas faire remonter une vieille étude en tête de liste.
        shutil.copy2(source, destination)
    except OSError as erreur:
        raise ErreurAction(tr("Copie impossible vers {destination} ({erreur})").format(destination=destination, erreur=erreur)) from erreur

    return destination


# =============================================================================
# Ecritures de l'assistant de courbes (A9, VERSION 2.7)
# =============================================================================

def _ecrire_provisoire_puis_renommer(destination: Path, contenu: bytes) -> None:
    """Ecrit sous un nom provisoire, vérifie la taille, puis renomme (A9).

    Le provisoire est dans le MEME dossier que la destination : os.replace
    n'est atomique qu'au sein d'un même disque.
    """
    provisoire = destination.with_name(destination.name + ".partiel")
    try:
        with open(provisoire, "wb") as sortie:
            sortie.write(contenu)
            sortie.flush()
            os.fsync(sortie.fileno())
        if provisoire.stat().st_size != len(contenu):
            raise ErreurAction(tr("Écriture incomplète : {destination}").format(destination=destination))
        os.replace(provisoire, destination)
    except OSError as erreur:
        _effacer(provisoire)
        raise ErreurAction(tr("Écriture impossible : {destination} ({erreur})").format(destination=destination, erreur=erreur)) from erreur
    except BaseException:
        _effacer(provisoire)
        raise


def ecrire_fichier_neuf(destination: Path, contenu: bytes) -> Path:
    """Ecrit un fichier qui n'existe pas encore (A2, A9).

    Sert aux exports de l'assistant de courbes : image, CSV des courbes,
    modèle neuf, export autonome. L'emplacement est celui choisi par
    l'utilisateur, dans une étude ou ailleurs (A6).

    Args:
        destination : chemin du fichier à créer. Son dossier doit exister : on
            ne crée pas d'arborescence à l'occasion d'un export.
        contenu     : octets à écrire, déjà encodés par l'appelant.

    Returns:
        Le chemin écrit.

    Raises:
        ErreurAction : destination déjà occupée (fichier ou dossier), dossier
            parent absent, ou écriture impossible. Rien n'est laissé derrière.
    """
    destination = Path(destination).expanduser().resolve()
    if destination.exists():
        raise ErreurAction(
            tr("Un fichier du même nom existe déjà : {destination}\n"
               "SimulHub n'écrase jamais un fichier : choisissez un autre nom.").format(destination=destination)
        )
    if not destination.parent.is_dir():
        raise ErreurAction(tr("Dossier de destination introuvable : {parent}").format(parent=destination.parent))
    valider_nom(destination.name)
    _ecrire_provisoire_puis_renommer(destination, contenu)
    return destination


def _porte_la_signature(texte: str, signature: str) -> bool:
    """Vrai si `texte` est un objet JSON dont la clé « format » vaut `signature`."""
    try:
        objet = json.loads(texte)
    except (ValueError, TypeError):
        return False
    return isinstance(objet, dict) and objet.get("format") == signature


def remplacer_modele_courbes(destination: Path, contenu: bytes, signature: str) -> Path:
    """Réécrit un modèle de tracé existant — SEULE réécriture de SimulHub (A9).

    La décision repose sur le CONTENU, jamais sur le nom : le fichier en place
    doit déjà être un modèle (signature présente), et le nouveau contenu doit
    en être un aussi. Ce double contrôle garantit qu'aucun fichier de
    simulation ne peut être remplacé par ce chemin, même renommé, même par
    une erreur de l'appelant.

    Si le fichier n'existe pas encore, c'est une écriture neuve ordinaire.

    Args:
        destination : modèle à réécrire.
        contenu     : nouveau contenu, JSON encodé en UTF-8.
        signature   : valeur attendue de la clé « format »
                      (hub_courbes.FORMAT_MODELE). Passée par l'appelant pour
                      que ce module n'ait pas à importer hub_courbes (et numpy).

    Returns:
        Le chemin écrit.

    Raises:
        ErreurAction : fichier en place qui n'est pas un modèle, nouveau contenu
            qui n'en est pas un, signature vide, ou écriture impossible.
    """
    if not signature:
        raise ErreurAction(tr("Signature de format vide : réécriture refusée."))
    try:
        nouveau = contenu.decode("utf-8-sig")
    except UnicodeDecodeError as erreur:
        raise ErreurAction(tr("Le nouveau contenu n'est pas du texte UTF-8.")) from erreur
    if not _porte_la_signature(nouveau, signature):
        raise ErreurAction(
            tr("Le contenu à écrire n'est pas un modèle de courbes : réécriture refusée.")
        )

    destination = Path(destination).expanduser().resolve()
    if not destination.exists():
        return ecrire_fichier_neuf(destination, contenu)
    if not destination.is_file():
        raise ErreurAction(tr("Un dossier porte ce nom : {destination}").format(destination=destination))
    try:
        # Lecture plafonnée : un modèle fait quelques kilo-octets. Un fichier de
        # plusieurs centaines de Mo n'en est pas un, inutile de le charger.
        with open(destination, "rb") as flux:
            debut = flux.read(64 * 1024 * 1024 + 1)
    except OSError as erreur:
        raise ErreurAction(tr("Lecture impossible : {destination} ({erreur})").format(destination=destination, erreur=erreur)) from erreur
    try:
        en_place = debut.decode("utf-8-sig")
    except UnicodeDecodeError:
        en_place = ""
    if not _porte_la_signature(en_place, signature):
        raise ErreurAction(
            tr("{fichier} existe et n'est pas un modèle de courbes.\n"
               "SimulHub ne remplace que ses propres modèles : choisissez un autre nom.").format(fichier=destination.name)
        )
    _ecrire_provisoire_puis_renommer(destination, contenu)
    return destination
