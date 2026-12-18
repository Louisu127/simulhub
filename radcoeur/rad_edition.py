"""
================================================================================
SimulHub — radcoeur/rad_edition.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 0.1 (2026-12-18, lot 6a : éditer le modèle depuis la page Modèle)
================================================================================

RÔLE DE CE MODULE
-----------------
Modifier un starter .rad ouvert dans la page Modèle de SimulHub, sans Qt :
  1. lister les pièces (/PART), matériaux (/MAT) et propriétés (/PROP) du
     fichier principal, avec ce qu'il faut pour réécrire un champ ;
  2. appliquer des CHANGEMENTS en attente (matériau ou propriété d'une
     pièce) au texte, et montrer l'aperçu ligne par ligne ;
  3. enregistrer par rad_fichier (F3, F4, F6), après avoir vérifié que le
     fichier n'a pas changé sur le disque depuis son ouverture ;
  4. tenir l'ORIGINAL dans `_inp2rad/` (choix de Louis du 2026-12-18) : la
     sortie d'inp2rad y est rangée, le .rad du dossier est la COPIE DE
     TRAVAIL, celle que le starter lit et que la page Modèle modifie.

Décision de Louis (2026-12-17) : aux lots 6 et 7, SimulHub écrit dans le
.rad, avec les garanties de rad_fichier. C'est la SEULE exception à la
lecture seule des dossiers d'études (docs/contexte_projet.md, section 7).

PAQUET
------
Module du paquet commun radcoeur/ (règles RC1–RC4 de radcoeur/__init__.py) :
bibliothèque standard seule, imports relatifs. Les messages sont en français,
comme ceux des autres modules du cœur.

PLACE DANS L'ARCHITECTURE
-------------------------
    rad_fichier.py      seul module qui lit et écrit un .rad (F1–F6)
    rad_edition.py  <-- CE MODULE : pièces, changements, aperçu, original
    vue3d/hub_maillage  géométrie (lecture seule, MA1), pour la vue 3D
    bureau/hub_gui_modele  page Modèle : panneau Pièce, modifications en
                        attente, boîte d'enregistrement

INVARIANTS
----------
  ED1 UN CHANGEMENT = UN CHAMP. Changer le matériau d'une pièce réécrit les
      colonnes 11 à 20 de la ligne de données de sa /PART (la propriété : les
      colonnes 1 à 10), valeur alignée à droite sur 10 caractères. Le reste
      de la ligne et tout le reste du fichier sont inchangés (D1 de rad_deck).
  ED2 FICHIER PRINCIPAL SEULEMENT. Seules les cartes écrites dans le fichier
      ouvert sont listées et modifiables ; un `#include` n'est jamais suivi
      ni écrit. Une pièce dont la ligne ne se lit pas en colonnes de 10 est
      listée NON MODIFIABLE, avec la raison.
  ED3 RIEN N'EST DEVINÉ : un nouveau matériau (une nouvelle propriété) doit
      être une carte /MAT (/PROP) du fichier principal. Sinon, refus nommé.
  ED4 REFUS SI LE FICHIER A CHANGÉ. L'empreinte SHA-256 des octets lus à
      l'ouverture est comparée à celle du fichier au moment d'enregistrer ;
      si elles diffèrent (RadEdit, autre page, reconversion), rien n'est
      écrit (ErreurConflit), et l'interface propose de recharger.
  ED5 ÉCRITURE PAR rad_fichier SEULEMENT (RC4) : sauvegarde de l'état
      précédent dans `_radedit/` (une génération, F4), écriture atomique
      (F3), contrôle de fidélité (F6).
  ED6 L'ORIGINAL N'EST JAMAIS MODIFIÉ ICI. `_inp2rad/<nom>` est écrit par
      lancer_inp2rad (sortie de la conversion) ; ce module ne fait que l'y
      COPIER une fois, avant le premier enregistrement, s'il n'existe pas
      encore (le fichier tel qu'il était avant toute modification par
      SimulHub). « Reprendre l'original » recopie l'original sur la copie de
      travail, par rad_fichier (donc avec sauvegarde).
  ED7 Le nom du dossier de l'original (`DOSSIER_ORIGINAL`) est aussi écrit
      dans outils/inp2rad/lancer_inp2rad.py, qui ne dépend pas de radcoeur :
      un test vérifie qu'ils restent égaux.

================================================================================
"""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import rad_fichier
from .rad_cartes import ErreurRadEdit

