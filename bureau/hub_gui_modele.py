# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_modele.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 2.5 (2026-12-27, catalogue documentaire) ; 2.4 (2026-12-22, demande de Louis : page sans titre) ; 2.3 (2026-12-21 : libération du trièdre) ; 2.2 (2026-12-20, accès permanent aux bibliothèques) ; 2.1 (2026-12-19 : règle du .inp du mailleur passée à l'onglet CAO, GM19, lot M3) ; 2.0 (2026-12-19 : fichier modèle SimulHub .shm ouvert dans la page, GM19, lot M2 du chantier mailleur) ; 1.9 (2026-12-19 : chantier mailleur, lot M1 — un fichier CAO
          s'ouvre dans un onglet de géométrie, GM18) ;
          1.8 (2026-12-19 : lot M0 du chantier mailleur, mode « face
          entière » avec angle limite, GM17) ;
          1.7 (2026-12-19 : lot 7, sélection à la souris : nœuds au cadre,
          faces au clic, groupe, surface et conditions, GM16) ;
          1.6 (2026-12-19 : lot 7, blocage et vitesse initiale, GM15) ;
          1.5 (2026-12-19 : agencement façon PrePoMax, arbre par type,
          fiche de l'élément choisi, modifications en bas, GM14) ;
          1.4 (2026-12-19 : bibliothèques de matériaux et de contacts
          modifiables depuis la page, GM13) ;
          1.3 (2026-12-18 : lot 6c, contacts de la pièce et contact de la
          bibliothèque, GM12) ; 1.2 (2026-12-18 : lot 6b, matériau de la
          bibliothèque, GM11) ;
          1.1 (2026-12-18 : lot 6a, changer le matériau ou la propriété
          d'une pièce d'un starter .rad, GM7–GM10) ; 1.0 (2026-12-17 : lot 5
          de la vue 3D, « voir le modèle » ; page Modèle séparée de la Vue 3D)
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
GM2 La VUE est en lecture seule (MO1 de hub_modele) ; la capture PNG passe
    par hub_actions.ecrire_fichier_neuf, comme dans l'onglet des résultats
    (U11). (1.1) Seul le panneau d'édition (GM7) écrit, et seulement le
    starter .rad ouvert, par radcoeur.rad_edition.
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
    avec un message qui nomme la page Vue 3D. C'est la page qui reçoit
    l'édition du modèle (lots 6 et 7).
GM7 (1.1, lot 6a) ÉDITION D'UN .rad SEULEMENT. Un onglet .rad porte le
    panneau PanneauEdition : copie de travail, pièce (matériau, propriété
    choisis parmi les cartes du fichier principal), modifications en
    attente. Un .inp (écrit par PrePoMax) n'a pas ce panneau. Toute la
    logique est dans radcoeur.rad_edition (ED1–ED7) : ici, rien que des
    listes et des boutons (GM1).
GM8 RIEN N'EST ÉCRIT SANS APERÇU NI CONFIRMATION. Les changements
    s'accumulent ; « Enregistrer… » montre les lignes avant / après et
    demande confirmation (bouton par défaut : Annuler).
GM9 FICHIER CHANGÉ AILLEURS : refus (ED4), puis proposition de recharger ;
    recharger relit le fichier et abandonne la liste d'attente.
GM10 COPIE DE TRAVAIL ET ORIGINAL (choix de Louis du 2026-12-18) : l'état
    (etat_copie de rad_edition) est toujours affiché ; « Reprendre
    l'original… » n'apparaît que si la copie diffère de l'original, et
    demande confirmation.
GM11 (1.2, lot 6b) MATÉRIAU DE LA BIBLIOTHÈQUE. « Matériau de la
    bibliothèque… » ouvre la boîte de hub_gui_materiau ; le résultat est un
    AJOUT en attente (rad_edition.AjoutMateriau), suivi, si demandé, du
    changement de matériau de la pièce. Retirer l'ajout retire ce changement
    (rad_edition.retirer). Le catalogue est lu à la première ouverture de
    la boîte, pas avant (lecture des .cfg), par radcoeur.rad_ressources,
    puis gardé ; la bibliothèque est relue à chaque ouverture (RS4). S'ils
    manquent, le motif est affiché dans le panneau.
GM12 (1.3, lot 6c) CONTACTS. Section « CONTACTS » : les /SURF, /GRNOD et
    /INTER du fichier qui citent la pièce désignée (rad_edition.
    contacts_de_piece, lecture simple ED12, dite dans une note) ; « Contact
    de la bibliothèque… » ouvre la boîte de hub_gui_contact, dont le
    résultat est un AJOUT en attente (rad_edition.AjoutContact), retiré
    comme les autres. Mêmes ressources que GM11.
GM13 (1.4) BIBLIOTHÈQUES MODIFIABLES (demande de Louis, 2026-12-19 ; choix
    « éditeurs partagés (déplacés) »). Section « BIBLIOTHÈQUES » :
    « Matériaux… » et « Contacts… » ouvrent LES MÊMES éditeurs que RadEdit
    Legacy (bureau/hub_bib_materiaux, hub_bib_contacts). Ils écrivent
    rad_materiaux.json / rad_contacts.json de l'utilisateur, JAMAIS le .rad
    (pas une exception de plus à la lecture seule). Ils lisent les
    ressources par l'adaptateur AtelierModele (BL1, BK8). Ils restent
    utilisables bibliothèque vide et sans catalogue CFG (RS6). Après
    fermeture, les ressources sont relues (RS4) : un matériau créé est
    aussitôt proposé par « Matériau de la bibliothèque… ».
GM20 La page Modèle donne accès aux bibliothèques même sans fichier ouvert.
    Les fiches CAO actualisent leurs listes sans modifier les affectations.
GM14 (1.5) AGENCEMENT FAÇON PREPOMAX (demande de Louis, 2026-12-19 ; maquette
    page_modele/maquettes/page_modele_v2_*.png validée ; arbre à GAUCHE,
    choix sur carte). À gauche, un arbre PAR TYPE avec filtre : Pièces et
    Groupes de nœuds (du maillage), puis les rubriques de rad_edition.classer
    (ED13 : surfaces, matériaux, propriétés, contacts, conditions aux
    limites et initiales, liaisons, fonctions, sorties, autres) et les
    Bibliothèques (double-clic = éditeur, GM13). À droite, UNE fiche : celle
    de l'élément choisi (pièce : sélection et panneau d'édition ; carte : ses
    lignes en lecture seule et les pièces qui l'utilisent ; rien : résumé du
    modèle). Le clic droit propose les actions du type (`actions_menu`). Les
    modifications en attente, la copie de travail et « Enregistrer… » sont
    EN BAS, toujours visibles (PanneauEdition.zone_attente). Les ajouts de
    bibliothèque montent dans la barre d'outils. Un clic dans la vue choisit
    la pièce dans l'arbre. Un .inp n'a que pièces et groupes.
GM15 (1.6, lot 7) CONDITIONS. « + Condition » (barre d'outils) et le clic
    droit sur une pièce, un groupe de nœuds ou les rubriques Conditions
    ouvrent la boîte de hub_gui_condition (BD1–BD3) : blocage (/BCS) ou
    vitesse initiale (/INIVEL/TRA), sur des pièces ou un groupe existant.
    Le résultat est un AJOUT en attente (rad_edition.AjoutCondition, ED14),
    retiré et enregistré comme les autres. Aucune ressource n'est chargée
    (pas de catalogue : formats ED15).
GM16 (1.7, lot 7) SÉLECTION À LA SOURIS. La liste « Clic » de la barre
    d'outils choisit ce que fait la souris dans la vue :
      - « désigner » : comme avant (GM4, case « Désigner au clic ») ;
      - « nœuds au cadre » : le glisser du bouton gauche trace un cadre
        (vtkInteractorStyleRubberBand3D) ; les nœuds dedans s'AJOUTENT à la
        sélection, Ctrl retire (MO7 : le cadre traverse le modèle). Tourner :
        bouton droit ; déplacer : bouton du milieu ; zoom : molette ;
      - « faces au clic » : un clic sans glisser ajoute la face extérieure
        touchée, ou la retire si elle était déjà prise (MO8).
    La sélection (`choix_noeuds`, `choix_faces`) est REPÉRÉE dans la vue
    (MO10) et résumée dans la section « SÉLECTION À LA SOURIS », toujours
    visible quand elle n'est pas vide ou que le mode n'est pas « désigner ».
    Ses boutons composent, par rad_edition (ED17–ED19), un /GRNOD/NODE, un
    /SURF/SEG (faces seulement), un /BCS ou un /INIVEL sur ses nœuds (nœuds
    choisis + nœuds des faces) : des AJOUTS en attente comme les autres,
    rien n'est écrit avant « Enregistrer… ». Un .inp montre la sélection
    mais n'a pas ces boutons (GM7). La sélection survit à un enregistrement
    (mêmes numéros de nœuds) ; « Vider » l'efface.
GM17 (1.8, lot M0 du chantier mailleur) FACE ENTIÈRE. Quatrième mode de la
    souris, « Clic : choisir une face entière » : un clic prend la face
    touchée ET toutes celles qui la continuent sans arête plus vive que
    l'angle limite (MO11 de hub_modele, FA4–FA5 de hub_faces) : une face
    plane, un trou, un congé tangent. Si la face touchée était déjà prise,
    le clic RETIRE tout l'ensemble trouvé. L'angle limite se règle dans la
    barre d'outils (visible dans ce mode seulement), 30° par défaut ; il
    s'applique aux clics suivants. Les faces trouvées vont dans
    `choix_faces`, comme celles du mode « faces au clic » : mêmes boutons
    (/GRNOD, /SURF, conditions), même repérage. Limite dite dans la bulle :
    la sélection porte sur les faces du MAILLAGE, elle ne survit pas à un
    remaillage (ce sera le rôle des sélections géométriques, lot M2).
GM18 (1.9, lot M1 du chantier mailleur) CAO. La page accepte aussi les
    fichiers CAO (.step, .stp, .iges, .igs, .brep : EXTENSIONS_MODELE de
    hub_gui_vue3d) : `_creer_onglet` crée alors un OngletGeometrie
    (bureau/hub_gui_geometrie, GG1–GG7) au lieu d'un OngletModele. La
    lecture par Gmsh se fait en tâche de fond, dans l'onglet ; une erreur
    (Gmsh absent) s'y affiche, la page ne refuse pas le fichier.
GM19 (2.0, lot M2) FICHIER MODÈLE SIMULHUB. Chaque onglet CAO reçoit le
    chemin de son fichier modèle par `regle_modele` (posée par hub_gui :
    chemin_modele_simulhub de hub_core, I25 ; à côté de la CAO par défaut).
    Ouvrir un fichier modèle (.shm) ouvre l'onglet de SA CAO avec ce fichier
    modèle ; un onglet déjà ouvert sur la CAO est montré tel quel. Un fichier
    modèle illisible est refusé avec son motif. (2.1) De même `regle_maillage`
    donne le .inp du mailleur (chemin_maillage_simulhub, I25).
================================================================================
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontDatabase, QIcon, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QMenu,
    QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSplitter, QToolButton, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget,
)

