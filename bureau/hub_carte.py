# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_carte.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-25 : blocs plus étroits si la place manque, page Études en trois colonnes) ; 1.2 (2026-12-16 : interface traduisible, textes par tr()) ; 1.1 (2026-12-14 : rangé dans bureau/, imports « from coeur import … ») ; avant : 1.0
================================================================================

ROLE DU MODULE
--------------
Widget « carte du pipeline » : un bloc par phase, reliés par des traits, pour
voir d'un coup d'œil où en est une étude et choisir la phase dont on veut le
détail. Disposition (piste D des maquettes, 2026-11-20) :

             ┌──────────┐
          ┌──┤ Calcul   │  Calcul CalculiX          ← autres branches,
          │  │ CalculiX │                             une rangée chacune
          │  └──────────┘
    ┌─────┴┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐
    │Géom. ├─┤Modèle├─┤Export├─┤ .rad ├─┤Start.│ …  ← ligne principale :
    └──────┘ └──────┘ └──────┘ └──────┘ └──────┘       tronc puis branche
    ──── Modélisation ── ─── Calcul OpenRADIOSS ───       principale

Chaque bloc montre le nom de la phase et son statut ÉCRIT (H2), sur le fond
du statut. La phase choisie a un contour d'accent ; la phase suggérée comme
prochaine étape affiche « Suivante » au lieu de « À faire ».

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_gui_etude.py   construit une DescriptionCarte à partir de la
          |            configuration, de l'état et de prochaine_phase
          v
    hub_carte.py       CE MODULE : disposition et dessin, rien d'autre
          |
          +-- hub_theme.py   couleurs du thème courant

INVARIANTS
----------
  L1  Module FEUILLE : il n'importe de SimulHub que hub_theme (et, depuis la
      1.2, coeur.hub_langue pour tr(), bibliothèque standard seulement). Il ne connaît
      ni Configuration, ni EtatEtude, ni fichier. Il reçoit des données
      (DescriptionCarte) et renvoie une intention (signal phase_choisie).
      C'est ce qui le rend testable seul, sans disque ni configuration.
  L2  Il ne DECIDE rien : quelle branche est principale, quelle phase est
      suggérée, quel libellé afficher, tout arrive dans la description,
      calculé ailleurs (hub_core I18, hub_etat E11). Ici, on place et on
      dessine.
  L3  Le statut est toujours ÉCRIT dans le bloc, jamais montré par la seule
      couleur (H2 de hub_theme).
  L4  Cliquer change la sélection et émet `phase_choisie`. Rien d'autre :
      aucune écriture, aucun lancement.
  L5  La disposition est une fonction pure (`disposer`), séparée du dessin :
      les positions se testent sans rien peindre.
  L6  Aucune couleur ici (H1) : tout vient des jetons du thème courant, lus
      au moment de peindre. Un changement de thème repeint la carte.
================================================================================
"""

from __future__ import annotations

from dataclasses import dataclass, field

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget

from bureau import hub_theme

from coeur.hub_langue import tr

__version__ = "1.3"


# =============================================================================
# Données reçues (L1, L2)
# =============================================================================

@dataclass(frozen=True)
class Noeud:
    """Un bloc de la carte : une phase.

    Attributs :
        identifiant    : identifiant de la phase, rendu par phase_choisie.
        libelle        : nom affiché.
        statut         : identifiant du statut (« fait », « a_faire »…), pour
                         la couleur.
        libelle_statut : texte du statut, toujours affiché (L3).
        suivante       : vrai pour la phase suggérée comme prochaine étape.
        aide           : texte de l'infobulle (fichiers, outil…).
    """

    identifiant: str
    libelle: str
    statut: str
    libelle_statut: str
    suivante: bool = False
    aide: str = ""


@dataclass(frozen=True)
class Rangee:
    """Une branche du pipeline : son libellé et ses phases dans l'ordre."""

    identifiant: str
    libelle: str
    noeuds: tuple[Noeud, ...] = ()


@dataclass(frozen=True)
class DescriptionCarte:
    """Tout ce que la carte affiche (L2).

    Attributs :
        tronc      : rangée commune, en tête de la ligne principale (ou None).
        principale : branche dessinée à la suite du tronc (ou None).
        autres     : autres branches, une rangée chacune au-dessus, dans
                     l'ordre donné (la première est la plus proche).
    """

    tronc: Rangee | None = None
    principale: Rangee | None = None
    autres: tuple[Rangee, ...] = ()

    def noeuds(self) -> list[Noeud]:
        """Tous les blocs, dans l'ordre de parcours au clavier : ligne
        principale de gauche à droite, puis chaque autre branche."""
        resultat: list[Noeud] = []
        for rangee in (self.tronc, self.principale, *self.autres):
            if rangee is not None:
                resultat.extend(rangee.noeuds)
        return resultat


