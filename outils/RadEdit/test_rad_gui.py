"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_gui.py
================================================================================

Ce fichier n'existait pas avant la version 0.5. Jusque-là, l'interface reposait
sur QPlainTextEdit et n'était vérifiée que par le lancement manuel — ce qui a
laissé passer trois gels successifs sur des decks réels.

Scintilla se pilote entièrement par appels, sans souris ni clavier, et Qt sait
tourner sans écran (`QT_QPA_PLATFORM=offscreen`). L'essentiel de l'interface
devient donc testable.

CE QUI EST COUVERT
------------------
  - le chargement d'un fichier et son aller-retour exact à travers l'éditeur,
    qui est l'invariant F1 vu depuis l'interface ;
  - le comptage des colonnes, qui dépend du réglage `setCodePage(65001)` et
    serait faux avec toute autre valeur ;
  - le repli : structure posée, repli automatique, tout replier, tout déplier ;
  - le fait que le repli ne modifie pas le texte (G7) ;
  - le plan du fichier et son filtre.

0.15 : la première /FUNCT d'un matériau est proposée à partir de 7001
(`premier_id` du schéma 0.6) ; trois tests attendaient 31, au-dessus de la
/FUNCT/30 du deck d'essai. Les séries et la viscosité (0.17 de rad_gui) sont
testées dans test_rad_gui_series.py.

CE QUI NE L'EST PAS
-------------------
Les clics, le défilement à la souris, les boîtes de dialogue modales et le rendu
visuel. Il faut toujours lancer RadEdit pour les vérifier.

PRÉREQUIS
---------
PySide6 et pyside6-scintilla doivent être installés. S'ils manquent, tout le
fichier est ignoré plutôt que de faire échouer la suite : le cœur du projet doit
rester testable sur une machine sans interface graphique.

================================================================================
"""

from __future__ import annotations

# Version de ce fichier de tests.
__version__ = "0.20"  # 0.20 (2026-12-21) : choix explicite sans type ; 0.19 (2026-12-19) : QTableWidgetItem importé de PySide6 (plus de rad_gui) ; 0.18 (2026-12-18, lot 6b) : rad_config importé de radcoeur ; 0.17 (2026-12-18) : imports vers radcoeur, chantier R

import os
from pathlib import Path

import pytest

# Sans écran, Qt doit être en mode « offscreen ». À faire AVANT tout import de
# PySide6, sinon Qt tente d'ouvrir un affichage et échoue.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PySide6", reason="interface non installée")
pytest.importorskip("pyside6_scintilla", reason="composant Scintilla non installé")

from PySide6.QtWidgets import QApplication, QTableWidgetItem  # noqa: E402

import rad_gui                                      # noqa: E402
import copy                                                                     # noqa: E402

from radcoeur.rad_cartes import (                                                       # noqa: E402
    Carte,
    Catalogue,
    ErreurRadEdit,
    Gabarit,
    analyser_format,
    nommer_champs,
)
from radcoeur.rad_deck import analyser_texte                   # noqa: E402
from radcoeur.rad_config import Reglages                     # noqa: E402
from radcoeur.rad_fichier import rendre_octets                 # noqa: E402


# =============================================================================
# Contexte minimal
# =============================================================================

@pytest.fixture(autouse=True)
def sans_dialogue(monkeypatch):
    """Neutralise les boîtes de dialogue pendant les tests.

    Une QMessageBox est MODALE : elle attend un clic. Sans écran, elle attend
    indéfiniment et le test ne se termine jamais. C'est ce qui est arrivé la
    première fois que ce fichier a été lancé.

    Les remplacer par des fonctions inertes permet de tester les chemins
    d'erreur — fichier absent, enregistrement sans fichier ouvert — qui sont
    justement ceux qu'on ne pense pas à essayer à la main.
    """
    from PySide6.QtWidgets import QMessageBox

    for nom in ("information", "warning", "critical"):
        monkeypatch.setattr(QMessageBox, nom, staticmethod(lambda *a, **k: None))
    # `question` doit rendre une valeur exploitable : on répond « ne pas
    # enregistrer », le choix qui ne touche à aucun fichier.
    monkeypatch.setattr(
        QMessageBox, "question",
        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard),
    )


@pytest.fixture(autouse=True)
def aucune_exception_dans_les_signaux(monkeypatch):
    """Fait échouer un test si une exception est levée dans un signal Qt.

    PySide6 ne propage pas ces exceptions : il les confie à sys.excepthook,
    qui les imprime, et le test continue et PASSE. C'est ainsi qu'un aperçu
    rafraîchi avant d'exister (0.10) est passé à travers la suite. On les
    collecte ici et on échoue en fin de test.
    """
    import sys
    recues: list[str] = []
    monkeypatch.setattr(sys, "excepthook",
                        lambda genre, valeur, trace: recues.append(f"{genre.__name__}: {valeur}"))
    yield
    assert not recues, "Exception(s) dans un signal Qt : " + " | ".join(recues)


@pytest.fixture(scope="session")
def application():
    """Une seule QApplication pour toute la session : Qt n'en admet pas deux."""
    instance = QApplication.instance() or QApplication([])
    return instance


@pytest.fixture
def reglages(tmp_path) -> Reglages:
    """Réglages fabriqués à la main : aucun `.ini` ni installation OpenRADIOSS.

    Les tests d'interface ne doivent pas dépendre de la présence des `.cfg` :
    c'est déjà couvert par test_rad_cartes.
    """
    return Reglages(
        chemin_ini=tmp_path / "rad_config.ini",
        version_radioss="radioss2026",
        chaine_versions=["radioss41", "radioss2026"],
        cfg_radioss=tmp_path,
        python=tmp_path / "python.exe",
        python_console=tmp_path / "python.exe",
        corpus_essai=None,
        police="Courier New",
        taille_police=10,
        pas_regle=10,
        colonnes_max=100,
        grille_colonnes=10,
        repli_auto=3,
        repli_actif=True,
        seuil_analyse=40000,
        # Analyse synchrone dans les tests : une tâche de fond rendrait chaque
        # vérification dépendante d'un délai, donc intermittente.
        analyse_en_fond=False,
        delai_reanalyse=300,
        mode_sauvegarde="dossier_cache",
        afficher_fins_de_ligne=False,
        afficher_espaces=False,
        # Bibliothèque dans le dossier temporaire : aucun test ne doit lire ni
        # réécrire le rad_materiaux.json livré. Le schéma, lui, est le livré.
        bibliotheque_materiaux=tmp_path / "rad_materiaux.json",
    )


@pytest.fixture
def catalogue() -> Catalogue:
    """Catalogue minuscule, construit sans lire aucun fichier."""
    champs = analyser_format("%20lg%20lg")
    gabarit = Gabarit(
        format="%20lg%20lg",
        champs=nommer_champs(champs, ["MAT_E", "MAT_NU"],
                             "#                  E                  Nu"),
        commentaire="#                  E                  Nu",
    )
    carte = Carte(
        cle="MAT_ELASTO", alias=("PLAS_JOHNS",), famille="MAT",
        chemin_relatif="MAT/matl2.cfg", gabarits=(gabarit,),
    )
    cat = Catalogue(version="test", racine=Path("."))
    cat.cartes[carte.cle] = carte
    cat._par_alias["PLAS_JOHNS"] = carte
    cat._par_famille[("MAT", "PLAS_JOHNS")] = carte
    return cat


