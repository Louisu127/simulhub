# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_theme.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.10 (2026-12-25 : liste des études en QListView) ; 1.9 (2026-12-22 : actions Qt lues par QWidget.actions, correctif de la PR 56) ; 1.8 (2026-12-22, M9 : rôle « segment », mode de choix de la vue 3D) ; 1.7 (2026-12-18 : bouton « primaire » grisé quand il est désactivé, lot 6a) ; 1.6 (2026-12-17 : refonte RF3 — rôle « barre_outils » déclaré) ; 1.5 (2026-12-17 : refonte RF2 — rôles « section_titre » et « arbre_etabli ») ; 1.4 (2026-12-17 : refonte RF1 — rôles « rail_groupe », « barre_etude », « barre_etude_titre », « barre_etude_fichier ») ; 1.3 (2026-12-16 : libellés des thèmes marqués pour la traduction) ; 1.2 (2026-12-14 : rangé dans bureau/, imports « from coeur import … ») ; avant : 1.1
================================================================================

ROLE DU MODULE
--------------
Seul endroit où se décide l'APPARENCE de SimulHub : couleurs des thèmes clair
et sombre, feuille de style Qt, palette, icônes recolorées, réglages
matplotlib de l'écran. Les modules d'interface ne contiennent plus aucune
couleur : ils posent des RÔLES sur leurs widgets (« secondaire »,
« encadre »…) et ce module dit à quoi ressemble chaque rôle.

    jetons (CLAIR / SOMBRE)  ──>  palette Qt      ──>  QApplication
                             ──>  feuille QSS     ──>  QApplication
                             ──>  icônes Lucide   ──>  boutons et actions
                             ──>  rcParams        ──>  tracé ÉCRAN des courbes

COMMENT UN MODULE D'INTERFACE S'EN SERT
---------------------------------------
    etiquette.setProperty("role", "secondaire")      # texte gris
    encadre.setProperty("role", "encadre")
    encadre.setProperty("niveau", "alerte")          # info | alerte | erreur
    hub_theme.poser_icone(action, "importer")        # icône suivant le thème
    hub_theme.repolir(widget)                        # après un changement de
                                                     # propriété À CHAUD

Un module FEUILLE (hub_moniteur, hub_notes) peut poser des rôles sans
importer ce module : ce ne sont que des chaînes, interprétées par la feuille
de style de l'application. C'est ce qui lui permet de rester une feuille.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_icones.py   dessins Lucide en texte SVG (données pures)
          |
    hub_theme.py    CE MODULE : n'importe RIEN d'autre de SimulHub
                    (sauf marquer() de coeur.hub_langue, depuis la 1.3)
          |
    hub_gui.py, hub_gui_courbes.py      appliquent le thème, posent icônes
    hub_moniteur.py, hub_notes.py       posent seulement des rôles