# =============================================================================
# Disposition (L5)
# =============================================================================

# Dimensions en pixels logiques. Hauteur et écarts fixes ; la largeur d'un bloc
# s'adapte à la place disponible entre LARGEUR_MIN et LARGEUR_MAX.
MARGE = 6
HAUTEUR_BLOC = 62
ECART = 8             # entre deux blocs d'une même rangée (trait de liaison)
ECART_RANGEES = 18    # entre deux rangées (passage du trait de raccord)
HAUTEUR_ACCOLADE = 24  # sous la ligne principale : libellés des groupes
LARGEUR_MIN = 70      # le nom coupé reste entier dans l'infobulle
LARGEUR_MAX = 132
LARGEUR_LIBELLE_BRANCHE = 150  # libellé à droite d'une autre branche


@dataclass
class Disposition:
    """Résultat de `disposer` : où se trouve chaque chose, en pixels.

    Attributs :
        blocs     : {identifiant de phase: rectangle du bloc}.
        liens     : traits à dessiner, chacun une suite de points.
        libelles  : (rectangle, texte, souligné) — sous la ligne principale,
                    les libellés de groupe sont soulignés d'un trait ; à droite
                    d'une autre branche, ils ne le sont pas.
        largeur_bloc, largeur, hauteur : dimensions retenues.
    """

    blocs: dict[str, QRectF] = field(default_factory=dict)
    liens: list[list[QPointF]] = field(default_factory=list)
    libelles: list[tuple[QRectF, str, bool]] = field(default_factory=list)
    largeur_bloc: float = LARGEUR_MIN
    largeur: float = 0.0
    hauteur: float = 0.0


def _colonnes(description: DescriptionCarte) -> int:
    """Nombre de colonnes de blocs nécessaires (la rangée la plus longue)."""
    n_tronc = len(description.tronc.noeuds) if description.tronc else 0
    n_principale = len(description.principale.noeuds) if description.principale else 0
    colonnes = n_tronc + n_principale
    for rangee in description.autres:
        # Les autres branches démarrent au niveau de la première colonne de la
        # branche principale, c'est-à-dire juste après le tronc.
        colonnes = max(colonnes, n_tronc + len(rangee.noeuds))
    return max(colonnes, 1)


def largeur_bloc_pour(description: DescriptionCarte, largeur_disponible: float) -> float:
    """Largeur de bloc qui fait tenir la carte dans la largeur donnée,
    bornée entre LARGEUR_MIN et LARGEUR_MAX."""
    def largeur(colonnes: int, reserve: float = 0) -> float:
        return (largeur_disponible - reserve - 2 * MARGE - (colonnes - 1) * ECART) / colonnes

    n_tronc = len(description.tronc.noeuds) if description.tronc else 0
    # Le libellé d'une autre branche est à droite de SA rangée : il ne prend de
    # la place que là, pas sur la ligne principale, en général plus longue.
    voulue = min([largeur(_colonnes(description))]
                 + [largeur(max(n_tronc + len(r.noeuds), 1), LARGEUR_LIBELLE_BRANCHE)
                    for r in description.autres])
    return max(LARGEUR_MIN, min(LARGEUR_MAX, voulue))


