"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — TESTS DE rad_gui.py 0.17 (séries, viscosité)
================================================================================

Version de ce fichier : 0.2 (2026-12-16 : textes attendus en anglais) ; 0.1 (2026-11-16), livrée avec rad_gui.py 0.17.

Ce qui est testé : les deux ajouts de l'interface pour LAW62 et les /VISC.
  - G17 : un tableau par série dans l'éditeur de bibliothèque (affichage,
    relecture, colonne facultative vide, colonne obligatoire vide refusée,
    collage d'un bloc partiel, onglets selon le type) ;
  - G18 : le choix de la viscosité à l'insertion (actives si compatibles et
    renseignées, grisées sinon avec la raison), et la première /FUNCT
    proposée à partir de 7001.

POURQUOI UN PARENT FACTICE
--------------------------
BoiteMateriau et BoiteBibliotheque ne lisent de leur parent que quelques
attributs (schéma, matériaux, catalogue, réglages d'affichage) et une méthode
d'enregistrement. Un QWidget qui les porte suffit : ces tests ne dépendent ni
de Scintilla ni d'un deck ouvert, et restent rapides. Le chemin complet avec la
vraie fenêtre est couvert par test_rad_gui.py.

Les matériaux d'essai viennent de test_rad_materiaux (nez SIR-X, LAW62) : un
seul endroit où ils sont définis.
================================================================================
"""

from __future__ import annotations

__version__ = "0.3"  # 0.3 (2026-12-19) : bibliothèque écrite sur le disque (l'éditeur la relit, BL2)

import os
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="interface non installée")
pytest.importorskip("pyside6_scintilla", reason="composant Scintilla non installé")

from PySide6.QtWidgets import (                         # noqa: E402
    QApplication,
    QMessageBox,
    QTableWidgetItem,
    QWidget,
)

import rad_gui                                          # noqa: E402
from radcoeur import rad_materiaux                      # noqa: E402
import test_rad_materiaux as essais                     # noqa: E402


# =============================================================================
# Contexte
# =============================================================================

@pytest.fixture(scope="session")
def application():
    """Une seule QApplication pour toute la session : Qt n'en admet pas deux."""
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def avertissements(monkeypatch):
    """Neutralise les boîtes modales (elles bloqueraient sans écran) et
    collecte le texte des avertissements, pour les vérifier."""
    vus: list[str] = []
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda _p, _t, texte, *a, **k: vus.append(texte)))
    for nom in ("information", "critical"):
        monkeypatch.setattr(QMessageBox, nom, staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    return vus


class ParentFactice(QWidget):
    """Ce que les deux boîtes lisent de la fenêtre principale, et rien de plus."""

    def __init__(self, materiaux, chemin_bibliotheque):
        super().__init__()
        self.schema = essais.SCHEMA
        # L'éditeur relit la bibliothèque sur le disque à l'ouverture (BL2 de
        # bureau/hub_bib_materiaux) : elle est donc écrite pour de vrai.
        self.chemin_bibliotheque = chemin_bibliotheque
        rad_materiaux.enregistrer_bibliotheque(materiaux, chemin_bibliotheque)
        self.materiaux = materiaux
        self.catalogue = essais.catalogue()
        self.reglages = SimpleNamespace(police="Courier New", taille_police=10,
                                        unites_par_defaut=("Mg", "mm", "s"))
        self.enregistres = None

    def enregistrer_materiaux(self, materiaux) -> bool:
        self.enregistres = materiaux
        return True


@pytest.fixture
def parent(application, tmp_path):
    nez = essais.avec_prony(essais.nez_sirx())
    fen = ParentFactice([nez, essais.mousse_law62()], tmp_path / "rad_materiaux.json")
    yield fen
    fen.close()


DECK = "/MAT/LAW1/3\nacier\n/FUNCT/12\ncourbe\n"


def visibles(boite) -> set[str]:
    """Noms des groupes dont l'onglet est visible."""
    return {boite.schema.groupes[i].nom for i in range(boite.onglets.count())
            if boite.onglets.isTabVisible(i)}


# =============================================================================
# G18 — insertion : viscosité et première fonction
# =============================================================================

def test_premiere_fonction_proposee_a_7001(parent):
    boite = rad_gui.BoiteMateriau(parent, DECK)
    try:
        assert boite.id_courbe.value() == 7001          # /FUNCT/12 est plus petite
    finally:
        boite.close()


def test_premiere_fonction_au_dessus_du_deck_si_plus_grand(parent):
    """Cas limite : le deck utilise déjà 7010 ; on propose 7011, jamais un trou."""
    boite = rad_gui.BoiteMateriau(parent, DECK + "/FUNCT/7010\nz\n")
    try:
        assert boite.id_courbe.value() == 7011
    finally:
        boite.close()


def test_viscosite_proposee_et_inseree_apres_le_mat(parent):
    boite = rad_gui.BoiteMateriau(parent, DECK)
    try:
        boite.choix_loi.setCurrentIndex(boite.choix_loi.findData("law70"))
        rang = boite.choix_viscosite.findData("visc_prony")
        assert boite.choix_viscosite.model().item(rang).isEnabled()
        boite.choix_viscosite.setCurrentIndex(rang)
        texte = boite.apercu.toPlainText()
        assert texte.index("/MAT/LAW70/4") < texte.index("/VISC/PRONY/4")
        assert "/FUNCT/7001" in texte
        boite.accept()
        assert boite.insertion is not None
    finally:
        boite.close()


def test_viscosite_sans_termes_grisee_avec_la_raison(parent):
    """Le nez n'a pas de termes LPRONY : proposé, grisé, et le libellé dit pourquoi."""
    boite = rad_gui.BoiteMateriau(parent, DECK)
    try:
        boite.choix_loi.setCurrentIndex(boite.choix_loi.findData("law70"))
        rang = boite.choix_viscosite.findData("visc_lprony_instantane")
        assert not boite.choix_viscosite.model().item(rang).isEnabled()
        assert "missing" in boite.choix_viscosite.itemText(rang)
    finally:
        boite.close()


def test_aucune_viscosite_pour_law62(parent):
    """M10 vu depuis l'interface : LAW62 a ses propres termes de Prony."""
    boite = rad_gui.BoiteMateriau(parent, DECK)
    try:
        boite.choix_materiau.setCurrentIndex(1)                # mousse LAW62
        boite.choix_loi.setCurrentIndex(boite.choix_loi.findData("law62"))
        modele = boite.choix_viscosite.model()
        assert all(not modele.item(i).isEnabled()
                   for i in range(1, boite.choix_viscosite.count()))
        assert "does not apply" in boite.choix_viscosite.itemText(1)
    finally:
        boite.close()


# =============================================================================
# G17 — éditeur : séries
# =============================================================================

def test_serie_affichee_une_ligne_par_terme(parent):
    boite = rad_gui.BoiteBibliotheque(parent)
    try:
        tableau = boite.tableaux_series["vp_termes"]
        assert tableau.rowCount() == 2
        assert tableau.item(0, 1).text() == "1e-05"           # tau_1 en s
        assert tableau.item(0, 2).text() == ""                # K_1 facultatif, vide
        assert "optional" in tableau.horizontalHeaderItem(2).text()
    finally:
        boite.modifie = False
        boite.close()


def test_serie_relue_colonne_facultative_vide_admise(parent):
    boite = rad_gui.BoiteBibliotheque(parent)
    try:
        tableau = boite.tableaux_series["vp_termes"]
        tableau.setRowCount(3)
        for colonne, texte in enumerate(("0,1", "0,01", "", "")):
            tableau.setItem(2, colonne, QTableWidgetItem(texte))
        assert boite.relire_formulaire() == ""
        termes = boite.materiaux[0].series["vp_termes"]
        assert len(termes) == 3
        assert termes[2]["g"].valeur == pytest.approx(0.1)    # virgule décimale
        assert "k" not in termes[2]                            # M9 : pas de zéro inventé
    finally:
        boite.modifie = False
        boite.close()


def test_serie_colonne_obligatoire_vide_refusee(parent):
    boite = rad_gui.BoiteBibliotheque(parent)
    try:
        tableau = boite.tableaux_series["vp_termes"]
        tableau.setItem(1, 1, QTableWidgetItem(""))           # tau_2 effacé
        motif = boite.relire_formulaire()
        assert "tau_i" in motif and "mandatory" in motif
    finally:
        boite.modifie = False
        boite.close()


def test_serie_collage_partiel_puis_refus_trop_court(parent, application, avertissements):
    """Deux colonnes sur quatre : admis (obligatoires seules). Une : refusé."""
    boite = rad_gui.BoiteBibliotheque(parent)
    try:
        tableau = boite.tableaux_series["vp_termes"]
        application.clipboard().setText("G\ttau\n2\t1e-5\n0,5\t0,001\n")
        boite.coller_points(tableau)
        assert tableau.rowCount() == 2 and tableau.item(1, 0).text() == "0.5"
        application.clipboard().setText("1\n2\n")
        boite.coller_points(tableau)
        assert avertissements and "colonne" in avertissements[-1]
        assert tableau.rowCount() == 2                         # rien changé
        assert boite.enregistrer() and parent.enregistres is not None
    finally:
        boite.modifie = False
        boite.close()


def test_onglets_de_series_selon_le_type(parent):
    """LAW62 et viscosité : mousse et élastomère, jamais métal."""
    boite = rad_gui.BoiteBibliotheque(parent)
    try:
        boite._appliquer_le_type("elasto_plastique")
        assert not {"law62", "viscosite"} & visibles(boite)
        boite._appliquer_le_type("elastomere")
        assert {"law62", "viscosite"} <= visibles(boite)
        assert "mousse_law70" not in visibles(boite)
        boite._appliquer_le_type("mousse")
        assert {"law62", "viscosite", "mousse_law70"} <= visibles(boite)
    finally:
        boite.modifie = False
        boite.close()


def test_changement_de_type_signale_les_series_masquees(parent):
    """M8 : les termes de Prony comptent parmi les valeurs qu'un type masquerait."""
    boite = rad_gui.BoiteBibliotheque(parent)
    try:
        materiau = boite.materiaux[0]
        assert not any("PRONY" in x for x in boite._valeurs_masquees(materiau, "mousse"))
        assert any("PRONY" in x for x in boite._valeurs_masquees(materiau, "elasto_plastique"))
    finally:
        boite.modifie = False
        boite.close()


def test_series_masquees_conservees_a_la_relecture(parent):
    """M8 : relire un élastomère ne doit pas effacer les faisceaux LAW70 masqués."""
    boite = rad_gui.BoiteBibliotheque(parent)
    try:
        boite.choix_type.blockSignals(True)
        boite.choix_type.setCurrentIndex(boite.choix_type.findData("elastomere"))
        boite.choix_type.blockSignals(False)
        assert boite.relire_formulaire() == ""
        materiau = boite.materiaux[0]
        assert len(materiau.faisceaux["l70_charge"]) == 5
        assert len(materiau.series["vp_termes"]) == 2
    finally:
        boite.modifie = False
        boite.close()
