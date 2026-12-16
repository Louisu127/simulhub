# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_service.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-16 : textes affichés traduisibles par hub_langue ; préférence « langue ») ; 1.2 (2026-12-14 : [serveur] dossier_prepomax et taille_max_prepomax) ; 1.1 (rangé dans serveur/appli/, imports « from coeur import … ») ; avant : 1.0 (2026-12-14) — version serveur, lots 3 à 5
================================================================================

ROLE DU MODULE
--------------
Tout ce que l'appli web (hub_web.py) fait, sauf l'affichage. hub_web ne
contient que des widgets trame et des appels à ce module : comme pour le
bureau (G1), l'interface ne connaît ni le pipeline ni les règles. Ce module,
lui, n'importe ni trame ni Qt : il se teste avec pytest, sans navigateur.

Il assemble les modules du cœur commun (décision D5bis) :
    hub_core     configuration, scan, classement
    hub_etat     statuts déclarés et commentaires
    hub_actions  création de projets/études, import, export zip
    hub_reglages préférences (fichier JSON à côté du .ini)
    hub_travaux  lancement et suivi des calculs, sans Qt
    hub_echange  actions des outils interactifs, boîte aux lettres

PLACE DANS L'ARCHITECTURE
-------------------------
Au-dessus du cœur commun, au-dessous de hub_web. Propre au serveur : le
bureau garde hub_gui, qui fait le même travail avec Qt.

INVARIANTS
----------
S1  Aucune écriture dans une étude ne se fait ici directement : tout passe
    par hub_actions (import, création, export), hub_etat (statuts,
    commentaires) ou hub_travaux (calculs). Ce module n'écrit lui-même que
    dans des dossiers hors études : réception provisoire (/tmp) et exports
    (dossier_exports, sous /donnees).
S2  Tout chemin reçu du navigateur est contrôlé avant usage : il doit
    désigner un fichier ou un dossier existant SOUS une racine déclarée,
    après résolution (hub_echange.verifier_sous_racine, X2). Le navigateur
    est une source non fiable, même derrière le mot de passe.
S3  Un fichier envoyé est d'abord reçu hors des études, avec un plafond de
    taille vérifié PENDANT la réception, puis importé par
    hub_actions.importer_fichier, qui n'écrase jamais rien (A2). Son nom est
    contrôlé par hub_actions.valider_nom.
S4  L'action d'un fichier vient de l'outil_defaut de son étape : action
    d'appli web (echange, lien, telecharger) ou, à défaut, téléchargement.
    Un fichier n'est JAMAIS lancé comme une commande par un clic : seules
    les phases lancent des commandes, via hub_travaux.
S5  Les réglages propres au serveur ([serveur] du .ini) sont lus une fois et
    validés ; une valeur invalide est une ErreurConfiguration au démarrage,
    jamais une valeur par défaut silencieuse.
================================================================================
"""

from __future__ import annotations

import configparser
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from coeur import hub_echange
from coeur.hub_langue import marquer, tr, trc
from coeur.hub_actions import (
    ErreurAction, creer_etude, creer_projet, exporter_etude, importer_fichier, valider_nom,
)
from coeur.hub_core import (
    OUTIL_SYSTEME, Configuration, ContenuPhase, ErreurConfiguration, ErreurSimulHub, Etude,
    Fichier, Phase, Projet, scanner,
)
from coeur.hub_etat import (
    STATUT_A_REFAIRE, STATUTS, EtatEtude, ecrire_etat, incoherences, libelle_statut,
    lire_etat, marquer_aval_a_refaire, phases_aval_faites,
)

__version__ = "1.3"

SECTION_SERVEUR = "serveur"
MO = 1024 * 1024


class ErreurService(ErreurSimulHub):
    """Demande impossible, message destiné à l'utilisateur."""


# =============================================================================
# 1. Réglages propres au serveur (S5)
# =============================================================================