@pytest.fixture
def fenetre(application, reglages, catalogue):
    fen = rad_gui.Fenetre(reglages, catalogue)
    yield fen
    fen.close()


DECK = (
    "#---1----|----2----|\n"
    "/MAT/PLAS_JOHNS/1\n"
    "              210000                 .29\n"
    "              190000                 .30\n"
    "/NODE\n"
    "         1          0.\n"
    "         2          1.\n"
    "         3          2.\n"
    "         4          3.\n"
    "         5          4.\n"
)


def poser(fenetre, tmp_path, contenu: str = DECK, nom: str = "essai_0000.rad") -> Path:
    """Écrit un deck sur disque et l'ouvre dans la fenêtre."""
    chemin = tmp_path / nom
    chemin.write_bytes(contenu.encode("latin-1"))
    fenetre.ouvrir(chemin)
    return chemin


# =============================================================================
# Chargement et aller-retour
# =============================================================================

def test_ouverture_charge_le_texte(fenetre, tmp_path):
    poser(fenetre, tmp_path)
    assert fenetre.editeur.lineCount() == 10
    assert fenetre.deck is not None
    assert len(fenetre.deck.blocs) == 2


def test_aller_retour_exact_a_travers_l_editeur(fenetre, tmp_path):
    """F1 vu depuis l'interface : ouvrir puis réécrire ne change rien.

    C'est ce test qui autorise l'enregistrement. S'il casse, désactiver Ctrl+S
    jusqu'à réparation plutôt que livrer.
    """
    chemin = poser(fenetre, tmp_path)
    assert rendre_octets(fenetre.document, fenetre.editeur.texte()) == chemin.read_bytes()


def test_aller_retour_avec_fins_de_ligne_windows(fenetre, tmp_path):
    """Cas limite : un deck écrit sous Windows ne doit pas être converti."""
    chemin = poser(fenetre, tmp_path, DECK.replace("\n", "\r\n"))
    assert rendre_octets(fenetre.document, fenetre.editeur.texte()) == chemin.read_bytes()


def test_ouverture_d_un_fichier_absent_ne_leve_rien(fenetre, tmp_path):
    """G3 : l'interface ne laisse jamais remonter d'exception."""
    fenetre.ouvrir(tmp_path / "absent.rad")     # ne doit pas lever


# =============================================================================
# Colonnes — dépend de setCodePage(65001)
# =============================================================================

def test_colonne_compte_les_caracteres_pas_les_octets(fenetre, tmp_path):
    """Le point délicat de tout le module.

    Le binding encode en UTF-8 ; avec `setCodePage(0)`, Scintilla compterait
    séparément les deux octets d'un « è » et décalerait toutes les colonnes
    suivantes. Avec 65001, il compte les caractères, ce qui correspond aux
    octets du fichier latin-1 — donc à ce que compte RADIOSS.
    """
    poser(fenetre, tmp_path, "/MAT/PLAS_JOHNS/1\nacier tr\xe8s ductile\n")
    editeur = fenetre.editeur
    fin = editeur.lineEndPosition(1)
    assert editeur.column(fin) == 18        # 18 caractères, et non 19 octets


def test_champ_sous_le_curseur_identifie(fenetre, tmp_path):
    """La règle de colonnes doit nommer le bon champ à la bonne position."""
    poser(fenetre, tmp_path)
    editeur = fenetre.editeur
    # Colonne 25 de la ligne 3 : dans le second champ, « Nu » (colonnes 21 à 40).
    editeur.gotoPos(editeur.findColumn(2, 25))
    fenetre._curseur_deplace()
    assert "Nu" in fenetre.etat_champ.text()
    assert "21 to 40" in fenetre.etat_champ.text()


def test_curseur_hors_de_toute_carte(fenetre, tmp_path):
    """Cas limite : le curseur sur une ligne précédant tout mot-clé."""
    poser(fenetre, tmp_path)
    fenetre.editeur.gotoLine(0)             # la ligne de commentaire initiale
    fenetre._curseur_deplace()
    assert "Outside any card" in fenetre.etat_carte.text()


# =============================================================================
# Repli
# =============================================================================

def test_niveaux_de_repli_poses(fenetre, tmp_path):
    """Une ligne de mot-clé doit être marquée comme en-tête de bloc."""
    poser(fenetre, tmp_path)
    entete = rad_gui.SC_FOLDLEVELHEADERFLAG
    assert fenetre.editeur.foldLevel(1) & entete      # /MAT
    assert fenetre.editeur.foldLevel(4) & entete      # /NODE
    assert not fenetre.editeur.foldLevel(2) & entete  # ligne de données


def test_repli_automatique_des_gros_blocs(fenetre, tmp_path):
    """`repli_auto` vaut 3 dans ces tests : seul /NODE (5 lignes) est replié."""
    poser(fenetre, tmp_path)
    editeur = fenetre.editeur
    assert editeur.lineVisible(4)          # la ligne /NODE reste visible
    assert not editeur.lineVisible(5)      # ses données sont masquées
    assert editeur.lineVisible(2)          # /MAT, trop petit, reste déplié


def test_repli_ne_modifie_pas_le_texte(fenetre, tmp_path):
    """G7 : l'invariant qui garantit qu'un bloc replié n'est pas perdu."""
    chemin = poser(fenetre, tmp_path)
    fenetre.tout_replier()
    assert rendre_octets(fenetre.document, fenetre.editeur.texte()) == chemin.read_bytes()


def test_tout_replier_puis_tout_deplier(fenetre, tmp_path):
    poser(fenetre, tmp_path)
    editeur = fenetre.editeur
    fenetre.tout_replier()
    assert not editeur.lineVisible(2)
    fenetre.tout_deplier()
    assert all(editeur.lineVisible(i) for i in range(editeur.lineCount()))


def test_repli_desactivable(application, reglages, catalogue, tmp_path):
    """`repli_actif = non` doit couper le repli automatique."""
    reglages.repli_actif = False
    fen = rad_gui.Fenetre(reglages, catalogue)
    try:
        poser(fen, tmp_path)
        assert fen.editeur.lineVisible(5)   # /NODE reste déplié
    finally:
        fen.close()


def test_basculer_repli_depuis_une_ligne_de_donnees(fenetre, tmp_path):
    """Ctrl+M doit remonter à l'en-tête quand le curseur est dans les données."""
    poser(fenetre, tmp_path)
    fenetre.tout_deplier()
    fenetre.editeur.gotoLine(2)             # une ligne de données de /MAT
    fenetre._basculer_repli_courant()
    assert not fenetre.editeur.lineVisible(2)


