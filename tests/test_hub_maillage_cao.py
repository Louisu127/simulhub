# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_maillage_cao.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.5 (2026-12-20 : points, pièces, points de référence, MC20–MC21) ; 1.4 (2026-12-19 : lignes de réglage désactivables, MC18) ; 1.3 (2026-12-19 : révolution complète, liaisons, lots M6b et M5) ; 1.2 (2026-12-19 : hexas et prismes, éléments mélangés, lot M6a) ; 1.1 (2026-12-19 : *Surface des sélections, lot M4) ; 1.0 (2026-12-19 : chantier mailleur, lot M3)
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
        elements_pieces=np.array([1, 2]), elements_types=np.full(2, len(elements[0])),
        qualites=np.array([0.9, 0.05]),
        faces_tags=np.array([10, 20, 30]), faces_debuts=np.array([0, 3, 5, 5]),
        faces_noeuds=np.array([0, 1, 2, 3, 4]), peau=quatre([[0, 1, 2]]), peau_faces=np.array([10]))


def quatre(facettes) -> np.ndarray:
    """Peau à 4 colonnes (MC14) : -1 en 4e pour un triangle."""
    return np.array([list(f) + [-1] * (4 - len(f)) for f in facettes], dtype=np.int64).reshape(-1, 4)


def maillage_mixte() -> mc.MaillageCAO:
    """Un hexaèdre (cube unité, pièce 1) portant un prisme couché (pièce 1) et
    un tétraèdre (pièce 2) : MC13, MC14. Ordre des nœuds Gmsh = Abaqus."""
    noeuds = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1],
              [0.5, 0, 2], [0.5, 1, 2], [3, 0, 0], [4, 0, 0], [3, 1, 0], [3, 0, 1]]
    elements = [[0, 1, 2, 3, 4, 5, 6, 7],
                [4, 5, 8, 7, 6, 9, -1, -1],
                [10, 11, 12, 13, -1, -1, -1, -1]]
    return mc.MaillageCAO(
        ordre=1, noeuds_ids=np.arange(1, 15), noeuds=np.array(noeuds, float),
        elements_ids=np.array([1, 2, 3]), elements=np.array(elements, dtype=np.int64),
        elements_pieces=np.array([1, 1, 2]), elements_types=np.array([8, 6, 4]),
        qualites=np.array([1.0, 0.8, 0.7]),
        faces_tags=np.array([10]), faces_debuts=np.array([0, 4]), faces_noeuds=np.array([0, 1, 2, 3]),
        peau=quatre([[0, 3, 2, 1], [4, 5, 8], [10, 12, 11]]), peau_faces=np.array([10, 11, 12]))


def test_reglages_valides_et_refuses():
    """MC1 ; par_defaut à 2 chiffres ; aller-retour par le dictionnaire."""
    r = mc.ReglagesMaillage.par_defaut(173.2)
    assert (r.taille, r.taille_min) == (8.7, 0.43)
    r.raffinements = [("Appui", 1.0)]                                     # MC18 : couple accepté
    r.valider(["appui"])
    assert mc.ReglagesMaillage.de_dict(r.en_dict()).raffinements == [{"selection": "Appui", "taille": 1.0,
                                                                      "actif": True}]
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
    m.peau = quatre([[1, 2, 3], [0, 1, 4]])                            # 1-2-3 commune ; 0-1-4 : aucun tétraèdre
    m.peau_faces = np.array([20, 20])
    cotes, orphelins = mc.faces_d_elements(m, [20])
    assert orphelins == 1 and cotes == [(101, "S3"), (102, "S1")]
    assert mc.faces_d_elements(m, [99]) == ([], 0)
    # Les 4 faces S1..S4 du tétraèdre 0-1-2-3, dans l'ordre Abaqus.
    for cote, tri in (("S1", [0, 1, 2]), ("S2", [0, 3, 1]), ("S3", [1, 3, 2]), ("S4", [2, 3, 0])):
        m.peau, m.peau_faces = quatre([tri]), np.array([30])
        assert (101, cote) in mc.faces_d_elements(m, [30])[0]