from bureau import hub_theme
from bureau.hub_gui_vue3d import VUES, PageVue3D, ZoneRendu, est_modele, zone_rendu_vtk
from coeur.hub_actions import ErreurAction, ecrire_fichier_neuf
from coeur.hub_core import ErreurSimulHub
from coeur.hub_langue import marquer, tr

__version__ = "2.5"

# Textes de la page (GM6), traduits à l'affichage (LG8 de hub_langue).
BULLE_OUVRIR = marquer("Ouvrir un modèle .rad (starter) ou .inp, une géométrie CAO "
                       "(STEP, IGES, BREP) ou un fichier modèle SimulHub (.shm), dans un nouveau sous-onglet.")
AIDE_VIDE = marquer("Aucun modèle ouvert. Depuis une étude : clic droit sur un starter "
                    "(_0000.rad), un .inp ou une CAO (.step), « Ouvrir avec… > Vue 3D SimulHub », ou "
                    "« Ouvrir un fichier… ».")
TITRE_DIALOGUE = marquer("Ouvrir un modèle")
FILTRE = marquer("Modèles et CAO (*.rad *.inp *.step *.stp *.iges *.igs *.brep *.shm)")
MESSAGE_MAUVAISE_PAGE = marquer("{fichier} n'est pas un modèle (.rad, .inp) ni une CAO : "
                                "un résultat s'ouvre dans la page Vue 3D.")

# Rôle des lignes de l'arbre (données attachées à la colonne 0).
ROLE = Qt.UserRole
PIECE, GROUPE = "piece", "groupe"
CARTE, RUBRIQUE, BIBLIOTHEQUE = "carte", "rubrique", "bibliotheque"     # GM14

# Titres des rubriques de l'arbre (GM14), clés de rad_edition.RUBRIQUES.
TITRES_RUBRIQUES = {
    "surfaces": marquer("Surfaces"),
    "materiaux": marquer("Matériaux"),
    "proprietes": marquer("Propriétés"),
    "contacts": marquer("Contacts"),
    "conditions_limites": marquer("Conditions aux limites"),
    "conditions_initiales": marquer("Conditions initiales"),
    "liaisons": marquer("Liaisons et corps rigides"),
    "fonctions": marquer("Fonctions"),
    "sorties": marquer("Sorties (TH, ANIM)"),
    "autres": marquer("Autres cartes"),
}
TITRES_BIBLIOTHEQUES = {"materiaux": marquer("Matériaux"), "contacts": marquer("Contacts")}

