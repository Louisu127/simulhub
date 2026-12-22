# -*- coding: utf-8 -*-
"""SimulHub — hub_gui_articulations.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-22, M9 : un geste = un bilan, nom déjà pris refusé) ; 1.0 (2026-12-22, M6 : fiche des articulations et des ressorts)

ROLE : la fiche d'une ligne « articulation » de l'onglet Modèle. Règles, unités
et cartes : mailleur/hub_articulations.py (AR1–AR5). Appelée par
bureau/hub_gui_definitions.py, qui range la ligne et dit ses problèmes.

INVARIANTS
----------
AG1 Aucune règle métier ici : la fiche écrit des textes dans la ligne, la
    validation est celle des définitions (GD3).
AG2 Le tableau ne montre que les degrés LIBRES du genre. Les valeurs d'un degré
    qui n'est plus libre sont gardées dans la fiche ouverte seulement, pas
    dans l'étude.
AG3 L'axe et les degrés libres sont dessinés au point A : flèche pour une
    translation, flèche courbe pour une rotation.
"""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QHeaderView, QLineEdit, QTableWidget, QTableWidgetItem,
)

from bureau.hub_gui_regroupement import groupe
from bureau.hub_gui_reperes import BoutonRepere
from coeur.hub_langue import marquer, tr
from mailleur import hub_articulations as ha

__version__ = "1.1"

ENTETES = {"masse": marquer("Masse (Mg)"), "raideur": marquer("Raideur"), "amortissement": marquer("Amortissement"),
           "min": marquer("Butée basse"), "max": marquer("Butée haute"),
           "raideur_butee": marquer("Raideur de butée"), "frottement": marquer("Frottement")}


