# -*- coding: utf-8 -*-
"""SimulHub — hub_gui_proprietes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-26, cartes préremplies) ; 1.2 (2026-12-22, M9 : un geste = un bilan, nom déjà pris refusé) ; 1.1 (2026-12-22, M6 : choix documentés des indicateurs de contact, GP4) ; 1.0 (2026-12-20)

GP1 La fiche utilise les pièces du choix 3D et les mécanismes de la branche
    Modèle pour le surlignage, les pièces orphelines et le stockage .shm.
GP2 Le dialogue ne modifie ni la bibliothèque ni la recette. Une case vide
    reprend la valeur de la source. Seule la validation modifie l'étude.
GP3 Les paramètres et unités proviennent du schéma RadEdit. L'édition brute
    des cartes reste dans RadEdit Legacy.
GP4 (1.1) Un indicateur de contact (Inacti, Idel, Istf…) propose les valeurs
    documentées dans le .cfg, avec leur libellé d'origine en anglais. La
    saisie reste libre : ces listes sont parfois incomplètes (K18).
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHeaderView, QInputDialog, QLabel,
    QLineEdit, QMessageBox, QPushButton, QTableWidget, QVBoxLayout,
)

from bureau.hub_gui_regroupement import groupe
from coeur.hub_langue import tr
from mailleur import hub_definitions_cao as dc, hub_proprietes as hp

__version__ = "1.3"


class FichePropriete:
    """GP1. Propriété commune à plusieurs volumes du modèle."""

    def __init__(self, branche):
        self.branche = branche
        self.chargement = False
        self.fiche, disposition, formulaire = branche._fiche(tr("PROPRIÉTÉ SOLIDE"))
        formulaire.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.nom = QLineEdit()
        self.nom.setMaxLength(100)
        self.nom.editingFinished.connect(self.modifier)
        formulaire.addRow(tr("Nom"), self.nom)
        self.actif = QCheckBox(tr("Active"))
        self.actif.toggled.connect(self.modifier)
        formulaire.addRow("", self.actif)
        self.liste = branche._liste_pieces()
        self.liste.itemChanged.connect(self.modifier)
        disposition.addWidget(self.liste)
        bouton = QPushButton(tr("Affecter le choix 3D"))
        bouton.clicked.connect(self.affecter)
        disposition.addWidget(bouton)
        bouton = QPushButton(tr("Cartes préremplies…"))
        bouton.clicked.connect(lambda: self.importer_carte())
        disposition.addWidget(bouton)
        self.choix, self.champs = {}, {}
        branche.onglet._surtitre(disposition, tr("FORMULATION"))
        formulaire = QFormLayout()
        formulaire.setRowWrapPolicy(QFormLayout.WrapLongRows)
        disposition.addLayout(formulaire)
        for cle, valeurs in hp.CHOIX.items():
            combo = self.choix[cle] = QComboBox()
            combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(18)
            for code, libelle in valeurs.items():
                texte = tr(libelle) if "×" not in libelle else libelle  # LG8-ok : marquer()
                combo.addItem(f"{code} · {texte}" if code else texte, code)
            combo.currentIndexChanged.connect(self.modifier)
            formulaire.addRow(cle, combo)
        for cle, libelle in hp.REELS.items():
            if cle == "Vdef_min":
                branche.onglet._surtitre(disposition, tr("SUPPRESSION DES ÉLÉMENTS"))
                branche.onglet._texte(disposition, note=True).setText(
                    tr("Zéro désactive le seuil. Ces critères géométriques s’ajoutent à la rupture du matériau."))
                formulaire = QFormLayout()
                formulaire.setRowWrapPolicy(QFormLayout.WrapLongRows)
                disposition.addLayout(formulaire)
            champ = self.champs[cle] = QLineEdit()
            champ.setToolTip(cle)
            champ.editingFinished.connect(self.modifier)
            formulaire.addRow(tr(libelle), champ)  # LG8-ok : marquer()
        bouton = QPushButton(tr("Rétablir les réglages par défaut"))
        bouton.clicked.connect(self.retablir)
        disposition.addWidget(bouton)
        disposition.addStretch(1)
        branche.onglet.fiches.addWidget(self.fiche)

    def regler(self, reglages):
        self.chargement = True
        try:
            for cle, combo in self.choix.items():
                combo.setCurrentIndex(combo.findData(reglages[cle]))
            for cle, champ in self.champs.items():
                champ.setText(str(reglages[cle]))
            self.actualiser()
        finally:
            self.chargement = False

    def actualiser(self):
        solid = self.choix["Isolid"].currentData()
        self.choix["Icpre"].setEnabled(solid in (0, 14, 17, 24))
        self.choix["Inpts"].setEnabled(solid in (0, 14, 16))
        self.choix["Itetra4"].setEnabled(solid != 16)
        self.choix["Itetra10"].setEnabled(solid != 16)
        self.champs["dn"].setEnabled(solid in (0, 24))
        self.champs["h"].setEnabled(solid in (1, 2))
        for combo in self.choix.values():
            combo.setToolTip(combo.currentText())

    def poser(self, ligne):
        self.nom.setText(ligne["nom"])
        self.actif.setChecked(ligne["actif"])
        self.branche._cocher_pieces(self.liste, ligne["pieces"])
        self.regler(ligne["reglages"])

    def importer_carte(self, chemin=None, rang=None):
        """Applique les réglages de la carte, sans changer l'affectation."""
        b = self.branche
        if b.onglet.fiches.currentWidget() is not self.fiche or b.ligne(b.courante) is None:
            return False
        if chemin is None:
            chemin, _ = QFileDialog.getOpenFileName(self.fiche, tr("Cartes préremplies…"),
                                                     "", "JSON (*.json)")
            if not chemin:
                return False
        try:
            cartes = hp.lire_cartes_solides(chemin)
        except hp.ErreurPropriete as erreur:
            QMessageBox.warning(self.fiche, tr("Import impossible"), str(erreur))
            return False
        if not cartes:
            QMessageBox.information(self.fiche, tr("Cartes préremplies…"),
                                    tr("Aucune carte de propriété solide compatible dans ce fichier."))
            return False
        if rang is None:
            noms = [f"{i + 1} · {c['nom']}" for i, c in enumerate(cartes)]
            nom, ok = QInputDialog.getItem(self.fiche, tr("Cartes préremplies…"),
                                           tr("Nom"), noms, 0, False)
            if not ok:
                return False
            rang = noms.index(nom)
        if not 0 <= rang < len(cartes):
            return False
        self.regler(cartes[rang]["reglages"])
        self.modifier()
        return True

    def retablir(self):
        self.regler(hp.DEFAUTS)
        self.modifier()

    def affecter(self):
        tags = self.branche._pieces_choisies()
        if tags:
            self.branche._cocher_pieces(self.liste, tags)
            self.modifier()

    @groupe
    def modifier(self, *_args):
        b = self.branche
        if self.chargement or b._remplissage or b.onglet.fiches.currentWidget() is not self.fiche:
            return
        ligne = b.ligne(b.courante)
        if ligne is None or "reglages" not in ligne:
            return
        self.actualiser()
        reglages = {cle: combo.currentData() for cle, combo in self.choix.items()}
        reglages.update({cle: champ.text().strip() for cle, champ in self.champs.items()})
        ligne.update(nom=b._nom_saisi(self.nom, ligne), pieces=b._cochees(self.liste),
                     actif=self.actif.isChecked(), reglages=reglages)
        b._ranger()
        b._montrer()


