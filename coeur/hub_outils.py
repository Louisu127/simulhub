# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_outils.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 3.6 (2026-12-17 : lancer_programme, pour la mise à jour de SimulHub) ; 3.5 (2026-12-16 : messages traduisibles (tr), chantier de traduction) ; 3.4 (2026-12-14 : rangé dans coeur/, imports « from coeur import … ») ; avant : 3.3
================================================================================

ROLE DU MODULE
--------------
Seul endroit du projet qui lance des processus externes. Il transforme un
gabarit de commande décrit dans hub_config.ini en un processus réellement
démarré, en y substituant les chemins du fichier sélectionné.

    [outil:paraview]
    commande = D:\\PortableApps\\ParaView\\bin\\paraview.exe "{fichier}"

                         |  resoudre(gabarit, fichier)
                         v
    D:\\PortableApps\\ParaView\\bin\\paraview.exe "D:\\Simu\\essai\\essaiA001.vtk"

POURQUOI UN MODULE SEPARE
--------------------------
Pour que hub_core.py reste testable sans jamais démarrer d'application
(invariant I2 du cœur). Toute la partie « effets de bord » du projet est ici,
et elle tient en quelques fonctions.

VARIABLES DE SUBSTITUTION DISPONIBLES
-------------------------------------
    {fichier}   chemin complet du fichier sélectionné
    {dossier}   dossier contenant ce fichier
    {nom}       nom du fichier, extension comprise
    {base}      nom de base extrait par le motif de l'étape
    {etude}     chemin du dossier de l'étude
    {outils}    dossier des applications portables (SimulHub\\outils par défaut)
    {python}    interpréteur Python de SimulHub, en version console
    {pythonw}   (VERSION 3.3) le même, en version FENETREE (pythonw.exe) :
                pour une application Python à interface, sans console noire
                derrière sa fenêtre (l'assistant de courbes)
    {simulhub}  (VERSION 3.3) dossier de SimulHub, celui du hub_config.ini :
                pour lancer un module de SimulHub lui-même

VARIABLES SUPPLEMENTAIRES EN MODE GROUPE (VERSION 3.2, voir O7)
--------------------------------------------------------------
    {fichiers}        tous les fichiers de la série, entre guillemets, dans
                      l'ordre des pas de temps
    {nombre_fichiers} leur nombre
    {sortie}          chemin complet du fichier que SimulHub demande à l'outil
    {dossier_sortie}  son dossier — certaines enveloppes prennent le dossier et
                      le nom séparément, comme AnimToVTKHDF.bat
    {nom_sortie}      son nom seul, extension comprise

Attention : {dossier} désigne le dossier des ENTREES, {dossier_sortie} celui de
la SORTIE. Les confondre enverrait un .vtkhdf au milieu des animations brutes.

CHANGEMENT DE LA VERSION 3.1 : LE LANCEMENT SUIVI
-------------------------------------------------
Jusqu'ici tout partait « détaché et oublié » (O2). C'est le bon comportement
pour PrePoMax ou ParaView, qu'on ouvre et qu'on laisse vivre. Ce n'est pas
tenable pour un solveur : il tourne plusieurs minutes, il peut échouer, et sa
sortie est la seule chose qui dit pourquoi.

`lancer_et_suivre` attend donc le processus, transmet sa sortie ligne par ligne
et rend son code de retour. Elle est BLOQUANTE : c'est à l'appelant de la
mettre dans un fil d'exécution, ce que fait hub_gui avec un QThread. Ce module
reste sans Qt, et donc testable sans interface.

L'invariant O2 devient : les outils interactifs sont détachés, les outils qui
produisent un résultat sont suivis. Voir O6.

CHANGEMENTS DE LA VERSION 3.0
-----------------------------
1. VARIABLE {python}. Certains « outils » sont des scripts Python, à commencer
   par l'enveloppe du convertisseur inp2rad. Plutôt que d'en construire des
   .exe, on les lance avec l'interpréteur de SimulHub lui-même. La variable
   pointe toujours sur la version CONSOLE (python.exe), même quand SimulHub
   tourne sous pythonw.exe : sans console, la sortie du script serait perdue.
2. ENVIRONNEMENT D'EXECUTION. OpenRADIOSS ne démarre pas sans RAD_CFG_PATH et
   ne trouve pas ses DLL sans un PATH étendu. Un outil peut désormais déclarer
   `environnement = <nom>` dans le .ini ; hub_outils construit l'environnement
   réel au lancement (invariant O5).

CHANGEMENT DE LA VERSION 2.1
----------------------------
Les outils vivent maintenant dans SimulHub\\outils\\<nom>\\, pour que toute
l'installation soit déplaçable d'un bloc. La variable {outils} est remplacée par
le chemin ABSOLU de ce dossier, calculé par hub_core à partir de l'emplacement
du .ini. La substitution a donc besoin de la Configuration : `variables_pour` et
`ouvrir_fichier` prennent un paramètre `config` de plus.
Comme la substitution rend le chemin absolu AVANT le contrôle d'existence,
_verifier_executable n'a pas eu à changer. Un chemin absolu écrit en dur dans le
.ini (Excel, par exemple) continue de fonctionner.

INVARIANTS
----------
  O1  Aucune commande n'est lancée via le shell (shell=False). Les chemins
      contiennent des espaces et des caractères accentués : passer par le shell
      exposerait à des erreurs d'échappement, et à de l'injection si un nom de
      fichier contient des métacaractères.
  O2  Les processus sont lancés en mode « détaché » : SimulHub ne les attend pas
      et ne capture pas leur sortie. C'est vrai des applications interactives
      (PrePoMax, ParaView, Excel). Les convertisseurs et le solveur, à
      l'étape 3 de la feuille de route, demanderont l'inverse (attente, capture
      du listing, annulation) : ils auront leur propre fonction ici, pas une
      surcharge de celle-ci.
  O3  L'exécutable est vérifié AVANT le lancement quand c'est possible, pour
      produire un message clair (« PrePoMax est introuvable à ce chemin »)
      plutôt qu'une exception système opaque.
  O6  Un lancement suivi est BLOQUANT et ne connaît ni Qt ni fil d'exécution.
      Il communique par fonctions de rappel, et son interruption passe par un
      objet Execution que l'appelant garde. Ce module ne crée jamais de thread :
      c'est le rôle de l'appelant, sans quoi la logique de lancement
      deviendrait dépendante de l'interface.
  O5  L'environnement d'un processus est DERIVE de celui de SimulHub, jamais
      remplacé. Les variables déclarées sont ajoutées ou remplacées une à une,
      et le PATH est seulement ETENDU, en tête. Un environnement vide n'est
      jamais transmis : on laisse alors le processus hériter, ce qui est le
      comportement par défaut du système.
  O7  (VERSION 3.2) Ce module ne DECIDE jamais du découpage des entrées ni du
      nom d'un fichier de sortie. Il reçoit une Unite déjà constituée par le
      cœur (I15, I16) et, le cas échéant, la destination déjà calculée par
      l'appelant. Il ne fait que substituer. Placer ici la constitution des
      groupes rendrait le tri des pas de temps impossible à tester sans
      lancer de processus.
  O4  Ce module ne lève que des ErreurOutil (dérivée de ErreurSimulHub), jamais
      d'exception système brute : l'interface n'a qu'un type à attraper.
================================================================================
"""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable

# OUTIL_SYSTEME est défini dans hub_core parce que la validation de la
# configuration doit le connaître : au lieu d'une commande, il demande au
# système d'ouvrir le fichier avec l'application qui lui est associée. Pratique
# pour les .csv et les listings, sans avoir à déclarer Excel ni un éditeur.
from coeur.hub_core import (
    OUTIL_SYSTEME,
    Configuration,
    Environnement,
    ErreurSimulHub,
    Fichier,
    Outil,
    Unite,
)

from coeur.hub_langue import tr

__version__ = "3.6"


class ErreurOutil(ErreurSimulHub):
    """Outil introuvable, gabarit invalide, ou lancement refusé par le système."""


# =============================================================================
# Construction de la commande
# =============================================================================

def interpreteur_console() -> str:
    """Chemin de l'interpréteur Python à utiliser pour lancer un script.

    SimulHub est lancé par pythonw.exe pour éviter une console noire derrière
    l'interface. Mais un script lancé par pythonw n'a ni sortie standard ni
    entrée standard : impossible de récupérer ce qu'il affiche. On renvoie donc
    python.exe, situé à côté, quand il existe.

    Hors Windows, ou si python.exe est absent, on renvoie l'interpréteur
    courant : c'est toujours mieux que rien.
    """
    courant = Path(sys.executable)
    if courant.name.lower() == "pythonw.exe":
        console = courant.with_name("python.exe")
        if console.is_file():
            return str(console)
    return str(courant)


def interpreteur_fenetre() -> str:
    """Interpréteur pour lancer une application Python à INTERFACE (VERSION 3.3).

    Inverse de interpreteur_console : pythonw.exe, situé à côté, quand il
    existe, pour qu'aucune console noire ne reste ouverte derrière la fenêtre.
    Hors Windows, ou si pythonw.exe est absent, l'interpréteur courant.
    """
    courant = Path(sys.executable)
    if courant.name.lower() == "python.exe":
        fenetre = courant.with_name("pythonw.exe")
        if fenetre.is_file():
            return str(fenetre)
    return str(courant)


def variables_pour(fichier: Fichier, dossier_etude: Path,
                   config: Configuration) -> dict[str, str]:
    """Construit le dictionnaire de substitution pour un fichier donné.

    Args:
        fichier       : le fichier sélectionné.
        dossier_etude : dossier de l'étude, pour la variable {etude}.
        config        : configuration chargée, pour la variable {outils}.
    """
    return {
        "fichier": str(fichier.chemin),
        "dossier": str(fichier.chemin.parent),
        "nom": fichier.nom,
        "base": fichier.base,
        "etude": str(dossier_etude),
        # Chemin absolu, déjà résolu par hub_core à partir du dossier du .ini.
        "outils": str(config.dossier_outils),
        "python": interpreteur_console(),
        "pythonw": interpreteur_fenetre(),
        # Dossier du hub_config.ini, comme {simulhub} des chemins du .ini
        # (I17) : SimulHub reste déplaçable, la commande ne fige aucun chemin.
        "simulhub": str(Path(config.chemin_ini).parent),
    }


def variables_pour_unite(unite: Unite, dossier_etude: Path,
                         config: Configuration,
                         destination: Path | None = None) -> dict[str, str]:
    """Dictionnaire de substitution pour une exécution, groupe compris (O7).

    Args:
        unite         : l'exécution à préparer. Une seule entrée en mode
                        « fichier », toute une série en mode « groupe ».
        dossier_etude : dossier de l'étude, pour la variable {etude}.
        config        : configuration chargée, pour la variable {outils}.
        destination   : chemin du fichier à produire quand c'est SimulHub qui
                        le nomme (sortie « flux » ou « argument »), sinon None.

    Returns:
        Les variables de `variables_pour` appliquées au fichier PRINCIPAL de
        l'unité, complétées par :

            {fichiers}        toutes les entrées, entre guillemets, séparées
                              par des espaces, DANS L'ORDRE DES PAS DE TEMPS.
            {nombre_fichiers} leur nombre, en texte.
            {sortie}          chemin complet du fichier à produire.
            {dossier_sortie}  son dossier.
            {nom_sortie}      son nom seul, extension comprise.

    Les trois dernières valent la chaîne vide quand `destination` est None :
    laissées telles quelles, elles apparaîtraient dans la commande affichée et
    laisseraient croire à une variable inconnue, alors que le mode de sortie
    « fichier » n'en produit légitimement aucune.

    Les guillemets de {fichiers} sont posés ICI et non dans le .ini : le
    gabarit ne peut pas entourer de guillemets une liste dont il ignore la
    longueur. `decouper` les retire ensuite, chaque chemin devenant un argument
    distinct — un chemin contenant une espace reste donc entier (O1).
    """
    variables = variables_pour(unite.principal, dossier_etude, config)
    variables["fichiers"] = " ".join(f'"{f.chemin}"' for f in unite.fichiers)
    variables["nombre_fichiers"] = str(len(unite.fichiers))
    # En mode groupe, {base} doit désigner la série et non le premier fichier :
    # c'est ce qui nomme le .vtkhdf produit.
    variables["base"] = unite.base
    variables["sortie"] = str(destination) if destination is not None else ""
    variables["dossier_sortie"] = str(destination.parent) if destination is not None else ""
    variables["nom_sortie"] = destination.name if destination is not None else ""
    return variables


def resoudre(gabarit: str, variables: dict[str, str]) -> str:
    """Remplace les {variables} du gabarit.

    On n'utilise pas str.format : un chemin Windows peut contenir des accolades
    (rare mais légal), et format lèverait alors une erreur peu compréhensible.
    Une substitution littérale est plus prévisible ici.

    Une variable inconnue est laissée telle quelle, ce qui rend l'erreur
    visible dans la commande affichée plutôt que silencieuse.
    """
    resultat = gabarit
    for cle, valeur in variables.items():
        resultat = resultat.replace("{" + cle + "}", valeur)
    return resultat


def decouper(commande: str) -> list[str]:
    """Découpe une ligne de commande en arguments, sans passer par le shell (O1).

    posix=False sous Windows : sinon shlex traite l'antislash des chemins comme
    un caractère d'échappement et « D:\\Outils\\x.exe » perd ses séparateurs.
    """
    morceaux = shlex.split(commande, posix=(os.name != "nt"))
    if not morceaux:
        raise ErreurOutil(tr("Commande vide après résolution : « {commande} »").format(commande=commande))
    # shlex conserve les guillemets sous Windows (posix=False) ; on les retire
    # nous-mêmes, car subprocess reçoit déjà les arguments séparés.
    return [m.strip('"') for m in morceaux]


# =============================================================================
# Lancement
# =============================================================================

def _verifier_executable(arguments: list[str]) -> None:
    """Contrôle que le programme existe avant de tenter le lancement (O3)."""
    programme = arguments[0]
    chemin = Path(programme)
    if chemin.is_absolute():
        if not chemin.is_file():
            raise ErreurOutil(
                tr("Programme introuvable :\n{programme}\n\n"
                   "Vérifiez le chemin dans hub_config.ini.").format(programme=programme)
            )
    elif shutil.which(programme) is None:
        raise ErreurOutil(
            tr("Programme « {programme} » introuvable dans le PATH.\n\n"
               "Indiquez son chemin complet dans hub_config.ini.").format(programme=programme)
        )


def construire_environnement(environnement: Environnement | None,
                             base: dict[str, str] | None = None) -> dict[str, str] | None:
    """Construit l'environnement réel d'un processus (O5).

    Args:
        environnement : description venue du .ini, ou None.
        base          : environnement de départ. os.environ par défaut ;
                        le paramètre existe pour les tests.

    Returns:
        Un dictionnaire complet à passer à subprocess, ou None si rien n'est à
        changer — auquel cas le processus hérite simplement, ce qui est le
        comportement par défaut et évite de transmettre une copie inutile.

    Le PATH est ETENDU et jamais remplacé : les dossiers déclarés sont placés
    en tête, devant ceux du poste. En tête et non en queue, pour qu'une DLL
    fournie par l'outil l'emporte sur une éventuelle homonyme du système —
    c'est ce que font les scripts de lancement d'OpenRADIOSS.
    """
    if environnement is None:
        return None
    resultat = dict(os.environ if base is None else base)
    resultat.update(environnement.variables)
    if environnement.chemins:
        # La casse du nom varie sous Windows (« Path »), mais os.environ y est
        # insensible à la casse. On lit avec la clé exacte trouvée, sinon PATH.
        cle_path = next((c for c in resultat if c.upper() == "PATH"), "PATH")
        ancien = resultat.get(cle_path, "")
        ajout = os.pathsep.join(environnement.chemins)
        resultat[cle_path] = f"{ajout}{os.pathsep}{ancien}" if ancien else ajout
    return resultat


def _lancer_detache(arguments: list[str], dossier_travail: Path | None,
                    environnement: dict[str, str] | None = None) -> None:
    """Démarre le processus sans l'attendre (O2)."""
    options: dict = {}
    if dossier_travail is not None and dossier_travail.is_dir():
        options["cwd"] = str(dossier_travail)
    if environnement is not None:
        options["env"] = environnement
    if os.name == "nt":
        # Evite qu'une console noire apparaisse pour les outils console, et
        # détache le processus pour qu'il survive à la fermeture de SimulHub.
        options["creationflags"] = (
            subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, "DETACHED_PROCESS", 0)
        )
    try:
        subprocess.Popen(arguments, **options)  # noqa: S603 — arguments contrôlés, shell=False
    except OSError as erreur:
        raise ErreurOutil(tr("Lancement impossible :\n{liste}\n\n{erreur}").format(liste=' '.join(arguments), erreur=erreur)) from erreur


