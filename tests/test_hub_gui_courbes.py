# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_gui_courbes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.6 (2026-12-17 : établi commun, arbre et réglages en sections, W18) ; 1.5
================================================================================

CE QUE CE FICHIER VERIFIE
-------------------------
La fenêtre de l'assistant de courbes (hub_gui_courbes.py) : lecture en tâche de
fond et rejet des résultats périmés (W3), messages (W4), absence de parent
(W5), image exportée à la taille du modèle (W7), exports sans écrasement (W1,
A2), enregistrement et réouverture d'un modèle, export autonome.

Mêmes précautions que test_hub_moniteur.py : QT_QPA_PLATFORM=offscreen AVANT
l'import de PySide6, une seule QApplication pour la session, fichier sauté si
PySide6 ou matplotlib manquent.

Les boîtes de dialogue ne sont jamais ouvertes : les tests appellent les
méthodes « …_vers(chemin) » et remplacent les deux points de question
(_confirmer, _demander_enregistrement). Les boîtes de définition et de
traitement (VERSION 1.1) sont construites sans exec() : on règle leurs champs
et on lit leur résultat avec lire().

Les préférences sont lues et écrites dans tmp_path (paramètre chemin_ini) :
un test ne doit jamais écrire à côté du vrai hub_config.ini.
================================================================================
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import json  # noqa: E402

import pytest  # noqa: E402

pytest.importorskip("PySide6", reason="interface non installée")
pytest.importorskip("matplotlib", reason="matplotlib non installé")

from pathlib import Path  # noqa: E402

from PySide6.QtCore import QCoreApplication, QEvent  # noqa: E402
from PySide6.QtWidgets import QToolBar, QApplication  # noqa: E402

from coeur import hub_courbes as hc  # noqa: E402
from bureau import hub_gui_courbes as hg  # noqa: E402
from coeur.hub_core import ErreurSimulHub  # noqa: E402
from coeur.hub_courbes import Courbe, RefColonne  # noqa: E402

__version__ = "1.5"


@pytest.fixture(scope="session")
def application():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def source(tmp_path):
    chemin = tmp_path / "mur.csv"
    lignes = ["temps;force;vitesse"] + [f"{i * 0.1:.1f};{i * i};{-i}".replace(".", ",")
                                        for i in range(50)]
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return chemin


@pytest.fixture
def fenetre(application, tmp_path):
    fen = hg.AssistantCourbes(dossier_depart=tmp_path, chemin_ini=tmp_path / "hub_config.ini")
    # Aucune question à l'écran pendant les tests.
    fen._confirmer = lambda *_: True
    fen._demander_enregistrement = lambda: "abandonner"
    fen._erreur = lambda titre, message: fen.__dict__.setdefault("erreurs", []).append(message)
    yield fen
    fen.close()
    fen.deleteLater()
    # VERSION 1.5 : détruire VRAIMENT la fenêtre. Sans boucle d'événements,
    # deleteLater n'agit jamais : les fenêtres de tous les tests restaient en
    # mémoire, et chaque changement de thème (test_hub_theme) repolissait des
    # dizaines de milliers de widgets, au point de dépasser plusieurs minutes.
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def avec_courbe(fen, chemin, y=("force", 1), **options):
    (identifiant,) = fen.ajouter_sources([chemin])
    assert fen.attendre_lectures()
    fen.modele.ajouter_courbe(Courbe(identifiant, RefColonne("temps", 0), RefColonne(*y), **options))
    fen._remplir_courbes()
    fen.calculer_et_dessiner()
    return identifiant


def test_la_fenetre_n_a_pas_de_parent(fenetre):
    """W5 : sinon elle disparaîtrait avec SimulHub en mode réduit."""
    assert fenetre.parent() is None


def test_lecture_en_fond_puis_trace(fenetre, source):
    avec_courbe(fenetre, source)
    axes = fenetre.figure.axes[0]
    assert len(axes.lines) == 1
    assert list(axes.lines[0].get_ydata())[:3] == [0.0, 1.0, 4.0]


def test_aucune_courbe_creee_d_office(fenetre, source):
    """T2 : ajouter une source ne décide pas de ce qu'on trace."""
    fenetre.ajouter_sources([source])
    assert fenetre.attendre_lectures()
    assert fenetre.modele.courbes == []


def test_resultat_perime_ignore(fenetre, source):
    """W3 : une lecture dont le jeton n'est plus le bon ne s'applique pas."""
    (identifiant,) = fenetre.ajouter_sources([source])
    assert fenetre.attendre_lectures()
    table = fenetre.tables[identifiant]
    fenetre._lecture_terminee(identifiant, fenetre._jetons[identifiant] - 1, None, "PERIME")
    assert fenetre.tables[identifiant] is table
    assert identifiant not in fenetre.erreurs_sources


def test_erreur_de_lecture_affichee(fenetre, tmp_path):
    """W4 : une source illisible se voit dans les messages."""
    mauvais = tmp_path / "vide.csv"
    mauvais.write_text("rien;ici\n", encoding="utf-8")
    fenetre.ajouter_sources([mauvais])
    assert fenetre.attendre_lectures()
    fenetre.calculer_et_dessiner()
    assert any("vide.csv" in m and "Aucune ligne" in m for m in fenetre.messages)