class ChampChoix(QComboBox):
    """GP4. Liste modifiable qui se lit et s'écrit comme un QLineEdit."""

    SEPARATEUR = "  ·  "

    def __init__(self, choix: dict):
        super().__init__()
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.NoInsert)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(16)
        self.addItem("", "")
        for valeur, libelle in sorted(choix.items()):
            # « 5: the main segment… » : la valeur est déjà devant.
            propre = libelle.removeprefix(f"{valeur}").lstrip(" :")
            self.addItem(f"{valeur}{self.SEPARATEUR}{propre}", str(valeur))
            self.setItemData(self.count() - 1, propre, Qt.ToolTipRole)
        largeur = max(self.fontMetrics().horizontalAdvance(self.itemText(i)) for i in range(self.count()))
        self.view().setMinimumWidth(min(largeur + 40, 900))
        # La valeur est au début du texte : c'est elle qui doit rester visible.
        self.currentIndexChanged.connect(self._debut)

    def _debut(self, *_args) -> None:
        self.lineEdit().setCursorPosition(0)

    def text(self) -> str:
        return self.currentText().split(self.SEPARATEUR.strip())[0].strip()

    def setText(self, texte: str) -> None:  # noqa: N802 — même nom que QLineEdit
        rang = self.findData(texte.strip())
        if rang >= 0:
            self.setCurrentIndex(rang)
        else:
            self.setCurrentIndex(-1)
            self.setEditText(texte)

    def clear(self) -> None:
        """Vide la saisie, pas la liste."""
        self.setCurrentIndex(0)