@dataclass(frozen=True)
class ReglagesServeur:
    """Contenu validé de la section [serveur] du hub_config_serveur.ini."""
    taille_max_envoi: int                          # octets
    rangement: tuple[tuple[frozenset[str], str], ...]
    dossier_echange: Path
    delai_reponse_echange: int                     # secondes
    extensions: dict[str, tuple[str, ...]]         # par outil d'échange
    journal_travaux: Path
    dossier_exports: Path
    adresses: dict[str, str] = field(default_factory=dict)
    # (VERSION 1.2) Assistant d'installation de PrePoMax (hub_service_prepomax).
    dossier_prepomax: Path = Path("/prepomax_appli")
    taille_max_prepomax: int = 2000 * 1024 * 1024                 # octets


def _entier_positif(lecteur, cle: str, defaut: int) -> int:
    brut = lecteur.get(SECTION_SERVEUR, cle, fallback=str(defaut)).strip()
    try:
        valeur = int(brut)
    except ValueError:
        raise ErreurConfiguration(tr("[serveur] {cle} = « {brut} » : nombre entier attendu.")
                                  .format(cle=cle, brut=brut)) from None
    if valeur <= 0:
        raise ErreurConfiguration(tr("[serveur] {cle} doit être positif (lu : {valeur}).")
                                  .format(cle=cle, valeur=valeur))
    return valeur


def _chemin_absolu(lecteur, cle: str, defaut: str) -> Path:
    brut = lecteur.get(SECTION_SERVEUR, cle, fallback=defaut).strip()
    if "\\" in brut or not brut.startswith("/"):
        raise ErreurConfiguration(tr("[serveur] {cle} = « {brut} » : chemin absolu Linux attendu.")
                                  .format(cle=cle, brut=brut))
    return Path(brut)


def lire_reglages_serveur(chemin_ini: str | Path) -> ReglagesServeur:
    """Lit et valide la section [serveur] (S5).

    Raises:
        ErreurConfiguration : valeur invalide. Une section absente donne les
            valeurs par défaut documentées dans le .ini livré.
    """
    lecteur = configparser.ConfigParser(interpolation=None)
    lecteur.optionxform = str
    lecteur.read(chemin_ini, encoding="utf-8")
    if not lecteur.has_section(SECTION_SERVEUR):
        lecteur.add_section(SECTION_SERVEUR)

    rangement = []
    for ligne in lecteur.get(SECTION_SERVEUR, "rangement_envoi", fallback="").splitlines():
        if not ligne.strip():
            continue
        gauche, egal, droite = ligne.partition("=")
        extensions = frozenset("." + e.strip().lower().lstrip(".")
                               for e in gauche.split(",") if e.strip())
        sous = droite.strip()
        if not egal or not extensions or not sous:
            raise ErreurConfiguration(
                tr("[serveur] rangement_envoi : ligne « {ligne} » illisible "
                   "(attendu : « stp, step = geometrie »).").format(ligne=ligne.strip()))
        try:
            valider_nom(sous)
        except ErreurAction as erreur:
            raise ErreurConfiguration(f"[serveur] rangement_envoi : {erreur}") from None
        rangement.append((extensions, sous))

    extensions = {}
    adresses = {}
    for cle, valeur in lecteur.items(SECTION_SERVEUR):
        if cle.startswith("extensions_"):
            extensions[cle[len("extensions_"):]] = tuple(
                "." + e.strip().lower().lstrip(".") for e in valeur.split(",") if e.strip())
        elif cle.startswith("adresse_"):
            adresses[cle[len("adresse_"):]] = valeur.strip()

    return ReglagesServeur(
        taille_max_envoi=_entier_positif(lecteur, "taille_max_envoi", 500) * MO,
        rangement=tuple(rangement),
        dossier_echange=_chemin_absolu(lecteur, "dossier_echange", "/echange"),
        delai_reponse_echange=_entier_positif(lecteur, "delai_reponse_echange", 15),
        extensions=extensions,
        journal_travaux=_chemin_absolu(lecteur, "journal_travaux", "/donnees/travaux.json"),
        dossier_exports=_chemin_absolu(lecteur, "dossier_exports", "/donnees/exports"),
        adresses=adresses,
        dossier_prepomax=_chemin_absolu(lecteur, "dossier_prepomax", "/prepomax_appli"),
        taille_max_prepomax=_entier_positif(lecteur, "taille_max_prepomax", 2000) * MO,
    )