__version__ = "0.1"

LARGEUR = 10                         # ED1 : champs entiers de /PART
COLONNE = {"propriete": 0, "materiau": 1}
DOSSIER_ORIGINAL = "_inp2rad"        # ED6, ED7

# États de la copie de travail par rapport à l'original (etat_copie).
SANS_ORIGINAL = "sans_original"
IDENTIQUE = "identique"
MODIFIEE = "modifiee"
CONVERSION_PLUS_RECENTE = "conversion_plus_recente"


class ErreurEdition(ErreurRadEdit):
    """Changement impossible (pièce, carte ou valeur), message présentable."""


class ErreurConflit(ErreurEdition):
    """Le fichier a changé sur le disque depuis son ouverture (ED4)."""


# =============================================================================
# Données
# =============================================================================

@dataclass
class CarteNommee:
    """/MAT ou /PROP du fichier principal : identifiant, type et titre."""

    identifiant: int
    genre: str                       # loi (ELAST, LAW2...) ou type (SOLID...)
    titre: str
    ligne: int                       # rang (0) de la ligne du mot-clé

    def libelle(self) -> str:
        """« 2 · ELAST · S235 », pour une liste de choix."""
        return " · ".join(p for p in (str(self.identifiant), self.genre, self.titre) if p)


@dataclass
class PieceRad:
    """/PART du fichier principal (ED1, ED2)."""

    numero: int
    titre: str
    ligne_mot_cle: int
    ligne_donnees: int | None        # rang (0) de la ligne prop / mat / subset
    propriete: int | None = None
    materiau: int | None = None
    raison: str = ""                 # non vide : pièce non modifiable

    @property
    def modifiable(self) -> bool:
        return self.ligne_donnees is not None and not self.raison


@dataclass(frozen=True)
class Changement:
    """Nouveau matériau ou nouvelle propriété d'une pièce, en attente."""

    piece: int
    champ: str                       # "materiau" ou "propriete"
    nouveau: int


# =============================================================================
# Lecture des cartes du fichier principal (ED2)
# =============================================================================

def _segments(ligne: str) -> list[str]:
    return [s for s in ligne.strip().split("/") if s]


def _identifiant(segments: list[str]) -> int | None:
    """Premier segment entièrement numérique après le mot-clé (le second est
    l'identifiant d'unité, ignoré)."""
    for segment in segments[1:]:
        texte = segment.strip()
        if texte.isdigit():
            return int(texte)
    return None


def _genre(segments: list[str]) -> str:
    """Loi d'un /MAT ou type d'un /PROP : le segment qui suit le mot-clé."""
    if len(segments) > 1 and not segments[1].strip().isdigit():
        return segments[1].strip()
    return ""


def _lignes_utiles(lignes: list[str], debut: int) -> list[int]:
    """Rangs des lignes de la carte qui commence à `debut`, hors commentaires,
    jusqu'au mot-clé suivant."""
    rangs = []
    for rang in range(debut + 1, len(lignes)):
        texte = lignes[rang]
        if texte.startswith("/"):
            break
        if texte.startswith("#"):
            continue
        rangs.append(rang)
    return rangs


