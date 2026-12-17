# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_contexte.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17 : refonte de l'interface, lot RF1 — barre d'étude
          et onglets rangés par étude)
================================================================================

ROLE DU MODULE
--------------
Ce qui donne à chaque page de travail (Modèle, Calculs, Courbes, Vue 3D) le
CONTEXTE de l'étude sélectionnée, sans repasser par la page Études :

    +---------------------------------------------------------------------+
    | Projet › Étude ▾    Prochaine : Calcul    [bille_0000.rad] [+2 ▾]    |
    +---------------------------------------------------------------------+
    |                       page du rail (pile)                           |

1. `BarreEtude` : la barre posée au-dessus des pages (G35 de hub_gui).
   - « Projet › Étude ▾ » : un menu des études du même projet ; en choisir
     une la sélectionne dans la liste de la page Études.
   - la ligne de suivi de l'étude (« Prochaine : … », « … en cours »), la
     même que dans la liste des études ;
   - les fichiers de l'étude UTILES À LA PAGE : ceux dont l'étape porte
     `page = <nom de page>` dans hub_config.ini (I24 du cœur). Un clic les
     ouvre dans la page. Page Calculs : un bouton vers le traitement de
     l'étude, s'il y en a un.
2. `MemoireOnglets` et `etude_contenant` : ranger par étude les sous-onglets
   des pages Modèle et Vue 3D, pour les fermer quand on change d'étude et les
   rouvrir quand on y revient (demande de Louis, 2026-12-17).

PLACE DANS L'ARCHITECTURE
-------------------------
    coeur/hub_core.py          clé `page` des étapes, fichiers_pour_page (I24)
    bureau/hub_gui_contexte.py CE MODULE : barre d'étude, mémoire des onglets
    bureau/hub_gui_vue3d.py    pages à onglets (U22 : fermer, rouvrir)
    bureau/hub_gui.py          fenêtre : place la barre, change d'étude (G35)

INVARIANTS
----------
CX1 La barre n'a AUCUNE logique métier (G1) : hub_gui lui donne tout prêt
    (projet, étude, ligne de suivi, fichiers). Elle émet des signaux et ne
    connaît ni la configuration ni les pages.
CX2 Quels fichiers vont dans quelle page n'est écrit QUE dans hub_config.ini
    (clé `page`, I24). Ce module n'a aucune liste d'extensions.
