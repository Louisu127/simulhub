# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_etabli.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17 : refonte de l'interface, lot RF2 — établi commun
          des pages d'analyse)
================================================================================

ROLE DU MODULE
--------------
Briques communes de l'« établi » des pages d'ANALYSE (Vue 3D des résultats
maintenant, Courbes au lot RF3), d'après la maquette resultats_harmonises
(refonte_interface/ dans les fichiers du projet) :

    +------------------+---------------------------+--------------------+
    | ArbreEtabli      |  vue (3D ou graphe)        | PanneauReglages    |
    |  ▾ Pièces     3  |                            |  Affichage | ...   |
    |  ▾ Sondes     1  |                            |  ▾ ÉCHELLE ...     |
    |  ▾ Courbes    2  |                            |  ▸ TEMPS AFFICHÉ   |
    +------------------+---------------------------+--------------------+

- `ArbreEtabli` : arbre à gauche, en GROUPES (titre, nombre à droite). Les
  lignes d'un groupe portent une clé (donnée de l'élément) que la page lit.
- `SectionRepliable` : un titre cliquable (▾ / ▸) et un formulaire dessous.
- `PanneauReglages` : onglets à droite, chacun une colonne de sections
  repliables qui défile seule quand la fenêtre est basse.

La page Modèle (modélisation) N'UTILISE PAS cet établi : Louis ne veut pas
qu'elle soit présentée comme une page d'analyse (2026-12-17). Elle pourra en
reprendre une brique plus tard, sans en prendre l'agencement.

PLACE DANS L'ARCHITECTURE
-------------------------
    bureau/hub_etabli.py     CE MODULE : briques sans logique de calcul
    bureau/hub_gui_vue3d.py  onglet des résultats, bâti avec ces briques (U23)
    bureau/hub_theme.py      rôles « section_titre », « arbre_etabli »

INVARIANTS
----------
ET1 Aucune logique métier ni lecture de fichier (G1) : ces widgets rangent ce
    que la page leur donne et lui rendent les gestes (signaux).
ET2 Aucune couleur ici (H1 de hub_theme) : des rôles seulement. Les
    pastilles de couleur de l'arbre sont des DONNÉES de la vue (couleur
    d'une pièce, d'une courbe), fournies par la page.
ET3 Une section repliée garde ses réglages et ses widgets : replier ne
    détruit rien et ne change aucune valeur.
ET4 Les noms des groupes sont des CLÉS stables (« pieces », « sondes »…) ;
    le titre affiché est traduit et peut changer.
================================================================================
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QFormLayout, QHeaderView, QScrollArea, QTabWidget, QToolButton, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget,
)

__version__ = "1.0"

# Donnée des éléments de l'arbre : (clé du groupe, clé de la ligne).
ROLE_CLE = Qt.UserRole + 1


def pastille(couleur: tuple[float, float, float] | str) -> QIcon:
    """Petit carré de couleur pour une ligne de l'arbre (ET2 : une donnée).

    Args:
        couleur : (r, g, b) entre 0 et 1, ou « #rrggbb ».
    """
    image = QPixmap(10, 10)
    if isinstance(couleur, str):
        image.fill(QColor(couleur))
    else:
        image.fill(QColor.fromRgbF(*couleur))
    return QIcon(image)


# =============================================================================
# Arbre de gauche
# =============================================================================

