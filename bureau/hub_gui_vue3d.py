# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui_vue3d.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 2.8 (2026-12-24 : « Temps affiché » rempli d'office, U27) ; 2.7 (2026-12-22 : page sans titre, U26) ; 2.6 (2026-12-21 : libération du trièdre) ; 2.5 (2026-12-20, accès à la barre des fichiers pour PageModele) ; 2.4 (2026-12-19 : chantier mailleur, lot M2 — un onglet modifié peut refuser de se fermer, titre suivi, U25) ; 2.3 (2026-12-19 : chantier mailleur, lot M1 — les fichiers CAO
          (STEP, IGES, BREP) vont aussi à la page Modèle (U21)) ;
          2.2 (2026-12-17 : refonte RF3 — « Ouvrir dans la page Courbes »
          depuis le panneau des courbes (U24)) ;
          2.1 (2026-12-17 : refonte RF2 — onglet bâti sur l'établi commun
          (hub_etabli) : arbre Pièces / Sondes / Courbes / Coupes à gauche,
          réglages en sections repliables à droite (U23)) ;
          2.0 (2026-12-17 : refonte RF1 — la page sait fermer et rouvrir
          les onglets d'une étude (U22)) ;
          1.9 (2026-12-17 : les modèles .rad et .inp s'ouvrent dans un onglet
          « modèle », bureau/hub_gui_modele (U21)) ;
          1.8 (2026-12-17 : nouvel agencement validé par Louis (U20) ;
          échelle de couleur réglable, vues selon les axes, isoler une pièce) ;
          1.7 (2026-12-17 : panneau des courbes : une ligne par courbe
          (montrer, renommer, retirer), plusieurs graphes en onglets, courbe
          identique remplacée au lieu d'être doublée (U19)) ;
          1.6 (2026-12-17 : courbe de la sonde au cours du temps, dans un
          graphe sous la vue (U17, U18)) ;
          1.5 (2026-12-17 : lot 4, section « Analyse » : composante, déformée
          amplifiée, sonde au clic, min / max repérés (U14–U16)) ;
          1.4 (2026-12-17 : repli sur MPEG-4 quand l'encodeur H.264 ne prend
          pas la première image, voir U13) ; 1.3 (2026-12-16 : vidéo sous Windows, cadence déclarée au flux et
          nouvelle tentative d'envoi d'image, voir U13) ; 1.2 (2026-12-16 : interface traduisible (G29 de hub_gui) ; retours à la ligne du message « Fichier existant » corrigés) ; 1.1 (2026-12-16) — lot 3 : animation, échelle figée, temps affiché,
          incrustations, capture PNG et vidéo MP4 (U10–U13)
          1.0 (2026-12-16) — vue 3D de bureau, lot 2
================================================================================

ROLE DU MODULE
--------------
La page « Vue 3D » de SimulHub bureau : un sous-onglet par fichier .vtkhdf
ouvert, comme la page Courbes. Agencement de chaque onglet (U20) :

    +------------------------------------------------------------------+
    | Champ [..] Composante [..] Déformée x [..]   Sonde au clic  Vues |
    +---------+--------------------------------------+-----------------+
    | Pièces  |  vue 3D (titre, temps, barre)        | Affichage|Sonde |
    | [x] ... +--------------------------------------+ |Export         |
    |         |  |< Lire >|  ----o----  pas  temps   |                 |
    |         +--------------------------------------+                 |
    |         |  Courbes : liste | graphe            |                 |
    +---------+--------------------------------------+-----------------+

Cet agencement est celui que le pré-traitement réutilisera (feuille de route
de la vue 3D, fichiers du projet : bureau_vue3d/).

PLACE DANS L'ARCHITECTURE
-------------------------
    vue3d/hub_vue3d.py    lecture du .vtkhdf et filtres VTK (commun au serveur)
          |
    hub_gui_vue3d.py      CE MODULE : affichage et réglages, en Qt
          |
    hub_gui.py            page du rail (G28), ouverture d'un fichier par
                          l'outil interne « vue3d » (I19 du cœur)

Le module se lance aussi seul : lancer_vue3d.py [fichiers .vtkhdf…]

INVARIANTS
----------
U1  Aucune logique métier ici (G1) : lecture, érodés, coupe, échelle,
    liste des champs sont dans vue3d/hub_vue3d. Ce module affiche et
    transmet les réglages, rien d'autre.
U2  VTK est importé PARESSEUSEMENT, à l'ouverture du premier fichier.
    Importer ce module ne charge ni VTK ni vue3d : SimulHub démarre et la
    page s'affiche sans VTK ; ouvrir un fichier dit alors quoi installer.
U3  Lecture seule : ce module n'écrit rien, nulle part (P1 de hub_vue3d).
U4  Le rendu se fait dans le fil principal, après chaque mise à jour, par
    ZoneRendu.rendre() (P7 : hub_vue3d n'appelle jamais Render()).
U5  Un même fichier n'est jamais ouvert dans deux onglets (chemin résolu) :
    un pas pèse jusqu'à 500 Mo, l'ouvrir deux fois doublerait la mémoire.
U6  Fermer un onglet libère d'abord la fenêtre OpenGL (ZoneRendu.fermer)
    puis détruit le widget. Détruire un widget VTK sans Finalize() laisse
    un contexte OpenGL orphelin, cause connue de plantage à la fermeture.
U7  Le curseur de pas ne lit qu'au RELÂCHEMENT (setTracking(False)) :
    glisser sur 400 pas en lirait sinon des dizaines, de 500 Mo chacun.
U8  Les durées de la dernière lecture et du dernier affichage sont
    montrées dans l'onglet : c'est la mesure demandée sur les vrais
    calculs avant d'optimiser (étude de la vue 3D, section 12).
U9  Aucune couleur ici (G25) ; tout bouton porte un texte (G26).
U10 (1.1) L'animation avance d'un pas par tic de minuterie, dans le fil
    principal : un pas lent retarde le suivant, il n'y a jamais de file de
    pas en attente. Elle s'arrête avant tout export et à la fermeture.
U11 (1.1) Toute écriture passe par hub_actions.ecrire_fichier_neuf (A2, A9) :
    une capture ou une vidéo n'écrase jamais un fichier, dans une étude ou
    ailleurs. La destination est choisie par l'utilisateur.
U12 (1.1) La vidéo est d'abord encodée dans le dossier TEMPORAIRE du
    système (jamais dans une étude : QMediaRecorder écrit lui-même son
    fichier), puis confiée à ecrire_fichier_neuf. Le dossier temporaire est
    supprimé dans tous les cas, annulation et erreur comprises. Contrepartie
    assumée : la vidéo passe en mémoire une fois (quelques dizaines de Mo
    pour quelques centaines d'images).
U13 (1.1) Une vidéo est rendue image par image, hors temps réel : elle est
    fluide à la cadence choisie même si l'affichage à l'écran ne l'est pas.
    Le pas affiché avant l'export est rétabli après, même en cas d'annulation.
    Codec : H.264 si l'encodeur du poste le propose, sinon MPEG-4 (Qt
    Multimedia et son FFmpeg, livrés avec PySide6 : aucune dépendance de plus).
    (1.3) Sous Windows (encodeur Media Foundation « h264_mf »), la vidéo
    restait bloquée (« L'encodeur vidéo ne répond plus », journal Qt
    « Invalid frameRate 0 »). Deux précautions : la cadence est aussi
    déclarée au format du flux d'images (setStreamFrameRate), et une image
    refusée par un encodeur plein est renvoyée toutes les 50 ms en plus du
    signal readyToSendVideoFrame, qui peut être émis avant qu'on s'y abonne.
    (1.4) Cela n'a pas suffi : sous Windows, l'encodeur H.264 du système
    n'accepte jamais la première image. Si la première image n'est pas prise
    dans DELAI_DEMARRAGE_MS, l'enregistrement est abandonné (fichier
    temporaire effacé) et repris avec le codec suivant (MPEG-4). Invariant
    révisé : H.264 si l'encodeur du poste le propose ET fonctionne, sinon
    MPEG-4. Coût : jusqu'à DELAI_DEMARRAGE_MS d'attente de plus au début
    d'un export sur un poste où H.264 est cassé.
U14 (1.5) Sonde au clic : un clic gauche SANS glisser (moins de
    SEUIL_CLIC_PX pixels entre l'appui et le relâchement) pose la sonde,
    quand la case « Sonde au clic » est cochée. Glisser fait toujours
    tourner la vue : les deux gestes ne se gênent pas. Les observateurs
    sont posés sur l'interacteur de la fenêtre VTK ; une zone sans
    interacteur (tests) n'en reçoit pas, la sonde se pose alors par
    sonder_en().
U15 (1.5) Poser la sonde ou montrer les repères ne relit rien et ne
    recalcule pas les pièces (hub_vue3d.placer_reperes) : sur un gros
    calcul, un clic doit rester immédiat. « Tous les champs ici » relit
    le pas complet (P15) : curseur d'attente, à la demande seulement.
U16 (1.5) La composante proposée dépend du champ (P13) : la liste est
    refaite à chaque changement de champ et grisée pour un scalaire.
U17 (1.6) Courbe de la sonde : tracée dans un graphe SOUS la vue (même
    onglet), caché tant qu'il n'a pas de courbe. Chaque clic sur « Courbe de
    la sonde » AJOUTE une courbe (comparer deux points, deux composantes) ;
    « Effacer » les retire toutes. Un trait vertical suit le pas affiché.
    matplotlib est importé à la première courbe seulement (comme VTK, U2).
    La lecture de tous les pas (P17) montre sa progression et s'annule.
U19 (1.7) Panneau des courbes : chaque courbe a sa ligne (case pour la
    montrer, double-clic pour la renommer, Suppr ou « Retirer »). Plusieurs
    graphes, en onglets (« + » en ajoute un, la croix le ferme ; le dernier
    ne se ferme pas). Une courbe est ajoutée au graphe ACTIF ; une courbe de
    même clé (pièce, lieu, numéro, champ, composante) y est remplacée et non
    doublée. Le panneau se cache quand il n'a plus de courbe. Les couleurs
    des courbes sont celles du cycle de matplotlib : ce sont des données du
    graphe, pas du thème (G25 ne s'y applique pas, comme pour la page Courbes).
U20 (1.8) Agencement (maquette validée par Louis le 2026-12-17, fichiers du
    projet bureau_vue3d/maquettes/) : ce qu'on change tout le temps (champ,
    composante, déformée, mode de clic, vues) dans une barre au-dessus ; le
    lecteur (pas, lecture, cadence) sous la vue ; les courbes sous le
    lecteur ; les réglages en trois onglets à droite (Affichage, Sonde,
    Export), chacun défilant seul. Les noms des widgets n'ont pas changé :
    seule leur place a changé. Échelle de couleur (P18) et vues (P19) ne
    relisent rien et ne recalculent pas les pièces : un rendu suffit.
U18 (1.6) Export CSV des courbes : même format que l'assistant de courbes
    (hub_courbes.octets_csv, deux colonnes par courbe, « ; » et virgule
    décimale), donc relisible par lui pour filtrer (CFC) ; écrit par
    ecrire_fichier_neuf (U11).
U21 (1.9) Pré et post-traitement SÉPARÉS (demande de Louis, 2026-12-17) :
    un fichier .rad ou .inp, ou (2.3) un fichier CAO .step, .stp, .iges,
    .igs ou .brep (EXTENSIONS_MODELE) s'ouvre dans la page
    « Modèle » (bureau/hub_gui_modele.PageModele, qui hérite de PageVue3D),
    jamais ici ; cette page le refuse avec un message. Les deux pages ont
    les mêmes règles d'onglets (U5, U6). (2.4) Le fichier modèle SimulHub
    aussi : son extension vient de hub_config.ini (I25), hub_gui la déclare
    par `declarer_extension_modele` au chargement de la configuration.
U22 (2.0) Onglets rangés par étude (refonte RF1, demande de Louis) : la page
    sait dire quels fichiers sont ouverts (chemins_ouverts, chemin_courant),
    fermer une liste de fichiers (fermer_chemins) et les rouvrir
    (rouvrir). C'est hub_gui qui décide QUAND (G35) ; la page ne connaît pas
    les études. Rouvrir n'affiche aucun message : un fichier qui ne s'ouvre
    plus est sauté (la page reste utilisable).
U23 (2.1) Établi commun de l'analyse (refonte RF2, maquette
    resultats_harmonises) : à gauche un ArbreEtabli (bureau/hub_etabli) en
    quatre groupes, Pièces (case pour montrer, pastille de la couleur sans
    champ, P20 ; clic droit : isoler, tout montrer), Sondes, Courbes (un
    graphe par ligne) et Coupes ; un clic sur une sonde, un graphe ou une
    coupe mène à son réglage. À droite, PanneauReglages : mêmes onglets
    qu'en U20, chaque bloc devenu une section repliable (Temps affiché
    repliée d'office). Seul l'arbre remplace la liste des pièces
    (liste_pieces n'existe plus) ; les autres widgets gardent leur nom.
    L'arbre ne décide rien : il reflète la vue et le panneau des courbes,
    reconstruit après chaque rendu (_actualiser_arbre).
U24 (2.2) Passerelle vers la page Courbes (refonte RF3) : « Page Courbes… »
    du panneau des courbes enregistre d'abord le CSV (même boîte et mêmes
    règles que « CSV… », U18 : l'utilisateur choisit où, jamais
    d'écrasement), puis la page émet `vers_courbes(chemin)` ; hub_gui ouvre
    ce fichier dans l'assistant (G36). Rien n'est passé en mémoire : un
    modèle de courbes ne référence que des fichiers (T2 de hub_courbes),
    et un fichier temporaire disparaîtrait de ses références.
U27 (2.8) TEMPS AFFICHÉ REMPLI D'OFFICE (demande de Louis, 2026-12-24) : le
    .vtkhdf porte le numéro du pas. À l'ouverture, origine, échelle et unité
    sont proposées par vue3d/hub_temps d'après les fichiers du calcul, et une
    ligne dit d'où elles viennent. Les champs restent modifiables. Sans
    source sûre, rien n'est rempli et la ligne le dit.
U26 (2.7) TITRE facultatif : une page dont TITRE est vide (page Modèle, demande
    de Louis) range ses boutons au bout des sous-onglets, sans ligne à part.
    Sans fichier ouvert, ils restent au-dessus de l'aide.
U25 (2.4) FERMETURE REFUSABLE : un onglet qui a `peut_fermer` (onglet CAO de
    la page Modèle, GG11) est consulté avant sa fermeture par la croix ou au
    changement d'étude ; « Annuler » le garde ouvert. `peut_tout_fermer`
    consulte tous les onglets avant de quitter SimulHub (hub_gui) ;
    `fermer_tout` ferme ensuite sans redemander. Un onglet qui a
    `titre_change` voit le texte de son onglet suivi (« * » si modifié).
================================================================================
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QEventLoop, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QSplitter,
    QTabBar,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from bureau import hub_theme
from bureau.hub_etabli import ArbreEtabli, PanneauReglages
from coeur import hub_langue
from coeur.hub_actions import ErreurAction, ecrire_fichier_neuf

from coeur.hub_langue import marquer, tr

__version__ = "2.8"

# Textes en français marqués pour l'extracteur (LG8 de hub_langue) et
# traduits à l'affichage par tr() : un tr() ici tournerait à l'import, avant
# l'installation de la langue (G29 de hub_gui).
FILTRE_FICHIERS = marquer("Résultats VTKHDF (*.vtkhdf *.hdf)")
# U21 : extensions des modèles, ouverts dans la page Modèle (bureau/hub_gui_modele).
# (2.3) Les fichiers CAO aussi (chantier mailleur, lot M1) : la page Modèle
# les lit par Gmsh (bureau/hub_gui_geometrie). Même liste que
# mailleur.hub_lanceur.EXTENSIONS_CAO, recopiée pour ne pas importer mailleur/ ici.
EXTENSIONS_MODELE = (".rad", ".inp", ".step", ".stp", ".iges", ".igs", ".brep")
# Textes de la page des résultats (la page Modèle a les siens, U21).
TITRE_PAGE = marquer("Vue 3D")
BULLE_OUVRIR = marquer("Ouvrir un résultat .vtkhdf dans un nouveau sous-onglet.")
AIDE_VIDE = marquer("Aucun fichier ouvert. Depuis une étude : double-clic sur une animation "
                    "convertie (.vtkhdf), ou « Ouvrir un fichier… ».")
TITRE_DIALOGUE = marquer("Ouvrir un résultat 3D")
MESSAGE_MAUVAISE_PAGE = marquer("{fichier} est un modèle : il s'ouvre dans la page Modèle.")
MESSAGE_SANS_VTK = marquer(
    "La vue 3D a besoin de la bibliothèque VTK, qui n'est pas installée "
    "dans le Python de SimulHub ({erreur}).\n\n"
    "Lancez Installer_dependances.bat, puis relancez SimulHub."
)
# Libellés des coupes, dans l'ordre de la liste ; la clé est celle de hub_vue3d.
# P19 de hub_vue3d : vues proposées par le bouton « Vues ».
VUES = (("+x", marquer("Selon +X")), ("-x", marquer("Selon -X")), ("+y", marquer("Selon +Y")),
        ("-y", marquer("Selon -Y")), ("+z", marquer("Selon +Z")), ("-z", marquer("Selon -Z")),
        ("iso", marquer("Isométrique")))
# P18 : notations des étiquettes de la barre (libellé, code de hub_vue3d.NOTATIONS).
NOTATIONS = ((marquer("Automatique"), "auto"), (marquer("Scientifique"), "scientifique"),
             (marquer("Virgule fixe"), "decimale"))
COUPES = ((marquer("Aucune"), ""), (marquer("Plan normal à X"), "x"),
          (marquer("Plan normal à Y"), "y"), (marquer("Plan normal à Z"), "z"))


# =============================================================================
# Zone de rendu : le widget VTK, ou son remplaçant dans les tests
# =============================================================================

@dataclass
class ZoneRendu:
    """Ce dont l'onglet a besoin pour afficher : un widget, une fenêtre VTK,
    et deux gestes (rendre, fermer). Les tests en fournissent une sans
    OpenGL (voir fabrique_zone de PageVue3D)."""
    widget: QWidget
    fenetre: object                        # vtkRenderWindow
    rendre: Callable[[], None]
    fermer: Callable[[], None]


def zone_rendu_vtk() -> ZoneRendu:
    """Crée le vrai widget VTK dans Qt (U2 : import fait ici seulement).

    Raises:
        ImportError : VTK absent ; l'appelant affiche MESSAGE_SANS_VTK.
    """
    import vtkmodules.qt
    # PySide6 est déjà chargé, VTK le choisirait seul ; on le fixe pour qu'un
    # PyQt installé par ailleurs dans le même Python ne soit jamais pris.
    vtkmodules.qt.PyQtImpl = "PySide6"
    from vtkmodules.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
    import vtkmodules.vtkInteractionStyle  # noqa: F401  style trackball
    import vtkmodules.vtkRenderingOpenGL2  # noqa: F401  rendu OpenGL

    widget = QVTKRenderWindowInteractor()
    fenetre = widget.GetRenderWindow()
    interacteur = fenetre.GetInteractor()
    interacteur.GetInteractorStyle().SetCurrentStyleToTrackballCamera()
    widget.Initialize()

    def fermer() -> None:
        widget.Finalize()                  # U6 : contexte OpenGL libéré d'abord

    return ZoneRendu(widget=widget, fenetre=fenetre, rendre=fenetre.Render, fermer=fermer)


# =============================================================================
# Vidéo : Qt Multimedia, sans dépendance de plus (U12, U13)
# =============================================================================

class ErreurVideo(Exception):
    """Encodage impossible ou interrompu ; message pour l'utilisateur."""


def codecs_video() -> list:
    """Codecs MP4 que le poste annonce, par ordre de préférence (U13).

    H.264 d'abord, puis MPEG-4. Un codec annoncé peut ne pas fonctionner
    (cas de l'encodeur Media Foundation sous Windows) : EnregistreurVideo
    passe alors au suivant.

    Returns:
        liste non vide de codecs QMediaFormat.VideoCodec.

    Raises:
        ErreurVideo : Qt Multimedia absent ou aucun encodeur MP4.
    """
    try:
        from PySide6.QtMultimedia import QMediaFormat
    except ImportError as erreur:
        raise ErreurVideo(tr("Qt Multimedia indisponible ({erreur}).").format(erreur=erreur)) from erreur
    conteneur = QMediaFormat(QMediaFormat.FileFormat.MPEG4)
    disponibles = conteneur.supportedVideoCodecs(QMediaFormat.ConversionMode.Encode)
    codecs = [c for c in (QMediaFormat.VideoCodec.H264, QMediaFormat.VideoCodec.MPEG4)
              if c in disponibles]
    if not codecs:
        raise ErreurVideo(tr("Aucun encodeur vidéo MP4 disponible sur ce poste."))
    return codecs


def codec_video():
    """Codec préféré : H.264 si le poste l'annonce, sinon MPEG-4 (U13).

    Returns:
        (format de fichier, codec) de QMediaFormat.

    Raises:
        ErreurVideo : Qt Multimedia absent ou aucun encodeur MP4.
    """
    from PySide6.QtMultimedia import QMediaFormat
    return QMediaFormat.FileFormat.MPEG4, codecs_video()[0]


class EnregistreurVideo:
    """Encode des images numpy (hauteur, largeur, 3) en un fichier MP4.

    Usage :
        video = EnregistreurVideo(chemin_temporaire, largeur, hauteur, ips)
        for image in images: video.ajouter(image)
        video.terminer()            # attend que le fichier soit fermé
        contenu = video.chemin.read_bytes()   # peut différer de chemin_temporaire

    Le fichier est écrit par Qt lui-même : `chemin` doit donc être un
    emplacement temporaire (U12), jamais la destination finale.
    """

    DELAI_MS = 15000                       # attente maximale d'une étape de l'encodeur
    # U13 (1.4) : attente de la PREMIERE image avant de changer de codec. Un
    # encodeur qui marche la prend en quelques dizaines de millisecondes.
    DELAI_DEMARRAGE_MS = 5000

    def __init__(self, chemin: Path, largeur: int, hauteur: int, ips: int) -> None:
        if largeur <= 0 or hauteur <= 0 or largeur % 2 or hauteur % 2:
            raise ErreurVideo(tr("Taille d'image invalide pour une vidéo : {largeur} x {hauteur}.").format(largeur=largeur, hauteur=hauteur))
        if ips < 1:
            raise ErreurVideo(tr("La cadence doit valoir au moins 1 image par seconde."))
        # Fichier réellement écrit : `chemin`, ou une variante « _essai2 » après
        # un repli de codec (U13, 1.4). Le lire par video.chemin après terminer().
        self._chemin_demande = Path(chemin)
        self.chemin = self._chemin_demande
        self._essai = 0
        self.taille = (largeur, hauteur)
        self.ips = int(ips)
        self.nombre = 0
        self.erreur = ""
        # Codecs à essayer après celui en service (U13, 1.4).
        self._codecs_restants = list(codecs_video())
        self.codec = None
        self._demarrer(self._codecs_restants.pop(0))

    def _demarrer(self, codec) -> None:
        """Prépare la chaîne Qt (entrée d'images -> enregistreur) avec `codec`."""
        from PySide6.QtMultimedia import (
            QMediaCaptureSession, QMediaFormat, QMediaRecorder, QVideoFrameFormat,
            QVideoFrameInput,
        )
        largeur, hauteur = self.taille
        self.codec = codec
        self.erreur = ""
        self._essai += 1
        if self._essai > 1:
            # Nouveau nom : sous Windows, l'ancien fichier peut rester tenu un
            # moment par l'encodeur abandonné.
            demande = self._chemin_demande
            self.chemin = demande.with_name(f"{demande.stem}_essai{self._essai}{demande.suffix}")
        self._format = QVideoFrameFormat(QSize(largeur, hauteur),
                                         QVideoFrameFormat.PixelFormat.Format_RGBA8888)
        # U13 (1.3) : sans cadence sur le flux, Qt annonce « Invalid frameRate
        # 0 » à l'encodeur.
        self._format.setStreamFrameRate(float(self.ips))
        self._entree = QVideoFrameInput(self._format)
        self._session = QMediaCaptureSession()
        self._session.setVideoFrameInput(self._entree)
        self._enregistreur = QMediaRecorder()
        self._session.setRecorder(self._enregistreur)
        format_media = QMediaFormat(QMediaFormat.FileFormat.MPEG4)
        format_media.setVideoCodec(codec)
        self._enregistreur.setMediaFormat(format_media)
        self._enregistreur.setVideoFrameRate(self.ips)
        self._enregistreur.setVideoResolution(QSize(largeur, hauteur))
        self._enregistreur.setQuality(QMediaRecorder.Quality.VeryHighQuality)
        self._enregistreur.setOutputLocation(QUrl.fromLocalFile(str(self.chemin)))
        self._enregistreur.errorOccurred.connect(self._noter_erreur)
        self._Etat = QMediaRecorder.RecorderState
        self._enregistreur.record()

    def _abandonner(self) -> None:
        """Arrête l'enregistrement en cours sans erreur et efface son fichier.

        Le fichier est dans le dossier temporaire (U12) : l'effacer ne touche
        jamais une étude. S'il est encore tenu par l'encodeur, il reste : le
        dossier temporaire entier est supprimé à la fin de l'export.
        """
        try:
            self._enregistreur.errorOccurred.disconnect(self._noter_erreur)
        except (RuntimeError, TypeError):
            pass
        self._enregistreur.stop()
        limite = time.monotonic() + 2.0
        while (self._enregistreur.recorderState() != self._Etat.StoppedState
               and time.monotonic() < limite):
            QApplication.processEvents(QEventLoop.AllEvents, 50)
        self._session.setRecorder(None)
        self._session.setVideoFrameInput(None)
        try:
            self.chemin.unlink(missing_ok=True)
        except OSError:
            pass            # encore tenu par l'encodeur ; voir la docstring

    def _noter_erreur(self, _code, message: str) -> None:
        self.erreur = message or tr("erreur de l'encodeur")

    def _attendre(self, condition: Callable[[], bool],
                  relancer: Callable[[], None] | None = None,
                  delai_ms: int | None = None) -> None:
        """Fait tourner les événements Qt jusqu'à `condition`, ou délai dépassé.

        L'encodeur travaille dans ses propres fils et prévient le fil
        principal par des signaux : il faut donc laisser tourner la boucle
        d'événements pendant l'attente. `relancer`, s'il est donné, est
        appelé à chaque tour (environ toutes les 50 ms) : il sert à renvoyer
        une image sans dépendre du seul signal de l'encodeur (U13, 1.3).
        """
        limite = time.monotonic() + (delai_ms or self.DELAI_MS) / 1000
        while not condition() and not self.erreur and time.monotonic() < limite:
            QApplication.processEvents(QEventLoop.AllEvents, 50)
            if relancer is not None and not condition():
                relancer()
            if not condition():
                time.sleep(0.002)
        if self.erreur:
            raise ErreurVideo(tr("L'encodage vidéo a échoué : {erreur}").format(erreur=self.erreur))
        if not condition():
            raise ErreurVideo(tr("L'encodeur vidéo ne répond plus."))

    def ajouter(self, pixels) -> None:
        """Ajoute une image (numpy uint8, hauteur x largeur x 3, RGB)."""
        hauteur, largeur = pixels.shape[:2]
        image = QImage(pixels.tobytes(), largeur, hauteur, 3 * largeur, QImage.Format_RGB888)
        if (largeur, hauteur) != self.taille:
            # La fenêtre ne doit pas changer pendant l'export ; si elle l'a
            # fait, on ramène l'image à la taille de la vidéo plutôt qu'échouer.
            image = image.scaled(*self.taille, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        image = image.convertToFormat(QImage.Format_RGBA8888)
        from PySide6.QtMultimedia import QVideoFrame
        trame = QVideoFrame(image)
        debut = self.nombre * 1_000_000 // self.ips                     # microsecondes
        trame.setStartTime(debut)
        trame.setEndTime((self.nombre + 1) * 1_000_000 // self.ips)
        while True:
            # Première image et un autre codec en réserve : délai court, puis
            # repli sur le codec suivant (U13, 1.4). Ensuite, délai normal.
            premiere = self.nombre == 0 and bool(self._codecs_restants)
            try:
                self._envoyer(trame, self.DELAI_DEMARRAGE_MS if premiere else None)
                break
            except ErreurVideo:
                if not premiere:
                    raise
                self._abandonner()
                self._demarrer(self._codecs_restants.pop(0))
        self.nombre += 1

    def _envoyer(self, trame, delai_ms: int | None) -> None:
        """Confie une image à l'encodeur ; ErreurVideo s'il ne la prend pas."""
        envoyee = {"ok": self._entree.sendVideoFrame(trame)}
        if not envoyee["ok"]:
            # L'encodeur est plein ou pas encore prêt : on renvoie quand il le
            # signale, et aussi à chaque tour d'attente. Le signal seul ne
            # suffit pas : s'il part avant le connect() ci-dessous, il est
            # perdu et l'attente va jusqu'au délai (cas vu sous Windows).
            # La garde évite d'envoyer deux fois la même image.
            def renvoyer():
                if not envoyee["ok"]:
                    envoyee["ok"] = self._entree.sendVideoFrame(trame)
            self._entree.readyToSendVideoFrame.connect(renvoyer)
            try:
                self._attendre(lambda: envoyee["ok"], relancer=renvoyer, delai_ms=delai_ms)
            finally:
                self._entree.readyToSendVideoFrame.disconnect(renvoyer)
        if self.erreur:
            raise ErreurVideo(tr("L'encodage vidéo a échoué : {erreur}").format(erreur=self.erreur))

    def terminer(self) -> None:
        """Ferme le fichier et attend que Qt ait fini de l'écrire."""
        self._enregistreur.stop()
        self._attendre(lambda: self._enregistreur.recorderState() == self._Etat.StoppedState)


# =============================================================================
# Un onglet : un fichier .vtkhdf
# =============================================================================

def _nombre(texte: str) -> float | None:
    """« 1,5 » ou « 1.5e-3 » -> float ; vide ou illisible -> None."""
    try:
        return float((texte or "").strip().replace(",", "."))
    except ValueError:
        return None


class PanneauCourbes(QWidget):
    """Panneau des courbes de sonde, sous la vue (U17, U19) : à gauche la
    liste des courbes du graphe actif (une ligne chacune), à droite le
    graphe. Plusieurs graphes, en onglets. matplotlib n'est importé qu'à la
    première courbe."""

    ajout_demande = Signal()
    csv_demande = Signal()
    courbes_demande = Signal()       # U24 : « Page Courbes… »
    vide = Signal()                  # plus aucune courbe, un seul graphe : l'onglet cache le panneau
    change = Signal()                # courbes ou graphes modifiés (U23 : l'arbre suit)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.graphes: list[list[dict]] = [[]]
        self.actif = 0
        self.unite = ""
        self._figure = None
        self._toile = None
        self._trait = None
        self._temps: float | None = None
        self._couleurs: list[str] = []
        self._numero_graphe = 1

        rangee = QHBoxLayout(self)
        rangee.setContentsMargins(4, 0, 4, 4)
        gauche = QWidget()
        gauche.setMaximumWidth(320)
        colonne = QVBoxLayout(gauche)
        colonne.setContentsMargins(4, 4, 4, 0)
        entete = QHBoxLayout()
        titre = QLabel(tr("Courbes"))
        titre.setProperty("role", "titre_liste")
        entete.addWidget(titre)
        entete.addStretch(1)
        self.bouton_ajouter = QPushButton(tr("+ Sonde actuelle"))
        self.bouton_ajouter.setToolTip(tr("Ajoute au graphe actif la courbe du champ affiché à la "
                                          "sonde. La même courbe déjà présente est remplacée, pas doublée."))
        self.bouton_ajouter.clicked.connect(self.ajout_demande)
        entete.addWidget(self.bouton_ajouter)
        colonne.addLayout(entete)

        self.onglets = QTabBar()
        self.onglets.setTabsClosable(True)
        self.onglets.setExpanding(False)
        self.onglets.addTab(tr("Graphe {numero}").format(numero=1))
        self.onglets.addTab("+")
        self.onglets.setTabToolTip(1, tr("Nouveau graphe"))
        self._cacher_fermeture(1)
        self._cacher_fermeture(0)
        self.onglets.currentChanged.connect(self._onglet_choisi)
        self.onglets.tabCloseRequested.connect(self.fermer_graphe)
        colonne.addWidget(self.onglets)

        self.liste = QListWidget()
        self.liste.setToolTip(tr("Case : montrer ou cacher. Double-clic : renommer. "
                                 "Suppr : retirer la courbe."))
        self.liste.setSelectionMode(QListWidget.ExtendedSelection)
        self.liste.itemChanged.connect(self._ligne_modifiee)
        colonne.addWidget(self.liste, 1)

        boutons = QHBoxLayout()
        self.bouton_supprimer = QPushButton(tr("Retirer"))
        self.bouton_supprimer.setToolTip(tr("Retirer les courbes sélectionnées."))
        self.bouton_supprimer.clicked.connect(self.supprimer_selection)
        self.bouton_vider = QPushButton(tr("Vider"))
        self.bouton_vider.setToolTip(tr("Retirer toutes les courbes du graphe actif."))
        self.bouton_vider.clicked.connect(self.vider)
        self.bouton_csv = QPushButton(tr("CSV…"))
        hub_theme.poser_icone(self.bouton_csv, "exporter")
        self.bouton_csv.setToolTip(tr("Enregistrer les courbes du graphe actif en CSV, au format de "
                                      "l'assistant de courbes (qui peut ensuite les filtrer). "
                                      "N'écrase jamais un fichier."))
        self.bouton_csv.clicked.connect(self.csv_demande)
        self.bouton_page_courbes = QPushButton(tr("Page Courbes…"))
        hub_theme.poser_icone(self.bouton_page_courbes, "courbes")
        self.bouton_page_courbes.setToolTip(tr("Enregistrer ces courbes en CSV, puis les ouvrir dans "
                                               "la page Courbes pour les filtrer, les combiner ou "
                                               "les mettre en forme."))
        self.bouton_page_courbes.clicked.connect(self.courbes_demande)
        for bouton in (self.bouton_supprimer, self.bouton_vider, self.bouton_csv,
                       self.bouton_page_courbes):
            boutons.addWidget(bouton)
        colonne.addLayout(boutons)
        rangee.addWidget(gauche)

        self.zone_graphe = QVBoxLayout()
        self.zone_graphe.setContentsMargins(0, 0, 0, 0)
        rangee.addLayout(self.zone_graphe, 1)
        self._actualiser_boutons()

    # --- graphes (onglets) ---------------------------------------------------

    def _cacher_fermeture(self, index: int) -> None:
        for cote in (QTabBar.RightSide, QTabBar.LeftSide):
            bouton = self.onglets.tabButton(index, cote)
            if bouton is not None:
                bouton.resize(0, 0)
                bouton.hide()

    def _montrer_fermetures(self) -> None:
        """Croix sur chaque graphe s'il y en a plusieurs, jamais sur « + »."""
        plusieurs = len(self.graphes) > 1
        for index in range(len(self.graphes)):
            for cote in (QTabBar.RightSide, QTabBar.LeftSide):
                bouton = self.onglets.tabButton(index, cote)
                if bouton is not None:
                    bouton.setVisible(plusieurs)
                    if plusieurs:
                        bouton.resize(bouton.sizeHint())
        self._cacher_fermeture(len(self.graphes))

    @property
    def courbes(self) -> list[dict]:
        """Courbes du graphe actif."""
        return self.graphes[self.actif]

    def nouveau_graphe(self) -> int:
        """Ajoute un graphe vide et le rend actif ; rend son rang."""
        self._numero_graphe += 1
        self.graphes.append([])
        rang = len(self.graphes) - 1
        self.onglets.blockSignals(True)
        self.onglets.insertTab(rang, tr("Graphe {numero}").format(numero=self._numero_graphe))
        self.onglets.setCurrentIndex(rang)
        self.onglets.blockSignals(False)
        self.actif = rang
        self._montrer_fermetures()
        self._rafraichir()
        return rang

    def choisir_graphe(self, index: int) -> None:
        """Rend un graphe actif (clic sur sa ligne dans l'arbre, U23)."""
        if 0 <= index < len(self.graphes):
            self.onglets.setCurrentIndex(index)

    def titre_graphe(self, index: int) -> str:
        return self.onglets.tabText(index)

    def _onglet_choisi(self, index: int) -> None:
        if index == len(self.graphes):                        # l'onglet « + »
            self.nouveau_graphe()
            return
        if 0 <= index < len(self.graphes):
            self.actif = index
            self._rafraichir()

    def fermer_graphe(self, index: int) -> None:
        """Ferme un graphe et ses courbes (jamais le dernier, ni « + »)."""
        if len(self.graphes) <= 1 or not 0 <= index < len(self.graphes):
            return
        del self.graphes[index]
        self.onglets.blockSignals(True)
        self.onglets.removeTab(index)
        self.actif = min(self.actif if self.actif < index else max(0, self.actif - 1),
                         len(self.graphes) - 1)
        self.onglets.setCurrentIndex(self.actif)
        self.onglets.blockSignals(False)
        self._montrer_fermetures()
        self._rafraichir()

    # --- courbes --------------------------------------------------------------

    def _preparer(self) -> None:
        if self._figure is not None:
            return
        import os
        os.environ.setdefault("QT_API", "pyside6")        # même précaution que les courbes
        import matplotlib
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
        from matplotlib.figure import Figure
        from matplotlib.colors import to_hex
        # Couleurs du cycle en « #rrggbb » : le cycle peut contenir des tuples.
        self._couleurs = [to_hex(c) for c in
                          matplotlib.rcParams["axes.prop_cycle"].by_key().get("color", [])] or ["#1f77b4"]
        self._figure = Figure(figsize=(6, 2.2), layout="constrained")
        self._toile = FigureCanvasQTAgg(self._figure)
        self._toile.setMinimumHeight(200)
        self.zone_graphe.addWidget(self._toile)

    def _couleur_libre(self) -> str:
        """Première couleur du cycle que le graphe actif n'utilise pas."""
        prises = {c["couleur"] for c in self.courbes}
        return next((c for c in self._couleurs if c not in prises),
                    self._couleurs[len(self.courbes) % len(self._couleurs)])

    def ajouter(self, courbe: dict, unite: str = "") -> dict:
        """Ajoute une courbe {"x", "y", "libelle", "legende", "cle"} au graphe
        actif (U19). Une courbe de même clé (même point, champ, composante)
        est REMPLACÉE, en gardant son nom, sa couleur et sa visibilité.

        Raises:
            ImportError : matplotlib absent.
        """
        self._preparer()
        self.unite = unite or ""
        cle = courbe.get("cle") or courbe["libelle"]
        for existante in self.courbes:
            if existante["cle"] == cle:
                existante.update(x=courbe["x"], y=courbe["y"], libelle=courbe["libelle"])
                self._rafraichir()
                return existante
        ligne = {"x": courbe["x"], "y": courbe["y"], "libelle": courbe["libelle"],
                 "nom": courbe.get("legende") or courbe["libelle"], "cle": cle,
                 "couleur": self._couleur_libre(), "visible": True}
        self.courbes.append(ligne)
        self._rafraichir()
        return ligne

    def supprimer_selection(self) -> None:
        rangs = sorted({self.liste.row(e) for e in self.liste.selectedItems()}, reverse=True)
        for rang in rangs:
            del self.courbes[rang]
        self._rafraichir()

    def vider(self) -> None:
        """Retire les courbes du graphe actif."""
        self.courbes.clear()
        self._rafraichir()

    def keyPressEvent(self, evenement) -> None:  # noqa: N802 (nom imposé par Qt)
        if evenement.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.supprimer_selection()
            return
        super().keyPressEvent(evenement)

    def _ligne_modifiee(self, element: QListWidgetItem) -> None:
        rang = self.liste.row(element)
        if not 0 <= rang < len(self.courbes):
            return
        courbe = self.courbes[rang]
        courbe["visible"] = element.checkState() == Qt.Checked
        courbe["nom"] = element.text().strip() or courbe["libelle"]
        self._dessiner()

    def marquer_temps(self, temps: float) -> None:
        """Trait vertical au temps affiché (U17)."""
        self._temps = temps
        if self._trait is not None:
            self._trait.set_xdata([temps, temps])
            self._toile.draw_idle()

    def a_des_courbes(self) -> bool:
        return any(self.graphes)

    # --- affichage ------------------------------------------------------------

    def _actualiser_boutons(self) -> None:
        avec = bool(self.courbes)
        self.bouton_supprimer.setEnabled(avec)
        self.bouton_vider.setEnabled(avec)
        self.bouton_csv.setEnabled(avec)
        self.bouton_page_courbes.setEnabled(avec)

    def _rafraichir(self) -> None:
        """Refait la liste du graphe actif, puis le dessin."""
        from PySide6.QtGui import QColor, QIcon, QPixmap
        self.liste.blockSignals(True)
        self.liste.clear()
        for courbe in self.courbes:
            element = QListWidgetItem(courbe["nom"])
            element.setFlags(element.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsEditable)
            element.setCheckState(Qt.Checked if courbe["visible"] else Qt.Unchecked)
            element.setToolTip(courbe["libelle"])
            # Couleur de la courbe (une donnée du graphe, pas du thème : G25).
            pastille = QPixmap(14, 4)
            pastille.fill(QColor(courbe["couleur"]))
            element.setIcon(QIcon(pastille))
            self.liste.addItem(element)
        self.liste.blockSignals(False)
        self._actualiser_boutons()
        self._dessiner()
        self.change.emit()
        if not self.a_des_courbes() and len(self.graphes) == 1:
            self.vide.emit()

    def _dessiner(self) -> None:
        if self._figure is None:
            return
        self._figure.clear()
        axe = self._figure.add_subplot(111)
        visibles = [c for c in self.courbes if c["visible"]]
        for courbe in visibles:
            axe.plot(courbe["x"], courbe["y"], marker=".", markersize=4, linewidth=1.2,
                     color=courbe["couleur"], label=courbe["nom"])
        # Petites polices : le graphe est bas (un tiers de la hauteur).
        axe.tick_params(labelsize=8)
        axe.set_xlabel(tr("Temps") + (f" ({self.unite})" if self.unite else ""), fontsize=9)
        axe.grid(True, alpha=0.3)
        if visibles:
            axe.legend(fontsize=7, loc="best", framealpha=0.8)
        self._trait = axe.axvline(self._temps if self._temps is not None else 0.0,
                                  linestyle="--", linewidth=1, color="0.5")
        self._toile.draw_idle()


class OngletVue3D(QWidget):
    """Vue 3D d'un fichier, avec ses pièces et ses réglages.

    Raises (constructeur):
        ImportError : VTK ou vue3d indisponible (U2).
        hub_vue3d.ErreurVue3D : fichier absent ou illisible.
    """

    vers_courbes = Signal(object)          # U24 : CSV écrit, à ouvrir dans la page Courbes
    FACTEUR_PNG = 2                        # capture deux fois plus fine que l'écran
    IPS_DEFAUT = 5
    SEUIL_CLIC_PX = 3                      # U14 : au-delà, c'est un glissé

    def __init__(self, chemin: Path, fabrique_zone: Callable[[], ZoneRendu] = zone_rendu_vtk,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        from vue3d import hub_vue3d        # U2 : seulement à l'ouverture
        self._ErreurVue3D = hub_vue3d.ErreurVue3D
        self.chemin = Path(chemin)
        self.zone = fabrique_zone()
        self.vue = hub_vue3d.Vue3D(fenetre=self.zone.fenetre, incrustations=True)
        debut = time.perf_counter()
        try:
            self.vue.ouvrir(self.chemin)
        except Exception:
            self.vue.fermer_repere()
            self.zone.fermer()
            raise  # L'erreur de lecture remonte à la page.
        self.duree_lecture = time.perf_counter() - debut
        self.duree_affichage = 0.0
        self.minuterie = QTimer(self)                                   # U10
        self.minuterie.timeout.connect(self._tic)
        self._appui: tuple[int, int] | None = None                      # U14
        self._construire()
        self._remplir()
        self._proposer_temps()
        self._brancher_clic()
        self.actualiser(recadrer=True)

    # --- construction --------------------------------------------------------

    def _construire(self) -> None:
        """Agencement validé par Louis le 2026-12-17 (U20) :

            +--------------------------------------------------------------+
            | barre : champ, composante, déformée, sonde au clic, vues     |
            +--------+------------------------------------+----------------+
            | arbre  |  vue 3D                            | Affichage |    |
            |        +------------------------------------+ Sonde     |    |
            |        |  lecteur : |< > >|  pas  temps      | Export    |    |
            |        +------------------------------------+                |
            |        |  courbes (liste | graphe)          |                |
            +--------+------------------------------------+----------------+
        """
        colonne_principale = QVBoxLayout(self)
        colonne_principale.setContentsMargins(0, 0, 0, 0)
        colonne_principale.setSpacing(0)

        # --- 1. BARRE D'OUTILS : ce qu'on change tout le temps -------------------
        barre = QWidget()
        barre.setProperty("role", "barre_outils")
        ligne = QHBoxLayout(barre)
        ligne.setContentsMargins(8, 4, 8, 4)
        ligne.addWidget(QLabel(tr("Champ")))
        self.choix_champ = QComboBox()
        self.choix_champ.setMinimumContentsLength(22)
        self.choix_champ.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.choix_champ.setToolTip(tr("Champ affiché en couleur. Seul ce champ est lu "
                                       "dans le fichier (plus rapide sur un gros calcul)."))
        self.choix_champ.currentIndexChanged.connect(self._champ_choisi)
        ligne.addWidget(self.choix_champ)
        ligne.addWidget(QLabel(tr("Composante")))
        self.choix_composante = QComboBox()
        self.choix_composante.setMinimumContentsLength(12)
        self.choix_composante.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.choix_composante.setToolTip(tr("Grandeur tirée d'un vecteur ou d'un tenseur : norme, "
                                            "composante, Von Mises, contraintes principales…"))
        self.choix_composante.currentIndexChanged.connect(self._composante_choisie)
        ligne.addWidget(self.choix_composante)
        ligne.addWidget(QLabel(tr("Déformée x")))
        self.saisie_deformee = QDoubleSpinBox()
        self.saisie_deformee.setRange(0.0, 10000.0)
        self.saisie_deformee.setDecimals(2)
        self.saisie_deformee.setValue(1.0)
        self.saisie_deformee.setKeyboardTracking(False)
        self.saisie_deformee.setToolTip(tr("Amplification de la déformée : 1 = telle que calculée, "
                                           "0 = géométrie initiale, 10 = déplacements x 10. "
                                           "Demande le champ Displacement."))
        self.saisie_deformee.valueChanged.connect(self._deformee_reglee)
        ligne.addWidget(self.saisie_deformee)
        ligne.addStretch(1)
        self.case_sonde = QPushButton(tr("Sonde au clic"))
        self.case_sonde.setCheckable(True)
        self.case_sonde.setToolTip(tr("Enfoncé : un clic sans glisser sur le modèle pose la sonde ; "
                                      "elle suit l'élément d'un pas à l'autre. Glisser fait toujours tourner."))
        ligne.addWidget(self.case_sonde)
        bouton_recadrer = QPushButton(tr("Recadrer"))
        hub_theme.poser_icone(bouton_recadrer, "agrandir")
        bouton_recadrer.setToolTip(tr("Remettre tout le modèle dans la vue."))
        bouton_recadrer.clicked.connect(lambda: self.actualiser(recadrer=True))
        ligne.addWidget(bouton_recadrer)
        self.bouton_vues = QToolButton()
        self.bouton_vues.setText(tr("Vues"))
        self.bouton_vues.setToolTip(tr("Regarder le modèle selon un axe (P19 de hub_vue3d)."))
        self.bouton_vues.setPopupMode(QToolButton.InstantPopup)
        menu = QMenu(self.bouton_vues)
        for direction, libelle in VUES:
            menu.addAction(tr(libelle), lambda d=direction: self.orienter(d))  # LG8-ok
        self.bouton_vues.setMenu(menu)
        ligne.addWidget(self.bouton_vues)
        colonne_principale.addWidget(barre)

        separateur = QSplitter(Qt.Horizontal)
        colonne_principale.addWidget(separateur, 1)

        # --- ARBRE DU RÉSULTAT (gauche, U23) -----------------------------------------
        gauche = QWidget()
        colonne = QVBoxLayout(gauche)
        colonne.setContentsMargins(8, 8, 4, 8)
        titre = QLabel(tr("Résultat").upper())
        titre.setProperty("role", "surtitre")
        colonne.addWidget(titre)
        self.arbre = ArbreEtabli()
        self.arbre.setToolTip(tr("Pièces : décochez pour masquer, clic droit pour isoler. "
                                 "Sonde, graphe ou coupe : un clic montre son réglage."))
        for cle, libelle in (("pieces", tr("Pièces")), ("sondes", tr("Sondes")),
                             ("courbes", tr("Courbes")), ("coupes", tr("Coupes"))):
            self.arbre.ajouter_groupe(cle, libelle)
        self.arbre.itemChanged.connect(self._ligne_cochee)
        self.arbre.itemClicked.connect(self._ligne_choisie)
        self.arbre.setContextMenuPolicy(Qt.CustomContextMenu)
        self.arbre.customContextMenuRequested.connect(self._menu_arbre)
        colonne.addWidget(self.arbre, 1)
        separateur.addWidget(gauche)

        # --- CENTRE : vue, 2. lecteur, 3. courbes -------------------------------------
        centre = QSplitter(Qt.Vertical)
        haut = QWidget()
        colonne_vue = QVBoxLayout(haut)
        colonne_vue.setContentsMargins(0, 0, 0, 0)
        colonne_vue.setSpacing(0)
        colonne_vue.addWidget(self.zone.widget, 1)
        lecteur = QWidget()
        lecteur.setProperty("role", "barre_outils")
        ligne = QHBoxLayout(lecteur)
        ligne.setContentsMargins(8, 3, 8, 3)
        bouton_debut = QToolButton()
        bouton_debut.setText("|<")
        bouton_debut.setToolTip(tr("Premier pas."))
        bouton_debut.clicked.connect(lambda: self.aller_au_pas(0))
        ligne.addWidget(bouton_debut)
        self.bouton_lire = QPushButton(tr("Lire"))
        hub_theme.poser_icone(self.bouton_lire, "lancer")
        self.bouton_lire.setToolTip(tr("Lire tous les pas à la suite ; recliquer pour arrêter."))
        self.bouton_lire.setCheckable(True)
        self.bouton_lire.toggled.connect(self._lecture_choisie)
        ligne.addWidget(self.bouton_lire)
        bouton_fin = QToolButton()
        bouton_fin.setText(">|")
        bouton_fin.setToolTip(tr("Dernier pas."))
        bouton_fin.clicked.connect(lambda: self.aller_au_pas(self.dernier_pas()))
        ligne.addWidget(bouton_fin)
        self.curseur_pas = QSlider(Qt.Horizontal)
        self.curseur_pas.setTracking(False)                         # U7
        self.curseur_pas.setToolTip(tr("Pas de temps. Le pas n'est lu qu'au relâchement."))
        self.curseur_pas.valueChanged.connect(self._pas_choisi)
        ligne.addWidget(self.curseur_pas, 1)
        self.saisie_pas = QSpinBox()
        self.saisie_pas.setToolTip(tr("Numéro du pas de temps (à partir de 0)."))
        self.saisie_pas.setKeyboardTracking(False)                  # U7, au clavier
        self.saisie_pas.valueChanged.connect(self._pas_choisi)
        ligne.addWidget(self.saisie_pas)
        self.etiquette_temps = QLabel()
        self.etiquette_temps.setProperty("role", "secondaire")
        ligne.addWidget(self.etiquette_temps)
        self.saisie_ips = QSpinBox()
        self.saisie_ips.setRange(1, 60)
        self.saisie_ips.setValue(self.IPS_DEFAUT)
        self.saisie_ips.setSuffix(tr(" images/s"))
        self.saisie_ips.setToolTip(tr("Cadence de l'animation et de la vidéo. À l'écran, un "
                                      "gros calcul peut aller moins vite ; la vidéo, non."))
        self.saisie_ips.valueChanged.connect(self._cadence_choisie)
        ligne.addWidget(self.saisie_ips)
        self.case_boucle = QCheckBox(tr("En boucle"))
        self.case_boucle.setToolTip(tr("Reprendre au premier pas après le dernier."))
        ligne.addWidget(self.case_boucle)
        colonne_vue.addWidget(lecteur)
        centre.addWidget(haut)
        self.graphe = PanneauCourbes()
        self.graphe.csv_demande.connect(self.exporter_courbes_csv)
        self.graphe.courbes_demande.connect(self.envoyer_vers_courbes)
        self.graphe.ajout_demande.connect(self.tracer_courbe_sonde)
        self.graphe.vide.connect(self.graphe.hide)
        self.graphe.change.connect(self._actualiser_arbre)
        self.graphe.hide()
        centre.addWidget(self.graphe)
        centre.setStretchFactor(0, 3)
        centre.setStretchFactor(1, 1)
        self.separateur_centre = centre
        separateur.addWidget(centre)

        # --- 4. RÉGLAGES EN TROIS ONGLETS (droite) -------------------------------------
        # U23 : chaque bloc est une section repliable (bureau/hub_etabli).
        self.onglets_reglages = PanneauReglages()
        reglages = self.onglets_reglages

        # Affichage
        self.onglet_affichage = affichage = reglages.onglet(tr("Affichage"))
        formulaire = reglages.section(affichage, "echelle", tr("Échelle de couleur"))
        self.etiquette_plage = QLabel()
        self.etiquette_plage.setProperty("role", "secondaire")
        formulaire.addRow(tr("Plage"), self.etiquette_plage)
        self.case_plage = QCheckBox(tr("Échelle figée"))
        self.case_plage.setToolTip(tr("Garde la même échelle de couleur à tous les pas "
                                      "(indispensable pour comparer des images ou une vidéo)."))
        self.case_plage.toggled.connect(self._plage_choisie)
        formulaire.addRow("", self.case_plage)
        self.saisie_min, self.saisie_max = QLineEdit(), QLineEdit()
        for saisie, aide in ((self.saisie_min, tr("Valeur du bas de l'échelle figée.")),
                             (self.saisie_max, tr("Valeur du haut de l'échelle figée."))):
            saisie.setToolTip(aide)
            saisie.editingFinished.connect(self._plage_choisie)
        ligne_plage = QHBoxLayout()
        ligne_plage.addWidget(self.saisie_min)
        ligne_plage.addWidget(QLabel(tr("à")))
        ligne_plage.addWidget(self.saisie_max)
        formulaire.addRow(tr("De"), ligne_plage)
        self.choix_palette = QComboBox()
        self.choix_palette.setToolTip(tr("Couleurs de l'échelle. « Froid-chaud » convient aux "
                                         "grandeurs signées (pression, composantes)."))
        formulaire.addRow(tr("Palette"), self.choix_palette)
        self.saisie_bandes = QSpinBox()
        self.saisie_bandes.setRange(0, 64)
        self.saisie_bandes.setSpecialValueText(tr("continu"))
        self.saisie_bandes.setToolTip(tr("Nombre de bandes de couleur (0 = dégradé continu). "
                                         "Les étiquettes tombent sur les limites des bandes."))
        formulaire.addRow(tr("Bandes"), self.saisie_bandes)
        self.case_inverser_palette = QCheckBox(tr("Inverser la palette"))
        self.case_gris_hors_plage = QCheckBox(tr("Gris hors de la plage"))
        self.case_gris_hors_plage.setToolTip(tr("Avec une échelle figée : ce qui la dépasse "
                                                "(au-dessus ou au-dessous) est gris."))
        self.case_log = QCheckBox(tr("Échelle logarithmique"))
        self.case_log.setToolTip(tr("Seulement si le bas de la plage est strictement positif."))
        for case in (self.case_inverser_palette, self.case_gris_hors_plage, self.case_log):
            formulaire.addRow("", case)
        self.saisie_etiquettes = QSpinBox()
        self.saisie_etiquettes.setRange(2, 20)
        self.saisie_etiquettes.setToolTip(tr("Nombre d'étiquettes de la barre (sans bandes)."))
        formulaire.addRow(tr("Étiquettes"), self.saisie_etiquettes)
        self.choix_notation = QComboBox()
        for libelle, code in NOTATIONS:
            self.choix_notation.addItem(tr(libelle), code)  # LG8-ok
        self.saisie_chiffres = QSpinBox()
        self.saisie_chiffres.setRange(1, 8)
        self.saisie_chiffres.setToolTip(tr("Chiffres significatifs (auto) ou après la virgule."))
        ligne_format = QHBoxLayout()
        ligne_format.addWidget(self.choix_notation, 1)
        ligne_format.addWidget(self.saisie_chiffres)
        formulaire.addRow(tr("Format"), ligne_format)
        self.message_couleurs = QLabel()
        self.message_couleurs.setProperty("role", "erreur")
        self.message_couleurs.setWordWrap(True)
        self.message_couleurs.hide()
        formulaire.addRow("", self.message_couleurs)

        formulaire = reglages.section(affichage, "coupe", tr("Coupe"))
        self.choix_coupe = QComboBox()
        for libelle, cle in COUPES:
            self.choix_coupe.addItem(tr(libelle), cle)  # LG8-ok
        self.choix_coupe.setToolTip(tr("Coupe le modèle par un plan normal à un axe."))
        self.choix_coupe.currentIndexChanged.connect(self._coupe_choisie)
        formulaire.addRow(tr("Plan"), self.choix_coupe)
        self.curseur_coupe = QSlider(Qt.Horizontal)
        self.curseur_coupe.setRange(0, 100)
        self.curseur_coupe.setValue(round(self.vue.position_coupe * 100))
        self.curseur_coupe.setTracking(False)
        self.curseur_coupe.setToolTip(tr("Position du plan, en % de l'étendue du modèle."))
        self.curseur_coupe.valueChanged.connect(self._coupe_choisie)
        formulaire.addRow(tr("Position"), self.curseur_coupe)
        self.case_inverser = QCheckBox(tr("Garder l'autre côté"))
        self.case_inverser.setToolTip(tr("Inverse le côté du modèle conservé par la coupe."))
        self.case_inverser.toggled.connect(self._coupe_choisie)
        formulaire.addRow("", self.case_inverser)

        formulaire = reglages.section(affichage, "elements", tr("Éléments"))
        self.case_erodes = QCheckBox(tr("Masquer les éléments érodés"))
        self.case_erodes.setToolTip(tr("Masque les éléments dont Erosion_status vaut 0 "
                                       "(pièces SPH jamais filtrées)."))
        self.case_erodes.setChecked(self.vue.eroder)
        self.case_erodes.toggled.connect(self._erodes_choisis)
        formulaire.addRow("", self.case_erodes)

        formulaire = reglages.section(affichage, "extremes", tr("Min / max"))
        self.case_extremes = QCheckBox(tr("Repérer le min et le max"))
        self.case_extremes.setToolTip(tr("Étiquettes sur l'élément (ou le nœud) du minimum et du "
                                         "maximum, cherchés dans tout le volume, pas seulement en peau."))
        self.case_extremes.toggled.connect(self._extremes_choisis)
        formulaire.addRow("", self.case_extremes)
        self.etiquette_extremes = QLabel()
        self.etiquette_extremes.setProperty("role", "secondaire")
        self.etiquette_extremes.setWordWrap(True)
        self.etiquette_extremes.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.etiquette_extremes.setToolTip(tr("Min et max par pièce visible, au pas affiché, sur tout "
                                              "le volume (la barre d'échelle ne voit que la peau)."))
        formulaire.addRow(self.etiquette_extremes)

        formulaire = reglages.section(affichage, "incrustations", tr("Incrustations"))
        self.case_incrustations = QCheckBox(tr("Titre, temps et barre d'échelle"))
        self.case_incrustations.setToolTip(tr("Textes et barre d'échelle dans la vue ; ils "
                                              "figurent aussi sur les captures et les vidéos."))
        self.case_incrustations.setChecked(True)
        self.case_incrustations.toggled.connect(self._incrustations_choisies)
        formulaire.addRow("", self.case_incrustations)
        self.saisie_titre = QLineEdit(self.vue.titre)
        self.saisie_titre.setToolTip(tr("Titre écrit en haut à gauche de la vue."))
        self.saisie_titre.editingFinished.connect(self._titre_choisi)
        formulaire.addRow(tr("Titre"), self.saisie_titre)

        formulaire = reglages.section(affichage, "temps", tr("Temps affiché"), repliee=True)
        self.saisie_origine = QLineEdit("0")
        self.saisie_origine.setToolTip(tr("Origine du temps affiché, dans l'unité du modèle "
                                          "(par exemple l'instant de l'impact)."))
        self.saisie_echelle = QLineEdit("1")
        self.saisie_echelle.setToolTip(tr("Facteur du temps affiché (1000 : secondes vers "
                                          "millisecondes). Ne change que l'affichage."))
        self.saisie_unite = QLineEdit()
        self.saisie_unite.setPlaceholderText(tr("ex. ms"))
        self.saisie_unite.setToolTip(tr("Unité écrite après le temps affiché."))
        for saisie in (self.saisie_origine, self.saisie_echelle, self.saisie_unite):
            saisie.editingFinished.connect(self._temps_regle)
        formulaire.addRow(tr("Origine"), self.saisie_origine)
        formulaire.addRow(tr("Échelle"), self.saisie_echelle)
        formulaire.addRow(tr("Unité"), self.saisie_unite)
        self.message_temps = QLabel()
        self.message_temps.setProperty("role", "erreur")
        self.message_temps.setWordWrap(True)
        self.message_temps.hide()
        formulaire.addRow("", self.message_temps)
        self.source_temps = QLabel()                                    # U27
        self.source_temps.setProperty("role", "secondaire")
        self.source_temps.setWordWrap(True)
        self.source_temps.hide()
        formulaire.addRow(self.source_temps)

        # Sonde
        self.onglet_sonde = reglages.onglet(tr("Sonde"))
        formulaire = reglages.section(self.onglet_sonde, "sonde", tr("Sonde"))
        aide = QLabel(tr("Enfoncez « Sonde au clic » dans la barre du haut, puis cliquez sur "
                         "le modèle sans glisser."))
        aide.setWordWrap(True)
        aide.setProperty("role", "secondaire")
        formulaire.addRow(aide)
        self.etiquette_sonde = QLabel(tr("Aucune sonde."))
        self.etiquette_sonde.setWordWrap(True)
        self.etiquette_sonde.setTextInteractionFlags(Qt.TextSelectableByMouse)
        formulaire.addRow(self.etiquette_sonde)
        self.bouton_courbe = QPushButton(tr("Courbe de la sonde"))
        hub_theme.poser_icone(self.bouton_courbe, "courbes")
        self.bouton_courbe.setToolTip(tr("Trace le champ affiché à la sonde sur tous les pas, dans "
                                         "le graphe actif sous la vue."))
        self.bouton_courbe.clicked.connect(self.tracer_courbe_sonde)
        formulaire.addRow(self.bouton_courbe)
        self.bouton_tous_champs = QPushButton(tr("Tous les champs ici…"))
        self.bouton_tous_champs.setToolTip(tr("Relit le pas complet pour donner la valeur de tous "
                                              "les champs à la sonde (plusieurs secondes sur un gros calcul)."))
        self.bouton_tous_champs.clicked.connect(self.montrer_tous_champs)
        formulaire.addRow(self.bouton_tous_champs)
        self.bouton_effacer_sonde = QPushButton(tr("Retirer la sonde"))
        self.bouton_effacer_sonde.setToolTip(tr("Retirer la sonde de la vue (les courbes restent)."))
        self.bouton_effacer_sonde.clicked.connect(self.effacer_sonde)
        formulaire.addRow(self.bouton_effacer_sonde)
        self.message_analyse = QLabel()
        self.message_analyse.setProperty("role", "erreur")
        self.message_analyse.setWordWrap(True)
        self.message_analyse.hide()
        formulaire.addRow(self.message_analyse)

        # Export
        export = reglages.onglet(tr("Export"))
        formulaire = reglages.section(export, "images", tr("Image et vidéo"))
        bouton_png = QPushButton(tr("Capture PNG…"))
        hub_theme.poser_icone(bouton_png, "exporter")
        bouton_png.setToolTip(tr("Enregistrer la vue en PNG, {FACTEUR_PNG} fois plus fine "
                                 "que l'écran. N'écrase jamais un fichier existant.").format(FACTEUR_PNG=self.FACTEUR_PNG))
        bouton_png.clicked.connect(self.exporter_png)
        formulaire.addRow(bouton_png)
        bouton_video = QPushButton(tr("Vidéo MP4…"))
        hub_theme.poser_icone(bouton_video, "exporter")
        bouton_video.setToolTip(tr("Enregistrer tous les pas en vidéo MP4, à la cadence choisie, "
                                   "image par image. N'écrase jamais un fichier existant."))
        bouton_video.clicked.connect(self.exporter_video)
        formulaire.addRow(bouton_video)
        formulaire = reglages.section(export, "mesure", tr("Mesure"))
        self.etiquette_mesure = QLabel()
        self.etiquette_mesure.setProperty("role", "secondaire")
        self.etiquette_mesure.setWordWrap(True)
        self.etiquette_mesure.setToolTip(tr("Durées du dernier changement (U8) : utiles pour "
                                            "juger la vitesse sur un gros calcul."))
        formulaire.addRow(tr("Mesure"), self.etiquette_mesure)

        self.onglets_reglages.setMinimumWidth(300)
        separateur.addWidget(self.onglets_reglages)
        separateur.setStretchFactor(0, 0)
        separateur.setStretchFactor(1, 1)
        separateur.setStretchFactor(2, 0)
        separateur.setSizes([250, 730, 320])     # U23 : l'arbre montre les noms entiers
        self._plage_activee(False)
        self._remplir_couleurs()

    def _remplir_couleurs(self) -> None:
        """Réglages de l'échelle de couleur d'après la vue (P18), puis branchés."""
        from vue3d import hub_vue3d
        for code, (libelle, _points) in hub_vue3d.PALETTES.items():
            self.choix_palette.addItem(tr(libelle), code)  # LG8-ok
        self.choix_palette.setCurrentIndex(self.choix_palette.findData(self.vue.palette))
        self.saisie_bandes.setValue(self.vue.bandes)
        self.case_inverser_palette.setChecked(self.vue.inverser_palette)
        self.case_gris_hors_plage.setChecked(self.vue.gris_hors_plage)
        self.case_log.setChecked(self.vue.echelle_log)
        self.saisie_etiquettes.setValue(self.vue.nombre_etiquettes)
        self.choix_notation.setCurrentIndex(self.choix_notation.findData(self.vue.notation))
        self.saisie_chiffres.setValue(self.vue.chiffres)
        self.choix_palette.currentIndexChanged.connect(self._couleurs_choisies)
        self.saisie_bandes.valueChanged.connect(self._couleurs_choisies)
        for case in (self.case_inverser_palette, self.case_gris_hors_plage, self.case_log):
            case.toggled.connect(self._couleurs_choisies)
        self.saisie_etiquettes.valueChanged.connect(self._couleurs_choisies)
        self.choix_notation.currentIndexChanged.connect(self._couleurs_choisies)
        self.saisie_chiffres.valueChanged.connect(self._couleurs_choisies)

    def _couleurs_choisies(self, *_arguments) -> None:
        """Échelle de couleur (P18) : ne relit rien, ne recalcule pas les pièces."""
        self.vue.regler_couleurs(palette=self.choix_palette.currentData(),
                                 bandes=self.saisie_bandes.value(),
                                 inverser=self.case_inverser_palette.isChecked(),
                                 gris_hors_plage=self.case_gris_hors_plage.isChecked(),
                                 log=self.case_log.isChecked())
        self.vue.regler_etiquettes(nombre=self.saisie_etiquettes.value(),
                                   notation=self.choix_notation.currentData(),
                                   chiffres=self.saisie_chiffres.value())
        self.saisie_etiquettes.setEnabled(not 0 < self.saisie_bandes.value() <= 20)
        self.zone.rendre()
        self._etiquettes()

    def orienter(self, direction: str) -> None:
        """Vue selon un axe (P19)."""
        self.vue.orienter(direction)
        self.zone.rendre()

    def _menu_arbre(self, position) -> None:
        """Clic droit dans l'arbre (U23) : isoler une pièce, tout montrer,
        retirer la sonde, supprimer la coupe."""
        element = self.arbre.itemAt(position)
        groupe, cle = ArbreEtabli.cle_de(element)
        menu = QMenu(self)
        if groupe == "pieces" and cle is not None:
            menu.addAction(tr("Isoler « {piece} »").format(piece=cle),
                           lambda: self.isoler_piece(cle))
        if groupe in (None, "pieces"):
            menu.addAction(tr("Tout montrer"), lambda: self.isoler_piece(None))
        if groupe == "sondes" and cle is not None:
            menu.addAction(tr("Retirer la sonde"), self.effacer_sonde)
        if groupe == "coupes" and cle is not None:
            menu.addAction(tr("Supprimer la coupe"), lambda: self.choix_coupe.setCurrentIndex(0))
        if not menu.isEmpty():
            menu.exec(self.arbre.viewport().mapToGlobal(position))

    def isoler_piece(self, nom: str | None) -> None:
        """Ne montre que la pièce `nom` ; None montre tout."""
        self.arbre.blockSignals(True)
        for element in self.arbre.lignes("pieces"):
            piece = ArbreEtabli.cle_de(element)[1]
            visible = nom is None or piece == nom
            element.setCheckState(0, Qt.Checked if visible else Qt.Unchecked)
            self.vue.montrer_piece(piece, visible)
        self.arbre.blockSignals(False)
        self.actualiser()

    def lignes_pieces(self) -> list:
        """Lignes des pièces dans l'arbre (U23), dans l'ordre du fichier."""
        return self.arbre.lignes("pieces")

    def _ligne_cochee(self, element, _colonne: int = 0) -> None:
        groupe, cle = ArbreEtabli.cle_de(element)
        if groupe == "pieces" and cle is not None:
            self.vue.montrer_piece(cle, element.checkState(0) == Qt.Checked)
            self.actualiser()

    def _ligne_choisie(self, element, _colonne: int = 0) -> None:
        """Un clic sur une sonde, un graphe ou une coupe montre son réglage."""
        groupe, cle = ArbreEtabli.cle_de(element)
        if cle is None:
            return
        if groupe == "sondes":
            self.onglets_reglages.montrer_section(self.onglet_sonde, "sonde")
        elif groupe == "courbes":
            self.graphe.show()
            self.graphe.choisir_graphe(cle)
        elif groupe == "coupes":
            self.onglets_reglages.montrer_section(self.onglet_affichage, "coupe")

    def _actualiser_arbre(self) -> None:
        """Sondes, graphes et coupe dans l'arbre, d'après la vue (U23)."""
        if not hasattr(self, "arbre"):
            return
        self.arbre.blockSignals(True)
        self.arbre.vider_groupe("sondes")
        sonde = self.vue.sonde
        if sonde is not None:
            self.arbre.ajouter_ligne(
                "sondes", tr("élément {element} · {piece}").format(
                    element=sonde["element"], piece=sonde["piece"]), 0,
                aide=tr("Sonde posée au clic ; elle suit l'élément d'un pas à l'autre."))
        self.arbre.vider_groupe("courbes")
        graphes = self.graphe.graphes
        if self.graphe.a_des_courbes():
            for rang, courbes in enumerate(graphes):
                self.arbre.ajouter_ligne(
                    "courbes", tr("{graphe} · {n} courbe(s)").format(
                        graphe=self.graphe.titre_graphe(rang), n=len(courbes)), rang)
        self.arbre.vider_groupe("coupes")
        if self.vue.axe_coupe:
            self.arbre.ajouter_ligne(
                "coupes", tr("{plan} à {position} %").format(
                    plan=self.choix_coupe.currentText(), position=self.curseur_coupe.value()), 0)
        self.arbre.blockSignals(False)

    def _remplir(self) -> None:
        """Remplit pièces, champs et bornes du pas d'après le fichier ouvert."""
        self.arbre.blockSignals(True)
        self.arbre.vider_groupe("pieces")
        for nom in self.vue.noms_pieces():
            self.arbre.ajouter_ligne(
                "pieces", nom, nom, couleur=self.vue.couleur_piece(nom), cochee=True,
                aide=nom + "\n" + tr("Couleur de la pièce quand aucun champ n'est affiché."))
        self.arbre.blockSignals(False)

        resume = self.vue.resume()
        self.choix_champ.blockSignals(True)
        self.choix_champ.clear()
        self.choix_champ.addItem(tr("(couleur unie)"), "")
        for champ in resume["champs"]:
            self.choix_champ.addItem(champ["title"], champ["value"])
        self.choix_champ.blockSignals(False)

        dernier = self.dernier_pas()
        for reglage in (self.curseur_pas, self.saisie_pas):
            reglage.blockSignals(True)
            reglage.setRange(0, dernier)
            reglage.setValue(self.vue.pas)
            reglage.blockSignals(False)
        self.curseur_pas.setEnabled(dernier > 0)
        self.saisie_pas.setEnabled(dernier > 0)
        self.bouton_lire.setEnabled(dernier > 0)
        deformable = self.vue.deformable()
        self.saisie_deformee.setEnabled(deformable)
        if not deformable:
            self.saisie_deformee.setToolTip(tr("Ce fichier ne contient pas le champ Displacement "
                                               "(/ANIM/VECT/DISP dans le deck moteur)."))
        self._remplir_composantes()

    def _remplir_composantes(self) -> None:
        """Composantes du champ affiché (U16), grisées pour un scalaire."""
        resume = self.vue.resume()
        self.choix_composante.blockSignals(True)
        self.choix_composante.clear()
        for composante in resume["composantes"]:
            self.choix_composante.addItem(composante["title"], composante["value"])
        index = self.choix_composante.findData(resume["composante"])
        self.choix_composante.setCurrentIndex(max(0, index))
        self.choix_composante.setEnabled(self.choix_composante.count() > 0)
        self.choix_composante.blockSignals(False)

    def dernier_pas(self) -> int:
        return max(0, self.vue.nombre_de_pas - 1)

    # --- réglages -> vue -----------------------------------------------------

    def _lire(self, geste: Callable[[], None]) -> None:
        """Exécute un geste qui relit le fichier, curseur d'attente et durée (U8)."""
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            debut = time.perf_counter()
            geste()
            self.duree_lecture = time.perf_counter() - debut
        finally:
            QApplication.restoreOverrideCursor()

    def _champ_choisi(self, _index: int = 0) -> None:
        cle = self.choix_champ.currentData() or ""
        self._lire(lambda: self.vue.choisir_champ(cle))
        self._remplir_composantes()                                     # U16
        self.actualiser()

    def _composante_choisie(self, _index: int = 0) -> None:
        self.vue.choisir_composante(self.choix_composante.currentData() or "")
        self.actualiser()

    def _deformee_reglee(self, facteur: float) -> None:
        try:
            self._lire(lambda: self.vue.regler_deformee(facteur))
        except self._ErreurVue3D as erreur:
            self._message_analyse(str(erreur))
            return
        self._message_analyse("")
        self.actualiser()

    def _message_analyse(self, texte: str) -> None:
        self.message_analyse.setText(texte)
        self.message_analyse.setVisible(bool(texte))

    # --- sonde et extrêmes (U14, U15) -------------------------------------------

    def _brancher_clic(self) -> None:
        """Observateurs du clic de sonde sur l'interacteur VTK (U14)."""
        interacteur = self.zone.fenetre.GetInteractor()
        if interacteur is None:
            return
        # Observateurs PASSIFS : à l'appui, le style trackball prend le
        # « focus » des évènements (GrabFocus) jusqu'au relâchement ; un
        # observateur ordinaire ne recevrait alors jamais le relâchement
        # (constaté sous Xvfb). Un observateur passif est toujours appelé et
        # ne doit rien modifier de l'interaction : il ne fait que noter.
        for evenement, geste in (("LeftButtonPressEvent", self._clic_appuye),
                                 ("LeftButtonReleaseEvent", self._clic_relache)):
            numero = interacteur.AddObserver(evenement, geste)
            interacteur.GetCommand(numero).PassiveObserverOn()

    def _clic_appuye(self, interacteur, _evenement) -> None:
        self._appui = tuple(interacteur.GetEventPosition())

    def _clic_relache(self, interacteur, _evenement) -> None:
        appui, self._appui = self._appui, None
        if appui is None or not self.case_sonde.isChecked():
            return
        x, y = interacteur.GetEventPosition()
        if abs(x - appui[0]) <= self.SEUIL_CLIC_PX and abs(y - appui[1]) <= self.SEUIL_CLIC_PX:
            self.sonder_en(x, y)

    def sonder_en(self, x: int, y: int) -> dict | None:
        """Pose la sonde sous le pixel (x, y) de la vue (origine en bas à
        gauche, comme VTK). Ne relit rien (U15)."""
        try:
            mesure = self.vue.sonder(x, y)
        except self._ErreurVue3D as erreur:
            self._message_analyse(str(erreur))
            return None
        self._message_analyse("")
        self.vue.placer_reperes()
        self.zone.rendre()
        self._etiquettes()
        return mesure

    def effacer_sonde(self) -> None:
        self.vue.effacer_sonde()
        self.zone.rendre()
        self._etiquettes()

    def montrer_tous_champs(self) -> list[dict]:
        """Relit le pas complet et montre tous les champs à la sonde (U15)."""
        if self.vue.sonde is None:
            return []
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            valeurs = self.vue.sonde_tous_champs()
        finally:
            QApplication.restoreOverrideCursor()
        lignes = []
        for champ in valeurs:
            lieu = tr("Nœud") if champ["lieu"] == "point" else tr("Élément")
            texte = ", ".join(f"{v:.6g}" for v in champ["valeurs"])
            lignes.append(f"{lieu} · {champ['nom']} : {texte}")
        QMessageBox.information(self, tr("Tous les champs à la sonde"),
                                "\n".join(lignes) or tr("Élément introuvable à ce pas."))
        return valeurs

    def tracer_courbe_sonde(self) -> dict | None:
        """Ajoute au graphe la courbe du champ affiché à la sonde (U17, P17)."""
        from vue3d import hub_serie
        self.arreter_animation()
        progression = QProgressDialog(tr("Lecture de tous les pas…"), tr("Annuler"), 0,
                                      max(1, self.vue.nombre_de_pas), self)
        progression.setWindowTitle(tr("Courbe de la sonde"))
        progression.setMinimumDuration(500)

        def avancer(pas: int, total: int) -> bool:
            progression.setMaximum(total)
            progression.setValue(pas)
            QApplication.processEvents()
            return not progression.wasCanceled()

        try:
            courbe = self.vue.courbe_sonde(avancer)
        except hub_serie.SerieAnnulee:
            return None
        except self._ErreurVue3D as erreur:
            self._avertir(tr("Courbe impossible"), str(erreur))
            return None
        finally:
            progression.close()
        try:
            self.graphe.ajouter(courbe, self.vue.unite_temps)
        except ImportError as erreur:
            self._avertir(tr("Courbe impossible"), tr("Le graphe a besoin de matplotlib ({erreur}). "
                                                      "Lancez Installer_dependances.bat.").format(erreur=erreur))
            return None
        if not self.graphe.isVisibleTo(self):
            self.graphe.show()
            hauteur = max(300, sum(self.separateur_centre.sizes()))
            self.separateur_centre.setSizes([hauteur * 2 // 3, hauteur - hauteur * 2 // 3])
        self.graphe.marquer_temps(self.vue.temps_affiche())
        return courbe

    def exporter_courbes_csv(self) -> Path | None:
        """CSV des courbes du graphe, au format de l'assistant de courbes (U18)."""
        if not self.graphe.courbes:
            return None
        import numpy as np                 # SimulHub démarre sans numpy (G24)
        from coeur import hub_courbes
        destination = self._destination(tr("Enregistrer les courbes"), f"{self.chemin.stem}_sonde.csv",
                                        tr("Fichiers CSV (*.csv)"), ".csv")
        if destination is None:
            return None
        series = [hub_courbes.SerieCalculee(rang=i, libelle=c["nom"],
                                            x=np.asarray(c["x"], dtype=float),
                                            y=np.asarray(c["y"], dtype=float))
                  for i, c in enumerate(self.graphe.courbes)]
        try:
            return ecrire_fichier_neuf(destination, hub_courbes.octets_csv(series))
        except (ErreurAction, hub_courbes.ErreurCourbes) as erreur:
            self._avertir(tr("Export impossible"), str(erreur))
            return None

    def envoyer_vers_courbes(self) -> Path | None:
        """« Page Courbes… » (U24) : CSV enregistré, puis signalé à la page."""
        chemin = self.exporter_courbes_csv()
        if chemin is not None:
            self.vers_courbes.emit(Path(chemin))
        return chemin

    def _extremes_choisis(self, coche: bool) -> None:
        self.vue.montrer_extremes = bool(coche)
        self.vue.placer_reperes()
        self.zone.rendre()

    def _pas_choisi(self, pas: int) -> None:
        self.aller_au_pas(pas)

    def aller_au_pas(self, pas: int, rendre: bool = True) -> None:
        """Lit et affiche un pas ; curseur et saisie suivent sans se relancer."""
        pas = max(0, min(int(pas), self.dernier_pas()))
        for reglage in (self.curseur_pas, self.saisie_pas):
            reglage.blockSignals(True)
            reglage.setValue(pas)
            reglage.blockSignals(False)
        if pas != self.vue.pas:
            self._lire(lambda: self.vue.choisir_pas(pas))
        if rendre:
            self.actualiser()

    def _erodes_choisis(self, coche: bool) -> None:
        self.vue.eroder = bool(coche)
        self.actualiser()

    def _coupe_choisie(self, *_arguments) -> None:
        self.vue.axe_coupe = self.choix_coupe.currentData() or ""
        self.vue.position_coupe = self.curseur_coupe.value() / 100.0
        self.vue.inverser_coupe = self.case_inverser.isChecked()
        self.actualiser()

    def _plage_activee(self, active: bool) -> None:
        self.saisie_min.setEnabled(active)
        self.saisie_max.setEnabled(active)

    def _plage_choisie(self, *_arguments) -> None:
        """Échelle figée : vérifiée ici, appliquée par hub_vue3d (P5)."""
        active = self.case_plage.isChecked()
        self._plage_activee(active)
        if not active:
            self.vue.plage_figee = None
            self.actualiser()
            return
        mini, maxi = _nombre(self.saisie_min.text()), _nombre(self.saisie_max.text())
        if mini is None or maxi is None:
            # Première activation : on part de l'échelle affichée.
            mini, maxi = self.vue.plage
            self.saisie_min.setText(f"{mini:.6g}")
            self.saisie_max.setText(f"{maxi:.6g}")
        if mini >= maxi:
            self.message_couleurs.setText(tr("Échelle figée : le bas doit être inférieur au haut."))
            self.message_couleurs.show()
            return
        self.message_couleurs.hide()
        self.vue.plage_figee = (mini, maxi)
        self.actualiser()

    def _incrustations_choisies(self, coche: bool) -> None:
        self.vue.montrer_incrustations = bool(coche)
        self.actualiser()

    def _titre_choisi(self) -> None:
        self.vue.titre = self.saisie_titre.text().strip()
        self.actualiser()

    def _proposer_temps(self) -> None:
        """Remplit « Temps affiché » d'après les fichiers du calcul (U27)."""
        from vue3d import hub_temps
        reglage = hub_temps.proposer(self.chemin, self.vue.temps)
        self.source_temps.setText(reglage.message)
        self.source_temps.setVisible(bool(reglage.message))
        if reglage.echelle is None:
            return
        self.saisie_origine.setText(f"{reglage.origine:.10g}")
        self.saisie_echelle.setText(f"{reglage.echelle:.10g}")
        self.saisie_unite.setText(reglage.unite)
        self.vue.regler_temps(reglage.origine, reglage.echelle, reglage.unite)

    def _temps_regle(self) -> None:
        """Origine, échelle, unité du temps affiché (P9)."""
        origine, echelle = _nombre(self.saisie_origine.text()), _nombre(self.saisie_echelle.text())
        try:
            if origine is None or echelle is None:
                raise self._ErreurVue3D(tr("Origine et échelle du temps doivent être des nombres."))
            self.vue.regler_temps(origine, echelle, self.saisie_unite.text())
        except self._ErreurVue3D as erreur:
            self.message_temps.setText(str(erreur))
            self.message_temps.show()
            return
        self.message_temps.hide()
        self.actualiser()

    # --- animation (U10) -----------------------------------------------------------

    def _lecture_choisie(self, lecture: bool) -> None:
        if lecture:
            if self.vue.pas >= self.dernier_pas() and not self.case_boucle.isChecked():
                self.aller_au_pas(0)
            self.minuterie.start(int(1000 / self.saisie_ips.value()))
            self.bouton_lire.setText(tr("Pause"))
        else:
            self.minuterie.stop()
            self.bouton_lire.setText(tr("Lire"))

    def _cadence_choisie(self, ips: int) -> None:
        if self.minuterie.isActive():
            self.minuterie.setInterval(int(1000 / ips))

    def _tic(self) -> None:
        """Un pas de plus ; au dernier, boucle ou arrêt."""
        suivant = self.vue.pas + 1
        if suivant > self.dernier_pas():
            if not self.case_boucle.isChecked():
                self.arreter_animation()
                return
            suivant = 0
        self.aller_au_pas(suivant)

    def arreter_animation(self) -> None:
        if self.bouton_lire.isChecked():
            self.bouton_lire.setChecked(False)          # arrête la minuterie
        self.minuterie.stop()

    # --- export (U11 à U13) -----------------------------------------------------

    def _destination(self, titre: str, nom: str, filtre: str, suffixe: str) -> Path | None:
        """Boîte « Enregistrer sous » ; Qt ne propose pas d'écraser (U11)."""
        chemin, _ = QFileDialog.getSaveFileName(
            self, titre, str(self.chemin.parent / nom), filtre,
            options=QFileDialog.DontConfirmOverwrite)
        if not chemin:
            return None
        chemin = Path(chemin)
        if chemin.suffix.lower() != suffixe:
            chemin = chemin.with_name(chemin.name + suffixe)
        if chemin.exists():
            self._avertir(tr("Fichier existant"),
                          tr("{chemin}\n\nSimulHub n'écrase jamais un fichier : "
                             "choisissez un autre nom.").format(chemin=chemin))
            return None
        return chemin

    def exporter_png(self) -> Path | None:
        """Capture PNG de la vue (U11). Rend le chemin écrit, ou None."""
        self.arreter_animation()
        destination = self._destination(tr("Enregistrer la capture"),
                                        f"{self.chemin.stem}_pas{self.vue.pas:04d}.png",
                                        tr("Images PNG (*.png)"), ".png")
        if destination is None:
            return None
        try:
            return ecrire_fichier_neuf(destination, self.vue.png(self.FACTEUR_PNG))
        except (ErreurAction, self._ErreurVue3D) as erreur:
            self._avertir(tr("Capture impossible"), str(erreur))
            return None

    def exporter_video(self) -> Path | None:
        """Vidéo MP4 de tous les pas (U11 à U13). Rend le chemin écrit, ou None."""
        self.arreter_animation()
        destination = self._destination(tr("Enregistrer la vidéo"), f"{self.chemin.stem}.mp4",
                                        tr("Vidéos MP4 (*.mp4)"), ".mp4")
        if destination is None:
            return None
        pas_avant = self.vue.pas
        dossier = Path(tempfile.mkdtemp(prefix="simulhub_video_"))      # U12
        progression = QProgressDialog(tr("Enregistrement de la vidéo…"), tr("Annuler"), 0,
                                      self.dernier_pas() + 1, self)
        progression.setWindowTitle(tr("Vidéo MP4"))
        progression.setWindowModality(Qt.WindowModal)
        progression.setMinimumDuration(0)
        try:
            video = None
            for pas in range(self.dernier_pas() + 1):
                progression.setValue(pas)
                progression.setLabelText(tr("Pas {pas} sur {dernier_pas}…").format(pas=pas, dernier_pas=self.dernier_pas()))
                if progression.wasCanceled():
                    return None
                self.aller_au_pas(pas)
                image = self.vue.capture()
                if video is None:
                    hauteur, largeur = image.shape[:2]
                    video = EnregistreurVideo(dossier / "video.mp4", largeur, hauteur,
                                              self.saisie_ips.value())
                video.ajouter(image)
            video.terminer()
            progression.setValue(self.dernier_pas() + 1)
            contenu = video.chemin.read_bytes()        # U13 (1.4) : nom après repli
            return ecrire_fichier_neuf(destination, contenu)
        except (ErreurAction, ErreurVideo, self._ErreurVue3D, OSError) as erreur:
            self._avertir(tr("Vidéo impossible"), str(erreur))
            return None
        finally:
            progression.close()
            shutil.rmtree(dossier, ignore_errors=True)                  # U12
            self.aller_au_pas(pas_avant)                                # U13

    def _avertir(self, titre: str, message: str) -> None:
        QMessageBox.warning(self, titre, message)

    # --- affichage -----------------------------------------------------------

    def actualiser(self, recadrer: bool = False) -> None:
        """Recalcule les filtres (hub_vue3d), puis rend (U4) et met à jour
        les étiquettes."""
        debut = time.perf_counter()
        self.vue.mettre_a_jour()
        if recadrer:
            self.vue.recadrer()
        self.zone.rendre()
        self.duree_affichage = time.perf_counter() - debut
        self._etiquettes()

    def _etiquettes(self) -> None:
        resume = self.vue.resume()
        if self.vue.message_couleurs:                                   # P18 (log)
            self.message_couleurs.setText(self.vue.message_couleurs)
            self.message_couleurs.show()
        self.etiquette_temps.setText(
            tr("{temps}  (pas {pas} sur {dernier})").format(
                temps=resume['texte_temps'], pas=resume['pas'], dernier=resume['nombre_de_pas'] - 1))
        if resume["champ"]:
            mini, maxi = resume["plage"]
            figee = tr(" (figée)") if self.vue.plage_figee is not None else ""
            self.etiquette_plage.setText(f"{mini:.4g} … {maxi:.4g}{figee}")
        else:
            self.etiquette_plage.setText("—")
        self.etiquette_mesure.setText(
            tr("Lecture {duree_lecture:.2f} s · affichage {duree_affichage:.2f} s").format(duree_lecture=self.duree_lecture, duree_affichage=self.duree_affichage))
        avec_coupe = bool(self.vue.axe_coupe)
        self.curseur_coupe.setEnabled(avec_coupe)
        self.case_inverser.setEnabled(avec_coupe)
        self._etiquettes_analyse(resume)
        self._actualiser_arbre()

    def _etiquettes_analyse(self, resume: dict) -> None:
        mesure = resume["sonde"]
        if mesure is None:
            self.etiquette_sonde.setText(tr("Aucune sonde."))
        else:
            from vue3d import hub_vue3d        # déjà importé à l'ouverture (U2)
            texte = hub_vue3d.texte_mesure(mesure)
            if mesure.get("composantes") and len(mesure["composantes"]) > 1:
                texte += "\n" + tr("composantes : {valeurs}").format(
                    valeurs=", ".join(f"{v:.4g}" for v in mesure["composantes"]))
            self.etiquette_sonde.setText(texte)
        self.bouton_tous_champs.setEnabled(mesure is not None)
        self.bouton_effacer_sonde.setEnabled(mesure is not None)
        self.bouton_courbe.setEnabled(mesure is not None and bool(resume["champ"]))
        self.graphe.marquer_temps(resume["temps_affiche"])
        lignes = []
        for extreme in resume["extremes"]:
            lieu = tr("nœud") if extreme["lieu"] == "point" else tr("élt")
            lignes.append(tr("{piece} : min {mini:.4g} ({lieu} {id_min}), max {maxi:.4g} ({lieu} {id_max})").format(
                piece=extreme["piece"], mini=extreme["min"], maxi=extreme["max"], lieu=lieu,
                id_min=extreme["id_min"] if extreme["id_min"] is not None else "—",
                id_max=extreme["id_max"] if extreme["id_max"] is not None else "—"))
        self.etiquette_extremes.setText("\n".join(lignes) or "—")

    def titre_court(self) -> str:
        return self.chemin.name


    def fermer(self) -> None:
        """Arrête l'animation (U10), puis libère la fenêtre OpenGL (U6)."""
        self.arreter_animation()
        self.vue.fermer_repere()
        self.zone.fermer()

# =============================================================================
# La page : des onglets
# =============================================================================

# U21 (2.4) : extension du fichier modèle SimulHub, lue dans hub_config.ini.
_EXTENSIONS_DECLAREES: set[str] = {".shm"}


def declarer_extension_modele(extension: str) -> None:
    """Extension du fichier modèle SimulHub ([modele_simulhub], I25) : ces
    fichiers s'ouvrent aussi dans la page Modèle (U21). Remplace la précédente."""
    _EXTENSIONS_DECLAREES.clear()
    _EXTENSIONS_DECLAREES.add(extension.lower())


def est_fichier_modele_simulhub(chemin: Path) -> bool:
    """Vrai pour un fichier modèle SimulHub (.shm par défaut, U21)."""
    return Path(chemin).suffix.lower() in _EXTENSIONS_DECLAREES


def est_modele(chemin: Path) -> bool:
    """Vrai pour un fichier ouvert en onglet « modèle » (U21)."""
    return Path(chemin).suffix.lower() in EXTENSIONS_MODELE or est_fichier_modele_simulhub(chemin)


class PageVue3D(QWidget):
    """Page « Vue 3D » du rail (G28 de hub_gui) : un sous-onglet par fichier.

    `fabrique_zone` crée la zone de rendu de chaque onglet : le widget VTK
    par défaut, une zone sans OpenGL dans les tests.

    U21 : la page Modèle (bureau/hub_gui_modele.PageModele) en hérite ; elle
    change les textes (constantes de classe), les fichiers acceptés
    (accepte) et l'onglet créé (_creer_onglet).
    """

    nombre_change = Signal(int)            # nombre d'onglets ouverts
    vers_courbes = Signal(object)          # U24 : relais du signal des onglets
    TITRE = TITRE_PAGE
    BULLE_OUVRIR = BULLE_OUVRIR
    AIDE_VIDE = AIDE_VIDE
    TITRE_DIALOGUE = TITRE_DIALOGUE
    FILTRE = FILTRE_FICHIERS
    MESSAGE_MAUVAISE_PAGE = MESSAGE_MAUVAISE_PAGE
    ICONE = "vue3d"

    def __init__(self, dossier_depart: Callable[[], Path | None] | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.fabrique_zone: Callable[[], ZoneRendu] = zone_rendu_vtk
        self._dossier_depart = dossier_depart or (lambda: None)
        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(16, 14, 16, 12)
        self.commandes = QWidget()
        haut = self.barre_fichiers = QHBoxLayout(self.commandes)
        haut.setContentsMargins(0, 0, 0, 0)
        self.commandes.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)   # en haut, même page vide
        if self.TITRE:
            titre = QLabel(tr(self.TITRE))  # LG8-ok
            titre.setProperty("role", "titre_liste")
            haut.addWidget(titre, 1)
        else:                                                            # U26
            haut.addStretch(1)
        bouton_ouvrir = QPushButton(tr("Ouvrir un fichier…"))
        hub_theme.poser_icone(bouton_ouvrir, "dossier_ouvert")
        bouton_ouvrir.setToolTip(tr(self.BULLE_OUVRIR))  # LG8-ok
        bouton_ouvrir.clicked.connect(self.choisir_fichier)
        haut.addWidget(bouton_ouvrir)
        colonne.addWidget(self.commandes)
        self.aucun_fichier = QLabel(tr(self.AIDE_VIDE))  # LG8-ok
        self.aucun_fichier.setProperty("role", "vide")
        self.aucun_fichier.setWordWrap(True)
        colonne.addWidget(self.aucun_fichier)
        self.onglets = QTabWidget()
        self.onglets.setTabsClosable(True)
        self.onglets.setDocumentMode(True)
        self.onglets.setMovable(True)
        self.onglets.tabBar().setDrawBase(bool(self.TITRE))              # U26 : pas de filet au-dessus des boutons
        self.onglets.tabCloseRequested.connect(self.fermer_onglet)
        colonne.addWidget(self.onglets, 1)
        self._actualiser()

    # --- ouverture -----------------------------------------------------------

    def onglet_de(self, chemin: Path):
        """Onglet déjà ouvert sur ce fichier (U5), ou None."""
        cible = Path(chemin).resolve()
        for index in range(self.onglets.count()):
            onglet = self.onglets.widget(index)
            if onglet.chemin.resolve() == cible:
                return onglet
        return None

    def ouvrir(self, chemin: Path):
        """Ouvre un fichier dans un sous-onglet, ou montre celui qui l'a déjà.

        Returns:
            L'onglet affiché, ou None si l'ouverture a échoué (message montré).
        """
        deja = self.onglet_de(chemin)
        if deja is not None:
            self.onglets.setCurrentWidget(deja)
            return deja
        if not self.accepte(chemin):                                      # U21
            self._avertir(tr("Ouverture impossible"),
                          tr(self.MESSAGE_MAUVAISE_PAGE).format(fichier=Path(chemin).name))  # LG8-ok
            return None
        try:
            from vue3d import hub_maillage, hub_vue3d                     # U2
            onglet = self._creer_onglet(Path(chemin))
        except ImportError as erreur:     # VTK absent : vue3d ou le widget Qt de VTK
            self._avertir(tr("Vue 3D indisponible"),
                          tr(MESSAGE_SANS_VTK).format(erreur=erreur))  # LG8-ok
            return None
        except (hub_vue3d.ErreurVue3D, hub_maillage.ErreurMaillage) as erreur:
            self._avertir(tr("Ouverture impossible"), str(erreur))
            return None
        if hasattr(onglet, "vers_courbes"):                               # U24
            onglet.vers_courbes.connect(self.vers_courbes)
        if hasattr(onglet, "titre_change"):                               # U25
            # Méthode liée et non lambda : Qt coupe seul la connexion quand la
            # page disparaît (une lambda gardait l'onglet et faisait planter
            # la destruction différée).
            onglet.titre_change.connect(self._titre_d_onglet)
        index = self.onglets.addTab(onglet, hub_theme.icone(self.ICONE), onglet.titre_court())
        self.onglets.setTabToolTip(index, str(onglet.chemin))
        self.onglets.setCurrentIndex(index)
        self._actualiser()
        return onglet

    def _titre_d_onglet(self, titre: str) -> None:
        """U25 : texte de l'onglet qui a émis `titre_change`."""
        index = self.onglets.indexOf(self.sender())
        if index >= 0:
            self.onglets.setTabText(index, titre)

    def accepte(self, chemin: Path) -> bool:
        """Vrai si le fichier s'ouvre dans CETTE page (U21 : pas un modèle)."""
        return not est_modele(chemin)

    def _creer_onglet(self, chemin: Path):
        """L'onglet d'un fichier (U2 : VTK importé ici seulement)."""
        return OngletVue3D(chemin, fabrique_zone=self.fabrique_zone)

    def choisir_fichier(self) -> None:
        """Bouton « Ouvrir un fichier… »."""
        depart = self._dossier_depart()
        chemin, _ = QFileDialog.getOpenFileName(
            self, tr(self.TITRE_DIALOGUE), str(depart) if depart else "",  # LG8-ok
            tr(self.FILTRE))  # LG8-ok
        if chemin:
            self.ouvrir(Path(chemin))

    # --- fermeture -------------------------------------------------------------

    def fermer_onglet(self, index: int, demander: bool = True) -> bool:
        """Croix d'un sous-onglet (U6 : fenêtre OpenGL libérée d'abord).
        Rend False si l'onglet a refusé de se fermer (U25)."""
        onglet = self.onglets.widget(index)
        if onglet is None:
            return True
        if demander and hasattr(onglet, "peut_fermer") and not onglet.peut_fermer():
            return False
        onglet.fermer()
        self.onglets.removeTab(index)
        onglet.deleteLater()
        self._actualiser()
        return True

    def peut_tout_fermer(self) -> bool:
        """Consulte chaque onglet avant de quitter (U25) ; False = annulé."""
        for index in range(self.onglets.count()):
            onglet = self.onglets.widget(index)
            if hasattr(onglet, "peut_fermer"):
                self.onglets.setCurrentIndex(index)
                if not onglet.peut_fermer():
                    return False
        return True

    def fermer_tout(self) -> None:
        """Ferme tous les onglets (fin de SimulHub)."""
        while self.onglets.count():
            self.fermer_onglet(0, demander=False)

    # --- onglets rangés par étude (U22) ---------------------------------------

    def chemins_ouverts(self) -> list[Path]:
        """Fichiers ouverts, dans l'ordre des onglets."""
        return [self.onglets.widget(i).chemin for i in range(self.onglets.count())]

    def chemin_courant(self) -> Path | None:
        """Fichier de l'onglet affiché, ou None sans onglet."""
        onglet = self.onglets.currentWidget()
        return onglet.chemin if onglet is not None else None

    def fermer_chemins(self, chemins: list[Path]) -> None:
        """Ferme les onglets de ces fichiers (les autres restent)."""
        cibles = {Path(c).resolve() for c in chemins}
        for index in reversed(range(self.onglets.count())):
            if self.onglets.widget(index).chemin.resolve() in cibles:
                self.fermer_onglet(index)

    def rouvrir(self, chemins: list[Path], courant: Path | None = None) -> None:
        """Rouvre des onglets, sans message (U22), puis affiche `courant`."""
        avertir, self._avertir = self._avertir, lambda _t, _m: None
        try:
            for chemin in chemins:
                self.ouvrir(chemin)
        finally:
            self._avertir = avertir
        if courant is not None:
            onglet = self.onglet_de(courant)
            if onglet is not None:
                self.onglets.setCurrentWidget(onglet)

    # --- divers ------------------------------------------------------------------

    def nombre(self) -> int:
        return self.onglets.count()

    def _actualiser(self) -> None:
        vide = self.onglets.count() == 0
        self.aucun_fichier.setVisible(vide)
        self.onglets.setVisible(not vide)
        if not self.TITRE:                                               # U26
            au_bout = self.onglets.cornerWidget() is self.commandes
            if not vide and not au_bout:
                self.onglets.setCornerWidget(self.commandes)
            elif vide and au_bout:
                self.onglets.setCornerWidget(None)
                self.layout().insertWidget(0, self.commandes)
            self.commandes.show()
        self.nombre_change.emit(self.onglets.count())

    def _avertir(self, titre: str, message: str) -> None:
        QMessageBox.warning(self, titre, message)


# =============================================================================
# Lancement autonome
# =============================================================================

def principal(arguments: list[str]) -> int:
    """Ouvre la page seule, hors de SimulHub, sur les fichiers donnés."""
    application = QApplication.instance() or QApplication(sys.argv)
    try:
        from coeur.hub_reglages import lire_preferences
        chemin_ini = Path(__file__).resolve().parents[1] / "hub_config.ini"
        preferences = lire_preferences(chemin_ini)
        theme, langue = preferences.get("theme"), preferences.get("langue")
    except Exception:  # noqa: BLE001 — un thème illisible ne bloque pas la vue
        theme, langue = "systeme", "fr"
    hub_theme.appliquer(application, theme)
    # G29 de hub_gui : la langue avant toute fenêtre (charger ne lève jamais).
    from bureau.hub_gui_reglages import DOMAINE_LANGUES, DOSSIER_LANGUES
    hub_langue.installer(hub_langue.charger(DOSSIER_LANGUES, DOMAINE_LANGUES, langue))
    # U21 : résultats et modèles dans deux fenêtres distinctes, comme les deux
    # pages de SimulHub. Sans argument, la page des résultats seule.
    modeles = [Path(a) for a in arguments if est_modele(Path(a))]
    resultats = [Path(a) for a in arguments if not est_modele(Path(a))]
    pages = []
    if resultats or not modeles:
        page = PageVue3D()
        page.setWindowTitle(tr("SimulHub — Vue 3D"))
        pages.append((page, resultats))
    if modeles:
        from bureau.hub_gui_modele import PageModele
        page = PageModele()
        page.setWindowTitle(tr("SimulHub — Modèle"))
        pages.append((page, modeles))
    for page, chemins in pages:
        page.resize(1360, 860)
        for chemin in chemins:
            page.ouvrir(chemin)
        page.show()
    retour = application.exec()
    for page, _chemins in pages:
        page.fermer_tout()
    return retour


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