# =============================================================================
# Plan du fichier
# =============================================================================

def test_plan_regroupe_par_famille(fenetre, tmp_path):
    poser(fenetre, tmp_path)
    familles = [fenetre.plan.topLevelItem(i).text(0).split(" ")[0]
                for i in range(fenetre.plan.topLevelItemCount())]
    assert familles == ["MAT", "NODE"]


def test_filtre_du_plan(fenetre, tmp_path):
    poser(fenetre, tmp_path)
    fenetre.filtre.setText("MAT")
    caches = [fenetre.plan.topLevelItem(i).isHidden()
              for i in range(fenetre.plan.topLevelItemCount())]
    assert caches == [False, True]


def test_plan_vide_sur_fichier_sans_carte(fenetre, tmp_path):
    """Cas limite : un fichier sans aucune ligne de mot-clé."""
    poser(fenetre, tmp_path, "# rien que des commentaires\n# et encore\n")
    assert fenetre.plan.topLevelItemCount() == 0


# =============================================================================
# Coloration
# =============================================================================

def test_mot_cle_inconnu_colore_differemment(fenetre, tmp_path):
    """Le retour le plus utile de l'outil : une faute de frappe se voit."""
    poser(fenetre, tmp_path, "/MAT/PLAS_JOHNS/1\n/MAT/PLAS_JOHNZ/2\n")
    editeur = fenetre.editeur
    assert editeur.styleAt(editeur.positionFromLine(0)) == rad_gui.STYLE_MOTCLE
    assert editeur.styleAt(editeur.positionFromLine(1)) == rad_gui.STYLE_MOTCLE_INCONNU


def test_commentaire_colore(fenetre, tmp_path):
    poser(fenetre, tmp_path)
    editeur = fenetre.editeur
    assert editeur.styleAt(editeur.positionFromLine(0)) == rad_gui.STYLE_COMMENTAIRE


# =============================================================================
# Enregistrement
# =============================================================================

def test_enregistrer_ecrit_et_sauvegarde(fenetre, tmp_path):
    chemin = poser(fenetre, tmp_path)
    fenetre.editeur.insertText(0, "# ajout\n")
    assert fenetre.enregistrer() is True
    assert chemin.read_bytes().startswith(b"# ajout")
    assert (tmp_path / "_radedit" / "essai_0000.rad.sauvegarde").exists()


def test_enregistrer_sans_fichier_ouvert(fenetre):
    """Cas limite : Ctrl+S avant toute ouverture ne doit rien casser."""
    assert fenetre.enregistrer() is False


# =============================================================================
# Grille de colonnes et alignement
# =============================================================================

def test_style_par_defaut_configure(fenetre):
    """Le piège de la version 0.6 : STYLE_DEFAULT laissé sur la police système.

    Scintilla place le trait de colonne limite et la grille d'après la largeur
    du caractère de STYLE_DEFAULT, pas d'après celle du texte. Sans cette
    configuration, le trait de la colonne 100 se dessinait vers la colonne 40.
    """
    editeur = fenetre.editeur
    assert editeur.textWidth(rad_gui.STYLE_DEFAULT, "0") == editeur.textWidth(0, "0")


def test_largeur_de_caractere_non_nulle(fenetre):
    """La règle divise par cette largeur : zéro la ferait disparaître."""
    assert fenetre.editeur.largeur_de_caractere() > 0


def test_grille_de_colonnes_en_mode_multiple(fenetre):
    """La grille exige le mode multi-edge ; le mode simple n'affiche qu'un trait."""
    assert fenetre.editeur.edgeMode() == rad_gui.EDGE_MULTILINE


def test_grille_desactivable(application, reglages, catalogue):
    """`grille_colonnes = 0` doit laisser le seul trait de la colonne limite."""
    reglages.grille_colonnes = 0
    fen = rad_gui.Fenetre(reglages, catalogue)
    try:
        assert fen.editeur.edgeMode() == rad_gui.EDGE_MULTILINE
    finally:
        fen.close()


def test_aucune_grille_ni_limite(application, reglages, catalogue):
    """Cas limite : les deux réglages à zéro désactivent tout tracé."""
    reglages.grille_colonnes = 0
    reglages.colonnes_max = 0
    fen = rad_gui.Fenetre(reglages, catalogue)
    try:
        assert fen.editeur.edgeMode() == rad_gui.EDGE_NONE
    finally:
        fen.close()


# =============================================================================
# Analyse en tâche de fond
# =============================================================================

def test_resultat_perime_est_rejete(fenetre, tmp_path):
    """Le piège central de la tâche de fond.

    Pendant qu'une analyse travaille, l'utilisateur continue de taper. Le deck
    rendu décrit alors un texte qui n'existe plus, et l'appliquer placerait les
    repères de colonnes sur les mauvaises lignes.
    """
    poser(fenetre, tmp_path)
    deck_actuel = fenetre.deck
    perime = analyser_texte("/AUTRE\n", fenetre.catalogue)
    fenetre._appliquer_analyse(perime, fenetre._version_texte - 1)
    assert fenetre.deck is deck_actuel      # le résultat périmé a été ignoré


def test_resultat_a_jour_est_applique(fenetre, tmp_path):
    poser(fenetre, tmp_path)
    neuf = analyser_texte("/MAT/PLAS_JOHNS/9\n", fenetre.catalogue)
    fenetre._appliquer_analyse(neuf, fenetre._version_texte)
    assert fenetre.deck is neuf


def test_analyse_en_fond_donne_le_meme_resultat(application, reglages, catalogue,
                                                tmp_path):
    """Le fil séparé ne doit rien changer au résultat, seulement au moment.

    `analyser_texte` est une fonction pure : c'est ce qui autorise son exécution
    dans un autre fil. Ce test le vérifie plutôt que de le supposer.
    """
    reglages.analyse_en_fond = True
    fen = rad_gui.Fenetre(reglages, catalogue)
    try:
        chemin = poser(fen, tmp_path)
        attendu = analyser_texte(chemin.read_text(encoding="latin-1"), catalogue)
        assert [b.mot_cle for b in fen.deck.blocs] == [b.mot_cle for b in attendu.blocs]
    finally:
        fen.close()


def test_le_texte_reste_intact_pendant_l_analyse(fenetre, tmp_path):
    """L'analyse ne doit jamais toucher au tampon (D1)."""
    chemin = poser(fenetre, tmp_path)
    avant = fenetre.editeur.texte()
    fenetre._reanalyser()
    assert fenetre.editeur.texte() == avant
    assert rendre_octets(fenetre.document, fenetre.editeur.texte()) == chemin.read_bytes()


def test_la_coloration_ne_relance_pas_l_analyse(fenetre, tmp_path):
    """Le défaut le plus vicieux rencontré sur ce module.

    L'analyse se termine en coloriant, la coloration émet `modified`, et
    `modified` relançait l'analyse : RadEdit s'analysait en boucle sans que
    l'utilisateur touche à rien. Mesuré à huit analyses en deux secondes et
    demie avant correction.
    """
    poser(fenetre, tmp_path)
    version = fenetre._version_texte
    fenetre._colorier()
    assert fenetre._version_texte == version