def test_colonne_perdue_signalee_et_non_tracee(fenetre, source):
    avec_courbe(fenetre, source, y=("disparue", 1), libelle="perdue")
    assert len(fenetre.figure.axes[0].lines) == 0
    assert any("perdue" in m and "introuvable" in m for m in fenetre.messages)


def test_choix_de_colonne_marque_une_reference_perdue(fenetre, source):
    avec_courbe(fenetre, source, y=("disparue", 1))
    boite = hg.DialogueDefinition(fenetre, fenetre.modele, fenetre.tables,
                                  fenetre.modele.courbes[0])
    assert boite.choix_y.currentData() == hg.GARDER
    assert "introuvable" in boite.choix_y.currentText()
    assert fenetre.tableau_courbes.cellWidget(0, hg.C_DEFINITION).text().startswith("⚠")


def test_definition_change_la_colonne_y(fenetre, source):
    avec_courbe(fenetre, source)
    boite = hg.DialogueDefinition(fenetre, fenetre.modele, fenetre.tables,
                                  fenetre.modele.courbes[0])
    boite.choix_y.setCurrentIndex(boite.choix_y.findData(2))
    fenetre.remplacer_courbe(0, boite.lire())
    assert fenetre.modele.courbes[0].y == RefColonne("vitesse", 2)


def test_traitement_derivee_et_facteur(fenetre, source):
    """force = 2i à partir d'une « impulsion » i² (pas 0,1) : dérivée = 20 i."""
    avec_courbe(fenetre, source)
    boite = hg.DialogueTraitement(fenetre, fenetre.modele.courbes[0])
    boite.choix_operation.setCurrentIndex(boite.choix_operation.findData("derivee"))
    boite.saisies["facteur_y"].setText("0,5")
    fenetre.remplacer_courbe(0, boite.lire())
    fenetre.calculer_et_dessiner()
    y = list(fenetre.figure.axes[0].lines[0].get_ydata())
    assert y[:2] == pytest.approx([5.0, 15.0])          # (1−0)/0,1 × 0,5 ; (4−1)/0,1 × 0,5
    assert "dérivée (points milieux)" in fenetre.tableau_courbes.cellWidget(
        0, hg.C_TRAITEMENT).text()


def test_traitement_saisie_invalide_refusee(fenetre, source):
    avec_courbe(fenetre, source)
    boite = hg.DialogueTraitement(fenetre, fenetre.modele.courbes[0])
    boite.saisies["facteur_x"].setText("abc")
    with pytest.raises(hc.ErreurCourbes, match="abc"):
        boite.lire()
    boite.saisies["facteur_x"].setText("1")
    boite.choix_cfc.setCurrentText("-5")
    with pytest.raises(hc.ErreurCourbes, match="CFC"):
        boite.lire()


def test_methode_de_derivee_proposee_par_les_preferences(fenetre, source, tmp_path):
    """W9 : la préférence fixe la méthode des NOUVELLES courbes, enregistrée par
    hub_reglages à côté du hub_config.ini indiqué, et relue par un autre assistant."""
    fenetre.enregistrer_preferences("centrees")
    assert (tmp_path / "hub_preferences.json").is_file()
    avec_courbe(fenetre, source)
    fenetre.tableau_sources.selectRow(0)
    fenetre.ajouter_courbe()
    assert fenetre.modele.courbes[-1].methode_derivee == "centrees"
    # T11 : la courbe créée avant garde sa méthode même si la préférence change.
    fenetre.enregistrer_preferences("milieux")
    assert fenetre.modele.courbes[-1].methode_derivee == "centrees"
    autre = hg.AssistantCourbes(chemin_ini=tmp_path / "hub_config.ini")
    try:
        assert autre.methode_par_defaut() == "milieux"
    finally:
        autre.close()
        autre.deleteLater()


def test_courbe_calculee_par_la_boite_de_definition(fenetre, source):
    avec_courbe(fenetre, source, libelle="F")
    fenetre.modele.ajouter_courbe(Courbe("s1", RefColonne("temps", 0), RefColonne("vitesse", 2),
                                         libelle="V"))
    nouvelle = fenetre.modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a="c1", b="c2"))
    fenetre._remplir_courbes()
    boite = hg.DialogueDefinition(fenetre, fenetre.modele, fenetre.tables, nouvelle)
    boite.choix_operateur.setCurrentIndex(boite.choix_operateur.findData("*"))
    fenetre.remplacer_courbe(2, boite.lire())
    fenetre.calculer_et_dessiner()
    lignes = fenetre.figure.axes[0].lines
    assert len(lignes) == 3
    assert list(lignes[2].get_ydata())[:3] == [0.0, -1.0, -8.0]   # i² × (−i)
    assert lignes[2].get_label() == "F × V"


def test_la_boite_ne_propose_ni_la_courbe_ni_ses_dependants(fenetre, source):
    """W10 : pas de référence circulaire constructible depuis l'interface."""
    avec_courbe(fenetre, source)
    c2 = fenetre.modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a="c1", b="c1"))
    boite = hg.DialogueDefinition(fenetre, fenetre.modele, fenetre.tables,
                                  fenetre.modele.courbes[0])
    proposees = {boite.choix_a.itemData(i) for i in range(boite.choix_a.count())}
    assert "c1" not in proposees and c2.identifiant not in proposees