def test_reglages_hexas():
    """MC12, MC18 : une ligne de balayage gardée par le dictionnaire ; ordre 2
    permis (C3D20) ; couches hors bornes refusées."""
    face = {"face": 3, "genre": "Plane", "point": [0, 0, 1]}
    r = mc.ReglagesMaillage(taille=2, taille_min=0.2, balayages=[mc.balayage("extrusion", [face], "E", couches=4)])
    r.valider([])
    assert mc.ReglagesMaillage.de_dict(r.en_dict()) == r
    mc.ReglagesMaillage(taille=2, taille_min=0.2, ordre=2, balayages=[mc.balayage("extrusion", [{"face": 3}])]).valider([])
    assert mc.ReglagesMaillage.de_dict({"taille": 1, "taille_min": 0.1}).balayages == []      # fichier M3
    for mauvais in (dict(couches=-1), dict(couches=1001)):
        with pytest.raises(mc.ErreurMaillageCAO):
            mc.ReglagesMaillage(taille=2, taille_min=0.2,
                                balayages=[mc.balayage("extrusion", [{"face": 3}], **mauvais)]).valider([])


def test_lignes_de_reglage_mc18():
    """MC18 : ancien fichier converti en une ligne ; une face dans deux lignes
    actives refusée (permise si l'une est désactivée) ; seules les lignes
    actives vont à l'ouvrier ; genre inconnu refusé."""
    face = {"face": 3, "genre": "Plane", "point": [0, 0, 1]}
    ancien = {"taille": 2, "taille_min": 0.2, "hexas": [face], "couches": 5, "taille_balayage": 1.5,
              "revolution_complete": True, "axe": [[0, 0, 0], [0, 0, 1]]}
    r = mc.ReglagesMaillage.de_dict(ancien)
    assert len(r.balayages) == 1
    ligne = r.balayages[0]
    assert (ligne["genre"], ligne["nom"], ligne["couches"], ligne["taille"], ligne["complet"]) == (
        "revolution", "Révolution 1", 5, 1.5, True)
    assert ligne["axe"] == [[0, 0, 0], [0, 0, 1]] and ligne["faces"][0]["face"] == 3
    assert "hexas" not in r.en_dict()                                     # réécrit au nouveau format
    assert mc.balayages_lus({"hexas": [7], "couches": 2})[0]["faces"] == [
        {"face": 7, "genre": "", "point": None}]                          # .json de l'ouvrier d'avant
    double = mc.ReglagesMaillage(taille=2, taille_min=0.2, balayages=[
        mc.balayage("extrusion", [face], "A"), mc.balayage("revolution", [face], "B")])
    with pytest.raises(mc.ErreurMaillageCAO, match="désactivez"):
        double.valider([])
    double.balayages[1]["actif"] = False
    double.valider([])
    double.raffinements = [{"selection": "Appui", "taille": 0.5, "actif": False}, ("Bord", 0.2)]
    double.liaisons = [{"genre": "contact", "a": face, "b": dict(face, face=4), "actif": False}]
    envoi = double.pour_ouvrier({"bord": [8, 9], "Appui": [1]})
    assert [b["nom"] for b in envoi["balayages"]] == ["A"] and envoi["balayages"][0]["faces"] == [3]
    assert envoi["raffinements"] == [{"faces": [8, 9], "taille": 0.2}]   # nom sans tenir compte de la casse
    assert envoi["liaisons"] == []
    with pytest.raises(mc.ErreurMaillageCAO, match="inconnu"):
        mc.ReglagesMaillage(taille=2, taille_min=0.2, balayages=[mc.balayage("torsion", [face])]).valider([])
    vide = mc.ReglagesMaillage(taille=2, taille_min=0.2, balayages=[mc.balayage("extrusion", [])])
    assert vide.pour_ouvrier({})["balayages"] == []                       # cas limite : ligne sans face