def test_une_vraie_frappe_relance_bien_l_analyse(fenetre, tmp_path):
    """Le pendant du test précédent : le filtre ne doit pas tout bloquer."""
    poser(fenetre, tmp_path)
    version = fenetre._version_texte
    fenetre.editeur.insertText(0, "# ajout\n")
    assert fenetre._version_texte > version


# =============================================================================
# Favoris et préférences dans l'interface
# =============================================================================

def test_boite_insertion_liste_les_favoris(fenetre, tmp_path, monkeypatch):
    """Les favoris de la fenêtre doivent apparaître dans la boîte Ctrl+I."""
    import rad_favoris
    from rad_favoris import Favori, LigneFavorite

    monkeypatch.setattr(rad_favoris, "enregistrer", lambda *a, **k: None)
    fenetre.favoris = [Favori(
        nom="acier doux", alias="PLAS_JOHNS", mot_cle="/MAT/PLAS_JOHNS/1",
        version_radioss="radioss2026",
        lignes=[LigneFavorite(format="%20lg%20lg", valeurs=["210000", ".29"])],
    )]
    boite = rad_gui.BoiteInsertion(fenetre)
    try:
        libelles = [boite.favoris.itemText(i) for i in range(boite.favoris.count())]
        assert any("acier doux" in libelle for libelle in libelles)
    finally:
        boite.close()


def test_favori_applique_remplit_le_formulaire(fenetre, tmp_path, monkeypatch):
    """Le service rendu : rappeler une carte avec toutes ses valeurs."""
    import rad_favoris
    from rad_favoris import Favori, LigneFavorite

    monkeypatch.setattr(rad_favoris, "enregistrer", lambda *a, **k: None)
    fenetre.favoris = [Favori(
        nom="acier doux", alias="PLAS_JOHNS", mot_cle="/MAT/PLAS_JOHNS/7",
        version_radioss="radioss2026",
        lignes=[LigneFavorite(format="%20lg%20lg", valeurs=["210000", ".29"])],
    )]
    boite = rad_gui.BoiteInsertion(fenetre)
    try:
        boite.favoris.setCurrentIndex(boite.favoris.findData("acier doux"))
        boite._appliquer_favori(0)
        assert boite.mot_cle.text() == "/MAT/PLAS_JOHNS/7"
        assert boite.saisies[0][0].text() == "210000"
        assert boite.saisies[0][1].text() == ".29"
        # Et le texte composé place bien les valeurs aux bonnes colonnes.
        assert "210000".rjust(20) in boite.texte_compose()
    finally:
        boite.close()


def test_favori_aux_gabarits_perimes_n_applique_pas_les_valeurs(fenetre, monkeypatch):
    """V3 vu depuis l'interface : le mot-clé est chargé, pas les valeurs.

    Appliquer des valeurs à des colonnes qui ont bougé produirait un deck
    accepté par le starter et faux.
    """
    import rad_favoris
    from rad_favoris import Favori, LigneFavorite

    monkeypatch.setattr(rad_favoris, "enregistrer", lambda *a, **k: None)
    fenetre.favoris = [Favori(
        nom="ancien", alias="PLAS_JOHNS", mot_cle="/MAT/PLAS_JOHNS/1",
        version_radioss="radioss2017",
        lignes=[LigneFavorite(format="%10d%10d%10d", valeurs=["1", "2", "3"])],
    )]
    boite = rad_gui.BoiteInsertion(fenetre)
    try:
        boite.favoris.setCurrentIndex(boite.favoris.findData("ancien"))
        boite._appliquer_favori(0)
        assert "mauvaises colonnes" in boite.avertissement.text()
        assert all(s.text() == "" for s in boite.saisies[0])
    finally:
        boite.close()


def test_preferences_enregistrent_dans_le_ini(fenetre, tmp_path):
    """Le dialogue doit écrire dans le .ini, sans en détruire les commentaires."""
    from radcoeur.rad_config import charger

    chemin = tmp_path / "rad_config.ini"
    chemin.write_text(
        "; commentaire a preserver\n"
        "[general]\nversion = 0.9\nversion_radioss = radioss2026\n\n"
        "[chemins]\ncfg_radioss = {radedit}/cfg\n\n"
        "[versions]\nchaine =\n    radioss41\n    radioss2026\n\n"
        "[affichage]\ntaille_police = 11\n\n"
        "[fichiers]\nmode_sauvegarde = dossier_cache\n",
        encoding="utf-8",
    )
    fenetre.reglages.chemin_ini = chemin

    boite = rad_gui.BoitePreferences(fenetre)
    try:
        boite.taille.setValue(15)
        boite.mode_sauvegarde.setCurrentIndex(boite.mode_sauvegarde.findData("aucune"))
        boite.accept()
    finally:
        boite.close()

    assert "; commentaire a preserver" in chemin.read_text(encoding="utf-8")
    relus = charger(chemin)
    assert relus.taille_police == 15
    assert relus.mode_sauvegarde == "aucune"


def test_sauvegarde_effacee_a_la_fermeture(application, reglages, catalogue, tmp_path):
    """Seules les sauvegardes de LA SESSION sont effacées."""
    from radcoeur.rad_fichier import MODE_EFFACEE

    reglages.mode_sauvegarde = MODE_EFFACEE
    fen = rad_gui.Fenetre(reglages, catalogue)
    try:
        poser(fen, tmp_path)
        fen.editeur.insertText(0, "# ajout\n")
        fen.enregistrer()
        sauvegarde = tmp_path / "_radedit" / "essai_0000.rad.sauvegarde"
        assert sauvegarde.is_file()
        # Une sauvegarde d'une session précédente, qu'on ne doit pas toucher.
        temoin = tmp_path / "_radedit" / "autre.rad.sauvegarde"
        temoin.write_bytes(b"session precedente\n")

        fen._effacer_les_sauvegardes_de_la_session()
        assert not sauvegarde.exists()
        assert temoin.is_file()
    finally:
        fen.close()


# =============================================================================
# Fins de ligne — non-régression du bug qui a corrompu un deck
# =============================================================================

def test_editeur_en_mode_lf(fenetre):
    """La correction de fond, vue depuis l'interface.

    Sous Windows, Scintilla est en CRLF par défaut. Le tampon, lui, est en
    « \\n ». Chaque touche Entrée insérait donc un « \\r\\n » qui devenait
    « \\r\\r\\n » à l'enregistrement, invisible à l'écran.
    """
    assert fenetre.editeur.eOLMode() == rad_gui.SC_EOL_LF


def test_frappe_d_entree_n_introduit_pas_de_cr(fenetre, tmp_path):
    """Le geste exact qui déclenchait le bug."""
    poser(fenetre, tmp_path)
    fenetre.editeur.gotoLine(1)
    fenetre.editeur.newLine()                 # ce que fait la touche Entrée
    assert "\r" not in fenetre.editeur.texte()
    assert fenetre.editeur.contient_des_fins_de_ligne_etrangeres() is False