INVARIANTS
----------
  H1  Aucune couleur écrite en dur hors de ce module (et de hub_icones, qui
      n'en contient pas). Un test parcourt les chaînes des modules
      d'interface et refuse tout « #RRGGBB ». Exception : les couleurs de
      DONNEES (couleur d'une courbe choisie par l'utilisateur, couleur par
      défaut proposée par matplotlib), marquées « H1 : donnée » sur la ligne.
  H2  Un statut n'est jamais montré par la couleur seule : le libellé est
      toujours écrit à côté. Les couleurs de statut diffèrent aussi en
      clarté, pas seulement en teinte, pour rester distinguables par une
      personne qui confond le rouge et le vert.
  H3  Les EXPORTS d'images de courbes ignorent le thème : ils sont rendus avec
      les réglages par défaut de matplotlib (fond blanc), exactement comme
      avant la version 1.0 de ce module. Une figure destinée à un rapport
      LaTeX ne doit pas changer selon le thème choisi à l'écran.
      `parametres_matplotlib` ne sert qu'au tracé à l'écran.
  H4  Tout texte atteint un contraste d'au moins 4,5:1 sur le fond où il est
      posé, dans les deux thèmes. Vérifié par un test sur les jetons, avec la
      formule WCAG 2 (voir `contraste`).
  H5  Changer de thème est IMMEDIAT et ne reconstruit aucun widget : palette
      et feuille de style sont remplacées sur l'application, les icônes
      repeintes, puis le signal `notificateur.theme_change` prévient ceux qui
      dessinent eux-mêmes (tracé matplotlib, plus tard la carte du pipeline).
  H6  Le choix « système » suit Windows, y compris s'il change pendant que
      SimulHub tourne. Sur un Qt trop ancien pour connaître le thème du
      système, il retombe sur le thème clair, sans erreur.
  H7  Aucune feuille de style ne redessine les listes déroulantes, cases à
      cocher, compteurs et barres de défilement : le style Fusion les dessine
      à partir de la PALETTE. Les styler en QSS oblige à redessiner leurs
      flèches et leurs coches à la main, et un oubli les rend invisibles.

CHANGEMENT DE LA VERSION 1.1 (SimulHub 7.0)
-------------------------------------------
Rôles de la nouvelle disposition : rail de navigation (« rail »,
« rail_bouton », « logo »), liste des études (« liste », « titre_liste »,
« liste_etudes »), cadres (« carte », « carte_accent »), titres
(« titre_etude », « titre_phase », « surtitre »), puce de statut (« puce » +
« statut »), boutons à icône (« icone »), compteurs de fichiers (« zone »),
bandeau des calculs (« bandeau »). Jetons du rail ajoutés (rail, rail_texte,
rail_actif, rail_actif_texte) : le rail reste sombre dans les deux thèmes,
comme dans les maquettes.

LIMITES CONNUES
---------------
1. La barre de titre Windows suit le thème grâce à
   QStyleHints.setColorScheme (Qt 6.8 et plus). Avec un Qt plus ancien, elle
   reste claire en thème sombre ; le reste de la fenêtre est correct.
2. Les icônes sont dessinées à partir de SVG : il faut le module QtSvg, livré
   avec PySide6. S'il manquait, `icone` rend une icône vide plutôt que de
   faire échouer l'interface — les boutons gardent leur libellé.
================================================================================
"""

from __future__ import annotations

from dataclasses import dataclass, fields

from PySide6.QtCore import QByteArray, QObject, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPixmap

from PySide6.QtWidgets import QWidget

from bureau import hub_icones

from coeur.hub_langue import marquer

__version__ = "1.10"

# Les trois choix offerts à l'utilisateur (préférence « theme » de
# hub_reglages, qui garde sa propre copie de cette liste pour rester sans Qt ;
# un test vérifie que les deux concordent).
CHOIX_THEMES = ("systeme", "clair", "sombre")
# Libellés en français, marqués pour l'extracteur (LG8 de hub_langue) : c'est
# l'affichage qui les traduit, par tr(LIBELLES_THEMES[choix]). Un tr() ici
# serait exécuté à l'import, avant que la langue soit installée.
LIBELLES_THEMES = {
    "systeme": marquer("Comme Windows"),
    "clair": marquer("Clair"),
    "sombre": marquer("Sombre"),
}

# Identifiants des statuts, recopiés de hub_etat pour que ce module reste une
# feuille. Un test vérifie qu'ils correspondent.
STATUTS = ("a_faire", "en_cours", "fait", "a_refaire")


# =============================================================================
# Jetons de couleur
# =============================================================================

@dataclass(frozen=True)
class Jetons:
    """Couleurs nommées d'un thème. Chaque nom désigne un USAGE, pas une teinte.

    Les valeurs viennent des maquettes de la piste D (canevas « SimulHub —
    pistes de refonte graphique », 2026-11-20).
    """

    nom: str
    # --- surfaces ---------------------------------------------------------
    fond: str            # fond de fenêtre, derrière les cartes
    surface: str         # cartes, listes, champs
    surface2: str        # surface secondaire (en-têtes de tableaux, zones)
    survol: str          # fond d'un bouton survolé
    bordure: str         # traits et contours ordinaires
    bordure_forte: str   # contour des pastilles, traits de liaison
    # --- textes -----------------------------------------------------------
    texte: str
    texte2: str          # texte secondaire : chemins, aides, compteurs
    texte_desactive: str
    # --- accent -----------------------------------------------------------
    accent: str          # bouton principal, sélection, onglet actif
    accent_survol: str
    sur_accent: str      # texte posé sur l'accent
    accent_doux: str     # fond d'une ligne sélectionnée
    accent_bord: str
    lien: str            # texte coloré d'accent posé sur `surface`
    # --- infobulle --------------------------------------------------------
    bulle: str
    bulle_texte: str
    # --- rail de navigation (sombre dans les deux thèmes) -------------------
    rail: str
    rail_texte: str
    rail_actif: str
    rail_actif_texte: str
    # --- console (sortie des calculs) -------------------------------------
    console: str
    console_texte: str
    # --- encadrés de signalement (fond, bord, texte) ------------------------
    info_fond: str
    info_bord: str
    info_texte: str
    alerte_fond: str
    alerte_bord: str
    alerte_texte: str
    erreur_fond: str
    erreur_bord: str
    erreur_texte: str
    # --- statuts : fond d'étiquette, texte d'étiquette, point de couleur ------
    a_faire_fond: str
    a_faire_texte: str
    a_faire_point: str
    en_cours_fond: str
    en_cours_texte: str
    en_cours_point: str
    fait_fond: str
    fait_texte: str
    fait_point: str
    a_refaire_fond: str
    a_refaire_texte: str
    a_refaire_point: str

    def statut(self, statut: str, usage: str) -> str:
        """Couleur d'un statut pour un usage : « fond », « texte » ou « point ».

        Un statut inconnu prend les couleurs de « à faire », la plus neutre :
        un fichier d'état écrit par une version future ne doit pas faire
        échouer l'affichage.
        """
        cle = statut if statut in STATUTS else "a_faire"
        return getattr(self, f"{cle}_{usage}")


CLAIR = Jetons(
    nom="clair",
    fond="#F3F4F6", surface="#FFFFFF", surface2="#F8F9FA", survol="#EBEEF2",
    bordure="#DCE0E5", bordure_forte="#9AA3AE",
    texte="#1A1E23", texte2="#566170", texte_desactive="#8A939E",
    accent="#2459C4", accent_survol="#1E4DAD", sur_accent="#FFFFFF",
    accent_doux="#E3EBFA", accent_bord="#B9CBEE", lien="#2459C4",
    bulle="#1E2530", bulle_texte="#FFFFFF",
    rail="#1E2530", rail_texte="#B9C2CE", rail_actif="#34425A", rail_actif_texte="#FFFFFF",
    console="#F7F8FA", console_texte="#2B3138",
    info_fond="#E8F0FB", info_bord="#B9CBEE", info_texte="#1C4E9C",
    alerte_fond="#FDF2E3", alerte_bord="#E9B872", alerte_texte="#7A4708",
    erreur_fond="#FBE7E7", erreur_bord="#E5A3A3", erreur_texte="#9B2222",
    a_faire_fond="#ECEEF1", a_faire_texte="#4B5562", a_faire_point="#C3C9D0",
    en_cours_fond="#E1EBFB", en_cours_texte="#1C4E9C", en_cours_point="#2459C4",
    fait_fond="#E2F2E7", fait_texte="#1E6638", fait_point="#2E8B57",
    a_refaire_fond="#FBE9D6", a_refaire_texte="#86480A", a_refaire_point="#D9822B",
)

SOMBRE = Jetons(
    nom="sombre",
    fond="#14171B", surface="#1C2026", surface2="#181B20", survol="#262B32",
    bordure="#323840", bordure_forte="#5A626D",
    texte="#E4E7EB", texte2="#9DA7B3", texte_desactive="#6B7480",
    accent="#2F6CD0", accent_survol="#2862C2", sur_accent="#FFFFFF",
    accent_doux="#1F3050", accent_bord="#2D4A78", lien="#86B4F6",
    bulle="#E4E7EB", bulle_texte="#14171B",
    rail="#0F1215", rail_texte="#A9B2BD", rail_actif="#22304A", rail_actif_texte="#FFFFFF",
    console="#101317", console_texte="#C9D1D9",
    info_fond="#172A45", info_bord="#2D4A78", info_texte="#9CC3F7",
    alerte_fond="#33240F", alerte_bord="#6B4A1C", alerte_texte="#F2B46E",
    erreur_fond="#3A1A1A", erreur_bord="#6E2E2E", erreur_texte="#F29B9B",
    a_faire_fond="#2A3038", a_faire_texte="#B6BEC8", a_faire_point="#6B7480",
    en_cours_fond="#1A2E4E", en_cours_texte="#93BDF7", en_cours_point="#4C8BEA",
    fait_fond="#183424", fait_texte="#86D9A1", fait_point="#3FA868",
    a_refaire_fond="#3B2913", a_refaire_texte="#F2B46E", a_refaire_point="#E08A2E",
)

THEMES = {"clair": CLAIR, "sombre": SOMBRE}

# Paires (texte, fond) dont le contraste est garanti par H4. Tenue ici, à côté
# des jetons, pour qu'un ajout de couleur rappelle d'y ajouter sa paire.
PAIRES_DE_CONTRASTE = (
    ("texte", "fond"), ("texte", "surface"), ("texte", "surface2"), ("texte", "survol"),
    ("texte2", "fond"), ("texte2", "surface"), ("texte2", "surface2"),
    ("texte", "accent_doux"), ("sur_accent", "accent"), ("sur_accent", "accent_survol"),
    ("lien", "surface"), ("bulle_texte", "bulle"), ("console_texte", "console"),
    ("rail_texte", "rail"), ("rail_actif_texte", "rail_actif"), ("sur_accent", "rail"),
    ("lien", "accent_doux"),
    ("info_texte", "info_fond"), ("alerte_texte", "alerte_fond"),
    ("erreur_texte", "erreur_fond"),
    ("a_faire_texte", "a_faire_fond"), ("en_cours_texte", "en_cours_fond"),
    ("fait_texte", "fait_fond"), ("a_refaire_texte", "a_refaire_fond"),
)


def contraste(couleur_a: str, couleur_b: str) -> float:
    """Rapport de contraste WCAG 2 entre deux couleurs « #RRGGBB » (H4).

    Rend une valeur entre 1 (identiques) et 21 (noir sur blanc). Le seuil
    usuel pour un texte courant est 4,5.
    """
    def luminance(texte: str) -> float:
        rouge, vert, bleu = (int(texte[i:i + 2], 16) / 255 for i in (1, 3, 5))

        def lineaire(c: float) -> float:
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

        return 0.2126 * lineaire(rouge) + 0.7152 * lineaire(vert) + 0.0722 * lineaire(bleu)

    clair, fonce = sorted((luminance(couleur_a), luminance(couleur_b)), reverse=True)
    return (clair + 0.05) / (fonce + 0.05)


# =============================================================================
# État courant et notification
# =============================================================================

class _Notificateur(QObject):
    """Porte le signal de changement de thème (H5).

    Un QObject distinct plutôt qu'une fonction de rappel : plusieurs fenêtres
    sans lien entre elles (fenêtre principale, assistants de courbes) doivent
    être prévenues, et Qt sait déconnecter un récepteur détruit.
    """

    # Nom du thème EFFECTIF appliqué : « clair » ou « sombre », jamais
    # « systeme ».
    theme_change = Signal(str)


notificateur = _Notificateur()

# Thème effectif courant, et choix de l'utilisateur qui l'a produit. Le thème
# clair tient lieu de défaut tant que rien n'est appliqué (tests sans
# application, import de ce module seul).
_courant: Jetons = CLAIR
_choix: str = "systeme"
_systeme_suivi = False


def courant() -> Jetons:
    """Jetons du thème actuellement appliqué."""
    return _courant


def choix_courant() -> str:
    """Choix de l'utilisateur : « systeme », « clair » ou « sombre »."""
    return _choix


def resoudre(choix: str, application=None) -> str:
    """Traduit un choix en thème effectif : « clair » ou « sombre » (H6).

    « systeme » interroge Qt sur le thème de Windows. Un choix inconnu, ou un
    Qt qui ne sait pas répondre, donne « clair ».
    """
    if choix in THEMES:
        return choix
    if choix == "systeme" and application is not None:
        try:
            schema = application.styleHints().colorScheme()
        except AttributeError:  # Qt antérieur à 6.5
            return "clair"
        return "sombre" if schema == Qt.ColorScheme.Dark else "clair"
    return "clair"


# =============================================================================
# Palette et feuille de style
# =============================================================================

def palette(jetons: Jetons) -> QPalette:
    """Palette Qt du thème. C'est elle qui colore ce que la QSS ne touche pas (H7)."""
    p = QPalette()
    roles = {
        QPalette.ColorRole.Window: jetons.fond,
        QPalette.ColorRole.WindowText: jetons.texte,
        QPalette.ColorRole.Base: jetons.surface,
        QPalette.ColorRole.AlternateBase: jetons.surface2,
        QPalette.ColorRole.Text: jetons.texte,
        QPalette.ColorRole.Button: jetons.surface,
        QPalette.ColorRole.ButtonText: jetons.texte,
        QPalette.ColorRole.BrightText: jetons.erreur_texte,
        QPalette.ColorRole.Highlight: jetons.accent,
        QPalette.ColorRole.HighlightedText: jetons.sur_accent,
        QPalette.ColorRole.ToolTipBase: jetons.bulle,
        QPalette.ColorRole.ToolTipText: jetons.bulle_texte,
        QPalette.ColorRole.PlaceholderText: jetons.texte2,
        QPalette.ColorRole.Link: jetons.lien,
        QPalette.ColorRole.LinkVisited: jetons.lien,
        # Rôles de relief utilisés par Fusion pour les bords et les ombres.
        QPalette.ColorRole.Light: jetons.surface,
        QPalette.ColorRole.Midlight: jetons.survol,
        QPalette.ColorRole.Mid: jetons.bordure,
        QPalette.ColorRole.Dark: jetons.bordure_forte,
        QPalette.ColorRole.Shadow: jetons.bordure_forte,
    }
    for role, couleur in roles.items():
        p.setColor(QPalette.ColorGroup.All, role, QColor(couleur))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText,
                 QPalette.ColorRole.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor(jetons.texte_desactive))
    # Un curseur désactivé garde sinon sa piste en couleur d'accent, comme s'il était actif.
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Highlight, QColor(jetons.bordure))
    return p