class ArbreEtabli(QTreeWidget):
    """Arbre en groupes : une ligne de titre par groupe, ses lignes dessous.

    Colonne 0 : nom ; colonne 1 : nombre (titres de groupe seulement).
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setColumnCount(2)
        self.setHeaderHidden(True)
        self.setProperty("role", "arbre_etabli")
        self.setUniformRowHeights(True)
        entete = self.header()
        entete.setStretchLastSection(False)
        entete.setSectionResizeMode(0, QHeaderView.Stretch)
        entete.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self._groupes: dict[str, QTreeWidgetItem] = {}

    def ajouter_groupe(self, cle: str, titre: str, deplie: bool = True) -> QTreeWidgetItem:
        """Crée le groupe `cle` (ET4) s'il n'existe pas ; rend sa ligne."""
        if cle in self._groupes:
            return self._groupes[cle]
        element = QTreeWidgetItem([titre, "0"])
        element.setData(0, ROLE_CLE, (cle, None))
        element.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
        police = element.font(0)
        police.setBold(True)
        element.setFont(0, police)
        # Un titre de groupe ne se sélectionne pas : il ne fait que replier.
        element.setFlags(Qt.ItemIsEnabled)
        self.addTopLevelItem(element)
        element.setExpanded(deplie)
        self._groupes[cle] = element
        return element

    def groupe(self, cle: str) -> QTreeWidgetItem:
        return self._groupes[cle]

    def vider_groupe(self, cle: str) -> None:
        groupe = self._groupes[cle]
        groupe.takeChildren()
        groupe.setText(1, "0")

    def ajouter_ligne(self, cle_groupe: str, texte: str, cle: object,
                      couleur=None, cochee: bool | None = None,
                      aide: str = "") -> QTreeWidgetItem:
        """Ajoute une ligne au groupe et met son nombre à jour.

        Args:
            cle      : ce que la page retrouvera (nom de pièce, rang…).
            couleur  : pastille (ET2), ou None.
            cochee   : None = pas de case ; True / False = case cochée ou non.
        """
        groupe = self._groupes[cle_groupe]
        element = QTreeWidgetItem([texte, ""])
        element.setData(0, ROLE_CLE, (cle_groupe, cle))
        if couleur is not None:
            element.setIcon(0, pastille(couleur))
        if cochee is not None:
            element.setFlags(element.flags() | Qt.ItemIsUserCheckable)
            element.setCheckState(0, Qt.Checked if cochee else Qt.Unchecked)
        if aide:
            element.setToolTip(0, aide)
        groupe.addChild(element)
        groupe.setText(1, str(groupe.childCount()))
        return element

    def lignes(self, cle_groupe: str) -> list[QTreeWidgetItem]:
        groupe = self._groupes[cle_groupe]
        return [groupe.child(i) for i in range(groupe.childCount())]

    @staticmethod
    def cle_de(element: QTreeWidgetItem | None) -> tuple[str, object] | tuple[None, None]:
        """(clé du groupe, clé de la ligne) ; (None, None) hors de l'arbre."""
        if element is None:
            return None, None
        return element.data(0, ROLE_CLE) or (None, None)


# =============================================================================
# Réglages de droite
# =============================================================================

class SectionRepliable(QWidget):
    """Titre cliquable et formulaire dessous (ET3 : replier ne détruit rien)."""

    repliee_changee = Signal(bool)

    def __init__(self, titre: str, repliee: bool = False,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(0, 0, 0, 0)
        colonne.setSpacing(2)
        self.bouton = QToolButton()
        self.bouton.setText(titre.upper())
        self.bouton.setProperty("role", "section_titre")
        self.bouton.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.bouton.setCheckable(True)
        self.bouton.setChecked(not repliee)
        self.bouton.toggled.connect(self._basculer)
        colonne.addWidget(self.bouton)
        self.contenu = QWidget()
        self.formulaire = QFormLayout(self.contenu)
        self.formulaire.setContentsMargins(4, 0, 0, 6)
        colonne.addWidget(self.contenu)
        self._basculer(not repliee)

    def _basculer(self, ouverte: bool) -> None:
        self.bouton.setArrowType(Qt.DownArrow if ouverte else Qt.RightArrow)
        self.contenu.setVisible(ouverte)
        self.repliee_changee.emit(not ouverte)

    def replier(self, repliee: bool = True) -> None:
        self.bouton.setChecked(not repliee)

    def est_repliee(self) -> bool:
        return not self.bouton.isChecked()


class PanneauReglages(QTabWidget):
    """Onglets de réglages, chacun une colonne de sections repliables."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setDocumentMode(True)
        self.sections: dict[str, SectionRepliable] = {}
        self._colonnes: dict[str, QVBoxLayout] = {}

    def onglet(self, titre: str) -> str:
        """Ajoute un onglet qui défile seul ; rend son titre (sa clé)."""
        contenu = QWidget()
        colonne = QVBoxLayout(contenu)
        colonne.setContentsMargins(6, 6, 8, 8)
        colonne.setSpacing(4)
        colonne.addStretch(1)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setFrameShape(QScrollArea.NoFrame)
        defilement.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        defilement.setWidget(contenu)
        self.addTab(defilement, titre)
        self._colonnes[titre] = colonne
        return titre

    def section(self, onglet: str, cle: str, titre: str, repliee: bool = False) -> QFormLayout:
        """Ajoute une section à un onglet ; rend son formulaire.

        `cle` (ET4) permet à la page de la retrouver (self.sections[cle]).
        """
        colonne = self._colonnes[onglet]
        section = SectionRepliable(titre, repliee)
        colonne.insertWidget(colonne.count() - 1, section)   # avant l'espace final
        self.sections[cle] = section
        return section.formulaire

    def montrer_section(self, onglet: str, cle: str) -> None:
        """Affiche l'onglet et déplie la section (clic dans l'arbre)."""
        for index in range(self.count()):
            if self.tabText(index) == onglet:
                self.setCurrentIndex(index)
        section = self.sections.get(cle)
        if section is not None:
            section.replier(False)
