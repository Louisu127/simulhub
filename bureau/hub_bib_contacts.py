# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — bureau/hub_bib_contacts.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-22, M6 : types courants, recherche, protection des types employés, BK13–BK15) ; 1.2 (2026-12-22, M6 : recette proposée depuis le catalogue, BK12) ; 1.1 (2026-12-20, échanges sans catalogue) ; 1.0 (2026-12-19 : éditeur de la bibliothèque de contacts sorti de
          RadEdit (rad_gui_contacts 0.5), partagé par SimulHub et RadEdit Legacy)
================================================================================

ROLE DU MODULE
--------------
Éditeur des recettes de la bibliothèque de contacts de l'utilisateur
(`outils/RadEdit/rad_contacts.json`) : créer, modifier, supprimer, importer
et exporter des recettes, sans écrire de JSON. Ouvert par :
  - la page Modèle de SimulHub (hub_gui_modele, GM13) ;
  - RadEdit Legacy (menu Carte), qui le ré-exporte sous ses anciens noms
    (`rad_gui_contacts.BoiteContacts`, `BoiteExport`, `BoiteImport`).
L'ASSISTANT D'INSERTION de RadEdit (BoiteInsertionContact) reste dans
rad_gui_contacts : SimulHub a le sien (hub_gui_contact, BC1–BC3).

