# -*- coding: utf-8 -*-
"""
================================================================================
RadEdit — rad_session.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 0.1 (2026-12-14) — RadEdit web, premier pas (lot 7 du serveur)
================================================================================

ROLE DU MODULE
--------------
La logique de RadEdit web, sans interface : ouvrir un .rad désigné par une
adresse, en donner le sommaire (les lignes de mots-clés), l'enregistrer.
rad_web.py (trame) ne fait que l'affichage et appelle ce module ; il se
teste donc avec pytest, sans navigateur.

PLACE DANS L'ARCHITECTURE
-------------------------
Au-dessus de rad_fichier (seul à lire et écrire les .rad, F1–F6), au même
niveau que rad_gui pour le bureau. N'importe ni Qt ni trame. RadEdit reste
autonome : rien de SimulHub n'est importé (le contrôle de chemin est refait
ici, comme prévu par la conception du serveur, section 5bis).

INVARIANTS
----------
H1  Un fichier n'est ouvert que s'il est EXISTANT, SOUS la racine déclarée
    (après résolution : pas de « .. », pas de lien qui sort) et d'une
    extension acceptée. L'adresse vient du navigateur : elle n'est pas fiable.
H2  Toute écriture passe par rad_fichier.ecrire, donc par le contrôle de
    fidélité F6 et la sauvegarde F4. Ce module n'écrit jamais lui-même.
H3  Un fichier modifié sur le disque depuis son ouverture (inp2rad relancé,
    autre onglet...) n'est pas écrasé sans accord : l'enregistrement est
    refusé avec ErreurConflit, et l'interface demande. L'empreinte comparée
    est le contenu (SHA-256), pas la date : une date peut ne pas changer.
H4  Le sommaire est une liste de lignes commençant par « / », hors
    commentaires. Il ne dépend d'aucun catalogue .cfg : il marche même sans
    installation OpenRADIOSS. Calculé à l'ouverture et à l'enregistrement.
================================================================================
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from radcoeur import rad_fichier
from radcoeur.rad_fichier import Document, ErreurFichier

__version__ = "0.2"  # 0.2 (2026-12-18) : imports vers radcoeur, chantier R

EXTENSIONS_PAR_DEFAUT = (".rad",)
LONGUEUR_LIBELLE = 60


class ErreurSession(ErreurFichier):
    """Ouverture ou enregistrement refusé ; message pour l'utilisateur."""


class ErreurConflit(ErreurSession):
    """H3 : le fichier a changé sur le disque depuis son ouverture."""


def _empreinte(chemin: Path) -> str:
    try:
        return hashlib.sha256(chemin.read_bytes()).hexdigest()
    except OSError as erreur:
        raise ErreurSession(f"Lecture impossible : {erreur}") from erreur


def verifier_chemin(chemin: str | Path, racine: str | Path,
                    extensions: tuple[str, ...] = EXTENSIONS_PAR_DEFAUT) -> Path:
    """Rend le chemin résolu s'il respecte H1, sinon lève ErreurSession."""
    if not chemin:
        raise ErreurSession("Aucun fichier indiqué dans l'adresse (?fichier=...).")
    brut = Path(str(chemin))
    if not brut.is_absolute():
        raise ErreurSession(f"Chemin relatif refusé : {chemin}")
    resolu = brut.resolve()
    try:
        resolu.relative_to(Path(racine).resolve())
    except ValueError:
        raise ErreurSession(f"{chemin} n'est pas sous {racine}.") from None
    if not resolu.is_file():
        raise ErreurSession(f"Fichier introuvable : {chemin}")
    if extensions and resolu.suffix.lower() not in {e.lower() for e in extensions}:
        raise ErreurSession(
            f"RadEdit n'ouvre que les fichiers {', '.join(extensions)} ({resolu.name}).")
    return resolu


@dataclass
class Entree:
    """Une ligne du sommaire (H4)."""
    ligne: int          # numéro de ligne, à partir de 1
    mot_cle: str        # premier mot, par exemple « /PART/1 »
    libelle: str        # la ligne entière, raccourcie


def sommaire(texte: str) -> list[Entree]:
    """Lignes de mots-clés d'un deck (H4). Les commentaires « # » sont exclus."""
    entrees = []
    for numero, ligne in enumerate(texte.split("\n"), start=1):
        if ligne.startswith("/"):
            mot = ligne.split()[0] if ligne.split() else ligne
            libelle = ligne.rstrip()
            if len(libelle) > LONGUEUR_LIBELLE:
                libelle = libelle[:LONGUEUR_LIBELLE - 1] + "…"
            entrees.append(Entree(numero, mot, libelle))
    return entrees


@dataclass
class Session:
    """Un deck ouvert dans RadEdit web."""
    document: Document
    empreinte: str
    entrees: list[Entree] = field(default_factory=list)

    @property
    def chemin(self) -> Path:
        return Path(self.document.chemin)


def ouvrir(chemin: str | Path, racine: str | Path,
           extensions: tuple[str, ...] = EXTENSIONS_PAR_DEFAUT) -> Session:
    """Ouvre un deck (H1). Lève ErreurSession si refusé ou illisible."""
    resolu = verifier_chemin(chemin, racine, extensions)
    document = rad_fichier.lire(resolu)
    return Session(document, _empreinte(resolu), sommaire(document.texte))


def a_change_sur_le_disque(session: Session) -> bool:
    """Vrai si le fichier n'a plus le contenu lu à l'ouverture (H3)."""
    if not session.chemin.is_file():
        return True
    return _empreinte(session.chemin) != session.empreinte


def enregistrer(session: Session, texte: str, mode: str = rad_fichier.MODE_DOSSIER_CACHE,
                forcer: bool = False) -> Path | None:
    """Enregistre le texte (H2, H3). Rend le chemin de la sauvegarde, ou None.

    Raises:
        ErreurConflit : fichier changé sur le disque et `forcer` faux (H3).
        ErreurFichier : refus de F6 ou écriture impossible (message de
            rad_fichier, à montrer tel quel).
    """
    if not forcer and a_change_sur_le_disque(session):
        raise ErreurConflit(
            f"{session.chemin.name} a été modifié sur le disque depuis son ouverture "
            f"(par un autre outil ou un autre onglet). Rechargez-le, ou remplacez-le "
            f"par votre version en connaissance de cause.")
    sauvegarde = rad_fichier.ecrire(session.document, texte, mode)
    session.document.texte = rad_fichier.normaliser(texte)
    session.empreinte = _empreinte(session.chemin)
    session.entrees = sommaire(session.document.texte)
    return sauvegarde
