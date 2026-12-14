"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Interface de la bibliothèque de contacts, en deux boîtes :
  - l'ÉDITEUR DE RECETTES (0.1, `BoiteContacts`) : créer, modifier et
    supprimer les recettes de `rad_contacts.json` sans écrire de JSON ;
  - l'ASSISTANT D'INSERTION (0.3, `BoiteInsertionContact`) : choisir une
    recette, les pièces de chaque rôle, les valeurs, vérifier les
    identifiants, puis rendre le texte à poser dans le tampon.

Il est séparé de rad_gui.py, qui dépasse déjà trois mille lignes. Il ne
contient AUCUNE logique de langage RADIOSS (G1 de rad_gui) : tout contrôle,
toute composition passe par rad_contacts.

0.2 : ÉCHANGE AVEC D'AUTRES FICHIERS. « Importer… » et « Exporter… » sous la
liste. Le format est celui de rad_contacts.json (voir rad_contacts_format.md) :
une bibliothèque d'un autre poste, ou un fichier écrit à la main ou par une IA
à partir d'un deck, s'importe tel quel.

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

FLUX DES DONNÉES
----------------
La boîte travaille sur une COPIE de la bibliothèque. Le formulaire est relu
dans la recette courante (`relire`) à chaque changement de recette, à chaque
changement d'onglet et avant l'enregistrement. L'écriture passe par la
fenêtre (`Fenetre.enregistrer_contacts`), qui appelle rad_contacts (K1).

INVARIANTS
----------
  E1  LES NOMS INTERNES NE CHANGENT JAMAIS APRÈS CRÉATION (rôles, paramètres),
      et un groupe ne se modifie pas : il se retire et se recrée. Ces noms
      sont référencés par les sources des champs ; les renommer casserait les
      références sans que l'utilisateur le voie. Le LIBELLÉ, lui, se modifie
      librement.
  E2  ON NE RETIRE PAS CE QUI EST UTILISÉ. Un rôle cité par un groupe, un
      paramètre ou un groupe cité par une source : le retrait est refusé, avec
      la liste des endroits où il sert.
  E3  AUCUNE SAISIE PERDUE EN SILENCE. Une source qui désigne un élément
      absent reste affichée (« ⚠ ») et conservée ; une ligne de recette qui
      n'existe plus dans le catalogue (K2) est conservée telle quelle et
      signalée. Une valeur illisible bloque l'opération en nommant le champ.
  E4  UNE RECETTE AVEC DES PROBLÈMES PEUT ÊTRE ENREGISTRÉE : on construit une
      recette en plusieurs fois. Elle ne pourra pas être insérée tant que
      rad_contacts.problemes() n'est pas vide, et la boîte le dit. Seuls un
      nom vide ou en double bloquent l'enregistrement.
  E5  L'APERÇU EST MARQUÉ FICTIF. Pièces n° 1, 2… et identifiants à partir
      des bases, dans un deck vide. Les unités sont celles du /BEGIN du
      fichier ouvert, sinon celles de rad_config.ini, et l'origine est
      affichée (G13 de rad_gui).
  E6  L'IMPORT VA DANS LA COPIE DE TRAVAIL, jamais directement dans le
      fichier : il s'enregistre avec le bouton Enregistrer, comme une saisie,
      et « Fermer » sans enregistrer l'annule. Le fichier importé est
      seulement lu (K10). Importer la bibliothèque en service dans elle-même
      est refusé. En lecture seule (K4), l'import est désactivé : il ne
      pourrait pas être enregistré.
  E7  LE REMPLACEMENT N'EST JAMAIS LE CHOIX PAR DÉFAUT. La boîte d'import
      propose « renommer » pour un nom pris ; « remplacer » n'est offert que
      pour un nom pris dans la bibliothèque, et doit être choisi ligne par
      ligne. L'export porte sur la copie de travail (saisie non enregistrée
      comprise) et n'écrit jamais sur la bibliothèque (K1).

  Assistant d'insertion (0.3) :
  E8  LA BOÎTE NE COMPOSE RIEN ELLE-MÊME. Elle lit le formulaire dans une
      `Affectation` et appelle rad_contacts.composer, qui recontrôle tout :
      recette (problemes), rôles sans pièce (K8), pièce dans deux rôles (K11).
      Les motifs sont affichés tous ensemble au-dessus de l'aperçu.
  E9  LES VALEURS SAISIES À L'INSERTION NE MODIFIENT NI LA RECETTE NI LA
      BIBLIOTHÈQUE. Pour changer une valeur par défaut, passer par l'éditeur.
  E10 LES IDENTIFIANTS sont proposés par rad_contacts.attribuer_ids (K5) et
      restent modifiables. Tout conflit avec le deck ou entre les cartes
      insérées (rad_contacts.conflits) BLOQUE l'insertion en le nommant.
  E11 LES UNITÉS DU DECK viennent de son /BEGIN ; à défaut, celles de
      rad_config.ini sont proposées EN ROUGE (G13 de rad_gui). Sans unités
      lisibles, l'insertion est impossible tant qu'elles ne sont pas saisies.
  E12 LE DECK EST RECENSÉ UNE FOIS, à l'ouverture de la boîte (K9). Elle est
      modale : le tampon ne peut pas changer tant qu'elle est ouverte.
  Décisions de conception (2026-10-27), à ne pas « corriger » sans en
  rediscuter : la recette est supposée bien conçue, l'insertion ne vérifie pas
  si des lignes du .cfg manquent ; l'insertion crée toujours ses propres
  surfaces, elle ne réutilise pas celles qui existent déjà dans le deck.