def lancer_programme(arguments: list[str], dossier_travail: Path | None = None) -> None:
    """Lance un programme détaché, sans l'attendre (VERSION 3.6, O1, O2).

    Sert au processus de mise à jour (maj_simulhub.py), lancé par l'interface
    au moment où SimulHub se ferme : il doit lui survivre. L'environnement est
    celui de SimulHub (O5). Lève ErreurOutil si le lancement échoue.
    """
    _verifier_executable(arguments)
    _lancer_detache(arguments, dossier_travail)


class Execution:
    """Poignée sur un processus suivi, pour pouvoir l'interrompre.

    Elle existe pour que l'appelant puisse arrêter un calcul sans jamais
    manipuler d'objet subprocess : hub_gui n'a ainsi aucune connaissance des
    processus (invariants G2 et O6).

    Usage :
        execution = Execution()
        # dans un fil d'exécution : lancer_et_suivre(..., execution=execution)
        # depuis l'interface : execution.arreter()
    """

    def __init__(self) -> None:
        self._processus: subprocess.Popen | None = None
        self._arret_demande = False

    def _associer(self, processus: subprocess.Popen) -> None:
        """Réservé à lancer_et_suivre : rattache le processus démarré."""
        self._processus = processus
        if self._arret_demande:
            # L'arrêt a pu être demandé entre la création et le démarrage.
            self.arreter()

    @property
    def arret_demande(self) -> bool:
        return self._arret_demande

    def arreter(self) -> None:
        """Demande l'arrêt du processus. Sans effet s'il est déjà terminé.

        ATTENTION : arrêter un solveur en cours laisse des fichiers de sortie
        incomplets. SimulHub n'en supprime aucun — c'est à l'utilisateur de
        décider ce qu'il en fait.
        """
        self._arret_demande = True
        processus = self._processus
        if processus is None or processus.poll() is not None:
            return
        try:
            processus.terminate()
        except OSError:
            pass


