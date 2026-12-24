# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_etude.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.4 (2026-12-24 : listes dépliées gardées après un scan automatique, G38 de hub_gui) ; 1.2 (2026-12-16 : interface traduisible (G29 de hub_gui) ; tailles et statuts dans la langue en service) ; 1.1 (2026-12-14 : rangé dans bureau/, imports « from coeur import … ») ; avant : 1.0
================================================================================

ROLE DU MODULE
--------------
Ce que la page « Études » de SimulHub affiche (disposition de la piste D des
maquettes, SimulHub 7.0) :

    ┌───────────┬────────────────────────────────────────────────────────┐
    │ ÉTUDES    │ SIR-X                                                  │
    │ [filtre]  │ SIR-XT01_Recale1                  [✎2][⇩][📁][zip][⋯] │
    │           │ 214 fichiers · 18,6 Go · 6 phases faites sur 11        │
    │ SIR-X     │ Note : …                                               │
    │  XT01 6/11│ ┌ Pipeline ─────────────────── légende ─────────────┐  │
    │  ▬▬▬▬▭▭▭  │ │            [Calcul CalculiX]                       │  │
    │  Proch. : │ │ [Géom]─[Modèle]─[Export]─[.rad]─[Starter]─[Moteur]…│  │
    │  XT02 2/11│ └────────────────────────────────────────────────────┘  │
    │           │ ┌ PROCHAINE ÉTAPE ───────────────────────────────────┐  │
    │           │ │ Conversion des animations  [À faire ▾]  [▶ Lancer] │  │
    │           │ │ Entrées : 31          Sorties : —                  │  │
    │           │ └────────────────────────────────────────────────────┘  │
    │           │ ● 308-30deg · Moteur — 41 / 120          [Voir]        │
    └───────────┴────────────────────────────────────────────────────────┘

Contenu :
  - VueEtude : la colonne de droite (projet, étude ou message d'accueil) ;
  - DetailPhase : le détail de la phase choisie sur la carte ;
  - PuceStatut : étiquette de statut cliquable, qui ouvre un menu ;
  - ZoneFichiers : une liste de fichiers repliable (G6, G7) ;
  - DelegueEtude : dessin d'une étude dans la liste de gauche (nom,
    avancement, prochaine étape) ;
  - BandeauTravaux : les traitements en cours, sous la vue d'étude ;
  - decrire_carte : traduit configuration + état en DescriptionCarte.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_gui.py        fenêtre, rail, travaux ; reçoit les gestes
          |
    hub_gui_etude.py  CE MODULE : affichage de la page Études
          |
          +-- hub_carte.py   carte du pipeline (feuille)
          +-- hub_theme.py   couleurs, icônes

Ce module n'importe PAS hub_gui (import circulaire). Les widgets reçoivent la
fenêtre principale (`fenetre`) et appellent ses méthodes publiques pour tout
geste : enregistrer_statut, marquer_aval, lancer_phase, choisir_outil,
ouvrir_notes_phase, ouvrir_notes_etude, importer, ouvrir_dossier_courant,
exporter_etude_courante, restaurer_une_archive, archiver_les_bruts, ouvrir,
ouvrir_dossier_de, ouvrir_assistant_courbes, montrer_travail.

INVARIANTS
----------
  V1  Aucune logique métier (G1) : la phase suggérée vient de
      hub_etat.prochaine_phase (E11), la branche principale de
      Configuration.branche_principale (I18), le décompte de hub_etat.resume
      (E10). Ici, on met en forme.
  V2  Aucune écriture (G2) : chaque geste est transmis à la fenêtre.
  V3  Faits observés et faits déclarés restent distincts (G5) : les fichiers
      viennent du disque, le statut de l'utilisateur ; les incohérences sont
      affichées en encadré, jamais corrigées en silence.
  V4  Le détail d'une phase montre TOUJOURS deux zones, ce qu'elle lit et ce
      qu'elle produit (G7), même vides ; une longue liste n'est construite
      qu'au premier dépliage (G6).
  V5  Aucune couleur écrite ici (H1). Le dessin de la liste des études lit
      les jetons du thème courant au moment de peindre.
  V6  La phase choisie sur la carte est retenue PAR ÉTUDE pendant la session
      (dictionnaire indexé par chemin) : revenir sur une étude retrouve la
      phase qu'on regardait. Par défaut : la phase suggérée, sinon la
      première phase du pipeline.
================================================================================
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QAction, QColor, QFont, QFontMetricsF, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QProgressBar,
    QScrollArea,
    QPushButton,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from bureau import hub_carte
from bureau import hub_theme
from coeur.hub_core import PHASE_AUTRES, Configuration, ContenuPhase, Etude, Fichier, Projet, constituer_unites
from coeur.hub_etat import LIBELLES_STATUTS, Commentaire, EtatEtude, Resume, libelle_statut

from coeur.hub_langue import tr, trc, trn

__version__ = "1.4"

# Rôles de données posés sur les éléments de la liste des études (arbre).
# « type » vaut "projet" ou "etude" ; « chemin » sert à retrouver la sélection
# après un rescan (G4). Les trois suivants nourrissent DelegueEtude.
ROLE_TYPE = Qt.UserRole
ROLE_CHEMIN = Qt.UserRole + 1
ROLE_RESUME = Qt.UserRole + 2       # Resume de hub_etat, ou None
ROLE_LIGNE2 = Qt.UserRole + 3       # texte sous le nom : prochaine étape…
ROLE_EN_COURS = Qt.UserRole + 4     # vrai si un traitement occupe l'étude

# Longueur maximale d'un aperçu de commentaire.
LONGUEUR_APERCU_NOTE = 300


# =============================================================================
# Petites fonctions de mise en forme
# =============================================================================

def format_taille(octets: int) -> str:
    """Poids lisible : « 340 Mo », « 2,4 Go ».

    Unités décimales (1000) et non binaires (1024) : c'est ce qu'affiche
    l'explorateur Windows pour les tailles de fichiers, et un écart entre les
    deux ferait douter du chiffre.
    """
    if octets <= 0:
        return "—"
    valeur = float(octets)
    for unite in ("o", "ko", tr("Mo"), tr("Go"), tr("To")):
        decimales = 0 if unite in ("o", "ko") else 1
        # Le seuil tient compte de l'ARRONDI : sans cela 999 999 octets
        # s'afficherait « 1000 ko » au lieu de « 1,0 Mo ».
        if round(valeur, decimales) < 1000 or unite == tr("To"):
            # G29 : unité et séparateur décimal suivent la langue (« 2,4 Go »
            # en français, « 2.4 GB » en anglais). Le contexte de trc()
            # distingue cette virgule de toute autre.
            texte = f"{valeur:.{decimales}f}".replace(".", trc("séparateur décimal", ","))
            unites = {"o": tr("o"), "ko": tr("ko"), tr("Mo"): tr("Mo"), tr("Go"): tr("Go"),
                      tr("To"): tr("To")}
            return f"{texte} {unites[unite]}"
        valeur /= 1000
    return "—"


