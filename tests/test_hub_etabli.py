# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_etabli.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17 : refonte RF2)
================================================================================

Tests des briques de l'établi commun (bureau/hub_etabli.py, ET1–ET4), sans
VTK. Leur usage dans l'onglet des résultats est testé dans
test_hub_gui_vue3d.py (U23).
================================================================================
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QLineEdit  # noqa: E402

from bureau.hub_etabli import ArbreEtabli, PanneauReglages, SectionRepliable  # noqa: E402


@pytest.fixture(scope="module")
def application():
    return QApplication.instance() or QApplication([])


def test_arbre_groupes_lignes_et_nombres(application):
    arbre = ArbreEtabli()
    arbre.ajouter_groupe("pieces", "Pièces")
    arbre.ajouter_groupe("sondes", "Sondes")
    assert arbre.ajouter_groupe("pieces", "autre titre") is arbre.groupe("pieces")  # pas de doublon
    ligne = arbre.ajouter_ligne("pieces", "MUR", "MUR", couleur=(0.2, 0.4, 0.6), cochee=True)
    arbre.ajouter_ligne("pieces", "BILLE", "BILLE", couleur="#ff8800", cochee=False)
    assert arbre.groupe("pieces").text(1) == "2"
    assert ligne.checkState(0) == Qt.Checked and not ligne.icon(0).isNull()
    assert ArbreEtabli.cle_de(ligne) == ("pieces", "MUR")
    assert ArbreEtabli.cle_de(arbre.groupe("pieces")) == ("pieces", None)


def test_arbre_cas_limites(application):
    """Ligne sans case ni couleur ; groupe vidé ; hors de l'arbre."""
    arbre = ArbreEtabli()
    arbre.ajouter_groupe("coupes", "Coupes")
    ligne = arbre.ajouter_ligne("coupes", "X à 50 %", 0)
    assert ligne.data(0, Qt.CheckStateRole) is None and ligne.icon(0).isNull()
    arbre.vider_groupe("coupes")
    assert arbre.lignes("coupes") == [] and arbre.groupe("coupes").text(1) == "0"
    assert ArbreEtabli.cle_de(None) == (None, None)


def test_section_repliee_garde_ses_reglages(application):
    """ET3."""
    section = SectionRepliable("Coupe")
    saisie = QLineEdit("42")
    section.formulaire.addRow("Position", saisie)
    assert section.bouton.text() == "COUPE" and not section.est_repliee()
    section.replier()
    assert section.est_repliee() and section.contenu.isHidden()
    assert saisie.text() == "42"
    section.replier(False)
    assert not section.contenu.isHidden()


def test_panneau_reglages_montre_une_section(application):
    panneau = PanneauReglages()
    a = panneau.onglet("Affichage")
    b = panneau.onglet("Sonde")
    panneau.section(a, "coupe", "Coupe", repliee=True)
    panneau.section(b, "sonde", "Sonde")
    panneau.setCurrentIndex(1)
    panneau.montrer_section(a, "coupe")
    assert panneau.currentIndex() == 0 and not panneau.sections["coupe"].est_repliee()
    panneau.montrer_section(a, "inconnue")      # cas limite : rien ne casse
