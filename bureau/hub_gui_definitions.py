# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_definitions.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.15 (2026-12-25 : formulation à un point signalée au bilan, ER6) ; 1.14 (2026-12-22, M9 : bilan cliquable, états dans l'arbre, fiches de branche et de pièce, GD15–GD18) ; 1.13 (2026-12-22, M6 : articulations, points entraînés, contrôle des jeux, GD14) ; 1.12 (2026-12-22, M6 : choix d'un type de contact, GD13) ; 1.11 (2026-12-22, M6 : rôles de contact sur des sélections, GD12) ; 1.10 (2026-12-21, rotations RBODY) ; 1.9 (2026-12-21, repères cartésiens fixes) ; 1.7 (2026-12-21 : contrôles communs au bilan CAO et à l’export natif) ; 1.6 (2026-12-20, import depuis les fiches CAO) ; 1.5 (2026-12-20, propriétés solides et paramètres d'étude) ; 1.4 (rôles de contact et symboles en 3D) ; 1.3 (export natif Starter et Engine) ; 1.2 (affectations orphelines) ; 1.1 (2026-12-20 : points de référence et liaisons rigides, GD9–GD10) ;
          1.0 (2026-12-19 : onglet Modèle de l'onglet CAO, GD1–GD8)
================================================================================

ROLE DU MODULE
--------------
L'onglet d'arbre « Modèle » de l'onglet CAO (bureau/hub_gui_geometrie) :
matériaux, conditions aux limites, conditions initiales et contacts POSÉS
SUR LA CAO (pièces, sélections nommées), rangés dans le fichier modèle .shm
(choix de Louis du 2026-12-19), puis « Générer les deux .rad » à partir
du maillage en mémoire et des définitions.
M5 (2026-12-21) Le profil est copié à la création ou au changement de matériau.

    Modèle (arbre)                 fiche à droite
    Pièces                         MATÉRIAU : nom, actif, matériau de la
      Plaque     S355 essai          bibliothèque, loi, viscosité, rupture,
    Matériaux                        pièces cochées
      Matériau 1                   CONDITION : pièces OU sélection,
    Conditions aux limites           degrés bloqués / vitesse (unités du
      Blocage 1                      starter : Mg, mm, s)
    Conditions initiales           CONTACT : recette, pièces par rôle
      Vitesse initiale 1           STARTER : état, problèmes, bouton
    Contacts
    Starter

PLACE DANS L'ARCHITECTURE
-------------------------
    mailleur/hub_definitions_cao.py   données, validation, application (DC1–DC9)
    mailleur/hub_export_rad.py        generer (Starter et Engine)
    bureau/hub_gui_definitions.py     CE MODULE : arbre, fiches, tâche de fond
    bureau/hub_gui_geometrie.py       l'onglet CAO qui crée cette branche (GG21)

INVARIANTS
----------
GD1 Aucune logique métier ici (G1) : tout passe par hub_definitions_cao.
    Ce module affiche, transmet, et range `Definitions.en_dict()` dans
    `onglet.modele.definitions` à chaque changement (modèle « modifié »,
    comme une sélection : GG10).
GD2 Une fiche s'applique tout de suite (GG20) ; clic droit : Désactiver /
    Activer, Dupliquer (copie désactivée pour un matériau, DC3), Supprimer ;
    sur une branche : les « Nouveau … ».
GD3 Les problèmes de validation (DC3) sont dits sur la ligne (⚠ + bulle)
    et dans la fiche Starter ; « Générer les deux .rad » est refusé tant qu'il
    en reste, avec la liste.
GD4 RESSOURCES (catalogue, bibliothèques de RadEdit) lues une fois à la
    première fiche qui en a besoin (GM11 de hub_gui_modele) ; un motif
    d'indisponibilité est montré dans la fiche, jamais une exception.
GD5 « Générer les deux .rad » : maillage à jour exigé (GG14) ; la génération
    native et la publication des deux fichiers tournent dans un fil
    (TacheStarter) : l'interface ne se fige pas.
GD6 DC8 : une copie de travail RETOUCHÉE depuis la dernière écriture par
    SimulHub n'est remplacée qu'après une question (Remplacer / Annuler) ;
    l'ancienne est sauvegardée dans `_radedit/`, le chemin est dit.
GD7 Choisir une ligne montre ses pièces dans la vue (faces choisies) ;
    choisir une condition sur sélection montre les faces de la sélection.
GD8 Renommer / supprimer une sélection nommée est suivi (DC9), appelé par
    l'onglet.
GD9 (1.1) POINTS DE RÉFÉRENCE (DC10) : fiche nom, actif, « par
    coordonnées » (X, Y, Z dans les unités de la CAO) ou « au centre d'une
    sélection » ; tous les points actifs placés par coordonnées sont
    montrés en orange dans la vue (VG10). Une condition peut viser un point
    de référence : il figure dans la liste des sélections de sa fiche.
GD10 (1.1) LIAISONS RIGIDES (DC11, choix de Louis : /RBODY, /RBE2, /RBE3) :
    fiche genre, point de référence, sélections cochées, degrés de liberté
    (/RBE2, /RBE3 seulement).
GD12 (1.11, M6) Un rôle de contact reçoit des pièces cochées OU une sélection
    nommée (DC16). « Affecter les faces ou nœuds choisis » reprend la
    sélection exacte du choix 3D, ou en crée une. Les contrôles lus dans le
    maillage (hub_liaisons) sont gardés tant que ni lui, ni les définitions,
    ni les sélections, ni les recettes ne changent.
GD13 (1.12, M6, demande de Louis du 2026-12-22) L'utilisateur choisit un TYPE
    DE CONTACT de sa bibliothèque, modélisé par une ou plusieurs interfaces
    (K17 de rad_contacts). La fiche dit lesquelles. Aucun type n'est choisi à
    sa place : « Nouveau contact » ouvre la liste (hub_gui_type_contact) dès
    qu'il y en a plusieurs. Les valeurs d'indicateur absentes des choix du
    .cfg sont signalées sans bloquer (K18).
GD14 (1.13, M6) ARTICULATIONS ET RESSORTS (DC18) : fiche dans
    hub_gui_articulations. La fiche d'un /RBODY coche ses points entraînés
    (DC17). « Contrôler les jeux » mesure à la demande (hub_jeux) et choisit
    dans la vue les nœuds déjà dans la matière ; rien n'est corrigé.
GD15 (1.14, M9) UN SEUL BILAN PAR GESTE : `_bilan` appelle `problemes_export`
    une fois, marque les lignes, les branches et les onglets, puis donne les
    mêmes motifs à l'atelier Calcul et au bandeau. Aucun autre appel pour
    l'affichage ; `ecrire_starter` recontrôle.
GD16 (1.14) CIBLE D'UN AJOUT : EC3 (`edition.cible`). Depuis un menu
    (`nouvelle_condition`), des faces, points, nœuds ou éléments sans nom sont
    d'abord nommés ; la pièce entière n'est jamais prise à leur place.
GD17 (1.14) Deux lignes d'une même famille ne portent pas le même nom : la
    saisie est refusée, avec le motif dans le bandeau. Un ancien fichier qui
    en contient reste lisible et modifiable.
GD18 (1.14) Une branche montre ses ajouts possibles, une pièce ce qui lui est
    affecté. La suppression demandée par l'utilisateur est confirmée (GG26),
    puis la branche de la famille reste choisie.
GD11 Les propriétés solides utilisent la même sélection que les matériaux.
    La topologie est recalculée seulement quand le maillage change.
================================================================================
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QThread, Qt, Slot
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton, QRadioButton, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget,
)

from bureau import hub_theme
from bureau.hub_gui_arbres import desactiver_ligne, etat_arbre, restaurer_arbre, touches_arbre
from bureau.hub_gui_articulations import FicheArticulation
from bureau.hub_gui_proprietes import FichePropriete, dialogue_parametres
from bureau.hub_gui_bilan import Motif, rattacher
from bureau.hub_gui_regroupement import BILAN, groupe
from bureau.hub_gui_type_contact import BoiteTypeContact, choix_de_recette, modelise_par
from mailleur import hub_proprietes as hp
from coeur.hub_langue import marquer, tr
from mailleur import hub_articulations as ha, hub_jeux as hj
from mailleur import hub_definitions_cao as dc, hub_export_rad as export, hub_liaisons as hl

__version__ = "1.15"

ROLE = Qt.UserRole
# Clés des lignes de l'arbre : (genre, rang) ; branches : (BRANCHE, nom).
ARTICULATION = "m_articulation"
BRANCHE, PIECE, MATERIAU, CONDITION, CONTACT, STARTER, REFERENCE, RIGIDE = (
    "m_branche", "m_piece", "m_materiau", "m_condition", "m_contact", "m_starter", "m_reference", "m_rigide")
PROPRIETE = "m_propriete"
LIBELLES_BRANCHES = {
    "pieces": marquer("Pièces"), "materiaux": marquer("Matériaux"),
    "proprietes": marquer("Propriétés solides"),
    dc.BCS: marquer("Conditions aux limites"), dc.INIVEL: marquer("Conditions initiales"),
    "contacts": marquer("Contacts"), "references": marquer("Points de référence"),
    "rigides": marquer("Liaisons rigides"), "articulations": marquer("Articulations et ressorts")}
# Branche où se range chaque genre de ligne (les conditions : `_branche_de`).
BRANCHES = {PIECE: "pieces", MATERIAU: "materiaux", PROPRIETE: "proprietes", CONTACT: "contacts",
            REFERENCE: "references", RIGIDE: "rigides", ARTICULATION: "articulations"}
ALERTE = "⚠"
LIBELLES_RIGIDES = {dc.RBODY: marquer("Corps rigide (/RBODY)"), dc.RBE2: marquer("Liaison cinématique (/RBE2)"),
                    dc.RBE3: marquer("Répartition (/RBE3)")}
DDL = ("Tx", "Ty", "Tz", "Wx", "Wy", "Wz")


class TacheStarter(QThread):
    """Les widgets restent dans le fil principal. Un seul instantané pour la paire."""

    def __init__(self, parametres, parent):
        super().__init__(parent)
        self.parametres = parametres
        self.rendu, self.message = None, ""

    def run(self):
        try:
            self.rendu = export.generer(**self.parametres)
        except Exception as erreur:  # la frontière du fil doit toujours rendre la main
            self.message = str(erreur)
        finally:
            self.parametres.clear()