def apercu_note(commentaires: list[Commentaire]) -> str:
    """Dernier commentaire, raccourci, pour une infobulle. Vide s'il n'y en a pas."""
    if not commentaires:
        return ""
    texte = commentaires[-1].texte
    if len(texte) > LONGUEUR_APERCU_NOTE:
        texte = texte[:LONGUEUR_APERCU_NOTE - 1] + "…"
    return texte


def _etiquette(texte: str = "", role: str = "", retour_ligne: bool = False) -> QLabel:
    """QLabel avec un rôle de style (G25)."""
    etiquette = QLabel(texte)
    if role:
        etiquette.setProperty("role", role)
    if retour_ligne:
        etiquette.setWordWrap(True)
    return etiquette


def _bouton_icone(nom_icone: str, aide: str, action, texte: str = "") -> QToolButton:
    """Bouton à icône, décrit au survol (G26). Avec `texte`, l'icône est suivie
    du texte (un compteur, par exemple)."""
    bouton = QToolButton()
    hub_theme.poser_icone(bouton, nom_icone)
    bouton.setIconSize(hub_theme.taille_icone())
    bouton.setToolTip(aide)
    bouton.setAccessibleName(aide.split("\n")[0])
    bouton.setProperty("role", "icone")
    if texte:
        bouton.setText(texte)
        bouton.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    if action is not None:
        bouton.clicked.connect(action)
    return bouton


def _carte(accent: bool = False) -> tuple[QFrame, QVBoxLayout]:
    """Cadre « carte » (surface, contour, coins arrondis) et sa colonne."""
    cadre = QFrame()
    cadre.setProperty("role", "carte_accent" if accent else "carte")
    colonne = QVBoxLayout(cadre)
    colonne.setContentsMargins(14, 12, 14, 12)
    colonne.setSpacing(8)
    return cadre, colonne


def libelle_resume(resume: Resume) -> str:
    """« 6 phases faites sur 11 », avec le nombre de phases à refaire s'il y en a."""
    texte = trn("{faites} phase faite sur {total}", "{faites} phases faites sur {total}",
                resume.faites).format(faites=resume.faites, total=resume.total)
    if resume.a_refaire:
        texte += tr(" · {a_refaire} à refaire").format(a_refaire=resume.a_refaire)
    return texte


# =============================================================================
# Carte : traduction configuration + état -> description (V1)
# =============================================================================

def decrire_carte(config: Configuration, etat: EtatEtude, par_phase: dict,
                  prochaine: str | None, preference_branche: str = "") -> hub_carte.DescriptionCarte:
    """Construit la description de la carte (L2 de hub_carte, V1).

    La branche principale vient de config.branche_principale (I18) ; la phase
    suggérée, de hub_etat.prochaine_phase (E11). Les infobulles rappellent les
    nombres de fichiers lus et produits (faits observés, V3).
    """
    def noeud(phase) -> hub_carte.Noeud:
        statut = etat.statut(phase.identifiant)
        contenu = par_phase.get(phase.identifiant, ContenuPhase())
        aide = tr("Lit : {lus} · produit : {produits}").format(
            lus=len(contenu.entrees) or tr("rien"), produits=len(contenu.sorties) or tr("rien"))
        if phase.identifiant == prochaine:
            aide += "\n" + tr("Prochaine étape suggérée.")
        return hub_carte.Noeud(
            identifiant=phase.identifiant,
            libelle=phase.libelle,
            statut=statut,
            libelle_statut=libelle_statut(statut),
            suivante=phase.identifiant == prochaine,
            aide=aide,
        )

    def rangee(branche) -> hub_carte.Rangee:
        return hub_carte.Rangee(
            branche.identifiant, branche.libelle,
            tuple(noeud(p) for p in config.phases_de_branche(branche.identifiant)))

    tronc = config.branche_tronc()
    principale = config.branche_principale(preference_branche)
    autres = [b for b in config.branches
              if not b.tronc and (principale is None or b.identifiant != principale.identifiant)]
    return hub_carte.DescriptionCarte(
        tronc=rangee(tronc) if tronc else None,
        principale=rangee(principale) if principale else None,
        autres=tuple(rangee(b) for b in autres),
    )


# =============================================================================
# Listes de fichiers (G6, G7)
# =============================================================================