# Modes de la souris dans la vue (GM16) : clé, libellé de la liste.
DESIGNER, NOEUDS, FACES, ENTIERES = "designer", "noeuds", "faces", "entieres"
MODES_SOURIS = (
    (DESIGNER, marquer("Clic : désigner une pièce")),
    (NOEUDS, marquer("Cadre : choisir des nœuds")),
    (FACES, marquer("Clic : choisir des faces")),
    (ENTIERES, marquer("Clic : choisir une face entière")),        # GM17
)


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
        try:
            self.vue.ouvrir(self.chemin)
        except Exception:
            self.vue.fermer_repere()
            self.zone.fermer()
            raise  # L'erreur de lecture remonte à la page.
        self._appui: tuple[int, int] | None = None
        self.mode = DESIGNER                                 # GM16
        self.choix_noeuds: set[int] = set()
        self.choix_faces: dict[frozenset, tuple[int, ...]] = {}
        self._style_normal = None
        self._style_cadre = None
        self._construire()
        self._remplir()
        self._brancher_clic()
        self.actualiser()

    # --- construction --------------------------------------------------------

    def _construire(self) -> None:
        """Agencement GM14 (maquette validée par Louis le 2026-12-19) :
        barre d'outils ; arbre par type | vue | fiche ; modifications en bas."""
        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(0, 6, 0, 0)
        # GM7 : le panneau d'édition, pour un starter .rad seulement.
        self.edition: PanneauEdition | None = None
        if self.chemin.suffix.lower() == ".rad":
            self.edition = PanneauEdition(self.chemin, self.recharger)

        barre = QHBoxLayout()
        if self.edition is not None:
            for libelle, action in ((tr("+ Matériau de la bibliothèque…"),
                                     lambda: self.edition.ouvrir_bibliotheque()),
                                    (tr("+ Contact de la bibliothèque…"),
                                     lambda: self.edition.ouvrir_contacts())):
                bouton = QPushButton(libelle)
                bouton.clicked.connect(action)
                barre.addWidget(bouton)
            self.bouton_condition = QToolButton()
            self.bouton_condition.setText(tr("+ Condition"))
            self.bouton_condition.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(self.bouton_condition)
            menu.addAction(tr("Blocage (/BCS)…"), lambda: self.edition.ouvrir_condition("BCS"))
            menu.addAction(tr("Vitesse initiale (/INIVEL)…"),
                           lambda: self.edition.ouvrir_condition("INIVEL"))
            self.bouton_condition.setMenu(menu)
            barre.addWidget(self.bouton_condition)
            self.bouton_detonation = QToolButton()
            self.bouton_detonation.setText(tr("+ Détonation"))
            self.bouton_detonation.setPopupMode(QToolButton.InstantPopup)
            menu_det = QMenu(self.bouton_detonation)
            menu_det.addAction(tr("Détonation ponctuelle (/DFS/DETPOINT)…"),
                               lambda: self.edition.ouvrir_detonation("DETPOINT"))
            menu_det.addAction(tr("Détonation plane (/DFS/DETPLAN)…"),
                               lambda: self.edition.ouvrir_detonation("DETPLAN"))
            self.bouton_detonation.setMenu(menu_det)
            barre.addWidget(self.bouton_detonation)
            self.bouton_bibliotheques = QToolButton()
            self.bouton_bibliotheques.setText(tr("Bibliothèques"))
            self.bouton_bibliotheques.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(self.bouton_bibliotheques)
            menu.addAction(tr("Matériaux…"), lambda: self.edition.gerer_materiaux())
            menu.addAction(tr("Contacts…"), lambda: self.edition.gerer_contacts())
            menu.addAction(tr("Cartes préremplies…"), lambda: ouvrir_catalogue(self))
            self.bouton_bibliotheques.setMenu(menu)
            barre.addWidget(self.bouton_bibliotheques)
        barre.addStretch(1)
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
        self.liste_modes = QComboBox()                       # GM16
        for cle, libelle in MODES_SOURIS:
            self.liste_modes.addItem(tr(libelle), cle)  # LG8-ok : marquer() dans MODES_SOURIS
        self.liste_modes.setToolTip(tr("Ce que fait la souris dans la vue. En mode cadre : "
                                       "glisser = cadre (Ctrl retire), bouton droit = tourner, "
                                       "milieu = déplacer, molette = zoom."))
        self.liste_modes.currentIndexChanged.connect(
            lambda _rang: self.regler_mode(self.liste_modes.currentData()))
        barre.addWidget(self.liste_modes)
        from vue3d.hub_faces import ANGLE_PAR_DEFAUT          # GM17 (sans VTK)
        self.champ_angle = QDoubleSpinBox()
        self.champ_angle.setRange(1.0, 89.0)
        self.champ_angle.setDecimals(0)
        self.champ_angle.setSingleStep(5.0)
        self.champ_angle.setValue(ANGLE_PAR_DEFAUT)
        self.champ_angle.setSuffix(" °")
        self.champ_angle.setPrefix(tr("Angle limite : "))
        self.champ_angle.setToolTip(tr("Une face entière s'arrête aux arêtes plus vives que cet angle "
                                       "entre faces voisines. Plus petit : s'arrête plus tôt (un trou "
                                       "grossièrement maillé peut être coupé) ; plus grand : passe "
                                       "des arêtes arrondies. La sélection porte sur les faces du "
                                       "maillage : elle ne suit pas un remaillage."))
        self.champ_angle.setVisible(False)
        barre.addWidget(self.champ_angle)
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
        gauche = QWidget()
        disposition_gauche = QVBoxLayout(gauche)
        disposition_gauche.setContentsMargins(0, 0, 0, 0)
        self.filtre = QLineEdit()
        self.filtre.setPlaceholderText(tr("Filtrer l'arbre…"))
        self.filtre.setClearButtonEnabled(True)
        self.filtre.textChanged.connect(self.filtrer)
        disposition_gauche.addWidget(self.filtre)
        self.arbre = QTreeWidget()
        self.arbre.setHeaderLabels([tr("Modèle"), tr("Nombre")])
        entete = self.arbre.header()
        entete.setStretchLastSection(False)
        entete.setSectionResizeMode(0, QHeaderView.Stretch)
        entete.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.arbre.setContextMenuPolicy(Qt.CustomContextMenu)
        self.arbre.customContextMenuRequested.connect(self._menu_arbre)
        self.arbre.itemChanged.connect(self._ligne_cochee)
        self.arbre.currentItemChanged.connect(self._ligne_choisie)
        self.arbre.itemDoubleClicked.connect(self._double_clic)
        disposition_gauche.addWidget(self.arbre)
        separateur.addWidget(gauche)
        separateur.addWidget(self.zone.widget)

        # --- fiche (droite) : une section visible à la fois (GM14) -------------
        panneau = QWidget()
        disposition = QVBoxLayout(panneau)
        self.section_modele = QWidget()
        bloc = QVBoxLayout(self.section_modele)
        bloc.setContentsMargins(0, 0, 0, 0)
        titre_modele = QLabel(tr("MODÈLE"))
        titre_modele.setProperty("role", "surtitre")
        bloc.addWidget(titre_modele)
        self.etiquette_modele = QLabel()
        self.etiquette_modele.setWordWrap(True)
        self.etiquette_modele.setTextInteractionFlags(Qt.TextSelectableByMouse)
        bloc.addWidget(self.etiquette_modele)
        disposition.addWidget(self.section_modele)

        self.section_selection = QWidget()
        bloc = QVBoxLayout(self.section_selection)
        bloc.setContentsMargins(0, 0, 0, 0)
        titre_selection = QLabel(tr("SÉLECTION"))
        titre_selection.setProperty("role", "surtitre")
        bloc.addWidget(titre_selection)
        self.etiquette_selection = QLabel()
        self.etiquette_selection.setWordWrap(True)
        self.etiquette_selection.setTextInteractionFlags(Qt.TextSelectableByMouse)
        bloc.addWidget(self.etiquette_selection)
        rangee = QHBoxLayout()
        self.bouton_effacer = QPushButton(tr("Effacer la sélection"))
        self.bouton_effacer.clicked.connect(self.effacer_selection)
        rangee.addWidget(self.bouton_effacer)
        self.bouton_isoler = QPushButton(tr("Isoler"))
        self.bouton_isoler.clicked.connect(lambda: self.isoler_piece(self._piece_choisie()))
        rangee.addWidget(self.bouton_isoler)
        bouton_tout = QPushButton(tr("Tout montrer"))
        bouton_tout.clicked.connect(lambda: self.isoler_piece(None))
        rangee.addWidget(bouton_tout)
        bloc.addLayout(rangee)
        disposition.addWidget(self.section_selection)

        # GM16 : sélection à la souris, indépendante de la fiche choisie.
        self.section_choix = QWidget()
        bloc = QVBoxLayout(self.section_choix)
        bloc.setContentsMargins(0, 0, 0, 0)
        titre_choix = QLabel(tr("SÉLECTION À LA SOURIS"))
        titre_choix.setProperty("role", "surtitre")
        bloc.addWidget(titre_choix)
        self.etiquette_choix = QLabel()
        self.etiquette_choix.setWordWrap(True)
        bloc.addWidget(self.etiquette_choix)
        self.boutons_choix: dict[str, QPushButton] = {}
        for cle, libelle, action in (
                ("grnod", tr("Créer un groupe de nœuds (/GRNOD/NODE)…"), self.creer_groupe_choisi),
                ("surf", tr("Créer une surface (/SURF/SEG)…"), self.creer_surface_choisie),
                ("bcs", tr("Bloquer ces nœuds (/BCS)…"), lambda: self.condition_sur_choix("BCS")),
                ("inivel", tr("Vitesse initiale de ces nœuds (/INIVEL)…"),
                 lambda: self.condition_sur_choix("INIVEL")),
                ("dfs", tr("Détoner ces nœuds (/DFS/DETPOINT)…"), self.detonation_sur_choix)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(action)
            bouton.setVisible(self.edition is not None)       # GM7 : pas pour un .inp
            bloc.addWidget(bouton)
            self.boutons_choix[cle] = bouton
        self.bouton_vider = QPushButton(tr("Vider la sélection"))
        self.bouton_vider.clicked.connect(self.vider_choix)
        bloc.addWidget(self.bouton_vider)
        disposition.addWidget(self.section_choix)

        if self.edition is not None:
            disposition.addWidget(self.edition)
        else:
            self.note_inp = QLabel(tr("Un .inp se modifie dans PrePoMax : la page Modèle "
                                      "modifie seulement le starter .rad."))
            self.note_inp.setWordWrap(True)
            self.note_inp.setProperty("role", "note")
            disposition.addWidget(self.note_inp)

        self.fiche_carte = QWidget()
        bloc = QVBoxLayout(self.fiche_carte)
        bloc.setContentsMargins(0, 0, 0, 0)
        self.titre_carte = QLabel()
        self.titre_carte.setProperty("role", "surtitre")
        bloc.addWidget(self.titre_carte)
        self.texte_carte = QPlainTextEdit()
        self.texte_carte.setReadOnly(True)
        self.texte_carte.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.texte_carte.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.texte_carte.setToolTip(tr("Lignes de la carte, telles qu'écrites dans le fichier "
                                       "(lecture seule)."))
        bloc.addWidget(self.texte_carte, 1)
        self.etiquette_utilise = QLabel()
        self.etiquette_utilise.setWordWrap(True)
        bloc.addWidget(self.etiquette_utilise)
        self.bouton_fiche = QPushButton()
        self.bouton_fiche.clicked.connect(self._action_fiche)
        bloc.addWidget(self.bouton_fiche)
        disposition.addWidget(self.fiche_carte, 1)
        self._action_fiche_courante: Callable[[], object] | None = None

        disposition.addStretch(0)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setWidget(panneau)
        separateur.addWidget(defilement)
        separateur.setStretchFactor(0, 0)
        separateur.setStretchFactor(1, 1)
        separateur.setStretchFactor(2, 0)
        separateur.setSizes([300, 880, 320])
        colonne.addWidget(separateur, 1)
        if self.edition is not None:
            colonne.addWidget(self.edition.zone_attente)            # GM14 : en bas
        self.montrer_fiche(None, None)
        self._maj_choix()

    def _remplir(self) -> None:
        """Arbre par type (GM14) : pièces (cochées) et groupes (décochés, MO5)
        du maillage, puis, pour un .rad, les cartes rangées par rad_edition
        (ED13) et les bibliothèques."""
        resume = self.vue.resume()
        self.arbre.blockSignals(True)
        self.arbre.clear()
        self.racine_pieces = QTreeWidgetItem([tr("Pièces"), str(len(resume["pieces"]))])
        self.racine_pieces.setData(0, ROLE, (RUBRIQUE, "pieces"))
        self.racine_groupes = QTreeWidgetItem([tr("Groupes de nœuds"), str(len(resume["groupes"]))])
        self.racine_groupes.setData(0, ROLE, (RUBRIQUE, "groupes"))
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
        self.rubriques: dict[str, QTreeWidgetItem] = {}
        modele = self.edition.modele if self.edition is not None else None
        if modele is not None:
            from radcoeur import rad_edition
            for cle, cartes in rad_edition.classer(modele.cartes).items():
                if cle == rad_edition.AUTRES and not cartes:
                    continue
                racine = QTreeWidgetItem([tr(TITRES_RUBRIQUES[cle]), str(len(cartes))])  # LG8-ok
                racine.setData(0, ROLE, (RUBRIQUE, cle))
                if not cartes:
                    racine.setForeground(0, QColor("#9ca3af"))
                for carte in cartes:
                    ligne = QTreeWidgetItem([carte.libelle(), ""])
                    ligne.setData(0, ROLE, (CARTE, carte.debut))
                    ligne.setToolTip(0, carte.mot_cle)
                    racine.addChild(ligne)
                self.arbre.addTopLevelItem(racine)
                racine.setExpanded(cle in ("materiaux", "contacts", "conditions_limites",
                                           "conditions_initiales"))
                self.rubriques[cle] = racine
            racine = QTreeWidgetItem([tr("Bibliothèques"), ""])
            racine.setData(0, ROLE, (RUBRIQUE, "bibliotheques"))
            for cle, titre in TITRES_BIBLIOTHEQUES.items():
                ligne = QTreeWidgetItem([tr(titre), ""])  # LG8-ok : marquer()
                ligne.setData(0, ROLE, (BIBLIOTHEQUE, cle))
                ligne.setToolTip(0, tr("Double-clic : ouvrir l'éditeur de la bibliothèque "
                                       "(le même que RadEdit)."))
                racine.addChild(ligne)
            self.arbre.addTopLevelItem(racine)
            racine.setExpanded(True)
            self.rubriques["bibliotheques"] = racine
        self.arbre.blockSignals(False)
        if self.filtre.text():
            self.filtrer(self.filtre.text())

    # --- arbre et fiche (GM14) ----------------------------------------------------

    def filtrer(self, texte: str) -> None:
        """Cache les lignes dont le texte ne contient pas `texte` (casse ignorée),
        et les rubriques sans ligne visible. Vide : tout est montré."""
        texte = texte.strip().lower()
        for rang in range(self.arbre.topLevelItemCount()):
            racine = self.arbre.topLevelItem(rang)
            visibles = 0
            for enfant in range(racine.childCount()):
                ligne = racine.child(enfant)
                cachee = bool(texte) and texte not in ligne.text(0).lower()
                ligne.setHidden(cachee)
                visibles += not cachee
            racine.setHidden(bool(texte) and visibles == 0
                             and texte not in racine.text(0).lower())

    def carte(self, debut: int):
        """Carte de l'inventaire qui commence au rang `debut` (ED13), ou None."""
        modele = self.edition.modele if self.edition is not None else None
        if modele is None:
            return None
        return next((c for c in modele.cartes if c.debut == debut), None)

    def _piece_choisie(self) -> int | None:
        selection = self.vue.resume()["selection"]
        return selection["piece"] if selection else None

    def montrer_fiche(self, genre: str | None, valeur) -> None:
        """Montre la fiche de l'élément choisi, et elle seule (GM14).

        Pièce : sélection et panneau d'édition ; carte : ses lignes et ce qui
        l'utilise ; bibliothèque : bouton vers l'éditeur ; sinon le résumé
        du modèle.
        """
        piece = genre == PIECE
        carte = genre in (CARTE, BIBLIOTHEQUE)
        self.section_modele.setVisible(not piece and not carte)
        self.section_selection.setVisible(piece)
        if self.edition is not None:
            self.edition.setVisible(piece)
        self.fiche_carte.setVisible(carte)
        self._action_fiche_courante = None
        if genre == CARTE:
            self._remplir_fiche_carte(valeur)
        elif genre == BIBLIOTHEQUE:
            self.titre_carte.setText(tr("BIBLIOTHÈQUE DE {quoi}").format(
                quoi=tr(TITRES_BIBLIOTHEQUES[valeur]).upper()))  # LG8-ok
            self.texte_carte.setPlainText("")
            self.texte_carte.setVisible(False)
            self.etiquette_utilise.setText(tr("La même que celle de RadEdit : ce que vous y "
                                              "créez sert dans les deux outils. Rien n'est "
                                              "écrit dans le .rad."))
            self._regler_bouton_fiche(tr("Ouvrir l'éditeur…"), lambda: self.ouvrir_bibliotheque(valeur))

    def _remplir_fiche_carte(self, debut: int) -> None:
        carte = self.carte(debut)
        self.texte_carte.setVisible(True)
        if carte is None:
            self.titre_carte.setText("")
            self.texte_carte.setPlainText("")
            self.etiquette_utilise.setText("")
            self.bouton_fiche.setVisible(False)
            return
        self.titre_carte.setText(carte.mot_cle)
        self.texte_carte.setPlainText(self.edition.modele.texte_carte(carte))
        utilise = ""
        champ = {"MAT": "materiau", "PROP": "propriete"}.get(carte.famille)
        if champ and carte.identifiant is not None:
            pieces = self.edition.modele.pieces_avec(champ, carte.identifiant)
            utilise = (tr("Utilisé par : {liste}").format(
                liste=", ".join(tr("pièce {numero}").format(numero=n) for n in pieces))
                if pieces else tr("Utilisé par aucune pièce du fichier principal."))
            if pieces:
                self._regler_bouton_fiche(tr("Montrer seulement ces pièces"),
                                          lambda: self.isoler_pieces(set(pieces)))
        if carte.famille == "MAT":
            utilise += "\n" + tr("Modifier les valeurs d'un matériau : plus tard (lot 6d). "
                                  "Pour en changer, « Matériau de la bibliothèque… ».")
        self.etiquette_utilise.setText(utilise.strip())
        self.bouton_fiche.setVisible(self._action_fiche_courante is not None)

    def _regler_bouton_fiche(self, texte: str, action: Callable[[], object]) -> None:
        self.bouton_fiche.setText(texte)
        self.bouton_fiche.setVisible(True)
        self._action_fiche_courante = action

    def _action_fiche(self) -> None:
        if self._action_fiche_courante is not None:
            self._action_fiche_courante()

    def ouvrir_bibliotheque(self, cle: str) -> bool:
        """Éditeur partagé d'une bibliothèque (GM13), depuis l'arbre."""
        if self.edition is None:
            return False
        return (self.edition.gerer_materiaux() if cle == "materiaux"
                else self.edition.gerer_contacts())

    def _double_clic(self, ligne: QTreeWidgetItem, _colonne: int) -> None:
        donnees = ligne.data(0, ROLE)
        if donnees and donnees[0] == BIBLIOTHEQUE:
            self.ouvrir_bibliotheque(donnees[1])
        elif donnees and donnees[0] == PIECE:
            self.isoler_piece(donnees[1])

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
        if appui is None:
            return
        x, y = interacteur.GetEventPosition()
        if abs(x - appui[0]) > self.SEUIL_CLIC_PX or abs(y - appui[1]) > self.SEUIL_CLIC_PX:
            return
        if self.mode == FACES:                               # GM16
            self.choisir_face_en(x, y)
        elif self.mode == ENTIERES:                          # GM17
            self.choisir_face_entiere_en(x, y)
        elif self.mode == DESIGNER and self.case_sonde.isChecked():
            self.sonder_en(x, y)

    # --- sélection à la souris (GM16) -------------------------------------------------

    def regler_mode(self, mode: str) -> None:
        """Change ce que fait la souris (GM16). En mode NOEUDS, le style
        d'interaction devient le cadre de VTK ; il est rendu en sortant."""
        if mode not in (DESIGNER, NOEUDS, FACES, ENTIERES):
            return
        self.mode = mode
        rang = self.liste_modes.findData(mode)
        if rang != self.liste_modes.currentIndex():
            self.liste_modes.blockSignals(True)
            self.liste_modes.setCurrentIndex(rang)
            self.liste_modes.blockSignals(False)
        self.case_sonde.setEnabled(mode == DESIGNER)
        self.champ_angle.setVisible(mode == ENTIERES)        # GM17
        interacteur = self.zone.fenetre.GetInteractor()
        if interacteur is not None:
            if self._style_normal is None:
                self._style_normal = interacteur.GetInteractorStyle()
            if mode == NOEUDS:
                if self._style_cadre is None:
                    from vtkmodules.vtkInteractionStyle import vtkInteractorStyleRubberBand3D
                    self._style_cadre = vtkInteractorStyleRubberBand3D()
                    self._style_cadre.AddObserver("SelectionChangedEvent", self._cadre_trace)
                interacteur.SetInteractorStyle(self._style_cadre)
            elif self._style_normal is not None:
                interacteur.SetInteractorStyle(self._style_normal)
        self._maj_choix()

    def _cadre_trace(self, style, _evenement) -> None:
        debut, fin = style.GetStartPosition(), style.GetEndPosition()
        interacteur = style.GetInteractor()
        retirer = bool(interacteur is not None and interacteur.GetControlKey())
        self.choisir_noeuds_cadre(debut[0], debut[1], fin[0], fin[1], retirer=retirer)

    def choisir_noeuds_cadre(self, x0: float, y0: float, x1: float, y1: float,
                             retirer: bool = False) -> int:
        """Ajoute (ou retire) les nœuds du cadre (MO7). Rend leur nombre."""
        noeuds = self.vue.noeuds_dans_cadre(x0, y0, x1, y1)
        if retirer:
            self.choix_noeuds -= noeuds
        else:
            self.choix_noeuds |= noeuds
        self._maj_choix()
        return len(noeuds)

    def choisir_face_en(self, x: float, y: float) -> dict | None:
        """Ajoute la face sous le pixel, ou la retire si elle était prise (MO8)."""
        face = self.vue.face_sous(x, y)
        if face is not None:
            self.basculer_face(face["noeuds"])
        return face

    def choisir_face_entiere_en(self, x: float, y: float) -> dict | None:
        """Face sous le pixel étendue par l'angle limite (GM17) : ajoutée, ou
        retirée en entier si la face touchée était déjà prise."""
        trouve = self.vue.face_entiere_sous(x, y, self.champ_angle.value())
        if trouve is not None:
            self.basculer_faces(trouve["depart"], trouve["faces"])
        return trouve

    def basculer_faces(self, depart: tuple[int, ...], faces: list[tuple[int, ...]]) -> bool:
        """Prend toutes les `faces` si `depart` n'était pas prise, les retire
        toutes sinon (GM17). Rend True si elles sont prises après l'appel."""
        prendre = frozenset(depart) not in self.choix_faces
        for face in faces:
            cle = frozenset(face)
            if prendre:
                self.choix_faces[cle] = tuple(face)
            else:
                self.choix_faces.pop(cle, None)
        self._maj_choix()
        return prendre

    def basculer_face(self, noeuds: tuple[int, ...]) -> bool:
        """Prend la face si elle ne l'est pas, la retire sinon. Rend True si
        elle est prise après l'appel."""
        cle = frozenset(noeuds)
        prise = cle not in self.choix_faces
        if prise:
            self.choix_faces[cle] = tuple(noeuds)
        else:
            del self.choix_faces[cle]
        self._maj_choix()
        return prise

    def noeuds_choisis(self) -> set[int]:
        """Nœuds de la sélection : ceux du cadre et ceux des faces."""
        return self.choix_noeuds | {n for face in self.choix_faces.values() for n in face}

    def vider_choix(self) -> None:
        """Efface la sélection à la souris et son repérage."""
        self.choix_noeuds, self.choix_faces = set(), {}
        self._maj_choix()

    def _maj_choix(self) -> None:
        self.vue.montrer_choix(self.choix_noeuds, list(self.choix_faces.values()))
        self.zone.rendre()
        noeuds = self.noeuds_choisis()
        vide = not noeuds
        self.section_choix.setVisible(not vide or self.mode != DESIGNER)
        if vide:
            texte = (tr("Glissez un cadre sur la vue pour prendre des nœuds (Ctrl : retirer).")
                     if self.mode == NOEUDS else
                     tr("Cliquez sur une face pour la prendre, recliquez pour la retirer.")
                     if self.mode == FACES else
                     tr("Cliquez sur une face : elle est prise en entier, jusqu'aux arêtes plus "
                        "vives que l'angle limite. Recliquez pour la retirer.")
                     if self.mode == ENTIERES else "")
        else:
            texte = tr("{noeuds} nœud(s) au total : {cadre} pris au cadre, plus ceux de {faces} face(s).").format(
                noeuds=len(noeuds), faces=len(self.choix_faces), cadre=len(self.choix_noeuds))
        self.etiquette_choix.setText(texte)
        for cle, bouton in self.boutons_choix.items():
            bouton.setEnabled(not vide if cle != "surf" else bool(self.choix_faces))
        self.bouton_vider.setEnabled(not vide)

    def creer_groupe_choisi(self) -> bool:
        """/GRNOD/NODE des nœuds choisis, mis en attente (ED17)."""
        if self.edition is None:
            return False
        return self.edition.ajouter_ensemble(self.edition.ed.GRNOD, sorted(self.noeuds_choisis()))

    def creer_surface_choisie(self) -> bool:
        """/SURF/SEG des faces choisies, mis en attente (ED17)."""
        if self.edition is None:
            return False
        return self.edition.ajouter_ensemble(self.edition.ed.SURF, list(self.choix_faces.values()))

    def condition_sur_choix(self, genre: str) -> bool:
        """Blocage ou vitesse initiale sur les nœuds choisis (ED19, BD4)."""
        if self.edition is None:
            return False
        return self.edition.ouvrir_condition(genre, noeuds=sorted(self.noeuds_choisis()))

    def detonation_sur_choix(self) -> bool:
        """Détonation ponctuelle sur les nœuds choisis (lot 1b, ED24)."""
        if self.edition is None:
            return False
        return self.edition.ouvrir_detonation("DETPOINT", noeuds=sorted(self.noeuds_choisis()))

    def sonder_en(self, x: int, y: int) -> dict | None:
        """Désigne ce qu'il y a sous le pixel (x, y) (origine en bas à gauche)."""
        selection = self.vue.sonder(x, y)
        if selection is not None:
            self.zone.rendre()
            self.choisir_dans_l_arbre(PIECE, selection["piece"])
            self.montrer_fiche(PIECE, selection["piece"])
            self._etiquettes()
        return selection

    def choisir_dans_l_arbre(self, genre: str, valeur) -> None:
        """Rend courante la ligne (genre, valeur), sans redéclencher le choix."""
        for rang in range(self.arbre.topLevelItemCount()):
            racine = self.arbre.topLevelItem(rang)
            for enfant in range(racine.childCount()):
                ligne = racine.child(enfant)
                if ligne.data(0, ROLE) == (genre, valeur):
                    self.arbre.blockSignals(True)
                    self.arbre.setCurrentItem(ligne)
                    self.arbre.blockSignals(False)
                    return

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
        if colonne != 0 or not donnees or donnees[0] not in (PIECE, GROUPE):
            return
        genre, numero = donnees
        visible = ligne.checkState(0) == Qt.Checked
        if genre == PIECE:
            self.vue.montrer_piece(numero, visible)
        else:
            self.vue.montrer_groupe(numero, visible)
        self.actualiser()

    def _ligne_choisie(self, ligne: QTreeWidgetItem | None, _precedente=None) -> None:
        """Une ligne choisie : sa fiche à droite (GM14) ; une pièce est aussi
        désignée dans la vue."""
        donnees = ligne.data(0, ROLE) if ligne is not None else None
        genre, valeur = donnees if donnees else (None, None)
        if genre == PIECE:
            self.vue.selectionner(valeur, None)
            self.actualiser()
        self.montrer_fiche(genre if genre in (PIECE, CARTE, BIBLIOTHEQUE) else None, valeur)

    def actions_menu(self, donnees) -> list[tuple[str, Callable[[], object]]]:
        """Actions du clic droit sur une ligne (GM14), dans l'ordre du menu.

        Séparée de `_menu_arbre` pour être vérifiée sans ouvrir de menu.
        """
        genre, valeur = donnees if donnees else (None, None)
        actions: list[tuple[str, Callable[[], object]]] = []
        edition = self.edition
        if genre == PIECE:
            actions.append((tr("Isoler cette pièce"), lambda: self.isoler_piece(valeur)))
            if edition is not None:
                actions.append((tr("Matériau de la bibliothèque…"),
                                lambda: self._sur_piece(valeur, edition.ouvrir_bibliotheque)))
                actions.append((tr("Contact de la bibliothèque…"),
                                lambda: self._sur_piece(valeur, edition.ouvrir_contacts)))
                actions.append((tr("Bloquer (/BCS)…"),
                                lambda: self._sur_piece(valeur, lambda: edition.ouvrir_condition("BCS"))))
                actions.append((tr("Vitesse initiale (/INIVEL)…"),
                                lambda: self._sur_piece(valeur,
                                                        lambda: edition.ouvrir_condition("INIVEL"))))
        if genre == GROUPE and edition is not None:
            actions.append((tr("Bloquer ce groupe (/BCS)…"),
                            lambda: edition.ouvrir_condition("BCS", groupe=valeur)))
            actions.append((tr("Vitesse initiale de ce groupe (/INIVEL)…"),
                            lambda: edition.ouvrir_condition("INIVEL", groupe=valeur)))
            actions.append((tr("Détoner ce groupe (/DFS/DETPOINT/SET)…"),
                            lambda: edition.ouvrir_detonation("DETPOINT", groupe=valeur)))
        rubrique = valeur if genre == RUBRIQUE else None
        carte = self.carte(valeur) if genre == CARTE else None
        famille = carte.famille if carte is not None else None
        if edition is not None and (rubrique == "materiaux" or famille == "MAT"):
            actions.append((tr("Ajouter depuis la bibliothèque…"), edition.ouvrir_bibliotheque))
            actions.append((tr("Gérer la bibliothèque de matériaux…"), edition.gerer_materiaux))
        if edition is not None and (rubrique == "contacts" or famille == "INTER"):
            actions.append((tr("Ajouter depuis la bibliothèque…"), edition.ouvrir_contacts))
            actions.append((tr("Gérer la bibliothèque de contacts…"), edition.gerer_contacts))
        if famille in ("MAT", "PROP") and carte.identifiant is not None:
            champ = "materiau" if famille == "MAT" else "propriete"
            pieces = set(edition.modele.pieces_avec(champ, carte.identifiant))
            if pieces:
                actions.append((tr("Montrer seulement les pièces qui l'utilisent"),
                                lambda: self.isoler_pieces(pieces)))
        if edition is not None and (rubrique == "conditions_limites" or famille == "BCS"):
            actions.append((tr("Ajouter un blocage (/BCS)…"), lambda: edition.ouvrir_condition("BCS")))
        if edition is not None and (rubrique == "conditions_limites" or famille == "DFS"):
            actions.append((tr("Ajouter une détonation ponctuelle (/DFS/DETPOINT)…"),
                            lambda: edition.ouvrir_detonation("DETPOINT")))
            actions.append((tr("Ajouter une détonation plane (/DFS/DETPLAN)…"),
                            lambda: edition.ouvrir_detonation("DETPLAN")))
        if edition is not None and (rubrique == "conditions_initiales" or famille == "INIVEL"):
            actions.append((tr("Ajouter une vitesse initiale (/INIVEL)…"),
                            lambda: edition.ouvrir_condition("INIVEL")))
        if genre == BIBLIOTHEQUE:
            actions.append((tr("Ouvrir l'éditeur…"), lambda: self.ouvrir_bibliotheque(valeur)))
        actions.append((tr("Montrer toutes les pièces"), lambda: self.isoler_piece(None)))
        actions.append((tr("Cacher tous les groupes"), self.cacher_groupes))
        return actions

    def _sur_piece(self, numero: int, action: Callable[[], object]) -> object:
        """Désigne la pièce puis lance l'action (les boîtes partent de la pièce désignée)."""
        self.vue.selectionner(numero, None)
        self.actualiser()
        return action()

    def _menu_arbre(self, position) -> None:
        ligne = self.arbre.itemAt(position)
        donnees = ligne.data(0, ROLE) if ligne is not None else None
        menu = QMenu(self)
        for libelle, action in self.actions_menu(donnees):
            menu.addAction(libelle, action)
        menu.exec(self.arbre.viewport().mapToGlobal(position))

    def isoler_piece(self, numero: int | None) -> None:
        """Ne montre que la pièce `numero` ; None les montre toutes."""
        self.isoler_pieces(None if numero is None else {numero})

    def isoler_pieces(self, numeros: set[int] | None) -> None:
        """Ne montre que les pièces `numeros` ; None les montre toutes (GM14)."""
        self.arbre.blockSignals(True)
        for rang in range(self.racine_pieces.childCount()):
            ligne = self.racine_pieces.child(rang)
            piece = ligne.data(0, ROLE)[1]
            visible = numeros is None or piece in numeros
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
        self.bouton_isoler.setEnabled(resume["selection"] is not None)
        if self.edition is not None:
            selection = resume["selection"]
            self.edition.montrer_piece(selection["piece"] if selection else None)

    def recharger(self) -> None:
        """Relit le modèle après une écriture (GM8, GM10), en gardant la pièce désignée."""
        selection = self.vue.resume()["selection"]
        self.vue.ouvrir(self.chemin)
        self._remplir()
        if selection and selection["piece"] in self.vue.pieces_modele:
            self.vue.selectionner(selection["piece"], None)
        self._maj_choix()                                    # GM16 : repérage redessiné
        self.actualiser()

    def titre_court(self) -> str:
        return self.chemin.name

    def arreter_animation(self) -> None:
        """Rien à animer : présent pour que la page traite tous ses onglets pareil."""

    def fermer(self) -> None:
        """Libère la fenêtre OpenGL (U6)."""
        self.vue.fermer_repere()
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
# Édition du modèle (lot 6a, GM7 à GM10)
# =============================================================================

TEXTES_ETAT_COPIE = {
    "sans_original": marquer("Pas encore d'original : l'état actuel sera gardé dans "
                             "_inp2rad au premier enregistrement."),
    "identique": marquer("Copie de travail identique à l'original (_inp2rad)."),
    "modifiee": marquer("Copie de travail modifiée depuis la conversion "
                        "(original dans _inp2rad)."),
    "conversion_plus_recente": marquer("Une conversion plus récente attend dans _inp2rad : "
                                       "vos modifications n'y sont pas. « Reprendre "
                                       "l'original » la met en place (copie actuelle "
                                       "sauvegardée)."),
}
CHAMPS = (("materiau", marquer("Matériau")), ("propriete", marquer("Propriété")))

_RESSOURCES: list = []


def _ressources_partagees():
    """Ressources de composition, lues une fois pour toute la session (GM11).

    Les .cfg d'OpenRADIOSS se lisent en quelques secondes : tous les onglets
    partagent le même catalogue. La bibliothèque, elle, est relue à chaque
    ouverture de la boîte (RS4 de rad_ressources).
    """
    if not _RESSOURCES:
        from radcoeur import rad_ressources
        _RESSOURCES.append(rad_ressources.charger())
    return _RESSOURCES[0]


def ouvrir_catalogue(parent):
    """GM20. Le catalogue documentaire ne dépend pas des ressources RAD."""
    from bureau.hub_bib_cartes import ouvrir_catalogue as ouvrir
    ouvrir(parent)


class AtelierModele:
    """Ce que les éditeurs de bibliothèques lisent et appellent (GM13, BL1, BK8).

    Adaptateur au-dessus de radcoeur.rad_ressources.Ressources : mêmes noms
    que la fenêtre de RadEdit Legacy, pour que les éditeurs partagés ne
    connaissent ni l'une ni l'autre. L'écriture passe par radcoeur
    (rad_materiaux M1, rad_contacts K1) ; une erreur devient une boîte.
    """

    def __init__(self, ressources, chemin_rad: Path | None, parent: QWidget | None) -> None:
        self.ressources = ressources
        self.chemin_rad = Path(chemin_rad) if chemin_rad else None
        self.parent = parent

    def gerer(self, cle: str, executer=None) -> bool:
        """GM13, GM20. Même éditeur pour le Starter, la CAO et la page vide."""
        from radcoeur import rad_ressources
        if cle == "materiaux":
            if self.schema is None or self.chemin_bibliotheque is None:
                raise ErreurSimulHub(self.ressources.motif_materiaux or tr("Schéma de matériaux indisponible."))
            from bureau.hub_bib_materiaux import BoiteBibliotheque
            boite = BoiteBibliotheque(self.parent, self)
        elif cle == "contacts":
            if (self.schema is None or getattr(self.reglages, "contacts", None) is None
                    or self.chemin_contacts is None):
                raise ErreurSimulHub(self.ressources.motif_contacts or tr("Réglages de contacts indisponibles."))
            from bureau.hub_bib_contacts import BoiteContacts
            boite = BoiteContacts(self.parent, self)
        else:
            raise ValueError(cle)
        try:
            if executer is None:
                boite.exec()
            else:
                executer(boite)
        finally:
            boite.deleteLater()
        rad_ressources.relire_bibliotheque(self.ressources)
        return True

    # --- lecture, mêmes noms que rad_gui.Fenetre ---------------------------------
    @property
    def schema(self):
        return self.ressources.schema

    @property
    def catalogue(self):
        return self.ressources.catalogue

    @property
    def reglages(self):
        return self.ressources.reglages

    @property
    def chemin_bibliotheque(self):
        return self.ressources.chemin_bibliotheque

    @property
    def chemin_contacts(self):
        return self.ressources.chemin_contacts

    @property
    def materiaux(self) -> list:
        return self.ressources.materiaux

    @materiaux.setter
    def materiaux(self, valeur: list) -> None:
        self.ressources.materiaux = valeur

    @property
    def bibliotheque_contacts(self):
        return self.ressources.contacts

    @bibliotheque_contacts.setter
    def bibliotheque_contacts(self, valeur) -> None:
        self.ressources.contacts = valeur

    def dossier_echange(self) -> str:
        """Dossier proposé à l'import / export : celui du .rad ouvert."""
        return str(self.chemin_rad.parent) if self.chemin_rad else ""

    def texte_deck(self) -> str | None:
        """Texte du .rad ouvert, pour les unités de l'aperçu des contacts (BK5)."""
        if self.chemin_rad is None:
            return None
        from radcoeur import rad_fichier
        from radcoeur.rad_cartes import ErreurRadEdit
        try:
            return rad_fichier.lire(self.chemin_rad).texte
        except ErreurRadEdit:          # aperçu seulement : repli sur rad_config.ini
            return None

    # --- écriture -----------------------------------------------------------------
    def enregistrer_materiaux(self, materiaux: list) -> bool:
        """Écrit rad_materiaux.json (M1). False et boîte d'erreur si refusé."""
        import copy
        from radcoeur import rad_materiaux
        from radcoeur.rad_cartes import ErreurRadEdit
        try:
            rad_materiaux.enregistrer_bibliotheque(materiaux, self.chemin_bibliotheque)
        except ErreurRadEdit as erreur:
            QMessageBox.critical(self.parent, tr("Bibliothèque non enregistrée"), str(erreur))
            return False
        self.materiaux = copy.deepcopy(materiaux)
        return True

    def enregistrer_contacts(self, bibliotheque) -> bool:
        """Écrit rad_contacts.json (K1). False et boîte d'erreur si refusé."""
        import copy
        from radcoeur import rad_contacts
        from radcoeur.rad_cartes import ErreurRadEdit
        try:
            rad_contacts.enregistrer(bibliotheque, self.chemin_contacts)
        except ErreurRadEdit as erreur:
            QMessageBox.critical(self.parent, tr("Bibliothèque non enregistrée"), str(erreur))
            return False
        self.bibliotheque_contacts = copy.deepcopy(bibliotheque)
        return True


class PanneauEdition(QWidget):
    """Panneau « Pièce » et « Modifications en attente » d'un starter .rad.

    Toute la logique est dans radcoeur.rad_edition (GM1) ; ce panneau tient la
    liste d'attente, montre l'aperçu et demande confirmation (GM8). Après une
    écriture, il demande à l'onglet de relire le modèle (`recharger_vue`).
    """

    def __init__(self, chemin: Path, recharger_vue: Callable[[], None],
                 parent: QWidget | None = None,
                 fournir_ressources: Callable[[], object] | None = None) -> None:
        super().__init__(parent)
        from radcoeur import rad_edition
        self.ed = rad_edition
        self.chemin = Path(chemin)
        self.recharger_vue = recharger_vue
        # GM11 : chargées à la première ouverture de la boîte (lecture des
        # .cfg) ; `fournir_ressources` est remplacé dans les tests.
        self.fournir_ressources = fournir_ressources or _ressources_partagees
        self.ressources = None
        self.modele = None
        self.attente: list = []
        self.piece: int | None = None
        self._remplissage = False
        self._construire()
        self.relire()

    # --- construction --------------------------------------------------------

    def _construire(self) -> None:
        """Deux zones (GM14) : la fiche d'une pièce (ce widget, placé à droite
        par l'onglet) et `zone_attente` (copie de travail, modifications en
        attente, Enregistrer), que l'onglet place EN BAS, toujours visible."""
        disposition = QVBoxLayout(self)
        disposition.setContentsMargins(0, 0, 0, 0)

        titre = QLabel(tr("PIÈCE"))
        titre.setProperty("role", "surtitre")
        disposition.addWidget(titre)
        self.etiquette_piece = QLabel()
        self.etiquette_piece.setWordWrap(True)
        disposition.addWidget(self.etiquette_piece)
        self.listes: dict[str, QComboBox] = {}
        for champ, libelle in CHAMPS:
            disposition.addWidget(QLabel(tr(libelle)))  # LG8-ok : marquer() dans CHAMPS
            liste = QComboBox()
            liste.currentIndexChanged.connect(lambda _rang, c=champ: self._choix(c))
            disposition.addWidget(liste)
            self.listes[champ] = liste
        self.bouton_bibliotheque = QPushButton(tr("Matériau de la bibliothèque…"))
        self.bouton_bibliotheque.setToolTip(tr("Ajoute un matériau de votre bibliothèque "
                                               "(celle de RadEdit), converti dans les unités "
                                               "du fichier, et l'affecte à la pièce."))
        self.bouton_bibliotheque.clicked.connect(lambda: self.ouvrir_bibliotheque())
        disposition.addWidget(self.bouton_bibliotheque)

        titre = QLabel(tr("CONTACTS DE LA PIÈCE"))
        titre.setProperty("role", "surtitre")
        disposition.addWidget(titre)
        self.etiquette_contacts = QLabel()
        self.etiquette_contacts.setWordWrap(True)
        self.etiquette_contacts.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.etiquette_contacts.setToolTip(tr("Lecture simple : /SURF/PART et /GRNOD/PART qui "
                                              "citent la pièce, puis /INTER dont les deux premiers "
                                              "champs de la première ligne citent ces groupes. "
                                              "/SURF/SEG, /GRNOD/NODE, /SUBSET ne sont pas suivis."))
        disposition.addWidget(self.etiquette_contacts)
        self.bouton_contact = QPushButton(tr("Contact de la bibliothèque…"))
        self.bouton_contact.setToolTip(tr("Ajoute une recette de contact de votre bibliothèque "
                                          "(celle de RadEdit) : surfaces et interfaces pour les "
                                          "pièces choisies, dans les unités du fichier."))
        self.bouton_contact.clicked.connect(lambda: self.ouvrir_contacts())
        disposition.addWidget(self.bouton_contact)

        # --- zone du bas (GM14) : toujours visible ------------------------------
        self.zone_attente = QWidget()
        self.zone_attente.setObjectName("zone_attente")
        bas = QHBoxLayout(self.zone_attente)
        bas.setContentsMargins(8, 4, 8, 4)
        gauche = QVBoxLayout()
        entete = QHBoxLayout()
        titre = QLabel(tr("MODIFICATIONS EN ATTENTE"))
        titre.setProperty("role", "surtitre")
        entete.addWidget(titre)
        self.etiquette_copie = QLabel()
        self.etiquette_copie.setWordWrap(True)
        entete.addWidget(self.etiquette_copie, 1)
        gauche.addLayout(entete)
        self.liste_attente = QListWidget()
        self.liste_attente.setMaximumHeight(72)
        gauche.addWidget(self.liste_attente)
        self.etiquette_etat = QLabel()
        self.etiquette_etat.setWordWrap(True)
        self.etiquette_etat.setProperty("role", "note")
        gauche.addWidget(self.etiquette_etat)
        bas.addLayout(gauche, 1)
        droite = QVBoxLayout()
        self.bouton_annuler = QPushButton(tr("Annuler la ligne"))
        self.bouton_annuler.setToolTip(tr("Retire la modification choisie dans la liste."))
        self.bouton_annuler.clicked.connect(self.annuler_choisie)
        droite.addWidget(self.bouton_annuler)
        self.bouton_original = QPushButton(tr("Reprendre l'original…"))
        self.bouton_original.setToolTip(tr("Remplace la copie de travail par l'original de "
                                           "_inp2rad. La copie actuelle est sauvegardée dans _radedit."))
        self.bouton_original.clicked.connect(lambda: self.reprendre_original())
        droite.addWidget(self.bouton_original)
        self.bouton_enregistrer = QPushButton(tr("Enregistrer…"))
        self.bouton_enregistrer.setProperty("role", "primaire")
        self.bouton_enregistrer.setToolTip(tr("Montre les lignes changées, puis écrit le .rad "
                                              "(sauvegarde dans _radedit)."))
        self.bouton_enregistrer.clicked.connect(lambda: self.enregistrer())
        droite.addWidget(self.bouton_enregistrer)
        droite.addStretch(1)
        bas.addLayout(droite)

    # --- état ------------------------------------------------------------------

    def relire(self) -> None:
        """Relit le fichier, vide la liste d'attente (GM9)."""
        try:
            self.modele = self.ed.ModeleEditable.ouvrir(self.chemin)
        except self.ed.ErreurRadEdit as erreur:
            self.modele = None
            self.etiquette_etat.setText(str(erreur))
        self.attente = []
        self.actualiser()

    def montrer_piece(self, numero: int | None) -> None:
        """Pièce désignée dans la vue ou dans l'arbre (None : aucune)."""
        self.piece = numero
        self.actualiser()

    def actualiser(self) -> None:
        etat = self.ed.etat_copie(self.chemin)
        self.etiquette_copie.setText(tr(TEXTES_ETAT_COPIE[etat]))  # LG8-ok : marquer() dans TEXTES_ETAT_COPIE
        self.etiquette_copie.setProperty(
            "role", "avertissement" if etat == self.ed.CONVERSION_PLUS_RECENTE else "secondaire")
        self.etiquette_copie.style().polish(self.etiquette_copie)
        self.bouton_original.setVisible(etat in (self.ed.MODIFIEE, self.ed.CONVERSION_PLUS_RECENTE))
        self._remplir_listes()
        self.liste_attente.clear()
        for changement in self.attente:
            texte = self._texte_changement(changement)
            self.liste_attente.addItem(texte)
            self.liste_attente.item(self.liste_attente.count() - 1).setToolTip(texte)
        self.bouton_annuler.setEnabled(bool(self.attente))
        self.bouton_enregistrer.setEnabled(bool(self.attente))
        self.bouton_bibliotheque.setEnabled(self.modele is not None)
        self.bouton_contact.setEnabled(self.modele is not None)
        self.etiquette_contacts.setText(self.texte_contacts())

    def _remplir_listes(self) -> None:
        piece = self.modele.pieces.get(self.piece) if self.modele and self.piece is not None else None
        if self.modele is None:
            self.etiquette_piece.setText("")
        elif self.piece is None:
            self.etiquette_piece.setText(tr("Choisissez une pièce (clic sur le modèle ou dans la liste)."))
        elif piece is None:
            self.etiquette_piece.setText(tr("Pièce {numero} : définie hors du fichier principal "
                                            "(#include), non modifiable ici.").format(numero=self.piece))
        elif not piece.modifiable:
            self.etiquette_piece.setText(tr("Pièce {numero} {titre} : non modifiable ({raison}).")
                                         .format(numero=piece.numero, titre=piece.titre, raison=piece.raison))
        else:
            self.etiquette_piece.setText(f"{piece.numero} · {piece.titre}")
        self._remplissage = True
        for champ, liste in self.listes.items():
            liste.clear()
            if piece is None or not piece.modifiable:
                liste.setEnabled(False)
                continue
            cartes = (self.modele.materiaux_avec(self.attente) if champ == "materiau"
                      else self.modele.proprietes)
            for identifiant, carte in sorted(cartes.items()):
                liste.addItem(carte.libelle(), identifiant)
            actuelle = self.modele.valeur_actuelle(piece.numero, champ)
            if actuelle not in cartes:
                liste.addItem(tr("{numero} (hors du fichier principal)").format(numero=actuelle), actuelle)
            voulue = next((c.nouveau for c in self.attente if isinstance(c, self.ed.Changement)
                           and (c.piece, c.champ) == (piece.numero, champ)), actuelle)
            liste.setCurrentIndex(max(0, liste.findData(voulue)))
            liste.setEnabled(True)
        self._remplissage = False

    def texte_contacts(self) -> str:
        """Contacts existants de la pièce désignée, dans le fichier (GM12, ED12)."""
        if self.modele is None or self.piece is None:
            return ""
        groupes, interfaces = self.ed.contacts_de_piece(self.modele.document.texte, self.piece)
        if not groupes:
            return tr("Aucune /SURF/PART ni /GRNOD/PART ne cite cette pièce.")
        lignes = [f"{g.mot_cle}/{g.identifiant} · {g.titre}" for g in groupes]
        if interfaces:
            lignes += [f"/INTER/{i.genre}/{i.identifiant} · {i.titre}" for i in interfaces]
        else:
            lignes.append(tr("Aucune interface ne cite ces groupes (lecture simple)."))
        return "\n".join(lignes)

    def _texte_changement(self, changement) -> str:
        if isinstance(changement, self.ed.AjoutEnsemble):
            if changement.genre == self.ed.GRNOD:
                return tr("Groupe de nœuds « {titre} » (/GRNOD/NODE {numero}, {nombre} nœud(s))").format(
                    titre=changement.titre, numero=changement.ids_de("GRNOD")[0], nombre=changement.nombre)
            return tr("Surface « {titre} » (/SURF/SEG {numero}, {nombre} face(s))").format(
                titre=changement.titre, numero=changement.ids_de("SURF")[0], nombre=changement.nombre)
        if isinstance(changement, self.ed.AjoutCondition):
            if changement.genre in self.ed.GENRES_DETONATION:
                quoi = (tr("Détonation ponctuelle") if changement.genre == self.ed.DETPOINT
                        else tr("Détonation plane"))
                famille = self.ed.DFS
            else:
                quoi = tr("Blocage") if changement.genre == self.ed.BCS else tr("Vitesse initiale")
                famille = changement.genre
            return tr("{quoi} « {titre} » sur {cible} (/{famille} {numero})").format(
                quoi=quoi, titre=changement.titre, cible=changement.cible,
                famille=famille, numero=changement.ids_de(famille)[0])
        if isinstance(changement, self.ed.AjoutContact):
            pieces = " ; ".join(f"{role} : {', '.join(str(n) for n in numeros)}"
                                for role, numeros in changement.pieces)
            return tr("Ajout du contact « {nom} » ({pieces})").format(nom=changement.nom, pieces=pieces)
        if isinstance(changement, self.ed.AjoutMateriau):
            texte = tr("Ajout du matériau {carte}").format(carte=changement.carte().libelle())
            if changement.ids_fonctions:
                texte += " " + tr("(+{nombre} fonction(s))").format(nombre=len(changement.ids_fonctions))
            return texte
        cartes = (self.modele.materiaux_avec(self.attente) if changement.champ == "materiau"
                  else self.modele.proprietes)
        ancien = self.modele.valeur_actuelle(changement.piece, changement.champ)
        quoi = tr("matériau") if changement.champ == "materiau" else tr("propriété")
        return tr("Pièce {piece} : {quoi} {ancien} → {nouveau}").format(
            piece=changement.piece, quoi=quoi, ancien=ancien, nouveau=cartes[changement.nouveau].libelle())

    # --- gestes ------------------------------------------------------------------

    def _choix(self, champ: str) -> None:
        if self._remplissage or self.modele is None or self.piece is None:
            return
        valeur = self.listes[champ].currentData()
        if valeur is None:
            return
        self.choisir(champ, int(valeur))

    def choisir(self, champ: str, valeur: int) -> bool:
        """Met en attente le changement du champ de la pièce désignée."""
        try:
            self.attente = self.modele.ajouter(self.attente, self.ed.Changement(self.piece, champ, valeur))
        except self.ed.ErreurEdition as erreur:
            self.etiquette_etat.setText(str(erreur))
            self.actualiser()
            return False
        self.etiquette_etat.setText("")
        self.actualiser()
        return True

    def annuler_choisie(self) -> None:
        """Retire la modification choisie dans la liste (la première sinon).

        Retirer un ajout de matériau retire aussi son affectation (GM11)."""
        rang = max(0, self.liste_attente.currentRow())
        if 0 <= rang < len(self.attente):
            self.attente = self.modele.retirer(self.attente, self.attente[rang])
        self.actualiser()

    def charger_ressources(self):
        """Catalogue, schéma et bibliothèque, chargés une fois (GM11)."""
        if self.ressources is None:
            self.ressources = self.fournir_ressources()
        else:
            from radcoeur import rad_ressources
            rad_ressources.relire_bibliotheque(self.ressources)   # RS4
        return self.ressources

    def ouvrir_bibliotheque(self) -> bool:
        """Boîte « Matériau de la bibliothèque », puis mise en attente (GM11)."""
        if self.modele is None:
            return False
        ressources = self.charger_ressources()
        if not ressources.materiaux_disponibles:
            self.etiquette_etat.setText(ressources.motif_materiaux)
            return False
        from bureau.hub_gui_materiau import BoiteMateriauBibliotheque
        boite = BoiteMateriauBibliotheque(ressources, self.modele, self.attente, self.piece, self)
        if not self.executer(boite) or boite.ajout is None:
            return False
        return self.ajouter_materiau(boite.ajout, boite.affecter)

    def ouvrir_contacts(self) -> bool:
        """Boîte « Contact de la bibliothèque », puis mise en attente (GM12)."""
        if self.modele is None:
            return False
        ressources = self.charger_ressources()
        if not ressources.contacts_disponibles:
            self.etiquette_etat.setText(ressources.motif_contacts)
            return False
        from bureau.hub_gui_contact import BoiteContactBibliotheque
        boite = BoiteContactBibliotheque(ressources, self.modele, self.attente, self.piece, self)
        if not self.executer(boite) or boite.ajout is None:
            return False
        try:
            self.attente = self.modele.ajouter(self.attente, boite.ajout)
        except self.ed.ErreurEdition as erreur:
            self.etiquette_etat.setText(str(erreur))
            return False
        self.etiquette_etat.setText("")
        self.actualiser()
        return True

    # --- GM13 : éditeurs des bibliothèques ---------------------------------------

    def atelier(self) -> AtelierModele:
        """Adaptateur des éditeurs partagés (BL1, BK8) sur les ressources."""
        return AtelierModele(self.charger_ressources(), self.chemin, self)

    def gerer_materiaux(self) -> bool:
        return self._gerer("materiaux")

    def gerer_contacts(self) -> bool:
        return self._gerer("contacts")

    def _gerer(self, cle: str) -> bool:
        try:
            self.atelier().gerer(cle, self.executer)
        except ErreurSimulHub as erreur:
            self.etiquette_etat.setText(str(erreur))
            return False
        self.etiquette_etat.setText("")
        return True

    def ouvrir_condition(self, genre: str, groupe: int | None = None, noeuds=None) -> bool:
        """Boîte « Blocage » ou « Vitesse initiale », puis mise en attente (GM15).

        `groupe` : /GRNOD existant choisi d'avance ; (GM16) `noeuds` : nœuds
        choisis à la souris ; sinon la pièce désignée.
        """
        if self.modele is None:
            return False
        from bureau.hub_gui_condition import BoiteCondition
        boite = BoiteCondition(self.modele, self.attente, genre, self.piece, self, groupe=groupe,
                               noeuds=noeuds)
        if not self.executer(boite) or boite.ajout is None:
            return False
        try:
            self.attente = self.modele.ajouter(self.attente, boite.ajout)
        except self.ed.ErreurEdition as erreur:
            self.etiquette_etat.setText(str(erreur))
            return False
        self.etiquette_etat.setText("")
        self.actualiser()
        return True

    def ouvrir_detonation(self, genre: str, groupe: int | None = None,
                          noeuds=None, materiau: int | str | None = None) -> bool:
        """Boîte « Détonation /DFS » (lot 1b), puis mise en attente (ED24).

        `groupe` : /GRNOD existant choisi d'avance ; `noeuds` : nœuds choisis
        à la souris ; `materiau` : ID explosif pré-rempli sinon déduit du modèle.
        """
        if self.modele is None:
            return False
        from bureau.hub_gui_detonation import BoiteDetonation
        boite = BoiteDetonation(self.modele, self.attente, genre, self,
                                groupe=groupe, noeuds=noeuds, materiau=materiau)
        if not self.executer(boite) or boite.ajout is None:
            return False
        try:
            self.attente = self.modele.ajouter(self.attente, boite.ajout)
        except self.ed.ErreurEdition as erreur:
            self.etiquette_etat.setText(str(erreur))
            return False
        self.etiquette_etat.setText("")
        self.actualiser()
        return True

    def ajouter_ensemble(self, genre: str, donnees) -> bool:
        """Demande un titre, compose un /GRNOD/NODE (`donnees` = nœuds) ou un
        /SURF/SEG (`donnees` = faces) et le met en attente (GM16, ED17)."""
        if self.modele is None:
            return False
        defaut = self.ed.TITRES_PAR_DEFAUT[genre]
        titre = self.saisir_titre(tr("Groupe de nœuds") if genre == self.ed.GRNOD else tr("Surface"),
                                  defaut)
        if titre is None:
            return False
        try:
            if genre == self.ed.GRNOD:
                ajout = self.ed.composer_groupe_noeuds(self.modele, self.attente, donnees, titre)
            else:
                ajout = self.ed.composer_surface(self.modele, self.attente, donnees, titre)
            self.attente = self.modele.ajouter(self.attente, ajout)
        except self.ed.ErreurEdition as erreur:
            self.etiquette_etat.setText(str(erreur))
            return False
        self.etiquette_etat.setText("")
        self.actualiser()
        return True

    def saisir_titre(self, quoi: str, defaut: str) -> str | None:
        """Titre de la carte (une ligne) ; None si l'utilisateur annule.
        Remplacée dans les tests."""
        from PySide6.QtWidgets import QInputDialog
        texte, ok = QInputDialog.getText(self, quoi, tr("Titre (une ligne, latin-1) :"), text=defaut)
        return texte if ok else None

    def executer(self, boite) -> bool:
        """Montre une boîte modale ; remplacée dans les tests."""
        return boite.exec() == QDialog.Accepted

    def ajouter_materiau(self, ajout, affecter: bool) -> bool:
        """Met l'ajout en attente, puis l'affectation à la pièce désignée."""
        try:
            attente = self.modele.ajouter(self.attente, ajout)
            if affecter and self.piece is not None:
                attente = self.modele.ajouter(
                    attente, self.ed.Changement(self.piece, "materiau", ajout.id_materiau))
        except self.ed.ErreurEdition as erreur:
            self.etiquette_etat.setText(str(erreur))
            return False
        self.attente = attente
        self.etiquette_etat.setText("")
        self.actualiser()
        return True

    def confirmer(self, titre: str, texte: str, details: str = "") -> bool:
        """Boîte de confirmation ; remplacée dans les tests (GM8)."""
        boite = QMessageBox(QMessageBox.Question, titre, texte,
                            QMessageBox.Save | QMessageBox.Cancel, self)
        if details:
            boite.setDetailedText(details)
        boite.setDefaultButton(QMessageBox.Cancel)
        return boite.exec() == QMessageBox.Save

    def demander(self, titre: str, texte: str) -> bool:
        """Question oui / non ; remplacée dans les tests."""
        return QMessageBox.question(self, titre, texte, QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.No) == QMessageBox.Yes

    def texte_apercu(self) -> str:
        """Lignes changées, avant puis après (GM8)."""
        lignes = []
        ajoutees = []
        for numero, avant, apres in self.modele.apercu(self.attente):
            if avant is None:                       # ligne ajoutée (ED8)
                ajoutees.append((numero, apres))
                continue
            lignes += [tr("Ligne {numero}").format(numero=numero), f"- {avant}", f"+ {apres}", ""]
        if ajoutees:
            lignes.append(tr("Lignes {debut} à {fin} ajoutées (avant /END)").format(
                debut=ajoutees[0][0], fin=ajoutees[-1][0]))
            lignes += [f"+ {texte}" for _numero, texte in ajoutees]
        return "\n".join(lignes)

    def enregistrer(self) -> Path | None:
        """Aperçu, confirmation, puis écriture protégée (GM8, ED4–ED6).

        Retourne le chemin de la sauvegarde, ou None si rien n'a été écrit.
        """
        if self.modele is None or not self.attente:
            return None
        try:
            details = self.texte_apercu()
        except self.ed.ErreurEdition as erreur:
            self.etiquette_etat.setText(str(erreur))
            return None
        texte = tr("Écrire {nombre} modification(s) dans {fichier} ?\n\nL'état actuel est "
                   "sauvegardé dans _radedit ; l'original de la conversion reste dans "
                   "_inp2rad. Une reconversion par inp2rad ne remplacera plus cette copie "
                   "de travail.").format(nombre=len(self.attente), fichier=self.chemin.name)
        if not self.confirmer(tr("Enregistrer le modèle"), texte, details):
            return None
        try:
            sauvegarde = self.modele.enregistrer(self.attente)
        except self.ed.ErreurConflit as erreur:                  # GM9
            if self.demander(tr("Fichier modifié ailleurs"),
                             str(erreur) + "\n\n" + tr("Recharger le modèle maintenant ?")):
                self.relire()
                self.recharger_vue()
            return None
        except self.ed.ErreurRadEdit as erreur:
            self.etiquette_etat.setText(str(erreur))
            return None
        self.attente = []
        self.recharger_vue()
        self.actualiser()
        self.etiquette_etat.setText(tr("Enregistré. État précédent : {chemin}")
                                    .format(chemin=sauvegarde or "—"))
        return sauvegarde

    def reprendre_original(self) -> Path | None:
        """Remplace la copie de travail par l'original de _inp2rad (GM10, ED6)."""
        texte = tr("Remplacer {fichier} par l'original de _inp2rad ?\n\nLa copie actuelle est "
                   "sauvegardée dans _radedit.").format(fichier=self.chemin.name)
        if self.attente:
            texte += "\n\n" + tr("Les modifications en attente seront abandonnées.")
        if not self.demander(tr("Reprendre l'original"), texte):
            return None
        try:
            sauvegarde = self.ed.reprendre_original(self.chemin)
        except self.ed.ErreurRadEdit as erreur:
            self.etiquette_etat.setText(str(erreur))
            return None
        self.relire()
        self.recharger_vue()
        self.etiquette_etat.setText(tr("Original repris. Copie précédente : {chemin}")
                                    .format(chemin=sauvegarde or "—"))
        return sauvegarde


# =============================================================================
# La page Modèle (GM6)
# =============================================================================

class PageModele(PageVue3D):
    """Page « Modèle » du rail : un sous-onglet par .rad ou .inp (GM6).

    Mêmes règles d'onglets que la page Vue 3D (U5, U6), dont elle hérite ;
    seuls les textes, les fichiers acceptés et l'onglet créé changent.
    """

    TITRE = ""                              # U26 : le rail dit déjà « Modèle »
    BULLE_OUVRIR = BULLE_OUVRIR
    AIDE_VIDE = AIDE_VIDE
    TITRE_DIALOGUE = TITRE_DIALOGUE
    FILTRE = FILTRE
    MESSAGE_MAUVAISE_PAGE = MESSAGE_MAUVAISE_PAGE
    ICONE = "modele"

    def accepte(self, chemin: Path) -> bool:
        """Vrai pour un .rad, un .inp ou un fichier CAO (GM18)."""
        return est_modele(chemin)

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        # GM19 : fichier modèle d'une CAO ; hub_gui pose la règle du .ini.
        self.regle_modele: Callable[[Path], Path] = lambda cao: Path(cao).with_suffix(".shm")
        # (2.1) .inp du mailleur, à côté du fichier modèle (I25, 4.13).
        self.regle_maillage: Callable[[Path], Path] = lambda modele: Path(modele).with_suffix(".inp")
        self._modeles_imposes: dict[Path, Path] = {}
        self.bouton_bibliotheques = QToolButton()
        self.bouton_bibliotheques.setText(tr("Bibliothèques"))
        self.bouton_bibliotheques.setPopupMode(QToolButton.InstantPopup)
        menu = QMenu(self.bouton_bibliotheques)
        menu.addAction(tr("Matériaux…"), lambda: self.gerer_bibliotheque("materiaux"))
        menu.addAction(tr("Contacts…"), lambda: self.gerer_bibliotheque("contacts"))
        menu.addAction(tr("Cartes préremplies…"), lambda: ouvrir_catalogue(self))
        self.bouton_bibliotheques.setMenu(menu)
        self.barre_fichiers.insertWidget(1, self.bouton_bibliotheques)
        self.onglets.currentChanged.connect(self._actualiser_bibliotheques)

    def _actualiser_bibliotheques(self, _indice):
        """Le Starter possède déjà son menu. Actualiser une fiche CAO au retour."""
        onglet = self.onglets.currentWidget()
        starter = isinstance(onglet, OngletModele) and onglet.edition is not None
        self.bouton_bibliotheques.setVisible(not starter)
        branche = getattr(onglet, "branche_modele", None)
        if branche is not None:
            branche.actualiser_bibliotheques()

    def gerer_bibliotheque(self, cle: str) -> bool:
        """GM20. Le bouton reste disponible sur la page vide et sur un .inp."""
        onglet = self.onglets.currentWidget()
        branche = getattr(onglet, "branche_modele", None)
        if branche is not None:
            return branche.ouvrir_bibliotheque(cle)
        if getattr(onglet, "edition", None) is not None:
            return onglet.ouvrir_bibliotheque(cle)
        try:
            return AtelierModele(_ressources_partagees(), None, self).gerer(cle)
        except ErreurSimulHub as erreur:
            QMessageBox.warning(self, tr("Bibliothèques"), str(erreur))
            return False

    def ouvrir(self, chemin: Path):
        """Comme PageVue3D.ouvrir ; un fichier modèle ouvre sa CAO (GM19)."""
        from bureau.hub_gui_vue3d import est_fichier_modele_simulhub
        chemin = Path(chemin)
        if est_fichier_modele_simulhub(chemin):
            from mailleur import hub_fichier_modele as fm
            try:
                cao = fm.lire(chemin).cao
            except fm.ErreurModele as erreur:
                self._avertir(tr("Ouverture impossible"), str(erreur))
                return None
            self._modeles_imposes[cao.resolve()] = chemin
            try:
                return super().ouvrir(cao)
            finally:
                self._modeles_imposes.pop(cao.resolve(), None)
        return super().ouvrir(chemin)

    def _creer_onglet(self, chemin: Path):
        if Path(chemin).suffix.lower() in (".rad", ".inp"):
            return OngletModele(chemin, fabrique_zone=self.fabrique_zone)
        from bureau.hub_gui_geometrie import OngletGeometrie             # GM18
        modele = self._modeles_imposes.get(Path(chemin).resolve()) or self.regle_modele(Path(chemin))
        return OngletGeometrie(chemin, fabrique_zone=self.fabrique_zone, chemin_modele=modele,
                               chemin_maillage=self.regle_maillage(Path(modele)))