class BrancheModele(QObject):
    """Arbre « Modèle » et ses fiches, posés dans l'onglet CAO `onglet` (GD1–GD8).

    `ressources` : rad_ressources.Ressources (tests) ; None = lues au besoin (GD4).
    """

    def __init__(self, onglet, ressources=None) -> None:
        super().__init__(onglet)
        self.onglet = onglet
        self._ressources = ressources
        self.definitions = dc.Definitions()
        self.courante = (BRANCHE, "pieces")
        self._lignes: dict = {}
        self._remplissage = False
        self.tache: TacheStarter | None = None
        self.dernier_rapport = ""
        self.arbre = QTreeWidget()
        self.arbre.setHeaderLabels([tr("Modèle"), ""])
        entete = self.arbre.header()
        entete.setStretchLastSection(False)
        entete.setSectionResizeMode(0, QHeaderView.Stretch)
        entete.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.arbre.setContextMenuPolicy(Qt.CustomContextMenu)
        self.arbre.customContextMenuRequested.connect(self._menu)
        self.arbre.itemSelectionChanged.connect(self._ligne_choisie)
        touches_arbre(self.arbre, lambda: self.renommer(self.courante),
                      lambda: self.demander_suppression(self.courante))
        self.motifs: list[Motif] = []                                      # GD15, dernier bilan
        self._avis = ""                                                    # GD17, dit dans le bandeau
        self.fiche_materiau = self._construire_fiche_materiau()
        self.solide = FichePropriete(self)
        self.fiche_condition = self._construire_fiche_condition()
        self.fiche_contact = self._construire_fiche_contact()
        self.fiche_reference = self._construire_fiche_reference()          # GD9
        self.fiche_rigide = self._construire_fiche_rigide()                # GD10
        self.articulation = FicheArticulation(self)                        # GD14
        self.fiche_starter = self._construire_fiche_starter()
        self.fiche_apercu = self._construire_fiche_apercu()                # GD18
        self._champs_nom = {MATERIAU: self.champ_nom_materiau, PROPRIETE: self.solide.nom,
                            CONDITION: self.champ_nom_condition, CONTACT: self.champ_nom_contact,
                            REFERENCE: self.champ_nom_reference, RIGIDE: self.champ_nom_rigide,
                            ARTICULATION: self.articulation.nom}

    # --- ressources (GD4) ----------------------------------------------------------------

    def ressources(self):
        """Ressources de composition, lues une fois (GD4)."""
        if self._ressources is None:
            from bureau.hub_gui_modele import _ressources_partagees
            self._ressources = _ressources_partagees()
        return self._ressources

    def ouvrir_bibliotheque(self, cle: str) -> bool:
        """GM20. La gestion est indépendante de la ligne ou du choix 3D."""
        from bureau.hub_gui_modele import AtelierModele
        from coeur.hub_core import ErreurSimulHub
        try:
            atelier = AtelierModele(self.ressources(), None, self.onglet)
            atelier.contacts_cites = self._contacts_cites
            atelier.gerer(cle)
        except ErreurSimulHub as erreur:
            QMessageBox.warning(self.onglet, tr("Bibliothèques"), str(erreur))
            return False
        self.actualiser_bibliotheques()
        return True

    def _contacts_cites(self) -> dict[str, list[str]]:
        """{type de contact: contacts de l'étude ouverte qui l'emploient} (BK14)."""
        cites: dict[str, list[str]] = {}
        for c in self.definitions.contacts:
            cites.setdefault(c["recette"], []).append(c["nom"])
        return cites

    def actualiser_bibliotheques(self):
        """Actualiser la liste visible sans changer de fiche ni choisir à la place de l'utilisateur."""
        if self._remplissage or self.courante[0] not in (MATERIAU, CONTACT):
            return
        if self.onglet.fiches.currentWidget() not in (self.fiche_materiau, self.fiche_contact):
            return
        self.poser_fiche()

    def _avec_bibliotheque(self, choix, cle):
        ligne = QHBoxLayout()
        ligne.addWidget(choix, 1)
        bouton = QPushButton(tr("Gérer…"))
        bouton.setToolTip(tr("Ouvrir la bibliothèque pour importer, exporter ou modifier ses entrées."))
        bouton.clicked.connect(lambda: self.ouvrir_bibliotheque(cle))
        ligne.addWidget(bouton)
        return ligne

    def _materiaux_bib(self) -> list:
        return list(getattr(self.ressources(), "materiaux", None) or [])

    def _recettes(self) -> list:
        bibliotheque = getattr(self.ressources(), "contacts", None)
        return list(bibliotheque.contacts) if bibliotheque is not None else []

    # --- construction des fiches ------------------------------------------------------------

    def _fiche(self, titre: str):
        fiche, disposition, _ = self.onglet._fiche(titre)
        formulaire = QFormLayout()
        disposition.addLayout(formulaire)
        return fiche, disposition, formulaire

    @staticmethod
    def _liste_pieces() -> QListWidget:
        liste = QListWidget()
        liste.setMinimumHeight(110)
        return liste

    def _construire_fiche_materiau(self) -> QWidget:
        fiche, disposition, formulaire = self._fiche(tr("MATÉRIAU"))
        self.champ_nom_materiau = QLineEdit()
        self.champ_nom_materiau.editingFinished.connect(self._fiche_materiau_changee)
        formulaire.addRow(tr("Nom"), self.champ_nom_materiau)
        self.case_actif_materiau = QCheckBox(tr("Active"))
        self.case_actif_materiau.toggled.connect(self._fiche_materiau_changee)
        formulaire.addRow("", self.case_actif_materiau)
        self.choix_materiau = QComboBox()
        self.choix_materiau.currentIndexChanged.connect(self._materiau_bib_change)
        formulaire.addRow(tr("Bibliothèque"), self._avec_bibliotheque(self.choix_materiau, "materiaux"))
        self.choix_loi = QComboBox()
        self.choix_loi.currentIndexChanged.connect(self._loi_changee)
        formulaire.addRow(tr("Loi"), self.choix_loi)
        self.choix_viscosite = QComboBox()
        self.choix_viscosite.currentIndexChanged.connect(self._fiche_materiau_changee)
        formulaire.addRow(tr("Viscosité"), self.choix_viscosite)
        self.choix_rupture = QComboBox()
        self.choix_rupture.currentIndexChanged.connect(self._fiche_materiau_changee)
        formulaire.addRow(tr("Rupture"), self.choix_rupture)
        self.bouton_materiau = QPushButton()
        self.bouton_materiau.clicked.connect(self.modifier_parametres)
        disposition.addWidget(self.bouton_materiau)
        self.onglet._surtitre(disposition, tr("PIÈCES"))
        self.liste_pieces_materiau = self._liste_pieces()
        self.liste_pieces_materiau.itemChanged.connect(self._fiche_materiau_changee)
        disposition.addWidget(self.liste_pieces_materiau)
        self.etiquette_materiau = self.onglet._texte(disposition, note=True)
        disposition.addStretch(1)
        self.onglet.fiches.addWidget(fiche)
        return fiche

    def _construire_fiche_condition(self) -> QWidget:
        fiche, disposition, formulaire = self._fiche(tr("CONDITION"))
        self.titre_condition = disposition.itemAt(0).widget()
        self.champ_nom_condition = QLineEdit()
        self.champ_nom_condition.editingFinished.connect(self._fiche_condition_changee)
        formulaire.addRow(tr("Nom"), self.champ_nom_condition)
        self.case_actif_condition = QCheckBox(tr("Active"))
        self.case_actif_condition.toggled.connect(self._fiche_condition_changee)
        formulaire.addRow("", self.case_actif_condition)
        self.radio_pieces = QRadioButton(tr("Sur des pièces"))
        self.radio_selection = QRadioButton(tr("Sur une sélection nommée"))
        self.radio_pieces.toggled.connect(self._fiche_condition_changee)
        formulaire.addRow(tr("Cible"), self.radio_pieces)
        formulaire.addRow("", self.radio_selection)
        self.choix_selection_condition = QComboBox()
        self.choix_selection_condition.currentIndexChanged.connect(self._fiche_condition_changee)
        formulaire.addRow(tr("Sélection"), self.choix_selection_condition)
        self.liste_pieces_condition = self._liste_pieces()
        self.liste_pieces_condition.itemChanged.connect(self._fiche_condition_changee)
        disposition.addWidget(self.liste_pieces_condition)
        from bureau.hub_gui_reperes import BoutonRepere
        self.repere_condition = BoutonRepere(self.onglet)
        self.repere_condition.modifie.connect(self._fiche_condition_changee)
        disposition.addWidget(self.repere_condition)
        # Blocage : six cases ; vitesse : trois champs (DC5 : unités du starter).
        self.bloc_ddl = QWidget()
        grille = QGridLayout(self.bloc_ddl)
        grille.setContentsMargins(0, 0, 0, 0)
        self.cases_ddl = []
        for i, nom in enumerate(DDL):
            case = QCheckBox(nom)
            case.toggled.connect(self._fiche_condition_changee)
            grille.addWidget(case, i // 3, i % 3)
            self.cases_ddl.append(case)
        disposition.addWidget(self.bloc_ddl)
        self.bloc_vitesse = QWidget()
        rangee = QFormLayout(self.bloc_vitesse)
        rangee.setContentsMargins(0, 0, 0, 0)
        self.champs_vitesse = []
        for nom in ("Vx", "Vy", "Vz"):
            champ = QLineEdit()
            champ.setPlaceholderText("0")
            champ.editingFinished.connect(self._fiche_condition_changee)
            rangee.addRow(nom + " (mm/s)", champ)
            self.champs_vitesse.append(champ)
        disposition.addWidget(self.bloc_vitesse)
        self.etiquette_condition = self.onglet._texte(disposition, note=True)
        disposition.addStretch(1)
        self.onglet.fiches.addWidget(fiche)
        return fiche

    def _construire_fiche_contact(self) -> QWidget:
        fiche, disposition, formulaire = self._fiche(tr("CONTACT"))
        self.champ_nom_contact = QLineEdit()
        self.champ_nom_contact.editingFinished.connect(self._fiche_contact_changee)
        formulaire.addRow(tr("Nom"), self.champ_nom_contact)
        self.case_actif_contact = QCheckBox(tr("Active"))
        self.case_actif_contact.toggled.connect(self._fiche_contact_changee)
        formulaire.addRow("", self.case_actif_contact)
        self.choix_recette = QComboBox()
        # Un nom de type long ne doit pas élargir la fiche.
        self.choix_recette.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.choix_recette.setMinimumContentsLength(16)
        self.choix_recette.currentIndexChanged.connect(self._recette_changee)
        formulaire.addRow(tr("Type de contact"), self._avec_bibliotheque(self.choix_recette, "contacts"))
        self.etiquette_type = self.onglet._texte(disposition, note=True)       # GD13
        self.bouton_contact = QPushButton()
        self.bouton_contact.clicked.connect(self.modifier_parametres)
        disposition.addWidget(self.bouton_contact)
        self.zone_roles = QVBoxLayout()
        disposition.addLayout(self.zone_roles)
        self.bouton_jeux = QPushButton(tr("Contrôler les jeux"))                  # GD14
        self.bouton_jeux.setToolTip(tr("Estime sur le maillage les pénétrations et le jeu mini avant calcul."))
        self.bouton_jeux.clicked.connect(lambda: self.controler_jeux())
        disposition.addWidget(self.bouton_jeux)
        self.etiquette_jeux = self.onglet._texte(disposition, note=True)
        self.listes_roles: dict[str, QListWidget] = {}
        self.cibles_roles: dict[str, QComboBox] = {}
        self.etiquette_contact = self.onglet._texte(disposition, note=True)
        disposition.addStretch(1)
        self.onglet.fiches.addWidget(fiche)
        return fiche

    def _construire_fiche_reference(self) -> QWidget:
        fiche, disposition, formulaire = self._fiche(tr("POINT DE RÉFÉRENCE"))
        self.champ_nom_reference = QLineEdit()
        self.champ_nom_reference.editingFinished.connect(self._fiche_reference_changee)
        formulaire.addRow(tr("Nom"), self.champ_nom_reference)
        self.case_actif_reference = QCheckBox(tr("Active"))
        self.case_actif_reference.toggled.connect(self._fiche_reference_changee)
        formulaire.addRow("", self.case_actif_reference)
        self.radio_coordonnees = QRadioButton(tr("Par coordonnées"))
        self.radio_centre = QRadioButton(tr("Au centre d'une sélection"))
        self.radio_coordonnees.toggled.connect(self._fiche_reference_changee)
        formulaire.addRow(tr("Placement"), self.radio_coordonnees)
        formulaire.addRow("", self.radio_centre)
        self.champs_xyz = []
        for nom in ("X", "Y", "Z"):
            champ = QLineEdit()
            champ.setPlaceholderText("0")
            champ.editingFinished.connect(self._fiche_reference_changee)
            formulaire.addRow(nom, champ)
            self.champs_xyz.append(champ)
        self.choix_selection_reference = QComboBox()
        self.choix_selection_reference.currentIndexChanged.connect(self._fiche_reference_changee)
        formulaire.addRow(tr("Sélection"), self.choix_selection_reference)
        self.bouton_point_choisi = QPushButton(tr("Prendre le point choisi"))
        self.bouton_point_choisi.setToolTip(tr("Coordonnées du point CAO choisi dans la vue (mode Points)."))
        self.bouton_point_choisi.clicked.connect(self.prendre_point_choisi)
        disposition.addWidget(self.bouton_point_choisi)
        self.etiquette_reference = self.onglet._texte(disposition, note=True)
        disposition.addStretch(1)
        self.onglet.fiches.addWidget(fiche)
        return fiche

    def _construire_fiche_rigide(self) -> QWidget:
        fiche, disposition, formulaire = self._fiche(tr("LIAISON RIGIDE"))
        self.champ_nom_rigide = QLineEdit()
        self.champ_nom_rigide.editingFinished.connect(self._fiche_rigide_changee)
        formulaire.addRow(tr("Nom"), self.champ_nom_rigide)
        self.case_actif_rigide = QCheckBox(tr("Active"))
        self.case_actif_rigide.toggled.connect(self._fiche_rigide_changee)
        formulaire.addRow("", self.case_actif_rigide)
        self.choix_genre_rigide = QComboBox()
        for genre, libelle in LIBELLES_RIGIDES.items():
            self.choix_genre_rigide.addItem(tr(libelle), genre)  # LG8-ok : marquer()
        self.choix_genre_rigide.currentIndexChanged.connect(self._fiche_rigide_changee)
        formulaire.addRow(tr("Genre"), self.choix_genre_rigide)
        self.choix_reference_rigide = QComboBox()
        self.choix_reference_rigide.currentIndexChanged.connect(self._fiche_rigide_changee)
        formulaire.addRow(tr("Point de référence"), self.choix_reference_rigide)
        self.onglet._surtitre(disposition, tr("SÉLECTIONS LIÉES"))
        self.liste_selections_rigide = QListWidget()
        self.liste_selections_rigide.setMinimumHeight(110)
        self.liste_selections_rigide.itemChanged.connect(self._fiche_rigide_changee)
        disposition.addWidget(self.liste_selections_rigide)
        self.titre_points_rigide = QLabel(tr("POINTS ENTRAÎNÉS"))                 # DC17
        self.titre_points_rigide.setProperty("role", "surtitre")
        disposition.addWidget(self.titre_points_rigide)
        self.liste_points_rigide = QListWidget()
        self.liste_points_rigide.setMinimumHeight(70)
        self.liste_points_rigide.setToolTip(tr("Autres points de référence portés par ce corps, pour y attacher une "
                                               "articulation ou un ressort."))
        self.liste_points_rigide.itemChanged.connect(self._fiche_rigide_changee)
        disposition.addWidget(self.liste_points_rigide)
        self.bloc_ddl_rigide = QWidget()
        grille = QGridLayout(self.bloc_ddl_rigide)
        grille.setContentsMargins(0, 0, 0, 0)
        self.cases_ddl_rigide = []
        for i, nom in enumerate(DDL):
            case = QCheckBox(nom)
            case.toggled.connect(self._fiche_rigide_changee)
            grille.addWidget(case, i // 3, i % 3)
            self.cases_ddl_rigide.append(case)
        disposition.addWidget(self.bloc_ddl_rigide)
        self.etiquette_rigide = self.onglet._texte(disposition, note=True)
        disposition.addStretch(1)
        self.onglet.fiches.addWidget(fiche)
        return fiche

    def _construire_fiche_starter(self) -> QWidget:
        fiche, disposition, _formulaire = self._fiche(tr("STARTER"))
        self.etiquette_starter = self.onglet._texte(disposition)
        self.bouton_starter_fiche = QPushButton(tr("Générer les deux .rad"))
        self.bouton_starter_fiche.setProperty("role", "primaire")
        self.bouton_starter_fiche.clicked.connect(lambda: self.ecrire_starter())
        disposition.addWidget(self.bouton_starter_fiche)
        self.etiquette_rapport = self.onglet._texte(disposition, note=True)
        disposition.addStretch(1)
        self.onglet.fiches.addWidget(fiche)
        return fiche

    def _construire_fiche_apercu(self) -> QWidget:
        """Fiche d'une branche ou d'une pièce : un texte et des gestes (GD18)."""
        fiche, disposition, self.titre_apercu = self.onglet._fiche("")
        self.etiquette_apercu = self.onglet._texte(disposition)
        self.zone_gestes = QVBoxLayout()
        disposition.addLayout(self.zone_gestes)
        disposition.addStretch(1)
        self.onglet.fiches.addWidget(fiche)
        return fiche

    # --- données (GD1) ------------------------------------------------------------------------

    def charger(self) -> None:
        """Définitions lues dans le fichier modèle (après chaque lecture de la géométrie)."""
        modele = self.onglet.modele
        try:
            self.definitions = dc.Definitions.de_dict(modele.definitions if modele is not None else None)
            self.erreur_lecture = ""
        except dc.ErreurDefinitions as erreur:
            self.definitions = dc.Definitions()
            self.erreur_lecture = self.dernier_rapport = str(erreur)
        self.remplir()

    @groupe
    def _ranger(self) -> None:
        """GD1 : dans le .shm (en mémoire), modèle modifié, arbre redessiné."""
        if self.onglet.modele is None:
            return
        self.onglet.modele.definitions = self.definitions.en_dict()
        self.onglet._marquer_modifie()
        self.onglet._maj_modele()
        self.remplir()

    def _nom_saisi(self, champ: QLineEdit, ligne: dict) -> str:
        """Nom à garder pour `ligne` ; le champ est remis si la saisie est refusée (GD17)."""
        ancien, nom = ligne["nom"], champ.text().strip()
        self._avis = ""
        if nom != ancien and nom.lower() in {l["nom"].lower() for l in self._liste(self.courante[0]) if l is not ligne}:
            self._avis = tr("Nom refusé : « {nom} » est déjà pris.").format(nom=nom)
            nom = ""
        if not nom:
            champ.setText(ancien)
        return nom or ancien

    def _pieces(self) -> dict:
        geometrie = self.onglet.geometrie
        return dict(geometrie.pieces) if geometrie is not None else {}

    def _noms_selections(self) -> list[str]:
        modele = self.onglet.modele
        return [s.nom for s in modele.selections] if modele is not None else []

    def _analyse_maillage(self):
        """ER2 : analyser une fois chaque maillage affiché (pas à chaque clic)."""
        o = self.onglet
        if o.maillage is None:
            self._cle_types = None
            return None, ""
        pieces = set(self._pieces())
        cle = id(o.maillage), o.empreinte_maillage, tuple(sorted(pieces))
        if getattr(self, "_cle_types", None) != cle:
            self._types, self._motif_maillage = None, ""
            try:
                export.controler(o.maillage, pieces)
                self._types = hp.types_par_piece(o.maillage)
            except ValueError as exc:
                self._motif_maillage = str(exc)
            self._cle_types = cle
        return self._types, self._motif_maillage

    def problemes(self) -> list[str]:
        """Motifs DC3 avec la géométrie et les sélections actuelles."""
        types, motif = self._analyse_maillage()
        problemes = self.definitions.problemes(set(self._pieces()), self._noms_selections(), types)
        if motif:
            problemes.append(motif)
        modele = self.onglet.modele
        if modele is not None:
            problemes += modele.problemes_identites()
            problemes += modele.problemes_maillage()
            if getattr(self, "erreur_lecture", ""):
                problemes.append(self.erreur_lecture)
            cibles = self._noms_selections() + [r["nom"] for r in self.definitions.references if r["actif"]]
            surfaces = {s.nom for s in modele.selections if s.faces and not s.points and not s.pieces and not s.de_maillage() and not s.a_reparer()}
            problemes += modele.calcul.problemes(self.onglet.chemin_maillage.stem, cibles, surfaces,
                                                self.definitions.pivots(),
                                                elements=export.elements_historiques(self.onglet.maillage, modele.selections)
                                                if self.onglet.maillage is not None else None,
                                                contacts={c["nom"] for c in self.definitions.contacts if c["actif"]})
            if types is not None:
                problemes += export.problemes_ams(modele.calcul, self.definitions, types)
        return problemes

    def _liste(self, genre: str) -> list[dict]:
        return {PROPRIETE: self.definitions.proprietes, MATERIAU: self.definitions.materiaux, CONDITION: self.definitions.conditions,
                CONTACT: self.definitions.contacts, REFERENCE: self.definitions.references,
                RIGIDE: self.definitions.rigides, ARTICULATION: self.definitions.articulations}[genre]

    def ligne(self, cle) -> dict | None:
        """La définition d'une clé (genre, rang), ou None."""
        genre, rang = cle
        if genre not in (PROPRIETE, MATERIAU, CONDITION, CONTACT, REFERENCE, RIGIDE, ARTICULATION):
            return None
        liste = self._liste(genre)
        return liste[rang] if 0 <= rang < len(liste) else None

    # --- arbre (GD3) -------------------------------------------------------------------------

    def remplir(self) -> None:
        """Redessine l'arbre Modèle et garde la ligne choisie."""
        self._remplissage = True
        repli = etat_arbre(self.arbre)
        self.arbre.clear()
        self._lignes = {}

        def ligne(parent, textes, cle, active=True):
            item = QTreeWidgetItem(parent, [str(t) for t in textes])
            item.setData(0, ROLE, cle)
            item.setData(1, ROLE, str(textes[1]))            # texte sans alerte, repris par `_marquer`
            item.setToolTip(0, textes[0])
            if not active:
                desactiver_ligne(item)
            self._lignes[cle] = item
            return item

        branches = {}
        for cle, libelle in LIBELLES_BRANCHES.items():
            branches[cle] = ligne(self.arbre, [tr(libelle), ""], (BRANCHE, cle))  # LG8-ok : marquer()
        for tag, piece in sorted(self._pieces().items()):
            porteur = self.definitions.materiau_de_piece(tag)
            ligne(branches["pieces"], [piece.nom, porteur["nom"] if porteur else "—"], (PIECE, tag))
        for i, m in enumerate(self.definitions.materiaux):
            ligne(branches["materiaux"], [m["nom"], m["materiau"] or "?"], (MATERIAU, i), m["actif"])
        for i, p in enumerate(self.definitions.proprietes):
            code = p["reglages"]["Isolid"]
            detail = f"Isolid {code}" if code else tr("Automatique")
            ligne(branches["proprietes"], [p["nom"], detail], (PROPRIETE, i), p["actif"])
        for i, c in enumerate(self.definitions.conditions):
            cible = c["selection"] or tr("{n} pièce(s)").format(n=len(c["pieces"]))
            ligne(branches[self._branche_de((CONDITION, i))], [c["nom"], cible], (CONDITION, i), c["actif"])
        for i, c in enumerate(self.definitions.contacts):
            ligne(branches["contacts"], [c["nom"], c["recette"] or "?"], (CONTACT, i), c["actif"])
        for i, r in enumerate(self.definitions.references):                          # GD9
            ligne(branches["references"], [r["nom"], r["selection"] if r["mode"] == dc.CENTRE
                                           else "(" + ", ".join(v or "0" for v in r["xyz"]) + ")"],
                  (REFERENCE, i), r["actif"])
        for i, r in enumerate(self.definitions.rigides):                             # GD10
            ligne(branches["rigides"], [r["nom"], f"/{r['genre']} · {r['reference'] or '?'}"], (RIGIDE, i), r["actif"])
        for i, l in enumerate(self.definitions.articulations):                       # GD14
            ligne(branches["articulations"], [l["nom"], tr(ha.LIBELLES.get(l["genre"], l["genre"]))],  # LG8-ok
                  (ARTICULATION, i), l["actif"])
        for item in branches.values():
            compte = str(item.childCount() or "")
            item.setText(1, compte)
            item.setData(1, ROLE, compte)
        ligne(self.arbre, [tr("Starter"), ""], (STARTER, 0))
        item = self._lignes.get(self.courante)
        if item is not None:
            self.arbre.setCurrentItem(item)              # sans toucher aux faces choisies
        restaurer_arbre(self.arbre, repli)
        self._remplissage = False
        self._maj_starter()

    def _branche_de(self, cle) -> str:
        """Nom de la branche où se range la ligne `cle`."""
        if cle[0] == CONDITION and self.ligne(cle):
            return dc.BCS if self.ligne(cle)["genre"] not in (dc.INIROT, dc.INIVEL) else dc.INIVEL
        return BRANCHES.get(cle[0], "pieces")

    @groupe
    def choisir(self, cle) -> bool:
        """Choisit la ligne `cle` (onglet Modèle mis devant). Rend False si absente."""
        item = self._lignes.get(tuple(cle))
        if item is None:
            return False
        self.onglet.onglets_arbres.setCurrentWidget(self.arbre)
        self._remplissage = True                         # un seul signal, pour la ligne demandée
        self.arbre.clearSelection()
        self._remplissage = False
        self.arbre.setCurrentItem(item)
        self.arbre.scrollToItem(item)
        return True

    @groupe
    def _ligne_choisie(self) -> None:
        if self._remplissage:
            return
        items = self.arbre.selectedItems()
        if not items:
            return
        self.courante, self._avis = tuple(items[0].data(0, ROLE)), ""
        self.poser_fiche()
        self._montrer()

    @groupe
    def poser_fiche(self) -> None:
        """Montre la fiche de la ligne courante (GD2)."""
        genre = self.courante[0]
        self._remplissage = True
        try:
            if genre == MATERIAU and self.ligne(self.courante):
                self._poser_materiau(self.ligne(self.courante))
                self.onglet.fiches.setCurrentWidget(self.fiche_materiau)
            elif genre == PROPRIETE and self.ligne(self.courante):
                self.solide.poser(self.ligne(self.courante))
                self.onglet.fiches.setCurrentWidget(self.solide.fiche)
            elif genre == CONDITION and self.ligne(self.courante):
                self._poser_condition(self.ligne(self.courante))
                self.onglet.fiches.setCurrentWidget(self.fiche_condition)
            elif genre == CONTACT and self.ligne(self.courante):
                self._poser_contact(self.ligne(self.courante))
                self.onglet.fiches.setCurrentWidget(self.fiche_contact)
            elif genre == REFERENCE and self.ligne(self.courante):
                self._poser_reference(self.ligne(self.courante))
                self.onglet.fiches.setCurrentWidget(self.fiche_reference)
            elif genre == RIGIDE and self.ligne(self.courante):
                self._poser_rigide(self.ligne(self.courante))
                self.onglet.fiches.setCurrentWidget(self.fiche_rigide)
            elif genre == ARTICULATION and self.ligne(self.courante):
                self.articulation.poser(self.ligne(self.courante))
                self.onglet.fiches.setCurrentWidget(self.articulation.fiche)
            elif genre in (BRANCHE, PIECE):
                self._poser_apercu(self.courante)
                self.onglet.fiches.setCurrentWidget(self.fiche_apercu)
            else:
                self.onglet.fiches.setCurrentWidget(self.fiche_starter)
        finally:
            self._remplissage = False
        self._maj_starter()

    def _poser_apercu(self, cle) -> None:
        """GD18 : ajouts possibles d'une branche, affectations d'une pièce."""
        genre, rang = cle
        gestes = self._ajouts("pieces" if genre == PIECE else rang)
        if genre == PIECE:
            piece, d = self._pieces().get(rang), self.definitions
            self.titre_apercu.setText(tr("PIÈCE"))
            materiau = d.materiau_de_piece(rang)
            propriete = next((p for p in d.proprietes if p["actif"] and rang in p["pieces"]), None)
            autres = [c["nom"] for c in d.conditions if c["actif"] and rang in c["pieces"]]
            autres += [c["nom"] for c in d.contacts if c["actif"] and any(rang in t for t in c["roles"].values())]
            lignes = [piece.nom if piece else str(rang),
                      tr("Matériau : {nom}").format(nom=materiau["nom"] if materiau else tr("aucun")),
                      tr("Propriété solide : {nom}").format(nom=propriete["nom"] if propriete else tr("automatique"))]
            if autres:
                lignes.append(tr("Utilisée par : {liste}").format(liste=", ".join(autres)))
            self.etiquette_apercu.setText("\n".join(lignes))
            for porteur, liste, type_ in ((materiau, d.materiaux, MATERIAU), (propriete, d.proprietes, PROPRIETE)):
                if porteur is not None:                  # déjà affectée : ouvrir la ligne plutôt qu'en créer une
                    vers = (type_, next(i for i, l in enumerate(liste) if l is porteur))
                    gestes[int(type_ == PROPRIETE)] = (
                        tr("Ouvrir « {nom} »").format(nom=porteur["nom"]), lambda v=vers: self.choisir(v))
        else:
            self.titre_apercu.setText(tr(LIBELLES_BRANCHES.get(rang, LIBELLES_BRANCHES["pieces"])).upper())  # LG8-ok
            self.etiquette_apercu.setText(
                tr("Choisissez une pièce, ou affectez le choix de la vue 3D.") if rang == "pieces" else
                tr("L'ajout porte sur le choix de la vue 3D, ou sur la sélection nommée choisie."))
        while self.zone_gestes.count():
            bouton = self.zone_gestes.takeAt(0).widget()
            bouton.hide()
            bouton.deleteLater()
        for libelle, geste in gestes:
            bouton = QPushButton(libelle)
            bouton.clicked.connect(lambda _=False, g=geste: g())
            bouton.setEnabled(self.onglet.modele is not None and self.onglet.geometrie is not None)
            self.zone_gestes.addWidget(bouton)

    def _faces(self) -> list[int]:
        """Faces à montrer pour la ligne courante (GD7)."""
        genre, rang = self.courante
        pieces = self._pieces()
        tags: list[int] = []
        if genre == PIECE:
            tags = [rang]
        elif genre in (MATERIAU, PROPRIETE) and self.ligne(self.courante):
            tags = self.ligne(self.courante)["pieces"]
        elif genre == CONDITION and self.ligne(self.courante):
            c = self.ligne(self.courante)
            if c["selection"] and self.onglet.modele is not None:
                selection = self.onglet.modele.selection(c["selection"])
                return selection.numeros() if selection is not None else []
            tags = c["pieces"]
        elif genre == CONTACT and self.ligne(self.courante):
            return list(dict.fromkeys(f for faces in self._faces_roles(self.ligne(self.courante)).values()
                                      for f in faces))
        elif genre in (REFERENCE, RIGIDE) and self.ligne(self.courante) and self.onglet.modele is not None:
            r = self.ligne(self.courante)
            noms = [r["selection"]] if genre == REFERENCE else r["selections"]
            faces = []
            for nom in noms:
                selection = self.onglet.modele.selection(nom) if nom else None
                if selection is not None:
                    faces += selection.numeros()
                    tags += selection.volumes()
            return faces + [f for t in tags if t in pieces for f in pieces[t].faces]
        return [f for t in tags if t in pieces for f in pieces[t].faces]

    def _faces_roles(self, contact) -> dict[str, list[int]]:
        """Faces à colorer par rôle : celles des pièces, ou de la sélection (GD12)."""
        pieces, rendu = self._pieces(), {}
        for role, tags in contact["roles"].items():
            nom = contact.get("cibles", {}).get(role)
            selection = self.onglet.modele.selection(nom) if nom and self.onglet.modele else None
            faces = selection.numeros() if selection is not None else []
            tags = list(tags) + (selection.volumes() if selection is not None else [])
            rendu[role] = faces + [f for t in tags if t in pieces for f in pieces[t].faces]
        return rendu

    @groupe
    def _montrer(self) -> None:
        """GD7, seulement quand l'onglet Modèle est devant."""
        if self.onglet.geometrie is None or self.onglet.onglets_arbres.currentWidget() is not self.arbre:
            return
        o = self.onglet
        ligne = self.ligne(self.courante)
        genre = self.courante[0]
        s = o.modele.selection(ligne["selection"]) if ligne and genre == CONDITION and o.modele else None
        if s:
            o.montrer_selection(s)
        else:
            o.choisir_faces(self._faces())
        self.dessiner_symboles()

    def dessiner_symboles(self) -> None:
        """Symboles de la ligne courante, sans toucher au choix (EC4)."""
        o, genre, ligne = self.onglet, self.courante[0], self.ligne(self.courante)
        if genre == CONDITION and ligne:
            o.edition.physique(ligne, o.modele.selection(ligne["selection"]) if o.modele else None)
        if genre == CONTACT and ligne and ligne["actif"]:
            o.edition.roles(self._faces_roles(ligne))
        if genre == ARTICULATION and ligne:
            o.edition.articulation(ligne)
        self.montrer_references()

    def montrer_references(self) -> None:
        """GD9 : points de référence actifs placés par coordonnées, en orange."""
        points = []
        for r in self.definitions.references:
            if r["actif"] and r["mode"] == dc.COORDONNEES:
                try:
                    points.append([float(v.replace(",", ".") or 0) for v in r["xyz"]])
                except ValueError:
                    continue
        self.onglet.vue.montrer_references(points)
        self.onglet.zone.rendre()

    # --- fiche matériau -------------------------------------------------------------------------

    def _cocher_pieces(self, liste: QListWidget, choisies) -> None:
        liste.blockSignals(True)
        liste.clear()
        for tag, piece in sorted(self._pieces().items()):
            item = QListWidgetItem(f"{piece.nom}  ({tag})")
            item.setData(ROLE, tag)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if tag in choisies else Qt.Unchecked)
            liste.addItem(item)
        # Garder les références non reconnues cochées même lors d'une
        # modification sans rapport (nom, loi, vitesse…). L'utilisateur peut
        # les décocher et sélectionner explicitement le volume correct.
        for tag in sorted(set(choisies) - set(self._pieces())):
            identite = self.onglet.modele.identite_de_tag(tag) if self.onglet.modele else None
            nom = identite["nom"] if identite else str(tag)
            item = QListWidgetItem(tr("⚠ {nom} (pièce non reconnue)").format(nom=nom))
            item.setData(ROLE, tag)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked)
            liste.addItem(item)
        liste.blockSignals(False)

    @staticmethod
    def _cochees(liste: QListWidget) -> list[int]:
        return [int(liste.item(i).data(ROLE)) for i in range(liste.count())
                if liste.item(i).checkState() == Qt.Checked]

    @staticmethod
    def _poser_combo(combo: QComboBox, entrees, valeur: str, vide: str | None = None) -> None:
        combo.blockSignals(True)
        combo.clear()
        if vide is not None:
            combo.addItem(vide, "")
        for libelle, donnee, active in entrees:
            combo.addItem(libelle, donnee)
            if not active:
                combo.model().item(combo.count() - 1).setEnabled(False)
        rang = combo.findData(valeur)
        if rang < 0 and valeur:
            combo.addItem(valeur + "  (?)", valeur)
            rang = combo.count() - 1
        combo.setCurrentIndex(max(rang, 0))
        combo.blockSignals(False)

    def _maj_parametres(self, ligne):
        bouton = self.bouton_contact if "recette" in ligne else self.bouton_materiau
        n = len(ligne.get("parametres", {})) + len(ligne.get("exclusions", []))
        bouton.setText(tr("Paramètres de l’étude…") + (f" ({n})" if n else ""))

    def modifier_parametres(self):
        from radcoeur.rad_cartes import ErreurRadEdit
        ligne = self.ligne(self.courante)
        try:
            dialogue = dialogue_parametres(self, ligne)
        except (ErreurRadEdit, dc.ErreurDefinitions) as exc:
            QMessageBox.warning(self.onglet, tr("Paramètres de l’étude"), str(exc))
            return
        try:
            if dialogue.exec():
                ligne["parametres"], exclusions = dialogue.lire()
                if "materiau" in ligne:
                    ligne["exclusions"] = exclusions
                self._maj_parametres(ligne)
                self._ranger()
        finally:
            dialogue.deleteLater()

    def _poser_materiau(self, m: dict) -> None:
        self._maj_parametres(m)
        self.champ_nom_materiau.setText(m["nom"])
        self.case_actif_materiau.setChecked(m["actif"])
        ressources = self.ressources()
        motif = getattr(ressources, "motif_materiaux", "")
        self._poser_combo(self.choix_materiau, [(x.nom, x.nom, True) for x in self._materiaux_bib()],
                          m["materiau"], vide=tr("(choisir)"))
        self._poser_lois(m)
        self._cocher_pieces(self.liste_pieces_materiau, m["pieces"])
        self.etiquette_materiau.setText(
            (motif + "\n" if motif else "")
            + tr("Les valeurs de l’étude sont converties dans les unités du Starter (Mg, mm, s)."))

    def _poser_lois(self, m: dict) -> None:
        from radcoeur import rad_materiaux
        schema = getattr(self.ressources(), "schema", None)
        bib = next((x for x in self._materiaux_bib() if x.nom == m["materiau"]), None)
        lois, visc, rupt = [], [], []
        defaut = ""
        if schema is not None and bib is not None:
            for loi in schema.modeles_du_genre("loi", bib.type):
                absents = rad_materiaux.manquants(schema, bib, loi)
                lois.append((loi.libelle + (f"   ({', '.join(absents)} ?)" if absents else ""), loi.nom, not absents))
            loi_choisie = m["loi"] or dc.loi_par_defaut(schema, bib)
            defaut = next((l.libelle for l in schema.modeles_du_genre("loi", bib.type)
                           if l.nom == dc.loi_par_defaut(schema, bib)), "")
            for genre, cible in (("viscosite", visc), ("rupture", rupt)):
                for modele in schema.modeles_du_genre(genre, bib.type):
                    ok = loi_choisie in modele.lois_compatibles and not rad_materiaux.manquants(schema, bib, modele)
                    cible.append((modele.libelle, modele.nom, ok))
        self._poser_combo(self.choix_loi, lois, m["loi"],
                          vide=tr("(par défaut : {loi})").format(loi=defaut) if defaut else tr("(par défaut)"))
        self._poser_combo(self.choix_viscosite, visc, m["viscosite"], vide=tr("Aucune"))
        self._poser_combo(self.choix_rupture, rupt, m["rupture"], vide=tr("Aucune"))

    def _profil_materiau(self, nom):
        # Les clés sont déjà celles du .shm. Ne jamais relire le profil à la réouverture.
        bib = next((x for x in self._materiaux_bib() if x.nom == nom), None)
        return {cle: getattr(bib, "profil", {}).get(cle, "") for cle in ("loi", "rupture", "viscosite")}

    def _materiau_bib_change(self, *_args) -> None:
        if self._remplissage:
            return
        m = self.ligne(self.courante)
        if m is None:
            return
        m.update(parametres={}, exclusions=[])
        m["materiau"] = self.choix_materiau.currentData() or ""
        m.update(self._profil_materiau(m["materiau"]))
        self._remplissage = True
        self._poser_lois(m)
        self._remplissage = False
        self._fiche_materiau_changee()

    def _loi_changee(self, *_args) -> None:
        if self._remplissage:
            return
        m = self.ligne(self.courante)
        if m is None:
            return
        nouvelle = dict(m, loi=self.choix_loi.currentData() or "")
        schema = getattr(self.ressources(), "schema", None)
        bib = next((x for x in self._materiaux_bib() if x.nom == m["materiau"]), None)
        if schema and bib:
            loi = nouvelle["loi"] or dc.loi_par_defaut(schema, bib)
            for genre in ("rupture", "viscosite"):
                ajout = schema.modeles.get(nouvelle[genre])
                if ajout and loi not in ajout.lois_compatibles:
                    nouvelle[genre] = ""
        self._remplissage = True
        self._poser_lois(nouvelle)
        self._remplissage = False
        self._fiche_materiau_changee()

    @groupe
    def _fiche_materiau_changee(self, *_args) -> None:
        if self._remplissage or self.courante[0] != MATERIAU:
            return
        m = self.ligne(self.courante)
        anciens = (m["loi"], m["rupture"], m["viscosite"])
        m.update(nom=self._nom_saisi(self.champ_nom_materiau, m),
                 actif=self.case_actif_materiau.isChecked(),
                 materiau=self.choix_materiau.currentData() or "", loi=self.choix_loi.currentData() or "",
                 viscosite=self.choix_viscosite.currentData() or "",
                 rupture=self.choix_rupture.currentData() or "",
                 pieces=self._cochees(self.liste_pieces_materiau))
        schema = getattr(self.ressources(), "schema", None)
        bib = next((x for x in self._materiaux_bib() if x.nom == m["materiau"]), None)
        if schema and bib and anciens != (m["loi"], m["rupture"], m["viscosite"]):
            loi = m["loi"] or dc.loi_par_defaut(schema, bib)
            noms = (loi, m["rupture"], m["viscosite"])
            disponibles, options = dc.parametres_materiau(schema, bib, noms)
            m["parametres"] = {k: v for k, v in m["parametres"].items() if k in disponibles}
            m["exclusions"] = [k for k in m["exclusions"] if k in options]
        self._maj_parametres(m)
        self._ranger()
        self._montrer()

    # --- fiche condition ---------------------------------------------------------------------

    def _poser_condition(self, c: dict) -> None:
        rotation = c["genre"] == dc.INIROT
        self.titre_condition.setText(tr("VITESSE ANGULAIRE INITIALE (/INIVEL/ROT)") if rotation
                                     else tr("BLOCAGE (/BCS)") if c["genre"] == dc.BCS
                                     else tr("VITESSE INITIALE (/INIVEL/TRA)"))
        self.repere_condition.poser(c.get("repere"))
        self.champ_nom_condition.setText(c["nom"])
        self.case_actif_condition.setChecked(c["actif"])
        self.radio_pieces.setEnabled(not rotation)
        sur_selection = rotation or bool(c["selection"]) or (not c["pieces"] and bool(self._noms_selections()))
        self.radio_selection.setChecked(sur_selection)
        self.radio_pieces.setChecked(not sur_selection)
        entrees = [("◆ " + n, n, True) for n in self.definitions.pivots()] if rotation else (
            [(n, n, True) for n in self._noms_selections()]
            + [("◆ " + r["nom"], r["nom"], r["actif"]) for r in self.definitions.references])
        self._poser_combo(self.choix_selection_condition, entrees, c["selection"], vide=tr("(choisir)"))
        self._cocher_pieces(self.liste_pieces_condition, c["pieces"])
        for case, valeur in zip(self.cases_ddl, c["ddl"]):
            case.setChecked(valeur)
        for axe, champ in zip("xyz", self.champs_vitesse):
            texte = f"ω{axe} (rad/s)" if rotation else f"V{axe} (mm/s)"
            self.bloc_vitesse.layout().labelForField(champ).setText(texte)
        for champ, valeur in zip(self.champs_vitesse, c["vitesse"]):
            champ.setText(valeur)
        self._maj_fiche_condition(c)

    def _maj_fiche_condition(self, c: dict) -> None:
        sur_selection = self.radio_selection.isChecked()
        self.choix_selection_condition.setEnabled(sur_selection)
        self.liste_pieces_condition.setEnabled(not sur_selection)
        self.bloc_ddl.setVisible(c["genre"] == dc.BCS)
        self.bloc_vitesse.setVisible(c["genre"] in (dc.INIVEL, dc.INIROT))
        if c["genre"] == dc.INIROT:
            self.etiquette_condition.setText(tr("Choisissez le point de référence d’un corps rigide /RBODY actif."))
            return
        self.etiquette_condition.setText(
            tr("Sur une sélection : ses nœuds (/GRNOD/NODE). Sur des pièces : "
               "tous leurs nœuds (/GRNOD/PART).") + "\n"
            + (tr("Vitesse dans les unités du starter (mm/s), écrite telle quelle.")
               if c["genre"] == dc.INIVEL else ""))

    @groupe
    def _fiche_condition_changee(self, *_args) -> None:
        if self._remplissage or self.courante[0] != CONDITION:
            return
        c = self.ligne(self.courante)
        sur_selection = self.radio_selection.isChecked()
        c.update(nom=self._nom_saisi(self.champ_nom_condition, c),
                 actif=self.case_actif_condition.isChecked(),
                 selection=(self.choix_selection_condition.currentData() or "") if sur_selection else "",
                 pieces=[] if sur_selection else self._cochees(self.liste_pieces_condition),
                 ddl=[case.isChecked() for case in self.cases_ddl],
                 vitesse=[champ.text().strip() for champ in self.champs_vitesse])
        self.repere_condition.appliquer(c)
        self._maj_fiche_condition(c)
        self._ranger()
        self._montrer()

    # --- fiche contact -----------------------------------------------------------------------

    def _poser_contact(self, c: dict) -> None:
        self._maj_parametres(c)
        self.champ_nom_contact.setText(c["nom"])
        self.case_actif_contact.setChecked(c["actif"])
        motif = getattr(self.ressources(), "motif_contacts", "")
        self._poser_combo(self.choix_recette, [
            (r.nom + (f"   [{r.categorie}]" if getattr(r, "categorie", "") else ""), r.nom, True)
            for r in self._recettes()], c["recette"], vide=tr("(choisir)"))
        self._decrire_type(c)
        self.etiquette_jeux.setText("")
        self._poser_roles(c)
        self.etiquette_contact.setText(
            (motif + "\n" if motif else "")
            + tr("Choisissez des pièces, des faces ou des nœuds en 3D puis affectez-les à un rôle. Une liaison du "
                 "Starter (/INTER/TYPE2) relie deux maillages distincts ; une paire « Collée » a déjà des nœuds "
                 "communs. Les retouches manuelles du fichier se font dans RadEdit Legacy."))

    def controler_jeux(self) -> list:
        """GD14. Mesure le contact affiché ; choisit les nœuds qui pénètrent. Rend les mesures."""
        o, c = self.onglet, self.ligne(self.courante)
        if self.courante[0] != CONTACT or c is None:
            return []
        if o.maillage is None or o.maillage_perime():
            self.etiquette_jeux.setText(tr("Maillage à générer ou à actualiser."))
            return []
        if not c["actif"]:
            self.etiquette_jeux.setText(tr("Contact désactivé."))
            return []
        mesures = hj.mesurer(self.definitions, o.maillage, o.modele.selections, self._recettes(), c["nom"])
        self.etiquette_jeux.setText("\n".join(x.phrase() for x in mesures) or tr("Aucune interface."))
        noeuds = sorted({n for x in mesures for n in x.noeuds})
        if noeuds:
            o.montrer_noeuds(noeuds)
        return mesures

    def _decrire_type(self, c: dict) -> None:
        """GD13. Ce que le type choisi écrira, et ce qui l'empêche."""
        recette = next((r for r in self._recettes() if r.nom == c["recette"]), None)
        if recette is None:
            self.etiquette_type.setText(
                tr("« {nom} » n'est pas dans la bibliothèque.").format(nom=c["recette"]) if c["recette"]
                else tr("Choisissez un type de contact.") if self._recettes()
                else tr("La bibliothèque est vide. « Gérer… » puis « Types courants… » propose des contacts "
                        "prêts à régler."))
            return
        type_ = choix_de_recette(recette)
        motif = self._motif_recette(recette)
        self.etiquette_type.setText("\n".join(filter(None, (
            type_.description, modelise_par(type_.interfaces), "⚠ " + motif if motif else ""))))

    def _motif_recette(self, recette) -> str:
        """Premier problème d'un type avec le catalogue installé, ou vide."""
        from radcoeur import rad_contacts as rk
        r = self.ressources()
        catalogue, schema = getattr(r, "catalogue", None), getattr(r, "schema", None)
        if catalogue is None or schema is None or not isinstance(recette, rk.Contact):
            return ""                               # dit ailleurs (GD4)
        motifs = rk.problemes(recette, catalogue, schema.unites)
        suite = tr(" (et {n} autre(s))").format(n=len(motifs) - 1) if len(motifs) > 1 else ""
        return motifs[0] + suite if motifs else ""

    def _poser_roles(self, c: dict) -> None:
        while self.zone_roles.count():
            element = self.zone_roles.takeAt(0)
            if element.widget() is not None:
                element.widget().hide()
                element.widget().deleteLater()
        self.listes_roles, self.cibles_roles = {}, {}
        recette = next((r for r in self._recettes() if r.nom == c["recette"]), None)
        for role in (recette.roles if recette is not None else []):
            etiquette = QLabel(role.libelle)
            etiquette.setProperty("role", "surtitre")
            self.zone_roles.addWidget(etiquette)
            cible = QComboBox()
            cible.setToolTip(tr("Ce que le rôle reçoit : des pièces entières, ou une sélection nommée."))
            self._poser_combo(cible, [(nom, nom, True) for nom in self._noms_selections()],
                              c.get("cibles", {}).get(role.nom, ""), vide=tr("Pièces cochées"))
            cible.currentIndexChanged.connect(self._fiche_contact_changee)
            self.zone_roles.addWidget(cible)
            self.cibles_roles[role.nom] = cible
            choix = QPushButton(tr("Affecter les faces ou nœuds choisis"))
            choix.setToolTip(tr("Réutilise la sélection nommée du choix 3D, ou en crée une."))
            choix.clicked.connect(lambda coche=False, nom=role.nom: self.affecter_role_choix(nom))
            self.zone_roles.addWidget(choix)
            prendre = QPushButton(tr("Affecter les pièces sélectionnées"))
            prendre.setToolTip(tr("Remplacer les pièces de ce rôle par celles choisies dans la vue."))
            prendre.clicked.connect(lambda coche=False, nom=role.nom: self.affecter_role(nom))
            self.zone_roles.addWidget(prendre)
            liste = self._liste_pieces()
            self._cocher_pieces(liste, c["roles"].get(role.nom, []))
            liste.setEnabled(not cible.currentData())
            liste.itemChanged.connect(self._fiche_contact_changee)
            self.zone_roles.addWidget(liste)
            self.listes_roles[role.nom] = liste

    def affecter_role(self, nom):
        tags = self.onglet.edition.pieces()
        if not tags:
            self.onglet.edition.legende.setText(tr("Choisissez une pièce, une face ou une entité de maillage."))
            return
        self.cibles_roles[nom].blockSignals(True)
        self.cibles_roles[nom].setCurrentIndex(0)
        self.cibles_roles[nom].blockSignals(False)
        self._cocher_pieces(self.listes_roles[nom], sorted(tags))
        self._fiche_contact_changee()

    def affecter_role_choix(self, nom) -> bool:
        """GD12. Donne au rôle la sélection nommée du choix 3D (créée au besoin)."""
        o, cle = self.onglet, self.courante
        if o.modele is None or o.choix_vide():
            o.edition.legende.setText(tr("Choisissez d'abord des faces, des nœuds ou des éléments."))
            return False
        selection = o.edition.selection() or o.nommer_choix()
        if selection is None:
            return False
        c = self.ligne(cle)
        c["roles"][nom] = []
        c.setdefault("cibles", {})[nom] = selection.nom
        self._ranger()
        self.choisir(cle)
        return True

    def _recette_changee(self, *_args) -> None:
        if self._remplissage:
            return
        c = self.ligne(self.courante)
        if c is None:
            return
        c["parametres"] = {}
        self._maj_parametres(c)
        c["recette"] = self.choix_recette.currentData() or ""
        recette = next((r for r in self._recettes() if r.nom == c["recette"]), None)
        c["roles"] = {r.nom: [] for r in (recette.roles if recette else [])}
        c.pop("cibles", None)
        self._remplissage = True
        self._decrire_type(c)
        self._poser_roles(c)
        self._remplissage = False
        self._fiche_contact_changee()

    @groupe
    def _fiche_contact_changee(self, *_args) -> None:
        if self._remplissage or self.courante[0] != CONTACT:
            return
        c = self.ligne(self.courante)
        ancien = c["nom"]
        c.update(nom=self._nom_saisi(self.champ_nom_contact, c),
                 actif=self.case_actif_contact.isChecked(),
                 recette=self.choix_recette.currentData() or "",
                 roles={r: [] if self.cibles_roles[r].currentData() else self._cochees(l)
                        for r, l in self.listes_roles.items()})
        if c["nom"] != ancien:
            self.onglet.modele.renommer_contact(ancien, c["nom"])
        cibles = {r: combo.currentData() for r, combo in self.cibles_roles.items() if combo.currentData()}
        c.pop("cibles", None)
        if cibles:
            c["cibles"] = cibles
        for role, liste in self.listes_roles.items():
            liste.setEnabled(role not in cibles)
            if role in cibles:
                self._remplissage = True
                self._cocher_pieces(liste, [])
                self._remplissage = False
        self._ranger()
        self._montrer()

    # --- fiche point de référence (GD9) ------------------------------------------------------

    def _poser_reference(self, r: dict) -> None:
        self.champ_nom_reference.setText(r["nom"])
        self.case_actif_reference.setChecked(r["actif"])
        self.radio_centre.setChecked(r["mode"] == dc.CENTRE)
        self.radio_coordonnees.setChecked(r["mode"] != dc.CENTRE)
        for champ, valeur in zip(self.champs_xyz, r["xyz"]):
            champ.setText(valeur)
        self._poser_combo(self.choix_selection_reference, [(n, n, True) for n in self._noms_selections()],
                          r["selection"], vide=tr("(choisir)"))
        self._maj_fiche_reference(r)

    def _maj_fiche_reference(self, r: dict) -> None:
        centre = r["mode"] == dc.CENTRE
        for champ in self.champs_xyz:
            champ.setEnabled(not centre)
        self.bouton_point_choisi.setEnabled(not centre and bool(self.onglet.points_choisis))
        self.choix_selection_reference.setEnabled(centre)
        self.etiquette_reference.setText(
            tr("Écrit comme un nœud du Starter, dans son propre groupe. Au centre d'une sélection : centre de la "
               "boîte englobant ses nœuds, recalculé à chaque écriture. Seul, sans liaison ni condition, "
               "il n'a pas de masse."))

    @groupe
    def _fiche_reference_changee(self, *_args) -> None:
        if self._remplissage or self.courante[0] != REFERENCE:
            return
        r = self.ligne(self.courante)
        ancien = r["nom"]
        nouveau = self._nom_saisi(self.champ_nom_reference, r)
        centre = self.radio_centre.isChecked()
        r.update(nom=nouveau, actif=self.case_actif_reference.isChecked(),
                 mode=dc.CENTRE if centre else dc.COORDONNEES,
                 xyz=[champ.text().strip() for champ in self.champs_xyz],
                 selection=(self.choix_selection_reference.currentData() or "") if centre else "")
        if nouveau != ancien:                                   # les liaisons et conditions suivent
            self.onglet.modele.renommer_cible(ancien, nouveau)
            self.definitions.renommer_reference(ancien, nouveau)
        self._maj_fiche_reference(r)
        self._ranger()
        self._montrer()

    def prendre_point_choisi(self) -> bool:
        """Coordonnées du dernier point CAO choisi dans la vue (GD9)."""
        r = self.ligne(self.courante) if self.courante[0] == REFERENCE else None
        if r is None or not self.onglet.points_choisis:
            return False
        xyz = self.onglet.vue.coordonnees_sommets(self.onglet.points_choisis[-1:])
        if not len(xyz):
            return False
        r.update(mode=dc.COORDONNEES, xyz=[f"{float(v):.6g}" for v in xyz[0]])
        self._remplissage = True
        self._poser_reference(r)
        self._remplissage = False
        self._ranger()
        self.montrer_references()
        return True

    # --- fiche liaison rigide (GD10) ---------------------------------------------------------

    def _poser_rigide(self, r: dict) -> None:
        self.champ_nom_rigide.setText(r["nom"])
        self.case_actif_rigide.setChecked(r["actif"])
        self.choix_genre_rigide.setCurrentIndex(max(self.choix_genre_rigide.findData(r["genre"]), 0))
        self._poser_combo(self.choix_reference_rigide,
                          [(x["nom"], x["nom"], x["actif"]) for x in self.definitions.references],
                          r["reference"], vide=tr("(choisir)"))
        self.liste_selections_rigide.blockSignals(True)
        self.liste_selections_rigide.clear()
        for nom in self._noms_selections():
            item = QListWidgetItem(nom)
            item.setData(ROLE, nom)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if nom.lower() in {n.lower() for n in r["selections"]} else Qt.Unchecked)
            self.liste_selections_rigide.addItem(item)
        self.liste_selections_rigide.blockSignals(False)
        self.liste_points_rigide.blockSignals(True)
        self.liste_points_rigide.clear()
        portes = {n.lower() for n in r.get("points", ())}
        for x in self.definitions.references:
            if x["nom"].lower() != r["reference"].lower() or x["nom"].lower() in portes:
                item = QListWidgetItem(x["nom"])
                item.setData(ROLE, x["nom"])
                item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Checked if x["nom"].lower() in portes else Qt.Unchecked)
                self.liste_points_rigide.addItem(item)
        self.liste_points_rigide.blockSignals(False)
        for case, valeur in zip(self.cases_ddl_rigide, r["ddl"]):
            case.setChecked(valeur)
        self._maj_fiche_rigide(r)

    def _maj_fiche_rigide(self, r: dict) -> None:
        self.bloc_ddl_rigide.setVisible(r["genre"] != dc.RBODY)
        for objet in (self.titre_points_rigide, self.liste_points_rigide):         # visible aussi pour décocher
            objet.setVisible(r["genre"] == dc.RBODY or bool(r.get("points")))
        self.etiquette_rigide.setText({
            dc.RBODY: tr("Le point de référence est le nœud maître ; masse et inerties calculées depuis les "
                         "nœuds liés (ICOG = 3). Le centre de gravité est posé à ce point : placez-le au "
                         "centre du corps, et utilisez un point entraîné pour une articulation ailleurs."),
            dc.RBE2: tr("Le point de référence est le nœud indépendant ; les degrés cochés des nœuds liés le "
                        "suivent (Iflag = 0)."),
            dc.RBE3: tr("Le point de référence est le nœud dépendant : il suit la moyenne pondérée des nœuds "
                        "liés (translations de ces nœuds seulement, poids 1)."),
        }.get(r["genre"], "") + "\n" + tr("Les sélections cochées forment un seul groupe de nœuds."))

    @groupe
    def _fiche_rigide_changee(self, *_args) -> None:
        if self._remplissage or self.courante[0] != RIGIDE:
            return
        r = self.ligne(self.courante)
        r.update(nom=self._nom_saisi(self.champ_nom_rigide, r), actif=self.case_actif_rigide.isChecked(),
                 genre=self.choix_genre_rigide.currentData() or dc.RBODY,
                 reference=self.choix_reference_rigide.currentData() or "",
                 selections=[self.liste_selections_rigide.item(i).data(ROLE)
                             for i in range(self.liste_selections_rigide.count())
                             if self.liste_selections_rigide.item(i).checkState() == Qt.Checked],
                 ddl=[case.isChecked() for case in self.cases_ddl_rigide])
        points = [i.data(ROLE) for i in map(self.liste_points_rigide.item, range(self.liste_points_rigide.count()))
                  if i.checkState() == Qt.Checked]
        r.pop("points", None)
        if points:
            r["points"] = points
        self._maj_fiche_rigide(r)
        self._ranger()
        self._montrer()

    def pour_inp(self, selections: dict, maillage) -> tuple[list, list]:
        """Points de référence et groupes des liaisons pour le .inp (DC10, DC11)."""
        return dc.pour_inp(self.definitions, selections, maillage)

    # --- ajouter, clic droit (GD2) -------------------------------------------------------------

    def _ajouts(self, branche: str = "") -> list[tuple]:
        """(libellé, geste) des ajouts d'une branche ; sans nom : tous."""
        tous = {
            "materiaux": [(tr("Matériau sur des pièces"), self.ajouter_materiau)],
            "proprietes": [(tr("Propriété solide"), self.ajouter_propriete)],
            dc.BCS: [(tr("Blocage (condition aux limites)"), lambda: self.nouvelle_condition(dc.BCS))],
            dc.INIVEL: [(tr("Vitesse initiale"), lambda: self.nouvelle_condition(dc.INIVEL)),
                        (tr("Vitesse angulaire initiale"), lambda: self.nouvelle_condition(dc.INIROT))],
            "contacts": [(tr("Contact…"), self.nouveau_contact)],
            "references": [(tr("Point de référence"), self.ajouter_reference)],
            "rigides": [(tr("Liaison rigide"), self.ajouter_rigide)],
            "articulations": [(tr("Articulation ou ressort"), self.ajouter_articulation)]}
        tous["pieces"] = tous["materiaux"] + tous["proprietes"]
        if branche in tous:
            return list(tous[branche])
        return [ajout for cle, ajouts in tous.items() if cle != "pieces" for ajout in ajouts]

    def actions_ajouter(self, menu: QMenu, branche: str = "") -> None:
        """Les « Nouveau … » de l'onglet Modèle (ou d'une branche), ajoutés à un menu."""
        pret = self.onglet.modele is not None and self.onglet.geometrie is not None
        for libelle, appel in self._ajouts(branche):
            menu.addAction(libelle, lambda _=False, g=appel: g()).setEnabled(pret)

    def _pieces_choisies(self) -> list[int]:
        """Pièces des faces choisies dans la vue."""
        geometrie = self.onglet.geometrie
        if geometrie is None:
            return []
        return sorted(self.onglet.edition.pieces())

    @groupe
    def _apres_ajout(self, genre: str, rang: int) -> None:
        self.courante, self._avis = (genre, rang), ""
        self._ranger()
        self.choisir(self.courante)

    def ajouter_materiau(self, materiau_bib: str = "") -> int:
        """Nouveau matériau, sur les pièces des faces choisies ; rend son rang."""
        if not materiau_bib and self._materiaux_bib():
            materiau_bib = self._materiaux_bib()[0].nom
        libres = [p for p in self._pieces_choisies() if self.definitions.materiau_de_piece(p) is None]
        self.definitions.materiaux.append(dc.materiau(self.definitions.nom_libre("materiaux"), materiau_bib,
                                                      pieces=libres, **self._profil_materiau(materiau_bib)))
        rang = len(self.definitions.materiaux) - 1
        self._apres_ajout(MATERIAU, rang)
        return rang

    def ajouter_propriete(self) -> int:
        """PS1. Préremplir avec les volumes encore libres du choix courant."""
        lignes = self.definitions.proprietes
        prises = {tag for p in lignes if p["actif"] for tag in p["pieces"]}
        libres = [tag for tag in self._pieces_choisies() if tag not in prises]
        lignes.append(hp.propriete(self.definitions.nom_libre("proprietes"), libres))
        self._apres_ajout(PROPRIETE, len(lignes) - 1)
        return len(lignes) - 1

    def nouvelle_condition(self, genre: str) -> None:
        """GD16 : ajout demandé par un menu ou un bouton. Un choix fin sans nom est nommé d'abord."""
        o = self.onglet
        fin = o.faces_choisies or o.points_choisis or o.noeuds_choisis or o.elements_choisis
        if genre != dc.INIROT and fin and o.edition.selection() is None:
            o.edition.sur_choix(genre)
        else:
            self.ajouter_condition(genre)

    def ajouter_condition(self, genre: str) -> int:
        """Nouveau blocage (tout bloqué) ou vitesse initiale, sur la sélection
        nommée du choix (EC3), sinon sur les pièces choisies."""
        cible = self.onglet.edition.cible()
        selection = cible.nom if cible is not None else ""
        if genre == dc.INIROT:
            selection = ""
        self.definitions.conditions.append(dc.condition(
            genre, self.definitions.nom_libre(genre), pieces=[] if selection or genre == dc.INIROT else self._pieces_choisies(),
            selection=selection, ddl=(True,) * 6 if genre == dc.BCS else (False,) * 6))
        rang = len(self.definitions.conditions) - 1
        self._apres_ajout(CONDITION, rang)
        return rang

    def nouveau_contact(self) -> bool:
        """GD13. Demande le type, puis crée le contact. Faux si annulé."""
        type_ = self.choisir_type()
        if type_ is None:
            return False
        self.ajouter_contact(type_)
        return True

    def choisir_type(self, roles: int = 0) -> str | None:
        """GD13. Nom du type choisi, « » si la bibliothèque est vide, None si annulé.

        `roles` : nombre de côtés à remplir d'office (une paire de faces). Un
        type qui n'en a pas autant est montré avec son motif."""
        recettes = self._recettes()
        if len(recettes) < 2:
            return recettes[0].nom if recettes else ""
        boite = BoiteTypeContact([choix_de_recette(
            r, tr("ce type n'a que {n} rôle(s).").format(n=len(r.roles)) if len(r.roles) < roles
            else self._motif_recette(r)) for r in recettes], self.onglet)
        try:
            return boite.choix.nom if boite.exec() and boite.choix else None
        finally:
            boite.deleteLater()

    def ajouter_contact(self, recette: str = "", selections=()) -> int:
        """Nouveau contact du type nommé, rôles vides ou remplis dans l'ordre par
        les noms de `selections` (GD12). Sans nom, le type n'est repris que
        s'il est le seul de la bibliothèque (GD13)."""
        recettes = self._recettes()
        choisie = next((r for r in recettes if r.nom == recette), recettes[0] if len(recettes) == 1 else None)
        self.definitions.contacts.append(dc.contact(
            self.definitions.nom_libre("contacts"), choisie.nom if choisie else "",
            {r.nom: [] for r in (choisie.roles if choisie else [])},
            cibles=dict(zip([r.nom for r in (choisie.roles if choisie else [])], selections))))
        rang = len(self.definitions.contacts) - 1
        self._apres_ajout(CONTACT, rang)
        return rang

    def ajouter_reference(self) -> int:
        """Nouveau point de référence (GD9) : au point CAO choisi s'il y en a un,
        sinon au centre de la sélection courante, sinon à l'origine."""
        onglet = self.onglet
        nom = self.definitions.nom_libre("references", pris=self._noms_selections())   # DC10 : unique
        if onglet.points_choisis:
            xyz = onglet.vue.coordonnees_sommets(onglet.points_choisis[-1:])
            ligne = dc.reference(nom, xyz=[f"{float(v):.6g}" for v in xyz[0]] if len(xyz) else ("0", "0", "0"))
        elif onglet.edition.cible() is not None:
            ligne = dc.reference(nom, dc.CENTRE, selection=onglet.edition.cible().nom)
        else:
            ligne = dc.reference(nom)
        self.definitions.references.append(ligne)
        rang = len(self.definitions.references) - 1
        self._apres_ajout(REFERENCE, rang)
        self.montrer_references()
        return rang

    def ajouter_rigide(self, genre: str = dc.RBODY) -> int:
        """Nouvelle liaison rigide (GD10) : dernier point de référence, cible du choix (EC3)."""
        onglet = self.onglet
        reference_ = self.definitions.references[-1]["nom"] if self.definitions.references else ""
        cible = onglet.edition.cible()
        selections = [cible.nom] if cible is not None else []
        self.definitions.rigides.append(dc.rigide(self.definitions.nom_libre("rigides"), genre, reference_,
                                                  selections))
        rang = len(self.definitions.rigides) - 1
        self._apres_ajout(RIGIDE, rang)
        return rang

    def ajouter_articulation(self, genre: str = ha.PIVOT) -> int:
        """Nouvelle articulation (GD14), entre les derniers points de deux corps différents."""
        corps = self.definitions.corps_des_points()
        libres: dict[str, str] = {}
        for r in reversed(self.definitions.references):
            if r["nom"].lower() in corps:
                libres.setdefault(corps[r["nom"].lower()], r["nom"])
        b, a = (list(libres.values()) + ["", ""])[:2]
        self.definitions.articulations.append(ha.articulation(self.definitions.nom_libre("articulations"), genre, a, b))
        rang = len(self.definitions.articulations) - 1
        self._apres_ajout(ARTICULATION, rang)
        return rang

    def _menu(self, position) -> None:
        item = self.arbre.itemAt(position)
        cle = tuple(item.data(0, ROLE)) if item is not None else (BRANCHE, "")
        menu = QMenu(self.arbre)
        self._actions_ligne(menu, cle)
        menu.exec(self.arbre.viewport().mapToGlobal(position))
        menu.deleteLater()

    def _actions_ligne(self, menu: QMenu, cle) -> None:
        """Ce que propose le clic droit sur la ligne `cle` (GD2)."""
        if self.ligne(cle) is not None:
            active = self.ligne(cle)["actif"]
            menu.addAction(tr("Renommer"), lambda: self.renommer(cle))
            menu.addAction(tr("Désactiver") if active else tr("Activer"), lambda: self.basculer_actif(cle))
            menu.addAction(tr("Dupliquer"), lambda: self.dupliquer(cle))
            menu.addAction(tr("Supprimer…"), lambda: self.demander_suppression(cle))
            menu.addSeparator()
        elif cle[0] == STARTER:
            menu.addAction(tr("Vérifier et générer"), self.bilan_calcul).setEnabled(self.onglet.modele is not None)
            return
        else:
            self.actions_ajouter(menu, "pieces" if cle[0] == PIECE else cle[1])
            menu.addSeparator()
        if cle[0] != BRANCHE:                            # la ligne visée devient le choix à cadrer ou à isoler
            self.choisir(cle)
        self.onglet.edition.actions_visibilite(menu)

    def renommer(self, cle) -> bool:
        """F2 : met le curseur dans le nom de la fiche."""
        if self.ligne(tuple(cle)) is None or not self.choisir(cle):
            return False
        champ = self._champs_nom[cle[0]]
        champ.setFocus()
        champ.selectAll()
        return True

    @groupe
    def basculer_actif(self, cle) -> bool:
        """Désactive ou réactive une ligne (DC1). Rend le nouvel état."""
        ligne = self.ligne(cle)
        ligne["actif"] = not ligne["actif"]
        self.courante = tuple(cle)
        self._ranger()
        self.poser_fiche()
        self._montrer()
        return ligne["actif"]

    def dupliquer(self, cle) -> tuple:
        """Copie d'une ligne, désactivée pour un matériau (DC3). Rend sa clé."""
        import copy
        genre, rang = cle
        liste = self._liste(genre)
        double = copy.deepcopy(liste[rang])
        cle_nom = {PROPRIETE: "proprietes", MATERIAU: "materiaux", CONTACT: "contacts", REFERENCE: "references",
                   RIGIDE: "rigides", ARTICULATION: "articulations"}.get(genre, double.get("genre"))
        double["nom"] = self.definitions.nom_libre(cle_nom)
        if genre in (MATERIAU, RIGIDE, PROPRIETE, ARTICULATION):                 # DC3, DC12 : une copie active serait refusée
            double["actif"] = False
        liste.insert(rang + 1, double)
        self._apres_ajout(genre, rang + 1)
        return (genre, rang + 1)

    def demander_suppression(self, cle) -> bool:
        """GD18 : confirmation, avec ce qui utilise la ligne."""
        cle = tuple(cle)
        ligne = self.ligne(cle)
        if ligne is None:
            return False
        usages = []
        if cle[0] == REFERENCE:
            usages = self.onglet.usages(ligne["nom"])
        elif cle[0] == CONTACT:
            usages = [tr("historique {genre}").format(genre=s["genre"]) for s in self.onglet.modele.calcul.suivis
                      if s.get("famille") == "INTER" and s["selection"].lower() == ligne["nom"].lower()]
        if not self.onglet.confirmer_suppression(ligne["nom"], usages):
            return False
        self.supprimer(cle)
        return True

    @groupe
    def supprimer(self, cle) -> None:
        """Retire une ligne, sans question ; sa branche devient la ligne choisie."""
        genre, rang = cle
        branche = self._branche_de(cle)
        if genre == REFERENCE:
            self.onglet.modele.renommer_cible(self._liste(genre)[rang]["nom"], "")
        if genre == CONTACT:
            self.onglet.modele.renommer_contact(self._liste(genre)[rang]["nom"], "")
        del self._liste(genre)[rang]
        self.courante, self._avis = (BRANCHE, branche), ""
        self._ranger()
        self.poser_fiche()
        self._montrer()

    # --- sélections nommées (GD8, DC9) -------------------------------------------------------

    def selection_renommee(self, ancien: str, nouveau: str) -> None:
        """Appelé par l'onglet après un renommage."""
        if self.definitions.renommer_selection(ancien, nouveau):
            self._ranger()

    def selection_supprimee(self, nom: str) -> None:
        """Appelé par l'onglet après une suppression."""
        if self.definitions.oublier_selection(nom):
            self._ranger()

    # --- starter (GD3, GD5, GD6) -------------------------------------------------------------

    def copie_starter(self) -> Path:
        """La copie de travail que « Générer les deux .rad » produit : <inp>_0000.rad."""
        inp = self.onglet.chemin_maillage
        if self.onglet.modele:
            try:
                inp = self.onglet.modele.calcul.projet(inp)
            except ValueError:
                pass  # Le bilan signale le nom invalide et interdit la génération.
        return export.sorties(inp)[0]

    def problemes_export(self):
        problemes = self.problemes()
        self.definitions.remarques = []
        o = self.onglet
        types, _ = self._analyse_maillage()
        if o.modele and o.maillage is not None:
            for selection in o.modele.selections:
                try:
                    selection.verifier_maillage(o.empreinte_maillage)
                except ValueError as exc:
                    problemes.append(str(exc))
            if types is not None:
                actifs = any(ligne["actif"] for ligne in self.definitions.materiaux + self.definitions.contacts)
                problemes += export.problemes_affectations(
                    self.definitions, types, self.ressources() if actifs else None, o.modele.calcul.provisoire,
                    selections=o.modele.selections)
                problemes += self._interactions()
                if actifs:                               # nouvelle liste : `_rendu_interactions` est gardé en cache
                    self.definitions.remarques = self.definitions.remarques + export.remarques_formulation(
                        self.definitions, types, self.ressources())
        elif any(ligne["actif"] for ligne in self.definitions.materiaux + self.definitions.contacts):
            motif = getattr(self.ressources(), "motif_catalogue", "")
            if motif:
                problemes.append(motif)
        return problemes

    def _interactions(self) -> list[str]:
        """GD12. Refus lus dans le maillage ; les remarques vont dans les définitions."""
        o = self.onglet
        recettes = self._recettes() if self.definitions.contacts else []
        cle = (o.empreinte_maillage, repr(self.definitions.en_dict()), repr(o.modele.selections), repr(recettes),
               repr(o.modele.calcul.charges))
        if getattr(self, "_cle_interactions", None) != cle:
            try:
                refus, remarques = hl.interactions(
                    self.definitions, o.maillage, o.modele.selections, recettes,
                    {t: f.pieces for t, f in o.geometrie.faces.items()}, o.modele.calcul.charges)
                self._rendu_interactions = refus, remarques + hl.remarques_options(
                    self.definitions, recettes, getattr(self.ressources(), "catalogue", None))
            except ValueError as exc:
                self._rendu_interactions = [str(exc)], []
            self._cle_interactions = cle
        refus, self.definitions.remarques = self._rendu_interactions
        return refus

    def _maj_starter(self) -> None:
        """Demande le bilan (GD15) : tout de suite, ou une fois à la fin du geste."""
        self.onglet.regroupement.demander(BILAN, self._bilan)

    def _bilan(self) -> None:
        """GD15 : contrôle la mise en données et le montre partout où il sert."""
        o = self.onglet
        problemes = self.problemes_export()
        candidats = self._candidats()
        self.motifs = [self._motif(p, candidats) for p in problemes]
        if o.geometrie is not None and (o.maillage is None or o.maillage_perime()):
            self.motifs.insert(0, Motif(tr("Maillage à générer ou à actualiser."), True, (("resultat", 0),)))
        remarques = self.definitions.avertissements()
        self.remarques = [Motif(p, False, rattacher(p, candidats)) for p in remarques]
        self._marquer()
        self._dire_starter(problemes)
        if hasattr(o, "atelier_calcul"):
            o.atelier_calcul.poser_bilan(self.motifs, self.remarques)
        self.maj_bandeau()

    def _candidats(self) -> list[tuple]:
        """[(clé, nom)] des objets qu'un motif peut citer (BL3)."""
        def sujet(phrase):                               # « Pièce 3 » dans « Pièce 3 : absente… », toutes langues
            return phrase.partition(":")[0].strip()

        rendu = [((genre, i), l["nom"]) for genre in self._champs_nom for i, l in enumerate(self._liste(genre))]
        for tag, piece in self._pieces().items():        # les contrôles citent les pièces par leur numéro
            rendu += [((PIECE, tag), nom) for nom in (
                sujet(tr("Pièce {piece} : absente de la géométrie.").format(piece=tag)),
                sujet(tr("Volume {tag} : séparez les BRIC20 des autres solides.").format(tag=tag)), piece.nom)]
        modele = self.onglet.modele
        if modele is not None:
            c = modele.calcul
            rendu += [(("charges", i), x["nom"]) for i, x in enumerate(c.charges)]
            rendu += [(("suivis", i), x["selection"]) for i, x in enumerate(c.suivis)]
            rendu += [(("cartes", i), str(i + 1)) for i in range(len(c.cartes))]
            rendu += [(("selection", x.nom), x.nom) for x in modele.selections]
        return rendu

    def _motif(self, texte: str, candidats) -> Motif:
        """Motif de refus rattaché à son objet. Les pièces sans matériau sont nommées."""
        types, _ = self._analyse_maillage()
        sans = sorted(t for t in types or () if self.definitions.materiau_de_piece(t) is None)
        if sans and texte == tr("Volumes sans matériau actif : {tags}.").format(tags=sans):
            pieces = self._pieces()
            noms = ", ".join(pieces[t].nom if t in pieces else str(t) for t in sans)
            return Motif(tr("Pièces sans matériau actif : {noms}.").format(noms=noms), True,
                         tuple((PIECE, t) for t in sans))
        cles = rattacher(texte, candidats)
        if not cles and self.onglet.modele is not None:
            try:
                self.onglet.modele.calcul.engine(self.onglet.chemin_maillage.stem)
            except ValueError as exc:
                cles = (("engine", -1),) if str(exc) == texte else ()
        return Motif(texte, True, cles)

    def motifs_de(self, cle) -> list[str]:
        """Refus du dernier bilan qui concernent l'objet `cle`."""
        return [m.texte for m in self.motifs if cle in m.cles]

    def _marquer(self) -> None:
        """GD3 : alerte sur les lignes, leurs branches, et les onglets d'arbre."""
        jetons = hub_theme.courant()
        fautives = {cle for m in self.motifs for cle in m.cles}
        for cle, item in self._lignes.items():
            motifs = self.motifs_de(cle)
            if cle[0] == BRANCHE:
                enfants = [item.child(i) for i in range(item.childCount())]
                n = sum(tuple(e.data(0, ROLE)) in fautives for e in enfants)
                texte = f"{ALERTE} {n} / {len(enfants)}" if n else item.data(1, ROLE)
                motifs = [tr("{n} ligne(s) à corriger").format(n=n)] if n else []
            elif cle[0] == STARTER:
                motifs = [m.texte for m in self.motifs]
                texte = ALERTE if motifs else ""
            else:                                        # une pièce garde son matériau, ou « — »
                texte = ALERTE if motifs and cle[0] != PIECE else item.data(1, ROLE)
            item.setText(1, texte)
            item.setToolTip(1, "\n".join(motifs) or item.data(1, ROLE) or "")
            ligne = self.ligne(cle)
            if ligne is None or ligne["actif"]:
                item.setData(1, Qt.ForegroundRole, QColor(jetons.erreur_texte) if motifs else None)
        onglets = self.onglet.onglets_arbres
        calcul = {"engine", "charges", "suivis", "cartes"}
        genres = {cle[0] for cle in fautives}
        for arbre, alerte in ((self.arbre, bool(genres & {PIECE, *self._champs_nom})),
                              (getattr(getattr(self.onglet, "atelier_calcul", None), "arbre", None),
                               bool(genres & calcul))):
            rang = onglets.indexOf(arbre) if arbre is not None else -1
            if rang >= 0:
                onglets.setTabIcon(rang, hub_theme.icone("alerte", jetons.erreur_texte) if alerte else QIcon())
                onglets.setTabToolTip(rang, tr("Des lignes sont à corriger avant de générer.") if alerte else "")

    def maj_bandeau(self) -> None:
        """GG28 : ce qui manque à l'objet de la fiche affichée."""
        o = self.onglet
        devant = o.onglets_arbres.currentWidget()
        if devant is self.arbre:
            o.poser_bandeau([self._avis] * bool(self._avis) + self.motifs_de(self.courante))
        elif hasattr(o, "atelier_calcul") and devant is o.atelier_calcul.arbre:
            o.poser_bandeau(self.motifs_de(o.atelier_calcul.cle))
        elif o.onglets_arbres.currentIndex() == 0 and o.selection_courante is not None:
            o.poser_bandeau(self.motifs_de(("selection", o.selection_courante.nom)))
        else:
            o.poser_bandeau(())

    def _dire_starter(self, problemes) -> None:
        """Fiche Starter et bouton de la barre (GD3)."""
        copie = self.copie_starter()
        # Cache d’affichage seulement. L’écriture recontrôle les deux contenus.
        def signature(f):
            try:
                st = f.stat()
                return st.st_mtime_ns, st.st_size
            except FileNotFoundError:
                return None
        cle = copie, signature(copie), signature(dc.fichier_empreinte(copie))
        if getattr(self, "_cle_etat", None) != cle:
            self._etat_copie = dc.etat_starter(copie)
            self._cle_etat = cle
        etat = self._etat_copie
        lignes = [tr("Starter : {fichier}").format(fichier=copie.name),
                  {dc.ABSENT: tr("pas encore écrit"), dc.GENERE: tr("tel que SimulHub l'a écrit"),
                   dc.RETOUCHE: tr("retouché depuis (à la main ou dans la page Modèle du .rad) : il sera "
                                   "sauvegardé dans _radedit/ puis remplacé, après confirmation")}[etat]]
        if problemes:
            lignes.append(tr("À corriger avant d'écrire :"))
            lignes += ["⚠ " + m.texte for m in self.motifs]
        en_cours = self.tache is not None and self.tache.isRunning()
        if en_cours:
            lignes.append(tr("Génération du Starter et de l’Engine…"))
        self.etiquette_starter.setText("\n".join(lignes))
        self.etiquette_rapport.setText(self.dernier_rapport)
        pret = self.peut_ecrire()
        self.bouton_starter_fiche.setEnabled(pret)
        bouton = getattr(self.onglet, "bouton_starter", None)
        if bouton is not None:
            bouton.setEnabled(pret)

    def peut_ecrire(self) -> bool:
        """Maillage à jour, rien en cours (GD5)."""
        o = self.onglet
        return (o.modele is not None and o.maillage is not None and not o.maillage_perime()
                and not o._en_cours() and not (self.tache is not None and self.tache.isRunning()))

    def _demander_remplacement(self, copie: Path) -> bool:
        """GD6 : boîte Remplacer / Annuler (remplacée dans les tests)."""
        reponse = QMessageBox.question(
            self.onglet, tr("Fichier .rad retouché"),
            tr("{fichier} a été modifié depuis la dernière écriture par SimulHub (à la main ou dans la "
               "page Modèle du .rad). Le .shm fait foi : il sera sauvegardé dans _radedit/ puis refait "
               "depuis la CAO. Continuer ?").format(fichier=copie.name),
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel)
        return reponse == QMessageBox.Yes

    def ecrire_starter(self, attendre: bool = False) -> bool:
        """Lance une publication commune Starter et Engine, en arrière-plan."""
        from copy import copy, deepcopy
        if not self.peut_ecrire():
            return False
        o = self.onglet
        problemes = self.problemes_export()
        if problemes:
            self.dernier_rapport = ""
            self.bilan_calcul()
            return False
        projet = o.modele.calcul.projet(o.chemin_maillage.resolve())
        try:
            attendus = export.empreintes(projet)
            autoriser = [f for f in attendus if dc.etat_starter(f) == dc.RETOUCHE]
            if any(not self._demander_remplacement(f) for f in autoriser):
                return False
            # RS4 remplace les listes et le schéma. L'export garde leurs références initiales.
            ressources = copy(self.ressources()) if (self.definitions.materiaux or self.definitions.contacts) else None
            modele = deepcopy(o.modele)
            parametres = dict(
                projet=projet, m=o.maillage, pieces={t: p.nom for t, p in self._pieces().items()},
                selections=modele.selections, definitions=deepcopy(self.definitions), ressources=ressources,
                calcul=modele.calcul, attendus=attendus, autoriser=autoriser,
                liaisons=[(l["genre"], int(l["a"]["face"]), int(l["b"]["face"]))
                          for l in o._liaisons if l["actif"]],
                pieces_de_face={t: f.pieces for t, f in o.geometrie.faces.items()},
                verifier_source=modele.verifier_cao_chargee)
        except (OSError, ValueError, dc.ErreurDefinitions) as exc:
            self.dernier_rapport = str(exc)
            self.bilan_calcul()
            return False
        self.tache = TacheStarter(parametres, o)
        self.tache.finished.connect(self._starter_fini)
        self.dernier_rapport = ""
        self.onglet.setEnabled(False)
        self.tache.start()
        self.onglet._dire_etat(tr("Génération du Starter et de l’Engine…"))
        self._maj_starter()
        if attendre:
            self.tache.wait()
            from PySide6.QtWidgets import QApplication
            QApplication.processEvents()
        return True

    def bilan_calcul(self):
        atelier = self.onglet.atelier_calcul
        atelier.cle = ("export", -1)
        self.onglet.onglets_arbres.setCurrentWidget(atelier.arbre)
        atelier.remplir()

    @Slot()
    @groupe
    def _starter_fini(self) -> None:
        rendu, message = self.tache.rendu, self.tache.message
        self.tache.deleteLater()
        self.tache = None
        self.onglet.setEnabled(True)
        if rendu is None:
            self.dernier_rapport = tr("Échec de la génération : {motif}").format(motif=message)
        else:
            lignes = [tr("Starter écrit : {fichier}").format(fichier=rendu.copie.name),
                      tr("Engine écrit : {fichier}").format(fichier=rendu.moteur.name)] + rendu.lignes
            for sauvegarde in rendu.sauvegardes:
                lignes.append(tr("Ancienne copie sauvegardée : {chemin}").format(chemin=sauvegarde))
            self.dernier_rapport = "\n".join(lignes)
        self.onglet._maj_maillage()
        self.bilan_calcul()
