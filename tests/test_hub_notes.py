# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_notes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0
================================================================================

CE QUE CE FICHIER VERIFIE
-------------------------
La boîte des commentaires (hub_notes.py). Même organisation que
test_hub_moniteur.py, dont on reprend les deux précautions :

1. QT_QPA_PLATFORM=offscreen posé AVANT l'import de PySide6.
2. Une seule QApplication pour toute la session. La fixture est redéfinie ici
   mais réutilise l'instance existante si test_hub_moniteur l'a déjà créée.

Si PySide6 n'est pas installé, le fichier entier est SAUTE.

CE QUI N'EST PAS TESTE ICI
--------------------------
Le branchement dans hub_gui (bouton ✎, passage à « à refaire », bouton ⟳) :
il demanderait une FenetreSimulHub complète. La logique d'enregistrement est
dans hub_etat et testée dans test_hub_etat.py ; ce qui reste dans hub_gui est
de l'enchaînement, à vérifier à la main (voir la liste dans le journal).
================================================================================
"""

from __future__ import annotations

import os

# Avant tout import de PySide6 (voir en-tête).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6", reason="interface non installée")

from PySide6.QtWidgets import QApplication  # noqa: E402

from bureau.hub_notes import (  # noqa: E402
    AUCUN_COMMENTAIRE,
    DialogueNotes,
    EntreeNote,
    composer_historique,
    date_lisible,
    nettoyer,
)

__version__ = "1.0"


@pytest.fixture(scope="session")
def application():
    """QApplication unique pour toute la session de tests."""
    return QApplication.instance() or QApplication([])


# =============================================================================
# Mise en forme (fonctions pures)
# =============================================================================

def test_date_lisible():
    assert date_lisible("2026-11-12T10:02:00") == "12/11/2026 10:02"
    assert date_lisible("") == ""


def test_date_illisible_rendue_telle_quelle():
    """Cas limite : une date écrite à la main n'est pas masquée."""
    assert date_lisible("hier soir") == "hier soir"


def test_historique_vide():
    assert composer_historique([]) == AUCUN_COMMENTAIRE


def test_historique_complet():
    texte = composer_historique([
        EntreeNote(date="", texte="ancienne", anterieur=True),
        EntreeNote(date="2026-11-12T10:02:00", texte="ligne 1\nligne 2",
                   statut="À refaire"),
        EntreeNote(date="2026-11-14T16:40:00", texte="revu", statut="Fait",
                   aval=["Starter", "Moteur"]),
    ])
    assert texte.index("ancienne") < texte.index("ligne 1") < texte.index("revu")
    assert "Note antérieure" in texte
    assert "12/11/2026 10:02 — À refaire" in texte
    # Chaque ligne d'un commentaire est indentée sous son en-tête.
    assert "   ligne 1\n   ligne 2" in texte
    assert "Starter, Moteur" in texte


def test_nettoyer():
    """N4 : les blancs seuls se lisent comme « pas de commentaire »."""
    assert nettoyer("  \n ") is None
    assert nettoyer("  ok \n") == "ok"


# =============================================================================
# Boîte de dialogue
# =============================================================================

def test_historique_en_lecture_seule(application):
    """N3 : les entrées passées ne se modifient pas dans la boîte."""
    boite = DialogueNotes(None, "t", [EntreeNote(date="", texte="x")])
    assert boite.historique.isReadOnly()
    boite.deleteLater()


def test_bouton_ajouter_suit_la_saisie(application):
    """N5 : en simple ajout, valider sans texte n'est pas proposé."""
    boite = DialogueNotes(None, "t", [])
    assert not boite.bouton_ok.isEnabled()
    boite.saisie.setPlainText("Passer DT à 1e-7")
    assert boite.bouton_ok.isEnabled()
    assert boite.texte() == "Passer DT à 1e-7"
    boite.saisie.setPlainText("   ")
    assert not boite.bouton_ok.isEnabled()
    boite.deleteLater()


def test_mode_facultatif_valide_sans_texte(application):
    """N5 : au passage à « à refaire », ne rien écrire est un choix normal."""
    boite = DialogueNotes(None, "t", [], facultatif=True, libelle_ok="Enregistrer")
    assert boite.bouton_ok.isEnabled()
    assert boite.bouton_ok.text() == "Enregistrer"
    assert boite.texte() is None
    boite.deleteLater()


def test_lecture_seule_sans_zone_de_saisie(application):
    """N6 : fichier d'état non exploitable → consultation seulement."""
    boite = DialogueNotes(None, "t", [EntreeNote(date="", texte="x")],
                          lecture_seule=True)
    assert boite.saisie is None
    assert boite.texte() is None
    boite.deleteLater()


def test_introduction_affichee(application):
    boite = DialogueNotes(None, "t", [], introduction="Ces phases passeront…")
    assert "Ces phases" in boite.etiquette_intro.text()
    boite.deleteLater()
