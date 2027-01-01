# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_detonation.py — Lot 1b : boîte de détonation /DFS
VERSION : 1.0 (2027-01-02)
================================================================================

ROLE DU MODULE
--------------
Boîte « Détonation ponctuelle (/DFS/DETPOINT) » et « Détonation plane
(/DFS/DETPLAN) » de la page Modèle : choisir la cible (coordonnées, nœud,
groupe de nœuds existant ou nœuds sélectionnés dans la vue), le matériau
explosif et le temps d'amorçage, voir la carte composée, puis la METTRE EN
ATTENTE (rien n'est écrit ici).

PLACE DANS L'ARCHITECTURE
-------------------------
    radcoeur/rad_edition.py     composer_detonation, AjoutCondition (ED24)
    bureau/hub_gui_detonation.py CE MODULE : la boîte, en Qt (lot 1b)
    bureau/hub_gui_modele.py    PanneauEdition.ouvrir_detonation l'ouvre

INVARIANTS (repris de hub_gui_condition)
----------------------------------------
BD1 Aucune composition ici (GM1) : la boîte appelle
    rad_edition.composer_detonation à chaque saisie et montre son texte ou son
    motif ; « Mettre en attente » reste grisé tant qu'il y a un motif.
BD2 Rien n'est écrit : le résultat (`self.ajout`) est rendu au panneau, qui le
    met en attente ; l'écriture passe par Enregistrer (GM8).
BD3 Les valeurs sont dans les unités du deck, affichées à côté des champs
    (ED16) ; sans /BEGIN lisible, la boîte le dit mais ne bloque pas.
BD4 Des nœuds choisis à la souris (`noeuds`) proposent une cible dédiée,
    cochée d'avance ; un seul nœud passe par /DFS/DETPOINT/NODE côté cœur,
    plusieurs par /DFS/DETPOINT/SET + /GRNOD/NODE (ED24).
================================================================================
"""

from __future__ import annotations

from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QPlainTextEdit, QRadioButton, QVBoxLayout, QWidget,
)

from coeur.hub_langue import marquer, tr

__version__ = "1.0"

TITRES = {
    "DETPOINT": marquer("Détonation ponctuelle (/DFS/DETPOINT)"),
    "DETPLAN": marquer("Détonation plane (/DFS/DETPLAN)"),
}

# Genres de matériaux explosifs proposés en pré-sélection (LAW51 multimatière
# compris) ; l'utilisateur garde la main via le champ ID.
_GENRES_EXPLOSIFS = ("LAW5", "JWL", "LAW97", "LAW51", "MULTIMAT")


class BoiteDetonation(QDialog):
    """Compose une détonation /DFS pour le modèle ouvert (BD1–BD4).

    Après acceptation : `self.ajout` (rad_edition.AjoutCondition, genre
    DETPOINT ou DETPLAN, identifiant famille DFS).
    """

    def __init__(self, modele, attente: list, genre: str,
                 parent: QWidget | None = None, groupe: int | None = None,
                 noeuds=None, materiau: int | str | None = None) -> None:
        super().__init__(parent)
        from radcoeur import rad_edition
        self.ed = rad_edition
        if genre not in self.ed.GENRES_DETONATION:
            raise ValueError(f"genre de détonation inconnu : {genre!r}")
        self.modele = modele
        self.attente = list(attente)
        self.genre = genre
        self.noeuds = sorted(set(int(n) for n in (noeuds or ())))
        self.ajout = None
        self.setWindowTitle(tr(TITRES[genre]))  # LG8-ok : marquer() dans TITRES
        self.resize(760, 640)
        colonne = QVBoxLayout(self)
        texte_debut = modele.texte_modifie(self.attente)

        # --- paramètres communs ---------------------------------------------------
        formulaire = QFormLayout()
        self.materiau = QLineEdit()
        self.materiau.setPlaceholderText(tr("ID du matériau explosif (LAW5, LAW97 ou LAW51)"))
        if materiau is not None and str(materiau).strip():
            self.materiau.setText(str(materiau))
        else:
            defaut = self._materiau_explosif_defaut()
            if defaut is not None:
                self.materiau.setText(str(defaut))
        formulaire.addRow(tr("Matériau :"), self.materiau)

        self.temps = QLineEdit("0")
        self.temps.setPlaceholderText(tr("temps d'amorçage TDET (défaut 0)"))
        formulaire.addRow(tr("Temps (µs) :"), self.temps)

        self.titre = QLineEdit()
        self.titre.setPlaceholderText(self.ed.TITRES_PAR_DEFAUT[genre])
        formulaire.addRow(tr("Titre (liste d'attente) :"), self.titre)
        colonne.addLayout(formulaire)

        # --- coordonnées ----------------------------------------------------------
        self.champs: dict[str, QLineEdit] = {}
        if genre == self.ed.DETPLAN:
            colonne.addWidget(self._rangee_triple(
                "Point du plan XP YP ZP :", ("x", "y", "z"), ("0", "0", "0")))
            colonne.addWidget(self._rangee_triple(
                "Normale NX NY NZ :", ("nx", "ny", "nz"), ("0", "0", "1")))
        else:
            # Cibles exclusives (comme BoiteCondition) ---------------------------
            self.choix_noeuds = QRadioButton(
                tr("Nœuds sélectionnés dans la vue ({nombre}) (groupe /GRNOD/NODE)")
                .format(nombre=len(self.noeuds)))
            self.choix_coord = QRadioButton(tr("Coordonnées du point (X, Y, Z)"))
            self.choix_noeud = QRadioButton(tr("Nœud du maillage (ID)"))
            self.choix_groupe = QRadioButton(tr("Groupe de nœuds existant (/GRNOD)"))
            cibles = QButtonGroup(self)
            for bouton in (self.choix_noeuds, self.choix_coord,
                           self.choix_noeud, self.choix_groupe):
                cibles.addButton(bouton)
                colonne.addWidget(bouton)

            self.rangee_coord = self._rangee_triple(
                "Coordonnées X Y Z :", ("x", "y", "z"), ("0", "0", "0"))
            colonne.addWidget(self.rangee_coord)

            self.rangee_noeud = QWidget()
            ligne_noeud = QHBoxLayout(self.rangee_noeud)
            ligne_noeud.setContentsMargins(20, 0, 0, 0)
            self.noeud = QLineEdit()
            self.noeud.setPlaceholderText(tr("ID du nœud (/NODE)"))
            ligne_noeud.addWidget(self.noeud)
            colonne.addWidget(self.rangee_noeud)

            self.liste_groupes = QComboBox()
            for carte in modele.cartes:
                if carte.famille == "GRNOD" and carte.identifiant is not None:
                    self.liste_groupes.addItem(carte.libelle(), carte.identifiant)
            self.rangee_groupe = QWidget()
            ligne_groupe = QHBoxLayout(self.rangee_groupe)
            ligne_groupe.setContentsMargins(20, 0, 0, 0)
            ligne_groupe.addWidget(self.liste_groupes)
            colonne.addWidget(self.rangee_groupe)

        # --- unités ---------------------------------------------------------------
        unites = self.ed.unites_du_begin(texte_debut)
        self.etiquette_unites = QLabel(
            tr("Unités du deck (/BEGIN) : {masse} {longueur} {temps}. Les valeurs sont écrites "
               "telles quelles, sans conversion.").format(masse=unites[0], longueur=unites[1],
                                                         temps=unites[2])
            if unites else tr("Unités du deck illisibles dans /BEGIN : vérifiez les valeurs "
                              "saisies, elles sont écrites telles quelles."))
        self.etiquette_unites.setWordWrap(True)
        self.etiquette_unites.setProperty("role", "note" if unites else "avertissement")
        colonne.addWidget(self.etiquette_unites)

        # --- aperçu ----------------------------------------------------------------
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

        # --- pré-sélection de la cible (BD3/BD4) -----------------------------------
        if genre == self.ed.DETPOINT:
            if self.noeuds:
                self.choix_noeuds.setChecked(True)
            elif groupe is not None and self.liste_groupes.findData(groupe) >= 0:
                self.choix_groupe.setChecked(True)
                self.liste_groupes.setCurrentIndex(self.liste_groupes.findData(groupe))
            else:
                self.choix_coord.setChecked(True)
            self.choix_noeuds.setEnabled(bool(self.noeuds))
            self.choix_groupe.setEnabled(self.liste_groupes.count() > 0)
            for bouton in (self.choix_noeuds, self.choix_coord, self.choix_noeud,
                           self.choix_groupe):
                bouton.toggled.connect(self.rafraichir)
            self.noeud.textChanged.connect(self.rafraichir)
            self.liste_groupes.currentIndexChanged.connect(self.rafraichir)
        for saisie in self.champs.values():
            saisie.textChanged.connect(self.rafraichir)
        self.materiau.textChanged.connect(self.rafraichir)
        self.temps.textChanged.connect(self.rafraichir)
        self.titre.textChanged.connect(self.rafraichir)
        self.rafraichir()

    # --- construction des rangées de trois champs ---------------------------------

    def _rangee_triple(self, libelle: str, cles: tuple[str, str, str],
                       defauts: tuple[str, str, str]) -> QWidget:
        rangee = QWidget()
        disposition = QHBoxLayout(rangee)
        disposition.setContentsMargins(0, 0, 0, 0)
        etiquette = QLabel(libelle)
        disposition.addWidget(etiquette)
        for cle, valeur in zip(cles, defauts):
            saisie = QLineEdit(valeur)
            saisie.setMaximumWidth(110)
            self.champs[cle] = saisie
            disposition.addWidget(saisie)
        disposition.addStretch(1)
        return rangee

    def _materiau_explosif_defaut(self) -> int | None:
        """Plus petit ID d'un matériau explosif du modèle, sinon None."""
        try:
            ids = [i for i, carte in self.modele.materiaux.items()
                    if any(g in (carte.genre or "").upper() for g in _GENRES_EXPLOSIFS)]
        except Exception:
            return None
        return min(ids) if ids else None

    # --- saisie (aussi pour les tests) ---------------------------------------------

    def valeurs(self, cles: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(self.champs[cle].text().strip() for cle in cles)

    def composer(self):
        """AjoutCondition DETPOINT/DETPLAN pour la saisie actuelle (lève ErreurEdition)."""
        kw = dict(materiau=self.materiau.text().strip(),
                  temps=self.temps.text().strip() or "0",
                  titre=self.titre.text())
        if self.genre == self.ed.DETPLAN:
            x, y, z = self.valeurs(("x", "y", "z"))
            nx, ny, nz = self.valeurs(("nx", "ny", "nz"))
            kw.update(x=x, y=y, z=z, nx=nx, ny=ny, nz=nz)
            return self.ed.composer_detonation(self.modele, self.attente, self.genre, **kw)

        if self.choix_coord.isChecked():
            x, y, z = self.valeurs(("x", "y", "z"))
            kw.update(x=x, y=y, z=z)
        elif self.choix_noeud.isChecked():
            kw["noeud"] = self.noeud.text().strip()
        elif self.choix_groupe.isChecked():
            kw["groupe"] = self.liste_groupes.currentData()
        else:
            kw["noeuds"] = self.noeuds
        return self.ed.composer_detonation(self.modele, self.attente, self.genre, **kw)

    def rafraichir(self, *_arguments) -> None:
        """Active les bons champs et recompose l'aperçu (BD1)."""
        if self.genre == self.ed.DETPOINT:
            self.rangee_coord.setEnabled(self.choix_coord.isChecked())
            self.rangee_noeud.setEnabled(self.choix_noeud.isChecked())
            self.rangee_groupe.setEnabled(self.choix_groupe.isChecked())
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
