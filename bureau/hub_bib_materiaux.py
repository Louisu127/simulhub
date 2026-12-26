# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — bureau/hub_bib_materiaux.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-26, données documentaires visibles) ; 1.1 (2026-12-21, profils et saisie guidée) ; 1.0 (2026-12-19 : éditeur de la bibliothèque de matériaux sorti de
          RadEdit (rad_gui 0.21), partagé par SimulHub et RadEdit Legacy)
================================================================================

ROLE DU MODULE
--------------
Éditeur de la bibliothèque de matériaux de l'utilisateur
(`outils/RadEdit/rad_materiaux.json`) : créer, modifier, supprimer,
importer et exporter des matériaux, sans écrire de JSON. Ouvert par :
  - la page Modèle de SimulHub (hub_gui_modele, GM13) ;
  - RadEdit Legacy (menu Carte, rad_gui), qui le ré-exporte sous son ancien
    nom `rad_gui.BoiteBibliotheque`.

Choix de Louis (2026-12-19, carte de choix) : les éditeurs de RadEdit sont
DÉPLACÉS ici et traduits en français (catalogue anglais = textes d'origine),
plutôt que réécrits ou ouverts tels quels depuis RadEdit.

Il ne contient AUCUNE logique de langage RADIOSS ni de format : contrôles,
lecture, écriture, import et export passent par radcoeur.rad_materiaux
(M1 à M11). Le code vient de rad_gui 0.21 (G12, G14, G17, G19), sans
changement de comportement sauf BL1 et BL2.

PLACE DANS L'ARCHITECTURE
-------------------------
    radcoeur/rad_materiaux.py   schéma, bibliothèque, import, export (M1–M12)
    radcoeur/rad_ressources.py  empreinte d'une bibliothèque (RS5)
    bureau/hub_bib_materiaux.py CE MODULE : l'éditeur, en Qt
    bureau/hub_gui_modele.py    page Modèle (atelier AtelierModele)
    outils/RadEdit/rad_gui.py   RadEdit Legacy (atelier = sa fenêtre)

INVARIANTS
----------
BL1 L'ATELIER. La boîte ne connaît ni SimulHub ni RadEdit : elle lit dans un
    « atelier » `schema`, `chemin_bibliotheque`, `materiaux` (qu'elle met à
    jour après relecture), `enregistrer_materiaux(liste) -> bool`, et, si
    présents, `dossier_echange()` (dossier proposé à l'import / export).
    Par défaut, l'atelier est le parent (fenêtre de RadEdit).
BL2 DEUX ÉDITEURS SUR LE MÊME FICHIER. À l'ouverture, la bibliothèque est
    RELUE sur le disque et son empreinte notée (rad_ressources RS5).
    « Enregistrer » est REFUSÉ si le fichier a changé depuis (SimulHub et
    RadEdit ouverts ensemble) : rien n'est écrit, le message propose
    d'exporter ses matériaux pour les réimporter après réouverture.
BL3 Rien n'est écrit avant « Enregistrer » ; la boîte travaille sur une
    COPIE ; une valeur illisible bloque en nommant le champ (G12, G14, G17,
    G19 de rad_gui, repris tels quels). Fermer avec des modifications demande
    confirmation.
BL4 Textes en français, marqués pour la traduction (hub_langue). RadEdit
    Legacy installe la langue de SimulHub au démarrage (G21 de rad_gui).
================================================================================
"""

from __future__ import annotations

import copy
import math
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
    QHeaderView, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
    QPushButton, QScrollArea, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from coeur.hub_langue import marquer, tr
from radcoeur import rad_materiaux, rad_ressources
from radcoeur.rad_cartes import ErreurRadEdit

__version__ = "1.2"

# Rouge lisible sur fond clair comme sur fond sombre.
COULEUR_PROBLEME = "#D32F2F"

MESSAGE_CONFLIT = marquer(
    "La bibliothèque a été modifiée ailleurs (RadEdit ou SimulHub) depuis l'ouverture de cette "
    "fenêtre. Rien n'a été écrit, pour ne pas effacer ces modifications.\n\nPour garder votre "
    "saisie : « Exporter… » les matériaux concernés, fermez sans enregistrer, rouvrez la "
    "bibliothèque, puis « Importer… ».")


def _lire_nombre(texte: str) -> float | None:
    """Lit un nombre saisi, virgule décimale acceptée. Vide -> None.

    Lève ValueError sur un texte qui n'est pas un nombre : l'appelant en fait
    un message nommant le champ.
    """
    nu = texte.strip().replace(",", ".")
    if not nu:
        return None
    valeur = float(nu)
    if not math.isfinite(valeur):
        raise ValueError
    return valeur


def _afficher_nombre(valeur: float | None) -> str:
    """Nombre tel qu'on le montre dans un champ de saisie : court et exact.

    None (cellule facultative vide d'une série) s'affiche vide.
    """
    return "" if valeur is None else format(valeur, ".12g")


def _relire(atelier) -> tuple[list, str, str]:
    """(matériaux, empreinte, avertissement) relus sur le disque (BL2).

    L'empreinte est prise AVANT la lecture : un fichier modifié entre les
    deux donnera un refus à l'enregistrement, jamais un écrasement.
    """
    chemin = atelier.chemin_bibliotheque
    empreinte = rad_ressources.empreinte_bibliotheque(chemin)
    materiaux, avertissement = rad_materiaux.charger_bibliotheque(atelier.schema, chemin)
    atelier.materiaux = copy.deepcopy(materiaux)       # l'atelier suit le disque
    return materiaux, empreinte, avertissement


def _dossier_d_echange(atelier) -> str:
    """Dossier proposé à l'import et à l'export (BL1) : vide si l'atelier n'en a pas."""
    fonction = getattr(atelier, "dossier_echange", None)
    return fonction() if callable(fonction) else ""


class BoiteBibliotheque(QDialog):
    """Crée, modifie et supprime les matériaux de la bibliothèque.

    Un onglet par groupe du schéma. Chaque champ porte le libellé du
    paramètre et son unité ; sa description est en bulle d'aide. Les courbes
    se saisissent dans un tableau de points, les séries (0.17) dans un tableau
    de termes (G17).

    Les modifications portent sur une COPIE de la liste. Rien n'est écrit
    avant « Enregistrer », et l'écriture passe par la fenêtre, qui appelle
    rad_materiaux (M1). Quitter avec des modifications demande confirmation.
    L'import (0.18) ajoute à cette copie, l'export écrit les matériaux cochés
    de cette copie (G19).

    Le formulaire est relu dans la copie à chaque changement de matériau et
    avant l'enregistrement ; une valeur illisible bloque l'opération et le
    message nomme le champ, plutôt que de perdre la saisie en silence.
    """

    def __init__(self, parent: QWidget, atelier=None):
        super().__init__(parent)
        # BL1 : l'atelier fournit schéma, bibliothèque et enregistrement ; par
        # défaut, c'est le parent (la fenêtre de RadEdit Legacy).
        self.fenetre = atelier if atelier is not None else parent
        self.schema = self.fenetre.schema
        # BL2 : la bibliothèque est RELUE sur le disque à l'ouverture, et son
        # empreinte notée ; l'enregistrement est refusé si elle a changé.
        self.materiaux, self.empreinte, self.avertissement_lecture = _relire(self.fenetre)
        self.courant: str = ""              # nom du matériau affiché
        self.modifie = False
        self._chargement = False            # vrai pendant le remplissage
        self.saisies: dict[str, QLineEdit] = {}
        self.lignes_parametres = {}
        self.blocs_tableaux = {}
        self.tableaux: dict[str, QTableWidget] = {}       # courbes isolées
        self.tableaux_faisceaux: dict[str, QTableWidget] = {}
        self.tableaux_series: dict[str, QTableWidget] = {}   # 0.17 (G17)
        # Nombres de colonnes admis au collage, par tableau (id Python) : un
        # tableau absent de ce dictionnaire exige toutes ses colonnes.
        self._colonnes_collables: dict[int, tuple[int, ...]] = {}

        self.setWindowTitle(tr("Bibliothèque de matériaux"))
        self.resize(1180, 740)      # huit onglets visibles sans flèches
        disposition = QHBoxLayout(self)

        # --- liste des matériaux -------------------------------------------
        gauche = QVBoxLayout()
        self.liste = QListWidget()
        self.liste.currentItemChanged.connect(self._changer_de_selection)
        gauche.addWidget(self.liste, 1)
        for libelle, action in ((tr("Nouveau"), self.nouveau), (tr("Dupliquer"), self.dupliquer),
                                (tr("Supprimer"), self.supprimer)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(action)
            gauche.addWidget(bouton)
        # 0.18 (G19) : échange avec d'autres fichiers. Les lambdas évitent que
        # le booléen « checked » de clicked soit pris pour un chemin.
        for libelle, action in ((tr("Importer…"), lambda: self.importer()),
                                (tr("Exporter…"), lambda: self.exporter())):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(action)
            gauche.addWidget(bouton)
        disposition.addLayout(gauche, 1)

        # --- fiche ------------------------------------------------------------
        droite = QVBoxLayout()
        entete = QFormLayout()
        self.choix_type = QComboBox()
        self.choix_type.addItem(tr("Tous les types"), "")
        for type_materiau in self.schema.types.values():
            self.choix_type.addItem(type_materiau.libelle, type_materiau.nom)
            self.choix_type.setItemData(
                self.choix_type.count() - 1, type_materiau.description,
                Qt.ItemDataRole.ToolTipRole,
            )
        self.choix_type.currentIndexChanged.connect(self._changer_de_type)
        entete.addRow(tr("Type :"), self.choix_type)

        self.nom = QLineEdit()
        self.nom.setToolTip(tr("Devient le titre de la carte /MAT (latin-1, une ligne)."))
        self.description = QLineEdit()
        self.source = QLineEdit()
        self.source.setToolTip(tr("Origine des valeurs. Non écrite dans le deck."))
        for libelle, saisie in ((tr("Nom :"), self.nom), (tr("Description :"), self.description),
                                (tr("Source :"), self.source)):
            saisie.textChanged.connect(self._marquer)
            entete.addRow(libelle, saisie)
        self.modeles = {}
        for cle, libelle in (("loi", tr("Loi du profil")), ("rupture", tr("Rupture")),
                             ("viscosite", tr("Viscosité"))):
            choix = self.modeles[cle] = QComboBox()
            choix.currentIndexChanged.connect(self._changer_profil)
            entete.addRow(libelle, choix)
        droite.addLayout(entete)
        self.guide = QCheckBox(tr("Afficher uniquement les paramètres du profil"))
        self.guide.setChecked(True)
        self.guide.toggled.connect(self._filtrer)
        droite.addWidget(self.guide)
        self.bilan_profil = QLabel()
        self.bilan_profil.setWordWrap(True)
        self.bilan_profil.setTextFormat(Qt.TextFormat.PlainText)
        droite.addWidget(self.bilan_profil)

        self.onglets = QTabWidget()
        for groupe in self.schema.groupes:
            self.onglets.addTab(self._onglet(groupe), groupe.libelle)
        droite.addWidget(self.onglets, 1)

        boutons = QHBoxLayout()
        # Ligne d'état (0.18) : compte rendu d'import ou d'export, sans boîte
        # modale à fermer à chaque fois.
        self.etat = QLabel("")
        self.etat.setWordWrap(True)
        boutons.addWidget(self.etat, 1)
        self.bouton_enregistrer = QPushButton(tr("Enregistrer"))
        self.bouton_enregistrer.clicked.connect(self.enregistrer)
        boutons.addWidget(self.bouton_enregistrer)
        fermer = QPushButton(tr("Fermer"))
        fermer.clicked.connect(self.close)
        boutons.addWidget(fermer)
        droite.addLayout(boutons)
        disposition.addLayout(droite, 3)

        self._remplir_liste()
        if self.avertissement_lecture:
            self._signaler(self.avertissement_lecture, probleme=True)

    # -- construction --------------------------------------------------------

    def _onglet(self, groupe) -> QWidget:
        """Un onglet : un champ par paramètre, un tableau par courbe, faisceau
        ou série."""
        conteneur = QWidget()
        vertical = QVBoxLayout(conteneur)
        grille = QFormLayout()
        for nom in groupe.parametres:
            spec = self.schema.parametres[nom]
            saisie = QLineEdit()
            saisie.setToolTip(spec.description)
            if spec.valeurs_admises:
                saisie.setPlaceholderText(
                    tr("valeurs : ") + ", ".join(str(v) for v in spec.valeurs_admises)
                )
            else:
                saisie.setPlaceholderText(tr("vide = non renseigné"))
            saisie.textChanged.connect(self._marquer)
            etiquette = QLabel(f"{spec.libelle}  [{spec.unite}]")
            etiquette.setToolTip(spec.description)
            grille.addRow(etiquette, saisie)
            self.saisies[nom] = saisie
            self.lignes_parametres[nom] = (grille, etiquette, etiquette.text())
        vertical.addLayout(grille)

        for nom in groupe.courbes:
            spec = self.schema.courbes[nom]
            self.tableaux[nom] = self._tableau_de_points(
                vertical, f"{spec.libelle}  [x : {spec.unite_x} ; y : {spec.unite_y}]",
                spec.description, ["x", "y"],
            )

        for nom in groupe.faisceaux:
            spec = self.schema.faisceaux[nom]
            # Une seule table à trois colonnes plutôt qu'un onglet par courbe :
            # c'est la forme dans laquelle les données arrivent d'un tableur,
            # donc celle qui se colle directement.
            self.tableaux_faisceaux[nom] = self._tableau_de_points(
                vertical,
                f"{spec.libelle}  [{spec.libelle_indice.lower()} : {spec.unite_indice} ; "
                f"x : {spec.unite_x} ; y : {spec.unite_y}]",
                spec.description + "  " + tr("Une ligne par point ; les points de même "
                                             "{indice} forment une courbe.").format(
                                                 indice=spec.libelle_indice.lower()),
                [spec.libelle_indice, "x", "y"],
            )

        for nom in groupe.series:
            # G17 : un tableau par série, une ligne par terme. Les en-têtes
            # portent l'unité, et « (facultatif) » quand la colonne peut
            # rester vide.
            spec = self.schema.series[nom]
            entetes = [
                f"{c.libelle} [{c.unite}]" + (" " + tr("(facultatif)") if c.facultative else "")
                for c in spec.colonnes
            ]
            tableau = self._tableau_de_points(
                vertical, tr("{serie}  — {nombre} termes au plus").format(
                    serie=spec.libelle, nombre=spec.nombre_max),
                spec.description + "  " + tr("Une ligne par terme."), entetes,
                libelle_ajout=tr("Ajouter un terme"), libelle_retrait=tr("Retirer le terme"),
            )
            self.tableaux_series[nom] = tableau
            self._colonnes_collables[id(tableau)] = tuple(
                range(spec.nombre_obligatoires, len(spec.colonnes) + 1)
            )

        vertical.addStretch(1)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setWidget(conteneur)
        return defilement

    def _tableau_de_points(self, vertical, titre: str, aide: str,
                           colonnes: list[str], libelle_ajout: str = "",
                           libelle_retrait: str = "") -> QTableWidget:
        """Un tableau de points (ou de termes) avec son titre et ses trois boutons."""
        bloc = QWidget()
        vertical.addWidget(bloc, 1)
        vertical = QVBoxLayout(bloc)
        vertical.setContentsMargins(0, 0, 0, 0)
        etiquette = QLabel(titre)
        etiquette.setToolTip(aide)
        etiquette.setWordWrap(True)
        vertical.addWidget(etiquette)

        tableau = QTableWidget(0, len(colonnes))
        tableau.setHorizontalHeaderLabels(colonnes)
        tableau.setToolTip(aide)
        # Colonnes réparties sur toute la largeur : sinon l'en-tête d'un
        # faisceau (« Vitesse de déformation ») est tronqué, et la moitié
        # droite du tableau reste vide.
        tableau.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tableau.itemChanged.connect(self._marquer)
        vertical.addWidget(tableau, 1)

        rangee = QHBoxLayout()
        for libelle, action in (
            (libelle_ajout or tr("Ajouter un point"), self._ajouter_point),
            (libelle_retrait or tr("Retirer le point"), self._retirer_point),
            (tr("Coller depuis un tableur"), self.coller_points),
        ):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(lambda _=False, t=tableau, a=action: a(t))
            rangee.addWidget(bouton)
        rangee.addStretch(1)
        vertical.addLayout(rangee)
        self.blocs_tableaux[tableau] = bloc
        return tableau

    def _ajouter_point(self, tableau: QTableWidget) -> None:
        tableau.insertRow(tableau.rowCount())
        self._marquer()

    def _retirer_point(self, tableau: QTableWidget) -> None:
        rang = tableau.currentRow()
        tableau.removeRow(rang if rang >= 0 else tableau.rowCount() - 1)
        self._marquer()

    def coller_points(self, tableau: QTableWidget) -> None:
        """Remplace le contenu d'un tableau par les nombres du presse-papiers (G12).

        Le nombre de colonnes du tableau décide de ce qui est attendu : deux
        pour une courbe, trois pour un faisceau. Pour une série (G17), un bloc
        qui n'a que les premières colonnes est admis, à partir du nombre de
        colonnes obligatoires. Le remplacement est total, pas un ajout : coller
        deux fois de suite ne duplique rien.
        """
        colonnes = self._colonnes_collables.get(id(tableau), (tableau.columnCount(),))
        try:
            lignes = rad_materiaux.lire_tableau_colle(
                QApplication.clipboard().text(), colonnes
            )
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, tr("Collage impossible"), str(erreur))
            return
        self._remplir_tableau(tableau, lignes)
        self._marquer()

    @staticmethod
    def _remplir_tableau(tableau: QTableWidget, lignes) -> None:
        """Réécrit un tableau de points. Les signaux sont coupés le temps du
        remplissage : sinon chaque cellule déclencherait un `_marquer`.

        Une valeur None (cellule facultative vide d'une série) laisse la
        cellule vide.
        """
        tableau.blockSignals(True)
        tableau.setRowCount(len(lignes))
        for rang, valeurs in enumerate(lignes):
            for colonne, valeur in enumerate(valeurs):
                tableau.setItem(rang, colonne, QTableWidgetItem(_afficher_nombre(valeur)))
        tableau.blockSignals(False)

    def _marquer(self, *_arguments) -> None:
        if not self._chargement:
            self.modifie = True
            self._bilan()

    def _profil(self):
        return {k: c.currentData() for k, c in self.modeles.items() if c.currentData()}

    def _poser_profil(self, profil):
        """Le TOML décide des lois et des compléments compatibles."""
        for genre, choix in self.modeles.items():
            choix.blockSignals(True)
            choix.clear()
            choix.addItem(tr("Sans préférence") if genre == "loi" else tr("Aucune"), "")
            for modele in self.schema.modeles_du_genre(genre, self.choix_type.currentData()):
                if genre == "loi" or profil.get("loi") in modele.lois_compatibles:
                    choix.addItem(modele.libelle, modele.nom)
            choix.setCurrentIndex(max(0, choix.findData(profil.get(genre, ""))))
            choix.setEnabled(bool(self.courant) and choix.count() > 1)
            choix.blockSignals(False)
        self._filtrer()

    def _changer_profil(self, *_):
        self._poser_profil(self._profil())
        self.modifie = True

    def _filtrer(self):
        modeles = [self.schema.modeles[n] for n in self._profil().values()]
        self.guide.setEnabled(bool(modeles))
        filtre = bool(modeles) and self.guide.isChecked()
        elements = set().union(*(m.elements() for m in modeles))
        elements.update(self.schema.elements_documentaires())
        self.requis = list(dict.fromkeys(n for m in modeles for n in m.obligatoires))
        for nom, (grille, etiquette, titre) in self.lignes_parametres.items():
            grille.setRowVisible(self.saisies[nom], not filtre or nom in elements)
            etiquette.setText(("* " if nom in self.requis else "") + titre)
        self.tables = {**self.tableaux, **self.tableaux_faisceaux, **self.tableaux_series}
        for nom, tableau in self.tables.items():
            self.blocs_tableaux[tableau].setVisible(not filtre or nom in elements)
        for i, groupe in enumerate(self.schema.groupes):
            visible = groupe.visible_pour(self.choix_type.currentData() or "")
            self.onglets.setTabVisible(i, visible and (not filtre or bool(elements.intersection(groupe.elements))))
        self._bilan()

    def _bilan(self):
        if not self.courant or not self.requis:
            self.bilan_profil.clear()
            return
        absents = []
        for nom in self.requis:
            if nom in self.saisies:
                rempli = bool(self.saisies[nom].text().strip())
            else:
                table = self.tables.get(nom)
                rempli = table is not None and any(table.item(i, 0) and table.item(i, 0).text().strip()
                                                   for i in range(table.rowCount()))
            if not rempli:
                absents.append(self.schema.libelle(nom))
        self.bilan_profil.setText(tr("À renseigner · {champs}").format(champs=", ".join(absents))
                                  if absents else tr("Champs obligatoires renseignés"))

    # -- liste ---------------------------------------------------------------

    def _remplir_liste(self, selection: str = "") -> None:
        self.liste.blockSignals(True)
        self.liste.clear()
        for materiau in self.materiaux:
            self.liste.addItem(materiau.nom)
        self.liste.blockSignals(False)
        noms = [m.nom for m in self.materiaux]
        cible = selection if selection in noms else (noms[0] if noms else "")
        if cible:
            self.liste.setCurrentRow(noms.index(cible))    # déclenche l'affichage
        else:
            self._afficher(None)

    def _changer_de_selection(self, courant, precedent) -> None:
        """Relit la fiche quittée avant d'afficher la nouvelle."""
        if precedent is not None and self.courant:
            motif = self.relire_formulaire()
            if motif:
                QMessageBox.warning(self, tr("Valeur illisible"), motif)
                self.liste.blockSignals(True)
                self.liste.setCurrentItem(precedent)
                self.liste.blockSignals(False)
                return
        nom = courant.text() if courant is not None else ""
        self._afficher(next((m for m in self.materiaux if m.nom == nom), None))

    def _afficher(self, materiau) -> None:
        """Remplit le formulaire avec un matériau (ou le vide)."""
        self._chargement = True
        self.courant = materiau.nom if materiau else ""
        self.nom.setText(materiau.nom if materiau else "")
        self.description.setText(materiau.description if materiau else "")
        self.source.setText(materiau.source if materiau else "")
        for nom, saisie in self.saisies.items():
            valeur = materiau.valeurs.get(nom) if materiau else None
            saisie.setText(_afficher_nombre(valeur.valeur) if valeur else "")
        for nom, tableau in self.tableaux.items():
            courbe = materiau.courbes.get(nom) if materiau else None
            self._remplir_tableau(tableau, courbe.points if courbe else [])
        for nom, tableau in self.tableaux_faisceaux.items():
            courbes = materiau.faisceaux.get(nom, []) if materiau else []
            self._remplir_tableau(tableau, [
                (courbe.indice.valeur, x, y) for courbe in courbes for x, y in courbe.points
            ])
        for nom, tableau in self.tableaux_series.items():
            spec = self.schema.series[nom]
            termes = materiau.series.get(nom, []) if materiau else []
            # Chaque valeur est montrée dans l'unité de la colonne (M3) : une
            # valeur enregistrée dans une autre unité de même dimension est
            # convertie ; une unité incompatible laisse la cellule vide plutôt
            # que d'afficher un nombre faux (la composition la refusera).
            lignes = []
            for terme in termes:
                ligne = []
                for colonne in spec.colonnes:
                    valeur = terme.get(colonne.nom)
                    try:
                        ligne.append(None if valeur is None else rad_materiaux.valeur_dans_unite(
                            self.schema, valeur, colonne.unite, colonne.libelle))
                    except ErreurRadEdit:
                        ligne.append(None)
                lignes.append(ligne)
            self._remplir_tableau(tableau, lignes)
        self._appliquer_le_type(materiau.type if materiau else "")
        self._poser_profil(materiau.profil if materiau else {})
        for widget in [self.nom, self.description, self.source, self.onglets,
                       self.choix_type]:
            widget.setEnabled(materiau is not None)
        self._chargement = False

    def _appliquer_le_type(self, type_materiau: str) -> None:
        """Place le sélecteur et masque les onglets des autres types (G14)."""
        self.choix_type.blockSignals(True)
        rang = self.choix_type.findData(type_materiau)
        self.choix_type.setCurrentIndex(max(0, rang))
        self.choix_type.blockSignals(False)

        visibles = {g.nom for g in self.schema.groupes_du_type(type_materiau)}
        for indice, groupe in enumerate(self.schema.groupes):
            self.onglets.setTabVisible(indice, groupe.nom in visibles)
        if not self.onglets.isTabVisible(self.onglets.currentIndex()):
            for indice in range(self.onglets.count()):
                if self.onglets.isTabVisible(indice):
                    self.onglets.setCurrentIndex(indice)
                    break

    def _elements_visibles(self, type_materiau: str) -> set[str]:
        """Noms des éléments (paramètres, courbes, faisceaux, séries) affichés
        pour ce type."""
        visibles: set[str] = set()
        for groupe in self.schema.groupes_du_type(type_materiau):
            visibles |= set(groupe.elements)
        return visibles

    def _valeurs_masquees(self, materiau, type_materiau: str) -> list[str]:
        """Libellés des éléments renseignés qu'un changement de type masquerait."""
        visibles = self._elements_visibles(type_materiau)
        renseignes = (set(materiau.valeurs) | set(materiau.courbes)
                      | {n for n, c in materiau.faisceaux.items() if c}
                      | {n for n, t in materiau.series.items() if t})
        return sorted(self.schema.libelle(nom) for nom in renseignes - visibles)

    def _changer_de_type(self, *_arguments) -> None:
        """Change le type du matériau courant, en avertissant s'il masque des
        valeurs déjà saisies (G14, M8)."""
        if self._chargement or not self.courant:
            return
        nouveau = self.choix_type.currentData()
        materiau = next(m for m in self.materiaux if m.nom == self.courant)
        # Relire dans le type de départ avant de masquer les champs modifiés.
        self._appliquer_le_type(materiau.type)
        motif = self.relire_formulaire()
        if motif:
            self._filtrer()
            QMessageBox.warning(self, tr("Valeur illisible"), motif)
            return
        masquees = self._valeurs_masquees(materiau, nouveau)
        if masquees:
            reponse = QMessageBox.question(
                self, tr("Changer le type"),
                tr("{nombre} valeur(s) déjà saisie(s) n'appartiennent pas au type « {type} » : "
                   "{liste}.\n\nElles seront masquées, mais GARDÉES dans le fichier : revenir "
                   "au type précédent les montre de nouveau. Continuer ?").format(
                    nombre=len(masquees), type=self.choix_type.currentText(),
                    liste=", ".join(masquees[:6]) + ("…" if len(masquees) > 6 else "")),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reponse != QMessageBox.StandardButton.Yes:
                self._filtrer()
                return
        materiau.type = nouveau
        if not rad_materiaux.profil_compatible(self.schema, nouveau, materiau.profil):
            materiau.profil = {}
        self.modifie = True
        self._afficher(materiau)

    # -- lecture du formulaire -----------------------------------------------

    def relire_formulaire(self) -> str:
        """Recopie le formulaire dans le matériau courant. Retourne un motif
        de refus (vide si tout est lisible) ; en cas de refus, rien n'est
        modifié."""
        if not self.courant:
            return ""
        nom = self.nom.text().strip()
        motif = rad_materiaux.controler_nom(nom)
        if motif:
            return motif
        if nom != self.courant and any(m.nom == nom for m in self.materiaux):
            return tr("Un matériau s'appelle déjà « {nom} ».").format(nom=nom)

        # Seuls les éléments du type courant sont relus : les autres ne sont
        # pas affichés, donc leurs champs sont vides, et les relire effacerait
        # des valeurs que M8 impose de conserver.
        visibles = self._elements_visibles(self.choix_type.currentData() or "")

        valeurs: dict = {}
        for parametre, saisie in self.saisies.items():
            if parametre not in visibles:
                continue
            spec = self.schema.parametres[parametre]
            try:
                nombre = _lire_nombre(saisie.text())
            except ValueError:
                return tr("« {champ} » : « {texte} » n'est pas un nombre.").format(
                    champ=spec.libelle, texte=saisie.text())
            if nombre is None:
                continue
            motif = rad_materiaux.controler_valeur(self.schema, parametre, nombre)
            if motif:
                return motif
            valeurs[parametre] = rad_materiaux.Valeur(nombre, spec.unite)

        courbes: dict = {}
        for nom_courbe, tableau in self.tableaux.items():
            if nom_courbe not in visibles:
                continue
            spec = self.schema.courbes[nom_courbe]
            points = self._lire_tableau(tableau, spec.libelle, 2)
            if isinstance(points, str):
                return points
            if points:
                courbes[nom_courbe] = rad_materiaux.Courbe(
                    [(x, y) for x, y in points], spec.unite_x, spec.unite_y
                )

        faisceaux: dict = {}
        for nom_faisceau, tableau in self.tableaux_faisceaux.items():
            if nom_faisceau not in visibles:
                continue
            spec = self.schema.faisceaux[nom_faisceau]
            lignes_lues = self._lire_tableau(tableau, spec.libelle, 3)
            if isinstance(lignes_lues, str):
                return lignes_lues
            if not lignes_lues:
                continue
            # Nom distinct de `courbes` (les courbes isolées, lues plus haut) :
            # les confondre avait effacé leur dictionnaire.
            du_faisceau = []
            for indice, points in rad_materiaux.grouper_par_indice(lignes_lues):
                motif = rad_materiaux.controler_points(
                    points, f"{spec.libelle}, {spec.libelle_indice.lower()} {indice:g}"
                )
                if motif:
                    return motif
                du_faisceau.append(rad_materiaux.CourbeIndexee(
                    indice=rad_materiaux.Valeur(indice, spec.unite_indice),
                    points=points, unite_x=spec.unite_x, unite_y=spec.unite_y,
                ))
            faisceaux[nom_faisceau] = du_faisceau

        series: dict = {}
        for nom_serie, tableau in self.tableaux_series.items():
            if nom_serie not in visibles:
                continue
            termes = self._lire_serie(tableau, self.schema.series[nom_serie])
            if isinstance(termes, str):
                return termes
            if termes:
                series[nom_serie] = termes

        materiau = next(m for m in self.materiaux if m.nom == self.courant)
        # Conservées telles quelles : les valeurs des éléments inconnus du
        # schéma (M6) ET celles des autres types, masquées mais gardées (M8).
        inconnues = {k: v for k, v in materiau.valeurs.items()
                     if k not in self.schema.parametres or k not in visibles}
        inconnues_c = {k: v for k, v in materiau.courbes.items()
                       if k not in self.schema.courbes or k not in visibles}
        inconnues_f = {k: v for k, v in materiau.faisceaux.items()
                       if k not in self.schema.faisceaux or k not in visibles}
        inconnues_s = {k: v for k, v in materiau.series.items()
                       if k not in self.schema.series or k not in visibles}
        materiau.profil = self._profil()
        materiau.nom = nom
        materiau.description = self.description.text().strip()
        materiau.source = self.source.text().strip()
        materiau.valeurs = {**inconnues, **valeurs}
        materiau.courbes = {**inconnues_c, **courbes}
        materiau.faisceaux = {**inconnues_f, **faisceaux}
        materiau.series = {**inconnues_s, **series}
        if nom != self.courant:
            self.courant = nom
            self.materiaux.sort(key=lambda m: m.nom.lower())
            self._remplir_liste(nom)
        return ""

    @staticmethod
    def _lire_tableau(tableau: QTableWidget, libelle: str, colonnes: int):
        """Points d'un tableau, ou un motif de refus (une chaîne).

        Les lignes entièrement vides sont ignorées ; une ligne partiellement
        remplie est un refus, pour ne pas inventer la valeur absente.
        """
        points: list[tuple[float, ...]] = []
        for rang in range(tableau.rowCount()):
            cellules = [tableau.item(rang, c) for c in range(colonnes)]
            textes = [c.text() if c is not None else "" for c in cellules]
            if not any(t.strip() for t in textes):
                continue
            try:
                nombres = [_lire_nombre(t) for t in textes]
            except ValueError:
                return tr("« {tableau} », ligne {ligne} : nombre illisible.").format(
                    tableau=libelle, ligne=rang + 1)
            if any(n is None for n in nombres):
                return tr("« {tableau} », ligne {ligne} : toutes les colonnes sont "
                          "obligatoires.").format(tableau=libelle, ligne=rang + 1)
            points.append(tuple(nombres))
        return points

    @staticmethod
    def _lire_serie(tableau: QTableWidget, spec):
        """Termes d'un tableau de série, ou un motif de refus (une chaîne) (G17).

        Une ligne entièrement vide est ignorée. Dans une ligne commencée, une
        colonne obligatoire vide est un refus ; une colonne facultative vide
        reste absente du terme (M9). Le nombre de termes est contrôlé par
        rad_materiaux, pour que l'éditeur et la composition disent la même
        chose.
        """
        termes: list[dict] = []
        for rang in range(tableau.rowCount()):
            textes = []
            for c in range(len(spec.colonnes)):
                cellule = tableau.item(rang, c)
                textes.append(cellule.text() if cellule is not None else "")
            if not any(t.strip() for t in textes):
                continue
            terme: dict = {}
            for colonne, texte in zip(spec.colonnes, textes):
                try:
                    nombre = _lire_nombre(texte)
                except ValueError:
                    return tr("« {serie} », ligne {ligne}, {colonne} : « {texte} » n'est pas "
                              "un nombre.").format(serie=spec.libelle, ligne=rang + 1,
                                                   colonne=colonne.libelle, texte=texte)
                if nombre is None:
                    if not colonne.facultative:
                        return tr("« {serie} », ligne {ligne} : la colonne « {colonne} » est "
                                  "obligatoire.").format(serie=spec.libelle, ligne=rang + 1,
                                                         colonne=colonne.libelle)
                    continue
                terme[colonne.nom] = rad_materiaux.Valeur(nombre, colonne.unite)
            termes.append(terme)
        motif = rad_materiaux.controler_serie(spec, termes)
        return motif if motif else termes

    # -- actions -------------------------------------------------------------

    def _nom_libre(self, base: str) -> str:
        noms = {m.nom for m in self.materiaux}
        if base not in noms:
            return base
        rang = 2
        while f"{base} ({rang})" in noms:
            rang += 1
        return f"{base} ({rang})"

    def nouveau(self) -> None:
        """Crée un matériau, après avoir demandé son type (G14)."""
        motif = self.relire_formulaire()
        if motif:
            QMessageBox.warning(self, tr("Valeur illisible"), motif)
            return
        types = list(self.schema.types.values())
        libelle, accepte = QInputDialog.getItem(
            self, tr("Nouveau matériau"),
            tr("Type de matériau :\n(il décide des paramètres à saisir et des lois proposées "
               "à l'insertion)"),
            [t.libelle for t in types], 0, False,
        )
        if not accepte:
            return
        type_choisi = next(t.nom for t in types if t.libelle == libelle)
        materiau = rad_materiaux.Materiau(nom=self._nom_libre(tr("Nouveau matériau")),
                                          type=type_choisi)
        self.materiaux = rad_materiaux.ajouter(self.materiaux, materiau)
        self.modifie = True
        self._remplir_liste(materiau.nom)

    def dupliquer(self) -> None:
        motif = self.relire_formulaire()
        if motif or not self.courant:
            if motif:
                QMessageBox.warning(self, tr("Valeur illisible"), motif)
            return
        source = next(m for m in self.materiaux if m.nom == self.courant)
        copie = copy.deepcopy(source)
        copie.nom = self._nom_libre(source.nom + " " + tr("copie"))
        self.materiaux = rad_materiaux.ajouter(self.materiaux, copie)
        self.modifie = True
        self._remplir_liste(copie.nom)

    def supprimer(self) -> None:
        if not self.courant:
            return
        reponse = QMessageBox.question(
            self, tr("Supprimer ce matériau"),
            tr("Retirer « {nom} » de la bibliothèque ?\n(Effectif à l'enregistrement.)").format(
                nom=self.courant),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reponse != QMessageBox.StandardButton.Yes:
            return
        self.materiaux = rad_materiaux.retirer(self.materiaux, self.courant)
        self.courant = ""
        self.modifie = True
        self._remplir_liste()

    # -- échange avec d'autres fichiers (G19, M1, M11) — 0.18 ----------------

    def _dossier_d_echange(self) -> str:
        """Dossier proposé par les boîtes de fichiers : celui du deck ouvert."""
        return _dossier_d_echange(self.fenetre)

    def _signaler(self, texte: str, probleme: bool = False) -> None:
        """Message dans la ligne d'état de la boîte."""
        self.etat.setStyleSheet(f"color: {COULEUR_PROBLEME};" if probleme else "")
        self.etat.setText(texte)

    def exporter(self, chemin: Path | None = None, noms: list[str] | None = None) -> bool:
        """Écrit une sélection de matériaux dans un fichier d'échange (G19, M1).

        Args:
            chemin : fichier cible ; absent, il est demandé (la boîte de
                     fichier fait confirmer le remplacement d'un fichier).
            noms   : matériaux à exporter ; absent, ils sont choisis dans une
                     boîte, le matériau courant coché d'avance.

        Returns:
            True si le fichier a été écrit.
        """
        # La fiche affichée est relue d'abord : on exporte ce qu'on voit.
        motif = self.relire_formulaire()
        if motif:
            QMessageBox.warning(self, tr("Export impossible"), motif)
            return False
        if not self.materiaux:
            QMessageBox.information(self, tr("Export"), tr("La bibliothèque ne contient aucun matériau."))
            return False
        if noms is None:
            boite = BoiteExportMateriaux(self, self.materiaux, self.courant)
            if boite.exec() != QDialog.DialogCode.Accepted:
                return False
            selection = boite.selection()
        else:
            voulus = set(noms)
            selection = [m for m in self.materiaux if m.nom in voulus]
        if not selection:
            QMessageBox.information(self, tr("Export"), tr("Aucun matériau coché : rien à exporter."))
            return False
        if chemin is None:
            proposition = str(Path(self._dossier_d_echange()) / "materiaux_export.json")
            brut, _ = QFileDialog.getSaveFileName(self, tr("Exporter des matériaux"),
                                                  proposition, tr(FILTRE_ECHANGE_MATERIAUX))  # LG8-ok : marquer()
            if not brut:
                return False
            chemin = Path(brut)
            if not chemin.suffix:
                chemin = chemin.with_suffix(".json")
        try:
            rad_materiaux.exporter(selection, chemin,
                                   chemin_bibliotheque=self.fenetre.chemin_bibliotheque)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, tr("Export impossible"), str(erreur))
            return False
        non_enregistre = " " + tr("(modifications non enregistrées comprises)") if self.modifie else ""
        self._signaler(tr("{nombre} matériau(x) exporté(s) dans {fichier}{suite}.").format(
            nombre=len(selection), fichier=Path(chemin).name, suite=non_enregistre))
        return True

    def importer(self, chemin: Path | None = None,
                 actions: list[str] | None = None) -> bool:
        """Ajoute à la copie de travail les matériaux d'un fichier d'échange (G19).

        Args:
            chemin  : fichier à lire ; absent, il est demandé.
            actions : une action par matériau lu (constantes IMPORT_* de
                      rad_materiaux) ; absent, elles sont choisies dans la
                      boîte d'import, préremplie avec le plan par défaut (M11).

        Returns:
            True si au moins un matériau a été importé. Rien n'est écrit :
            l'enregistrement reste à faire (G19).
        """
        motif = self.relire_formulaire()
        if motif:
            QMessageBox.warning(self, tr("Import impossible"), motif)
            return False
        if chemin is None:
            brut, _ = QFileDialog.getOpenFileName(self, tr("Importer des matériaux"),
                                                  self._dossier_d_echange(),
                                                  tr(FILTRE_ECHANGE_MATERIAUX))  # LG8-ok
            if not brut:
                return False
            chemin = Path(brut)
        chemin = Path(chemin)
        if rad_materiaux.est_la_bibliotheque(chemin, self.fenetre.chemin_bibliotheque):
            QMessageBox.information(
                self, tr("Import"),
                tr("Ce fichier est la bibliothèque en service : l'importer en elle-même ramènerait "
                   "chaque matériau en double, sous « (importé) »."))
            return False
        try:
            echange = rad_materiaux.lire_echange(self.schema, chemin)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, tr("Import impossible"), str(erreur))
            return False
        if not echange.materiaux:
            QMessageBox.information(
                self, tr("Import"),
                (tr("Aucun matériau lisible dans « {fichier} ».").format(fichier=chemin.name)
                 + "\n" + echange.avertissement).strip())
            return False

        lignes = rad_materiaux.planifier_import(self.materiaux, echange.materiaux)
        if actions is None:
            boite = BoiteImportMateriaux(self, lignes, echange.avertissement)
            if boite.exec() != QDialog.DialogCode.Accepted:
                return False
            actions = boite.actions()
        # Sans boîte (tests, appel scripté), l'avertissement de lecture n'est
        # pas montré ici ; les retraits M3 restent signalés dans la ligne
        # d'état, plus bas.
        if len(actions) != len(lignes):
            raise ValueError(f"{len(actions)} action(s) pour {len(lignes)} matériau(x)")
        for ligne, action in zip(lignes, actions):
            ligne.action = action
        try:
            resultat = rad_materiaux.appliquer_import(self.materiaux, lignes)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, tr("Import impossible"), str(erreur))
            return False

        importes = len(resultat.ajoutes) + len(resultat.remplaces)
        if not importes:
            self._signaler(tr("Import : aucun matériau retenu."))
            return False
        self.materiaux = resultat.materiaux
        self.modifie = True
        # On affiche le dernier matériau importé : c'est celui qu'on veut
        # vérifier en premier.
        dernier = (resultat.ajoutes + resultat.remplaces)[-1]
        self.courant = ""        # la fiche a déjà été relue : ne pas la relire
        self._remplir_liste(dernier)
        morceaux = [tr("{nombre} matériau(x) importé(s) de {fichier}").format(
            nombre=importes, fichier=chemin.name)]
        if resultat.renommes:
            morceaux.append(tr("{nombre} renommé(s) « (importé) »").format(nombre=len(resultat.renommes)))
        if resultat.remplaces:
            morceaux.append(tr("{nombre} remplacé(s)").format(nombre=len(resultat.remplaces)))
        if resultat.ignores:
            morceaux.append(tr("{nombre} ignoré(s)").format(nombre=resultat.ignores))
        texte = ", ".join(morceaux) + ". " + tr("À enregistrer.")
        if echange.retraits:
            texte += " " + tr("{nombre} valeur(s) retirée(s) pour une unité inconnue ou fausse "
                              "(M3).").format(nombre=len(echange.retraits))
        if echange.profils_ignores:
            texte += " " + tr("{nombre} profil(s) incompatible(s) ignoré(s).").format(nombre=len(echange.profils_ignores))
        self._signaler(texte, probleme=bool(echange.retraits or echange.profils_ignores))
        return True

    def enregistrer(self) -> bool:
        """Relit la fiche courante puis écrit la bibliothèque. True si écrit.

        BL2 : refusé si le fichier a changé depuis l'ouverture de la boîte
        (RadEdit et SimulHub ouverts ensemble) ; rien n'est écrit.
        """
        motif = self.relire_formulaire()
        if motif:
            QMessageBox.warning(self, tr("Enregistrement impossible"), motif)
            return False
        if rad_ressources.empreinte_bibliotheque(self.fenetre.chemin_bibliotheque) != self.empreinte:
            QMessageBox.warning(self, tr("Enregistrement impossible"), tr(MESSAGE_CONFLIT))  # LG8-ok
            return False
        if not self.fenetre.enregistrer_materiaux(self.materiaux):
            return False
        self.empreinte = rad_ressources.empreinte_bibliotheque(self.fenetre.chemin_bibliotheque)
        self.modifie = False
        return True

    def closeEvent(self, evenement) -> None:  # noqa: N802
        """Demande confirmation si des modifications ne sont pas enregistrées."""
        if self.modifie:
            reponse = QMessageBox.question(
                self, tr("Modifications non enregistrées"),
                tr("La bibliothèque a été modifiée. Enregistrer avant de fermer ?"),
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
            )
            if reponse == QMessageBox.StandardButton.Cancel:
                evenement.ignore()
                return
            if reponse == QMessageBox.StandardButton.Save and not self.enregistrer():
                evenement.ignore()
                return
        evenement.accept()

    def reject(self) -> None:  # noqa: D102 — Échap passe par la même confirmation
        self.close()


# =============================================================================
# Boîtes de l'échange de matériaux (G19) — 0.18
# =============================================================================

FILTRE_ECHANGE_MATERIAUX = marquer("Matériaux RadEdit (*.json);;Tous les fichiers (*)")

LIBELLES_IMPORT = {
    rad_materiaux.IMPORT_AJOUTER: marquer("Ajouter"),
    rad_materiaux.IMPORT_RENOMMER: marquer("Ajouter en « (importé) »"),
    rad_materiaux.IMPORT_REMPLACER: marquer("Remplacer l'existant"),
    rad_materiaux.IMPORT_IGNORER: marquer("Ne pas importer"),
}

LIBELLES_ETAT = {
    rad_materiaux.ETAT_NOUVEAU: marquer("Nouveau"),
    rad_materiaux.ETAT_NOM_PRIS: marquer("Nom déjà pris dans la bibliothèque"),
    rad_materiaux.ETAT_DOUBLON: marquer("Nom en double dans le fichier"),
}


class BoiteExportMateriaux(QDialog):
    """Choix des matériaux à exporter : liste cochable, matériau courant coché."""

    def __init__(self, parent: QWidget, materiaux: list, courant: str = ""):
        super().__init__(parent)
        self.setWindowTitle(tr("Exporter des matériaux"))
        self.resize(420, 480)
        self._materiaux = list(materiaux)
        disposition = QVBoxLayout(self)
        disposition.addWidget(QLabel(tr("Matériaux à écrire dans le fichier d'échange :")))
        self.liste = QListWidget()
        for materiau in self._materiaux:
            item = QListWidgetItem(materiau.nom)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            # Rien de coché s'il n'y a pas de matériau courant : on ne devine pas.
            item.setCheckState(Qt.CheckState.Checked if materiau.nom == courant
                               else Qt.CheckState.Unchecked)
            self.liste.addItem(item)
        disposition.addWidget(self.liste, 1)
        rangee = QHBoxLayout()
        for libelle, etat in ((tr("Tout cocher"), Qt.CheckState.Checked),
                              (tr("Tout décocher"), Qt.CheckState.Unchecked)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(lambda _=False, e=etat: self.tout(e))
            rangee.addWidget(bouton)
        rangee.addStretch(1)
        disposition.addLayout(rangee)
        valider = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        valider.accepted.connect(self.accept)
        valider.rejected.connect(self.reject)
        disposition.addWidget(valider)

    def tout(self, etat) -> None:
        """Coche ou décoche toute la liste."""
        for rang in range(self.liste.count()):
            self.liste.item(rang).setCheckState(etat)

    def selection(self) -> list:
        """Les matériaux cochés, dans l'ordre de la liste."""
        return [m for rang, m in enumerate(self._materiaux)
                if self.liste.item(rang).checkState() == Qt.CheckState.Checked]


class BoiteImportMateriaux(QDialog):
    """Une ligne par matériau lu : état et action choisie (G19, M11).

    Les actions proposées dépendent de l'état (`actions_possibles` de
    rad_materiaux) ; la première est préselectionnée, et ce n'est jamais
    « Remplacer ». L'avertissement de lecture (valeurs retirées pour unité
    inconnue, entrées illisibles, format plus récent) est affiché au-dessus
    du tableau : on le lit avant de décider.
    """

    def __init__(self, parent: QWidget, lignes: list, avertissement: str = ""):
        super().__init__(parent)
        self.setWindowTitle(tr("Importer des matériaux"))
        self.resize(760, 460)
        self._lignes = lignes
        self.choix: list[QComboBox] = []
        disposition = QVBoxLayout(self)
        if avertissement:
            alerte = QLabel(avertissement)
            alerte.setWordWrap(True)
            alerte.setStyleSheet(f"color: {COULEUR_PROBLEME};")
            disposition.addWidget(alerte)
        disposition.addWidget(QLabel(
            tr("Les matériaux importés s'ajoutent à la liste de l'éditeur. Rien n'est écrit avant "
               "« Enregistrer » ; le fichier importé n'est pas modifié.")))
        self.tableau = QTableWidget(len(lignes), 4)
        self.tableau.setHorizontalHeaderLabels([tr("Matériau"), tr("Type"), tr("État"), tr("Action")])
        self.tableau.verticalHeader().setVisible(False)
        types = parent.schema.types if hasattr(parent, "schema") else {}
        for rang, ligne in enumerate(lignes):
            materiau = ligne.materiau
            for colonne, texte in enumerate((
                materiau.nom,
                types[materiau.type].libelle if materiau.type in types else tr("(sans type)"),
                tr(LIBELLES_ETAT.get(ligne.etat, ligne.etat)),  # LG8-ok : marquer()
            )):
                item = QTableWidgetItem(texte)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.tableau.setItem(rang, colonne, item)
            choix = QComboBox()
            for action in rad_materiaux.actions_possibles(ligne.etat):
                choix.addItem(tr(LIBELLES_IMPORT[action]), action)  # LG8-ok : marquer()
            choix.setCurrentIndex(max(0, choix.findData(ligne.action)))
            self.tableau.setCellWidget(rang, 3, choix)
            self.choix.append(choix)
        self.tableau.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tableau.resizeColumnsToContents()
        disposition.addWidget(self.tableau, 1)
        valider = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        valider.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Importer"))
        valider.accepted.connect(self.accept)
        valider.rejected.connect(self.reject)
        disposition.addWidget(valider)

    def actions(self) -> list[str]:
        """Action retenue pour chaque ligne, dans l'ordre du plan."""
        return [choix.currentData() for choix in self.choix]