def test_retirer_une_courbe_retire_ses_dependants(fenetre, source):
    avec_courbe(fenetre, source)
    fenetre.modele.ajouter_courbe(Courbe(nature=hc.NATURE_OPERATION, a="c1", b="c1"))
    fenetre._remplir_courbes()
    fenetre.tableau_courbes.selectRow(0)
    fenetre.retirer_courbe()
    assert fenetre.modele.courbes == []


def test_epaisseur_invalide_garde_la_valeur(fenetre, source):
    avec_courbe(fenetre, source)
    fenetre.tableau_courbes.item(0, hg.C_EPAISSEUR).setText("abc")
    assert fenetre.modele.courbes[0].epaisseur == 1.5


def test_fichier_reel_derivee_de_reacx(fenetre):
    """Le cas de Louis, de bout en bout : impulsion REACX → force, CFC 1000."""
    reel = (Path(__file__).resolve().parents[1] / "jeux_essai" / "courbes"
            / "SIR-XT01_Recale1.csv")
    if not reel.is_file():
        pytest.skip("jeu d'essai réel absent")
    (identifiant,) = fenetre.ajouter_sources([reel])
    assert fenetre.attendre_lectures()
    table = fenetre.tables[identifiant]
    fenetre.modele.ajouter_courbe(Courbe(identifiant, RefColonne(table.colonnes[0], 0),
                                         RefColonne(table.colonnes[47], 47),
                                         operation="derivee", cfc=1000))
    fenetre._remplir_courbes()
    fenetre.calculer_et_dessiner()
    assert len(fenetre.figure.axes[0].lines) == 1
    assert "REACX" in fenetre.tableau_courbes.cellWidget(0, hg.C_DEFINITION).text()


def test_export_image_a_la_taille_du_modele(fenetre, source, tmp_path):
    """W7 : 10 cm × 5 cm à 254 dpi donnent 1000 × 500 pixels, quelle que soit la fenêtre."""
    avec_courbe(fenetre, source)
    fenetre.modele.export.largeur_cm = 10.0
    fenetre.modele.export.hauteur_cm = 5.0
    fenetre.modele.export.dpi = 254
    chemin = fenetre.exporter_image_vers(tmp_path / "f.png")
    octets = chemin.read_bytes()
    assert octets.startswith(b"\x89PNG")
    largeur = int.from_bytes(octets[16:20], "big")
    hauteur = int.from_bytes(octets[20:24], "big")
    assert (largeur, hauteur) == (1000, 500)


def test_export_jpeg(fenetre, source, tmp_path):
    avec_courbe(fenetre, source)
    assert fenetre.exporter_image_vers(tmp_path / "f.jpg").read_bytes()[:2] == b"\xff\xd8"


def test_export_n_ecrase_jamais(fenetre, source, tmp_path):
    """W1, A2 : le CSV de résultats ne peut pas être remplacé par un export."""
    avec_courbe(fenetre, source)
    avant = source.read_bytes()
    with pytest.raises(ErreurSimulHub):
        fenetre.exporter_csv_vers(source)
    assert source.read_bytes() == avant


def test_export_csv(fenetre, source, tmp_path):
    avec_courbe(fenetre, source, facteur_y=2.0, libelle="F")
    texte = fenetre.exporter_csv_vers(tmp_path / "sortie.csv").read_bytes().decode("utf-8-sig")
    lignes = texte.split("\r\n")
    assert lignes[0] == "F [X];F [Y]"
    assert lignes[2] == "0,1;2,0"                   # 1² × 2, après facteur


def test_export_sans_courbe_refuse(fenetre, tmp_path):
    with pytest.raises(ErreurSimulHub, match="Aucune"):
        fenetre.exporter_image_vers(tmp_path / "f.png")


def test_enregistrer_puis_rouvrir(fenetre, source, tmp_path):
    avec_courbe(fenetre, source, libelle="F mur")
    fenetre.modele.titre = "Essai"
    chemin = tmp_path / f"m{hc.EXTENSION_MODELE}"
    fenetre.enregistrer_modele_vers(chemin)
    # Réécriture du même modèle : autorisée par A9.
    fenetre.modele.titre = "Essai 2"
    fenetre.enregistrer_modele_vers(chemin, remplacer=True)

    autre = hg.AssistantCourbes(modele=chemin)
    try:
        assert autre.attendre_lectures()
        assert autre.modele.titre == "Essai 2"
        autre.calculer_et_dessiner()
        assert len(autre.figure.axes[0].lines) == 1
        assert not autre.modifie
    finally:
        autre.close()
        autre.deleteLater()


def test_modele_suit_le_recalcul(fenetre, source, tmp_path):
    """W8 : rouvert après un « recalcul », le modèle trace les nouvelles valeurs."""
    avec_courbe(fenetre, source)
    chemin = tmp_path / f"m{hc.EXTENSION_MODELE}"
    fenetre.enregistrer_modele_vers(chemin)
    source.write_text("temps;force;vitesse\n0;100;0\n1;200;0\n", encoding="utf-8")
    fenetre.ouvrir_modele(chemin, sans_question=True)
    assert fenetre.attendre_lectures()
    fenetre.calculer_et_dessiner()
    assert list(fenetre.figure.axes[0].lines[0].get_ydata()) == [100.0, 200.0]