class ZoneFichiers(QWidget):
    """Un compteur repliable et sa liste de fichiers (G6, G7).

    Sert deux fois par phase : une fois pour ce qu'elle lit, une fois pour ce
    qu'elle produit. La liste n'est construite qu'au premier dépliage — une
    phase de conversion peut contenir plusieurs centaines d'animations.
    """

    def __init__(self, fenetre, intitule: str, fichiers: list[Fichier]) -> None:
        super().__init__()
        self.fenetre = fenetre
        self.fichiers = fichiers
        self._construite = False

        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(0, 0, 0, 0)
        colonne.setSpacing(2)

        self.bouton = QToolButton()
        self.bouton.setCheckable(True)
        self.bouton.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.bouton.setArrowType(Qt.RightArrow)
        self.bouton.setProperty("role", "zone")
        self.bouton.setText(
            f"{intitule} · {len(fichiers)}" if fichiers
            else tr("{intitule} · rien").format(intitule=intitule)
        )
        self.bouton.setEnabled(bool(fichiers))
        self.bouton.toggled.connect(self._basculer)
        self.bouton.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        rangee = QHBoxLayout()
        rangee.setContentsMargins(0, 0, 0, 0)
        rangee.addWidget(self.bouton)
        # VR5 : analyse à la demande, pas à chaque rescan (les .out peuvent
        # être volumineux et continuer à être écrits pendant le calcul).
        listings = [f for f in fichiers if f.etape in ("listing_starter", "listing_moteur")]
        self.bouton_diagnostic = None
        if listings:
            self.bouton_diagnostic = QToolButton()
            self.bouton_diagnostic.setText(tr("Diagnostic solveur"))
            if len(listings) == 1:
                self.bouton_diagnostic.clicked.connect(lambda: self._diagnostic(listings[0]))
            else:
                menu_listings = QMenu(self.bouton_diagnostic)
                for fichier in listings:
                    menu_listings.addAction(fichier.nom_affiche, lambda _checked=False, f=fichier: self._diagnostic(f))
                self.bouton_diagnostic.setMenu(menu_listings)
                self.bouton_diagnostic.setPopupMode(QToolButton.InstantPopup)
            rangee.addWidget(self.bouton_diagnostic)
        rangee.addStretch(1)
        colonne.addLayout(rangee)

        self.liste = QListWidget()
        self.liste.setVisible(False)
        self.liste.setMaximumHeight(150)
        # Sélection multiple, pour tracer plusieurs fichiers d'un coup. Le
        # double-clic n'ouvre toujours qu'un fichier.
        self.liste.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.liste.itemDoubleClicked.connect(
            lambda item: self.fenetre.ouvrir(self.fichiers[self.liste.row(item)], None)
        )
        self.liste.setContextMenuPolicy(Qt.CustomContextMenu)
        self.liste.customContextMenuRequested.connect(self._menu_contextuel)
        colonne.addWidget(self.liste)

        if fichiers and len(fichiers) <= fenetre.config.seuil_repli:
            self.bouton.setChecked(True)

    def _basculer(self, ouvert: bool) -> None:
        self.bouton.setArrowType(Qt.DownArrow if ouvert else Qt.RightArrow)
        if ouvert and not self._construite:
            for fichier in self.fichiers:
                element = QListWidgetItem(fichier.nom_affiche)
                element.setToolTip(str(fichier.chemin))
                self.liste.addItem(element)
            self._construite = True
            # Hauteur minimale de trois lignes (ou moins s'il y a moins de
            # fichiers) : sans elle, la zone défilante écrase les listes.
            # Hauteur ajustée au nombre de fichiers : 6 lignes au plus, au-delà
            # la liste défile. Une liste d'un seul fichier ne doit pas occuper
            # la hauteur de dix.
            lignes = min(len(self.fichiers), 6)
            hauteur_ligne = max(self.liste.sizeHintForRow(0), 18)
            hauteur = lignes * hauteur_ligne + 2 * self.liste.frameWidth() + 6
            self.liste.setMinimumHeight(min(hauteur, 3 * hauteur_ligne + 12))
            self.liste.setMaximumHeight(hauteur)
        self.liste.setVisible(ouvert)

    def _diagnostic(self, fichier: Fichier) -> None:
        from coeur import hub_diagnostics_rad as dr
        boite = QMessageBox(self)
        boite.setWindowTitle(tr("Diagnostic solveur"))
        boite.setTextFormat(Qt.PlainText)
        try:
            bilan = dr.lire(fichier.chemin)
        except OSError as erreur:
            boite.setIcon(QMessageBox.Warning)
            boite.setText(tr("Impossible de lire le listing : {erreur}").format(erreur=erreur))
            boite.exec()
            return
        etats = {"echec": tr("Échec signalé par le solveur"),
                 "indetermine": tr("Fin normale non confirmée (calcul en cours ou listing incomplet)"),
                 "avertissements": tr("Fin normale avec avertissements"),
                 "reussi": tr("Fin normale signalée (ne valide pas la physique)")}
        boite.setText(fichier.nom_affiche + "\n" + etats[bilan.etat])
        boite.setInformativeText(tr("{e} erreur(s) identifiée(s), {a} avertissement(s).\nLe listing reste la référence.")
                                 .format(e=bilan.erreurs, a=bilan.avertissements))
        boite.setIcon(QMessageBox.Critical if bilan.etat == "echec" else
                      QMessageBox.Information if bilan.etat == "reussi" else QMessageBox.Warning)
        details = [f"{m.niveau.upper()} ID {m.code} · L{m.ligne} · {m.titre}" for m in bilan.messages]
        if len(details) < bilan.erreurs + bilan.avertissements:
            details.append(tr("Détail partiel (100 messages maximum). Consultez le listing complet."))
        if details:
            boite.setDetailedText("\n".join(details))
        boite.exec()

    def _menu_contextuel(self, position) -> None:
        element = self.liste.itemAt(position)
        if element is None:
            return
        fichier = self.fichiers[self.liste.row(element)]
        menu = QMenu(self)
        menu.addAction(tr("Ouvrir avec l'outil par défaut"),
                       lambda: self.fenetre.ouvrir(fichier, None))
        sous_menu = menu.addMenu(tr("Ouvrir avec…"))
        for outil in self.fenetre.config.outils.values():
            sous_menu.addAction(outil.libelle,
                                lambda o=outil: self.fenetre.ouvrir(fichier, o))
        menu.addSeparator()
        menu.addAction(tr("Ouvrir le dossier contenant"),
                       lambda: self.fenetre.ouvrir_dossier_de(fichier.chemin.parent))

        # Assistant de courbes (G24). C'est hub_courbes qui dit quel fichier se
        # trace (G1). Import paresseux : sans numpy, l'entrée n'apparaît pas.
        selection = [self.fichiers[self.liste.row(e)] for e in self.liste.selectedItems()]
        if fichier not in selection:
            selection = [fichier]
        try:
            from coeur.hub_courbes import est_nom_de_modele, est_source_lisible
        except ImportError:
            est_nom_de_modele = est_source_lisible = None
        if est_source_lisible is not None:
            sources = [f.chemin for f in selection if est_source_lisible(f.chemin)]
            if est_nom_de_modele(fichier.chemin):
                menu.addSeparator()
                menu.addAction(
                    tr("Ouvrir dans l'assistant de courbes"),
                    lambda: self.fenetre.ouvrir_assistant_courbes(modele=fichier.chemin),
                )
            elif sources:
                menu.addSeparator()
                texte = tr("Tracer dans l'assistant de courbes")
                if len(sources) > 1:
                    texte += tr(" ({n} fichiers)").format(n=len(sources))
                menu.addAction(
                    texte, lambda s=sources: self.fenetre.ouvrir_assistant_courbes(fichiers=s)
                )
        menu.exec(self.liste.mapToGlobal(position))


# =============================================================================
# Statut et détail d'une phase
# =============================================================================

