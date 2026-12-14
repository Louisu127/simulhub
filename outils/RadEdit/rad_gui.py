"""
================================================================================
CONTEXTE POUR REPRISE DU CODE
================================================================================

RÔLE DE CE MODULE
-----------------
Interface de RadEdit : affichage, coloration, règle de colonnes, plan du
fichier, repli, édition, enregistrement, insertion de cartes.

POURQUOI SCINTILLA ET PLUS QPlainTextEdit
-----------------------------------------
Les versions 0.1 à 0.4 utilisaient QPlainTextEdit. Il s'est révélé incapable de
tenir un deck réel de cent cinquante mille lignes, et aucune optimisation n'y a
suffi : trois campagnes successives ont chacune gagné un facteur important sans
jamais approcher la fluidité.

La cause est structurelle. QTextDocument crée UN OBJET PAR LIGNE, avec sa mise
en page et ses formats. Replier un bloc invalidait la mise en page de
soixante-cinq mille de ces objets, et Qt ne la recalculait qu'au moment où ces
lignes entraient dans le champ de vision — d'où un gel de trente secondes
survenant plusieurs replis APRÈS l'action qui l'avait causé.

Scintilla, le moteur de Notepad++, garde le texte dans un tampon plat et ne
construit rien pour les lignes non affichées. Mesures sur le même fichier de
145 299 lignes :

    chargement ........................ 0,74 s  ->  0,11 s
    replier un bloc de 90 000 lignes .. gel     ->  0,03 s
    tout replier ...................... gel     ->  0,002 s
    relire le texte entier (9 Mo) ..... —       ->  0,08 s

ENCODAGE — POINT DÉLICAT, LIRE AVANT DE MODIFIER
------------------------------------------------
`rad_fichier` lit les `.rad` en latin-1, où un octet vaut un caractère, parce
que RADIOSS compte ses colonnes en OCTETS.

Le binding pyside6-scintilla n'accepte, lui, que des chaînes Python, qu'il
encode en UTF-8 : toutes ses méthodes acceptant des octets échouent sur un
défaut de résolution de surcharge de shiboken (sept voies essayées, aucune ne
passe, y compris l'API par messages).

La chaîne reste néanmoins juste, à condition de mettre Scintilla en UTF-8 avec
`setCodePage(65001)`. Scintilla compte alors les colonnes en CARACTÈRES, et un
caractère de notre texte latin-1 correspond exactement à un octet du fichier.
Un « è » occupe donc une colonne pour RadEdit comme pour RADIOSS. Vérifié.

    setCodePage(0) serait FAUX : Scintilla compterait séparément les deux
    octets UTF-8 et décalerait toutes les colonnes après un accent.

PLACE DANS L'ARCHITECTURE
-------------------------
    rad_config.py       lit rad_config.ini, résout les chemins
    rad_cartes.py       description du langage, lue dans les .cfg d'OpenRADIOSS
    rad_deck.py         analyse un texte, ne touche à aucun fichier
    rad_fichier.py      SEUL module qui lit et écrit des .rad sur le disque
    rad_insertion.py    fabrique le texte d'une carte
    rad_unites.py       unités du deck (/BEGIN), conversion
    rad_materiaux.py    bibliothèque de matériaux, composition du bloc
    rad_gui.py      <-- CE MODULE

INVARIANTS
----------
  G1  Ce module ne contient AUCUNE logique de langage RADIOSS. Il ne sait pas ce
      qu'est une loi matériau, ne connaît aucune largeur de colonne, ne formate
      aucune valeur. Tout vient de rad_deck, rad_cartes et rad_insertion.
  G2  TOUTE ÉCRITURE PASSE PAR rad_fichier : écriture atomique, sauvegarde de
      l'état antérieur, fins de ligne préservées (F1 à F4).
  G3  Toutes les erreurs `ErreurRadEdit` sont attrapées et présentées en boîte
      de dialogue. L'interface ne laisse jamais remonter une trace Python.
  G4  AUCUNE BOUCLE PYTHON SUR TOUTES LES LIGNES DU DOCUMENT dans un chemin
      appelé souvent. C'est la leçon des versions 0.2 à 0.4 : chaque gel venait
      d'un parcours de cent cinquante mille éléments déclenché par un repaint,
      une frappe ou un déplacement de curseur. Les seules boucles admises sur
      l'ensemble des lignes sont l'analyse, la pose des niveaux de repli et la
      coloration, qui n'ont lieu qu'à l'analyse — une fois par ouverture ou sur
      commande explicite.
  G5  Quand une carte n'est pas décrite, l'interface le DIT et retombe sur une
      règle à pas fixe. Elle n'invente jamais de noms de champs (D2).
  G6  Le TAMPON est la seule source de vérité pendant l'édition. Le deck est
      réanalysé après une pause de frappe, et plus du tout au-delà de
      `seuil_reanalyse_auto` lignes : F5 rafraîchit alors à la demande.
  G7  LE REPLI NE MODIFIE JAMAIS LE TEXTE. Il est entièrement confié à
      Scintilla, qui masque des lignes à l'affichage. `texte()` renvoie toujours
      le fichier entier, replié ou non, et c'est cela qui est enregistré.
  G8  L'utilisateur est PRÉVENU avant tout enregistrement qui modifierait le
      fichier autrement qu'à sa demande. Le seul cas est l'uniformisation des
      fins de ligne mélangées (voir F1).
  G9  Fermer avec des modifications non enregistrées demande confirmation.
  G10 TOUTE INSERTION (carte ou matériau) SE FAIT À LA LIGNE DU CURSEUR, sur
      ses propres lignes (S7 de rad_insertion) : curseur en colonne 0, la carte
      passe avant la ligne courante ; ailleurs, après elle. Une ligne existante
      n'est jamais coupée en deux.
      (La 0.10 à 0.13 posaient la carte à la fin du bloc courant, pour ne pas
      couper un /NODE. Revenu en 0.14 : l'endroit où insérer appartient à
      l'utilisateur.)
  G14 LE TYPE D'UN MATÉRIAU (élasto-plastique, élastomère) est choisi à sa
      CRÉATION. Il masque les onglets et les lois des autres types, sans jamais
      effacer une valeur déjà saisie (M8 de rad_materiaux) : changer de type
      avertit et laisse les valeurs masquées dans le fichier.
  G13 LES UNITÉS D'UN DECK VIENNENT TOUJOURS DE SON /BEGIN quand il est
      lisible. Les unités par défaut de rad_config.ini ne sont proposées qu'à
      défaut, et leur origine est affichée en rouge : rien n'est inséré sans
      qu'on ait pu voir sur quoi repose la conversion (U3 de rad_unites).
  G12 LES TABLEAUX DE POINTS ACCEPTENT UN COLLAGE depuis un tableur. La
      lecture du presse-papiers est faite par rad_materiaux (séparateurs,
      virgule décimale, en-tête) ; l'interface ne fait que la déclencher et
      afficher le motif de refus. Saisir trente points à la main par courbe,
      et plusieurs courbes par matériau, serait inutilisable.
  G11 La bibliothèque de matériaux est FACULTATIVE : un schéma invalide ou une
      bibliothèque illisible désactive ses deux commandes en le disant, mais
      n'empêche jamais RadEdit de démarrer (M5, M6 de rad_materiaux).
  G15 La bibliothèque de contacts (0.15) est FACULTATIVE, comme celle des
      matériaux : section [contacts] absente de rad_config.ini (N5), schéma des
      matériaux invalide (sa table d'unités sert aux contacts) ou fichier
      illisible (K4) désactivent ou restreignent sa commande en le disant,
      sans jamais empêcher RadEdit de démarrer. Son éditeur vit dans
      rad_gui_contacts.py.
  G16 (0.16) L'INSERTION D'UN CONTACT (Ctrl+Shift+K) suit les mêmes règles que
      celle d'une carte ou d'un matériau : fichier ouvert obligatoire, texte
      composé par rad_contacts via BoiteInsertionContact, posé à la ligne du
      curseur en une seule action d'annulation (G10). Elle est désactivée
      dans les mêmes cas que l'éditeur de recettes (G15).
  G17 (0.17) UNE SÉRIE (termes de LAW62, de Prony) SE SAISIT DANS UN TABLEAU,
      une ligne par terme, une colonne par grandeur, collable depuis un
      tableur (G12). Une colonne FACULTATIVE peut rester vide ; une colonne
      obligatoire vide est un refus nommé, jamais un zéro inventé (M9). Le
      collage admet un bloc qui n'a que les premières colonnes, les
      obligatoires étant toujours déclarées en premier.
  G18 (0.17) LA VISCOSITÉ ADDITIONNELLE (/VISC) se choisit à l'insertion, comme
      la rupture : seules sont proposées, actives, celles dont la loi choisie
      figure dans la liste de compatibilité et dont les termes sont saisis
      (M10). Les autres restent visibles, grisées, avec la raison.
  G19 (0.18) L'IMPORT DE MATÉRIAUX VA DANS LA COPIE DE L'ÉDITEUR, JAMAIS DANS
      LE FICHIER. Les matériaux importés s'ajoutent à la liste de travail de
      la boîte de bibliothèque ; `rad_materiaux.json` n'est écrit qu'à
      « Enregistrer », et le fichier importé n'est jamais écrit (M11). La
      boîte d'import propose une action par matériau, préremplie sans aucun
      remplacement ; remplacer un existant se choisit ligne par ligne.
      L'EXPORT écrit les matériaux COCHÉS, modifications non enregistrées
      comprises (la fiche courante est relue d'abord), et refuse la
      bibliothèque elle-même comme cible (M1). Importer la bibliothèque en
      service dans elle-même est refusé : tout reviendrait en double.

LIMITES CONNUES
---------------
1. L'analyse reste synchrone : ouvrir un très gros deck fige la fenêtre le temps
   de l'analyse (environ une seconde pour 145 000 lignes), plus le chargement du
   catalogue (environ une seconde, une seule fois au démarrage).
2. Pas de recherche ni de remplacement.
   L'éditeur de bibliothèque n'est testé que par appels (offscreen) : la
   saisie au clavier dans ses tableaux de points reste à essayer à la main.
3. Pas de validation de cohérence entre cartes.
4. Ce module n'a pu être testé qu'en mode « offscreen », sans interaction : le
   chargement, le repli, la coloration, les marges et les colonnes sont
   vérifiés, mais les clics, le défilement et les dialogues ne le sont pas.

================================================================================
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QRect, QThread, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QFont, QFontMetricsF, QPainter
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QHeaderView,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtWidgets import QInputDialog                # noqa: E402

from pyside6_scintilla import ScintillaEdit

from rad_cartes import ErreurRadEdit, charger_catalogue
from rad_config import charger as charger_reglages
from rad_deck import Deck, analyser_texte, regrouper_par_famille
from rad_fichier import (
    MODE_EFFACEE,

    Document,
    ecrire,
    effacer_sauvegarde,
    lire,
)
import rad_favoris
from rad_favoris import Favori, LigneFavorite
from rad_reglages import ErreurReglages, definir_valeurs
from rad_insertion import LigneProposee, composer, ligne_d_insertion, sequence_proposee
import rad_materiaux
from rad_materiaux import ErreurMateriaux
import rad_contacts
from rad_gui_contacts import BoiteContacts, BoiteInsertionContact
from rad_unites import lire_begin
from rad_unites import systeme as systeme_unites

__version__ = "0.18"


# =============================================================================
# Constantes Scintilla
# =============================================================================
# Le binding est de bas niveau : il expose les méthodes de Scintilla mais pas ses
# constantes symboliques. Elles sont reprises ici de Scintilla.h, avec leur nom
# d'origine, pour pouvoir les retrouver dans la documentation de Scintilla — la
# seule référence utile sur ce composant.

SC_CODEPAGE_UTF8 = 65001         # SC_CP_UTF8 — voir la note sur l'encodage
SC_MARGIN_NUMBER = 1             # marge affichant les numéros de ligne
SC_MARGIN_SYMBOL = 0             # marge affichant des marqueurs
SC_MASK_FOLDERS = -0x2000000     # SC_MASK_FOLDERS, soit 0xFE000000 signé

SC_MARKNUM_FOLDEREND = 25
SC_MARKNUM_FOLDEROPENMID = 26
SC_MARKNUM_FOLDERMIDTAIL = 27
SC_MARKNUM_FOLDERTAIL = 28
SC_MARKNUM_FOLDERSUB = 29
SC_MARKNUM_FOLDER = 30
SC_MARKNUM_FOLDEROPEN = 31

SC_MARK_TCORNER = 8
SC_MARK_VLINE = 9
SC_MARK_LCORNER = 10
SC_MARK_BOXMINUS = 11
SC_MARK_BOXPLUS = 12
SC_MARK_BOXMINUSCONNECTED = 13
SC_MARK_BOXPLUSCONNECTED = 14

SC_FOLDLEVELBASE = 0x400         # niveau de repli de base
SC_FOLDLEVELHEADERFLAG = 0x2000  # cette ligne ouvre un bloc repliable

SC_FOLDACTION_CONTRACT = 0
SC_FOLDACTION_EXPAND = 1

# Types de modification du signal `modified`. Seuls ces deux-là signalent un
# vrai changement de texte ; un changement de style ou de repli en émet
# d'autres, qu'il ne faut surtout pas confondre (voir _texte_modifie).
SC_MOD_INSERTTEXT = 0x01
SC_MOD_DELETETEXT = 0x02

SC_EOL_CRLF = 0
SC_EOL_CR = 1
SC_EOL_LF = 2                    # le seul mode admissible ici, voir _configurer_fins_de_ligne

EDGE_NONE = 0
EDGE_LINE = 1                    # un seul trait vertical
EDGE_MULTILINE = 3               # plusieurs traits : la grille de colonnes
STYLE_DEFAULT = 32               # style dont Scintilla dérive tous les autres
INDIC_STRAIGHTBOX = 8            # rectangle plein, pour surligner un champ

# Numéros de style de coloration. 0 est le style par défaut de Scintilla.
STYLE_NORMAL = 0
STYLE_MOTCLE = 1
STYLE_MOTCLE_INCONNU = 2
STYLE_COMMENTAIRE = 3

INDICATEUR_CHAMP = 0

MARGE_NUMEROS = 0
MARGE_REPLI = 1


COULEUR_MOTCLE = "#0057B8"
COULEUR_MOTCLE_INCONNU = "#B00020"
COULEUR_COMMENTAIRE = "#5E7A50"
COULEUR_LIMITE = "#E8A0A0"
COULEUR_GRILLE = "#EDEDED"
COULEUR_CHAMP = "#FFD24A"
COULEUR_FOND_MARGE = "#F2F2F2"
COULEUR_REGLE = "#D0D0D0"


def _bgr(couleur: str) -> int:
    """Convertit une couleur « #RRGGBB » en entier BGR, format de Scintilla.

    Scintilla attend l'ordre inverse de celui du web. Oublier cette conversion
    donne du bleu là où on voulait du rouge, sans la moindre erreur.
    """
    qt = QColor(couleur)
    return qt.blue() << 16 | qt.green() << 8 | qt.red()


# =============================================================================
# Analyse en tâche de fond
# =============================================================================

class TacheAnalyse(QThread):
    """Analyse un texte dans un fil séparé, pour que la frappe reste fluide.

    POURQUOI UN FIL SÉPARÉ
    ----------------------
    Analyser 145 000 lignes prend environ une seconde. Fait dans le fil de
    l'interface, ce délai fige la fenêtre à chaque pause de frappe, ce qui rend
    la saisie pénible. Jusqu'à la version 0.6, on évitait le problème en
    cessant d'analyser au-delà d'un certain nombre de lignes, au prix d'une
    analyse périmée qu'il fallait rafraîchir à la main.

    CE QUI REND CE FIL SÛR
    ----------------------
    `analyser_texte` est une fonction pure : elle reçoit un texte et un
    catalogue, rend un `Deck` neuf, et ne touche ni au disque, ni à Qt, ni à
    aucun état partagé. C'est exactement la condition pour être exécutée
    ailleurs sans risque — et c'est une conséquence directe de l'invariant D1 de
    rad_deck, écrit bien avant qu'il soit question de tâche de fond.

    Le `Deck` produit est transmis au fil de l'interface par un signal. TOUT ce
    qui touche à Scintilla — poser les niveaux de repli, colorier, remplir le
    plan — reste dans le fil principal : appeler Qt depuis un autre fil est une
    faute qui se manifeste par des plantages sans rapport apparent.

    LE PIÈGE DU RÉSULTAT PÉRIMÉ
    ---------------------------
    Pendant l'analyse, l'utilisateur continue de taper. Le `Deck` rendu décrit
    alors un texte qui n'existe plus, et l'appliquer placerait les repères de
    colonnes sur les mauvaises lignes. Chaque analyse porte donc un numéro de
    version ; la fenêtre compare ce numéro au sien et jette le résultat s'il a
    changé.
    """

    terminee = Signal(object, int)      # (Deck, numéro de version)

    def __init__(self, texte: str, catalogue, complete: bool, version: int):
        super().__init__()
        self.texte = texte
        self.catalogue = catalogue
        self.complete = complete
        self.version = version

    def run(self) -> None:              # noqa: D102 (nom imposé par Qt)
        deck = analyser_texte(
            self.texte, self.catalogue, apparier_les_lignes=self.complete
        )
        self.terminee.emit(deck, self.version)


# =============================================================================
# Éditeur
# =============================================================================

class Editeur(ScintillaEdit):
    """Le composant d'édition, configuré pour les fichiers RADIOSS.

    Cette classe ne fait que de la configuration et des accès simples. Elle ne
    contient aucune logique de langage (G1) et ne parcourt jamais le document
    (G4) : le repli, le rendu et le défilement sont faits par Scintilla, en C++.
    """

    def __init__(self, reglages):
        super().__init__()
        self.reglages = reglages

        # Voir la note sur l'encodage en tête de module. NE PAS METTRE 0.
        self.setCodePage(SC_CODEPAGE_UTF8)

        self._configurer_fins_de_ligne()
        self._configurer_styles()
        self._configurer_marges()
        self._configurer_repli()
        self._configurer_limite_de_colonne()

        # Rectangle semi-transparent pour le champ sous le curseur.
        self.indicSetStyle(INDICATEUR_CHAMP, INDIC_STRAIGHTBOX)
        self.indicSetFore(INDICATEUR_CHAMP, _bgr(COULEUR_CHAMP))
        self.indicSetAlpha(INDICATEUR_CHAMP, 90)

        # Une tabulation décalerait l'affichage par rapport aux colonnes comptées
        # en caractères. Un .rad n'est pas censé en contenir ; on la rend au
        # moins prévisible.
        self.setTabWidth(8)
        self.setUseTabs(False)

    # -- configuration -----------------------------------------------------

    def _configurer_fins_de_ligne(self) -> None:
        """Force le mode « \n », et rend les fins de ligne visibles si demandé.

        CORRECTION D'UN BUG QUI A CORROMPU UN DECK RÉEL — ne pas retirer.

        Scintilla utilise CRLF par défaut SOUS WINDOWS (LF sous Linux, ce qui
        masque complètement le problème en développement). Or le tampon reçoit
        un texte déjà normalisé en « \n » par rad_fichier. Chaque touche Entrée
        y insérait donc un « \r\n » au milieu d'un texte en « \n », et la
        conversion finale vers CRLF transformait ce « \r\n » en « \r\r\n ».

        Rien ne se voyait à l'écran : Scintilla traite aussi le « \r » seul
        comme une fin de ligne, et affichait donc le fichier correctement. Seul
        le starter, puis Notepad++, montraient les lignes en trop.

        `setEOLMode(SC_EOL_LF)` fait que tout ce que l'utilisateur tape emploie
        la même fin de ligne que le tampon. La conversion vers la fin de ligne
        réelle du fichier reste faite au seul endroit qui la connaît :
        rad_fichier.
        """
        self.setEOLMode(SC_EOL_LF)
        # Affichage facultatif des fins de ligne. Utile pour déboguer un deck
        # dont le starter se plaint sans raison visible.
        self.setViewEOL(self.reglages.afficher_fins_de_ligne)
        self.setViewWS(1 if self.reglages.afficher_espaces else 0)

    def _configurer_styles(self) -> None:
        """Police à chasse fixe : sans elle, la règle de colonnes serait fausse.

        L'ORDRE DES APPELS EST ESSENTIEL, et c'est un piège classique de
        Scintilla. `STYLE_DEFAULT` (32) doit être réglé EN PREMIER, puis
        `styleClearAll()` recopie ses réglages sur tous les autres styles ; on
        ne particularise qu'ensuite.

        Sauter cette étape ne se voit pas sur le texte, qui prend bien la police
        des styles 0 à 3 — mais Scintilla place le trait de colonne limite et la
        grille d'après la largeur du caractère de STYLE_DEFAULT. Resté sur la
        police par défaut, plus étroite que Consolas, il dessinait le trait de
        la colonne 100 à hauteur de la colonne 40 du texte. C'était le défaut
        de la version 0.6.
        """
        nom = self.reglages.police
        taille = self.reglages.taille_police

        self.styleSetFont(STYLE_DEFAULT, nom)
        self.styleSetSize(STYLE_DEFAULT, taille)
        self.styleClearAll()                    # propage à tous les styles

        self.styleSetFore(STYLE_MOTCLE, _bgr(COULEUR_MOTCLE))
        self.styleSetBold(STYLE_MOTCLE, True)
        self.styleSetFore(STYLE_MOTCLE_INCONNU, _bgr(COULEUR_MOTCLE_INCONNU))
        self.styleSetBold(STYLE_MOTCLE_INCONNU, True)
        self.styleSetFore(STYLE_COMMENTAIRE, _bgr(COULEUR_COMMENTAIRE))

    def largeur_de_caractere(self) -> float:
        """Largeur d'un caractère en pixels, mesurée PAR SCINTILLA.

        La règle dessinée au-dessus de l'éditeur doit s'aligner au pixel près
        sur le texte. Mesurer la police avec QFontMetricsF donnerait un résultat
        proche mais pas identique — arrondis, hinting, substitution de police si
        celle du .ini n'est pas installée. On demande donc la mesure à celui qui
        dessine.
        """
        return self.textWidth(STYLE_DEFAULT, "0") or 1.0

    def _configurer_marges(self) -> None:
        """Marge 0 : numéros de ligne. Marge 1 : symboles de repli."""
        self.setMarginTypeN(MARGE_NUMEROS, SC_MARGIN_NUMBER)
        self.setMarginWidthN(MARGE_NUMEROS, 64)

        self.setMarginTypeN(MARGE_REPLI, SC_MARGIN_SYMBOL)
        self.setMarginMaskN(MARGE_REPLI, SC_MASK_FOLDERS)
        self.setMarginSensitiveN(MARGE_REPLI, True)   # rend le clic possible
        self.setMarginWidthN(MARGE_REPLI, 16)

    def _configurer_repli(self) -> None:
        """Dessine les symboles de repli en carrés, comme Notepad++."""
        for marqueur, symbole in (
            (SC_MARKNUM_FOLDER, SC_MARK_BOXPLUS),
            (SC_MARKNUM_FOLDEROPEN, SC_MARK_BOXMINUS),
            (SC_MARKNUM_FOLDERSUB, SC_MARK_VLINE),
            (SC_MARKNUM_FOLDEREND, SC_MARK_BOXPLUSCONNECTED),
            (SC_MARKNUM_FOLDEROPENMID, SC_MARK_BOXMINUSCONNECTED),
            (SC_MARKNUM_FOLDERMIDTAIL, SC_MARK_TCORNER),
            (SC_MARKNUM_FOLDERTAIL, SC_MARK_LCORNER),
        ):
            self.markerDefine(marqueur, symbole)
            self.markerSetFore(marqueur, _bgr("#FFFFFF"))
            self.markerSetBack(marqueur, _bgr("#808080"))

    def _configurer_limite_de_colonne(self) -> None:
        """Dessine la grille de colonnes et le trait de la colonne limite.

        Scintilla sait tracer plusieurs traits verticaux (mode « multi-edge »).
        On en pose un toutes les `grille_colonnes` colonnes, en gris très clair,
        et un dernier plus marqué à `colonnes_max`.

        C'est ce qui permet de situer une valeur dans son champ sans compter :
        les champs RADIOSS font 10 ou 20 caractères, donc chaque champ tombe
        exactement sur un ou deux intervalles de la grille.

        Mesuré sur le catalogue radioss2026 et sur les decks de test
        d'OpenRADIOSS : un seul gabarit sur 4010 dépasse 100 colonnes, et
        3 lignes sur 111 046. Une ligne plus longue est presque toujours une
        erreur, et le starter la lit tronquée sans rien dire.
        """
        limite = self.reglages.colonnes_max
        pas = self.reglages.grille_colonnes

        self.multiEdgeClearAll()
        if not limite and not pas:
            self.setEdgeMode(EDGE_NONE)
            return

        # En mode multi-edge, `setEdgeColumn` n'est plus utilisé : tous les
        # traits, y compris celui de la limite, passent par multiEdgeAddLine.
        self.setEdgeMode(EDGE_MULTILINE)
        if pas:
            colonne = pas
            while colonne < (limite or 0) or (not limite and colonne <= 200):
                self.multiEdgeAddLine(colonne, _bgr(COULEUR_GRILLE))
                colonne += pas
        if limite:
            self.multiEdgeAddLine(limite, _bgr(COULEUR_LIMITE))

    # -- accès au texte ----------------------------------------------------

    def texte(self) -> str:
        """Le contenu entier, replis compris (G7).

        Scintilla rend des octets UTF-8 ; on les redonne sous forme de chaîne,
        forme sous laquelle le reste du programme travaille.
        """
        longueur = self.textLength()
        if longueur == 0:
            return ""
        return bytes(self.getText(longueur + 1)).decode("utf-8", errors="replace")

    def poser_texte(self, texte: str) -> None:
        """Remplace tout le contenu et repart d'un document non modifié.

        `convertEOLs` uniformise le tampon sur le mode courant. Le texte arrive
        déjà normalisé par rad_fichier, mais cet appel garantit que RIEN dans le
        tampon ne s'écarte du mode « \n » — y compris ce qu'un copier-coller
        depuis une autre application y apporterait plus tard.
        """
        self.setText(texte)
        self.convertEOLs(SC_EOL_LF)
        self.emptyUndoBuffer()
        self.setSavePoint()

    def contient_des_fins_de_ligne_etrangeres(self) -> bool:
        """Vrai si le tampon contient un « \r », ce qui ne devrait jamais arriver.

        Sert de contrôle a posteriori : si cette méthode retourne True, c'est
        que le mode de fin de ligne a été contourné quelque part.
        """
        return "\r" in self.texte()

    def ligne_du_curseur(self) -> int:
        """Numéro de ligne du curseur, à partir de 1 comme dans rad_deck (D4)."""
        return self.lineFromPosition(self.currentPos()) + 1

    def colonne_du_curseur(self) -> int:
        """Colonne du curseur, à partir de 0.

        `column()` compte en caractères puisque Scintilla est en UTF-8 : c'est
        bien la colonne que compte RADIOSS. Voir la note sur l'encodage.
        """
        return self.column(self.currentPos())

    def largeur_des_marges(self) -> int:
        """Largeur cumulée des marges, en pixels. Sert à caler la règle."""
        return (self.marginWidthN(MARGE_NUMEROS)
                + self.marginWidthN(MARGE_REPLI))


# =============================================================================
# Règle de colonnes
# =============================================================================

class Regle(QWidget):
    """Bande horizontale au-dessus de l'éditeur, montrant les colonnes.

    Deux modes, selon ce que rad_deck a pu dire de la ligne courante :

      - carte décrite et ligne appariée : les limites des champs réels sont
        tracées et leurs noms écrits au-dessus. C'est le service principal de
        RadEdit ;
      - sinon : repères réguliers tous les `pas_regle` caractères, et la barre
        d'état explique pourquoi (G5). On n'invente jamais de noms.

    Le tracé s'arrête à `colonnes_max` : au-delà, un `.rad` ne contient rien
    d'utile.
    """

    HAUTEUR = 34

    def __init__(self, editeur: Editeur, fenetre: "Fenetre"):
        super().__init__()
        self.editeur = editeur
        self.fenetre = fenetre
        self.setFixedHeight(self.HAUTEUR)

    def paintEvent(self, evenement) -> None:  # noqa: N802
        peintre = QPainter(self)
        peintre.fillRect(self.rect(), QColor(COULEUR_FOND_MARGE))

        police = QFont(self.editeur.reglages.police,
                       self.editeur.reglages.taille_police)
        police.setFixedPitch(True)
        metriques = QFontMetricsF(police)
        # Largeur mesurée PAR SCINTILLA, pas par Qt : c'est la seule façon
        # d'aligner la règle au pixel près sur le texte, y compris quand la
        # police du .ini n'est pas installée et que Scintilla en substitue une.
        largeur_car = self.editeur.largeur_de_caractere()
        if largeur_car <= 0:
            return

        # Position à l'écran de la colonne 0 : après les marges, décalée par le
        # défilement horizontal. `xOffset` est en pixels.
        origine = self.editeur.largeur_des_marges() - self.editeur.xOffset()
        limite = self.editeur.reglages.colonnes_max
        appariement = self.fenetre.appariement_courant()

        if appariement is not None:
            petite = QFont(police)
            petite.setPointSizeF(max(6.0, police.pointSizeF() - 2))
            peintre.setFont(petite)
            for champ in appariement.gabarit.champs:
                if limite and champ.debut >= limite:
                    break
                gauche = origine + champ.debut * largeur_car
                largeur = champ.largeur * largeur_car
                if gauche + largeur < 0 or gauche > self.width():
                    continue
                peintre.setPen(QColor(COULEUR_REGLE))
                peintre.drawLine(int(gauche), 16, int(gauche), self.HAUTEUR)
                peintre.setPen(QColor("#404040"))
                etiquette = champ.etiquette or champ.nom
                if etiquette:
                    peintre.drawText(
                        QRect(int(gauche) + 2, 2, int(largeur) - 2, 16),
                        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                        metriques.elidedText(etiquette,
                                             Qt.TextElideMode.ElideRight,
                                             int(largeur) - 4),
                    )
            fin = appariement.gabarit.largeur_totale
            if not limite or fin <= limite:
                peintre.setPen(QColor(COULEUR_REGLE))
                x = origine + fin * largeur_car
                peintre.drawLine(int(x), 16, int(x), self.HAUTEUR)
        else:
            peintre.setFont(police)
            pas = max(1, self.editeur.reglages.pas_regle)
            colonne = 0
            while True:
                if limite and colonne > limite:
                    break
                x = origine + colonne * largeur_car
                if x > self.width():
                    break
                if x >= 0:
                    peintre.setPen(QColor(COULEUR_REGLE))
                    peintre.drawLine(int(x), 20, int(x), self.HAUTEUR)
                    peintre.setPen(QColor("#909090"))
                    peintre.drawText(int(x) + 2, 16, str(colonne))
                colonne += pas

        if limite:
            x = origine + limite * largeur_car
            if 0 <= x <= self.width():
                peintre.setPen(QColor(COULEUR_LIMITE))
                peintre.drawLine(int(x), 4, int(x), self.HAUTEUR)


# =============================================================================
# Boîte d'insertion de carte
# =============================================================================

class BoiteInsertion(QDialog):
    """Compose une carte à partir de sa description et l'insère dans le tampon.

    L'utilisateur choisit un mot-clé parmi ceux du catalogue ; la boîte affiche
    une section par ligne de la carte, avec un champ de saisie par colonne,
    étiqueté du nom lu dans le `.cfg`. Un aperçu montre le texte exact qui sera
    inséré, aux colonnes définitives.

    Chaque ligne peut être décochée. C'est indispensable : quand la description
    du `.cfg` comporte des branches conditionnelles, RadEdit propose TOUTES les
    variantes sans savoir laquelle s'applique. Un avertissement le dit alors.

    Cette classe ne formate rien elle-même : elle appelle rad_insertion (G1).
    """

    def __init__(self, parent: "Fenetre"):
        super().__init__(parent)
        self.fenetre = parent
        self.catalogue = parent.catalogue
        self.lignes: list[LigneProposee] = []
        self.cases: list[QCheckBox] = []
        self.saisies: list[list[QLineEdit]] = []

        self.setWindowTitle("Insérer une carte")
        self.resize(940, 740)

        police = QFont(parent.reglages.police, parent.reglages.taille_police)
        police.setFixedPitch(True)
        self.police_fixe = police

        disposition = QVBoxLayout(self)

        # --- favoris ---------------------------------------------------------
        rangee_favoris = QHBoxLayout()
        rangee_favoris.addWidget(QLabel("Favori :"))
        self.favoris = QComboBox()
        self.favoris.setToolTip(
            "Cartes enregistrées avec leurs valeurs. Un favori rappelle le "
            "mot-clé, les lignes cochées et toutes les valeurs saisies."
        )
        self._remplir_favoris()
        self.favoris.activated.connect(self._appliquer_favori)
        rangee_favoris.addWidget(self.favoris, 1)

        bouton_ajouter = QPushButton("Enregistrer comme favori…")
        bouton_ajouter.clicked.connect(self._enregistrer_favori)
        rangee_favoris.addWidget(bouton_ajouter)

        self.bouton_retirer = QPushButton("Retirer")
        self.bouton_retirer.clicked.connect(self._retirer_favori)
        rangee_favoris.addWidget(self.bouton_retirer)
        disposition.addLayout(rangee_favoris)

        haut = QHBoxLayout()
        haut.addWidget(QLabel("Carte :"))
        self.choix = QComboBox()
        self.choix.setEditable(True)
        self.choix.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.choix.addItems(self.catalogue.alias)
        self.choix.currentTextChanged.connect(self._changer_de_carte)
        haut.addWidget(self.choix, 1)

        haut.addWidget(QLabel("Ligne écrite :"))
        self.mot_cle = QLineEdit()
        self.mot_cle.setToolTip(
            "Ligne de mot-clé telle qu'elle sera écrite, sous-type et "
            "identifiant compris. RadEdit ne devine pas l'identifiant."
        )
        self.mot_cle.textChanged.connect(self._rafraichir_apercu)
        haut.addWidget(self.mot_cle, 1)
        disposition.addLayout(haut)

        self.avertissement = QLabel("")
        self.avertissement.setWordWrap(True)
        self.avertissement.setStyleSheet("color: #B00020;")
        disposition.addWidget(self.avertissement)

        self.conteneur = QWidget()
        self.formulaire = QVBoxLayout(self.conteneur)
        self.formulaire.setContentsMargins(0, 0, 0, 0)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setWidget(self.conteneur)
        disposition.addWidget(defilement, 3)

        self.avec_commentaires = QCheckBox(
            "Écrire les lignes d'en-tête de colonnes (comme HyperCrash)"
        )
        self.avec_commentaires.setChecked(True)
        self.avec_commentaires.stateChanged.connect(self._rafraichir_apercu)
        disposition.addWidget(self.avec_commentaires)

        disposition.addWidget(QLabel("Aperçu :"))
        self.apercu = QPlainTextEdit()
        self.apercu.setReadOnly(True)
        self.apercu.setFont(police)
        self.apercu.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        disposition.addWidget(self.apercu, 2)

        boutons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        boutons.button(QDialogButtonBox.StandardButton.Ok).setText("Insérer")
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        disposition.addWidget(boutons)

        if self.choix.count():
            self._changer_de_carte(self.choix.currentText())

    # -- favoris -----------------------------------------------------------

    def _remplir_favoris(self) -> None:
        """Recharge la liste déroulante depuis les favoris de la fenêtre."""
        self.favoris.blockSignals(True)
        self.favoris.clear()
        self.favoris.addItem("— aucun —", None)
        for favori in self.fenetre.favoris:
            self.favoris.addItem(f"{favori.nom}   ({favori.alias})", favori.nom)
        self.favoris.blockSignals(False)

    def _favori_courant(self) -> Favori | None:
        nom = self.favoris.currentData()
        return next((f for f in self.fenetre.favoris if f.nom == nom), None)

    def _appliquer_favori(self, _indice: int) -> None:
        """Charge un favori dans le formulaire, après vérification (V3).

        Si les gabarits de la carte ont changé depuis l'enregistrement, on
        charge le mot-clé mais PAS les valeurs, et on dit pourquoi : appliquer
        des valeurs à des colonnes qui ont bougé produirait un deck accepté par
        le starter et faux.
        """
        favori = self._favori_courant()
        if favori is None:
            return

        carte = self.catalogue.par_alias(favori.alias)
        motif = rad_favoris.verifier(favori, carte, self.fenetre.reglages.version_radioss)

        indice = self.choix.findText(favori.alias)
        if indice >= 0:
            self.choix.setCurrentIndex(indice)      # reconstruit le formulaire
        if motif:
            QMessageBox.warning(self, "Favori non applicable", motif)
            self.avertissement.setText(motif)
            return

        self.mot_cle.setText(favori.mot_cle)
        self.avec_commentaires.setChecked(favori.avec_commentaires)

        # Les gabarits proposés peuvent être plus nombreux que ceux du favori
        # (variantes conditionnelles) : on retrouve chacun par son format.
        par_format: dict[str, LigneFavorite] = {
            ligne.format: ligne for ligne in favori.lignes
        }
        for rang, proposee in enumerate(self.lignes):
            enregistree = par_format.get(proposee.gabarit.format)
            if enregistree is None:
                self.cases[rang].setChecked(False)
                continue
            self.cases[rang].setChecked(enregistree.retenue)
            for colonne, saisie in enumerate(self.saisies[rang]):
                valeur = (enregistree.valeurs[colonne]
                          if colonne < len(enregistree.valeurs) else "")
                saisie.setText(valeur)
        self._rafraichir_apercu()

    def _enregistrer_favori(self) -> None:
        """Capture l'état du formulaire sous un nom donné par l'utilisateur."""
        alias = self.choix.currentText().strip()
        if not alias or self.catalogue.par_alias(alias) is None:
            QMessageBox.warning(
                self, "Aucune carte",
                "Choisissez d'abord une carte à enregistrer.",
            )
            return

        defaut = self._favori_courant().nom if self._favori_courant() else alias
        nom, valide = QInputDialog.getText(
            self, "Enregistrer comme favori",
            "Nom du favori (« acier doux », « contact global »…) :",
            text=defaut,
        )
        nom = nom.strip()
        if not valide or not nom:
            return

        favori = Favori(
            nom=nom,
            alias=alias,
            mot_cle=self.mot_cle.text(),
            version_radioss=self.fenetre.reglages.version_radioss,
            avec_commentaires=self.avec_commentaires.isChecked(),
            lignes=[
                LigneFavorite(
                    format=ligne.gabarit.format,
                    valeurs=[saisie.text() for saisie in self.saisies[rang]],
                    retenue=self.cases[rang].isChecked(),
                )
                for rang, ligne in enumerate(self.lignes)
            ],
        )
        if not self.fenetre.enregistrer_favori(favori):
            return
        self._remplir_favoris()
        indice = self.favoris.findData(nom)
        if indice >= 0:
            self.favoris.setCurrentIndex(indice)

    def _retirer_favori(self) -> None:
        favori = self._favori_courant()
        if favori is None:
            return
        reponse = QMessageBox.question(
            self, "Retirer ce favori",
            f"Retirer définitivement « {favori.nom} » ?",
        )
        if reponse != QMessageBox.StandardButton.Yes:
            return
        if self.fenetre.retirer_favori(favori.nom):
            self._remplir_favoris()

    # -- formulaire --------------------------------------------------------

    def _vider_formulaire(self) -> None:
        while self.formulaire.count():
            element = self.formulaire.takeAt(0)
            widget = element.widget()
            if widget is not None:
                widget.deleteLater()
        self.cases.clear()
        self.saisies.clear()

    def _changer_de_carte(self, alias: str) -> None:
        """Reconstruit le formulaire pour le mot-clé choisi."""
        self._vider_formulaire()
        carte = self.catalogue.par_alias(alias)
        if carte is None:
            self.avertissement.setText("")
            self.lignes = []
            self._rafraichir_apercu()
            return

        # Proposition de ligne de mot-clé : la famille et l'alias. L'identifiant
        # reste à la charge de l'utilisateur, RadEdit ne l'invente pas.
        prefixe = f"/{carte.famille}/{alias}" if carte.famille else f"/{alias}"
        self.mot_cle.setText(prefixe + "/")

        self.lignes, avertissement = sequence_proposee(carte)
        self.avertissement.setText(avertissement)

        for indice, ligne in enumerate(self.lignes):
            groupe = QGroupBox()
            vertical = QVBoxLayout(groupe)

            case = QCheckBox(f"Ligne {indice + 1} — {ligne.gabarit.format}")
            case.setChecked(True)
            case.stateChanged.connect(self._rafraichir_apercu)
            self.cases.append(case)
            vertical.addWidget(case)

            if ligne.gabarit.commentaire:
                etiquette = QLabel(ligne.gabarit.commentaire)
                etiquette.setFont(self.police_fixe)
                etiquette.setStyleSheet("color: #5E7A50;")
                vertical.addWidget(etiquette)

            grille = QFormLayout()
            champs_saisie: list[QLineEdit] = []
            for champ in ligne.gabarit.champs:
                saisie = QLineEdit()
                saisie.setMaxLength(champ.largeur)     # garde-fou visuel
                saisie.setPlaceholderText(
                    f"{champ.type}, {champ.largeur} car. — vide = valeur par défaut"
                )
                saisie.textChanged.connect(self._rafraichir_apercu)
                nom = champ.etiquette or champ.nom or f"col. {champ.debut + 1}"
                grille.addRow(nom, saisie)
                champs_saisie.append(saisie)
            self.saisies.append(champs_saisie)
            vertical.addLayout(grille)

            self.formulaire.addWidget(groupe)

        self.formulaire.addStretch(1)
        self._rafraichir_apercu()

    def _lignes_retenues(self) -> list[LigneProposee]:
        """Les lignes cochées, avec les valeurs saisies."""
        retenues = []
        for indice, ligne in enumerate(self.lignes):
            if indice < len(self.cases) and not self.cases[indice].isChecked():
                continue
            valeurs = tuple(saisie.text() for saisie in self.saisies[indice])
            retenues.append(LigneProposee(gabarit=ligne.gabarit, valeurs=valeurs))
        return retenues

    def texte_compose(self) -> str:
        """Le texte à insérer. Peut lever ErreurInsertion (valeur invalide)."""
        return composer(
            self.mot_cle.text(),
            self._lignes_retenues(),
            avec_commentaires=self.avec_commentaires.isChecked(),
        )

    def _rafraichir_apercu(self) -> None:
        """Recompose l'aperçu, en affichant l'erreur au lieu du texte si besoin.

        Une saisie en cours est souvent invalide (« 1E » avant « 1E30 ») : on
        montre le message sans bloquer la frappe. Le contrôle qui compte est
        celui de `accept()`.
        """
        try:
            self.apercu.setPlainText(self.texte_compose())
        except ErreurRadEdit as erreur:
            self.apercu.setPlainText(f"[ {erreur} ]")

    def accept(self) -> None:  # noqa: N802
        if not self.mot_cle.text().strip().startswith("/"):
            QMessageBox.warning(
                self, "Mot-clé incomplet",
                "La ligne de mot-clé doit commencer par « / ».",
            )
            return
        try:
            self.texte_compose()
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Valeur refusée", str(erreur))
            return
        super().accept()


# =============================================================================
# Bibliothèque de matériaux — insertion
# =============================================================================

def _lire_nombre(texte: str) -> float | None:
    """Lit un nombre saisi, virgule décimale acceptée. Vide -> None.

    Lève ValueError sur un texte qui n'est pas un nombre : l'appelant en fait
    un message nommant le champ.
    """
    nu = texte.strip().replace(",", ".")
    if not nu:
        return None
    return float(nu)


def _afficher_nombre(valeur: float | None) -> str:
    """Nombre tel qu'on le montre dans un champ de saisie : court et exact.

    None (cellule facultative vide d'une série, 0.17) s'affiche vide.
    """
    return "" if valeur is None else format(valeur, ".12g")


class BoiteMateriau(QDialog):
    """Compose le bloc d'un matériau de la bibliothèque et le propose à l'insertion.

    L'utilisateur choisit le matériau, la loi, une viscosité additionnelle
    éventuelle (0.17), un critère de rupture éventuel et ses options. Les
    identifiants sont proposés libres ; les unités du deck sont lues dans
    /BEGIN et affichées avec leur origine. Si elles ne peuvent pas l'être, les
    champs restent vides et l'insertion est impossible tant qu'ils ne sont pas
    remplis (M2 de rad_materiaux, U3 de rad_unites).

    Cette classe ne compose rien elle-même : elle appelle rad_materiaux (G1).
    Le résultat, après acceptation, est dans `self.insertion`.
    """

    def __init__(self, parent: "Fenetre", texte_deck: str):
        super().__init__(parent)
        self.fenetre = parent
        self.schema = parent.schema
        self.texte_deck = texte_deck
        self.insertion = None
        self.cases_options: dict[str, QCheckBox] = {}

        self.setWindowTitle("Insérer un matériau")
        self.resize(900, 760)
        police = QFont(parent.reglages.police, parent.reglages.taille_police)
        police.setFixedPitch(True)

        # L'aperçu et la case des commentaires sont créés AVANT les autres
        # champs : remplir les unités ou les identifiants émet des signaux
        # qui rafraîchissent l'aperçu, et il doit déjà exister. (Défaut
        # relevé en 0.10 : l'exception levée dans le signal était seulement
        # imprimée par Qt, sans rien interrompre.)
        self.apercu = QPlainTextEdit()
        self.apercu.setReadOnly(True)
        self.apercu.setFont(police)
        self.apercu.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.avec_commentaires = QCheckBox(
            "Écrire les lignes d'en-tête de colonnes (comme HyperCrash)"
        )
        self.avec_commentaires.setChecked(True)
        self.choix_loi = QComboBox()
        self.choix_viscosite = QComboBox()
        self.choix_rupture = QComboBox()
        self.zone_options = QVBoxLayout()

        disposition = QVBoxLayout(self)
        formulaire = QFormLayout()

        self.choix_materiau = QComboBox()
        for materiau in parent.materiaux:
            self.choix_materiau.addItem(materiau.nom, materiau.nom)
        self.choix_materiau.currentIndexChanged.connect(self._changer_de_materiau)
        formulaire.addRow("Matériau :", self.choix_materiau)

        self.description = QLabel("")
        self.description.setWordWrap(True)
        self.description.setStyleSheet("color: #555555;")
        formulaire.addRow("", self.description)

        self.choix_loi.currentIndexChanged.connect(self._changer_de_loi)
        formulaire.addRow("Loi :", self.choix_loi)

        # G18 : la viscosité est choisie AVANT la rupture, dans l'ordre où les
        # cartes sont écrites (/MAT, /VISC, /FAIL).
        self.choix_viscosite.setToolTip(
            "Viscosité additionnelle (/VISC), écrite juste après le /MAT avec le "
            "même identifiant. LAW42 et LAW62 n'en reçoivent pas : elles ont déjà "
            "leurs propres termes de Prony."
        )
        self.choix_viscosite.currentIndexChanged.connect(self._rafraichir_apercu)
        formulaire.addRow("Viscosité :", self.choix_viscosite)

        self.choix_rupture.currentIndexChanged.connect(self._changer_de_rupture)
        formulaire.addRow("Rupture :", self.choix_rupture)
        formulaire.addRow("Options :", self.zone_options)

        # --- identifiants ---------------------------------------------------
        ids_mat = rad_materiaux.ids_utilises(texte_deck, ("MAT",), avec_type=True)
        ids_fct = rad_materiaux.ids_utilises(
            texte_deck, self.schema.fonction.mots_cles_ids, avec_type=False
        )
        self.id_materiau = QSpinBox()
        self.id_materiau.setRange(1, 999_999_999)
        self.id_materiau.setValue(rad_materiaux.premier_id_libre(ids_mat))
        self.id_materiau.setToolTip(
            "Proposé au-dessus du plus grand identifiant /MAT du fichier. "
            "Le /VISC et le /FAIL reprennent le même identifiant."
        )
        self.id_materiau.valueChanged.connect(self._rafraichir_apercu)
        formulaire.addRow("Identifiant du matériau :", self.id_materiau)

        self.id_courbe = QSpinBox()
        self.id_courbe.setRange(1, 999_999_999)
        # 0.17 : au moins `premier_id` du schéma (convention 7001), et au-dessus
        # du plus grand identifiant de fonction du deck s'il est plus grand.
        self.id_courbe.setValue(rad_materiaux.premier_id_libre(
            ids_fct, a_partir_de=self.schema.fonction.premier_id
        ))
        self.id_courbe.setToolTip(
            "Identifiant de la première /FUNCT générée : au moins "
            f"{self.schema.fonction.premier_id} (rad_materiaux_lois.toml, "
            "[fonction] premier_id), et au-dessus du plus grand identifiant de "
            "fonction ou de table du fichier."
        )
        self.id_courbe.valueChanged.connect(self._rafraichir_apercu)
        formulaire.addRow("Première fonction :", self.id_courbe)

        # --- unités du deck -------------------------------------------------
        rangee = QHBoxLayout()
        self.unites = [QLineEdit(), QLineEdit(), QLineEdit()]
        for saisie, exemple in zip(self.unites, ("Mg", "mm", "s")):
            saisie.setPlaceholderText(exemple)
            saisie.setMaximumWidth(90)
            saisie.textChanged.connect(self._rafraichir_apercu)
            rangee.addWidget(saisie)
        self.origine_unites = QLabel("")
        self.origine_unites.setWordWrap(True)
        rangee.addWidget(self.origine_unites, 1)
        formulaire.addRow("Unités du deck (masse, longueur, temps) :", rangee)
        self._lire_unites_du_deck()

        disposition.addLayout(formulaire)

        self.avec_commentaires.stateChanged.connect(self._rafraichir_apercu)
        disposition.addWidget(self.avec_commentaires)

        disposition.addWidget(QLabel("Aperçu :"))
        disposition.addWidget(self.apercu, 1)

        boutons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        boutons.button(QDialogButtonBox.StandardButton.Ok).setText("Insérer")
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        disposition.addWidget(boutons)

        self._changer_de_materiau()

    # -- état courant --------------------------------------------------------

    def materiau(self):
        """Le matériau choisi, ou None si la bibliothèque est vide."""
        nom = self.choix_materiau.currentData()
        return next((m for m in self.fenetre.materiaux if m.nom == nom), None)

    def _lire_unites_du_deck(self) -> None:
        """Pré-remplit les unités et affiche leur origine (G13).

        Trois cas, du meilleur au moins bon :
          - /BEGIN lisible : ses unités, origine affichée en vert ;
          - /BEGIN illisible mais rad_config.ini déclare des unités par
            défaut : elles sont proposées, en rouge, avec le motif ;
          - ni l'un ni l'autre : champs vides, en rouge.

        Le rouge des deux derniers cas est volontaire : des unités proposées
        par défaut restent une supposition, même quand elle est presque
        toujours juste.
        """
        try:
            unites = lire_begin(self.texte_deck, self.fenetre.catalogue)
        except ErreurRadEdit as erreur:
            self.origine_unites.setStyleSheet("color: #B00020;")
            defaut = self.fenetre.reglages.unites_par_defaut
            if defaut:
                for saisie, code in zip(self.unites, defaut):
                    saisie.setText(code)
                self.origine_unites.setText(
                    f"Non lues dans le fichier ({erreur}) — unités par défaut de "
                    "rad_config.ini proposées. À VÉRIFIER."
                )
            else:
                self.origine_unites.setText(f"Non lues : {erreur}")
            return
        for saisie, code in zip(self.unites, (unites.masse, unites.longueur, unites.temps)):
            saisie.setText(code)
        self.origine_unites.setText(f"Lues dans {unites.origine}.")
        self.origine_unites.setStyleSheet("color: #5E7A50;")

    def systeme_unites(self):
        """Système d'unités saisi. Lève ErreurUnites s'il est incomplet (U3)."""
        masse, longueur, temps = (s.text() for s in self.unites)
        origine = self.origine_unites.text()
        if not origine.startswith("Lues"):
            origine = "hors /BEGIN"
        return systeme_unites(masse, longueur, temps, origine=origine)

    # -- listes dépendantes --------------------------------------------------

    def _changer_de_materiau(self, *_arguments) -> None:
        """Remplit la liste des lois ; celles qui ne sont pas renseignées sont
        affichées grisées, avec ce qui leur manque."""
        materiau = self.materiau()
        self.choix_loi.blockSignals(True)
        self.choix_loi.clear()
        if materiau is not None:
            type_lisible = (self.schema.types[materiau.type].libelle
                            if materiau.type in self.schema.types else "type non précisé")
            self.description.setText(
                " — ".join(x for x in (type_lisible, materiau.description) if x)
            )
            premier_disponible = -1
            for loi in self.schema.modeles_du_genre("loi", materiau.type):
                absents = rad_materiaux.manquants(self.schema, materiau, loi)
                libelle = loi.libelle if not absents else (
                    f"{loi.libelle}   (manque : {', '.join(absents)})"
                )
                self.choix_loi.addItem(libelle, loi.nom)
                rang = self.choix_loi.count() - 1
                if absents:
                    self.choix_loi.model().item(rang).setEnabled(False)
                elif premier_disponible < 0:
                    premier_disponible = rang
            if premier_disponible >= 0:
                self.choix_loi.setCurrentIndex(premier_disponible)
        self.choix_loi.blockSignals(False)
        self._changer_de_loi()

    def _remplir_additionnels(self, liste: QComboBox, genre: str) -> None:
        """Remplit une liste de ruptures ou de viscosités pour la loi choisie.

        Les modèles qui ne s'appliquent pas à la loi, ou dont les éléments
        obligatoires manquent, restent visibles mais grisés, avec la raison
        (G18) : savoir pourquoi un choix n'est pas offert évite de le chercher.
        """
        materiau = self.materiau()
        loi = self.choix_loi.currentData()
        liste.blockSignals(True)
        liste.clear()
        liste.addItem("Aucune", "")
        if materiau is not None:
            for modele in self.schema.modeles_du_genre(genre, materiau.type):
                absents = rad_materiaux.manquants(self.schema, materiau, modele)
                if loi not in modele.lois_compatibles:
                    motif = "ne s'applique pas à cette loi"
                elif absents:
                    motif = "manque : " + ", ".join(absents)
                else:
                    motif = ""
                liste.addItem(modele.libelle + (f"   ({motif})" if motif else ""),
                              modele.nom)
                if motif:
                    liste.model().item(liste.count() - 1).setEnabled(False)
        liste.blockSignals(False)

    def _changer_de_loi(self, *_arguments) -> None:
        """Remplit les listes de viscosités et de critères de rupture."""
        self._remplir_additionnels(self.choix_viscosite, "viscosite")
        self._remplir_additionnels(self.choix_rupture, "rupture")
        self._changer_de_rupture()

    def _changer_de_rupture(self, *_arguments) -> None:
        """Reconstruit les cases d'options de la loi et du critère choisis."""
        while self.zone_options.count():
            element = self.zone_options.takeAt(0)
            if element.widget() is not None:
                # Masquer avant de détruire : sorti de la disposition, le
                # widget resterait affiché en haut à gauche jusqu'à sa
                # destruction effective.
                element.widget().hide()
                element.widget().deleteLater()
        self.cases_options.clear()

        materiau = self.materiau()
        modeles = [self.schema.modeles.get(self.choix_loi.currentData() or "")]
        modeles.append(self.schema.modeles.get(self.choix_rupture.currentData() or ""))
        for modele in (m for m in modeles if m is not None):
            for option in modele.options:
                case = QCheckBox(option.libelle)
                disponible = materiau is not None and rad_materiaux.option_disponible(
                    materiau, option
                )
                case.setEnabled(disponible)
                case.setChecked(disponible)
                if not disponible:
                    case.setToolTip("Éléments obligatoires non renseignés dans la "
                                    "bibliothèque pour ce matériau.")
                case.stateChanged.connect(self._rafraichir_apercu)
                self.cases_options[f"{modele.nom}.{option.nom}"] = case
                self.zone_options.addWidget(case)
        if not self.cases_options:
            self.zone_options.addWidget(QLabel("—"))
        self._rafraichir_apercu()

    # -- composition ---------------------------------------------------------

    def composer(self):
        """Compose le bloc. Lève ErreurRadEdit si c'est impossible."""
        materiau = self.materiau()
        if materiau is None:
            raise ErreurMateriaux("La bibliothèque ne contient aucun matériau.")
        loi = self.choix_loi.currentData()
        if not loi or not self.choix_loi.model().item(
                self.choix_loi.currentIndex()).isEnabled():
            raise ErreurMateriaux(
                "Aucune loi n'est entièrement renseignée pour ce matériau. "
                "Compléter ses paramètres dans la bibliothèque (menu Carte)."
            )
        options = frozenset(n for n, c in self.cases_options.items()
                            if c.isChecked() and c.isEnabled())
        return rad_materiaux.composer_insertion(
            self.schema, self.fenetre.catalogue, materiau, loi,
            self.systeme_unites(), self.id_materiau.value(),
            nom_rupture=self.choix_rupture.currentData() or "",
            options_actives=options,
            id_premiere_courbe=self.id_courbe.value(),
            avec_commentaires=self.avec_commentaires.isChecked(),
            nom_viscosite=self.choix_viscosite.currentData() or "",
        )

    def _rafraichir_apercu(self, *_arguments) -> None:
        """Recompose l'aperçu ; affiche le motif au lieu du texte si besoin."""
        try:
            insertion = self.composer()
        except ErreurRadEdit as erreur:
            self.apercu.setPlainText(f"[ {erreur} ]")
            return
        conflits = rad_materiaux.conflits_d_identifiants(
            self.schema, self.texte_deck, insertion
        )
        entete = f"# ATTENTION : {conflits}\n" if conflits else ""
        self.apercu.setPlainText(entete + insertion.texte)

    def accept(self) -> None:  # noqa: N802
        try:
            insertion = self.composer()
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Insertion impossible", str(erreur))
            return
        conflits = rad_materiaux.conflits_d_identifiants(
            self.schema, self.texte_deck, insertion
        )
        if conflits:
            QMessageBox.warning(
                self, "Identifiant déjà utilisé",
                f"Insertion refusée : {conflits}. Le starter refuserait le deck.",
            )
            return
        self.insertion = insertion
        super().accept()


# =============================================================================
# Bibliothèque de matériaux — éditeur (enregistrement)
# =============================================================================

class BoiteBibliotheque(QDialog):
    """Crée, modifie et supprime les matériaux de la bibliothèque.

    Un onglet par groupe du schéma. Chaque champ porte le libellé du
    paramètre et son unité ; sa description est en bulle d'aide. Les courbes
    se saisissent dans un tableau de points, les séries (0.17) dans un tableau
    de termes (G17).

    Les modifications portent sur une COPIE de la liste. Rien n'est écrit
    avant « Enregistrer », et l'écriture passe par la fenêtre, qui appelle
    rad_materiaux (M1). Quitter avec des modifications demande confirmation.
    L'import (0.18) ajoute à cette copie, l'export écrit les matériaux cochés
    de cette copie (G19).

    Le formulaire est relu dans la copie à chaque changement de matériau et
    avant l'enregistrement ; une valeur illisible bloque l'opération et le
    message nomme le champ, plutôt que de perdre la saisie en silence.
    """

    def __init__(self, parent: "Fenetre"):
        super().__init__(parent)
        self.fenetre = parent
        self.schema = parent.schema
        self.materiaux = copy.deepcopy(parent.materiaux)
        self.courant: str = ""              # nom du matériau affiché
        self.modifie = False
        self._chargement = False            # vrai pendant le remplissage
        self.saisies: dict[str, QLineEdit] = {}
        self.tableaux: dict[str, QTableWidget] = {}       # courbes isolées
        self.tableaux_faisceaux: dict[str, QTableWidget] = {}
        self.tableaux_series: dict[str, QTableWidget] = {}   # 0.17 (G17)
        # Nombres de colonnes admis au collage, par tableau (id Python) : un
        # tableau absent de ce dictionnaire exige toutes ses colonnes.
        self._colonnes_collables: dict[int, tuple[int, ...]] = {}

        self.setWindowTitle("Bibliothèque de matériaux")
        self.resize(1180, 740)      # huit onglets visibles sans flèches
        disposition = QHBoxLayout(self)

        # --- liste des matériaux -------------------------------------------
        gauche = QVBoxLayout()
        self.liste = QListWidget()
        self.liste.currentItemChanged.connect(self._changer_de_selection)
        gauche.addWidget(self.liste, 1)
        for libelle, action in (("Nouveau", self.nouveau), ("Dupliquer", self.dupliquer),
                                ("Supprimer", self.supprimer)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(action)
            gauche.addWidget(bouton)
        # 0.18 (G19) : échange avec d'autres fichiers. Les lambdas évitent que
        # le booléen « checked » de clicked soit pris pour un chemin.
        for libelle, action in (("Importer…", lambda: self.importer()),
                                ("Exporter…", lambda: self.exporter())):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(action)
            gauche.addWidget(bouton)
        disposition.addLayout(gauche, 1)

        # --- fiche ------------------------------------------------------------
        droite = QVBoxLayout()
        entete = QFormLayout()
        self.choix_type = QComboBox()
        for type_materiau in self.schema.types.values():
            self.choix_type.addItem(type_materiau.libelle, type_materiau.nom)
            self.choix_type.setItemData(
                self.choix_type.count() - 1, type_materiau.description,
                Qt.ItemDataRole.ToolTipRole,
            )
        self.choix_type.currentIndexChanged.connect(self._changer_de_type)
        entete.addRow("Type :", self.choix_type)

        self.nom = QLineEdit()
        self.nom.setToolTip("Devient le titre de la carte /MAT (latin-1, une ligne).")
        self.description = QLineEdit()
        self.source = QLineEdit()
        self.source.setToolTip("Origine des valeurs. N'est pas écrit dans le deck.")
        for libelle, saisie in (("Nom :", self.nom), ("Description :", self.description),
                                ("Source :", self.source)):
            saisie.textChanged.connect(self._marquer)
            entete.addRow(libelle, saisie)
        droite.addLayout(entete)

        self.onglets = QTabWidget()
        for groupe in self.schema.groupes:
            self.onglets.addTab(self._onglet(groupe), groupe.libelle)
        droite.addWidget(self.onglets, 1)

        boutons = QHBoxLayout()
        # Ligne d'état (0.18) : compte rendu d'import ou d'export, sans boîte
        # modale à fermer à chaque fois.
        self.etat = QLabel("")
        self.etat.setWordWrap(True)
        boutons.addWidget(self.etat, 1)
        self.bouton_enregistrer = QPushButton("Enregistrer")
        self.bouton_enregistrer.clicked.connect(self.enregistrer)
        boutons.addWidget(self.bouton_enregistrer)
        fermer = QPushButton("Fermer")
        fermer.clicked.connect(self.close)
        boutons.addWidget(fermer)
        droite.addLayout(boutons)
        disposition.addLayout(droite, 3)

        self._remplir_liste()

    # -- construction --------------------------------------------------------

    def _onglet(self, groupe) -> QWidget:
        """Un onglet : un champ par paramètre, un tableau par courbe, faisceau
        ou série."""
        conteneur = QWidget()
        vertical = QVBoxLayout(conteneur)
        grille = QFormLayout()
        for nom in groupe.parametres:
            spec = self.schema.parametres[nom]
            saisie = QLineEdit()
            saisie.setToolTip(spec.description)
            if spec.valeurs_admises:
                saisie.setPlaceholderText(
                    "valeurs : " + ", ".join(str(v) for v in spec.valeurs_admises)
                )
            else:
                saisie.setPlaceholderText("vide = non renseigné")
            saisie.textChanged.connect(self._marquer)
            etiquette = QLabel(f"{spec.libelle}  [{spec.unite}]")
            etiquette.setToolTip(spec.description)
            grille.addRow(etiquette, saisie)
            self.saisies[nom] = saisie
        vertical.addLayout(grille)

        for nom in groupe.courbes:
            spec = self.schema.courbes[nom]
            self.tableaux[nom] = self._tableau_de_points(
                vertical, f"{spec.libelle}  [x : {spec.unite_x} ; y : {spec.unite_y}]",
                spec.description, ["x", "y"],
            )

        for nom in groupe.faisceaux:
            spec = self.schema.faisceaux[nom]
            # Une seule table à trois colonnes plutôt qu'un onglet par courbe :
            # c'est la forme dans laquelle les données arrivent d'un tableur,
            # donc celle qui se colle directement.
            self.tableaux_faisceaux[nom] = self._tableau_de_points(
                vertical,
                f"{spec.libelle}  [{spec.libelle_indice.lower()} : {spec.unite_indice} ; "
                f"x : {spec.unite_x} ; y : {spec.unite_y}]",
                spec.description + "  Une ligne par point ; les points de même "
                f"{spec.libelle_indice.lower()} forment une courbe.",
                [spec.libelle_indice, "x", "y"],
            )

        for nom in groupe.series:
            # G17 : un tableau par série, une ligne par terme. Les en-têtes
            # portent l'unité, et « (facultatif) » quand la colonne peut
            # rester vide.
            spec = self.schema.series[nom]
            entetes = [
                f"{c.libelle} [{c.unite}]" + (" (facultatif)" if c.facultative else "")
                for c in spec.colonnes
            ]
            tableau = self._tableau_de_points(
                vertical, f"{spec.libelle}  — {spec.nombre_max} termes au plus",
                spec.description + "  Une ligne par terme.", entetes,
                libelle_ajout="Ajouter un terme", libelle_retrait="Retirer le terme",
            )
            self.tableaux_series[nom] = tableau
            self._colonnes_collables[id(tableau)] = tuple(
                range(spec.nombre_obligatoires, len(spec.colonnes) + 1)
            )

        vertical.addStretch(1)
        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setWidget(conteneur)
        return defilement

    def _tableau_de_points(self, vertical, titre: str, aide: str,
                           colonnes: list[str], libelle_ajout: str = "Ajouter un point",
                           libelle_retrait: str = "Retirer le point") -> QTableWidget:
        """Un tableau de points (ou de termes) avec son titre et ses trois boutons."""
        etiquette = QLabel(titre)
        etiquette.setToolTip(aide)
        etiquette.setWordWrap(True)
        vertical.addWidget(etiquette)

        tableau = QTableWidget(0, len(colonnes))
        tableau.setHorizontalHeaderLabels(colonnes)
        tableau.setToolTip(aide)
        # Colonnes réparties sur toute la largeur : sinon l'en-tête d'un
        # faisceau (« Vitesse de déformation ») est tronqué, et la moitié
        # droite du tableau reste vide.
        tableau.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tableau.itemChanged.connect(self._marquer)
        vertical.addWidget(tableau, 1)

        rangee = QHBoxLayout()
        for libelle, action in (
            (libelle_ajout, self._ajouter_point),
            (libelle_retrait, self._retirer_point),
            ("Coller depuis un tableur", self.coller_points),
        ):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(lambda _=False, t=tableau, a=action: a(t))
            rangee.addWidget(bouton)
        rangee.addStretch(1)
        vertical.addLayout(rangee)
        return tableau

    def _ajouter_point(self, tableau: QTableWidget) -> None:
        tableau.insertRow(tableau.rowCount())
        self._marquer()

    def _retirer_point(self, tableau: QTableWidget) -> None:
        rang = tableau.currentRow()
        tableau.removeRow(rang if rang >= 0 else tableau.rowCount() - 1)
        self._marquer()

    def coller_points(self, tableau: QTableWidget) -> None:
        """Remplace le contenu d'un tableau par les nombres du presse-papiers (G12).

        Le nombre de colonnes du tableau décide de ce qui est attendu : deux
        pour une courbe, trois pour un faisceau. Pour une série (G17), un bloc
        qui n'a que les premières colonnes est admis, à partir du nombre de
        colonnes obligatoires. Le remplacement est total, pas un ajout : coller
        deux fois de suite ne duplique rien.
        """
        colonnes = self._colonnes_collables.get(id(tableau), (tableau.columnCount(),))
        try:
            lignes = rad_materiaux.lire_tableau_colle(
                QApplication.clipboard().text(), colonnes
            )
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Collage impossible", str(erreur))
            return
        self._remplir_tableau(tableau, lignes)
        self._marquer()

    @staticmethod
    def _remplir_tableau(tableau: QTableWidget, lignes) -> None:
        """Réécrit un tableau de points. Les signaux sont coupés le temps du
        remplissage : sinon chaque cellule déclencherait un `_marquer`.

        Une valeur None (cellule facultative vide d'une série) laisse la
        cellule vide.
        """
        tableau.blockSignals(True)
        tableau.setRowCount(len(lignes))
        for rang, valeurs in enumerate(lignes):
            for colonne, valeur in enumerate(valeurs):
                tableau.setItem(rang, colonne, QTableWidgetItem(_afficher_nombre(valeur)))
        tableau.blockSignals(False)

    def _marquer(self, *_arguments) -> None:
        if not self._chargement:
            self.modifie = True

    # -- liste ---------------------------------------------------------------

    def _remplir_liste(self, selection: str = "") -> None:
        self.liste.blockSignals(True)
        self.liste.clear()
        for materiau in self.materiaux:
            self.liste.addItem(materiau.nom)
        self.liste.blockSignals(False)
        noms = [m.nom for m in self.materiaux]
        cible = selection if selection in noms else (noms[0] if noms else "")
        if cible:
            self.liste.setCurrentRow(noms.index(cible))    # déclenche l'affichage
        else:
            self._afficher(None)

    def _changer_de_selection(self, courant, precedent) -> None:
        """Relit la fiche quittée avant d'afficher la nouvelle."""
        if precedent is not None and self.courant:
            motif = self.relire_formulaire()
            if motif:
                QMessageBox.warning(self, "Valeur illisible", motif)
                self.liste.blockSignals(True)
                self.liste.setCurrentItem(precedent)
                self.liste.blockSignals(False)
                return
        nom = courant.text() if courant is not None else ""
        self._afficher(next((m for m in self.materiaux if m.nom == nom), None))

    def _afficher(self, materiau) -> None:
        """Remplit le formulaire avec un matériau (ou le vide)."""
        self._chargement = True
        self.courant = materiau.nom if materiau else ""
        self.nom.setText(materiau.nom if materiau else "")
        self.description.setText(materiau.description if materiau else "")
        self.source.setText(materiau.source if materiau else "")
        for nom, saisie in self.saisies.items():
            valeur = materiau.valeurs.get(nom) if materiau else None
            saisie.setText(_afficher_nombre(valeur.valeur) if valeur else "")
        for nom, tableau in self.tableaux.items():
            courbe = materiau.courbes.get(nom) if materiau else None
            self._remplir_tableau(tableau, courbe.points if courbe else [])
        for nom, tableau in self.tableaux_faisceaux.items():
            courbes = materiau.faisceaux.get(nom, []) if materiau else []
            self._remplir_tableau(tableau, [
                (courbe.indice.valeur, x, y) for courbe in courbes for x, y in courbe.points
            ])
        for nom, tableau in self.tableaux_series.items():
            spec = self.schema.series[nom]
            termes = materiau.series.get(nom, []) if materiau else []
            # Chaque valeur est montrée dans l'unité de la colonne (M3) : une
            # valeur enregistrée dans une autre unité de même dimension est
            # convertie ; une unité incompatible laisse la cellule vide plutôt
            # que d'afficher un nombre faux (la composition la refusera).
            lignes = []
            for terme in termes:
                ligne = []
                for colonne in spec.colonnes:
                    valeur = terme.get(colonne.nom)
                    try:
                        ligne.append(None if valeur is None else rad_materiaux.valeur_dans_unite(
                            self.schema, valeur, colonne.unite, colonne.libelle))
                    except ErreurRadEdit:
                        ligne.append(None)
                lignes.append(ligne)
            self._remplir_tableau(tableau, lignes)
        self._appliquer_le_type(materiau.type if materiau else "")
        for widget in [self.nom, self.description, self.source, self.onglets,
                       self.choix_type]:
            widget.setEnabled(materiau is not None)
        self._chargement = False

    def _appliquer_le_type(self, type_materiau: str) -> None:
        """Place le sélecteur et masque les onglets des autres types (G14)."""
        self.choix_type.blockSignals(True)
        rang = self.choix_type.findData(type_materiau)
        self.choix_type.setCurrentIndex(max(0, rang))
        self.choix_type.blockSignals(False)

        visibles = {g.nom for g in self.schema.groupes_du_type(type_materiau)}
        for indice, groupe in enumerate(self.schema.groupes):
            self.onglets.setTabVisible(indice, groupe.nom in visibles)
        if not self.onglets.isTabVisible(self.onglets.currentIndex()):
            for indice in range(self.onglets.count()):
                if self.onglets.isTabVisible(indice):
                    self.onglets.setCurrentIndex(indice)
                    break

    def _elements_visibles(self, type_materiau: str) -> set[str]:
        """Noms des éléments (paramètres, courbes, faisceaux, séries) affichés
        pour ce type."""
        visibles: set[str] = set()
        for groupe in self.schema.groupes_du_type(type_materiau):
            visibles |= set(groupe.elements)
        return visibles

    def _valeurs_masquees(self, materiau, type_materiau: str) -> list[str]:
        """Libellés des éléments renseignés qu'un changement de type masquerait."""
        visibles = self._elements_visibles(type_materiau)
        renseignes = (set(materiau.valeurs) | set(materiau.courbes)
                      | {n for n, c in materiau.faisceaux.items() if c}
                      | {n for n, t in materiau.series.items() if t})
        return sorted(self.schema.libelle(nom) for nom in renseignes - visibles)

    def _changer_de_type(self, *_arguments) -> None:
        """Change le type du matériau courant, en avertissant s'il masque des
        valeurs déjà saisies (G14, M8)."""
        if self._chargement or not self.courant:
            return
        nouveau = self.choix_type.currentData()
        materiau = next(m for m in self.materiaux if m.nom == self.courant)
        masquees = self._valeurs_masquees(materiau, nouveau)
        if masquees:
            reponse = QMessageBox.question(
                self, "Changer le type",
                f"{len(masquees)} valeur(s) déjà saisie(s) n'appartiennent pas au "
                f"type « {self.choix_type.currentText()} » : "
                f"{', '.join(masquees[:6])}"
                f"{'…' if len(masquees) > 6 else ''}.\n\n"
                "Elles seront masquées, mais CONSERVÉES dans le fichier : "
                "revenir au type précédent les réaffiche. Continuer ?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reponse != QMessageBox.StandardButton.Yes:
                self._appliquer_le_type(materiau.type)
                return
        materiau.type = nouveau
        self.modifie = True
        self._afficher(materiau)

    # -- lecture du formulaire -----------------------------------------------

    def relire_formulaire(self) -> str:
        """Recopie le formulaire dans le matériau courant. Retourne un motif
        de refus (vide si tout est lisible) ; en cas de refus, rien n'est
        modifié."""
        if not self.courant:
            return ""
        nom = self.nom.text().strip()
        motif = rad_materiaux.controler_nom(nom)
        if motif:
            return motif
        if nom != self.courant and any(m.nom == nom for m in self.materiaux):
            return f"Un matériau s'appelle déjà « {nom} »."

        # Seuls les éléments du type courant sont relus : les autres ne sont
        # pas affichés, donc leurs champs sont vides, et les relire effacerait
        # des valeurs que M8 impose de conserver.
        visibles = self._elements_visibles(self.choix_type.currentData() or "")

        valeurs: dict = {}
        for parametre, saisie in self.saisies.items():
            if parametre not in visibles:
                continue
            spec = self.schema.parametres[parametre]
            try:
                nombre = _lire_nombre(saisie.text())
            except ValueError:
                return f"« {spec.libelle} » : « {saisie.text()} » n'est pas un nombre."
            if nombre is None:
                continue
            motif = rad_materiaux.controler_valeur(self.schema, parametre, nombre)
            if motif:
                return motif
            valeurs[parametre] = rad_materiaux.Valeur(nombre, spec.unite)

        courbes: dict = {}
        for nom_courbe, tableau in self.tableaux.items():
            if nom_courbe not in visibles:
                continue
            spec = self.schema.courbes[nom_courbe]
            points = self._lire_tableau(tableau, spec.libelle, 2)
            if isinstance(points, str):
                return points
            if points:
                courbes[nom_courbe] = rad_materiaux.Courbe(
                    [(x, y) for x, y in points], spec.unite_x, spec.unite_y
                )

        faisceaux: dict = {}
        for nom_faisceau, tableau in self.tableaux_faisceaux.items():
            if nom_faisceau not in visibles:
                continue
            spec = self.schema.faisceaux[nom_faisceau]
            lignes_lues = self._lire_tableau(tableau, spec.libelle, 3)
            if isinstance(lignes_lues, str):
                return lignes_lues
            if not lignes_lues:
                continue
            # Nom distinct de `courbes` (les courbes isolées, lues plus haut) :
            # les confondre avait effacé leur dictionnaire.
            du_faisceau = []
            for indice, points in rad_materiaux.grouper_par_indice(lignes_lues):
                motif = rad_materiaux.controler_points(
                    points, f"{spec.libelle}, {spec.libelle_indice.lower()} {indice:g}"
                )
                if motif:
                    return motif
                du_faisceau.append(rad_materiaux.CourbeIndexee(
                    indice=rad_materiaux.Valeur(indice, spec.unite_indice),
                    points=points, unite_x=spec.unite_x, unite_y=spec.unite_y,
                ))
            faisceaux[nom_faisceau] = du_faisceau

        series: dict = {}
        for nom_serie, tableau in self.tableaux_series.items():
            if nom_serie not in visibles:
                continue
            termes = self._lire_serie(tableau, self.schema.series[nom_serie])
            if isinstance(termes, str):
                return termes
            if termes:
                series[nom_serie] = termes

        materiau = next(m for m in self.materiaux if m.nom == self.courant)
        # Conservées telles quelles : les valeurs des éléments inconnus du
        # schéma (M6) ET celles des autres types, masquées mais gardées (M8).
        inconnues = {k: v for k, v in materiau.valeurs.items()
                     if k not in self.schema.parametres or k not in visibles}
        inconnues_c = {k: v for k, v in materiau.courbes.items()
                       if k not in self.schema.courbes or k not in visibles}
        inconnues_f = {k: v for k, v in materiau.faisceaux.items()
                       if k not in self.schema.faisceaux or k not in visibles}
        inconnues_s = {k: v for k, v in materiau.series.items()
                       if k not in self.schema.series or k not in visibles}
        materiau.nom = nom
        materiau.description = self.description.text().strip()
        materiau.source = self.source.text().strip()
        materiau.valeurs = {**inconnues, **valeurs}
        materiau.courbes = {**inconnues_c, **courbes}
        materiau.faisceaux = {**inconnues_f, **faisceaux}
        materiau.series = {**inconnues_s, **series}
        if nom != self.courant:
            self.courant = nom
            self.materiaux.sort(key=lambda m: m.nom.lower())
            self._remplir_liste(nom)
        return ""

    @staticmethod
    def _lire_tableau(tableau: QTableWidget, libelle: str, colonnes: int):
        """Points d'un tableau, ou un motif de refus (une chaîne).

        Les lignes entièrement vides sont ignorées ; une ligne partiellement
        remplie est un refus, pour ne pas inventer la valeur absente.
        """
        points: list[tuple[float, ...]] = []
        for rang in range(tableau.rowCount()):
            cellules = [tableau.item(rang, c) for c in range(colonnes)]
            textes = [c.text() if c is not None else "" for c in cellules]
            if not any(t.strip() for t in textes):
                continue
            try:
                nombres = [_lire_nombre(t) for t in textes]
            except ValueError:
                return f"« {libelle} », ligne {rang + 1} : nombre illisible."
            if any(n is None for n in nombres):
                return f"« {libelle} », ligne {rang + 1} : toutes les colonnes sont requises."
            points.append(tuple(nombres))
        return points

    @staticmethod
    def _lire_serie(tableau: QTableWidget, spec):
        """Termes d'un tableau de série, ou un motif de refus (une chaîne) (G17).

        Une ligne entièrement vide est ignorée. Dans une ligne commencée, une
        colonne obligatoire vide est un refus ; une colonne facultative vide
        reste absente du terme (M9). Le nombre de termes est contrôlé par
        rad_materiaux, pour que l'éditeur et la composition disent la même
        chose.
        """
        termes: list[dict] = []
        for rang in range(tableau.rowCount()):
            textes = []
            for c in range(len(spec.colonnes)):
                cellule = tableau.item(rang, c)
                textes.append(cellule.text() if cellule is not None else "")
            if not any(t.strip() for t in textes):
                continue
            terme: dict = {}
            for colonne, texte in zip(spec.colonnes, textes):
                try:
                    nombre = _lire_nombre(texte)
                except ValueError:
                    return (f"« {spec.libelle} », ligne {rang + 1}, {colonne.libelle} : "
                            f"« {texte} » n'est pas un nombre.")
                if nombre is None:
                    if not colonne.facultative:
                        return (f"« {spec.libelle} », ligne {rang + 1} : la colonne "
                                f"« {colonne.libelle} » est obligatoire.")
                    continue
                terme[colonne.nom] = rad_materiaux.Valeur(nombre, colonne.unite)
            termes.append(terme)
        motif = rad_materiaux.controler_serie(spec, termes)
        return motif if motif else termes

    # -- actions -------------------------------------------------------------

    def _nom_libre(self, base: str) -> str:
        noms = {m.nom for m in self.materiaux}
        if base not in noms:
            return base
        rang = 2
        while f"{base} ({rang})" in noms:
            rang += 1
        return f"{base} ({rang})"

    def nouveau(self) -> None:
        """Crée un matériau, après avoir demandé son type (G14)."""
        motif = self.relire_formulaire()
        if motif:
            QMessageBox.warning(self, "Valeur illisible", motif)
            return
        types = list(self.schema.types.values())
        libelle, accepte = QInputDialog.getItem(
            self, "Nouveau matériau",
            "Type de matériau :\n(il décide des paramètres à saisir et des lois "
            "proposées à l'insertion)",
            [t.libelle for t in types], 0, False,
        )
        if not accepte:
            return
        type_choisi = next(t.nom for t in types if t.libelle == libelle)
        materiau = rad_materiaux.Materiau(nom=self._nom_libre("Nouveau matériau"),
                                          type=type_choisi)
        self.materiaux = rad_materiaux.ajouter(self.materiaux, materiau)
        self.modifie = True
        self._remplir_liste(materiau.nom)

    def dupliquer(self) -> None:
        motif = self.relire_formulaire()
        if motif or not self.courant:
            if motif:
                QMessageBox.warning(self, "Valeur illisible", motif)
            return
        source = next(m for m in self.materiaux if m.nom == self.courant)
        copie = copy.deepcopy(source)
        copie.nom = self._nom_libre(source.nom + " copie")
        self.materiaux = rad_materiaux.ajouter(self.materiaux, copie)
        self.modifie = True
        self._remplir_liste(copie.nom)

    def supprimer(self) -> None:
        if not self.courant:
            return
        reponse = QMessageBox.question(
            self, "Supprimer ce matériau",
            f"Retirer « {self.courant} » de la bibliothèque ?\n"
            "(Effectif à l'enregistrement.)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reponse != QMessageBox.StandardButton.Yes:
            return
        self.materiaux = rad_materiaux.retirer(self.materiaux, self.courant)
        self.courant = ""
        self.modifie = True
        self._remplir_liste()

    # -- échange avec d'autres fichiers (G19, M1, M11) — 0.18 ----------------

    def _dossier_d_echange(self) -> str:
        """Dossier proposé par les boîtes de fichiers : celui du deck ouvert."""
        document = getattr(self.fenetre, "document", None)
        chemin = getattr(document, "chemin", None)
        return str(Path(chemin).parent) if chemin else ""

    def _signaler(self, texte: str, probleme: bool = False) -> None:
        """Message dans la ligne d'état de la boîte."""
        self.etat.setStyleSheet(f"color: {COULEUR_MOTCLE_INCONNU};" if probleme else "")
        self.etat.setText(texte)

    def exporter(self, chemin: Path | None = None, noms: list[str] | None = None) -> bool:
        """Écrit une sélection de matériaux dans un fichier d'échange (G19, M1).

        Args:
            chemin : fichier cible ; absent, il est demandé (la boîte de
                     fichier fait confirmer le remplacement d'un fichier).
            noms   : matériaux à exporter ; absent, ils sont choisis dans une
                     boîte, le matériau courant coché d'avance.

        Returns:
            True si le fichier a été écrit.
        """
        # La fiche affichée est relue d'abord : on exporte ce qu'on voit.
        motif = self.relire_formulaire()
        if motif:
            QMessageBox.warning(self, "Export impossible", motif)
            return False
        if not self.materiaux:
            QMessageBox.information(self, "Exporter", "La bibliothèque ne contient aucun matériau.")
            return False
        if noms is None:
            boite = BoiteExportMateriaux(self, self.materiaux, self.courant)
            if boite.exec() != QDialog.DialogCode.Accepted:
                return False
            selection = boite.selection()
        else:
            voulus = set(noms)
            selection = [m for m in self.materiaux if m.nom in voulus]
        if not selection:
            QMessageBox.information(self, "Exporter", "Aucun matériau coché : rien à exporter.")
            return False
        if chemin is None:
            proposition = str(Path(self._dossier_d_echange()) / "materiaux_export.json")
            brut, _ = QFileDialog.getSaveFileName(self, "Exporter des matériaux",
                                                  proposition, FILTRE_ECHANGE_MATERIAUX)
            if not brut:
                return False
            chemin = Path(brut)
            if not chemin.suffix:
                chemin = chemin.with_suffix(".json")
        try:
            rad_materiaux.exporter(selection, chemin,
                                   chemin_bibliotheque=self.fenetre.chemin_bibliotheque)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Export impossible", str(erreur))
            return False
        non_enregistre = " (modifications non enregistrées comprises)" if self.modifie else ""
        self._signaler(f"{len(selection)} matériau(x) exporté(s) dans {Path(chemin).name}"
                       f"{non_enregistre}.")
        return True

    def importer(self, chemin: Path | None = None,
                 actions: list[str] | None = None) -> bool:
        """Ajoute à la copie de travail les matériaux d'un fichier d'échange (G19).

        Args:
            chemin  : fichier à lire ; absent, il est demandé.
            actions : une action par matériau lu (constantes IMPORT_* de
                      rad_materiaux) ; absent, elles sont choisies dans la
                      boîte d'import, préremplie avec le plan par défaut (M11).

        Returns:
            True si au moins un matériau a été importé. Rien n'est écrit :
            l'enregistrement reste à faire (G19).
        """
        motif = self.relire_formulaire()
        if motif:
            QMessageBox.warning(self, "Import impossible", motif)
            return False
        if chemin is None:
            brut, _ = QFileDialog.getOpenFileName(self, "Importer des matériaux",
                                                  self._dossier_d_echange(),
                                                  FILTRE_ECHANGE_MATERIAUX)
            if not brut:
                return False
            chemin = Path(brut)
        chemin = Path(chemin)
        if rad_materiaux.est_la_bibliotheque(chemin, self.fenetre.chemin_bibliotheque):
            QMessageBox.information(
                self, "Importer",
                "Ce fichier est la bibliothèque en service : l'importer dans "
                "elle-même ramènerait chaque matériau en double, sous « (importé) ».")
            return False
        try:
            echange = rad_materiaux.lire_echange(self.schema, chemin)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Import impossible", str(erreur))
            return False
        if not echange.materiaux:
            QMessageBox.information(
                self, "Importer",
                f"Aucun matériau lisible dans « {chemin.name} ».\n{echange.avertissement}".strip())
            return False

        lignes = rad_materiaux.planifier_import(self.materiaux, echange.materiaux)
        if actions is None:
            boite = BoiteImportMateriaux(self, lignes, echange.avertissement)
            if boite.exec() != QDialog.DialogCode.Accepted:
                return False
            actions = boite.actions()
        # Sans boîte (tests, appel scripté), l'avertissement de lecture n'est
        # pas montré ici ; les retraits M3 restent signalés dans la ligne
        # d'état, plus bas.
        if len(actions) != len(lignes):
            raise ValueError(f"{len(actions)} action(s) pour {len(lignes)} matériau(x)")
        for ligne, action in zip(lignes, actions):
            ligne.action = action
        try:
            resultat = rad_materiaux.appliquer_import(self.materiaux, lignes)
        except ErreurRadEdit as erreur:
            QMessageBox.warning(self, "Import impossible", str(erreur))
            return False

        importes = len(resultat.ajoutes) + len(resultat.remplaces)
        if not importes:
            self._signaler("Import : aucun matériau retenu.")
            return False
        self.materiaux = resultat.materiaux
        self.modifie = True
        # On affiche le dernier matériau importé : c'est celui qu'on veut
        # vérifier en premier.
        dernier = (resultat.ajoutes + resultat.remplaces)[-1]
        self.courant = ""        # la fiche a déjà été relue : ne pas la relire
        self._remplir_liste(dernier)
        morceaux = [f"{importes} matériau(x) importé(s) depuis {chemin.name}"]
        if resultat.renommes:
            morceaux.append(f"{len(resultat.renommes)} renommé(s) « (importé) »")
        if resultat.remplaces:
            morceaux.append(f"{len(resultat.remplaces)} remplacé(s)")
        if resultat.ignores:
            morceaux.append(f"{resultat.ignores} ignoré(s)")
        texte = ", ".join(morceaux) + ". À enregistrer."
        if echange.retraits:
            texte += (f" {len(echange.retraits)} valeur(s) retirée(s) pour unité "
                      "inconnue ou fausse (M3).")
        self._signaler(texte, probleme=bool(echange.retraits))
        return True

    def enregistrer(self) -> bool:
        """Relit la fiche courante puis écrit la bibliothèque. True si écrit."""
        motif = self.relire_formulaire()
        if motif:
            QMessageBox.warning(self, "Enregistrement impossible", motif)
            return False
        if not self.fenetre.enregistrer_materiaux(self.materiaux):
            return False
        self.modifie = False
        return True

    def closeEvent(self, evenement) -> None:  # noqa: N802
        """Demande confirmation si des modifications ne sont pas enregistrées."""
        if self.modifie:
            reponse = QMessageBox.question(
                self, "Modifications non enregistrées",
                "La bibliothèque a été modifiée. Enregistrer avant de fermer ?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
            )
            if reponse == QMessageBox.StandardButton.Cancel:
                evenement.ignore()
                return
            if reponse == QMessageBox.StandardButton.Save and not self.enregistrer():
                evenement.ignore()
                return
        evenement.accept()

    def reject(self) -> None:  # noqa: D102 — Échap passe par la même confirmation
        self.close()


# =============================================================================
# Boîtes de l'échange de matériaux (G19) — 0.18
# =============================================================================

FILTRE_ECHANGE_MATERIAUX = "Matériaux RadEdit (*.json);;Tous les fichiers (*)"

LIBELLES_IMPORT = {
    rad_materiaux.IMPORT_AJOUTER: "Ajouter",
    rad_materiaux.IMPORT_RENOMMER: "Ajouter sous « (importé) »",
    rad_materiaux.IMPORT_REMPLACER: "Remplacer l'existant",
    rad_materiaux.IMPORT_IGNORER: "Ne pas importer",
}

LIBELLES_ETAT = {
    rad_materiaux.ETAT_NOUVEAU: "Nouveau",
    rad_materiaux.ETAT_NOM_PRIS: "Nom déjà pris dans la bibliothèque",
    rad_materiaux.ETAT_DOUBLON: "Nom en double dans le fichier",
}


class BoiteExportMateriaux(QDialog):
    """Choix des matériaux à exporter : liste cochable, matériau courant coché."""

    def __init__(self, parent: QWidget, materiaux: list, courant: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Exporter des matériaux")
        self.resize(420, 480)
        self._materiaux = list(materiaux)
        disposition = QVBoxLayout(self)
        disposition.addWidget(QLabel("Matériaux à écrire dans le fichier d'échange :"))
        self.liste = QListWidget()
        for materiau in self._materiaux:
            item = QListWidgetItem(materiau.nom)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            # Rien de coché s'il n'y a pas de matériau courant : on ne devine pas.
            item.setCheckState(Qt.CheckState.Checked if materiau.nom == courant
                               else Qt.CheckState.Unchecked)
            self.liste.addItem(item)
        disposition.addWidget(self.liste, 1)
        rangee = QHBoxLayout()
        for libelle, etat in (("Tout cocher", Qt.CheckState.Checked),
                              ("Tout décocher", Qt.CheckState.Unchecked)):
            bouton = QPushButton(libelle)
            bouton.clicked.connect(lambda _=False, e=etat: self.tout(e))
            rangee.addWidget(bouton)
        rangee.addStretch(1)
        disposition.addLayout(rangee)
        valider = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        valider.accepted.connect(self.accept)
        valider.rejected.connect(self.reject)
        disposition.addWidget(valider)

    def tout(self, etat) -> None:
        """Coche ou décoche toute la liste."""
        for rang in range(self.liste.count()):
            self.liste.item(rang).setCheckState(etat)

    def selection(self) -> list:
        """Les matériaux cochés, dans l'ordre de la liste."""
        return [m for rang, m in enumerate(self._materiaux)
                if self.liste.item(rang).checkState() == Qt.CheckState.Checked]


class BoiteImportMateriaux(QDialog):
    """Une ligne par matériau lu : état et action choisie (G19, M11).

    Les actions proposées dépendent de l'état (`actions_possibles` de
    rad_materiaux) ; la première est préselectionnée, et ce n'est jamais
    « Remplacer ». L'avertissement de lecture (valeurs retirées pour unité
    inconnue, entrées illisibles, format plus récent) est affiché au-dessus
    du tableau : on le lit avant de décider.
    """

    def __init__(self, parent: QWidget, lignes: list, avertissement: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Importer des matériaux")
        self.resize(760, 460)
        self._lignes = lignes
        self.choix: list[QComboBox] = []
        disposition = QVBoxLayout(self)
        if avertissement:
            alerte = QLabel(avertissement)
            alerte.setWordWrap(True)
            alerte.setStyleSheet(f"color: {COULEUR_MOTCLE_INCONNU};")
            disposition.addWidget(alerte)
        disposition.addWidget(QLabel(
            "Les matériaux importés s'ajoutent à la liste de l'éditeur. Rien n'est "
            "écrit avant « Enregistrer » ; le fichier importé n'est pas modifié."))
        self.tableau = QTableWidget(len(lignes), 4)
        self.tableau.setHorizontalHeaderLabels(["Matériau", "Type", "État", "Action"])
        self.tableau.verticalHeader().setVisible(False)
        types = parent.schema.types if hasattr(parent, "schema") else {}
        for rang, ligne in enumerate(lignes):
            materiau = ligne.materiau
            for colonne, texte in enumerate((
                materiau.nom,
                types[materiau.type].libelle if materiau.type in types else "(sans type)",
                LIBELLES_ETAT.get(ligne.etat, ligne.etat),
            )):
                item = QTableWidgetItem(texte)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.tableau.setItem(rang, colonne, item)
            choix = QComboBox()
            for action in rad_materiaux.actions_possibles(ligne.etat):
                choix.addItem(LIBELLES_IMPORT[action], action)
            choix.setCurrentIndex(max(0, choix.findData(ligne.action)))
            self.tableau.setCellWidget(rang, 3, choix)
            self.choix.append(choix)
        self.tableau.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tableau.resizeColumnsToContents()
        disposition.addWidget(self.tableau, 1)
        valider = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        valider.button(QDialogButtonBox.StandardButton.Ok).setText("Importer")
        valider.accepted.connect(self.accept)
        valider.rejected.connect(self.reject)
        disposition.addWidget(valider)

    def actions(self) -> list[str]:
        """Action retenue pour chaque ligne, dans l'ordre du plan."""
        return [choix.currentData() for choix in self.choix]


# =============================================================================
# Préférences
# =============================================================================

class BoitePreferences(QDialog):
    """Modifie les réglages de `rad_config.ini` sans ouvrir le fichier.

    Ne couvre QUE les réglages qu'on change à l'usage. Restent hors de portée,
    volontairement :

      - la chaîne des versions RADIOSS, dont l'ordre est piégeux (un tri
        numérique classerait radioss2612 avant radioss2017) et qui demande de
        comprendre le mécanisme d'incréments ;
      - la table des cartes moteur, qui est une liste à rallonge ;
      - les chemins, qu'on ne touche qu'à l'installation.

    Ces trois-là s'éditent dans le `.ini`, où ils sont expliqués. Un dialogue
    qui les exposerait donnerait l'illusion qu'on peut les changer à la légère.

    L'enregistrement passe par rad_reglages, qui modifie le fichier ligne par
    ligne et vérifie qu'il se recharge avant de le remplacer (R2, R4). Les
    commentaires du `.ini` sont donc intacts.

    Les modifications ne prennent effet qu'au REDÉMARRAGE pour la plupart : le
    catalogue, la police et les marges sont construits à l'ouverture de la
    fenêtre. Le dialogue le dit plutôt que de laisser croire au contraire.
    """

    # (valeur dans le .ini, libellé affiché)
    MODES = (
        ("dossier_cache", "Dans un sous-dossier _radedit (invisible pour SimulHub)"),
        ("a_cote", "À côté du fichier"),
        ("effacee_a_la_fermeture", "Dans _radedit, effacée en quittant RadEdit"),
        ("aucune", "Aucune sauvegarde"),
    )

    def __init__(self, parent: "Fenetre"):
        super().__init__(parent)
        self.fenetre = parent
        self.reglages = parent.reglages
        self.setWindowTitle("Préférences")
        self.resize(680, 520)

        disposition = QVBoxLayout(self)
        onglets = QTabWidget()
        onglets.addTab(self._onglet_affichage(), "Affichage")
        onglets.addTab(self._onglet_analyse(), "Analyse")
        onglets.addTab(self._onglet_fichiers(), "Fichiers")
        onglets.addTab(self._onglet_informations(), "Informations")
        disposition.addWidget(onglets)

        self.note = QLabel(
            "La plupart des réglages ne prennent effet qu'au prochain démarrage "
            "de RadEdit."
        )
        self.note.setWordWrap(True)
        self.note.setStyleSheet("color: #666;")
        disposition.addWidget(self.note)

        boutons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        boutons.button(QDialogButtonBox.StandardButton.Ok).setText("Enregistrer")
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        disposition.addWidget(boutons)

    # -- onglets -----------------------------------------------------------

    def _onglet_affichage(self) -> QWidget:
        page = QWidget()
        grille = QFormLayout(page)

        self.police = QLineEdit(self.reglages.police)
        self.police.setToolTip(
            "Police à CHASSE FIXE obligatoire. Avec une police proportionnelle, "
            "la règle de colonnes serait fausse."
        )
        grille.addRow("Police", self.police)

        self.taille = QSpinBox()
        self.taille.setRange(6, 24)
        self.taille.setValue(self.reglages.taille_police)
        grille.addRow("Taille", self.taille)

        self.colonnes_max = QSpinBox()
        self.colonnes_max.setRange(0, 500)
        self.colonnes_max.setValue(self.reglages.colonnes_max)
        self.colonnes_max.setToolTip(
            "Colonne au-delà de laquelle une ligne est signalée comme trop "
            "longue. 0 pour désactiver.\n"
            "Mesuré sur les decks de test d'OpenRADIOSS : 3 lignes sur 111 046 "
            "dépassent 100 colonnes."
        )
        grille.addRow("Colonne limite", self.colonnes_max)

        self.grille_colonnes = QSpinBox()
        self.grille_colonnes.setRange(0, 100)
        self.grille_colonnes.setValue(self.reglages.grille_colonnes)
        self.grille_colonnes.setToolTip(
            "Trait vertical toutes les N colonnes. Les champs RADIOSS font 10 "
            "ou 20 caractères. 0 pour n'avoir que la colonne limite."
        )
        grille.addRow("Grille tous les", self.grille_colonnes)

        self.pas_regle = QSpinBox()
        self.pas_regle.setRange(1, 100)
        self.pas_regle.setValue(self.reglages.pas_regle)
        self.pas_regle.setToolTip(
            "Pas des repères de la règle quand la carte n'est pas décrite."
        )
        grille.addRow("Règle de secours", self.pas_regle)

        self.afficher_fins_de_ligne = QCheckBox(
            "Afficher les fins de ligne (CR, LF)"
        )
        self.afficher_fins_de_ligne.setChecked(self.reglages.afficher_fins_de_ligne)
        self.afficher_fins_de_ligne.setToolTip(
            "L'affichage devient exactement ce que contient le fichier.\n"
            "Utile quand le starter refuse un deck sans raison visible."
        )
        grille.addRow("", self.afficher_fins_de_ligne)

        self.afficher_espaces = QCheckBox("Afficher les espaces")
        self.afficher_espaces.setChecked(self.reglages.afficher_espaces)
        grille.addRow("", self.afficher_espaces)

        self.repli_actif = QCheckBox("Autoriser le repli des cartes")
        self.repli_actif.setChecked(self.reglages.repli_actif)
        grille.addRow("", self.repli_actif)

        self.repli_auto = QSpinBox()
        self.repli_auto.setRange(0, 100000)
        self.repli_auto.setValue(self.reglages.repli_auto)
        self.repli_auto.setToolTip(
            "Une carte de plus de N lignes est repliée dès l'ouverture. C'est "
            "ce qui rend un deck lisible d'un coup d'œil. 0 pour ne rien "
            "replier."
        )
        grille.addRow("Replier au-delà de", self.repli_auto)
        return page

    def _onglet_analyse(self) -> QWidget:
        page = QWidget()
        grille = QFormLayout(page)

        self.analyse_en_fond = QCheckBox("Analyser dans un fil séparé")
        self.analyse_en_fond.setChecked(self.reglages.analyse_en_fond)
        self.analyse_en_fond.setToolTip(
            "Décoché, l'analyse fige la fenêtre le temps du calcul. À ne "
            "décocher que pour diagnostiquer un problème."
        )
        grille.addRow("", self.analyse_en_fond)

        self.delai = QSpinBox()
        self.delai.setRange(0, 5000)
        self.delai.setSingleStep(50)
        self.delai.setSuffix(" ms")
        self.delai.setValue(self.reglages.delai_reanalyse)
        self.delai.setToolTip(
            "Temps d'inactivité avant qu'une modification déclenche une "
            "nouvelle analyse."
        )
        grille.addRow("Délai de réanalyse", self.delai)

        self.seuil_analyse = QSpinBox()
        self.seuil_analyse.setRange(0, 10_000_000)
        self.seuil_analyse.setSingleStep(10000)
        self.seuil_analyse.setSuffix(" lignes")
        self.seuil_analyse.setValue(self.reglages.seuil_analyse)
        self.seuil_analyse.setToolTip(
            "Au-delà de ce nombre de lignes, seuls les mots-clés sont analysés "
            "(six fois plus rapide). Le plan et le repli restent disponibles, "
            "la règle de colonnes retombe au pas fixe. 0 pour toujours faire "
            "l'analyse complète."
        )
        grille.addRow("Analyse rapide au-delà de", self.seuil_analyse)
        return page

    def _onglet_fichiers(self) -> QWidget:
        page = QWidget()
        vertical = QVBoxLayout(page)

        vertical.addWidget(QLabel("Sauvegarde avant chaque enregistrement :"))
        self.mode_sauvegarde = QComboBox()
        for valeur, libelle in self.MODES:
            self.mode_sauvegarde.addItem(libelle, valeur)
        indice = self.mode_sauvegarde.findData(self.reglages.mode_sauvegarde)
        self.mode_sauvegarde.setCurrentIndex(max(0, indice))
        vertical.addWidget(self.mode_sauvegarde)

        avertissement = QLabel(
            "Une seule génération est conservée, écrasée à chaque "
            "enregistrement.\n\n"
            "La sauvegarde sert surtout quand le problème se découvre APRÈS "
            "coup : le starter refuse le deck alors que RadEdit est déjà fermé. "
            "L'effacement à la fermeture supprime le filet précisément à ce "
            "moment-là."
        )
        avertissement.setWordWrap(True)
        avertissement.setStyleSheet("color: #666;")
        vertical.addWidget(avertissement)
        vertical.addStretch(1)
        return page

    def _onglet_informations(self) -> QWidget:
        """Réglages non modifiables ici, affichés pour information.

        Les montrer sans permettre de les changer évite deux choses : chercher
        où ils sont, et croire qu'on peut les modifier sans comprendre le
        mécanisme qu'ils commandent.
        """
        page = QWidget()
        grille = QFormLayout(page)
        for libelle, valeur in (
            ("Fichier de configuration", str(self.reglages.chemin_ini)),
            ("Version RADIOSS ciblée", self.reglages.version_radioss),
            ("Descriptions lues dans", str(self.reglages.cfg_radioss)),
            ("Mots-clés au catalogue", str(self.fenetre.catalogue.alias_connus)),
            ("Favoris enregistrés", str(len(self.fenetre.favoris))),
        ):
            champ = QLineEdit(valeur)
            champ.setReadOnly(True)
            champ.setCursorPosition(0)
            grille.addRow(libelle, champ)

        note = QLabel(
            "La chaîne des versions RADIOSS et la table des cartes moteur "
            "s'éditent dans rad_config.ini, où elles sont expliquées. L'ordre "
            "des versions y est notamment piégeux : il ne doit jamais être "
            "trié."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #666;")
        grille.addRow("", note)
        return page

    # -- enregistrement ----------------------------------------------------

    def accept(self) -> None:  # noqa: N802
        """Écrit les modifications dans le .ini, ou explique pourquoi non (G3)."""
        modifications = [
            ("affichage", "police", self.police.text().strip() or "Consolas"),
            ("affichage", "taille_police", str(self.taille.value())),
            ("affichage", "colonnes_max", str(self.colonnes_max.value())),
            ("affichage", "grille_colonnes", str(self.grille_colonnes.value())),
            ("affichage", "pas_regle", str(self.pas_regle.value())),
            ("affichage", "afficher_fins_de_ligne",
             "oui" if self.afficher_fins_de_ligne.isChecked() else "non"),
            ("affichage", "afficher_espaces",
             "oui" if self.afficher_espaces.isChecked() else "non"),
            ("affichage", "repli_actif",
             "oui" if self.repli_actif.isChecked() else "non"),
            ("affichage", "repli_auto", str(self.repli_auto.value())),
            ("affichage", "analyse_en_fond",
             "oui" if self.analyse_en_fond.isChecked() else "non"),
            ("affichage", "delai_reanalyse", str(self.delai.value())),
            ("affichage", "seuil_analyse", str(self.seuil_analyse.value())),
            ("fichiers", "mode_sauvegarde", self.mode_sauvegarde.currentData()),
        ]
        try:
            definir_valeurs(self.reglages.chemin_ini, modifications)
        except ErreurReglages as erreur:
            QMessageBox.critical(self, "Enregistrement impossible", str(erreur))
            return
        super().accept()


# =============================================================================
# Fenêtre principale
# =============================================================================

class Fenetre(QMainWindow):
    """Fenêtre unique de RadEdit."""

    def __init__(self, reglages, catalogue):
        super().__init__()
        self.reglages = reglages
        self.catalogue = catalogue
        self.deck: Deck | None = None
        self.document: Document | None = None
        self.analyse_perimee = False
        # Numéro de version du tampon, incrémenté à chaque modification. Sert à
        # jeter le résultat d'une analyse devenue périmée (voir TacheAnalyse).
        self._version_texte = 0
        self._tache: TacheAnalyse | None = None
        self._relancer_apres = False
        # Sauvegardes créées PENDANT cette session, pour le mode
        # « effacée à la fermeture ». On n'efface jamais celles d'une session
        # précédente : ce sont peut-être justement celles qu'on cherchera.
        self._sauvegardes_de_la_session: set[Path] = set()

        self.favoris, avertissement_favoris = rad_favoris.charger()

        # Bibliothèque de matériaux (G11) : jamais bloquante.
        self.schema = None
        self.materiaux: list = []
        self.chemin_bibliotheque = (
            reglages.bibliotheque_materiaux
            or rad_materiaux.chemin_bibliotheque_par_defaut()
        )
        avertissement_materiaux = ""
        try:
            self.schema = rad_materiaux.charger_schema(
                reglages.lois_materiaux or rad_materiaux.chemin_schema_par_defaut()
            )
            self.materiaux, avertissement_materiaux = rad_materiaux.charger_bibliotheque(
                self.schema, self.chemin_bibliotheque
            )
        except ErreurRadEdit as erreur:
            avertissement_materiaux = (
                f"{erreur}\n\nLa bibliothèque de matériaux est désactivée ; le reste "
                "de RadEdit fonctionne normalement."
            )

        # Bibliothèque de contacts (G15) : jamais bloquante. `motif_contacts`
        # est vide quand la commande est utilisable.
        self.bibliotheque_contacts = rad_contacts.Bibliotheque()
        self.chemin_contacts = rad_contacts.chemin_par_defaut()
        self.motif_contacts = ""
        avertissement_contacts = ""
        if reglages.contacts is None:
            self.motif_contacts = reglages.motif_contacts
        elif self.schema is None:
            self.motif_contacts = (
                "Le schéma des matériaux est invalide : sa table d'unités sert aussi "
                "aux contacts. Voir le message affiché au démarrage."
            )
        else:
            self.chemin_contacts = (reglages.contacts.bibliotheque
                                    or rad_contacts.chemin_par_defaut())
            self.bibliotheque_contacts, avertissement_contacts = rad_contacts.charger(
                self.chemin_contacts
            )

        self.resize(1250, 820)

        self.editeur = Editeur(reglages)
        self.regle = Regle(self.editeur, self)

        # G6 : réanalyse différée, jamais à chaque frappe.
        self.minuteur = QTimer(self)
        self.minuteur.setSingleShot(True)
        self.minuteur.setInterval(reglages.delai_reanalyse)
        self.minuteur.timeout.connect(self._reanalyser)

        # --- panneau de gauche : plan du fichier ---------------------------
        self.filtre = QLineEdit()
        self.filtre.setPlaceholderText("Filtrer le plan (ex. : MAT)")
        self.filtre.textChanged.connect(self._appliquer_filtre)

        self.plan = QTreeWidget()
        self.plan.setHeaderHidden(True)
        self.plan.currentItemChanged.connect(
            lambda courant, _: self._aller_au_bloc(courant)
        )
        self.plan.itemDoubleClicked.connect(self._replier_depuis_le_plan)

        boutons_repli = QHBoxLayout()
        bouton_replier = QPushButton("Tout replier")
        bouton_replier.clicked.connect(self.tout_replier)
        bouton_deplier = QPushButton("Tout déplier")
        bouton_deplier.clicked.connect(self.tout_deplier)
        boutons_repli.addWidget(bouton_replier)
        boutons_repli.addWidget(bouton_deplier)

        gauche = QWidget()
        disposition_gauche = QVBoxLayout(gauche)
        disposition_gauche.setContentsMargins(4, 4, 4, 4)
        disposition_gauche.addWidget(self.filtre)
        disposition_gauche.addWidget(self.plan)
        disposition_gauche.addLayout(boutons_repli)
        self.bouton_inserer = QPushButton("Insérer une carte…")
        self.bouton_inserer.clicked.connect(self.inserer_carte)
        disposition_gauche.addWidget(self.bouton_inserer)

        # --- panneau de droite : règle + éditeur ---------------------------
        droite = QWidget()
        disposition_droite = QVBoxLayout(droite)
        disposition_droite.setContentsMargins(0, 0, 0, 0)
        disposition_droite.setSpacing(0)
        disposition_droite.addWidget(self.regle)
        disposition_droite.addWidget(self.editeur)

        separateur = QSplitter()
        separateur.addWidget(gauche)
        separateur.addWidget(droite)
        separateur.setStretchFactor(1, 1)
        separateur.setSizes([320, 930])
        self.setCentralWidget(separateur)

        # --- barre d'état ---------------------------------------------------
        self.etat_carte = QLabel("")
        self.etat_champ = QLabel("")
        conteneur = QWidget()
        ligne = QHBoxLayout(conteneur)
        ligne.setContentsMargins(6, 0, 6, 0)
        ligne.addWidget(self.etat_carte, 3)
        ligne.addWidget(self.etat_champ, 2)
        self.statusBar().addPermanentWidget(conteneur, 1)

        self._construire_menu()

        # Signaux de Scintilla. `marginClicked` porte le repli ; `updateUi` est
        # émis à chaque déplacement du curseur, sélection ou défilement.
        self.editeur.marginClicked.connect(self._marge_cliquee)
        self.editeur.updateUi.connect(lambda *_: self._curseur_deplace())
        self.editeur.modified.connect(self._texte_modifie)

        self._rafraichir_titre()
        self.statusBar().showMessage(
            f"Catalogue {reglages.version_radioss} : "
            f"{catalogue.alias_connus} mots-clés connus"
            + (f", {len(self.favoris)} favori(s)" if self.favoris else "")
            + (f", {len(self.materiaux)} matériau(x)" if self.materiaux else "")
        )
        if avertissement_favoris:
            # V4 : la perte des favoris n'empêche pas RadEdit de démarrer, mais
            # elle ne doit pas passer inaperçue.
            QMessageBox.warning(self, "Favoris", avertissement_favoris)
        if avertissement_materiaux:
            QMessageBox.warning(self, "Bibliothèque de matériaux", avertissement_materiaux)
        if avertissement_contacts:
            QMessageBox.warning(self, "Bibliothèque de contacts", avertissement_contacts)

    # -- construction ------------------------------------------------------

    def _construire_menu(self) -> None:
        menu_fichier = self.menuBar().addMenu("&Fichier")
        ouvrir = QAction("&Ouvrir…", self)
        ouvrir.setShortcut("Ctrl+O")
        ouvrir.triggered.connect(self.demander_fichier)
        menu_fichier.addAction(ouvrir)

        self.action_enregistrer = QAction("&Enregistrer", self)
        self.action_enregistrer.setShortcut("Ctrl+S")
        self.action_enregistrer.triggered.connect(self.enregistrer)
        menu_fichier.addAction(self.action_enregistrer)

        menu_fichier.addSeparator()
        quitter = QAction("&Quitter", self)
        quitter.setShortcut("Ctrl+Q")
        quitter.triggered.connect(self.close)
        menu_fichier.addAction(quitter)

        menu_carte = self.menuBar().addMenu("&Carte")
        inserer = QAction("&Insérer une carte…", self)
        inserer.setShortcut("Ctrl+I")
        inserer.triggered.connect(self.inserer_carte)
        menu_carte.addAction(inserer)

        menu_carte.addSeparator()
        self.action_materiau = QAction("Insérer un &matériau…", self)
        self.action_materiau.setShortcut("Ctrl+Shift+I")
        self.action_materiau.triggered.connect(self.inserer_materiau)
        menu_carte.addAction(self.action_materiau)
        self.action_bibliotheque = QAction("&Bibliothèque de matériaux…", self)
        self.action_bibliotheque.triggered.connect(self.ouvrir_bibliotheque)
        menu_carte.addAction(self.action_bibliotheque)
        if self.schema is None:                              # G11
            for action in (self.action_materiau, self.action_bibliotheque):
                action.setEnabled(False)
                action.setToolTip("Schéma des matériaux invalide : voir le message "
                                  "affiché au démarrage.")

        menu_carte.addSeparator()
        self.action_contacts = QAction("Bibliothèque de &contacts…", self)
        self.action_contacts.triggered.connect(self.ouvrir_contacts)
        self.action_inserer_contact = QAction("Insérer un con&tact…", self)
        self.action_inserer_contact.setShortcut("Ctrl+Shift+K")
        self.action_inserer_contact.triggered.connect(self.inserer_contact)
        menu_carte.addAction(self.action_inserer_contact)
        menu_carte.addAction(self.action_contacts)
        if self.motif_contacts:                               # G15
            for action in (self.action_contacts, self.action_inserer_contact):
                action.setEnabled(False)
                action.setToolTip(self.motif_contacts)

        menu_affichage = self.menuBar().addMenu("&Affichage")
        rafraichir = QAction("&Réanalyser le fichier", self)
        rafraichir.setShortcut("F5")
        rafraichir.triggered.connect(self._reanalyser)
        menu_affichage.addAction(rafraichir)
        menu_affichage.addSeparator()
        replier = QAction("Replier / déplier la carte courante", self)
        replier.setShortcut("Ctrl+M")
        replier.triggered.connect(self._basculer_repli_courant)
        menu_affichage.addAction(replier)
        tout_replier = QAction("Tout replier", self)
        tout_replier.triggered.connect(self.tout_replier)
        menu_affichage.addAction(tout_replier)
        tout_deplier = QAction("Tout déplier", self)
        tout_deplier.triggered.connect(self.tout_deplier)
        menu_affichage.addAction(tout_deplier)

        menu_affichage.addSeparator()
        preferences = QAction("&Préférences…", self)
        preferences.triggered.connect(self.ouvrir_preferences)
        menu_affichage.addAction(preferences)

        aide = self.menuBar().addMenu("&Aide")
        a_propos = QAction("À propos", self)
        a_propos.triggered.connect(self._a_propos)
        aide.addAction(a_propos)

    def _a_propos(self) -> None:
        QMessageBox.information(
            self, "RadEdit",
            f"RadEdit {__version__} — éditeur spécialisé pour les fichiers .rad\n\n"
            f"Version RADIOSS ciblée : {self.reglages.version_radioss}\n"
            f"Mots-clés connus : {self.catalogue.alias_connus}\n"
            f"Descriptions lues dans : {self.reglages.cfg_radioss}\n\n"
            "Composant d'édition : Scintilla, via pyside6-scintilla.",
        )

    def _rafraichir_titre(self) -> None:
        nom = self.document.chemin.name if self.document else "(aucun fichier)"
        etoile = " *" if self.editeur.modify() else ""
        perime = "   [analyse en cours…]" if self.analyse_perimee else ""
        self.setWindowTitle(f"RadEdit — {nom}{etoile}{perime}")

    # -- ouverture et enregistrement ---------------------------------------

    def demander_fichier(self) -> None:
        """Boîte d'ouverture. Le dossier proposé est celui du dernier fichier."""
        if not self._confirmer_abandon():
            return
        depart = str(self.document.chemin.parent) if self.document else ""
        chemin, _ = QFileDialog.getOpenFileName(
            self, "Ouvrir un fichier RADIOSS", depart,
            "Fichiers RADIOSS (*.rad *.inc);;Tous les fichiers (*)",
        )
        if chemin:
            self.ouvrir(Path(chemin))

    def ouvrir(self, chemin: Path) -> None:
        """Charge un fichier via rad_fichier, l'analyse et remplit l'interface."""
        try:
            document = lire(chemin)
        except ErreurRadEdit as erreur:                     # G3
            QMessageBox.critical(self, "Ouverture impossible", str(erreur))
            return

        self.document = document
        self.editeur.poser_texte(document.texte)
        # À l'ouverture, l'analyse est faite SANS tâche de fond : le repli
        # automatique en dépend, et il doit être en place avant que la fenêtre
        # s'affiche. Attendre une seconde à l'ouverture est acceptable ; le
        # faire à chaque frappe ne l'était pas.
        self._version_texte += 1
        self._appliquer_analyse(
            analyser_texte(
                document.texte, self.catalogue,
                apparier_les_lignes=not self.reglages.seuil_analyse
                or self.editeur.lineCount() <= self.reglages.seuil_analyse,
            ),
            self._version_texte,
        )
        self._replier_les_gros_blocs()
        self._rafraichir_titre()

        if document.melange:
            # G8 : prévenir tôt, pas au moment d'enregistrer.
            forme = "Windows" if document.fin_de_ligne == "\r\n" else "Unix"
            QMessageBox.warning(
                self, "Fins de ligne mélangées",
                "Ce fichier mélange des fins de ligne Windows et Unix, ce qui "
                "arrive quand plusieurs outils l'ont édité tour à tour.\n\n"
                "Si vous l'enregistrez, RadEdit uniformisera tout le fichier sur "
                f"la forme majoritaire ({forme}). C'est la seule modification "
                "que RadEdit fait sans demande explicite.",
            )

    def enregistrer(self) -> bool:
        """Enregistre le tampon. Retourne True si l'écriture a eu lieu.

        L'écriture passe intégralement par rad_fichier (G2). `texte()` renvoie
        le fichier entier, y compris les blocs repliés (G7).
        """
        if self.document is None:
            QMessageBox.information(self, "Rien à enregistrer", "Aucun fichier ouvert.")
            return False
        try:
            sauvegarde = ecrire(self.document, self.editeur.texte(),
                                mode=self.reglages.mode_sauvegarde)
        except ErreurRadEdit as erreur:                     # G3
            QMessageBox.critical(self, "Enregistrement impossible", str(erreur))
            return False

        self.editeur.setSavePoint()
        self._rafraichir_titre()
        if sauvegarde is None:
            self.statusBar().showMessage("Enregistré (sans sauvegarde).", 8000)
        else:
            self._sauvegardes_de_la_session.add(sauvegarde)
            self.statusBar().showMessage(
                f"Enregistré. État précédent conservé dans « {sauvegarde.name} ».",
                8000,
            )
        return True

    def _confirmer_abandon(self) -> bool:
        """Demande confirmation si le tampon a des modifications (G9)."""
        if not self.editeur.modify():
            return True
        reponse = QMessageBox.question(
            self, "Modifications non enregistrées",
            "Le fichier a été modifié. Enregistrer avant de continuer ?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if reponse == QMessageBox.StandardButton.Save:
            return self.enregistrer()
        return reponse == QMessageBox.StandardButton.Discard

    def closeEvent(self, evenement) -> None:  # noqa: N802
        if not self._confirmer_abandon():
            evenement.ignore()
            return
        # Un QThread encore en cours à la destruction de la fenêtre provoque un
        # avertissement de Qt, voire un plantage. On l'attend.
        if self._tache is not None and self._tache.isRunning():
            self._tache.wait(3000)
        self._effacer_les_sauvegardes_de_la_session()
        evenement.accept()

    def _effacer_les_sauvegardes_de_la_session(self) -> None:
        """Efface les sauvegardes créées pendant cette session, si demandé.

        Uniquement en mode `effacee_a_la_fermeture`, et uniquement les
        sauvegardes que CETTE session a écrites : une sauvegarde laissée par une
        session précédente peut être exactement celle qu'on cherchera un jour.

        Rien n'est effacé si l'utilisateur a annulé la fermeture : cette méthode
        n'est appelée qu'une fois la fermeture acquise.
        """
        if self.reglages.mode_sauvegarde != MODE_EFFACEE:
            return
        for chemin in self._sauvegardes_de_la_session:
            effacer_sauvegarde(chemin)
        self._sauvegardes_de_la_session.clear()

    # -- préférences et favoris --------------------------------------------

    def ouvrir_preferences(self) -> None:
        """Ouvre le dialogue de préférences et signale ce qui a été enregistré.

        Les réglages sont relus dans le `.ini` au prochain démarrage : la police,
        les marges, la grille et le catalogue sont construits à l'ouverture de la
        fenêtre, et les reconstruire à chaud demanderait de tout réinitialiser
        pour un gain douteux.
        """
        boite = BoitePreferences(self)
        if boite.exec() != QDialog.DialogCode.Accepted:
            return
        QMessageBox.information(
            self, "Préférences enregistrées",
            "Les réglages ont été écrits dans rad_config.ini.\n\n"
            "Ils prendront effet au prochain démarrage de RadEdit.",
        )

    def enregistrer_favori(self, favori: Favori) -> bool:
        """Ajoute ou remplace un favori et l'écrit sur disque (G3)."""
        try:
            nouveaux = rad_favoris.ajouter(self.favoris, favori)
            rad_favoris.enregistrer(nouveaux)
        except ErreurRadEdit as erreur:
            QMessageBox.critical(self, "Favori non enregistré", str(erreur))
            return False
        self.favoris = nouveaux
        self.statusBar().showMessage(f"Favori « {favori.nom} » enregistré.", 5000)
        return True

    def retirer_favori(self, nom: str) -> bool:
        """Retire un favori et réécrit le fichier (G3)."""
        try:
            nouveaux = rad_favoris.retirer(self.favoris, nom)
            rad_favoris.enregistrer(nouveaux)
        except ErreurRadEdit as erreur:
            QMessageBox.critical(self, "Favori non retiré", str(erreur))
            return False
        self.favoris = nouveaux
        self.statusBar().showMessage(f"Favori « {nom} » retiré.", 5000)
        return True

    # -- insertion ---------------------------------------------------------

    def inserer_carte(self) -> None:
        """Ouvre la boîte de composition et insère le résultat (G10).

        Le texte est posé à la ligne du curseur : voir `poser_bloc`.
        """
        if self.document is None:
            QMessageBox.information(
                self, "Aucun fichier",
                "Ouvrir un fichier avant d'y insérer une carte.",
            )
            return

        boite = BoiteInsertion(self)
        if boite.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            texte = boite.texte_compose()
        except ErreurRadEdit as erreur:                     # G3
            QMessageBox.critical(self, "Insertion impossible", str(erreur))
            return

        self.poser_bloc(texte)

    def poser_bloc(self, texte: str) -> int:
        """Insère un bloc de cartes à la ligne du curseur (G10, S7).

        Retourne le numéro de ligne (compté à partir de 0) où le bloc commence.
        L'insertion forme une seule action d'annulation : Ctrl+Z retire tout le
        bloc d'un coup. Le curseur est laissé au début du bloc inséré.

        Scintilla compte ses positions en OCTETS, pas en caractères : la
        colonne du curseur se calcule en retranchant la position du début de
        ligne, et non en mesurant du texte. Appelée sur une action explicite
        seulement (G4).
        """
        position_curseur = self.editeur.currentPos()
        courante = self.editeur.lineFromPosition(position_curseur)
        colonne = position_curseur - self.editeur.positionFromLine(courante)
        lignes = self.editeur.texte().split("\n")
        cible = ligne_d_insertion(lignes, courante, colonne)

        self.editeur.beginUndoAction()
        if cible < len(lignes):
            position = self.editeur.positionFromLine(cible)
            self.editeur.insertText(position, texte + "\n")
        else:
            # Après la dernière ligne : on s'assure qu'elle est terminée, pour
            # ne pas coller la carte à la fin d'une ligne de données.
            position = self.editeur.length()
            avant = "" if position == 0 or self.editeur.texte().endswith("\n") else "\n"
            self.editeur.insertText(position, avant + texte + "\n")
            position += len(avant.encode("utf-8"))
            cible = self.editeur.lineFromPosition(position)
        self.editeur.endUndoAction()
        self.editeur.gotoPos(position)
        return cible

    # -- bibliothèque de matériaux -----------------------------------------

    def inserer_materiau(self) -> None:
        """Ouvre la boîte d'insertion de matériau et pose le bloc obtenu."""
        if self.schema is None:
            return
        if self.document is None:
            QMessageBox.information(
                self, "Aucun fichier",
                "Ouvrir un fichier avant d'y insérer un matériau.",
            )
            return
        if not self.materiaux:
            QMessageBox.information(
                self, "Bibliothèque vide",
                "La bibliothèque ne contient aucun matériau. L'ouvrir depuis le "
                "menu Carte pour en créer un.",
            )
            return
        boite = BoiteMateriau(self, self.editeur.texte())
        if boite.exec() != QDialog.DialogCode.Accepted or boite.insertion is None:
            return
        ligne = self.poser_bloc(boite.insertion.texte)
        self.statusBar().showMessage(
            f"Matériau inséré ligne {ligne + 1} (identifiant "
            f"{boite.insertion.id_materiau}).", 8000,
        )

    def ouvrir_bibliotheque(self) -> None:
        """Ouvre l'éditeur de bibliothèque. Il écrit via `enregistrer_materiaux`."""
        if self.schema is None:
            return
        BoiteBibliotheque(self).exec()

    def enregistrer_materiaux(self, materiaux: list) -> bool:
        """Écrit la bibliothèque (M1) et remplace la liste en mémoire (G3)."""
        try:
            rad_materiaux.enregistrer_bibliotheque(materiaux, self.chemin_bibliotheque)
        except ErreurRadEdit as erreur:
            QMessageBox.critical(self, "Bibliothèque non enregistrée", str(erreur))
            return False
        self.materiaux = copy.deepcopy(materiaux)
        self.statusBar().showMessage(
            f"Bibliothèque enregistrée : {len(materiaux)} matériau(x), "
            f"{self.chemin_bibliotheque.name}.", 6000,
        )
        return True

    def ouvrir_contacts(self) -> None:
        """Ouvre l'éditeur de recettes de contact (G15)."""
        if self.motif_contacts:
            QMessageBox.information(self, "Bibliothèque de contacts", self.motif_contacts)
            return
        BoiteContacts(self).exec()

    def inserer_contact(self) -> None:
        """Ouvre l'assistant d'insertion de contact et pose le bloc obtenu (G16)."""
        if self.motif_contacts:
            QMessageBox.information(self, "Insérer un contact", self.motif_contacts)
            return
        if self.document is None:
            QMessageBox.information(self, "Aucun fichier",
                                    "Ouvrir un fichier avant d'y insérer un contact.")
            return
        if not self.bibliotheque_contacts.contacts:
            QMessageBox.information(
                self, "Bibliothèque vide",
                "La bibliothèque de contacts ne contient aucune recette. L'ouvrir "
                "depuis le menu Carte pour en créer ou en importer une.")
            return
        boite = BoiteInsertionContact(self, self.editeur.texte())
        if boite.exec() != QDialog.DialogCode.Accepted or boite.texte is None:
            return
        ligne = self.poser_bloc(boite.texte)
        self.statusBar().showMessage(
            f"Contact « {boite.recette().nom} » inséré ligne {ligne + 1}.", 8000)

    def enregistrer_contacts(self, bibliotheque) -> bool:
        """Écrit la bibliothèque de contacts (K1) et remplace la copie en mémoire (G3)."""
        try:
            rad_contacts.enregistrer(bibliotheque, self.chemin_contacts)
        except ErreurRadEdit as erreur:
            QMessageBox.critical(self, "Bibliothèque de contacts non enregistrée", str(erreur))
            return False
        self.bibliotheque_contacts = copy.deepcopy(bibliotheque)
        self.statusBar().showMessage(
            f"Bibliothèque de contacts enregistrée : {len(bibliotheque.contacts)} "
            f"recette(s), {self.chemin_contacts.name}.", 6000,
        )
        return True

    # -- repli -------------------------------------------------------------

    def _poser_niveaux_de_repli(self) -> None:
        """Donne à Scintilla la structure de repli déduite de l'analyse.

        Chaque ligne de mot-clé devient un en-tête de bloc ; ses lignes de
        données passent au niveau inférieur. Scintilla se charge ensuite de tout
        le reste — symboles, clics, masquage, défilement — en C++.

        C'est l'une des trois seules boucles de ce module portant sur toutes les
        lignes du document (G4). Elle n'a lieu qu'à l'analyse, jamais à un
        repaint. Mesurée à 0,2 s pour 145 000 lignes.
        """
        if self.deck is None:
            return
        editeur = self.editeur
        base = SC_FOLDLEVELBASE
        entete = base | SC_FOLDLEVELHEADERFLAG
        for ligne in self.deck.lignes:
            editeur.setFoldLevel(
                ligne.numero - 1,
                entete if ligne.genre == "motcle" else base + 1,
            )

    def _marge_cliquee(self, position: int, modificateurs: int, marge: int) -> None:
        """Clic dans la marge de repli : bascule le bloc de cette ligne."""
        if marge != MARGE_REPLI:
            return
        self.editeur.toggleFold(self.editeur.lineFromPosition(position))

    def _basculer_repli_courant(self) -> None:
        """Replie ou déplie le bloc contenant le curseur.

        `foldParent` remonte à l'en-tête quand le curseur est dans les données du
        bloc plutôt que sur sa ligne de mot-clé.
        """
        ligne = self.editeur.lineFromPosition(self.editeur.currentPos())
        if not self.editeur.foldLevel(ligne) & SC_FOLDLEVELHEADERFLAG:
            parent = self.editeur.foldParent(ligne)
            if parent < 0:
                return
            ligne = parent
        self.editeur.toggleFold(ligne)

    def tout_replier(self) -> None:
        self.editeur.foldAll(SC_FOLDACTION_CONTRACT)

    def tout_deplier(self) -> None:
        self.editeur.foldAll(SC_FOLDACTION_EXPAND)

    def _replier_les_gros_blocs(self) -> None:
        """Replie d'office les blocs dépassant `repli_auto` lignes de données.

        C'est ce qui rend un deck lisible dès l'ouverture : un /NODE de
        soixante-cinq mille lignes tient sur une ligne et la structure du calcul
        apparaît sans avoir à faire défiler.

        La boucle porte sur les BLOCS, pas sur les lignes : quelques centaines
        d'éléments au plus, même sur un très gros deck (G4).
        """
        seuil = self.reglages.repli_auto
        if not seuil or not self.reglages.repli_actif or self.deck is None:
            return
        replies = 0
        for bloc in self.deck.blocs:
            if bloc.nombre_de_lignes > seuil:
                self.editeur.foldLine(bloc.numero_ligne - 1, SC_FOLDACTION_CONTRACT)
                replies += 1
        if replies:
            self.statusBar().showMessage(
                f"{replies} carte(s) repliée(s) automatiquement "
                f"(plus de {seuil} lignes). Ctrl+M pour déplier celle du curseur."
            )

    # -- plan --------------------------------------------------------------

    def _remplir_plan(self) -> None:
        """Arbre famille → cartes, dans l'ordre d'apparition dans le fichier.

        Le signal de sélection est coupé pendant le remplissage : sinon, chaque
        reconstruction déplacerait le curseur au premier bloc, ce qui rendrait la
        saisie impossible après la première frappe.
        """
        depliees = {
            self.plan.topLevelItem(i).text(0).split(" ")[0]
            for i in range(self.plan.topLevelItemCount())
            if self.plan.topLevelItem(i).isExpanded()
        }

        self.plan.blockSignals(True)
        self.plan.clear()
        if self.deck is not None:
            for famille, blocs in regrouper_par_famille(self.deck):
                parent = QTreeWidgetItem([f"{famille}  ({len(blocs)})"])
                parent.setFlags(parent.flags() & ~Qt.ItemFlag.ItemIsSelectable)
                for bloc in blocs:
                    libelle = f"{bloc.numero_ligne:>6}  {bloc.mot_cle}"
                    if bloc.nombre_de_lignes:
                        libelle += f"   [{bloc.nombre_de_lignes} l.]"
                    enfant = QTreeWidgetItem([libelle])
                    enfant.setData(0, Qt.ItemDataRole.UserRole, bloc.numero_ligne)
                    if not bloc.reconnu:
                        enfant.setForeground(0, QColor(COULEUR_MOTCLE_INCONNU))
                        enfant.setToolTip(
                            0, "Mot-clé absent du catalogue de cette version"
                        )
                    elif bloc.carte is not None and not bloc.carte.decrite:
                        enfant.setToolTip(0, "Carte reconnue, mise en page non décrite")
                    parent.addChild(enfant)
                self.plan.addTopLevelItem(parent)
                parent.setExpanded(famille in depliees or not depliees)
        self.plan.blockSignals(False)
        self._appliquer_filtre(self.filtre.text())

    def _appliquer_filtre(self, motif: str) -> None:
        """Masque les cartes sans le motif, et les familles devenues vides."""
        motif = motif.strip().upper()
        for indice in range(self.plan.topLevelItemCount()):
            parent = self.plan.topLevelItem(indice)
            visibles = 0
            for rang in range(parent.childCount()):
                enfant = parent.child(rang)
                cache = bool(motif) and motif not in enfant.text(0).upper()
                enfant.setHidden(cache)
                visibles += not cache
            parent.setHidden(bool(motif) and visibles == 0)
            if motif and visibles:
                parent.setExpanded(True)

    def _aller_au_bloc(self, element: QTreeWidgetItem | None) -> None:
        """Place le curseur sur la ligne de mot-clé sélectionnée dans le plan.

        `ensureVisibleEnforcePolicy` déplie au besoin le bloc qui la contient :
        sans lui, cliquer dans le plan sur une carte repliée ne montrerait rien.
        """
        if element is None:
            return
        numero = element.data(0, Qt.ItemDataRole.UserRole)
        if numero is None:
            return
        ligne = numero - 1
        self.editeur.ensureVisibleEnforcePolicy(ligne)
        self.editeur.gotoLine(ligne)
        self.editeur.setFocus()

    def _replier_depuis_le_plan(self, element: QTreeWidgetItem, colonne: int) -> None:
        """Un double-clic sur une carte du plan replie ou déplie son bloc."""
        numero = element.data(0, Qt.ItemDataRole.UserRole)
        if numero is not None:
            self.editeur.toggleFold(numero - 1)

    # -- analyse -----------------------------------------------------------

    def _texte_modifie(self, type_modification: int, *_arguments) -> None:
        """Relance le minuteur de réanalyse, si le TEXTE a réellement changé (G6).

        FILTRE INDISPENSABLE. Le signal `modified` de Scintilla se déclenche
        aussi pour un changement de style ou de niveau de repli. Or l'analyse se
        termine en coloriant, ce qui émet à son tour `modified`… et relance une
        analyse. Sans ce filtre, RadEdit s'analyse en boucle indéfiniment, sans
        que l'utilisateur ait touché à quoi que ce soit : mesuré à huit analyses
        en deux secondes et demie sur un fichier de deux lignes.

        Seuls les bits d'insertion et de suppression comptent. Un changement de
        style porte le type 20, dont aucun de ces deux bits n'est posé.

        Le numéro de version est incrémenté ici : c'est lui qui permet ensuite
        de reconnaître un résultat d'analyse devenu périmé.
        """
        if not type_modification & (SC_MOD_INSERTTEXT | SC_MOD_DELETETEXT):
            return
        self._version_texte += 1
        self.minuteur.start()

    def _reanalyser(self) -> None:
        """Lance l'analyse du tampon, en tâche de fond ou non selon le réglage.

        Deux niveaux de détail selon la taille :
          - sous `seuil_analyse`, analyse complète avec appariement de chaque
            ligne : c'est ce qui alimente la règle de colonnes ;
          - au-delà, analyse RAPIDE (mots-clés seuls), six fois plus rapide. Le
            plan et le repli restent disponibles ; seule la règle retombe au pas
            fixe.

        Une seule analyse tourne à la fois. Si le texte change pendant qu'elle
        travaille, on note qu'il faudra recommencer plutôt que de lancer un
        second fil : deux analyses concurrentes sur un gros deck coûteraient
        plus qu'elles ne rapportent.
        """
        texte = self.editeur.texte()
        seuil = self.reglages.seuil_analyse
        lignes = self.editeur.lineCount()
        complete = not seuil or lignes <= seuil

        if not self.reglages.analyse_en_fond:
            # Chemin synchrone, conservé comme secours : si la tâche de fond
            # pose problème, `analyse_en_fond = non` dans le .ini y ramène.
            self._appliquer_analyse(
                analyser_texte(texte, self.catalogue,
                               apparier_les_lignes=complete),
                self._version_texte,
            )
            return

        if self._tache is not None and self._tache.isRunning():
            self._relancer_apres = True
            return

        self.analyse_perimee = True
        self._rafraichir_titre()
        self._tache = TacheAnalyse(texte, self.catalogue, complete,
                                   self._version_texte)
        self._tache.terminee.connect(self._appliquer_analyse)
        self._tache.start()

    def _appliquer_analyse(self, deck: Deck, version: int) -> None:
        """Installe le résultat d'une analyse, s'il est encore d'actualité.

        Appelée dans le fil de l'interface — par le signal de la tâche, ou
        directement en mode synchrone. C'est ici, et seulement ici, qu'on touche
        à Scintilla après une analyse.
        """
        if self._relancer_apres:
            # Le texte a changé pendant l'analyse : ce résultat est périmé.
            self._relancer_apres = False
            self._reanalyser()
            return
        if version != self._version_texte:
            return

        self.deck = deck
        self.analyse_perimee = False
        self._remplir_plan()
        self._poser_niveaux_de_repli()
        self._colorier()

        inconnus = sum(1 for b in deck.blocs if not b.reconnu)
        message = f"{len(deck.blocs)} cartes"
        if inconnus:
            message += f", dont {inconnus} non reconnue(s) — en rouge dans le texte"
        seuil = self.reglages.seuil_analyse
        if seuil and self.editeur.lineCount() > seuil:
            message += (
                f" ; au-delà de {seuil} lignes : mots-clés analysés, "
                "règle de colonnes au pas fixe"
            )
        self.statusBar().showMessage(message)
        self._rafraichir_titre()
        self._curseur_deplace()

    def _colorier(self) -> None:
        """Applique les styles à partir de l'analyse.

        Seules les lignes de mot-clé et de commentaire reçoivent un style ; les
        lignes de données gardent le style par défaut, posé en un seul appel.

        Un mot-clé inconnu apparaît en rouge : c'est probablement le retour le
        plus utile de tout l'outil, puisqu'une faute de frappe dans un nom de
        carte se voit immédiatement au lieu d'attendre le lancement du starter.
        """
        if self.deck is None:
            return
        editeur = self.editeur
        # Remise à zéro du document entier, en un seul appel.
        editeur.startStyling(0, 0)
        editeur.setStyling(editeur.textLength(), STYLE_NORMAL)

        for ligne in self.deck.lignes:
            if ligne.genre == "motcle":
                bloc = self.deck.bloc_de(ligne.numero)
                style = (STYLE_MOTCLE if bloc is not None and bloc.reconnu
                         else STYLE_MOTCLE_INCONNU)
            elif ligne.genre == "commentaire":
                style = STYLE_COMMENTAIRE
            else:
                continue
            debut = editeur.positionFromLine(ligne.numero - 1)
            fin = editeur.lineEndPosition(ligne.numero - 1)
            if fin > debut:
                editeur.startStyling(debut, 0)
                editeur.setStyling(fin - debut, style)

    # -- suivi du curseur --------------------------------------------------

    def appariement_courant(self):
        """L'appariement de la ligne où se trouve le curseur, ou None."""
        if self.deck is None:
            return None
        ligne = self.deck.ligne(self.editeur.ligne_du_curseur())
        return ligne.appariement if ligne else None

    def _curseur_deplace(self) -> None:
        """Met à jour la règle, le surlignage du champ et la barre d'état."""
        self.regle.update()
        self._surligner_champ()

        if self.deck is None:
            self.etat_carte.setText("Fichier non analysé")
            self.etat_champ.setText("")
            return

        numero = self.editeur.ligne_du_curseur()
        colonne = self.editeur.colonne_du_curseur()

        bloc = self.deck.bloc_de(numero)
        if bloc is None:
            self.etat_carte.setText("Hors de toute carte")
            self.etat_champ.setText("")
            return

        if not bloc.reconnu:
            self.etat_carte.setText(f"{bloc.mot_cle} — mot-clé inconnu du catalogue")
            self.etat_champ.setText("")
            return

        carte = bloc.carte
        description = f"{bloc.mot_cle} — {carte.titre or carte.cle}"
        if not carte.complete and carte.motif_incomplet:
            description += f"  ({carte.motif_incomplet})"
        self.etat_carte.setText(description)

        ligne = self.deck.ligne(numero)
        limite = self.reglages.colonnes_max
        if ligne and limite and len(ligne.texte.rstrip()) > limite:
            self.etat_champ.setText(
                f"ligne de {len(ligne.texte.rstrip())} caractères — au-delà de "
                f"{limite} colonnes, le starter lira cette ligne tronquée"
            )
            return

        appariement = ligne.appariement if ligne else None
        if appariement is None:
            # G5 : on dit pourquoi, on n'invente rien.
            if ligne and ligne.genre == "donnees":
                self.etat_champ.setText(
                    f"colonne {colonne + 1} — mise en page non reconnue"
                )
            else:
                self.etat_champ.setText(f"colonne {colonne + 1}")
            return

        champ = appariement.champ_a(colonne)
        if champ is None:
            self.etat_champ.setText(f"colonne {colonne + 1} — hors des champs")
            return

        nom = champ.etiquette or champ.nom or "?"
        texte = f"{nom} — {champ.type}, colonnes {champ.debut + 1} à {champ.fin}"
        if appariement.ambigu:
            texte += "  (plusieurs mises en page possibles)"
        self.etat_champ.setText(texte)

    def _surligner_champ(self) -> None:
        """Colore le fond du champ situé sous le curseur.

        Passe par un indicateur Scintilla, qui se superpose au texte sans le
        modifier ni toucher aux styles de coloration (D1).
        """
        editeur = self.editeur
        editeur.setIndicatorCurrent(INDICATEUR_CHAMP)
        editeur.indicatorClearRange(0, editeur.textLength())

        appariement = self.appariement_courant()
        if appariement is None:
            return
        champ = appariement.champ_a(editeur.colonne_du_curseur())
        if champ is None:
            return

        ligne = editeur.lineFromPosition(editeur.currentPos())
        fin_ligne = editeur.lineEndPosition(ligne)
        # `findColumn` convertit une colonne en position en tenant compte du
        # multi-octets. Indispensable : additionner la colonne au début de ligne
        # donnerait une position fausse dès qu'un accent précède.
        debut = min(editeur.findColumn(ligne, champ.debut), fin_ligne)
        fin = min(editeur.findColumn(ligne, champ.fin), fin_ligne)
        if fin > debut:
            editeur.indicatorFillRange(debut, fin - debut)


# =============================================================================
# Démarrage
# =============================================================================

def demarrer(argv: list[str] | None = None) -> int:
    """Point d'entrée. Un chemin de fichier peut être passé en argument.

    C'est ce qui permet à SimulHub d'appeler RadEdit comme il appelle PrePoMax :
    `pythonw.exe rad_gui.py <fichier.rad>`.
    """
    argv = sys.argv if argv is None else argv
    application = QApplication(argv)

    # G3 : toute erreur de configuration ou de catalogue devient une boîte de
    # dialogue, jamais une trace Python dans une console invisible.
    try:
        reglages = charger_reglages()
        catalogue = charger_catalogue(
            reglages.cfg_radioss,
            reglages.version_radioss,
            reglages.chaine_versions,
            cartes_moteur=reglages.cartes_moteur,
        )
    except ErreurRadEdit as erreur:
        QMessageBox.critical(None, "RadEdit ne peut pas démarrer", str(erreur))
        return 1

    fenetre = Fenetre(reglages, catalogue)
    fenetre.show()

    if len(argv) > 1:
        chemin = Path(argv[1])
        if chemin.is_file():
            fenetre.ouvrir(chemin)

    return application.exec()


if __name__ == "__main__":
    sys.exit(demarrer())