def test_remplacer_un_fichier_qui_n_est_pas_un_modele_refuse(fenetre, source, tmp_path):
    avec_courbe(fenetre, source)
    with pytest.raises(ErreurSimulHub):
        fenetre.enregistrer_modele_vers(source, remplacer=True)


def test_export_autonome_rouvert_sans_source(fenetre, source, tmp_path):
    avec_courbe(fenetre, source)
    chemin = fenetre.exporter_autonome_vers(tmp_path / f"fige{hc.EXTENSION_MODELE}")
    source.unlink()
    fenetre.ouvrir_modele(chemin, sans_question=True)
    assert fenetre.autonome
    fenetre.calculer_et_dessiner()
    assert len(fenetre.figure.axes[0].lines) == 1
    assert not fenetre.action_recharger.isEnabled()
    assert "sha256" in json.loads(chemin.read_text(encoding="utf-8"))["donnees"]["s1"]["origine"]


def test_figer_le_zoom(fenetre, source):
    """W6 : seules les limites affichées passent dans le modèle, à la demande."""
    avec_courbe(fenetre, source)
    fenetre.figure.axes[0].set_xlim(1.0, 2.0)
    assert fenetre.modele.axe_x.minimum is None
    fenetre.figer_zoom()
    assert (fenetre.modele.axe_x.minimum, fenetre.modele.axe_x.maximum) == (1.0, 2.0)


def test_retirer_une_source(fenetre, source):
    avec_courbe(fenetre, source)
    fenetre.tableau_sources.selectRow(0)
    fenetre.retirer_source_selectionnee()
    assert fenetre.modele.sources == [] and fenetre.modele.courbes == []


def test_couleur_inconnue_signalee(fenetre, source):
    avec_courbe(fenetre, source, couleur="pas-une-couleur")
    assert any("couleur" in m for m in fenetre.messages)
    assert len(fenetre.figure.axes[0].lines) == 1


def test_echelle_log_avec_valeurs_nulles_signalee(fenetre, source):
    """Cas limite : force nulle au premier point, échelle log en Y."""
    avec_courbe(fenetre, source)
    fenetre.modele.axe_y.log = True
    fenetre.calculer_et_dessiner()
    assert any("logarithmique" in m for m in fenetre.messages)


def test_fermeture_signalee(application, tmp_path):
    fen = hg.AssistantCourbes(dossier_depart=tmp_path)
    recus = []
    fen.fermee.connect(lambda: recus.append(1))
    fen.close()
    assert recus == [1]
    fen.deleteLater()


# =============================================================================
# Version 1.2 — plusieurs axes Y (W11), légende hors du cadre (W12)
# =============================================================================

def test_deux_axes_y_et_couleurs_distinctes(fenetre, source):
    avec_courbe(fenetre, source, libelle="F")
    fenetre.modele.ajouter_courbe(Courbe("s1", RefColonne("temps", 0), RefColonne("vitesse", 2),
                                         libelle="V"))
    fenetre.ajouter_axe_y()
    choix = fenetre.tableau_courbes.cellWidget(1, hg.C_AXE)
    choix.setCurrentIndex(choix.findData("y2"))
    assert fenetre.modele.courbes[1].axe == "y2"
    fenetre.calculer_et_dessiner()
    axes = fenetre.figure.simulhub_axes
    assert set(axes) == {"y1", "y2"}
    assert [l.get_label() for l in axes["y1"].get_lines()] == ["F"]
    assert [l.get_label() for l in axes["y2"].get_lines()] == ["V"]
    # Un seul cycle de couleurs pour tous les axes.
    assert axes["y1"].get_lines()[0].get_color() != axes["y2"].get_lines()[0].get_color()
    # L'axe d'une seule courbe prend sa couleur.
    assert axes["y2"].yaxis.label.get_color() == axes["y2"].get_lines()[0].get_color()


def test_axe_sans_courbe_non_dessine(fenetre, source):
    avec_courbe(fenetre, source)
    fenetre.ajouter_axe_y()
    fenetre.calculer_et_dessiner()
    assert set(fenetre.figure.simulhub_axes) == {"y1"}


def test_reglages_d_un_axe_y_dans_le_tableau(fenetre, source):
    avec_courbe(fenetre, source)
    fenetre.ajouter_axe_y()
    fenetre.tableau_axes.item(1, hg.A_LIBELLE).setText("vitesse [m/s]")
    fenetre.tableau_axes.item(1, hg.A_MAX).setText("2,5")
    fenetre.tableau_axes.cellWidget(1, hg.A_COTE).setCurrentIndex(0)   # à gauche
    axe = fenetre.modele.axe("y2")
    assert (axe.libelle, axe.maximum, axe.cote) == ("vitesse [m/s]", 2.5, "gauche")


def test_retirer_un_axe_par_l_interface(fenetre, source):
    avec_courbe(fenetre, source)
    fenetre.ajouter_axe_y()
    fenetre.modele.courbes[0].axe = "y2"
    fenetre.tableau_axes.selectRow(1)
    fenetre.retirer_axe_y()
    assert [a.identifiant for a in fenetre.modele.axes_y] == ["y1"]
    assert fenetre.modele.courbes[0].axe == "y1"