class FicheArticulation:
    """AG1. Genre, deux points, axe et réglages des degrés libres."""

    def __init__(self, branche):
        self.branche = branche
        self.chargement = False
        self.fiche, disposition, formulaire = branche._fiche(tr("ARTICULATION"))
        formulaire.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.nom = QLineEdit()
        self.nom.setMaxLength(100)
        self.nom.editingFinished.connect(self.modifier)
        formulaire.addRow(tr("Nom"), self.nom)
        self.actif = QCheckBox(tr("Active"))
        self.actif.toggled.connect(self.modifier)
        formulaire.addRow("", self.actif)
        self.genre = QComboBox()
        for genre, libelle in ha.LIBELLES.items():
            self.genre.addItem(tr(libelle), genre)  # LG8-ok : marquer()
        self.genre.currentIndexChanged.connect(self.modifier)
        formulaire.addRow(tr("Genre"), self.genre)
        self.points = {}
        for cote, libelle in (("a", tr("Point A")), ("b", tr("Point B"))):
            combo = self.points[cote] = QComboBox()
            combo.currentIndexChanged.connect(self.modifier)
            formulaire.addRow(libelle, combo)
        self.axe = QComboBox()
        self.axe.addItems(["X", "Y", "Z"])
        self.axe.currentIndexChanged.connect(self.modifier)
        formulaire.addRow(tr("Axe"), self.axe)
        self.repere = BoutonRepere(branche.onglet)
        self.repere.modifie.connect(self.modifier)
        disposition.addWidget(self.repere)
        formulaire = QFormLayout()
        formulaire.setRowWrapPolicy(QFormLayout.WrapLongRows)
        disposition.addLayout(formulaire)
        self.blocage = QLineEdit()
        self.blocage.setPlaceholderText(tr("automatique"))
        self.blocage.setToolTip(tr("Raideur des degrés bloqués (Kn). Vide : calculée par RADIOSS."))
        self.blocage.editingFinished.connect(self.modifier)
        formulaire.addRow(tr("Raideur de blocage (N/mm)"), self.blocage)
        self.tableau = QTableWidget()
        self.tableau.verticalHeader().setMinimumWidth(28)
        self.tableau.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tableau.itemChanged.connect(self.modifier)
        disposition.addWidget(self.tableau)
        self.etiquette = branche.onglet._texte(disposition, note=True)
        disposition.addStretch(1)
        branche.onglet.fiches.addWidget(self.fiche)

    def poser(self, ligne: dict) -> None:
        """Affiche la ligne sans la modifier."""
        self.chargement = True
        try:
            self.nom.setText(ligne["nom"])
            self.actif.setChecked(ligne["actif"])
            self.genre.setCurrentIndex(max(self.genre.findData(ligne["genre"]), 0))
            corps = self.branche.definitions.corps_des_points()
            entrees = [(r["nom"] + (f"   [{corps[r['nom'].lower()]}]" if r["nom"].lower() in corps else ""),
                        r["nom"], r["actif"]) for r in self.branche.definitions.references]
            for cote, combo in self.points.items():
                self.branche._poser_combo(combo, entrees, ligne[cote], vide=tr("(choisir)"))
            self.axe.setCurrentText(ligne["axe"])
            self.repere.poser(ligne.get("repere"))
            self.blocage.setText(ligne["blocage"])
            self._poser_tableau(ligne)
        finally:
            self.chargement = False

    def _poser_tableau(self, ligne: dict) -> None:
        """AG2. Une ligne par degré libre du genre."""
        genre = ligne["genre"] if ligne["genre"] in ha.GENRES else ha.PIVOT
        degres, champs = ha.degres(genre), ha.champs(genre)
        self.tableau.clear()
        self.tableau.setRowCount(len(degres))
        self.tableau.setColumnCount(len(champs))
        self.tableau.setHorizontalHeaderLabels([tr(ENTETES[c]) for c in champs])  # LG8-ok : marquer()
        self.tableau.setVerticalHeaderLabels(["" if d == ha.CLE_RESSORT else d for d in degres])
        for i, degre in enumerate(degres):
            for j, champ in enumerate(champs):
                self.tableau.setItem(i, j, QTableWidgetItem(ligne["reglages"].get(degre, {}).get(champ, "")))
        self.tableau.setVisible(bool(degres))
        self.tableau.setFixedHeight(56 + 30 * max(len(degres), 1))
        ressort = genre == ha.RESSORT
        for objet in (self.axe, self.repere, self.blocage):
            objet.setEnabled(not ressort)
        libres = ", ".join(degres) if degres and not ressort else tr("aucun")
        self.etiquette.setText(
            tr("Le ressort agit le long de la ligne A–B. Unités : Mg, N/mm, N·s/mm.") if ressort else
            tr("Degrés libres dans le repère local, X étant l'axe choisi : {libres}. Unités : N/mm et N·s/mm en "
               "translation, N·mm/rad et N·mm·s/rad en rotation, butées en mm ou en degrés. Vide : zéro.").format(
                   libres=libres)
            + "\n" + tr("Placez les deux points au même endroit. Chacun appartient à un corps rigide /RBODY, comme "
                        "point maître ou comme point entraîné. Format écrit d'après la documentation, à vérifier "
                        "dans le Starter."))

    @groupe
    def modifier(self, *_args) -> None:
        """Range la fiche dans la ligne (GD2)."""
        b = self.branche
        if self.chargement or b._remplissage or b.onglet.fiches.currentWidget() is not self.fiche:
            return
        ligne = b.ligne(b.courante)
        if ligne is None or "blocage" not in ligne:
            return
        ancien = ligne["genre"]
        genre = self.genre.currentData()
        reglages = {}
        if genre == ancien:
            for i, degre in enumerate(ha.degres(genre)):
                reglages[degre] = {c: self.tableau.item(i, j).text() if self.tableau.item(i, j) else ""
                                   for j, c in enumerate(ha.champs(genre))}
        else:                                                       # garder ce qui reste libre
            reglages = {d: v for d, v in ligne["reglages"].items() if d in ha.degres(genre)}
        neuve = ha.articulation(b._nom_saisi(self.nom, ligne), genre, self.points["a"].currentData() or "",
                                self.points["b"].currentData() or "", self.axe.currentText(), self.repere.valeur,
                                self.blocage.text(), reglages, self.actif.isChecked())
        if neuve == ligne:
            b.maj_bandeau()                                          # un nom refusé est dit (GD17)
            return
        ligne.clear()
        ligne.update(neuve)
        if genre != ancien:
            self.chargement = True
            self._poser_tableau(ligne)
            self.chargement = False
        b._ranger()
        b._montrer()
