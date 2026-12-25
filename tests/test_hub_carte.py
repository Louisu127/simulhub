# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_carte.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-25 : la carte tient dans la largeur donnée)
================================================================================

CE QUE CES TESTS PROTEGENT EN PRIORITE
--------------------------------------
1. L5 : la disposition. La ligne principale est en bas, les autres branches
   au-dessus et démarrent au niveau de la branche principale ; le raccord en
   équerre part du DERNIER bloc du tronc. Une erreur ici dessinerait CalculiX
   comme la suite d'OpenRADIOSS, ce qui contredit le pipeline.
2. L4 : un clic choisit et émet, rien d'autre.
3. Le dessin ne plante dans aucun thème (H6, L6).

Module feuille (L1) : aucune configuration, aucun disque.
================================================================================
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QPointF, Qt  # noqa: E402
from PySide6.QtGui import QFont, QFontMetricsF  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from bureau import hub_carte as hc  # noqa: E402
from bureau import hub_theme  # noqa: E402

__version__ = "1.1"


@pytest.fixture(scope="session")
def application():
    return QApplication.instance() or QApplication([])


def _n(identifiant, statut="a_faire", suivante=False):
    return hc.Noeud(identifiant, identifiant.capitalize(), statut, statut, suivante)


def _description(avec_tronc=True):
    return hc.DescriptionCarte(
        tronc=hc.Rangee("tronc", "Modélisation", (_n("geo", "fait"), _n("modele", "fait")))
        if avec_tronc else None,
        principale=hc.Rangee("radioss", "OpenRADIOSS",
                             (_n("export"), _n("starter"), _n("moteur", suivante=True))),
        autres=(hc.Rangee("calculix", "CalculiX", (_n("ccx"),)),),
    )


# =============================================================================
# Disposition (L5)
# =============================================================================

def test_ligne_principale_en_bas_autres_au_dessus():
    d = hc.disposer(_description(), 100)
    assert d.blocs["geo"].top() == d.blocs["moteur"].top()
    assert d.blocs["ccx"].bottom() < d.blocs["geo"].top()


def test_ordre_de_la_ligne_principale():
    d = hc.disposer(_description(), 100)
    xs = [d.blocs[i].left() for i in ("geo", "modele", "export", "starter", "moteur")]
    assert xs == sorted(xs)


def test_autre_branche_demarre_au_niveau_de_la_principale():
    d = hc.disposer(_description(), 100)
    assert d.blocs["ccx"].left() == d.blocs["export"].left()


def test_raccord_en_equerre_depuis_le_dernier_bloc_du_tronc():
    d = hc.disposer(_description(), 100)
    equerres = [lien for lien in d.liens if len(lien) == 3]
    assert len(equerres) == 1
    depart, coude, arrivee = equerres[0]
    modele = d.blocs["modele"]
    assert depart.x() == pytest.approx(modele.center().x())
    assert depart.y() == pytest.approx(modele.top())
    assert coude.x() == pytest.approx(depart.x())
    assert arrivee.x() == pytest.approx(d.blocs["ccx"].left())


def test_liens_de_la_ligne_principale():
    """Quatre liaisons droites : geo-modele, modele-export, export-starter,
    starter-moteur."""
    d = hc.disposer(_description(), 100)
    assert len([lien for lien in d.liens if len(lien) == 2]) == 4


def test_sans_tronc_pas_de_raccord():
    """Cas limite : pipeline sans tronc, les branches ne sont reliées à rien."""
    d = hc.disposer(_description(avec_tronc=False), 100)
    assert not [lien for lien in d.liens if len(lien) == 3]
    assert d.blocs["export"].left() == hc.MARGE


def test_description_vide():
    d = hc.disposer(hc.DescriptionCarte())
    assert d.blocs == {} and d.hauteur > 0


def test_largeur_des_blocs_bornee():
    description = _description()
    assert hc.largeur_bloc_pour(description, 100) == hc.LARGEUR_MIN
    assert hc.largeur_bloc_pour(description, 10000) == hc.LARGEUR_MAX


@pytest.mark.parametrize("largeur", [560, 700, 900])
def test_carte_tient_dans_la_largeur(largeur):
    """Entre les deux bornes, la carte entière, libellés compris, tient."""
    description = _description()
    bloc = hc.largeur_bloc_pour(description, largeur)
    assert bloc > hc.LARGEUR_MIN
    assert hc.disposer(description, bloc).largeur <= largeur + 0.01


def test_libelles_de_groupe():
    d = hc.disposer(_description(), 100)
    textes = {texte: souligne for _, texte, souligne in d.libelles}
    assert textes == {"Modélisation": True, "OpenRADIOSS": True, "CalculiX": False}


def test_coupure_des_noms(application):
    metriques = QFontMetricsF(QFont())
    lignes = hc._couper("Conversion INP2RAD et édition des .rad (itératif)", metriques, 90, 2)
    assert len(lignes) == 2
    assert lignes[-1].endswith("…")


# =============================================================================
# Widget (L4, L6)
# =============================================================================

def test_clic_choisit_et_emet(application):
    carte = hc.CartePipeline()
    carte.resize(900, 300)
    carte.definir(_description())
    recus = []
    carte.phase_choisie.connect(recus.append)
    centre = carte.disposition().blocs["starter"].center()
    QTest.mouseClick(carte, Qt.LeftButton, pos=centre.toPoint())
    assert recus == ["starter"] and carte.choisie() == "starter"


def test_clic_hors_bloc_ne_fait_rien(application):
    carte = hc.CartePipeline()
    carte.definir(_description(), choisie="geo")
    recus = []
    carte.phase_choisie.connect(recus.append)
    carte.resize(900, 300)
    # Coin bas droit : sous la ligne principale et ses libellés, aucun bloc.
    QTest.mouseClick(carte, Qt.LeftButton, pos=QPointF(895, 295).toPoint())
    assert recus == [] and carte.choisie() == "geo"


def test_choix_inconnu_ignore(application):
    carte = hc.CartePipeline()
    carte.definir(_description(), choisie="fantome")
    assert carte.choisie() == ""


def test_fleches_du_clavier(application):
    carte = hc.CartePipeline()
    carte.definir(_description(), choisie="moteur")
    QTest.keyClick(carte, Qt.Key_Right)
    assert carte.choisie() == "ccx"
    QTest.keyClick(carte, Qt.Key_Right)
    assert carte.choisie() == "geo"   # retour au début
    QTest.keyClick(carte, Qt.Key_Left)
    assert carte.choisie() == "ccx"


@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_dessin_dans_les_deux_themes(application, theme):
    hub_theme.appliquer(application, theme)
    try:
        carte = hc.CartePipeline()
        carte.resize(1000, 260)
        carte.definir(_description(), choisie="starter")
        image = carte.grab().toImage()
        assert not image.isNull() and image.width() == 1000
    finally:
        hub_theme.appliquer(application, "clair")


def test_hauteur_fixe_selon_les_rangees(application):
    carte = hc.CartePipeline()
    carte.definir(_description())
    une_autre = carte.height()
    carte.definir(hc.DescriptionCarte(principale=_description().principale))
    assert carte.height() < une_autre