def test_figer_le_zoom_de_chaque_axe(fenetre, source):
    avec_courbe(fenetre, source)
    axe = fenetre.modele.ajouter_axe_y()
    axe.grille = hc.GRILLE_POINTILLES            # un axe aligné ne se fige pas (W13)
    fenetre.modele.ajouter_courbe(Courbe("s1", RefColonne("temps", 0), RefColonne("vitesse", 2),
                                         axe=axe.identifiant))
    fenetre.calculer_et_dessiner()
    fenetre.figure.simulhub_axes["y2"].set_ylim(-10.0, 0.0)
    fenetre.figer_zoom()
    assert (fenetre.modele.axe("y2").minimum, fenetre.modele.axe("y2").maximum) == (-10.0, 0.0)


@pytest.mark.parametrize("position", ["dehors_dessous", "dehors_droite", "dehors_gauche"])
def test_legende_hors_du_cadre(fenetre, source, position):
    avec_courbe(fenetre, source, libelle="F")
    fenetre.modele.position_legende = position
    fenetre.calculer_et_dessiner()
    assert len(fenetre.figure.legends) == 1               # sur la figure, pas dans le cadre
    assert fenetre.figure.axes[0].get_legend() is None


@pytest.mark.parametrize("position", ["dehors_dessous", "dehors_droite"])
def test_legende_dehors_ne_recouvre_pas_le_cadre_a_l_export(fenetre, source, position, tmp_path):
    """W12 : à l'export, la légende est hors du cadre de tracé."""
    avec_courbe(fenetre, source, libelle="F")
    fenetre.modele.position_legende = position
    series, _ = fenetre.series()
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    figure = hg.Figure(figsize=(16 / 2.54, 10 / 2.54), dpi=100)
    canevas = FigureCanvasAgg(figure)
    hg.dessiner(figure, fenetre.modele, series)
    canevas.draw()
    rendu = canevas.get_renderer()
    cadre = figure.axes[0].get_window_extent(rendu)
    legende = figure.legends[0].get_window_extent(rendu)
    assert not cadre.overlaps(legende)
    # Et l'image exportée garde exactement la taille demandée.
    fenetre.modele.export.dpi = 254
    fenetre.modele.export.hauteur_cm = 5.0
    fenetre.modele.export.largeur_cm = 10.0
    octets = fenetre.exporter_image_vers(tmp_path / "f.png").read_bytes()
    assert (int.from_bytes(octets[16:20], "big"), int.from_bytes(octets[20:24], "big")) == (1000, 500)


def test_export_trop_petit_refuse_au_lieu_d_une_image_abimee(fenetre, source, tmp_path):
    """W12 : une mise en page abandonnée par matplotlib ne doit pas donner une
    image exportée abîmée sans message."""
    avec_courbe(fenetre, source, libelle="une légende au libellé assez long")
    for _ in range(2):
        axe = fenetre.modele.ajouter_axe_y()
        axe.libelle = "un libellé d'axe assez long lui aussi"
        fenetre.modele.ajouter_courbe(Courbe("s1", RefColonne("temps", 0),
                                             RefColonne("vitesse", 2), axe=axe.identifiant))
    fenetre.modele.position_legende = "dehors_droite"
    fenetre.modele.export.largeur_cm = fenetre.modele.export.hauteur_cm = 2.0
    with pytest.raises(ErreurSimulHub, match="trop petite"):
        fenetre.exporter_image_vers(tmp_path / "f.png")
    assert not (tmp_path / "f.png").exists()


# =============================================================================
# Version 1.3 — grille des axes secondaires (T14, W13)
# =============================================================================

def deux_axes(fenetre, source, grille=hc.GRILLE_ALIGNEE):
    avec_courbe(fenetre, source, libelle="F")
    axe = fenetre.modele.ajouter_axe_y()
    axe.grille = grille
    fenetre.modele.ajouter_courbe(Courbe("s1", RefColonne("temps", 0), RefColonne("vitesse", 2),
                                         libelle="V", axe=axe.identifiant))
    fenetre._remplir_tout()
    fenetre.calculer_et_dessiner()
    return fenetre.figure.simulhub_axes


def hauteurs_graduations(mpl):
    bas, haut = mpl.get_ylim()
    return [(g - bas) / (haut - bas) for g in mpl.get_yticks() if bas <= g <= haut]


def test_graduations_de_l_axe_aligne_sur_la_grille_de_y1(fenetre, source):
    axes = deux_axes(fenetre, source)
    assert hauteurs_graduations(axes["y2"]) == pytest.approx(hauteurs_graduations(axes["y1"]))
    assert not any("non alignées" in m for m in fenetre.messages)


def test_alignement_conserve_a_l_export_quelle_que_soit_la_taille(fenetre, source):
    """W13 : y1 a un nombre fixe de graduations, donc l'alignement calculé
    tient à toutes les tailles."""
    deux_axes(fenetre, source)
    series, _ = fenetre.series()
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    for largeur, hauteur in ((8, 5), (30, 20)):
        figure = hg.Figure(figsize=(largeur / 2.54, hauteur / 2.54), dpi=100)
        canevas = FigureCanvasAgg(figure)
        hg.dessiner(figure, fenetre.modele, series)
        canevas.draw()
        axes = figure.simulhub_axes
        assert hauteurs_graduations(axes["y2"]) == pytest.approx(hauteurs_graduations(axes["y1"]))


