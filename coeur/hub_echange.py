# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_echange.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-16 : messages affichés traduisibles par tr() (coeur.hub_langue)) ; 1.0 (2026-12-14) — version serveur, lot 4
================================================================================

ROLE DU MODULE
--------------
Deux services, tous deux propres à SimulHub SERVEUR, sans Qt et sans lancer
aucun processus (le lancement, quand il y en a un, est fait par l'appelant) :

1. Interpréter la « commande » d'un outil du hub_config_serveur.ini. Sur le
   serveur, un outil interactif (PrePoMax, ParaView, RadEdit...) ne tourne pas
   dans le conteneur simulhub. Sa commande est alors une ACTION de l'appli
   web, reconnue par un préfixe :
       echange:<outil>   déposer une demande d'ouverture dans la boîte aux
                         lettres de cet outil (PrePoMax, diffusé sous Wine) ;
       lien:<adresse>    ouvrir une page ; {fichier} y est remplacé par le
                         chemin du fichier, « @nom » en tête par l'adresse
                         déclarée dans [serveur] adresse_<nom> ;
       telecharger       proposer le fichier au téléchargement.
   Tout le reste est une vraie commande, lancée par hub_outils / hub_travaux.

2. La boîte aux lettres sur disque (conception_serveur.md, section 5bis).
   SimulHub ne peut pas lancer un logiciel qui vit dans un autre conteneur, et
   lui donner l'accès à Docker reviendrait à lui donner les droits root du
   serveur. Il dépose donc une demande dans un volume partagé ; un veilleur,
   dans le conteneur de l'outil, la lit, lance le logiciel et répond :

       /echange/<outil>/demandes/<horodatage>_<id>.json   déposé par SimulHub
       /echange/<outil>/reponses/<id>.json                déposé par le veilleur
       /echange/<outil>/rejetees/<nom d'origine>          demandes illisibles

   Les fonctions côté SimulHub (deposer_demande, lire_reponse, retirer_demande)
   et côté veilleur (demandes_en_attente, traiter_demande) sont toutes ici :
   le format n'est écrit qu'à un seul endroit. Le veilleur (veilleur_outil.py)
   ne fait que la boucle et le lancement du processus.

PLACE DANS L'ARCHITECTURE
-------------------------
Feuille : n'importe que la bibliothèque standard (et, depuis 1.1,
coeur.hub_langue, feuille elle aussi, copiée avec lui dans l'image
prepomax). Utilisé par hub_web (côté SimulHub) et par outils/veilleur/veilleur_outil.py (côté outil, dans un
autre conteneur, où le reste de SimulHub n'est pas installé : d'où l'absence
de toute dépendance vers hub_core).

INVARIANTS
----------
X1  Ce module n'écrit QUE sous le dossier d'échange (/echange), jamais dans
    une étude. Toute écriture est atomique (fichier temporaire puis
    os.replace) : le lecteur ne voit jamais un fichier à moitié écrit.
X2  Une demande ne désigne qu'un fichier EXISTANT sous la racine des études,
    APRES résolution du chemin (pas de « .. », pas de lien qui sort).
    Contrôlé deux fois : au dépôt par SimulHub, à la lecture par le veilleur.
X3  La demande ne contient qu'un chemin. Le veilleur ne lance que la commande
    déclarée pour son outil ; tout autre champ de la demande est ignoré.
X4  Toute demande reçoit une réponse, y compris un refus. Une demande
    illisible est déplacée dans rejetees/ et reçoit un refus si son
    identifiant est lisible dans son nom ; elle n'est jamais supprimée en
    silence.
X5  Ouvrir un fichier ne ferme jamais une fenêtre déjà ouverte : le veilleur
    démarre une nouvelle instance à chaque demande (fait dans
    veilleur_outil.py ; rappelé ici car le format n'a pas de champ « réutiliser »).
X6  Une commande d'outil est classée par son PREFIXE seul (echange:, lien:,
    telecharger) ; tout le reste est une vraie commande. Un préfixe connu mal
    formé (outil vide, adresse vide) est une erreur, jamais une commande.