_VERSION_INI = re.compile(r"^;\s*VERSION\s*:\s*(\S+)", re.MULTILINE)


def version_ini(chemin: str | Path) -> str:
    """Version écrite dans l'en-tête d'un .ini (« ; VERSION : 1.0 »), ou ""."""
    try:
        texte = Path(chemin).read_text(encoding="utf-8")
    except OSError:
        return ""
    trouve = _VERSION_INI.search(texte)
    return trouve.group(1) if trouve else ""


def avertissement_version_ini(chemin_utilise: str | Path, chemin_livre: str | Path) -> str:
    """Message si le .ini en service n'a pas la version du .ini livré.

    Le .ini en service est une copie modifiable (volume /donnees) faite au
    premier démarrage : une mise à jour de l'image ne le remplace pas. On le
    signale au lieu de l'écraser (les réglages de Louis y sont).
    """
    utilise, livre = version_ini(chemin_utilise), version_ini(chemin_livre)
    if not livre or utilise == livre:
        return ""
    return tr("Le hub_config_serveur.ini en service est en version {utilise}, l'image livre "
              "la version {livre} ({chemin}). Reportez les changements à la main, ou "
              "supprimez le fichier en service pour repartir du livré.").format(
        utilise=utilise or tr("inconnue"), livre=livre, chemin=chemin_livre)


# =============================================================================
# 2. Contrôle des chemins venus du navigateur (S2)
# =============================================================================

def verifier_chemin(chemin: str | Path, config: Configuration, dossier: bool = False) -> Path:
    """Rend le chemin résolu s'il est sous une racine déclarée (S2).

    Args:
        dossier : vrai pour exiger un dossier au lieu d'un fichier.

    Raises:
        ErreurService : chemin hors racines, absent, ou du mauvais type.
    """
    if not chemin:
        raise ErreurService(tr("Aucun chemin donné."))
    brut = Path(str(chemin))
    if not brut.is_absolute():
        raise ErreurService(tr("Chemin relatif refusé : {chemin}").format(chemin=chemin))
    resolu = brut.resolve()
    for racine in config.racines:
        try:
            resolu.relative_to(Path(racine).resolve())
        except ValueError:
            continue
        if dossier and resolu.is_dir():
            return resolu
        if not dossier and resolu.is_file():
            return resolu
        raise ErreurService((tr("Dossier introuvable : {chemin}") if dossier
                             else tr("Fichier introuvable : {chemin}")).format(chemin=chemin))
    raise ErreurService(tr("{chemin} n'est sous aucune racine d'études.").format(chemin=chemin))


# =============================================================================
# 3. Arborescence et vue d'une étude
# =============================================================================

def arborescence(config: Configuration) -> tuple[list[Projet], list[str]]:
    """Scan complet des racines : (projets, journal des anomalies)."""
    return scanner(config)


def trouver_etude(projets: list[Projet], chemin: str | Path) -> Etude | None:
    """L'étude dont le dossier est `chemin`, ou None."""
    cible = str(Path(chemin))
    for projet in projets:
        for etude in projet.etudes:
            if str(etude.chemin) == cible:
                return etude
    return None


def date_lisible(iso: str) -> str:
    """« 2026-11-12T10:02:00 » → « 12/11/2026 10:02 » (comme hub_notes, sans Qt)."""
    if not iso:
        return ""
    try:
        # Format de date traduisible : « 2026-12-16 14:05 » en anglais, par exemple.
        return datetime.fromisoformat(iso).strftime(trc("format de date", "%d/%m/%Y %H:%M"))
    except ValueError:
        return iso


