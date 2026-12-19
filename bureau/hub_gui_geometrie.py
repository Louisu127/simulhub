# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_geometrie.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-19 : chantier mailleur, lot M1, GG1–GG7)
================================================================================

ROLE DU MODULE
--------------
Onglet de la page Modèle pour un fichier CAO (STEP, IGES, BREP) : la
géométrie est lue par Gmsh dans un processus séparé (mailleur/hub_lanceur),
en tâche de fond, puis affichée face par face (vue3d/hub_vue_geometrie). On
choisit des FACES CAO entières à la souris ou dans l'arbre, comme dans
PrePoMax. Aux lots suivants : sélections nommées (M2), maillage (M3).

    +------------------------------------------------------------------+
    | [x] Arêtes   Recadrer   Vues   Capture PNG…                       |
    +-------------------+------------------------------+---------------+
    | Pièces            |                              | GÉOMÉTRIE     |
    |  [x] ■ Plaque  7  |        vue 3D                | FACES CHOISIES|
    |     Face 1 · plan |                              |               |
    +-------------------+------------------------------+---------------+

PLACE DANS L'ARCHITECTURE
-------------------------
    mailleur/hub_lanceur.py       lecture par Gmsh (processus séparé), cache
    vue3d/hub_vue_geometrie.py    objets VTK, face sous un clic
    bureau/hub_gui_geometrie.py   CE MODULE : onglet Qt
    bureau/hub_gui_modele.py      PageModele : crée cet onglet pour un fichier CAO (GM18)

INVARIANTS
----------
GG1 Aucune logique métier ici (G1) : lecture dans mailleur/, géométrie et
    clic dans vue3d/. Ce module affiche et transmet.
GG2 LECTURE EN TÂCHE DE FOND : l'onglet s'ouvre tout de suite avec l'étape
    en cours (« Lecture du fichier CAO… ») et un bouton Arrêter ; l'interface
    ne se fige jamais, même sur un gros assemblage. Une erreur (Gmsh absent,
    fichier illisible) s'affiche DANS l'onglet, avec le motif.
GG3 Rien n'est écrit dans le dossier de l'étude (LM3, LM4) ; la capture PNG
    passe par hub_actions.ecrire_fichier_neuf, jamais par-dessus un fichier
    (GM2).
GG4 GESTES : clic sans glisser sur une face = la choisir seule ; Ctrl+clic =
    l'ajouter ou la retirer ; clic dans le vide = rien ne change ; glisser =
    tourner (observateurs PASSIFS, U14 de hub_gui_vue3d). Survol : la face
    sous la souris est éclairée (au plus une recherche toutes les
    DELAI_SURVOL_MS, et jamais pendant un glisser).
GG5 L'arbre et la vue disent la même chose : choisir une face dans l'arbre
    la choisit dans la vue et inversement ; cocher une pièce la montre.
GG6 Ce qui n'a pas marché est montré (GT3) : faces sans triangulation et
    remarques de Gmsh dans la section GÉOMÉTRIE.
GG7 Interface commune aux onglets de la page (U5, U6, U21) : `chemin`,
    `titre_court`, `arreter_animation`, `fermer` (la lecture en cours est
    arrêtée, puis la fenêtre OpenGL libérée).
================================================================================
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import QThread, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QMenu, QMessageBox, QPushButton,
    QSplitter, QStackedWidget, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from bureau.hub_gui_vue3d import VUES, ZoneRendu, zone_rendu_vtk
from coeur.hub_actions import ErreurAction, ecrire_fichier_neuf
from coeur.hub_core import ErreurSimulHub
from coeur.hub_langue import tr

__version__ = "1.0"

ROLE = Qt.UserRole
PIECE, FACE = "piece", "face"


class TacheGeometrie(QThread):
    """Lecture de la CAO en fil séparé (GG2) : appelle
    hub_lanceur.lire_geometrie et rend la géométrie ou le message d'erreur."""

    avancement = Signal(str)
    termine = Signal(object, str)          # géométrie, message d'erreur ou ""

    def __init__(self, chemin: Path, parent=None) -> None:
        super().__init__(parent)
        from coeur.hub_outils import Execution
        self.chemin = chemin
        self.execution = Execution()

    def run(self) -> None:  # noqa: D401 — nom imposé par Qt
        from mailleur import hub_lanceur
        try:
            geometrie = hub_lanceur.lire_geometrie(self.chemin, sur_avancement=self.avancement.emit,
                                                   execution=self.execution)
        except ErreurSimulHub as erreur:
            self.termine.emit(None, str(erreur))
            return
        except Exception as erreur:  # noqa: BLE001 — jamais d'exception perdue dans un fil
            self.termine.emit(None, f"{type(erreur).__name__} : {erreur}")
            return
        self.termine.emit(geometrie, "")


