# -*- coding: utf-8 -*-
"""SimulHub — test_hub_gui_proprietes.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-20)

GP1–GP3 Tests de la branche Modèle et des paramètres locaux sur deux cubes.
Même fabrique Qt hors écran que les autres tests CAO. Aucun rendu demandé.
"""
import os
import json

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("vtkmodules.vtkRenderingCore")

from test_hub_geometrie import fabrique, etude_cao, geometrie_deux_cubes
from test_hub_definitions_cao import ressources_d_essai, ressources_contacts
from bureau import hub_gui_definitions as gd
from bureau.hub_gui_geometrie import OngletGeometrie
from bureau.hub_gui_proprietes import Parametres, dialogue_parametres
from mailleur import hub_proprietes as hp

__version__ = "1.0"


def test_propriete_depuis_la_vue(fabrique, etude_cao):
    cao, chemin = etude_cao
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                        ressources_modele=ressources_d_essai())
    try:
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        o.choisir_faces([7])
        cle = gd.PROPRIETE, b.ajouter_propriete()
        assert b.courante == cle and b.ligne(cle)["pieces"] == [2]
        f = b.solide
        assert o.fiches.currentWidget() is f.fiche
        assert not f.champs["h"].isEnabled()
        f.choix["Isolid"].setCurrentIndex(f.choix["Isolid"].findData(2))
        assert f.champs["h"].isEnabled() and not f.champs["dn"].isEnabled()
        f.champs["h"].setText("0,08")
        f.champs["h"].editingFinished.emit()
        assert o.modele.definitions["proprietes"][0]["reglages"]["h"] == "0,08"
        o.choisir_pieces([1])
        f.affecter()
        assert b.ligne(cle)["pieces"] == [1] and set(b._faces()) == set(range(1, 7))
        copie = b.dupliquer(cle)
        assert not b.ligne(copie)["actif"]
        f.retablir()
        assert b.ligne(copie)["reglages"] == hp.DEFAUTS
        assert b.ligne(cle)["reglages"]["h"] == "0,08"
        b.basculer_actif(copie)
        assert b.problemes()
        b.supprimer(copie)
        assert not b.problemes()
        from test_hub_maillage_cao import maillage
        o.recevoir_maillage(maillage())
        assert any("Isolid" in motif for motif in b.problemes_export())
        b.choisir(cle)
        f.retablir()
        assert not b.problemes()
    finally:
        o.fermer()


def test_import_carte_propriete_preserve_affectation(fabrique, etude_cao, tmp_path):
    cao, chemin = etude_cao
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                        ressources_modele=ressources_d_essai())
    try:
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        o.choisir_pieces([1])
        cle = gd.PROPRIETE, b.ajouter_propriete()
        avant = b.ligne(cle).copy()
        source = tmp_path / "cartes.json"
        texte = "\n".join(hp.lignes_solide(123, "Standard", {8}, dict(Isolid=14, Ismstr=1)))
        source.write_text(json.dumps({"format_cartes": 2, "cartes": [{
            "type": "propriete", "nom": "Standard", "unites": {"masse": "kg", "longueur": "m", "temps": "s"},
            "texte": texte}]}), encoding="utf-8")
        assert b.solide.importer_carte(source, rang=0)
        apres = b.ligne(cle)
        assert apres["nom"] == avant["nom"]
        assert apres["pieces"] == avant["pieces"] == [1]
        assert apres["actif"] == avant["actif"]
        assert apres["reglages"]["Isolid"] == 14
        assert apres["reglages"]["Ismstr"] == 1
        assert o.modele.definitions["proprietes"][0]["reglages"]["Isolid"] == 14
    finally:
        o.fermer()


def test_dialogue_materiau_local(fabrique, etude_cao, monkeypatch):
    cao, chemin = etude_cao
    ressources = ressources_d_essai()
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                        ressources_modele=ressources)
    try:
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        o.choisir_pieces([1])
        b.ajouter_materiau()
        b.choix_loi.setCurrentIndex(b.choix_loi.findData("johnson_cook"))
        b.choix_rupture.setCurrentIndex(b.choix_rupture.findData("biquad"))
        m = b.ligne(b.courante)
        origine = ressources.materiaux[0].valeurs["jc_a"]

        def regler(dialogue):
            dialogue.champs["jc_a"].setText("422,5")
            dialogue.champs["bq_c3"].setText("0,78")
            dialogue.champs["bq_taille_ref"].setText("10")
            dialogue.cases["biquad.echelle"].setChecked(False)
            assert not dialogue.champs["bq_taille_ref"].isEnabled()
            return True

        monkeypatch.setattr(Parametres, "exec", regler)
        b.modifier_parametres()
        assert m["parametres"]["jc_a"] == {"valeur": "422,5", "unite": "MPa"}
        assert m["exclusions"] == ["biquad.echelle"] and "bq_taille_ref" not in m["parametres"]
        assert ressources.materiaux[0].valeurs["jc_a"] == origine
        monkeypatch.setattr(Parametres, "exec", lambda d: d.retablir())
        b.modifier_parametres()
        assert "jc_a" in m["parametres"] and m["exclusions"]
        b.choix_rupture.setCurrentIndex(0)
        assert list(m["parametres"]) == ["jc_a"] and not m["exclusions"]
        b.choix_materiau.setCurrentIndex(0)
        assert not m["parametres"]
    finally:
        o.fermer()


def test_dialogue_contact(fabrique, etude_cao, ressources_contacts):
    cao, chemin = etude_cao
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                        ressources_modele=ressources_contacts)
    try:
        o.afficher(geometrie_deux_cubes())
        b = o.branche_modele
        b.ajouter_contact()
        c = b.ligne(b.courante)
        dialogue = dialogue_parametres(b, c)
        dialogue.champs["gap_mini"].setText("0,3")
        assert dialogue.lire() == ({"gap_mini": {"valeur": "0,3", "unite": "mm"}}, [])
        assert not c["parametres"]
        dialogue.retablir()
        assert dialogue.lire() == ({}, [])
        c["parametres"] = {"gap_mini": {"valeur": "0,2", "unite": "m"}}
        assert not dialogue_parametres(b, c).champs["gap_mini"].text()
        b.choix_recette.setCurrentIndex(0)
        assert not c["parametres"]
    finally:
        o.fermer()
