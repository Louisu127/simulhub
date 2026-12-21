# -*- coding: utf-8 -*-
"""SimulHub — profils de matériaux dans la bibliothèque et l’étude.
VERSION : 1.0 (2026-12-21)
"""
import os
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication
from bureau.hub_bib_materiaux import BoiteBibliotheque
from radcoeur import rad_materiaux as rm
from test_hub_definitions_cao import ressources_d_essai
from test_hub_geometrie import fabrique, etude_cao, geometrie_deux_cubes

__version__ = "1.0"


def choisir(combo, valeur):
    index = combo.findData(valeur)
    assert index >= 0
    combo.setCurrentIndex(index)


def test_fiche(tmp_path):
    app = QApplication.instance() or QApplication([])
    r = ressources_d_essai()
    f = tmp_path / "bib.json"
    r.materiaux[0].type = "elasto_plastique"
    rm.enregistrer_bibliotheque(r.materiaux, f)
    atelier = SimpleNamespace(chemin_bibliotheque=f, schema=r.schema)
    b = BoiteBibliotheque(None, atelier)
    try:
        choisir(b.modeles["loi"], "johnson_cook")
        choisir(b.modeles["rupture"], "biquad")
        assert not b.saisies["bq_c3"].isHidden() and b.saisies["cs_a"].isHidden()
        b.saisies["bq_c3"].clear()
        assert r.schema.libelle("bq_c3") in b.bilan_profil.text()
        b.saisies["bq_c3"].setText("0,8")
        assert not b.relire_formulaire()
        assert b.materiaux[0].profil == {"loi": "johnson_cook", "rupture": "biquad"}
        choisir(b.modeles["loi"], "elastique")
        assert b.modeles["rupture"].count() == 1
        assert not b.relire_formulaire() and b.materiaux[0].valeurs["bq_c3"].valeur == .8
        b.guide.setChecked(False)
        assert not b.saisies["cs_a"].isHidden()
        b.dupliquer()
        assert len(b.materiaux) == 2 and b._profil() == {"loi": "elastique"}
    finally:
        b.deleteLater()


def test_affectation(fabrique, etude_cao):
    pytest.importorskip("vtkmodules")
    from bureau.hub_gui_geometrie import OngletGeometrie
    cao, chemin = etude_cao
    r = ressources_d_essai()
    bib = r.materiaux[0]
    bib.profil = {"loi": "johnson_cook", "rupture": "biquad"}
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin, ressources_modele=r)
    try:
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        o.choisir_pieces([1])
        i = b.ajouter_materiau()
        m = b.definitions.materiaux[i]
        assert m["loi"] == "johnson_cook" and m["rupture"] == "biquad"
        bib.profil = {"loi": "elastique"}
        b.choisir(b.courante)
        assert b.choix_loi.currentData() == "johnson_cook"
        choisir(b.choix_loi, "elastique")
        assert not m["rupture"]
        choisir(b.choix_materiau, "")
        choisir(b.choix_materiau, bib.nom)
        assert m["loi"] == "elastique"
    finally:
        o.fermer()


def test_apercu_starter(tmp_path):
    from test_hub_definitions_cao import STARTER
    from bureau.hub_gui_materiau import BoiteMateriauBibliotheque
    from radcoeur.rad_edition import ModeleEditable
    app = QApplication.instance() or QApplication([])
    starter = tmp_path / "exemple_0000.rad"
    starter.write_text(STARTER, encoding="latin-1")
    r = ressources_d_essai()
    r.materiaux[0].profil = {"loi": "johnson_cook", "rupture": "biquad"}
    boite = BoiteMateriauBibliotheque(r, ModeleEditable.ouvrir(starter), [], 1)
    try:
        assert boite.choix_loi.currentData() == "johnson_cook"
        assert boite.choix_rupture.currentData() == "biquad"
        assert "/FAIL/BIQUAD/" in boite.apercu.toPlainText()
        choisir(boite.choix_loi, "elastique")
        assert "/FAIL/" not in boite.apercu.toPlainText()
    finally:
        boite.deleteLater()