Choix de Louis (2026-12-19, carte de choix) : les éditeurs de RadEdit sont
DÉPLACÉS ici et traduits en français (catalogue anglais = textes d'origine).

Il ne contient AUCUNE logique de langage RADIOSS : tout contrôle, toute
composition, la lecture et l'écriture passent par radcoeur.rad_contacts
(K1–K11). Le code vient de rad_gui_contacts 0.5 (E1–E7), sans changement de
comportement sauf BK8 et BK9.

ORGANISATION DE LA BOÎTE
------------------------
    à gauche   la liste des recettes : Nouvelle, Dupliquer, Supprimer,
               Importer…, Exporter…
    à droite   nom, catégorie, description, puis cinq onglets :
      Rôles                  « projectile », « cible »
      Paramètres             grandeurs nommées, unité, valeur par défaut
      Surfaces et groupes    un par couple (rôle, mot-clé) — K6
      Interfaces             pour chaque /INTER : lignes retenues, et source
                             de chaque champ
      Aperçu                 texte composé avec des pièces et des ID FICTIFS,
                             et liste des problèmes de la recette

La boîte travaille sur une COPIE de la bibliothèque. Le formulaire est relu
dans la recette courante (`relire`) à chaque changement de recette, à chaque
changement d'onglet et avant l'enregistrement. L'écriture passe par l'atelier
(`enregistrer_contacts`), qui appelle rad_contacts (K1).

INVARIANTS
----------
BK1 (E1 de RadEdit) LES NOMS INTERNES NE CHANGENT JAMAIS APRÈS CRÉATION
    (rôles, paramètres), et un groupe ne se modifie pas : il se retire et se
    recrée. Ces noms sont référencés par les sources des champs. Le LIBELLÉ,
    lui, se modifie librement.
BK2 (E2) ON NE RETIRE PAS CE QUI EST UTILISÉ : le retrait est refusé, avec la
    liste des endroits où l'élément sert.
BK3 (E3) AUCUNE SAISIE PERDUE EN SILENCE. Une source qui désigne un élément
    absent reste affichée (« ⚠ ») et conservée ; une ligne de recette qui
    n'existe plus au catalogue (K2) est conservée et signalée. Une valeur
    illisible bloque l'opération en nommant le champ.
BK4 (E4) UNE RECETTE AVEC DES PROBLÈMES PEUT ÊTRE ENREGISTRÉE ; elle ne
    pourra pas être insérée tant que rad_contacts.problemes() n'est pas vide.
    Seuls un nom vide ou en double bloquent l'enregistrement.
BK5 (E5) L'APERÇU EST MARQUÉ FICTIF. Unités : celles du /BEGIN du deck de
    l'atelier (`texte_deck()`), sinon celles de rad_config.ini, origine
    affichée.
BK6 (E6) L'IMPORT VA DANS LA COPIE DE TRAVAIL, jamais directement dans le
    fichier. Importer la bibliothèque en service dans elle-même est refusé.
    En lecture seule (K4), l'import est désactivé.
BK7 (E7) LE REMPLACEMENT N'EST JAMAIS LE CHOIX PAR DÉFAUT à l'import ;
    l'export porte sur la copie de travail et n'écrit jamais sur la
    bibliothèque.
BK8 L'ATELIER. La boîte ne connaît ni SimulHub ni RadEdit : elle lit dans un
    « atelier » `catalogue`, `schema` (table des unités), `reglages`
    (contacts, police, taille_police, unites_par_defaut), `chemin_contacts`,
    `bibliotheque_contacts` (qu'elle met à jour après relecture),
    `enregistrer_contacts(bibliotheque) -> bool`, et, si présents,
    `dossier_echange()` et `texte_deck()` (texte du deck, ou None).
    Par défaut, l'atelier est le parent (fenêtre de RadEdit).
BK9 DEUX ÉDITEURS SUR LE MÊME FICHIER. À l'ouverture, la bibliothèque est
    RELUE sur le disque et son empreinte notée (rad_ressources RS5).
    « Enregistrer » est REFUSÉ si le fichier a changé depuis : rien n'est
    écrit, le message propose d'exporter pour réimporter après réouverture.
BK10 Textes en français, marqués pour la traduction (hub_langue). Les
    messages qui viennent de radcoeur (motifs de rad_contacts) ne sont pas
    traduits.
BK12 (1.2) « Depuis le catalogue… » crée une recette à deux rôles pour une carte
    /INTER choisie (K14 de rad_contacts). C'est un point de départ : les
    options restent à régler dans la fiche.
BK13 (1.3) « Types courants… » ajoute un type livré (K17), à une ou plusieurs
    interfaces, bâti sur le catalogue installé. C'est ensuite une recette
    comme une autre : elle peut être modifiée, dupliquée, exportée.
BK14 (1.3) UN TYPE EMPLOYÉ PAR L'ÉTUDE OUVERTE n'est ni supprimé, ni renommé
    en silence. L'atelier peut fournir `contacts_cites()` ->
    {type: [contacts]}. La suppression est refusée ; un renommage est
    confirmé à l'enregistrement, puisque l'étude cite le type par son nom.
    Les études fermées ne sont pas connues d'ici.
BK15 (1.3) Une ligne facultative dit sa condition ; un champ entier donne en
    bulle les valeurs documentées dans le .cfg (K15, K18).
BK11 Sans CFG, importer, exporter et enregistrer conservent les recettes
    telles quelles. Aucune relecture de la fiche ni validation de carte.
Décisions de conception (2026-10-27), à ne pas « corriger » sans en
rediscuter : la recette est supposée bien conçue ; l'insertion crée toujours
ses propres surfaces.
================================================================================
"""

from __future__ import annotations

import copy
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QGroupBox,
    QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLayout, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QTabWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from bureau.hub_gui_type_contact import BoiteTypeContact, Choix
from coeur.hub_langue import marquer, tr
from radcoeur import rad_contacts as rk
from radcoeur import rad_ressources
from radcoeur.rad_cartes import ErreurRadEdit
from radcoeur.rad_contacts import (
    CHAMP_RESERVE,
    Contact,
    GroupeContact,
    InterfaceContact,
    LigneContact,
    ParametreContact,
    Role,
)
from radcoeur.rad_unites import lire_begin
from radcoeur.rad_unites import systeme as systeme_unites

__version__ = "1.3"


def _relire(atelier):
    """(bibliothèque, empreinte, avertissement) relus sur le disque (BK9).

    L'empreinte est prise AVANT la lecture : un fichier modifié entre les deux
    donnera un refus à l'enregistrement, jamais un écrasement. L'atelier
    reçoit une copie de ce qui a été lu (il suit le disque).
    """
    chemin = atelier.chemin_contacts
    empreinte = rad_ressources.empreinte_bibliotheque(chemin)
    bibliotheque, avertissement = rk.charger(chemin)
    atelier.bibliotheque_contacts = copy.deepcopy(bibliotheque)
    return bibliotheque, empreinte, avertissement


# Rouge lisible sur fond clair comme sur fond sombre.
COULEUR_PROBLEME = "#D32F2F"

# Filtre des boîtes de fichiers de l'échange (même format que la bibliothèque).
FILTRE_ECHANGE = marquer("Recettes de contact (*.json);;Tous les fichiers (*)")

MESSAGE_CONFLIT = marquer(
    "La bibliothèque de contacts a été modifiée ailleurs (RadEdit ou SimulHub) depuis "
    "l'ouverture de cette fenêtre. Rien n'a été écrit, pour ne pas effacer ces modifications."
    "\n\nPour garder votre saisie : « Exporter… » les recettes concernées, fermez sans "
    "enregistrer, rouvrez la bibliothèque, puis « Importer… ».")

# Libellés des actions d'import, dans la boîte d'import (E7).
LIBELLES_IMPORT = {
    rk.IMPORT_AJOUTER: marquer("Ajouter"),
    rk.IMPORT_RENOMMER: marquer("Ajouter en « (importé) »"),
    rk.IMPORT_REMPLACER: marquer("Remplacer l'existante"),
    rk.IMPORT_IGNORER: marquer("Ne pas importer"),
}
LIBELLES_ETAT = {
    rk.ETAT_NOUVELLE: marquer("nouvelle"),
    rk.ETAT_NOM_PRIS: marquer("nom déjà dans la bibliothèque"),
    rk.ETAT_DOUBLON: marquer("nom en double dans le fichier"),
}

# Indices des onglets, dans l'ordre de construction.
ONGLET_ROLES, ONGLET_PARAMETRES, ONGLET_GROUPES, ONGLET_INTERFACES, ONGLET_APERCU = range(5)


def _item(texte: str, modifiable: bool = True) -> QTableWidgetItem:
    """Cellule de tableau ; non modifiable pour les noms internes (E1)."""
    item = QTableWidgetItem(texte)
    if not modifiable:
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
    return item


def _texte(tableau: QTableWidget, ligne: int, colonne: int) -> str:
    """Texte d'une cellule, vide si la cellule n'existe pas."""
    item = tableau.item(ligne, colonne)
    return item.text().strip() if item is not None else ""


def _tableau(entetes: list[str]) -> QTableWidget:
    """Tableau à sélection par ligne, colonnes étirées."""
    tableau = QTableWidget(0, len(entetes))
    tableau.setHorizontalHeaderLabels(entetes)
    tableau.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    tableau.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    tableau.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    tableau.verticalHeader().setVisible(False)
    return tableau


def _nom_interne_libre(base: str, pris: set[str]) -> str:
    """Nom interne dérivé d'un libellé : ASCII, « _ », unique.

    « Gap minimal » -> « gap_minimal » ; un doublon reçoit « _2 », « _3 ».
    """
    import unicodedata
    ascii_ = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    nom = "".join(c if c.isalnum() else "_" for c in ascii_.lower()).strip("_")
    while "__" in nom:
        nom = nom.replace("__", "_")
    if not nom or not nom[0].isalpha():
        nom = "x_" + nom if nom else "x"
    candidat, rang = nom, 2
    while candidat in pris:
        candidat, rang = f"{nom}_{rang}", rang + 1
    return candidat


class LigneEditee:
    """Widgets d'une ligne de carte dans l'onglet Interfaces.

    `candidate` est la ligne telle que le catalogue la propose ; `boite` est
    cochée si la ligne est retenue ; `combos[i]` et `fixes[i]` éditent la
    source du champ i.
    """

    def __init__(self, candidate: LigneContact, gabarit, boite: QGroupBox):
        self.candidate = candidate
        self.gabarit = gabarit
        self.boite = boite
        self.combos: list[QComboBox] = []
        self.fixes: list[QLineEdit] = []


class BoiteContacts(QDialog):
    """Crée, modifie et supprime les recettes de la bibliothèque de contacts.

    Voir l'en-tête du module pour l'organisation et les invariants BK1 à BK11.
    """

    def __init__(self, parent: QWidget, atelier=None):
        super().__init__(parent)
        # BK8 : l'atelier ; par défaut le parent (fenêtre de RadEdit Legacy).
        self.fenetre = atelier if atelier is not None else parent
        self.catalogue = self.fenetre.catalogue
        self.unites = self.fenetre.schema.unites          # table du schéma (G11)
        self.reglages_contacts = self.fenetre.reglages.contacts
        # BK9 : relue sur le disque, empreinte notée.
        self.bibliotheque, self.empreinte, avertissement_lecture = _relire(self.fenetre)
        # BK14 : nom de chaque recette telle que le fichier la connaît.
        self.noms_ouverts = {id(c): c.nom for c in self.bibliotheque.contacts}
        self.courant: Contact | None = None
        self.interface_courante: InterfaceContact | None = None
        self.lignes_editees: list[LigneEditee] = []
        # Lignes de l'interface courante qui n'existent plus au catalogue (E3).
        self.lignes_orphelines: list[LigneContact] = []
        self.modifie = False
        self._chargement = False

        self.setWindowTitle(tr("Bibliothèque de contacts"))
        self.resize(1200, 780)
        disposition = QHBoxLayout(self)

        # --- liste des recettes ---------------------------------------------
        gauche = QVBoxLayout()
        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText(tr("Rechercher"))
        self.recherche.setClearButtonEnabled(True)
        self.recherche.textChanged.connect(self.filtrer)
        gauche.addWidget(self.recherche)
        self.liste = QListWidget()
        self.liste.currentItemChanged.connect(self._changer_de_recette)
        gauche.addWidget(self.liste, 1)
        for libelle, action in ((tr("Types courants…"), lambda: self.nouvelle_type_courant()),
                                (tr("Nouvelle"), self.nouvelle),
                                (tr("Depuis le catalogue…"), lambda: self.nouvelle_du_catalogue()),
                                (tr("Dupliquer"), self.dupliquer),
                                (tr("Supprimer"), self.supprimer)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(action)
            bouton.setEnabled(self.catalogue is not None)
            gauche.addWidget(bouton)
        # Échange (0.2). `lambda` : clicked transmet un booléen qui serait pris
        # pour le chemin.
        self.bouton_importer = QPushButton(tr("Importer…"))
        self.bouton_importer.setToolTip(
            tr("Ajoute les recettes d'un fichier .json (format de rad_contacts.json). Rien "
               "n'est écrasé sans votre choix ; enregistrez ensuite."))
        self.bouton_importer.clicked.connect(lambda: self.importer())
        self.bouton_exporter = QPushButton(tr("Exporter…"))
        self.bouton_exporter.setToolTip(
            tr("Écrit les recettes choisies dans un autre fichier .json."))
        self.bouton_exporter.clicked.connect(lambda: self.exporter())
        gauche.addWidget(self.bouton_importer)
        gauche.addWidget(self.bouton_exporter)
        disposition.addLayout(gauche, 1)

        # --- fiche --------------------------------------------------------------
        droite = QVBoxLayout()
        if self.catalogue is None:
            note = QLabel(tr("Catalogue CFG absent. Vous pouvez importer, exporter et enregistrer les recettes. "
                             "Pour les modifier ou les vérifier, configurez cfg_radioss dans rad_config.ini "
                             "puis redémarrez SimulHub."))
            note.setWordWrap(True)
            droite.addWidget(note)
        entete = QFormLayout()
        self.nom = QLineEdit()
        self.nom.setToolTip(tr("Entre dans le titre de chaque carte créée (latin-1, une ligne)."))
        self.categorie = QLineEdit()
        self.categorie.setPlaceholderText(tr("ex. balistique"))
        self.description = QLineEdit()
        for libelle, saisie in ((tr("Nom :"), self.nom), (tr("Catégorie :"), self.categorie),
                                (tr("Description :"), self.description)):
            saisie.textChanged.connect(self._marquer)
            entete.addRow(libelle, saisie)
        droite.addLayout(entete)

        self.onglets = QTabWidget()
        self.onglets.addTab(self._onglet_roles(), tr("Rôles"))
        self.onglets.addTab(self._onglet_parametres(), tr("Paramètres"))
        self.onglets.addTab(self._onglet_groupes(), tr("Surfaces et groupes"))
        self.onglets.addTab(self._onglet_interfaces(), tr("Interfaces"))
        self.onglets.addTab(self._onglet_apercu(), tr("Aperçu"))
        self.onglets.currentChanged.connect(self._changer_d_onglet)
        droite.addWidget(self.onglets, 1)

        self.etat = QLabel("")
        self.etat.setWordWrap(True)
        droite.addWidget(self.etat)

        boutons = QHBoxLayout()
        boutons.addStretch(1)
        self.bouton_enregistrer = QPushButton(tr("Enregistrer"))
        self.bouton_enregistrer.clicked.connect(self.enregistrer)
        boutons.addWidget(self.bouton_enregistrer)
        fermer = QPushButton(tr("Fermer"))
        fermer.clicked.connect(self.close)
        boutons.addWidget(fermer)
        droite.addLayout(boutons)
        disposition.addLayout(droite, 3)

        if self.bibliotheque.lecture_seule:
            # K4 : le fichier était illisible, rien ne doit l'écraser.
            self.bouton_enregistrer.setEnabled(False)
            self.bouton_importer.setEnabled(False)                     # E6
            self.bouton_importer.setToolTip(tr("Bibliothèque en lecture seule : un import ne "
                                               "pourrait pas être enregistré."))
            self.etat.setText(self.bibliotheque.motif)
            self.etat.setStyleSheet(f"color: {COULEUR_PROBLEME};")
        elif avertissement_lecture:
            self.etat.setText(avertissement_lecture)
            self.etat.setStyleSheet(f"color: {COULEUR_PROBLEME};")

        self._remplir_liste()
        self._activer_fiche(self.courant is not None)

    # =========================================================================
    # Construction des onglets
    # =========================================================================

    def _boutons(self, *paires) -> QHBoxLayout:
        """Rangée de boutons (libellé, action), alignée à gauche."""
        rangee = QHBoxLayout()
        for libelle, action in paires:
            bouton = QPushButton(libelle)
            bouton.clicked.connect(action)
            rangee.addWidget(bouton)
        rangee.addStretch(1)
        return rangee

    def _onglet_roles(self) -> QWidget:
        page = QWidget()
        disposition = QVBoxLayout(page)
        aide = QLabel(
            tr("Un rôle reçoit une ou plusieurs pièces du deck à l'insertion. Le nom interne est "
               "fixé à la création ; le libellé se modifie librement.")
        )
        aide.setWordWrap(True)
        disposition.addWidget(aide)
        self.tableau_roles = _tableau([tr("Nom interne"), tr("Libellé"), tr("Description")])
        self.tableau_roles.itemChanged.connect(self._marquer)
        disposition.addWidget(self.tableau_roles, 1)
        disposition.addLayout(self._boutons((tr("Ajouter un rôle…"), self.ajouter_role),
                                            (tr("Retirer"), self.retirer_role)))
        return page

    def _onglet_parametres(self) -> QWidget:
        page = QWidget()
        disposition = QVBoxLayout(page)
        aide = QLabel(
            tr("Un paramètre porte une unité : sa valeur est convertie dans les unités du deck. "
               "Un champ RÉEL ne reçoit qu'un paramètre (K3). Un paramètre entier est sans "
               "dimension (unité « - »).")
        )
        aide.setWordWrap(True)
        disposition.addWidget(aide)
        self.tableau_parametres = _tableau(
            [tr("Nom interne"), tr("Libellé"), tr("Unité"), tr("Type"), tr("Défaut"),
             tr("Description")])
        self.tableau_parametres.itemChanged.connect(self._marquer)
        disposition.addWidget(self.tableau_parametres, 1)
        disposition.addLayout(self._boutons((tr("Ajouter un paramètre…"), self.ajouter_parametre),
                                            (tr("Retirer"), self.retirer_parametre)))
        return page

    def _onglet_groupes(self) -> QWidget:
        page = QWidget()
        disposition = QVBoxLayout(page)
        aide = QLabel(
            tr("Une surface ou un groupe de nœuds par couple (rôle, mot-clé). Il est créé une "
               "fois à l'insertion et réutilisé par toutes les interfaces qui le citent. Pour le "
               "changer, retirez-le et ajoutez-en un autre.")
        )
        aide.setWordWrap(True)
        disposition.addWidget(aide)
        self.tableau_groupes = _tableau([tr("Rôle"), tr("Mot-clé"), tr("Clé")])
        self.tableau_groupes.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        disposition.addWidget(self.tableau_groupes, 1)
        disposition.addLayout(self._boutons((tr("Ajouter…"), self.ajouter_groupe),
                                            (tr("Retirer"), self.retirer_groupe)))
        return page

    def _onglet_interfaces(self) -> QWidget:
        page = QWidget()
        disposition = QHBoxLayout(page)

        gauche = QVBoxLayout()
        self.liste_interfaces = QListWidget()
        self.liste_interfaces.currentItemChanged.connect(self._changer_d_interface)
        gauche.addWidget(self.liste_interfaces, 1)
        for libelle, action in ((tr("Ajouter…"), self.ajouter_interface),
                                (tr("Renommer…"), self.renommer_interface),
                                (tr("Retirer"), self.retirer_interface)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(action)
            gauche.addWidget(bouton)
        disposition.addLayout(gauche, 1)

        droite = QVBoxLayout()
        self.avertissement_interface = QLabel("")
        self.avertissement_interface.setWordWrap(True)
        self.avertissement_interface.setStyleSheet(f"color: {COULEUR_PROBLEME};")
        droite.addWidget(self.avertissement_interface)
        self.conteneur_lignes = QWidget()
        self.disposition_lignes = QVBoxLayout(self.conteneur_lignes)
        self.disposition_lignes.setContentsMargins(0, 0, 0, 0)
        # Sans cette contrainte, la zone défilante écrase les lignes à la
        # hauteur de la fenêtre au lieu de faire défiler : les tableaux, de
        # hauteur fixe, se recouvrent alors (relevé sur capture offscreen).
        self.disposition_lignes.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setWidget(self.conteneur_lignes)
        droite.addWidget(defilement, 1)
        disposition.addLayout(droite, 4)
        return page

    def _onglet_apercu(self) -> QWidget:
        page = QWidget()
        disposition = QVBoxLayout(page)
        self.origine_apercu = QLabel("")
        self.origine_apercu.setWordWrap(True)
        disposition.addWidget(self.origine_apercu)
        self.problemes = QLabel("")
        self.problemes.setWordWrap(True)
        self.problemes.setStyleSheet(f"color: {COULEUR_PROBLEME};")
        disposition.addWidget(self.problemes)
        self.apercu = QPlainTextEdit()
        self.apercu.setReadOnly(True)
        police = QFont(self.fenetre.reglages.police, self.fenetre.reglages.taille_police)
        police.setFixedPitch(True)
        self.apercu.setFont(police)
        self.apercu.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        disposition.addWidget(self.apercu, 1)
        disposition.addLayout(self._boutons((tr("Actualiser"), self.rafraichir_apercu)))
        return page

    # =========================================================================
    # Liste des recettes
    # =========================================================================

    def _marquer(self, *_arguments) -> None:
        """Note une modification, sauf pendant le remplissage du formulaire."""
        if not self._chargement:
            self.modifie = True

    def _remplir_liste(self, selection: str = "") -> None:
        """Remplit la liste des recettes et sélectionne `selection` (ou la première)."""
        self._chargement = True
        self.liste.clear()
        for contact in self.bibliotheque.contacts:
            texte = contact.nom + (f"   [{contact.categorie}]" if contact.categorie else "")
            item = QListWidgetItem(texte)
            item.setData(Qt.ItemDataRole.UserRole, id(contact))
            self.liste.addItem(item)
        self.filtrer()
        self._chargement = False
        cible = next((i for i, c in enumerate(self.bibliotheque.contacts)
                      if c.nom == selection), 0)
        if self.bibliotheque.contacts:
            self.liste.setCurrentRow(cible)
            # Si la ligne était déjà courante, Qt n'émet rien : on affiche à la main.
            if self._contact_de(self.liste.currentItem()) is not self.courant:
                self._changer_de_recette(self.liste.currentItem(), None)
        else:
            self.courant = None
            self._afficher(None)

    def filtrer(self, *_args) -> None:
        """Masque les recettes sans rapport ; la recette affichée reste choisie."""
        cherche = self.recherche.text().strip().casefold()
        for i in range(self.liste.count()):
            contact = self._contact_de(self.liste.item(i))
            contenu = " ".join((contact.nom, contact.categorie, contact.description,
                                rk.resume_interfaces(contact))) if contact else ""
            self.liste.item(i).setHidden(cherche not in contenu.casefold())

    def _contact_de(self, item: QListWidgetItem | None) -> Contact | None:
        if item is None:
            return None
        cle = item.data(Qt.ItemDataRole.UserRole)
        return next((c for c in self.bibliotheque.contacts if id(c) == cle), None)

    def _changer_de_recette(self, courant, precedent) -> None:
        """Relit la recette quittée, puis affiche la nouvelle (E3)."""
        if self._chargement:
            return
        if self.courant is not None:
            motif = self.relire()
            if motif:
                # Revenir sur la recette fautive sans perdre la saisie.
                QMessageBox.warning(self, tr("Saisie incomplète"), motif)
                self._chargement = True
                self.liste.setCurrentItem(precedent)
                self._chargement = False
                return
        self.courant = self._contact_de(courant)
        self._afficher(self.courant)

    def _activer_fiche(self, actif: bool) -> None:
        for widget in (self.nom, self.categorie, self.description, self.onglets):
            widget.setEnabled(actif and self.catalogue is not None)

    def _noms_de_recettes(self) -> set[str]:
        return {c.nom for c in self.bibliotheque.contacts}

    def _nom_libre(self, base: str) -> str:
        nom, rang = base, 2
        while nom in self._noms_de_recettes():
            nom, rang = f"{base} ({rang})", rang + 1
        return nom

    def nouvelle(self) -> None:
        """Crée une recette vide, avec deux rôles usuels à renommer au besoin."""
        if self.catalogue is None or (self.courant is not None and self.relire()):
            return
        contact = Contact(
            nom=self._nom_libre(tr("Nouveau contact")),
            version_radioss=self.catalogue.version,
            roles=[Role("role_a", tr("Rôle A")), Role("role_b", tr("Rôle B"))],
        )
        self.bibliotheque.contacts.append(contact)
        self.modifie = True
        self._remplir_liste(contact.nom)

    def nouvelle_type_courant(self, nom: str | None = None) -> bool:
        """BK13. Ajoute à la bibliothèque un type livré avec SimulHub."""
        if self.catalogue is None or (self.courant is not None and self.relire()):
            return False
        try:
            types = {t.nom: t for t in rk.types_courants()}
            if nom is None:
                choix = []
                for t in types.values():
                    try:
                        recette, motif = rk.recette_du_type(self.catalogue, t), ""
                        interfaces = tuple(f"{i.nom} ({i.mot_cle.removeprefix('/INTER/')})" for i in recette.interfaces)
                    except ErreurRadEdit as erreur:
                        interfaces, motif = t.cartes, str(erreur)
                    choix.append(Choix(t.nom, t.categorie, t.description,
                                       tuple(r["libelle"] for r in t.brut["roles"]), interfaces, motif))
                boite = BoiteTypeContact(choix, self, tr("Types de contact courants"))
                try:
                    if not boite.exec():
                        return False
                    nom = boite.choix.nom
                finally:
                    boite.deleteLater()
            contact = rk.recette_du_type(self.catalogue, types[nom], self._nom_libre(nom))
        except (ErreurRadEdit, KeyError) as erreur:
            QMessageBox.warning(self, tr("Type non ajouté"), str(erreur))
            return False
        self.bibliotheque.contacts.append(contact)
        self.modifie = True
        self.recherche.clear()
        self._remplir_liste(contact.nom)
        self.etat.setStyleSheet("")
        self.etat.setText(tr("Type ajouté. Réglez ses paramètres, puis enregistrez la bibliothèque."))
        return True

    def _cites(self) -> dict[str, list[str]]:
        """BK14. {type: contacts de l'étude ouverte}, vide si l'atelier n'en sait rien."""
        fournir = getattr(self.fenetre, "contacts_cites", None)
        return fournir() if callable(fournir) else {}

    def nouvelle_du_catalogue(self, choix: str | None = None) -> None:
        """BK12. Recette à deux rôles pour une carte /INTER du catalogue."""
        if self.catalogue is None or (self.courant is not None and self.relire()):
            return
        if choix is None:
            alias = rk.alias_d_interfaces(self.catalogue)
            if not alias:
                QMessageBox.warning(self, tr("Aucune interface"),
                                    tr("Le catalogue ne décrit aucune carte /INTER."))
                return
            choix, ok = QInputDialog.getItem(self, tr("Nouvelle recette"), tr("Carte /INTER :"), alias, 0, False)
            if not ok:
                return
        try:
            contact, avertissement = rk.proposer_recette(
                self.catalogue, f"/INTER/{choix}", self._nom_libre(choix.replace("/", " ")))
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, tr("Recette non proposée"), str(erreur))
            return
        self.bibliotheque.contacts.append(contact)
        self.modifie = True
        self._remplir_liste(contact.nom)
        self.etat.setText(avertissement)

    def dupliquer(self) -> None:
        if self.courant is None or self.relire():
            return
        copie = copy.deepcopy(self.courant)
        copie.nom = self._nom_libre(self.courant.nom + " " + tr("(copie)"))
        self.bibliotheque.contacts.append(copie)
        self.modifie = True
        self._remplir_liste(copie.nom)

    def supprimer(self) -> None:
        if self.courant is None:
            return
        # Nom enregistré : celui que l'étude cite, même si la fiche a changé.
        emplois = self._cites().get(self.noms_ouverts.get(id(self.courant), self.courant.nom))
        if emplois:                                                     # BK14
            QMessageBox.warning(self, tr("Suppression refusée"), tr(
                "« {nom} » est employé par l'étude ouverte : {contacts}. Changez d'abord le type de ces "
                "contacts.").format(nom=self.courant.nom, contacts=", ".join(emplois)))
            return
        reponse = QMessageBox.question(
            self, tr("Supprimer la recette"),
            tr("Supprimer la recette « {nom} » ? Elle ne sera retirée du fichier qu'à "
               "l'enregistrement.").format(nom=self.courant.nom),
        )
        if reponse != QMessageBox.StandardButton.Yes:
            return
        self.bibliotheque.contacts = [c for c in self.bibliotheque.contacts
                                      if c is not self.courant]
        self.courant = None
        self.modifie = True
        self._remplir_liste()

    # =========================================================================
    # Affichage d'une recette
    # =========================================================================

    def _afficher(self, contact: Contact | None) -> None:
        """Remplit tout le formulaire depuis une recette (ou le vide)."""
        self._chargement = True
        try:
            self._activer_fiche(contact is not None)
            self.nom.setText(contact.nom if contact else "")
            self.categorie.setText(contact.categorie if contact else "")
            self.description.setText(contact.description if contact else "")
            self._remplir_roles(contact)
            self._remplir_parametres(contact)
            self._remplir_groupes(contact)
            self._remplir_interfaces(contact)
        finally:
            self._chargement = False
        if self.onglets.currentIndex() == ONGLET_APERCU:
            self.rafraichir_apercu()

    def _remplir_roles(self, contact: Contact | None) -> None:
        self.tableau_roles.setRowCount(0)
        for role in (contact.roles if contact else []):
            rang = self.tableau_roles.rowCount()
            self.tableau_roles.insertRow(rang)
            self.tableau_roles.setItem(rang, 0, _item(role.nom, modifiable=False))  # E1
            self.tableau_roles.setItem(rang, 1, _item(role.libelle))
            self.tableau_roles.setItem(rang, 2, _item(role.description))

    def _remplir_parametres(self, contact: Contact | None) -> None:
        self.tableau_parametres.setRowCount(0)
        for parametre in (contact.parametres if contact else []):
            rang = self.tableau_parametres.rowCount()
            self.tableau_parametres.insertRow(rang)
            self.tableau_parametres.setItem(rang, 0, _item(parametre.nom, modifiable=False))
            self.tableau_parametres.setItem(rang, 1, _item(parametre.libelle))
            unite = QComboBox()
            unite.addItems(sorted(self.unites, key=lambda s: (self.unites[s].dimension, s)))
            if parametre.unite not in self.unites:
                unite.addItem(parametre.unite)                  # E3 : gardée, signalée
            unite.setCurrentText(parametre.unite)
            unite.currentIndexChanged.connect(self._marquer)
            self.tableau_parametres.setCellWidget(rang, 2, unite)
            genre = QComboBox()
            genre.addItems(list(rk.TYPES_PARAMETRE))
            genre.setCurrentText(parametre.type)
            genre.currentIndexChanged.connect(self._marquer)
            self.tableau_parametres.setCellWidget(rang, 3, genre)
            defaut = "" if parametre.defaut is None else format(parametre.defaut, ".12g")
            self.tableau_parametres.setItem(rang, 4, _item(defaut))
            self.tableau_parametres.setItem(rang, 5, _item(parametre.description))

    def _remplir_groupes(self, contact: Contact | None) -> None:
        self.tableau_groupes.setRowCount(0)
        for groupe in (contact.groupes if contact else []):
            rang = self.tableau_groupes.rowCount()
            self.tableau_groupes.insertRow(rang)
            role = contact.role(groupe.role)
            libelle = role.libelle if role else f"⚠ {groupe.role}"
            self.tableau_groupes.setItem(rang, 0, _item(libelle, False))
            self.tableau_groupes.setItem(rang, 1, _item(groupe.mot_cle, False))
            self.tableau_groupes.setItem(rang, 2, _item(groupe.nom, False))

    def _remplir_interfaces(self, contact: Contact | None, selection: str = "") -> None:
        """Liste des interfaces ; l'éditeur de lignes suit la sélection."""
        ancien = self._chargement
        self._chargement = True
        self.liste_interfaces.clear()
        for interface in (contact.interfaces if contact else []):
            self.liste_interfaces.addItem(f"{interface.nom}   ({interface.mot_cle})")
        self._chargement = ancien
        self.interface_courante = None
        interfaces = contact.interfaces if contact else []
        rang = next((i for i, f in enumerate(interfaces) if f.nom == selection), 0)
        if interfaces:
            self.liste_interfaces.setCurrentRow(rang)
            # setCurrentRow n'émet rien si le rang n'a pas changé : on affiche.
            self.interface_courante = interfaces[rang]
        self._afficher_interface(self.interface_courante)

    # =========================================================================
    # Éditeur de lignes d'une interface
    # =========================================================================

    def _vider_lignes(self) -> None:
        while self.disposition_lignes.count():
            element = self.disposition_lignes.takeAt(0)
            widget = element.widget()
            if widget is not None:
                # Détacher AVANT deleteLater : sinon l'ancien widget reste
                # affiché, hors disposition, par-dessus le nouveau jusqu'au
                # prochain passage de la boucle d'événements.
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        self.lignes_editees = []
        self.lignes_orphelines = []

    def _afficher_interface(self, interface: InterfaceContact | None) -> None:
        """Une boîte cochable par ligne proposée par le catalogue.

        Les lignes de la recette sont reconnues par format ET noms (K2). Une
        ligne de la recette absente du catalogue est conservée à part (E3).
        """
        ancien = self._chargement
        self._chargement = True
        try:
            self._vider_lignes()
            self.avertissement_interface.setText("")
            if interface is None or self.courant is None or self.catalogue is None:
                return
            carte = rk.carte_de(self.catalogue, interface.mot_cle)
            if carte is None or carte.famille != "INTER":
                self.avertissement_interface.setText(
                    tr("« {mot_cle} » est inconnu du catalogue {version} : les lignes de cette "
                       "interface sont gardées telles quelles mais ne peuvent pas être "
                       "modifiées.").format(mot_cle=interface.mot_cle,
                                             version=self.catalogue.version)
                )
                self.lignes_orphelines = list(interface.lignes)
                return
            candidates, avertissement = rk.lignes_par_defaut(carte)
            retenues = {(l.format, l.champs): l for l in interface.lignes}
            reconnues: set[tuple[str, tuple[str, ...]]] = set()
            for numero, candidate in enumerate(candidates, 1):
                cle = (candidate.format, candidate.champs)
                ligne = retenues.get(cle)
                if ligne is not None:
                    reconnues.add(cle)
                gabarit = rk.trouver_gabarit(carte, candidate.format, candidate.champs)
                self._ajouter_ligne(numero, ligne or candidate, gabarit,
                                    retenue=ligne is not None)
            self.lignes_orphelines = [l for l in interface.lignes
                                      if (l.format, l.champs) not in reconnues]
            messages = [avertissement] if avertissement else []
            if self.lignes_orphelines:
                messages.append(
                    tr("{nombre} ligne(s) de cette recette n'existent plus dans le catalogue "
                       "{version} (K2). Elles sont gardées, mais la recette ne peut pas être "
                       "insérée.").format(nombre=len(self.lignes_orphelines),
                                          version=self.catalogue.version)
                )
            self.avertissement_interface.setText("\n".join(messages))
            self.disposition_lignes.addStretch(1)
        finally:
            self._chargement = ancien

    def _choix_de_sources(self, champ) -> list[tuple[str, str]]:
        """(libellé, source) proposés pour un champ, selon son type (K3)."""
        contact = self.courant
        choix = [(tr("Vide (défaut RADIOSS)"), "")]
        if champ.nom in (CHAMP_RESERVE, rk.CHAMP_VIDE):
            return choix
        if champ.type == "texte":
            choix.append((tr("Titre généré"), rk.SOURCE_TITRE))
            return choix
        if champ.type == "entier":
            choix.append((tr("Valeur fixe (entier)"), rk.PREFIXE_FIXE))
            for groupe in contact.groupes:
                role = contact.role(groupe.role)
                libelle = role.libelle if role else groupe.role
                choix.append((tr("ID de : {role} {mot_cle}").format(role=libelle, mot_cle=groupe.mot_cle),
                              rk.PREFIXE_GROUPE + groupe.nom))
        for parametre in contact.parametres:
            if champ.type == "entier" and parametre.type != "entier":
                continue
            choix.append((tr("Paramètre : {nom} [{unite}]").format(nom=parametre.libelle,
                                                                  unite=parametre.unite),
                          rk.PREFIXE_PARAMETRE + parametre.nom))
        return choix

    def _ajouter_ligne(self, numero: int, ligne: LigneContact, gabarit, retenue: bool) -> None:
        """Une ligne de carte : case « retenue » et un tableau de ses champs."""
        noms = ", ".join(c.etiquette or c.nom for c in gabarit.champs
                         if c.nom not in (CHAMP_RESERVE, rk.CHAMP_VIDE)) or tr("réservée")
        titre = tr("Ligne {numero} : {noms}").format(numero=numero, noms=noms)
        carte = rk.carte_de(self.catalogue, self.interface_courante.mot_cle) if self.interface_courante else None
        if gabarit.condition and carte is not None:                     # BK15
            titre += "\n" + tr("écrite seulement si {condition}").format(
                condition=rk.condition_en_clair(carte, gabarit.condition))
        documentes = rk.choix_des_champs(self.catalogue, self.interface_courante.mot_cle) if carte else {}
        boite = QGroupBox(titre)
        boite.setCheckable(True)
        boite.setChecked(retenue)
        boite.toggled.connect(self._marquer)
        disposition = QVBoxLayout(boite)
        tableau = QTableWidget(len(gabarit.champs), 4)
        tableau.setHorizontalHeaderLabels([tr("Champ"), tr("Type"), tr("Source"), tr("Valeur fixe")])
        tableau.verticalHeader().setVisible(False)
        # La colonne Source prend la place restante : ses libellés sont les plus
        # longs (« ID de : Projectile /SURF/PART/EXT »).
        entete = tableau.horizontalHeader()
        for colonne, mode in ((0, QHeaderView.ResizeMode.ResizeToContents),
                              (1, QHeaderView.ResizeMode.ResizeToContents),
                              (2, QHeaderView.ResizeMode.Stretch),
                              (3, QHeaderView.ResizeMode.Fixed)):
            entete.setSectionResizeMode(colonne, mode)
        tableau.setColumnWidth(3, 110)
        editee = LigneEditee(ligne, gabarit, boite)

        for rang, (champ, source) in enumerate(zip(gabarit.champs, ligne.sources)):
            libelle = champ.etiquette or champ.nom
            tableau.setItem(rang, 0, _item(f"{libelle}  ({champ.nom})", False))
            tableau.setItem(rang, 1, _item(f"{champ.type}, {champ.largeur} col.", False))
            combo = QComboBox()
            for texte, valeur in self._choix_de_sources(champ):
                combo.addItem(texte, valeur)
            genre, argument = rk.decomposer_source(source)
            if genre == "fixe":
                indice = combo.findData(rk.PREFIXE_FIXE)
            else:
                indice = combo.findData(source)
            if indice < 0:
                # E3 : source qui ne correspond à aucun choix (élément retiré,
                # type devenu incompatible). Gardée telle quelle, signalée.
                combo.addItem(f"⚠ {source}", source)
                indice = combo.count() - 1
            combo.setCurrentIndex(indice)
            fixe = QLineEdit(argument if genre == "fixe" else "")
            fixe.setEnabled(genre == "fixe")
            if champ.type == "entier" and documentes.get(champ.nom):
                bulle = "\n".join(documentes[champ.nom].values())
                for widget in (combo, fixe):
                    widget.setToolTip(bulle)
            combo.currentIndexChanged.connect(
                lambda _i, c=combo, f=fixe: f.setEnabled(c.currentData() == rk.PREFIXE_FIXE))
            combo.currentIndexChanged.connect(self._marquer)
            fixe.textChanged.connect(self._marquer)
            if champ.nom in (CHAMP_RESERVE, rk.CHAMP_VIDE):
                combo.setEnabled(False)
                combo.setToolTip(tr("Colonnes réservées vides par le .cfg."))
            tableau.setCellWidget(rang, 2, combo)
            tableau.setCellWidget(rang, 3, fixe)
            editee.combos.append(combo)
            editee.fixes.append(fixe)

        tableau.resizeRowsToContents()
        hauteur = tableau.horizontalHeader().height() + 4 + sum(
            tableau.rowHeight(r) for r in range(tableau.rowCount()))
        tableau.setFixedHeight(hauteur)
        disposition.addWidget(tableau)
        self.disposition_lignes.addWidget(boite)
        self.lignes_editees.append(editee)

    def _relire_interface(self) -> str:
        """Relit l'éditeur de lignes dans l'interface courante. Motif ou vide."""
        interface = self.interface_courante
        if interface is None or not self.lignes_editees:
            return ""                    # carte inconnue : lignes intouchées (E3)
        lignes: list[LigneContact] = []
        for editee in self.lignes_editees:
            if not editee.boite.isChecked():
                continue
            sources = []
            for champ, combo, fixe in zip(editee.gabarit.champs, editee.combos, editee.fixes):
                valeur = combo.currentData()
                if valeur == rk.PREFIXE_FIXE:
                    texte = fixe.text().strip()
                    if not texte:
                        return tr("Interface « {interface} », champ {champ} : valeur fixe vide. "
                                  "Choisissez « Vide » pour garder le défaut de RADIOSS.").format(
                            interface=interface.nom, champ=champ.etiquette or champ.nom)
                    valeur = rk.PREFIXE_FIXE + texte
                sources.append(valeur)
            lignes.append(LigneContact(format=editee.candidate.format,
                                       champs=editee.candidate.champs, sources=sources))
        interface.lignes = lignes + self.lignes_orphelines
        return ""

    def _changer_d_interface(self, courant, _precedent) -> None:
        if self._chargement or self.courant is None:
            return
        motif = self._relire_interface()
        if motif:
            QMessageBox.warning(self, tr("Saisie incomplète"), motif)
        rang = self.liste_interfaces.row(courant) if courant is not None else -1
        interfaces = self.courant.interfaces
        self.interface_courante = interfaces[rang] if 0 <= rang < len(interfaces) else None
        self._afficher_interface(self.interface_courante)

    # =========================================================================
    # Relecture du formulaire (E3)
    # =========================================================================

    def relire(self) -> str:
        """Relit tout le formulaire dans la recette courante. Motif, ou vide.

        Ne modifie la recette que si toute la saisie est lisible : une valeur
        par défaut illisible laisse la recette intacte et nomme le paramètre.
        """
        contact = self.courant
        if contact is None or self.catalogue is None:
            return ""
        # Paramètres d'abord : seule source d'erreur de lecture.
        parametres: list[ParametreContact] = []
        for rang in range(self.tableau_parametres.rowCount()):
            nom = _texte(self.tableau_parametres, rang, 0)
            libelle = _texte(self.tableau_parametres, rang, 1) or nom
            brut = _texte(self.tableau_parametres, rang, 4).replace(",", ".")
            try:
                defaut = float(brut) if brut else None
            except ValueError:
                return tr("Paramètre « {nom} » : valeur par défaut illisible « {texte} ».").format(
                    nom=libelle, texte=brut)
            parametres.append(ParametreContact(
                nom=nom, libelle=libelle,
                unite=self.tableau_parametres.cellWidget(rang, 2).currentText(),
                type=self.tableau_parametres.cellWidget(rang, 3).currentText(),
                defaut=defaut,
                description=_texte(self.tableau_parametres, rang, 5),
            ))
        motif = self._relire_interface()
        if motif:
            return motif

        contact.nom = self.nom.text().strip()
        contact.categorie = self.categorie.text().strip()
        contact.description = self.description.text().strip()
        contact.parametres = parametres
        for rang, role in enumerate(contact.roles):
            role.libelle = _texte(self.tableau_roles, rang, 1) or role.nom
            role.description = _texte(self.tableau_roles, rang, 2)
        # Libellé de la recette dans la liste, s'il a changé.
        item = self.liste.currentItem()
        if item is not None and self._contact_de(item) is contact:
            ancien = self._chargement
            self._chargement = True
            item.setText(contact.nom + (f"   [{contact.categorie}]" if contact.categorie else ""))
            self._chargement = ancien
        return ""

    def _changer_d_onglet(self, indice: int) -> None:
        """Relit avant de changer d'onglet : les choix de sources en dépendent."""
        if self._chargement or self.courant is None:
            return
        motif = self.relire()
        if motif:
            QMessageBox.warning(self, tr("Saisie incomplète"), motif)
            return
        if indice == ONGLET_INTERFACES:
            # Rôles, paramètres ou groupes ont pu changer : on reconstruit les
            # listes de choix des sources.
            nom = self.interface_courante.nom if self.interface_courante else ""
            self._remplir_interfaces(self.courant, nom)
        elif indice == ONGLET_GROUPES:
            self._remplir_groupes(self.courant)
        elif indice == ONGLET_APERCU:
            self.rafraichir_apercu()

    # =========================================================================
    # Rôles, paramètres, groupes, interfaces : ajout et retrait (E1, E2)
    # =========================================================================

    def _utilisations(self, source: str) -> list[str]:
        """Interfaces et champs dont la source vaut exactement `source`."""
        endroits = []
        for interface in self.courant.interfaces:
            for ligne in interface.lignes:
                for champ, valeur in zip(ligne.champs, ligne.sources):
                    if valeur == source:
                        endroits.append(f"{interface.nom} / {champ}")
        return endroits

    def _refuser_retrait(self, quoi: str, endroits: list[str]) -> bool:
        """Affiche le refus (E2) s'il y a des endroits. True si refusé."""
        if not endroits:
            return False
        QMessageBox.warning(
            self, tr("Retrait impossible"),
            tr("{quoi} sert ici :").format(quoi=quoi) + "\n- " + "\n- ".join(endroits[:12])
            + "\n\n" + tr("Changez d'abord ces sources."),
        )
        return True

    def ajouter_role(self) -> None:
        if self.courant is None or self.relire():
            return
        libelle, ok = QInputDialog.getText(self, tr("Nouveau rôle"), tr("Libellé du rôle :"))
        if not ok or not libelle.strip():
            return
        nom = _nom_interne_libre(libelle, {r.nom for r in self.courant.roles})
        self.courant.roles.append(Role(nom=nom, libelle=libelle.strip()))
        self.modifie = True
        self._remplir_roles(self.courant)

    def retirer_role(self) -> None:
        rang = self.tableau_roles.currentRow()
        if self.courant is None or rang < 0 or self.relire():
            return
        role = self.courant.roles[rang]
        groupes = [g.nom for g in self.courant.groupes if g.role == role.nom]
        if self._refuser_retrait(tr("Le rôle « {nom} »").format(nom=role.libelle),
                                 [tr("groupe {nom}").format(nom=g) for g in groupes]):
            return
        del self.courant.roles[rang]
        self.modifie = True
        self._remplir_roles(self.courant)

    def ajouter_parametre(self) -> None:
        if self.courant is None or self.relire():
            return
        libelle, ok = QInputDialog.getText(self, tr("Nouveau paramètre"), tr("Libellé du paramètre :"))
        if not ok or not libelle.strip():
            return
        nom = _nom_interne_libre(libelle, {p.nom for p in self.courant.parametres})
        self.courant.parametres.append(ParametreContact(nom=nom, libelle=libelle.strip()))
        self.modifie = True
        self._remplir_parametres(self.courant)

    def retirer_parametre(self) -> None:
        rang = self.tableau_parametres.currentRow()
        if self.courant is None or rang < 0 or self.relire():
            return
        parametre = self.courant.parametres[rang]
        if self._refuser_retrait(tr("Le paramètre « {nom} »").format(nom=parametre.libelle),
                                 self._utilisations(rk.PREFIXE_PARAMETRE + parametre.nom)):
            return
        del self.courant.parametres[rang]
        self.modifie = True
        self._remplir_parametres(self.courant)

    def ajouter_groupe(self) -> None:
        """Choix du rôle puis du mot-clé ; refusé si le couple existe (K6)."""
        if self.courant is None or self.relire():
            return
        if not self.courant.roles:
            QMessageBox.information(self, tr("Aucun rôle"), tr("Déclarez d'abord un rôle."))
            return
        libelles = [r.libelle for r in self.courant.roles]
        libelle, ok = QInputDialog.getItem(self, tr("Nouveau groupe"), tr("Rôle :"), libelles, 0, False)
        if not ok:
            return
        role = self.courant.roles[libelles.index(libelle)]
        mots_cles = list(self.reglages_contacts.mots_cles_groupes)
        mot_cle, ok = QInputDialog.getItem(
            self, tr("Nouveau groupe"),
            tr("Mot-clé (liste de rad_config.ini, [contacts] mots_cles_groupes) :"),
            mots_cles, 0, False)
        if not ok:
            return
        groupe = GroupeContact(role=role.nom, mot_cle=rk.normaliser_mot_cle(mot_cle))
        if self.courant.groupe(groupe.nom) is not None:
            QMessageBox.information(self, tr("Groupe existant"),
                                    tr("Le groupe {nom} existe déjà (K6).").format(nom=groupe.nom))
            return
        carte = rk.carte_de(self.catalogue, groupe.mot_cle)
        try:
            if carte is None:
                raise rk.ErreurContacts(tr("« {mot_cle} » est inconnu du catalogue.").format(
                    mot_cle=groupe.mot_cle))
            rk.description_groupe(carte)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, tr("Mot-clé inutilisable"), str(erreur))
            return
        self.courant.groupes.append(groupe)
        self.modifie = True
        self._remplir_groupes(self.courant)

    def retirer_groupe(self) -> None:
        rang = self.tableau_groupes.currentRow()
        if self.courant is None or rang < 0 or self.relire():
            return
        groupe = self.courant.groupes[rang]
        if self._refuser_retrait(tr("Le groupe {nom}").format(nom=groupe.nom),
                                 self._utilisations(rk.PREFIXE_GROUPE + groupe.nom)):
            return
        del self.courant.groupes[rang]
        self.modifie = True
        self._remplir_groupes(self.courant)

    def ajouter_interface(self) -> None:
        """Choix d'une carte /INTER du catalogue, puis de son nom."""
        if self.courant is None or self.relire():
            return
        alias = rk.alias_d_interfaces(self.catalogue)
        if not alias:
            QMessageBox.warning(self, tr("Aucune interface"),
                                tr("Le catalogue ne décrit aucune carte /INTER."))
            return
        defaut = alias.index("TYPE19") if "TYPE19" in alias else 0
        choix, ok = QInputDialog.getItem(self, tr("Nouvelle interface"), tr("Carte /INTER :"),
                                         alias, defaut, False)
        if not ok:
            return
        nom, ok = QInputDialog.getText(self, tr("Nouvelle interface"),
                                       tr("Nom (entre dans le titre de la carte) :"))
        nom = nom.strip()
        if not ok or not nom:
            return
        if any(i.nom == nom for i in self.courant.interfaces):
            QMessageBox.information(self, tr("Nom pris"),
                                    tr("L'interface « {nom} » existe déjà.").format(nom=nom))
            return
        mot_cle = f"/INTER/{choix}"
        lignes, _ = rk.lignes_par_defaut(rk.carte_de(self.catalogue, mot_cle))
        self.courant.interfaces.append(InterfaceContact(nom=nom, mot_cle=mot_cle, lignes=lignes))
        self.modifie = True
        self._remplir_interfaces(self.courant, nom)

    def renommer_interface(self) -> None:
        interface = self.interface_courante
        if self.courant is None or interface is None or self.relire():
            return
        nom, ok = QInputDialog.getText(self, tr("Renommer l'interface"), tr("Nouveau nom :"),
                                       text=interface.nom)
        nom = nom.strip()
        if not ok or not nom or nom == interface.nom:
            return
        if any(i.nom == nom for i in self.courant.interfaces):
            QMessageBox.information(self, tr("Nom pris"),
                                    tr("L'interface « {nom} » existe déjà.").format(nom=nom))
            return
        interface.nom = nom
        self.modifie = True
        self._remplir_interfaces(self.courant, nom)

    def retirer_interface(self) -> None:
        interface = self.interface_courante
        if self.courant is None or interface is None:
            return
        self.courant.interfaces = [i for i in self.courant.interfaces if i is not interface]
        self.interface_courante = None
        self.modifie = True
        self._remplir_interfaces(self.courant)

    # =========================================================================
    # Aperçu (E5)
    # =========================================================================

    def unites_apercu(self):
        """(système d'unités, origine) pour l'aperçu, ou (None, motif).

        /BEGIN du fichier ouvert d'abord, puis rad_config.ini (G13 de rad_gui).
        """
        fenetre = self.fenetre
        texte_deck = getattr(fenetre, "texte_deck", None)            # BK8
        texte = texte_deck() if callable(texte_deck) else None
        if texte is not None:
            try:
                systeme = lire_begin(texte, self.catalogue)
                return systeme, tr("Unités du deck : {unites} ({origine}).").format(
                    unites=systeme.libelle, origine=systeme.origine)
            except ErreurRadEdit:
                pass
        codes = fenetre.reglages.unites_par_defaut
        if len(codes) == 3:
            try:
                systeme = systeme_unites(*codes, origine="rad_config.ini")
                return systeme, tr("Unités de rad_config.ini : {unites} (pas de /BEGIN lisible "
                                   "dans le fichier ouvert).").format(unites=systeme.libelle)
            except ErreurRadEdit:
                pass
        return None, tr("Aucune unité pour l'aperçu : ouvrez un deck avec /BEGIN, ou "
                        "renseignez unites_par_defaut dans rad_config.ini.")

    def rafraichir_apercu(self) -> None:
        """Compose la recette avec une affectation fictive et liste ses problèmes."""
        self.apercu.setPlainText("")
        self.problemes.setText("")
        if self.courant is None or self.catalogue is None:
            self.origine_apercu.setText("")
            return
        motif = self.relire()
        if motif:
            self.problemes.setText(motif)
            return
        motifs = rk.problemes(self.courant, self.catalogue, self.unites)
        systeme, origine = self.unites_apercu()
        self.origine_apercu.setText(
            tr("APERÇU FICTIF : pièces n° 1, 2… par rôle, identifiants à partir des bases de "
               "rad_config.ini, deck supposé vide.") + " " + origine
        )
        if motifs:
            self.problemes.setText(
                tr("{nombre} problème(s) : la recette ne peut pas être insérée.").format(
                    nombre=len(motifs)) + "\n- " + "\n- ".join(motifs))
            return
        if systeme is None:
            return
        base = self.reglages_contacts
        try:
            affectation = rk.affectation_fictive(self.courant, base.base_id_surf,
                                                 base.base_id_grnod, base.base_id_inter,
                                                 getattr(base, "base_id_grbric", None))
            texte = rk.composer(self.courant, self.catalogue, systeme, self.unites, affectation)
        except ErreurRadEdit as erreur:
            self.problemes.setText(str(erreur))
            return
        manquants = rk.manquants(self.courant, affectation)
        notes = rk.remarques(self.courant, self.catalogue)              # K18
        if manquants:
            notes.insert(0, tr("Paramètre(s) sans valeur par défaut : {liste}. Ils se règlent dans l'étude ; "
                               "laissés vides, RADIOSS applique ses propres défauts.").format(
                                   liste=", ".join(manquants)))
        self.problemes.setText("\n".join(notes))
        self.apercu.setPlainText(texte)

    # =========================================================================
    # Échange avec d'autres fichiers (E6, E7) — 0.2
    # =========================================================================

    def _dossier_d_echange(self) -> str:
        """Dossier proposé par les boîtes de fichiers : celui du deck ouvert (BK8)."""
        fonction = getattr(self.fenetre, "dossier_echange", None)
        return fonction() if callable(fonction) else ""

    def _signaler(self, texte: str, probleme: bool = False) -> None:
        """Message dans la ligne d'état de la boîte."""
        self.etat.setStyleSheet(f"color: {COULEUR_PROBLEME};" if probleme else "")
        self.etat.setText(texte)

    def exporter(self, chemin: Path | None = None, noms: list[str] | None = None) -> bool:
        """Écrit une sélection de recettes dans un fichier d'échange (E7, K1).

        Args:
            chemin : fichier cible ; absent, il est demandé (la boîte de
                     fichier fait confirmer le remplacement d'un fichier).
            noms   : recettes à exporter ; absent, elles sont choisies dans
                     une boîte, la recette courante cochée d'avance.

        Returns:
            True si le fichier a été écrit.
        """
        motif = self.relire()
        if motif:
            QMessageBox.warning(self, tr("Export impossible"), motif)
            return False
        contacts = self.bibliotheque.contacts
        if not contacts:
            QMessageBox.information(self, tr("Export"), tr("La bibliothèque ne contient aucune recette."))
            return False
        if noms is None:
            boite = BoiteExport(self, contacts, self.courant)
            if boite.exec() != QDialog.DialogCode.Accepted:
                return False
            selection = boite.selection()
        else:
            selection = [c for c in contacts if c.nom in set(noms)]
        if not selection:
            QMessageBox.information(self, tr("Export"), tr("Aucune recette cochée : rien à exporter."))
            return False
        if chemin is None:
            proposition = str(Path(self._dossier_d_echange()) / "contacts_export.json")
            brut, _ = QFileDialog.getSaveFileName(self, tr("Exporter des recettes de contact"),
                                                  proposition, tr(FILTRE_ECHANGE))  # LG8-ok
            if not brut:
                return False
            chemin = Path(brut)
            if not chemin.suffix:
                chemin = chemin.with_suffix(".json")
        try:
            rk.exporter(selection, chemin, chemin_bibliotheque=self.fenetre.chemin_contacts)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, tr("Export impossible"), str(erreur))
            return False
        non_enregistre = " " + tr("(modifications non enregistrées comprises)") if self.modifie else ""
        self._signaler(tr("{nombre} recette(s) exportée(s) dans {fichier}{suite}.").format(
            nombre=len(selection), fichier=Path(chemin).name, suite=non_enregistre))
        return True

    def importer(self, chemin: Path | None = None,
                 actions: list[str] | None = None) -> bool:
        """Ajoute à la copie de travail les recettes d'un fichier d'échange (E6, E7).

        Args:
            chemin  : fichier à lire ; absent, il est demandé.
            actions : une action par recette du fichier (constantes IMPORT_* de
                      rad_contacts) ; absent, elles sont choisies dans la boîte
                      d'import, préremplie avec le plan par défaut (K10).

        Returns:
            True si au moins une recette a été importée. Rien n'est écrit :
            l'enregistrement reste à faire (E6).
        """
        if self.bibliotheque.lecture_seule:
            QMessageBox.information(self, tr("Import"), tr("Bibliothèque en lecture seule : un "
                                                            "import ne pourrait pas être "
                                                            "enregistré (K4)."))
            return False
        motif = self.relire()
        if motif:
            QMessageBox.warning(self, tr("Import impossible"), motif)
            return False
        if chemin is None:
            brut, _ = QFileDialog.getOpenFileName(self, tr("Importer des recettes de contact"),
                                                  self._dossier_d_echange(),
                                                  tr(FILTRE_ECHANGE))  # LG8-ok
            if not brut:
                return False
            chemin = Path(brut)
        chemin = Path(chemin)
        if rk.est_la_bibliotheque(chemin, self.fenetre.chemin_contacts):
            QMessageBox.information(
                self, tr("Import"),
                tr("« {fichier} » est la bibliothèque en service : l'importer en elle-même ne "
                   "ferait que doubler ses recettes.").format(fichier=chemin.name))
            return False
        try:
            echange = rk.lire_echange(chemin)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, tr("Import impossible"), str(erreur))
            return False
        if not echange.contacts:
            QMessageBox.information(
                self, tr("Import"),
                tr("Aucune recette lisible dans ce fichier.")
                + (f"\n{echange.avertissement}" if echange.avertissement else ""))
            return False

        lignes = rk.planifier_import(self.bibliotheque.contacts, echange.contacts)
        if actions is None:
            boite = BoiteImport(self, chemin, lignes, echange.avertissement)
            if boite.exec() != QDialog.DialogCode.Accepted:
                return False
            boite.appliquer_choix()
        else:
            if len(actions) != len(lignes):
                raise ValueError(f"{len(actions)} action(s) pour {len(lignes)} recette(s).")
            for ligne, action in zip(lignes, actions):
                ligne.action = action
        try:
            resultat = rk.appliquer_import(self.bibliotheque.contacts, lignes)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, tr("Import impossible"), str(erreur))
            return False
        importees = resultat.ajoutees + resultat.remplacees
        if not importees:
            self._signaler(tr("Aucune recette importée."))
            return False

        # La fusion rend des COPIES : la recette courante n'est plus dans la
        # liste. On l'oublie avant de remplir, sinon le changement de sélection
        # relirait le formulaire dans un objet abandonné.
        self.bibliotheque.contacts = resultat.contacts
        self.courant = None
        self.modifie = True
        self._remplir_liste(importees[0])

        parties = [tr("{nombre} recette(s) importée(s) de {fichier}").format(
            nombre=len(importees), fichier=chemin.name)]
        if resultat.renommees:
            parties.append(tr("renommées : ") + ", ".join(
                f"{avant} → {apres}" for avant, apres in resultat.renommees))
        if resultat.remplacees:
            parties.append(tr("remplacées : ") + ", ".join(resultat.remplacees))
        if resultat.ignorees:
            parties.append(tr("{nombre} ignorée(s)").format(nombre=resultat.ignorees))
        en_defaut = [c.nom for c in resultat.contacts if c.nom in importees
                     and self.catalogue is not None and rk.problemes(c, self.catalogue, self.unites)]
        if en_defaut:
            parties.append(tr("à compléter avant insertion : ") + ", ".join(en_defaut))
        self._signaler("; ".join(parties) + ". " + tr("À enregistrer."), probleme=bool(en_defaut))
        return True

    # =========================================================================
    # Enregistrement et fermeture
    # =========================================================================

    def enregistrer(self) -> bool:
        """Relit la fiche, contrôle les noms, écrit la bibliothèque (E4). True si écrit.

        BK9 : refusé si le fichier a changé depuis l'ouverture ; rien n'est écrit.
        """
        motif = self.relire()
        if motif:
            QMessageBox.warning(self, tr("Enregistrement impossible"), motif)
            return False
        noms = [c.nom for c in self.bibliotheque.contacts]
        vides = [n for n in noms if not n]
        doublons = sorted({n for n in noms if noms.count(n) > 1})
        if vides or doublons:
            QMessageBox.warning(
                self, tr("Enregistrement impossible"),
                tr("Chaque recette doit avoir un nom, différent des autres.")
                + ("\n" + tr("Doublons : {liste}").format(liste=", ".join(doublons))
                   if doublons else ""))
            return False
        if rad_ressources.empreinte_bibliotheque(self.fenetre.chemin_contacts) != self.empreinte:
            QMessageBox.warning(self, tr("Enregistrement impossible"), tr(MESSAGE_CONFLIT))  # LG8-ok
            return False
        cites = self._cites()                                           # BK14
        perdus = [n for n in cites if n in self.noms_ouverts.values() and n not in noms]
        if perdus and QMessageBox.question(
                self, tr("Type employé par l'étude"),
                tr("L'étude ouverte emploie encore : {liste}. Ses contacts seront à réaffecter au nouveau nom. "
                   "Enregistrer quand même ?").format(liste=", ".join(perdus))) != QMessageBox.StandardButton.Yes:
            return False
        self.bibliotheque.contacts.sort(key=lambda c: c.nom.lower())
        if not self.fenetre.enregistrer_contacts(self.bibliotheque):
            return False
        self.empreinte = rad_ressources.empreinte_bibliotheque(self.fenetre.chemin_contacts)
        self.modifie = False
        self.noms_ouverts = {id(c): c.nom for c in self.bibliotheque.contacts}
        en_defaut = [c.nom for c in self.bibliotheque.contacts
                     if self.catalogue is not None and rk.problemes(c, self.catalogue, self.unites)]
        if en_defaut:
            self.etat.setStyleSheet(f"color: {COULEUR_PROBLEME};")
            self.etat.setText(
                tr("Enregistré. Recette(s) encore incomplète(s), pas insérable(s) pour l'instant "
                   "(voir l'onglet Aperçu) : {liste}.").format(liste=", ".join(en_defaut)))
        else:
            self.etat.setStyleSheet("")
            self.etat.setText(tr("Enregistré."))
        selection = self.courant.nom if self.courant else ""
        self._remplir_liste(selection)
        return True

    def closeEvent(self, evenement) -> None:  # noqa: N802
        """Demande confirmation si des modifications ne sont pas enregistrées."""
        if self.modifie and not self.bibliotheque.lecture_seule:
            reponse = QMessageBox.question(
                self, tr("Modifications non enregistrées"),
                tr("La bibliothèque de contacts a été modifiée. Enregistrer avant de fermer ?"),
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
# Boîtes de l'échange (E6, E7) — 0.2
# =============================================================================

class BoiteExport(QDialog):
    """Choix des recettes à exporter : liste cochable, recette courante cochée."""

    def __init__(self, parent, contacts: list[Contact], courant: Contact | None):
        super().__init__(parent)
        self.setWindowTitle(tr("Exporter des recettes"))
        self.resize(480, 420)
        self.contacts = contacts
        disposition = QVBoxLayout(self)
        disposition.addWidget(QLabel(tr("Recettes à écrire dans le fichier d'échange :")))
        self.liste = QListWidget()
        for contact in contacts:
            item = QListWidgetItem(contact.nom + (f"   [{contact.categorie}]"
                                                  if contact.categorie else ""))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            coche = contact is courant or courant is None
            item.setCheckState(Qt.CheckState.Checked if coche else Qt.CheckState.Unchecked)
            self.liste.addItem(item)
        disposition.addWidget(self.liste, 1)
        rangee = QHBoxLayout()
        for libelle, etat in ((tr("Tout cocher"), Qt.CheckState.Checked),
                              (tr("Tout décocher"), Qt.CheckState.Unchecked)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(lambda _c=False, e=etat: self.tout(e))
            rangee.addWidget(bouton)
        rangee.addStretch(1)
        disposition.addLayout(rangee)
        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        boutons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Exporter…"))
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        disposition.addWidget(boutons)

    def tout(self, etat) -> None:
        """Coche ou décoche toutes les recettes."""
        for rang in range(self.liste.count()):
            self.liste.item(rang).setCheckState(etat)

    def selection(self) -> list[Contact]:
        """Recettes cochées, dans l'ordre de la bibliothèque.

        Par rang et non par nom : deux recettes de même nom peuvent coexister
        dans la copie de travail tant qu'elle n'est pas enregistrée.
        """
        return [c for rang, c in enumerate(self.contacts)
                if self.liste.item(rang).checkState() == Qt.CheckState.Checked]


class BoiteImport(QDialog):
    """Plan d'import : une ligne par recette du fichier, action modifiable (E7).

    Colonnes : Recette, État, Problèmes, Action. L'action proposée vient de
    rad_contacts.planifier_import (jamais « remplacer », K10). « Remplacer »
    n'apparaît que pour un nom pris DANS LA BIBLIOTHÈQUE. La colonne
    Problèmes compte les défauts de la recette vis-à-vis du catalogue chargé
    (rad_contacts.problemes) ; une recette en défaut s'importe quand même.
    """

    COLONNE_ACTION = 3

    def __init__(self, parent, chemin: Path, lignes: list, avertissement: str = ""):
        super().__init__(parent)
        self.lignes = lignes
        self.setWindowTitle(tr("Importer {fichier}").format(fichier=Path(chemin).name))
        self.resize(820, 440)
        disposition = QVBoxLayout(self)
        aide = QLabel(
            tr("Les recettes s'ajoutent à la liste de l'éditeur, pas encore au fichier : "
               "enregistrez ensuite pour les garder. Un nom déjà pris est renommé « (importé) », "
               "sauf si vous choisissez de remplacer.")
        )
        aide.setWordWrap(True)
        disposition.addWidget(aide)
        if avertissement:
            alerte = QLabel(avertissement)
            alerte.setWordWrap(True)
            alerte.setStyleSheet(f"color: {COULEUR_PROBLEME};")
            disposition.addWidget(alerte)

        self.tableau = _tableau([tr("Recette"), tr("État"), tr("Problèmes"), tr("Action")])
        self.tableau.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.combos: list[QComboBox] = []
        for ligne in lignes:
            rang = self.tableau.rowCount()
            self.tableau.insertRow(rang)
            self.tableau.setItem(rang, 0, _item(ligne.contact.nom, False))
            self.tableau.setItem(rang, 1, _item(tr(LIBELLES_ETAT.get(ligne.etat, ligne.etat)), False))  # LG8-ok
            motifs = (rk.problemes(ligne.contact, parent.catalogue, parent.unites)
                      if parent.catalogue is not None else None)
            bilan = tr("Non vérifiée") if motifs is None else (str(len(motifs)) if motifs else tr("aucun"))
            cellule = _item(bilan, False)
            if motifs:
                cellule.setForeground(Qt.GlobalColor.darkRed)
                cellule.setToolTip("\n".join(motifs[:15]))
            self.tableau.setItem(rang, 2, cellule)
            combo = QComboBox()
            for action in self.actions_possibles(ligne.etat):
                combo.addItem(tr(LIBELLES_IMPORT[action]), action)  # LG8-ok : marquer()
            combo.setCurrentIndex(max(0, combo.findData(ligne.action)))
            self.tableau.setCellWidget(rang, self.COLONNE_ACTION, combo)
            self.combos.append(combo)
        disposition.addWidget(self.tableau, 1)

        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        boutons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Importer"))
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        disposition.addWidget(boutons)

    @staticmethod
    def actions_possibles(etat: str) -> list[str]:
        """Actions offertes selon l'état ; la première n'est jamais « remplacer » (E7)."""
        if etat == rk.ETAT_NOUVELLE:
            return [rk.IMPORT_AJOUTER, rk.IMPORT_IGNORER]
        if etat == rk.ETAT_NOM_PRIS:
            return [rk.IMPORT_RENOMMER, rk.IMPORT_REMPLACER, rk.IMPORT_IGNORER]
        return [rk.IMPORT_RENOMMER, rk.IMPORT_IGNORER]          # doublon du fichier

    def appliquer_choix(self) -> None:
        """Recopie l'action de chaque combo dans le plan."""
        for ligne, combo in zip(self.lignes, self.combos):
            ligne.action = combo.currentData()

