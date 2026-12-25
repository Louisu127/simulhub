# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_liste_etudes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-25 : page Études en trois colonnes, choix de Louis)
================================================================================

ROLE DU MODULE
--------------
Les deux colonnes de gauche de la page « Études » :

    ┌────────────────────┬──────────────────────────┐
    │ Projets        ⟳ ⊞ │ Impact SIR-X     [+Étude]│
    │ [filtre]           │ [filtre]                 │
    │                    │ 14 études     [Récentes ▾]│
    │ Impact SIR-X 14·auj│ ● Recale3_mu_0.3 ▮▮▮▮▯▯▯▯│
    │ Casque moto 18·hier│ ● Recale2        ▮▮▮▮▮▮▮▮│
    └────────────────────┴──────────────────────────┘

Avant (hub_gui 7.4), un seul arbre montrait toutes les études de tous les
projets, sur 56 pixels chacune et toujours déplié : avec 14 projets et 117
études, on en voyait 13 à la fois.

Contenu :
  - ListesEtudes : les deux colonnes, leurs filtres, le tri, la sélection ;
  - DelegueListe : dessin d'une ligne, projet ou étude ;
  - format_anciennete : « auj. », « hier », « 3 j », « 2 sem. »…

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_gui.py               fenêtre ; pose les boutons, affiche l'étude
          |
    hub_gui_liste_etudes.py  CE MODULE : n'importe pas hub_gui
          |
          +-- hub_theme.py   couleurs

INVARIANTS
----------
  LE1 Aucune logique métier (G1) : le décompte et l'état d'ensemble viennent
      de hub_etat.resume (E10), par la fonction `donnees` reçue de la fenêtre.
      Ici, on range, on filtre et on dessine. Aucune écriture (G2).
  LE2 La sélection est un CHEMIN (G4) : celui d'une étude, ou d'un projet si
      aucune étude n'est choisie. remplir() la restaure et n'émet AUCUN
      signal ; selection_changee n'est émis que pour un geste ou choisir().
  LE3 Seules les études du projet choisi sont construites : l'état (JSON) des
      autres n'est pas lu.
  LE4 Un filtre MASQUE des lignes, il ne change jamais la sélection. Le filtre
      des projets cherche aussi dans les noms d'études : une étude se retrouve
      sans savoir dans quel projet elle est. La colonne Études ne garde alors
      que celles qui correspondent, et le compteur dit « 2 sur 18 ».
  LE5 Un nom trop long est coupé AU MILIEU : les études d'un projet partagent
      souvent leur début, c'est la fin qui les distingue.
  LE6 Aucune couleur écrite ici (H1) : jetons du thème, lus en peignant.
