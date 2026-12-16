# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_vue3d.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-16) — vue 3D de bureau, lot 2
================================================================================

ROLE DU MODULE
--------------
La page « Vue 3D » de SimulHub bureau : un sous-onglet par fichier .vtkhdf
ouvert, comme la page Courbes. Chaque onglet a trois zones :

    +-----------+--------------------------------+------------------+
    | Pièces    |                                | Champ            |
    | [x] Plate |        vue 3D (VTK)            | Pas de temps     |
    | [x] Impac |                                | Éléments érodés  |
    |           |                                | Coupe            |
    |           |                                | Échelle, mesures |
    +-----------+--------------------------------+------------------+

Cet agencement est celui que le pré-traitement réutilisera (feuille de route
de la vue 3D, fichiers du projet : bureau_vue3d/).

PLACE DANS L'ARCHITECTURE
-------------------------
    vue3d/hub_vue3d.py    lecture du .vtkhdf et filtres VTK (commun au serveur)
          |
    hub_gui_vue3d.py      CE MODULE : affichage et réglages, en Qt
          |
    hub_gui.py            page du rail (G28), ouverture d'un fichier par
                          l'outil interne « vue3d » (I19 du cœur)

Le module se lance aussi seul : lancer_vue3d.py [fichiers .vtkhdf…]

INVARIANTS
----------
U1  Aucune logique métier ici (G1) : lecture, érodés, coupe, échelle,
    liste des champs sont dans vue3d/hub_vue3d. Ce module affiche et
    transmet les réglages, rien d'autre.
U2  VTK est importé PARESSEUSEMENT, à l'ouverture du premier fichier.
    Importer ce module ne charge ni VTK ni vue3d : SimulHub démarre et la
    page s'affiche sans VTK ; ouvrir un fichier dit alors quoi installer.