def lire_champs(ligne: str) -> tuple[int | None, int | None, str]:
    """(propriété, matériau, raison) lus dans une ligne de /PART (ED1).

    Cas limite : une ligne écrite en format libre (séparée par des espaces
    hors des colonnes, ou des virgules) n'est pas modifiable sans risque de
    tout décaler ; elle est signalée, jamais réécrite.
    """
    valeurs = []
    for colonne in (0, 1):
        brut = ligne[colonne * LARGEUR:(colonne + 1) * LARGEUR]
        texte = brut.strip()
        if "," in ligne[:2 * LARGEUR]:
            return None, None, "ligne en format libre (virgules)"
        if not texte:
            valeurs.append(0)
            continue
        if not texte.lstrip("-").isdigit():
            return None, None, "ligne non lisible en colonnes de 10"
        valeurs.append(int(texte))
    return valeurs[0], valeurs[1], ""


@dataclass
class ModeleEditable:
    """Un starter .rad ouvert pour modification (ED1 à ED5)."""

    chemin: Path
    document: rad_fichier.Document
    empreinte: str
    pieces: dict[int, PieceRad] = field(default_factory=dict)
    materiaux: dict[int, CarteNommee] = field(default_factory=dict)
    proprietes: dict[int, CarteNommee] = field(default_factory=dict)

    # --- ouverture ----------------------------------------------------------

    @classmethod
    def ouvrir(cls, chemin: str | Path) -> "ModeleEditable":
        """Lit le fichier et relève pièces, matériaux, propriétés (ED2).

        Raises:
            rad_fichier.ErreurFichier : fichier illisible.
        """
        chemin = Path(chemin)
        document = rad_fichier.lire(chemin)
        modele = cls(chemin=chemin, document=document, empreinte=empreinte_fichier(chemin))
        modele._relever()
        return modele

    def _relever(self) -> None:
        lignes = self.document.texte.split("\n")
        for rang, texte in enumerate(lignes):
            if not texte.startswith("/"):
                continue
            segments = _segments(texte)
            if not segments:
                continue
            mot = segments[0].strip().upper()
            if mot == "END":
                break                                    # comme le starter
            if mot not in ("PART", "MAT", "PROP"):
                continue
            identifiant = _identifiant(segments)
            if identifiant is None:
                continue
            utiles = _lignes_utiles(lignes, rang)
            titre = lignes[utiles[0]].strip() if utiles else ""
            if mot == "MAT":
                self.materiaux[identifiant] = CarteNommee(identifiant, _genre(segments), titre, rang)
            elif mot == "PROP":
                self.proprietes[identifiant] = CarteNommee(identifiant, _genre(segments), titre, rang)
            else:
                self._relever_piece(identifiant, titre, rang, utiles, lignes)

    def _relever_piece(self, numero, titre, rang, utiles, lignes) -> None:
        if len(utiles) < 2:
            self.pieces[numero] = PieceRad(numero, titre, rang, None,
                                           raison="ligne prop / mat absente")
            return
        donnees = utiles[1]
        propriete, materiau, raison = lire_champs(lignes[donnees])
        self.pieces[numero] = PieceRad(numero, titre, rang, donnees, propriete, materiau, raison)

    # --- changements ---------------------------------------------------------

    def valeur_actuelle(self, piece: int, champ: str) -> int | None:
        """Valeur lue dans le fichier, avant tout changement."""
        trouvee = self.pieces.get(piece)
        if trouvee is None:
            return None
        return trouvee.materiau if champ == "materiau" else trouvee.propriete

    def verifier(self, changement: Changement) -> None:
        """Lève ErreurEdition si le changement ne peut pas être appliqué (ED2, ED3)."""
        piece = self.pieces.get(changement.piece)
        if piece is None:
            raise ErreurEdition(f"La pièce {changement.piece} n'est pas dans le fichier principal.")
        if not piece.modifiable:
            raise ErreurEdition(f"Pièce {piece.numero} non modifiable : {piece.raison}.")
        if changement.champ not in COLONNE:
            raise ErreurEdition(f"Champ inconnu : {changement.champ}.")
        cartes = self.materiaux if changement.champ == "materiau" else self.proprietes
        if changement.nouveau not in cartes:
            quoi = "matériau (/MAT)" if changement.champ == "materiau" else "propriété (/PROP)"
            raise ErreurEdition(f"Aucun {quoi} n°{changement.nouveau} dans le fichier principal.")
        if len(str(changement.nouveau)) > LARGEUR:
            raise ErreurEdition(f"Identifiant trop long pour 10 colonnes : {changement.nouveau}.")

    def ajouter(self, attente: list[Changement], changement: Changement) -> list[Changement]:
        """Nouvelle liste d'attente : remplace un changement du même champ de la
        même pièce ; le retire s'il ramène la valeur du fichier.

        Raises:
            ErreurEdition : changement impossible (rien n'est ajouté).
        """
        reste = [c for c in attente if (c.piece, c.champ) != (changement.piece, changement.champ)]
        # Revenir à la valeur du fichier n'écrit rien : accepté même si cette
        # valeur désigne une carte hors du fichier principal (cas limite).
        if (changement.piece in self.pieces
                and changement.nouveau == self.valeur_actuelle(changement.piece, changement.champ)):
            return reste
        self.verifier(changement)
        return reste + [changement]

    def texte_modifie(self, attente: list[Changement]) -> str:
        """Le texte du fichier après les changements (ED1)."""
        lignes = self.document.texte.split("\n")
        for changement in attente:
            self.verifier(changement)
            piece = self.pieces[changement.piece]
            lignes[piece.ligne_donnees] = remplacer_champ(
                lignes[piece.ligne_donnees], COLONNE[changement.champ], changement.nouveau)
        return "\n".join(lignes)

    def apercu(self, attente: list[Changement]) -> list[tuple[int, str, str]]:
        """(numéro de ligne à partir de 1, avant, après) pour chaque ligne changée."""
        avant = self.document.texte.split("\n")
        apres = self.texte_modifie(attente).split("\n")
        return [(rang + 1, a, b) for rang, (a, b) in enumerate(zip(avant, apres)) if a != b]

    # --- enregistrement ---------------------------------------------------------

    def a_change_sur_le_disque(self) -> bool:
        """Vrai si le fichier n'est plus celui qui a été lu (ED4)."""
        try:
            return empreinte_fichier(self.chemin) != self.empreinte
        except OSError:
            return True

    def enregistrer(self, attente: list[Changement],
                    mode: str = rad_fichier.MODE_DOSSIER_CACHE) -> Path | None:
        """Écrit les changements (ED4, ED5, ED6). Retourne la sauvegarde.

        Avant le premier enregistrement d'un fichier sans original, l'état
        actuel est copié dans `_inp2rad/` (ED6).

        Raises:
            ErreurConflit : fichier changé sur le disque, rien n'est écrit.
            ErreurEdition : changement impossible, rien n'est écrit.
            rad_fichier.ErreurFichier : écriture refusée ou impossible.
        """
        if not attente:
            raise ErreurEdition("Aucune modification à enregistrer.")
        texte = self.texte_modifie(attente)
        if self.a_change_sur_le_disque():
            raise ErreurConflit(
                f"{self.chemin.name} a changé sur le disque depuis son ouverture "
                "(RadEdit, une autre fenêtre ou une reconversion). Rien n'a été écrit : "
                "rechargez le modèle, puis refaites les modifications.")
        garder_original(self.chemin)
        sauvegarde = rad_fichier.ecrire(self.document, texte, mode)
        self.document.texte = texte
        self.empreinte = empreinte_fichier(self.chemin)
        self.pieces.clear()
        self.materiaux.clear()
        self.proprietes.clear()
        self._relever()
        return sauvegarde


