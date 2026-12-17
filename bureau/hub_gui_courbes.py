# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_courbes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 2.0 (2026-12-17 : refonte RF3 — l'assistant dans l'établi commun
          des pages d'analyse (W18) : arbre à gauche, graphe et tableaux au
          centre, mise en forme et export en sections repliables à droite) ;
          1.10 (2026-12-16 : « N° de ligne » traduit à l'affichage) ; 1.9 (2026-12-16 : interface traduisible (G29 de hub_gui) ; libellés des listes marqués) ; 1.8 (2026-12-14 : rangé dans bureau/, imports « from coeur import … ») ; avant : 1.7
================================================================================

ROLE DU MODULE
--------------
Fenêtre de l'ASSISTANT DE COURBES : choisir des fichiers sources (.csv, .xlsx),
définir des courbes (une colonne X et une colonne Y d'une source, par courbe),
les filtrer et les mettre à l'échelle, régler la mise en forme, puis exporter.

Agencement depuis la VERSION 2.0 (refonte RF3, établi commun, W18) :

    +----------------------------------------------------------------------+
    | barre : Nouveau, Ouvrir, Enregistrer, …, Recharger, Figer le zoom    |
    +-------------+-----------------------------------+--------------------+
    | TRACÉ       | [Graphe 1][Spectre] Nouveau  −    | Mise en forme |    |
    | ▾ Sources   |  barre matplotlib, graphique       | Export        |    |
    | ▾ Graphes   +-----------------------------------+  ▾ GRAPHE       |
    | ▾ Courbes   | [Sources] [Courbes] : tableaux    |  ▾ AXE X …      |
    +-------------+-----------------------------------+--------------------+
    | messages : ce qui n'a pas pu être tracé, et pourquoi (W4)            |
    +----------------------------------------------------------------------+

Barre du haut : Nouveau, Ouvrir un modèle, Enregistrer, Enregistrer sous,
Recharger, Figer le zoom, Préférences, À propos (méthodes de calcul). Les
exports (image, CSV, export autonome) sont dans l'onglet « Export » à droite,
avec leurs réglages ; leurs raccourcis ne changent pas.

VERSION 1.7 (2026-12-14) : le dessin (dessiner, rendre_image, grilles des axes
secondaires, chemin_par_graphe) est SORTI tel quel dans hub_courbes_rendu.py,
sans Qt, pour que la page Courbes du serveur dessine exactement comme ici. Les
noms restent importables depuis ce module. Aucun changement de comportement.

VERSION 1.4 : plusieurs graphes par modèle (onglets au-dessus du tracé), une
colonne « Graphe » dans le tableau des courbes, la nature « spectre » (FFT),
la description du filtre CFC sous la classe choisie, et la fenêtre
« À propos » qui décrit toutes les méthodes de calcul.

VERSION 1.1 : le tableau des courbes ne garde que ce qui se règle d'un coup
d'œil (tracer, libellé, couleur, trait, épaisseur). La DEFINITION d'une courbe
(colonnes d'un fichier, opération entre deux courbes, courbe croisée) et son
TRAITEMENT (dérivée, intégrale, CFC, moyenne glissante, remise à zéro, valeur
absolue, facteurs) se règlent dans deux boîtes de dialogue, ouvertes par les
boutons de leur colonne, qui affichent un résumé.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_courbes.py       lecture, résolution des colonnes, filtres, formats
    hub_actions.py       toutes les écritures (A2, A9)
          |
    hub_courbes_rendu.py dessin matplotlib, sans Qt (depuis 1.7)
          |
    hub_gui_courbes.py   CE MODULE : affichage et enchaînement
          |
    hub_gui.py           ouvre cette fenêtre (menu Outils, menu contextuel des
                         fichiers). Import PARESSEUX : SimulHub doit démarrer
                         même si matplotlib n'est pas installé.

Le module se lance aussi seul :  pythonw.exe hub_gui_courbes.py [fichiers…]
Un argument « .courbes.json » est ouvert comme modèle, les autres comme sources.

INVARIANTS DE L'ASSISTANT
-------------------------
  W1  Aucune écriture directe sur le disque : images, CSV, modèles et exports
      passent par hub_actions. Images, CSV et exports autonomes ne remplacent
      jamais un fichier (A2) ; un modèle n'est réécrit que s'il est reconnu
      comme tel par son contenu (A9). Aucune lecture directe non plus : les
      fichiers sont lus par hub_courbes.
  W2  Aucune logique métier ici : lecture, détection, résolution des colonnes
      (T4), filtres (T6) et format des modèles sont dans hub_courbes.
  W3  La lecture des sources se fait dans un fil séparé (un CSV de moteur peut
      peser des centaines de Mo). Chaque lecture porte un jeton : le résultat
      d'une lecture devenue périmée (source modifiée ou relue entre-temps) est
      ignoré, jamais appliqué.
  W4  Toute courbe absente du graphe a une raison ECRITE dans la zone de
      messages, ainsi que chaque avertissement de lecture (lignes écartées,
      détection incertaine, colonne déplacée, rééchantillonnage). Rien
      n'échoue en silence.
  W5  (RÉÉCRIT EN 1.6) Deux façons de vivre :
      - DANS SIMULHUB : un sous-onglet de la page Courbes (un par modèle).
        hub_gui crée l'assistant puis appelle `integrer()` : il devient un
        widget enfant (plus de fenêtre propre), ses raccourcis ne valent que
        dans son onglet (sinon Ctrl+S de deux onglets se disputeraient la même
        touche, même page Études affichée), et le titre de l'onglet vient de
        `titre_court()`. Il est masqué avec SimulHub en mode réduit.
      - SEUL (`principal`, lancement hors de SimulHub) : une fenêtre sans
        parent, comme avant.
      Dans les deux cas, la fermeture passe par closeEvent (proposition
      d'enregistrer, attente des lectures en cours), et `fermee` prévient le
      propriétaire.
  W6  Le zoom de la barre matplotlib ne modifie pas le modèle. Seule l'action
      « Figer le zoom » recopie les limites affichées dans les axes du modèle.
  W7  L'image exportée est rendue sur une figure SEPAREE, à la taille et à la
      résolution du modèle (cm, dpi), et non capturée à l'écran : deux exports
      du même modèle donnent la même image, quelle que soit la fenêtre.
  W9  (VERSION 1.1) La méthode de dérivée PROPOSEE à la création d'une courbe
      vient de la préférence « courbes_methode_derivee », lue et écrite par
      hub_reglages (R9 : l'assistant et la fenêtre principale ne s'effacent
      pas leurs réglages). La méthode est ensuite enregistrée dans la courbe
      et modifiable dans sa boîte de traitement (T11).
  W10 (VERSION 1.1) La boîte de définition ne propose comme courbes A et B ni
      la courbe elle-même ni celles qui en dépendent : une référence
      circulaire ne peut pas se construire depuis l'interface (elle reste
      détectée au calcul pour un modèle écrit à la main, T10). Retirer une
      courbe dont d'autres dépendent demande confirmation et retire aussi
      celles-ci.
  W11 (VERSION 1.2) Plusieurs axes Y (T12) : un axe matplotlib par axe Y
      utilisé, un SEUL cycle de couleurs pour toutes les courbes (sinon la
      première courbe de chaque axe serait bleue), et un axe qui ne porte
      qu'une courbe prend sa couleur. « Figer le zoom » recopie les limites
      de CHAQUE axe Y dessiné.
  W12 (VERSION 1.2) Une légende hors du cadre (T13) est posée sur la figure
      par la mise en page « constrained », qui lui réserve la place : à
      l'écran comme à l'export (W7), elle ne recouvre pas le tracé. Cela
      demande matplotlib 3.7 ou plus récent. Si la figure est trop petite
      pour ses axes et sa légende, matplotlib renonce à la mise en page : à
      l'export, c'est une erreur explicite (image refusée) ; à l'écran, le
      tracé reste visible mais la légende peut le recouvrir jusqu'à ce que
      la fenêtre soit agrandie.
  W13 (VERSION 1.3) Grille des axes Y supplémentaires (T14). Pour qu'un axe
      aligné reste aligné quelle que soit la taille de la figure, y1 reçoit
      alors un nombre FIXE de graduations (MaxNLocator à 6 intervalles au
      plus) : avec le réglage automatique de matplotlib, ce nombre dépend de
      la hauteur en pixels, donc changerait entre l'écran et l'export. Les
      graduations de l'axe aligné sont posées explicitement (FixedLocator).
      Le zoom de la barre d'outils ne réaligne rien (W6) ; « Figer le zoom »
      ne fige pas les bornes d'un axe aligné, qui se déduisent de y1 (les
      figer le ferait passer en pointillés, T14).
  W14 (VERSION 1.4) Plusieurs graphes (T15). Les onglets au-dessus du tracé
      choisissent le graphe ACTIF : c'est lui que dessinent le canevas,
      « Figer le zoom » et l'onglet « Mise en forme ». Le tableau des courbes
      montre TOUTES les courbes (les références entre graphes restent
      visibles) ; celles d'un autre graphe sont écrites en gris. Changer
      d'onglet n'est pas une modification du modèle. Un export d'image ou de
      CSV porte sur le graphe affiché, ou sur tous : un fichier par graphe,
      « <nom>_<graphe>.png ». Avant d'écrire, tous les noms sont vérifiés :
      si l'un existe déjà, RIEN n'est écrit (pas d'export à moitié fait).
  W17 (VERSION 1.5) Apparence par hub_theme : aucune couleur d'interface
      ici (H1). Le tracé À L'ECRAN suit le thème (fond sombre en thème
      sombre, par `hub_theme.parametres_matplotlib`) et se redessine quand le
      thème change. L'image EXPORTEE ne le suit jamais (H3) : `rendre_image`
      dessine sur sa propre figure, hors de tout réglage de thème, donc avec
      les réglages par défaut de matplotlib (fond blanc), comme avant. Lancé
      seul (depuis la phase d'exploitation), l'assistant applique lui-même la
      préférence « theme ».
      Limite : les icônes de la barre matplotlib (zoom, déplacement) sont
      adaptées au fond par matplotlib À LA CREATION de la fenêtre ; après un
      changement de thème, elles ne suivent qu'à la prochaine ouverture de
      l'assistant.
  W15 (VERSION 1.4) « Spectre (FFT)… » place la nouvelle courbe dans un
      graphe de spectres : le premier graphe qui ne contient que des
      spectres, sinon un graphe créé pour l'occasion (axe X « Fréquence
      [Hz] », à partir de 0). Annuler la boîte de définition retire la
      courbe, et le graphe s'il vient d'être créé. Dans la boîte de
      traitement d'un spectre,
      dérivée, intégrale et filtre CFC sont désactivés (T16).
  W16 (VERSION 1.4) Le filtre est nommé là où il se choisit : sous la classe
      CFC, la boîte de traitement écrit le type de filtre et sa coupure à
      −3 dB, calculée par hub_courbes.description_cfc ; le résumé du
      traitement aussi. La fenêtre « À propos » affiche
      hub_courbes.texte_methodes() : aucun texte de méthode n'est écrit ici.
  W8  Un modèle rouvert relit les sources DU MOMENT. Une source modifiée sur
      le disque pendant que l'assistant est ouvert est relue automatiquement
      (après un court délai, le temps que l'outil qui l'écrit ait fini), et
      l'étiquette d'état de la barre du haut le dit (W18). Un export autonome, lui, ne relit jamais rien.

  W18 (VERSION 2.0) Établi commun des pages d'analyse (refonte RF3, mêmes
      briques que la Vue 3D : bureau/hub_etabli). À gauche un ArbreEtabli
      « Tracé » : Sources (état de lecture au survol), Graphes (nombre de
      courbes), Courbes (case « visible », pastille de la couleur choisie,
      gris pour un autre graphe, W14). L'arbre ne décide rien : il reflète
      le modèle et renvoie les gestes aux mêmes fonctions que les tableaux
      (cocher une courbe coche sa ligne du tableau ; un clic montre la ligne
      ou le graphe). Les tableaux Sources et Courbes, trop larges pour une
      colonne, sont SOUS le graphe ; la mise en forme et les exports sont à
      droite en sections repliables. Plus de barre d'état : ses annonces
      vont dans une étiquette au bout de la barre du haut (`annoncer`).
      Les noms des widgets n'ont pas changé.

LIMITES CONNUES
---------------
  - Les courbes se tracent en lignes seulement (pas de marqueurs de points).
  - Une source modifiée pendant qu'elle est en cours de lecture peut produire
    une erreur de lecture passagère ; la relecture automatique suivante la
    corrige.
================================================================================
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

# Avant tout import de matplotlib : un WinPython complet contient parfois
# PyQt5 en plus de PySide6, et matplotlib choisirait alors PyQt5. Deux liaisons
# Qt dans le même processus font planter l'application.
os.environ.setdefault("QT_API", "pyside6")

from PySide6.QtCore import QFileSystemWatcher, QThread, QTimer, Qt, Signal  # noqa: E402
from PySide6.QtGui import QAction, QColor  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QAbstractItemView,
    QTabBar,
    QTextBrowser,
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

import matplotlib  # noqa: E402  (W17 : rc_context du tracé écran)
from matplotlib.backends.backend_qtagg import (  # noqa: E402
    FigureCanvasQTAgg,
    NavigationToolbar2QT,
)
from matplotlib.colors import is_color_like  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

import dataclasses  # noqa: E402

from coeur import hub_courbes  # noqa: E402
from bureau import hub_theme  # noqa: E402
from bureau.hub_etabli import ArbreEtabli, PanneauReglages  # noqa: E402
from coeur.hub_actions import ecrire_fichier_neuf, remplacer_modele_courbes  # noqa: E402
from coeur.hub_core import ErreurSimulHub  # noqa: E402
from coeur.hub_courbes import (  # noqa: E402
    CFC_COURANTES,
    INDICE_LIGNE,
    LIBELLES_METHODES,
    METHODES_DERIVEE,
    NATURE_COLONNES,
    NATURE_CROISEE,
    NATURE_OPERATION,
    NATURE_SPECTRE,
    NOM_LIGNE,
    OPERATION_AUCUNE,
    OPERATION_DERIVEE,
    OPERATION_INTEGRALE,
    OPERATEURS,
    SYMBOLES_OPERATEURS,
    Courbe,
    Graphe,
    Modele,
    RefColonne,
    SerieCalculee,
    Table,
    nom_affiche,
)
from coeur import hub_langue  # noqa: E402
from coeur.hub_reglages import lire_preferences  # noqa: E402

from coeur.hub_langue import marquer, tr

__version__ = "1.10"

# Fichier de configuration dont les préférences sont voisines, quand
# l'assistant est lancé seul (même dossier que ce module, comme hub_gui).
NOM_CONFIG = "hub_config.ini"

# --- Choix proposés dans les listes ----------------------------------------
# Les textes affichés sont marqués par marquer() (LG8 de hub_langue) et
# traduits à l'affichage par tr() : un tr() ici tournerait à l'import, avant
# l'installation de la langue. Les CODES (premier élément) ne changent pas.
STYLES = (("-", marquer("continu")), ("--", marquer("tirets")), (":", marquer("pointillés")),
          ("-.", marquer("mixte")))
UNITES_TEMPS = ((1.0, "s"), (1e-3, "ms"), (1e-6, "µs"))
POSITIONS_LEGENDE = (
    ("best", marquer("dans le cadre, automatique")),
    ("upper right", marquer("dans le cadre, en haut à droite")),
    ("upper left", marquer("dans le cadre, en haut à gauche")),
    ("lower right", marquer("dans le cadre, en bas à droite")),
    ("lower left", marquer("dans le cadre, en bas à gauche")),
    ("center right", marquer("dans le cadre, à droite")),
    ("center left", marquer("dans le cadre, à gauche")),
    ("upper center", marquer("dans le cadre, en haut")),
    ("lower center", marquer("dans le cadre, en bas")),
    ("dehors_dessous", marquer("hors du cadre, sous le graphe")),
    ("dehors_droite", marquer("hors du cadre, à droite")),
    ("dehors_gauche", marquer("hors du cadre, à gauche")),
)
COTES = (("gauche", marquer("à gauche")), ("droite", marquer("à droite")))
CHOIX_SEPARATEURS = ((marquer("auto"), None), ("« ; »", ";"), ("« , »", ","),
                     (marquer("tabulation"), "\t"), (marquer("espaces"), " "))
CHOIX_DECIMALES = ((marquer("auto"), None), ("« . »", "."), ("« , »", ","))
SANS_FILTRE = "—"

# Valeur de donnée d'un choix de colonne qui signifie « garder la référence
# enregistrée » : la table n'est pas chargée, ou la colonne n'y est plus.
GARDER = -2

# Colonnes du tableau des courbes (VERSION 1.1).
# « Graphe » en 1.4.
(C_VISIBLE, C_ID, C_DEFINITION, C_LIBELLE, C_GRAPHE, C_AXE, C_TRAITEMENT, C_COULEUR,
 C_STYLE, C_EPAISSEUR) = range(10)
ENTETES_COURBES = (marquer("Tracer"), marquer("Id"), marquer("Définition"), marquer("Libellé"),
                   marquer("Graphe"), marquer("Axe Y"), marquer("Traitement"),
                   marquer("Couleur"), marquer("Trait"), marquer("Épaisseur"))
# Texte des courbes d'un autre graphe que le graphe affiché (W14) : la couleur
# des textes désactivés du thème courant (W17), lue au moment de remplir le
# tableau pour suivre un changement de thème.
def gris_autre_graphe() -> str:
    """Couleur du texte des courbes d'un autre graphe (W14, W17)."""
    return hub_theme.courant().texte_desactive

# Colonnes du tableau des axes Y (onglet « Mise en forme », VERSION 1.2 ;
# « Grille » en 1.3).
A_ID, A_COTE, A_LIBELLE, A_MIN, A_MAX, A_LOG, A_GRILLE = range(7)
LIBELLES_GRILLES = (
    (hub_courbes.GRILLE_ALIGNEE, marquer("alignée sur y1")),
    (hub_courbes.GRILLE_POINTILLES, marquer("pointillés propres")),
    (hub_courbes.GRILLE_AUCUNE, marquer("aucune")),
)

LIBELLES_NATURES = (
    (NATURE_COLONNES, marquer("Colonnes d'un fichier")),
    (NATURE_OPERATION, marquer("Opération entre deux courbes (A op B)")),
    (NATURE_CROISEE, marquer("Courbe croisée : Y de B en fonction du Y de A")),
    (NATURE_SPECTRE, marquer("Spectre (FFT) d'une courbe")),
)
LIBELLES_OPERATIONS = (
    (OPERATION_AUCUNE, marquer("aucune")),
    (OPERATION_DERIVEE, marquer("dérivée par rapport à X")),
    (OPERATION_INTEGRALE, marquer("intégrale par rapport à X")),
)

# Colonnes du tableau des sources.
S_FICHIER, S_FEUILLE, S_SEPARATEUR, S_DECIMALE, S_ETAT = range(5)

# Délai avant de relire une source modifiée (W8). th_to_csv écrit son fichier
# en plusieurs fois : relire au premier signal lirait un fichier incomplet.
DELAI_RELECTURE_MS = 1500


def _nombre_saisi(texte: str) -> float:
    """Nombre saisi dans une cellule, virgule décimale acceptée.

    Raises:
        ValueError : texte vide ou non numérique.
    """
    return float(texte.strip().replace(",", "."))


def _texte_nombre(valeur: float) -> str:
    """Affichage compact d'un nombre (« 1 », « 0.001 », « 1e-06 »)."""
    return f"{valeur:g}"


# =============================================================================
# Tracé, sans Qt : déplacé dans hub_courbes_rendu en 1.7 (mêmes noms ici)
# =============================================================================

from coeur.hub_courbes_rendu import (  # noqa: E402,F401  (réexportés : tests et appelants)
    DECALAGE_AXES_Y,
    _grilles_des_axes_secondaires,
    chemin_par_graphe as _chemin_par_graphe,
    dessiner,
    rendre_image,
)


# =============================================================================
# Lecture en tâche de fond (W3)
# =============================================================================

class TacheLecture(QThread):
    """Lit une source dans un fil séparé. Aucune logique : elle appelle hub_courbes."""

    terminee = Signal(str, int, object, str)   # identifiant, jeton, table, erreur

    def __init__(self, identifiant: str, jeton: int, source) -> None:
        super().__init__()
        self.identifiant = identifiant
        self.jeton = jeton
        # Copie des réglages de lecture : la source peut changer pendant que le
        # fil travaille, et le fil ne doit lire que ce qu'on lui a confié.
        self.chemin = Path(source.chemin)
        self.feuille = source.feuille
        self.separateur = source.separateur
        self.decimale = source.decimale

    def run(self) -> None:  # exécuté dans le fil
        try:
            table = hub_courbes.lire_source(self.chemin, self.feuille,
                                            self.separateur, self.decimale)
        except ErreurSimulHub as erreur:
            self.terminee.emit(self.identifiant, self.jeton, None, str(erreur))
            return
        except Exception as erreur:  # noqa: BLE001 — un fil ne doit jamais mourir muet
            self.terminee.emit(self.identifiant, self.jeton, None,
                               tr("Erreur inattendue : {erreur}").format(erreur=erreur))
            return
        self.terminee.emit(self.identifiant, self.jeton, table, "")


# =============================================================================
# Boîtes de dialogue (VERSION 1.1)
# =============================================================================

def remplir_choix_colonne(liste: QComboBox, table: Table | None, ref: RefColonne) -> None:
    """Remplit une liste de colonnes, en signalant une référence perdue (T4).

    Données des entrées : l'indice de la colonne, INDICE_LIGNE pour le numéro
    de ligne, ou GARDER pour conserver la référence enregistrée (table non lue,
    ou colonne introuvable). Le texte affiché est compacté (nom_affiche) ; le
    nom complet reste en infobulle.
    """
    liste.clear()
    liste.addItem(tr(NOM_LIGNE), INDICE_LIGNE)  # LG8-ok : nom stocké en français
    if table is None:
        if ref.indice != INDICE_LIGNE:
            liste.addItem(tr("{nom_affiche} (source non lue)").format(nom_affiche=nom_affiche(ref.nom)), GARDER)
            liste.setCurrentIndex(1)
        return
    for indice, nom in enumerate(table.colonnes):
        liste.addItem(f"{indice + 1} · {nom_affiche(nom)}", indice)
        liste.setItemData(liste.count() - 1, nom, Qt.ToolTipRole)
    if ref.indice == INDICE_LIGNE:
        liste.setCurrentIndex(0)
        return
    try:
        indice, _ = hub_courbes.resoudre_colonne(table, ref)
    except hub_courbes.ErreurCourbes:
        liste.addItem(tr("⚠ {nom_affiche} (introuvable)").format(nom_affiche=nom_affiche(ref.nom)), GARDER)
        liste.setCurrentIndex(liste.count() - 1)
        return
    liste.setCurrentIndex(liste.findData(indice))


def ref_choisie(liste: QComboBox, table: Table | None, ancienne: RefColonne) -> RefColonne:
    """Référence (nom ET position, T4) correspondant au choix d'une liste de colonnes."""
    donnee = liste.currentData()
    if donnee is None or donnee == GARDER or table is None:
        return ancienne
    if donnee == INDICE_LIGNE:
        return RefColonne(NOM_LIGNE, INDICE_LIGNE)
    return RefColonne(table.colonnes[donnee], donnee)


class DialogueDefinition(QDialog):
    """D'où viennent X et Y : colonnes d'un fichier, opération, courbe croisée,
    spectre d'une courbe (VERSION 1.4).

    La boîte ne modifie rien : `lire()` rend une COPIE de la courbe, que
    l'assistant met à la place de l'ancienne si l'utilisateur valide.
    """

    def __init__(self, parent, modele: Modele, tables: dict[str, Table], courbe: Courbe) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Définition de la courbe {identifiant}").format(identifiant=courbe.identifiant))
        self.modele = modele
        self.tables = tables
        self.courbe = courbe
        formulaire = QFormLayout(self)

        self.choix_nature = QComboBox()
        for code, texte in LIBELLES_NATURES:
            self.choix_nature.addItem(tr(texte), code)  # LG8-ok
        formulaire.addRow(tr("Nature"), self.choix_nature)

        # --- colonnes d'un fichier -----------------------------------------
        self.choix_source = QComboBox()
        for source in modele.sources:
            self.choix_source.addItem(source.chemin.name, source.identifiant)
        self.choix_x = QComboBox()
        self.choix_y = QComboBox()
        for liste in (self.choix_x, self.choix_y):
            # Les noms de th_to_csv sont longs : sans cela la boîte s'étire
            # sur toute la largeur de l'écran.
            liste.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            liste.setMinimumContentsLength(40)
        self.lignes_colonnes = [(tr("Fichier"), self.choix_source), (tr("Colonne X"), self.choix_x),
                                (tr("Colonne Y"), self.choix_y)]

        # --- courbes calculées ---------------------------------------------
        # W10 : ni la courbe elle-même, ni celles qui en dépendent.
        exclues = {courbe.identifiant} | modele.dependants({courbe.identifiant})
        self.choix_a = QComboBox()
        self.choix_b = QComboBox()
        for autre in modele.courbes:
            if autre.identifiant in exclues:
                continue
            texte = f"{autre.identifiant} — {autre.libelle or hub_courbes.resume_definition(autre, modele)}"
            self.choix_a.addItem(texte, autre.identifiant)
            self.choix_b.addItem(texte, autre.identifiant)
        self.choix_operateur = QComboBox()
        for code in OPERATEURS:
            self.choix_operateur.addItem(SYMBOLES_OPERATEURS[code], code)
        self.lignes_calculees = [(tr("Courbe A"), self.choix_a), (tr("Opérateur"), self.choix_operateur),
                                 (tr("Courbe B"), self.choix_b)]

        # --- spectre (VERSION 1.4, T16) --------------------------------------
        self.choix_grandeur = QComboBox()
        for code in hub_courbes.GRANDEURS_FFT:
            self.choix_grandeur.addItem(tr(hub_courbes.LIBELLES_GRANDEURS[code]), code)  # LG8-ok
        self.choix_fenetre = QComboBox()
        for code in hub_courbes.FENETRES_FFT:
            self.choix_fenetre.addItem(tr(hub_courbes.LIBELLES_FENETRES[code]), code)  # LG8-ok
        self.choix_fenetre.setToolTip(
            tr("Hann : bon choix par défaut.\n"
               "Rectangulaire : transitoire complet qui part et revient à zéro dans la plage.\n"
               "Flat top : pour lire une amplitude juste, même entre deux raies."))
        self.saisie_debut = QLineEdit()
        self.saisie_fin = QLineEdit()
        self.saisie_debut.setPlaceholderText(tr("début de la courbe"))
        self.saisie_fin.setPlaceholderText(tr("fin de la courbe"))
        plage = QWidget()
        rangee = QHBoxLayout(plage)
        rangee.setContentsMargins(0, 0, 0, 0)
        rangee.addWidget(QLabel("de"))
        rangee.addWidget(self.saisie_debut)
        rangee.addWidget(QLabel("à"))
        rangee.addWidget(self.saisie_fin)
        plage.setToolTip(tr("Dans l'unité du X de la courbe analysée, telle que tracée\n"
                            "(après ses facteurs). Vide : toute la courbe."))
        self.case_moyenne = QCheckBox(tr("retirer la moyenne (sinon la raie à 0 Hz écrase le reste)"))
        self.choix_temps_fft = QComboBox()
        for facteur, texte in UNITES_TEMPS:
            self.choix_temps_fft.addItem(texte, facteur)
        index = self.choix_temps_fft.findData(courbe.temps_en_s)
        if index < 0:
            self.choix_temps_fft.addItem(f"× {courbe.temps_en_s:g} s", courbe.temps_en_s)
            index = self.choix_temps_fft.count() - 1
        self.choix_temps_fft.setCurrentIndex(index)
        self.lignes_spectre = [(tr("Grandeur"), self.choix_grandeur), (tr("Fenêtre"), self.choix_fenetre),
                               (tr("Plage de X"), plage), ("", self.case_moyenne),
                               (tr("Unité du X analysé"), self.choix_temps_fft)]

        self.etiquettes = {}
        for libelle, widget in self.lignes_colonnes + self.lignes_calculees + self.lignes_spectre:
            etiquette = QLabel(libelle)
            self.etiquettes[widget] = etiquette
            formulaire.addRow(etiquette, widget)

        self.aide = QLabel()
        self.aide.setProperty("role", "secondaire")
        formulaire.addRow(self.aide)
        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self._valider)
        boutons.rejected.connect(self.reject)
        formulaire.addRow(boutons)

        # --- valeurs actuelles ---------------------------------------------
        self.choix_nature.setCurrentIndex(max(0, self.choix_nature.findData(courbe.nature)))
        self.choix_source.setCurrentIndex(max(0, self.choix_source.findData(courbe.source)))
        self._remplir_colonnes()
        for liste, valeur in ((self.choix_a, courbe.a), (self.choix_b, courbe.b),
                              (self.choix_operateur, courbe.operateur),
                              (self.choix_grandeur, courbe.fft_grandeur),
                              (self.choix_fenetre, courbe.fft_fenetre)):
            index = liste.findData(valeur)
            if index >= 0:
                liste.setCurrentIndex(index)
        self.saisie_debut.setText("" if courbe.fft_debut is None else _texte_nombre(courbe.fft_debut))
        self.saisie_fin.setText("" if courbe.fft_fin is None else _texte_nombre(courbe.fft_fin))
        self.case_moyenne.setChecked(courbe.fft_retrait_moyenne)
        self.choix_source.currentIndexChanged.connect(self._remplir_colonnes)
        self.choix_nature.currentIndexChanged.connect(self._montrer)
        self._montrer()

    def _table(self) -> Table | None:
        return self.tables.get(self.choix_source.currentData())

    def _remplir_colonnes(self, *_args) -> None:
        """Changer de fichier garde les NOMS de colonnes choisis (T4)."""
        table = self._table()
        remplir_choix_colonne(self.choix_x, table, self.courbe.x)
        remplir_choix_colonne(self.choix_y, table, self.courbe.y)

    def _montrer(self, *_args) -> None:
        nature = self.choix_nature.currentData()
        for _, widget in self.lignes_colonnes:
            visible = nature == NATURE_COLONNES
            widget.setVisible(visible)
            self.etiquettes[widget].setVisible(visible)
        for _, widget in self.lignes_calculees:
            if widget is self.choix_a:
                visible = nature != NATURE_COLONNES
            elif widget is self.choix_operateur:
                visible = nature == NATURE_OPERATION
            else:
                visible = nature in (NATURE_OPERATION, NATURE_CROISEE)
            widget.setVisible(visible)
            self.etiquettes[widget].setVisible(visible)
        for _, widget in self.lignes_spectre:
            widget.setVisible(nature == NATURE_SPECTRE)
            self.etiquettes[widget].setVisible(nature == NATURE_SPECTRE)
        if nature == NATURE_CROISEE:
            self.etiquettes[self.choix_a].setText(tr("Courbe A (donne X)"))
            self.etiquettes[self.choix_b].setText(tr("Courbe B (donne Y)"))
        elif nature == NATURE_SPECTRE:
            self.etiquettes[self.choix_a].setText(tr("Courbe analysée"))
        else:
            self.etiquettes[self.choix_a].setText(tr("Courbe A"))
            self.etiquettes[self.choix_b].setText(tr("Courbe B"))
        if nature == NATURE_SPECTRE:
            self.aide.setText(
                tr("Le spectre analyse la courbe TELLE QU'ELLE EST TRACEE (après son traitement).\n"
                   "Résolution : Δf = 1 / durée analysée (4 ms → 250 Hz entre deux raies) ;\n"
                   "elle est écrite dans les messages. Détails : bouton « À propos »."))
        elif nature == NATURE_COLONNES:
            self.aide.setText("")
        else:
            self.aide.setText(
                tr("Une courbe calculée combine les courbes A et B TELLES QU'ELLES SONT\n"
                   "TRACEES (après leur traitement). B est interpolée sur les X de A.\n"
                   "Masquez A et B si seul le résultat doit apparaître."))

    def _borne(self, saisie: QLineEdit, nom: str) -> float | None:
        texte = saisie.text().strip()
        if not texte:
            return None
        try:
            return _nombre_saisi(texte)
        except ValueError:
            raise hub_courbes.ErreurCourbes(
                tr("« {texte} » n'est pas un nombre ({nom} de la plage).").format(texte=texte, nom=nom)) from None

    def _valider(self) -> None:
        try:
            self.lire()
        except hub_courbes.ErreurCourbes as erreur:
            QMessageBox.warning(self, tr("Valeur invalide"), str(erreur))
            return
        self.accept()

    def lire(self) -> Courbe:
        """Copie de la courbe avec la définition choisie.

        Raises:
            hub_courbes.ErreurCourbes : borne de plage illisible ou inversée.
        """
        nature = self.choix_nature.currentData()
        if nature == NATURE_SPECTRE:
            debut = self._borne(self.saisie_debut, tr("début"))
            fin = self._borne(self.saisie_fin, "fin")
            if debut is not None and fin is not None and not debut < fin:
                raise hub_courbes.ErreurCourbes(tr("Le début de la plage doit précéder sa fin."))
            return dataclasses.replace(
                self.courbe, nature=nature, a=self.choix_a.currentData() or "",
                fft_grandeur=self.choix_grandeur.currentData(),
                fft_fenetre=self.choix_fenetre.currentData(),
                fft_debut=debut, fft_fin=fin,
                fft_retrait_moyenne=self.case_moyenne.isChecked(),
                temps_en_s=self.choix_temps_fft.currentData())
        if nature == NATURE_COLONNES:
            table = self._table()
            return dataclasses.replace(
                self.courbe, nature=nature,
                source=self.choix_source.currentData() or self.courbe.source,
                x=ref_choisie(self.choix_x, table, self.courbe.x),
                y=ref_choisie(self.choix_y, table, self.courbe.y))
        return dataclasses.replace(
            self.courbe, nature=nature,
            a=self.choix_a.currentData() or "", b=self.choix_b.currentData() or "",
            operateur=self.choix_operateur.currentData() or "+")


