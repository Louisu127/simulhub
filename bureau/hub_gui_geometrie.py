# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_geometrie.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.21 (2026-12-24, demande de Louis : repères locaux dans l'arbre et dans la vue, GG29) ; 1.20 (2026-12-22, demande de Louis : un clic dans le vide vide la sélection, GG4) ; 1.19 (2026-12-22, M9 : ergonomie, GG23–GG28) ; 1.18 (M8, pyramides natives) ; 1.17 (2026-12-22, M6 : contact suivi quand sa paire de faces change) ; 1.16 (2026-12-22, M6 : type de contact demandé avant de nommer les faces) ; 1.15 (2026-12-22, M6 : contact du Starter depuis une paire de faces) ; 1.14 (autonomie des fiches de maillage) ; 1.13 (maillage par pièce) ; 1.11 (2026-12-21 : libération du trièdre) ; 1.10 (sélection volumique et commandes 3D) ; 1.9 (onglet Calcul) ; 1.8 (identités CAO et contrôle avant export) ; 1.7 (2026-12-20 : choix de points CAO et de pièces entières, GG22) ; 1.6 (2026-12-19 : onglet Modèle, matériaux et conditions posés sur la CAO, « Générer les deux .rad », GG21) ; 1.5 (2026-12-19 : arbre de construction façon PrePoMax, onglets Géométrie / Maillage / Modèle, fiche de la ligne choisie, GG19–GG20) ; 1.4 (2026-12-19 : révolution complète et assemblages, GG17–GG18, lots M6b et M5) ; 1.3 (2026-12-19 : hexas par balayage depuis les faces choisies, GG16, lot M6a) ; 1.2 (2026-12-19 : maillage tétraédrique en tâche de fond et écriture du .inp, GG12–GG15, lot M3) ; 1.1 (2026-12-19 : sélections nommées et fichier modèle, GG8–GG11, lot M2) ; 1.0 (2026-12-19 : chantier mailleur, lot M1, GG1–GG7)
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