U3  Lecture seule : ce module n'écrit rien, nulle part (P1 de hub_vue3d).
U4  Le rendu se fait dans le fil principal, après chaque mise à jour, par
    ZoneRendu.rendre() (P7 : hub_vue3d n'appelle jamais Render()).
U5  Un même fichier n'est jamais ouvert dans deux onglets (chemin résolu) :
    un pas pèse jusqu'à 500 Mo, l'ouvrir deux fois doublerait la mémoire.
U6  Fermer un onglet libère d'abord la fenêtre OpenGL (ZoneRendu.fermer)
    puis détruit le widget. Détruire un widget VTK sans Finalize() laisse
    un contexte OpenGL orphelin, cause connue de plantage à la fermeture.
U7  Le curseur de pas ne lit qu'au RELÂCHEMENT (setTracking(False)) :
    glisser sur 400 pas en lirait sinon des dizaines, de 500 Mo chacun.
U8  Les durées de la dernière lecture et du dernier affichage sont
    montrées dans l'onglet : c'est la mesure demandée sur les vrais
    calculs avant d'optimiser (étude de la vue 3D, section 12).
U9  Aucune couleur ici (G25) ; tout bouton porte un texte (G26).
================================================================================
"""

from __future__ import annotations

import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from bureau import hub_theme

__version__ = "1.0"

FILTRE_FICHIERS = "Résultats VTKHDF (*.vtkhdf *.hdf)"
MESSAGE_SANS_VTK = (
    "La vue 3D a besoin de la bibliothèque VTK, qui n'est pas installée "
    "dans le Python de SimulHub ({erreur}).\n\n"
    "Lancez Installer_dependances.bat, puis relancez SimulHub."
)
# Libellés des coupes, dans l'ordre de la liste ; la clé est celle de hub_vue3d.
COUPES = (("Aucune", ""), ("Plan normal à X", "x"), ("Plan normal à Y", "y"),
          ("Plan normal à Z", "z"))


# =============================================================================
# Zone de rendu : le widget VTK, ou son remplaçant dans les tests
# =============================================================================

@dataclass
class ZoneRendu:
    """Ce dont l'onglet a besoin pour afficher : un widget, une fenêtre VTK,
    et deux gestes (rendre, fermer). Les tests en fournissent une sans
    OpenGL (voir fabrique_zone de PageVue3D)."""
    widget: QWidget
    fenetre: object                        # vtkRenderWindow
    rendre: Callable[[], None]
    fermer: Callable[[], None]


def zone_rendu_vtk() -> ZoneRendu:
    """Crée le vrai widget VTK dans Qt (U2 : import fait ici seulement).

    Raises:
        ImportError : VTK absent ; l'appelant affiche MESSAGE_SANS_VTK.
    """
    import vtkmodules.qt
    # PySide6 est déjà chargé, VTK le choisirait seul ; on le fixe pour qu'un
    # PyQt installé par ailleurs dans le même Python ne soit jamais pris.
    vtkmodules.qt.PyQtImpl = "PySide6"
    from vtkmodules.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
    import vtkmodules.vtkInteractionStyle  # noqa: F401  style trackball
    import vtkmodules.vtkRenderingOpenGL2  # noqa: F401  rendu OpenGL

    widget = QVTKRenderWindowInteractor()
    fenetre = widget.GetRenderWindow()
    interacteur = fenetre.GetInteractor()
    interacteur.GetInteractorStyle().SetCurrentStyleToTrackballCamera()
    widget.Initialize()

    def fermer() -> None:
        widget.Finalize()                  # U6 : contexte OpenGL libéré d'abord

    return ZoneRendu(widget=widget, fenetre=fenetre, rendre=fenetre.Render, fermer=fermer)


# =============================================================================
# Un onglet : un fichier .vtkhdf
# =============================================================================

class OngletVue3D(QWidget):
    """Vue 3D d'un fichier, avec ses pièces et ses réglages.

    Raises (constructeur):
        ImportError : VTK ou vue3d indisponible (U2).
        hub_vue3d.ErreurVue3D : fichier absent ou illisible.
    """

    def __init__(self, chemin: Path, fabrique_zone: Callable[[], ZoneRendu] = zone_rendu_vtk,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        from vue3d import hub_vue3d        # U2 : seulement à l'ouverture
        self.chemin = Path(chemin)
        self.zone = fabrique_zone()
        self.vue = hub_vue3d.Vue3D(fenetre=self.zone.fenetre)
        debut = time.perf_counter()
        self.vue.ouvrir(self.chemin)       # ErreurVue3D remonte à la page
        self.duree_lecture = time.perf_counter() - debut
        self.duree_affichage = 0.0
        self._construire()
        self._remplir()
        self.actualiser(recadrer=True)

    # --- construction --------------------------------------------------------

    def _construire(self) -> None:
        rangee = QHBoxLayout(self)
        rangee.setContentsMargins(0, 0, 0, 0)
        separateur = QSplitter(Qt.Horizontal)
        rangee.addWidget(separateur)

        # Gauche : pièces, cochées = visibles.
        gauche = QWidget()
        colonne = QVBoxLayout(gauche)
        colonne.setContentsMargins(8, 8, 4, 8)
        titre = QLabel("Pièces")
        titre.setProperty("role", "titre_liste")
        colonne.addWidget(titre)
        self.liste_pieces = QListWidget()
        self.liste_pieces.setToolTip("Décochez une pièce pour la masquer.")
        self.liste_pieces.itemChanged.connect(self._piece_cochee)
        colonne.addWidget(self.liste_pieces, 1)
        separateur.addWidget(gauche)

        # Centre : la vue.
        separateur.addWidget(self.zone.widget)

        # Droite : réglages.
        droite = QWidget()
        formulaire = QFormLayout(droite)
        formulaire.setContentsMargins(4, 8, 8, 8)

        self.choix_champ = QComboBox()
        self.choix_champ.setToolTip("Champ affiché en couleur. Seul ce champ est lu "
                                    "dans le fichier (plus rapide sur un gros calcul).")
        self.choix_champ.currentIndexChanged.connect(self._champ_choisi)
        formulaire.addRow("Champ", self.choix_champ)

        self.curseur_pas = QSlider(Qt.Horizontal)
        self.curseur_pas.setTracking(False)                         # U7
        self.curseur_pas.setToolTip("Pas de temps. Le pas n'est lu qu'au relâchement.")
        self.curseur_pas.valueChanged.connect(self._pas_choisi)
        self.saisie_pas = QSpinBox()
        self.saisie_pas.setToolTip("Numéro du pas de temps (à partir de 0).")
        self.saisie_pas.setKeyboardTracking(False)                  # U7, au clavier
        self.saisie_pas.valueChanged.connect(self._pas_choisi)
        ligne_pas = QHBoxLayout()
        ligne_pas.addWidget(self.curseur_pas, 1)
        ligne_pas.addWidget(self.saisie_pas)
        formulaire.addRow("Pas", ligne_pas)
        self.etiquette_temps = QLabel()
        self.etiquette_temps.setProperty("role", "secondaire")
        formulaire.addRow("Temps", self.etiquette_temps)

        self.case_erodes = QCheckBox("Masquer les éléments érodés")
        self.case_erodes.setToolTip("Masque les éléments dont Erosion_status vaut 0 "
                                    "(pièces SPH jamais filtrées).")
        self.case_erodes.setChecked(self.vue.eroder)
        self.case_erodes.toggled.connect(self._erodes_choisis)
        formulaire.addRow("", self.case_erodes)

        self.choix_coupe = QComboBox()
        for libelle, cle in COUPES:
            self.choix_coupe.addItem(libelle, cle)
        self.choix_coupe.setToolTip("Coupe le modèle par un plan normal à un axe.")
        self.choix_coupe.currentIndexChanged.connect(self._coupe_choisie)
        formulaire.addRow("Coupe", self.choix_coupe)
        self.curseur_coupe = QSlider(Qt.Horizontal)
        self.curseur_coupe.setRange(0, 100)
        self.curseur_coupe.setValue(round(self.vue.position_coupe * 100))
        self.curseur_coupe.setTracking(False)
        self.curseur_coupe.setToolTip("Position du plan, en % de l'étendue du modèle.")
        self.curseur_coupe.valueChanged.connect(self._coupe_choisie)
        formulaire.addRow("Position", self.curseur_coupe)
        self.case_inverser = QCheckBox("Garder l'autre côté")
        self.case_inverser.setToolTip("Inverse le côté du modèle conservé par la coupe.")
        self.case_inverser.toggled.connect(self._coupe_choisie)
        formulaire.addRow("", self.case_inverser)

        self.etiquette_plage = QLabel()
        self.etiquette_plage.setProperty("role", "secondaire")
        formulaire.addRow("Échelle", self.etiquette_plage)

        bouton_recadrer = QPushButton("Recadrer")
        hub_theme.poser_icone(bouton_recadrer, "agrandir")
        bouton_recadrer.setToolTip("Remettre tout le modèle dans la vue.")
        bouton_recadrer.clicked.connect(lambda: self.actualiser(recadrer=True))
        formulaire.addRow("", bouton_recadrer)

        self.etiquette_mesure = QLabel()
        self.etiquette_mesure.setProperty("role", "secondaire")
        self.etiquette_mesure.setWordWrap(True)
        self.etiquette_mesure.setToolTip("Durées du dernier changement (U8) : utiles pour "
                                         "juger la vitesse sur un gros calcul.")
        formulaire.addRow("Mesure", self.etiquette_mesure)
        separateur.addWidget(droite)

        separateur.setStretchFactor(0, 0)
        separateur.setStretchFactor(1, 1)
        separateur.setStretchFactor(2, 0)
        separateur.setSizes([180, 800, 260])

    def _remplir(self) -> None:
        """Remplit pièces, champs et bornes du pas d'après le fichier ouvert."""
        self.liste_pieces.blockSignals(True)
        self.liste_pieces.clear()
        for nom in self.vue.noms_pieces():
            element = QListWidgetItem(nom)
            element.setFlags(element.flags() | Qt.ItemIsUserCheckable)
            element.setCheckState(Qt.Checked)
            self.liste_pieces.addItem(element)
        self.liste_pieces.blockSignals(False)

        resume = self.vue.resume()
        self.choix_champ.blockSignals(True)
        self.choix_champ.clear()
        self.choix_champ.addItem("(couleur unie)", "")
        for champ in resume["champs"]:
            self.choix_champ.addItem(champ["title"], champ["value"])
        self.choix_champ.blockSignals(False)

        dernier = max(0, self.vue.nombre_de_pas - 1)
        for reglage in (self.curseur_pas, self.saisie_pas):
            reglage.blockSignals(True)
            reglage.setRange(0, dernier)
            reglage.setValue(self.vue.pas)
            reglage.blockSignals(False)
        self.curseur_pas.setEnabled(dernier > 0)
        self.saisie_pas.setEnabled(dernier > 0)

    # --- réglages -> vue -----------------------------------------------------

    def _lire(self, geste: Callable[[], None]) -> None:
        """Exécute un geste qui relit le fichier, curseur d'attente et durée (U8)."""
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            debut = time.perf_counter()
            geste()
            self.duree_lecture = time.perf_counter() - debut
        finally:
            QApplication.restoreOverrideCursor()

    def _champ_choisi(self, _index: int = 0) -> None:
        cle = self.choix_champ.currentData() or ""
        self._lire(lambda: self.vue.choisir_champ(cle))
        self.actualiser()

    def _pas_choisi(self, pas: int) -> None:
        # Curseur et saisie se suivent sans se relancer l'un l'autre.
        for reglage in (self.curseur_pas, self.saisie_pas):
            reglage.blockSignals(True)
            reglage.setValue(pas)
            reglage.blockSignals(False)
        if pas == self.vue.pas:
            return
        self._lire(lambda: self.vue.choisir_pas(pas))
        self.actualiser()

    def _erodes_choisis(self, coche: bool) -> None:
        self.vue.eroder = bool(coche)
        self.actualiser()

    def _coupe_choisie(self, *_arguments) -> None:
        self.vue.axe_coupe = self.choix_coupe.currentData() or ""
        self.vue.position_coupe = self.curseur_coupe.value() / 100.0
        self.vue.inverser_coupe = self.case_inverser.isChecked()
        avec_coupe = bool(self.vue.axe_coupe)
        self.curseur_coupe.setEnabled(avec_coupe)
        self.case_inverser.setEnabled(avec_coupe)
        self.actualiser()

    def _piece_cochee(self, element: QListWidgetItem) -> None:
        self.vue.montrer_piece(element.text(), element.checkState() == Qt.Checked)
        self.actualiser()

    # --- affichage -----------------------------------------------------------

    def actualiser(self, recadrer: bool = False) -> None:
        """Recalcule les filtres (hub_vue3d), puis rend (U4) et met à jour
        les étiquettes."""
        debut = time.perf_counter()
        self.vue.mettre_a_jour()
        if recadrer:
            self.vue.recadrer()
        self.zone.rendre()
        self.duree_affichage = time.perf_counter() - debut
        self._etiquettes()

    def _etiquettes(self) -> None:
        resume = self.vue.resume()
        self.etiquette_temps.setText(
            f"{resume['temps']:.6g}  (pas {resume['pas']} sur {resume['nombre_de_pas'] - 1})")
        if resume["champ"]:
            mini, maxi = resume["plage"]
            self.etiquette_plage.setText(f"{mini:.4g} … {maxi:.4g}")
        else:
            self.etiquette_plage.setText("—")
        self.etiquette_mesure.setText(
            f"Lecture {self.duree_lecture:.2f} s · affichage {self.duree_affichage:.2f} s")
        avec_coupe = bool(self.vue.axe_coupe)
        self.curseur_coupe.setEnabled(avec_coupe)
        self.case_inverser.setEnabled(avec_coupe)

    def titre_court(self) -> str:
        return self.chemin.name

    def fermer(self) -> None:
        """Libère la fenêtre OpenGL (U6). L'appelant détruit ensuite le widget."""
        self.zone.fermer()


# =============================================================================
# La page : des onglets
# =============================================================================

class PageVue3D(QWidget):
    """Page « Vue 3D » du rail (G28 de hub_gui) : un sous-onglet par fichier.

    `fabrique_zone` crée la zone de rendu de chaque onglet : le widget VTK
    par défaut, une zone sans OpenGL dans les tests.
    """

    nombre_change = Signal(int)            # nombre d'onglets ouverts

    def __init__(self, dossier_depart: Callable[[], Path | None] | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.fabrique_zone: Callable[[], ZoneRendu] = zone_rendu_vtk
        self._dossier_depart = dossier_depart or (lambda: None)
        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(16, 14, 16, 12)
        haut = QHBoxLayout()
        titre = QLabel("Vue 3D")
        titre.setProperty("role", "titre_liste")
        haut.addWidget(titre, 1)
        bouton_ouvrir = QPushButton("Ouvrir un fichier…")
        hub_theme.poser_icone(bouton_ouvrir, "dossier_ouvert")
        bouton_ouvrir.setToolTip("Ouvrir un résultat .vtkhdf dans un nouveau sous-onglet.")
        bouton_ouvrir.clicked.connect(self.choisir_fichier)
        haut.addWidget(bouton_ouvrir)
        colonne.addLayout(haut)
        self.aucun_fichier = QLabel(
            "Aucun fichier ouvert. Depuis une étude : double-clic sur une animation "
            "convertie (.vtkhdf), ou « Ouvrir un fichier… ».")
        self.aucun_fichier.setProperty("role", "vide")
        self.aucun_fichier.setWordWrap(True)
        colonne.addWidget(self.aucun_fichier)
        self.onglets = QTabWidget()
        self.onglets.setTabsClosable(True)
        self.onglets.setDocumentMode(True)
        self.onglets.setMovable(True)
        self.onglets.tabCloseRequested.connect(self.fermer_onglet)
        colonne.addWidget(self.onglets, 1)
        self._actualiser()

    # --- ouverture -----------------------------------------------------------

    def onglet_de(self, chemin: Path) -> OngletVue3D | None:
        """Onglet déjà ouvert sur ce fichier (U5), ou None."""
        cible = Path(chemin).resolve()
        for index in range(self.onglets.count()):
            onglet = self.onglets.widget(index)
            if onglet.chemin.resolve() == cible:
                return onglet
        return None

    def ouvrir(self, chemin: Path) -> OngletVue3D | None:
        """Ouvre un fichier dans un sous-onglet, ou montre celui qui l'a déjà.

        Returns:
            L'onglet affiché, ou None si l'ouverture a échoué (message montré).
        """
        deja = self.onglet_de(chemin)
        if deja is not None:
            self.onglets.setCurrentWidget(deja)
            return deja
        try:
            from vue3d import hub_vue3d                                   # U2
            onglet = OngletVue3D(Path(chemin), fabrique_zone=self.fabrique_zone)
        except ImportError as erreur:     # VTK absent : vue3d ou le widget Qt de VTK
            self._avertir("Vue 3D indisponible", MESSAGE_SANS_VTK.format(erreur=erreur))
            return None
        except hub_vue3d.ErreurVue3D as erreur:
            self._avertir("Ouverture impossible", str(erreur))
            return None
        index = self.onglets.addTab(onglet, hub_theme.icone("vue3d"), onglet.titre_court())
        self.onglets.setTabToolTip(index, str(onglet.chemin))
        self.onglets.setCurrentIndex(index)
        self._actualiser()
        return onglet

    def choisir_fichier(self) -> None:
        """Bouton « Ouvrir un fichier… »."""
        depart = self._dossier_depart()
        chemin, _ = QFileDialog.getOpenFileName(
            self, "Ouvrir un résultat 3D", str(depart) if depart else "", FILTRE_FICHIERS)
        if chemin:
            self.ouvrir(Path(chemin))

    # --- fermeture -------------------------------------------------------------

    def fermer_onglet(self, index: int) -> None:
        """Croix d'un sous-onglet (U6 : fenêtre OpenGL libérée d'abord)."""
        onglet = self.onglets.widget(index)
        if onglet is None:
            return
        onglet.fermer()
        self.onglets.removeTab(index)
        onglet.deleteLater()
        self._actualiser()

    def fermer_tout(self) -> None:
        """Ferme tous les onglets (fin de SimulHub)."""
        while self.onglets.count():
            self.fermer_onglet(0)

    # --- divers ------------------------------------------------------------------

    def nombre(self) -> int:
        return self.onglets.count()

    def _actualiser(self) -> None:
        vide = self.onglets.count() == 0
        self.aucun_fichier.setVisible(vide)
        self.onglets.setVisible(not vide)
        self.nombre_change.emit(self.onglets.count())

    def _avertir(self, titre: str, message: str) -> None:
        QMessageBox.warning(self, titre, message)


# =============================================================================
# Lancement autonome
# =============================================================================

def principal(arguments: list[str]) -> int:
    """Ouvre la page seule, hors de SimulHub, sur les fichiers donnés."""
    application = QApplication.instance() or QApplication(sys.argv)
    try:
        from coeur.hub_reglages import lire_preferences
        chemin_ini = Path(__file__).resolve().parents[1] / "hub_config.ini"
        theme = lire_preferences(chemin_ini).get("theme")
    except Exception:  # noqa: BLE001 — un thème illisible ne bloque pas la vue
        theme = "systeme"
    hub_theme.appliquer(application, theme)
    page = PageVue3D()
    page.setWindowTitle("SimulHub — Vue 3D")
    page.resize(1360, 860)
    for argument in arguments:
        page.ouvrir(Path(argument))
    page.show()
    retour = application.exec()
    page.fermer_tout()
    return retour


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