class DialogueTraitement(QDialog):
    """Traitement d'une courbe, dans l'ordre fixe de T5, affiché tel quel."""

    def __init__(self, parent, courbe: Courbe) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Traitement de la courbe {identifiant}").format(identifiant=courbe.identifiant))
        self.courbe = courbe
        formulaire = QFormLayout(self)
        ordre = QLabel(
            tr("Ordre d'application, toujours le même :\n"
               "1. opération (dérivée ou intégrale)  2. filtre CFC, puis moyenne glissante\n"
               "3. remise à zéro, puis valeur absolue  4. facteurs et décalages")
        )
        ordre.setProperty("role", "secondaire")
        formulaire.addRow(ordre)

        self.choix_operation = QComboBox()
        for code, texte in LIBELLES_OPERATIONS:
            self.choix_operation.addItem(tr(texte), code)  # LG8-ok
        self.choix_operation.setCurrentIndex(max(0, self.choix_operation.findData(courbe.operation)))
        formulaire.addRow(tr("1. Opération"), self.choix_operation)
        self.choix_methode = QComboBox()
        for code in METHODES_DERIVEE:
            self.choix_methode.addItem(tr(LIBELLES_METHODES[code]), code)  # LG8-ok
        self.choix_methode.setCurrentIndex(max(0, self.choix_methode.findData(courbe.methode_derivee)))
        self.choix_methode.setToolTip(
            tr("Points milieux : (y[k+1] − y[k]) / (x[k+1] − x[k]) au milieu de l'intervalle ;\n"
               "pour une impulsion, c'est exactement la force moyenne. Un point de moins.\n"
               "Différences centrées : moyenne sur deux intervalles, pics un peu lissés.")
        )
        formulaire.addRow(tr("   méthode de dérivée"), self.choix_methode)

        self.choix_cfc = QComboBox()
        self.choix_cfc.setEditable(True)
        self.choix_cfc.addItem(SANS_FILTRE)
        for classe in CFC_COURANTES:
            self.choix_cfc.addItem(str(classe))
        self.choix_cfc.setCurrentText(_texte_nombre(courbe.cfc) if courbe.cfc else SANS_FILTRE)
        self.choix_cfc.setToolTip(
            tr("Filtre CFC (SAE J211 / ISO 6487) : Butterworth passe-bas à 2 pôles, appliqué\n"
               "dans les deux sens (4 pôles, phase nulle). La classe n'est pas la coupure :\n"
               "−3 dB à environ 1,667 × CFC. Détails : bouton « À propos »."))
        formulaire.addRow(tr("2. Filtre CFC"), self.choix_cfc)
        # W16 : le filtre est nommé là où il se choisit.
        self.explication_cfc = QLabel()
        self.explication_cfc.setProperty("role", "secondaire")
        self.explication_cfc.setWordWrap(True)
        formulaire.addRow("", self.explication_cfc)
        self.choix_cfc.currentTextChanged.connect(self._expliquer_cfc)
        self._expliquer_cfc()
        self.choix_temps = QComboBox()
        for facteur, texte in UNITES_TEMPS:
            self.choix_temps.addItem(texte, facteur)
        index = self.choix_temps.findData(courbe.temps_en_s)
        if index < 0:
            self.choix_temps.addItem(f"× {courbe.temps_en_s:g} s", courbe.temps_en_s)
            index = self.choix_temps.count() - 1
        self.choix_temps.setCurrentIndex(index)
        self.choix_temps.setToolTip(tr("Unité de X, pour le filtre CFC seulement."))
        formulaire.addRow(tr("   unité de X (filtre)"), self.choix_temps)
        self.saisie_moyenne = QSpinBox()
        self.saisie_moyenne.setRange(0, 1_000_000)
        self.saisie_moyenne.setSpecialValueText("aucune")
        self.saisie_moyenne.setSuffix(tr(" points"))
        self.saisie_moyenne.setValue(int(courbe.moyenne_glissante or 0))
        formulaire.addRow(tr("   moyenne glissante"), self.saisie_moyenne)

        self.case_zero = QCheckBox(tr("soustraire la première valeur"))
        self.case_zero.setChecked(courbe.remise_a_zero)
        self.case_absolue = QCheckBox(tr("valeur absolue"))
        self.case_absolue.setChecked(courbe.valeur_absolue)
        formulaire.addRow(tr("3. Remise à zéro"), self.case_zero)
        formulaire.addRow("", self.case_absolue)

        self.saisies = {}
        for attribut, libelle in (("facteur_x", tr("4. Facteur X")), ("decalage_x", tr("   décalage X")),
                                  ("facteur_y", tr("   facteur Y")), ("decalage_y", tr("   décalage Y"))):
            saisie = QLineEdit(_texte_nombre(getattr(courbe, attribut)))
            self.saisies[attribut] = saisie
            formulaire.addRow(libelle, saisie)

        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self._valider)
        boutons.rejected.connect(self.reject)
        formulaire.addRow(boutons)
        self.choix_operation.currentIndexChanged.connect(self._montrer)
        self.spectre = courbe.nature == NATURE_SPECTRE
        if self.spectre:
            # W15, T16 : opération et filtre supposent un X en temps.
            for widget in (self.choix_operation, self.choix_cfc, self.choix_temps):
                widget.setEnabled(False)
            note = QLabel(tr("Spectre : dérivée, intégrale et filtre CFC ne s'appliquent pas\n"
                             "(filtrez la courbe analysée)."))
            note.setProperty("role", "avertissement")
            formulaire.insertRow(1, note)
        self._montrer()

    def _montrer(self, *_args) -> None:
        self.choix_methode.setEnabled(not getattr(self, "spectre", False)
                                      and self.choix_operation.currentData() == OPERATION_DERIVEE)

    def _expliquer_cfc(self, *_args) -> None:
        """Type de filtre et coupure −3 dB de la classe saisie (W16)."""
        texte = self.choix_cfc.currentText().strip()
        if texte in ("", SANS_FILTRE):
            self.explication_cfc.setText(tr("aucun filtre"))
            return
        try:
            classe = _nombre_saisi(texte)
        except ValueError:
            classe = -1.0
        if not classe > 0:
            self.explication_cfc.setText(tr("classe invalide"))
            return
        self.explication_cfc.setText(hub_courbes.description_cfc(classe))

    def lire(self) -> Courbe:
        """Copie de la courbe avec le traitement saisi.

        Raises:
            hub_courbes.ErreurCourbes : nombre illisible ou CFC non positive.
        """
        valeurs = {}
        for attribut, saisie in self.saisies.items():
            try:
                valeurs[attribut] = _nombre_saisi(saisie.text())
            except ValueError:
                raise hub_courbes.ErreurCourbes(
                    tr("« {texte} » n'est pas un nombre ({champ}).").format(texte=saisie.text(), champ=attribut.replace('_', ' '))
                ) from None
        texte_cfc = self.choix_cfc.currentText().strip()
        cfc = None
        if texte_cfc not in ("", SANS_FILTRE):
            try:
                cfc = _nombre_saisi(texte_cfc)
            except ValueError:
                cfc = -1.0
            if not cfc > 0:
                raise hub_courbes.ErreurCourbes(tr("Classe CFC « {texte_cfc} » invalide.").format(texte_cfc=texte_cfc))
        if self.spectre:
            cfc = None
        return dataclasses.replace(
            self.courbe, operation=self.choix_operation.currentData(),
            methode_derivee=self.choix_methode.currentData(), cfc=cfc,
            temps_en_s=self.choix_temps.currentData(),
            moyenne_glissante=int(self.saisie_moyenne.value()),
            remise_a_zero=self.case_zero.isChecked(),
            valeur_absolue=self.case_absolue.isChecked(), **valeurs)

    def _valider(self) -> None:
        try:
            self.lire()
        except hub_courbes.ErreurCourbes as erreur:
            QMessageBox.warning(self, tr("Valeur invalide"), str(erreur))
            return
        self.accept()