def remplacer_champ(ligne: str, colonne: int, valeur: int) -> str:
    """Réécrit un champ entier de 10 caractères, aligné à droite (ED1).

    Cas limite : une ligne plus courte que le champ est complétée par des
    espaces jusqu'au début du champ ; rien n'est ajouté après lui.
    """
    debut, fin = colonne * LARGEUR, (colonne + 1) * LARGEUR
    texte = str(valeur)
    if len(texte) > LARGEUR:
        raise ErreurEdition(f"Identifiant trop long pour 10 colonnes : {valeur}.")
    ligne = ligne.ljust(debut)
    return ligne[:debut] + texte.rjust(LARGEUR) + ligne[fin:]


def empreinte_fichier(chemin: Path) -> str:
    """SHA-256 des octets du fichier (ED4)."""
    return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()


# =============================================================================
# Original et copie de travail (ED6)
# =============================================================================

def chemin_original(copie: str | Path) -> Path:
    """`<dossier>/_inp2rad/<nom>` pour la copie de travail `<dossier>/<nom>`."""
    copie = Path(copie)
    return copie.parent / DOSSIER_ORIGINAL / copie.name


def garder_original(copie: str | Path) -> Path | None:
    """Copie le fichier dans `_inp2rad/` s'il n'y a pas encore d'original (ED6).

    Retourne le chemin de l'original créé, ou None s'il existait déjà. La
    copie est atomique (temporaire puis remplacement) ; un original existant
    n'est jamais remplacé.
    """
    copie = Path(copie)
    original = chemin_original(copie)
    if original.exists():
        return None
    original.parent.mkdir(parents=True, exist_ok=True)
    descripteur, nom = tempfile.mkstemp(dir=str(original.parent), prefix=copie.name + ".",
                                        suffix=".temporaire")
    os.close(descripteur)
    try:
        shutil.copy2(copie, nom)
        if original.exists():                       # course improbable : ne rien écraser
            return None
        os.replace(nom, original)
        nom = ""
        return original
    except OSError as erreur:
        raise rad_fichier.ErreurFichier(f"Copie de l'original impossible : {erreur}") from erreur
    finally:
        if nom and Path(nom).exists():
            Path(nom).unlink()