CX3 Mémoire des onglets en MÉMOIRE SEULEMENT, le temps de la session : rien
    n'est écrit dans l'étude ni dans les préférences (l'outil est en lecture
    seule sur les dossiers d'études). Quitter SimulHub l'oublie.
CX4 Un onglet appartient à l'étude dont le dossier CONTIENT son fichier
    (`etude_contenant`). Un fichier hors de toute étude connue n'appartient à
    personne : son onglet reste ouvert quel que soit l'étude choisie.
CX5 Au retour sur une étude, seuls les fichiers qui EXISTENT encore sont
    rouverts : un fichier effacé entre-temps est oublié sans message.
CX6 La barre n'affiche qu'un nombre borné de boutons de fichiers
    (FICHIERS_VISIBLES) ; le reste est dans un menu « +n ». Une étude avec
    300 animations ne doit pas élargir la fenêtre.

LIMITES CONNUES
---------------
1. Rouvrir un onglet relit le fichier : les réglages de la vue (pas de temps,
   champ, caméra) sont perdus. Les garder demanderait de les sauver dans
   chaque onglet ; à voir si Louis en a besoin.
2. Le menu « Projet › Étude ▾ » ne propose que les études du projet courant.
   Pour un autre projet : page Études (Ctrl+1).
================================================================================
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QToolButton, QWidget

from bureau import hub_theme
from coeur.hub_langue import tr

__version__ = "1.0"

# CX6 : au-delà, les fichiers passent dans un menu.
FICHIERS_VISIBLES = 4


# =============================================================================
# Onglets rangés par étude (sans Qt)
# =============================================================================

def _est_sous(chemin: Path, dossier: Path) -> bool:
    """Vrai si `chemin` est dans `dossier` (à n'importe quelle profondeur)."""
    try:
        Path(chemin).resolve().relative_to(Path(dossier).resolve())
        return True
    except ValueError:
        return False


def etude_contenant(chemin: Path, etudes) -> object | None:
    """L'étude dont le dossier contient ce fichier (CX4), ou None.

    Args:
        chemin : fichier ouvert dans un onglet.
        etudes : les études connues (objets portant un attribut `chemin`).

    Si deux dossiers se contiennent (cas qui ne devrait pas exister, I3 du
    cœur), le plus profond gagne.
    """
    candidates = [e for e in etudes if _est_sous(chemin, e.chemin)]
    if not candidates:
        return None
    return max(candidates, key=lambda e: len(Path(e.chemin).resolve().parts))


@dataclass
class OngletsRetenus:
    """Onglets d'une étude fermés en la quittant : fichiers dans l'ordre des
    onglets, et celui qui était affiché (ou None)."""

    chemins: list[Path] = field(default_factory=list)
    courant: Path | None = None


class MemoireOnglets:
    """Onglets fermés en quittant une étude, pour les rouvrir au retour (CX3).

    Une mémoire par page (Modèle, Vue 3D) : chacune range ses fichiers par
    clé d'étude (le chemin de son dossier, en texte).
    """

    def __init__(self) -> None:
        self._par_etude: dict[str, OngletsRetenus] = {}

    def retenir(self, cle: str, chemins: list[Path], courant: Path | None = None) -> None:
        """Ajoute des onglets fermés à ceux déjà retenus pour cette étude.

        Un fichier déjà retenu n'est pas doublé. `courant` remplace le
        courant précédent seulement s'il est donné.
        """
        if not chemins:
            return
        retenus = self._par_etude.setdefault(cle, OngletsRetenus())
        deja = {str(c) for c in retenus.chemins}
        for chemin in chemins:
            if str(chemin) not in deja:
                retenus.chemins.append(Path(chemin))
                deja.add(str(chemin))
        if courant is not None:
            retenus.courant = Path(courant)

    def reprendre(self, cle: str) -> OngletsRetenus:
        """Rend (et oublie) les onglets retenus d'une étude ; seuls ceux dont
        le fichier existe encore sont rendus (CX5)."""
        retenus = self._par_etude.pop(cle, OngletsRetenus())
        existants = [c for c in retenus.chemins if c.is_file()]
        courant = retenus.courant if retenus.courant in existants else None
        return OngletsRetenus(existants, courant)

    def cles(self) -> list[str]:
        """Études qui ont des onglets en attente (pour les tests)."""
        return list(self._par_etude)


# =============================================================================
# Barre d'étude
# =============================================================================

class BarreEtude(QWidget):
    """Barre « Projet › Étude ▾ · suivi · fichiers » au-dessus des pages (CX1).

    Signaux :
        etude_choisie(str)  : chemin d'une étude choisie dans le menu ;
        fichier_choisi(str) : chemin d'un fichier à ouvrir dans la page ;
        traitement_choisi() : « Voir le traitement » (page Calculs).
    """

    etude_choisie = Signal(str)
    fichier_choisi = Signal(str)
    traitement_choisi = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setProperty("role", "barre_etude")
        self.setAttribute(Qt.WA_StyledBackground, True)
        rangee = QHBoxLayout(self)
        rangee.setContentsMargins(16, 6, 16, 6)
        rangee.setSpacing(8)

        # « Projet › Étude ▾ » : le menu est reconstruit à chaque affichage.
        self.bouton_etude = QToolButton()
        self.bouton_etude.setProperty("role", "barre_etude_titre")
        self.bouton_etude.setPopupMode(QToolButton.InstantPopup)
        self.bouton_etude.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        hub_theme.poser_icone(self.bouton_etude, "dossier")
        self.menu_etudes = QMenu(self.bouton_etude)
        self.bouton_etude.setMenu(self.menu_etudes)
        rangee.addWidget(self.bouton_etude)

        self.suivi = QLabel()
        self.suivi.setProperty("role", "secondaire")
        rangee.addWidget(self.suivi)
        rangee.addSpacing(12)

        # Boutons de fichiers (CX6) : recréés à chaque affichage.
        self.zone_fichiers = QHBoxLayout()
        self.zone_fichiers.setSpacing(6)
        rangee.addLayout(self.zone_fichiers)
        rangee.addStretch(1)
        self.boutons_fichiers: list[QToolButton] = []

    # --- affichage -------------------------------------------------------------

    def afficher(self, projet: str, etude: str, suivi: str,
                 etudes_du_projet: list[tuple[str, str]],
                 fichiers: list[tuple[str, str]],
                 traitement: str = "") -> None:
        """Remplit la barre (CX1 : tout arrive prêt).

        Args:
            projet, etude    : noms affichés ; `etude` vide = aucune étude.
            suivi            : ligne de suivi de l'étude (vide si aucune).
            etudes_du_projet : (nom, chemin) des études du menu.
            fichiers         : (texte du bouton, chemin) à proposer.
            traitement       : libellé du traitement de l'étude (page
                               Calculs), vide s'il n'y en a pas.
        """
        if etude:
            self.bouton_etude.setText(tr("{projet} › {etude}").format(projet=projet, etude=etude))
            self.bouton_etude.setToolTip(tr("Changer d'étude dans le même projet. Autre projet : "
                                            "page Études (Ctrl+1)."))
        else:
            self.bouton_etude.setText(tr("Aucune étude sélectionnée"))
            self.bouton_etude.setToolTip(tr("Choisissez une étude dans la page Études (Ctrl+1)."))
        self.menu_etudes.clear()
        for nom, chemin in etudes_du_projet:
            action = self.menu_etudes.addAction(nom)
            action.setCheckable(True)
            action.setChecked(nom == etude)
            action.triggered.connect(lambda _c=False, c=chemin: self.etude_choisie.emit(c))
        self.bouton_etude.setEnabled(bool(etudes_du_projet))
        self.suivi.setText(suivi)
        self.suivi.setVisible(bool(suivi))
        self._poser_fichiers(fichiers, traitement)

    def _poser_fichiers(self, fichiers: list[tuple[str, str]], traitement: str) -> None:
        """Boutons des fichiers de la page, les suivants dans un menu (CX6)."""
        for bouton in self.boutons_fichiers:
            # Masqué tout de suite : deleteLater n'agit qu'au retour dans la
            # boucle d'événements, et l'ancien bouton resterait visible.
            bouton.hide()
            self.zone_fichiers.removeWidget(bouton)
            bouton.deleteLater()
        self.boutons_fichiers = []
        if traitement:
            bouton = QToolButton()
            bouton.setText(tr("Voir : {traitement}").format(traitement=traitement))
            bouton.setToolTip(tr("Afficher la sortie du traitement de cette étude."))
            hub_theme.poser_icone(bouton, "calculs")
            bouton.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            bouton.clicked.connect(lambda _c=False: self.traitement_choisi.emit())
            self._ajouter(bouton)
        visibles, reste = fichiers[:FICHIERS_VISIBLES], fichiers[FICHIERS_VISIBLES:]
        for texte, chemin in visibles:
            bouton = QToolButton()
            bouton.setText(texte)
            bouton.setToolTip(tr("Ouvrir {chemin} dans cette page.").format(chemin=chemin))
            bouton.clicked.connect(lambda _c=False, c=chemin: self.fichier_choisi.emit(c))
            self._ajouter(bouton)
        if reste:
            bouton = QToolButton()
            bouton.setText(tr("+{n}").format(n=len(reste)))
            bouton.setToolTip(tr("Autres fichiers de l'étude pour cette page."))
            bouton.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(bouton)
            for texte, chemin in reste:
                action = menu.addAction(texte)
                action.triggered.connect(lambda _c=False, c=chemin: self.fichier_choisi.emit(c))
            bouton.setMenu(menu)
            self._ajouter(bouton)

    def _ajouter(self, bouton: QToolButton) -> None:
        bouton.setProperty("role", "barre_etude_fichier")
        self.zone_fichiers.addWidget(bouton)
        self.boutons_fichiers.append(bouton)

    def textes_fichiers(self) -> list[str]:
        """Textes des boutons de fichiers, dans l'ordre (pour les tests)."""
        return [b.text() for b in self.boutons_fichiers]
