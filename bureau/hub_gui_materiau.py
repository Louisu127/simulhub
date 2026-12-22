# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_materiau.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-21, profils de bibliothèque) ; 1.0 (2026-12-18 : lot 6b, matériau de la bibliothèque depuis la
          page Modèle)
================================================================================

ROLE DU MODULE
--------------
Boîte « Matériau de la bibliothèque » de la page Modèle : choisir un
matériau de la bibliothèque de l'utilisateur (celle de RadEdit), sa loi,
une viscosité et un critère de rupture éventuels, voir le bloc composé dans
les unités du fichier, puis le METTRE EN ATTENTE (rien n'est écrit ici) et,
au choix, l'affecter à la pièce désignée.

Version simplifiée de BoiteMateriau de RadEdit Legacy (rad_gui) : mêmes
listes (lois grisées avec ce qui leur manque, G18 de rad_gui), mais ni
identifiants ni unités à saisir (ED9, ED10 de radcoeur.rad_edition).

PLACE DANS L'ARCHITECTURE
-------------------------
    radcoeur/rad_edition.py     composer_materiau, AjoutMateriau (ED8–ED10)
    radcoeur/rad_ressources.py  catalogue, schéma, bibliothèque (RS1–RS3)
    bureau/hub_gui_materiau.py  CE MODULE : la boîte, en Qt
    bureau/hub_gui_modele.py    PanneauEdition l'ouvre (GM11)

INVARIANTS
----------
BM1 Aucune composition ici (GM1) : la boîte appelle
    rad_edition.composer_materiau et montre son résultat ou son motif.
BM2 Rien n'est écrit : le résultat (`self.ajout`, et `affecter`) est rendu
    au panneau, qui le met en attente ; l'écriture passe par Enregistrer
    (GM8), avec aperçu.
BM3 Les unités affichées sont celles du /BEGIN, lues sur le texte AVEC les
    modifications en attente ; illisibles, le bouton Ajouter reste grisé et
    le motif est affiché (ED9).
================================================================================
"""

from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QPlainTextEdit,
    QVBoxLayout, QWidget,
)

from coeur.hub_langue import tr

__version__ = "1.1"


class BoiteMateriauBibliotheque(QDialog):
    """Compose un matériau de la bibliothèque pour le modèle ouvert (BM1–BM3).

    Après acceptation : `self.ajout` (rad_edition.AjoutMateriau) et
    `self.affecter` (vrai si la pièce doit recevoir ce matériau).
    """

    def __init__(self, ressources, modele, attente: list, piece: int | None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        from radcoeur import rad_edition, rad_materiaux, rad_unites
        self.ed = rad_edition
        self.rm = rad_materiaux
        self.ressources = ressources
        self.schema = ressources.schema
        self.modele = modele
        self.attente = list(attente)
        self.piece = piece
        self.ajout = None
        self.affecter = False
        self.cases_options: dict[str, QCheckBox] = {}

        self.setWindowTitle(tr("Matériau de la bibliothèque"))
        self.resize(760, 640)

        # Créés avant les listes : les remplir rafraîchit l'aperçu.
        self.apercu = QPlainTextEdit()
        self.apercu.setReadOnly(True)
        self.apercu.setLineWrapMode(QPlainTextEdit.NoWrap)
        police = QFont("Consolas")
        police.setStyleHint(QFont.Monospace)
        self.apercu.setFont(police)
        self.choix_loi = QComboBox()
        self.choix_viscosite = QComboBox()
        self.choix_rupture = QComboBox()
        self.zone_options = QVBoxLayout()

        disposition = QVBoxLayout(self)
        formulaire = QFormLayout()
        self.choix_materiau = QComboBox()
        for materiau in ressources.materiaux:
            self.choix_materiau.addItem(materiau.nom, materiau.nom)
        self.choix_materiau.currentIndexChanged.connect(self._changer_de_materiau)
        formulaire.addRow(tr("Matériau :"), self.choix_materiau)
        self.description = QLabel()
        self.description.setWordWrap(True)
        self.description.setProperty("role", "secondaire")
        formulaire.addRow("", self.description)
        self.choix_loi.currentIndexChanged.connect(self._changer_de_loi)
        formulaire.addRow(tr("Loi :"), self.choix_loi)
        self.choix_viscosite.currentIndexChanged.connect(self._rafraichir)
        formulaire.addRow(tr("Viscosité :"), self.choix_viscosite)
        self.choix_rupture.currentIndexChanged.connect(self._changer_de_rupture)
        formulaire.addRow(tr("Rupture :"), self.choix_rupture)
        formulaire.addRow(tr("Options :"), self.zone_options)

        # BM3 : unités lues, jamais saisies.
        self.etiquette_unites = QLabel()
        self.etiquette_unites.setWordWrap(True)
        formulaire.addRow(tr("Unités du fichier :"), self.etiquette_unites)
        self.unites_lisibles = False
        try:
            unites = rad_unites.lire_begin(modele.texte_modifie(self.attente), ressources.catalogue)
        except self.ed.ErreurRadEdit as erreur:
            self.etiquette_unites.setText(str(erreur))
            self.etiquette_unites.setProperty("role", "avertissement")
        else:
            self.unites_lisibles = True
            self.etiquette_unites.setText(f"{unites.masse} {unites.longueur} {unites.temps} "
                                          f"({unites.origine})")
            self.etiquette_unites.setProperty("role", "secondaire")
        disposition.addLayout(formulaire)

        self.case_commentaires = QCheckBox(tr("Écrire les lignes d'en-tête des colonnes"))
        self.case_commentaires.setChecked(True)
        self.case_commentaires.toggled.connect(self._rafraichir)
        disposition.addWidget(self.case_commentaires)
        piece_rad = modele.pieces.get(piece) if piece is not None else None
        self.case_affecter = QCheckBox(
            tr("Affecter à la pièce {piece}").format(piece=piece) if piece_rad
            else tr("Affecter à la pièce désignée"))
        self.case_affecter.setChecked(bool(piece_rad and piece_rad.modifiable))
        self.case_affecter.setEnabled(bool(piece_rad and piece_rad.modifiable))
        disposition.addWidget(self.case_affecter)

        disposition.addWidget(QLabel(tr("Aperçu (inséré avant /END) :")))
        disposition.addWidget(self.apercu, 1)
        self.boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.boutons.button(QDialogButtonBox.Ok).setText(tr("Ajouter"))
        self.boutons.button(QDialogButtonBox.Ok).setProperty("role", "primaire")
        self.boutons.button(QDialogButtonBox.Cancel).setText(tr("Annuler"))
        self.boutons.accepted.connect(self.accept)
        self.boutons.rejected.connect(self.reject)
        disposition.addWidget(self.boutons)
        self._changer_de_materiau()

    # --- listes dépendantes (comme BoiteMateriau de rad_gui) ----------------------

    def materiau(self):
        """Le matériau choisi, ou None."""
        nom = self.choix_materiau.currentData()
        return next((m for m in self.ressources.materiaux if m.nom == nom), None)

    def _changer_de_materiau(self, *_arguments) -> None:
        materiau = self.materiau()
        self.choix_loi.blockSignals(True)
        self.choix_loi.clear()
        if materiau is not None:
            type_lisible = (self.schema.types[materiau.type].libelle
                            if materiau.type in self.schema.types else "")
            self.description.setText(" — ".join(x for x in (type_lisible, materiau.description) if x))
            premier = -1
            for loi in self.schema.modeles_du_genre("loi", materiau.type):
                absents = self.rm.manquants(self.schema, materiau, loi)
                libelle = loi.libelle if not absents else tr("{loi}   (manque : {quoi})").format(
                    loi=loi.libelle, quoi=", ".join(absents))
                self.choix_loi.addItem(libelle, loi.nom)
                rang = self.choix_loi.count() - 1
                if absents:
                    self.choix_loi.model().item(rang).setEnabled(False)
                elif premier < 0:
                    premier = rang
            if materiau.profil:
                premier = self.choix_loi.findData(materiau.profil["loi"])
            if premier >= 0:
                self.choix_loi.setCurrentIndex(premier)
        self.choix_loi.blockSignals(False)
        self._changer_de_loi()

    def _remplir_additionnels(self, liste: QComboBox, genre: str) -> None:
        materiau = self.materiau()
        loi = self.choix_loi.currentData()
        liste.blockSignals(True)
        liste.clear()
        liste.addItem(tr("Aucune"), "")
        if materiau is not None:
            for modele in self.schema.modeles_du_genre(genre, materiau.type):
                absents = self.rm.manquants(self.schema, materiau, modele)
                if loi not in modele.lois_compatibles:
                    motif = tr("ne s'applique pas à cette loi")
                elif absents:
                    motif = tr("manque : {quoi}").format(quoi=", ".join(absents))
                else:
                    motif = ""
                liste.addItem(modele.libelle + (f"   ({motif})" if motif else ""), modele.nom)
                if motif:
                    liste.model().item(liste.count() - 1).setEnabled(False)
            if loi == materiau.profil.get("loi") and genre in materiau.profil:
                liste.setCurrentIndex(liste.findData(materiau.profil[genre]))
        liste.blockSignals(False)

    def _changer_de_loi(self, *_arguments) -> None:
        self._remplir_additionnels(self.choix_viscosite, "viscosite")
        self._remplir_additionnels(self.choix_rupture, "rupture")
        self._changer_de_rupture()

    def _changer_de_rupture(self, *_arguments) -> None:
        while self.zone_options.count():
            element = self.zone_options.takeAt(0)
            if element.widget() is not None:
                element.widget().hide()
                element.widget().deleteLater()
        self.cases_options.clear()
        materiau = self.materiau()
        for nom in (self.choix_loi.currentData(), self.choix_rupture.currentData()):
            modele = self.schema.modeles.get(nom or "")
            if modele is None:
                continue
            for option in modele.options:
                case = QCheckBox(option.libelle)
                disponible = materiau is not None and self.rm.option_disponible(materiau, option)
                case.setEnabled(disponible)
                case.setChecked(disponible)
                case.toggled.connect(self._rafraichir)
                self.cases_options[f"{modele.nom}.{option.nom}"] = case
                self.zone_options.addWidget(case)
        if not self.cases_options:
            self.zone_options.addWidget(QLabel("—"))
        self._rafraichir()

    # --- composition (BM1) -------------------------------------------------------

    def composer(self):
        """L'ajout composé. Lève ErreurRadEdit avec un motif présentable."""
        materiau = self.materiau()
        if materiau is None:
            raise self.ed.ErreurEdition(tr("La bibliothèque ne contient aucun matériau."))
        loi = self.choix_loi.currentData()
        if not loi or not self.choix_loi.model().item(self.choix_loi.currentIndex()).isEnabled():
            raise self.ed.ErreurEdition(tr("Aucune loi n'est entièrement renseignée pour ce "
                                           "matériau. Complétez-le dans la bibliothèque "
                                           "(RadEdit Legacy, menu Carte)."))
        options = frozenset(n for n, c in self.cases_options.items() if c.isChecked() and c.isEnabled())
        return self.ed.composer_materiau(
            self.modele, self.attente, self.schema, self.ressources.catalogue, materiau, loi,
            nom_rupture=self.choix_rupture.currentData() or "",
            nom_viscosite=self.choix_viscosite.currentData() or "",
            options_actives=options, avec_commentaires=self.case_commentaires.isChecked())

    def _rafraichir(self, *_arguments) -> None:
        try:
            ajout = self.composer()
        except self.ed.ErreurRadEdit as erreur:
            self.apercu.setPlainText(f"[ {erreur} ]")
            self.boutons.button(QDialogButtonBox.Ok).setEnabled(False)
            return
        self.apercu.setPlainText(ajout.texte)
        self.boutons.button(QDialogButtonBox.Ok).setEnabled(True)

    def accept(self) -> None:  # noqa: N802
        try:
            self.ajout = self.composer()
        except self.ed.ErreurRadEdit as erreur:
            self.apercu.setPlainText(f"[ {erreur} ]")
            return
        self.affecter = self.case_affecter.isChecked() and self.case_affecter.isEnabled()
        super().accept()