class PuceStatut(QToolButton):
    """Étiquette de statut cliquable : affiche le statut, ouvre un menu.

    Remplace la pastille et la liste déroulante de la version 5 : un seul
    élément, lisible (le libellé est écrit, H2) et coloré par la feuille de
    style selon la propriété « statut ». Choisir une entrée du menu appelle
    `fenetre.enregistrer_statut`, qui décide (G22 : « À refaire » ouvre la
    boîte de commentaire) ; la puce n'affiche le nouveau statut que si
    l'enregistrement a réussi.
    """

    def __init__(self, fenetre, identifiant_phase: str, statut: str, modifiable: bool) -> None:
        super().__init__()
        self.fenetre = fenetre
        self.identifiant_phase = identifiant_phase
        self.setProperty("role", "puce")
        self.setPopupMode(QToolButton.InstantPopup)
        self.setToolButtonStyle(Qt.ToolButtonTextOnly)
        menu = QMenu(self)
        self.actions_statut: dict[str, QAction] = {}
        for identifiant in LIBELLES_STATUTS:
            action = menu.addAction(libelle_statut(identifiant))
            action.setCheckable(True)
            action.triggered.connect(lambda _c=False, s=identifiant: self._choisir(s))
            self.actions_statut[identifiant] = action
        self.setMenu(menu)
        self.setEnabled(modifiable)
        self.setToolTip(
            tr("Statut déclaré de la phase. Cliquer pour le changer.")
            if modifiable else
            tr("Le fichier d'état n'est pas exploitable : l'écriture est bloquée "
               "tant qu'il n'est pas corrigé.")
        )
        self.afficher(statut)

    def statut(self) -> str:
        return str(self.property("statut"))

    def afficher(self, statut: str) -> None:
        """Affiche un statut SANS rien enregistrer."""
        self.setProperty("statut", statut)
        self.setText(f"{libelle_statut(statut)}  ▾")
        for identifiant, action in self.actions_statut.items():
            action.setChecked(identifiant == statut)
        hub_theme.repolir(self)

    def _choisir(self, statut: str) -> None:
        if statut == self.statut():
            return
        if self.fenetre.enregistrer_statut(self.identifiant_phase, statut):
            self.afficher(statut)
        else:
            self.afficher(self.statut())  # annulation ou échec : rien ne change


class DetailPhase(QWidget):
    """Détail de la phase choisie : statut, action, fichiers lus et produits.

    Attributs utiles aux tests et à la fenêtre :
        puce, bouton_lancer (ou None), bouton_outil (ou None), bouton_notes,
        bouton_aval, zone_entrees, zone_sorties.
    """

    def __init__(self, fenetre, phase, contenu: ContenuPhase, statut: str,
                 commentaires: list[Commentaire], modifiable: bool, suivante: bool,
                 disponible: bool) -> None:
        super().__init__()
        self.fenetre = fenetre
        self.phase = phase
        self.identifiant_phase = phase.identifiant
        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(0, 0, 0, 0)
        colonne.setSpacing(8)

        if suivante:
            colonne.addWidget(_etiquette(tr("PROCHAINE ÉTAPE"), "surtitre"))

        # --- titre, statut, actions --------------------------------------------
        ligne = QHBoxLayout()
        ligne.setSpacing(8)
        titre = _etiquette(phase.libelle + (tr("  (itératif)") if phase.iteratif else ""),
                           "titre_phase", retour_ligne=True)
        # Largeur minimale : le titre entier, dans la limite de 360 px. Au-delà
        # (fenêtre étroite, nom très long), il passe à la ligne plutôt que
        # d'élargir la vue. ensurePolished applique d'abord la police du rôle.
        titre.ensurePolished()
        titre.setMinimumWidth(min(titre.fontMetrics().horizontalAdvance(titre.text()) + 6, 360))
        ligne.addWidget(titre)
        self.puce = PuceStatut(fenetre, phase.identifiant, statut, modifiable)
        ligne.addWidget(self.puce)
        ligne.addStretch(1)

        self.bouton_lancer: QPushButton | None = None
        self.bouton_outil: QToolButton | None = None
        outil = fenetre._outil_de(phase) if getattr(phase, "outil", "") else None
        if outil is not None:
            self.bouton_lancer = QPushButton(self._texte_lancer(outil, contenu))
            self.bouton_lancer.setProperty("role", "primaire")
            hub_theme.poser_icone(self.bouton_lancer, "lancer", "sur_accent")
            self._aide_lancer = self._aide(outil, contenu)
            self.bouton_lancer.setToolTip(self._aide_lancer)
            self.bouton_lancer.clicked.connect(lambda: fenetre.lancer_phase(phase, contenu))
            self.definir_disponibilite(disponible)
            ligne.addWidget(self.bouton_lancer)
            possibles = fenetre.config.outils_de_phase(phase)
            if len(possibles) > 1:
                self.bouton_outil = _bouton_icone(
                    "changer_outil",
                    tr("Changer d'outil pour cette phase (actuel : {libelle}).\n"
                       "Les outils produisent des formats différents ; changer ne "
                       "supprime rien.").format(libelle=outil.libelle), None)
                self.bouton_outil.setPopupMode(QToolButton.InstantPopup)
                menu = QMenu(self.bouton_outil)
                for possible in possibles:
                    action = menu.addAction(possible.libelle)
                    action.setCheckable(True)
                    action.setChecked(possible.identifiant == outil.identifiant)
                    action.triggered.connect(
                        lambda _c=False, i=possible.identifiant:
                        fenetre.choisir_outil(phase.identifiant, i))
                self.bouton_outil.setMenu(menu)
                ligne.addWidget(self.bouton_outil)

        nombre = len(commentaires)
        self.bouton_notes = _bouton_icone(
            "commentaire",
            (tr("Commentaires de cette phase ({nombre}).\nCliquer pour les lire ou en ajouter un.").format(nombre=nombre)
             if nombre else tr("Ajouter un commentaire à cette phase.")),
            lambda: fenetre.ouvrir_notes_phase(phase.identifiant),
            texte=str(nombre) if nombre else "")
        ligne.addWidget(self.bouton_notes)
        self.bouton_aval = _bouton_icone(
            "refaire",
            tr("Marquer « à refaire » toutes les phases en aval déclarées faites.\n"
               "La liste est montrée avant tout changement."),
            lambda: fenetre.marquer_aval(phase.identifiant))
        self.bouton_aval.setEnabled(modifiable)
        ligne.addWidget(self.bouton_aval)
        colonne.addLayout(ligne)

        # --- description ------------------------------------------------------------
        if outil is not None:
            description = tr("Outil : {libelle}").format(libelle=outil.libelle)
            if outil.sous_dossier_sortie:
                description += tr(" · résultats rangés dans {sous_dossier_sortie}").format(sous_dossier_sortie=outil.sous_dossier_sortie)
        else:
            description = (tr("Phase sans outil lancé par SimulHub : on y travaille dans "
                              "le logiciel concerné, puis on déclare son statut."))
        colonne.addWidget(_etiquette(description, "secondaire", retour_ligne=True))
        dernier = apercu_note(commentaires)
        if dernier:
            note = _etiquette(tr("Dernier commentaire : {dernier}").format(dernier=dernier), "note", retour_ligne=True)
            note.setTextFormat(Qt.PlainText)
            colonne.addWidget(note)

        # --- ce qu'elle lit, ce qu'elle produit (V4, G7) ----------------------------
        grille = QGridLayout()
        grille.setHorizontalSpacing(24)
        self.zone_entrees = ZoneFichiers(fenetre, tr("Ce qu'elle lit"), contenu.entrees)
        self.zone_sorties = ZoneFichiers(fenetre, tr("Ce qu'elle produit"), contenu.sorties)
        grille.addWidget(self.zone_entrees, 0, 0, Qt.AlignTop)
        grille.addWidget(self.zone_sorties, 0, 1, Qt.AlignTop)
        grille.setColumnStretch(0, 1)
        grille.setColumnStretch(1, 1)
        colonne.addLayout(grille)

    @staticmethod
    def _texte_lancer(outil, contenu: ContenuPhase) -> str:
        """Libellé du bouton : le geste et sa portée (G26)."""
        n = len(contenu.entrees)
        if n > 1:
            return tr("Lancer sur les {n} fichiers").format(n=n)
        return tr("Lancer {libelle}").format(libelle=outil.libelle)

    @staticmethod
    def _aide(outil, contenu: ContenuPhase) -> str:
        """Infobulle du bouton : quel outil, sur quoi, en combien d'exécutions.

        Le nombre d'EXECUTIONS n'est pas celui des fichiers : un outil en mode
        groupe traite toute une série en une fois.
        """
        if not contenu.entrees:
            return tr("Aucune entrée : rien à lancer.")
        try:
            executions = len(constituer_unites(contenu.entrees, outil.entree))
        except ValueError:
            executions = len(contenu.entrees)
        if len(contenu.entrees) == 1:
            return tr("Lancer {libelle} sur {nom}.").format(libelle=outil.libelle, nom=contenu.entrees[0].nom)
        if executions == 1:
            return (tr("Lancer {libelle} sur les {n} fichiers "
                       "d'entrée, en une seule conversion.").format(libelle=outil.libelle, n=len(contenu.entrees)))
        return (tr("Lancer {libelle} sur les {n} fichiers "
                   "d'entrée, en {executions} exécutions.").format(libelle=outil.libelle, n=len(contenu.entrees), executions=executions))

    def definir_disponibilite(self, disponible: bool) -> None:
        """Active le lancement si l'étude est libre et qu'il y a des entrées (G8)."""
        if self.bouton_lancer is None:
            return
        a_des_entrees = self._aide_lancer != tr("Aucune entrée : rien à lancer.")
        self.bouton_lancer.setEnabled(disponible and a_des_entrees)
        if a_des_entrees and not disponible:
            self.bouton_lancer.setToolTip(
                self._aide_lancer + tr("\n\nIndisponible : un traitement occupe déjà "
                   "cette étude, ou la limite d'études en parallèle est atteinte."))
        else:
            self.bouton_lancer.setToolTip(self._aide_lancer)