def test_aller_retour_apres_une_frappe_d_entree(fenetre, tmp_path):
    """Le fichier écrit doit contenir exactement une ligne de plus."""
    chemin = poser(fenetre, tmp_path, DECK.replace("\n", "\r\n"))
    avant = chemin.read_bytes().count(b"\r\n")
    fenetre.editeur.gotoLine(1)
    fenetre.editeur.newLine()
    fenetre.enregistrer()
    octets = chemin.read_bytes()
    assert b"\r\r\n" not in octets           # le défaut d'origine
    assert octets.count(b"\r\n") == avant + 1


def test_texte_colle_avec_des_cr_est_normalise(fenetre, tmp_path):
    """Cas limite : copier-coller depuis une autre application."""
    poser(fenetre, tmp_path)
    fenetre.editeur.insertText(0, "colle\r\navec\rdes cr\n")
    chemin = fenetre.document.chemin
    fenetre.enregistrer()
    assert b"\r\r" not in chemin.read_bytes()


# =============================================================================
# 0.10 — insertion à la fin du bloc (G10)
# =============================================================================

def test_carte_inseree_a_la_ligne_du_curseur(fenetre, tmp_path):
    """G10 (0.14) : curseur dans le 2e nœud -> la carte se pose juste après lui.

    C'est un retour volontaire au comportement de la 0.9 : de 0.10 à 0.13, la
    carte allait à la fin du bloc. Contrepartie assumée — le /NODE est coupé en
    deux, et les nœuds suivants deviennent les lignes de données de la carte.
    """
    poser(fenetre, tmp_path)
    fenetre.editeur.gotoLine(6)                  # « 2  1. », dans le /NODE
    fenetre.editeur.gotoPos(fenetre.editeur.currentPos() + 4)   # en milieu de ligne
    ligne = fenetre.poser_bloc("/PART/9\npartie")
    lignes = fenetre.editeur.texte().split("\n")
    assert ligne == 7
    assert lignes[6].strip().startswith("2")     # la ligne du curseur reste entière
    assert lignes[7] == "/PART/9"


def test_curseur_en_colonne_zero_insere_avant_la_ligne(fenetre, tmp_path):
    poser(fenetre, tmp_path)
    fenetre.editeur.gotoLine(6)                  # début de ligne
    ligne = fenetre.poser_bloc("/PART/9\npartie")
    lignes = fenetre.editeur.texte().split("\n")
    assert ligne == 6
    assert lignes[6] == "/PART/9"
    assert lignes[8].strip().startswith("2")     # la ligne d'origine suit le bloc


def test_insertion_en_fin_de_fichier(fenetre, tmp_path):
    """Cas limite : curseur sur la dernière ligne, sans fin de ligne après."""
    poser(fenetre, tmp_path, DECK.rstrip("\n"))
    derniere = fenetre.editeur.lineCount() - 1
    fenetre.editeur.gotoLine(derniere)
    fenetre.editeur.gotoPos(fenetre.editeur.length())
    fenetre.poser_bloc("/PART/9\npartie")
    lignes = fenetre.editeur.texte().rstrip("\n").split("\n")
    assert lignes[-2:] == ["/PART/9", "partie"]


def test_insertion_de_bloc_annulable_en_une_fois(fenetre, tmp_path):
    poser(fenetre, tmp_path)
    avant = fenetre.editeur.texte()
    fenetre.poser_bloc("/PART/9\npartie\n# commentaire")
    fenetre.editeur.undo()
    assert fenetre.editeur.texte() == avant


# =============================================================================
# 0.10 — bibliothèque de matériaux
# =============================================================================

from radcoeur import rad_materiaux                                  # noqa: E402
import test_rad_materiaux as essais_materiaux         # noqa: E402
import test_rad_unites as essais_unites               # noqa: E402

DECK_MATERIAU = (
    "#RADIOSS STARTER\n"
    "/BEGIN\n"
    "essai\n"
    "      2026         0\n"
    "                  Mg                  mm                   s\n"
    "                  Mg                  mm                   s\n"
    "/MAT/PLAS_JOHNS/4\n"
    "acier existant\n"
    "/FUNCT/30\n"
    "courbe\n"
    "/NODE\n"
    "         1          0.\n"
    "         2          1.\n"
    "/END\n"
)


@pytest.fixture
def catalogue_materiaux() -> Catalogue:
    """Catalogue des tests de rad_materiaux, plus /BEGIN."""
    cat = essais_materiaux.catalogue()
    begin = essais_unites.catalogue_begin().par_alias("BEGIN")
    cat.cartes["BEGIN"] = begin
    cat._par_alias["BEGIN"] = begin
    return cat


def choisir_type(monkeypatch, libelle: str) -> None:
    """Fait répondre la boîte « Nouveau matériau » sans l'afficher.

    `nouveau()` ouvre un QInputDialog modal : sans ce remplacement, un test le
    laisserait ouvert et s'arrêterait là.
    """
    from PySide6.QtWidgets import QInputDialog
    monkeypatch.setattr(QInputDialog, "getItem",
                        staticmethod(lambda *a, **k: (libelle, True)))


@pytest.fixture
def fenetre_materiaux(application, reglages, catalogue_materiaux):
    """Fenêtre avec un matériau complet (J-C, BIQUAD, courbe) en bibliothèque."""
    rad_materiaux.enregistrer_bibliotheque(
        [essais_materiaux.acier()], reglages.bibliotheque_materiaux
    )
    fen = rad_gui.Fenetre(reglages, catalogue_materiaux)
    yield fen
    fen.close()


def test_bibliotheque_chargee_au_demarrage(fenetre_materiaux):
    assert fenetre_materiaux.schema is not None
    assert [m.nom for m in fenetre_materiaux.materiaux] == ["S355 essai"]
    assert fenetre_materiaux.action_materiau.isEnabled()


def test_schema_invalide_desactive_sans_bloquer(application, reglages, catalogue, tmp_path):
    """G11 : RadEdit démarre, les deux commandes sont grisées."""
    mauvais = tmp_path / "lois.toml"
    mauvais.write_text("[general]\nversion = \"0.0\"\n", encoding="utf-8")
    reglages.lois_materiaux = mauvais
    fen = rad_gui.Fenetre(reglages, catalogue)
    try:
        assert fen.schema is None
        assert not fen.action_materiau.isEnabled()
        assert not fen.action_bibliotheque.isEnabled()
    finally:
        fen.close()


def test_boite_materiau_unites_et_identifiants_proposes(fenetre_materiaux, tmp_path):
    poser(fenetre_materiaux, tmp_path, DECK_MATERIAU)
    boite = rad_gui.BoiteMateriau(fenetre_materiaux, fenetre_materiaux.editeur.texte())
    try:
        boite.choix_loi.setCurrentIndex(boite.choix_loi.findData("johnson_cook"))
        assert [s.text() for s in boite.unites] == ["Mg", "mm", "s"]
        assert "ligne 5" in boite.origine_unites.text()
        assert boite.id_materiau.value() == 5          # au-dessus de /MAT/.../4
        # 0.15 : convention 7001 (premier_id du schéma) ; le deck n'a que la
        # /FUNCT/30, plus petite.
        assert boite.id_courbe.value() == 7001
        assert "210000." in boite.apercu.toPlainText()
    finally:
        boite.close()