def test_pointilles_choisis(fenetre, source):
    axes = deux_axes(fenetre, source, hc.GRILLE_POINTILLES)
    lignes = [l for l in axes["y2"].yaxis.get_gridlines() if l.get_visible()]
    assert lignes and lignes[0].get_linestyle() in (":", "--", "-.") or lignes[0].get_dashes()


def test_aucune_grille_choisie(fenetre, source):
    axes = deux_axes(fenetre, source, hc.GRILLE_AUCUNE)
    assert not any(l.get_visible() for l in axes["y2"].yaxis.get_gridlines())


def test_bornes_fixees_passent_en_pointilles_avec_message(fenetre, source):
    """T14 : l'alignement n'est jamais forcé sur des bornes choisies par l'utilisateur."""
    avec_courbe(fenetre, source, libelle="F")
    axe = fenetre.modele.ajouter_axe_y()
    axe.minimum, axe.maximum = -60.0, 10.0
    fenetre.modele.ajouter_courbe(Courbe("s1", RefColonne("temps", 0), RefColonne("vitesse", 2),
                                         axe=axe.identifiant))
    fenetre.calculer_et_dessiner()
    mpl = fenetre.figure.simulhub_axes["y2"]
    assert mpl.get_ylim() == (-60.0, 10.0)
    assert any("y2" in m and "bornes sont fixées" in m for m in fenetre.messages)
    assert any(l.get_visible() for l in mpl.yaxis.get_gridlines())


def test_reglage_grille_dans_le_tableau(fenetre, source):
    deux_axes(fenetre, source)
    choix = fenetre.tableau_axes.cellWidget(1, hg.A_GRILLE)
    choix.setCurrentIndex(choix.findData(hc.GRILLE_POINTILLES))
    assert fenetre.modele.axe("y2").grille == "pointilles"
    assert not fenetre.tableau_axes.cellWidget(0, hg.A_GRILLE).isEnabled()   # y1


def test_case_aligner_les_zeros(fenetre, source):
    deux_axes(fenetre, source)
    fenetre.case_zeros.setChecked(False)
    assert fenetre.modele.aligner_zeros is False


def test_figer_le_zoom_ne_fige_pas_un_axe_aligne(fenetre, source):
    deux_axes(fenetre, source)
    fenetre.figer_zoom()
    assert fenetre.modele.axe("y2").minimum is None
    assert fenetre.modele.axe("y1").minimum is not None


# =============================================================================
# Version 1.4 — graphes (W14), spectre (W15), filtre décrit et À propos (W16)
# =============================================================================

def test_un_onglet_par_graphe(fenetre, source):
    avec_courbe(fenetre, source)
    assert fenetre.onglets_graphes.count() == 1
    assert not fenetre.bouton_retirer_graphe.isEnabled()
    graphe = fenetre.ajouter_graphe()
    assert fenetre.onglets_graphes.count() == 2
    assert fenetre.modele.actif == graphe.identifiant
    assert fenetre.onglets_graphes.tabText(fenetre.onglets_graphes.currentIndex()) == "Graphe 2"
    # Le graphe 2 est vide : rien de dessiné, la courbe reste dans le graphe 1.
    fenetre.calculer_et_dessiner()
    assert len(fenetre.figure.axes[0].lines) == 0


def test_mise_en_forme_propre_a_chaque_graphe(fenetre, source):
    avec_courbe(fenetre, source)
    fenetre.saisie_titre.setText("Temps")
    fenetre._forme_modifiee()
    fenetre.ajouter_graphe()
    assert fenetre.saisie_titre.text() == ""
    fenetre.saisie_nom_graphe.setText("Comparaison")
    fenetre._forme_modifiee()
    assert fenetre.onglets_graphes.tabText(1) == "Comparaison"
    fenetre.choisir_graphe("g1")
    assert fenetre.saisie_titre.text() == "Temps"


def test_changer_d_onglet_n_est_pas_une_modification(fenetre, source):
    avec_courbe(fenetre, source)
    fenetre.ajouter_graphe()
    fenetre.modifie = False
    fenetre.onglets_graphes.setCurrentIndex(0)
    assert fenetre.modele.actif == "g1" and not fenetre.modifie


def test_deplacer_une_courbe_par_la_colonne_graphe(fenetre, source, application):
    avec_courbe(fenetre, source)
    fenetre.ajouter_graphe()
    fenetre.choisir_graphe("g1")
    choix = fenetre.tableau_courbes.cellWidget(0, hg.C_GRAPHE)
    choix.setCurrentIndex(choix.findData("g2"))
    application.processEvents()
    assert fenetre.modele.courbes[0].graphe == "g2"
    fenetre.calculer_et_dessiner()
    assert len(fenetre.figure.axes[0].lines) == 0          # g1 affiché, vide
    # La courbe d'un autre graphe est écrite en gris (W14).
    couleur = fenetre.tableau_courbes.item(0, hg.C_LIBELLE).foreground().color().name()
    assert couleur.upper() == hg.gris_autre_graphe().upper()


def test_retirer_un_graphe_depuis_la_fenetre(fenetre, source):
    avec_courbe(fenetre, source)
    fenetre.ajouter_graphe()
    fenetre.modele.ajouter_courbe(Courbe("s1", RefColonne("temps", 0), RefColonne("vitesse", 2)))
    fenetre.retirer_graphe()
    assert fenetre.onglets_graphes.count() == 1
    assert [c.visible for c in fenetre.modele.courbes] == [True, False]


