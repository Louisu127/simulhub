# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_moniteur.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-16 : interface traduisible, textes par tr()) ; 1.1
================================================================================

ROLE DU MODULE
--------------
Petite fenêtre de suivi affichée pendant que la fenêtre principale de SimulHub
est MASQUEE. Elle sert au cas suivant : un calcul OpenRADIOSS dure plusieurs
heures, la grande fenêtre gêne à l'écran, mais on veut garder sous les yeux
l'avancement et le bouton d'arrêt.

    +-----------------------------------------------+
    | SimulHub — suivi                              |
    |-----------------------------------------------|
    | chute_1m                             1 h 12   |
    | Moteur — 1 / 1                    [ Arrêter ] |
    | CYCLE 128000  T= 4.9871E-02                   |
    |-----------------------------------------------|
    | boitier_2m                             3 min  |
    | Conversion des animations — 42 / 300  [Arrêter]|
    |-----------------------------------------------|
    |                        [ Revenir à SimulHub ] |
    +-----------------------------------------------+

Une ligne par travail actif : depuis la version 5.0, deux études peuvent
travailler de front, et un moniteur qui n'afficherait qu'un seul calcul
contredirait cette concurrence.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_gui.py        fenêtre principale, travaux, fils d'exécution
          |
          +-- hub_moniteur.py   CE MODULE : affichage réduit, rien d'autre