# =============================================================================
# Vue d'étude (colonne de droite)
# =============================================================================

class VueEtude(QWidget):
    """Colonne de droite de la page Études : projet, étude, ou accueil."""

    def __init__(self, fenetre) -> None:
        super().__init__()
        self.fenetre = fenetre
        self.colonne = QVBoxLayout(self)
        self.colonne.setContentsMargins(24, 18, 24, 18)
        self.colonne.setSpacing(12)
        # Le contenu ne descend jamais sous sa hauteur minimale : la zone
        # défilante fait défiler au lieu de tout écraser (défaut de la 5.5).
        self.colonne.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)
        self.choix_par_etude: dict[str, str] = {}  # V6
        self.carte: hub_carte.CartePipeline | None = None
        self.detail: DetailPhase | None = None
        self.etude: Etude | None = None
        self._donnees = None   # ce qu'il faut pour reconstruire le détail
        self.bouton_notes_etude: QToolButton | None = None

    # --- utilitaires --------------------------------------------------------------

    def vider(self) -> None:
        """Retire tout le contenu. Les widgets sont détruits plus tard par Qt."""
        self.carte = None
        self.detail = None
        self.etude = None
        self._donnees = None
        self.bouton_notes_etude = None
        while self.colonne.count():
            element = self.colonne.takeAt(0)
            widget = element.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
            elif element.layout() is not None:
                _vider_disposition(element.layout())

    def afficher_vide(self, message: str) -> None:
        """Accueil : ce qu'on peut faire, et comment."""
        self.vider()
        self.colonne.addStretch(1)
        titre = _etiquette(tr("Choisissez une étude"), "titre_etude")
        titre.setAlignment(Qt.AlignCenter)
        self.colonne.addWidget(titre)
        texte = _etiquette(message, "secondaire", retour_ligne=True)
        texte.setAlignment(Qt.AlignCenter)
        self.colonne.addWidget(texte)
        self.colonne.addStretch(2)

    def afficher_projet(self, projet: Projet) -> None:
        """Un projet n'a pas de pipeline : on montre ses fichiers partagés."""
        self.vider()
        self.colonne.addWidget(_etiquette(tr("Projet"), "secondaire"))
        self.colonne.addWidget(_etiquette(projet.nom, "titre_etude"))
        self.colonne.addWidget(_etiquette(
            tr("{n} étude(s) · {nombre_fichiers} fichier(s) partagé(s) "
               "· {taille}").format(n=len(projet.etudes), nombre_fichiers=projet.nombre_fichiers, taille=format_taille(projet.taille)), "secondaire"))
        aide = _etiquette(
            tr("Pour créer une étude dans ce projet : bouton « Étude » au-dessus de la "
               "liste. Les fichiers posés à la racine du projet sont partagés entre "
               "ses études."), "secondaire", retour_ligne=True)
        self.colonne.addWidget(aide)
        if projet.fichiers:
            cadre, colonne = _carte()
            colonne.addWidget(_etiquette(tr("Fichiers du projet"), "titre"))
            fichiers = sorted(projet.fichiers, key=lambda f: f.nom_affiche.lower())
            colonne.addWidget(ZoneFichiers(self.fenetre, tr("Fichiers partagés"), fichiers))
            self.colonne.addWidget(cadre)
        self.colonne.addStretch(1)

    # --- étude ----------------------------------------------------------------------

    def afficher_etude(self, etude: Etude, etat: EtatEtude, par_phase: dict,
                       resume: Resume, prochaine: str | None, disponible: bool,
                       archives: list[Path], incoherences: list[str],
                       a_fichier_depart: bool) -> None:
        """Construit la vue complète d'une étude (V1 à V6)."""
        self.vider()
        self.etude = etude
        config = self.fenetre.config
        modifiable = etat.lisible

        # --- en-tête ---------------------------------------------------------------
        entete = QHBoxLayout()
        entete.setSpacing(6)
        bloc_titre = QVBoxLayout()
        bloc_titre.setSpacing(2)
        bloc_titre.addWidget(_etiquette(etude.nom_projet, "secondaire"))
        bloc_titre.addWidget(_etiquette(etude.nom, "titre_etude"))
        meta = _etiquette(
            tr("{nombre_fichiers} fichier(s) · {taille} · "
               "{libelle_resume}").format(nombre_fichiers=etude.nombre_fichiers, taille=format_taille(etude.taille), libelle_resume=libelle_resume(resume)), "secondaire", retour_ligne=True)
        meta.setToolTip(str(etude.chemin))
        bloc_titre.addWidget(meta)
        entete.addLayout(bloc_titre, 1)

        nombre_notes = len(etat.commentaires_etude())
        self.bouton_notes_etude = _bouton_icone(
            "notes", tr("Notes de l'étude : hypothèses et choix communs à toutes les phases."),
            self.fenetre.ouvrir_notes_etude, texte=str(nombre_notes) if nombre_notes else "")
        entete.addWidget(self.bouton_notes_etude, 0, Qt.AlignTop)
        entete.addWidget(_bouton_icone(
            "importer", tr("Importer un fichier dans l'étude.\nUn fichier existant n'est "
               "jamais remplacé."), self.fenetre.importer), 0, Qt.AlignTop)
        entete.addWidget(_bouton_icone(
            "dossier_ouvert", tr("Ouvrir le dossier de l'étude dans l'Explorateur Windows."),
            self.fenetre.ouvrir_dossier_courant), 0, Qt.AlignTop)
        entete.addWidget(_bouton_icone(
            "exporter", tr("Exporter toute l'étude dans un fichier .zip.\nRien n'est supprimé."),
            self.fenetre.exporter_etude_courante), 0, Qt.AlignTop)
        plus = _bouton_icone(
            "plus", tr("Autres actions : restaurer une archive, archiver les fichiers bruts "
               "déjà convertis."), None)
        plus.setPopupMode(QToolButton.InstantPopup)
        menu = QMenu(plus)
        restaurer = menu.addAction(hub_theme.icone("restaurer"), tr("Restaurer une archive…"),
                                   self.fenetre.restaurer_une_archive)
        restaurer.setEnabled(bool(archives))
        menu.addSeparator()
        # G14 : la seule action irréversible, rangée à part, libellé explicite.
        menu.addAction(hub_theme.icone("archiver"),
                       tr("Archiver puis supprimer les bruts déjà convertis…"),
                       self.fenetre.archiver_les_bruts)
        plus.setMenu(menu)
        entete.addWidget(plus, 0, Qt.AlignTop)
        self.colonne.addLayout(entete)

        dernier = apercu_note(etat.commentaires_etude())
        if dernier:
            note = _etiquette(tr("Note de l'étude : {dernier}").format(dernier=dernier), "note", retour_ligne=True)
            note.setTextFormat(Qt.PlainText)
            self.colonne.addWidget(note)

        # --- signalements (G5, G15) ------------------------------------------------
        if archives:
            self.colonne.addWidget(_encadre(
                tr("{n} archive(s) dans cette étude. Des fichiers absents de la "
                   "vue s'y trouvent peut-être : menu ⋯, « Restaurer une archive ».").format(n=len(archives)), "info"))
        if not modifiable:
            self.colonne.addWidget(_encadre(etat.message, "erreur"))
        if not a_fichier_depart:
            self.colonne.addWidget(_encadre(
                tr("Cette étude ne contient aucun fichier de départ (géométrie ou maillage). "
                   "Utilisez le bouton d'import pour en ajouter un."), "alerte"))
        for message in incoherences:
            self.colonne.addWidget(_encadre(message, "alerte"))

        # --- carte du pipeline -------------------------------------------------------
        cadre, colonne = _carte()
        haut = QHBoxLayout()
        titre_carte = _etiquette(tr("Pipeline"), "titre")
        titre_carte.setToolTip(tr("Cliquer sur une phase pour afficher son détail en dessous.\n"
                                  "Flèches gauche et droite : phase précédente ou suivante."))
        haut.addWidget(titre_carte)
        haut.addSpacing(12)
        for statut in LIBELLES_STATUTS:
            texte = libelle_statut(statut)
            pastille = QLabel()
            pastille.setFixedSize(10, 10)
            pastille.setProperty("role", "pastille")
            pastille.setProperty("statut", statut)
            haut.addWidget(pastille)
            haut.addWidget(_etiquette(texte, "secondaire"))
            haut.addSpacing(6)
        haut.addStretch(1)
        colonne.addLayout(haut)
        self.carte = hub_carte.CartePipeline()
        description = decrire_carte(config, etat, par_phase, prochaine,
                                    self.fenetre.preferences.get("branche_principale"))
        identifiants = [n.identifiant for n in description.noeuds()]
        cle = str(etude.chemin)
        choisie = self.choix_par_etude.get(cle)
        if choisie not in identifiants:
            choisie = prochaine or (identifiants[0] if identifiants else "")
        self.carte.definir(description, choisie)
        self.carte.phase_choisie.connect(self._phase_choisie)
        # La carte défile SEULE quand la fenêtre est étroite : sans cette zone,
        # sa largeur minimale élargissait toute la vue, et l'en-tête comme le
        # bouton de lancement sortaient de l'écran.
        defilement = QScrollArea()
        defilement.setWidget(self.carte)
        defilement.setWidgetResizable(True)
        defilement.setFrameShape(QFrame.NoFrame)
        defilement.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        defilement.setFixedHeight(
            self.carte.height() + defilement.horizontalScrollBar().sizeHint().height() + 2)
        defilement.setMinimumWidth(200)
        colonne.addWidget(defilement)
        self.colonne.addWidget(cadre)

        # --- détail de la phase choisie ---------------------------------------------
        self._donnees = (etat, par_phase, prochaine, disponible, modifiable)
        self._cadre_detail = None
        self._afficher_detail(choisie)

        # --- fichiers hors pipeline (I8 du cœur) --------------------------------------
        autres = par_phase.get(PHASE_AUTRES, ContenuPhase())
        if not autres.vide:
            cadre, colonne = _carte()
            colonne.addWidget(_etiquette(tr("Fichiers hors pipeline"), "titre"))
            colonne.addWidget(_etiquette(
                tr("Fichiers de l'étude qu'aucune règle du .ini ne range dans une phase."),
                "secondaire", retour_ligne=True))
            colonne.addWidget(ZoneFichiers(self.fenetre, tr("Fichiers"), autres.tous()))
            self.colonne.addWidget(cadre)
        self.colonne.addStretch(1)

    def _phase_choisie(self, identifiant: str) -> None:
        if self.etude is not None:
            self.choix_par_etude[str(self.etude.chemin)] = identifiant
        self._afficher_detail(identifiant)

    def _afficher_detail(self, identifiant: str) -> None:
        """(Re)construit le cadre de détail, à la place du précédent."""
        if self._donnees is None or self.etude is None:
            return
        etat, par_phase, prochaine, disponible, modifiable = self._donnees
        phase = self.fenetre.config.phase(identifiant)
        position = None
        if self._cadre_detail is not None:
            position = self.colonne.indexOf(self._cadre_detail)
            self.colonne.removeWidget(self._cadre_detail)
            self._cadre_detail.hide()
            self._cadre_detail.deleteLater()
            self._cadre_detail = None
        self.detail = None
        if phase is None:
            return
        cadre, colonne = _carte(accent=identifiant == prochaine)
        self.detail = DetailPhase(
            self.fenetre, phase, par_phase.get(identifiant, ContenuPhase()),
            etat.statut(identifiant), etat.commentaires(identifiant), modifiable,
            suivante=identifiant == prochaine, disponible=disponible)
        colonne.addWidget(self.detail)
        self._cadre_detail = cadre
        if position is None or position < 0:
            # Juste après la carte : son cadre est le dernier ajouté à ce stade.
            self.colonne.addWidget(cadre)
        else:
            self.colonne.insertWidget(position, cadre)

    def etat_des_listes(self) -> dict | None:
        """Listes dépliées et fichiers sélectionnés du détail affiché.

        À passer à restaurer_listes après une reconstruction que l'utilisateur
        n'a pas demandée (scan automatique, G38 de hub_gui).
        """
        if self.detail is None or self.etude is None:
            return None
        return {"cle": (self.etude.chemin, self.detail.identifiant_phase),
                "zones": [(bool(zone.fichiers), zone.bouton.isChecked(),
                           {zone.fichiers[i.row()].chemin for i in zone.liste.selectedIndexes()},
                           zone.liste.verticalScrollBar().value())
                          for zone in (self.detail.zone_entrees, self.detail.zone_sorties)]}

    def restaurer_listes(self, etat: dict | None) -> None:
        """Remet les listes comme avant, si c'est la même phase de la même étude."""
        if (etat is None or self.detail is None or self.etude is None
                or etat["cle"] != (self.etude.chemin, self.detail.identifiant_phase)):
            return
        for zone, (remplie, ouverte, choisis, position) in zip(
                (self.detail.zone_entrees, self.detail.zone_sorties), etat["zones"]):
            # Une zone vide n'a rien à déplier ; une zone qui vient de recevoir
            # ses premiers fichiers garde son ouverture par défaut (G6).
            if not zone.fichiers or not remplie:
                continue
            zone.bouton.setChecked(ouverte)
            for rang, fichier in enumerate(zone.fichiers):
                if fichier.chemin in choisis and rang < zone.liste.count():
                    zone.liste.item(rang).setSelected(True)
            zone.liste.verticalScrollBar().setValue(position)

    def definir_disponibilite(self, disponible: bool) -> None:
        """Répercute la disponibilité des lancements (G8) sans tout reconstruire."""
        if self._donnees is not None:
            etat, par_phase, prochaine, _ancienne, modifiable = self._donnees
            self._donnees = (etat, par_phase, prochaine, disponible, modifiable)
        if self.detail is not None:
            self.detail.definir_disponibilite(disponible)