def taille_lisible(octets: int) -> str:
    """Taille en o, ko, Mo ou Go, une décimale au-delà du ko."""
    valeur = float(octets)
    # Unités traduites à l'affichage (« Mo » devient « MB » en anglais).
    unites = (trc("taille", "o"), trc("taille", "ko"), trc("taille", "Mo"), trc("taille", "Go"))
    for rang, unite in enumerate(unites):
        if valeur < 1024 or rang == len(unites) - 1:
            return f"{valeur:.0f} {unite}" if rang == 0 else f"{valeur:.1f} {unite}"
        valeur /= 1024
    return f"{octets} {unites[0]}"


def action_pour_fichier(fichier: Fichier, config: Configuration) -> hub_echange.Action:
    """Action d'un clic sur un fichier (S4).

    L'outil_defaut de l'étape décide. Sans outil, avec « systeme », avec un
    outil inconnu ou avec un outil qui serait une vraie commande : on
    propose le téléchargement. Un clic ne lance jamais de processus.
    """
    etape = config.etape(fichier.etape)
    identifiant = etape.outil_defaut if etape is not None else ""
    outil = config.outils.get(identifiant) if identifiant and identifiant != OUTIL_SYSTEME else None
    if outil is None:
        return hub_echange.Action(hub_echange.ACTION_TELECHARGER)
    try:
        action = hub_echange.action_de_commande(outil.commande)
    except hub_echange.ErreurEchange:
        return hub_echange.Action(hub_echange.ACTION_TELECHARGER)
    if action.genre == hub_echange.ACTION_COMMANDE:
        return hub_echange.Action(hub_echange.ACTION_TELECHARGER)
    return action


def libelle_action(action: hub_echange.Action, config: Configuration) -> str:
    """Texte du bouton d'un fichier."""
    if action.genre == hub_echange.ACTION_ECHANGE:
        outil = config.outils.get(action.cible)
        return tr("Ouvrir dans {outil}").format(outil=outil.libelle if outil else action.cible)
    if action.genre == hub_echange.ACTION_LIEN:
        for outil in config.outils.values():
            if outil.commande.strip() == f"lien:{action.cible}":
                return outil.libelle
        return tr("Ouvrir")
    return tr("Télécharger")


def _decrire_fichier(fichier: Fichier, config: Configuration) -> dict:
    action = action_pour_fichier(fichier, config)
    return {
        "nom": fichier.nom_affiche,
        "chemin": str(fichier.chemin),
        "taille": taille_lisible(fichier.taille),
        "date": datetime.fromtimestamp(fichier.horodatage).strftime("%d/%m/%Y %H:%M"),
        "action": action.genre,
        "cible": action.cible,
        "libelle_action": libelle_action(action, config),
    }


def outil_lancable(phase: Phase, config: Configuration, choix: dict[str, str] | None = None) -> bool:
    """Vrai si la phase a un outil qui est une vraie commande (bouton Lancer)."""
    identifiant = (choix or {}).get(phase.identifiant) or phase.outil
    if identifiant not in phase.outils and phase.outils:
        identifiant = phase.outil
    outil = config.outils.get(identifiant) if identifiant else None
    if outil is None:
        return False
    try:
        return hub_echange.action_de_commande(outil.commande).genre == hub_echange.ACTION_COMMANDE
    except hub_echange.ErreurEchange:
        return False