Le module est volontairement une FEUILLE de l'architecture : il n'importe rien
de SimulHub, pas même hub_core. Il reçoit des EtatTravail — de simples données
— et renvoie deux intentions par signaux. C'est ce qui le rend testable seul,
en plateforme « offscreen », sans configuration ni disque.
Seule exception (1.2) : coeur.hub_langue, pour tr(). C'est un module de la
bibliothèque standard seulement, sans état de SimulHub : la feuille reste
testable seule (en français, aucun catalogue n'étant installé).

INVARIANTS
----------
  M1  Aucune logique métier, et aucun import depuis hub_gui. L'inverse créerait
      un import circulaire, et surtout ferait de ce module un second endroit où
      se déciderait l'état d'un travail. Ce module AFFICHE ce qu'on lui donne.
  M2  Aucun état propre. L'affichage est entièrement dérivé de la liste passée
      à `mettre_a_jour`. Les widgets sont conservés d'un appel à l'autre pour
      ne pas reconstruire la fenêtre à chaque ligne de sortie reçue, mais ils
      ne portent aucune information que l'appelant n'aurait pas.
  M3  La fenêtre n'a PAS de parent et n'utilise pas le drapeau Qt.Tool. Une
      fenêtre Qt.Tool, ou une fenêtre enfant, est masquée par Qt en même temps
      que son parent : le moniteur disparaîtrait précisément au moment où on
      masque la fenêtre principale, c'est-à-dire dans son seul cas d'usage.
  M4  Fermer le moniteur demande la RESTAURATION, jamais la fermeture de
      SimulHub. Un calcul en cours ne doit pas pouvoir être tué par une croix
      rouge cliquée dans un coin de l'écran.
  M5  Le temps écoulé est calculé à partir des repères `debut` et `fin`
      fournis par l'appelant, jamais mesuré ici. Le moniteur peut être ouvert
      et refermé plusieurs fois pendant un même calcul, et les durées ne
      doivent pas repartir de zéro.
  M7  (VERSION 1.1) Aucune couleur ici (H1 de hub_theme). Le module pose des
      RÔLES sur ses widgets (« titre », « secondaire », « console », « vide »,
      « separateur ») : ce ne sont que des chaînes, que la feuille de style de
      l'application traduit selon le thème. Le module reste donc une feuille,
      sans importer hub_theme (M1), et suit le thème sombre comme le reste.
  M6  Ce module ne connaît ni Path, ni fichier, ni processus. L'identifiant
      d'un travail est une chaîne opaque, rendue telle quelle avec la demande
      d'arrêt : c'est l'appelant qui sait ce qu'elle désigne.
================================================================================
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from coeur.hub_langue import marquer, tr

__version__ = "1.2"

TITRE_FENETRE = marquer("SimulHub — suivi")

# Largeur fixe : le moniteur est fait pour rester au-dessus d'une autre
# application. Une fenêtre redimensionnable finirait par occuper autant de
# place que celle qu'on cherche à libérer.
LARGEUR = 460

# Au-delà, la dernière ligne de sortie est coupée. Les listings OpenRADIOSS
# contiennent des lignes très longues, qui élargiraient la fenêtre.
LONGUEUR_LIGNE = 90

# Période de rafraîchissement des durées. Une seconde suffit : la valeur
# affichée est en minutes au-delà de la première minute.
PERIODE_DUREE_MS = 1000


def duree_lisible(secondes: float) -> str:
    """Durée compacte : « 42 s », « 7 min », « 1 h 12 ».

    Volontairement imprécise au-delà de l'heure : sur un calcul de plusieurs
    heures, la seconde n'apporte rien et le texte change de largeur à chaque
    rafraîchissement, ce qui fait vibrer la fenêtre.
    """
    secondes = max(0, int(secondes))
    if secondes < 60:
        return f"{secondes} s"
    minutes = secondes // 60
    if minutes < 60:
        return tr("{minutes} min").format(minutes=minutes)
    return f"{minutes // 60} h {minutes % 60:02d}"


def _raccourcir(texte: str, longueur: int = LONGUEUR_LIGNE) -> str:
    """Coupe une ligne trop longue, en gardant sa FIN.

    C'est la fin qui porte l'information sur un listing de solveur : le numéro
    de cycle et le temps courant sont en bout de ligne, l'en-tête est répété à
    l'identique des milliers de fois.
    """
    texte = texte.strip()
    if len(texte) <= longueur:
        return texte
    return "…" + texte[-(longueur - 1):]


@dataclass
class EtatTravail:
    """Instantané d'un travail, tel que le moniteur doit l'afficher.

    C'est le seul contrat entre hub_gui et ce module. Il ne contient que du
    texte et des nombres : aucun widget, aucun Path, aucun objet de SimulHub
    (M1, M6).

    Attributs:
        identifiant  : clé opaque du travail. Rendue telle quelle avec la
                       demande d'arrêt. Côté hub_gui, c'est le chemin de
                       l'étude en texte, ce que ce module ignore.
        nom_etude    : titre de la ligne.
        etat         : texte d'avancement DEJA COMPOSE par l'appelant
                       (« Moteur — 3 / 12 », « Moteur — terminé »). Le
                       moniteur ne le fabrique pas : sinon la même phrase
                       serait construite à deux endroits, et les deux
                       finiraient par diverger.
        actif        : le travail tourne encore. Commande l'état du bouton.
        derniere_ligne : dernière ligne de sortie reçue, ou chaîne vide.
        debut        : repère de temps monotone du démarrage (time.monotonic).
        fin          : même repère à la fin, ou 0.0 tant que le travail tourne.
    """

    identifiant: str
    nom_etude: str
    etat: str
    actif: bool = True
    derniere_ligne: str = ""
    debut: float = 0.0
    fin: float = 0.0

    def duree(self, maintenant: float | None = None) -> float:
        """Temps écoulé, figé à la fin du travail (M5)."""
        if not self.debut:
            return 0.0
        reference = self.fin if self.fin else (
            maintenant if maintenant is not None else time.monotonic()
        )
        return max(0.0, reference - self.debut)


class LigneMoniteur(QWidget):
    """Une ligne du moniteur : un travail, son avancement, son bouton d'arrêt.

    Créée une fois par travail et réutilisée à chaque rafraîchissement. Les
    lignes de sortie d'un solveur arrivent parfois plusieurs fois par seconde ;
    reconstruire les widgets à chaque fois ferait clignoter la fenêtre.
    """

    arret_demande = Signal(str)

    def __init__(self, etat: EtatTravail) -> None:
        super().__init__()
        self.identifiant = etat.identifiant

        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(8, 6, 8, 6)
        colonne.setSpacing(2)

        bandeau = QHBoxLayout()
        self.etiquette_etude = QLabel()
        self.etiquette_etude.setProperty("role", "titre")
        bandeau.addWidget(self.etiquette_etude, 1)
        self.etiquette_duree = QLabel()
        self.etiquette_duree.setProperty("role", "secondaire")
        bandeau.addWidget(self.etiquette_duree, 0, Qt.AlignRight)
        colonne.addLayout(bandeau)

        bas = QHBoxLayout()
        self.etiquette_etat = QLabel()
        bas.addWidget(self.etiquette_etat, 1)
        self.bouton_arreter = QPushButton(tr("Arrêter"))
        self.bouton_arreter.clicked.connect(
            lambda _=False: self.arret_demande.emit(self.identifiant)
        )
        bas.addWidget(self.bouton_arreter, 0)
        colonne.addLayout(bas)

        self.etiquette_ligne = QLabel()
        self.etiquette_ligne.setProperty("role", "console")
        self.etiquette_ligne.setTextFormat(Qt.PlainText)
        colonne.addWidget(self.etiquette_ligne)

        self.appliquer(etat)

    def appliquer(self, etat: EtatTravail, maintenant: float | None = None) -> None:
        """Met la ligne à jour depuis un état (M2)."""
        self.identifiant = etat.identifiant
        self.etiquette_etude.setText(etat.nom_etude)
        self.etiquette_etat.setText(etat.etat)
        self.bouton_arreter.setEnabled(bool(etat.actif))
        ligne = _raccourcir(etat.derniere_ligne)
        self.etiquette_ligne.setText(ligne)
        # Une étiquette vide occuperait quand même la hauteur d'une ligne :
        # sur trois travaux, cela fait trois bandes blanches sans raison.
        self.etiquette_ligne.setVisible(bool(ligne))
        self.rafraichir_duree(etat, maintenant)

    def rafraichir_duree(self, etat: EtatTravail,
                         maintenant: float | None = None) -> None:
        """Réécrit la seule durée. Appelée par le minuteur, une fois par
        seconde, sans toucher au reste de la ligne."""
        self.etiquette_duree.setText(duree_lisible(etat.duree(maintenant)))


class MoniteurReduit(QWidget):
    """Fenêtre de suivi affichée quand la fenêtre principale est masquée.

    Utilisation, côté hub_gui :

        self.moniteur = MoniteurReduit(au_dessus=True)
        self.moniteur.arret_demande.connect(self._arreter_par_identifiant)
        self.moniteur.restauration_demandee.connect(self.restaurer)
        self.moniteur.mettre_a_jour(self._etats_moniteur())
        self.moniteur.show()
        self.hide()

    ATTENTION (M3) : la fenêtre est créée SANS parent. Lui en donner un la
    ferait disparaître en même temps que la fenêtre principale masquée.
    """

    arret_demande = Signal(str)
    restauration_demandee = Signal()

    def __init__(self, au_dessus: bool = True) -> None:
        super().__init__(None)  # M3 : jamais de parent
        self.setWindowTitle(tr(TITRE_FENETRE))  # LG8-ok
        self.setFixedWidth(LARGEUR)
        if au_dessus:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)

        self._lignes: dict[str, LigneMoniteur] = {}
        self._etats: dict[str, EtatTravail] = {}

        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(6, 6, 6, 6)
        colonne.setSpacing(4)

        self._zone = QVBoxLayout()
        self._zone.setContentsMargins(0, 0, 0, 0)
        self._zone.setSpacing(0)
        colonne.addLayout(self._zone)

        self.etiquette_vide = QLabel(tr("Aucun traitement en cours."))
        self.etiquette_vide.setProperty("role", "vide")
        self.etiquette_vide.setAlignment(Qt.AlignCenter)
        colonne.addWidget(self.etiquette_vide)

        colonne.addStretch(1)

        bandeau = QHBoxLayout()
        bandeau.addStretch(1)
        self.bouton_restaurer = QPushButton(tr("Revenir à SimulHub"))
        self.bouton_restaurer.clicked.connect(
            lambda _=False: self.restauration_demandee.emit()
        )
        bandeau.addWidget(self.bouton_restaurer)
        colonne.addLayout(bandeau)

        # Le minuteur ne rafraîchit QUE les durées. L'avancement, lui, est
        # poussé par la fenêtre à chaque événement reçu des fils : interroger
        # périodiquement l'état des travaux depuis ici supposerait de garder
        # une référence sur eux, ce que M1 interdit.
        self._minuteur = QTimer(self)
        self._minuteur.setInterval(PERIODE_DUREE_MS)
        self._minuteur.timeout.connect(self._rafraichir_durees)
        self._minuteur.start()

    # --- affichage -----------------------------------------------------------

    def mettre_a_jour(self, etats: list[EtatTravail]) -> None:
        """Affiche exactement les travaux passés, dans l'ordre reçu (M2).

        Les lignes déjà présentes sont réutilisées, les disparues supprimées.
        Un travail terminé n'est retiré que lorsque l'appelant cesse de
        l'envoyer : c'est lui qui décide combien de temps un compte rendu
        reste lisible.
        """
        maintenant = time.monotonic()
        self._etats = {etat.identifiant: etat for etat in etats}

        for identifiant in list(self._lignes):
            if identifiant not in self._etats:
                ligne = self._lignes.pop(identifiant)
                self._zone.removeWidget(ligne)
                ligne.setParent(None)
                ligne.deleteLater()

        for position, etat in enumerate(etats):
            ligne = self._lignes.get(etat.identifiant)
            if ligne is None:
                ligne = LigneMoniteur(etat)
                ligne.arret_demande.connect(self.arret_demande.emit)
                self._lignes[etat.identifiant] = ligne
                self._zone.insertWidget(position, ligne)
                if position:
                    self._zone.insertWidget(position, self._separateur())
            else:
                ligne.appliquer(etat, maintenant)

        self.etiquette_vide.setVisible(not etats)
        self.adjustSize()

    def _separateur(self) -> QFrame:
        trait = QFrame()
        trait.setFrameShape(QFrame.HLine)
        trait.setProperty("role", "separateur")
        return trait

    def _rafraichir_durees(self) -> None:
        maintenant = time.monotonic()
        for identifiant, ligne in self._lignes.items():
            etat = self._etats.get(identifiant)
            if etat is not None:
                ligne.rafraichir_duree(etat, maintenant)

    # --- fermeture -----------------------------------------------------------

    def closeEvent(self, evenement) -> None:  # noqa: N802 — nom imposé par Qt
        """Fermer le moniteur RESTAURE SimulHub (M4).

        La fenêtre principale est masquée à ce moment : accepter la fermeture
        sans prévenir personne laisserait un processus vivant sans aucune
        fenêtre, avec des calculs en cours et aucun moyen de les arrêter.
        """
        self._minuteur.stop()
        self.restauration_demandee.emit()
        evenement.accept()