def feuille_de_style(jetons: Jetons) -> str:
    """Feuille de style Qt (QSS) du thème.

    Elle se limite aux widgets « plats » (boutons, champs, listes, onglets,
    menus, barres) et aux RÔLES posés par les modules d'interface (H7).
    """
    j = jetons
    mono = "Consolas, 'Cascadia Mono', 'Courier New', monospace"
    regles = [
        # --- infobulles -----------------------------------------------------
        f"QToolTip {{ color: {j.bulle_texte}; background: {j.bulle}; "
        f"border: 1px solid {j.bulle}; padding: 5px 8px; border-radius: 4px; }}",
        # --- barre d'outils et boutons d'outils ------------------------------
        f"QToolBar {{ background: {j.surface}; border: none; "
        f"border-bottom: 1px solid {j.bordure}; padding: 4px 8px; spacing: 2px; }}",
        f"QToolBar::separator {{ background: {j.bordure}; width: 1px; margin: 6px 6px; }}",
        f"QToolButton {{ color: {j.texte}; background: transparent; "
        f"border: 1px solid transparent; border-radius: 5px; padding: 2px 5px; }}",
        f"QToolButton:hover {{ background: {j.survol}; }}",
        f"QToolButton:pressed {{ background: {j.accent_doux}; border-color: {j.accent_bord}; }}",
        # Coché = liste dépliée, panneau ouvert : un fond discret suffit. Un
        # fond d'accent sur chaque liste dépliée attirerait l'œil partout.
        f"QToolButton:checked {{ background: {j.survol}; }}",
        f"QToolButton:disabled {{ color: {j.texte_desactive}; }}",
        # --- boutons -----------------------------------------------------------
        f"QPushButton {{ color: {j.texte}; background: {j.surface}; "
        f"border: 1px solid {j.bordure}; border-radius: 6px; padding: 4px 10px; }}",
        f"QPushButton:hover {{ background: {j.survol}; }}",
        f"QPushButton:pressed {{ background: {j.accent_doux}; border-color: {j.accent_bord}; }}",
        f"QPushButton:disabled {{ color: {j.texte_desactive}; background: {j.surface2}; }}",
        f"QPushButton:default {{ border-color: {j.accent}; }}",
        f"QPushButton[role=\"primaire\"] {{ color: {j.sur_accent}; background: {j.accent}; "
        f"border-color: {j.accent}; font-weight: 600; }}",
        f"QPushButton[role=\"primaire\"]:hover {{ background: {j.accent_survol}; }}",
        # 1.7 : sans cette règle, un bouton primaire désactivé restait bleu.
        f"QPushButton[role=\"primaire\"]:disabled {{ color: {j.texte_desactive}; "
        f"background: {j.surface2}; border-color: {j.bordure}; font-weight: 400; }}",
        # --- champs de saisie (les listes déroulantes restent à Fusion, H7) ---
        f"QLineEdit {{ color: {j.texte}; background: {j.surface}; "
        f"border: 1px solid {j.bordure}; border-radius: 6px; padding: 4px 8px; "
        f"selection-background-color: {j.accent}; selection-color: {j.sur_accent}; }}",
        f"QLineEdit:focus {{ border-color: {j.accent}; }}",
        f"QPlainTextEdit, QTextEdit {{ color: {j.texte}; background: {j.surface}; "
        f"border: 1px solid {j.bordure}; border-radius: 6px; "
        f"selection-background-color: {j.accent}; selection-color: {j.sur_accent}; }}",
        # --- listes, arbres, tableaux ----------------------------------------
        f"QTreeView, QListView, QTableView {{ color: {j.texte}; background: {j.surface}; "
        f"alternate-background-color: {j.surface2}; border: 1px solid {j.bordure}; "
        f"border-radius: 6px; }}",
        f"QTreeView::item:selected, QListView::item:selected, QTableView::item:selected "
        f"{{ background: {j.accent_doux}; color: {j.texte}; }}",
        f"QTreeView::item:hover, QListView::item:hover {{ background: {j.survol}; }}",
        f"QHeaderView::section {{ color: {j.texte2}; background: {j.surface2}; border: none; "
        f"border-bottom: 1px solid {j.bordure}; padding: 5px 6px; }}",
        # --- onglets -----------------------------------------------------------
        f"QTabWidget::pane {{ border: 1px solid {j.bordure}; border-radius: 6px; "
        f"background: {j.surface}; top: -1px; }}",
        f"QTabBar::tab {{ color: {j.texte2}; background: transparent; border: none; "
        f"border-bottom: 2px solid transparent; padding: 7px 14px; }}",
        f"QTabBar::tab:selected {{ color: {j.texte}; border-bottom-color: {j.accent}; }}",
        f"QTabBar::tab:hover {{ color: {j.texte}; }}",
        # --- menus, barre de menus, barre d'état --------------------------------
        f"QMenuBar {{ background: {j.surface}; color: {j.texte}; }}",
        "QMenuBar::item { padding: 5px 10px; background: transparent; }",
        f"QMenuBar::item:selected {{ background: {j.survol}; border-radius: 4px; }}",
        f"QMenu {{ color: {j.texte}; background: {j.surface}; border: 1px solid {j.bordure}; "
        f"padding: 4px; }}",
        "QMenu::item { padding: 6px 24px 6px 24px; border-radius: 4px; }",
        f"QMenu::item:selected {{ background: {j.accent_doux}; color: {j.texte}; }}",
        f"QMenu::item:disabled {{ color: {j.texte_desactive}; }}",
        f"QMenu::separator {{ height: 1px; background: {j.bordure}; margin: 4px 8px; }}",
        f"QStatusBar {{ color: {j.texte2}; background: {j.surface}; "
        f"border-top: 1px solid {j.bordure}; }}",
        # --- séparateurs déplaçables ---------------------------------------------
        f"QSplitter::handle {{ background: {j.bordure}; }}",
        "QSplitter::handle:horizontal { width: 1px; }",
        "QSplitter::handle:vertical { height: 1px; }",
        # --- zone défilante du panneau d'étude : transparente sur le fond ------
        "QScrollArea { border: none; background: transparent; }",
        # --- RÔLES posés par les modules d'interface ------------------------------
        f"QLabel[role=\"secondaire\"] {{ color: {j.texte2}; }}",
        f"QLabel[role=\"note\"] {{ color: {j.texte2}; font-style: italic; }}",
        "QLabel[role=\"titre\"] { font-weight: 600; }",
        f"QLabel[role=\"vide\"] {{ color: {j.texte2}; padding: 12px; }}",
        f"QLabel[role=\"console\"] {{ color: {j.texte2}; font-family: {mono}; }}",
        f"QLabel[role=\"avertissement\"] {{ color: {j.alerte_texte}; }}",
        f"QLabel[role=\"erreur\"] {{ color: {j.erreur_texte}; }}",
        f"QPlainTextEdit[role=\"console\"] {{ color: {j.console_texte}; "
        f"background: {j.console}; font-family: {mono}; }}",
        f"QPlainTextEdit[role=\"messages\"] {{ color: {j.alerte_texte}; "
        f"background: {j.alerte_fond}; border-color: {j.alerte_bord}; }}",
        f"QFrame[role=\"separateur\"] {{ background: {j.bordure}; border: none; "
        f"max-height: 1px; min-height: 1px; }}",
        # Encadrés de signalement : un contour complet, jamais une simple barre
        # sur la gauche (lisible et sans ambiguïté sur ce qui est encadré).
        "QLabel[role=\"encadre\"] { border-radius: 6px; padding: 8px 10px; "
        "border: 1px solid transparent; }",
    ]
    # --- rôles de la disposition 7.0 (VERSION 1.1) ----------------------------
    regles += [
        f"QWidget[role=\"rail\"] {{ background: {j.rail}; }}",
        f"QToolButton[role=\"rail_bouton\"] {{ color: {j.rail_texte}; background: transparent; "
        f"border: none; border-radius: 8px; padding: 6px 2px; font-size: 8.5pt; }}",
        f"QToolButton[role=\"rail_bouton\"]:hover {{ background: {j.rail_actif}; }}",
        f"QToolButton[role=\"rail_bouton\"]:checked {{ color: {j.rail_actif_texte}; "
        f"background: {j.rail_actif}; font-weight: 600; }}",
        # VERSION 1.4 (refonte RF1) : titres de groupe du rail (PRÉ, CALCUL,
        # POST), sur le fond du rail comme les boutons (paire testée).
        f"QLabel[role=\"rail_groupe\"] {{ color: {j.rail_texte}; font-size: 7pt; "
        f"font-weight: 700; letter-spacing: 1px; }}",
        # Établi commun (VERSION 1.5, hub_etabli) : titres de section
        # repliables, comme les surtitres ; arbre sans cadre.
        f"QToolButton[role=\"section_titre\"] {{ color: {j.lien}; border: none; "
        f"background: transparent; font-size: 8.5pt; font-weight: 700; "
        f"letter-spacing: 1px; padding: 4px 0px; }}",
        "QTreeView[role=\"arbre_etabli\"] { border: none; }",
        # Barres d'outils internes (Vue 3D, assistant de courbes) : sans fond
        # propre, elles prennent celui de la page.
        "QWidget[role=\"barre_outils\"] { background: transparent; }",
        # Barre d'étude au-dessus des pages (G35 de hub_gui).
        f"QWidget[role=\"barre_etude\"] {{ background: {j.surface}; "
        f"border-bottom: 1px solid {j.bordure}; }}",
        "QToolButton[role=\"barre_etude_titre\"] { border: none; font-weight: 600; "
        "padding: 3px 6px; }",
        f"QToolButton[role=\"barre_etude_titre\"]:hover {{ background: {j.survol}; "
        f"border-radius: 6px; }}",
        f"QToolButton[role=\"barre_etude_fichier\"] {{ border: 1px solid {j.bordure}; "
        f"background: {j.surface}; border-radius: 6px; padding: 3px 8px; }}",
        f"QToolButton[role=\"barre_etude_fichier\"]:hover {{ background: {j.survol}; }}",
        "QToolButton[role=\"barre_etude_fichier\"]::menu-indicator { image: none; width: 0px; }",
        f"QLabel[role=\"logo\"] {{ color: {j.sur_accent}; background: {j.accent}; "
        f"border-radius: 8px; font-weight: 700; }}",
        f"QWidget[role=\"liste\"] {{ background: {j.surface2}; }}",
        "QLabel[role=\"titre_liste\"] { font-size: 12pt; font-weight: 600; }",
        "QListView[role=\"liste_etudes\"] { border: none; background: transparent; "
        "show-decoration-selected: 0; }",
        # Le délégué dessine lui-même sélection et survol : la feuille de style
        # générale des listes ne doit rien peindre par-dessous.
        "QListView[role=\"liste_etudes\"]::item, QListView[role=\"liste_etudes\"]::item:selected, "
        "QListView[role=\"liste_etudes\"]::item:hover "
        "{ background: transparent; border: none; }",
        "QLabel[role=\"titre_etude\"] { font-size: 16pt; font-weight: 600; }",
        "QLabel[role=\"titre_phase\"] { font-size: 12.5pt; font-weight: 600; }",
        f"QLabel[role=\"surtitre\"] {{ color: {j.lien}; font-size: 8.5pt; font-weight: 700; "
        f"letter-spacing: 1px; }}",
        f"QFrame[role=\"carte\"] {{ background: {j.surface}; border: 1px solid {j.bordure}; "
        f"border-radius: 10px; }}",
        f"QFrame[role=\"carte_accent\"] {{ background: {j.surface}; border: 2px solid {j.accent}; "
        f"border-radius: 10px; }}",
        # Les étiquettes à l'intérieur d'une carte ne doivent pas hériter de
        # son contour (QSS s'applique aux enfants qui sont des QFrame).
        "QFrame[role=\"carte\"] QLabel, QFrame[role=\"carte_accent\"] QLabel "
        "{ border: none; background: transparent; }",
        f"QToolButton[role=\"icone\"] {{ border: 1px solid {j.bordure}; background: {j.surface}; "
        f"border-radius: 6px; padding: 5px 7px; }}",
        f"QToolButton[role=\"icone\"]:hover {{ background: {j.survol}; }}",
        "QToolButton[role=\"icone\"]::menu-indicator { image: none; width: 0px; }",
        # Mode de choix de la vue 3D : boutons accolés, le mode actif en couleur d'accent.
        f"QToolButton[role=\"segment\"] {{ border: 1px solid {j.bordure}; border-radius: 0px; "
        f"background: {j.surface}; padding: 3px 9px; margin-right: -1px; }}",
        f"QToolButton[role=\"segment\"]:hover {{ background: {j.survol}; }}",
        f"QToolButton[role=\"segment\"]:checked {{ color: {j.lien}; "
        f"background: {j.accent_doux}; border-color: {j.accent_bord}; font-weight: 600; }}",
        f"QToolButton[role=\"segment\"]:disabled {{ color: {j.texte_desactive}; }}",
        f"QToolButton[role=\"zone\"] {{ color: {j.texte2}; font-weight: 600; padding: 2px 4px; }}",
        "QToolButton[role=\"puce\"] { border: none; border-radius: 11px; padding: 3px 10px; "
        "font-weight: 600; }",
        "QToolButton[role=\"puce\"]::menu-indicator { image: none; width: 0px; }",
        f"QWidget[role=\"bandeau\"] {{ background: {j.surface}; border-top: 1px solid {j.bordure}; }}",
        f"QProgressBar {{ background: {j.bordure}; border: none; border-radius: 3px; }}",
        f"QProgressBar::chunk {{ background: {j.accent}; border-radius: 3px; }}",
    ]
    for statut in STATUTS:
        regles.append(
            f"QToolButton[role=\"puce\"][statut=\"{statut}\"] {{ "
            f"color: {j.statut(statut, 'texte')}; background: {j.statut(statut, 'fond')}; }}"
        )
    for niveau in ("info", "alerte", "erreur"):
        regles.append(
            f"QLabel[role=\"encadre\"][niveau=\"{niveau}\"] {{ "
            f"color: {getattr(j, niveau + '_texte')}; "
            f"background: {getattr(j, niveau + '_fond')}; "
            f"border-color: {getattr(j, niveau + '_bord')}; }}"
        )
    # Pastille de statut : seule sa couleur de fond varie (H2 : le libellé est
    # toujours affiché à côté par l'appelant).
    regles.append(
        f"QLabel[role=\"pastille\"] {{ border-radius: 6px; border: 1px solid {j.bordure_forte}; }}"
    )
    for statut in STATUTS:
        regles.append(
            f"QLabel[role=\"pastille\"][statut=\"{statut}\"] "
            f"{{ background: {j.statut(statut, 'point')}; }}"
        )
    return "\n".join(regles)