def disposer(description: DescriptionCarte, largeur_bloc: float = LARGEUR_MIN) -> Disposition:
    """Place les blocs, les traits et les libellés (L5).

    La ligne principale est en BAS, les autres branches au-dessus, la plus
    proche d'abord. Chaque autre branche est raccordée au DERNIER bloc du
    tronc par un trait en équerre ; sans tronc, elle n'est raccordée à rien.
    """
    d = Disposition(largeur_bloc=largeur_bloc)
    pas = largeur_bloc + ECART
    n_autres = len(description.autres)
    y_principale = MARGE + n_autres * (HAUTEUR_BLOC + ECART_RANGEES)

    def placer_rangee(noeuds, x0: float, y: float, relier_au_precedent: QRectF | None = None):
        precedent = relier_au_precedent
        for rang, noeud in enumerate(noeuds):
            rect = QRectF(x0 + rang * pas, y, largeur_bloc, HAUTEUR_BLOC)
            d.blocs[noeud.identifiant] = rect
            if precedent is not None:
                milieu = y + HAUTEUR_BLOC / 2
                d.liens.append([QPointF(precedent.right(), milieu), QPointF(rect.left(), milieu)])
            precedent = rect
        return precedent

    # --- ligne principale : tronc puis branche principale -------------------
    noeuds_tronc = description.tronc.noeuds if description.tronc else ()
    dernier_tronc = placer_rangee(noeuds_tronc, MARGE, y_principale)
    x_branches = MARGE + len(noeuds_tronc) * pas
    if description.principale:
        placer_rangee(description.principale.noeuds, x_branches, y_principale, dernier_tronc)

    # --- libellés de groupe sous la ligne principale -------------------------
    y_libelle = y_principale + HAUTEUR_BLOC + 6
    if description.tronc and noeuds_tronc:
        d.libelles.append((QRectF(MARGE, y_libelle, len(noeuds_tronc) * pas - ECART,
                                  HAUTEUR_ACCOLADE - 6), description.tronc.libelle, True))
    if description.principale and description.principale.noeuds:
        d.libelles.append((QRectF(x_branches, y_libelle,
                                  len(description.principale.noeuds) * pas - ECART,
                                  HAUTEUR_ACCOLADE - 6), description.principale.libelle, True))

    # --- autres branches, au-dessus ------------------------------------------
    for rang, rangee in enumerate(description.autres):
        y = y_principale - (rang + 1) * (HAUTEUR_BLOC + ECART_RANGEES)
        dernier = placer_rangee(rangee.noeuds, x_branches, y)
        milieu = y + HAUTEUR_BLOC / 2
        if dernier_tronc is not None and rangee.noeuds:
            # Équerre : du haut du dernier bloc du tronc jusqu'à la hauteur de
            # la rangée, puis vers la droite jusqu'au premier bloc.
            x_coude = dernier_tronc.center().x()
            premier = d.blocs[rangee.noeuds[0].identifiant]
            d.liens.append([QPointF(x_coude, dernier_tronc.top()), QPointF(x_coude, milieu),
                            QPointF(premier.left(), milieu)])
        x_libelle = (dernier.right() + 10) if dernier is not None else x_branches
        d.libelles.append((QRectF(x_libelle, milieu - 9, LARGEUR_LIBELLE_BRANCHE - 10, 18),
                           rangee.libelle, False))

    # --- dimensions totales -----------------------------------------------------
    droite = max([r.right() for r in d.blocs.values()] + [r.right() for r, _, _ in d.libelles]
                 + [MARGE])
    d.largeur = droite + MARGE
    d.hauteur = y_principale + HAUTEUR_BLOC + HAUTEUR_ACCOLADE + MARGE
    return d


# =============================================================================
# Widget
# =============================================================================