def _encadre(texte: str, niveau: str) -> QLabel:
    """Encadré de signalement à niveau (« info », « alerte », « erreur »)."""
    etiquette = _etiquette(texte, "encadre", retour_ligne=True)
    etiquette.setProperty("niveau", niveau)
    return etiquette


def _vider_disposition(disposition) -> None:
    """Retire récursivement le contenu d'une disposition imbriquée."""
    while disposition.count():
        element = disposition.takeAt(0)
        widget = element.widget()
        if widget is not None:
            widget.hide()
            widget.deleteLater()
        elif element.layout() is not None:
            _vider_disposition(element.layout())


# =============================================================================
# Liste des études : dessin d'un élément (V5)
# =============================================================================

class DelegueEtude(QStyledItemDelegate):
    """Dessine les projets et les études de la liste de gauche.

    Projet : nom en petites capitales, gris. Étude : nom, « 6 / 11 », barre
    d'avancement des phases faites (E10), puis une ligne d'état (prochaine
    étape, traitement en cours, phases à refaire). Les données sont posées sur
    l'élément par la fenêtre (ROLE_RESUME, ROLE_LIGNE2, ROLE_EN_COURS).
    """

    HAUTEUR_ETUDE = 56
    HAUTEUR_PROJET = 30

    def sizeHint(self, option, index) -> QSize:  # noqa: N802
        base = super().sizeHint(option, index)
        etude = index.data(ROLE_TYPE) == "etude"
        return QSize(base.width(), self.HAUTEUR_ETUDE if etude else self.HAUTEUR_PROJET)

    def paint(self, peintre: QPainter, option, index) -> None:
        j = hub_theme.courant()
        peintre.save()
        peintre.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(option.rect).adjusted(2, 2, -4, -2)
        selectionne = bool(option.state & QStyle.State_Selected)
        survole = bool(option.state & QStyle.State_MouseOver)
        if selectionne or survole:
            peintre.setPen(Qt.NoPen)
            peintre.setBrush(QColor(j.accent_doux if selectionne else j.survol))
            peintre.drawRoundedRect(rect, 6, 6)

        police = QFont(option.font)
        texte = index.data(Qt.DisplayRole) or ""
        if index.data(ROLE_TYPE) != "etude":
            police.setBold(True)
            police.setCapitalization(QFont.AllUppercase)
            police.setPointSizeF(max(police.pointSizeF() - 1, 7.0))
            peintre.setFont(police)
            peintre.setPen(QColor(j.texte2))
            peintre.drawText(rect.adjusted(6, 0, -6, 0), Qt.AlignLeft | Qt.AlignVCenter,
                             QFontMetricsF(police).elidedText(texte, Qt.ElideRight,
                                                              rect.width() - 12))
            peintre.restore()
            return

        interieur = rect.adjusted(8, 5, -8, -5)
        resume: Resume | None = index.data(ROLE_RESUME)
        # Ligne 1 : nom et décompte.
        police.setBold(True)
        if index.data(Qt.FontRole) is not None and index.data(Qt.FontRole).italic():
            police.setItalic(True)   # étude sans fichier de départ
        peintre.setFont(police)
        metriques = QFontMetricsF(police)
        compte = f"{resume.faites} / {resume.total}" if resume else ""
        normale = QFont(option.font)
        normale.setPointSizeF(max(normale.pointSizeF() - 0.5, 7.0))
        largeur_compte = QFontMetricsF(normale).horizontalAdvance(compte) + 6
        peintre.setPen(QColor(j.texte))
        peintre.drawText(QRectF(interieur.left(), interieur.top(),
                                interieur.width() - largeur_compte, metriques.height()),
                         Qt.AlignLeft | Qt.AlignVCenter,
                         metriques.elidedText(texte, Qt.ElideRight,
                                              interieur.width() - largeur_compte))
        peintre.setFont(normale)
        peintre.setPen(QColor(j.texte2))
        peintre.drawText(QRectF(interieur.right() - largeur_compte, interieur.top(),
                                largeur_compte, metriques.height()),
                         Qt.AlignRight | Qt.AlignVCenter, compte)
        # Barre d'avancement.
        y_barre = interieur.top() + metriques.height() + 4
        barre = QRectF(interieur.left(), y_barre, interieur.width(), 4)
        peintre.setPen(Qt.NoPen)
        peintre.setBrush(QColor(j.bordure))
        peintre.drawRoundedRect(barre, 2, 2)
        if resume and resume.total:
            remplie = QRectF(barre.left(), barre.top(), barre.width() * resume.fraction, 4)
            peintre.setBrush(QColor(j.fait_point))
            peintre.drawRoundedRect(remplie, 2, 2)
        # Ligne d'état.
        ligne2 = index.data(ROLE_LIGNE2) or ""
        en_cours = bool(index.data(ROLE_EN_COURS))
        peintre.setPen(QColor(j.en_cours_texte if en_cours else j.texte2))
        metriques2 = QFontMetricsF(normale)
        peintre.drawText(QRectF(interieur.left(), y_barre + 7, interieur.width(),
                                metriques2.height()),
                         Qt.AlignLeft | Qt.AlignVCenter,
                         metriques2.elidedText(ligne2, Qt.ElideRight, interieur.width()))
        peintre.restore()