def repolir(widget) -> None:
    """Réapplique la feuille de style à un widget dont une propriété a changé.

    Qt n'évalue les sélecteurs de propriété ([statut="fait"]) qu'au moment où
    il « polit » le widget. Changer la propriété ensuite ne change rien à
    l'écran tant qu'on ne repolit pas : c'est un piège classique des QSS.
    """
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


# =============================================================================
# Icônes
# =============================================================================

# Propriété Qt qui mémorise, sur un bouton ou une action, le NOM de son icône.
# C'est elle qui permet de repeindre toutes les icônes au changement de thème
# (H5) sans tenir de registre à part.
PROPRIETE_ICONE = "hub_icone"

# Taille de rendu : les icônes sont dessinées net en 2x puis réduites par Qt,
# ce qui reste propre sur un écran à 150 % comme à 100 %.
_TAILLE_RENDU = 48


def _pixmap(svg_texte: str, cote: int) -> QPixmap:
    """Dessine un texte SVG dans un pixmap carré transparent."""
    try:
        from PySide6.QtSvg import QSvgRenderer
    except ImportError:  # limite connue n° 2
        return QPixmap()
    rendu = QSvgRenderer(QByteArray(svg_texte.encode("utf-8")))
    image = QPixmap(cote, cote)
    image.fill(Qt.GlobalColor.transparent)
    peintre = QPainter(image)
    peintre.setRenderHint(QPainter.RenderHint.Antialiasing)
    rendu.render(peintre, QRectF(0, 0, cote, cote))
    peintre.end()
    return image