def creer_spectre(fenetre, valider=True):
    fenetre.editer_definition = lambda rang: valider
    fenetre.ajouter_spectre()


def test_spectre_range_dans_un_graphe_de_spectres(fenetre, source):
    avec_courbe(fenetre, source, libelle="F")
    creer_spectre(fenetre)
    graphe = fenetre.modele.graphe_actif
    assert graphe.nom_affiche == "Spectre" and graphe.axe_x.libelle == "Fréquence [Hz]"
    assert graphe.axe_x.minimum == 0.0
    spectre = fenetre.modele.courbes[-1]
    assert spectre.nature == hc.NATURE_SPECTRE and spectre.graphe == graphe.identifiant
    fenetre.calculer_et_dessiner()
    ligne = fenetre.figure.axes[0].lines[0]
    assert ligne.get_label() == "Spectre de F"
    assert max(ligne.get_xdata()) == pytest.approx(5.0)     # pas 0,1 → Nyquist 5 Hz
    assert any("résolution Δf" in m for m in fenetre.messages)
    # Le deuxième spectre va dans le même graphe.
    fenetre.choisir_graphe("g1")
    fenetre.tableau_courbes.selectRow(0)
    creer_spectre(fenetre)
    assert len(fenetre.modele.graphes) == 2
    assert fenetre.modele.courbes[-1].graphe == graphe.identifiant


def test_spectre_annule_ne_laisse_rien(fenetre, source):
    avec_courbe(fenetre, source)
    creer_spectre(fenetre, valider=False)
    assert len(fenetre.modele.courbes) == 1 and len(fenetre.modele.graphes) == 1
    assert fenetre.modele.actif == "g1"


def test_boite_de_definition_d_un_spectre(fenetre, source):
    avec_courbe(fenetre, source)
    courbe = Courbe(nature=hc.NATURE_SPECTRE, a="c1")
    boite = hg.DialogueDefinition(fenetre, fenetre.modele, fenetre.tables, courbe)
    assert not boite.choix_grandeur.isHidden() and boite.choix_b.isHidden()
    boite.choix_grandeur.setCurrentIndex(boite.choix_grandeur.findData(hc.GRANDEUR_DSP))
    boite.choix_fenetre.setCurrentIndex(boite.choix_fenetre.findData("flattop"))
    boite.saisie_debut.setText("0,5")
    boite.case_moyenne.setChecked(False)
    lue = boite.lire()
    assert (lue.fft_grandeur, lue.fft_fenetre, lue.fft_debut, lue.fft_fin,
            lue.fft_retrait_moyenne) == ("dsp", "flattop", 0.5, None, False)
    boite.saisie_fin.setText("0,1")
    with pytest.raises(hc.ErreurCourbes, match="précéder"):
        boite.lire()


def test_traitement_d_un_spectre_sans_filtre_ni_derivee(fenetre):
    boite = hg.DialogueTraitement(fenetre, Courbe(nature=hc.NATURE_SPECTRE, a="c1", cfc=60))
    assert not boite.choix_cfc.isEnabled() and not boite.choix_operation.isEnabled()
    assert boite.lire().cfc is None


def test_filtre_cfc_nomme_dans_la_boite(fenetre):
    """W16 : le type de filtre et sa coupure s'affichent sous la classe."""
    boite = hg.DialogueTraitement(fenetre, Courbe())
    assert boite.explication_cfc.text() == "aucun filtre"
    boite.choix_cfc.setCurrentText("600")
    texte = boite.explication_cfc.text()
    assert "Butterworth passe-bas" in texte and "phase nulle" in texte and "1000 Hz" in texte
    boite.choix_cfc.setCurrentText("abc")
    assert boite.explication_cfc.text() == "classe invalide"


def test_fenetre_a_propos(fenetre):
    boite = hg.DialogueAPropos(fenetre)
    texte = boite.texte.toPlainText()
    assert "Butterworth passe-bas" in texte and "Spectre (FFT)" in texte
    assert hg.__version__ in texte


def deux_graphes_traces(fenetre, source):
    avec_courbe(fenetre, source, libelle="F")
    creer_spectre(fenetre)
    fenetre.calculer_et_dessiner()


def test_export_de_tous_les_graphes(fenetre, source, tmp_path):
    deux_graphes_traces(fenetre, source)
    ecrits = fenetre.exporter_images_tous(tmp_path / "essai.png")
    assert [e.name for e in ecrits] == ["essai_Graphe 1.png", "essai_Spectre.png"]
    assert all(e.read_bytes()[:4] == b"\x89PNG" for e in ecrits)
    csv = fenetre.exporter_csv_tous(tmp_path / "essai.csv")
    contenu = csv[1].read_text(encoding="utf-8-sig")
    assert "Spectre de F [X]" in contenu and "F [X]" not in contenu.replace("de F [X]", "")


def test_export_de_tous_les_graphes_n_ecrit_rien_si_un_nom_est_pris(fenetre, source, tmp_path):
    """W14 : pas d'export à moitié fait."""
    deux_graphes_traces(fenetre, source)
    (tmp_path / "essai_Spectre.png").write_bytes(b"ancien")
    with pytest.raises(ErreurSimulHub, match="existent déjà"):
        fenetre.exporter_images_tous(tmp_path / "essai.png")
    assert not (tmp_path / "essai_Graphe 1.png").exists()
    assert (tmp_path / "essai_Spectre.png").read_bytes() == b"ancien"