def vue_etude(etude: Etude, config: Configuration,
              choix_outils: dict[str, str] | None = None) -> dict:
    """Tout ce que la page d'une étude affiche, en données simples (JSON).

    Returns:
        {"chemin", "nom", "projet", "lisible", "message", "anomalies",
         "commentaires": [...], "branches": [{"identifiant", "libelle",
         "phases": [{"identifiant", "libelle", "statut", "libelle_statut",
         "date", "lancable", "outils", "entrees": [...], "sorties": [...],
         "commentaires": [...]}]}], "hors_phase": [...]}
    """
    etat = lire_etat(etude.chemin, config)
    contenu = etude.contenu_par_phase(config)
    deja_vus = set()
    branches = []
    for branche in config.branches:
        phases = []
        for phase in config.phases_de_branche(branche.identifiant):
            bloc = contenu.get(phase.identifiant, ContenuPhase())
            deja_vus.update(str(f.chemin) for f in bloc.tous())
            statut = etat.statut(phase.identifiant)
            phases.append({
                "identifiant": phase.identifiant,
                "libelle": phase.libelle,
                "statut": statut,
                "libelle_statut": libelle_statut(statut),
                "date": date_lisible(etat.date(phase.identifiant)),
                "lancable": outil_lancable(phase, config, choix_outils),
                "outils": [{"identifiant": o, "libelle": config.outils[o].libelle}
                           for o in phase.outils if o in config.outils],
                "entrees": [_decrire_fichier(f, config) for f in bloc.entrees],
                "sorties": [_decrire_fichier(f, config) for f in bloc.sorties],
                "commentaires": [_decrire_commentaire(c, config)
                                 for c in etat.commentaires(phase.identifiant)],
            })
        branches.append({"identifiant": branche.identifiant, "libelle": branche.libelle,
                         "phases": phases})
    hors_phase = [_decrire_fichier(f, config) for f in etude.tous_fichiers()
                  if str(f.chemin) not in deja_vus]
    return {
        "chemin": str(etude.chemin),
        "nom": etude.nom,
        "projet": etude.nom_projet,
        "lisible": etat.lisible,
        "message": etat.message,
        "anomalies": incoherences(etat, contenu, config) if etat.lisible else [],
        "commentaires": [_decrire_commentaire(c, config) for c in etat.commentaires_etude()],
        "branches": branches,
        "hors_phase": hors_phase,
    }


def _decrire_commentaire(commentaire, config: Configuration) -> dict:
    return {
        "date": date_lisible(commentaire.date),
        "texte": commentaire.texte,
        "statut": libelle_statut(commentaire.statut),
        "aval": ", ".join(config.libelle_phase(p) for p in commentaire.aval),
    }


# =============================================================================
# 4. Statuts et commentaires (via hub_etat)
# =============================================================================

def _etat_ecrivable(dossier_etude: Path, config: Configuration) -> EtatEtude:
    etat = lire_etat(dossier_etude, config)
    if not etat.lisible:
        raise ErreurService(tr("État de l'étude illisible, rien n'est écrit : {message}")
                            .format(message=etat.message))
    return etat


def aval_concerne(dossier_etude: Path, phase: str, config: Configuration) -> list[str]:
    """Libellés des phases aval « faites » que « à refaire » toucherait."""
    etat = lire_etat(dossier_etude, config)
    return [config.libelle_phase(p) for p in phases_aval_faites(etat, phase, config)]


def definir_statut(dossier_etude: Path, phase: str, statut: str, config: Configuration,
                   commentaire: str = "", aval: bool = False) -> list[str]:
    """Change le statut déclaré d'une phase, avec commentaire facultatif.

    Args:
        aval : avec « à refaire », passe aussi à « à refaire » les phases en
               aval qui étaient faites (comme ⟳ sur le bureau).

    Returns:
        Les identifiants des phases aval modifiées.
    """
    if statut not in STATUTS:
        raise ErreurService(tr("Statut inconnu : {statut}").format(statut=statut))
    if config.phase(phase) is None:
        raise ErreurService(tr("Phase inconnue : {phase}").format(phase=phase))
    etat = _etat_ecrivable(dossier_etude, config)
    etat.definir(phase, statut)
    modifiees: list[str] = []
    texte = commentaire.strip()
    if statut == STATUT_A_REFAIRE and aval:
        modifiees = marquer_aval_a_refaire(etat, phase, config, texte)
    elif texte:
        etat.ajouter_commentaire(phase, texte)
    if statut == STATUT_A_REFAIRE and aval and texte and not modifiees:
        # marquer_aval_a_refaire n'ajoute le commentaire que s'il a modifié
        # quelque chose : on ne perd pas le texte saisi pour autant.
        etat.ajouter_commentaire(phase, texte)
    ecrire_etat(etat)
    return modifiees


