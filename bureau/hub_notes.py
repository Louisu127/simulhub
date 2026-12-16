# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_notes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-16 : interface traduisible, textes par tr()) ; 1.0
================================================================================

ROLE DU MODULE
--------------
Boîte de dialogue des COMMENTAIRES : elle montre l'historique d'une phase (ou
de l'étude entière) et permet d'y ajouter une entrée.

    +-------------------------------------------------------------+
    | Commentaires — Starter                                      |
    |-------------------------------------------------------------|
    | (texte d'introduction facultatif, ex. phases qui vont       |
    |  passer à « à refaire »)                                    |
    |-------------------------------------------------------------|
    | 12/11/2026 10:02 — À refaire                                |
    |   Passer DT à 1e-7, contact 2 trop raide.                   |
    |                                                             |
    | 14/11/2026 16:40 — Fait                                     |
    |   Modèle d'acier revu.                                      |
    |   → passées à « à refaire » : Starter, Moteur               |
    |-------------------------------------------------------------|
    | Nouveau commentaire :                                       |
    | [                                                         ] |
    |                                  [ Annuler ] [ Ajouter ]    |
    +-------------------------------------------------------------+

Elle sert à trois occasions, toutes déclenchées par hub_gui :
  - le bouton ✎ d'une phase, ou « Notes de l'étude » dans l'en-tête ;
  - le passage d'une phase à « à refaire » (commentaire proposé, facultatif) ;
  - le bouton ⟳ (aval à refaire), dont elle remplace la simple confirmation.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_gui.py        fenêtre principale ; lit et écrit via hub_etat
          |
          +-- hub_notes.py   CE MODULE : saisie et affichage, rien d'autre

Comme hub_moniteur, c'est une FEUILLE : aucun import depuis SimulHub. Il reçoit
des EntreeNote — du texte déjà mis en forme — et rend le texte saisi. Il est
donc testable seul, en plateforme « offscreen », sans configuration ni disque.

INVARIANTS
----------
  N1  Aucun import depuis SimulHub (ni hub_core, ni hub_etat, ni hub_gui). Les
      libellés de statut et de phase sont traduits PAR L'APPELANT : ce module
      ne sait pas ce qu'est un statut, il affiche une chaîne.
      (1.1) Seule exception : coeur.hub_langue, pour tr() de ses propres
      textes. Bibliothèque standard seulement, sans état de SimulHub : la
      feuille reste testable seule. Les textes reçus arrivent déjà traduits.
  N2  Ce module n'écrit rien sur le disque. Il rend un texte ; c'est hub_gui
      qui l'enregistre par hub_etat (G2).
  N3  L'historique est affiché en LECTURE SEULE. Aucune entrée passée ne se
      modifie ni ne se supprime ici, en accord avec E7 : on corrige en
      ajoutant.
  N4  Un texte vide, ou fait uniquement de blancs, se lit comme « pas de
      commentaire » (None), jamais comme une entrée vide.
  N5  En mode `facultatif`, valider sans rien écrire est un choix normal, pas
      une erreur : le bouton de validation reste actif. En mode simple ajout,
      il ne s'active qu'avec du texte, pour ne pas laisser croire qu'un
      commentaire vide a été enregistré.
  N6  En lecture seule (fichier d'état non exploitable, E3), la zone de saisie
      est absente : l'historique reste consultable, mais on ne propose pas
      une saisie qui serait perdue à l'enregistrement.
================================================================================
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QPlainTextEdit,
    QVBoxLayout,
)

from coeur.hub_langue import marquer, tr

__version__ = "1.1"

# Texte affiché quand l'historique est vide. Une zone blanche laisserait
# penser que le chargement a échoué.
AUCUN_COMMENTAIRE = marquer("Aucun commentaire pour l'instant.")


@dataclass
class EntreeNote:
    """Une entrée d'historique, prête à afficher (N1).

    Attributs :
        date      : horodatage ISO, ou chaîne vide (note antérieure).
        texte     : contenu du commentaire.
        statut    : LIBELLE du statut au moment de l'écriture (« À refaire »),
                    déjà traduit par l'appelant, ou chaîne vide.
        aval      : LIBELLES des phases passées à « à refaire » par le même
                    geste, déjà traduits.
        anterieur : vrai pour l'ancienne note unique des versions précédentes.
    """

    date: str
    texte: str
    statut: str = ""
    aval: list[str] = field(default_factory=list)
    anterieur: bool = False


def date_lisible(iso: str) -> str:
    """« 2026-11-12T10:02:00 » → « 12/11/2026 10:02 ».

    Une date illisible est rendue telle quelle plutôt que masquée : elle a pu
    être écrite à la main, et l'afficher brute vaut mieux que la perdre.
    """
    if not iso:
        return ""
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return iso


def composer_historique(entrees: list[EntreeNote]) -> str:
    """Texte complet de l'historique, du plus ancien au plus récent.

    Fonction pure, sans widget : c'est elle qui porte la mise en forme, et
    elle se teste sans construire de fenêtre.
    """
    if not entrees:
        return tr(AUCUN_COMMENTAIRE)  # LG8-ok
    blocs: list[str] = []
    for entree in entrees:
        if entree.anterieur:
            entete = tr("Note antérieure (sans date)")
        else:
            morceaux = [m for m in (date_lisible(entree.date), entree.statut) if m]
            entete = " — ".join(morceaux) or tr("(sans date)")
        # Le texte est indenté sous son en-tête, ligne par ligne : un
        # commentaire de plusieurs lignes doit rester visuellement d'un bloc.
        corps = "\n".join(f"   {ligne}" for ligne in entree.texte.splitlines())
        bloc = f"{entete}\n{corps}"
        if entree.aval:
            bloc += "\n   → " + tr("passées à « à refaire » : {liste}").format(liste=', '.join(entree.aval))
        blocs.append(bloc)
    return "\n\n".join(blocs)


def nettoyer(texte: str) -> str | None:
    """Texte saisi → texte à enregistrer, ou None s'il est vide (N4)."""
    propre = texte.strip()
    return propre or None


class DialogueNotes(QDialog):
    """Historique en lecture seule et zone de saisie d'un nouveau commentaire.

    Utilisation, côté hub_gui :

        boite = DialogueNotes(self, "Commentaires — Starter", entrees)
        if boite.exec() == QDialog.Accepted:
            texte = boite.texte()      # None si rien n'a été saisi (N4)

    Args:
        parent       : fenêtre parente. Contrairement au moniteur, un parent est
                       voulu : c'est une boîte modale, qui doit rester devant
                       la fenêtre à laquelle elle se rapporte.
        titre        : titre de la fenêtre.
        entrees      : historique à afficher, déjà traduit (N1).
        introduction : texte facultatif affiché en haut (portée du ⟳, raison
                       de la question…).
        facultatif   : le commentaire peut être laissé vide (N5).
        libelle_ok   : texte du bouton de validation, déjà traduit (« Ajouter » par défaut).
        lecture_seule: pas de zone de saisie (N6).
    """

    def __init__(self, parent, titre: str, entrees: list[EntreeNote],
                 introduction: str = "", facultatif: bool = False,
                 libelle_ok: str | None = None, lecture_seule: bool = False) -> None:
        super().__init__(parent)
        self.setWindowTitle(titre)
        self.resize(560, 460)
        self.facultatif = facultatif
        self.lecture_seule = lecture_seule

        colonne = QVBoxLayout(self)

        if introduction:
            self.etiquette_intro = QLabel(introduction)
            self.etiquette_intro.setWordWrap(True)
            self.etiquette_intro.setTextFormat(Qt.PlainText)
            colonne.addWidget(self.etiquette_intro)

        colonne.addWidget(QLabel(tr("Historique :")))
        self.historique = QPlainTextEdit()
        self.historique.setReadOnly(True)  # N3
        self.historique.setPlainText(composer_historique(entrees))
        # Le plus récent est en bas : on y place la vue, c'est ce qu'on vient
        # lire en premier.
        barre = self.historique.verticalScrollBar()
        barre.setValue(barre.maximum())
        colonne.addWidget(self.historique, 2)

        self.saisie: QPlainTextEdit | None = None
        if not lecture_seule:
            colonne.addWidget(QLabel(
                tr("Nouveau commentaire (facultatif) :") if facultatif
                else tr("Nouveau commentaire :")
            ))
            self.saisie = QPlainTextEdit()
            self.saisie.setPlaceholderText(
                tr("Ce qu'il faut modifier, pourquoi, ce qui a été constaté…")
            )
            colonne.addWidget(self.saisie, 1)

        if lecture_seule:
            boutons = QDialogButtonBox(QDialogButtonBox.Close)
            boutons.button(QDialogButtonBox.Close).setText(tr("Fermer"))
            boutons.rejected.connect(self.reject)
        else:
            boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            self.bouton_ok = boutons.button(QDialogButtonBox.Ok)
            self.bouton_ok.setText(tr("Ajouter") if libelle_ok is None else libelle_ok)
            boutons.button(QDialogButtonBox.Cancel).setText(tr("Annuler"))
            boutons.accepted.connect(self.accept)
            boutons.rejected.connect(self.reject)
            if not facultatif:
                # N5 : en simple ajout, valider sans texte n'aurait aucun effet.
                self.saisie.textChanged.connect(self._actualiser_bouton)
                self._actualiser_bouton()
            self.saisie.setFocus()
        colonne.addWidget(boutons)

    def _actualiser_bouton(self) -> None:
        """Active « Ajouter » seulement quand il y a quelque chose à ajouter."""
        if self.saisie is not None:
            self.bouton_ok.setEnabled(nettoyer(self.saisie.toPlainText()) is not None)

    def texte(self) -> str | None:
        """Texte saisi, ou None s'il est vide ou s'il n'y a pas de saisie (N4)."""
        if self.saisie is None:
            return None
        return nettoyer(self.saisie.toPlainText())