def test_maillage_mixte_aller_retour_et_inp(tmp_path):
    """MC13 : composition, -1 de complément vérifié, un *Element par (pièce, type)."""
    m = maillage_mixte()
    assert sorted(m.composition()) == [("C3D4", 1), ("C3D6", 1), ("C3D8", 1)]
    relu = mc.lire(mc.ecrire(m, tmp_path / "m.npz"))
    assert np.array_equal(relu.elements_types, [8, 6, 4]) and np.array_equal(relu.peau, m.peau)
    texte, _ = mc.texte_inp(m, {1: "Plaque", 2: "Coin"}, [], "")
    lignes = texte.splitlines()
    i = lignes.index("*Element, Type=C3D8, Elset=Plaque")
    assert lignes[i + 1] == "1, 1, 2, 3, 4, 5, 6, 7, 8"
    j = lignes.index("*Element, Type=C3D6, Elset=Plaque")                 # même Elset, autre bloc
    assert lignes[j + 1] == "2, 5, 6, 9, 8, 7, 10"
    assert lignes[lignes.index("*Element, Type=C3D4, Elset=Coin") + 1] == "3, 11, 12, 13, 14"
    assert texte.count("*Solid section, Elset=Plaque") == 1
    m.elements[2, 5] = 0                                                  # complément abîmé
    mc.ecrire(m, tmp_path / "m.npz")
    with pytest.raises(mc.ErreurMaillageCAO):
        mc.lire(tmp_path / "m.npz")


def test_faces_d_elements_hexa_et_prisme():
    """MC14 : quadrangle -> face d'hexaèdre, triangle -> face de prisme."""
    m = maillage_mixte()
    assert mc.faces_d_elements(m, [10]) == ([(1, "S1")], 0)
    assert mc.faces_d_elements(m, [11]) == ([(2, "S1")], 0)
    # Les 6 faces de l'hexaèdre, numérotation Abaqus (1-based : S1 1-2-3-4 … S6 4-8-5-1).
    attendues = {"S1": [0, 1, 2, 3], "S2": [4, 7, 6, 5], "S3": [0, 4, 5, 1],
                 "S4": [1, 5, 6, 2], "S5": [2, 6, 7, 3], "S6": [3, 7, 4, 0]}
    for cote, quad in attendues.items():
        m.peau, m.peau_faces = quatre([quad[::-1]]), np.array([30])      # sens indifférent
        assert (1, cote) in mc.faces_d_elements(m, [30])[0], cote
    m.peau = quatre([[4, 5, 6, 7]])                                       # face commune : le prisme est couché
    cotes, orphelins = mc.faces_d_elements(m, [30])                       # sur le dessus de l'hexaèdre
    assert cotes == [(1, "S2"), (2, "S3")] and orphelins == 0
    m.peau = quatre([[5, 6, 9, 8]])                                       # face S4 du prisme (quadrangle)
    assert mc.faces_d_elements(m, [30]) == ([(2, "S4")], 0)


def test_hexaedre_20_noeuds_ordre_abaqus():
    """MC4, MC13 : C3D20 écrit dans l'ordre Abaqus (milieux 9-12 en bas,
    13-16 en haut, 17-20 verticaux), sur 3 lignes ; face S1 reconnue."""
    coins = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
    aretes_gmsh = [(0, 1), (0, 3), (0, 4), (1, 2), (1, 5), (2, 3), (2, 6), (3, 7), (4, 5), (4, 7), (5, 6), (6, 7)]
    noeuds = np.vstack([coins] + [(coins[a] + coins[b]) / 2 for a, b in aretes_gmsh])
    m = mc.MaillageCAO(
        ordre=2, noeuds_ids=np.arange(1, 21), noeuds=noeuds,
        elements_ids=np.array([7]), elements=np.arange(20).reshape(1, 20), elements_pieces=np.array([1]),
        elements_types=np.array([20]), qualites=np.array([1.0]),
        faces_tags=np.array([10]), faces_debuts=np.array([0, 4]), faces_noeuds=np.array([0, 1, 2, 3]),
        peau=quatre([[0, 1, 2, 3]]), peau_faces=np.array([10]))
    texte, _ = mc.texte_inp(m, {}, [("Bas", [10])], "")
    lignes = texte.splitlines()
    i = lignes.index("*Element, Type=C3D20, Elset=Solide_1")
    numeros = [int(v) for v in "".join(lignes[i + 1:i + 4]).replace(" ", "").split(",")[1:]]
    assert len(numeros) == 20 and lignes[i + 1].count(",") <= 16
    x = {int(n): p for n, p in zip(m.noeuds_ids, m.noeuds)}
    aretes_abaqus = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
    for rang, (a, b) in enumerate(aretes_abaqus, start=8):
        assert np.allclose(x[numeros[rang]], (x[numeros[a]] + x[numeros[b]]) / 2), rang
    assert "7, S1" in lignes