def icone(nom: str, couleur: str | None = None, jetons: Jetons | None = None) -> QIcon:
    """Icône Lucide recolorée pour le thème (ou dans la couleur demandée).

    L'état « désactivé » a sa propre image, dans la couleur des textes
    désactivés : sans elle, Qt grise l'icône à sa façon, ce qui la rend
    presque invisible en thème sombre.

    Raises:
        KeyError: nom d'icône inconnu de hub_icones (voulu bruyant, J1).
    """
    j = jetons or _courant
    resultat = QIcon()
    normal = _pixmap(hub_icones.svg(nom, couleur or j.texte), _TAILLE_RENDU)
    if normal.isNull():
        return resultat
    resultat.addPixmap(normal, QIcon.Mode.Normal)
    resultat.addPixmap(_pixmap(hub_icones.svg(nom, j.texte_desactive), _TAILLE_RENDU),
                       QIcon.Mode.Disabled)
    return resultat


def poser_icone(objet, nom: str, couleur_jeton: str | None = None) -> None:
    """Pose une icône sur un bouton ou une action, et la retient pour H5.

    Args:
        objet: QAction ou QAbstractButton (tout ce qui a setIcon).
        nom: nom de rôle de l'icône (hub_icones).
        couleur_jeton: nom d'un JETON (« sur_accent », « lien »…) pour une
            icône qui ne prend pas la couleur du texte. Un jeton et non une
            couleur : l'icône doit pouvoir changer avec le thème.
    """
    objet.setProperty(PROPRIETE_ICONE, f"{nom}|{couleur_jeton or ''}")
    couleur = getattr(_courant, couleur_jeton) if couleur_jeton else None
    objet.setIcon(icone(nom, couleur))