def test_export_de_tous_refuse_deux_graphes_de_meme_nom(fenetre, source, tmp_path):
    deux_graphes_traces(fenetre, source)
    fenetre.modele.graphes[0].nom = "Spectre"
    with pytest.raises(ErreurSimulHub, match="même nom"):
        fenetre.exporter_images_tous(tmp_path / "essai.png")


def test_graphe_vide_saute_et_nom_nettoye(fenetre, source, tmp_path):
    deux_graphes_traces(fenetre, source)
    fenetre.ajouter_graphe("vide")
    fenetre.modele.graphes[1].nom = "F/t : 1"
    ecrits = fenetre.exporter_csv_tous(tmp_path / "e.csv")
    assert [e.name for e in ecrits] == ["e_Graphe 1.csv", "e_F_t _ 1.csv"]


def test_export_du_graphe_affiche_seulement(fenetre, source, tmp_path):
    deux_graphes_traces(fenetre, source)
    fenetre.choisir_graphe("g1")
    ecrit = fenetre.exporter_csv_vers(tmp_path / "seul.csv")
    assert "Spectre" not in ecrit.read_text(encoding="utf-8-sig")


def test_un_seul_graphe_pas_de_question(fenetre):
    assert fenetre._choisir_portee("l'image") == "actif"


def test_graphes_conserves_a_l_enregistrement(fenetre, source, tmp_path):
    deux_graphes_traces(fenetre, source)
    chemin = fenetre.enregistrer_modele_vers(tmp_path / "deux.courbes.json")
    autre = hg.AssistantCourbes(modele=chemin, chemin_ini=tmp_path / "hub_config.ini")
    try:
        assert autre.onglets_graphes.count() == 2
        assert autre.modele.actif == "g2"
        assert autre.attendre_lectures()
        autre.calculer_et_dessiner()
        assert autre.figure.axes[0].lines[0].get_label() == "Spectre de F"
    finally:
        autre.close()
        autre.deleteLater()



# =============================================================================
# VERSION 1.6 : établi commun (W18)
# =============================================================================

def test_arbre_reflete_sources_graphes_courbes(fenetre, source):
    avec_courbe(fenetre, source, libelle="force", couleur="red")
    arbre = fenetre.arbre
    assert [l.text(0) for l in arbre.lignes("sources")] == ["mur.csv"]
    assert [l.text(0) for l in arbre.lignes("graphes")] == ["Graphe 1 · 1 courbe(s)"]
    (ligne,) = arbre.lignes("courbes")
    assert ligne.text(0) == "force" and not ligne.icon(0).isNull()
    assert ligne.checkState(0) == hg.Qt.Checked


def test_cocher_dans_l_arbre_masque_la_courbe(fenetre, source):
    avec_courbe(fenetre, source, libelle="force")
    (ligne,) = fenetre.arbre.lignes("courbes")
    ligne.setCheckState(0, hg.Qt.Unchecked)
    assert fenetre.modele.courbes[0].visible is False
    assert fenetre.tableau_courbes.item(0, hg.C_VISIBLE).checkState() == hg.Qt.Unchecked


def test_clic_dans_l_arbre(fenetre, source):
    """Un graphe s'affiche ; une courbe se montre dans son tableau."""
    avec_courbe(fenetre, source, libelle="force")
    fenetre.ajouter_graphe("Comparaison")
    fenetre._ligne_arbre_choisie(fenetre.arbre.lignes("graphes")[0])
    assert fenetre.modele.actif == fenetre.modele.graphes[0].identifiant
    fenetre._ligne_arbre_choisie(fenetre.arbre.lignes("courbes")[0])
    assert fenetre.onglets.currentIndex() == 1 and fenetre.tableau_courbes.currentRow() == 0
    fenetre._ligne_arbre_choisie(fenetre.arbre.groupe("courbes"))    # titre : rien


def test_courbe_sans_libelle_ni_couleur(fenetre, source):
    """Cas limite : le nom vient de l'identifiant, pas de pastille."""
    avec_courbe(fenetre, source)
    (ligne,) = fenetre.arbre.lignes("courbes")
    assert ligne.text(0) == fenetre.modele.courbes[0].identifiant and ligne.icon(0).isNull()


def test_reglages_en_sections_et_exports(fenetre):
    reglages = fenetre.reglages
    assert [reglages.tabText(i) for i in range(reglages.count())] == ["Mise en forme", "Export"]
    assert {"graphe", "axe_x", "axes_y", "legende", "image", "csv", "autonome"} <= set(reglages.sections)
    # Raccourci de l'export d'image conservé, sans barre d'outils.
    assert fenetre.action_image.shortcut().toString() == "Ctrl+E"
    # Seule la barre de matplotlib (zoom, déplacement) reste une QToolBar.
    assert all(type(b).__name__ == "NavigationToolbar2QT" for b in fenetre.findChildren(QToolBar))


def test_annonce_dans_la_barre(fenetre):
    """W18 : plus de barre d'état."""
    fenetre.annoncer("bonjour", 5000)
    assert fenetre.etiquette_etat.text() == "bonjour"
