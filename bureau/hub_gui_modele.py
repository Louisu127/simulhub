# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_modele.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17 : lot 5 de la vue 3D, « voir le modèle » ; page
          Modèle séparée de la Vue 3D des résultats)
================================================================================

ROLE DU MODULE
--------------
Page « Modèle » du rail (pré-traitement, G34 de hub_gui), SÉPARÉE de la page
Vue 3D des résultats (demande de Louis, 2026-12-17) : un sous-onglet par .rad
(starter) ou .inp ouvert AVANT calcul, pour le vérifier. Chaque onglet a le
même agencement que l'onglet des résultats (U20 de hub_gui_vue3d), en plus
simple :

    +------------------------------------------------------------------+
    | [x] Arêtes  [x] Désigner au clic   Recadrer  Vues  Capture PNG…   |
    +-------------------+------------------------------+---------------+
    | Pièces            |                              | Modèle        |
    |  [x] ■ 1 MUR      |        vue 3D                | Sélection     |
    | Groupes de nœuds  |                              |               |
    |  [ ] ● 1 ...      |                              |               |
    +-------------------+------------------------------+---------------+

PLACE DANS L'ARCHITECTURE
-------------------------
    vue3d/hub_maillage.py   lecture du .rad / .inp
    vue3d/hub_modele.py     objets VTK, couleurs, clic
    bureau/hub_gui_modele.py  CE MODULE : page Modèle et ses onglets, en Qt
    bureau/hub_gui_vue3d.py   page des résultats, dont PageModele hérite (U21)
    bureau/hub_gui.py         rail : page Modèle (G34)

INVARIANTS
----------
GM1 Aucune logique métier ici (G1) : lecture et géométrie sont dans
    vue3d/. Ce module affiche et transmet les réglages.
GM2 Lecture seule (MO1 de hub_modele) ; la capture PNG passe par
    hub_actions.ecrire_fichier_neuf, comme dans l'onglet des résultats (U11).
GM3 Les couleurs des pastilles viennent de la vue (MO2 de hub_modele) :
    ce sont des données du modèle, pas du thème (G25 ne s'y applique pas,
    comme pour les courbes, U19).
GM4 Mêmes gestes que l'onglet des résultats : clic sans glisser pour
    désigner (U14, observateurs passifs), glisser pour tourner ; mêmes noms
    pour les widgets communs (bouton_vues, case_sonde...) ; zone de rendu
    fournie par la page (U2, U6).
GM5 Ce qui n'a pas été lu est montré (MA3 de hub_maillage) : cartes non
    lues et avertissements dans le panneau « Modèle », groupes d'un type
    non lu grisés dans la liste.
GM6 Pré et post-traitement séparés : PageModele n'ouvre que les .rad et
    .inp (EXTENSIONS_MODELE de hub_gui_vue3d) ; un autre fichier est refusé
    avec un message qui nomme la page Vue 3D. C'est la page qui recevra
    l'édition du modèle (lots 6 et 7).
================================================================================
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QMenu, QMessageBox, QPushButton, QScrollArea,
    QSplitter, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from bureau import hub_theme
from bureau.hub_gui_vue3d import VUES, PageVue3D, ZoneRendu, est_modele, zone_rendu_vtk
from coeur.hub_actions import ErreurAction, ecrire_fichier_neuf
from coeur.hub_langue import marquer, tr

__version__ = "1.0"

# Textes de la page (GM6), traduits à l'affichage (LG8 de hub_langue).
TITRE_PAGE = marquer("Modèle")
BULLE_OUVRIR = marquer("Ouvrir un modèle .rad (starter) ou .inp dans un nouveau sous-onglet.")
AIDE_VIDE = marquer("Aucun modèle ouvert. Depuis une étude : clic droit sur un starter "
                    "(_0000.rad) ou un .inp, « Ouvrir avec… > Vue 3D SimulHub », ou "
                    "« Ouvrir un fichier… ».")
TITRE_DIALOGUE = marquer("Ouvrir un modèle")
FILTRE = marquer("Modèles (*.rad *.inp)")
MESSAGE_MAUVAISE_PAGE = marquer("{fichier} n'est pas un modèle (.rad, .inp) : "
                                "un résultat s'ouvre dans la page Vue 3D.")

# Rôle des lignes de l'arbre (données attachées à la colonne 0).
ROLE = Qt.UserRole
PIECE, GROUPE = "piece", "groupe"


def _pastille(couleur: str) -> QIcon:
    """Petit carré de la couleur de la pièce ou du groupe (GM3)."""
    image = QPixmap(12, 12)
    image.fill(QColor(couleur))
    return QIcon(image)


