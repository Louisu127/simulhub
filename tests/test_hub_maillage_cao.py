# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_maillage_cao.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-19 : *Surface des sélections, lot M4) ; 1.0 (2026-12-19 : chantier mailleur, lot M3)
================================================================================

Tests de mailleur/hub_maillage_cao.py (MC1–MC10) sans Gmsh ni Qt : le
maillage est construit à la main (deux tétraèdres, linéaires ou
quadratiques). La lecture réelle par Gmsh est testée dans
test_hub_geometrie.py (ignorée sans gmsh).
================================================================================
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from mailleur import hub_maillage_cao as mc  # noqa: E402


def maillage(ordre: int = 1) -> mc.MaillageCAO:
    """Deux tétraèdres (pièces 1 et 2) ; faces CAO 10 (z = 0) et 20 (le reste)."""
    noeuds = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 1]]
    elements = [[0, 1, 2, 3], [1, 2, 3, 4]]
    if ordre == 2:                                       # milieux dans l'ordre Gmsh (01 12 20 30 32 31)
        milieux = {}
        complets = []
        for e in elements:
            paires = [(e[0], e[1]), (e[1], e[2]), (e[2], e[0]), (e[3], e[0]), (e[3], e[2]), (e[3], e[1])]
            rangs = []
            for a, b in paires:
                cle = tuple(sorted((a, b)))
                if cle not in milieux:
                    milieux[cle] = len(noeuds)
                    noeuds.append(list((np.array(noeuds[a]) + np.array(noeuds[b])) / 2))
                rangs.append(milieux[cle])
            complets.append(e + rangs)
        elements = complets
    n = len(noeuds)
    return mc.MaillageCAO(
        ordre=ordre, noeuds_ids=np.arange(1, n + 1), noeuds=np.array(noeuds, float),
        elements_ids=np.array([101, 102]), elements=np.array(elements, dtype=np.int64),
        elements_pieces=np.array([1, 2]), qualites=np.array([0.9, 0.05]),
        faces_tags=np.array([10, 20, 30]), faces_debuts=np.array([0, 3, 5, 5]),
        faces_noeuds=np.array([0, 1, 2, 3, 4]), peau=np.array([[0, 1, 2]]), peau_faces=np.array([10]))


def test_reglages_valides_et_refuses():
    """MC1 ; par_defaut à 2 chiffres ; aller-retour par le dictionnaire."""
    r = mc.ReglagesMaillage.par_defaut(173.2)
    assert (r.taille, r.taille_min) == (8.7, 0.43)
    r.raffinements = [("Appui", 1.0)]
    r.valider(["appui"])
    assert mc.ReglagesMaillage.de_dict(r.en_dict()) == r
    assert mc.ReglagesMaillage.de_dict({}) is None
    for mauvais in (dict(taille=0, taille_min=1), dict(taille=1, taille_min=2), dict(taille=1, taille_min=0.1, ordre=3),
                    dict(taille=1, taille_min=0.1, finesse=2), dict(taille=1, taille_min=0.1, raffinements=[("X", 1)]),
                    dict(taille=1, taille_min=0.1, raffinements=[("Appui", 0)])):
        with pytest.raises(mc.ErreurMaillageCAO):
            mc.ReglagesMaillage(**mauvais).valider(["Appui"])
    with pytest.raises(mc.ErreurMaillageCAO):
        mc.ReglagesMaillage.de_dict({"taille": "x", "taille_min": 1})


def test_resultat_aller_retour_et_validation(tmp_path):
    """MC3 : écrit puis relu ; abîmé ou autre format refusé."""
    m = maillage(2)
    chemin = mc.ecrire(m, tmp_path / "m.npz")
    relu = mc.lire(chemin)
    assert relu.ordre == 2 and relu.type_abaqus == "C3D10" and np.array_equal(relu.elements, m.elements)
    assert relu.resume()["mauvais"] == 1 and relu.resume()["pieces"] == 2
    m.elements[0, 0] = 999                                              # indice hors bornes
    mc.ecrire(m, chemin)
    with pytest.raises(mc.ErreurMaillageCAO):
        mc.lire(chemin)
    chemin.write_text("x")
    with pytest.raises(mc.ErreurMaillageCAO):
        mc.lire(chemin)


def test_noeuds_de_faces():
    """MC9 : union des nœuds ; face sans nœud signalée."""
    rangs, vides = maillage().noeuds_de_faces([10, 20, 30, 99])
    assert rangs.tolist() == [0, 1, 2, 3, 4] and vides == [30, 99]