def ajouter_commentaire(dossier_etude: Path, config: Configuration, texte: str,
                        phase: str = "") -> None:
    """Ajoute un commentaire à une phase, ou à l'étude si `phase` est vide."""
    texte = (texte or "").strip()
    if not texte:
        raise ErreurService(tr("Commentaire vide."))
    etat = _etat_ecrivable(dossier_etude, config)
    if phase:
        if config.phase(phase) is None:
            raise ErreurService(tr("Phase inconnue : {phase}").format(phase=phase))
        etat.ajouter_commentaire(phase, texte)
    else:
        etat.ajouter_commentaire_etude(texte)
    ecrire_etat(etat)


# =============================================================================
# 5. Création, envoi, export (via hub_actions)
# =============================================================================

def nouveau_projet(nom: str, config: Configuration) -> Path:
    """Crée un projet sous la première racine."""
    return creer_projet(nom, config)


def nouvelle_etude(nom: str, dossier_projet: str | Path, config: Configuration) -> Path:
    """Crée une étude (squelette de sous-dossiers du .ini) dans un projet."""
    return creer_etude(nom, verifier_chemin(dossier_projet, config, dossier=True), config)


def sous_dossier_envoi(nom: str, reglages: ReglagesServeur) -> str:
    """Sous-dossier de rangement d'un fichier envoyé, selon son extension."""
    extension = Path(nom).suffix.lower()
    for extensions, sous in reglages.rangement:
        if extension in extensions:
            return sous
    return ""


class Reception:
    """Réception d'un fichier envoyé par le navigateur (S3).

    Usage :
        with Reception(nom, reglages) as reception:
            for morceau in flux:
                reception.ecrire(morceau)      # lève au-delà du plafond
            chemin = reception.ranger(dossier_etude, config)

    Le fichier est reçu dans un dossier temporaire HORS des études, sous son
    vrai nom (importer_fichier garde le nom de la source), puis importé. Le
    dossier temporaire est supprimé à la sortie du bloc, quoi qu'il arrive.
    """

    def __init__(self, nom: str, reglages: ReglagesServeur) -> None:
        # Un navigateur sous Windows peut envoyer « C:\\...\\piece.stp ».
        nom = (nom or "").replace("\\", "/").rsplit("/", 1)[-1]
        try:
            self.nom = valider_nom(nom)
        except ErreurAction as erreur:
            raise ErreurService(str(erreur)) from None
        self.reglages = reglages
        self.recus = 0
        self._dossier: Path | None = None
        self._flux = None

    def __enter__(self) -> "Reception":
        self._dossier = Path(tempfile.mkdtemp(prefix="simulhub_envoi_"))
        self._flux = open(self._dossier / self.nom, "wb")
        return self

    def ecrire(self, morceau: bytes) -> None:
        """Ajoute un morceau ; lève ErreurService au-delà du plafond."""
        self.recus += len(morceau)
        if self.recus > self.reglages.taille_max_envoi:
            raise ErreurService(
                tr("{nom} dépasse la taille maximale d'envoi ({taille}, [serveur] taille_max_envoi).")
                .format(nom=self.nom, taille=taille_lisible(self.reglages.taille_max_envoi)))
        self._flux.write(morceau)

    def ranger(self, dossier_etude: str | Path, config: Configuration) -> Path:
        """Importe le fichier reçu dans l'étude (A2 : jamais d'écrasement)."""
        self._flux.close()
        etude = verifier_chemin(dossier_etude, config, dossier=True)
        sous = sous_dossier_envoi(self.nom, self.reglages)
        if sous and not (etude / sous).is_dir():
            sous = ""   # importer_fichier ne crée pas de dossier : racine de l'étude
        try:
            return importer_fichier(self._dossier / self.nom, etude, config, sous)
        except ErreurAction as erreur:
            raise ErreurService(str(erreur)) from None

    def __exit__(self, *exc) -> None:
        if self._flux is not None and not self._flux.closed:
            self._flux.close()
        if self._dossier is not None:
            shutil.rmtree(self._dossier, ignore_errors=True)


