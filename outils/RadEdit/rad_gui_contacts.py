"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Assistant d'insertion d'une recette de contact (0.3, `BoiteInsertionContact`) :
choisir une recette, les pièces de chaque rôle, les valeurs, vérifier les
identifiants, puis rendre le texte à poser dans le tampon.

0.6 (2026-12-19) : L'ÉDITEUR DE RECETTES (`BoiteContacts`) et les boîtes
d'échange (`BoiteExport`, `BoiteImport`) ont été DÉPLACÉS dans
bureau/hub_bib_contacts.py (choix de Louis : un seul éditeur, partagé avec la
page Modèle de SimulHub, traduit en français). Ils sont ré-exportés ici sous
leurs anciens noms ; leurs invariants E1 à E7 y sont devenus BK1 à BK7. La
description ci-dessous de l'éditeur est gardée pour mémoire.

Il ne contient AUCUNE logique de langage RADIOSS (G1 de rad_gui) : tout
contrôle, toute composition passe par rad_contacts.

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

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

import rad_racine  # noqa: F401  (racine de SimulHub dans sys.path : coeur, radcoeur, bureau)
from bureau.hub_bib_contacts import (  # noqa: F401  (ré-exports, anciens noms)
    COULEUR_PROBLEME,
    FILTRE_ECHANGE,
    LIBELLES_ETAT,
    LIBELLES_IMPORT,
    ONGLET_APERCU,
    ONGLET_GROUPES,
    ONGLET_INTERFACES,
    ONGLET_PARAMETRES,
    ONGLET_ROLES,
    BoiteContacts,
    BoiteExport,
    BoiteImport,
    LigneEditee,
    _item,
    _tableau,
    _texte,
)
from radcoeur import rad_contacts as rk
from radcoeur.rad_cartes import ErreurRadEdit
from radcoeur.rad_contacts import Contact
from radcoeur.rad_unites import lire_begin
from radcoeur.rad_unites import systeme as systeme_unites

__version__ = "0.6"  # 0.6 (2026-12-19) : éditeur déplacé dans bureau/hub_bib_contacts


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

        self.setWindowTitle("Insert a contact")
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
                libelle += f"   (incomplete: {len(motifs)} problem(s))"
            self.choix_recette.addItem(libelle, rang)
            if motifs:
                # Visible mais non choisissable, avec la raison en bulle.
                self.choix_recette.model().item(rang).setEnabled(False)
                self.choix_recette.setItemData(rang, "\n".join(motifs[:10]),
                                               Qt.ItemDataRole.ToolTipRole)
            elif premiere_utilisable < 0:
                premiere_utilisable = rang
        formulaire.addRow("Recipe:", self.choix_recette)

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
        formulaire.addRow("Deck units (mass, length, time):", rangee)
        disposition.addLayout(formulaire)
        self._lire_unites_du_deck()

        # --- pièces par rôle ----------------------------------------------
        self.boite_roles = QGroupBox(
            f"Parts of each role ({len(self.recensement.pieces)} part(s) in the deck)")
        self.disposition_roles = QHBoxLayout(self.boite_roles)
        disposition.addWidget(self.boite_roles, 3)

        # --- paramètres et identifiants, côte à côte -----------------------
        bas = QHBoxLayout()
        self.tableau_parametres = _tableau(["Parameter", "Value", "Unit"])
        self.tableau_parametres.itemChanged.connect(self.rafraichir)
        boite_parametres = QGroupBox("Parameters (values for this insertion only)")
        QVBoxLayout(boite_parametres).addWidget(self.tableau_parametres)
        bas.addWidget(boite_parametres, 1)
        self.tableau_ids = _tableau(["Card", "Identifier"])
        boite_ids = QGroupBox("Identifiers (first free ones above the bases)")
        QVBoxLayout(boite_ids).addWidget(self.tableau_ids)
        bas.addWidget(boite_ids, 1)
        disposition.addLayout(bas, 2)

        disposition.addWidget(self.motifs)
        disposition.addWidget(QLabel("Preview:"))
        disposition.addWidget(self.apercu, 3)

        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        self.bouton_inserer = boutons.button(QDialogButtonBox.StandardButton.Ok)
        self.bouton_inserer.setText("Insert")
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
                    f"Not read from the file ({erreur}) — default units of rad_config.ini "
                    "proposed. TO BE CHECKED.")
            else:
                self.origine_unites.setText(f"Not read: {erreur}")
            return
        for saisie, code in zip(self.saisies_unites,
                                (unites.masse, unites.longueur, unites.temps)):
            saisie.setText(code)
        self.origine_unites.setText(f"Read from {unites.origine}.")
        self.origine_unites.setStyleSheet("color: #5E7A50;")

    def systeme_unites(self):
        """Système d'unités saisi. Lève ErreurRadEdit s'il est incomplet (E11)."""
        masse, longueur, temps = (s.text() for s in self.saisies_unites)
        origine = self.origine_unites.text()
        return systeme_unites(masse, longueur, temps,
                              origine=origine if origine.startswith("Read") else "outside /BEGIN")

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
        filtre.setPlaceholderText("Filter (identifier or title)")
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
                                       base.base_id_grnod, base.base_id_inter,
                                                 getattr(base, "base_id_grbric", None))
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
                    f"Parameter “{self.tableau_parametres.item(rang, 0).text()}”: “{texte}” is not "
                    "a number.") from None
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
            return ["No usable recipe: greyed-out recipes have problems (see their tooltip, or the "
                    "Preview tab of the editor)."]
        motifs: list[str] = []
        try:
            self.systeme_unites()
        except ErreurRadEdit as erreur:
            motifs.append(f"Deck units: {erreur}")
        try:
            affectation = self.affectation(contact)
        except ErreurRadEdit as erreur:
            return motifs + [str(erreur)]
        motifs += rk.controler_affectation(contact, affectation)
        motifs += rk.controler_surfaces_maillage(contact, affectation.pieces, self.recensement)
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
            "Parameter(s) without a value, field(s) left blank (RADIOSS default): "
            + ", ".join(blancs) if blancs else "")
        self.apercu.setPlainText(texte)
        self.bouton_inserer.setEnabled(True)

    def accept(self) -> None:  # noqa: N802
        try:
            self.texte = self.composer()
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Cannot insert", str(erreur))
            return
        super().accept()