def lancer_et_suivre(arguments: list[str],
                     dossier_travail: Path | None = None,
                     environnement: dict[str, str] | None = None,
                     sur_ligne: Callable[[str], None] | None = None,
                     execution: Execution | None = None,
                     fichier_sortie: Path | None = None) -> int:
    """Lance un processus, attend sa fin, et retourne son code de retour (O6).

    BLOQUANTE. L'appelant doit la placer dans un fil d'exécution s'il ne veut
    pas figer son interface.

    Args:
        arguments      : commande déjà découpée (jamais de shell, O1).
        dossier_travail: répertoire courant du processus. Déterminant pour
                         OpenRADIOSS, qui écrit ses résultats là où il tourne.
        environnement   : résultat de construire_environnement, ou None.
        sur_ligne       : appelée pour chaque ligne de sortie, au fil de l'eau.
                          C'est ce qui permet de suivre un calcul long.
        execution       : poignée d'interruption. Fournie par l'appelant.
        fichier_sortie  : si donné, la sortie standard est écrite TELLE QUELLE
                          dans ce fichier, en octets, au lieu d'être découpée
                          en lignes. Nécessaire pour anim_to_vtk, qui écrit le
                          VTK sur la sortie standard. Passer par Python plutôt
                          que par une redirection PowerShell évite au passage
                          l'UTF-16 que ParaView refuse. Seule la sortie
                          d'erreur est alors transmise à `sur_ligne`.

    Returns:
        Le code de retour du processus. Par convention, 0 signifie succès.
        Un processus interrompu rend un code non nul, ce qui est correct : il
        n'a pas fait son travail.

    Raises:
        ErreurOutil : le processus n'a pas pu démarrer, ou le fichier de sortie
            n'a pas pu être ouvert.

    LIMITE CONNUE : l'interruption est vérifiée entre deux lignes de sortie. Un
    processus totalement muet ne sera donc arrêté qu'à la demande du système
    (terminate), ce qui est immédiat, mais un processus qui ignore terminate ne
    sera pas tué de force. C'est volontaire : tuer un solveur en plein calcul
    laisse des fichiers dans un état pire encore.
    """
    execution = execution or Execution()
    options: dict = {}
    if dossier_travail is not None and Path(dossier_travail).is_dir():
        options["cwd"] = str(dossier_travail)
    if environnement is not None:
        options["env"] = environnement
    if os.name == "nt":
        # Pas de console noire, mais le processus reste attaché : on veut
        # pouvoir l'attendre et l'interrompre.
        options["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    flux_sortie = None
    if fichier_sortie is not None:
        try:
            flux_sortie = open(fichier_sortie, "wb")  # noqa: SIM115 — fermé en finally
        except OSError as erreur:
            raise ErreurOutil(
                tr("Écriture impossible dans {fichier_sortie} ({erreur})").format(fichier_sortie=fichier_sortie, erreur=erreur)
            ) from erreur

    try:
        try:
            processus = subprocess.Popen(  # noqa: S603 — arguments contrôlés, shell=False
                arguments,
                stdout=flux_sortie if flux_sortie is not None else subprocess.PIPE,
                stderr=subprocess.PIPE if flux_sortie is not None else subprocess.STDOUT,
                stdin=subprocess.DEVNULL,  # aucun outil ne doit attendre une saisie
                # Ligne par ligne en mode texte seulement : en mode binaire,
                # bufsize=1 n'a pas de sens et Python avertit.
                bufsize=1 if flux_sortie is None else -1,
                text=flux_sortie is None,
                encoding="utf-8" if flux_sortie is None else None,
                errors="replace" if flux_sortie is None else None,
                **options,
            )
        except OSError as erreur:
            raise ErreurOutil(
                tr("Lancement impossible :\n{liste}\n\n{erreur}").format(liste=' '.join(arguments), erreur=erreur)
            ) from erreur

        execution._associer(processus)

        # Le flux lu dépend du mode : en redirection, la sortie standard part
        # dans le fichier et seules les erreurs nous intéressent.
        flux = processus.stderr if flux_sortie is not None else processus.stdout
        if flux is not None:
            for ligne in flux:
                if isinstance(ligne, bytes):
                    ligne = ligne.decode("utf-8", errors="replace")
                if sur_ligne is not None:
                    sur_ligne(ligne.rstrip("\r\n"))
                if execution.arret_demande:
                    execution.arreter()
        return processus.wait()
    finally:
        if flux_sortie is not None:
            flux_sortie.close()


def ouvrir_avec_systeme(chemin: Path) -> None:
    """Ouvre un fichier ou un dossier avec l'application associée par le système."""
    try:
        if os.name == "nt":
            os.startfile(str(chemin))  # type: ignore[attr-defined]  # Windows uniquement
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(chemin)])
        else:
            subprocess.Popen(["xdg-open", str(chemin)])
    except OSError as erreur:
        raise ErreurOutil(tr("Ouverture impossible :\n{chemin}\n\n{erreur}").format(chemin=chemin, erreur=erreur)) from erreur


