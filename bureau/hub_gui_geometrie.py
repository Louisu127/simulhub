# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_geometrie.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-19 : hexas par balayage depuis les faces choisies, GG16, lot M6a) ; 1.2 (2026-12-19 : maillage tétraédrique en tâche de fond et écriture du .inp, GG12–GG15, lot M3) ; 1.1 (2026-12-19 : sélections nommées et fichier modèle, GG8–GG11, lot M2) ; 1.0 (2026-12-19 : chantier mailleur, lot M1, GG1–GG7)
================================================================================

ROLE DU MODULE
--------------
Onglet de la page Modèle pour un fichier CAO (STEP, IGES, BREP) : la
géométrie est lue par Gmsh dans un processus séparé (mailleur/hub_lanceur),
en tâche de fond, puis affichée face par face (vue3d/hub_vue_geometrie). On
choisit des FACES CAO entières à la souris ou dans l'arbre, comme dans
PrePoMax. (1.1, lot M2) Les faces choisies deviennent des SÉLECTIONS
NOMMÉES, enregistrées dans le fichier modèle SimulHub (.shm,
mailleur/hub_fichier_modele). (1.2, lot M3) Section MAILLAGE : réglages,
« Mailler » en tâche de fond, qualité, maillage montré en fil de fer, et
« Écrire le .inp » (mailleur/hub_maillage_cao), que la conversion inp2rad
existante transforme en starter.

    +------------------------------------------------------------------+
    | [x] Arêtes   Recadrer   Vues   Capture PNG…                       |
    +-------------------+------------------------------+---------------+
    | Pièces            |                              | GÉOMÉTRIE     |
    |  [x] ■ Plaque  7  |        vue 3D                | FACES CHOISIES|
    |     Face 1 · plan |                              | SÉLECTIONS    |
    |  Sélections nommées                              |  NOMMÉES      |
    |     Encastrement 2|                              | [Enregistrer] |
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
GG3 Un seul fichier est écrit dans l'étude : le fichier modèle, sur
    « Enregistrer » seulement (MF1, MF2 de hub_fichier_modele ; fin de la
    lecture seule, contexte_projet.md v6.6). Le cache de lecture reste hors
    de l'étude (LM3). La capture PNG passe par hub_actions.ecrire_fichier_neuf,
    jamais par-dessus un fichier (GM2).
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
GG8 (1.1) FICHIER MODÈLE : `chemin_modele` est donné par la page (I25 de
    hub_core). S'il existe, il est lu à la première géométrie affichée ; sinon
    un modèle neuf attend le premier « Enregistrer ». Un fichier modèle
    illisible n'est JAMAIS remplacé : l'onglet le dit et refuse d'enregistrer.
GG9 (1.1) RECALAGE : après chaque lecture de la géométrie, les sélections
    sont recalées (MF7) ; faces renumérotées ou perdues sont dites dans la
    section SÉLECTIONS NOMMÉES et le modèle passe « modifié ».