def test_loi_non_renseignee_grisee(fenetre_materiaux, tmp_path):
    """La forme « essai de traction » manque de paramètres : proposée grisée."""
    poser(fenetre_materiaux, tmp_path, DECK_MATERIAU)
    boite = rad_gui.BoiteMateriau(fenetre_materiaux, fenetre_materiaux.editeur.texte())
    try:
        rang = boite.choix_loi.findData("johnson_cook_traction")
        assert not boite.choix_loi.model().item(rang).isEnabled()
        assert "missing" in boite.choix_loi.itemText(rang)
        # La première loi entièrement renseignée est présélectionnée.
        assert boite.choix_loi.currentData() == "elastique"
    finally:
        boite.close()


def test_insertion_complete_avec_biquad_et_courbe(fenetre_materiaux, tmp_path):
    """Chemin complet : J-C + BIQUAD + mise à l'échelle, posé avant /END."""
    poser(fenetre_materiaux, tmp_path, DECK_MATERIAU)
    boite = rad_gui.BoiteMateriau(fenetre_materiaux, fenetre_materiaux.editeur.texte())
    try:
        boite.choix_loi.setCurrentIndex(boite.choix_loi.findData("johnson_cook"))
        boite.choix_rupture.setCurrentIndex(boite.choix_rupture.findData("biquad"))
        assert boite.cases_options["biquad.echelle"].isChecked()
        boite.accept()
        assert boite.insertion is not None
        fenetre_materiaux.editeur.gotoLine(13)        # ligne /END, colonne 0
        fenetre_materiaux.poser_bloc(boite.insertion.texte)
    finally:
        boite.close()
    texte = fenetre_materiaux.editeur.texte()
    assert "/MAT/PLAS_JOHNS/5" in texte
    assert "/FAIL/BIQUAD/5" in texte
    assert "/FUNCT/7001" in texte
    assert texte.index("/FUNCT/7001") < texte.index("/END")


def test_identifiant_deja_utilise_refuse(fenetre_materiaux, tmp_path):
    poser(fenetre_materiaux, tmp_path, DECK_MATERIAU)
    boite = rad_gui.BoiteMateriau(fenetre_materiaux, fenetre_materiaux.editeur.texte())
    try:
        boite.id_materiau.setValue(4)
        assert "WARNING" in boite.apercu.toPlainText()
        boite.accept()
        assert boite.insertion is None               # refusé
    finally:
        boite.close()


def test_deck_sans_begin_exige_les_unites(fenetre_materiaux, tmp_path):
    """M2 / U3 : sans /BEGIN, rien n'est composé tant que les unités manquent."""
    poser(fenetre_materiaux, tmp_path, "/NODE\n         1          0.\n")
    boite = rad_gui.BoiteMateriau(fenetre_materiaux, fenetre_materiaux.editeur.texte())
    try:
        assert "Not read" in boite.origine_unites.text()
        assert boite.apercu.toPlainText().startswith("[")
        boite.accept()
        assert boite.insertion is None
        boite.choix_loi.setCurrentIndex(boite.choix_loi.findData("johnson_cook"))
        for saisie, code in zip(boite.unites, ("kg", "mm", "ms")):
            saisie.setText(code)
        apercu = boite.apercu.toPlainText()
        assert "0.001" in apercu                     # 1 /s -> 0,001 /ms
        assert "                210." in apercu      # 210 GPa en kg-mm-ms
        boite.accept()
        assert boite.insertion is not None
    finally:
        boite.close()


# --- éditeur de bibliothèque (enregistrement) ---------------------------------

def test_editeur_cree_et_enregistre_un_materiau(fenetre_materiaux, monkeypatch):
    choisir_type(monkeypatch, "Élasto-plastique (métal)")
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.nouveau()
        boite.nom.setText("Alu essai")
        boite.saisies["masse_volumique"].setText("2700")
        boite.saisies["module_young"].setText("69")
        boite.saisies["coefficient_poisson"].setText("0,33")     # virgule acceptée
        tableau = boite.tableaux["bq_echelle"]
        boite._ajouter_point(tableau)
        tableau.setItem(0, 0, QTableWidgetItem("1"))
        tableau.setItem(0, 1, QTableWidgetItem("1"))
        assert boite.enregistrer()
        assert not boite.modifie
    finally:
        boite.modifie = False
        boite.close()

    relus, avert = rad_materiaux.charger_bibliotheque(
        fenetre_materiaux.schema, fenetre_materiaux.chemin_bibliotheque
    )
    alu = next(m for m in relus if m.nom == "Alu essai")
    assert avert == ""
    assert alu.valeurs["coefficient_poisson"].valeur == pytest.approx(0.33)
    assert alu.valeurs["module_young"].unite == "GPa"            # M3
    assert alu.courbes["bq_echelle"].points == [(1.0, 1.0)]
    assert [m.nom for m in fenetre_materiaux.materiaux] == ["Alu essai", "S355 essai"]


def test_editeur_valeur_illisible_bloque_l_enregistrement(fenetre_materiaux):
    """Une saisie illisible n'est ni perdue en silence ni écrite."""
    avant = fenetre_materiaux.chemin_bibliotheque.read_bytes()
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.saisies["module_young"].setText("deux cent dix")
        assert "is not a number" in boite.relire_formulaire()
        assert not boite.enregistrer()
    finally:
        boite.modifie = False
        boite.close()
    assert fenetre_materiaux.chemin_bibliotheque.read_bytes() == avant


def test_editeur_valeur_non_admise_refusee(fenetre_materiaux):
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.saisies["bq_m_flag"].setText("99")
        assert "admises" in boite.relire_formulaire()
    finally:
        boite.modifie = False
        boite.close()


def test_editeur_renommage_sans_doublon(fenetre_materiaux):
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.dupliquer()
        assert boite.courant == "S355 essai copy"
        boite.nom.setText("S355 essai")                 # nom déjà pris
        assert "already" in boite.relire_formulaire()
        boite.nom.setText("S355 bis")
        assert boite.relire_formulaire() == ""
        assert sorted(m.nom for m in boite.materiaux) == ["S355 bis", "S355 essai"]
    finally:
        boite.modifie = False
        boite.close()