def ouvrir_dossier(dossier: Path) -> None:
    """Ouvre un dossier dans l'explorateur de fichiers.

    Action volontairement toujours disponible : quoi qu'il arrive par ailleurs,
    l'utilisateur doit pouvoir atteindre ses fichiers à la main.
    """
    ouvrir_avec_systeme(dossier)


def ouvrir_fichier(fichier: Fichier, outil: Outil | None, dossier_etude: Path,
                   config: Configuration) -> str:
    """Ouvre un fichier avec l'outil demandé.

    Args:
        fichier       : le fichier à ouvrir.
        outil         : l'outil à utiliser ; None ou identifiant OUTIL_SYSTEME
                        signifie « association de fichiers du système ».
        dossier_etude : sert à la variable {etude} et de dossier de travail.
        config        : configuration chargée, pour la variable {outils}.

    Returns:
        La commande effectivement lancée, pour l'afficher dans la barre d'état
        ou dans un journal. Retourner cette chaîne facilite beaucoup le
        diagnostic d'un outil mal configuré.

    Raises:
        ErreurOutil : programme introuvable ou lancement refusé (O4).
    """
    if not fichier.chemin.exists():
        raise ErreurOutil(
            tr("Le fichier n'existe plus :\n{chemin}\n\n"
               "Rafraîchissez la liste (F5).").format(chemin=fichier.chemin)
        )

    if outil is None or outil.identifiant == OUTIL_SYSTEME:
        ouvrir_avec_systeme(fichier.chemin)
        return tr("(système) {nom}").format(nom=fichier.nom)

    commande = resoudre(outil.commande, variables_pour(fichier, dossier_etude, config))
    arguments = decouper(commande)
    _verifier_executable(arguments)
    _lancer_detache(
        arguments,
        dossier_travail=fichier.chemin.parent,
        environnement=construire_environnement(config.environnement_de(outil)),
    )
    return commande
