# -*- coding: utf-8 -*-
"""SimulHub — hub_gui_bilan.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-22, M9)

ROLE : présenter les contrôles faits avant la génération des deux .rad et mener
à la fiche en cause. Les contrôles eux-mêmes restent dans mailleur/ (G1) ; ce
module reçoit leurs phrases et cherche de quel objet elles parlent.

    A CORRIGER AVANT DE GÉNÉRER            refus : la génération est bloquée
      (!) Blocage 1 : cochez au moins…     clic ou Entrée -> fiche de Blocage 1
    A VÉRIFIER                             remarque : ne bloque pas

INVARIANTS
----------
BL1 La gravité vient du contrôle (liste des refus ou liste des remarques),
    jamais du texte.
BL2 Le rattachement est une aide à la navigation. Une phrase sans objet
    reconnu est montrée quand même, sans lien ; aucune n'est écartée.
BL3 Un objet est reconnu au début de la phrase (« nom : » ou « nom · »), sinon
    par son nom entre guillemets. Si deux objets portent ce nom, les deux sont
    marqués et le lien mène au premier.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QAbstractItemView, QListWidget, QListWidgetItem

from bureau import hub_theme
from coeur.hub_langue import tr

__version__ = "1.0"

ROLE = Qt.UserRole
GUILLEMETS = re.compile(r"[«“\"]\s*(.+?)\s*[»”\"]")


@dataclass(frozen=True)
class Motif:
    """Une phrase du bilan. `cles` : objets concernés, le premier sert de lien."""
    texte: str
    refus: bool = True
    cles: tuple = ()


def rattacher(texte: str, candidats) -> tuple:
    """Clés des objets dont parle `texte` (BL3). `candidats` : [(clé, nom)]."""
    prefixes = [(len(nom), cle) for cle, nom in candidats
                if nom and texte.startswith((nom + " :", nom + ":", nom + " · "))]   # l’anglais n’a pas d’espace
    if prefixes:                            # « Appui 1 » ne doit pas prendre le motif de « Appui 1 : bis »
        longueur = max(n for n, _ in prefixes)
        return tuple(cle for n, cle in prefixes if n == longueur)
    cites = {nom.lower() for nom in GUILLEMETS.findall(texte)}
    return tuple(cle for cle, nom in candidats if nom and nom.lower() in cites)


class ListeBilan(QListWidget):
    """Refus puis remarques. Signal `demande(clé)` au clic ou avec Entrée."""

    demande = Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWordWrap(True)
        self.setTextElideMode(Qt.ElideNone)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setIconSize(QSize(16, 16))
        self.setMinimumHeight(190)
        self.setAccessibleName(tr("Bilan avant génération"))
        self.motifs: list[Motif] = []
        self.itemClicked.connect(self._ouvrir)

    def poser(self, motifs) -> None:
        """Affiche les motifs ; la liste n'est refaite que si elle change."""
        motifs = list(motifs)
        cle = motifs, hub_theme.courant()
        if getattr(self, "_affiche", None) == cle:
            return
        self._affiche = cle
        self.motifs = motifs
        self.clear()
        jetons = hub_theme.courant()
        for refus, titre, icone, couleur in (
                (True, tr("À corriger avant de générer ({n})"), "alerte", jetons.erreur_texte),
                (False, tr("À vérifier ({n})"), "information", jetons.alerte_texte)):
            groupe = [m for m in motifs if m.refus == refus]
            if not groupe:
                continue
            entete = QListWidgetItem(titre.format(n=len(groupe)))
            entete.setFlags(Qt.ItemIsEnabled)
            police = entete.font()
            police.setBold(True)
            entete.setFont(police)
            self.addItem(entete)
            for motif in groupe:
                item = QListWidgetItem(hub_theme.icone(icone, couleur), motif.texte)
                item.setData(ROLE, motif)
                item.setToolTip(motif.texte + ("\n" + tr("Cliquer pour ouvrir la fiche.") if motif.cles else ""))
                self.addItem(item)

    def _ouvrir(self, item) -> None:
        motif = item.data(ROLE) if item is not None else None
        if motif is not None and motif.cles:
            self.demande.emit(motif.cles[0])

    def keyPressEvent(self, evenement) -> None:  # noqa: N802 — nom imposé par Qt
        if evenement.key() in (Qt.Key_Return, Qt.Key_Enter):
            self._ouvrir(self.currentItem())
            return
        super().keyPressEvent(evenement)