def quart_de_couronne() -> mc.MaillageCAO:
    """Un hexaèdre qui va du plan y = 0 (face source 1) au plan x = 0 (face
    cible 2) en tournant de 90° autour de l'axe z ; face 3 = extérieur."""
    source = np.array([[1, 0, 0], [2, 0, 0], [2, 0, 1], [1, 0, 1]], float)
    cible = mc.tourner(source, [0, 0, 0], [0, 0, 1], np.pi / 2)
    noeuds = np.vstack([source, cible])
    return mc.MaillageCAO(
        ordre=1, noeuds_ids=np.arange(1, 9), noeuds=noeuds,
        elements_ids=np.array([1]), elements=np.array([[0, 1, 2, 3, 4, 5, 6, 7]]),
        elements_pieces=np.array([5]), elements_types=np.array([8]), qualites=np.array([0.5]),
        faces_tags=np.array([1, 2, 3]), faces_debuts=np.array([0, 4, 8, 12]),
        faces_noeuds=np.array([0, 1, 2, 3, 4, 5, 6, 7, 1, 2, 5, 6]),
        peau=quatre([[0, 1, 2, 3], [4, 5, 6, 7], [1, 5, 6, 2]]), peau_faces=np.array([1, 2, 3]))


def test_revolution_trouvee_et_completee():
    """MC15 : axe automatique = z, 90°, 4 copies ; tour fermé (16 nœuds, pas
    de doublon) ; faces de coupe vidées, face extérieure sur tout le tour."""
    m = quart_de_couronne()
    cible, centre, direction, angle, copies = mc.trouver_revolution(m, 5, 1)
    assert cible == 2 and copies == 4 and abs(abs(angle) - np.pi / 2) < 1e-9
    assert abs(abs(direction[2]) - 1) < 1e-9 and np.allclose(centre[:2], 0)
    tour = mc.completer_revolution(m, 5, 1, cible, centre, direction, angle, copies)
    assert len(tour.noeuds) == 16 and len(tour.elements) == 4
    assert len(np.unique(np.round(tour.noeuds, 9), axis=0)) == 16
    assert len(np.unique(tour.elements)) == 16                            # tous les nœuds servent
    assert tour.noeuds_de_faces([1, 2])[1] == [1, 2]                      # coupes intérieures
    assert len(tour.noeuds_de_faces([3])[0]) == 8 and len(tour.peau) == 4
    assert len(set(tour.elements_ids.tolist())) == 4 and set(tour.elements_pieces.tolist()) == {5}
    # Axe donné par deux points (une arête) : même résultat.
    assert mc.trouver_revolution(m, 5, 1, axe=[[0, 0, -3], [0, 0, 7]])[4] == 4
    # Un axe faux : pas une révolution.
    assert mc.trouver_revolution(m, 5, 1, axe=[[5, 5, 0], [5, 5, 1]]) is None
    assert not mc.est_extrusion(m, 5, 1)


def test_extrusion_reconnue_et_angle_qui_ne_divise_pas():
    """MC15 : une extrusion n'est pas une révolution ; 70° ne divise pas le tour."""
    m = quart_de_couronne()
    m.noeuds[4:] = m.noeuds[:4] + [0, 0, 5]                               # cible = source translatée
    assert mc.trouver_revolution(m, 5, 1) is None and mc.est_extrusion(m, 5, 1)
    m = quart_de_couronne()
    m.noeuds[4:] = mc.tourner(m.noeuds[:4], [0, 0, 0], [0, 0, 1], np.radians(70))
    assert mc.trouver_revolution(m, 5, 1) is None


def test_reglages_revolution_et_liaisons():
    """MC15, MC16 : aller-retour ; axe dégénéré et genre inconnu refusés."""
    face = {"face": 1, "genre": "Plane", "point": [0, 0, 0]}
    r = mc.ReglagesMaillage(taille=1, taille_min=0.1, balayages=[mc.balayage(
                                "revolution", [face], complet=True, axe=[[0, 0, 0], [0, 0, 1]])],
                            liaisons=[{"genre": "collee", "a": face, "b": dict(face, face=2)}])
    r.valider([])
    assert mc.ReglagesMaillage.de_dict(r.en_dict()) == r
    for mauvais in (dict(balayages=[mc.balayage("revolution", [face], axe=[[0, 0, 0], [0, 0, 0]])]),
                    dict(liaisons=[{"genre": "soude", "a": face, "b": face}])):
        with pytest.raises(mc.ErreurMaillageCAO):
            mc.ReglagesMaillage(taille=1, taille_min=0.1, **mauvais).valider([])


