# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_condition.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-19 : lot 7, cible « nœuds sélectionnés dans la vue »,
          BD4) ; 1.0 (2026-12-19 : lot 7, blocage et vitesse initiale depuis
          la page Modèle)
================================================================================

ROLE DU MODULE
--------------
Boîte « Blocage (/BCS) » et « Vitesse initiale (/INIVEL) » de la page Modèle :
choisir la cible (des pièces, ou un groupe de nœuds existant), le titre, les
degrés de liberté bloqués ou les trois composantes de la vitesse, voir les
cartes composées, puis les METTRE EN ATTENTE (rien n'est écrit ici).

PLACE DANS L'ARCHITECTURE
-------------------------
    radcoeur/rad_edition.py     composer_condition, AjoutCondition (ED14–ED16)
    bureau/hub_gui_condition.py CE MODULE : la boîte, en Qt
    bureau/hub_gui_modele.py    PanneauEdition l'ouvre (GM15)

INVARIANTS
----------
BD1 Aucune composition ici (GM1) : la boîte appelle
    rad_edition.composer_condition à chaque saisie et montre son texte ou
    son motif ; « Mettre en attente » reste grisé tant qu'il y a un motif.
BD2 Rien n'est écrit : le résultat (`self.ajout`) est rendu au panneau, qui
    le met en attente ; l'écriture passe par Enregistrer (GM8).
BD3 La pièce désignée est cochée d'avance. Les valeurs sont dans les unités
    du deck, affichées à côté des champs (ED16) ; sans /BEGIN lisible, la
    boîte le dit, mais ne bloque pas (rien n'est converti).
BD4 (1.1) NŒUDS SÉLECTIONNÉS. Si la page passe des nœuds choisis à la souris
    (`noeuds`), une troisième cible les propose, cochée d'avance : un
    /GRNOD/NODE est créé avec la condition (ED19). Sans nœuds, cette cible
    est grisée.
================================================================================
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit, QRadioButton, QVBoxLayout, QWidget,
)

from coeur.hub_langue import marquer, tr

__version__ = "1.1"

TITRES = {"BCS": marquer("Blocage (/BCS)"), "INIVEL": marquer("Vitesse initiale (/INIVEL/TRA)")}


class BoiteCondition(QDialog):
    """Compose un blocage ou une vitesse initiale pour le modèle ouvert (BD1–BD3).

    Après acceptation : `self.ajout` (rad_edition.AjoutCondition).
    """

    def __init__(self, modele, attente: list, genre: str, piece: int | None,
                 parent: QWidget | None = None, groupe: int | None = None,
                 noeuds=None) -> None:
        super().__init__(parent)
        from radcoeur import rad_edition
        self.ed = rad_edition
        self.modele = modele
        self.attente = list(attente)
        self.genre = genre
        self.noeuds = sorted(set(noeuds or ()))           # BD4
        self.ajout = None
        self.setWindowTitle(tr(TITRES[genre]))  # LG8-ok : marquer() dans TITRES
        self.resize(760, 620)
        colonne = QVBoxLayout(self)

        # --- cible ---------------------------------------------------------------
        self.choix_pieces = QRadioButton(tr("Pièces (un /GRNOD/PART est créé)"))
        self.choix_groupe = QRadioButton(tr("Groupe de nœuds existant"))
        cibles = QButtonGroup(self)
        cibles.addButton(self.choix_pieces)
        cibles.addButton(self.choix_groupe)
        self.choix_noeuds = QRadioButton(
            tr("Nœuds sélectionnés dans la vue ({nombre}) (un /GRNOD/NODE est créé)")
            .format(nombre=len(self.noeuds)))
        cibles.addButton(self.choix_noeuds)
        colonne.addWidget(self.choix_noeuds)
        colonne.addWidget(self.choix_pieces)
        self.liste_pieces = QListWidget()
        self.liste_pieces.setMaximumHeight(130)
        for numero, trouvee in sorted(modele.pieces.items()):
            ligne = QListWidgetItem(" · ".join(p for p in (str(numero), trouvee.titre) if p))
            ligne.setData(Qt.UserRole, numero)
            ligne.setFlags(ligne.flags() | Qt.ItemIsUserCheckable)
            ligne.setCheckState(Qt.Unchecked)
            self.liste_pieces.addItem(ligne)
        colonne.addWidget(self.liste_pieces)
        colonne.addWidget(self.choix_groupe)
        self.liste_groupes = QComboBox()
        texte = modele.texte_modifie(self.attente)
        for carte in modele.cartes:
            if carte.famille == "GRNOD" and carte.identifiant is not None:
                self.liste_groupes.addItem(carte.libelle(), carte.identifiant)
        colonne.addWidget(self.liste_groupes)

        # --- valeurs ---------------------------------------------------------------
        formulaire = QFormLayout()
        self.titre = QLineEdit()
        self.titre.setPlaceholderText(self.ed.TITRES_PAR_DEFAUT[genre])
        formulaire.addRow(tr("Titre :"), self.titre)
        unites = self.ed.unites_du_begin(texte)
        self.cases: list[QCheckBox] = []
        self.vitesses: list[QLineEdit] = []
        if genre == self.ed.BCS:
            rangee = QHBoxLayout()
            for nom in self.ed.DDL:
                case = QCheckBox(nom)
                case.setChecked(nom.startswith("T"))
                case.toggled.connect(self.rafraichir)
                rangee.addWidget(case)
                self.cases.append(case)
            rangee.addStretch(1)
            formulaire.addRow(tr("Bloqués :"), rangee)
        else:
            unite = f"{unites[1]}/{unites[2]}" if unites else "?"
            for axe in ("Vx", "Vy", "Vz"):
                saisie = QLineEdit()
                saisie.setPlaceholderText(tr("vide = 0"))
                saisie.textChanged.connect(self.rafraichir)
                self.vitesses.append(saisie)
                formulaire.addRow(f"{axe} [{unite}] :", saisie)
        self.etiquette_unites = QLabel(
            tr("Unités du deck (/BEGIN) : {masse} {longueur} {temps}. Les valeurs sont écrites "
               "telles quelles, sans conversion.").format(masse=unites[0], longueur=unites[1],
                                                         temps=unites[2])
            if unites else tr("Unités du deck illisibles dans /BEGIN : vérifiez les valeurs "
                              "saisies, elles sont écrites telles quelles."))
        self.etiquette_unites.setWordWrap(True)
        self.etiquette_unites.setProperty("role", "note" if unites else "avertissement")
        colonne.addLayout(formulaire)
        colonne.addWidget(self.etiquette_unites)

        # --- aperçu -------------------------------------------------------------------
        self.apercu = QPlainTextEdit()
        self.apercu.setReadOnly(True)
        self.apercu.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.apercu.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        colonne.addWidget(self.apercu, 1)
        self.motif = QLabel()
        self.motif.setWordWrap(True)
        self.motif.setProperty("role", "avertissement")
        colonne.addWidget(self.motif)
        self.boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.boutons.button(QDialogButtonBox.Ok).setText(tr("Mettre en attente"))
        self.boutons.accepted.connect(self.accept)
        self.boutons.rejected.connect(self.reject)
        colonne.addWidget(self.boutons)

        # BD3, BD4 : cible préremplie.
        if self.noeuds:
            self.choix_noeuds.setChecked(True)
        elif groupe is not None and self.liste_groupes.findData(groupe) >= 0:
            self.choix_groupe.setChecked(True)
            self.liste_groupes.setCurrentIndex(self.liste_groupes.findData(groupe))
        else:
            self.choix_pieces.setChecked(True)
            if piece is not None:
                self.cocher([piece])
        self.choix_groupe.setEnabled(self.liste_groupes.count() > 0)
        self.choix_noeuds.setEnabled(bool(self.noeuds))
        self.choix_groupe.toggled.connect(self.rafraichir)
        self.choix_pieces.toggled.connect(self.rafraichir)
        self.liste_pieces.itemChanged.connect(self.rafraichir)
        self.liste_groupes.currentIndexChanged.connect(self.rafraichir)
        self.titre.textChanged.connect(self.rafraichir)
        self.rafraichir()

    # --- saisie (aussi pour les tests) -------------------------------------------------

    def cocher(self, numeros: list[int], coche: bool = True) -> None:
        """Coche (ou décoche) des pièces dans la liste."""
        for rang in range(self.liste_pieces.count()):
            ligne = self.liste_pieces.item(rang)
            if ligne.data(Qt.UserRole) in numeros:
                ligne.setCheckState(Qt.Checked if coche else Qt.Unchecked)

    def pieces(self) -> list[int]:
        return [self.liste_pieces.item(r).data(Qt.UserRole) for r in range(self.liste_pieces.count())
                if self.liste_pieces.item(r).checkState() == Qt.Checked]

    def composer(self):
        """AjoutCondition pour la saisie actuelle (lève ErreurEdition)."""
        par_pieces = self.choix_pieces.isChecked()
        par_groupe = self.choix_groupe.isChecked()
        return self.ed.composer_condition(
            self.modele, self.attente, self.genre, self.titre.text(),
            pieces=self.pieces() if par_pieces else (),
            groupe=self.liste_groupes.currentData() if par_groupe else None,
            noeuds=self.noeuds if self.choix_noeuds.isChecked() else (),
            ddl=tuple(c.isChecked() for c in self.cases),
            vitesse=tuple(s.text() for s in self.vitesses) or ("", "", ""))

    def rafraichir(self, *_arguments) -> None:
        """Recompose et montre le texte, ou le motif (BD1)."""
        self.liste_pieces.setEnabled(self.choix_pieces.isChecked())
        self.liste_groupes.setEnabled(self.choix_groupe.isChecked())
        try:
            ajout = self.composer()
        except self.ed.ErreurEdition as erreur:
            self.apercu.setPlainText("")
            self.motif.setText(str(erreur))
            self.boutons.button(QDialogButtonBox.Ok).setEnabled(False)
            return
        self.apercu.setPlainText(ajout.texte)
        self.motif.setText("")
        self.boutons.button(QDialogButtonBox.Ok).setEnabled(True)

    def accept(self) -> None:  # noqa: N802
        """Garde l'ajout composé (BD2) ; refuse en silence s'il y a un motif."""
        try:
            self.ajout = self.composer()
        except self.ed.ErreurEdition as erreur:
            self.motif.setText(str(erreur))
            self.ajout = None
            return
        super().accept()