def _pastille(couleur: str) -> QIcon:
    image = QPixmap(12, 12)
    image.fill(QColor(couleur))
    return QIcon(image)


class OngletGeometrie(QWidget):
    """Onglet d'un fichier CAO dans la page Modèle (GG1–GG7).

    `lancer=False` (tests) : ne démarre pas la lecture ; on appelle
    `afficher(geometrie)` ou `echec(message)` soi-même.
    """

    FACTEUR_PNG = 2
    SEUIL_CLIC_PX = 3                      # U14 de hub_gui_vue3d
    DELAI_SURVOL_MS = 40                   # GG4

    def __init__(self, chemin: Path, fabrique_zone: Callable[[], ZoneRendu] = zone_rendu_vtk,
                 parent: QWidget | None = None, lancer: bool = True) -> None:
        super().__init__(parent)
        from vue3d import hub_vue_geometrie     # U2 : VTK seulement à l'ouverture
        self.chemin = Path(chemin)
        self.zone = fabrique_zone()
        self.vue = hub_vue_geometrie.VueGeometrie(fenetre=self.zone.fenetre, incrustations=True)
        self.geometrie = None
        self.faces_choisies: list[int] = []     # dans l'ordre des clics
        self.tache: TacheGeometrie | None = None
        self._appui: tuple[int, int] | None = None
        self._lignes_faces: dict[int, QTreeWidgetItem] = {}
        self._lignes_pieces: dict[int, QTreeWidgetItem] = {}
        self._survol_en_attente: tuple[int, int] | None = None
        self._minuterie_survol = QTimer(self)
        self._minuterie_survol.setSingleShot(True)
        self._minuterie_survol.timeout.connect(self._survoler)
        self._construire()
        self._brancher_souris()
        if lancer:
            self.lancer_lecture()

    # --- construction ----------------------------------------------------------

    def _construire(self) -> None:
        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(0, 6, 0, 0)
        barre = QHBoxLayout()
        self.case_aretes = QCheckBox(tr("Arêtes"))
        self.case_aretes.setChecked(True)
        self.case_aretes.setToolTip(tr("Dessiner les arêtes de la CAO."))
        self.case_aretes.toggled.connect(self._aretes_choisies)
        barre.addWidget(self.case_aretes)
        aide = QLabel(tr("Clic : choisir une face · Ctrl+clic : ajouter ou retirer · glisser : tourner"))
        aide.setProperty("role", "note")
        barre.addWidget(aide, 1)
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

        # Centre : attente (GG2) ou vue.
        self.pile = QStackedWidget()
        attente = QWidget()
        bloc = QVBoxLayout(attente)
        bloc.addStretch(1)
        self.etiquette_attente = QLabel(tr("Lecture de la géométrie…"))
        self.etiquette_attente.setAlignment(Qt.AlignCenter)
        self.etiquette_attente.setWordWrap(True)
        bloc.addWidget(self.etiquette_attente)
        self.bouton_arreter = QPushButton(tr("Arrêter"))
        self.bouton_arreter.clicked.connect(self.arreter_lecture)
        bloc.addWidget(self.bouton_arreter, 0, Qt.AlignCenter)
        self.bouton_relire = QPushButton(tr("Relire"))
        self.bouton_relire.clicked.connect(self.lancer_lecture)
        self.bouton_relire.setVisible(False)
        bloc.addWidget(self.bouton_relire, 0, Qt.AlignCenter)
        bloc.addStretch(2)
        self.pile.addWidget(attente)

        separateur = QSplitter(Qt.Horizontal)
        self.arbre = QTreeWidget()
        self.arbre.setHeaderLabels([tr("Géométrie"), tr("Faces")])
        entete = self.arbre.header()
        entete.setStretchLastSection(False)
        entete.setSectionResizeMode(0, QHeaderView.Stretch)
        entete.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.arbre.setSelectionMode(QTreeWidget.ExtendedSelection)
        self.arbre.itemChanged.connect(self._ligne_cochee)
        self.arbre.itemSelectionChanged.connect(self._selection_arbre)
        separateur.addWidget(self.arbre)
        separateur.addWidget(self.zone.widget)
        panneau = QWidget()
        disposition = QVBoxLayout(panneau)
        titre = QLabel(tr("GÉOMÉTRIE"))
        titre.setProperty("role", "surtitre")
        disposition.addWidget(titre)
        self.etiquette_geometrie = QLabel()
        self.etiquette_geometrie.setWordWrap(True)
        self.etiquette_geometrie.setTextInteractionFlags(Qt.TextSelectableByMouse)
        disposition.addWidget(self.etiquette_geometrie)
        titre = QLabel(tr("FACES CHOISIES"))
        titre.setProperty("role", "surtitre")
        disposition.addWidget(titre)
        self.etiquette_faces = QLabel()
        self.etiquette_faces.setWordWrap(True)
        self.etiquette_faces.setTextInteractionFlags(Qt.TextSelectableByMouse)
        disposition.addWidget(self.etiquette_faces)
        self.bouton_vider = QPushButton(tr("Vider le choix"))
        self.bouton_vider.clicked.connect(lambda: self.choisir_faces([]))
        disposition.addWidget(self.bouton_vider)
        note = QLabel(tr("Les faces choisies serviront aux sélections nommées et aux conditions "
                         "(prochain lot) : elles s'appliqueront aux nœuds quel que soit le maillage."))
        note.setWordWrap(True)
        note.setProperty("role", "note")
        disposition.addWidget(note)
        disposition.addStretch(1)
        separateur.addWidget(panneau)
        separateur.setStretchFactor(1, 1)
        separateur.setSizes([240, 700, 260])
        self.pile.addWidget(separateur)
        colonne.addWidget(self.pile, 1)
        self._maj_faces()

    # --- lecture (GG2) ------------------------------------------------------------

    def lancer_lecture(self) -> None:
        """Démarre la lecture par Gmsh dans un fil séparé."""
        if self.tache is not None and self.tache.isRunning():
            return
        self.pile.setCurrentIndex(0)
        self.etiquette_attente.setText(tr("Lecture de la géométrie…"))
        self.bouton_arreter.setVisible(True)
        self.bouton_relire.setVisible(False)
        self.tache = TacheGeometrie(self.chemin, self)
        self.tache.avancement.connect(self.etiquette_attente.setText)
        self.tache.termine.connect(self._lecture_finie)
        self.tache.start()

    def arreter_lecture(self) -> None:
        """Bouton Arrêter (LM6)."""
        if self.tache is not None:
            self.tache.execution.arreter()

    def _lecture_finie(self, geometrie, message: str) -> None:
        if geometrie is None:
            self.echec(message)
        else:
            self.afficher(geometrie)

    def echec(self, message: str) -> None:
        """Montre le motif dans l'onglet (GG2) et propose de relire."""
        self.pile.setCurrentIndex(0)
        self.etiquette_attente.setText(tr("Géométrie non lue.\n\n{motif}").format(motif=message))
        self.bouton_arreter.setVisible(False)
        self.bouton_relire.setVisible(True)

    def afficher(self, geometrie) -> None:
        """Affiche une géométrie lue (aussi appelé directement par les tests)."""
        self.geometrie = geometrie
        self.vue.ouvrir_geometrie(geometrie, self.chemin.name)
        self._remplir_arbre()
        self._maj_geometrie()
        self.pile.setCurrentIndex(1)
        self.zone.rendre()

    # --- arbre (GG5) -------------------------------------------------------------------

    def _remplir_arbre(self) -> None:
        from mailleur.hub_geometrie import libelle_genre
        g = self.geometrie
        self.arbre.blockSignals(True)
        self.arbre.clear()
        self._lignes_faces, self._lignes_pieces = {}, {}
        for tag in sorted(g.pieces):
            piece = g.pieces[tag]
            ligne = QTreeWidgetItem([piece.nom, str(len(piece.faces))])
            ligne.setData(0, ROLE, (PIECE, tag))
            ligne.setFlags(ligne.flags() | Qt.ItemIsUserCheckable)
            ligne.setCheckState(0, Qt.Checked)
            if tag in self.vue.pieces_cao:
                ligne.setIcon(0, _pastille(self.vue.couleur_piece(tag)))
            self.arbre.addTopLevelItem(ligne)
            self._lignes_pieces[tag] = ligne
            for face in piece.faces:
                if face in self._lignes_faces or face not in g.faces:
                    continue                                    # face commune : une seule ligne
                enfant = QTreeWidgetItem([tr("Face {numero} · {genre}").format(
                    numero=face, genre=libelle_genre(g.faces[face].genre)), ""])
                enfant.setData(0, ROLE, (FACE, face))
                ligne.addChild(enfant)
                self._lignes_faces[face] = enfant
        self.arbre.blockSignals(False)

    def _ligne_cochee(self, ligne: QTreeWidgetItem, colonne: int) -> None:
        donnees = ligne.data(0, ROLE)
        if colonne == 0 and donnees and donnees[0] == PIECE:
            self.vue.montrer_piece(donnees[1], ligne.checkState(0) == Qt.Checked)
            self.vue.mettre_a_jour()
            self.zone.rendre()

    def _selection_arbre(self) -> None:
        faces = [l.data(0, ROLE)[1] for l in self.arbre.selectedItems()
                 if l.data(0, ROLE) and l.data(0, ROLE)[0] == FACE]
        pieces = [l.data(0, ROLE)[1] for l in self.arbre.selectedItems()
                  if l.data(0, ROLE) and l.data(0, ROLE)[0] == PIECE]
        for tag in pieces:                                      # une pièce = toutes ses faces
            faces += [f for f in self.geometrie.pieces[tag].faces if f not in faces]
        self._appliquer_choix(faces, depuis_arbre=True)

    # --- choix des faces (GG4, GG5) ---------------------------------------------------

    def choisir_faces(self, faces) -> None:
        """Remplace le choix par `faces` (numéros CAO)."""
        self._appliquer_choix(list(faces))

    def basculer_face(self, face: int) -> bool:
        """Ajoute la face au choix, ou l'en retire. Rend True si elle est choisie."""
        faces = list(self.faces_choisies)
        if face in faces:
            faces.remove(face)
        else:
            faces.append(face)
        self._appliquer_choix(faces)
        return face in self.faces_choisies

    def _appliquer_choix(self, faces: list[int], depuis_arbre: bool = False) -> None:
        connues = self.geometrie.faces if self.geometrie is not None else {}
        self.faces_choisies = [int(f) for f in dict.fromkeys(faces) if int(f) in connues]
        self.vue.montrer_faces(self.faces_choisies)
        self.vue.designer(self.faces_choisies[-1] if self.faces_choisies else None)
        if not depuis_arbre:
            self.arbre.blockSignals(True)
            self.arbre.clearSelection()
            for face in self.faces_choisies:
                ligne = self._lignes_faces.get(face)
                if ligne is not None:
                    ligne.setSelected(True)
                    self.arbre.scrollToItem(ligne)
            self.arbre.blockSignals(False)
        self._maj_faces()
        self.zone.rendre()

    def _maj_faces(self) -> None:
        from vue3d.hub_vue_geometrie import texte_face
        if not self.faces_choisies:
            self.etiquette_faces.setText(tr("Aucune face choisie. Cliquez sur une face dans la vue "
                                            "ou dans l'arbre."))
        elif len(self.faces_choisies) == 1:
            self.etiquette_faces.setText(texte_face(self.geometrie, self.faces_choisies[0]))
        else:
            self.etiquette_faces.setText(tr("{nombre} faces : {liste}").format(
                nombre=len(self.faces_choisies), liste=", ".join(map(str, self.faces_choisies))))
        self.bouton_vider.setEnabled(bool(self.faces_choisies))

    def _maj_geometrie(self) -> None:
        self.etiquette_geometrie.setText(texte_geometrie(self.geometrie.resume()))

    # --- souris (GG4) -------------------------------------------------------------------

    def _brancher_souris(self) -> None:
        interacteur = self.zone.fenetre.GetInteractor()
        if interacteur is None:
            return
        for evenement, geste in (("LeftButtonPressEvent", self._clic_appuye),
                                 ("LeftButtonReleaseEvent", self._clic_relache),
                                 ("MouseMoveEvent", self._souris_bouge)):
            numero = interacteur.AddObserver(evenement, geste)
            interacteur.GetCommand(numero).PassiveObserverOn()

    def _clic_appuye(self, interacteur, _evenement) -> None:
        self._appui = tuple(interacteur.GetEventPosition())

    def _clic_relache(self, interacteur, _evenement) -> None:
        appui, self._appui = self._appui, None
        if appui is None or self.geometrie is None:
            return
        x, y = interacteur.GetEventPosition()
        if abs(x - appui[0]) > self.SEUIL_CLIC_PX or abs(y - appui[1]) > self.SEUIL_CLIC_PX:
            return
        self.cliquer(x, y, ajouter=bool(interacteur.GetControlKey()))

    def cliquer(self, x: float, y: float, ajouter: bool = False) -> int | None:
        """Clic au pixel (x, y) : choisit la face touchée (seule, ou en plus
        avec Ctrl). Rend le numéro de face, ou None (clic dans le vide, GG4)."""
        touche = self.vue.face_sous(x, y)
        if touche is None:
            return None
        if ajouter:
            self.basculer_face(touche["face"])
        else:
            self.choisir_faces([touche["face"]])
        return touche["face"]

    def _souris_bouge(self, interacteur, _evenement) -> None:
        if self._appui is not None or self.geometrie is None:   # pas pendant un glisser
            return
        self._survol_en_attente = tuple(interacteur.GetEventPosition())
        if not self._minuterie_survol.isActive():
            self._minuterie_survol.start(self.DELAI_SURVOL_MS)

    def _survoler(self) -> None:
        if self._survol_en_attente is None:
            return
        x, y = self._survol_en_attente
        touche = self.vue.face_sous(x, y)
        self.vue.montrer_survol(touche["face"] if touche else None)
        self.zone.rendre()

    # --- vue ---------------------------------------------------------------------------

    def _aretes_choisies(self, cochee: bool) -> None:
        self.vue.regler_aretes(cochee)
        self.vue.mettre_a_jour()
        self.zone.rendre()

    def orienter(self, direction: str) -> None:
        self.vue.orienter(direction)
        self.zone.rendre()

    def recadrer(self) -> None:
        self.vue.recadrer()
        self.zone.rendre()

    def exporter_png(self) -> Path | None:
        """Capture PNG de la vue, jamais par-dessus un fichier existant (GG3)."""
        chemin, _ = QFileDialog.getSaveFileName(
            self, tr("Enregistrer la capture"), str(self.chemin.parent / f"{self.chemin.stem}.png"),
            tr("Images PNG (*.png)"), options=QFileDialog.DontConfirmOverwrite)
        if not chemin:
            return None
        destination = Path(chemin)
        if destination.suffix.lower() != ".png":
            destination = destination.with_name(destination.name + ".png")
        if destination.exists():
            QMessageBox.warning(self, tr("Fichier existant"),
                                tr("{chemin}\n\nSimulHub n'écrase jamais un fichier : "
                                   "choisissez un autre nom.").format(chemin=destination))
            return None
        try:
            return ecrire_fichier_neuf(destination, self.vue.png(self.FACTEUR_PNG))
        except ErreurAction as erreur:
            QMessageBox.warning(self, tr("Capture impossible"), str(erreur))
            return None

    # --- interface commune des onglets (GG7) -------------------------------------------

    def titre_court(self) -> str:
        return self.chemin.name

    def arreter_animation(self) -> None:
        """Rien à animer."""

    def fermer(self) -> None:
        """Arrête la lecture en cours, puis libère la fenêtre OpenGL (U6)."""
        self._minuterie_survol.stop()
        if self.tache is not None and self.tache.isRunning():
            self.tache.execution.arreter()
            self.tache.wait(5000)
        self.zone.fermer()


def texte_geometrie(resume: dict) -> str:
    """Résumé de la géométrie pour la section GÉOMÉTRIE (GG6)."""
    lignes = [tr("{pieces} pièce(s), {faces} faces, {aretes} arêtes").format(
        pieces=resume["pieces"], faces=resume["faces"], aretes=resume["aretes"])]
    (x0, y0, z0), (x1, y1, z1) = resume["boite"]
    lignes.append(tr("Encombrement : {dx:.4g} × {dy:.4g} × {dz:.4g} {unite}").format(
        dx=x1 - x0, dy=y1 - y0, dz=z1 - z0, unite=resume["unite"]))
    if resume["version_gmsh"]:
        lignes.append(tr("Lu par Gmsh {version}").format(version=resume["version_gmsh"]))
    if resume["faces_sans_triangle"]:
        lignes.append(tr("⚠ Faces non affichables (triangulation échouée) : {liste}").format(
            liste=", ".join(map(str, resume["faces_sans_triangle"]))))
    for remarque in resume["avertissements"][:5]:
        lignes.append("⚠ " + remarque)
    return "\n".join(lignes)