class Parametres(QDialog):
    """GP2, GP3. Comparaison des valeurs du catalogue et de l'étude."""

    def __init__(self, parent, ligne, specs, defauts, schema=None, options=None, choix=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Paramètres de l’étude · {nom}").format(nom=ligne["nom"]))
        self.resize(760, 500)
        self.schema, self.specs = schema, specs
        self.champs, self.cases = {}, {}
        disposition = QVBoxLayout(self)
        note = QLabel(tr("Laissez une cellule vide pour conserver la valeur de la bibliothèque."))
        note.setWordWrap(True)
        disposition.addWidget(note)
        table = QTableWidget(len(specs), 4)
        table.setHorizontalHeaderLabels([tr("Paramètre"), tr("Bibliothèque"), tr("Étude"), tr("Unité")])
        table.verticalHeader().hide()
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        table.setColumnWidth(2, 220 if choix else 100)
        disposition.addWidget(table)
        locaux = ligne.get("parametres", {})
        perimes = set(locaux) - specs.keys()
        for i, (cle, spec) in enumerate(specs.items()):
            documentes = (choix or {}).get(cle)
            champ = self.champs[cle] = ChampChoix(documentes) if documentes else QLineEdit()
            if cle in locaux:
                if spec.unite == locaux[cle]["unite"]:
                    champ.setText(locaux[cle]["valeur"])
                else:
                    perimes.add(cle)
            aide = f"{cle} · {spec.description}"
            if getattr(spec, "valeurs_admises", ()):
                aide += " (" + ", ".join(map(str, spec.valeurs_admises)) + ")"
            valeur = defauts.get(cle)
            for j, widget in enumerate((QLabel(spec.libelle), QLabel("—" if valeur is None else str(valeur)),
                                        champ, QLabel(spec.unite))):
                widget.setToolTip(aide)
                table.setCellWidget(i, j, widget)
        table.resizeRowsToContents()
        for cle, option in (options or {}).items():
            case = self.cases[cle] = QCheckBox(option.libelle)
            case.setChecked(cle not in ligne.get("exclusions", []))
            for element in option.elements:
                if element in self.champs:
                    champ = self.champs[element]
                    champ.setEnabled(case.isChecked())
                    case.toggled.connect(champ.setEnabled)
            disposition.addWidget(case)
        perimes.update(set(ligne.get("exclusions", [])) - self.cases.keys())
        if perimes:
            avertissement = QLabel(tr("Réglages devenus incompatibles, retirés à la validation · {cles}").format(
                cles=", ".join(sorted(perimes))))
            avertissement.setWordWrap(True)
            disposition.addWidget(avertissement)
        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.addButton(tr("Rétablir les valeurs de la bibliothèque"), QDialogButtonBox.ResetRole).clicked.connect(
            self.retablir)
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        disposition.addWidget(boutons)

    def retablir(self):
        for champ in self.champs.values():
            champ.clear()
        for case in self.cases.values():
            case.setChecked(True)

    def lire(self):
        valeurs = {cle: dict(valeur=champ.text().strip(), unite=self.specs[cle].unite)
                   for cle, champ in self.champs.items() if champ.isEnabled() and champ.text().strip()}
        dc.valeurs_locales(valeurs, self.specs, self.schema)
        return valeurs, sorted(cle for cle, case in self.cases.items() if not case.isChecked())

    def accept(self):
        try:
            self.lire()
        except dc.ErreurDefinitions as exc:
            QMessageBox.warning(self, self.windowTitle(), str(exc))
            return
        super().accept()


def _choix_documentes(branche, recette) -> dict:
    """GP4. {paramètre entier: {valeur: libellé}} lus dans le catalogue installé."""
    from radcoeur import rad_contacts as rk
    catalogue = getattr(branche.ressources(), "catalogue", None)
    if catalogue is None or not isinstance(recette, rk.Contact):
        return {}
    return {p.nom: trouves for p in recette.parametres
            if p.type == "entier" and (trouves := rk.choix_du_parametre(recette, catalogue, p.nom))}


def dialogue_parametres(branche, ligne):
    """GP3. Construire la fiche dans les unités de la bibliothèque courante."""
    if "recette" in ligne:
        recette = next((r for r in branche._recettes() if r.nom == ligne["recette"]), None)
        if recette is None:
            raise dc.ErreurDefinitions(tr("Choisissez une recette disponible."))
        parametres = getattr(recette, "parametres", ())
        return Parametres(branche.onglet, ligne, {p.nom: p for p in parametres},
                          {p.nom: p.defaut for p in parametres}, choix=_choix_documentes(branche, recette))
    from radcoeur import rad_materiaux as rm
    schema = getattr(branche.ressources(), "schema", None)
    bib = next((m for m in branche._materiaux_bib() if m.nom == ligne["materiau"]), None)
    if schema is None or bib is None:
        raise dc.ErreurDefinitions(tr("Choisissez un matériau disponible."))
    loi = ligne["loi"] or dc.loi_par_defaut(schema, bib)
    noms = (loi, ligne["rupture"], ligne["viscosite"])
    specs, options = dc.parametres_materiau(schema, bib, noms)
    defauts = {cle: rm.valeur_convertie(schema, cle, bib.valeurs[cle]) for cle in specs if cle in bib.valeurs}
    return Parametres(branche.onglet, ligne, specs, defauts, schema, options)
