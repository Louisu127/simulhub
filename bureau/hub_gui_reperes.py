# -*- coding: utf-8 -*-
"""SimulHub — RL3. Éditeur partagé des repères locaux fixes.
VERSION : 1.1 (2026-12-22, copie depuis une articulation) ; 1.0 (2026-12-21)
"""
from copy import deepcopy
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                               QGridLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout)
from coeur.hub_langue import tr
from mailleur import hub_reperes as rp

__version__ = "1.1"


class DialogueRepere(QDialog):
    def __init__(self, parent, onglet, valeur):
        super().__init__(parent)
        self.setWindowTitle(tr("Repère cartésien fixe"))
        cadre = QVBoxLayout(self)
        self.local = QCheckBox(tr("Utiliser un repère local"))
        self.local.setChecked(valeur is not None)
        cadre.addWidget(self.local)
        self.sources = QComboBox()
        self.sources.addItem(tr("Saisie libre (mm)"), None)
        modele = getattr(onglet, "modele", None)
        if modele:
            for s in modele.selections:
                if len(s.points) == 3 and not s.a_reparer() and all(p.point is not None for p in s.points):
                    self.sources.addItem(s.nom, [list(p.point) for p in s.points])
            for c in [*modele.definitions.get("conditions", []), *modele.definitions.get("articulations", []),
                      *modele.calcul.charges]:
                if c.get("repere") is not None:
                    self.sources.addItem(tr("Copier depuis « {nom} »").format(nom=c["nom"]), c["repere"])
        cadre.addWidget(self.sources)
        aide = QLabel(tr("Trois sommets dans l’ordre O, Y, Z ou coordonnées globales en mm. "
                         "La direction OZ est prioritaire. Les coordonnées restent fixes après modification de la CAO."))
        aide.setWordWrap(True)
        cadre.addWidget(aide)
        grille = QGridLayout()
        cadre.addLayout(grille)
        self.champs = []
        for j, axe in enumerate("XYZ", 1):
            grille.addWidget(QLabel(axe), 0, j)
        for i, nom in enumerate((tr("Origine O"), tr("Point Y"), tr("Point Z")), 1):
            grille.addWidget(QLabel(nom), i, 0)
            champs = [QLineEdit() for _ in range(3)]
            self.champs.append(champs)
            for j, champ in enumerate(champs, 1):
                grille.addWidget(champ, i, j)
                champ.textChanged.connect(self.actualiser)
                champ.textEdited.connect(lambda: self.sources.setCurrentIndex(0))
        self.apercu = QLabel()
        self.apercu.setWordWrap(True)
        cadre.addWidget(self.apercu)
        self.boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        cadre.addWidget(self.boutons)
        self.boutons.accepted.connect(self.accept)
        self.boutons.rejected.connect(self.reject)
        self.local.toggled.connect(self.actualiser)
        self.sources.currentIndexChanged.connect(lambda: self.remplir(self.sources.currentData()))
        self.remplir(valeur if valeur is not None else [[0, 0, 0], [0, 1, 0], [0, 0, 1]])

    def remplir(self, points):
        if points is None:
            return
        try:
            xyz = rp.coordonnees(points)
        except ValueError:
            xyz = [[""] * 3] * 3
        for champs, point in zip(self.champs, xyz):
            for champ, v in zip(champs, point):
                champ.setText(str(v))
        self.actualiser()

    def valeur(self):
        if self.local.isChecked():
            return rp.coordonnees([[c.text() for c in ligne] for ligne in self.champs]).tolist()
        return None

    def actualiser(self):
        actif = self.local.isChecked()
        self.sources.setEnabled(actif)
        for ligne in self.champs:
            for champ in ligne:
                champ.setEnabled(actif)
        try:
            axes = rp.base(self.valeur())
            texte = "\n".join(a + "′ = " + "   ".join(f"{v:.6g}" for v in axe)
                              for a, axe in zip("XYZ", axes))
            valide = True
        except ValueError as exc:
            texte, valide = str(exc), False
        self.apercu.setText(texte if actif else tr("Repère global"))
        self.boutons.button(QDialogButtonBox.Ok).setEnabled(valide)


class BoutonRepere(QPushButton):
    modifie = Signal()

    def __init__(self, onglet, valeur=None):
        super().__init__()
        self.onglet = onglet
        self.poser(valeur)
        self.clicked.connect(self.editer)

    def poser(self, valeur):
        self.valeur = deepcopy(valeur)
        self.setText(tr("Repère global…") if valeur is None else tr("Repère local fixe…"))

    def appliquer(self, ligne):
        if self.valeur is None or ligne["genre"] == "PLOAD":
            ligne.pop("repere", None)
        else:
            ligne["repere"] = deepcopy(self.valeur)

    def editer(self):
        dialogue = DialogueRepere(self, self.onglet, self.valeur)
        if dialogue.exec():
            self.poser(dialogue.valeur())
            self.modifie.emit()