def _repeindre_icones(application) -> int:
    """Repeint toutes les icônes posées par poser_icone. Rend leur nombre."""
    nombre = 0
    vus = set()
    for widget in application.allWidgets():
        # Les boîtes d’import peuvent redéfinir actions() pour les choix métier.
        for objet in [widget, *QWidget.actions(widget)]:
            if id(objet) in vus:
                continue
            vus.add(id(objet))
            valeur = objet.property(PROPRIETE_ICONE)
            if not valeur:
                continue
            nom, _, jeton = str(valeur).partition("|")
            couleur = getattr(_courant, jeton) if jeton else None
            objet.setIcon(icone(nom, couleur))
            nombre += 1
    return nombre


def taille_icone() -> QSize:
    """Taille d'affichage commune des icônes de barre et de bouton."""
    return QSize(18, 18)


# =============================================================================
# Application
# =============================================================================

def appliquer(application, choix: str) -> str:
    """Applique un thème à toute l'application (H5, H6).

    Args:
        application: la QApplication.
        choix: « systeme », « clair » ou « sombre » ; une valeur inconnue est
            traitée comme « systeme ».

    Returns:
        Le thème effectif : « clair » ou « sombre ».
    """
    global _courant, _choix, _systeme_suivi
    _choix = choix if choix in CHOIX_THEMES else "systeme"
    effectif = resoudre(_choix, application)
    _courant = THEMES[effectif]

    application.setStyle("Fusion")
    application.setPalette(palette(_courant))
    application.setStyleSheet(feuille_de_style(_courant))
    # Limite connue n° 1 : sur Qt 6.8 et plus, la barre de titre Windows suit.
    # Avec « systeme », on rend la main à Windows plutôt que d'imposer.
    try:
        hints = application.styleHints()
        if _choix == "systeme":
            hints.unsetColorScheme()
        else:
            hints.setColorScheme(Qt.ColorScheme.Dark if effectif == "sombre"
                                 else Qt.ColorScheme.Light)
    except AttributeError:
        pass
    # H6 : suivre Windows en direct. Branché UNE fois par processus : appliquer
    # plusieurs fois ne doit pas empiler les connexions.
    if not _systeme_suivi:
        try:
            application.styleHints().colorSchemeChanged.connect(
                lambda _schema, app=application: _systeme_a_change(app))
            _systeme_suivi = True
        except AttributeError:
            pass
    _repeindre_icones(application)
    notificateur.theme_change.emit(effectif)
    return effectif