(1.5, demande de Louis) ARBRE DE CONSTRUCTION façon PrePoMax : quatre onglets
d'arbre à gauche (Géométrie, Maillage, Modèle, Calcul), la FICHE de la ligne choisie
à droite. Chaque réglage de maillage est une ligne qu'on modifie, désactive,
duplique ou supprime (clic droit).

    +--------------------------------------------------------------------+
    | [Mailler] [Écrire le .inp] [Enregistrer] [+ Ajouter]   Arêtes Vues |
    +---------------------+-------------------------------+--------------+
    | Géométrie|Maillage|Modèle                           | fiche de la  |
    | Pièces              |                               | ligne choisie|
    |  Pièce 1 · lin.     |          vue 3D               | (réglages    |
    | Réglages de maillage|                               |  par pièce,  |
    |  Raffinement 1      |                               |  extrusion,  |
    |  Extrusion 1        |                               |  révolution, |
    | Assemblage          |                               |  liaison…)   |
    | Résultat            |                               |              |
    +---------------------+-------------------------------+--------------+
    | Maillage à jour : 41 230 nœuds…            (ligne d'état)          |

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
    l'ajouter ou la retirer ; clic dans le vide = vider la sélection (1.20,
    demande de Louis), sauf avec Ctrl ou pendant le choix d'un axe ; glisser =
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
    fait avec d'autres réglages que ceux affichés, ou avant qu'une sélection
    citée par un raffinement change, est dit « périmé » et ne s'écrit pas
    (révisé 1.7 : les autres sélections ne comptent pas, leurs nœuds sont
    pris à l'écriture du .inp).
GG15 (1.2, révisé 1.5) Raffinement : une ligne « Raffinement » pose une
    taille sur une sélection nommée (choisie dans sa fiche), et suit son
    renommage ; `raffiner_selection` remplace celui de la sélection courante (OG9 : posée aux sommets CAO de ses faces).
GG16 (1.3, révisé 1.5) HEXAS (façon PrePoMax 2.6, MC12) : une ligne
    « Extrusion » ou « Révolution » prend les faces choisies comme faces de
    DÉPART (avec genre et repère, recalées comme les sélections, MF11), en
    linéaire (C3D8) ou quadratique (C3D20) selon « Ordre » ; « Couches » =
    nombre de couches (0 : d'après « Taille maxi » le long du balayage,
    taille maxi des secteurs d'une révolution, 0 = la taille de la pièce),
    PAR LIGNE (MC18). Les pièces sans ligne active restent en tétraèdres ;
    une pièce qui n'est pas un balayage de sa face aussi (dit dans l'ÉTAT
    de la ligne).
GG17 (1.4, révisé 1.5) RÉVOLUTION (lot M6b, MC15), dans la fiche d'une
    ligne « Révolution » seulement : « Faire le tour complet (360°) »
    complète les pièces de cette ligne ; l'axe (de la ligne) est
    automatique (plans de coupe) ou donné par une ARÊTE DROITE : « Choisir
    l'axe… » arme le prochain clic, qui prend l'arête de la face cliquée la
    plus proche du point cliqué (VG9). Une arête courbe est refusée en clair.
GG18 (1.4) ASSEMBLAGE (lot M5, MC16) : la liste montre les paires de faces
    en vis-à-vis de la géométrie (GT9) dont le jeu est au plus « Jeu maxi »,
    plus les liaisons déjà posées ; cliquer une paire choisit ses deux
    faces ; « Coller », « Contact », « Aucune » posent la liaison des
    paires sélectionnées. Les liaisons font partie des réglages (repérées
    comme les sélections, MF10).
GG19 (1.5) ARBRE DE CONSTRUCTION (demande de Louis, maquette v2
    mailleur/maquettes_arbre/) : onglet Géométrie = pièces, faces,
    sélections nommées (fiche : résumé, faces choisies, sélections) ;
    onglet Maillage = Pièces (hexas / tétras d'après le dernier maillage),
    Réglages de maillage (raffinements, balayages ; « périmé » ou
    « à jour »), Assemblage (liaisons, paires non liées), Résultat ;
    onglet Modèle = grisé, prochain lot (matériaux et conditions posés sur
    la CAO, rangés dans le .shm : choix de Louis). Choisir une ligne montre
    sa fiche à droite et ses faces dans la vue. Mailler, Écrire le .inp,
    Enregistrer et « + Ajouter » sont dans la barre du haut, toujours
    visibles ; la ligne d'état sous la vue dit si le maillage est à jour,
    périmé ou en cours, et les chevauchements.
GG20 (1.5) LIGNES : une fiche s'applique tout de suite (pas de bouton
    OK). Clic droit : Désactiver / Activer (ligne grisée et barrée, pas
    envoyée à Gmsh), Dupliquer (la copie est DÉSACTIVÉE : une face ne peut
    partir que d'une ligne active, MC18), Supprimer ; sur une branche :
    Nouveau raffinement / extrusion / révolution. L'ÉTAT d'une ligne de
    balayage vient du rapport du dernier maillage (MaillageCAO.rapport).
GG21 (1.6) ONGLET MODÈLE (choix de Louis : définitions sur la CAO, dans
    le .shm) : arbre et fiches dans bureau/hub_gui_definitions
    (BrancheModele, GD1–GD8). L'onglet lui transmet : chargement du .shm
    après chaque lecture de la géométrie, renommage et suppression des
    sélections (DC9), et l'écriture du .inp avec ses noms (MC19).
    « Générer les deux .rad » écrit le Starter et l’Engine sans intermédiaire INP.
GG22 (1.7, demande de Louis) MODE DE CHOIX « Faces / Points / Pièces »
    (barre du haut) : le clic choisit une face, un sommet CAO (VG10 : tous
    les sommets sont montrés en petits points dans ce mode) ou la pièce
    touchée ; Ctrl ajoute ou retire dans tous les modes. Le choix mêle les
    trois ; « Nommer le choix » et « Remplacer par le choix » les gardent
    tous (MF13). `choisir_faces` remplace TOUT le choix par ces faces.
    (1.19) Nœuds et Éléments sont grisés sans maillage à jour. En mode Pièces,
    une pièce prise dans l'arbre est une pièce entière, comme dans la vue.
GG23 (1.19, M9) UN GESTE = UN RENDU ET UN BILAN : les gestes passent par
    `regroupement` (hub_gui_regroupement). `zone.rendre` y est branché.
GG24 (1.19) CIBLE D'UNE NOUVELLE LIGNE : celle du choix affiché, jamais une
    ancienne sélection restée courante (EditionCAO.cible). La sélection
    courante ne sert plus qu'à « Remplacer », « Renommer » et « Supprimer ».
GG25 (1.19) MASQUER une pièce, par la case, le bouton ou un menu, retire ses
    entités du choix et redessine les symboles des pièces montrées. La
    caméra ne bouge pas.
GG26 (1.19) SUPPRIMER par un menu ou Suppr demande confirmation et dit ce qui
    utilise la ligne ; les méthodes `supprimer…` agissent sans question.
GG27 (1.19) FICHE JAMAIS ROGNÉE : la largeur du panneau suit la fiche
    (PanneauFiche) ; ses listes déroulantes ne l'élargissent pas.
GG28 (1.19) BILAN : `aller(clé)` ouvre la fiche d'un objet, quel que soit son
    arbre ; le bandeau au-dessus de la fiche dit ce qui manque à cet objet.
GG29 (1.21) REPÈRES LOCAUX : la branche de l'arbre et les trièdres de la vue se
    déduisent du modèle (BrancheReperes) à chaque `_maj_modele`. Ils restent
    affichés quel que soit l'arbre devant ; choisir un repère ne choisit
    aucune entité.
================================================================================
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import QEvent, QSize, QThread, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout, QHBoxLayout,
    QHeaderView, QInputDialog, QLabel, QLineEdit, QMenu, QMessageBox, QPushButton, QScrollArea, QSpinBox,
    QSplitter, QStackedWidget, QTabWidget, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from bureau import hub_theme
from bureau.hub_gui_arbres import couleur_etat, etat_arbre, restaurer_arbre, touches_arbre
from bureau.hub_gui_reperes import BRANCHE_REPERES, REPERE, BrancheReperes
from bureau.hub_gui_regroupement import RENDU, Regroupement, groupe
from bureau.hub_gui_vue3d import VUES, ZoneRendu, zone_rendu_vtk
from coeur.hub_actions import ErreurAction, ecrire_fichier_neuf
from coeur.hub_core import ErreurSimulHub
from coeur.hub_langue import marquer, tr

__version__ = "1.21"

ROLE = Qt.UserRole
PIECE, FACE, BRANCHE_SELECTIONS, SELECTION = "piece", "face", "selections", "selection"
# GG19 : lignes de l'arbre Maillage (genre, rang).
BRANCHE, RAFFINEMENT, BALAYAGE, LIAISON, PAIRES, RESULTAT = (
    "branche", "raffinement", "balayage", "liaison", "paires", "resultat")
# GG19 : rangs des fiches dans la pile de droite.
(FICHE_GEOMETRIE, FICHE_PIECE, FICHE_RAFFINEMENT, FICHE_BALAYAGE, FICHE_LIAISON, FICHE_PAIRES,
 FICHE_RESULTAT) = range(7)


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


class ChoixMode(QWidget):
    """Mode de choix en boutons côte à côte : le mode actif se voit sans ouvrir
    de liste (GG22). Mêmes méthodes qu'une QComboBox pour les appelants."""

    currentIndexChanged = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._rangee = QHBoxLayout(self)
        self._rangee.setContentsMargins(0, 0, 0, 0)
        self._rangee.setSpacing(0)
        self._groupe = QButtonGroup(self)
        self._donnees: list = []
        self._rang = 0

    def addItem(self, libelle: str, donnee) -> None:  # noqa: N802
        bouton = QToolButton()
        bouton.setText(libelle)
        bouton.setCheckable(True)
        bouton.setProperty("role", "segment")
        rang = len(self._donnees)
        bouton.setChecked(rang == 0)
        self._donnees.append(donnee)
        self._groupe.addButton(bouton, rang)
        self._rangee.addWidget(bouton)
        bouton.clicked.connect(lambda _=False: self.setCurrentIndex(rang))

    def findData(self, donnee) -> int:  # noqa: N802
        return self._donnees.index(donnee) if donnee in self._donnees else -1

    def currentIndex(self) -> int:  # noqa: N802
        return self._rang

    def currentData(self):  # noqa: N802
        return self._donnees[self._rang]

    def currentText(self) -> str:  # noqa: N802
        return self._groupe.button(self._rang).text()

    def setCurrentIndex(self, rang: int) -> None:  # noqa: N802
        if not 0 <= rang < len(self._donnees) or rang == self._rang:
            return
        self._rang = rang
        self._groupe.button(rang).setChecked(True)
        self.currentIndexChanged.emit(rang)

    def activer(self, donnee, actif: bool, motif: str = "") -> None:
        """Grise un mode, avec la raison en infobulle."""
        bouton = self._groupe.button(self.findData(donnee))
        bouton.setEnabled(actif)
        bouton.setToolTip("" if actif else motif)


class PanneauFiche(QScrollArea):
    """Panneau de droite, aussi large que la fiche l'exige (GG27)."""

    LARGEUR_MAXI = 460                     # au-delà, un ascenseur horizontal

    def __init__(self, fiches: QStackedWidget) -> None:
        super().__init__()
        self.setWidgetResizable(True)
        self.setWidget(fiches)
        fiches.installEventFilter(self)
        fiches.currentChanged.connect(lambda _rang: self.verticalScrollBar().setValue(0))
        self.ajuster()

    def ajuster(self) -> None:
        for combo in self.widget().findChildren(QComboBox):
            combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(min(combo.minimumContentsLength() or 12, 16))
        largeur = self.widget().minimumSizeHint().width() + self.verticalScrollBar().sizeHint().width() + 4
        self.setMinimumWidth(min(largeur, self.LARGEUR_MAXI))

    def eventFilter(self, objet, evenement) -> bool:  # noqa: N802
        if objet is self.widget() and evenement.type() == QEvent.LayoutRequest:
            self.ajuster()
        return super().eventFilter(objet, evenement)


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
                 chemin_modele: Path | None = None, chemin_maillage: Path | None = None,
                 ressources_modele=None) -> None:
        super().__init__(parent)
        self._ressources_modele = ressources_modele     # GG21 : tests ; None = lues au besoin
        from vue3d import hub_vue_geometrie     # U2 : VTK seulement à l'ouverture
        self.chemin = Path(chemin)
        self.zone = fabrique_zone()
        self.regroupement = Regroupement()                # GG23
        rendu = self.zone.rendre
        self.zone.rendre = lambda: self.regroupement.demander(RENDU, rendu)
        self.vue = hub_vue_geometrie.VueGeometrie(fenetre=self.zone.fenetre, incrustations=True)
        self.geometrie = None
        self.faces_choisies: list[int] = []     # dans l'ordre des clics
        self.points_choisis: list[int] = []     # GG22 : sommets CAO
        self.pieces_choisies: list[int] = []    # GG22 : volumes
        self.noeuds_choisis, self.elements_choisis = [], []
        self.empreinte_maillage = ""
        self.mode_choix = "faces"               # CAO ou maillage
        # GG8 : fichier modèle (à côté de la CAO si la page n'en donne pas).
        self.chemin_modele = Path(chemin_modele) if chemin_modele else self.chemin.with_suffix(".shm")
        self.modele = None                      # ModeleSimulHub, à la 1re géométrie
        self.modele_illisible = ""              # GG8 : motif, et enregistrement refusé
        self.modifie = False
        self.selection_courante = None          # SelectionNommee choisie dans l'arbre
        self._ligne_selections: QTreeWidgetItem | None = None
        self.reperes = BrancheReperes(self)               # GG29
        self._recalage = None                   # GG9 : dernier recalage à montrer
        # GG12–GG14 : maillage
        self.chemin_maillage = Path(chemin_maillage) if chemin_maillage else self.chemin_modele.with_suffix(".inp")
        self.maillage = None                    # MaillageCAO en mémoire
        self._signature_maillage = None         # réglages + sélections du maillage en mémoire
        self.tache_maillage: TacheMaillage | None = None
        self._remplissage = False               # pendant qu'on pose les réglages lus
        self._raffinements: list[dict] = []      # GG20 : {"selection", "taille", "actif"}
        self._balayages: list[dict] = []         # GG16, GG17, GG20 : lignes de balayage (MC18)
        self._mode_axe = False                   # GG17 : le prochain clic choisit l'arête de l'axe
        self._liaisons: list[dict] = []          # GG18 : {"genre", "a", "b", "actif"} (faces repérées)
        self._parametres_pieces = {}
        self._piece_active = None
        self._courante = (RESULTAT, 0)           # GG19 : ligne choisie dans l'arbre Maillage
        self._lignes_maillage: dict = {}         # clé -> QTreeWidgetItem de l'arbre Maillage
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
        # GG19 : les gestes du maillage en tête, toujours visibles.
        self.bouton_mailler = QPushButton(tr("Mailler"))
        self.bouton_mailler.setProperty("role", "primaire")
        self.bouton_mailler.setToolTip(tr("Maille la CAO avec les lignes actives de l'arbre Maillage."))
        self.bouton_mailler.clicked.connect(self.lancer_maillage)
        barre.addWidget(self.bouton_mailler)
        self.bouton_arreter_maillage = QPushButton(tr("Arrêter"))
        self.bouton_arreter_maillage.clicked.connect(self.arreter_maillage)
        self.bouton_arreter_maillage.setVisible(False)
        barre.addWidget(self.bouton_arreter_maillage)
        self.bouton_inp = QPushButton(tr("Écrire le .inp"))
        self.bouton_inp.setToolTip(tr("Export Abaqus facultatif, indépendant des deux fichiers .rad."))
        self.bouton_inp.clicked.connect(self.ecrire_inp)
        barre.addWidget(self.bouton_inp)
        self.bouton_starter = QPushButton(tr("Générer les deux .rad"))
        self.bouton_starter.setProperty("role", "primaire")
        self.bouton_starter.setToolTip(tr("Écrire le Starter et l’Engine de l’onglet Calcul."))
        self.bouton_starter.clicked.connect(self._ecrire_starter)
        barre.addWidget(self.bouton_starter)
        self.bouton_enregistrer = QPushButton(tr("Enregistrer le modèle"))
        self.bouton_enregistrer.setToolTip(tr("Écrit le fichier modèle SimulHub (Ctrl+S)."))
        self.bouton_enregistrer.clicked.connect(self.enregistrer)
        barre.addWidget(self.bouton_enregistrer)
        QShortcut(QKeySequence.Save, self, activated=self.enregistrer,
                  context=Qt.WidgetWithChildrenShortcut)
        self.bouton_ajouter = QToolButton()
        self.bouton_ajouter.setText(tr("+ Ajouter"))
        self.bouton_ajouter.setPopupMode(QToolButton.InstantPopup)
        self.menu_ajouter = QMenu(self.bouton_ajouter)
        self.menu_ajouter.aboutToShow.connect(self._remplir_menu_ajouter)
        self.bouton_ajouter.setMenu(self.menu_ajouter)
        barre.addWidget(self.bouton_ajouter)
        barre.addStretch(1)
        self.bouton_recadrer = QPushButton(tr("Recadrer"))
        self.bouton_recadrer.setToolTip(tr("Cadrer toutes les pièces montrées (Maj+F)."))
        self.bouton_recadrer.clicked.connect(self.recadrer)
        barre.addWidget(self.bouton_recadrer)
        self.bouton_cadrer = QPushButton(tr("Cadrer le choix"))
        self.bouton_cadrer.setToolTip(tr("Rapprocher la vue du choix, sans la tourner (F)."))
        self.bouton_cadrer.clicked.connect(self.cadrer_choix)
        barre.addWidget(self.bouton_cadrer)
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
        barre = QHBoxLayout()
        barre.addWidget(QLabel(tr("Choisir :")))
        self.choix_mode = ChoixMode()                                          # GG22
        for mode, libelle in (("faces", tr("Faces")), ("points", tr("Points")), ("pieces", tr("Pièces")),
                              ("noeuds", tr("Nœuds")), ("elements", tr("Éléments"))):
            self.choix_mode.addItem(libelle, mode)
        self.choix_mode.setToolTip(tr("Ce que le clic dans la vue choisit (Ctrl : ajouter ou retirer)."))
        self.choix_mode.currentIndexChanged.connect(self._mode_change)
        barre.addWidget(self.choix_mode)
        from bureau.hub_gui_edition_cao import EditionCAO
        self.edition = EditionCAO(self, barre)
        barre.addStretch(1)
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
        colonne.addLayout(barre)
        for touche, geste in ((Qt.Key_F, self.cadrer_choix), (Qt.SHIFT | Qt.Key_F, self.recadrer),
                              (Qt.Key_Escape, self.abandonner)):
            QShortcut(QKeySequence(touche), self, activated=geste, context=Qt.WidgetWithChildrenShortcut)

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
        # GG19 : quatre onglets d'arbre, comme PrePoMax.
        self.onglets_arbres = QTabWidget()
        self.arbre = QTreeWidget()
        self.arbre.setHeaderLabels([tr("Géométrie"), tr("Faces")])
        entete = self.arbre.header()
        entete.setStretchLastSection(False)
        entete.setSectionResizeMode(0, QHeaderView.Stretch)
        entete.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.arbre.setSelectionMode(QTreeWidget.ExtendedSelection)
        self.arbre.itemChanged.connect(self._ligne_cochee)
        self.arbre.itemSelectionChanged.connect(self._selection_arbre)
        self.arbre.itemDoubleClicked.connect(self._ligne_double_clic)
        self.arbre.setContextMenuPolicy(Qt.CustomContextMenu)
        self.arbre.customContextMenuRequested.connect(self._menu_geometrie)
        touches_arbre(self.arbre, self._renommer_courante, self._demander_suppression_selection)
        self.onglets_arbres.addTab(self.arbre, tr("Géométrie"))
        self.arbre_maillage = QTreeWidget()
        self.arbre_maillage.setHeaderLabels([tr("Maillage"), ""])
        entete = self.arbre_maillage.header()
        entete.setStretchLastSection(False)
        entete.setSectionResizeMode(0, QHeaderView.Stretch)
        entete.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.arbre_maillage.setContextMenuPolicy(Qt.CustomContextMenu)
        self.arbre_maillage.customContextMenuRequested.connect(self._menu_maillage)
        self.arbre_maillage.itemSelectionChanged.connect(self._ligne_maillage_choisie)
        touches_arbre(self.arbre_maillage, lambda: self.renommer_ligne(self._courante),
                      lambda: self.demander_suppression_ligne(self._courante))
        self.onglets_arbres.addTab(self.arbre_maillage, tr("Maillage"))
        separateur.addWidget(self.onglets_arbres)
        separateur.addWidget(self.zone.widget)
        # GG19 : une fiche à droite, celle de la ligne choisie.
        self.fiches = QStackedWidget()
        self._construire_fiche_geometrie()
        self._construire_fiche_piece()
        self._construire_fiche_raffinement()
        self._construire_fiche_balayage()
        self._construire_fiche_liaison()
        self._construire_fiche_paires()
        self._construire_fiche_resultat()
        # GG21 : onglet Modèle (arbre + fiches matériau, condition, contact, starter).
        from bureau.hub_gui_definitions import BrancheModele
        self.branche_modele = BrancheModele(self, self._ressources_modele)
        self.onglets_arbres.addTab(self.branche_modele.arbre, tr("Modèle"))
        self.onglets_arbres.setTabToolTip(2, tr("Matériaux, conditions et contacts posés sur les pièces et "
                                                "les sélections nommées, écrits dans le starter."))
        from bureau.hub_gui_calcul import AtelierCalcul
        self.atelier_calcul = AtelierCalcul(self)
        self.onglets_arbres.addTab(self.atelier_calcul.arbre, tr("Calcul"))
        self.onglets_arbres.currentChanged.connect(self._onglet_arbre_change)
        # Place des deux icônes d'alerte réservée d'avance (showEvent) : les quatre onglets restent lisibles
        # et la vue 3D ne change pas de largeur quand une alerte apparaît (GD15).
        self.onglets_arbres.setIconSize(QSize(13, 13))
        self.panneau = PanneauFiche(self.fiches)
        droite = QWidget()
        disposition = QVBoxLayout(droite)
        disposition.setContentsMargins(0, 0, 0, 0)
        self.bandeau = QLabel()                              # GG28
        self.bandeau.setWordWrap(True)
        self.bandeau.setTextFormat(Qt.PlainText)
        self.bandeau.setProperty("role", "encadre")
        self.bandeau.setProperty("niveau", "erreur")
        self.bandeau.hide()
        disposition.addWidget(self.bandeau)
        disposition.addWidget(self.panneau, 1)
        separateur.addWidget(droite)
        separateur.setStretchFactor(1, 1)
        separateur.setSizes([340, 700, 340])
        self.pile.addWidget(separateur)
        colonne.addWidget(self.pile, 1)
        # GG19 : ligne d'état sous la vue (maillage à jour, périmé, en cours).
        self.etiquette_etat = QLabel()
        self.etiquette_etat.setProperty("role", "note")
        self.etiquette_etat.setContentsMargins(8, 2, 8, 2)
        self.edition.legende.setContentsMargins(8, 2, 8, 0)
        # Hauteur réservée : la vue 3D ne change pas de taille quand une légende apparaît.
        self.edition.legende.setMinimumHeight(self.edition.legende.fontMetrics().lineSpacing() + 4)
        colonne.addWidget(self.edition.legende)
        colonne.addWidget(self.etiquette_etat)
        self._maj_faces()
        self._maj_modele()

    def showEvent(self, evenement) -> None:  # noqa: N802 — le style, donc la largeur, n'est connu qu'ici
        super().showEvent(evenement)
        a = self.onglets_arbres
        presentes = [a.tabIcon(i) for i in (2, 3)]
        for i in (2, 3):                                     # mesurer avec les deux alertes, puis remettre
            a.setTabIcon(i, hub_theme.icone("alerte"))
        a.setMinimumWidth(a.tabBar().sizeHint().width() + 4)
        for i, icone in zip((2, 3), presentes):
            a.setTabIcon(i, icone)

    @staticmethod
    def _fiche(titre: str) -> tuple[QWidget, QVBoxLayout, QLabel]:
        """Fiche vide : (widget, disposition, étiquette du titre)."""
        fiche = QWidget()
        disposition = QVBoxLayout(fiche)
        etiquette = QLabel(titre)
        etiquette.setProperty("role", "surtitre")
        disposition.addWidget(etiquette)
        return fiche, disposition, etiquette

    @staticmethod
    def _surtitre(disposition: QVBoxLayout, texte: str) -> None:
        etiquette = QLabel(texte)
        etiquette.setProperty("role", "surtitre")
        disposition.addWidget(etiquette)

    @staticmethod
    def _texte(disposition: QVBoxLayout, note: bool = False) -> QLabel:
        etiquette = QLabel()
        etiquette.setWordWrap(True)
        etiquette.setTextInteractionFlags(Qt.TextSelectableByMouse)
        if note:
            etiquette.setProperty("role", "note")
        disposition.addWidget(etiquette)
        return etiquette

    def _construire_fiche_geometrie(self) -> None:
        """Fiche de l'onglet Géométrie : résumé, faces choisies, sélections (GG6, GG10)."""
        fiche, disposition, _titre = self._fiche(tr("GÉOMÉTRIE"))
        self.etiquette_geometrie = self._texte(disposition)
        self._surtitre(disposition, tr("CHOIX"))
        self.etiquette_faces = self._texte(disposition)
        self.bouton_vider = QPushButton(tr("Vider le choix"))
        self.bouton_vider.clicked.connect(self.vider_choix)
        disposition.addWidget(self.bouton_vider)
        self._surtitre(disposition, tr("SÉLECTIONS NOMMÉES"))
        grille = QGridLayout()
        self.bouton_nommer = QPushButton(tr("Nommer le choix…"))
        self.bouton_nommer.setToolTip(tr("Crée une sélection nommée avec le choix (faces, points, pièces)."))
        self.bouton_nommer.clicked.connect(lambda: self.nommer_choix())
        self.bouton_remplacer = QPushButton(tr("Remplacer par le choix"))
        self.bouton_remplacer.setToolTip(tr("La sélection courante prend le choix (faces, points, pièces)."))
        self.bouton_remplacer.clicked.connect(self.remplacer_par_choix)
        self.bouton_renommer = QPushButton(tr("Renommer…"))
        self.bouton_renommer.clicked.connect(lambda: self.renommer_selection())
        self.bouton_supprimer = QPushButton(tr("Supprimer"))
        self.bouton_supprimer.clicked.connect(self._demander_suppression_selection)
        for rang, bouton in enumerate((self.bouton_nommer, self.bouton_remplacer,
                                       self.bouton_renommer, self.bouton_supprimer)):
            grille.addWidget(bouton, rang // 2, rang % 2)
        disposition.addLayout(grille)
        self.etiquette_modele = self._texte(disposition)
        note = QLabel(tr("Une sélection retient des faces, des points et des pièces de la CAO : elle s'appliquera aux nœuds "
                         "quel que soit le maillage."))
        note.setWordWrap(True)
        note.setProperty("role", "note")
        disposition.addWidget(note)
        disposition.addStretch(1)
        self.fiches.addWidget(fiche)                                   # FICHE_GEOMETRIE

    def _construire_fiche_piece(self) -> None:
        """Paramètres du seul volume choisi dans l'arbre Maillage."""
        fiche, disposition, self.titre_piece = self._fiche("")
        formulaire = QFormLayout()
        self.champ_taille = QDoubleSpinBox()
        self.champ_taille_min = QDoubleSpinBox()
        for champ in (self.champ_taille, self.champ_taille_min):
            champ.setDecimals(4)
            champ.setRange(0.0001, 1e6)
            champ.valueChanged.connect(self._modifier_piece)
        self.champ_taille.setToolTip(tr("Taille visée des éléments, dans l'unité de la CAO."))
        self.champ_taille_min.setToolTip(tr("Plus petite taille permise (petits détails, courbures)."))
        self.choix_ordre = QComboBox()
        self.choix_ordre.addItem(tr("Linéaire (C3D4, C3D5, C3D6, C3D8)"), 1)
        self.choix_ordre.addItem(tr("Quadratique (C3D10, C3D15, C3D20)"), 2)
        self.choix_ordre.currentIndexChanged.connect(self._modifier_piece)
        self.champ_finesse = QSpinBox()
        self.champ_finesse.setRange(4, 100)
        self.champ_finesse.setValue(12)
        self.champ_finesse.setToolTip(tr("Éléments par tour sur une surface courbe."))
        self.champ_finesse.valueChanged.connect(self._modifier_piece)
        formulaire.addRow(tr("Taille"), self.champ_taille)
        formulaire.addRow(tr("Taille mini"), self.champ_taille_min)
        formulaire.addRow(tr("Ordre"), self.choix_ordre)
        formulaire.addRow(tr("Courbures"), self.champ_finesse)
        disposition.addLayout(formulaire)
        note = QLabel(tr("Ces valeurs concernent uniquement cette pièce. Les pièces collées doivent "
                         "avoir le même ordre. Sur leur interface, la taille la plus fine est retenue."))
        note.setWordWrap(True)
        note.setProperty("role", "note")
        disposition.addWidget(note)
        disposition.addStretch(1)
        self.fiches.addWidget(fiche)                                   # FICHE_PIECE

    def _construire_fiche_raffinement(self) -> None:
        """Fiche d'une ligne « Raffinement » (GG15, GG20)."""
        fiche, disposition, self.titre_raffinement = self._fiche("")
        formulaire = QFormLayout()
        self.case_actif_raffinement = QCheckBox()
        self.case_actif_raffinement.toggled.connect(self._fiche_raffinement_changee)
        self.choix_selection_raffinement = QComboBox()
        self.choix_selection_raffinement.currentIndexChanged.connect(self._fiche_raffinement_changee)
        self.champ_taille_raffinement = QDoubleSpinBox()
        self.champ_taille_raffinement.setDecimals(4)
        self.champ_taille_raffinement.setRange(0.0001, 1e6)
        self.champ_taille_raffinement.valueChanged.connect(self._fiche_raffinement_changee)
        formulaire.addRow(tr("Actif"), self.case_actif_raffinement)
        formulaire.addRow(tr("Sélection"), self.choix_selection_raffinement)
        formulaire.addRow(tr("Taille"), self.champ_taille_raffinement)
        disposition.addLayout(formulaire)
        note = QLabel(tr("Taille plus fine sur les faces de la sélection nommée (posée à leurs sommets)."))
        note.setWordWrap(True)
        note.setProperty("role", "note")
        disposition.addWidget(note)
        disposition.addStretch(1)
        self.fiches.addWidget(fiche)                                   # FICHE_RAFFINEMENT

    def _construire_fiche_balayage(self) -> None:
        """Fiche d'une ligne « Extrusion » ou « Révolution » (GG16, GG17, GG20)."""
        fiche, disposition, self.titre_balayage = self._fiche("")
        formulaire = QFormLayout()
        self.champ_nom_balayage = QLineEdit()
        self.champ_nom_balayage.editingFinished.connect(self._fiche_balayage_changee)
        self.case_actif_balayage = QCheckBox()
        self.case_actif_balayage.toggled.connect(self._fiche_balayage_changee)
        formulaire.addRow(tr("Nom"), self.champ_nom_balayage)
        formulaire.addRow(tr("Actif"), self.case_actif_balayage)
        disposition.addLayout(formulaire)
        self._surtitre(disposition, tr("FACES DE DÉPART"))
        self.etiquette_faces_balayage = self._texte(disposition)
        ligne = QHBoxLayout()
        self.bouton_prendre_faces = QPushButton(tr("Prendre les faces choisies"))
        self.bouton_prendre_faces.setToolTip(tr(
            "Choisissez dans la vue la face de départ (le profil) de chaque pièce à mailler en hexas, "
            "puis cliquez ici."))
        self.bouton_prendre_faces.clicked.connect(self.prendre_faces_choisies)
        self.bouton_montrer_balayage = QPushButton(tr("Montrer"))
        self.bouton_montrer_balayage.clicked.connect(self._montrer_ligne_courante)
        ligne.addWidget(self.bouton_prendre_faces)
        ligne.addWidget(self.bouton_montrer_balayage)
        disposition.addLayout(ligne)
        self._surtitre(disposition, tr("BALAYAGE"))
        formulaire = QFormLayout()
        self.champ_couches = QSpinBox()
        self.champ_couches.setRange(0, 1000)
        self.champ_couches.setSpecialValueText(tr("auto (taille)"))
        self.champ_couches.setToolTip(tr("Nombre de couches d'hexaèdres le long du balayage ; "
                                         "« auto » : d'après la taille maxi ci-dessous."))
        self.champ_couches.valueChanged.connect(self._fiche_balayage_changee)
        formulaire.addRow(tr("Couches"), self.champ_couches)
        self.champ_taille_balayage = QDoubleSpinBox()
        self.champ_taille_balayage.setDecimals(4)
        self.champ_taille_balayage.setRange(0.0, 1e6)
        self.champ_taille_balayage.setSpecialValueText(tr("= taille de la pièce"))
        self.champ_taille_balayage.setToolTip(tr(
            "Taille maxi des éléments le long du balayage (pour une révolution : taille maxi des secteurs, "
            "mesurée au plus grand rayon). Sert quand « Couches » est sur auto."))
        self.champ_taille_balayage.valueChanged.connect(self._fiche_balayage_changee)
        formulaire.addRow(tr("Taille maxi"), self.champ_taille_balayage)
        disposition.addLayout(formulaire)
        # GG17 : révolution (cachée pour une extrusion).
        self.groupe_revolution = QWidget()
        bloc = QVBoxLayout(self.groupe_revolution)
        bloc.setContentsMargins(0, 0, 0, 0)
        self._surtitre(bloc, tr("RÉVOLUTION"))
        self.case_revolution = QCheckBox(tr("Faire le tour complet (360°)"))
        self.case_revolution.setToolTip(tr(
            "Une pièce de révolution modélisée en quart (ou 1/n) est complétée sur 360° ; "
            "sans cette case, le maillage s'arrête à la pièce."))
        self.case_revolution.toggled.connect(self._fiche_balayage_changee)
        bloc.addWidget(self.case_revolution)
        self.etiquette_axe = self._texte(bloc)
        ligne = QHBoxLayout()
        self.bouton_axe = QPushButton(tr("Choisir l'axe (arête)…"))
        self.bouton_axe.setToolTip(tr("Puis cliquez dans la vue tout près d'une arête droite : elle devient l'axe."))
        self.bouton_axe.clicked.connect(self.armer_choix_axe)
        self.bouton_axe_auto = QPushButton(tr("Axe automatique"))
        self.bouton_axe_auto.clicked.connect(self.axe_automatique)
        ligne.addWidget(self.bouton_axe)
        ligne.addWidget(self.bouton_axe_auto)
        bloc.addLayout(ligne)
        disposition.addWidget(self.groupe_revolution)
        self._surtitre(disposition, tr("ÉTAT"))
        self.etiquette_etat_balayage = self._texte(disposition)
        disposition.addStretch(1)
        self.fiches.addWidget(fiche)                                   # FICHE_BALAYAGE

    def _construire_fiche_liaison(self) -> None:
        """Fiche d'une liaison posée (GG18, GG20)."""
        fiche, disposition, self.titre_liaison = self._fiche("")
        formulaire = QFormLayout()
        self.case_actif_liaison = QCheckBox()
        self.case_actif_liaison.toggled.connect(self._fiche_liaison_changee)
        self.choix_genre_liaison = QComboBox()
        self.choix_genre_liaison.addItem(tr("Collée (nœuds communs)"), "collee")
        self.choix_genre_liaison.addItem(tr("Contact (deux surfaces)"), "contact")
        self.choix_genre_liaison.currentIndexChanged.connect(self._fiche_liaison_changee)
        formulaire.addRow(tr("Actif"), self.case_actif_liaison)
        formulaire.addRow(tr("Genre"), self.choix_genre_liaison)
        disposition.addLayout(formulaire)
        self.etiquette_liaison = self._texte(disposition)
        self.bouton_reparer_liaison = QPushButton(tr("Remplacer par les deux faces choisies"))
        self.bouton_reparer_liaison.clicked.connect(self.reparer_liaison)
        disposition.addWidget(self.bouton_reparer_liaison)
        self.bouton_contact_liaison = QPushButton(tr("Définir le contact dans Modèle"))
        self.bouton_contact_liaison.setToolTip(
            tr("Nomme les deux faces et crée un contact du Starter. Sans lui, la paire « Contact » donne "
               "seulement deux surfaces."))
        self.bouton_contact_liaison.clicked.connect(lambda: self.contact_de_liaison())
        disposition.addWidget(self.bouton_contact_liaison)
        disposition.addStretch(1)
        self.fiches.addWidget(fiche)                                   # FICHE_LIAISON

    def _construire_fiche_paires(self) -> None:
        """Fiche « Paires détectées » : liste et boutons de l'assemblage (GG18)."""
        fiche, disposition, _titre = self._fiche(tr("ASSEMBLAGE"))
        self.etiquette_assemblage = self._texte(disposition)
        formulaire = QFormLayout()
        self.champ_jeu = QDoubleSpinBox()
        self.champ_jeu.setDecimals(4)
        self.champ_jeu.setRange(0.0, 1e6)
        self.champ_jeu.setToolTip(tr("Écart maximal entre deux faces pour les dire en vis-à-vis."))
        self.champ_jeu.valueChanged.connect(lambda _v: self._remplir_paires())
        formulaire.addRow(tr("Jeu maxi"), self.champ_jeu)
        disposition.addLayout(formulaire)
        self.liste_paires = QTreeWidget()
        self.liste_paires.setHeaderLabels([tr("Faces"), tr("Pièces"), tr("Jeu"), tr("Liaison")])
        self.liste_paires.setRootIsDecorated(False)
        self.liste_paires.setSelectionMode(QTreeWidget.ExtendedSelection)
        self.liste_paires.setMinimumHeight(110)
        self.liste_paires.itemSelectionChanged.connect(self._paires_choisies)
        disposition.addWidget(self.liste_paires)
        ligne = QHBoxLayout()
        self.boutons_liaison = {}
        for genre, texte, aide in (("collee", tr("Coller"), tr("Nœuds communs : les deux pièces ne font qu'une à l'interface.")),
                                   ("contact", tr("Contact"), tr("Deux surfaces CONTACT_n_A / _B dans le .rad et le .inp. Définir le contact séparément.")),
                                   ("", tr("Aucune"), tr("Pas de liaison : pièces indépendantes."))):
            bouton = QPushButton(texte)
            bouton.setToolTip(aide)
            bouton.setProperty("genre_liaison", genre)
            bouton.clicked.connect(self._bouton_liaison)
            ligne.addWidget(bouton)
            self.boutons_liaison[genre] = bouton
        disposition.addLayout(ligne)
        disposition.addStretch(1)
        self.fiches.addWidget(fiche)                                   # FICHE_PAIRES

    def _construire_fiche_resultat(self) -> None:
        """Fiche « Résultat » : chiffres du maillage, qualité, écriture (GG13, GG14)."""
        fiche, disposition, _titre = self._fiche(tr("RÉSULTAT"))
        self.etiquette_maillage = self._texte(disposition)
        disposition.addStretch(1)
        self.fiches.addWidget(fiche)                                   # FICHE_RESULTAT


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

    @groupe
    def afficher(self, geometrie) -> None:
        """Affiche une géométrie lue (aussi appelé directement par les tests)."""
        # Une nouvelle lecture invalide tout maillage de l'import précédent.
        self.maillage = None
        self.empreinte_maillage = ""
        self.noeuds_choisis, self.elements_choisis = [], []
        self.geometrie = geometrie
        self.vue.ouvrir_geometrie(geometrie, self.chemin.name)
        self._charger_modele()                                        # GG8, GG9
        self._poser_reglages()                                        # GG12
        self._remplir_paires()                                        # GG18
        self._remplir_arbre()
        self._remplir_arbre_maillage()                                # GG19
        self.branche_modele.charger()                                 # GG21
        self.atelier_calcul.charger()
        self.edition.mode()
        self.vue.montrer_sommets(self.mode_choix == "points")         # GG22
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
        self.reperes.creer()                                    # GG29
        self.arbre.blockSignals(False)
        self._remplir_selections()

    def _remplir_selections(self) -> None:
        """Branche « Sélections nommées » de l'arbre (GG10)."""
        if self._ligne_selections is None:
            return
        self.arbre.blockSignals(True)
        self._ligne_selections.takeChildren()
        for selection in (self.modele.selections if self.modele else []):
            enfant = QTreeWidgetItem([selection.nom, str(len(selection.faces) + len(selection.points)
                                                         + len(selection.pieces) + len(selection.noeuds) + len(selection.elements))])
            info = f"{selection.nom} : {selection.resume()}"
            if selection.a_reparer():
                enfant.setText(1, tr("À réparer"))
                enfant.setForeground(1, QColor(hub_theme.courant().alerte_texte))
                info += "\n" + selection.detail_reparation()
            enfant.setToolTip(0, info)
            enfant.setToolTip(1, info)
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
            self.edition.apres_visibilite()                     # GG25
        elif colonne == 0 and donnees and donnees[0] in (REPERE, BRANCHE_REPERES):
            self.reperes.cocher(ligne)

    def _ligne_double_clic(self, ligne: QTreeWidgetItem, _colonne: int) -> None:
        """GG29 : un repère ouvre la ligne qui l'utilise."""
        genre, cle = ligne.data(0, ROLE)
        if genre == REPERE:
            self.reperes.aller(cle)

    def _selection_arbre(self) -> None:
        faces = [l.data(0, ROLE)[1] for l in self.arbre.selectedItems()
                 if l.data(0, ROLE) and l.data(0, ROLE)[0] == FACE]
        noms = [l.data(0, ROLE)[1] for l in self.arbre.selectedItems()
                if l.data(0, ROLE) and l.data(0, ROLE)[0] == SELECTION]
        selections = [self.modele.selection(n) for n in noms] if self.modele else []
        self.selection_courante = selections[0] if len(selections) == 1 else None
        self.noeuds_choisis, self.elements_choisis = [], []
        points, pieces_sel = [], []
        for selection in selections:                            # GG10 : ses faces (GG22 : points, pièces)
            if selection.de_maillage() and selection.empreinte_maillage == self.empreinte_maillage:
                self.noeuds_choisis.extend(selection.noeuds)
                self.elements_choisis.extend(selection.elements)
            faces += [f for f in selection.numeros() if f not in faces]
            points += [p for p in selection.sommets() if p not in points]
            pieces_sel += [p for p in selection.volumes() if p not in pieces_sel]
        self.noeuds_choisis = sorted(set(self.noeuds_choisis))
        self.elements_choisis = sorted(set(self.elements_choisis))
        sommets = set(map(int, self.geometrie.sommets_tags)) if self.geometrie else set()
        self.points_choisis = [p for p in points if p in sommets]
        self.pieces_choisies = [p for p in pieces_sel if self.geometrie and p in self.geometrie.pieces]
        pieces = [l.data(0, ROLE)[1] for l in self.arbre.selectedItems()
                  if l.data(0, ROLE) and l.data(0, ROLE)[0] == PIECE]
        if self.mode_choix == "pieces":                         # GG22 : la pièce entière, comme dans la vue
            self.pieces_choisies += [t for t in pieces if t not in self.pieces_choisies]
            pieces = []
        for tag in pieces:                                      # une pièce = toutes ses faces
            faces += [f for f in self.geometrie.pieces[tag].faces if f not in faces]
        self._appliquer_choix(faces, depuis_arbre=True)
        for selection in selections:
            try:
                if selection.a_reparer():
                    raise ValueError(selection.detail_reparation())
                selection.verifier_maillage(self.empreinte_maillage)
            except ValueError as exc:
                self.edition.legende.setText(str(exc))
                break

    # --- choix des faces (GG4, GG5) ---------------------------------------------------

    def choisir_faces(self, faces) -> None:
        """Remplace TOUT le choix par `faces` (numéros CAO ; GG22 : ni point ni pièce)."""
        self.points_choisis, self.pieces_choisies = [], []
        self.noeuds_choisis, self.elements_choisis = [], []
        self._appliquer_choix(list(faces))

    def vider_choix(self) -> None:
        """Plus rien de choisi, ni sélection nommée courante : un ajout ne peut
        plus viser une sélection qu'on ne voit plus (EC3)."""
        self.selection_courante = None
        self.choisir_faces([])

    def choix_vide(self) -> bool:
        """Ni face, ni point, ni pièce choisis (GG22)."""
        return not (self.faces_choisies or self.points_choisis or self.pieces_choisies
                    or self.noeuds_choisis or self.elements_choisis)

    def choisir_entites(self, mode, ids, ajouter=False):
        import numpy as np
        m = self.maillage
        if mode not in ("noeuds", "elements") or m is None or self.maillage_perime():
            raise ValueError(tr("Maillage à générer ou à actualiser."))
        table = m.noeuds_ids if mode == "noeuds" else m.elements_ids
        if not ids or not np.isin(ids, table).all():
            raise ValueError(tr("Identifiant absent du maillage courant."))
        if not ajouter:
            self.points_choisis, self.pieces_choisies = [], []
            self.noeuds_choisis, self.elements_choisis = [], []
        actuel = self.noeuds_choisis if mode == "noeuds" else self.elements_choisis
        actuel[:] = sorted(set(actuel).symmetric_difference(map(int, ids)))
        self._appliquer_choix(self.faces_choisies if ajouter else [])

    def montrer_noeuds(self, noeuds) -> None:
        """Choisit ces nœuds du maillage, en mode Nœuds (contrôle des jeux, GD14)."""
        self.choix_mode.setCurrentIndex(self.choix_mode.findData("noeuds"))
        self.noeuds_choisis = []
        self.choisir_entites("noeuds", noeuds)

    def montrer_selection(self, s):
        self.noeuds_choisis, self.elements_choisis = [], []
        self.points_choisis = s.sommets()
        self.pieces_choisies = [p for p in s.volumes() if p in self.geometrie.pieces]
        if s.de_maillage() and s.empreinte_maillage == self.empreinte_maillage:
            self.noeuds_choisis, self.elements_choisis = list(s.noeuds), list(s.elements)
        self._appliquer_choix(s.numeros())

    def choisir_points(self, sommets, ajouter: bool = False) -> None:
        """Choisit des sommets CAO (GG22) ; `ajouter` : bascule chacun dans le choix actuel."""
        if ajouter:
            actuels = list(self.points_choisis)
            for s in sommets:
                actuels.remove(int(s)) if int(s) in actuels else actuels.append(int(s))
            self.points_choisis = actuels
            self._appliquer_choix(self.faces_choisies)
        else:
            self.choisir_faces([])
            self.points_choisis = [int(s) for s in dict.fromkeys(sommets)]
            self._appliquer_choix([])

    def choisir_pieces(self, pieces, ajouter: bool = False) -> None:
        """Choisit des pièces entières (GG22) ; `ajouter` : bascule chacune."""
        connues = self.geometrie.pieces if self.geometrie is not None else {}
        if ajouter:
            actuelles = list(self.pieces_choisies)
            for p in pieces:
                actuelles.remove(int(p)) if int(p) in actuelles else actuelles.append(int(p))
            self.pieces_choisies = [p for p in actuelles if p in connues]
            self._appliquer_choix(self.faces_choisies)
        else:
            self.choisir_faces([])
            self.pieces_choisies = [int(p) for p in dict.fromkeys(pieces) if int(p) in connues]
            self._appliquer_choix([])

    def _mode_change(self, *_args) -> None:
        self.mode_choix = self.choix_mode.currentData()
        if self.geometrie is not None:
            self.edition.mode()
            self.vue.montrer_sommets(self.mode_choix == "points")              # VG10
            self.zone.rendre()

    def basculer_face(self, face: int) -> bool:
        """Ajoute la face au choix, ou l'en retire. Rend True si elle est choisie."""
        faces = list(self.faces_choisies)
        if face in faces:
            faces.remove(face)
        else:
            faces.append(face)
        self._appliquer_choix(faces)
        return face in self.faces_choisies

    @groupe
    def _appliquer_choix(self, faces: list[int], depuis_arbre: bool = False) -> None:
        connues = self.geometrie.faces if self.geometrie is not None else {}
        self.faces_choisies = [int(f) for f in dict.fromkeys(faces) if int(f) in connues]
        faces_pieces = [f for p in self.pieces_choisies if p in (self.geometrie.pieces if self.geometrie else {})
                        for f in self.geometrie.pieces[p].faces]                       # GG22
        self.vue.montrer_faces(self.faces_choisies + [f for f in faces_pieces if f not in self.faces_choisies])
        self.edition.legende.clear()
        if self.noeuds_choisis or self.elements_choisis:
            self.edition.legende.setText(tr("Choix dans le maillage · {n} nœud(s) et {e} élément(s)").format(
                n=len(self.noeuds_choisis), e=len(self.elements_choisis)))
        self.vue.montrer_points(self.points_choisis)
        self.vue.montrer_entites(self.noeuds_choisis, self.elements_choisis)
        # L'étiquette sert à lire une face ; ailleurs elle cache le maillage et les symboles.
        self.vue.designer(self.faces_choisies[-1] if len(self.faces_choisies) == 1
                          and self.onglets_arbres.currentIndex() == 0 else None)
        if not depuis_arbre:
            self.arbre.blockSignals(True)
            self.arbre.clearSelection()
            lignes = ([self._lignes_faces.get(f) for f in self.faces_choisies]
                      + [self._lignes_pieces.get(p) for p in self.pieces_choisies])
            for ligne in filter(None, lignes):
                ligne.setSelected(True)
            # Déplier l'arbre pour montrer la dernière ligne, seulement s'il est devant.
            if lignes and lignes[-1] is not None and self.onglets_arbres.currentIndex() == 0:
                self.arbre.scrollToItem(lignes[-1])
            exacte = self.edition.selection() if self.modele is not None and not self.choix_vide() else None
            for i in range(self._ligne_selections.childCount() if exacte and self._ligne_selections else 0):
                ligne = self._ligne_selections.child(i)
                if ligne.data(0, ROLE)[1] == exacte.nom:
                    ligne.setSelected(True)
            self.arbre.blockSignals(False)
        self._maj_faces()
        self._maj_modele()
        self.zone.rendre()

    def _maj_faces(self) -> None:
        from vue3d.hub_vue_geometrie import texte_face
        lignes = []
        if self.choix_vide():
            lignes.append(tr("Rien de choisi. Cliquez dans la vue "
                             "ou dans l'arbre."))
        elif len(self.faces_choisies) == 1:
            lignes.append(texte_face(self.geometrie, self.faces_choisies[0]))
        elif self.faces_choisies:
            lignes.append(tr("{nombre} faces : {liste}").format(
                nombre=len(self.faces_choisies), liste=", ".join(map(str, self.faces_choisies))))
        if self.points_choisis:                                                        # GG22
            lignes.append(tr("{nombre} point(s) CAO : {liste}").format(
                nombre=len(self.points_choisis), liste=", ".join(map(str, self.points_choisis))))
        if self.pieces_choisies and self.geometrie is not None:
            lignes.append(tr("Pièce(s) entière(s) : {liste}").format(liste=", ".join(
                self.geometrie.pieces[p].nom if p in self.geometrie.pieces else tr("Pièce non reconnue")
                for p in self.pieces_choisies)))
        for titre, ids in ((tr("Nœuds"), self.noeuds_choisis), (tr("Éléments"), self.elements_choisis)):
            if ids:
                lignes.append(f"{titre} ({len(ids)}) · " + ", ".join(map(str, ids[:20])) + ("…" if len(ids) > 20 else ""))
        self.etiquette_faces.setText("\n".join(lignes))
        self.bouton_vider.setEnabled(not self.choix_vide())
        self.edition.maj_commandes()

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
        try:
            self._recalage = fm.recaler(self.modele, self.geometrie)
        except (fm.ErreurModele, OSError, ValueError, KeyError, TypeError) as erreur:
            self.modele_illisible = str(erreur)
            self.modele = None
            return
        if not self._recalage.vide() or (self.chemin_modele.exists()
                                          and self._recalage.identites_modifiees):
            self._marquer_modifie()
        if self.selection_courante is not None and self.selection_courante not in self.modele.selections:
            self.selection_courante = None

    def _faces_retenues(self) -> list:
        from mailleur import hub_fichier_modele as fm
        return [fm.face_retenue(self.geometrie, f, self.modele) for f in self.faces_choisies]

    def _points_retenus(self) -> list:
        from mailleur import hub_fichier_modele as fm
        return [fm.point_retenu(self.geometrie, s, self.modele) for s in self.points_choisis]

    def _pieces_retenues(self) -> list:
        from mailleur import hub_fichier_modele as fm
        return [fm.piece_retenue(self.geometrie, p) for p in self.pieces_choisies]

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
        if self.modele is None or self.choix_vide():
            return None
        if nom is None:
            nom = self._demander_nom(tr("Nommer le choix"), self.modele.nom_libre(tr("Sélection")))
            if nom is None:
                return None
        try:
            selection = self.modele.ajouter_selection(nom, self._faces_retenues(), self._points_retenus(),
                                                      self._pieces_retenues())
        except ErreurModele as erreur:
            self._avertir(str(erreur))
            return None
        selection.definir_maillage(self.noeuds_choisis, self.elements_choisis, self.empreinte_maillage)
        self.selection_courante = selection
        self._apres_changement()
        return selection

    def remplacer_par_choix(self) -> None:
        """La sélection courante prend les faces choisies (GG10)."""
        if self.modele is None or self.selection_courante is None or self.choix_vide():
            return
        self.modele.remplacer_faces(self.selection_courante, self._faces_retenues(), self._points_retenus(),
                                    self._pieces_retenues())
        self.selection_courante.definir_maillage(self.noeuds_choisis, self.elements_choisis, self.empreinte_maillage)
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
        for r in self._raffinements:
            if r["selection"].lower() == ancien.lower():
                r["selection"] = selection.nom
        if self.modele.maillage:
            self.modele.maillage = self.reglages().en_dict()
        with self.regroupement:                                              # GG23, une fois la question posée
            self.branche_modele.selection_renommee(ancien, selection.nom)    # GG21, DC9
            self._apres_changement()
        return True

    @groupe
    def supprimer_selection(self) -> None:
        """Retire la sélection courante (GG10)."""
        if self.modele is None or self.selection_courante is None:
            return
        nom = self.selection_courante.nom.lower()
        self.modele.supprimer(self.selection_courante)
        self.selection_courante = None
        if any(r["selection"].lower() == nom for r in self._raffinements):     # GG15
            self._raffinements = [r for r in self._raffinements if r["selection"].lower() != nom]
            self.modele.maillage = self.reglages().en_dict()
            if self._courante[0] == RAFFINEMENT:
                self._courante = self._fiche_active()
        self.branche_modele.selection_supprimee(nom)                         # GG21, DC9
        self._apres_changement()

    # --- menus et touches de l'arbre Géométrie (GG26) ----------------------------------

    def _menu_geometrie(self, position) -> None:
        item = self.arbre.itemAt(position)
        if self.geometrie is None or item is None:
            return
        menu = QMenu(self.arbre)
        self._actions_geometrie(menu, item)
        menu.exec(self.arbre.viewport().mapToGlobal(position))
        menu.deleteLater()

    def _actions_geometrie(self, menu: QMenu, item) -> None:
        """Ce que propose le clic droit sur cette ligne."""
        genre, cle = item.data(0, ROLE)
        if not item.isSelected():
            self.arbre.clearSelection()
            item.setSelected(True)
        if genre == SELECTION:
            pret = self.selection_courante is not None
            for titre, geste in ((tr("Renommer…"), self._renommer_courante),
                                 (tr("Remplacer par le choix"), self.remplacer_par_choix),
                                 (tr("Raffiner le maillage…"), lambda: self.raffiner_selection()),
                                 (tr("Supprimer…"), self._demander_suppression_selection)):
                menu.addAction(titre, geste).setEnabled(pret)
            menu.addSeparator()
            self.edition.actions_sur_choix(menu)
        elif genre == BRANCHE_SELECTIONS:
            menu.addAction(tr("Nommer le choix…"), lambda: self.nommer_choix()).setEnabled(not self.choix_vide())
        elif genre == REPERE:
            self.reperes.actions(menu, cle)
        elif genre == BRANCHE_REPERES:
            pass                                             # seulement l'affichage, plus bas
        else:
            menu.addAction(tr("Nommer le choix…"), lambda: self.nommer_choix()).setEnabled(self.modele is not None)
            if genre == PIECE:
                menu.addAction(tr("Réglages de maillage"), lambda: self.aller((PIECE, cle)))
            menu.addSeparator()
            self.edition.actions_sur_choix(menu)
        menu.addSeparator()
        self.edition.actions_visibilite(menu)

    def _renommer_courante(self) -> None:
        if self.selection_courante is not None:
            self.renommer_selection()

    def confirmer_suppression(self, nom: str, usages=()) -> bool:
        """GG26 : « Supprimer X ? », avec ce qui l'utilise (remplacée dans les tests)."""
        texte = tr("Supprimer « {nom} » ?").format(nom=nom)
        if usages:
            texte += "\n\n" + tr("Utilisé par : {liste}. Ces lignes seront à corriger.").format(
                liste=", ".join(dict.fromkeys(usages)))
        return QMessageBox.question(self, tr("Supprimer"), texte) == QMessageBox.Yes

    def usages(self, nom: str) -> list[str]:
        """Lignes qui citent cette sélection ou ce point de référence."""
        a = nom.lower()
        d = self.branche_modele.definitions
        noms = [tr("Raffinement {rang} (supprimé avec elle)").format(rang=i + 1) for i, r in enumerate(self._raffinements)
                if r["selection"].lower() == a]
        noms += [c["nom"] for c in d.conditions + d.references if c["selection"].lower() == a]
        noms += [c["nom"] for c in d.contacts if a in {n.lower() for n in c.get("cibles", {}).values()}]
        noms += [r["nom"] for r in d.rigides
                 if a in {n.lower() for n in [r["reference"], *r["selections"], *r.get("points", ())]}]
        noms += [l["nom"] for l in d.articulations if a in (l["a"].lower(), l["b"].lower())]
        for ligne in (self.modele.calcul.charges + self.modele.calcul.suivis) if self.modele else []:
            cites = [ligne.get("cote", ""), *ligne.get("repere_section", ())]
            if ligne.get("famille") != "INTER":
                cites.append(ligne["selection"])
            if a in {n.lower() for n in cites}:
                noms.append(ligne.get("nom") or tr("historique {genre}").format(genre=ligne["genre"]))
        return noms

    def _demander_suppression_selection(self, *_args) -> bool:
        s = self.selection_courante
        if s is None or not self.confirmer_suppression(s.nom, self.usages(s.nom)):
            return False
        self.supprimer_selection()
        return True

    # --- bilan (GG28) ------------------------------------------------------------------

    def aller(self, cle) -> bool:
        """Ouvre la fiche de l'objet `cle`, dans l'arbre où il vit."""
        genre = cle[0]
        if genre in (SELECTION, FACE):
            self.onglets_arbres.setCurrentIndex(0)
            branche = self._ligne_selections
            item = self._lignes_faces.get(cle[1]) if genre == FACE else next(
                (branche.child(i) for i in range(branche.childCount())
                 if branche.child(i).data(0, ROLE)[1] == cle[1]), None)
            if item is None:
                return False
            self.arbre.clearSelection()
            item.setSelected(True)
            self.arbre.scrollToItem(item)
            return True
        if genre in (PIECE, RAFFINEMENT, BALAYAGE, LIAISON, PAIRES, RESULTAT):
            return self.choisir_ligne(cle)
        if genre in ("engine", "export", "charges", "suivis", "cartes"):
            return self.atelier_calcul.aller(cle)
        return self.branche_modele.choisir(cle)

    def poser_bandeau(self, motifs) -> None:
        """Ce qui manque à l'objet de la fiche affichée ; vide : pas de bandeau."""
        self.bandeau.setText("\n".join(motifs))
        self.bandeau.setVisible(bool(motifs))

    def abandonner(self) -> None:
        """Échap : quitte le choix d'un axe, sinon vide le choix."""
        if self._mode_axe:
            self._mode_axe = False
            self._maj_axe()
        elif self.geometrie is not None:
            self.vider_choix()

    def cadrer_choix(self) -> bool:
        """Cadre le choix ; tout le modèle s'il est vide (VG13)."""
        if self.geometrie is None:
            return False
        cadre = self.vue.cadrer(self.edition.points_du_choix())
        if not cadre:
            self.vue.recadrer()
        self.zone.rendre()
        return cadre

    @groupe
    def _apres_changement(self) -> None:
        self._recalage = None
        self._marquer_modifie()
        self._remplir_selections()
        self._remplir_arbre_maillage()                       # raffinements renommés ou retirés
        self.branche_modele.remplir()                        # GG21 : sélections citées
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
            if self._parametres_pieces:
                self.modele.maillage = self.reglages().en_dict()
            self.modele.noter_cao()
            chemin = fm.ecrire(self.modele)
        except (fm.ErreurModele, OSError) as erreur:
            self._avertir(str(erreur))
            return None
        self.modifie = False
        self._migration_tailles = False
        self._recalage = None
        self.titre_change.emit(self.titre_court())
        self._maj_modele()
        return chemin

    @groupe
    def _maj_modele(self) -> None:
        """Section SÉLECTIONS NOMMÉES : état du fichier et des boutons ; repères (GG29)."""
        self.reperes.actualiser()
        pret = self.modele is not None
        courante = self.selection_courante is not None
        self.bouton_nommer.setEnabled(pret and not self.choix_vide())
        self.bouton_remplacer.setEnabled(pret and courante and not self.choix_vide())
        self.bouton_renommer.setEnabled(pret and courante)
        self.bouton_supprimer.setEnabled(pret and courante)
        self.bouton_enregistrer.setEnabled(pret and (self.modifie or not self.chemin_modele.exists()))
        self.etiquette_modele.setText(texte_modele(self))
        self._maj_maillage()

    # --- maillage : réglages (GG12, GG19, GG20) -----------------------------------------

    def _poser_reglages(self) -> None:
        """Réglages lus dans le fichier modèle, sinon proposés (GG12)."""
        from mailleur.hub_maillage_cao import ErreurMaillageCAO, ReglagesMaillage
        try:
            reglages = ReglagesMaillage.pour_geometrie(self.geometrie, self.modele.maillage if self.modele else {})
        except ErreurMaillageCAO as erreur:
            self.modele_illisible = str(erreur)
            self.modele = None  # ne jamais remplacer des réglages illisibles lors d’un enregistrement
            self._avertir(str(erreur))
            reglages = ReglagesMaillage.pour_geometrie(self.geometrie, {})
        self._migration_tailles = bool(self.modele and "taille" in self.modele.maillage
                                      and "par_piece" not in self.modele.maillage)
        self._parametres_pieces = reglages.par_piece
        self._piece_active = next((t for t in sorted(self._parametres_pieces) if t > 0), None)
        self._courante = self._fiche_active()
        self._remplissage = True
        if self._piece_active is not None:
            self._charger_piece(self._piece_active)
        self._raffinements = [dict(r) for r in reglages.raffinements]
        self._balayages = [dict(b) for b in reglages.en_dict()["balayages"]]      # GG16, GG17
        self._liaisons = [dict(l) for l in reglages.liaisons]
        mini, maxi = self.geometrie.boite()
        self.champ_jeu.setValue(round(float(((maxi - mini) ** 2).sum() ** 0.5) * 1e-3, 4))
        for champ in (self.champ_taille, self.champ_taille_min, self.champ_taille_raffinement,
                      self.champ_taille_balayage, self.champ_jeu):
            champ.setSuffix(f" {self.geometrie.unite}" if self.geometrie.unite else "")
        self._remplissage = False
        if self._migration_tailles:
            self._marquer_modifie()  # rendre la migration enregistrable, sans écrire sur disque


    def _fiche_active(self):
        return (PIECE, self._piece_active) if self._piece_active is not None else (RESULTAT, 0)

    def _charger_piece(self, tag):
        self._piece_active = tag
        v = self._parametres_pieces[tag]
        self.titre_piece.setText(tr("MAILLAGE · {piece}").format(piece=self.geometrie.pieces[tag].nom))
        self.champ_taille.setValue(v["taille"])
        self.champ_taille_min.setValue(v["taille_min"])
        self.choix_ordre.setCurrentIndex(self.choix_ordre.findData(v["ordre"]))
        self.champ_finesse.setValue(v["finesse"])

    def _modifier_piece(self, *_):
        if self._remplissage or self._piece_active is None or self._courante != (PIECE, self._piece_active):
            return
        self._parametres_pieces[self._piece_active] = dict(
            taille=self.champ_taille.value(), taille_min=self.champ_taille_min.value(),
            ordre=self.choix_ordre.currentData(), finesse=self.champ_finesse.value())
        self._reglage_change()

    def reglages(self):
        """Réglages affichés (ReglagesMaillage)."""
        from mailleur.hub_maillage_cao import ReglagesMaillage
        return ReglagesMaillage(par_piece={t: dict(v) for t, v in self._parametres_pieces.items()},
                                raffinements=[dict(r) for r in self._raffinements],
                                balayages=[{k: v for k, v in b.items() if not k.startswith("_")}
                                           for b in self._balayages],
                                liaisons=[dict(l) for l in self._liaisons])

    @groupe
    def _reglage_change(self, *_args) -> None:
        if self._remplissage or self.modele is None:
            return
        self.modele.maillage = self.reglages().en_dict()
        self._marquer_modifie()
        self._remplir_arbre_maillage()
        self._maj_modele()

    # --- arbre Maillage (GG19, GG20) ---------------------------------------------------

    @groupe
    def _onglet_arbre_change(self, index: int) -> None:
        self.poser_bandeau(())
        if index == 0:
            self.fiches.setCurrentIndex(FICHE_GEOMETRIE)
        elif index == 1:
            self._poser_fiche(self._courante)
        elif index == 2:
            self.branche_modele.poser_fiche()                         # GG21
        elif index == 3:
            self.atelier_calcul.charger()
        self.branche_modele.maj_bandeau()                             # GG28

    @staticmethod
    def _liaison_perdue(liaison):
        return any(liaison[cote].get("perdue", False) for cote in ("a", "b"))

    def _libelle_liaison(self, i: int) -> str:
        """« Collée 2 · Plaque / Bride » : rang parmi les liaisons du même genre."""
        liaison = self._liaisons[i]
        rang = sum(1 for l in self._liaisons[:i + 1] if l["genre"] == liaison["genre"])
        pieces = []
        for cote in ("a", "b"):
            face = self.geometrie.faces.get(int(liaison[cote]["face"])) if self.geometrie and not liaison[cote].get("perdue") else None
            tags = face.pieces if face is not None else []
            pieces.append(self.geometrie.pieces[tags[0]].nom if tags and tags[0] in self.geometrie.pieces
                          else tr("face {face}").format(face=liaison[cote]["face"]))
        genre = tr("Collée {rang}") if liaison["genre"] == "collee" else tr("Contact {rang}")
        return genre.format(rang=rang) + " · " + " / ".join(pieces)

    def _remplir_arbre_maillage(self) -> None:
        """Arbre de l'onglet Maillage : une ligne par réglage (GG19)."""
        if self.geometrie is None:
            return
        a = self.arbre_maillage
        a.blockSignals(True)
        etat_affiche = etat_arbre(a)
        a.clear()
        self._lignes_maillage = {}

        def ligne(parent, textes, cle, active=True):
            item = QTreeWidgetItem(list(textes))
            item.setData(0, ROLE, cle)
            item.setToolTip(0, textes[0])                      # texte entier, même si la colonne le coupe
            if not active:                                     # GG20 : ligne désactivée, grisée et barrée
                police = item.font(0)
                police.setStrikeOut(True)
                for colonne in (0, 1):
                    item.setFont(colonne, police)
                    item.setForeground(colonne, QColor(hub_theme.courant().texte_desactive))
            (parent.addChild if parent is not None else a.addTopLevelItem)(item)
            self._lignes_maillage[cle] = item
            return item

        balayees = {v for r in (self.maillage.rapport.values() if self.maillage else []) for v in r["balayes"]}
        branche = ligne(None, [tr("Pièces"), str(len(self.geometrie.pieces))], (BRANCHE, "pieces"))
        for tag in sorted(self.geometrie.pieces):
            genre = "" if self.maillage is None else (tr("hexas") if tag in balayees else tr("tétras"))
            v = self._parametres_pieces.get(tag)
            if v:
                ordre = tr("lin.") if v["ordre"] == 1 else tr("quad.")
                genre = f"{v['taille']:g} · {ordre}" + (f" · {genre}" if genre else "")
            item = ligne(branche, [self.geometrie.pieces[tag].nom, genre], (PIECE, tag))
            if tag in self.vue.pieces_cao:
                item.setIcon(0, _pastille(self.vue.couleur_piece(tag)))
        etat = "" if self.maillage is None else (tr("périmé") if self.maillage_perime() else tr("à jour"))
        branche = ligne(None, [tr("Raffinements et balayages"), etat], (BRANCHE, "reglages"))
        if etat:
            branche.setForeground(1, QColor(couleur_etat(self.maillage_perime())))
        for i, r in enumerate(self._raffinements):
            ligne(branche, ["◎ " + tr("Raffinement {rang} · {selection}").format(rang=i + 1, selection=r["selection"]),
                            f"{r['taille']:g}" if r["actif"] else tr("désactivé")], (RAFFINEMENT, i), r["actif"])
        for i, b in enumerate(self._balayages):
            if not b.get("actif", True):
                detail = tr("désactivée")
            else:
                detail = (tr("{n} couches").format(n=b["couches"]) if b.get("couches") else tr("auto"))
                if b["genre"] == "revolution" and b.get("complet"):
                    detail += " · 360°"
                if not b["faces"]:
                    detail = tr("sans face")
            if b.get("faces_perdues"):
                detail = tr("À réparer") if b.get("actif", True) else tr("désactivée") + " · " + tr("À réparer")
            icone = "⟳ " if b["genre"] == "revolution" else "▦ "
            ligne(branche, [icone + (b.get("nom") or str(i + 1)), detail], (BALAYAGE, i), b.get("actif", True))
        branche.setText(1, (branche.text(1) + " · " if branche.text(1) else "")
                        + str(len(self._raffinements) + len(self._balayages)))
        if len([p for p in self.geometrie.pieces if p]) >= 2 or self._liaisons:
            branche = ligne(None, [tr("Assemblage"), tr("{n} liaison(s)").format(n=len(self._liaisons))],
                            (BRANCHE, "assemblage"))
            for i, l in enumerate(self._liaisons):
                icone = "⊞ " if l["genre"] == "collee" else "⇄ "
                detail = tr("À réparer") if self._liaison_perdue(l) else ""
                if not l["actif"]:
                    detail = tr("désactivée") + (" · " + detail if detail else "")
                ligne(branche, [icone + self._libelle_liaison(i), detail], (LIAISON, i), l["actif"])
            liees = {tuple(sorted((int(l["a"]["face"]), int(l["b"]["face"])))) for l in self._liaisons if not self._liaison_perdue(l)}
            libres = [p for p in self._paires_affichees() if tuple(sorted(p[:2])) not in liees]
            ligne(branche, [tr("Paires détectées non liées"), str(len(libres))], (PAIRES, 0))
        branche = ligne(None, [tr("Résultat"), ""], (BRANCHE, "resultat"))
        if self.maillage is None:
            ligne(branche, [tr("Pas encore maillé"), ""], (RESULTAT, 0))
        else:
            resume = self.maillage.resume()
            alertes = len(resume["avertissements"]) + (1 if resume["mauvais"] else 0)
            ligne(branche, [tr("Maillage · {noeuds} nœuds").format(noeuds=resume["noeuds"]),
                            f"⚠ {alertes}" if alertes else ""], (RESULTAT, 0))
        if self._message_ecriture:
            ligne(branche, [self.chemin_maillage.name, tr("écrit")], (RESULTAT, 1))
        restaurer_arbre(a, etat_affiche)
        courante = self._lignes_maillage.get(self._courante)
        if courante is not None:
            courante.setSelected(True)
        a.blockSignals(False)

    @groupe
    def _ligne_maillage_choisie(self) -> None:
        items = self.arbre_maillage.selectedItems()
        if not items:
            return
        cle = items[0].data(0, ROLE)
        self._mode_axe = False
        if cle[0] == BRANCHE:                                   # une branche : sa fiche naturelle
            cle = {"reglages": (RESULTAT, 0), "pieces": (RESULTAT, 0), "assemblage": (PAIRES, 0),
                   "resultat": (RESULTAT, 0)}.get(cle[1], self._courante)
        self._courante = cle
        self._poser_fiche(cle)
        self._montrer_ligne(cle)

    def _poser_fiche(self, cle) -> None:
        """Montre et remplit la fiche de la ligne `cle` (GG19)."""
        genre, i = cle
        self._remplissage = True
        try:
            if genre == RAFFINEMENT and i < len(self._raffinements):
                r = self._raffinements[i]
                self.titre_raffinement.setText(tr("RAFFINEMENT {rang}").format(rang=i + 1))
                self.case_actif_raffinement.setChecked(r["actif"])
                self.choix_selection_raffinement.clear()
                noms = [s.nom for s in (self.modele.selections if self.modele else [])]
                if r["selection"] not in noms:
                    noms.append(r["selection"])                 # sélection disparue : montrée quand même
                self.choix_selection_raffinement.addItems(noms)
                self.choix_selection_raffinement.setCurrentText(r["selection"])
                self.champ_taille_raffinement.setValue(r["taille"])
                self.fiches.setCurrentIndex(FICHE_RAFFINEMENT)
            elif genre == BALAYAGE and i < len(self._balayages):
                b = self._balayages[i]
                revolution = b["genre"] == "revolution"
                self.titre_balayage.setText((tr("RÉVOLUTION") if revolution else tr("EXTRUSION")) + " · "
                                            + (b.get("nom") or str(i + 1)))
                self.champ_nom_balayage.setText(b.get("nom", ""))
                self.case_actif_balayage.setChecked(b.get("actif", True))
                self.champ_couches.setValue(int(b.get("couches", 0)))
                self.champ_taille_balayage.setValue(float(b.get("taille", 0.0)))
                self.case_revolution.setChecked(bool(b.get("complet")))
                self.groupe_revolution.setVisible(revolution)
                self.fiches.setCurrentIndex(FICHE_BALAYAGE)
                self._maj_fiche_balayage()
            elif genre == LIAISON and i < len(self._liaisons):
                l = self._liaisons[i]
                self.titre_liaison.setText(self._libelle_liaison(i).upper())
                self.case_actif_liaison.setChecked(l["actif"])
                self.choix_genre_liaison.setCurrentIndex(0 if l["genre"] == "collee" else 1)
                texte = tr("Faces {a} et {b}.").format(a=l["a"]["face"], b=l["b"]["face"])
                if self._liaison_perdue(l):
                    texte += "\n" + tr("Liaison à réparer : face non reconnue. Remplacez les faces, désactivez ou supprimez la liaison.")
                self.etiquette_liaison.setText(texte)
                self.bouton_reparer_liaison.setEnabled(self._peut_reparer_liaison())
                self.bouton_contact_liaison.setEnabled(l["genre"] == "contact" and not self._liaison_perdue(l))
                self.fiches.setCurrentIndex(FICHE_LIAISON)
            elif genre == PAIRES:
                self.fiches.setCurrentIndex(FICHE_PAIRES)
            elif genre == PIECE and i in self._parametres_pieces:
                self._charger_piece(i)
                self.fiches.setCurrentIndex(FICHE_PIECE)
            else:
                self.fiches.setCurrentIndex(FICHE_RESULTAT)
        finally:
            self._remplissage = False

    def _faces_de_ligne(self, cle) -> list[int]:
        genre, i = cle
        if genre == BALAYAGE and i < len(self._balayages):
            return [int(f["face"]) for f in self._balayages[i]["faces"]]
        if genre == RAFFINEMENT and i < len(self._raffinements) and self.modele is not None:
            selection = self.modele.selection(self._raffinements[i]["selection"])
            return selection.numeros() if selection is not None else []
        if genre == LIAISON and i < len(self._liaisons):
            return [int(self._liaisons[i][c]["face"]) for c in ("a", "b") if not self._liaisons[i][c].get("perdue")]
        if genre == PIECE and self.geometrie is not None and i in self.geometrie.pieces:
            return list(self.geometrie.pieces[i].faces)
        return []

    def _montrer_ligne(self, cle) -> None:
        """La ligne choisie est montrée dans la vue : ses faces choisies (GG19)."""
        faces = self._faces_de_ligne(cle)
        if faces or cle[0] in (BALAYAGE, RAFFINEMENT, LIAISON, PIECE):
            self.choisir_faces(faces)
            if cle[0] == LIAISON and len(faces) == 2:
                self.edition.roles({"A": [faces[0]], "B": [faces[1]]})
        arete = self._balayages[cle[1]].get("_arete") if cle[0] == BALAYAGE and cle[1] < len(self._balayages) else None
        self.vue.montrer_arete(arete)
        self.zone.rendre()

    def _montrer_ligne_courante(self) -> None:
        self._montrer_ligne(self._courante)

    def choisir_ligne(self, cle) -> bool:
        """Choisit la ligne `cle` de l'arbre Maillage (onglet Maillage mis devant)."""
        item = self._lignes_maillage.get(tuple(cle))
        if item is None:
            return False
        self.onglets_arbres.setCurrentIndex(1)
        self.arbre_maillage.clearSelection()
        item.setSelected(True)
        self.arbre_maillage.scrollToItem(item)
        return True

    # --- fiches (GG20) ------------------------------------------------------------------

    def _fiche_raffinement_changee(self, *_args) -> None:
        genre, i = self._courante
        if self._remplissage or genre != RAFFINEMENT or i >= len(self._raffinements):
            return
        self._raffinements[i] = {"selection": self.choix_selection_raffinement.currentText(),
                                 "taille": self.champ_taille_raffinement.value(),
                                 "actif": self.case_actif_raffinement.isChecked()}
        self._reglage_change()

    def _fiche_balayage_changee(self, *_args) -> None:
        genre, i = self._courante
        if self._remplissage or genre != BALAYAGE or i >= len(self._balayages):
            return
        b = self._balayages[i]
        nom = self.champ_nom_balayage.text().strip()
        if nom:
            b["nom"] = nom
        b["actif"] = self.case_actif_balayage.isChecked()
        b["couches"] = self.champ_couches.value()
        b["taille"] = self.champ_taille_balayage.value()
        b["complet"] = self.case_revolution.isChecked() if b["genre"] == "revolution" else False
        self._reglage_change()
        self._maj_fiche_balayage()

    def _fiche_liaison_changee(self, *_args) -> None:
        genre, i = self._courante
        if self._remplissage or genre != LIAISON or i >= len(self._liaisons):
            return
        self._liaisons[i]["actif"] = self.case_actif_liaison.isChecked()
        self._liaisons[i]["genre"] = self.choix_genre_liaison.currentData()
        self.bouton_contact_liaison.setEnabled(self._liaisons[i]["genre"] == "contact"
                                               and not self._liaison_perdue(self._liaisons[i]))
        self._reglage_change()
        self._remplir_paires()

    def contact_de_liaison(self) -> bool:
        """Nomme les deux faces d'une paire « contact » et en fait un contact (GD12).

        Une sélection qui contient exactement la même face est réutilisée."""
        from mailleur import hub_fichier_modele as fm
        genre, i = self._courante
        if self.modele is None or self.geometrie is None or genre != LIAISON or i >= len(self._liaisons):
            return False
        ligne = self._liaisons[i]
        if ligne["genre"] != "contact" or self._liaison_perdue(ligne):
            return False
        type_ = self.branche_modele.choisir_type(roles=2)       # GD13 ; avant toute création
        if type_ is None:
            return False
        noms = []
        for cote in ("a", "b"):
            face = int(ligne[cote]["face"])
            selection = next((s for s in self.modele.selections if s.numeros() == [face] and not s.points
                              and not s.pieces and not s.de_maillage() and not s.a_reparer()), None)
            if selection is None:
                selection = self.modele.ajouter_selection(self.modele.nom_libre(tr("Face de contact")),
                                                          [fm.face_retenue(self.geometrie, face, self.modele)])
            noms.append(selection.nom)
        self._apres_changement()
        self.onglets_arbres.setCurrentWidget(self.branche_modele.arbre)
        self.branche_modele.ajouter_contact(type_, selections=noms)
        return True

    def _peut_reparer_liaison(self) -> bool:
        genre, i = self._courante
        if (genre != LIAISON or not 0 <= i < len(self._liaisons)
                or self.geometrie is None or self._en_cours() or len(self.faces_choisies) != 2):
            return False
        a, b = self.faces_choisies
        pa, pb = (set(self.geometrie.faces[f].pieces) - {0} for f in (a, b))
        if not pa or not pb or pa & pb:
            return False
        cle = {a, b}
        return not any(j != i and not self._liaison_perdue(l)
                       and {int(l[c]["face"]) for c in ("a", "b")} == cle
                       for j, l in enumerate(self._liaisons))

    def reparer_liaison(self) -> bool:
        """Remplace les deux repères de la ligne, sans changer son genre ni son état."""
        if not self._peut_reparer_liaison():
            return False
        from mailleur.hub_fichier_modele import _en_dict
        ligne = self._liaisons[self._courante[1]]
        contacts = self._contacts_de_paire(ligne)
        nouvelles = self._faces_retenues()
        # Le côté A reste sur sa pièce, quel que soit l'ordre des clics : les rôles du contact en dépendent.
        def pieces(repere):
            face = self.geometrie.faces.get(int(repere["face"])) if not repere.get("perdue") else None
            return set(face.pieces) - {0} if face else set()
        neuves = [set(self.geometrie.faces[f.face].pieces) for f in nouvelles]
        if neuves[0] & pieces(ligne["b"]) or neuves[1] & pieces(ligne["a"]):
            nouvelles.reverse()
        ligne["a"], ligne["b"] = [_en_dict(f) for f in nouvelles]
        if contacts and self._confirmer_contacts([c for c, _ in contacts], ligne):
            for _, selections in contacts:
                for selection, face in zip(selections, nouvelles):
                    self.modele.remplacer_faces(selection, [face])
            self._apres_changement()
        self._reglage_change()
        self._remplir_paires()
        self._poser_fiche(self._courante)
        return True

    def _contacts_de_paire(self, ligne) -> list:
        """[(nom du contact, (sélection A, sélection B))] des contacts posés sur cette paire (GG14, GD12).

        Reconnus par leurs sélections : chacune ne contient que la face d'un
        côté, perdue ou non. Une sélection retouchée n'est donc pas concernée."""
        def une_face(s):
            faces = [*s.faces, *s.faces_perdues]
            if len(faces) != 1 or s.points or s.points_perdus or s.pieces or s.de_maillage():
                return None
            return int(faces[0].face)
        cotes = [int(ligne[c]["face"]) for c in ("a", "b")]
        rendu = []
        for c in self.branche_modele.definitions.contacts:
            citees = [self.modele.selection(n) for n in c.get("cibles", {}).values()]
            par_face = {une_face(s): s for s in citees if s is not None}
            if all(f in par_face for f in cotes):
                rendu.append((c["nom"], tuple(par_face[f] for f in cotes)))
        return rendu

    def _confirmer_contacts(self, noms, ligne) -> bool:
        """Question avant de changer des sélections déjà employées dans Modèle."""
        return QMessageBox.question(
            self, tr("Contact défini sur cette paire"),
            tr("{contacts} emploie les anciennes faces de cette paire. Remplacer aussi les faces de ses "
               "sélections ? Côté A : face {a}. Côté B : face {b}. Les autres réglages du contact sont conservés.").format(
                   contacts=", ".join(noms), a=ligne["a"]["face"], b=ligne["b"]["face"]),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes

    def _maj_fiche_balayage(self) -> None:
        """Faces, axe et état de la ligne de balayage courante (GG20)."""
        genre, i = self._courante
        if genre != BALAYAGE or i >= len(self._balayages):
            return
        b = self._balayages[i]
        if b["faces"]:
            lignes = []
            for f in b["faces"]:
                face = self.geometrie.faces.get(int(f["face"])) if self.geometrie else None
                pieces = ", ".join(self.geometrie.pieces[p].nom for p in (face.pieces if face else [])
                                   if p in self.geometrie.pieces)
                lignes.append(tr("Face {face} · {piece}").format(face=f["face"], piece=pieces or "?"))
            self.etiquette_faces_balayage.setText("\n".join(lignes))
        else:
            self.etiquette_faces_balayage.setText(tr("Aucune face : choisissez les faces de départ dans la vue, "
                                                     "puis « Prendre les faces choisies »."))
        if b.get("faces_perdues"):
            self.etiquette_faces_balayage.setText(self.etiquette_faces_balayage.text() + "\n" +
                tr("Anciennes faces non reconnues : {ids}.").format(ids=", ".join(str(f["face"]) for f in b["faces_perdues"])))
        self.bouton_prendre_faces.setEnabled(bool(self.faces_choisies) and not self._en_cours())
        if not self._mode_axe:
            self._maj_axe()
        nom = b.get("nom") or str(i + 1)
        if self.maillage is None:
            etat = tr("Pas encore maillé.")
        elif nom not in self.maillage.rapport:
            etat = tr("Pas dans le dernier maillage.")
        else:
            rapport = self.maillage.rapport[nom]
            noms = lambda tags: ", ".join(self.geometrie.pieces[t].nom if t in self.geometrie.pieces else str(t)
                                          for t in tags)
            lignes = []
            if rapport["balayes"]:
                lignes.append("✓ " + tr("En hexas : {pieces}").format(pieces=noms(rapport["balayes"])))
            if rapport["tetras"]:
                lignes.append("⚠ " + tr("Restées en tétraèdres (pas un balayage depuis ces faces) : {pieces}").format(
                    pieces=noms(rapport["tetras"])))
            if rapport["completes"]:
                lignes.append("✓ " + tr("Complétées sur 360° : {pieces}").format(pieces=noms(rapport["completes"])))
            etat = "\n".join(lignes) or tr("Aucune pièce touchée.")
        if self.maillage_perime():
            etat += "\n" + tr("Modifié depuis : le maillage est périmé.")
        self.etiquette_etat_balayage.setText(etat)

    # --- lignes : ajouter, dupliquer, désactiver, supprimer (GG20) ---------------------

    def _remplir_menu_ajouter(self) -> None:
        self.menu_ajouter.clear()
        self._actions_ajouter(self.menu_ajouter)

    def _actions_ajouter(self, menu: QMenu) -> None:
        pret = self.geometrie is not None and not self._en_cours()
        action = menu.addAction(tr("Raffinement sur une sélection nommée"), lambda: self.ajouter_raffinement())
        action.setEnabled(pret and bool(self.modele and self.modele.selections))
        action = menu.addAction(tr("Extrusion depuis les faces choisies"), lambda: self.ajouter_balayage("extrusion"))
        action.setEnabled(pret)
        action = menu.addAction(tr("Révolution depuis les faces choisies"), lambda: self.ajouter_balayage("revolution"))
        action.setEnabled(pret)
        if menu is self.menu_ajouter:                        # GG21 : « + Ajouter » sert aux arbres de construction
            menu.addSeparator()
            self.branche_modele.actions_ajouter(menu)
            menu.addSeparator()
            self.atelier_calcul.actions_ajouter(menu)

    def _menu_maillage(self, position) -> None:
        item = self.arbre_maillage.itemAt(position)
        cle = item.data(0, ROLE) if item is not None else (BRANCHE, "reglages")
        menu = QMenu(self.arbre_maillage)
        if cle[0] in (RAFFINEMENT, BALAYAGE, LIAISON):
            if cle[0] == BALAYAGE:
                menu.addAction(tr("Renommer"), lambda: self.renommer_ligne(cle))
            active = self._ligne(cle).get("actif", True)
            menu.addAction(tr("Désactiver") if active else tr("Activer"), lambda: self.basculer_actif(cle))
            if cle[0] != LIAISON:
                menu.addAction(tr("Dupliquer"), lambda: self.dupliquer_ligne(cle))
            menu.addAction(tr("Supprimer…"), lambda: self.demander_suppression_ligne(cle))
        else:
            self._actions_ajouter(menu)
        menu.exec(self.arbre_maillage.viewport().mapToGlobal(position))

    def _ligne(self, cle) -> dict:
        return {RAFFINEMENT: self._raffinements, BALAYAGE: self._balayages, LIAISON: self._liaisons}[cle[0]][cle[1]]

    def renommer_ligne(self, cle) -> bool:
        """F2 : met le curseur dans le nom de la fiche. Les raffinements et les
        liaisons portent le nom de leurs faces : rien à renommer."""
        if tuple(cle)[0] != BALAYAGE or not self.choisir_ligne(cle):
            return False
        self.champ_nom_balayage.setFocus()
        self.champ_nom_balayage.selectAll()
        return True

    def demander_suppression_ligne(self, cle) -> bool:
        """GG26 : supprime après confirmation."""
        if self._en_cours() or tuple(cle)[0] not in (RAFFINEMENT, BALAYAGE, LIAISON):
            return False
        item = self._lignes_maillage.get(tuple(cle))
        if item is None or not self.confirmer_suppression(item.toolTip(0)):
            return False
        self.supprimer_ligne(cle)
        return True

    @groupe
    def _apres_ligne(self, cle) -> None:
        """Après un ajout ou un changement de ligne : enregistré, arbre, ligne choisie."""
        self._courante = tuple(cle)
        self._reglage_change()
        self._remplir_paires()
        self.choisir_ligne(cle)

    def _taille_raffinement(self, selection):
        faces = set(selection.numeros())
        tailles = [self._parametres_pieces[tag]["taille"] for tag, piece in self.geometrie.pieces.items()
                   if tag > 0 and faces.intersection(piece.faces)]
        return max(.0001, min(tailles, default=1.) / 4)

    def ajouter_raffinement(self, selection: str | None = None, taille: float | None = None) -> bool:
        """Nouvelle ligne de raffinement sur `selection` (par défaut la
        sélection courante, sinon la première) ; taille = taille / 4 par défaut."""
        if self.modele is None or not self.modele.selections:
            return False
        if selection is None:
            selection = (self.selection_courante or self.modele.selections[0]).nom
        if self.modele.selection(selection) is None:
            return False
        self._raffinements.append({"selection": selection, "actif": True,
                                   "taille": float(taille if taille is not None else self._taille_raffinement(self.modele.selection(selection)))})
        self._apres_ligne((RAFFINEMENT, len(self._raffinements) - 1))
        return True

    def raffiner_selection(self, taille: float | None = None) -> bool:
        """Raffinement sur la sélection nommée courante, qui remplace celui
        qu'elle avait (GG15)."""
        selection = self.selection_courante
        if selection is None:
            return False
        if taille is None:
            taille, ok = QInputDialog.getDouble(
                self, tr("Raffiner la sélection"), tr("Taille sur « {nom} » :").format(nom=selection.nom),
                self._taille_raffinement(selection), 0.0001, 1e6, 4)
            if not ok:
                return False
        self._raffinements = [r for r in self._raffinements if r["selection"].lower() != selection.nom.lower()]
        return self.ajouter_raffinement(selection.nom, float(taille))

    def ajouter_balayage(self, genre: str) -> int | None:
        """Nouvelle ligne « extrusion » ou « révolution » depuis les faces
        choisies (peut être vide, à compléter). Rend son rang (GG20)."""
        from mailleur.hub_maillage_cao import NOMS_BALAYAGE, balayage
        if self.geometrie is None or genre not in NOMS_BALAYAGE:
            return None
        pris = {b.get("nom") for b in self._balayages}
        numero = 1
        while tr(NOMS_BALAYAGE[genre]).format(numero=numero) in pris:  # LG8-ok : marquer() dans le module
            numero += 1
        from mailleur.hub_fichier_modele import _en_dict
        faces = [_en_dict(f) for f in self._faces_retenues()]
        self._balayages.append(balayage(genre, faces, tr(NOMS_BALAYAGE[genre]).format(numero=numero)))  # LG8-ok
        self._apres_ligne((BALAYAGE, len(self._balayages) - 1))
        return len(self._balayages) - 1

    def prendre_faces_choisies(self) -> bool:
        """La ligne de balayage courante prend les faces choisies (GG20)."""
        genre, i = self._courante
        if genre != BALAYAGE or i >= len(self._balayages) or not self.faces_choisies:
            return False
        from mailleur.hub_fichier_modele import _en_dict
        self._balayages[i]["faces"] = [_en_dict(f) for f in self._faces_retenues()]
        self._balayages[i].pop("faces_perdues", None)
        self._reglage_change()
        self._maj_fiche_balayage()
        return True

    def basculer_actif(self, cle) -> bool:
        """Active ou désactive une ligne ; rend son nouvel état."""
        ligne = self._ligne(cle)
        ligne["actif"] = not ligne.get("actif", True)
        self._apres_ligne(cle)
        self._poser_fiche(tuple(cle))
        return ligne["actif"]

    def dupliquer_ligne(self, cle) -> tuple | None:
        """Copie d'une ligne de raffinement ou de balayage, DÉSACTIVÉE (une
        face ne peut être le départ que d'une ligne active, MC18)."""
        import copy
        if cle[0] == RAFFINEMENT:
            liste = self._raffinements
        elif cle[0] == BALAYAGE:
            liste = self._balayages
        else:
            return None
        copie = copy.deepcopy(liste[cle[1]])
        copie["actif"] = False
        if cle[0] == BALAYAGE:
            copie["nom"] = tr("{nom} (copie)").format(nom=copie.get("nom") or cle[1] + 1)
        liste.insert(cle[1] + 1, copie)
        nouvelle = (cle[0], cle[1] + 1)
        self._apres_ligne(nouvelle)
        return nouvelle

    def supprimer_ligne(self, cle) -> None:
        """Retire une ligne ; la fiche passe à la pièce active."""
        {RAFFINEMENT: self._raffinements, BALAYAGE: self._balayages, LIAISON: self._liaisons}[cle[0]].pop(cle[1])
        self._apres_ligne(self._fiche_active())

    # --- assemblage (GG18) --------------------------------------------------------------

    LIBELLES_LIAISON = {"collee": marquer("collée"), "contact": marquer("contact"), "": marquer("aucune")}

    def _paires_affichees(self) -> list[tuple[int, int, float | None]]:
        """Paires en vis-à-vis sous le jeu maxi, plus les liaisons posées (GG18)."""
        if self.geometrie is None:
            return []
        paires = [(a, b, j) for a, b, j in self.geometrie.paires_en_vis_a_vis(self.champ_jeu.value())]
        connues = {(a, b) for a, b, _j in paires}
        jeux = {(a, b): j for a, b, j in self.geometrie.vis_a_vis}
        for liaison in self._liaisons:
            if self._liaison_perdue(liaison):
                continue
            cle = tuple(sorted((int(liaison["a"]["face"]), int(liaison["b"]["face"]))))
            if cle not in connues:
                paires.append((cle[0], cle[1], jeux.get(cle)))
                connues.add(cle)
        return paires

    def genre_liaison(self, a: int, b: int) -> str:
        """« collee », « contact » ou « » pour la paire de faces (a, b)."""
        cle = tuple(sorted((int(a), int(b))))
        for liaison in self._liaisons:
            if not self._liaison_perdue(liaison) and tuple(sorted((int(liaison["a"]["face"]), int(liaison["b"]["face"])))) == cle:
                return liaison["genre"]
        return ""

    def _remplir_paires(self) -> None:
        if not hasattr(self, "liste_paires"):
            return
        self.liste_paires.blockSignals(True)
        self.liste_paires.clear()
        for a, b, jeu in self._paires_affichees():
            pieces = " / ".join(self.geometrie.pieces[p].nom for f in (a, b)
                                for p in self.geometrie.faces[f].pieces if p in self.geometrie.pieces)
            ligne = QTreeWidgetItem([f"{a} / {b}", pieces, "—" if jeu is None else f"{jeu:.4g}",
                                     tr(self.LIBELLES_LIAISON[self.genre_liaison(a, b)])])  # LG8-ok : marquer()
            ligne.setData(0, Qt.UserRole, (a, b))
            self.liste_paires.addTopLevelItem(ligne)
        self.liste_paires.blockSignals(False)
        for colonne in range(4):
            self.liste_paires.resizeColumnToContents(colonne)
        self._maj_assemblage()

    def _paires_choisies(self) -> None:
        faces = [f for ligne in self.liste_paires.selectedItems() for f in ligne.data(0, Qt.UserRole)]
        if faces:
            self.choisir_faces(faces)
        self._maj_assemblage()

    def _bouton_liaison(self) -> None:
        self.poser_liaison(self.sender().property("genre_liaison"))

    def poser_liaison(self, genre: str, paires=None) -> int:
        """Pose la liaison `genre` (« » = aucune) sur les paires données, ou
        sur les paires sélectionnées dans la liste (GG18). Rend le nombre de
        paires changées."""
        from mailleur import hub_fichier_modele as fm
        if paires is None:
            paires = [ligne.data(0, Qt.UserRole) for ligne in self.liste_paires.selectedItems()]
        if self.geometrie is None or not paires:
            return 0
        for a, b in paires:
            cle = tuple(sorted((int(a), int(b))))
            self._liaisons = [l for l in self._liaisons
                              if self._liaison_perdue(l) or tuple(sorted((int(l["a"]["face"]), int(l["b"]["face"])))) != cle]
            if genre:
                deux = [fm._en_dict(fm.face_retenue(self.geometrie, f, self.modele)) for f in cle]
                self._liaisons.append({"genre": genre, "a": deux[0], "b": deux[1], "actif": True})
        selection = {tuple(ligne.data(0, Qt.UserRole)) for ligne in self.liste_paires.selectedItems()}
        self._reglage_change()
        self._remplir_paires()
        for i in range(self.liste_paires.topLevelItemCount()):        # la sélection reste en place
            ligne = self.liste_paires.topLevelItem(i)
            ligne.setSelected(tuple(ligne.data(0, Qt.UserRole)) in selection)
        return len(paires)

    def _maj_assemblage(self) -> None:
        if not hasattr(self, "liste_paires"):
            return
        pret = self.geometrie is not None and not self._en_cours()
        choisies = bool(self.liste_paires.selectedItems())
        for bouton in self.boutons_liaison.values():
            bouton.setEnabled(pret and choisies)
        self.champ_jeu.setEnabled(pret)
        if self.geometrie is None:
            self.etiquette_assemblage.setText("")
            return
        if len([p for p in self.geometrie.pieces if p]) < 2:
            self.etiquette_assemblage.setText(tr("Une seule pièce : rien à relier."))
            return
        collees = sum(1 for l in self._liaisons if l["genre"] == "collee")
        contacts = sum(1 for l in self._liaisons if l["genre"] == "contact")
        lignes = [tr("{paires} paire(s) de faces en vis-à-vis ; {collees} collée(s), {contacts} contact(s).").format(
            paires=self.liste_paires.topLevelItemCount(), collees=collees, contacts=contacts)]
        lignes += ["⚠ " + t for t in self._chevauchements()]
        self.etiquette_assemblage.setText("\n".join(lignes))

    def _chevauchements(self) -> list[str]:
        if self.geometrie is None:
            return []
        return [tr("{a} et {b} se chevauchent ({volume:.4g} en commun) : corrigez la CAO.").format(
            a=self.geometrie.pieces[a].nom if a in self.geometrie.pieces else a,
            b=self.geometrie.pieces[b].nom if b in self.geometrie.pieces else b, volume=volume)
            for a, b, volume in self.geometrie.chevauchements]

    # --- axe de révolution (GG17) -------------------------------------------------------

    def _balayage_courant(self) -> dict | None:
        genre, i = self._courante
        return self._balayages[i] if genre == BALAYAGE and i < len(self._balayages) else None

    def armer_choix_axe(self) -> None:
        """Le prochain clic dans la vue choisit l'arête de l'axe de la ligne courante (GG17)."""
        if self._balayage_courant() is None:
            return
        self._mode_axe = True
        self.etiquette_axe.setText(tr("Cliquez tout près d'une arête droite (l'axe de révolution)…"))

    def choisir_axe(self, arete: int) -> bool:
        """L'arête `arete` devient l'axe de la ligne courante, si elle est droite (GG17)."""
        self._mode_axe = False
        ligne = self._balayage_courant()
        axe = self.geometrie.axe_d_arete(arete) if self.geometrie is not None and ligne is not None else None
        if axe is None:
            self._maj_axe(tr("⚠ L'arête {arete} n'est pas droite : elle ne peut pas servir d'axe.").format(arete=arete))
            return False
        ligne["axe"] = [axe[0].tolist(), axe[1].tolist()]
        ligne["_arete"] = int(arete)                     # montrée, pas gardée dans le modèle
        self.vue.montrer_arete(int(arete))
        self.zone.rendre()
        self._reglage_change()
        self._maj_axe()
        return True

    def axe_automatique(self) -> None:
        """Axe déduit des plans de coupe (GG17)."""
        self._mode_axe = False
        ligne = self._balayage_courant()
        if ligne is None:
            return
        ligne["axe"] = None
        ligne.pop("_arete", None)
        self.vue.montrer_arete(None)
        self.zone.rendre()
        self._reglage_change()
        self._maj_axe()

    def _maj_axe(self, message: str | None = None) -> None:
        ligne = self._balayage_courant()
        if message:
            self.etiquette_axe.setText(message)
        elif ligne is None:
            self.etiquette_axe.setText("")
        elif ligne.get("axe") is None:
            self.etiquette_axe.setText(tr("Axe : automatique (intersection des plans de coupe)."))
        elif ligne.get("_arete") is not None:
            self.etiquette_axe.setText(tr("Axe : arête {arete}.").format(arete=ligne["_arete"]))
        else:
            a, b = ligne["axe"]
            self.etiquette_axe.setText(tr("Axe : arête choisie ({a} → {b}).").format(
                a=", ".join(f"{v:.4g}" for v in a), b=", ".join(f"{v:.4g}" for v in b)))

    # --- maillage : lancer, recevoir, écrire (GG13, GG14) -------------------------------

    def _en_cours(self) -> bool:
        return self.tache_maillage is not None and self.tache_maillage.isRunning()

    def _signature(self) -> str:
        """Réglages, et faces des sélections qu'ils citent : ce dont dépend le
        maillage (GG14, révisé 1.7). Nommer une sélection après le maillage
        (pour une condition, une liaison) ne le rend plus périmé."""
        import json
        reglages = self.reglages()
        citees = {str(r.get("selection", "")).lower() for r in reglages.raffinements if isinstance(r, dict)}
        selections = [(s.nom, s.numeros(), s.a_reparer()) for s in (self.modele.selections if self.modele else [])
                      if s.nom.lower() in citees]
        return json.dumps([reglages.en_dict(), selections])

    def lancer_maillage(self) -> bool:
        """« Mailler » (GG13) : rend False si les réglages sont refusés."""
        from mailleur.hub_maillage_cao import ErreurMaillageCAO
        from mailleur.hub_fichier_modele import ErreurModele
        if self.geometrie is None or self._en_cours():
            return False
        reglages = self.reglages()
        noms = [s.nom for s in self.modele.selections] if self.modele else []
        try:
            if self.modele:
                self.modele.verifier_cao_chargee()
            reglages.valider(noms)
            if self.modele:
                problemes = self.modele.problemes_maillage(reglages)
                if problemes:
                    raise ErreurMaillageCAO("\n".join(problemes))
            donnees = reglages.pour_ouvrier({s.nom: s.numeros() for s in (self.modele.selections if self.modele else [])})
        except (ErreurMaillageCAO, ErreurModele, OSError) as erreur:
            self._dire_etat("⚠ " + str(erreur))
            return False
        # Vérification du second import OCC, dans le processus de maillage.
        if self.geometrie.empreinte_source:
            donnees["identites_volumes"] = {
                str(tag): p.signature_occ for tag, p in self.geometrie.pieces.items() if tag > 0}
            donnees["identites_faces"] = {str(tag): f.signature_occ for tag, f in self.geometrie.faces.items()}
        self._signature_lancee = self._signature()
        self.tache_maillage = TacheMaillage(self.chemin, donnees, self)
        self.tache_maillage.avancement.connect(self._dire_etat)
        self.tache_maillage.termine.connect(self._maillage_fini)
        self.tache_maillage.start()
        self._dire_etat(tr("Maillage en cours…"))
        self._maj_maillage()
        return True

    def _dire_etat(self, texte: str) -> None:
        """Avancement ou refus : dans la ligne d'état et la fiche Résultat."""
        self.etiquette_etat.setText(texte)
        self.etiquette_maillage.setText(texte)

    def arreter_maillage(self) -> None:
        """« Arrêter » (GG13)."""
        if self.tache_maillage is not None:
            self.tache_maillage.execution.arreter()

    def _maillage_fini(self, maillage, message: str) -> None:
        if maillage is None:
            self._maj_maillage()
            self._dire_etat("⚠ " + message)
            return
        self.recevoir_maillage(maillage, self._signature_lancee)

    @groupe
    def recevoir_maillage(self, maillage, signature: str | None = None) -> None:
        """Garde et montre un maillage (aussi appelé directement par les tests)."""
        self.maillage = maillage
        self._volumes_mailles = set(maillage.elements_pieces.tolist())
        self.noeuds_choisis, self.elements_choisis = [], []
        self.empreinte_maillage = maillage.empreinte()
        self._signature_maillage = signature or self._signature()
        self._message_ecriture = ""
        self.vue.effacer_symboles()
        self.vue.montrer_maillage(maillage if self.case_maillage.isChecked() else None)
        self.edition.mode()
        self._maj_faces()
        self.zone.rendre()
        self._remplir_arbre_maillage()
        self._maj_maillage()
        if self._courante[0] == BALAYAGE:
            self._maj_fiche_balayage()

    def _maillage_affiche(self, coche: bool) -> None:
        if not coche and self.mode_choix in ("elements", "noeuds"):
            self.choix_mode.setCurrentIndex(0)
        self.vue.montrer_maillage(self.maillage if coche else None)
        self.vue.mode_maillage(self.mode_choix in ("elements", "noeuds"))
        self.vue.montrer_entites(self.noeuds_choisis, self.elements_choisis)
        self.zone.rendre()

    def maillage_perime(self) -> bool:
        """Vrai si le maillage en mémoire ne correspond plus à l'affichage (GG14)."""
        return self.maillage is not None and self._signature_maillage != self._signature()

    def ecrire_inp(self, *_args, noms: dict | None = None) -> Path | None:
        """« Écrire le .inp » (GG14, MC6). Rend le chemin, ou None.
        `noms` (GG21) : rempli avec les noms Elset / Nset écrits (MC19)."""
        from mailleur import hub_maillage_cao as mc
        if self.maillage is None or self.maillage_perime():
            return None
        from mailleur.hub_fichier_modele import ErreurModele
        if self.modele is None:
            return None
        try:
            self.modele.verifier_cao_chargee()
        except (ErreurModele, OSError) as erreur:
            self._avertir(str(erreur))
            return None
        problemes = self.modele.problemes_identites() + self.modele.problemes_maillage(self.reglages())
        if problemes:
            self._avertir("\n".join(problemes))
            return None
        noms_pieces = {t: p.nom for t, p in self.geometrie.pieces.items()}
        # GG22, MC20 : faces, coordonnées des points, pièces entières.
        selections = [(s.nom, *s.cibles()) for s in self.modele.selections]
        try:
            for selection in self.modele.selections:
                if selection.a_reparer():
                    raise ValueError(selection.detail_reparation())
                selection.verifier_maillage(self.empreinte_maillage)
                _, vides, perdus = self.maillage.noeuds_de_selection(*selection.cibles())
                if vides or perdus:
                    raise ValueError(tr("Sélection incomplète dans le maillage « {nom} ».").format(nom=selection.nom))
            references, rigides = self.branche_modele.pour_inp(
                {s.nom.lower(): s.cibles() for s in self.modele.selections}, self.maillage)
        except (ErreurSimulHub, ValueError) as erreur:
            self._avertir(str(erreur))
            return None
        liaisons = [(l["genre"], int(l["a"]["face"]), int(l["b"]["face"]))
                    for l in self._liaisons if l["actif"]]                                        # MC16, MC18
        pieces_de_face = {t: f.pieces for t, f in self.geometrie.faces.items()}                      # MC17
        try:
            texte, remarques = mc.texte_inp(self.maillage, noms_pieces, selections, self.chemin.name,
                                            liaisons=liaisons, pieces_de_face=pieces_de_face, noms=noms,
                                            references=references, rigides=rigides)
            chemin = mc.ecrire_inp(self.chemin_maillage, texte)
        except (mc.ErreurMaillageCAO, OSError) as erreur:
            self._avertir(str(erreur))
            return None
        lignes = [tr("Maillage écrit : {fichier}").format(fichier=chemin.name)] + ["⚠ " + r for r in remarques]
        self._message_ecriture = "\n".join(lignes)
        self._remplir_arbre_maillage()
        self._maj_maillage()
        return chemin

    def _maj_maillage(self) -> None:
        """Boutons, fiche Résultat et ligne d'état (GG13, GG14, GG19)."""
        if not hasattr(self, "etiquette_etat"):
            return
        en_cours = self._en_cours()
        pret = self.geometrie is not None and not en_cours
        for champ in (self.champ_taille, self.champ_taille_min, self.choix_ordre, self.champ_finesse,
                      self.champ_couches, self.champ_taille_balayage, self.case_revolution,
                      self.bouton_axe, self.bouton_axe_auto, self.champ_nom_balayage, self.case_actif_balayage,
                      self.case_actif_raffinement, self.choix_selection_raffinement,
                      self.champ_taille_raffinement, self.case_actif_liaison, self.choix_genre_liaison,
                      self.bouton_ajouter, self.arbre_maillage):
            champ.setEnabled(pret)
        self._maj_assemblage()
        self.bouton_reparer_liaison.setEnabled(pret and self._peut_reparer_liaison())
        if self._courante[0] == BALAYAGE:
            self._maj_fiche_balayage()
        self.bouton_mailler.setEnabled(pret)
        self.bouton_mailler.setVisible(not en_cours)
        self.bouton_arreter_maillage.setVisible(en_cours)
        utilisable = pret and self.maillage is not None and not self.maillage_perime()
        self.bouton_inp.setEnabled(utilisable)
        for mode in ("noeuds", "elements"):                  # GG22
            self.choix_mode.activer(mode, utilisable, tr("Maillage à générer ou à actualiser."))
        if self.mode_choix in ("noeuds", "elements") and self.maillage is not None and not utilisable:
            self.choix_mode.setCurrentIndex(0)
        self.case_maillage.setEnabled(self.maillage is not None)
        self.edition.maj_commandes()
        if en_cours:
            return
        alertes = self._chevauchements()
        if self.geometrie is None:
            etat = ""
        elif self.maillage is None:
            etat = tr("Pas encore maillé : réglez les lignes de l'onglet Maillage, puis « Mailler ».")
            if getattr(self, "_migration_tailles", False):
                etat += "\n" + tr("Anciennes tailles générales remplacées par une taille automatique pour chaque pièce. Vérifiez les fiches avant de mailler.")
            self.etiquette_maillage.setText(etat)
        else:
            texte = texte_maillage(self.maillage.resume())
            if self.maillage_perime():
                texte += "\n" + tr("⚠ Réglages ou sélections changés depuis : maillage périmé, remaillez.")
                etat = tr("⚠ Maillage périmé : réglages changés depuis, remaillez.")
            else:
                resume = self.maillage.resume()
                etat = tr("Maillage à jour : {noeuds} nœuds, {elements} éléments {type}").format(**resume)
            message = self._message_ecriture
            self.etiquette_maillage.setText(texte + ("\n" + message if message else ""))
        self.etiquette_etat.setText("   ".join([etat] + ["⚠ " + a for a in alertes]))
        self.branche_modele._maj_starter()                   # GG21 : bouton « Générer les deux .rad »

    def _ecrire_starter(self) -> None:
        """Bouton de la barre (GG21)."""
        self.branche_modele.ecrire_starter()

    def peut_fermer(self) -> bool:
        """GG11 : vrai si l'onglet peut se fermer (enregistré, ou choix de l'utilisateur)."""
        tache = self.branche_modele.tache
        if tache is not None and tache.isRunning():
            self._dire_etat(tr("Attendez la fin de la génération avant de fermer."))
            return False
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
            tr("Le modèle de {fichier} a changé. Enregistrer le fichier modèle ?").format(
                fichier=self.chemin.name),
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Save)

    # --- souris (GG4) -------------------------------------------------------------------

    def _brancher_souris(self) -> None:
        interacteur = self.zone.fenetre.GetInteractor()
        if interacteur is None:
            return
        self.vue.style_souris(interacteur)                                   # VG14
        for evenement, geste in (("LeftButtonPressEvent", self._clic_appuye),
                                 ("LeftButtonReleaseEvent", self._clic_relache),
                                 ("RightButtonPressEvent", self.edition.appuyer),
                                 ("RightButtonReleaseEvent", self.edition.relacher),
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
        avec Ctrl). Dans le vide : vide la sélection, sauf avec Ctrl (GG4).
        Rend le numéro choisi, ou None."""
        if self._mode_axe:                                                   # GG17
            arete = self.vue.arete_sous(x, y)
            if arete is not None:
                self.choisir_axe(arete)
            return None
        if self.mode_choix in ("noeuds", "elements"):
            touche = self.vue.entite_sous(x, y, self.mode_choix == "noeuds")
            if touche is None and not ajouter and self.vue.entite_sous(x, y, False) is None:
                self.vider_choix()                           # un nœud trop loin du clic n'est pas du vide
            if touche is not None:
                try:
                    self.choisir_entites(self.mode_choix, [touche[0]], ajouter)
                except ValueError as exc:
                    self.edition.legende.setText(str(exc))
                    return None
                return touche[0]
            return None
        if self.mode_choix == "points":                                      # GG22
            sommet = self.vue.sommet_sous(x, y)
            if sommet is not None:
                self.choisir_points([sommet], ajouter=ajouter)
            elif not ajouter and self.vue.face_sous(x, y) is None:
                self.vider_choix()
            return sommet
        touche = self.vue.face_sous(x, y)
        if touche is None:
            if not ajouter:
                self.vider_choix()
            return None
        if self.mode_choix == "pieces":                                      # GG22
            self.choisir_pieces([touche["piece"]], ajouter=ajouter)
            return touche["piece"]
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
        if self.mode_choix in ("noeuds", "elements"):
            return
        x, y = self._survol_en_attente
        touche = self.vue.face_sous(x, y)
        if self.vue.montrer_survol(touche["face"] if touche else None):      # même face : rien à redessiner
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
        tache = self.branche_modele.tache                   # GG21 : export natif
        if tache is not None and tache.isRunning():
            tache.wait()
        self.vue.fermer_repere()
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
        lignes.append(tr("Recalage du modèle CAO :"))
        for selection, avant, apres in recalage.renumerotees:
            lignes.append(tr("{selection} : face {avant} devenue face {apres}").format(
                selection=selection, avant=avant, apres=apres))
        for selection, face in recalage.perdues:
            lignes.append(tr("⚠ {selection} : face {face} introuvable, retirée").format(
                selection=selection, face=face))
        lignes += recalage.remarques                                   # MF13 : points et pièces
    lignes += ["⚠ " + p for p in onglet.modele.problemes_identites() + onglet.modele.problemes_maillage()]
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