================================================================================
"""

from __future__ import annotations

import copy
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import rad_contacts as rk
from rad_cartes import ErreurRadEdit
from rad_contacts import (
    CHAMP_RESERVE,
    Contact,
    GroupeContact,
    InterfaceContact,
    LigneContact,
    ParametreContact,
    Role,
)
from rad_unites import lire_begin
from rad_unites import systeme as systeme_unites

__version__ = "0.3"

COULEUR_PROBLEME = "#B00020"

# Filtre des boîtes de fichiers de l'échange (même format que la bibliothèque).
FILTRE_ECHANGE = "Recettes de contacts (*.json);;Tous les fichiers (*)"

# Libellés des actions d'import, dans la boîte d'import (E7).
LIBELLES_IMPORT = {
    rk.IMPORT_AJOUTER: "Ajouter",
    rk.IMPORT_RENOMMER: "Ajouter sous « (importé) »",
    rk.IMPORT_REMPLACER: "Remplacer l'existante",
    rk.IMPORT_IGNORER: "Ne pas importer",
}
LIBELLES_ETAT = {
    rk.ETAT_NOUVELLE: "nouvelle",
    rk.ETAT_NOM_PRIS: "nom déjà dans la bibliothèque",
    rk.ETAT_DOUBLON: "nom en double dans le fichier",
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

    Voir l'en-tête du module pour l'organisation et les invariants E1 à E5.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.fenetre = parent
        self.catalogue = parent.catalogue
        self.unites = parent.schema.unites                # table du schéma (G11)
        self.reglages_contacts = parent.reglages.contacts
        self.bibliotheque = copy.deepcopy(parent.bibliotheque_contacts)
        self.courant: Contact | None = None
        self.interface_courante: InterfaceContact | None = None
        self.lignes_editees: list[LigneEditee] = []
        # Lignes de l'interface courante qui n'existent plus au catalogue (E3).
        self.lignes_orphelines: list[LigneContact] = []
        self.modifie = False
        self._chargement = False

        self.setWindowTitle("Bibliothèque de contacts")
        self.resize(1200, 780)
        disposition = QHBoxLayout(self)

        # --- liste des recettes ---------------------------------------------
        gauche = QVBoxLayout()
        self.liste = QListWidget()
        self.liste.currentItemChanged.connect(self._changer_de_recette)
        gauche.addWidget(self.liste, 1)
        for libelle, action in (("Nouvelle", self.nouvelle), ("Dupliquer", self.dupliquer),
                                ("Supprimer", self.supprimer)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(action)
            gauche.addWidget(bouton)
        # Échange (0.2). `lambda` : clicked transmet un booléen qui serait pris
        # pour le chemin.
        self.bouton_importer = QPushButton("Importer…")
        self.bouton_importer.setToolTip(
            "Ajoute les recettes d'un fichier .json (format de rad_contacts.json). "
            "Rien n'est écrasé sans votre choix ; à enregistrer ensuite.")
        self.bouton_importer.clicked.connect(lambda: self.importer())
        self.bouton_exporter = QPushButton("Exporter…")
        self.bouton_exporter.setToolTip(
            "Écrit les recettes choisies dans un autre fichier .json.")
        self.bouton_exporter.clicked.connect(lambda: self.exporter())
        gauche.addWidget(self.bouton_importer)
        gauche.addWidget(self.bouton_exporter)
        disposition.addLayout(gauche, 1)

        # --- fiche --------------------------------------------------------------
        droite = QVBoxLayout()
        entete = QFormLayout()
        self.nom = QLineEdit()
        self.nom.setToolTip("Entre dans le titre de chaque carte créée (latin-1, une ligne).")
        self.categorie = QLineEdit()
        self.categorie.setPlaceholderText("ex. : balistique")
        self.description = QLineEdit()
        for libelle, saisie in (("Nom :", self.nom), ("Catégorie :", self.categorie),
                                ("Description :", self.description)):
            saisie.textChanged.connect(self._marquer)
            entete.addRow(libelle, saisie)
        droite.addLayout(entete)

        self.onglets = QTabWidget()
        self.onglets.addTab(self._onglet_roles(), "Rôles")
        self.onglets.addTab(self._onglet_parametres(), "Paramètres")
        self.onglets.addTab(self._onglet_groupes(), "Surfaces et groupes")
        self.onglets.addTab(self._onglet_interfaces(), "Interfaces")
        self.onglets.addTab(self._onglet_apercu(), "Aperçu")
        self.onglets.currentChanged.connect(self._changer_d_onglet)
        droite.addWidget(self.onglets, 1)

        self.etat = QLabel("")
        self.etat.setWordWrap(True)
        droite.addWidget(self.etat)

        boutons = QHBoxLayout()
        boutons.addStretch(1)
        self.bouton_enregistrer = QPushButton("Enregistrer")
        self.bouton_enregistrer.clicked.connect(self.enregistrer)
        boutons.addWidget(self.bouton_enregistrer)
        fermer = QPushButton("Fermer")
        fermer.clicked.connect(self.close)
        boutons.addWidget(fermer)
        droite.addLayout(boutons)
        disposition.addLayout(droite, 3)

        if self.bibliotheque.lecture_seule:
            # K4 : le fichier était illisible, rien ne doit l'écraser.
            self.bouton_enregistrer.setEnabled(False)
            self.bouton_importer.setEnabled(False)                     # E6
            self.bouton_importer.setToolTip("Bibliothèque en lecture seule : "
                                            "un import ne pourrait pas être enregistré.")
            self.etat.setText(self.bibliotheque.motif)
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
            "Un rôle reçoit une ou plusieurs pièces du deck au moment de l'insertion. "
            "Le nom interne est fixé à la création ; le libellé se modifie librement."
        )
        aide.setWordWrap(True)
        disposition.addWidget(aide)
        self.tableau_roles = _tableau(["Nom interne", "Libellé", "Description"])
        self.tableau_roles.itemChanged.connect(self._marquer)
        disposition.addWidget(self.tableau_roles, 1)
        disposition.addLayout(self._boutons(("Ajouter un rôle…", self.ajouter_role),
                                            ("Retirer", self.retirer_role)))
        return page

    def _onglet_parametres(self) -> QWidget:
        page = QWidget()
        disposition = QVBoxLayout(page)
        aide = QLabel(
            "Un paramètre porte une unité : RadEdit convertit sa valeur dans les unités "
            "du deck. Un champ RÉEL ne peut recevoir qu'un paramètre (K3). Un paramètre "
            "entier est sans dimension (unité « - »)."
        )
        aide.setWordWrap(True)
        disposition.addWidget(aide)
        self.tableau_parametres = _tableau(
            ["Nom interne", "Libellé", "Unité", "Type", "Défaut", "Description"])
        self.tableau_parametres.itemChanged.connect(self._marquer)
        disposition.addWidget(self.tableau_parametres, 1)
        disposition.addLayout(self._boutons(("Ajouter un paramètre…", self.ajouter_parametre),
                                            ("Retirer", self.retirer_parametre)))
        return page

    def _onglet_groupes(self) -> QWidget:
        page = QWidget()
        disposition = QVBoxLayout(page)
        aide = QLabel(
            "Une surface ou un groupe de nœuds par couple (rôle, mot-clé). Il est créé "
            "une fois à l'insertion et réutilisé par toutes les interfaces qui le citent. "
            "Pour en changer, le retirer et en ajouter un autre."
        )
        aide.setWordWrap(True)
        disposition.addWidget(aide)
        self.tableau_groupes = _tableau(["Rôle", "Mot-clé", "Clé"])
        self.tableau_groupes.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        disposition.addWidget(self.tableau_groupes, 1)
        disposition.addLayout(self._boutons(("Ajouter…", self.ajouter_groupe),
                                            ("Retirer", self.retirer_groupe)))
        return page

    def _onglet_interfaces(self) -> QWidget:
        page = QWidget()
        disposition = QHBoxLayout(page)

        gauche = QVBoxLayout()
        self.liste_interfaces = QListWidget()
        self.liste_interfaces.currentItemChanged.connect(self._changer_d_interface)
        gauche.addWidget(self.liste_interfaces, 1)
        for libelle, action in (("Ajouter…", self.ajouter_interface),
                                ("Renommer…", self.renommer_interface),
                                ("Retirer", self.retirer_interface)):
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
        disposition.addLayout(self._boutons(("Actualiser", self.rafraichir_apercu)))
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
                QMessageBox.warning(self, "Saisie incomplète", motif)
                self._chargement = True
                self.liste.setCurrentItem(precedent)
                self._chargement = False
                return
        self.courant = self._contact_de(courant)
        self._afficher(self.courant)

    def _activer_fiche(self, actif: bool) -> None:
        for widget in (self.nom, self.categorie, self.description, self.onglets):
            widget.setEnabled(actif)

    def _noms_de_recettes(self) -> set[str]:
        return {c.nom for c in self.bibliotheque.contacts}

    def _nom_libre(self, base: str) -> str:
        nom, rang = base, 2
        while nom in self._noms_de_recettes():
            nom, rang = f"{base} ({rang})", rang + 1
        return nom

    def nouvelle(self) -> None:
        """Crée une recette vide, avec deux rôles usuels à renommer au besoin."""
        if self.courant is not None and self.relire():
            return
        contact = Contact(
            nom=self._nom_libre("Nouveau contact"),
            version_radioss=self.catalogue.version,
            roles=[Role("role_a", "Rôle A"), Role("role_b", "Rôle B")],
        )
        self.bibliotheque.contacts.append(contact)
        self.modifie = True
        self._remplir_liste(contact.nom)

    def dupliquer(self) -> None:
        if self.courant is None or self.relire():
            return
        copie = copy.deepcopy(self.courant)
        copie.nom = self._nom_libre(self.courant.nom + " (copie)")
        self.bibliotheque.contacts.append(copie)
        self.modifie = True
        self._remplir_liste(copie.nom)

    def supprimer(self) -> None:
        if self.courant is None:
            return
        reponse = QMessageBox.question(
            self, "Supprimer la recette",
            f"Supprimer la recette « {self.courant.nom} » ? Elle ne sera retirée du "
            "fichier qu'à l'enregistrement.",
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
            if interface is None or self.courant is None:
                return
            carte = rk.carte_de(self.catalogue, interface.mot_cle)
            if carte is None or carte.famille != "INTER":
                self.avertissement_interface.setText(
                    f"« {interface.mot_cle} » est inconnu du catalogue "
                    f"{self.catalogue.version} : les lignes de cette interface sont "
                    "conservées telles quelles mais ne peuvent pas être modifiées."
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
                    f"{len(self.lignes_orphelines)} ligne(s) de cette recette n'existent plus "
                    f"dans le catalogue {self.catalogue.version} (K2). Elles sont conservées, "
                    "mais la recette ne pourra pas être insérée."
                )
            self.avertissement_interface.setText("\n".join(messages))
            self.disposition_lignes.addStretch(1)
        finally:
            self._chargement = ancien

    def _choix_de_sources(self, champ) -> list[tuple[str, str]]:
        """(libellé, source) proposés pour un champ, selon son type (K3)."""
        contact = self.courant
        choix = [("Vide (défaut RADIOSS)", "")]
        if champ.nom == CHAMP_RESERVE:
            return choix
        if champ.type == "texte":
            choix.append(("Titre généré", rk.SOURCE_TITRE))
            return choix
        if champ.type == "entier":
            choix.append(("Valeur fixe (entier)", rk.PREFIXE_FIXE))
            for groupe in contact.groupes:
                role = contact.role(groupe.role)
                libelle = role.libelle if role else groupe.role
                choix.append((f"ID de : {libelle} {groupe.mot_cle}",
                              rk.PREFIXE_GROUPE + groupe.nom))
        for parametre in contact.parametres:
            if champ.type == "entier" and parametre.type != "entier":
                continue
            choix.append((f"Paramètre : {parametre.libelle} [{parametre.unite}]",
                          rk.PREFIXE_PARAMETRE + parametre.nom))
        return choix

    def _ajouter_ligne(self, numero: int, ligne: LigneContact, gabarit, retenue: bool) -> None:
        """Une ligne de carte : case « retenue » et un tableau de ses champs."""
        noms = ", ".join(c.etiquette or c.nom for c in gabarit.champs)
        boite = QGroupBox(f"Ligne {numero} : {noms}")
        boite.setCheckable(True)
        boite.setChecked(retenue)
        boite.toggled.connect(self._marquer)
        disposition = QVBoxLayout(boite)
        tableau = QTableWidget(len(gabarit.champs), 4)
        tableau.setHorizontalHeaderLabels(["Champ", "Type", "Source", "Valeur fixe"])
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
            combo.currentIndexChanged.connect(
                lambda _i, c=combo, f=fixe: f.setEnabled(c.currentData() == rk.PREFIXE_FIXE))
            combo.currentIndexChanged.connect(self._marquer)
            fixe.textChanged.connect(self._marquer)
            if champ.nom == CHAMP_RESERVE:
                combo.setEnabled(False)
                combo.setToolTip("Colonnes réservées vides par le .cfg.")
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
                        return (f"Interface « {interface.nom} », champ "
                                f"{champ.etiquette or champ.nom} : valeur fixe vide. "
                                "Choisir « Vide » pour laisser le défaut RADIOSS.")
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
            QMessageBox.warning(self, "Saisie incomplète", motif)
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
        if contact is None:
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
                return f"Paramètre « {libelle} » : valeur par défaut « {brut} » illisible."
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
            QMessageBox.warning(self, "Saisie incomplète", motif)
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
            self, "Retrait impossible",
            f"{quoi} est utilisé ici :\n- " + "\n- ".join(endroits[:12])
            + "\n\nChanger ces sources d'abord.",
        )
        return True

    def ajouter_role(self) -> None:
        if self.courant is None or self.relire():
            return
        libelle, ok = QInputDialog.getText(self, "Nouveau rôle", "Libellé du rôle :")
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
        if self._refuser_retrait(f"Le rôle « {role.libelle} »",
                                 [f"groupe {g}" for g in groupes]):
            return
        del self.courant.roles[rang]
        self.modifie = True
        self._remplir_roles(self.courant)

    def ajouter_parametre(self) -> None:
        if self.courant is None or self.relire():
            return
        libelle, ok = QInputDialog.getText(self, "Nouveau paramètre", "Libellé du paramètre :")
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
        if self._refuser_retrait(f"Le paramètre « {parametre.libelle} »",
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
            QMessageBox.information(self, "Aucun rôle", "Déclarer d'abord un rôle.")
            return
        libelles = [r.libelle for r in self.courant.roles]
        libelle, ok = QInputDialog.getItem(self, "Nouveau groupe", "Rôle :", libelles, 0, False)
        if not ok:
            return
        role = self.courant.roles[libelles.index(libelle)]
        mots_cles = list(self.reglages_contacts.mots_cles_groupes)
        mot_cle, ok = QInputDialog.getItem(
            self, "Nouveau groupe",
            "Mot-clé (liste de rad_config.ini, [contacts] mots_cles_groupes) :",
            mots_cles, 0, False)
        if not ok:
            return
        groupe = GroupeContact(role=role.nom, mot_cle=rk.normaliser_mot_cle(mot_cle))
        if self.courant.groupe(groupe.nom) is not None:
            QMessageBox.information(self, "Groupe existant",
                                    f"Le groupe {groupe.nom} existe déjà (K6).")
            return
        carte = rk.carte_de(self.catalogue, groupe.mot_cle)
        try:
            if carte is None:
                raise rk.ErreurContacts(f"« {groupe.mot_cle} » est inconnu du catalogue.")
            rk.description_groupe(carte)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Mot-clé inutilisable", str(erreur))
            return
        self.courant.groupes.append(groupe)
        self.modifie = True
        self._remplir_groupes(self.courant)

    def retirer_groupe(self) -> None:
        rang = self.tableau_groupes.currentRow()
        if self.courant is None or rang < 0 or self.relire():
            return
        groupe = self.courant.groupes[rang]
        if self._refuser_retrait(f"Le groupe {groupe.nom}",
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
            QMessageBox.warning(self, "Aucune interface",
                                "Le catalogue ne décrit aucune carte /INTER.")
            return
        defaut = alias.index("TYPE19") if "TYPE19" in alias else 0
        choix, ok = QInputDialog.getItem(self, "Nouvelle interface", "Carte /INTER :",
                                         alias, defaut, False)
        if not ok:
            return
        nom, ok = QInputDialog.getText(self, "Nouvelle interface",
                                       "Nom (entre dans le titre de la carte) :")
        nom = nom.strip()
        if not ok or not nom:
            return
        if any(i.nom == nom for i in self.courant.interfaces):
            QMessageBox.information(self, "Nom pris", f"L'interface « {nom} » existe déjà.")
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
        nom, ok = QInputDialog.getText(self, "Renommer l'interface", "Nouveau nom :",
                                       text=interface.nom)
        nom = nom.strip()
        if not ok or not nom or nom == interface.nom:
            return
        if any(i.nom == nom for i in self.courant.interfaces):
            QMessageBox.information(self, "Nom pris", f"L'interface « {nom} » existe déjà.")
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
        if getattr(fenetre, "document", None) is not None:
            try:
                systeme = lire_begin(fenetre.editeur.texte(), self.catalogue)
                return systeme, f"Unités du deck : {systeme.libelle} ({systeme.origine})."
            except ErreurRadEdit:
                pass
        codes = fenetre.reglages.unites_par_defaut
        if len(codes) == 3:
            try:
                systeme = systeme_unites(*codes, origine="rad_config.ini")
                return systeme, (f"Unités de rad_config.ini : {systeme.libelle} "
                                 "(aucun /BEGIN lisible dans le fichier ouvert).")
            except ErreurRadEdit:
                pass
        return None, ("Aucune unité disponible pour l'aperçu : ouvrir un deck avec "
                      "/BEGIN, ou renseigner unites_par_defaut dans rad_config.ini.")

    def rafraichir_apercu(self) -> None:
        """Compose la recette avec une affectation fictive et liste ses problèmes."""
        self.apercu.setPlainText("")
        self.problemes.setText("")
        if self.courant is None:
            self.origine_apercu.setText("")
            return
        motif = self.relire()
        if motif:
            self.problemes.setText(motif)
            return
        motifs = rk.problemes(self.courant, self.catalogue, self.unites)
        systeme, origine = self.unites_apercu()
        self.origine_apercu.setText(
            "APERÇU FICTIF : pièces n° 1, 2… par rôle, identifiants à partir des bases "
            "de rad_config.ini, deck supposé vide. " + origine
        )
        if motifs:
            self.problemes.setText(
                f"{len(motifs)} problème(s) : la recette ne peut pas être insérée.\n- "
                + "\n- ".join(motifs))
            return
        if systeme is None:
            return
        base = self.reglages_contacts
        try:
            affectation = rk.affectation_fictive(self.courant, base.base_id_surf,
                                                 base.base_id_grnod, base.base_id_inter)
            texte = rk.composer(self.courant, self.catalogue, systeme, self.unites, affectation)
        except ErreurRadEdit as erreur:
            self.problemes.setText(str(erreur))
            return
        manquants = rk.manquants(self.courant, affectation)
        if manquants:
            self.problemes.setText(
                "Paramètre(s) sans valeur par défaut, laissé(s) blanc(s) : "
                + ", ".join(manquants) + ". Ils devront être saisis à l'insertion.")
        self.apercu.setPlainText(texte)

    # =========================================================================
    # Échange avec d'autres fichiers (E6, E7) — 0.2
    # =========================================================================

    def _dossier_d_echange(self) -> str:
        """Dossier proposé par les boîtes de fichiers : celui du deck ouvert."""
        document = getattr(self.fenetre, "document", None)
        chemin = getattr(document, "chemin", None)
        return str(Path(chemin).parent) if chemin else ""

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
            QMessageBox.warning(self, "Export impossible", motif)
            return False
        contacts = self.bibliotheque.contacts
        if not contacts:
            QMessageBox.information(self, "Exporter", "La bibliothèque ne contient aucune recette.")
            return False
        if noms is None:
            boite = BoiteExport(self, contacts, self.courant)
            if boite.exec() != QDialog.DialogCode.Accepted:
                return False
            selection = boite.selection()
        else:
            selection = [c for c in contacts if c.nom in set(noms)]
        if not selection:
            QMessageBox.information(self, "Exporter", "Aucune recette cochée : rien à exporter.")
            return False
        if chemin is None:
            proposition = str(Path(self._dossier_d_echange()) / "contacts_export.json")
            brut, _ = QFileDialog.getSaveFileName(self, "Exporter des recettes de contacts",
                                                  proposition, FILTRE_ECHANGE)
            if not brut:
                return False
            chemin = Path(brut)
            if not chemin.suffix:
                chemin = chemin.with_suffix(".json")
        try:
            rk.exporter(selection, chemin, chemin_bibliotheque=self.fenetre.chemin_contacts)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Export impossible", str(erreur))
            return False
        non_enregistre = " (modifications non enregistrées comprises)" if self.modifie else ""
        self._signaler(f"{len(selection)} recette(s) exportée(s) dans {Path(chemin).name}"
                       f"{non_enregistre}.")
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
            QMessageBox.information(self, "Importer", "Bibliothèque en lecture seule : "
                                    "un import ne pourrait pas être enregistré (K4).")
            return False
        motif = self.relire()
        if motif:
            QMessageBox.warning(self, "Import impossible", motif)
            return False
        if chemin is None:
            brut, _ = QFileDialog.getOpenFileName(self, "Importer des recettes de contacts",
                                                  self._dossier_d_echange(), FILTRE_ECHANGE)
            if not brut:
                return False
            chemin = Path(brut)
        chemin = Path(chemin)
        if rk.est_la_bibliotheque(chemin, self.fenetre.chemin_contacts):
            QMessageBox.information(
                self, "Importer",
                f"« {chemin.name} » est la bibliothèque en service : l'importer dans "
                "elle-même ne ferait que dupliquer ses recettes.")
            return False
        try:
            echange = rk.lire_echange(chemin)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Import impossible", str(erreur))
            return False
        if not echange.contacts:
            QMessageBox.information(
                self, "Importer",
                "Aucune recette lisible dans ce fichier."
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
            QMessageBox.warning(self, "Import impossible", str(erreur))
            return False
        importees = resultat.ajoutees + resultat.remplacees
        if not importees:
            self._signaler("Aucune recette importée.")
            return False

        # La fusion rend des COPIES : la recette courante n'est plus dans la
        # liste. On l'oublie avant de remplir, sinon le changement de sélection
        # relirait le formulaire dans un objet abandonné.
        self.bibliotheque.contacts = resultat.contacts
        self.courant = None
        self.modifie = True
        self._remplir_liste(importees[0])

        parties = [f"{len(importees)} recette(s) importée(s) de {chemin.name}"]
        if resultat.renommees:
            parties.append("renommée(s) : " + ", ".join(
                f"{avant} → {apres}" for avant, apres in resultat.renommees))
        if resultat.remplacees:
            parties.append("remplacée(s) : " + ", ".join(resultat.remplacees))
        if resultat.ignorees:
            parties.append(f"{resultat.ignorees} ignorée(s)")
        en_defaut = [c.nom for c in resultat.contacts if c.nom in importees
                     and rk.problemes(c, self.catalogue, self.unites)]
        if en_defaut:
            parties.append("à compléter avant insertion : " + ", ".join(en_defaut))
        self._signaler(" ; ".join(parties) + ". À enregistrer.", probleme=bool(en_defaut))
        return True

    # =========================================================================
    # Enregistrement et fermeture
    # =========================================================================

    def enregistrer(self) -> bool:
        """Relit la fiche, contrôle les noms, écrit la bibliothèque (E4). True si écrit."""
        motif = self.relire()
        if motif:
            QMessageBox.warning(self, "Enregistrement impossible", motif)
            return False
        noms = [c.nom for c in self.bibliotheque.contacts]
        vides = [n for n in noms if not n]
        doublons = sorted({n for n in noms if noms.count(n) > 1})
        if vides or doublons:
            QMessageBox.warning(
                self, "Enregistrement impossible",
                "Chaque recette doit avoir un nom, différent des autres."
                + (f"\nEn double : {', '.join(doublons)}" if doublons else ""))
            return False
        self.bibliotheque.contacts.sort(key=lambda c: c.nom.lower())
        if not self.fenetre.enregistrer_contacts(self.bibliotheque):
            return False
        self.modifie = False
        en_defaut = [c.nom for c in self.bibliotheque.contacts
                     if rk.problemes(c, self.catalogue, self.unites)]
        if en_defaut:
            self.etat.setStyleSheet(f"color: {COULEUR_PROBLEME};")
            self.etat.setText(
                "Enregistré. Recette(s) encore incomplète(s), non insérables pour "
                f"l'instant (voir l'onglet Aperçu) : {', '.join(en_defaut)}.")
        else:
            self.etat.setStyleSheet("")
            self.etat.setText("Enregistré.")
        selection = self.courant.nom if self.courant else ""
        self._remplir_liste(selection)
        return True

    def closeEvent(self, evenement) -> None:  # noqa: N802
        """Demande confirmation si des modifications ne sont pas enregistrées."""
        if self.modifie and not self.bibliotheque.lecture_seule:
            reponse = QMessageBox.question(
                self, "Modifications non enregistrées",
                "La bibliothèque de contacts a été modifiée. Enregistrer avant de fermer ?",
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
        self.setWindowTitle("Exporter des recettes")
        self.resize(480, 420)
        self.contacts = contacts
        disposition = QVBoxLayout(self)
        disposition.addWidget(QLabel("Recettes à écrire dans le fichier d'échange :"))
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
        for libelle, etat in (("Tout cocher", Qt.CheckState.Checked),
                              ("Tout décocher", Qt.CheckState.Unchecked)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(lambda _c=False, e=etat: self.tout(e))
            rangee.addWidget(bouton)
        rangee.addStretch(1)
        disposition.addLayout(rangee)
        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        boutons.button(QDialogButtonBox.StandardButton.Ok).setText("Exporter…")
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
        self.setWindowTitle(f"Importer {Path(chemin).name}")
        self.resize(820, 440)
        disposition = QVBoxLayout(self)
        aide = QLabel(
            "Les recettes sont ajoutées à la liste de l'éditeur, pas encore au fichier : "
            "enregistrer ensuite pour les garder. Un nom déjà pris est renommé "
            "« (importé) », sauf si vous choisissez de remplacer."
        )
        aide.setWordWrap(True)
        disposition.addWidget(aide)
        if avertissement:
            alerte = QLabel(avertissement)
            alerte.setWordWrap(True)
            alerte.setStyleSheet(f"color: {COULEUR_PROBLEME};")
            disposition.addWidget(alerte)

        self.tableau = _tableau(["Recette", "État", "Problèmes", "Action"])
        self.tableau.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.combos: list[QComboBox] = []
        for ligne in lignes:
            rang = self.tableau.rowCount()
            self.tableau.insertRow(rang)
            self.tableau.setItem(rang, 0, _item(ligne.contact.nom, False))
            self.tableau.setItem(rang, 1, _item(LIBELLES_ETAT.get(ligne.etat, ligne.etat), False))
            motifs = rk.problemes(ligne.contact, parent.catalogue, parent.unites)
            cellule = _item(str(len(motifs)) if motifs else "aucun", False)
            if motifs:
                cellule.setForeground(Qt.GlobalColor.darkRed)
                cellule.setToolTip("\n".join(motifs[:15]))
            self.tableau.setItem(rang, 2, cellule)
            combo = QComboBox()
            for action in self.actions_possibles(ligne.etat):
                combo.addItem(LIBELLES_IMPORT[action], action)
            combo.setCurrentIndex(max(0, combo.findData(ligne.action)))
            self.tableau.setCellWidget(rang, self.COLONNE_ACTION, combo)
            self.combos.append(combo)
        disposition.addWidget(self.tableau, 1)

        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        boutons.button(QDialogButtonBox.StandardButton.Ok).setText("Importer")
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


# =============================================================================
# Assistant d'insertion (E8 à E12) — 0.3
# =============================================================================

def _lire_nombre(texte: str) -> float | None:
    """Nombre saisi, virgule décimale acceptée. Vide -> None. Lève ValueError."""
    nu = texte.strip().replace(",", ".")
    return float(nu) if nu else None


class BoiteInsertionContact(QDialog):
    """Compose une recette de contact pour le deck ouvert (E8 à E12).

    De haut en bas : recette, unités du deck, pièces de chaque rôle,
    paramètres, identifiants, puis motifs de refus et aperçu du texte exact.
    Après acceptation, le texte à poser est dans `self.texte` ; la fenêtre le
    pose à la ligne du curseur (G10 de rad_gui).

    Les méthodes `cocher`, `definir_valeur` et `definir_identifiant` pilotent
    le formulaire comme le ferait l'utilisateur ; elles servent aux tests.
    """

    def __init__(self, parent, texte_deck: str):
        super().__init__(parent)
        self.fenetre = parent
        self.catalogue = parent.catalogue
        self.unites = parent.schema.unites                  # table du schéma
        self.reglages_contacts = parent.reglages.contacts
        self.texte_deck = texte_deck
        self.recensement = rk.recenser(texte_deck)          # E12, une fois
        self.contacts = list(parent.bibliotheque_contacts.contacts)
        self.texte: str | None = None
        self.listes_pieces: dict[str, QListWidget] = {}
        self.saisies_ids: dict[tuple[str, str], QSpinBox] = {}
        # Vrai pendant toute la construction : remplir les unités émet des
        # signaux, et `rafraichir` lirait des tableaux qui n'existent pas
        # encore. `_changer_de_recette` le remet à faux puis rafraîchit.
        self._chargement = True

        self.setWindowTitle("Insérer un contact")
        self.resize(1000, 860)
        police = QFont(parent.reglages.police, parent.reglages.taille_police)
        police.setFixedPitch(True)

        # Aperçu et motifs créés AVANT les champs : les remplir émet des
        # signaux qui rafraîchissent l'aperçu (même piège que BoiteMateriau).
        self.motifs = QLabel("")
        self.motifs.setWordWrap(True)
        self.motifs.setStyleSheet(f"color: {COULEUR_PROBLEME};")
        self.apercu = QPlainTextEdit()
        self.apercu.setReadOnly(True)
        self.apercu.setFont(police)
        self.apercu.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        disposition = QVBoxLayout(self)
        formulaire = QFormLayout()

        # --- recette ------------------------------------------------------
        self.choix_recette = QComboBox()
        premiere_utilisable = -1
        for rang, contact in enumerate(self.contacts):
            motifs = rk.problemes(contact, self.catalogue, self.unites)
            libelle = contact.nom + (f"   [{contact.categorie}]" if contact.categorie else "")
            if motifs:
                libelle += f"   (incomplète : {len(motifs)} problème(s))"
            self.choix_recette.addItem(libelle, rang)
            if motifs:
                # Visible mais non choisissable, avec la raison en bulle.
                self.choix_recette.model().item(rang).setEnabled(False)
                self.choix_recette.setItemData(rang, "\n".join(motifs[:10]),
                                               Qt.ItemDataRole.ToolTipRole)
            elif premiere_utilisable < 0:
                premiere_utilisable = rang
        formulaire.addRow("Recette :", self.choix_recette)

        # --- unités du deck (E11) -----------------------------------------
        rangee = QHBoxLayout()
        self.saisies_unites = [QLineEdit(), QLineEdit(), QLineEdit()]
        for saisie, exemple in zip(self.saisies_unites, ("Mg", "mm", "s")):
            saisie.setPlaceholderText(exemple)
            saisie.setMaximumWidth(90)
            saisie.textChanged.connect(self.rafraichir)
            rangee.addWidget(saisie)
        self.origine_unites = QLabel("")
        self.origine_unites.setWordWrap(True)
        rangee.addWidget(self.origine_unites, 1)
        formulaire.addRow("Unités du deck (masse, longueur, temps) :", rangee)
        disposition.addLayout(formulaire)
        self._lire_unites_du_deck()

        # --- pièces par rôle ----------------------------------------------
        self.boite_roles = QGroupBox(
            f"Pièces de chaque rôle ({len(self.recensement.pieces)} pièce(s) dans le deck)")
        self.disposition_roles = QHBoxLayout(self.boite_roles)
        disposition.addWidget(self.boite_roles, 3)

        # --- paramètres et identifiants, côte à côte -----------------------
        bas = QHBoxLayout()
        self.tableau_parametres = _tableau(["Paramètre", "Valeur", "Unité"])
        self.tableau_parametres.itemChanged.connect(self.rafraichir)
        boite_parametres = QGroupBox("Paramètres (valeurs de cette insertion seulement)")
        QVBoxLayout(boite_parametres).addWidget(self.tableau_parametres)
        bas.addWidget(boite_parametres, 1)
        self.tableau_ids = _tableau(["Carte", "Identifiant"])
        boite_ids = QGroupBox("Identifiants (premiers libres au-dessus des bases)")
        QVBoxLayout(boite_ids).addWidget(self.tableau_ids)
        bas.addWidget(boite_ids, 1)
        disposition.addLayout(bas, 2)

        disposition.addWidget(self.motifs)
        disposition.addWidget(QLabel("Aperçu :"))
        disposition.addWidget(self.apercu, 3)

        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        self.bouton_inserer = boutons.button(QDialogButtonBox.StandardButton.Ok)
        self.bouton_inserer.setText("Insérer")
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        disposition.addWidget(boutons)

        self.choix_recette.currentIndexChanged.connect(self._changer_de_recette)
        if premiere_utilisable >= 0:
            self.choix_recette.setCurrentIndex(premiere_utilisable)
        self._changer_de_recette()

    # -- état courant --------------------------------------------------------

    def recette(self) -> Contact | None:
        """La recette choisie, si elle est utilisable ; sinon None."""
        rang = self.choix_recette.currentData()
        if rang is None or not self.choix_recette.model().item(
                self.choix_recette.currentIndex()).isEnabled():
            return None
        return self.contacts[rang]

    def _lire_unites_du_deck(self) -> None:
        """Pré-remplit les unités et affiche leur origine (E11, G13).

        /BEGIN lisible : ses unités, origine en vert. Sinon les unités par
        défaut de rad_config.ini, en rouge et « À VÉRIFIER » ; sinon rien.
        """
        try:
            unites = lire_begin(self.texte_deck, self.catalogue)
        except ErreurRadEdit as erreur:
            self.origine_unites.setStyleSheet(f"color: {COULEUR_PROBLEME};")
            defaut = self.fenetre.reglages.unites_par_defaut
            if len(defaut) == 3:
                for saisie, code in zip(self.saisies_unites, defaut):
                    saisie.setText(code)
                self.origine_unites.setText(
                    f"Non lues dans le fichier ({erreur}) — unités par défaut de "
                    "rad_config.ini proposées. À VÉRIFIER.")
            else:
                self.origine_unites.setText(f"Non lues : {erreur}")
            return
        for saisie, code in zip(self.saisies_unites,
                                (unites.masse, unites.longueur, unites.temps)):
            saisie.setText(code)
        self.origine_unites.setText(f"Lues dans {unites.origine}.")
        self.origine_unites.setStyleSheet("color: #5E7A50;")

    def systeme_unites(self):
        """Système d'unités saisi. Lève ErreurRadEdit s'il est incomplet (E11)."""
        masse, longueur, temps = (s.text() for s in self.saisies_unites)
        origine = self.origine_unites.text()
        return systeme_unites(masse, longueur, temps,
                              origine=origine if origine.startswith("Lues") else "hors /BEGIN")

    # -- construction du formulaire selon la recette -------------------------

    def _vider(self, disposition) -> None:
        while disposition.count():
            element = disposition.takeAt(0)
            if element.widget() is not None:
                element.widget().hide()
                element.widget().setParent(None)
                element.widget().deleteLater()

    def _changer_de_recette(self, *_arguments) -> None:
        """Reconstruit rôles, paramètres et identifiants pour la recette choisie."""
        self._chargement = True
        try:
            self._vider(self.disposition_roles)
            self.listes_pieces.clear()
            self.tableau_parametres.setRowCount(0)
            self.tableau_ids.setRowCount(0)
            self.saisies_ids.clear()
            contact = self.recette()
            # Pas de `return` ici : `rafraichir` doit tourner aussi sans
            # recette utilisable, pour griser Insérer et dire pourquoi.
            if contact is not None:
                roles_utiles = list(dict.fromkeys(g.role for g in contact.groupes))
                for nom_role in roles_utiles:
                    self.disposition_roles.addWidget(
                        self._colonne_role(contact, nom_role), 1)
                self._remplir_parametres(contact)
                self._remplir_identifiants(contact)
        finally:
            self._chargement = False
        self.rafraichir()

    def _colonne_role(self, contact: Contact, nom_role: str) -> QWidget:
        """Un rôle : filtre et liste cochable des /PART du deck."""
        role = contact.role(nom_role)
        boite = QGroupBox(role.libelle if role else nom_role)
        if role and role.description:
            boite.setToolTip(role.description)
        vertical = QVBoxLayout(boite)
        filtre = QLineEdit()
        filtre.setPlaceholderText("Filtrer (identifiant ou titre)")
        vertical.addWidget(filtre)
        liste = QListWidget()
        for piece in self.recensement.pieces:
            item = QListWidgetItem(f"{piece.id:>8}   {piece.titre}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, piece.id)
            liste.addItem(item)
        liste.itemChanged.connect(self.rafraichir)
        filtre.textChanged.connect(lambda texte, l=liste: self._filtrer(l, texte))
        vertical.addWidget(liste, 1)
        self.listes_pieces[nom_role] = liste
        return boite

    @staticmethod
    def _filtrer(liste: QListWidget, motif: str) -> None:
        """Masque les pièces sans le motif. Une pièce cochée reste visible :
        la cacher ferait oublier qu'elle sera insérée."""
        motif = motif.strip().lower()
        for rang in range(liste.count()):
            item = liste.item(rang)
            coche = item.checkState() == Qt.CheckState.Checked
            item.setHidden(bool(motif) and motif not in item.text().lower() and not coche)

    def _remplir_parametres(self, contact: Contact) -> None:
        """Une ligne par paramètre, valeur par défaut préremplie (E9)."""
        for parametre in contact.parametres:
            rang = self.tableau_parametres.rowCount()
            self.tableau_parametres.insertRow(rang)
            nom = _item(parametre.libelle or parametre.nom, False)
            nom.setData(Qt.ItemDataRole.UserRole, parametre.nom)
            if parametre.description:
                nom.setToolTip(parametre.description)
            self.tableau_parametres.setItem(rang, 0, nom)
            defaut = "" if parametre.defaut is None else format(parametre.defaut, ".12g")
            self.tableau_parametres.setItem(rang, 1, _item(defaut))
            self.tableau_parametres.setItem(rang, 2, _item(parametre.unite, False))

    def _remplir_identifiants(self, contact: Contact) -> None:
        """Identifiants proposés (K5), un champ modifiable par carte (E10)."""
        base = self.reglages_contacts
        attribution = rk.attribuer_ids(contact, self.recensement, base.base_id_surf,
                                       base.base_id_grnod, base.base_id_inter)
        lignes = [(("groupe", g.nom), f"{rk.titre_groupe(contact, g)} — {g.mot_cle}",
                   attribution.groupes[g.nom]) for g in contact.groupes]
        lignes += [(("interface", i.nom), f"{i.nom} — {i.mot_cle}",
                    attribution.interfaces[i.nom]) for i in contact.interfaces]
        for cle, libelle, valeur in lignes:
            rang = self.tableau_ids.rowCount()
            self.tableau_ids.insertRow(rang)
            self.tableau_ids.setItem(rang, 0, _item(libelle, False))
            saisie = QSpinBox()
            saisie.setRange(1, 999_999_999)
            saisie.setValue(valeur)
            saisie.valueChanged.connect(self.rafraichir)
            self.tableau_ids.setCellWidget(rang, 1, saisie)
            self.saisies_ids[cle] = saisie

    # -- pilotage (utilisé aussi par les tests) ------------------------------

    def cocher(self, nom_role: str, ids: list[int], coche: bool = True) -> None:
        """Coche (ou décoche) des pièces dans la liste d'un rôle."""
        liste = self.listes_pieces[nom_role]
        voulus = {int(i) for i in ids}
        for rang in range(liste.count()):
            item = liste.item(rang)
            if item.data(Qt.ItemDataRole.UserRole) in voulus:
                item.setCheckState(Qt.CheckState.Checked if coche else Qt.CheckState.Unchecked)

    def definir_valeur(self, nom_parametre: str, texte: str) -> None:
        """Saisit la valeur d'un paramètre, comme au clavier."""
        for rang in range(self.tableau_parametres.rowCount()):
            if self.tableau_parametres.item(rang, 0).data(Qt.ItemDataRole.UserRole) == nom_parametre:
                self.tableau_parametres.item(rang, 1).setText(texte)
                return
        raise KeyError(nom_parametre)

    def definir_identifiant(self, genre: str, nom: str, valeur: int) -> None:
        """Change l'identifiant d'un groupe (`genre` = "groupe", `nom` = sa clé)
        ou d'une interface (`genre` = "interface", `nom` = son nom)."""
        self.saisies_ids[(genre, nom)].setValue(valeur)

    # -- lecture du formulaire ------------------------------------------------

    def pieces(self) -> dict[str, list[int]]:
        """Pièces cochées par rôle, dans l'ordre du deck."""
        return {
            nom_role: [liste.item(r).data(Qt.ItemDataRole.UserRole)
                       for r in range(liste.count())
                       if liste.item(r).checkState() == Qt.CheckState.Checked]
            for nom_role, liste in self.listes_pieces.items()
        }

    def affectation(self, contact: Contact) -> rk.Affectation:
        """Lit le formulaire. Lève ErreurContacts si une valeur est illisible.

        Une valeur vidée est transmise comme None : le champ restera blanc
        (défaut RADIOSS), et l'aperçu le signale.
        """
        valeurs: dict[str, float | None] = {}
        for rang in range(self.tableau_parametres.rowCount()):
            nom = self.tableau_parametres.item(rang, 0).data(Qt.ItemDataRole.UserRole)
            texte = self.tableau_parametres.item(rang, 1).text()
            try:
                valeurs[nom] = _lire_nombre(texte)
            except ValueError:
                raise rk.ErreurContacts(
                    f"Paramètre « {self.tableau_parametres.item(rang, 0).text()} » : "
                    f"« {texte} » n'est pas un nombre.") from None
        attribution = rk.Attribution(
            groupes={n: s.value() for (g, n), s in self.saisies_ids.items() if g == "groupe"},
            interfaces={n: s.value() for (g, n), s in self.saisies_ids.items()
                        if g == "interface"},
        )
        return rk.Affectation(pieces=self.pieces(), attribution=attribution, valeurs=valeurs)

    def motifs_de_refus(self) -> list[str]:
        """Tout ce qui empêche l'insertion, en une liste (E8, E10, E11)."""
        contact = self.recette()
        if contact is None:
            return ["Aucune recette utilisable : les recettes grisées ont des problèmes "
                    "(voir leur bulle d'aide, ou l'onglet Aperçu de l'éditeur)."]
        motifs: list[str] = []
        try:
            self.systeme_unites()
        except ErreurRadEdit as erreur:
            motifs.append(f"Unités du deck : {erreur}")
        try:
            affectation = self.affectation(contact)
        except ErreurRadEdit as erreur:
            return motifs + [str(erreur)]
        motifs += rk.controler_affectation(contact, affectation)
        motifs += rk.conflits(contact, affectation.attribution, self.recensement)
        return motifs

    def composer(self) -> str:
        """Le texte à insérer. Lève ErreurRadEdit avec tous les motifs."""
        motifs = self.motifs_de_refus()
        if motifs:
            raise rk.ErreurContacts("\n".join(motifs))
        contact = self.recette()
        return rk.composer(contact, self.catalogue, self.systeme_unites(), self.unites,
                           self.affectation(contact))

    def rafraichir(self, *_arguments) -> None:
        """Recompose l'aperçu, ou affiche les motifs de refus à sa place."""
        if self._chargement:
            return
        try:
            texte = self.composer()
        except ErreurRadEdit as erreur:
            self.motifs.setText(str(erreur))
            self.apercu.setPlainText("")
            self.bouton_inserer.setEnabled(False)
            return
        contact = self.recette()
        blancs = rk.manquants(contact, self.affectation(contact))
        self.motifs.setText(
            "Paramètre(s) sans valeur, champ(s) laissé(s) blanc(s) (défaut RADIOSS) : "
            + ", ".join(blancs) if blancs else "")
        self.apercu.setPlainText(texte)
        self.bouton_inserer.setEnabled(True)

    def accept(self) -> None:  # noqa: N802
        try:
            self.texte = self.composer()
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Insertion impossible", str(erreur))
            return
        super().accept()