def test_inp_contacts_et_collage_sans_noeud_commun():
    """MC16 : deux *Surface par contact ; collage sans nœud commun signalé.
    MC17 : la face commune ne prend que le côté de sa pièce."""
    m = maillage()                                                        # tétra 101 (pièce 1), 102 (pièce 2)
    m.peau = quatre([[1, 2, 3], [1, 2, 3], [0, 1, 2]])                    # 1-2-3 : commune aux deux pièces
    m.peau_faces = np.array([40, 50, 10])
    m.faces_tags = np.array([10, 40, 50])
    m.faces_debuts = np.array([0, 3, 6, 9])
    m.faces_noeuds = np.array([0, 1, 2, 1, 2, 3, 1, 2, 3])
    texte, remarques = mc.texte_inp(m, {}, [], "", liaisons=[("contact", 40, 50), ("collee", 10, 40)],
                                    pieces_de_face={40: (1,), 50: (2,), 10: (1,)})
    lignes = texte.splitlines()
    i = lignes.index("*Surface, Name=CONTACT_1_A, Type=Element")
    assert lignes[i + 1] == "101, S3" and lignes[i + 2] == "*Surface, Name=CONTACT_1_B, Type=Element"
    assert lignes[i + 3] == "102, S1"
    assert not remarques                                                  # 10 et 40 partagent 1 et 2
    _texte, remarques = mc.texte_inp(m, {}, [], "", liaisons=[("collee", 10, 99)])
    assert any("aucun nœud commun" in r for r in remarques)
    assert mc.faces_d_elements(m, [40]) == ([(101, "S3"), (102, "S1")], 0)
    assert mc.faces_d_elements(m, [40], [1]) == ([(101, "S3")], 0)


# =============================================================================
# 1.6 : points, pièces, points de référence, groupes des liaisons (MC20, MC21)
# =============================================================================

def test_noeuds_de_selection_points_et_pieces():
    """MC20 : un point = le nœud le plus proche (s'il est assez près) ; une pièce = tous ses nœuds."""
    m = maillage()
    rangs, vides, perdus = m.noeuds_de_selection([], [(1, 1, 1), (5, 5, 5)], [])
    assert rangs.tolist() == [4] and perdus == [1] and vides == []
    rangs, _v, _p = m.noeuds_de_selection([10], [], [2])
    assert rangs.tolist() == [0, 1, 2, 3, 4]                       # face 10 (0, 1, 2) + pièce 2 (1–4)


def test_inp_points_de_reference_et_groupes_des_liaisons():
    """MC21 : nœuds ajoutés après le plus grand, un *Nset chacun ; groupe d'une
    liaison = union de ses sélections ; noms rendus ; liaison sans nœud dite."""
    m = maillage()
    noms: dict = {}
    texte, remarques = mc.texte_inp(
        m, {1: "A", 2: "B"}, [("Bas", [10]), ("Sommet", [], [(1, 1, 1)], []), ("Toute B", [], [], [2])],
        references=[("RP 1", (0.5, 0.5, 2.0))], rigides=[("Corps", ["bas", "Sommet"]), ("Vide", ["Inconnue"])],
        noms=noms)
    assert "6, 5.00000000E-01, 5.00000000E-01, 2.00000000E+00" in texte
    assert noms["references"] == {"RP 1": {"noeud": 6, "nset": "RP_1"}}
    assert noms["rigides"] == {"Corps": "Corps"} and "Vide" in remarques[-1]
    bloc = texte.split("*Nset, Nset=Corps\n")[1].split("\n")[0]
    assert bloc == "1, 2, 3, 5"
    assert "*Surface, Name=Toute_B" not in texte and "*Nset, Nset=Toute_B\n2, 3, 4, 5" in texte
    assert texte.index("6, 5.0") < texte.index("*Element")               # dans le bloc *Node