def exporter(dossier_etude: str | Path, config: Configuration,
             reglages: ReglagesServeur) -> Path:
    """Range une étude entière dans un zip du dossier d'exports (hors études)."""
    etude = verifier_chemin(dossier_etude, config, dossier=True)
    reglages.dossier_exports.mkdir(parents=True, exist_ok=True)
    destination = reglages.dossier_exports / (
        f"{etude.parent.name}_{etude.name}_{datetime.now():%Y%m%d_%H%M%S}.zip")
    chemin, _ = exporter_etude(etude, destination)
    return chemin


def verifier_export(chemin: str | Path, reglages: ReglagesServeur) -> Path:
    """Contrôle qu'un chemin de téléchargement désigne un zip d'export (S2)."""
    resolu = Path(str(chemin)).resolve()
    try:
        resolu.relative_to(reglages.dossier_exports.resolve())
    except ValueError:
        raise ErreurService(tr("Ce fichier n'est pas un export.")) from None
    if not resolu.is_file():
        raise ErreurService(tr("Export introuvable."))
    return resolu


# =============================================================================
# 6. Échange avec les outils interactifs (hub_echange, côté SimulHub)
# =============================================================================

def demander_ouverture(outil: str, fichier: str | Path, config: Configuration,
                       reglages: ReglagesServeur) -> str:
    """Dépose une demande d'ouverture pour un outil de la boîte aux lettres."""
    resolu = verifier_chemin(fichier, config)
    racine = next(Path(r) for r in config.racines
                  if resolu.is_relative_to(Path(r).resolve()))
    try:
        return hub_echange.deposer_demande(reglages.dossier_echange, outil, resolu, racine,
                                           reglages.extensions.get(outil, ()))
    except hub_echange.ErreurEchange as erreur:
        raise ErreurService(str(erreur)) from None


def adresse_lien(action: hub_echange.Action, fichier: str, reglages: ReglagesServeur,
                 hote: str) -> str:
    """Adresse à ouvrir pour une action « lien: »."""
    try:
        return hub_echange.adresse_du_lien(action.cible, fichier, reglages.adresses, hote)
    except hub_echange.ErreurEchange as erreur:
        raise ErreurService(str(erreur)) from None


# =============================================================================
# 7. Calculs (via hub_travaux) et préférences (via hub_reglages)
# =============================================================================

# Préférences du bureau qui ont un sens sur le serveur (hub_reglages.DEFAUTS).
PREFERENCES_SERVEUR = ("etudes_simultanees", "conversions_paralleles",
                       "conversion_automatique", "lignes_max_sortie", "outil_par_phase",
                       "langue")


def creer_gestionnaire(config: Configuration, reglages: ReglagesServeur, preferences):
    """Gestionnaire de travaux réglé par les préférences, journal hors études."""
    from coeur.hub_travaux import GestionnaireTravaux
    reglages.journal_travaux.parent.mkdir(parents=True, exist_ok=True)
    return GestionnaireTravaux(
        config,
        etudes_simultanees=preferences.get("etudes_simultanees"),
        conversions_paralleles=preferences.get("conversions_paralleles"),
        lignes_max=preferences.get("lignes_max_sortie"),
        enchainement_auto=preferences.get("conversion_automatique"),
        choix_outils=preferences.get("outil_par_phase"),
        journal=reglages.journal_travaux,
    )


