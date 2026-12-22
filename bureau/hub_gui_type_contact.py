# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — bureau/hub_gui_type_contact.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-22, M6 : choix d'un type de contact)
================================================================================

ROLE DU MODULE
--------------
Boîte « Choisir un type de contact ». Demande de Louis (2026-12-22) :
l'utilisateur choisit un TYPE DE CONTACT, modélisé par une ou plusieurs
interfaces. Les cartes /INTER sont un détail montré, jamais la question posée.

    recherche
    Contact                        nom, description
      Contact entre deux corps     « Modélisé par 3 interfaces : … »
      Impact avec auto-contact…    rôles à remplir
    Assemblage                     motif si le type est inutilisable
      Collage de deux maillages

Servie à deux endroits, avec les mêmes `Choix` :
  - l'onglet Modèle de la CAO (hub_gui_definitions, GD13) : les recettes de la
    bibliothèque de l'utilisateur ;
  - l'éditeur de la bibliothèque (hub_bib_contacts, BK13) : les types courants
    livrés avec SimulHub, à ajouter à la bibliothèque.

INVARIANTS
----------
TC1 Aucune lecture de fichier ni composition ici : la boîte montre les
    `Choix` reçus et rend celui qui est choisi (`self.choix`).
TC2 Un type inutilisable reste visible, avec son motif, mais ne peut pas être
    validé. Rien n'est caché en silence.
TC3 Rien n'est choisi d'avance quand il y a plusieurs types : c'est une
    décision de modélisation.
================================================================================
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
    QWidget,
)

from coeur.hub_langue import tr

__version__ = "1.0"


@dataclass(frozen=True)
class Choix:
    """Un type de contact proposé (TC1)."""

    nom: str
    categorie: str = ""
    description: str = ""
    roles: tuple[str, ...] = ()
    interfaces: tuple[str, ...] = ()
    motif: str = ""                 # non vide : inutilisable (TC2)


def modelise_par(interfaces) -> str:
    """« Modélisé par 2 interfaces : A (TYPE25), B (TYPE25) »."""
    interfaces = list(interfaces)
    if not interfaces:
        return tr("Aucune interface.")
    modele = tr("Modélisé par 1 interface : {liste}") if len(interfaces) == 1 else \
        tr("Modélisé par {n} interfaces : {liste}")
    return modele.format(n=len(interfaces), liste=", ".join(interfaces))


def choix_de_recette(recette, motif: str = "") -> Choix:
    """Le `Choix` d'une recette de la bibliothèque."""
    return Choix(recette.nom, getattr(recette, "categorie", ""), getattr(recette, "description", ""),
                 tuple(r.libelle for r in recette.roles),
                 tuple(f"{i.nom} ({i.mot_cle.removeprefix('/INTER/')})"
                       for i in getattr(recette, "interfaces", ())), motif)


class BoiteTypeContact(QDialog):
    """Rend `self.choix` (un Choix) après acceptation (TC1–TC3)."""

    def __init__(self, choix: list[Choix], parent: QWidget | None = None, titre: str = "") -> None:
        super().__init__(parent)
        self.choix: Choix | None = None
        self.setWindowTitle(titre or tr("Choisir un type de contact"))
        self.resize(820, 460)
        disposition = QVBoxLayout(self)
        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText(tr("Rechercher un nom, une catégorie ou une interface"))
        self.recherche.setClearButtonEnabled(True)
        self.recherche.textChanged.connect(self.filtrer)
        disposition.addWidget(self.recherche)
        corps = QHBoxLayout()
        self.arbre = QTreeWidget()
        self.arbre.setHeaderHidden(True)
        self.arbre.currentItemChanged.connect(self._montrer)
        self.arbre.itemDoubleClicked.connect(lambda *_: self.accept())
        corps.addWidget(self.arbre, 1)
        self.detail = QLabel()
        self.detail.setWordWrap(True)
        self.detail.setTextFormat(Qt.PlainText)
        self.detail.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.detail.setMargin(12)
        corps.addWidget(self.detail, 1)
        disposition.addLayout(corps, 1)
        self.boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.boutons.button(QDialogButtonBox.Ok).setText(tr("Choisir"))
        self.boutons.button(QDialogButtonBox.Cancel).setText(tr("Annuler"))
        self.boutons.accepted.connect(self.accept)
        self.boutons.rejected.connect(self.reject)
        disposition.addWidget(self.boutons)

        self.items: list[tuple[QTreeWidgetItem, Choix]] = []
        branches: dict[str, QTreeWidgetItem] = {}
        for un in choix:
            categorie = un.categorie.strip().capitalize() or tr("Sans catégorie")
            if categorie not in branches:
                branches[categorie] = QTreeWidgetItem(self.arbre, [categorie])
                branches[categorie].setFlags(Qt.ItemIsEnabled)
            item = QTreeWidgetItem(branches[categorie], [("⚠ " if un.motif else "") + un.nom])
            self.items.append((item, un))
        self.arbre.expandAll()
        if len(choix) == 1:                                             # TC3
            self.arbre.setCurrentItem(self.items[0][0])
        self._montrer()

    def _courant(self) -> Choix | None:
        item = self.arbre.currentItem()
        return next((c for i, c in self.items if i is item and not i.isHidden()), None)

    def _montrer(self, *_args) -> None:
        un = self._courant()
        self.boutons.button(QDialogButtonBox.Ok).setEnabled(un is not None and not un.motif)
        if un is None:
            self.detail.setText(tr("Choisissez un type de contact dans la liste."))
            return
        lignes = [un.nom, un.description, modelise_par(un.interfaces),
                  tr("À remplir : {roles}").format(roles=", ".join(un.roles)) if un.roles else "",
                  tr("Inutilisable : {motif}").format(motif=un.motif) if un.motif else ""]
        self.detail.setText("\n\n".join(l for l in lignes if l))

    def filtrer(self, texte: str) -> None:
        """Masque les types sans rapport avec la recherche."""
        cherche = texte.strip().casefold()
        for item, un in self.items:
            contenu = " ".join((un.nom, un.categorie, un.description, *un.interfaces)).casefold()
            item.setHidden(cherche not in contenu)
        for i in range(self.arbre.topLevelItemCount()):
            branche = self.arbre.topLevelItem(i)
            branche.setHidden(all(branche.child(j).isHidden() for j in range(branche.childCount())))
        self._montrer()

    def choisir(self, nom: str) -> bool:
        """Place la liste sur ce type (tests et pilotage)."""
        item = next((i for i, c in self.items if c.nom == nom), None)
        if item is None:
            return False
        self.arbre.setCurrentItem(item)
        return True

    def accept(self) -> None:
        un = self._courant()
        if un is None or un.motif:                                      # TC2
            return
        self.choix = un
        super().accept()