# =============================================================================
# Traitements en cours (sous la vue d'étude)
# =============================================================================

class BandeauTravaux(QWidget):
    """Une ligne par traitement ACTIF, avec un bouton pour voir sa sortie.

    Reçoit les mêmes instantanés que le moniteur réduit (EtatTravail de
    hub_moniteur) : une seule source pour « où en est ce travail », jamais
    deux phrases différentes pour la même chose. Masqué quand rien ne tourne.
    """

    def __init__(self, fenetre) -> None:
        super().__init__()
        self.fenetre = fenetre
        self.setProperty("role", "bandeau")
        self.colonne = QVBoxLayout(self)
        self.colonne.setContentsMargins(16, 8, 16, 8)
        self.colonne.setSpacing(4)
        self._lignes: dict[str, tuple[QWidget, QLabel, QLabel]] = {}
        self.setVisible(False)

    def mettre_a_jour(self, etats) -> None:
        """Ajoute, met à jour ou retire les lignes. Ne reconstruit que ce qui
        change : appelée à chaque ligne de sortie d'un moteur."""
        actifs = {e.identifiant: e for e in etats if e.actif}
        for identifiant in list(self._lignes):
            if identifiant not in actifs:
                ligne, _, _ = self._lignes.pop(identifiant)
                self.colonne.removeWidget(ligne)
                ligne.deleteLater()
        for identifiant, etat in actifs.items():
            if identifiant not in self._lignes:
                ligne = QWidget()
                rangee = QHBoxLayout(ligne)
                rangee.setContentsMargins(0, 0, 0, 0)
                pastille = QLabel()
                pastille.setFixedSize(10, 10)
                pastille.setProperty("role", "pastille")
                pastille.setProperty("statut", "en_cours")
                rangee.addWidget(pastille)
                nom = _etiquette("", "titre")
                rangee.addWidget(nom)
                progression = QProgressBar()
                progression.setRange(0, 0)       # avancement indéterminé
                progression.setMaximumHeight(6)
                progression.setTextVisible(False)
                progression.setMaximumWidth(160)
                rangee.addWidget(progression)
                texte = _etiquette("", "secondaire")
                rangee.addWidget(texte, 1)
                voir = QPushButton(tr("Voir la sortie"))
                voir.setToolTip(tr("Afficher la sortie de ce traitement (page Calculs)."))
                voir.clicked.connect(lambda _c=False, i=identifiant: self.fenetre.montrer_travail(i))
                rangee.addWidget(voir)
                self.colonne.addWidget(ligne)
                self._lignes[identifiant] = (ligne, nom, texte)
            _, nom, texte = self._lignes[identifiant]
            nom.setText(etat.nom_etude)
            texte.setText(etat.etat)
        self.setVisible(bool(self._lignes))