def test_texte_inp_lineaire():
    """MC4, MC7–MC10 : éléments par pièce, *Nset par sélection, matériau provisoire, ASCII."""
    texte, remarques = mc.texte_inp(maillage(), {1: "Bride d'appui", 2: "Bride d'appui"},
                                    [("Encastrement é", [10]), ("Vide", [30])], "pièce.step")
    texte.encode("ascii")                                               # MC10
    lignes = texte.splitlines()
    assert lignes[0] == mc.MARQUE
    assert "*Element, Type=C3D4, Elset=Bride_d_appui" in lignes
    assert "*Element, Type=C3D4, Elset=Bride_d_appui_2" in lignes      # MC7 : unique
    assert "101, 1, 2, 3, 4" in lignes
    i = lignes.index("*Nset, Nset=Encastrement_e")
    assert lignes[i + 1] == "1, 2, 3"
    assert lignes[i + 2:i + 4] == ["*Surface, Name=Encastrement_e, Type=Element", "101, S1"]   # MC11
    assert "Nset=Vide" not in texte and remarques == ["« Vide » : face(s) sans nœud 30"]
    assert f"*Solid section, Elset=Bride_d_appui_2, Material={mc.MATERIAU_PROVISOIRE}" in lignes


def test_texte_inp_quadratique_ordre_abaqus():
    """MC4 : nœuds 9 et 10 d'Abaqus = milieux de 2-4 et 3-4."""
    m = maillage(2)
    texte, _ = mc.texte_inp(m, {}, [], "")
    lignes = texte.splitlines()
    i = lignes.index("*Element, Type=C3D10, Elset=Solide_1")
    numeros = [int(v) for v in (lignes[i + 1] + lignes[i + 2]).replace(" ", "").split(",")[1:]]
    x = {int(n): p for n, p in zip(m.noeuds_ids, m.noeuds)}
    coins = numeros[:4]
    for rang, (a, b) in zip(range(4, 10), [(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]):
        assert np.allclose(x[numeros[rang]], (x[coins[a]] + x[coins[b]]) / 2), rang


def test_ecrire_inp_ne_remplace_pas_un_fichier_etranger(tmp_path):
    """MC6 : un .inp sans marque reste intact ; le nôtre est remplacé."""
    chemin = tmp_path / "modele" / "piece.inp"
    texte, _ = mc.texte_inp(maillage(), {}, [], "")
    mc.ecrire_inp(chemin, texte)
    mc.ecrire_inp(chemin, texte.replace("101,", "201,"))
    assert "201," in chemin.read_text(encoding="ascii")
    chemin.write_text("*Heading\nPrePoMax\n", encoding="utf-8")
    with pytest.raises(mc.ErreurMaillageCAO, match="pas été écrit par le mailleur"):
        mc.ecrire_inp(chemin, texte)
    assert chemin.read_text(encoding="utf-8") == "*Heading\nPrePoMax\n"
    assert not list(chemin.parent.glob("*.tmp"))


def test_nom_abaqus_cas_limites():
    pris: set[str] = set()
    assert mc.nom_abaqus("  ", pris) == "SANS_NOM"
    assert mc.nom_abaqus("3 trous", pris) == "N_3_trous"
    assert mc.nom_abaqus("sans_nom", pris) == "sans_nom_2"


def test_faces_d_elements():
    """MC11 : face S1 du 1er tétraèdre ; une face commune donne ses deux côtés ;
    un triangle sans tétraèdre est compté."""
    m = maillage()
    assert mc.faces_d_elements(m, [10]) == ([(101, "S1")], 0)
    m.peau = np.array([[1, 2, 3], [0, 1, 4]])                            # 1-2-3 commune ; 0-1-4 : aucun tétraèdre
    m.peau_faces = np.array([20, 20])
    cotes, orphelins = mc.faces_d_elements(m, [20])
    assert orphelins == 1 and cotes == [(101, "S3"), (102, "S1")]
    assert mc.faces_d_elements(m, [99]) == ([], 0)
    # Les 4 faces S1..S4 du tétraèdre 0-1-2-3, dans l'ordre Abaqus.
    for cote, tri in (("S1", [0, 1, 2]), ("S2", [0, 3, 1]), ("S3", [1, 3, 2]), ("S4", [2, 3, 0])):
        m.peau, m.peau_faces = np.array([tri]), np.array([30])
        assert (101, cote) in mc.faces_d_elements(m, [30])[0]