def _systeme_a_change(application) -> None:
    """Windows a changé de thème : on suit, seulement si l'utilisateur l'a choisi."""
    if _choix == "systeme" and resoudre("systeme", application) != _courant.nom:
        appliquer(application, "systeme")


# =============================================================================
# matplotlib (tracé à l'écran seulement, H3)
# =============================================================================

def parametres_matplotlib(jetons: Jetons | None = None) -> dict:
    """Réglages matplotlib pour le tracé À L'ECRAN dans le thème donné.

    En thème clair, rien n'est changé : le tracé à l'écran reste celui de
    matplotlib par défaut, identique à l'export. En thème sombre, seuls les
    fonds, axes, textes et grilles changent ; les couleurs des COURBES restent
    celles du cycle par défaut ou celles choisies par l'utilisateur.

    À utiliser avec `matplotlib.rc_context(...)` autour du tracé à l'écran,
    jamais autour d'un export (H3).
    """
    j = jetons or _courant
    if j.nom == "clair":
        return {}
    return {
        "figure.facecolor": j.surface,
        "figure.edgecolor": j.surface,
        "axes.facecolor": j.surface,
        "axes.edgecolor": j.texte2,
        "axes.labelcolor": j.texte,
        "axes.titlecolor": j.texte,
        "text.color": j.texte,
        "xtick.color": j.texte2,
        "ytick.color": j.texte2,
        "xtick.labelcolor": j.texte,
        "ytick.labelcolor": j.texte,
        "grid.color": j.bordure_forte,
        "legend.facecolor": j.surface2,
        "legend.edgecolor": j.bordure,
        "legend.labelcolor": j.texte,
    }


def champs_jetons() -> list[str]:
    """Noms de tous les jetons de couleur (sert aux tests de complétude)."""
    return [f.name for f in fields(Jetons) if f.name != "nom"]