class DialoguePreferences(QDialog):
    """Préférences du traceur de courbes (W9)."""

    def __init__(self, parent, methode: str) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Préférences du traceur de courbes"))
        formulaire = QFormLayout(self)
        self.choix_methode = QComboBox()
        for code in METHODES_DERIVEE:
            self.choix_methode.addItem(tr(LIBELLES_METHODES[code]), code)  # LG8-ok
        self.choix_methode.setCurrentIndex(max(0, self.choix_methode.findData(methode)))
        formulaire.addRow(tr("Méthode de dérivée proposée"), self.choix_methode)
        aide = QLabel(tr("S'applique aux courbes CREEES ensuite. Chaque courbe garde sa\n"
                         "propre méthode, modifiable dans sa boîte de traitement."))
        aide.setProperty("role", "secondaire")
        formulaire.addRow(aide)
        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        formulaire.addRow(boutons)


class DialogueAPropos(QDialog):
    """Versions et description des méthodes de calcul (W16).

    Le texte vient de hub_courbes.texte_methodes() : il est écrit à côté des
    formules qu'il décrit.
    """

    def __init__(self, parent) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("À propos de l'assistant de courbes"))
        self.resize(720, 640)
        colonne = QVBoxLayout(self)
        self.texte = QTextBrowser()
        self.texte.setOpenExternalLinks(False)
        self.texte.setHtml(hub_courbes.texte_methodes()
                           + tr("<p><i>Interface : hub_gui_courbes {version}.</i></p>").format(version=__version__))
        colonne.addWidget(self.texte)
        boutons = QDialogButtonBox(QDialogButtonBox.Close)
        boutons.rejected.connect(self.reject)
        boutons.accepted.connect(self.accept)
        colonne.addWidget(boutons)


# =============================================================================
# Fenêtre de l'assistant
# =============================================================================