def etat_copie(copie: str | Path) -> str:
    """Où en est la copie de travail par rapport à l'original.

    SANS_ORIGINAL, IDENTIQUE, MODIFIEE (modifiée depuis la conversion), ou
    CONVERSION_PLUS_RECENTE (une reconversion a déposé dans `_inp2rad/` un
    original plus récent que la copie de travail, qui garde ses
    modifications : elles ne sont pas dans la nouvelle conversion).
    """
    copie = Path(copie)
    original = chemin_original(copie)
    if not original.is_file() or not copie.is_file():
        return SANS_ORIGINAL
    if empreinte_fichier(original) == empreinte_fichier(copie):
        return IDENTIQUE
    if original.stat().st_mtime > copie.stat().st_mtime:
        return CONVERSION_PLUS_RECENTE
    return MODIFIEE


def reprendre_original(copie: str | Path, mode: str = rad_fichier.MODE_DOSSIER_CACHE) -> Path | None:
    """Remplace la copie de travail par l'original (ED5, ED6).

    La copie actuelle est sauvegardée par rad_fichier (F4). Retourne le
    chemin de cette sauvegarde.

    Raises:
        ErreurEdition : pas d'original.
        rad_fichier.ErreurFichier : écriture refusée ou impossible.
    """
    copie = Path(copie)
    original = chemin_original(copie)
    if not original.is_file():
        raise ErreurEdition(f"Aucun original dans {DOSSIER_ORIGINAL} pour {copie.name}.")
    source = rad_fichier.lire(original)
    actuel = rad_fichier.lire(copie)
    # Fins de ligne et saut final de l'ORIGINAL : c'est lui qu'on reprend.
    actuel.fin_de_ligne, actuel.saut_final, actuel.melange = (
        source.fin_de_ligne, source.saut_final, source.melange)
    return rad_fichier.ecrire(actuel, source.texte, mode)
