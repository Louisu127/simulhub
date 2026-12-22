# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_lanceur.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.6 (2026-12-22, M8 phase 2 : étape « transition ») ; 1.5 (cache par contenu, contrôle CAO) ; 1.4 (2026-12-19 : conversion .inp -> .rad par inp2rad, LM9, onglet Modèle) ; 1.3 (2026-12-19 : étapes assemblage, collage et révolution, lots M5 et M6b) ; 1.2 (2026-12-19 : avertissements de l'ouvrier gardés, LM8, lot M6a) ; 1.1 (2026-12-19 : maillage volumique, LM7, lot M3) ; 1.0 (2026-12-19 : chantier mailleur, lot M1, LM1–LM6)
================================================================================

ROLE DU MODULE
--------------
Lancer l'ouvrier Gmsh (mailleur/ouvrier_gmsh.py) dans un PROCESSUS SÉPARÉ,
suivre ses messages, et rendre la géométrie lue (mailleur/hub_geometrie).
Les résultats sont gardés dans un CACHE hors des études : rouvrir le même
fichier CAO, non modifié, est immédiat.

Fonction BLOQUANTE (`lire_geometrie`) : l'interface l'appelle dans un fil
d'exécution (bureau/hub_gui_geometrie, tâche de fond) ; les tests l'appellent
directement.

PLACE DANS L'ARCHITECTURE
-------------------------
    coeur/hub_outils.py        lancer_et_suivre, Execution (O6) : réutilisés ici
    mailleur/hub_lanceur.py    CE MODULE : commande, cache, lecture du résultat
    mailleur/ouvrier_gmsh.py   le processus lancé (seul à importer gmsh)
    mailleur/hub_geometrie.py  format du résultat

INVARIANTS
----------
LM1 SimulHub n'importe jamais gmsh : il lance l'ouvrier par
    coeur.hub_outils.lancer_et_suivre (pas de shell, pas de console noire
    sous Windows, arrêt possible par Execution).
LM2 Commande : interpréteur de console (hub_outils.interpreteur_console) et
    « -c » qui met la racine de SimulHub en tête de sys.path puis lance le
    module par runpy : seule façon qui marche aussi dans le Python
    embeddable, où PYTHONPATH est ignoré (même solution que la conversion
    VTKHDF).
LM3 CACHE hors des études : <dossier temporaire>/SimulHub/geometrie/<clé>.npz.
    La clé dépend du chemin absolu du fichier CAO, de sa taille, de sa date
    de modification, du FORMAT de hub_geometrie et de la finesse : un
    fichier CAO modifié ou un nouveau format refont le calcul. Un cache
    illisible est ignoré et refait, jamais une erreur pour l'utilisateur.
LM4 Le fichier CAO n'est jamais modifié ni déplacé ; rien n'est écrit dans
    son dossier.
LM5 Les messages de l'ouvrier (OG2) sont traduits en ErreurMailleur lisibles
    (Gmsh absent : dire comment l'installer) ; l'avancement est transmis à
    `sur_avancement(texte)`.
LM6 Arrêt demandé (Execution.arreter) : ErreurMailleur « arrêt demandé »,
    le fichier de sortie partiel n'existe pas (écriture par renommage, GT1).
LM8 (1.2) Les lignes AVERTISSEMENT de l'ouvrier pendant `mailler` (volume
    resté en tétraèdres, OG11) sont ajoutées aux avertissements du maillage :
    l'interface les montre (MC5).
LM7 (1.1) `mailler` : mêmes règles (LM1, LM2, LM4–LM6) pour la commande
    « mailler » de l'ouvrier. Les réglages passent par un .json et le
    résultat par un .npz, tous deux dans un dossier temporaire PROPRE à cet
    appel, effacé ensuite : le maillage dépend des réglages, il n'est pas
    mis en cache (il serait vite périmé et gros).
LM9 (1.4) `convertir_inp` : le .inp écrit par l'onglet CAO est converti par
    l'enveloppe outils/inp2rad/lancer_inp2rad.py, TOUJOURS avec --ecraser :
    l'enveloppe garde d'elle-même une copie de travail retouchée (code 4),
    et c'est hub_definitions_cao (DC8) qui décide ensuite de la refaire
    depuis l'original. Codes 0 et 4 = réussite ; les autres sont dits avec
    les dernières lignes du convertisseur.