class OngletModele(QWidget):
    """Vue d'un modèle .rad ou .inp, avec ses pièces et ses groupes.

    Raises (constructeur):
        ImportError : VTK indisponible.
        hub_maillage.ErreurMaillage : fichier illisible ou sans nœud.
    """

    FACTEUR_PNG = 2
    SEUIL_CLIC_PX = 3                      # U14 de hub_gui_vue3d

    def __init__(self, chemin: Path, fabrique_zone: Callable[[], ZoneRendu] = zone_rendu_vtk,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        from vue3d import hub_modele       # U2 : seulement à l'ouverture
        self.chemin = Path(chemin)
        self.zone = fabrique_zone()
        self.vue = hub_modele.VueModele(fenetre=self.zone.fenetre, incrustations=True)
        self.vue.ouvrir(self.chemin)       # ErreurMaillage remonte à la page
        self._appui: tuple[int, int] | None = None
        self._construire()
        self._remplir()
        self._brancher_clic()
        self.actualiser()

    # --- construction --------------------------------------------------------

    def _construire(self) -> None:
        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(0, 6, 0, 0)

        barre = QHBoxLayout()
        self.case_aretes = QCheckBox(tr("Arêtes"))
        self.case_aretes.setChecked(self.vue.aretes)
        self.case_aretes.setToolTip(tr("Dessiner les arêtes des éléments."))
        self.case_aretes.toggled.connect(self._aretes_choisies)
        barre.addWidget(self.case_aretes)
        self.case_sonde = QPushButton(tr("Désigner au clic"))
        self.case_sonde.setCheckable(True)
        self.case_sonde.setChecked(True)
        self.case_sonde.setToolTip(tr("Un clic sans glisser sur le modèle donne sa pièce, "
                                      "l'élément et le nœud le plus proche."))
        barre.addWidget(self.case_sonde)
        barre.addStretch(1)
        bouton_recadrer = QPushButton(tr("Recadrer"))
        bouton_recadrer.clicked.connect(self.recadrer)
        barre.addWidget(bouton_recadrer)
        self.bouton_vues = QToolButton()
        self.bouton_vues.setText(tr("Vues"))
        self.bouton_vues.setPopupMode(QToolButton.InstantPopup)
        menu = QMenu(self.bouton_vues)
        for direction, libelle in VUES:
            menu.addAction(tr(libelle), lambda d=direction: self.orienter(d))  # LG8-ok
        self.bouton_vues.setMenu(menu)
        barre.addWidget(self.bouton_vues)
        self.bouton_png = QPushButton(tr("Capture PNG…"))
        self.bouton_png.clicked.connect(self.exporter_png)
        barre.addWidget(self.bouton_png)
        colonne.addLayout(barre)

        separateur = QSplitter(Qt.Horizontal)
        self.arbre = QTreeWidget()
        self.arbre.setHeaderLabels([tr("Pièces et groupes"), tr("Nombre")])
        entete = self.arbre.header()
        entete.setStretchLastSection(False)
        entete.setSectionResizeMode(0, QHeaderView.Stretch)
        entete.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.arbre.setContextMenuPolicy(Qt.CustomContextMenu)
        self.arbre.customContextMenuRequested.connect(self._menu_arbre)
        self.arbre.itemChanged.connect(self._ligne_cochee)
        self.arbre.currentItemChanged.connect(self._ligne_choisie)
        separateur.addWidget(self.arbre)
        separateur.addWidget(self.zone.widget)

        panneau = QWidget()
        disposition = QVBoxLayout(panneau)
        titre_modele = QLabel(tr("MODÈLE"))
        titre_modele.setProperty("role", "surtitre")
        disposition.addWidget(titre_modele)
        self.etiquette_modele = QLabel()
        self.etiquette_modele.setWordWrap(True)
        self.etiquette_modele.setTextInteractionFlags(Qt.TextSelectableByMouse)
        disposition.addWidget(self.etiquette_modele)
        titre_selection = QLabel(tr("SÉLECTION"))
        titre_selection.setProperty("role", "surtitre")
        disposition.addWidget(titre_selection)
        self.etiquette_selection = QLabel()
        self.etiquette_selection.setWordWrap(True)
        self.etiquette_selection.setTextInteractionFlags(Qt.TextSelectableByMouse)
        disposition.addWidget(self.etiquette_selection)
        self.bouton_effacer = QPushButton(tr("Effacer la sélection"))
        self.bouton_effacer.clicked.connect(self.effacer_selection)
        disposition.addWidget(self.bouton_effacer)
        disposition.addStretch(1)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setWidget(panneau)
        separateur.addWidget(defilement)
        separateur.setStretchFactor(0, 0)
        separateur.setStretchFactor(1, 1)
        separateur.setStretchFactor(2, 0)
        separateur.setSizes([340, 860, 300])
        colonne.addWidget(separateur, 1)

    def _remplir(self) -> None:
        """Arbre des pièces (cochées) et des groupes (décochés, MO5)."""
        resume = self.vue.resume()
        self.arbre.blockSignals(True)
        self.arbre.clear()
        self.racine_pieces = QTreeWidgetItem([tr("Pièces"), str(len(resume["pieces"]))])
        self.racine_groupes = QTreeWidgetItem([tr("Groupes de nœuds"), str(len(resume["groupes"]))])
        self.arbre.addTopLevelItems([self.racine_pieces, self.racine_groupes])
        for piece in resume["pieces"]:
            ligne = QTreeWidgetItem([f"{piece['numero']} · {piece['nom']}".strip(" ·"),
                                     str(piece["elements"])])
            ligne.setData(0, ROLE, (PIECE, piece["numero"]))
            ligne.setFlags(ligne.flags() | Qt.ItemIsUserCheckable)
            ligne.setCheckState(0, Qt.Checked if piece["visible"] else Qt.Unchecked)
            if piece["numero"] in self.vue.pieces_modele:
                ligne.setIcon(0, _pastille(self.vue.couleur_piece(piece["numero"])))
            ligne.setToolTip(0, _texte_piece(piece))
            self.racine_pieces.addChild(ligne)
        for groupe in resume["groupes"]:
            ligne = QTreeWidgetItem([f"{groupe['numero']} · {groupe['nom']}".strip(" ·"),
                                     str(groupe["noeuds"]) if groupe["lu"] else "—"])
            ligne.setData(0, ROLE, (GROUPE, groupe["numero"]))
            if groupe["lu"]:
                ligne.setFlags(ligne.flags() | Qt.ItemIsUserCheckable)
                ligne.setCheckState(0, Qt.Unchecked)
                ligne.setIcon(0, _pastille(self.vue.couleur_groupe(groupe["numero"])))
                ligne.setToolTip(0, tr("Groupe {genre}").format(genre=groupe["genre"]))
            else:
                ligne.setFlags(ligne.flags() & ~Qt.ItemIsEnabled)                # GM5
                ligne.setToolTip(0, tr("Groupe de type {genre} : non lu, ne peut pas être montré.")
                                 .format(genre=groupe["genre"]))
            self.racine_groupes.addChild(ligne)
        self.racine_pieces.setExpanded(True)
        self.racine_groupes.setExpanded(True)
        self.arbre.blockSignals(False)

    # --- clic (GM4) ------------------------------------------------------------

    def _brancher_clic(self) -> None:
        interacteur = self.zone.fenetre.GetInteractor()
        if interacteur is None:
            return
        # Observateurs PASSIFS : voir U14 de hub_gui_vue3d.
        for evenement, geste in (("LeftButtonPressEvent", self._clic_appuye),
                                 ("LeftButtonReleaseEvent", self._clic_relache)):
            numero = interacteur.AddObserver(evenement, geste)
            interacteur.GetCommand(numero).PassiveObserverOn()

    def _clic_appuye(self, interacteur, _evenement) -> None:
        self._appui = tuple(interacteur.GetEventPosition())

    def _clic_relache(self, interacteur, _evenement) -> None:
        appui, self._appui = self._appui, None
        if appui is None or not self.case_sonde.isChecked():
            return
        x, y = interacteur.GetEventPosition()
        if abs(x - appui[0]) <= self.SEUIL_CLIC_PX and abs(y - appui[1]) <= self.SEUIL_CLIC_PX:
            self.sonder_en(x, y)

    def sonder_en(self, x: int, y: int) -> dict | None:
        """Désigne ce qu'il y a sous le pixel (x, y) (origine en bas à gauche)."""
        selection = self.vue.sonder(x, y)
        if selection is not None:
            self.zone.rendre()
            self._etiquettes()
        return selection

    def effacer_selection(self) -> None:
        """Retire la sélection et son repère."""
        self.vue.effacer_selection()
        self.actualiser()

    # --- réglages ----------------------------------------------------------------

    def _aretes_choisies(self, coche: bool) -> None:
        self.vue.regler_aretes(coche)
        self.actualiser()

    def _ligne_cochee(self, ligne: QTreeWidgetItem, colonne: int) -> None:
        donnees = ligne.data(0, ROLE)
        if colonne != 0 or not donnees:
            return
        genre, numero = donnees
        visible = ligne.checkState(0) == Qt.Checked
        if genre == PIECE:
            self.vue.montrer_piece(numero, visible)
        else:
            self.vue.montrer_groupe(numero, visible)
        self.actualiser()

    def _ligne_choisie(self, ligne: QTreeWidgetItem | None, _precedente=None) -> None:
        """Une pièce choisie dans la liste : ses informations dans « Sélection »."""
        donnees = ligne.data(0, ROLE) if ligne is not None else None
        if donnees and donnees[0] == PIECE:
            self.vue.selectionner(donnees[1], None)
            self.actualiser()

    def _menu_arbre(self, position) -> None:
        ligne = self.arbre.itemAt(position)
        donnees = ligne.data(0, ROLE) if ligne is not None else None
        menu = QMenu(self)
        if donnees and donnees[0] == PIECE:
            menu.addAction(tr("Isoler cette pièce"), lambda: self.isoler_piece(donnees[1]))
        menu.addAction(tr("Montrer toutes les pièces"), lambda: self.isoler_piece(None))
        menu.addAction(tr("Cacher tous les groupes"), self.cacher_groupes)
        menu.exec(self.arbre.viewport().mapToGlobal(position))

    def isoler_piece(self, numero: int | None) -> None:
        """Ne montre que la pièce `numero` ; None les montre toutes."""
        self.arbre.blockSignals(True)
        for rang in range(self.racine_pieces.childCount()):
            ligne = self.racine_pieces.child(rang)
            piece = ligne.data(0, ROLE)[1]
            visible = numero is None or piece == numero
            ligne.setCheckState(0, Qt.Checked if visible else Qt.Unchecked)
            self.vue.montrer_piece(piece, visible)
        self.arbre.blockSignals(False)
        self.actualiser()

    def cacher_groupes(self) -> None:
        """Décoche tous les groupes de nœuds."""
        self.arbre.blockSignals(True)
        for rang in range(self.racine_groupes.childCount()):
            ligne = self.racine_groupes.child(rang)
            numero = ligne.data(0, ROLE)[1]
            if numero in self.vue.groupes_modele:
                ligne.setCheckState(0, Qt.Unchecked)
                self.vue.montrer_groupe(numero, False)
        self.arbre.blockSignals(False)
        self.actualiser()

    def orienter(self, direction: str) -> None:
        """Vue selon un axe (P19 de hub_vue3d)."""
        self.vue.orienter(direction)
        self.zone.rendre()

    def recadrer(self) -> None:
        """Caméra sur tout le modèle."""
        self.vue.recadrer()
        self.zone.rendre()

    # --- capture (GM2) -------------------------------------------------------------

    def exporter_png(self) -> Path | None:
        """Capture PNG de la vue, jamais par-dessus un fichier existant."""
        chemin, _ = QFileDialog.getSaveFileName(
            self, tr("Enregistrer la capture"), str(self.chemin.parent / f"{self.chemin.stem}.png"),
            tr("Images PNG (*.png)"), options=QFileDialog.DontConfirmOverwrite)
        if not chemin:
            return None
        destination = Path(chemin)
        if destination.suffix.lower() != ".png":
            destination = destination.with_name(destination.name + ".png")
        if destination.exists():
            self._avertir(tr("Fichier existant"),
                          tr("{chemin}\n\nSimulHub n'écrase jamais un fichier : "
                             "choisissez un autre nom.").format(chemin=destination))
            return None
        try:
            return ecrire_fichier_neuf(destination, self.vue.png(self.FACTEUR_PNG))
        except ErreurAction as erreur:
            self._avertir(tr("Capture impossible"), str(erreur))
            return None

    def _avertir(self, titre: str, message: str) -> None:
        QMessageBox.warning(self, titre, message)

    # --- affichage -------------------------------------------------------------------

    def actualiser(self) -> None:
        """Applique les réglages à la vue, rend, met les textes à jour."""
        self.vue.mettre_a_jour()
        self.zone.rendre()
        self._etiquettes()

    def _etiquettes(self) -> None:
        resume = self.vue.resume()
        self.etiquette_modele.setText(texte_modele(resume))
        self.etiquette_selection.setText(texte_selection_detaille(resume["selection"]))
        self.bouton_effacer.setEnabled(resume["selection"] is not None)

    def titre_court(self) -> str:
        return self.chemin.name

    def arreter_animation(self) -> None:
        """Rien à animer : présent pour que la page traite tous ses onglets pareil."""

    def fermer(self) -> None:
        """Libère la fenêtre OpenGL (U6)."""
        self.zone.fermer()


# =============================================================================
# Textes du panneau
# =============================================================================

def _texte_piece(piece: dict) -> str:
    lignes = [tr("Pièce {numero} : {nom}").format(numero=piece["numero"], nom=piece["nom"])]
    if piece["propriete"] or piece["nom_propriete"]:
        lignes.append(tr("Propriété {numero} {nom}").format(
            numero=piece["propriete"] or "", nom=piece["nom_propriete"]).replace("  ", " "))
    if piece["materiau"] or piece["nom_materiau"]:
        loi = f" ({piece['loi']})" if piece["loi"] else ""
        lignes.append(tr("Matériau {numero} {nom}").format(
            numero=piece["materiau"] or "", nom=piece["nom_materiau"]).replace("  ", " ") + loi)
    lignes.append(tr("{nombre} éléments").format(nombre=piece["elements"]))
    return "\n".join(lignes)


def texte_modele(resume: dict) -> str:
    """Texte du panneau « Modèle » (GM5 : ce qui n'a pas été lu est dit)."""
    if not resume.get("fichier"):
        return ""
    lignes = [Path(resume["fichier"]).name]
    if resume.get("titre"):
        lignes.append(tr("Titre : {titre}").format(titre=resume["titre"]))
    lignes.append(tr("{noeuds} nœuds, {elements} éléments").format(
        noeuds=resume["noeuds"], elements=resume["elements"]))
    for carte, nombre in sorted(resume["par_carte"].items()):
        lignes.append(f"  {carte} : {nombre}")
    if resume["ignorees"]:
        lignes.append(tr("Non lus (non affichés) :"))
        for carte, nombre in sorted(resume["ignorees"].items()):
            lignes.append(f"  {carte} : {nombre}")
    if resume["avertissements"]:
        lignes.append(tr("Avertissements :"))
        lignes.extend(f"  {texte}" for texte in resume["avertissements"])
    return "\n".join(lignes)


def texte_selection_detaille(selection: dict | None) -> str:
    """Texte du panneau « Sélection »."""
    if not selection:
        return tr("Cliquez sur le modèle, ou choisissez une pièce dans la liste.")
    lignes = [tr("Pièce {numero} : {nom}").format(numero=selection["piece"], nom=selection["nom_piece"])]
    if selection["propriete"] or selection["nom_propriete"]:
        lignes.append(tr("Propriété {numero} {nom}").format(
            numero=selection["propriete"] or "", nom=selection["nom_propriete"]).replace("  ", " "))
    if selection["materiau"] or selection["nom_materiau"]:
        loi = f" ({selection['loi']})" if selection["loi"] else ""
        lignes.append(tr("Matériau {numero} {nom}").format(
            numero=selection["materiau"] or "", nom=selection["nom_materiau"]).replace("  ", " ") + loi)
    if selection["element"] is not None:
        lignes.append(tr("Élément {numero} ({carte})").format(
            numero=selection["element"], carte=selection["carte"]))
    if selection["noeud"] is not None:
        x, y, z = selection["position"]
        lignes.append(tr("Nœud {numero} : {x:.6g}, {y:.6g}, {z:.6g}").format(
            numero=selection["noeud"], x=x, y=y, z=z))
    return "\n".join(lignes)


# =============================================================================
# La page Modèle (GM6)
# =============================================================================

class PageModele(PageVue3D):
    """Page « Modèle » du rail : un sous-onglet par .rad ou .inp (GM6).

    Mêmes règles d'onglets que la page Vue 3D (U5, U6), dont elle hérite ;
    seuls les textes, les fichiers acceptés et l'onglet créé changent.
    """

    TITRE = TITRE_PAGE
    BULLE_OUVRIR = BULLE_OUVRIR
    AIDE_VIDE = AIDE_VIDE
    TITRE_DIALOGUE = TITRE_DIALOGUE
    FILTRE = FILTRE
    MESSAGE_MAUVAISE_PAGE = MESSAGE_MAUVAISE_PAGE
    ICONE = "modele"

    def accepte(self, chemin: Path) -> bool:
        """Vrai pour un .rad ou un .inp seulement."""
        return est_modele(chemin)

    def _creer_onglet(self, chemin: Path) -> OngletModele:
        return OngletModele(chemin, fabrique_zone=self.fabrique_zone)