class CartePipeline(QWidget):
    """La carte, dessinée avec QPainter (L5 : la disposition vient de disposer).

    Signaux :
        phase_choisie(str) : l'utilisateur a choisi un bloc (clic, ou flèches
                             puis Entrée). Rien n'est écrit (L4).
    """

    phase_choisie = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._description = DescriptionCarte()
        self._choisie = ""
        self._survolee = ""
        self._disposition = disposer(self._description)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAccessibleName(tr("Carte du pipeline"))
        # L6 : repeindre au changement de thème.
        hub_theme.notificateur.theme_change.connect(self._theme_change)

    # --- API ----------------------------------------------------------------

    def definir(self, description: DescriptionCarte, choisie: str = "") -> None:
        """Remplace le contenu de la carte, sans émettre de signal."""
        self._description = description
        identifiants = {n.identifiant for n in description.noeuds()}
        self._choisie = choisie if choisie in identifiants else ""
        self._survolee = ""
        self._recalculer()

    def description(self) -> DescriptionCarte:
        return self._description

    def choisie(self) -> str:
        """Identifiant de la phase choisie, ou chaîne vide."""
        return self._choisie

    def choisir(self, identifiant: str, emettre: bool = True) -> None:
        """Choisit un bloc par programme (et émet le signal si demandé)."""
        if identifiant not in self._disposition.blocs:
            return
        self._choisie = identifiant
        self.update()
        if emettre:
            self.phase_choisie.emit(identifiant)

    def disposition(self) -> Disposition:
        """Disposition courante (sert aux tests et au clic)."""
        return self._disposition

    def noeud_en(self, point: QPointF) -> str:
        """Identifiant du bloc sous un point du widget, ou chaîne vide."""
        for identifiant, rect in self._disposition.blocs.items():
            if rect.contains(point):
                return identifiant
        return ""

    # --- taille ---------------------------------------------------------------

    def _recalculer(self) -> None:
        largeur = largeur_bloc_pour(self._description, max(self.width(), 1))
        self._disposition = disposer(self._description, largeur)
        minimale = disposer(self._description, LARGEUR_MIN)
        # Largeur minimale : celle de la carte aux blocs les plus étroits. En
        # dessous, la zone défilante qui contient la carte fait défiler.
        self.setMinimumWidth(int(minimale.largeur + 1))
        self.setFixedHeight(int(self._disposition.hauteur + 1))
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 — nom imposé par Qt
        maximale = disposer(self._description, LARGEUR_MAX)
        return QSize(int(maximale.largeur), int(maximale.hauteur))

    def resizeEvent(self, evenement) -> None:  # noqa: N802
        super().resizeEvent(evenement)
        largeur = largeur_bloc_pour(self._description, max(self.width(), 1))
        if abs(largeur - self._disposition.largeur_bloc) > 0.5:
            self._disposition = disposer(self._description, largeur)
            self.update()

    def _theme_change(self, _effectif: str) -> None:
        self.update()

    # --- souris, clavier, infobulle -------------------------------------------

    def mousePressEvent(self, evenement) -> None:  # noqa: N802
        identifiant = self.noeud_en(evenement.position())
        if identifiant:
            self.setFocus()
            self.choisir(identifiant)
        super().mousePressEvent(evenement)

    def mouseMoveEvent(self, evenement) -> None:  # noqa: N802
        identifiant = self.noeud_en(evenement.position())
        if identifiant != self._survolee:
            self._survolee = identifiant
            self.setCursor(Qt.PointingHandCursor if identifiant else Qt.ArrowCursor)
            self.update()
        super().mouseMoveEvent(evenement)

    def leaveEvent(self, evenement) -> None:  # noqa: N802
        self._survolee = ""
        self.update()
        super().leaveEvent(evenement)

    def keyPressEvent(self, evenement) -> None:  # noqa: N802
        """Flèches gauche / droite : bloc précédent / suivant ; Entrée : choisir."""
        ordre = [n.identifiant for n in self._description.noeuds()]
        if not ordre:
            super().keyPressEvent(evenement)
            return
        touche = evenement.key()
        if touche in (Qt.Key_Right, Qt.Key_Left):
            rang = ordre.index(self._choisie) if self._choisie in ordre else -1
            rang = (rang + (1 if touche == Qt.Key_Right else -1)) % len(ordre)
            self.choisir(ordre[rang])
            return
        if touche in (Qt.Key_Return, Qt.Key_Enter) and self._choisie:
            self.phase_choisie.emit(self._choisie)
            return
        super().keyPressEvent(evenement)

    def event(self, evenement) -> bool:
        if evenement.type() == QEvent.ToolTip:
            identifiant = self.noeud_en(QPointF(evenement.pos()))
            noeud = next((n for n in self._description.noeuds()
                          if n.identifiant == identifiant), None)
            if noeud is not None:
                texte = f"{noeud.libelle} — {noeud.libelle_statut}"
                if noeud.aide:
                    texte += f"\n{noeud.aide}"
                QToolTip.showText(evenement.globalPos(), texte, self)
            else:
                QToolTip.hideText()
                evenement.ignore()
            return True
        return super().event(evenement)

    # --- dessin (L3, L6) ---------------------------------------------------------

    def paintEvent(self, _evenement) -> None:  # noqa: N802
        j = hub_theme.courant()
        peintre = QPainter(self)
        peintre.setRenderHint(QPainter.Antialiasing)
        d = self._disposition

        # Traits de liaison, sous les blocs.
        stylo = QPen(QColor(j.bordure_forte), 2)
        stylo.setCapStyle(Qt.FlatCap)
        stylo.setJoinStyle(Qt.MiterJoin)
        peintre.setPen(stylo)
        for points in d.liens:
            for a, b in zip(points, points[1:]):
                peintre.drawLine(a, b)

        # Libellés de groupe.
        petite = QFont(self.font())
        petite.setPointSizeF(max(self.font().pointSizeF() - 0.5, 7.0))
        petite.setBold(True)
        peintre.setFont(petite)
        for rect, texte, souligne in d.libelles:
            if souligne:
                peintre.setPen(QPen(QColor(j.bordure), 2))
                peintre.drawLine(rect.topLeft(), rect.topRight())
            peintre.setPen(QColor(j.texte2))
            metriques = QFontMetricsF(petite)
            peintre.drawText(rect.adjusted(0, 3, 0, 0), Qt.AlignLeft | Qt.AlignTop,
                             metriques.elidedText(texte, Qt.ElideRight, rect.width()))

        # Blocs.
        noeuds = {n.identifiant: n for n in self._description.noeuds()}
        for identifiant, rect in d.blocs.items():
            self._peindre_bloc(peintre, j, noeuds[identifiant], rect)
        peintre.end()

    def _peindre_bloc(self, peintre: QPainter, j, noeud: Noeud, rect: QRectF) -> None:
        choisi = noeud.identifiant == self._choisie
        survole = noeud.identifiant == self._survolee
        if choisi:
            # Halo d'accent doux autour du bloc choisi, puis contour d'accent.
            peintre.setPen(Qt.NoPen)
            peintre.setBrush(QColor(j.accent_doux))
            peintre.drawRoundedRect(rect.adjusted(-3, -3, 3, 3), 10, 10)
        fond = j.surface if noeud.suivante else j.statut(noeud.statut, "fond")
        if choisi:
            contour = QPen(QColor(j.accent), 2)
        elif noeud.suivante:
            contour = QPen(QColor(j.accent), 1.5, Qt.DashLine)
        elif survole:
            contour = QPen(QColor(j.bordure_forte), 1)
        else:
            contour = QPen(QColor(j.bordure), 1)
        peintre.setPen(contour)
        peintre.setBrush(QColor(fond))
        peintre.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 8, 8)

        # Nom de la phase : deux lignes au plus, coupées proprement.
        interieur = rect.adjusted(6, 7, -5, -7)
        police = QFont(self.font())
        police.setBold(True)
        peintre.setFont(police)
        metriques = QFontMetricsF(police)
        peintre.setPen(QColor(j.texte))
        lignes = _couper(noeud.libelle, metriques, interieur.width(), 2)
        hauteur_ligne = metriques.height()
        for rang, ligne in enumerate(lignes):
            peintre.drawText(QRectF(interieur.left(), interieur.top() + rang * hauteur_ligne,
                                    interieur.width(), hauteur_ligne),
                             Qt.AlignLeft | Qt.AlignVCenter, ligne)

        # Statut écrit (L3), précédé d'un point de la couleur du statut.
        normale = QFont(self.font())
        normale.setPointSizeF(max(self.font().pointSizeF() - 1, 7.0))
        normale.setBold(noeud.suivante)
        peintre.setFont(normale)
        metriques = QFontMetricsF(normale)
        y_statut = interieur.bottom() - metriques.height()
        couleur_point = j.accent if noeud.suivante else j.statut(noeud.statut, "point")
        couleur_texte = j.lien if noeud.suivante else j.statut(noeud.statut, "texte")
        peintre.setPen(Qt.NoPen)
        peintre.setBrush(QColor(couleur_point))
        rayon = 3.5
        peintre.drawEllipse(QPointF(interieur.left() + rayon, y_statut + metriques.height() / 2),
                            rayon, rayon)
        peintre.setPen(QColor(couleur_texte))
        texte = tr("Suivante") if noeud.suivante else noeud.libelle_statut
        zone = QRectF(interieur.left() + 2 * rayon + 5, y_statut,
                      interieur.width() - 2 * rayon - 5, metriques.height())
        peintre.drawText(zone, Qt.AlignLeft | Qt.AlignVCenter,
                         metriques.elidedText(texte, Qt.ElideRight, zone.width()))


def _couper(texte: str, metriques: QFontMetricsF, largeur: float, lignes_max: int) -> list[str]:
    """Coupe un texte en lignes de la largeur donnée, aux espaces.

    La dernière ligne autorisée est raccourcie par « … » si le texte ne tient
    pas. Un mot plus long que la largeur est lui-même raccourci.
    """
    mots = texte.split()
    lignes: list[str] = []
    courante = ""
    for rang, mot in enumerate(mots):
        essai = f"{courante} {mot}".strip()
        if metriques.horizontalAdvance(essai) <= largeur or not courante:
            courante = essai
            continue
        lignes.append(courante)
        courante = mot
        if len(lignes) == lignes_max - 1:
            courante = " ".join(mots[rang:])
            break
    if courante:
        lignes.append(courante)
    lignes = lignes[:lignes_max]
    return [metriques.elidedText(ligne, Qt.ElideRight, largeur) for ligne in lignes]