================================================================================
"""

from __future__ import annotations

import time
from datetime import date

from PySide6.QtCore import QObject, QRectF, QSignalBlocker, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from bureau import hub_theme
from bureau.hub_gui_etude import EtiquetteCoupee, format_taille, libelle_resume
from coeur.hub_core import Etude, Projet
from coeur.hub_etat import STATUT_A_FAIRE, STATUT_A_REFAIRE, STATUT_EN_COURS, STATUT_FAIT, Resume
from coeur.hub_langue import tr, trn

__version__ = "1.0"

ROLE_CHEMIN = Qt.UserRole           # chemin du projet ou de l'étude (LE2)
ROLE_RESUME = Qt.UserRole + 1       # Resume de hub_etat ; None pour un projet
ROLE_LIGNE2 = Qt.UserRole + 2       # prochaine étape, traitement en cours…
ROLE_EN_COURS = Qt.UserRole + 3     # vrai si un traitement occupe l'étude
ROLE_DROITE = Qt.UserRole + 4       # texte à droite d'un projet : « 14 · auj. »
ROLE_NOMS = Qt.UserRole + 5         # projet : noms de ses études, pour le filtre

# Ordre du tri « par état » : ce qui demande une action d'abord.
RANG_ETAT = {STATUT_A_REFAIRE: 0, STATUT_EN_COURS: 1, STATUT_A_FAIRE: 2, STATUT_FAIT: 3}


def format_anciennete(horodatage: float, maintenant: float | None = None) -> str:
    """Ancienneté courte d'une date : « auj. », « hier », « 3 j », « 5 mois ».

    Compte des jours de CALENDRIER : un fichier d'hier soir est « hier », même
    s'il a moins de vingt-quatre heures. Une date nulle (aucun fichier) donne
    une chaîne vide ; une date future (horloge d'un disque réseau), « auj. ».
    """
    if horodatage <= 0:
        return ""
    fin = date.fromtimestamp(time.time() if maintenant is None else maintenant)
    jours = (fin - date.fromtimestamp(horodatage)).days
    if jours <= 0:
        return tr("auj.")
    if jours == 1:
        return tr("hier")
    if jours < 14:
        return tr("{n} j").format(n=jours)
    if jours < 60:
        return tr("{n} sem.").format(n=jours // 7)
    if jours < 730:
        return tr("{n} mois").format(n=jours // 30)
    return tr("{n} ans").format(n=jours // 365)


class DelegueListe(QStyledItemDelegate):
    """Dessine une ligne : un projet (nom, « 14 · auj. ») ou une étude (point
    d'état, nom, un segment par phase comptée)."""

    HAUTEUR = 30
    SEGMENT, ECART = 5, 2

    def sizeHint(self, option, index) -> QSize:  # noqa: N802
        # Largeur nulle : la ligne prend celle de la colonne, le nom se coupe.
        return QSize(0, max(self.HAUTEUR, option.fontMetrics.height() + 12))

    def paint(self, peintre: QPainter, option, index) -> None:
        j = hub_theme.courant()
        peintre.save()
        peintre.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(option.rect).adjusted(1, 1, -3, -1)
        choisi = bool(option.state & QStyle.State_Selected)
        peintre.setPen(Qt.NoPen)
        if choisi or option.state & QStyle.State_MouseOver:
            peintre.setBrush(QColor(j.accent_doux if choisi else j.survol))
            peintre.drawRoundedRect(rect, 5, 5)
        zone = rect.adjusted(7, 0, -7, 0)

        resume: Resume | None = index.data(ROLE_RESUME)
        police = QFont(index.data(Qt.FontRole) or option.font)
        if resume is None:
            police.setBold(True)
            droite = index.data(ROLE_DROITE) or ""
            petite = QFont(option.font)
            petite.setPointSizeF(max(petite.pointSizeF() - 0.5, 7.0))
            peintre.setFont(petite)
            peintre.setPen(QColor(j.texte2))
            peintre.drawText(zone, Qt.AlignRight | Qt.AlignVCenter, droite)
            zone.setRight(zone.right() - QFontMetricsF(petite).horizontalAdvance(droite) - 8)
        else:
            etat = STATUT_EN_COURS if index.data(ROLE_EN_COURS) else resume.etat
            peintre.setBrush(QColor(j.statut(etat, "point")))
            peintre.drawEllipse(QRectF(zone.left(), zone.center().y() - 4, 8, 8))
            pas = self.SEGMENT + self.ECART
            gauche = zone.right() - pas * len(resume.statuts) + self.ECART
            for rang, statut in enumerate(resume.statuts):
                peintre.setBrush(QColor(j.statut(statut, "point")))
                peintre.drawRect(QRectF(gauche + rang * pas, zone.center().y() - 5,
                                        self.SEGMENT, 11))
            zone.setLeft(zone.left() + 15)
            zone.setRight(gauche - 8)

        peintre.setFont(police)
        peintre.setPen(QColor(j.texte))
        nom = QFontMetricsF(police).elidedText(index.data(Qt.DisplayRole) or "",
                                               Qt.ElideMiddle, zone.width())     # LE5
        peintre.drawText(zone, Qt.AlignLeft | Qt.AlignVCenter, nom)
        peintre.restore()


class ListesEtudes(QObject):
    """Colonnes Projets et Études de la page Études.

    Signaux :
        selection_changee() : l'utilisateur, ou choisir(), a changé la
                              sélection ; lire chemin() (LE2) ;
        tri_change(str)     : ordre choisi, une valeur de TRIS_ETUDES.

    `haut_projets` et `haut_etudes` sont les lignes de titre : la fenêtre y
    ajoute ses boutons, dont les gestes lui appartiennent.
    """

    selection_changee = Signal()
    tri_change = Signal(str)

    def __init__(self, donnees, tri: str = "recent") -> None:
        """
        Args:
            donnees : fonction (Etude) -> (Resume, ligne d'état, occupée).
            tri     : ordre de départ des études, une valeur de TRIS_ETUDES.
        """
        super().__init__()
        self._donnees = donnees
        self._projets: list[Projet] = []

        self.panneau_projets, colonne, self.haut_projets, _, self.filtre_projets = self._panneau(
            tr("Projets"), tr("Filtrer…"),
            tr("Cherche dans les noms de projets et d'études."))
        self.liste_projets, self.vide_projets = self._liste(colonne)

        self.panneau_etudes, colonne, self.haut_etudes, self.titre_etudes, self.filtre_etudes = (
            self._panneau(tr("Études"), tr("Filtrer…"),
                          tr("Cherche dans les études de ce projet.")))
        ligne = QHBoxLayout()
        self.compteur = QLabel()
        self.compteur.setProperty("role", "secondaire")
        ligne.addWidget(self.compteur, 1)
        self.choix_tri = QComboBox()
        for cle, libelle in (("recent", tr("Récentes d'abord")), ("nom", tr("Par nom")),
                             ("etat", tr("Par état"))):
            self.choix_tri.addItem(libelle, cle)
        self.choix_tri.setToolTip(tr("Ordre des études. « Par état » : à refaire, en cours, à "
                                     "poursuivre, puis terminées."))
        self.choix_tri.setCurrentIndex(max(self.choix_tri.findData(tri), 0))
        self.choix_tri.currentIndexChanged.connect(self._tri_choisi)
        ligne.addWidget(self.choix_tri)
        colonne.addLayout(ligne)
        self.liste_etudes, self.vide_etudes = self._liste(colonne)

        self.filtre_projets.textChanged.connect(self._filtrer)
        self.filtre_etudes.textChanged.connect(self._filtrer)
        self.liste_projets.currentItemChanged.connect(self._projet_change)
        self.liste_projets.itemClicked.connect(self._projet_clique)
        self.liste_etudes.currentItemChanged.connect(lambda *_: self.selection_changee.emit())
        self._afficher_etudes(None)

    # --- construction ---------------------------------------------------------

    @staticmethod
    def _panneau(titre: str, invite: str, aide: str):
        """Colonne avec son titre et son filtre."""
        panneau = QWidget()
        panneau.setProperty("role", "liste")
        panneau.setMinimumWidth(170)
        colonne = QVBoxLayout(panneau)
        colonne.setContentsMargins(10, 14, 8, 10)
        colonne.setSpacing(8)
        haut = QHBoxLayout()
        etiquette = EtiquetteCoupee(titre, "titre_liste")
        haut.addWidget(etiquette, 1)
        colonne.addLayout(haut)
        filtre = QLineEdit()
        filtre.setPlaceholderText(invite)
        filtre.setToolTip(aide)
        filtre.setClearButtonEnabled(True)
        filtre.addAction(hub_theme.icone("rechercher"), QLineEdit.LeadingPosition)
        colonne.addWidget(filtre)
        return panneau, colonne, haut, etiquette, filtre

    @staticmethod
    def _liste(colonne: QVBoxLayout) -> tuple[QListWidget, QLabel]:
        """Liste, et le message qui la remplace quand elle n'a rien à montrer."""
        vide = QLabel()
        vide.setProperty("role", "secondaire")
        vide.setWordWrap(True)
        vide.hide()
        colonne.addWidget(vide)
        liste = QListWidget()
        liste.setProperty("role", "liste_etudes")
        liste.setMouseTracking(True)
        liste.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        liste.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        liste.setItemDelegate(DelegueListe(liste))
        colonne.addWidget(liste, 1)
        return liste, vide

    # --- sélection (LE2) --------------------------------------------------------

    @staticmethod
    def _chemin_de(liste: QListWidget) -> str | None:
        element = liste.currentItem()
        return element.data(ROLE_CHEMIN) if element is not None else None

    def chemin(self) -> str | None:
        """Chemin de l'étude choisie, sinon du projet choisi, sinon None."""
        return self._chemin_de(self.liste_etudes) or self._chemin_de(self.liste_projets)

    def choisir(self, chemin) -> None:
        """Choisit une étude ou un projet par son chemin. Sans effet s'il est
        inconnu ou déjà choisi."""
        if str(chemin) == self.chemin() or self._projet_de(str(chemin)) is None:
            return
        self._selectionner(str(chemin))
        self.selection_changee.emit()

    def _projet_de(self, chemin: str | None) -> Projet | None:
        """Projet désigné par ce chemin, ou contenant cette étude."""
        for projet in self._projets:
            if str(projet.chemin) == chemin or any(str(e.chemin) == chemin for e in projet.etudes):
                return projet
        return None

    def _selectionner(self, chemin: str | None) -> None:
        """Place les deux listes sur un chemin, sans signal."""
        projet = self._projet_de(chemin)
        with QSignalBlocker(self.liste_projets):
            self.liste_projets.setCurrentItem(
                self._element(self.liste_projets, str(projet.chemin)) if projet else None)
        self._afficher_etudes(projet, chemin)

    @staticmethod
    def _element(liste: QListWidget, chemin: str) -> QListWidgetItem | None:
        for i in range(liste.count()):
            if liste.item(i).data(ROLE_CHEMIN) == chemin:
                return liste.item(i)
        return None

    def _projet_change(self, element, _ancien) -> None:
        # Le filtre des études visait l'ancien projet.
        with QSignalBlocker(self.filtre_etudes):
            self.filtre_etudes.clear()
        self._afficher_etudes(self._projet_de(element.data(ROLE_CHEMIN)) if element else None)
        self.selection_changee.emit()

    def _projet_clique(self, _element) -> None:
        """Clic sur le projet déjà choisi : revenir de l'étude au projet. Après
        un changement de projet, aucune étude n'est choisie : sans effet."""
        if self.liste_etudes.currentItem() is not None:
            self.liste_etudes.setCurrentItem(None)

    # --- contenu ----------------------------------------------------------------

    def remplir(self, projets: list[Projet], selection=None) -> None:
        """Reconstruit les deux colonnes après un scan, sans signal (LE2).

        Une étude disparue du disque ramène à son projet, s'il existe encore.
        """
        ancien = self._chemin_de(self.liste_projets)
        self._projets = projets
        with QSignalBlocker(self.liste_projets):
            self.liste_projets.clear()
            for projet in projets:
                element = QListWidgetItem(projet.nom)
                element.setData(ROLE_CHEMIN, str(projet.chemin))
                element.setData(ROLE_NOMS, [e.nom.lower() for e in projet.etudes])
                anciennete = format_anciennete(projet.horodatage)
                element.setData(ROLE_DROITE, " · ".join(
                    t for t in (str(len(projet.etudes)), anciennete) if t))
                element.setToolTip(tr("{chemin}\n{n} étude(s)").format(
                    chemin=projet.chemin, n=len(projet.etudes)))
                self.liste_projets.addItem(element)
        chemin = str(selection) if selection is not None else None
        self._selectionner(chemin if self._projet_de(chemin) else ancien)

    def _afficher_etudes(self, projet: Projet | None, selection: str | None = None) -> None:
        """Construit la colonne Études d'un projet (LE3), sans signal."""
        self.titre_etudes.setText(projet.nom if projet else tr("Études"))
        self.titre_etudes.setToolTip(str(projet.chemin) if projet else "")
        with QSignalBlocker(self.liste_etudes):
            self.liste_etudes.clear()
            lignes = [(e, self._donnees(e)) for e in projet.etudes] if projet else []
            tri = self.choix_tri.currentData()
            if tri == "nom":
                lignes.sort(key=lambda l: l[0].nom.lower())
            elif tri == "etat":
                # Tri stable : les plus récentes d'abord dans un même état.
                lignes.sort(key=lambda l: RANG_ETAT[STATUT_EN_COURS if l[1][2] else l[1][0].etat])
            for etude, donnees in lignes:
                element = QListWidgetItem(etude.nom)
                element.setData(ROLE_CHEMIN, str(etude.chemin))
                self._poser_donnees(element, etude, donnees)
                self.liste_etudes.addItem(element)
                if str(etude.chemin) == selection:
                    self.liste_etudes.setCurrentItem(element)
        for widget in (self.filtre_etudes, self.choix_tri):
            widget.setEnabled(projet is not None)
        self._filtrer()

    @staticmethod
    def _poser_donnees(element: QListWidgetItem, etude: Etude, donnees) -> None:
        """Pose sur une ligne ce que DelegueListe dessine, et le détail au survol."""
        resume, ligne2, occupee = donnees
        element.setData(ROLE_RESUME, resume)
        element.setData(ROLE_LIGNE2, ligne2)
        element.setData(ROLE_EN_COURS, occupee)
        element.setToolTip("\n".join(t for t in (
            etude.nom, libelle_resume(resume), ligne2,
            tr("{nombre_fichiers} fichier(s), {taille}").format(
                nombre_fichiers=etude.nombre_fichiers, taille=format_taille(etude.taille)),
            format_anciennete(etude.horodatage), str(etude.chemin)) if t))

    def actualiser(self, chemin_etude) -> None:
        """Met à jour la ligne d'une étude après un changement d'état, sans
        rescanner ni la déplacer. Sans effet si son projet n'est pas affiché."""
        element = self._element(self.liste_etudes, str(chemin_etude))
        projet = self._projet_de(str(chemin_etude))
        if element is None or projet is None:
            return
        etude = next(e for e in projet.etudes if str(e.chemin) == str(chemin_etude))
        self._poser_donnees(element, etude, self._donnees(etude))

    def barres(self) -> tuple:
        """Ascenseurs des deux colonnes, à replacer après un scan (G38 e)."""
        return self.liste_projets.verticalScrollBar(), self.liste_etudes.verticalScrollBar()

    # --- tri et filtres (LE4) -----------------------------------------------------

    def _tri_choisi(self, _index: int) -> None:
        self._afficher_etudes(self._projet_de(self._chemin_de(self.liste_projets)),
                              self._chemin_de(self.liste_etudes))
        self.tri_change.emit(self.choix_tri.currentData())

    def _filtrer(self, *_args) -> None:
        """Applique les deux filtres et met à jour compteur et messages."""
        motif = self.filtre_projets.text().strip().lower()
        visibles = 0
        for i in range(self.liste_projets.count()):
            element = self.liste_projets.item(i)
            visible = motif in element.text().lower() or any(
                motif in nom for nom in element.data(ROLE_NOMS))
            element.setHidden(not visible)
            visibles += visible
        self._message(self.vide_projets, bool(self.liste_projets.count()) and not visibles,
                      tr("Aucun projet ni étude ne correspond."))

        projet = self.liste_projets.currentItem()
        # Le nom du projet correspond : toutes ses études sont concernées.
        motif_projet = "" if projet is None or motif in projet.text().lower() else motif
        motif_etude = self.filtre_etudes.text().strip().lower()
        total, visibles = self.liste_etudes.count(), 0
        for i in range(total):
            element = self.liste_etudes.item(i)
            nom = element.text().lower()
            visible = motif_projet in nom and motif_etude in nom
            element.setHidden(not visible)
            visibles += visible
        if projet is None:
            self.compteur.clear()
        elif visibles < total:
            self.compteur.setText(tr("{n} sur {total}").format(n=visibles, total=total))
        else:
            self.compteur.setText(trn("{n} étude", "{n} études", total).format(n=total))
        if projet is None:
            message = tr("Choisissez un projet pour voir ses études.")
        elif not total:
            message = tr("Aucune étude dans ce projet.")
        else:
            message = tr("Aucune étude ne correspond au filtre.")
        self._message(self.vide_etudes, not visibles, message)

    @staticmethod
    def _message(etiquette: QLabel, montrer: bool, texte: str) -> None:
        etiquette.setText(texte)
        etiquette.setVisible(montrer)