================================================================================
"""

from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Callable
from urllib.parse import quote

from coeur.hub_langue import tr

__version__ = "1.1"

FORMAT_ECHANGE = 1

ACTION_ECHANGE = "echange"
ACTION_LIEN = "lien"
ACTION_TELECHARGER = "telecharger"
ACTION_COMMANDE = "commande"
GENRES_ACTION = (ACTION_ECHANGE, ACTION_LIEN, ACTION_TELECHARGER, ACTION_COMMANDE)

STATUT_OUVERT = "ouvert"
STATUT_REFUSE = "refuse"

DOSSIER_DEMANDES = "demandes"
DOSSIER_REPONSES = "reponses"
DOSSIER_REJETEES = "rejetees"

# Un nom d'outil sert de nom de dossier sous /echange : on le restreint à ce
# qui ne peut jamais sortir de ce dossier.
_NOM_OUTIL = re.compile(r"[a-z0-9_]+")
# Identifiant de demande : hexadécimal produit par secrets.token_hex.
_IDENTIFIANT = re.compile(r"[0-9a-f]{8,64}")
# Nom d'un fichier de demande : <horodatage>_<id>.json
_NOM_DEMANDE = re.compile(r"(\d{8}T\d{6}\d*)_([0-9a-f]{8,64})\.json")


class ErreurEchange(Exception):
    """Demande impossible : outil mal nommé, fichier hors racine, etc.

    Le message est destiné à l'utilisateur, en français.
    """


# =============================================================================
# 1. Interprétation des commandes d'outils (X6)
# =============================================================================

@dataclass(frozen=True)
class Action:
    """Ce que l'appli web doit faire pour un outil.

    Attributs :
        genre : une des valeurs de GENRES_ACTION.
        cible : nom de l'outil (echange), gabarit d'adresse (lien),
                commande complète (commande), vide (telecharger).
    """
    genre: str
    cible: str = ""


def action_de_commande(commande: str) -> Action:
    """Classe la commande d'un outil du .ini serveur (X6).

    Args:
        commande : valeur brute de la clé `commande` de [outil:...].

    Returns:
        L'action correspondante.

    Raises:
        ErreurEchange : préfixe connu mais mal formé (« echange: » sans outil
            valide, « lien: » sans adresse). Le signaler vaut mieux que le
            lancer comme une commande, qui échouerait plus loin et plus mal.
    """
    texte = (commande or "").strip()
    if texte == ACTION_TELECHARGER:
        return Action(ACTION_TELECHARGER)
    if texte.startswith(ACTION_ECHANGE + ":"):
        outil = texte[len(ACTION_ECHANGE) + 1:].strip()
        if not _NOM_OUTIL.fullmatch(outil):
            raise ErreurEchange(
                tr("« {texte} » : après « echange: » il faut un nom d'outil en "
                   "minuscules, chiffres ou « _ » (par exemple echange:prepomax).").format(texte=texte)
            )
        return Action(ACTION_ECHANGE, outil)
    if texte.startswith(ACTION_LIEN + ":"):
        adresse = texte[len(ACTION_LIEN) + 1:].strip()
        if not adresse:
            raise ErreurEchange(tr("« {texte} » : adresse vide après « lien: ».").format(texte=texte))
        return Action(ACTION_LIEN, adresse)
    return Action(ACTION_COMMANDE, texte)


def adresse_du_lien(gabarit: str, fichier: str, adresses: dict[str, str] | None = None,
                    hote: str = "") -> str:
    """Construit l'adresse d'une action « lien: ».

    Args:
        gabarit  : adresse du .ini, par exemple « /vue3d?fichier={fichier} »
                   ou « @radedit/?fichier={fichier} ».
        fichier  : chemin du fichier, inséré encodé pour une URL.
        adresses : adresses déclarées dans [serveur] (clé sans le préfixe
                   « adresse_ ») ; « @nom » en tête du gabarit est remplacé
                   par adresses[nom].
        hote     : nom d'hôte vu par le navigateur, remplace {hote}.

    Raises:
        ErreurEchange : « @nom » inconnu.
    """
    adresse = gabarit
    if adresse.startswith("@"):
        nom, _, reste = adresse[1:].partition("/")
        if not adresses or nom not in adresses:
            raise ErreurEchange(
                tr("Adresse « @{nom} » inconnue : déclarez adresse_{nom} dans [serveur].").format(nom=nom)
            )
        adresse = adresses[nom].rstrip("/") + "/" + reste
    adresse = adresse.replace("{fichier}", quote(fichier, safe="/"))
    return adresse.replace("{hote}", hote)


# =============================================================================
# 2. Contrôles de chemin (X2)
# =============================================================================

def verifier_sous_racine(chemin: str | Path, racine: str | Path) -> Path:
    """Vérifie qu'un chemin désigne un fichier existant sous la racine (X2).

    La résolution est faite AVANT la comparaison : « /etudes/../etc/passwd »
    et un lien symbolique qui sort de /etudes sont refusés.

    Returns:
        Le chemin résolu.

    Raises:
        ErreurEchange : chemin relatif, hors racine, ou fichier absent.
    """
    brut = Path(chemin)
    if not brut.is_absolute():
        raise ErreurEchange(tr("Chemin relatif refusé : {chemin}").format(chemin=chemin))
    racine_resolue = Path(racine).resolve()
    resolu = brut.resolve()
    try:
        resolu.relative_to(racine_resolue)
    except ValueError:
        raise ErreurEchange(tr("{chemin} n'est pas sous {racine}.").format(chemin=chemin, racine=racine)) from None
    if not resolu.is_file():
        raise ErreurEchange(tr("Fichier introuvable : {chemin}").format(chemin=chemin))
    return resolu


def chemin_wine(chemin: str | Path, racine: str | Path = "/etudes",
                lecteur: str = "E:") -> str:
    """Traduit un chemin Linux sous la racine en chemin Wine.

    Le conteneur PrePoMax relie le lecteur E: de Wine à /etudes
    (lancer_prepomax.sh). « /etudes/a/b.pmx » devient « E:\\a\\b.pmx ».

    Raises:
        ErreurEchange : chemin hors de la racine.
    """
    try:
        relatif = PurePosixPath(chemin).relative_to(PurePosixPath(racine))
    except ValueError:
        raise ErreurEchange(tr("{chemin} n'est pas sous {racine}.").format(chemin=chemin, racine=racine)) from None
    return str(PureWindowsPath(lecteur + "\\", *relatif.parts))


# =============================================================================
# 3. Écritures atomiques (X1)
# =============================================================================

def _dossier_outil(dossier_echange: str | Path, outil: str) -> Path:
    if not _NOM_OUTIL.fullmatch(outil or ""):
        raise ErreurEchange(tr("Nom d'outil invalide : « {outil} ».").format(outil=outil))
    return Path(dossier_echange) / outil


def _ecrire_json_atomique(destination: Path, donnees: dict) -> None:
    """X1 : temporaire dans le même dossier, puis os.replace (atomique)."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    provisoire = destination.with_name("." + destination.name + ".tmp")
    provisoire.write_text(json.dumps(donnees, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(provisoire, destination)


def _horodatage() -> str:
    # Microsecondes comprises : deux demandes dans la même seconde restent
    # triées dans l'ordre de dépôt.
    return datetime.now().strftime("%Y%m%dT%H%M%S%f")


# =============================================================================
# 4. Côté SimulHub
# =============================================================================

def deposer_demande(dossier_echange: str | Path, outil: str, fichier: str | Path,
                    racine_etudes: str | Path,
                    extensions: tuple[str, ...] = ()) -> str:
    """Dépose une demande d'ouverture (X1, X2).

    Args:
        dossier_echange : racine de la boîte aux lettres (/echange).
        outil           : nom de l'outil (dossier sous /echange).
        fichier         : fichier à ouvrir, sous racine_etudes.
        racine_etudes   : racine des études (/etudes).
        extensions      : extensions acceptées (« .pmx »...), vide = toutes.

    Returns:
        L'identifiant de la demande, à passer à lire_reponse.

    Raises:
        ErreurEchange : outil invalide, fichier hors racine ou absent,
            extension refusée.
    """
    dossier = _dossier_outil(dossier_echange, outil)
    resolu = verifier_sous_racine(fichier, racine_etudes)
    if extensions and resolu.suffix.lower() not in {e.lower() for e in extensions}:
        raise ErreurEchange(
            tr("{outil} n'ouvre pas les fichiers {extension} "
               "(acceptés : {liste}).").format(
                outil=outil, extension=resolu.suffix or tr("sans extension"),
                liste=", ".join(extensions))
        )
    identifiant = secrets.token_hex(8)
    _ecrire_json_atomique(
        dossier / DOSSIER_DEMANDES / f"{_horodatage()}_{identifiant}.json",
        {"version": FORMAT_ECHANGE, "id": identifiant, "fichier": str(resolu),
         "cree": datetime.now().isoformat(timespec="seconds")},
    )
    return identifiant


@dataclass(frozen=True)
class Reponse:
    """Réponse du veilleur à une demande."""
    identifiant: str
    statut: str          # STATUT_OUVERT ou STATUT_REFUSE
    message: str = ""


def lire_reponse(dossier_echange: str | Path, outil: str, identifiant: str) -> Reponse | None:
    """Lit la réponse à une demande, et la retire de la boîte si elle est là.

    Returns:
        None tant que le veilleur n'a pas répondu. Une réponse illisible est
        rendue comme un refus qui le dit (jamais de silence, X4).
    """
    if not _IDENTIFIANT.fullmatch(identifiant or ""):
        raise ErreurEchange(tr("Identifiant de demande invalide : « {identifiant} ».").format(identifiant=identifiant))
    chemin = _dossier_outil(dossier_echange, outil) / DOSSIER_REPONSES / f"{identifiant}.json"
    if not chemin.is_file():
        return None
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
        statut = donnees["statut"]
        if statut not in (STATUT_OUVERT, STATUT_REFUSE):
            raise ValueError(statut)
        reponse = Reponse(identifiant, statut, str(donnees.get("message", "")))
    except (OSError, ValueError, KeyError, TypeError) as erreur:
        reponse = Reponse(identifiant, STATUT_REFUSE, tr("Réponse illisible de {outil} ({erreur}).").format(outil=outil, erreur=erreur))
    try:
        chemin.unlink()
    except OSError:
        pass
    return reponse


def retirer_demande(dossier_echange: str | Path, outil: str, identifiant: str) -> bool:
    """Retire une demande pas encore prise par le veilleur.

    Sert quand l'outil ne répond pas dans le délai : sans cela, la demande
    attendrait le prochain démarrage de l'outil et ouvrirait une fenêtre que
    plus personne n'attend.

    Returns:
        Vrai si une demande a été retirée.
    """
    if not _IDENTIFIANT.fullmatch(identifiant or ""):
        return False
    retiree = False
    for chemin in (_dossier_outil(dossier_echange, outil) / DOSSIER_DEMANDES).glob(
            f"*_{identifiant}.json"):
        try:
            chemin.unlink()
            retiree = True
        except OSError:
            pass
    return retiree


# =============================================================================
# 5. Côté veilleur (dans le conteneur de l'outil)
# =============================================================================

def demandes_en_attente(dossier_echange: str | Path, outil: str) -> list[Path]:
    """Demandes déposées, de la plus ancienne à la plus récente.

    Les fichiers temporaires (commençant par « . ») ne sont jamais rendus.
    """
    dossier = _dossier_outil(dossier_echange, outil) / DOSSIER_DEMANDES
    if not dossier.is_dir():
        return []
    return sorted(p for p in dossier.iterdir()
                  if p.is_file() and not p.name.startswith("."))


def _repondre(dossier: Path, identifiant: str, statut: str, message: str) -> None:
    _ecrire_json_atomique(
        dossier / DOSSIER_REPONSES / f"{identifiant}.json",
        {"version": FORMAT_ECHANGE, "id": identifiant, "statut": statut,
         "message": message, "repondu": datetime.now().isoformat(timespec="seconds")},
    )


def _rejeter(demande: Path, dossier: Path) -> None:
    """X4 : une demande illisible est mise de côté, jamais effacée."""
    destination = dossier / DOSSIER_REJETEES
    destination.mkdir(parents=True, exist_ok=True)
    cible = destination / demande.name
    if cible.exists():
        cible = destination / f"{demande.stem}_{int(time.time() * 1000)}{demande.suffix}"
    shutil.move(str(demande), str(cible))


def traiter_demande(demande: Path, dossier_echange: str | Path, outil: str,
                    racine_etudes: str | Path,
                    lancer: Callable[[Path], None],
                    extensions: tuple[str, ...] = ()) -> Reponse | None:
    """Traite une demande : contrôle, lancement, réponse (X2, X3, X4).

    Args:
        demande  : fichier de demande (rendu par demandes_en_attente).
        lancer   : fonction qui démarre UNE NOUVELLE instance du logiciel sur
                   le fichier résolu (X5). Elle lève une exception en cas
                   d'échec ; son message est transmis dans la réponse.
        extensions : extensions acceptées, vide = toutes.

    Returns:
        La réponse écrite, ou None si la demande était illisible ET sans
        identifiant lisible dans son nom (elle est alors seulement mise dans
        rejetees/ : il n'y a personne à qui répondre).
    """
    dossier = _dossier_outil(dossier_echange, outil)
    correspondance = _NOM_DEMANDE.fullmatch(demande.name)
    identifiant_du_nom = correspondance.group(2) if correspondance else None

    try:
        donnees = json.loads(demande.read_text(encoding="utf-8"))
        if not isinstance(donnees, dict) or donnees.get("version") != FORMAT_ECHANGE:
            raise ValueError(tr("format inconnu"))
        identifiant = str(donnees["id"])
        fichier = str(donnees["fichier"])
        if not _IDENTIFIANT.fullmatch(identifiant) or (
                identifiant_du_nom and identifiant != identifiant_du_nom):
            raise ValueError(tr("identifiant incohérent"))
    except (OSError, ValueError, KeyError, TypeError) as erreur:
        _rejeter(demande, dossier)
        if identifiant_du_nom is None:
            return None
        reponse = Reponse(identifiant_du_nom, STATUT_REFUSE, tr("Demande illisible ({erreur}).").format(erreur=erreur))
        _repondre(dossier, reponse.identifiant, reponse.statut, reponse.message)
        return reponse

    # La demande est lue : on la retire AVANT de lancer, pour qu'une erreur
    # dans le lancement ne la fasse pas traiter une seconde fois.
    try:
        demande.unlink()
    except OSError:
        pass

    try:
        resolu = verifier_sous_racine(fichier, racine_etudes)          # X2, 2e contrôle
        if extensions and resolu.suffix.lower() not in {e.lower() for e in extensions}:
            raise ErreurEchange(tr("Extension {extension} non acceptée par {outil}.").format(extension=resolu.suffix, outil=outil))
        lancer(resolu)                                                  # X3 : seul le chemin passe
        reponse = Reponse(identifiant, STATUT_OUVERT, tr("{fichier} ouvert dans {outil}.").format(fichier=resolu.name, outil=outil))
    except Exception as erreur:                                         # X4 : toujours répondre
        reponse = Reponse(identifiant, STATUT_REFUSE, str(erreur) or erreur.__class__.__name__)
    _repondre(dossier, reponse.identifiant, reponse.statut, reponse.message)
    return reponse