================================================================================
"""

from __future__ import annotations

import hashlib
from importlib.metadata import PackageNotFoundError, version
import tempfile
from pathlib import Path
from typing import Callable

from coeur.hub_core import ErreurSimulHub
from coeur.hub_langue import marquer, tr
from coeur.hub_outils import ErreurOutil, Execution, interpreteur_console, lancer_et_suivre
from mailleur import hub_geometrie
from mailleur.hub_fichier_modele import empreinte_fichier
from mailleur.ouvrier_gmsh import CODE_SANS_GMSH, FINESSE_PAR_DEFAUT

__version__ = "1.6"

RACINE = Path(__file__).resolve().parents[1]
EXTENSIONS_CAO = (".step", ".stp", ".iges", ".igs", ".brep")

# Étapes annoncées par l'ouvrier (OG2), traduites à l'affichage.
ETAPES = {
    "lecture": marquer("Lecture du fichier CAO…"),
    "triangulation": marquer("Triangulation des faces pour l'affichage…"),
    "rassemblement": marquer("Rassemblement des faces et des arêtes…"),
    "assemblage": marquer("Recherche des faces en contact et des chevauchements…"),
    "collage": marquer("Découpage des pièces collées (nœuds communs)…"),
    "revolution": marquer("Révolution complétée par copies tournées…"),
    "maillage": marquer("Maillage des volumes (tétraèdres)…"),
    "balayage": marquer("Préparation des hexas par balayage…"),
    "ordre2": marquer("Passage aux éléments quadratiques…"),
    "transition": marquer("Amélioration des tétraèdres près des pyramides…"),
    "qualite": marquer("Calcul de la qualité des éléments…"),
}
MESSAGE_SANS_GMSH = marquer(
    "Gmsh n'est pas installé dans le Python de SimulHub ({detail}). Relancez "
    "Installer_dependances.bat (ou « pip install gmsh ») puis rouvrez le fichier.")


class ErreurMailleur(ErreurSimulHub):
    """Lecture de la CAO impossible (message lisible, LM5)."""


def est_cao(chemin: str | Path) -> bool:
    """Vrai pour un fichier CAO que l'ouvrier sait lire."""
    return Path(chemin).suffix.lower() in EXTENSIONS_CAO


def dossier_cache() -> Path:
    """Dossier du cache (LM3), hors des études."""
    return Path(tempfile.gettempdir()) / "SimulHub" / "geometrie"


def chemin_cache(entree: str | Path, finesse: int = FINESSE_PAR_DEFAUT,
                 empreinte: str | None = None) -> Path:
    """Fichier de cache de cette version du fichier CAO (LM3)."""
    entree = Path(entree).resolve()
    try:
        version_gmsh = version("gmsh")
    except PackageNotFoundError:
        version_gmsh = ""
    empreinte = empreinte or empreinte_fichier(entree)
    cle = f"{entree}|{empreinte}|{hub_geometrie.FORMAT}|{finesse}|{version_gmsh}"
    return dossier_cache() / (hashlib.sha1(cle.encode("utf-8")).hexdigest()[:20] + ".npz")


def commande(entree: str | Path, sortie: str | Path, finesse: int = FINESSE_PAR_DEFAUT) -> list[str]:
    """Commande de l'ouvrier (LM2)."""
    code = (f"import sys; sys.path.insert(0, {str(RACINE)!r}); import runpy; "
            "runpy.run_module('mailleur.ouvrier_gmsh', run_name='__main__', alter_sys=True)")
    return [interpreteur_console(), "-c", code, "geometrie", str(entree), str(sortie),
            "--finesse", str(int(finesse))]