def test_editeur_suppression_effective_a_l_enregistrement(fenetre_materiaux, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.supprimer()
        assert boite.materiaux == []
        assert fenetre_materiaux.materiaux                # pas encore écrit
        assert boite.enregistrer()
        assert fenetre_materiaux.materiaux == []
    finally:
        boite.modifie = False
        boite.close()


# =============================================================================
# 0.11 — faisceaux de courbes et collage depuis un tableur
# =============================================================================

def test_editeur_colle_un_faisceau_et_l_enregistre(fenetre_materiaux, application):
    """G12 : trois colonnes collées deviennent deux courbes, triées par vitesse."""
    application.clipboard().setText(
        "eps_dot\teps\tsigma\n"
        "1000\t0\t430\n"
        "1000\t0,1\t540\n"
        "0\t0\t355\n"
        "0\t0,1\t450\n"
    )
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.coller_points(boite.tableaux_faisceaux["l36_courbes"])
        assert boite.tableaux_faisceaux["l36_courbes"].rowCount() == 4
        assert boite.enregistrer()
    finally:
        boite.modifie = False
        boite.close()

    relus, avert = rm_charger(fenetre_materiaux)
    courbes = relus[0].faisceaux["l36_courbes"]
    assert avert == ""
    assert [c.indice.valeur for c in courbes] == [0.0, 1000.0]      # trié
    assert courbes[0].points == [(0.0, 355.0), (0.1, 450.0)]
    assert courbes[1].indice.unite == "1/s"


def rm_charger(fenetre):
    """Relit la bibliothèque écrite par la fenêtre."""
    return rad_materiaux.charger_bibliotheque(fenetre.schema, fenetre.chemin_bibliotheque)


def test_collage_de_mauvaise_largeur_refuse(fenetre_materiaux, application, monkeypatch):
    """Deux colonnes collées dans un tableau de faisceau : refus, rien changé."""
    from PySide6.QtWidgets import QMessageBox
    vus: list[str] = []
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda parent, titre, texte, *a: vus.append(texte)))
    application.clipboard().setText("0\t355\n0,1\t450\n")
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.coller_points(boite.tableaux_faisceaux["l36_courbes"])
        assert boite.tableaux_faisceaux["l36_courbes"].rowCount() == 0
        assert vus and "colonne" in vus[0]
    finally:
        boite.modifie = False
        boite.close()


def test_collage_remplace_au_lieu_d_ajouter(fenetre_materiaux, application):
    """Coller deux fois de suite ne duplique pas les points."""
    application.clipboard().setText("0\t0\t355\n0\t0,1\t450\n")
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        tableau = boite.tableaux_faisceaux["l36_courbes"]
        boite.coller_points(tableau)
        boite.coller_points(tableau)
        assert tableau.rowCount() == 2
    finally:
        boite.modifie = False
        boite.close()


def test_courbe_de_faisceau_a_un_point_refusee_des_la_saisie(fenetre_materiaux, application):
    """M7 : l'erreur apparaît à la relecture du formulaire, pas à l'insertion."""
    application.clipboard().setText("0\t0\t355\n0\t0,1\t450\n50\t0\t400\n")
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.coller_points(boite.tableaux_faisceaux["l36_courbes"])
        assert "deux points" in boite.relire_formulaire()
    finally:
        boite.modifie = False
        boite.close()


def test_ligne_incomplete_refusee(fenetre_materiaux):
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        tableau = boite.tableaux_faisceaux["l36_courbes"]
        boite._ajouter_point(tableau)
        tableau.setItem(0, 0, QTableWidgetItem("0"))
        assert "all columns are required" in boite.relire_formulaire()
    finally:
        boite.modifie = False
        boite.close()


def test_insertion_law36_depuis_l_interface(fenetre_materiaux, tmp_path, application):
    """Chemin complet : collage, enregistrement, puis insertion de LAW36."""
    application.clipboard().setText("0\t0\t355\n0\t0,1\t450\n100\t0\t400\n100\t0,1\t500\n")
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.coller_points(boite.tableaux_faisceaux["l36_courbes"])
        assert boite.enregistrer()
    finally:
        boite.modifie = False
        boite.close()

    poser(fenetre_materiaux, tmp_path, DECK_MATERIAU)
    insertion = rad_gui.BoiteMateriau(fenetre_materiaux, fenetre_materiaux.editeur.texte())
    try:
        insertion.choix_loi.setCurrentIndex(insertion.choix_loi.findData("law36"))
        insertion.accept()
        assert insertion.insertion is not None
        fenetre_materiaux.poser_bloc(insertion.insertion.texte)
    finally:
        insertion.close()
    texte = fenetre_materiaux.editeur.texte()
    assert "/MAT/PLAS_TAB/5" in texte
    # 0.15 : numérotation à partir de 7001 (premier_id du schéma).
    assert "/FUNCT/7001" in texte and "/FUNCT/7002" in texte
    assert "      7001      7002" in texte          # liste des identifiants


def test_insertion_mooney_rivlin_depuis_l_interface(fenetre_materiaux, tmp_path,
                                                    monkeypatch):
    """Un élastomère : seules les lois d'élastomère sont proposées."""
    choisir_type(monkeypatch, "Élastomère")
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.nouveau()
        boite.nom.setText("Caoutchouc")
        boite.saisies["masse_volumique"].setText("1100")
        boite.saisies["coefficient_poisson"].setText("0,495")
        boite.saisies["mr_c10"].setText("0,8")
        boite.saisies["mr_c01"].setText("0,2")
        assert boite.enregistrer()
    finally:
        boite.modifie = False
        boite.close()

    poser(fenetre_materiaux, tmp_path, DECK_MATERIAU)
    insertion = rad_gui.BoiteMateriau(fenetre_materiaux, fenetre_materiaux.editeur.texte())
    try:
        insertion.choix_materiau.setCurrentIndex(insertion.choix_materiau.findData("Caoutchouc"))
        assert insertion.choix_loi.findData("elastique") < 0      # autre type
        assert insertion.choix_loi.currentData() == "mooney_rivlin"
        assert "1.6" in insertion.apercu.toPlainText()
        insertion.accept()
        assert insertion.insertion is not None
    finally:
        insertion.close()


# =============================================================================
# 0.12 — unités par défaut (G13)
# =============================================================================

@pytest.fixture
def fenetre_mg_mm_s(application, reglages, catalogue_materiaux):
    """Comme `fenetre_materiaux`, mais avec Mg-mm-s déclaré par défaut."""
    reglages.unites_par_defaut = ("Mg", "mm", "s")
    rad_materiaux.enregistrer_bibliotheque(
        [essais_materiaux.acier()], reglages.bibliotheque_materiaux
    )
    fen = rad_gui.Fenetre(reglages, catalogue_materiaux)
    yield fen
    fen.close()


def test_unites_par_defaut_proposees_sans_begin(fenetre_mg_mm_s, tmp_path):
    """Sans /BEGIN, les unités de rad_config.ini sont proposées, et signalées."""
    poser(fenetre_mg_mm_s, tmp_path, "/NODE\n         1          0.\n")
    boite = rad_gui.BoiteMateriau(fenetre_mg_mm_s, fenetre_mg_mm_s.editeur.texte())
    try:
        boite.choix_loi.setCurrentIndex(boite.choix_loi.findData("johnson_cook"))
        assert [s.text() for s in boite.unites] == ["Mg", "mm", "s"]
        assert "TO BE CHECKED" in boite.origine_unites.text()
        assert "rad_config.ini" in boite.origine_unites.text()
        assert "210000." in boite.apercu.toPlainText()      # E en MPa
        boite.accept()
        assert boite.insertion is not None
    finally:
        boite.close()