GG10 (1.1) SÉLECTIONS : « Nommer le choix… » crée une sélection avec les
    faces choisies ; cliquer une sélection dans l'arbre choisit ses faces ;
    « Remplacer par le choix », « Renommer… », « Supprimer » agissent sur la
    sélection courante. Toute modification marque le modèle « modifié »
    (titre de l'onglet suivi de « * »).
GG11 (1.1) Fermer un onglet modifié demande Enregistrer / Ne pas
    enregistrer / Annuler (`peut_fermer`, appelé par la page, U25).
GG12 (1.2) RÉGLAGES DE MAILLAGE : lus dans le fichier modèle (clé
    « maillage »), sinon proposés d'après la taille de la pièce
    (ReglagesMaillage.par_defaut). Validés (MC1) avant de lancer ; un
    changement de réglage marque le modèle « modifié » (GG10).
GG13 (1.2) « Mailler » tourne dans un fil (TacheMaillage, ouvrier Gmsh en
    processus séparé) ; « Arrêter » l'interrompt ; l'interface ne se fige
    pas. Pendant ce temps, les réglages et « Mailler » sont grisés.
GG14 (1.2) Le maillage tient en mémoire seulement, jusqu'à « Écrire le
    .inp » : rien n'est écrit dans l'étude sans ce geste (MC6 : jamais
    par-dessus un .inp qui n'a pas été écrit par le mailleur). Un maillage
    fait avec d'autres réglages ou d'autres sélections que ceux affichés
    est dit « périmé » et ne s'écrit pas.
GG15 (1.2) Raffinement : « Raffiner la sélection… » pose une taille sur la
    sélection nommée courante (OG9 : posée aux sommets CAO de ses faces).
GG16 (1.3) HEXAS (façon PrePoMax 2.6, MC12) : « Hexas depuis les faces
    choisies » prend les faces choisies comme SOURCES (avec genre et repère,
    recalées comme les sélections, MF9) ; « Couches » = nombre de couches
    (0 : d'après la taille) ; « Tout en tétras » retire les sources. Les
    pièces dont aucune face n'est source restent en tétraèdres ; une pièce
    qui n'est pas un balayage de sa source aussi (avertissement de l'ouvrier).
    Les sources et les couches font partie des réglages (GG12, GG14).
================================================================================
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import QThread, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout, QHBoxLayout,
    QHeaderView, QInputDialog, QLabel, QMenu, QMessageBox, QPushButton, QScrollArea, QSpinBox,
    QSplitter, QStackedWidget, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from bureau.hub_gui_vue3d import VUES, ZoneRendu, zone_rendu_vtk
from coeur.hub_actions import ErreurAction, ecrire_fichier_neuf
from coeur.hub_core import ErreurSimulHub
from coeur.hub_langue import tr

__version__ = "1.3"

ROLE = Qt.UserRole
PIECE, FACE, BRANCHE_SELECTIONS, SELECTION = "piece", "face", "selections", "selection"


class TacheMaillage(QThread):
    """Maillage en fil séparé (GG13) : appelle hub_lanceur.mailler."""

    avancement = Signal(str)
    termine = Signal(object, str)          # maillage, message d'erreur ou ""

    def __init__(self, chemin: Path, reglages: dict, parent=None) -> None:
        super().__init__(parent)
        from coeur.hub_outils import Execution
        self.chemin, self.reglages = chemin, reglages
        self.execution = Execution()

    def run(self) -> None:  # noqa: D401 — nom imposé par Qt
        from mailleur import hub_lanceur
        try:
            maillage = hub_lanceur.mailler(self.chemin, self.reglages, sur_avancement=self.avancement.emit,
                                           execution=self.execution)
        except ErreurSimulHub as erreur:
            self.termine.emit(None, str(erreur))
            return
        except Exception as erreur:  # noqa: BLE001 — jamais d'exception perdue dans un fil
            self.termine.emit(None, f"{type(erreur).__name__} : {erreur}")
            return
        self.termine.emit(maillage, "")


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

    titre_change = Signal(str)             # GG10 : « * » quand le modèle est modifié

    def __init__(self, chemin: Path, fabrique_zone: Callable[[], ZoneRendu] = zone_rendu_vtk,
                 parent: QWidget | None = None, lancer: bool = True,
                 chemin_modele: Path | None = None, chemin_maillage: Path | None = None) -> None:
        super().__init__(parent)
        from vue3d import hub_vue_geometrie     # U2 : VTK seulement à l'ouverture
        self.chemin = Path(chemin)
        self.zone = fabrique_zone()
        self.vue = hub_vue_geometrie.VueGeometrie(fenetre=self.zone.fenetre, incrustations=True)
        self.geometrie = None
        self.faces_choisies: list[int] = []     # dans l'ordre des clics
        # GG8 : fichier modèle (à côté de la CAO si la page n'en donne pas).
        self.chemin_modele = Path(chemin_modele) if chemin_modele else self.chemin.with_suffix(".shm")
        self.modele = None                      # ModeleSimulHub, à la 1re géométrie
        self.modele_illisible = ""              # GG8 : motif, et enregistrement refusé
        self.modifie = False
        self.selection_courante = None          # SelectionNommee choisie dans l'arbre
        self._ligne_selections: QTreeWidgetItem | None = None
        self._recalage = None                   # GG9 : dernier recalage à montrer
        # GG12–GG14 : maillage
        self.chemin_maillage = Path(chemin_maillage) if chemin_maillage else self.chemin_modele.with_suffix(".inp")
        self.maillage = None                    # MaillageCAO en mémoire
        self._signature_maillage = None         # réglages + sélections du maillage en mémoire
        self.tache_maillage: TacheMaillage | None = None
        self._remplissage = False               # pendant qu'on pose les réglages lus
        self._raffinements: list[tuple[str, float]] = []
        self._hexas: list[dict] = []            # GG16 : faces sources {"face", "genre", "point"}
        self._signature_lancee: str | None = None
        self._message_ecriture = ""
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
        self.case_maillage = QCheckBox(tr("Maillage"))
        self.case_maillage.setChecked(True)
        self.case_maillage.setToolTip(tr("Dessiner le maillage en fil de fer, quand il existe."))
        self.case_maillage.toggled.connect(self._maillage_affiche)
        barre.addWidget(self.case_maillage)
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
        titre = QLabel(tr("SÉLECTIONS NOMMÉES"))
        titre.setProperty("role", "surtitre")
        disposition.addWidget(titre)
        grille = QGridLayout()
        self.bouton_nommer = QPushButton(tr("Nommer le choix…"))
        self.bouton_nommer.setToolTip(tr("Crée une sélection nommée avec les faces choisies."))
        self.bouton_nommer.clicked.connect(lambda: self.nommer_choix())
        self.bouton_remplacer = QPushButton(tr("Remplacer par le choix"))
        self.bouton_remplacer.setToolTip(tr("La sélection courante prend les faces choisies."))
        self.bouton_remplacer.clicked.connect(self.remplacer_par_choix)
        self.bouton_renommer = QPushButton(tr("Renommer…"))
        self.bouton_renommer.clicked.connect(lambda: self.renommer_selection())
        self.bouton_supprimer = QPushButton(tr("Supprimer"))
        self.bouton_supprimer.clicked.connect(self.supprimer_selection)
        for rang, bouton in enumerate((self.bouton_nommer, self.bouton_remplacer,
                                       self.bouton_renommer, self.bouton_supprimer)):
            grille.addWidget(bouton, rang // 2, rang % 2)
        disposition.addLayout(grille)
        self.etiquette_modele = QLabel()
        self.etiquette_modele.setWordWrap(True)
        self.etiquette_modele.setTextInteractionFlags(Qt.TextSelectableByMouse)
        disposition.addWidget(self.etiquette_modele)
        self.bouton_enregistrer = QPushButton(tr("Enregistrer le modèle"))
        self.bouton_enregistrer.setToolTip(tr("Écrit le fichier modèle SimulHub (Ctrl+S)."))
        self.bouton_enregistrer.clicked.connect(self.enregistrer)
        disposition.addWidget(self.bouton_enregistrer)
        QShortcut(QKeySequence.Save, self, activated=self.enregistrer,
                  context=Qt.WidgetWithChildrenShortcut)
        note = QLabel(tr("Une sélection retient des faces de la CAO : elle s'appliquera aux nœuds "
                         "quel que soit le maillage."))
        note.setWordWrap(True)
        note.setProperty("role", "note")
        disposition.addWidget(note)
        self._construire_maillage(disposition)
        disposition.addStretch(1)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setWidget(panneau)
        defilement.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        defilement.setMinimumWidth(panneau.sizeHint().width() + 20)   # jamais rogné à droite
        separateur.addWidget(defilement)
        separateur.setStretchFactor(1, 1)
        separateur.setSizes([240, 700, 320])
        self.pile.addWidget(separateur)
        colonne.addWidget(self.pile, 1)
        self._maj_faces()
        self._maj_modele()

    def _construire_maillage(self, disposition: QVBoxLayout) -> None:
        """Section MAILLAGE (GG12–GG15)."""
        titre = QLabel(tr("MAILLAGE"))
        titre.setProperty("role", "surtitre")
        disposition.addWidget(titre)
        formulaire = QFormLayout()
        self.champ_taille = QDoubleSpinBox()
        self.champ_taille_min = QDoubleSpinBox()
        for champ in (self.champ_taille, self.champ_taille_min):
            champ.setDecimals(4)
            champ.setRange(0.0001, 1e6)
            champ.valueChanged.connect(self._reglage_change)
        self.champ_taille.setToolTip(tr("Taille visée des éléments, dans l'unité de la CAO."))
        self.champ_taille_min.setToolTip(tr("Plus petite taille permise (petits détails, courbures)."))
        self.choix_ordre = QComboBox()
        self.choix_ordre.addItem(tr("Linéaire (C3D4)"), 1)
        self.choix_ordre.addItem(tr("Quadratique (C3D10)"), 2)
        self.choix_ordre.currentIndexChanged.connect(self._reglage_change)
        self.champ_finesse = QSpinBox()
        self.champ_finesse.setRange(4, 100)
        self.champ_finesse.setValue(12)
        self.champ_finesse.setToolTip(tr("Éléments par tour sur une surface courbe."))
        self.champ_finesse.valueChanged.connect(self._reglage_change)
        formulaire.addRow(tr("Taille"), self.champ_taille)
        formulaire.addRow(tr("Taille mini"), self.champ_taille_min)
        formulaire.addRow(tr("Ordre"), self.choix_ordre)
        formulaire.addRow(tr("Courbures"), self.champ_finesse)
        disposition.addLayout(formulaire)
        # GG16 : hexas par balayage.
        self.etiquette_hexas = QLabel()
        self.etiquette_hexas.setWordWrap(True)
        disposition.addWidget(self.etiquette_hexas)
        ligne = QHBoxLayout()
        self.bouton_hexas = QPushButton(tr("Hexas depuis les faces choisies"))
        self.bouton_hexas.setToolTip(tr(
            "Les pièces extrudées, de révolution ou balayées depuis ces faces sont maillées en couches "
            "d'hexaèdres (C3D8) ; les autres restent en tétraèdres. Une face par pièce : la face de départ "
            "du balayage (le profil)."))
        self.bouton_hexas.clicked.connect(self.hexas_depuis_choix)
        self.bouton_tetras = QPushButton(tr("Tout en tétras"))
        self.bouton_tetras.clicked.connect(self.retirer_hexas)
        ligne.addWidget(self.bouton_hexas)
        ligne.addWidget(self.bouton_tetras)
        disposition.addLayout(ligne)
        formulaire = QFormLayout()
        self.champ_couches = QSpinBox()
        self.champ_couches.setRange(0, 1000)
        self.champ_couches.setSpecialValueText(tr("auto (taille)"))
        self.champ_couches.setToolTip(tr("Nombre de couches d'hexaèdres le long du balayage ; "
                                         "« auto » : d'après la taille des éléments."))
        self.champ_couches.valueChanged.connect(self._reglage_change)
        formulaire.addRow(tr("Couches"), self.champ_couches)
        disposition.addLayout(formulaire)
        self.etiquette_raffinements = QLabel()
        self.etiquette_raffinements.setWordWrap(True)
        disposition.addWidget(self.etiquette_raffinements)
        ligne = QHBoxLayout()
        self.bouton_raffiner = QPushButton(tr("Raffiner la sélection…"))
        self.bouton_raffiner.setToolTip(tr("Taille plus fine sur les faces de la sélection nommée courante."))
        self.bouton_raffiner.clicked.connect(lambda: self.raffiner_selection())
        self.bouton_sans_raffinement = QPushButton(tr("Aucun raffinement"))
        self.bouton_sans_raffinement.clicked.connect(self.retirer_raffinements)
        ligne.addWidget(self.bouton_raffiner)
        ligne.addWidget(self.bouton_sans_raffinement)
        disposition.addLayout(ligne)
        ligne = QHBoxLayout()
        self.bouton_mailler = QPushButton(tr("Mailler"))
        self.bouton_mailler.clicked.connect(self.lancer_maillage)
        self.bouton_arreter_maillage = QPushButton(tr("Arrêter"))
        self.bouton_arreter_maillage.clicked.connect(self.arreter_maillage)
        self.bouton_arreter_maillage.setVisible(False)
        ligne.addWidget(self.bouton_mailler)
        ligne.addWidget(self.bouton_arreter_maillage)
        disposition.addLayout(ligne)
        self.etiquette_maillage = QLabel()
        self.etiquette_maillage.setWordWrap(True)
        self.etiquette_maillage.setTextInteractionFlags(Qt.TextSelectableByMouse)
        disposition.addWidget(self.etiquette_maillage)
        self.bouton_inp = QPushButton(tr("Écrire le maillage (.inp)"))
        self.bouton_inp.setToolTip(tr("Écrit le .inp à côté du fichier modèle ; la conversion inp2rad de "
                                      "l'étude en fait ensuite le starter, comme avec PrePoMax."))
        self.bouton_inp.clicked.connect(self.ecrire_inp)
        disposition.addWidget(self.bouton_inp)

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
        self._charger_modele()                                        # GG8, GG9
        self._poser_reglages()                                        # GG12
        self._remplir_arbre()
        self._maj_geometrie()
        self._maj_modele()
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
        self._ligne_selections = QTreeWidgetItem([tr("Sélections nommées"), ""])
        self._ligne_selections.setData(0, ROLE, (BRANCHE_SELECTIONS, None))
        self.arbre.addTopLevelItem(self._ligne_selections)
        self.arbre.blockSignals(False)
        self._remplir_selections()

    def _remplir_selections(self) -> None:
        """Branche « Sélections nommées » de l'arbre (GG10)."""
        if self._ligne_selections is None:
            return
        self.arbre.blockSignals(True)
        self._ligne_selections.takeChildren()
        for selection in (self.modele.selections if self.modele else []):
            enfant = QTreeWidgetItem([selection.nom, str(len(selection.faces))])
            enfant.setData(0, ROLE, (SELECTION, selection.nom))
            self._ligne_selections.addChild(enfant)
            if selection is self.selection_courante:
                enfant.setSelected(True)
        self._ligne_selections.setText(1, str(self._ligne_selections.childCount()))
        self._ligne_selections.setExpanded(True)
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
        noms = [l.data(0, ROLE)[1] for l in self.arbre.selectedItems()
                if l.data(0, ROLE) and l.data(0, ROLE)[0] == SELECTION]
        selections = [self.modele.selection(n) for n in noms] if self.modele else []
        self.selection_courante = selections[0] if len(selections) == 1 else None
        for selection in selections:                            # GG10 : ses faces
            faces += [f for f in selection.numeros() if f not in faces]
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
        self._maj_modele()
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

    # --- fichier modèle et sélections nommées (GG8–GG11) -----------------------------

    def _charger_modele(self) -> None:
        """Lit le fichier modèle à la 1re géométrie, puis recale (GG8, GG9)."""
        from mailleur import hub_fichier_modele as fm
        if self.modele is None and not self.modele_illisible:
            try:
                self.modele = (fm.lire(self.chemin_modele) if self.chemin_modele.exists()
                               else fm.nouveau(self.chemin_modele, self.chemin))
            except fm.ErreurModele as erreur:
                self.modele_illisible = str(erreur)
                return
        if self.modele is None:
            return
        self._recalage = fm.recaler(self.modele, self.geometrie)
        if not self._recalage.vide():
            self._marquer_modifie()
        if self.selection_courante is not None and self.selection_courante not in self.modele.selections:
            self.selection_courante = None

    def _faces_retenues(self) -> list:
        from mailleur import hub_fichier_modele as fm
        return [fm.face_retenue(self.geometrie, f) for f in self.faces_choisies]

    def _demander_nom(self, titre: str, defaut: str) -> str | None:
        """Boîte de saisie du nom (remplacée dans les tests)."""
        nom, ok = QInputDialog.getText(self, titre, tr("Nom de la sélection :"), text=defaut)
        return nom if ok else None

    def _avertir(self, message: str) -> None:
        QMessageBox.warning(self, tr("Sélections nommées"), message)

    def nommer_choix(self, nom: str | None = None):
        """Crée une sélection nommée avec les faces choisies (GG10).
        Rend la sélection créée, ou None (annulé, nom refusé, rien de choisi)."""
        from mailleur.hub_fichier_modele import ErreurModele
        if self.modele is None or not self.faces_choisies:
            return None
        if nom is None:
            nom = self._demander_nom(tr("Nommer le choix"), self.modele.nom_libre(tr("Sélection")))
            if nom is None:
                return None
        try:
            selection = self.modele.ajouter_selection(nom, self._faces_retenues())
        except ErreurModele as erreur:
            self._avertir(str(erreur))
            return None
        self.selection_courante = selection
        self._apres_changement()
        return selection

    def remplacer_par_choix(self) -> None:
        """La sélection courante prend les faces choisies (GG10)."""
        if self.modele is None or self.selection_courante is None or not self.faces_choisies:
            return
        self.modele.remplacer_faces(self.selection_courante, self._faces_retenues())
        self._apres_changement()

    def renommer_selection(self, nom: str | None = None) -> bool:
        """Renomme la sélection courante (GG10). Rend True si c'est fait."""
        from mailleur.hub_fichier_modele import ErreurModele
        selection = self.selection_courante
        if self.modele is None or selection is None:
            return False
        if nom is None:
            nom = self._demander_nom(tr("Renommer la sélection"), selection.nom)
            if nom is None:
                return False
        ancien = selection.nom
        try:
            self.modele.renommer(selection, nom)
        except ErreurModele as erreur:
            self._avertir(str(erreur))
            return False
        # GG15 : le raffinement suit la sélection renommée.
        self._raffinements = [(selection.nom if n.lower() == ancien.lower() else n, t)
                              for n, t in self._raffinements]
        if self.modele.maillage:
            self.modele.maillage = self.reglages().en_dict()
        self._apres_changement()
        return True

    def supprimer_selection(self) -> None:
        """Retire la sélection courante (GG10)."""
        if self.modele is None or self.selection_courante is None:
            return
        nom = self.selection_courante.nom.lower()
        self.modele.supprimer(self.selection_courante)
        self.selection_courante = None
        if any(n.lower() == nom for n, _t in self._raffinements):          # GG15
            self._raffinements = [(n, t) for n, t in self._raffinements if n.lower() != nom]
            self.modele.maillage = self.reglages().en_dict()
        self._apres_changement()

    def _apres_changement(self) -> None:
        self._recalage = None
        self._marquer_modifie()
        self._remplir_selections()
        self._maj_modele()

    def _marquer_modifie(self) -> None:
        if not self.modifie:
            self.modifie = True
            self.titre_change.emit(self.titre_court())

    def enregistrer(self) -> Path | None:
        """Écrit le fichier modèle (GG3, MF1, MF2). Rend son chemin, ou None."""
        from mailleur import hub_fichier_modele as fm
        if self.modele is None:
            return None
        try:
            self.modele.noter_cao()
            chemin = fm.ecrire(self.modele)
        except (fm.ErreurModele, OSError) as erreur:
            self._avertir(str(erreur))
            return None
        self.modifie = False
        self._recalage = None
        self.titre_change.emit(self.titre_court())
        self._maj_modele()
        return chemin

    def _maj_modele(self) -> None:
        """Section SÉLECTIONS NOMMÉES : état du fichier et des boutons."""
        pret = self.modele is not None
        courante = self.selection_courante is not None
        self.bouton_nommer.setEnabled(pret and bool(self.faces_choisies))
        self.bouton_remplacer.setEnabled(pret and courante and bool(self.faces_choisies))
        self.bouton_renommer.setEnabled(pret and courante)
        self.bouton_supprimer.setEnabled(pret and courante)
        self.bouton_enregistrer.setEnabled(pret and (self.modifie or not self.chemin_modele.exists()))
        self.etiquette_modele.setText(texte_modele(self))
        self._maj_maillage()

    # --- maillage (GG12–GG15) -----------------------------------------------------------

    def _poser_reglages(self) -> None:
        """Réglages lus dans le fichier modèle, sinon proposés (GG12)."""
        from mailleur.hub_maillage_cao import ErreurMaillageCAO, ReglagesMaillage
        reglages = None
        if self.modele is not None:
            try:
                reglages = ReglagesMaillage.de_dict(self.modele.maillage)
            except ErreurMaillageCAO:
                reglages = None
        if reglages is None:
            mini, maxi = self.geometrie.boite()
            reglages = ReglagesMaillage.par_defaut(float(((maxi - mini) ** 2).sum() ** 0.5))
        self._remplissage = True
        self.champ_taille.setValue(reglages.taille)
        self.champ_taille_min.setValue(reglages.taille_min)
        self.choix_ordre.setCurrentIndex(0 if reglages.ordre == 1 else 1)
        self.champ_finesse.setValue(reglages.finesse)
        self._raffinements = list(reglages.raffinements)
        self._hexas = [dict(h) for h in reglages.hexas]                      # GG16
        self.champ_couches.setValue(reglages.couches)
        self._remplissage = False

    def reglages(self):
        """Réglages affichés (ReglagesMaillage)."""
        from mailleur.hub_maillage_cao import ReglagesMaillage
        return ReglagesMaillage(taille=self.champ_taille.value(), taille_min=self.champ_taille_min.value(),
                                ordre=int(self.choix_ordre.currentData()), finesse=self.champ_finesse.value(),
                                raffinements=list(getattr(self, "_raffinements", [])),
                                hexas=[dict(h) for h in getattr(self, "_hexas", [])],
                                couches=self.champ_couches.value() if hasattr(self, "champ_couches") else 0)

    def _reglage_change(self, *_args) -> None:
        if self._remplissage or self.modele is None:
            return
        self.modele.maillage = self.reglages().en_dict()
        self._marquer_modifie()
        self._maj_modele()

    def raffiner_selection(self, taille: float | None = None) -> bool:
        """Raffinement sur la sélection nommée courante (GG15)."""
        selection = self.selection_courante
        if selection is None:
            return False
        if taille is None:
            taille, ok = QInputDialog.getDouble(
                self, tr("Raffiner la sélection"), tr("Taille sur « {nom} » :").format(nom=selection.nom),
                self.champ_taille.value() / 4, 0.0001, 1e6, 4)
            if not ok:
                return False
        self._raffinements = [(n, t) for n, t in self._raffinements if n.lower() != selection.nom.lower()]
        self._raffinements.append((selection.nom, float(taille)))
        self._reglage_change()
        return True

    def hexas_depuis_choix(self) -> bool:
        """Les faces choisies deviennent les sources des hexas (GG16)."""
        if self.geometrie is None or not self.faces_choisies:
            return False
        self._hexas = [{"face": f.face, "genre": f.genre, "point": None if f.point is None else list(f.point)}
                       for f in self._faces_retenues()]
        if self.choix_ordre.currentData() != 1:                 # MC12 : linéaire seulement
            self.choix_ordre.setCurrentIndex(0)
        self._reglage_change()
        return True

    def retirer_hexas(self) -> None:
        """Plus de sources : tout en tétraèdres (GG16)."""
        self._hexas = []
        self._reglage_change()

    def retirer_raffinements(self) -> None:
        """Plus aucun raffinement."""
        self._raffinements = []
        self._reglage_change()

    def _signature(self) -> str:
        """Réglages et faces des sélections : ce dont dépend le maillage (GG14)."""
        import json
        selections = [(s.nom, s.numeros()) for s in (self.modele.selections if self.modele else [])]
        return json.dumps([self.reglages().en_dict(), selections])

    def lancer_maillage(self) -> bool:
        """« Mailler » (GG13) : rend False si les réglages sont refusés."""
        from mailleur.hub_maillage_cao import ErreurMaillageCAO
        if self.geometrie is None or (self.tache_maillage is not None and self.tache_maillage.isRunning()):
            return False
        reglages = self.reglages()
        noms = [s.nom for s in self.modele.selections] if self.modele else []
        try:
            reglages.valider(noms)
        except ErreurMaillageCAO as erreur:
            self.etiquette_maillage.setText("⚠ " + str(erreur))
            return False
        donnees = reglages.en_dict()
        donnees["raffinements"] = [{"faces": self.modele.selection(n).numeros(), "taille": t}
                                   for n, t in reglages.raffinements]
        donnees["hexas"] = [int(h["face"]) for h in reglages.hexas]          # OG11 : numéros seuls
        self._signature_lancee = self._signature()
        self.tache_maillage = TacheMaillage(self.chemin, donnees, self)
        self.tache_maillage.avancement.connect(self.etiquette_maillage.setText)
        self.tache_maillage.termine.connect(self._maillage_fini)
        self.etiquette_maillage.setText(tr("Maillage en cours…"))
        self.tache_maillage.start()
        self._maj_maillage()
        return True

    def arreter_maillage(self) -> None:
        """« Arrêter » (GG13)."""
        if self.tache_maillage is not None:
            self.tache_maillage.execution.arreter()

    def _maillage_fini(self, maillage, message: str) -> None:
        if maillage is None:
            self._maj_maillage()
            self.etiquette_maillage.setText("⚠ " + message)
            return
        self.recevoir_maillage(maillage, self._signature_lancee)

    def recevoir_maillage(self, maillage, signature: str | None = None) -> None:
        """Garde et montre un maillage (aussi appelé directement par les tests)."""
        self.maillage = maillage
        self._signature_maillage = signature or self._signature()
        self._message_ecriture = ""
        self.vue.montrer_maillage(maillage if self.case_maillage.isChecked() else None)
        self.zone.rendre()
        self._maj_maillage()

    def _maillage_affiche(self, coche: bool) -> None:
        self.vue.montrer_maillage(self.maillage if coche else None)
        self.zone.rendre()

    def maillage_perime(self) -> bool:
        """Vrai si le maillage en mémoire ne correspond plus à l'affichage (GG14)."""
        return self.maillage is not None and self._signature_maillage != self._signature()

    def ecrire_inp(self) -> Path | None:
        """« Écrire le maillage (.inp) » (GG14, MC6). Rend le chemin, ou None."""
        from mailleur import hub_maillage_cao as mc
        if self.maillage is None or self.maillage_perime():
            return None
        noms = {t: p.nom for t, p in self.geometrie.pieces.items()}
        selections = [(s.nom, s.numeros()) for s in (self.modele.selections if self.modele else [])]
        texte, remarques = mc.texte_inp(self.maillage, noms, selections, self.chemin.name)
        try:
            chemin = mc.ecrire_inp(self.chemin_maillage, texte)
        except (mc.ErreurMaillageCAO, OSError) as erreur:
            self._avertir(str(erreur))
            return None
        lignes = [tr("Maillage écrit : {fichier}").format(fichier=chemin.name)] + ["⚠ " + r for r in remarques]
        self._message_ecriture = "\n".join(lignes)
        self._maj_maillage()
        return chemin

    def _maj_maillage(self) -> None:
        """Section MAILLAGE : boutons et texte (GG13, GG14)."""
        if not hasattr(self, "bouton_mailler"):
            return
        en_cours = self.tache_maillage is not None and self.tache_maillage.isRunning()
        pret = self.geometrie is not None and not en_cours
        for champ in (self.champ_taille, self.champ_taille_min, self.choix_ordre, self.champ_finesse,
                      self.bouton_sans_raffinement, self.champ_couches):
            champ.setEnabled(pret)
        self.bouton_hexas.setEnabled(pret and bool(self.faces_choisies))
        hexas = getattr(self, "_hexas", [])
        self.bouton_tetras.setEnabled(pret and bool(hexas))
        self.etiquette_hexas.setText(
            tr("Hexas depuis les faces : {liste}").format(liste=", ".join(str(h["face"]) for h in hexas))
            if hexas else tr("Tout en tétraèdres."))
        self.bouton_raffiner.setEnabled(pret and self.selection_courante is not None)
        self.bouton_mailler.setEnabled(pret)
        self.bouton_mailler.setVisible(not en_cours)
        self.bouton_arreter_maillage.setVisible(en_cours)
        self.bouton_inp.setEnabled(pret and self.maillage is not None and not self.maillage_perime())
        raffinements = getattr(self, "_raffinements", [])
        self.etiquette_raffinements.setText(
            tr("Raffinements : {liste}").format(liste=", ".join(f"{n} ({t:g})" for n, t in raffinements))
            if raffinements else tr("Pas de raffinement local."))
        if not en_cours and self.maillage is not None:
            texte = texte_maillage(self.maillage.resume())
            if self.maillage_perime():
                texte += "\n" + tr("⚠ Réglages ou sélections changés depuis : maillage périmé, remaillez.")
            message = getattr(self, "_message_ecriture", "")
            self.etiquette_maillage.setText(texte + ("\n" + message if message else ""))

    def peut_fermer(self) -> bool:
        """GG11 : vrai si l'onglet peut se fermer (enregistré, ou choix de l'utilisateur)."""
        if not self.modifie:
            return True
        reponse = self._demander_fermeture()
        if reponse == QMessageBox.Save:
            return self.enregistrer() is not None
        return reponse == QMessageBox.Discard

    def _demander_fermeture(self):
        """Boîte Enregistrer / Ne pas enregistrer / Annuler (remplacée dans les tests)."""
        return QMessageBox.question(
            self, tr("Modèle modifié"),
            tr("Les sélections de {fichier} ont changé. Enregistrer le fichier modèle ?").format(
                fichier=self.chemin.name),
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Save)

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
        return self.chemin.name + (" *" if self.modifie else "")

    def arreter_animation(self) -> None:
        """Rien à animer."""

    def fermer(self) -> None:
        """Arrête la lecture ou le maillage en cours, puis libère la fenêtre OpenGL (U6)."""
        self._minuterie_survol.stop()
        for tache in (self.tache, self.tache_maillage):
            if tache is not None and tache.isRunning():
                tache.execution.arreter()
                tache.wait(5000)
        self.zone.fermer()


def texte_modele(onglet: OngletGeometrie) -> str:
    """Texte de la section SÉLECTIONS NOMMÉES (GG8, GG9)."""
    if onglet.modele_illisible:
        return tr("⚠ Fichier modèle illisible, il ne sera pas remplacé :\n{motif}").format(
            motif=onglet.modele_illisible)
    if onglet.modele is None:
        return ""
    lignes = []
    nom = onglet.chemin_modele.name
    if not onglet.chemin_modele.exists():
        lignes.append(tr("Fichier modèle {fichier} : pas encore enregistré.").format(fichier=nom))
    elif onglet.modifie:
        lignes.append(tr("Fichier modèle {fichier} : modifié, pas encore enregistré.").format(fichier=nom))
    else:
        lignes.append(tr("Fichier modèle {fichier} : enregistré.").format(fichier=nom))
    recalage = getattr(onglet, "_recalage", None)
    if recalage is not None and not recalage.vide():
        lignes.append(tr("⚠ La CAO a changé depuis l'enregistrement."))
        for selection, avant, apres in recalage.renumerotees:
            lignes.append(tr("{selection} : face {avant} devenue face {apres}").format(
                selection=selection, avant=avant, apres=apres))
        for selection, face in recalage.perdues:
            lignes.append(tr("⚠ {selection} : face {face} introuvable, retirée").format(
                selection=selection, face=face))
    return "\n".join(lignes)


def texte_maillage(resume: dict) -> str:
    """Résumé d'un maillage pour la section MAILLAGE (MC5)."""
    lignes = [tr("{noeuds} nœuds, {elements} éléments {type}").format(**resume),
              tr("Qualité (minSICN) : mini {mini:.2f}, moyenne {moyenne:.2f}").format(
                  mini=resume["qualite_min"], moyenne=resume["qualite_moyenne"])]
    if resume["mauvais"]:
        lignes.append(tr("⚠ {nombre} élément(s) de mauvaise qualité (< 0,1)").format(nombre=resume["mauvais"]))
    for remarque in resume["avertissements"][:3]:
        lignes.append("⚠ " + remarque)
    return "\n".join(lignes)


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