def lire_geometrie(entree: str | Path,
                   sur_avancement: Callable[[str], None] | None = None,
                   execution: Execution | None = None,
                   finesse: int = FINESSE_PAR_DEFAUT,
                   utiliser_cache: bool = True) -> hub_geometrie.Geometrie:
    """Géométrie du fichier CAO `entree`, depuis le cache ou par l'ouvrier.

    BLOQUANTE (voir l'en-tête). Raises: ErreurMailleur (LM5, LM6).
    """
    entree = Path(entree)
    if not entree.is_file():
        raise ErreurMailleur(tr("Fichier introuvable : {chemin}").format(chemin=entree))
    empreinte = empreinte_fichier(entree)
    cache = chemin_cache(entree, finesse, empreinte)

    def lire_verifie():
        geometrie = hub_geometrie.lire(cache)
        if empreinte_fichier(entree) != empreinte:
            raise ErreurMailleur(tr("La CAO a changé pendant sa lecture : relisez-la."))
        geometrie.empreinte_source = empreinte
        return geometrie
    if utiliser_cache and cache.is_file():
        try:
            return lire_verifie()
        except hub_geometrie.ErreurGeometrie:
            pass                                                   # LM3 : refait
    execution = execution or Execution()
    erreurs: list[str] = []

    def sur_ligne(ligne: str) -> None:
        genre, _, texte = ligne.strip().partition(" ")
        if genre == "AVANCEMENT" and sur_avancement is not None:
            sur_avancement(tr(ETAPES.get(texte, texte)))  # LG8-ok : marquer() dans ETAPES
        elif genre == "ERREUR":
            erreurs.append(texte)

    try:
        code = lancer_et_suivre(commande(entree, cache, finesse), dossier_travail=RACINE,
                                sur_ligne=sur_ligne, execution=execution)
    except ErreurOutil as erreur:
        raise ErreurMailleur(str(erreur)) from erreur
    if execution.arret_demande:                                    # LM6
        raise ErreurMailleur(tr("Lecture de la géométrie arrêtée à votre demande."))
    if code == CODE_SANS_GMSH:
        detail = erreurs[0].partition(" ")[2] if erreurs else ""
        raise ErreurMailleur(tr(MESSAGE_SANS_GMSH).format(detail=detail))  # LG8-ok
    if code != 0 or not cache.is_file():
        motif = erreurs[0].partition(" ")[2] if erreurs else tr("code de sortie {code}").format(code=code)
        raise ErreurMailleur(tr("Gmsh n'a pas pu lire {fichier} : {motif}").format(
            fichier=entree.name, motif=motif))
    if empreinte_fichier(entree) != empreinte:
        cache.unlink(missing_ok=True)
        raise ErreurMailleur(tr("La CAO a changé pendant sa lecture : relisez-la."))
    try:
        return lire_verifie()
    except hub_geometrie.ErreurGeometrie as erreur:
        raise ErreurMailleur(str(erreur)) from erreur


def commande_maillage(entree: str | Path, sortie: str | Path, reglages: str | Path) -> list[str]:
    """Commande de l'ouvrier pour « mailler » (LM2, LM7)."""
    code = (f"import sys; sys.path.insert(0, {str(RACINE)!r}); import runpy; "
            "runpy.run_module('mailleur.ouvrier_gmsh', run_name='__main__', alter_sys=True)")
    return [interpreteur_console(), "-c", code, "mailler", str(entree), str(sortie), str(reglages)]