def appliquer_preferences(gestionnaire, preferences, valeurs: dict) -> None:
    """Enregistre les préférences modifiées et les applique au gestionnaire.

    Les travaux en cours gardent leurs réglages ; les suivants prennent les
    nouveaux.

    Raises:
        ErreurService : clé inconnue ou valeur de mauvais type.
    """
    from coeur.hub_reglages import ErreurReglages
    try:
        for cle, valeur in valeurs.items():
            if cle not in PREFERENCES_SERVEUR:
                raise ErreurService(tr("Préférence non modifiable ici : {cle}").format(cle=cle))
            preferences.definir(cle, valeur)
        preferences.enregistrer()
    except ErreurReglages as erreur:
        raise ErreurService(str(erreur)) from None
    gestionnaire.etudes_simultanees = preferences.get("etudes_simultanees")
    gestionnaire.conversions_paralleles = preferences.get("conversions_paralleles")
    gestionnaire.lignes_max = preferences.get("lignes_max_sortie")
    gestionnaire.enchainement_auto = preferences.get("conversion_automatique")
    gestionnaire.choix_outils = dict(preferences.get("outil_par_phase"))


def lancer_phase(gestionnaire, config: Configuration, dossier_etude: str | Path,
                 phase: str, confirme: bool = False) -> tuple[str, list[str]]:
    """Lance une phase sur ses entrées, après contrôle des écrasements (Q7).

    Returns:
        ("menaces", fichiers) si des sorties existantes seraient remplacées et
        que `confirme` est faux : rien n'est lancé, l'interface demande ;
        ("lance", []) sinon.

    Raises:
        ErreurService : étude introuvable, phase inconnue, étude occupée,
            plafond atteint, aucune entrée, outil absent...
    """
    from coeur.hub_travaux import ErreurTravaux
    chemin = verifier_chemin(dossier_etude, config, dossier=True)
    objet_phase = config.phase(phase)
    if objet_phase is None:
        raise ErreurService(tr("Phase inconnue : {phase}").format(phase=phase))
    projets, _ = scanner(config)
    etude = trouver_etude(projets, chemin)
    if etude is None:
        raise ErreurService(tr("{chemin} n'est pas une étude.").format(chemin=chemin))
    contenu = etude.contenu_par_phase(config).get(phase, ContenuPhase())
    try:
        if not confirme:
            menaces = gestionnaire.menaces(chemin, objet_phase, contenu) if contenu.entrees else []
            if menaces:
                return "menaces", menaces
        gestionnaire.lancer(chemin, f"{etude.nom_projet} / {etude.nom}", objet_phase, contenu,
                            ecrasement_confirme=confirme)
    except ErreurTravaux as erreur:
        raise ErreurService(str(erreur)) from None
    return "lance", []


# Libellés français (langue source) ; affichage par libelle_travail().
LIBELLES_TRAVAIL = {"en_cours": marquer("en cours"), "termine": marquer("terminé"),
                    "echec": marquer("échec"), "arrete": marquer("arrêté"),
                    "interrompu": marquer("interrompu (serveur redémarré)")}


def libelle_travail(statut: str) -> str:
    """Libellé affiché de l'état d'un travail, traduit ; inconnu : tel quel."""
    libelle = LIBELLES_TRAVAIL.get(statut)
    return tr(libelle) if libelle else statut   # LG8-ok : valeurs marquées par marquer()


def decrire_travail(etat, lignes: int = 300) -> dict:
    """Instantané d'un travail en données simples, sortie limitée aux
    `lignes` dernières lignes (le navigateur n'a pas à recevoir 5000 lignes
    chaque seconde)."""
    if etat is None:
        return {}
    minutes, secondes = divmod(int(etat.duree), 60)
    heures, minutes = divmod(minutes, 60)
    return {
        "identifiant": etat.identifiant,
        "nom_etude": etat.nom_etude,
        "phase": etat.phase,
        "libelle": etat.libelle,
        "statut": etat.statut,
        "libelle_statut": libelle_travail(etat.statut),
        "faits": etat.faits,
        "total": etat.total,
        "fils": etat.fils,
        "duree": f"{heures}:{minutes:02d}:{secondes:02d}",
        "derniere_ligne": etat.derniere_ligne,
        "sortie": "\n".join(etat.lignes[-lignes:]),
        "code": etat.code,
        "message": etat.message,
        "explication": etat.explication,
        "propositions": list(etat.propositions),
    }