def test_le_begin_du_fichier_prime_sur_le_defaut(fenetre_mg_mm_s, tmp_path):
    """G13 : un deck en g-mm-ms n'est PAS écrit dans les unités par défaut."""
    deck = DECK_MATERIAU.replace(
        "                  Mg                  mm                   s",
        "                   g                  mm                  ms",
    )
    poser(fenetre_mg_mm_s, tmp_path, deck)
    boite = rad_gui.BoiteMateriau(fenetre_mg_mm_s, fenetre_mg_mm_s.editeur.texte())
    try:
        boite.choix_loi.setCurrentIndex(boite.choix_loi.findData("johnson_cook"))
        assert [s.text() for s in boite.unites] == ["g", "mm", "ms"]
        assert boite.origine_unites.text().startswith("Read from /BEGIN")
        apercu = boite.apercu.toPlainText()
        assert "210000." in apercu                          # MPa aussi en g-mm-ms
        assert "0.001" in apercu                             # 1 /s vaut 0,001 /ms
    finally:
        boite.close()


# =============================================================================
# 0.13 — types de matériau (G14)
# =============================================================================

def test_creation_demande_le_type(fenetre_materiaux, monkeypatch):
    """Le type est demandé à la création, et une annulation ne crée rien."""
    from PySide6.QtWidgets import QInputDialog
    monkeypatch.setattr(QInputDialog, "getItem", staticmethod(lambda *a, **k: ("", False)))
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        avant = len(boite.materiaux)
        boite.nouveau()
        assert len(boite.materiaux) == avant
    finally:
        boite.modifie = False
        boite.close()


def test_onglets_limites_au_type(fenetre_materiaux, monkeypatch):
    """Un élastomère n'affiche ni Johnson-Cook ni LAW36 ; le général reste."""
    choisir_type(monkeypatch, "Élastomère")
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.nouveau()
        visibles = {
            boite.onglets.tabText(i) for i in range(boite.onglets.count())
            if boite.onglets.isTabVisible(i)
        }
        assert "Élastomère" in visibles and "Général" in visibles
        assert "Johnson-Cook" not in visibles and "LAW36 (tabulée)" not in visibles
        assert boite.onglets.isTabVisible(boite.onglets.currentIndex())
    finally:
        boite.modifie = False
        boite.close()


def test_materiau_sans_type_voit_tout(fenetre_materiaux):
    """M8 : une bibliothèque antérieure à la 0.13 n'a pas de type ; rien n'est
    masqué, faute de quoi ses valeurs deviendraient introuvables."""
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        assert boite.materiaux[0].type == ""
        assert all(boite.onglets.isTabVisible(i) for i in range(boite.onglets.count()))
    finally:
        boite.modifie = False
        boite.close()


def test_changement_de_type_conserve_les_valeurs_masquees(fenetre_materiaux, monkeypatch):
    """M8 : passer un acier en élastomère masque Johnson-Cook sans l'effacer."""
    from PySide6.QtWidgets import QMessageBox
    questions: list[str] = []

    def repondre_oui(parent, titre, texte, *a, **k):
        questions.append(texte)
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(QMessageBox, "question", staticmethod(repondre_oui))
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.choix_type.setCurrentIndex(boite.choix_type.findData("elastomere"))
        assert questions and "18 value(s)" in questions[0]
        assert "KEPT" in questions[0]
        assert boite.saisies["masse_volumique"].text() == "7850"   # groupe commun
        assert boite.enregistrer()
    finally:
        boite.modifie = False
        boite.close()

    relus, avert = rm_charger(fenetre_materiaux)
    assert avert == ""
    assert relus[0].type == "elastomere"
    assert relus[0].valeurs["jc_a"].valeur == 355                  # conservé
    # Le module d'Young n'est pas dans le groupe commun : il est masqué pour un
    # élastomère, et conservé lui aussi.
    assert relus[0].valeurs["module_young"].valeur == 210
    assert relus[0].valeurs["masse_volumique"].valeur == 7850


def test_changement_de_type_annulable(fenetre_materiaux, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.No))
    boite = rad_gui.BoiteBibliotheque(fenetre_materiaux)
    try:
        boite.choix_type.setCurrentIndex(boite.choix_type.findData("elastomere"))
        assert boite.materiaux[0].type == ""
        # Une ancienne fiche sans type doit rester sans filtre après annulation.
        assert boite.choix_type.currentData() == ""
        assert all(boite.onglets.isTabVisible(i) for i in range(boite.onglets.count()))
    finally:
        boite.modifie = False
        boite.close()


def test_loi_d_un_autre_type_refusee_a_la_composition(fenetre_materiaux):
    """Même en contournant l'interface, la composition refuse (M8)."""
    materiau = copy.deepcopy(fenetre_materiaux.materiaux[0])
    materiau.type = "elastomere"
    with pytest.raises(ErreurRadEdit, match="ne s'applique pas à ce type"):
        rad_materiaux.composer_insertion(
            fenetre_materiaux.schema, fenetre_materiaux.catalogue, materiau,
            "johnson_cook", systeme_mg_mm_s(), 1,
        )


def systeme_mg_mm_s():
    from radcoeur.rad_unites import systeme
    return systeme("Mg", "mm", "s")


# =============================================================================
# 0.19 : éditeurs de bibliothèques partagés avec SimulHub (G21)
# =============================================================================

def test_atelier_dossier_echange_et_texte_deck(fenetre, tmp_path):
    """BL1 / BK8 : la fenêtre sert d'atelier aux éditeurs déplacés dans bureau/."""
    assert fenetre.dossier_echange() == "" and fenetre.texte_deck() is None   # rien d'ouvert
    chemin = tmp_path / "deck.rad"
    chemin.write_text("/BEGIN\nessai\n", encoding="latin-1")
    fenetre.ouvrir(chemin)
    assert fenetre.dossier_echange() == str(tmp_path)
    assert fenetre.texte_deck().startswith("/BEGIN")


def test_installer_langue_suit_les_preferences_de_simulhub(tmp_path):
    """G21 : la langue choisie dans SimulHub ; français si rien n'est lisible (cas limite)."""
    import json
    import shutil
    from coeur import hub_langue
    assert rad_gui.installer_langue(tmp_path) == "fr"          # ni préférences ni catalogue
    assert hub_langue.tr("Importer…") == "Importer…"
    racine_reelle = Path(rad_gui.__file__).resolve().parents[2]
    shutil.copytree(racine_reelle / "langues", tmp_path / "langues")
    (tmp_path / "hub_preferences.json").write_text(json.dumps({"format": 1, "langue": "en"}),
                                                   encoding="utf-8")
    assert rad_gui.installer_langue(tmp_path) == "en"
    assert hub_langue.tr("Importer…") == "Import…"