def mailler(entree: str | Path, reglages: dict,
            sur_avancement: Callable[[str], None] | None = None,
            execution: Execution | None = None):
    """Maillage volumique de la CAO `entree` (LM7) : rend une
    hub_maillage_cao.MaillageCAO.

    `reglages` : comme ReglagesMaillage.en_dict(), mais chaque raffinement
    porte déjà ses faces : {"faces": [...], "taille": t}. BLOQUANTE.
    Raises: ErreurMailleur (LM5, LM6)."""
    import json
    import shutil

    from mailleur import hub_maillage_cao
    entree = Path(entree)
    if not entree.is_file():
        raise ErreurMailleur(tr("Fichier introuvable : {chemin}").format(chemin=entree))
    empreinte = empreinte_fichier(entree)
    dossier = Path(tempfile.mkdtemp(prefix="maillage_", dir=_dossier_temporaire()))
    try:
        fichier_reglages = dossier / "reglages.json"
        fichier_reglages.write_text(json.dumps(reglages), encoding="utf-8")
        sortie = dossier / "maillage.npz"
        execution = execution or Execution()
        erreurs: list[str] = []

        def sur_ligne(ligne: str) -> None:
            genre, _, texte = ligne.strip().partition(" ")
            if genre == "AVANCEMENT" and sur_avancement is not None:
                sur_avancement(tr(ETAPES.get(texte, texte)))  # LG8-ok : marquer() dans ETAPES
            elif genre == "ERREUR":
                erreurs.append(texte)
            elif genre == "AVERTISSEMENT":                       # LM8 : gardé dans le maillage
                remarques.append(texte)

        remarques: list[str] = []
        try:
            code = lancer_et_suivre(commande_maillage(entree, sortie, fichier_reglages),
                                    dossier_travail=RACINE, sur_ligne=sur_ligne, execution=execution)
        except ErreurOutil as erreur:
            raise ErreurMailleur(str(erreur)) from erreur
        if execution.arret_demande:                                # LM6
            raise ErreurMailleur(tr("Maillage arrêté à votre demande."))
        if code == CODE_SANS_GMSH:
            detail = erreurs[0].partition(" ")[2] if erreurs else ""
            raise ErreurMailleur(tr(MESSAGE_SANS_GMSH).format(detail=detail))  # LG8-ok
        if code != 0 or not sortie.is_file():
            motif = erreurs[0].partition(" ")[2] if erreurs else tr("code de sortie {code}").format(code=code)
            raise ErreurMailleur(tr("Gmsh n'a pas pu mailler {fichier} : {motif}").format(
                fichier=entree.name, motif=motif))
        if empreinte_fichier(entree) != empreinte:
            raise ErreurMailleur(tr("La CAO a changé pendant le maillage : relisez-la."))
        try:
            maillage = hub_maillage_cao.lire(sortie)
        except hub_maillage_cao.ErreurMaillageCAO as erreur:
            raise ErreurMailleur(str(erreur)) from erreur
        maillage.avertissements = list(maillage.avertissements) + remarques
        return maillage
    finally:
        shutil.rmtree(dossier, ignore_errors=True)


CODES_INP2RAD_REUSSIS = (0, 4)                    # LM9 : 4 = copie de travail gardée


def commande_inp2rad(inp: str | Path) -> list[str]:
    """Commande de l'enveloppe d'inp2rad, avec --ecraser (LM2, LM9)."""
    script = RACINE / "outils" / "inp2rad" / "lancer_inp2rad.py"
    return [interpreteur_console(), str(script), str(inp), "--ecraser"]


def convertir_inp(inp: str | Path, sur_ligne: Callable[[str], None] | None = None,
                  execution: Execution | None = None) -> tuple[Path, int]:
    """Convertit `inp` en starter par inp2rad (LM9). BLOQUANTE.

    Rend (copie de travail <inp>_0000.rad, code 0 ou 4).
    Raises: ErreurMailleur (échec, arrêt demandé, starter absent)."""
    inp = Path(inp)
    if not inp.is_file():
        raise ErreurMailleur(tr("Fichier introuvable : {chemin}").format(chemin=inp))
    execution = execution or Execution()
    dernieres: list[str] = []

    def suivre(ligne: str) -> None:
        dernieres.append(ligne.rstrip())
        del dernieres[:-8]
        if sur_ligne is not None:
            sur_ligne(ligne)

    try:
        code = lancer_et_suivre(commande_inp2rad(inp), dossier_travail=inp.parent,
                                sur_ligne=suivre, execution=execution)
    except ErreurOutil as erreur:
        raise ErreurMailleur(str(erreur)) from erreur
    if execution.arret_demande:
        raise ErreurMailleur(tr("Conversion arrêtée à votre demande."))
    copie = inp.with_name(inp.stem + "_0000.rad")
    if code not in CODES_INP2RAD_REUSSIS or not copie.is_file():
        raise ErreurMailleur(tr("inp2rad n'a pas converti {fichier} (code {code}) :\n{fin}").format(
            fichier=inp.name, code=code, fin="\n".join(l for l in dernieres if l)))
    return copie, code


def _dossier_temporaire() -> Path:
    """<temp>/SimulHub, créé au besoin (LM7)."""
    dossier = Path(tempfile.gettempdir()) / "SimulHub"
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier

