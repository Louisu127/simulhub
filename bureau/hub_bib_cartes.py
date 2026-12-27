# -*- coding: utf-8 -*-
"""Catalogue documentaire autonome ; aucun accès aux ressources du solveur."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit,
    QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from coeur.hub_langue import tr
from radcoeur import rad_cartes_preremplies as catalogue

__version__ = "1.0"


class BoiteCatalogueCartes(QDialog):
    """Ouvre, réunit et classe des catalogues JSON. Le texte reste en lecture seule."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Catalogue de cartes préremplies"))
        self.resize(850, 530)
        self.fiches = []
        self.chemin = None
        self.modifie = False

        disposition = QVBoxLayout(self)
        barre = QHBoxLayout()
        for libelle, action in ((tr("Ouvrir…"), self.ouvrir),
                                (tr("Importer…"), self.importer),
                                (tr("Enregistrer sous…"), self.enregistrer_sous)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(lambda _checked=False, f=action: f())
            barre.addWidget(bouton)
        barre.addStretch(1)
        disposition.addLayout(barre)

        filtres = QHBoxLayout()
        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText(tr("Rechercher une fiche…"))
        self.famille = QComboBox()
        filtres.addWidget(self.recherche, 1)
        filtres.addWidget(self.famille)
        disposition.addLayout(filtres)

        panneau = QSplitter(Qt.Orientation.Horizontal)
        gauche = QWidget()
        colonne = QVBoxLayout(gauche)
        colonne.setContentsMargins(0, 0, 0, 0)
        self.liste = QListWidget()
        colonne.addWidget(self.liste, 1)
        bouton_retirer = QPushButton(tr("Retirer"))
        bouton_retirer.clicked.connect(self.retirer)
        colonne.addWidget(bouton_retirer)
        panneau.addWidget(gauche)

        droite = QWidget()
        colonne = QVBoxLayout(droite)
        colonne.setContentsMargins(0, 0, 0, 0)
        self.info = QLabel()
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.TextFormat.PlainText)
        colonne.addWidget(self.info)
        self.apercu = QPlainTextEdit()
        self.apercu.setReadOnly(True)
        colonne.addWidget(self.apercu, 1)
        panneau.addWidget(droite)
        panneau.setStretchFactor(1, 1)
        disposition.addWidget(panneau, 1)

        self.etat = QLabel()
        self.etat.setTextFormat(Qt.TextFormat.PlainText)
        disposition.addWidget(self.etat)
        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        boutons.rejected.connect(self.reject)
        disposition.addWidget(boutons)
        self.recherche.textChanged.connect(self.actualiser)
        self.famille.currentIndexChanged.connect(self.actualiser)
        self.liste.currentItemChanged.connect(self.afficher_fiche)
        self.actualiser_familles()

    def actualiser_familles(self):
        precedent = self.famille.currentData()
        self.famille.blockSignals(True)
        self.famille.clear()
        self.famille.addItem(tr("Toutes les familles"), None)
        for cle in sorted({f.type for f in self.fiches}, key=str.casefold):
            self.famille.addItem(cle, cle)
        self.famille.setCurrentIndex(max(0, self.famille.findData(precedent)))
        self.famille.blockSignals(False)
        self.actualiser()

    def actualiser(self, *_):
        ancien = self.liste.currentItem()
        indice = ancien.data(Qt.ItemDataRole.UserRole) if ancien else None
        selection = {id(f) for f in catalogue.filtrer(
            self.fiches, self.famille.currentData(), self.recherche.text())}
        self.liste.clear()
        for i, fiche in enumerate(self.fiches):
            if id(fiche) not in selection:
                continue
            ligne = QListWidgetItem(f"{fiche.nom} · {fiche.type}")
            ligne.setData(Qt.ItemDataRole.UserRole, i)
            self.liste.addItem(ligne)
            if indice == i:
                self.liste.setCurrentItem(ligne)
        if self.liste.count() and self.liste.currentRow() < 0:
            self.liste.setCurrentRow(0)
        self.afficher_fiche(self.liste.currentItem())
        self.etat.setText(
            tr("{visibles} / {total} fiches").format(visibles=self.liste.count(), total=len(self.fiches))
            + (" · " + tr("À enregistrer.") if self.modifie else ""))

    def afficher_fiche(self, ligne, *_):
        if ligne is None:
            self.info.clear()
            self.apercu.clear()
            return
        fiche = self.fiches[ligne.data(Qt.ItemDataRole.UserRole)]
        unites = " / ".join(fiche.unites[k] for k in ("masse", "longueur", "temps"))
        self.info.setText(f"{fiche.nom}\n{fiche.type} · {unites}\n{fiche.description}")
        self.apercu.setPlainText(fiche.texte)

    def _chemin_a_lire(self, titre):
        fichier, _ = QFileDialog.getOpenFileName(self, titre, "", "JSON (*.json)")
        return Path(fichier) if fichier else None

    def _confirmer_abandon(self):
        return not self.modifie or QMessageBox.question(
            self, tr("Catalogue de cartes préremplies"),
            tr("Abandonner les modifications non enregistrées ?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes

    def ouvrir(self, chemin=None):
        chemin = Path(chemin) if chemin is not None else self._chemin_a_lire(tr("Ouvrir…"))
        if chemin is None:
            return False
        try:
            fiches = catalogue.lire(chemin)
        except catalogue.ErreurCartes as erreur:
            QMessageBox.warning(self, tr("Ouverture impossible"), str(erreur))
            return False
        if not self._confirmer_abandon():
            return False
        self.fiches = fiches
        self.chemin = chemin
        self.modifie = False
        self.actualiser_familles()
        return True

    def importer(self, chemin=None):
        chemin = Path(chemin) if chemin is not None else self._chemin_a_lire(tr("Importer…"))
        if chemin is None:
            return False
        try:
            fiches = catalogue.lire(chemin)
        except catalogue.ErreurCartes as erreur:
            QMessageBox.warning(self, tr("Import impossible"), str(erreur))
            return False
        if fiches:
            self.fiches.extend(fiches)
            self.modifie = True
            self.actualiser_familles()
        return bool(fiches)

    def retirer(self):
        ligne = self.liste.currentItem()
        if ligne is not None:
            indice = ligne.data(Qt.ItemDataRole.UserRole)
            self.liste.clear()
            del self.fiches[indice]
            self.modifie = True
            self.actualiser_familles()

    def enregistrer_sous(self, chemin=None):
        if chemin is None:
            nom, _ = QFileDialog.getSaveFileName(
                self, tr("Enregistrer sous…"), str(self.chemin or "cartes.json"), "JSON (*.json)")
            if not nom:
                return False
            chemin = Path(nom)
            if not chemin.suffix:
                chemin = chemin.with_suffix(".json")
        chemin = Path(chemin)
        try:
            catalogue.enregistrer(self.fiches, chemin)
        except catalogue.ErreurCartes as erreur:
            QMessageBox.warning(self, tr("Enregistrement impossible"), str(erreur))
            return False
        self.chemin = chemin
        self.modifie = False
        self.actualiser()
        return True

    def reject(self):
        if self._confirmer_abandon():
            super().reject()


def ouvrir_catalogue(parent):
    """Accès indépendant, y compris sans étude ouverte."""
    boite = BoiteCatalogueCartes(parent)
    try:
        boite.exec()
    finally:
        boite.deleteLater()
