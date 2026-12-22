# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_contact.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-22, M6 : « type de contact » et ses interfaces) ; 1.0 (2026-12-18 : lot 6c, contact de la bibliothèque depuis la
          page Modèle)
================================================================================

ROLE DU MODULE
--------------
Boîte « Contact de la bibliothèque » de la page Modèle : choisir une recette
de contact de l'utilisateur (celle de RadEdit, rad_contacts.json), cocher
les pièces de chaque rôle, régler les paramètres, voir le bloc composé
(/SURF, /GRNOD, /INTER) dans les unités du fichier, puis le METTRE EN
ATTENTE (rien n'est écrit ici).

Version simplifiée de BoiteInsertionContact de RadEdit Legacy
(rad_gui_contacts) : mêmes recettes grisées avec leurs problèmes, mêmes
listes de pièces par rôle, mais identifiants et unités non modifiables
(ED9, ED11 de radcoeur.rad_edition).

PLACE DANS L'ARCHITECTURE
-------------------------
    radcoeur/rad_edition.py     composer_contact, AjoutContact (ED11)
    radcoeur/rad_contacts.py    recettes, recensement, composition (K1–K12)
    radcoeur/rad_ressources.py  catalogue, schéma, bibliothèques (RS1–RS4)
    bureau/hub_gui_contact.py   CE MODULE : la boîte, en Qt
    bureau/hub_gui_modele.py    PanneauEdition l'ouvre (GM12)

INVARIANTS
----------
BC1 Aucune composition ici (GM1) : la boîte appelle
    rad_edition.composer_contact et montre son résultat ou son motif.
BC2 Rien n'est écrit : le résultat (`self.ajout`) est rendu au panneau, qui
    le met en attente ; l'écriture passe par Enregistrer (GM8).
BC3 La pièce désignée dans la vue est cochée d'avance dans le PREMIER rôle ;
    les autres pièces sont à cocher. Une pièce cochée reste visible même
    filtrée (même règle que RadEdit).
================================================================================
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from coeur.hub_langue import tr

__version__ = "1.1"


class BoiteContactBibliotheque(QDialog):
    """Compose une recette de contact pour le modèle ouvert (BC1–BC3).

    Après acceptation : `self.ajout` (rad_edition.AjoutContact).
    `cocher` et `definir_valeur` pilotent le formulaire (tests).
    """

    def __init__(self, ressources, modele, attente: list, piece: int | None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        from radcoeur import rad_contacts, rad_edition
        self.ed = rad_edition
        self.rk = rad_contacts
        self.ressources = ressources
        self.catalogue = ressources.catalogue
        self.table_unites = ressources.schema.unites
        self.modele = modele
        self.attente = list(attente)
        self.piece = piece
        self.ajout = None
        self.contacts = list(ressources.contacts.contacts)
        self.recensement = rad_contacts.recenser(modele.texte_modifie(self.attente))
        self.listes_pieces: dict[str, QListWidget] = {}
        self._chargement = True

        self.setWindowTitle(tr("Contact de la bibliothèque"))
        self.resize(900, 760)

        self.motifs = QLabel()
        self.motifs.setWordWrap(True)
        self.motifs.setProperty("role", "avertissement")
        self.apercu = QPlainTextEdit()
        self.apercu.setReadOnly(True)
        self.apercu.setLineWrapMode(QPlainTextEdit.NoWrap)
        police = QFont("Consolas")
        police.setStyleHint(QFont.Monospace)
        self.apercu.setFont(police)

        disposition = QVBoxLayout(self)
        formulaire = QFormLayout()
        self.choix_recette = QComboBox()
        premiere = -1
        for rang, contact in enumerate(self.contacts):
            problemes = rad_contacts.problemes(contact, self.catalogue, self.table_unites)
            libelle = contact.nom + (f"   [{contact.categorie}]" if contact.categorie else "")
            if problemes:
                libelle += "   " + tr("(incomplète : {nombre} problème(s))").format(nombre=len(problemes))
            self.choix_recette.addItem(libelle, rang)
            if problemes:
                self.choix_recette.model().item(rang).setEnabled(False)
                self.choix_recette.setItemData(rang, "\n".join(problemes[:10]), Qt.ToolTipRole)
            elif premiere < 0:
                premiere = rang
        formulaire.addRow(tr("Type de contact :"), self.choix_recette)
        self.description = QLabel()
        self.description.setWordWrap(True)
        self.description.setProperty("role", "secondaire")
        formulaire.addRow("", self.description)
        self.etiquette_unites = QLabel()
        self.etiquette_unites.setWordWrap(True)
        formulaire.addRow(tr("Unités du fichier :"), self.etiquette_unites)
        disposition.addLayout(formulaire)
        self._lire_unites()

        self.boite_roles = QGroupBox(tr("Pièces de chaque rôle ({nombre} pièce(s) dans le fichier)")
                                     .format(nombre=len(self.recensement.pieces)))
        self.disposition_roles = QHBoxLayout(self.boite_roles)
        disposition.addWidget(self.boite_roles, 3)

        self.tableau_parametres = QTableWidget(0, 3)
        self.tableau_parametres.setHorizontalHeaderLabels([tr("Paramètre"), tr("Valeur"), tr("Unité")])
        self.tableau_parametres.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tableau_parametres.verticalHeader().setVisible(False)
        self.tableau_parametres.setMinimumHeight(120)        # 3 lignes visibles au moins
        self.tableau_parametres.itemChanged.connect(self.rafraichir)
        boite_parametres = QGroupBox(tr("Paramètres (pour cette insertion seulement)"))
        QVBoxLayout(boite_parametres).addWidget(self.tableau_parametres)
        disposition.addWidget(boite_parametres, 1)

        disposition.addWidget(self.motifs)
        disposition.addWidget(QLabel(tr("Aperçu (inséré avant /END) :")))
        disposition.addWidget(self.apercu, 3)
        self.boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.boutons.button(QDialogButtonBox.Ok).setText(tr("Ajouter"))
        self.boutons.button(QDialogButtonBox.Ok).setProperty("role", "primaire")
        self.boutons.button(QDialogButtonBox.Cancel).setText(tr("Annuler"))
        self.boutons.accepted.connect(self.accept)
        self.boutons.rejected.connect(self.reject)
        disposition.addWidget(self.boutons)

        self.choix_recette.currentIndexChanged.connect(self._changer_de_recette)
        if premiere >= 0:
            self.choix_recette.setCurrentIndex(premiere)
        self._changer_de_recette()

    # --- état ----------------------------------------------------------------------

    def recette(self):
        """La recette choisie si elle est utilisable, sinon None."""
        rang = self.choix_recette.currentData()
        if rang is None or not self.choix_recette.model().item(self.choix_recette.currentIndex()).isEnabled():
            return None
        return self.contacts[rang]

    def _lire_unites(self) -> None:
        from radcoeur import rad_unites
        try:
            unites = rad_unites.lire_begin(self.modele.texte_modifie(self.attente), self.catalogue)
        except self.ed.ErreurRadEdit as erreur:
            self.etiquette_unites.setText(str(erreur))
            self.etiquette_unites.setProperty("role", "avertissement")
            return
        self.etiquette_unites.setText(f"{unites.masse} {unites.longueur} {unites.temps} ({unites.origine})")
        self.etiquette_unites.setProperty("role", "secondaire")

    def _vider_roles(self) -> None:
        while self.disposition_roles.count():
            element = self.disposition_roles.takeAt(0)
            if element.widget() is not None:
                element.widget().hide()
                element.widget().setParent(None)
                element.widget().deleteLater()
        self.listes_pieces.clear()

    def _changer_de_recette(self, *_arguments) -> None:
        self._chargement = True
        try:
            self._vider_roles()
            self.tableau_parametres.setRowCount(0)
            contact = self.recette()
            self.description.setText(contact.description if contact else "")
            if contact is not None:
                roles = list(dict.fromkeys(g.role for g in contact.groupes))
                for rang, nom_role in enumerate(roles):
                    self.disposition_roles.addWidget(self._colonne_role(contact, nom_role, rang == 0), 1)
                for parametre in contact.parametres:
                    ligne = self.tableau_parametres.rowCount()
                    self.tableau_parametres.insertRow(ligne)
                    nom = QTableWidgetItem(parametre.libelle or parametre.nom)
                    nom.setFlags(nom.flags() & ~Qt.ItemIsEditable)
                    nom.setData(Qt.UserRole, parametre.nom)
                    nom.setToolTip(parametre.description)
                    self.tableau_parametres.setItem(ligne, 0, nom)
                    defaut = "" if parametre.defaut is None else format(parametre.defaut, ".12g")
                    self.tableau_parametres.setItem(ligne, 1, QTableWidgetItem(defaut))
                    unite = QTableWidgetItem(parametre.unite)
                    unite.setFlags(unite.flags() & ~Qt.ItemIsEditable)
                    self.tableau_parametres.setItem(ligne, 2, unite)
        finally:
            self._chargement = False
        self.rafraichir()

    def _colonne_role(self, contact, nom_role: str, premier: bool) -> QWidget:
        role = contact.role(nom_role)
        boite = QGroupBox(role.libelle if role else nom_role)
        if role and role.description:
            boite.setToolTip(role.description)
        vertical = QVBoxLayout(boite)
        filtre = QLineEdit()
        filtre.setPlaceholderText(tr("Filtrer (numéro ou titre)"))
        vertical.addWidget(filtre)
        liste = QListWidget()
        for piece in self.recensement.pieces:
            item = QListWidgetItem(f"{piece.id:>8}   {piece.titre}")
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            coche = premier and piece.id == self.piece                  # BC3
            item.setCheckState(Qt.Checked if coche else Qt.Unchecked)
            item.setData(Qt.UserRole, piece.id)
            liste.addItem(item)
        liste.itemChanged.connect(self.rafraichir)
        filtre.textChanged.connect(lambda texte, l=liste: self._filtrer(l, texte))
        vertical.addWidget(liste, 1)
        self.listes_pieces[nom_role] = liste
        return boite

    @staticmethod
    def _filtrer(liste: QListWidget, motif: str) -> None:
        motif = motif.strip().lower()
        for rang in range(liste.count()):
            item = liste.item(rang)
            coche = item.checkState() == Qt.Checked
            item.setHidden(bool(motif) and motif not in item.text().lower() and not coche)

    # --- pilotage (tests) ----------------------------------------------------------

    def cocher(self, nom_role: str, ids: list[int], coche: bool = True) -> None:
        """Coche (ou décoche) des pièces dans la liste d'un rôle."""
        liste = self.listes_pieces[nom_role]
        for rang in range(liste.count()):
            item = liste.item(rang)
            if item.data(Qt.UserRole) in {int(i) for i in ids}:
                item.setCheckState(Qt.Checked if coche else Qt.Unchecked)

    def definir_valeur(self, nom_parametre: str, texte: str) -> None:
        """Saisit la valeur d'un paramètre."""
        for rang in range(self.tableau_parametres.rowCount()):
            if self.tableau_parametres.item(rang, 0).data(Qt.UserRole) == nom_parametre:
                self.tableau_parametres.item(rang, 1).setText(texte)
                return
        raise KeyError(nom_parametre)

    # --- composition (BC1) -----------------------------------------------------------

    def _pieces(self) -> dict[str, list[int]]:
        return {role: [liste.item(r).data(Qt.UserRole) for r in range(liste.count())
                       if liste.item(r).checkState() == Qt.Checked]
                for role, liste in self.listes_pieces.items()}

    def _valeurs(self) -> dict[str, float]:
        valeurs = {}
        for rang in range(self.tableau_parametres.rowCount()):
            nom = self.tableau_parametres.item(rang, 0).data(Qt.UserRole)
            texte = self.tableau_parametres.item(rang, 1).text().strip().replace(",", ".")
            if not texte:
                continue
            try:
                valeurs[nom] = float(texte)
            except ValueError as erreur:
                raise self.ed.ErreurEdition(
                    tr("Paramètre « {nom} » : « {texte} » n'est pas un nombre.")
                    .format(nom=self.tableau_parametres.item(rang, 0).text(), texte=texte)) from erreur
        return valeurs

    def composer(self):
        """L'ajout composé. Lève ErreurRadEdit avec un motif présentable."""
        contact = self.recette()
        if contact is None:
            raise self.ed.ErreurEdition(tr("Aucune recette utilisable : complétez-les dans "
                                           "RadEdit Legacy (menu Carte)."))
        return self.ed.composer_contact(
            self.modele, self.attente, self.catalogue, self.table_unites,
            self.ressources.reglages.contacts, contact, self._pieces(), self._valeurs())

    def rafraichir(self, *_arguments) -> None:
        """Recompose l'aperçu ; montre le motif au lieu du texte si besoin."""
        if self._chargement:
            return
        try:
            ajout = self.composer()
        except self.ed.ErreurRadEdit as erreur:
            self.motifs.setText(str(erreur))
            self.apercu.setPlainText("")
            self.boutons.button(QDialogButtonBox.Ok).setEnabled(False)
            return
        self.motifs.setText("")
        self.apercu.setPlainText(ajout.texte)
        self.boutons.button(QDialogButtonBox.Ok).setEnabled(True)

    def accept(self) -> None:  # noqa: N802
        try:
            self.ajout = self.composer()
        except self.ed.ErreurRadEdit as erreur:
            self.motifs.setText(str(erreur))
            return
        super().accept()