class AssistantCourbes(QMainWindow):
    """Assistant de création de courbes (W1 à W8)."""

    # Emis à la fermeture effective, pour que SimulHub oublie sa référence.
    fermee = Signal()

    def __init__(self, dossier_depart: Path | None = None,
                 fichiers: list[Path] | None = None,
                 modele: Path | None = None,
                 chemin_ini: Path | None = None) -> None:
        """Args:
            dossier_depart : dossier proposé par les boîtes de fichiers.
            fichiers       : sources à charger d'emblée.
            modele         : modèle .courbes.json à ouvrir.
            chemin_ini     : hub_config.ini dont les préférences sont voisines
                             (W9). Par défaut celui du dossier de ce module.
        """
        # W5 : aucun parent à la création ; dans SimulHub, integrer() en fait
        # ensuite un widget enfant, placé dans un onglet.
        super().__init__(None)
        self.integre = False
        self.dossier_depart = Path(dossier_depart) if dossier_depart else None
        # Préférences lues et écrites par hub_reglages seul (W1, R9).
        self.chemin_ini = Path(chemin_ini) if chemin_ini else (
            Path(__file__).resolve().parents[1] / NOM_CONFIG)  # racine, au-dessus de bureau/
        self.preferences = lire_preferences(self.chemin_ini)
        self.modele = Modele()
        self.chemin_modele: Path | None = None
        self.modifie = False
        # Export autonome ouvert : les données viennent du fichier (W8).
        self.autonome = False
        self.origines: dict[str, dict] = {}

        self.tables: dict[str, Table] = {}
        self.erreurs_sources: dict[str, str] = {}
        self.en_chargement: set[str] = set()
        self._jetons: dict[str, int] = {}
        self._jeton_suivant = 1
        self._taches: list[TacheLecture] = []
        self._remplissage = False
        self.messages: list[str] = []

        self._minuteur_trace = QTimer(self)
        self._minuteur_trace.setSingleShot(True)
        self._minuteur_trace.setInterval(150)
        self._minuteur_trace.timeout.connect(self.calculer_et_dessiner)

        self._a_relire: set[str] = set()
        self._minuteur_relecture = QTimer(self)
        self._minuteur_relecture.setSingleShot(True)
        self._minuteur_relecture.setInterval(DELAI_RELECTURE_MS)
        self._minuteur_relecture.timeout.connect(self._relire_modifiees)
        self.surveillance = QFileSystemWatcher(self)
        self.surveillance.fileChanged.connect(self._fichier_modifie)

        self.resize(1300, 780)
        self._construire()
        self._remplir_tout()

        if modele is not None:
            self.ouvrir_modele(Path(modele), sans_question=True)
        if fichiers:
            self.ajouter_sources([Path(f) for f in fichiers])
        self._mettre_titre()

    # --- construction ----------------------------------------------------------

    def _construire(self) -> None:
        """Établi commun (W18) : barre, arbre, graphe et tableaux, réglages."""
        barre = QWidget()
        barre.setProperty("role", "barre_outils")
        ligne_barre = QHBoxLayout(barre)
        ligne_barre.setContentsMargins(8, 4, 8, 4)

        def action(texte: str, fonction, raccourci: str = "", aide: str = "",
                   dans_la_barre: bool = True) -> QAction:
            element = QAction(texte, self)
            element.triggered.connect(fonction)
            if raccourci:
                element.setShortcut(raccourci)
            if aide:
                element.setToolTip(aide)
            # Rattachée à l'assistant : le raccourci vaut même pour une action
            # dont le bouton est dans un onglet de réglages masqué.
            self.addAction(element)
            if dans_la_barre:
                bouton = QToolButton()
                bouton.setDefaultAction(element)
                ligne_barre.addWidget(bouton)
            return element

        action(tr("Nouveau"), self.nouveau, "Ctrl+N")
        action(tr("Ouvrir un modèle…"), self.choisir_modele, "Ctrl+O")
        self.action_enregistrer = action(
            tr("Enregistrer"), self.enregistrer, "Ctrl+S",
            tr("Enregistrer le modèle de tracé (références aux fichiers, pas les données)."))
        action(tr("Enregistrer sous…"), self.enregistrer_sous, "Ctrl+Shift+S")
        ligne_barre.addSpacing(10)
        self.action_recharger = action(tr("Recharger"), self.recharger_tout, "F5",
                                       tr("Relire toutes les sources sur le disque."))
        action(tr("Figer le zoom"), self.figer_zoom, "",
               tr("Recopier les limites affichées dans les axes du modèle."))
        ligne_barre.addSpacing(10)
        action(tr("Préférences…"), self.choisir_preferences, "",
               tr("Méthode de dérivée proposée pour les nouvelles courbes."))
        action(tr("À propos…"), self.ouvrir_a_propos, "F1",
               tr("Versions, et description de toutes les méthodes de calcul\n"
                  "(filtre CFC, dérivée, intégrale, moyenne glissante, spectre…)."))
        ligne_barre.addStretch(1)
        # W18 : remplace la barre d'état (annonces passagères).
        self.etiquette_etat = QLabel(tr("Ajoutez des fichiers sources, puis des courbes."))
        self.etiquette_etat.setProperty("role", "secondaire")
        ligne_barre.addWidget(self.etiquette_etat)
        self._minuteur_etat = QTimer(self)
        self._minuteur_etat.setSingleShot(True)
        self._minuteur_etat.timeout.connect(lambda: self.etiquette_etat.setText(""))
        # Exports : boutons dans l'onglet Export (plus bas), mêmes raccourcis.
        self.action_autonome = action(
            tr("Export autonome…"), self.choisir_export_autonome, "",
            tr("Modèle + données brutes utilisées + empreinte des sources.\n"
               "Le fichier se rouvre sans les sources, pour la traçabilité."), dans_la_barre=False)
        self.action_image = action(
            tr("Image…"), self.choisir_export_image, "Ctrl+E",
            tr("Exporter le graphique en PNG ou JPEG, à la taille réglée\n"
               "juste au-dessus."), dans_la_barre=False)
        self.action_csv = action(tr("CSV…"), self.choisir_export_csv, "",
                                 tr("Exporter les courbes TRACEES (après filtre et facteurs)."),
                                 dans_la_barre=False)

        # --- arbre du tracé (gauche, W18) ----------------------------------------
        gauche = QWidget()
        colonne_gauche = QVBoxLayout(gauche)
        colonne_gauche.setContentsMargins(8, 8, 4, 8)
        titre = QLabel(tr("Tracé").upper())
        titre.setProperty("role", "surtitre")
        colonne_gauche.addWidget(titre)
        self.arbre = ArbreEtabli()
        self.arbre.setToolTip(tr("Courbes : cochez pour montrer. Un clic sur une ligne la "
                                 "montre dans son tableau ou affiche son graphe."))
        for cle, libelle in (("sources", tr("Sources")), ("graphes", tr("Graphes")),
                             ("courbes", tr("Courbes"))):
            self.arbre.ajouter_groupe(cle, libelle)
        self.arbre.itemChanged.connect(self._ligne_arbre_cochee)
        self.arbre.itemClicked.connect(self._ligne_arbre_choisie)
        colonne_gauche.addWidget(self.arbre, 1)

        # --- tableaux (sous le graphe) -------------------------------------------
        self.onglets = QTabWidget()
        self.onglets.setDocumentMode(True)
        self.onglets.addTab(self._onglet_sources(), tr("Sources"))
        self.onglets.addTab(self._onglet_courbes(), tr("Courbes"))

        # --- graphique ----------------------------------------------------------
        self.figure = Figure()
        self.canevas = FigureCanvasQTAgg(self.figure)
        # W17 : redessiner dans le nouveau thème quand il change.
        hub_theme.notificateur.theme_change.connect(self._theme_change)
        porteur = QWidget()
        colonne = QVBoxLayout(porteur)
        colonne.setContentsMargins(0, 0, 0, 0)
        rangee_graphes = QHBoxLayout()
        self.onglets_graphes = QTabBar()
        self.onglets_graphes.setExpanding(False)
        self.onglets_graphes.currentChanged.connect(self._graphe_choisi)
        rangee_graphes.addWidget(self.onglets_graphes, 1)
        bouton = QPushButton(tr("Nouveau graphe"))
        bouton.setToolTip(tr("Graphe vide, avec sa propre mise en forme. Les courbes\n"
                             "y passent par la colonne « Graphe » de l'onglet Courbes."))
        bouton.clicked.connect(self.ajouter_graphe)
        rangee_graphes.addWidget(bouton)
        self.bouton_retirer_graphe = QPushButton(tr("Retirer ce graphe"))
        self.bouton_retirer_graphe.setToolTip(
            tr("Ses courbes ne sont pas supprimées : elles passent, masquées,\n"
               "dans le premier graphe restant."))
        self.bouton_retirer_graphe.clicked.connect(self.retirer_graphe)
        rangee_graphes.addWidget(self.bouton_retirer_graphe)
        colonne.addLayout(rangee_graphes)
        colonne.addWidget(NavigationToolbar2QT(self.canevas, porteur))
        colonne.addWidget(self.canevas, 1)

        centre = QSplitter(Qt.Vertical)
        centre.addWidget(porteur)
        centre.addWidget(self.onglets)
        centre.setStretchFactor(0, 3)
        centre.setStretchFactor(1, 2)
        centre.setSizes([480, 260])          # le graphe d'abord ; les tableaux se tirent
        self.separateur_centre = centre

        # --- réglages (droite, W18) ---------------------------------------------
        self.reglages = PanneauReglages()
        self._construire_reglages()
        self.reglages.setMinimumWidth(360)

        separateur = QSplitter(Qt.Horizontal)
        separateur.addWidget(gauche)
        separateur.addWidget(centre)
        separateur.addWidget(self.reglages)
        separateur.setStretchFactor(0, 0)
        separateur.setStretchFactor(1, 1)
        separateur.setStretchFactor(2, 0)
        separateur.setSizes([220, 700, 390])

        self.zone_messages = QPlainTextEdit()
        self.zone_messages.setReadOnly(True)
        self.zone_messages.setMaximumHeight(110)
        self.zone_messages.setProperty("role", "messages")
        self.zone_messages.setVisible(False)

        # Disposition simple et non séparateur : la zone de messages a une
        # hauteur plafonnée, et un séparateur lui donnait quand même sa part de
        # hauteur, laissée vide sous le texte.
        central = QWidget()
        pile = QVBoxLayout(central)
        pile.setContentsMargins(0, 0, 0, 0)
        pile.setSpacing(0)
        pile.addWidget(barre)
        pile.addWidget(separateur, 1)
        pile.addWidget(self.zone_messages)
        self.setCentralWidget(central)

    def annoncer(self, texte: str, duree_ms: int = 0) -> None:
        """Annonce passagère au bout de la barre du haut (W18 : remplace la
        barre d'état). `duree_ms` = 0 : reste jusqu'à la suivante."""
        self.etiquette_etat.setText(texte)
        self.etiquette_etat.setToolTip(texte)
        if duree_ms:
            self._minuteur_etat.start(duree_ms)
        else:
            self._minuteur_etat.stop()

    def _onglet_sources(self) -> QWidget:
        page = QWidget()
        colonne = QVBoxLayout(page)
        self.tableau_sources = QTableWidget(0, 5)
        self.tableau_sources.setHorizontalHeaderLabels(
            [tr("Fichier"), tr("Feuille"), tr("Séparateur"), tr("Décimale"), tr("Lecture")])
        self.tableau_sources.horizontalHeader().setSectionResizeMode(
            S_ETAT, QHeaderView.Stretch)
        self.tableau_sources.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tableau_sources.setEditTriggers(QAbstractItemView.NoEditTriggers)
        colonne.addWidget(self.tableau_sources, 1)
        rangee = QHBoxLayout()
        self.bouton_ajouter_source = QPushButton(tr("Ajouter des fichiers…"))
        self.bouton_ajouter_source.clicked.connect(self.choisir_sources)
        self.bouton_retirer_source = QPushButton(tr("Retirer"))
        self.bouton_retirer_source.clicked.connect(self.retirer_source_selectionnee)
        rangee.addWidget(self.bouton_ajouter_source)
        rangee.addWidget(self.bouton_retirer_source)
        rangee.addStretch(1)
        colonne.addLayout(rangee)
        aide = QLabel(
            tr("La lecture détecte seule le séparateur, la décimale et la ligne\n"
               "d'en-tête. En cas de doute, imposez-les dans le tableau : la\n"
               "détection retenue est toujours écrite dans la colonne « Lecture ».")
        )
        aide.setProperty("role", "secondaire")
        colonne.addWidget(aide)
        return page

    def _onglet_courbes(self) -> QWidget:
        page = QWidget()
        colonne = QVBoxLayout(page)
        self.tableau_courbes = QTableWidget(0, len(ENTETES_COURBES))
        self.tableau_courbes.setHorizontalHeaderLabels([tr(t) for t in ENTETES_COURBES])  # LG8-ok
        self.tableau_courbes.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tableau_courbes.itemChanged.connect(
            lambda element: self._ligne_modifiee(element.row()))
        self.tableau_courbes.cellDoubleClicked.connect(self._double_clic_courbe)
        entete = self.tableau_courbes.horizontalHeaderItem
        entete(C_DEFINITION).setToolTip(tr("D'où viennent X et Y. Cliquer pour modifier."))
        entete(C_TRAITEMENT).setToolTip(tr("Dérivée, intégrale, filtre, facteurs…\n"
                                           "Cliquer pour modifier."))
        entete(C_COULEUR).setToolTip(tr("Vide = automatique. Nom ou #rrggbb.\n"
                                        "Double-clic : choisir une couleur."))
        entete(C_GRAPHE).setToolTip(tr("Graphe où la courbe apparaît. Les courbes des\n"
                                       "autres graphes que celui affiché sont en gris."))
        colonne.addWidget(self.tableau_courbes, 1)
        rangee = QHBoxLayout()
        for texte, fonction in ((tr("Ajouter une courbe"), self.ajouter_courbe),
                                (tr("Courbe calculée…"), self.ajouter_courbe_calculee),
                                (tr("Spectre (FFT)…"), self.ajouter_spectre),
                                (tr("Dupliquer"), self.dupliquer_courbe),
                                (tr("Retirer"), self.retirer_courbe),
                                (tr("Monter"), lambda: self.deplacer_courbe(-1)),
                                (tr("Descendre"), lambda: self.deplacer_courbe(1))):
            bouton = QPushButton(texte)
            bouton.clicked.connect(fonction)
            rangee.addWidget(bouton)
        rangee.addStretch(1)
        colonne.addLayout(rangee)
        return page

    def _construire_reglages(self) -> None:
        """Onglets « Mise en forme » et « Export », en sections (W18)."""
        reglages = self.reglages
        forme = reglages.onglet(tr("Mise en forme"))
        formulaire = reglages.section(forme, "graphe", tr("Graphe affiché"))
        etiquette = QLabel(tr("Réglages du graphe affiché (onglets au-dessus du tracé)."))
        etiquette.setProperty("role", "secondaire")
        etiquette.setWordWrap(True)
        formulaire.addRow(etiquette)
        self.saisie_nom_graphe = QLineEdit()
        self.saisie_nom_graphe.setPlaceholderText(tr("nom de l'onglet"))
        self.saisie_nom_graphe.setToolTip(tr("Nom de l'onglet, repris dans les noms de fichiers\n"
                                             "quand on exporte tous les graphes."))
        formulaire.addRow(tr("Nom du graphe"), self.saisie_nom_graphe)
        self.saisie_titre = QLineEdit()
        formulaire.addRow(tr("Titre"), self.saisie_titre)
        formulaire = reglages.section(forme, "axe_x", tr("Axe X"))
        self.saisies_axes = {}
        for nom in ("x",):
            libelle = QLineEdit()
            minimum = QLineEdit()
            maximum = QLineEdit()
            for champ in (minimum, maximum):
                champ.setPlaceholderText("auto")
            log = QCheckBox(tr("échelle logarithmique"))
            formulaire.addRow(tr("Libellé de l'axe {axe}").format(axe=nom.upper()), libelle)
            bornes = QHBoxLayout()
            bornes.addWidget(QLabel("min"))
            bornes.addWidget(minimum)
            bornes.addWidget(QLabel("max"))
            bornes.addWidget(maximum)
            formulaire.addRow(tr("Bornes {axe}").format(axe=nom.upper()), bornes)
            formulaire.addRow("", log)          # ligne à part : la colonne de droite est étroite (W18)
            self.saisies_axes[nom] = (libelle, minimum, maximum, log)

        formulaire = reglages.section(forme, "axes_y", tr("Axes Y"))
        etiquette = QLabel(tr("Chaque courbe choisit le sien, colonne « Axe Y » du tableau "
                              "des courbes."))
        etiquette.setProperty("role", "secondaire")
        etiquette.setWordWrap(True)
        formulaire.addRow(etiquette)
        self.tableau_axes = QTableWidget(0, 7)
        self.tableau_axes.setHorizontalHeaderLabels([tr("Id"), tr("Côté"), tr("Libellé"), "min", "max", "log",
                                                     tr("Grille")])
        self.tableau_axes.horizontalHeaderItem(A_GRILLE).setToolTip(
            tr("Axes autres que y1 :\n"
               "• alignée sur y1 : bornes choisies pour que les graduations tombent sur\n"
               "  la grille de y1 (impossible si bornes fixées ou échelle log : l'axe\n"
               "  passe alors en pointillés, et un message le dit) ;\n"
               "• pointillés propres : sa propre grille, en pointillés fins ;\n"
               "• aucune."))
        self.tableau_axes.horizontalHeader().setSectionResizeMode(A_LIBELLE, QHeaderView.Stretch)
        self.tableau_axes.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tableau_axes.setMaximumHeight(150)
        self.tableau_axes.itemChanged.connect(self._axes_y_modifies)
        formulaire.addRow(self.tableau_axes)
        rangee_axes = QHBoxLayout()
        bouton = QPushButton(tr("Ajouter un axe Y"))
        bouton.clicked.connect(self.ajouter_axe_y)
        rangee_axes.addWidget(bouton)
        bouton = QPushButton(tr("Retirer l'axe"))
        bouton.clicked.connect(self.retirer_axe_y)
        rangee_axes.addWidget(bouton)
        self.case_zeros = QCheckBox(tr("Aligner les zéros des axes alignés"))
        self.case_zeros.setToolTip(
            tr("Place le zéro d'un axe aligné à la hauteur du zéro de y1, quand y1\n"
               "montre son zéro et que les données de l'axe contiennent 0."))
        self.case_zeros.toggled.connect(self._forme_modifiee)
        rangee_axes.addStretch(1)
        formulaire.addRow(rangee_axes)
        formulaire.addRow(self.case_zeros)

        formulaire = reglages.section(forme, "legende", tr("Grille et légende"))

        self.case_grille = QCheckBox(tr("Grille"))
        self.case_legende = QCheckBox(tr("Légende"))
        self.choix_position = QComboBox()
        for code, texte in POSITIONS_LEGENDE:
            self.choix_position.addItem(tr(texte), code)  # LG8-ok
        ligne_legende = QHBoxLayout()
        ligne_legende.addWidget(self.case_legende)
        ligne_legende.addWidget(self.choix_position)
        formulaire.addRow(self.case_grille)
        formulaire.addRow(tr("Légende"), ligne_legende)

        export = reglages.onglet(tr("Export"))
        formulaire = reglages.section(export, "image", tr("Image"))
        self.saisie_largeur = QDoubleSpinBox()
        self.saisie_largeur.setRange(2.0, 100.0)
        self.saisie_largeur.setSuffix(tr(" cm"))
        self.saisie_hauteur = QDoubleSpinBox()
        self.saisie_hauteur.setRange(2.0, 100.0)
        self.saisie_hauteur.setSuffix(tr(" cm"))
        self.saisie_dpi = QSpinBox()
        self.saisie_dpi.setRange(50, 1200)
        self.saisie_dpi.setSuffix(tr(" dpi"))
        formulaire.addRow(tr("Largeur"), self.saisie_largeur)
        formulaire.addRow(tr("Hauteur"), self.saisie_hauteur)
        formulaire.addRow(tr("Résolution"), self.saisie_dpi)
        formulaire.addRow(self._bouton_export(self.action_image))

        formulaire = reglages.section(export, "csv", tr("CSV"))
        self.choix_csv_separateur = QComboBox()
        for texte, code in (("« ; »", ";"), ("« , »", ","), ("tabulation", "\t")):
            self.choix_csv_separateur.addItem(texte, code)
        self.choix_csv_decimale = QComboBox()
        for texte, code in (("« , »", ","), ("« . »", ".")):
            self.choix_csv_decimale.addItem(texte, code)
        formulaire.addRow(tr("Séparateur"), self.choix_csv_separateur)
        formulaire.addRow(tr("Décimale"), self.choix_csv_decimale)
        formulaire.addRow(self._bouton_export(self.action_csv))
        formulaire = reglages.section(export, "autonome", tr("Export autonome"))
        formulaire.addRow(self._bouton_export(self.action_autonome))

        # Toute modification relit le formulaire entier : plus simple et plus
        # sûr qu'un gestionnaire par champ, pour une dizaine de champs.
        for champ in (self.saisie_nom_graphe, self.saisie_titre,
                      *[c for t in self.saisies_axes.values() for c in t[:3]]):
            champ.editingFinished.connect(self._forme_modifiee)
        for case in (self.case_grille, self.case_legende,
                     *[t[3] for t in self.saisies_axes.values()]):
            case.toggled.connect(self._forme_modifiee)
        for liste in (self.choix_position, self.choix_csv_separateur, self.choix_csv_decimale):
            liste.currentIndexChanged.connect(self._forme_modifiee)
        for compteur in (self.saisie_largeur, self.saisie_hauteur, self.saisie_dpi):
            compteur.valueChanged.connect(self._forme_modifiee)

    def _bouton_export(self, action_export: QAction) -> QPushButton:
        """Bouton d'export de l'onglet Export : déclenche l'action (même
        raccourci que l'ancienne barre d'outils, W18)."""
        bouton = QPushButton(action_export.text())
        bouton.setToolTip(action_export.toolTip())
        hub_theme.poser_icone(bouton, "exporter")
        bouton.clicked.connect(action_export.trigger)
        return bouton

    # --- état général ----------------------------------------------------------

    def titre_court(self) -> str:
        """Nom du modèle et marque de modification, pour un sous-onglet (W5)."""
        nom = self.chemin_modele.name if self.chemin_modele else tr("Nouveau tracé")
        if nom.endswith(".courbes.json"):
            nom = nom[: -len(".courbes.json")]
        return f"{nom}{' *' if self.modifie else ''}"

    def integrer(self) -> None:
        """Prépare l'assistant à vivre dans un onglet de SimulHub (W5).

        À appeler une fois, juste après la création, avant de placer le widget
        dans son onglet.
        """
        self.integre = True
        self.setWindowFlags(Qt.Widget)
        for action in self.findChildren(QAction):
            if action.shortcut().isEmpty():
                continue
            # L'action est aussi rattachée à l'assistant lui-même : avec ce
            # contexte, son raccourci vaut quand le focus est n'importe où dans
            # l'assistant, et seulement là. Un onglet masqué ne réagit pas.
            self.addAction(action)
            action.setShortcutContext(Qt.WidgetWithChildrenShortcut)

    def _mettre_titre(self) -> None:
        nom = self.chemin_modele.name if self.chemin_modele else tr("nouveau tracé")
        suffixe = tr("  (export autonome : données figées)") if self.autonome else ""
        self.setWindowTitle(tr("Assistant de courbes — {nom}{etoile}{suffixe}").format(nom=nom, etoile=' *' if self.modifie else '', suffixe=suffixe))
        self.action_enregistrer.setEnabled(not self.autonome)
        self.action_recharger.setEnabled(not self.autonome)
        self.bouton_ajouter_source.setEnabled(not self.autonome)

    def _marquer_modifie(self) -> None:
        if not self.modifie:
            self.modifie = True
            self._mettre_titre()

    def _tracer_bientot(self) -> None:
        """Redessin différé : une saisie rapide ne redessine qu'une fois."""
        self._minuteur_trace.start()

    def _dossier_dialogue(self) -> str:
        if self.chemin_modele is not None:
            return str(self.chemin_modele.parent)
        if self.dossier_depart is not None:
            return str(self.dossier_depart)
        return ""

    # --- arbre du tracé (W18) ---------------------------------------------------

    def _remplir_arbre(self) -> None:
        """Reflète sources, graphes et courbes dans l'arbre (W18)."""
        if not hasattr(self, "arbre"):
            return
        arbre = self.arbre
        arbre.blockSignals(True)
        try:
            arbre.vider_groupe("sources")
            for source in self.modele.sources:
                arbre.ajouter_ligne("sources", Path(source.chemin).name, source.identifiant,
                                    aide=f"{source.chemin}\n{self._etat_source(source.identifiant)}")
            arbre.vider_groupe("graphes")
            actif = self.modele.graphe_actif.identifiant
            for graphe in self.modele.graphes:
                nombre = sum(1 for c in self.modele.courbes if c.graphe == graphe.identifiant)
                ligne = arbre.ajouter_ligne(
                    "graphes", tr("{graphe} · {n} courbe(s)").format(graphe=graphe.nom_affiche, n=nombre),
                    graphe.identifiant)
                if graphe.identifiant == actif:
                    police = ligne.font(0)
                    police.setBold(True)
                    ligne.setFont(0, police)
            arbre.vider_groupe("courbes")
            for rang, courbe in enumerate(self.modele.courbes):
                couleur = None
                if courbe.couleur and is_color_like(courbe.couleur):
                    couleur = QColor(courbe.couleur).name()
                ligne = arbre.ajouter_ligne(
                    "courbes", courbe.libelle or courbe.identifiant, rang, couleur=couleur,
                    cochee=courbe.visible,
                    aide=hub_courbes.resume_definition(courbe, self.modele))
                if courbe.graphe != actif:
                    ligne.setForeground(0, QColor(gris_autre_graphe()))        # W14
        finally:
            arbre.blockSignals(False)

    def _ligne_arbre_cochee(self, element, _colonne: int = 0) -> None:
        """Cocher une courbe dans l'arbre coche sa ligne du tableau (W18)."""
        groupe, rang = ArbreEtabli.cle_de(element)
        if groupe != "courbes" or rang is None or rang >= self.tableau_courbes.rowCount():
            return
        case = self.tableau_courbes.item(rang, C_VISIBLE)
        if case is not None:
            case.setCheckState(element.checkState(0))     # passe par _ligne_modifiee

    def _ligne_arbre_choisie(self, element, _colonne: int = 0) -> None:
        """Un clic montre la ligne dans son tableau, ou affiche le graphe."""
        groupe, cle = ArbreEtabli.cle_de(element)
        if cle is None:
            return
        if groupe == "graphes":
            self.choisir_graphe(cle)
        elif groupe == "sources":
            rang = next((r for r, source in enumerate(self.modele.sources)
                         if source.identifiant == cle), -1)
            self.onglets.setCurrentIndex(0)
            if rang >= 0:
                self.tableau_sources.selectRow(rang)
        elif groupe == "courbes":
            self.onglets.setCurrentIndex(1)
            if cle < self.tableau_courbes.rowCount():
                self.tableau_courbes.selectRow(cle)

    def _remplir_tout(self) -> None:
        self._remplir_graphes()
        self._remplir_sources()
        self._remplir_courbes()
        self._remplir_forme()
        self._tracer_bientot()

    # --- sources ---------------------------------------------------------------

    def choisir_sources(self) -> None:
        chemins, _ = QFileDialog.getOpenFileNames(
            self, tr("Fichiers sources"), self._dossier_dialogue(),
            tr("Tableaux (*.csv *.xlsx);;Tous les fichiers (*.*)"))
        if chemins:
            self.ajouter_sources([Path(c) for c in chemins])

    def ajouter_sources(self, chemins: list[Path]) -> list[str]:
        """Ajoute des sources au modèle et lance leur lecture. Rend leurs identifiants.

        Aucune courbe n'est créée : choisir quoi tracer revient à l'utilisateur (T2).
        """
        if self.autonome:
            self._erreur(tr("Export autonome"),
                         tr("Un export autonome ne relit aucun fichier. Enregistrez-le d'abord "
                            "comme modèle ordinaire (« Enregistrer sous »)."))
            return []
        identifiants = []
        for chemin in chemins:
            if self.dossier_depart is None:
                self.dossier_depart = Path(chemin).parent
            source = self.modele.ajouter_source(Path(chemin))
            identifiants.append(source.identifiant)
            self.lire_source(source.identifiant)
        self._marquer_modifie()
        self._remplir_sources()
        self._surveiller()
        return identifiants

    def retirer_source_selectionnee(self) -> None:
        rang = self.tableau_sources.currentRow()
        if rang < 0 or rang >= len(self.modele.sources):
            return
        source = self.modele.sources[rang]
        directes = {c.identifiant for c in self.modele.courbes
                    if c.nature == NATURE_COLONNES and c.source == source.identifiant}
        utilisees = len(directes | self.modele.dependants(directes))
        if utilisees and not self._confirmer(
                tr("Retirer la source"),
                tr("{utilisees} courbe(s) utilisent {name}, directement ou "
                   "par une courbe calculée, et seront retirées.").format(utilisees=utilisees, name=source.chemin.name)):
            return
        self.modele.retirer_source(source.identifiant)
        for dictionnaire in (self.tables, self.erreurs_sources, self._jetons):
            dictionnaire.pop(source.identifiant, None)
        self.en_chargement.discard(source.identifiant)
        self._marquer_modifie()
        self._surveiller()
        self._remplir_tout()

    def lire_source(self, identifiant: str) -> None:
        """Lance la lecture d'une source en tâche de fond (W3)."""
        source = self.modele.source(identifiant)
        if source is None or self.autonome:
            return
        jeton = self._jeton_suivant
        self._jeton_suivant += 1
        self._jetons[identifiant] = jeton
        self.en_chargement.add(identifiant)
        tache = TacheLecture(identifiant, jeton, source)
        tache.terminee.connect(self._lecture_terminee)
        # Méthode de la fenêtre et non lambda : un appelable Python sans objet
        # Qt serait exécuté dans le fil qui émet, c'est-à-dire le fil de
        # lecture, et modifierait la liste pendant que l'interface la lit.
        tache.finished.connect(self._nettoyer_taches)
        self._taches.append(tache)
        tache.start()

    def _nettoyer_taches(self) -> None:
        """Oublie les fils de lecture terminés (dans le fil de l'interface)."""
        restants = []
        for tache in self._taches:
            if tache.isFinished():
                tache.deleteLater()
            else:
                restants.append(tache)
        self._taches = restants

    def _lecture_terminee(self, identifiant: str, jeton: int, table, erreur: str) -> None:
        """Résultat d'une lecture. Ignoré s'il est périmé (W3)."""
        if self._jetons.get(identifiant) != jeton:
            return
        self.en_chargement.discard(identifiant)
        if erreur:
            self.tables.pop(identifiant, None)
            self.erreurs_sources[identifiant] = erreur
        else:
            self.tables[identifiant] = table
            self.erreurs_sources.pop(identifiant, None)
        self._remplir_sources()
        self._remplir_courbes()
        self._tracer_bientot()

    def recharger_tout(self) -> None:
        for source in self.modele.sources:
            self.lire_source(source.identifiant)
        self._remplir_sources()
        self.annoncer(tr("Relecture des sources…"), 3000)

    def attendre_lectures(self, delai_ms: int = 20000) -> bool:
        """Attend la fin de toutes les lectures en cours (tests, exports).

        Les résultats arrivent par des signaux, livrés par la boucle
        d'événements : on la fait tourner pendant l'attente.

        Returns:
            Vrai si tout est lu avant le délai.
        """
        limite = time.monotonic() + delai_ms / 1000.0
        while time.monotonic() < limite:
            QApplication.processEvents()
            if not self.en_chargement and not self._taches:
                return True
            for tache in list(self._taches):
                tache.wait(20)
        return not self.en_chargement

    def _surveiller(self) -> None:
        """Surveille les fichiers des sources (W8)."""
        deja = set(self.surveillance.files())
        voulus = set() if self.autonome else {
            str(s.chemin) for s in self.modele.sources if s.chemin.is_file()}
        if deja - voulus:
            self.surveillance.removePaths(list(deja - voulus))
        if voulus - deja:
            self.surveillance.addPaths(list(voulus - deja))

    def _fichier_modifie(self, chemin: str) -> None:
        for source in self.modele.sources:
            if str(source.chemin) == chemin:
                self._a_relire.add(source.identifiant)
        self._minuteur_relecture.start()

    def _relire_modifiees(self) -> None:
        noms = []
        for identifiant in sorted(self._a_relire):
            source = self.modele.source(identifiant)
            if source is not None:
                noms.append(source.chemin.name)
                self.lire_source(identifiant)
        self._a_relire.clear()
        # Un fichier REMPLACE (supprimé puis recréé, comme le font beaucoup
        # d'outils) sort de la surveillance : on le remet.
        self._surveiller()
        if noms:
            self.annoncer(
                tr("Source modifiée sur le disque, relue : {liste}").format(liste=', '.join(noms)), 8000)

    def _remplir_sources(self) -> None:
        self._remplissage = True
        try:
            tableau = self.tableau_sources
            selection = tableau.currentRow()
            tableau.setRowCount(0)            # voir _remplir_axes_y
            tableau.setRowCount(len(self.modele.sources))
            for rang, source in enumerate(self.modele.sources):
                table = self.tables.get(source.identifiant)
                element = QTableWidgetItem(source.chemin.name)
                element.setToolTip(str(source.chemin))
                tableau.setItem(rang, S_FICHIER, element)
                xlsx = source.chemin.suffix.lower() == ".xlsx"

                feuille = QComboBox()
                if xlsx and table is not None and table.feuilles:
                    for nom in table.feuilles:
                        feuille.addItem(nom, nom)
                    feuille.setCurrentIndex(max(0, feuille.findData(table.feuille)))
                elif xlsx:
                    feuille.addItem(source.feuille or tr("(première)"), source.feuille)
                else:
                    feuille.addItem("—", None)
                feuille.setEnabled(xlsx and not self.autonome)
                feuille.currentIndexChanged.connect(
                    lambda _i, i=source.identifiant, w=feuille: self._lecture_reglee(i, "feuille", w.currentData()))
                tableau.setCellWidget(rang, S_FEUILLE, feuille)

                for colonne, choix, attribut in ((S_SEPARATEUR, CHOIX_SEPARATEURS, "separateur"),
                                                 (S_DECIMALE, CHOIX_DECIMALES, "decimale")):
                    liste = QComboBox()
                    for texte, code in choix:
                        liste.addItem(tr(texte), code)  # LG8-ok
                    liste.setCurrentIndex(max(0, liste.findData(getattr(source, attribut))))
                    liste.setEnabled(not self.autonome and not (xlsx and attribut == "separateur"))
                    liste.currentIndexChanged.connect(
                        lambda _i, i=source.identifiant, a=attribut, w=liste:
                        self._lecture_reglee(i, a, w.currentData()))
                    tableau.setCellWidget(rang, colonne, liste)

                etat = QTableWidgetItem(self._etat_source(source.identifiant))
                etat.setToolTip("\n".join(table.avertissements) if table else
                                self.erreurs_sources.get(source.identifiant, ""))
                if source.identifiant in self.erreurs_sources:
                    etat.setForeground(QColor(hub_theme.courant().erreur_texte))
                tableau.setItem(rang, S_ETAT, etat)
            tableau.resizeColumnsToContents()
            if 0 <= selection < tableau.rowCount():
                tableau.selectRow(selection)
        finally:
            self._remplissage = False
        self._remplir_arbre()

    def _etat_source(self, identifiant: str) -> str:
        if identifiant in self.en_chargement:
            return tr("lecture en cours…")
        if identifiant in self.erreurs_sources:
            return tr("ERREUR : {erreur}").format(erreur=self.erreurs_sources[identifiant])
        table = self.tables.get(identifiant)
        if table is None:
            return tr("non lue")
        texte = table.description()
        if self.autonome:
            origine = self.origines.get(identifiant, {})
            empreinte = origine.get("sha256", "")
            texte += (tr(" — données intégrées, origine {chemin}").format(chemin=origine.get('chemin', '?'))
                      + (tr(", SHA-256 {empreinte}…").format(empreinte=empreinte[:12]) if empreinte else ""))
        return texte

    def _lecture_reglee(self, identifiant: str, attribut: str, valeur) -> None:
        """L'utilisateur impose un réglage de lecture (T3) : on relit."""
        if self._remplissage:
            return
        source = self.modele.source(identifiant)
        if source is None or getattr(source, attribut) == valeur:
            return
        setattr(source, attribut, valeur)
        self._marquer_modifie()
        self.lire_source(identifiant)
        # Différé : ce gestionnaire est appelé par une liste que le
        # remplissage va détruire ; la détruire pendant son propre signal
        # fait planter Qt.
        QTimer.singleShot(0, self._remplir_sources)

    # --- courbes ---------------------------------------------------------------

    def methode_par_defaut(self) -> str:
        """Méthode de dérivée proposée aux nouvelles courbes (W9)."""
        try:
            return self.preferences.get("courbes_methode_derivee")
        except ErreurSimulHub:
            return METHODES_DERIVEE[0]

    def ajouter_courbe(self) -> None:
        """Nouvelle courbe « colonnes » sur la source sélectionnée (ou la première).

        Colonnes 1 et 2 par défaut, simplement pour avoir quelque chose à
        modifier : ce n'est pas une interprétation des noms (T2).
        """
        if not self.modele.sources:
            self._erreur(tr("Aucune source"), tr("Ajoutez d'abord un fichier source."))
            return
        rang = self.tableau_sources.currentRow()
        source = (self.modele.sources[rang] if 0 <= rang < len(self.modele.sources)
                  else self.modele.sources[0])
        table = self.tables.get(source.identifiant)
        if table is not None and table.colonnes:
            x = RefColonne(table.colonnes[0], 0)
            iy = 1 if len(table.colonnes) > 1 else 0
            y = RefColonne(table.colonnes[iy], iy)
        else:
            x = RefColonne(NOM_LIGNE, INDICE_LIGNE)
            y = RefColonne("Colonne 1", 0)
        self.modele.ajouter_courbe(Courbe(source=source.identifiant, x=x, y=y,
                                          methode_derivee=self.methode_par_defaut()))
        self._apres_changement_courbes(len(self.modele.courbes) - 1)

    def ajouter_courbe_calculee(self) -> None:
        """Nouvelle courbe « opération », puis sa boîte de définition.

        A = la courbe sélectionnée (ou la première), B = la suivante. Annuler
        la boîte retire la courbe qui vient d'être créée.
        """
        if not self.modele.courbes:
            self._erreur(tr("Aucune courbe"), tr("Une courbe calculée combine deux courbes : "
                                             "ajoutez-en d'abord au moins une."))
            return
        rang = self.tableau_courbes.currentRow()
        a = self.modele.courbes[rang if 0 <= rang < len(self.modele.courbes) else 0]
        autres = [c for c in self.modele.courbes if c is not a]
        b = autres[0] if autres else a
        nouvelle = self.modele.ajouter_courbe(Courbe(
            nature=NATURE_OPERATION, a=a.identifiant, b=b.identifiant,
            methode_derivee=self.methode_par_defaut()))
        position = len(self.modele.courbes) - 1
        self._apres_changement_courbes(position)
        if not self.editer_definition(position):
            self.modele.retirer_courbes({nouvelle.identifiant})
            self._apres_changement_courbes(-1)

    def dupliquer_courbe(self) -> None:
        rang = self.tableau_courbes.currentRow()
        if not 0 <= rang < len(self.modele.courbes):
            return
        modele = self.modele.courbes[rang]
        copie = dataclasses.replace(modele, identifiant="",
                                    x=RefColonne(modele.x.nom, modele.x.indice),
                                    y=RefColonne(modele.y.nom, modele.y.indice))
        self.modele.ajouter_courbe(copie, rang + 1)
        self._apres_changement_courbes(rang + 1)

    def retirer_courbe(self) -> None:
        """Retire la courbe sélectionnée, et celles qui en dépendent (W10)."""
        rang = self.tableau_courbes.currentRow()
        if not 0 <= rang < len(self.modele.courbes):
            return
        courbe = self.modele.courbes[rang]
        dependants = self.modele.dependants({courbe.identifiant})
        if dependants and not self._confirmer(
                tr("Retirer la courbe"),
                tr("Ces courbes calculées dépendent de {identifiant} et seront "
                   "retirées aussi : {liste}.").format(identifiant=courbe.identifiant, liste=', '.join(sorted(dependants)))):
            return
        self.modele.retirer_courbes({courbe.identifiant})
        self._apres_changement_courbes(min(rang, len(self.modele.courbes) - 1))

    def deplacer_courbe(self, sens: int) -> None:
        """L'ordre des courbes est celui de la légende et des couleurs automatiques."""
        rang = self.tableau_courbes.currentRow()
        cible = rang + sens
        courbes = self.modele.courbes
        if 0 <= rang < len(courbes) and 0 <= cible < len(courbes):
            courbes[rang], courbes[cible] = courbes[cible], courbes[rang]
            self._apres_changement_courbes(cible)

    def _apres_changement_courbes(self, rang_selectionne: int) -> None:
        self._marquer_modifie()
        self._remplir_courbes()
        if rang_selectionne >= 0:
            self.tableau_courbes.selectRow(rang_selectionne)
        self._tracer_bientot()

    def remplacer_courbe(self, rang: int, courbe: Courbe) -> None:
        """Met une courbe modifiée par une boîte à la place de l'ancienne."""
        self.modele.courbes[rang] = courbe
        self._apres_changement_courbes(rang)

    def editer_definition(self, rang: int) -> bool:
        """Ouvre la boîte de définition. Rend vrai si l'utilisateur a validé."""
        if not 0 <= rang < len(self.modele.courbes):
            return False
        boite = DialogueDefinition(self, self.modele, self.tables, self.modele.courbes[rang])
        if boite.exec() != QDialog.Accepted:
            return False
        self.remplacer_courbe(rang, boite.lire())
        return True

    def editer_traitement(self, rang: int) -> bool:
        """Ouvre la boîte de traitement. Rend vrai si l'utilisateur a validé."""
        if not 0 <= rang < len(self.modele.courbes):
            return False
        boite = DialogueTraitement(self, self.modele.courbes[rang])
        if boite.exec() != QDialog.Accepted:
            return False
        self.remplacer_courbe(rang, boite.lire())
        return True

    def _bouton_resume(self, texte: str, action) -> QPushButton:
        """Bouton plat qui affiche un résumé et ouvre une boîte au clic."""
        bouton = QPushButton(texte)
        bouton.setFlat(True)
        bouton.setStyleSheet("text-align: left; padding: 0 4px;")
        bouton.setToolTip(texte)
        bouton.clicked.connect(action)
        return bouton

    def _remplir_courbes(self) -> None:
        self._remplissage = True
        try:
            tableau = self.tableau_courbes
            selection = tableau.currentRow()
            tableau.setRowCount(0)            # voir _remplir_axes_y
            tableau.setRowCount(len(self.modele.courbes))
            for rang, courbe in enumerate(self.modele.courbes):
                visible = QTableWidgetItem()
                visible.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                visible.setCheckState(Qt.Checked if courbe.visible else Qt.Unchecked)
                tableau.setItem(rang, C_VISIBLE, visible)

                identifiant = QTableWidgetItem(courbe.identifiant)
                identifiant.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                tableau.setItem(rang, C_ID, identifiant)

                definition = hub_courbes.resume_definition(courbe, self.modele)
                if courbe.nature == NATURE_COLONNES and courbe.source in self.tables:
                    # Une colonne introuvable se voit dès le tableau (T4).
                    table = self.tables[courbe.source]
                    for ref in (courbe.x, courbe.y):
                        try:
                            hub_courbes.resoudre_colonne(table, ref)
                        except hub_courbes.ErreurCourbes:
                            definition = "⚠ " + definition
                            break
                tableau.setCellWidget(rang, C_DEFINITION, self._bouton_resume(
                    definition, lambda _=False, r=rang: self.editer_definition(r)))
                tableau.setItem(rang, C_LIBELLE, QTableWidgetItem(courbe.libelle))
                choix_graphe = QComboBox()
                for graphe in self.modele.graphes:
                    choix_graphe.addItem(graphe.nom_affiche, graphe.identifiant)
                choix_graphe.setCurrentIndex(max(0, choix_graphe.findData(courbe.graphe)))
                choix_graphe.currentIndexChanged.connect(
                    lambda _i, r=rang: self._ligne_modifiee(r))
                tableau.setCellWidget(rang, C_GRAPHE, choix_graphe)
                # Les axes proposés sont ceux du graphe DE LA COURBE (T15).
                graphe_courbe = self.modele.graphe(courbe.graphe) or self.modele.graphe_actif
                choix_axe = QComboBox()
                for axe in graphe_courbe.axes_y:
                    choix_axe.addItem(f"{axe.identifiant} {axe.libelle}".strip(), axe.identifiant)
                choix_axe.setCurrentIndex(max(0, choix_axe.findData(courbe.axe)))
                choix_axe.currentIndexChanged.connect(lambda _i, r=rang: self._ligne_modifiee(r))
                tableau.setCellWidget(rang, C_AXE, choix_axe)
                tableau.setCellWidget(rang, C_TRAITEMENT, self._bouton_resume(
                    hub_courbes.resume_traitement(courbe),
                    lambda _=False, r=rang: self.editer_traitement(r)))

                couleur = QTableWidgetItem(courbe.couleur)
                if courbe.couleur and is_color_like(courbe.couleur):
                    couleur.setBackground(QColor(courbe.couleur))
                tableau.setItem(rang, C_COULEUR, couleur)

                style = QComboBox()
                for code, texte in STYLES:
                    style.addItem(tr(texte), code)  # LG8-ok
                style.setCurrentIndex(max(0, style.findData(courbe.style)))
                style.currentIndexChanged.connect(lambda _i, r=rang: self._ligne_modifiee(r))
                tableau.setCellWidget(rang, C_STYLE, style)
                tableau.setItem(rang, C_EPAISSEUR, QTableWidgetItem(_texte_nombre(courbe.epaisseur)))
                if courbe.graphe != self.modele.graphe_actif.identifiant:
                    # W14 : courbe d'un autre graphe, écrite en gris.
                    for colonne in (C_ID, C_LIBELLE, C_EPAISSEUR):
                        tableau.item(rang, colonne).setForeground(QColor(gris_autre_graphe()))
            tableau.resizeColumnsToContents()
            for colonne in (C_DEFINITION, C_TRAITEMENT):
                tableau.setColumnWidth(colonne, min(tableau.columnWidth(colonne), 320))
            if 0 <= selection < tableau.rowCount():
                tableau.selectRow(selection)
        finally:
            self._remplissage = False
        self._remplir_arbre()

    def _ligne_modifiee(self, rang: int) -> None:
        """Relit dans le modèle les cellules modifiables directement du tableau."""
        if self._remplissage or not 0 <= rang < len(self.modele.courbes):
            return
        tableau = self.tableau_courbes
        courbe = self.modele.courbes[rang]
        element = tableau.item(rang, C_VISIBLE)
        if element is not None:
            courbe.visible = element.checkState() == Qt.Checked
        element = tableau.item(rang, C_LIBELLE)
        courbe.libelle = element.text().strip() if element is not None else ""
        element = tableau.item(rang, C_COULEUR)
        courbe.couleur = element.text().strip() if element is not None else ""
        style = tableau.cellWidget(rang, C_STYLE)
        courbe.style = (style.currentData() if style is not None else None) or "-"
        choix_axe = tableau.cellWidget(rang, C_AXE)
        if choix_axe is not None and choix_axe.currentData():
            courbe.axe = choix_axe.currentData()
        choix_graphe = tableau.cellWidget(rang, C_GRAPHE)
        if choix_graphe is not None and choix_graphe.currentData() \
                and choix_graphe.currentData() != courbe.graphe:
            self.modele.deplacer_vers_graphe(courbe, choix_graphe.currentData())
            # Axes proposés et gris à refaire. Différé : on est dans un signal
            # d'un widget de ce tableau, qu'il ne faut pas détruire maintenant.
            QTimer.singleShot(0, self._remplir_courbes)
        element = tableau.item(rang, C_EPAISSEUR)
        texte = element.text() if element is not None else ""
        try:
            valeur = _nombre_saisi(texte)
            if not valeur > 0:
                raise ValueError
            courbe.epaisseur = valeur
        except ValueError:
            self.annoncer(
                tr("Épaisseur « {texte} » invalide : valeur précédente conservée.").format(texte=texte), 6000)
        self._marquer_modifie()
        self._tracer_bientot()
        # W18 : l'arbre suit (différé : on peut être dans un signal de l'arbre).
        QTimer.singleShot(0, self._remplir_arbre)

    def _double_clic_courbe(self, rang: int, colonne: int) -> None:
        if colonne != C_COULEUR or not 0 <= rang < len(self.modele.courbes):
            return
        actuelle = self.modele.courbes[rang].couleur
        choix = QColorDialog.getColor(QColor(actuelle) if actuelle else QColor("#1f77b4"),  # H1 : donnée (couleur C0 de matplotlib)
                                      self, tr("Couleur de la courbe"))
        if choix.isValid():
            self.tableau_courbes.item(rang, C_COULEUR).setText(choix.name())

    # --- graphes (VERSION 1.4, W14) ------------------------------------------

    def _remplir_graphes(self) -> None:
        """Onglets des graphes, sur le graphe actif."""
        barre = self.onglets_graphes
        barre.blockSignals(True)
        try:
            while barre.count():
                barre.removeTab(0)
            for graphe in self.modele.graphes:
                index = barre.addTab(graphe.nom_affiche)
                barre.setTabData(index, graphe.identifiant)
            actif = self.modele.graphe_actif.identifiant
            for index in range(barre.count()):
                if barre.tabData(index) == actif:
                    barre.setCurrentIndex(index)
        finally:
            barre.blockSignals(False)
        self.bouton_retirer_graphe.setEnabled(len(self.modele.graphes) > 1)
        self._remplir_arbre()

    def choisir_graphe(self, identifiant: str) -> None:
        """Affiche un graphe. N'est pas une modification du modèle (W14)."""
        if self.modele.graphe(identifiant) is None:
            return
        self.modele.actif = identifiant
        self._remplir_graphes()
        self._remplir_forme()
        self._remplir_courbes()
        self._tracer_bientot()

    def _graphe_choisi(self, index: int) -> None:
        identifiant = self.onglets_graphes.tabData(index)
        if identifiant and identifiant != self.modele.actif:
            self.choisir_graphe(identifiant)

    def ajouter_graphe(self, nom: str = "") -> Graphe:
        """Nouveau graphe, affiché aussitôt."""
        graphe = self.modele.ajouter_graphe(nom if isinstance(nom, str) else "")
        self._marquer_modifie()
        self.choisir_graphe(graphe.identifiant)
        self.annoncer(
            tr("{nom_affiche} créé : placez-y des courbes par la colonne « Graphe » "
               "de l'onglet Courbes, ou créez un spectre.").format(nom_affiche=graphe.nom_affiche), 8000)
        return graphe

    def retirer_graphe(self) -> None:
        """Retire le graphe affiché ; ses courbes passent, masquées, dans le premier (T15)."""
        graphe = self.modele.graphe_actif
        if len(self.modele.graphes) < 2:
            return
        nombre = len(self.modele.courbes_du_graphe(graphe.identifiant))
        refuge = next(g for g in self.modele.graphes if g is not graphe).nom_affiche
        if nombre and not self._confirmer(
                tr("Retirer le graphe"),
                tr("{nom_affiche} contient {nombre} courbe(s). Elles ne seront pas "
                   "supprimées : elles passeront, masquées, dans « {refuge} ».").format(nom_affiche=graphe.nom_affiche, nombre=nombre, refuge=refuge)):
            return
        self.modele.retirer_graphe(graphe.identifiant)
        self._marquer_modifie()
        self.choisir_graphe(self.modele.actif)

    def _graphe_des_spectres(self) -> tuple[Graphe, bool]:
        """Graphe où ranger un nouveau spectre (W15), et s'il vient d'être créé."""
        for graphe in self.modele.graphes:
            courbes = self.modele.courbes_du_graphe(graphe.identifiant)
            if courbes and all(hub_courbes.domaine(self.modele, c.identifiant)
                               == hub_courbes.DOMAINE_FREQUENCE for c in courbes):
                return graphe, False
        graphe = self.modele.ajouter_graphe(tr("Spectre"))
        graphe.axe_x.libelle = tr("Fréquence [Hz]")
        # Un spectre unilatéral commence à 0 Hz : sans borne, matplotlib ajoute
        # une marge et montre des fréquences négatives qui n'existent pas.
        graphe.axe_x.minimum = 0.0
        return graphe, True

    def ajouter_spectre(self) -> None:
        """Spectre de la courbe sélectionnée (ou de la première), dans un graphe
        de spectres, puis sa boîte de définition (W15)."""
        if not self.modele.courbes:
            self._erreur(tr("Aucune courbe"), tr("Un spectre analyse une courbe : ajoutez-en "
                                             "d'abord au moins une."))
            return
        rang = self.tableau_courbes.currentRow()
        analysee = self.modele.courbes[rang if 0 <= rang < len(self.modele.courbes) else 0]
        graphe, cree = self._graphe_des_spectres()
        nouvelle = self.modele.ajouter_courbe(Courbe(
            nature=NATURE_SPECTRE, a=analysee.identifiant, graphe=graphe.identifiant,
            temps_en_s=analysee.temps_en_s, methode_derivee=self.methode_par_defaut()))
        position = len(self.modele.courbes) - 1
        self._marquer_modifie()
        self.choisir_graphe(graphe.identifiant)
        self.tableau_courbes.selectRow(position)
        if not self.editer_definition(position):
            self.modele.retirer_courbes({nouvelle.identifiant})
            if cree:
                self.modele.retirer_graphe(graphe.identifiant)
            self.choisir_graphe(analysee.graphe)

    def ouvrir_a_propos(self) -> None:
        DialogueAPropos(self).exec()

    # --- préférences (W9) --------------------------------------------------------

    def choisir_preferences(self) -> None:
        boite = DialoguePreferences(self, self.methode_par_defaut())
        if boite.exec() == QDialog.Accepted:
            self.enregistrer_preferences(boite.choix_methode.currentData())

    def enregistrer_preferences(self, methode: str) -> None:
        """Enregistre la méthode de dérivée proposée, par hub_reglages (W1, R9)."""
        try:
            self.preferences.definir("courbes_methode_derivee", methode)
            self.preferences.enregistrer()
        except ErreurSimulHub as erreur:
            self._erreur(tr("Préférences non enregistrées"), str(erreur))
            return
        self.annoncer(
            tr("Méthode de dérivée proposée : {methode}.").format(
                methode=tr(LIBELLES_METHODES[methode])  # LG8-ok
                if methode in LIBELLES_METHODES else methode), 6000)

    # --- mise en forme ---------------------------------------------------------

    def _remplir_forme(self) -> None:
        self._remplissage = True
        try:
            m = self.modele
            self.saisie_nom_graphe.setText(m.graphe_actif.nom)
            self.saisie_titre.setText(m.titre)
            for nom, axe in (("x", m.axe_x),):
                libelle, minimum, maximum, log = self.saisies_axes[nom]
                libelle.setText(axe.libelle)
                minimum.setText("" if axe.minimum is None else _texte_nombre(axe.minimum))
                maximum.setText("" if axe.maximum is None else _texte_nombre(axe.maximum))
                log.setChecked(axe.log)
            self._remplir_axes_y()
            self.case_grille.setChecked(m.grille)
            self.case_zeros.setChecked(m.aligner_zeros)
            self.case_legende.setChecked(m.legende)
            self.choix_position.setCurrentIndex(max(0, self.choix_position.findData(m.position_legende)))
            self.saisie_largeur.setValue(m.export.largeur_cm)
            self.saisie_hauteur.setValue(m.export.hauteur_cm)
            self.saisie_dpi.setValue(m.export.dpi)
            self.choix_csv_separateur.setCurrentIndex(
                max(0, self.choix_csv_separateur.findData(m.export.csv_separateur)))
            self.choix_csv_decimale.setCurrentIndex(
                max(0, self.choix_csv_decimale.findData(m.export.csv_decimale)))
        finally:
            self._remplissage = False

    def _forme_modifiee(self, *_args) -> None:
        if self._remplissage:
            return
        m = self.modele
        nom = self.saisie_nom_graphe.text().strip()
        if nom != m.graphe_actif.nom:
            m.graphe_actif.nom = nom
            self._remplir_graphes()
            self._remplir_courbes()
        m.titre = self.saisie_titre.text()
        for nom, axe in (("x", m.axe_x),):
            libelle, minimum, maximum, log = self.saisies_axes[nom]
            axe.libelle = libelle.text()
            for champ, attribut in ((minimum, "minimum"), (maximum, "maximum")):
                texte = champ.text().strip()
                if not texte:
                    setattr(axe, attribut, None)
                    continue
                try:
                    setattr(axe, attribut, _nombre_saisi(texte))
                except ValueError:
                    self.annoncer(
                        tr("Borne {axe} « {texte} » invalide : ignorée.").format(axe=nom.upper(), texte=texte), 6000)
            axe.log = log.isChecked()
        m.grille = self.case_grille.isChecked()
        m.aligner_zeros = self.case_zeros.isChecked()
        m.legende = self.case_legende.isChecked()
        m.position_legende = self.choix_position.currentData()
        m.export.largeur_cm = float(self.saisie_largeur.value())
        m.export.hauteur_cm = float(self.saisie_hauteur.value())
        m.export.dpi = int(self.saisie_dpi.value())
        m.export.csv_separateur = self.choix_csv_separateur.currentData()
        m.export.csv_decimale = self.choix_csv_decimale.currentData()
        self._marquer_modifie()
        self._tracer_bientot()

    # --- axes Y (VERSION 1.2, T12) ---------------------------------------------

    def _remplir_axes_y(self) -> None:
        """Tableau des axes Y. Appelée pendant un remplissage (_remplissage vrai)."""
        tableau = self.tableau_axes
        tableau.blockSignals(True)
        try:
            # Vidé d'abord : setRowCount seul garde les widgets de cellule des
            # lignes conservées, et un ancien widget pouvait réapparaître dans
            # une autre colonne après ajout ou retrait d'un axe.
            tableau.setRowCount(0)
            tableau.setRowCount(len(self.modele.axes_y))
            for rang, axe in enumerate(self.modele.axes_y):
                identifiant = QTableWidgetItem(axe.identifiant)
                identifiant.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                tableau.setItem(rang, A_ID, identifiant)
                cote = QComboBox()
                for code, texte in COTES:
                    cote.addItem(tr(texte), code)  # LG8-ok
                cote.setCurrentIndex(max(0, cote.findData(axe.cote)))
                cote.currentIndexChanged.connect(self._axes_y_modifies)
                tableau.setCellWidget(rang, A_COTE, cote)
                tableau.setItem(rang, A_LIBELLE, QTableWidgetItem(axe.libelle))
                for colonne, valeur in ((A_MIN, axe.minimum), (A_MAX, axe.maximum)):
                    tableau.setItem(rang, colonne, QTableWidgetItem(
                        "" if valeur is None else _texte_nombre(valeur)))
                log = QTableWidgetItem()
                log.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                log.setCheckState(Qt.Checked if axe.log else Qt.Unchecked)
                tableau.setItem(rang, A_LOG, log)
                grille = QComboBox()
                if axe.identifiant == "y1":
                    # La grille de y1 est la grille principale (case « Grille »).
                    grille.addItem(tr("grille principale"), None)
                    grille.setEnabled(False)
                else:
                    for code, texte in LIBELLES_GRILLES:
                        grille.addItem(tr(texte), code)  # LG8-ok
                    grille.setCurrentIndex(max(0, grille.findData(axe.grille)))
                    grille.currentIndexChanged.connect(self._axes_y_modifies)
                tableau.setCellWidget(rang, A_GRILLE, grille)
        finally:
            tableau.blockSignals(False)

    def _axes_y_modifies(self, *_args) -> None:
        """Relit le tableau des axes Y dans le modèle."""
        if self._remplissage:
            return
        tableau = self.tableau_axes
        for rang, axe in enumerate(self.modele.axes_y):
            if rang >= tableau.rowCount():
                break
            cote = tableau.cellWidget(rang, A_COTE)
            if cote is not None:
                axe.cote = cote.currentData() or "gauche"
            element = tableau.item(rang, A_LIBELLE)
            axe.libelle = element.text() if element is not None else ""
            for colonne, attribut in ((A_MIN, "minimum"), (A_MAX, "maximum")):
                element = tableau.item(rang, colonne)
                texte = element.text().strip() if element is not None else ""
                if not texte:
                    setattr(axe, attribut, None)
                    continue
                try:
                    setattr(axe, attribut, _nombre_saisi(texte))
                except ValueError:
                    self.annoncer(
                        tr("Borne de {identifiant} « {texte} » invalide : ignorée.").format(identifiant=axe.identifiant, texte=texte), 6000)
            element = tableau.item(rang, A_LOG)
            axe.log = element is not None and element.checkState() == Qt.Checked
            grille = tableau.cellWidget(rang, A_GRILLE)
            if grille is not None and grille.currentData():
                axe.grille = grille.currentData()
        self._marquer_modifie()
        self._tracer_bientot()

    def ajouter_axe_y(self) -> None:
        try:
            axe = self.modele.ajouter_axe_y()
        except ErreurSimulHub as erreur:
            self._erreur(tr("Axe Y"), str(erreur))
            return
        self._marquer_modifie()
        self._remplir_forme()
        self._remplir_courbes()
        self.annoncer(
            tr("Axe {identifiant} ajouté : choisissez-le dans la colonne « Axe Y » "
               "des courbes qui doivent l'utiliser.").format(identifiant=axe.identifiant), 8000)

    def retirer_axe_y(self) -> None:
        rang = self.tableau_axes.currentRow()
        if not 0 <= rang < len(self.modele.axes_y):
            return
        axe = self.modele.axes_y[rang]
        try:
            deplacees = self.modele.retirer_axe_y(axe.identifiant)
        except ErreurSimulHub as erreur:
            self._erreur(tr("Axe Y"), str(erreur))
            return
        self._marquer_modifie()
        self._remplir_forme()
        self._remplir_courbes()
        self._tracer_bientot()
        if deplacees:
            self.annoncer(
                tr("{deplacees} courbe(s) ramenée(s) sur l'axe y1.").format(deplacees=deplacees), 8000)

    def figer_zoom(self) -> None:
        """Recopie les limites affichées dans le modèle, axe par axe (W6, W11)."""
        axes_mpl = getattr(self.figure, "simulhub_axes", None)
        if not axes_mpl:
            return
        principal = axes_mpl["y1"]
        (self.modele.axe_x.minimum, self.modele.axe_x.maximum) = (
            float(v) for v in principal.get_xlim())
        for identifiant, mpl in axes_mpl.items():
            axe = self.modele.axe(identifiant)
            if axe is None:
                continue
            if identifiant != "y1" and axe.grille == hub_courbes.GRILLE_ALIGNEE:
                # W13 : ses bornes se déduisent de y1 ; les figer le ferait
                # passer en pointillés (T14).
                continue
            (axe.minimum, axe.maximum) = (float(v) for v in mpl.get_ylim())
        self._remplir_forme()
        self._marquer_modifie()
        self._tracer_bientot()

    # --- calcul et tracé -------------------------------------------------------

    def series(self) -> tuple[list[SerieCalculee], list[str]]:
        """Séries calculées et messages, à partir du modèle et des tables lues."""
        return hub_courbes.calculer(self.modele, self.tables)

    def _theme_change(self, _effectif: str) -> None:
        """Le thème a changé (W17) : tableaux et tracé à repeindre.

        Seulement si la fenêtre est visible. Une fenêtre masquée sera
        repeinte à sa réapparition (showEvent) : inutile de relancer tout le
        remplissage, lectures de sources comprises, pour une fenêtre que
        personne ne regarde.
        """
        if self.isVisible():
            self._remplir_tout()
        else:
            self._theme_en_attente = True

    def showEvent(self, evenement) -> None:  # noqa: N802 — nom imposé par Qt
        super().showEvent(evenement)
        if getattr(self, "_theme_en_attente", False):
            self._theme_en_attente = False
            self._remplir_tout()

    def calculer_et_dessiner(self) -> None:
        """Recalcule toutes les séries et redessine (W4 : tout est dit)."""
        messages = []
        for source in self.modele.sources:
            nom = source.chemin.name
            if source.identifiant in self.erreurs_sources:
                messages.append(f"{nom} : {self.erreurs_sources[source.identifiant]}")
            table = self.tables.get(source.identifiant)
            if table is not None:
                messages.extend(f"{nom} : {m}" for m in table.avertissements)
        series, messages_calcul = self.series()
        messages.extend(messages_calcul)
        graphe = self.modele.graphe_actif
        # W17 : le tracé À L'ECRAN prend les réglages du thème. Le contexte ne
        # dure que le temps du tracé : les rcParams globaux, que l'export lit,
        # ne sont jamais modifiés (H3).
        reglages = hub_theme.parametres_matplotlib()
        self.figure.set_facecolor(reglages.get("figure.facecolor", "white"))
        with matplotlib.rc_context(reglages):
            messages.extend(dessiner(self.figure, graphe,
                                     hub_courbes.series_du_graphe(series, graphe.identifiant)))
        self.canevas.draw_idle()
        self.messages = messages
        self.zone_messages.setPlainText("\n".join(messages))
        self.zone_messages.setVisible(bool(messages))

    # --- modèles ---------------------------------------------------------------

    def nouveau(self) -> None:
        if not self._peut_abandonner():
            return
        self._charger(hub_courbes.ModeleOuvert(modele=Modele()), None)

    def choisir_modele(self) -> None:
        chemin, _ = QFileDialog.getOpenFileName(
            self, tr("Ouvrir un modèle de tracé"), self._dossier_dialogue(),
            tr("Modèles de courbes (*{EXTENSION_MODELE});;Tous les fichiers (*.*)").format(EXTENSION_MODELE=hub_courbes.EXTENSION_MODELE))
        if chemin:
            self.ouvrir_modele(Path(chemin))

    def ouvrir_modele(self, chemin: Path, sans_question: bool = False) -> bool:
        """Ouvre un modèle ou un export autonome (W8). Rend vrai en cas de succès."""
        if not sans_question and not self._peut_abandonner():
            return False
        try:
            ouvert = hub_courbes.ouvrir_modele(chemin)
        except ErreurSimulHub as erreur:
            self._erreur(tr("Ouverture du modèle impossible"), str(erreur))
            return False
        self._charger(ouvert, Path(chemin))
        return True

    def _charger(self, ouvert, chemin: Path | None) -> None:
        """Remplace le modèle courant et relit ses sources."""
        # Jetons oubliés : toute lecture en cours devient périmée (W3).
        self._jetons.clear()
        self.en_chargement.clear()
        self.modele = ouvert.modele
        self.chemin_modele = chemin
        self.autonome = ouvert.autonome
        self.origines = dict(ouvert.origines)
        self.tables = dict(ouvert.tables_integrees)
        self.erreurs_sources = {}
        self.modifie = False
        if chemin is not None:
            self.dossier_depart = chemin.parent
        if not self.autonome:
            for source in self.modele.sources:
                self.lire_source(source.identifiant)
        self._surveiller()
        self._remplir_tout()
        self._mettre_titre()

    def enregistrer(self) -> bool:
        if self.autonome or self.chemin_modele is None:
            return self.enregistrer_sous()
        return self._ecrire_modele(self.chemin_modele, remplacer=True)

    def enregistrer_sous(self) -> bool:
        propose = (str(self.chemin_modele) if self.chemin_modele else
                   str(Path(self._dossier_dialogue() or ".") / f"courbes{hub_courbes.EXTENSION_MODELE}"))
        chemin, _ = QFileDialog.getSaveFileName(
            self, tr("Enregistrer le modèle de tracé"), propose,
            tr("Modèles de courbes (*{EXTENSION_MODELE})").format(EXTENSION_MODELE=hub_courbes.EXTENSION_MODELE),
            options=QFileDialog.DontConfirmOverwrite)
        if not chemin:
            return False
        destination = self._avec_extension(Path(chemin), hub_courbes.EXTENSION_MODELE)
        remplacer = False
        if destination.exists():
            if not self._confirmer(tr("Remplacer le modèle ?"),
                                   tr("{name} existe déjà. Le remplacer ?\n\n"
                                      "Seul un modèle de courbes peut être remplacé ; "
                                      "tout autre fichier est protégé.").format(name=destination.name)):
                return False
            remplacer = True
        return self._ecrire_modele(destination, remplacer)

    def enregistrer_modele_vers(self, destination: Path, remplacer: bool = False) -> Path:
        """Ecrit le modèle en `destination` (W1, A9). Lève ErreurSimulHub en cas de refus.

        Un export autonome enregistré ainsi devient un modèle ORDINAIRE : il
        désigne les fichiers d'origine, et sera relu depuis eux.
        """
        destination = Path(destination)
        contenu = hub_courbes.octets_modele(self.modele, destination)
        if remplacer:
            return remplacer_modele_courbes(destination, contenu, hub_courbes.FORMAT_MODELE)
        return ecrire_fichier_neuf(destination, contenu)

    def _ecrire_modele(self, destination: Path, remplacer: bool) -> bool:
        try:
            ecrit = self.enregistrer_modele_vers(destination, remplacer)
        except ErreurSimulHub as erreur:
            self._erreur(tr("Modèle non enregistré"), str(erreur))
            return False
        if self.autonome:
            # Rouvert depuis le disque : il relit désormais les fichiers d'origine.
            self.ouvrir_modele(ecrit, sans_question=True)
        else:
            self.chemin_modele = ecrit
            self.modifie = False
            self._mettre_titre()
        self.annoncer(tr("Modèle enregistré : {ecrit}").format(ecrit=ecrit), 6000)
        return True

    # --- exports ---------------------------------------------------------------

    @staticmethod
    def _avec_extension(chemin: Path, extension: str) -> Path:
        return chemin if chemin.name.lower().endswith(extension) else chemin.with_name(
            chemin.name + extension)

    def _nom_propose(self, extension: str) -> str:
        base = "courbes"
        if self.chemin_modele is not None:
            base = self.chemin_modele.name[: -len(hub_courbes.EXTENSION_MODELE)] \
                if hub_courbes.est_nom_de_modele(self.chemin_modele) else self.chemin_modele.stem
        return str(Path(self._dossier_dialogue() or ".") / f"{base}{extension}")

    def _choisir_destination(self, titre: str, extension: str,
                             filtre: str) -> tuple[Path, str] | None:
        """Dialogue d'enregistrement SANS confirmation de remplacement de Qt.

        A2 : un export ne remplace jamais rien. Laisser Qt proposer
        « remplacer ? » ferait croire que c'est possible, avant que
        hub_actions ne refuse.
        """
        chemin, filtre_choisi = QFileDialog.getSaveFileName(
            self, titre, self._nom_propose(extension), filtre,
            options=QFileDialog.DontConfirmOverwrite)
        if not chemin:
            return None
        return Path(chemin), filtre_choisi

    def _choisir_portee(self, quoi: str) -> str | None:
        """« actif », « tous » ou None (annulé). Remplaçable dans les tests.

        Pas de question s'il n'y a qu'un graphe.
        """
        if len(self.modele.graphes) < 2:
            return "actif"
        boite = QMessageBox(self)
        boite.setWindowTitle(tr("Exporter {quoi}").format(quoi=quoi))
        boite.setText(tr("Exporter {quoi} du graphe affiché, ou de tous les graphes "
                         "(un fichier par graphe) ?").format(quoi=quoi))
        actif = boite.addButton(tr("Graphe affiché"), QMessageBox.AcceptRole)
        tous = boite.addButton(tr("Tous les graphes"), QMessageBox.AcceptRole)
        boite.addButton(QMessageBox.Cancel)
        boite.exec()
        clique = boite.clickedButton()
        return "actif" if clique is actif else "tous" if clique is tous else None

    def choisir_export_image(self) -> None:
        portee = self._choisir_portee(tr("l'image"))
        if portee is None:
            return
        choix = self._choisir_destination(tr("Exporter l'image"), ".png",
                                          tr("Image PNG (*.png);;Image JPEG (*.jpg *.jpeg)"))
        if choix is None:
            return
        chemin, filtre = choix
        if chemin.suffix.lower() not in (".png", ".jpg", ".jpeg"):
            chemin = chemin.with_name(chemin.name + (".jpg" if "JPEG" in filtre else ".png"))
        if portee == "tous":
            self._executer_exports(lambda: self.exporter_images_tous(chemin))
        else:
            self._executer_export(lambda: self.exporter_image_vers(chemin))

    def choisir_export_csv(self) -> None:
        portee = self._choisir_portee(tr("les courbes en CSV"))
        if portee is None:
            return
        choix = self._choisir_destination(tr("Exporter les courbes en CSV"), ".csv",
                                          tr("Fichier CSV (*.csv)"))
        if choix is None:
            return
        chemin = self._avec_extension(choix[0], ".csv")
        if portee == "tous":
            self._executer_exports(lambda: self.exporter_csv_tous(chemin))
        else:
            self._executer_export(lambda: self.exporter_csv_vers(chemin))

    def choisir_export_autonome(self) -> None:
        horodatage = time.strftime("%Y%m%d_%H%M%S")
        choix = self._choisir_destination(
            tr("Export autonome (données figées)"), f"_{horodatage}{hub_courbes.EXTENSION_MODELE}",
            tr("Modèles de courbes (*{EXTENSION_MODELE})").format(EXTENSION_MODELE=hub_courbes.EXTENSION_MODELE))
        if choix is not None:
            chemin = self._avec_extension(choix[0], hub_courbes.EXTENSION_MODELE)
            self._executer_export(lambda: self.exporter_autonome_vers(chemin))

    def _executer_export(self, export) -> None:
        try:
            ecrit = export()
        except ErreurSimulHub as erreur:
            self._erreur(tr("Export impossible"), str(erreur))
            return
        self.annoncer(tr("Écrit : {ecrit}").format(ecrit=ecrit), 8000)

    def _executer_exports(self, exports) -> None:
        """Comme _executer_export, pour un export qui écrit plusieurs fichiers."""
        try:
            ecrits = exports()
        except ErreurSimulHub as erreur:
            self._erreur(tr("Export impossible"), str(erreur))
            return
        self.annoncer(
            tr("{n} fichier(s) écrit(s) : ").format(n=len(ecrits)) + ", ".join(e.name for e in ecrits), 10000)

    def _series_pour_export(self, graphe: Graphe | None = None) -> list[SerieCalculee]:
        """Séries tracées d'un graphe (par défaut, le graphe affiché)."""
        if self.en_chargement:
            raise hub_courbes.ErreurCourbes(tr("Des sources sont encore en lecture : attendez "
                                               "la fin avant d'exporter."))
        graphe = graphe or self.modele.graphe_actif
        series, _ = self.series()
        series = hub_courbes.series_du_graphe(series, graphe.identifiant)
        if not series:
            raise hub_courbes.ErreurCourbes(tr("Aucune courbe tracée à exporter "
                                               "({nom_affiche}).").format(nom_affiche=graphe.nom_affiche))
        return series

    @staticmethod
    def _octets_image(graphe: Graphe, series: list[SerieCalculee], chemin: Path) -> bytes:
        format_image = "jpeg" if chemin.suffix.lower() in (".jpg", ".jpeg") else "png"
        return rendre_image(graphe, series, format_image)

    @staticmethod
    def _octets_csv(graphe: Graphe, series: list[SerieCalculee], _chemin: Path) -> bytes:
        return hub_courbes.octets_csv(series, graphe.export.csv_separateur,
                                      graphe.export.csv_decimale)

    def exporter_image_vers(self, chemin: Path) -> Path:
        """Image PNG ou JPEG du graphe affiché, selon l'extension (W7, A2)."""
        chemin = Path(chemin)
        graphe = self.modele.graphe_actif
        return ecrire_fichier_neuf(
            chemin, self._octets_image(graphe, self._series_pour_export(graphe), chemin))

    def exporter_csv_vers(self, chemin: Path) -> Path:
        """CSV des courbes tracées du graphe affiché (A2)."""
        graphe = self.modele.graphe_actif
        return ecrire_fichier_neuf(
            Path(chemin), self._octets_csv(graphe, self._series_pour_export(graphe), chemin))

    @staticmethod
    def chemin_par_graphe(base: Path, graphe: Graphe) -> Path:
        """« essai.png » + graphe « Spectre » → « essai_Spectre.png » (W14).

        Vit dans hub_courbes_rendu depuis 1.7 (partagé avec le serveur).
        """
        return _chemin_par_graphe(base, graphe)

    def _exporter_tous(self, base: Path, fabrique) -> list[Path]:
        """Un fichier par graphe qui a des courbes tracées (W14).

        Tout est calculé et tous les noms sont vérifiés AVANT la première
        écriture : un nom déjà pris, ou deux graphes au même nom, et rien
        n'est écrit.

        Raises:
            ErreurCourbes : aucun graphe à exporter, nom déjà pris ou en double.
        """
        if self.en_chargement:
            raise hub_courbes.ErreurCourbes(tr("Des sources sont encore en lecture : attendez "
                                               "la fin avant d'exporter."))
        series, _ = self.series()
        a_ecrire = []
        for graphe in self.modele.graphes:
            du_graphe = hub_courbes.series_du_graphe(series, graphe.identifiant)
            if du_graphe:
                chemin = self.chemin_par_graphe(base, graphe)
                a_ecrire.append((chemin, fabrique(graphe, du_graphe, chemin)))
        if not a_ecrire:
            raise hub_courbes.ErreurCourbes(tr("Aucune courbe tracée à exporter."))
        noms = [c.name.lower() for c, _ in a_ecrire]
        doubles = sorted({n for n in noms if noms.count(n) > 1})
        if doubles:
            raise hub_courbes.ErreurCourbes(
                tr("Deux graphes donnent le même nom de fichier ({liste}) : "
                   "renommez l'un d'eux. Rien n'a été écrit.").format(liste=', '.join(doubles)))
        pris = [c.name for c, _ in a_ecrire if c.exists()]
        if pris:
            raise hub_courbes.ErreurCourbes(
                tr("Ces fichiers existent déjà : {liste}. Un export ne remplace "
                   "jamais un fichier ; rien n'a été écrit.").format(liste=', '.join(pris)))
        return [ecrire_fichier_neuf(chemin, contenu) for chemin, contenu in a_ecrire]

    def exporter_images_tous(self, base: Path) -> list[Path]:
        """Une image par graphe (W7, W14)."""
        return self._exporter_tous(base, self._octets_image)

    def exporter_csv_tous(self, base: Path) -> list[Path]:
        """Un CSV par graphe, chacun avec les réglages CSV de son graphe (W14)."""
        return self._exporter_tous(base, self._octets_csv)

    def exporter_autonome_vers(self, chemin: Path) -> Path:
        """Export autonome : modèle + données brutes + empreintes (T9, A2)."""
        if self.en_chargement:
            raise hub_courbes.ErreurCourbes(tr("Des sources sont encore en lecture : attendez "
                                               "la fin avant d'exporter."))
        contenu = hub_courbes.octets_export_autonome(self.modele, self.tables, Path(chemin))
        return ecrire_fichier_neuf(Path(chemin), contenu)

    # --- questions et fermeture ------------------------------------------------

    def _confirmer(self, titre: str, texte: str) -> bool:
        """Question oui/non. Point unique, remplaçable dans les tests."""
        return QMessageBox.question(self, titre, texte,
                                    QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes

    def _demander_enregistrement(self) -> str:
        """« enregistrer », « abandonner » ou « annuler ». Remplaçable dans les tests."""
        reponse = QMessageBox.question(
            self, tr("Modèle modifié"), tr("Enregistrer les modifications du modèle de tracé ?"),
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        return {QMessageBox.Save: "enregistrer",
                QMessageBox.Discard: "abandonner"}.get(reponse, "annuler")

    def _peut_abandonner(self) -> bool:
        """Vrai si le modèle courant peut être quitté (enregistré ou abandonné)."""
        if not self.modifie or self.autonome:
            return True
        reponse = self._demander_enregistrement()
        if reponse == "enregistrer":
            return self.enregistrer()
        return reponse == "abandonner"

    def _erreur(self, titre: str, message: str) -> None:
        QMessageBox.warning(self, titre, message)

    def closeEvent(self, evenement) -> None:  # noqa: N802 — nom imposé par Qt
        if not self._peut_abandonner():
            evenement.ignore()
            return
        # Un QThread détruit pendant qu'il tourne fait planter l'application.
        self._jetons.clear()
        for tache in list(self._taches):
            tache.wait(10000)
        # W17 : une fenêtre fermée ne doit plus être appelée à chaque
        # changement de thème. Sans cette déconnexion, chaque assistant ouvert
        # puis fermé pendant la session restait abonné au signal global.
        try:
            hub_theme.notificateur.theme_change.disconnect(self._theme_change)
        except (RuntimeError, TypeError):
            pass
        evenement.accept()
        self.fermee.emit()


# =============================================================================
# Lancement autonome
# =============================================================================

def principal(arguments: list[str]) -> int:
    """Ouvre l'assistant hors de SimulHub : modèles et sources passés en argument."""
    application = QApplication.instance() or QApplication(sys.argv)
    # G29 de hub_gui : la langue avant toute fenêtre (R6 : préférences par
    # défaut si le fichier est illisible ; charger() ne lève jamais).
    from bureau.hub_gui_reglages import DOMAINE_LANGUES, DOSSIER_LANGUES
    langue = lire_preferences(Path(__file__).resolve().parents[1] / NOM_CONFIG).get("langue")
    hub_langue.installer(hub_langue.charger(DOSSIER_LANGUES, DOMAINE_LANGUES, langue))
    modeles = [Path(a) for a in arguments if hub_courbes.est_nom_de_modele(Path(a))]
    sources = [Path(a) for a in arguments if not hub_courbes.est_nom_de_modele(Path(a))]
    premier = (sources + modeles)[0] if (sources or modeles) else None
    fenetre = AssistantCourbes(
        dossier_depart=premier.parent if premier is not None else None,
        fichiers=sources, modele=modeles[0] if modeles else None)
    # W17 : lancé seul, l'assistant applique lui-même la préférence de thème
    # (dans SimulHub, la fenêtre principale l'a déjà fait).
    hub_theme.appliquer(application, fenetre.preferences.get("theme"))
    fenetre.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
